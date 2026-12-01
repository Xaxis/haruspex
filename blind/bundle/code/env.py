"""hgrid v1: the gridworld of D-003.

A scene is a 9x9 grid with border walls and a 7x7 interior, some interior walls, K objects of 16
types (4 colors x 4 shapes), an agent and a binary context cue. Scenes are stored as batches of
plain numpy arrays so rendering and stepping are vectorized:

    walls  (B, 9, 9) bool
    objs   (B, 9, 9) int8   object type id 0..15 at a cell, or -1
    agent  (B, 2)    int64  (row, col)
    cue    (B,)      int8

Type id t = 4 * color + shape. An episode ends when the agent steps onto any object (first contact)
or after HORIZON steps. Moving into a wall leaves the agent in place.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

COLORS = ("red", "green", "blue", "yellow")
SHAPES = ("circle", "square", "triangle", "diamond")
N_TYPES = 16
SIZE = 9
INTERIOR = range(1, SIZE - 1)
N_CHANNELS = 11  # wall, agent, 4 colors, 4 shapes, cue
CH_WALL, CH_AGENT, CH_COLOR0, CH_SHAPE0, CH_CUE = 0, 1, 2, 6, 10
HORIZON = 40
WALL_P = 0.12
MIN_FREE = 30

# up, down, left, right
MOVES = np.array([[-1, 0], [1, 0], [0, -1], [0, 1]], dtype=np.int64)
ACTION_NAMES = ("up", "down", "left", "right")

# The four 3x3 corner blocks of the interior (D-005 regions).
REGIONS = {
    "nw": (range(1, 4), range(1, 4)),
    "ne": (range(1, 4), range(5, 8)),
    "sw": (range(5, 8), range(1, 4)),
    "se": (range(5, 8), range(5, 8)),
}


def type_id(color: int, shape: int) -> int:
    return 4 * color + shape


def type_color(t: int) -> int:
    return t // 4


def type_shape(t: int) -> int:
    return t % 4


def type_name(t: int) -> str:
    return f"{COLORS[type_color(t)]}/{SHAPES[type_shape(t)]}"


def region_of(r: int, c: int) -> str | None:
    for name, (rows, cols) in REGIONS.items():
        if r in rows and c in cols:
            return name
    return None


@dataclass
class Scenes:
    walls: np.ndarray
    objs: np.ndarray
    agent: np.ndarray
    cue: np.ndarray

    def __len__(self) -> int:
        return len(self.cue)

    def copy(self) -> "Scenes":
        return Scenes(self.walls.copy(), self.objs.copy(), self.agent.copy(), self.cue.copy())

    def take(self, idx) -> "Scenes":
        return Scenes(self.walls[idx], self.objs[idx], self.agent[idx], self.cue[idx])

    @staticmethod
    def concat(parts: list["Scenes"]) -> "Scenes":
        return Scenes(
            np.concatenate([p.walls for p in parts]),
            np.concatenate([p.objs for p in parts]),
            np.concatenate([p.agent for p in parts]),
            np.concatenate([p.cue for p in parts]),
        )

    @staticmethod
    def stack(items: list[tuple[np.ndarray, np.ndarray, tuple[int, int], int]]) -> "Scenes":
        return Scenes(
            np.stack([w for w, _, _, _ in items]).astype(bool),
            np.stack([o for _, o, _, _ in items]).astype(np.int8),
            np.array([a for _, _, a, _ in items], dtype=np.int64).reshape(-1, 2),
            np.array([c for _, _, _, c in items], dtype=np.int8),
        )


# ---------------------------------------------------------------------------------------------
# layouts


def _connected(free: np.ndarray) -> bool:
    cells = np.argwhere(free)
    if len(cells) == 0:
        return False
    seen = np.zeros_like(free)
    q = deque([tuple(cells[0])])
    seen[tuple(cells[0])] = True
    n = 1
    while q:
        r, c = q.popleft()
        for dr, dc in MOVES:
            rr, cc = r + dr, c + dc
            if free[rr, cc] and not seen[rr, cc]:
                seen[rr, cc] = True
                n += 1
                q.append((rr, cc))
    return n == len(cells)


def random_walls(rng: np.random.Generator) -> np.ndarray:
    """Border walls plus interior walls with probability WALL_P, one connected free region."""
    while True:
        walls = np.ones((SIZE, SIZE), dtype=bool)
        walls[1:-1, 1:-1] = rng.random((SIZE - 2, SIZE - 2)) < WALL_P
        free = ~walls
        if free.sum() >= MIN_FREE and _connected(free):
            return walls


# ---------------------------------------------------------------------------------------------
# distances


def bfs(passable: np.ndarray, sources: list[tuple[int, int]]) -> np.ndarray:
    """Shortest-path distances from any source over passable cells. Sources count as reachable
    even if not passable. Unreachable cells get -1."""
    dist = np.full((SIZE, SIZE), -1, dtype=np.int64)
    q = deque()
    for s in sources:
        dist[s] = 0
        q.append(s)
    while q:
        r, c = q.popleft()
        d = dist[r, c] + 1
        for dr, dc in MOVES:
            rr, cc = r + dr, c + dc
            if passable[rr, cc] and dist[rr, cc] < 0:
                dist[rr, cc] = d
                q.append((rr, cc))
    return dist


def object_distances(walls: np.ndarray, objs: np.ndarray, agent) -> dict[tuple[int, int], int]:
    """Steps from the agent to each object, never passing through another object.
    Returns {cell: distance}, with -1 for unreachable objects."""
    passable = ~walls & (objs < 0)
    d = bfs(passable, [tuple(agent)])
    out = {}
    for r, c in np.argwhere(objs >= 0):
        best = -1
        for dr, dc in MOVES:
            rr, cc = r + dr, c + dc
            if d[rr, cc] >= 0 and (best < 0 or d[rr, cc] + 1 < best):
                best = d[rr, cc] + 1
        out[(int(r), int(c))] = best
    return out


def cost_to_go(
    walls: np.ndarray, objs: np.ndarray, is_target: np.ndarray, margin: np.ndarray | None
) -> np.ndarray:
    """The planner's value: minimum path cost from each cell to any target object.

    Entering a free cell costs 1, entering a margin cell costs 10, entering a target costs 1.
    Non-target objects are impassable (touching one would end the episode). Unreachable: -1.
    Multi-source Dijkstra run backwards from the targets."""
    import heapq

    passable = ~walls & (objs < 0)
    entry = np.where(margin, 10, 1) if margin is not None else np.ones((SIZE, SIZE), dtype=np.int64)
    INF = 1 << 30
    v = np.full((SIZE, SIZE), INF, dtype=np.int64)
    heap = []
    for r, c in np.argwhere(is_target):
        v[r, c] = 0
        heap.append((0, int(r), int(c)))
    heapq.heapify(heap)
    while heap:
        d, r, c = heapq.heappop(heap)
        if d > v[r, c]:
            continue
        step = 1 if is_target[r, c] else int(entry[r, c])
        nd = d + step
        for dr, dc in MOVES:
            rr, cc = r + dr, c + dc
            if passable[rr, cc] and nd < v[rr, cc]:
                v[rr, cc] = nd
                heapq.heappush(heap, (nd, rr, cc))
    v[v >= INF] = -1
    return v


def optimal_actions(walls: np.ndarray, objs: np.ndarray, value: np.ndarray, cell) -> np.ndarray:
    """Boolean mask over the 4 actions: the moves that lie on a minimum-cost path from cell.
    All False if the cell cannot reach a target."""
    r, c = cell
    mask = np.zeros(4, dtype=bool)
    if value[r, c] < 0:
        return mask
    best = None
    costs = []
    for a, (dr, dc) in enumerate(MOVES):
        rr, cc = r + dr, c + dc
        if walls[rr, cc] or value[rr, cc] < 0:
            costs.append(None)
            continue
        # moving onto a non-target object is never optimal: value there is -1 (impassable)
        costs.append(value[rr, cc])
    finite = [x for x in costs if x is not None]
    if not finite:
        return mask
    best = min(finite)
    for a, x in enumerate(costs):
        if x is not None and x == best:
            mask[a] = True
    return mask


# ---------------------------------------------------------------------------------------------
# rendering and stepping


def render(s: Scenes) -> np.ndarray:
    """Observations (B, 11, 9, 9) as uint8."""
    b = len(s)
    obs = np.zeros((b, N_CHANNELS, SIZE, SIZE), dtype=np.uint8)
    obs[:, CH_WALL] = s.walls
    obs[np.arange(b), CH_AGENT, s.agent[:, 0], s.agent[:, 1]] = 1
    bi, ri, ci = np.nonzero(s.objs >= 0)
    t = s.objs[bi, ri, ci].astype(np.int64)
    obs[bi, CH_COLOR0 + t // 4, ri, ci] = 1
    obs[bi, CH_SHAPE0 + t % 4, ri, ci] = 1
    obs[:, CH_CUE] = s.cue[:, None, None]
    return obs


def step(s: Scenes, actions: np.ndarray, active: np.ndarray):
    """Move every active agent in place. Returns (contact_type, contact_cell): contact_type is the
    touched object's type (or -1); contact_cell is (B, 2), valid where contact_type >= 0."""
    b = len(s)
    target = s.agent + MOVES[actions]
    blocked = s.walls[np.arange(b), target[:, 0], target[:, 1]]
    move = active & ~blocked
    s.agent[move] = target[move]
    hit = s.objs[np.arange(b), s.agent[:, 0], s.agent[:, 1]].astype(np.int64)
    hit = np.where(move, hit, -1)
    return hit, s.agent.copy()

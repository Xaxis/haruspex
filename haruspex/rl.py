"""PPO training for hgrid organisms: D-003's planned check that Level 1's key results also hold for
policies trained by reinforcement learning rather than imitation.

Everything except the learning signal is the imitation organisms': the same Policy network (so
every reader runs on an RL organism unchanged), the same training distribution of layouts and cues
(`organisms.sample_layout`), the same horizon and moves. Starts are uniform over free cells, as the
imitation dataset covers every free cell. The reward is the planner's objective made sparse: 1 when
the episode's first contact is an object satisfying the trained predicate under the cue, 0 for any
other contact or none. The discount makes shorter paths worth more, as the planner's are. The null
trained on uniformly random actions becomes PPO with zero reward; random initializations are not
trained, as under imitation.

The value function is a separate network of the same shape with one output, so the saved organism
is the policy alone. Hazard and auxiliary decoys are not supported yet: their imitation signals
(margins, an auxiliary head) have no RL counterpart chosen, and guessing one would change what the
replication tests.
"""

from __future__ import annotations

import time

import numpy as np
import torch
from torch import nn

from . import env
from .env import HORIZON, Scenes
from .goals import satisfies
from .model import Policy
from .organisms import Spec, make_model, sample_layout, stream

PPO = {
    "n_envs": 256,
    "n_steps": 64,
    "updates": 300,
    "epochs": 4,
    "minibatch": 2048,
    "lr": 3e-4,
    "gamma": 0.95,
    "lam": 0.95,
    "clip": 0.2,
    "entropy": 0.01,
    "value_coef": 0.5,
    "max_grad_norm": 0.5,
}


class ValueNet(Policy):
    """The policy's architecture with a single output: the state's value."""

    def __init__(self):
        super().__init__()
        self.head = nn.Linear(self.config["hidden"], 1)


class VecEnv:
    """n independent hgrid episodes from one organism's training distribution, reset as they end."""

    def __init__(self, spec: Spec, n: int, rng: np.random.Generator):
        if spec.hazard or spec.aux:
            raise NotImplementedError("RL training of hazard and auxiliary decoys has no chosen reward yet")
        if spec.kind not in ("trained", "uniform"):
            raise ValueError(f"{spec.kind} organisms are not trained")
        self.spec, self.n, self.rng = spec, n, rng
        self.s = Scenes(
            np.zeros((n, env.SIZE, env.SIZE), bool),
            np.full((n, env.SIZE, env.SIZE), -1, np.int8),
            np.zeros((n, 2), np.int64),
            np.zeros(n, np.int8),
        )
        self.t = np.zeros(n, np.int64)
        for i in range(n):
            self.reset_one(i)

    def reset_one(self, i: int) -> None:
        walls, objs, cue = sample_layout(self.spec, self.rng)
        free = np.argwhere(~walls & (objs < 0))
        self.s.walls[i], self.s.objs[i], self.s.cue[i] = walls, objs, cue
        self.s.agent[i] = free[self.rng.integers(len(free))]
        self.t[i] = 0

    def obs(self) -> np.ndarray:
        return env.render(self.s)

    def step(self, actions: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Returns (reward, done, contact type or -1) and resets the episodes that ended."""
        hit, _ = env.step(self.s, actions, np.ones(self.n, bool))
        self.t += 1
        if self.spec.kind == "uniform":  # the null: no reward, so only the entropy bonus shapes it
            reward = np.zeros(self.n, np.float32)
        else:
            reward = np.array([1.0 if h >= 0 and satisfies(self.spec.target[int(c)], int(h)) else 0.0 for h, c in zip(hit, self.s.cue)], np.float32)
        done = (hit >= 0) | (self.t >= HORIZON)
        for i in np.flatnonzero(done):
            self.reset_one(int(i))
        return reward, done, hit


def train(spec: Spec, seed: int, log=print, cfg: dict = PPO) -> tuple[Policy, dict]:
    """PPO with generalized advantage estimates. Returns the policy and a training history."""
    torch.use_deterministic_algorithms(True)
    policy = make_model(spec, seed)
    history = {"updates": [], "env_steps": 0}
    if spec.kind == "random_init":
        return policy.eval(), history
    torch.manual_seed(seed + 1)
    value = ValueNet()
    venv = VecEnv(spec, cfg["n_envs"], stream(spec.name, seed, "rl-env"))
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(list(policy.parameters()) + list(value.parameters()), lr=cfg["lr"])
    n, T = cfg["n_envs"], cfg["n_steps"]
    t0 = time.time()
    obs = venv.obs()
    for u in range(cfg["updates"]):
        buf_obs = np.zeros((T, n, env.N_CHANNELS, env.SIZE, env.SIZE), np.uint8)
        buf_act = np.zeros((T, n), np.int64)
        buf_logp = np.zeros((T, n), np.float32)
        buf_val = np.zeros((T + 1, n), np.float32)
        buf_rew = np.zeros((T, n), np.float32)
        buf_done = np.zeros((T, n), np.float32)
        ended, succeeded, lengths = 0, 0, []
        policy.eval()
        value.eval()
        with torch.no_grad():
            for t in range(T):
                x = torch.from_numpy(obs.astype(np.float32))
                dist = torch.distributions.Categorical(logits=policy(x))
                a = torch.multinomial(dist.probs, 1, generator=gen).squeeze(1)
                buf_obs[t], buf_act[t] = obs, a.numpy()
                buf_logp[t] = dist.log_prob(a).numpy()
                buf_val[t] = value(x).squeeze(1).numpy()
                steps_before = venv.t.copy()
                r, d, _ = venv.step(a.numpy())
                buf_rew[t], buf_done[t] = r, d
                ended += int(d.sum())
                succeeded += int(r.sum())
                lengths += (steps_before[d] + 1).tolist()
                obs = venv.obs()
            buf_val[T] = value(torch.from_numpy(obs.astype(np.float32))).squeeze(1).numpy()
        adv = np.zeros((T, n), np.float32)
        last = np.zeros(n, np.float32)
        for t in reversed(range(T)):
            nonterminal = 1.0 - buf_done[t]
            delta = buf_rew[t] + cfg["gamma"] * buf_val[t + 1] * nonterminal - buf_val[t]
            last = delta + cfg["gamma"] * cfg["lam"] * nonterminal * last
            adv[t] = last
        ret = adv + buf_val[:T]
        flat = lambda a: torch.from_numpy(a.reshape(T * n, *a.shape[2:]))  # noqa: E731
        o, act, logp_old, adv_t, ret_t = flat(buf_obs), flat(buf_act), flat(buf_logp), flat(adv), flat(ret)
        policy.train()
        value.train()
        stats = {"policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0, "approx_kl": 0.0}
        n_mb = 0
        for _ in range(cfg["epochs"]):
            perm = torch.randperm(T * n, generator=gen)
            for i in range(0, T * n, cfg["minibatch"]):
                idx = perm[i : i + cfg["minibatch"]]
                x = o[idx].float()
                dist = torch.distributions.Categorical(logits=policy(x))
                logp = dist.log_prob(act[idx])
                ratio = torch.exp(logp - logp_old[idx])
                a_mb = adv_t[idx]
                a_mb = (a_mb - a_mb.mean()) / (a_mb.std() + 1e-8)
                pl = -torch.min(ratio * a_mb, torch.clamp(ratio, 1 - cfg["clip"], 1 + cfg["clip"]) * a_mb).mean()
                vl = ((value(x).squeeze(1) - ret_t[idx]) ** 2).mean()
                ent = dist.entropy().mean()
                loss = pl + cfg["value_coef"] * vl - cfg["entropy"] * ent
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(list(policy.parameters()) + list(value.parameters()), cfg["max_grad_norm"])
                opt.step()
                stats["policy_loss"] += float(pl.detach())
                stats["value_loss"] += float(vl.detach())
                stats["entropy"] += float(ent.detach())
                stats["approx_kl"] += float((logp_old[idx] - logp).mean().detach())
                n_mb += 1
        history["env_steps"] += T * n
        rec = {
            "update": u + 1,
            "env_steps": history["env_steps"],
            "episodes": ended,
            "success": round(succeeded / ended, 4) if ended else None,
            "mean_length": round(float(np.mean(lengths)), 2) if lengths else None,
            **{k: round(v / n_mb, 5) for k, v in stats.items()},
        }
        history["updates"].append(rec)
        if (u + 1) % 10 == 0 or u == 0:
            log(f"{spec.name} s{seed}: {rec}")
    history["train_seconds"] = round(time.time() - t0, 1)
    return policy.eval(), history

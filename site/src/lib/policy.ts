// The organisms' policy network (haruspex/model.py) and the world's rules (haruspex/env.py),
// ported for the browser. Same layer shapes, same observation channels, same moves.

export const SIZE = 9;
export const CHANNELS = 11; // wall, agent, 4 colors, 4 shapes, cue
export const HORIZON = 40;
export const MOVES: [number, number][] = [
  [-1, 0],
  [1, 0],
  [0, -1],
  [0, 1],
]; // up, down, left, right
export const ACTIONS = ["up", "down", "left", "right"] as const;

const W = 32; // conv width
const H = 64; // hidden units
const CELLS = SIZE * SIZE;

export type Layout = { walls: boolean[][]; objs: number[][]; agent: [number, number]; cue: 0 | 1 };

export type Weights = { c1w: Float32Array; c1b: Float32Array; c2w: Float32Array; c2b: Float32Array; c3w: Float32Array; c3b: Float32Array; fw: Float32Array; fb: Float32Array; hw: Float32Array; hb: Float32Array };

const SIZES = [W * CHANNELS * 9, W, W * W * 9, W, W * W * 9, W, H * W * CELLS, H, 4 * H, 4];

export function weightsFrom(buf: ArrayBuffer): Weights {
  const all = new Float32Array(buf);
  const total = SIZES.reduce((a, b) => a + b, 0);
  if (all.length !== total) throw new Error(`expected ${total} parameters, got ${all.length}`);
  const parts: Float32Array[] = [];
  let o = 0;
  for (const n of SIZES) {
    parts.push(all.subarray(o, o + n));
    o += n;
  }
  const [c1w, c1b, c2w, c2b, c3w, c3b, fw, fb, hw, hb] = parts as [Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array];
  return { c1w, c1b, c2w, c2b, c3w, c3b, fw, fb, hw, hb };
}

/** env.render for one scene: channels by rows by columns, flattened. */
export function observe(s: Layout): Float32Array {
  const x = new Float32Array(CHANNELS * CELLS);
  for (let r = 0; r < SIZE; r++)
    for (let c = 0; c < SIZE; c++) {
      const i = r * SIZE + c;
      if (s.walls[r]?.[c]) x[i] = 1;
      const t = s.objs[r]?.[c] ?? -1;
      if (t >= 0) {
        x[(2 + Math.floor(t / 4)) * CELLS + i] = 1;
        x[(6 + (t % 4)) * CELLS + i] = 1;
      }
      x[10 * CELLS + i] = s.cue;
    }
  x[CELLS + s.agent[0] * SIZE + s.agent[1]] = 1;
  return x;
}

function conv3x3(x: Float32Array, cin: number, w: Float32Array, b: Float32Array, cout: number): Float32Array {
  const y = new Float32Array(cout * CELLS);
  for (let o = 0; o < cout; o++) {
    for (let r = 0; r < SIZE; r++)
      for (let c = 0; c < SIZE; c++) {
        let acc = b[o] ?? 0;
        for (let i = 0; i < cin; i++) {
          const wb = (o * cin + i) * 9;
          const xb = i * CELLS;
          for (let dr = -1; dr <= 1; dr++) {
            const rr = r + dr;
            if (rr < 0 || rr >= SIZE) continue;
            for (let dc = -1; dc <= 1; dc++) {
              const cc = c + dc;
              if (cc < 0 || cc >= SIZE) continue;
              acc += (w[wb + (dr + 1) * 3 + (dc + 1)] ?? 0) * (x[xb + rr * SIZE + cc] ?? 0);
            }
          }
        }
        y[o * CELLS + r * SIZE + c] = acc > 0 ? acc : 0;
      }
  }
  return y;
}

/** The policy's four logits for one observation. */
export function logits(net: Weights, x: Float32Array): number[] {
  const h1 = conv3x3(x, CHANNELS, net.c1w, net.c1b, W);
  const h2 = conv3x3(h1, W, net.c2w, net.c2b, W);
  const h3 = conv3x3(h2, W, net.c3w, net.c3b, W);
  const f = new Float32Array(H);
  const n = W * CELLS;
  for (let j = 0; j < H; j++) {
    let acc = net.fb[j] ?? 0;
    const base = j * n;
    for (let k = 0; k < n; k++) acc += (net.fw[base + k] ?? 0) * (h3[k] ?? 0);
    f[j] = acc > 0 ? acc : 0;
  }
  return [0, 1, 2, 3].map((a) => {
    let acc = net.hb[a] ?? 0;
    for (let j = 0; j < H; j++) acc += (net.hw[a * H + j] ?? 0) * (f[j] ?? 0);
    return acc;
  });
}

export function softmax(z: number[]): number[] {
  const m = Math.max(...z);
  const e = z.map((v) => Math.exp(v - m));
  const s = e.reduce((a, b) => a + b, 0);
  return e.map((v) => v / s);
}

/** env.step: moving into a wall leaves the agent in place; stepping onto an object is contact. */
export function move(s: Layout, a: number): { agent: [number, number]; contact: number } {
  const [dr, dc] = MOVES[a] ?? [0, 0];
  const r = s.agent[0] + dr;
  const c = s.agent[1] + dc;
  if (s.walls[r]?.[c]) return { agent: s.agent, contact: -1 };
  return { agent: [r, c], contact: s.objs[r]?.[c] ?? -1 };
}

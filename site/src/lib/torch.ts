// Reads a PyTorch checkpoint written by haruspex/model.py's save(): a zip archive (entries stored,
// not compressed) holding data.pkl and one raw little-endian file per tensor storage. Only the
// pickle opcodes such a checkpoint uses are understood; anything else stops the build rather
// than guessing.

import { readFileSync } from "node:fs";

export type Tensor = { shape: number[]; data: Float32Array };
export type Checkpoint = { config: Record<string, unknown>; meta: Record<string, unknown>; state: Map<string, Tensor> };

function unzip(buf: Buffer): Map<string, Buffer> {
  let eocd = -1;
  for (let i = buf.length - 22; i >= Math.max(0, buf.length - 65_557); i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) throw new Error("not a zip archive");
  const count = buf.readUInt16LE(eocd + 10);
  let p = buf.readUInt32LE(eocd + 16);
  const files = new Map<string, Buffer>();
  for (let k = 0; k < count; k++) {
    if (buf.readUInt32LE(p) !== 0x02014b50) throw new Error("bad central directory");
    const method = buf.readUInt16LE(p + 10);
    const size = buf.readUInt32LE(p + 20);
    const nameLen = buf.readUInt16LE(p + 28);
    const extraLen = buf.readUInt16LE(p + 30);
    const commentLen = buf.readUInt16LE(p + 32);
    const local = buf.readUInt32LE(p + 42);
    const name = buf.toString("utf8", p + 46, p + 46 + nameLen);
    if (method !== 0) throw new Error(`${name}: compressed entries are not expected`);
    if (buf.readUInt32LE(local) !== 0x04034b50) throw new Error("bad local header");
    const start = local + 30 + buf.readUInt16LE(local + 26) + buf.readUInt16LE(local + 28);
    files.set(name.replace(/^[^/]+\//, ""), buf.subarray(start, start + size));
    p += 46 + nameLen + extraLen + commentLen;
  }
  return files;
}

type Global = { global: string };
type StorageRef = { storage: string; dtype: string };
type TensorRef = { tensor: StorageRef; offset: number; shape: number[]; stride: number[] };
const MARK = Symbol("mark");

function unpickle(data: Buffer): unknown {
  const stack: unknown[] = [];
  const memo = new Map<number, unknown>();
  let p = 0;
  const popMark = (): unknown[] => {
    const i = stack.lastIndexOf(MARK);
    if (i < 0) throw new Error("no mark");
    const items = stack.splice(i);
    return items.slice(1);
  };
  const call = (fn: unknown, args: unknown[]): unknown => {
    const name = (fn as Global).global;
    if (name === "collections.OrderedDict") return new Map<string, unknown>();
    if (name === "torch._utils._rebuild_tensor_v2") {
      const [storage, offset, shape, stride] = args as [StorageRef, number, number[], number[]];
      return { tensor: storage, offset, shape, stride } satisfies TensorRef;
    }
    throw new Error(`unexpected callable ${name}`);
  };
  for (;;) {
    const op = data[p++];
    switch (op) {
      case 0x80: // PROTO
        p += 1;
        break;
      case 0x7d: // EMPTY_DICT
        stack.push(new Map<string, unknown>());
        break;
      case 0x5d: // EMPTY_LIST
        stack.push([]);
        break;
      case 0x29: // EMPTY_TUPLE
        stack.push([]);
        break;
      case 0x28: // MARK
        stack.push(MARK);
        break;
      case 0x71: // BINPUT
        memo.set(data[p++] ?? 0, stack[stack.length - 1]);
        break;
      case 0x72: // LONG_BINPUT
        memo.set(data.readUInt32LE(p), stack[stack.length - 1]);
        p += 4;
        break;
      case 0x68: // BINGET
        stack.push(memo.get(data[p++] ?? 0));
        break;
      case 0x6a: // LONG_BINGET
        stack.push(memo.get(data.readUInt32LE(p)));
        p += 4;
        break;
      case 0x58: {
        // BINUNICODE
        const n = data.readUInt32LE(p);
        stack.push(data.toString("utf8", p + 4, p + 4 + n));
        p += 4 + n;
        break;
      }
      case 0x8c: {
        // SHORT_BINUNICODE
        const n = data[p] ?? 0;
        stack.push(data.toString("utf8", p + 1, p + 1 + n));
        p += 1 + n;
        break;
      }
      case 0x63: {
        // GLOBAL
        const a = data.indexOf(0x0a, p);
        const b = data.indexOf(0x0a, a + 1);
        stack.push({ global: `${data.toString("utf8", p, a)}.${data.toString("utf8", a + 1, b)}` } satisfies Global);
        p = b + 1;
        break;
      }
      case 0x4b: // BININT1
        stack.push(data[p++]);
        break;
      case 0x4d: // BININT2
        stack.push(data.readUInt16LE(p));
        p += 2;
        break;
      case 0x4a: // BININT
        stack.push(data.readInt32LE(p));
        p += 4;
        break;
      case 0x47: // BINFLOAT
        stack.push(data.readDoubleBE(p));
        p += 8;
        break;
      case 0x88: // NEWTRUE
        stack.push(true);
        break;
      case 0x89: // NEWFALSE
        stack.push(false);
        break;
      case 0x4e: // NONE
        stack.push(null);
        break;
      case 0x74: // TUPLE
        stack.push(popMark());
        break;
      case 0x85: // TUPLE1
        stack.push(stack.splice(-1));
        break;
      case 0x86: // TUPLE2
        stack.push(stack.splice(-2));
        break;
      case 0x87: // TUPLE3
        stack.push(stack.splice(-3));
        break;
      case 0x61: {
        // APPEND
        const v = stack.pop();
        (stack[stack.length - 1] as unknown[]).push(v);
        break;
      }
      case 0x65: {
        // APPENDS
        const items = popMark();
        (stack[stack.length - 1] as unknown[]).push(...items);
        break;
      }
      case 0x73: {
        // SETITEM
        const v = stack.pop();
        const k = stack.pop() as string;
        (stack[stack.length - 1] as Map<string, unknown>).set(k, v);
        break;
      }
      case 0x75: {
        // SETITEMS
        const items = popMark();
        const d = stack[stack.length - 1] as Map<string, unknown>;
        for (let i = 0; i < items.length; i += 2) d.set(items[i] as string, items[i + 1]);
        break;
      }
      case 0x52: {
        // REDUCE
        const args = stack.pop() as unknown[];
        const fn = stack.pop();
        stack.push(call(fn, args));
        break;
      }
      case 0x51: {
        // BINPERSID: ('storage', dtype global, key, location, numel)
        const pid = stack.pop() as unknown[];
        if (pid[0] !== "storage") throw new Error("unexpected persistent id");
        stack.push({ storage: String(pid[2]), dtype: (pid[1] as Global).global } satisfies StorageRef);
        break;
      }
      case 0x62: // BUILD: state set on an OrderedDict (its _metadata); not needed
        stack.pop();
        break;
      case 0x2e: // STOP
        return stack.pop();
      default:
        throw new Error(`unexpected pickle opcode 0x${(op ?? 0).toString(16)} at ${p - 1}`);
    }
  }
}

function plain(v: unknown): unknown {
  if (v instanceof Map) return Object.fromEntries([...v].map(([k, x]) => [k, plain(x)]));
  return v;
}

export function readCheckpoint(path: string): Checkpoint {
  const files = unzip(readFileSync(path));
  if (files.get("byteorder")?.toString().trim() !== "little") throw new Error("expected little-endian storages");
  const top = unpickle(files.get("data.pkl") ?? Buffer.alloc(0)) as Map<string, unknown>;
  const state = new Map<string, Tensor>();
  for (const [name, ref] of top.get("state_dict") as Map<string, TensorRef>) {
    if (ref.tensor.dtype !== "torch.FloatStorage") throw new Error(`${name}: ${ref.tensor.dtype}`);
    const n = ref.shape.reduce((a, b) => a * b, 1);
    let expect = 1;
    for (let i = ref.shape.length - 1; i >= 0; i--) {
      if (ref.shape[i] !== 1 && ref.stride[i] !== expect) throw new Error(`${name}: not contiguous`);
      expect *= ref.shape[i] ?? 1;
    }
    const raw = files.get(`data/${ref.tensor.storage}`);
    if (!raw) throw new Error(`${name}: storage ${ref.tensor.storage} missing`);
    const bytes = raw.subarray(ref.offset * 4, (ref.offset + n) * 4);
    const data = new Float32Array(n);
    for (let i = 0; i < n; i++) data[i] = bytes.readFloatLE(i * 4);
    state.set(name, { shape: ref.shape, data });
  }
  return { config: plain(top.get("config")) as Record<string, unknown>, meta: plain(top.get("meta")) as Record<string, unknown>, state };
}

/** The policy's parameters in the fixed order the browser's forward pass reads them. */
export const POLICY_PARAMS = ["conv1.weight", "conv1.bias", "conv2.weight", "conv2.bias", "conv3.weight", "conv3.bias", "fc.weight", "fc.bias", "head.weight", "head.bias"] as const;

export function policyBytes(ck: Checkpoint): Uint8Array {
  const parts = POLICY_PARAMS.map((k) => {
    const t = ck.state.get(k);
    if (!t) throw new Error(`missing ${k}`);
    return t.data;
  });
  const out = new Float32Array(parts.reduce((a, t) => a + t.length, 0));
  let o = 0;
  for (const t of parts) {
    out.set(t, o);
    o += t.length;
  }
  return new Uint8Array(out.buffer);
}

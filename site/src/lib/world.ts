// The world's vocabulary (haruspex/env.py), safe to use in the browser.

export const COLORS = ["red", "green", "blue", "yellow"] as const;
export const SHAPES = ["circle", "square", "triangle", "diamond"] as const;
export type Color = (typeof COLORS)[number];
export type Shape = (typeof SHAPES)[number];

export function typeName(t: number): string {
  return `${COLORS[Math.floor(t / 4)]} ${SHAPES[t % 4]}`;
}

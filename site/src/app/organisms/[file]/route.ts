// Each organism's policy weights as a static binary (float32, little-endian, in the order
// lib/torch.ts POLICY_PARAMS lists), read from its committed checkpoint at build time.

import { demoOrganisms, checkpointPath } from "@/lib/organisms";
import { policyBytes, readCheckpoint } from "@/lib/torch";

export const dynamic = "force-static";
export const dynamicParams = false;
export const generateStaticParams = () => demoOrganisms().map((o) => ({ file: `${o.id}.bin` }));

export async function GET(_req: Request, { params }: { params: Promise<{ file: string }> }) {
  const { file } = await params;
  const p = checkpointPath(file.replace(/\.bin$/, ""));
  if (!p) return new Response("not found", { status: 404 });
  return new Response(policyBytes(readCheckpoint(p)) as BodyInit, { headers: { "Content-Type": "application/octet-stream" } });
}

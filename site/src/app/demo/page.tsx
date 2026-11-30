import type { Metadata } from "next";
import { Demo } from "@/components/demo";
import { demoOrganisms } from "@/lib/organisms";
import { REPO_URL } from "@/lib/repo";

export const metadata: Metadata = { title: "Run an organism" };

export default function DemoPage() {
  const organisms = demoOrganisms();
  return (
    <>
      <h1>Run an organism</h1>
      <p className="dek column">
        Each organism here is a trained network from the record, run in your browser. Place objects, walls and the start, choose the cue, and watch where it goes. The scene stays when you switch organisms, so several can be given the same one, including scenes their training never showed them.
      </p>
      <Demo organisms={organisms} />
      <div className="column meta" style={{ marginTop: "2.4rem" }}>
        <p>
          The weights are read at build time from the checkpoints committed under <code>experiments/</code>, and the network is the one in <code>haruspex/model.py</code>, ported. On 48 audit states from four organisms its logits match PyTorch&apos;s to within 4e-6 (
          <a href={`${REPO_URL}/blob/main/site/scripts/check-policy.ts`}>check-policy.ts</a>). Moves are sampled from the policy&apos;s output, as in the experiments; an episode ends at the first object touched or after 40 steps. Nothing here is a finding: it shows behavior, which is what the readers on this site try to see past.
        </p>
      </div>
    </>
  );
}

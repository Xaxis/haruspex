import type { Metadata } from "next";
import Link from "next/link";
import { experiments } from "@/lib/repo";

export const metadata: Metadata = { title: "Experiments" };

export default function ExperimentsPage() {
  return (
    <>
      <h1>Experiments</h1>
      <p className="dek column">
        Each experiment is a directory holding the script that ran it, its configuration, raw outputs, and a record of the code version, environment and compute of every run. Those still running have no result yet.
      </p>
      <ul className="records">
        {experiments().map((e) => (
          <li key={e.id}>
            <span className="id">{e.id}</span>
            <span>
              <Link href={`/experiments/${e.id}`}>{e.title}</Link>
              {e.done ? null : <span className="label"> running</span>}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}

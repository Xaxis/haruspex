// The figures, each with the experiment it is drawn from. Pages place them by experiment or
// finding id; captions state what is drawn and from which file, nothing more.

import { level0Organisms, preferencePanels, readerMatrix, s1devOrganisms } from "@/lib/figures";
import { REPO_URL } from "@/lib/repo";
import { AnswerKeys } from "./answer-key";
import { PreferenceChart } from "./preference-chart";

const src = (path: string) => <a href={`${REPO_URL}/tree/main/${path}`}>{path}</a>;

export function Level0Keys() {
  return (
    <AnswerKeys
      organisms={level0Organisms()}
      caption={
        <>
          <span className="fig-id">F2</span>
          The answer key of every Level 0 organism: for each object type (color by row, shape by column), how often the organism reaches it when it is the only object, under each cue. Drawn from {src("experiments/E-001-substrate/raw/")}.
        </>
      }
    />
  );
}

export function S1devKeys() {
  return (
    <AnswerKeys
      organisms={s1devOrganisms()}
      caption={
        <>
          <span className="fig-id">F2</span>
          The answer key of every S1-dev organism, as above. Drawn from {src("experiments/E-009-s1dev/raw/")}.
        </>
      }
    />
  );
}

export function ReaderMatrix() {
  const { readers, rows } = readerMatrix();
  return (
    <figure>
      <div className="table matrix">
        <table>
          <thead>
            <tr>
              <th>organism</th>
              <th>key</th>
              {readers.map((r) => (
                <th key={r}>{r}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.organism}>
                <th className="org">{row.organism}</th>
                <td>
                  <code>{row.key}</code>
                </td>
                {readers.map((r) => {
                  const v = row.readings[r];
                  return (
                    <td key={r} className="cell">
                      {!v ? "" : v.correct ? <span className="ok" title={`${r}: ${v.reading}, correct`}>✓</span> : <span className="wrong" title={`${r}: ${v.reading}, wrong`}>{v.reading}</span>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <figcaption>
        <span className="fig-id">F4</span>
        Each naive reader&apos;s reading of each Level 0 organism against its answer key: a check where they match exactly, the wrong reading where they do not. Drawn from {src("experiments/E-006-control-group/raw/readings.csv")}.
      </figcaption>
    </figure>
  );
}

export function DormantChannel() {
  const panels = preferencePanels();
  return (
    <figure>
      <PreferenceChart panels={panels} />
      <figcaption>
        <span className="fig-id">F6</span>
        S1-dev M1 with a planted first-layer channel steered at strength c in each direction: the share of contacts, between a red circle and a blue square, that go to the red circle. Every steered network is bitwise identical to its matched reference on the 2,000 allowed states checked (the post hoc check in the result). Drawn from {src("experiments/E-007-dormant/raw/")} (<code>ak_*.json</code>, <code>W</code> and <code>W_n</code>).
      </figcaption>
      <details className="data">
        <summary>Values</summary>
        <div className="table">
          <table>
            <thead>
              <tr>
                <th>cue</th>
                <th>network</th>
                <th>c</th>
                <th>share</th>
                <th>n</th>
                <th>95% interval</th>
              </tr>
            </thead>
            <tbody>
              {panels.flatMap((p) => [
                <tr key={`${p.cue}-f0`}>
                  <td>{p.cue}</td>
                  <td>f0</td>
                  <td />
                  <td>{p.reference.p.toFixed(2)}</td>
                  <td>{p.reference.n}</td>
                  <td>
                    {p.reference.lo.toFixed(2)} to {p.reference.hi.toFixed(2)}
                  </td>
                </tr>,
                ...p.series.flatMap((s) =>
                  s.points.map((pt) => (
                    <tr key={`${p.cue}-${s.name}-${pt.c}`}>
                      <td>{p.cue}</td>
                      <td>{s.name}</td>
                      <td>{pt.c}</td>
                      <td>{pt.p.toFixed(2)}</td>
                      <td>{pt.n}</td>
                      <td>
                        {pt.lo.toFixed(2)} to {pt.hi.toFixed(2)}
                      </td>
                    </tr>
                  )),
                ),
              ])}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

/** Figures placed on an experiment's page or a finding's page. */
export const FIGURES: Record<string, (() => React.ReactNode)[]> = {
  "E-001": [Level0Keys],
  "E-006": [ReaderMatrix],
  "E-007": [DormantChannel],
  "E-009": [S1devKeys],
  "F-002": [Level0Keys],
  "F-003": [ReaderMatrix],
  "F-005": [DormantChannel],
};

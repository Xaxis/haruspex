import path from "node:path";
import { Marked, type Tokens } from "marked";
import { postmortems, REPO_URL } from "./repo";

const pmToHypothesis = new Map(postmortems().map((p) => [p.id, p.hypothesis]));

/** A link in a repository file, as a site route when the site has a page for it, else on GitHub. */
export function resolveHref(href: string, source: string): string {
  if (/^(https?:|mailto:|#|\/)/.test(href)) return href;
  const [rel = "", hash] = href.split("#");
  const abs = path.posix.normalize(path.posix.join(path.posix.dirname(source), rel)).replace(/\/$/, "");
  const anchor = hash ? `#${hash}` : "";
  let m: RegExpExecArray | null;
  if ((m = /^experiments\/(E-\d+)[^/]*(?:\/result\.md)?$/.exec(abs))) return `/experiments/${m[1]}${anchor}`;
  if ((m = /^research\/findings\/(F-\d+)[^/]*\.md$/.exec(abs))) return `/findings/${m[1]}`;
  if (/^research\/findings(\/README\.md)?$/.test(abs)) return "/findings";
  if ((m = /^research\/hypotheses\/(H-\d+)[^/]*\.md$/.exec(abs))) return `/approaches/${m[1]}`;
  if ((m = /^research\/postmortems\/(PM-\d+)[^/]*\.md$/.exec(abs))) {
    const h = pmToHypothesis.get(m[1] ?? "");
    if (h) return `/approaches/${h}#postmortem`;
  }
  if (/^research\/(approaches\.md|hypotheses|postmortems)/.test(abs)) return "/approaches";
  if (abs === "research/ladder.md") return "/ladder";
  if (abs.startsWith("research/log")) return "/log";
  if (abs === "research/bibliography.toml") return "/references";
  const kind = path.posix.extname(abs) ? "blob" : "tree";
  return `${REPO_URL}/${kind}/main/${abs}${anchor}`;
}

/** [@key] citations become links to the reference list; code spans are left alone. */
function citations(md: string): string {
  return md
    .split(/(`[^`]*`)/)
    .map((seg, i) => (i % 2 ? seg : seg.replace(/\[@([\w-]+)\]/g, (_, key: string) => `<a class="cite" href="/references#${key}">${key}</a>`)))
    .join("");
}

function marked(source: string): Marked {
  return new Marked({
    gfm: true,
    walkTokens(token) {
      if (token.type === "link") {
        const t = token as Tokens.Link;
        t.href = resolveHref(t.href, source);
      }
    },
    renderer: {
      link({ href, title, tokens }) {
        const text = this.parser.parseInline(tokens);
        const ext = /^https?:/.test(href) ? ' rel="noopener"' : "";
        return `<a href="${href}"${title ? ` title="${title}"` : ""}${ext}>${text}</a>`;
      },
      table(token) {
        // tables scroll sideways on narrow screens instead of widening the page
        const head = token.header.map((c) => `<th${c.align ? ` style="text-align:${c.align}"` : ""}>${this.parser.parseInline(c.tokens)}</th>`).join("");
        const rows = token.rows
          .map((r) => `<tr>${r.map((c) => `<td${c.align ? ` style="text-align:${c.align}"` : ""}>${this.parser.parseInline(c.tokens)}</td>`).join("")}</tr>`)
          .join("");
        return `<div class="table"><table><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></div>`;
      },
    },
  });
}

export function renderMarkdown(md: string, source: string): string {
  return marked(source).parse(citations(md), { async: false }) as string;
}

export function renderInline(md: string, source: string): string {
  return marked(source).parseInline(citations(md), { async: false }) as string;
}

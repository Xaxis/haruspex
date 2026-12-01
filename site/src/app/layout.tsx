import type { Metadata } from "next";
import { IBM_Plex_Mono, Source_Serif_4 } from "next/font/google";
import Link from "next/link";
import Script from "next/script";
import { Nav } from "@/components/nav";
import { buildCommit, REPO_URL, status } from "@/lib/repo";
import "./globals.css";

const serif = Source_Serif_4({ subsets: ["latin"], variable: "--font-serif", display: "swap", axes: ["opsz"] });
const mono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-mono", display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL("https://haruspex-five.vercel.app"),
  title: { default: "Haruspex", template: "%s · Haruspex" },
  description: "An open research program on reading a trained network's learned goal from its internals, and verifying the reading.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const commit = buildCommit();
  const s = status();
  return (
    <html lang="en" className={`${serif.variable} ${mono.variable}`}>
      <body>
        <div className="frame">
          <header className="masthead">
            <Link href="/" className="wordmark">
              Haruspex
            </Link>
            <Nav />
          </header>
          <main>{children}</main>
          <footer className="colophon">
            <span>
              Built from <a href={`${REPO_URL}/tree/${commit}`}>{commit.slice(0, 7)}</a>
              {s.updated ? `, status of ${s.updated}` : ""}. Every page is generated from the repository.
            </span>
            <span>
              <a href={REPO_URL}>Source</a> · Text and data CC BY 4.0, code MIT
            </span>
            <span className="privacy">
              Visits are counted without cookies; an IP address only feeds a daily anonymous count and is never
              stored. To opt out, open any page with <code>?ov_ignore=1</code>.
            </span>
          </footer>
        </div>
        <Script src="https://overlook.technology/s.js" data-site="ws_zgfpoh2juw" strategy="afterInteractive" />
      </body>
    </html>
  );
}

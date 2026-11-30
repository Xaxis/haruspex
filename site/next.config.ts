import type { NextConfig } from "next";

// A static site: `next build` writes every page to out/ from the research repository one level up.
// There is no server. Every push to main rebuilds it, so the site is never ahead of the record.
const config: NextConfig = {
  output: "export",
  poweredByHeader: false,
  trailingSlash: false,
  images: { unoptimized: true },
};

export default config;

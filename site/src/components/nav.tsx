"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  ["/ladder", "Ladder"],
  ["/findings", "Findings"],
  ["/approaches", "Approaches"],
  ["/experiments", "Experiments"],
  ["/log", "Log"],
  ["/references", "References"],
  ["/demo", "Demo"],
] as const;

export function Nav() {
  const path = usePathname();
  return (
    <nav className="nav" aria-label="Sections">
      {LINKS.map(([href, label]) => (
        <Link key={href} href={href} aria-current={path === href || path.startsWith(`${href}/`) ? "page" : undefined}>
          {label}
        </Link>
      ))}
    </nav>
  );
}

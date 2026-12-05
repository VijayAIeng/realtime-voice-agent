"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  { href: "/", label: "Assistant" },
  { href: "/models/", label: "Models" },
  { href: "/pipeline/", label: "Pipeline" },
];

export function NavBar() {

  const path = usePathname();

  return (
    <nav className="flex items-center gap-2 border-b border-line bg-surface px-4 py-2">
      <span className="mr-4 text-lg font-bold text-accent">My-bot</span>
      {PAGES.map((page) => {
        const current = path === page.href || `${path}/` === page.href;

        return (
          <Link
            key={page.href}
            href={page.href}
            aria-current={current ? "page" : undefined}
            className={`rounded-lg px-3 py-1 text-sm ${current ? "bg-line" : "text-muted"}`}
          >
            {page.label}
          </Link>
        );
      })}
    </nav>
  );
}

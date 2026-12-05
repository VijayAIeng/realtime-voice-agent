import type { Metadata } from "next";
import type { ReactNode } from "react";

import { NavBar } from "@/components/NavBar";

import "./globals.css";

export const metadata: Metadata = {
  title: "My-bot Voice Assistant",
  description: "A real time voice assistant that runs on your own computer",
  icons: { icon: "data:," },
};

export default function RootLayout({ children }: { children: ReactNode }) {

  return (
    <html lang="en">
      <body className="flex min-h-dvh flex-col font-sans">
        <NavBar />
        {children}
      </body>
    </html>
  );
}

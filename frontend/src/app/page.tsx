import type { Metadata } from "next";

import { Landing } from "@/components/landing";

export const metadata: Metadata = { title: "Executive Intelligence Dashboard" };

export default function Home() {
  return <Landing />;
}

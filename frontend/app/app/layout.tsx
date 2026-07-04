import type { Metadata } from "next";
import { StepNav } from "@/components/app/StepNav";

export const metadata: Metadata = {
  title: "Grue — votre dossier",
  robots: { index: false },
};

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-dvh flex-col">
      <StepNav />
      <div className="relative min-h-0 flex-1">{children}</div>
    </div>
  );
}

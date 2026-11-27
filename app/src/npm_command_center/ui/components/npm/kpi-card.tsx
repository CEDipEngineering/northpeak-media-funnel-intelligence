import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { ReactNode } from "react";

type Accent = "navy" | "lava" | "green" | "yellow" | "blue";

export function KpiCard({
  label,
  value,
  sub,
  accent = "navy",
  icon,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  accent?: Accent;
  icon?: ReactNode;
}) {
  const border: Record<Accent, string> = {
    navy: "border-l-[#1B3139] dark:border-l-[#8A9BA2]",
    lava: "border-l-[#FF3621]",
    green: "border-l-[#00A972]",
    yellow: "border-l-[#FFAB00]",
    blue: "border-l-[#2272B4]",
  };
  return (
    <Card className={cn("border-l-4 py-0", border[accent])}>
      <CardContent className="p-4">
        <div className="flex items-center justify-between text-xs uppercase tracking-wide text-muted-foreground">
          <span>{label}</span>
          {icon}
        </div>
        <div className="mt-1 text-2xl font-bold tabular-nums">{value}</div>
        {sub && <div className="mt-1 text-xs text-muted-foreground">{sub}</div>}
      </CardContent>
    </Card>
  );
}

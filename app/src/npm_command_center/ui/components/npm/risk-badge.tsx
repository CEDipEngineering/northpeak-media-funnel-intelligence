import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export function RiskBadge({ tier, score }: { tier?: string | null; score?: number | null }) {
  const cls =
    tier === "High"
      ? "bg-[#FF3621]/15 text-[#C42A17] border-[#FF3621]/40 dark:text-[#FF8A75]"
      : tier === "Medium"
        ? "bg-[#FFAB00]/15 text-[#9A6700] border-[#FFAB00]/40 dark:text-[#FFC94D]"
        : "bg-[#00A972]/15 text-[#00734D] border-[#00A972]/40 dark:text-[#4FD3A5]";
  return (
    <Badge variant="outline" className={cn("font-semibold whitespace-nowrap", cls)}>
      {tier ?? "n/a"}
      {score != null && <span className="ml-1 font-normal opacity-80">{Math.round(score * 100)}%</span>}
    </Badge>
  );
}

import SidebarLayout from "@/components/apx/sidebar-layout";
import { createFileRoute, Link, useLocation } from "@tanstack/react-router";
import { cn } from "@/lib/utils";
import { Gauge, ListChecks, MessageSquareText, History } from "lucide-react";
import {
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuItem,
} from "@/components/ui/sidebar";
import { FiltersProvider, useFilters } from "@/components/npm/filters";
import { useMeSuspense } from "@/lib/api";
import selector from "@/lib/selector";
import { Suspense, useEffect } from "react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

export const Route = createFileRoute("/_sidebar")({
  component: () => (
    <FiltersProvider>
      <Layout />
    </FiltersProvider>
  ),
});

// The server enforces the caller's regions (resolved from the Unity Catalog row filter); this picker only narrows.
function RegionPicker() {
  const { region, setRegion } = useFilters();
  const { data: me } = useMeSuspense(selector());
  const regions = me.regions ?? [];
  const single = regions.length === 1 ? regions[0] : null;
  useEffect(() => {
    if (single && region !== single) setRegion(single);
  }, [single, region, setRegion]);
  return (
    <Select
      value={region ?? "all"}
      onValueChange={(v) => setRegion(v === "all" ? null : v)}
      disabled={!!single}
    >
      <SelectTrigger className="w-full">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {!single && (
          <SelectItem value="all">{me.all_regions ? "All regions" : "All my regions"}</SelectItem>
        )}
        {regions.map((r) => (
          <SelectItem key={r} value={r}>
            {r}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function Layout() {
  const location = useLocation();
  const navItems = [
    { to: "/cockpit", label: "Commit Cockpit", icon: <Gauge size={16} /> },
    { to: "/queue", label: "Seller Work Queue", icon: <ListChecks size={16} /> },
    { to: "/ask", label: "Ask NorthPeak (Genie)", icon: <MessageSquareText size={16} /> },
    { to: "/actions", label: "Actions Log", icon: <History size={16} /> },
  ];

  return (
    <SidebarLayout>
      <SidebarGroup>
        <SidebarGroupContent>
          <SidebarMenu>
            {navItems.map((item) => (
              <SidebarMenuItem key={item.to}>
                <Link
                  to={item.to}
                  className={cn(
                    "flex items-center gap-2 p-2 rounded-lg text-sm",
                    location.pathname === item.to
                      ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                      : "text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
                  )}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </Link>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>
      <SidebarGroup>
        <SidebarGroupLabel>Sales region</SidebarGroupLabel>
        <SidebarGroupContent className="px-2">
          <Suspense fallback={<div className="h-9 rounded-md bg-muted animate-pulse" />}>
            <RegionPicker />
          </Suspense>
        </SidebarGroupContent>
      </SidebarGroup>
      <SidebarGroup className="mt-auto">
        <SidebarGroupContent className="px-2 text-[11px] text-muted-foreground leading-snug">
          Salesforce + ad platform data → Lakeflow → Unity Catalog → AI scoring → Lakebase. Refreshed daily.
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarLayout>
  );
}

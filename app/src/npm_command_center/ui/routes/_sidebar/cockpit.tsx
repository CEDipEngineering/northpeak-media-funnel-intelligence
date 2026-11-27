import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, ComposedChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { AlertTriangle, ArrowRight, Target, TrendingDown, Wallet } from "lucide-react";
import {
  useExecBreakdownSuspense, useExecFunnelSuspense, useExecKpisSuspense, useExecRealizationTrendSuspense,
  useExecTopJbpsSuspense,
} from "@/lib/api";
import selector from "@/lib/selector";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Button } from "@/components/ui/button";
import { KpiCard } from "@/components/npm/kpi-card";
import { Section } from "@/components/npm/section";
import { useFilters } from "@/components/npm/filters";
import { COLORS, money, pct } from "@/lib/format";

export const Route = createFileRoute("/_sidebar/cockpit")({
  component: () => <Cockpit />,
});

const FY = "FY27";

function Kpis() {
  const { region } = useFilters();
  const { data: k } = useExecKpisSuspense({ params: { fiscal_year: FY, region }, ...selector() });
  const gap = k.prior_year_realization != null ? k.forecast_realization - k.prior_year_realization : null;
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
      <KpiCard label={`${FY} committed (JBPs)`} value={money(k.committed)} sub={`${k.jbps} won commitments`}
               icon={<Wallet size={14} />} />
      <KpiCard label="Delivered to date" value={money(k.delivered)} accent="blue"
               sub={`${pct(k.realization_to_date)} realized · ${pct(k.commitment_elapsed_pct, 0)} of year elapsed`} />
      <KpiCard label="Forecast commit realization" value={pct(k.forecast_realization)} accent="yellow"
               icon={<Target size={14} />}
               sub={gap != null ? `${gap >= 0 ? "+" : ""}${(gap * 100).toFixed(1)} pts vs FY26 (${pct(k.prior_year_realization)})` : undefined} />
      <KpiCard label="Leakage forecast" value={money(k.leakage_forecast)} accent="lava" icon={<TrendingDown size={14} />}
               sub="committed $ forecast not to deliver" />
      <KpiCard label="Revenue at risk, open campaigns" value={money(k.revenue_at_risk_open)} accent="lava"
               icon={<AlertTriangle size={14} />}
               sub={`${k.high_risk_campaigns} high-risk of ${k.open_campaigns} open: recoverable now`} />
    </div>
  );
}

function RealizationTrend() {
  const { region } = useFilters();
  const { data } = useExecRealizationTrendSuspense({ params: { region }, ...selector() });
  const d = data.map((p) => ({
    fy: p.fiscal_year,
    delivered: p.delivered / 1e6,
    forecast_gap: p.is_forecast ? (p.forecast_delivered - p.delivered) / 1e6 : 0,
    leakage: (p.committed - (p.is_forecast ? p.forecast_delivered : p.delivered)) / 1e6,
    realization: (p.is_forecast ? p.forecast_realization : p.realization) * 100,
  }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <ComposedChart data={d} margin={{ left: 0, right: 10, top: 10 }}>
        <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
        <XAxis dataKey="fy" />
        <YAxis yAxisId="m" tickFormatter={(v) => `$${(v / 1000).toFixed(1)}B`} width={56} />
        <YAxis yAxisId="p" orientation="right" domain={[60, 100]} tickFormatter={(v) => `${v}%`} width={44} />
        <Tooltip formatter={(v: number, n: string) => (n === "Realization %" ? `${v.toFixed(1)}%` : `$${v.toFixed(0)}M`)} />
        <Legend />
        <Bar yAxisId="m" dataKey="delivered" stackId="a" name="Delivered" fill={COLORS.blue} />
        <Bar yAxisId="m" dataKey="forecast_gap" stackId="a" name="Forecast (remaining)" fill="#7FB2DC" />
        <Bar yAxisId="m" dataKey="leakage" stackId="a" name="Leakage" fill={COLORS.lava} />
        <Line yAxisId="p" dataKey="realization" name="Realization %" stroke={COLORS.yellow} strokeWidth={3} dot />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

function Funnel() {
  const { region } = useFilters();
  const { data } = useExecFunnelSuspense({ params: { fiscal_year: FY, region }, ...selector() });
  const paths = ["Standard Reporting", "Incrementality Test", "Clean Room Closed-Loop"];
  const stages = ["C1 - Brief Received", "C2 - Planning", "C3 - Proposal & Measurement", "C4 - IO Negotiation", "C5 - IO Signed"];
  const rows = stages.map((s) => {
    const r: Record<string, number | string> = { stage: s.replace(" - ", " ").replace("Proposal & Measurement", "Proposal") };
    for (const p of paths) {
      const st = data.find((g) => g.measurement_path === p)?.stages.find((x) => x.stage === s);
      r[p] = st?.conversion_rate != null ? Math.round(st.conversion_rate * 1000) / 10 : 0;
      r[`${p}_days`] = st?.median_days ?? 0;
    }
    return r;
  });
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={rows} margin={{ left: 0, right: 10, top: 10 }}>
        <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
        <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
        <YAxis domain={[60, 100]} tickFormatter={(v) => `${v}%`} width={52} />
        <Tooltip formatter={(v: number) => `${v}%`} />
        <Legend />
        <Bar dataKey="Standard Reporting" fill={COLORS.green} />
        <Bar dataKey="Incrementality Test" fill={COLORS.yellow} />
        <Bar dataKey="Clean Room Closed-Loop" fill={COLORS.lava} />
      </BarChart>
    </ResponsiveContainer>
  );
}

function Breakdown() {
  const { region } = useFilters();
  const [by, setBy] = useState<"category" | "sales_region" | "advertiser_tier">("category");
  const { data } = useExecBreakdownSuspense({ params: { by, fiscal_year: FY, region }, ...selector() });
  const d = data.slice(0, 10).map((r) => ({ dim: r.dimension, risk: r.revenue_at_risk_open / 1e6, real: r.forecast_realization }));
  return (
    <div>
      <ToggleGroup type="single" value={by} onValueChange={(v) => v && setBy(v as typeof by)} size="sm" className="mb-2">
        <ToggleGroupItem value="category">Category</ToggleGroupItem>
        <ToggleGroupItem value="sales_region">Region</ToggleGroupItem>
        <ToggleGroupItem value="advertiser_tier">Tier</ToggleGroupItem>
      </ToggleGroup>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={d} layout="vertical" margin={{ left: 30, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
          <XAxis type="number" tickFormatter={(v) => `$${v.toFixed(0)}M`} />
          <YAxis type="category" dataKey="dim" width={130} tick={{ fontSize: 11 }} />
          <Tooltip formatter={(v: number) => `$${v.toFixed(1)}M`} />
          <Bar dataKey="risk" name="Revenue at risk" fill={COLORS.lava}>
            {d.map((_, i) => <Cell key={i} fillOpacity={1 - i * 0.06} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function TopJbps() {
  const { region } = useFilters();
  const { data } = useExecTopJbpsSuspense({ params: { fiscal_year: FY, region, limit: 10 }, ...selector() });
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>JBP</TableHead>
          <TableHead>Seller</TableHead>
          <TableHead className="text-right">Committed</TableHead>
          <TableHead className="text-right">Forecast realization</TableHead>
          <TableHead className="text-right">Revenue at risk</TableHead>
          <TableHead className="text-right">High-risk campaigns</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.map((j) => (
          <TableRow key={j.jbp_id}>
            <TableCell>
              <div className="font-medium">{j.advertiser_name}</div>
              <div className="text-xs text-muted-foreground">{j.category} · {j.sales_region}</div>
            </TableCell>
            <TableCell className="text-sm">{j.seller_name}</TableCell>
            <TableCell className="text-right tabular-nums">{money(j.committed_amount)}</TableCell>
            <TableCell className="text-right tabular-nums">
              <span className={j.forecast_realization < 0.75 ? "text-[#FF3621] font-semibold" : ""}>{pct(j.forecast_realization)}</span>
            </TableCell>
            <TableCell className="text-right tabular-nums font-semibold">{money(j.revenue_at_risk_open)}</TableCell>
            <TableCell className="text-right tabular-nums">{j.high_risk_campaigns}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function Cockpit() {
  const { region } = useFilters();
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold">Commit-to-Spend Cockpit · {FY}</h1>
          <p className="text-sm text-muted-foreground">
            How much of what brands committed will actually turn into delivered media, and where it is leaking.{" "}
            {region ? `Region: ${region}.` : "All regions."}
          </p>
        </div>
        <Button asChild>
          <Link to="/queue">
            Open the seller work queue <ArrowRight className="ml-1 h-4 w-4" />
          </Link>
        </Button>
      </div>
      <Section height="h-28"><Kpis /></Section>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Commit realization by fiscal year</CardTitle>
            <CardDescription>Delivered spend vs. JBP commitments. FY27 includes the model forecast.</CardDescription>
          </CardHeader>
          <CardContent><Section height="h-64"><RealizationTrend /></Section></CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Stage conversion by measurement path · {FY}</CardTitle>
            <CardDescription>Clean-room closed-loop campaigns convert worse at Proposal, where most leakage starts.</CardDescription>
          </CardHeader>
          <CardContent><Section height="h-64"><Funnel /></Section></CardContent>
        </Card>
      </div>
      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Where the recoverable revenue is</CardTitle>
            <CardDescription>Revenue at risk in open campaigns (budget × model risk).</CardDescription>
          </CardHeader>
          <CardContent><Section height="h-64"><Breakdown /></Section></CardContent>
        </Card>
        <Card className="lg:col-span-3">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">JBPs with the most revenue at risk</CardTitle>
            <CardDescription>Prioritize these brand conversations this week.</CardDescription>
          </CardHeader>
          <CardContent><Section height="h-64"><TopJbps /></Section></CardContent>
        </Card>
      </div>
    </div>
  );
}

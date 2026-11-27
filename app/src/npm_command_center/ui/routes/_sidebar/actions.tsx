import { createFileRoute } from "@tanstack/react-router";
import { History } from "lucide-react";
import { useRecentActionsSuspense } from "@/lib/api";
import selector from "@/lib/selector";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Section } from "@/components/npm/section";
import { money } from "@/lib/format";

export const Route = createFileRoute("/_sidebar/actions")({
  component: () => <ActionsPage />,
});

function ActionsTable() {
  const { data } = useRecentActionsSuspense({ params: { limit: 100 }, ...selector() });
  if (!data.length) return <p className="text-sm text-muted-foreground">No actions logged yet.</p>;
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>When</TableHead>
          <TableHead>Campaign</TableHead>
          <TableHead>Action</TableHead>
          <TableHead>Note</TableHead>
          <TableHead className="text-right">Risk at action</TableHead>
          <TableHead className="text-right">$ at risk</TableHead>
          <TableHead>AI draft</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.map((a) => (
          <TableRow key={a.action_id}>
            <TableCell className="text-xs whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</TableCell>
            <TableCell>
              <div className="font-medium text-sm">{a.advertiser_name}</div>
              <div className="text-xs text-muted-foreground">{a.campaign_name}</div>
            </TableCell>
            <TableCell><Badge variant="outline">{a.action_type.replace(/_/g, " ")}</Badge></TableCell>
            <TableCell className="text-xs max-w-72">{a.note}</TableCell>
            <TableCell className="text-right tabular-nums">{a.risk_score_at_action != null ? `${Math.round(a.risk_score_at_action * 100)}%` : "–"}</TableCell>
            <TableCell className="text-right tabular-nums">{money(a.revenue_at_risk_at_action)}</TableCell>
            <TableCell className="text-xs">{a.ai_draft_used ? "yes" : "no"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function ActionsPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><History className="h-6 w-6" /> Actions Log</h1>
        <p className="text-sm text-muted-foreground">
          Every seller action is written to Lakebase in real time and replicated to the lakehouse, so we can measure
          which interventions actually save campaigns.
        </p>
      </div>
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Latest seller actions</CardTitle>
          <CardDescription>Source: Lakebase table app.seller_actions</CardDescription>
        </CardHeader>
        <CardContent><Section height="h-64"><ActionsTable /></Section></CardContent>
      </Card>
    </div>
  );
}

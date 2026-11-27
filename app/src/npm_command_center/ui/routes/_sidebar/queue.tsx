import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Bot, CheckCircle2, Flag, Mail, NotebookPen, Sparkles, TriangleAlert } from "lucide-react";
import {
  useDraftNextStep, useGetCampaignSuspense, useListSellersSuspense, useLogAction, useMeSuspense, useWorkQueueSuspense,
  type DraftOut, type QueueItem,
} from "@/lib/api";
import selector from "@/lib/selector";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { KpiCard } from "@/components/npm/kpi-card";
import { RiskBadge } from "@/components/npm/risk-badge";
import { Section } from "@/components/npm/section";
import { useFilters } from "@/components/npm/filters";
import { days, money } from "@/lib/format";

export const Route = createFileRoute("/_sidebar/queue")({
  component: () => <QueuePage />,
});

function SellerPicker() {
  const { region, sellerId, setSellerId } = useFilters();
  const { data } = useListSellersSuspense({ params: { region }, ...selector() });
  const { data: me } = useMeSuspense(selector());
  return (
    <Select value={sellerId ?? "all"} onValueChange={(v) => setSellerId(v === "all" ? null : v)}>
      <SelectTrigger className="w-72">
        <SelectValue />
      </SelectTrigger>
      <SelectContent className="max-h-80">
        <SelectItem value="all">
          {me.all_regions ? "Sales leadership view (all sellers)" : "All sellers in my region"}
        </SelectItem>
        {data.map((s) => (
          <SelectItem key={s.seller_id} value={s.seller_id}>
            {s.seller_name} · {s.sales_region}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function QueueTable({ onOpen }: { onOpen: (id: string) => void }) {
  const { region, sellerId } = useFilters();
  const [tier, setTier] = useState<string | null>(null);
  const { data } = useWorkQueueSuspense({
    params: { region, seller_id: sellerId, risk_tier: tier, limit: sellerId ? 100 : 60 },
    ...selector(),
  });
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-3">
        <KpiCard label="Open campaigns in scope" value={data.total_open.toLocaleString()} sub={data.scope} />
        <KpiCard label="Revenue at risk" value={money(data.total_revenue_at_risk)} accent="lava"
                 sub="budget × probability the campaign stalls or is lost" />
        <KpiCard label="High-risk campaigns" value={data.high_risk} accent="yellow" sub="act on these this week" />
      </div>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-2">
          <CardTitle className="text-base">Ranked by revenue at risk</CardTitle>
          <Select value={tier ?? "all"} onValueChange={(v) => setTier(v === "all" ? null : v)}>
            <SelectTrigger className="w-40"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All risk tiers</SelectItem>
              <SelectItem value="High">High risk</SelectItem>
              <SelectItem value="Medium">Medium risk</SelectItem>
              <SelectItem value="Low">Low risk</SelectItem>
            </SelectContent>
          </Select>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Campaign</TableHead>
                <TableHead>Stage</TableHead>
                <TableHead className="text-right">Budget</TableHead>
                <TableHead>Risk</TableHead>
                <TableHead className="text-right">At risk</TableHead>
                <TableHead>Why (model + notes)</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((i) => (
                <TableRow key={i.campaign_id} className="cursor-pointer" onClick={() => onOpen(i.campaign_id)}>
                  <TableCell className="max-w-64">
                    <div className="font-medium truncate">{i.advertiser_name}</div>
                    <div className="text-xs text-muted-foreground truncate">{i.campaign_name}</div>
                    {!sellerId && <div className="text-xs text-muted-foreground">{i.seller_name} · {i.sales_region}</div>}
                  </TableCell>
                  <TableCell className="text-xs whitespace-nowrap">
                    {i.stage}
                    <div className="text-muted-foreground">{days(i.days_in_current_stage)} in stage</div>
                  </TableCell>
                  <TableCell className="text-right tabular-nums">{money(i.planned_budget)}</TableCell>
                  <TableCell><RiskBadge tier={i.risk_tier} score={i.risk_score} /></TableCell>
                  <TableCell className="text-right tabular-nums font-semibold">{money(i.revenue_at_risk)}</TableCell>
                  <TableCell className="text-xs max-w-80">
                    {i.ai_blocker && (
                      <Badge variant="secondary" className="mb-1"><Bot className="h-3 w-3 mr-1" />{i.ai_blocker}</Badge>
                    )}
                    <div className="text-muted-foreground">{i.driver_1}</div>
                  </TableCell>
                  <TableCell className="text-xs">
                    {i.last_action ? (
                      <Badge variant="outline" className="text-[#00734D] border-[#00A972]/50">
                        <CheckCircle2 className="h-3 w-3 mr-1" />{i.last_action.replace(/_/g, " ")}
                      </Badge>
                    ) : (
                      <span className="text-muted-foreground">new</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function Fact({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <div className="text-[11px] uppercase text-muted-foreground">{label}</div>
      <div className="text-sm font-medium">{value}</div>
    </div>
  );
}

function CampaignDetail({ id }: { id: string }) {
  const qc = useQueryClient();
  const { data } = useGetCampaignSuspense({ params: { campaign_id: id }, ...selector() });
  const c: QueueItem = data.item;
  const [note, setNote] = useState("");
  const [draft, setDraft] = useState<DraftOut | null>(null);
  const draftM = useDraftNextStep({ mutation: { onSuccess: (r) => setDraft(r.data), onError: (e) => toast.error(String(e)) } });
  const actM = useLogAction({
    mutation: {
      onSuccess: (r) => {
        toast.success(`Saved to Lakebase: ${r.data.action_type.replace(/_/g, " ")}`);
        setNote("");
        qc.invalidateQueries({ queryKey: ["/api/campaigns/{campaign_id}"] });
        qc.invalidateQueries();
      },
      onError: (e) => toast.error(String(e)),
    },
  });
  const act = (action_type: "acknowledged" | "next_step_logged" | "escalated" | "dismissed") =>
    actM.mutate({ params: { campaign_id: id }, data: { action_type, note: note || null, ai_draft_used: !!draft } });

  return (
    <div className="space-y-4 px-4 pb-6">
      <div className="flex items-center gap-2">
        <RiskBadge tier={c.risk_tier} score={c.risk_score} />
        <span className="text-sm text-muted-foreground">{money(c.revenue_at_risk)} at risk of {money(c.planned_budget)}</span>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Fact label="Stage" value={`${c.stage} · ${days(c.days_in_current_stage)}`} />
        <Fact label="Flight" value={`${c.flight_start ?? "–"} → ${c.flight_end ?? "–"}`} />
        <Fact label="Ad product" value={c.ad_product} />
        <Fact label="Measurement" value={c.measurement_path} />
        <Fact label="Last activity" value={c.days_since_last_activity == null ? "None logged yet" : `${days(c.days_since_last_activity)} ago · ${c.activities_14d ?? 0} in 14d`} />
        <Fact label="CRM health (seller)" value={c.seller_health ?? "–"} />
      </div>
      <Separator />
      <div>
        <div className="text-sm font-semibold flex items-center gap-1"><TriangleAlert className="h-4 w-4 text-[#FF3621]" /> Why the model flags it</div>
        <ul className="mt-1 list-disc pl-5 text-sm space-y-0.5">
          {[c.driver_1, c.driver_2, c.driver_3].filter(Boolean).map((d) => <li key={d}>{d}</li>)}
        </ul>
        {c.protective_factor && <p className="text-xs text-muted-foreground mt-1">Working in its favor: {c.protective_factor}</p>}
      </div>
      <div>
        <div className="text-sm font-semibold flex items-center gap-1"><Bot className="h-4 w-4" /> What the notes say (AI)</div>
        <p className="text-sm mt-1">{c.latest_note_summary ?? "No recent notes."}</p>
        <div className="flex gap-2 mt-1">
          {c.ai_blocker && <Badge variant="secondary">Blocker: {c.ai_blocker}</Badge>}
          {c.latest_note_sentiment && <Badge variant="outline">Sentiment: {c.latest_note_sentiment}</Badge>}
          {!c.seller_tagged_blocker && c.ai_blocker && <Badge variant="outline" className="border-[#FFAB00]/60">Not tagged in CRM</Badge>}
        </div>
      </div>
      <div className="rounded-lg border bg-muted/40 p-3">
        <div className="text-sm font-semibold">Recommended next action</div>
        <p className="text-sm mt-1">{c.recommended_action}</p>
        <Button size="sm" className="mt-2" onClick={() => draftM.mutate({ params: { campaign_id: id } })} disabled={draftM.isPending}>
          <Sparkles className="h-4 w-4 mr-1" /> {draftM.isPending ? "Drafting with Claude…" : "Draft plan + email with AI"}
        </Button>
      </div>
      {draft && (
        <Card>
          <CardContent className="space-y-2 p-3 text-sm">
            <div className="font-semibold">This week's plan</div>
            <p className="whitespace-pre-wrap">{draft.plan}</p>
            <Separator />
            <div className="font-semibold flex items-center gap-1"><Mail className="h-4 w-4" /> {draft.email_subject}</div>
            <p className="whitespace-pre-wrap text-muted-foreground">{draft.email_body}</p>
            <p className="text-[11px] text-muted-foreground">Drafted by {draft.model} from governed campaign facts. Review before sending.</p>
          </CardContent>
        </Card>
      )}
      <Separator />
      <div className="space-y-2">
        <div className="text-sm font-semibold">Log what you did</div>
        <Textarea placeholder="e.g. Booked measurement design session with brand insights team for Tuesday" value={note}
                  onChange={(e) => setNote(e.target.value)} />
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={() => act("acknowledged")} disabled={actM.isPending}>
            <CheckCircle2 className="h-4 w-4 mr-1" /> Acknowledge
          </Button>
          <Button size="sm" onClick={() => act("next_step_logged")} disabled={actM.isPending || !note}>
            <NotebookPen className="h-4 w-4 mr-1" /> Log next step
          </Button>
          <Button size="sm" variant="outline" className="border-[#FF3621] text-[#C42A17] hover:bg-[#FF3621]/10" onClick={() => act("escalated")} disabled={actM.isPending}>
            <Flag className="h-4 w-4 mr-1" /> Escalate to Deal Desk
          </Button>
        </div>
      </div>
      {data.actions.length > 0 && (
        <div>
          <div className="text-sm font-semibold">History</div>
          <ul className="text-xs space-y-1 mt-1">
            {data.actions.map((a) => (
              <li key={a.action_id} className="border-l-2 pl-2">
                <span className="font-medium">{a.action_type.replace(/_/g, " ")}</span> ·{" "}
                {new Date(a.created_at).toLocaleString()} · {a.actor_email}
                {a.note && <div className="text-muted-foreground">{a.note}</div>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function QueuePage() {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold">Seller Work Queue</h1>
          <p className="text-sm text-muted-foreground">
            Every open campaign, scored daily for the risk it stalls or is lost before IO. Worked top-down, this is where recoverable revenue sits.
          </p>
        </div>
        <Section height="h-10"><SellerPicker /></Section>
      </div>
      <Section height="h-96"><QueueTable onOpen={setOpen} /></Section>
      <Sheet open={!!open} onOpenChange={(o) => !o && setOpen(null)}>
        <SheetContent className="w-full sm:max-w-xl overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Campaign</SheetTitle>
            <SheetDescription>Model score, AI note insight and next best action</SheetDescription>
          </SheetHeader>
          {open && <Section height="h-96"><CampaignDetail id={open} /></Section>}
        </SheetContent>
      </Sheet>
    </div>
  );
}

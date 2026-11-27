import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { toast } from "sonner";
import { Code2, MessageSquareText, Send, ShieldCheck } from "lucide-react";
import { useAskGenie, type GenieAnswerOut } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export const Route = createFileRoute("/_sidebar/ask")({
  component: () => <Ask />,
});

const STARTERS = [
  "What is our forecast commit realization for FY27 by category?",
  "Which 10 JBPs have the most revenue at risk right now and who owns them?",
  "How does stage conversion at C3 compare between clean room and standard measurement in FY27?",
  "Which blockers appear most in seller notes for high-risk open campaigns?",
  "Which sellers have the most high-risk open campaigns in the East region?",
];

type Turn = { q: string; a?: GenieAnswerOut; error?: string };

function Answer({ a }: { a: GenieAnswerOut }) {
  const [showSql, setShowSql] = useState(false);
  return (
    <div className="space-y-2">
      {a.text && <p className="text-sm whitespace-pre-wrap">{a.text}</p>}
      {(a.columns ?? []).length > 0 && (
        <div className="max-h-80 overflow-auto rounded border">
          <Table>
            <TableHeader>
              <TableRow>{(a.columns ?? []).map((c) => <TableHead key={c}>{c}</TableHead>)}</TableRow>
            </TableHeader>
            <TableBody>
              {(a.rows ?? []).slice(0, 50).map((r, i) => (
                <TableRow key={i}>{r.map((v, j) => <TableCell key={j} className="text-xs tabular-nums">{String(v ?? "")}</TableCell>)}</TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <Badge variant="outline"><ShieldCheck className="h-3 w-3 mr-1" />{a.identity.startsWith("user") ? "Ran as you: Unity Catalog row filters applied" : "Ran as app"}</Badge>
        {a.sql && (
          <Button variant="ghost" size="sm" onClick={() => setShowSql((s) => !s)}>
            <Code2 className="h-3 w-3 mr-1" />{showSql ? "Hide" : "Show"} SQL
          </Button>
        )}
      </div>
      {showSql && a.sql && <pre className="text-xs bg-muted p-2 rounded overflow-auto">{a.sql}</pre>}
    </div>
  );
}

function Ask() {
  const [q, setQ] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [conv, setConv] = useState<string | null>(null);
  const m = useAskGenie();

  const send = (question: string) => {
    if (!question.trim()) return;
    setTurns((t) => [...t, { q: question }]);
    setQ("");
    m.mutate(
      { params: {}, data: { question, conversation_id: conv } },
      {
        onSuccess: (r) => {
          setConv(r.data.conversation_id);
          setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, a: r.data } : x)));
        },
        onError: (e) => {
          toast.error("Genie could not answer");
          setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, error: String(e) } : x)));
        },
      },
    );
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><MessageSquareText className="h-6 w-6" /> Ask NorthPeak</h1>
        <p className="text-sm text-muted-foreground">
          Plain-English questions over governed ad-sales data (Genie). Answers use the same KPI definitions as the cockpit.
        </p>
      </div>
      {turns.length === 0 && (
        <div className="grid gap-2 md:grid-cols-2">
          {STARTERS.map((s) => (
            <button key={s} onClick={() => send(s)} className="text-left rounded-lg border p-3 text-sm hover:bg-accent">
              {s}
            </button>
          ))}
        </div>
      )}
      <div className="space-y-3">
        {turns.map((t, i) => (
          <Card key={i}>
            <CardContent className="space-y-2 p-4">
              <div className="text-sm font-semibold">{t.q}</div>
              {t.a ? <Answer a={t.a} /> : t.error ? <p className="text-sm text-destructive">{t.error}</p> :
                <p className="text-sm text-muted-foreground animate-pulse">Genie is writing SQL and querying the lakehouse…</p>}
            </CardContent>
          </Card>
        ))}
      </div>
      <form className="flex gap-2 sticky bottom-0 bg-background py-2" onSubmit={(e) => { e.preventDefault(); send(q); }}>
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask about commitments, funnel, blockers, sellers…" />
        <Button type="submit" disabled={m.isPending}><Send className="h-4 w-4" /></Button>
        {conv && <Button type="button" variant="outline" onClick={() => { setConv(null); setTurns([]); }}>New chat</Button>}
      </form>
    </div>
  );
}

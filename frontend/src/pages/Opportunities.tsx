import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import { api, Opportunity } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, Badge, ScoreBar, EmptyState } from "../components/ui";
import { ChevronDown, ChevronRight, FileText, X } from "lucide-react";

const ACTION_COLOR: Record<string, string> = {
  create_new_article: "green", improve_existing_page: "blue",
  add_faq_section: "indigo", add_internal_links: "slate", skip: "rose",
};

function Row({ o, pid }: { o: Opportunity; pid: number }) {
  const qc = useQueryClient();
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const skip = useMutation({
    mutationFn: () => api.skipOpportunity(o.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["opportunities", pid] }),
  });
  const brief = useMutation({
    mutationFn: () => api.briefFromOpportunity(o.id),
    onSuccess: (b) => nav(`/projects/${pid}/briefs/${b.id}`),
  });

  return (
    <>
      <tr className="hover:bg-slate-50 border-t border-slate-100">
        <td className="px-3 py-3">
          <button onClick={() => setOpen(!open)} className="text-slate-400 hover:text-slate-700">
            {open ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </button>
        </td>
        <td className="px-2 py-3 max-w-xs">
          <div className="font-medium text-slate-800 truncate">{o.title}</div>
          <div className="text-xs text-slate-400 truncate">{o.primary_query}</div>
        </td>
        <td className="px-3"><Badge color="slate">{o.opportunity_type?.replace(/_/g, " ")}</Badge></td>
        <td className="px-3"><Badge color={ACTION_COLOR[o.recommended_action || ""] || "slate"}>{o.recommended_action?.replace(/_/g, " ")}</Badge></td>
        <td className="px-3 w-40"><ScoreBar value={o.priority_score} /></td>
        <td className="px-3 text-xs tabular-nums text-slate-500">{Math.round(o.business_relevance_score)}</td>
        <td className="px-3"><Badge color={o.status === "skipped" ? "rose" : o.status === "briefed" ? "indigo" : "blue"}>{o.status}</Badge></td>
        <td className="px-3">
          <div className="flex gap-1 justify-end">
            {o.status !== "briefed" && o.recommended_action !== "skip" && (
              <Button size="sm" onClick={() => brief.mutate()} disabled={brief.isPending} title="Generate brief">
                <FileText className="w-3.5 h-3.5" /> Brief
              </Button>
            )}
            {o.status !== "skipped" && (
              <Button size="sm" variant="ghost" onClick={() => skip.mutate()} title="Skip"><X className="w-3.5 h-3.5" /></Button>
            )}
          </div>
        </td>
      </tr>
      {open && (
        <tr className="bg-slate-50/60">
          <td colSpan={8} className="px-6 py-3">
            <div className="grid md:grid-cols-2 gap-4 text-sm">
              <div>
                <div className="text-xs font-semibold text-slate-500 mb-1">Why recommended</div>
                <pre className="whitespace-pre-wrap text-slate-700 font-sans text-sm">{o.reason}</pre>
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-500 mb-1">Scores</div>
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2"><span className="w-32 text-slate-500 text-xs">Priority</span><ScoreBar value={o.priority_score} /></div>
                  <div className="flex items-center gap-2"><span className="w-32 text-slate-500 text-xs">Difficulty</span><ScoreBar value={o.difficulty_score} /></div>
                  <div className="flex items-center gap-2"><span className="w-32 text-slate-500 text-xs">Business relevance</span><ScoreBar value={o.business_relevance_score} /></div>
                  <div className="flex items-center gap-2"><span className="w-32 text-slate-500 text-xs">Content gap</span><ScoreBar value={o.content_gap_score} /></div>
                </div>
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

export default function Opportunities() {
  const { id } = useParams();
  const pid = Number(id);
  const [status, setStatus] = useState<string | undefined>(undefined);
  const { data, isLoading } = useQuery({
    queryKey: ["opportunities", pid, status],
    queryFn: () => api.listOpportunities(pid, status),
  });

  return (
    <Layout>
      <PageHeader
        title="Opportunities"
        subtitle="Detected SEO opportunities, scored and explained."
        actions={
          <div className="flex gap-1">
            {[undefined, "new", "briefed", "skipped"].map((s) => (
              <Button key={s || "all"} size="sm" variant={status === s ? "primary" : "secondary"} onClick={() => setStatus(s)}>
                {s || "all"}
              </Button>
            ))}
          </div>
        }
      />
      {isLoading ? (
        <Spinner />
      ) : !data || data.length === 0 ? (
        <EmptyState title="No opportunities yet" hint="Run classification then detect opportunities from the project overview." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
                <tr>
                  <th className="w-8"></th>
                  <th className="text-left px-2 py-2.5">Title</th>
                  <th className="text-left px-3">Type</th>
                  <th className="text-left px-3">Action</th>
                  <th className="text-left px-3">Priority</th>
                  <th className="text-left px-3">Rel.</th>
                  <th className="text-left px-3">Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.map((o) => <Row key={o.id} o={o} pid={pid} />)}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </Layout>
  );
}

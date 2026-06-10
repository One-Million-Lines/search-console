import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import { api, Cluster } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, Badge, EmptyState } from "../components/ui";
import { FileText, Boxes } from "lucide-react";

function ClusterCard({ c, pid }: { c: Cluster; pid: number }) {
  const nav = useNavigate();
  const qc = useQueryClient();
  const brief = useMutation({
    mutationFn: () => api.briefFromCluster(c.id),
    onSuccess: (b) => nav(`/projects/${pid}/briefs/${b.id}`),
  });

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <Boxes className="w-4 h-4 text-brand-600 shrink-0" />
            <h3 className="font-semibold text-slate-900 truncate">{c.suggested_article_title || c.name}</h3>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">primary: {c.primary_query}</p>
        </div>
        <Badge color={c.status === "briefed" ? "indigo" : "blue"}>{c.status}</Badge>
      </div>

      <div className="mt-3 flex flex-wrap gap-1">
        {c.queries.map((q, i) => <Badge key={i} color="slate">{q}</Badge>)}
      </div>

      <div className="mt-3 flex items-center gap-2 text-xs text-slate-500">
        {c.main_intent && <Badge color="blue">{c.main_intent}</Badge>}
        {c.recommended_action && <Badge color="green">{c.recommended_action.replace(/_/g, " ")}</Badge>}
      </div>

      {c.reason_for_grouping && <p className="text-xs text-slate-500 mt-3 italic">{c.reason_for_grouping}</p>}

      <div className="mt-4">
        {c.recommended_action !== "skip" && (
          <Button size="sm" onClick={() => brief.mutate()} disabled={brief.isPending}>
            <FileText className="w-3.5 h-3.5" /> {brief.isPending ? "Generating…" : "Generate brief"}
          </Button>
        )}
      </div>
    </Card>
  );
}

export default function Clusters() {
  const { id } = useParams();
  const pid = Number(id);
  const { data, isLoading } = useQuery({ queryKey: ["clusters", pid], queryFn: () => api.listClusters(pid) });

  return (
    <Layout>
      <PageHeader title="Topic Clusters" subtitle="Similar queries grouped into single content topics — one article per cluster." />
      {isLoading ? (
        <Spinner />
      ) : !data || data.length === 0 ? (
        <EmptyState title="No clusters yet" hint="Run 'Cluster topics' from the project overview after classifying queries." />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data.map((c) => <ClusterCard key={c.id} c={c} pid={pid} />)}
        </div>
      )}
    </Layout>
  );
}

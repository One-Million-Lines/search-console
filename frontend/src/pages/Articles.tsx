import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Spinner, StatusBadge, ScoreBar, EmptyState } from "../components/ui";
import { Newspaper } from "lucide-react";

export default function Articles() {
  const { id } = useParams();
  const pid = Number(id);
  const { data, isLoading } = useQuery({ queryKey: ["articles", pid], queryFn: () => api.listArticles(pid) });

  return (
    <Layout>
      <PageHeader title="Articles" subtitle="Generated drafts — review, edit, approve and export." />
      {isLoading ? (
        <Spinner />
      ) : !data || data.length === 0 ? (
        <EmptyState title="No articles yet" hint="Generate an article from a brief." />
      ) : (
        <Card className="divide-y divide-slate-100">
          {data.map((a) => (
            <Link key={a.id} to={`/projects/${pid}/articles/${a.id}`} className="flex items-center justify-between px-5 py-3.5 hover:bg-slate-50 gap-4">
              <div className="min-w-0 flex items-center gap-2">
                <Newspaper className="w-4 h-4 text-brand-600 shrink-0" />
                <div className="min-w-0">
                  <div className="font-medium text-slate-800 truncate">{a.title}</div>
                  <div className="text-xs text-slate-400">{a.markdown_content.split(/\s+/).length} words</div>
                </div>
              </div>
              <div className="flex items-center gap-4 shrink-0">
                <div className="hidden md:block w-28"><ScoreBar value={a.quality_score} label="qual" /></div>
                <div className="hidden md:block w-28"><ScoreBar value={a.seo_score} label="seo" /></div>
                <StatusBadge status={a.status} />
              </div>
            </Link>
          ))}
        </Card>
      )}
    </Layout>
  );
}

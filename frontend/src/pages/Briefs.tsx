import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Spinner, Badge, EmptyState } from "../components/ui";
import { FileText } from "lucide-react";

export default function Briefs() {
  const { id } = useParams();
  const pid = Number(id);
  const { data, isLoading } = useQuery({ queryKey: ["briefs", pid], queryFn: () => api.listBriefs(pid) });

  return (
    <Layout>
      <PageHeader title="Content Briefs" subtitle="Structured article plans generated from clusters and opportunities." />
      {isLoading ? (
        <Spinner />
      ) : !data || data.length === 0 ? (
        <EmptyState title="No briefs yet" hint="Generate a brief from a topic cluster or opportunity." />
      ) : (
        <Card className="divide-y divide-slate-100">
          {data.map((b) => (
            <Link key={b.id} to={`/projects/${pid}/briefs/${b.id}`} className="flex items-center justify-between px-5 py-3.5 hover:bg-slate-50">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-brand-600 shrink-0" />
                  <span className="font-medium text-slate-800 truncate">{b.title}</span>
                </div>
                <span className="text-xs text-slate-400">{b.primary_keyword} · {b.outline.length} sections · {b.faq.length} FAQs</span>
              </div>
              <Badge color={b.status === "approved" ? "green" : "slate"}>{b.status}</Badge>
            </Link>
          ))}
        </Card>
      )}
    </Layout>
  );
}

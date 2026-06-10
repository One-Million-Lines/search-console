import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Spinner, Badge } from "../components/ui";
import { FolderKanban, Target, FileClock, Send, Search, Boxes } from "lucide-react";

function Stat({ icon: Icon, label, value, color }: any) {
  return (
    <Card className="p-5">
      <div className="flex items-center gap-3">
        <div className={`p-2.5 rounded-lg ${color}`}><Icon className="w-5 h-5" /></div>
        <div>
          <div className="text-2xl font-bold text-slate-900 tabular-nums">{value}</div>
          <div className="text-xs text-slate-500">{label}</div>
        </div>
      </div>
    </Card>
  );
}

export default function Dashboard() {
  const { data, isLoading } = useQuery({ queryKey: ["dashboard"], queryFn: api.dashboard });
  const { data: health } = useQuery({ queryKey: ["health"], queryFn: api.health });

  return (
    <Layout>
      <PageHeader
        title="Dashboard"
        subtitle="Turn Search Console visibility into useful content."
        actions={
          health && (
            <div className="flex gap-2">
              <Badge color={health.llm_mode === "llm" ? "green" : "amber"}>AI: {health.llm_mode}</Badge>
              <Badge color="indigo">GSC: {health.gsc_mode}</Badge>
            </div>
          )
        }
      />
      {isLoading ? (
        <Spinner />
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <Stat icon={FolderKanban} label="Projects" value={data.total_projects} color="bg-brand-100 text-brand-700" />
            <Stat icon={Target} label="New opportunities" value={data.new_opportunities} color="bg-sky-100 text-sky-700" />
            <Stat icon={FileClock} label="Drafts to review" value={data.drafts_waiting} color="bg-amber-100 text-amber-700" />
            <Stat icon={Send} label="Articles exported" value={data.articles_exported} color="bg-emerald-100 text-emerald-700" />
            <Stat icon={Search} label="Queries imported" value={data.total_queries} color="bg-slate-100 text-slate-700" />
            <Stat icon={Boxes} label="Topic clusters" value={data.total_clusters} color="bg-brand-100 text-brand-700" />
          </div>

          <h2 className="text-lg font-semibold text-slate-900 mt-8 mb-3">Recent runs</h2>
          {data.recent_runs.length === 0 ? (
            <Card className="p-6 text-sm text-slate-500">No import runs yet. Create a project to begin.</Card>
          ) : (
            <Card className="divide-y divide-slate-100">
              {data.recent_runs.map((r: any) => (
                <Link key={r.id} to={`/projects/${r.project_id}`} className="flex items-center justify-between px-5 py-3 hover:bg-slate-50">
                  <span className="text-sm text-slate-700">
                    Import #{r.id} · <span className="text-slate-400">{r.source}</span> · {r.rows_imported} rows
                  </span>
                  <span className="text-xs text-slate-400">{new Date(r.created_at).toLocaleString()}</span>
                </Link>
              ))}
            </Card>
          )}
        </>
      )}
    </Layout>
  );
}

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, Badge, StatusBadge } from "../components/ui";
import { useJobRunner } from "../components/useJob";
import { Download, Globe, Sparkles, Wand2, Play, Upload } from "lucide-react";

function StatCard({ label, value, to }: { label: string; value: number | string; to?: string }) {
  const inner = (
    <Card className="p-4 hover:border-brand-300 transition">
      <div className="text-2xl font-bold text-slate-900 tabular-nums">{value}</div>
      <div className="text-xs text-slate-500 mt-0.5">{label}</div>
    </Card>
  );
  return to ? <Link to={to}>{inner}</Link> : inner;
}

export default function ProjectDashboard() {
  const { id } = useParams();
  const pid = Number(id);
  const qc = useQueryClient();
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["project-dash", pid] });
    qc.invalidateQueries({ queryKey: ["gsc-status", pid] });
  };

  const { data: project } = useQuery({ queryKey: ["project", pid], queryFn: () => api.getProject(pid) });
  const { data: dash, isLoading } = useQuery({ queryKey: ["project-dash", pid], queryFn: () => api.projectDashboard(pid) });
  const { data: gsc } = useQuery({ queryKey: ["gsc-status", pid], queryFn: () => api.gscStatus(pid) });

  const jobRunner = useJobRunner(refresh);
  const [importing, setImporting] = useState(false);
  const [genDrafts, setGenDrafts] = useState(false);

  async function importData(file?: File) {
    setImporting(true);
    try {
      await api.gscImport(pid, file ? "csv" : "api", file);
      refresh();
    } finally {
      setImporting(false);
    }
  }

  if (isLoading || !project || !dash) return <Layout><Spinner /></Layout>;

  return (
    <Layout>
      <PageHeader
        title={project.name}
        subtitle={project.site_url}
        actions={<Badge color={gsc?.status === "connected" ? "green" : "slate"}>GSC: {gsc?.status || "disconnected"}</Badge>}
      />

      {/* Manual run controls (spec section 16) */}
      <Card className="p-5 mb-6">
        <h2 className="font-semibold text-slate-900 mb-3 flex items-center gap-2"><Play className="w-4 h-4" /> Run the pipeline</h2>
        <div className="flex flex-wrap gap-2 items-center">
          <Button variant="secondary" disabled={importing} onClick={() => importData()}>
            <Download className="w-4 h-4" /> {importing ? "Importing…" : "Import from Search Console API"}
          </Button>
          <label className="inline-flex items-center gap-1.5 px-3.5 py-2 text-sm rounded-lg bg-white border border-slate-300 hover:bg-slate-50 cursor-pointer">
            <Upload className="w-4 h-4" /> Import CSV
            <input type="file" accept=".csv" className="hidden"
              onChange={(e) => e.target.files?.[0] && importData(e.target.files[0])} />
          </label>
          <Button variant="secondary" disabled={jobRunner.running} onClick={() => jobRunner.run(() => api.crawl(pid))}>
            <Globe className="w-4 h-4" /> Crawl website
          </Button>
          <Button variant="secondary" disabled={jobRunner.running} onClick={() => jobRunner.run(() => api.classify(pid))}>
            <Sparkles className="w-4 h-4" /> Classify
          </Button>
          <Button variant="secondary" disabled={jobRunner.running} onClick={() => jobRunner.run(() => api.detectOpportunities(pid))}>
            <Wand2 className="w-4 h-4" /> Detect opportunities
          </Button>
          <Button variant="secondary" disabled={jobRunner.running} onClick={() => jobRunner.run(() => api.generateClusters(pid))}>
            <Wand2 className="w-4 h-4" /> Cluster topics
          </Button>
          <div className="w-px h-6 bg-slate-200 mx-1" />
          <label className="flex items-center gap-1.5 text-sm text-slate-600">
            <input type="checkbox" checked={genDrafts} onChange={(e) => setGenDrafts(e.target.checked)} /> drafts
          </label>
          <Button disabled={jobRunner.running} onClick={() => jobRunner.run(() => api.runPipeline(pid, genDrafts))}>
            <Play className="w-4 h-4" /> Run full analysis
          </Button>
        </div>
        {jobRunner.job && jobRunner.running && (
          <div className="mt-4">
            <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
              <span>{jobRunner.job.message || jobRunner.job.job_type}</span>
              <span>{jobRunner.job.progress}%</span>
            </div>
            <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
              <div className="h-full bg-brand-600 transition-all" style={{ width: `${jobRunner.job.progress}%` }} />
            </div>
          </div>
        )}
        {jobRunner.job && !jobRunner.running && (
          <div className="mt-3 text-sm">
            <StatusBadge status={jobRunner.job.status} />{" "}
            <span className="text-slate-500">{jobRunner.job.message}</span>
          </div>
        )}
      </Card>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Queries" value={dash.total_queries} to={`/projects/${pid}/queries`} />
        <StatCard label="Opportunities" value={dash.opportunities} to={`/projects/${pid}/opportunities`} />
        <StatCard label="Topic clusters" value={dash.clusters} to={`/projects/${pid}/clusters`} />
        <StatCard label="Articles" value={dash.articles} to={`/projects/${pid}/articles`} />
      </div>

      <div className="grid md:grid-cols-2 gap-6 mt-6">
        <Card className="p-5">
          <h3 className="font-semibold text-slate-900 mb-3">Top opportunities</h3>
          {dash.top_opportunities.length === 0 ? (
            <p className="text-sm text-slate-500">Run analysis to detect opportunities.</p>
          ) : (
            <ul className="space-y-2">
              {dash.top_opportunities.map((o: any) => (
                <li key={o.id} className="flex items-center justify-between gap-2">
                  <Link to={`/projects/${pid}/opportunities`} className="text-sm text-slate-700 hover:text-brand-700 truncate">{o.title}</Link>
                  <span className="flex items-center gap-2 shrink-0">
                    <Badge color="indigo">{o.recommended_action?.replace(/_/g, " ")}</Badge>
                    <span className="text-xs font-semibold tabular-nums">{Math.round(o.priority_score)}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card className="p-5">
          <h3 className="font-semibold text-slate-900 mb-3">Status</h3>
          <dl className="text-sm space-y-2">
            <div className="flex justify-between"><dt className="text-slate-500">Last import</dt>
              <dd className="text-slate-700">{dash.last_import ? `${dash.last_import.rows_imported} rows (${dash.last_import.source})` : "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Classified queries</dt><dd className="text-slate-700">{dash.classified_queries}/{dash.total_queries}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">New opportunities</dt><dd className="text-slate-700">{dash.new_opportunities}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Drafts to review</dt><dd className="text-slate-700">{dash.drafts_waiting}</dd></div>
          </dl>
          <div className="mt-4 flex gap-2">
            <Link to={`/projects/${pid}/clusters`}><Button size="sm" variant="secondary">View clusters</Button></Link>
            <Link to={`/projects/${pid}/articles`}><Button size="sm" variant="secondary">View articles</Button></Link>
          </div>
        </Card>
      </div>
    </Layout>
  );
}

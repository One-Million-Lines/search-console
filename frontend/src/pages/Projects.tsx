import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, EmptyState } from "../components/ui";
import { Plus, ExternalLink, Trash2 } from "lucide-react";

export default function Projects() {
  const qc = useQueryClient();
  const nav = useNavigate();
  const { data, isLoading } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });
  const del = useMutation({
    mutationFn: (id: number) => api.deleteProject(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  return (
    <Layout>
      <PageHeader
        title="Projects"
        subtitle="Each project is one website/client."
        actions={<Button onClick={() => nav("/projects/new")}><Plus className="w-4 h-4" /> New project</Button>}
      />
      {isLoading ? (
        <Spinner />
      ) : !data || data.length === 0 ? (
        <EmptyState
          title="No projects yet"
          hint="Create your first project to connect Search Console and find content opportunities."
          action={<Button onClick={() => nav("/projects/new")}><Plus className="w-4 h-4" /> New project</Button>}
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data.map((p) => (
            <Card key={p.id} className="p-5">
              <div className="flex items-start justify-between">
                <div className="min-w-0">
                  <Link to={`/projects/${p.id}`} className="font-semibold text-slate-900 hover:text-brand-700">
                    {p.name}
                  </Link>
                  <a href={p.site_url} target="_blank" rel="noreferrer"
                    className="flex items-center gap-1 text-xs text-slate-400 hover:text-brand-600 mt-0.5">
                    {p.site_url} <ExternalLink className="w-3 h-3" />
                  </a>
                  {p.target_products_services && (
                    <p className="text-sm text-slate-500 mt-2 line-clamp-2">{p.target_products_services}</p>
                  )}
                </div>
                <button
                  onClick={() => { if (confirm(`Delete project "${p.name}"?`)) del.mutate(p.id); }}
                  className="text-slate-300 hover:text-rose-500 p-1" title="Delete project">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <div className="mt-4 flex gap-2">
                <Button size="sm" onClick={() => nav(`/projects/${p.id}`)}>Open</Button>
                <Button size="sm" variant="secondary" onClick={() => nav(`/projects/${p.id}/settings`)}>Settings</Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </Layout>
  );
}

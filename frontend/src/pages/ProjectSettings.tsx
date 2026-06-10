import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import {
  Badge,
  Button,
  Card,
  PageHeader,
  Spinner,
} from "../components/ui";
import ProjectForm, { ProjectFormValues } from "../components/ProjectForm";
import { AlertTriangle, CheckCircle2, PlugZap } from "lucide-react";

export default function ProjectSettings() {
  const { id } = useParams();
  const pid = Number(id);
  const qc = useQueryClient();
  const { data: project, isLoading } = useQuery({
    queryKey: ["project", pid],
    queryFn: () => api.getProject(pid),
  });
  const { data: gscStatus } = useQuery({
    queryKey: ["gsc-status", pid],
    queryFn: () => api.gscStatus(pid),
  });
  const { data: gscConfig } = useQuery({
    queryKey: ["gsc-config"],
    queryFn: api.gscConfig,
  });
  const { data: gscProps } = useQuery({
    queryKey: ["gsc-properties-global"],
    queryFn: api.gscPropertiesGlobal,
    retry: false,
  });

  const update = useMutation({
    mutationFn: (v: ProjectFormValues) => api.updateProject(pid, v),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["project", pid] });
      qc.invalidateQueries({ queryKey: ["gsc-status", pid] });
    },
  });
  const connect = useMutation({
    mutationFn: () =>
      api.gscConnect(pid, {
        auth_type: "api",
        property_url: project?.gsc_property_url,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["gsc-status", pid] });
      qc.invalidateQueries({ queryKey: ["project", pid] });
    },
  });
  const test = useMutation({ mutationFn: api.gscTestConnection });

  if (isLoading || !project) return <Layout><Spinner /></Layout>;

  const properties = gscProps?.properties || [];
  const gscReady = Boolean(gscConfig?.setup_complete && properties.length > 0);

  return (
    <Layout>
      <PageHeader
        title={`${project.name} — Settings`}
        subtitle="Edit project details and Search Console property."
      />

      <Card className="p-6 mb-6">
        <h2 className="font-semibold text-slate-900 mb-4">Project details</h2>
        <ProjectForm
          initial={project}
          onSubmit={(v) => update.mutate(v)}
          submitting={update.isPending}
          submitLabel="Save changes"
          gscProperties={properties}
          requireGscProperty
          disableSubmit={!gscReady}
          gscHint="Must be one of your linked Search Console properties."
        />
        {update.isSuccess && <p className="text-sm text-emerald-600 mt-3">Saved.</p>}
        {!gscReady && (
          <p className="text-sm text-amber-700 mt-3 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" />
            Search Console setup is incomplete. Complete it in{" "}
            <Link to="/settings" className="underline text-brand-700">Settings</Link>.
          </p>
        )}
      </Card>

      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-slate-900">Google Search Console</h2>
          <Badge color={gscStatus?.status === "connected" ? "green" : "slate"}>
            {gscStatus?.status || "disconnected"}
          </Badge>
        </div>
        <div className="text-sm text-slate-600 mb-3">
          Current property:{" "}
          <strong>{project.gsc_property_url || "(none selected)"}</strong>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            onClick={() => test.mutate()}
            disabled={test.isPending || !gscConfig?.setup_complete}
          >
            <PlugZap className="w-4 h-4" /> Test connection
          </Button>
          <Button onClick={() => connect.mutate()} disabled={connect.isPending || !project.gsc_property_url}>
            Connect selected property
          </Button>
        </div>
        {test.data && (
          <div className={`mt-4 rounded-lg border p-3 text-sm ${test.data.ok ? "border-emerald-200 bg-emerald-50" : "border-rose-200 bg-rose-50"}`}>
            <div className="font-medium">{test.data.message}</div>
            {test.data.ok && (
              <div className="mt-2 max-h-32 overflow-y-auto text-xs text-slate-700 space-y-1">
                {test.data.properties.map((p) => <div key={p}>{p}</div>)}
              </div>
            )}
          </div>
        )}
        {connect.isSuccess && (
          <p className="text-sm text-emerald-700 mt-3 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" /> Project connected to Search Console.
          </p>
        )}
      </Card>
    </Layout>
  );
}

import { useMutation } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Badge, Button, Card, PageHeader, Spinner } from "../components/ui";
import ProjectForm, { ProjectFormValues } from "../components/ProjectForm";
import { AlertTriangle, CheckCircle2 } from "lucide-react";

export default function ProjectNew() {
  const nav = useNavigate();
  const { data: gscConfig, isLoading: gscLoading } = useQuery({
    queryKey: ["gsc-config"],
    queryFn: api.gscConfig,
  });
  const {
    data: gscProps,
    isLoading: propsLoading,
    error: propsError,
  } = useQuery({
    queryKey: ["gsc-properties-global"],
    queryFn: api.gscPropertiesGlobal,
    retry: false,
  });
  const create = useMutation({
    mutationFn: (v: ProjectFormValues) => api.createProject(v),
    onSuccess: (p) => nav(`/projects/${p.id}`),
  });

  if (gscLoading || propsLoading) {
    return (
      <Layout>
        <Spinner />
      </Layout>
    );
  }

  const properties = gscProps?.properties || [];
  const canCreate = Boolean(gscConfig?.setup_complete && properties.length > 0);

  return (
    <Layout>
      <PageHeader title="New project" subtitle="Set up a website/client to analyze." />
      <Card className="p-6">
        <div
          className={`mb-5 rounded-lg border p-4 ${
            canCreate
              ? "border-emerald-200 bg-emerald-50"
              : "border-amber-200 bg-amber-50"
          }`}
        >
          <div className="flex items-start gap-2">
            {canCreate ? (
              <CheckCircle2 className="w-4 h-4 mt-0.5 text-emerald-600" />
            ) : (
              <AlertTriangle className="w-4 h-4 mt-0.5 text-amber-600" />
            )}
            <div className="text-sm">
              <div className="font-medium text-slate-900">
                {canCreate
                  ? "Search Console connection is valid."
                  : "Project creation is blocked until Search Console is configured."}
              </div>
              <div className="text-slate-600 mt-1">
                {canCreate ? (
                  <>
                    Found <strong>{properties.length}</strong> linked Search Console
                    properties. Choose one below.
                  </>
                ) : (
                  <>
                    Open <Link to="/settings" className="text-brand-700 underline">Settings</Link> and
                    complete the GSC setup + connection test.
                  </>
                )}
              </div>
              {!canCreate && gscConfig && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {gscConfig.missing_env.map((x) => (
                    <Badge key={x} color="rose">
                      missing {x}
                    </Badge>
                  ))}
                  {gscConfig.missing_files.map((x) => (
                    <Badge key={x} color="rose">
                      missing {x}
                    </Badge>
                  ))}
                  {propsError && <Badge color="rose">connection test failed</Badge>}
                </div>
              )}
            </div>
          </div>
        </div>

        <ProjectForm
          onSubmit={(v) => create.mutate(v)}
          submitting={create.isPending}
          submitLabel="Create project"
          gscProperties={properties}
          requireGscProperty
          disableSubmit={!canCreate}
          gscHint="You must select one linked Search Console property."
        />
        {create.isError && <p className="text-sm text-rose-600 mt-3">{(create.error as Error).message}</p>}
        {!canCreate && (
          <div className="mt-3">
            <Link to="/settings">
              <Button variant="secondary" size="sm">Open GSC setup in Settings</Button>
            </Link>
          </div>
        )}
      </Card>
    </Layout>
  );
}

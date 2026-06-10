import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, GSCConnectionTest } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, Badge, Select } from "../components/ui";
import {
  Trash2,
  Clock,
  Cpu,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  PlugZap,
} from "lucide-react";

const ALL_TASKS = [
  "import_gsc_data",
  "crawl_website",
  "query_classification",
  "detect_opportunities",
  "topic_clustering",
  "generate_briefs",
  "track_performance",
];

function SchedulerSection() {
  const qc = useQueryClient();
  const { data: projects } = useQuery({
    queryKey: ["projects"],
    queryFn: api.listProjects,
  });
  const { data: jobs } = useQuery({
    queryKey: ["sched-jobs"],
    queryFn: () => api.listSchedulerJobs(),
  });
  const [projectId, setProjectId] = useState<number | "">("");
  const [schedule, setSchedule] = useState("weekly");
  const [genDrafts, setGenDrafts] = useState(false);

  const create = useMutation({
    mutationFn: () =>
      api.createSchedulerJob({
        project_id: Number(projectId),
        name: `${schedule} run`,
        schedule,
        tasks: ALL_TASKS,
        generate_drafts: genDrafts,
        enabled: true,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sched-jobs"] }),
  });
  const del = useMutation({
    mutationFn: (jid: number) => api.deleteSchedulerJob(jid),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sched-jobs"] }),
  });

  return (
    <Card className="p-5">
      <h3 className="font-semibold text-slate-900 mb-3 flex items-center gap-2">
        <Clock className="w-4 h-4" /> Scheduled automation
      </h3>
      <p className="text-xs text-slate-500 mb-4">
        Default runs detect opportunities and generate briefs. Draft generation
        runs only when enabled.
      </p>
      <div className="flex flex-wrap items-end gap-3 mb-4">
        <div className="min-w-[180px]">
          <label className="block text-xs text-slate-500 mb-1">Project</label>
          <Select
            value={projectId}
            onChange={(e) => setProjectId(Number(e.target.value) || "")}
          >
            <option value="">Select project…</option>
            {(projects || []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Schedule</label>
          <Select value={schedule} onChange={(e) => setSchedule(e.target.value)}>
            {["daily", "weekly", "monthly"].map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </Select>
        </div>
        <label className="flex items-center gap-1.5 text-sm text-slate-600 pb-2">
          <input
            type="checkbox"
            checked={genDrafts}
            onChange={(e) => setGenDrafts(e.target.checked)}
          />{" "}
          generate drafts
        </label>
        <Button
          onClick={() => create.mutate()}
          disabled={!projectId || create.isPending}
        >
          Add schedule
        </Button>
      </div>

      <div className="divide-y divide-slate-100">
        {(jobs || []).length === 0 && (
          <p className="text-sm text-slate-400">No schedules configured.</p>
        )}
        {(jobs || []).map((j) => (
          <div key={j.id} className="flex items-center justify-between py-2.5">
            <div className="text-sm">
              <span className="text-slate-700">Project #{j.project_id}</span>{" "}
              <Badge color="indigo">{j.schedule}</Badge>{" "}
              {j.generate_drafts && <Badge color="amber">drafts</Badge>}{" "}
              <Badge color={j.enabled ? "green" : "slate"}>
                {j.enabled ? "enabled" : "disabled"}
              </Badge>
            </div>
            <button
              className="text-slate-300 hover:text-rose-500"
              onClick={() => del.mutate(j.id)}
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </Card>
  );
}

function AILogsSection() {
  const { data } = useQuery({ queryKey: ["ai-logs"], queryFn: () => api.aiLogs() });
  return (
    <Card className="p-5">
      <h3 className="font-semibold text-slate-900 mb-3 flex items-center gap-2">
        <Cpu className="w-4 h-4" /> AI logs
      </h3>
      <p className="text-xs text-slate-500 mb-3">
        Every AI call is logged for transparency.
      </p>
      <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
        {(data || []).length === 0 && (
          <p className="text-sm text-slate-400">No AI calls yet.</p>
        )}
        {(data || []).map((l) => (
          <div key={l.id} className="py-2 flex items-center justify-between text-sm">
            <span className="text-slate-700">{l.task_type}</span>
            <span className="flex items-center gap-2">
              <Badge color={l.mode === "llm" ? "green" : "slate"}>{l.mode}</Badge>
              <span className="text-xs text-slate-400">
                {new Date(l.created_at).toLocaleTimeString()}
              </span>
            </span>
          </div>
        ))}
      </div>
    </Card>
  );
}

function GSCSetupSection() {
  const { data: cfg, isLoading } = useQuery({
    queryKey: ["gsc-config"],
    queryFn: api.gscConfig,
  });
  const [lastTest, setLastTest] = useState<GSCConnectionTest | null>(null);
  const test = useMutation({
    mutationFn: api.gscTestConnection,
    onSuccess: (result) => setLastTest(result),
  });

  if (isLoading || !cfg) return <Card className="p-5"><Spinner /></Card>;

  const missing = [...cfg.missing_env, ...cfg.missing_files];
  const testedOk = lastTest?.ok;

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-4 mb-4">
        <div>
          <h3 className="font-semibold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4" /> Google Search Console setup
          </h3>
          <p className="text-xs text-slate-500 mt-1">
            A valid GSC connection is required before a project can be created.
          </p>
        </div>
        <Badge color={cfg.setup_complete ? "green" : "rose"}>
          {cfg.setup_complete ? "configured" : "incomplete"}
        </Badge>
      </div>

      <div className="grid md:grid-cols-2 gap-4 mb-4">
        <div className="rounded-lg border border-slate-200 p-3 text-sm">
          <div className="font-medium text-slate-800 mb-2">Detected environment</div>
          <div className="space-y-1.5 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-500">GSC_CREDENTIALS_FILE</span>
              <Badge color={cfg.credentials_file_exists ? "green" : "rose"}>
                {cfg.credentials_file_exists ? "found" : "missing"}
              </Badge>
            </div>
            <div className="text-slate-700 break-all">{cfg.credentials_file || "(unset)"}</div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-slate-500">GSC_TOKEN_FILE</span>
              <Badge color={cfg.token_file_set ? "indigo" : "rose"}>
                {cfg.token_file_set ? "set" : "unset"}
              </Badge>
            </div>
            <div className="text-slate-700 break-all">{cfg.token_file || "(unset)"}</div>
            <div className="pt-1 flex items-center justify-between">
              <span className="text-slate-500">Credential type</span>
              <Badge color={cfg.credentials_type === "service_account" || cfg.credentials_type === "oauth_client" ? "green" : "amber"}>
                {cfg.credentials_type}
              </Badge>
            </div>
            {cfg.principal_email && (
              <div className="text-slate-600 break-all">
                principal: <code>{cfg.principal_email}</code>
              </div>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 p-3 text-sm">
          <div className="font-medium text-slate-800 mb-2">What is missing</div>
          {missing.length === 0 ? (
            <div className="text-emerald-700 text-xs flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" /> Required env/file checks are satisfied.
            </div>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {missing.map((m) => (
                <Badge key={m} color="rose">
                  {m}
                </Badge>
              ))}
            </div>
          )}
          {cfg.warnings.length > 0 && (
            <ul className="mt-2 space-y-1 text-xs text-amber-700">
              {cfg.warnings.map((w, i) => (
                <li key={i} className="flex gap-1">
                  <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          )}
          {cfg.parse_error && (
            <p className="mt-2 text-xs text-rose-700">
              JSON parse error: {cfg.parse_error}
            </p>
          )}
        </div>
      </div>

      <div className="rounded-lg border border-slate-200 p-3 mb-4">
        <div className="font-medium text-slate-800 mb-2">Setup steps</div>
        <ol className="list-decimal list-inside text-sm text-slate-700 space-y-1.5">
          <li>
            Create/choose a Google Cloud project and enable the{" "}
            <strong>Search Console API</strong>.
          </li>
          <li>
            Create credentials:
            <ul className="list-disc list-inside ml-4 mt-1 text-slate-600">
              <li>
                <strong>Service account</strong> (recommended for server usage), or
              </li>
              <li>
                <strong>OAuth client</strong> (desktop app) for user consent flow.
              </li>
            </ul>
          </li>
          <li>
            Put the JSON file path in <code>backend/.env</code> as{" "}
            <code>GSC_CREDENTIALS_FILE=...</code>.
          </li>
          <li>
            If using service account: add its <code>client_email</code> as a user on
            your Search Console property.
          </li>
          <li>
            If using OAuth client: set <code>GSC_TOKEN_FILE</code>. The first
            connection test opens consent and creates this token.
          </li>
          <li>
            Click <strong>Test Search Console connection</strong>, then create a
            project and choose one of the linked properties.
          </li>
        </ol>

        <div className="mt-3 bg-slate-50 rounded p-2.5 text-xs font-mono text-slate-700 overflow-x-auto">
          GSC_CREDENTIALS_FILE=/absolute/path/to/client_or_service_account.json<br />
          GSC_TOKEN_FILE=./data/gsc_token.json
        </div>
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        <Button
          onClick={() => test.mutate()}
          disabled={test.isPending || !cfg.setup_complete}
        >
          <PlugZap className="w-4 h-4" />
          {test.isPending ? "Testing..." : "Test Search Console connection"}
        </Button>
        <Link to="/projects/new">
          <Button variant="secondary" size="sm">
            Create project
          </Button>
        </Link>
        {!cfg.setup_complete && (
          <span className="text-xs text-rose-700">
            Complete setup first to enable project creation.
          </span>
        )}
      </div>

      {lastTest && (
        <div
          className={`mt-4 rounded-lg border p-3 ${
            lastTest.ok
              ? "border-emerald-200 bg-emerald-50"
              : "border-rose-200 bg-rose-50"
          }`}
        >
          <div className="text-sm font-medium text-slate-900">{lastTest.message}</div>
          {lastTest.ok && (
            <>
              <div className="text-xs text-slate-600 mt-1">
                Linked properties found: {lastTest.properties.length}
              </div>
              <div className="mt-2 max-h-40 overflow-y-auto space-y-1">
                {lastTest.properties.map((p) => (
                  <div key={p} className="text-xs text-slate-700 bg-white rounded border border-slate-200 px-2 py-1">
                    {p}
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      <div className="mt-4 text-xs text-slate-500">
        API docs:{" "}
        <a
          className="inline-flex items-center gap-1 text-brand-700 hover:underline"
          href="https://developers.google.com/webmaster-tools/search-console-api-original/v3/how-tos/authorizing"
          target="_blank"
          rel="noreferrer"
        >
          Search Console authorization <ExternalLink className="w-3 h-3" />
        </a>
      </div>
    </Card>
  );
}

export default function SettingsPage() {
  const { data: settings, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: api.settings,
  });

  return (
    <Layout>
      <PageHeader
        title="Settings"
        subtitle="Global configuration, Search Console onboarding, automation, and AI transparency."
      />
      {isLoading ? (
        <Spinner />
      ) : (
        <div className="space-y-6">
          <div className="grid md:grid-cols-2 gap-4">
            <Card className="p-5">
              <h3 className="font-semibold text-slate-900 mb-3">LLM provider</h3>
              <dl className="text-sm space-y-1.5">
                <div className="flex justify-between">
                  <dt className="text-slate-500">Mode</dt>
                  <dd>
                    <Badge color={settings.llm.mode === "llm" ? "green" : "amber"}>
                      {settings.llm.mode}
                    </Badge>
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Provider</dt>
                  <dd className="text-slate-700">{settings.llm.provider}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Model</dt>
                  <dd className="text-slate-700">{settings.llm.model}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">API key</dt>
                  <dd className="text-slate-700">
                    {settings.llm.api_key_set ? "configured" : "not set"}
                  </dd>
                </div>
              </dl>
              <p className="text-xs text-slate-400 mt-3">
                Edit via backend <code>.env</code>. Without a key, deterministic
                heuristics are used.
              </p>
            </Card>
            <Card className="p-5">
              <h3 className="font-semibold text-slate-900 mb-3">Data sources</h3>
              <dl className="text-sm space-y-1.5">
                <div className="flex justify-between">
                  <dt className="text-slate-500">GSC mode</dt>
                  <dd className="text-slate-700">{settings.gsc.mode}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Image provider</dt>
                  <dd className="text-slate-700">{settings.images.provider}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Crawler max pages</dt>
                  <dd className="text-slate-700">{settings.crawler.max_pages}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Data dir</dt>
                  <dd
                    className="text-slate-700 text-xs truncate max-w-[200px]"
                    title={settings.data_dir}
                  >
                    {settings.data_dir}
                  </dd>
                </div>
              </dl>
            </Card>
          </div>
          <GSCSetupSection />
          <SchedulerSection />
          <AILogsSection />
        </div>
      )}
    </Layout>
  );
}

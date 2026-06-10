// Typed API client for the OrganicLoop backend.
export const API_BASE = (import.meta.env.VITE_API_BASE as string) || "";

// ----------------------------------------------------------------------- types
export type Project = {
  id: number;
  name: string;
  site_url: string;
  gsc_property_url: string | null;
  language: string;
  country: string | null;
  brand_terms: string;
  excluded_terms: string;
  target_products_services: string;
  tone_of_voice: string;
  cms_type: string | null;
  created_at: string;
  updated_at: string;
};

export type SearchQuery = {
  id: number;
  project_id: number;
  query: string;
  page_url: string | null;
  clicks: number;
  impressions: number;
  ctr: number;
  position: number;
  is_branded: boolean;
  is_question: boolean;
  is_long_tail: boolean;
  intent: string | null;
  topic: string | null;
  business_relevance_score: number;
  status: string;
  created_at: string;
};

export type Opportunity = {
  id: number;
  project_id: number;
  title: string;
  primary_query: string | null;
  related_queries: string[];
  target_page_url: string | null;
  recommended_action: string | null;
  opportunity_type: string | null;
  intent: string | null;
  priority_score: number;
  difficulty_score: number;
  business_relevance_score: number;
  content_gap_score: number;
  reason: string;
  status: string;
  created_at: string;
  updated_at: string;
};

export type Cluster = {
  id: number;
  project_id: number;
  name: string;
  main_intent: string | null;
  primary_query: string | null;
  queries: string[];
  suggested_article_title: string | null;
  recommended_action: string | null;
  reason_for_grouping: string;
  status: string;
  created_at: string;
};

export type Brief = {
  id: number;
  project_id: number;
  opportunity_id: number | null;
  topic_cluster_id: number | null;
  title: string;
  slug: string | null;
  primary_keyword: string | null;
  secondary_keywords: string[];
  search_intent: string | null;
  target_audience: string | null;
  outline: { heading: string; notes: string }[];
  internal_links: { url: string; anchor: string }[];
  recommended_cta: string | null;
  meta_title: string | null;
  meta_description: string | null;
  faq: { question: string; answer: string }[];
  schema_type: string | null;
  status: string;
  created_at: string;
  updated_at: string;
};

export type Article = {
  id: number;
  project_id: number;
  brief_id: number;
  title: string;
  slug: string | null;
  markdown_content: string;
  html_content: string;
  status: string;
  quality_score: number;
  seo_score: number;
  review: {
    quality_score?: number;
    seo_score?: number;
    issues?: string[];
    recommended_fixes?: string[];
    ready_for_review?: boolean;
  };
  human_review_notes: string;
  created_at: string;
  updated_at: string;
};

export type ImageAsset = {
  id: number;
  project_id: number;
  article_id: number;
  kind: string;
  prompt: string;
  image_path: string | null;
  image_url: string | null;
  alt_text: string;
  recommended_style: string;
  status: string;
  created_at: string;
};

export type Page = {
  id: number;
  project_id: number;
  url: string;
  title: string;
  meta_description: string;
  h1: string;
  headings: string[];
  content_text: string;
  word_count: number;
  last_crawled_at: string;
};

export type Job = {
  id: number;
  project_id: number | null;
  job_type: string;
  status: string;
  progress: number;
  message: string;
  error: string;
  result: Record<string, any>;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
};

export type ImportRun = {
  id: number;
  project_id: number;
  source: string;
  rows_imported: number;
  rows_skipped: number;
  status: string;
  message: string;
  created_at: string;
};

export type Performance = {
  id: number;
  project_id: number;
  article_id: number | null;
  url: string;
  query: string;
  clicks: number;
  impressions: number;
  ctr: number;
  position: number;
  created_at: string;
};

export type SchedulerJob = {
  id: number;
  project_id: number;
  name: string;
  schedule: string;
  cron: string | null;
  tasks: string[];
  generate_drafts: boolean;
  enabled: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  created_at: string;
  updated_at: string;
};

export type AILog = {
  id: number;
  project_id: number | null;
  task_type: string;
  model: string;
  mode: string;
  input_json: any;
  output_json: any;
  tokens_input: number;
  tokens_output: number;
  cost_estimate: number;
  created_at: string;
};

export type GSCConfig = {
  credentials_file: string;
  credentials_file_abs: string;
  credentials_file_set: boolean;
  credentials_file_exists: boolean;
  token_file: string;
  token_file_abs: string;
  token_file_set: boolean;
  token_file_exists: boolean;
  token_file_dir_exists: boolean;
  credentials_type: "service_account" | "oauth_client" | "unknown" | "invalid";
  principal_email: string | null;
  requires_token_file: boolean;
  parse_error: string;
  missing_env: string[];
  missing_files: string[];
  warnings: string[];
  setup_complete: boolean;
};

export type GSCConnectionTest = {
  ok: boolean;
  message: string;
  properties: string[];
  config: GSCConfig;
};

// --------------------------------------------------------------------- helpers
async function jfetch<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API_BASE}${url}`, init);
  if (!r.ok) {
    const t = await r.text().catch(() => "");
    throw new Error(`HTTP ${r.status}: ${t || r.statusText}`);
  }
  const ct = r.headers.get("content-type") || "";
  if (ct.includes("application/json")) return (await r.json()) as T;
  return (await r.text()) as unknown as T;
}

const jsonInit = (method: string, body?: any): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: body !== undefined ? JSON.stringify(body) : undefined,
});

// ------------------------------------------------------------------------- api
export const api = {
  health: () => jfetch<{ ok: boolean; llm_mode: string; gsc_mode: string }>("/api/health"),
  settings: () => jfetch<any>("/api/settings"),
  gscConfig: () => jfetch<GSCConfig>("/api/settings/gsc"),
  gscTestConnection: () =>
    jfetch<GSCConnectionTest>("/api/settings/gsc/test-connection", { method: "POST" }),
  gscPropertiesGlobal: () =>
    jfetch<{ properties: string[] }>("/api/settings/gsc/properties"),
  dashboard: () => jfetch<any>("/api/dashboard"),

  // projects
  listProjects: () => jfetch<Project[]>("/api/projects"),
  getProject: (id: number) => jfetch<Project>(`/api/projects/${id}`),
  createProject: (body: Partial<Project>) => jfetch<Project>("/api/projects", jsonInit("POST", body)),
  updateProject: (id: number, body: Partial<Project>) =>
    jfetch<Project>(`/api/projects/${id}`, jsonInit("PUT", body)),
  deleteProject: (id: number) => jfetch<{ ok: boolean }>(`/api/projects/${id}`, { method: "DELETE" }),
  projectDashboard: (id: number) => jfetch<any>(`/api/projects/${id}/dashboard`),
  runPipeline: (id: number, generateDrafts: boolean) =>
    jfetch<Job>(`/api/projects/${id}/run?generate_drafts=${generateDrafts}`, { method: "POST" }),

  // gsc
  gscStatus: (id: number) => jfetch<any>(`/api/projects/${id}/gsc/status`),
  gscConnect: (id: number, body: any) => jfetch<any>(`/api/projects/${id}/gsc/connect`, jsonInit("POST", body)),
  gscProperties: (id: number) => jfetch<{ properties: string[] }>(`/api/projects/${id}/gsc/properties`),
  gscImport: (id: number, source: string, file?: File) => {
    const fd = new FormData();
    fd.append("source", source);
    if (file) fd.append("file", file);
    return jfetch<ImportRun>(`/api/projects/${id}/gsc/import`, { method: "POST", body: fd });
  },
  gscImports: (id: number) => jfetch<ImportRun[]>(`/api/projects/${id}/gsc/imports`),

  // crawl
  crawl: (id: number) => jfetch<Job>(`/api/projects/${id}/crawl`, { method: "POST" }),
  listPages: (id: number) => jfetch<Page[]>(`/api/projects/${id}/pages`),
  getPage: (id: number, pageId: number) => jfetch<Page>(`/api/projects/${id}/pages/${pageId}`),

  // queries
  listQueries: (id: number, params: Record<string, any> = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== "" && v !== null) as any
    ).toString();
    return jfetch<SearchQuery[]>(`/api/projects/${id}/queries${qs ? "?" + qs : ""}`);
  },
  classify: (id: number) => jfetch<Job>(`/api/projects/${id}/queries/classify`, { method: "POST" }),

  // opportunities
  detectOpportunities: (id: number) =>
    jfetch<Job>(`/api/projects/${id}/opportunities/detect`, { method: "POST" }),
  listOpportunities: (id: number, status?: string) =>
    jfetch<Opportunity[]>(`/api/projects/${id}/opportunities${status ? "?status=" + status : ""}`),
  getOpportunity: (oid: number) => jfetch<Opportunity>(`/api/opportunities/${oid}`),
  skipOpportunity: (oid: number) => jfetch<Opportunity>(`/api/opportunities/${oid}/skip`, { method: "POST" }),
  updateOpportunity: (oid: number, body: any) =>
    jfetch<Opportunity>(`/api/opportunities/${oid}`, jsonInit("PUT", body)),
  briefFromOpportunity: (oid: number) => jfetch<Brief>(`/api/opportunities/${oid}/brief`, { method: "POST" }),

  // clusters
  generateClusters: (id: number) => jfetch<Job>(`/api/projects/${id}/clusters/generate`, { method: "POST" }),
  listClusters: (id: number) => jfetch<Cluster[]>(`/api/projects/${id}/clusters`),
  briefFromCluster: (cid: number) => jfetch<Brief>(`/api/clusters/${cid}/brief`, { method: "POST" }),

  // briefs
  listBriefs: (id: number) => jfetch<Brief[]>(`/api/projects/${id}/briefs`),
  getBrief: (bid: number) => jfetch<Brief>(`/api/briefs/${bid}`),
  updateBrief: (bid: number, body: any) => jfetch<Brief>(`/api/briefs/${bid}`, jsonInit("PUT", body)),
  generateArticle: (bid: number) => jfetch<Article>(`/api/briefs/${bid}/article`, { method: "POST" }),

  // articles
  listArticles: (id: number) => jfetch<Article[]>(`/api/projects/${id}/articles`),
  getArticle: (aid: number) => jfetch<Article>(`/api/articles/${aid}`),
  updateArticle: (aid: number, body: any) => jfetch<Article>(`/api/articles/${aid}`, jsonInit("PUT", body)),
  regenerateArticle: (aid: number) => jfetch<Article>(`/api/articles/${aid}/regenerate`, { method: "POST" }),
  reviewArticle: (aid: number) => jfetch<Article>(`/api/articles/${aid}/review`, { method: "POST" }),
  approveArticle: (aid: number) => jfetch<Article>(`/api/articles/${aid}/approve`, { method: "POST" }),
  rejectArticle: (aid: number) => jfetch<Article>(`/api/articles/${aid}/reject`, { method: "POST" }),
  exportUrl: (aid: number, fmt: string) => `${API_BASE}/api/articles/${aid}/export?fmt=${fmt}`,

  // images
  generateImagePrompts: (aid: number) =>
    jfetch<ImageAsset[]>(`/api/articles/${aid}/image-prompt`, { method: "POST" }),
  listImages: (aid: number) => jfetch<ImageAsset[]>(`/api/articles/${aid}/images`),
  generateImage: (assetId: number) => jfetch<ImageAsset>(`/api/images/${assetId}/generate`, { method: "POST" }),

  // performance
  trackPerformance: (id: number) => jfetch<Job>(`/api/projects/${id}/performance/track`, { method: "POST" }),
  articlePerformance: (aid: number) => jfetch<Performance[]>(`/api/articles/${aid}/performance`),

  // jobs
  listJobs: (projectId?: number) =>
    jfetch<Job[]>(`/api/jobs${projectId ? "?project_id=" + projectId : ""}`),
  getJob: (jid: number) => jfetch<Job>(`/api/jobs/${jid}`),

  // scheduler
  listSchedulerJobs: (projectId?: number) =>
    jfetch<SchedulerJob[]>(`/api/scheduler/jobs${projectId ? "?project_id=" + projectId : ""}`),
  createSchedulerJob: (body: any) => jfetch<SchedulerJob>("/api/scheduler/jobs", jsonInit("POST", body)),
  updateSchedulerJob: (jid: number, body: any) =>
    jfetch<SchedulerJob>(`/api/scheduler/jobs/${jid}`, jsonInit("PUT", body)),
  deleteSchedulerJob: (jid: number) =>
    jfetch<{ ok: boolean }>(`/api/scheduler/jobs/${jid}`, { method: "DELETE" }),

  // ai logs
  aiLogs: (projectId?: number) =>
    jfetch<AILog[]>(`/api/ai-logs${projectId ? "?project_id=" + projectId : ""}`),
};

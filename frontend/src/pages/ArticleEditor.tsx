import { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { api, Article, ImageAsset, API_BASE } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, StatusBadge, ScoreBar, Textarea, Badge } from "../components/ui";
import { RefreshCw, Check, X, Image as ImageIcon, Download, Eye, Code } from "lucide-react";

function ReviewPanel({ a }: { a: Article }) {
  const r = a.review || {};
  return (
    <Card className="p-5">
      <h3 className="font-semibold text-slate-900 mb-3">Quality review</h3>
      <div className="space-y-2 mb-4">
        <div className="flex items-center gap-2"><span className="w-20 text-xs text-slate-500">Quality</span><ScoreBar value={a.quality_score} /></div>
        <div className="flex items-center gap-2"><span className="w-20 text-xs text-slate-500">SEO</span><ScoreBar value={a.seo_score} /></div>
      </div>
      {(r.issues?.length || 0) > 0 && (
        <div className="mb-3">
          <div className="text-xs font-semibold text-slate-500 mb-1">Issues</div>
          <ul className="list-disc list-inside text-sm text-slate-600 space-y-0.5">{r.issues!.map((i, k) => <li key={k}>{i}</li>)}</ul>
        </div>
      )}
      {(r.recommended_fixes?.length || 0) > 0 && (
        <div>
          <div className="text-xs font-semibold text-slate-500 mb-1">Recommended fixes</div>
          <ul className="list-disc list-inside text-sm text-slate-600 space-y-0.5">{r.recommended_fixes!.map((i, k) => <li key={k}>{i}</li>)}</ul>
        </div>
      )}
    </Card>
  );
}

function ImagesPanel({ aid }: { aid: number }) {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["images", aid], queryFn: () => api.listImages(aid) });
  const genPrompts = useMutation({ mutationFn: () => api.generateImagePrompts(aid), onSuccess: () => qc.invalidateQueries({ queryKey: ["images", aid] }) });
  const genImage = useMutation({ mutationFn: (assetId: number) => api.generateImage(assetId), onSuccess: () => qc.invalidateQueries({ queryKey: ["images", aid] }) });

  return (
    <Card className="p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2"><ImageIcon className="w-4 h-4" /> Images</h3>
        <Button size="sm" variant="secondary" onClick={() => genPrompts.mutate()} disabled={genPrompts.isPending}>
          {genPrompts.isPending ? "…" : "Generate prompts"}
        </Button>
      </div>
      {!data || data.length === 0 ? (
        <p className="text-sm text-slate-400">No image prompts yet.</p>
      ) : (
        <div className="space-y-3">
          {data.map((im: ImageAsset) => (
            <div key={im.id} className="border border-slate-200 rounded-lg p-3">
              <div className="flex items-center justify-between mb-1">
                <Badge color="indigo">{im.kind}</Badge>
                <Badge color={im.status === "generated" ? "green" : "slate"}>{im.status}</Badge>
              </div>
              <p className="text-xs text-slate-600">{im.prompt}</p>
              {im.alt_text && <p className="text-xs text-slate-400 mt-1">alt: {im.alt_text}</p>}
              {im.image_url ? (
                <img src={`${API_BASE}${im.image_url}`} alt={im.alt_text} className="mt-2 rounded border border-slate-200 max-h-40" />
              ) : (
                <Button size="sm" variant="ghost" className="mt-2" onClick={() => genImage.mutate(im.id)} disabled={genImage.isPending}>
                  Generate image
                </Button>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

export default function ArticleEditor() {
  const { articleId } = useParams();
  const aid = Number(articleId);
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["article", aid], queryFn: () => api.getArticle(aid) });
  const [md, setMd] = useState("");
  const [tab, setTab] = useState<"edit" | "preview" | "html">("edit");
  useEffect(() => { if (data) setMd(data.markdown_content); }, [data]);

  const save = useMutation({
    mutationFn: () => api.updateArticle(aid, { markdown_content: md }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["article", aid] }),
  });
  const review = useMutation({ mutationFn: () => api.reviewArticle(aid), onSuccess: () => qc.invalidateQueries({ queryKey: ["article", aid] }) });
  const regen = useMutation({ mutationFn: () => api.regenerateArticle(aid), onSuccess: (a) => { setMd(a.markdown_content); qc.invalidateQueries({ queryKey: ["article", aid] }); } });
  const approve = useMutation({ mutationFn: () => api.approveArticle(aid), onSuccess: () => qc.invalidateQueries({ queryKey: ["article", aid] }) });
  const reject = useMutation({ mutationFn: () => api.rejectArticle(aid), onSuccess: () => qc.invalidateQueries({ queryKey: ["article", aid] }) });

  if (isLoading || !data) return <Layout><Spinner /></Layout>;

  return (
    <Layout>
      <PageHeader
        title={data.title}
        subtitle={`/${data.slug || ""}`}
        actions={
          <div className="flex items-center gap-2 flex-wrap">
            <StatusBadge status={data.status} />
            <Button size="sm" variant="secondary" onClick={() => regen.mutate()} disabled={regen.isPending}><RefreshCw className="w-3.5 h-3.5" /> Regenerate</Button>
            <Button size="sm" variant="secondary" onClick={() => review.mutate()} disabled={review.isPending}>Re-review</Button>
            <Button size="sm" variant="success" onClick={() => approve.mutate()} disabled={approve.isPending}><Check className="w-3.5 h-3.5" /> Approve</Button>
            <Button size="sm" variant="ghost" onClick={() => reject.mutate()} disabled={reject.isPending}><X className="w-3.5 h-3.5" /></Button>
          </div>
        }
      />

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex gap-1">
              <Button size="sm" variant={tab === "edit" ? "primary" : "secondary"} onClick={() => setTab("edit")}>Edit</Button>
              <Button size="sm" variant={tab === "preview" ? "primary" : "secondary"} onClick={() => setTab("preview")}><Eye className="w-3.5 h-3.5" /> Preview</Button>
              <Button size="sm" variant={tab === "html" ? "primary" : "secondary"} onClick={() => setTab("html")}><Code className="w-3.5 h-3.5" /> HTML</Button>
            </div>
            <Button size="sm" onClick={() => save.mutate()} disabled={save.isPending}>{save.isPending ? "Saving…" : "Save"}</Button>
          </div>
          <Card className="p-0 overflow-hidden">
            {tab === "edit" && (
              <Textarea value={md} onChange={(e) => setMd(e.target.value)} rows={28}
                className="font-mono text-sm border-0 rounded-none focus:ring-0" />
            )}
            {tab === "preview" && (
              <div className="prose max-w-none p-6" dangerouslySetInnerHTML={{ __html: data.html_content }} />
            )}
            {tab === "html" && (
              <pre className="p-4 text-xs overflow-x-auto whitespace-pre-wrap">{data.html_content}</pre>
            )}
          </Card>
        </div>

        <div className="space-y-4">
          <ReviewPanel a={data} />
          <Card className="p-5">
            <h3 className="font-semibold text-slate-900 mb-3 flex items-center gap-2"><Download className="w-4 h-4" /> Export</h3>
            <div className="flex flex-wrap gap-2">
              {["md", "html", "json", "zip"].map((f) => (
                <a key={f} href={api.exportUrl(aid, f)}>
                  <Button size="sm" variant="secondary">.{f}</Button>
                </a>
              ))}
            </div>
            <p className="text-xs text-slate-400 mt-2">ZIP includes article.md, article.html, metadata.json, brief.json and images.</p>
          </Card>
          <ImagesPanel aid={aid} />
        </div>
      </div>
    </Layout>
  );
}

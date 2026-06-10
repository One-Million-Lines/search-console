import { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import { api, Brief } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Button, Spinner, Field, Input, Textarea } from "../components/ui";
import { Plus, Trash2, Newspaper, Save } from "lucide-react";

export default function BriefEditor() {
  const { id, briefId } = useParams();
  const pid = Number(id);
  const bid = Number(briefId);
  const qc = useQueryClient();
  const nav = useNavigate();
  const { data, isLoading } = useQuery({ queryKey: ["brief", bid], queryFn: () => api.getBrief(bid) });
  const [b, setB] = useState<Brief | null>(null);
  useEffect(() => { if (data) setB(data); }, [data]);

  const save = useMutation({
    mutationFn: () => api.updateBrief(bid, {
      title: b!.title, slug: b!.slug, primary_keyword: b!.primary_keyword,
      secondary_keywords: b!.secondary_keywords, search_intent: b!.search_intent,
      target_audience: b!.target_audience, outline: b!.outline, internal_links: b!.internal_links,
      recommended_cta: b!.recommended_cta, meta_title: b!.meta_title,
      meta_description: b!.meta_description, faq: b!.faq, schema_type: b!.schema_type,
    }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["brief", bid] }),
  });
  const approve = useMutation({
    mutationFn: () => api.updateBrief(bid, { status: "approved" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["brief", bid] }),
  });
  const genArticle = useMutation({
    mutationFn: () => api.generateArticle(bid),
    onSuccess: (a) => nav(`/projects/${pid}/articles/${a.id}`),
  });

  if (isLoading || !b) return <Layout><Spinner /></Layout>;

  const upd = (k: keyof Brief, v: any) => setB({ ...b, [k]: v });

  return (
    <Layout>
      <PageHeader
        title="Brief editor"
        subtitle={b.primary_keyword || ""}
        actions={
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => save.mutate()} disabled={save.isPending}><Save className="w-4 h-4" /> Save</Button>
            <Button variant="success" onClick={() => approve.mutate()} disabled={approve.isPending}>Approve</Button>
            <Button onClick={() => genArticle.mutate()} disabled={genArticle.isPending}>
              <Newspaper className="w-4 h-4" /> {genArticle.isPending ? "Generating…" : "Generate article"}
            </Button>
          </div>
        }
      />

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <Card className="p-5 space-y-4">
            <Field label="Title"><Input value={b.title} onChange={(e) => upd("title", e.target.value)} /></Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Slug"><Input value={b.slug || ""} onChange={(e) => upd("slug", e.target.value)} /></Field>
              <Field label="Primary keyword"><Input value={b.primary_keyword || ""} onChange={(e) => upd("primary_keyword", e.target.value)} /></Field>
            </div>
            <Field label="Secondary keywords" hint="comma-separated">
              <Input value={(b.secondary_keywords || []).join(", ")}
                onChange={(e) => upd("secondary_keywords", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))} />
            </Field>
            <Field label="Search intent"><Textarea rows={2} value={b.search_intent || ""} onChange={(e) => upd("search_intent", e.target.value)} /></Field>
            <Field label="Target audience"><Input value={b.target_audience || ""} onChange={(e) => upd("target_audience", e.target.value)} /></Field>
          </Card>

          {/* Outline */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-slate-900">Outline</h3>
              <Button size="sm" variant="secondary" onClick={() => upd("outline", [...b.outline, { heading: "", notes: "" }])}>
                <Plus className="w-3.5 h-3.5" /> Section
              </Button>
            </div>
            <div className="space-y-3">
              {b.outline.map((sec, i) => (
                <div key={i} className="flex gap-2 items-start">
                  <div className="flex-1 space-y-1.5">
                    <Input value={sec.heading} placeholder="Heading"
                      onChange={(e) => { const o = [...b.outline]; o[i] = { ...o[i], heading: e.target.value }; upd("outline", o); }} />
                    <Input value={sec.notes} placeholder="Notes"
                      onChange={(e) => { const o = [...b.outline]; o[i] = { ...o[i], notes: e.target.value }; upd("outline", o); }} />
                  </div>
                  <button className="text-slate-300 hover:text-rose-500 mt-2"
                    onClick={() => upd("outline", b.outline.filter((_, j) => j !== i))}><Trash2 className="w-4 h-4" /></button>
                </div>
              ))}
            </div>
          </Card>

          {/* FAQ */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-slate-900">FAQ</h3>
              <Button size="sm" variant="secondary" onClick={() => upd("faq", [...b.faq, { question: "", answer: "" }])}>
                <Plus className="w-3.5 h-3.5" /> FAQ
              </Button>
            </div>
            <div className="space-y-3">
              {b.faq.map((f, i) => (
                <div key={i} className="flex gap-2 items-start">
                  <div className="flex-1 space-y-1.5">
                    <Input value={f.question} placeholder="Question"
                      onChange={(e) => { const o = [...b.faq]; o[i] = { ...o[i], question: e.target.value }; upd("faq", o); }} />
                    <Textarea rows={2} value={f.answer} placeholder="Answer"
                      onChange={(e) => { const o = [...b.faq]; o[i] = { ...o[i], answer: e.target.value }; upd("faq", o); }} />
                  </div>
                  <button className="text-slate-300 hover:text-rose-500 mt-2"
                    onClick={() => upd("faq", b.faq.filter((_, j) => j !== i))}><Trash2 className="w-4 h-4" /></button>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Sidebar: SEO meta + links */}
        <div className="space-y-4">
          <Card className="p-5 space-y-4">
            <h3 className="font-semibold text-slate-900">SEO metadata</h3>
            <Field label="Meta title"><Input value={b.meta_title || ""} onChange={(e) => upd("meta_title", e.target.value)} /></Field>
            <Field label="Meta description"><Textarea rows={3} value={b.meta_description || ""} onChange={(e) => upd("meta_description", e.target.value)} /></Field>
            <Field label="Schema type"><Input value={b.schema_type || ""} onChange={(e) => upd("schema_type", e.target.value)} /></Field>
            <Field label="Recommended CTA"><Textarea rows={2} value={b.recommended_cta || ""} onChange={(e) => upd("recommended_cta", e.target.value)} /></Field>
          </Card>
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-slate-900">Internal links</h3>
              <Button size="sm" variant="secondary" onClick={() => upd("internal_links", [...b.internal_links, { url: "", anchor: "" }])}>
                <Plus className="w-3.5 h-3.5" />
              </Button>
            </div>
            <div className="space-y-2">
              {b.internal_links.length === 0 && <p className="text-xs text-slate-400">None. Crawl the website to enable suggestions.</p>}
              {b.internal_links.map((l, i) => (
                <div key={i} className="flex gap-2 items-center">
                  <Input value={l.anchor} placeholder="anchor"
                    onChange={(e) => { const o = [...b.internal_links]; o[i] = { ...o[i], anchor: e.target.value }; upd("internal_links", o); }} />
                  <Input value={l.url} placeholder="/url"
                    onChange={(e) => { const o = [...b.internal_links]; o[i] = { ...o[i], url: e.target.value }; upd("internal_links", o); }} />
                  <button className="text-slate-300 hover:text-rose-500"
                    onClick={() => upd("internal_links", b.internal_links.filter((_, j) => j !== i))}><Trash2 className="w-4 h-4" /></button>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </Layout>
  );
}

import { useState } from "react";
import { Project } from "../api";
import { Button, Field, Input, Textarea, Select } from "./ui";

export type ProjectFormValues = Partial<Project>;

const LANGS = ["en", "de", "fr", "es", "it", "ro", "nl", "pt"];

/** Reusable create/edit form for project fields (spec section 6 / Workflow 1). */
export default function ProjectForm({
  initial,
  onSubmit,
  submitting,
  submitLabel = "Save",
  gscProperties = [],
  requireGscProperty = false,
  disableSubmit = false,
  gscHint,
}: {
  initial?: ProjectFormValues;
  onSubmit: (v: ProjectFormValues) => void;
  submitting?: boolean;
  submitLabel?: string;
  gscProperties?: string[];
  requireGscProperty?: boolean;
  disableSubmit?: boolean;
  gscHint?: string;
}) {
  const [v, setV] = useState<ProjectFormValues>({
    name: "", site_url: "", gsc_property_url: "", language: "en", country: "",
    brand_terms: "", excluded_terms: "", target_products_services: "",
    tone_of_voice: "", cms_type: "", ...initial,
  });
  const set = (k: keyof ProjectFormValues) => (e: any) => setV({ ...v, [k]: e.target.value });

  return (
    <form
      onSubmit={(e) => { e.preventDefault(); onSubmit(v); }}
      className="grid md:grid-cols-2 gap-4"
    >
      <Field label="Project name"><Input value={v.name || ""} onChange={set("name")} required placeholder="Client A" /></Field>
      <Field label="Website URL"><Input value={v.site_url || ""} onChange={set("site_url")} required placeholder="https://example.com" /></Field>
      <Field
        label={`GSC property${requireGscProperty ? " (required)" : ""}`}
        hint={gscHint || "Must be one of the properties linked in Search Console."}
      >
        {gscProperties.length > 0 ? (
          <Select
            value={v.gsc_property_url || ""}
            onChange={set("gsc_property_url")}
            required={requireGscProperty}
          >
            <option value="">Select a Search Console property…</option>
            {gscProperties.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </Select>
        ) : (
          <Input
            value={v.gsc_property_url || ""}
            onChange={set("gsc_property_url")}
            placeholder="sc-domain:example.com"
            required={requireGscProperty}
          />
        )}
      </Field>
      <div className="grid grid-cols-2 gap-4">
        <Field label="Language">
          <Select value={v.language || "en"} onChange={set("language")}>
            {LANGS.map((l) => <option key={l} value={l}>{l}</option>)}
          </Select>
        </Field>
        <Field label="Country"><Input value={v.country || ""} onChange={set("country")} placeholder="US" /></Field>
      </div>
      <Field label="Brand terms" hint="comma-separated"><Input value={v.brand_terms || ""} onChange={set("brand_terms")} placeholder="acme, acmeapp" /></Field>
      <Field label="Excluded terms" hint="comma-separated"><Input value={v.excluded_terms || ""} onChange={set("excluded_terms")} placeholder="login, careers" /></Field>
      <div className="md:col-span-2">
        <Field label="Products / services" hint="Describe what the client offers. Used for relevance scoring & content.">
          <Textarea rows={3} value={v.target_products_services || ""} onChange={set("target_products_services")}
            placeholder="Abandoned cart email automation, ecommerce marketing tools..." />
        </Field>
      </div>
      <div className="md:col-span-2">
        <Field label="Tone of voice">
          <Textarea rows={2} value={v.tone_of_voice || ""} onChange={set("tone_of_voice")}
            placeholder="Friendly, practical, no fluff." />
        </Field>
      </div>
      <Field label="CMS type"><Input value={v.cms_type || ""} onChange={set("cms_type")} placeholder="WordPress" /></Field>
      <div className="md:col-span-2 flex justify-end">
        <Button type="submit" disabled={submitting || disableSubmit}>{submitLabel}</Button>
      </div>
    </form>
  );
}

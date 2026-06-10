import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { api } from "../api";
import Layout from "../components/Layout";
import { Card, PageHeader, Spinner, Badge, Select, Input } from "../components/ui";

export default function Queries() {
  const { id } = useParams();
  const pid = Number(id);
  const [filters, setFilters] = useState<Record<string, any>>({});
  const set = (k: string) => (e: any) => {
    const val = e.target.value;
    setFilters((f) => ({ ...f, [k]: val === "" ? undefined : val }));
  };

  const { data, isLoading } = useQuery({
    queryKey: ["queries", pid, filters],
    queryFn: () => api.listQueries(pid, filters),
  });

  return (
    <Layout>
      <PageHeader title="Search Queries" subtitle="Imported Search Console performance with SEO classification." />

      <Card className="p-4 mb-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Input placeholder="Search query…" onChange={set("search")} />
          <Select onChange={set("intent")} defaultValue="">
            <option value="">All intents</option>
            {["informational", "commercial", "transactional", "navigational", "support", "unknown"].map((i) => <option key={i} value={i}>{i}</option>)}
          </Select>
          <Select onChange={set("question")} defaultValue="">
            <option value="">Question?</option><option value="true">Questions only</option><option value="false">Non-questions</option>
          </Select>
          <Select onChange={set("long_tail")} defaultValue="">
            <option value="">Long-tail?</option><option value="true">Long-tail only</option><option value="false">Head terms</option>
          </Select>
          <Input type="number" placeholder="min impressions" onChange={set("min_impressions")} />
          <Input type="number" step="0.1" placeholder="min position" onChange={set("min_position")} />
          <Input type="number" step="0.1" placeholder="max position" onChange={set("max_position")} />
          <Select onChange={set("branded")} defaultValue="">
            <option value="">Branded?</option><option value="false">Non-branded</option><option value="true">Branded only</option>
          </Select>
        </div>
      </Card>

      {isLoading ? (
        <Spinner />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-2.5">Query</th>
                  <th className="text-right px-3">Clicks</th>
                  <th className="text-right px-3">Impr.</th>
                  <th className="text-right px-3">CTR</th>
                  <th className="text-right px-3">Pos.</th>
                  <th className="text-left px-3">Intent</th>
                  <th className="text-left px-3">Tags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data || []).map((q) => (
                  <tr key={q.id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 max-w-xs">
                      <div className="text-slate-800 truncate">{q.query}</div>
                      {q.page_url && <div className="text-xs text-slate-400 truncate">{q.page_url}</div>}
                    </td>
                    <td className="text-right px-3 tabular-nums">{q.clicks}</td>
                    <td className="text-right px-3 tabular-nums">{q.impressions.toLocaleString()}</td>
                    <td className="text-right px-3 tabular-nums">{(q.ctr * 100).toFixed(1)}%</td>
                    <td className="text-right px-3 tabular-nums">{q.position.toFixed(1)}</td>
                    <td className="px-3">{q.intent && <Badge color="blue">{q.intent}</Badge>}</td>
                    <td className="px-3">
                      <div className="flex gap-1 flex-wrap">
                        {q.is_branded ? <Badge color="amber">brand</Badge> : null}
                        {q.is_question ? <Badge color="indigo">Q</Badge> : null}
                        {q.is_long_tail ? <Badge color="slate">long-tail</Badge> : null}
                      </div>
                    </td>
                  </tr>
                ))}
                {(!data || data.length === 0) && (
                  <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">No queries. Import GSC data first.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </Layout>
  );
}

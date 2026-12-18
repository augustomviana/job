import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { api, fmtDate, qs } from "../api/client";
import { STATUSES, type CalibrationStatus, type JobStatus, type JobSummary } from "../api/types";
import { BandBadge, Button, Card, Empty, ErrorBox, Input, ScoreCell, Select, Spinner, STATUS_LABEL, STATUS_STYLE, cx } from "../components/ui";

const FILTER_KEYS = ["q", "band", "source", "company", "status", "date_from", "date_to"] as const;

export function StatusSelect({ job, onChanged }: { job: { id: number; status: JobStatus }; onChanged?: () => void }) {
  const qc = useQueryClient();
  const m = useMutation({
    mutationFn: (status: string) => api.patch(`/api/jobs/${job.id}/status`, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["jobs"] });
      qc.invalidateQueries({ queryKey: ["job", job.id] });
      qc.invalidateQueries({ queryKey: ["facets"] });
      qc.invalidateQueries({ queryKey: ["calibration"] });
      onChanged?.();
    },
  });
  return (
    <select
      value={job.status}
      disabled={m.isPending}
      onClick={(e) => e.stopPropagation()}
      onChange={(e) => m.mutate(e.target.value)}
      className={cx("cursor-pointer rounded px-1.5 py-0.5 text-xs font-semibold outline-none", STATUS_STYLE[job.status])}
      title="Mudar status (a data fica registrada)"
    >
      {STATUSES.map((s) => (
        <option key={s} value={s} className="bg-white text-slate-900 dark:bg-slate-900 dark:text-slate-100">
          {STATUS_LABEL[s]}
        </option>
      ))}
    </select>
  );
}

export function JobsPage() {
  const [params, setParams] = useSearchParams();
  const filters = Object.fromEntries(FILTER_KEYS.map((k) => [k, params.get(k) ?? ""])) as Record<(typeof FILTER_KEYS)[number], string>;
  const setFilter = (k: string, v: string) => {
    const p = new URLSearchParams(params);
    if (v) p.set(k, v);
    else p.delete(k);
    setParams(p, { replace: true });
  };

  const jobs = useQuery({
    queryKey: ["jobs", filters],
    queryFn: () => api.get<{ total: number; items: JobSummary[] }>(`/api/jobs${qs({ ...filters, limit: 1000 })}`),
    placeholderData: keepPreviousData,
  });
  const facets = useQuery({
    queryKey: ["facets"],
    queryFn: () => api.get<{ sources: string[]; companies: string[]; status_counts: Record<string, number> }>("/api/jobs/facets"),
  });
  const calib = useQuery({ queryKey: ["calibration"], queryFn: () => api.get<CalibrationStatus>("/api/calibration/status") });

  const hasFilters = FILTER_KEYS.some((k) => filters[k]);
  const sourceGroups = Array.from(new Set((facets.data?.sources ?? []).map((s) => (s.includes(":") ? s.split(":")[0] : s))));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Vagas</h1>
          <p className="text-sm text-slate-500">
            Ordenadas pela <b>nota de aderência</b> (0–100) ao seu perfil. A nota <b>não é probabilidade de contratação</b>.
          </p>
        </div>
        <a href={`/api/jobs/export.csv${qs(filters)}`} className="no-underline">
          <Button>Exportar CSV</Button>
        </a>
      </div>

      {calib.data && (
        <div className="text-xs text-slate-500">
          Calibração (fase 2): {calib.data.with_known_outcome} de {calib.data.min_required} candidaturas com resultado conhecido
          {calib.data.missing > 0 ? ` — faltam ${calib.data.missing} para converter a nota em probabilidade.` : " — pronto para treinar."}
        </div>
      )}

      <Card>
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4 xl:grid-cols-8">
          <Input className="col-span-2" placeholder="Buscar título, empresa, local…" value={filters.q} onChange={(e) => setFilter("q", e.target.value)} />
          <Select value={filters.band} onChange={(e) => setFilter("band", e.target.value)}>
            <option value="">Todas as faixas</option>
            <option value="FORTE">FORTE (≥ 75)</option>
            <option value="MEDIA">MÉDIA (55–74)</option>
            <option value="FRACA">FRACA (&lt; 55)</option>
          </Select>
          <Select value={filters.status} onChange={(e) => setFilter("status", e.target.value)}>
            <option value="">Todos os status</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {STATUS_LABEL[s]} ({facets.data?.status_counts[s] ?? 0})
              </option>
            ))}
          </Select>
          <Select value={filters.source} onChange={(e) => setFilter("source", e.target.value)}>
            <option value="">Todas as fontes</option>
            {sourceGroups.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </Select>
          <Select value={filters.company} onChange={(e) => setFilter("company", e.target.value)}>
            <option value="">Todas as empresas</option>
            {(facets.data?.companies ?? []).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>
          <Input type="date" title="Coletada a partir de" value={filters.date_from} onChange={(e) => setFilter("date_from", e.target.value)} />
          <Input type="date" title="Coletada até" value={filters.date_to} onChange={(e) => setFilter("date_to", e.target.value)} />
        </div>
        <div className="mt-2 flex items-center gap-3 text-xs text-slate-500">
          <span>{jobs.data ? `${jobs.data.total} vaga(s)` : ""}</span>
          {jobs.isFetching && <Spinner className="h-3 w-3" />}
          {hasFilters && (
            <button className="text-indigo-600 hover:underline" onClick={() => setParams(new URLSearchParams(), { replace: true })}>
              limpar filtros
            </button>
          )}
        </div>
      </Card>

      <ErrorBox error={jobs.error} />

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <table className="w-full text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
            <tr>
              <th className="px-3 py-2">Nota</th>
              <th className="px-3 py-2">Faixa</th>
              <th className="px-3 py-2">Vaga</th>
              <th className="px-3 py-2">Principais lacunas</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Fonte</th>
              <th className="px-3 py-2">Coletada</th>
            </tr>
          </thead>
          <tbody>
            {jobs.data?.items.map((j) => (
              <tr key={j.id} className="border-b border-slate-100 align-top hover:bg-slate-50 dark:border-slate-800/70 dark:hover:bg-slate-800/40">
                <td className="px-3 py-2">
                  <ScoreCell score={j.score} band={j.band} />
                </td>
                <td className="px-3 py-2">
                  <BandBadge band={j.band} />
                </td>
                <td className="max-w-md px-3 py-2">
                  <Link to={`/vagas/${j.id}`} className="font-medium text-slate-900 hover:text-indigo-600 dark:text-slate-100 dark:hover:text-indigo-400">
                    {j.title || "(sem título)"}
                  </Link>
                  <div className="text-xs text-slate-500">
                    {j.company || "—"} · {j.location || "local não informado"}
                  </div>
                  {j.eligibility === "INELEGIVEL" && <div className="mt-0.5 text-xs text-rose-600 dark:text-rose-400">{j.eligibility_reason}</div>}
                  {j.extraction_status === "ERRO_EXTRACAO" && <div className="mt-0.5 text-xs text-rose-600">Erro na extração — abra para tentar de novo</div>}
                  {j.extraction_status === "PENDENTE" && <div className="mt-0.5 text-xs text-slate-400">Aguardando avaliação do LLM</div>}
                </td>
                <td className="max-w-xs px-3 py-2 text-xs text-slate-600 dark:text-slate-400">
                  <ul className="space-y-0.5">
                    {j.top_gaps.map((g, i) => (
                      <li key={i} className="line-clamp-2">
                        • {g}
                      </li>
                    ))}
                  </ul>
                </td>
                <td className="px-3 py-2">
                  <StatusSelect job={j} />
                </td>
                <td className="px-3 py-2 text-xs text-slate-500">
                  {j.attribution ? (
                    <a href={j.url} target="_blank" rel="noopener" className="hover:underline">
                      via {j.attribution}
                    </a>
                  ) : (
                    j.source
                  )}
                </td>
                <td className="whitespace-nowrap px-3 py-2 text-xs text-slate-500">{fmtDate(j.collected_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {jobs.isLoading && (
          <Empty>
            <Spinner />
          </Empty>
        )}
        {jobs.data && jobs.data.items.length === 0 && (
          <Empty>{hasFilters ? "Nenhuma vaga com esses filtros." : "Nenhuma vaga ainda. Vá em Coleta → Coletar agora, ou cole uma vaga em Entrada manual."}</Empty>
        )}
      </div>
    </div>
  );
}

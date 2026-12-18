import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api, fmtDate } from "../api/client";
import type { JobDetail } from "../api/types";
import { BandBadge, Bar, Button, Card, EligibilityBadge, ErrorBox, Notice, ScoreCell, Spinner, STATUS_LABEL, cx } from "../components/ui";
import { StatusSelect } from "./JobsPage";

const LEVEL_LABEL: Record<string, string> = { producao: "produção", projeto: "projeto", estudado: "estudado" };

export function JobResult({ job }: { job: JobDetail }) {
  const qc = useQueryClient();
  const retry = useMutation({
    mutationFn: () => api.post<JobDetail>(`/api/jobs/${job.id}/retry`),
    onSuccess: (d) => {
      qc.setQueryData(["job", job.id], d);
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
  });
  const d = job.score_detail;
  const ex = job.extraction;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-xl font-bold">{job.title || "(sem título)"}</h1>
          <div className="text-sm text-slate-500">
            {job.company || "—"} · {job.location || "local não informado"} ·{" "}
            {job.attribution ? `via ${job.attribution}` : job.source}
          </div>
          {job.url && (
            <a href={job.url} target="_blank" rel="noopener" className="text-sm text-indigo-600 hover:underline dark:text-indigo-400">
              Abrir vaga original ↗
            </a>
          )}
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-3xl">
              <ScoreCell score={job.score} band={job.band} />
            </div>
            <div className="text-xs text-slate-500">aderência (não é probabilidade)</div>
          </div>
          <BandBadge band={job.band} />
          <StatusSelect job={job} />
        </div>
      </div>

      {job.recommendation && <Notice tone={job.band === "FORTE" ? "ok" : job.eligibility === "INELEGIVEL" ? "warn" : "info"}>{job.recommendation}</Notice>}

      {job.extraction_status === "ERRO_EXTRACAO" && (
        <Card title="Erro na extração">
          <p className="mb-2 text-sm text-rose-700 dark:text-rose-300">{job.extraction_error}</p>
          <Button variant="primary" loading={retry.isPending} onClick={() => retry.mutate()}>
            Tentar de novo
          </Button>
          <ErrorBox error={retry.error} />
        </Card>
      )}
      {job.extraction_status === "PENDENTE" && (
        <Notice tone="warn">
          Aguardando o LLM. {job.extraction_error}{" "}
          <Button className="ml-2" loading={retry.isPending} onClick={() => retry.mutate()}>
            Avaliar agora
          </Button>
        </Notice>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Card title="Elegibilidade">
            <div className="flex flex-wrap items-center gap-2">
              <EligibilityBadge e={job.eligibility} />
              <span className="text-sm">{job.eligibility_reason}</span>
              {job.eligibility_source && <span className="text-xs text-slate-400">(fonte: {job.eligibility_source === "regra" ? "regra em código" : "campo extraído pelo LLM"})</span>}
            </div>
            {job.eligibility_snippet && (
              <blockquote className="mt-2 border-l-4 border-slate-300 pl-3 text-sm italic text-slate-700 dark:border-slate-600 dark:text-slate-300">
                “{job.eligibility_snippet}”
              </blockquote>
            )}
          </Card>

          {d && (
            <Card title="Nota por componente">
              <div className="space-y-3">
                {Object.entries(d.components).map(([k, c]) => (
                  <div key={k}>
                    <div className="mb-1 flex justify-between text-sm">
                      <span className="font-medium">
                        {c.label} <span className="text-xs font-normal text-slate-400">peso {c.weight}</span>
                      </span>
                      <span className="tabular-nums text-slate-500">
                        {c.points.toFixed(1)} / {c.max_points.toFixed(1)}
                      </span>
                    </div>
                    <Bar value={c.value} />
                    <div className="mt-0.5 text-xs text-slate-500">{c.detail}</div>
                  </div>
                ))}
              </div>
              {d.penalties.length > 0 && (
                <div className="mt-3 space-y-1">
                  {d.penalties.map((p, i) => (
                    <div key={i} className="rounded bg-rose-50 px-2 py-1 text-sm font-semibold text-rose-700 dark:bg-rose-950/50 dark:text-rose-300">
                      Penalidade forte (×{p.factor}): {p.reason}
                    </div>
                  ))}
                  <div className="text-xs text-slate-500">
                    Soma dos componentes: {d.raw_score.toFixed(1)} → nota final {d.score.toFixed(1)}
                  </div>
                </div>
              )}
            </Card>
          )}

          <Card title="Descrição">
            <div className="max-h-[32rem] overflow-y-auto whitespace-pre-wrap text-sm leading-relaxed text-slate-700 dark:text-slate-300">{job.description}</div>
          </Card>
        </div>

        <div className="space-y-4">
          {d && (
            <Card title="Maiores lacunas">
              <ol className="space-y-2 text-sm">
                {d.top_gaps.map((g, i) => (
                  <li key={i} className={cx("rounded px-2 py-1", g.highlight ? "bg-rose-50 font-semibold text-rose-700 dark:bg-rose-950/50 dark:text-rose-300" : "bg-slate-50 dark:bg-slate-800/60")}>
                    {i + 1}. {g.text} <span className="text-xs font-normal text-slate-400">(−{g.impact} pts)</span>
                  </li>
                ))}
                {d.top_gaps.length === 0 && <li className="text-slate-500">Nenhuma lacuna relevante.</li>}
              </ol>
              {d.all_gaps.length > 3 && (
                <details className="mt-2 text-xs text-slate-500">
                  <summary className="cursor-pointer">Todas as lacunas ({d.all_gaps.length})</summary>
                  <ul className="mt-1 space-y-0.5">
                    {d.all_gaps.slice(3).map((g, i) => (
                      <li key={i}>• {g.text}</li>
                    ))}
                  </ul>
                </details>
              )}
            </Card>
          )}
          {d && (
            <Card title="Competências que batem">
              <div className="flex flex-wrap gap-1.5">
                {d.matches.map((m, i) => (
                  <span
                    key={i}
                    title={`Vaga: ${m.requirement} · seu nível: ${LEVEL_LABEL[m.level]}`}
                    className={cx(
                      "rounded px-1.5 py-0.5 text-xs",
                      m.level === "producao" ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200" : m.level === "projeto" ? "bg-sky-100 text-sky-800 dark:bg-sky-900/50 dark:text-sky-200" : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
                    )}
                  >
                    {m.skill}
                    {m.kind === "desejavel" && " (desej.)"} · {LEVEL_LABEL[m.level]}
                  </span>
                ))}
                {d.matches.length === 0 && <span className="text-sm text-slate-500">Nenhuma.</span>}
              </div>
            </Card>
          )}
          {ex && (
            <Card title="O que o LLM extraiu">
              <dl className="space-y-1.5 text-xs">
                <Row k="Nível" v={ex.seniority} />
                <Row k="Anos mínimos" v={ex.years_experience_min ?? "—"} />
                <Row k="Obrigatórias" v={(ex.required_skills || []).join(", ") || "—"} />
                <Row k="Desejáveis" v={(ex.preferred_skills || []).join(", ") || "—"} />
                <Row k="Domínios" v={(ex.business_domains || []).join(", ") || "—"} />
                <Row k="Idiomas" v={(ex.language_requirements || []).map((l: any) => `${l.language} ${l.level}${l.required ? "" : " (desej.)"}`).join(", ") || "—"} />
                <Row k="Modalidade" v={ex.work_mode} />
                <Row k="Escopo remoto" v={`${ex.work_restrictions?.remote_scope} ${(ex.work_restrictions?.allowed_countries || []).join(", ")}`} />
                <Row k="Salário" v={ex.salary_min || ex.salary_max ? `${ex.salary_min ?? "?"}–${ex.salary_max ?? "?"} ${ex.salary_currency ?? ""} / ${ex.salary_period ?? ""}` : "—"} />
              </dl>
              <div className="mt-2 text-[11px] text-slate-400">
                {job.llm_model} · {job.tokens_in} tokens entrada / {job.tokens_out} saída
              </div>
            </Card>
          )}
          <Card title="Histórico de status">
            <ul className="space-y-1 text-xs">
              {job.history.map((h, i) => (
                <li key={i}>
                  {fmtDate(h.at, true)} — {h.from ? `${STATUS_LABEL[h.from as keyof typeof STATUS_LABEL] ?? h.from} → ` : ""}
                  <b>{STATUS_LABEL[h.to as keyof typeof STATUS_LABEL] ?? h.to}</b> <span className="text-slate-400">({h.by})</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}

function Row({ k, v }: { k: string; v: any }) {
  return (
    <div className="grid grid-cols-3 gap-2">
      <dt className="text-slate-500">{k}</dt>
      <dd className="col-span-2">{String(v)}</dd>
    </div>
  );
}

export function JobDetailPage() {
  const { id } = useParams();
  const jobId = Number(id);
  const q = useQuery({ queryKey: ["job", jobId], queryFn: () => api.get<JobDetail>(`/api/jobs/${jobId}`) });
  return (
    <div className="space-y-4">
      <Link to="/" onClick={(e) => { if (window.history.length > 1) { e.preventDefault(); window.history.back(); } }} className="text-sm text-indigo-600 hover:underline dark:text-indigo-400">
        ← Voltar
      </Link>
      {q.isLoading && <Spinner />}
      <ErrorBox error={q.error} />
      {q.data && <JobResult job={q.data} />}
    </div>
  );
}

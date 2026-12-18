import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, fmtDate } from "../api/client";
import type { CollectionRun } from "../api/types";
import { Badge, Button, Card, Empty, ErrorBox, Notice, Spinner, cx } from "../components/ui";

interface Status {
  running: boolean;
  last_run: CollectionRun | null;
  next_run: string | null;
  extraction_counts: Record<string, number>;
}

export function CollectPage() {
  const qc = useQueryClient();
  const status = useQuery({
    queryKey: ["collect-status"],
    queryFn: () => api.get<Status>("/api/collect/status"),
    refetchInterval: (q) => (q.state.data?.running ? 2000 : 15000),
  });
  const runs = useQuery({
    queryKey: ["collect-runs"],
    queryFn: () => api.get<CollectionRun[]>("/api/collect/runs"),
    refetchInterval: status.data?.running ? 3000 : false,
  });
  const run = useMutation({
    mutationFn: () => api.post<{ started: boolean; message?: string }>("/api/collect/run"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["collect-status"] });
      qc.invalidateQueries({ queryKey: ["collect-runs"] });
    },
  });
  const evalPending = useMutation({
    mutationFn: () => api.post<{ evaluated: number; errors: number }>("/api/collect/evaluate-pending"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["collect-status"] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
  });
  const s = status.data;
  const last = s?.last_run;
  const pend = s?.extraction_counts?.PENDENTE ?? 0;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Coleta</h1>
          <p className="text-sm text-slate-500">
            Fontes: Remotive, Remote OK, Himalayas e as <Link to="/empresas" className="text-indigo-600 hover:underline">empresas cadastradas</Link>. Só vagas cujo título bate
            com as palavras-chave vão para o LLM.
          </p>
        </div>
        <div className="flex gap-2">
          {pend > 0 && !s?.running && (
            <Button loading={evalPending.isPending} onClick={() => evalPending.mutate()}>
              Avaliar {pend} pendente(s)
            </Button>
          )}
          <Button variant="primary" loading={run.isPending || s?.running} onClick={() => run.mutate()}>
            {s?.running ? "Coletando…" : "Coletar agora"}
          </Button>
        </div>
      </div>
      <ErrorBox error={run.error || evalPending.error} />
      {run.data && !run.data.started && <Notice tone="warn">{run.data.message}</Notice>}
      {evalPending.data && (
        <Notice tone="ok">
          {evalPending.data.evaluated} vaga(s) avaliada(s), {evalPending.data.errors} com erro de extração.
        </Notice>
      )}

      <div className="grid gap-4 md:grid-cols-4">
        <Stat label="Última execução" value={last ? fmtDate(last.started_at, true) : "—"} sub={last ? `${last.trigger} · ${last.status}` : ""} />
        <Stat label="Vagas novas (última)" value={last?.new_jobs ?? "—"} />
        <Stat label="Avaliadas pelo LLM (última)" value={last?.evaluated ?? "—"} sub={last?.extraction_errors ? `${last.extraction_errors} com erro` : ""} />
        <Stat label="Próxima coleta agendada" value={s?.next_run ? fmtDate(s.next_run, true) : "desativada"} sub={<Link to="/configuracoes" className="text-indigo-600 hover:underline">mudar horário</Link>} />
      </div>
      {s && (
        <div className="text-xs text-slate-500">
          No banco: {Object.entries(s.extraction_counts).map(([k, v]) => `${k}: ${v}`).join(" · ") || "nenhuma vaga"}
        </div>
      )}

      <Card title="Execuções">
        {runs.isLoading && <Spinner />}
        {runs.data?.length === 0 && <Empty>Nenhuma coleta ainda.</Empty>}
        <div className="space-y-3">
          {runs.data?.map((r) => (
            <div key={r.id} className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <Badge className={cx(r.status === "CONCLUIDA" ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200" : r.status === "ERRO" ? "bg-rose-100 text-rose-800 dark:bg-rose-900/50 dark:text-rose-200" : "bg-sky-100 text-sky-800 dark:bg-sky-900/50 dark:text-sky-200")}>
                  {r.status}
                </Badge>
                <span className="font-medium">#{r.id}</span>
                <span className="text-slate-500">
                  {fmtDate(r.started_at, true)} · {r.trigger}
                </span>
                <span className="text-slate-500">
                  · {r.new_jobs} novas · {r.evaluated} avaliadas
                  {r.extraction_errors ? ` · ${r.extraction_errors} erros de extração` : ""}
                  {r.pending_left ? ` · ${r.pending_left} pendentes` : ""} · {(r.tokens_in + r.tokens_out).toLocaleString("pt-BR")} tokens
                </span>
              </div>
              {r.message && <div className="mt-1 text-xs text-rose-600 dark:text-rose-400">{r.message}</div>}
              {Object.keys(r.sources || {}).length > 0 && (
                <table className="mt-2 w-full text-xs">
                  <thead className="text-left text-slate-500">
                    <tr>
                      <th className="py-0.5 font-medium">Fonte</th>
                      <th className="font-medium">Recebidas</th>
                      <th className="font-medium">Batem palavra-chave</th>
                      <th className="font-medium">Novas</th>
                      <th className="font-medium">Erro</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(r.sources).map(([name, v]) => (
                      <tr key={name} className="border-t border-slate-100 dark:border-slate-800">
                        <td className="py-0.5">{name}</td>
                        <td>{v.fetched}</td>
                        <td>{v.matched}</td>
                        <td>{v.new}</td>
                        <td className="text-rose-600 dark:text-rose-400">{v.error ?? ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

function Stat({ label, value, sub }: { label: string; value: React.ReactNode; sub?: React.ReactNode }) {
  return (
    <Card>
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 text-xl font-bold">{value}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </Card>
  );
}

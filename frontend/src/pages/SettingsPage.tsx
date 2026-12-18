import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { CalibrationStatus, Settings } from "../api/types";
import { Button, Card, ErrorBox, Input, Label, Notice, Spinner, Textarea } from "../components/ui";

const WEIGHT_LABEL: Record<keyof Settings["weights"], string> = {
  obrigatorias: "Competências obrigatórias",
  desejaveis: "Competências desejáveis",
  senioridade: "Senioridade",
  dominio: "Domínio de negócio",
  idioma: "Idioma",
  anos: "Anos de experiência",
};

const synToText = (s: Record<string, string[]>) =>
  Object.entries(s)
    .map(([k, v]) => `${k} = ${v.join(", ")}`)
    .join("\n");
const textToSyn = (t: string) => {
  const out: Record<string, string[]> = {};
  for (const line of t.split("\n")) {
    const [k, ...rest] = line.split("=");
    if (!k.trim()) continue;
    out[k.trim()] = rest.join("=").split(",").map((x) => x.trim()).filter(Boolean);
  }
  return out;
};

export function SettingsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["settings"], queryFn: () => api.get<{ settings: Settings; defaults: Settings }>("/api/settings") });
  const calib = useQuery({ queryKey: ["calibration"], queryFn: () => api.get<CalibrationStatus>("/api/calibration/status") });
  const [s, setS] = useState<Settings | null>(null);
  const [synText, setSynText] = useState("");
  const [kwText, setKwText] = useState("");
  const [timesText, setTimesText] = useState("");

  const load = (x: Settings) => {
    setS(structuredClone(x));
    setSynText(synToText(x.synonyms));
    setKwText(x.keywords.join("\n"));
    setTimesText(x.schedule.times.join(", "));
  };
  useEffect(() => {
    if (q.data && !s) load(q.data.settings);
  }, [q.data, s]);

  const save = useMutation({
    mutationFn: () => {
      const body: Settings = {
        ...s!,
        synonyms: textToSyn(synText),
        keywords: kwText.split("\n").map((x) => x.trim()).filter(Boolean),
        schedule: { ...s!.schedule, times: timesText.split(/[,\s]+/).map((x) => x.trim()).filter(Boolean) },
      };
      return api.put<{ settings: Settings; rescored: number }>("/api/settings", body);
    },
    onSuccess: (r) => {
      load(r.settings);
      qc.setQueryData(["settings"], (old: any) => ({ ...old, settings: r.settings }));
      qc.invalidateQueries({ queryKey: ["jobs"] });
      qc.invalidateQueries({ queryKey: ["collect-status"] });
    },
  });

  if (!s) return q.isLoading ? <Spinner /> : <ErrorBox error={q.error} />;
  const wsum = Object.values(s.weights).reduce((a, b) => a + Number(b), 0);
  const num = (v: string) => (v === "" ? 0 : Number(v));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Configurações</h1>
          <p className="text-sm text-slate-500">Ao salvar, todas as notas são recalculadas em código, sem chamar o LLM de novo.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" onClick={() => q.data && load(q.data.defaults)}>
            Restaurar padrões
          </Button>
          <Button variant="primary" loading={save.isPending} onClick={() => save.mutate()}>
            Salvar e recalcular
          </Button>
        </div>
      </div>
      <ErrorBox error={save.error} />
      {save.data && <Notice tone="ok">Salvo. {save.data.rescored} vaga(s) recalculada(s).</Notice>}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={`Pesos da nota (soma ${wsum}${wsum !== 100 ? " — a nota é normalizada pela soma" : ""})`}>
          <div className="grid grid-cols-2 gap-3">
            {(Object.keys(WEIGHT_LABEL) as (keyof Settings["weights"])[]).map((k) => (
              <div key={k}>
                <Label>{WEIGHT_LABEL[k]} (%)</Label>
                <Input type="number" min={0} value={s.weights[k]} onChange={(e) => setS({ ...s, weights: { ...s.weights, [k]: num(e.target.value) } })} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Níveis, faixas e penalidades">
          <div className="grid grid-cols-3 gap-3">
            {(["producao", "projeto", "estudado"] as const).map((k) => (
              <div key={k}>
                <Label>Nível {k}</Label>
                <Input type="number" min={0} max={1} step={0.05} value={s.skill_level_values[k]} onChange={(e) => setS({ ...s, skill_level_values: { ...s.skill_level_values, [k]: num(e.target.value) } })} />
              </div>
            ))}
            <div>
              <Label>FORTE a partir de</Label>
              <Input type="number" value={s.bands.forte} onChange={(e) => setS({ ...s, bands: { ...s.bands, forte: num(e.target.value) } })} />
            </div>
            <div>
              <Label>MÉDIA a partir de</Label>
              <Input type="number" value={s.bands.media} onChange={(e) => setS({ ...s, bands: { ...s.bands, media: num(e.target.value) } })} />
            </div>
            <div />
            <div className="col-span-3 grid grid-cols-2 gap-3">
              <div>
                <Label hint="(multiplica a nota)">Penalidade: vaga staff/principal</Label>
                <Input type="number" min={0} max={1} step={0.05} value={s.penalties.senioridade_staff} onChange={(e) => setS({ ...s, penalties: { ...s.penalties, senioridade_staff: num(e.target.value) } })} />
              </div>
              <div>
                <Label hint="(multiplica a nota)">Penalidade: inglês fluente/nativo exigido</Label>
                <Input type="number" min={0} max={1} step={0.05} value={s.penalties.idioma_fluente} onChange={(e) => setS({ ...s, penalties: { ...s.penalties, idioma_fluente: num(e.target.value) } })} />
              </div>
            </div>
          </div>
        </Card>

        <Card title="Coleta agendada">
          <div className="space-y-3">
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={s.schedule.enabled} onChange={(e) => setS({ ...s, schedule: { ...s.schedule, enabled: e.target.checked } })} />
              Coletar automaticamente (o backend precisa estar rodando)
            </label>
            <div>
              <Label hint="(HH:MM, separados por vírgula)">Horários</Label>
              <Input value={timesText} onChange={(e) => setTimesText(e.target.value)} placeholder="08:00, 18:00" />
            </div>
            <div>
              <Label hint="(o resto fica pendente para a próxima)">Máximo de vagas enviadas ao LLM por coleta</Label>
              <Input type="number" min={1} value={s.max_llm_per_run} onChange={(e) => setS({ ...s, max_llm_per_run: num(e.target.value) })} />
            </div>
          </div>
        </Card>

        <Card title="Calibração (fase 2)">
          {calib.data && (
            <div className="space-y-2 text-sm">
              <div>
                Candidaturas: <b>{calib.data.applications}</b> · com resultado conhecido: <b>{calib.data.with_known_outcome}</b> de {calib.data.min_required} (positivas:{" "}
                {calib.data.positives})
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                <div className="h-full bg-indigo-500" style={{ width: `${Math.min(100, (calib.data.with_known_outcome / calib.data.min_required) * 100)}%` }} />
              </div>
              <div className="text-slate-500">
                {calib.data.missing > 0
                  ? `Faltam ${calib.data.missing} para treinar a regressão logística que converte a nota em probabilidade.`
                  : "Dados suficientes: rode backend\\.venv\\Scripts\\python -m app.calibration.train_calibration"}
              </div>
              <div className="text-xs text-slate-400">{calib.data.definition}</div>
            </div>
          )}
        </Card>

        <Card title="Palavras-chave dos cargos-alvo (uma por linha)">
          <p className="mb-2 text-xs text-slate-500">Só vagas cujo título contém uma destas palavras são salvas e enviadas ao LLM.</p>
          <Textarea rows={14} value={kwText} onChange={(e) => setKwText(e.target.value)} />
        </Card>

        <Card title="Sinônimos (canônico = apelido, apelido)">
          <p className="mb-2 text-xs text-slate-500">Valem para competências e domínios. Ex.: <code>postgresql = postgres, psql</code></p>
          <Textarea rows={14} value={synText} onChange={(e) => setSynText(e.target.value)} />
        </Card>
      </div>
    </div>
  );
}

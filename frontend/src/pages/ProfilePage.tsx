import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api, fmtDate } from "../api/client";
import type { DiffItem, ExtractResult, LangLevel, Profile, ProfileState, ResumeInfo, Seniority, SkillLevel } from "../api/types";
import { Button, Card, ErrorBox, Input, Label, Notice, Select, Spinner, cx } from "../components/ui";

const EMPTY_PROFILE: Profile = {
  name: null, current_title: null, seniority: "senior", years_experience: 0, skills: [], business_domains: [],
  languages: [], english_level: "intermediario", location: null,
};
const LEVELS: { v: SkillLevel; label: string }[] = [
  { v: "producao", label: "Produção" },
  { v: "projeto", label: "Projeto" },
  { v: "estudado", label: "Estudado" },
];
const LANG_LEVELS: LangLevel[] = ["basico", "intermediario", "avancado", "fluente", "nativo"];
const LANG_LEVEL_LABEL: Record<LangLevel, string> = { basico: "Básico", intermediario: "Intermediário", avancado: "Avançado", fluente: "Fluente", nativo: "Nativo" };
const SENIORITIES: Seniority[] = ["junior", "pleno", "senior", "staff", "principal"];
const norm = (s: string) => s.trim().toLowerCase();

function applyDiff(p: Profile, d: DiffItem): Profile {
  const next: Profile = structuredClone(p);
  if (d.kind === "campo" && d.field) (next as any)[d.field] = d.new;
  else if (d.kind === "competencia_nova") next.skills.push(d.new);
  else if (d.kind === "competencia_nivel") next.skills = next.skills.map((s) => (norm(s.name) === norm(d.saved.name) ? { ...s, level: d.new.level } : s));
  else if (d.kind === "competencia_ausente") next.skills = next.skills.filter((s) => norm(s.name) !== norm(d.saved.name));
  else if (d.kind === "dominio_novo") next.business_domains.push(d.new);
  else if (d.kind === "idioma") {
    const i = next.languages.findIndex((l) => norm(l.language) === norm(d.new.language));
    if (i >= 0) next.languages[i] = d.new;
    else next.languages.push(d.new);
  }
  return next;
}

function ResumeCard({ lang, info }: { lang: "pt" | "en"; info: ResumeInfo | null }) {
  const qc = useQueryClient();
  const ref = useRef<HTMLInputElement>(null);
  const [showText, setShowText] = useState(false);
  const up = useMutation({
    mutationFn: (f: File) => {
      const fd = new FormData();
      fd.append("file", f);
      return api.post<ResumeInfo>(`/api/profile/resume/${lang}`, fd);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["profile"] }),
  });
  return (
    <Card title={lang === "pt" ? "Currículo em português" : "Currículo em inglês"}>
      {info ? (
        <div className="space-y-1 text-sm">
          <div className="font-medium">{info.filename}</div>
          <div className="text-xs text-slate-500">
            enviado em {fmtDate(info.uploaded_at, true)} · {info.chars.toLocaleString("pt-BR")} caracteres · leitura: {info.text_method}
          </div>
          <div className="flex gap-3 text-xs">
            <a className="text-indigo-600 hover:underline" href={`/api/profile/resume/${lang}/file`}>
              baixar original
            </a>
            <button className="text-indigo-600 hover:underline" onClick={() => setShowText(!showText)}>
              {showText ? "ocultar texto extraído" : "ver texto extraído"}
            </button>
          </div>
          {showText && <pre className="mt-2 max-h-60 overflow-auto whitespace-pre-wrap rounded bg-slate-50 p-2 text-xs dark:bg-slate-800">{info.preview}{info.chars > 1500 ? "\n…" : ""}</pre>}
        </div>
      ) : (
        <p className="text-sm text-slate-500">Nenhum arquivo enviado.</p>
      )}
      <input ref={ref} type="file" accept=".pdf,.docx,.md,.txt" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) up.mutate(f); e.target.value = ""; }} />
      <div className="mt-3 flex items-center gap-2">
        <Button loading={up.isPending} onClick={() => ref.current?.click()}>
          {info ? "Substituir arquivo" : "Enviar arquivo"}
        </Button>
        <span className="text-xs text-slate-400">PDF, DOCX, MD ou TXT</span>
      </div>
      <div className="mt-2">
        <ErrorBox error={up.error} />
      </div>
    </Card>
  );
}

export function ProfilePage() {
  const qc = useQueryClient();
  const state = useQuery({ queryKey: ["profile"], queryFn: () => api.get<ProfileState>("/api/profile") });
  const [draft, setDraft] = useState<Profile | null>(null);
  const [dirty, setDirty] = useState(false);
  const [extract, setExtract] = useState<ExtractResult | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [newSkill, setNewSkill] = useState({ name: "", level: "producao" as SkillLevel });
  const [newDomain, setNewDomain] = useState("");

  useEffect(() => {
    if (state.data && draft === null) setDraft(state.data.profile ?? null);
  }, [state.data, draft]);

  const update = (p: Profile) => {
    setDraft(p);
    setDirty(true);
  };

  const ext = useMutation({
    mutationFn: () => api.post<ExtractResult>("/api/profile/extract"),
    onSuccess: (r) => {
      setExtract(r);
      setSelected(new Set(r.diff.filter((d) => d.kind !== "competencia_ausente").map((d) => d.id)));
      if (!r.has_saved) {
        setDraft(r.extracted);
        setDirty(true);
      }
    },
  });
  const save = useMutation({
    mutationFn: () => api.put<{ profile: Profile; rescored: number }>("/api/profile", draft),
    onSuccess: () => {
      setDirty(false);
      qc.invalidateQueries({ queryKey: ["profile"] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
  });

  const applySelected = () => {
    if (!draft || !extract) return;
    let p = draft;
    for (const d of extract.diff) if (selected.has(d.id)) p = applyDiff(p, d);
    update(p);
    setExtract({ ...extract, diff: extract.diff.filter((d) => !selected.has(d.id)) });
    setSelected(new Set());
  };

  if (state.isLoading) return <Spinner />;
  const s = state.data;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Meu perfil</h1>
        <p className="text-sm text-slate-500">
          Envie os dois currículos, extraia o perfil, revise e salve. A nota usa <b>sempre</b> o perfil salvo abaixo, nunca a extração bruta.
        </p>
      </div>
      <ErrorBox error={state.error} />

      <div className="grid gap-4 md:grid-cols-2">
        <ResumeCard lang="pt" info={s?.resumes.pt ?? null} />
        <ResumeCard lang="en" info={s?.resumes.en ?? null} />
      </div>

      <Card
        title="Extração pelo LLM"
        actions={
          <Button variant="primary" loading={ext.isPending} disabled={!s?.resumes.pt && !s?.resumes.en} onClick={() => ext.mutate()}>
            Extrair perfil dos currículos
          </Button>
        }
      >
        <ErrorBox error={ext.error} />
        {!extract && !ext.isPending && (
          <p className="text-sm text-slate-500">
            {s?.last_extraction_at ? `Última extração: ${fmtDate(s.last_extraction_at, true)}. ` : ""}
            O LLM lê os dois currículos e propõe um perfil. Nada é salvo sem você confirmar.
          </p>
        )}
        {extract && (
          <div className="space-y-4">
            {extract.divergences.length > 0 && (
              <div>
                <h3 className="mb-1 text-sm font-semibold text-amber-700 dark:text-amber-300">Divergências entre os currículos — decida e ajuste no editor</h3>
                <table className="w-full text-sm">
                  <thead className="text-left text-xs text-slate-500">
                    <tr>
                      <th className="py-1">O quê</th>
                      <th>Português</th>
                      <th>Inglês</th>
                    </tr>
                  </thead>
                  <tbody>
                    {extract.divergences.map((d, i) => (
                      <tr key={i} className="border-t border-slate-100 dark:border-slate-800">
                        <td className="py-1 pr-2 font-medium">{d.field}</td>
                        <td className="pr-2">{d.pt_value}</td>
                        <td>{d.en_value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {extract.divergences.length === 0 && <Notice tone="ok">Nenhuma divergência entre os currículos.</Notice>}
            {extract.has_saved && (
              <div>
                <h3 className="mb-1 text-sm font-semibold">Mudanças em relação ao perfil salvo</h3>
                {extract.diff.length === 0 ? (
                  <p className="text-sm text-slate-500">Nenhuma mudança pendente.</p>
                ) : (
                  <>
                    <p className="mb-2 text-xs text-slate-500">Marque o que quer levar para o editor. Suas correções anteriores só mudam se você marcar.</p>
                    <ul className="space-y-1">
                      {extract.diff.map((d) => (
                        <li key={d.id}>
                          <label className="flex items-start gap-2 text-sm">
                            <input
                              type="checkbox"
                              className="mt-1"
                              checked={selected.has(d.id)}
                              onChange={(e) => {
                                const n = new Set(selected);
                                if (e.target.checked) n.add(d.id);
                                else n.delete(d.id);
                                setSelected(n);
                              }}
                            />
                            <span>
                              {d.label}
                              {d.kind === "campo" && (
                                <span className="text-slate-500">
                                  : {String(d.saved ?? "—")} → <b>{String(d.new)}</b>
                                </span>
                              )}
                            </span>
                          </label>
                        </li>
                      ))}
                    </ul>
                    <Button className="mt-2" disabled={selected.size === 0} onClick={applySelected}>
                      Aplicar {selected.size} selecionada(s) ao editor
                    </Button>
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </Card>

      <Card
        title={`Perfil ${s?.profile ? "salvo" : "(ainda não salvo)"}${dirty ? " — alterações não salvas" : ""}`}
        actions={
          <Button variant="primary" loading={save.isPending} disabled={!draft || !dirty} onClick={() => save.mutate()}>
            Salvar perfil
          </Button>
        }
      >
        <ErrorBox error={save.error} />
        {save.isSuccess && !dirty && <Notice tone="ok">Perfil salvo. {save.data.rescored} vaga(s) recalculada(s) sem chamar o LLM.</Notice>}
        {!draft ? (
          <div className="flex items-center gap-3 text-sm text-slate-500">
            Nenhum perfil ainda. Extraia dos currículos ou
            <Button onClick={() => update(structuredClone(EMPTY_PROFILE))}>começar do zero</Button>
          </div>
        ) : (
          <div className="mt-2 space-y-5">
            <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-6">
              <div className="md:col-span-1 xl:col-span-2">
                <Label>Cargo atual</Label>
                <Input value={draft.current_title ?? ""} onChange={(e) => update({ ...draft, current_title: e.target.value })} />
              </div>
              <div>
                <Label>Senioridade</Label>
                <Select value={draft.seniority} onChange={(e) => update({ ...draft, seniority: e.target.value as Seniority })}>
                  {SENIORITIES.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>Anos de experiência</Label>
                <Input type="number" min={0} step={0.5} value={draft.years_experience} onChange={(e) => update({ ...draft, years_experience: Number(e.target.value) })} />
              </div>
              <div>
                <Label>Nível de inglês</Label>
                <Select value={draft.english_level} onChange={(e) => update({ ...draft, english_level: e.target.value as LangLevel })}>
                  {LANG_LEVELS.map((x) => (
                    <option key={x} value={x}>
                      {LANG_LEVEL_LABEL[x]}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>Localização</Label>
                <Input value={draft.location ?? ""} onChange={(e) => update({ ...draft, location: e.target.value })} />
              </div>
            </div>

            <div>
              <h3 className="mb-2 text-sm font-semibold">
                Competências ({draft.skills.length}) <span className="font-normal text-slate-500">— produção = 1,0 · projeto = 0,6 · estudado = 0,2</span>
              </h3>
              <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {draft.skills.map((sk, i) => (
                  <div key={i} className="flex items-center gap-1 rounded-md border border-slate-200 py-0.5 pl-2 pr-1 dark:border-slate-700">
                    <input
                      className="min-w-0 flex-1 bg-transparent text-sm outline-none"
                      value={sk.name}
                      onChange={(e) => update({ ...draft, skills: draft.skills.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)) })}
                    />
                    <select
                      value={sk.level}
                      onChange={(e) => update({ ...draft, skills: draft.skills.map((x, j) => (j === i ? { ...x, level: e.target.value as SkillLevel } : x)) })}
                      className={cx(
                        "rounded px-1 py-0.5 text-xs outline-none",
                        sk.level === "producao" ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200" : sk.level === "projeto" ? "bg-sky-100 text-sky-800 dark:bg-sky-900/50 dark:text-sky-200" : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
                      )}
                    >
                      {LEVELS.map((l) => (
                        <option key={l.v} value={l.v} className="bg-white text-slate-900 dark:bg-slate-900 dark:text-slate-100">
                          {l.label}
                        </option>
                      ))}
                    </select>
                    <button className="px-1 text-slate-400 hover:text-rose-600" title="Remover" onClick={() => update({ ...draft, skills: draft.skills.filter((_, j) => j !== i) })}>
                      ×
                    </button>
                  </div>
                ))}
              </div>
              <form
                className="mt-2 flex max-w-md gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!newSkill.name.trim()) return;
                  update({ ...draft, skills: [...draft.skills, { name: newSkill.name.trim(), level: newSkill.level }] });
                  setNewSkill({ ...newSkill, name: "" });
                }}
              >
                <Input placeholder="Nova competência" value={newSkill.name} onChange={(e) => setNewSkill({ ...newSkill, name: e.target.value })} />
                <Select className="w-32" value={newSkill.level} onChange={(e) => setNewSkill({ ...newSkill, level: e.target.value as SkillLevel })}>
                  {LEVELS.map((l) => (
                    <option key={l.v} value={l.v}>
                      {l.label}
                    </option>
                  ))}
                </Select>
                <Button type="submit">Adicionar</Button>
              </form>
            </div>

            <div>
              <h3 className="mb-2 text-sm font-semibold">Domínios de negócio</h3>
              <div className="flex flex-wrap gap-1.5">
                {draft.business_domains.map((d, i) => (
                  <span key={i} className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-sm dark:bg-slate-800">
                    {d}
                    <button className="text-slate-400 hover:text-rose-600" onClick={() => update({ ...draft, business_domains: draft.business_domains.filter((_, j) => j !== i) })}>
                      ×
                    </button>
                  </span>
                ))}
              </div>
              <form
                className="mt-2 flex max-w-sm gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!newDomain.trim()) return;
                  update({ ...draft, business_domains: [...draft.business_domains, newDomain.trim()] });
                  setNewDomain("");
                }}
              >
                <Input placeholder="Ex.: finance, retail, SaaS" value={newDomain} onChange={(e) => setNewDomain(e.target.value)} />
                <Button type="submit">Adicionar</Button>
              </form>
            </div>

            <div>
              <h3 className="mb-2 text-sm font-semibold">Idiomas</h3>
              <div className="space-y-1.5">
                {draft.languages.map((l, i) => (
                  <div key={i} className="flex max-w-md gap-2">
                    <Input value={l.language} onChange={(e) => update({ ...draft, languages: draft.languages.map((x, j) => (j === i ? { ...x, language: e.target.value } : x)) })} />
                    <Select value={l.level} onChange={(e) => update({ ...draft, languages: draft.languages.map((x, j) => (j === i ? { ...x, level: e.target.value as LangLevel } : x)) })}>
                      {LANG_LEVELS.map((x) => (
                        <option key={x} value={x}>
                          {LANG_LEVEL_LABEL[x]}
                        </option>
                      ))}
                    </Select>
                    <Button variant="ghost" onClick={() => update({ ...draft, languages: draft.languages.filter((_, j) => j !== i) })}>
                      ×
                    </Button>
                  </div>
                ))}
                <Button variant="ghost" onClick={() => update({ ...draft, languages: [...draft.languages, { language: "", level: "intermediario" }] })}>
                  + idioma
                </Button>
              </div>
              <p className="mt-1 text-xs text-slate-500">Para o inglês, o campo "Nível de inglês" acima é o que conta na nota.</p>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, fmtDate } from "../api/client";
import type { BoardTest, Company } from "../api/types";
import { Badge, Button, Card, Empty, ErrorBox, Input, Label, Notice, Select, Spinner } from "../components/ui";

type Form = { id?: number; name: string; platform: Company["platform"]; slug: string; notes: string; active: boolean };
const EMPTY: Form = { name: "", platform: "greenhouse", slug: "", notes: "", active: true };

export function CompaniesPage() {
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["companies"], queryFn: () => api.get<Company[]>("/api/companies") });
  const [form, setForm] = useState<Form | null>(null);
  const [url, setUrl] = useState("");
  const [test, setTest] = useState<BoardTest | null>(null);
  const invalidate = () => qc.invalidateQueries({ queryKey: ["companies"] });

  const parse = useMutation({
    mutationFn: () => api.post<{ platform: Company["platform"]; slug: string }>("/api/companies/parse-url", { url }),
    onSuccess: (r) => {
      setForm((f) => ({ ...(f ?? EMPTY), platform: r.platform, slug: r.slug, name: f?.name || r.slug.charAt(0).toUpperCase() + r.slug.slice(1) }));
      setTest(null);
    },
  });
  const runTest = useMutation({
    mutationFn: () => api.post<BoardTest>("/api/companies/test", { platform: form!.platform, slug: form!.slug }),
    onSuccess: setTest,
  });
  const save = useMutation({
    mutationFn: () => {
      const body = { name: form!.name, platform: form!.platform, slug: form!.slug, notes: form!.notes, active: form!.active };
      return form!.id ? api.put<Company>(`/api/companies/${form!.id}`, body) : api.post<Company>("/api/companies", body);
    },
    onSuccess: () => {
      setForm(null);
      setTest(null);
      setUrl("");
      invalidate();
    },
  });
  const toggle = useMutation({
    mutationFn: (c: Company) => api.put(`/api/companies/${c.id}`, { ...c, active: !c.active }),
    onSuccess: invalidate,
  });
  const retest = useMutation({ mutationFn: (id: number) => api.post(`/api/companies/${id}/retest`), onSuccess: invalidate });
  const del = useMutation({ mutationFn: (id: number) => api.del(`/api/companies/${id}`), onSuccess: invalidate });

  const testedOk = test?.ok && form;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Empresas</h1>
          <p className="text-sm text-slate-500">Quadros de vagas no Greenhouse, Lever ou Ashby, coletados junto com as fontes gerais.</p>
        </div>
        {!form && (
          <Button variant="primary" onClick={() => { setForm(EMPTY); setTest(null); }}>
            + Nova empresa
          </Button>
        )}
      </div>

      {form && (
        <Card title={form.id ? "Editar empresa" : "Nova empresa"}>
          <div className="mb-4 rounded-md bg-slate-50 p-3 dark:bg-slate-800/50">
            <Label hint="— eu descubro a plataforma e o identificador">Atalho: cole a URL da página de vagas</Label>
            <div className="flex gap-2">
              <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://boards.greenhouse.io/empresa  ·  https://jobs.lever.co/empresa  ·  https://jobs.ashbyhq.com/empresa" />
              <Button loading={parse.isPending} disabled={!url.trim()} onClick={() => parse.mutate()}>
                Extrair
              </Button>
            </div>
            <div className="mt-2">
              <ErrorBox error={parse.error} />
            </div>
          </div>
          <div className="grid gap-3 md:grid-cols-4">
            <div>
              <Label>Nome</Label>
              <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </div>
            <div>
              <Label>Plataforma</Label>
              <Select value={form.platform} onChange={(e) => { setForm({ ...form, platform: e.target.value as Form["platform"] }); setTest(null); }}>
                <option value="greenhouse">Greenhouse</option>
                <option value="lever">Lever</option>
                <option value="ashby">Ashby</option>
              </Select>
            </div>
            <div>
              <Label hint="(board token / slug)">Identificador</Label>
              <Input value={form.slug} onChange={(e) => { setForm({ ...form, slug: e.target.value }); setTest(null); }} />
            </div>
            <div className="flex items-end">
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} /> Ativa na coleta
              </label>
            </div>
            <div className="md:col-span-4">
              <Label>Observação</Label>
              <Input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            </div>
          </div>
          <div className="mt-3 space-y-2">
            {test && (
              test.ok ? (
                <Notice tone="ok">
                  Identificador funciona: <b>{test.count} vaga(s)</b> encontradas{test.sample.length > 0 && <> — ex.: {test.sample.slice(0, 3).join(" · ")}</>}
                </Notice>
              ) : (
                <Notice tone="warn">Não funcionou: {test.error}</Notice>
              )
            )}
            <ErrorBox error={runTest.error || save.error} />
          </div>
          <div className="mt-3 flex gap-2">
            <Button loading={runTest.isPending} disabled={!form.slug.trim()} onClick={() => runTest.mutate()}>
              1. Testar identificador
            </Button>
            <Button variant="primary" loading={save.isPending} disabled={!testedOk || !form.name.trim()} onClick={() => save.mutate()} title={!testedOk ? "Teste o identificador antes" : ""}>
              2. Confirmar e salvar
            </Button>
            <Button variant="ghost" onClick={() => { setForm(null); setTest(null); }}>
              Cancelar
            </Button>
          </div>
        </Card>
      )}

      <Card>
        {list.isLoading && <Spinner />}
        <ErrorBox error={list.error || toggle.error || del.error || retest.error} />
        {list.data?.length === 0 && <Empty>Nenhuma empresa cadastrada.</Empty>}
        {list.data && list.data.length > 0 && (
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="py-2">Empresa</th>
                <th>Plataforma</th>
                <th>Identificador</th>
                <th>Último teste</th>
                <th>Situação</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {list.data.map((c) => (
                <tr key={c.id} className="border-t border-slate-100 dark:border-slate-800">
                  <td className="py-2">
                    <div className="font-medium">{c.name}</div>
                    {c.notes && <div className="text-xs text-slate-500">{c.notes}</div>}
                  </td>
                  <td>{c.platform}</td>
                  <td className="font-mono text-xs">{c.slug}</td>
                  <td className="text-xs">
                    {c.last_test_error ? <span className="text-rose-600">{c.last_test_error}</span> : c.last_test_count !== null ? `${c.last_test_count} vagas` : "—"}
                    <div className="text-slate-400">{fmtDate(c.last_test_at, true)}</div>
                  </td>
                  <td>
                    <button onClick={() => toggle.mutate(c)} title="Ativar/desativar">
                      <Badge className={c.active ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200" : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"}>
                        {c.active ? "Ativa" : "Inativa"}
                      </Badge>
                    </button>
                  </td>
                  <td className="space-x-1 text-right">
                    <Button variant="ghost" onClick={() => retest.mutate(c.id)}>
                      Testar
                    </Button>
                    <Button variant="ghost" onClick={() => { setForm({ id: c.id, name: c.name, platform: c.platform, slug: c.slug, notes: c.notes, active: c.active }); setTest({ ok: true, count: c.last_test_count ?? 0, sample: [], error: null }); window.scrollTo(0, 0); }}>
                      Editar
                    </Button>
                    <Button variant="ghost" onClick={() => confirm(`Excluir ${c.name}? As vagas já coletadas continuam no painel.`) && del.mutate(c.id)}>
                      Excluir
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

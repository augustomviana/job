import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { JobDetail } from "../api/types";
import { Button, Card, ErrorBox, Input, Label, Textarea } from "../components/ui";
import { JobResult } from "./JobDetailPage";

export function ManualPage() {
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const m = useMutation({
    mutationFn: () => api.post<JobDetail>("/api/jobs/manual", { text, url, title, company }),
    onSuccess: (d) => {
      qc.setQueryData(["job", d.id], d);
      qc.invalidateQueries({ queryKey: ["jobs"] });
      qc.invalidateQueries({ queryKey: ["facets"] });
    },
  });
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Entrada manual</h1>
        <p className="text-sm text-slate-500">
          Cole o texto completo de uma vaga (ex.: do LinkedIn) e a URL. A avaliação sai na hora e a vaga entra no painel.
        </p>
      </div>
      <Card>
        <div className="grid gap-3 md:grid-cols-3">
          <div>
            <Label>URL da vaga</Label>
            <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.linkedin.com/jobs/view/…" />
          </div>
          <div>
            <Label hint="(opcional; o LLM extrai)">Título</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <Label hint="(opcional)">Empresa</Label>
            <Input value={company} onChange={(e) => setCompany(e.target.value)} />
          </div>
        </div>
        <div className="mt-3">
          <Label>Texto da vaga</Label>
          <Textarea rows={14} value={text} onChange={(e) => setText(e.target.value)} className="font-sans" placeholder="Cole aqui a descrição completa, incluindo requisitos e local." />
        </div>
        <div className="mt-3 flex items-center gap-3">
          <Button variant="primary" loading={m.isPending} disabled={text.trim().length < 50} onClick={() => m.mutate()}>
            Avaliar
          </Button>
          {m.data && (
            <Button
              variant="ghost"
              onClick={() => {
                setText("");
                setUrl("");
                setTitle("");
                setCompany("");
                m.reset();
              }}
            >
              Nova vaga
            </Button>
          )}
          <span className="text-xs text-slate-500">{text.length} caracteres</span>
        </div>
        <div className="mt-3">
          <ErrorBox error={m.error} />
        </div>
      </Card>
      {m.data && <JobResult job={m.data} />}
    </div>
  );
}

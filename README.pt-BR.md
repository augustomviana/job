# job-matcher

[English](README.md)

Busca vagas remotas em fontes legais, elimina as que você não pode aceitar e dá a cada vaga restante uma
**nota de aderência (0–100)** ao seu perfil, com as lacunas explicadas.

> A nota mede aderência ao perfil. **Não é probabilidade de contratação.** A calibração em probabilidade
> (fase 2) só passa a existir depois de 40 candidaturas com resultado conhecido.

## O problema

Candidatar-se a vagas remotas consome tempo com três tarefas repetitivas: procurar em várias fontes, descobrir só depois de ler a vaga que ela
exige cidadania, residência ou presença física em outro país, e decidir sem critério objetivo quais valem a candidatura. O job-matcher reúne
as vagas, elimina as inelegíveis mostrando o trecho que justificou, e ordena o resto por uma nota explicável.

## Arquitetura

```mermaid
flowchart LR
    S["Fontes: Remotive, Remote OK, Himalayas, Greenhouse, Lever, Ashby, colagem manual"] --> K["Filtro por palavra-chave no título"]
    K --> R{"Regras de elegibilidade (regex)"}
    R -- "inelegível" --> X["Descartada, sem gastar tokens"]
    R -- "ok ou verificar" --> L["LLM extrai JSON validado"]
    L --> C["Segunda checagem de elegibilidade"]
    C --> N["Nota calculada em código"]
    P["Perfil salvo"] --> N
    N --> T["Tabela ordenada, detalhe e status"]
```

## Decisões técnicas

- **O LLM nunca dá nota.** Ele só extrai campos estruturados da vaga; a nota é calculada em código com pesos configuráveis. Mudar perfil, peso ou
  sinônimo recalcula tudo na hora, sem nenhuma chamada ao LLM.
- **Regras antes do modelo.** O filtro de título e as regras de elegibilidade por regex rodam primeiro, e a vaga eliminada ali não gasta tokens.
- **O LLM só elimina com evidência literal.** Na segunda checagem, uma vaga só é descartada se o trecho citado pelo modelo existir literalmente no texto
  e falar de autorização, cidadania ou visto. O trecho aparece no detalhe da vaga.
- **Dois níveis de elegibilidade** (`INELEGIVEL` e `VERIFICAR`), para não descartar vaga remota que talvez contrate contractor no Brasil.
- **JSON validado, com uma nova tentativa.** Resposta inválida duas vezes vira `ERRO_EXTRACAO`, com botão para tentar de novo.
- **Só fontes legais.** Nada de raspar LinkedIn, Indeed ou Glassdoor; essas vagas entram por colagem manual.
- **Nota não é probabilidade.** A calibração em probabilidade fica para a fase 2, com dados reais de candidaturas.

## Stack

Python 3.12 + FastAPI + SQLite, React + TypeScript + Tailwind + TanStack Query, Gemini (modelo configurável).

## Status

Ferramenta pessoal, **em uso**, fase 1 implementada. A fase 2 depende de dados. O repositório não tem testes automatizados.

## Como funciona

1. **Coleta**: Remotive, Remote OK, Himalayas e os quadros de vagas das empresas que você cadastrar
   (Greenhouse, Lever, Ashby). Tudo por API pública, sem raspar LinkedIn, Indeed ou Glassdoor. Vagas do
   LinkedIn entram por colagem manual.
2. **Filtro por palavra-chave** no título, antes de qualquer chamada ao LLM.
3. **Elegibilidade**, em dois níveis:
   - `INELEGIVEL`: **frase explícita** de cidadania, residência ou autorização de trabalho em outro país,
     clearance de governo ou "no visa sponsorship"; ou trabalho **presencial/híbrido** fora do Brasil.
   - `VERIFICAR`: vaga **remota** em que só o local aponta para outro país (ex.: "Remote - US"), sem frase
     explícita. Ela recebe nota normalmente, com o aviso para confirmar se a empresa contrata no Brasil
     (ex.: como contractor). Vaga que não declara local também fica `VERIFICAR`.

   As regras em código (regex) rodam primeiro, e vaga eliminada nelas não gasta tokens. Depois, os campos
   extraídos pelo LLM fazem a segunda checagem; o LLM só elimina se o trecho citado existir literalmente no
   texto e falar de autorização, cidadania ou visto. O trecho literal que justificou a decisão aparece no
   detalhe da vaga.
4. **Extração**: o Gemini lê a vaga e devolve JSON validado (competências, nível, idioma, domínio, restrições…).
   Se o JSON vier inválido duas vezes, a vaga fica `ERRO_EXTRACAO`, com o botão "Tentar de novo".
5. **Nota**: calculada **em código**, com os pesos da tela de configurações. O LLM nunca dá nota. Mudou o
   perfil, um peso ou um sinônimo? As notas são recalculadas na hora, sem chamar o LLM.

## Instalação (Windows)

Na pasta do projeto, em um PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

O script instala Python 3.12 e Node LTS pelo winget se faltarem, cria o ambiente virtual do backend, roda
`npm install` no frontend e cria o arquivo `.env`.

## Chave do Gemini

1. Gere uma chave em <https://aistudio.google.com/apikey>.
2. Abra o arquivo **`.env`** na raiz do projeto (o `setup.ps1` cria a partir do `.env.example`) e preencha:
   ```
   GEMINI_API_KEY=sua-chave-aqui
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. Não precisa reiniciar: o backend relê o `.env` a cada chamada.

O `.env` está no `.gitignore` e nunca vai para o frontend. No plano gratuito do Gemini, use
`LLM_CONCURRENCY=1` ou `2` para não estourar o limite de requisições por minuto.

## Uso

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Abre duas janelas (backend na porta 8000, frontend na 5173) e o navegador em <http://127.0.0.1:5173>.
Para parar, feche as duas janelas. A coleta agendada só roda com o backend aberto.

### Telas

- **Vagas**: tabela ordenada pela nota, com busca e filtros por faixa (FORTE ≥ 75, MÉDIA 55–74,
  FRACA < 55), status, fonte, empresa e data. O status muda com um clique na própria linha, e a data de cada
  mudança fica registrada. "Exportar CSV" baixa o que está filtrado (separador `;`, abre direto no Excel).
- **Detalhe da vaga**: descrição, link original, elegibilidade com o trecho literal, barras por componente,
  penalidades fortes, as 3 maiores lacunas, as competências que batem e o que o LLM extraiu.
- **Entrada manual**: cole o texto de uma vaga (ex.: do LinkedIn) e a URL. A avaliação sai na hora.
- **Coleta**: "Coletar agora", a última execução, quantas vagas novas vieram, quantas foram avaliadas e o
  erro de cada fonte, se houver. "Avaliar pendentes" processa vagas que ficaram sem avaliação (ex.: antes de
  existir a chave).
- **Empresas**: cadastre pelo nome + plataforma + identificador, ou cole a URL da página de vagas
  (`boards.greenhouse.io/empresa`, `jobs.lever.co/empresa`, `jobs.ashbyhq.com/empresa`) e clique em "Extrair".
  Antes de salvar, o sistema testa o identificador e mostra quantas vagas encontrou.
- **Meu perfil**: envie o currículo em português e o em inglês (PDF, DOCX, MD ou TXT). "Extrair perfil" mostra
  as divergências entre os dois e, se já houver perfil salvo, a lista do que mudou. Você marca o que aceitar.
  Edite competências (nível produção = 1,0, projeto = 0,6, estudado = 0,2), domínios e idiomas, e salve.
  A nota usa sempre o perfil salvo.
- **Configurações**: pesos, valor de cada nível, faixas, penalidades fortes, palavras-chave dos cargos,
  sinônimos (`postgresql = postgres, psql`), horários da coleta e limite de vagas por coleta.

## Fase 2: calibração

A tela mostra quantas candidaturas com resultado conhecido faltam para chegar a 40.

- **Recebeu resposta**: a vaga chegou a `ENTREVISTA` ou `OFERTA`.
- **Não recebeu**: a vaga está em `RECUSADO`, ou ficou em `CANDIDATEI` por mais de 30 dias sem mudança.

Com 40 ou mais, rode:

```powershell
backend\.venv\Scripts\python -m app.calibration.train_calibration
```

O script salva os coeficientes da regressão logística em `data/calibration.json`. Por enquanto a tela
ainda não usa esses coeficientes.

## Estrutura

```
backend/app/
  llm/          interface com o Gemini (extract_requirements, extract_profile)
  eligibility/  regras de elegibilidade (regex) + checagem do campo extraído
  scoring/      cálculo determinístico da nota e sinônimos
  collectors/   Remotive, Remote OK, Himalayas, Greenhouse, Lever, Ashby e o executor da coleta
  jobs/         vagas, pipeline de avaliação, status, CSV
  profile/      currículos, extração do perfil, divergências
  companies/    cadastro de empresas
  settings/     configurações editáveis
  calibration/  fase 2
frontend/src/   React + TypeScript + Tailwind + TanStack Query
data/           banco SQLite e currículos enviados (fora do git)
```

## Atribuição das fontes

As vagas da Remotive e da Remote OK aparecem com "via Remotive" / "via Remote OK" e o link para a vaga
original, como os termos dessas APIs pedem.

# PRD: job-matcher

| Campo | Valor |
|---|---|
| Produto | job-matcher |
| Versão do documento | 1.0 |
| Status | Em uso (fase 1 implementada; fase 2 pendente de dados) |
| Plataforma | Aplicação local (Windows): backend FastAPI + frontend React |
| Última atualização | 2026-12-17 |

---

## 1. Resumo

O job-matcher busca vagas remotas em fontes legais, descarta as que o usuário não pode aceitar por questões de elegibilidade e atribui a cada vaga restante uma **nota de aderência de 0 a 100** em relação ao perfil profissional do usuário, com as lacunas explicadas.

A nota mede aderência ao perfil. **Ela não é uma probabilidade de contratação.** A calibração para probabilidade só será possível após 40 candidaturas com resultado conhecido (fase 2).

## 2. Problema

Candidatar-se a vagas remotas consome tempo com três tarefas repetitivas:

1. Procurar vagas em várias fontes, sem um lugar único.
2. Descobrir só depois de ler a vaga que ela exige cidadania, residência, visto ou presença física em outro país.
3. Decidir, de forma pouco objetiva, quais vagas valem a candidatura e onde estão as lacunas de competência.

## 3. Objetivos

- **O1.** Reunir vagas remotas de fontes legais em um único lugar, com atualização periódica.
- **O2.** Eliminar automaticamente vagas inelegíveis, com o trecho do texto que justificou a decisão.
- **O3.** Ordenar as vagas elegíveis por aderência ao perfil, com nota explicável por componente.
- **O4.** Registrar o andamento de cada candidatura (status e datas de mudança).
- **O5.** Manter dados de candidaturas suficientes para, no futuro, calibrar a nota em probabilidade.

## 4. Não objetivos

- Não raspar LinkedIn, Indeed ou Glassdoor. Vagas desses sites entram por colagem manual.
- Não enviar candidaturas automaticamente.
- Não ser um serviço multiusuário nem hospedado. A versão atual roda na máquina do usuário.
- Não usar o LLM para atribuir nota. A nota é calculada em código.
- Não oferecer probabilidade de contratação antes da fase 2.

## 5. Usuário

**Usuário único: o próprio candidato.** Profissional brasileiro que busca vagas remotas, inclusive em empresas de outros países, e precisa de uma triagem objetiva e rastreável.

Necessidades principais:
- Saber rapidamente quais vagas valem o tempo de candidatura.
- Confiar nas exclusões, com a justificativa literal à vista.
- Entender por que uma vaga tem determinada nota e o que falta para melhorá-la.
- Controlar o pipeline de candidaturas sem planilha paralela.

## 6. Escopo funcional

### 6.1 Coleta de vagas

| ID | Requisito | Prioridade |
|---|---|---|
| RF-01 | Coletar vagas de Remotive, Remote OK e Himalayas por API pública. | Must |
| RF-02 | Coletar vagas de empresas cadastradas nas plataformas Greenhouse, Lever e Ashby por API pública. | Must |
| RF-03 | Permitir colagem manual de texto e URL de uma vaga (ex.: LinkedIn). | Must |
| RF-04 | Executar coleta agendada e sob demanda ("Coletar agora"). | Must |
| RF-05 | Mostrar, por execução, a última coleta, o número de vagas novas, o número avaliado e o erro de cada fonte. | Must |
| RF-06 | Filtrar por palavra-chave no título antes de qualquer chamada ao LLM. | Must |
| RF-07 | Limitar o número de vagas por coleta, em valor configurável. | Must |

### 6.2 Elegibilidade

Duas categorias:

- **INELEGIVEL**: frase explícita sobre cidadania, residência ou autorização de trabalho em outro país, clearance de governo ou "no visa sponsorship"; **ou** trabalho presencial/híbrido fora do Brasil.
- **VERIFICAR**: vaga remota em que só o local aponta para outro país (ex.: "Remote - US"), sem frase explícita. Recebe nota normalmente, com aviso para confirmar se a empresa contrata no Brasil. Vaga sem local declarado também fica VERIFICAR.

| ID | Requisito | Prioridade |
|---|---|---|
| RF-08 | Aplicar regras de regex antes de qualquer chamada ao LLM. Vaga eliminada aqui não consome tokens. | Must |
| RF-09 | Em uma segunda checagem, o LLM só elimina uma vaga se o trecho citado existir literalmente no texto e tratar de autorização, cidadania ou visto. | Must |
| RF-10 | Exibir o trecho literal que justificou a decisão no detalhe da vaga. | Must |

### 6.3 Extração e avaliação

| ID | Requisito | Prioridade |
|---|---|---|
| RF-11 | Extrair da vaga, via Gemini, um JSON com competências, nível, idioma, domínio e restrições. | Must |
| RF-12 | Validar o JSON. Se for inválido duas vezes, marcar a vaga como `ERRO_EXTRACAO` e oferecer "Tentar de novo". | Must |
| RF-13 | Calcular a nota de 0 a 100 em código, com pesos configuráveis. | Must |
| RF-14 | Ao mudar perfil, pesos ou sinônimos, recalcular as notas sem chamar o LLM. | Must |
| RF-15 | Mostrar nota por componente, penalidades fortes, as 3 maiores lacunas e as competências que batem. | Must |
| RF-16 | "Avaliar pendentes" processa vagas que ficaram sem avaliação. | Should |

Faixas de nota: **FORTE** ≥ 75, **MÉDIA** 55 a 74, **FRACA** < 55.

### 6.4 Perfil profissional

| ID | Requisito | Prioridade |
|---|---|---|
| RF-17 | Receber currículo em português e em inglês (PDF, DOCX, MD ou TXT). | Must |
| RF-18 | Extrair perfil e mostrar divergências entre os dois currículos. | Must |
| RF-19 | Se já houver perfil salvo, mostrar o que mudou e permitir aceitar as mudanças item a item. | Should |
| RF-20 | Permitir editar competências (níveis: produção = 1,0; projeto = 0,6; estudado = 0,2), domínios e idiomas. | Must |
| RF-21 | A nota sempre usa o perfil salvo, nunca o rascunho. | Must |

### 6.5 Empresas

| ID | Requisito | Prioridade |
|---|---|---|
| RF-22 | Cadastrar empresa por nome, plataforma e identificador. | Must |
| RF-23 | Aceitar URL da página de vagas (`boards.greenhouse.io/`, `jobs.lever.co/`, `jobs.ashbyhq.com/`) e extrair o identificador. | Should |
| RF-24 | Testar o identificador antes de salvar e mostrar quantas vagas foram encontradas. | Must |

### 6.6 Acompanhamento de candidaturas

| ID | Requisito | Prioridade |
|---|---|---|
| RF-25 | Status de cada vaga com troca em um clique na linha da tabela. | Must |
| RF-26 | Registrar a data de cada mudança de status. | Must |
| RF-27 | Estados usados: `CANDIDATEI`, `ENTREVISTA`, `OFERTA`, `RECUSADO` (demais estados a confirmar na implementação). | Must |
| RF-28 | Exportar CSV da lista filtrada, com separador `;` para abrir direto no Excel. | Must |

### 6.7 Tela de vagas

| ID | Requisito | Prioridade |
|---|---|---|
| RF-29 | Tabela ordenada pela nota, com busca e filtros por faixa, status, fonte, empresa e data. | Must |
| RF-30 | Detalhe da vaga com descrição, link original, elegibilidade com trecho literal, barras por componente, penalidades, lacunas, competências que batem e campos extraídos pelo LLM. | Must |
| RF-31 | Atribuição de fonte: vagas Remotive e Remote OK exibem "via Remotive" / "via Remote OK" com link original. | Must |

### 6.8 Configurações

| ID | Requisito | Prioridade |
|---|---|---|
| RF-32 | Editar pesos, valor de cada nível, faixas, penalidades fortes, palavras-chave dos cargos e sinônimos (ex.: `postgresql = postgres, psql`). | Must |
| RF-33 | Editar horários da coleta e limite de vagas por coleta. | Must |

### 6.9 Calibração (fase 2)

| ID | Requisito | Prioridade |
|---|---|---|
| RF-34 | Exibir quantas candidaturas com resultado conhecido faltam para 40. | Must |
| RF-35 | Definir "recebeu resposta" como status `ENTREVISTA` ou `OFERTA`, e "não recebeu" como `RECUSADO` ou `CANDIDATEI` por mais de 30 dias sem mudança. | Must |
| RF-36 | Com 40 ou mais casos, treinar regressão logística (script `train_calibration`) e salvar coeficientes em `data/calibration.json`. | Must |
| RF-37 | Usar os coeficientes na tela para exibir probabilidade. | Won't (nesta versão) |

## 7. Requisitos não funcionais

| ID | Categoria | Requisito |
|---|---|---|
| RNF-01 | Privacidade | Dados do usuário (banco SQLite, currículos enviados) ficam locais e fora do git. |
| RNF-02 | Segredos | A chave do Gemini fica em `.env`, no `.gitignore`, e nunca vai para o frontend. |
| RNF-03 | Custo | Regras determinísticas rodam antes do LLM para reduzir chamadas. |
| RNF-04 | Limites de API | Concorrência de chamadas ao Gemini configurável (`LLM_CONCURRENCY`, recomendado 1 ou 2 no plano gratuito). |
| RNF-05 | Configuração | O backend relê o `.env` a cada chamada, sem reinício. |
| RNF-06 | Explicabilidade | Toda nota e toda exclusão mostram o motivo em código ou em trecho literal. |
| RNF-07 | Instalação | Instalação em Windows com `setup.ps1` (Python 3.11+, Node LTS, venv e npm). |
| RNF-08 | Execução | Um comando (`start.ps1`) sobe backend (porta 8000) e frontend (porta 5173). |
| RNF-09 | Conformidade | Uso apenas de APIs públicas e respeito aos termos de cada fonte, incluindo a atribuição exigida por Remotive e Remote OK. |
| RNF-10 | Disponibilidade | A coleta agendada só roda com o backend aberto. Isso é uma limitação aceita nesta versão. |

## 8. Regras de negócio

1. Nota calculada apenas em código. O LLM não atribui nota.
2. Penalidades fortes reduzem a nota e aparecem no detalhe da vaga.
3. Vaga INELEGIVEL é eliminada da triagem. Confirmar na implementação se ela aparece na lista e com qual marcação.
4. VERIFICAR não exclui. A vaga entra na lista com aviso.
5. Mudança de perfil, peso ou sinônimo recalcula notas sem novo custo de LLM.
6. Perfil em uso é sempre o último salvo e confirmado pelo usuário.

## 9. Fluxos principais

**Fluxo A: coleta e avaliação**
1. Coleta agendada ou manual busca vagas nas fontes.
2. Filtro por palavra-chave no título.
3. Regras de elegibilidade (regex).
4. Se não eliminada, extração pelo Gemini com validação do JSON.
5. Segunda checagem de elegibilidade pelo campo extraído.
6. Cálculo da nota em código.
7. Vaga aparece na tabela, ordenada pela nota.

**Fluxo B: triagem e candidatura**
1. Usuário filtra a tabela por faixa e status.
2. Abre o detalhe, lê a justificativa e as lacunas.
3. Candidata-se fora do sistema.
4. Atualiza o status na linha da tabela. A data fica registrada.

**Fluxo C: atualização do perfil**
1. Envia currículos em PT e EN.
2. Revisa divergências e aceita o que for correto.
3. Edita competências e salva. As notas são recalculadas.

## 10. Métricas de sucesso

| Métrica | Meta | Como medir |
|---|---|---|
| Vagas triadas por semana sem ler a descrição completa | Crescer em relação à linha de base | Percepção do usuário e contagem de vagas com status alterado |
| Falsos negativos em elegibilidade (vaga aceitável marcada como INELEGIVEL) | Zero casos conhecidos | Revisão manual periódica |
| Falsos positivos em elegibilidade (vaga inelegível sem aviso) | Zero casos conhecidos | Revisão manual periódica |
| Taxa de `ERRO_EXTRACAO` | Abaixo de 5% | Contagem no banco |
| Candidaturas com resultado conhecido | 40 para iniciar a calibração | Contagem de status `ENTREVISTA`, `OFERTA`, `RECUSADO` e `CANDIDATEI` antigos |

Metas numéricas marcadas como sugestão. Confirmar com o usuário antes de usá-las como critério de aceite.

## 11. Dependências e integrações

| Item | Uso | Observação |
|---|---|---|
| Gemini (Google AI Studio) | Extração de requisitos e perfil | Chave em `GEMINI_API_KEY`. Modelo padrão `gemini-3.5-flash-lite`. |
| Remotive, Remote OK, Himalayas | Fontes de vagas | APIs públicas. Atribuição obrigatória para Remotive e Remote OK. |
| Greenhouse, Lever, Ashby | Quadros de empresas | APIs públicas, por identificador de empresa. |
| SQLite | Banco local | Em `data/`, fora do git. |
| Winget | Instalação de Python e Node | Usado apenas em `setup.ps1`. |

Stack: backend em Python (FastAPI, uvicorn), frontend em React, TypeScript, Tailwind e TanStack Query.

## 12. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| Mudança de formato ou limite nas APIs de fonte | Coleta falha em uma fonte | Erro exibido por fonte; demais fontes seguem. |
| Limite de requisições do Gemini no plano gratuito | Avaliações atrasam ou falham | `LLM_CONCURRENCY` configurável; "Avaliar pendentes". |
| JSON inválido do LLM | Vaga sem avaliação | Duas tentativas, depois `ERRO_EXTRACAO` com "Tentar de novo". |
| Elegibilidade errada (regex ou LLM) | Vaga boa descartada ou vaga inelegível exibida | Trecho literal visível; regra VERIFICAR para casos ambíguos; revisão manual. |
| Nota interpretada como probabilidade | Decisão mal informada | Aviso explícito na interface e neste documento. |
| Coleta parada com backend fechado | Vagas novas não chegam | Limitação documentada; uso manual de "Coletar agora". |
| Dados pessoais vazarem para o repositório | Exposição de currículo | `data/` e `.env` no `.gitignore`. |

## 13. Questões em aberto

1. Lista completa de estados de candidatura além de `CANDIDATEI`, `ENTREVISTA`, `OFERTA` e `RECUSADO`.
2. Forma de exportar ou importar a base para backup.
3. Se a coleta deve continuar disponível com o backend fechado (ex.: tarefa agendada do Windows).
4. Critério de aceite formal para a fase 2 além do número de 40 casos.
5. Suporte futuro a outras plataformas (macOS, Linux).

## 14. Roadmap

**Fase 1 (atual):** coleta, elegibilidade, extração, nota, perfil, empresas, acompanhamento de candidaturas, CSV e configurações.

**Fase 2:** calibração da nota em probabilidade, após 40 candidaturas com resultado conhecido. Hoje a tela só mostra o progresso. Os coeficientes são gerados, mas ainda não usados.

## 15. Glossário

| Termo | Definição |
|---|---|
| Aderência | Medida de 0 a 100 de quanto a vaga bate com o perfil, calculada em código. |
| Elegibilidade | Avaliação de se o usuário pode legalmente aceitar a vaga. |
| INELEGIVEL | Vaga eliminada por restrição explícita ou por trabalho presencial/híbrido fora do Brasil. |
| VERIFICAR | Vaga remota com local de outro país, sem restrição explícita. Mantida com aviso. |
| Penalidade forte | Desconto na nota por ausência de requisito considerado essencial. |
| Competência com nível | Habilidade do perfil com nível produção (1,0), projeto (0,6) ou estudado (0,2). |
| Calibração | Ajuste da nota para virar probabilidade, a partir de resultados reais. |

# job-matcher

[Português](README.pt-BR.md)

Collects remote job postings from legal sources, discards the ones you cannot accept, and gives each remaining posting a **fit score (0 to 100)**
against your profile, with the gaps explained.

> The score measures fit to the profile. **It is not a probability of being hired.** Calibrating it into a probability (phase 2) only becomes
> possible after 40 applications with a known outcome.

## The problem

Applying to remote jobs eats time with three repetitive tasks: searching many sources, discovering only after reading a posting that it requires
citizenship, residency or an on-site presence in another country, and deciding without an objective criterion which postings are worth applying to.
job-matcher gathers the postings, drops the ineligible ones while showing the passage that justified it, and ranks the rest with an explainable score.

## Architecture

```mermaid
flowchart LR
    S["Sources: Remotive, Remote OK, Himalayas, Greenhouse, Lever, Ashby, manual paste"] --> K["Title keyword filter"]
    K --> R{"Eligibility rules (regex)"}
    R -- "ineligible" --> X["Discarded, no tokens spent"]
    R -- "ok or to verify" --> L["LLM extracts validated JSON"]
    L --> C["Second eligibility check"]
    C --> N["Score computed in code"]
    P["Saved profile"] --> N
    N --> T["Ranked table, detail view and status"]
```

## Technical decisions

- **The LLM never scores.** It only extracts structured fields from the posting; the score is computed in code with configurable weights. Changing the
  profile, a weight or a synonym recomputes everything instantly, with no LLM call.
- **Rules before the model.** The title filter and the regex eligibility rules run first, and a posting rejected there costs no tokens.
- **The LLM can only reject with literal evidence.** In the second check, a posting is discarded only if the passage quoted by the model exists verbatim in
  the text and talks about work authorization, citizenship or visa. The passage is shown in the posting detail.
- **Two eligibility levels** (`INELEGIVEL` and `VERIFICAR`), so a remote posting that may hire contractors in Brazil is flagged instead of dropped.
- **Validated JSON with one retry.** An invalid response twice in a row becomes `ERRO_EXTRACAO`, with a button to retry.
- **Legal sources only.** No scraping of LinkedIn, Indeed or Glassdoor; those postings are pasted manually.
- **A score is not a probability.** Calibration is deferred to phase 2, with real application outcomes.

## Stack

Python 3.12 + FastAPI + SQLite, React + TypeScript + Tailwind + TanStack Query, Gemini (configurable model).

## Run it (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1     # installs Python and Node if missing, creates the venv and .env
# put your key in .env:  GEMINI_API_KEY=...   (https://aistudio.google.com/apikey)
powershell -ExecutionPolicy Bypass -File .\start.ps1     # backend on :8000, frontend on :5173
```

The `.env` file is git-ignored and never reaches the frontend. On the free Gemini plan use `LLM_CONCURRENCY=1` or `2`.
Your resumes and the SQLite database live in `data/`, outside git. The full guide (screens, settings, calibration) is in [README.pt-BR.md](README.pt-BR.md).

## Screenshots

Add to `docs/screenshots/`, with a fictitious profile and postings: ranked jobs table; job detail with the literal eligibility passage and score bars;
manual entry; profile extraction with the differences between two resumes; settings.

## Demo

Video: _link to be added_.

## Status

Personal tool, **in use**, phase 1 implemented. Phase 2 (calibration) depends on data. The repository has no automated tests.

## Source attribution

Postings from Remotive and Remote OK are shown as "via Remotive" / "via Remote OK" with a link to the original posting, as those APIs' terms require.

# Talent Market Scout

A Python LangGraph agent that turns a hiring request into a traceable jobs-market brief. Includes a Streamlit interface, CLI, human clarification, bounded search expansion, deterministic salary statistics and structured JSON/Markdown output.

## Run without keys

Python 3.11+ is recommended. From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Offline demo is enabled by default. Try `Data Analyst, London`, then `Engineer, Texas` to see the clarification pause. Demo postings are generated fixtures, clearly labelled; they are not evidence about the real market. Demo intake is deliberately a small comma-separated parser; live intake uses the LLM.

CLI:

```powershell
python -m scout "Data Analyst, London" --demo --out runs/clear
python -m scout "Engineer, Texas" --demo --out runs/ambiguous
python -m pytest -q
```

## Enable live mode

Copy `.env.example` to `.env`. The default provider is Gemini: fill `GOOGLE_API_KEY`, choose an accessible `GOOGLE_MODEL`, and fill `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`. Google lists free-tier models subject to availability and quotas; Adzuna says its free key requires no payment details. Start without enabling billing. Get a Gemini key at https://aistudio.google.com/apikey and check current allowances at https://ai.google.dev/gemini-api/docs/pricing.

Alternatively set `LLM_PROVIDER=openai`, `OPENAI_API_KEY` and an accessible `OPENAI_MODEL`. Then turn off Offline demo, or omit `--demo` from the CLI. Obtain credentials from your chosen provider's developer account; availability, free allowances and charges depend on that provider. Do not paste keys into GitHub or commit `.env`.

- Jobs API registration: https://developer.adzuna.com/signup
- Jobs search reference: https://developer.adzuna.com/docs/search
- OpenAI developer account: https://platform.openai.com/

An optional `OPENAI_BASE_URL` supports compatible endpoints, but that provider must implement model tool calling and structured output. Gemini was verified live; OpenAI and other endpoints remain untested. Python 3.12 on Windows was tested; `requirements-lock.txt` records exact installed versions. CI uses Python 3.12/Linux and declared dependency ranges.

Live runs make bounded but potentially chargeable LLM calls. To protect small Adzuna quotas, the default permits **one new HTTP request per graph run**, including retries, and **25 requests total tracked locally**. Configure `MAX_ADZUNA_REQUESTS_PER_RUN` and `ADZUNA_REQUEST_LIMIT` in `.env`. Each search uses one page of up to 50 records. A persistent SQLite ledger in `runs/adzuna-usage.sqlite3` counts attempts before sending them, even when requests fail. Successful queries are cached and reused with a snapshot caveat. No automatic quota reset occurs. This ledger cannot see requests made outside this project or before tracking began; do not delete it to reset your quota. The Streamlit sidebar shows local usage. No automatic switch from live data to synthetic data occurs.

## Architecture

```mermaid
flowchart TD
  intake -->|ambiguous| clarify
  intake -->|clear| plan
  clarify -->|still vague, fewer than 3 rounds| clarify
  clarify --> plan
  plan --> fetch
  fetch -->|below target, fewer than 3 fetch rounds| broaden
  broaden --> fetch
  fetch --> analysis
  analysis --> brief
```

`scout/models.py` defines the typed state and Pydantic schemas. `scout/graph.py` contains routing and orchestration; `data.py` owns tool/API access; `analysis.py` computes evidence; `render.py` formats output. `interrupt()` pauses the graph; `Command(resume=...)` resumes using the same `thread_id` and `InMemorySaver`. Checkpoints survive Streamlit reruns in one session, not process restarts. New runs use new thread IDs.

The model chooses search title calls through `bind_tools`; the host constrains country, date window, geography and call count. The model filters relevance and extracts skills in batches of at most 100. Salary arithmetic, deduplication and counts run in Python. The final brief passes through Pydantic structured output; computed fields remain authoritative if the model attempts to alter them. Summaries alone may be rewritten by the model. Tool text is treated as untrusted data.

State fields: `raw` original request; `request` parsed role/location/country/details; `questions` unresolved clarifications; `answers` audit history; `clarification_rounds` loop bound; `plan` titles/location/date/target; `postings` unique evidence; `attempts` fetch-round count; `notes` warnings; `metrics` deterministic aggregates; `brief` validated result.

## Evidence and limitations

- Counts describe sampled ads, never all vacancies or available candidates. Evidence exports include posting IDs, URLs, dates and descriptions. Employer counts and seven-day recency appear in metrics.
- Public source links omit account/credential tracking parameters such as Adzuna's `utm_source` app identifier. Local raw API caches remain private and are excluded from Git and the submission ZIP.
- Deduplication uses ID plus normalized title/employer/location; this can collapse legitimate similar openings.
- Salary is the median and inclusive IQR of advertised range midpoints, not individual wages. Only complete, positive, ordered, non-predicted ranges in one currency qualify. Hourly normalization assumes 2,080 hours/year; monthly assumes 12 months. Adzuna salaries are treated as annual, in the country's currency. No exchange-rate conversion.
- Skill counts are per posting; known spelling variants merge. LLM skills require literal or known-alias evidence. Fallback extraction has a deliberately limited dictionary.
- Confidence uses support counts: High >=50, Medium 15–49, Low <15. Salary coverage below 30% forces Low confidence. These sample-size heuristics do not correct selection bias.
- Hiring outlook is a **provisional demand-side heuristic**. Hard to fill requires >=50 ads, >=10 known employers and >=50% recent ads. Favourable requires >=30 ads, <=3 known employers and <=20% recent ads. Other samples return Competitive with an inconclusive-evidence caveat. These thresholds describe observed demand pressure, not talent supply or measured time-to-hire.
- A search below target broadens only the date window, at most twice. It preserves geography. Vague answers get at most three clarification rounds, then return an empty brief with a limitation note.
- A failed relevance check excludes its batch. A failed skill extractor uses dictionary extraction; a failed final LLM brief uses a validated computed brief. Intake/planning/model tool-call outages surface as run failures; restart after fixing access.
- Countries supported: UK, US, India, Australia, Canada. The UK and US samples verified Gemini and Adzuna with credentials. Other combinations remain unverified.

## Submission status

The `samples/clear` and `samples/ambiguous` directories contain **real-data sample briefs**, each with JSON, Markdown, evidence, run metadata and question/answer history. The clear sample preserves the first verified London run's records and LLM skill evidence, with final statistics recomputed without a new API call. The ambiguous sample captures the live graph's interrupt/resume using a documented scripted answer. The original first-run archive is retained locally outside Git/submission packaging. The sidebar reopens saved briefs without API calls. Offline fixtures are generated separately as `samples/demo-*`.

Both real scenarios together used **two Adzuna HTTP requests**. London has 11 relevant postings/6 usable salary ranges; Austin has 8/4. Confidence is Low on these thin samples. Nineteen automated tests pass without credentials or network, including on GitHub Actions. See `VALIDATION.md` for checks and `SUBMISSION.md` for the remaining recording step. Public repository: https://github.com/Hoax01/talent-market-scout. No paid service was enabled; the confidential assessment PDF is excluded.

See `WRITEUP.md` and `DEMO.md` for the architecture explanation and recording outline.

## Requirement map

| Requirement | Implementation / evidence |
|---|---|
| Typed StateGraph, explicit nodes and routing | `scout/models.py`, `scout/graph.py` |
| Pause, resume, checkpointer | `clarify`, `interrupt`, `Command`, `InMemorySaver`; `samples/ambiguous/interrupt.json` |
| Two bounded routing decisions | Conditional edges after intake/clarification and fetch; tests verify three-round bound |
| Real model-driven jobs tool | `search_jobs` in `scout/data.py`; `bind_tools` and argument validation in graph |
| Real data, deduplication, broadening | Adzuna adapter, `dedupe`, `broaden`; budget may end search sooner |
| Demand, salary and skills | Python metrics and bounded LLM extraction; evidence IDs in every insight |
| More than 200 records | 100-record batches; tests exercise 250 |
| Structured JSON and Markdown | Pydantic `Brief`, `scout/exports.py`, `scout/render.py` |
| Errors and messy data | API/model fallbacks, empty samples, finite salary checks, regression tests |
| UI and deliverables | Included and published on GitHub; personal walkthrough recording remains a handoff step |

Parallel Send analysis, long-term memory, deployment and a second approval pause are optional extras and are not implemented.

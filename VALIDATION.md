# Validation record

Verified locally on 12 December 2026 with Python 3.12 on Windows.

- **Automated tests:** `python -m pytest -q` — 19 passing. No provider credentials or external network requests are required for tests.
- **Real clear request:** London Data Analyst; 11 unique relevant records, 6 usable salary ranges. The final clear brief recomputes deterministic output from the first verified live run's real evidence without another fetch.
- **Real ambiguous request:** `Engineer, Texas` pauses before fetching. A scripted answer selects Software Engineer / Austin, Texas / US. The same checkpointed thread resumes and produces a brief from 8 relevant records, 4 usable salary ranges. Question payload and answers are exported.
- **Quota:** 2 Adzuna requests tracked locally for both live samples combined; only 1 additional request used during final preparation. A per-run limit, conservative persistent cap, caching and failure-attempt accounting are implemented. External account usage is unknown.
- **UI:** Streamlit AppTest opened both saved real briefs, exercised offline clarification/resume, and rendered exports without exceptions. Saved samples incur no provider calls.
- **Evidence:** Tests validate the final sample schemas, record counts, source IDs, per-insight support counts, salary medians and clarification history against exported records.
- **Failure coverage:** simulated 429s, timeouts, malformed jobs payloads, malformed structured LLM output, unknown skill rejection, unsupported numeric summaries, missing/non-finite salary values, empty results and 250-record batching.
- **Packaging:** submission ZIP and staged Git content are scanned against the actual local credential values. `.env`, private API caches/usage ledger, virtual environments, compiled caches and the assessment PDF are excluded.

GitHub Actions passed: https://github.com/Hoax01/talent-market-scout/actions/runs/48866117329. An unauthenticated public clone matched all 37 reviewed files, passed the credential scan and passed all 19 tests. Gemini + Adzuna UK/US were verified live; OpenAI and the other countries have not. Deployment and a personal walkthrough recording have not been created. Thin samples remain Low confidence and the hiring outlook is a disclosed demand-side approximation.

# Submission handoff

**Published repository:** https://github.com/Hoax01/talent-market-scout

**Write-up link:** https://github.com/Hoax01/talent-market-scout/blob/main/WRITEUP.md

The repository is public and GitHub Actions has passed. The remaining step is your personal walkthrough recording. Publishing instructions below are retained for reference; the repository is already published.

## Deliverables

- Public GitHub repository: publish this project folder after reviewing it.
- Write-up: `WRITEUP.md` is the one-page-length Markdown write-up; link to it in the public repository.
- Two real-data sample runs: `samples/clear/` and `samples/ambiguous/`, each with JSON, Markdown, evidence, run metadata and question/answer history.
- Walkthrough: record your own 2–3 minute code/architecture walkthrough using `DEMO.md`, then share an unlisted Loom, YouTube or viewable Drive link.

The clear sample reuses the previously verified London live data, with final statistics and formatting recomputed locally. The ambiguous sample runs the actual live graph through a real interrupt and supplies a documented scripted answer. Neither contains synthetic job records. Offline fixtures can be regenerated separately with `python generate_demo_samples.py`.

## Publish to GitHub

Create an **empty public repository** in your own GitHub account (do not add a README, licence or gitignore on GitHub). The working project folder is prepared as a local Git repository. If you unpacked the ZIP instead, first run `git init -b main` inside its project folder. Set your Git author identity for future commits if needed:

```powershell
git config user.name "Your Name"
git config user.email "Your GitHub commit email"
git add .
git commit -m "Prepare Talent Market Scout assessment submission"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/talent-market-scout.git
git push -u origin main
```

If there is nothing new to commit, continue to the remote/push steps. Check the public repository after pushing and confirm the CI test run passes. Do not upload `.env`, `runs/`, a virtual environment or the assessment PDF. The provided submission ZIP excludes all of these.

## Record without consuming more jobs calls

The app sidebar can reopen either saved real-data brief with **zero API calls**. Use offline demo to demonstrate an interactive pause/resume during rehearsals, clearly identifying the mode. A live run permits only one new Adzuna request by default. The ledger tracks a conservative lifetime total for this project, not the provider's billing-period usage. Do not clear it.

Practise explaining each field in `State`, why interrupts need a checkpointer/thread ID, how the two conditional edges work, where model decisions stop and Python arithmetic starts, and why a thin sample receives Low confidence. Disclose AI coding assistance and make sure you can explain the implementation yourself.

## Message to the assessment team

Hello,

Please find my Talent Market Scout assessment submission below:

- Public repository: https://github.com/Hoax01/talent-market-scout
- One-page write-up: https://github.com/Hoax01/talent-market-scout/blob/main/WRITEUP.md
- 2–3 minute walkthrough: [insert your recording URL]

The repository includes setup instructions, two traceable real-data sample runs, an offline demonstration mode and automated tests. Jobs API requests are bounded and cached to respect the small evaluation quota. The write-up explains the graph, human clarification flow, failure handling and limitations.

Thank you.

## Remaining personal steps

The GitHub repository is published. Your personal walkthrough recording remains to be completed. No submission has been sent and no video link has been invented. Optional deployment, parallel Send analysis and long-term preference memory are intentionally omitted to keep the core understandable and reliable.

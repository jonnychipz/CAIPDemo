---
name: microsoft-iq-account-positioning
description: >
  Microsoft internal: prepares the field to position Microsoft IQ to one account, by name or TPID. Reads its usage
  across services, read only, from the propensity view's internal Power BI models (Copilot seats and Cowork, Power BI,
  Fabric, Databricks, Azure AI Search, Web IQ, Foundry, Copilot Studio, GitHub, SharePoint, open IQ pipeline, MACC),
  applies the positioning framework (archetype, entry IQ, plays, IQ patterns, commercial motions, engagement path) and
  curates use cases from the seller's own Work IQ context, in a Microsoft Confidential account brief. Use when asked
  "help me position Microsoft IQ to Contoso", "prep me for an IQ conversation with Fabrikam" or "where should Contoso
  start with Microsoft IQ?". Do not use to build the demo (use microsoft-iq-field-experience-builder), for ideation
  across departments (use microsoft-iq-use-case-explorer), for emails, posts or news, or for a territory or OU
  propensity page.
---

# Microsoft IQ account positioning (Microsoft internal)

One account, read only: the Microsoft IQ propensity view's sources and rules seen through a single account, plus your own Work IQ
context about it. The result is an internal **account positioning brief** (HTML, Microsoft Confidential) and **account-brief.json**, the
hand-off that lets `microsoft-iq-field-experience-builder` build the experience and a sharper Seller Prep Guide for this account.

## Ground rules

- **Microsoft Confidential, internal only.** The brief, its usage numbers, its archetype, the TPID, MSX data and your Work IQ context
  never go to a customer: not in a demo, an email, a deck or a chat with them. Say so when you hand the brief over.
- **Read only.** Power BI, MSX and Microsoft 365 are only read, as the signed-in person. Nothing is sent, booked, changed or posted.
- **Never guess a number.** A source that cannot be read shows as **not collected**. Never estimate, round up or fill a gap.
- **Keep the run folder private.** It holds live usage and work context. Put it in a private working folder (Copilot app: any folder in
  the person's own workspace, never a folder that is shared, synced to a team or packaged; Cowork: `working/miq-accounts/`).
- **Ask only when it matters.** Ask which account only when several match. Otherwise proceed and state your assumptions.
- **Positioning content rules.** Give a release state per capability, never one for Microsoft IQ as a whole. No IQ is a model. Microsoft
  IQ is not a SKU: never quote a price. Never position against Azure Databricks. Commercial terms are dated: confirm before quoting.
  Never say what access Web IQ has: say only "Check the current access on the Web IQ page before you offer it."

## Files

| File | What it is |
|---|---|
| `scripts/account.py` | Resolve, pull, programs, build, check, report and verify-html. `python scripts/account.py --help` lists them |
| `scripts/miq_lib/`, `scripts/miq_build.py` | The propensity view's pull, data model and rules, copied unchanged |
| `assets/kit.json` | The positioning content: archetypes, IQs, layers, plays, patterns, motions, engagement, discovery, objections, commercials |
| `assets/brief-template.html` | The brief's page (self-contained, light and dark, prints cleanly) |
| `assets/account-brief.schema.json` | The schema of account-brief.json |
| `assets/example-account-brief.json`, `.html` | A **fictional** example (Contoso Health Plans, a health payer, the company of the experience builder's reference demo): shows the brief; never use it as real data |
| `references/data-and-rules.md` | The sources and queries, both runtimes and sign-in, the rules, what one account changes, troubleshooting, provenance |
| `references/workiq-and-brief.md` | The Work IQ reads, their budget and privacy rules, `workiq.json`, `usecases.json` and the brief's fields |

## Workflow

Run from the skill folder (`<skill>` below). Use `python3` where `python` is not on the path.

1. **Resolve the account.** `python "<skill>/scripts/account.py" resolve --run "<run>" --name "<account>"`.
   - `resolved`: go on. When the result carries `others`, it chose the only Strategic or Major account among several that match: before the
     pull, say in one line which account it chose and how many others matched, for example *"Using Contoso Health Plans (TPID 1234567, US
     HLS, Strategic); 3 other accounts also match 'Contoso'."* It never chooses when two or more Strategic or Major accounts match.
   - `choose` (exit 6): show the `candidates` (name, TPID, OU, segment) and ask which one, then
     `resolve --run "<run>" --tpid <tpid>`. `stopped`: tell the person `why`.
   - The brief shows how the account was resolved and how to pick a different one (`--tpid`, in a new run folder).
   - In Cowork, run `account.py` through the script runner (`references/data-and-rules.md`, section 3).
2. **Pull the usage.** `python "<skill>/scripts/account.py" pull --run "<run>"`. Exit 3: run it again. Exit 4: tell the person `why`
   (usually sign-in: see `references/data-and-rules.md`, section 2). Then, in the Copilot app, optionally
   `python "<skill>/scripts/account.py" programs --run "<run>"` for the Microsoft IQ program tags from MSX.
3. **Read your Work IQ context.** Read `references/workiq-and-brief.md` in full, then make the reads in section 3 within the budget in
   section 2, and write `<run>/workiq.json`. Skip sensitive items and count them. If Work IQ is not available, say so and go on.
4. **Curate the use cases.** From the asks, pains, decisions and documents in your work context, write `<run>/usecases.json`: up to five
   use cases, each citing its evidence, with agents (runtime, IQ sources, approval), personas and the lead experience. For a use case
   that draws on Web IQ, add `webIq`: the Web IQ Playground verticals it needs and one public query to try. If the work context holds
   nothing about the account, write no file: the build falls back to the archetype's starters and says so.
5. **Build.** `python "<skill>/scripts/account.py" build --run "<run>" --date <YYYY-MM-DD>`. It writes `account-brief.json` and
   `<Account> - Microsoft IQ account positioning brief - <date> - Microsoft Confidential.html` in the run folder and checks the brief.
   Exit 1: read `errors`, fix the input (usually `usecases.json`) and build again. Read the `warnings` and act on them.
6. **Check the page.** `python "<skill>/scripts/account.py" verify-html "<the html>"`. Exit 0: good. Exit 1: read `problems`. Exit 3: no
   browser here: say the page was not opened.
7. **Report.** Lead with the two files. Then, in plain language and briefly: the account and the last closed month; the archetype, IQ
   depth and entry IQ; the opener; the usage plays and the commercial motions in order; the IQ pipeline case; what was not collected;
   your Work IQ context in one or two lines (window, calls, how many sensitive items were skipped); the ranked use cases and why. End
   with the build prompt from `handoff.nextPrompt`, copy-ready, and the reminder that the brief is internal.

## Using the brief

- **Start from the map.** *From signals to agents*, the brief's first section, links the account's usage, your work context and its
  IQ pipeline to the use cases they support. Pick a use case to see the IQs it draws on and how it grows: start now, add the next IQ,
  scale with agents, then make it real. A link inferred from matched words says "suggested" and shows the words: confirm it first.
- **Lead with the business question, then the IQ.** Each IQ answers one question: Work IQ, "Who is working on this?"; Fabric IQ, "What
  is the business impact?"; Foundry IQ, "What do we already know?"; Web IQ, "What is happening outside?". The value: faster, smarter,
  leaner, safer.
- **Open with the account's own usage.** The opener and next steps come from the account's numbers; say them as a seller would.
- **Use the evidence.** The use cases cite your meetings and threads: open with the customer's own ask, then show how the IQs answer it.
- **Test Web IQ in the Playground.** A use case that draws on Web IQ shows *Test it in the Web IQ Playground*: the verticals that
  matter, what to look for and one public query to copy. Check the current access on the Web IQ page before you offer it.
- **Engage in order.** Technical Workshop (the module the entry IQ points to), then Demonstrate, Validate and Scale. The experience
  builder's prep guide lays out the build paths for the chosen use case.
- **Priority.** One account has no percentile. To show where it ranks, pass a propensity page that holds it: `build --peer-page <data.json>`.

## Hand-off to the experience builder

The build prompt in `handoff.nextPrompt` asks `microsoft-iq-field-experience-builder` to build the experience and its Seller Prep Guide
from the brief. The builder takes the scenario, agents, personas and IQ emphasis from the ranked use cases, and adds an account
positioning section and your Work IQ context to the prep guide. The demo the customer sees gets none of the brief's internal content.

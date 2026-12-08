# Discovery Without Work IQ: the Interview

Reference file of the **iq-use-case-discovery** skill. Use it when Work IQ is not available, when the person declines the reads, or when they ask to be interviewed. Everything in SKILL.md still applies: patterns, not content; roles, never names; suggestions, not measurements.

Run `python3 assets/discovery.py new --org "<organization>" --role "<role>" --mode interview --out <folder>/discovery-brief.json`, ask the questions below in one round (use the host's structured question tool when it has one), and accept "skip" for any of them. Record every answer's counts as `told`.

| # | Question | Fills |
|---|---|---|
| 1 | What is your role, your team, and the three or four things your work is mostly about? | `persona` |
| 2 | Which messages do you send again and again (follow-ups, status updates, reminders, approvals, the same answer to the same question)? Roughly how many a week, and to which roles? | `signals.mail`, `signals.chat` |
| 3 | Which requests come to you again and again, from which roles, and what do you do with them? | `signals.chat`, patterns `recurring-request`, `intake` |
| 4 | Which recurring meetings do you run or attend, how often, and what are they for? | `signals.meetings` |
| 5 | Which reports, trackers or spreadsheets do you rebuild or keep up by hand, and how long does each take? | `signals.tasks`, patterns `recurring-report`, `reconciliation` |
| 6 | Which documents describe how your work should run (procedures, playbooks, policies, RACI, templates), and where do they live? | `signals.documents` |
| 7 | Which tools and systems do you use, and which are being piloted, evaluated or considered? | `signals.systems` |
| 8 | Which Power BI reports or semantic models do you look at each week, and for what? Does Copilot answer questions from them (in Copilot Chat or in Power BI), and has their owner prepared them for Copilot? | `signals.semanticModels` (each check you are not told is `to-check`) |
| 9 | Which SharePoint sites, libraries or pages do you open most for this work, and how often? | `signals.content` |
| 10 | Which Excel workbooks do you rebuild or edit again and again, how often, and what does each start from (an export, another workbook)? | `signals.workbooks` |
| 11 | Which questions do you look up again and again, and where do you go for the answer? | `signals.lookups` |
| 12 | Where does work wait, get re-keyed, get chased or get redone? Who decides, and on what? | pains, approvals, `humanDecision` |

**If the person leads a team** and turns the team lens on, ask one more question: which requests, processes and tools keep coming up across the team, how many different people raise each, and where (the team channel, shared plans or trackers, requests sent to them)? Keep only themes that at least 3 different people raise, never anything from 1:1 meetings, and no names; record them in `signals.team` with `optIn: true`, and count the rest in `heldBack`.

**Pasted examples.** When the person pastes a message, a template or a process document, use it only to learn the structure, the vocabulary and the steps, then describe it as a theme in your own words. Never copy it into the brief, never keep names, addresses or numbers from it, and tell the person you converted it.

Then continue with Step 3 of SKILL.md. In `run.consent`, set `sources` to what the person told you and pasted, `confirmed: true` and `by: "the person, in the interview"`.

# Patterns, the IQs and the Evolution Path

Reference file of the **iq-use-case-discovery** skill. Read it in full before Step 3. SKILL.md's rules apply to all of it.

## 1. Pattern kinds

A pattern is work that repeats: the same message, request, meeting, report or check, again and again, often across people and systems. Name each with one `kind`:

| `kind` | What it looks like | Cues | Usually fits |
|---|---|---|---|
| `chaser` | Following up until someone answers | following up, any update, reminder, past due | Work IQ (the thread), Fabric IQ (what is due), an agent that drafts the chaser |
| `status-update` | The same update rebuilt and sent on a cadence | status update, weekly update, where we are | Work IQ and Fabric IQ; Copilot drafts it, an agent schedules it |
| `templated-message` | The same message with a few details changed | please submit, please find attached, welcome | Foundry IQ (the template and the rule), an agent that fills it |
| `recurring-request` | The same question from the same roles | is it, can you check, which one | Fabric IQ or Foundry IQ; an agent in Teams that answers with citations |
| `approval` | A request that waits for someone to sign off | please approve, sign-off, waiver | Foundry IQ (the policy), a team of agents that prepares the decision a person makes |
| `handoff` | Work passed between roles, often with missing pieces | can you take, over to you, missing | Work IQ (what was said), Fabric IQ (the record); agents that assemble the packet |
| `recurring-report` | A report or tracker rebuilt by hand | attached is, this week's report, copy into | Fabric IQ (the semantic model behind it); Copilot first, then an agent |
| `recurring-meeting` | A meeting whose job is to gather status or decide | review, stand-up, board | Work IQ (decisions and owners), Fabric IQ (the numbers it reviews) |
| `intake` | Requests that arrive in many shapes and get sorted by hand | new request, form, triage | Foundry IQ (the intake rules), an agent that classifies and routes |
| `lookup` | Finding the same facts in several systems | where is, look up, check in | Fabric IQ and connectors; Copilot or an agent |
| `reconciliation` | Keeping two systems or lists in step | out of sync, copy over, reconcile | Fabric IQ (one source), an agent that flags differences |
| `rework` | Redoing work because something was missed | resend, correction, again | Foundry IQ (the rule that was missed), a check before the work goes out |

## 2. Mining the signals

- **Frequency:** how often it happens (`perMonth`). Scale a 30-day count to a month; for 60 or 90 days, divide.
- **Time:** when it happens (a cadence, a deadline, a day of the week) and how long it waits.
- **People and handoffs:** which roles are involved, and where work passes from one role to another (`roles`, by role only).
- **Systems:** which tools each step touches (`systems`, the `s` ids).
- **Pain words:** words that signal friction (following up, again, still waiting, copy into, out of date, missing, re-send). Keep up to six as `painWords`, six words each at most.
- **Rework:** corrections, re-sends, reopened tasks.
- **Documents:** an SOP, a playbook or a RACI that describes the pattern is evidence too, and becomes a trusted source later.
- **Reports and content you return to:** a semantic model behind a report the person reviews every week, or a library they open every day, is evidence of the same work. Add its `use` or `opened` count to the pattern's `note`, not to its `evidence` (that stays counts of messages, meetings, tasks and documents).

Merge clusters that are the same work seen in different channels (a mail chaser and the task that reminds the person to send it are one pattern). Keep 4 to 12 patterns: the ones with the most evidence and the clearest pain.

**`minutesEach` is an estimate.** Typical hands-on minutes, to adjust with what you learned: a chaser 5–10; a status update 10–20; a templated message 5–15; answering a recurring request 5–10; preparing an approval 15–30; a handoff 15–30; a recurring report 60–180; a lookup 5–15; a reconciliation 20–40; rework 15–45. A meeting pattern uses the meeting's length times the people who prepare for it, at most 60.

## 3. The IQs (what each would bring)

Use these words, in the person's own nouns:

| IQ | In plain words | Brings | `iqPath` for a system |
|---|---|---|---|
| **Work IQ** | How your people work | The thread, the meeting, the decision and who owns the follow-up, on behalf of the signed-in employee and with their permissions. Employees only: never in a channel for customers. | `work`: mail, Teams, meetings, files in Microsoft 365 |
| **Fabric IQ** | How your business runs | Business entities, relationships, metrics and rules from the Power BI semantic models people already trust, the ontology and OneLake | `fabric`: data that sits in, or can be mirrored into, OneLake or a semantic model |
| **Foundry IQ** | What your organization knows | Procedures, policies and authoritative documents in a knowledge base that cites every claim and answers as the person asking | `foundry`: documents and knowledge |
| **Web IQ** | What is happening in the world | A cited public passage when the outside world changes the answer (a rule, a notice, a market event) | `web`: public information |
| **Connectors** | The systems outside Microsoft 365 | A Copilot connector or an MCP server that brings a line-of-business system into reach, through a governed toolbox | `connector` |
| **Business plugins** | How the process is meant to run | The process, its approvals, the data it needs and its trusted sources, packaged once so every agent and person works the same way | `plugin` |

Rules: Web IQ never stands in for a missing internal source. A system only being considered does not appear as a data source for today; it can appear in the evolution path ("if the evaluation goes ahead"). Never claim speed, accuracy or savings for a Microsoft product.

## 4. Agent shapes

| `shape` | Build this when | What the person does first |
|---|---|---|
| `assist` | The person does the work and needs their context gathered: drafting, summarizing, finding, explaining a report | Asks Microsoft 365 Copilot, which works over their own context (Work IQ) and the semantic models they can open |
| `agent` | One job repeats with clear inputs and outputs, and a person reviews the result | Has one agent take that job, through governed tools, with a review |
| `team` | The work crosses roles and systems and ends in a decision a person keeps | Has a team of agents split the work by job and prepare the decision |
| `improve` | An agent or a flow already exists (a pilot, a Copilot Studio agent) | Measures it, closes the gaps and adds what the evidence shows |

## 5. The three ratings (1 to 5, each with a reason)

| Rating | 1 | 3 | 5 |
|---|---|---|---|
| **Data readiness** (`data`) | The data lives in personal spreadsheets and inboxes | Most of it is in a system, some needs a connector | The data is in a trusted semantic model or a knowledge base already |
| **Approval fit** (`approval`) | The decision cannot be prepared or delegated (a legal judgment, a personnel matter) | No approval is needed | A clear decision a person makes, which agents can prepare with evidence |
| **Value** (`value`) | Saves a little time for one person | Saves time for a team, or reduces waiting | Reduces a costly outcome (errors, escapes, penalties, lost revenue) or speeds a customer |

## 6. The evolution path

Five stages, always in this order, each one or two sentences in the person's own nouns:

1. **Today** (`today`): how the work runs now, from the evidence.
2. **Microsoft 365 Copilot with Work IQ** (`copilot`): what the person can do this week, with no build: ask, summarize, draft, explain a report.
3. **One agent** (`agent`): one job taken off people's hands, through governed tools, reviewed by a person.
4. **A team of agents with a human decision** (`team`): the jobs split by permissions, sources and model, with the decision a person keeps and the agents' work measured and improved over time.
5. **A business plugin, governed with Microsoft Agent 365** (`plugin`): the process, its approvals, data and trusted sources packaged once and reused by every agent and by people in Copilot, governed with the organization's other agents and plugins.

Wording rules: describe what changes for people, not features; no dates, prices, release status or performance figures; later stages are a direction, not a promise.

## 6b. Signals to agents: the links and how each use case grows

The report tells every use case as one story: **Signals → Use case → IQ → Agents**. `discovery.py report` computes it from the brief; nothing here is written by hand.

- **Links.** A signal feeds a pattern when the brief says so: a pattern's `signals`, or the `patterns` of a workbook, a lookup or a team theme. Otherwise the report suggests a link when the two share at least 2 words (stemmed, stop words dropped) and at least one of them is in the pattern's title, and shows it as **suggested · matched** with the words. A signal without a link shows *no pattern yet*; a team theme, *no use case yet*. A use case needs an IQ today when one of its patterns lists that IQ and the use case has a line for it.
- **The IQs** are described in Microsoft Learn's words, quoted exactly ([What is Fabric IQ?](https://learn.microsoft.com/fabric/iq/overview)): "Work IQ provides context on how employees work, Foundry IQ provides context on an organization's policies and authoritative documents, Web IQ provides context from the web, and Fabric IQ provides context on business entities and data."
- **The growth path**, drawn over the five-stage evolution path:

| Step | What it holds | Over the stages |
|---|---|---|
| Start now | The IQs ready today: Work IQ when the signals came through it, Fabric IQ when the use case is grounded in a semantic model Copilot can answer from; the starter skills for the Copilot stage | Microsoft 365 Copilot with Work IQ |
| Add the next IQ | Each IQ the use case draws on that is not ready yet, with the use case's line for it | Between Copilot and one agent |
| Scale with agents | Hosted agents, the use case's `orchestration` and human approvals, in Learn's words | One agent; a team of agents |
| Make it real | The experience builder's demo and Demo Guide, whose last section takes the person's engineers through the Foundry Agentic Loop: Rapid prototyping or Spec-driven development | The business plugin |

- **Orchestration** (`useCases[].orchestration`): name the pattern the use case's agents would use when it scales. Learn's lines, quoted exactly ([Workflow orchestrations](https://learn.microsoft.com/agent-framework/workflows/orchestrations/)):

| `orchestration` | Microsoft Learn | Choose it when |
|---|---|---|
| `sequential` | "Agents execute one after another in a defined order" | Each step needs the one before: gather, check, draft, send for approval |
| `concurrent` | "Agents execute in parallel" | Independent lookups or checks that come together at the end |
| `handoff` | "Agents transfer control to each other based on context" | The work passes between roles depending on what it turns out to be |
| `group-chat` | "Agents collaborate in a shared conversation" | Several perspectives refine one result, such as a review |
| `magentic` | "A manager agent dynamically coordinates specialized agents" | Open-ended work whose steps are not known in advance |

  The report adds "Hosted agents are containerized agentic AI applications that run on Agent Service." ([What are hosted agents?](https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents)) and "Agents can use approval-required tools that pause the workflow for human review before execution." Quote Learn exactly or not at all, always with the link, and never add release states, dates or prices.
- **The Fabric IQ note.** When no semantic model Copilot can answer from turned up, and the workbooks or the use cases need business data, the report quotes [Fabric IQ in Microsoft 365 Copilot Chat](https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview): its lead line and its license and Power BI access prerequisites, in full. It suggests what to ask the Power BI or Fabric admin and never infers the person's license.
- **The team lens**, for a manager who turned it on for the run: the team's themes join on the left as suggested links to the manager's own patterns, so the report shows where the manager's patterns are the team's work too.

## 7. Stitching the person's data and content into the use cases

A use case resonates when it starts from what the person already opens. For each use case, link in `grounding`:

- **`models`**: the semantic models whose questions the use case asks (`signals.semanticModels`, `b` ids, up to 4). Their Copilot readiness decides where the use case can start:

| `copilot.status` | What it means for the use case |
|---|---|
| `ready` | Copilot can answer from it today and its owner prepared or approved it. The `copilot` stage and the `firstStep` can use it this week: "paste the model's link into Copilot Chat and ask …". Rate `data` 4 or 5 |
| `needs-prep` | Copilot can answer, but the model is neither prepared for AI nor approved: answers may need checking. The first step can still use it; add "ask its owner to prepare it for AI and mark it Approved for Copilot" to `openQuestions`. Rate `data` 3 or 4 |
| `to-check` | Not confirmed. Make confirming it part of the first step ("paste its link into Copilot Chat with a simple question"). Rate `data` as the other sources allow |
| `not-available` | Copilot cannot use it today (a label policy, a tenant setting, its capacity). Keep it out of the `copilot` stage; it can appear at a later stage once its owner makes it available. Rate `data` 1 or 2 unless other sources carry the use case |

- **`content`**: the sites, libraries, pages and documents the person returns to for this work (`signals.content`, `r` ids, up to 6). Content with `iqPath: "foundry"` (procedures, policies, references) becomes the use case's knowledge sources, cited by Foundry IQ; content with `iqPath: "work"` (trackers, working files, news) is what Copilot and agents read through Work IQ, as the person. Name the most-opened item in `why` or `firstStep` in plain words.
- **`note`**: one line, in the person's own nouns, on why these sources ("the 8D responses and procedures you open every week").

Then write each use case's `iq.fabric` and `iq.foundry` lines from its grounding, and the `roleUse` of every model: one line on what Copilot over that model could do in this role ("ask which suppliers' escape rates rose this month and draft the scorecard story"). A model or a site that grounds no use case still belongs in the brief: it is part of the person's picture.

## 8. Starter skills

Suggest one to three **starter skills** per use case, eight to twelve in all (`skills`, `k` ids): skills the person could create this week, each a small, repeatable job that uses the use case's tools and fits its stage on the evolution path. Two or three for the chosen use case: they become the first skills of its business plugin (`chosen.plugin.skills`, with the same titles).

| Field | How to write it |
|---|---|
| `name` | Kebab-case, unique, 64 characters at most: it becomes the skill's folder name (`supplier-8d-chaser`) |
| `title` | A verb and an object, 60 characters at most ("Chase an overdue 8D") |
| `description` | What it does, from what, and when to use it, with two or three trigger phrases in quotes: **1,000 characters at most** (publishing a plugin rejects longer ones). Aim for 250 to 450 |
| `when` | The trigger phrases, as the person would say them (1 to 6) |
| `steps` | 2 to 8 short steps: find, read, check against, draft, list for review |
| `uses` | The IQs (`iq`) and the ids of the models, content and systems it uses: the report and the guide turn them into words |
| `output` | What the person gets: a draft, a brief, a list, an answer |
| `guardrails` | Up to 4: drafts only, a person decides, cite every figure, read only |
| `where` | `copilot-chat` for a quick job over the person's own context and a Copilot-ready model; `cowork` for longer work that assembles a document or a packet; `plugin` when it only makes sense inside the business plugin |
| `stage` | The evolution stage it serves: `copilot`, `agent`, `team` or `plugin` |
| `outcomes` | Optional, up to 6 for the skills that matter most: `label` (a few words), `why`, the `goal` ("it puts the riskiest chasers first") and the `change` to make. The report's **Enhance with Copilot** turns each into a prompt that carries the skill's current SKILL.md; four general outcomes (cite every source, ask before anything is sent, make it a weekly routine, make it work for the team) are always offered |

**Write them in plain words.** A starter skill gets copied, shared and uploaded, so its text names the kind of model, library or system ("the supplier quality semantic model", "the 8D procedure"), never the tenant's own model, workspace, site or file names; `uses` carries the links, and the report shows the person's own names next to them. Never put a person's name, a customer's details or a number from the person's work into a skill. `discovery.py check` warns when a skill names a model or a site the way the tenant does, and `discovery.py skills` refuses a skill Microsoft 365 would reject.

## 9. The business plugin sketch (for the chosen use case)

The `chosen.plugin` object sketches the business plugin the use case could become, in the same shape the demo's business plugin uses:

- `name` (the process, for example "Supplier Corrective Actions") and `owner` (the team that owns the process).
- `process`: one sentence from the start of the work to done.
- `guidance` by level: the **Process**, a **Scenario** within it and a **Case type**.
- `skills`: 2 to 6 named jobs (a verb and an object, "Chase an overdue 8D"), each with one line. Start from the chosen use case's starter skills (§8), with the same titles.
- `tools`: what the agents use, each with its IQ (`work`, `fabric`, `foundry`, `web`, `connector`, or `action` for a write) and its access ("Read", "Write, with approval"). Name semantic models by their generic label.
- `sources`: the trusted documents and data (the SOPs and policies you found, and the libraries the person returns to), each with its IQ.
- `approvals`: the decisions a person keeps.

## 10. A worked example (fictional)

Contoso Manufacturing's Supplier Quality Manager (in `assets/example-brief.json`): 41 follow-up emails and 18 follow-up tasks become the pattern *Chasing suppliers for overdue 8D responses* (`chaser`, about 45 a month, 8 minutes each); with the plant handoffs, the status updates and the tracker reconciliation it forms the use case *Supplier corrective action follow-through* (`team`): Work IQ for the threads, Fabric IQ for suppliers and lots, Foundry IQ for the 8D procedure, a connector for the supplier portal, and the supplier hold as the human decision. `discovery.py score` ranks it first (96). It is grounded in the incoming inspection semantic model (Copilot can use it; it needs prep for AI), the certified supplier quality model (ready for Copilot), the library of supplier 8D responses (22 documents opened in 30 days) and the corrective actions tracker. Its three starter skills, *Chase an overdue 8D*, *Review an 8D against the procedure* and *Prepare a supplier hold decision*, become the first skills of the Supplier Corrective Actions business plugin.

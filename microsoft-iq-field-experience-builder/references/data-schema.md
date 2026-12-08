<!-- One file for the whole demo.json: Part 1 is the demo (everything but iqx), Part 2 the Microsoft IQ layer (iqx). -->
> **Part 1** · the DEMO data schema (meta, scenario, records, How it works, experiences, impact, tour) · **Part 2** · the Microsoft IQ layer (`iqx`), below.

# The DEMO Data Schema

Reference file of the **microsoft-iq-field-experience-builder** skill. Read it in full before you build the `DEMO` object (Phase 3); `build_demo.py` checks the object against it. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- `DEMO` Data Schema (one object drives the whole demo)

---

## `DEMO` Data Schema (one object drives the whole demo)

```javascript
const DEMO = {
  meta: { customer, customerShort, appName, appSubtitle, useCase, today, simulatedNote,
          layout: "table"|"board"|"tiles",                    // the first screen: a table, a board of 4 or 5 stages, or tiles
          research: "public"|"context-only"|"fictional",   // how the organization was researched (a real one is "public"; the scaffold sets it)
          recordNoun, recordNounPlural,                        // optional: the word for one record of work on screen ("case" by default; "referral", "order", "claim"); plural defaults to noun + s
          persona: { name, role }, brand: { primary, primaryDark, accent, initials, logo } },
  kpis: [ { id, label, value, delta, tone: "good"|"bad"|"neutral", hint } ],          // 4; label 34 characters or fewer
  alerts: [ { id, severity: "high"|"medium"|"info", text, recordId } ],              // 3 or 4 (the gate needs at least 3)
  queue: { title, columns: [ { key, label } ], filters: [ { key, label, options: [] } ], search,   // the table adds Status itself: no status column
           board: { key, columns: [], lines: [] },                // layout "board" only: 4 or 5 stages; statuses 26 characters or fewer (22 with five)
           tiles: { title, metric, sub } },                       // layout "tiles" only
  records: [ { id, cells: { [key]: value }, status, tone: "bad"|"warn"|"good"|"neutral", priority,
               scenario: true|false, profile: { title, subtitle, facts: [ { label, value } ], note } } ], // 10–12, each its own story
  scenario: {
    recordId, launchLabel,
    agents: [ { id, name, role, stage: "investigates"|"alternatives"|"coordinates"|"executes"|"monitors",
                runtime: "hosted"|"prompt"|"copilot-studio", runtimeWhy,
                framework, frameworkWhy,      // hosted only: "Agent Framework"|"LangGraph"|"Claude Agent SDK"|
                                              // "GitHub Copilot SDK"|"OpenAI Agents SDK"|"Your own code"
                model: "OpenAI"|"Anthropic"|"MAI", modelWhy,
                toolboxes: [ "org"|"usecase" ], tools: [ "tool names" ], iq: [ "work"|"fabric"|"foundry"|"web" ],
                findings: [ { text, iq, sources: [ "sourceId" ] } ],              // 2–4, max 3 attributed
                minutes, progress: [],                // honest work time 0.25–45; 2–5 lines shown while it works
                workProduct: { title, lines: [ "…" ] } | null, handoff,   // handoff: the context it passes on → the next agent or person by exact name (it becomes an @mention), IQs in brackets (they become chips)
                reasoning: [ "…" ],                   // 3–5 short lines: how it reasoned (the reasoning trail in agent details)
                did: "…" } ],                         // one sentence: what it did on this case (agent details); use-case-driven count
    guardrail: { afterAgent, title, text, tech },  // the guardrail moment after that agent; text under 260 characters
    hitl: { title, summary, recommendation,
            options: [ { id: "approve"|"revise"|"reject", label, result } ], reviseRecommendation },
    execute: { title, items: [ { text, status } ] },
    monitor: { title, summary, tracker: [ { item, owner, due, status } ],   // all four on every row (the builder fails otherwise);
               kpiUpdate: { kpiId, value, delta, tone } },
    knowledge: { question, rows: [ { iq, found, why } ], combined, sourceIds: [] }
  },
  sources: [ { id, iq, kind, title, detail, domain, url, retrieved } ],               // Web IQ: real url + retrieved
  chat: { agentName, greeting, prompts: [ { q, a, sources: [], by } ], fallback },
  architecture: { channels: [], toolboxes: [ { id: "org"|"usecase", name, scope,
                  tools: [ { name, kind: "iq"|"action"|"mcp", iq, approval, desc } ] } ],
                  iqSources: { work: [], fabric: [], foundry: [], web: [] },
                  foundation: [], agent365: [], steps: [ { title, caption, targets: [] } ] },      // 6–8 steps
  workflow: {                                   // "Agents working together"
    intro, notes: [],                           // notes: 3–4 "what to notice" lines (optional)
    nodes: [ { id, col, row,                    // compact grid; one node per cell; no agent-count quota
               kind: "person"|"start"|"system"|"group", label, sub } ],  // agents: id only; every agent appears;
                                                // "group": a group chat's shared thread, in the column before its members
    edges: [ { from, to, step, kind: "a2a"|"handoff"|"approval"|"action"|"loop"|"chat", iq, label } ],
                                                // label ≤ 30 characters; approval edges into and out of the person;
                                                // "chat": from a group node to each agent that takes turns in it
    steps: [ { title, caption } ] },            // nonempty; every step has at least one edge
  fabricIQ: {                                   // "Fabric IQ · from models to meaning"
    title, subtitle,
    models: [ { name, note } ],                 // the Power BI semantic models the ontology is generated from
    ontology: { name, entities: [ { id, label, x, y, center } ],   // 4–8; x, y in 0–100; exactly one center
                relations: [ { from, to, label } ] },              // ≥ 3; short verbs ("covers", "shipped to")
    metrics: [ { entity, name } ],              // ≥ 2, named after DAX measures
    onelake: { name, layers: [ "Bronze", "Silver", "Gold" ], note },
    bindings: [ { entity, source, mode: "Mirrored"|"Shortcut"|"Lakehouse table" } ],  // ≥ 2
    rules: [ { kind: "Business rule", text } ], security: [ { kind, text } ],         // ≥ 1 each
    query: { ask, steps: [ { title, caption, nodes: [ entityIds ] } ], answer },       // 3–5 steps
    usedBy: [] },
  foundryIQ: {                                  // "Foundry IQ · knowledge agents can trust"
    kb: { name, sharedBy: [ agentIds ] },       // for example "payer-policy-kb"; at least 2 agents
    ask: { name, role, question },              // defaults to meta.persona; one multi-part question
    effort: "low"|"medium",                     // retrieval reasoning; MCP and web sources need low or medium
    sources: [ { kind: "sharepoint"|"onelake"|"blob"|"search"|"web"|"work"|"fabric-agent"|"ontology"|"mcp",
                 name, mode, subquery, result, cite } ],   // 4–6, one kind "mcp"; name and mode default by kind
    answer,                                     // **bold** lead; [n] markers cite sources in order
    caller: { as, answer, trimmed },            // the same question from someone with less access
    compare: { question, a: { name, note }, b: { name, note, ref },  // ref: "the contractor"
               rag, restricted, full, trimmed, cites: [] },         // rag: no [n]; **bold** marks the restricted part
    steps: [ { title, caption } ] },            // optional: exactly 6, overrides the generated captions
  harness: { headline, status, catalog, frameworks: [], models: [ { k, l } ] },        // optional overrides
  optimizer: { agentId, dataset: { cases, from }, evaluators: [], targets: [],
               candidates: [ { id, name, change, model, score, cost, latency, perSuccess, winner } ],                // cost per 1,000 runs
               result: { scoreFrom, scoreTo, costFrom, costTo, note } },
  impact: { value: { currencySymbol, defaultScenario, productiveHoursPerPerson, outcomeLabel, leverLabels: { time, quality },
                     inputs: { volumePerMonth, minutesPerItem, loadedRatePerHour, errorRate, costPerError, investment },   // each: { label, value, unit, source, note,
                                                                          //         cite: { title, url, retrieved } }
                     scenarios: { conservative, expected, stretch },      // each: { timeReduction, adoption, errorReduction } as shares from 0 to 1
                     levers: [ { id: "time"|"quality", label } | { label, text } ], kpis: [ { name, baseline, target, owner, cadence } ] },
            beforeAfter: { … } },                                         // see "Required by the completeness gate" below
    m365: { agentName, pinned: [], recent: [], greeting, caption, suggestions: [],   // required when include has "copilot"
          agentHint,                                         // optional: the nudge from the data answer to the agents
          labels: [ { name, desc, color, rank } ],           // sensitivity labels; the conversation shows the highest rank
          turns: [
            { kind: "data", user,                            // turn 1: a plain data question, answered by Copilot, no agent
              steps: [ { kind: "search"|"query"|"work", text, tool, result, cites: [], secs } ],   // 2–4; secs 1–20;
                                                             // a Power BI search or model query, plus a Work IQ step
              pbi: { report, model, workspace, endorsement, label, rls, ols, reconcile, next,
                     visual: { type: "bar"|"line", title, unit, rows: [ { label, value, hl } ] } },   // 3–8 rows
              lead, bullets: [], close, cites: [] },         // cites include the semantic model and the Work IQ item
            { user, thought,                                 // agent turns (≥ 2); thought ≤ 240 chars
              steps: [ { iq, text, agent, toolbox, tool, result, cites: [], secs } ],   // 2–4 steps
              // agent: a scenario agent id; toolbox: a toolbox the agent is attached to that holds this IQ;
              // tool: one of the agent's tools or the toolbox's tools; result ≤ 110 chars; cites ⊂ the turn's
              // cites; secs 1–900 (honest time), under 45 minutes per turn; the engine writes "Reasoning for …"
              compose,                                       // optional: overrides the final "Wrote the answer…" line
              lead, bullets: [], close,                      // text may hold [[citationId]] markers → numbered citations
              visual: { type: "bars", title, unit: "$"|"%"|"", cite, note,
                        rows: [ { label, value, display, hl } ] },                     // one turn
              card: { kind: "teams"|"mail", title, to, lines: [], primary, secondary, done },  // one turn
              cites: [ citationIds ], sourceLine } ],
          citations: [ { id, iq, title, detail, where, snippet, meta, why, url,       // where + snippet required
                         type: "semanticModel"|"report"|"meeting"|"chat"|"email"|"file"|"web",   // optional icon
                         label } ] },                        // the item's sensitivity label (one of m365.labels); required on the data
                                                             // question's semantic model and report, and wherever the source has one
  experiences: {                                             // see "Where people meet the agents"
    include: [ "console"|"copilot"|"teams"|"website"|"voice" ], // shown in tab order; default: every one with data
    lead: "console"|"copilot"|"teams"|"website"|"voice",       // one of include; default console
    why: { [experience]: "one sentence" },                     // optional: the reason each one fits
    website: { siteName, initials, nav: [], utility: [], notice, hero: { eyebrow, title, text, cta },
               account: { title, rows: [ { label, value } ], note }, tiles: [ { icon, title, text } ],
               customer: { name, detail }, assistant: { name, greeting, nudge, identity, agentId, iq: [] },  // no "work"
               turns: [ { user, steps: [ { iq, tool, text, secs } ], reply,                              // 2–4 turns
                          card: { title, rows: [ { label, value } ], note }, chips: [], launch: true } ],
               launch: { label, title, intro, steps: [ { label, detail } ], done: { title, text, ref, chat } },  // 3–5 steps
               handoff, noWorkIQ },
    teams: { team, channel, channels: [], agentId, startTime, workIQ,   // agentId and threads[].agent: scenario agent ids;
             threads: [ { from: { name, role, color }, text, agent, minutes,       // 2–3; text @mentions the agent
                          steps: [ { agent, iq, text, minutes } ],                 // 2–5; minutes 0.5–45, varied
                          reply: { title, summary, facts: [ { label, value } ], actions: [], sources: [ { iq, title } ] },
                          approve: { by, result, followup }, reactions: [] } ] },
    voice: { agentName, audience: "customer"|"employee", channel, pipeline: "speech-to-speech"|"cascaded",
             model,                                   // model family through Voice Live: "OpenAI" (realtime speech-to-speech) or "Microsoft"
             voiceName, voiceStyle, agentVoice: "f"|"m", caller: { name, detail }, channels,
             instructions: { personality, tone, goal, guardrails },
             lines: [ { who: "agent"|"caller", text, interrupt } | { who: "tool", name, iq, args: {}, result, secs } |
                      { who: "delegate", agent, task, result, secs } | { who: "handoff", to, summary } ],  // 10–18
             outcome } },
  tour: [ { target, title, body, iq } ]                                                // 12–20
};
```

Tour targets: `kpis`, `alerts`, `queue`, `preview`, `launch`, `scenario-row`, `iqpill`, `stepper`, `roster`,
`agent:<id>`, `finding:<agentId>:<index>`, `hitl`, `execute`, `monitor`, `nextbar`, `chat`, `sources`, `arch`,
`workflow`, `ontology`, `foundryiq`, `harness`, `optchart`, `m365`. Architecture step targets: `channels`, `models`, `agent:<id>`,
`toolbox:org`, `toolbox:usecase`, `iq:<k>`, `foundation`, `a365`.

## The Microsoft IQ layer and the new toolbox fields

The `iqx` object and the toolbox fields `skills`, `version`, `auth`, `guardrail`, `search` and `total` are described in [`Part 2 below`](Part 2 below). The builder fills the generic parts for you.

## Required by the completeness gate

These fields sit next to the ones above; `scaffold.py` starts you with each one and the scorecard checks them.

```javascript
meta.brand.logo                     // a data:image URI that scaffold.py --brand-kit (brand_kit.py's public logo) or --logo writes;
                                    // without it the initials show
meta.brand.primary/primaryDark/accent  // the organization's own palette (brand_kit.py); the reference example's is rejected
scenario.orchestration: { pattern: "sequential"|"concurrent"|"handoff"|"group-chat"|"magentic"|"manager"|"combined",
                          patternWhy,                                                            // why this pattern fits this process
                          segments: [ { pattern, agents: [ agentIds ], why } ],                  // required for "combined": 2+ parts,
                                                                                                 // every agent in exactly one part
                          ledger: [ "Known: …", "Plan: …", "Re-plan if …" ],                     // "magentic": the manager's task ledger
                          coordinator,                                                           // an agent id
                          rationale, alternatives, aggregation, failurePolicy,                   // why this many agents, in this shape
                          maxTurns, maxToolCalls, timeoutSeconds }                               // proposed production budgets
scenario.agents[].dependsOn: [ agentIds ]                                    // acyclic; never forward across replay phases
scenario.agents[].contract: { inputs: [], outputs: [], instructions: [], failure: [], tests: [] }  // all five nonempty; inputs and
                                                                             // outputs (typed payloads) fill Inside each agent
impact.beforeAfter: { title, span,                                           // span: what the times cover, from the real process
                      today: [ { step, who, systems: [], minutes, elapsed, handoff, pain } ],     // 5–8 real steps today (9 at most);
                                                                             // up to 6 people (one row each in the before view)
                      agents: [ { step, agent, elapsed } | { step, agents: [ agentIds ], elapsed } // several agents at the same time
                                | { step, who, human, systems: [], minutes, elapsed, handoff } ], // 4–8; exactly one human: true
                      changes: [ { role, from, to } ], staysHuman: [] }
foundryIQ.effort: "low"|"medium"                                             // with an MCP source, never "minimal"
foundryIQ.sources: 4-6, including { kind: "mcp", name, mode, subquery, result, cite }   // the organization's own internal system,
                                                                             // queried live at retrieval time
foundryIQ.queryExamples: [ { id, question, effort, caller, scope, subqueries: [], sourceIndexes: [ 1-based ],
                             expected, denied } ]                            // 3: a lookup, missing or conflicting evidence,
                                                                             // a restricted caller
```

Design the team from the process (2-10 agents, at least one Foundry agent and at least one Copilot Studio agent, the pattern from how the work flows); see *Team design* in `references/EXPERIENCE_CONTRACT.md`. The gate also needs: 4 KPIs, at least 3 alerts and 10-12 records that each tell a different story; `m365.turns` with at least 3 turns, the first `kind: "data"` and one `kind: "cowork"` (with its `cowork` object; copy its shape from the scaffold's `m365.turns`); `experiences.teams.threads` with at least 2 threads, one with a `meeting` (its shape is in the scaffold's `experiences.teams`); `experiences.website.turns` (2+) and `experiences.voice.lines` (10+); all five experiences in `experiences.include`; and a tour of 12-20 stops. In the Copilot reasoning, a step's toolbox and tool names together stay at 56 characters or fewer (one line).

## Writing demo.json

- Write `demo.json` with a file editor or a Python script, never inside a double-quoted shell string: a shell reads `$14` in "$14,280" as a variable and leaves ",280". The builder fails on amounts that lost their `$` and first digits.
- `meta.appSubtitle`: about 60 characters with the organization's name, so the header stays on one line.
- `scenario.monitor.tracker[]`: `item`, `owner`, `due` and `status` on every row.
- `optimizer.candidates[]`: numbers for `score`, `cost`, `latency` (seconds) and `perSuccess`, and exactly one `winner`.
- `m365.turns[].visual.cite`: the id of one of that turn's citations.
- `experiences.teams.agentId`, `experiences.teams.threads[].agent` and the voice and website `agentId`: ids of scenario agents.
- `experiences.voice.lines`: 10 to 18 lines.
- Workflow edge labels: under 30 characters, so they stay inside *Agents working together*.
- The guided tour (`tour`, 12-20 stops) is the scenario's narration; the demo adds any How it works tab, the Agent Optimizer, Copilot and Teams it lacks, and ends with the voice and website choice, so write the stops that tell this story rather than one per tab.

---

<a id="part-2-iqx"></a>

# Microsoft IQ layer (`iqx`): data reference

`demo.json` carries an `iqx` object next to the other top-level keys. It drives the views that show Microsoft IQ as a platform. **Every section is required**: `scaffold.py` starts you with each one from the reference example, and the completeness scorecard printed by `build_demo.py` names any section that is missing or thin. Rewrite each one for the scenario; never delete one. Build with `python3 assets/build_demo.py demo.json out.html --check` after each section; errors name the field.

## Filled for you (never write these)

`learn`, `fqSources`, `rx`, `speed`, `platformLine`, `everywhere`, `agl`, `kb`, `home`, `tbx`, `connectors`, `hosting` (the hosting options table on Agent details), `agenticLoop` (the steps and links of the Get started section; its two prompts are written from your team, and the Agentic Loop builds hosted agents by default, prompt agents where a prompt names them, each hosted agent in its `framework`, the `orchestration` as a Microsoft Agent Framework workflow on a hosted agent, and, for a Copilot Studio agent, the Foundry agent that holds its logic plus a handoff for the makers), plus `estate.onelake.engines`, the `estate.hist` options and logo, and each toolbox's `version`, `auth`, `guardrail`, `search` and `skills` when you leave them out. Anything you write wins.

## Rules

- Same story as the rest of `demo.json`: the same agent names, record IDs, people and numbers.
- `{hist}`: write it wherever the historical lakehouse platform name belongs. In `iqx.estate`, `iqx.onto` and `iqx.ontoEx` the presenter's **Change the platform** swaps it live; anywhere else in `demo.json` the builder replaces it with the platform when it builds; set `estate.hist.platform` from research or the clarifying answer (Databricks by default). The builder fails when `{hist}` is used without `estate.hist`.
- Placeholders such as `[Add …]`, `[Write …]` or `TODO` fail the build. Release status belongs in Section M of the Seller Prep Guide; the demo never shows it (the builder removes GA chips and status fields).
- Plain business language. Data platforms such as Databricks and Snowflake appear only as the organization's own systems; never compare vendors.

## Toolbox fields (in `architecture.toolboxes[]`)

`skills` (two or three: `name`, `desc`, `v`), `version` (for example "Version 3 · default"), `auth` (how it signs in), `guardrail`, `search` (tool search on, with how many tools), `total` (tools in all, when more than the demo lists).

## `orgIQ`

The organization's own IQ: the library of business plugins its teams curate.

**Where it shows:** How it works, Microsoft IQ tab: the business plugin row (collapsed); the plugin view.

| Field | Type | Example (fictional) |
|---|---|---|
| `name` | text | "Contoso IQ" |
| `mark` | text | "Contoso" |
| `tagline` | text | "Contoso Health Plans' own IQ: business plugins that capture how its teams work, each cura… |
| `plugins` | list of 5 | [{"name": "Complex Case Advocacy", "owner": "Advocacy Operations", "here": true}, {"name":… |

## `plugin`

One business plugin: the packaged know-how for the process in the demo (guidance levels, skills, tools, trusted sources, approvals, guardrails) and everywhere it is reused. `files` (optional) adds a file browser with SKILL.md bodies.

**Where it shows:** Press P, or Open the plugin. Required by the scorecard.

| Field | Type | Example (fictional) |
|---|---|---|
| `name` | text | "Complex Case Advocacy" |
| `kind` | text | "Packaged know-how for one business process" |
| `owner` | text | "Advocacy Operations" |
| `curator` | text | "Marisol Vance, Director" |
| `version` | text | "1.4" |
| `access` | text | "Advocate teams, by employer client" |
| `summary` | text | "How Contoso Health Plans settles complex post-care claim cases: the playbook, the skills,… |
| `guidance` | list of 3 | [{"level": "Process", "text": "Complex post-care claim cases", "note": "When to open a cas… |
| `skills` | list of 4 | [{"name": "Settle a surprise-billing case", "desc": "Checks the claim, the rule and what w… |
| `tools` | list of 6 | [{"name": "Customer advocacy ontology", "iq": "fabric", "desc": "Cases, claims, providers,… |
| `sources` | list of 4 | [{"title": "Claim procedure CP-214, rev. 3 Aug 2026", "iq": "foundry", "desc": "Surprise b… |
| `approvals` | list of 3 | ["Any claim change", "Customer letters", "Provider notices"] |
| `guardrails` | list of 3 | ["Customers see only their own records", "No Work IQ on customer channels", "Agents never … |
| `usedBy` | list of 5 | [{"k": "foundry", "label": "Case Resolution Planner", "who": "A Foundry agent, through MCP… |
| `governed` | text | "Managed centrally: IT decides who may use the plugin, and every agent that uses it is vis… |
| `playIntro` | text | "Step through where the same plugin is used. Each place inherits the same guidance, skills… |
| `files` | list of 15 | [{"path": "plugin.json", "body": "{\n  \"name\": \"complex-case-advocacy\",\n  \"displayNa… |
| `root` | text | "complex-case-advocacy" |
| `approvers` | object | {"Any claim change": "Director, Complex Case Advocacy", "Customer letters": "Advocacy lead… |

Copy the full structure of `iqx.plugin` from `assets/example-demo.json`, then replace every value with this organization's story.

## `estate`

The Fabric IQ data estate: `landscape` (Current landscape: dashboards, the semantic models in Import or DirectQuery mode, the historical lakehouse filled by nightly ETL, what agents reach today and what they still stitch), `sources` (the source systems with mirror, shortcut or onecopy), `onelake`, `path`, `steps` (Play the transition), `before` (the KPIs before and after), `hist` (the historical lakehouse platform) and `more` (other platforms as small logos).

**Where it shows:** Fabric IQ tab: Current landscape (with *Value you have today*: Microsoft 365 Copilot and Foundry agents over the semantic models people already trust), Data Everywhere Unlocked for Agents, One copy, any engine. Required by the scorecard.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Data Everywhere Unlocked for Agents: one copy of the data, under the models you already trust" |
| `intro` | text | "The data stays on the platforms Contoso Health Plans' teams already run. OneLake brings i… |
| `consumers` | list of 5 | [{"k": "foundry", "l": "Agents in Microsoft Foundry"}, {"k": "teams", "l": "Microsoft Team… |
| `ontologyNote` | text | "cases, claims, providers, plans and commitments, in business terms" |
| `modelsNote` | text | "The same models and reports as before, now reading one copy in OneLake" |
| `models` | list of 2 | [{"name": "Advocacy Operations semantic model", "mode": "Direct Lake", "measures": "Open c… |
| `readMode` | text | "Direct Lake: the models read OneLake directly, with no import to refresh" |
| `onelake` | object | {"note": "One logical lake · open Delta and Iceberg tables", "items": ["Historical lakehou… |
| `sources` | list of 4 | [{"logo": "sql", "name": "Claims system", "data": "Claim lines, payments and benefit level… |
| `identity` | text | "one identity plane for people and agents; permissions follow the person asking" |
| `path` | list of 3 | [{"t": "Today", "h": "Use the models that run the business", "d": "The semantic models imp… |
| `research` | text | "The platforms shown are examples for a fictional organization: confirm the real sources, … |
| `note` | text | "Conceptual view: the platforms, models, reports and user counts are illustrative." |
| `playIntro` | text | "From the dashboards people use today to OneLake, then to agents and Copilot, in eight ste… |
| `steps` | list of 8 | [{"state": "cur", "title": "The dashboards people use today", "light": ["dash"], "caption"… |
| `before` | object | {"kpis": [{"l": "ETL pipelines to keep running", "before": "14", "after": "0"}, {"l": "Cop… |
| `landscape` | object | {"title0": "Current landscape: the dashboards people trust, held together by ETL", "intro0… · Each of `dashboards[]` names its model by id in `model` (one of `models[].id`, never the model's name), and each model's `mode` is `[today, with OneLake]` with today Import or DirectQuery and Direct Lake second; the builder warns otherwise. Each of `dashboards[]` takes `kpiLabel`, the name of its headline number ("Open cases", "Instruments down"); set `landscape.kpiLabel` for all of them at once. Its `kpi` is a pair `[today, before]`, numbers (the guide adds thousands separators) or short text, and `fresh` the matching pair of refresh notes. |
| `more` | list of 15 | [{"name": "Azure SQL", "logo": "sql", "mode": "mirror", "detail": "Database and Managed In… |
| `moreLabel` | text | "Also mirrored or shortcut into OneLake, the same way" |
| `oneAnswer` | text | "One number for everyone: 1,284 open cases" |
| `oneLabel` | text | "Data Everywhere Unlocked for Agents" |
| `hist` | object | {"platform": "Databricks", "logo": "databricks", "label": "Historical analytics lakehouse"… |

Copy the full structure of `iqx.estate` from `assets/example-demo.json`, then replace every value with this organization's story.

## `onto`

The ontology studio: entity types, relationships, bindings to the data, rules, version 2 and one question walked through the graph.

**Where it shows:** Fabric IQ, From models to meaning.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "From models to meaning: the customer advocacy ontology" |
| `intro` | text | "Fabric IQ generates the ontology from the semantic models the teams already trust. Tables… |
| `rest` | number | 5 |
| `playIntro` | text | "Eight steps: from the semantic models people already trust, to an ontology every agent sh… |
| `models` | list of 2 | [{"id": "A", "name": "Advocacy Operations semantic model", "tables": [{"t": "Cases", "e": … |
| `entities` | list of 8 | [{"id": "cust", "label": "Customer", "x": 13, "y": 2, "key": "Member ID", "src": "snow", "… |
| `relations` | list of 7 | [{"from": "case", "to": "cust", "label": "opened by", "card": "Many cases to one customer"… |
| `metrics` | list of 4 | [{"e": "case", "n": "Days open"}, {"e": "case", "n": "Median days to resolve"}, {"e": "cla… |
| `sources` | list of 4 | [{"id": "snow", "logo": "snowflake", "name": "Snowflake", "mode": "mirror", "what": "Membe… |
| `rules` | list of 2 | [{"id": "r1", "lv": 5, "title": "Resolved", "text": "A case counts as resolved only when t… |
| `security` | object | {"title": "Row-level security", "text": "Advocates see only the cases and claims of the em… |
| `instance` | object | {"case": {"v": "ADV-26-30574", "s": "Open 16 days · 4 calls"}, "cust": {"v": "J. M., 52", … |
| `version` | object | {"short": "Four changes, learned from this case and curated by the advocacy leads and the … |
| `question` | object | {"ask": "Which open cases involve out-of-network anesthesia at an in-network facility?", "… |
| `steps` | list of 8 | [{"lv": 0, "light": ["models"], "title": "Start from the models people already trust", "ca… |

Copy the full structure of `iqx.onto` from `assets/example-demo.json`, then replace every value with this organization's story.

## `ontoEx`

A small ontology example (5 entity types, 4 relationships, one question and its answer) shown under Extended to agents through Fabric IQ.

**Where it shows:** Fabric IQ, Data Everywhere Unlocked for Agents banner.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Ontology example" |
| `sub` | text | "Customer advocacy, from the Advocacy Operations and Claims models" |
| `nodes` | list of 5 | [{"id": "cust", "l": "Customer", "x": 15, "y": 22, "src": "snowflake", "c": "#0F6CBD"}, {"… |
| `edges` | list of 4 | [{"a": "case", "b": "cust", "l": "opened by"}, {"a": "cust", "b": "plan", "l": "enrolled i… |
| `q` | text | "Which open cases have an out-of-network anesthesia claim at an in-network hospital?" |
| `a` | text | "15 cases · $52,300 billed to customers" |
| `path` | text | "Case → about → Claim → billed by → Provider" |
| `foot` | list of 3 | ["Row-level security: advocates see only their employer clients", "One copy in OneLake", "… |

## `ontoUse`

The ways in to the ontology (Foundry IQ knowledge source, Fabric IQ tool, MCP server, data agents, Copilot, Excel) and which agent uses which.

**Where it shows:** Fabric IQ, From models to meaning; Agent details.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "How the ontology is used" |
| `intro` | text | "One ontology, many ways in. Every path asks in business terms, with the person's own perm… |
| `rows` | list of 7 | [{"k": "foundry", "name": "Foundry IQ knowledge source", "via": "Knowledge source", "d": "… |

## `kgraph`

The Foundry IQ knowledge graph: entity types, nodes and cited edges, one question, its plan and cited answer, topics and the permission note.

**Where it shows:** Foundry IQ tab, Knowledge graph: rendered in 3D (auto-rotate, drag to turn, cited facts light up as the walk plays) with a Flat toggle. Write 6-10 entities and 5+ cited facts so the graph has depth. Topics show as a layer above the entities, each linked to the entities it covers; write `topicMap` so every topic names real entities.

| Field | Type | Example (fictional) |
|---|---|---|
| `headline` | text | "Facts connected across your documents." |
| `intro` | text | "As documents are indexed, Foundry IQ extracts the entities your ontology names and links … |
| `question` | text | "Where does a consent form not apply, and what does the customer owe for anesthesia at an … |
| `askedBy` | text | "Marisol Vance" |
| `w` | number | 760 |
| `h` | number | 270 |
| `bw` | number | 140 |
| `types` | list of 6 | [{"k": "proc", "l": "Procedure section", "c": "#7B5CD6"}, {"k": "rule", "l": "Federal rule… |
| `nodes` | list of 6 | [{"id": "play", "label": "Playbook AP-07 §2/Advocacy playbook", "type": "play", "x": 11.5,… |
| `edges` | list of 6 | [{"from": "cp", "to": "svc", "label": "pays at the in-network level", "cite": 1}, {"from":… |
| `plan` | list of 3 | ["Find the facts linked to anesthesia at an in-network hospital", "Follow each link to the… |
| `answer` | text | "**The in-network level applies.** CP-214 section 4.2 pays anesthesia at an in-network hos… |
| `cites` | list of 4 | ["CP-214 rev. 3 Aug 2026 · section 4.2", "eCFR · 45 CFR 149.420(b)", "Calderwick PPO plan … |
| `topics` | list of 5 | ["Surprise billing", "Notice and consent", "Cost sharing", "Call-backs", "Provider dispute… |
| `topicMap` | list of 3-6 | [{"n": "Surprise billing", "nodes": ["cp", "rule", "svc"]}, {"n": "Notice and consent", "nodes": ["form", "rule"]}, … — each topic names 1-4 entity ids from `nodes`; the engine derives one from `topics` when it is missing |
| `perm` | text | "Answered from the four documents Marisol can open. Facts from a provider contract library… |
| `playIntro` | text | "Follow one question across connected facts, every link cited (4 steps)." |
| `steps` | list of 4 | [{"title": "Your ontology names what to connect", "caption": "Foundry IQ used the Customer… |

## `kgHow`

How knowledge graphs work, with examples from this demo: keywords to topics and entities, the pipeline, plain language or GQL, topic graphs, when to use which, results and how to start.

**Where it shows:** Foundry IQ tab, under the knowledge graph.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "How knowledge graphs work in Foundry IQ" |
| `intro` | text | "Two more ways to represent the same documents, built while Foundry IQ indexes them: entit… |
| `spectrum` | object | {"title": "From keywords to topics and entities", "lo": "Lower cost, simpler questions", "… |
| `lanes` | object | {"title": "One question, three kinds of evidence", "q": "Which procedures and rules decide… |
| `pipeline` | object | {"title": "Entity graph: a managed pipeline", "steps": ["Parse the documents", "Understand… |
| `gql` | object | {"title": "Ask in plain language, or GQL for precise control", "nl": "Which sections of ou… |
| `topics` | object | {"title": "Topic graph: themes across the collection", "steps": ["Check the index", "Plan … |
| `when` | object | {"title": "When to use which", "ent": {"n": "Entity graph", "d": "Precise, connected answe… |
| `results` | object | {"title": "What the graphs changed in Microsoft's evaluations", "items": [{"v": "93.5%", "… · Only figures Microsoft published, attributed in `title` and `note`; leave it out when you cannot cite them. |
| `start` | object | {"title": "Get started", "cmd": "Show me what Foundry IQ graph can do.", "how": "Install t… |

## `webiq`

The Web IQ tab: what it provides, one public question walked step by step, the controls (scopes, modes), and where each agent uses it.

**Where it shows:** How it works, Web IQ tab (next to Foundry IQ). Required by the scorecard.

| Field | Type | Example (fictional) |
|---|---|---|
| `label` | text | "Web IQ · what is happening in the world" |
| `h3` | text | "Web IQ:" |
| `h3span` | text | "what is happening in the world, scoped and cited." |
| `lead` | text | "Fresh public context for agents." |
| `intro` | text | "Web IQ gives agents current, cited context from the public web: pages, news, images, vide… |
| `views` | list of 4 | [["answer", "How it answers"], ["provides", "What it provides"], ["used", "Where it's used… |
| `playIntro` | text | "Follow one question from the agent to cited evidence, in eight steps." |
| `ask` | object | {"agent": "rules", "who": "Benefit Rules Analyst", "kind": "Develops alternatives · Foundr… |
| `steps` | list of 8 | [{"title": "The agent needs the current federal rule", "light": ["q"], "anim": "", "captio… |
| `caps` | list of 9 | [{"k": "auto", "name": "Auto", "d": "One call understands the question, picks the sources … |
| `capsTitle` | text | "What Web IQ provides, and what it does in this case" |
| `controls` | list of 5 | [{"k": "phi", "t": "Public questions only", "d": "Web IQ is not covered by Microsoft's BAA… |
| `connect` | list of 4 | [{"k": "mcp", "t": "Web IQ MCP server", "d": "Web, news, browse, images, videos and places… |
| `perf` (keep a list; may be empty) | list of 4 | [{"v": "154 ms", "l": "P95 latency in Microsoft's published tests, about twice as fast as … · Speed or benchmark figures only as Microsoft published them, with the attribution in `l`. |
| `used` | object | {"title": "Where Web IQ works in this case", "rows": [{"who": "Benefit Rules Analyst", "lo… |
| `versus` | object | {"a": "Open web search, wired by hand", "aNote": "A common pattern, not a product", "b": "… |
| `concept` | text | "Conceptual view of a simulated experience. The question, scopes, passes and passages are … |
| `playground` (the builder writes it; leave it out) | object | **Test it in the Playground**, the fifth view (`try`; the builder adds it to `views`): one card per Web IQ vertical (Auto, Web, Videos, Browse, News, Images, Places) with a sample query written from this demo, the field it goes into in the Web IQ Playground, what to look for and who uses it, and the verticals each agent calls (shown in the agent blueprint). Auto takes `ask.question` up to its question mark; Web and Browse the asks of the `used.rows` entry with Auto Advanced or Browse; News the news agent's ask when it stands on its own, otherwise "Latest news on" the topic; Images and Videos the topic; Places the organization's public name; Browse reads `ask.browse.url`. To replace a query, set `playground.queries` (keys `auto`, `web`, `news`, `images`, `videos`, `places`, `browse`, `url`) in public words only: the organization's public name is fine, never a person's name, an ID, case details or an amount. |

Copy the full structure of `iqx.webiq` from `assets/example-demo.json`, then replace every value with this organization's story.

## `loop`

Continuous improvement: the stages (establish, identify, optimize, validate), the Foundry agent page with Insights, Optimize runs, Evaluation and Monitor.

**Where it shows:** How it works, Continuous improvement; press O. Required by the scorecard.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Continuous improvement" |
| `laneTitle` | text | "Continuous improvement · agents get better the longer they run" |
| `headline` | text | "Continuous improvement: agents that get better the longer they run" |
| `intro` | text | "Every run of the Case Resolution Planner leaves a trace. Foundry turns those traces and t… |
| `slug` | text | "case-resolution-planner" |
| `project` | text | "Contoso Health Plans · Complex Case Advocacy" |
| `version` | text | "6" |
| `nextVersion` | text | "7" |
| `startTab` | text | "insights" |
| `stages` | list of 4 | [{"k": "establish", "title": "Establish", "tag": "Decide what good looks like", "desc": "E… |
| `ladder` | list of 3 | [{"title": "Skills", "desc": "Lightweight, versioned lessons from past work and expert fee… |
| `signals` | list of 6 | ["Traces from every run", "Expert annotations", "User feedback", "Insights on recurring pr… |
| `control` | list of 4 | ["Nothing changes in production until you promote it", "Statistical tests show whether a d… |
| `playIntro` | text | "Follow one improvement round for the Case Resolution Planner, from the leads' feedback to… |
| `steps` | list of 5 | [{"k": "establish", "title": "Establish what good looks like", "light": ["establish", "rub… |
| `captions` | object | {"traces": ["Establish · traces and annotations.", "Every run leaves a trace. Advocacy lea… |
| `traces` | object | {"rows": [{"id": "tr_9c41e7", "req": "Plan for ADV-26-28811 · post-care claim, call-back a… |
| `evaluation` | object | {"evaluators": [{"id": "multi_iq_grounding", "name": "Multi-IQ grounding", "kind": "Rubric… |
| `insights` | object | {"trend": [38, 41, 44, 40, 47, 52, 49, 45, 51, 55, 48, 53, 57, 50, 46, 54, 58, 52, 49, 56,… |
| `runs` | list of 2 | [{"id": "opt_1e9a70db9c8642e8a5b5d1ef", "strategy": "Reduce cost", "source": "Schedule", "… |
| `newRun` | object | {"id": "opt_933ec0c3fd8b468f9c6c6c785", "strategy": "Improve quality", "source": "Manual",… |
| `monitor` | object | {"significance": "The difference is real: 0.91 against 0.76 on the 180 golden cases is sig… |
| `details` | object | {"facts": [["Agent", "Case Resolution Planner"], ["Type", "Foundry prompt agent"], ["Model… |

Copy the full structure of `iqx.loop` from `assets/example-demo.json`, then replace every value with this organization's story.

## `rubrics`

Rubric evaluators: dimensions with a description and a weight from 1 to 10, scored 1 to 5 by an LLM judge; one featured quality rubric plus pass or fail rubrics.

**Where it shows:** Continuous improvement and the Foundry Evaluation page; editable on screen.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Rubric evaluators" |
| `sub` | text | "What good looks like for the Case Resolution Planner, as weighted dimensions an LLM judge… |
| `how` | text | "Each dimension is rated 1 to 5 and the overall score is the weighted average, normalized … |
| `boolNote` | text | "Pass/fail rubrics check each item; they have no weights. Pair them with quality rubrics i… |
| `items` | list of 5 | [{"type": "Rubric-based", "level": "Turn", "range": "0 to 1", "dimRange": "1 to 5", "judge… · `judge` is a model family ("OpenAI", "Anthropic", "Microsoft MAI"), never a version; the builder maps versions to the family. |

## `harness`

Where each agent runs (local, Foundry hosted, managed) and how it reaches the ontology.

**Where it shows:** Agent details, harness and models.

| Field | Type | Example (fictional) |
|---|---|---|
| `where` | list of 4 | [{"k": "local", "l": "Local development", "desc": "Build and test on a laptop or dev box"}… |
| `whereDefault` | text | "managed" |
| `whereNote` | text | "Same code, toolboxes and identity wherever it runs. Foundry hosted agents build in isolat… |
| `promptWhere` | text | "Microsoft Foundry runs prompt agents for you. There is nothing to host." |
| `studioWhere` | text | "Copilot Studio runs it for the business team that builds and owns it. There is nothing to host." |
| `copilotHarness` | text | "Or choose the Microsoft Copilot harness: Microsoft runs the agent loop and the sandbox, a… |
| `access` | object | {"label": "Reaches the ontology through", "options": [{"k": "ks", "l": "Foundry IQ knowled… |

## `receipt`

Action receipts: each action, the agent, the policy checked, the verdict and its receipt ID, plus the admin ceiling.

**Where it shows:** The operations console after the decision.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Action receipts" |
| `sub` | text | "Each action was checked against policy outside the model before it ran, and left a receip… |
| `rows` | list of 4 | [{"action": "Adjust claim ••••7731 to the in-network level", "agent": "Claim Adjustment Ag… · Each row: `action`, `agent`, `policy`, `verdict` (`"allowed"` or `"blocked"`; `deny`/`denied` also read as blocked), `note`, `id` (the receipt ID). |
| `ceiling` | text | "The admin ceiling for every agent: read, create and update are allowed, delete is not. An… |

## `ask`

One clarifying question an agent asks during the run, with options and the default.

**Where it shows:** The operations console while the agents work.

| Field | Type | Example (fictional) |
|---|---|---|
| `agent` | text | "liaison" |
| `question` | text | "Jordan Mitchell asked for paper letters last time. Send the written confirmation to the s… |
| `options` | list of 2 | ["Secure inbox and post", "Secure inbox only"] |
| `default` | text | "Secure inbox and post" |
| `after` | text | "The Advocate Liaison drafted it that way and kept working on the provider notice." |
| `hint` | text | "It keeps drafting the provider notice while it waits." |

## `listen`

The event that starts the run (a reply arriving, a file changing).

**Where it shows:** The operations console header.

| Field | Type | Example (fictional) |
|---|---|---|
| `title` | text | "Started by an event, not a request" |
| `iq` | text | "work" |
| `text` | text | "08:42 · A new reply arrived in the Adatum billing office thread. Case Watch listens to th… |

## `a365` (optional)

Microsoft Agent 365 in detail, on the Microsoft IQ tab (a collapsed registry, Agent Map, the four pillars and the policy template, all derived from the agents, toolboxes, channels and labels).

| Field | Type | Example (fictional) |
|---|---|---|
| `owner` | text | "Complex Case Advocacy" — the team named as owner of every agent; defaults to the team in `meta.persona.role` |

## `voice`

Voice extras: the phone and website lines and the agent setup rows.

**Where it shows:** Voice agent experience.

| Field | Type | Example (fictional) |
|---|---|---|
| `lines` | object | {"phone": "Inbound calls through Teams Phone or your contact center. The same agent answer… |
| `setup` | list of 3 | [{"k": "Knowledge", "v": "Foundry IQ knowledge base claims-advocacy-kb: published policy a… |

### Shapes the examples shorten

- `estate.models[].reports`: a list of `{ "n": report name, "k": "Report" | "Dashboard" }`.
- `kgHow.pipeline.onto.opts`: a list of `{ "ico", "n", "d" }` (icon key, name, one-line description).
- `rubrics.items[].scoring`: `"boolean"` for pass-or-fail checks (with `checks`), otherwise left out for 1-5 dimensions (with `dims`).
- `loop.version` and `loop.nextVersion`: the agent's current and next version numbers; the rubric, the improvement view and the optimizer all use them.
- `webiq.ask`: every list the view draws (`kept`, `tools`, `types`, `passes`, `evidence`, `scope.include`, `scope.out`, `answer.parts`) and `browse`; copy the whole object from `assets/example-demo.json`, then replace every value. The builder fails when one is missing.
- `onto`: every list the ontology studio reads (`models` with `tables`, `entities`, `relations`, `metrics`, `sources`, `rules`, `steps`); the builder fills empty lists, and warns when a model has no tables.

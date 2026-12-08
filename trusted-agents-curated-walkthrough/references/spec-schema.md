# Spec schema (curated walkthrough)

`tacw_curate.py --spec-from-brief` writes a complete `spec.json`. Edit values, keep shapes. `references/example-spec-contoso-health.json` shows every field filled in. `tacw_render.py spec.json --check` validates without writing files.

On-screen text is short: titles under about 90 characters, captions and step labels under about 70, chat turns a few sentences. Talk tracks (`say`) are conversational and can mark builds with `[Click n]`. The voice-over (Ava or Andrew) reads them aloud, one segment per click build (coaching lines are left out), and the speaker coach shows them as a teleprompter, so write full sentences that sound right spoken.

## meta

| Field | Shape | Notes |
|---|---|---|
| `customer`, `slug` | string | Required. `slug` names every output file. |
| `customerShort` | string | The short name (Woodgrove, WWI). On a named account it replaces the Master deck's Contoso framing ("Prepared for ..."); no Contoso may remain anywhere. |
| `useCase` | `{id, title, decision, item, request, domain, mode, prohibited[], signOff, pack, packFits, offTopic[], endorsement}` | The use case the seller approved, written by `tacw_curate.py` from the brief's `selectedUseCase` (and `answers.json`). Kept out of both pages. The render fails if `story.question`, `story.decision.request` or the Act 2 ask stop being about `item`, if any `offTopic` word (the story the use case replaced) is on screen, or if `mode` is `draft` and a scene still writes. Change it only when the seller approves a different use case. |
| `appTitle`, `appSubtitle`, `useCaseTitle`, `industry` | string | Header text. |
| `simulationNote` | string | Footer: fictional people and sample data. |
| `brand` | `{b1, b2, b3, b1t, logo?}` | Accent colors of the frame. |
| `persona`, `secondPersona` | `{name, role, initials, kind, team}` | The person who owns the decision, and a second viewer with a narrower role. |
| `cast` | list of `{key, kind, name, role, initials, team}` | `kind`: user, second, builder, data, security, quality, sponsor, admin. `team`: Business, Engineering, Data, Security, Quality & Risk, Executive. Shown as tags on every chip. |
| `agent` | `{name, short, id, initials, builtOn, purpose}` | `short` names what it does in 24 characters or fewer, never a filler word ("As Agent" fails the render). Avoid initials that read like a status word. |
| `week` | `{days, start}` | The weekday timeline. |
| `runSeconds` | int | Agent run duration (default 44). Multi-step runs under 15 seconds are flagged. |

## story

`title`, `subtitle`, `question`, `oneBreath`; `hero {label, before, after, goal, why}`; `meet` (person, systems, held-back, goal); `decision {label, request, steps[], line}`; `timeline[]`; `acts[]` (seven, in Ignite vNext order), each with `n, title, question, promise, day, time, caption {before, now}, before {title, text, cost}, now {label, value}, proof {value, label}, trust[] {key, plain, tech}, behind[] {label, plain, text}, exec {headline, support, before, proof}, techAnswer`; `toolbox`, `guards[]`, `nearMiss`, `dataPath`, `knowledge`, `ontology`, `quality {owner, testSet, attacks, criteria[]}`, `build`, `retrieval`, `after {headline, day, time, outcomes[] {label, before, after, note}, costPerOutcome, answers[5], line}`, `horizon`, `close`.

Trust keys: identity, access, context, tools, proof, guardrails, lifecycle, oversight (proof is filled in Act 3, guardrails in Act 4).

## experience (the product chrome per act)

`mode: "copilot-chat"`, `appName: "Microsoft 365 Copilot"`, `threads[]`, `acts {"1".."7": {panes[]}}`. A pane: `{key: main|alt1|alt2, label, surface, persona, threadId?, turns[]}`. Surfaces: `copilot` (Microsoft 365 Copilot), `teams`, `admin` (Foundry portal, Agent 365), `github`, `device` (Intune), `behind` (behind the answer). A turn: `{beat, who: user|agent|event, time, text, textTech?, working[]?, tools[]?, run?, cards?}`. `beat` decides which click shows it.

## demo

`kpis[]`, `toolbox {name, endpoint, tools[] {name, source, access, runsAs, approval}}`, `rubric {criteria[], baseline, optimized, threshold}`, `nearMiss`, `registry` (Agent 365), `optimize`, `finops`, `identityScene`, `charter`, `anatomy[]`, `runtime`.

## fabric (Fabric and Power BI surfaces)

- `workspace`: the Fabric workspace name.
- `model`: `{name, endorsement, sensitivity, owner, mode, refreshed, modeNote, tables[] {name, kind: fact|dim, cols[], source, join}, relationships[] [from, to, "*:1"], measures[] {name, dax, format, table, key}, rls[] {role, filter}, viewAs[] {name, kpis[], note}}`. Up to five tables; one `kind: "fact"`. `viewAs[i].kpis` line up with `report.kpis`. `endorsement` is `Certified` or `Promoted` only when the brief says the customer's own model is (`walkthrough.powerBiModels[].endorsement`); otherwise leave it empty and the scenes show a **Sample data** badge. The render fails on "certified" model wording without it.
- `report`: `{name, pages[], slicer, kpis[] {name, note}, options[] {name, short, all, kpis[], trend[]}, barTitle, barKpi, trendTitle, trendLabels[], goal}`. The first option is the "all" view; the rest are slicer values.
- `ontology`: `{name, entities[] {name, table}, relationships[] [from, verb, to], rule {name, text, logic, uses[], result}, bindings[] {entity, source, via}}`. Up to six entities; the first is the hub.
- `onelake`: `{items[] {name, kind: mirrored-catalog|mirrored-db|shortcut|lakehouse|warehouse|model, source, detail, state}, consumers[], noCopy, noCopyNote, security, securityNote}`. A mirrored database is a replica: never call it zero copy.
- `dataAgent`: `{name, sources[], instructions, ask, answer, value, measure, dax, copilot {ask, answer, chart {title, values[], labels[]}}}`. The same governed number appears in the data agent and in Microsoft 365 Copilot.

## plugin (the Business Plugin)

`{name, orgIq, owner, version, summary, iqs[] {key: work|fabric|foundry|web, name, detail}, skills[] {name, what}, approval, toolboxes[] {name, scope, badge, tools[] {name, kind: know|act, access?}}, usedIn[]}`. The Foundry Toolboxes sit inside the plugin as its tools.

## rewire (Toolbox Before and After)

`{teams[], agentsPerTeam, tools[], beforeTitle, afterTitle, issues[]?, gains[]?}`. The scene opens on Before; Play auto-advances.

## walkthrough

- `label`: the presenter badge.
- `scenes[]`: each `{id, preset, section, chapter, act?, title, secs, caption, say, kp[], dq[], ifAsked[] {q, a}, tip?, focus?, why?, steps[]?, stepNotes[] {biz, tech}?, before {title, cost}?, now {headline, value}?, p {biz, tech}?, slide? (master), tab? (deepdive), transition?}`.
- `runs`: `{biz, tech, exec, focus}` lists of scene ids. `biz` is the storyboard order.
- `focus`: `{sections {opening..close: focus|include|brief|skip}, focusAreas[], focusNames[], minutes {section: n}, budget, audience}`. Drives the Focus badges, the section budgets in Presenter View and the Organize Run presets.
- `narrative`: `{key, name, lead}` (Databricks lead, Fabric lead or dual).

### Scene presets

| Preset | What it shows |
|---|---|
| `master` | A Master deck slide (`slide` = index), full fidelity with its click builds. |
| `act`, `act-exec` | The act in the product (story frame, Before and Now, trust panel) or its short executive version. |
| `meet`, `team`, `decision`, `landscape` | Opening scenes: the customer, the six teams with function tags, the one decision, the agent landscape. |
| `fabric-report`, `fabric-model`, `fabric-ontology`, `onelake`, `fabric-agent` | Power BI report, semantic model with DAX and View as, Fabric IQ ontology, OneLake catalog, Fabric data agent with Microsoft 365 Copilot. |
| `bplugin`, `foundry-toolbox`, `rewire`, `toolbox`, `iq`, `retrieval`, `datapath` | Business Plugin window, Foundry Toolbox page, Before and After rewiring, the five gates, Microsoft IQ, retrieval, data path. |
| `quality`, `deepdive`, `profile`, `optimizer`, `runtime`, `finops`, `build3d` | Evaluations, deep dives (`tab` 1 to 7), trust profile, optimizer, run-time governance, Agent FinOps, 3D platform. |
| `after`, `close`, `horizon` | Friday's outcome, how we start, the agent horizon. |

## curation

`{excludeVendors[], platforms[], pack, dataPlatform}`. `excludeVendors` merges the brief's exclusions with the vendor names in the seller's `avoid` list. A platform vendor (Databricks, Snowflake, AWS, Google Cloud, Oracle, SAP, Salesforce, ServiceNow) that is excluded, or missing from `platforms`, is kept out: its logos, pills and labels leave the Master slides (the row closes up), its list items leave the slide text, the kit text, the Learn drawer and the talk tracks, and a Master slide that still names it stays out of the Organize Run library. A slide in the run that still names it fails the render with its number: drop it in `answers.json` or pick another.

# Scenario-driven IQ experience contract

This contract is mandatory for every run of both editions. The packaged engine (`engine.js`, with its styles and the page shell in `iqx-data.json`), the builder and its completeness gate implement it; never replace the engine with hand-authored HTML. Seller and customer editions ship the same engine, so their demos are the same experience.

## One experience for every run

Whichever model runs the skill, for whichever organization, the demo is the same complete experience; only the brand, the logo and the scenario change.

1. **Brand, then scaffold.** `python3 assets/brand_kit.py --url <home page> --name "<name>" --out <folder>/brand` reads the organization's palette and public logo; then `python3 assets/scaffold.py --customer "<name>" --app "<app>" --use-case "<use case>" --persona "<Name>|<Role>" --brand-kit <folder>/brand --out <folder>` copies the complete reference example, applies the identity, palette, logo and today's date, and writes `REWRITE.md` with the order to rewrite each section.
2. **Rewrite, never delete.** Every section, channel and view is required. A hard section gets a simpler version that still passes, never removal.
3. **The scorecard decides.** `build_demo.py` prints an 11-line scorecard on every run and writes the demo only when every line is PASS (`--draft` writes a review copy):

| Line | What it checks |
|---|---|
| Brand and logo | `#RRGGBB` primary, primaryDark and accent that are the organization's own (never the reference example's); 1-3 initials; white-on-primary contrast of 3:1 or more; `brand.logo` data URI under 300 KB (a warning when missing) |
| Operations console | 4 KPIs, 3 or 4 alerts, 10-12 records that each tell a different story, at least 4 columns, filters |
| Agents and replay | 2-10 agents sized to the process; at least one Foundry agent (prompt or hosted) and at least one Copilot Studio agent; `orchestration` with its `pattern` and `patternWhy` (and `segments` for a combined design), guardrail, approve/revise/reject, execute and monitor, findings for every agent |
| Sources and record chat | at least 8 sources across at least 3 IQs, at least 3 chat prompts |
| How it works · Microsoft IQ and agents together | 2 toolboxes, 5 architecture and 5 workflow steps, every agent in the workflow, 3 business plugins, the plugin's guidance, skills, tools, sources and approvals, receipts, `listen` and `ask` |
| How it works · Fabric IQ | the landscape (3 dashboards, 2+ semantic models), the move with 6+ steps, the ontology evolution (6+ steps from 2 models), `ontoEx`, `ontoUse` |
| How it works · Foundry IQ | 4-6 knowledge sources including one MCP Server source, low or medium effort with MCP, 3+ `queryExamples`, `compare`, `kgraph` (6+ entities, 5+ facts, 3+ steps, 3+ topics; every `topicMap` topic names 1-4 real entities), `kgHow` |
| How it works · Web IQ, agent details, improvement | Web IQ call (6+ steps), harness, improvement loop (4 stages, 4+ steps), 3+ rubric evaluators |
| Experiences | all five, always built (console, Microsoft Copilot, Teams, website, voice), the featured ones first in `experiences.include` and the opening one in `experiences.lead`; Copilot 3+ turns opening with the Power BI data question and one Cowork turn; Teams 2+ threads with a meeting; website 2+ turns; voice 10+ lines and setup |
| Impact, optimizer and guided tour | value model, before (5+) and after (4+) steps, 3+ optimizer candidates (each with numeric `score`, `cost`, `latency` and `perSuccess`, one winner), 12+ tour stops |
| Content quality | no placeholders; at most 12 on-screen hedges ("synthetic", "illustrative", ...); no reference-example content or "Contoso" left (its persona's first name too, as in "Good afternoon, Marisol", unless the demo has its own person of that name), and no more than 30% of the story text (40% of the scenario, workflow or impact) and 50% of the Microsoft IQ views written for the organization (`iqx.plugin`, `onto`, `ontoEx`, `kgraph`, `receipt`, `ask`, `listen`) shared word for word with the reference example; every field keeps the reference example's shape (an object stays an object, a list a list, a value a value). The guide builders apply the same test to the guide's own sections (customer edition: background, script, after, brief; seller edition: A and D): a warning above 45% shared with the example guide, a stop above 60% |

4. **One visible label.** The header badge says *Simulated experience · illustrative data*. Write specific, realistic fictional content without hedging every card.
5. **Brand and logo.** Every organization gets its own scheme. `brand_kit.py` reads the public site's theme colors, design tokens and the logo's own colors and proposes a palette: primary (white text keeps 3:1 or more), primaryDark (a deeper brand shade) and accent (a second brand color; the engine picks dark or white text on it automatically). It fetches the organization's own public logo (the site's logo, its metadata logo or site icon, or its Wikipedia infobox logo), strips scripts and external references from SVGs, and the engine shows it in the header, the experiences and both guides, wide or square. Review both against the site; rerun with `--logo-url` if the logo shows artifacts. Never invent, redraw or alter a logo; without a usable one the monogram shows. For anything shared outside, prefer an approved file from the organization's brand team.

## Replay pace, the first screen and credits

- **Pace:** 1× is presenting pace: each agent output arrives about two seconds after the last (longer work takes a little longer), and the run reaches the human decision in well under a minute. 2× and 4× speed every replay up (the run, Microsoft Copilot, Teams, the website) and apply immediately, even mid-run. **Skip replay** finishes the current step at once.
- **Honest time:** the run clock adds up the agents' work; when the pattern runs agents in parallel (concurrent, manager, Magentic) it also shows the end-to-end time, so a team of readers working at once shows its real saving; a group chat's turns add up. Optimizer latency reads in minutes once it passes 90 seconds.
- **Agents ready:** the scenario record on the first screen carries a highlighted *N agents ready* pill, and the preview shows the agents ready above the launch control.
- **No credit lines on outputs:** no demo, Demo Guide, saved blueprint or Seller Prep Guide carries a "Built by" credit line. The demo ends with a footer note that the experience is simulated with illustrative data. Only the Seller Prep Guide has feedback: a collapsed section in the guide's own style, addressed to the Americas AI & Data Global Black Belt team, with Johanson Sandrasagra as the point of contact the form sends to.

## Team design: decide the team before anything else

Start from the outcome, current process, evidence, tools, permissions and human decisions. Start with one role; split only for independent permissions, materially different expertise/context, specialized evaluation, reusable responsibility or useful concurrency. Merge thin roles. Two to ten agents are valid; there is no quota and no default, and the reference example's five agents are never a starting point. A deterministic router, a tracker and a person are not agents.

**Platform mix.** Every team has at least one Foundry agent (prompt or hosted) and at least one **Copilot Studio agent**: the low-code agent a business team builds and owns in Copilot Studio, working in the same flow as the Foundry agents, so the audience sees makers take part. Never describe it as built on the Foundry agents; it is simply a Copilot Studio agent. This minimum is fixed in every demo; the process decides everything else: how many agents, which job the Copilot Studio agent does (give it one a business team owns and keeps current, such as the coordinator or the desk people use in Teams and Copilot, never a filler role), and where hosted agents fit. One or two Copilot Studio agents fit most teams (the builder warns above two). Use hosted agents only where the job needs code, state, long-running work or custom protocols.

Keep one stable `id` per agent throughout the roster, workflow, knowledge-base sharing, optimizer, channel steps and guide. `stage` is a **primary replay phase**, not an agent boundary. Valid phases remain `investigates`, `alternatives`, `coordinates`, `executes`, `monitors`. Any phase can have zero, one or multiple agents; empty phases are hidden in the replay. A case-system tracker does not require a monitoring agent; the approval may return to the agent that coordinated.

### Choose the orchestration pattern from how the work flows

| `pattern` | Use it when | What the replay shows |
|---|---|---|
| `sequential` | each step needs the one before it | one agent after another |
| `concurrent` | independent specialists read different sources at the same time and one agent joins the results | the ready agents run in parallel; the run clock adds the end-to-end time |
| `handoff` | ownership moves to the next specialist, with the case and its context | one agent after another, each handing over |
| `group-chat` | several agents must argue or refine the options together before anyone decides | the agents take turns in one shared thread: rounds, the speaker highlighted, the agreed outcome |
| `magentic` | open-ended work: a manager keeps a task ledger, sends specialists out together and re-plans with what they find | the task ledger above the stream (`ledger`), the specialists in parallel, the Magentic manager badge |
| `manager` | a manager agent sends specialists out and decides what goes back to the person | the specialists in parallel, the manager badge |
| `combined` | different parts of the work need different patterns | `segments`, one banner per part in the replay |

These are the Microsoft Agent Framework orchestrations (sequential, concurrent, handoff, group chat, Magentic); `manager` is a concurrent fan-out led by a coordinating agent. Whatever the pattern, approval-gated work (`executes`, `monitors`) runs one agent at a time, so a parallel read followed by approved work in order is plain `concurrent`, not `combined`. Use `combined` only when the work before the decision has parts with different patterns, for example specialists reading at the same time and then reviewers arguing in a group chat.

`scenario.orchestration`:

```json
{
  "pattern": "combined",
  "patternWhy": "Two evidence specialists read different systems at the same time; the two reviewers must argue the options out before anyone decides; the approved work then runs in order.",
  "segments": [
    {"pattern": "concurrent", "agents": ["intake", "evidence"], "why": "Different sources, no dependency between them."},
    {"pattern": "group-chat", "agents": ["clinical-review", "access-review"], "why": "The options need both views in one thread."},
    {"pattern": "sequential", "agents": ["follow-up", "watch"], "why": "Approved changes run one after another."}
  ],
  "coordinator": "access-review",
  "rationale": "Separate source owners and read permissions justify two evidence specialists; two reviewers keep clinical and access concerns visible.",
  "alternatives": "A single role would mix permissions; extra roles would only rename tasks.",
  "aggregation": "Join required evidence by case and revision; preserve conflicting references.",
  "failurePolicy": "Stop the affected branch and flag incomplete evidence for the human.",
  "maxTurns": 20,
  "maxToolCalls": 40,
  "timeoutSeconds": 120
}
```

- `patternWhy` (required): why this pattern improves this process, in one or two sentences. It shows on *Why N agents*, the team panel, the blueprint and both guides.
- `segments` (required for `combined`, optional otherwise): each part `{pattern, agents, why}`; at least two parts; every agent in exactly one part; a `group-chat` part has at least two agents in the same replay phase that do not depend on each other.
- `ledger` (for `magentic`): two to four short lines: what is known, the plan, when to re-plan.
- The coordinator ID must exist. Budgets are **proposed production constraints**, not token usage measured by HTML.
- **A group chat in the workflow graph:** add one node `{"id": "...", "kind": "group", "label": "...", "sub": "..."}` in the column before its members, a `chat` edge from it to each member, and handoff edges from whatever feeds the chat into that node. What the chat agrees flows on from its members.

Each agent adds `dependsOn: ["other-id"]` and:

```json
{
  "contract": {
    "inputs": ["Authorized case context and current revision"],
    "outputs": ["EvidencePacket {caseId, revision, facts[], sourceRefs[], gaps[], status}"],
    "instructions": ["Compare the approved document version; abstain if it is missing."],
    "failure": ["Stop on access denial, conflicting evidence, timeout or budget exhaustion."],
    "tests": ["Cited result matches the fixture", "Restricted evidence is withheld"]
  }
}
```

All five contract lists are nonempty. Write domain-specific instructions, typed payloads and measurable tests. Dependencies must exist, be acyclic and not point forward across replay phases or the human gate. Ready independent agents in the same phase run together in the replay when their pattern is parallel; a group chat's members take turns; consequential writes and monitoring run serially.

**Inside each agent.** Agent details shows a card per agent; each opens what it receives (`contract.inputs`), its core (model, runtime and framework, context, toolboxes and tools) and what it returns (`contract.outputs`), a sample input and output built from the record, `workProduct`, `findings` and `handoff`, *Why this model* (`modelWhy`), *Why this runtime* (`runtimeWhy`), *Why this framework* (`frameworkWhy` for hosted agents), what happens when something goes wrong and how it is tested. Write typed payloads and specific reasons, never generic ones.

**Before and after: the organization's own process.** `impact.beforeAfter.today` lists today's real steps (who, systems, hands-on minutes and elapsed time); `impact.beforeAfter.agents` lists the same work with agents. Derive both from the process the user described or the public evidence; never keep the reference example's lanes or its eight-to-eight shape. When agents work at the same time, put them in one step with `agents: [ids]` so their elapsed time is not added up; set `span` to what the times cover (for example "from the referral arriving to a booked appointment"). Exactly one step is the human decision.

The human gate remains explicit even if no agent's primary phase is `coordinates`. Approve/revise/reject must work; revision invalidates earlier approval and rejection writes nothing.

## Foundry IQ: from traditional RAG to agentic retrieval

The Foundry IQ tab opens on **From RAG to Foundry IQ**, built from the scenario's own sources: traditional RAG (documents copied, chunked and embedded into one index; top-k chunks; one answer), then *more sources, more burden* (every new system adds a connector, an index and a tool the agent must choose), then Foundry IQ (one knowledge base, a query plan, sources searched as the caller, a cited and trimmed answer). An eight-step replay walks the evolution. Explain that well-engineered RAG can enforce access and provide citations; the contrast's oversharing example deliberately omits those controls.

**MCP Server knowledge source.** Include the organization's own internal system (case management, scheduling, service history) as `kind: "mcp"`. It queries live data at retrieval time with no ingestion pipeline. It needs `low` or `medium` reasoning effort (not `minimal`) and does not support `alwaysQuerySource`. It uses a preview API version; the demo shows the request without status tags.

Supply **at least three** `foundryIQ.queryExamples`: a simple lookup, missing or conflicting evidence, and a restricted caller.

```json
{
  "id": "missing-evidence",
  "question": "Which approved document is missing from this request?",
  "effort": "low",
  "caller": "Authorized process reviewer",
  "scope": "Request REF-001; business scope is not authorization",
  "subqueries": ["Find the applicable checklist version", "Find missing required fields"],
  "sourceIndexes": [1, 2],
  "expected": "Cite the checklist [1], identify the missing field [2], and abstain from deciding the case.",
  "denied": "Show only the general checklist; withhold restricted request details."
}
```

One-based source indexes refer to `foundryIQ.sources`. *How it answers* shows **How the query is built** for each example: planned subqueries, the sources reached (MCP marked), the cited answer, what a restricted caller sees and a collapsed retrieve request with the scenario's values highlighted (`messages` for low/medium, `intents` for minimal, extractive output). Source plans are illustrative; do not claim every source always runs, and do not treat business filters as access controls.

*How it answers* opens with **Watch it answer**: the question is sent to the knowledge base with the retrieve action, the plan splits it into one subquery per source, every source is searched in parallel as the caller (each answers in turn), the passages are merged and reranked, the cited answer appears citation by citation, and the bar *Only what this person may see* closes it. It plays once when the view first opens (not under reduced motion or a running tour), can be replayed, and stops when the step replay starts.

The **Knowledge graph** view renders `iqx.kgraph` in 3D (rotate, drag, depth, cited edges lighting as the walk plays) with a Flat toggle and a reduced-motion fallback. It tells **entities** (specific things the ontology names, linked by cited facts) from **topics** (themes found across the collection): topics float in a layer above the entities with dashed links to the entities they cover, in 3D and in the flat view, with an *Entities and topics in this graph* card, a legend and a *Both · Entities · Topics* switch. Picking a topic lights the entities it covers. Supply `iqx.kgraph.topicMap` — 3 to 6 topics, each `{"n": name, "nodes": [1-4 entity ids]}` — so every topic names real entities; without it the engine derives a mapping from `topics`, and the scorecard needs at least 3 topics either way.

## Fabric IQ: value today, then Data Everywhere Unlocked for Agents

The current landscape leads with **Value you have today**: with Microsoft 365 Copilot, people already ask data questions of the Power BI semantic models they trust, with row-level and object-level security and sensitivity labels respected, and Foundry agents can use the same models through the Fabric IQ MCP server. Keep it positive and specific. The next stage is **Data Everywhere Unlocked for Agents**: the same data in OneLake, one copy for every engine, then the ontology. Builders and the engine rename older titles ("Bring data anywhere", "Ready for agents") automatically; write the new name in data and guides.

## Web IQ: test it in the Web IQ Playground

The Web IQ tab ends with **Test it in the Playground**: one card per Web IQ vertical (Auto first, then Web, Videos, Browse, News, Images and Places, in the Playground's own order), each with the portal's description quoted, the field it goes into, a sample query with **Copy**, what to look for and where the demo uses it, under **Open the Web IQ Playground** (a new tab) and Microsoft's own sentence on Auto and the individual APIs, linked. The builder writes every query from the demo (`iqx.webiq.playground`; see `references/data-schema.md`), the same on every model, in public words only; Browse appears when the demo names the page it reads. The agent blueprint shows the verticals each Web IQ agent calls, the Demo Guide repeats the queries in Section 7 and the Seller Prep Guide in section E, with the access check, and the Web IQ Playground and the Web IQ page lead the tab's Learn list. A link out only: the demo never calls Web IQ, and no screen states an access or release state, or a price, for Web IQ.

## Runtime and developer tooling

Explain runtime, framework/harness, model and tooling separately. *Agent details* shows **Runtime choices in Microsoft Foundry** with where each is used in this demo:

- Prompt agent: managed instructions/model/tools.
- Hosted agent: customer code/framework (Agent Framework, LangGraph, Copilot SDK, others) in Foundry-managed containers. A team's orchestration is a Microsoft Agent Framework workflow deployed as a hosted agent; from 1 December 2026 Foundry no longer supports its visual workflow designer.
- Copilot Studio: makers extend trusted Foundry agents.
- Voice: real-time voice orchestration; verify channel/model support.
- Your own app: the Responses API from application-owned hosting.
- **Foundry Dev Pack**: Foundry CLI, the Microsoft Foundry skill and editor integrations; developer tooling, not a runtime.

The demo's executable roster supports `prompt`, `hosted` and `copilot-studio`. Do not insert unsupported enum values. Toolboxes centralize tools, versions, credentials and governance; the runtime must enforce approval.

**Where to run these agents** is one collapsed section on *Agent details* that holds the runtime choices above and the hosting comparison below, with the scenario's runtime mix in its header.

**Where it runs** (`iqx.hosting`, filled from the defaults): inside *Where to run these agents*, a side-by-side comparison of where an agent can run (your laptop or dev box, Azure Container Apps, your own AKS, Foundry hosted on your AKS, Foundry hosted) against what each place gives you built in, what you wire up and what is not there (identity, a sandbox per session, network and egress, guardrails, evaluations and tracing, publishing to Teams and Microsoft 365). It carries no release status: a *Check availability* note and Learn chips for every column and row.

**Get started** (`iqx.agenticLoop`, filled by the builder): a collapsed section on *Agent details* that walks the organization's own team through building and deploying this team in their Azure subscription with the Foundry Agentic Loop plugin for GitHub Copilot (install it from the Copilot app's Customize, Plugins, or `copilot plugin install foundry-agentic-loop@awesome-copilot`; ask Copilot to *open the agentic loop*), the Foundry Dev Pack, the two modes (Rapid from an existing Foundry project; spec-driven development: Specify, Implement, Verify, Deploy with azd) and two prompts written from the demo's agents, with Copy. It says what the plugin builds: hosted agents by default, prompt agents where the prompt names them, each hosted agent in the framework the demo names, and the team's orchestration as a Microsoft Agent Framework workflow on a hosted agent; it can't build Copilot Studio agents, so for each one it builds the Foundry agent that holds the logic and writes a handoff for the makers. Both modes create billable resources, and agents that call Work IQ through its API or MCP server are billed in Copilot Credits; the section says how to tear them down (`azd down --purge`) and asks for approval before every billable change. The customer Demo Guide repeats it in Section 8 with more detail.

## Learn by topic, and one export across every tab

Every How it works tab ends with a **Learn more** section, **collapsed on every load** (a reader who opens it on a tab keeps it open there until the page reloads): the Microsoft Learn and developer resources for that tab, grouped into the Learn topics in `iqx-data.json` (Training and certification, Foundry IQ and knowledge, Web IQ, Evaluation and continuous improvement, Trust, security and governance, Fabric IQ, OneLake and Power BI, Multi-agent orchestration, Tools, toolboxes and MCP, Microsoft IQ and Work IQ, Build and deploy, Agents, runtimes and hosting, Models), with topic filters, a checkbox per topic and per resource, and *Referenced on this tab* chips (from `learn-catalog.json`).

**One export** (the *Export* button in the How it works header, or E) gathers what the reader adds from three kinds of content: the agent blueprint (with any edits), the references in this demo (`sources`) and the Learn resources across the tabs, grouped by topic. **It starts empty on every load (Export 0)**: readers add a resource, a topic, the references or the blueprint, on the tab or in the export itself, and clicking a referenced term on any tab adds it. The export copies as rich text and plain text, drafts an email (a short mailto with the full export on the clipboard when it is long), and downloads as HTML or Markdown; these actions are unavailable while it is empty. Its choices are never stored: a reload starts with an empty export again.

Both guides carry the same resources in the same topics, as category cards with search, select or clear per category and per page, all selected by default.

- **Seller Prep Guide:** Section 16 is the Microsoft Learn library. Its header **Email** (and *Email selected* in the library) leads with **Microsoft Learn by topic**, then the **agent blueprint** (12) and **the two build paths** (13), all selected; every other section waits unselected under *More from this guide*, with the account, coaching and ask sections still marked *Internal*. Long emails are copied in full (with the build prompts) and the mail app opens with a short note; *Copy* and *Download HTML* carry the same content.
- **Demo Guide:** Section 10 is the **Learning plan**, the place to learn these topics: every Microsoft Learn resource by topic, learning paths by role, the Microsoft IQ Series and labs, the certifications that match and a 90-day plan. Its first action is **Export the learning plan**, one standalone, print-friendly HTML file in the organization's colors (topics in the demo's order, why each matters, the kept resources, then roles, certifications and the plan); *Copy* and *Email* carry the same plan, and the header **Email** opens with the learning plan selected and every other section unselected.

## How it works, easier to consume

- **Full window** (the header button, or F) makes How it works fill the browser window; it never switches the browser to full screen. Esc (or the button) returns to the popup, and a second Esc closes How it works.
- **Fabric IQ, current landscape:** the whole landscape — the KPIs, value today, the dashboards, semantic models, the platform and the sources — is fitted to the window without scrolling, in the popup and in the full window, and re-fitted after the transition and on resize. The fit never goes below a readable scale (0.74): when a landscape is taller than that allows, the area scrolls a little instead of shrinking the text. The current state never reserves the hidden OneLake panel's height (it returns for the transition), so the historical lakehouse box has no empty space, and fitted mode tightens the connector gaps and keeps every label at 10.5 px or more before scaling. *Value you have today* and a one-line summary of how agents reach the data sit in one strip; *How agents reach the data* expands the detail (and the replay expands it when it lights the agents). *Actual size* turns the fit off.
- **Agent blueprint** on *Agent details*: one collapsed section that compares every agent side by side and edits each one (name, job, step, runtime, harness, model family, toolboxes, context, tools, asks before acting, instructions). Every agent starts collapsed; edits are kept on the device and change the blueprint the export carries, not the simulated run.
- **Continuous improvement** opens with a walk-through: Overview, then 1 Traces, 2 Insights, 3 Rubric evaluators (what a rubric is, its dimensions and 1-10 weights, the 1-5 judge scores, the weighted average normalized to 0-1 and the pass threshold, with the editable rubric), 4 Evaluation, 5 Optimize and 6 Validate and ship, each from the scenario's own `iqx.loop` and `optimizer` data, with Learn chips and *Open in Foundry*.
- **Microsoft IQ tab, collapsed by default:** *Why a toolbox* (its summary counts the reasons) and the *Foundation* of four trust controls (its summary names the four controls; *Play the request* lights it without opening it, and *See the trust controls* in the run opens it).
- **Foundry IQ:** the *knowledge sources, indexed and remote* table starts collapsed; its summary says how many source types there are and how many this scenario uses.
- **Microsoft Agent 365** is one **collapsed view** on the Microsoft IQ tab, directly below the platform picture, and the only Agent 365 element there (it replaces the open *Agent 365 · alongside* box, so the platform uses the full width). *Play the request* lights it without opening it. Its summary names the control plane and shows the registered, owned and at-risk counts; opened, it shows a simulated registry of this team's agents (platform, owner, data and tools, status, the at-risk, ownerless and unmanaged counts), an Agent Map grouped by platform, the four pillars — management, governance, security and business value — each with what it means in this scenario, the policy template applied when each agent is activated, the one-step admin actions and Learn links. Owners come from the persona's team, or `iqx.a365.owner` when set. No prices or release status.

## Console, impact and the guided tour

- **The chat waits while the agents work.** In the operations console the record chat starts as a slim rail (*Ask the agents*, with the agents' status and a dot for new notes), so the run has the room. It opens by itself when the agents finish (or a person rejects the plan); the rail or the header *Chat* button opens or hides it at any time, per record.
- **Each finished agent says it once.** Its reasoning folds into one *What it did* line with the IQs that powered it; *Show reasoning* holds every step, the IQ behind it and what it returned, with its sources. No second list of results repeats it under the card.
- **A handoff reads like one, as on How it works.** Under each finished agent the handoff shows the kind of each edge that leaves it in `workflow.edges` (*Agent-to-agent call*, *Handoff with context*, *Person approves*, *Group chat turn*, *Learns and repeats*) in that edge's color, the agent or person it goes to as an **@mention** chip (select it to bring that card into view), every IQ named in the text as a chip, and any other recipient of those edges with the edge's label. Name the next agent or person in `handoff` exactly as in `agents[].name` or the workflow person label (a first name works for a person); How it works' agent details show the same chips.
- **Point to a toolbox to see what it holds.** Hovering or focusing a toolbox in *Toolboxes in use* or on an agent card shows its tools (each with its IQ, MCP or approval), skills, the agents using it on this record and its sign-in, version and guardrails, the same content as the toolbox cards on the Microsoft IQ tab.
- **See the impact** shows the same before-and-after view as *Agents working together*: *Before agents* (the people swimlane, fitted to the column) and *With agents* (the agents graph, drawn at the width its nodes need and fitted), with *Open it there*. The step-by-step lanes sit below in a collapsed section.
- **The guided tour covers every experience.** The engine keeps the scenario's own tour stops and adds, in order, any it lacks: every How it works tab (Web IQ and Continuous improvement included), the Agent Optimizer, Microsoft Copilot and the Teams channel. It ends with *Keep exploring*: see the voice agent, see the website (two stops) or finish; each optional branch returns to the choice. Arrow keys follow the same path.
- **The header badge never wraps:** *Simulated experience · illustrative data* shortens to *Simulated · illustrative data* and then *Simulated* as the header narrows; the full text stays in its tooltip.

Use **replay**, **replay pace** and **Skip replay** in user-visible text, never "animation".

## Edition boundary

Seller Prep Guide: grouped and collapsible — *Account and opportunity* (executive summary, opportunity, usage, offers, proof points, competitive edge), *Discovery, demo prep and coaching* (discovery, operator script, positioning, coaching) and *Make it real* (Value and ROI, Agent blueprint, the two build paths, next decision, architecture and governance, the Microsoft Learn library). The two build paths — **IQ Accelerator** and **Agentic Loop** (SDD or Rapid) — each show a step flow and collapsed prompts that highlight every value taken from this scenario. The build is run by the customer's team, a partner or the Microsoft team engaged; never assign it to a specific role.

Genie: the customer Demo Guide's editable blueprint offers Azure Databricks Genie as a Foundry Toolbox option (supplied by the builder, never written into the demo); the seller edition never mentions Genie. Customer demo and Demo Guide: no speed, accuracy or savings figures about Microsoft products and no comparisons with other services (the builder removes the Web IQ published-test figures and the knowledge-graph evaluation results the seller edition may show); model and judge names are families ("OpenAI", "Anthropic", "Microsoft MAI") in both editions. Retain architecture, runtime detail, the Foundry evolution and query examples, value today, the editable blueprint, the Learn library and pilot readiness. Both editions carry the Agentic Loop plugin path for the organization's own team (the demo's **Get started** section; the Demo Guide's Section 8, *Build and deploy these agents yourself*). **The customer edition never includes the IQ Accelerator or its industry-pack steps, Microsoft-internal workshop or engagement positioning, or hidden accelerator output.**

## Verification and handoff

Run `build_demo.py` until the scorecard is all PASS, then `build_guide.py`, `test_contract.py` and, when a browser is available, `node checks.js experience` (every tab, view, replay and experience, the console's folded cards, handoffs and toolbox hover, the full window, the fitted landscape, Watch it answer, topics, the blueprint, Learn and the export, the improvement walk-through, Agent 365, the collapsed sections, the chat pane, the impact's before-and-after view and the whole guided tour with both optional branches, with screenshots) and `node checks.js team` (the pattern in the replay, Inside each agent, where it runs, Get started). Look at the screenshots. Distinguish simulated results from live retrieval or deployment.

After a run, record only reusable, non-sensitive failure patterns and verified improvements. Do not persist customer research, identity, financial information, tokens or personal records as agent memory.

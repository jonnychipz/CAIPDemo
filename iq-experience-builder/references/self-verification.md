# Self-Verification and the Hand-off

Reference file of the **iq-experience-builder** skill. Read it in full before you report success (Phase 6), and confirm every item. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Self-Verification (before reporting success)
- Output Schema

---

## Self-Verification (before reporting success)

- [ ] In this run, you read each reference file in full at the step the Flow names
- [ ] Both builders ran with no ERROR, and every WARN was read and fixed or accepted for a stated reason
- [ ] Both files exist and open from a local file; no unresolved tokens; no build version in titles or file names
- [ ] The first screen shows the organization's name, the simulation label and 10 to 12 coherent records in the chosen layout
- [ ] The launch control runs all configured agent responsibilities; the safety check appears; the decision changes state; a first-screen KPI updates
- [ ] Every team has at least one Foundry agent (prompt or hosted) and at least one Copilot Studio agent; each card shows how it runs, its model, its toolboxes and its context
- [ ] The team size and orchestration pattern come from the process, with `patternWhy`; the replay shows the pattern (agents in parallel, a group chat's turns, the Magentic task ledger, the parts of a combined design); the before and after is this organization's own process, not the reference example's shape
- [ ] Agent details shows **Inside each agent** (a card per agent, each opening its inputs, outputs, model, framework, context, toolboxes, tools, sample input and output), the collapsed **Agent blueprint** (side by side and editable, every agent collapsed), the collapsed **Where to run these agents** (runtime choices and the hosting comparison) and the collapsed **Get started** section with prompts naming every agent; the `team` check passes
- [ ] Work IQ, Fabric IQ and Foundry IQ each have their own findings; Web IQ, when used, shows a real public source with its domain and retrieval time, or a labeled illustrative source
- [ ] Impact shows the lanes and three scenarios; the Today minutes add up to the minutes per case; the figures quoted in the hand-off are the builder's computed figures
- [ ] How it works has its seven tabs and opens on the first; the ontology names its semantic models; the knowledge base answer is cited and the second caller's answer is trimmed
- [ ] The improvement loop (when `iqx.loop` is set) walks to a promoted version, and changing a rubric weight changes the score
- [ ] On How it works, the business plugin row and each Foundry Toolbox start collapsed; Why a toolbox shows single sign-in, one version, guardrails and tool search; each toolbox lists its skills
- [ ] Agents working together fits the window in Before agents and With agents
- [ ] The completeness scorecard printed by `build_demo.py` has every line PASS
- [ ] Fabric IQ: the current landscape shows *Value you have today* and names the historical lakehouse platform, Change the platform switches it, Data Everywhere Unlocked for Agents shows One copy, any engine, and no `{hist}` token shows
- [ ] Foundry IQ opens on *From RAG to Foundry IQ* (eight-step replay); How it answers plays *Watch it answer* from the question to the cited answer, lists the MCP Server knowledge source and *How the query is built* with three questions; the Knowledge graph opens in 3D with a Flat toggle and shows topics above the entities they cover
- [ ] How it works opens in the full window (button or F; never the browser's full screen; Esc returns to the popup); the Fabric IQ current landscape fits the window without scrolling at a readable scale (it scrolls a little rather than going below 0.74), with no empty space in the historical lakehouse box; Learn more is collapsed on every tab and the Export count starts at 0; on the Microsoft IQ tab, Why a toolbox, the Foundation and Microsoft Agent 365 are collapsed (Agent 365 is one view below the platform picture, with no open Agent 365 box); the Foundry IQ knowledge sources (indexed and remote) are collapsed; Continuous improvement walks Traces, Insights, Rubric evaluators, Evaluation, Optimize and Validate and ship
- [ ] The console chat stays collapsed while the agents work and opens by itself when they finish; See the impact shows the Before agents and With agents views of Agents working together; the guided tour reaches every How it works tab, the Agent Optimizer, Copilot and Teams, then offers the voice agent and the website
- [ ] In the console each finished agent folds into one *What it did* line with its IQs (no second list of results; Show reasoning holds each step, what it returned and its sources); each handoff shows its kind and @mentions the next agent or person, as on How it works; pointing to a toolbox shows what it holds
- [ ] Every How it works tab ends with Learn grouped by topic; *Export* starts empty (Export 0) and holds what the reader adds of the blueprint, the references and the Learn resources; the Demo Guide's Section 10 is the learning plan: **Export the learning plan** downloads a standalone HTML plan, Copy and Email carry the same plan, and the header **Email** opens with the learning plan selected and every other section unselected under More
- [ ] See the impact: moving a lever changes the estimate and Reset restores it
- [ ] The guide scripts selected experiences; Section 8 (*Build and deploy these agents yourself*) carries the Agentic Loop steps, modes and collapsed prompts written from the demo's agents; Section 9 is pilot readiness; no IQ Accelerator or Microsoft-internal execution content.
- [ ] Copilot opens with the data question: no agent, the semantic model and the report cited, row-level and object-level security named, the label on the conversation and on the model, a chart, the reasoning folded into "Reasoning for …" and the references collapsed; then at least two agent turns with thinking, citations, a chart and a card that posts or sends only when the person selects Post or Send
- [ ] Agent times are honest (0.25 to 45 minutes each, 1 to 45 before the decision) and the run clock shows them
- [ ] The demo has all five experiences, featured ones first, opens on the lead, and the Demo Guide lists the featured ones with a reason each
- [ ] Each experience built plays end to end: the website chat and guided flow, the Teams requests and approval, the voice call (audio off at first, the synthetic preview voice notice naming the production voice, live captions, a barge-in, tool calls and the call summary); no Work IQ in the website or a customer voice line
- [ ] The agent blueprint starts collapsed, Edit opens an agent, a tool added to a toolbox (for example Azure Databricks Genie) shows in the diagram and the recommendations, and Save blueprint writes an HTML file that opens on its own
- [ ] Every person is fictional; every third party in the data is fictional; no real personal data; synthetic email addresses use example.com or example.org
- [ ] Started from a discovery brief: the demo follows the brief's use case, steps and KPIs, and no colleague's name, message text or count from the person's own work appears in either file
- [ ] No release status, prices, licensing or performance claims; no other vendor named or compared
- [ ] The Demo Guide's script uses the exact labels, record IDs and agent names; its scene minutes add up to the stated length; every public source has its address and retrieval time
- [ ] No output carries a "Built by" credit line; the demo's last element is its footer note (simulated experience, illustrative data)
- [ ] The palette is the organization's own (never the reference example's) and its public logo shows in the header and the Demo Guide when one was found
- [ ] On the first screen, the scenario record shows the highlighted *N agents ready* pill and the preview shows the agents ready above the launch control
- [ ] Replay pace: 1× is presenting pace; 2× and 4× speed every replay up and apply immediately
- [ ] After the run, the scenario record and its alert on the first screen read true (`recordUpdate`, `alertUpdates`)
- [ ] Browser checks, when available: for the demo and for the guide, `errors` and `problems` are both empty, and the screenshots look right

## Output Schema

- `organization`, `industry`, `use_case`, `use_case_options` (with the one chosen and why), `layout`
- `audience`: `{ primary, secondary[], goal }`, `length_minutes`
- `demo_file`, `guide_file`, `demo_data_file`, `guide_data_file`
- `agents`: `[ { name, stage, runtime, framework, model, toolboxes, iq } ]`, `toolboxes`: `[ { id, name, tools } ]`
- `iq_coverage`: `{ work, fabric, foundry, web }`, `web_sources`: `[ { title, url, retrieved, illustrative } ]`
- `fabric_iq`: `{ semantic_models, ontology }`, `foundry_iq`: `{ knowledge_base, shared_by }`
- `human_decision`, `guardrail_moment`, `optimizer_result`, `copilot_turns` (the data question first)
- `experiences`: `{ include: [ "console" | "copilot" | "teams" | "website" | "voice" ], lead, recommended: [], why: {} }`, `agent_minutes`: `{ [agentId]: minutes }`
- `value`: `{ conservative, expected, stretch }` (computed), `assumptions_to_replace`
- `gaps`: a plain-language list of anything missing, assumed or illustrative

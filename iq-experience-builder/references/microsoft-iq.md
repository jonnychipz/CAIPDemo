# Microsoft IQ: Domain Knowledge and the IQ Infusion Playbook

Reference file of the **iq-experience-builder** skill. Read it in full before the clarifying round (Phase 2), because the use cases you offer come from it, and keep it at hand while you write `demo.json`. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Microsoft IQ: Domain Knowledge
  - 1. The Story
  - 1b. Narrative Arc for Every Demo
  - 2. The Four Kinds of Context
  - 3. Microsoft Foundry Agents, Frameworks and Models
  - 4. Foundry Toolbox: How Every Agent Reaches Tools and Context
  - 5. Agent Optimizer: Better and Cheaper, Measured
  - 6. Where People Use the Agents: Microsoft 365 Copilot, Teams and Copilot Studio
  - 7. Microsoft Agent 365: Alongside
  - 8. When the Estate Spans Other Platforms
  - 9. Match What You Hear to What Leads
  - 10. Value Translation (Business Language)
  - 11. Audience Lens
  - 12. Use-Case Starters by Industry
  - 13. Industry × Context Sources
  - Learn More (public)
- IQ Infusion Playbook (Mandatory)
  - Coverage Rule
  - Step 1: Map the Use Case's Context
  - Step 2: Design the Agents Around Optional Replay Phases
  - Step 3: Make Every Handoff Name the Context
  - Step 4: Fix a Missing Layer Honestly

---

## Microsoft IQ: Domain Knowledge

Everything needed to tell the story accurately is here. The public links under *Learn More* add depth and stay current. Never state release status, prices or performance figures; point to the documentation instead.

### 1. The Story

- **Where it sits.** Copilot is where people work with AI. Microsoft Agent 365 is where IT observes, governs and secures every agent. **Microsoft IQ** is the enterprise intelligence layer underneath: a shared, continuously updated understanding of the organization that Copilot and every agent can use.
- **What the audience sees.** One connected picture: **agents** built and run in Microsoft Foundry (model choice, prompt and hosted agents), **context** from Work IQ, Fabric IQ, Foundry IQ and Web IQ reached through Foundry Toolboxes, and a **foundation** of identity, guardrails, evaluation and optimization, and observability. Present it as one connected whole, not as separate products to assemble.
- **Three value words.** **Context:** agents understand how the business actually operates. **Quality:** answers the business can trust (governed, cited, trimmed to the person asking). **Speed:** shared intelligence is built once and reused by the next agent.
- **Reframe the conversation.**
  - *Where most organizations are today:* rich work data in Microsoft 365; business data and knowledge scattered across disconnected systems; risk, lost revenue or unrealized potential tied to manual processes.
  - *What becomes possible:* connected, contextualized intelligence; agents grounded in enterprise context that transform a process; teams of agents whose value compounds across departments.
- **Full context makes high-performing agents.** Without shared context, each run picks different sources and gives a different answer. With it, everyone gets the same governed answer.
- **Two audiences, one demo.** Business leaders want outcomes and value. Technology leaders want architecture, governance and a path to production. Speak to both.

### 1b. Narrative Arc for Every Demo

1. **A problem the room recognizes**, in its own numbers and words.
2. **Reframe the gap:** the issue is not the model, it is context. Agents without the business's context are generic. Agents blind to the outside world are out of date.
3. **Show the agents working** through optional replay phases, each step building on the last.
4. **Land the aha:** usually Work IQ surfacing the conversation or commitment no system recorded, plus a Web IQ "the world just changed" beat when an outside signal matters. Open the sources here. Let the safety check do its job.
5. **A person decides**, then the agents act and keep watching.
6. **Show what it is worth:** before and after for one case, and a value range computed from visible assumptions.
7. **Reveal how it works** only after the outcome lands: the whole picture first, then how the agents worked together, Fabric IQ from semantic models to meaning, Foundry IQ as knowledge agents can trust, and the harness and model choices. Then the Agent Optimizer, then Microsoft 365 Copilot: first a plain question answered from the semantic models people already trust, then the agents doing the work. Then the same agents in a Teams channel, on the customer website and on the phone.
8. **Tie back** to the measure that matters and the decision you are asking for.

### 2. The Four Kinds of Context

| IQ | In plain words | Color | Context it brings | Typical sources | Shows up as |
|---|---|---|---|---|---|
| **Work IQ** | How your people work | `#0078D4` | People, collaboration and workflows | Mail, Teams chats and meetings, transcripts, calendars, shared files | Who cared, who pushed back, what was decided, who owns the follow-up |
| **Fabric IQ** | How your business runs | `#1FB89A` | Business entities, relationships, metrics and rules | Power BI semantic models, the Fabric IQ ontology, OneLake, lakehouse and warehouse data | Governed KPIs, relationships, scores, trends, "one definition of the truth" |
| **Foundry IQ** | What your organization knows | `#7B5CD6` | Policies, procedures and authoritative documents | Knowledge bases over SharePoint, OneLake, storage and search indexes, with citations and permissions | Policy and procedure answers, approved criteria, cited passages |
| **Web IQ** | What is happening in the world | `#F2A900` (dark text) | Fresh public information | Public web pages and news, returned with their source | A cited public passage with its domain and retrieval time |

**Fabric IQ, deeper.** Semantic models define business entities, relationships and rules once and reuse them in analytics, apps and agents. An **ontology** connects that data to business meaning. Line to use: *"The Power BI semantic models you already trust become meaning that Copilot and every agent can use: one definition of the truth, governed, with lineage."*

**Fabric IQ, from semantic models to an ontology (shown in How it works).** An ontology can be **generated from one or more Power BI semantic models**. Generation creates entity types from the models' tables, properties from their columns with bindings to the data, relationship types from the models' relationships, and **metrics from their measures**. The team then reviews keys, renames things to friendly business terms and adds rules. Foundry agents (through the toolbox), Copilot Studio agents and Microsoft 365 Copilot then ask in business terms and get governed numbers back. Show the guardrails as the organization would configure them: a business rule in the ontology, row-level security on the models and the data, and sensitivity labels.

**Foundry IQ, deeper (shown in How it works): knowledge your agents can trust.** One **knowledge base**, many **knowledge sources**, shared by many agents. Sources are indexed (documents in storage, OneLake or SharePoint, or an existing search index) or read on demand (SharePoint, the web, Work IQ, a Fabric data agent or the Fabric IQ ontology). **Agentic retrieval** plans the question into focused searches, runs them across the sources in parallel, reranks and merges the results, and returns an answer with a citation for every claim. It runs **as the person asking**: their identity rides on every query, so sources that enforce permissions return only what that person may see, and sensitivity labels are honored where they are configured. The same knowledge base can serve Foundry agents and Copilot Studio agents. **Versus traditional RAG** (a common pattern, not a product): in its common form, documents are copied into one index and their permissions are often lost unless each team rebuilds them, everyone runs the same search, restricted passages can come back, citations are an add-on, and every app builds its own pipeline over aging copies. Well-engineered RAG can enforce access and cite sources; the point is that every app has to build and maintain that itself. Line to use: *"Build the knowledge once, share it across your agents, and every answer is cited and trimmed to what the person asking may see."* Keep Foundry IQ (knowledge) distinct from Microsoft Foundry (where agents are built and run).

**Work IQ, deeper.** The difference between an agent that knows the facts and one that knows what is going on: the thread behind the number, the decision made in a meeting, who really owns the follow-up. It works on behalf of the signed-in person and respects their permissions. Frame it as understanding the state of the work, never as "reading email".

**Web IQ, deeper.** Grounds an answer in what is true outside the organization today, with a citation-ready passage. Use it when the outside world changes the recommendation. Otherwise leave it out.

### 3. Microsoft Foundry Agents, Frameworks and Models

- **Foundry Agent Service** runs **prompt agents** (configuration only: instructions, a model and tools) and **hosted agents** (the organization's own code, in the framework its developers choose, run by Foundry with an endpoint, an agent identity, scaling, session state and observability).
- **Use a hosted agent when** the job needs the team's own code or framework, custom protocols, long-running or background work, or state that survives idle periods. Otherwise use a prompt agent.
- **Line for hosted agents:** *"Your developers keep control of the agent's code and framework, while Foundry runs it in production: identity, endpoints, scaling, state and observability."*
- **Framework or harness:** hosting is framework-agnostic. The demo offers Agent Framework, LangGraph, Claude Agent SDK, GitHub Copilot SDK, OpenAI Agents SDK and Your own code.
- **Model choice:** Foundry Models lists more than 10,000 models from many providers. Agents in the demo use OpenAI, Anthropic or Microsoft MAI model families, for example an OpenAI model for orchestration and multi-step reasoning, an Anthropic model for long documents and careful writing, a Microsoft MAI model for high-volume classification. The point is choice per job without rebuilding: changing a model keeps the instructions, the toolboxes, the identity, the guardrails and the governance.

### 4. Foundry Toolbox: How Every Agent Reaches Tools and Context

A toolbox is a curated set of tools defined once and reached through a single endpoint. It signs in to each tool for the agent (so agents hold no keys), checks tool inputs and outputs, records activity and is versioned, so tools can change without changing agents. It can hold Work IQ, Fabric IQ, Foundry IQ knowledge bases, Web IQ, other tools and agent-to-agent calls, and a tool can require a person's approval before it runs. Line to use: *"Set up secure access once, reuse it in every agent."*

| Toolbox | Scope | Typical tools |
|---|---|---|
| **[Organization] Enterprise Toolbox** | Shared across the organization, owned by the platform team | Work IQ, Fabric IQ (enterprise semantic models), an enterprise Foundry IQ knowledge base, Web IQ, common tools such as a directory lookup |
| **[Use case] Toolbox** | Curated for this workflow, owned by the business process team | The use-case ontology, the use-case knowledge base, action tools to the systems of record (each marked **Approval**) |

### 5. Agent Optimizer: Better and Cheaper, Measured

The agent optimizer in Foundry Agent Service evaluates an agent against a set of test cases and evaluators, generates candidate configurations (instructions, skills, tool descriptions, model selection), scores every candidate on the same tasks with its cost, and lets the team promote the winner. Test sets can be generated from the agent's own traces.

In the demo: an **Optimize** step after the work is done, for one agent: the test set (for example 140 cases from traces), the evaluators (task adherence, groundedness, policy compliance), three to five candidates (the current version first, with the id `baseline`, then for example an instruction rewrite, a new skill and a model swap), a chart of quality score (between 0.5 and 1.0) against relative cost per 1,000 runs, the winner promoted and a one-line result. The engine labels it "Simulated optimization run with illustrative values" and shows cost in illustrative units with no currency sign: it compares candidates and is never a price.

### 6. Where People Use the Agents: Microsoft 365 Copilot, Teams and Copilot Studio

- Foundry agents can be published to **Microsoft 365 Copilot and Teams**, so people use the same agent in the flow of work.
- **Copilot Studio** is where a business team builds and owns its own low-code agents, working in the same flow as the Foundry agents, whose logic, tools and evaluations stay in Microsoft Foundry. Describe a Copilot Studio agent simply as a Copilot Studio agent, never as built on Foundry agents.
- **Copilot starts with the organization's own data, with no agent.** With Microsoft 365 Copilot, people ask a question in plain words. Copilot searches for the relevant Power BI reports and uses the semantic models underneath to answer (Fabric IQ in Microsoft 365 Copilot). It uses the person's existing permissions, including row-level security (RLS) and object-level security (OLS). The answer does not stop at the numbers: Copilot interprets and reconciles them with Work IQ (the meetings, chats, email and files the person can see), which gives a more complete picture for the decision. The conversation carries the most restrictive sensitivity label of what it used, and each cited item shows its own label. This is talking to existing semantic models, not an agent calling a toolbox. Line to use: *"Before you build anything, Copilot answers from the semantic models you already trust, with your security and your labels. Agents take it from there."*
- **Then the agents do the work in Copilot,** in at least two more turns: one where several agents work (each step shows the agent, its toolbox and IQ tool, what it found and the time), one with a **Fabric IQ chart**, and an action: a drafted Teams post or email in a card that is sent only when the person selects Post or Send. Every answer shows its **thinking** live, then folds it into one line when the answer is ready ("Reasoning for 18s", or "Reasoning for 6m 49s" for agent work); a click opens it again. **References** stay collapsed until someone opens them: Citations first, each with its type and sensitivity label, then More.
- **A Teams channel:** people @mention an agent in a channel. It shows a live progress card with the time worked, then answers in the thread with a card: what it found, the key facts, the sources and up to three actions. An approval posts the follow-up. Work IQ is in scope here because it is an internal channel.
- **A customer website assistant:** a page in the style of the organization's public site, personalized for one signed-in customer, with a chat button at the bottom right. The assistant answers from the customer's own records and published policy, launches a short guided flow and hands off to a person when needed. It never uses Work IQ.
- **A voice agent:** a natural-sounding voice line built with voice agents in Microsoft Foundry (speech-to-speech, or a cascaded pipeline of recognition, a language model and a voice). The demo shows the live transcript, each tool call, a specialist agent answering in the background or a warm hand-off, the trace and the agent's setup (personality, tone, goal and guardrails). It speaks with the most natural voice the browser offers, or shows captions when there is none, and says on screen that this is a **synthetic preview voice**: the live agent speaks with an Azure Speech HD voice (for example Ava Dragon HD Latest), which sounds far more natural. For customers, no Work IQ.

### 7. Microsoft Agent 365: Alongside

Microsoft Agent 365 is not an IQ. It sits alongside: one place to observe, govern and secure agents across the organization (inventory, ownership, access and protection). Line to use: *"Agents need to be managed with the same rigor as users, apps and devices."*

### 8. When the Estate Spans Other Platforms

Many organizations keep data and applications on several platforms. Describe that neutrally and never compare: OneLake shortcuts and mirroring keep data where it lives; a toolbox can reach other systems through standard tools; the semantic models people already trust are the bridge to agents. Name another platform only when the user names it as their own source, and only as a source.

### 9. Match What You Hear to What Leads

| What you hear | Lead with | Because |
|---|---|---|
| "We have a lot of data but cannot act on it." | Fabric IQ | The semantic models people trust become meaning every agent can use. |
| "Our knowledge is trapped in documents." | Foundry IQ | One knowledge base, many sources, every answer cited and trimmed to the person asking. |
| "Context gets lost between teams." | Work IQ | The thread, the meeting and the commitment that no system recorded. |
| "We are the last to know when a rule, a partner or a market changes." | Web IQ | A cited public passage updates the recommendation the day it lands. |
| "Our agents give generic or conflicting answers." | Microsoft IQ as a whole | Shared, governed context that every agent reuses. |
| "We need to build our own agents." | Microsoft Foundry Agent Service | Prompt and hosted agents, model choice, toolboxes, evaluation and optimization. |
| "Our business teams want to build too." | Copilot Studio agents in the same team | Makers build and own their agent in Copilot Studio, in the same flow as the Foundry agents. |
| "How do we govern hundreds of agents?" | Microsoft Agent 365 | One place to observe, govern and secure every agent. |
| "AI costs are climbing." | Agent Optimizer | Quality against cost, measured before an agent scales. |
| "We already have Power BI. Can people just ask it questions?" | Fabric IQ in Microsoft 365 Copilot | Copilot answers from the semantic models they trust, with their security and labels, before any agent is built. |
| "Our customers want answers on the website and on the phone." | A website assistant and a voice agent | The same agents and data, without Work IQ, in the channels customers already use. |

### 10. Value Translation (Business Language)

| Capability | Say | Measure it moves |
|---|---|---|
| Fabric IQ semantic models and ontology | "One agreed definition of [entity]. Every agent uses the same truth." | Decision cycle time, reporting rework |
| Foundry IQ knowledge bases | "Every answer follows the current policy, with the citation." | Rework, audit findings, time to competency |
| Work IQ | "The agent sees who cared, who pushed back and what was decided." | Coordination time, escalation lead time |
| Web IQ | "When the outside world changes, the recommendation changes the same day, with the source." | Decision freshness, compliance risk |
| Foundry Toolbox | "Secure access is set up once and reused by every agent." | Integration effort, time to the next agent |
| Agent Optimizer | "The agent gets measurably better and cheaper before it scales." | Quality score, cost per run |
| Microsoft 365 Copilot | "People use the same agent where they already work." | Adoption, time to value |
| Copilot on Power BI semantic models | "Ask your data in plain words, with your security and your labels." | Time to answer, ad hoc report requests |
| Teams, website and voice channels | "The same agents meet employees in Teams and customers on the web and the phone." | Requests resolved without a transfer, response time |
| Microsoft Agent 365 | "You know which agents exist, what they can do and who owns them." | Audit readiness, risk |

### 11. Audience Lens

| Audience | Lead with | Emphasize | Compress | Tie the outcome to |
|---|---|---|---|---|
| Chief executive, board | The problem in their numbers | The decision, the value range, human control | Technical tabs | "Which process first?" |
| Finance leaders | The cost of today's process | Governed numbers, the value assumptions, the optimizer's cost curve | Architecture | The pilot measures. Open the value view on Conservative. |
| Operations and line-of-business leaders | A workflow from their world | The optional replay phases, the aha, the approval | Deep technical detail | "Which team gets time back first?" |
| Chief data officer, data leaders | Fabric IQ, governance | Semantic models to ontology, lineage, Copilot on governed data | Frameworks | "How does this extend what we built in Power BI and Fabric?" |
| Technology leaders | The whole picture, Agent 365 | Toolboxes, model choice, hosted agents, the optimizer | Case details | "How does this fit our AI platform?" |
| Security, risk and compliance | Trust controls | An identity per agent, toolbox checks, approvals, citations, the safety check | Agent design detail | A threat and audit walkthrough |
| Clinical, frontline or professional leaders | Burden and safety | Work IQ context, policy citations, human approval | Model detail | "Which team tries it first?" |
| Developers and platform teams | Build and run | Hosted agents, frameworks, toolboxes, models, evaluations | Vision | "What would a pilot architecture look like?" |

### 12. Use-Case Starters by Industry

Use these to seed options when the user starts from an organization name. Always prefer what the user and public research say about the organization's own priorities.

| Industry | Starters |
|---|---|
| Any | Customer service operations · IT operations · finance operations (invoices, close) · HR operations · sales operations |
| Financial services | Commercial lending and covenant monitoring · claims handling · fraud alert triage · regulatory change tracking · client onboarding |
| Healthcare providers | Prior authorization and denials · patient access and scheduling · care coordination · clinician onboarding · staffing |
| Health plans | Prior authorization review · appeals and grievances · provider data and network management · care management outreach · claims exceptions |
| Life sciences and medical technology | Complaint intake and reportability · clinical trial operations · quality deviations · medical information requests · supply continuity |
| Manufacturing | Quality holds and root cause · supplier exceptions · maintenance planning · production scheduling |
| Retail and consumer goods | Replenishment exceptions · store operations · supplier and promotion management · customer care |
| Telecommunications and media | Network incident care · field service · title or campaign launch readiness · billing exceptions |
| Energy and utilities | Asset health and planned intervention · outage response · field operations · trading and settlement exceptions |
| Travel, transportation and logistics | Disruption recovery and rebooking · operations control and crew scheduling · maintenance release · shipment exceptions · customer care and refunds |
| Public sector and education | Case management · benefits eligibility · grant management · student or citizen services |

### 13. Industry × Context Sources

| Industry | Fabric IQ (business data) | Foundry IQ (knowledge) | Work IQ (how people work) | Web IQ (when it matters) |
|---|---|---|---|---|
| Financial services | Ledgers, risk scores, portfolios | Policies, credit standards, regulatory guidance | Client threads, committee discussions | Regulator releases, market and ratings news |
| Healthcare and health plans | Schedules, authorizations, claims, denials, quality measures | Medical policies, clinical guidelines, procedures, contracts | Care team threads, clinic mailboxes, huddles | Regulator rule pages, public health notices |
| Life sciences and medical technology | Complaints, lots, shipments, trial milestones | Procedures, regulatory guidance, product labeling | Quality and safety threads, review meetings | Regulations, safety communications, recall notices |
| Manufacturing | Production, lots, supplier scorecards | Quality manuals, control plans, agreements | Shift chats, supplier threads | Supplier notices, tariff or logistics news |
| Retail and consumer goods | Sales, inventory, loyalty | Brand standards, vendor agreements | Merchandising threads, vendor calls | Recall notices, weather, public trend reports |
| Telecommunications and media | Network telemetry, service levels, accounts | Runbooks, agreements, rights documents | Operations chats, account threads | Public outage or roadwork notices, rights news |
| Energy and utilities | Asset health, outages, crew schedules | Safety manuals, inspection standards | Dispatch threads, field messages | Regulator orders, weather, commodity prices |
| Travel, transportation and logistics | Schedules, bookings, fleet and asset status, shipments | Operating procedures, maintenance manuals, care and refund policies | Operations control threads, station and depot chats | Transport regulator rules, weather, airport or port status |
| Public sector and education | Case records, eligibility, processing times | Policy and regulation guides | Case correspondence, inter-agency threads | Legislation feeds, open data, funding notices |

### Learn More (public)

The Demo Guide prints a fuller list of public links for you (the builder holds it). These are the main ones. Use them for depth, never as loaded resources.

- Microsoft IQ documentation: https://learn.microsoft.com/en-us/microsoft-iq/
- Microsoft IQ overview: https://www.microsoft.com/en-us/ai/microsoft-iq
- Generate a Fabric IQ ontology from semantic models: https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models
- What is Foundry IQ: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
- What is Microsoft Foundry Agent Service: https://learn.microsoft.com/en-us/azure/foundry/agents/overview
- Hosted agents: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents
- Toolbox in Microsoft Foundry: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview
- Agent optimizer: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview
- Foundry Models: https://learn.microsoft.com/en-us/azure/foundry/concepts/foundry-models-overview
- Guardrails and controls in Microsoft Foundry: https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview
- Microsoft Entra Agent ID: https://learn.microsoft.com/en-us/entra/agent-id/
- Microsoft Agent 365 overview: https://learn.microsoft.com/en-us/microsoft-agent-365/overview
- Fabric IQ in Microsoft 365 Copilot (talk to your Power BI data): https://learn.microsoft.com/en-us/fabric/iq/connectors/microsoft-365-copilot-overview
- Work IQ overview: https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/
- Publish agents to Microsoft 365 Copilot and Teams: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot
- Microsoft Foundry voice agents compared with Voice Live: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/migrate-from-voice-live
- Quickstart: Voice Live with Foundry Agent Service: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-agents-quickstart
- Voice Live API for real-time voice agents: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live
- High-definition (HD) voices in Azure Speech: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices
- The Microsoft IQ Series (hands-on episodes, notebooks and deployment templates): https://github.com/microsoft/iq-series

## IQ Infusion Playbook (Mandatory)

### Coverage Rule

Every demo must:

1. Include at least one agent whose findings visibly come from **Fabric IQ**, one from **Foundry IQ** (with a citation) and one from **Work IQ**.
2. Include **Web IQ** when a live outside signal changes the answer. Then at least one finding shows the source's domain and retrieval time.
3. Show, on every agent card, its IQ badges, the toolboxes it calls, how it runs and its model family.
4. Have exactly one "Powered by" tour stop per IQ the demo uses.
5. Include one human decision between **Coordinates** and **Executes approved work**, and one safety check.
6. Open the **Sources** window from at least one finding and from the chat.
7. Close with Impact, How it works, the Agent Optimizer and the three-turn Microsoft 365 Copilot finale. Never open with architecture.

### Step 1: Map the Use Case's Context

List every source and classify it: Fabric IQ (semantic models, the ontology, OneLake, systems of record), Foundry IQ (policies, procedures, criteria, contracts, as a knowledge base), Work IQ (threads, meetings, commitments, owners), Web IQ (public rule, notice or event pages). Decide the two toolboxes and which tools sit in each.

### Step 2: Design the Agents Around Optional Replay Phases

Name agents by the job they do, in the organization's language ("Payer Policy Analyst", not "Agent 2").

| Step | Typical agent job | Typical context | Typical runtime and model |
|---|---|---|---|
| 1 **Investigates** | Find the exposure: which records, how much value, time or risk | Fabric IQ (plus a Web IQ signal) | Prompt or hosted · OpenAI or Microsoft MAI |
| 2 **Develops alternatives** | Compare options against approved policy and criteria | Foundry IQ (plus Fabric IQ) | Prompt · Anthropic for long documents |
| 3 **Coordinates** | Find owners, prior commitments and open threads; prepare targeted messages | Work IQ | Prompt, or a Copilot Studio agent · OpenAI |
| **Human decision** | Approve, revise or reject the plan | | |
| 4 **Executes approved work** | Prepare and submit the approved changes through approval-gated tools | Fabric IQ, Foundry IQ | Hosted · OpenAI |
| 5 **Monitors** | Produce the summary and the action tracker; watch for new signals | Fabric IQ, Work IQ (plus Web IQ) | Hosted, long-running · Microsoft MAI |

A demo has the smallest sufficient agent team (2 to 10); replay phases may be empty or shared. At least one agent is a Copilot Studio agent, and at least one is a Foundry agent.

**Choose the orchestration pattern from how the work flows,** not from the example: `sequential` when each step needs the last; `concurrent` when independent specialists read different sources at once and one agent joins the results; `handoff` when ownership moves with the case; `group-chat` when agents must argue the options out in one thread; `magentic` for open-ended work where a manager keeps a task ledger and re-plans; `manager` when a coordinating agent sends specialists out and decides what reaches the person; `combined` when the work before the decision has parts that need different patterns (one `segments` entry per part; approved work always runs in order, so a parallel read followed by approved work is plain `concurrent`). These are the Microsoft Agent Framework orchestrations. Say why in `patternWhy`; see *Team design* in `EXPERIENCE_CONTRACT.md`.

### Step 3: Make Every Handoff Name the Context

Good: "Exposure scored from the claims semantic model (Fabric IQ) → checking the current criteria (Foundry IQ)". Bad: "Passing to next agent", "Found something on the web".

### Step 4: Fix a Missing Layer Honestly

| Missing | Add | Example |
|---|---|---|
| Fabric IQ | A scoring or exposure agent over the use-case semantic model | "Queue Scoring Agent ranks cases by days to the deadline and value at risk." |
| Foundry IQ | A policy or criteria agent over a knowledge base | "Criteria Agent checks the current policy and cites the clause." |
| Work IQ | A coordination agent over the work context | "Care Team Context Agent finds the open thread with the physician's office." |
| Web IQ (when it matters) | A signal agent that cites a real public page | "Rule Watch Agent cites the regulator's page and the time it was retrieved." |

Additions must be useful, never decorative. An agent that "found no relevant emails" is worse than none.

# Microsoft IQ Platform: Domain Knowledge and the IQ Infusion Playbook

Reference file of the **microsoft-iq-field-experience-builder** skill. Read it in full before you propose use cases (Phase 2); the Seller Prep Guide draws on it too. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Microsoft IQ Platform — Domain Knowledge
  - 1. The Microsoft IQ Platform narrative
  - 1b. Narrative arc for every demo
  - 2. The IQ layers
  - 3. Microsoft Foundry agents, runtimes and models
  - 4. Foundry Toolbox — how every agent reaches tools and context
  - 5. Foundry Agent Optimizer — better and cheaper, measured
  - 6. Where the agents are used — Microsoft 365 Copilot, Teams and Copilot Studio
  - 7. Microsoft Agent 365 — the control plane alongside the platform
  - 8. Competitive positioning (seller hypotheses, validate before use)
  - 9. Buyer signal routing — which IQ leads
  - 10. Pain points by persona (Prep Guide Section C)
  - 11. Value translation (customer language)
  - 12. Persona emphasis
  - 13. FY27 Conversations and Frontier discovery (Prep Guide A, C, E, K)
  - 14. Release status register (Prep Guide only; verify before quoting)
  - 15. Apps That Matter (ATM) — Light Framing Only
  - 16. Agentic Loop build handoff
  - 17. Industry × IQ Data Source Reference (for the IQ coverage matrix)
- IQ Infusion Playbook (Mandatory)
  - Coverage rule
  - Step 1 — Map the use case's context
  - Step 2 — Design agents around the optional replay phases
  - Step 3 — Make IQ handoffs visible
  - Step 4 — Validate coverage
  - Enhancement patterns (when a required layer is missing)

---

## Microsoft IQ Platform — Domain Knowledge

This section is the authoritative inlined knowledge. Current KnowledgeIQ, Seismic or Microsoft Learn content may
refresh or deepen seller copy; retrieval failure is a source-status note, never a blocker.

### 1. The Microsoft IQ Platform narrative

- **Where it sits:** Copilot is where people work with AI. Agent 365 is how IT observes, governs and secures every
  agent. The **Microsoft IQ Platform** sits underneath, giving Copilot and every agent the intelligence they need to
  do real work.
- **What it is:** one integrated platform to build, run and continuously improve AI apps and agents that understand
  the customer's business: **Agents** (Foundry Agent Service, model choice, hosted runtime), **Context** (Work IQ,
  Fabric IQ, Foundry IQ, Web IQ and curated playbooks, reached through Foundry Toolboxes) and **Foundation**
  (identity, guardrails, evaluation and optimization, observability). Sell **one platform, not separate IQ products**.
- **Three value words:** **Context** (agents understand how the business operates), **Quality** (results the
  business can trust), **Speed** (faster impact from shared intelligence that is built once and reused).
- **Reframe the conversation (customer language):**
  - *Where they are today:* rich work data in their Microsoft tenant; business data and knowledge scattered across
    disconnected systems and workflows; risk, revenue loss or unrealized potential tied to legacy processes.
  - *What becomes possible:* connected, contextualized intelligence; agents grounded in enterprise context transform
    processes; systems of agents compound value across departments.
  - *Positioning line:* "Turn enterprise data into connected intelligence, with agents customers can trust."
- **Full context = high-performing agents:** "Full context across work, business, enterprise knowledge and the web
  makes high-performing agents." Without shared context, every run picks different skills and sources and gives a
  different answer; with it, everyone gets the same governed answer.
- **Audience:** BDMs (outcomes, ROI) and TDMs (architecture, governance, adoption). Speak to both.

### 1b. Narrative arc for every demo

1. **A problem the customer recognizes**, in their own numbers and words.
2. **Reframe the gap:** the issue is not the model; it is context. Agents without the business's context are
   generic; agents blind to the outside world are out of date.
3. **Show the agents working** through the optional replay phases, each step building on the last.
4. **Land the "aha"** — usually Work IQ surfacing the conversation or commitment no system recorded, plus a Web IQ
   "the world just changed" beat when a live signal matters. Open the knowledge popup here.
5. **A person decides**, then the agents execute and keep monitoring.
6. **Reveal how it works** only after the outcome lands: the Microsoft IQ Platform first, then how the agents
   worked together, Fabric IQ from semantic models to ontology, Foundry IQ (knowledge agents can trust) and the
   harness and model choices. Then show the Agent
   Optimizer making the agent better and cheaper, then Microsoft 365 Copilot (a Power BI data question answered by
   Copilot first, then the agents at work), then the same agents in Teams, on the customer website and on the phone.
7. **Tie back to the customer's KPI** and the next decision.

### 2. The IQ layers

| IQ | Tagline | Color | Context it brings | Typical sources | Visible as |
|---|---|---|---|---|---|
| **Work IQ** | How your employees work | `#0078D4` | People, collaboration and workflows | Outlook mail, Teams chats and meetings, transcripts, calendar, SharePoint/OneDrive files, Planner and Loop | Stakeholder context, commitments, meeting decisions, escalation history, who to involve |
| **Fabric IQ** | How your business operates | `#1FB89A` | Business entities, systems of record and actions | Power BI semantic models, Fabric ontology and graph, OneLake (shortcuts and mirroring), Lakehouse/Warehouse, Real-Time Intelligence, data agents and operations agents | Governed KPIs, entity relationships, scores, trends, anomalies, "one definition of the truth" |
| **Foundry IQ** | How your agents unlock knowledge | `#7B5CD6` | Policies, authoritative documents and knowledge bases | Foundry IQ knowledge bases over SharePoint, Blob, Azure AI Search and other indexed sources; agentic retrieval with citations; permission-aware | Policy and procedure lookups, approved criteria, cited passages |
| **Web IQ** | How you connect to web intelligence | `#F2A900` (text in ink) | The web, news, images and video | Publisher-first public web grounding, exposed as REST and MCP | Cited public passages with source URL, domain and retrieval time; "the world just changed" callouts |

Rules: Web IQ is additive and never stands in for Work, Fabric or Foundry IQ. Every Web IQ finding renders its
source domain and retrieval time on screen. Never put unsupported performance numbers in customer copy.

**Fabric IQ — deeper:** semantic models define business entities, relationships and rules once and reuse them in
analytics, apps and agents; ontology and graph connect data to business meaning; data agents and operations agents
reason and act over governed data; OneLake shortcuts and mirroring keep data where it lives. Customer line: "Your
Power BI semantic models already run the business; Fabric IQ brings that meaning to Copilot and to every agent — one
definition of the truth, governed and with lineage." In Microsoft 365 Copilot, Fabric IQ answers business questions
from those semantic models without building a separate agent architecture just to answer governed data questions.

**Fabric IQ — from semantic models to an ontology (show this in How it works):** an ontology can be **generated from
one or more Power BI semantic models** (Generate Ontology on the semantic model). Generation creates entity types from
the model's tables, properties from its columns with data bindings to the rows, relationship types from the model's
relationships and **metrics from its DAX measures**; the ontology agent can add further semantic models and reconcile
shared concepts into one connected ontology. The team then reviews keys, binds relationships and time series, renames
to friendly business terms and adds rules. Foundry agents (through the toolbox), data agents, Copilot Studio agents
and Microsoft 365 Copilot then ask in business terms (entities and relationships) and get governed numbers back.
Generating and querying needs Read and Build permission on the semantic models; show the customer's guardrails as
they would configure them (ontology rules, row-level security on the models and data, sensitivity labels) and
confirm what applies in their design. Learn:
https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models (ontology is in preview;
release status goes in the guide only).

**Foundry IQ — deeper (show this in How it works):** *knowledge your agents can trust.* A managed knowledge layer:
one **knowledge base**, many **knowledge sources**, shared by many agents. Sources are **indexed** (Azure Blob
Storage, OneLake, SharePoint, existing search indexes: chunked, vectorized and refreshed on a schedule, with ACLs
synchronized for supported sources) or **remote** (SharePoint through the Copilot Retrieval API and the web through
Grounding with Bing, queried on demand). A **Fabric IQ ontology** can be a knowledge source (preview), and the
Foundry IQ positioning also shows **Work IQ** and **Fabric data agents** as sources (confirm their status before
quoting). **Agentic retrieval** plans the question (an LLM splits it into focused subqueries; retrieval reasoning
effort minimal, low (the default) or medium), runs the subqueries in parallel, semantically reranks and merges the
results, and returns extractive content or a synthesized answer with a citation for every claim. It runs **as the
caller**: the person's Microsoft Entra identity rides on every query, so sources that support end-user permissions
(for example SharePoint and Fabric) return only what that person may see, and Purview sensitivity labels are
honored. Permissions apply where the source supports document-level permissions and they are configured. Agents
reach a knowledge base through their toolbox (an MCP endpoint), and the same knowledge base can connect to a Copilot
Studio agent. **Versus traditional RAG** (a common pattern, not a product): in its common form, documents are copied
out into one vector index and their permissions are often lost unless each team rebuilds them, everyone runs the
same search, restricted chunks can come back, citations are an add-on, and every app builds its own pipeline over
stale copies. Well-engineered RAG can enforce access and cite sources; the point is that every app has to build and
maintain that itself. Customer line: *"Build the knowledge once, share it across your
agents, and every answer is cited and trimmed to what the person asking may see."* Keep Foundry IQ distinct from
**Microsoft Foundry** (where agents are built and run) and from **Foundry Hosted Agents** (a runtime). Learn:
https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq

**Work IQ — deeper:** the difference between an agent that knows the facts and one that knows what is going on: the
Teams thread behind the number, the decision made in a meeting, who actually owns the follow-up. It works on behalf of
the signed-in person and respects their permissions. Frame as understanding the state of the work, never "reading
email".

**Web IQ — deeper:** grounds answers in what is true outside the tenant today (a rule, a payer policy, a recall, a
weather or supply event) with publisher-first, citation-ready passages. Use it when the outside world changes the
recommendation; otherwise leave it out.

**Test it in the Web IQ Playground.** In Microsoft's words: "Call Auto to ground a request across the right sources in one
call, or call individual APIs such as Web, News, Images, Videos, Places, or Browse when you want full control."
([Microsoft Web IQ](https://www.microsoft.com/en-us/webiq)) The demo's Web IQ tab ends with **Test it in the Playground**:
one card per vertical in the [Web IQ Playground](https://webiq.microsoft.ai/playground)'s own order (Web, Auto, Videos,
Browse, News, Images, Places; the demo leads with Auto), each with a sample query the builder writes from the demo, the
field it goes into, what to look for and who uses it. The Seller Prep Guide repeats them in section E with the positioning
and the access check (§14), so the seller can run them live before the meeting. It's a link out: the demo never calls Web
IQ. Never state an access or release state, or a price, for Web IQ.

### 3. Microsoft Foundry agents, runtimes and models

- **Foundry Agent Service** runs **prompt agents** (configuration-only: instructions, model, tools) and **hosted
  agents** (the customer's own code and framework — Microsoft Agent Framework, Semantic Kernel, LangGraph or custom
  orchestration — in a managed runtime with an endpoint, a dedicated Microsoft Entra agent identity, scaling,
  session state, observability and versioned lifecycle).
- **Use a hosted agent when** the job needs bring-your-own code or frameworks, custom payloads or protocols,
  long-running or background work, state or files that survive idle periods, explicit compute control, or a
  production path with versioned deployments and observability. Otherwise use a prompt agent.
- **Seller value line (hosted):** *"Your developers keep control of the agent code and framework, while Foundry Agent
  Service runs it in production — identity, endpoints, scaling, state, observability and versioned operations."*
- **Framework or harness (hosted agents):** the hosting library is framework-agnostic, so developers bring Microsoft
  Agent Framework, LangGraph, Semantic Kernel, the GitHub Copilot SDK, the OpenAI Agents SDK, another agent SDK or
  plain code; Agent Framework and LangGraph have documented hosting integrations. Foundry supplies the managed
  runtime, a dedicated Microsoft Entra agent identity, the endpoint (Responses or Invocations protocol), session
  state, scaling and observability. Learn: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents
- **Model choice:** Foundry Models lists more than 10,000 models from OpenAI, Anthropic, Microsoft, Meta, Mistral AI,
  xAI, DeepSeek, Cohere and others (https://learn.microsoft.com/en-us/azure/foundry/concepts/foundry-models-overview). Agents in the demo
  use OpenAI, Anthropic or Microsoft MAI; show the family on every agent card and in Agent Details: for example an
  OpenAI GPT-family model for orchestration and multi-step reasoning, an Anthropic Claude-family model for long
  documents and careful writing, a Microsoft MAI model for high-volume, latency-sensitive classification. The point
  is choice per job without re-platforming: changing a model keeps the instructions, toolboxes, identity, guardrails
  and Agent 365 policies, and the Agent Optimizer proves the trade-off before anything is promoted.
- **Demo honesty:** the HTML is a simulation; never imply a live endpoint, container, identity or deployment exists.

### 4. Foundry Toolbox — how every agent reaches tools and context

A toolbox is a curated set of tools defined once and exposed through a single MCP-compatible endpoint. It signs in
to each tool for the agent (Microsoft Entra ID and OAuth identity passthrough, so agents hold no keys), applies
guardrails to tool inputs and outputs, records activity and is versioned, so tools can change without changing agent
code. It can hold Work IQ, Fabric IQ, Foundry IQ knowledge bases (through their MCP endpoint), web grounding (Web IQ),
MCP servers, OpenAPI tools and agent-to-agent calls, and a tool can require a person's approval before it runs.
Value line: *"Set up secure access once, reuse it in every agent."*

**Organization and use-case toolboxes:** show at least two:

| Toolbox | Scope | Typical tools |
|---|---|---|
| **[Customer] Enterprise Toolbox** | Shared across the organization; owned by the platform team | Work IQ, Fabric IQ (enterprise semantic models), enterprise Foundry IQ knowledge base, Web IQ, common MCP tools (directory, ticketing) |
| **[Use case] Toolbox** | Curated for this workflow; owned by the business process team | The use-case semantic model or ontology, the use-case knowledge base (policies, criteria), action tools to the systems of record (each with **Approval**) |

Agents list the toolbox(es) they call; an agent may call both. Learn: Toolbox in Microsoft Foundry
(https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview).

### 5. Foundry Agent Optimizer — better and cheaper, measured

The agent optimizer in Foundry Agent Service improves prompt agents and hosted agents by evaluating their behavior
against a dataset and evaluators, generating candidate configurations (instructions, skills, tool descriptions,
model selection), scoring every candidate on the same tasks with its token cost, and letting the team promote the
winner (a new prompt-agent version, or an applied configuration that a hosted agent redeploys). For prompt agents
the portal shows a pre-run cost estimate (minimum, estimated, maximum); measured token usage follows the run.
Datasets can be generated from agent traces.

Demo representation: an **Optimize** step after the work is done: dataset (for example 120 cases generated from
traces), evaluators (task adherence, groundedness, policy compliance), candidates (baseline, instruction rewrite,
new skill, model swap to a different family), a chart of quality score against cost per 1,000 runs, the winner
promoted, and a one-line result ("quality 0.71 → 0.92, cost per 1,000 runs −41%"). Always label the run
**"Simulated optimization run — illustrative values."** Learn:
https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview and
https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-costs.

### 6. Where the agents are used — Microsoft 365 Copilot, Teams and Copilot Studio

- Foundry agents can be published to **Microsoft 365 Copilot and Teams**, so people use the same agent in the flow of
  work, grounded in **Work IQ** and answering governed business questions with **Fabric IQ**.
- **Copilot Studio** is where a business team builds and owns its own low-code agents, working in the same flow as
  the Foundry agents, which stay the system of record for their logic, tools and evaluations. Describe a Copilot
  Studio agent simply as a Copilot Studio agent, never as built on Foundry agents.
- **Copilot starts with the customer's own data, with no agent.** With Microsoft 365 Copilot, people ask a question
  in plain words; Copilot searches for the relevant Power BI reports and uses the semantic models underneath to answer
  (Fabric IQ in Microsoft 365 Copilot). It uses the person's existing permissions, including row-level security (RLS)
  and object-level security (OLS). The answer does not stop at the numbers: Copilot interprets and reconciles them with
  **Work IQ**, which gives a more complete picture for the decision. The conversation carries the most restrictive
  sensitivity label of what it used, and each cited item shows its own label. This is talk to your data on existing
  semantic models, not an agent calling a toolbox, and it is what the customer gets with Microsoft 365 Copilot today.
  Line to use: *"Before you build anything, Copilot answers from the semantic models you already trust, with your
  security and your labels. Agents take it from there."*
- **Then the agents do the work in Copilot** in at least two more turns: several agents working (each step shows the
  **agent**, A2A when the chat agent called a specialist, the **toolbox** and **IQ tool**, **what it found** with its
  citation, and the honest time), a **Fabric IQ chart**, and an action: a drafted Teams post or email in an **action
  card** that is sent only when the person selects Post or Send. Thinking runs live and **folds into one line** when the
  answer is ready ("Reasoning for 18s", or "Reasoning for 6m 49s" for agent work). **References stay collapsed** until
  opened (Citations with type icons and labels, then More); each citation opens to its **details**. Sources are
  labeled simulated.
- **A Teams channel:** people @mention a Foundry agent in a channel; it shows a live progress card with the time worked,
  then answers in the thread with a card (what it found, the key facts, the sources, up to three actions). An approval
  posts the follow-up. Work IQ is in scope: it is an internal channel.
- **A customer website assistant:** a page in the style of the customer's public site, personalized for one signed-in
  person, with a chat button at the bottom right that answers from that person's records and published policy,
  launches a short guided flow and hands off to a person. No Work IQ.
- **A voice agent:** a natural-sounding voice line built with voice agents in Microsoft Foundry (speech-to-speech, or
  cascaded: recognition, a language model and a voice), with a live transcript, tool calls, a specialist agent in the
  background or a warm hand-off, the trace and the agent's setup (personality, tone, goal, guardrails). The demo speaks
  with the browser's most natural voice, or shows captions, and labels it a synthetic preview voice: the live agent
  speaks with an Azure Speech HD voice (for example Ava Dragon HD Latest), which sounds far more natural. For a
  customer line, no Work IQ.

### 7. Microsoft Agent 365 — the control plane alongside the platform

Agent 365 is **not an IQ layer** and sits **alongside** the Microsoft IQ Platform: it observes, governs and secures
every agent wherever it was built — registry and inventory, ownership and lifecycle, access policies, and protection
with Microsoft Entra, Purview and Defender. Positioning line: *"Agents need to be managed with the same rigor as users,
apps and devices. Agent 365 is how we do that."* Do not claim Agent 365 governs every third-party agent today.

### 8. Competitive positioning (seller hypotheses, validate before use)

Lead with the customer's use case, never with compete. Acknowledge the incumbent's strengths, then move the
evaluation to **where the customer's context lives, who governs it and how it is reused**.

| Customer has | Position | Seller next step |
|---|---|---|
| **AWS** | An extension or alternative for the business-context and reuse gap, not an automatic replacement. Show Microsoft work context, Fabric business semantics and Foundry knowledge grounding one reusable agent, with model choice and permission-aware access. | Compare one representative workflow against the current architecture on grounding, reuse, governance, engineering effort and measured total cost. Confirm cross-cloud integration needs. |
| **Google** | Acknowledge the agent-platform investment. Lead on the depth of permission-aware organizational intelligence across Microsoft 365, business data, knowledge and the web, and reuse across employee and developer surfaces. Do not claim Google lacks connectors or controls. | Run a side-by-side evaluation with the same sources, user permissions and task set; validate quality, provenance, integration effort and economics. |
| **Palantir** | Use business semantics, contextualized operational knowledge and reusable skills as the evaluation frame. Do not claim ontology alone differentiates Microsoft; coexistence may be the right start. | Pick one operational decision workflow; compare semantic grounding, actions, human approval, reuse and effort. |
| **Glean** | Move from finding information to reusing governed organizational context in agents and workflows. Do not call Glean search-only. | Test one knowledge-to-action scenario on citations, access fidelity, business-data grounding, workflow completion and cost. |
| **A data platform with its own agents (Snowflake, Databricks)** | Neutral: those agents see their own platform; the Microsoft IQ Platform brings the full business context — work, semantics, knowledge, web — to every agent and can call platform data through the toolbox. Do not name or position against any specific data-platform agent product. | Map where the semantic layer lives today (often Power BI) and show it extended into agents with Fabric IQ. |

Guardrails: no "no other platform" claims; no claims of beating a rival on price or accuracy without a head-to-head
test; internal win figures stay in the guide and are marked internal.

### 9. Buyer signal routing — which IQ leads

| Customer signal | Lead | Why |
|---|---|---|
| "We have lots of data but can't act on it." | Fabric IQ | Semantic models and operations agents close the loop from insight to action. |
| "Our knowledge is trapped in documents." | Foundry IQ | Knowledge bases with agentic retrieval make policy agent-ready, with citations. |
| "Context gets lost between teams." | Work IQ | The work graph surfaces commitments and decisions that no system recorded. |
| "We are always last to know when the regulator, payer or supplier changes something." | Web IQ | Cited public passages update the recommendation the day the signal lands. |
| "Our agents give generic or conflicting answers." | Microsoft IQ Platform | Shared, governed context reused by every agent (Amplify your intelligence indicators). |
| "We need to build custom agents." | Foundry Agent Service | Prompt and hosted agents, model choice, toolboxes, evaluation and optimization. |
| "Our business users want to build too." | Copilot Studio agents in the same team | Makers build and own their agent in Copilot Studio, in the same flow as the Foundry agents. |
| "How do we govern hundreds of agents?" | Agent 365 | Observability, governance and security alongside the platform. |
| "We already have Power BI. Can people just ask it questions?" | Fabric IQ in Microsoft 365 Copilot | Copilot answers from the semantic models they trust, with their RLS, OLS and labels, before any agent is built; then agents take the next step. |
| "Our members, patients or customers want answers on the website and on the phone." | Customer website and voice agents on Foundry | The same agents and governed data in the channels customers use, without Work IQ. |
| "AI costs are climbing." | Agent Optimizer + Fabric IQ | Optimizer finds a cheaper model or tighter instructions at equal quality; Fabric IQ answers governed data questions without a separate custom architecture. |

### 10. Pain points by persona (Prep Guide Section C)

**TDM:** keeping pace without a long-term AI strategy; legacy modernization; AI security, compliance and governance
(prompt injection, oversharing); moving from pilot to production; avoiding fragmentation and lock-in.
**BDM:** finding ROI-driving use cases; compliance and trust; organizational and IT misalignment; AI must move
revenue or operating metrics.
**Developer / data scientist:** velocity and technical debt; model selection and customization; agent orchestration
and debugging; observability and cost.

### 11. Value translation (customer language)

| Capability | Say | Metric it moves |
|---|---|---|
| Fabric IQ semantic models and ontology | "One agreed definition of [entity]; every agent uses the same truth." | Decision cycle time, reporting rework |
| Fabric IQ operations agents | "Agents act on live business signals, not just report on them." | Response time, SLA compliance |
| Foundry IQ knowledge bases | "Every answer follows the current policy, with the citation." | Rework, audit findings, time to competency |
| Work IQ | "The agent sees who cared, who pushed back and what was decided." | Coordination time, escalation lead time |
| Web IQ | "When the outside world changes, the recommendation changes the same day, with the source." | Decision freshness, compliance risk |
| Foundry Toolbox | "Secure access is set up once and reused by every agent." | Integration effort, time to the next agent |
| Agent Optimizer | "The agent gets measurably better and cheaper before it scales." | Quality score, cost per 1,000 runs |
| Microsoft 365 Copilot finale | "People use the same agent where they already work." | Adoption, time to value |
| Agent 365 | "You know what agents exist, what they can do and who approved them." | Audit readiness, risk |

### 12. Persona emphasis

| Persona | Lead with | Emphasize | Compress | Tie outcome to |
|---|---|---|---|---|
| CIO / CTO | Platform strategy, Agent 365 | Architecture, toolboxes, model choice, hosted agents | Detailed findings | "How does this fit your AI platform roadmap?" |
| CFO / finance BDM | Cost of today's process | Fabric IQ governed numbers, Agent Optimizer cost curve, measured outcome | Architecture detail | Value case, pilot cost, AI Flex Plan (guide only) |
| COO / LOB VP | A workflow from their world | The optional replay phases, the aha, the approval | Deep technical detail | "Which process first?" |
| CDO / Chief Data | Fabric IQ, governance | Semantic models, ontology, lineage, Microsoft 365 Copilot finale on governed data | Copilot Studio detail | "How does this extend what you built in Fabric and Power BI?" |
| CMIO / CNO / clinical leaders | Burden and safety | Work IQ context, policy citations, human approval | Model detail | "Which team gets time back first?" |
| CISO / compliance | Trust controls | Identity per agent, toolbox guardrails, approvals, Agent 365, citations | Agent pattern detail | Threat model and audit walkthrough |
| Developers / platform team | Build and run | Hosted agents, toolboxes, models, optimizer, evaluations | Vision narrative | "What would a pilot architecture look like?" |

### 13. FY27 Conversations and Frontier discovery (Prep Guide A, C, E, K)

There are eight Conversations. **Frontier:** AI in the flow of human ambition · Ubiquitous innovation · Amplify your
intelligence · Establish a trusted and secure platform for AI. **Core:** AI-ready productivity & security for every
employee · Agentify your business processes · Modernize with confidence · Build a unified, governed data and AI
estate.

- **Lead Conversation for Microsoft IQ Platform demos:** usually **Amplify your intelligence** (better agent decisions
  from shared context). Use **Ubiquitous innovation** when the story is building, scaling and governing agents, and
  **Build a unified, governed data and AI estate** when the data foundation is the blocker.
- **Entry-point Conversation:** from the Frontier deck's vertical cue mapping (`references/frontier-discovery-
  questions.md`). Name the cue that triggered it. Example: MedTech "complaint intake, device support … → Agentify your
  business processes"; Provider "reduce administrative burden … → AI in the flow of human ambition".
- Record one lead and at most one attach, the selected customer outcome and KPI, the rationale, the evidence and two
  or three validation questions. Microsoft adoption and consumption are seller indicators, separate from the
  customer outcome. Never let this mapping change the selected use case.

```text
FY27_SELLER_CONTEXT = { leadConversation, entryPointConversation, triggeringCue, selectedCustomerOutcome,
  successMetric, scenario, rationale, motionStage, evidenceRefs, validationQuestions }
```

### 14. Release status register (Prep Guide only; verify before quoting)

Record each capability the demo shows with its status and the date you checked it, for example Fabric IQ in Copilot
Chat (GA; ontology in preview, including generating an ontology from semantic models), Work IQ APIs (GA, billed in
Copilot Credits), Foundry hosted agents (GA; the Python Agent Framework hosting package
is prerelease), hosting integrations for Agent Framework and LangGraph, the Foundry model catalog (more than 10,000
models), Foundry Toolbox, Agent Optimizer (GA since October 2026; at Ignite 2026 Insights and multi-turn evaluation are GA, while human annotation, rubric evaluators, sending Insights findings to the optimizer, skill optimization and cost optimization are in preview; Foundry blog, 24 Nov 2026), Agent 365 (GA May 2026), Foundry IQ Serverless (GA announced for December 2026 in the Foundry IQ blog of 17 Nov 2026), Foundry IQ
(some features GA and others preview, by API version; query planning, answer synthesis and the retrieval reasoning
effort setting in preview; the Fabric IQ ontology knowledge source in preview; Work IQ and Fabric data agent sources
per the Foundry IQ positioning, to confirm). Also record Foundry voice agents (generally available, with SIP and telephony campaigns, post-call delivery, GPT-Live sessions and voice monitoring and evaluation still in preview; checked on Microsoft Learn on 27 Nov 2026) publishing Foundry agents to Microsoft 365 Copilot and Teams (documented on Microsoft Learn), the Foundry Dev Pack and Foundry CLI (`azd ai`, GA), and Work IQ and Fabric IQ in Foundry Toolboxes (preview), all per the Foundry Ignite 2026 blog of 24 Nov 2026. Never show these tags in the demo, including the Foundry IQ tab.

**Web IQ is the exception: never record an access or release state, or a price, for Web IQ, its APIs or Scopes**, anywhere in the Prep Guide (the published states conflict). Give it one row, `Web IQ (Auto and the Web, News, Images, Videos, Places and Browse APIs, with Scopes)`, with the status `Check the current access on the Web IQ page before you offer it.` and `checked` `Before every offer`; the builder shows that line, with a link to the Web IQ page, on every row that starts with "Web IQ", and warns when a row says anything else. The same line leads the Web IQ block in section E.

---
### 15. Apps That Matter (ATM) — Light Framing Only

**Optional enrichment**: use the current `knowledgeiq/apps-that-matter/` MOC, cross-industry file, selected industry file, and relevant execution playbook before finalizing ATM alignment, offers/programs handoffs, or IP asset suggestions.

**What ATM is**: Apps That Matter is Microsoft's structured program for identifying, positioning, and implementing AI agent solutions that transform real business processes. It provides four things:

1. **Solution Maps** — 30+ industry-specific process maps identifying where AI agents can intervene, across **7 verticals** (Cross-Industry, FSI, HLS, Manufacturing, RCG, Telco/Media, Energy).
2. **Workshops** — customer-facing envisioning and technical architecture sessions.
3. **Playbooks** — seller execution guides with programs, offers, IP, and compete intelligence.
4. **Discovery tools** — questionnaires and qualifying frameworks.

**ATM methodology** (one line): *Map the end-to-end business process → identify agent intervention points → decompose into "agentable jobs" → map data requirements → design agent architecture → deploy via solution accelerators.*

This skill is **aligned with that methodology** (especially the "agentable jobs" decomposition, which is exactly what the Agentic Loop Key Steps do — see §16). But this skill **does not propose an ATM prep gate** and does not require an ATM map to be pre-selected. Instead, we use ATM **only as a light framing tag** to help the seller connect the multi-agent demo to an industry-recognized archetype and to pair with the seller's existing motion content, workshops, or accelerators.

**How to align to ATM (with graceful fallback)**:

1. **Preferred — inlined catalog below**: tag the use case against the inlined ATM Solution Map Catalog in this section.
2. **If a local ATM knowledge folder happens to exist** in the user's host workspace (for example, an "apps-that-matter" folder under a knowledge base directory the host agent can read), it MAY be consulted as an optional enhancement to enrich the map description. This is **optional only** — the inlined catalog in this section is sufficient and is the source of truth for this skill. Never fail or block the workflow if no such folder is present.
3. **If neither produces a clean match**, fall back to **WorkIQ + customer context** (recent meetings, emails, Teams threads, shared docs, Dynamics 365 Sales opportunity name and notes) to align the use case to the closest ATM-shaped solution play or map. Describe the alignment in Prep Guide Section A in plain language (e.g., *"Closest ATM-shaped play: Claims Processing (FSI) — based on recent WorkIQ signals from claims-operations stakeholders."*).
4. **If nothing fits**, label the scenario as **"Custom multi-agent scenario with no direct ATM map equivalent"** in Section A. Do not force a fit.
**How to infuse**:
- After the use case is chosen, note the closest ATM solution map in **Prep Guide Section A** (one line: *"This multi-agent experience aligns with the Apps That Matter solution map: **[Map Name]** ([Industry])."*).
- If no map cleanly fits, say so — *"This is a custom multi-agent scenario with no direct ATM map equivalent."* Do not force a fit.
- Where the seller has existing ATM motion content for the tagged map (workshops, accelerators, compete battle cards, pitch decks), mention it in **Prep Guide Section F (Offers & Programs)** and **Section G (IP Assets)** — the skill does not generate that content, it just hints at the handoff.

#### ATM Solution Map Catalog (for quick tagging)

**Cross-Industry** (most teams, any industry)
- Customer Service Operations — contact center automation, case routing, knowledge retrieval, sentiment analysis, resolution prediction.
- IT Operations — incident management, monitoring, change management, service desk, capacity planning.
- Finance Operations — invoice processing, expense management, financial close, audit prep, cash-flow forecasting.
- HR Operations — recruiting, onboarding, employee experience, benefits admin, workforce planning.
- Sales Operations — lead scoring, pipeline management, forecast accuracy, proposal generation, compete intelligence.

**Financial Services (FSI)**
- Commercial Lending — loan origination, credit assessment, document verification, covenant monitoring, portfolio management.
- Wealth Management — client onboarding, portfolio analysis, compliance checking, research synthesis, advisor enablement.
- Claims Processing — FNOL intake, damage assessment, adjudication, fraud detection, settlement optimization.
- Fraud Detection — transaction monitoring, pattern recognition, alert triage, investigation assistance, regulatory reporting.
- Regulatory Compliance — policy interpretation, change tracking, compliance monitoring, audit preparation, reporting automation.

**Healthcare & Life Sciences (HLS)**
- Clinical Documentation — ambient clinical intelligence, note generation, coding assistance, prior authorization, clinical decision support.
- Drug Discovery — target identification, molecule screening, clinical trial design, literature review, regulatory submission.
- Patient Engagement — appointment scheduling, care navigation, symptom checking, follow-up automation, health literacy.
- Revenue Cycle Management — claims submission, denial management, coding optimization, payment processing, financial counseling.
- Clinical Trials — patient recruitment, protocol optimization, adverse event monitoring, data management, regulatory compliance.

**Manufacturing & Mobility**
- Quality Management — defect detection, root cause analysis, SPC monitoring, supplier quality, compliance documentation.
- Supply Chain Optimization — demand forecasting, inventory optimization, supplier management, logistics planning, risk mitigation.
- Predictive Maintenance — equipment monitoring, failure prediction, maintenance scheduling, spare parts optimization, downtime reduction.
- Product Design — design optimization, simulation, materials selection, cost estimation, compliance checking.
- Factory Operations — production scheduling, workforce management, energy optimization, safety monitoring, throughput optimization.

**Retail & Consumer Goods (RCG)**
- Personalized Shopping — product recommendations, dynamic pricing, customer segmentation, search optimization, visual search.
- Supply Chain — demand planning, inventory allocation, fulfillment optimization, vendor management, waste reduction.
- Store Operations — workforce scheduling, loss prevention, planogram compliance, customer flow analysis, checkout optimization.
- Demand Forecasting — seasonal prediction, promotion impact, new-product forecasting, external factors, scenario modeling.
- Product Discovery — content generation, attribute extraction, catalog enrichment, review synthesis, trend identification.

**Telco & Media**
- Network Operations — fault detection, capacity planning, performance optimization, security monitoring, self-healing networks.
- Customer Experience — churn prediction, next-best-action, complaint resolution, service personalization, proactive outreach.
- Content Optimization — content recommendation, ad placement, audience segmentation, performance analytics, rights management.
- Billing & Revenue — usage analytics, fraud detection, revenue assurance, pricing optimization, contract management.
- Field Service — work-order optimization, technician routing, first-time-fix prediction, parts forecasting, remote diagnostics.

**Energy & Resources**
- Field Operations — remote monitoring, inspection automation, worker safety, compliance tracking, asset utilization.
- Asset Management — lifecycle management, condition monitoring, reliability engineering, investment planning, decommissioning.
- Trading & Risk Management — market analytics, portfolio optimization, risk modeling, regulatory compliance, settlement.
- HSE (Health / Safety / Environment) — incident management, hazard identification, environmental monitoring, compliance reporting, training.
- Supply Chain — material procurement, logistics optimization, inventory management, supplier risk, demand forecasting.

**Travel, Transportation & Logistics** (airlines, rail, freight, shipping)
- Disruption Recovery — irregular operations, rebooking and reaccommodation, crew and asset recovery, customer care and refunds, recovery planning.
- Operations Control — on-time performance, turn management, crew legality and rostering, fleet and asset readiness, station coordination.
- Maintenance Release — work-package planning, deferred defects, parts availability, airworthiness or safety records, return to service.
- Shipment Exceptions — delay and damage claims, customs holds, capacity rebalancing, customer notifications, carrier coordination.
- Discovery questions: `frontier-discovery-questions.md` has no airline section. Combine *Travel and Hospitality* (the customer journey) with *Transportation and Logistics* (on-time performance, disruption, network operations) and say so in Section C.

**What ATM framing is NOT used for in this skill**: selecting the use case (the user and buyer signals drive that), gating the demo, ranking maps, or building a separate ATM strategy brief. Those belong to a different skill.

### 16. Agentic Loop build handoff

Use the scenario-driven contract and the seller-only handoff reference linked from SKILL.md.
The renderer generates SDD/Rapid prompts and per-agent instructions from DEMO.
The curated agent roster is authoritative, including split/merge rationale and typed dependencies.
Review compatibility with the portal's hosted Copilot SDK backbone; do not silently change runtimes.
IQ Accelerator remains complementary. Copying a prompt is not build or deployment approval.

### 17. Industry × IQ Data Source Reference (for the IQ coverage matrix)

**Optional enrichment**: resolve the current Fabric IQ source through the connected KnowledgeIQ catalog plus the relevant `knowledgeiq/apps-that-matter/` industry file before finalizing industry-specific data-source examples.

| Industry | Fabric IQ (business data) | Foundry IQ (knowledge) | Work IQ (Microsoft 365) | Web IQ (public web, when used) |
|---|---|---|---|---|
| Financial Services | Transaction ledgers, risk scores, AUM, portfolios | Regulatory filings, compliance docs, market analysis | Client emails, advisor meeting notes, committee discussions | SEC/regulator filings, central-bank releases, market data sites, ratings-agency notices, earnings news |
| Manufacturing | BOM data, production schedules, supplier scorecards | Audit reports, engineering change notices, quality manuals | Procurement emails, supplier meeting transcripts, RFQ threads | Supplier press releases, tariff/sanctions updates, commodity price feeds, logistics/port disruption news |
| Healthcare / Life Sci | Patient records, risk scores, care gaps, labs | Clinical guidelines, protocols, research | Provider emails, care coordination, referral notes | FDA/EMA notices, public clinical-trial registries, public-health bulletins, payer policy updates |
| Retail / CPG | CLV, purchase history, churn risk, inventory | Product reviews, market research, brand guidelines | Customer service emails, campaign coordination | Competitor pricing/news, social trend reports, public review aggregators, recall and safety notices |
| Telecom / Media | Network telemetry, SLA metrics, capacity | Troubleshooting guides, RCA docs, vendor specs | NOC chats, escalation emails, change management | Vendor security advisories, spectrum/regulatory rulings, public outage trackers, content-rights news |
| Energy / Utilities | Asset utilization, maintenance metrics, outages | Safety manuals, inspection logs, regulatory standards | Field crew messages, dispatch emails, incident reports | Regulator orders, weather feeds, commodity prices, environmental notices, public grid/incident reports |
| Travel / Transportation / Logistics | Schedules, bookings, fleet and asset status, crew rosters, shipments | Operating procedures, maintenance manuals, customer care and refund policies | Operations control threads, station and depot chats, shift handovers | Transport regulator rules and notices, weather feeds, airport or port status, public disruption news |
| Public Sector | Case records, eligibility data, processing times | Policy docs, regulation guides, precedents | Citizen correspondence, inter-agency emails, case notes | Open-data portals, gazette/legislation feeds, court rulings, public news about programs |
| Education | Student engagement, giving history, career stage | Alumni profiles, event feedback, campaign materials | Outreach emails, event coordination | Accreditation updates, public funding announcements, demographic and labor-market data |
| Nonprofit | Donor scores, giving history, program metrics | Grant apps, impact reports, donor research | Donor emails, board meetings, outreach coordination | Public grant calls, regulator filings of peer NGOs, news about beneficiary regions |

## IQ Infusion Playbook (Mandatory)

### Coverage rule

Every demo must:

1. Include at least one agent whose findings visibly come from **Fabric IQ** (governed business data).
2. Include at least one agent whose findings visibly come from **Foundry IQ** (policy or knowledge, with citation).
3. Include at least one agent whose findings visibly come from **Work IQ** (people, commitments, decisions).
4. Include **Web IQ** when a live outside signal changes the answer; then at least one finding shows the source
   domain and retrieval time, and the passage is real (see Data Sources). Never use Web IQ to cover a missing
   internal layer.
5. Show IQ badges on every agent card, the toolbox each agent calls, its runtime and its model family.
6. Have exactly one "Powered by" tour stop per IQ the demo uses.
7. Include at least one human-in-the-loop decision between **Coordinates** and **Executes approved work**.
8. Open the **knowledge popup** from at least one finding and from the chat.
9. Close with How it works (the Microsoft IQ Platform first, then agents working together, Fabric IQ from semantic
   models to ontology, Foundry IQ knowledge agents can trust, harness and models), then the Agent Optimizer, then Microsoft 365 Copilot (the data question first, then the agents) and the other
   experiences built — never open with architecture.

### Step 1 — Map the use case's context

List every source and classify it: Fabric IQ (semantic models, ontology, OneLake, systems of record mirrored or
shortcut), Foundry IQ (policies, procedures, criteria, contracts — as knowledge bases), Work IQ (threads, meetings,
commitments, owners), Web IQ (public rule, policy, notice or event pages). Decide the two toolboxes and which tools
sit in each.

### Step 2 — Design agents around the optional replay phases

Agents map to the playbook's optional replay phases. Name agents by the job they do, in the customer's language.

| Step | Typical agent job | Typical IQ | Typical runtime and model |
|---|---|---|---|
| 1 **Investigates** | Find the exposure: which records, how much revenue, time or risk | Fabric IQ (+ Web IQ signal) | Prompt or hosted agent · OpenAI or MAI |
| 2 **Develops alternatives** | Compare options against approved policy and criteria | Foundry IQ (+ Fabric IQ) | Prompt agent · Anthropic for long documents |
| 3 **Coordinates** | Find owners, prior commitments and open threads; prepare targeted messages | Work IQ | Prompt agent · OpenAI |
| — **Human decision** | Approve, revise or reject the plan | — | — |
| 4 **Executes approved work** | Prepare and submit the approved changes and communications for review | Fabric IQ actions (approval-gated tools) | Hosted agent · OpenAI (orchestration) |
| 5 **Monitors** | Produce the daily summary and action tracker; watch for new signals | Fabric IQ + Work IQ (+ Web IQ) | Hosted agent (long-running) · MAI |

A demo has a use-case-driven number of agents (2 to 10; phases are not agent quotas). At least one is a Copilot
Studio agent (often the one people talk to in Teams), and at least one is a Foundry agent.

**Choose the orchestration pattern from how the work flows,** not from the example: `sequential` when each step needs
the last; `concurrent` when independent specialists read different sources at once and one agent joins the results;
`handoff` when ownership moves with the case; `group-chat` when agents must argue the options out in one thread;
`magentic` for open-ended work where a manager keeps a task ledger and re-plans; `manager` when a coordinating agent
sends specialists out and decides what reaches the person; `combined` when the work before the decision has parts that
need different patterns (one `segments` entry per part; approved work always runs in order, so a parallel read followed
by approved work is plain `concurrent`). These are the Microsoft Agent Framework orchestrations. Say why in `patternWhy`; see
*Team design* in `EXPERIENCE_CONTRACT.md`.

### Step 3 — Make IQ handoffs visible

Good: "Exposure scored from the Claims semantic model (Fabric IQ) → checking the current payer criteria (Foundry IQ)".
Good: "CMS rule passage retrieved (cms.gov, 09:14) → re-ranking the queue against internal data (Fabric IQ)".
Bad: "Passing to next agent", "Found something on the web".

### Step 4 — Validate coverage

- [ ] Fabric, Foundry and Work IQ each have their own visible findings; Web IQ too when used, with domain and time
- [ ] Every agent card shows IQ badges, toolbox, runtime and model family; the team has at least one Foundry agent
      and at least one Copilot Studio agent
- [ ] Two toolboxes are shown (enterprise and use case) and each agent's tools match its IQ badges
- [ ] One "Powered by" stop per IQ used; knowledge popup reachable from a finding and from chat
- [ ] Human decision exists and changes state; Monitor step updates a dashboard KPI
- [ ] How it works opens on the Microsoft IQ Platform (toolboxes, model families, hosted vs prompt agents, harness
      per agent, Agent 365 alongside) and shows the agents working together, the Fabric IQ ontology generated from
      named semantic models, the Foundry IQ knowledge base answering as the caller, and harness and model choice
- [ ] Agent Optimizer step and Microsoft 365 Copilot finale are present and labeled simulated

### Enhancement patterns (when a required layer is missing)

| Missing | Add | Example |
|---|---|---|
| Fabric IQ | A scoring or exposure agent over the use-case semantic model | "Queue Scoring Agent ranks cases by days-to-deadline and dollars at risk." |
| Foundry IQ | A policy or criteria agent over a knowledge base | "Criteria Agent checks the current medical policy and cites the clause." |
| Work IQ | A coordination agent over the work graph | "Care Team Context Agent finds the open thread with the physician office." |
| Web IQ (when it matters) | A signal agent that grounds in a real public page | "Rule Watch Agent cites the CMS rule page and the date it was retrieved." |

Enhancements must be useful, never decorative: an agent that "found no relevant emails" is worse than none.

# The Seller Prep Guide (grouped sections, A to N data)

Reference file of the **microsoft-iq-field-experience-builder** skill. Read it in full before you write the Seller Prep Guide (Phase 3.5); `build_guide.py` checks the guide against it and against the demo. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Layout: three groups, collapsible sections
- Seller Prep Guide (Sections A–N)
  - Feedback section (Seller Prep Guide only)
  - `GUIDE` data (for `build_guide.py`)
  - Section D quality gate
  - Section F — AI Flex Plan and offers (as of 22 Nov 2026, as the builder prints it; confirm at aka.ms/AIFlexPlan before quoting)
  - Section G — lead with the two build paths
  - Section I — coaching essentials

---

## Layout: three groups, collapsible sections

`build_guide.py` renders the guide like the customer Demo Guide: a cover (the conversation and KPI, the agents, the human decision and the value range), a sticky grouped navigation with **Expand all** and **Collapse all**, and numbered sections that open on demand (the executive summary starts open).

| Group | Sections (number · data) |
|---|---|
| **Account and opportunity** | 1 Executive summary (A) · 2 Opportunity context (B) · 3 Usage, last six months (J) · 4 Offers and programs (F) · 5 Customer proof points (H) · 6 Competitive edge (L) |
| **Discovery, demo prep and coaching** | 7 Discovery questions (C) · 8 Demo walkthrough and operator script (D) · 9 Strategy and positioning (E) · 10 Coaching (I) |
| **Make it real** | 11 Value and ROI (generated) · 12 Agent blueprint (generated) · 13 How to make this real: two build paths (generated, with G) · 14 Next customer decision (K) · 15 Architecture, runtimes and governance (M) · 16 Microsoft Learn library (generated) |

A fourth navigation group, *Feedback*, opens the collapsed feedback section. The letters below name the `GUIDE` data each section uses. The Agent blueprint and the build paths are generated; `N` only carries the Agentic Loop readiness (ready or clarify first, with what to settle), which shows at the top of the Agentic Loop path.

**From an account brief.** When `scaffold.py --account-brief` wrote `P` and `W` into guide.json, *Account and opportunity* opens with 1 Executive summary (A), 2 Account positioning (P) and 3 Your Work IQ context (W), and every later section moves down by two. The scaffold also fills the account parts of A (snapshot, lead IQ, the use cases considered with their evidence), B (open IQ milestones, usage headline), J (six months of ACR by service), C (the questions to ask first), E (the talk track, after the platform line), I (the objections, first) and K (the engagement path). Keep them, and rewrite the rest for the use case. P and W are Microsoft Confidential, marked Internal in the email composer, and never reach the demo.

## Seller Prep Guide (Sections A–N)

A separate standalone HTML file for the seller, never the customer. Same agent names, record IDs, numbers and
control labels as the demo. No NDA banner is needed. Release status, prices and offers appear only here, each with
the date checked. Web IQ is the exception: never state an access or release state, or a price, for Web IQ, its APIs or
Scopes, in any section; write `Check the current access on the Web IQ page before you offer it.` instead (§14 in
`references/microsoft-iq.md`).

| Section | Title | Content |
|---|---|---|
| **A** | Executive Summary | Customer snapshot (TPID, vertical, segment), target persona, the selected use case and why it was chosen (the opportunity or cue that seeded it), lead IQ, the one-line Microsoft IQ Platform narrative in the customer's terms, the FY27 lead and entry-point Conversation with the triggering cue, the customer outcome and KPI, ATM tag (§15), and the use-case options considered. |
| **B** | Opportunity Context | Open MSX opportunities relevant to the use case (name, stage, solution area, play, pipeline), and a usage headline from Section J (Foundry ACR, Fabric ACR, Power BI MAU, Microsoft 365 Copilot seats). Gap message when a source fails. |
| **C** | Discovery Questions | From `references/frontier-discovery-questions.md`, **verbatim**: the vertical's general and compete questions (or the named persona's questions), the cue → use case → entry-point Conversation that applies (with the cue heard), the Amplify your intelligence hero questions (p.256) and indicators to listen for (p.266), and the platform questions: "Where is the customer already getting value?", "What context is missing to deliver a business outcome?", "Which missing IQ unlocks the next outcome?", plus which Power BI semantic models the business already trusts for this use case (and who owns them), where the policies and knowledge for this process live and who may see which parts, and which agent frameworks and models their developers use. Prioritize 6–8 to ask, each with what to listen for. When you quote, join the PDF line breaks (a line that ends mid-sentence or on a dash continues on the next line) and change no words. |
| **D** | Demo Walkthrough and Operator Script | Minute-by-minute scenes. Each: **Time · Seller says · Seller clicks/shows · Expected UI · Why it matters · Pause / customer question · Recovery · Transition.** Journey: dashboard → record → launch → Investigates → Develops alternatives → Coordinates → knowledge popup → human decision → Executes → Monitors (KPI update) → chat → How it works (Microsoft IQ Platform → agents working together → Fabric IQ from models to meaning → Foundry IQ knowledge agents can trust → harness and models) → Agent Optimizer → Microsoft 365 Copilot (the data question, then the agent turns) → the Teams channel, the customer website and the voice agent when built → close on the outcome and next decision. Exact labels, record IDs and agent names. |
| **E** | Strategy and Positioning | The Microsoft IQ Platform story for this customer: **always Foundry agents, consumed where people work** (Microsoft 365 Copilot and Teams; business teams build and own Copilot Studio agents that work in the same flow); the toolboxes; model choice and harness flexibility (any framework for hosted agents, more than 10,000 models, the same identity, toolboxes and governance); hosted vs prompt agents and why; Fabric IQ from the customer's semantic models to an ontology; Foundry IQ as knowledge agents can trust (one knowledge base shared by many agents, answers cited and trimmed to the caller, versus traditional RAG); the Agent Optimizer; Agent 365 alongside; the FY27 Conversation rationale; what the demo proves. Then a **Microsoft IQ launch assets** panel (internal, from the launch sales playbook draft, November 2026): the IQ Use Case Catalog (IQ Central), Industry Activation Map, Microsoft Copilot Scenario Library, Frontier Discovery Questions, the Microsoft IQ Use Case Repository and the Amplify Your Intelligence workshops; the industry IQ demos to land the first use case (the customer's industry highlighted); Land, Expand, Industrialize; the four IQs; opening with Copilot on their Power BI data; the ideal customer; expanding from what they already run; and say-it-right guardrails. The builder adds it. |
| **F** | Offers and Programs | **AI Flex Plan** details (below), agent credits, Frontier Accelerate, complementary resources, IQ commercial notes; each with "as of" date and eligibility. Never in the demo. |
| **G** | IP Assets and Accelerators | **Lead with two paths to a real build:** the **IQ Accelerator** (with industry packs) and **Agentic Loop** (below). Then the ready-made Microsoft IQ demos that match the vertical, the industry resources and the product documentation behind the demo, each hyperlinked to its content. |
| **H** | Customer Proof Points | Public or authorized wins that match the outcome, industry and IQ contribution. A pointer is not a proof point until read. Internal figures are marked internal. |
| **I** | Coaching | **Lead with:** "We build your agents once in Microsoft Foundry and put them where your people want to work, in Microsoft Copilot and Teams. Your business teams build and own their Copilot Studio agents, working in the same flow." Then pre-demo, during-demo and post-demo coaching, the three questions to rehearse, and AI-maturity framing. |
| **J** | Usage (six months) | Foundry ACR, Fabric ACR, Power BI MAU and Microsoft 365 Copilot seats by month, with the model each month came from, small bar charts and a two-line read-out. Usage only — no quota, targets or attainment. |
| **K** | Next Customer Decision | Ask for two things: (1) **a walkthrough of the IQ Accelerator or Agentic Loop** to see these agents actually working on the customer's scenario, and (2) **an IQ Workshop** to go deep on their specific use case (data, knowledge, owners, test questions, success measure). Name who to invite, what to prepare and the follow-up. Do not imply anything is booked. |
| **L** | Competitive Edge | Rows from §8 only for competitors actually present (opportunities, WorkIQ or research). Never mention Genie. |
| **M** | Architecture, Runtimes and Governance | The Microsoft IQ Platform view of this demo: channels, agents (runtime and why, harness and why, model and why), the two toolboxes (tools, IQ, sign-in, approval), the IQ sources, Foundation controls, Agent 365 alongside, and the release status register (§14) with dates checked. |
| **N** | Agentic Loop Build Handoff | Mostly generated: the Agent blueprint (section 12) and Path 2 in *How to make this real* (section 13) carry the SDD and Rapid prompts, the per-agent instruction drafts, typed orchestration and explicit approval gates from DEMO. You write only `N.readiness` (`ready` or `enhance`), `N.why` and, for `enhance`, `N.clarify`; they show at the top of the Agentic Loop path. |
| **P** | Account Positioning (from an account brief) | Written by `scaffold.py --account-brief`; never by hand. The archetype, tier and entry IQ with its question, the opener, the five layers against their bars, usage across services with each value's source and period, the plays the usage opens, the IQ patterns that fit (release states per capability), the value of the other IQs, the commercial motions in order (dated; confirm before quoting), the engagement path (Technical Workshop module, then Demonstrate, Validate and Scale) and the next steps. |
| **W** | Your Work IQ Context (from an account brief) | Written by `scaffold.py --account-brief`: what has happened with the account (meetings and threads with dates), who is involved and their roles, open asks, decisions, follow-ups, what was already positioned and the documents, with the window, the calls and how many sensitive items were skipped (never described). |

### Feedback section (Seller Prep Guide only)

`build_guide.py` adds it to every Seller Prep Guide; the demo and the customer Demo Guide never carry it, and no output
carries a "Built by" credit line.

- A **Share feedback** button in the header and a **Feedback** entry at the end of the navigation open the section.
- After the last section, a **collapsed** section in the guide's own style (eyebrow *Feedback*, title *Share feedback
  with the Americas AI & Data Global Black Belt team*), never a lettered section and with no photo. It says the guide,
  the demo and the skill are built and managed by the **Americas AI & Data Global Black Belt team**, and that the form
  opens a Teams chat or an email to **Johanson Sandrasagra**, the team's point of contact. Inside:
  - **What do you want to share?** One of four kinds, each with its own prompt for the note: **A win**, **How I use it**,
    **An idea** and **Something to fix**.
  - **About:** The demo, This prep guide, Running the skill or Something else.
  - The note, with the reminder to leave out anything customer confidential, then **Your role** and **Industry or area**
    (both optional).
  - **Send in Teams** (a chat with the point of contact, the note filled in), **Send by email** (a draft with the subject
    "Microsoft IQ Experience Builder feedback: <kind>") and **Copy**. Nothing is sent until the seller presses send, and
    the note never carries the customer's name unless the seller types it.
- When the guide is printed, the section and the button are hidden.

Keep it as the builder renders it. Without the engine, build the same section to this description.

### `GUIDE` data (for `build_guide.py`)

```javascript
const GUIDE = {
  meta: { customer, tpid, vertical, useCase, demoFile, persona, date },
  A: { summary, snapshot: [ { label, value } ], narrative, leadIQ, atm, selectionNote,
       fy27: { lead, entryPoint, cue, outcome, kpi, rationale, validation: [] },
       options: [ { name, seed, agents, why, chosen } ] },
  B: { intro, opportunities: [ { name, stage, area, play, pipe } ], usageHeadline: [], notes: [] },
  C: { vertical, pages, priority: [ { q, listen } ], general: [], compete: [], persona: { name, questions: [] },
       cues: [ { cue, useCase, entry, heard } ], amplifyHero: [], amplifyIndicators: [], platform: [] },
  D: { opening, scenes: [ { time, says, clicks, expect, why, pause, recovery, transition } ], close },
  E: { paras: [], proves: [] },
  F: { extra: [] },
  G: { extra: [], docs: [ { name, url } ] },            // docs optional: defaults to the documentation list above
  H: { proof: [ { title, detail, source } ], note },
  I: { pre: [], during: [], post: [], faq: [ { q, a } ] },
  J: { intro, months: [], series: [ { name, unit, color, values: [], source } ], readout: [], notes: [] },
  K: { decision, walkthrough: [], workshop: [], invite: [], followup },
  L: { note, rows: [ { who, position, next } ] },
  M: { summary, governance: [], release: [ { cap, status, checked } ] },
  N: { readiness: "ready"|"enhance", why, clarify: [] }   // Agentic Loop readiness: shown at the top of the Agentic Loop path; clarify lists what to settle first when "enhance"
};
```
Text fields accept **bold**, [text](url) and bare URLs.

### Section D quality gate

- Scripts the Copilot data question as its own scene: no agent, the persona's own access (RLS and OLS), the label
  on the conversation and the semantic model, the note that it is included with Microsoft 365 Copilot (the license; the
  experience itself is called Microsoft Copilot on screen), and the jump to agents.
- Scripts each experience built (website, Teams channel, voice agent) with its switcher label, its main controls and
  where Work IQ is and is not in scope; says the agents' work time out loud and sets the pace for long runs; on the
  voice line, says first that the room hears a synthetic preview voice and the live HD voice sounds far more natural.

- Opens with a 30–60 second framing tied to the persona, the outcome and the FY27 context.
- Names the exact launch control and the record ID; narrates each step with its agent, IQ inputs, toolbox and the
  handoff in customer language; calls out the hosted runtime and model choice in one sentence each.
- Tells the seller exactly when to open the knowledge popup and chat, which prompt to use first and what answer to
  expect.
- Scripts the human decision and the visible consequence of approve, revise and reject; scripts the KPI update.
- Scripts How it works in five beats of about a minute each, in tab order (Play the request; Play the handoffs and
  one node; Ask the question through the ontology; Run the retrieval through Foundry IQ, including the trimmed answer
  and the traditional RAG contrast; one harness or model what-if into the optimizer), the optimizer run and all
  three Copilot turns (which follow-up to click, which citation to open, when to select Post).
- Has a recovery line for every critical interaction (replay already finished → "Skip replay" or Reset; wrong
  record → back to the queue; popup closed → K).
- Ends with the measurable outcome, the next decision from Section K and one discovery question.

### Section F — AI Flex Plan and offers (as of 22 Nov 2026, as the builder prints it; confirm at aka.ms/AIFlexPlan before quoting)

- **AI Flex Plan** (launches at Ignite, 17 Nov 2026, for MCA-E customers buying direct): commit an amount once and
  flex spend across eligible Microsoft AI services as needs evolve. 1- or 3-year term; pay monthly or upfront.
  Decrements MACC and inherits the Azure Consumption Discount; ME7 and MACC are not prerequisites; complements the ME7+
  consumption motion. Eligible services: GitHub AI Credits; Microsoft Copilot Credits (usage-based billing across
  Copilot, Cowork, Copilot Studio, Fabric, Dynamics 365, Windows 365 for Agents and Contact Center Intelligence);
  Microsoft IQ (Work IQ, Web IQ, Foundry IQ and Fabric IQ — Fabric IQ billed through Copilot Credits); Microsoft
  Foundry (excluding models bought through Marketplace); Microsoft Perception; Microsoft Security Copilot. The field is
  empowered to negotiate a discount (details at Ignite). An empowerment lever — no nomination needed.
- **Where it does not apply:** not within EA (EA customers keep Agent P3 through field empowerment only, with no
  programmatic discount); not for CSP today (CSP: ME7 with Copilot Credit packs). **AI Flex Plan replaces the Agent
  Pre-Purchase Plan (P3)**; P3 deprecation is planned for January–February 2027.
- **Agent credits (Service-Specific Conditional Azure Credit Offer):** 33% Azure credits on incremental eligible agent
  spend (Foundry Models excluding Anthropic, Foundry Tools, GitHub), up to $500K; direct MCA-E transactions, MACC or
  non-MACC; nominate in Sales Agent or the FAFA tool.
- **Frontier Accelerate (one package):** Savings and Investment (AI Flex Plan, agent credits) · Trusted Expertise
  (Cloud Accelerate Factory — Microsoft-invested deployment assistance; specialized partners) · Skilled Teams
  (Executive immersion, 90 minutes; Frontier CxO Design Session, 2 hours to a 90-day proof of value; Frontier Build
  Challenge, 3-hour build event). Skilling benefits are subject to eligibility, approval and availability.
- **Complementary (purchased separately):** Frontier Co (FDE, ISD) industry and AI experts co-build the customer's IQ
  and agents (requires an Industry Advisor assessment); Unified Agents EDE (18% one-year / 25% multi-year Unified
  empowerment).
- **Microsoft IQ commercial notes:** no new SKU and no platform price — underlying licenses and consumption apply.
  Work IQ is included in licensed Copilot Chat; custom and third-party agent API use is billed in Copilot Credits.
  Fabric IQ base usage comes with Copilot for Power BI Pro; advanced use through Copilot Credits or Fabric capacity.
  Foundry IQ and Web IQ are Azure consumption (MACC eligible). Never quote a platform price.

### Section G — lead with the two build paths

The builder renders both paths as step flows in *How to make this real* (section 13), each with collapsed prompts that highlight the values taken from this scenario, and a *Which path, when* table. The build is run by the customer's build team, a Microsoft partner or the Microsoft team engaged on the account; never assign it to a specific role (the builder stops if it finds one).

1. **IQ Accelerator** — https://github.com/mcaps-microsoft/iq-accelerator/ (access may require the internal GitHub
   organization; the customer's own team starts from the public Microsoft IQ Solution Accelerator). Take the demo
   output (the `DEMO` object, agents, toolboxes and sources) plus the skills shared in the accelerator, build an
   **industry pack curated to this customer** with **GitHub Copilot**
   (https://github.com/mcaps-microsoft/iq-accelerator/blob/main/docs/industry-packs.md) from prompt 1, review the plan
   before code and deploy into the team's subscription.
2. **Agentic Loop** — https://aiappsgbb.github.io/agentic-loop/workshop and the foundry-agentic-loop plugin: choose
   **SDD** (new project; spec approval, then a separate deployment approval) or **Rapid** (an existing Foundry project
   the team has chosen; local build and verification first), paste prompt 2 or 3, and build the agents from the
   per-agent drafts in prompt 4.
3. **Ready-made Microsoft IQ demos (CDX, simulated):** pick the card for the vertical — Healthcare: Clinical Trial
   Manager (https://demos.microsoft.com/app/present/6698), Prior Auth Claims Manager
   (https://demos.microsoft.com/app/present/7315), Care Coordinator
   (https://cdx.transform.microsoft.com/experience-detail/4c373fc6-f459-48a4-bbe7-c92a33d23417), Clinical Affairs
   Manager (https://demos.microsoft.com/app/present/6699); FSI Lending Agents
   (https://demos.microsoft.com/app/present/7191); Factory Automation (https://demos.microsoft.com/app/present/7186);
   Retail Assistant (https://demos.microsoft.com/app/present/7190); Telco Operations
   (https://demos.microsoft.com/app/present/7187).
4. **Industry resources:** aka.ms/industryMap (industry agentic use-case GTM map) and aka.ms/IQCentral.
5. **Product documentation behind the demo** (hyperlinked): generate a Fabric IQ ontology from semantic models
   (https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models), hosted agents
   (https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents), hosting Agent Framework agents
   (https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent) and LangGraph agents
   (https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/langchain-hosted-agents), Toolbox
   (https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview), Agent Optimizer
   (https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview), Foundry Models
   (https://learn.microsoft.com/en-us/azure/foundry/concepts/foundry-models-overview), Foundry IQ
   (https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq), connecting a knowledge base
   to Foundry Agent Service (https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect), a
   Foundry IQ agent grounded in a Fabric IQ ontology
   (https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-create-agent-foundry-iq) and the retrieval reasoning
   effort (https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-set-retrieval-reasoning-effort).

### Section I — coaching essentials

- **Lead line:** "We build your agents once in Microsoft Foundry and put them where your people want to work, in
  Microsoft Copilot and Teams. Your business teams build and own their Copilot Studio agents, working in the same flow."
- **Rehearse:** the one-line story; one "Powered by" line per IQ used; the human decision; the optimizer result line;
  the Copilot data question and its label; the first agent turn in Copilot.
- **Three questions to expect:**
  - *"How is this different from ChatGPT?"* → "Same kind of models. The difference is context: these agents answer
    with your data, your policies and the conversations your teams already had — governed, cited and in your tenant."
  - *"Copilot Studio or Foundry?"* → "Both, in that order: the agents and their tools live in Foundry; your makers
    extend them in Copilot Studio, and people use them in Microsoft 365 Copilot. Nothing is rebuilt twice."
  - *"What will this cost to run?"* → "The optimizer shows quality and cost per 1,000 runs before you scale, and you
    can pick the model that fits each job." (AI Flex Plan only if the seller owns the commercial conversation.)
- **During the demo:** start on the dashboard; open the knowledge popup at the aha; pause on the human decision; reveal
  architecture only after the outcome; keep detailed technical questions for follow-up.
- **After the demo:** same-day note with three outcomes tied to their priorities; send the Agentic Loop prompt or
  book the IQ Accelerator walkthrough (both in *How to make this real*); share Section L only if compete came up.
- **AI maturity:** mature (agents in production) → lead with toolboxes, optimizer and Agent 365; curious (Copilot
  deployed) → the narrative arc; cautious → identity, approvals, citations and one focused use case.

## Generated for you from the demo

- **Cover:** the conversation and KPI, the agent avatars, the human decision and the computed value range.
- **Section D** ends with *Coach each experience in the demo*: one card per experience, with how to open it, what to show, what to say, the point to land and what to watch for.
- **Section E** ends with *Web IQ: position it, then test it live before the meeting*: which agents call which Web IQ vertical, Microsoft's own words (quoted exactly, linked), the access check, and this demo's own sample query for each vertical (Auto, Web, Videos, Browse, News, Images, Places) with Copy and the link to the Web IQ Playground. The queries are the ones on the demo's Web IQ tab (**Test it in the Playground**), written from the demo by the builder.
- **Value and ROI:** an interactive calculator (volume, minutes saved, loaded cost, avoided outcomes) running the same model as the demo's Impact view, with conservative, expected and stretch scenarios.
- **Agent blueprint:** the flow with the human gate, a collapsible card per agent (runtime, model, toolboxes, IQ and, for an agent that uses Web IQ, the verticals it calls, inputs, outputs, failure handling, tests) and copyable instruction drafts, plus the whole blueprint as Markdown.
- **How to make this real:** the two build paths as step flows with prompts 1-4 (collapsed, numbered, every scenario value highlighted, Copy prompt) and the *Which path, when* table.
- **Architecture, runtimes and governance** adds runtime choices and the Foundry Dev Pack, Foundry IQ from traditional RAG to agentic retrieval, How the query is built (three questions), and the value people have today with Microsoft 365 Copilot.
- **Microsoft Learn library:** every Microsoft Learn and developer resource behind the demo, as topic cards in the same order as the demo's How it works tabs (the Learn topics in `assets/iqx-data.json`), each resource with its kind (Docs, Learning path, Module, Code sample, Certification, Blog and so on); all selected by default, with search, select or clear per topic and per page, Copy selected and Email selected. The selection is kept on the device and shared with the email composer.
- **Email** in the header (and **Email selected** in the library) opens a composer centered on three things, in this order and all selected: **Microsoft Learn by topic**, the primary content (topic cards with counts; select or clear a whole topic, or open it to pick single pages; the email lists the resources under topic headings with their kind and link), the **Agent blueprint** (Section 12: the agents in replay order with what each does, runtime, model family, toolboxes, what it receives and hands off, and the human decision) and **How to make this real: two build paths** (Section 13: both paths step by step; prompts 1 to 4 go in full into the copied and downloaded email and are named in the short one). Every other section waits, unselected, in a collapsed **More from this guide** group; sections marked *Internal* (account, pipeline, usage, discovery, script, coaching and the ask) keep the badge. A long email (over about 1,700 characters in the mail link) is copied in full to the clipboard and the mail app opens with a short note that says so; **Copy for email** and **Download HTML** carry the full version.
- **Section A has no What's new callout**, and no row is marked New. Keep release status in Section M; add rows for any capability the demo shows (for example Foundry Toolbox, skills in a toolbox, MCP Server knowledge source, OneLake and Snowflake interoperability, Azure Databricks and OneLake).

---

<a id="agentic-loop-handoff"></a>

## Agentic Loop engineering handoff (seller depth, customer self-build path)

Primary workshop: https://aiappsgbb.github.io/agentic-loop/workshop

Plugin: https://github.com/github/awesome-copilot/tree/main/plugins/foundry-agentic-loop

### Positioning

The IQ experience curates the business scenario and makes the proposed process tangible. Agentic Loop specifies, implements and verifies a bespoke build. IQ Accelerator is a complementary solution/industry-pack starting point, not a competing promise of instant production readiness.

Replace the prior Threadlight route in **this package**; do not claim the upstream alternative has been retired. Customer-facing output carries only the organization's own self-build path: the demo's collapsed **Get started** section on Agent details and the Demo Guide's Section 8, *Build and deploy these agents yourself*, with the plugin steps and the Rapid and spec-driven prompts written from the demo's agents. The IQ Accelerator, the separate per-agent instruction drafts prompt and Microsoft-internal engagement positioning stay in the Seller Prep Guide.

### Two modes

| Mode | When | Required gates |
|---|---|---|
| SDD | New project from a confirmed subscription; governed or multi-system build | Specify (including planning), Implement, Verify, Deploy; approved spec, independent review, bounded fixes; pause before `azd up` |
| Rapid | Explicitly chosen existing Foundry project; bounded local prototype | Confirm target, build/verify locally, separately approve deployment; no silent mode switch |

The plugin bundles the build skill, canvas and SDD workflow. Verify the separate `microsoft-foundry` companion and Dev Pack prerequisites. Missing workflow blocks SDD; missing canvas does not block Chat. Do not install or re-enable components without authorization. Keep the `AGENTS.md` mode lock, Azure configuration in `.azure/deployment-plan.md`, flight records in `.agentic-loop/runs/`, and verified lessons in `docs/LOOP.md`.

### Workshop capability map

The portal's required backbone is Copilot SDK + Foundry Hosted Agent + Foundry Models. ACA is an optional frontend/backend host, not replacement agent hosting. Other options include knowledge grounding, Work/Fabric/Web IQ, toolboxes/MCP, skills, guardrails, evaluations, tracing/App Insights, Optimizer, Insights, gateway, identity/networking, memory and multimodal/voice capabilities. Choose only those the scenario needs and verify availability.

Scope preparation is curated rule matching, not architecture reasoning. Included playbooks adopt requirements; recommendations are not auto-inclusions. Outcome, users, scope, success criteria/evidence and gap resolutions must be confirmed; later edits invalidate confirmation. The browser prepares prompts but does not execute or deploy them.

Relevant guides: Enterprise Knowledge Grounding; Multi-Agent Orchestration; Governance & Safety Baseline; Continuous Evaluation Loop; Voice-First Agent Blueprint; Bring Your Own Skills; optional Citadel Governance Hub. Getting Started is a weather practice path. The upstream Idea to Production/Threadlight guide is not this package's recommended route.

The multi-agent guide demonstrates MAF fan-out/fan-in specialists plus a separate Copilot SDK research agent through A2A, typed handoffs, governed versioned skills, budgets and traces. Adapt responsibilities and count to the use case. Validate heterogeneous runtime/A2A support; do not fuse MAF and Copilot SDK into one agent or silently convert curated prompt agents.

### Where it shows in the Seller Prep Guide

The *Make it real* group carries the handoff:

- **Value and ROI:** the value hypothesis with the same model the demo's Impact view runs; every number is an assumption to replace with the customer's.
- **Agent blueprint:** the agents in replay order with the human gate, what each receives and hands off, contracts and copyable instruction drafts. Both build paths start from it.
- **How to make this real: two build paths.** *Path 1, IQ Accelerator:* open the accelerator and its industry packs (internal access qualifier; the public Microsoft IQ Solution Accelerator for the customer's own team), map this demo to an industry pack (data, meaning, knowledge, agents, tools, experiences, proof), build with GitHub Copilot from prompt 1, review and deploy. *Path 2, Agentic Loop:* install the plugin from the GitHub Copilot app (Customize, then Plugins) or with `copilot plugin install foundry-agentic-loop@awesome-copilot`, get the tools with the Foundry Dev Pack, ask Copilot to open the agentic loop, choose SDD or Rapid, paste prompt 2 (SDD) or 3 (Rapid), approve the spec, build the agents from the drafts in prompt 4, verify and deploy with approval. The demo's Get started section carries the same steps and prompts for the customer's team. Prompts start collapsed; each highlights the values taken from this scenario. A *Which path, when* table compares the three options.
- **Next customer decision:** choose a build path and an IQ Workshop on the use case. Nothing is booked or deployed.

Name who runs the build as the customer's build team, a Microsoft partner or the Microsoft team engaged on the account. Never assign it to a specific role. The prompts are drafts, not scope, installation, data-access or deployment approval.

Each agent prompt must carry domain-specific inputs/outputs/instructions/failures/tests, runtime rationale, selected tools and evidence. The build prompt requests implementation artifacts and independent verification rather than asserting that the replay already proves the architecture.

### Keep three loops distinct

1. Build loop: approved specification, implementation, independent evidence, separately approved deployment.
2. Runtime tool loop: model/tool turns until completion, error or budget stop; multiple tools do not imply multiple agents.
3. Business/quality loop: handoffs, human decisions, action receipts, monitoring, evaluation and controlled improvement.

All customer scenarios are hypotheses until validated. Use synthetic fixtures, no patient/member records, and no claims of certification or measured production value.

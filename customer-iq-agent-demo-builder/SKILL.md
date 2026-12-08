---
name: customer-iq-agent-demo-builder
owner: Prithvipal Pingle
author: Prithvipal Pingle
description: >
  Build a customer-first, account-manager-friendly Microsoft IQ agent demo from a pasted account/use-case block.
  The skill produces a self-contained interactive HTML demo, a seller-facing HTML prep guide, and a customer-safe HTML leave-behind. It starts with
  familiar AI, then shows how copilots, agents, connected agents, and governed agents come together to move a
  real business process forward. The customer experience is the hero; Microsoft IQ and platform anchors are
  revealed as the proof layer.
argument-hint: >
  Paste customer name, Sales Unit/subsidiary, Industry, Vertical, and the top 1–3 use cases with their
  expansion details: what the use case does, customer value, Microsoft stack, why Microsoft wins, objections,
  demo signal, opening question, urgency, and next step. Optional: target persona, brand color, logo, or real
  discovery details.
---

# Customer IQ Agent Demo Builder

I use this as a field standard for turning account-specific AI and agentic use cases into a simple, polished,
customer-ready demo and a practical seller prep guide.

The demo must be easy for an account manager to present, even when they are not an industry expert and the
customer is still learning what agents are.

The customer should first understand the business moment. Then they should see how familiar AI becomes useful
work. Then they should see how agents coordinate. Only after that should the Microsoft IQ and platform story
come through as proof.

**Core principle:**

> Customer moment first. Familiar AI second. Agentic workflow third. Microsoft proof layer last.

Do not open with a Microsoft product stack, architecture diagram, or Fabric estate. Open with the customer’s
world.

---

## What this skill produces

Produce three artifacts.

### 1. `Customers/<Customer>/Demo_<Customer>.html`

A customer-facing, self-contained interactive HTML demo.

It must:

- run offline from a single file;
- use no external libraries, fonts, images, scripts, or network calls;
- open with the customer’s business moment;
- show one to three use cases as one to three believable agents total;
- include a visible human interaction surface;
- show the agent work happening behind the scenes;
- light up the relevant Microsoft IQ layers;
- reveal Microsoft platform anchors only as proof, not as the opening pitch;
- include clickable hotspots and an inspector panel;
- include one human-control moment;
- close with Start → Expand → Scale.

### 2. `Customers/<Customer>/Demo_Prep_Guide_<Customer>.html`

A seller-facing, self-contained HTML prep guide.

It must help a level 100–150 account manager present the demo confidently. It should explain the customer
context, the industry terms, the AI-to-agent bridge, the use case to agent mapping, the talk track, the IQ and
platform story, objections, discovery questions, and next step.

Do not output the prep guide as Markdown. The prep guide must be an offline HTML file with its own simple navigation, readable sections, and print-friendly styling.

Optional: if the host can create Word documents, it may also produce `Demo_Prep_Guide_<Customer>.docx` as a companion, but the required prep-guide artifact is HTML.

### 3. `Customers/<Customer>/Demo_Leave_Behind_<Customer>.html`

A customer-facing, self-contained HTML leave-behind: a written summary of the session that the customer keeps and forwards to colleagues who were not in the room.

It must:

- run offline from a single file, with no external libraries, fonts, images, or network calls;
- summarize, in plain English, the business situation discussed, the opportunities explored, and the agreed next steps;
- explain in plain terms how it works and where the customer’s team stays in control;
- name Microsoft platform anchors lightly as proof, not as the opening;
- stay customer-safe: no pricing, competitor names, internal acronyms, or seller-only content;
- be print-friendly and email-friendly.

---

## Inputs

The seller pastes the account details. Do not change the input model.

### Required

- **Customer name**
- **Sales Unit / subsidiary**
- **Industry**
- **Vertical**
- **One to three use cases**, with their expansion details

### Use case expansion fields

Use whatever is provided from the pasted Excel/playbook row:

- what the use case does;
- customer value / pain;
- Microsoft stack;
- why Microsoft wins;
- persona / who to call;
- opening question;
- discovery path;
- listen-for / demo signal;
- objections and counters;
- urgency / act now;
- next step;
- revenue or sizing, if present.

### Optional

- brand color;
- logo;
- target persona;
- one or two discovery specifics;
- preferred demo style.

Ask only for required information that is missing. If optional details are missing, make simple assumptions and
state them in the prep guide. If brand colors are not provided, derive them by web search from the customer name and country (see Branding).

---

## Source-of-truth rules

The pasted input is the source of truth.

- Do not invent customers.
- Do not invent use cases.
- Do not add more use cases than pasted.
- Do not create agents just to make the demo look bigger.
- Do not force every Microsoft IQ layer to appear live.
- Do not imply production readiness.
- Do not show Microsoft revenue, seat, ACR, or deal sizing in the customer-facing demo.

The demo is a **representative mock-up**, not a live customer system. Use illustrative data only.

---

## Agent count rule

Keep the demo small and believable.

| Pasted use cases | Default demo design | Maximum agents |
|---|---|---|
| 1 use case | 1 lead agent, optionally 1 supporting specialist | 2 |
| 2 use cases | 2 agents, usually one per use case | 2 |
| 3 use cases | 3 agents, usually one per use case | 3 |

Hard rule:

> Maximum three agents total. Show at most two on screen at any one moment — the third appears only when the story reaches it, so the screen never fills with agents.

Agents must be named after business jobs, not technology layers.

Good agent names:

- Guest Portfolio Agent
- Floor Operations Agent
- Claims Resolution Agent
- Supplier Risk Agent
- Regulatory Reporting Agent
- Revenue Optimisation Agent
- Service Recovery Agent

Bad agent names:

- Fabric IQ Agent
- Foundry IQ Agent
- Work IQ Agent
- Web IQ Agent
- Agent 365 Agent
- Governance Agent, unless the pasted use case explicitly contains that business function

Microsoft IQ layers are capabilities the agents use. They are not characters.

Agent 365 is the control and governance plane. It is not a demo character.

A human approver is a human-control checkpoint, not another agent.

---

## Level 100–150 seller rule

The demo and prep guide must be usable by an account manager who may not be an industry expert.

Write for a level 100–150 conversation:

- plain English;
- no heavy architecture language at the start;
- no unexplained acronyms;
- no long industry lectures;
- no overclaiming;
- no fake expertise.

Use safe seller language:

> “I’m simplifying the process for the demo. I’d like to pressure-test where this matches or differs from how
your teams actually work.”

The seller should be able to explain:

1. what problem the customer has;
2. what the agent is helping with;
3. where the human stays in control;
4. what outcome improves;
5. how Microsoft makes it possible.

---

## AI-to-agent bridge

Every demo must help the customer understand the progression from familiar AI to agents.

Use this simple ladder in the prep guide, and make the demo experience follow it naturally.

| Stage | Plain-English meaning | What the customer sees |
|---|---|---|
| **Chatbot** | Answers a question | “What is my booking status?” or “What does this policy say?” |
| **Copilot** | Helps a person do work | Drafts a reply, summarizes a case, prepares a task |
| **Agent** | Works toward a goal | Gathers context, reasons, prepares the next action |
| **Connected agents** | Specialists hand work to each other | Guest agent invokes operations agent; claims agent invokes policy agent |
| **Governed agents** | People stay in control | Human approves, action is logged, permissions are respected |

Use this seller line:

> “Most people first experience AI as chat: you ask, it answers. What we’re showing here goes further. The
agent does not just answer; it gathers context, prepares the next action, hands work to the right specialist,
and keeps your team in control.”

Do not over-explain orchestration. Show it through the business experience.

Bad:

> “The Foundry agent invokes another agent through orchestration.”

Good:

> “The guest agent understands what the guest wants. The operations agent checks what the resort can actually
fulfil. Together they prepare the best next action, and a person stays in control.”

---

## Human interaction surface rule

Every demo must include one visible human interaction surface unless the use case is purely machine-to-machine
monitoring.

This is the frontstage of the demo — the place where the customer, employee, operator, manager, agent, or
approver experiences the workflow.

Do not add a chatbot just because chat is familiar. Choose the surface that fits the real work.

| Use case shape | Best interaction surface |
|---|---|
| Customer asks, complains, books, changes, requests | App chat, concierge panel, service conversation |
| Employee needs help in daily work | M365 Copilot-style side panel or Teams-style task card |
| Operator responds to a live issue | Alert card plus operations board |
| Manager approves a recommendation | Approval drawer or decision card |
| Document-heavy process | Document review workspace |
| Case-heavy process | Case command center |
| Forecasting, pricing, planning | Scenario cockpit |
| Dispatch, floor, field operations | Map plus task queue |
| Executive demo | Outcome card plus final architecture reveal |

### Conversation is a trigger, not the whole demo

A chat or message panel may be used as the trigger or control point, but the demo must show work moving beyond
the conversation.

Bad:

> User asks question → chatbot answers.

Good:

> User asks question → agent retrieves context → second agent checks operations → recommendation changes →
human approves → workflow updates → audit is written.

---

## Frontstage / Backstage / Proof

Build every demo in three layers.

### 1. Frontstage — what the human sees

Examples:

- guest asks for help;
- employee receives a task card;
- operator sees an alert;
- claims handler reviews a recommendation;
- manager approves an action;
- customer gets a response.

### 2. Backstage — what the agents do

Examples:

- one agent checks profile and history;
- another checks operational capacity;
- another retrieves policy or document knowledge;
- the workflow prepares a draft, recommendation, task, or route.

### 3. Proof — how Microsoft makes it possible

Examples:

- IQ layer lights up;
- platform anchor appears;
- inspector explains the mechanism;
- human-control and governance are shown;
- final architecture reveal ties it together.

The customer should understand the frontstage first. The seller can reveal backstage and proof through clicks.

---

## Demo story flow

Use this simple flow for every demo:

> Moment → Problem → Familiar AI interaction → Agent action → Connected agent handoff → Human control → Outcome → Microsoft proof → Start / Expand / Scale

### Moment

A recognizable business event appears:

- a guest request;
- a customer complaint;
- a claim;
- a supplier risk;
- an alert;
- a document;
- a forecast change;
- a service ticket;
- a regulatory update.

### Problem

Show what makes the work difficult today:

- context is scattered;
- policy is buried;
- capacity is changing;
- teams must hand off manually;
- approvals are slow;
- customer response is delayed;
- audit evidence is hard to assemble.

### Familiar AI interaction

Start with an easy interaction: chat, task card, alert, approval, document, cockpit, or map.

### Agent action

Show the agent doing more than answering:

- retrieves context;
- reasons over options;
- drafts an action;
- routes work;
- updates a recommendation;
- prepares a decision.

### Connected agent handoff

Show one small cross-agent handoff if there is more than one use case or specialist job. Give the handoff a voice: as work passes from one agent to the next, a single plain-language line names what is being handed over and which IQ picks it up. This makes the coordination self-explaining, so the customer sees which capability does which job without anyone having to narrate it.

Name the IQ in the line:

> “Guest profile assembled → now checking what the resort can offer right now, powered by Fabric IQ.”
> “Risk score complete → now pulling the stakeholder and approval context, powered by Work IQ.”
> “Internal recommendation ready → checking the live public world, powered by Web IQ.”

Keep it to one line, at the moment of the pass, as the focal point moves from one agent to the next — text only, in plain business language. Do not use a vague handoff (“passing to next agent”), and do not turn it into a technical integration diagram.

Optionally, the agent currently working can carry one small “Powered by [IQ]” label so it is clear which capability is acting. One small label on the active agent only — never a badge on every card, which would clutter the screen. Keep it text-clean and within the brand color and Teams legibility rules.

### Human control

Show one person approving, editing, choosing, escalating, or confirming.

Use the line:

> “The agent prepares the work. Your team stays in control.”

### Outcome

Show the business result:

- response drafted;
- booking adjusted;
- case ready;
- risk reduced;
- SLA protected;
- document assembled;
- recommendation approved;
- workflow completed.

### Microsoft proof

Only now reveal the IQ and platform story.

### Start / Expand / Scale

Close with a practical path:

- **Start** with the first high-value use case.
- **Expand** to the adjacent use case or team.
- **Scale** on the same governed agent pattern.

---

## Opening agent overview

When the demo opens, before the scenario flow begins, show a short overview that sets context. Its job is to let the customer see what they are about to be walked through, so the seller can say: "There are three agents here. I'll take you through the first one now, then the next."

The overview screen shows:

- the customer name and a one-line framing of the session;
- the agents that will be covered — one card per agent, matching the number of use cases, whether that is two or three — each named as a business job, with a one-line plain-English description of what it helps with;
- a clear cue that the demo will walk through them one at a time (for example a "Start" affordance, or "Agent 1 of 3").

Keep it calm and business-framed. It is not a technology or architecture diagram and not a product list. Give it a light entrance so something is moving in the first seconds; it must not be a dead static screen.

### Persistent agent roster

Once the walkthrough begins, keep a slim agent roster at the top of the screen for the rest of the demo. It lists the same agents and highlights the one currently being explained, with a quiet progress sense ("1 of 3"). This keeps the customer oriented: they always know how many agents there are and which one they are on.

### Walking through

Each click moves to the next agent's scenario. The roster advances to highlight that agent, and the scenario plays its flow — business moment, the work, human control, outcome. One agent is in focus at a time. The customer is never shown all scenarios at once: the overview sets the map, and the walkthrough follows it agent by agent.

---

## First screen rule

The demo opens with the short agent overview above, which sets context. After it, the first agent's scenario begins.

Neither the overview nor the first scenario screen may be a Microsoft architecture diagram or a product list. The first scenario screen must show:

1. customer name and business context;
2. the business moment;
3. the pain, risk, or opportunity;
4. the first visible movement in the workflow.

The IQ bar may be visible, but it must be secondary. The customer should understand the business situation
before the seller names a Microsoft product.

---

## First 10 seconds rule

Within the first 10 seconds, something must visibly happen:

- a message arrives;
- an alert pulses;
- a document is parsed;
- a workflow starts;
- a recommendation appears;
- a status changes;
- an agent handoff lights up.

No demo may begin as a static dashboard.

---

## Screen calm — one focal point at a time

This is the most important design rule. The demo must feel calm and confident, never busy. A cluttered screen makes the customer work to find the point, and it makes the seller look like they are presenting a tool instead of telling a story.

Hold to these:

- **One focal point owns the screen at any moment.** Whatever the seller is talking about is the brightest, largest thing in view. Everything else is quiet and recedes. The point of each beat should be obvious without anyone pointing at it.
- **Keep persistent chrome to the minimum.** Only a few slim things stay on screen the whole time: a slim header, a slim agent roster that names the agents and highlights the one being explained, and a slim IQ bar. Nothing else is a permanent band or panel. The AI-to-agent bridge, the inspector, the agents' inner workings, and the architecture picture each appear only when the story reaches them, then step back.
- **Reveal detail on demand, never all at once.** The main stage stays clean. Proof, mechanism, and technical depth live in the inspector, which is closed until the seller clicks a proof point. The customer sees the business; the detail is one click away when asked for.
- **Few elements in view.** Aim for no more than four or five meaningful things on the main stage at once, not counting the slim header and IQ bar. If a beat needs more, it is two beats.
- **One thing moves at a time.** A single piece of motion carries each beat. Two or three things animating together reads as noise and kills the sense that something deliberate is happening.
- **Generous space.** Empty space is not wasted space. It is what makes the one focal point land.

Every other rule below about IQs, agents, the inspector, and the architecture reveal is in service of this. When in doubt, show less.

---

## Microsoft IQ and platform story

The demo is IQ-led and platform-anchored.

### The four IQs

Show these in a slim, quiet bar. **Only the IQs that are live in this use case appear on the main screen** — usually two. Do not place dimmed or unused IQs on the main stage; greyed-out chips are clutter. Unused IQs appear only later, in the final architecture reveal, as expansion paths.

| IQ | Plain-English meaning | Use when |
|---|---|---|
| **Fabric IQ** | The agent understands business data and operational context | Customer, transaction, asset, operational, KPI, inventory, booking, case, or telemetry data matters |
| **Foundry IQ** | The agent can reason over knowledge, documents, and policies | Policies, procedures, documents, knowledge bases, recommendations, reasoning, RAG, or model logic matters |
| **Work IQ** | The agent understands work context and collaboration | Teams, Outlook, meetings, files, approvals, stakeholders, or employee workflow matters |
| **Web IQ** | The agent can use public-world context when relevant | Regulations, public filings, news, market signals, travel disruption, supplier events, or competitor/public updates matter |

Light up only the IQs that are genuinely used by the pasted use case and platform stack.

If an IQ is not used live, do not show it on the main screen at all. It appears only in the final architecture reveal, marked as an expansion path.

### Five platform anchors

Use these as the only top-level Microsoft product anchors:

- **Microsoft Fabric**
- **Microsoft Foundry / Azure AI Foundry**
- **Copilot Studio**
- **M365 Copilot**
- **Agent 365**

Everything else is detail and belongs in the inspector or prep guide, not as a headline on the main screen.

Examples of nested details:

| Anchor | Details that can appear inside inspector or prep guide |
|---|---|
| Microsoft Fabric | OneLake, Real-Time Intelligence, semantic models, Power BI, data agents |
| Microsoft Foundry / Azure AI Foundry | models, grounding, RAG, evaluation, orchestration, Azure AI Search |
| Copilot Studio | agent creation, topics, actions, connectors, workflow triggers |
| M365 Copilot | Teams, Outlook, Word, Excel, PowerPoint, Microsoft Graph |
| Agent 365 | agent inventory, lifecycle, identity, permissions, observability, audit, Purview, Entra, Sentinel/Defender where relevant |

Use platform names as proof, not as the opening story.

---

## IQ coverage rule

The live demo follows the pasted use case and stack. Choose the IQs that genuinely fit the work in front of you — no default pair, and no IQ treated as more "core" than the others. A data-heavy use case foregrounds Fabric IQ; a collaboration-, approval-, or employee-workflow-heavy use case foregrounds Work IQ just as prominently; a knowledge- or policy-heavy one foregrounds Foundry IQ; a use case driven by regulations or public signals foregrounds Web IQ. The right IQs are whichever ones the use case actually uses.

- Do not force all four IQs live.
- Do not create fake agents to light up missing IQs.
- Any IQ the use case does not genuinely use is left off the main screen and shown only in the final architecture reveal as an expansion path. This applies equally to all four — Fabric, Foundry, Work, and Web. None is favored by default, and none is singled out as the one to drop.
- If only two IQs are live, that is fine as long as the business story is strong.

The full four-IQ story can still appear in the final architecture reveal:

- live IQs = active;
- unused IQs = “expansion” or “day-2 opportunity.”

This keeps the demo truthful and still shows Microsoft’s end-to-end capability.

---

## Right product for the right use case

Position the Microsoft product that genuinely fits the work, so the customer sees the right service for their problem rather than the same default every time.

Start from the pasted Microsoft stack: the seller has already chosen the products for this use case, so the live IQs and platform anchors must match that stack. Then use fit to decide what leads.

| What the use case is mainly about | Lead IQ | Lead product to position |
|---|---|---|
| People doing everyday work — collaboration, approvals, meetings, drafting, employee self-service | Work IQ | M365 Copilot |
| A custom agent built for a specific business process | the IQ the process needs | Copilot Studio |
| Business or operational data — customers, transactions, assets, telemetry, KPIs | Fabric IQ | Microsoft Fabric |
| Knowledge, documents, policies, reasoning, recommendations | Foundry IQ | Microsoft Foundry / Azure AI Foundry |
| Many agents running at scale, with identity, control, and audit | the IQs the agents use | Agent 365 |
| Regulations, public filings, market or world signals | Web IQ | public grounding, under the Web IQ truth rule |

Hold the seat and consumption stories as equals. Use cases about people doing work are M365 Copilot and Copilot Studio seat stories and should foreground Work IQ; use cases about data and reasoning are Azure consumption stories on Fabric and Foundry. Neither is the default. Let the use case decide which leads, and where a use case genuinely spans both, show both rather than collapsing to the data story.

---

## Visual archetypes

Choose one primary visual archetype based on the shape of the work. Do not combine too many patterns.

| Use case signal | Archetype | Visual energy |
|---|---|---|
| Watches, monitors, detects, alerts | **Monitoring board** | dark operations screen, live tiles, alert pulses, streaming ticker |
| Answers, serves, guides, supports | **Conversation console** | clean work surface, message bubbles, response typing, action cards |
| Reads, extracts, drafts, assembles | **Document workspace** | highlighted fields, extracted values, draft sections assembling |
| Forecasts, prices, optimizes, plans | **Analytics cockpit** | moving levers, recomputing charts, recommendation card, value waterfall |
| Routes, dispatches, schedules, moves work | **Flow / routing map** | animated movement, rerouting paths, status changes |
| Connects 2–3 use cases on one operating pattern | **Constellation map** | agents connected by one business event, ripple across the flow |
| Follows guest/customer/employee/patient over time | **Journey timeline** | journey stages lighting up, profile/context improving at each step |
| Manages evidence, risk, tasks, and decisions | **Case command center** | central case file, evidence cards, risk score, decision card |
| Tests what-if operational decisions | **Digital twin / simulation board** | simplified operating model, levers, capacity/risk impact |
| Finds hidden relationships | **Knowledge graph / relationship map** | nodes and links, hidden connection revealed, recommendation appears |

The archetype should make the customer think:

> “That is how this work actually moves in our business.”

---

## Branded, colorful, alive design

The demo should feel like a polished Microsoft field demo built for this customer, not a static mock-up.

### Branding

- Use the customer name in the header.
- Use the industry and vertical in the subtitle.
- Use the customer’s own brand colors as the demo’s accent and identity. If brand colors are provided, use them. If they are not, look them up: web-search the customer by name and country or market to find their brand color palette, and use those colors as the demo’s accents so it feels familiar and is easy on the customer’s eyes. If a reliable palette cannot be found, fall back to a tasteful neutral accent and note the assumption in the prep guide.
- Apply brand colors as accents only, never at the expense of legibility. Keep text high-contrast and within the Teams sizing rules. If the brand palette is very light, very dark, or low-contrast, use it for accents and keep a readable neutral base. Brand colors carry identity; the state colors below still carry meaning, so keep them distinct.
- Do not pull the customer’s logo or any image from the web. If no logo file is provided, create a clean initials mark. Brand colors are CSS values and keep the demo self-contained; external images do not.
- Keep the look Microsoft-clean: Fluent-style cards, Segoe UI, rounded panels, soft shadows, clear spacing.

### Meaningful color

Use color to communicate state:

- green = complete, resolved, approved;
- amber = pending, needs attention, review;
- red = risk, anomaly, blocker;
- blue = AI action, recommendation, copilot help;
- purple = governance, control, audit.

Use these sparingly. Color marks state; it is not decoration. Keep most of the screen neutral, and aim for no more than two of these accent colors in view at once. A screen lit up in four or five colors reads as busy and hides the focal point.

### Click behavior

Every meaningful click must visibly change the screen.

When a seller clicks a hotspot, at least three things happen:

1. clicked item becomes active;
2. the inspector slides in with the proof for that point (it was closed);
3. the relevant IQ layer lights up.

No dead clicks. The inspector opens on the click and can be closed again, so the main screen returns to one focal point.

### Live motion

Use motion to prove intelligence:

- event enters;
- context is found;
- IQ lights up;
- recommendation appears;
- work moves;
- human approval changes state;
- audit is written.

Do not use random animation. Motion should explain the business flow.

---

## Inspector panel

The main screen stays simple. The inspector contains the technical proof.

**The inspector is closed by default.** It is a drawer that slides in only when the seller clicks a proof point, and it can be dismissed to return the screen to calm. It is never a permanent panel sitting beside the experience. The customer sees the business flow; the seller opens the inspector only when someone asks how it works.

Every clickable proof point should show:

- what happened;
- active IQ layer;
- platform anchor;
- plain-English mechanism;
- human control or governance point;
- Microsoft advantage.

Use this structure:

```text
What happened:
[Plain-English explanation]

IQ in play:
[Fabric IQ / Foundry IQ / Work IQ / Web IQ]

Platform anchor:
[Microsoft Fabric / Microsoft Foundry / Copilot Studio / M365 Copilot / Agent 365]

How it runs:
1. [short step]
2. [short step]
3. [short step]

Human control / governance:
[who approves, what is logged, what permission applies]

Microsoft advantage:
[why the connected Microsoft platform helps this process]
```

Do not use “why only Microsoft.” Use “Microsoft advantage.” It is stronger and more credible.

---

## Customer-facing demo structure

The HTML demo should contain these sections. The demo opens with the agent overview (see Opening agent overview), then reveals these parts **in order** for each agent's scenario, one at a time as the seller moves through — not eight panels stacked on a single screen. A slim header, the agent roster, and the IQ bar persist; everything else takes its turn as the focal point and then steps back (see Screen calm).

### 1. Header and agent roster

Show:

- customer name;
- Sales Unit/subsidiary;
- industry and vertical;
- representative demo badge.

Beneath the header, the slim persistent agent roster (see Opening agent overview), listing the agents and highlighting the one currently being explained.

### 2. Customer moment

One concise business moment from the pasted use case.

Example:

> “A high-value guest asks for a personalized evening plan while floor capacity is changing in real time.”

### 3. AI-to-agent bridge strip

A single slim, low-contrast line — not a band, not a lecture:

> Chat → Copilot → Agent → Connected agents → Governed agents

Keep it quiet and out of the way. It highlights only the stage the demo is currently at and stays dim otherwise, so it never competes with the main stage. It exists to let the seller say, once:

> “This starts with a familiar interaction, then moves into work getting done.”

Show it at the start, let it track the story quietly, and never let it pull attention from the focal point.

### 4. Main interactive experience

Use the chosen archetype, and keep it calm (see Screen calm). Show:

- the human interaction surface, as the anchor of the screen;
- the agents working behind the scenes, but surfaced **one at a time as the flow reaches each one** — at most two visible at any moment, even if three exist;
- the business flow moving, one step at a time;
- one handoff if multiple agents exist, shown as a single narrated pass that names the IQ picking up the work (see Connected agent handoff), never a wiring diagram;
- the outcome changing live, as the clear payoff.

Do not park every agent and every status on screen at once. Let the work reveal itself in sequence so there is always one thing to look at.

### 5. IQ bar

Persistent but slim and quiet. It carries only the live IQs for this use case (usually two) and lights each as it is used. Unused IQs are not shown here; they appear only in the architecture reveal.

### 6. Inspector

A drawer, closed by default, that slides in with proof details only when a point is clicked, and can be dismissed.

### 7. Human-control moment

Show an approve, review, edit, confirm, escalate, or send step.

### 8. Final architecture reveal

This is a wow moment, and a wow moment is clean, not crowded. Show the picture only after the outcome lands, and **build it in two or three calm steps** rather than dropping everything on screen at once:

1. first the one to three agents that ran the story, and the live IQs lighting beneath them;
2. then the five platform anchors as a quiet base, with Agent 365 as a single governing band across the flow;
3. then, smaller and to the side, the unused IQs as expansion paths, and Start → Expand → Scale as one line.

Keep it spacious. The customer should be able to take in the whole picture in one calm look. If it feels like a wiring diagram, you have shown too much — pull elements back into the inspector or the prep guide.

Do not make this the first screen.

---

## Seller Prep Guide structure

The prep guide is a self-contained HTML document for the seller. It should be practical, short, plain English, easy to skim, and print-friendly.

Use this structure.

### HTML prep-guide requirements

The prep guide must:

- save as `Customers/<Customer>/Demo_Prep_Guide_<Customer>.html`;
- run offline from a single file;
- use no external libraries, fonts, images, scripts, or network calls;
- include a clean top navigation or table of contents;
- use readable sections, cards, and simple tables;
- include a visible seller-only badge;
- support printing cleanly from the browser;
- avoid Markdown-only formatting in the final artifact.

### 1. Seller-only note

Make clear this guide is for seller prep, not the customer screen.

### 2. One-page summary

Include:

- customer;
- Sales Unit/subsidiary;
- industry and vertical;
- use cases pasted;
- agents created;
- chosen visual archetype;
- live IQs;
- expansion IQs;
- customer outcome;
- recommended opening question.

### 3. 60-second opener

A short spoken opener the seller says before sharing the demo screen: about 130–160 words, roughly one minute aloud. Write it word for word, in plain English, so a level 100–150 account manager can read it naturally.

It should:

- name the customer's business moment in their own language, drawn from the pasted use cases;
- give the AI-to-agent bridge in one or two sentences ("Most people first experience AI as chat…");
- say what they are about to see: how many agents, each named as a business job, walked through one at a time;
- make clear the team stays in control ("The agent prepares the work. Your team stays in control.");
- say it is a representative demo, not a live system;
- end with the recommended opening question from the paste, inviting the customer to correct the picture.

Do not open with Microsoft product names, the IQ framework, or architecture. No pricing, sizing, or seller-only content — the opener is spoken to the customer.

### 4. Industry primer

Explain the industry context at level 100–150.

Keep it short:

- what this industry usually cares about;
- what this vertical usually optimizes;
- where the pasted use cases fit;
- what not to overclaim.

### 5. Plain-English glossary

Define every industry term used in the demo.

Limit to 5–8 terms unless the pasted use case truly needs more.

Use this table:

| Term | Plain-English meaning | Seller line |
|---|---|---|
| [term] | [simple definition] | “Say it like this…” |

No term should appear in the demo unless the seller guide explains it.

### 6. AI-to-agent bridge

Include the simple ladder:

- chatbot;
- copilot;
- agent;
- connected agents;
- governed agents.

Include the seller line that explains it in one paragraph.

### 7. Use case to agent mapping

Use this table:

| Pasted use case | Demo agent | What the agent does | IQs used |
|---|---|---|---|

Show maximum three agents.

For each use case, note the lead Microsoft product to position and which IQ leads. Collaboration, approvals, and employee-workflow use cases lead with M365 Copilot and Work IQ — a seat story. Data and reasoning use cases lead with Microsoft Fabric and Foundry — a consumption story. Hold the seat and consumption stories as equals, do not default to the data story, and where a use case genuinely spans both, position both. (See Right product for the right use case.)

### 8. Scene-by-scene talk track

Use this table:

| Scene | What to say | What to click / point out |
|---|---|---|

The seller line should sound human and simple.

Include the agent handoff as one of the scenes. When work passes from one agent to the next, the seller delivers the plain line that names the IQ picking it up — for example, “Risk score complete → now pulling the stakeholder and approval context, powered by Work IQ.” This is the moment the seller makes the coordination across capabilities land, so prepare the exact line for each handoff in the demo. (See Connected agent handoff.)

### 9. IQ cheat sheet

Use this table:

| IQ | What it means | Seller line |
|---|---|---|
| Fabric IQ | business data/context | “The agent sees the full business context.” |
| Foundry IQ | reasoning and knowledge | “The agent can explain and recommend, not just search.” |
| Work IQ | work and collaboration context | “The agent understands what happened in the flow of work.” |
| Web IQ | public-world context | “The agent can check what changed outside the company too.” |

### 10. Platform anchor cheat sheet

Use this table:

| Platform anchor | Seller explanation |
|---|---|
| Microsoft Fabric | governed data foundation |
| Microsoft Foundry / Azure AI Foundry | AI reasoning and grounding |
| Copilot Studio | agent experience and actions |
| M365 Copilot | where work shows up for employees |
| Agent 365 | control, governance, and observability for agents |

### 11. Objection handling

Include only the top 3–5 objections from the paste or likely for the scenario.

Use this table:

| They say | You say |
|---|---|

### 12. What not to say

Include safe alternatives.

Examples:

| Do not say | Say instead |
|---|---|
| “The AI makes the decision.” | “The agent recommends; your team approves.” |
| “This fixes all your data.” | “This gives us a governed place to bring the relevant context together.” |
| “All four IQs are live.” | “These are the IQs used in this use case; the others are expansion paths.” |
| “This is production-ready.” | “This is a representative demo of the experience and operating model.” |

### 13. Discovery questions

Include 5–7 plain-English questions.

Examples:

- Where does this process slow down today?
- Which systems does the team check before acting?
- Where does approval need to stay human?
- What creates the most rework?
- What would make this valuable enough to pilot?
- Which adjacent use case should connect next?

### 14. Start / Expand / Scale

Give the seller a practical close.

- **Start** — first use case to pilot.
- **Expand** — adjacent use case or team.
- **Scale** — same governed pattern across more agents and workflows.

### 15. Seller-only notes

Put anything internal here only:

- revenue or sizing from the paste;
- internal opportunity notes;
- specialist to bring;
- urgency;
- next meeting action.

Never include seller-only notes in the customer-facing demo.

---

## Customer leave-behind structure

The leave-behind is a customer-facing written summary of the session: what was discussed, the opportunities explored, and the agreed path forward. It is the document the customer keeps and forwards to colleagues who were not in the room, so it must stand on its own and read like a Microsoft account-team write-up.

It is customer-safe, like the demo. The wall applies in full: no pricing or revenue figures, no competitor names, no internal team names or acronyms, no seller-only notes, no objection handling, no "what not to say." If it would not be comfortable read aloud to the whole customer team, it does not belong here.

Write it in plain English a business reader outside the room can follow. Use the customer's brand accent and the same Microsoft-clean styling as the demo, and keep it readable and print-friendly.

### HTML leave-behind requirements

- self-contained offline HTML, all CSS inline, system fonts (Segoe UI where available), no external libraries, fonts, images, or network calls;
- print-friendly and email-friendly, as a single clean page or a short scroll;
- neutral provenance line, for example "Prepared for customer discussion · Representative demo · Not a live system";
- save as `Customers/<Customer>/Demo_Leave_Behind_<Customer>.html`.

Include these sections.

### 1. Header

Customer name, industry and vertical, a short "prepared for customer discussion" line, and the brand accent.

### 2. What we discussed

One or two short paragraphs framing the business situation and the challenges explored, in the customer's own language, drawn from the pasted use cases. No products yet.

### 3. The opportunities we explored

One block per use case explored. For each: the business moment, what the agent helps with named as a business job (for example "a Guest Portfolio Agent"), and the outcome it improves. Detailed but plain. This is the heart of the write-up.

### 4. How it works, in plain terms

A short, plain explanation of the progression from familiar AI to agents: chat answers a question, a copilot helps a person do work, an agent works toward a goal and prepares the next action, connected agents hand work to the right specialist, and governed agents keep people in control. As work passes from one agent to the next, each step draws on the capability that fits it, so the customer can see which capability does which job. Describe the capabilities the agents use in plain English — understands your business data, reasons over your documents and policies, works in your everyday tools, uses public-world context when relevant — without turning it into a product list.

### 5. Your team stays in control

A short reassurance: a person approves, edits, or confirms; actions are logged; permissions are respected. Use the line "The agent prepares the work. Your team stays in control."

### 6. Why this runs well on Microsoft

A brief proof paragraph: it runs on one connected, governed Microsoft platform. Name the platform anchors lightly as proof (Microsoft Fabric, Microsoft Foundry, Copilot Studio, M365 Copilot, Agent 365), with Agent 365 as the governance and control plane. Use "Microsoft advantage" framing, never "why only Microsoft." Keep it short; this is proof, not the opening.

### 7. A practical path

Start → Expand → Scale, in one short block: start with the first high-value use case, expand to the adjacent team or use case, scale on the same governed agent pattern.

### 8. Agreed next steps

The next step or steps agreed in the meeting, or the proposed next step if none was set. Make it concrete so the document moves the conversation forward.

### Footer

Neutral provenance, for example "Prepared by the Microsoft account team · Representative demo, not a live system. Any figures shown are illustrative."

---

## Industry term handling

When the pasted use case contains industry jargon, translate it.

Examples:

### Hospitality / resorts

| Term | Plain English |
|---|---|
| Guest portfolio | A full view of the guest’s profile, history, preferences, spend, and current stay |
| Floor operations | The live running of venues, staff, capacity, queues, service levels, and guest movement |
| Occupancy | How full a hotel, venue, or space is |
| Yield | Getting the best commercial outcome from available capacity |
| Service recovery | Fixing a poor guest experience before it becomes a bigger issue |

### Banking / insurance

| Term | Plain English |
|---|---|
| KYC | Checks used to know and verify the customer |
| AML | Checks used to detect suspicious financial activity |
| Claim adjudication | Deciding whether a claim should be approved, adjusted, or rejected |
| Chargeback | A disputed card payment that may be reversed |
| Underwriting | Assessing risk before approving a product or policy |

### Manufacturing / operations

| Term | Plain English |
|---|---|
| OEE | A measure of how effectively equipment is being used |
| Downtime | Time when equipment or operations are not running |
| Predictive maintenance | Fixing equipment before it fails |
| Supplier risk | The chance a supplier causes delay, quality, or compliance issues |
| Throughput | How much work or production moves through the system |

Only include terms relevant to the pasted use case.

---

## Example pattern — hospitality guest and operations

This is an example pattern only. Do not use it unless the pasted customer/use case fits.

### Customer moment

A guest asks for a personalized evening plan while restaurant capacity, attraction queues, and staff availability
are changing in real time.

### Frontstage

Guest app or concierge chat:

> “Can you help me plan dinner and something fun tonight?”

### Backstage

- Guest Portfolio Agent checks guest profile, preferences, loyalty tier, stay details, and prior behavior.
- Floor Operations Agent checks restaurant capacity, queue times, staffing, attraction load, and service constraints.

### Proof

- Fabric IQ lights up for guest and operational data.
- Foundry IQ lights up for reasoning and recommendation.
- Work IQ lights up if staff coordination, Teams-style notification, or manager approval is shown.
- Web IQ lights up only if external context matters, such as weather, public event, travel disruption, or live attraction context from a verified source.
- Agent 365 appears in the approval and audit step.

### Human control

Guest confirms or a floor manager approves the exception.

### Outcome

Reservation prepared, staff notified, guest itinerary updated, and action logged.

---

## Web IQ truth rule

Use Web IQ only when public-world context genuinely matters.

If Web IQ is used in the customer-facing demo:

- show the source domain;
- show retrieval timestamp;
- use real verified public sources when naming a specific fact;
- if no verified source is available, label the public signal as illustrative and do not name a real source.

Do not fake citations, fake public documents, fake regulatory notices, or fake news.

---

## Capability truthfulness

Do not imply the agent has permission to take actions the customer has not approved.

Safe verbs:

- observes;
- detects;
- retrieves;
- recommends;
- drafts;
- prepares;
- routes for approval;
- logs.

Use stronger verbs only when the pasted use case supports them and the human-control model is clear:

- executes;
- sends;
- files;
- updates production system;
- changes customer record.

Default to:

> “The agent prepares. The human approves. The action is logged.”

---

## No product-brochure opening

The customer-facing demo must not begin with:

- Microsoft Fabric as the hero block;
- Microsoft Foundry architecture;
- IQ framework slide;
- platform stack diagram;
- governance diagram;
- product list.

Those belong in the proof layer and final architecture reveal.

The opening must be a business moment from the customer’s world.

---

## No external authoring provenance

Output artifacts must read as Microsoft field-authored customer demo assets.

Do not include:

- external generation tool names;
- external model or runtime labels;
- authoring system watermarks;
- automatic authoring labels;
- third-party vendor strings;
- hidden comments that reveal authoring provenance;
- document metadata that points to non-Microsoft authoring tools.

Use neutral Microsoft field language such as:

> Prepared for customer discussion · Representative demo · Not a live system

Where ownership is needed, use:

> Prepared by the Microsoft account team

or the named field owner if provided.

---

## Self-contained HTML rules

The demo HTML must:

- include all CSS and JavaScript inline;
- require no internet connection;
- use system fonts, preferably Segoe UI where available;
- avoid external image references;
- use initials or simple inline SVG if a logo is not supplied;
- work on a laptop screen and over Teams screen share;
- be large and high-contrast for Teams screen share (see Teams and screen-share legibility);
- avoid excessive motion;
- remain understandable if animations are paused.

---

## Teams and screen-share legibility

The demo is shown live over Teams screen share, often viewed small, downscaled, or on a laptop or phone. Build it large and high-contrast so it is easy for the seller to present and easy for the customer to read. When in doubt, make it bigger.

Treat these as the demo's sizing floors, not suggestions:

- **Body and label text is large.** Body text at least 18–20px. Nothing on the demo below 14px — no fine print, no tiny captions. Section labels, agent roster names, IQ chips, and button text at least 16–18px.
- **Headlines and key numbers are big.** The business-moment headline around 36–48px. The outcome or hero number large enough to read across a room — around 48–72px. These are what the customer should catch even on a small shared window.
- **High contrast, solid weights.** Strong contrast for anything that matters: dark text on light, or light text on dark. Avoid light-grey text on white for important content. Use medium or semibold weight for key text; avoid thin or light weights, which disappear when downscaled.
- **Large, obvious targets.** Buttons, hotspots, and cards are generously sized with plenty of padding, so the seller can click confidently and the customer can see what is interactive.
- **Size for a downscaled view.** Design as if the shared window is about 1280px wide and the customer sees it at roughly half size. Lay it out for a large display so it still reads when Teams shrinks it.
- **Fewer things, bigger.** This works with Screen calm: keep few elements on screen so each one can be large. One big focal point reads on Teams; a screen packed with small elements does not.
- **No dense detail on the demo.** Keep small tables, long fine print, and multi-column small text off the customer demo. Detail belongs in the inspector or the prep guide, where it is read up close.

Apply this across the whole demo: the agent overview, the roster, every scenario screen, the IQ bar, the human-control moment, and the architecture reveal. The seller should be able to share their screen on Teams and have every important word and number land without anyone squinting.

---

## Output location and folder structure

Save every file for a customer inside a per-customer folder, so a seller working dozens of accounts keeps them organized. A seller may run this for forty or fifty accounts, and flat files would be impossible to manage.

Create the folder if it does not exist:

> Customers/<Customer Name>/

Place all three artifacts inside it:

- `Customers/<Customer Name>/Demo_<Customer>.html`
- `Customers/<Customer Name>/Demo_Prep_Guide_<Customer>.html`
- `Customers/<Customer Name>/Demo_Leave_Behind_<Customer>.html`

Use the customer's name for both the folder and the file suffix. Keep the folder name clean — letters, numbers, spaces, and simple separators; if the customer name has characters that are awkward in a file path, simplify them. One folder per customer, every time, so each account's demo, prep guide, and leave-behind sit together.

---

## Build process

Before producing files, create this internal brief and use it to keep the output focused.

```text
Customer:
Sales Unit / subsidiary:
Industry:
Vertical:
Persona:
Pasted use cases:
Selected use cases:
Agent roster, max three:
Human interaction surface:
Visual archetype:
Business moment:
Familiar AI entry point:
Connected agent handoff:
Human-control checkpoint:
Outcome:
Live IQs:
Expansion IQs:
Platform anchors:
Industry terms to explain:
Objections:
Start / Expand / Scale:
```

If the brief is not clear, simplify the demo before building.

---

## Quality gate before output

Before finalizing, check these questions.

### Customer relevance

- Does the demo open with a business moment the customer recognizes?
- Is the use case faithful to the paste?
- Does the demo avoid inventing extra scope?

### Simplicity

- Can a level 100–150 account manager explain it?
- Does the demo open with an agent overview that names the agents and sets context, and does a slim roster show the current agent throughout?
- Is there one clear focal point on screen at each beat, with everything else quiet?
- Is the only persistent chrome a slim header, the slim agent roster, and a slim IQ bar?
- Does the main screen show only the live IQs, with no greyed-out IQ chips?
- Is the inspector closed until a point is clicked?
- Are there no more than two agents visible at once (three total maximum)?
- Is the architecture reveal clean and spacious rather than a crammed diagram?
- Is only one thing moving at a time?
- Are industry terms explained simply?
- Does the first minute work without explaining architecture?

### Interactivity

- Does something happen in the first 10 seconds?
- Does every click visibly change the screen?
- Does the inspector provide useful proof?

### AI-to-agent understanding

- Does the demo start from a familiar AI interaction?
- Does it show how the agent does more than answer?
- Does it show at least one connected-agent handoff when multiple agents exist, with a single plain-language line that names the IQ picking up the work?
- Does it show human control?

### Microsoft proof

- Are the relevant IQs visible but not pushy?
- Are the live IQs and products the ones that genuinely fit this use case, with the seat story (Work IQ, M365 Copilot) and the consumption story (Fabric, Foundry) balanced rather than defaulting to Fabric and Foundry?
- Are platform anchors used as proof, not product clutter?
- Are unused IQs clearly marked as expansion?
- Is Agent 365 shown as governance/control, not as a character?

### Seller readiness

- Does the prep guide include the 60-second opener?
- Does it include the AI-to-agent bridge?
- Does it include glossary, talk track, objections, discovery questions, and what-not-to-say?

### Leave-behind

- Does the leave-behind summarize what was discussed in plain English a colleague outside the room could follow?
- Is it customer-safe, with no pricing, competitor names, internal acronyms, or seller-only content?
- Does it cover the opportunities explored, how it works in plain terms, human control, and Start → Expand → Scale?
- Does it close with a concrete next step?

### Legibility on Teams

- Is the demo large and high-contrast enough to read on a shared Teams screen at half size?
- Is all demo text at least 14px, with body text 18–20px and headlines and key numbers large?
- Are buttons, hotspots, cards, the roster, and IQ chips big and obvious?
- Is dense detail kept off the demo and in the inspector or prep guide?
- Does the demo use the customer's brand colors (provided, or found by web search from name and country) as accents, without hurting contrast or legibility?

### Output

- Are all three files saved inside `Customers/<Customer Name>/`?
- Is the folder named with a clean customer name?

If the answer to any key question is no, revise before output.

---

## Final response after building

When the files are created, respond with:

- links to the demo, the prep guide, and the leave-behind;
- one line naming the visual archetype;
- the agent roster;
- live IQs and expansion IQs;
- the human interaction surface used;
- the business moment used.

Keep the response short and practical.

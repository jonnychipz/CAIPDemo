# The Demo Journey: Experience Patterns, Presentation Contract and Experiences

Reference file of the **microsoft-iq-field-experience-builder** skill. Read it in full before you recommend experiences (Phase 2, step 9) and again before you build the demo (Phase 3). These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Experience Pattern Library
- Presentation Contract (Mandatory)
  - Interaction and state rules
  - "Powered by" copy (adapt the nouns; never add performance numbers)
- Where people meet the agents (experiences)
  - Choose the experiences
- Shared Design System

---

## Experience Pattern Library

Patterns compose; one is primary, others embedded. Agent coordination and IQ visibility are non-negotiable.

- **Pattern A — Data-to-insight:** upload or sample data → processing → dashboard → record detail with agents.
- **Pattern B — Command center (default primary):** a populated, branded dashboard opens first; alerts and records
  launch agents.
- **Pattern C — Conversational (embedded):** record-bound chat with the agents, never a generic chatbot.
- **Pattern D — Workflow orchestration (default embedded):** the optional replay phases with a human decision between stages.
- **Pattern E — Canvas:** parallel agent panels for planning or research synthesis.
- **Pattern F — Before and after:** today's manual path against the agent path, for ROI stories.
- **Pattern G — Teams channel:** people @mention a Foundry agent in a channel; a live progress card with honest time
  worked; a result card with facts, sources and actions; an approval and the follow-up. Work IQ in scope.
- **Pattern H — Customer website with an assistant:** a page in the style of the customer's public site,
  personalized for one signed-in person, with a chat button at the bottom right that answers, launches a guided
  flow and hands off to a person. No Work IQ.
- **Pattern I — Voice agent:** a natural-sounding voice line on Foundry voice agents (speech-to-speech or cascaded)
  with a live transcript, tool calls, a specialist agent or a warm hand-off, the trace and the agent setup, played in a
  synthetic preview voice that stands in for the production HD voice. No Work IQ on a customer line.

Patterns G, H and I reuse the same agents, record IDs and numbers as the dashboard. See *Where people meet the
agents* below and `experiences` in the schema.

## Presentation Contract (Mandatory)

Default journey (Pattern B + D + embedded C), in this order:

1. **Customer dashboard opens first:** customer-branded header (the customer's logo, or monogram initials, application name, a "Microsoft IQ
   Platform" indicator and a "Simulated data" note), 4 KPIs, 3 or 4 alerts, filters and a queue of 10–12 coherent records, each a different story.
   It must look like the customer's own application, not a Microsoft catalog.
2. **A record or alert launches the agents** with a scenario-specific control ("Run prior-auth agents",
   "Investigate complaint"). The selected record stays identifiable.
3. **The agent workspace** opens as a large panel with a clear back control: record profile (left) · agent stream
   and work product (center) · record-bound chat (right).
4. **The named steps** in a stepper: **Investigates → Develops alternatives → Coordinates → [Human decision] →
   Executes approved work → Monitors** (a step with no agent is left out). Agent cards appear as their step runs, with findings, IQ attribution,
   toolbox, runtime and model. Progress follows workflow state, not timers alone; a "Skip replay" control finishes the current step instantly. Each agent works for its honest time
   (`minutes`), replayed as a time-lapse: a run clock, progress lines and "Done in N min", with a pace control.
   The orchestration pattern shapes the replay: agents whose inputs are ready run in parallel (concurrent, manager,
   Magentic, with the Magentic task ledger above the stream), a group chat's agents take turns in one shared thread
   (rounds, the speaker highlighted, the agreed outcome), and a combined design shows a banner for each part.
5. **Human decision:** Approve, Revise or Reject with distinct, visible consequences. Revise changes the plan and
   asks again; Reject stops with no changes made.
6. **Executes approved work:** the approved changes and communications are prepared for review or submitted through
   approval-gated tools.
7. **Monitors:** a daily summary and an action tracker; one dashboard KPI updates and stays updated when the panel
   closes.
8. **Knowledge popup** ("Sources"): opened from any finding's source link, from chat answers and from the toolbar.
   Styled like the Microsoft 365 Copilot Sources panel: **References** and **Customization** tabs, a **Citations**
   list where each item shows its IQ, title and one-line detail (Web IQ adds domain and retrieval time), plus a
   "How the agents built this answer" view: one row per IQ (what it found → why it matters) and the combined answer.
   Footer: "Simulated sources — shown for demo purposes only."
9. **Record-bound chat:** opens with the record ID, the workflow revision and the agent answering; 3–5
   scenario-specific suggested prompts; answers cite sources and open the popup; unsupported questions get an
   honest limitation.
10. **How it works · Microsoft IQ Platform** — one modal with seven tabs, opened from the next-steps bar or **A**,
    always opening on the **Microsoft IQ Platform** tab.
    Visual first: diagrams, motion and color, not tables. Label every tab conceptual and the data simulated.
    - **Microsoft IQ Platform** (opens first): where people work (Microsoft 365 Copilot, Teams, Copilot Studio, the customer's app)
      → **Agents** in Foundry Agent Service (each with runtime badge — hosted, prompt or a Copilot Studio agent
      built in Copilot Studio — harness and model family; a models strip: OpenAI · Anthropic · Microsoft MAI ·
      10,000+ in the catalog) → **Context** through the **Enterprise Toolbox** and the **Use-case Toolbox** (IQ tools
      color-coded, action tools tagged Approval; the use-case toolbox holds the Fabric IQ ontology) → the IQ tiles and
      their sources (Fabric IQ names the ontology, Foundry IQ the knowledge base) → **Foundation** (Microsoft Entra Agent ID, guardrails, evaluation
      and Agent Optimizer, tracing and monitoring) → **Agent 365 alongside**. **Play the request** (6–8 steps) lights
      the path; selecting an agent lights its toolboxes and IQs.
    - **Agents working together:** a flow diagram of every agent, the person who decides, the record
      that started the work and the system each approved action reaches. Edges are typed — agent-to-agent call,
      handoff with context, person approves, approved action through a toolbox, learns and repeats — and each carries
      a step number, a short label and the color of the IQ that informed it. **Play the handoffs** (as many handoffs as the process needs) lights
      each step's edges with moving dots and lists what moves; selecting a node shows what it receives, hands off,
      calls (toolboxes) and produces. No label may cover an agent. The orchestration pattern and its reason
      (`patternWhy`) show with the team: a group chat as a shared-thread node with a chat turn to each member, the
      Magentic or manager coordinator badged, and each part of a combined design.
    - **Fabric IQ · from models to meaning:** the strip *Power BI semantic models → Generate the ontology → Fabric IQ
      ontology (entity types, relationships, metrics, rules) → used by Foundry agents through the toolbox, Microsoft
      365 Copilot, Copilot Studio agents and Power BI*; an **ontology graph** (one center entity, 4–8 entity types,
      labeled relationships); **metrics from the semantic models** (entity · measure); **Organizes your data in
      OneLake** (the lakehouse with Bronze, Silver and Gold, and entity ← source bindings marked Mirrored, Shortcut or
      Lakehouse table); **Guardrails the data** (a business rule, row-level security, labels). **Ask the question**
      (3–5 steps) lights the path one business question takes through the ontology to the governed answer.
    - **Foundry IQ · knowledge agents can trust:** two views behind a switch. *How it answers:* the persona's
      multi-part question; **Plan** (an LLM splits it into focused subqueries; retrieval reasoning minimal · low ·
      medium); **Search selected authorized sources** (one row per knowledge source: icon, indexed or
      remote, "as the caller", the subquery → the result and its citation number); **Merge, rerank, answer** (the
      answer with numbered citations and the citation list); the bar "Only what this person may see: ACLs,
      source-specific access controls configured and verified"; **Runs as the caller** (the same question
      asked by someone with less access, with the trimmed answer and what was withheld); and the knowledge base card
      (its name, the agents that share it, and: shared by many agents · indexed or remote sources · ACLs and Purview
      labels enforced · a citation for every claim · runs as the caller (Entra) · connects to Copilot Studio).
      *Versus traditional RAG:* one question from two people, one authorized and one not (for example a
      contractor). Traditional RAG, labeled "a common pattern, not a product" (copied out → one vector index,
      permissions lost → one vector search for everyone → top-k chunks, restricted ones too → model answer; one
      pipeline per app, stale copies, no citations), gives both the same uncited answer, overshared. Foundry IQ
      (plan → as the caller → the knowledge sources → semantic rerank → cited results) gives the full, cited answer
      to one and a trimmed answer to the other. **Run the retrieval** (6 steps) walks both views. Show no GA or
      preview labels on this tab.
    - **Harness and models:** choose an agent; its card shows the runtime (hosted · your code, prompt · no code,
      Copilot Studio agent · low code), **Framework or harness** chips (Agent Framework, LangGraph, Claude
      Agent SDK, GitHub Copilot SDK, OpenAI Agents SDK, Your own code) and **Model** chips (OpenAI, Anthropic,
      Microsoft MAI, Meta, Mistral AI, xAI, DeepSeek, Cohere, 10,000+ in the catalog) with the current choices
      checked and a "Ready to deploy" status. Choosing another chip shows a what-if: only that layer changes, while
      identity, toolboxes, IQ context, guardrails, evaluations and Agent 365 stay the same, with **Compare in the Agent
      Optimizer**. Show why this runtime, harness and model.
    - **Agent details:** the runtime choices in Microsoft Foundry with where each is used here, and the Foundry Dev
      Pack; **Inside each agent**, a card per agent (receives → core → returns), each opening a panel with its inputs
      and outputs, model and framework, IQs, toolboxes, tools and knowledge, a sample input and output, why this model,
      runtime and framework, what happens when something goes wrong, how it is tested and Learn links; the collapsed
      **Agent blueprint** (every agent side by side and editable, the edits flowing into the export); the collapsed
      **Where to run these agents**, holding the runtime choices and **Where it runs**, the hosting comparison (five
      places an agent can run against seven capabilities: built in, wire it up or not there; *Check availability*,
      never a release status); and the collapsed **Get started** section: build and deploy this team with the Foundry
      Agentic Loop plugin and the Foundry Dev Pack, with two prompts (Rapid and spec-driven) written from these agents.
    - **Across How it works:** **Full window** (F; fills the browser window, never the browser's full screen); the Fabric IQ current landscape fitted to the window (*Actual
      size* to turn it off); **Watch it answer** on Foundry IQ (question → plan → parallel search as the caller →
      merge and rerank → cited answer); **topics and entities** in the knowledge graph (`kgraph.topicMap`); the
      **Continuous improvement** walk-through (Traces, Insights, Rubric evaluators, Evaluation, Optimize, Validate and
      ship); **Microsoft Agent 365 in detail** on the Microsoft IQ tab (registry, Agent Map, four pillars, policy
      template; one collapsed view below the platform picture, replacing the open Agent 365 box); **Learn by topic** on every tab and one **Export** (E) of the blueprint, the references and
      the Learn resources, which starts empty on every load (Export 0) and holds what the reader adds. The Microsoft IQ tab keeps *Why a toolbox* and the *Foundation* collapsed (the Foundation summary names the four controls), Foundry IQ keeps its indexed and remote knowledge sources collapsed, and **Learn more** is collapsed on every tab. **In the console** the record chat waits as a slim rail while the agents work and opens by itself when they finish. **See the impact** shows the *Before agents* and *With agents* views of Agents working together. **The guided tour** keeps the scenario's stops, adds any How it works tab, the Agent Optimizer, Copilot and Teams it lacks, and ends with a choice of the voice agent and the website.
11. **Agent Optimizer:** for one agent (usually the most-used): dataset and evaluators, **Run optimization**,
    candidates evaluated in sequence, an SVG chart of quality score against cost per 1,000 runs, a candidates table,
    **Promote winner**, and the result line. Label "Simulated optimization run — illustrative values".
12. **Microsoft Copilot (at least three turns):** **Open in Microsoft Copilot** (or **Microsoft
    Copilot** in the experience switcher) opens a Copilot-style screen: left rail (New, Search, Library, Plug-ins,
    Automations, Notebooks; pinned agents including this one; Projects; Recent chats in the customer's language; the
    persona's name with a Work badge), a top bar ("Work IQ" and the model picker **"Auto ▾"**, never "Automatic"; the
    conversation's sensitivity label button appears once a labeled source is used), the greeting and a composer with
    **Chat | Cowork** (never "Conversation"). The first question types itself and runs; the next turns are the
    suggested follow-ups.
    - **Turn 1 is a plain data question answered by Copilot itself** (`kind: "data"`), with no agent and no toolbox:
      Copilot searches Power BI for the report, queries the semantic model with the persona's own access (row-level
      and object-level security), reconciles the numbers with Work IQ and answers with a chart, the model's
      sensitivity label and the note "Talk to your data, included with Microsoft 365 Copilot". The label button opens
      a popover with the label and "Enterprise data protection applies to this chat".
    - **Then the agents** (at least two turns): the chat agent's card (name, runtime, harness and model, "running in
      Microsoft 365 Copilot with [persona]'s permissions"); the **Plan** (`thought`), typed out; **2–4 steps**, each
      with the agent avatar and name (an **A2A** tag when the chat agent called a specialist), the **toolbox › IQ
      tool** colored by IQ, **↳ what it found** with its citation(s), and a tick and the honest step time (long steps
      show a progress bar). One turn adds a **Fabric IQ chart**; one drafts a **Teams post or email in an action
      card** that changes to Posted only when the person selects Post.
    - **Thinking folds when the answer is ready** into one line, "Reasoning for 18s" or "Reasoning for 6m 49s"
      (computed from the step times), with the agents' avatars; a click opens it again. Earlier turns fold when the
      next question starts.
    - **References stay collapsed** under each answer until opened: **Citations** (type icon, IQ, title, one-line
      detail and sensitivity label) and **More**. Each citation opens to its details (where it came from, the quoted
      passage or figure, freshness and permissions, what it was used for); a citation number in the answer opens the
      matching item. Caption: "Built in Microsoft Foundry · used in Microsoft 365 Copilot · governed by Agent 365".
      Footer: "AI-generated content may be incorrect".
13. **The same agents, where people meet them** (`experiences`): the switcher in the header shows all five
    experiences in the order of `experiences.include` (featured first) and the demo opens on `experiences.lead`. The keys **M**,
    **W**, **C**, **V** and **D** move between Microsoft Copilot, the customer website, the Teams channel, the voice
    agent and back to the dashboard. Each has a **Behind the scenes** view naming
    the agents and the IQs and whether Work IQ is in scope.
14. **Close/back returns to the same dashboard state** (selected record, filters, sort, scroll, workflow progress,
    approval, updated KPI). Reopening resumes; only **Reset scenario** restarts.

### Interaction and state rules

- The dashboard is usable before any agent runs. Each record has isolated state; switching records never leaks
  messages, evidence or approvals. Records without a prepared scenario show their profile and say which record the
  agents are prepared for.
- Revising evidence or constraints invalidates dependent recommendations and the approval.
- Presenter keys: **T** tour, **A** how it works, **K** knowledge popup, **O** optimizer, **M** Microsoft 365
  Copilot, **W** customer website, **C** Teams channel, **V** voice agent, **D** back to the dashboard, **S** skip
  replay, **R** reset, **Esc** close, **?** help.
- Guided tour: 12–20 stops covering the dashboard, launch, each IQ used (one "Powered by" stop each), the knowledge
  popup, the human decision, monitor, then How it works in tab order (the platform, agents working together, the
  ontology, Foundry IQ, harness and models), the optimizer and the finale.

### "Powered by" copy (adapt the nouns; never add performance numbers)

- **Powered by Work IQ** — "This context comes from Work IQ: how your people work — the threads, meetings and
  commitments around this case, seen with the signed-in person's permissions."
- **Powered by Fabric IQ** — "This comes from Fabric IQ: how your business operates — governed numbers from your
  semantic model, one definition of the truth with lineage."
- **Powered by Foundry IQ** — "This comes from Foundry IQ: what your organization knows — the current approved policy
  from your knowledge base, with the citation."
- **Powered by Web IQ** — "This comes from Web IQ: what is happening in the world — a cited public passage, with its
  source and the time it was retrieved."

## Where people meet the agents (experiences)

| Experience | Who is on the other side | Context in scope | What the customer sees |
|---|---|---|---|
| Microsoft 365 Copilot | Employees | Work IQ, Fabric IQ, Foundry IQ, Web IQ | A data question answered from the Power BI semantic model, then agents doing the work, with labels, thinking and references |
| Teams channel | Employees | Work IQ, Fabric IQ, Foundry IQ, Web IQ | People @mention an agent; a live progress card; a result card with facts, sources and actions; an approval and the follow-up |
| Customer website | Members, patients, customers, citizens or partners | Fabric IQ (their own records), Foundry IQ (published policy), Web IQ | A page like the customer's site, personalized for one signed-in person; a chat button at the bottom right; a guided flow; a hand-off to a person |
| Voice agent | Usually the customer's customers (or employees, on an internal line) | Fabric IQ, Foundry IQ, Web IQ; Work IQ only on an employee line | A natural voice, a live transcript, tool calls, a specialist agent in the background, the trace and the agent setup |

### Choose the experiences

Every demo builds all five experiences, so any of them can be shown on the day. Recommend which ones to feature and in
what order, with one reason each, and which one opens first: two or three featured experiences fit a 15 to 20 minute
demo and two to four a 30 to 45 minute meeting; feature all five for a broad workshop or an executive briefing center.
List all five in `experiences.include` with the featured ones first, and set `experiences.lead`.

| Use case pattern | Recommended set (lead first) | Why |
|---|---|---|
| Employee case or queue work (claims, service cases, finance close, procurement, HR) | Dashboard, Microsoft Copilot, Teams channel | The work happens on a case; leaders ask the data a question in Copilot; the team coordinates in Teams |
| Leader or analyst insight (performance, risk, planning) | Microsoft Copilot, dashboard | It starts with a plain question on the semantic models people trust; the agents do the deeper work |
| Customer, member, patient or citizen self-service | Customer website, voice agent, dashboard | People start on the site or the phone; the dashboard shows the employee side and the handoff |
| Contact center or service desk | Voice agent, dashboard, Teams channel | Calls are the front door; the agent resolves or hands off warm; supervisors coordinate in Teams |
| Employee case work with a customer front door | Dashboard, Microsoft Copilot, Teams channel, plus the voice agent or the website | Both sides of the same case, with Work IQ only on the employee side |
| Frontline or field work (plants, stores, sites, clinics) | Teams channel, voice agent (employee line), dashboard | Hands-free voice and Teams fit people who are not at a desk |
| Sales, account or partner work | Microsoft Copilot, Teams channel, dashboard | Sellers live in Microsoft 365; agents prepare and follow through |

Adjust for the room: executives get two or three featured experiences and open on the outcome; business users get the
channel they use every day; technical audiences keep the dashboard, where How it works and the agents' detail live. For a
single-channel story, open on that experience with `experiences.lead`; the dashboard and the others stay one click away.
Copilot needs the `m365` block and the website, Teams and voice need their `experiences` blocks: write all of them,
because every experience is built.

- **One story across channels:** the same agents, record IDs, numbers and people as the dashboard. The website and the
  voice line serve the person in the scenario record; the Teams channel carries the team's side of the same case.
- **The website follows the customer's public site** (menu, hero, account panel, tiles, brand colors) with fictional
  content, a short nudge to the assistant and one answer that launches a guided flow of three to five steps ending with
  a reference number. Never copy the real site's text or images.
- **Teams requests vary in effort:** a quick answer (a minute or two) and a longer piece of work (ten minutes or more),
  each @mentioning the agent by its exact name, with a reply card of one to three actions.
- **The voice agent sounds human:** short spoken lines, at least one tool call, one specialist agent or a warm
  hand-off, and instructions with a personality, a tone, a goal and guardrails ("use only confirmed tool results;
  offer a person when unsure"), plus one barge-in (a caller line with `interrupt: true` cuts in and the agent stops and
  listens). Speech-to-speech for natural turn-taking; cascaded when the customer needs a specific recognition model or
  voice. Name the natural HD voice for production and its style (for example "Ava Dragon HD Latest", "Friendly,
  caring", or "Andrew Dragon HD Latest", "Casual, warm"). Use the customer-facing voice pattern from the Foundry voice
  agents documentation, never another customer's deck or recording.
- **How the voice plays:** the audio starts off and live captions light up each word, so the call works in any room;
  **Audio off** turns the sound on. The demo picks the most natural voices the browser offers for the agent and the
  caller (Microsoft Edge's online natural voices, such as Ava, Andrew, Emma and Brian, first) and the presenter can
  change both under **Voices**. A call summary closes the call (time, tool calls, specialist agents, handoffs).
- **Say it is a synthetic preview voice:** the browser's voice stands in for the production voice and sounds less
  natural than the real one, so the demo says so: a **Synthetic preview voice** note above the transcript names the
  production voice (`voiceName`), the audio status reads *Audio on · synthetic preview voice*, **Agent setup** marks it
  as an Azure Speech HD voice in production, and the call summary repeats it. In production the agent speaks with an
  Azure Speech HD voice through Voice Live: it reads the emotion in the words, speaks with natural pauses and emphasis,
  and handles turn-taking, interruptions, noise and echo. Script one line that says so before the call; the Seller Prep
  Guide adds an **About the voice line** note under the script. Never present the browser voice as the product's voice.

## Shared Design System

- **Layout:** Segoe UI / system font stack, 8px spacing scale, light theme by default; customer brand color on the
  header, primary buttons and active states.
- **IQ colors (never overridden by brand):** Work IQ `#0078D4`, Fabric IQ `#1FB89A`, Foundry IQ `#7B5CD6`, Web IQ
  `#F2A900` (dark ink on amber). Runtime badges: hosted `#0B556A` on `#E3F4F7`, prompt `#3B3A39` on `#F3F2F1`,
  Copilot Studio `#7A3E9D` on `#F4ECF8`. Model chips: OpenAI, Anthropic and MAI share one neutral chip style.
- **Accessibility:** contrast 4.5:1 for text, visible focus rings, `aria-live` on the agent stream and chat.
- **Self-contained:** one HTML file; no CDN, no external fonts, scripts or images, no network calls; icons as inline
  SVG or text glyphs; works via `file://`.

## What the journey adds

- **How it works, Microsoft IQ tab:** the business plugin row and each Foundry Toolbox start collapsed. *Why a toolbox* explains single sign-in, one version across the enterprise, guardrails and tool search; each toolbox lists its skills, version and tool search.
- **Agents working together** scales to fit the window, in Before agents and With agents.
- **Fabric IQ:** the Current landscape opens with **Value you have today** (people already ask data questions of their Power BI semantic models in Microsoft 365 Copilot, and Foundry agents use the same models through the Fabric IQ MCP server) and shows the historical analytics lakehouse (Databricks by default, changeable live with **Change the platform**) filled every night by ETL from the source systems. **Data Everywhere Unlocked for Agents** carries it into OneLake and shows **One copy, any engine**: Databricks, Snowflake and Fabric reading and writing the same tables.
- **See the impact** (customer edition) has levers for every input and assumption; the estimate, the range and the payback update, with **Copy assumptions** and **Reset**.
- **The experience switcher** reads clearly on the brand header, with short labels on smaller screens.
- **No What's new panel** in either file.

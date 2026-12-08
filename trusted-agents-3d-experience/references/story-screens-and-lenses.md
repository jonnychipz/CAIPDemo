# Trusted Agents 3D Experience — Story Spine, Screens, Lenses & Visual Contract

Consolidated architecture reference for the **Ignite vNext** Trusted Agents 3D Experience (`trusted-agents-3d-experience`). Every run uses the exact same bundled engine (`assets/engine.min.js`, `assets/template.html`, `assets/icons.json`, `assets/narrative.json`), light-lavender visual language, 44-beat spine, 38 popup product screen types, and embedded Microsoft Learn drawer (`assets/learn-drawer-bundle.json`). Only the story spec, customer logo, and customer brand colors change per engagement.

---

## 1. Story Spine (44 Beats Across Opening, 7 Acts & Close)

### Opening (6 Beats)
1. `title` — Hero title card: customer + Microsoft Foundry lockup, lens selector (`Who's in the room?`), Explore mode.
2. `gap` — The enterprise trust gap (McKinsey 62% experimenting / 23% scaling; Gartner 40%+ canceled / 13% governance confidence).
3. `landscape` — Three places agents run today: your cloud (Foundry + Copilot), your partners' platforms (data/SaaS systems), and your people's laptops. One trust contract must reach all three.
4. `boundary-one` — Tempting trust boundary drawn around a single data platform (`boundary.dataPlatform`). Give it credit first, then show your people, Microsoft 365 Copilot, and every other system sitting outside the line.
5. `boundary` — The right trust boundary drawn around your people and organization at the enterprise layer (Microsoft Entra + Foundry Toolbox). Every platform stays where it is and plugs in as a governed tool.
6. `team` — **Meet the team behind one trusted agent**: six fictional personas, each stamped with an **Enterprise Function Tag** (`orgTag` pill) proving trust is a team sport across the enterprise:
   - `person` → **Business** (decision owner & hero metric)
   - `builder` → **Engineering** (AI engineer building & versioning the agent)
   - `data` → **Data** (data platform lead & the shared Foundry Toolbox)
   - `security` → **Security** (guardrails, Entra Agent IDs, off switch)
   - `quality` → **Quality & Risk** (domain rubric & release bar)
   - `sponsor` → **Executive** (business sponsor, Trust Profile, ROI)
7. `decision` — One person, one daily/weekly decision, one business number that matters (`story.oneBreath` & `story.hero`).

### Act 1 — Build: Build Your Way (`a1-*`, 4 Beats)
- `a1-build` (`foundry`, stage `build`) — Choice of framework/harness (Microsoft Agent Framework, LangGraph, Claude Agent SDK, Managed Copilot harness `[Preview]`, or Your own harness) and 11,000+ models. Clickable swaps keep runtime, ID, toolbox, and guardrails unchanged.
- `a1-equip` (`foundry`, stage `equip`) — Foundry IQ knowledge bases (clickable sources with indexed/remote/public modes), reusable skills, Tool Search on, and Use Case + Enterprise toolboxes.
- `a1-runtime` (`runtime`) — Canonical hosting matrix (`assets/kb-bundle.json -> runtimeTable`): 5 columns (**Local development**, **Azure Container Apps**, **Your AKS self-hosted**, **Foundry hosted · managed** `[GA]`, **Foundry hosted · your AKS** `[Coming soon (preview)]`) × 7 trust checks, plus the **Azure AI Gateway** `[GA]` ribbon spanning every column.
- `a1-path` (`gateway`) — **Azure AI Gateway** `[GA]`: one governed path to every model and tool wherever the agent runs, with 6 interactive checks (Identity, Approved tools, Safety, Spend, Route, Record), any-provider models/tools behind it, Foundry projects as spokes, and preview pills for Auto model selection, Tool threat protection, and Private Link/VNet.
- `a1-id` (`agentid`) — **Microsoft Entra Agent ID**: created on deploy, distinct from user login, named owner, executive sponsor, acts as the signed-in person, 90-day lifecycle expiry.

### Act 2 — Build: Data & Enterprise Context (`a2-*`, 10 Beats — Revised Ignite vNext Order!)
Act 2 follows a strict pedagogical progression: establish governed data & semantic meaning → introduce `<Customer> IQ` → package it in a dedicated Business Plugin window with Foundry Toolboxes inside → zoom into Foundry Toolboxes replacing N×M rewiring → show raw plug-in rows FIRST (`a2-plugin`) → contrast with the trusted agent reasoning in real time (`a2-ask` → `a2-meaning` → `a2-reason`):

1. `a2-data` (`onelake`) — **Bring your data everywhere your business works**: starts on **Today: copies and pipelines** (legacy copies/pipelines with OneLake hidden), smoothly auto-advances (~4.5s) to **With OneLake: how each source joins** (catalog mirroring, database mirroring, shortcuts, eventstreams, Salesforce zero-copy, Link to Fabric), and lands on **Everywhere you work** (bottom-up layers feeding Microsoft 365 Copilot, Power BI, Excel, Teams and Foundry agents with the exact same sample figure). Includes inline Pause/Play/Replay control.
2. `a2-models` (`semantic`) — Interactive certified Power BI semantic model with live region/unit slicer, KPI cards, bars, trends, Direct Lake on OneLake, RLS/OLS badges.
3. `a2-ontology` (`ontology`) — Fabric IQ ontology generated from the semantic model: business entities, relationships, OneLake bindings, business rules, RLS, and Purview sensitivity labels.
4. `a2-copilot` (`copilotbi`) — Microsoft 365 Copilot answering straight from the governed Power BI model today, returning the exact report number.
5. `a2-iq` (`iq`) — **Bring your enterprise context and make it yours: `<Customer> IQ`** (fits 100% above the fold):
   - Header displays `<Customer> IQ` with a **`Powered by Microsoft IQ`** badge.
   - Four Microsoft IQ cards: **Work IQ**, **Fabric IQ**, **Foundry IQ**, **Web IQ** (permissions respected on each).
   - Direct bridge pill into `a2-bplugin`.
6. `a2-bplugin` (`bplugin`, wide) — **Package `<Customer> IQ` once as a Business Plugin** (dedicated 3-column window fitting 100% above the fold):
   - Hero banner (`rel: Frontier`) showing owner, version, live `Connected to <Customer> IQ` badge, and sibling plugins inside `<Customer> IQ`.
   - Column 1: Live connections to `<Customer> IQ` (Work, Fabric, Foundry, Web IQ with permissions kept).
   - Column 2: Interactive playbook skills and human approval boundary.
   - Column 3 (highlighted): **Foundry Toolboxes inside the Business Plugin** as governed MCP/A2A tools (domain + shared toolboxes, one sign-in, one policy, one audit trail, tool search).
   - Bottom strip: Inherited everywhere (Microsoft 365 Copilot, GitHub Copilot, Foundry agents, Other assistants) + jump to `a2-toolbox`.
7. `a2-toolbox` (`toolbox`) — **Stop rewiring every agent. Connect once in the `<Customer> Toolbox`**:
   - Interactive **Before → After** view switcher (`data-grp="tbv"`) with inline Pause/Play/Replay control:
     - **Before (starts active first)**: `Today: N×M rewiring` showing the SVG spaghetti wiring diagram (`teams × agents × tools & sources`), brittle link count, 4 concrete failure cards, and a one-click CTA to `<Customer> Toolbox`.
     - **After (auto-advances next)**: `<Customer> Toolbox` showing math reduction bar (`N×M hand-wired connections → 1 governed <Customer> Toolbox`), 4 value cards, and the use-case + shared enterprise Foundry Toolboxes positioned inside the **`<Customer> IQ` Business Plugin**.
8. `a2-plugin` (`compare`, stage `before`) — **Today: Copilot calls a plug-in, and raw rows come back** *(placed BEFORE `a2-ask` in every lens so the room sees the baseline contrast first!)*. Shows raw rows, 6 missing decision ingredients, and "Right data, no decision."
9. `a2-ask` (`chat`, stage `working`) — **`{P}` asks. `{agentShort}` reasons with `<Customer> IQ`, as `{P}`.** Multi-step reasoning loop (Plan → Foundry IQ → Fabric IQ → Work IQ → Web IQ → Tool calls → Check), every call authenticated as the signed-in person.
10. `a2-meaning` (`chat`, stage `answer`) — **A data agent returns rows. A trusted agent returns a decision.** Cited plain-language answer ending with an approval prompt, realistic execution duration (`40–65 seconds`, default `44 seconds` — NEVER `"6 seconds"`!), and the total checks through the Foundry Toolbox.
11. `a2-reason` (`compare`, stage `after`) — **Agentic reasoning is more than calling tools**: compact before-bar contrasted with full reasoning trace, cited output, and clickable bridge pills jumping directly into Acts 3, 4, and 5.

### Act 3 — Build: Proven Quality (`a3-*`, 2 Beats)
- `a3-rubric` (`rubric`) — Domain quality rubric owned by `quality` (`Quality & Risk`): 3 clickable tabs (**What good looks like**, **Known cases & red-team attacks**, **First run** showing initial score below the release bar).
- `a3-gate` (`evals`) — Release gate in CI/CD: first version (`Cannot ship`) vs. fixed version (`Ships`) evaluated against golden cases, attacks, and calibrated evaluators.

### Act 4 — Govern: Enforced Controls (`a4-*`, 5 Beats)
- `a4-guards` (`guards`) — Built-in boundaries set once by policy across 3 clickable tabs: **Four guards** (on every call), **Where it can call** (ordered egress rules outside agent code, default deny, proxy credentials, customer CA), and **Approved tools** (checked at save via Azure Policy and at run via project tool controls).
- `a4-frontdoor` (`frontdoor`) — **Act 4 · Govern · Guard every call**: every call through the Foundry Toolbox is checked both ways. Every tool (and any partner/other-cloud agent named in evidence) runs inside the customer's Toolbox (a Foundry Toolbox inside the Business Plugin, connected to the company IQ) with request and response checks (screen: **Guardrails in the Foundry Toolbox**), plus clickable **`Not on Foundry? Azure AI Gateway`** tab showing approved tools `[GA]` and Defender/Purview checks `[Preview]`.
- `a4-nearmiss` (`trace`) — Run trace showing an unexpected sensitive field blocked on a tool response before the agent reads it.
- `a4-approve` (`approval`) — Teams approval card: human sign-off required before any consequential write; agent cannot approve its own action. When the use case is read-only (`actions.mode: draft`), the card is **Draft for your sign-off**: the person signs off or sends back the agent's drafted finding, the record stays unchanged, and the agent has no write tool.
- `a4-policy` (`policy`) — **Agent controls** `[Preview]`: consequential call paused before execution; clickable **Allow / Deny / Transform** policy outcomes, versioned rule, immutable receipt, and Azure AI Gateway hooks `[Preview]`. In a read-only use case the paused call is a write the agent was never given, and the rule denies it.

### Act 5 — Govern: Trust Profile & Publishing (`a5-*`, 4 Beats)
- `a5-profile` (`profile`) — Signed 8-item **Trust Profile** (Identity, Access, Context, Tools, Guardrails, Proof, Lifecycle, Oversight).
- `a5-publish` (`publishflow`) — One-step publish from Microsoft Foundry to Teams & Microsoft 365 Copilot with pre-flight governance checks.
- `a5-policy` (`secpolicy`) — **Agent 365** security policy applied automatically on IT activation (custom Entra Conditional Access/Access packages + default Entra, Purview, Defender protections).
- `a5-teams` (`teams`) — Agent live inside the team's Teams channel posting grounded briefs (drafts for sign-off in a read-only use case) and responding to `@mentions` with citations.

### Act 6 — Optimize: Continuous Improvement (`a6-*`, 2 Beats)
- `a6-insights` (`insights`) — Live traffic **Insights** `[GA]` + **Annotations** tab showing end-user and expert ratings appended (never overwritten) into next release's evaluation dataset.
- `a6-optimize` (`optimizer`) — **The loop** (Establish → Identify → Optimize → Validate & repeat), **Agent** candidates `[GA]`, and **Cost** right-sizing `[Preview]` comparing quality vs. cost per decision.

### Act 7 — Operate: Fleet Governance & FinOps (`a7-*`, 4 Beats)
- `a7-fleet` (`registry`) — **Agent 365** fleet map & registry: Foundry agents, connected partner platforms with Entra Agent IDs, and local coding agents on laptops; click any agent for its tool/agent/user connection graph.
- `a7-laptop` (`laptop`) — **Local agents** on developer laptops: 5-step sequence (Found by Defender → Identified by Entra → Contained by Intune → Protected by Purview → Stopped in the loop by Defender).
- `a7-stop` (`registry`, stage `flagged` / `blocked`) — Ownerless/risky agent flagged with Purview/Defender/Entra risk signals, one-click kill switch, and global tool/MCP server block enforced at Azure AI Gateway `[Preview]`.
- `a7-cost` (`finops`) — 3 clickable FinOps views: **Cost in Microsoft Foundry** `[Preview]` (forecast + track/alert/block budgets per agent/project/session), **Agent 365 Business Analytics** `[Frontier]` (spend next to hours assisted, success rate, satisfaction), and **Azure AI Gateway** `[GA]` (cross-provider spend by team/app/agent with hard request-stopping budget; clearly labeled illustrative estimates).

### Close (4 Beats)
- `friday` (`outcome`) — Hero metric achieved + interactive Five Questions scorecard.
- `autopilot-intro` / `autopilot` (`autopilot`) — Autopilots in Microsoft Foundry `[Preview]` and Microsoft Autopilot `[Rolling out]`: borrowed login vs. own account, one IT-approved blueprint hired 3 ways (Group, Company-wide, Personal), and clickable Stop / Restart / Block-blueprint controls.
- `finale` (`stack`) — Enterprise trust stack summary + close message ("Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.").

---

## 2. Audience Lenses & Follow Modes

| Lens Key | Picker Label | Follows | Beats | Est. Time | Best For |
|---|---|---|---:|---:|---|
| `full` | Full story | All 6 roles | 44 | ~43 min | Mixed workshops & deep dives |
| `exec` | Executive | Decision moments | 22 | ~15 min | C-level executive briefings |
| `business` | Business | `person` (Business) | 23 | ~14 min | LOB owners, COO, CFO |
| `tech` | Technical | `builder` (Engineering) | 33 | ~22 min | CIO, CTO, AI platform leads |
| `data` | Technical · data lead *(follow mode)* | `data` (Data) | 22 | ~14 min | CDO & data platform leads (via cast card Follow) |
| `security` | Technical · security lead *(follow mode)* | `security` (Security) | 27 | ~17 min | CISO & security architects (via cast card Follow) |

Switching any lens resets the camera, world state, screens, and Trust Profile meter to that lens's first beat.

---

## 3. Built-In Microsoft Learn Drawer (the Customer's Learn Reference)

Every built 3D Experience HTML bundles `assets/learn-drawer-bundle.json`: 89 official `https://learn.microsoft.com/` links across the 9 story sections (`opening`, `act1`–`act7`, `next-steps`). This drawer is the customer's Learn reference experience; no separate Learn guide file is produced.
- Top bar shows the **`Learn`** button (`#learnBtn`, keyboard shortcut **`K`**).
- Clicking **`Learn`** pauses autoplay and opens the slide-over `.tald-panel` drawer on the active Act: that section is expanded (`.tald-sec-active`), the other 8 are collapsed, and nothing is clipped at 1600×900 or 1280×720.
- **Tailored per customer** (`window.__TA_LEARN_META__`): `focusSections` (the customer's lead acts) and `recommendedIds` (core anchors plus platform and use-case picks, 8–18 items) drive the **★ Recommended** filter; the email subject carries the customer's name.
- Presenters or customers filter by role, search, multi-select links, and export via **Copy Markdown**, **Copy for Outlook**, or **Customize / Email Selected** (clipboard safeguard over 1,800 characters).

### Voice-over and speaker coach (Ava or Andrew)
- Top bar **`Voice`** button (`#voiceBtn`, key **`A`**; the presenter view has one too) starts the chosen narrator, Ava or Andrew (Microsoft's natural voices; `Shift+A` or the name on the bar switches, one at a time, never mixed), on the current beat. The narrator reads the beat's talk track for the chosen lens (segment `<beatId>|<lens>|0`, else the default lens's) and moves on; the bar (play/pause, narrator, source, Auto-advance, speed, CC, close) floats above the stepper and the screens and the 3D framing make room for it.
- With CC on, the talk track card shows the words in the caption's place and marks the sentence being spoken; the sentence caption sits under it in the words column (to the right of the opening copy on the title beat; the close card carries its own words). The timed autoplay waits while the narrator speaks, so a beat never advances twice; camera moves, screen reveals and the Play/Pause tab tours run as usual.
- Sound: the chosen narrator's embedded recording (`--voice ava|andrew|both`) first, then that narrator live where the browser has the natural voice (Edge), else silent captions for their reading time. Never another narrator, never a robotic desktop voice.
- The presenter view carries the **speaker coach** (narrate to the room, or rehearse with the coach); see `voice-and-speaker-coach.md`.

---

## 4. Look-and-Feel & Engine Integrity Contract

- **Theme**: Strictly light lavender (`#ECE8FB` → `#FBFAFF`), white cards, deep ink (`#1E0E4A`), Foundry purple (`#5A2FC4`). No dark theme, no hand-written HTML/CSS/JS/Three.js.
- **Customer branding**: Only `customer.logo` (inline data URI, file path, or raw `<svg>`) and up to 2 brand hex colors (`customer.brand`). Red primaries automatically yield to secondary or Foundry purple because red means blocked/at-risk.
- **Release status pills**: Status words (`GA`, `Preview`, `Coming soon (preview)`, `Frontier`, `Rolling out`) appear **only** in structured `.rel` / `.reltx` pills driven by `REL` in `ta3dx_build.py` — never in captions, talk tracks, or prose.
- **Zero banned wording**: Never emit `"Cloud PC"`, `"Windows 365"`, `"Surround & Expand"`, `"trust dies"`, `"6 seconds"`, or bare `"AI Gateway"` (always write `"Azure AI Gateway"` in full).
- **Customer-safe in every edition**: the build and the verifier scan the story data and the page (`scripts/ta3dx_safe.py`) for account planning, opportunity IDs, commercial programs, compete and objection fields, seller talk tracks, propensity scoring and Microsoft Confidential material; any finding stops the build. The credit line links to feedback only in the seller edition (the plugin owner) or when the spec names `feedback.to`; a customer edition otherwise shows it as plain text, with no Microsoft personal email, first-name greeting or personal site.
- **Readability floors** (1600×900, effective size = font size × screen zoom × stage scale): content text 13 px or more, secondary 12 px, micro labels 11 px at weight 600 or more; contrast 4.5:1 for text under 18 px; no see-through text (dimmed people and choices keep solid, darker greys). Larger type never pushes the screens that fit above the fold below it (`a2-iq`, `a2-bplugin`, `a2-toolbox` are checked). These screens and `a4-approve` and `a5-teams` scale their content down (never below 86%) when the customer's words run long and the pane is at its height cap, instead of scrolling; names in the toolbox wiring diagram are never cut.
- **Offline single-file output**: Built HTML contains zero external `<script src>`, `<link href="http...">`, or external `url()` references; runs offline in Edge or Chrome, with a 2D flat map fallback when WebGL is unavailable.

# Spec Schema, Skill 1 Handoff, Positioning Library & Blueprint Export (Ignite vNext)

Consolidates the workshop `spec.json` contract, Skill 1 `engagement-brief.json` ingestion, Ignite Nov 2026 positioning & safety rules, and post-workshop Blueprint `.docx` generation.

## 1. Skill 1 Handoff (`--brief engagement-brief.json`)

Skill 1 (`trusted-agents-discovery-prep`) emits canonical `engagement-brief.json` (`schemaVersion: "2.0-vnext"`). `twb.py` consumes it directly with zero manual re-entry:

```powershell
# Option A: Materialize an editable workshop spec.json from Skill 1's brief
python scripts\twb.py init --brief engagement-brief.json --out working\twb\<slug>\spec.json

# Option B: Build directly from Skill 1's brief (or merge brief defaults with spec.json overrides)
python scripts\twb.py build --brief engagement-brief.json --out-dir working\twb\<slug>\out
python scripts\twb.py build working\twb\<slug>\spec.json --brief engagement-brief.json --out-dir working\twb\<slug>\out
```

Automatic field mapping (`twb_lib.brief_to_spec`):
- `account` (`customer`, `shortName`, `industry`, `brandColor`, `region`) → `customer.*`, `environment.region`
- `audience.stakeholders[]` (`slot`, `name`, `role`, `orgTag`) → `stakeholders[]` (maps `slot`/`orgTag` into workshop `role` while preserving canonical `orgTag`: `Executive`, `Business`, `Engineering`, `Data`, `Security`, `Quality & Risk`)
- `landscape` (`primaryDataPlatform`, `platformsInPlay[]`, `frontDoor`, `excludeVendors[]`) → `framing.*`, `data.sources[]`, and internal `discoveryBrief`
- `selectedUseCase` (`title`, `dailyDecision`, `heroMetric`, `businessOutcome`, `runSeconds`, `orgIqName`, `businessPlugin`, `persona`, `evidenceStatus`, `actions`) → `useCase.*` (with `evidenceStatus` and `actions`) and seeded `agent.skills[]` / `agent.tools[]`, sanitized for customer-safe punctuation. In draft mode (`actions.mode: "draft"`) `useCase.never[]` carries the prohibited actions, the second tool hands the cited draft to the sign-off role with no write, and the refusal is a write; otherwise the tool submits an approved action
- `candidateUseCases[]` (other than the selected one) → `workshop.candidates[]` as `{name, evidence, source}`: **candidate use cases, never pilots**. `workshop.pilots[]` stays empty until the customer confirms a pilot (intake D1); `check` warns when a brief-made spec lists pilots
- `landscape.pathway` (the one reconciled recommendation and its `deployment` evidence) and `usageRead` → internal `facts[]` and the prep guide's discovery rows (recommendation, deployment evidence, use case evidence, candidate use cases, confirmed pilots)
- Intake answers the brief can support are prefilled as **internal, unconfirmed** answers (`share: false`, `confidence` `likely` or `unknown`): A1 decision, A2 role and channel, A4 outcome (hypothesis), A6 what it must never do, B2 skills, B4 sign-off, C1 data platforms, C2 Power BI models, D1 dated deployment evidence. Only customer-confirmed answers reach the workbook
- `contextSummary` (`customerGoals[]`, `painPoints[]`, `openQuestions[]`) → `workshop.goals[]`, `workshop.blockers[]`, `gaps[]` (MSX/ACR numbers remain strictly internal `facts[]`). Goals and blockers are summarized to short complete lines that fit two lines of the slide 2 card: seller annotations and asides are dropped, a long line keeps its leading clause, and nothing is cut mid word (an ellipsis marks a cut sentence). Names are shortened to a clean phrase (`useCase.name` under 40 characters) and `workshop.agent1` is derived as `the <use case> agent` in one consistent case, under 45 characters
- `positioning` (`leadLine`, `competeStances[]`, `objectionsToPrepare[]`, `commercialPlays`) → internal `discoveryBrief` rendered only inside the Microsoft-only Prep Guide.

Standalone `spec.json` usage without `--brief` remains 100% supported.

## 2. Workshop `spec.json` Contract

See `references/example-spec-contoso.json` for a full Ignite vNext sample.

- `customer`: `name` (required), `short` (<22 chars), `industry`, `logo` (optional local PNG/JPG path), `brandColor` (`#RRGGBB`, optional)
- `workshop`: `format` (`two-day` | `half-days`), `dates[]` (2 or 4 ISO dates), `location` (<48 chars), `sponsor` (`Name, title`), `agent1` (optional; derived from `useCase.name`), `goals[]` (≤3, <90 chars), `blockers[]` (≤3, <90 chars), `pilots[]` (only pilots the customer confirmed), `candidates[]` (`{name, evidence, source}` or names: candidate use cases to place and score, not pilots)
- `useCase`: `name` (<40 chars), `decision` (<130 chars), `users`, `channel`, `outcome {measure, baseline, target}`, `success`, `never[]`, **`orgIqName`** (e.g. `"Contoso IQ"`), **`toolboxName`** (e.g. `"Contoso Toolbox"`), **`businessPlugin`** (`{name, owner, skills[]}`), **`runSeconds`** (realistic 35–55s, minimum 15)
- `agent`: `instructions[]`, `skills[]` (`"Name: what it does"` or `{name, does}`), `tools[]` (`{name, system, action, identity: "user"|"agent", approval: bool}`), `knowledge[]`, `requests[]` (3–5 golden prompts), `refuse`
- `data`: `sources[]` (`{platform, holds, path: "mirror"|"shortcut"|"in place"|"synthetic"}`), `models[]` (`{name, owner, certified: bool}`), `entities[]`, `measures[]`, `sensitivity`, `freshness`
- `environment`: `mode` (`customer` | `synthetic`), `region`, `notes` (internal)
- `framing`: `data {primary, others[], currentStep, confidence, note}`, `powerbi {level, confidence, note}`, `agents {platforms[], confidence, note}`, `github {level, confidence, note}`
- `stakeholders[]`: `{name, title, role, orgTag}` (`role` in `sponsor|owner|process|security|data|engineering|identity|risk`; `orgTag` in `Executive|Business|Engineering|Data|Security|Quality & Risk`)
- `team[]`: `{name, role}` (Microsoft delivery team)
- `facts[]`: `{text, source, confidence, audience}` (`customer` | `internal`)
- `intake`: `{A1..F4, G1, G2: {answer, source, confidence, share}}` (`share: true` only for customer-confirmed facts)
- `risks[]`, `followUps[]`, `gaps[]`, `discoveryBrief` (internal Prep Guide only)
- `deck`: `{subtitle, next, dataConfirm[], extraTiles[]}` (optional overrides)

## 3. Ignite vNext Positioning & Customer-Safety Rules

All canonical positioning talk tracks live in `assets/positioning.json` and `assets/workshop.json`. Key Ignite Nov 2026 pillars:

1. **Where It Runs (Nov 2026 Three-Category Hosting Model + Azure AI Gateway)**:
   - *Local development*: laptop or dev box with Foundry Toolkit & `azd ai` (GA)
   - *Run it yourself (self hosted)*: your containers on Azure Container Apps or AKS (GA; Agent Sandbox extension for AKS & Agent controls hooks Preview)
   - *Foundry hosted agents*: managed by Microsoft (**GA**) or on your own AKS (**Coming soon, preview**), plus managed Copilot harness (**Preview**)
   - Pair any hosting path with **Azure AI Gateway (GA)** for universal model aliases, MCP federation, spend limits, Content Safety, and OpenTelemetry call records.
2. **Microsoft IQ → `<Customer> IQ` Business Plugin + `<Customer> Toolbox` (Act 2)**:
   - Frame Work IQ, Fabric IQ, Foundry IQ, and Web IQ as **Bring your Enterprise Context and make it yours (`<Customer> IQ`)** packaged as reusable **Business Plugins (Frontier/Preview)**.
   - Expose `<Customer> IQ` and enterprise systems once through **`<Customer> Toolbox`** (Foundry Toolbox GA) to eliminate N×M multi-agent / multi-tool rewiring.
3. **Agent Controls & Egress Guardrails (Act 4)**:
   - External **Agent controls (Preview)** policy hooks evaluate consequential tool calls (allow / deny / transform) with versioned receipts, paired with **network egress controls (GA)** and **Purview DLP (GA)**.
4. **Continuous Improvement Loop (Act 6)**:
   - Four stages: **Establish → Identify → Optimize → Validate**, powered by **Insights (GA, incl. LangGraph/LangChain/CrewAI)**, **Agent Optimizer (GA)**, **Cost & Skill Optimization (Preview)**, and **Managed & Programmed Training (Preview)**.
5. **Local Agents on Devices, Agent FinOps & Autopilots (Act 7 & Close)**:
   - Local agents governed by **Defender discovery & runtime protection (GA)**, **Entra Agent ID (Preview)**, **Intune execution containers (Preview)**, and **Purview (Preview)**.
   - **Agent FinOps**: Azure AI Gateway spend caps (GA), **Cost in Microsoft Foundry & cost controls (Preview)**, **Agent 365 Business Analytics (Frontier)**.
   - **Microsoft Perception (GA, Nov 2026)**: internal guide awareness only (never on customer slides unless requested; Dynamic Agent Risk is Preview).
   - **Autopilots & Blueprints (Frontier/Preview)**: governed digital teammates hired from approved Blueprints.

### Non-Negotiable Customer Safety (`twb.py check`)
Customer-facing files (`.pptx`, `.xlsx`, `.docx`) MUST NEVER contain:
- Competitor agent product names (`Agentforce`, `Einstein`, `Joule`, `Now Assist`, `Agentspace`, `Gemini Enterprise`, `Bedrock`, `AgentCore`, `Cortex`, `Genie`, `Agent Bricks`, `Mosaic`, `watsonx`, `Glean`)
- Internal sales terms (`MSX`, `ACR`, `pipeline value`, `propensity`, `Go Big`, `consumption`, `upsell`, `Microsoft Confidential`, `internal only`) or comparison words (`versus`, `vs`, `compete`, `displace`)
- Banned framing (`hackathon`, `build sprint`, `we build your agent`, `agent #1`, `finished solution`, `send us your data`, `it all works today`)
- Em dashes (`—`), en dashes (`–`), spaced hyphens (` - `), or compound hyphens (`two-day`, `end-to-end`, `row-level`) outside proper names and URLs.

## 4. Generating the Post-Workshop Blueprint (`.docx`)

After the workshop, run `twb.py blueprint` directly against the filled Blueprint Workbook `.xlsx` (or a Cowork JSON export of `cells`):

```powershell
python scripts\twb.py blueprint working\twb\<slug>\spec.json --export "working\twb\<slug>\out\<Customer> Trusted Agents Blueprint Workbook.xlsx" --out-dir working\twb\<slug>\out
```

Outputs:
- `<out>\<Customer> Trusted Agents Blueprint.docx` — native, executive-styled Word document (purple headers, repeating table header rows, explicit column widths, 1" margins, right-aligned header) generated directly via `python-docx`.
- `<out>\blueprint\blueprint.md`, `patches.json`, and `blueprint.json` (decision counts & output safety audit) for optional live document editing.

Every table in the workbook (`Decisions`, `Use Case Agent`, `Positioning Framework`, `Trust Profile`, `Action Plan`) is located dynamically by header row, so added rows never break export.

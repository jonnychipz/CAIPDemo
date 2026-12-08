# `engagement-brief.json` Schema & Downstream Handoff Contract

`engagement-brief.json` (`schemaVersion: "2.0-vnext"`) is the canonical handoff contract emitted by **Skill 1 (`trusted-agents-discovery-prep`)** and consumed by the three downstream skills of the Trusted Agents Experience Builder plugin: `trusted-agents-3d-experience`, `trusted-agents-curated-walkthrough`, and `trusted-agents-workshop-builder`.

The schema stays backward compatible: the `walkthrough` and `usageRead` blocks and the framework v2 `positioning` fields are optional and additive (older briefs without them remain valid), and every earlier field, including `positioning.commercialPlays.workshopBridge`, is unchanged.

## Top-Level Schema (`2.0-vnext`)

```json
{
  "schemaVersion": "2.0-vnext",
  "generatedAt": "2026-11-30T16:30:00Z",
  "account": {
    "customer": "Contoso Health",
    "shortName": "Contoso",
    "slug": "contoso-health",
    "industry": "Healthcare",
    "vertical": "Integrated Health System",
    "region": "US East",
    "brandColor": "#5A2FC4"
  },
  "audience": {
    "primaryCut": "exec",
    "rolesInRoom": ["Chief Information Officer", "Chief Information Security Officer", "Chief Data Officer", "VP of Clinical Operations", "Head of AI Platform Engineering"],
    "stakeholders": [
      {"slot": "person", "name": "Maya Patel", "role": "VP of Clinical Operations", "orgTag": "Business"},
      {"slot": "builder", "name": "David Chen", "role": "Head of AI Platform Engineering", "orgTag": "Engineering"},
      {"slot": "dataLead", "name": "Elena Morales", "role": "Chief Data Officer", "orgTag": "Data"},
      {"slot": "ciso", "name": "Marcus Vance", "role": "Chief Information Security Officer", "orgTag": "Security"},
      {"slot": "qualityLead", "name": "Dr. Priya Nair", "role": "Director of Clinical Quality & Risk", "orgTag": "Quality & Risk"},
      {"slot": "sponsor", "name": "Claire Bennett", "role": "Chief Information Officer", "orgTag": "Executive"}
    ]
  },
  "landscape": {
    "primaryDataPlatform": "databricks",
    "narrativeLead": "dbx",
    "platformsInPlay": ["Azure Databricks", "Microsoft Fabric", "Power BI", "Microsoft 365 Copilot", "Microsoft Foundry", "Epic"],
    "excludeVendors": ["Snowflake", "Salesforce", "ServiceNow", "SAP", "Workday", "AWS", "Google Cloud"],
    "frontDoor": {"key": "both", "label": "Copilot wall to wall + Power BI at scale", "active": true},
    "archetype": {
      "key": "CPB-DBX",
      "baseKey": "TRI-DBX",
      "label": "Copilot + Power BI · Databricks",
      "tier": "Three or four of four high",
      "tierRank": 1,
      "highSignals": 4,
      "usageObserved": true
    },
    "pathway": {
      "key": "pursue",
      "label": "Pursue now",
      "next": "Coordinate with the account team, then ask for 30 minutes to test the trust gap. (...)",
      "stage": "building",
      "stageLabel": "Building agents",
      "stageConfirmed": true,
      "why": ["Usage indicators are strong: (...)", "Fit rules read pursue now (...)", "Agent deployment: Building agents: pilots or prototypes (dated evidence). Evidence: \u201cCISO froze three departmental agent pilots (...)\u201d (Teams Meeting, 2026-11-18)."],
      "conditions": [],
      "usageIndicators": {"key": "pursue", "strength": "Strong", "why": ["Copilot wall to wall + Power BI at scale (front-door scale), (...)", "Azure Databricks $985K over 12 of 12 months, above the $250K high bar"]},
      "salesReadiness": {"key": "pursue", "label": "Pursue now", "when": "Agents strong: Foundry models high, or in production or scaling at Tier 4 or better."},
      "deployment": {
        "stage": "building", "label": "Building agents: pilots or prototypes (dated evidence)", "confirmed": true, "agentInitiative": true,
        "evidence": [{"kind": "pilot", "source": "Teams Meeting", "title": "...", "date": "2026-11-18", "quote": "CISO froze three departmental agent pilots (...)", "blocked": true},
                     {"kind": "pipeline", "source": "MSX", "title": "...", "date": "", "quote": "... (03 - Solution Envisioning), Hosted Agents milestone"}],
        "notConfirmed": [], "rule": "A pilot or production claim needs a dated, non-negated statement (...)"
      }
    }
  },
  "contextSummary": {
    "sourcesUsed": ["Work IQ (Teams Meetings, Chats, Mail, Shared Docs)", "MSX Pipeline & Sales Programs", "Propensity Usage & ACR Export"],
    "customerGoals": ["..."],
    "painPoints": ["..."],
    "openQuestions": ["..."],
    "activeOpportunities": [{"number": "7-CONTOSO001", "name": "...", "stage": "...", "foundry": 620000, "taTagged": false}]
  },
  "selectedUseCase": {
    "id": "uc-1",
    "title": "Discharge Readiness & Care-Gap Orchestrator",
    "businessOutcome": "Cut complex discharge planning time from 28 min to under 4 min and reduce avoidable 30-day readmissions.",
    "technicalOutcome": "Hosted LangGraph agent on Microsoft Foundry with Entra Agent ID, Databricks Unity Catalog OBO passthrough, PHI tool-response guardrails, and human sign-off in Teams.",
    "heroMetric": {"label": "Discharge readiness review time", "before": "28 min", "after": "4 min"},
    "dailyDecision": "Confirm whether a complex inpatient is clinically, financially, and logistically clear for safe discharge today.",
    "runSeconds": 44,
    "orgIqName": "Contoso Health IQ",
    "businessPlugin": {
      "name": "Contoso Health IQ — Clinical Operations Plugin",
      "owner": "Clinical Operations & AI Platform CoE",
      "skills": [
        "discharge-readiness-brief",
        "care-gap-reconciler",
        "payer-formulary-check",
        "clinician-signoff-router"
      ]
    },
    "persona": "Discharge Planner",
    "evidenceStatus": "dated account evidence",
    "actions": {"mode": "draft", "allowed": ["discharge readiness brief", "care gap reconciler"], "prohibited": ["write to a system of record", "make the final decision"],
                "signOff": "Discharge Planner", "source": "derived from the use case text: the agent drafts, a person decides"}
  },
  "candidateUseCases": [ "...4+ use-case objects sharing the exact selectedUseCase shape..." ],
  "positioning": {
    "leadLine": "Start in Copilot, on the semantic models you trust. Run every agent on Microsoft Foundry, with Databricks as a governed tool.",
    "recommendedActs": [
      {"act": 1, "group": "BUILD", "name": "Build your way", "emphasis": "Lead", "why": ["..."]},
      {"act": 2, "group": "BUILD", "name": "Data where it lives", "emphasis": "Lead", "why": ["..."]}
    ],
    "recommendedLearnSections": ["opening", "act1", "act2", "act4", "act5", "act7", "next-steps"],
    "competeStances": [
      {"layer": "Where people work", "stance": "LEAD", "play": "..."},
      {"layer": "Entra + Agent 365", "stance": "LEAD", "play": "..."}
    ],
    "objectionsToPrepare": [
      {"hear": "...", "reframe": "...", "bring": "...", "proof": "..."}
    ],
    "commercialPlays": {
      "goBig": {"fit": "Strong", "levers": ["paygo", "caco", "ede", "ptu"], "why": ["..."]},
      "aiFlexPlan": {"fit": "Strong", "path": "renewal", "workloads": ["..."], "why": ["..."]},
      "mcemStage": "Inspire & Design",
      "workshopBridge": "2-Day Trusted Agents Strategy Workshop — Trust Scorecard + Architecture + Agent #1 Charter"
    }
  },
  "walkthrough": {
    "audienceCut": "exec",
    "timeBudgetMinutes": 45,
    "focusActs": [2, 1, 4],
    "recommendedLearnSections": ["opening", "act1", "act2", "act3", "act4", "act7", "next-steps"],
    "proofMoments": [
      {"act": 2, "beat": "a2-toolbox", "moment": "Stop rewiring every agent: point-to-point connections collapse into one governed Contoso Health Toolbox", "why": "Clinicians spend 25–30 minutes reconciling Epic orders, Databricks risk tables, and PDF payer guidelines per patient"},
      {"act": 4, "beat": "a4-nearmiss", "moment": "The near miss: sensitive data in a tool response is caught and masked before the model sees it", "why": "Three clinical/ops agent pilots frozen by CISO due to shared service principals and unmonitored tool responses"}
    ],
    "powerBiModels": [{"name": "Clinical Quality & Readmissions", "sitsOn": "Azure Databricks gold tables (confirm)", "owner": "Elena Morales (CDO)", "source": "input"}],
    "fabricContext": {
      "primaryDataPlatform": "databricks",
      "narrativeLead": "dbx",
      "databricksInPlay": true,
      "fabricInPlay": true,
      "powerBiInPlay": true,
      "oneLakeJoin": "Mirrored Azure Databricks catalog in OneLake: Unity Catalog tables are read in place through shortcuts, nothing is copied",
      "fabricIq": "Extend the Power BI semantic models into a Fabric IQ ontology so every agent reads the same business meaning"
    },
    "positioningStance": {
      "stance": "coexist",
      "headline": "Start in Copilot, on the semantic models you trust. Run every agent on Microsoft Foundry, with Databricks as a governed tool.",
      "customerLine": "Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.",
      "dataEstate": "Keep Gold in Azure Databricks under Unity Catalog. Mirror the Unity Catalog into OneLake as an option, not a prerequisite."
    }
  }
}
```

### One Seller Recommendation (`landscape.pathway`, mirrored in `positioning.fitRead`)

`tadp_analyze.py` keeps three reads apart and reconciles them into one recommendation; the guide shows only that one verdict badge.

| Read | What it uses | What it cannot do |
|---|---|---|
| `usageIndicators` (`strength`: Strong, Moderate, Light, Not observed) | Front-door scale, high signals, agent billing, momentum | Prove that an agent pilot or a production agent exists |
| `salesReadiness` (the fit rules: pursue, qualify, explore, low, validate) | FIT and RULES on agent and data strength | Know the sponsor, the timing or the agent platform of choice |
| `deployment` (`stage` exploring, building, production; `confirmed`) | Dated, non-negated statements in Work IQ or meeting-note **summaries** (`pilot`, `production`, `planned`), agent telemetry (`telemetry`) and MSX agent opportunities (`pipeline`, readiness only). Titles, hypotheses, questions, undated notes and negated cues ("not pilot approval", "no production agent") are listed in `notConfirmed`, never counted | Infer a pilot from a topic or a run count |

Rules: the recommendation is the more cautious of the usage and fit-rule reads (strong usage never drops below qualify); **Pursue now** also needs dated evidence (a pilot, a production agent, a planned pilot or an agent opportunity), otherwise it is held at **Qualify first** with `conditions` saying what would change it. `stage` is `building` or `production` only with a dated, quoted evidence item; otherwise `exploring` and `stageLabel` says "no agent pilot confirmed".

### Use-case action boundary and evidence status (optional)

`selectedUseCase` and each candidate carry `evidenceStatus` (`dated account evidence` when an evidence item has a dated `ref`, else `hypothesis`) and `persona`. When the input gives `actions`, or the use case text says the agent drafts and a person decides ("read only", "without letting the agent approve ...", "leaves decisions to a reviewer"), they also carry `actions: {mode: "draft" | "act", allowed[], prohibited[], signOff}`, the boundary the 3D Experience and the workshop honour (draft mode: no writes, a human signs off).

### Input shapes and coverage

`acr.<dbx|fab|fmod|fsvc>` is a list of monthly values, oldest first, `null` for months not observed (a bare number is rejected: it is ambiguous). `copilot.seats|mau|eligibleIW|eligibleEDU` and `powerbi.mau` take a monthly list **or a single snapshot number**; a single observed value is labelled *snapshot*. Numeric text ("12,006", "$70K") is read with a warning. `signals.<name>` is monthly ACR in **dollars** (`Foundry Agent`, `Azure Agent Service`, `Search`, `Document Intelligence`, `Copilot Studio`); a run count must say so, either by its key (`Foundry Agent runs`) or as `{"unit": "runs", "values": [...]}`, and is then shown as a count ("13 runs"), never as dollars; whole numbers under 1,000 on an agent key raise a warning. `candidateUseCases[].evidence` is a list of `{text, source, ref}` (`ref` a date such as `2026-11-17` when the item is dated); a bare text becomes `{text, source: "seller", ref: ""}`. `valueMap` rows are `{pain, how, act, outcome}`. `tadp_guide.py` refuses a brief whose shapes are wrong (exit 2, path and expected shape) before it renders anything. Malformed input stops the analyzer (exit 2) with the path and the expected shape. Every ACR total carries its coverage, for example `$305K over 5 of 12 months` (`analysis.estate.rows[].coverage`, `usageRead.signals[].observed {acr12, monthsObserved, monthsInWindow, qoq}`); seats and users carry `observed {seats, eligible, penetration, wallToWall, mau, snapshot}` so other skills never re-parse prose.

### `walkthrough` Intent Block (optional, pre-fills the curated walkthrough)

| Field | Source in `tadp_analyze.py` | Used by |
|---|---|---|
| `audienceCut` | `audience.primaryCut` (or `--cut`) | Curated walkthrough cut; 3D `defaultLens` |
| `timeBudgetMinutes` | Input `walkthrough.timeBudgetMinutes` or `meeting.minutes`, else by cut (exec/business 30, data/security 45, tech 60, full 90) | Curated walkthrough pacing |
| `focusActs` | Input `walkthrough.focusActs`, else the acts ranked `Lead` | Curated walkthrough emphasis; 3D Learn drawer focus sections |
| `proofMoments[]` | One per focus act: `{act, beat, moment, why}`, with `why` taken from the customer's own pain points or goals (never pipeline or usage data) | Live click moments in the walkthrough and the 3D Experience |
| `powerBiModels[]` | Input `walkthrough.powerBiModels`, `powerbi.models`, or `semanticModels` (empty when none named; a gap asks for them) | Walkthrough semantic-model screens; 3D `semanticModel.name` |
| `fabricContext` | Detected platforms and narrative lead: `oneLakeJoin` (mirroring vs. shortcuts stated correctly) and `fabricIq` | Walkthrough data-estate framing |
| `positioningStance` | `stance` (`coexist`, `extend`, `unify`, `harden`, `discover`), `headline`, `customerLine`, `dataEstate` | Walkthrough positioning; stripped from the 3D Experience |

### `usageRead` Block (optional, additive): learn first, ask what the data can't tell you

Written from `propensity-framework.json` → `usageSignals`. Internal only (it carries usage figures); the 3D Experience drops it.

```json
"usageRead": {
  "framework": "trusted-agents-propensity-framework.vnext.2026-11-09.v2",
  "asOf": "2026-11-09",
  "rule": "Learn first: read every signal below. Ask what the data cannot tell you (...). Then position.",
  "ruleSteps": [{"step": "Learn", "do": "..."}, {"step": "Ask", "do": "..."}, {"step": "Position", "do": "..."}],
  "usageObserved": true,
  "observedSignals": 9,
  "signals": [
    {"key": "databricks", "name": "Azure Databricks consumption, band and momentum", "status": "observed",
     "value": "$0 over the last 12 closed months", "level": "none", "levelLabel": "No Databricks consumption on Azure",
     "measures": "...", "threshold": "...", "tellsYou": "Whether the agent-platform decision is being anchored in the data platform, and how fast.",
     "meaning": "No lakehouse on Azure. Azure ACR shows no Databricks. It may still run on another cloud (...)",
     "implication": {"leadLayer": "DATA ANYWHERE", "role": "DISCOVER", "play": "Semantic models in Copilot first; OneLake shortcuts and mirroring (...)"},
     "question": "Azure consumption shows no Databricks. Does your data platform run on another cloud (Databricks on AWS or Google Cloud, Snowflake, BigQuery, Redshift) or on-premises (Teradata, Oracle, SQL Server)? (...)",
     "branches": [{"if": "Databricks on AWS or Google Cloud", "then": "Coexist. (...)", "stance": "COEXIST"}],
     "contextHint": "The account context mentions AWS while Azure shows no Databricks consumption: (...)",
     "src": ["s3:platformRows (Databricks)", "BAND_PLAY.lo", "layersFor DATA ANYWHERE", "..."]}
  ],
  "clarifyingQuestions": [
    {"signal": "databricks", "name": "...", "status": "observed", "level": "No Databricks consumption on Azure",
     "question": "...", "why": "...", "branches": [], "contextHint": null}
  ],
  "caveats": ["Accounts are TPID-level. (...)"],
  "note": "Usage-based triage (...) never a customer commitment or a forecast."
}
```

| Field | Meaning |
|---|---|
| `signals[].key` | `copilotSeats`, `powerBiUsers`, `fabric`, `databricks`, `foundryModels`, `foundryServices`, `copilotStudio`, `agentMaturity`, `breadthMomentum`, `pipelineTagging`, `macc`, `notVisible` |
| `signals[].status` | `observed`, `not observed` (value is `null`, never estimated), `inferred from context`, `always ask` |
| `signals[].level` / `levelLabel` | The framework level reached (for example `wallToWall`, `atScale`, `hi`/`em`/`lo`/`none`, `highNoData`, `notObserved`) |
| `signals[].meaning` / `implication` | What it tells you; how it shapes the positioning (`leadLayer`, `role`, `play`, `firstAgent`) |
| `signals[].question` / `branches` | The clarifying question when the level leaves a gap; the play per answer (`COEXIST`, `LEAD`, `CHECK`, `SHAPE`) |
| `signals[]` extras | `momentum` and `newWorkloads` (Databricks), `momentumRead` (breadth), `packRenewal` (Copilot Studio), `contextHint` (context names a platform Azure cannot see) |
| `clarifyingQuestions[]` | Every absent, ambiguous or invisible signal, in priority order: Databricks, Foundry models, Power BI, Fabric, Copilot, agent maturity, Foundry services, Copilot Studio, MACC, pipeline, breadth, what Azure cannot see |

### Framework v2 `positioning` Fields (additive, next to `leadLine` … `commercialPlays`)

| Field | Content | Framework source |
|---|---|---|
| `framework` | `{schema, asOf}` of the propensity framework used | `schema`, `asOf` |
| `archetypePlay` | `key`, `playbookKey`, `contextInferred` (+ `note`), `label`, `def`, `narrative`, `openingLine`, `whyTrustedAgents`, `deckVariant`, `edition`, `src` | `positioningPlaybook.archetypes` |
| `frontDoorScale` | `key` (`both`, `w2w`, `pbi`, `cpl`, `none`, `unobserved`), `label`, `definition`, `opener`, `play`, `note` | `positioningPlaybook.frontDoorScale`, `usageSignals.copilotSeats` |
| `leadLayers[]` | `{layer, role (LEAD, LEAD + COEXIST, COEXIST, DISCOVER), play, coexistWith?}` | `archetypes.<KEY>.leadLayers` (SR) |
| `leadActs[]` | `{act, name, stance, line, why, masterSlides {opener, key, newSlides}}` for the Lead acts | `actStances`, kb-bundle Seller Guide |
| `openingHook` | `{industry, title, ou, hook, anchor, note}` | `industryHooks` (HOOK) |
| `firstAgent` | `{useCase, dailyDecision, playLine, industryCandidates, charter}` | `archetypes.<KEY>.firstAgent`, IND |
| `plays` | `copilotPowerBi` or `archetype`, `databricksBand`, `databricksMomentum`, `fabricSegment`, `whitespace` | CPB_PLAYS, BAND_PLAY, LENS, FSEG |
| `proof` | Proof moments to show | `archetypes.<KEY>.proof` |
| `commercialMotion` | `{key, label, one, when, why[], next[], workloads, window[] (dated), guard, verify, asOf, audience: "internal"}` | CM, GBF (verify before quoting) |
| `fitRead` | `{key, label, when, signalsFor, gaps, next, pursueWhen, parkWhen, rulesRead {key, label, when}, usageIndicators, conditions, pathwayKey, agreesWithPathway, reconciled}`: `key`/`label` always equal `landscape.pathway` (one recommendation); `rulesRead` keeps what the fit rules alone said | FIT, RULES, deployment evidence |
| `objectionsToExpect[]`, `discoveryQuestions[]`, `winBackPlays[]`, `outreach`, `callLog`, `masterSlides`, `nextStep`, `customerFraming` | Account-matched objections, three question groups, coexist plays by platform, who to ask for, the CALL_LOG template, Master deck slides, the deeper look, the customer-safe line | OBJ, Q, landscape, CALL_LOG, RES |

## Field Constraints Enforced by `scripts/tadp_validate.py`

1. **`schemaVersion`**: Must equal `"2.0-vnext"`.
2. **`audience.primaryCut`**: Must be one of `exec`, `business`, `data`, `security`, `tech`, `full`.
3. **`audience.stakeholders[].orgTag`**: Must be one of the six enterprise ownership tags:
   - `Business`
   - `Engineering`
   - `Data`
   - `Security`
   - `Quality & Risk`
   - `Executive`
4. **`landscape.narrativeLead`**: One of `dbx`, `fab`, `dual`, `mod`, `new`.
5. **`landscape.excludeVendors`**: Array of major platform vendors absent from the account estate so the 3D experience, curated walkthrough and workshop never surface irrelevant competitor logos or screens.
6. **`selectedUseCase.runSeconds`** (and every candidate's `runSeconds`): Integer `>= 15` (target `35–55` seconds representing realistic multi-step orchestration across identity, retrieval, tool execution, guardrails, and reasoning).
7. **`selectedUseCase.orgIqName`** and **`selectedUseCase.businessPlugin`**: Required `<Customer> IQ` branding plus Business Plugin `{name, owner, skills[]}` so every downstream skill keeps consistent `<Customer> IQ` + `<Customer> Toolbox` framing.
8. **`candidateUseCases`**: Minimum 4 candidate use cases; exactly one marked `selected: true` matching `selectedUseCase.id`.
9. **No fabricated telemetry**: When ACR / M365 / Power BI usage is not supplied, `landscape.archetype.usageObserved` is `false` and no synthetic dollar amounts or seat counts appear anywhere in the brief or HTML guide.
10. **`walkthrough`** (optional): when present, `audienceCut` is a valid cut, `timeBudgetMinutes` an integer 10–240, `focusActs` a non-empty list of acts 1–7, `proofMoments` non-empty `{act, beat, moment, why}` rows, `powerBiModels` a list, `fabricContext.oneLakeJoin` and `positioningStance.stance` non-empty.
11. **`usageRead`** (optional): when present, `signals` is non-empty with a `key` and a valid `status` each; a `not observed` signal has no value and has a clarifying question; `clarifyingQuestions` rows carry `signal` and `question`; `positioning` carries the v2 fields (`archetypePlay`, `frontDoorScale`, `leadLayers` with valid roles, `commercialMotion` marked internal with `asOf`, `callLog`, …); and the guide renders the five usage/positioning sections.
12. **Wording**: neither the brief nor the guide calls anything a "secure front door" (say *the Foundry Toolbox*).
13. **Downstream skills**: the brief and the guide's Next-Skill section name only `trusted-agents-3d-experience`, `trusted-agents-curated-walkthrough`, and `trusted-agents-workshop-builder`.
14. **One recommendation**: `positioning.fitRead.key`/`label` equal `landscape.pathway`; `Pursue now` and any `building`/`production` stage need a dated, quoted evidence item (or an MSX agent opportunity for pursue); no "confirms active pilots" style claim without one; the guide shows no second, different verdict badge. Briefs from older analyzers without `pathway.deployment` get a warning to re-run.
15. **Coverage**: every observed ACR total in `analysis.estate.rows` and `usageRead` shows `N of M months`, and the guide prints it.

## How Downstream Skills Consume `engagement-brief.json`

| Downstream Skill | What It Reads From `engagement-brief.json` | Output Produced |
|---|---|---|
| **`trusted-agents-3d-experience`** | `account`, `audience.stakeholders` (with `orgTag`), `landscape.platformsInPlay`, `landscape.excludeVendors`, `contextSummary.painPoints` / `customerGoals`, `selectedUseCase` (`dailyDecision`, `runSeconds`, `heroMetric`, `orgIqName`, `businessPlugin`, `actions`), `walkthrough.focusActs` (or `positioning.recommendedActs`), `walkthrough.powerBiModels` | Customer-safe, customer-branded 7-Act 3D Experience HTML with the Microsoft Learn drawer built in and focused on the lead acts. Seller fields (`positioning.talkTrack60s`, `competeStances`, `objectionsToPrepare`, `commercialPlays`, `contextSummary.activeOpportunities`, `landscape.archetype` / `pathway` / `frontDoor`, use-case `evidence`) are stripped before the story is written. Optional seller edition adds a Microsoft Confidential prep guide. |
| **`trusted-agents-curated-walkthrough`** | `account`, `audience`, `landscape`, `selectedUseCase`, `candidateUseCases`, `walkthrough` (cut, time budget, proof moments, Power BI models, Fabric context, positioning stance) | Interactive walkthrough curated to the customer's scenario, with its intent interview pre-filled from the brief |
| **`trusted-agents-workshop-builder`** | `account`, `audience`, `contextSummary`, `selectedUseCase` (with `actions`, `evidenceStatus`), `candidateUseCases` (as candidate use cases, never as pilots), `landscape.pathway` (recommendation and deployment evidence), `usageRead` (platform facts, internal), `positioning.commercialPlays`, `positioning.competeStances` | Tailored 2-Day Trusted Agents Strategy Workshop package (workshop deck, Blueprint workbook, environment guide, prep guide, post-workshop Blueprint) |
| **`trusted-agents-coach`** | `usageRead.signals[]` (`key`, `level`, `status`, `observed` values that hydrate the profile's `usage.*` and `microsoft.*`), `landscape.pathway` (`key`, `stage`, `deployment`), `usageRead.clarifyingQuestions[].question`, `positioning.framework.schema`, `positioning.archetypePlay` (`playbookKey`, `contextInferred`, `openingLine`), `positioning.frontDoorScale.label`, `positioning.fitRead.label`, `positioning.commercialMotion.label`, `positioning.nextStep.first` | Coaching on the account's usage read and positioning |

`usageRead` and the framework v2 `positioning` fields are seller-internal: the 3D Experience builds from a whitelisted, customer-safe copy of the brief and drops them.

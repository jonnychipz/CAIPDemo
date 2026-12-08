# Trusted Agents 3D Experience — Spec Contract, Handoff, Presenting & Positioning

Consolidated authoring, adaptation, presentation, and seller-prep reference for `trusted-agents-3d-experience`. The 3D Experience is always customer-safe and always carries the built-in Microsoft Learn drawer; there is no separate Learn guide file. The seller edition adds a Microsoft Confidential prep guide next to it.

---

## 1. Two Input Paths: Skill 1 Handoff vs. Standalone Spec

### Path A (Preferred): Automatic Handoff from Skill 1 (`engagement-brief.json`)
When Skill 1 (`trusted-agents-discovery-prep`) has already produced `engagement-brief.json` (`schemaVersion: "2.0-vnext"`), convert it deterministically into a full, customer-safe 3D spec with zero re-interviewing. `scripts/ta3dx_safe.py` first keeps only the fields the story needs and cleans every string; seller fields never reach the spec or the page:

```bash
python -B scripts/ta3dx_spec.py \
  --from-brief <work_dir>/engagement-brief.json \
  --out <work_dir>/spec.json
```

Or build directly from the brief in one command (`--brief` and `--from-brief` are the same option; `--use-case-id uc-2` builds another candidate):

```bash
python -B scripts/ta3dx_build.py \
  --from-brief <work_dir>/engagement-brief.json \
  --out-dir <out_dir> --save-spec <work_dir>/spec.json
```

**Stripped before the story is written** (listed in the build summary as `sellerFieldsStripped`): `account.region`, `landscape.frontDoor`, `landscape.archetype`, `landscape.pathway`, `contextSummary.sourcesUsed`, `contextSummary.openQuestions`, `contextSummary.activeOpportunities`, `positioning.leadLine`, `positioning.talkTrack60s`, `positioning.competeStances`, `positioning.objectionsToPrepare`, `positioning.commercialPlays`, `walkthrough.positioningStance`, and each candidate's `evidence`, `whyThem`, `valueMap` and `actsFocus`. Any remaining sentence that carries an internal term is dropped, and opportunity IDs are removed. The build then checks that none of the stripped seller text appears on the page.

What `--from-brief` preserves automatically:
- Account identity (`customer.name`, `short`, `slug`, `industry`, `brand`), `defaultLens` (`audience.primaryCut`).
- All 6 stakeholders mapped to `person`, `builder`, `data`, `security`, `quality`, `sponsor` with explicit enterprise **`orgTag`** pills (`Business`, `Engineering`, `Data`, `Security`, `Quality & Risk`, `Executive`).
- **The story pack follows the selected use case's domain**, read from its own words (title, agent name, persona, decision, outcomes, plugin skills): HR, finance, claims and payer, supply chain and procurement, field operations, quality, clinical care, IT and data, or a neutral generic pack. The account's industry never chooses it: an HR use case at a health system tells an HR story (open roles, candidates, skills, a shortlist), never a patient story. The item of work comes from the decision's own noun ("an as built evidence packet" → evidence packet; "a supplier contract amendment" → contract amendment), else the domain's. The build refuses a story that mixes packs (`storyDomain:` error, also checked by `ta3dx_verify.py`): a word that belongs to another domain's story (a patient in an HR run, a work order in a quality review) is allowed only when the brief itself says it.
- **Only the systems the brief names**: the use case's `platforms`, then `platformsInPlay` (excluding the surfaces people work in and the runtime, and strictly honoring `landscape.excludeVendors`); a system that serves other work (an EHR in an HR story) appears only when the use case names it. Nothing is added: no SharePoint or Blob Storage unless named (documents show as uploaded files). `boundary.dataPlatform` from `landscape.primaryDataPlatform`.
- **What the agent may do** (`actions`): from the use case's explicit fields (`actions`, `allowedActions`, `prohibitedActions`, `constraints`, `guardrails`, `readOnly`) or its own words ("a read only pilot", "without letting the agent approve records or modify field assets", "keeping every employment decision with a person"). A read-only use case gets the **draft-for-sign-off** story: the agent finds, checks and drafts (a finding, a shortlist, a variance note, a redline), the approval beat is a named person signing off or sending back the draft in Teams, the toolbox holds no tool that writes, and the agent-controls beat denies a write. The build refuses a story that contradicts the boundary (`actionBoundary:` error).
- **The hero metric whole**: a qualifier such as "(illustrative pilot hypothesis)" stays with the label wherever the number is shown and in the Friday line; nothing is cut mid-word.
- `selectedUseCase`: `heroMetric`, `dailyDecision` (a question becomes the ask), realistic `runSeconds` (≥ 20s, default `44`), `orgIqName` (`<Customer> IQ`), `businessPlugin` (owner, skills, sources; the other plugins in the catalog stay generic, never the brief's other candidate ideas), `toolboxName` (shown with the customer's short name: `Woodgrove Toolbox`, not the legal name), and N×M `rewiring` counts. A long agent title is called by its first topic in captions and talk tracks.
- Learn drawer focus from the brief's lead acts (`walkthrough.focusActs`, else `positioning.recommendedActs` marked `Lead`, else `positioning.recommendedLearnSections`), and `defaultLens` from `walkthrough.audienceCut` (else `audience.primaryCut`).
- The customer's own Power BI semantic model name from `walkthrough.powerBiModels` when discovery named one.
- Valid `useCase` provenance (`chosenBy: "brief"`).

After generating `spec.json`, optionally refine `calls`, `answer`, `action`, `nearMiss`, `semanticModel`, `ontology`, `copilotBI`, `iq`, `quality.rubric`, and `customer.logo` with domain specifics before building.

### Path B: Standalone Run (No Skill 1 Brief Yet)
1. **Never fabricate a use case silently.** If the request did not name a specific use case, propose 4+ concrete daily/weekly decisions grounded in available evidence and wait for the seller to pick one.
2. Generate a valid starter spec:
   ```bash
   python -B scripts/ta3dx_build.py --starter \
     --customer "Contoso Health" \
     --use-case "Follow-ups before discharge" \
     --systems "Azure Databricks; Power BI; Microsoft Fabric; SharePoint; Scheduling system" \
     --use-case-named "<the user's exact words>" \
     --out <work_dir>/spec.json
   ```
3. Replace generic fields listed in the build summary (`generic.story` first: `story`, `cast.person`, `platforms`, `calls`, `answer`, `action`, `nearMiss`, `semanticModel`, `ontology`, `iq`, `quality`), rebuild, and verify.

### Sample Reference Builds (`references/example-specs.json`)
Two complete fictional samples (`contoso-health` and `contoso-energy`) ship inside `references/example-specs.json` with inline base64 SVG logos (no standalone `.svg` files):
```bash
python -B scripts/ta3dx_build.py references/example-specs.json --example contoso-health --out-dir <out_dir> --data
python -B scripts/ta3dx_build.py references/example-specs.json --example contoso-energy --out-dir <out_dir> --data
```

---

## 2. Spec Schema Quick Reference

| Section | Key Fields | Rules & Defaults |
|---|---|---|
| `useCase` | `name`, `chosenBy`, `options`, `note`, `source` | Required to build. `chosenBy`: `brief`, `user` (with `options >= 4`), `request`, or `example` (shipped samples only). |
| `customer` | `name` **(req)**, `short`, `industry`, `logo`, `brand`, `monogram` | `logo` accepts SVG/PNG file path, `data:image/...` URI, or raw `<svg>...</svg>`. Never draw/fabricate a real customer logo. `brand`: `{"primary":"#hex","secondary":"#hex"}`. |
| `agent` | `name`, `short`, `initials`, `version`, `model`, `description`, `ends` | Plain words, no status labels, no dashes (`—`/`–`/` - `). |
| `cast` | 6 slots: `person`, `builder`, `data`, `security`, `quality`, `sponsor` | Fictional names with distinct first names. Each carries `orgTag` (`Business`, `Engineering`, `Data`, `Security`, `Quality & Risk`, `Executive`). |
| `story` | `decision` **(req)**, `oneBreath` **(req, ≤32w)**, `ask` **(req, ≤170c)**, `hero.{label,before,after}` **(req)**, `today`, `friday` | Write in the customer's everyday business terms. No em-dashes, no status words. |
| `platforms[]` | 2–6 entries: `name` **(req)**, `agent`, `holds`, `logo`, `joins` | Logo and OneLake join mode (`catalog`, `mirror`, `shortcut`, `stream`, `zerocopy`, `dataverse`, `native`, `model`, `foundryiq`, `place`) auto-resolve from `name`. Azure Databricks always uses `catalog` (never `mirror`/`shortcut`). |
| `boundary` | `dataPlatform`, `dataPlatformShort`, `governs`, `word` | Defaults to Databricks, else first lakehouse/warehouse/database. |
| `agentPlatforms[]` | Up to 3 entries (`aws`, `google`, `salesforce`, `servicenow`, `sap`, or custom dict) | **Evidence-only rule**: omitted by default; appears ONLY if named in `context`, `--context`, `clouds`, or entry `evidence`. |
| `runSeconds` | Integer seconds (default `44`) | **Realistic duration rule**: multi-step reasoning agents take `30–90` seconds. Values `< 15` emit a validator warning; never use `6`. |
| `orgIqName` | String (default `<customerShort> IQ`) | Title on `a2-iq` and 3D world IQ pad; paired with `Powered by Microsoft IQ` badge. |
| `businessPlugin` | `name`, `owner`, `curatedBy`, `version`, `summary`, `skills[]`, `sources[]`, `approval`, `siblings[]` | Featured Business Plugin card on `a2-iq` (`rel: Frontier` applied automatically by builder). |
| `toolbox` & `rewiring` | `toolbox.name` (default `<customerShort> Toolbox`), `rewiring.{teams,agentsPerTeam,sources,totalConnections,failures[],toolboxName,iqPluginName}` | Powers Before/After N×M rewiring contrast on `a2-toolbox`. |
| `calls[]`, `answer`, `action`, `nearMiss` | `answer.text` **(req)**, `answer.cites[]`, `action.{title,tool,rows,approver}`, `nearMiss.{platform,what,call}` | Grounded lookups as signed-in user; write action waits for human approval. On a read-only story `action` is the draft a person signs off (no `tool`). |
| `actions` | `mode` (`act` default, or `draft` = read only), `allowed[]`, `prohibited[]`, `signOff` (cast slot), `draft` (the draft's noun) | `readOnly: true` means `draft`. `draft`: the approval beat signs off a draft, no tool writes, the policy beat denies a write. The build fails when any agent text, tool or card contradicts it (`actionBoundary:`). `--starter --read-only` writes the draft path. |
| `domain` | `hr`, `finance`, `claims`, `supply`, `field`, `quality`, `clinical`, `it`, `generic` | Set by `--from-brief` and `--starter` from the use case's words; words of another domain's story fail the build unless the brief said them (`storyDomain:`). Hand-written specs without it are not checked. |
| `feedback` | `to` (an email address), `name` (optional greeting name) | The credit line's feedback link for this page. Without it, a customer edition shows the credit as plain text (no mailto, no person's name); the seller edition defaults to the plugin owner's address. `--feedback-to` / `--feedback-name` set it on the command line. |
| `semanticModel`, `ontology`, `copilotBI`, `iq`, `knowledgeBases[]`, `skills[]` | Measures, slicer options, entities, relationships, business rules, 4 IQ examples, 2+ KBs, 2–3 skills | `ta3dx_spec.py` normalizes common aliases and shapes forgivingly. |
| `quality`, `optimize`, `insights`, `policy`, `laptop`, `fleet`, `rogue`, `finops` | `quality.before < bar <= after`, 4 rubric rows, optimization candidates, Act 4 policy rule, Act 7 local laptop agent, FinOps cost | `quality.before < bar <= after` is enforced by validator. |
| `recommendedLearnSections` | Learn focus sections (`opening`, `act1`..`act7`, `next-steps`); keep it to the 2–4 that matter | Focus sections join the drawer's **Recommended** filter. Default: the brief's lead acts, else derived from the use case's words. `--focus-sections` overrides. |
| `recommendedLearnIds` | Optional Learn catalog item IDs (e.g. `foundry-rubric-evaluators`) | Starred first; the build adds core anchors plus platform and use-case picks (8–18 in total). |

### Adapting to Unusual Estates
- **Non-Databricks data platform** (Snowflake, BigQuery, Fabric, SQL/Oracle, mainframe): set `boundary.dataPlatform`; `ta3dx_build.py` automatically adapts OneLake join explanations (`mirror`, `shortcut`, `native`, `place`).
- **Microsoft-only estate**: leave `agentPlatforms` and `clouds` empty; the Act 4 Foundry Toolbox screen (`a4-frontdoor`, Guard every call) showcases the customer's own tools cleanly without mentioning other clouds.
- **No Power BI confirmed**: use a plain `semanticModel.name` ("Operations performance model") labeled as sample data.

---

## 3. Presenting & Conversational Talk Tracks

### Before the Meeting
1. Open `<slug>-trusted-agents-3d-experience.html` in Edge or Chrome (100% offline).
2. Press **`F`** (full screen) on the shared display; press **`V`** (presenter view) and move it to your screen (allow pop-ups, or use in-page mode for rehearsal).
3. Select the room cut (`Executive`, `Business`, `Technical`, `Full story`, or Follow `Data`/`Security` from their cast card). Adjust screen zoom with **`+` / `−`**.

### Keyboard Shortcuts
| Key | Action | Key | Action |
|---|---|---|---|
| `→` / `Space` / `PgDn` | Next beat | `←` / `PgUp` | Previous beat |
| `0` · `1`–`7` · `8` | Opening · Act 1–7 · Close | `V` | Presenter view window |
| `L` | Cycle audience lens | `K` | Open Microsoft Learn drawer for active act |
| `T` | Toggle inline talk track | `S` | Show/hide popup screens |
| `Z` / `M` | Focus / Minimize active screen | `+` / `−` | Screen text size |
| `E` / `R` | Explore 3D world / Reset view | `B` / `P` / `F` / `?` | Blank / Autoplay / Fullscreen / Help |
| `A` | Voice-over: play or pause the narrator (also the **Voice** button) | `Shift+A` | Switch narrator: Ava or Andrew (one at a time) |

### High-Impact Interactive Moments to Click Live
- **`team`**: Point out the 6 colored enterprise function tags (`Business`, `Engineering`, `Data`, `Security`, `Quality & Risk`, `Executive`) — *"Nobody has to surrender their layer; everyone keeps ownership inside one contract."*
- **`a1-build` & `a1-runtime` & `a1-path`**: Swap frameworks/models live; click the 5 hosting columns + Azure AI Gateway ribbon; click a gateway check to light its 3D lamp.
- **`a2-iq`**: Point to **`<Customer> IQ`** (`Powered by Microsoft IQ`) and the **Business Plugin** card — *"Package your rules, semantic model, and playbooks once so every agent speaks your language."*
- **`a2-toolbox`**: Toggle **`Today: N×M hand-wired connections`** first to let the room feel the spaghetti wiring cost, then click **`Switch to <Customer> Toolbox →`** to show one governed endpoint.
- **`a2-plugin` → `a2-ask` → `a2-meaning`**: Show the raw plug-in rows first, then watch the agent reason across all four IQs in a realistic ~45-second run as the signed-in user.
- **`a4-guards`, `a4-frontdoor` (Guard every call), `a4-policy`**: Show Four guards → Egress default-deny → Approved tools; on the Foundry Toolbox beat pick each tool to watch a call checked both ways (Not on Foundry? Azure AI Gateway gives other agents the same checks); click Allow/Deny/Transform on Agent controls to show the policy receipt.
- **`a6-optimize`, `a7-fleet`, `a7-cost`, `autopilot`**: Compare right-sized vs. cheapest model; click agents in Agent 365 for their connection graph; click **Block the blueprint** on Autopilots to dim every copy in the 3D world.
- **`Learn` button (`K`)**: When a customer asks "Where is the documentation for that?", open the Microsoft Learn drawer right on the current Act, click **★ Recommended** for the docs picked for this customer, check 3–5, and click **Copy for Outlook** or **Email Selected**. This replaces any separate Learn handout.

### Voice-over and speaker coach (Ava or Andrew, Microsoft's natural voices)
The shared contract is `references/voice-and-speaker-coach.md` (the same player, coach and recorder as the curated walkthrough). Every page carries the **narration script** (`<script type="application/json" id="ta-voice-script">`): one segment per beat, keyed `<beatId>|<lens>|0`, holding that beat's talk track exactly as the page shows it (customer placeholders filled). Every beat carries the page's default lens (`full` unless the spec sets `defaultLens`): 44 segments. A lens whose talk differs adds its own segment (Contoso Health: 145 in all, about 80 KB); otherwise the player falls back to the default one. The script is scanned for internal-only words like every other word on the page.
- **The narrators**: **Ava** (`en-US-AvaNeural`, expressive and caring; the default) and **Andrew** (`en-US-AndrewNeural`, warm and confident). **One at a time, never mixed**: the presenter picks one and every beat plays in that voice; switching restarts the current beat in the new voice.
- **Ask up front: "Narration: Ava, Andrew or both (switchable)? Embed the recording?"** `--voice ava|andrew|both` records the default cut and embeds one block per narrator (`ta-voice-clips-ava`, `ta-voice-clips-andrew`) with sentence timings, so it sounds the same in Edge, Chrome, Safari and Teams, even where the browser has no speech voices. About 0.46 MB per narrated minute per narrator once embedded: the ~34-minute Full story adds about 16 MB per narrator (Contoso Health with both: Ava 15.6 MB, Andrew 14.1 MB, a 31 MB page); an ~11-minute room cut such as Executive about 5 MB per narrator (Contoso Health brief with both: 22 beats each, Ava 4.9 MB, Andrew 4.4 MB, an 11 MB page). A brief's room cut is the page's default lens, so the build records just the beats that cut visits; `--voice-lens exec` records another cut (every one of its beats gets its own segment, so the recording has no gaps), `all` records every lens. Recommend `both` on a room cut for a leave-behind, and one narrator or a shorter cut where size matters.
- **Without a recording** the page still narrates: the chosen narrator live where the browser has that natural voice (Edge: "Microsoft Ava Online (Natural)", "Microsoft Andrew Online (Natural)"). **Never another narrator and never a robotic desktop voice** (David, Zira, Mark): otherwise the words show as captions, sentence by sentence, for their reading time and the story still moves on.
- **Which service records it**: for real account content record with **Azure AI Speech in your own tenant**: set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`, and `TA_VOICE_BACKEND=azure` so nothing else is tried. `TA_VOICE_BACKEND=edge` uses the **public Microsoft Edge read-aloud service** (`pip install edge-tts`): fine for the fictional Contoso samples, not for a named customer's story. `TA_VOICE_BACKEND=cache` reuses earlier recordings and records nothing new; `auto` (default) tries Azure when configured, then Edge.
- **Coverage is reported, never assumed**: the build's `voice` block says `summary` ("Executive cut: Ava 22 of 22 parts, Andrew 22 of 22 parts recorded; other cuts play live in Edge or as captions"), `coverage` per narrator, `complete` and `backendPolicy`, and the page carries the same in `<meta name="ta3dx-voice">` (`ta3dx_verify.py` reports it). Promise a recording only when `complete` is true; otherwise say which parts play live or as captions. A brief's room cut records just that cut by design.
- **When recording is not possible** (no network, no backend allowed, no key) the build says so, keeps the page and exits 0. Record later: `python -B scripts/ta3dx_voice.py <page.html> --voice both` (`--check` estimates, `--strip [--voice andrew]` removes clips). A part the service skipped is named in `voice.note`; run the build again (recordings are cached).
- **In the room**: **Voice** in the top bar or `A` plays or pauses the narrator on the current beat; `Shift+A` (or the narrator's name on the bar) switches between Ava and Andrew. The bar above the stepper holds play, the narrator, the source (recorded, live or captions only), progress, **Auto-advance**, speed (0.9× to 1.25×), **CC** and close. With CC on, the talk track card takes the caption's place and marks the sentence being spoken, and the **sentence caption** sits under it in the words column, clear of the screens, the stepper and the Learn button (on the opening it sits to the right of the words; the close card carries its own words). The timed autoplay waits, and the camera, the screens and the Play/Pause tab tours (`a2-data`, `a2-toolbox`) run as usual: when the narrator finishes first, the bar pauses until the camera lands and the tour plays out, then the story moves on one beat. Any move (keys, clicks, stepper, presenter view) makes the narrator speak where you are.
- **Speaker coach (presenter view, `V`)**: the presenter view, on a second screen or in the page when pop-ups are blocked, carries the **speaker coach** above the live view. Audio always plays from the main window. It shows the narrator (Ava or Andrew, each marked Recorded, Live in this browser or Captions only), a teleprompter (previous, current and next sentence), the beat's time and "Then click: Next › <next beat>", which turns amber as the beat ends.
  - **Narrate to the room**: the narrator presents and, with Auto-advance on, moves the chosen cut on exactly like the **Voice** button; play, pause, replay, stop, **Next part** (the next beat), speed and narrator are managed from the coach. Pause for questions, then resume.
  - **Rehearse with the coach**: the narrator models the beat (**Hear it first**), then it's **your turn** with a timer against the narrator's time; **Next part** logs your time and moves on one beat. It never auto-advances. The summary (beats rehearsed, your total against the narrator's, the three beats you ran longest on) stays in this browser for this file; **Reset** clears it.

### Conversational Tone Rules
- Speak like a trusted partner in the room, never scripted or alarmist. Never use rigid phrasing like *"trust dies"*.
- Frame governance as **enabling speed and adoption**, not blocking innovation.
- Never speak GA/Preview/Frontier release status labels aloud during the customer walkthrough (the pills carry what is needed).

---

## 4. Seller Edition: Optional Prep Guide (`--edition seller`)

The default `--edition customer` delivers only the customer-safe 3D Experience. When the seller asks for prep material, build the seller edition: the same page plus the **Microsoft Confidential** 19-section internal prep guide, from Skill 1's `engagement-brief.json` (`--brief`) or a full `account.json` (`--account`):

```bash
python -B scripts/ta3dx_build.py <work_dir>/spec.json --out-dir <out_dir> \
  --edition seller --brief <work_dir>/engagement-brief.json
```

The summary's `sellerPrepGuide` gives the guide path, its check result and its classification. The guide reads the full brief (it is internal); the 3D page never does. The same guide can be built directly:

```bash
python -B scripts/ta3dx_guide.py \
  --spec <work_dir>/spec.json \
  --data <out_dir>/<slug>-x3d-data.json \
  --brief <work_dir>/engagement-brief.json \
  --out-dir <out_dir>
```

Verify the prep guide statically:
```bash
python -B scripts/ta3dx_guide.py --check-guide <out_dir>/<slug>-trusted-agents-3d-prep-guide.html
```

---

## 5. Account Positioning & Compete Guardrails (Internal Reference Only, Never on the Page)

- **Customer-safe line**: *"Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives."*
- **Never share internally-marked artifacts**: The Seller Prep Guide is **Microsoft Confidential**; only `<slug>-trusted-agents-3d-experience.html` is customer-safe.
- **Compete on where trust is anchored**: Never claim Databricks, Snowflake, AWS, Google, Salesforce, or ServiceNow lack agents, MCP, guardrails, evaluations, or identity. Give their platform credit for governing its own estate, then show why the enterprise trust boundary belongs around your people (Entra + Foundry + Agent 365) with every platform plugged in as a governed tool.
- **Azure Databricks is first-party Azure**: Never position against it; Unity Catalog gold tables stay in place, Catalog Mirroring exposes them to Fabric/Power BI without copying data, and Genie joins the Foundry Toolbox as a governed tool.
- **Mirroring vs. Shortcuts**: Never call mirrored databases "zero copy." Mirroring keeps a near real-time Delta replica; shortcuts and Databricks catalog mirroring copy nothing.
- **Commercials**: Always verify Foundry Go Big and AI Flex Plan (MCA-E) terms in EmpGuide and with Deal Desk / CE before quoting.

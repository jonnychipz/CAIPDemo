---
name: trusted-agents-3d-experience
description: "Builds the Trusted Agents 3D Experience: one interactive 3D page that walks a customer through their own agent in seven acts, with Microsoft Learn and Ava or Andrew narrating. Use for a 3D demo or immersive leave-behind."
---

# Trusted Agents 3D Experience (`trusted-agents-3d-experience`)

## First step: full set or a selection (ask before anything else)

When the user asks for this skill (or any skill of the Trusted Agents Experience Builder plugin), before doing anything else ask them with the `AskUserQuestion` tool (question prompt) whether they want:

- **The full curated set**: all five Trusted Agents skills run as one flow, in plugin order: `trusted-agents-discovery-prep`, `trusted-agents-coach`, `trusted-agents-3d-experience`, `trusted-agents-curated-walkthrough`, `trusted-agents-workshop-builder`.
- **Only a selection**: let them pick which of those five skills (multi-select; pre-select `trusted-agents-3d-experience`, the one they asked for).

Then carry on with only the skills they chose, in that order, each following its own instructions unchanged. Ask once per conversation: if the user already answered this in this conversation (for example when one Trusted Agents skill hands off to another), do not ask again; follow their earlier answer. This step only adds the question; it changes nothing else in this skill's workflow.

You build one self-contained, offline, **customer-safe** 3D Experience HTML (`<slug>-trusted-agents-3d-experience.html`) for any customer, industry and system landscape. The Microsoft Learn reference experience is **built into the page** (top-bar **Learn** button, key **`K`**): it opens on the active act, highlights the customer's focus sections and stars the recommended documents. No separate Learn guide file is ever produced.

This skill is one of five in the Trusted Agents Experience Builder plugin: `trusted-agents-discovery-prep` writes `engagement-brief.json`; this skill, `trusted-agents-coach`, `trusted-agents-curated-walkthrough` and `trusted-agents-workshop-builder` read it.

## When to use this skill

Use it for the immersive 3D story. Typical asks: "build a 3D experience for Fabrikam's claims agent", "show Contoso Energy the seven acts in 3D", "make an interactive leave-behind that walks their agent", "add Andrew's narration to the 3D experience".

Hand off when the ask is a slide presentation, PowerPoint or presenter guide built from the Master deck (`trusted-agents-curated-walkthrough`), seller prep from account context (`trusted-agents-discovery-prep`), positioning or compete advice (`trusted-agents-coach`), or the two-day workshop (`trusted-agents-workshop-builder`).

## Editions

| `--edition` | What you deliver | Who sees it |
|---|---|---|
| `customer` **(default)** | The 3D Experience HTML only, verified customer-safe, Learn drawer built in and tailored | Safe to send to the customer |
| `seller` | The same customer-safe HTML **plus** `<slug>-trusted-agents-3d-prep-guide.html` (19-section seller prep guide) | The guide is **Microsoft Confidential**, internal only |

Build the seller edition only when the seller asks for prep material. The 3D page is identical in both editions.

---

## Core Rules (Read Before Running)

1. **The bundled engine makes the experience. Never hand-write HTML, CSS, JS, SVG or Three.js.** Only `scripts/ta3dx_build.py` builds the page from a spec, using the verified assets (`engine.min.js`, `template.html`, `icons.json`, `narrative.json`, `kb-bundle.json`, `learn-drawer-bundle.json`). Never edit generated HTML, never create a dark theme, never restyle screens.
2. **Always run Python with `-B`** so no `__pycache__` is written inside the skill folder.
3. **Only three things change per customer**: the story spec (words, cast, systems, numbers), the customer's real logo (`customer.logo`), and up to two brand colors (`customer.brand`). The light-lavender world, 44-beat spine, 38 screen types, product logos, presenter view, Learn drawer and credit line are fixed.
4. **Customer-safe boundary, enforced by the scripts.** The page never carries account planning, pipeline or opportunity IDs, commercial programs, compete stances, objection handling, seller talk tracks, propensity scoring, Microsoft Confidential material, retired hosting names (`Cloud PC`, `Windows 365`), `"6 seconds"`, `"trust dies"`, or a Microsoft person's address, name greeting or personal site link. `--from-brief` strips every seller field from the brief before the story is written; the build scans the story data and the assembled page and **refuses to write** a page with a finding (exit `2`, `customerSafety:` error). Fix the spec; never bypass the scan. The credit line's feedback link uses only an address given for the page (`feedback.to` or `--feedback-to`, the presenter's own); without one the customer edition shows the credit as plain text.
5. **Never invent a use case silently, and never change what it lets the agent do.** Use the confirmed `engagement-brief.json` (`--from-brief`), the use case the user named (`--use-case-named "<their exact words>"`), or propose 4+ concrete daily or weekly decisions and wait for the user to pick. The story follows the use case's **domain** (HR, finance, claims, supply chain, field operations, quality, clinical, IT), never the account's industry, and its **action boundary** (`actions`): a read-only use case ("read only", "without letting the agent approve…", "keeping every … decision with a person") becomes the draft-for-sign-off story, where a named person signs off a draft and nothing is written. The build refuses a story that mixes domains (`storyDomain:`) or contradicts the boundary (`actionBoundary:`).
6. **Only name systems backed by evidence.** A system appears only when the brief (the use case's `platforms`, `platformsInPlay`), `--context` or the request names it; nothing is added (no SharePoint unless named), and another domain's system appears only when the use case names it. Honor `excludeVendors` strictly. A metric keeps its qualifier ("illustrative pilot hypothesis") whole.
7. **Narrative standards (checked by `ta3dx_verify.py`)**: six `orgTag` pills on `team` (`Business`, `Engineering`, `Data`, `Security`, `Quality & Risk`, `Executive`); `a2-data` starts on `Today: copies and pipelines` and plays to `Everywhere you work`; `<Customer> IQ` above the fold on `a2-iq`; the Business Plugin window on `a2-bplugin`; `a2-toolbox` starts on `Today: N×M rewiring` and switches to `<Customer> Toolbox`; Act 2 order `a2-iq` → `a2-bplugin` → `a2-toolbox` → `a2-plugin` → `a2-ask` → `a2-meaning` → `a2-reason`; `runSeconds` realistic (default `44`, never under `15`); no em dashes or prose status words in spec text; always `"Azure AI Gateway"` in full.
8. **Deliver only a verified file**: `ta3dx_build.py` reports `"verified": true`, which needs both gates in `verification`: `static` (engine, customer safety, domain, action boundary, caption fit) and `browser` (headless Chromium: every beat, layout at 1600×900 and 1280×720, Learn drawer, voice). If `browser.ran` is false (no Playwright, or `--no-browser-check`), run `ta3dx_verify.py --quick` and deliver only when it reports 0 errors. Caption fit problems are errors: shorten the named spec field.
9. **Voice-over: natural voices only, one narrator at a time.** Every page carries the narration script (the default lens's talk track, one segment per beat). The narrators are **Ava** (`en-US-AvaNeural`) and **Andrew** (`en-US-AndrewNeural`), Microsoft's natural voices; `--voice ava|andrew|both` embeds the recording. Never mix narrators: a part without a recording plays the chosen narrator live in Edge, else silent captions, never another narrator or a robotic desktop voice. For real account content record with **Azure AI Speech in the tenant** (`AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`, `TA_VOICE_BACKEND=azure`); `edge` sends the script to the public Edge read-aloud service. Report the build's `voice.summary` and promise a recording only when `voice.complete` is true. The experience follows `references/voice-and-speaker-coach.md`. Never hand-edit the script or the clips.

---

## Companion Files

- `scripts/ta3dx_build.py` — the only builder (spec, `--from-brief`, `--starter`, `--example`, `--edition`, `--doctor`, `--verify`).
- `scripts/ta3dx_spec.py` — spec front end and `--from-brief` converter (customer-safe).
- `scripts/ta3dx_safe.py` — customer-safety scan, brief sanitizer, Learn focus and recommended items.
- `scripts/ta3dx_verify.py` — doctor, static checks and headless Chromium smoke test.
- `scripts/ta3dx_guide.py` — seller edition prep guide (Microsoft Confidential).
- `scripts/ta3dx_voice.py` — records the narration with Ava, Andrew or both and embeds it (`--voice`, `--check`, `--strip`); the build imports it.
- `references/voice-and-speaker-coach.md` — the shared voice-over and speaker coach contract (narrators, consistency rules, surfaces, tests).
- `references/story-screens-and-lenses.md` — 44-beat spine, screens, lenses, Learn drawer behavior, visual contract.
- `references/spec-and-presenting.md` — spec contract, brief mapping, editions, presenting, seller guide and compete guardrails.
- `references/example-specs.json` — Contoso Health and Contoso Energy reference specs.

---

## Workflow (Phases 0–7)

`<skill>` is this skill folder, `<work_dir>` a working folder for JSON files (never `/tmp`), `<out_dir>` the deliverable folder.

### Phase 0 — Health Check (first command every run)

```bash
python -B "<skill>/scripts/ta3dx_verify.py" --doctor
```

Confirm `"ok": true`, engine `ENGINE_MARK`, and all 12 runtime files present (`runningFrom: "the packaged skill"` is the normal plugin case). If `"ok": false`, follow its repair steps; never improvise HTML.

### Phase 1 — Intake

- **Path A, brief (preferred)**: `engagement-brief.json` from `trusted-agents-discovery-prep` is in the workspace or attached. Do not re-ask what it answers (use case, cast, platforms, room cut, Learn focus, what the agent may do). Ask only for the logo file, the edition (default `customer`), the presenter's own feedback address (optional) and the voice-over question below.
- **Path B, standalone**: if the request names the customer, use case and platforms, record the user's exact words for `--use-case-named`. Otherwise propose at least 4 concrete decisions (owner, hero metric, systems touched), recommend one and wait for the pick. Never fabricate a logo: use an attached file or omit `customer.logo` for a branded monogram.
- **Both paths, ask up front: "Narration: Ava, Andrew or both (switchable)? Embed the recording?"** `--voice ava|andrew|both` records the default cut: about 0.46 MB per narrated minute per narrator once embedded, so ~16 MB per narrator for the 34-minute Full story and ~5 MB per narrator for an 11-minute room cut such as Executive (a brief's room cut is the page default); `both` doubles it. Recommend `both` on a room cut for leave-behinds, one narrator or a room cut where size matters. Without a recording the page still narrates (the chosen narrator live in Edge, else silent captions). Report the added size.

### Phase 2 — Spec

From the brief (seller fields stripped automatically; `--use-case-id uc-2` picks another candidate):

```bash
python -B "<skill>/scripts/ta3dx_spec.py" --from-brief "<work_dir>/engagement-brief.json" --out "<work_dir>/spec.json"
```

Standalone:

```bash
python -B "<skill>/scripts/ta3dx_build.py" --starter --customer "<Customer>" --use-case "<Short use case>" \
  --systems "<System 1; System 2; System 3>" --use-case-named "<user's exact words>" --out "<work_dir>/spec.json"
```

Tailor `spec.json` (shape in `references/spec-and-presenting.md`): six distinct fictional names with `orgTag`; `runSeconds` 35–65; `orgIqName`, `businessPlugin`, `toolbox.name`, `rewiring` reflect the real estate; `calls`, `answer`, `action`, `nearMiss`, `semanticModel`, `ontology`, `copilotBI`, `iq`, `knowledgeBases`, `skills`, `quality.rubric`, `policy`, `laptop` read in the customer's words. Learn tailoring: `recommendedLearnSections` (focus sections, e.g. `["act2","act4","act7"]`) and optional `recommendedLearnIds` (catalog item IDs). Keep everything customer-safe: no seller notes in any field.

### Phase 3 — Validate

```bash
python -B "<skill>/scripts/ta3dx_build.py" "<work_dir>/spec.json" --check
```

Exit `0` with `"errors": []` and `"customerSafe": true`: continue. Exit `2`: fix each named field (including any `customerSafety:` finding) and re-run.

### Phase 4 — Build

Customer edition (default):

```bash
python -B "<skill>/scripts/ta3dx_build.py" "<work_dir>/spec.json" --out-dir "<out_dir>"
```

One step from the brief: `python -B "<skill>/scripts/ta3dx_build.py" --from-brief "<work_dir>/engagement-brief.json" --out-dir "<out_dir>" --save-spec "<work_dir>/spec.json"`.

Options: `--voice ava|andrew|both` (record and embed the voice-over, default `none`; `--voice-lens <lens>|all`, default the page's default lens; if recording is not possible here the page keeps the script, the summary's `voice.note` says how to record later with `python -B scripts/ta3dx_voice.py <page.html> --voice both`, exit 0), `--logo <svg|png>`, `--brand "#PRIMARY,#SECONDARY"`, `--context <notes.txt>` (evidence for named clouds), `--focus-sections "act2,act4"` (Learn focus override), `--data` (also `<slug>-x3d-data.json` for review), `--example contoso-health|contoso-energy` (with `references/example-specs.json`).

Confirm the JSON summary: `"ok": true`, `"verified": true` (both `verification.static` and `verification.browser`), `"customerSafe": true`, `"beats": 44`, `"errors": []`, `learn.focusSections` plus `learn.recommended` (8 or more), and `voice` (`summary`, `coverage` per narrator, `complete`, `backendPolicy`; with `--voice`, `narrators` with `recorded`, `minutes` and `embeddedMB`, plus `addedMB`; a `note` names any part to record again). Options also: `--feedback-to <email> [--feedback-name <first name>]`, `--no-browser-check` (fast iteration; the page is then not verified). Learn focus comes from, in order: `--focus-sections`, the spec, the brief's lead acts, then the use case's own words.

### Phase 5 — Seller Edition (only when asked)

```bash
python -B "<skill>/scripts/ta3dx_build.py" "<work_dir>/spec.json" --out-dir "<out_dir>" \
  --edition seller --brief "<work_dir>/engagement-brief.json"
```

This also writes `<slug>-trusted-agents-3d-prep-guide.html`, `<slug>-x3d-data.json` and `<slug>-spec.json`, and checks the guide (`sellerPrepGuide.ok`). Use `--account account.json` instead of `--brief` for a full account pull. Label the guide **Microsoft Confidential: internal seller prep only** and never send it to the customer. Direct call: `python -B "<skill>/scripts/ta3dx_guide.py" --spec … --data … --brief … --out-dir …`, then `--check-guide <file>`.

### Phase 6 — Verify (headless Chromium)

```bash
python -B "<skill>/scripts/ta3dx_verify.py" "<out_dir>/<slug>-trusted-agents-3d-experience.html" --quick
```

(`--shots <dir>` saves screenshots: with `--quick` the key beats, otherwise every beat of the full story; `--static-only` without Chromium.) Require `"ok": true`, 0 errors, `"customerSafe": true`. It checks: engine stamp, light theme, offline, credit line and logo; all 44 beats in every lens with 0 console or page errors, placeholders, prose status words or bare `"AI Gateway"`; zero internal-only words; `orgTag` pills; `a2-data` and `a2-toolbox` before/after tabs; `a2-iq` and `a2-bplugin` above the fold; realistic duration; Act 2 order; the **voice-over** (narration script, one segment per beat, customer-safe; Voice button; only Ava and Andrew; each narrator's recordings counted; never a robotic voice); and the **Learn drawer** opening on the active act (Opening, Act 2, 3, 4, 7) at 1600×900 and 1280×720 with the active section expanded, **0 clipped sections**, 0 overflow, a tailored Recommended filter, multi-select and clean close.

### Phase 7 — Deliver

- **Customer deliverable**: `<out_dir>/<slug>-trusted-agents-3d-experience.html` (offline in Edge or Chrome; `F` full screen, `V` presenter view with the **speaker coach** (narrate to the room, or rehearse with the coach), `L` audience cut, `A` or **Voice** plays or pauses the voice-over, `Shift+A` switches narrator, `K` or **Learn** for the curated Microsoft Learn links on the current act, with Copy for Outlook, Markdown and Email).
- **Room cut**: `Executive` ~11 min, `Business` ~12 min, `Technical` ~23 min, `Full story` ~37 min, or Follow `Data` / `Security`.
- **Seller edition only**: `<slug>-trusted-agents-3d-prep-guide.html` (**Microsoft Confidential, do not share**).
- **Transparency**: name sample figures (hero metric with its qualifier, FinOps numbers), where the logo and colors came from, the Learn focus sections, the story's domain and action boundary (read only or not), the voice coverage (`voice.summary`), and anything to confirm before presenting.

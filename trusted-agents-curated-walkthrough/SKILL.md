---
name: trusted-agents-curated-walkthrough
description: "Builds a curated Trusted Agents pitch: asks the focus areas, then makes a presenter guide with a speaker coach, a customer edition and PowerPoint from Master slides and product UIs. Use for a presentation, deck or rehearsal."
---

# Trusted Agents curated walkthrough

## First step: full set or a selection (ask before anything else)

When the user asks for this skill (or any skill of the Trusted Agents Experience Builder plugin), before doing anything else ask them with the `AskUserQuestion` tool (question prompt) whether they want:

- **The full curated set**: all five Trusted Agents skills run as one flow, in plugin order: `trusted-agents-discovery-prep`, `trusted-agents-coach`, `trusted-agents-3d-experience`, `trusted-agents-curated-walkthrough`, `trusted-agents-workshop-builder`.
- **Only a selection**: let them pick which of those five skills (multi-select; pre-select `trusted-agents-curated-walkthrough`, the one they asked for).

Then carry on with only the skills they chose, in that order, each following its own instructions unchanged. Ask once per conversation: if the user already answered this in this conversation (for example when one Trusted Agents skill hands off to another), do not ask again; follow their earlier answer. This step only adds the question; it changes nothing else in this skill's workflow.

Build one curated, visually rich walkthrough for a named customer: the Master deck slides carry the positioning and framing, and authentic product UIs carry the proof (Microsoft 365 Copilot, Microsoft Foundry, Microsoft Fabric and Power BI, the Business Plugin, the Foundry Toolbox, GitHub, Teams, Intune, Agent 365). The story follows one person and one daily decision through the seven Ignite vNext acts, weighted by what this customer said matters most.

## When to use this skill

Use it for a customer presentation. Typical asks: "build a curated pitch for Contoso Health", "turn yesterday's meeting into a Trusted Agents presentation", "make a demo deck with presenter notes for an exec briefing", "a PowerPoint focused on governance", "rehearse my pitch with a narrator".

Hand off when the ask is the immersive 3D story (`trusted-agents-3d-experience`), seller prep from account context (`trusted-agents-discovery-prep`), what to say or how to handle a competitor (`trusted-agents-coach`), or the two-day workshop (`trusted-agents-workshop-builder`).

## What you deliver (only these four)

1. `<slug>-curated-walkthrough.html`: the presenter guide. Talk tracks, Business and Technical lens, Presenter View (`V`), Organize Run (`O`), Microsoft Learn (`M`), the Ava and Andrew voice-over (`A`, `Shift+A`) with the speaker coach in Presenter View, and Export for customer.
2. `<slug>-curated-walkthrough-customer.html`: the customer edition. Captions only, no internal content, the Microsoft Learn drawer built in and opened to the current act, and the same voice-over and narrator switch (no coach), so it can play as a narrated leave-behind.
3. `<slug>-curated-walkthrough.pptx`: storyboard order. Master slides as native editable shapes with their click builds; every UI scene as a full-bleed 2x screenshot at its final build; speaker notes on every slide.
4. `storyboard.md` and `storyboard.json`: the run of show the user approved.

Never write a standalone Learn guide. Learn lives inside the customer edition.

## Files in this skill

- `scripts/tacw_curate.py`: Phases 1 to 4. `--questions` (intent interview), `--storyboard`, `--spec-from-brief`.
- `scripts/tacw_render.py`: renders both HTML editions from `spec.json` and runs the safety checks.
- `scripts/tacw_check.py`: headless Chromium smoke test at 1600x900 and 1280x720 plus the customer safety scan.
- `scripts/tacw_voice.py`: records the narration with Ava, Andrew or both, Microsoft's natural neural voices, and embeds one block per narrator (the renderer calls it for `--voice`; run it alone to record later).
- `scripts/tacw_pptx.py`: the PowerPoint, in storyboard order.
- `assets/`: the walkthrough engine (`walkthrough-template.html`, `ta3d.min.js`), `kit.json` (acts, trust profile, curation catalog, Learn catalog), and the Master deck packs (`slides-pack.json`, `media-pack.json`, `meta-pack.json`, `slide-index.json`, `master-styles-and-pptx.json`).
- `references/curation-and-intent.md`: the interview, weights, scene catalog and narration rules. Read it before Phase 2.
- `references/spec-schema.md`: every spec field you may edit in Phase 4.
- `references/example-spec-contoso-health.json`: a complete spec to copy patterns from.
- `references/voice-and-speaker-coach.md`: the voice-over and speaker coach experience, shared with the 3D experience.

All scripts are pure Python plus the preinstalled python-pptx, pillow and Playwright. Nothing uses the network except recording the voice-over. Run them with `python -B`.

## Workflow

Work in a folder for the engagement, for example `<workspace>/<slug>/`. Use `SK` for this skill folder.

### Phase 1: gather prior context (never re-ask what is known)

Collect, in this order:
- `engagement-brief.json` from `trusted-agents-discovery-prep`, if it exists for this customer.
- Anything the user pasted or attached: meeting recap, Teams chat, email, RFP, notes. Save each as a text file and pass it with `--context` (repeatable).
- The conversation so far: the customer, who is in the room, the outcome, the person and the decision, their systems and data platforms, Power BI models, the platforms and competitors in play, what to avoid.

### Phase 2: the intent interview

```
python -B SK/scripts/tacw_curate.py --brief engagement-brief.json --context recap.md --questions --out-dir .
```

This writes `intent.json` and `intent-questions.md`. Show the user the **What we already know** list first, then ask the question groups in order. Pre-filled defaults come from the prior context; ask only what is open, and let the user confirm the rest in one line.

1. **Sections and focus areas (always first, before anything is drafted).** For each section (Opening; Act 1 Build your way; Act 2 Data where it lives, including Microsoft IQ, the Business Plugin and Fabric; Act 3 Proven quality; Act 4 Enforced controls; Act 5 Trust profile; Act 6 Optimize loop; Act 7 Run-time governance, including Agent 365 and FinOps; Close and next steps) the user picks **Focus, Include, Brief or Skip**. Then up to four focus areas: Fabric and Power BI semantic models, Microsoft IQ and Business Plugins, Foundry Toolbox and tools, identity and permissions, quality and evaluations, guardrails and agent controls, Microsoft 365 Copilot experience, GitHub release gate, Agent 365 and FinOps, Databricks or Snowflake coexistence. Confirm the time budget here too.
2. Audience and time budget (exec, business or technical; minutes).
3. The outcome and the hero metric (today and the goal).
4. The person and their daily decision.
5. Which proof moments matter most.
6. Positioning stance (Databricks lead, Fabric lead or dual) and competitors in play.
7. Anything to avoid (systems, words, slides, topics).
8. **Voice-over.** "Narration: Ava, Andrew or both (switchable in presenter view)? Embed the recording for a leave-behind?" Each recorded narrator adds about 0.46 MB per narrated minute to each file (12 to 14 MB for a 45-minute run). Default `both`; one narrator where size matters; `none` for a live session. See `references/curation-and-intent.md` section 8.

Record the answers in `answers.json`:

```json
{"audience": "business", "minutes": 45, "focusAreas": ["fabric", "iq", "toolbox"],
 "sections": {"act6": "brief", "act4": "include"}, "proofMoments": ["Microsoft 365 Copilot", "Fabric and Power BI"],
 "stance": "dbx", "avoid": ["Snowflake"], "person": {"name": "Maya Patel", "role": "VP of Clinical Operations"}, "voice": "both"}
```

Focus area keys: `fabric, iq, toolbox, identity, quality, guardrails, m365, github, agent365, coexist`. A focus area lifts its section to Focus unless the user set that section explicitly. Quick overrides also work on the command line: `--audience`, `--minutes`, `--focus fabric,iq`, `--sections act4=focus,act6=skip`.

### Phase 3: the storyboard, for approval

```
python -B SK/scripts/tacw_curate.py --brief engagement-brief.json --answers answers.json --storyboard --out-dir .
```

Show `storyboard.md`: the section table (weight, minutes, scene count), the focus areas, and the run of show, where every item is a Master framing slide or an interactive scene with its act, minutes, why it is there and what the audience sees. Point out how the time is split, for example "22 of 45 minutes on Act 2 because Fabric and Microsoft IQ are focus areas". Wait for approval. Apply edits by changing `answers.json` and rerunning; never hand-edit `storyboard.json`.

How weights shape the run:
- **Focus**: the act's Master positioning slide, the rich UI scene plus extra scenes for each focus area, deeper click builds, a behind-the-scenes or deep-dive scene, longer conversational talk tracks, discovery questions and "if they ask" notes.
- **Include**: the act's Master framing slide and the standard act scene.
- **Brief**: one framing Master slide or the short act scene.
- **Skip**: left out of the run but kept in the Organize Run library.

The budget is a hard cap. To fit it the script trims optional focus scenes, then tightens the pace (scenes up to 15 percent shorter), then demotes Include sections to Brief in the catalog's order (opening and close last), then up to 25 percent shorter, then one scene per focus area. Focus sections keep their depth and no act is dropped. `storyboard.md` says what the fit did; if `fits` is false, ask the user which focus area or section to cut.

The storyboard also states the use case it tells (the decision, the question the agent answers, the agent, the action boundary) and the voice plan. Show both for approval.

### Phase 4: the spec

```
python -B SK/scripts/tacw_curate.py --brief engagement-brief.json --answers answers.json --spec-from-brief --out-dir . [--out spec.json]
```

This writes a complete `spec.json` that always renders. The story comes from the selected use case and its business domain, never the account's industry alone: the decision, question, records, model, policy, actions and metrics use its nouns, numbers are sample data (a Sample data badge unless the brief says the model is certified), and a read-only use case is draft-only. `meta.useCase` records the approved use case; the script exits 2 if the spec drifts from it. It contains the cast with team function tags (Business, Engineering, Data, Security, Quality and Risk, Executive), the seven acts, the Microsoft 365 Copilot runs, the Fabric surfaces (report, semantic model, ontology, OneLake catalog, data agent), the Business Plugin, the Foundry Toolbox, the Before and After rewiring view, the focus narration and the runs (`biz`, `tech`, `exec`, `focus`). Choices are stored in `walkthrough.focus` (sections, weights, focus areas, minutes) so re-renders and the Organize Run presets respect them.

Then make it theirs. Edit `spec.json` with the customer's real names, roles, systems, Power BI model, measures, numbers and wording from the context, following `references/spec-schema.md`. Keep the fields' shapes. Rules for every word on screen and in a talk track:
- Talk tracks are conversational and peer to peer, the way a colleague talks you through a screen. No slogans.
- Act order is Ignite vNext: 1 Build your way, 2 Data where it lives, 3 Proven quality, 4 Enforced controls, 5 Trust profile, 6 Optimize loop, 7 Run-time governance. Phases: Build 1 to 3, Govern 4 and 5, Optimize 6, Operate 7.
- Hosting is local development, self-hosted Container Apps or AKS, or Foundry hosted agents. Reach models through Azure AI Gateway. Never Cloud PC or Windows 365.
- Microsoft IQ has four IQs: Work IQ, Fabric IQ, Foundry IQ and Web IQ. The governed Foundry Toolboxes sit inside the Business Plugin as its tools.
- A mirrored catalog and shortcuts copy nothing; a mirrored operational database is a near real-time replica, so never call it zero copy.
- Status words (GA, Preview, Coming soon) appear only in status pills, never in captions or talk tracks.
- Agent runs take realistic time: `meta.runSeconds` (default 44). A multi-step run under 15 seconds is flagged.
- Name only systems and vendors that are in play for this customer, and never criticize a competitor.
- Keep the decision, the question and the proof on `meta.useCase`; never write "certified" about a sample model.

### Phase 5: render, check, PowerPoint, deliver

```
python -B SK/scripts/tacw_render.py spec.json --out-dir . --voice both
python -B SK/scripts/tacw_pptx.py <slug>-curated-walkthrough.html --storyboard storyboard.json
python -B SK/scripts/tacw_check.py <slug>-curated-walkthrough.html --runs biz,tech --out check.json
```

Expect about 30 seconds per render without recording (recording adds minutes per narrator), 1 to 3 minutes for the PowerPoint and 2 to 4 minutes per check run (`--full` doubles it).

Both editions carry the narration script: each talk track split on its `[Click n]` markers, without coaching. `--voice ava|andrew|both|none` is the answer to question 8: it records with Ava (en-US-AvaNeural), Andrew (en-US-AndrewNeural) or both and embeds one block per narrator in both files. `TA_VOICE_BACKEND` sets the backend: `azure` (Azure AI Speech in your tenant, `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`; use it for real account content), `edge` (the edge-tts package, which uses the public Edge read-aloud service; fine for fictional samples), `cache` (earlier recordings only) or `auto`. Report the render's voice `summary` ("Andrew 36 of 71 parts", complete or not) and the size, never the plan; the render rewrites the storyboard's voice line with it. `--voice-lens biz|tech|all` picks the talk track (default `biz`). If no backend or network is available, the render still succeeds, keeps the script and prints how to record later: `python -B SK/scripts/tacw_voice.py <page.html> --voice both`. The PowerPoint never carries audio.

`tacw_render.py --check` validates the spec without writing files. The render fails on internal or commercial wording in the customer edition, another customer's name, unresolved tokens, a missing Learn drawer, internal Master slides in a run, a story that drifted from `meta.useCase`, "certified" on a sample model, and (with the slide number) anything a run keeps out still showing on a Master slide, a scene or in the narration: internal-only capabilities such as Microsoft Perception, Contoso or "fictional enterprise" on a named account (the deck's Contoso framing becomes the account's name), and vendors excluded or not in play. Customer job titles such as "Complaint Handling Specialist" are fine; Microsoft seller roles are not. Fix the spec or the run and rerun; never edit the HTML by hand.

`tacw_check.py` walks every scene of each run through every click build at 1600x900 (`--full` adds 1280x720) and reports console errors, empty stages, text outside the frame, clipped or overlapping text, short agent runs, the presenter view, Organize Run, the Toolbox autoplay, the customer Learn drawer and the voice-over (muted). With `spec.json` beside the page (or `--spec`) it fails on internal wording and everything the render keeps out wherever it shows: every embedded Master slide (run and library), the screen, the narration and the PowerPoint (`--pptx`, default beside the page: slide text, tables, alt text, notes), each with its slide or scene. Fix every issue before delivering.

`tacw_pptx.py` exports the storyboard order through the Master deck's TAPPTX exporter in headless Chromium, verifies the slide count, the notes and the native shapes, and scans every slide's text and notes with the same rules (exit 1 with the slide numbers). Without Playwright it writes a reduced python-pptx deck and says so.

Deliver the four files with a short note: the focus areas and minutes per section, how to present (below), and anything you assumed.

## Presenting

- `Right` or `Space` advances a click build; scenes with Before and Now advance the timeline on the right.
- `V` opens Presenter View: the current scene, the Up Next thumbnail, the clock and pace against the time budget per section, the talk track with each `[Click n]` highlighted, what to click, key points, a room question and "if they ask". **Open 2nd screen** pops it out. Focus scenes carry a Focus badge.
- `O` opens Organize Run: every curated scene and every customer-safe Master slide, with Peek, filters and presets (Full curated run, Focus areas only, Executive cut, Interactive scenes only, Master slides only). Drag rows or use the arrows, then apply. The order is kept in that browser.
- `S` in Presenter View toggles Stage focus: a narrower cockpit (talk track, next click, up next) and a bigger stage.
- `R` switches Business and Technical. `M` opens Microsoft Learn.
- `A` plays or pauses the voice-over and `Shift+A` switches narrator; the **Voice** button opens its bar (play, narrator, Auto-advance, speed, captions). One narrator at a time: with Auto-advance on it moves on exactly like Next in the run order and waits for agent runs. A recording plays first; without one the same narrator plays live in Edge, else captions. The bar sits under the stage. The customer edition has the same bar.
- The **speaker coach** sits under the scene title in Presenter View (**Coach** hides it). **Narrate to the room**: the narrator presents while you manage it. **Rehearse with the coach**: the narrator models a part, then it's your turn against its time; **Next part** logs it. The teleprompter follows the sentences and "Then click" shows the next build.
- **Export for customer** saves the customer edition of the run as organized on screen.

## When something goes wrong

- A scene shows an empty or odd surface: the spec section it reads from is missing or misshaped. Compare with `references/example-spec-contoso-health.json`.
- A Master slide leak or a drifted use case fails the render: remove that slide's scene id from `walkthrough.runs` in the spec, or bring the question and proof back to `meta.useCase` (or rerun `--spec-from-brief`).
- A Master slide says it is opening: it is in the compressed library and loads in a moment; it is always embedded once it is in a run.
- The check reports overflow: shorten the on-screen text in the spec (titles, captions, step labels), not the CSS.
- The voice bar says "Captions only": the file has no recording of that narrator and the browser has no natural voice. Record with `tacw_voice.py <page.html> --voice both` (or the missing narrator) or open the file in Edge.
- Playwright is missing: render and deliver the HTML, write the reduced PowerPoint with `--no-headless`, and tell the user the deck is reduced.

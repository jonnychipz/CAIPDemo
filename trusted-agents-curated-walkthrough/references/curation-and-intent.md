# Curation and intent

How the curated walkthrough turns prior context and a short intent interview into a weighted run of show. `tacw_curate.py` implements everything here; the catalog lives in `assets/kit.json` under `curation`.

## 1. Prior context first

Read, in order: the `engagement-brief.json` from `trusted-agents-discovery-prep`; anything the user pasted (`--context`, repeatable: recap, chat, email, RFP); the conversation. From these the script fills: customer and industry, use case, outcome and hero metric, the person and the daily decision, who is in the room, data platforms and Power BI models, platforms in play, the narrative lead (Databricks, Fabric or dual), the agent, the Business Plugin and the Toolbox names, and what to avoid.

**The selected use case drives the story.** Every decision, label, record, Power BI model, policy, action and metric comes from the brief's `selectedUseCase` (and the decision, question, outcome and hero metric in `answers.json`, which win). Its business domain (HR, procurement, clinical, finance, field operations, quality, service) is scored on the use case's own words, never on the account's industry alone: an HR use case at a health system is an HR story with employee data, not a discharge story. An industry pack (healthcare discharge, energy storm dispatch, financial credit decisions) is used as written only when the approved use case is that decision; otherwise the story is written on the neutral template with the use case's nouns ("as-built evidence packet", "device complaint", "supplier contract amendment"), the regulated data of its domain, and sample numbers marked as such. The agent's short name is what it does ("Quality Review Agent"), the Power BI model shows a **Sample data** badge unless the brief says the customer's model is certified, and a use case whose words say read-only ("read only", "without letting the agent approve ...", "leaves decisions to a reviewer", or `actions.mode: "draft"` in the brief) becomes a draft-only story: the agent drafts and cites, the person signs off, nothing is written. `tacw_curate.py` stores the approved use case in `meta.useCase` and stops with an error, as `tacw_render.py` and `tacw_check.py` do later, when the question or the proof drift from it or a word of the replaced story (for example discharge, inpatient, feeder, storm) appears.

Never ask for something already known. Present it as "What we already know" and let the user correct it in one line.

## 2. The interview: sections and focus areas come first

`--questions` writes `intent.json` (machine readable) and `intent-questions.md` (to show the user). Group 1 is always **Sections and focus areas**, before anything is drafted:

| Section | Covers |
|---|---|
| Opening | The agent landscape, the trust gap, the five questions, meet the customer, the six teams, the one decision |
| Act 1 · Build your way | Any framework and model; local development, self-hosted Container Apps or AKS, Foundry hosted agents; Azure AI Gateway; an Entra Agent ID from day one |
| Act 2 · Data where it lives | OneLake and the data where it lives, Microsoft IQ and the Business Plugin, Fabric and Power BI semantic models, the Foundry Toolbox, permission-trimmed answers |
| Act 3 · Proven quality | The team's rubric, evaluations on real cases, the GitHub release gate, continuous evaluation |
| Act 4 · Enforced controls | Guardrails at four intervention points, agent controls, egress rules, a person approves every write |
| Act 5 · Trust profile | Plug-in or trusted agent, the eight trust answers, publishing to Microsoft 365 Copilot and Teams |
| Act 6 · Optimize loop | Insights from real traffic, the optimizer, ship the winner and keep the way back, cost per outcome |
| Act 7 · Run-time governance | Agent 365, Conditional Access for agents, Defender and Purview, one switch to stop an agent, Agent FinOps |
| Close and next steps | Friday's outcome, the five questions answered, how we start |

Weights: **Focus, Include, Brief, Skip**. Up to four focus areas:

| Key | Focus area | Section | Adds |
|---|---|---|---|
| `fabric` | Fabric and Power BI semantic models | Act 2 | Master slide 29; Power BI report, semantic model, Fabric IQ ontology, OneLake catalog, Fabric data agent |
| `iq` | Microsoft IQ and Business Plugins | Act 2 | Master slide 220; Business Plugin window, Microsoft IQ |
| `toolbox` | Foundry Toolbox and tools | Act 2 | Master slide 40; Before and After rewiring, Foundry Toolbox page |
| `identity` | Identity and permissions | Act 2 | Master slide 37; retrieval, two identities on every call |
| `quality` | Quality and evaluations | Act 3 | Master slide 63; evaluations, the release gate deep dive |
| `guardrails` | Guardrails and agent controls | Act 4 | Master slide 70; four intervention points, the five gates |
| `m365` | Microsoft 365 Copilot experience | Act 5 | Master slide 82; the governed number in Copilot, the trust profile |
| `github` | GitHub release gate | Act 3 | Master slide 67; the release gate deep dive |
| `agent365` | Agent 365 and FinOps | Act 7 | Master slides 103 and 112; run-time governance, Agent FinOps, governed like an employee |
| `coexist` | Databricks or Snowflake coexistence | Act 2 | Master slide 38; OneLake catalog, the data path |

Defaults come from the context: a focus area is pre-selected when the brief or notes point at it (platforms, roles in the room, stated worries). The time budget defaults by audience: executive 30, business 45, technical 60 minutes.

Then ask only the open questions: audience and time, outcome and hero metric, the person and the decision, proof moments, positioning stance and competitors, anything to avoid, and the voice-over (section 8).

## 3. Weighting and timing

- **Focus**: the act's Master positioning slide plus the extra framing slide for each focus area, the act scene plus the focus-area scenes, the Technical deep dive for a technical audience, and timings multiplied by 1.3. Talk tracks run longer, with discovery questions and "if they ask" notes.
- **Include**: the act's Master framing slide and the standard act scene.
- **Brief**: the short act scene (or one framing slide).
- **Skip**: not in the run; every scene stays in the Organize Run library.

Fitting the budget: the minutes are a hard cap (no tolerance; `fits` means planned minutes are at or under the budget). In order, until it fits: optional focus scenes are trimmed from the end; every scene runs at a tighter pace, up to 15 percent shorter; Include sections become Brief in this order: Act 6, Act 1, Act 5, Act 7, Act 4, Act 3, Act 2, then the opening and the close (each time trying the pace again); scenes run up to 25 percent shorter; each focus area keeps only its first scene. Focus sections are never demoted and no act is dropped automatically. If it still does not fit, `fits` is false and the storyboard says to drop a focus area or set a section to Brief or Skip. The storyboard shows what the fit did, the minutes per section and the pace.

## 4. The storyboard

`--storyboard` writes `storyboard.json` and `storyboard.md`: audience, budget and planned minutes; focus areas; a table of sections with weight, minutes and scene count; and the run of show. Each item says whether it is a Master slide or an interactive scene, its act, its minutes, why it is there and what the audience sees, with focus items marked. The user approves or adjusts (change `answers.json`, rerun). Opening framing comes first, then the meet and decision scenes; the close recaps.

## 5. Narration follows the emphasis

- The opening talk track previews the focus areas: "From what you told us, we'll spend most of our time on Fabric and the Power BI semantic models and the Foundry Toolbox, and keep the rest short."
- The first scene of a focus section says so: "This is one of the areas you asked us to go deep on."
- The last scene of every section carries a transition that points forward, and names the focus area when the next section is one.
- The close recaps the focus areas against their own data and decision.
- Presenter View shows a Focus badge, the section's weight and its minute budget against the clock. Organize Run offers **Full curated run** and **Focus areas only** presets built from `walkthrough.focus`.

## 6. Master slides: framing, never proof

Master slides carry the positioning: the opening landscape and the trust gap, the five questions, each act's positioning slide, the close and next steps. Interactive scenes carry the proof. Internal, backup, competitive, seller-only or commercial slides never enter a run or the library; the renderer refuses them. Internal-only capabilities (Microsoft Perception) never reach a walkthrough: their layers, labels and notes are removed from the Master packs, and a slide about one is internal. On a named account the deck's Contoso framing becomes the account ("Prepared for Woodgrove"; the "Contoso is fictional" footers go), and a slide that still names Contoso or calls the company fictional stays out. Vendors not in play are removed from Master slides (logos, pills and labels; the row closes up) and from the talk track. The render fails, with the slide number, if a slide in the run still shows any of these, and `tacw_check.py` scans every embedded slide (run and library), the screen, the narration and the PowerPoint for them again.

## 7. Talk tracks

Write the way a peer talks someone through a screen: short sentences, plain words, the customer's names and numbers, "[Click n]" where a build lands. No slogans, no status words outside status pills, no criticism of anyone's platform. Business lens: what changes for the person. Technical lens: how it works, which service enforces it.

## 8. The voice-over and the speaker coach

Ask it up front with the other open questions: **"Narration: Ava, Andrew or both (switchable in presenter view)? Embed the recording for a leave-behind?"** Ava (en-US-AvaNeural, expressive and caring) and Andrew (en-US-AndrewNeural, warm and confident) are Microsoft's natural neural voices. Each recorded narrator adds about 0.46 MB per narrated minute to each file; a 45-minute run narrates about 25 to 30 minutes, so 12 to 14 MB per narrator, and both narrators double it. Default `both` for a leave-behind or a presenter who wants the choice; one narrator, or a shorter cut, where size matters; `none` for a live session (both files still carry the narration text). Record the answer as `"voice": "both"`, `"ava"`, `"andrew"` or `"none"` in `answers.json`; the storyboard repeats it, and the answer is the renderer's `--voice`. Report the added size with the files.

- **One narrator at a time, never mixed.** The presenter picks Ava or Andrew and every part plays in that voice; switching restarts the current part in the new voice. A recording plays first and sounds the same in Edge, Chrome, Safari and Teams. A part without a recording plays the same narrator live only where the browser has that natural voice (Edge); otherwise it shows silent captions, sentence by sentence, for the reading time and still moves on. It never falls back to the other narrator or to a robotic desktop voice.
- **What the narrator says.** The talk track the presenter sees, split on its `[Click n]` markers: segment keys are `<scene id>|<lens>|<build position>`, where position 0 is the scene as it opens and k the scene after click k; clicks past the last build fold into the last build. Each part carries its cue, the label of the build that follows it. Business (`biz`) is the default lens; Technical (`tech`) segments exist only where the technical talk track differs. Coaching ("if they ask", "pause", "click the...") and anything a customer may not hear are left out, and the narration and cues pass the same wording checks as the screen. So write talk tracks that read well aloud: full sentences, one idea per click.
- **Recording.** `tacw_render.py --voice ava|andrew|both [--voice-lens biz|tech|all]` records and embeds one block per narrator in both editions. The backend policy is `TA_VOICE_BACKEND=auto|azure|edge|cache`: `azure` is Azure AI Speech in your tenant (`AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`), the choice for real account content because the narration stays in your subscription; `edge` is the edge-tts package, which sends the text to the public Microsoft Edge read-aloud service (fine for fictional samples); `cache` reuses recordings made earlier on this machine and records nothing new; `auto` tries Azure, then edge. The storyboard states the policy and what it allows before anything is promised; the render reports what was actually recorded per narrator ("36 of 71 parts", complete or not), rewrites the storyboard's voice line with it, and prints the command to finish later (`tacw_voice.py <page.html> --voice both`). Parts without a recording play live in Edge or as captions. The PowerPoint never carries audio.
- **Playing.** `A` plays or pauses, `Shift+A` switches narrator, and the **Voice** button opens the bar: play, the narrator (click to switch), recorded, live or captions only, progress, Auto-advance, speed and captions. Captions show the sentence being spoken. With Auto-advance on, the narrator moves on exactly like Next in the run order (an Organize Run order included): builds first, then the next scene, after an agent run finishes, and stops at the end. The bar and its captions sit under the stage and never cover the scene, the scene pill or the act stepper. The customer edition has the same bar and narrator switch, without the coach.
- **The speaker coach (presenter view).** Under the scene title in the presenter view, and under "Now on screen" on the second screen (which never plays sound). **Narrate to the room**: the narrator presents and moves the run on; play, pause for questions, replay, stop, next part, speed and narrator are all there. **Rehearse with the coach**: the narrator models the part (**Hear it first**), then it's your turn against the narrator's time, and **Next part** logs it; the summary (parts, your total against the narrator's, the parts you ran longest on) stays in that browser for the file. The teleprompter follows the sentences, "Then click" shows the next build and turns amber as the part ends, and the **Coach** button in the cockpit hides or shows it.

The full experience contract, shared with the 3D experience, is `references/voice-and-speaker-coach.md`.
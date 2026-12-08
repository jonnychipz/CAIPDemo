# The Discovery Brief

Reference file of the **iq-use-case-discovery** skill. Read it before Step 5, and again before Step 7. `assets/brief.schema.json` is the machine-readable contract; `python3 assets/discovery.py check` validates a brief against it and adds the checks below. `assets/example-brief.json` is a complete fictional instance.

## Top level

| Field | Required | What it holds |
|---|---|---|
| `kind` | yes | Always `"microsoft-iq-discovery-brief"` |
| `schemaVersion` | yes | Always `1` |
| `label` | yes | Always `"Suggestions drawn from patterns, not measurements"` |
| `run` | yes | How the discovery ran |
| `organization`, `persona` | yes | Who it is about, as roles |
| `signals` | yes | What was counted |
| `patterns` | yes | 1 to 20 patterns |
| `useCases` | yes | 3 to 7 use cases, scored |
| `skills` | no | Up to 16 starter skills, one to three per use case |
| `chosen` | for the hand-off | The brief for the use case the person chose. `check --partial` allows it to be missing until they choose |

Ids: mail clusters `m1…`, chat clusters `c1…`, recurring meetings `e1…`, task clusters `t1…`, documents `d1…`, systems `s1…`, workbooks `w1…`, lookups `q1…`, semantic models `b1…`, content `r1…`, team themes `g1…`, patterns `p1…`, use cases `u1…`, starter skills `k1…`. Every id a field points to must exist.

## `run`

`date` and `window` (`days`, `from`, `to`, as `YYYY-MM-DD`); `mode` (`work-iq`, `interview` or `fixture`); `host`; `consent` (`scopeShown: true`, `confirmed`, `by`, `readOnly: true`, the `sources` read, what was `excluded`, the `files` written); `calls` (`ask`, `retrieve`, `fetch`, `search`, `callFunction`, `fabricIQ`); `skipped` (`sensitive`: a count, `unavailable`: sources that failed or were denied); `notes`. `confirmed` must be `true` for `work-iq` and `interview` runs.

## `organization` and `persona`

`organization`: `name`, `short`, `industry`, `department`, `fictional`. `persona`: `role`, `team`, `reportsTo` (a role), `focus` (up to 6 areas). Never a person's name.

## `signals`

| Part | Fields |
|---|---|
| `mail` | `sent` (total or `null`), `basis`, `clusters[]`: `id`, `theme` (paraphrased), `count`, `basis`, `cadence`, `cue` (six words at most), `audience` (`internal`, `external`, `both`), `attachments` |
| `chat` | `sent`, `basis`, `clusters[]` as for mail, without attachments |
| `meetings` | `total`, `basis`, `recurring[]`: `id`, `purpose`, `cadence`, `occurrences`, `minutes`, `organizer`, `roles` |
| `tasks` | `open`, `done`, `basis`, `clusters[]`: `id`, `theme`, `count`, `basis`, `source` (`planner`, `todo`, `other`) |
| `documents` | `basis`, `items[]`: `id`, `kind` (`sop`, `playbook`, `process`, `policy`, `raci`, `template`, `tracker`, `dashboard`, `report`, `checklist`, `runbook`, `other`), `title` (paraphrased), `level` (`organization`, `department`, `team`, `personal`), `location` (a site or library name), `updated` (`YYYY-MM`), `label` |
| `systems[]` | `id`, `name`, `category`, `status` (`in-use`, `piloting`, `considered`, `retiring`), `evidence` (per channel), `basis`, `iqPath`, `note` |
| `semanticModels` (optional) | `basis`, `source` (`fabric-iq`, `copilot`, `interview`, `fixture`), `items[]` (up to 12): `id`, `name` (as in Power BI: private), `generic` (plain words: "a supplier quality semantic model"), `workspace` (private), `reports` (how many the person uses), `use` (`count`, `basis`, `what`), `access` (`view`, `build`, `write`, `unknown`), `endorsement` (`certified`, `promoted`, `none`, `unknown`), `label`, `copilot` (`chat`, `powerBI`, `approved`, `prepared`: each `yes`, `no` or `to-check`; `note`; `status`, computed), `roleUse` (how Copilot over it could help in this role), `systems` |
| `content` (optional) | `basis`, `source` (`item-insights`, `copilot`, `interview`, `fixture`), `items[]` (up to 16): `id`, `kind` (`site`, `library`, `page`, `news`, `list`, `folder`, `document`), `title` (private), `generic` (plain words), `location` (a site or library name), `level`, `opened` (`count`, `basis`, `unit`: `documents` or `visits`), `cadence`, `lastUsed` (`YYYY-MM`), `what`, `iqPath` (`foundry` or `work`), `documents` (`d` ids), `label` |
| `workbooks` (optional) | `basis`, `source` (`copilot`, `item-insights`, `interview`, `fixture`), `items[]` (up to 12): `id`, `title` (paraphrased), `count` (edits or rebuilds in the window), `basis`, `cadence`, `from` (what it starts from), `iqPath` (`fabric` or `work`), `patterns` (the `p` ids it feeds, when the person said so) |
| `lookups` (optional) | `basis` (always `told`), `items[]` (up to 8): `id`, `question` (in the person's own nouns), `cadence`, `iq` (`work`, `fabric`, `foundry`, `web`: the IQ that would answer it), `patterns` |
| `team` (optional: the team lens) | Only when a manager turned it on for the run. `optIn` (always `true`), `size` (the people the manager leads, 3 or more), `basis`, `heldBack` (themes fewer than 3 people raised: counted, never written), `themes[]` (up to 8): `id`, `kind` (`request`, `process`, `tool`), `title`, `people` (3 or more different people), `where` (`team-channel`, `shared-plan`, `shared-tracker`, `requests-to-you`; never 1:1s), `cue` (six words at most), `detail`, `ask` (a question for the team), `patterns` |

`basis` is `exact`, `about`, `told` or `estimate`. `cadence` is `daily`, `weekly`, `biweekly`, `monthly`, `quarterly` or `ad-hoc`. A theme Copilot names without any count goes into the matching pattern's `note`, not into a cluster; a range is recorded at its low end, with the range in the note.

**Private names and generic labels.** Semantic model, workspace, site, library and file names are the organization's own. They stay in the brief and the report, which the person keeps. Every model and content item also has a `generic` label in plain words; the prompt, the demo, the guide and the starter skills use only that.

**Copilot readiness** (`copilot.status`, computed by `discovery.py score` from the four checks): `ready` (Copilot Chat or Copilot in Power BI can answer from it, and its owner approved it or prepared it for AI), `needs-prep` (Copilot can answer; neither approved nor prepared), `not-available` (neither can use it) and `to-check` (anything not yet confirmed). A check a read-only run cannot see is `to-check`, never a guess.

## `patterns[]`

`id`, `kind` (see `references/patterns-and-iq.md`), `title`, `evidence` (`mail`, `chat`, `meetings`, `tasks`, `documents`: counts, at least one above 0), `signals` (the ids it rests on), `basis`, `perMonth`, `minutesEach` (an estimate), `roles` (1 to 8), `systems`, `painWords` (up to 6), `iq` (1 to 6 of `work`, `fabric`, `foundry`, `web`, `connector`, `plugin`), `note`. `strength` (1 to 5) is computed.

## `useCases[]`

`id`, `name` (70 characters at most), `oneLine` (what changes, in one line and with no counts: the Demo Guide shows it), `patterns`, `systems`, `iq` (`work`, `fabric`, `foundry`, `web`, `connectors`, `plugin`: one line each, or `null`), `shape` (`assist`, `agent`, `team`, `improve`), `why` (with the evidence counts), `whatChanges`, `firstStep`, `evolution` (exactly five: `today`, `copilot`, `agent`, `team`, `plugin`, each with `text`), `ratings` (`data`, `approval`, `value`: each `{value: 1-5, why}`), `grounding` (optional: `models`, the `b` ids it asks; `content`, the `r` ids it rests on; `note`), `orchestration` (optional: `sequential`, `concurrent`, `handoff`, `group-chat` or `magentic`, how its agents would work together when it scales; see §6b of `references/patterns-and-iq.md`).

Computed by `discovery.py score`, never by hand: `factors`, `evidenceTotal`, `perMonth`, `hoursPerMonth`, `score`, `rank`. `check` warns when they are missing or out of date.

## `skills[]` (starter skills)

| Field | Limits | Notes |
|---|---|---|
| `id`, `useCase` | a `k` id; an existing `u` id | One to three per use case |
| `name` | kebab-case, 64 characters, unique | The skill's folder name |
| `title` | 60 characters | A verb and an object |
| `description` | 1 to 1,000 characters | What it does and when to use it, with trigger phrases. Publishing a plugin rejects longer descriptions (`TooLongDescription`) |
| `when` | 1 to 6, 80 characters each | Trigger phrases |
| `steps` | 2 to 8, 200 characters each | |
| `uses` | `iq`, `models` (`b` ids), `content` (`r` ids), `systems` (`s` ids) | The report and the guide turn the ids into words |
| `output` | 200 characters | What the person gets |
| `guardrails` | up to 4, 120 characters each | The default is "You review every draft before anything is sent or changed." |
| `where`, `stage` | `copilot-chat`, `cowork` or `plugin`; `copilot`, `agent`, `team` or `plugin` | Where to start it; the evolution stage it serves |
| `outcomes` | optional, up to 6: `label` (40), `why` (80), `goal` (160), `change` (300), `icon` | Ways to improve the skill with Copilot; the report's **Enhance with Copilot** turns each into a prompt that carries the current SKILL.md |

Write the text in plain words: it names the kind of model, library or system, never the tenant's own names. `python3 assets/discovery.py skills <brief> <folder>` writes each one as `<folder>/<name>/SKILL.md`, ready to upload; `--generic` uses the generic labels in *What it uses* (for anything shared), and the command also reads the starter-skills JSON the report's **Copy all** button copies after edits.

## `chosen`

| Field | Limits | Notes |
|---|---|---|
| `useCase`, `name` | an existing `u` id; 70 characters | `name` matches the use case |
| `appName` | 40 characters | The name of the working app in the demo ("Supplier Quality Desk") |
| `recordNoun`, `recordNounPlural` | 30 characters | The word for one item of work ("corrective action") |
| `why`, `alternatives` | | Why this one; the other use cases in rank order |
| `audience` | optional | `primary`, `secondary`, `goal`: a suggestion the builder still confirms |
| `process` | `span`; `basis: "estimate"`; `today`: 5 to 9 steps, up to 6 people | Each step: `step` (63 characters at most), `who` (a role), `systems` (1 to 5), `minutes` (hands-on), `elapsed` (clock time, at least the minutes), `handoff` (true when work passes to another person), `pain` |
| `volume` | `perMonth` above 0; `basis`; `note` | How many items a month |
| `pains` | 1 to 6 | `text`, `evidence` (counts), `patterns` |
| `kpis` | 3 to 5 | `name`, `baseline`, `target`, `owner` (a role), `cadence` |
| `data` | up to 6 lines per IQ | `work`, `fabric`, `foundry`, `web`, `connectors`: names and kinds, never content |
| `approvals`, `humanDecision` | 1 to 5 approvals | `decision`, `who`, `when`; the one decision the demo pauses on |
| `experiences`, `lead` | each of `console`, `copilot`, `teams`, `website`, `voice` once | `fit` (`featured` or `optional`) and `why`; `lead` opens first |
| `openQuestions` | up to 8 | What the builder should still ask |
| `plugin` | | `name`, `owner`, `process`, `guidance` (`Process`, `Scenario`, `Case type`), `skills`, `tools` (with `iq` and `access`), `sources`, `approvals` |

Elapsed times read best as minutes below 90, hours from 90 minutes and days from two days (2880 minutes). Work IQ belongs to employees: a website or a voice line for customers can be featured, but never with Work IQ.

## Checks beyond the schema

- Every referenced id exists; ids are unique; the chosen use case is not among its alternatives.
- The five evolution stages are in order; `elapsed` is never shorter than `minutes`; up to 6 people in today's steps.
- Consent was confirmed for `work-iq` and `interview` runs.
- Starter skills: names unique; one to three per use case (a warning above three, an error above eight, the most the Demo Guide takes); two or three for the chosen use case; no model, workspace, site or library name written the way the tenant writes it (use the generic label).
- Semantic models and content: a `generic` label that is more than the name; `copilot.status` present and up to date; the chosen use case grounded when the brief has models or content.
- Workbooks, lookups and team themes: their `patterns` exist. The team lens: listed among the consented sources, each theme from 3 or more different people and no more than the team's `size`, and `where` never outside the team channel, shared plans and trackers, and requests sent to the manager.
- **Privacy:** no email addresses, phone numbers, links into the tenant (SharePoint, OneDrive, Teams, Outlook, Power BI workspaces), message or item ids, quotes over six words, or HR, medical, legal-privileged and personal topics. Names in role fields are flagged.

## How the iq-experience-builder skill uses the brief

`python3 assets/scaffold.py --brief discovery-brief.json --out <work>` (in that skill) refuses a brief without `chosen` or outside the builders' limits, then fills:

| Brief | Demo (`demo.json`) or guide (`guide.json`) |
|---|---|
| `organization.name`, `short`, `fictional` | `meta.customer`, `meta.customerShort`; a fictional organization is built as fictional, with `example.com` addresses |
| `chosen.name`, `appName`, `recordNoun(s)` | `meta.useCase`, `meta.appName`, `meta.recordNoun`, `meta.recordNounPlural` |
| `persona.role` | `meta.persona.role` (the name stays fictional; the builder asks for one) |
| `chosen.process` | `impact.beforeAfter.today` and `span` |
| the sum of today's minutes; `chosen.volume` | `impact.value.inputs.minutesPerItem` and `volumePerMonth`, labeled assumptions |
| `chosen.kpis` | `impact.value.kpis` |
| `chosen.experiences`, `lead` | `experiences.include` (featured first, the lead first), `lead` and `why` |
| `chosen.audience`; the chosen use case and its alternatives | the Demo Guide's audience and its use cases considered (each by its `oneLine`, never its counts) |
| `humanDecision`, `approvals`, `pains`, systems, `data`, `plugin`, `openQuestions` | listed in `REWRITE.md` with where each belongs: the human decision, the records and alerts, the data estate and toolboxes, the business plugin, the clarifying round |
| the chosen use case's `grounding` | listed in `REWRITE.md` by generic label only, with each model's Copilot readiness: the semantic models for `fabricIQ`, `iqx.estate` and the Microsoft Copilot data question; the content for the Foundry IQ knowledge sources and the Work IQ context |
| the chosen use case's starter skills | `guide.json`'s `starterSkills` (the Demo Guide shows them as editable starter skills, with *Copy SKILL.md* and *Download SKILL.md*), in plain words with generic labels; `REWRITE.md` asks for them as the business plugin's skills (`iqx.plugin.skills`) |

Neither the demo nor the guide carries names, message text, the person's own counts, or the tenant's model, workspace, site and file names from the brief: their people are fictional, their numbers are labeled assumptions and their data sources are named in plain words. The workbooks, lookups, team lens, orchestration and skill outcomes stay in the brief and the report: `scaffold.py --brief` reads the brief as before and leaves them out.

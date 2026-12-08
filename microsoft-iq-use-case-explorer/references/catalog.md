# The use case catalog: fields, framing and content rules

Microsoft internal (field-facing). Read this in full before you write the first room, and again before you run
`explorer.py check`. The catalog is one JSON file, `use-case-catalog.json`, validated by `assets/catalog.schema.json`
(every field there carries a description). The model only ever writes this JSON; `explorer.py build` turns it into the
same explorer page every time, recolored with the company's brand.

## 1. The positioning spine (use it everywhere)

| Element | What to say |
|---|---|
| Thesis | Every company has the same models. No one else has your intelligence ("your context is your edge"). |
| What Microsoft IQ is | The enterprise context management platform: it curates and activates an organization's know-how, data, skills and tools so its AI advantage compounds. |
| Why it compounds | Without it, every new agent rebuilds context, governance, knowledge and understanding. With it, every new agent inherits them. |
| Start with what you have | Every layer the company adds increases its ability to understand, decide and act. Let its estate pick the entry IQ. |
| Value levers | **Faster** (revenue), **Smarter** (margin), **Leaner** (cost), **Safer** (risk). |

The four IQs, each with its one-line descriptor and the question it answers. The block is fixed: `explorer.py new` writes
it and `check` refuses any change.

| IQ | Descriptor | Question | Brings to a use case |
|---|---|---|---|
| Work IQ | How your people work | "Who is working on this?" | People, meetings, mail, chats, files and workflows, as each person is allowed to see them |
| Fabric IQ | The state of your business | "What is the business impact?" | Semantic models, systems of record, business entities and the numbers leaders already trust |
| Foundry IQ | Your institutional knowledge | "What do we already know?" | Policies, procedures, contracts and other authoritative documents, retrieved with citations and each user's access |
| Web IQ | How you connect to the real world | "What is happening outside?" | Cited public signals: news, regulations, markets, weather, places |

## 2. Every field

**Top level.** `kind` is always `microsoft-iq-use-case-catalog`; `schemaVersion` is `1`; `audience` is `internal`
(field preparation, with seller notes) or `customer` (an ideation workshop handout; the build strips seller-only fields).
An internal page also carries its **customer copy**: the customer build of the same catalog, gated the same way, which the
seller saves from the page's Customer copy button or with `explorer.py export`. So write every customer-facing field for
the customer, even in an internal catalog: a field that fails the customer gate leaves the page without a copy, and the
button says why.

**`company`.** `name` (public name), `short` (used in plugin names and prompts, for example "Contoso"), `industry`,
`hq`, optional `website`, `summary` (two or three factual sentences, no numbers: put numbers in a cited priority),
`priorities` (1 to 8 items, each `{text, sources[]}`) and `fictional` (true only for invented examples).

**`brand`.** `primary`, `primaryDark`, `accent` (`#RRGGBB`) and an optional `logo` data URI. `build --brand-kit`,
`--brand` and `--logo` override it, so the catalog may keep the defaults.

**`research`.** `date` (the day the research ran) and `sources[]`: `{id, title, url, retrieved, kind}` with `kind` one
of `annual-report`, `investor`, `strategy`, `newsroom`, `careers`, `filing`, `regulator`, `web`; fictional examples add
`"fictional": true` and point to example.com. Every source is cited somewhere (unused ones are warned).

**`iqs`.** The fixed block above.

**`companyIq`** (recommended). The company's own IQ, the base of the house, shown as "<Short> IQ" with the label "Your
organization's IQ, built on Microsoft IQ" (the page computes the name; never write a product name for it, and never
treat it as something to buy). `summary` says in the company's nouns what capturing its most reused processes once would
give every room; `plugins[]` lists 3 to 8 **shared business plugins** (section 3b): `{id, name, summary, captures[],
iqs[], owner?, skills[]?}`. Use cases point to them through `shared`.

**`links[]`** (internal, optional). Confirmations the seller makes after reading the internal build: each item names a
`milestone` (an IQ pipeline id from the account brief) or a `workItem` (a work item id from the brief) and the
`useCase` or `room` it belongs to. A confirmed link shows solid; everything else the build matched stays "suggested"
with the terms that matched. The customer build drops `links`.

**`floors`.** 1 to 4 ordered groups of rooms, bottom floor first: `{id, name, summary?}`. The usual three are
Customer-facing, Operations and Corporate. A floor with more than four rooms grows a back wing; keep each floor to six
rooms or fewer.

**`departments[]`** (4 to 12 rooms):

| Field | What to write |
|---|---|
| `id`, `name` | A short id; the department's name as the company uses it |
| `floor` | The floor id |
| `icon` | One emoji or short glyph |
| `summary` | What the department does for the company, one or two sentences |
| `focusAreas[]` | 2 to 6 `{text, sources[]}`: what it is focused on now, each cited |
| `useCases[]` | 2 to 5 use cases (below) |
| `discovery[]` | 3 to 6 business-focused questions for the department's leaders |
| `positioning` | `{customer, seller?, sources?}`: the value for the department (section 6) |

**`useCases[]`** (per department):

| Field | What to write |
|---|---|
| `id`, `name` | Unique across the catalog; the use case in business words ("Supplier risk early warning") |
| `summary` | Optional: one sentence on what the agents do and for whom |
| `plugin` | The business plugin (section 3): `name`, `process[]`, `approvals[]`, `data[]`, `knowledge[]`, `people`, `outside`, and what is inside it (section 3a): `owner`, `skills[]`, `toolbox`, `platforms[]` |
| `iqs[]` | 1 to 4 `{iq, why}`; most use cases tie two or more IQs together (section 4) |
| `value` | `{levers[], kpis[], hypothesis, sources?}` (section 5) |
| `resonance` | `{why, sources[]}`: why it fits this company now, tied to the research |
| `discovery[]` | 2 to 5 questions for this use case |
| `positioning` | `{customer, seller?, sources?}` |
| `persona` | `{role}`: a role, never a person's name |
| `leadExperience` | `console`, `copilot`, `teams`, `website` or `voice`: the experience the demo opens with |
| `customerPrompts[]` | 1 to 3 questions the persona would ask the agent, in their words; customer-safe (the cart's customer prompts draft) |
| `webIq` | For a use case that draws on Web IQ: `{verticals[], query}`, to test it in the Web IQ Playground (section 4a); customer-safe |
| `shared[]` | The ids of the `companyIq` plugins this use case reuses |
| `app` | Optional: the name of the demo app, when the seller already has one (the prompt passes it to the builder) |
| `prompt` | The experience builder prompt (section 8); `explorer.py prompts --write` fills it |

Seller-only content is `positioning.seller` (department and use case) and any prompt that names an internal skill. The
customer build removes the first and rewrites the second.

## 3. Frame each use case as a business plugin

A business plugin captures a process once: its steps, its approvals, the data it needs and its trusted sources, so
every agent inherits them instead of rebuilding them. Name it **"<Company short> <process> plugin"**, for example
"Contoso Supplier Risk plugin" or "Fabrikam Complaint Handling plugin" (`check` warns when the name does not start with
the short name, and the schema requires the word plugin at the end).

| Plugin field | Write | Example |
|---|---|---|
| `process` | 3 to 8 steps, in order, as verbs | Watch outside signals on critical suppliers → Match each signal to the parts and orders it touches → Score the exposure → Alert the category manager with options → Record the decision |
| `approvals` | Who approves what, by role; the human decision stays with a person | The category manager approves a switch to an alternate source |
| `data` | The business data it needs (Fabric IQ), as kinds, never values | Supplier spend and open orders; inventory cover by part |
| `knowledge` | The trusted documents (Foundry IQ), as kinds | Supplier contracts and force majeure clauses |
| `people` | Who is involved and where the work happens (Work IQ), by role | Category manager, buyer, planner and the plant materials lead |
| `outside` | The public signal it watches (Web IQ) | Supplier news, port congestion, sanctions and severe weather |

Agents that inherit the plugin: Microsoft 365 Copilot and Copilot Cowork, agents built in Copilot Studio or Microsoft
Foundry, and other MCP hosts such as GitHub Copilot. Say "every agent inherits it"; do not name a build path in the
customer positioning unless the customer asked.

Business plugins have **no release state to quote**: never write GA, preview, generally available or beta anywhere in a
plugin or next to the word plugin. `check` fails on it. In a process step, say "review" or "check" instead of
"preview".

## 3a. What is inside the plugin: skills, a Foundry toolbox and the platforms it reaches

The page opens every business plugin in the experience builder's purple plugin view: a map from the skills to the
toolbox to the IQs and platforms (point at any part to follow it), the skill cards, the process with the skill that runs
each step, the toolbox, the platforms, the IQs, the trusted sources and approvals, the agents that inherit it, and the
plugin's files (`plugin.json`, `guidance/process.md`, one `skills/<id>/SKILL.md` per skill, `tools/toolbox.json`,
`tools/platforms.json`, `sources/sources.json`, `policies/approvals.yaml`), generated from these fields and marked
illustrative. Without `skills` and `toolbox` the page sketches them from the process and the IQs and says so; `check`
warns.

| Field | Write | Example |
|---|---|---|
| `owner` | The team that curates the plugin, never a person | Advocacy Operations |
| `skills[]` | 1 to 4 `{id, name, does, steps[], tools[], approval?}`: together they cover every process step; `steps` are 1-based step numbers, `tools` are toolbox tool ids, `approval` the decision that waits for a person | `settle-complex-case`: "Settle a complex post-care claim case", steps 1, 2, 3 and 5 |
| `toolbox` | `{name, tools[]}`: the Foundry toolbox, named "<Process> Toolbox", with 1 to 10 tools | Advocacy Toolbox |
| `toolbox.tools[]` | `{id, name, does, access, iq?, platform?, approval?, via}`: `access` is `read` or `write`; a read tool names the IQ it reads (`work`, `fabric`, `foundry`, `web`), a tool that reaches a platform names it in `platform`; every write tool has `"approval": true`; `via` is `MCP`, `OpenAPI`, `A2A` or `Connector` | `claims-adjust`: "Claims platform · adjust claim", write, `claims-admin`, approval, OpenAPI |
| `platforms[]` | 0 to 4 `{id, name, does, via?, sources?}`: the third-party systems the toolbox reaches, named by **category** ("Claims administration platform", "Customer relationship management system"); a product name only with a cited public source that the company uses it | `claims-admin`: Claims administration platform |

Shared plugins (section 3b) add `owner` and up to 3 `skills` (`{id, name, does}`): the skills every room inherits.
They have no toolbox or process of their own.

`check` fails on a duplicate id, a skill tool that is not in the toolbox, a skill step beyond the process, and a tool
platform that is not in `platforms`; it warns on a tool IQ the use case does not list, a write tool without
`"approval": true`, a product-like platform name without a source, platforms no tool reaches, and a plugin without skills
or a toolbox. The toolbox wording is the builder's: tools defined once, signed in once, versioned and governed, called on
behalf of the signed-in person. No release state, for the toolbox or the plugin.

## 3b. The base: shared business plugins, standard across the rooms

Some processes recur in many rooms: one view of the member or customer, the policy library every answer quotes, the
cost or case collaboration every team runs. Capture each **once** as a shared business plugin in `companyIq.plugins`,
and point every use case that reuses it there through `shared`. The house draws that reuse as arcs from the base to
every room, and the catalog and blueprint draft show "reused in N rooms": that is the standardization story.

| Field | Write |
|---|---|
| `id` | A short id, referenced from `useCases[].shared` |
| `name` | "<Short> <process> plugin" when it names a process, or the shared capability ("Member 360 plugin") |
| `summary` | What it captures once and which rooms inherit it, in the company's nouns |
| `captures[]` | 2 to 6 things it captures: steps, approvals, data, trusted sources |
| `iqs[]` | The IQs it draws on (the first one colours it in the house) |

`check` warns when a shared plugin is reused in fewer than two rooms (then it is not shared) and fails on an unknown
`shared` id. The framing is the framework's: capture a process once, with its steps, approvals, data and trusted
sources; every agent inherits it; it graduates to Foundry agents when it needs more orchestration. No release state.

## 4. Pick the IQs and say why

For each IQ you add, the `why` answers its question for this use case, in the company's nouns. Pick the IQs the work
needs, not all four by habit; then check the use case against the patterns below, which show what the IQs do together.

| Pattern | IQs | Shape |
|---|---|---|
| The number and the why behind it | Fabric, Foundry, Work | The semantic model answers what happened; the documents behind it say why, with each user's access |
| From the meeting to the metric | Work, Fabric | The meeting, the people and what was decided, next to the latest governed number |
| Documents become data | Foundry, Fabric | Structured documents (invoices, forms, inspection reports, contracts) extracted once and answered like data |
| One knowledge base, every agent, each user's access | Foundry, Work | Build the knowledge base once on content people already use; every agent reuses it |
| The outside signal, the inside response | Web, Fabric, Work | A cited outside event, what it touches in the business, and the people who must act |
| Capture the process once: business plugins | Work, Fabric, Foundry | The processes people run most, captured with steps, approvals, data and trusted sources |
| The IQs outside Copilot: agents and plugins | All four | The same context reaches Foundry and Copilot Studio agents through MCP; Agent 365 governs alongside |
| The IQs in the developer workflow | Work, Fabric, Foundry | GitHub Copilot codes with the business meaning, decisions and approved knowledge through MCP |
| One business meaning for every agent | Fabric, Foundry | Every agent counts revenue, margin or downtime the same way, from the same semantic models |

What the other IQs add to an entry IQ: Work IQ gains the governed numbers (Fabric IQ), the approved policies (Foundry
IQ) and what is changing outside (Web IQ); Fabric IQ gains the owner and the meeting (Work IQ), the documents behind the
number (Foundry IQ) and the outside signal that moves it (Web IQ); Foundry IQ gains who wrote the policy and who to ask
(Work IQ), the KPI next to the document (Fabric IQ) and fresh public evidence (Web IQ); Web IQ gains the people who act
(Work IQ), what the signal means for the numbers (Fabric IQ) and the playbook that applies (Foundry IQ).

No IQ is a model: say semantic models, knowledge bases, grounding or context, never "the Fabric IQ model" or "Work IQ
is an AI model". `check` fails on it.

## 4a. Test Web IQ in the Playground

A use case that draws on Web IQ carries `webIq`: the Web IQ Playground (https://webiq.microsoft.ai/playground)
verticals it needs and one query to try there. Its IQs end with *Test it in the Web IQ Playground*: each vertical in the
Web IQ portal's words, what to look for and the Playground form's tips, the query with a copy button, and the link. The
business plugin's Web IQ row and the <Short> IQ blueprint draft point to it too.

- `verticals`: `auto`, `web`, `news`, `images`, `videos`, `places` or `browse`, as the Playground names them. `auto` may
  lead and `web` is implied, so list only what the use case needs. Commerce is left out.
- `query`: one query written from the use case as someone would type it: plain words, under about 20, public facts
  only. Never a person, ID, case detail, amount or internal project; the company's public name and brands are fine. No
  access, price or performance words. For Browse, write the question: the person testing it puts the page in URL.
- The page states no access or release state, price or performance figure for Web IQ. The internal page adds the
  seller's check, "Check the current access on the Web IQ page before you offer it."; the customer copy keeps the link,
  the verticals and the query, and leaves the check out.

`check` warns when a Web IQ use case has no `webIq` and refuses an unknown vertical, or a query with an ID, an amount or
an access, release or performance word.

## 5. Value: levers and KPI names, no invented numbers

- `levers`: one to four of `faster` (revenue), `smarter` (margin), `leaner` (cost), `safer` (risk).
- `kpis`: 1 to 5 KPI **names** of six words or fewer ("First-time fix rate", "Days to close"). No targets, no
  baselines, no units with numbers.
- `hypothesis`: how the value would show, in words ("Technicians arrive with the likely fix and the right parts, so
  fewer visits repeat").
- Any number in value, KPI, hypothesis or positioning text needs a cited, dated source in that object's `sources`.
  `check` fails on a `%`, a currency amount, "Nx faster", time saved ("2 hours saved") or "by N" with no source, and
  warns on other digits. Years and labels such as "Scope 1 and 2" are fine. Sourced company facts in priorities, focus
  areas and resonance may carry their numbers, because they cite their source.

## 6. Discovery and positioning

**Discovery questions** are business questions a department leader can answer without knowing Microsoft products: about
the work, the delay, the risk and the people ("Where does a quote wait longest?", "How early do you see a supplier's
quality slipping?"). Avoid yes/no questions and questions about licenses or tools. Useful openers from the field
discovery guide: how agents would understand how the business works without being taught each time; where teams
rebuild the same capability; what would need to be true to trust an agent to act; where duplication slows AI from
reaching production. Listen for teams starting from scratch for each agent, repeated grounding rebuilds, answers checked
by hand before anything ships, and pilots blocked by identity, security or compliance.

**Positioning per department and per use case** has two parts:

- `customer`: customer-safe wording on the spine. Name what each IQ brings in the company's words (the question it
  answers), end with the levers ("Faster: revenue; Safer: risk"). No numbers without a source, no prices, no competitor
  names, no release states, no internal terms.
- `seller` (internal only, removed from the customer build): how to open, who to involve, what to avoid, and which
  experience to lead with. Seller notes may mention coexistence and sensitivities; they never carry compete text,
  commercial terms or internal figures.

## 7. Guardrails (`check` enforces the ones marked ✓)

- ✓ Never one release state for Microsoft IQ as a whole; give a state per capability, dated, or none. Business plugins
  have no release state to quote.
- ✓ No IQ is a model or a model tier, and Microsoft IQ is not tied to one model provider.
- ✓ No pricing: Microsoft IQ is not a SKU, bundle or price. Never quote a platform price or promise lower total cost.
- ✓ Never position against Azure Databricks: it coexists (Power BI, Fabric, Purview, Foundry and Copilot Studio
  integrate with it).
- ✓ No competitor names in customer content (Google, AWS, Salesforce, Snowflake, Databricks and others); credit
  strengths and make no absolute claims in seller notes.
- ✓ No internal terms in customer content (MSX, TPID, ACR, MACC, PBO, pipeline, milestone, archetype, propensity,
  attainment, Go Big, ECIF, Microsoft Confidential, Deal Desk, quota and the experience builder's internal-terms list).
  The internal build warns and carries no customer copy; the customer build refuses to write the page.
- ✓ Numbers need a cited, dated source; personas are roles, never names; public sources only.
- ✓ A Web IQ Playground query is public words only: no ID, amount or access, release or performance word (section 4a).
- Customer names and claims are approval-sensitive: a company's own public news is fine to cite, but never imply an
  endorsement, a reference or a relationship that is not public.
- Agent 365 sits alongside Microsoft IQ, not inside it. Fabric, Foundry and GitHub keep their own brands.
- Regulated work (health, finance, public sector): the human decision stays with a person, and patient, customer or
  employee personal data stays out of every use case.

## 8. The experience builder prompt

Every use case carries a ready-to-copy prompt built from this template (`explorer.py prompts --write` writes it; `check`
warns when a prompt does not name the company, the use case, the plugin and the department):

> Use the microsoft-iq-field-experience-builder skill to build the Microsoft IQ experience for <Company>: the use case is
> "<use case>" in <department>[, and the app is "<app>"]; the persona is a <role>; the business plugin is "<plugin name>"
> (<one-line process>)[; its skills are "<skill>", "<skill>" and "<skill>"][; its Foundry toolbox is "<toolbox>"]; ground the
> agents in <IQs>; lead with the <experience> experience.

- `<one-line process>` is the plugin's steps joined with arrows; the skills (up to three) and the toolbox come from
  section 3a, so the demo's business plugin matches the one the seller explored, and drop out first when the prompt
  would pass 990 characters; `<IQs>` lists the use case's IQs in the order Work,
  Fabric, Foundry, Web; `<experience>` is the console, Microsoft Copilot, Teams, website or voice.
- **One template per build.** The internal build with `--account-brief` writes every prompt as "...build the Microsoft
  IQ experience and its Seller Prep Guide for <Company>, starting from its account brief from the
  microsoft-iq-account-positioning skill: ...", so the builder also focuses its prep guide on the account. Without a
  brief, and always in the customer build, no prompt mentions the brief or the guide. Never store that clause in the
  catalog (`check` warns): the build adds it.
- The customer build says "the Microsoft IQ Experience Builder" instead of the internal skill name; any other prompt that
  names an internal skill is rebuilt from the template.
- Prompts only: the experience builder reads them as a request; there is no other input format. It builds one scenario
  per run, so the cart gives one prompt per use case, each with its length.

## 9. The cart and its drafts

Picks persist for the browser session. **Picks** reorders them and copies one numbered build prompt per pick.
**Drafts** compiles, from the picks, in the order shown:

| Draft | Built from |
|---|---|
| Build prompts | One per pick, each with its character count |
| Customer prompts | `customerPrompts`, by persona, to try in the demo |
| Discovery questions | The rooms' and the use cases' `discovery` |
| Value story | `positioning.customer`, levers, KPI names, `value.hypothesis` and `resonance`, with their sources |
| Workshop agenda | A Technical Workshop, then Demonstrate (PoC), Validate (pilot) and Scale (production) |
| Follow-up email | `resonance`, the plugins and their process, the first discovery questions |
| <Short> IQ blueprint | The shared plugins the picks reuse, the rooms that reuse them, what each captures and its skills; each pick's own plugin and, for a Web IQ pick, its Playground verticals and query |
| Seller notes (internal build only) | `positioning.seller` and, with a brief, the work context and IQ pipeline for each pick |

Every draft except the seller notes is built from customer-safe fields only, in both builds. The build prompts stay
plain text; every other draft is a formatted document (headings, bold labels, bulleted and numbered lists, quotes) to
edit in place with a small formatting bar. Copy puts it on the clipboard as rich text and as plain text, so it pastes
formatted into Outlook, Word or Teams; Download saves it as Markdown; Reset returns to the compiled draft. The
<Short> IQ blueprint also lists each pick's own plugin with its skills, toolbox and approvals, and the Web IQ Playground line of each Web IQ pick. A make-it-real draft appears only when microsoft-iq-field-make-it-real ships its prompt.

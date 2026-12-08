# Your Work IQ context, the use cases and the brief

Reference file of the **microsoft-iq-account-positioning** skill. Read it in full before step 4 of the workflow, every run.

The usage tells you where the IQ starts. Your own work context tells you what this customer has asked for. The use cases in the brief
come **from your work context first**: each one cites the meeting, thread or document it came from. Only when Work IQ finds nothing
about the account do they fall back to the archetype's starter scenarios and the IQ patterns its usage fits, and the brief says so.

## 1. Rules for every Work IQ call

- **Read only, your own context.** Read the signed-in person's mail, meetings, chats and files (`/me`). Never send, reply, forward,
  accept, create, move, update or delete anything; never read another person's mailbox, calendar, chats or drive.
- **About this account only.** Search by the account's name and the names people use for it (a short name, a product brand). Leave out
  anything that is not about the account.
- **Skip sensitive items, and count them.** Anything about HR, health, legal matters (privileged advice, litigation, a legal hold),
  compensation or personal matters, and anything labeled Highly Confidential: do not read further, do not describe it anywhere, and add
  one to `skipped.sensitive`. A path the tenant denies goes to `skipped.unavailable`; do not retry or work around it.
- **Paraphrase.** Short summaries in your own words; no quote longer than a short phrase. Keep dates, subjects, people and their roles.
- **Microsoft Confidential.** What you read goes only into `workiq.json`, `usecases.json` and the brief, in the run folder. Never into a
  demo, a customer email or anything a customer sees.
- **Never guess.** A call that returns nothing is recorded as nothing. An empty context is a valid result: the brief then says so.

## 2. Tools and budget

The tools are named by their logical names. Your host exposes them with a prefix taken from the Work IQ MCP server's name (for example
`workiq-ask` in GitHub Copilot CLI or `mcp__workiq__ask` in Claude Code): find each one by its description. In Microsoft 365 Copilot and
Copilot Cowork, use the agent's own Microsoft 365 search, mail, calendar and files tools in the same way, with the same budget.

| Tool | Use it for | Most per run |
|---|---|---|
| `ask` | A synthesis of your own context about the account: what happened, who, asks, decisions, follow-ups, what was positioned | 6 |
| `do_action` | **Only** `/search/query` (Microsoft Search, a read): mail, events and files that name the account | 3 |
| `fetch` | Structured reads under `/me` of the items the searches found (`$select` only the fields named here, `$top` of 25 or less) | 12 |
| `retrieve` | Documents about the account, with their sensitivity labels (when the host offers it) | 2 |

Never call `create_entity`, `update_entity`, `delete_entity` or `fetch_blob`, and no `do_action` other than `/search/query`. Record the
calls you made in `workiq.json` (`calls`).

## 3. The reads (a 90-day window unless the person asks for another)

Start with `retrieve`: it returns dated items with their sensitivity labels, so you can skip restricted ones before reading them. A broad
`ask` can time out or come back empty on a busy mailbox; `ask` works best grounded on one item (`fileUrls`) once you know what matters.

1. **`retrieve`** with `capabilities` `[{"name": "Email"}, {"name": "Meetings"}, {"name": "TeamsMessages"}]`, `strategy` `grounding` and
   `query` "{account} customer meetings and email threads since {from} about AI, Copilot, Fabric, Foundry, GitHub, agents or Microsoft IQ".
   Skip every result labeled Highly Confidential (count it) and read the rest: titles, dates, organizers, invitees and the matching passages.
2. **`ask`** (up to five), only for what is still unclear, each about the account: the meetings and threads with their dates, what was
   discussed and decided, and the roles of the people involved; the customer's stated priorities and pains; the open asks with their owners
   and dates; what Microsoft has already proposed or shown and how it landed. When a meeting has a transcript or a document that matters,
   ground the `ask` on it with `fileUrls` (a OneDrive or SharePoint address from the `retrieve` results). Say "skip anything about HR,
   health, legal, compensation or personal matters" in every question.
3. **`do_action`** `/search/query` (optional, up to three) with `{"requests":[{"entityTypes":["message"],"query":{"queryString":"\"{account}\""},"from":0,"size":25}]}`,
   or `"driveItem"` (`"queryString":"\"{account}\" AND IsDocument:true"`). The search is not bounded by date: keep only the hits in the
   window. Event searches also return the future occurrences of recurring meetings; prefer step 1 for meetings.
4. **`fetch`** the few items that need more detail, up to 12: `/me/messages/{id}?$select=subject,from,toRecipients,receivedDateTime,bodyPreview,webLink`,
   `/me/events/{id}?$select=subject,start,organizer,attendees,bodyPreview,sensitivity,webLink`. Skip events whose `sensitivity` is private
   or confidential, and count them.
5. **`retrieve`** (optional, the second): "documents about {account} in my OneDrive, SharePoint and mail attachments: proposals, notes,
   architectures, business cases", with `capabilities` `[{"name": "OneDriveAndSharePoint"}]`. Use the titles, dates and labels.

## 4. `workiq.json` (you write it, in the run folder)

```json
{
 "window": {"days": 90, "from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
 "host": "Copilot app (Work IQ tools)",
 "calls": {"ask": 3, "search": 3, "fetch": 8, "retrieve": 1},
 "skipped": {"sensitive": 0, "unavailable": []},
 "summary": "Two or three sentences: what has happened with the account and the thread that runs through it.",
 "timeline": [{"id": "t1", "date": "YYYY-MM-DD", "kind": "meeting|mail|chat|document|call|note|other", "title": "...", "what": "...", "who": ["..."], "link": "optional webLink"}],
 "asks": [{"text": "...", "from": "...", "date": "YYYY-MM-DD"}],
 "decisions": [{"text": "...", "date": "YYYY-MM-DD"}],
 "stakeholders": [{"name": "...", "role": "...", "org": "customer|microsoft|partner|other", "lastTouch": "YYYY-MM-DD", "notes": "..."}],
 "documents": [{"id": "d1", "title": "...", "date": "YYYY-MM-DD", "why": "why it matters here", "link": "optional"}],
 "followUps": [{"text": "...", "owner": "you|<name>", "due": "YYYY-MM-DD", "status": "open|done"}],
 "positioned": [{"what": "...", "when": "YYYY-MM-DD", "reaction": "..."}]
}
```

Ids are stable within the file (`t1`, `t2`, … for the timeline, `d1`, … for documents): the use cases cite them. When Work IQ is not
available in the host, or the person declines, write `{"collected": false, "why": "..."}` or no file at all; the brief says it was not read.
The build warns about any item that mentions a sensitive topic: check it, and remove it and count it if it is sensitive.

## 5. `usecases.json` (you write it, in the run folder)

Up to five use cases, ranked by the strength of the evidence in your work context (an explicit ask from a decision maker first), then by
how well the account's usage supports them (the brief's entry IQ, plays and patterns). Each cites at least one timeline or document id.

```json
{"basis": "work-context", "items": [{
  "name": "Supplier risk watch", "department": "Supply chain",
  "why": "One or two sentences: what the customer asked for, and why the usage supports it.",
  "evidence": [{"ref": "t3"}, {"ref": "d2"}],
  "entryIq": "web", "iqs": ["web", "fabric", "work"], "pattern": "market",
  "agents": [
    {"name": "Supplier news monitor", "job": "...", "runtime": "hosted", "framework": "Microsoft Agent Framework", "iqs": ["web"], "sources": ["Web IQ"], "approval": ""},
    {"name": "Escalation drafter", "job": "...", "runtime": "prompt", "iqs": ["work"], "sources": ["..."], "approval": "The buyer approves before anything is sent."}],
  "orchestration": {"pattern": "Sequential, with a human approval", "how": "An Agent Framework workflow on a hosted agent: ..."},
  "personas": [{"role": "VP Supply Chain"}], "leadExperience": "console",
  "webIq": {"verticals": ["news", "browse"], "query": "Port closures and component recalls affecting electronics makers this week"}}]}
```

- `iqs`, `entryIq`: `work`, `fabric`, `foundry`, `web`. `pattern`: one of the nine IQ patterns in the brief (`why`, `meeting`, `docs`,
  `kb`, `market`, `plugins`, `agents`, `dev`, `meaning`), when one fits.
- Each agent names its **runtime**: `prompt` (a Foundry prompt agent), `hosted` (a Foundry hosted agent; give its `framework`) or
  `copilot-studio`; its IQ sources; and any human approval step. Several agents working together are an Agent Framework workflow on a
  hosted agent. Do not name a build path (Agentic Loop, IQ Accelerator) in `usecases.json`: the brief shows the paths after the demo, and
  the experience builder's prep guide lays them out.
- `leadExperience`: `console`, `copilot`, `teams`, `website` or `voice`.
- `webIq`, for a use case that draws on Web IQ: `verticals`, the Web IQ Playground verticals it needs (`auto`, `web`, `news`, `images`,
  `videos`, `places`, `browse`; `auto` may lead and `web` is implied, so list only what it needs; Commerce is left out), and `query`, one
  query written from the use case as someone would type it: plain words, under about 20, public facts only. Never a person, ID, case
  detail, amount, internal project or anything from Work IQ; the organization's public name and brands are fine; no access, price or
  performance words. Without `verticals`, the build chooses them from the use case's words and warns; `check` stops on a query that
  names a person or item title from your Work IQ context, carries an ID or an amount, or states an access, release or performance word.
  Starters carry a query built from the account's public name and vertical.
- Business plugins have no release state to quote. Give release states per capability, never for Microsoft IQ as a whole.

## 6. The brief and the hand-off

`account.py build` writes `account-brief.json` (kind `microsoft-iq-account-brief`, `assets/account-brief.schema.json`) and the HTML brief.
`account.py check` validates the schema and the rules the schema cannot say: a fixture is fictional and a live run is not; a value not
collected says "not collected"; every use case from the work context cites evidence; every Web IQ Playground query is public words
only; no sentence of the page that names Web IQ states its access or release state, only "Check the current access on the Web IQ page
before you offer it." (a work item or MSX milestone the brief quotes that does is a warning); the build prompt names
`microsoft-iq-field-experience-builder`; the classification is Microsoft Confidential.

| Part | What it holds |
|---|---|
| `account`, `run` | The account (name, TPID, OU, segment, vertical), the period, every source and whether it was read, the Work IQ window, calls and skipped counts |
| `usage` | Each service's values with their source and period, GitHub first; six months of ACR by service |
| `positioning` | The archetype, tier, entry IQ, opener, the five layers against their bars, overlays, data path, usage and Frontier plays, the IQ patterns that fit and the value of the other IQs, the commercial motions, the pipeline, the engagement path, next steps, discovery questions and objections |
| `workiq` | Your Work IQ context, as in `workiq.json` |
| `handoff.useCases` | The ranked use cases with their evidence, agents, orchestration and personas, and `webIq` for those that draw on Web IQ; `useCasesBasis` says `work-context` or `starters` |
| `handoff.emphasis` | The IQ to lead with and the order of the others |
| `handoff.prepGuide` | What the experience builder's Seller Prep Guide takes: the snapshot, the usage headline, the open milestones, six months of usage, discovery, talk track, objections, the engagement path, next steps and the commercial motions |
| `handoff.nextPrompt` | The prompt that builds the experience with `microsoft-iq-field-experience-builder` |

The HTML brief opens with *From signals to agents*, drawn from the brief alone (nothing is added to `account-brief.json`), in four
stages: Signals, Use case, IQ and Agents.
- **Links.** A use case's meetings, threads and documents (its `evidence`) are cited. Each usage layer links to the use cases that draw
  on its IQ; Agent builders links to those with a hosted agent. A Fabric, Foundry or Web IQ milestone links to a use case only by matched
  words, with the use-case explorer's rule (two shared words or more, one of them in the use case's name), and always says
  "suggested" with the words; Work IQ milestones are not counted.
- **Growth.** Each agent sits in one step: *Start now* (all its IQs at or above the emerging bar), *Add the next IQ* (one of them below
  it, with its next bar and any suggested milestone) or *Scale with agents* (hosted), with the orchestration, the approvals and the
  Agent builders layer. *Make it real* shows the Seller Prep Guide's two build paths in its own words: the IQ Accelerator and the
  Agentic Loop.
- **Wording.** The IQ, hosted-agent, orchestration and approval lines quote Microsoft Learn, with links; no release states, dates or
  prices.
- **Web IQ Playground.** A use case that draws on Web IQ gets *Test it in the Web IQ Playground* under its IQs: the verticals it
  needs, in the Web IQ portal's words, with what to look for and the Playground form's tips; its query with *Copy the query*; and the
  seller's check, "Check the current access on the Web IQ page before you offer it." It states no access or release state, price or
  performance figure. The use case card links to it.
- **Elsewhere in the brief.** The layers table, the Work IQ items and the use case cards link back to the map.

The experience builder uses the brief to choose the scenario, the agents and the IQ emphasis, and to focus its Seller Prep Guide (an
account positioning section and your Work IQ context). Nothing from the brief goes into the demo the customer sees: no usage number, no
archetype, no TPID or MSX data and no Work IQ content. The experience builder checks the demo for them before it finishes.

# Reading the Signals with Work IQ (read only)

Reference file of the **iq-use-case-discovery** skill. Read it in full before Step 1, every run. SKILL.md's privacy and trust rules apply to every call here.

The tools are named by their **logical names** (`ask`, `fetch`, …). Your host exposes them with a prefix taken from the MCP server's name, for example `workiq-ask` in GitHub Copilot CLI or `mcp__workiq__ask` in Claude Code: find each one by its suffix and call the exact name your host lists. In Microsoft 365 Copilot and Copilot Cowork, ask the `ask` questions below in plain language and skip the structured reads; record those counts as `about`.

## Allowed tools

| Tool | Use it for | Never |
|---|---|---|
| `ask` | Synthesis over the person's own context: themes, purposes, systems, documents, the sites and reports they return to | Questions about a named colleague; asking it to send, draft or change anything; asking it for a report's numbers |
| `retrieve` | Finding documents with their sensitivity labels (when your host offers it) | Copying its grounding text into the brief |
| `fetch` | Structured reads under `/me` with `$select`, `$filter`, `$search` and `$top` | Other people's mailboxes, calendars, chats or drives |
| `do_action` | **Only** `/search/query` (Microsoft Search, a read) | Any other action: send, reply, forward, accept, createReply, move, copy |
| `call_function` | Read-only functions: `/sharepoint/find_site`, `/sharepoint/get_site_key`, `/sharepoint/get_recent_items` (§8) | Delta loops; `update_onedrive_favorite` or any function that changes something |
| `search_paths`, `get_schema` | Only when a path is unknown or denied | Exploring the tenant |
| Fabric IQ MCP (`DiscoverArtifacts`, `ResolveFabricItem`, `GetReportMetadata`, `GetSemanticModelSchema`), or the Power BI Consumption MCP (`GetReportMetadata`, `GetSemanticModelSchema`) | §9: finding the semantic models the person can open and how they are set up | `ExecuteQuery`, `ValueSearch` and `GenerateQuery`: they read or query the data, and this skill reads names and settings only |

Never call `create_entity`, `update_entity`, `delete_entity` or `fetch_blob`.

## Budget (any window)

| Calls | Most per run |
|---|---|
| `ask` | 11 (13 with the team lens) |
| `retrieve` | 2 |
| `fetch` | 40 |
| `do_action /search/query` | 2 |
| `call_function` | 14 |
| Fabric IQ or Power BI MCP | 16 |

Keep each result small so it stays in the conversation: `$select` only the fields named here, `$top` of 50 or less, and read mail and meetings a week at a time (split a full window in half, down to a single day). Read one window per call, one call at a time: parallel batches get throttled. URL-encode query values (a space is `%20`, a quote `%22`, `>=` is `%3E%3D`). Count every call you make in `run.calls`, including failed and retried ones. When the budget runs out, use one `ask` for what is left and mark it `about`. For 60 or 90 days, keep the budget: read sent mail and meetings for the most recent 30 days and use `ask` for the rest.

## 1. Profile

| Call | Arguments |
|---|---|
| `fetch` | `entityUrls: ["/me?$select=jobTitle,department,companyName", "/me/manager?$select=jobTitle,department"]` |
| `ask` | `question`: "Based on my mail, meetings, chats and documents of the last {N} days, describe in three sentences my main responsibilities and the recurring work I do. Describe people by role, never by name." |

Keep: `persona.role` (the job title, or the role the answer implies), `team`, `reportsTo` (the manager's job title only), 3 to 6 `focus` areas, `organization.name` and `department`. A denied manager path is fine; leave `reportsTo` empty.

## 2. Sent mail

**Subjects by week** (exact counts). For each week of the window, newest first:

`fetch` with `entityUrls: ["/me/mailFolders/sentitems/messages?$filter=sentDateTime%20ge%20{from}T00:00:00Z%20and%20sentDateTime%20lt%20{to}T00:00:00Z&$orderby=sentDateTime%20desc&$select=subject,sentDateTime,hasAttachments&$top=50"]` and `query: "Find repeated, templated and recurring messages I send"` (the `query` turns on Work IQ's sanitization of subjects).

- `$skip` is blocked: when a window returns 50, split it in half and read each half, down to a single day. Stop splitting at 16 mail reads; mark the total `about` if you had to stop.
- In memory: drop RE:, FW: and AW:, numbers, IDs, dates and names; group what is left into templates and themes; note the cadence (daily, weekly, …), attachments and whether the theme goes inside or outside the organization (from the subject's wording, not the recipients). Count calendar responses (accept, decline, tentative) separately from the messages the person writes.
- Skip, and count in `run.skipped.sensitive`, any subject about HR, medical, legal-privileged, compensation or personal matters.

**Cue counts** (exact, up to 50 each). Up to six reads, one per cue group, with words that fit the person's language. Bound each search to the window with `sent>=` inside the search (Microsoft Search syntax; `$search` cannot be combined with `$filter`):

`fetch` with `entityUrls: ["/me/mailFolders/sentitems/messages?$search=%22%5C%22following%20up%5C%22%20AND%20sent%3E%3D{from}%22&$select=sentDateTime&$top=50"]` (that is `$search="\"following up\" AND sent>={from}"`)

| Cue group | Example phrases |
|---|---|
| Chasers | following up, any update, gentle reminder, checking in |
| Status | status update, weekly update, where we are |
| Approvals | please approve, for your approval, sign-off |
| Handoffs | can you take, handing over, over to you |
| Requests | can you send, please submit, please provide |
| Reports | attached is, please find attached, this week's report |

Count only results whose `sentDateTime` falls in the window (if the host ignores `sent>=`, results from before the window still come back). Fifty results means "50 or more": mark that count `about`. Scheduled digests and briefs that quote many phrases inflate cue counts: when one recurring message accounts for most hits, count it once as its own cluster.

Write: `signals.mail.sent` (the total from the weekly reads), `basis`, and up to 20 `clusters` (`m1`, `m2`, …) with `theme`, `count`, `basis`, `cadence`, `cue` (six words at most), `audience` and `attachments`.

## 3. Teams

| Call | Arguments |
|---|---|
| `ask` | "In my Teams chats and channel messages of the last {N} days, which kinds of messages do I send again and again (follow-ups, reminders, status updates, handoffs, approvals, answers to the same question)? For each kind give a short theme, about how many times, how often, and the roles of the people involved, inside or outside the organization. No names, and no quotes longer than six words." |
| `ask` | "Which requests do I receive again and again in Teams and mail in the last {N} days, from which roles, and what do I usually do with them? Which handoffs happen between roles? No names, and no quotes longer than six words." |
| `fetch` | `entityUrls: ["/me/chats?$select=chatType,topic,lastUpdatedDateTime&$top=50"]`: chat types and group-chat topics as hints only |
| `retrieve` (when the Teams `ask` sees little) | `query`: "messages I sent in Teams asking for updates, approvals, answers or handoffs", restricted to the `TeamsMessages` capability when your host shows `capabilities`; count themes in memory from what comes back |

Chat message reads are capped at 10 a request, so `ask` is the practical route: its counts are `about`. When Copilot gives a range ("10 to 15 times"), record the low end with basis `about` and put the range in the matching pattern's `note`. A theme it names without any count goes into the matching pattern's `note`, not into a cluster. Write up to 20 `signals.chat.clusters` (`c1`, `c2`, …).

## 4. Meetings

**Instances by week** (exact counts). For each week, one call at a time:

`fetch` with `entityUrls: ["/me/calendarView?startDateTime={from}T00:00:00Z&endDateTime={to}T00:00:00Z&$select=subject,start,end,type,seriesMasterId,isOrganizer,sensitivity,isCancelled&$orderby=start/dateTime&$top=50"]`

- When a week returns 50, split it in half, down to a single day (the order by start shows where a page stopped).
- Drop cancelled events. Skip `sensitivity` private or confidential events (count them).
- Group occurrences by `seriesMasterId`: each series is a recurring meeting with its occurrences in the window, its length (end − start) and whether the person organizes it. `singleInstance` events count toward `meetings.total` only.

| Call | Arguments |
|---|---|
| `ask` | "For my recurring meetings in the last {N} days, what is each one for, what decisions or handoffs happen in it, and which roles attend? Skip private or confidential meetings. No names." |

Write `signals.meetings.total` and up to 20 `recurring` (`e1`, …) with `purpose` (paraphrased), `cadence`, `occurrences`, `minutes`, `organizer` and `roles`.

## 5. Tasks

| Call | Arguments |
|---|---|
| `fetch` | `entityUrls: ["/me/planner/tasks?$select=title,createdDateTime,dueDateTime,completedDateTime,percentComplete&$top=50"]` |
| `fetch` (once) | `entityUrls: ["/me/todo/lists?$select=displayName"]`; it is often denied by tenant policy: record "To Do lists: not available" and move on |

Group task titles into themes in memory. Write `signals.tasks.open`, `done` and up to 20 `clusters` (`t1`, …) with `theme`, `count`, `basis` and `source`.

## 6. Documents that explain how the work runs

| Call | Arguments |
|---|---|
| `do_action` | `actionUrl: "/search/query"`, `jsonBody: {"requests":[{"entityTypes":["driveItem"],"query":{"queryString":"(procedure OR SOP OR playbook OR runbook OR checklist OR policy OR RACI OR process) AND IsDocument:true AND LastModifiedTime>={one year before the window ends}"},"from":0,"size":25,"fields":["name","webUrl","lastModifiedDateTime","parentReference"]}]}` |
| `do_action` | The same with `"queryString":"(template OR tracker OR dashboard OR scorecard OR report) AND IsDocument:true AND LastModifiedTime>={one year before the window ends}"` |
| `retrieve` | `query`: "procedures, playbooks, policies, RACI charts, templates and trackers that describe how my team's work runs", restricted to OneDrive and SharePoint when your host shows `capabilities`; use its metadata for sensitivity labels |
| `ask` | "Which organization or department documents describe how my work is supposed to run: procedures, SOPs, playbooks, policies, RACI charts, templates, trackers, dashboards or reports? For each: the kind, a short paraphrased title, whether it is organization-wide, departmental, team or personal, and the site or library it lives in. No links, and skip anything labeled Highly Confidential." |

Keep documents the person's work actually touches (named in their mail, meetings or tasks, or kept by their team), up to 30; prefer organization, department and team sites, and keep personal files only when the person's own work uses them. Write each with `kind`, a paraphrased `title`, `level`, `location` (the site or library name taken from the path in memory, never the link), `updated` (year and month) and `label` when it has one. Skip Highly Confidential items and count them. Search hits can include snippets of content: never copy them.

## 7. Tools and systems

| Call | Arguments |
|---|---|
| `ask` | "Which tools, systems and applications do I use to do my work over the last {N} days (for example CRM, ticketing, ERP, data platforms, Power BI reports and semantic models, Excel trackers, line-of-business apps, AI tools)? Leave out products or services my organization sells or I advise customers on. For each: what I use it for, roughly how often it comes up, and whether it is in use, being piloted, being evaluated or considered (RFPs, demos, trials) or being retired." |
| `ask` (optional) | "Where in my work over the last {N} days do I re-send, re-key, copy between systems, chase people or redo work? Give themes and rough counts, with roles, not names." |
| `fetch` (up to 5) | First count each system's name in the subjects you already read in §2 (exact, in the window). For up to five systems that never appear there: `entityUrls: ["/me/mailFolders/sentitems/messages?$search=%22%5C%22{system name}%5C%22%20AND%20sent%3E%3D{from}%22&$select=sentDateTime&$top=50"]`, counted in the window |

Write up to 24 `signals.systems` (`s1`, …): `name` (as the organization calls it, or a generic name), `category`, `status` (`in-use`, `piloting`, `considered`, `retiring`), `evidence` per channel, `basis`, `iqPath` (how agents would reach it; see `references/patterns-and-iq.md`) and a short `note`. Keep the systems the person works in; leave out products the organization sells or the person advises on. A system only discussed or demonstrated is `considered`, not `in-use`.

## 7b. Excel workbooks the person rebuilds

| Call | Arguments |
|---|---|
| `ask` | "Which Excel workbooks did I edit or rebuild again and again in the last {N} days? For each: what it is for in a few words, roughly how many times, how often, and what it starts from (an export, another workbook, a report). No file contents, no numbers from them and no names of people." |
| `call_function` (optional) | For a site you confirm in §8, `/sharepoint/get_recent_items` with `"fileExtensions": ["xlsx", "xlsm", "csv"]` shows which workbooks the person opened there in the window |

Write up to 12 `signals.workbooks.items` (`w1`, …): a paraphrased `title`, `count` (edits or rebuilds in the window, basis `about` from `ask`), `cadence`, `from` (what it starts from, in plain words), `iqPath` (`fabric` when the data behind it belongs in a semantic model, such as exports rebuilt into the same measures every week; `work` for a working file the person reads as themselves) and `patterns` when the person says which pattern it feeds. Never read cells, formulas or values.

## 7c. What the person looks up

Ask the person in chat (no tool call): "Which questions do you look up again and again, and where do you go for the answer?" Write up to 8 `signals.lookups.items` (`q1`, …) in their own nouns: `question`, `cadence`, and the IQ that would answer it (`fabric` for a figure in a report or a model, `foundry` for what a procedure or policy says, `work` for what a thread, meeting or file says, `web` for public information), with `basis: "told"`. Never search their history for it.

## 8. SharePoint content the person returns to

The sites, libraries, pages and news the person opens again and again are where their process and its trusted sources live. Find them in two passes: Copilot names them, then each site's own recent items confirm them.

| Call | Arguments |
|---|---|
| `ask` | "Which SharePoint sites, document libraries, pages or news and files did I open or review again and again in the last {N} days? For each: the site or library name, roughly how often, and what I use it for. No links and no file contents; leave out HR, benefits, travel, personal and Highly Confidential items." |
| `call_function` (once) | `functionUrl: "/sharepoint/find_site"`, `jsonBody: {"searchQuery": "{site name}", "siteKey": "{any site key}"}` resolves a site's address from its name, in memory. Get the first key from `fetch` `/me/drive?$select=webUrl` (the person's own OneDrive site: drop the last path segment) and `get_site_key` below |
| `call_function` (per site) | `functionUrl: "/sharepoint/get_site_key"`, `jsonBody: {"siteUrl": "{the site's address, no .aspx, no trailing slash}"}` |
| `call_function` (per site) | `functionUrl: "/sharepoint/get_recent_items"`, `jsonBody: {"siteKey": "{its key}", "apps": null, "fileExtensions": null}`: the items in **that site** the person opened, newest first, with `lastAccessDateTime` |

- Confirm up to six sites, the ones Copilot names and the sites where §6's process documents live. `get_recent_items` covers only the site its key names; count, in memory, the distinct items whose `lastAccessDateTime` falls in the window (`opened.count`, `unit: "documents"`, basis `exact`) and the libraries they sit in.
- `find_site` without a query returns sites that are popular in the tenant, not the person's own: use it only to resolve a name, never as evidence of use.
- Results carry `staticTeaser` (a passage of the file), `modifiedBy` and the owner: never read them into the brief or the chat. Keep site and library names; paraphrase file titles.
- Skip HR, benefits, travel and other personal portals, and anything labeled Highly Confidential; count what you skip.
- An empty result is not evidence of no use: item insights can be turned off for the organization, a group or a person. Microsoft Graph's `/me/insights/used` and `/me/drive/recent` are deprecated and stop returning data after November 2026; use them only if the functions above are unavailable, and say so in `run.notes`.

Write up to 16 `signals.content.items` (`r1`, …): `kind` (site, library, page, news, list, folder, document), `title` (the site, library or page name, or a paraphrased file title), `generic` (what it is in plain words: "the supplier quality team site"), `location` (the site or library it sits in), `level`, `opened` (`count`, `basis`, `unit`), `cadence`, `lastUsed` (year and month), `what` (what the person uses it for), `iqPath` (`foundry` for procedures and references agents would cite, `work` for working files and pages the person reads as themselves), the `documents` from §6 it holds and its `label`. Set `signals.content.source` (`item-insights` for the structured reads, `copilot` when only `ask` answered).

## 9. Power BI semantic models and whether Copilot can use them

Find the semantic models behind the reports the person uses, how each could help in their role, and whether Copilot can answer from it today. Read names and settings only: **never query a model's data.**

| Host | Find the models | Check them |
|---|---|---|
| GitHub Copilot CLI, VS Code, Claude Code with the Fabric IQ MCP server (`https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq`) | `ask`: "Which Power BI reports and semantic models did I view or use in the last {N} days, what do I use each for and roughly how often? Names only, no numbers from them." Then `DiscoverArtifacts` by each name (and by the report names in §6 and the BI systems in §7) | `GetSemanticModelSchema` (its tables and measures, and the AI instructions and verified answers its owner set up) and `GetReportMetadata` for the workspace |
| The same hosts without Fabric IQ MCP | The same `ask` | One `ask` per top model: "Can you find the {name} Power BI semantic model or a report on it, and say what it covers? Don't run a query or show numbers." |
| Hosts with the earlier Power BI Consumption MCP server (preview, `https://api.fabric.microsoft.com/v1/mcp/powerbi`) | The same `ask`; keep the report or model IDs from its links in memory only | `GetSemanticModelSchema` by that ID: its Copilot tooling metadata shows whether the model is prepared. It needs Build permission and its tenant setting; never its `ExecuteQuery` or `GenerateQuery` |
| Microsoft 365 Copilot, Copilot Cowork | Ask Copilot the same questions in plain language: it searches the Power BI content the person can view | The same question per model |
| None of these | Ask the person which reports they open each week | Ask whether Copilot answers from them |

Set each of the four checks to `yes`, `no` or `to-check`; **`to-check` whenever a read-only run cannot see it. Never guess.** A Power BI or Fabric MCP server that does not connect leaves its checks `to-check`: say so in `run.notes`.

| Check | `yes` when | `no` when |
|---|---|---|
| `chat`: Microsoft 365 Copilot Chat can answer from it | Copilot found the model or a report on it and described what it covers | Copilot said a policy or label keeps it out, or it is a dashboard, a paginated report or an app (not supported) |
| `powerBI`: Copilot in Power BI works on it | The person says the Copilot pane works on its reports, or its workspace is known to be on a capacity with Copilot | Its workspace is known to have no such capacity |
| `approved`: Approved for Copilot | The person or the owner says so | The person or the owner says it is not |
| `prepared`: Prep data for AI (AI data schema, AI instructions or verified answers) | `GetSemanticModelSchema` returns AI instructions or verified answers | `GetSemanticModelSchema` returns neither |

`discovery.py score` turns the four checks into `copilot.status`: **ready** (Copilot can answer and the model is approved or prepared), **needs-prep** (Copilot can answer, but the model is neither approved nor prepared), **not-available** (neither Copilot Chat nor Copilot in Power BI can use it) and **to-check** (anything not yet confirmed). Never copy AI instructions, verified answers, measure definitions or any value into the brief: record that they exist.

Write up to 12 `signals.semanticModels.items` (`b1`, …): `name` (as in Power BI), `generic` ("a supplier quality semantic model"), `workspace`, `reports` the person uses on it, `use` (`count`, `basis`, `what`), `access` (`view`, `build`, `write` or `unknown`), `endorsement`, `label`, the four `copilot` checks with a short `note`, `roleUse` (one line on how Copilot over this model could help in this role, in the person's own nouns) and the `systems` that feed it. Set `signals.semanticModels.source` (`fabric-iq`, `copilot` or `interview`). Skip models labeled Highly Confidential and HR, payroll or medical models; count them in `run.skipped.sensitive`. Count Fabric IQ and Power BI MCP calls in `run.calls.fabricIQ`.

## 9b. The team lens (only when a manager turned it on for this run)

Off by default. Run it only when the person leads a team and answered **Yes, with the team lens** on the consent card. Work themes only: the requests the team handles, the processes it runs and the tools it works in; never sentiment, performance or anything about one person.

| Call | Arguments |
|---|---|
| `ask` | "In my team's channels and the shared plans and trackers I can open, over the last {N} days, which requests, processes and tools come up again and again? For each: a short theme, whether it is a request, a process or a tool, how many different people raised it, where it shows up (team channel, shared plan, shared tracker) and up to six words that keep coming up. Leave out 1:1 meetings and chats, sentiment, performance, HR and personal matters, and never name anyone." |
| `ask` | "Which kinds of requests did people on my team send me again and again in the last {N} days, and how many different people sent each kind? Themes only: no names and no quotes longer than six words." |

Keep only the themes that at least 3 different people raised; count the others in `heldBack` and never write them. Write `signals.team`: `optIn: true`, `size` (how many people the manager leads), `basis: "about"`, `heldBack`, and up to 8 `themes` (`g1`, …) with `kind` (`request`, `process`, `tool`), a paraphrased `title`, `people`, `where` (`team-channel`, `shared-plan`, `shared-tracker`, `requests-to-you`), a `cue` (six words at most), a `detail` line, an `ask` the manager could put to the team, and `patterns` when the manager says which of their own patterns a theme meets.

## 10. Failures and gaps

| What happens | What you do |
|---|---|
| Not signed in, or consent or a scope is missing | Stop that source; tell the person exactly what failed; offer the interview |
| `Access denied for path` (tenant policy) | Record it in `run.skipped.unavailable`; do not retry or work around it |
| Busy or throttled, with a retry delay | Wait the full delay and retry once; otherwise record the gap |
| `null`, empty or an error without detail | Say what you called and that it returned nothing; never invent a cause |
| `ask` answers with names or long quotes | Keep the roles and themes only |

## 11. What to keep and what to drop

| Keep in the brief | Drop (memory only, never written) |
|---|---|
| Counts, cadences, themes in your own words, cue words (six at most) | Subjects, message text, snippets, teasers, attachments |
| Roles and teams | Names, addresses, phone numbers of anyone |
| Document kinds, paraphrased titles, site or library names, labels | Links, file names that identify a person, document text |
| System names and categories, status, evidence counts | Record IDs, customer or patient details, amounts tied to a person |
| Semantic model and workspace names, their four Copilot checks, a generic label | A model's data, measures, AI instructions and verified answers |
| Workbook purposes, how often they are rebuilt, what they start from | Cells, formulas and values |
| Team themes (team lens only): kinds, how many different people, where they show up | Who raised what, 1:1 meetings and chats, anything about one person's sentiment or performance |
| Skipped counts and unavailable sources | What a skipped item was about |

Model, workspace, site, library and file names are the organization's own: they stay in the brief and the report, which the person keeps private. Every semantic model and content item also carries a `generic` label; prompts, demos, guides and starter skills use that label, never the name.

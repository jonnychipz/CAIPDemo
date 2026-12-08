# Data, runtimes and rules (read only)

Reference file of the **microsoft-iq-account-positioning** skill. Read it before the first pull of a session.

The skill applies the Microsoft IQ propensity view to **one account**. It reads the same Power BI semantic models with the same queries,
and classifies the account with the same rules, as the `microsoft-iq-propensity-builder` skill. The code in `scripts/miq_lib/` and
`scripts/miq_build.py` is copied unchanged from that skill (provenance in section 7). `scripts/account.py` is the only new code: it
resolves the account, runs the account's steps, applies the rules, adds the seller's Work IQ context, and writes the brief.

## 1. What a pull reads

Everything is read with the signed-in person's own Power BI access. The pull never writes to a source.

| Step | Source (semantic model, workspace) | What it reads for the account |
|---|---|---|
| `resolve` | AzureBlueParadox (BICOE_Prod_BICore_Azure03), `DimCustomer` | The top parent (TPID), name, OU, ATU, territory and segment. A name search uses `CONTAINSSTRING` on `TPAccountName`; at most 60 candidates |
| `models` | All twelve sources below | Confirms each model live (id, name, workspace) and checks the tables and measures the pull needs. A changed schema stops the pull and names what is missing |
| `period` | AzureBlueParadox, `DimDate` | The last closed month (the Azure closure), the fiscal year and the 13-month window |
| `flags` | CAIP ACR & Pipeline (Business Precision) | Industry, vertical, segment, MACC and program flags |
| `acr` | CAIP ACR & Pipeline | 13 months of ACR: Fabric, Azure Databricks, Foundry Models, Foundry Tools, Azure AI Search, Web IQ, Grounding with Bing, GitHub Copilot |
| `pipeline` | CAIP ACR & Pipeline | The fiscal year's milestones: workload, status, commitment, stage, month and value; open means On Track, At Risk or Blocked |
| `cstudio` | Copilot Studio E2E Pipeline (BizApps Reporting) | Copilot Studio ACR by month, credit packs and messages |
| `cat` | Copilot Studio CAT (Power CAT Team) | Copilot Studio agents (published, custom, declarative) and messages over 28 days |
| `signals` | M365 Copilot (Modern Work & Security Reporting); Azure Data Insights (HelixFabric-Insights); MACC Finance | Copilot paid and eligible seats, penetration and wall to wall; Power BI monthly users and their year-on-year change; MACC status and end date |
| `fadopt` (soft) | AI Foundry Dashboard (Business Precision) | The four Foundry adoption pillars, agent tokens and the agent share of all Foundry tokens |
| `mwork` (soft) | M365 Copilot; MSXI_Remote_Work_GTM_FY27 (ABS LXP for Managed - Prod); MSXI_AIWFUsageAndExcellence (BICOE_Prod_BICore_AIBS) | Cowork credit users and credits, the Modern Work position (agent monthly users), SharePoint monthly active users |
| `pbicop` (soft) | Power BI 360 (Power BI) | Talk to your data users, and users hindered because Copilot in Power BI is switched off |
| `ghub` (soft) | GHCP and Dev Services Hub (Business Precision) | GitHub Copilot and Enterprise seats and active users |
| `programs` (optional, Copilot app) | MSX (Dynamics 365 Sales), FetchXML | Microsoft IQ sales program links for the TPID, and the MSX accounts under it |

A **soft** source that cannot be read (no access, or its schema changed) is recorded and shown as **not collected** in the brief. It is
never estimated, and the classification treats it as absent, exactly as the propensity pages do. The pull does not read attainment, the
account team, people or photos: one account's brief does not need them.

About 30 to 40 Power BI calls for one account. A pull resumes where it stopped: one run folder is one account and one snapshot, and the
answers are kept under `<run>/raw/` (the cache key is the query tag and the ids, so a changed query is asked again).

## 2. The Copilot app (local Python)

```
python "<skill>/scripts/account.py" resolve --run "<run>" --name "<account>"
python "<skill>/scripts/account.py" pull --run "<run>"
python "<skill>/scripts/account.py" programs --run "<run>"          (optional)
```

| Argument | Meaning |
|---|---|
| `--run` | The run folder. Keep it out of any folder that is shared or packaged: it holds Microsoft Confidential data |
| `--name`, `--tpid` | The account name as people say it, or its TPID. With `--tpid` the name search is skipped |
| `--auth` | `auto` (default: a token in the environment, then the Windows sign-in, then Azure CLI, then a browser sign-in), `wam`, `azcli`, `browser`, `device`, `token` |
| `--mode` | `mcp` (default: the Fabric Power BI MCP endpoint `https://api.fabric.microsoft.com/v1/mcp/powerbi`; Read access to each model is enough), `rest` (needs Build permission) or `exchange` |
| `--tenant` | Default: the Microsoft corporate tenant `72f988bf-86f1-41af-91ab-2d7cd011db47` |
| `--login-hint`, `--auth-timeout` | Pre-select the account in a browser sign-in; seconds to wait for a browser or device-code sign-in (default 600) |
| `--budget` | Seconds of work before the call pauses itself (default 3000); a rerun resumes |
| `--force <step> ...` | Rebuild steps from the answers already kept |
| `--ignore-schema` | Try a source even though its schema no longer lists something the pull needs |

**Sign-in.** On a Microsoft-joined Windows machine, the Windows sign-in (`--auth wam`) is silent. It needs `azure-identity-broker`:
`pip install azure-identity-broker`, or `pip install --target <folder> azure-identity-broker` and set `MIQ_PYDEPS=<folder>`. Azure CLI works
when it holds a corporate sign-in (`az login --tenant 72f988bf-86f1-41af-91ab-2d7cd011db47`), but it uses its current default account:
when that is another tenant (a demo tenant), prefer the Windows sign-in instead of switching the CLI default. `--auth browser` opens a
browser once and keeps an encrypted cache in `~/.miq-propensity/`. Browser and device sign-ins wait for a person.

**Exit codes.** 0 done; 3 paused (run the same command again); 4 stopped (tell the person what `why` says); 5 failed; 6 several accounts
match (`candidates` lists them: ask which one, then run `resolve --tpid <tpid>`).

## 3. Copilot Cowork

Load the `powerbi` and `tool-scripts` skills and the tools `RunScript`, `ExecuteQuery`, `GetSemanticModelSchema` and `CopyArtifact`. Copy
the script in a step of its own: `mkdir -p .aether/scripts && cp "<skill>/scripts/account.py" .aether/scripts/account.py`. Run it with
`timeout_seconds` 1200 and `{"lib": "<skill>/scripts", "run": "working/miq-accounts/<account>-<date>", "cmd": "resolve", "name": "<account>"}`,
then the same with `"cmd": "pull"`. On `paused`, call again with the same arguments; on `choose`, ask which account and pass `"tpid"`;
on `stopped`, tell the person `why`. The program read (`programs`) is Copilot app only: in Cowork the brief says it was not read. The
build, check and report commands are plain Python and run the same way in both hosts.

The Cowork pull shares every step with the propensity skill's Cowork pull, which has not had its own live run yet: on its first run,
compare its account, ACR and milestone figures with a Copilot app pull of the same account.

## 4. The rules (unchanged from the propensity view)

`scripts/miq_lib/rules.py` holds the thresholds and the logic. The brief shows each layer against its bars:

| Layer | Emerging | High |
|---|---|---|
| W, Work IQ: how your people work | 1,000 Copilot seats | 10,000 seats, or wall to wall |
| B, Fabric IQ: the state of the business | 1,000 Power BI users, or $50K Fabric or Databricks ACR | 10,000 users (or 1,000 at half the eligible seats), or $250K |
| K, Foundry IQ: institutional knowledge | $10K Azure AI Search, or the Tools & IQ pillar | $50K |
| X, Web IQ: the real world | $1K Web IQ and Grounding with Bing | $15K |
| A, Agent builders: who consumes the IQs | $50K Foundry builders, Copilot Studio in use, 5M agent tokens or a 1% agent share | $250K, Copilot Studio at scale, or 5M tokens with a 5% share |

ACR figures are the 12 closed months before the last closed month. The **archetype** is the first match, in this order: A Compound IQ
(three or more layers high), B IQ-ready (Work IQ and Fabric IQ high), C Work IQ-led, D Fabric IQ-led, E Foundry IQ-led, F Emerging (at
least one layer emerging), G Below threshold. The **tier** is the IQ depth (1: three or more layers high, to 5: nothing at the emerging
bar). The archetype also sets the **entry IQ**, the opener, the steps of the conversation, the starter scenarios and the discovery
questions (`assets/kit.json`, exported from the propensity skill's `miq_kit.js`). **Usage plays** open on the account's own numbers:
turn on talk to your data, Foundry IQ on SharePoint, Work IQ in use through Cowork, Foundry pillars to close, bring the IQs into GitHub.
**Commercial motions** run in the order they build on each other: Fabric Go Big, Foundry Go Big, AI Flex Plan, then Frontier Accelerate.
The **pipeline case** (protect, refresh, create or later) compares the open IQ pipeline with the IQ depth.

Archetypes direct effort. They are not a forecast or a measure of IQ adoption, and never a label to show a customer.

## 5. What one account changes

| Topic | The propensity view | One account |
|---|---|---|
| Choosing the account | A scope (an OU, a team) | A name resolves to one account when exactly one matches it, or when exactly one of the matches is Strategic or Major and starts with the name (the field means that one); two or more Strategic or Major matches always ask. The brief shows "Resolved from '<query>'; N other matches" and how to pick another with `--tpid` |
| Priority | A percentile within the page (60% the pull of the estate, 40% the gap in open IQ pipeline) | No percentile: one account has no peers. The brief shows the tier, each layer against its bars and the pipeline case. `build --peer-page <data.json>` shows the account's priority from a propensity page that holds it, labeled with that page's scope and date |
| Entry IQ of archetype F | The emerging layer with the highest percentile on the page | With `--peer-page` holding the account: the page's entry IQ, so the brief and the page agree. Without it: the emerging layer closest to its high bar (value against the high bar), and the brief's *Sources and method* says so |
| Fabric Go Big | The OU profile's list and the fit | The fit only; a program tag from MSX when `programs` ran |
| Program tags | From MSX for the whole scope | From MSX for the TPID (Copilot app), else not read |

Every other output is the propensity view's. Before release, every one of the 96 accounts of the propensity skill's synthetic fixture
was cut down to a one-account pull and classified alone: the rules input, archetype, tier, plays, usage plays, motions, Fabric Go Big
fit and pipeline case matched the page for all 96, and the entry IQ for every account that is not archetype F.

## 6. Troubleshooting

| What you see | What to do |
|---|---|
| `stopped`: no token | Not signed in to the corporate tenant: `pip install azure-identity-broker` and `--auth wam`, or `az login --tenant 72f988bf-86f1-41af-91ab-2d7cd011db47`, or `--auth browser` |
| `stopped`: WinError 10013 for login.microsoftonline.com or api.fabric.microsoft.com | The device's network client (Global Secure Access) is blocking Microsoft connections, often after a captive portal. Disconnect and reconnect to the network, complete the portal, then run again |
| `stopped`: the schema of a model changed | The source no longer has a table, column or measure the pull needs. Tell the person which; `--ignore-schema` tries anyway |
| `choose` (exit 6) | Several accounts match the name. Ask which one; never pick for the person |
| A usage value shows "not collected" | No Read access to that model, or its schema changed. The brief builds without it and says so. Retry one step with `pull --force <step>` |
| `stopped`: not in MSX Insights | The TPID is not visible to this person, or the name is spelled differently: try the top parent's legal name, or pass `--tpid` |

## 7. Provenance

Copied unchanged from `microsoft-iq-propensity-builder` (as attached on 30 Nov 2026); SHA-256 of each file:

| File | Bytes | SHA-256 |
|---|---|---|
| `scripts/miq_build.py` | 55,764 | `23530ad1446806dfe095baa5dad2b88b336e7350953f199903e6145d7253bb08` |
| `scripts/miq_lib/__init__.py` | 67 | `4e7590f33e736dff6238ded8a5d86c03cfd46cce8c1ae889f435c46deeb47733` |
| `scripts/miq_lib/allup.py` | 17,688 | `bbb4ff7e45be249527708030f4027db838b1aa5e7350cc9bd7f4500e7531a90a` |
| `scripts/miq_lib/local_tools.py` | 31,671 | `2bc713bdc65c27a0978c27bd2ebfd34ace9470dfd5e82d8491cc74358fcafdd5` |
| `scripts/miq_lib/pbi_util.py` | 18,954 | `e90d378fe33213dbe07931aed4cc2b009db0ba37c67539bb791e89141eebff2e` |
| `scripts/miq_lib/period.py` | 1,657 | `1d4cf15391a3ce6a35c9e81846fb8baf79f137e43f2fc3f120cfa84dcbb8cb2b` |
| `scripts/miq_lib/rules.py` | 12,823 | `5389e0b8659e403b78f9aa668722f84a6be424e7760cdef4937a8aef265c9d0f` |
| `scripts/miq_lib/signals_recipe.py` | 28,750 | `299d2b7ff9c8caf09c099ff2647a0cc749d59e83ec44409e4ed86823d7bf97c1` |
| `scripts/miq_lib/steps.py` | 54,665 | `d8d21be5dc58b571fc2447b9f04f991ddb4ac46907395d067ce1b9bd842f0ca3` |
| `scripts/miq_lib/team_recipe.py` | 35,655 | `eb41d4dc7e01c033eecb4832e4b0e2199cd3c2cb0fb0bcfc40c66c8938ce6365` |
| `scripts/miq_lib/usage.py` | 18,130 | `4754cddce63e16ddfdb9c8e7ba108859ce838c00eb68b5e74a568cc4ede5b34e` |

`assets/kit.json` is exported from the same skill's `assets/miq_kit.js`, `assets/app.js` (label tables), `assets/commercials.json`,
`assets/iq_map.json` and `assets/programs.json`; its `_provenance` key records the source and the export date. The export makes one
change, to the Web IQ wording: the brief never says what access Web IQ has and quotes no Web IQ performance figure, so the Web IQ
product keeps no release states and an empty `proof`, its `access` field holds the access check, and the Web IQ overlay and statuses
give it too ("Check the current access on the Web IQ page before you offer it."); `_provenance.edits` lists where. To refresh the skill
after the propensity skill changes, copy the files again, re-export the kit and rerun the parity check.

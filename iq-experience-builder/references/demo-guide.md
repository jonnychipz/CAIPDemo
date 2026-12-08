# The Demo Guide and the GUIDE Data Schema

Reference file of the **iq-experience-builder** skill. Read it in full before you write `guide.json` (Phase 5); `build_guide.py` checks the guide against it and against the demo. These sections are part of the skill's instructions, moved here word for word from SKILL.md; everything marked mandatory stays mandatory, and SKILL.md's rules apply to all of it.

## Contents

- Demo Guide
  - GUIDE Data Schema
  - Script Quality Gate

---

## Demo Guide

A separate, self-contained HTML file for the presenter and everyone preparing the session. It can be shared with colleagues who prepare or co-present. `build_guide.py` writes it from `guide.json` and `demo.json`, so agent names, record IDs, control labels and numbers always match the demo.

| Part | Section | What it holds | Where it comes from |
|---|---|---|---|
| | **Cover** | Title, promise, audience, length, date and four at-a-glance tiles (problem, agents, human decision, value) | `guide.json` + demo |
| Understand | **1 Background** | Executive summary, situation, problem, why now, the idea, the use cases considered, the cast, the kinds of context in this scenario, what the demo is and is not, what a pilot would prove | `background` |
| Understand | **2 Value and ROI** | Levers, an editable assumptions table, scenario rates, results, how it is calculated, what moves the number, pilot measures | demo `impact.value` |
| Understand | **3 Before and after with agents** | The lanes, the difference at a glance, what changes for people, what stays human, guardrails | demo `impact.beforeAfter` |
| Understand | **4 How it is built and governed** | The picture layer by layer (agents, toolboxes, context, trust controls, Agent 365), how a request flows, how the agents work together, Fabric IQ with the value people have today in Microsoft 365 Copilot, Foundry IQ from traditional RAG to agentic retrieval with How the query is built (three questions, the MCP source marked), agent details with runtime choices and the Foundry Dev Pack, the Agent Optimizer, Microsoft 365 Copilot (the data question answered by Copilot, then the agents), the guardrail moment, from demo to pilot | demo |
| Understand | **5 Architecture at a glance** | The same picture as How it works, drawn for the page: where people meet the agents (working screen, Copilot, Teams, website, voice) → the agents by step with runtime, framework and model → the two toolboxes → the IQs and their sources → the trust controls, with Agent 365 alongside. **Play the handoffs** steps through the agent flow | demo |
| Present | **6 Walkthrough script** | Run of show, before you start, opening, scenes (Say, Do, You will see, Why it matters, Pause, If something differs, Transition), a 5 minute path, close, questions you may get | `script` |
| Follow through | **7 Agent blueprint and next steps** | An editable blueprint of the agents and the data they use, with a live diagram. Each agent starts collapsed (name, step, runtime, model, IQs, toolboxes, approval); **Edit** opens its job, step, runtime, framework, model, IQs, toolboxes, tools and starter prompt. The **Foundry Toolboxes** are editable too: add Microsoft IQ, MCP servers, Azure Databricks Genie, agent-to-agent (A2A) connections, OpenAPI tools, built-in tools or your own, rename them, mark approvals, add or remove toolboxes. At-a-glance numbers, notes and architecture recommendations follow every change. **Save blueprint** downloads one standalone HTML file, the initial agent blueprint: the edits plus the broader context (the problem and the idea, the architecture, the agents with copyable starter prompts, the toolboxes, the data, the value and before and after, the recommendations, trust and governance, the next steps and the Learn links), printable and reopenable from **More › Open a saved blueprint**. Also **Copy blueprint** (Markdown), **Copy image** and, under **More**, **Copy as JSON**, **Save image** and **Reset to the demo**. When `guide.json` carries `starterSkills`, editable **Starter skills** follow the blueprint (see below). Then the decision, the path (workshop, prototype, pilot), what each team does next, a copy-ready follow-up note and resources with Microsoft Learn links. Dates, names and open questions appear only where `after` gives them; otherwise the wording is finished and neutral, never an *[Add …]* placeholder | `after`, `brief`, `starterSkills` + demo |
| Follow through | **8 Build and deploy these agents yourself** | How the organization's own team builds this design in its Azure subscription with the Foundry Agentic Loop plugin for GitHub Copilot and the Foundry Dev Pack: what you need, nine steps (install the plugin, get the tools, open the agentic loop, choose Rapid or spec-driven development, paste the prompt, review and approve, test, publish and connect, improve and clean up), the two ways to build compared, what gets built for each agent, the two prompts written from the demo's agents (collapsed, each with Copy), costs and clean up, and links | demo `iqx.agenticLoop` (the builder writes the prompts) |
| Follow through | **9 Pilot readiness** | Process and data owners, the smallest sufficient team, permissions, the human approval, evaluation criteria and the pilot measures | demo |
| Follow through | **10 Learning plan** | One section for learning, led by an action bar: **Export the learning plan** (a standalone, print-friendly HTML file titled *Learning plan · organization · use case*, in the guide's brand colors and with no scripts: a short intro, the topics in the order of the demo's How it works tabs, each with a one-line *why it matters* and the selected resources with kind badges and links, then learning paths by role, the Microsoft IQ Series with labs and community, the certifications and a 90-day plan), **Copy** and **Email** of the same plan, with live counts. Below it, every asset: the Microsoft Learn library (every resource behind the demo as topic cards, all selected; search, select or clear per topic or page; the selection feeds the plan and is kept on the device), learning paths by role, the Microsoft IQ Series (episodes, notebooks and deployment templates) with the hands-on labs and community, the role-based certifications and a 90-day plan alongside the pilot | standard text + demo |
| Follow through | **A Glossary** and **B Sources** | Standard terms, each with a "Learn more on Microsoft Learn" link where one exists, plus the scenario's own; every public source with its address and retrieval time | `glossary`, `sources` |

Section numbers are computed, so the navigation, the section headers and every "Section N" in the text always agree: Section 8 exists when the Agentic Loop prompts do (always, unless the build prompts could not be written), and when it is missing, pilot readiness and the learning plan move up one.

**Email** in the header opens a composer that leads with the learning plan, selected: Microsoft Learn by topic (topic cards with counts; select or clear a whole topic or single pages, shared with the library), then the paths by role, the IQ Series, the certifications and the 90-day plan. Every other section of the guide waits, unselected, in a collapsed **More from this guide** group. A long email is copied in full to the clipboard and the mail app opens with a short note that says so; **Copy for email** and **Download HTML** carry the full version (Download HTML of the plan alone is the same file as Export).

The blueprint saves in the reader's browser and never sends anything anywhere. **Copy image** puts a picture of the diagram on the clipboard where the browser allows it, and otherwise downloads it. The walkthrough script (Section 6) opens with **The experiences in this demo**: one card per experience chosen, with its reason (`experiences.why`), its key and the one that opens first.

### GUIDE Data Schema

`assets/example-guide.json` is a complete, checked instance. Text fields accept `**bold**` and `[text](https://address)`.

```javascript
const GUIDE = {
  meta: { date, demoFile, industry, minutes,                              // minutes = the sum of the scene minutes
          audience: { primary, secondary: [], goal },
          research: "public" | "context-only" | "fictional", researchNote },
  cover: { promise, title },                                              // promise: one line, the outcome the audience will see; title (optional): a short cover title.
                                                                          // Without it the cover uses the use case, or the app name with the use case under it when the use case runs past 72 characters
  background: { summary: [ 5 lines ],                                     // organization and process; audience and goal; use case and agents;
                                                                          // the lead IQ and why; the decision the session asks for
                situation,
                problem: { quote, said, short, feels: [], costs },        // quote: the problem stated plainly, in the audience's vocabulary.
                                                                          // Write it in the third person. Set said: true only when these
                                                                          // are the user's own words; never invent a quotation
                options: [ { name, why, evidence, chosen } ],             // the use cases considered, with the one built marked
                whyNow: [ { text, source: "you-told-us" | "public" | "assumption", cite: { title, url, retrieved } } ],
                idea, leadIQ: { iq, why },
                context: { work, fabric, foundry, web },                  // one line for each IQ the demo uses
                is, isNot, pilotProves: [] },
  script: { opening,                                                      // 30 to 60 seconds, tied to the audience and the goal
            scenes: [ { title, minutes, short,                            // short: true keeps the scene in the 5 minute path
                        say: [], do: [], see, why, pause, recover, transition } ],     // at least 8 scenes
            close: { ask, question, followup } },
  after: { decision, owner, takeaways: [ 3 ], teams: [ { team, next, by } ], faq: [ { q, a } ],   // decision: one full sentence, reused inside
                                                                          // other sentences; teams and faq optional
           greeting, nextDate, questions: [], signoff, decideBy,          // optional, all shown only when given: the follow-up note's greeting name,
           when: { workshop, prototype, pilot } },                        // proposed date, open questions and sign-off; the decide-by date; the dates
                                                                          // under the path; teams[].by adds a By when column. Without them the guide
                                                                          // uses finished, neutral wording and never shows an [Add …] placeholder
  brief: { what, who: { primary, secondary, systems }, inputs: [], outputs: [],   // feeds the agent blueprint in Section 7
           decisions: { [agentId]: "what it decides or produces" },       // printed after the agent's role, so do not repeat the role
           prompts: { [agentId]: "starter prompt" },                      // optional; the builder writes one per agent when left out
           pains: [], goals: [], outcomes: [], risks: [] },
  glossary: [ { term, def } ],                                            // the scenario's own terms
  sources: [ { title, url, retrieved, usedFor } ],                        // public sources used in research; never invent one
  starterSkills: [ { name, title, description, when: [], steps: [], output, guardrails: [],   // optional: 1 to 8 starter skills from the use-case discovery,
                     where: "copilot-chat" | "cowork" | "plugin", stage, useCase,         // in plain words (scaffold.py --brief writes them); leave the
                     uses: { iq: [], data: [], knowledge: [], systems: [] } } ]           // field out when there are none. See Starter skills below
};
```

**Starter skills** (optional). When `guide.json` carries `starterSkills`, Section 7 shows them after the agent blueprint: one card per skill with its title, name, where to start it and description, collapsed details (when to use it, steps, what it uses, what it gives you, guardrails), and **Edit**, **Copy SKILL.md**, **Download SKILL.md** and **Reset**; above them, **Copy all (JSON)** and **Reset all edits**. Each SKILL.md is written with the discovery skill's template, and edits stay on the device. `build_guide.py` stops on a skill that cannot be uploaded: `name` in lowercase letters, digits and single hyphens, 64 characters at most and unique; `title` 1 to 60 characters; `description` 1 to 1,000; `when` 1 to 6 items of up to 80; `steps` 2 to 8 of up to 200; `output` 1 to 200; `guardrails` at most 4 of up to 120; `where` one of `copilot-chat`, `cowork` or `plugin`; `uses` lists of text, with `uses.iq` from `work`, `fabric`, `foundry`, `web`, `connector` and `plugin`. Without the field, the guide is exactly as before.

### Script Quality Gate

The script must let someone run the demo without reading the screen first.

- Open with 30 to 60 seconds tied to the audience's role and the session goal.
- **Do steps use the exact on-screen labels in bold**: the launch control, the record ID, the approve label, **See the impact**, **How it works**, **Play the request**, **Play the handoffs**, **Ask the question**, **Run the retrieval**, **Run optimization**, **Promote winner**, **Open in Microsoft Copilot**, the first chat prompt and both Copilot follow-ups, and for each experience its switcher label (**Customer website**, **Teams channel**, **Voice agent**) and main controls. The builder checks them against the demo and warns, naming the scene, when a bold word is not a label on screen; fix the wording or the label (it never strips the bold).
- Script only the experiences in this demo (`experiences.include`), in their tab order; never a scene for one that was left out.
- Script the Copilot data question as its own scene: no agent, the person's own access, the label on the conversation and on the semantic model, and the jump to agents. Say plainly where Work IQ is in scope (Copilot, Teams) and where it is not (website, voice for customers).
- Script the voice scene with one Say line, before the call starts, that the room will hear a synthetic preview voice from the browser and that the live agent's HD voice (name it) sounds far more natural. The builder adds an **About the voice** note to that scene and warns when no Say, Do or Pause line says so.
- Say the agents' work time out loud ("about 14 minutes of work, shown as a time-lapse") and set the pace before a long run.
- Name each agent as it runs, its job in plain words, the context it used and its handoff.
- Pause on the Work IQ aha and the Web IQ beat. Give the safety check one line and a pause: "A safety check just did its job."
- Script the decision and its visible result, and what to do if someone in the room wants to choose differently.
- Read the Impact view with the computed figures, always saying "estimate" and pointing to the assumptions.
- Keep How it works to about a minute per tab. For executives, play only a few steps of each.
- Give a recovery line for every critical interaction (the presenter key that reopens the window, **Skip replay**, **R** to reset).
- End with the measure that matters, the closing ask and one question for the room.
- Mark four to six scenes `short: true` so the 5 minute path stays near five minutes.

## Generated for you from the demo (no guide fields needed)

- **Coach each experience** (in the walkthrough script): one card per experience in the demo, with how to open it, what to show, what to say, the point to land and what to watch for.
- **Section 8, Build and deploy these agents yourself:** the Agentic Loop steps, the two ways to build, what gets built for each agent and the Rapid and spec-driven prompts written from the demo's agents (the same text as the demo's **Get started** section). It is the organization's own build path: no IQ Accelerator, industry-pack steps or Microsoft-internal engagement positioning.
- **Section 9, Pilot readiness:** process/data owners, smallest sufficient team, permissions, human approval and evaluation criteria.
- **Section 10, Learning plan:** the action bar (Export the learning plan, Copy, Email), the Microsoft Learn library by topic, learning paths by role, the IQ Series with labs and community, the certifications and the 90-day plan. It replaces the former Skilling and certifications section; nothing in it repeats elsewhere in the guide.
- Nothing in the guide is labeled What's new.

"""Validate the guide data and render the Demo Guide: one self-contained HTML file for the presenter.
Usage: python3 build_guide.py guide.json demo.json out.html      (add --check to validate without writing)
Reads the same demo.json as the demo, so names, labels and numbers always match. Needs Python 3 only."""
import json, sys, os, re, html, math
sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
from experience_contract import agent_instructions, validate_experience, relabel, FABRIC_ONE, leftover_terms, guide_copy_findings
from guide_kit import foundry_evolution, query_examples, value_today, runtimes, learn_library, mail_button, mail_config, plan_bar, plan_config, demo_labels, KIT_CSS, KIT_JS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_demo import validate as validate_demo, value_of, lane_totals, money, SCENARIOS, fill_iqx, half_up

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
IQN = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ"}
IQC = {"work": "#0078D4", "fabric": "#1FB89A", "foundry": "#7B5CD6", "web": "#F2A900"}
IQT = {"work": "How your people work", "fabric": "How your business runs", "foundry": "What your organization knows", "web": "What is happening in the world"}
RTN = {"hosted": "Hosted agent", "prompt": "Prompt agent", "copilot-studio": "Copilot Studio agent"}
STG = {"investigates": "Investigates", "alternatives": "Develops alternatives", "coordinates": "Coordinates", "executes": "Executes approved work", "monitors": "Monitors"}
MDL = {"OpenAI": "OpenAI", "Anthropic": "Anthropic", "MAI": "Microsoft MAI"}
SRC_CHIP = {"you-told-us": ("You told us", "ok"), "benchmark": ("Public benchmark", "pub"), "assumption": ("Assumption: replace with your number", "as"),
            "not-provided": ("Not provided: add your estimate", "np"), "public": ("Public source", "pub")}
CLOSING = "Capabilities and availability vary by region and licensing; confirm details with your Microsoft contact."
CREDIT = '<footer class="credit" role="contentinfo"><span class="credit-mark" aria-hidden="true">✦</span><span class="credit-note">Simulated experience with illustrative data</span></footer>'

LEARN = [
    ("Microsoft IQ: the latest announcements", [("Introducing the new Microsoft IQ (Azure blog, 17 Nov 2026)", "https://azure.microsoft.com/en-us/blog/introducing-the-new-microsoft-iq-putting-your-organizations-intelligence-to-work-in-every-agent/"), ("Continuous improvement comes to Microsoft Foundry", "https://azure.microsoft.com/en-us/blog/continuous-improvement-comes-to-microsoft-foundry/"), ("Foundry IQ: knowledge graphs, engineered for agents", "https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/foundry-iq-introducing-knowledge-graphs-engineered-for-agents/4572683"), ("Microsoft Web IQ overview", "https://learn.microsoft.com/en-us/web-iq/overview"), ("Web IQ is now broadly available (Bing blog)", "https://blogs.bing.com/webiq/2026/11/web-iq-is-now-broadly-available-build-better-agents-that-keep-up-with-the-world/"), ("Filter Web IQ results with Scopes", "https://learn.microsoft.com/en-us/web-iq/guides/create-scopes"), ("Use the Microsoft Web IQ MCP server", "https://learn.microsoft.com/en-us/web-iq/integrations/mcp"), ("Microsoft Work IQ API overview", "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/api-overview"), ("Microsoft IQ next steps: labs and session repositories", "https://microsoft.github.io/ignite26-next-steps/microsoft-iq/"), ("Get started with the Fabric IQ MCP server", "https://learn.microsoft.com/en-us/fabric/iq/connectors/fabric-iq-mcp"), ("Power BI MCP servers overview", "https://learn.microsoft.com/en-us/power-bi/developer/mcp/mcp-servers-overview"), ("Unify data with OneLake shortcuts and mirroring", "https://learn.microsoft.com/en-us/fabric/onelake/unify-data"), ("What is a knowledge source? (Foundry IQ)", "https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-overview"), ("Knowledge graph features overview (Foundry IQ)", "https://learn.microsoft.com/en-us/azure/search/knowledge-graph-features-overview"), ("Rubric evaluators in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators")]),
    ("Microsoft IQ", [("Microsoft IQ documentation", "https://learn.microsoft.com/en-us/microsoft-iq/"), ("Microsoft IQ overview", "https://www.microsoft.com/en-us/ai/microsoft-iq"),
                      ("Announcing Microsoft Web IQ", "https://blogs.bing.com/webiq/2026/6/announcing-microsoft-web-iq/")]),
    ("Fabric IQ and Foundry IQ", [("Generate a Fabric IQ ontology from semantic models", "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models"),
                                  ("What is Foundry IQ", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq"),
                                  ("Connect a Foundry IQ knowledge base to an agent", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect"),
                                  ("Ground a Foundry IQ agent in a Fabric IQ ontology", "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-create-agent-foundry-iq"),
                                  ("Set the retrieval reasoning effort", "https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-set-retrieval-reasoning-effort")]),
    ("Agents, toolboxes and models", [("What is Microsoft Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/overview"),
                                      ("Hosted agents in Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents"),
                                      ("Host Microsoft Agent Framework agents in Foundry", "https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent"),
                                      ("Host LangGraph agents in Foundry", "https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/langchain-hosted-agents"),
                                      ("Toolbox in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview"),
                                      ("Agent optimizer in Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview"),
                                      ("Agent optimizer cost and token usage", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-costs"),
                                      ("Foundry Models", "https://learn.microsoft.com/en-us/azure/foundry/concepts/foundry-models-overview"),
                                      ("Microsoft Foundry samples on GitHub", "https://github.com/microsoft-foundry/foundry-samples")]),
    ("Identity, safety and governance", [("Agent identity in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-identity"),
                                         ("Microsoft Entra Agent ID", "https://learn.microsoft.com/en-us/entra/agent-id/"),
                                         ("Guardrails and controls in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview"),
                                         ("Microsoft Purview for Microsoft Foundry", "https://learn.microsoft.com/en-us/purview/ai-azure-foundry"),
                                         ("Foundry Control Plane", "https://azure.microsoft.com/en-us/products/ai-foundry/control-plane"),
                                         ("Microsoft Agent 365 overview", "https://learn.microsoft.com/en-us/microsoft-agent-365/overview")]),
]
TRUST = [
    ("identity", "Identity and access", "Every agent has its own ID and only the access it needs.", ["Microsoft Entra Agent ID for each agent", "Least-privilege access, granted per tool", "Acts for the signed-in person when it reads work content"], "Security and identity team"),
    ("data", "Data protection", "Agents see only what people may see, and labels stay with the data.", ["Permission-aware retrieval in every IQ", "Microsoft Purview sensitivity labels and data policies", "Row-level security on business data"], "Data and compliance team"),
    ("safety", "Safety and threat protection", "Every step is checked before an agent acts.", ["Guardrails on prompts, tool calls, tool responses and answers", "Checks for instructions hidden in documents, emails and web pages", "Threat signals in Microsoft Defender"], "AI platform team, with security operations"),
    ("oversight", "Oversight and governance", "People decide, and every step can be traced.", ["Approval before any record changes", "Tracing, evaluations and the Agent Optimizer in Foundry", "Microsoft Agent 365 across every agent"], "Business owner, with the platform team"),
]
GLOSSARY = [
    ("Agents and context", [
        ("Agent", "Software that can take steps toward a goal, using tools and context, within limits people set."),
        ("Multi-agent", "Several agents with distinct jobs that hand work to each other, like a team of specialists."),
        ("Grounding", "Basing an answer on specific sources that can be retrieved (data, documents, conversations or public pages) instead of general knowledge."),
        ("Citation", "The link from a finding to the record, passage, message or public source it came from."),
        ("Human in the loop", "A person reviews, then approves, revises or rejects, before an action that matters happens."),
        ("Microsoft IQ", "The enterprise intelligence layer of the Microsoft stack: a shared, current understanding of the organization that Copilot and every agent can use."),
        ("Work IQ", "How your people work. Context on people, collaboration and workflows, within each person's permissions."),
        ("Fabric IQ", "How your business runs. Business entities, relationships, metrics and rules, defined once and reused."),
        ("Foundry IQ", "What your organization knows. Policies, procedures and other authoritative documents, retrieved with citations."),
        ("Web IQ", "What is happening in the world. Fresh public information, returned with its source and the time it was retrieved."),
    ]),
    ("Platform and controls", [
        ("Microsoft Foundry Agent Service", "A managed service to build, run and scale agents, with identity, access control, guardrails, tracing and evaluations built in."),
        ("Prompt agent", "An agent defined as configuration: instructions, a model and tools. Foundry runs it with no code to manage."),
        ("Hosted agent", "The organization's own agent code, in the framework its developers choose, run by Foundry with an endpoint, an identity, scaling and observability."),
        ("Harness or framework", "The software a hosted agent is written with, for example Microsoft Agent Framework or LangGraph, or the team's own code."),
        ("Foundry Toolbox", "A curated set of tools defined once and reached through a single endpoint. It signs in to each tool for the agent, checks tool inputs and outputs, and records activity."),
        ("Semantic model", "The shared business definitions behind Power BI reports: tables, relationships and measures that people already trust."),
        ("Ontology", "A map of the business in business terms: the things that matter, how they relate, how they are measured and which rules apply. Fabric IQ can generate one from semantic models."),
        ("Knowledge base", "In Foundry IQ, one shared collection of knowledge sources that many agents can query and cite."),
        ("Agentic retrieval", "Retrieval that plans a question into focused searches, runs them across sources as the person asking, and returns cited results."),
        ("Traditional RAG", "Retrieval-augmented generation in its common form: documents are copied into one index, a single search runs for everyone, and the model answers from the top results. A pattern, not a product."),
        ("Agent Optimizer", "A Foundry capability that evaluates an agent against test cases, tries alternative instructions, tools or models, and shows quality against cost so a team can promote the better version."),
        ("MCP (Model Context Protocol)", "An open standard that lets agents discover and call tools and data sources in the same way."),
        ("Agent-to-agent", "A standard way for one agent to call another and hand work over."),
        ("Microsoft Entra Agent ID", "An identity for each agent, so it gets only the access it needs and its actions can be traced."),
        ("Guardrail", "A check on what goes into and comes out of a model or a tool call, applied before an agent acts."),
        ("Prompt attack (direct and indirect)", "An attempt to make an agent ignore its instructions. A direct attack comes from the person typing. An indirect attack hides an instruction in content the agent reads, such as an email, a document or a web page."),
        ("Microsoft Purview", "Data security and compliance for the organization's data, including sensitivity labels that stay with the data when agents use it."),
        ("Microsoft Agent 365", "One place to observe, govern and secure agents across the organization."),
    ]),
]
FAQ = [
    ("Is this our real data?", "No. It is synthetic data shaped like ours. A pilot would connect to our systems with our permissions."),
    ("How is this different from a public chatbot?", "Same kind of models. The difference is our context: our data, our policies, the conversations our teams already had and fresh public information, used within our permissions, with a person approving."),
    ("Can the agents act without us?", "Only within what we allow. In this design {persona} approves before anything changes, and the approval is part of the tool itself."),
    ("How do we keep agents safe when they read emails, documents or web pages?", "Guardrails check what goes into and comes out of every tool call. The demo shows one stopping an instruction hidden in outside content."),
    ("Whose access do the agents use?", "Each agent has its own ID with only the access it needs. When it reads someone's work, it sees only what that person can see."),
    ("Do we rebuild integrations for every agent?", "No. Secure access to each tool is set up once in a toolbox and reused by every agent."),
    ("Are we tied to one model or one framework?", "No. Each agent uses the model that fits its job, and developers can bring the framework they prefer for hosted agents. The identity, toolboxes, context and governance stay the same."),
    ("Copilot Studio or Microsoft Foundry?", "Both. Developers build agents and their tools in Microsoft Foundry, business teams build and own their agents in Copilot Studio, and they work in the same flow. People use them in Microsoft Copilot and Teams."),
    ("How would we know an agent is good enough before it scales?", "The Agent Optimizer scores each version on the same test cases and shows quality against relative cost before anything is promoted."),
    ("How would we govern many agents?", "With one place to observe, govern and secure every agent: who owns it, what it can reach and what it did."),
    ("What would it cost, and is it available to us?", "That depends on scope, usage and region. We would confirm both while planning a pilot with our Microsoft team."),
]
SIGNALS = [
    ("We have a lot of data but cannot act on it.", "Fabric IQ", "The semantic models people already trust become meaning every agent can use."),
    ("Our knowledge is trapped in documents.", "Foundry IQ", "One knowledge base, many sources, every answer cited and trimmed to the person asking."),
    ("Context gets lost between teams.", "Work IQ", "The thread, the meeting and the commitment that no system recorded."),
    ("We are the last to know when a rule, a partner or a market changes.", "Web IQ", "A cited public passage updates the recommendation the day it lands."),
    ("Our agents give generic or conflicting answers.", "Microsoft IQ as a whole", "Shared, governed context that every agent reuses."),
    ("We need to build our own agents.", "Microsoft Foundry Agent Service", "Prompt and hosted agents, model choice, toolboxes, evaluation and optimization."),
    ("Our business teams want to build too.", "Copilot Studio agents in the same team", "Makers build and own their agent in Copilot Studio, in the same flow as the Foundry agents."),
    ("How do we govern hundreds of agents?", "Microsoft Agent 365", "One place to observe, govern and secure every agent."),
    ("AI costs are climbing.", "Agent Optimizer", "Quality against cost, measured before an agent scales."),
]

def md(s):
    """Tiny inline markdown: **bold**, `code`, [text](https://url) and bare https links. Everything else is escaped."""
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', s)
    return s
def ul(items, cls=""): return (f'<ul class="{cls}">' if cls else "<ul>") + "".join(f"<li>{md(i)}</li>" for i in items) + "</ul>" if items else ""
def chip(k): return f'<span class="iq" style="--c:{IQC[k]}"><i></i>{IQN[k]}</span>'
def src_chip(kind): t, c = SRC_CHIP.get(kind, (kind, "as")); return f'<span class="src {c}">{E(t)}</span>'
def link(u): return f'<a href="{E(u)}" target="_blank" rel="noopener noreferrer">{E(u)}</a>'
def initials(n): return "".join(w[0] for w in re.split(r"\s+", n) if w and w[0].isalnum())[:2].upper()
def r_half_up(x): return math.floor(x + 0.5)
def dur(m):
    if m >= 2880: return f"{r_half_up(m / 144) / 10:g} days"
    if m >= 90: return f"{r_half_up(m / 6) / 10:g} hours"
    return f"{r_half_up(m):g} min"
def fw(a): return a.get("framework") or "Agent Framework" if a["runtime"] == "hosted" else ("Configured in Foundry" if a["runtime"] == "prompt" else "Copilot Studio")
def table(head, rows, cls=""): return f'<div class="tw"><table class="t {cls}"><thead><tr>' + "".join(f"<th>{E(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>"
def sec(i, num, part, title, lead, body): return f'<section id="{i}" class="sec"><div class="sh"><span class="num">{E(num)}</span><div><p class="eye">{E(part)}</p><h2>{E(title)}</h2></div></div><p class="lead">{md(lead)}</p>{body}</section>'
def h3(t): return f"<h3>{E(t)}</h3>"
def first_name(n):
    """First name for a greeting. A title stays with the family name ("Dr. Rao")."""
    w = str(n or "").split()
    if len(w) > 1 and re.match(r"(?i)^(dr|mr|mrs|ms|mx|prof)\.?$", w[0]): return w[0] + " " + w[-1]
    return w[0] if w else ""
def sentence(t):
    """A field that is dropped into running text: one sentence that ends with a full stop."""
    t = str(t or "").strip()
    return t if not t or t[-1] in ".?!" else t + "."
def no_article(t): return re.sub(r"(?i)^(the|a|an)\s+", "", str(t or "").strip())
def no_stop(t): return str(t or "").strip().rstrip(".")

def known_labels(D):
    return demo_labels(D)

def validate(G, D):
    errs, warns = [], []
    for k in ("meta", "cover", "background", "script", "after", "brief"):
        if k not in G: errs.append(f"missing top-level key: {k}")
    if errs: return errs, warns
    M, B, P, S, A = G["meta"], G["background"], (G.get("prepare") or {}), G["script"], G["after"]
    se, sw = starter_skill_findings(G); errs += se; warns += sw
    for k in ("date", "demoFile", "minutes"):
        if not M.get(k): errs.append(f"meta.{k} required")
    if not (M.get("audience") or {}).get("primary"): errs.append("meta.audience.primary required (the target audience is always asked)")
    if not (M.get("audience") or {}).get("goal"): errs.append("meta.audience.goal required (what the audience should decide or believe)")
    if not G["cover"].get("promise"): errs.append("cover.promise required")
    for k in ("situation", "idea"):
        if not B.get(k): errs.append(f"background.{k} required")
    pq = B.get("problem") or {}
    if not pq.get("quote"): errs.append("background.problem.quote required (the problem, stated plainly in the audience's vocabulary)")
    elif not pq.get("said") and re.search(r"(?i)\b(we|our|us)\b", pq["quote"]) and M.get("research") != "fictional": warns.append("background.problem.quote reads like a quotation from the organization. Write it in the third person, or set problem.said: true when these are the user's own words")
    if len(B.get("summary", [])) != 5: warns.append("background.summary: five lines (organization and process; audience and goal; use case and agents; lead IQ and why; the decision asked for)")
    for i, w in enumerate(B.get("whyNow", [])):
        if w.get("source") == "public" and not ((w.get("cite") or {}).get("url", "").startswith("https://") and (w.get("cite") or {}).get("retrieved")): errs.append(f"background.whyNow[{i}]: a public source needs cite.title, cite.url (https) and cite.retrieved")
    used = {f["iq"] for a in D["scenario"]["agents"] for f in a["findings"]}
    for k in used:
        if not (B.get("context") or {}).get(k): errs.append(f"background.context.{k} required (what {IQN[k]} contributes in this case)")
    sc = S.get("scenes", [])
    if len(sc) < 8: errs.append(f"script.scenes: {len(sc)} (expected at least 8)")
    for i, s in enumerate(sc):
        for k in ("title", "see", "why"):
            if not s.get(k): errs.append(f"script.scenes[{i}].{k} required")
        if not s.get("say") or not s.get("do"): errs.append(f"script.scenes[{i}]: needs say lines and do steps")
        if not isinstance(s.get("minutes"), (int, float)) or s["minutes"] <= 0: errs.append(f"script.scenes[{i}].minutes must be a positive number")
    if errs: return errs, warns
    total = sum(s["minutes"] for s in sc)
    if abs(total - M["minutes"]) > 0.01: errs.append(f"script: scene minutes add to {total:g} but meta.minutes is {M['minutes']:g}")
    do_text = " ".join(" ".join(s["do"]) for s in sc); all_text = do_text + " " + " ".join(" ".join(s["say"]) for s in sc)
    voice_lines = " ".join(" ".join(list(s.get("say") or []) + list(s.get("do") or []) + ([s["pause"]] if isinstance(s.get("pause"), str) else list(s.get("pause") or []))) for s in sc)
    if xp_on(D, "voice") and "synthetic" not in voice_lines.lower(): warns.append("script: a Say, Do or Pause line of the voice scene should say the call plays a synthetic preview voice from the browser and that the live agent's HD voice sounds far more natural")
    sn = D["scenario"]; approve = [o["label"] for o in sn["hitl"]["options"] if o["id"] == "approve"]
    for lab in [sn["launchLabel"], sn["recordId"]] + approve + ["See the impact", "How it works", "Play the request"] + (["Send to Agent Optimizer"] if D.get("iqx", {}).get("loop") else []) + (["Open in Microsoft Copilot"] if xp_on(D, "copilot") else []) + [{"website": "Open the customer website", "teams": "Open the Teams channel", "voice": "Start the voice agent"}[k] for k in xp_list(D) if k in ("website", "teams", "voice")][:1 if not xp_on(D, "copilot") else 0]:
        if lab not in do_text: errs.append(f"script: no Do step names the control or record '{lab}' exactly as it appears on screen")
    for lab in ["Play the handoffs", "Ask the question", "Run the retrieval", "Promote", D["chat"]["prompts"][0]["q"]] + [t["user"] for t in (D.get("m365") or {}).get("turns", [])[1:3]]:
        if lab not in do_text: warns.append(f"script: no Do step names '{lab}'")
    for a in sn["agents"]:
        if a["name"] not in all_text: warns.append(f"script: {a['name']} is never named")
    labels = known_labels(D)
    for i, s in enumerate(sc):
        for b in re.findall(r"\*\*(.+?)\*\*", " ".join(s["do"])):
            if b not in labels and not re.fullmatch(r"[A-Z?]|Esc|F11", b): warns.append(f"script.scenes[{i}]: '{b}' is bold in a Do step but is not a label in the demo")
    short = [s for s in sc if s.get("short")]
    if len(short) < 4: warns.append("script: mark at least four scenes short:true for the 5 minute path")
    elif sum(s["minutes"] for s in short) > 6.5: warns.append(f"script: the 5 minute path adds to {sum(s['minutes'] for s in short):g} minutes")
    C = S.get("close") or {}
    for k in ("ask", "question"):
        if not C.get(k): errs.append(f"script.close.{k} required")
    if not S.get("opening"): errs.append("script.opening required (30 to 60 seconds tied to the audience and the goal)")
    if not A.get("decision"): errs.append("after.decision required")
    if len(A.get("takeaways", [])) != 3: warns.append("after.takeaways: three takeaways for the follow-up note")
    Br = G["brief"]
    if not Br.get("what"): errs.append("brief.what required")
    for a in sn["agents"]:
        if a["id"] not in (Br.get("decisions") or {}): warns.append(f"brief.decisions: say what {a['name']} decides or produces")
    for i, x in enumerate(G.get("sources", [])):
        if not (x.get("url", "").startswith("https://") and x.get("retrieved") and x.get("title")): errs.append(f"sources[{i}]: title, url (https) and retrieved are required; never invent a source")
    # the same wording check as the demo builder: precise phrases only, addresses skipped
    blob = re.sub(r"https?://[^\s\x22]+|\b[\w-]+(\.[\w-]+)*\.(gov|com|org|net|edu|io)\b", " ", json.dumps(G, ensure_ascii=False))
    for pat, why in [(r"(?i)\b(in|public|private|limited) preview\b|\(preview\)", "a release status"),
                     (r"(?i)\bgenerally available\b|\bgeneral availability\b", "a release status"),
                     (r"\bGA\b", "a release status"), (r"(?i)\bbeta\b", "a release status"),
                     (r"(?i)\bper (user|seat) per month\b|\$/user|\blist price\b|\bprice list\b|\blicen[cs](e|ing) (cost|fee|price)s?\b", "a price or a licensing term")]:
        m = re.search(pat, blob)
        if m: warns.append(f"check wording: '{m.group(0).strip()}' looks like {why}; the guide carries none (privacy rule 9). Ignore this only if it is the organization's own business term.")
    return errs, warns

PERSON = '<svg width="11" height="11" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="6" r="3"/><path d="M4 17c.6-3.4 3-5.2 6-5.2s5.4 1.8 6 5.2"/></svg>'

def lanes_html(D):
    B = D["impact"]["beforeAfter"]; ags = {a["id"]: a for a in D["scenario"]["agents"]}
    def lane(steps, kind):
        out = []
        for i, s in enumerate(steps):
            # a step can name one agent or several working at the same time (agents: [ids])
            grp = [ags[x] for x in ([s["agent"]] if s.get("agent") else []) + [x for x in (s.get("agents") or []) if x != s.get("agent")] if x in ags]
            a = grp[0] if grp else None; cls, style = "lst", ""
            if a: cls += " ag"; style = f' style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}"'
            elif s.get("human"): cls += " hu"
            elif kind == "after": cls += " pe"
            t = float(s.get("minutes") or 0); e = max(float(s.get("elapsed") or 0), t)
            time = f"about {dur(e)}" if a else ((f"{dur(t)} hands-on" if t else "") + (((" · " if t else "") + f"{dur(e - t)} waiting") if e > t else ""))
            who = f'{grp[0]["name"]} +{len(grp) - 1}' if len(grp) > 1 else (a["name"] if a else s.get("who", ""))
            out.append(f'<div class="{cls}"{style}>' + (f'<span class="pain" title="{E(s["pain"])}">!</span>' if s.get("pain") else "") + (f'<span class="hub">{PERSON}</span>' if s.get("human") else "")
                       + f'<b>{E(s["step"])}</b><span class="lw" title="{E(", ".join(g["name"] for g in grp) or who)}">{E(who)}</span>'
                       + (f'<span class="lpar">{len(grp)} together</span>' if len(grp) > 1 else "") + f'<span class="lt">{E(time)}</span></div>')
            if i < len(steps) - 1: out.append(f'<span class="lcn{" ho" if s.get("handoff") else ""}"></span>')
        return f'<div class="lane2 {kind}">' + "".join(out) + "</div>"
    return ('<div class="lanes"><div class="lleg"><span><i class="pain">!</i> Pain point</span><span><i class="lho"></i> Handoff between people</span><span><i class="lhu"></i> Human decision</span></div>'
            f'<p class="laneh">Today</p>{lane(B["today"], "before")}<p class="laneh">With agents</p>{lane(B["agents"], "after")}</div>')


# ---------------- architecture at a glance, agent blueprint, learning plan, Learn links
STG_ORDER = ["investigates", "alternatives", "coordinates", "decision", "executes", "monitors"]
STG_NAME = {"investigates": "Investigates", "alternatives": "Develops alternatives", "coordinates": "Coordinates", "decision": "Human decision", "executes": "Executes approved work", "monitors": "Monitors"}
RT_SHORT = {"prompt": "Prompt agent", "hosted": "Hosted agent", "copilot-studio": "Copilot Studio agent", "voice": "Voice agent"}
CH_NAME = {"console": "Operations console", "copilot": "Microsoft Copilot", "teams": "Teams channel", "website": "Customer website", "voice": "Voice agent"}
CH_PUBLIC = {"website", "voice"}
GLOSS_LEARN = {
    "Microsoft IQ": "https://learn.microsoft.com/en-us/microsoft-iq/",
    "Work IQ": "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/",
    "Fabric IQ": "https://learn.microsoft.com/en-us/training/paths/get-started-fabric-iq/",
    "Foundry IQ": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq",
    "Web IQ": "https://learn.microsoft.com/en-us/web-iq/overview",
    "Web IQ Auto and Auto Advanced": "https://learn.microsoft.com/en-us/web-iq/reference/auto",
    "Web IQ scope": "https://learn.microsoft.com/en-us/web-iq/guides/create-scopes",
    "Fabric IQ MCP server": "https://learn.microsoft.com/en-us/fabric/iq/connectors/fabric-iq-mcp",
    "Entity graph": "https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-how-to-entity-graph",
    "Topic graph": "https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-how-to-topic-graph",
    "Knowledge source (indexed or remote)": "https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-overview",
    "Rubric evaluator": "https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators",
    "Agent": "https://learn.microsoft.com/en-us/azure/foundry/agents/overview",
    "Multi-agent": "https://learn.microsoft.com/en-us/azure/foundry/agents/overview",
    "Grounding": "https://learn.microsoft.com/en-us/training/modules/get-started-foundry-iq/",
    "Microsoft Foundry Agent Service": "https://learn.microsoft.com/en-us/azure/foundry/agents/overview",
    "Prompt agent": "https://learn.microsoft.com/en-us/azure/foundry/agents/overview",
    "Hosted agent": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents",
    "Harness or framework": "https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent",
    "Foundry Toolbox": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview",
    "Semantic model": "https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-semantic-models",
    "Ontology": "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models",
    "Knowledge base": "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect",
    "Agentic retrieval": "https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-set-retrieval-reasoning-effort",
    "Agent Optimizer": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview",
    "MCP (Model Context Protocol)": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview",
    "Microsoft Entra Agent ID": "https://learn.microsoft.com/en-us/entra/agent-id/",
    "Guardrail": "https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview",
    "Prompt attack (direct and indirect)": "https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview",
    "Microsoft Purview": "https://learn.microsoft.com/en-us/purview/ai-m365-copilot",
    "Microsoft Agent 365": "https://learn.microsoft.com/en-us/microsoft-agent-365/overview",
    "Sensitivity label": "https://learn.microsoft.com/en-us/purview/sensitivity-labels",
    "Row-level and object-level security": "https://learn.microsoft.com/en-us/fabric/iq/connectors/microsoft-365-copilot-overview",
    "Fabric IQ in Microsoft 365 Copilot Chat": "https://learn.microsoft.com/en-us/fabric/iq/connectors/microsoft-365-copilot-overview",
    "Voice agent": "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/migrate-from-voice-live",
    "Speech-to-speech and cascaded": "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/migrate-from-voice-live",
    "HD voice": "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices",
    "Synthetic preview voice": "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices",
    "Voice Live": "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live",
    "Publishing to Teams and Copilot": "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot",
}
GLOSS_CH = ("Copilot, channels and data protection", [
    ("Fabric IQ in Microsoft 365 Copilot Chat", "Copilot answers data questions from the Power BI reports and semantic models a person can already open, then reconciles the numbers with their work context. No agent is needed."),
    ("Sensitivity label", "A Microsoft Purview label such as Confidential that travels with content. A Copilot conversation shows the most restrictive label of the content it used, and anything exported inherits it."),
    ("Row-level and object-level security", "Rules in a semantic model that limit which rows (for example, one region) and which tables or columns (for example, names) a person can see. Copilot answers within them."),
    ("Voice agent", "A Microsoft Foundry agent that talks and listens in real time through Voice Live, on a phone number, a website or Teams, and can hand complex steps to specialist agents."),
    ("Speech-to-speech and cascaded", "Two ways a voice agent can run: one realtime model that hears and speaks directly, or a pipeline of speech recognition, a language model and a natural voice."),
    ("Voice Live", "The real-time voice runtime behind a Foundry voice agent: it listens, detects turns and interruptions, suppresses noise and echo, and speaks, with low latency."),
    ("HD voice", "An Azure Speech neural voice, such as Ava Dragon HD Latest, that reads the emotion in the words and speaks with natural pauses, emphasis and tone. A live voice agent speaks with one."),
    ("Synthetic preview voice", "The voice built into the web browser that plays the call in this demo. It stands in for the production HD voice, which sounds far more natural."),
    ("Publishing to Teams and Copilot", "Making a Foundry agent available in Microsoft Teams and Microsoft Copilot, where people @mention it or chat with it under their own permissions."),
])
LEARN_CH = [
    ("Copilot with Power BI data", [("Fabric IQ in Microsoft 365 Copilot Chat", "https://learn.microsoft.com/en-us/fabric/iq/connectors/microsoft-365-copilot-overview"),
                                    ("Find content with Power BI Copilot search", "https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-search-new-content"),
                                    ("Use Copilot with semantic models", "https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-semantic-models"),
                                    ("Data protection and auditing for Microsoft Copilot", "https://learn.microsoft.com/en-us/copilot/plan/architecture-data-protection-auditing"),
                                    ("Microsoft Purview for Microsoft 365 Copilot", "https://learn.microsoft.com/en-us/purview/ai-m365-copilot")]),
    ("Teams, websites and voice", [("Publish agents to Microsoft Copilot and Microsoft Teams", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot"),
                                   ("Configure and share a Foundry agent", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/configure-agent"),
                                   ("Microsoft Foundry voice agents compared with Voice Live", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/migrate-from-voice-live"),
                                   ("Quickstart: Voice Live with Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-agents-quickstart"),
                                   ("How to build a voice agent", "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-voice-agent-integration"),
                                   ("Voice Live API for real-time voice agents", "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live"),
                                   ("High-definition (HD) voices in Azure Speech", "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices"),
                                   ("Work IQ overview", "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/")]),
]
SKILL_ROLES = [
    ("Business and process leaders", "See what changes for the work, the value and the controls.", [
        ("Introducing the new Microsoft IQ", "https://azure.microsoft.com/en-us/blog/introducing-the-new-microsoft-iq-putting-your-organizations-intelligence-to-work-in-every-agent/", "Blog"),
        ("Microsoft IQ documentation", "https://learn.microsoft.com/en-us/microsoft-iq/", "Docs"),
        ("Fabric IQ in Microsoft 365 Copilot Chat", "https://learn.microsoft.com/en-us/fabric/iq/connectors/microsoft-365-copilot-overview", "Docs"),
        ("Exam AB-731: AI Transformation Leader", "https://learn.microsoft.com/en-us/credentials/browse/?terms=AB-731", "Certification"),
        ("Exam AB-730: AI Business Professional", "https://learn.microsoft.com/en-us/credentials/browse/?terms=AB-730", "Certification")]),
    ("Agent builders and developers", "Build, ground, publish and improve the agents.", [
        ("Microsoft IQ labs LAB670 to LAB673, with repositories", "https://microsoft.github.io/ignite26-next-steps/microsoft-iq/", "Labs"),
        ("Continuous improvement in Microsoft Foundry", "https://azure.microsoft.com/en-us/blog/continuous-improvement-comes-to-microsoft-foundry/", "Blog"),
        ("Get started with Microsoft Foundry IQ (38 min)", "https://learn.microsoft.com/en-us/training/modules/get-started-foundry-iq/", "Module"),
        ("Build knowledge-enhanced AI agents with Foundry IQ (1 h 11 min)", "https://learn.microsoft.com/en-us/training/modules/introduction-foundry-iq/", "Module"),
        ("What is Microsoft Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/overview", "Docs"),
        ("Toolbox in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview", "Docs"),
        ("Quickstart: Voice Live with Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-agents-quickstart", "Quickstart"),
        ("Publish agents to Microsoft Copilot and Microsoft Teams", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot", "Docs")]),
    ("Data and analytics teams", "Turn the semantic models you trust into shared business context.", [
        ("Get started with Fabric IQ (learning path, 4 modules)", "https://learn.microsoft.com/en-us/training/paths/get-started-fabric-iq/", "Learning path"),
        ("Create an ontology with Fabric IQ", "https://learn.microsoft.com/en-us/training/modules/create-ontology-with-fabric-iq/", "Module"),
        ("Generate an ontology from semantic models", "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models", "Docs"),
        ("Find content with Power BI Copilot search", "https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-search-new-content", "Docs")]),
    ("IT, security and governance", "Keep identity, data protection and oversight in place.", [
        ("Microsoft Purview for Microsoft 365 Copilot", "https://learn.microsoft.com/en-us/purview/ai-m365-copilot", "Docs"),
        ("Agent identity in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-identity", "Docs"),
        ("Microsoft Agent 365 overview", "https://learn.microsoft.com/en-us/microsoft-agent-365/overview", "Docs"),
        ("Exam AB-900: Copilot and Agent Administration Fundamentals", "https://learn.microsoft.com/en-us/credentials/browse/?terms=AB-900", "Certification")]),
]
CERTS = [("AB-731", "AI Transformation Leader", "Leaders who set the AI direction and the value case"),
         ("AB-730", "AI Business Professional", "People who use Copilot and agents in daily work"),
         ("AB-100", "Agentic AI Business Solutions Architect", "Architects who design multi-agent business solutions"),
         ("AB-620", "AI Agent Builder Associate", "Builders of production agents and multi-agent solutions"),
         ("AI-103", "Azure AI Apps and Agents Developer Associate", "Developers building AI apps and agents on Microsoft Foundry"),
         ("AI-500", "Multi-Agent AI Solutions Expert", "Experts who design and run multi-agent systems"),
         ("AI-901", "Azure AI Fundamentals", "Anyone starting with AI apps and agents on Azure"),
         ("AB-900", "Copilot and Agent Administration Fundamentals", "IT admins who manage Copilot and agents")]
IQ_SERIES = [("Foundry IQ", "Unlocking knowledge for your agents · Building the data pipeline with knowledge sources · Querying multi-source knowledge bases", "3 episodes with Jupyter cookbooks and an Azure deployment template"),
             ("Work IQ", "Data, context and tools at scale · A2A for context-aware experiences · Tooling with MCP and Copilot CLI", "3 episodes with cookbooks"),
             ("Web IQ", "Grounding agents with real-time web search", "1 episode with a cookbook"),
             ("Fabric IQ", "Episodes announced as coming soon in the repository", "Use the Fabric IQ learning path on Microsoft Learn meanwhile")]

def gl_link(term):
    u = GLOSS_LEARN.get(term)
    return f' <a class="gll" href="{E(u)}" target="_blank" rel="noopener noreferrer">Learn more on Microsoft Learn</a>' if u else ""

XP_KEYS = ("console", "website", "teams", "voice", "copilot")
XP_WHY = {"console": "Where the agents do the work on the case, with How it works, the sources and the value.",
          "copilot": "People ask a question of the Power BI data they already use, then hand the work to the agents.",
          "teams": "The team asks the agents for help in the channel where it already coordinates.",
          "website": "Customers get answers and finish a task on the site, with no Work IQ.",
          "voice": "Callers talk with a natural voice agent that checks records and policy as they speak."}
XP_KEY = {"console": "D", "copilot": "M", "teams": "C", "website": "W", "voice": "V"}
def xp_list(D):
    """The experiences the demo shows: experiences.include in tab order, else every experience with data."""
    X = D.get("experiences") or {}; inc = X.get("include")
    if isinstance(inc, list) and inc:
        return [k for k in inc if k in XP_KEYS and (k == "console" or (k == "copilot" and D.get("m365")) or (k not in ("console", "copilot") and X.get(k)))]
    return ["console"] + [k for k in ("website", "teams", "voice") if X.get(k)] + (["copilot"] if D.get("m365") else [])
def xp_on(D, k): return k in xp_list(D)
def channels_of(D): return xp_list(D)

def keys_line(D):
    ks = ["**R** reset"] + (["**T** guided tour"] if xp_on(D, "console") else []) + ["**I** impact", "**A** how it works", "**K** sources", "**O** optimizer"]
    KN_ = {"copilot": "Microsoft Copilot", "website": "customer website", "teams": "Teams channel", "voice": "voice agent"}
    ks += [f"**{XP_KEY[k]}** {KN_[k]}" for k in ("copilot", "website", "teams", "voice") if xp_on(D, k)]
    if xp_on(D, "console") and len(xp_list(D)) > 1: ks.append("**D** back to the console")
    return "Presenter keys: " + ", ".join(ks + ["**S** skip replay", "**Esc** close", "**?** help"]) + "."

def experiences_html(D):
    X = D.get("experiences") or {}; why = X.get("why") or {}; shown = xp_list(D)
    lead = X.get("lead") if X.get("lead") in shown else ("console" if "console" in shown else (shown[0] if shown else "console"))
    cards = "".join(f'<div class="xpc{" lead" if k == lead else ""}"><div class="xph"><b>{E(CH_NAME[k])}</b>' + (f'<span class="xpl">Opens first</span>' if k == lead else "") + f'<kbd>{XP_KEY[k]}</kbd></div><p>{E(why.get(k) or XP_WHY[k])}</p>'
                    + f'<span class="xpw">{"Customer-facing · no Work IQ" if (k == "website" or (k == "voice" and (X.get("voice") or {}).get("audience", "customer") == "customer")) else "Employees · Work IQ in scope" if k in ("copilot", "teams") or k == "voice" else "Employees · the working screen"}</span></div>' for k in shown)
    vn = voice_who(D)
    if "voice" in shown:
        _i = cards.index('<kbd>V</kbd></div>'); _j = cards.index("</p>", _i) + 4
        cards = cards[:_j] + f'<p class="xpv">The demo plays a synthetic preview voice from the browser. The live agent speaks with {E(vn)}, which sounds far more natural.</p>' + cards[_j:]
    missing = [CH_NAME[k] for k in XP_KEYS if k not in shown]
    return (h3("The experiences in this demo") + f'<div class="xpg">{cards}</div>'
            + (f'<p class="mut">Not in this demo: {E(", ".join(missing))}. To add one, ask the skill to rebuild the demo with it.</p>' if missing else ""))

VOICE_HD_URL = "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices"
VOICE_LIVE_URL = "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live"
def voice_prod(D):
    V = (D.get("experiences") or {}).get("voice") or {}; n = (V.get("voiceName") or "").strip()
    return n, (not n) or bool(re.search(r"\bHD\b|Dragon", n, re.I))
def voice_who(D):
    n, hd = voice_prod(D)
    return (f"{n}, an Azure Speech HD voice" if hd else f"{n}, a production Azure Speech voice") if n else "an Azure Speech HD voice"
VOICE_SCENE = re.compile(r"\bvoice (?:agent|line|call|experience)\b|\*\*V\*\*", re.I)
_VOICE_NOTE = set()  # demos whose voice note was already placed (once per guide)
def voice_scene_note(D, s_):
    """A presenter note on the first scene that plays the voice call: the room hears a synthetic preview voice."""
    if not xp_on(D, "voice") or id(D) in _VOICE_NOTE or not VOICE_SCENE.search(" ".join(s_.get("do", []))): return ""
    _VOICE_NOTE.add(id(D))
    n, hd = voice_prod(D)
    more = (": it reads the emotion in the words and speaks with natural pauses and emphasis, and Voice Live handles turn-taking, interruptions, noise and echo" if hd else "")
    return (f'<div class="sr vsn"><span class="eye">About the voice</span><div><p><b>The room hears a synthetic preview voice</b> built into the browser, so say so before the call starts. '
            f'The live agent speaks with {E(voice_who(D))}, which sounds far more natural{more}. '
            f'<a class="gll" href="{VOICE_HD_URL}" target="_blank" rel="noopener noreferrer">HD voices on Microsoft Learn</a></p></div></div>')

def arch_htmlX(D):
    ags = D["scenario"]["agents"]; tbs = D["architecture"].get("toolboxes", []); per = D["meta"].get("persona") or {}
    srcs = D["architecture"].get("iqSources") or {}; used = [k for k in ("work", "fabric", "foundry", "web") if any(k in a.get("iq", []) for a in ags)]
    X = D.get("experiences") or {}; chs = channels_of(D)
    def card(a):
        mins = a.get("minutes")
        return (f'<div class="ag" data-ag="{E(a["id"])}"><span class="agav">{E(initials(a["name"]))}</span><div><b>{E(a["name"])}</b><span>{E(RT_SHORT.get(a["runtime"], a["runtime"]))} · {E(MDL.get(a["model"], a["model"]))}</span>'
                f'<span class="agiq">' + "".join(f'<i style="background:{IQC[k]}" title="{IQN[k]}"></i>' for k in a.get("iq", [])) + (f'<em>~{E(f"{mins:g}")} min</em>' if mins else "") + "</span></div></div>")
    cols = []
    for st in STG_ORDER:
        if st == "decision":
            cols.append(f'<div class="stc gate"><p class="eye">{STG_NAME[st]}</p><div class="ag person" data-ag="decision"><span class="agav">{E(initials(per.get("name", "P")))}</span><div><b>{E(per.get("name", ""))}</b><span>{E(per.get("role", ""))}</span><span class="agiq"><em>approves, revises or rejects</em></span></div></div></div>')
            continue
        al = [a for a in ags if a["stage"] == st]
        if al: cols.append(f'<div class="stc"><p class="eye">{STG_NAME[st]}</p>' + "".join(card(a) for a in al) + "</div>")
    pub = lambda k: k == "website" or (k == "voice" and (X.get("voice") or {}).get("audience", "customer") == "customer")
    ch = "".join(f'<span class="chn{" pub" if pub(k) else ""}"><b>{E(CH_NAME[k])}</b><small>{"customer-facing · no Work IQ" if pub(k) else ("data questions and agents" if k == "copilot" else "employees")}</small></span>' for k in chs)
    tb = "".join(f'<div class="tbx2"><b>{E(t["name"])}</b><div>' + "".join(f'<span class="tt{" iqt" if x.get("kind") == "iq" else ""}"' + (f' style="--c:{IQC[x["iq"]]}"' if x.get("iq") in IQC else "") + f'>{E(x["name"])}</span>' for x in t.get("tools", [])) + "</div></div>" for t in tbs)
    iq = "".join(f'<div class="iqt2" style="--c:{IQC[k]}"><b>{IQN[k]}</b><span>{E(" · ".join(srcs.get(k, [])) or "")}</span></div>' for k in ("work", "fabric", "foundry", "web") if k in used)
    W = D.get("workflow") or {}; ed = [e for e in W.get("edges", []) if e.get("step")]
    steps = "".join(f'<li data-from="{E(e["from"])}" data-to="{E(e["to"])}"><span class="qn">{e["step"]}</span><span><b>{E(wf_label(D, e["from"]))} → {E(wf_label(D, e["to"]))}</b> {E(e.get("label", ""))}' + (f' <span class="iq" style="--c:{IQC[e["iq"]]}"><i></i>{IQN[e["iq"]]}</span>' if e.get("iq") in IQC else "") + "</span></li>" for e in ed)
    return ('<div class="arch2" id="arch2"><div class="alay"><p class="eye">Where people meet the agents</p><div class="chs">' + ch + '</div></div>'
            + '<div class="alay"><p class="eye">Agents working together in Microsoft Foundry</p><div class="stg">' + "".join(cols) + '</div></div>'
            + '<div class="alay"><p class="eye">Foundry Toolboxes: tools defined once, reached through one endpoint</p><div class="tbs2">' + tb + '</div></div>'
            + '<div class="alay"><p class="eye">Microsoft IQ: the context every agent shares</p><div class="iqs2">' + iq + '</div></div>'
            + '<div class="trust2"><span>Microsoft Entra Agent ID</span><span>Purview labels and data policies</span><span>Guardrails on every step</span><span>Human approval before changes</span><span>Tracing, evaluation and Agent Optimizer</span><span>Governed in Agent 365</span></div></div>'
            + (('<div class="hand"><div class="acts"><b>Play the handoffs</b><span class="mut">The same numbered handoffs as How it works in the demo.</span><span class="sp"></span><button type="button" class="btn" id="hand-prev">Back</button><button type="button" class="btn primary" id="hand-next">Next handoff</button><button type="button" class="btn" id="hand-all">Show all</button></div><ol class="handl">' + steps + '</ol></div>') if steps else ""))

def wf_label(D, nid):
    for a in D["scenario"]["agents"]:
        if a["id"] == nid: return a["name"]
    for n in (D.get("workflow") or {}).get("nodes", []):
        if n.get("id") == nid: return n.get("label") or nid
    return nid

def starter_prompt(a, D, nxt):
    if a.get("contract"):
        return agent_instructions(a)
    org = D["meta"].get("customerShort") or D["meta"]["customer"]; per = D["meta"].get("persona") or {}
    iqs = ", ".join(IQN[k] for k in a.get("iq", []))
    s = f"You are the {a['name']} for {org}'s {D['meta'].get('useCase', 'process')}. {no_stop(a.get('role', ''))}. "
    s += f"Use {iqs} through your Foundry Toolbox, and cite a source for every finding. "
    if a["stage"] in ("executes",): s += f"Act only after {per.get('role', 'the reviewer')} approves, and log every change. "
    elif a["stage"] == "monitors": s += "Watch for changes after the work is done and flag anything that needs a person. "
    else: s += "Never change a record yourself. "
    if nxt: s += f"When you finish, hand off to the {nxt['name']} with what you found and what is still open."
    return s

def _plain(t): return re.sub(r"\s*\[\[[A-Za-z0-9_-]+\]\]", "", re.sub(r"\*\*(.+?)\*\*", r"\1", str(t or ""))).strip()
def _tool_kind(x):
    k = str(x.get("kind") or "").lower()
    if x.get("iq") in IQN or k == "iq": return "iq"
    if k in ("mcp", "a2a", "openapi", "action", "builtin", "skill", "custom", "direct"): return k
    if k in ("api", "rest"): return "openapi"
    return "action" if x.get("approval") else "builtin"
TOOL_LINKS = [("Toolbox in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview"),
              ("Connect agents to MCP servers", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol"),
              ("Connect to an A2A agent endpoint", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/agent-to-agent"),
              ("Use Azure Databricks Genie in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/databricks/integrations/microsoft-foundry")]

def blueprint_contextX(D, G):
    """The broader context the saved blueprint carries: the story, the value, before and after, next steps and learning."""
    Bg = G.get("background") or {}; Af = G.get("after") or {}; GM = G.get("meta") or {}; per = D["meta"].get("persona") or {}; X = D.get("experiences") or {}
    ctx = {"date": GM.get("date", ""), "industry": GM.get("industry", ""), "summary": [_plain(x) for x in Bg.get("summary", [])],
           "problem": _plain((Bg.get("problem") or {}).get("quote", "")), "idea": _plain(Bg.get("idea", "")), "pilotProves": [_plain(x) for x in Bg.get("pilotProves", [])],
           "decision": _plain(Af.get("decision", "")), "owner": Af.get("owner") or ((GM.get("audience") or {}).get("primary", "")),
           "takeaways": [_plain(x) for x in Af.get("takeaways", [])], "persona": {"name": per.get("name", ""), "role": per.get("role", "")}}
    try:
        V = D["impact"]["value"]; dsc = V.get("defaultScenario", "expected"); val = {k: value_of(D, k) for k in SCENARIOS}; r0 = val[dsc]
        ctx["value"] = {"annual": money(r0["annual"]), "range": f'{money(val["conservative"]["annual"])} to {money(val["stretch"]["annual"])}', "scenario": dsc.capitalize(),
                        "hours": f'{int(half_up(r0["hours"] / 10)) * 10:,}', "capacity": f'{half_up(r0["capacity"], 1):g}', "avoided": f'{int(half_up(r0["avoided"])):,}', "outcome": V.get("outcomeLabel") or "costly outcomes"}
        BA = D["impact"]["beforeAfter"]; tb, ta = lane_totals(BA["today"]), lane_totals(BA["agents"])
        ctx["ba"] = [["Elapsed time", dur(tb["elapsed"]), dur(ta["elapsed"])], ["Hands-on time", dur(tb["hands"]), dur(ta["hands"])],
                     ["Handoffs between people", str(tb["handoffs"]), str(ta["handoffs"])], ["Systems a person touches", str(tb["systems"]), str(ta["systems"])]]
        ctx["changes"] = [{"role": c.get("role", ""), "from": c.get("from", ""), "to": c.get("to", "")} for c in BA.get("changes", [])]
        ctx["staysHuman"] = [_plain(x) for x in BA.get("staysHuman", [])]
    except Exception:
        pass
    ctx["path"] = [["Workshop", "Confirm the baseline, agree the scope, and name the semantic models, the documents and the owners behind this process."],
                   ["Prototype", "Build the agents and the toolboxes in this blueprint against a sample of real cases."],
                   ["Pilot", "Run with one team for a fixed period, with a person approving every recommendation, and track the measures agreed in the workshop."]]
    ctx["trust"] = ["A Microsoft Entra Agent ID for every agent, with least-privilege access to each tool", "Sensitivity labels and data policies from Microsoft Purview stay on the data",
                    "Guardrails on prompts, tool calls, tool results and answers", "A person approves before anything changes, and every decision is logged",
                    "Tracing, evaluation and Agent Optimizer before the agents scale", "Every agent registered, observed and governed in Microsoft Agent 365"]
    ctx["learn"] = [{"role": r, "why": w, "links": [{"t": t, "u": u, "k": k} for t, u, k in items]} for r, w, items in SKILL_ROLES]
    ctx["toolLinks"] = [{"t": t, "u": u} for t, u in TOOL_LINKS]
    ctx["experiences"] = [{"key": k, "name": CH_NAME[k], "why": (X.get("why") or {}).get(k) or XP_WHY[k]} for k in xp_list(D)]
    return ctx

def blueprint_data(D, G):
    ags = D["scenario"]["agents"]; Br = G.get("brief") or {}; per = D["meta"].get("persona") or {}
    order = sorted(ags, key=lambda a: STG_ORDER.index(a["stage"]) if a["stage"] in STG_ORDER else 9)
    tbs = D["architecture"].get("toolboxes", [])
    out = []
    for k, a in enumerate(order):
        nxt = order[k + 1] if k + 1 < len(order) else None
        out.append({"id": a["id"], "name": a["name"], "role": no_stop(a.get("role", "")), "stage": a["stage"], "runtime": a["runtime"], "framework": a.get("framework") or ("Microsoft Agent Framework" if a["runtime"] == "hosted" else ""),
                    "model": MDL.get(a["model"], a["model"]), "iq": a.get("iq", []), "toolboxes": [t for t in a.get("toolboxes", [])], "tools": [t for t in a.get("tools", [])], "minutes": a.get("minutes"), "approval": a["stage"] == "executes",
                    "dependsOn": a.get("dependsOn", []), "contract": a.get("contract", {}),
                    "prompt": (Br.get("prompts") or {}).get(a["id"]) or starter_prompt(a, D, nxt)})
    boxes = [{"id": t.get("id") or f"tb{i + 1}", "name": t.get("name", ""), "scope": t.get("scope", ""),
              "tools": [{"name": x.get("name", ""), "kind": _tool_kind(x), "iq": x.get("iq") if x.get("iq") in IQN else None, "desc": x.get("desc", ""), "approval": bool(x.get("approval"))} for x in t.get("tools", [])]} for i, t in enumerate(tbs)]
    return {"org": D["meta"]["customer"], "useCase": D["meta"].get("useCase", ""), "app": D["meta"].get("appName", ""), "outcome": Br.get("what", ""), "user": (Br.get("who") or {}).get("primary") or per.get("role", ""),
            "approver": per.get("role", ""), "channels": channels_of(D), "agents": out, "toolboxes": boxes, "iqSources": D["architecture"].get("iqSources") or {},
            "kb": (D.get("foundryIQ") or {}).get("kb", {}).get("name", ""), "ontology": (D.get("fabricIQ") or {}).get("ontology", {}).get("name", ""),
            "models": [m.get("name") for m in (D.get("fabricIQ") or {}).get("models", [])], "inputs": Br.get("inputs", []), "outputs": Br.get("outputs", []), "pains": Br.get("pains", []), "goals": Br.get("goals", []), "outcomes": Br.get("outcomes", []),
            "risks": Br.get("risks") or [], "notes": "", "orchestration": D["scenario"].get("orchestration"),
            "plugin": ig_bp_plugin(D), "context": blueprint_context(D, G)}

def blueprint_html():
    return ('<div class="bp" id="bp" data-tour="blueprint"><div class="bpbar"><b>Agent blueprint</b><span class="mut" id="bp-status">Select Edit on an agent to change it. The diagram, toolboxes and recommendations follow every change.</span><span class="sp"></span>'
            '<button type="button" class="btn primary" id="bp-html">Save blueprint</button><button type="button" class="btn" id="bp-copy">Copy blueprint</button><button type="button" class="btn" id="bp-img">Copy image</button>'
            '<span class="bpmore"><button type="button" class="btn" id="bp-more" aria-haspopup="true" aria-expanded="false">More</button><span class="bpmenu" id="bp-menu" role="menu">'
            '<button type="button" role="menuitem" id="bp-json">Copy as JSON</button><button type="button" role="menuitem" id="bp-png">Save image</button><label role="menuitem" for="bp-file">Open a saved blueprint</label>'
            '<button type="button" role="menuitem" id="bp-reset">Reset to the demo</button></span></span><input type="file" id="bp-file" accept=".html,.htm,.json,application/json,text/html" hidden></div>'
            '<div class="bphead" id="bp-head"></div><div class="bpdia" id="bp-dia" aria-label="Blueprint diagram"></div>'
            '<div class="bpgrid"><div><div class="bph4"><h4>Agents <span class="mut" id="bp-count"></span></h4><span class="sp"></span><button type="button" class="btn sm" id="bp-expand" aria-pressed="false">Expand all</button></div><div class="bpags" id="bp-agents"></div><button type="button" class="btn" id="bp-add">+ Add an agent</button></div>'
            '<div class="bpside"><h4>At a glance</h4><div class="bpstats" id="bp-stats"></div><label class="bpl">Your notes<textarea id="bp-notes" rows="5" placeholder="Add decisions, owners or open questions"></textarea></label></div></div>'
            '<div class="bpplug igg-mark" id="bp-plug"></div><div class="bptbx"><div class="bph4"><h4>Foundry Toolboxes</h4><span class="mut">Tools defined once, shared by the agents through one endpoint. Add Microsoft IQ, MCP servers, Azure Databricks Genie, agent-to-agent (A2A) connections, OpenAPI tools, built-in tools or your own.</span><span class="sp"></span><button type="button" class="btn sm" id="bp-addtb">+ Add a toolbox</button></div><div class="tbcs" id="bp-tbx"></div></div>'
            '<div class="bprecs"><div class="bph4"><h4>Architecture recommendations</h4><span class="mut">They follow the agents, toolboxes and channels above.</span></div><ul id="bp-recs"></ul></div></div>')

# ---------------- starter skills (optional guide.json starterSkills): Agent Skills from the use-case discovery, shown after the blueprint.
# The page writes each SKILL.md with the discovery skill's template (discovery.py skill_md); JS_SK keeps the same template.
SK_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SK_IQ = ("work", "fabric", "foundry", "web", "connector", "plugin")
SK_WHERE = ("copilot-chat", "cowork", "plugin")
SK_KEYS = ("name", "title", "description", "when", "steps", "output", "guardrails", "where", "stage", "useCase", "uses")
SK_USES = ("iq", "data", "knowledge", "systems")

def starter_skill_findings(G):
    """(errors, warnings) for guide.json starterSkills, when present: the rules a SKILL.md must meet to be uploaded."""
    if "starterSkills" not in G: return [], []
    SS, errs, warns, seen = G["starterSkills"], [], [], {}
    if not isinstance(SS, list) or not 1 <= len(SS) <= 8:
        return [f"starterSkills: 1 to 8 skills (found {len(SS) if isinstance(SS, list) else 'no list'}); leave the field out when the discovery gave none"], []
    def text(p, s, hi, why=""):
        if not isinstance(s, str): errs.append(f"{p}: text required")
        elif not s.strip() or len(s) > hi: errs.append(f"{p}: {'empty' if not s.strip() else f'{len(s):,} characters'}; 1 to {hi:,} characters{why}")
    def items(p, L, lo, hi, each):
        if not isinstance(L, list) or not lo <= len(L) <= hi:
            errs.append(f"{p}: {f'{lo} to {hi}' if lo else f'at most {hi}'} items (found {len(L) if isinstance(L, list) else 'no list'})"); return
        for j, x in enumerate(L): text(f"{p}[{j}]", x, each)
    for i, s in enumerate(SS):
        p = f"starterSkills[{i}]"
        if not isinstance(s, dict): errs.append(f"{p}: an object with name, title, description, when, steps, output, guardrails, where and uses"); continue
        n = s.get("name")
        if not isinstance(n, str) or not SK_NAME.fullmatch(n):
            hint = re.sub(r"[^a-z0-9]+", "-", str(n or "").lower()).strip("-")
            errs.append(f"{p}.name {n!r}: lowercase letters, digits and single hyphens" + (f", such as {hint}" if hint else ""))
        elif len(n) > 64: errs.append(f"{p}.name: {len(n)} characters; 64 at most")
        elif n in seen: errs.append(f"{p}.name '{n}': starterSkills[{seen[n]}] has the same name; each name must be unique")
        else: seen[n] = i
        text(f"{p}.title", s.get("title"), 60)
        text(f"{p}.description", s.get("description"), 1000, " (Microsoft 365 rejects longer skill descriptions when a plugin is published)")
        items(f"{p}.when", s.get("when"), 1, 6, 80)
        items(f"{p}.steps", s.get("steps"), 2, 8, 200)
        text(f"{p}.output", s.get("output"), 200)
        if s.get("guardrails") is not None: items(f"{p}.guardrails", s["guardrails"], 0, 4, 120)
        if s.get("where") not in SK_WHERE: errs.append(f"{p}.where {s.get('where')!r}: one of copilot-chat, cowork or plugin")
        for k in ("stage", "useCase"):
            if s.get(k) is not None and not isinstance(s[k], str): errs.append(f"{p}.{k}: text")
        U = s.get("uses")
        if U is not None and not isinstance(U, dict): errs.append(f"{p}.uses: an object with the lists iq, data, knowledge and systems")
        for k, v in (U.items() if isinstance(U, dict) else []):
            if k not in SK_USES: warns.append(f"{p}.uses.{k}: not shown; the guide shows iq, data, knowledge and systems")
            elif not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v): errs.append(f"{p}.uses.{k}: a list of text")
            elif k == "iq" and [x for x in v if x not in SK_IQ]: errs.append(f"{p}.uses.iq: {', '.join(repr(x) for x in v if x not in SK_IQ)}: use work, fabric, foundry, web, connector or plugin")
        extra = [k for k in s if k not in SK_KEYS]
        if extra: warns.append(f"{p}: {', '.join(extra)} not shown in the guide")
    return errs, warns

def starter_skills_data(G, D):
    """The starter skills the page carries, in guide.json's shape, with the organization and use case that key the edits kept on the device."""
    if not G.get("starterSkills"): return None
    keep = lambda s: {k: ({u: list(s[k][u]) for u in SK_USES if u in s[k]} if k == "uses" and isinstance(s[k], dict) else s[k]) for k in SK_KEYS if k in s}
    return {"org": D["meta"]["customer"], "useCase": D["meta"].get("useCase", ""), "skills": [keep(s) for s in G["starterSkills"]]}

def starter_skills_html(SK):
    n = len(SK["skills"])
    return (h3("Starter skills") + '<p>Skills your team can create this week in Microsoft 365 Copilot Chat or Copilot Cowork, from the Microsoft IQ use-case discovery. '
            'Each one goes with the tools in the agent blueprint above. Edit any of them, then copy or download its SKILL.md and upload it. Your edits stay on this device.</p>'
            f'<div class="sk-blk" id="sks-block"><div class="sk-bar nocopy"><b>{n} starter skill{"" if n == 1 else "s"}</b><span class="sp"></span>'
            '<button type="button" class="btn sm" id="sks-copyall">Copy all (JSON)</button><button type="button" class="btn sm" id="sks-resetall" hidden>Reset all edits</button></div>'
            '<p class="sk-st nocopy" id="sks-status" role="status" aria-live="polite"></p><div class="sk-list" id="sks"></div></div>')

CERT_URL = "https://learn.microsoft.com/en-us/credentials/browse/?terms="
CERT_NOTE = "Microsoft Learn does not list a certification specific to Microsoft IQ (checked again on 22 November 2026). These role-based certifications cover the skills behind this demo."
IQ_SERIES_URL = "https://github.com/microsoft/iq-series"
IQ_SERIES_TEXT = ("The IQ Series is a free, hands-on learning experience for Microsoft IQ on GitHub: video episodes, Jupyter notebook cookbooks and Azure deployment templates "
                  "for Foundry IQ, Work IQ, Web IQ and Fabric IQ. Completing a track's cookbooks earns a community badge issued by the Global AI Community.")


def plan_days(SN=None):
    """The 90-day plan alongside the pilot. With SN (the guide) it points to the guide's sections; without (the exported plan) it stands alone."""
    v = f" in Section {SN['value']}" if SN else ""
    b = f" in Section {SN['after']}" if SN else ""
    return {"title": "A 90-day plan alongside the pilot", "cols": ["When", "Business", "Builders", "Data", "Security and IT"],
            "rows": [["Days 1 to 30", f"Microsoft IQ documentation; agree the pilot measures{v}", "Get started with Microsoft Foundry IQ; the IQ Series Foundry IQ episode 1", "Get started with Fabric IQ, modules 1 and 2", "Purview for Microsoft 365 Copilot; agent identity"],
                     ["Days 31 to 60", f"Review the agent blueprint{b} with the process owner", "Build knowledge-enhanced agents with Foundry IQ; publish one agent to Teams", "Generate the ontology from the semantic models behind the pilot", "Labels and data policies for the pilot data; Agent 365 registration"],
                     ["Days 61 to 90", "AB-731 or AB-730", "AI-103 or AB-620", "Fabric IQ data agent module", "AB-900"]]}

CSS_BP = r"""
.arch2{border:1px solid var(--line,#e1dfdd);border-radius:14px;padding:14px;background:linear-gradient(180deg,#fbfcff,#fff);display:flex;flex-direction:column;gap:12px}
.alay{border:1px dashed #d5dbe5;border-radius:12px;padding:10px 12px;background:#fff;position:relative}
.alay+.alay:before{content:"";position:absolute;top:-13px;left:50%;width:2px;height:12px;background:#b7c3d4}
.chs{display:flex;flex-wrap:wrap;gap:8px}.chn{display:flex;flex-direction:column;border:1px solid #cfe0f3;background:#f3f8fd;border-radius:10px;padding:6px 10px;min-width:150px}.chn b{font-size:13px}.chn small{font-size:11px;color:#5a6270}
.chn.pub{border-color:#f1d39a;background:#fff8ea}
.stg{display:flex;gap:10px;align-items:stretch;overflow-x:auto}.stc{flex:1;min-width:150px;display:flex;flex-direction:column;gap:6px;position:relative}
.stc+.stc:before{content:"›";position:absolute;left:-9px;top:40%;color:#8a97a8;font-size:18px}
.stc.gate .ag{border-color:#e7c27a;background:#fff8ea}
.ag{display:flex;gap:8px;align-items:flex-start;border:1px solid #dfe5ee;border-radius:10px;padding:7px 8px;background:#fff;transition:all .2s}.ag b{display:block;font-size:12.5px;line-height:1.25}.ag span{display:block;font-size:11px;color:#5a6270}
.ag .agav{width:26px;height:26px;border-radius:7px;background:var(--brand);color:#fff!important;font-size:10.5px;font-weight:700;display:flex!important;align-items:center;justify-content:center;flex:none}
.agiq{display:flex!important;gap:3px;align-items:center;margin-top:3px}.agiq i{width:8px;height:8px;border-radius:50%;display:inline-block}.agiq em{font-style:normal;font-size:10.5px;color:#5a6270;margin-left:4px}
.ag.lit{border-color:var(--brand);box-shadow:0 0 0 3px color-mix(in srgb,var(--brand) 18%,transparent)}.ag.dim{opacity:.35}
.tbs2{display:flex;flex-wrap:wrap;gap:8px}.tbx2{flex:1;min-width:260px;border:1px solid #d9d2f3;background:#faf8ff;border-radius:10px;padding:8px 10px}.tbx2 b{font-size:12.5px;display:block;margin-bottom:5px}
.tt{display:inline-block;font-size:11px;border:1px solid #e3e3e3;border-radius:999px;padding:1px 7px;margin:0 4px 4px 0;background:#fff}.tt.iqt{border-color:var(--c);background:color-mix(in srgb,var(--c) 10%,#fff)}
.iqs2{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px}.iqt2{border-left:4px solid var(--c);background:color-mix(in srgb,var(--c) 8%,#fff);border-radius:8px;padding:7px 10px}.iqt2 b{display:block;font-size:12.5px}.iqt2 span{font-size:11.5px;color:#4a525e}
.trust2{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;background:#0E1A33;border-radius:10px;padding:8px}.trust2 span{color:#fff;font-size:11.5px;font-weight:600;background:rgba(255,255,255,.1);border-radius:999px;padding:3px 10px}
.hand{margin-top:12px}.hand .acts{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.hand .sp{flex:1}
.handl{list-style:none;padding:0;margin:8px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:6px}.handl li{display:flex;gap:8px;align-items:flex-start;border:1px solid #e6e9ee;border-radius:10px;padding:6px 8px;font-size:12.5px;transition:all .2s}
.handl li.on{border-color:var(--brand);background:color-mix(in srgb,var(--brand) 7%,#fff)}
.gll{font-size:12px;font-weight:600;white-space:nowrap}
.skc ul.links{columns:1!important;display:block!important;list-style:none;padding:0;margin:8px 0 0}.skc ul.links li{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;padding:6px 0;border-bottom:1px solid #f0f2f5;break-inside:avoid}.kind{font-size:11px;font-weight:700;color:#5a6270;background:#f1f3f6;border-radius:6px;padding:1px 6px;white-space:nowrap;align-self:flex-start}
.iqs .btn{display:inline-block;text-decoration:none}
.bp{border:1px solid #d9d2f3;border-radius:16px;padding:14px;background:linear-gradient(180deg,#fcfbff,#fff 220px);margin:10px 0 18px;box-shadow:0 2px 10px rgba(43,24,110,.05)}
.bpbar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;position:sticky;top:56px;background:#fff;z-index:4;padding:6px 0 10px;border-bottom:1px solid #eee}.bpbar .sp{flex:1}.bpbar b{font-size:16px;margin-right:6px}
#bp-status{font-size:12.5px;flex:1 1 260px;min-width:0}.bpbar .sp{display:none}
.bpmore{position:relative;display:inline-block}.bpmenu{position:absolute;right:0;top:calc(100% + 6px);min-width:220px;background:#fff;border:1px solid #dfe5ee;border-radius:12px;box-shadow:0 12px 30px rgba(16,24,40,.16);padding:6px;display:none;flex-direction:column;z-index:9}
.bpmenu.on{display:flex}.bpmenu button,.bpmenu label{font:inherit;font-size:13.5px;text-align:left;background:none;border:0;border-radius:8px;padding:8px 10px;cursor:pointer;color:#1b1a19;font-weight:500}.bpmenu button:hover,.bpmenu label:hover{background:#f3f1fb}
.bphead{display:grid;grid-template-columns:1.2fr 2fr 1fr 1fr;gap:10px;margin:12px 0 10px}
.bpl{display:flex;flex-direction:column;gap:3px;font-size:11.5px;font-weight:600;color:#4a525e}.bpl input,.bpl textarea,.bpl select{font:inherit;font-size:13px;font-weight:400;color:#1b1a19;border:1px solid #d5dbe5;border-radius:8px;padding:6px 8px;background:#fff;width:100%}
.bpl input:focus,.bpl textarea:focus,.bpl select:focus,.tbc input:focus,.bpsel:focus{outline:2px solid color-mix(in srgb,var(--brand) 45%,transparent);outline-offset:1px;border-color:var(--brand)}
.bpchs{display:flex;flex-wrap:wrap;gap:5px;grid-column:1/-1;align-items:center}.bpchs button,.bpiq button{border:1px solid #cfd6e0;background:#fff;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:600;color:#4a525e;cursor:pointer}
.bpchs button.on{background:var(--brand);border-color:var(--brand);color:#fff}
.bpiq{display:flex;gap:4px;flex-wrap:wrap;margin-top:2px}.bpiq button.on{background:color-mix(in srgb,var(--c) 18%,#fff);border-color:var(--c);color:#1b1a19}
.bpdia{border:1px solid #e6e9ee;border-radius:12px;background:#fbfcff;overflow-x:auto;margin-bottom:12px}.bpdia svg{display:block;min-width:900px;width:100%;height:auto}
.bpgrid{display:grid;grid-template-columns:2fr 1fr;gap:16px}.bpgrid h4,.bptbx h4{margin:4px 0}
.bph4{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:4px 0 8px}.bph4 .sp{flex:1}.bph4 .mut{font-size:12.5px;max-width:640px}
.bpags{display:flex;flex-direction:column;gap:8px;margin-bottom:10px}
.bpa{border:1px solid #dfe5ee;border-radius:12px;background:#fff;transition:box-shadow .2s,border-color .2s;border-left:4px solid var(--brand)}
.bpa:hover{box-shadow:0 3px 12px rgba(16,24,40,.07)}.bpa.open{border-color:color-mix(in srgb,var(--brand) 45%,#dfe5ee);box-shadow:0 6px 18px rgba(16,24,40,.08)}
.bpah{display:flex;align-items:center;gap:10px;padding:9px 10px;min-height:52px}
.bpav{width:32px;height:32px;border-radius:9px;background:var(--brand);color:#fff;font-size:11.5px;font-weight:700;display:inline-flex;align-items:center;justify-content:center;flex:none}
.bpav.sm{width:22px;height:22px;border-radius:6px;font-size:9px;margin-left:3px}
.bpat{flex:1;min-width:0;display:flex;flex-direction:column}.bpat b{font-size:14px;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bpat span{font-size:12px;color:#5a6270;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bpaiq{display:inline-flex;gap:3px}.bpaiq i{width:9px;height:9px;border-radius:50%;display:inline-block}
.bpatb{font-size:11.5px;color:#4a3fa0;background:#f4f2fd;border:1px solid #e3def8;border-radius:999px;padding:2px 9px;max-width:230px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bpatb em{color:#8a8f99;font-style:normal}
.bpaap{font-size:11px;font-weight:700;color:#8a5a00;background:#fff4dc;border:1px solid #f1d39a;border-radius:6px;padding:1px 7px}
.bpab{border-top:1px dashed #e3e7ef;padding:10px 12px 12px;display:flex;flex-direction:column;gap:8px;animation:bpin .18s ease}
@keyframes bpin{from{opacity:0;transform:translateY(-3px)}to{opacity:1;transform:none}}
.bpa .row2{display:grid;grid-template-columns:1fr 1fr;gap:8px}.bpa .row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
.bpck{flex-direction:row!important;align-items:center;gap:6px;margin-top:16px}.bpck input{width:auto!important}
.bptl{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:3px}.bptc{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:500;background:#f5f7fa;border:1px solid #e3e7ef;border-radius:999px;padding:2px 4px 2px 9px}
.bptc button,.tbrm{border:0;background:none;color:#7a828e;font-size:15px;line-height:1;cursor:pointer;border-radius:50%;width:20px;height:20px;padding:0}.bptc button:hover,.tbrm:hover{background:#fde7e9;color:#a4262c}
.bpsel{font:inherit;font-size:12.5px;border:1px dashed #b9c3d3;border-radius:999px;padding:3px 8px;background:#fff;color:#3b4252;cursor:pointer;max-width:240px}
.bpnew{display:inline-flex;gap:5px;align-items:center}.bpnew[hidden]{display:none}.bpnew input{font:inherit;font-size:12.5px;border:1px solid #d5dbe5;border-radius:8px;padding:3px 8px;width:170px}
.bpx{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.bpx .sp{flex:1}
.bpside{border-left:1px solid #eee;padding-left:16px;display:flex;flex-direction:column;gap:10px}
.bpstats{display:grid;grid-template-columns:1fr 1fr;gap:8px}.bpst{border:1px solid #e6e9ee;border-radius:10px;padding:8px 10px;background:#fff;border-left:4px solid var(--c)}.bpst b{display:block;font-size:18px;line-height:1.2}.bpst span{display:block;font-size:11.5px;line-height:1.3;color:#5a6270}
.bpiqs{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:5px}.iqc{display:inline-flex;align-items:center;gap:5px;border:1px solid var(--c);background:color-mix(in srgb,var(--c) 10%,#fff);border-radius:999px;padding:1px 9px;font-size:11.5px;font-weight:600}.iqc i{width:7px;height:7px;border-radius:50%;background:var(--c)}
.bprecs{margin-top:14px;border-top:1px solid #eee;padding-top:10px}#bp-recs{columns:2 380px;column-gap:28px;padding-left:18px;font-size:13px;margin:4px 0 4px}#bp-recs li{margin:0 0 7px;break-inside:avoid}
.bptbx{margin-top:14px;border-top:1px solid #eee;padding-top:10px}
.tbcs{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:12px}
.tbc{border:1px solid #d9d2f3;background:#fff;border-radius:14px;padding:10px 12px;display:flex;flex-direction:column;gap:7px;border-top:4px solid #7B5CD6}
.tbch{display:flex;align-items:center;gap:8px}.tbci{width:28px;height:28px;border-radius:8px;background:#f1edff;color:#5B3FD0;display:inline-flex;align-items:center;justify-content:center;flex:none}
.tbcn{flex:1;font:inherit;font-weight:700;font-size:14px;border:1px solid transparent;border-radius:6px;padding:3px 6px;background:transparent;min-width:0}.tbcn:hover{border-color:#e3e7ef}
.tbsc{font:inherit;font-size:12px;color:#5a6270;border:1px solid transparent;border-radius:6px;padding:2px 6px;background:transparent}.tbsc:hover{border-color:#e3e7ef}
.tbtl{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:5px}
.tbtl li{display:flex;align-items:center;gap:7px;border:1px solid #eef0f4;border-radius:10px;padding:5px 6px 5px 7px;background:#fbfbfd}
.kb{display:inline-block;font-size:10.5px;font-weight:700;color:#fff;background:var(--k);border-radius:5px;padding:1px 6px;white-space:nowrap;min-width:46px;text-align:center}
.tbtx{flex:1;min-width:0;display:flex;flex-direction:column}.tbtx input{font:inherit;font-size:12.5px;font-weight:600;border:1px solid transparent;border-radius:5px;padding:1px 4px;background:transparent;width:100%}
.tbtx input.tbtd{font-weight:400;font-size:11.5px;color:#5a6270}.tbtx input:hover{border-color:#e3e7ef;background:#fff}
.tbap{display:inline-flex;align-items:center;gap:4px;font-size:11px;color:#5a6270;white-space:nowrap}
.tbused{font-size:12px;color:#5a6270;display:flex;align-items:center;flex-wrap:wrap}.tbused em{font-style:normal;margin-left:4px}
.xpg{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;margin:6px 0 8px}
.xpc{border:1px solid #e3e7ef;border-radius:12px;padding:10px 12px;background:#fff;border-top:4px solid var(--brand)}.xpc.lead{box-shadow:0 0 0 2px color-mix(in srgb,var(--brand) 25%,transparent)}
.xph{display:flex;align-items:center;gap:6px}.xph b{font-size:14px}.xph kbd{margin-left:auto;font:inherit;font-size:11px;font-weight:700;background:#f1f3f6;border:1px solid #dfe3ea;border-radius:5px;padding:0 6px}
.xpl{font-size:10.5px;font-weight:700;color:#fff;background:var(--brand);border-radius:999px;padding:1px 8px;white-space:nowrap}
.xpc p{margin:6px 0;font-size:13px}.xpw{font-size:11.5px;font-weight:600;color:#5a6270}
.xpc p.xpv{font-size:12px;color:#4d4866;background:#f6f4ff;border-left:3px solid #7B5CD6;border-radius:6px;padding:5px 8px}
.sr.vsn>div{background:#f6f4ff;border:1px solid #e4def8;border-left:3px solid #7B5CD6;border-radius:8px;padding:8px 11px}.sr.vsn>div p{margin:0;font-size:14px}
@media print{.bpbar button,.bpbar .bpmore,#bp-add,#bp-addtb,#bp-expand,.bpx,.bpsel,.tbrm,.hand .acts button{display:none!important}.bpab{display:none}}
@media (max-width:1100px){.bphead,.bpgrid{grid-template-columns:minmax(0,1fr)}.bpgrid>*,.bpags,.bpa,.bpside{min-width:0}.bpside{border-left:0;padding-left:0}.bpa .row3{grid-template-columns:1fr}}
@media (max-width:640px){.bpa .row2,.bpstats{grid-template-columns:minmax(0,1fr)}.bpah{flex-wrap:wrap}.bpatb{max-width:100%}.tbcs{grid-template-columns:minmax(0,1fr)}.bpnew input{width:100%}.why li{flex-wrap:wrap}.why .src{max-width:100%;text-align:left}}
"""
JS_BP = r"""
(function(){
  'use strict';
  var GD = window.GUIDE_DATA || {}; function $(s, r){ return (r||document).querySelector(s); } function $$(s, r){ return Array.prototype.slice.call((r||document).querySelectorAll(s)); }
  function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  /* ---- play the handoffs ---- */
  var hi = -1, HL = $$('.handl li');
  function hshow(){ HL.forEach(function(li, k){ li.classList.toggle('on', hi<0 || k===hi); }); var on = hi<0 ? null : HL[hi];
    $$('#arch2 .ag').forEach(function(a){ var id = a.getAttribute('data-ag'); var lit = on && (id===on.getAttribute('data-from') || id===on.getAttribute('data-to') || ((on.getAttribute('data-from')||'')+(on.getAttribute('data-to')||'')).indexOf(id)>=0 && id!=='decision'); a.classList.toggle('lit', !!lit); a.classList.toggle('dim', !!on && !lit); }); }
  if ($('#hand-next')){ $('#hand-next').onclick = function(){ hi = (hi+1) % HL.length; hshow(); }; $('#hand-prev').onclick = function(){ hi = Math.max(0, hi-1); hshow(); }; $('#hand-all').onclick = function(){ hi = -1; hshow(); }; }
  /* ---- agent blueprint ---- */
  var B0 = GD.blueprint; if (!B0 || !$('#bp')) return;
  var CTX = B0.context || {};
  var KEY = 'iq-blueprint-v2:'+B0.org+':'+B0.useCase;
  function fresh(){ var x = JSON.parse(JSON.stringify(B0)); delete x.context; return x; }
  function migrate(x){ if (!x || !Array.isArray(x.agents)) return fresh(); var f = fresh(); if (!Array.isArray(x.toolboxes)) x.toolboxes = f.toolboxes; if (!Array.isArray(x.channels)) x.channels = f.channels;
    x.agents.forEach(function(a){ a.toolboxes = a.toolboxes||[]; a.tools = a.tools||[]; a.iq = a.iq||[]; }); x.toolboxes.forEach(function(t){ t.tools = t.tools||[]; }); ['inputs','outputs','pains','goals','outcomes','risks','models'].forEach(function(k){ if (!Array.isArray(x[k])) x[k] = f[k]||[]; }); x.iqSources = x.iqSources || f.iqSources; if (!x.plugin && f.plugin) x.plugin = f.plugin; delete x.context; return x; }
  var B = fresh(), restored = false, OPEN = {};
  try { var saved = localStorage.getItem(KEY); if (saved){ B = migrate(JSON.parse(saved)); restored = true; } } catch(e){}
  var IQ = {work:['Work IQ','#0078D4'], fabric:['Fabric IQ','#1FB89A'], foundry:['Foundry IQ','#7B5CD6'], web:['Web IQ','#C27C0E']};
  var CH = {console:'Operations console', copilot:'Microsoft Copilot', teams:'Teams channel', website:'Customer website', voice:'Voice agent'};
  var STG = [['investigates','Investigates'],['alternatives','Develops alternatives'],['coordinates','Coordinates'],['executes','Executes approved work'],['monitors','Monitors']];
  var RT = [['prompt','Prompt agent'],['hosted','Hosted agent'],['copilot-studio','Copilot Studio agent'],['voice','Voice agent']];
  var FW = ['', 'Microsoft Agent Framework', 'LangGraph', 'Claude Agent SDK', 'GitHub Copilot SDK', 'OpenAI Agents SDK', 'Your own code'];
  var MD = ['OpenAI', 'Anthropic', 'Microsoft MAI', 'Meta', 'Mistral AI', 'xAI', 'DeepSeek', 'Cohere'];
  var KN = {iq:'IQ', mcp:'MCP', a2a:'A2A', openapi:'OpenAPI', builtin:'Built-in', skill:'Skill', action:'Action', custom:'Custom', direct:'Direct'};
  var KC = {iq:'#5B5FC7', mcp:'#0F6CBD', a2a:'#8764B8', openapi:'#B4009E', builtin:'#107C10', skill:'#CA5010', action:'#C50F1F', custom:'#69797E', direct:'#4F6BED'};
  var PLF = [['guidance','Guidance','One level per line, such as Process: … or Scenario: …'],['skills','Skills','Reusable steps the agents follow'],['tools','Tools','The tools and Microsoft IQ sources it brings'],['sources','Trusted sources','The documents and data agents cite'],['approvals','Approvals','Actions a person approves first'],['guardrails','Guardrails','Rules every agent inherits'],['usedIn','Reused in','Where people and agents use it']];
  var CAT = [
    ['Microsoft IQ', [['iq-work','iq','Work IQ','Mail, chats, meetings and files, for the signed-in employee','work'], ['iq-fabric','iq','Fabric IQ','The ontology and the semantic models people already trust','fabric'], ['iq-foundry','iq','Foundry IQ knowledge base','Permission-aware retrieval over policies and documents','foundry'], ['iq-web','iq','Web IQ · Auto, with Scopes','Fresh web results kept to the sites you allow, cited with the retrieval time','web'], ['iq-kg','iq','Foundry IQ knowledge graph','Facts linked across documents with your ontology, every link cited','foundry'], ['iq-retrieve','iq','Work IQ Retrieve','Permission-trimmed Microsoft 365 content and connector data in one call','work'], ['iq-listen','iq','Work IQ Listen','Starts an agent when a reply lands, a file changes or a meeting ends','work']]],
    ['Connect your systems', [['plugin','mcp','Business plugin','The shared guidance, skills, tools and sources every agent inherits, over MCP'], ['mcp','mcp','MCP server','A remote Model Context Protocol server, such as a line-of-business system'], ['genie','mcp','Azure Databricks Genie','Read-only questions over Unity Catalog data, through the Genie MCP server'], ['a2a','a2a','Agent-to-agent (A2A)','Calls another agent, yours or a partner\u2019s, over the A2A protocol'], ['openapi','openapi','OpenAPI tool','A REST API described by an OpenAPI specification']]],
    ['Built-in tools', [['aisearch','builtin','Foundry IQ (Azure AI Search)','Searches an existing search index'], ['code','builtin','Code interpreter','Runs Python to calculate, chart and transform data'], ['filesearch','builtin','File search','Searches files the agent was given'], ['browser','builtin','Browser automation','Completes steps on a website'], ['toolsearch','builtin','Tool search','Lets agents find the right tool at run time'], ['skill','skill','Skill','A reusable, multi-step workflow']]],
    ['Actions', [['action','action','Action with approval','A write action that waits for a person to approve']]],
    ['Your own', [['custom','custom','Custom tool','Name it and describe what it does']]]];
  var DIRECT = [['sharepoint','SharePoint','Grounds the agent in SharePoint content'], ['fabricagent','Fabric data agent','Asks a Fabric data agent'], ['functions','Azure Functions','Runs serverless code'], ['function','Function calling','Runs a function in your application'], ['bing','Grounding with Bing','Grounds answers in Bing search'], ['computer','Computer use','Operates a desktop or browser like a person'], ['image','Image generation','Creates images']];
  function catItem(id){ for (var g=0; g<CAT.length; g++) for (var i=0; i<CAT[g][1].length; i++) if (CAT[g][1][i][0]===id) return CAT[g][1][i]; return null; }
  function opt(list, v){ return list.map(function(o){ var k = Array.isArray(o)?o[0]:o, l = Array.isArray(o)?o[1]:(o||'None (configured in Foundry)'); return '<option value="'+esc(k)+'"'+(k===v?' selected':'')+'>'+esc(l)+'</option>'; }).join(''); }
  function initials(n){ return String(n||'?').split(/\s+/).filter(function(w){ return /^[A-Za-z0-9]/.test(w); }).slice(0,2).map(function(w){ return w[0]; }).join('').toUpperCase(); }
  function stgName(k){ return (STG.filter(function(x){ return x[0]===k; })[0]||['',''])[1]; }
  function rtName(k){ return (RT.filter(function(x){ return x[0]===k; })[0]||['',k])[1]; }
  function tbById(id){ return B.toolboxes.filter(function(t){ return t.id===id; })[0]; }
  function ordered(){ var o = STG.map(function(s){ return s[0]; }); return B.agents.map(function(a, i){ return {a:a, i:i}; }).sort(function(x, y){ return (o.indexOf(x.a.stage) - o.indexOf(y.a.stage)) || (x.i - y.i); }).map(function(x){ return x.a; }); }
  var hold = 0; function status(t, sticky){ if (!sticky && Date.now() < hold) return; var s = $('#bp-status'); if (s) s.textContent = t; if (sticky) hold = Date.now() + 4000; }
  var tmr = null; function persist(){ clearTimeout(tmr); tmr = setTimeout(function(){ try { localStorage.setItem(KEY, JSON.stringify(B)); status('Saved in this browser · '+new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'})); } catch(e){} }, 400); }
  function usedIQ(){ var u = {}; B.agents.forEach(function(a){ (a.iq||[]).forEach(function(k){ u[k] = 1; }); }); B.toolboxes.forEach(function(t){ t.tools.forEach(function(x){ if (x.kind==='iq' && x.iq) u[x.iq] = 1; }); }); return ['work','fabric','foundry','web'].filter(function(k){ return u[k]; }); }
  function allTools(){ var o = []; B.toolboxes.forEach(function(t){ t.tools.forEach(function(x){ o.push(x); }); }); return o; }
  function hasTool(re, kind){ return allTools().some(function(x){ return (!kind || x.kind===kind) && re.test(x.name+' '+(x.desc||'')); }); }
  function directTools(){ var names = {}; B.toolboxes.forEach(function(t){ t.tools.forEach(function(x){ names[x.name] = 1; }); }); var o = []; B.agents.forEach(function(a){ (a.tools||[]).forEach(function(n){ if (!names[n] && DIRECT.some(function(d){ return d[1]===n; }) && o.indexOf(n)<0) o.push(n); }); }); return o; }
  function recs(){ var r = [], hosted = B.agents.filter(function(a){ return a.runtime==='hosted'; }), u = usedIQ(), pubCh = B.channels.indexOf('website')>=0 || B.channels.indexOf('voice')>=0;
    r.push('Start every agent as a prompt agent in Microsoft Foundry. '+(hosted.length ? 'Keep hosted agents only where custom code or a framework earns its place: '+hosted.map(function(a){ return a.name+(a.framework?' ('+a.framework+')':''); }).join(', ')+'.' : 'Move to a hosted agent only when custom code or a framework is needed.'));
    if (u.indexOf('fabric')>=0) r.push('Ground the numbers in Fabric IQ: generate the ontology from the Power BI semantic models people already trust'+(B.models.length ? ' ('+B.models.join(', ')+')' : '')+'. People can ask those models in Microsoft Copilot today, with no agent.');
    if (u.indexOf('foundry')>=0) r.push('Put policies and procedures in one Foundry IQ knowledge base'+(B.kb?' ('+B.kb+')':'')+' that every agent queries and cites, as the person asking.');
    if (u.indexOf('work')>=0) r.push('Use Work IQ only in agents that act for employees, with the signed-in person\u2019s permissions'+(pubCh ? '. Customer-facing channels (website, voice) use Fabric IQ and Foundry IQ only.' : '.'));
    if (u.indexOf('web')>=0) r.push('Keep Web IQ for steps where fresh public information changes the decision: use Auto mode, keep it to the sites you trust with Scopes, and show the source and retrieval time.');
    if (B.plugin && B.plugin.name) r.push('Package the shared know-how once as the '+B.plugin.name+' business plugin ('+PLF.slice(0, 5).map(function(l){ return (B.plugin[l[0]]||[]).length+' '+l[1].toLowerCase(); }).join(', ')+'), so every agent, Microsoft Copilot and Teams inherit the same guidance, skills, sources and approvals. Your Microsoft contact can confirm how to start with business plugins.');
    if (hasTool(/knowledge graph/i)) r.push('Add a knowledge graph to the Foundry IQ knowledge base when answers depend on facts spread across documents: it links them with your ontology and keeps the source of every link.');
    if (hasTool(/listen/i)) r.push('Start monitoring agents from events with Work IQ Listen, so they act when a reply lands or a meeting ends, not only when someone asks.');
    if (hasTool(/retrieve/i)) r.push('Use Work IQ Retrieve to bring permission-trimmed Microsoft 365 content and connector data into an agent in one call.');
    if (hosted.length) r.push('Choose where each hosted agent runs: Foundry-hosted and managed by Microsoft, Foundry-hosted on your own Azure Kubernetes Service cluster, or your own containers. The code, toolboxes and identity stay the same.');
    r.push('Curate tools once in Foundry Toolboxes ('+B.toolboxes.length+' here, '+allTools().length+' tools), so every agent reaches them through one endpoint with central sign-in, guardrails and versions. Gate every write action behind '+(B.approver||'a person')+'\u2019s approval.');
    if (hasTool(/genie|databricks/i)) r.push('Ask governed analytics questions through Azure Databricks Genie: add its MCP server to the toolbox with OAuth identity passthrough. Genie writes and runs the SQL, keeps Unity Catalog permissions and only reads data.');
    if (hasTool(/./, 'mcp') && allTools().filter(function(x){ return x.kind==='mcp' && !/genie|databricks/i.test(x.name); }).length) r.push('Register each MCP server once in a toolbox, with Microsoft Entra ID or OAuth sign-in, limit it to the tools you need, treat its tool descriptions as untrusted input and require approval for tools that write.');
    if (hasTool(/./, 'a2a')) r.push('Use agent-to-agent (A2A) to call agents that other teams or partners already run, instead of rebuilding them; the calling agent keeps control of the conversation.');
    if (hasTool(/./, 'openapi')) r.push('Wrap line-of-business REST APIs as OpenAPI tools in the toolbox, and keep write operations behind approval.');
    if (allTools().length > 12) r.push('Turn on tool search in the toolbox so agents see only the tools a request needs, and pin the ones they always use.');
    if (directTools().length) r.push(directTools().join(', ')+' attach to the agent directly rather than through a toolbox; keep them few and owned by the agent\u2019s team.');
    r.push('Give every agent its own Microsoft Entra Agent ID, keep sensitivity labels on the data, and register the agents in Agent 365.');
    if (B.channels.indexOf('teams')>=0 || B.channels.indexOf('copilot')>=0) r.push('Publish the agents from Foundry to Microsoft Teams and Microsoft Copilot, where people @mention them in channels and chats.');
    if (B.channels.indexOf('voice')>=0) r.push('Build the voice front door as a Foundry voice agent with a natural HD voice that hands complex steps to the specialist agents and keeps a person one step away.');
    if (B.channels.indexOf('voice')>=0) r.push('Choose the production voice by ear: the demo plays a synthetic preview voice from the browser, so listen to two or three Azure Speech HD voices (such as Ava or Andrew Dragon HD Latest) with the people who take these calls today, and pick the one that fits your brand.');
    r.push('Run the improvement loop before and after go-live: Insights groups what goes wrong in production, experts annotate what good looks like, Agent Optimizer scores candidates on quality, latency and cost per successful case, people approve what ships, and training is used only when configuration stops helping.');
    return r; }

  function plugHTML(){ var P = B.plugin; if (!P) return '<div class="bpph"><span class="bppi">P</span><div><b>Business plugin</b><span class="mut">The know-how every agent inherits. None yet.</span></div><span class="sp"></span><button type="button" class="btn sm" data-plugadd>+ Add a business plugin</button></div>';
    var cnt = PLF.map(function(l){ var n = (P[l[0]]||[]).length; return n ? '<span class="bppc"><b>'+n+'</b> '+esc(l[1].toLowerCase())+'</span>' : ''; }).join('');
    var h = '<div class="bpph"><span class="bppi">P</span><div><b>'+esc(P.name||'Business plugin')+'</b><span class="mut">'+esc((P.org?P.org+' · business plugin':'Business plugin')+' · '+(P.owner||'Add an owner')+(P.version?' · version '+P.version:''))+'</span></div><div class="bppcs">'+cnt+'</div><span class="sp"></span><button type="button" class="btn sm" data-plugedit aria-expanded="'+(!!OPEN.plug)+'">'+(OPEN.plug?'Done':'Edit')+'</button></div>';
    if (OPEN.plug) h += '<div class="bppe"><div class="bppr"><label class="bpl">Name<input data-pf="name" value="'+esc(P.name||'')+'"></label><label class="bpl">Owner<input data-pf="owner" value="'+esc(P.owner||'')+'"></label><label class="bpl">Version<input data-pf="version" value="'+esc(P.version||'')+'"></label></div><div class="bppg">'+PLF.map(function(l){ return '<label class="bpl">'+esc(l[1])+'<span class="mut">'+esc(l[2])+'</span><textarea rows="4" data-pf="'+l[0]+'" data-pl="1">'+esc((P[l[0]]||[]).join('\n'))+'</textarea></label>'; }).join('')+'</div></div>';
    else h += '<div class="bppv">'+PLF.slice(0, 6).map(function(l){ var a = P[l[0]]||[]; return a.length ? '<div><span class="eye">'+esc(l[1])+'</span><ul>'+a.slice(0, 4).map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+(a.length>4 ? '<li class="mut">+'+(a.length-4)+' more</li>' : '')+'</ul></div>' : ''; }).join('')+'</div>';
    return h; }
  function plugDraw(){ var pg = $('#bp-plug'); if (pg) pg.innerHTML = plugHTML(); }
  function plugExport(){ var P = B.plugin||{}; return '<div class="card"><dl class="kv"><dt>Plugin</dt><dd><b>'+esc(P.name||'')+'</b></dd><dt>Owner</dt><dd>'+esc((P.owner||'')+(P.version?' · version '+P.version:''))+'</dd>'+PLF.map(function(l){ var a = P[l[0]]||[]; return a.length ? '<dt>'+esc(l[1])+'</dt><dd><ul class="recs">'+a.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul></dd>' : ''; }).join('')+'</dl></div><p class="mut">One governed package of the know-how every agent inherits: guidance, skills, tools, trusted sources and approvals. Build it once and reuse it wherever agents run: Microsoft Copilot, Microsoft Teams, GitHub Copilot or Microsoft Foundry through MCP. Your Microsoft contact can confirm how to start with business plugins.</p>'; }
  /* ---- rendering ---- */
  function head(){ $('#bp-head').innerHTML = '<label class="bpl">Use case<input data-f="useCase" value="'+esc(B.useCase)+'"></label><label class="bpl">Outcome<textarea data-f="outcome" rows="2">'+esc(B.outcome)+'</textarea></label><label class="bpl">Primary user<input data-f="user" value="'+esc(B.user)+'"></label><label class="bpl">Approver<input data-f="approver" value="'+esc(B.approver)+'"></label>'+
    '<div class="bpchs"><span class="bpl" style="flex-direction:row;align-items:center;margin-right:4px">Where people meet the agents</span>'+Object.keys(CH).map(function(k){ return '<button type="button" data-ch="'+k+'" class="'+(B.channels.indexOf(k)>=0?'on':'')+'" aria-pressed="'+(B.channels.indexOf(k)>=0)+'">'+esc(CH[k])+'</button>'; }).join('')+'</div>'; }
  function iqDots(a){ return (a.iq||[]).map(function(k){ return IQ[k] ? '<i style="background:'+IQ[k][1]+'" title="'+IQ[k][0]+'"></i>' : ''; }).join(''); }
  function summary(a){ return esc(stgName(a.stage))+' · '+esc(rtName(a.runtime))+(a.framework?' · '+esc(a.framework):'')+' · '+esc(a.model)+(a.minutes?' · ~'+esc(a.minutes)+' min':''); }
  function rowHead(a, i){ var tbn = (a.toolboxes||[]).map(tbById).filter(Boolean).map(function(t){ return t.name; });
    return '<span class="bpav">'+esc(initials(a.name))+'</span><span class="bpat"><b>'+esc(a.name||'Unnamed agent')+'</b><span>'+summary(a)+'</span></span><span class="bpaiq">'+iqDots(a)+'</span>'+
      '<span class="bpatb" title="Toolboxes">'+(tbn.length ? esc(tbn.join(' · ')) : '<em>No toolbox</em>')+'</span>'+(a.approval?'<span class="bpaap">Approval</span>':'')+
      '<button type="button" class="btn sm" data-edit="'+i+'" aria-expanded="'+(!!OPEN[i])+'">'+(OPEN[i]?'Done':'Edit')+'</button>'; }
  function editor(a, i){ var tbs = B.toolboxes, inTb = {}; (a.toolboxes||[]).forEach(function(id){ var t = tbById(id); if (t) t.tools.forEach(function(x){ inTb[x.name] = 1; }); });
    var addOpts = '<option value="">+ Add a tool…</option>'+(Object.keys(inTb).length ? '<optgroup label="From its toolboxes">'+Object.keys(inTb).filter(function(n){ return (a.tools||[]).indexOf(n)<0; }).map(function(n){ return '<option value="tb:'+esc(n)+'">'+esc(n)+'</option>'; }).join('')+'</optgroup>' : '')+
      '<optgroup label="Attached to the agent directly">'+DIRECT.filter(function(d){ return (a.tools||[]).indexOf(d[1])<0; }).map(function(d){ return '<option value="dir:'+esc(d[1])+'">'+esc(d[1])+'</option>'; }).join('')+'</optgroup><optgroup label="Your own"><option value="custom">Custom tool…</option></optgroup>';
    return '<div class="bpab"><div class="row2"><label class="bpl">Agent name<input data-a="name" value="'+esc(a.name)+'"></label><label class="bpl">Step<select data-a="stage">'+opt(STG, a.stage)+'</select></label></div>'+
      '<label class="bpl">Job<textarea data-a="role" rows="2">'+esc(a.role)+'</textarea></label>'+
      '<div class="row3"><label class="bpl">Runtime<select data-a="runtime">'+opt(RT, a.runtime)+'</select></label><label class="bpl">Framework<select data-a="framework">'+opt(FW, a.framework||'')+'</select></label><label class="bpl">Model family<select data-a="model">'+opt(MD, a.model)+'</select></label></div>'+
      '<div class="bpl">Context (Microsoft IQ)<div class="bpiq">'+Object.keys(IQ).map(function(k){ var on = (a.iq||[]).indexOf(k)>=0; return '<button type="button" data-iq="'+k+'" style="--c:'+IQ[k][1]+'" class="'+(on?'on':'')+'" aria-pressed="'+on+'">'+IQ[k][0]+'</button>'; }).join('')+'</div></div>'+
      '<div class="bpl">Foundry Toolboxes it uses<div class="bpiq">'+tbs.map(function(t){ var on = (a.toolboxes||[]).indexOf(t.id)>=0; return '<button type="button" data-atb="'+esc(t.id)+'" style="--c:#5B5FC7" class="'+(on?'on':'')+'" aria-pressed="'+on+'">'+esc(t.name||'Toolbox')+'</button>'; }).join('')+(tbs.length?'':'<span class="mut">Add a toolbox below first.</span>')+'</div></div>'+
      '<div class="bpl">Tools it calls<div class="bptl">'+(a.tools||[]).map(function(n, k){ return '<span class="bptc">'+esc(n)+'<button type="button" data-atrm="'+k+'" aria-label="Remove '+esc(n)+'">×</button></span>'; }).join('')+'<select class="bpsel" data-atadd="1" aria-label="Add a tool to this agent">'+addOpts+'</select><span class="bpnew" hidden><input data-atnew="1" placeholder="Name the tool" aria-label="Name of the new tool"><button type="button" class="btn sm" data-atok="1">Add</button></span></div></div>'+
      '<div class="row2"><label class="bpl">Minutes of work per case<input type="number" min="0.25" max="45" step="0.25" data-a="minutes" value="'+esc(a.minutes==null?'':a.minutes)+'"></label><label class="bpl bpck"><input type="checkbox" data-a="approval"'+(a.approval?' checked':'')+'> Needs human approval</label></div>'+
      '<label class="bpl">Starter prompt<textarea data-a="prompt" rows="5">'+esc(a.prompt)+'</textarea></label>'+
      '<div class="bpx"><button type="button" class="btn sm" data-cprompt="'+i+'">Copy prompt</button><span class="sp"></span><button type="button" class="btn sm" data-dup="'+i+'">Duplicate</button><button type="button" class="btn sm" data-rm="'+i+'">Remove</button><button type="button" class="btn sm primary" data-edit="'+i+'">Done</button></div></div>'; }
  function agentsHTML(){ return B.agents.map(function(a, i){ return '<div class="bpa'+(OPEN[i]?' open':'')+'" data-i="'+i+'"><div class="bpah">'+rowHead(a, i)+'</div>'+(OPEN[i] ? editor(a, i) : '')+'</div>'; }).join(''); }
  function catOptions(){ return '<option value="">+ Add a tool…</option>'+CAT.map(function(g){ return '<optgroup label="'+esc(g[0])+'">'+g[1].map(function(c){ return '<option value="'+c[0]+'">'+esc(c[2])+'</option>'; }).join('')+'</optgroup>'; }).join(''); }
  function kindBadge(x){ var c = x.kind==='iq' && IQ[x.iq] ? IQ[x.iq][1] : (KC[x.kind]||'#69797E'); return '<span class="kb" style="--k:'+c+'">'+esc(x.kind==='iq' && IQ[x.iq] ? IQ[x.iq][0] : (KN[x.kind]||'Tool'))+'</span>'; }
  function tbxHTML(){ return B.toolboxes.map(function(t, ti){ var users = B.agents.filter(function(a){ return (a.toolboxes||[]).indexOf(t.id)>=0; });
    return '<div class="tbc" data-t="'+ti+'"><div class="tbch"><span class="tbci" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="2.5" y="6" width="15" height="10.5" rx="2"/><path d="M7 6V4.5h6V6M2.5 10.5h15"/></svg></span><input class="tbcn" data-tbf="name" value="'+esc(t.name)+'" aria-label="Toolbox name"><button type="button" class="tbrm" data-tbrm="'+ti+'" title="Remove this toolbox" aria-label="Remove this toolbox">×</button></div>'+
      '<input class="tbsc" data-tbf="scope" value="'+esc(t.scope||'')+'" placeholder="Who owns it, and who uses it" aria-label="Toolbox owner and scope">'+
      '<ul class="tbtl">'+t.tools.map(function(x, k){ return '<li data-k="'+k+'">'+kindBadge(x)+'<span class="tbtx"><input data-tt="name" value="'+esc(x.name)+'" aria-label="Tool name"><input class="tbtd" data-tt="desc" value="'+esc(x.desc||'')+'" placeholder="What it does here" aria-label="What the tool does"></span>'+
        (x.kind==='iq' || x.kind==='builtin' ? '' : '<label class="tbap" title="A person approves before this tool changes anything"><input type="checkbox" data-tt="approval"'+(x.approval?' checked':'')+'> Approval</label>')+'<button type="button" class="tbrm" data-ttrm="'+k+'" aria-label="Remove '+esc(x.name)+'">×</button></li>'; }).join('')+'</ul>'+
      '<select class="bpsel" data-tbadd="'+ti+'" aria-label="Add a tool to '+esc(t.name)+'">'+catOptions()+'</select>'+
      '<div class="tbused">Used by '+(users.length ? users.map(function(a){ return '<span class="bpav sm" title="'+esc(a.name)+'">'+esc(initials(a.name))+'</span>'; }).join('') : '<em>no agent yet</em>')+'</div></div>'; }).join('') || '<p class="mut">No toolbox yet. Add one to share tools across the agents.</p>'; }
  function stats(){ var pre = B.agents.filter(function(a){ return ['investigates','alternatives','coordinates'].indexOf(a.stage)>=0; }).reduce(function(s, a){ return s + (+a.minutes||0); }, 0), appr = B.agents.filter(function(a){ return a.approval; }).length + allTools().filter(function(x){ return x.approval; }).length;
    function st(n, l, c){ return '<div class="bpst" style="--c:'+c+'"><b>'+n+'</b><span>'+esc(l)+'</span></div>'; }
    return st(B.agents.length, 'agents', '#0F6CBD')+st(B.toolboxes.length, 'toolboxes', '#7B5CD6')+st(allTools().length, 'tools', '#5B5FC7')+st(appr, 'approval points', '#C27C0E')+
      st(pre ? '~'+(Math.round(pre*10)/10)+' min' : '\u2013', 'agent work before the decision', '#1FB89A')+st(B.channels.length, 'places people meet the agents', '#0078D4')+
      '<div class="bpiqs">'+usedIQ().map(function(k){ return '<span class="iqc" style="--c:'+IQ[k][1]+'"><i></i>'+IQ[k][0]+'</span>'; }).join('')+'</div>'; }
  function side(){ $('#bp-recs').innerHTML = recs().map(function(x){ return '<li>'+esc(x)+'</li>'; }).join(''); $('#bp-count').textContent = '('+B.agents.length+')'; var s = $('#bp-stats'); if (s) s.innerHTML = stats(); var n = $('#bp-notes'); if (n && document.activeElement!==n) n.value = B.notes||''; }
  function svg(){ var W = 1180, pad = 20, x0 = pad, chs = B.channels, ags = ordered();
    var perRow = Math.min(6, Math.max(1, ags.length)), cw = (W - 2*pad - (perRow-1)*16)/perRow, rows = Math.ceil(ags.length/perRow), y = 16, out = [];
    function t(x, y, s, o){ o = o||{}; return '<text x="'+x+'" y="'+y+'" font-family="Segoe UI, Arial, sans-serif" font-size="'+(o.size||12)+'" font-weight="'+(o.w||400)+'" fill="'+(o.c||'#1b1a19')+'"'+(o.a?' text-anchor="'+o.a+'"':'')+'>'+esc(s)+'</text>'; }
    function clip(s, n){ s = String(s||''); return s.length>n ? s.slice(0, Math.max(1, n-1))+'…' : s; }
    out.push(t(x0, y+12, 'Agent blueprint · '+B.org+' · '+B.useCase, {size:15, w:700})); y += 30;
    out.push(t(x0, y+10, 'WHERE PEOPLE MEET THE AGENTS', {size:10.5, w:700, c:'#5a6270'})); y += 16;
    var cx = x0; chs.forEach(function(k){ var pub = (k==='website'||k==='voice'), lab = CH[k]+(pub?' · no Work IQ':''), w = Math.max(140, lab.length*6.9+28); out.push('<rect x="'+cx+'" y="'+y+'" width="'+w+'" height="30" rx="15" fill="'+(pub?'#fff8ea':'#f3f8fd')+'" stroke="'+(pub?'#e7c27a':'#9cc3ea')+'"/>'+t(cx+w/2, y+19, lab, {size:11.5, w:600, a:'middle'})); cx += w+10; }); y += 46;
    out.push('<path d="M'+(W/2)+' '+(y-12)+' v10" stroke="#9aa7b8" stroke-width="2"/>');
    if (B.plugin && B.plugin.name){ var pc = PLF.slice(0, 5).map(function(l){ var n = (B.plugin[l[0]]||[]).length; return n ? n+' '+l[1].toLowerCase() : ''; }).filter(Boolean).join(' · '); var bl = (B.plugin.org ? String(B.plugin.org).toUpperCase()+' · ' : '')+'BUSINESS PLUGIN', bx = x0 + 24 + bl.length*6.4; out.push('<rect x="'+x0+'" y="'+y+'" width="'+(W-2*pad)+'" height="34" rx="10" fill="#f4efff" stroke="#c8b6f2"/>'+t(x0+12, y+21, bl, {size:10, w:700, c:'#5B3FD0'})+t(bx, y+21, clip(B.plugin.name+(pc?' · '+pc:'')+' · inherited by every agent', 150), {size:12, w:600})); y += 46; out.push('<path d="M'+(W/2)+' '+(y-12)+' v10" stroke="#9aa7b8" stroke-width="2"/>'); }
    var pat = B.orchestration && B.orchestration.pattern, PAT = {concurrent:'CONCURRENT: AGENTS WHOSE INPUTS ARE READY RUN IN PARALLEL (‖)', manager:'MANAGER: A COORDINATOR ASSIGNS WORK, AGENTS RUN IN PARALLEL (‖)', sequential:'SEQUENTIAL: EACH AGENT HANDS OFF TO THE NEXT', handoff:'HANDOFF: EACH AGENT PASSES THE CASE ON', 'group-chat':'GROUP CHAT: AGENTS TAKE TURNS IN ONE THREAD (⇄)', magentic:'MAGENTIC: A MANAGER PLANS, DELEGATES AND RE-PLANS (‖)', combined:'COMBINED: EACH PART OF THE PROCESS USES ITS OWN PATTERN'};
    function pOf(x){ var O = B.orchestration||{}, sg = O.segments||[]; for (var j=0;j<sg.length;j++) if ((sg[j].agents||[]).indexOf(x.id)>=0) return sg[j].pattern; return O.pattern==='combined' ? 'sequential' : O.pattern; }
    out.push(t(x0, y+10, 'AGENTS IN MICROSOFT FOUNDRY'+(PAT[pat] ? ' · '+PAT[pat] : ''), {size:10.5, w:700, c:'#5a6270'})); y += 16;
    ags.forEach(function(a, i){ var r = Math.floor(i/perRow), c = i%perRow, ax = x0 + c*(cw+16), ay = y + r*104;
      out.push('<rect x="'+ax+'" y="'+ay+'" width="'+cw+'" height="92" rx="12" fill="#fff" stroke="'+(a.approval?'#e7c27a':'#cfd8e3')+'" stroke-width="1.4"/><rect x="'+ax+'" y="'+ay+'" width="'+cw+'" height="5" rx="2" fill="var(--brand, #0F6CBD)"/>');
      out.push('<rect x="'+(ax+10)+'" y="'+(ay+14)+'" width="26" height="26" rx="7" fill="#0F6CBD"/>'+t(ax+23, ay+31, initials(a.name), {size:10.5, w:700, c:'#fff', a:'middle'}));
      out.push(t(ax+44, ay+26, clip(a.name, Math.floor((cw-50)/6.6)), {size:12.5, w:700}));
      out.push(t(ax+44, ay+42, clip(rtName(a.runtime)+' · '+a.model, Math.floor((cw-50)/5.8)), {size:10.5, c:'#5a6270'}));
      out.push(t(ax+10, ay+62, clip(stgName(a.stage)+(a.minutes?' · ~'+a.minutes+' min':'')+(a.approval?' · approval':''), Math.floor((cw-20)/5.8)), {size:10.5, c:'#5a6270'}));
      var ix = ax+10, full = (a.iq||[]).reduce(function(n, k){ return n + (IQ[k]?IQ[k][0].length*5.6+20:0); }, 0) <= cw-20; (a.iq||[]).forEach(function(k){ if (!IQ[k]) return; var lab = full ? IQ[k][0] : IQ[k][0].replace(' IQ', ''), w = lab.length*5.6+16; out.push('<rect x="'+ix+'" y="'+(ay+70)+'" width="'+w+'" height="16" rx="8" fill="'+IQ[k][1]+'" opacity=".16"/><circle cx="'+(ix+7)+'" cy="'+(ay+78)+'" r="3" fill="'+IQ[k][1]+'"/>'+t(ix+13, ay+82, lab, {size:9.5, w:600})); ix += w+4; });
      if (c<perRow-1 && i<ags.length-1){ var nx = ags[i+1], pa = pOf(a), indep = nx.stage===a.stage && (nx.dependsOn||[]).indexOf(a.id)<0 && (a.dependsOn||[]).indexOf(nx.id)<0, par = indep && pa===pOf(nx) && ['concurrent','manager','magentic'].indexOf(pa)>=0, chat = indep && pa==='group-chat' && pOf(nx)==='group-chat';
        out.push(chat ? '<g><title>Talks with the next agent in a group chat</title><path d="M'+(ax+cw+2)+' '+(ay+42)+' h12 M'+(ax+cw+2)+' '+(ay+50)+' h12" stroke="#8764B8" stroke-width="2" stroke-dasharray="3 2"/></g>' : (par ? '<g><title>Runs in parallel with the next agent</title><path d="M'+(ax+cw+5)+' '+(ay+38)+' v16 M'+(ax+cw+11)+' '+(ay+38)+' v16" stroke="#1FB89A" stroke-width="2"/></g>' : '<path d="M'+(ax+cw+2)+' '+(ay+46)+' h12" stroke="#9aa7b8" stroke-width="2" marker-end="url(#ar)"/>')); } });
    y += rows*104 + 4; out.push('<path d="M'+(W/2)+' '+(y-10)+' v10" stroke="#9aa7b8" stroke-width="2"/>');
    out.push(t(x0, y+10, 'FOUNDRY TOOLBOXES · ONE ENDPOINT PER TOOLBOX', {size:10.5, w:700, c:'#5a6270'})); y += 16;
    var TB = B.toolboxes.length ? B.toolboxes : [{name:'No toolbox yet', tools:[]}], tw = (W - 2*pad - (TB.length-1)*12)/TB.length, th = 84;
    TB.forEach(function(b, i){ var bx = x0 + i*(tw+12), users = B.agents.filter(function(a){ return (a.toolboxes||[]).indexOf(b.id)>=0; }).length, per = Math.floor(tw/5.7);
      var kinds = {}; b.tools.forEach(function(x){ var k = x.kind==='iq' ? 'IQ' : (KN[x.kind]||'Tool'); kinds[k] = (kinds[k]||0)+1; });
      out.push('<rect x="'+bx+'" y="'+y+'" width="'+tw+'" height="'+th+'" rx="10" fill="#faf8ff" stroke="#d9d2f3"/>'+t(bx+10, y+18, clip(b.name, Math.floor(tw/7)), {size:12, w:700})+
        t(bx+10, y+34, clip(b.tools.slice(0, 6).map(function(x){ return x.name; }).join(' · ')+(b.tools.length>6?' · +'+(b.tools.length-6)+' more':''), per), {size:10.5, c:'#4a525e'})+
        t(bx+10, y+50, clip(Object.keys(kinds).map(function(k){ return kinds[k]+' '+k; }).join(' · '), per), {size:10, w:600, c:'#5B5FC7'})+
        t(bx+10, y+68, clip((b.tools.length||0)+' tools · used by '+users+' agent'+(users===1?'':'s')+(b.scope?' · '+b.scope:''), per), {size:10, c:'#7a828e'})); }); y += th + 16;
    out.push(t(x0, y+10, 'MICROSOFT IQ', {size:10.5, w:700, c:'#5a6270'})); y += 16;
    var U = usedIQ(), iw = (W - 2*pad - (Math.max(1,U.length)-1)*10)/Math.max(1,U.length); U.forEach(function(k, i){ var bx = x0 + i*(iw+10), s = (B.iqSources||{})[k]||[]; out.push('<rect x="'+bx+'" y="'+y+'" width="'+iw+'" height="46" rx="8" fill="'+IQ[k][1]+'" opacity=".1"/><rect x="'+bx+'" y="'+y+'" width="4" height="46" fill="'+IQ[k][1]+'"/>'+t(bx+12, y+18, IQ[k][0], {size:12, w:700})+t(bx+12, y+35, clip(s.join(' · '), Math.floor(iw/5.6)), {size:10.5, c:'#4a525e'})); }); y += 60;
    out.push('<rect x="'+x0+'" y="'+y+'" width="'+(W-2*pad)+'" height="30" rx="8" fill="#0E1A33"/>'+t(W/2, y+19, 'Entra Agent ID · Purview labels and data policies · Guardrails · Human approval · Continuous improvement · Agent 365', {size:11.5, w:600, c:'#fff', a:'middle'})); y += 46;
    out.push(t(x0, y, 'Conceptual blueprint · simulated experience with illustrative data', {size:10, c:'#7a828e'})); y += 10;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+y+'" width="'+W+'" height="'+y+'" role="img" aria-label="Agent blueprint diagram"><defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#9aa7b8"/></marker></defs><rect width="100%" height="100%" fill="#fbfcff"/>'+out.join('')+'</svg>'; }
  function brand(){ return getComputedStyle(document.documentElement).getPropertyValue('--brand').trim()||'#0F6CBD'; }
  function svgFinal(){ return svg().replace(/var\(--brand, #0F6CBD\)/g, brand()); }
  function dia(){ $('#bp-dia').innerHTML = svgFinal(); }
  function render(all){ if (all!==false){ head(); plugDraw(); $('#bp-agents').innerHTML = agentsHTML(); $('#bp-tbx').innerHTML = tbxHTML(); var ex = $('#bp-expand'); if (ex){ var allOpen = B.agents.length && B.agents.every(function(a, i){ return OPEN[i]; }); ex.textContent = allOpen ? 'Collapse all' : 'Expand all'; ex.setAttribute('aria-pressed', !!allOpen); } } dia(); side(); }
  function refreshRow(i){ var row = $('#bp-agents .bpa[data-i="'+i+'"] .bpah'); if (row) row.innerHTML = rowHead(B.agents[i], i); }
  function refreshUsed(){ $$('#bp-tbx .tbc').forEach(function(card){ var t = B.toolboxes[+card.getAttribute('data-t')]; if (!t) return; var users = B.agents.filter(function(a){ return (a.toolboxes||[]).indexOf(t.id)>=0; }); var u = card.querySelector('.tbused'); if (u) u.innerHTML = 'Used by '+(users.length ? users.map(function(a){ return '<span class="bpav sm" title="'+esc(a.name)+'">'+esc(initials(a.name))+'</span>'; }).join('') : '<em>no agent yet</em>'); }); }
  /* ---- text outputs ---- */
  function liveValue(){ function g(k){ var e = document.querySelector('.res [data-out="'+k+'"]') || document.querySelector('[data-out="'+k+'"]'); return e ? e.textContent.trim() : ''; } var v = CTX.value || {}; return {annual:g('annual')||v.annual||'', range:g('range')||v.range||'', scenario:g('scenario')||v.scenario||'', hours:g('hours')||v.hours||'', capacity:g('capacity')||v.capacity||'', avoided:g('avoided')||v.avoided||'', outcome:v.outcome||'costly outcomes'}; }
  function md(){ var L = [], ags = ordered(), val = liveValue();
    L.push('# Agent blueprint: '+B.useCase); L.push(''); L.push('Organization: '+B.org); L.push('Outcome: '+B.outcome); L.push('Primary user: '+B.user+' · Approver: '+B.approver); L.push('Where people meet the agents: '+B.channels.map(function(k){ return CH[k]; }).join(', '));
    if (val.annual) L.push('Estimated annual value ('+val.scenario+'): '+val.annual+' (range '+val.range+'), an illustrative estimate'); L.push('');
    L.push('## Agents (in the order they work)'); ags.forEach(function(a, i){ L.push((i+1)+'. **'+a.name+'** · '+stgName(a.stage)); L.push('   - Job: '+a.role); L.push('   - Runtime: '+rtName(a.runtime)+(a.framework?' · Framework: '+a.framework:'')+' · Model family: '+a.model); L.push('   - Microsoft IQ: '+(a.iq||[]).map(function(k){ return IQ[k]?IQ[k][0]:k; }).join(', ')); L.push('   - Foundry Toolboxes: '+((a.toolboxes||[]).map(tbById).filter(Boolean).map(function(t){ return t.name; }).join(', ')||'none')); L.push('   - Tools: '+(a.tools||[]).join('; ')); if (a.minutes) L.push('   - Work time per case: about '+a.minutes+' minutes'); L.push('   - Human approval: '+(a.approval?'yes':'no')); L.push('   - Starter prompt: "'+a.prompt+'"'); });
    if (B.plugin){ var PP = B.plugin; L.push(''); L.push('## '+(PP.org?PP.org+' · business plugin starter: ':'Business plugin starter: ')+(PP.name||'')); L.push('Owner: '+(PP.owner||'[add an owner]')+(PP.version?' · version '+PP.version:'')); PLF.forEach(function(l){ var a = PP[l[0]]||[]; if (a.length) L.push('- '+l[1]+': '+a.join('; ')); }); }
    if ((CTX.loop||[]).length){ L.push(''); L.push('## How the agents get better'); CTX.loop.forEach(function(x, i){ L.push((i+1)+'. '+x[0]+': '+x[1]); }); }
    L.push(''); L.push('## Foundry Toolboxes'); B.toolboxes.forEach(function(t){ L.push('- **'+t.name+'**'+(t.scope?' ('+t.scope+')':'')); t.tools.forEach(function(x){ L.push('   - '+(x.kind==='iq'&&IQ[x.iq]?IQ[x.iq][0]:(KN[x.kind]||'Tool'))+': '+x.name+(x.desc?' · '+x.desc:'')+(x.approval?' · needs approval':'')); }); });
    if (directTools().length){ L.push('- Attached to agents directly: '+directTools().join(', ')); }
    L.push(''); L.push('## Architecture recommendations'); recs().forEach(function(x){ L.push('- '+x); });
    if (CTX.ba){ L.push(''); L.push('## Before and after'); CTX.ba.forEach(function(r){ L.push('- '+r[0]+': '+r[1]+' today, '+r[2]+' with agents'); }); }
    if (B.notes){ L.push(''); L.push('## Notes'); L.push(B.notes); }
    function list(h, a){ if (a && a.length){ L.push(''); L.push('## '+h); a.forEach(function(x){ L.push('- '+x); }); } }
    list('Main inputs', B.inputs); list('Main outputs', B.outputs); list('Pain points today', B.pains); list('What the agents should improve', B.goals); list('Expected outcomes', B.outcomes); list('Risks and guardrails', B.risks);
    L.push(''); L.push('Conceptual blueprint from a simulated demo. Confirm capabilities, availability and licensing with your Microsoft contact.'); return L.join('\n'); }
  /* ---- the saved blueprint: one standalone HTML file with the edits and the broader context ---- */
  var XCSS = "*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',system-ui,-apple-system,Arial,sans-serif;color:#1b1a19;background:#f4f6fb;line-height:1.5;font-size:15px}"+
    "a{color:#0F6CBD}.wrap{max-width:1180px;margin:0 auto;padding:0 28px}"+
    ".hero{background:linear-gradient(120deg,#0E1A33 0%,#1d2a5c 55%,#3b2a7a 100%);color:#fff;padding:30px 0 26px}.dots{display:inline-flex;gap:5px;margin-right:10px;vertical-align:middle}.dots i{width:10px;height:10px;border-radius:50%;display:inline-block}"+
    ".eyeb{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;opacity:.85}.hero h1{font-size:34px;line-height:1.15;margin:10px 0 6px;font-weight:700}.hero .sub{font-size:16px;opacity:.9;margin:0}.hero .meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.hero .meta span{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);border-radius:999px;padding:3px 12px;font-size:13px}"+
    ".bar{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e7ef}.bar .wrap{display:flex;flex-wrap:wrap;gap:4px;align-items:center;padding-top:8px;padding-bottom:8px}.bar .btn{flex:none;white-space:nowrap;margin-left:auto}.bar .sp{display:none}.bar a{white-space:nowrap;text-decoration:none;font-size:12.5px;font-weight:600;color:#3b4252;border-radius:999px;padding:4px 9px}.bar a:hover{background:#eef2fb}.bar .sp{flex:1}"+
    ".btn{font:inherit;font-size:13px;font-weight:600;border:1px solid #cfd6e0;background:#fff;color:#1b1a19;border-radius:8px;padding:6px 12px;cursor:pointer}.btn.pri{background:#0F6CBD;border-color:#0F6CBD;color:#fff}"+
    "section{margin:22px 0}.sh{display:flex;align-items:center;gap:12px;margin:0 0 12px}.num{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#0F6CBD,#7B5CD6);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;flex:none}.sh h2{margin:0;font-size:22px}"+
    ".card{background:#fff;border:1px solid #e3e7ef;border-radius:14px;padding:16px 18px;box-shadow:0 1px 3px rgba(16,24,40,.04)}.grid{display:grid;gap:12px}.g4{grid-template-columns:repeat(4,1fr)}.g3{grid-template-columns:repeat(3,1fr)}.g2{grid-template-columns:repeat(2,1fr)}"+
    ".kpi b{display:block;font-size:24px;line-height:1.2}.kpi span{display:block;font-size:12.5px;line-height:1.45;color:#5a6270;margin-top:4px}.kpi{border-top:4px solid var(--c,#0F6CBD)}"+
    ".mut{color:#5a6270}.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{border:1px solid #cfe0f3;background:#f3f8fd;border-radius:999px;padding:2px 10px;font-size:12.5px;font-weight:600}.chip.pub{border-color:#f1d39a;background:#fff8ea}"+
    ".dia{overflow-x:auto;padding:8px}.dia svg{display:block;width:100%;height:auto;min-width:900px}"+
    ".ag{border-top:4px solid #0F6CBD;margin-bottom:12px}.agh{display:flex;align-items:center;gap:10px}.av{width:34px;height:34px;border-radius:9px;background:#0F6CBD;color:#fff;font-weight:700;font-size:12px;display:flex;align-items:center;justify-content:center;flex:none}.agh h3{margin:0;font-size:17px}.agh .st{font-size:12.5px;color:#5a6270}"+
    ".kv{display:grid;grid-template-columns:170px 1fr;gap:4px 12px;margin:10px 0;font-size:14px}.kv dt{color:#5a6270;font-weight:600}.kv dd{margin:0}"+
    ".iq{display:inline-flex;align-items:center;gap:5px;border:1px solid var(--c);background:color-mix(in srgb,var(--c) 10%,#fff);border-radius:999px;padding:1px 9px;font-size:12px;font-weight:600;margin:0 4px 4px 0}.iq i{width:7px;height:7px;border-radius:50%;background:var(--c)}"+
    ".pr{position:relative;background:#0E1A33;color:#e8ecf7;border-radius:10px;padding:12px 78px 12px 14px;font-family:Consolas,'Cascadia Mono',monospace;font-size:13px;white-space:pre-wrap;margin:6px 0 0}.pr button{position:absolute;top:8px;right:8px;font-size:11.5px;padding:3px 9px;background:rgba(255,255,255,.12);color:#fff;border-color:rgba(255,255,255,.3)}"+
    "table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#5a6270;border-bottom:2px solid #e3e7ef;padding:7px 8px}td{border-bottom:1px solid #eef1f5;padding:7px 8px;vertical-align:top}"+
    ".kb{display:inline-block;font-size:11px;font-weight:700;color:#fff;background:var(--k);border-radius:5px;padding:1px 7px;white-space:nowrap}"+
    ".tb{margin-bottom:12px}.tb h3{margin:0 0 2px;font-size:16px}"+
    ".ctx{border-left:5px solid var(--c);background:color-mix(in srgb,var(--c) 6%,#fff)}.ctx b{display:block}"+
    "ul.recs{margin:0;padding-left:20px}ul.recs li{margin:6px 0}.trust{display:flex;flex-wrap:wrap;gap:8px;background:#0E1A33;border-radius:12px;padding:12px}.trust span{color:#fff;font-size:13px;font-weight:600;background:rgba(255,255,255,.1);border-radius:999px;padding:4px 12px}"+
    ".step{border-top:4px solid #7B5CD6}.step .n{display:inline-flex;width:24px;height:24px;border-radius:50%;background:#7B5CD6;color:#fff;font-weight:700;font-size:12px;align-items:center;justify-content:center;margin-right:6px}"+
    ".was{color:#a4262c;text-decoration:line-through}.now{color:#107C10;font-weight:700}"+
    ".links{list-style:none;padding:0;margin:8px 0 0}.links li{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid #f0f2f5;font-size:14px}.links .k{font-size:11px;font-weight:700;color:#5a6270;background:#f1f3f6;border-radius:6px;padding:1px 6px;white-space:nowrap;align-self:flex-start}"+
    ".note{background:#fffbe6;border:1px solid #f3e2a0;border-radius:12px;padding:12px 14px;white-space:pre-wrap}"+
    "footer{margin:30px 0 0;padding:20px 0 34px;border-top:1px solid #e3e7ef;color:#5a6270;font-size:13px}.credit{display:inline-flex;align-items:center;gap:8px;margin-top:8px;font-weight:700;color:#3b2a7a}"+
    "@media (max-width:900px){.g4,.g3,.g2{grid-template-columns:1fr}.kv{grid-template-columns:1fr}}"+
    "@media print{.bar,.pr button,#print{display:none!important}body{background:#fff}.card{break-inside:avoid;box-shadow:none}.hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}.pr,.trust,.kb,.num,.av{-webkit-print-color-adjust:exact;print-color-adjust:exact}}";
  var XJS = "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-copy]');if(b){var el=document.getElementById(b.getAttribute('data-copy'));var t='';if(el){var c=el.cloneNode(true);Array.prototype.forEach.call(c.querySelectorAll('button'),function(x){x.parentNode.removeChild(x);});t=c.textContent.trim();}var done=function(){var o=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=o;},1300);};var fb=function(){var ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(x){}document.body.removeChild(ta);};if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,fb);}else{fb();}}if(e.target.closest&&e.target.closest('#print')){window.print();}});";
  function exportHTML(){ var ags = ordered(), val = liveValue(), today = new Date().toLocaleDateString([], {year:'numeric', month:'long', day:'numeric'}), h = [], nTools = allTools().length;
    function sec(id, n, title, body){ return '<section id="'+id+'"><div class="sh"><span class="num">'+n+'</span><h2>'+esc(title)+'</h2></div>'+body+'</section>'; }
    function iqc(k){ return IQ[k] ? '<span class="iq" style="--c:'+IQ[k][1]+'"><i></i>'+IQ[k][0]+'</span>' : ''; }
    function ul(a){ return a && a.length ? '<ul class="recs">'+a.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul>' : ''; }
    var sections = [], n = 0;
    var glance = '<div class="grid g4">'+
      '<div class="card kpi" style="--c:#0F6CBD"><b>'+ags.length+'</b><span>agents, in the order they work</span></div>'+
      '<div class="card kpi" style="--c:#7B5CD6"><b>'+B.toolboxes.length+' · '+nTools+'</b><span>Foundry Toolboxes · tools</span></div>'+
      (val.annual ? '<div class="card kpi" style="--c:#1FB89A"><b>'+esc(val.annual)+'</b><span>estimated annual value ('+esc(val.scenario||'Expected')+'), range '+esc(val.range)+'</span></div>' : '<div class="card kpi" style="--c:#1FB89A"><b>'+usedIQ().length+'</b><span>kinds of Microsoft IQ context</span></div>')+
      (CTX.ba ? '<div class="card kpi" style="--c:#F2A900"><b>'+esc(CTX.ba[0][1])+' → '+esc(CTX.ba[0][2])+'</b><span>elapsed time, today and with agents</span></div>' : '<div class="card kpi" style="--c:#F2A900"><b>'+B.channels.length+'</b><span>places people meet the agents</span></div>')+'</div>'+
      '<div class="card" style="margin-top:12px"><dl class="kv"><dt>Outcome</dt><dd>'+esc(B.outcome)+'</dd><dt>Primary user</dt><dd>'+esc(B.user)+'</dd><dt>Approver</dt><dd>'+esc(B.approver)+'</dd><dt>Where people meet the agents</dt><dd><span class="chips">'+B.channels.map(function(k){ var pub = k==='website'||k==='voice'; return '<span class="chip'+(pub?' pub':'')+'">'+esc(CH[k])+(pub?' · no Work IQ':'')+'</span>'; }).join('')+'</span></dd></dl></div>';
    sections.push(['glance', 'At a glance', 'At a glance', glance]);
    if (CTX.problem || CTX.idea || (CTX.summary||[]).length) sections.push(['story', 'The problem and the idea', 'Problem and idea', '<div class="grid g2"><div class="card"><b>The problem</b><p>'+esc(CTX.problem||'')+'</p></div><div class="card"><b>The idea</b><p>'+esc(CTX.idea||'')+'</p></div></div>'+((CTX.summary||[]).length ? '<div class="card" style="margin-top:12px"><b>In short</b>'+ul(CTX.summary)+'</div>' : '')]);
    sections.push(['architecture', 'Architecture', 'Architecture', '<div class="card dia">'+svgFinal()+'</div><p class="mut">Where people meet the agents, the agents in the order they work, the Foundry Toolboxes they share, the Microsoft IQ context they reach and the trust controls around every step.</p>']);
    sections.push(['agents', 'The agents', 'Agents', ags.map(function(a, i){ var tbn = (a.toolboxes||[]).map(tbById).filter(Boolean).map(function(t){ return t.name; });
      return '<div class="card ag"><div class="agh"><span class="av">'+esc(initials(a.name))+'</span><div><h3>'+(i+1)+'. '+esc(a.name)+'</h3><span class="st">'+summary(a)+(a.approval?' · needs human approval':'')+'</span></div></div>'+
        '<dl class="kv"><dt>Job</dt><dd>'+esc(a.role)+'</dd><dt>Microsoft IQ</dt><dd>'+((a.iq||[]).map(iqc).join('')||'None')+'</dd><dt>Foundry Toolboxes</dt><dd>'+esc(tbn.join(', ')||'None')+'</dd><dt>Tools it calls</dt><dd>'+esc((a.tools||[]).join(' · ')||'None yet')+'</dd></dl>'+
        '<div class="pr" id="p'+i+'">'+esc(a.prompt)+'<button class="btn" data-copy="p'+i+'">Copy</button></div></div>'; }).join('')]);
    if (B.plugin) sections.push(['plugin', (B.plugin.org?B.plugin.org+' · business plugin starter':'Business plugin starter'), 'Plugin', plugExport()]);
    sections.push(['toolboxes', 'Foundry Toolboxes and tools', 'Toolboxes', B.toolboxes.map(function(t){ var users = B.agents.filter(function(a){ return (a.toolboxes||[]).indexOf(t.id)>=0; }).map(function(a){ return a.name; });
      return '<div class="card tb"><h3>'+esc(t.name)+'</h3><p class="mut">'+esc(t.scope||'')+(users.length?' · used by '+esc(users.join(', ')):'')+'</p><table><thead><tr><th>Tool</th><th>Kind</th><th>What it does here</th><th>Approval</th></tr></thead><tbody>'+
        t.tools.map(function(x){ return '<tr><td><b>'+esc(x.name)+'</b></td><td>'+kindBadge(x)+'</td><td>'+esc(x.desc||'')+'</td><td>'+(x.approval?'<b>Yes.</b> A person approves first.':'No')+'</td></tr>'; }).join('')+'</tbody></table></div>'; }).join('')+
      (directTools().length ? '<div class="card"><b>Attached to agents directly</b><p class="mut">'+esc(directTools().join(', '))+'. These tools attach to an agent rather than to a toolbox.</p></div>' : '')+
      '<p class="mut">A toolbox defines tools once and exposes them through a single MCP-compatible endpoint, with central sign-in, guardrails, versions and tool search.</p>']);
    var srcs = usedIQ().map(function(k){ return '<div class="card ctx" style="--c:'+IQ[k][1]+'"><b>'+IQ[k][0]+'</b><span class="mut">'+esc(((B.iqSources||{})[k]||[]).join(' · '))+'</span></div>'; }).join('');
    sections.push(['context', 'Data and context', 'Data', '<div class="grid g2">'+srcs+'</div>'+(usedIQ().indexOf('work')>=0 ? '<p class="mut">Work IQ acts for employees, with the signed-in person\u2019s permissions. Customer-facing channels use Fabric IQ, Foundry IQ and Web IQ only.</p>' : '')]);
    if (val.annual || CTX.ba) sections.push(['value', 'Value, and before and after', 'Value', (val.annual ? '<div class="grid g3"><div class="card kpi" style="--c:#1FB89A"><b>'+esc(val.annual)+'</b><span>estimated annual value, '+esc(val.scenario||'Expected')+' case</span></div><div class="card kpi" style="--c:#0F6CBD"><b>'+esc(val.hours)+'</b><span>hours returned per year</span></div><div class="card kpi" style="--c:#7B5CD6"><b>'+esc(val.avoided)+'</b><span>'+esc(val.outcome)+' avoided per year</span></div></div><p class="mut">Illustrative estimate from the assumptions in the Demo Guide (range '+esc(val.range)+'). Replace them with your numbers.</p>' : '')+
      (CTX.ba ? '<div class="card"><table><thead><tr><th>Measure</th><th>Today</th><th>With agents</th></tr></thead><tbody>'+CTX.ba.map(function(r){ return '<tr><td><b>'+esc(r[0])+'</b></td><td class="was">'+esc(r[1])+'</td><td class="now">'+esc(r[2])+'</td></tr>'; }).join('')+'</tbody></table></div>' : '')+
      ((CTX.changes||[]).length ? '<div class="grid g2" style="margin-top:12px">'+CTX.changes.map(function(c){ return '<div class="card"><b>'+esc(c.role)+'</b><p class="mut" style="margin:4px 0">From: '+esc(c.from)+'</p><p style="margin:0">To: '+esc(c.to)+'</p></div>'; }).join('')+'</div>' : '')+
      ((CTX.staysHuman||[]).length ? '<div class="card" style="margin-top:12px"><b>What stays human</b>'+ul(CTX.staysHuman)+'</div>' : '')]);
    sections.push(['recs', 'Architecture recommendations', 'Recommendations', '<div class="card">'+ul(recs())+'</div>']);
    if ((CTX.loop||[]).length) sections.push(['improve', 'How the agents get better', 'Improve', '<div class="grid g3">'+CTX.loop.map(function(x, i){ return '<div class="card step"><b><span class="n">'+(i+1)+'</span>'+esc(x[0])+'</b><p>'+esc(x[1])+'</p></div>'; }).join('')+'</div>']);
    sections.push(['trust', 'Trust and governance', 'Trust', '<div class="trust">'+(CTX.trust||[]).map(function(x){ return '<span>'+esc(x)+'</span>'; }).join('')+'</div>']);
    sections.push(['next', 'Next steps', 'Next steps', (CTX.decision ? '<div class="card"><dl class="kv"><dt>Decision sought</dt><dd>'+esc(CTX.decision)+'</dd><dt>Who owns it</dt><dd>'+esc(CTX.owner||'')+'</dd></dl></div>' : '')+
      '<div class="grid g3" style="margin-top:12px">'+(CTX.path||[]).map(function(p, i){ return '<div class="card step"><b><span class="n">'+(i+1)+'</span>'+esc(p[0])+'</b><p>'+esc(p[1])+'</p></div>'; }).join('')+'</div>'+
      ((CTX.pilotProves||[]).length ? '<div class="card" style="margin-top:12px"><b>What a pilot would need to prove</b>'+ul(CTX.pilotProves)+'</div>' : '')]);
    sections.push(['learn', 'Learn and build', 'Learn', '<div class="grid g2">'+(CTX.learn||[]).map(function(r){ return '<div class="card"><b>'+esc(r.role)+'</b><p class="mut" style="margin:2px 0 0">'+esc(r.why)+'</p><ul class="links">'+r.links.map(function(l){ return '<li><a href="'+esc(l.u)+'" target="_blank" rel="noopener noreferrer">'+esc(l.t)+'</a><span class="k">'+esc(l.k)+'</span></li>'; }).join('')+'</ul></div>'; }).join('')+
      '<div class="card"><b>Tools and toolboxes</b><ul class="links">'+(CTX.toolLinks||[]).map(function(l){ return '<li><a href="'+esc(l.u)+'" target="_blank" rel="noopener noreferrer">'+esc(l.t)+'</a><span class="k">Docs</span></li>'; }).join('')+'<li><a href="https://github.com/microsoft/iq-series" target="_blank" rel="noopener noreferrer">The Microsoft IQ Series on GitHub</a><span class="k">Hands-on</span></li></ul></div></div>']);
    if (B.notes) sections.push(['notes', 'Notes', 'Notes', '<div class="note">'+esc(B.notes)+'</div>']);
    h.push('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc('Agent blueprint · '+B.org+' · '+B.useCase)+'</title><style>'+XCSS+'</style></head><body>');
    h.push('<header class="hero"><div class="wrap"><span class="dots"><i style="background:#0078D4"></i><i style="background:#1FB89A"></i><i style="background:#7B5CD6"></i><i style="background:#F2A900"></i></span><span class="eyeb">Initial agent blueprint · Microsoft IQ</span><h1>'+esc(B.useCase)+'</h1><p class="sub">'+esc(B.org)+(CTX.industry?' · '+esc(CTX.industry):'')+'</p>'+
      '<div class="meta"><span>Saved '+esc(today)+'</span><span>'+ags.length+' agents</span><span>'+B.toolboxes.length+' toolboxes · '+nTools+' tools</span><span>Draft for the pilot</span></div></div></header>');
    h.push('<nav class="bar" aria-label="Sections"><div class="wrap">'+sections.map(function(s){ return '<a href="#'+s[0]+'">'+esc(s[2])+'</a>'; }).join('')+'<span class="sp"></span><button class="btn pri" id="print" type="button">Print or save as PDF</button></div></nav><main class="wrap">');
    sections.forEach(function(s){ n++; h.push(sec(s[0], n, s[1], s[3])); });
    h.push('</main><footer><div class="wrap">Initial agent blueprint saved from the Demo Guide on '+esc(today)+'. A conceptual design from a simulated demo with illustrative data: confirm capabilities, availability and licensing with your Microsoft contact. To keep editing, open this file from <b>More › Open a saved blueprint</b> in the Demo Guide.</div></footer>');
    h.push('<script type="application/json" id="iq-blueprint">'+JSON.stringify(B).replace(/</g, '\\u003c')+'<'+'/script><script>'+XJS+'<'+'/script></body></html>');
    return h.join(''); }
  function copyText(text, btn, okMsg){ function ok(){ status(okMsg||'Copied', true); if (btn){ var o = btn.textContent; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = o; }, 1400); } }
    function fb(){ var ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); ok(); } catch(e){ status('Copy is blocked here. Select the text and copy it.', true); } document.body.removeChild(ta); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(ok, fb); else fb(); }
  function download(name, blob){ var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 500); }
  function slug(){ return (B.org+' '+B.useCase).toLowerCase().replace(/['\u2019]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60).replace(/-+$/, '')+'-agent-blueprint'; }
  function png(cb){ var s = $('#bp-dia svg'); if (!s) return; var xml = new XMLSerializer().serializeToString(s), w = +s.getAttribute('width'), h = +s.getAttribute('height'), img = new Image();
    img.onload = function(){ var c = document.createElement('canvas'); c.width = w*2; c.height = h*2; var g = c.getContext('2d'); g.scale(2, 2); g.drawImage(img, 0, 0); c.toBlob(cb, 'image/png'); };
    img.onerror = function(){ status('The image could not be drawn in this browser.'); }; img.src = 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(xml); }
  function menu(open){ var m = $('#bp-menu'), b = $('#bp-more'); if (!m || !b) return; var on = open==null ? !m.classList.contains('on') : open; m.classList.toggle('on', on); b.setAttribute('aria-expanded', on); }
  function addTool(ti, id){ var c = catItem(id), t = B.toolboxes[ti]; if (!c || !t) return; var x = {name:c[2], kind:c[1], iq:c[4]||null, desc:c[3], approval:c[1]==='action'};
    if (id==='mcp') x.name = 'Your MCP server'; if (id==='a2a') x.name = 'Partner agent (A2A)'; if (id==='openapi') x.name = 'Your REST API'; if (id==='custom') x.name = 'Your tool'; if (id==='action') x.name = 'Your action';
    if (c[1]==='iq' && c[4]){ var s = (B.iqSources||{})[c[4]]||[]; if (c[4]==='fabric' && (B.ontology||B.models.length)) x.name = 'Fabric IQ · '+(B.ontology||B.models[0]); else if (c[4]==='foundry' && B.kb) x.name = 'Foundry IQ · '+B.kb; else if (s.length) x.desc = s.slice(0, 2).join(', '); }
    t.tools.push(x); render(); persist(); var inp = $('#bp-tbx .tbc[data-t="'+ti+'"] li:last-child input[data-tt="name"]'); if (inp){ inp.focus(); inp.select(); } status('Added '+c[2]+' to '+t.name+'. Rename it to match your system.', true); }
  function load(text, name){ var x = null; try { x = JSON.parse(text); } catch(e){ var m = /<script type="application\/json" id="iq-blueprint">([\s\S]*?)<\/script>/.exec(text); if (m){ try { x = JSON.parse(m[1]); } catch(e2){ x = null; } } }
    if (!x || !Array.isArray(x.agents)){ status('That file is not a blueprint saved from this guide.', true); return false; } B = migrate(x); OPEN = {}; render(); persist(); status('Opened '+(name||'the blueprint'), true); return true; }
  function addCustom(card){ var inp = card.querySelector('[data-atnew]'), a = B.agents[+card.getAttribute('data-i')], n = inp ? inp.value.trim() : ''; if (!n) return; if (a.tools.indexOf(n)<0) a.tools.push(n); render(); persist(); status('Added '+n+' to '+a.name+'.', true); }
  /* ---- events ---- */
  var root = $('#bp');
  root.addEventListener('input', function(e){ var el = e.target; if (!el.hasAttribute || !el.hasAttribute('data-pf') || !B.plugin) return; var k = el.getAttribute('data-pf'); B.plugin[k] = el.hasAttribute('data-pl') ? el.value.split('\n').map(function(x){ return x.trim(); }).filter(Boolean) : el.value; render(false); persist(); });
  root.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('button'); if (!b) return; if (b.hasAttribute('data-plugedit')){ OPEN.plug = !OPEN.plug; plugDraw(); if (OPEN.plug){ var f = $('#bp-plug input'); if (f) f.focus(); } } else if (b.hasAttribute('data-plugadd')){ B.plugin = {name:'New business plugin', owner:'', version:'1.0', guidance:[], skills:[], tools:[], sources:[], approvals:[], guardrails:[], usedIn:[]}; OPEN.plug = true; plugDraw(); render(false); persist(); } });
  root.addEventListener('input', function(e){ var el = e.target, card = el.closest('.bpa'), tb = el.closest('.tbc');
    if (el.hasAttribute('data-f')){ B[el.getAttribute('data-f')] = el.value; render(false); persist(); }
    else if (card && el.hasAttribute('data-a') && el.type!=='checkbox' && el.tagName!=='SELECT'){ var i = +card.getAttribute('data-i'), a = B.agents[i], k = el.getAttribute('data-a'); a[k] = k==='minutes' ? (el.value===''?null:+el.value) : el.value; refreshRow(i); render(false); persist(); }
    else if (tb && el.hasAttribute('data-tbf')){ B.toolboxes[+tb.getAttribute('data-t')][el.getAttribute('data-tbf')] = el.value; B.agents.forEach(function(a, i){ refreshRow(i); }); render(false); persist(); }
    else if (tb && el.hasAttribute('data-tt') && el.type!=='checkbox'){ var x = B.toolboxes[+tb.getAttribute('data-t')].tools[+el.closest('li').getAttribute('data-k')]; x[el.getAttribute('data-tt')] = el.value; render(false); persist(); }
    else if (el.id==='bp-notes'){ B.notes = el.value; persist(); } });
  root.addEventListener('change', function(e){ var el = e.target, card = el.closest('.bpa'), tb = el.closest('.tbc');
    if (card && el.hasAttribute('data-a') && (el.tagName==='SELECT' || el.type==='checkbox')){ var i = +card.getAttribute('data-i'); B.agents[i][el.getAttribute('data-a')] = el.type==='checkbox' ? el.checked : el.value; refreshRow(i); render(false); persist(); }
    else if (card && el.hasAttribute('data-atadd')){ var a = B.agents[+card.getAttribute('data-i')], v = el.value; if (!v) return; if (v==='custom'){ el.value = ''; var nw = card.querySelector('.bpnew'); if (nw){ nw.hidden = false; var ni = nw.querySelector('input'); if (ni) ni.focus(); } return; } var n = v.replace(/^(tb|dir):/, ''); if (n && a.tools.indexOf(n)<0) a.tools.push(n); render(); persist(); }
    else if (tb && el.hasAttribute('data-tbadd')){ var v2 = el.value; el.value = ''; if (v2) addTool(+el.getAttribute('data-tbadd'), v2); }
    else if (tb && el.getAttribute('data-tt')==='approval'){ B.toolboxes[+tb.getAttribute('data-t')].tools[+el.closest('li').getAttribute('data-k')].approval = el.checked; render(false); persist(); } });
  root.addEventListener('click', function(e){ var b = e.target.closest('button'); if (!b) { if (!e.target.closest('.bpmore')) menu(false); return; } if (b.id!=='bp-more' && !b.closest('.bpmenu')) menu(false);
    var card = b.closest('.bpa'), tb = b.closest('.tbc');
    if (b.hasAttribute('data-ch')){ var k = b.getAttribute('data-ch'), i = B.channels.indexOf(k); if (i>=0) B.channels.splice(i, 1); else B.channels.push(k); render(); persist(); }
    else if (b.hasAttribute('data-edit')){ var ei = +b.getAttribute('data-edit'); OPEN[ei] = !OPEN[ei]; render(); var row = $('#bp-agents .bpa[data-i="'+ei+'"]'); if (OPEN[ei] && row){ var f = row.querySelector('input[data-a="name"]'); if (f) f.focus(); } }
    else if (b.hasAttribute('data-iq') && card){ var a = B.agents[+card.getAttribute('data-i')], q = b.getAttribute('data-iq'), j = (a.iq||[]).indexOf(q); a.iq = a.iq||[]; if (j>=0) a.iq.splice(j, 1); else a.iq.push(q); render(); persist(); }
    else if (b.hasAttribute('data-atb') && card){ var a2 = B.agents[+card.getAttribute('data-i')], id = b.getAttribute('data-atb'), j2 = a2.toolboxes.indexOf(id); if (j2>=0) a2.toolboxes.splice(j2, 1); else a2.toolboxes.push(id); render(); persist(); }
    else if (b.hasAttribute('data-atrm') && card){ B.agents[+card.getAttribute('data-i')].tools.splice(+b.getAttribute('data-atrm'), 1); render(); persist(); }
    else if (b.hasAttribute('data-atok') && card){ addCustom(card); }
    else if (b.hasAttribute('data-cprompt')){ copyText(B.agents[+b.getAttribute('data-cprompt')].prompt||'', b, 'Starter prompt copied'); }
    else if (b.hasAttribute('data-rm')){ var ri = +b.getAttribute('data-rm'); B.agents.splice(ri, 1); var o2 = {}; Object.keys(OPEN).forEach(function(x){ x = +x; if (x<ri) o2[x] = OPEN[x]; else if (x>ri) o2[x-1] = OPEN[x]; }); OPEN = o2; render(); persist(); }
    else if (b.hasAttribute('data-dup')){ var di = +b.getAttribute('data-dup'), src = B.agents[di], c = JSON.parse(JSON.stringify(src)); c.name = src.name+' (copy)'; c.id = (src.id||'agent')+'-'+Date.now(); B.agents.splice(di+1, 0, c); var o3 = {}; Object.keys(OPEN).forEach(function(x){ x = +x; o3[x>di ? x+1 : x] = OPEN[x]; }); o3[di+1] = true; OPEN = o3; render(); persist(); }
    else if (b.id==='bp-add'){ B.agents.push({id:'agent-'+Date.now(), name:'New agent', role:'Describe the job in one sentence', stage:'investigates', runtime:'prompt', framework:'', model:'OpenAI', iq:['fabric'], toolboxes:B.toolboxes.length ? [B.toolboxes[0].id] : [], tools:[], minutes:2, approval:false, prompt:'You are the new agent for '+B.org+'. Describe what it does, the IQ and tools it uses, and who it hands off to.'}); OPEN[B.agents.length-1] = true; render(); persist(); var cards = $$('#bp-agents .bpa'); if (cards.length){ cards[cards.length-1].scrollIntoView({block:'center'}); var f2 = cards[cards.length-1].querySelector('input[data-a="name"]'); if (f2){ f2.focus(); f2.select(); } } }
    else if (b.id==='bp-expand'){ var allOpen = B.agents.length && B.agents.every(function(a, i){ return OPEN[i]; }); OPEN = {}; if (!allOpen) B.agents.forEach(function(a, i){ OPEN[i] = true; }); render(); }
    else if (b.id==='bp-addtb'){ B.toolboxes.push({id:'tb-'+Date.now(), name:'New toolbox', scope:'Owned by [add a team]', tools:[]}); render(); persist(); var t2 = $('#bp-tbx .tbc:last-child .tbcn'); if (t2){ t2.focus(); t2.select(); } }
    else if (b.hasAttribute('data-tbrm') && tb){ var ti = +b.getAttribute('data-tbrm'), gone = B.toolboxes[ti]; if (!gone) return; B.toolboxes.splice(ti, 1); B.agents.forEach(function(a){ a.toolboxes = (a.toolboxes||[]).filter(function(x){ return x!==gone.id; }); }); render(); persist(); status('Removed '+gone.name+'.', true); }
    else if (b.hasAttribute('data-ttrm') && tb){ B.toolboxes[+tb.getAttribute('data-t')].tools.splice(+b.getAttribute('data-ttrm'), 1); render(); persist(); }
    else if (b.id==='bp-more'){ menu(); }
    else if (b.id==='bp-html'){ try { localStorage.setItem(KEY, JSON.stringify(B)); } catch(e2){} download(slug()+'.html', new Blob([exportHTML()], {type:'text/html'})); status('Saved as '+slug()+'.html: the blueprint with your edits, the architecture, the value and the next steps.', true); }
    else if (b.id==='bp-copy') copyText(md(), b, 'Blueprint copied with the starter prompts, toolboxes and recommendations');
    else if (b.id==='bp-json'){ copyText(JSON.stringify(B, null, 2), null, 'JSON copied'); menu(false); }
    else if (b.id==='bp-png'){ menu(false); png(function(blob){ download(slug()+'.png', blob); status('Image saved as '+slug()+'.png', true); }); }
    else if (b.id==='bp-img') png(function(blob){ if (navigator.clipboard && window.ClipboardItem){ navigator.clipboard.write([new ClipboardItem({'image/png': blob})]).then(function(){ status('Image copied. Paste it into a deck, a document or Teams.', true); }, function(){ download(slug()+'.png', blob); status('Copying images is blocked here, so the image was saved instead.', true); }); } else { download(slug()+'.png', blob); status('Copying images is not supported here, so the image was saved instead.', true); } });
    else if (b.id==='bp-reset'){ menu(false); B = fresh(); OPEN = {}; try { localStorage.removeItem(KEY); } catch(e3){} render(); status('Back to the blueprint from the demo.', true); } });
  document.addEventListener('click', function(e){ if (!e.target.closest || !e.target.closest('#bp')) menu(false); });
  document.addEventListener('keydown', function(e){ if (e.key==='Escape') menu(false); if (e.key==='Enter' && e.target && e.target.hasAttribute && e.target.hasAttribute('data-atnew')){ e.preventDefault(); var c = e.target.closest('.bpa'); if (c) addCustom(c); } });
  var fi = $('#bp-file'); if (fi) fi.onchange = function(){ menu(false); var f = fi.files && fi.files[0]; if (!f) return; var r = new FileReader(); r.onload = function(){ load(String(r.result||''), f.name); fi.value = ''; }; r.readAsText(f); };
  render(); if (restored) status('Restored the blueprint you saved in this browser. Select More › Reset to the demo to start over.', true);
  window.__bp = {state:function(){ return B; }, md:md, svg:svg, html:exportHTML, load:load, open:function(i){ OPEN[i] = true; render(); }};
})();
"""

# the starter skills block: emitted, with its data, only when guide.json carries starterSkills (every other guide stays byte for byte the same)
CSS_SK = r"""
.sk-blk{margin-top:10px}.sk-blk [hidden]{display:none!important}
.sk-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:0 0 8px}.sk-bar b{font-size:15px;margin-right:4px}.sk-bar .sp{flex:1}
.sk-st{margin:0 0 8px;font-size:13px;color:var(--ink3)}.sk-st:empty{margin:0}
.sk-list{display:flex;flex-direction:column;gap:10px}
.sk-card{border-left:4px solid var(--brand);padding:12px 16px;overflow-wrap:anywhere;transition:box-shadow .2s,border-color .2s}
.sk-card:hover{box-shadow:0 3px 12px rgba(16,24,40,.07)}
.sk-card.open,.sk-card.editing{border-color:color-mix(in srgb,var(--brand) 40%,var(--line));border-left-color:var(--brand);box-shadow:0 6px 18px rgba(16,24,40,.08)}
.sk-h{display:flex;align-items:flex-start;gap:10px}
.sk-ic{flex:none;width:32px;height:32px;border-radius:9px;background:color-mix(in srgb,var(--brand) 12%,#fff);color:var(--brand);display:inline-flex;align-items:center;justify-content:center}
.sk-ht{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:3px}
.sk-ht h4{margin:0;font-size:16px;line-height:1.3}
.sk-name{font-family:Consolas,'Cascadia Mono',ui-monospace,monospace;font-size:12.5px;line-height:1.4;color:#3b4252;background:#eef1f5;border-radius:5px;padding:1px 7px;max-width:100%}
.sk-ed{display:inline-block;vertical-align:2px;margin-left:6px;font-size:10.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;line-height:1.5;color:#8a5a00;background:#fff4dc;border:1px solid #f1d39a;border-radius:6px;padding:0 6px}
.sk-where{flex:none;display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;line-height:1.35;color:color-mix(in srgb,var(--c) 78%,#000);background:color-mix(in srgb,var(--c) 9%,#fff);border:1px solid color-mix(in srgb,var(--c) 32%,#fff);border-radius:999px;padding:3px 10px;white-space:nowrap}
.sk-where::before{content:"";flex:none;width:7px;height:7px;border-radius:50%;background:var(--c)}
.sk-desc{margin:8px 0 0;font-size:14px;line-height:1.55;color:var(--ink2)}
.sk-body{display:none;margin-top:10px;padding-top:10px;border-top:1px dashed #e3e7ef}
.sk-card.open .sk-body{display:block;animation:bpin .18s ease}
.sk-g{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:0 24px}
.sk-sec{margin:0 0 10px}.sk-sec .eye{margin:0 0 3px}
.sk-sec ul,.sk-sec ol{margin:0;padding-left:20px;font-size:13.5px;line-height:1.5}.sk-sec li{margin:2px 0}.sk-sec p{margin:0;font-size:13.5px;line-height:1.5}
.sk-sec .sk-iqs{display:flex;flex-wrap:wrap;gap:4px;margin:2px 0 6px}.sk-iqs .iq{margin:0}
.sk-sec .sk-uses{list-style:none;padding-left:0}.sk-uses span{font-weight:600;color:var(--ink3)}
.sk-x{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:10px}.sk-x .sp{flex:1}
.sk-card .btn.ok,.sk-bar .btn.ok{border-color:var(--good);color:var(--good)}
.sk-card.editing .sk-v{display:none}
.sk-form{display:flex;flex-direction:column;gap:10px}.sk-form>.eye{margin:0}
.sk-r2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:10px 14px}
.sk-fl{display:flex;flex-direction:column;gap:3px;min-width:0}
.sk-lr{display:flex;align-items:baseline;gap:8px}.sk-lr label{font-size:12.5px;font-weight:700;color:#3b4252}
.sk-cnt{margin-left:auto;font-size:12px;color:var(--ink3);font-variant-numeric:tabular-nums;white-space:nowrap}.sk-cnt.over{color:var(--bad);font-weight:700}
.sk-fl input,.sk-fl textarea{font:inherit;font-size:13.5px;line-height:1.45;color:var(--ink);border:1px solid #d5dbe5;border-radius:8px;padding:6px 9px;background:#fff;width:100%;min-width:0}
.sk-fl textarea{resize:vertical}.sk-fl input.sk-mono{font-family:Consolas,'Cascadia Mono',ui-monospace,monospace;font-size:13px}
.sk-fl input:focus,.sk-fl textarea:focus{outline:2px solid color-mix(in srgb,var(--brand) 45%,transparent);outline-offset:1px;border-color:var(--brand)}
.sk-hint{font-size:11.5px;line-height:1.35;color:var(--ink3)}
.sk-err{font-size:12px;font-weight:600;line-height:1.35;color:var(--bad)}.sk-err:empty{display:none}
.sk-fl.bad input,.sk-fl.bad textarea{border-color:var(--bad);background:#fff8f9}
.sk-fx{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding-top:2px}
.sk-msg{font-size:12.5px;font-weight:600;color:var(--bad)}
.sk-form .btn[disabled]{opacity:.5;cursor:not-allowed}
@media (max-width:640px){.sk-g,.sk-r2{grid-template-columns:minmax(0,1fr)}.sk-h{flex-wrap:wrap}.sk-where{white-space:normal;margin-left:42px}.sk-x .sp{display:none}}
@media print{.sk-bar,.sk-st,.sk-x,.sk-form{display:none!important}.sk-card .sk-v,.sk-body{display:block!important}.sk-body{border-top:0;padding-top:4px}.sk-list .sk-card{box-shadow:none;border-color:var(--line);border-left-color:var(--brand)}.sk-card,.sk-where,.sk-card .iq,.sk-name,.sk-ed{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""
JS_SK = r"""
(function(){
  'use strict';
  var list = document.getElementById('sks'), src = document.getElementById('sks-data'); if (!list || !src) return;
  var DATA = null; try { DATA = JSON.parse(src.textContent); } catch(e){ return; }
  var S0 = Array.isArray(DATA.skills) ? DATA.skills : [], KEY = 'iq-starter-skills-v1:'+DATA.org+':'+DATA.useCase;
  /* ---- SKILL.md: the use-case discovery's template (discovery.py skill_md), byte for byte ---- */
  var IQ_LABELS = {work:'Work IQ', fabric:'Fabric IQ', foundry:'Foundry IQ', web:'Web IQ', connector:'connectors', plugin:'the business plugin'};
  var WHERE_LABELS = {'copilot-chat':'Microsoft 365 Copilot Chat', cowork:'Copilot Cowork', plugin:'the business plugin'};
  var DEFAULT_GUARDRAIL = 'You review every draft before anything is sent or changed.';
  function has(o, k){ return Object.prototype.hasOwnProperty.call(o, k); }
  function dash(a){ return a.map(function(x){ return '- '+x; }); }
  function skillMd(r){
    var L = ['---', 'name: '+r.name, 'description: '+JSON.stringify(r.description), '---', '', '# '+r.title, '', r.description, ''];
    if (r.when && r.when.length) L = L.concat(['## When to use it', ''], dash(r.when), ['']);
    if (r.steps && r.steps.length) L = L.concat(['## Steps', ''], r.steps.map(function(s, i){ return (i+1)+'. '+s; }), ['']);
    var U = r.uses || {}, uses = (U.iq && U.iq.length ? ['Context: '+U.iq.map(function(x){ return has(IQ_LABELS, x) ? IQ_LABELS[x] : x; }).join(', ')] : [])
      .concat((U.data || []).map(function(x){ return 'Power BI semantic model: '+x; }), (U.knowledge || []).map(function(x){ return 'SharePoint: '+x; }), U.systems && U.systems.length ? ['Systems: '+U.systems.join(', ')] : []);
    if (uses.length) L = L.concat(['## What it uses', ''], dash(uses), ['']);
    L = L.concat(['## What it gives you', '', r.output, '', '## Guardrails', ''], dash(r.guardrails && r.guardrails.length ? r.guardrails : [DEFAULT_GUARDRAIL]), ['']);
    L = L.concat(['---', '', 'Starter skill from Microsoft IQ use-case discovery'+(r.useCase ? ' ('+r.useCase+')' : '')+'. Start it in '+(has(WHERE_LABELS, r.where) ? WHERE_LABELS[r.where] : WHERE_LABELS['copilot-chat'])+'. Review and edit it before you use it.', '']);
    return L.join('\n'); }
  /* ---- the cards ---- */
  var IQ = {work:['Work IQ','#0078D4'], fabric:['Fabric IQ','#1FB89A'], foundry:['Foundry IQ','#7B5CD6'], web:['Web IQ','#F2A900'], connector:['Connectors','#69797E'], plugin:['Business plugin','#5B3FD0']};
  var WHERE = {'copilot-chat':['Microsoft 365 Copilot Chat','#0F6CBD'], cowork:['Copilot Cowork','#8764B8'], plugin:['the business plugin','#5B3FD0']};
  var F = [['name','Name','line','Lowercase letters, numbers and single hyphens, 64 characters at most.'], ['title','Title','line','60 characters at most.'],
    ['description','Description','text','What it does and when to use it, 1,000 characters at most.'], ['when','When to use it','list','What people ask for: one request per line, 1 to 6, each 80 characters at most.'],
    ['steps','Steps','list','One step per line, 2 to 8, each 200 characters at most.'], ['output','What it gives you','text','200 characters at most.'],
    ['guardrails','Guardrails','list','One per line, up to 4, each 120 characters at most. Left empty, the SKILL.md says: '+DEFAULT_GUARDRAIL]];
  var LIM = {name:[1, 64], title:[1, 60], description:[1, 1000], output:[1, 200], when:[1, 6, 80], steps:[2, 8, 200], guardrails:[0, 4, 120]}, ROWS = {description:4, when:4, steps:6, output:3, guardrails:3};
  var BOLT = '<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M11.2 2.5 4.5 11h4.8l-.9 6.5 7.1-9h-4.9z"/></svg>';
  var EDITS = {}, OPEN = {}, EDIT = {}, LAST = {}, ST = document.getElementById('sks-status'), CA = document.getElementById('sks-copyall'), RA = document.getElementById('sks-resetall');
  function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function len(s){ return String(s==null?'':s).replace(/[\uD800-\uDBFF][\uDC00-\uDFFF]/g, '.').length; }  /* characters, as Python counts them */
  function fmt(n){ return Number(n).toLocaleString('en-US'); }
  function clone(x){ return JSON.parse(JSON.stringify(x)); }
  function same(a, b){ return JSON.stringify(a)===JSON.stringify(b); }
  function fields(r){ var o = {}; F.forEach(function(f){ var v = r[f[0]]; o[f[0]] = f[2]==='list' ? (Array.isArray(v) ? v.map(String) : []) : (v==null ? '' : String(v)); }); return o; }
  function cur(i){ var r = clone(S0[i]), e = EDITS[S0[i].name]; if (e) F.forEach(function(f){ r[f[0]] = clone(e[f[0]]); }); return r; }
  function edited(i){ return has(EDITS, S0[i].name); }
  function all(){ return {kind:'microsoft-iq-starter-skills', version:1, skills:S0.map(function(s, i){ return cur(i); })}; }
  function problems(v, i, solo){ var e = {}, n = len(v.name), sug = v.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    if (!n) e.name = 'Add a name.';
    else if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(v.name)) e.name = 'Use lowercase letters, numbers and single hyphens'+(sug && sug!==v.name ? ', such as '+sug.slice(0, 64).replace(/-+$/, '') : '')+'.';
    else if (n > LIM.name[1]) e.name = 'Use 64 characters at most ('+fmt(n)+' now).';
    else if (!solo && S0.some(function(s, j){ return j!==i && cur(j).name===v.name; })) e.name = 'Another starter skill has this name.';
    function text(k, what, why){ var c = len(v[k]), m = LIM[k]; if (c < m[0]) e[k] = 'Add '+what+'.'; else if (c > m[1]) e[k] = 'Use '+fmt(m[1])+' characters at most ('+fmt(c)+' now).'+(why || ''); }
    function lines(k, few){ var a = v[k], m = LIM[k], at = -1; a.forEach(function(x, j){ if (at<0 && len(x) > m[2]) at = j; });
      if (a.length < m[0]) e[k] = few; else if (a.length > m[1]) e[k] = 'Use '+m[1]+' lines at most ('+a.length+' now).'; else if (at>=0) e[k] = 'Line '+(at+1)+' has '+fmt(len(a[at]))+' characters; '+m[2]+' at most.'; }
    text('title', 'a title'); text('description', 'a description', ' Microsoft 365 rejects longer skill descriptions.'); text('output', 'what it gives you');
    lines('when', 'Add at least one request.'); lines('steps', 'Add at least two steps, one per line.'); lines('guardrails', '');
    return e; }
  function blk(t, h){ return '<div class="sk-sec"><p class="eye">'+esc(t)+'</p>'+h+'</div>'; }
  function items(a, tag){ return '<'+tag+'>'+a.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</'+tag+'>'; }
  function view(i){ var r = cur(i), w = has(WHERE, r.where) ? WHERE[r.where] : WHERE['copilot-chat'], U = r.uses || {}, T = esc(r.title), ed = edited(i);
    var iq = (U.iq || []).map(function(k){ var q = has(IQ, k) ? IQ[k] : [k, '#69797E']; return '<span class="iq" style="--c:'+q[1]+'"><i></i>'+esc(q[0])+'</span>'; }).join('');
    var used = (U.data || []).map(function(x){ return ['Power BI semantic model', x]; }).concat((U.knowledge || []).map(function(x){ return ['SharePoint', x]; }), U.systems && U.systems.length ? [['Systems', U.systems.join(', ')]] : []);
    var uses = iq || used.length ? blk('What it uses', (iq ? '<p class="sk-iqs">'+iq+'</p>' : '')+(used.length ? '<ul class="sk-uses">'+used.map(function(u){ return '<li><span>'+esc(u[0])+':</span> '+esc(u[1])+'</li>'; }).join('')+'</ul>' : '')) : '';
    return '<div class="sk-v"><div class="sk-h"><span class="sk-ic" aria-hidden="true">'+BOLT+'</span><div class="sk-ht"><h4 id="skt'+i+'">'+T+(ed ? ' <span class="sk-ed">Edited</span>' : '')+'</h4><code class="sk-name">'+esc(r.name)+'</code></div>'+
      '<span class="sk-where" style="--c:'+w[1]+'">Start in '+esc(w[0])+'</span></div><p class="sk-desc">'+esc(r.description)+'</p>'+
      '<div class="sk-body" id="skb'+i+'"><div class="sk-g"><div>'+blk('When to use it', items(r.when || [], 'ul'))+blk('Steps', items(r.steps || [], 'ol'))+'</div><div>'+uses+
      blk('What it gives you', '<p>'+esc(r.output)+'</p>')+blk('Guardrails', items(r.guardrails && r.guardrails.length ? r.guardrails : [DEFAULT_GUARDRAIL], 'ul'))+'</div></div></div>'+
      '<div class="sk-x nocopy"><button type="button" class="btn sm" data-sk="toggle" aria-expanded="'+!!OPEN[i]+'" aria-controls="skb'+i+'">'+(OPEN[i] ? 'Hide details' : 'Show details')+'</button><span class="sp"></span>'+
      '<button type="button" class="btn sm" data-sk="edit" aria-label="Edit '+T+'">Edit</button><button type="button" class="btn sm" data-sk="copy" aria-label="Copy SKILL.md of '+T+'">Copy SKILL.md</button>'+
      '<button type="button" class="btn sm" data-sk="download" aria-label="Download SKILL.md of '+T+'">Download SKILL.md</button>'+(ed ? '<button type="button" class="btn sm" data-sk="reset" aria-label="Reset '+T+' to the skill from the discovery">Reset</button>' : '')+'</div></div>'; }
  function field(i, f, r){ var k = f[0], id = 'skf'+i+'-'+k, v = f[2]==='list' ? (r[k] || []).join('\n') : (r[k]==null ? '' : r[k]), by = id+'-h '+id+'-e'+(k==='description' ? ' '+id+'-c' : '');
    var ctl = f[2]==='line' ? '<input type="text" id="'+id+'" data-skf="'+k+'" value="'+esc(v)+'" autocomplete="off"'+(k==='name' ? ' spellcheck="false" autocapitalize="off" class="sk-mono"' : '')+' aria-describedby="'+by+'">'
      : '<textarea id="'+id+'" data-skf="'+k+'" rows="'+ROWS[k]+'" aria-describedby="'+by+'">'+esc(v)+'</textarea>';
    return '<div class="sk-fl"><div class="sk-lr"><label for="'+id+'">'+esc(f[1])+'</label>'+(k==='description' ? '<span class="sk-cnt" id="'+id+'-c"></span>' : '')+'</div>'+ctl+'<span class="sk-hint" id="'+id+'-h">'+esc(f[3])+'</span><span class="sk-err" id="'+id+'-e"></span></div>'; }
  function form(i){ var r = cur(i), f = function(n){ return field(i, F[n], r); };
    return '<form class="sk-form nocopy" data-skform="'+i+'" novalidate aria-label="Edit '+esc(r.title)+'"><p class="eye">Edit the starter skill · '+esc(r.title)+'</p><div class="sk-r2">'+f(0)+f(1)+'</div>'+f(2)+'<div class="sk-r2">'+f(3)+f(4)+'</div><div class="sk-r2">'+f(5)+f(6)+'</div>'+
      '<div class="sk-fx"><button type="submit" class="btn sm primary" data-sk="save">Save</button><button type="button" class="btn sm" data-sk="cancel">Cancel</button><span class="sk-msg" id="skf'+i+'-msg" aria-live="polite"></span></div></form>'; }
  function card(i){ return list.querySelector('.sk-card[data-i="'+i+'"]'); }
  function bar(){ if (RA) RA.hidden = !S0.some(function(s, i){ return edited(i); }); }
  function draw(i){ var a = card(i); if (!a) return; a.className = 'card sk-card'+(OPEN[i] ? ' open' : '')+(EDIT[i] ? ' editing' : '')+(edited(i) ? ' edited' : ''); a.innerHTML = view(i)+(EDIT[i] ? form(i) : ''); if (EDIT[i]) check(a.querySelector('form')); bar(); }
  function render(){ list.innerHTML = S0.map(function(s, i){ return '<article class="card sk-card" data-i="'+i+'" aria-labelledby="skt'+i+'"></article>'; }).join(''); S0.forEach(function(s, i){ draw(i); }); bar(); }
  /* ---- the form: checked as you type; Save stays off until every field is right ---- */
  function read(fm){ var v = {}; F.forEach(function(f){ var el = fm.querySelector('[data-skf="'+f[0]+'"]'), x = el ? el.value : '';
    v[f[0]] = f[2]==='list' ? x.split('\n').map(function(y){ return y.trim(); }).filter(Boolean) : (f[2]==='text' ? x.replace(/\s*\n\s*/g, ' ').trim() : x.trim()); }); return v; }
  function check(fm){ var i = +fm.getAttribute('data-skform'), v = read(fm), e = problems(v, i), bad = [];
    F.forEach(function(f){ var id = 'skf'+i+'-'+f[0], el = document.getElementById(id), er = document.getElementById(id+'-e'), m = e[f[0]] || ''; if (!el || !er) return;
      if (er.textContent!==m) er.textContent = m; el.setAttribute('aria-invalid', m ? 'true' : 'false'); el.parentNode.classList.toggle('bad', !!m); if (m) bad.push(f[1]); });
    var c = document.getElementById('skf'+i+'-description-c'), n = len(v.description); if (c){ c.textContent = fmt(n)+' / 1,000'; c.classList.toggle('over', n > LIM.description[1]); }
    var sv = fm.querySelector('[data-sk="save"]'), ms = fm.querySelector('.sk-msg'), t = bad.length ? 'Save is off until you fix: '+bad.join(', ')+'.' : '';
    if (sv) sv.disabled = bad.length > 0; if (ms && ms.textContent!==t) ms.textContent = t; return bad.length ? null : v; }
  function store(){ try { if (Object.keys(EDITS).length) localStorage.setItem(KEY, JSON.stringify({version:1, edits:EDITS})); else localStorage.removeItem(KEY); return true; } catch(e){ return false; } }
  function say(t){ if (!ST) return; ST.textContent = ''; setTimeout(function(){ ST.textContent = t; }, 40); }
  function focusEdit(i){ var a = card(i), b = a && a.querySelector('[data-sk="edit"]'); if (b) b.focus(); }
  function close(i, msg){ EDIT[i] = false; draw(i); focusEdit(i); if (msg) say(msg); }
  function save(fm){ var i = +fm.getAttribute('data-skform'), v = check(fm), was = edited(i); if (!v){ var bad = fm.querySelector('[aria-invalid="true"]'); if (bad) bad.focus(); return; }
    if (same(v, fields(S0[i]))) delete EDITS[S0[i].name]; else EDITS[S0[i].name] = v; var kept = store();
    close(i, !kept ? 'Saved for this visit only: this browser does not keep edits for this page.' : (edited(i) ? 'Saved your edits to '+v.title+' on this device.' : (was ? v.title+' matches the skill from the discovery again.' : 'No changes to save in '+v.title+'.'))); }
  function flash(b, t){ if (!b) return; if (b._sk==null) b._sk = b.textContent; b.textContent = t; b.classList.add('ok'); clearTimeout(b._skt); b._skt = setTimeout(function(){ b.textContent = b._sk; b.classList.remove('ok'); }, 1500); }
  function copyText(text, btn, okMsg, alt){ function ok(){ flash(btn, 'Copied'); say(okMsg); }
    function fb(){ var f = document.activeElement, ta = document.createElement('textarea'), done = false; ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
      try { done = document.execCommand('copy'); } catch(e){} document.body.removeChild(ta); if (f && f.focus) f.focus(); if (done) ok(); else say('Copy is blocked in this browser.'+(alt || '')); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(ok, fb); else fb(); }
  function download(name, text){ var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], {type:'text/markdown;charset=utf-8'})); a.download = name; a.style.display = 'none'; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 500); }
  /* ---- events ---- */
  list.addEventListener('click', function(e){ var b = e.target.closest ? e.target.closest('button[data-sk]') : null, a = b && b.closest('.sk-card'); if (!a) return; var i = +a.getAttribute('data-i'), k = b.getAttribute('data-sk'), r = cur(i);
    if (k==='toggle'){ OPEN[i] = !OPEN[i]; a.classList.toggle('open', !!OPEN[i]); b.setAttribute('aria-expanded', String(!!OPEN[i])); b.textContent = OPEN[i] ? 'Hide details' : 'Show details'; }
    else if (k==='edit'){ EDIT[i] = true; draw(i); var f = document.getElementById('skf'+i+'-name'); if (f) f.focus(); }
    else if (k==='cancel') close(i, 'Nothing changed in '+r.title+'.');
    else if (k==='copy'){ var t = skillMd(r); LAST.copy = {kind:'skill', name:r.name, text:t}; copyText(t, b, 'Copied the SKILL.md of '+r.name+'.', ' Select Download SKILL.md instead.'); }
    else if (k==='download'){ var t2 = skillMd(r); LAST.download = {name:'SKILL.md', skill:r.name, text:t2}; download('SKILL.md', t2); flash(b, 'Downloaded'); say('Downloaded the SKILL.md of '+r.name+'.'); }
    else if (k==='reset'){ delete EDITS[S0[i].name]; store(); close(i, cur(i).title+' is back to the skill from the discovery.'); } });
  list.addEventListener('submit', function(e){ var fm = e.target; if (!fm.hasAttribute || !fm.hasAttribute('data-skform')) return; e.preventDefault(); save(fm); });
  list.addEventListener('input', function(e){ var fm = e.target.closest ? e.target.closest('form[data-skform]') : null; if (fm) check(fm); });
  list.addEventListener('keydown', function(e){ var fm = e.key==='Escape' && e.target.closest ? e.target.closest('form[data-skform]') : null; if (!fm) return; e.preventDefault(); var i = +fm.getAttribute('data-skform'); close(i, 'Nothing changed in '+cur(i).title+'.'); });
  if (CA) CA.addEventListener('click', function(){ var t = JSON.stringify(all(), null, 2); LAST.copy = {kind:'json', text:t}; copyText(t, CA, 'Copied '+S0.length+' starter skill'+(S0.length===1 ? '' : 's')+' as JSON, with your edits.'); });
  if (RA) RA.addEventListener('click', function(){ EDITS = {}; EDIT = {}; store(); render(); if (CA) CA.focus(); say('Every starter skill is back to the skill from the discovery.'); });
  /* ---- edits kept on this device (in memory when the browser blocks storage) ---- */
  (function(){ var X = null; try { X = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch(e){ X = null; } var E = X && X.edits && typeof X.edits==='object' ? X.edits : {};
    S0.forEach(function(s, i){ var e = has(E, s.name) ? E[s.name] : null; if (!e || typeof e!=='object') return;
      if (!F.every(function(f){ var x = e[f[0]]; return f[2]==='list' ? Array.isArray(x) && x.every(function(y){ return typeof y==='string'; }) : typeof x==='string'; })) return;
      var v = fields(e); if (!same(v, fields(s)) && !Object.keys(problems(v, i, true)).length) EDITS[s.name] = v; });
    var seen = {}; S0.forEach(function(s, i){ var n = cur(i).name; if (has(seen, n)) delete EDITS[s.name]; else seen[n] = 1; }); })();
  render(); var nE = Object.keys(EDITS).length; if (nE) say('Restored your edits to '+nE+' starter skill'+(nE===1 ? '' : 's')+' from this device. Reset all edits starts over.');
  window.__sk = {md:function(i){ return skillMd(cur(i)); }, state:function(){ return S0.map(function(s, i){ return cur(i); }); }, json:function(){ return JSON.stringify(all(), null, 2); }, edits:function(){ return clone(EDITS); }, last:LAST};
})();
"""


IG_LOGO = {'databricks': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.4l9.6 5.3L12 13 2.4 7.7z" fill="#FF3621"/><path d="M2.4 10.9L12 16.2l9.6-5.3v2.8L12 19 2.4 13.7z" fill="#FF3621"/><path d="M2.4 16.2L12 21.5l9.6-5.3v2.4L12 23.9l-9.6-5.3z" fill="#D92A16"/></svg>', 'snowflake': '<svg viewBox="0 0 24 24" aria-hidden="true"><g fill="none" stroke="#29B5E8" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.5v19M3.8 7.25l16.4 9.5M3.8 16.75l16.4-9.5"/><path d="M9.4 4.3L12 6.6l2.6-2.3M9.4 19.7L12 17.4l2.6 2.3M4.1 10.3l3.4-.8-.9-3.3M19.9 13.7l-3.4.8.9 3.3M4.1 13.7l3.4.8-.9 3.3M19.9 10.3l-3.4-.8.9-3.3"/></g></svg>', 'oracle': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.2" y="7.2" width="19.6" height="9.6" rx="4.8" fill="none" stroke="#C74634" stroke-width="2.6"/></svg>', 'sql': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 5.8v12.4c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3V5.8" fill="#0078D4"/><ellipse cx="12" cy="5.8" rx="7.5" ry="3" fill="#50E6FF"/><path d="M4.5 10.2c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3M4.5 14.4c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3" fill="none" stroke="#9AD7FF" stroke-width=".9"/></svg>', 'sap': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M1.5 6h21l-9.6 12H1.5z" fill="#0A8FDB"/><text x="7.4" y="14.3" font-family="Arial, sans-serif" font-size="6.6" font-weight="700" fill="#fff" text-anchor="middle">SAP</text></svg>', 'aws': '<svg viewBox="0 0 24 24" aria-hidden="true"><text x="12" y="12.6" font-family="Arial, sans-serif" font-size="9.6" font-weight="700" fill="#232F3E" text-anchor="middle">aws</text><path d="M4.6 15.4c4.4 2.7 10.2 2.7 14.6 0" fill="none" stroke="#FF9900" stroke-width="1.8" stroke-linecap="round"/><path d="M17.3 14.1l2.3 1.2-1.1 2.3" fill="none" stroke="#FF9900" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>', 'gcp': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.2 9.3A5.2 5.2 0 0117 8.7" fill="none" stroke="#EA4335" stroke-width="2.6" stroke-linecap="round"/><path d="M17 8.7a4.6 4.6 0 01.4 9.6" fill="none" stroke="#4285F4" stroke-width="2.6" stroke-linecap="round"/><path d="M17.4 18.3H8" fill="none" stroke="#34A853" stroke-width="2.6" stroke-linecap="round"/><path d="M8 18.3a4.5 4.5 0 01.2-9" fill="none" stroke="#FBBC05" stroke-width="2.6" stroke-linecap="round"/></svg>', 'onelake': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.4c3.4 3.8 6.8 7.6 6.8 11.4a6.8 6.8 0 01-13.6 0c0-3.8 3.4-7.6 6.8-11.4z" fill="#0F6CBD"/><path d="M7.4 14.2c1.5-1 3.1-1 4.6 0s3.1 1 4.6 0" fill="none" stroke="#8FD6FF" stroke-width="1.6" stroke-linecap="round"/><path d="M9 17.2c1-.6 2-.6 3 0s2 .6 3 0" fill="none" stroke="#8FD6FF" stroke-width="1.4" stroke-linecap="round"/></svg>', 'powerbi': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="14" y="2.5" width="5.6" height="19" rx="1.5" fill="#E8B007"/><rect x="9.2" y="7" width="5.6" height="14.5" rx="1.5" fill="#F2C811"/><rect x="4.4" y="11.5" width="5.6" height="10" rx="1.5" fill="#F8DB6B"/></svg>', 'fabric': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.2 3h13.3l-2.9 5H4.3z" fill="#1FB89A"/><path d="M5.6 10h10.6l-2.9 5H2.7z" fill="#139C82"/><path d="M4 17h5.4l-2.9 5H1.1z" fill="#0B7A64"/></svg>', 'ontology': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6.5L12 4l6 2.5M6 6.5v8M18 6.5v8M6 14.5l6 5 6-5M12 4v15.5M6 6.5l12 8M18 6.5l-12 8" fill="none" stroke="#9C84E8" stroke-width="1.1"/><circle cx="12" cy="4" r="2.4" fill="#5B3FD0"/><circle cx="6" cy="6.5" r="2.3" fill="#7B5CD6"/><circle cx="18" cy="6.5" r="2.3" fill="#7B5CD6"/><circle cx="6" cy="14.5" r="2.3" fill="#9C84E8"/><circle cx="18" cy="14.5" r="2.3" fill="#9C84E8"/><circle cx="12" cy="19.5" r="2.4" fill="#5B3FD0"/></svg>', 'copilot': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.4 3.4h5.4c1.2 0 2.1.9 1.7 2.1l-4.6 13.1c-.4 1.2-1.3 1.9-2.6 1.9H4.9c-1.3 0-2.1-1.2-1.7-2.4L6.6 5.3c.4-1.2 1-1.9 1.8-1.9z" fill="#2B88D8"/><path d="M15.6 3.5h3.5c1.3 0 2.1 1.2 1.7 2.4l-3.4 12.8c-.4 1.2-1 1.9-1.8 1.9h-5.4c-1.2 0-2.1-.9-1.7-2.1L13 5.4c.4-1.2 1.3-1.9 2.6-1.9z" fill="#E8508C" fill-opacity=".9"/><path d="M13 5.4l-2.8 8 1.2 3.2" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1"/></svg>', 'teams': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="17.6" cy="6.8" r="2.6" fill="#7B83EB"/><rect x="13.2" y="10.4" width="8.8" height="8.4" rx="2.6" fill="#7B83EB"/><circle cx="11.4" cy="5.6" r="3" fill="#5059C9"/><rect x="5.4" y="9.6" width="11.4" height="10.6" rx="2.8" fill="#5059C9"/><rect x="2" y="7.4" width="10.6" height="10.6" rx="1.8" fill="#4B53BC"/><path d="M4.6 10.4h5.4M7.3 10.4v5.4" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/></svg>', 'foundry': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.8l9 5.2v10L12 22.2 3 17V7z" fill="#5B3FD0"/><path d="M12 1.8l9 5.2-9 5.2-9-5.2z" fill="#8A6CF0"/><path d="M12 12.2v10L3 17V7z" fill="#3F2AA3"/><path d="M9 9.6h6M9 12.6h4" stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity=".9"/></svg>', 'studio': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="2.5" width="19" height="19" rx="5.5" fill="#0B6A61"/><path d="M15.9 8.4a5.2 5.2 0 100 7.2" fill="none" stroke="#86EBCF" stroke-width="2.4" stroke-linecap="round"/><circle cx="16.8" cy="12" r="1.5" fill="#86EBCF"/></svg>', 'github': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#1F2328"/><path fill="#fff" d="M12 5.2a6.8 6.8 0 00-2.15 13.25c.34.06.46-.15.46-.33v-1.15c-1.9.41-2.3-.92-2.3-.92-.31-.79-.76-1-.76-1-.62-.42.05-.41.05-.41.69.05 1.05.71 1.05.71.61 1.04 1.6.74 1.99.57.06-.44.24-.74.43-.91-1.51-.17-3.1-.76-3.1-3.37 0-.74.27-1.35.7-1.83-.07-.17-.3-.86.07-1.8 0 0 .57-.18 1.87.7a6.5 6.5 0 013.4 0c1.3-.88 1.87-.7 1.87-.7.37.94.14 1.63.07 1.8.44.48.7 1.09.7 1.83 0 2.62-1.6 3.2-3.11 3.36.25.21.46.62.46 1.26v1.87c0 .18.12.4.47.33A6.8 6.8 0 0012 5.2z"/></svg>', 'mcp': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="1.5" y="1.5" width="21" height="21" rx="5" fill="#111"/><g fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round"><path d="M5.5 11.5l5.6-5.6a2.4 2.4 0 013.4 3.4L10 13.8"/><path d="M10.2 9.6l4.2-4.2a2.4 2.4 0 013.4 3.4l-5.9 5.9a2.4 2.4 0 01-3.4 0"/><path d="M13.6 11.2l-5.4 5.4"/></g></svg>', 'salesforce': '<svg viewBox="0 0 24 24" aria-hidden="true"><g fill="#00A1E0"><circle cx="8.2" cy="11.2" r="4.1"/><circle cx="12.8" cy="8.8" r="4.4"/><circle cx="17.4" cy="11.4" r="3.9"/><circle cx="12.4" cy="14.4" r="3.7"/><circle cx="5.2" cy="13.8" r="2.9"/><circle cx="19.6" cy="14.4" r="2.7"/></g></svg>', 'cosmos': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="6" fill="#2F7ED8"/><ellipse cx="12" cy="12" rx="10.4" ry="3.6" fill="none" stroke="#50E6FF" stroke-width="1.6" transform="rotate(-28 12 12)"/><circle cx="18.7" cy="6.5" r="1.5" fill="#50E6FF"/><circle cx="9.6" cy="10" r="1.6" fill="#fff" opacity=".55"/></svg>', 'postgres': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="5" fill="#336791"/><text x="12" y="16" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#fff" text-anchor="middle">Pg</text></svg>', 'mysql': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="5" fill="#00758F"/><text x="12" y="14.6" font-family="Arial, sans-serif" font-size="8.6" font-weight="700" fill="#fff" text-anchor="middle">My</text><path d="M5.2 18c4-1.5 9.4-1.3 13.6.5" stroke="#F29111" stroke-width="1.5" fill="none" stroke-linecap="round"/></svg>', 'dataverse': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.6a9.4 9.4 0 010 18.8" fill="none" stroke="#0B556A" stroke-width="3.2"/><path d="M12 21.4a9.4 9.4 0 010-18.8" fill="none" stroke="#3FC1C9" stroke-width="3.2"/><circle cx="12" cy="12" r="3.3" fill="#1E8C99"/></svg>', 'bigquery': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.8l8.8 5.1v10.2L12 22.2l-8.8-5.1V6.9z" fill="#4386FA"/><circle cx="11.2" cy="11.2" r="3.9" fill="none" stroke="#fff" stroke-width="1.9"/><path d="M14.1 14.1l3.1 3.1" stroke="#fff" stroke-width="2.1" stroke-linecap="round"/></svg>', 'adls': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="4" width="19" height="16" rx="2.6" fill="#0078D4"/><path d="M2.5 9.3h19M2.5 14.6h19" stroke="#50E6FF" stroke-width="1.4"/><circle cx="6" cy="6.7" r="1" fill="#fff"/><circle cx="6" cy="12" r="1" fill="#fff"/><circle cx="6" cy="17.3" r="1" fill="#fff"/></svg>', 'sharepoint': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="13.6" cy="8.2" r="6.2" fill="#036C70"/><circle cx="16.8" cy="14.4" r="4.8" fill="#1A9BA1"/><circle cx="12.8" cy="18.8" r="3.6" fill="#37C6D0"/><rect x="2" y="7" width="10" height="10" rx="1.7" fill="#03787C"/><text x="7" y="15.1" font-family="Arial, sans-serif" font-size="8" font-weight="700" fill="#fff" text-anchor="middle">S</text></svg>', 'iceberg': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 13.6h19" stroke="#0F6CBD" stroke-width="1.4" stroke-linecap="round"/><path d="M6.6 13.6l3.6-8.6 2.3 3.1 1.7-2.1 3.9 7.6z" fill="#BFE6FF" stroke="#0F6CBD" stroke-width="1.1" stroke-linejoin="round"/><path d="M5.4 13.6l2.8 7h7.6l3.1-7z" fill="#0F6CBD" opacity=".5"/></svg>', 'gateway': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="4.5" width="11" height="15.5" rx="1.5" fill="#605E5C"/><path d="M5.5 8.2h5M5.5 11.4h5M5.5 14.6h5" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/><path d="M15.2 12.3h6.3M18.8 9.6l2.7 2.7-2.7 2.7" stroke="#0F6CBD" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>', 'mirror': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5v19" stroke="#8a94a6" stroke-width="1.2" stroke-dasharray="2 2"/><rect x="3" y="6.5" width="6.5" height="11" rx="1.4" fill="#0F6CBD"/><rect x="14.5" y="6.5" width="6.5" height="11" rx="1.4" fill="#0F6CBD" opacity=".42"/><path d="M8 12h7.4M13.3 9.9l2.1 2.1-2.1 2.1" stroke="#fff" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>', 'lakehouse': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11.2L12 4l9 7.2V20H3z" fill="#8a94a6"/><path d="M6 15.6c1.5-1 3-1 4.5 0s3 1 4.5 0 2.6-1 3 0" stroke="#fff" stroke-width="1.4" fill="none" stroke-linecap="round"/></svg>', 'excel': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3.5" fill="#107C41"/><path d="M8.3 7.8l7.4 8.4M15.7 7.8l-7.4 8.4" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>', 'entra': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l9.5 11.6L12 22 2.5 13.6z" fill="#0F6CBD"/><path d="M12 2l9.5 11.6L12 17z" fill="#50E6FF"/><path d="M12 17l9.5-3.4L12 22z" fill="#1490DF"/></svg>'}

# ---------------- Microsoft IQ preview additions ----------------
IG_AZ = "https://azure.microsoft.com/en-us/blog/introducing-the-new-microsoft-iq-putting-your-organizations-intelligence-to-work-in-every-agent/"
IG_CI = "https://azure.microsoft.com/en-us/blog/continuous-improvement-comes-to-microsoft-foundry/"
IG_KG = "https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/foundry-iq-introducing-knowledge-graphs-engineered-for-agents/4572683"
IG_NEXT = "https://microsoft.github.io/ignite26-next-steps/microsoft-iq/"
IG_IQDOCS = "https://learn.microsoft.com/en-us/microsoft-iq/"
IG_WEBIQ = "https://learn.microsoft.com/en-us/web-iq/"
IG_PL = [("guidance", "guidance levels"), ("skills", "skills"), ("tools", "tools"), ("sources", "trusted sources"), ("approvals", "approvals")]
IG_LABS = [("LAB670", "Build your first Microsoft IQ playbook"), ("LAB671", "Build a proactive intelligence agent using Work IQ"),
           ("LAB672", "Ground agents in your business with an ontology in Fabric IQ"), ("LAB673", "Turning data into agent-ready knowledge with Foundry IQ"),
           ("PREL42", "Build with Microsoft IQ: a hands-on workshop for context-aware AI"), ("BRK300", "Building agentic retrieval: from DIY to Foundry IQ")]

def _ig(D): return D.get("iqx") or {}
def _oiq(D): return ((_ig(D).get("orgIQ") or {}).get("name")) or ((D["meta"].get("customerShort") or D["meta"]["customer"]) + " IQ")
def _lg(k, cls="igg-lg"): return f'<span class="{cls}">{IG_LOGO.get(k, "")}</span>' if IG_LOGO.get(k) else ""

def ig_counts(P):
    return "".join(f'<span class="igg-c"><b>{len(P.get(k) or [])}</b> {E(l)}</span>' for k, l in IG_PL if P.get(k))

def ig_whats_next():
    # Rule 9: no release status for named capabilities in this edition; statuses change, so the guide says where to confirm them
    return ('<div class="igg-next igg-mark"><p class="eye">What is next</p><p>Some capabilities shown in this demo are still rolling out, and availability can differ by region and by agreement. '
            'Your Microsoft contact can confirm what is available for your organization today, and the Microsoft Learn links in this guide carry the current details.</p></div>')

def ig_new_html(D):
    ig = _ig(D)
    if not ig: return ""
    P = ig.get("plugin") or {}; KG = ig.get("kgraph") or {}; LP = (ig.get("loop") or {}).get("stages", []); H = ig.get("harness") or {}
    ev = " · ".join(ig.get("everywhere", [])[:6]); cards = []
    if P:
        skf = "".join(f'<li><b>{E(x.get("name", ""))}</b> · <code>{E(x.get("file", ""))}</code></li>' for x in P.get("skills", []) if x.get("file"))
        cards.append((f"{_oiq(D)}: business plugins every agent inherits", E(((ig.get("orgIQ") or {}).get("tagline") or "") + ". " + (P.get("summary") or "")), f'<div class="igg-cs">{ig_counts(P)}</div><p class="mut">Reused in {E(ev)}.</p>' + (f'<p class="mut">Each skill is a file the agents load when the task calls for it (illustrative):</p><ul class="igg-mini2">{skf}</ul>' if skf else ""), "#5B3FD0"))
    ES = ig.get("estate") or {}
    if ES:
        LSc = ES.get("landscape") or {}
        bline = (f'<p class="mut"><b>Today:</b> {E(LSc.get("intro0", ""))}</p>') if LSc else ""
        mline = (f'<p class="mut">Also mirrored or shortcut the same way: {E(", ".join(x["name"] for x in ES.get("more", [])[:9]))} and more.</p>') if ES.get("more") else ""
        cards.append(("The models you trust, extended on top of OneLake", E(LSc.get("intro1", "") or ES.get("intro", "")), bline + '<div class="igg-srcs">' + "".join(f'<span>{_lg(x.get("logo", ""))}{E(x["name"])}<em>{"Shortcut" if x.get("mode") == "shortcut" else "Mirror"}</em></span>' for x in ES.get("sources", [])) + "</div>" + mline, "#0F6CBD"))
    OU = ig.get("ontoUse") or {}
    if OU.get("rows"): cards.append(("One ontology, every way in", E(OU.get("intro", "")), '<ul class="igg-mini2">' + "".join(f'<li>{_lg(r.get("k", ""))}<b>{E(r["name"])}</b> · {E(r.get("d", ""))}</li>' for r in OU["rows"][:5]) + "</ul>", "#5B3FD0"))
    ON = ig.get("onto") or {}
    if ON.get("entities"):
        V = ON.get("version") or {}; Q = ON.get("question") or {}
        n1 = sum(1 for x in ON["entities"] if x.get("lv", 1) < 6); r1 = sum(1 for x in ON.get("relations", []) if x.get("lv", 2) < 6)
        body = (f'<p class="mut"><b>Version 1:</b> {n1} entity types, {r1} relationships, {len(ON.get("metrics", []))} metrics and {len(ON.get("sources", []))} sources, generated from the semantic models.</p>'
                + (f'<p class="mut"><b>Version 2 adds:</b> {E("; ".join(V.get("adds", [])))}.</p>' if V.get("adds") else "")
                + (f'<p class="mut">Asked in the demo: “{E(Q.get("ask", ""))}” {E(Q.get("answer", ""))}.</p>' if Q.get("ask") else ""))
        cards.append(("An ontology that evolves with the business", E(ON.get("intro", "")), body, "#C239B3"))
    WQ = ig.get("webiq") or {}
    if WQ.get("ask"):
        A0 = WQ["ask"]; sc0 = A0.get("scope") or {}; B0 = A0.get("browse") or {}
        who = re.sub(r"^the\s+", "", str(A0.get("who") or "an agent"), flags=re.I); q0 = str(A0.get("question") or "").strip()
        inc0 = ", ".join(sc0.get("include", [])[:4]); rd = B0.get("head") or B0.get("t") or ""
        web_line = (f'In the demo: the {E(who)} asks Web IQ “{E(q0)}”' if q0 else f'In the demo: the {E(who)} checks a public source with Web IQ') \
            + (f', within the scope {E(sc0.get("name", ""))} ({E(inc0)})' if sc0.get("name") else "") + (f', and reads “{E(rd)}” with Browse' if rd else "") \
            + ". Only the public question is sent; nothing about the people or the records involved leaves the organization."
        cards.append(("The world, scoped and cited", "Web IQ gives agents current, cited context from the public web. Agents ask public questions only, a scope keeps them to approved sources, and every passage carries its link and the time it was retrieved.",
                      f'<p class="mut">{web_line}</p>', "#C27C0E"))
    if KG: cards.append(("Facts connected across documents", "Foundry IQ links the facts in procedures, plan documents and rules with your ontology and keeps the source of every link, so agents can answer questions that span documents.", f'<p class="mut">Asked in the demo: “{E(KG.get("question", ""))}”</p>', "#7B5CD6"))
    if LP: cards.append(("Agents that get better the longer they run", "Foundry keeps a trace of every run. The team decides what good looks like, Insights finds what keeps going wrong, Agent Optimizer tests fixes against your evaluations, and statistical tests and release gates prove the winner before the team ships it.", '<ol class="igg-mini">' + "".join(f'<li>{E(s["title"])}</li>' for s in LP) + "</ol>", "#1FB89A"))
    if H.get("where"): cards.append(("Run each agent where it fits", "Hosted agents can run on Foundry and be managed by Microsoft, run on your own Azure Kubernetes Service cluster, or run in your own containers. Prompt agents can use the Microsoft Copilot harness, with reusable skills and sub-agents built in.", '<ul class="igg-mini2">' + "".join(f'<li><b>{E(w["l"])}</b> · {E(w["desc"])}</li>' for w in H["where"]) + "</ul>", "#0F6CBD"))
    if xp_on(D, "copilot"): cards.append(("Copilot hands bigger jobs to Cowork", "Microsoft Copilot brings Chat and Cowork together on Home. When a request needs several steps, Auto suggests Cowork, which writes the Word brief and drafts the Teams post. The brief keeps the most restrictive label of the content it used.", "", "#0078D4"))
    xtra = []
    if xp_on(D, "teams"): xtra.append("follow a live Teams meeting and post the actions as people agree them")
    if xp_on(D, "voice"): xtra.append("answer on a phone line or on the website, with a turn-by-turn trace")
    if any(a.get("reasoning") for a in D["scenario"]["agents"]): xtra.insert(0, "show their reasoning step by step, then sum up what they did")
    if ig.get("listen"): xtra.append("start from an event, not only from a request")
    if ig.get("ask"): xtra.append("ask a person when they are unsure")
    if ig.get("receipt"): xtra.append("leave a receipt for every action, with deletes blocked")
    if xtra: cards.append(("Agents that reason in the open, listen, ask and leave receipts", "In this demo the agents " + (", ".join(xtra[:-1]) + " and " if len(xtra) > 1 else "") + xtra[-1] + ".", "", "#C27C0E"))
    org = D["meta"].get("customerShort") or D["meta"]["customer"]
    return (h3("What Microsoft IQ adds") + '<div class="igg-mark"><p>Microsoft IQ is now one enterprise context platform: Work IQ, Fabric IQ, Foundry IQ and Web IQ, with more than 350 connectors to other systems. Here is what that adds for ' + E(org) + ".</p>"
            + '<div class="igg-new">' + "".join(f'<div class="igg-card" style="--c:{c}"><b>{E(t)}</b><p>{d}</p>{x}</div>' for t, d, x, c in cards) + "</div></div>" + ig_whats_next())

def ig_proof_html():
    return (h3("Proof from the field") + '<div class="igg-proof igg-mark"><span class="igg-pl">AEMO</span><div><b>AEMO keeps Australia&#8217;s grid secure with Microsoft IQ.</b>'
            "<p>The Australian Energy Market Operator co-engineered NEM-GEM, an operational intelligence capability, with Microsoft in under 12 weeks. Powered by Microsoft IQ, it helps control-room operators work through thousands of signals and decide faster, with people in control.</p>"
            f'<p class="mut">Source: <a href="{IG_AZ}" target="_blank" rel="noopener noreferrer">Introducing the new Microsoft IQ</a>, Microsoft Azure Blog, 17 November 2026.</p></div></div>')

def ig_arch_plugin(D):
    ig = _ig(D); P = ig.get("plugin") or {}
    if not P: return ""
    ev = "".join(f'<span class="igg-ch">{_lg(_lgk(x))}{E(x)}</span>' for x in ig.get("everywhere", []))
    lib = (ig.get("orgIQ") or {}).get("plugins") or []
    libh = ('<div class="igg-lib">' + "".join(f'<span class="{"here" if x.get("here") else ""}">{E(x["name"])}<em>{"in this demo" if x.get("here") else E(x.get("owner", ""))}</em></span>' for x in lib) + "</div>") if lib else ""
    return ('<div class="alay igg-plug igg-mark"><p class="eye">' + E(_oiq(D)) + ' · business plugins: the know-how every agent inherits</p>' + libh + '<div class="igg-plr"><div class="igg-pln"><b>' + E(P.get("name", "")) + "</b><span>Business plugin · " + E(P.get("owner", ""))
            + (f' · version {E(P["version"])}' if P.get("version") else "") + '</span></div><div class="igg-cs">' + ig_counts(P) + "</div></div>"
            + (f'<div class="igg-ev"><span class="mut">Reused in</span>{ev}</div>' if ev else "") + "</div>")

def ig_arch_after(D):
    ig = _ig(D); H = ig.get("harness") or {}; LP = (ig.get("loop") or {}).get("stages", []); C = ig.get("connectors") or {}; h = ig_estate_row(D)
    if C: h += f'<div class="igg-row igg-mark"><p class="eye">Beyond the four IQs</p><div class="igg-conn"><b>{E(C.get("title", ""))}</b><span>{E(C.get("list", ""))}</span></div></div>'
    if H.get("where"): h += '<div class="igg-row igg-mark"><p class="eye">Where the agents run</p><div class="igg-wh">' + "".join(f'<div><b>{E(w["l"])}</b><span>{E(w["desc"])}</span></div>' for w in H["where"]) + "</div>" + (f'<p class="mut">{E(H["whereNote"])}</p>' if H.get("whereNote") else "") + "</div>"
    if LP: h += '<div class="igg-row igg-mark"><p class="eye">How the agents get better</p><ol class="igg-loop">' + "".join(f'<li><span class="qn">{i + 1}</span><div><b>{E(s["title"])}</b><span>{E(s.get("tag", ""))}</span></div></li>' for i, s in enumerate(LP)) + "</ol></div>"
    return h

def arch_html(D):
    h = arch_htmlX(D); pl = ig_arch_plugin(D); k = h.find('<div class="alay"><p class="eye">Agents working together')
    if pl and k > 0: h = h[:k] + pl + h[k:]
    if _ig(D).get("loop"): h = h.replace("Tracing, evaluation and Agent Optimizer", "Continuous improvement loop")
    return h + ig_arch_after(D)

def _lgk(t):
    t = str(t).lower()
    for pat, k in [("copilot studio", "studio"), ("github", "github"), ("databricks", "databricks"), ("teams", "teams"), ("foundry", "foundry"), ("mcp", "mcp"), ("excel", "excel"), ("power bi", "powerbi"), ("copilot", "copilot"),
                   ("snowflake", "snowflake"), ("oracle", "oracle"), ("salesforce", "salesforce"), ("bigquery", "bigquery"), ("onelake", "onelake"), ("fabric", "fabric")]:
        if pat in t: return k
    return ""

def _onsum(D):
    ON = _ig(D).get("onto") or {}
    if not ON.get("entities"): return ""
    n1 = sum(1 for x in ON["entities"] if x.get("lv", 1) < 6); r1 = sum(1 for x in ON.get("relations", []) if x.get("lv", 2) < 6)
    n2 = len(ON["entities"]); r2 = len(ON.get("relations", []))
    return f": {n1} entity types and {r1} relationships, then {n2} and {r2} in version 2, learned from this case"

def ig_estate_row(D):
    ES = _ig(D).get("estate") or {}
    if not ES: return ""
    srcs = "".join(f'<div class="igg-sr {E(x.get("mode", "mirror"))}">{_lg(x.get("logo", ""))}<div><b>{E(x["name"])}</b><span>{E(x.get("data", ""))}</span><em>{"Shortcut" if x.get("mode") == "shortcut" else "Mirror"}</em></div></div>' for x in ES.get("sources", []))
    more = "".join(f'<span title="{E(x.get("detail", ""))}">{_lg(x.get("logo", ""))}{E(x["name"])}{(" · " + E(x["status"])) if x.get("status") else ""}</span>' for x in ES.get("more", []))
    mods = "".join(f'<div class="igg-md"><b>{_lg("powerbi")}{E(m["name"])}</b><span>Powers today: {E(" · ".join(r["n"] for r in m.get("reports", [])))}</span><em>{E(m.get("users", ""))}</em></div>' for m in ES.get("models", []))
    U = _ig(D).get("ontoUse") or {}
    if U.get("rows"):
        cons = "".join(f'<span>{_lg(r.get("k", ""))}<b>{E(r["name"])}</b><em>{E(r.get("via", ""))}{(" · " + E(r["status"])) if r.get("status") else ""}</em></span>' for r in U["rows"])
        last = f'<div class="igg-esc"><p class="eye2">{E(U.get("title", "How the ontology is used"))}</p><div class="igg-cons igg-ways">{cons}</div></div>'
    else:
        cons = "".join(f'<span>{_lg(c["k"])}{E(c["l"])}</span>' for c in ES.get("consumers", []))
        last = f'<div class="igg-esc"><p class="eye2">Used by</p><div class="igg-cons">{cons}</div></div>'
    O = (D.get("fabricIQ") or {}).get("ontology") or {}
    B = ES.get("before") or {}; L = ES.get("onelake") or {}; LS = ES.get("landscape") or {}
    ba = ""
    if B and LS:
        kp = "".join(f'<span><em>{E(x["l"])}</em><b class="b0">{E(x["before"])}</b><i>→</i><b class="b1">{E(x["after"])}</b></span>' for x in B.get("kpis", []))
        def _kv(v):
            return f"{v:,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else E(str(v))
        def dash(k):
            return "".join(f'<span class="igg-dn{" bad" if (k == 0 and d["kpi"][0] != d["kpi"][1]) else ""}">{_lg("powerbi")}<em>{E(d["n"])}</em><b>{_kv(d["kpi"][k])}</b><small>{E(d["fresh"][k])}</small></span>' for d in LS.get("dashboards", []))
        def mdl(k):
            return "".join(f'<span class="igg-mm"><em>{E(m["name"])}</em><i class="m{k}">{E(m["mode"][k])}</i></span>' for m in LS.get("models", []))
        T = LS.get("etl") or {}
        how0 = f'{E(T.get("title", ""))} ({E(" › ".join(T.get("steps", [])))}) copy each platform into a {E(T.get("lake", "historical lakehouse").lower())}; DirectQuery queries the case database live.'
        how1 = "Mirroring and shortcuts, managed by Fabric, bring every platform into OneLake: no pipelines, one copy, near real time."
        A0 = LS.get("agents0") or {}
        if A0.get("reach"):
            st = [x["l"][:1].lower() + x["l"][1:] for x in A0.get("stitch", [])]
            how0 += " " + E(" and ".join(x["l"] for x in A0["reach"])) + " already answer from these models, but " + E((", ".join(st[:-1]) + " and " + st[-1]) if len(st) > 1 else "".join(st)) + " are still stitched together, agent by agent."
        ba = ('<div class="igg-ba"><div class="igg-bab"><p class="eye2">Current landscape</p><b>' + E((lambda t: t[:1].upper() + t[1:])(LS.get("title0", "").replace("Current landscape: ", ""))) + '</b>'
              + f'<div class="igg-dns">{dash(0)}</div><div class="igg-mms">{mdl(0)}</div><p class="mut">{how0}</p></div>'
              + '<div class="igg-baa"><p class="eye2">' + E(LS.get("title1", "").split(": ", 1)[0] if ": " in LS.get("title1", "") else FABRIC_ONE) + '</p><b>' + E((lambda t: t[:1].upper() + t[1:])(LS.get("title1", "").split(": ", 1)[-1])) + '</b>'
              + f'<div class="igg-dns">{dash(1)}</div><div class="igg-mms">{mdl(1)}</div><p class="mut">{how1}</p></div></div><div class="igg-bak">{kp}</div>')
    return ('<div class="igg-row igg-mark"><p class="eye">Where the data comes from</p>' + ba + '<div class="igg-es">'
            + f'<div class="igg-esc"><p class="eye2">Your platforms</p>{srcs}</div><span class="igg-esa">→</span>'
            + f'<div class="igg-esc lake">{_lg("onelake")}<b>OneLake</b><span>Mirroring keeps copies in sync; shortcuts read data in place. Managed by Fabric, with no ETL to build.</span></div><span class="igg-esa">→</span>'
            + f'<div class="igg-esc"><p class="eye2">Power BI semantic models</p>{mods}</div><span class="igg-esa">→</span>'
            + f'<div class="igg-esc onto">{_lg("ontology")}<b>Fabric IQ ontology</b><span>{E(O.get("name", ""))}, generated from the semantic models{E(_onsum(D))}</span></div><span class="igg-esa">→</span>'
            + last + '</div>'
            + (f'<div class="igg-more"><span class="mut">Also mirrored or shortcut into OneLake, the same way</span>{more}</div>' if more else "")
            + (f'<p class="mut">{E(ES.get("research", ""))}</p>' if ES.get("research") else "") + "</div>")

def ig_brief(D):
    ig = _ig(D); P = ig.get("plugin") or {}; LP = (ig.get("loop") or {}).get("stages", []); h = ""
    if P:
        g = [f'{x.get("level", "")}: {x.get("text", "")}' for x in P.get("guidance", [])]
        rows = [("Name and owner", f'{P.get("name", "")} · {P.get("owner", "")}'), ("Guidance", " → ".join(g)), ("Skills", "; ".join(x.get("name", "") for x in P.get("skills", []))),
                ("Tools", "; ".join(x.get("name", "") for x in P.get("tools", []))), ("Trusted sources", "; ".join(x.get("title", "") for x in P.get("sources", []))),
                ("Approvals", "; ".join(P.get("approvals", []))), ("Guardrails", "; ".join(P.get("guardrails", [])))]
        h += f"<p><b>Business plugin in {E(_oiq(D))}</b> (the know-how every agent inherits)</p><ul>" + "".join(f"<li>{E(k)}: {E(v)}</li>" for k, v in rows if v.strip(" ·")) + "</ul>"
    ES = ig.get("estate") or {}
    if ES: h += "<p><b>Where the data comes from</b></p><ul>" + "".join(f'<li>{E(x["name"])}: {E(x.get("data", ""))} ({"shortcut, data stays in place" if x.get("mode") == "shortcut" else "mirrored into OneLake"})</li>' for x in ES.get("sources", [])) + "".join(f'<li>{E(m["name"])} powers today: {E(", ".join(r["n"] for r in m.get("reports", [])))}</li>' for m in ES.get("models", [])) + "</ul>"
    if ES.get("more"): h += "<p><b>Other sources that come in the same way</b></p><ul><li>" + E(", ".join(f'{x["name"]} ({"shortcut" if x.get("mode") == "shortcut" else "mirror"})' for x in ES["more"])) + "</li></ul>"
    LSb = ES.get("landscape") or {}
    if LSb.get("models"): h += "<p><b>Semantic models: today and with OneLake</b></p><ul>" + "".join(f'<li>{E(m["name"])}: {E(m["mode"][0])} today ({E(m["note"][0].lower())}); {E(m["mode"][1])} on OneLake</li>' for m in LSb["models"]) + "</ul>"
    AC = (ig.get("harness") or {}).get("access") or {}
    if AC.get("byAgent"):
        lab = {o["k"]: o["l"] for o in AC.get("options", [])}
        rows = [f'{a["name"]}: {lab.get(AC["byAgent"].get(a["id"]), "")}' if AC["byAgent"].get(a["id"]) else f'{a["name"]}: does not need the ontology' for a in D["scenario"]["agents"]]
        h += "<p><b>How each agent reaches the ontology</b></p><ul>" + "".join(f"<li>{E(r)}</li>" for r in rows) + "</ul>"
    if LP: h += "<p><b>How the agents get better</b></p><ul>" + "".join(f'<li>{E(s["title"])}: {E(s.get("desc") or s.get("tag", ""))}</li>' for s in LP) + "</ul>"
    return h

def ig_bp_plugin(D):
    ig = _ig(D); P = ig.get("plugin") or {}
    if not P: return None
    return {"name": P.get("name", ""), "org": _oiq(D), "owner": P.get("owner", ""), "version": P.get("version", ""),
            "guidance": [f'{x.get("level", "")}: {x.get("text", "")}' for x in P.get("guidance", [])], "skills": [x.get("name", "") for x in P.get("skills", [])],
            "tools": [x.get("name", "") for x in P.get("tools", [])], "sources": [x.get("title", "") for x in P.get("sources", [])],
            "approvals": list(P.get("approvals", [])), "guardrails": list(P.get("guardrails", [])), "usedIn": list(ig.get("everywhere", []))}

def blueprint_context(D, G):
    ctx = blueprint_contextX(D, G)
    ctx["trust"] = [("A continuous improvement loop: experts set the standard, Insights finds recurring problems, Agent Optimizer tests fixes against your evaluations, and statistical tests and release gates prove them before people ship them"
                     if x.startswith("Tracing, evaluation and Agent Optimizer") else x) for x in ctx.get("trust", [])]
    LP = (_ig(D).get("loop") or {}).get("stages", [])
    if LP: ctx["loop"] = [[s["title"], s.get("desc") or s.get("tag", "")] for s in LP]
    if _ig(D).get("plugin") and len(ctx.get("path", [])) > 1: ctx["path"][1][1] = "Build the agents, the toolboxes and the business plugin in this blueprint against a sample of real cases."
    return ctx

IG_COMM = [("Microsoft Agent Factory training", "Training"), ("The Microsoft IQ Series", "Hands-on"), ("Microsoft IQ on Discord", "Community"), ("Agents League for Microsoft IQ", "Challenge"), ("IQ Series: Foundry IQ badge", "Badge")]


def _lab_kind(code): return "Lab" if code.startswith("LAB") else ("Workshop" if code.startswith("PREL") else "Session")


def learning_plan_html(D, SN):
    """The learning plan section: the action bar (export, copy, email) on top, then every Microsoft Learn resource by topic,
    learning paths by role, the Microsoft IQ Series with the labs and community, the certifications and a 90-day plan alongside
    the pilot. The exported plan carries the same content (learning_plan_data)."""
    roles = "".join(f'<div class="card skc"><b>{E(r)}</b><p class="mut">{E(why)}</p><ul class="links">' + "".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener noreferrer">{E(t)}</a><span class="kind">{E(k)}</span></li>' for t, u, k in items) + "</ul></div>" for r, why, items in SKILL_ROLES)
    labs = "".join(f'<li><a href="{IG_NEXT}" target="_blank" rel="noopener noreferrer"><b>{E(c)}</b> · {E(t)}</a><span class="kind">{_lab_kind(c)}</span></li>' for c, t in IG_LABS)
    comm = "".join(f'<li><a href="{IG_IQDOCS}" target="_blank" rel="noopener noreferrer">{E(t)}</a><span class="kind">{E(k)}</span></li>' for t, k in IG_COMM)
    comm += f'<li><a href="{IG_WEBIQ}" target="_blank" rel="noopener noreferrer">Microsoft Web IQ: docs, training and samples</a><span class="kind">Docs</span></li>'
    certs = table(["Exam", "Certification", "Who it is for", "Details"], [[f"<b>{E(c)}</b>", E(n), E(w), f'<a href="{CERT_URL}{E(c)}" target="_blank" rel="noopener noreferrer">Microsoft Learn</a>'] for c, n, w in CERTS])
    series = table(["Track", "Episodes", "Hands-on"], [[f"<b>{E(a)}</b>", E(b), E(c)] for a, b, c in IQ_SERIES])
    days = plan_days(SN)
    return (plan_bar()
            + h3("Microsoft Learn by topic") + "<p>Every resource behind the demo, in the order its How it works tabs show them. Clear a topic or a page to leave it out of the plan; the choice is kept on this device.</p>" + learn_library(D, actions=False)
            + h3("Learning paths by role") + f'<div class="grid2">{roles}</div>'
            + h3("The Microsoft IQ Series and hands-on labs") + f'<div class="card iqs"><p>{E(IQ_SERIES_TEXT)}</p>'
            + f'<p><a class="btn primary" href="{IQ_SERIES_URL}" target="_blank" rel="noopener noreferrer">Open the IQ Series on GitHub</a></p>' + series
            + '<p class="mut">The repository also points to a three-day Microsoft IQ Deep Dive workshop concept and to the Microsoft IQ Live series for news, demonstrations and architecture guidance.</p></div>'
            + '<div class="grid2 mt"><div class="card skc"><b>Hands-on labs and session repositories</b><p class="mut">The Microsoft IQ next-steps page collects these labs with their GitHub repositories, and a skilling playlist: Architect Context-Aware Agents with the Microsoft IQ Stack.</p><ul class="links">' + labs + "</ul></div>"
            + '<div class="card skc"><b>Community, challenges and badges</b><p class="mut">Listed under Resources in the Microsoft IQ documentation on Microsoft Learn.</p><ul class="links">' + comm + "</ul></div></div>"
            + '<p class="mut">For a deep dive, watch the session Build your IQ using your unique enterprise context with Microsoft IQ (BRK293).</p>'
            + h3("Certifications") + f"<p>{E(CERT_NOTE)}</p>" + certs
            + h3(days["title"]) + table(days["cols"], [[f"<b>{E(r[0])}</b>"] + [E(x) for x in r[1:]] for r in days["rows"]], "sm"))


def learning_plan_data(D, G):
    """What the exported learning plan carries besides the Learn selection on the page: learning paths by role, the IQ Series
    with the labs and community, the certifications and a 90-day plan, plus the title parts, the date and the brand colors.
    Standalone wording: no section numbers, nothing that claims a customer result."""
    dm = D["meta"]; org = dm["customer"]; b = dm.get("brand") or {}
    return {"customer": org, "short": dm.get("customerShort") or org, "useCase": dm.get("useCase", ""), "date": (G.get("meta") or {}).get("date", ""),
            "brand": b.get("primary") or "#0F6CBD", "brandD": b.get("primaryDark") or b.get("primary") or "#0F6CBD",
            "intro": ("Everything the teams behind this use case need to learn, in one plan. It follows the demo: the topics come in the order its How it works tabs show them, "
                      "each with why it matters and the Microsoft Learn resources behind it, then learning paths by role, hands-on labs, the certifications that fit and a 90-day plan alongside a pilot."),
            "roles": [{"r": r, "why": w, "links": [{"t": t, "u": u, "k": k} for t, u, k in items]} for r, w, items in SKILL_ROLES],
            "series": {"url": IQ_SERIES_URL, "intro": IQ_SERIES_TEXT, "rows": [list(x) for x in IQ_SERIES]},
            "labs": [{"t": f"{c} · {t}", "u": IG_NEXT, "k": _lab_kind(c)} for c, t in IG_LABS] + [{"t": t, "u": IG_IQDOCS, "k": k} for t, k in IG_COMM]
                    + [{"t": "Microsoft Web IQ: docs, training and samples", "u": IG_WEBIQ, "k": "Docs"}],
            "labsNote": "The Microsoft IQ next-steps page collects the labs with their GitHub repositories; the community resources are listed in the Microsoft IQ documentation.",
            "certs": [{"c": c, "n": n, "w": w, "u": CERT_URL + c} for c, n, w in CERTS], "certNote": CERT_NOTE,
            "days": dict(plan_days(), lede="Alongside a pilot, so each team learns what it needs when it needs it."),
            "footer": (f"Prepared from the Microsoft IQ demo for {org}. The demo is a simulated experience with illustrative data: its agents, people and records are fictional. "
                       "Microsoft Learn pages change; open each link for the latest.")}


def _has_build(D):
    P = (((D.get("iqx") or {}).get("agenticLoop") or {}).get("prompts")) or {}
    return bool(P.get("rapid") or P.get("sdd"))

IG_GCSS = """
.igg-new{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:10px 0 14px}
.igg-card{border:1px solid #e3e7ef;border-top:4px solid var(--c);border-radius:12px;padding:12px 14px;background:#fff}
.igg-card>b{display:block;font-size:15px;margin-bottom:4px}.igg-card p{margin:4px 0;font-size:14px}
.igg-cs{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.igg-c{font-size:12px;background:#f4efff;color:#3b2a7a;border-radius:999px;padding:2px 9px}.igg-c b{font-size:12px}
ol.igg-mini{display:flex;flex-wrap:wrap;gap:6px;list-style:none;padding:0;margin:6px 0;counter-reset:s}ol.igg-mini li{counter-increment:s;font-size:12px;background:#e9f8f3;color:#0b5e4b;border-radius:999px;padding:2px 9px}ol.igg-mini li:before{content:counter(s) " · ";font-weight:700}
ul.igg-mini2{margin:6px 0 0;padding-left:18px;font-size:13px}
.igg-next{border:1px dashed #b9a5ef;background:#faf7ff;border-radius:12px;padding:12px 16px;margin:12px 0}.igg-next ul{margin:6px 0 0;padding-left:20px}.igg-next li{margin:4px 0}
.igg-proof{display:flex;gap:14px;align-items:flex-start;border:1px solid #e3e7ef;border-radius:12px;padding:14px;background:linear-gradient(135deg,#f4f9ff,#fff)}.igg-proof p{margin:6px 0}
.igg-pl{flex:none;width:64px;height:64px;border-radius:14px;background:#0E1A33;color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:15px;letter-spacing:.5px}
.alay.igg-plug{border:1px solid #c8b6f2;background:linear-gradient(180deg,#f8f5ff,#fff)}
.igg-plr{display:flex;flex-wrap:wrap;gap:12px;align-items:center}.igg-pln b{display:block;color:#3b2a7a}.igg-pln span{font-size:12px;color:#5a6270}
.igg-ev{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px;font-size:12px}.igg-ch{border:1px solid #d9d2f3;border-radius:999px;padding:2px 9px;background:#fff;font-size:12px}
.igg-row{border:1px solid #e3e7ef;border-radius:12px;padding:10px 12px;margin-top:10px;background:#fff}
.igg-conn{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}.igg-conn span{color:#5a6270;font-size:13px}
.igg-wh{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.igg-wh div{border:1px solid #cfe0f3;background:#f3f8fd;border-radius:10px;padding:8px 10px}.igg-wh b{display:block;font-size:13px}.igg-wh span{font-size:12px;color:#5a6270}
ol.igg-loop{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;list-style:none;padding:0;margin:0}ol.igg-loop li{display:flex;gap:8px;align-items:flex-start;border:1px solid #bfe8da;background:#f2fbf8;border-radius:10px;padding:8px}ol.igg-loop b{display:block;font-size:13px}ol.igg-loop li div>span{font-size:12px;color:#5a6270}
.bpplug{border:1px solid #c8b6f2;border-radius:12px;background:linear-gradient(180deg,#f8f5ff,#fff);padding:12px 14px;margin:12px 0}
.bpph{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.bpph .sp{flex:1}.bpph b{display:block}.bpph .mut{font-size:12px}
.bppi{width:30px;height:30px;border-radius:8px;background:#5B3FD0;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:14px}
.bppcs{display:flex;flex-wrap:wrap;gap:6px;order:5;flex-basis:100%;padding-left:40px}.bppc{font-size:12px;background:#fff;border:1px solid #d9d2f3;color:#3b2a7a;border-radius:999px;padding:2px 9px}.bppc b{display:inline}
.bppv{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:10px}.bppv ul{margin:4px 0 0;padding-left:18px;font-size:13px}.bppv .eye{display:block}
.bppe{margin-top:10px}.bppr{display:grid;grid-template-columns:2fr 2fr 1fr;gap:10px}.bppg{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:10px}
.bppe input,.bppe textarea{width:100%;box-sizing:border-box;font:inherit;font-size:13px;border:1px solid #d5dbe5;border-radius:8px;padding:6px 8px}.bppe .mut{display:block;font-size:11px;font-weight:400}
.igg-lg{display:inline-flex;width:18px;height:18px;vertical-align:-4px;margin-right:5px;flex:none}.igg-lg svg{width:100%;height:100%}
.igg-srcs{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.igg-srcs>span{display:inline-flex;align-items:center;gap:2px;font-size:12px;border:1px solid #dfe6ef;border-radius:999px;padding:2px 9px;background:#fff}.igg-srcs em{font-style:normal;font-size:10.5px;color:#0b6a5b;margin-left:5px}
.igg-lib{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 8px}.igg-lib>span{font-size:12px;font-weight:600;border:1px solid #ded6f7;border-radius:9px;padding:3px 9px;background:#fff}.igg-lib>span.here{border-color:#7B5CD6;background:#f4efff}.igg-lib em{font-style:normal;font-weight:400;color:#8a8886;margin-left:5px;font-size:11px}
.igg-es{display:flex;align-items:stretch;gap:6px;overflow-x:auto}.igg-esa{align-self:center;color:#8a94a6;font-weight:700}
.igg-esc{flex:1;min-width:150px;border:1px solid #e3e7ef;border-radius:12px;padding:8px 10px;background:#fff;display:flex;flex-direction:column;gap:5px;font-size:12px}
.igg-esc>b{font-size:13.5px;display:flex;align-items:center}.igg-esc>span{color:#5a6270}.igg-esc.lake{background:#effaf6;border-color:#9fd3c5}.igg-esc.onto{background:#f4efff;border-color:#c8b6f2}
.eye2{margin:0;font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#5a6270}
.igg-sr{display:flex;gap:6px;align-items:flex-start}.igg-sr b{display:block;font-size:12.5px}.igg-sr div>span{display:block;color:#5a6270;font-size:11.5px}.igg-sr em{font-style:normal;font-size:10.5px;font-weight:700;color:#0b6a5b}.igg-sr.shortcut em{color:#135b80}
.igg-md b{display:flex;align-items:center;font-size:12.5px}.igg-md>span{display:block;color:#5a6270;font-size:11.5px}.igg-md em{font-style:normal;font-size:11px;color:#8a6d00}
.igg-cons{display:flex;flex-direction:column;gap:4px}.igg-cons>span{display:flex;align-items:center;font-size:12px}
.igg-tog{position:fixed;left:14px;bottom:14px;z-index:60;background:#5B3FD0;color:#fff;border:0;border-radius:999px;padding:9px 15px;font:700 13px/1 Segoe UI,Arial,sans-serif;box-shadow:0 6px 18px rgba(91,63,208,.35);cursor:pointer}
body.igg-show .igg-mark{outline:2px dashed #7B5CD6;outline-offset:4px;position:relative}
body.igg-show .igg-mark:after{content:"New";position:absolute;top:-11px;right:-6px;background:#5B3FD0;color:#fff;font:700 10px/1.6 Segoe UI,Arial,sans-serif;border-radius:999px;padding:0 8px;z-index:2}
.igg-ba{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:4px 0 8px}.igg-ba>div{border-radius:12px;padding:9px 12px;font-size:12.5px}.igg-ba b{display:block;font-size:13.5px;margin-bottom:3px}.igg-ba ul{margin:2px 0 0;padding-left:18px}.igg-ba li{margin:2px 0}
.igg-bab{background:#fff6f6;border:1px solid #f1c9cc}.igg-bab .eye2{color:#a4262c}.igg-baa{background:#effaf6;border:1px solid #9fd3c5}.igg-baa .eye2{color:#0b6a5b}
.igg-dns{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:6px 0}.igg-dn{display:grid;grid-template-columns:auto 1fr;column-gap:4px;align-items:center;background:#fff;border:1px solid #e3e7ef;border-radius:9px;padding:5px 7px}.igg-dn em{font-style:normal;font-size:10.5px;color:#5a6270;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.igg-dn b{grid-column:1/3;font-size:17px;color:#0b4f42}.igg-dn.bad b{color:#a4262c}.igg-dn small{grid-column:1/3;font-size:10.5px;color:#5a6270}
.igg-mms{display:flex;flex-wrap:wrap;gap:5px;margin:2px 0 6px}.igg-mm{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;background:#fff;border:1px solid #e3e7ef;border-radius:999px;padding:2px 4px 2px 9px}.igg-mm em{font-style:normal}.igg-mm i{font-style:normal;font-weight:700;font-size:10.5px;border-radius:999px;padding:1px 7px;background:#fff4ce;color:#8a5a00}.igg-mm i.m1{background:#efeafd;color:#4b2fb8}
.igg-bak{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}.igg-bak>span{display:inline-flex;align-items:baseline;gap:5px;border:1px solid #e3e7ef;border-radius:10px;padding:4px 10px;font-size:12px;background:#fff}.igg-bak em{font-style:normal;color:#5a6270;font-size:11px}.igg-bak .b0{color:#a4262c}.igg-bak .b1{color:#0b6a5b}.igg-bak i{font-style:normal;color:#8a94a6}
.igg-more{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:8px}.igg-more>span:not(.mut){display:inline-flex;align-items:center;font-size:11.5px;border:1px solid #e3e7ef;border-radius:999px;padding:2px 8px;background:#fff}.igg-more .mut{margin-right:4px}
.igg-ways>span{display:grid;grid-template-columns:22px 1fr;column-gap:2px;align-items:center}.igg-ways>span b{font-size:12px;font-weight:600}.igg-ways>span em{grid-column:2;font-style:normal;font-size:10.5px;color:#4b2fb8}
.igg-mini2 li .igg-lg{vertical-align:-3px}
@media (max-width:900px){.igg-new,.igg-wh,ol.igg-loop,.bppv,.bppg,.bppr,.igg-ba{grid-template-columns:1fr}}
@media print{.igg-tog{display:none}.igg-card,.igg-proof,.igg-next{break-inside:avoid}}
"""
IG_GJS = "(function(){var b=document.createElement('button');b.type='button';b.className='igg-tog';b.textContent='Show what is new';b.onclick=function(){var on=document.body.classList.toggle('igg-show');b.textContent=on?'Hide the outlines':'Show what is new';};document.body.appendChild(b);})();"


# ---------------- coach each experience, how to make this real
G8_INTERNAL = {}
XP8_NAME = {"console": "Operations console", "copilot": "Microsoft Copilot", "teams": "Teams channel", "website": "Customer website", "voice": "Voice agent"}
XP8_KEY = {"console": "D", "copilot": "M", "teams": "C", "website": "W", "voice": "V"}
XP8_MIN = {"console": 6, "copilot": 4, "teams": 3, "website": 3, "voice": 3}
XP8_LAND = {
    "console": "The agents do the legwork across every source, a person makes the one decision that matters, and every action leaves a receipt.",
    "copilot": "Talking to the data people already trust comes with a Copilot license. One more question hands the work to the agents, on the same models and permissions.",
    "teams": "The agents work where the team already talks. Questions, answers and approvals stay in the thread, so nobody switches tools.",
    "website": "Customers get answers from their own records and the plan documents, personalized and cited. The same knowledge serves employees and customers, without Work IQ.",
    "voice": "One call resolves it. The voice agent uses the same agents and knowledge as everyone else, and hands over with the whole story when a person is needed."}
XP8_WATCH = {
    "console": "If the room wants to move faster, use the pace control (1x, 2x, 4x) or press S to skip the replay; R resets the scenario.",
    "copilot": "Let the knowledge bubble fade, or close it, before the next question. Keep the first question about the data; save the agents for the second.",
    "teams": "Post one message at a time and let the reply land before the next. If a thread repeats, press R to reset.",
    "website": "Keep Work IQ out of this story: the assistant sees only the signed-in customer's own records, the plan documents and public rules.",
    "voice": "Say before the call that the browser plays a synthetic preview voice. Turn the sound on with Audio off; captions always run."}
XP8_AUD = {"console": "Employees", "copilot": "Employees", "teams": "Employees", "website": "Customers", "voice": "Customers"}

def _e8(x):
    return (str(x) if x is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def _m8(x):
    import re as _re
    return _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _e8(x))
def _sent8(x):
    x = (x or "").strip()
    return x if not x or x[-1] in ".?!" else x + "."

def _hist8(D):
    H = ((D.get("iqx") or {}).get("estate") or {}).get("hist") or {}
    return H.get("platform") or "Databricks"

def ig8_hist_sub(D):
    """Replace the {hist} token with the historical lakehouse platform everywhere in the demo data."""
    name = _hist8(D)
    def walk(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, str): o[k] = v.replace("{hist}", name)
                else: walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str): o[i] = v.replace("{hist}", name)
                else: walk(v)
    walk(D)
    return D

def _xp8_list(D):
    X = D.get("experiences") or {}
    inc = X.get("include")
    if isinstance(inc, list) and inc: return [k for k in inc if k in XP8_NAME]
    out = ["console"]
    if D.get("m365"): out.append("copilot")
    for k in ("teams", "website", "voice"):
        if X.get(k): out.append(k)
    return out

def _xp8_steps(D, k):
    X = D.get("experiences") or {}; sc = D.get("scenario") or {}; M = D.get("meta") or {}
    if k == "console":
        h = sc.get("hitl") or {}
        return [f"Open the **{M.get('appName') or 'operations console'}** and select **{sc.get('launchLabel') or 'Run'}** on {sc.get('recordId') or 'the record'}.",
                "Point to **Powered by** on a reasoning step and the answer it returned; when an agent finishes, open **What it returned**.",
                f"At the decision, read the recommendation, select **{next((o.get('label') for o in (h.get('options') or []) if o.get('id') == 'approve'), 'Approve')}**, then show the action receipts and the work that follows."]
    if k == "copilot":
        T = (D.get("m365") or {}).get("turns") or []
        q0 = T[0].get("user") if T else ""; q1 = T[1].get("user") if len(T) > 1 else ""
        s = [f"Ask: \u201c{q0}\u201d" if q0 else "Ask a plain question about the data.",
             "Point to the knowledge bubble: the answer comes from the Power BI semantic model, with the person's own permissions and the sensitivity label."]
        if q1: s.append(f"Then ask: \u201c{q1}\u201d, and watch the agents do the work behind the answer.")
        return s
    if k == "teams":
        T = X.get("teams") or {}; th = T.get("threads") or []
        s = [f"Open the **{T.get('channel') or 'team'}** channel" + (f" in {T.get('team')}" if T.get("team") else "") + "."]
        if th: s.append(f"Post: \u201c{th[0].get('text', '')}\u201d")
        s.append("Show the agent working in the thread, its answer with sources and the approval card." if any(t.get("approve") for t in th) else "Show the agent's answer with its sources in the thread.")
        return s
    if k == "website":
        W = X.get("website") or {}; tu = W.get("turns") or []; A = W.get("assistant") or {}
        s = [f"Open **{W.get('siteName') or 'the website'}** and select **{(W.get('hero') or {}).get('cta') or 'the chat button'}**, or the chat button at the bottom right."]
        if tu: s.append(f"Ask as {(W.get('customer') or {}).get('name') or 'the customer'}: \u201c{tu[0].get('user', '')}\u201d")
        s.append(f"Show how the {A.get('name') or 'assistant'} answers from the customer's own records, then follow the next step it offers." + (f" Ask: \u201c{tu[1].get('user', '')}\u201d" if len(tu) > 1 else ""))
        return s
    if k == "voice":
        V = X.get("voice") or {}; c = V.get("caller") or {}
        return ["Select **Audio off** to turn the sound on for the room; captions always run.",
                f"Play the call: {c.get('name') or 'the caller'} calls the {V.get('agentName') or 'voice agent'}" + (f" ({V.get('channels')})" if V.get("channels") else "") + ".",
                "Show the trace of what the agent checked and the call summary" + (f": {_sent8(V.get('outcome'))}" if V.get("outcome") else ".")]
    return []

def _xp8_say(D, k):
    X = D.get("experiences") or {}; why = (X.get("why") or {}).get(k)
    base = {"console": "This is where the team works the case today. Watch what the agents do before anyone is asked to decide.",
            "copilot": "Start where everyone already is: ask the data a question in plain words.",
            "teams": "Now the same agents, in the channel where the team already works.",
            "website": "Now the customer's side: the same knowledge, on the website, answering from their own records.",
            "voice": "Plenty of people still prefer to call. Here is the same help by voice, on the first call."}[k]
    return (_sent8(why) + " " if why else "") + base

def ig8_coach_html(D, kind="cx"):
    ks = _xp8_list(D)
    if not ks: return ""
    X = D.get("experiences") or {}; lead = X.get("lead") if X.get("lead") in ks else ks[0]
    over = {}
    cards = ""
    for k in ks:
        o = over.get(k) or {}
        steps = o.get("show") or _xp8_steps(D, k)
        extra = ""
        if k == "voice":
            vn = ((X.get("voice") or {}).get("voiceName") or "").strip()
            extra = f'<p class="g8v">The room hears a synthetic preview voice from the browser. The live agent speaks with {_e8(vn) + ", an Azure Speech HD voice," if vn else "an Azure Speech HD voice,"} which sounds far more natural.</p>'
        cards += (f'<div class="g8c x-{k}"><div class="g8ch"><b>{_e8(XP8_NAME[k])}</b>' + ('<span class="g8l">Opens first</span>' if k == lead else "")
                  + f'<span class="g8a">{_e8(XP8_AUD[k])}</span><span class="g8t">about {XP8_MIN[k]} min</span><kbd>{XP8_KEY[k]}</kbd></div>'
                  + f'<dl class="g8d"><dt>Open</dt><dd>Select <b>{_e8(XP8_NAME[k])}</b> at the top of the demo, or press {XP8_KEY[k]}.</dd>'
                  + '<dt>Show</dt><dd><ol>' + "".join(f"<li>{_m8(x)}</li>" for x in steps) + "</ol></dd>"
                  + f'<dt>Say</dt><dd class="g8s">{_m8(o.get("say") or _xp8_say(D, k))}</dd>'
                  + f'<dt>Land it</dt><dd>{_m8(o.get("land") or XP8_LAND[k])}</dd>'
                  + f'<dt>Watch for</dt><dd>{_m8(o.get("watch") or XP8_WATCH[k])}</dd></dl>{extra}</div>')
    order = " \u2192 ".join(XP8_NAME[k] for k in ks)
    head = "Coach each experience" if kind == "cx" else "Coach each experience in the demo"
    lead_txt = (f"The demo has {len(ks)} experiences. A suggested order: {order}. For each one: how to open it, what to show, what to say, the point to land and what to watch for."
                if len(ks) > 1 else "How to open it, what to show, what to say, the point to land and what to watch for.")
    tag = "h3" if kind == "cx" else "h3"
    return f'<{tag} class="g8h">{head}</{tag}><p class="g8lead">{_e8(lead_txt)}</p><div class="g8g">{cards}</div>'

def _ag8(D):
    return (D.get("scenario") or {}).get("agents") or []


def _mono(dm, org, cls=""):
    logo = (dm.get("brand") or {}).get("logo")
    if logo and str(logo).startswith("data:image/"):
        return f'<span class="mono{cls} img"><img src="{E(logo)}" alt=""></span>'
    return f'<span class="mono{cls}">{E((dm.get("brand") or {}).get("initials") or initials(org))}</span>'

def _gwalk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from _gwalk(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _gwalk(v, f"{path}[{i}]")
    elif isinstance(o, str): yield path, o

def build_yourself(D, ags, per, num="8"):
    """Section 8 (num): how the customer's own team builds and deploys this design with the Foundry Agentic Loop plugin and the
    Foundry Dev Pack, with the two prompts the demo builder wrote from these agents (same text as the demo's Agent details)."""
    L = (D.get("iqx") or {}).get("agenticLoop") or {}
    P, K = L.get("prompts") or {}, L.get("links") or {}
    if not (P.get("rapid") or P.get("sdd")):
        return ""
    O = D["scenario"].get("orchestration") or {}
    plug = K.get("plugin", "https://github.com/github/awesome-copilot/tree/main/plugins/foundry-agentic-loop")
    dev = K.get("devPack", "https://devblogs.microsoft.com/foundry/the-foundry-dev-pack-is-here-build-foundry-agents-your-way/")
    built = {"prompt": lambda a: f"A Foundry prompt agent: instructions, the {MDL.get(a['model'], a['model'])} model and its toolbox tools, configured in your Foundry project.",
             "hosted": lambda a: f"A hosted agent: your {fw(a)} code in a container that Foundry runs with its own Microsoft Entra Agent ID, endpoint, scaling and tracing.",
             "copilot-studio": lambda a: "A Copilot Studio agent that a business team builds and owns in Copilot Studio, with a handoff that names its job, what it receives and what it hands off, so it works in the same flow as the Foundry agents."}
    rows = [[f"<b>{E(a['name'])}</b><br><span class=\"mut\">{E(STG[a['stage']])}</span>", E(RTN[a["runtime"]]), E(built.get(a["runtime"], lambda a: "")(a)),
             E(MDL.get(a["model"], a["model"])), E(", ".join(IQN[k] for k in a.get("iq", []))), str(len((a.get("contract") or {}).get("tests") or []))] for a in ags]
    steps = [("Install the plugin", "In the GitHub Copilot app, open **Customize**, then **Plugins**, find **foundry-agentic-loop** and select **Install**. Or, from the Copilot CLI: `copilot plugin install foundry-agentic-loop@awesome-copilot`."),
             ("Get the tools with the Foundry Dev Pack", f"The [Foundry Dev Pack]({dev}) brings the Foundry CLI, the Azure Developer CLI with its Foundry extensions and the Microsoft Foundry skill. The plugin's Start tab helps install anything missing, and Copilot asks before it installs or upgrades anything."),
             ("Open the agentic loop", "Ask Copilot to **open the agentic loop**. The canvas opens with setup, project selection and a gallery of prompt templates."),
             ("Choose how to build", "Pick **Rapid prototyping** to build in an existing Foundry project, or **Spec-driven development** to start from a brief and an Azure subscription (it creates the Foundry project). The table below compares them."),
             ("Paste the prompt for that way", f"Use the prompt below. It names all {len(ags)} agents with their runtime, model, toolboxes, contracts and tests, the {E(O.get('pattern', 'orchestration'))} orchestration and the human decision."),
             ("Review and approve", "Spec-driven development pauses for you to approve the spec and always before `azd up`; Rapid prototyping builds and verifies locally first. Copilot confirms every billable change before making it."),
             ("Test it", "Run the acceptance tests in the prompt: the normal path, missing or conflicting evidence, denied access, prompt injection, and approve, revise and reject. Check the traces and the Foundry evaluations."),
             ("Publish and connect", "Publish the agents to Microsoft Copilot and Teams from Foundry." + (" The business team builds and owns its Copilot Studio agent in Copilot Studio, in the same flow as the Foundry agents." if any(a["runtime"] == "copilot-studio" for a in ags) else "")),
             ("Improve, then clean up", "Ask Copilot to **improve the agentic loop** to learn from each run. When you are done, ask Copilot to tear the environment down; after you approve it runs `azd down --purge`.")]
    modes = [(m.get("t", ""), m.get("start", ""), m.get("result", "")) for m in L.get("modes") or []]
    body = (h3("What you need") + ul(["The GitHub Copilot app (the canvas), or the Copilot CLI", "An Azure subscription where you may create resources; an existing Foundry project for Rapid prototyping",
                                      "The Azure CLI and the Azure Developer CLI with its Foundry extensions (the Foundry Dev Pack installs them)", "Python 3.13, Node.js and Git"])
            + h3("Steps") + '<ol class="steps">' + "".join(f"<li><b>{E(t)}.</b> {md(d_)}</li>" for t, d_ in steps) + "</ol>"
            + h3("Which way to build") + table(["", "Starts with", "What you get"], [[f"<b>{E(t)}</b>", E(s_), E(r_)] for t, s_, r_ in modes])
            + h3("What gets built for each agent") + '<div class="built-agents">' + table(["Agent", "Runtime", "What gets built", "Model", "Context", "Tests"], rows) + "</div>"
            + h3("The prompts, written from this demo's agents")
            + "".join(f'<details class="card loopp"><summary><b>{E(t)} prompt</b> <span class="mut">· {len(P[k].splitlines())} lines</span></summary>'
                      f'<p class="acts"><button type="button" class="btn" data-copy="loop-{k}">Copy the {E(t.lower())} prompt</button><span class="mut">Paste it after you open the agentic loop and choose {E(t.lower())}.</span></p>'
                      f'<pre class="pr loop" id="loop-{k}">{E(P[k])}</pre></details>' for k, t in (("rapid", "Rapid prototyping"), ("sdd", "Spec-driven development")) if P.get(k))
            + h3("Costs and clean up") + f'<p>{E(L.get("costs", ""))}</p><p class="mut">Use synthetic or de-identified data until the owners of each source approve access. The demo is a simulated experience; nothing in it was deployed.</p>'
            + h3("Links") + '<ul class="links">' + "".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener noreferrer">{E(t)}</a></li>' for t, u in (
                ("The Foundry Agentic Loop plugin", plug), ("The Foundry Dev Pack", dev), ("Use the Microsoft Foundry skill", K.get("skill", "")), ("The Agentic Loop workshop", K.get("workshop", "")),
                ("Hosted agents in Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents"),
                ("Publish agents to Microsoft Copilot and Teams", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot")) if u) + "</ul>")
    return sec("build", num, "Follow through", "Build and deploy these agents yourself",
               f"Your team can build this design as working agents in your own Azure subscription with GitHub Copilot and the Foundry Agentic Loop plugin. Copilot follows a prompt written from the {len(ags)} agents in this demo, deploys with your approval and asks before every billable change.", body)


def cx_mail(D):
    """The email composer of the Demo Guide: the learning plan leads and is selected; every other section of the guide waits,
    unselected, under More from this guide."""
    dm = D["meta"]; short = dm.get("customerShort") or dm.get("customer", "")
    focus = [{"id": "learn", "kind": "plan", "t": "Learning plan", "tag": "Leads the email", "subj": f"{short} · {dm.get('useCase', '')} · Learning plan",
              "d": "Microsoft Learn by topic, with the resources you keep selected, then learning paths by role, the Microsoft IQ Series, the certifications and a 90-day plan."}]
    return mail_config(D, "Demo Guide", focus=focus, title="Email the learning plan",
                       lede="The learning plan leads the email. Add other sections of this guide below if you need them. Long emails are copied in full: paste them into the message.")


def build(gpath, dpath, out, check_only=False):
    def _rj(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    # the guide reads the demo exactly as the demo builder fills it (defaults, no release status, no performance figures)
    G = relabel(_rj(gpath)); D = ig8_hist_sub(fill_iqx(relabel(_rj(dpath)), "cx"))
    _es = (D.get("iqx") or {}).get("estate") or {}
    if _es and not _es.get("oneLabel"): _es["oneLabel"] = FABRIC_ONE
    de, dw = validate_demo(D)
    if de:
        for e in de: print("ERROR (demo):", e)
        sys.exit(1)
    errs, warns = validate(G, D)
    ce, cw = guide_copy_findings(G, D); errs += ce; warns += cw
    if (D.get("meta") or {}).get("scenarioFrom") != "example" and (D.get("meta") or {}).get("customer") != "Contoso Health Plans":
        lo = leftover_terms(G, (D.get("meta") or {}).get("customer"))
        if lo: warns.append("guide.json still carries the reference example's names, rewrite these: " + "; ".join(lo))
        aud = str(((G.get("meta") or {}).get("audience") or {}).get("primary") or ""); dsc0 = (D.get("impact") or {}).get("value", {}).get("defaultScenario", "expected")
        fin = bool(re.search(r"(?i)\b(cfo|chief financial|financ|controller|treasur)", aud))
        if dsc0 == "conservative" and not fin: warns.append(f"impact.value.defaultScenario is conservative, but the primary audience ({aud or 'not set'}) is not a finance leader: open on expected (SKILL.md, value rule 3)")
        if dsc0 != "conservative" and fin: warns.append(f"the primary audience ({aud}) is a finance leader: open the estimate on conservative (impact.value.defaultScenario)")
        org = str((D.get("meta") or {}).get("customer") or ""); short = str((D.get("meta") or {}).get("customerShort") or org)
        if (G.get("meta") or {}).get("research", "public") != "fictional" and org:
            pat = re.compile("(" + "|".join(re.escape(n) for n in {org, short} if n) + r")[^.]{0,40}\bfictional\b", re.I)
            called = [p for p, s in _gwalk(G) if pat.search(s)]
            if called: warns.append(f"the guide calls {org} fictional, but it is a real organization researched in public; rewrite: " + ", ".join(called[:4]))
    for w in warns: print("WARN:", w)
    if errs:
        for e in errs: print("ERROR:", e)
        sys.exit(1)
    if check_only: print("checked", gpath, "- no errors"); return
    M, Bg, P, S, Af, Br = G["meta"], G["background"], (G.get("prepare") or {}), G["script"], G["after"], G["brief"]
    dm = D["meta"]; sn = D["scenario"]; ags = sn["agents"]; agd = {a["id"]: a for a in ags}; per = dm.get("persona") or {}
    org = dm["customer"]; short_org = dm.get("customerShort") or org; PN = dm.get("platformName") or "Microsoft IQ"
    V = D["impact"]["value"]; BA = D["impact"]["beforeAfter"]; dsc = V.get("defaultScenario", "expected")
    val = {k: value_of(D, k) for k in SCENARIOS}; r0 = val[dsc]; tb, ta = lane_totals(BA["today"]), lane_totals(BA["agents"])
    rng = f"{money(val['conservative']['annual'])} to {money(val['stretch']['annual'])}"
    used = [k for k in ("work", "fabric", "foundry", "web") if any(f["iq"] == k for a in ags for f in a["findings"])]
    tbs = D["architecture"]["toolboxes"]; tbn = {t["id"]: t["name"] for t in tbs}
    hitl = sn["hitl"]; approve = [o for o in hitl["options"] if o["id"] == "approve"][0]
    aud = M["audience"]; aud_all = [aud["primary"]] + list(aud.get("secondary", []))
    hosted = [a for a in ags if a["runtime"] == "hosted"]; cs = [a for a in ags if a["runtime"] == "copilot-studio"]
    words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"]; nw = lambda n: words[n] if n < len(words) else str(n)
    avatars = "".join(f'<span class="av" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}" title="{E(a["name"])}">{E(initials(a["name"]))}</span>' for a in ags)
    # section numbers: one sequence for the nav, the section headers and every "Section N" in the text (8 only when the build prompts exist)
    order = ["background", "value", "before-after", "built", "architecture", "script", "after"] + (["build"] if _has_build(D) else []) + ["real", "learn"]
    SN = {k: str(i + 1) for i, k in enumerate(order)}; SN.update(glossary="A", sources="B")
    # ---------------- cover: a short title; a long use case moves under it
    uc = str(dm.get("useCase") or ""); cv_title = (G.get("cover") or {}).get("title") or (uc if len(uc) <= 72 else (dm.get("appName") or uc))
    cv_sub = f'<p class="cvuc">{E(uc)}</p>' if cv_title != uc and uc else ""
    cv_long = ' class="long"' if len(cv_title) > 60 else ''  # outside the f-string: Python before 3.12 cannot reuse its quote inside
    cover = (f'<section id="cover" class="cover"><div class="cv"><div class="cvb">{_mono(dm, org)}<div><b>{E(org)}</b><span>{E(M.get("industry", ""))}</span></div>'
             f'<span class="sim">Simulated experience · illustrative data</span></div><p class="eye lt2">Demo Guide</p><h1{cv_long}>{E(cv_title)}</h1>{cv_sub}<p class="promise">{md(G["cover"]["promise"])}</p>'
             f'<div class="chips"><span>Audience: {E(", ".join(aud_all))}</span><span>Length: {M["minutes"]:g} minutes</span><span>Prepared {E(M["date"])}</span></div>'
             f'<a class="btn white" href="{E(M["demoFile"])}">Open the demo</a></div>'
             f'<div class="glance"><div><p class="eye">The problem</p><p>{md((Bg["problem"].get("short") or Bg["problem"]["quote"]))}</p></div>'
             f'<div><p class="eye">The agents</p><p class="avs">{avatars}</p><p>{nw(len(ags)).capitalize()} agents grounded in {E(PN)}: ' + (f'{nw(len(ags) - len(cs))} built in Microsoft Foundry and {nw(len(cs))} in Copilot Studio, built and owned by a business team' if cs else 'built in Microsoft Foundry') + '.</p></div>'
             f'<div><p class="eye">The human decision</p><p><b>{E(per.get("name", ""))}</b>, {E(per.get("role", ""))}, approves, revises or rejects. Nothing changes before that.</p></div>'
             f'<div><p class="eye">The value</p><p class="big"><span data-out="range">{rng}</span></p><p>per year · {dsc.capitalize()} <b data-out="cover">{money(val[dsc]["annual"])}</b></p><span class="src as">Illustrative estimate</span></div></div></section>')

    # ---------------- 1 background
    why = "".join(f'<li><span>{md(w["text"])}</span>' + (f'<span class="src pub">Public source: <a href="{E(w["cite"]["url"])}" target="_blank" rel="noopener noreferrer">{E(w["cite"].get("title") or w["cite"]["url"])}</a>, retrieved {E(w["cite"]["retrieved"])}</span>' if w.get("source") == "public" else src_chip(w.get("source", "assumption"))) + "</li>" for w in Bg.get("whyNow", []))
    cast = "".join(f'<div class="card ag2" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}"><span class="av" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}">{E(initials(a["name"]))}</span><div><b>{E(a["name"])}</b><p>{E(a["role"])}</p><p class="mut">{E(STG[a["stage"]])} · {E(RTN[a["runtime"]])} · {E(MDL.get(a["model"], a["model"]))} model</p><p>{"".join(chip(k) for k in a.get("iq", []))}</p></div></div>' for a in ags)
    cast += f'<div class="card hu2"><span class="av hu">{PERSON}</span><div><b>{E(per.get("name", ""))}</b><p>{E(per.get("role", ""))}</p><p class="mut">The human decision-maker (fictional). Approves, revises or rejects the recommendation.</p></div></div>'
    ctx = "".join(f'<div class="card ctx" style="--c:{IQC[k]}"><p class="eye" style="color:inherit">{E(IQT[k])}</p><b>{IQN[k]}</b><p>{md(Bg["context"][k])}</p><p class="mut">{E(" · ".join((D["architecture"].get("iqSources") or {}).get(k, [])))}</p></div>' for k in used)
    lead_iq = Bg.get("leadIQ") or {}
    s1 = sec("background", SN["background"], "Understand", "Background: the story behind the demo", "What the audience is living with today, why it matters now and what the demo shows. Read this first, and share it with anyone who presents with you.",
        h3("Executive summary") + '<ol class="exec">' + "".join(f"<li>{md(x)}</li>" for x in Bg.get("summary", [])) + "</ol>"
        + h3("The situation") + f'<p>{md(Bg["situation"])}</p>'
        + h3("The problem") + (f'<blockquote>{md(Bg["problem"]["quote"])}</blockquote>' if Bg["problem"].get("said") else f'<p class="stmt">{md(Bg["problem"]["quote"])}</p>') + f'<div class="two"><div><p class="eye">Who feels it</p>{ul(Bg["problem"].get("feels", []))}</div><div><p class="eye">What it costs today</p><p>{md(Bg["problem"].get("costs", ""))}</p></div></div>'
        + (h3("Why now") + f'<ul class="why">{why}</ul>' if why else "") + ig_proof_html()
        + h3("The idea") + f'<p>{md(Bg["idea"])}</p>' + (f'<p class="note2"><b>{IQN.get(lead_iq.get("iq"), "")} leads this story.</b> {md(lead_iq.get("why", ""))}</p>' if lead_iq.get("iq") in IQN else "")
        + (h3("Use cases considered") + table(["Use case", "What it rests on", ""], [[f"<b>{E(o['name'])}</b><br>{md(o.get('why', ''))}", md(o.get("evidence", "")), "<b>Built</b>" if o.get("chosen") else "Not chosen"] for o in Bg["options"]]) if Bg.get("options") else "")
        + h3("The cast") + f'<div class="grid2">{cast}</div>'
        + h3(f"The {nw(len(used))} kinds of context in this scenario") + f'<div class="grid2">{ctx}</div>'
        + h3("What this demo is and is not") + f'<div class="two"><div class="card"><b>It is</b><p>{md(Bg.get("is") or "A simulated experience with synthetic data, shaped like this process. It opens from a local file and makes no live connections.")}</p></div><div class="card"><b>It is not</b><p>{md(Bg.get("isNot") or "A product, a deployment or a commitment. No agent, identity or integration was created, and no real data was used.")}</p></div></div>'
        + (h3("What a pilot would need to prove") + ul(Bg.get("pilotProves", [])) if Bg.get("pilotProves") else ""))

    # ---------------- 2 value and ROI
    inp = V["inputs"]; order = ["volumePerMonth", "minutesPerItem", "loadedRatePerHour", "errorRate", "costPerError", "investment"]
    def in_row(k):
        x = inp.get(k) or {}; pct = k == "errorRate"; v = x.get("value")
        shown = "" if v is None else (f"{v * 100:g}" if pct else f"{v:g}")
        extra = ' placeholder="Add your estimate"' if k == "investment" else ""
        pattr = ' data-pct="1"' if pct else ""
        return (f'<tr><th scope="row"><label for="in-{k}">{E(x.get("label") or ("Estimated first-year investment" if k == "investment" else k))}</label></th>'
                f'<td><input class="ni" type="number" id="in-{k}" data-in="{k}"{pattr} value="{shown}" step="any" min="0"{extra}></td>'
                f'<td>{E("%" if pct else x.get("unit", ""))}</td><td>{src_chip(x.get("source", "not-provided" if k == "investment" else "assumption"))}'
                + (f'<br><span class="cite">{"Sized from a public figure: " if x.get("source") == "assumption" else ""}<a href="{E(x["cite"]["url"])}" target="_blank" rel="noopener noreferrer">{E(x["cite"].get("title") or "Source")}</a>, retrieved {E(x["cite"].get("retrieved", ""))}</span>' if (x.get("cite") or {}).get("url") else "")
                + f'</td><td class="mut">{E(x.get("note", ""))}</td></tr>')
    rows = "".join(in_row(k) for k in order) + (f'<tr><th scope="row"><label for="in-php">Productive hours per person per year</label></th><td><input class="ni" type="number" id="in-php" data-in="productiveHoursPerPerson" value="{float(V.get("productiveHoursPerPerson") or 1800):g}" step="any" min="1"></td><td>hours</td><td>{src_chip("assumption")}</td><td class="mut">Used for capacity only</td></tr>')
    rates = "".join(f'<tr><th scope="row">{lab}</th>' + "".join(f'<td><input class="ni sm" type="number" data-rate="{k}.{r}" value="{V["scenarios"][k][r] * 100:g}" min="0" max="100" step="1" aria-label="{lab}, {k}"> %</td>' for k in SCENARIOS) + "</tr>"
                    for r, lab in (("timeReduction", "Hands-on time reduction"), ("adoption", "Adoption"), ("errorReduction", "Reduction in costly outcomes")))
    LL = V.get("leverLabels") or {}; outcome = V.get("outcomeLabel") or "costly outcomes"
    levers = (f'<div class="card"><p class="eye">Time</p><b>{E(LL.get("time") or "Time returned")}</b><p class="big2"><span data-out="timeValue">{money(r0["timeValue"])}</span> <small>per year</small></p></div>'
              f'<div class="card"><p class="eye">Quality</p><b>{E(LL.get("quality") or "Fewer costly outcomes")}</b><p class="big2"><span data-out="qualityValue">{money(r0["qualityValue"])}</span> <small>per year</small></p></div>'
              + "".join(f'<div class="card"><p class="eye">Described, not valued</p><b>{E(l["label"])}</b><p>{md(l["text"])}</p></div>' for l in V.get("levers", []) if l.get("text")))
    kp = table(["Measure", "Baseline method", "Target", "Owner", "Cadence"], [[f"<b>{E(k['name'])}</b>", E(k.get("baseline", "")), E(k.get("target", "")), E(k.get("owner", "")), E(k.get("cadence", ""))] for k in V.get("kpis", [])])
    s2 = sec("value", SN["value"], "Understand", "Value and ROI", ("The value case uses the numbers you shared, plus clearly labeled assumptions." if any((x or {}).get("source") == "you-told-us" for x in inp.values()) else "No baseline numbers were shared, so the value case uses clearly labeled assumptions. Replace them with your numbers.") + " Every result is computed on this page, so change any input and watch the numbers move. The Impact view in the demo starts from the same model.",
        h3("Value levers") + f'<div class="grid2">{levers}</div>'
        + h3("Assumptions") + f'<div class="tw"><table class="t calc"><thead><tr><th>Input</th><th>Value</th><th>Unit</th><th>Source</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table></div>'
        + f'<p class="eye mt">Scenario rates</p><div class="tw"><table class="t calc"><thead><tr><th>Rate</th><th>Conservative</th><th>Expected</th><th>Stretch</th></tr></thead><tbody>{rates}</tbody></table></div>'
        + '<p class="acts"><button type="button" class="btn" id="reset">Reset to defaults</button><button type="button" class="btn" data-copy="assume-text">Copy assumptions</button></p><div id="assume-text" class="hide"></div>'
        + h3("Results") + f'<div class="card res"><div class="seg" role="group" aria-label="Scenario">' + "".join(f'<button type="button" data-scn="{k}" class="{"on" if k == dsc else ""}" aria-pressed="{"true" if k == dsc else "false"}">{k.capitalize()}</button>' for k in SCENARIOS)
        + f'</div><p class="eye">Estimated annual value · <span data-out="scenario">{dsc.capitalize()}</span></p><p class="huge" data-out="annual">{money(r0["annual"])}</p><p>Range across scenarios: <b data-out="range">{rng}</b> per year</p>'
        + f'<div class="tiles"><div><b data-out="hours">{int(half_up(r0["hours"] / 10)) * 10:,}</b><span>hours returned per year</span></div><div><b data-out="capacity">{half_up(r0["capacity"], 1):g}</b><span>people-equivalents of time, redirected to higher-value work</span></div><div><b data-out="avoided">{int(half_up(r0["avoided"])):,}</b><span>{E(outcome)} avoided per year</span></div><div><b data-out="payback">Shown when you add a first-year investment</b><span>payback</span></div></div></div>'
        + h3("How it is calculated") + table(["Measure", "How it is calculated", "Result"], [
            ["<b>Cases per year</b>", f"{E(inp['volumePerMonth']['label'])} times 12.", f'<span data-out="perYear">{int(half_up(r0["hours"] and V["inputs"]["volumePerMonth"]["value"] * 12)):,}</span>'],
            ["<b>Hours returned</b>", "Cases per year times hands-on minutes per case, divided by 60, times the time reduction, times adoption.", f'<span data-out="hours">{int(half_up(r0["hours"] / 10)) * 10:,}</span>'],
            ["<b>Time value</b>", "Hours returned times the loaded cost per hour.", f'<span data-out="timeValue">{money(r0["timeValue"])}</span>'],
            ["<b>Costly outcomes avoided</b>", "Cases per year times the share that ends in the costly outcome, times the reduction, times adoption.", f'<span data-out="avoided">{int(half_up(r0["avoided"])):,}</span>'],
            ["<b>Quality value</b>", "Costly outcomes avoided times the average cost of one.", f'<span data-out="qualityValue">{money(r0["qualityValue"])}</span>'],
            ["<b>Annual value</b>", "Time value plus quality value. Other levers are described, not valued.", f'<b data-out="annual">{money(r0["annual"])}</b>'],
            ["<b>Capacity</b>", "Hours returned divided by productive hours per person per year. Read it as time redirected to higher-value work, not as headcount.", f'<span data-out="capacity">{half_up(r0["capacity"], 1):g}</span>'],
            ["<b>Payback</b>", "The first-year investment divided by one month of annual value. Shown only when you add an investment.", '<span data-out="payback">Shown when you add a first-year investment</span>']])
        + h3("What moves the number") + '<p>Each input is moved 20% lower and 20% higher in the selected scenario, then ranked by its effect on annual value.</p><div class="card" id="tornado"></div>'
        + h3("How to measure it in a pilot") + kp + '<p class="est">Illustrative estimate based on the assumptions above. Replace them with your numbers.</p>')

    # ---------------- 3 before and after
    def pct(b, a): return f"{int(half_up((1 - a / b) * 100))}% less" if b > 0 else ""
    def fewer(b, a): return f"{b - a} fewer" if b > a else "No change"
    def delta(l, b, a, n): return f'<div><p class="eye">{E(l)}</p><p class="was">{E(b)}</p><p class="now">{E(a)}</p><p class="gain">{E(n)}</p></div>'
    G4 = sn.get("guardrail") or {}
    s3 = sec("before-after", SN["before-after"], "Understand", "Before and after with agents", "The same work, step by step, today and with agents. The agent steps use the exact names and order from the demo, and the human decision is the checkpoint the demo pauses on.",
        f'<div class="card wide"><b>{E(BA.get("title") or "The same work, today and with agents")}</b>{lanes_html(D)}</div>'
        + h3("The difference at a glance") + '<div class="deltas">' + delta("Elapsed time", dur(tb["elapsed"]), dur(ta["elapsed"]), pct(tb["elapsed"], ta["elapsed"])) + delta("Hands-on time", dur(tb["hands"]), dur(ta["hands"]), pct(tb["hands"], ta["hands"]))
        + delta("Handoffs between people", tb["handoffs"], ta["handoffs"], fewer(tb["handoffs"], ta["handoffs"])) + delta("Systems a person touches", tb["systems"], ta["systems"], fewer(tb["systems"], ta["systems"])) + "</div>"
        + (h3("What changes for people") + '<div class="ft">' + "".join(f'<div><b>{E(c["role"])}</b><p><span class="eye bad">From</span>{E(c["from"])}</p><p><span class="eye good">To</span>{E(c["to"])}</p></div>' for c in BA.get("changes", [])) + "</div>" if BA.get("changes") else "")
        + (h3("What stays human") + ul(BA.get("staysHuman", [])) if BA.get("staysHuman") else "")
        + h3("Guardrails") + '<div class="grid2"><div class="card"><b>Permissions</b><p>Agents use only the data, documents and conversations the person asking can already reach.</p></div><div class="card"><b>Citations</b><p>Every finding links to the record, passage, message or public source it came from.</p></div>'
        + f'<div class="card"><b>Human approval</b><p>Nothing changes until {E(first_name(per.get("name")) or "the decision-maker")} selects {E(approve["label"])}.</p></div><div class="card"><b>Audit trail</b><p>Each run, decision and revision is recorded with who decided and when.</p></div></div>')

    # ---------------- 4 how it is built and governed
    AR = D["architecture"]; F = D["fabricIQ"]; Q = D["foundryIQ"]; O = D["optimizer"]; M3 = D.get("m365") or {}; W = D["workflow"]
    over = {t["id"]: t for t in AR.get("trust", [])}
    acts = [x["name"] for t in tbs for x in t["tools"] if x.get("approval")]
    agent_rows = [[f'<b>{E(a["name"])}</b><br><span class="mut">{E(a["role"])}</span>', E(STG[a["stage"]]), f'<b>{E(RTN[a["runtime"]])}</b><br><span class="mut">{E(a.get("runtimeWhy", ""))}</span>',
                   f'<b>{E(fw(a))}</b><br><span class="mut">{E(a.get("frameworkWhy", ""))}</span>', f'<b>{E(MDL.get(a["model"], a["model"]))}</b><br><span class="mut">{E(a.get("modelWhy", ""))}</span>',
                   E(", ".join(tbn.get(t, t) for t in a.get("toolboxes", []))), "".join(chip(k) for k in a.get("iq", []))] for a in ags]
    def kind(x): return IQN[x["iq"]] if x.get("iq") in IQN else ("Action tool" if x.get("kind") == "action" else "Shared tool")
    tb_html = "".join(f'<div class="card"><b>{E(t["name"])}</b><p class="mut">{E(t.get("scope", ""))}</p>' + table(["Tool", "Kind", "What it does here", "Needs approval"],
              [[f'<b>{E(x["name"])}</b>', E(kind(x)), E(x.get("desc", "")), "<b>Yes.</b> A person approves first." if x.get("approval") else "No. It only reads."] for x in t["tools"]]) + "</div>" for t in tbs)
    trust_rows = [[f"<b>{E(t[1])}</b>", E(t[2]) + (f'<br><span class="here">In this scenario: {E(over[t[0]]["here"])}</span>' if (over.get(t[0]) or {}).get("here") else ""), ul((over.get(t[0]) or {}).get("items") or t[3]), E(t[4])] for t in TRUST]
    KS = {"sharepoint": ("SharePoint", "Indexed or remote"), "onelake": ("OneLake", "Indexed"), "blob": ("Azure Blob Storage", "Indexed"), "search": ("Search index", "Indexed"), "web": ("Web", "Remote"),
          "work": ("Work IQ", "Remote"), "fabric-agent": ("Fabric data agent", "Remote"), "ontology": ("Fabric IQ ontology", "Remote"), "mcp": ("MCP server", "Remote")}
    ent = {e["id"]: e["label"] for e in F["ontology"]["entities"]}
    models_l = ["**" + m["name"] + "**: " + m.get("note", "") for m in F["models"]]
    metrics_l = [m["entity"] + ": " + m["name"] for m in F["metrics"]]
    bind_l = [b["entity"] + ", from " + b["source"] + " (" + b["mode"] + ")" for b in F["bindings"]]
    rules_l = ["**" + x.get("kind", "Rule") + "**: " + x["text"] for x in F.get("rules", []) + F.get("security", [])]
    fab = (f'<div class="card"><p class="eye">Semantic models it is generated from</p>{ul(models_l)}'
           f'<p class="eye mt">The ontology: {E(F["ontology"]["name"])}</p><p class="chipsrow">' + "".join(f'<span class="ch fab">{E(e["label"])}</span>' for e in F["ontology"]["entities"]) + "</p>"
           + ul([f"{ent.get(r['from'], r['from'])} **{r['label']}** {ent.get(r['to'], r['to'])}" for r in F["ontology"]["relations"]], "cols")
           + f'<div class="two"><div><p class="eye">Metrics from the semantic models</p>{ul(metrics_l)}</div><div><p class="eye">Organized in OneLake: {E((F.get("onelake") or {}).get("name", ""))}</p>{ul(bind_l)}</div></div>'
           + f'<p class="eye mt">Guardrails on the data</p>{ul(rules_l)}'
           + f'<p class="eye mt">One question, in business terms</p><p><b>{E(F["query"]["ask"])}</b></p><ol>' + "".join(f'<li><b>{E(s_["title"])}</b> {E(s_["caption"])}</li>' for s_ in F["query"]["steps"]) + f'</ol><p class="note2">{md(F["query"].get("answer", ""))}</p></div>')
    ask = Q.get("ask") or {}; cmp_ = Q["compare"]
    fiq = (f'<div class="card"><p class="eye">Knowledge base</p><p><b>{E(Q["kb"]["name"])}</b>, shared by {E(", ".join(agd[a]["name"] for a in Q["kb"].get("sharedBy", []) if a in agd))}.</p>'
           f'<p class="eye mt">The question, from {E(ask.get("name") or per.get("name", ""))}</p><p><b>{E(ask["question"])}</b></p>'
           + table(["#", "Knowledge source", "How it is read", "Focused search", "What came back"], [[str(i + 1), f'<b>{E(x.get("name") or KS[x["kind"]][0])}</b>', E((x.get("mode") or KS[x["kind"]][1]) + ", as the person asking"), E(x["subquery"]), E(x["result"]) + f'<br><span class="mut">{E(x["cite"])}</span>'] for i, x in enumerate(Q["sources"])])
           + f'<p class="eye mt">The answer, with a citation for every claim</p><p>{md(Q["answer"])}</p>'
           + f'<p class="eye mt">The same question from {E(Q["caller"]["as"])}</p><p>{md(Q["caller"]["answer"])}</p><p class="mut">Trimmed because: {E(Q["caller"]["trimmed"])}.</p>'
           + f'<p class="eye mt">Versus traditional RAG</p><p>Question: <b>{E(cmp_["question"])}</b></p><div class="two"><div class="card soft"><b>Traditional RAG (a common pattern, not a product)</b><p class="mut">Documents are copied into one index, permissions are lost and everyone gets the same uncited answer.</p><p>{md(cmp_["rag"])}</p><p class="mut">Both {E(cmp_["a"]["name"])} and {E(cmp_["b"].get("ref") or cmp_["b"]["name"])} see this, including the {E(no_article(cmp_["restricted"]))}.</p></div>'
           + f'<div class="card soft"><b>Foundry IQ</b><p class="mut">Plans the question, searches every source as the person asking and cites each claim.</p><p><span class="eye">{E(cmp_["a"]["name"])}</span><br>{md(cmp_["full"])}</p><p><span class="eye">{E(cmp_["b"]["name"])}</span><br>{md(cmp_["trimmed"])}</p></div></div></div>')
    oa = agd[O["agentId"]]; res = O.get("result") or {}
    opt = (f'<div class="card"><p>For <b>{E(oa["name"])}</b>: {E(str(O["dataset"]["cases"]))} test cases from {E(O["dataset"]["from"])}, scored by {E(", ".join(O["evaluators"]))}.</p>'
           + table(["Candidate", "What changed", "Model", "Quality score", "Relative cost per 1,000 runs", ""], [[f'<b>{E(c["name"])}</b>', E(c.get("change", "")), E(MDL.get(c.get("model"), c.get("model", ""))), f'{c["score"]:g}', f'{c["cost"]:g} units', "<b>Promoted</b>" if c.get("winner") else ""] for c in O["candidates"]])
           + (f'<p class="note2">Quality {res["scoreFrom"]:g} to {res["scoreTo"]:g}, relative cost per 1,000 runs {res["costFrom"]:g} to {res["costTo"]:g} units. {E(res.get("note", ""))}</p>' if res.get("scoreFrom") is not None else "")
           + '<p class="mut">Simulated optimization run with illustrative values. Cost is shown in relative units for comparing candidates, not as a price. A pilot would run it on your own test cases.</p></div>')
    strip = lambda t: re.sub(r"\s*\[\[[A-Za-z0-9_-]+\]\]", "", t or "")
    turns = "".join(f'<li><b>{E(t["user"])}</b><br><b>{E(M3.get("agentName", ""))}</b> <span>{md(strip(t.get("lead", "")))}</span><br><span class="mut">' + ((lambda at: ("Agents and tools: " + E(at)) if at else ("Worked in Copilot Cowork" if t.get("kind") == "cowork" else "Answered by Microsoft Copilot"))("; ".join(f'{agd[s_["agent"]]["name"]} with {s_.get("tool", "")}' for s_ in t.get("steps", []) if s_.get("agent") in agd))) + (". Shows a chart from Fabric IQ" if t.get("visual") else "") + (f'. Drafts a message that is sent only when {E(first_name(per.get("name")))} selects {E(t["card"].get("primary", "Post"))}' if t.get("card") else "") + f'. {len(t.get("cites", []))} sources.</span></li>' for t in M3.get("turns", []))
    if M3.get("turns") and M3["turns"][0].get("kind") == "data":
        _t0 = M3["turns"][0]; _P = _t0.get("pbi") or {}
        _li0 = (f'<li><b>{E(_t0["user"])}</b><br><b>Microsoft Copilot</b> <span>{md(strip(_t0.get("lead", "")))}</span><br><span class="mut">Answered by Copilot, with no agent, from the '
                f'{E(_P.get("model", ""))} semantic model behind the {E(_P.get("report", ""))} report, with the person\'s own access (row-level and object-level security) and the '
                f'{E(_P.get("label", ""))} sensitivity label, then reconciled with Work IQ. {len(_t0.get("cites", []))} sources.</span></li>')
        turns = _li0 + turns[turns.index("</li>") + 5:]
    n_web = len([x for x in D["sources"] if x.get("iq") == "web"])
    _np = len(ags) - len(hosted) - len(cs)
    _rt = ([f"{nw(_np)} prompt agent{'s' if _np != 1 else ''}"] if _np else []) + ([f"{nw(len(hosted))} hosted ({', '.join(a['name'] for a in hosted)})"] if hosted else [])
    _rt = (", ".join(_rt[:-1]) + " and " + _rt[-1]) if len(_rt) > 1 else (_rt[0] if _rt else "")
    _rt += " in Microsoft Foundry Agent Service" + (f", plus {nw(len(cs))} Copilot Studio agent{'s' if len(cs) != 1 else ''} ({', '.join(a['name'] for a in cs)}) in Copilot Studio" if cs else "")
    pilot = [["The agents", f"{nw(len(ags)).capitalize()} scripted agents with fixed findings.", _rt[0].upper() + _rt[1:] + "; every agent's instructions are tested on real cases."],
             ["The toolboxes", "No live tool calls.", f"{' and '.join(t['name'] for t in tbs)}, each with its tools set up once and reused by every agent."],
             ["Fabric IQ", "An illustrative ontology.", f"Generate the ontology from {', '.join(m['name'] for m in F['models'])}, then review the names, keys and rules with the people who own those models."],
             ["Foundry IQ", "A scripted retrieval.", f"Create the knowledge base {Q['kb']['name']} over its sources and confirm who may see what in each one."],
             ["Work IQ" + (" and Web IQ" if "web" in used else ""), "Synthetic conversations" + ((" and " + nw(n_web) + (" public page." if n_web == 1 else " public pages.")) if "web" in used else "."), "Work context read as the signed-in person" + (", and public grounding for the outside signal." if "web" in used else ".")],
             ["Identities and access", "No sign-in. One fictional decision-maker.", "A Microsoft Entra Agent ID for each agent, least-privilege access for each tool and delegated access for work content."],
             ["Guardrails", "One scripted safety check.", "Guardrails on prompts, tool calls, tool responses and answers, tested with your own hidden-instruction cases."],
             ["Evaluation and optimization", "A simulated optimization run.", f"A test set from real cases, evaluators for {', '.join(O['evaluators'][:3]).lower()}, and an optimizer run before the agents scale."],
             ["Microsoft Copilot", "A simulated Copilot screen.", f"Publish {M3.get('agentName') or 'the agents'} to " + ("Microsoft Copilot and Teams" if xp_on(D, "copilot") else "the channels in this demo") + " for the pilot group."],
             ["The approval step", "Buttons that change the screen only.", f"Approval required on {', '.join(acts) if acts else 'every action tool'}, with the {per.get('role', 'decision-maker')} as approver and an audit entry for every decision."]]
    s4 = sec("built", SN["built"], "Understand", "How it is built and governed", "How this would run for a pilot, in plain words first and in detail after. Share this section with your technology, data and security leads. It is a conceptual view of a simulated experience: nothing here was deployed.",
        '<div class="grid3"><div class="card"><b>The idea</b><p>Most agents fall short because they lack context, not because the model is weak. Microsoft IQ gives Copilot and every agent a shared, current understanding of the organization: how your people work (Work IQ), how your business runs (Fabric IQ), what your organization knows (Foundry IQ) and what is happening in the world (Web IQ).</p></div>'
        + f'<div class="card"><b>What this demo proves</b><p>{nw(len(ags)).capitalize()} agents, each grounded in the context it needs, take {E(sn["recordId"])} from the first signal to a cited recommendation in minutes. {E(per.get("name", "A person"))} still makes the call, and nothing changes before that.</p></div>'
        + '<div class="card"><b>Why it is built this way</b><p>Agents are built once in Microsoft Foundry and used where people work. Each one reaches context only through a governed toolbox, runs on the model that fits its job, is measured and improved before it scales, and is governed like any other identity.</p></div></div>'
        + ig_new_html(D) + h3("The picture, layer by layer") + f'<div class="layer"><p class="eye">Where people work</p><p class="chipsrow">' + "".join(f'<span class="ch">{E(c)}</span>' for c in AR["channels"]) + '</p></div>'
        + '<div class="layer"><p class="eye">Agents · Microsoft Foundry Agent Service</p>' + table(["Agent", "Step", "How it runs, and why", "Framework or harness", "Model, and why", "Toolboxes", "Context"], agent_rows, "sm") + '<p class="mut">Each agent uses the model that fits its job. Changing a model or a framework keeps the identity, the toolboxes, the context and the governance.</p></div>'
        + f'<div class="layer"><p class="eye">Context · Foundry Toolboxes that hold the IQs</p><div class="stack">{tb_html}</div><div class="grid2 mt">' + "".join(f'<div class="card ctx" style="--c:{IQC[k]}"><b>{IQN[k]}</b><p class="mut">{E(IQT[k])}</p><p>{E(" · ".join((AR.get("iqSources") or {}).get(k, [])))}</p></div>' for k in used) + '</div></div>'
        + '<div class="layer"><p class="eye">Foundation · four trust controls around every step</p>' + table(["Control", "What it promises", "Microsoft capabilities involved", "Team that usually owns it"], trust_rows) + '<p class="chipsrow mt">' + "".join(f'<span class="ch">{E(x)}</span>' for x in AR.get("foundation", [])) + '</p></div>'
        + '<div class="layer a365"><p class="eye">Microsoft Agent 365 · alongside</p><p>One place to observe, govern and secure every agent.</p>' + ul(AR.get("agent365", [])) + '</div>'
        + h3("How a request flows") + '<ol class="flow">' + "".join(f'<li><b>{E(x["title"])}</b><span>{E(x["caption"])}</span></li>' for x in AR["steps"]) + '</ol>'
        + h3("How the agents work together") + '<ol class="flow">' + "".join(f'<li><b>{E(x["title"])}</b><span>{E(x["caption"])}</span></li>' for x in W["steps"]) + '</ol>'
        + h3("Fabric IQ: from the semantic models you trust to meaning every agent can use") + fab
        + h3("Foundry IQ: from traditional RAG to knowledge your agents can trust") + '<p>The same question three ways: one vector index, an agent wiring every source itself, and one Foundry IQ knowledge base that plans, retrieves as the caller and cites. The demo replays this step by step in How it works.</p>' + foundry_evolution(D) + fiq
        + h3("How the query is built: three questions from this scenario") + '<p>Each question goes to the same knowledge base. Open a request to see what the scenario sets; the highlighted values are the customizations.</p>' + query_examples(D)
        + h3("Agent Optimizer: better and cheaper, measured") + opt
        + h3("Agent details: runtimes and developer tools") + runtimes(D)
        + (h3("Where people use it: Microsoft Copilot") + value_today(D) if xp_on(D, "copilot") else "") + (f'<div class="card"><p>{E(M3.get("caption", ""))}</p><ol class="flow">{turns}</ol><p class="mut">Every answer shows its thinking (which agent did what, through which toolbox and IQ tool) and its sources. Simulated Copilot experience.</p></div>' if xp_on(D, "copilot") else "")
        + h3("The guardrail moment, explained") + f'<div class="grid3"><div class="card"><p class="eye">What the audience saw</p><p><b>{E(G4.get("title", ""))}</b></p><p>{E(G4.get("text", ""))}</p></div><div class="card"><p class="eye">Which control acted</p><p><b>Safety and threat protection.</b> A guardrail checked what a tool returned before the agent could act on it.</p><p class="mut">{E(G4.get("tech", ""))}</p></div><div class="card"><p class="eye">Why it matters</p><p>Agents read content that people outside the organization can write: emails, documents and web pages. An instruction hidden there is an indirect prompt attack. Because the check runs before the agent acts, the run continues on verified facts and a person stays in charge.</p></div></div>'
        + h3("From demo to pilot") + table(["Area", "In the demo today", "A pilot would set up"], [[f"<b>{E(a)}</b>", E(b), E(c)] for a, b, c in pilot]))

    # ---------------- 5 prepare for the session
    layout_name = {"table": "work queue", "board": "case board", "tiles": "status tiles"}[dm.get("layout", "table")]
    hero = [r for r in D["records"] if r["id"] == sn["recordId"]][0]
    plan = [("Session goal", aud["goal"]), ("Decision you will ask for", S["close"]["ask"]), ("Length", f"{M['minutes']:g} minutes. A {sum(x['minutes'] for x in S['scenes'] if x.get('short')):g} minute path is in Section {SN['script']}."), ("Audience", ", ".join(aud_all)),
            ("Demo experience", f"{dm['appName']}: a {layout_name} opens first, then the agents, the decision, the impact, how it works and Microsoft Copilot."),
            ("Record used in the script", f"{sn['recordId']}: {(hero.get('profile') or {}).get('title', '')}"), ("Decision-maker in the story", f"{per.get('name', '')}, {per.get('role', '')} (fictional)")] + [(x["label"], x["value"]) for x in P.get("plan", [])]
    room = table(["Audience", "Cares about", "Emphasize", "Compress", "Likely question, and the line that answers it"], [[f"<b>{E(x['who'])}</b>", E(x.get("cares", "")), E(x.get("emphasize", "")), E(x.get("compress", "")), f"<b>{E(x.get('question', ''))}</b><br>{E(x.get('answer', ''))}"] for x in P.get("room", [])])
    groups = []
    for q in P.get("questions", []):
        if q.get("group", "Questions") not in groups: groups.append(q.get("group", "Questions"))
    n = [0]
    def q_html(q): n[0] += 1; return f'<li><span class="qn">{n[0]}</span><div><b>{E(q["q"])}</b><p><span class="eye">Why we ask</span> {E(q.get("why", ""))}</p><p><span class="eye">Listen for</span> {E(q.get("listen", ""))}</p></div></li>'
    qs = "".join(f'<p class="eye mt">{E(g)}</p><ul class="qs">' + "".join(q_html(q) for q in P.get("questions", []) if q.get("group", "Questions") == g) + "</ul>" for g in groups)
    pb_line = {"work": "This context comes from Work IQ: the threads, meetings and commitments around this case, seen with the signed-in person's permissions.",
               "fabric": "This comes from Fabric IQ: governed numbers from the semantic models the business already trusts, with one definition of the truth.",
               "foundry": "This comes from Foundry IQ: the current, approved policy from a shared knowledge base, with the citation.",
               "web": "This comes from Web IQ: a cited public passage, with its source and the time it was retrieved."}
    ck = lambda items: '<ul class="ck">' + "".join(f'<li><label><input type="checkbox"> <span>{md(i)}</span></label></li>' for i in items) + "</ul>"
    C5 = P.get("coaching") or {}
    coach_before = C5.get("before") or [f"Know the numbers on the first screen of {dm['appName']} and the three you will quote: the volume, the elapsed time before and after, and the value range.", "Rehearse the story in one line, one line per kind of context, the safety check, the human decision and the optimizer result.", "Reset the demo and keep this guide open on a second screen."]
    coach_during = C5.get("during") or ["Start on the working screen, never on architecture.", f"Use {sn['recordId']} and select **{sn['launchLabel']}**.", "Open **Sources** at the moment the room reacts, and let it land in silence for a beat.", "Treat the safety check and the decision as trust moments, and invite someone in the room to decide.", "Reveal how it works only after the outcome. Keep deep technical questions for the end or a follow-up."]
    coach_after = C5.get("after") or [f"Send the follow-up note in Section {SN['after']} the same day.", f"Share Section {SN['built']} with the technology, data and security leads.", f"Propose the next step from Section {SN['after']} and attach the agent blueprint from Section {SN['after']}."]
    s5 = sec("architecture", SN["architecture"], "Understand", "Architecture at a glance", "How the agents are laid out and how they work together: the same view as How it works in the demo. Where people meet the agents, the agents in the order they work, the toolboxes they share and the context they reach, inside one set of trust controls.",
        arch_html(D) + '<p class="note2">A conceptual view of a simulated experience. A pilot confirms the agents, the toolboxes and the data with your teams.</p>')

    # ---------------- 6 walkthrough script
    scenes = S["scenes"]; t0 = 0.0; starts = []
    for s_ in scenes: starts.append(t0); t0 += s_["minutes"]
    clock = lambda m: f"{int(m)}:{int(round((m - int(m)) * 60)):02d}"
    bar = '<div class="ros">' + "".join(f'<span style="flex:{s_["minutes"]:g}" title="{E(s_["title"])}"><b>{i + 1}</b>{s_["minutes"]:g}</span>' for i, s_ in enumerate(scenes)) + "</div>"
    def row(l, v): return f'<div class="sr"><span class="eye">{l}</span><div>{v}</div></div>' if v else ""
    def scene(i, s_):
        says = "".join(f'<div class="say"><p id="say-{i}-{k}">{md(x)}</p><button type="button" class="btn sm" data-copy="say-{i}-{k}">Copy</button></div>' for k, x in enumerate(s_["say"]))
        return (f'<details class="scene{" igg-mark" if s_.get("new") else ""}" open data-s="{1 if s_.get("short") else 0}"><summary><span class="sn">{i + 1}</span><b>{E(s_["title"])}</b><span class="mut">starts {clock(starts[i])} · {s_["minutes"]:g} min</span></summary>'
                + f'<div class="sb"><p class="eye">Say</p>{says}' + row("Do", "<ol>" + "".join(f"<li>{md(x)}</li>" for x in s_["do"]) + "</ol>") + row("You will see", md(s_["see"])) + row("Why it matters", md(s_["why"])) + voice_scene_note(D, s_)
                + row("Pause", md(s_.get("pause", ""))) + row("If something differs", md(s_.get("recover", ""))) + row("Transition", md(s_.get("transition", ""))) + "</div></details>")
    faq = [(q, a.replace("{persona}", per.get("name") or "a person")) for q, a in FAQ] + [(x["q"], x["a"]) for x in Af.get("faq", [])]
    s6 = sec("script", SN["script"], "Present", "Demo walkthrough script", "The script lets you run the demo without reading the screen first. Say lines are written to be spoken as they are. Do lines use the exact labels on the screen, in bold.",
        h3("Run of show") + bar + '<ol class="rl">' + "".join(f'<li data-s="{1 if s_.get("short") else 0}"><b>{E(s_["title"])}</b><span class="mut">starts {clock(starts[i])} · {s_["minutes"]:g} min</span></li>' for i, s_ in enumerate(scenes)) + "</ol>"
        + '<p class="acts"><span class="seg" role="group" aria-label="Script length"><button type="button" data-path="full" class="on" aria-pressed="true">Full · ' + f'{M["minutes"]:g}' + ' minutes</button><button type="button" data-path="short" aria-pressed="false">' + f'{sum(x["minutes"] for x in S["scenes"] if x.get("short")):g}' + ' minute path</button></span><button type="button" class="btn" id="toggle-scenes">Collapse all</button></p>'
        + experiences_html(D) + ig8_coach_html(D, "cx") + h3("Before you start") + ul(["Open the demo in Microsoft Edge or another modern browser, full screen (F11), zoom 100%.", keys_line(D), "Rehearse once from start to finish, and keep this guide on a second screen."])
        + h3("Opening") + f'<div class="say open"><p id="say-open">{md(S["opening"])}</p><button type="button" class="btn sm" data-copy="say-open">Copy</button></div>'
        + h3("Scenes") + "".join(scene(i, s_) for i, s_ in enumerate(scenes))
        + h3("Close") + f'<div class="card"><p class="eye">The ask</p><p>{md(S["close"]["ask"])}</p><p class="eye mt">End on this question</p><div class="say"><p id="say-close">{md(S["close"]["question"])}</p><button type="button" class="btn sm" data-copy="say-close">Copy</button></div>' + (f'<p class="eye mt">Follow-up</p><p>{md(S["close"].get("followup", ""))}</p>' if S["close"].get("followup") else "") + "</div>"
        + h3("Questions you may get") + '<dl class="faq">' + "".join(f"<dt>{E(q)}</dt><dd>{md(a)}</dd>" for q, a in faq) + "</dl>")

    # ---------------- 7 after the demo
    teams = Af.get("teams") or [{"team": f"Business sponsor ({aud['primary']})", "next": f"Confirm the decision: {sentence(Af['decision'])} Name an owner for the pilot."}, {"team": f"Process owner ({per.get('role', '')})", "next": "Share baseline data for the pilot measures and choose the cases for the prototype."},
        {"team": "Data and knowledge owners", "next": "Confirm access to the semantic models and the documents behind Fabric IQ and Foundry IQ."}, {"team": "Security and identity team", "next": f"Review the trust controls in Section {SN['built']}, and agree agent identities, access and approvals."},
        {"team": "Platform team", "next": "Set up the Foundry project, the agents and the toolboxes for the prototype."}, {"team": "Microsoft account team or partner", "next": "Plan the workshop and bring the right specialists."}]
    kpis = V.get("kpis", [])
    open_q = [q for q in (Af.get("questions") or []) if str(q).strip()]
    note = (f'<div class="copydoc" id="fu-note"><p><b>Subject:</b> {E(short_org)}: {E(dm["useCase"])}, what we saw and a proposed next step</p><p>{E("Hello " + first_name(Af["greeting"]) + "," if Af.get("greeting") else "Hello,")}</p><p>Thank you for your time today. Here is a short summary of the demo and a proposed next step.</p><p><b>Three takeaways</b></p><ol>' + "".join(f"<li>{E(x)}</li>" for x in Af.get("takeaways", [])) + "</ol>"
            + f'<p><b>The value</b></p><p>An estimated <span data-out="range">{rng}</span> per year, with <span data-out="expected">{money(val["expected"]["annual"])}</span> as the Expected case. This is an illustrative estimate based on the assumptions in the Demo Guide. Replace them with your numbers and the range follows.</p>'
            + f'<p><b>Proposed next step</b></p><p>A working session to confirm the baseline and scope a pilot. The decision we are asking for: {E(sentence(Af["decision"]))} ' + (f'Proposed date: {E(no_stop(Af["nextDate"]))}.' if Af.get("nextDate") else "We will suggest dates that suit your team.") + '</p>'
            + ((f'<p><b>Open questions from the session</b></p>' + ul(open_q)) if open_q else "")
            + f'<p>The demo is a simulated experience with illustrative data.</p><p>{E(Af.get("signoff") or "Your Microsoft account team")}</p></div>')
    ops = [("Task adherence", "Evaluation run on a set of past cases", "At or above the threshold agreed for the pilot", "Platform team", "Weekly"), ("Tool call accuracy", "Evaluation run on traced tool calls", "At or above the agreed threshold", "Platform team", "Weekly"), ("Answers with a citation", "Sample of agent findings", "100%", per.get("role", "Process owner"), "Weekly"),
           ("Approvals, revisions and rejections", "Decision log", "Tracked, with reasons for every revision", per.get("role", "Process owner"), "Weekly"), ("Cost per case", "Token and tool usage per run", "Set in the pilot plan", "Platform team", "Monthly")]
    WH = Af.get("when") or {}
    when = lambda k: f'<p class="mut">{E(WH[k])}</p>' if WH.get(k) else ""
    has_by = any(x.get("by") for x in teams)
    SK = starter_skills_data(G, D)  # None unless guide.json carries starterSkills: then the page gains the block, its style, data and script
    s7 = sec("after", SN["after"], "Follow through", "Agent blueprint and next steps", "Shape the agents with the people who will run them. Each agent is collapsed: select Edit to change its job, context, toolboxes, tools and starter prompt. Add tools to the Foundry Toolboxes, such as MCP servers, Azure Databricks Genie, agent-to-agent (A2A) connections or your own. Then select Save blueprint for a standalone HTML file with your edits, the architecture, the value and the next steps, ready to share.",
        blueprint_html() + (starter_skills_html(SK) if SK else "") + h3("The decision and next steps") + table(["", ""], [["<b>Decision sought</b>", md(Af["decision"])], ["<b>Who owns it</b>", E(Af.get("owner") or aud["primary"])]] + ([["<b>Decide by</b>", E(Af["decideBy"])]] if Af.get("decideBy") else []), "kv")
        + '<p class="eye mt">The proposed path</p><div class="grid3"><div class="card"><span class="qn">1</span><b>Workshop</b><p>Confirm the baseline for the pilot measures, agree the scope, and name the semantic models, the documents and the owners behind this process.</p>' + when("workshop") + f'</div><div class="card"><span class="qn">2</span><b>Prototype</b><p>Build the agents and the toolboxes against a sample of real cases, starting from the agent blueprint in Section {SN["after"]}.</p>' + when("prototype") + f'</div><div class="card"><span class="qn">3</span><b>Pilot</b><p>Run with one team for a fixed period, with a person approving every recommendation, and track the measures in Section {SN["value"]}.</p>' + when("pilot") + '</div></div>'
        + '<p class="eye mt">What each team does next</p>' + table(["Team", "Next step"] + (["By when"] if has_by else []), [[f"<b>{E(x['team'])}</b>", md(x["next"])] + ([E(x.get("by") or "To agree")] if has_by else []) for x in teams])
        + h3("Follow-up note") + f'<p class="acts"><span class="mut">Copy it into an email and adjust it to the session. The value range follows the assumptions in Section {SN["value"]}.</span><button type="button" class="btn" data-copy="fu-note">Copy note</button></p>' + note
        + h3("Resources and help") + "".join(f'<p class="eye mt">{E(g)}</p><ul class="links">' + "".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener noreferrer">{E(t)}</a></li>' for t, u in items) + "</ul>" for g, items in LEARN + LEARN_CH)
        + f'<p class="note2">Every Microsoft Learn resource behind the demo, by topic, with learning paths by role and the certifications, is in Section {SN["learn"]}, Learning plan, ready to export. For a workshop, a prototype or a pilot, work with your Microsoft account team or a Microsoft partner. For public customer stories that match this scenario, ask your Microsoft contact.</p>')

    # ---------------- appendix A, appendix B, sources
    who = Br.get("who") or {}
    steps = []
    for ai, a in enumerate(ags):
        steps.append(f'<li><b>{E(STG[a["stage"]])}: {E(a["name"])}.</b> {E(no_stop(a["role"]))}. {E(sentence((Br.get("decisions") or {}).get(a["id"], "")))}<br><span class="mut">{E(RTN[a["runtime"]])} · {E(fw(a))} · {E(MDL.get(a["model"], a["model"]))} model · Toolboxes: {E(", ".join(tbn.get(t, t) for t in a.get("toolboxes", [])))} · Tools: {E(", ".join(a.get("tools", [])))} · Context: {E(", ".join(IQN[k] for k in a.get("iq", [])))}</span></li>')
        if a["stage"] in ("investigates", "alternatives", "coordinates") and (ai + 1 == len(ags) or ags[ai + 1]["stage"] in ("executes", "monitors")):
            steps.append(f'<li><b>Human decision: {E(per.get("role", "the decision-maker"))}.</b> {E(hitl["title"])}. Approve, revise or reject. Nothing changes before approval.</li>')
    brief = ('<div class="copydoc" id="brief">' + f'<p><b>Prototype brief: {E(dm["useCase"])}</b><br>{E(org)} · {E(M.get("industry", ""))}</p><p><b>1. Process overview</b></p><p>{md(Br["what"])}</p>'
             + f'<ul><li>Primary user: {E(who.get("primary", ""))}</li><li>Others involved: {E(who.get("secondary", ""))}</li><li>Systems of record: {E(who.get("systems", ""))}</li></ul>'
             + "<p>Main inputs</p>" + ul(Br.get("inputs", [])) + "<p>Main outputs</p>" + ul(Br.get("outputs", []))
             + "<p><b>2. Key steps</b> (the same agents, in the same order, as the demo)</p><ol>" + "".join(steps) + "</ol>"
             + "<p><b>3. Pain points and automation goals</b></p><p>What is slow, costly or error-prone today</p>" + ul(Br.get("pains", [])) + "<p>What the agents should improve</p>" + ul(Br.get("goals", [])) + "<p>Expected outcomes</p>" + ul(Br.get("outcomes", []))
             + "<p><b>Data and access needed</b></p><ul>" + "".join(f'<li>{IQN[k]}: {E(" · ".join((AR.get("iqSources") or {}).get(k, [])))}</li>' for k in used) + "</ul>"
             + ig_brief(D) + "<p><b>Risks and guardrails</b></p>" + ul(Br.get("risks") or ["Data quality and ownership of the semantic models and documents", "Adoption and change management for the team", "Responsible AI checks: evaluate against past cases and require a source on every finding", f"Human approval: {per.get('role', 'a person')} approves, revises or rejects every recommendation"]) + "</div>")
    ready = [("People", "Name the process owner, the data owners and the first team of users.", per.get("role", "Process owner")),
             ("Scope", f"Confirm the {nw(len(ags))}-agent team, what each agent receives and hands off, and the one human decision.", "Process owner"),
             ("Data and knowledge", f"Confirm the semantic models, the knowledge sources in {Q['kb']['name']} and who may see what in each one.", "Data owners"),
             ("Access and safety", "Agree identities, least-privilege access, guardrails and the approval on every action.", "Security"),
             ("Measures", f"Baseline the measures in Section {SN['value']} on a sample of past cases, then agree the pilot targets.", "Finance and operations"),
             ("Quality", "Agree the evaluators and a test set from past cases before anyone relies on the agents.", "Platform team")]
    s7r = sec("real", SN["real"], "Follow through", "Pilot readiness",
        f"What a safe, measurable pilot needs, agreed with the people who will run it. Use it as the checklist for the workshop in Section {SN['after']}.",
        '<div class="grid3">' + "".join(f'<div class="card"><span class="qn">{i + 1}</span><b>{E(t)}</b><p>{E(d_)}</p><p class="mut">Owner: {E(o)}</p></div>' for i, (t, d_, o) in enumerate(ready)) + '</div>'
        + '<p class="note2">Start with synthetic or de-identified data, one team and one process. Every recommendation is approved by a person, every action leaves a receipt, and the measures are tracked from day one.</p>')
    sL = sec("learn", SN["learn"], "Follow through", "Learning plan", "Everything your teams need to learn the services behind this demo, in one plan: every Microsoft Learn resource by topic, learning paths by role, the Microsoft IQ Series and labs, the certifications that match and a 90-day plan alongside the pilot. Keep what fits, then export the learning plan and share it.",
             learning_plan_html(D, SN))
    s7b = build_yourself(D, ags, per, SN.get("build", "8"))
    sA = sec("brief-a", "A", "Follow through", "Prototype brief", "A copy-ready brief a build team can start from. It restates the demo: the same agents, in the same order.", '<p class="acts"><button type="button" class="btn" data-copy="brief">Copy brief</button></p>' + brief)
    gl = GLOSSARY + [GLOSS_CH] + ([("Terms from this scenario", [(x["term"], x["def"]) for x in G.get("glossary", [])])] if G.get("glossary") else [])
    sB = sec("glossary", SN["glossary"], "Follow through", "Glossary", "Plain-language definitions for the terms used in the demo and in this guide.", "".join(h3(g) + '<dl class="gl">' + "".join(f"<div><dt>{E(t)}</dt><dd>{E(d_)}{gl_link(t)}</dd></div>" for t, d_ in items) + "</dl>" for g, items in gl))
    web = [x for x in D["sources"] if x.get("iq") == "web"]
    by = lambda sid: ", ".join(a["name"] for a in ags if any(sid in f.get("sources", []) for f in a["findings"])) or ", ".join(a["name"] for a in ags if "web" in a.get("iq", [])) or "The agents"
    research = {"public": f"Public research was used for the overview of {org} and for the public sources below. Everything inside the demo is synthetic.", "fictional": f"{org} is a fictional organization, so no public research was done.", "context-only": "Public research was not used. This guide is built only from the context that was shared."}.get(M.get("research", "context-only"))
    sS = sec("sources", SN["sources"], "Follow through", "Sources", M.get("researchNote") or research,
        (h3("Public sources shown in the demo") + table(["Title", "Address", "Used by", "Retrieved"], [[f"<b>{E(x['title'])}</b>", '<span class="src as">Illustrative source</span>' if x.get("illustrative") else link(x["url"]), E(by(x["id"])), E(x.get("retrieved", ""))] for x in web]) if web else "")
        + (h3("Public sources used to prepare this guide") + table(["Title", "Address", "Used for", "Retrieved"], [[f"<b>{E(x['title'])}</b>", link(x["url"]), E(x.get("usedFor", "")), E(x["retrieved"])] for x in G.get("sources", [])]) if G.get("sources") else "")
        + f'<p class="est">{CLOSING}</p>')

    toc = [("", [("cover", "", "Cover")]), ("Understand", [("background", SN["background"], "Background"), ("value", SN["value"], "Value and ROI"), ("before-after", SN["before-after"], "Before and after"), ("built", SN["built"], "How it is built and governed"), ("architecture", SN["architecture"], "Architecture at a glance")]),
           ("Present", [("script", SN["script"], "Walkthrough script")]), ("Follow through", [("after", SN["after"], "Agent blueprint and next steps")] + ([("build", SN["build"], "Build and deploy these agents yourself")] if s7b else []) + [("real", SN["real"], "Pilot readiness"), ("learn", SN["learn"], "Learning plan"), ("glossary", SN["glossary"], "Glossary"), ("sources", SN["sources"], "Sources")])]
    nav = "".join((f'<p class="eye">{E(g)}</p>' if g else "") + "<ol>" + "".join(f'<li><a href="#{i}"><span>{E(nn)}</span>{E(t)}</a></li>' for i, nn, t in items) + "</ol>" for g, items in toc)
    data = json.dumps({"value": V, "blueprint": blueprint_data(D, G)}, ensure_ascii=False).replace("</", "<\\/")
    sk_css = f"<style>\n{CSS_SK}\n</style>\n" if SK else ""
    sk_json = json.dumps(SK, ensure_ascii=False).replace("<", "\\u003c") if SK else ""  # JSON in a script element: no "</script" and no "<!--"
    sk_js = f'<script type="application/json" id="sks-data">{sk_json}</script>\n<script>\n{JS_SK}\n</script>\n' if SK else ""
    brand = dm["brand"].get("primary") or "#0F6CBD"; brand_d = dm["brand"].get("primaryDark") or brand
    page = ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>Demo Guide · {E(org)} · {E(dm['useCase'])}</title>\n<style>\n:root{{--brand:{E(brand)};--brand-d:{E(brand_d)}}}\n{CSS}\n{CSS_BP}\n{IG_GCSS}\n{G8_CSS}\n{KIT_CSS}\n</style>\n{sk_css}</head>\n<body>\n"
            f'<header class="top">{_mono(dm, org, " sm")}<b>{E(org)}</b><span class="mut">Demo Guide</span><span class="sp"></span><a class="btn primary" href="{E(M["demoFile"])}">Open the demo</a>{mail_button(tip="Email the learning plan. Add other sections of this guide if you need them.", aria="Email the learning plan")}<button type="button" class="btn" id="print">Print</button></header>\n'
            f'<div class="lay"><nav class="toc" aria-label="Contents">{nav}</nav>\n<main>\n{cover}\n{s1}\n{s2}\n{s3}\n{s4}\n{s5}\n{s6}\n{s7}\n{s7b}\n{s7r}\n{sL}\n{sB}\n{sS}\n</main></div>\n{CREDIT}\n'
            f"<script>\nwindow.GUIDE_DATA = {data};\n</script>\n<script>\n{JS}\n</script>\n<script>\n{JS_BP}\n</script>\n{sk_js}{plan_config(learning_plan_data(D, G))}\n{cx_mail(D)}\n<script>\n{KIT_JS}\n</script>\n</body>\n</html>\n")
    open(out, "w", encoding="utf-8").write(page)
    print(f"value range in the guide: {rng} per year, expected {money(val['expected']['annual'])} (computed)")
    print("wrote", out, len(page.encode("utf-8")), "bytes")

G8_CSS = """
.g8h{margin-top:22px}.g8lead{color:#5f5a72;margin:4px 0 10px}
.g8g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:8px 0 14px}
.g8c{border:1px solid #e1dfdd;border-radius:12px;background:#fff;overflow:hidden;break-inside:avoid}
.g8ch{display:flex;align-items:center;gap:8px;padding:9px 12px;color:#fff;background:#0F6CBD}
.g8c.x-copilot .g8ch{background:linear-gradient(90deg,#5B3FD0,#0F6CBD)}.g8c.x-teams .g8ch{background:#5B5FC7}.g8c.x-website .g8ch{background:#0B7A64}.g8c.x-voice .g8ch{background:#B4560B}
.g8ch b{font-size:14px;flex:1}.g8ch span{font-size:10.5px;font-weight:700;border-radius:999px;padding:1px 8px;background:rgba(255,255,255,.2)}.g8ch .g8l{background:#fff;color:#0F6CBD}
.g8ch kbd{background:#fff;color:#323130;border-radius:5px;padding:0 6px;font-size:11px;font-weight:700}
.g8d{display:grid;grid-template-columns:78px 1fr;gap:6px 10px;margin:0;padding:10px 12px;font-size:13px;line-height:1.45}
.g8d dt{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;color:#8a8886;padding-top:2px}.g8d dd{margin:0}.g8d ol{margin:0;padding-left:18px}.g8d li{margin:0 0 3px}
.g8d dd.g8s{background:#f6f8fc;border-left:3px solid #0F6CBD;border-radius:4px;padding:5px 8px;font-style:italic}
.g8v{margin:0 12px 10px;font-size:12px;color:#8a4b08;background:#fff6ec;border-radius:8px;padding:6px 9px}
@media (max-width:900px){.g8g{grid-template-columns:1fr}}
"""

CSS = """
:root{--ink:#1b1a19;--ink2:#484644;--ink3:#605e5c;--line:#e1dfdd;--line2:#edebe9;--bg:#f6f7f9;--card:#fff;--soft:#f8f9fb;--work:#0078D4;--fabric:#1FB89A;--foundry:#7B5CD6;--web:#F2A900;--good:#107c41;--bad:#c4314b;--warn:#9a5b00}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:70px}body{margin:0;font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;color:var(--ink);background:var(--bg);font-size:16px;line-height:1.6}
a{color:var(--brand)}h1,h2,h3,p{margin:0}p+p{margin-top:8px}ul,ol{margin:8px 0;padding-left:22px}li{margin:3px 0}
.top{position:sticky;top:0;z-index:10;display:flex;align-items:center;gap:10px;padding:9px 22px;background:#fff;border-bottom:1px solid var(--line)}.top .sp{flex:1}
.mono{width:44px;height:44px;border-radius:11px;background:#fff;color:var(--brand);font-weight:800;display:inline-flex;align-items:center;justify-content:center;font-size:15px}.mono.sm{width:30px;height:30px;border-radius:8px;background:var(--brand);color:#fff;font-size:11.5px}.mono.img{background:#fff;padding:5px 9px;overflow:hidden;width:auto;min-width:44px;max-width:180px}.mono.img img{width:auto;height:100%;max-width:160px;object-fit:contain}.mono.sm.img{padding:3px 7px;max-width:130px}.mono.sm.img img{max-width:116px}
@media (max-width:560px){.top{padding:8px 12px;gap:8px}.top .mut{display:none}.top .mono{flex:none}.top .mono.sm.img{max-width:96px}.top .mono.sm.img img{max-width:82px}.top b{min-width:0;font-size:13.5px;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.top .btn{white-space:nowrap;padding:6px 10px;font-size:12.5px}}
.btn{font:inherit;font-size:13.5px;font-weight:600;border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:8px;padding:6px 12px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:6px}.btn:hover{background:var(--soft)}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}.btn.white{background:#fff;border-color:#fff;color:var(--brand-d);margin-top:18px}.btn.sm{padding:3px 9px;font-size:12px}.btn:focus-visible,a:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.lay{display:grid;grid-template-columns:220px minmax(0,1fr);gap:36px;max-width:1340px;margin:0 auto;padding:0 24px}
.toc{position:sticky;top:64px;align-self:start;max-height:calc(100vh - 80px);overflow:auto;padding:22px 0;font-size:14px}.toc ol{list-style:none;padding:0;margin:4px 0 12px}.toc a{display:flex;gap:8px;padding:5px 8px;border-radius:7px;color:var(--ink2);text-decoration:none}.toc a:hover,.toc a.on{background:#fff;color:var(--brand);font-weight:600}.toc a span{width:14px;color:var(--ink3);font-weight:700}
main{min-width:0;padding:24px 0 80px;max-width:1040px}
.eye{font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--ink3)}.eye.bad{color:var(--bad);margin-right:8px}.eye.good{color:var(--good);margin-right:8px}.mt{margin-top:16px}.mut{color:var(--ink3);font-size:13.5px}.hide{display:none}
.cover{border-radius:18px;overflow:hidden;background:#fff;border:1px solid var(--line);box-shadow:0 2px 10px rgba(0,0,0,.05)}
.cv{background:linear-gradient(135deg,var(--brand),var(--brand-d));color:#fff;padding:26px 30px 28px}.cvb{display:flex;align-items:center;gap:12px;margin-bottom:22px}.cvb .mono{flex:none}.cvb div{display:flex;flex-direction:column;line-height:1.25}.cvb b{font-size:17px}.cvb div span{font-size:13px;opacity:.9}
@media (max-width:560px){.cvb{flex-wrap:wrap}.cvb .mono.img{max-width:100%}}
.sim{margin-left:auto;font-size:12px;font-weight:600;border:1px dashed rgba(255,255,255,.7);border-radius:999px;padding:4px 11px}.lt2{color:rgba(255,255,255,.85)}.cover h1{font-size:38px;line-height:1.12;letter-spacing:-.02em;margin:6px 0 10px;max-width:800px}.cover h1.long{font-size:31px}.cvuc{font-size:16px;font-weight:600;line-height:1.4;opacity:.92;margin:-2px 0 10px;max-width:760px}.promise{font-size:18px;max-width:720px;opacity:.95}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.chips span{font-size:13px;font-weight:600;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);border-radius:999px;padding:4px 12px}
.glance{display:grid;grid-template-columns:repeat(4,1fr);border-top:4px solid transparent;border-image:linear-gradient(90deg,var(--work) 0 25%,var(--fabric) 25% 50%,var(--foundry) 50% 75%,var(--web) 75% 100%) 1}.glance>div{padding:16px 18px;border-right:1px solid var(--line2);font-size:14px}.glance>div:last-child{border-right:0}.glance p{margin-top:6px}.big{font-size:24px;font-weight:800;line-height:1.15}
.av{width:30px;height:30px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:var(--ink);background:color-mix(in srgb,var(--c) 22%,#fff);border:1.5px solid var(--c);flex:none}.av.hu{--c:#d47500;color:#8a4b00}.avs{display:flex;gap:5px;flex-wrap:wrap}
.sec{margin-top:76px}.sh{display:flex;align-items:center;gap:16px;padding-bottom:16px;margin-bottom:16px;border-bottom:1px solid var(--line)}.num{width:50px;height:50px;border-radius:15px;display:grid;place-items:center;font-size:23px;font-weight:800;color:#fff;background:linear-gradient(145deg,var(--brand),var(--brand-d));flex:none}
.sec h2{font-size:30px;line-height:1.15;letter-spacing:-.02em}.lead{font-size:17.5px;max-width:800px}.sec h3{font-size:20px;margin:40px 0 12px}.sec>p,.sec>ul,.sec>ol,.sec>blockquote{max-width:800px}
blockquote{margin:0;padding:14px 18px;border-left:4px solid var(--brand);background:#fff;border-radius:0 12px 12px 0;font-size:18px;font-weight:600}blockquote.q2{font-size:16px;font-weight:500;margin:6px 0 14px}.stmt{padding:14px 18px;border-left:4px solid var(--brand);background:#fff;border-radius:0 12px 12px 0;font-size:18px;font-weight:600;max-width:800px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;box-shadow:0 1px 3px rgba(0,0,0,.04);font-size:14.5px}.card.soft{background:var(--soft);box-shadow:none}.card.wide{overflow:hidden}.card>b{font-size:15.5px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:12px}
.ag2,.hu2{display:flex;gap:12px;align-items:flex-start;border-top:3px solid var(--c)}.hu2{border-top-color:#d47500;background:#fffaf2}.ctx{border-top:3px solid var(--c);background:color-mix(in srgb,var(--c) 6%,#fff)}
.iq{display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:700;border-radius:999px;padding:1px 8px;margin:3px 4px 0 0;background:color-mix(in srgb,var(--c) 14%,#fff);white-space:nowrap}.iq i{width:7px;height:7px;border-radius:50%;background:var(--c)}
.src{display:inline-block;font-size:11.5px;font-weight:700;border-radius:999px;padding:1px 9px;white-space:nowrap}.src.ok{background:#e6f4ea;color:#0b5a2e}.src.as{background:#fff4e0;color:#8a5a00}.src.np{background:#f3f2f1;color:var(--ink2)}.src.pub{background:#e6f2fb;color:#004e8c;white-space:normal}.cite{font-size:12.5px}
.exec{counter-reset:e;list-style:none;padding:0;background:#fff;border:1px solid var(--line);border-radius:14px;max-width:800px}.exec li{counter-increment:e;padding:11px 16px 11px 50px;position:relative;border-bottom:1px solid var(--line2);margin:0}.exec li:last-child{border-bottom:0}.exec li::before{content:counter(e);position:absolute;left:16px;top:12px;width:22px;height:22px;border-radius:50%;background:color-mix(in srgb,var(--brand) 12%,#fff);color:var(--brand-d);font-size:12px;font-weight:800;display:grid;place-items:center}
.why{list-style:none;padding:0;background:#fff;border:1px solid var(--line);border-radius:14px;max-width:800px}.why li{display:flex;justify-content:space-between;gap:14px;align-items:flex-start;padding:10px 16px;border-bottom:1px solid var(--line2);margin:0}.why li:last-child{border-bottom:0}.why .src{flex:none;max-width:300px;text-align:right}
.note2{background:#eef4fb;border-radius:10px;padding:10px 14px;font-size:14.5px;margin-top:12px;max-width:800px}.est{font-size:13.5px;color:var(--ink3);margin-top:14px}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:#fff;margin-top:8px}.t{width:100%;border-collapse:collapse;font-size:14px}.t th,.t td{padding:10px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line2)}
.t thead th{background:var(--soft);font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--ink3)}.t tbody tr:last-child>*{border-bottom:0}.t.sm{font-size:13px}.t.sm th,.t.sm td{padding:8px 10px}.t.kv thead{display:none}.t.kv td:first-child{width:230px}.t ul{margin:0;padding-left:18px}.here{color:var(--ink);font-size:13px}
.ni{font:inherit;font-size:14px;width:120px;height:34px;padding:0 9px;border:1px solid #c8c6c4;border-radius:8px;background:#fff}.ni.sm{width:66px}.acts{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;background:#fff;padding:2px}.seg button{font:inherit;font-size:13px;font-weight:600;border:0;background:none;padding:5px 13px;border-radius:999px;color:var(--ink2);cursor:pointer}.seg button.on{background:var(--brand);color:#fff}
.res .huge{font-size:46px;font-weight:800;line-height:1.1;margin:4px 0}.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:14px}.tiles div{background:var(--soft);border-radius:10px;padding:10px 12px}.tiles b{display:block;font-size:19px;line-height:1.25}.tiles span{font-size:12.5px;color:var(--ink3)}.big2{font-size:22px;font-weight:800;margin-top:8px}.big2 small{font-size:12.5px;font-weight:600;color:var(--ink3)}
.tr{display:grid;grid-template-columns:minmax(0,300px) 1fr 70px;gap:12px;align-items:center;font-size:13px;padding:4px 0}.tl{text-align:right;color:var(--ink2)}.tb{position:relative;height:14px;background:linear-gradient(90deg,transparent calc(50% - 1px),#c8c6c4 calc(50% - 1px),#c8c6c4 calc(50% + 1px),transparent calc(50% + 1px))}.tb i{position:absolute;top:0;bottom:0}.tb .lo{background:color-mix(in srgb,var(--brand) 40%,#fff);border-radius:4px 0 0 4px}.tb .hi{background:var(--brand);border-radius:0 4px 4px 0}.tv{font-weight:700}
.lanes{margin-top:8px}.lleg{display:flex;gap:16px;flex-wrap:wrap;justify-content:flex-end;font-size:12.5px;color:var(--ink3)}.lleg i{font-style:normal}.lleg .lho{display:inline-block;width:18px;border-top:2px dashed var(--bad);vertical-align:middle}.lleg .lhu{display:inline-block;width:11px;height:11px;border:2px solid #d47500;border-radius:3px;background:#fff4e0;vertical-align:-1px}
.laneh{font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--ink3);margin:10px 0 5px}.lane2{display:flex;align-items:stretch;overflow-x:auto;padding:8px 6px 4px 2px}
.lst{position:relative;flex:1 1 0;min-width:112px;background:#f1f2f4;border:1px solid var(--line);border-left:3px solid #9aa3ad;border-radius:9px;padding:7px 8px;font-size:12px;line-height:1.3;display:flex;flex-direction:column;gap:2px}.lst b{font-size:12px}.lw{color:var(--ink3);font-size:11.5px}.lt{margin-top:auto;padding-top:3px;font-size:11.5px;font-weight:600;color:var(--ink2)}
.lst.ag{background:color-mix(in srgb,var(--c) 10%,#fff);border-color:color-mix(in srgb,var(--c) 40%,#fff);border-left-color:var(--c)}.lst.ag .lw{color:var(--ink);font-weight:600}.lst.hu{background:#fff4e0;border:2px solid #d47500}.lst.pe{background:#fff}
.lpar{align-self:flex-start;margin-top:2px;font-size:10px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:#5B3FD0;background:#efe9fd;border-radius:999px;padding:1px 7px;white-space:nowrap}
.pain{display:inline-grid;place-items:center;width:15px;height:15px;border-radius:50%;background:var(--bad);color:#fff;font-size:10px;font-weight:800}.lst .pain{position:absolute;top:-6px;right:-5px;box-shadow:0 0 0 2px #fff}.hub{position:absolute;top:-8px;right:-6px;width:18px;height:18px;border-radius:50%;background:#d47500;color:#fff;display:grid;place-items:center;box-shadow:0 0 0 2px #fff}
.lcn{flex:0 0 12px;align-self:center;border-top:2px solid var(--line)}.lcn.ho{flex-basis:20px;border-top:2px dashed var(--bad)}
.deltas{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.deltas div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px}.was{color:var(--ink3);text-decoration:line-through;font-size:14px;margin-top:8px}.now{font-size:24px;font-weight:800;margin:0}.gain{color:var(--good);font-weight:700;font-size:13.5px;margin:0}
.ft{background:#fff;border:1px solid var(--line);border-radius:14px}.ft>div{display:grid;grid-template-columns:200px 1fr 1fr;gap:16px;padding:12px 16px;border-bottom:1px solid var(--line2);font-size:14.5px}.ft>div:last-child{border-bottom:0}.ft p{margin:0}
.stack>*+*{margin-top:10px}.stack .t td:first-child{width:28%}
.layer{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-top:10px}.layer.a365{border:2px dashed #8a8886}.chipsrow{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.ch{font-size:13px;font-weight:600;background:var(--soft);border:1px solid var(--line);border-radius:999px;padding:3px 11px}.ch.fab{background:color-mix(in srgb,var(--fabric) 12%,#fff);border-color:color-mix(in srgb,var(--fabric) 45%,#fff)}
.flow{counter-reset:f;list-style:none;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 26px;max-width:none}.flow li{counter-increment:f;position:relative;padding:8px 0 8px 36px;border-bottom:1px solid var(--line2);font-size:14.5px}.flow li::before{content:counter(f);position:absolute;left:0;top:9px;width:24px;height:24px;border-radius:50%;background:var(--brand);color:#fff;font-size:12px;font-weight:800;display:grid;place-items:center}.flow li>b{display:block}.card .flow{grid-template-columns:1fr}
.cols{columns:2;column-gap:26px;font-size:14px}.arc{font-size:14.5px}.qs{list-style:none;padding:0}.qs li{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--line2)}.qs p{margin:2px 0 0;font-size:14px}.qn{width:24px;height:24px;border-radius:50%;background:color-mix(in srgb,var(--brand) 12%,#fff);color:var(--brand-d);font-size:12px;font-weight:800;display:inline-grid;place-items:center;flex:none;margin-right:6px}
.ck{list-style:none;padding:0}.ck label{display:flex;gap:10px;align-items:flex-start;font-size:14.5px}.ck input{margin-top:5px}
.ros{display:flex;gap:2px;border-radius:10px;overflow:hidden;font-size:11px;color:#fff;text-align:center}.ros span{background:var(--brand);padding:5px 2px;min-width:0;white-space:nowrap;overflow:hidden}.ros span:nth-child(even){background:var(--brand-d)}.ros b{display:block;font-size:13px}
.rl{list-style:none;padding:0;counter-reset:r;columns:2;column-gap:28px;max-width:none}.rl li{counter-increment:r;display:flex;gap:10px;justify-content:space-between;padding:5px 0;border-bottom:1px solid var(--line2);font-size:14px;break-inside:avoid}.rl li b::before{content:counter(r) ". ";color:var(--ink3)}
.say{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;background:color-mix(in srgb,var(--brand) 7%,#fff);border-left:3px solid var(--brand);border-radius:0 10px 10px 0;padding:10px 12px;margin-top:6px;font-size:15.5px}.say p{margin:0}.say.open{font-size:16.5px}
.scene{background:#fff;border:1px solid var(--line);border-radius:14px;margin-top:10px}.scene summary{display:flex;align-items:center;gap:12px;padding:11px 16px;cursor:pointer;list-style:none}.scene summary::-webkit-details-marker{display:none}.scene summary .mut{margin-left:auto}.sn{width:28px;height:28px;border-radius:8px;background:var(--brand);color:#fff;font-weight:800;font-size:13px;display:grid;place-items:center;flex:none}
.sb{padding:2px 16px 14px}.sr{display:grid;grid-template-columns:150px 1fr;gap:12px;padding:7px 0;border-top:1px solid var(--line2);margin-top:8px;font-size:14.5px}.sr ol{margin:0}.short-only [data-s="0"]{display:none}
.faq dt{font-weight:700;margin-top:14px}.faq dd{margin:2px 0 0;color:var(--ink2);padding-bottom:12px;border-bottom:1px solid var(--line2)}.gl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 28px;margin:0}.gl div{padding:8px 0;border-bottom:1px solid var(--line2)}.gl dt{font-weight:700}.gl dd{margin:0;font-size:14px;color:var(--ink2)}
.copydoc{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 20px;font-size:14.5px;margin-top:8px}.links{columns:2;column-gap:28px;font-size:14.5px}
ol.steps{padding-left:22px;max-width:900px}ol.steps li{margin:6px 0;font-size:14.5px;line-height:1.5}ol.steps code{background:#eef1f5;border-radius:5px;padding:1px 6px;font-size:13px}
details.loopp{margin:10px 0}details.loopp>summary{cursor:pointer;font-size:15px}details.loopp .acts{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:10px 0 8px}
pre.pr.loop{max-height:420px;overflow:auto;background:#0E1A33;color:#e8ecf7;border-radius:10px;padding:12px 14px;font:12.5px/1.5 Consolas,'Cascadia Mono',monospace;white-space:pre-wrap;word-break:break-word;margin:0}
.credit{position:relative;display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;min-height:40px;padding:11px 16px 9px;font-size:12px;color:var(--ink3);background:#fff}.credit::before{content:"";position:absolute;left:0;right:0;top:0;height:4px;background:linear-gradient(90deg,var(--work) 0 25%,var(--fabric) 25% 50%,var(--foundry) 50% 75%,var(--web) 75% 100%)}.credit-mark{color:var(--brand)}.credit-text{font-weight:600;color:var(--ink)}
@media (max-width:1000px){.lay{grid-template-columns:1fr;gap:0}.toc{position:static;max-height:none;padding:14px 0 0}.toc ol{display:flex;flex-wrap:wrap;gap:2px 6px}.glance,.tiles,.deltas{grid-template-columns:repeat(2,1fr)}.grid3{grid-template-columns:1fr}}
@media (max-width:680px){.grid2,.two,.flow,.gl{grid-template-columns:1fr}.cover h1{font-size:28px}.ft>div,.sr,.tr{grid-template-columns:1fr}.tl{text-align:left}.cols,.links,.rl{columns:1}.sim{display:none}.lay{padding:0 14px}}
@media print{.top,.toc,.btn,.acts,.seg{display:none!important}.lay{display:block;max-width:none;padding:0}main{max-width:none;padding:0}body{background:#fff;font-size:12pt}.sec{break-before:page;margin-top:0}.card,.scene,.layer,.tw,.say{break-inside:avoid;box-shadow:none}.lane2,.tw{overflow:visible}}
"""

JS = r"""
(function(){
  'use strict';
  var GD = window.GUIDE_DATA, V = JSON.parse(JSON.stringify(GD.value)), scn = V.defaultScenario || 'expected';
  function $(s, r){ return (r||document).querySelector(s); }
  function $$(s, r){ return Array.prototype.slice.call((r||document).querySelectorAll(s)); }
  function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function num(k){ var i = V.inputs[k]||{}; var v = Number(i.value); return isFinite(v) ? v : 0; }
  function compute(key, over){
    var s = V.scenarios[key], v = function(k){ return (over && over[k]!=null) ? over[k] : num(k); };
    var perYear = v('volumePerMonth')*12, hours = perYear*v('minutesPerItem')/60*s.timeReduction*s.adoption, timeValue = hours*v('loadedRatePerHour');
    var avoided = perYear*v('errorRate')*s.errorReduction*s.adoption, qualityValue = avoided*v('costPerError'), annual = timeValue+qualityValue, inv = v('investment');
    return {perYear:perYear, hours:hours, timeValue:timeValue, avoided:avoided, qualityValue:qualityValue, annual:annual, capacity:hours/(Number(V.productiveHoursPerPerson)||1800), payback:(inv>0 && annual>0) ? inv/(annual/12) : null};
  }
  function money(v){ var c = V.currencySymbol||'$', a = Math.abs(v); if (a>=1e6) return c+(a/1e6).toFixed(1)+'M'; if (a>=1000) return c+Math.round(a/1000).toLocaleString('en-US')+'K'; return c+Math.round(a); }
  function whole(v){ return Math.round(v).toLocaleString('en-US'); }
  function set(k, t){ $$('[data-out="'+k+'"]').forEach(function(e){ e.textContent = t; }); }
  function read(){
    $$('[data-in]').forEach(function(el){
      var k = el.getAttribute('data-in'), raw = String(el.value).trim(), v = raw==='' ? null : Number(raw);
      if (v!=null && !isFinite(v)) v = null; if (v!=null && v<0) v = 0;
      if (k==='productiveHoursPerPerson'){ V.productiveHoursPerPerson = v>0 ? v : GD.value.productiveHoursPerPerson; return; }
      if (el.getAttribute('data-pct')) v = v==null ? 0 : Math.min(100, v)/100;
      if (!V.inputs[k]) V.inputs[k] = {};
      V.inputs[k].value = v==null ? (k==='investment' ? null : 0) : v;
    });
    $$('[data-rate]').forEach(function(el){ var p = el.getAttribute('data-rate').split('.'), v = Number(el.value); V.scenarios[p[0]][p[1]] = isFinite(v) ? Math.min(100, Math.max(0, v))/100 : 0; });
  }
  function draw(){
    var r = compute(scn), lo = compute('conservative'), hi = compute('stretch'), ex = compute('expected');
    set('annual', money(r.annual)); set('range', money(lo.annual)+' to '+money(hi.annual)); set('expected', money(ex.annual)); set('cover', money(compute(V.defaultScenario||'expected').annual)); set('scenario', scn.charAt(0).toUpperCase()+scn.slice(1));
    set('hours', whole(Math.round(r.hours/10)*10)); set('capacity', String(Math.round(r.capacity*10)/10)); set('avoided', whole(r.avoided)); set('timeValue', money(r.timeValue)); set('qualityValue', money(r.qualityValue)); set('perYear', whole(r.perYear));
    set('payback', r.payback ? 'About '+(Math.round(r.payback*10)/10)+' months' : 'Shown when you add a first-year investment');
    $$('[data-scn]').forEach(function(b){ var on = b.getAttribute('data-scn')===scn; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
    var keys = ['volumePerMonth','minutesPerItem','loadedRatePerHour','errorRate','costPerError'];
    var rows = keys.map(function(k){ var o = {}; o[k] = num(k)*1.2; return {k:k, d:Math.abs(compute(scn, o).annual - r.annual)}; }).sort(function(a, b){ return b.d - a.d; });
    var mx = Math.max.apply(null, rows.map(function(x){ return x.d; }).concat([1]));
    var t = $('#tornado'); if (t) t.innerHTML = rows.map(function(x){ var w = x.d/mx*50; return '<div class="tr"><span class="tl">'+esc((V.inputs[x.k]||{}).label||x.k)+'</span><span class="tb"><i class="lo" style="width:'+w+'%;right:50%"></i><i class="hi" style="width:'+w+'%;left:50%"></i></span><span class="tv">±'+money(x.d)+'</span></div>'; }).join('');
    var a = $('#assume-text'); if (a) a.textContent = 'Assumptions ('+scn+' scenario)\n' + keys.concat(['investment']).map(function(k){ var i = V.inputs[k]||{}; return '- '+(i.label||k)+': '+(i.value==null ? 'not provided' : (k==='errorRate' ? (Math.round(i.value*1000)/10)+'%' : i.value))+(i.unit && k!=='errorRate' ? ' '+i.unit : ''); }).join('\n') + '\n- Hands-on time reduction: '+Math.round(V.scenarios[scn].timeReduction*100)+'%\n- Adoption: '+Math.round(V.scenarios[scn].adoption*100)+'%\n- Reduction in costly outcomes: '+Math.round(V.scenarios[scn].errorReduction*100)+'%\nEstimated annual value: '+money(r.annual)+' (range '+money(lo.annual)+' to '+money(hi.annual)+'). Illustrative estimate.';
  }
  function copyText(text, btn){
    function done(){ var o = btn.textContent; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = o; }, 1500); }
    function fallback(){ var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); done(); } catch (e) { btn.textContent = 'Select and copy'; } document.body.removeChild(ta); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
  }
  document.addEventListener('input', function(e){ if (e.target.matches && e.target.matches('[data-in],[data-rate]')){ read(); draw(); } });
  document.addEventListener('click', function(e){
    var b = e.target.closest ? e.target.closest('button') : null; if (!b) return;
    if (b.hasAttribute('data-scn')){ scn = b.getAttribute('data-scn'); draw(); }
    else if (b.hasAttribute('data-copy')){ var el = document.getElementById(b.getAttribute('data-copy')); if (el) copyText(el.innerText || el.textContent, b); }
    else if (b.hasAttribute('data-path')){ var short = b.getAttribute('data-path')==='short'; document.body.classList.toggle('short-only', short); $$('[data-path]').forEach(function(x){ var on = x===b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', String(on)); }); }
    else if (b.id==='toggle-scenes'){ var open = b.textContent.indexOf('Collapse')===0; $$('details.scene').forEach(function(d){ d.open = !open; }); b.textContent = open ? 'Expand all' : 'Collapse all'; }
    else if (b.id==='reset'){ V = JSON.parse(JSON.stringify(GD.value)); $$('[data-in]').forEach(function(el){ var k = el.getAttribute('data-in'); if (k==='productiveHoursPerPerson'){ el.value = V.productiveHoursPerPerson||1800; return; } var v = (V.inputs[k]||{}).value; el.value = v==null ? '' : (el.getAttribute('data-pct') ? Math.round(v*1000)/10 : v); }); $$('[data-rate]').forEach(function(el){ var p = el.getAttribute('data-rate').split('.'); el.value = Math.round(V.scenarios[p[0]][p[1]]*100); }); scn = V.defaultScenario || 'expected'; draw(); }
    else if (b.id==='print'){ $$('details.scene').forEach(function(d){ d.open = true; }); window.print(); }
  });
  if ('IntersectionObserver' in window){
    var links = {}; $$('.toc a').forEach(function(a){ links[a.getAttribute('href').slice(1)] = a; });
    var io = new IntersectionObserver(function(es){ es.forEach(function(en){ if (en.isIntersecting){ $$('.toc a.on').forEach(function(a){ a.classList.remove('on'); }); if (links[en.target.id]) links[en.target.id].classList.add('on'); } }); }, {rootMargin:'-20% 0px -70% 0px'});
    $$('main > section[id]').forEach(function(s){ io.observe(s); });
  }
  draw();
})();
"""

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2 or ("--check" not in sys.argv and len(args) < 3): sys.exit(__doc__)
    build(args[0], args[1], args[2] if len(args) > 2 else None, check_only="--check" in sys.argv)

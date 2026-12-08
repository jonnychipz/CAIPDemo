"""Start a new customer from the complete reference example, so every run has the full experience to fill in.
Usage: python3 scaffold.py --customer "Organization" --out work [--short "Short name"] [--app "App name"] [--use-case "Use case"]
                           [--persona "Name|Role"] [--brand-kit work/brand | --brand "#primary,#primaryDark,#accent" --logo logo.svg]
                           [--initials AB] [--brief discovery-brief.json]
                           [--account-brief account-brief.json]
Run brand_kit.py first: --brand-kit applies the organization's palette and logo it found (brand.json and the logo file).
--brief starts from a discovery brief (the iq-use-case-discovery skill writes one): the organization, the use case, the
persona's role, today's process, the volume, the KPIs and the experiences come from it, and --customer becomes optional.
REWRITE.md lists the rest, with the brief's semantic models and content by their generic labels only; in the customer
edition, guide.json also gets the use case's starter skills (starterSkills), which the Demo Guide shows as editable.
--account-brief starts from an account brief (microsoft-iq-account-positioning writes one; Microsoft Confidential): its top use
case, persona role and lead experience steer the demo, and the Seller Prep Guide gets the account positioning (P), the Work IQ
context (W) and the account parts of A, B, J, C, E, I and K; --customer becomes optional. The brief is copied beside demo.json,
and build_demo.py refuses a demo that carries its usage numbers, archetype, TPID, MSX ids or Work IQ content.
Writes demo.json, guide.json and REWRITE.md into --out. Every section, channel and view of the reference example is
already there; rewrite the scenario content section by section, then run build_demo.py --check until the gate is clean."""
import argparse
import base64
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
from experience_contract import EXAMPLE_PEOPLE, EXAMPLE_PERSONA, GOLDEN_TERMS, example_names_left, first_name, model_family, strip_perf_claims

SECTIONS = [
    ("meta, kpis, alerts, queue, records", "The working screen: 4 KPIs, 3 or 4 alerts, 10-12 records that each tell a different story, the filters people use. One record is the scenario record (scenario.recordId)."),
    ("scenario", "The agents you designed for this process (2-10): names, roles, stages, runtime and model with the why (at least one Foundry agent and at least one Copilot Studio agent), findings with sources, the guardrail moment, the human decision (approve, revise, reject), execute and monitor. Add orchestration (pattern, patternWhy, segments for a combined design, ledger for Magentic, rationale, alternatives, aggregation, failurePolicy, budgets), dependsOn and a contract per agent (typed inputs and outputs fill Inside each agent)."),
    ("sources, chat", "At least 8 cited sources across three or more IQs, and at least 3 record-bound chat prompts."),
    ("architecture, workflow", "Toolboxes (an organization-wide one and a use-case one), the request steps, and the handoff graph with the person in it (a group chat: one group node and a chat edge to each member)."),
    ("fabricIQ, iqx.estate, iqx.onto, iqx.ontoEx, iqx.ontoUse", "The semantic models people trust today, the three dashboards with their numbers, the platforms behind them and how they come into OneLake, then the ontology generated from the models and how agents reach it."),
    ("foundryIQ", "The knowledge base and 4-6 knowledge sources, including the customer's own internal system as an MCP Server knowledge source (kind mcp, low or medium effort); the question, the cited answer, the restricted caller, the side-by-side with traditional RAG and three queryExamples (a lookup, missing or conflicting evidence, a restricted caller)."),
    ("iqx.kgraph, iqx.kgHow", "6+ entities and 5+ cited facts from the documents, the walk steps, and topicMap: 3-6 topics, each naming 1-4 of those entities. They drive the 3D knowledge graph, topics above the entities they cover."),
    ("iqx.webiq", "The public question, the scoped sources and the call steps."),
    ("iqx.orgIQ, iqx.plugin, iqx.receipt, iqx.listen, iqx.ask", "The organization's own business plugins, the plugin for this process (guidance, skills, tools, sources, approvals, files), action receipts, the event that starts the work and the clarifying question."),
    ("iqx.harness, iqx.loop, iqx.rubrics, optimizer", "Where each agent runs, the continuous-improvement loop for one agent, its rubric evaluators and the optimizer candidates."),
    ("m365, experiences", "Microsoft Copilot (turn 1 is the Power BI data question, a Cowork turn), the Teams channel with a meeting, the customer website and the voice line."),
    ("impact, tour", "The value inputs (labeled assumptions unless the user gave numbers), the before and after of this customer's own process (span; one step with several agents for work done at the same time; never the example's lanes), and a guided tour of 12+ steps through every experience (finding stops point at your agents)."),
]


FILLED = ["learn", "fqSources", "tbx", "rx", "speed", "trust", "agl", "kb", "home", "platformLine", "everywhere", "connectors", "hosting", "agenticLoop"]

GUIDE_SECTIONS = {
    "cx": [("meta, cover", "Date, demo file, industry, minutes, the audience and their goal, the research note (public research used, everything in the demo fictional)."),
           ("background", "The executive summary, situation, problem, why now, the idea, the use cases considered, the cast, what the demo is and is not, what a pilot would prove. Cite public sources."),
           ("script", "The run of show and every scene (Say, Do, You will see, Why it matters, Pause, If something differs, Transition) with the exact on-screen labels, record IDs and agent names from demo.json; a 5 minute path, the close and the questions you may get."),
           ("after, brief", "The decision, the pilot path, what each team does next, the follow-up note, and the copy-ready prototype brief (same agents, same order)."),
           ("glossary, sources", "The scenario's own terms and every public source with its address and retrieval date.")],
    "seller": [("meta, A", "TPID or 'not looked up', vertical, the executive summary, snapshot, narrative, lead IQ, ATM tag, the FY27 Conversation and the use cases considered."),
               ("B, J", "Opportunities and six-month usage from MSX and Power BI when you have access; otherwise the honest gap message (never invent pipeline or usage)."),
               ("C", "Discovery questions quoted verbatim from references/frontier-discovery-questions.md for THIS customer's vertical and persona (the example's vertical and persona pages are a health plan's; replace them), the cue that applies, plus the priority questions with what to listen for and the platform questions."),
               ("D", "The operator script, scene by scene, with the exact labels, record IDs and agent names from demo.json."),
               ("E, H, I, L", "Positioning, verified public proof points, coaching and the competitive notes for competitors actually present."),
               ("K, M, N", "The next customer decision, the architecture, runtimes, governance and release status rows for what the demo shows, and N, the Agentic Loop readiness (ready or clarify first). Until you rewrite them, E, H, I, K, L and M still describe the example scenario.")]}


def swap(o, pairs):
    if isinstance(o, dict):
        return {k: swap(v, pairs) for k, v in o.items()}
    if isinstance(o, list):
        return [swap(v, pairs) for v in o]
    if isinstance(o, str):
        # one pass, longest name first, the first pair for a name wins: a new name that contains an old one ("Contoso Health Plans",
        # "Contoso Manufacturing") is never replaced again
        to = {}
        for a, b in pairs:
            if a: to.setdefault(a, b)
        if to:
            o = re.sub("|".join(re.escape(a) for a in sorted(to, key=len, reverse=True)), lambda m: to[m.group(0)], o)
    return o


def rename_person(o, old, new):
    """The reference example's persona renamed in every string, on word boundaries: the full name, then the first name on its own
    ("Good afternoon, Marisol." becomes "Good afternoon, Dana.")."""
    if isinstance(o, dict):
        return {k: rename_person(v, old, new) for k, v in o.items()}
    if isinstance(o, list):
        return [rename_person(v, old, new) for v in o]
    if isinstance(o, str):
        return re.sub(r"\b(" + re.escape(old) + "|" + re.escape(first_name(old)) + r")\b", lambda m: new if m.group(0) == old else (first_name(new) or new), o)
    return o


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['\u2019]", "", s.lower())).strip("-")


BRIEF_KIND = "microsoft-iq-discovery-brief"
EXPERIENCE_IDS = ("console", "copilot", "teams", "website", "voice")
# a brief's starter skills, in the words the Demo Guide shows (the discovery skill's resolve_skill with generic labels)
IQ_WORDS = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ", "connector": "connectors", "plugin": "the business plugin"}
READY_WORDS = {"ready": "ready for Copilot", "needs-prep": "Copilot can use it; needs prep for AI", "to-check": "Copilot access to check",
               "not-available": "not available to Copilot"}


def model_ready(c):
    """A semantic model's Copilot readiness from its four checks, as the discovery skill's discovery.py score computes it."""
    c = c or {}
    can = [c.get("chat"), c.get("powerBI")]
    if all(v == "no" for v in can):
        return "not-available"
    if "yes" in can:
        prep = [c.get("approved"), c.get("prepared")]
        if "yes" in prep:
            return "ready"
        if all(v == "no" for v in prep):
            return "needs-prep"
    return "to-check"


def brief_grounding(b, uid):
    """The use case's semantic models and content by their generic labels: the tenant's own names stay in the brief."""
    S = b.get("signals") or {}
    MI = {m.get("id"): m for m in (S.get("semanticModels") or {}).get("items") or [] if isinstance(m, dict)}
    RI = {r.get("id"): r for r in (S.get("content") or {}).get("items") or [] if isinstance(r, dict)}
    G = (next((u for u in b.get("useCases") or [] if isinstance(u, dict) and u.get("id") == uid), {}) or {}).get("grounding") or {}
    models = [f"{MI[x]['generic']} ({READY_WORDS[(MI[x].get('copilot') or {}).get('status') or model_ready(MI[x].get('copilot'))]})"
              for x in G.get("models") or [] if x in MI and MI[x].get("generic")]
    content = [RI[x]["generic"] for x in G.get("content") or [] if x in RI and RI[x].get("generic")]
    return models, content, MI, RI


def brief_skills(b, uid):
    """The use case's starter skills as the Demo Guide carries them: plain words, generic labels, no ids."""
    _, _, MI, RI = brief_grounding(b, uid)
    SI = {s.get("id"): s.get("name") for s in (b.get("signals") or {}).get("systems") or [] if isinstance(s, dict)}
    name = (next((u for u in b.get("useCases") or [] if isinstance(u, dict) and u.get("id") == uid), {}) or {}).get("name", "")
    out = []
    for k in b.get("skills") or []:
        if not isinstance(k, dict) or k.get("useCase") != uid:
            continue
        U = k.get("uses") or {}
        out.append({"name": k.get("name", ""), "title": k.get("title", ""), "description": k.get("description", ""), "when": list(k.get("when") or []),
                    "steps": list(k.get("steps") or []), "output": k.get("output", ""), "guardrails": list(k.get("guardrails") or []),
                    "where": k.get("where", "copilot-chat"), "stage": k.get("stage", ""), "useCase": name,
                    "uses": {"iq": list(U.get("iq") or []),
                             "data": [f"{MI[x]['generic']} ({READY_WORDS[(MI[x].get('copilot') or {}).get('status') or model_ready(MI[x].get('copilot'))]})" for x in U.get("models") or [] if x in MI],
                             "knowledge": [RI[x]["generic"] for x in U.get("content") or [] if x in RI],
                             "systems": [SI[x] for x in U.get("systems") or [] if x in SI]}})
    return out


def read_brief(path):
    """A discovery brief, checked against what the builders need; exits with the reason when it cannot be used."""
    try:
        b = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"--brief: cannot read {path}: {e}")
    bad = []
    if not isinstance(b, dict) or b.get("kind") != BRIEF_KIND or b.get("schemaVersion") != 1:
        sys.exit(f"--brief: {path} is not a discovery brief (kind {BRIEF_KIND}, schemaVersion 1)")
    O, C = b.get("organization") or {}, b.get("chosen")
    if not O.get("name"): bad.append("organization.name is missing")
    if not isinstance(C, dict):
        sys.exit("--brief: the brief has no chosen use case yet; finish the discovery (choose a use case, complete its brief and run discovery.py check)")
    T = (C.get("process") or {}).get("today") or []
    if not 5 <= len(T) <= 9: bad.append(f"chosen.process.today has {len(T)} steps (the demo needs 5-9)")
    for i, s in enumerate(T):
        if not isinstance(s, dict) or not s.get("step") or not s.get("who") or not isinstance(s.get("systems"), list) or not s["systems"]:
            bad.append(f"chosen.process.today[{i}] needs step, who and systems"); continue
        if len(s["step"]) > 64: bad.append(f"chosen.process.today[{i}].step is over 64 characters")
        if not all(isinstance(s.get(k), (int, float)) and not isinstance(s.get(k), bool) for k in ("minutes", "elapsed")) or s["elapsed"] < s["minutes"] or s["minutes"] < 0:
            bad.append(f"chosen.process.today[{i}] needs minutes and elapsed (elapsed at least the minutes)")
    who = {s.get("who") for s in T if isinstance(s, dict)}
    if len(who) > 6: bad.append(f"chosen.process.today names {len(who)} people (the before view fits 6)")
    K = C.get("kpis") or []
    if not 3 <= len(K) <= 5 or not all(isinstance(k, dict) and all(k.get(f) for f in ("name", "baseline", "target", "owner", "cadence")) for k in K):
        bad.append("chosen.kpis needs 3-5 KPIs, each with name, baseline, target, owner and cadence")
    X = [e.get("id") for e in C.get("experiences") or [] if isinstance(e, dict)]
    if sorted(X) != sorted(EXPERIENCE_IDS) or C.get("lead") not in EXPERIENCE_IDS:
        bad.append("chosen.experiences needs each of console, copilot, teams, website and voice once, and chosen.lead one of them")
    V = (C.get("volume") or {}).get("perMonth")
    if not isinstance(V, (int, float)) or isinstance(V, bool) or V <= 0: bad.append("chosen.volume.perMonth must be a number above 0")
    for k in ("name", "appName", "recordNoun", "humanDecision"):
        if not C.get(k): bad.append(f"chosen.{k} is missing")
    if bad:
        sys.exit("--brief: the brief cannot start a demo yet:\n  - " + "\n  - ".join(bad) + "\nComplete it with the iq-use-case-discovery skill and run discovery.py check.")
    return b


def apply_brief(d, g, b, edition, role_given):
    """Fill what the discovery brief already knows; returns the REWRITE.md lines that map the rest."""
    O, P, C = b["organization"], b.get("persona") or {}, b["chosen"]
    M, I = d["meta"], d.setdefault("impact", {})
    noun = C["recordNoun"].strip()
    plural = (C.get("recordNounPlural") or noun + "s").strip()
    M["useCase"], M["appName"], M["recordNoun"], M["recordNounPlural"] = C["name"], C["appName"], noun, plural
    if not role_given and P.get("role"):
        M["persona"]["role"] = P["role"]
    T = [{k: s[k] for k in ("step", "who", "systems", "minutes", "elapsed", "handoff", "pain") if k in s and (k != "handoff" or s[k])}
         for s in C["process"]["today"]]
    B = I.setdefault("beforeAfter", {})
    B["today"], B["span"] = T, C["process"].get("span") or B.get("span")
    B["title"] = f"One {noun}, today and with agents"
    V = I.setdefault("value", {})
    inp = V.setdefault("inputs", {})
    minutes = sum(float(s["minutes"]) for s in T)
    inp["minutesPerItem"] = {"label": f"Hands-on minutes per {noun} today", "value": int(minutes) if minutes == int(minutes) else round(minutes, 1),
                             "unit": "minutes", "source": "assumption", "note": "From the discovery brief: the sum of today's steps (estimates). Replace it with a time study"}
    vol = C["volume"]
    inp["volumePerMonth"] = {"label": f"{plural[:1].upper() + plural[1:]} per month", "value": vol["perMonth"], "unit": "per month",
                             "source": "you-told-us" if vol.get("basis") == "told" else "assumption",
                             "note": (vol.get("note") or "Estimated in the discovery brief from patterns in your work. Replace it with your count")[:200]}
    V["kpis"] = [{k: x[k] for k in ("name", "baseline", "target", "owner", "cadence")} for x in C["kpis"]]
    E = d.setdefault("experiences", {})
    order = sorted(C["experiences"], key=lambda e: (e["id"] != C["lead"], e.get("fit") != "featured"))
    E["include"], E["lead"] = [e["id"] for e in order], C["lead"]
    E["why"] = {e["id"]: e["why"] for e in C["experiences"] if e.get("why")}
    if O.get("fictional"):
        M["research"] = "fictional"
    U = {u.get("id"): u for u in b.get("useCases") or []}
    if edition == "cx" and isinstance(g.get("meta"), dict):
        A = C.get("audience") or {}
        if A.get("primary"):
            g["meta"]["audience"] = {"primary": A["primary"], "secondary": A.get("secondary") or [], "goal": A.get("goal") or "Choose a first pilot"}
        if O.get("fictional"):
            g["meta"]["research"] = "fictional"
        # the guide never carries the person's own counts: each use case is described by its one line, not by its evidence
        rests = "From the discovery brief: patterns in the person's own work (suggestions drawn from patterns, not measurements)"
        opts = [{"name": C["name"], "chosen": True, "why": (U.get(C["useCase"]) or {}).get("oneLine", ""), "evidence": rests}]
        opts += [{"name": U[a]["name"], "why": U[a].get("oneLine", ""), "evidence": rests} for a in C.get("alternatives") or [] if a in U]
        g.setdefault("background", {})["options"] = opts
    S = {s.get("id"): s for s in (b.get("signals") or {}).get("systems") or []}
    used = [S[i] for i in (U.get(C["useCase"]) or {}).get("systems") or [] if i in S]
    D = C.get("data") or {}
    PL = C.get("plugin") or {}
    lines = ["## From your discovery brief", "",
             f"`--brief` filled what the brief already knows for **{C['name']}** ({O['name']}): the organization, `meta.useCase`, `meta.appName`, "
             f"`meta.recordNoun`, the persona's role ({M['persona'].get('role', '')}), `impact.beforeAfter.today` and `span` ({len(T)} steps, "
             f"{minutes:g} hands-on minutes: estimates), `impact.value.inputs.minutesPerItem` and `volumePerMonth` (labeled assumptions), "
             "`impact.value.kpis` and `experiences` (include, lead, why)" + (", plus the guide's audience and the use cases considered" if edition == "cx" else "") + ".",
             "Keep them unless the person corrects them. Still ask the clarifying questions the brief does not answer, and always confirm the audience.", "",
             "**People stay fictional.** Choose a fictional name for `meta.persona` and every person in the demo. Never put names, message text or "
             "counts of the person's own mail into the demo; the brief's counts are suggestions drawn from patterns, not measurements.", "",
             "Use the rest of the brief while you rewrite:", "",
             f"- **The team and its pattern:** design it from today's steps and the pains below. **The human decision** (`scenario.hitl`, the one `human: true` step): {C['humanDecision']}",
             "- **Approvals** (`scenario.hitl`, `iqx.plugin.approvals`, action tools that need approval): " + "; ".join(f"{a.get('decision')} ({a.get('who')}{', ' + a['when'][:1].lower() + a['when'][1:] if a.get('when') else ''})" for a in C.get("approvals") or []),
             "- **Pains** (records, alerts and the before view): " + "; ".join(f"{p.get('text')} ({p.get('evidence')})" for p in C.get("pains") or []),
             "- **Systems** (`fabricIQ`, `iqx.estate`, the toolboxes and the MCP knowledge source): " + "; ".join(
                 f"{s.get('name')} ({ {'in-use': 'in use', 'considered': 'being considered', 'piloting': 'in a pilot', 'retiring': 'being retired'}.get(s.get('status'), s.get('status'))}"
                 f"{', reached through ' + {'work': 'Work IQ', 'fabric': 'Fabric IQ', 'foundry': 'Foundry IQ', 'web': 'Web IQ', 'connector': 'a connector', 'plugin': 'a business plugin'}.get(s['iqPath'], s['iqPath']) if s.get('iqPath') else ''})" for s in used),
             ]
    for k, label in (("work", "Work IQ"), ("fabric", "Fabric IQ"), ("foundry", "Foundry IQ"), ("web", "Web IQ"), ("connectors", "Connectors")):
        if D.get(k):
            lines.append(f"- **{label}:** " + "; ".join(D[k]))
    if PL:
        lines.append(f"- **The business plugin** (`iqx.plugin`): {PL.get('name')}, owned by {PL.get('owner', 'the process owner')}: {PL.get('process', '')} "
                     + ("Skills: " + "; ".join(s.get("name", "") for s in PL.get("skills") or []) + ". " if PL.get("skills") else "")
                     + ("Approvals: " + "; ".join(PL.get("approvals") or []) + "." if PL.get("approvals") else ""))
    if C.get("openQuestions"):
        lines.append("- **Open questions** (ask them in the clarifying round): " + " ".join(C["openQuestions"]))
    gm, gc, _, _ = brief_grounding(b, C["useCase"])
    if gm:
        lines.append("- **Power BI semantic models the person uses** (`fabricIQ` models, `iqx.estate`, and the Microsoft Copilot data question in `m365`): "
                     + "; ".join(gm) + ". Name them in the demo the way they are written here, never by the brief's own model or workspace names.")
    if gc:
        lines.append("- **Content the person opens again and again** (`foundryIQ` knowledge sources and the Work IQ context of the console and Teams): "
                     + "; ".join(gc) + ". Use these plain names, never the brief's site, library or file names.")
    ks = brief_skills(b, C["useCase"])
    if ks:
        lines.append("- **Starter skills** (`iqx.plugin.skills`: make them the plugin's skills, in your own words): " + "; ".join(f"{k['title']} (`{k['name']}`)" for k in ks)
                     + (". They are also in guide.json's `starterSkills`, which the Demo Guide shows as editable starter skills: keep them in step with the plugin's skills." if edition == "cx" else "."))
        if edition == "cx" and isinstance(g, dict):
            g["starterSkills"] = ks
    return lines + [""]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--customer", help="the organization's name; optional with --brief")
    ap.add_argument("--out", required=True)
    ap.add_argument("--short")
    ap.add_argument("--app")
    ap.add_argument("--use-case")
    ap.add_argument("--persona", help="Name|Role of the decision-maker in the story (fictional); renames the reference example's persona everywhere")
    ap.add_argument("--brand", help="#primary,#primaryDark,#accent")
    ap.add_argument("--initials")
    ap.add_argument("--logo", help="the organization's logo file (SVG, PNG, JPEG or WebP)")
    ap.add_argument("--brand-kit", help="the folder brand_kit.py wrote: its palette and logo are applied unless --brand or --logo is given")
    ap.add_argument("--brief", help="a discovery brief (discovery-brief.json) to start from")
    ap.add_argument("--account-brief", help="an account brief (account-brief.json, from microsoft-iq-account-positioning) that focuses the demo's scenario and the Seller Prep Guide")
    a = ap.parse_args()
    brief = read_brief(a.brief) if a.brief else None
    if brief:
        a.customer = a.customer or brief["organization"]["name"]
        a.short = a.short or (brief["organization"].get("short") if a.customer == brief["organization"]["name"] else None)
    abrief = None
    if a.account_brief:
        from account_brief import read_account_brief, customer_name
        abrief = read_account_brief(a.account_brief)
        a.customer = a.customer or customer_name(abrief)
    if not a.customer:
        ap.error("--customer is required (or give --brief)")
    edition = "cx"
    try:
        bd = os.path.join(HERE, "iqx-data.json")
        edition = (json.load(open(bd, encoding="utf-8")) if os.path.exists(bd) else json.load(open(os.path.join(HERE, "edition.json"), encoding="utf-8"))).get("edition", "cx")
    except Exception:
        pass
    d = json.load(open(os.path.join(HERE, "example-demo.json"), encoding="utf-8"))
    g = json.load(open(os.path.join(HERE, "example-guide.json"), encoding="utf-8"))
    SC, BA = d.get("scenario") or {}, (d.get("impact") or {}).get("beforeAfter") or {}
    ex_team = f"{len(SC.get('agents') or [])} agents, {(SC.get('orchestration') or {}).get('pattern', 'sequential')} pattern"
    ex_ba = f"{len(BA.get('today') or [])} → {len(BA.get('agents') or [])} steps"
    old = d["meta"]["customer"]
    short = a.short or a.customer
    pairs = [(old, a.customer), (d["meta"].get("customerShort") or old, short), ("Contoso IQ", f"{short} IQ"), (slug(old), slug(a.customer)), ("Contoso Health", short), ("Contoso", short)]
    d, g = swap(d, pairs), swap(g, pairs)
    fix = [(f"{n}' ", f"{n}'s ") for n in {a.customer, short} if not n.endswith("s")]
    d, g = swap(d, fix), swap(g, fix)
    for k in FILLED:
        (d.get("iqx") or {}).pop(k, None)
    X = d.get("iqx") or {}
    if edition == "cx":
        strip_perf_claims(X)
    for r in (X.get("rubrics") or {}).get("items") or []:
        if r.get("judge"): r["judge"] = model_family(r["judge"])
    # a real organization: public research, never "a fictional organization", and its own web domain in the Web IQ scope
    d["meta"]["research"] = "public"
    if isinstance(g.get("meta"), dict):
        if "research" in g["meta"]: g["meta"]["research"] = "public"
        g["meta"].pop("researchNote", None)  # the builder writes the standard public-research note
    E = X.get("estate") or {}
    if isinstance(E.get("research"), str) and not (brief and brief["organization"].get("fictional")):
        E["research"] = E["research"].replace("examples for a fictional organization", "examples")
    site = ""
    if a.brand_kit and os.path.exists(os.path.join(a.brand_kit, "brand.json")):
        site = json.load(open(os.path.join(a.brand_kit, "brand.json"), encoding="utf-8")).get("site") or ""
    host = re.sub(r"^www\.", "", re.sub(r"^https?://", "", site).split("/")[0]).lower() if site else ""
    if not host and brief and brief["organization"].get("fictional"):
        host = "example.com"  # a fictional organization's addresses stay on example.com
    if not host and abrief and abrief["account"].get("fictional"):
        host = "example.com"
    d, g = swap(d, [("contoso.com", host or "[Add the organization's own domain]")]), swap(g, [("contoso.com", host or "[Add the organization's own domain]")])
    pname, old_p = (a.persona or "").partition("|")[0].strip(), str((d["meta"].get("persona") or {}).get("name") or "").strip()
    if pname and first_name(old_p) and pname != old_p:  # not only meta.persona: the greeting, the approvals, the Teams and voice lines
        d, g = rename_person(d, old_p, pname), rename_person(g, old_p, pname)
    M = d["meta"]
    M.pop("scenarioFrom", None)
    M["customer"], M["customerShort"] = a.customer, short
    if a.persona:
        name, _, role = a.persona.partition("|")
        M["persona"] = {"name": name.strip(), "role": role.strip() or M["persona"].get("role", "")}
    brief_lines = apply_brief(d, g, brief, edition, bool(a.persona and a.persona.partition("|")[2].strip())) if brief else []
    ab_lines = []
    if abrief and edition != "cx":
        from account_brief import apply_account_brief
        ab_lines = apply_account_brief(d, g, abrief, bool(a.persona and a.persona.partition("|")[2].strip()))
    if a.app:
        M["appName"] = a.app
    if a.use_case:
        M["useCase"] = a.use_case
    if a.brand_kit:
        bj = os.path.join(a.brand_kit, "brand.json")
        if not os.path.exists(bj):
            sys.exit(f"--brand-kit: {bj} not found; run brand_kit.py --out {a.brand_kit} first")
        kit = json.load(open(bj, encoding="utf-8"))
        if not a.brand and kit.get("brandArg"):
            a.brand = kit["brandArg"]
        if not a.logo and kit.get("logo"):
            lp = kit["logo"] if os.path.isabs(kit["logo"]) else os.path.join(a.brand_kit, os.path.basename(kit["logo"]))
            a.logo = lp if os.path.exists(lp) else None
    if a.brand:
        cols = [c.strip() for c in a.brand.split(",")]
        if len(cols) != 3 or not all(re.match(r"^#[0-9a-fA-F]{6}$", c) for c in cols):
            sys.exit("--brand needs three #RRGGBB colors: primary, primaryDark, accent")
        M["brand"].update({"primary": cols[0], "primaryDark": cols[1], "accent": cols[2]})
    M["brand"]["initials"] = (a.initials or "".join(w[0] for w in re.split(r"\s+", short) if w and w[0].isalnum())[:2]).upper()
    if a.logo:
        ext = os.path.splitext(a.logo)[1].lower()
        mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext)
        if not mime:
            sys.exit("--logo: use an SVG, PNG, JPEG or WebP file")
        M["brand"]["logo"] = f"data:{mime};base64," + base64.b64encode(open(a.logo, "rb").read()).decode("ascii")
    M["today"] = datetime.date.today().strftime("%A, %d %B %Y").replace(" 0", " ")
    os.makedirs(a.out, exist_ok=True)
    json.dump(d, open(os.path.join(a.out, "demo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(g, open(os.path.join(a.out, "guide.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if abrief and edition != "cx":
        json.dump(abrief, open(os.path.join(a.out, "account-brief.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    names = sorted({n for _, n in example_names_left(d)})
    left = sorted({t for t in GOLDEN_TERMS if t.lower() in json.dumps(d, ensure_ascii=False).lower()}
                  | {f"{n} on its own (the reference example's {n} {EXAMPLE_PEOPLE[n]})" for n in names if n == EXAMPLE_PERSONA})
    PY = "python" if os.name == "nt" else "python3"  # the command that exists on this machine
    lines = [f"# Rewrite checklist · {a.customer} ({edition} edition)", "",
             "`demo.json` and `guide.json` now hold the complete reference experience with your customer's identity and brand.",
             "Keep every section and its shape; rewrite the scenario content for this customer, one section at a time.",
             f"After each section run `{PY} build_demo.py demo.json --check`. The scorecard must reach every line PASS.",
             "Building both editions for this customer? One `demo.json` builds in both: rewrite it once and pass the same file to each edition's builders. Each edition writes its own guide from its own scaffold's `guide.json`.", ""]
    lines += brief_lines
    lines += ab_lines
    lines += ["## First: design the team for this customer's process", "",
             f"The scaffold carries the reference example's team ({ex_team}) and its before and after ({ex_ba}) only as a shape"
             + (" (today's steps already come from your brief)" if brief else "") + ". Decide yours before you write anything else, and replace them; never resize your design to fit them:", "",
             "1. **The process today:** the real steps, who does them, the systems and the time; this becomes `impact.beforeAfter.today`.",
             "2. **How many agents (2-10):** one agent per job that needs its own permissions, sources, model or tests. Merge thin roles; a router, a tracker or a person is not an agent.",
             "3. **The orchestration pattern and why** (`orchestration.pattern` and `patternWhy`): sequential, concurrent, handoff, group chat, Magentic, manager, or combined with `segments` when parts need different patterns.",
             "4. **The platform mix:** at least one Foundry agent (prompt by default, hosted when the job needs code, state or long-running work) and at least one Copilot Studio agent, built and owned by a business team in Copilot Studio.",
             "5. **The work with agents** (`impact.beforeAfter.agents`): agents working at the same time share one step (`agents: [ids]`), exactly one step is the human decision.", "",
             "## Sections, in order", ""]
    lines += [f"{i + 1}. **{s}** - {why}" for i, (s, why) in enumerate(SECTIONS)]
    lines += ["", "Leave out what the builder fills for you (" + ", ".join("iqx." + k for k in FILLED) + "); the scaffold already removed them.", "",
              f"## guide.json ({'Demo Guide' if edition == 'cx' else 'Seller Prep Guide'}), after the demo builds", "",
              "The guide here is still the reference example's. Rewrite its own sections from your demo ("
              + ("background, script, after and brief" if edition == "cx" else "A and D") + "): the guide builder warns when more than 45% of them repeats the example guide and stops above 60%.", ""]
    lines += [f"{i + 1}. **{s}** - {why}" for i, (s, why) in enumerate(GUIDE_SECTIONS[edition])]
    lines += ["", "## Reference-example terms still to replace", "", "The gate lists every path that still carries them:", ""]
    lines += [f"- {t}" for t in left]
    if [n for n in names if n != EXAMPLE_PERSONA]:
        lines += ["", "Also rename these first names where they stand for the reference example's people. The gate does not check them, "
                  "since a place or a person of your own may share the name:", ""]
        lines += [f"- {n} on its own (the reference example's {n} {EXAMPLE_PEOPLE[n]})" for n in names if n != EXAMPLE_PERSONA]
    lines += ["", "## Then", "", f"- `{PY} build_demo.py demo.json {slug(a.customer)}-demo.html`",
              f"- `{PY} build_guide.py guide.json demo.json {slug(a.customer)}-{'demo-guide' if edition == 'cx' else 'prep-guide'}.html`",
              f"- `node checks.js experience {slug(a.customer)}-demo.html shots`, then the `demo`, `experiences`, `iq` and `team` checks the same way, and `node checks.js {'guide' if edition == 'cx' else 'prep-guide'}` on the guide, when Playwright is available"]
    open(os.path.join(a.out, "REWRITE.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"scaffolded {a.customer} into {a.out}: demo.json, guide.json and REWRITE.md ({len(left)} reference-example terms to replace)"
          + (f"; from the discovery brief: {brief['chosen']['name']}, {len(brief['chosen']['process']['today'])} steps today" if brief else ""))


if __name__ == "__main__":
    main()

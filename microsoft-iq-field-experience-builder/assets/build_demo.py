"""Validate a DEMO data file (JSON) and render it into one self-contained demo HTML file.
Usage: python3 build_demo.py demo.json [out.html] [--logo logo.svg] [--check] [--draft]
  out.html is required unless --check is given
  --check  validate and print the completeness scorecard without writing
  --logo   embed the customer's approved logo file (SVG, PNG, JPEG or WebP) as meta.brand.logo
  --draft  write the file even when the completeness gate fails (never ship a draft)
Needs Python 3 only. Fix every ERROR; read every WARN."""
import json, sys, os, re, base64, math
sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
from experience_contract import validate_experience, quality_gate, print_scorecard, relabel, model_family, strip_perf_claims, PERF_CLAIM, normalize_orchestration, build_prompt, PLUGIN, WORKSHOP, half_up
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = ["investigates", "alternatives", "coordinates", "executes", "monitors"]
# a label just before a 123-45-6789 shape that makes it a product or item code, not a national ID
CODE_LABEL = re.compile(r"\b(?:DPCI|SKU|UPC|GTIN|item|part|model|lot|batch|catalog(?:ue)?|order|PO|invoice|tracking|serial|style|article)(?:\s*(?:no\.?|number|#|code|id))?[\s\"':=#-]{0,6}$", re.I)
FWK = ["Agent Framework", "LangGraph", "Claude Agent SDK", "GitHub Copilot SDK", "OpenAI Agents SDK", "Your own code"]
IQS = ("work", "fabric", "foundry", "web")
EDGE_KINDS = ("a2a", "handoff", "approval", "action", "loop", "chat")
KS_KINDS = ("sharepoint", "onelake", "blob", "search", "web", "work", "fabric-agent", "ontology", "mcp")
LAYOUTS = ("table", "board", "tiles")
SRC_LABELS = ("you-told-us", "benchmark", "assumption", "not-provided")
SCENARIOS = ("conservative", "expected", "stretch")
TRUST_IDS = ("identity", "data", "safety", "oversight")

def validate(d):
    errs, warns = [], []
    for k in ["meta", "kpis", "alerts", "queue", "records", "scenario", "sources", "chat", "architecture", "workflow", "fabricIQ", "foundryIQ", "optimizer", "impact", "tour"]:
        if k not in d: errs.append(f"missing top-level key: {k}")
    if errs: return errs, warns
    sc = d["scenario"]; ags = sc["agents"]; src_ids = {s["id"] for s in d["sources"]}
    if not any(r.get("scenario") and r["id"] == sc["recordId"] for r in d["records"]): errs.append("scenario.recordId is not a record with scenario:true")
    if not 10 <= len(d["records"]) <= 12: warns.append(f"records: {len(d['records'])} (expected 10-12)")
    errs += validate_experience(d)
    if "orchestration" not in sc: warns.append("Legacy roster: confirm topology and agent contracts before a build handoff")
    O = sc.get("orchestration") or {}
    if O.get("pattern") == "combined":
        by = {a["id"]: a for a in ags}
        pre = [s for s in O.get("segments") or [] if isinstance(s, dict) and any((by.get(m) or {}).get("stage") not in ("executes", "monitors") for m in s.get("agents") or [])]
        if len(pre) < 2:
            warns.append(f"orchestration: approved work always runs in order, so this combined design is plain {(pre[0].get('pattern') if pre else 'sequential')}; "
                         "use combined only when the work before the decision has parts with different patterns (for example concurrent, then a group chat)")
    cs = [a for a in ags if a["runtime"] == "copilot-studio"]
    if len(cs) > 2: warns.append(f"{len(cs)} Copilot Studio agents: keep the logic, tools and evaluations in Foundry agents; Copilot Studio extends them for the people who use them")
    for a in ags:
        if a["runtime"] not in ("hosted", "prompt", "copilot-studio"): errs.append(f"{a['id']}: bad runtime {a['runtime']}")
        if a["model"] not in ("OpenAI", "Anthropic", "MAI"): errs.append(f"{a['id']}: model must be OpenAI, Anthropic or MAI")
        if not a.get("toolboxes"): errs.append(f"{a['id']}: no toolbox")
        for f in a["findings"]:
            if f["iq"] not in a["iq"]: warns.append(f"{a['id']}: finding IQ {f['iq']} not in agent iq badges")
            for s in f.get("sources", []):
                if s not in src_ids: errs.append(f"{a['id']}: unknown source {s}")
    used = {f["iq"] for a in ags for f in a["findings"]}
    for k in ("work", "fabric", "foundry"):
        if k not in used: errs.append(f"no finding powered by {k}")
    for s in d["sources"]:
        if s["iq"] == "web" and (not s.get("url") or not s.get("retrieved")): errs.append(f"web source {s['id']} lacks url or retrieved time")
    for p in d["chat"]["prompts"]:
        for s in p.get("sources", []):
            if s not in src_ids: errs.append(f"chat prompt source {s} unknown")
    for s in sc["knowledge"].get("sourceIds", []):
        if s not in src_ids: errs.append(f"knowledge source {s} unknown")
    tbs = {t["id"] for t in d["architecture"]["toolboxes"]}
    if len(tbs) < 2: errs.append("need two toolboxes (org and usecase)")
    for a in ags:
        for t in a["toolboxes"]:
            if t not in tbs: errs.append(f"{a['id']}: unknown toolbox {t}")
    if not any(c.get("winner") for c in d["optimizer"]["candidates"]): errs.append("optimizer has no winner")
    if d["optimizer"]["agentId"] not in {a["id"] for a in ags}: errs.append("optimizer.agentId unknown")
    if d["chat"]["agentName"] not in {a["name"] for a in ags}: warns.append("chat.agentName is not an agent name")
    if d.get("m365") and (d.get("m365") or {}).get("agentName") not in {a["name"] for a in ags}: warns.append("m365.agentName is not an agent name")
    for a in ags:
        if a["runtime"] == "hosted" and not a.get("framework"): errs.append(f"{a['id']}: hosted agent needs a framework (harness)")
        if a.get("framework") and a["framework"] not in FWK: warns.append(f"{a['id']}: framework '{a['framework']}' is not in the standard list")
    errs += check_workflow(d, ags); errs += check_fabric(d); e2, w2 = check_m365(d); errs += e2; warns += w2; e3, w3 = check_experiences(d); errs += e3; warns += w3
    e3, w3 = check_foundry(d, ags); errs += e3; warns += w3
    e4, w4 = check_impact(d, ags); errs += e4; warns += w4
    e5, w5 = check_sharing(d, ags); errs += e5; warns += w5
    warns += check_limits(d, ags)
    stops = {t["target"] for t in d["tour"]}
    by_agent = {a["id"]: a for a in ags}
    for i, t in enumerate(d["tour"]):
        m = re.match(r"^(agent|finding):([^:]+)(?::(\d+))?$", str(t.get("target") or ""))
        if not m:
            continue
        a = by_agent.get(m.group(2))
        if not a:
            errs.append(f"tour stop {i + 1} ({t['target']}): no agent {m.group(2)}")
        elif m.group(1) == "finding" and m.group(3) is not None and int(m.group(3)) >= len(a.get("findings") or []):
            errs.append(f"tour stop {i + 1} ({t['target']}): {a['name']} has {len(a.get('findings') or [])} findings (index from 0)")
    for t in ("guardrail", "impact", "arch", "workflow", "ontology", "foundryiq", "harness", "optchart") + (("m365",) if xp_has(d, "copilot") else ()):
        if t not in stops: warns.append(f"tour has no '{t}' stop")
    iq_stops = {t.get("iq") for t in d["tour"] if t.get("iq")}
    for k in used:
        if k not in iq_stops: warns.append(f"tour has no Powered by stop for {k}")
    if not 12 <= len(d["tour"]) <= 20: warns.append(f"tour stops: {len(d['tour'])} (expected 12-20)")
    order = [t["target"] for t in d["tour"] if t["target"] in ("arch", "workflow", "ontology", "foundryiq", "harness")]
    if order and order[0] != "arch": warns.append("tour: show the platform view (arch) before the other How it works tabs")
    warns += wording_warnings(d)
    if re.search(r"\bv\d+(\.\d+)?\b", d["meta"]["appName"].lower()): errs.append("app name contains a version")
    return errs, warns

def value_of(d, key):
    """The same arithmetic the demo and the Demo Guide run in the browser."""
    V = d["impact"]["value"]; s = V["scenarios"][key]
    v = lambda k: float((V["inputs"].get(k) or {}).get("value") or 0)
    per_year = v("volumePerMonth") * 12
    hours = per_year * v("minutesPerItem") / 60 * s["timeReduction"] * s["adoption"]
    avoided = per_year * v("errorRate") * s["errorReduction"] * s["adoption"]
    time_value, quality_value = hours * v("loadedRatePerHour"), avoided * v("costPerError")
    return {"hours": hours, "avoided": avoided, "timeValue": time_value, "qualityValue": quality_value, "annual": time_value + quality_value,
            "capacity": hours / float(V.get("productiveHoursPerPerson") or 1800)}

def lane_totals(steps):
    hands = sum(float(s.get("minutes") or 0) for s in steps)
    elapsed = sum(max(float(s.get("elapsed") or 0), float(s.get("minutes") or 0)) for s in steps)
    systems = {x for s in steps for x in s.get("systems", [])}
    return {"hands": hands, "elapsed": elapsed, "handoffs": sum(1 for s in steps if s.get("handoff")), "systems": len(systems)}

def check_impact(d, ags):
    errs, warns = [], []; I = d.get("impact") or {}; V = I.get("value") or {}; B = I.get("beforeAfter") or {}
    aid = [a["id"] for a in ags]; inp = V.get("inputs") or {}
    for k in ("volumePerMonth", "minutesPerItem", "loadedRatePerHour", "errorRate", "costPerError"):
        x = inp.get(k)
        if not isinstance(x, dict) or not isinstance(x.get("value"), (int, float)): errs.append(f"impact.value.inputs.{k}: needs a numeric value"); continue
        if not x.get("label"): errs.append(f"impact.value.inputs.{k}: needs a label in the organization's words")
        if x.get("source") not in SRC_LABELS: errs.append(f"impact.value.inputs.{k}: source must be one of {SRC_LABELS}")
        if x.get("source") == "benchmark" and not ((x.get("cite") or {}).get("url") and (x.get("cite") or {}).get("retrieved")): errs.append(f"impact.value.inputs.{k}: a public benchmark needs cite.title, cite.url and cite.retrieved")
    sc = V.get("scenarios") or {}
    for k in SCENARIOS:
        for r in ("timeReduction", "adoption", "errorReduction"):
            if not isinstance((sc.get(k) or {}).get(r), (int, float)) or not 0 <= sc[k][r] <= 1: errs.append(f"impact.value.scenarios.{k}.{r}: a share between 0 and 1")
    if errs: return errs, warns
    if not 0 <= inp["errorRate"]["value"] <= 1: errs.append("impact.value.inputs.errorRate: a share between 0 and 1")
    if V.get("defaultScenario", "expected") not in SCENARIOS: errs.append("impact.value.defaultScenario: conservative, expected or stretch")
    inv = inp.get("investment") or {}
    if inv.get("value") not in (None, 0, "") and inv.get("source") != "you-told-us": errs.append("impact.value.inputs.investment: only a figure the user gave (source you-told-us); never invent one")
    for r in ("timeReduction", "adoption", "errorReduction"):
        if not sc["conservative"][r] <= sc["expected"][r] <= sc["stretch"][r]: warns.append(f"impact scenarios: {r} should rise from conservative to stretch")
    if not 3 <= len(V.get("kpis", [])) <= 5: warns.append("impact.value.kpis: 3-5 measures for a pilot (name, baseline, target, owner, cadence)")
    T, A = B.get("today") or [], B.get("agents") or []
    if not 5 <= len(T) <= 9: errs.append(f"impact.beforeAfter.today: {len(T)} steps (expected 5-9)")
    roles = list(dict.fromkeys(s.get("who") or "Team" for s in T))
    if len(roles) > 6: warns.append(f"impact.beforeAfter.today: {len(roles)} people ({', '.join(roles)}); the before view draws one row per person and is laid out for up to 6, so it may not fit a laptop screen: give people who do the same job one role name (test_iq.js checks the fit)")
    if not A: errs.append("impact.beforeAfter.agents: at least one step required")
    for name, steps in (("today", T), ("agents", A)):
        for i, s in enumerate(steps):
            if not s.get("step"): errs.append(f"impact.beforeAfter.{name}[{i}]: step text required")
            if not (s.get("who") or s.get("agent") or s.get("agents")): errs.append(f"impact.beforeAfter.{name}[{i}]: who (a role), agent or agents (several working together) required")
            if s.get("agents") is not None and (not isinstance(s["agents"], list) or not all(isinstance(x, str) for x in s["agents"])): errs.append(f"impact.beforeAfter.{name}[{i}].agents: a list of agent IDs")
            if len(s.get("step", "")) > 64: warns.append(f"impact.beforeAfter.{name}[{i}]: keep the step under 64 characters")
    step_agents = lambda s: ([s["agent"]] if s.get("agent") else []) + [x for x in (s.get("agents") or []) if isinstance(x, str) and x != s.get("agent")]
    used = [x for s in A for x in step_agents(s)]
    for a in used:
        if a not in aid: errs.append(f"impact.beforeAfter.agents: unknown agent {a}")
    firsts = [step_agents(s)[0] for s in A if step_agents(s) and step_agents(s)[0] in aid]
    if firsts != sorted(firsts, key=aid.index): warns.append("impact.beforeAfter.agents: keep the agents in the demo's order")
    for a in aid:
        if a not in used: warns.append(f"impact.beforeAfter.agents: agent {a} has no step")
    if sum(1 for s in A if s.get("human")) != 1: errs.append("impact.beforeAfter.agents: exactly one step with human:true (the decision the demo pauses on)")
    if any(step_agents(s) and float(s.get("minutes") or 0) > 0 for s in A): errs.append("impact.beforeAfter.agents: an agent step has no hands-on minutes; put its run time in elapsed")
    tb, ta = lane_totals(T), lane_totals(A)
    if abs(tb["hands"] - inp["minutesPerItem"]["value"]) > 1: errs.append(f"impact: today's hands-on minutes add to {tb['hands']:g} but minutesPerItem is {inp['minutesPerItem']['value']:g}")
    if tb["hands"] > 0:
        derived = round((1 - ta["hands"] / tb["hands"]) * 20) / 20
        if abs(derived - sc["expected"]["timeReduction"]) > 0.051: warns.append(f"impact: the lanes give a {derived:.0%} hands-on reduction but the Expected scenario uses {sc['expected']['timeReduction']:.0%}; make them agree")
    if ta["elapsed"] >= tb["elapsed"]: warns.append("impact: elapsed time with agents is not shorter than today")
    if not B.get("changes"): warns.append("impact.beforeAfter.changes: add role by role from/to lines for the Demo Guide")
    if not B.get("staysHuman"): warns.append("impact.beforeAfter.staysHuman: say what stays with people")
    return errs, warns

WORDING = [
    (r"(?i)\b(in|public|private|limited) preview\b|\(preview\)", "a release status"),
    (r"(?i)\bgenerally available\b|\bgeneral availability\b", "a release status"),
    (r"\bGA\b", "a release status"),
    (r"(?i)\bbeta\b", "a release status"),
    (r"(?i)\bper (user|seat) per month\b|\$/user|\blist price\b|\bprice list\b|\blicen[cs](e|ing) (cost|fee|price)s?\b", "a price or a licensing term"),
]

def wording_warnings(d):
    """Release status, prices and licensing terms have no place in the demo. Addresses are skipped."""
    blob = re.sub(r"https?://[^\s\x22]+|\b[\w-]+(\.[\w-]+)*\.(gov|com|org|net|edu|io)\b", " ", json.dumps(d, ensure_ascii=False))
    out = []
    for pat, why in WORDING:
        m = re.search(pat, blob)
        if m: out.append(f"check wording: '{m.group(0).strip()}' looks like {why}; the demo carries none (privacy rule 9). Ignore this only if it is the organization's own business term.")
    m = re.search(r"(?i)(?:built|build|builds|running|runs|sits?)(?: it)?(?: in Copilot Studio)? on (?:top of )?(?:the |connected |trusted )*(?:Microsoft )?Foundry agents|on top of (?:the |connected |trusted )*(?:Microsoft )?Foundry agents|Copilot Studio (?:agents? )?on (?:the |connected )?Foundry agents", blob)
    if m: out.append(f"check wording: '{m.group(0)}': a Copilot Studio agent is simply a Copilot Studio agent, built and owned by a business team; never describe it as built on Foundry agents")
    return out

def check_limits(d, ags):
    """The limits written in the schema. They keep every view readable; all are warnings."""
    w = []; sc = d["scenario"]
    if len(d["kpis"]) != 4: w.append(f"kpis: {len(d['kpis'])} (the first screen is laid out for 4)")
    if not 3 <= len(d["alerts"]) <= 4: w.append(f"alerts: {len(d['alerts'])} (the first screen is laid out for 3 or 4)")
    sub = f"{d['meta'].get('customer', '')} · {d['meta'].get('appSubtitle', '')}"
    if len(sub) > 64: w.append(f"meta.appSubtitle: the header line '{sub}' is {len(sub)} characters with the organization's name; keep it to about 60 so it stays on one line next to the experience buttons")
    for x in d["sources"]:
        if x.get("iq") == "web" and not x.get("illustrative") and not x.get("retrieved"): w.append(f"source {x['id']}: add the time the public page was retrieved (UTC)")
    for k in d["kpis"]:
        if len(k.get("label", "")) > 34: w.append(f"kpi '{k['label']}': keep the label at 34 characters or fewer")
    for i, t in enumerate((d.get("m365") or {}).get("turns", [])):
        text = json.dumps([t.get("lead"), t.get("bullets"), t.get("close"), (t.get("card") or {}).get("lines")])
        if "[[" not in text: w.append(f"m365 turn {i+1}: the answer text carries no [[citation]] marker")
    if d["optimizer"]["candidates"] and d["optimizer"]["candidates"][0].get("id") != "baseline": w.append("optimizer: the first candidate is the current version, with id 'baseline'")
    for c in d["optimizer"]["candidates"]:
        if not 0.5 <= c.get("score", 0) <= 1.0: w.append(f"optimizer candidate {c.get('id')}: scores are drawn between 0.5 and 1.0")
    if sum(1 for r in d["records"] if r.get("scenario")) != 1: w.append("records: exactly one record has scenario:true")
    for a in ags:
        if not 2 <= len(a["findings"]) <= 4: w.append(f"{a['id']}: {len(a['findings'])} findings (expected 2-4)")
    ini = {}
    for a in ags:
        k = "".join(x[0] for x in re.split(r"\s+", a["name"]) if x and x[0].isalnum())[:2].upper(); ini.setdefault(k, []).append(a["name"])
    for k, names in ini.items():
        if len(names) > 1: w.append(f"agents {' and '.join(names)} share the initials {k}; rename one so their avatars differ")
    for a in ags:
        if len(a["name"]) > 26: w.append(f"agent name '{a['name']}' is {len(a['name'])} characters; keep names at 26 or fewer")
    if d["meta"].get("layout") == "board":
        if len((d["queue"].get("board") or {}).get("columns", [])) > 5: w.append("queue.board.columns: more than 5 stages do not fit side by side")
        lim = 22 if len((d["queue"].get("board") or {}).get("columns", [])) >= 5 else 26
        for r in d["records"]:
            if len(r.get("status", "")) > lim: w.append(f"record {r['id']}: status is {len(r['status'])} characters; keep it at {lim} or fewer so it stays on one line of its card")
    ups = (sc.get("monitor") or {}).get("alertUpdates") or []
    for u in ups:
        if u.get("id") not in {x["id"] for x in d["alerts"]}: w.append(f"scenario.monitor.alertUpdates: unknown alert id {u.get('id')}")
    if any(x.get("recordId") == sc["recordId"] for x in d["alerts"]) and not any(u.get("id") in {x["id"] for x in d["alerts"] if x.get("recordId") == sc["recordId"]} for u in ups):
        w.append("scenario.monitor.alertUpdates: the alert about the scenario record stays as written after the agents finish; add an update so the first screen stays true")
    B = d["impact"]["beforeAfter"]
    for name in ("today", "agents"):
        if len(B.get(name, [])) > 8: w.append(f"impact.beforeAfter.{name}: {len(B[name])} steps; more than 8 do not fit on one screen")
    if not 3 <= len(d["chat"]["prompts"]) <= 5: w.append(f"chat.prompts: {len(d['chat']['prompts'])} (expected 3-5)")
    if not 6 <= len(d["architecture"].get("steps", [])) <= 8: w.append(f"architecture.steps: {len(d['architecture'].get('steps', []))} (expected 6-8)")
    for e in d["workflow"].get("edges", []):
        if len(e.get("label", "")) > 30: w.append(f"workflow edge '{e['label']}': keep the label under 30 characters")
    for e in d["fabricIQ"]["ontology"]["entities"]:
        if e.get("center") and not (35 <= e["x"] <= 65 and 35 <= e["y"] <= 65): w.append("fabricIQ: place the center entity near x 50, y 50")
    C = d["optimizer"]["candidates"]
    if not 3 <= len(C) <= 5: w.append(f"optimizer.candidates: {len(C)} (expected 3-5)")
    if sum(1 for c in C if c.get("winner")) > 1: w.append("optimizer: more than one winner")
    boxes = {b["id"]: b["name"] for b in d["architecture"]["toolboxes"]}
    for i, t in enumerate((d.get("m365") or {}).get("turns", [])):
        for k, s in enumerate(t.get("steps", [])):
            box = boxes.get(s.get("toolbox"), ""); box = "Enterprise Toolbox" if box.endswith("Enterprise Toolbox") else box
            n = len(box) + len(s.get("tool", ""))
            if n > 56: w.append(f"m365 turn {i+1} step {k+1}: the toolbox and tool names together are {n} characters; keep them at 56 or fewer so the thinking row stays on one line")
    u = (sc.get("monitor") or {}).get("recordUpdate")
    if not u: w.append("scenario.monitor.recordUpdate: say how the scenario record looks once the agents have finished (status, tone, cells), so the first screen shows the result")
    else:
        Q = d["queue"]; B = Q.get("board") or {}
        keys = {c["key"] for c in Q["columns"]} | {f["key"] for f in Q.get("filters", [])} | {B.get("key")} | set((Q.get("tiles") or {}).values())
        for k in (u.get("cells") or {}):
            if k not in keys: w.append(f"scenario.monitor.recordUpdate.cells.{k} is not a column, a filter, a tile field or the board key")
        if d["meta"].get("layout") == "board" and B.get("key") in (u.get("cells") or {}) and u["cells"][B["key"]] not in B.get("columns", []): w.append("scenario.monitor.recordUpdate: the new stage is not a board column")
    return w

# What is left of "$14,280" or "$1.2M" after a shell expands "$14" or "$1" as a variable: ",280", ".2M" at the start of a word
SHELL_EATEN = re.compile(r"(?:^|[\s(\[])(?:,\d{3}(?![\d])|\.\d+[KMB]\b)")

def check_sharing(d, ags):
    """Checks that keep the file safe to share: simulation label, layout, guardrail moment, public sources."""
    errs, warns = [], []; M = d["meta"]; Q = d["queue"]; aid = {a["id"] for a in ags}
    lay = M.get("layout", "table")
    if lay not in LAYOUTS: errs.append(f"meta.layout must be one of {LAYOUTS}")
    if lay == "board":
        B = Q.get("board") or {}
        if not B.get("key") or not B.get("columns"): errs.append("queue.board needs key and columns for the board layout")
        else:
            for r in d["records"]:
                if str(r["cells"].get(B["key"])) not in B["columns"]: errs.append(f"record {r['id']}: {B['key']} value is not a board column")
    if lay == "tiles" and not (Q.get("tiles") or {}).get("metric"): errs.append("queue.tiles needs metric (and optionally title and sub) for the tiles layout")
    if M.get("simulatedNote") and "simulated" not in M["simulatedNote"].lower(): errs.append("meta.simulatedNote must say the experience is simulated (leave it out to use the standard label)")
    G = d["scenario"].get("guardrail") or {}
    if G.get("afterAgent") not in aid: errs.append("scenario.guardrail.afterAgent must be an agent that reads outside content (mail, documents or web)")
    for k in ("title", "text"):
        if not G.get(k): errs.append(f"scenario.guardrail.{k} required")
    if len(G.get("text", "")) > 260: warns.append("scenario.guardrail.text: keep it under 260 characters")
    for t in (d["architecture"].get("trust") or []):
        if t.get("id") not in TRUST_IDS: errs.append(f"architecture.trust id must be one of {TRUST_IDS}")
    for s in list(d["sources"]) + [c for c in (d.get("m365") or {}).get("citations", []) if c.get("iq") == "web"]:
        if s.get("iq") != "web": continue
        url = s.get("url") or ""; host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if s.get("illustrative"):
            if not (host.endswith("example.org") or host.endswith("example.com")): errs.append(f"source {s['id']}: an illustrative source uses an example.org or example.com address")
        else:
            if not url.startswith("https://") or "example." in host: errs.append(f"source {s['id']}: a public source needs its real https address, or illustrative:true")
    blob = json.dumps(d)
    for m in set(re.findall(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", blob)):
        if not (m.lower().endswith("example.com") or m.lower().endswith("example.org")): warns.append(f"email address on {m}: synthetic addresses use example.com or example.org")
    # a national ID shape (123-45-6789), unless the text labels it as a product or item code (a retailer's DPCI, a SKU, a lot)
    ids = sorted({m.group() for m in re.finditer(r"\b\d{3}-\d{2}-\d{4}\b", blob)
                  if not CODE_LABEL.search(blob[max(0, m.start() - 32):m.start()])})
    if ids: warns.append(f"{len(ids)} value{'s look' if len(ids) != 1 else ' looks'} like a national ID number ({', '.join(ids[:3])}); keep identifiers synthetic and masked, or label a product code where it appears (for example \"DPCI 087-06-1234\")")
    for i, t in enumerate((d["scenario"].get("monitor") or {}).get("tracker") or []):
        miss = [k for k in ("item", "owner", "due", "status") if not str((t or {}).get(k) or "").strip()] if isinstance(t, dict) else ["item", "owner", "due", "status"]
        if miss: errs.append(f"scenario.monitor.tracker[{i}]: needs item, owner, due and status (missing {', '.join(miss)}; found {', '.join(sorted(t)) if isinstance(t, dict) else type(t).__name__}), or the file tracker shows blank cells")
    for pth, s in _walk_strings(d):
        m = SHELL_EATEN.search(s)
        if m: errs.append(f"{pth.lstrip('.')}: '{s[:60]}' looks like an amount that lost its '$' and first digits (a shell read '$14' as a variable). Write demo.json with a file editor or Python, never inside a double-quoted shell string")
    return errs, warns

def check_workflow(d, ags):
    errs = []; W = d["workflow"]; aid = {a["id"] for a in ags}
    nodes = W.get("nodes", []); ids = [n["id"] for n in nodes]; idset = set(ids)
    if len(ids) != len(idset): errs.append("workflow: duplicate node ids")
    for a in aid:
        if a not in idset: errs.append(f"workflow: agent {a} has no node")
    for n in nodes:
        if n["id"] not in aid and n.get("kind") not in ("person", "start", "system", "group"): errs.append(f"workflow: node {n['id']} is not an agent and has no kind person/start/system/group")
        if n.get("kind") == "group" and not any(e.get("kind") == "chat" and n["id"] in (e.get("from"), e.get("to")) for e in W.get("edges", [])): errs.append(f"workflow: group chat node {n['id']} needs chat edges to the agents that take turns")
    if not any(n.get("kind") == "person" for n in nodes): errs.append("workflow: needs a person node (the human decision)")
    cells = [(n["col"], n["row"]) for n in nodes]
    if len(cells) != len(set(cells)): errs.append("workflow: two nodes share a grid cell")
    steps = W.get("steps", []); edges = W.get("edges", [])
    if not steps: errs.append("workflow: at least one step required")
    used = set()
    for i, e in enumerate(edges):
        if e["from"] not in idset or e["to"] not in idset: errs.append(f"workflow edge {i}: unknown node")
        if e.get("kind", "handoff") not in EDGE_KINDS: errs.append(f"workflow edge {i}: kind must be one of {EDGE_KINDS}")
        if e.get("iq") and e["iq"] not in IQS: errs.append(f"workflow edge {i}: bad iq")
        if not isinstance(e.get("step"), int) or not 1 <= e["step"] <= len(steps): errs.append(f"workflow edge {i}: step must be 1..{len(steps)}")
        used |= {e["from"], e["to"]}
    for a in aid:
        if a not in used: errs.append(f"workflow: agent {a} is in no edge")
    if steps and set(range(1, len(steps) + 1)) - {e.get("step") for e in edges}: errs.append("workflow: a step has no edge")
    if sum(1 for e in edges if e.get("kind") == "approval") < 2: errs.append("workflow: needs approval edges into and out of the person")
    return errs

def check_fabric(d):
    errs = []; F = d["fabricIQ"]; O = F.get("ontology", {})
    ents = O.get("entities", []); eid = {e["id"] for e in ents}
    if not F.get("models"): errs.append("fabricIQ: name the semantic model(s) the ontology is generated from")
    if not 4 <= len(ents) <= 8: errs.append(f"fabricIQ: {len(ents)} entities (expected 4-8)")
    if sum(1 for e in ents if e.get("center")) != 1: errs.append("fabricIQ: exactly one center entity")
    for e in ents:
        if not (0 <= e.get("x", -1) <= 100 and 0 <= e.get("y", -1) <= 100): errs.append(f"fabricIQ: entity {e['id']} needs x,y in 0-100")
    rels = O.get("relations", [])
    if len(rels) < 3: errs.append("fabricIQ: at least 3 relationships")
    for r in rels:
        if r["from"] not in eid or r["to"] not in eid: errs.append(f"fabricIQ: relation {r} uses an unknown entity")
    if len(F.get("metrics", [])) < 2: errs.append("fabricIQ: at least 2 metrics from the semantic models")
    if len(F.get("bindings", [])) < 2: errs.append("fabricIQ: at least 2 OneLake bindings")
    if not F.get("rules") or not F.get("security"): errs.append("fabricIQ: at least one business rule and one security guardrail")
    q = F.get("query")
    if not q or not 3 <= len(q.get("steps", [])) <= 5: errs.append("fabricIQ: query needs 3-5 steps")
    else:
        for s in q["steps"]:
            for n in s.get("nodes", []):
                if n not in eid: errs.append(f"fabricIQ: query step uses unknown entity {n}")
    return errs

def check_foundry(d, ags):
    errs, warns = [], []; F = d["foundryIQ"]; aid = {a["id"] for a in ags}
    kb = F.get("kb") or {}
    if not kb.get("name"): errs.append("foundryIQ: kb.name required")
    for a in kb.get("sharedBy", []):
        if a not in aid: errs.append(f"foundryIQ: kb.sharedBy has unknown agent {a}")
    if len(kb.get("sharedBy", [])) < 2: warns.append("foundryIQ: show at least two agents sharing the knowledge base")
    if not (F.get("ask") or {}).get("question"): errs.append("foundryIQ: ask.question required")
    if F.get("effort", "low") not in ("minimal", "low", "medium"): errs.append("foundryIQ: effort must be minimal, low or medium")
    S = F.get("sources", []); kinds = [x.get("kind") for x in S]; n = len(S)
    if not 3 <= n <= 6: errs.append(f"foundryIQ: {n} sources (expected 3-6)")
    for i, x in enumerate(S):
        if x.get("kind") not in KS_KINDS: errs.append(f"foundryIQ source {i+1}: kind must be one of {KS_KINDS}")
        for k in ("subquery", "result", "cite"):
            if not x.get(k): errs.append(f"foundryIQ source {i+1}: {k} required")
        if len(x.get("subquery", "")) > 70 or len(x.get("result", "")) > 110: warns.append(f"foundryIQ source {i+1}: keep the subquery under 70 and the result under 110 characters")
    if not any(k in ("sharepoint", "onelake", "blob", "search") for k in kinds): errs.append("foundryIQ: include a document source (SharePoint, OneLake, Blob or a search index)")
    if "work" not in kinds: warns.append("foundryIQ: no Work IQ source")
    if not any(k in ("fabric-agent", "ontology") for k in kinds): warns.append("foundryIQ: no Fabric source (data agent or ontology)")
    if F.get("effort") == "minimal" and "web" in kinds: errs.append("foundryIQ: web knowledge isn't supported at minimal retrieval reasoning")
    if F.get("effort") == "minimal" and "mcp" in kinds: errs.append("foundryIQ: MCP Server knowledge sources need low or medium retrieval reasoning, not minimal")
    for q in F.get("queryExamples") or []:
        if "mcp" in kinds and q.get("effort") == "minimal": errs.append(f"foundryIQ query example {q.get('id')}: minimal effort cannot query the MCP Server knowledge source; use low or medium")
    refs = lambda t: [int(x) for x in re.findall(r"\[(\d+)\]", t or "")]
    ans = refs(F.get("answer"))
    if not ans: errs.append("foundryIQ: the answer needs [n] citations")
    for r in ans:
        if not 1 <= r <= n: errs.append(f"foundryIQ answer: citation [{r}] out of range")
    for i in range(1, n + 1):
        if i not in ans: warns.append(f"foundryIQ answer: source {i} is never cited")
    c = F.get("caller") or {}
    for k in ("as", "answer", "trimmed"):
        if not c.get(k): errs.append(f"foundryIQ caller: {k} required")
    if "withheld" not in (c.get("answer") or "").lower(): warns.append("foundryIQ caller: say what was withheld")
    cp = F.get("compare") or {}
    for k in ("question", "rag", "full", "trimmed", "restricted", "cites"):
        if not cp.get(k): errs.append(f"foundryIQ compare: {k} required")
    for p in ("a", "b"):
        if not (cp.get(p) or {}).get("name"): errs.append(f"foundryIQ compare: {p}.name required")
    if not (cp.get("b") or {}).get("ref"): errs.append("foundryIQ compare: b.ref required (for example 'the contractor')")
    m = len(cp.get("cites", []))
    for k in ("full", "trimmed"):
        for r in refs(cp.get(k)):
            if not 1 <= r <= m: errs.append(f"foundryIQ compare.{k}: citation [{r}] out of range")
    if refs(cp.get("rag")): errs.append("foundryIQ compare.rag: the traditional RAG answer carries no citations")
    if len(set(refs(cp.get("trimmed")))) >= len(set(refs(cp.get("full")))): warns.append("foundryIQ compare: the trimmed answer should cite fewer sources than the full one")
    if "withheld" not in (cp.get("trimmed") or "").lower(): warns.append("foundryIQ compare: say what was withheld in the trimmed answer")
    if "**" not in (cp.get("rag") or ""): warns.append("foundryIQ compare.rag: bold the restricted part so it shows as overshared")
    if F.get("steps") and len(F["steps"]) != 6: errs.append("foundryIQ: a steps override needs exactly 6 steps")
    plain = lambda t: re.sub(r"\*\*|\[\d+\]", "", t or "")
    for name, text, lim in (("answer", F.get("answer"), 400), ("caller.answer", c.get("answer"), 270), ("compare.rag", cp.get("rag"), 220), ("compare.full", cp.get("full"), 240), ("compare.trimmed", cp.get("trimmed"), 220), ("ask.question", (F.get("ask") or {}).get("question"), 230)):
        if len(plain(text)) > lim: warns.append(f"foundryIQ {name}: {len(plain(text))} characters (keep it under {lim} so the view fits one screen)")
    return errs, warns

XP_KEYS = ("console", "website", "teams", "voice", "copilot")
def xp_include(d):
    """The experiences the demo shows: experiences.include in tab order, else every experience that has data."""
    X = d.get("experiences") or {}; inc = X.get("include")
    if isinstance(inc, list) and inc: return [k for k in inc if k in XP_KEYS]
    return ["console"] + [k for k in ("website", "teams", "voice") if X.get(k)] + (["copilot"] if d.get("m365") else [])
def xp_has(d, k): return k in xp_include(d)

def check_m365(d):
    """Copilot: turn 1 is a plain data question answered from Power BI semantic models (no agent, no toolbox);
    the next turns hand the work to the agents. Thinking times are realistic and the label is computed by the engine.
    Checked only when the demo includes Microsoft 365 Copilot."""
    if not xp_has(d, "copilot"): return [], []
    if not d.get("m365"): return ["m365 is required when the demo includes Microsoft 365 Copilot"], []
    errs, warns = [], []; M = d["m365"]; cits = {c["id"]: c for c in M.get("citations", []) if c.get("id")}
    if len(cits) != len(M.get("citations", [])): errs.append("m365: every citation needs an id")
    turns = M.get("turns", [])
    if len(turns) < 3: errs.append(f"m365: {len(turns)} turns (expected at least 3: the data question, then two agent turns)")
    agents = {a["id"]: a for a in d.get("scenario", {}).get("agents", []) if a.get("id")}
    boxes = {b["id"]: b for b in d.get("architecture", {}).get("toolboxes", []) if b.get("id")}
    labels = {l.get("name"): l for l in M.get("labels", []) if l.get("name")}
    if turns and turns[0].get("kind") != "data": errs.append('m365 turn 1: must be the data question ("kind": "data") answered by Copilot from a Power BI semantic model')
    for i, t in enumerate(turns):
        steps = t.get("steps", []); w0 = f"m365 turn {i+1}"
        if not 2 <= len(steps) <= 4: errs.append(f"{w0}: {len(steps)} reasoning steps (expected 2-4)")
        cs = t.get("cites", [])
        if not cs: errs.append(f"{w0}: no sources")
        for c in cs:
            if c not in cits: errs.append(f"{w0}: unknown citation {c}")
        blob = json.dumps({k: t.get(k) for k in ("lead", "bullets", "close", "card", "visual")})
        for m in re.findall(r"\[\[([A-Za-z0-9_-]+)\]\]", blob):
            if m not in cs: errs.append(f"{w0}: marker [[{m}]] is not in this turn's cites")
        if not t.get("lead"): errs.append(f"{w0}: needs a lead (the first sentence of the answer)")
        if t.get("kind") == "data":
            P = t.get("pbi") or {}
            for k in ("report", "model"):
                if not P.get(k): errs.append(f"{w0}: pbi.{k} is required (the Power BI report and the semantic model behind it)")
            if not P.get("label"): warns.append(f"{w0}: pbi.label is empty; show the sensitivity label the semantic model carries")
            elif P["label"] not in labels: errs.append(f"{w0}: pbi.label '{P['label']}' is not in m365.labels")
            if not (P.get("rls") or P.get("ols")): warns.append(f"{w0}: say how the user's own access applies (pbi.rls and/or pbi.ols)")
            V = P.get("visual") or {}
            if V.get("type") not in ("bar", "line") or not 3 <= len(V.get("rows", [])) <= 8: errs.append(f"{w0}: pbi.visual needs type bar or line and 3-8 rows")
            kinds = [s.get("kind") for s in steps]
            for k, s in enumerate(steps):
                w = f"{w0} step {k+1}"
                if s.get("kind") not in ("search", "query", "work"): errs.append(f"{w}: kind must be search, query or work")
                if s.get("agent") or s.get("toolbox"): errs.append(f"{w}: the data question is answered by Copilot from the semantic model; remove agent and toolbox")
                if not s.get("result"): errs.append(f"{w}: needs a result")
                elif len(s["result"]) > 120: warns.append(f"{w}: result is {len(s['result'])} characters (keep it under 120)")
                if not (isinstance(s.get("secs"), (int, float)) and 1 <= s["secs"] <= 20): errs.append(f"{w}: secs must be 1-20 (a data answer takes seconds)")
                for c in s.get("cites", []):
                    if c not in cs: errs.append(f"{w}: cite {c} is not in this turn's cites")
            if "work" not in kinds or not ({"search", "query"} & set(kinds)): errs.append(f"{w0}: needs a Power BI step (search or query) and a Work IQ step (the reconciliation)")
            types = {cits[c].get("type") for c in cs if c in cits}; iqs = {cits[c].get("iq") for c in cs if c in cits}
            if "semanticModel" not in types: errs.append(f"{w0}: cite the semantic model (a citation with type semanticModel)")
            if "work" not in iqs: errs.append(f"{w0}: cite the Work IQ item used to reconcile the numbers")
            total = sum(s.get("secs", 0) for s in steps)
            if total > 40: warns.append(f"{w0}: thinking adds to {total}s; a Copilot data answer usually takes 10-30 seconds")
            continue
        if t.get("kind") == "cowork":
            C = t.get("cowork") or {}
            if not C.get("reason"): warns.append(f"{w0}: cowork.reason should say why Auto suggests Cowork")
            for k, s in enumerate(steps):
                w = f"{w0} step {k+1}"
                if s.get("kind") not in ("work", "carry", "word", "post"): errs.append(f"{w}: a Cowork step kind must be work, carry, word or post")
                if s.get("agent") or s.get("toolbox"): errs.append(f"{w}: Cowork steps are Copilot's own work; remove agent and toolbox")
                if not s.get("result"): errs.append(f"{w}: needs a result")
                for c in s.get("cites", []):
                    if c not in cs: errs.append(f"{w}: cite {c} is not in this turn's cites")
            continue
        if not t.get("thought"): errs.append(f"{w0}: needs a thought (the plan shown at the top of the thinking panel)")
        elif len(t["thought"]) > 240: warns.append(f"{w0}: thought is {len(t['thought'])} characters (keep it under 240)")
        for k, s in enumerate(steps):
            w = f"{w0} step {k+1}"
            if s.get("iq") not in IQS: errs.append(f"{w}: iq must be one of {IQS}")
            a = agents.get(s.get("agent"))
            if not a: errs.append(f"{w}: agent must be one of the scenario agents {sorted(agents)}"); continue
            b = boxes.get(s.get("toolbox"))
            if not b: errs.append(f"{w}: toolbox must be one of {sorted(boxes)}"); continue
            if s["toolbox"] not in a.get("toolboxes", []): errs.append(f"{w}: {a['name']} is not attached to the {b['name']}")
            if not any(x.get("kind") == "iq" and x.get("iq") == s.get("iq") for x in b.get("tools", [])):
                errs.append(f"{w}: the {b['name']} holds no {s.get('iq')} IQ tool")
            tool = s.get("tool", "")
            if not tool: errs.append(f"{w}: needs the tool the agent called")
            elif tool not in a.get("tools", []) and tool not in [x.get("name") for x in b.get("tools", [])]:
                errs.append(f"{w}: tool '{tool}' is neither one of {a['name']}'s tools nor in the {b['name']}")
            if not s.get("result"): errs.append(f"{w}: needs a result (what the step found)")
            elif len(s["result"]) > 110: warns.append(f"{w}: result is {len(s['result'])} characters (keep it under 110)")
            for c in s.get("cites", []):
                if c not in cs: errs.append(f"{w}: cite {c} is not in this turn's cites")
            if not (isinstance(s.get("secs"), (int, float)) and 1 <= s["secs"] <= 900): errs.append(f"{w}: secs must be 1-900 (use realistic times: seconds for a lookup, minutes for deep work)")
        total = sum(s.get("secs", 0) for s in steps)
        if total > 2700: errs.append(f"{w0}: thinking adds to {total}s; keep an agent turn under 45 minutes")
        if len({s.get("agent") for s in steps}) < 2: warns.append(f"{w0}: only one agent in the thinking")
        if t.get("visual") and t["visual"].get("cite") and t["visual"]["cite"] not in cs: errs.append(f"{w0}: visual cite not in cites")
    agent_turns = [t for t in turns if t.get("kind") != "data"]
    if agent_turns and not any(len({s.get("agent") for s in t.get("steps", [])}) >= 2 for t in agent_turns): errs.append("m365: one agent turn must show at least 2 agents working together")
    if not any(t.get("card") for t in agent_turns): errs.append("m365: one agent turn needs an action card")
    if not any(t.get("visual") or (t.get("pbi") or {}).get("visual") for t in turns): errs.append("m365: one turn needs a Fabric IQ visual")
    for c in cits.values():
        if not c.get("where") or not c.get("snippet"): errs.append(f"m365 citation {c['id']}: needs where and snippet (the details view)")
        if c.get("label") and c["label"] not in labels: errs.append(f"m365 citation {c['id']}: label '{c['label']}' is not in m365.labels")
    for n, l in labels.items():
        if not l.get("desc"): warns.append(f"m365 label {n}: add desc (what the popover says)")
    return errs, warns

XP_IQ = ("work", "fabric", "foundry", "web")
def check_experiences(d):
    """Realistic agent time and the extra experiences (customer website, Teams channel, voice agent)."""
    errs, warns = [], []; ags = d.get("scenario", {}).get("agents", []); ids = {a.get("id") for a in ags}
    pre = 0.0
    for a in ags:
        m = a.get("minutes")
        if m is None: warns.append(f"{a.get('id')}: add minutes (realistic agent work time, 0.25-45)"); m = 1 + 0.8 * len(a.get("findings", []))
        elif not (isinstance(m, (int, float)) and 0.25 <= m <= 45): errs.append(f"{a.get('id')}: minutes must be 0.25-45")
        if a.get("stage") in ("investigates", "alternatives", "coordinates"): pre += float(m)
        p = a.get("progress", [])
        if p and (len(p) > 5 or any(len(x) > 90 for x in p)): warns.append(f"{a.get('id')}: progress needs 2-5 lines under 90 characters")
    if ags and not 1 <= pre <= 45: errs.append(f"agent time before the decision adds to {pre:g} minutes; keep it between 1 and 45 for this use case")
    X = d.get("experiences")
    if not X: return errs, warns
    inc = X.get("include")
    if inc is not None:
        if not isinstance(inc, list) or not inc: errs.append("experiences.include must list at least one experience")
        else:
            bad = [k for k in inc if k not in XP_KEYS]
            if bad: errs.append(f"experiences.include: unknown {bad}; use console, copilot, teams, website or voice")
            if len(set(inc)) != len(inc): errs.append("experiences.include lists an experience twice")
            for k in ("website", "teams", "voice"):
                if k in inc and not X.get(k): errs.append(f"experiences.include has {k} but experiences.{k} is missing")
            if "copilot" in inc and not d.get("m365"): errs.append("experiences.include has copilot but m365 is missing")
            if "console" not in inc and not any(k in inc for k in ("website", "teams", "voice")): errs.append("experiences.include: without the console, include at least one of website, teams or voice")
    shown = xp_include(d)
    lead = X.get("lead", "console" if "console" in shown else (shown[0] if shown else "console"))
    if lead not in XP_KEYS: errs.append("experiences.lead must be console, website, teams, voice or copilot")
    elif lead not in shown: errs.append(f"experiences.lead is {lead}, which is not one of the experiences this demo shows {shown}")
    why = X.get("why") or {}
    if not isinstance(why, dict): errs.append("experiences.why must map an experience to one sentence")
    else:
        for k, v in why.items():
            if k not in shown: warns.append(f"experiences.why.{k}: {k} is not shown in this demo")
            elif len(str(v)) > 170: warns.append(f"experiences.why.{k}: keep it under 170 characters")
    W = X.get("website") if "website" in shown else None
    if W:
        for k in ("siteName", "nav", "hero", "customer", "assistant", "turns", "launch", "tiles"):
            if not W.get(k): errs.append(f"experiences.website.{k} is required")
        if not 3 <= len(W.get("nav", [])) <= 6: warns.append("experiences.website.nav: 3-6 items, like the real site's menu")
        if not 2 <= len(W.get("turns", [])) <= 4: errs.append("experiences.website.turns: 2-4 turns")
        for i, t in enumerate(W.get("turns", [])):
            if not t.get("user") or not t.get("reply"): errs.append(f"experiences.website turn {i+1}: user and reply are required")
            for s in t.get("steps", []):
                if s.get("iq") == "work": errs.append(f"experiences.website turn {i+1}: Work IQ is never used with customers; use fabric, foundry or web")
                elif s.get("iq") not in XP_IQ: errs.append(f"experiences.website turn {i+1}: iq must be fabric, foundry or web")
        if not any(t.get("launch") for t in W.get("turns", [])): errs.append("experiences.website: one turn needs launch: true (the chat launches the guided experience)")
        L = W.get("launch") or {}
        if not 3 <= len(L.get("steps", [])) <= 5 or not (L.get("done") or {}).get("title"): errs.append("experiences.website.launch needs 3-5 steps and done.title")
        if "work" in (W.get("assistant") or {}).get("iq", []): errs.append("experiences.website.assistant.iq: Work IQ is never used with customers")
        aid = (W.get("assistant") or {}).get("agentId")
        if aid and aid not in ids: errs.append(f"experiences.website.assistant.agentId {aid} is not a scenario agent")
    T = X.get("teams") if "teams" in shown else None
    if T:
        for k in ("team", "channel", "agentId", "threads"):
            if not T.get(k): errs.append(f"experiences.teams.{k} is required")
        if T.get("agentId") and T["agentId"] not in ids: errs.append("experiences.teams.agentId must be a scenario agent id")
        if not 2 <= len(T.get("threads", [])) <= 3: errs.append("experiences.teams.threads: 2-3 requests")
        for i, th in enumerate(T.get("threads", [])):
            w = f"experiences.teams thread {i+1}"
            if "@" not in th.get("text", ""): errs.append(f"{w}: the request must @mention the agent")
            if th.get("agent") not in ids: errs.append(f"{w}: agent must be a scenario agent id")
            if not (isinstance(th.get("minutes"), (int, float)) and 0.5 <= th["minutes"] <= 45): errs.append(f"{w}: minutes must be 0.5-45")
            if not 2 <= len(th.get("steps", [])) <= 5: errs.append(f"{w}: 2-5 steps")
            for s in th.get("steps", []):
                if s.get("agent") not in ids: errs.append(f"{w}: step agent must be a scenario agent id")
                if s.get("iq") not in XP_IQ: errs.append(f"{w}: step iq must be one of {XP_IQ}")
            R2 = th.get("reply") or {}
            if not R2.get("title") or not R2.get("summary"): errs.append(f"{w}: reply needs title and summary")
            if not 1 <= len(R2.get("actions", [])) <= 3: errs.append(f"{w}: reply needs 1-3 actions")
            if not (th.get("from") or {}).get("name"): errs.append(f"{w}: from.name is required")
        if len({round(th.get('minutes', 0)) for th in T.get('threads', [])}) < 2: warns.append("experiences.teams: vary the work time across requests (a quick answer and a longer piece of work)")
    V = X.get("voice") if "voice" in shown else None
    if V:
        for k in ("agentName", "caller", "lines", "instructions"):
            if not V.get(k): errs.append(f"experiences.voice.{k} is required")
        if V.get("pipeline", "speech-to-speech") not in ("speech-to-speech", "cascaded"): errs.append("experiences.voice.pipeline must be speech-to-speech or cascaded")
        L = V.get("lines", [])
        if not 10 <= len(L) <= 18: errs.append(f"experiences.voice.lines: {len(L)} (expected 10-18)")
        cust = V.get("audience", "customer") == "customer"
        for i, l in enumerate(L):
            w = f"experiences.voice line {i+1}"
            if l.get("who") not in ("agent", "caller", "tool", "delegate", "handoff"): errs.append(f"{w}: who must be agent, caller, tool, delegate or handoff"); continue
            if l["who"] in ("agent", "caller"):
                if not l.get("text"): errs.append(f"{w}: text is required")
                elif len(l["text"]) > 230: warns.append(f"{w}: keep spoken lines under 230 characters so they sound natural")
            if l["who"] == "tool":
                if not l.get("name") or not l.get("result"): errs.append(f"{w}: tool lines need name and result")
                if cust and l.get("iq") == "work": errs.append(f"{w}: Work IQ is never used with customers")
            if l["who"] == "delegate" and l.get("agent") not in ids: errs.append(f"{w}: delegate agent must be a scenario agent id")
        if not any(l.get("who") == "tool" for l in L): errs.append("experiences.voice: show at least one tool call")
        bi = [i for i, l in enumerate(L) if l.get("interrupt")]
        for i in bi:
            if L[i].get("who") != "caller" or i == 0 or L[i - 1].get("who") != "agent": errs.append(f"experiences.voice line {i+1}: interrupt is only for a caller line that cuts into the agent line just before it")
        if len(bi) > 2: warns.append("experiences.voice: keep barge-ins to one or two per call")
        if not V.get("voiceName"): warns.append("experiences.voice.voiceName: name the natural HD voice the agent would use (for example Ava Dragon HD Latest)")
        vm = str(V.get("model") or "").strip()
        if not vm: warns.append("experiences.voice.model: name the model family the voice agent runs on through Voice Live (OpenAI, for a realtime speech-to-speech model, or Microsoft)")
        elif vm.lower() not in ("openai", "microsoft", "mai", "microsoft mai"): warns.append(f"experiences.voice.model: Voice Live natively offers OpenAI and Microsoft models, not {vm}; use one of them or describe the bring-your-own-model option")
        I = V.get("instructions") or {}
        for k in ("personality", "tone", "goal", "guardrails"):
            if not I.get(k): warns.append(f"experiences.voice.instructions.{k} is empty")
    return errs, warns

def money(v): return f"${half_up(v/1e6, 1):.1f}M" if v >= 1e6 else (f"${int(half_up(v/1000)):,}K" if v >= 1000 else f"${int(half_up(v)):,}")


# ---------------- Microsoft IQ layer (iqx): defaults, derived fields and checks (vNext)
import copy as _copy
FQ_KIND = {"sharepoint": "Indexed SharePoint", "fabric-agent": "Fabric data agent", "ontology": "Fabric IQ ontology", "work": "Work IQ", "web": "Web",
           "blob": "Azure Blob and ADLS Gen2", "onelake": "OneLake", "search": "Search index", "mcp": "MCP server", "sql": "Azure SQL", "file": "File"}
HIST_OPTIONS = [["Databricks", "databricks"], ["Snowflake", "snowflake"], ["Google BigQuery", "bigquery"], ["Amazon Redshift", "aws"],
                ["Oracle", "oracle"], ["SQL Server data warehouse", "sql"], ["Teradata", ""], ["Another platform", ""]]
ORG_SKILLS = [{"name": "Protect personal data", "desc": "Masks personal identifiers before anything leaves a record", "v": "1.0"},
              {"name": "Cite the source", "desc": "Adds the document, section and date behind every finding", "v": "1.0"},
              {"name": "Write in plain language", "desc": "The organization's voice for customer letters, at an easy reading level", "v": "1.0"}]
# Release statuses only: "in preview", "public preview", "(preview)", "preview feature", "generally available", "GA".
# Ordinary verbs ("preview an action", "preview the draft") are not release statuses.
STATUS_WORDS = re.compile(r"(?i:\b(?:in|public|private|limited|gated) preview\b|\(preview\)|\bpreview (?:release|feature|version|status|program|capability)\b|\bgenerally available\b|\bgeneral availability\b)|\bGA\b")
HIST_LIVE = ("iqx.estate", "iqx.onto", "iqx.ontoEx")  # the engine swaps {hist} live here (the platform picker on Fabric IQ)

def _sub_hist(o, name, path=""):
    """Replace {hist} with the platform name everywhere except the HIST_LIVE sections, which the engine updates live."""
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}" if path else str(k)
            if p in HIST_LIVE: continue
            if isinstance(v, str): o[k] = v.replace("{hist}", name)
            else: _sub_hist(v, name, p)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str): o[i] = v.replace("{hist}", name)
            else: _sub_hist(v, name, f"{path}[{i}]")

def _read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()

BUNDLE = os.path.join(HERE, "iqx-data.json")
_BUNDLE = None
def bundle():
    """The skill ships its data in one file (iqx-data.json: the IQ defaults, the Learn catalog and topics, the page shell, the
    engine's styles and the edition) so it stays within the companion-file limit and the file types Microsoft 365 Copilot
    accepts; a working copy with the separate files builds the same page."""
    global _BUNDLE
    if _BUNDLE is None:
        _BUNDLE = json.loads(_read(BUNDLE)) if os.path.exists(BUNDLE) else {}
    return _BUNDLE

def asset_json(key, name):
    B = bundle()
    return B[key] if key in B else json.loads(_read(os.path.join(HERE, name)))

def _iqx_defaults():
    try: return asset_json("defaults", "iqx-defaults.json")
    except Exception: return {}

def _walk_strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from _walk_strings(v, path + "." + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _walk_strings(v, path + f"[{i}]")
    elif isinstance(o, str): yield path, o

# ---------------- Test it in the Web IQ Playground: sample queries written from this demo's own spec, the same on every model ----------------
WQ_HOW = {"auto": "auto", "auto advanced": "auto", "web": "web", "web search": "web", "news": "news", "images": "images", "videos": "videos", "places": "places", "browse": "browse"}
WQ_SINCE = re.compile(r",?\s+since (?:yesterday|the last check|the last run|last week|this morning)\b", re.I)
# a monitoring question that leans on the demo around it ("the rule", "this instrument family") is no query on its own
WQ_LEANS = re.compile(r"\b(?:this|that|these|those|it|its)\b(?!\s+(?:week|month|year|morning|quarter))|\bthe same\b|\bthe (?:rule|rules|watch|warning|notice|condition|port condition|standard|standards|case|request|plan|site|sites|instrument|change|changes)\b", re.I)
WQ_SMALL = {"and", "or", "the", "for", "of", "in", "on", "to", "by", "a", "an", "at"}


def _wq_text(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _wq_question(s):
    """The question itself: an agent's question often ends with an instruction to its model ("Cite the current rule text."), and a
    long one often joins a second question with ", and ...": past about 20 words the first one is kept, as someone would type it."""
    s = _wq_text(s); m = re.search(r"\?", s)
    if m: s = s[:m.end()]
    else:
        m = re.search(r"[.!](\s|$)", s)
        s = s[:m.start()] if m else s
    if len(s.split()) > 20 and ", and " in s and s.endswith("?"): s = s[:s.index(", and ")] + "?"
    return s


def _wq_topic(d, A, said="", news=""):
    """The public topic of the demo's Web IQ question: "Under the federal surprise billing rules, ..." gives "federal surprise
    billing rules", "What does a Winter Storm Watch mean ..." gives "Winter Storm Watch"; then what the news agent watches
    ("... a new notice on prior authorization this week?" gives "prior authorization"); otherwise the scope's name in words,
    each written as the demo writes it ("canada" as "Canada", "uefa" as "UEFA")."""
    q = _wq_question(A.get("question"))
    m = re.match(r"(?:Under|According to|Per)\s+(?:the\s+)?([^,?]+?),", q, re.I)
    if m and len(m.group(1).split()) <= 10: return m.group(1).strip()
    m = re.match(r"What (?:does|do|is|are) (?:a |an |the )?(.+?) mean\b", q, re.I)
    if m and len(m.group(1).split()) <= 6: return m.group(1).strip()
    m = re.search(r"\b(?:on|about)\s+(?!(?:the|a|an|this|that|it)\b)((?:[A-Za-z][\w'-]*\s+){0,3}?[A-Za-z][\w'-]*?)(?=\s+(?:this|since|today|yesterday|in|for)\b|\s*\?|$)", _wq_text(news))
    if m: return m.group(1).strip()
    words = [w for w in re.split(r"[-_\s]+", str((A.get("scope") or {}).get("name") or "")) if w]
    text = " ".join([_wq_text(A.get("question")), said])
    def case(w):
        hit = re.search(r"\b" + re.escape(w) + r"\b", text, re.I)
        if hit and hit.group(0) != hit.group(0).lower(): return hit.group(0)
        return w.upper() if len(w) <= 3 and w.isalpha() and w.lower() not in WQ_SMALL else w
    if words: return " ".join(case(w) for w in words)
    return _wq_text(d["meta"].get("useCase"))


def _wq_verticals(row):
    out = []
    for h in (row or {}).get("how") or []:
        v = WQ_HOW.get(_wq_text(h).lower())
        if v and v not in out: out.append(v)
    return out


def _wq_canon(u):
    return re.sub(r"/+$", "", str(u or "").replace("/en-us/", "/", 1)).lower()


def webiq_playground(d, W, V):
    """iqx.webiq.playground: one card per Web IQ vertical, each with a sample query written from this demo (its Web IQ question,
    the research and news agents' asks, the topic, the organization's public name and the page Browse reads), what to look for
    and where the demo uses it; plus the verticals each agent calls. Deterministic: the same spec gives the same cards. An
    authored iqx.webiq.playground.queries[vertical] replaces a derived query; a link out only, the demo never calls Web IQ."""
    if not isinstance(V, dict) or not V.get("verticals"): return
    A = W.get("ask") if isinstance(W.get("ask"), dict) else {}
    U = W.get("used") if isinstance(W.get("used"), dict) else {}
    rows = [r for r in U.get("rows") or [] if isinstance(r, dict)]
    caps = {c.get("k"): _wq_text(c.get("here")) for c in W.get("caps") or [] if isinstance(c, dict)}
    own = W.get("playground") if isinstance(W.get("playground"), dict) else {}
    mine = own.get("queries") if isinstance(own.get("queries"), dict) else {}
    M = d.get("meta") or {}
    q_auto = _wq_question(A.get("question"))
    live = [r for r in rows if not r.get("opt") and not re.match(r"the same\b", _wq_text(r.get("asks")), re.I)]
    nrow = next((r for r in live if "news" in _wq_verticals(r)), None)
    topic = _wq_topic(d, A, " ".join([_wq_text(r.get("asks")) for r in rows] + list(caps.values())), (nrow or {}).get("asks"))
    research = next((r for r in live if {"Auto Advanced", "Browse"} & {_wq_text(h) for h in r.get("how") or []}), None) or (live[0] if live else {})
    q_web = _wq_text(research.get("asks")).rstrip(".")
    if len(q_web.split()) < 4: q_web = q_auto
    q_news = re.sub(r"\s+\?$", "?", WQ_SINCE.sub("", _wq_text((nrow or {}).get("asks"))))
    if not (q_news and re.match(r"(?:Did|Has|Have|Was|Were|Is there|Are there|Any)\b", q_news) and re.search(r"\s[A-Z]", q_news) and not WQ_LEANS.search(q_news)):
        q_news = f"Latest news on {topic}"
    org = re.sub(r"^The\s+", "", _wq_text(M.get("customerShort") or M.get("customer")))
    url = _wq_text((A.get("browse") or {}).get("url"))
    if not re.match(r"https?://[^\s/]+\.[^\s]+$", url):
        inc = [x for x in (A.get("scope") or {}).get("include") or [] if re.match(r"^[\w.-]+\.[a-z]{2,}(/\S*)?$", str(x))]
        url = f"https://{inc[0]}" if inc else ""
    Q = {"auto": q_auto, "web": q_web, "news": q_news, "images": f"{topic} infographic", "videos": f"{topic} explained", "places": f"{org} locations", "browse": q_web}
    for k, v in mine.items():
        if k in Q and _wq_text(v): Q[k] = _wq_text(v)
    if _wq_text(mine.get("url")): url = _wq_text(mine["url"])
    by = {}
    for r in rows:
        for v in _wq_verticals(r):
            by.setdefault(v, [])
            if _wq_text(r.get("who")) and _wq_text(r.get("who")) not in by[v]: by[v].append(_wq_text(r.get("who")))
    here = {"auto": caps.get("auto"), "web": caps.get("scope"), "news": caps.get("news"), "browse": caps.get("browse"), "places": caps.get("places")}
    tests = []
    for x in V["verticals"]:
        k = x["k"]
        if k == "browse" and not url: continue
        t = {"k": k, "name": x["name"], "d": x["d"], "field": x["field"], "q": Q.get(k) or q_auto, "look": x["look"], "here": here.get(k) or "", "by": by.get(k, [])}
        if k == "browse": t["url"] = url
        if x.get("tip"): t["tip"] = x["tip"]
        tests.append(t)
    names = {_wq_text(a.get("name")).lower(): a for a in (d.get("scenario") or {}).get("agents") or []}
    agents, seen = [], set()
    for r in rows:
        a = names.get(_wq_text(r.get("who")).lower())
        if a and a["id"] not in seen and _wq_verticals(r):
            seen.add(a["id"]); agents.append({"id": a["id"], "verticals": _wq_verticals(r), "advanced": "Auto Advanced" in {_wq_text(h) for h in r.get("how") or []}})
    for a in (d.get("scenario") or {}).get("agents") or []:
        if "web" in (a.get("iq") or []) and a["id"] not in seen:
            seen.add(a["id"]); agents.append({"id": a["id"], "verticals": ["auto"], "advanced": False})
    P = {k: _copy.deepcopy(v) for k, v in V.items() if k not in ("verticals", "learn")}
    P.update({"topic": topic, "tests": tests, "agents": agents})
    if mine: P["queries"] = mine
    W["playground"] = P
    views = W.get("views") if isinstance(W.get("views"), list) else None
    if views is not None and not any(isinstance(v, list) and v and v[0] == "try" for v in views):
        views.append(["try", V.get("view") or "Test it in the Playground"])


def webiq_learn(X, V):
    """The Web IQ Playground and the Web IQ page lead the Web IQ tab's Learn list in every demo, also when the spec carries its own list."""
    L = ((X.get("learn") or {}).get("web")) if isinstance(X.get("learn"), dict) else None
    if not isinstance(L, dict) or not isinstance(L.get("items"), list) or not isinstance(V, dict): return
    have = {_wq_canon(i.get("u")) for i in L["items"] if isinstance(i, dict)}
    L["items"][:0] = [_copy.deepcopy(i) for i in V.get("learn") or [] if _wq_canon(i.get("u")) not in have]


def fill_iqx(d, edition="cx"):
    """Fill the generic parts of the Microsoft IQ layer so the model never writes them, and derive what can be derived.
    Anything the model wrote wins. Every section stays optional: a missing section hides its view, it never breaks the demo."""
    DEF = _iqx_defaults(); X = d.get("iqx")
    if not isinstance(X, dict): X = d["iqx"] = {}
    for k, v in DEF.items():
        if not k.startswith("_") and k not in X: X[k] = _copy.deepcopy(v)
    webiq_learn(X, DEF.get("_webiqPlayground"))
    used = {FQ_KIND.get(str(s.get("kind", "")).lower()) for s in (d.get("foundryIQ") or {}).get("sources") or []}
    FQ = X.get("fqSources")
    if isinstance(FQ, dict):
        for g in FQ.get("groups", []):
            for r in g.get("rows", []):
                if "hereFixed" not in r: r["here"] = r.get("n") in used
                r.pop("ga", None)  # no release status on screen in either edition
        FQ.pop("gaNote", None); FQ.pop("showGA", None)
    E = X.get("estate")
    if isinstance(E, dict):
        H = E.setdefault("hist", {})
        H.setdefault("platform", "Databricks"); H.setdefault("label", "Historical analytics lakehouse")
        H.setdefault("options", _copy.deepcopy(HIST_OPTIONS))
        if not H.get("logo"): H["logo"] = dict((o[0], o[1]) for o in H["options"]).get(H["platform"], "")
        O = E.setdefault("onelake", {})
        if "engines" not in O and DEF.get("_engines"): O["engines"] = _copy.deepcopy(DEF["_engines"])
        if E["hist"].get("platform"): _sub_hist(d, str(E["hist"]["platform"]))
    ON = X.get("onto")
    if isinstance(ON, dict):  # every list the ontology studio reads exists, so a missing one empties a view instead of breaking the tab
        for k in ("models", "entities", "relations", "metrics", "sources", "rules", "steps"):
            if not isinstance(ON.get(k), list): ON[k] = []
        for m in ON["models"]:
            if isinstance(m, dict) and not isinstance(m.get("tables"), list): m["tables"] = []
    P = X.get("plugin") or {}
    tbs = (d.get("architecture") or {}).get("toolboxes") or []
    for i, t in enumerate(tbs):
        tools = t.get("tools") or []
        t.setdefault("auth", "Microsoft Entra ID, as the signed-in person")
        t.setdefault("version", "Version 1 · default")
        t.setdefault("guardrail", "Guardrails on every tool call" + ("; approval on actions that change records" if any(x.get("approval") for x in tools) else ""))
        t.setdefault("search", "On: agents find the tool they need by search")
        if "skills" not in t:
            if i == 0 and len(tbs) > 1: t["skills"] = _copy.deepcopy(ORG_SKILLS)
            elif P.get("skills"): t["skills"] = [{"name": s.get("name", ""), "desc": s.get("desc", ""), "v": P.get("version", "1.0")} for s in P["skills"][:2]]
    W = X.get("webiq")
    if isinstance(W, dict):
        for k in ("pricing", "status"):
            W.pop(k, None)
        webiq_playground(d, W, DEF.get("_webiqPlayground"))
    R = X.get("rubrics")
    if isinstance(R, dict):
        for r in R.get("items") or []:
            if isinstance(r, dict) and r.get("judge"): r["judge"] = model_family(r["judge"])
    if edition == "cx":
        X.pop("review", None)
        # Rules 10 and 14 of the customer edition: no speed, accuracy or savings figures about Microsoft products and no
        # comparisons with other services, so the published-test figures of the reference example never reach the screen.
        strip_perf_claims(X)
    # Build and deploy this team with the Foundry Agentic Loop plugin (both editions): the two prompts are written from
    # this scenario's agents, contracts, toolboxes and knowledge every time the demo is built, never by hand.
    AL = X.get("agenticLoop")
    if isinstance(AL, dict) and not (AL.get("prompts") or {}).get("rapid"):
        try:
            AL["prompts"] = {m: build_prompt(d, m) for m in ("rapid", "sdd")}
        except (KeyError, TypeError, ValueError, AttributeError):
            AL["prompts"] = {}
    return d


def check_iqx(d, edition="cx"):
    """Light checks for the Microsoft IQ layer. Errors name the field; warnings say which view will be hidden or simplified."""
    errs, warns = [], []
    X = d.get("iqx") or {}; SCH = (_iqx_defaults().get("_schema") or {})
    T = {"dict": dict, "list": list, "str": str, "num": (int, float), "bool": bool}
    for sec, keys in SCH.items():
        if sec not in X: continue
        v = X[sec]
        if not isinstance(v, dict) and keys: errs.append(f"iqx.{sec}: should be an object"); continue
        miss = [k for k in keys if k not in v]
        for k, t in keys.items():
            if k in v and t in T and v[k] is not None and not isinstance(v[k], T[t]): errs.append(f"iqx.{sec}.{k}: should be {t}, found {type(v[k]).__name__}")
        if miss and len(miss) > len(keys) / 2: warns.append(f"iqx.{sec}: missing {', '.join(miss[:6])}{'…' if len(miss) > 6 else ''}; the view may be simplified")
    for sec in ("plugin", "estate", "onto", "kgraph", "loop", "webiq", "rubrics", "kgHow", "ontoEx", "orgIQ"):
        if sec not in X: warns.append(f"iqx.{sec} is not set: its view is hidden or uses the classic layout (see references/data-schema.md)")
    P = X.get("plugin")
    if isinstance(P, dict):
        for i, s in enumerate(P.get("skills") or []):
            if not s.get("name") or not s.get("desc"): errs.append(f"iqx.plugin.skills[{i}]: needs name and desc")
    R = X.get("rubrics")
    if isinstance(R, dict):
        for i, r in enumerate(R.get("items") or []):
            for j, dm in enumerate(r.get("dims") or []):
                w = dm.get("weight")
                if w is not None and (not isinstance(w, int) or not 1 <= w <= 10): errs.append(f"iqx.rubrics.items[{i}].dims[{j}].weight: a whole number from 1 to 10")
    L = X.get("loop")
    oa = {a["id"]: a for a in d["scenario"]["agents"]}.get((d.get("optimizer") or {}).get("agentId"))
    if isinstance(L, dict) and L.get("slug") and oa:
        sl = lambda s: re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
        got, own = sl(L["slug"]), {sl(oa["name"]), sl(oa["id"])}
        if not any(o and (o == got or o in got or got in o) for o in own):
            errs.append(f"iqx.loop.slug '{L['slug']}' names a different agent than optimizer.agentId '{oa['id']}' ({oa['name']}): the optimizer heading, its runtime and model chips and its scores must describe one agent; use '{sl(oa['name'])}' or point optimizer.agentId at that agent")
    E = X.get("estate")
    hist_ok = isinstance(E, dict) and isinstance(E.get("hist"), dict) and bool(E["hist"].get("platform"))
    for p, s in _walk_strings(d):
        p = p.lstrip(".")
        if "{hist}" in s and not (hist_ok and p.startswith(HIST_LIVE)): errs.append(f"{p}: uses {{hist}} but iqx.estate.hist.platform is not set")
    WQ = X.get("webiq")
    if isinstance(WQ, dict) and isinstance(WQ.get("ask"), dict):  # How it answers draws every one of these; a missing list empties or breaks the view
        A = WQ["ask"]; need = [k for k in ("kept", "tools", "types", "passes", "evidence") if not isinstance(A.get(k), list) or not A.get(k)]
        need += [f"scope.{k}" for k in ("include", "out") if not isinstance((A.get("scope") or {}).get(k), list)]
        need += ["answer.parts"] if not isinstance((A.get("answer") or {}).get("parts"), list) else []
        need += ["browse"] if not isinstance(A.get("browse"), dict) else []
        if need: errs.append(f"iqx.webiq.ask: missing {', '.join(need)}; copy the whole ask object (with browse and answer) from assets/example-demo.json, then replace every value")
    ON = X.get("onto")
    if isinstance(ON, dict):
        for i, m in enumerate(ON.get("models") or []):
            if isinstance(m, dict) and not m.get("tables"): warns.append(f"iqx.onto.models[{i}].tables: empty; the semantic model shows no tables in the ontology studio")
    LS = E.get("landscape") if isinstance(E, dict) else None
    if isinstance(LS, dict):  # the current landscape places each model over its dashboards and draws the lines between them
        nm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\bsemantic model\b", " ", str(s or "").lower())).strip()
        Ms = [m for m in LS.get("models") or [] if isinstance(m, dict)]
        for i, dsh in enumerate(LS.get("dashboards") or []):
            ref = (dsh or {}).get("model")
            if any(m.get("id") == ref for m in Ms): continue
            hit = next((m["id"] for m in Ms if nm(ref) and (nm(m.get("name")) == nm(ref) or nm(m.get("name")).startswith(nm(ref)) or nm(ref).startswith(nm(m.get("name")) or "\0"))), None)
            if hit: warns.append(f"iqx.estate.landscape.dashboards[{i}].model: '{ref}' is a model name; use the model id '{hit}'")
            else: errs.append(f"iqx.estate.landscape.dashboards[{i}].model: '{ref}' is not the id of a model in iqx.estate.landscape.models ({', '.join(str(m.get('id')) for m in Ms)}); the landscape cannot connect this dashboard to its model")
        for i, m in enumerate(Ms):
            mo = m.get("mode") or [""]
            if re.search(r"direct ?lake", str(mo[0]), re.I): warns.append(f"iqx.estate.landscape.models[{i}].mode[0]: '{mo[0]}' is the OneLake state; the current landscape shows how the model reads today (Import or DirectQuery), with Direct Lake in mode[1]")
    for p, s in _walk_strings(X, "iqx"):
        if "[Add" in s or "[Write" in s or "TODO" in s: errs.append(f"{p}: still has a placeholder")
        if STATUS_WORDS.search(s) and not p.startswith("iqx.learn"): warns.append(f"{p}: release status words belong in the {'Demo Guide' if edition == 'cx' else 'Seller Prep Guide (Section M)'}, not on screen")
        if edition == "cx" and PERF_CLAIM.search(s) and re.search(r"\d", s) and not p.startswith(("iqx.learn", "iqx.loop", "iqx.rubrics", "iqx.harness", "iqx.agenticLoop")) and "Microsoft" in s: warns.append(f"{p}: looks like a speed or accuracy figure about a Microsoft product; the customer edition shows none (rule 14)")
    return errs, warns

HERE_EDITION = os.path.join(HERE, "edition.json")
def edition():
    for a in sys.argv:
        if a.startswith("--edition="): return a.split("=", 1)[1]
    if bundle().get("edition"): return bundle()["edition"]
    try: return json.loads(_read(HERE_EDITION)).get("edition", "cx")
    except Exception: return "cx"

LOGO_MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
def embed_logo(d, path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in LOGO_MIME: sys.exit(f"--logo: use an SVG, PNG, JPEG or WebP file, not {ext or 'a file without an extension'}")
    raw = _read(path, "rb")
    d.setdefault("meta", {}).setdefault("brand", {})["logo"] = f"data:{LOGO_MIME[ext]};base64," + base64.b64encode(raw).decode("ascii")

ENGINE_JS = ("app.js", "iq-plus.js", "iq-team.js", "iq-hiw.js")
ENGINE_CSS = ("style.css", "iq-plus.css", "iq-team.css", "iq-hiw.css")

def engine():
    """The page's CSS and JavaScript. The skill ships them as engine.js and the `css` text in iqx-data.json (the four layers
    already in order); a working copy with the separate files gives the same result."""
    inline = lambda v: json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    data = "var IQX_LEARN = " + inline(asset_json("learnCatalog", "learn-catalog.json")) + ";\nvar IQX_TOPICS = " + inline(asset_json("learnTopics", "learn-topics.json")) + ";\n"
    if os.path.exists(os.path.join(HERE, "engine.js")):
        css = bundle()["css"] if "css" in bundle() else _read(os.path.join(HERE, "engine.css"))
        js = _read(os.path.join(HERE, "engine.js"))
        if "/*__IQ_DATA__*/" not in js: sys.exit("engine.js is missing the /*__IQ_DATA__*/ hook; reinstall the skill package")
        return css, js.replace("/*__IQ_DATA__*/", data, 1)
    css = "\n".join(_read(os.path.join(HERE, f)) for f in ENGINE_CSS)
    js = _read(os.path.join(HERE, "app.js"))
    plus = "\n".join(_read(os.path.join(HERE, f)) for f in ENGINE_JS[1:])
    if "/*__IQ_PLUS__*/" not in js: sys.exit("app.js is missing the /*__IQ_PLUS__*/ hook; reinstall the skill package")
    return css, js.replace("/*__IQ_PLUS__*/", data + plus)

def account_brief_errors(data_path, d):
    """An account brief beside demo.json (scaffold.py --account-brief copies it there) is Microsoft Confidential. The demo is shown to
    the customer, so it carries none of the brief's usage numbers, archetype, TPID, MSX ids or Work IQ content."""
    p = os.path.join(os.path.dirname(os.path.abspath(data_path)), "account-brief.json")
    if not os.path.exists(p): return []
    import account_brief
    return [f"the demo carries internal content from account-brief.json ({w}: {v!r}); the demo is shown to the customer, so take it out of demo.json"
            for w, v in account_brief.leaks(json.loads(_read(p)), json.dumps(d, ensure_ascii=False))]

def build(data_path, out_path, check_only=False):
    ed = edition(); d = normalize_orchestration(relabel(json.loads(_read(data_path))))
    if "--logo" in sys.argv:
        k = sys.argv.index("--logo")
        if k + 1 >= len(sys.argv): sys.exit("--logo needs a file path")
        embed_logo(d, sys.argv[k + 1])
    d.setdefault("meta", {})["edition"] = ed
    d = fill_iqx(d, ed)
    errs, warns = validate(d)
    ie, iw = check_iqx(d, ed); errs += ie; warns += iw
    errs += account_brief_errors(data_path, d)
    ge, gw, rows = quality_gate(d, ed); warns += gw
    for w in warns: print("WARN:", w)
    ready = print_scorecard(rows, ed, errors=len(errs))
    if errs:
        for e in errs: print("ERROR:", e)
        sys.exit(1)
    if ge:
        for e in ge: print("ERROR (completeness):", e)
        if "--draft" not in sys.argv: sys.exit(1)
        print("DRAFT: written for review only. The experience is incomplete; do not share it.")
    vals = {k: value_of(d, k) for k in SCENARIOS}; tb = lane_totals(d["impact"]["beforeAfter"]["today"]); ta = lane_totals(d["impact"]["beforeAfter"]["agents"])
    print("computed value (quote these, never your own arithmetic): " + " · ".join(f"{k} {money(vals[k]['annual'])}" for k in SCENARIOS) + f" per year; expected {int(half_up(vals['expected']['hours'] / 10)) * 10:,} hours returned")
    print(f"computed before and after: elapsed {tb['elapsed']:g} -> {ta['elapsed']:g} min · hands-on {tb['hands']:g} -> {ta['hands']:g} min · handoffs {tb['handoffs']} -> {ta['handoffs']} · systems {tb['systems']} -> {ta['systems']}")
    if check_only:
        print("checked", data_path, "- no errors" if ready else "- completeness gate failed")
        if out_path: print(f"--check: {out_path} was not written; run again without --check to build it")
        return
    shell = bundle().get("shell") or _read(os.path.join(HERE, "shell.html"))
    css, js = engine()
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    html = (shell.replace("__CSS__", css).replace("__JS__", js)
                 .replace("__TITLE__", f"{d['meta']['appName']} · {d['meta']['customer']}")
                 .replace("__DATA__", data))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out_path, len(html.encode("utf-8")), "bytes")

if __name__ == "__main__":
    skip = set()
    if "--logo" in sys.argv: skip.add(sys.argv.index("--logo") + 1)
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and i not in skip]
    if not args or ("--check" not in sys.argv and len(args) < 2): sys.exit(__doc__)
    build(args[0], args[1] if len(args) > 1 else None, check_only="--check" in sys.argv)

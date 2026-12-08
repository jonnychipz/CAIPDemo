"""Discovery brief tools for the iq-use-case-discovery skill. Python 3 standard library only.

python3 discovery.py new --org "Organization" --role "Role" --out discovery-brief.json [--days 30] [--mode work-iq|interview|fixture]
python3 discovery.py score discovery-brief.json                 each pattern's strength; each use case's factors, score and rank;
                                                                each semantic model's Copilot readiness
python3 discovery.py check discovery-brief.json [--partial]     the schema, the links between ids and the privacy rules
python3 discovery.py report discovery-brief.json discovery-report.html    the interactive report (checks first)
python3 discovery.py prompt discovery-brief.json [--use-case u2]          the prompt for the iq-experience-builder skill
python3 discovery.py skills discovery-brief.json starter-skills [--use-case u1] [--generic]
                                                                the starter skills as folders, one SKILL.md each, ready to upload;
                                                                also reads the starter-skills JSON the report copies after edits

It reads and writes only the files you name. check and report exit with 1 when they find an ERROR. Never do the
scoring arithmetic yourself: run score and quote what it prints."""
import argparse
import copy
import datetime
import difflib
import html
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KIND = "microsoft-iq-discovery-brief"
LABEL = "Suggestions drawn from patterns, not measurements"
STAGES = ["today", "copilot", "agent", "team", "plugin"]
STAGE_TITLES = {"today": "Today", "copilot": "Microsoft 365 Copilot with Work IQ", "agent": "One agent",
                "team": "A team of agents with a human decision", "plugin": "A business plugin, governed with Microsoft Agent 365"}
EXPERIENCES = ["console", "copilot", "teams", "website", "voice"]
FREQ_CUTS, EFFORT_CUTS, PEOPLE_CUTS = (4, 12, 30, 60), (2, 5, 10, 20), (2, 3, 4, 6)
DEFAULT_SOURCES = {"work-iq": ["Sent mail: subjects and dates", "Teams chats you sent", "Calendar: recurring meetings", "Planner tasks",
                               "Documents you can open: titles, kinds and labels", "SharePoint sites and libraries you open: names and counts",
                               "Excel workbooks you edit again and again: titles and how often",
                               "Power BI semantic models you use: names and whether Copilot can answer from them", "Systems named in your work"],
                   "interview": ["What you told me", "Examples you pasted, converted into themes"],
                   "fixture": ["Invented test data"]}
DEFAULT_EXCLUDED = ["Message and document bodies", "Items labeled Highly Confidential", "HR, medical, legal-privileged and personal items",
                    "Private calendar items", "The data inside semantic models: names and settings only"]
# starter skills: one SKILL.md template for discovery.py, the report and the Demo Guide (see references/brief-schema.md)
SKILLS_KIND = "microsoft-iq-starter-skills"
DESCRIPTION_MAX = 1000  # publishing a plugin rejects longer skill descriptions (TooLongDescription)
SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
IQ_LABELS = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ", "connector": "connectors", "plugin": "the business plugin"}
WHERE_LABELS = {"copilot-chat": "Microsoft 365 Copilot Chat", "cowork": "Copilot Cowork", "plugin": "the business plugin"}
STATUS_LABELS = {"ready": "ready for Copilot", "needs-prep": "Copilot can use it; needs prep for AI", "to-check": "Copilot access to check",
                 "not-available": "not available to Copilot"}
DEFAULT_GUARDRAIL = "You review every draft before anything is sent or changed."

# privacy rules (see SKILL.md, Privacy and trust)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w-])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?![\w-])")
URL = re.compile(r"https?://[^\s\"')]+", re.I)
TENANT = re.compile(r"sharepoint\.com|sharepoint-df|\.sharepoint\.|onedrive\.|1drv\.ms|teams\.microsoft\.com|teams\.cloud\.microsoft|outlook\.(office|live|cloud)|office\.com|loop\.microsoft|\.crm\d*\.dynamics\.com|powerbi\.com/groups|fabric\.microsoft\.com/groups", re.I)
GRAPH_ID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|\bAA[MQ]k[A-Za-z0-9_=-]{20,}|\b19:[A-Za-z0-9_-]{10,}@thread", re.I)
QUOTED = re.compile(r"[\"\u201c\u201d\u201e]([^\"\u201c\u201d\u201e]{1,400})[\"\u201c\u201d\u201e]|\u2018([^\u2018\u2019]{1,400})\u2019")
SENSITIVE = re.compile(r"performance improvement plan|disciplinary|grievance|harass|sick leave|medical leave|maternity|paternity|pregnan|divorce|"
                       r"immigration status|visa status|termination of employment|layoff list|attorney[- ]client|privileged (?:and|&) confidential|"
                       r"legal hold|diagnos(?:is|ed) of|health condition|salary of|bank account|social security|passport number|home address", re.I)
SOFT = re.compile(r"\b(salary|salaries|compensation|payroll|lawsuit|litigation|HR case|medical record)\b", re.I)
ROLE_WORDS = set("""manager engineer director lead leader leads team buyer analyst specialist officer owner coordinator planner supervisor
inspector agent supplier customer client vendor partner contact auditor head chief vp president admin administrator assistant
representative rep consultant controller accountant clerk technician operator executive staff member members board committee group
department office desk advisor adviser architect developer designer nurse physician doctor clinician counsel lawyer recruiter scientist
steward champion sponsor stakeholder approver reviewer requester user users employee employees colleague peer investor broker underwriter
adjuster associate principal seller marketer strategist program project product service operations finance procurement sales support
quality legal security it hr plant production category account delivery external internal manufacturing incoming new senior junior
regional global field site store branch line shift crew reception front frontline everyone people management leadership owners""".split())
ROLE_FIELDS = re.compile(r"^\$\.(persona\.(role|reportsTo)|patterns\[\d+\]\.roles\[\d+\]|signals\.meetings\.recurring\[\d+\]\.roles\[\d+\]|"
                         r"chosen\.(process\.today\[\d+\]\.who|kpis\[\d+\]\.owner|approvals\[\d+\]\.who|plugin\.owner))$")
NAME_LIKE = re.compile(r"^(?:Dr\.?\s|Mr\.?\s|Ms\.?\s|Mrs\.?\s)?[A-Z][a-z\u00e0-\u00ff'\u2019-]+(?:\s[A-Z][a-z\u00e0-\u00ff'\u2019-]+){1,2}$")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(obj, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


SCHEMA = load(os.path.join(HERE, "brief.schema.json"))


# ---------- the schema (the subset of JSON Schema that brief.schema.json uses) ----------

def _is(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
            "integer": isinstance(v, int) and not isinstance(v, bool), "boolean": isinstance(v, bool), "null": v is None,
            "number": isinstance(v, (int, float)) and not isinstance(v, bool)}[t]


def _kind(v):
    return next(t for t in ("null", "boolean", "integer", "number", "string", "array", "object") if _is(v, t))


def validate(inst, schema, path="$", out=None):
    out = [] if out is None else out
    if "$ref" in schema:
        sub = dict(SCHEMA["$defs"][schema["$ref"].split("/")[-1]])
        sub.update({k: v for k, v in schema.items() if k != "$ref"})
        return validate(inst, sub, path, out)
    if "const" in schema and inst != schema["const"]:
        out.append(f"{path}: must be {json.dumps(schema['const'], ensure_ascii=False)}")
        return out
    if "enum" in schema and inst not in schema["enum"]:
        out.append(f"{path}: {json.dumps(inst, ensure_ascii=False)} is not one of: {', '.join(map(str, schema['enum']))}")
        return out
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is(inst, t) for t in types):
            out.append(f"{path}: expected {' or '.join(types)}, found {_kind(inst)}")
            return out
    if isinstance(inst, str):
        if len(inst) < schema.get("minLength", 0):
            out.append(f"{path}: required (empty)")
        if len(inst) > schema.get("maxLength", 10 ** 9):
            out.append(f"{path}: {len(inst)} characters; keep it to {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            out.append(f"{path}: {inst!r} does not match {schema['pattern']}")
    if _is(inst, "number"):
        if "minimum" in schema and inst < schema["minimum"]:
            out.append(f"{path}: {inst} is below {schema['minimum']}")
        if "maximum" in schema and inst > schema["maximum"]:
            out.append(f"{path}: {inst} is above {schema['maximum']}")
        if "exclusiveMinimum" in schema and inst <= schema["exclusiveMinimum"]:
            out.append(f"{path}: must be more than {schema['exclusiveMinimum']}")
    if isinstance(inst, list):
        if len(inst) < schema.get("minItems", 0):
            out.append(f"{path}: {len(inst)} items; at least {schema['minItems']}")
        if len(inst) > schema.get("maxItems", 10 ** 9):
            out.append(f"{path}: {len(inst)} items; at most {schema['maxItems']}")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in inst}) != len(inst):
            out.append(f"{path}: each item once")
        if "items" in schema:
            for i, v in enumerate(inst):
                validate(v, schema["items"], f"{path}[{i}]", out)
    if isinstance(inst, dict):
        props = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in inst:
                out.append(f"{path}.{k}: required")
        for k, v in inst.items():
            if k in props:
                validate(v, props[k], f"{path}.{k}", out)
            elif schema.get("additionalProperties") is False:
                hint = difflib.get_close_matches(k, list(props), n=1)
                out.append(f"{path}.{k}: unknown field" + (f" (did you mean {hint[0]}?)" if hint else f" (allowed: {', '.join(props)})"))
    return out


# ---------- scoring ----------

def bucket(x, cuts):
    return 1 + sum(1 for c in cuts if x >= c)


def half_up(x):
    return int(math.floor(x + 0.5))


def pattern_strength(p):
    per = float(p.get("perMonth") or 0)
    return half_up((bucket(per, FREQ_CUTS) + bucket(per * float(p.get("minutesEach") or 0) / 60, EFFORT_CUTS)) / 2)


def copilot_status(c):
    """A semantic model's readiness from its four checks: not-available when neither Copilot Chat nor Copilot in Power BI can use
    it; ready when one can and it is approved or prepared for AI; needs-prep when one can and it is neither; to-check otherwise."""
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


def models_of(b):
    return ((b.get("signals") or {}).get("semanticModels") or {}).get("items") or []


def content_of(b):
    return ((b.get("signals") or {}).get("content") or {}).get("items") or []


def score_brief(b):
    """Writes strength into each pattern; factors, evidenceTotal, perMonth, hoursPerMonth, score and rank into each use case; and
    copilot.status into each semantic model."""
    for m in models_of(b):
        if isinstance(m, dict) and isinstance(m.get("copilot"), dict):
            m["copilot"]["status"] = copilot_status(m["copilot"])
    P = {p.get("id"): p for p in b.get("patterns") or []}
    for p in P.values():
        p["strength"] = pattern_strength(p)
    for u in b.get("useCases") or []:
        ps = [P[i] for i in u.get("patterns") or [] if i in P]
        per = sum(float(p.get("perMonth") or 0) for p in ps)
        hours = sum(float(p.get("perMonth") or 0) * float(p.get("minutesEach") or 0) for p in ps) / 60
        roles = {r.strip().lower() for p in ps for r in p.get("roles") or [] if isinstance(r, str) and r.strip()}
        R = u.get("ratings") or {}
        f = {"frequency": bucket(per, FREQ_CUTS), "effort": bucket(hours, EFFORT_CUTS), "people": bucket(len(roles), PEOPLE_CUTS),
             "data": int((R.get("data") or {}).get("value") or 1), "approval": int((R.get("approval") or {}).get("value") or 1),
             "value": int((R.get("value") or {}).get("value") or 1)}
        u["factors"] = f
        u["evidenceTotal"] = sum(int(v or 0) for p in ps for v in (p.get("evidence") or {}).values())
        u["perMonth"] = round(per, 1)
        u["hoursPerMonth"] = round(hours, 1)
        u["score"] = half_up(20 * math.prod(max(1, min(5, v)) for v in f.values()) ** (1 / 6))
    order = sorted(b.get("useCases") or [], key=lambda u: (-u.get("score", 0), -u.get("evidenceTotal", 0), u.get("id", "")))
    for i, u in enumerate(order, 1):
        u["rank"] = i
    return b


COMPUTED = ("factors", "evidenceTotal", "perMonth", "hoursPerMonth", "score", "rank")


# ---------- the checks ----------

def strings(o, path="$"):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from strings(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from strings(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o


def privacy(b):
    errs, warns = [], []
    for path, s in strings(b):
        if path.endswith(".label") and path != "$.label":
            continue
        if EMAIL.search(s):
            errs.append(f"{path}: an email address; describe the person by role and leave addresses out")
        if PHONE.search(s):
            errs.append(f"{path}: a phone number; leave it out")
        for u in URL.findall(s):
            if TENANT.search(u):
                errs.append(f"{path}: a link into your Microsoft 365 tenant ({u[:60]}); name the site or library instead")
            else:
                warns.append(f"{path}: a link ({u[:60]}); keep only public pages")
        if GRAPH_ID.search(s):
            errs.append(f"{path}: a message, chat or item id; keep ids in memory only")
        for m in QUOTED.finditer(s if not path.startswith("$.skills[") else ""):  # a skill's trigger phrases are requests, not quotes from messages
            words = len((m.group(1) or m.group(2) or "").split())
            if words > 6:
                errs.append(f"{path}: a quote of {words} words; paraphrase, or quote six words at most")
        if SENSITIVE.search(s):
            errs.append(f"{path}: mentions {SENSITIVE.search(s).group(0)!r}: skip HR, medical, legal-privileged and personal items and count them in run.skipped.sensitive")
        elif path.startswith("$.signals") and SOFT.search(s):
            warns.append(f"{path}: mentions {SOFT.search(s).group(0)!r}: make sure it is a process theme, not one person's item")
        if ROLE_FIELDS.match(path) and NAME_LIKE.match(s.strip()) and not any(w.strip("()").lower() in ROLE_WORDS for w in re.split(r"[\s/,-]+", s)):
            warns.append(f"{path}: {s!r} looks like a person's name; use a role")
    for k in ("cue",):
        for path, s in strings(b):
            if path.endswith("." + k) and len(s.split()) > 6:
                errs.append(f"{path}: {len(s.split())} words; six at most")
    for path, s in strings(b):
        if re.search(r"\.painWords\[\d+\]$", path) and len(s.split()) > 6:
            errs.append(f"{path}: {len(s.split())} words; six at most")
    return errs, warns


def _ids(items, key="id"):
    return [x.get(key) for x in items if isinstance(x, dict)]


def check_brief(b, partial=False):
    errs = validate(b, SCHEMA)
    warns = []
    if not isinstance(b, dict):
        return errs, warns
    if not partial and "chosen" not in b:
        errs.append("$.chosen: required: complete the brief for the use case the person chose (or run check --partial before they choose)")
    S = b.get("signals") or {}
    M, R, K = models_of(b), content_of(b), [k for k in b.get("skills") or [] if isinstance(k, dict)]
    groups = {"mail": _ids((S.get("mail") or {}).get("clusters") or []), "chat": _ids((S.get("chat") or {}).get("clusters") or []),
              "meetings": _ids((S.get("meetings") or {}).get("recurring") or []), "tasks": _ids((S.get("tasks") or {}).get("clusters") or []),
              "documents": _ids((S.get("documents") or {}).get("items") or []), "systems": _ids(S.get("systems") or []),
              "patterns": _ids(b.get("patterns") or []), "useCases": _ids(b.get("useCases") or []),
              "semantic models": _ids(M), "content": _ids(R), "skills": _ids(K)}
    for g, ids in groups.items():
        dup = sorted({i for i in ids if ids.count(i) > 1 and i})
        if dup:
            errs.append(f"{g}: duplicate id {', '.join(dup)}")
    for i, x in enumerate(groups["mail"]):
        if isinstance(x, str) and not x.startswith("m"):
            errs.append(f"$.signals.mail.clusters[{i}].id: mail clusters use m1, m2, ...")
    for i, x in enumerate(groups["chat"]):
        if isinstance(x, str) and not x.startswith("c"):
            errs.append(f"$.signals.chat.clusters[{i}].id: chat clusters use c1, c2, ...")
    signal_ids = set(groups["mail"] + groups["chat"] + groups["meetings"] + groups["tasks"] + groups["documents"])
    systems, patterns, cases = set(groups["systems"]), set(groups["patterns"]), set(groups["useCases"])
    models, content = set(groups["semantic models"]), set(groups["content"])
    for i, p in enumerate(b.get("patterns") or []):
        for s in p.get("systems") or []:
            if s not in systems: errs.append(f"$.patterns[{i}].systems: unknown system {s}")
        for s in p.get("signals") or []:
            if s not in signal_ids: errs.append(f"$.patterns[{i}].signals: unknown signal {s}")
        if not any((p.get("evidence") or {}).values()):
            errs.append(f"$.patterns[{i}].evidence: every pattern needs evidence counts")
    used = set()
    for i, u in enumerate(b.get("useCases") or []):
        for s in u.get("patterns") or []:
            used.add(s)
            if s not in patterns: errs.append(f"$.useCases[{i}].patterns: unknown pattern {s}")
        for s in u.get("systems") or []:
            if s not in systems: errs.append(f"$.useCases[{i}].systems: unknown system {s}")
        st = [e.get("stage") for e in u.get("evolution") or [] if isinstance(e, dict)]
        if st and st != STAGES:
            errs.append(f"$.useCases[{i}].evolution: the five stages in order: {', '.join(STAGES)} (found {', '.join(map(str, st))})")
        fit = [k for k, v in (u.get("iq") or {}).items() if v]
        if len(fit) < 2:
            warns.append(f"$.useCases[{i}].iq: only {len(fit)} IQ fits; most use cases draw on two or more")
        G = u.get("grounding") or {}
        for x in G.get("models") or []:
            if x not in models: errs.append(f"$.useCases[{i}].grounding.models: unknown semantic model {x}")
        for x in G.get("content") or []:
            if x not in content: errs.append(f"$.useCases[{i}].grounding.content: unknown content {x}")
    for p in sorted(patterns - used - {None}):
        warns.append(f"pattern {p} feeds no use case")
    docs = set(groups["documents"])
    for i, m in enumerate(M):
        for s in m.get("systems") or []:
            if s not in systems: errs.append(f"$.signals.semanticModels.items[{i}].systems: unknown system {s}")
        if str(m.get("generic") or "").strip().lower() == str(m.get("name") or "").strip().lower():
            warns.append(f"$.signals.semanticModels.items[{i}].generic: say what the model is in plain words (for example: a supplier quality semantic model), not its name")
    for i, r in enumerate(R):
        for d in r.get("documents") or []:
            if d not in docs: errs.append(f"$.signals.content.items[{i}].documents: unknown document {d}")
        if str(r.get("generic") or "").strip().lower() == str(r.get("title") or "").strip().lower():
            warns.append(f"$.signals.content.items[{i}].generic: say what it is in plain words (for example: the supplier quality team site), not its name")
    # workbooks, lookups and the team lens: one id each, links to patterns that exist, and the lens only with the manager's consent
    team = S.get("team") if isinstance(S.get("team"), dict) else None
    extra = (("workbooks", "$.signals.workbooks.items", (S.get("workbooks") or {}).get("items")), ("lookups", "$.signals.lookups.items", (S.get("lookups") or {}).get("items")),
             ("team themes", "$.signals.team.themes", (team or {}).get("themes")))
    for g, path, items in extra:
        items = [x for x in items or [] if isinstance(x, dict)]
        ids = _ids(items)
        dup = sorted({x for x in ids if ids.count(x) > 1 and x})
        if dup:
            errs.append(f"{g}: duplicate id {', '.join(dup)}")
        for i, x in enumerate(items):
            for p in x.get("patterns") or []:
                if p not in patterns: errs.append(f"{path}[{i}].patterns: unknown pattern {p}")
    if team:
        size = team.get("size") if isinstance(team.get("size"), int) else None
        for i, t in enumerate(team.get("themes") or []):
            if isinstance(t, dict) and size and isinstance(t.get("people"), int) and t["people"] > size:
                errs.append(f"$.signals.team.themes[{i}].people: {t['people']} people in a team of {size}")
        if not any("team" in str(x).lower() for x in ((b.get("run") or {}).get("consent") or {}).get("sources") or []):
            errs.append("$.run.consent.sources: the team lens is off by default: list it among the sources the manager turned on for this run, or leave signals.team out")
    # starter skills: their links, one name each, the upload rules, and the tenant's own names kept out of the text
    private = [(f"semantic model {k}", m.get(k), m.get("generic")) for m in M for k in ("name", "workspace")] + \
              [(f"content {k}", r.get(k), r.get("generic")) for r in R for k in ("title", "location")]
    plain = " | ".join(str(x.get("generic") or "").lower() for x in M + R)  # a name that is already a plain description stays allowed
    private = [(w, v, g) for w, v, g in private if isinstance(v, str) and len(v.strip()) >= 6 and v.strip().lower() not in plain]
    by_case, names = {}, {}
    for i, k in enumerate(K):
        p = f"$.skills[{i}]"
        if k.get("useCase") not in cases:
            errs.append(f"{p}.useCase: unknown use case {k.get('useCase')}")
        else:
            by_case.setdefault(k["useCase"], []).append(k.get("id"))
        n = k.get("name")
        if isinstance(n, str) and n:
            if n in names: errs.append(f"{p}.name: {n!r} is also {names[n]}'s name; each skill needs its own (it becomes the folder's name)")
            names.setdefault(n, k.get("id"))
        U = k.get("uses") or {}
        for x in U.get("models") or []:
            if x not in models: errs.append(f"{p}.uses.models: unknown semantic model {x}")
        for x in U.get("content") or []:
            if x not in content: errs.append(f"{p}.uses.content: unknown content {x}")
        for x in U.get("systems") or []:
            if x not in systems: errs.append(f"{p}.uses.systems: unknown system {x}")
        text = " ".join(str(v) for v in [k.get("title"), k.get("description"), k.get("output")] + list(k.get("when") or []) + list(k.get("steps") or []) + list(k.get("guardrails") or []) if v)
        for what, v, g in private:
            if v.strip().lower() in text.lower():
                warns.append(f"{p}: names the {what} {v!r}; write what it is ({g}) instead: names stay in the brief, and uses links it")
    for c, ids in sorted(by_case.items()):
        if len(ids) > 8: errs.append(f"use case {c} has {len(ids)} starter skills ({', '.join(map(str, ids))}); the Demo Guide takes at most 8: keep one to three")
        elif len(ids) > 3: warns.append(f"use case {c} has {len(ids)} starter skills ({', '.join(map(str, ids))}); keep one to three")
    C = b.get("chosen")
    if isinstance(C, dict):
        if C.get("useCase") not in cases:
            errs.append(f"$.chosen.useCase: unknown use case {C.get('useCase')}")
        else:
            u = next(x for x in b["useCases"] if x.get("id") == C["useCase"])
            if C.get("name") and C["name"] != u.get("name"):
                warns.append(f"$.chosen.name: {C['name']!r} differs from the use case's name {u.get('name')!r}")
        for a in C.get("alternatives") or []:
            if a not in cases: errs.append(f"$.chosen.alternatives: unknown use case {a}")
            if a == C.get("useCase"): errs.append("$.chosen.alternatives: lists the chosen use case")
        for j, pn in enumerate(C.get("pains") or []):
            for s in pn.get("patterns") or []:
                if s not in patterns: errs.append(f"$.chosen.pains[{j}].patterns: unknown pattern {s}")
        T = (C.get("process") or {}).get("today") or []
        for j, s in enumerate(T):
            if isinstance(s, dict) and _is(s.get("minutes"), "number") and _is(s.get("elapsed"), "number") and s["elapsed"] < s["minutes"]:
                errs.append(f"$.chosen.process.today[{j}]: elapsed ({s['elapsed']:g}) is shorter than the hands-on minutes ({s['minutes']:g})")
        people = sorted({s.get("who") for s in T if isinstance(s, dict) and s.get("who")})
        if len(people) > 6:
            errs.append(f"$.chosen.process.today: {len(people)} people ({', '.join(people)}); the demo's before view fits 6, so give people who do the same job one role")
        X = [e.get("id") for e in C.get("experiences") or [] if isinstance(e, dict)]
        if X and sorted(X) != sorted(EXPERIENCES):
            errs.append(f"$.chosen.experiences: each of {', '.join(EXPERIENCES)} once (found {', '.join(map(str, X))})")
        feat = [e.get("id") for e in C.get("experiences") or [] if isinstance(e, dict) and e.get("fit") == "featured"]
        if X and not feat:
            errs.append("$.chosen.experiences: feature at least one experience")
        if C.get("lead") and feat and C["lead"] not in feat:
            warns.append(f"$.chosen.lead: {C['lead']} is not one of the featured experiences")
        if C.get("useCase") in cases:
            u = next(x for x in b["useCases"] if x.get("id") == C["useCase"])
            G = u.get("grounding") or {}
            if (M or R) and not (G.get("models") or G.get("content")):
                warns.append(f"the chosen use case {C['useCase']} has no grounding: link the semantic models and content it rests on")
            if K and len(by_case.get(C["useCase"], [])) < 2:
                warns.append(f"the chosen use case {C['useCase']} has {len(by_case.get(C['useCase'], []))} starter skill(s); suggest two or three")
    R = b.get("run") or {}
    W = R.get("window") or {}
    try:
        d0, d1 = (datetime.date.fromisoformat(W[k]) for k in ("from", "to"))
        if d1 < d0:
            errs.append("$.run.window: from is after to")
        elif abs((d1 - d0).days - int(W.get("days") or 0)) > 1:
            warns.append(f"$.run.window: from and to are {(d1 - d0).days} days apart, but days is {W.get('days')}")
    except Exception:
        pass
    if R.get("mode") in ("work-iq", "interview") and not (R.get("consent") or {}).get("confirmed"):
        errs.append("$.run.consent.confirmed: the person must say yes to the scope before anything is read")
    if (R.get("mode") == "work-iq") and not R.get("calls"):
        warns.append("$.run.calls: record how many Work IQ calls of each kind the run made")
    pe, pw = privacy(b)
    errs += pe
    warns += pw
    stored = {u.get("id"): {k: u.get(k) for k in COMPUTED} for u in b.get("useCases") or []}
    stored_status = {m.get("id"): (m.get("copilot") or {}).get("status") for m in M if isinstance(m, dict)}
    fresh = score_brief(copy.deepcopy(b)) if not errs else None
    if fresh:
        if not any(v.get("score") is not None for v in stored.values()):
            warns.append("use cases are not scored yet: run discovery.py score")
        elif any(stored.get(u["id"]) != {k: u.get(k) for k in COMPUTED} for u in fresh.get("useCases") or []):
            warns.append("the stored scores are out of date: run discovery.py score")
        if any(stored_status.get(m.get("id")) != m["copilot"]["status"] for m in models_of(fresh)):
            warns.append("the semantic models' Copilot readiness (copilot.status) is missing or out of date: run discovery.py score")
    return errs, warns


def print_findings(errs, warns, b, partial=False):
    for e in errs:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    n = lambda k: len(b.get(k) or []) if isinstance(b, dict) else 0
    sysn = len(((b.get("signals") or {}).get("systems") or [])) if isinstance(b, dict) else 0
    extra = ""
    if isinstance(b, dict) and (models_of(b) or content_of(b) or b.get("skills")):
        extra = f", {len(models_of(b))} semantic models, {len(content_of(b))} content sources, {n('skills')} starter skills"
    state = "not ready" if errs else ("ready for the report; choose a use case next" if partial or "chosen" not in b else "ready for the experience builder")
    print(f"Discovery brief: {state} ({n('useCases')} use cases, {n('patterns')} patterns, {sysn} systems{extra}) · {len(errs)} errors · {len(warns)} warnings")


# ---------- starter skills: one template for discovery.py, the report and the Demo Guide ----------

def model_label(m, generic=False):
    st = (m.get("copilot") or {}).get("status") or copilot_status(m.get("copilot"))
    return f"{m.get('generic') if generic else m.get('name')} ({STATUS_LABELS[st]})"


def content_label(r, generic=False):
    if generic:
        return str(r.get("generic") or "")
    t, loc = str(r.get("title") or ""), str(r.get("location") or "")
    return t + (f", {loc}" if loc and loc.strip().lower() != t.strip().lower() else "")


def resolve_skill(b, k, generic=False):
    """A starter skill with its links turned into words: private names for the person's own files, or generic labels (--generic)
    for anything shared, such as a demo or a guide. This is the shape the report copies and the Demo Guide carries."""
    S = b.get("signals") or {}
    Mi, Ri = {m.get("id"): m for m in models_of(b)}, {r.get("id"): r for r in content_of(b)}
    Si = {s.get("id"): s.get("name") for s in S.get("systems") or []}
    Ui = {u.get("id"): u for u in b.get("useCases") or []}
    U = k.get("uses") or {}
    return {"name": k.get("name", ""), "title": k.get("title", ""), "description": k.get("description", ""), "when": list(k.get("when") or []),
            "steps": list(k.get("steps") or []), "output": k.get("output", ""), "guardrails": list(k.get("guardrails") or []),
            "where": k.get("where", "copilot-chat"), "stage": k.get("stage", ""), "useCase": (Ui.get(k.get("useCase")) or {}).get("name", ""),
            "uses": {"iq": list(U.get("iq") or []), "data": [model_label(Mi[x], generic) for x in U.get("models") or [] if x in Mi],
                     "knowledge": [content_label(Ri[x], generic) for x in U.get("content") or [] if x in Ri],
                     "systems": [Si[x] for x in U.get("systems") or [] if x in Si]}}


def skill_md(r):
    """The SKILL.md of a resolved starter skill. The description is a JSON-quoted YAML string, so its length is exactly what the
    upload counts. Keep in step with skillMd() in report-template.html and the Demo Guide."""
    L = ["---", f"name: {r['name']}", "description: " + json.dumps(r["description"], ensure_ascii=False), "---", "", f"# {r['title']}", "", r["description"], ""]
    if r.get("when"):
        L += ["## When to use it", ""] + [f"- {w}" for w in r["when"]] + [""]
    if r.get("steps"):
        L += ["## Steps", ""] + [f"{i}. {s}" for i, s in enumerate(r["steps"], 1)] + [""]
    U = r.get("uses") or {}
    uses = (["Context: " + ", ".join(IQ_LABELS.get(x, x) for x in U["iq"])] if U.get("iq") else []) \
        + [f"Power BI semantic model: {x}" for x in U.get("data") or []] + [f"SharePoint: {x}" for x in U.get("knowledge") or []] \
        + (["Systems: " + ", ".join(U["systems"])] if U.get("systems") else [])
    if uses:
        L += ["## What it uses", ""] + [f"- {x}" for x in uses] + [""]
    L += ["## What it gives you", "", r["output"], "", "## Guardrails", ""] + [f"- {g}" for g in (r.get("guardrails") or [DEFAULT_GUARDRAIL])] + [""]
    uc = f" ({r['useCase']})" if r.get("useCase") else ""
    L += ["---", "", f"Starter skill from Microsoft IQ use-case discovery{uc}. Start it in {WHERE_LABELS.get(r.get('where'), WHERE_LABELS['copilot-chat'])}. "
          "Review and edit it before you use it.", ""]
    return "\n".join(L)


def skill_problems(r):
    """The upload rules a resolved starter skill must meet; empty when it can be uploaded as it is."""
    n, d = r.get("name"), r.get("description")
    bad = []
    if not isinstance(n, str) or not SKILL_NAME.match(n) or len(n) > 64:
        bad.append(f"name {n!r}: lowercase letters, digits and single hyphens, 64 characters at most")
    if not isinstance(d, str) or not 1 <= len(d) <= DESCRIPTION_MAX:
        bad.append(f"{n}: the description has {len(d) if isinstance(d, str) else 0:,} characters; it needs 1 to {DESCRIPTION_MAX:,}")
    for f in ("title", "output"):
        if not str(r.get(f) or "").strip():
            bad.append(f"{n}: {f} is empty")
    if not r.get("steps"):
        bad.append(f"{n}: no steps")
    return bad


# ---------- the prompt for the experience builder ----------

def _systems(b, ids):
    S = {s.get("id"): s.get("name") for s in (b.get("signals") or {}).get("systems") or []}
    return [S[i] for i in ids or [] if i in S]


def _grounded(b, u):
    """The use case's grounding in generic words: the prompt goes to the experience builder, and the demo never carries the tenant's names."""
    G = u.get("grounding") or {}
    Mi, Ri = {m.get("id"): m for m in models_of(b)}, {r.get("id"): r for r in content_of(b)}
    return [model_label(Mi[x], True) for x in G.get("models") or [] if x in Mi] + [content_label(Ri[x], True) for x in G.get("content") or [] if x in Ri]


def build_prompt(b, use_case=None):
    C = b.get("chosen") or {}
    uid = use_case or C.get("useCase") or (sorted(b.get("useCases") or [], key=lambda u: u.get("rank", 99))[:1] or [{}])[0].get("id")
    u = next((x for x in b.get("useCases") or [] if x.get("id") == uid), None)
    if not u:
        raise SystemExit(f"unknown use case {uid}")
    O, Pn = b.get("organization") or {}, b.get("persona") or {}
    org = O.get("name", "") + (" (fictional)" if O.get("fictional") else "")
    if C and uid == C.get("useCase"):
        T = (C.get("process") or {}).get("today") or []
        mins = sum(float(s.get("minutes") or 0) for s in T)
        who = list(dict.fromkeys(s.get("who") for s in T if s.get("who")))
        feat = [e["id"] for e in C.get("experiences") or [] if e.get("fit") == "featured"]
        lead = C.get("lead") or (feat[:1] or ["console"])[0]
        lines = ["Use the iq-experience-builder skill to build a Microsoft IQ demo experience and its Demo Guide from my discovery brief.", "",
                 "Brief: discovery-brief.json, written by the iq-use-case-discovery skill (I'll attach it or tell you where it is). Start with scaffold.py --brief.",
                 f"Organization: {org} · Role: {Pn.get('role', '')}",
                 f"Use case: {C.get('name') or u.get('name')}, {(C.get('process') or {}).get('span', '')}",
                 f"Why this one: {C.get('why') or u.get('why')}",
                 f"Today: {len(T)} steps and about {mins:g} hands-on minutes per {C.get('recordNoun', 'case')} (estimates), across {', '.join(who)}",
                 "Pains: " + "; ".join(f"{p.get('text')} ({p.get('evidence')})" for p in C.get("pains") or []),
                 "Systems: " + ", ".join(dict.fromkeys(s for st in T for s in st.get("systems") or [])),
                 f"The person decides: {C.get('humanDecision', '')}",
                 "Experiences to feature: " + ", ".join(f"{x} (opens first)" if x == lead else x for x in feat)]
        A = C.get("audience") or {}
        goal = (A.get("goal") or "choose a first pilot").rstrip(".")
        goal = goal if goal[:2].isupper() else goal[:1].lower() + goal[1:]  # keep a leading acronym as written
        lines.append(f"Audience: {A['primary']}, to {goal}. Confirm it with me before you build." if A.get("primary")
                     else "Audience: ask me who the demo is for before you build.")
    else:
        lines = [f"Use the iq-use-case-discovery skill to complete my discovery brief (discovery-brief.json) for the use case \"{u.get('name')}\" ({uid}): "
                 "today's steps, volume, pains, KPIs, data per IQ, approvals, experiences and open questions. Then use the iq-experience-builder skill "
                 "to build the demo experience and its Demo Guide from the brief, starting with scaffold.py --brief.", "",
                 f"Organization: {org} · Role: {Pn.get('role', '')}",
                 f"Use case: {u.get('name')}: {u.get('oneLine', '')}",
                 f"Why: {u.get('why', '')}",
                 "Systems: " + ", ".join(_systems(b, u.get("systems")))]
    g = _grounded(b, u)
    if g:
        lines.append("Grounded in: " + "; ".join(g))
    ks = [k for k in b.get("skills") or [] if isinstance(k, dict) and k.get("useCase") == uid]
    if ks:
        lines.append("Starter skills: " + ", ".join(f"{k.get('name')} ({k.get('title')})" for k in ks)
                     + ". scaffold.py --brief puts them in the Demo Guide, where they stay editable.")
    lines += ["People in the demo stay fictional: use the roles in the brief, never names or messages from my work. The brief holds suggestions drawn from patterns, not measurements."]
    return "\n".join(l for l in lines if l is not None)


# ---------- commands ----------

def cmd_new(a):
    if os.path.exists(a.out) and not a.force:
        raise SystemExit(f"{a.out} exists; pass --force to replace it")
    today = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    b = {"kind": KIND, "schemaVersion": 1, "label": LABEL,
         "run": {"date": today.isoformat(), "window": {"days": a.days, "from": (today - datetime.timedelta(days=a.days)).isoformat(), "to": today.isoformat()},
                 "mode": a.mode, "host": a.host or "",
                 "consent": {"scopeShown": True, "confirmed": a.mode == "fixture", "by": "", "readOnly": True, "sources": DEFAULT_SOURCES[a.mode],
                             "excluded": DEFAULT_EXCLUDED, "files": [os.path.basename(a.out), "discovery-report.html"]},
                 "calls": {"ask": 0, "retrieve": 0, "fetch": 0, "search": 0, "callFunction": 0}, "skipped": {"sensitive": 0, "unavailable": []}, "notes": []},
         "organization": {"name": a.org, "short": a.short or a.org, "industry": a.industry or "", "department": a.department or "", "fictional": a.fictional},
         "persona": {"role": a.role, "team": "", "reportsTo": "", "focus": []},
         "signals": {"mail": {"sent": None, "basis": "exact", "clusters": []}, "chat": {"sent": None, "basis": "about", "clusters": []},
                     "meetings": {"total": None, "basis": "exact", "recurring": []}, "tasks": {"open": None, "done": None, "basis": "exact", "clusters": []},
                     "documents": {"basis": "exact", "items": []}, "systems": [], "semanticModels": {"basis": "about", "items": []},
                     "content": {"basis": "exact", "items": []}},
         "patterns": [], "useCases": [], "skills": []}
    save(b, a.out)
    print(f"Wrote {a.out}: fill in the signals, then the patterns and 3 to 7 use cases; run score, show the use cases, then complete chosen and run check.")


def cmd_score(a):
    b = load(a.brief)
    errs = [e for e in validate(b, SCHEMA) if not e.startswith("$.chosen")]
    if errs:
        for e in errs: print("ERROR", e)
        raise SystemExit("fix the errors above, then score again")
    score_brief(b)
    save(b, a.out or a.brief)
    print(f"{'rank':<5}{'score':<7}{'use case':<52}{'F E P D A V':<13}{'evidence':>9}{'hours/month':>13}")
    for u in sorted(b["useCases"], key=lambda u: u["rank"]):
        f = u["factors"]
        print(f"{u['rank']:<5}{u['score']:<7}{u['name'][:50]:<52}{' '.join(str(f[k]) for k in ('frequency', 'effort', 'people', 'data', 'approval', 'value')):<13}"
              f"{u['evidenceTotal']:>9}{u['hoursPerMonth']:>13g}")
    print("F frequency · E effort · P people · D data readiness · A approval fit · V value (each 1-5); score = 20 × their geometric mean")
    for m in models_of(b):
        print(f"Semantic model {m.get('id')}: {m.get('name')}: {STATUS_LABELS[m['copilot']['status']]}")
    print(f"Scored {a.out or a.brief}.")


def cmd_check(a):
    b = load(a.brief)
    errs, warns = check_brief(b, partial=a.partial)
    print_findings(errs, warns, b, a.partial)
    sys.exit(1 if errs else 0)


# ---------- signals to agents: the links, the IQs and how each use case grows ----------
IQ4 = ["work", "fabric", "foundry", "web"]
CADENCE_LABELS = {"daily": "daily", "weekly": "weekly", "biweekly": "every two weeks", "monthly": "monthly", "quarterly": "quarterly", "ad-hoc": "as needed"}
SOURCE_HOW = {
    "mail": "Mail you sent: subjects and dates, grouped into themes. Bodies are never read.",
    "chat": "Teams chats you sent: themes and counts. Messages are never quoted.",
    "meetings": "Recurring meetings on your calendar: purpose, cadence, length and whether you organize them.",
    "tasks": "Your tasks: themes and counts.",
    "documents": "Documents you can open that explain how the work runs: titles, kinds and labels.",
    "content": "SharePoint sites and libraries you open, and how often: where you go to read.",
    "workbooks": "Workbooks you edit again and again: what they are for, how often, and what they start from. Cell contents are not read.",
    "lookups": "Questions you told us you look up again and again. Searches are not read: these are what you said.",
    "team": "You turned the team lens on for this run; it is off by default. Work themes only (requests, processes and tools) from the team channel, "
            "shared plans and trackers, and requests sent to you. Never 1:1 meetings, sentiment or performance. A theme needs at least 3 different people.",
}
INTERVIEW_HOW = "What you told us, in your own words: themes and rough counts."
BUILD_STAGE = {"assist": "copilot", "agent": "agent", "team": "team", "improve": "agent"}
# The last step of the growth path follows what the experience builder ships: its Demo Guide ends with "Build and deploy these agents yourself",
# which takes the person's engineers through the Foundry Agentic Loop plugin one of two ways.
MAKE_IT_REAL = {
    "lead": "Take it into the experience builder for a branded demo and its Demo Guide. The guide ends with how your engineers build these agents "
            "with GitHub Copilot and the Foundry Agentic Loop plugin, one of two ways:",
    "paths": [
        {"name": "Rapid prototyping", "when": "You have a Foundry project and want working agents soon.",
         "gets": "The agents, built in your existing Foundry project and verified locally first"},
        {"name": "Spec-driven development", "when": "You start from a brief and an Azure subscription.",
         "gets": "A spec you approve, then a new Foundry project with the agents, deployed only after you approve"},
    ],
}
GENERIC_OUTCOMES = [
    {"label": "Cite every source", "why": "Every statement traceable", "icon": "book", "goal": "it cites the document, thread or record behind every statement",
     "change": "Add a rule that every statement in the output names its source, and that anything without a source is marked as an assumption."},
    {"label": "Ask before anything is sent", "why": "A person decides", "icon": "approve", "goal": "it stops for your approval before anything is sent or changed",
     "change": "Add a final step that shows you the result and waits for your approval before anything is sent, posted or changed."},
    {"label": "Make it a weekly routine", "why": "The same steps every week", "icon": "calendar",
     "goal": "it runs the same way every week and starts with what changed since the last run",
     "change": "Add a first step that finds what changed since the last run, and keep the steps and the output in the same order every week."},
    {"label": "Make it work for your team", "why": "Anyone in the role can use it", "icon": "people", "goal": "anyone on your team can use it, not only you",
     "change": "Replace anything that only fits you, such as your name, folders or meetings, with what the role needs, and say what access each person must have."},
]
# The shared-word rule for suggested links: at least 2 shared stemmed words, stop words dropped, and at least one of them in the target's name
STOP = frozenset("""a an and are as at be been but by can could do does for from had has have how i if in into is it its me my no not of on or our out
so than that the their them then there these they this to up was we were what when where whether which who why will with would you your re
any all also just more most other over same some such very each every per""".split())


def stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    return w


def words(text):
    out = []
    for m in re.finditer(r"[A-Za-z0-9]+", str(text or "").replace("\u2019s", "").replace("'s", "")):
        w = m.group(0)
        lw = w.lower()
        if len(lw) < 2 or lw in STOP:
            continue
        out.append((stem(lw), w if w.isupper() or any(c.isdigit() for c in w) else lw))
    return out


def shared_words(source_text, target_text, target_name):
    """The words a suggested link matched, or None when the texts share fewer than 2 or none of them is in the target's name."""
    src = {}
    for s, w in words(source_text):
        src.setdefault(s, w)
    name = {s for s, _ in words(target_name)}
    seen, hits = set(), []
    for s, w in words(target_text):
        if s in src and s not in seen:
            seen.add(s)
            hits.append((s, min((w, src[s]), key=len)))
    if len(hits) >= 2 and any(s in name for s, _ in hits):
        return [w for _, w in hits]
    return None


def best_pattern(text, patterns):
    best = None
    for p in patterns:
        m = shared_words(text, str(p.get("title") or "") + " " + " ".join(p.get("painWords") or []), p.get("title") or "")
        if m and (best is None or (len(m), p.get("perMonth") or 0) > (len(best[1]), best[0].get("perMonth") or 0)):
            best = (p, m)
    return best


def _fmt(n):
    n = float(n or 0)
    return f"{int(n):,}" if n == int(n) else f"{n:,.1f}"


def _basis(n, b, unit):
    s = f"{_fmt(n)} {unit}".strip()
    return f"about {s}" if b == "about" else f"{s} (you said)" if b == "told" else f"{s} (estimate)" if b == "estimate" else s


def _plural(n, one, many=None):
    return f"{_fmt(n)} {one if float(n or 0) == 1 else (many or one + 's')}"


def _seq(xs):
    xs = list(xs)
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def reasoning(s):
    """What the report's Signals to agents section, its team lens and Enhance with Copilot draw, from a scored brief. Links are stated
    (from the brief) or suggested (by the shared-word rule, with the words they matched); every id points into the brief."""
    S = s.get("signals") or {}
    P = {p["id"]: p for p in s.get("patterns") or [] if isinstance(p, dict) and p.get("id")}
    U = sorted((u for u in s.get("useCases") or [] if isinstance(u, dict) and u.get("id")), key=lambda u: u.get("rank") or 99)
    if not P or not U:
        return {}
    mode = (s.get("run") or {}).get("mode")
    mail, chat, meet, task, docs = (S.get(k) or {} for k in ("mail", "chat", "meetings", "tasks", "documents"))
    content, models = content_of(s), models_of(s)
    WB = [x for x in (S.get("workbooks") or {}).get("items") or [] if isinstance(x, dict) and x.get("id")]
    LK = [x for x in (S.get("lookups") or {}).get("items") or [] if isinstance(x, dict) and x.get("id")]
    T = S.get("team") if isinstance(S.get("team"), dict) and S["team"].get("optIn") is True else None
    TH = [t for t in (T or {}).get("themes") or [] if isinstance(t, dict) and t.get("id") and (t.get("people") or 0) >= 3 and t.get("kind") in ("request", "process", "tool")]
    chan = {}
    for ch, items in (("mail", mail.get("clusters")), ("chat", chat.get("clusters")), ("meetings", meet.get("recurring")), ("tasks", task.get("clusters")), ("documents", docs.get("items"))):
        for c in items or []:
            if isinstance(c, dict) and c.get("id"):
                chan[c["id"]] = ch
    sources, links, edges = [], {}, {}

    def src(sid, label, icon, sub, signals, inline, lens=None):
        if signals:
            d = {"id": sid, "label": label, "icon": icon, "sub": sub, "signals": signals, "inline": inline,
                 "how": INTERVIEW_HOW if mode == "interview" and sid not in ("lookups", "team") else SOURCE_HOW[sid]}
            if sid in ("workbooks", "lookups", "team"):
                d["extra"] = True
            if lens:
                d["lens"] = lens
            sources.append(d)

    def edge(a, b, kind, sig=None, matched=None, lens=None):
        e = edges.setdefault((a, b, lens or ""), {"from": a, "to": b, "kind": kind, "w": 0, "signals": []})
        if lens:
            e["lens"] = lens
        if kind == "stated":
            e["kind"] = "stated"
        for w in matched or []:
            e.setdefault("matched", [])
            if w not in e["matched"]:
                e["matched"].append(w)
        e["w"] += 1
        if sig and sig not in e["signals"]:
            e["signals"].append(sig)

    used = lambda ch: [i for i, c in chan.items() if c == ch and any(i in (p.get("signals") or []) for p in P.values())]
    nm, nc = len(mail.get("clusters") or []), len(chat.get("clusters") or [])
    src("mail", "Mail you sent", "mail", (f"{_fmt(mail['sent'])} sent \u00b7 " if mail.get("sent") else "") + _plural(nm, "theme"), used("mail"), "mail you sent")
    src("chat", "Chats you sent", "chat", (f"{_fmt(chat['sent'])} sent \u00b7 " if chat.get("sent") else "") + _plural(nc, "theme"), used("chat"), "chats you sent")
    src("meetings", "Recurring meetings", "calendar", _plural(len(meet.get("recurring") or []), "series", "series"), used("meetings"), "recurring meetings")
    tc = [c for c in task.get("clusters") or [] if isinstance(c, dict)]
    tlabel = "Planner tasks" if tc and all(c.get("source") == "planner" for c in tc) else "Your tasks"
    src("tasks", tlabel, "task", _plural(len(tc), "theme") + (f" \u00b7 {_fmt(task['open'])} open" if task.get("open") is not None else ""), used("tasks"),
        "Planner tasks" if tlabel == "Planner tasks" else "your tasks")
    src("documents", "Process documents", "doc", _plural(len(docs.get("items") or []), "document") + " about how work runs", used("documents"), "process documents")
    feeds = {r["id"]: [p["id"] for p in P.values() if set(r.get("documents") or []) & set(p.get("signals") or [])] for r in content if r.get("id")}
    src("content", "Sites and libraries you open", "folder", _plural(len(content), "place"), [r["id"] for r in content if r.get("id")], "the sites and libraries you open")
    total, about = sum(int(x.get("count") or 0) for x in WB), any(x.get("basis") == "about" for x in WB)
    src("workbooks", "Excel you rebuild", "grid", _plural(len(WB), "workbook") + " \u00b7 " + _basis(total, "about" if about else "exact", "edits"),
        [x["id"] for x in WB], "the workbooks you rebuild in Excel")
    src("lookups", "What you look up", "search", _plural(len(LK), "question") + " (you said)", [x["id"] for x in LK], "what you told us you look up")
    if T:
        src("team", "Your team", "people", f"On for this run \u00b7 {_fmt(T.get('size'))} people \u00b7 {_plural(len(TH), 'theme')}", [t["id"] for t in TH],
            "your team", lens="team")

    for p in P.values():
        for sg in p.get("signals") or []:
            if sg in chan:
                edge("S:" + chan[sg], "P:" + p["id"], "stated", sg)
    for rid, pids in feeds.items():
        for pid in pids:
            edge("S:content", "P:" + pid, "stated", rid)

    def link(sid, x, text, lens=None):
        pids = [p for p in x.get("patterns") or [] if p in P]
        if pids:
            links[x["id"]] = [{"pattern": p} for p in pids]
            for p in pids:
                edge("S:" + sid, "P:" + p, "stated", x["id"], lens=lens)
            return
        hit = best_pattern(text, P.values())
        if hit:
            links[x["id"]] = [{"pattern": hit[0]["id"], "matched": hit[1]}]
            edge("S:" + sid, "P:" + hit[0]["id"], "suggested", x["id"], hit[1], lens=lens)

    for x in WB:
        link("workbooks", x, x.get("title"))
    for x in LK:
        link("lookups", x, x.get("question"))
    for t in TH:
        link("team", t, str(t.get("title") or "") + " " + str(t.get("cue") or ""), lens="team")
    for u in U:
        for pid in u.get("patterns") or []:
            if pid in P:
                edge("P:" + pid, "U:" + u["id"], "stated")
    core = {}
    for u in U:
        need = {}
        for pid in u.get("patterns") or []:
            for k in (P.get(pid) or {}).get("iq") or []:
                if k in IQ4 and (u.get("iq") or {}).get(k):
                    need[k] = need.get(k, 0) + 1
        core[u["id"]] = [k for k in IQ4 if k in need]
        for k in core[u["id"]]:
            edges[("U:" + u["id"], "Q:" + k, "")] = {"from": "U:" + u["id"], "to": "Q:" + k, "kind": "stated", "w": need[k], "signals": []}

    # readiness: Work IQ when the signals came through it; Fabric IQ when a semantic model Copilot can answer from turned up.
    # No license is inferred: the Fabric IQ note quotes Microsoft Learn's prerequisites for both licenses.
    answerable = {m["id"] for m in models if (m.get("copilot") or {}).get("status") in ("ready", "needs-prep")}
    fabric_wb = [x for x in WB if x.get("iqPath") == "fabric"]
    needs_fabric = bool(fabric_wb) or any(x.get("iq") == "fabric" for x in LK) or any((u.get("iq") or {}).get("fabric") for u in U)
    fsug = None
    if not answerable and needs_fabric:
        lead = f"You rebuild {_plural(len(fabric_wb), 'workbook')} again and again" if fabric_wb else "Some of your use cases draw on business data"
        fsug = {"title": "Your Excel rebuilds and Fabric IQ" if fabric_wb else "Your business data and Fabric IQ",
                "text": lead + ", and no Power BI semantic model that Copilot can answer from turned up in your work.",
                "ask": "To check: ask your Power BI or Fabric admin whether the data " + ("behind these workbooks" if fabric_wb else "you need")
                       + " is in a semantic model you can use, and whether the tenant setting \u201cFabric data available in M365 Copilot\u201d is on.",
                "why": "Shown because no semantic model Copilot can answer from turned up in your work. It is a suggestion, not a requirement."}
    iqmap = {}
    for k in IQ4:
        sc = [{"id": x["id"]} for x in WB if ("fabric" if x.get("iqPath") == "fabric" else "work") == k] + [{"id": x["id"]} for x in LK if x.get("iq") == k]
        for p in sorted((p for p in P.values() if k in (p.get("iq") or [])), key=lambda p: -(p.get("perMonth") or 0)):
            sc.append({"pattern": p["id"]})
        iqmap[k] = {"scenarios": sc[:4]}
    if mode == "interview":
        iqmap["work"].update(status="next", statusText="Next", statusDetail="Your signals came from what you told us; Work IQ would read them for you.")
    else:
        iqmap["work"].update(status="ready", statusText="Ready", statusDetail="Your signals come from it.")
    if answerable:
        names = [m["name"] for m in models if m["id"] in answerable]
        iqmap["fabric"].update(status="ready", statusText="Ready", statusDetail=f"{_plural(len(names), 'semantic model')} Copilot can answer from: {_seq(names)}.")
    else:
        iqmap["fabric"].update(status="off", statusText="Not on yet", statusDetail="No semantic model Copilot can answer from turned up in your work.")
        if fsug:
            iqmap["fabric"]["suggest"] = fsug
    nf = len([r for r in content if r.get("iqPath") == "foundry"])
    iqmap["foundry"].update(status="next", statusText="Next", statusDetail=f"{_plural(nf, 'library or site', 'libraries and sites')} you open could ground it." if nf else "")
    iqmap["web"].update(status="next", statusText="Next", statusDetail="For public context, when a use case needs it.")
    nweb = len([x for x in LK if x.get("iq") == "web"])
    if nweb:
        iqmap["web"]["note"] = f"{_plural(nweb, 'question')} you look up {'needs' if nweb == 1 else 'need'} public sources."

    growth, meta = {}, {}
    skills = [k for k in s.get("skills") or [] if isinstance(k, dict)]
    for u in U:
        E = {e.get("stage"): e.get("text") for e in u.get("evolution") or [] if isinstance(e, dict)}
        txt = u.get("iq") or {}
        ready = set((u.get("grounding") or {}).get("models") or []) & answerable
        now = (["work"] if mode != "interview" else []) + (["fabric"] if ready and txt.get("fabric") else [])
        nxt = [k for k in core[u["id"]] if k not in now] + [k for k in IQ4 if k not in now and k not in core[u["id"]] and txt.get(k)]
        items = [dict({"iq": k, "text": txt[k]}, **({"suggest": True} if k == "fabric" and fsug else {})) for k in nxt if txt.get(k)]
        orch = u.get("orchestration")
        growth[u["id"]] = [
            {"step": "Start now", "kind": "now", "iq": now, "stages": ["copilot"], "text": E.get("copilot", ""),
             "skills": [k["id"] for k in skills if k.get("useCase") == u["id"] and k.get("stage") == "copilot"]},
            {"step": "Add the next IQ", "kind": "next", "items": items} if items else
            {"step": "Add the next IQ", "kind": "next", "text": "Every IQ this use case draws on is ready today."},
            {"step": "Scale with agents", "kind": "scale", "stages": ["agent", "team"], "text": E.get("agent", ""), "text2": E.get("team", ""),
             "learn": ["hosted"] + ([orch] if orch else []) + ["approvals"]},
            {"step": "Make it real", "kind": "real", "stages": ["plugin"], "text": MAKE_IT_REAL["lead"], "paths": MAKE_IT_REAL["paths"], "text3": E.get("plugin", "")},
        ]
        meta[u["id"]] = {"today": E.get("today", ""), "build": BUILD_STAGE.get(u.get("shape"), "")}

    chosen = (s.get("chosen") or {}).get("useCase")
    fu = next((u for u in U if u["id"] == chosen), U[0])
    fp = sorted((P[i] for i in fu.get("patterns") or [] if i in P), key=lambda p: -(p.get("perMonth") or 0))
    play = []
    if fp:
        top = fp[0]
        into = [d for d in sources if not d.get("lens") and any(e["from"] == "S:" + d["id"] and e["to"] == "P:" + top["id"] for e in edges.values())]
        named = [IQ_LABELS[k] for k in core[fu["id"]]]
        play = [{"col": 0, "select": "S:" + into[0]["id"] if into else "P:" + top["id"],
                 "text": "1 \u00b7 Signals. Discovery starts where your work happens: " + _seq(d["inline"] for d in sources if d.get("lens") != "team")
                         + ". It keeps counts and themes, never bodies."},
                {"col": 1, "select": "P:" + top["id"], "text": f"Signals that repeat become patterns. \u201c{top.get('title')}\u201d comes back "
                 f"{_basis(top.get('perMonth'), top.get('basis'), 'times a month')}" + (f", seen in {_seq(d['inline'] for d in into)}." if into else ".")},
                {"col": 2, "select": "U:" + fu["id"], "text": f"2 \u00b7 Use case. {_plural(len(fp), 'pattern')} point to \u201c{fu.get('name')}\u201d, "
                 f"ranked #{fu.get('rank')} with a score of {fu.get('score')}."}]
        if named:
            play.append({"col": 3, "select": "U:" + fu["id"], "text": "3 \u00b7 IQ. It draws on " + _seq(named)
                         + ": the colored lines show which, and how many of its patterns need each."})
        play.append({"col": 3, "select": "U:" + fu["id"], "growth": True, "ms": 5200, "text": "4 \u00b7 Agents. Then it grows: start now in Microsoft 365 Copilot, "
                     "add the next IQ, scale with agents, and make it real. The panel shows each step."})
    team = None
    if T:
        held = int(T.get("heldBack") or 0) + len([t for t in T.get("themes") or [] if isinstance(t, dict)]) - len(TH)
        team = {"size": T.get("size"), "heldBack": held, "themes": [t["id"] for t in TH]}
    enhance = {k["id"]: k["outcomes"] for k in skills if k.get("id") and k.get("outcomes")}
    enhance["*"] = GENERIC_OUTCOMES
    return {"focus": fu["id"], "sources": sources, "links": links, "edges": list(edges.values()), "iqmap": iqmap, "growth": growth,
            "growthMeta": meta, "play": play, "team": team, "enhance": enhance}


def report_html(b, partial):
    with open(os.path.join(HERE, "report-template.html"), encoding="utf-8") as f:
        t = f.read()
    for tok in ("__TITLE__", "__DISCOVERY_DATA__"):
        if t.count(tok) != 1:
            raise SystemExit(f"report-template.html must hold {tok} exactly once")
    s = score_brief(copy.deepcopy(b))
    skills = [dict(resolve_skill(s, k), id=k.get("id"), useCaseId=k.get("useCase")) for k in s.get("skills") or []]
    data = {"brief": s, "prompts": {u["id"]: build_prompt(s, u["id"]) for u in s.get("useCases") or []}, "partial": partial,
            "stages": [{"stage": k, "title": STAGE_TITLES[k]} for k in STAGES],
            "skills": skills, "skillMd": {r["id"]: skill_md(r) for r in skills}, "reasoning": reasoning(s),
            "labels": {"iq": IQ_LABELS, "where": WHERE_LABELS, "status": STATUS_LABELS, "guardrail": DEFAULT_GUARDRAIL, "kind": SKILLS_KIND,
                       "descriptionMax": DESCRIPTION_MAX},
            "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%d %b %Y %H:%M UTC").lstrip("0")}
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "\\u003c!--")
    O, Pn = s.get("organization") or {}, s.get("persona") or {}
    title = f"Discovery · {O.get('short') or O.get('name', '')} · {Pn.get('role', '')}"
    fill = {"__TITLE__": html.escape(title), "__DISCOVERY_DATA__": js}
    return re.sub("__TITLE__|__DISCOVERY_DATA__", lambda m: fill[m.group(0)], t), s  # one pass: a token inside the brief stays text


def cmd_report(a):
    b = load(a.brief)
    partial = "chosen" not in b
    errs, warns = check_brief(b, partial=partial)
    print_findings(errs, warns, b, partial)
    if errs:
        raise SystemExit("fix every ERROR, then build the report again")
    out, s = report_html(b, partial)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(out)
    top = min(s["useCases"], key=lambda u: u["rank"])
    print(f"Wrote {a.out}: {len(s['useCases'])} use cases, {len(s['patterns'])} patterns; top: {top['name']} ({top['score']})"
          + (" · no use case chosen yet" if partial else f" · chosen: {s['chosen']['name']}"))
    print(f"Check it in a browser when Node.js and Playwright are available: node {os.path.join(HERE, 'check_report.js')} {os.path.abspath(a.out)} <screenshots-folder>"
          " (it exits 0 even when it finds problems: read errors and problems in the JSON it prints)")


def cmd_prompt(a):
    print(build_prompt(score_brief(load(a.brief)), a.use_case))


def cmd_skills(a):
    """Write each starter skill as <out>/<name>/SKILL.md, from a brief or from the starter-skills JSON the report copies."""
    src = load(a.source)
    if isinstance(src, dict) and src.get("kind") == KIND:
        errs, warns = check_brief(src, partial="chosen" not in src)
        if errs:
            for e in errs: print("ERROR", e)
            raise SystemExit("fix the errors above, then write the skills again")
        s = score_brief(copy.deepcopy(src))
        R = [resolve_skill(s, k, a.generic) for k in s.get("skills") or [] if not a.use_case or k.get("useCase") == a.use_case]
    elif isinstance(src, dict) and src.get("kind") == SKILLS_KIND:
        R = [r for r in src.get("skills") or [] if isinstance(r, dict)]
    else:
        raise SystemExit(f"{a.source} is neither a discovery brief ({KIND}) nor starter skills copied from the report ({SKILLS_KIND})")
    if not R:
        raise SystemExit("no starter skills to write" + (f" for {a.use_case}" if a.use_case else ""))
    bad = [p for r in R for p in skill_problems(r)]
    seen = [r.get("name") for r in R]
    bad += [f"{n}: two skills share this name" for n in sorted({n for n in seen if seen.count(n) > 1})]
    if bad:
        for p in bad: print("ERROR", p)
        raise SystemExit("fix the skills above (Microsoft 365 rejects them as they are), then write them again")
    for r in R:
        d = os.path.join(a.out, r["name"])
        if os.path.exists(os.path.join(d, "SKILL.md")) and not a.force:
            raise SystemExit(f"{d} already holds a SKILL.md; pass --force to replace it")
    for r in R:
        d = os.path.join(a.out, r["name"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(skill_md(r))
        print(f"  {r['name']}/SKILL.md · description {len(r['description']):,} characters · start it in {WHERE_LABELS.get(r.get('where'), WHERE_LABELS['copilot-chat'])}")
    print(f"Wrote {len(R)} starter skill{'s' if len(R) != 1 else ''} into {a.out}" + (" (generic labels)" if a.generic else " (with your own model and site names: keep them private)"))
    print("Review each one, then upload its SKILL.md in Microsoft 365 Copilot Chat (Upload skill) or Copilot Cowork (Plugins, Add, Upload).")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="write an empty brief to fill in")
    n.add_argument("--org", required=True); n.add_argument("--role", required=True); n.add_argument("--out", required=True)
    n.add_argument("--short"); n.add_argument("--industry"); n.add_argument("--department"); n.add_argument("--host")
    n.add_argument("--days", type=int, default=30, choices=[30, 60, 90]); n.add_argument("--date", help="the run date, YYYY-MM-DD (default today)")
    n.add_argument("--mode", default="work-iq", choices=["work-iq", "interview", "fixture"]); n.add_argument("--fictional", action="store_true")
    n.add_argument("--force", action="store_true")
    s = sub.add_parser("score"); s.add_argument("brief"); s.add_argument("--out")
    c = sub.add_parser("check"); c.add_argument("brief"); c.add_argument("--partial", action="store_true", help="before the person has chosen a use case")
    r = sub.add_parser("report"); r.add_argument("brief"); r.add_argument("out")
    p = sub.add_parser("prompt"); p.add_argument("brief"); p.add_argument("--use-case")
    k = sub.add_parser("skills", help="write the starter skills as folders with a SKILL.md each")
    k.add_argument("source", help="discovery-brief.json, or the starter-skills JSON the report copies"); k.add_argument("out")
    k.add_argument("--use-case", help="only this use case's skills (u1, ...)")
    k.add_argument("--generic", action="store_true", help="generic labels instead of your own model and site names, for anything you share")
    k.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    {"new": cmd_new, "score": cmd_score, "check": cmd_check, "report": cmd_report, "prompt": cmd_prompt, "skills": cmd_skills}[a.cmd](a)


if __name__ == "__main__":
    main()

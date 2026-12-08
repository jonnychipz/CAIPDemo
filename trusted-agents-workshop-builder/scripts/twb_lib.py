"""Shared helpers for the Trusted Agents Workshop Builder (Ignite vNext, Nov 2026):
assets, dates, use case + Microsoft IQ Business Plugin & Toolbox helpers,
enterprise function tags, Skill 1 engagement-brief.json ingestion, tailoring and customer safety checks.
"""
import copy, datetime as dt, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")

PATHS = {
    "mirror": "Mirrored into OneLake",
    "shortcut": "Shortcut into OneLake",
    "in place": "Queried in place",
    "synthetic": "Synthetic twin in the Microsoft environment",
}
IDENTITY = {
    "user": "On behalf of the user",
    "agent": "The agent's own identity",
}

ORG_TAGS = ("Executive", "Business", "Engineering", "Data", "Security", "Quality & Risk")
ORG_TAG_FOR_ROLE = {
    "sponsor": "Executive",
    "owner": "Business",
    "process": "Business",
    "engineering": "Engineering",
    "data": "Data",
    "security": "Security",
    "identity": "Security",
    "risk": "Quality & Risk",
}
ROLE_FOR_BRIEF_SLOT = {
    "sponsor": "sponsor",
    "person": "owner",
    "owner": "owner",
    "process": "process",
    "builder": "engineering",
    "engineering": "engineering",
    "dataLead": "data",
    "data": "data",
    "ciso": "security",
    "security": "security",
    "identity": "identity",
    "qualityLead": "risk",
    "risk": "risk",
}
ROLE_FOR_ORG_TAG = {
    "Executive": "sponsor",
    "Business": "owner",
    "Engineering": "engineering",
    "Data": "data",
    "Security": "security",
    "Quality & Risk": "risk",
}


def load_assets():
    W = json.load(open(os.path.join(ASSETS, "workshop.json"), encoding="utf-8"))
    P = json.load(open(os.path.join(ASSETS, "positioning.json"), encoding="utf-8"))
    return W, P


def rng(nums):
    """[14,15,16,21] -> '14 to 16, 21' (ascending runs of three or more are compressed)."""
    nums = list(nums or [])
    out = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"{nums[i]} to {nums[j]}" if j - i >= 2 else ", ".join(str(n) for n in nums[i : j + 1]))
        i = j + 1
    return ", ".join(out)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "customer").lower()).strip("-") or "customer"


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_") or "skill"


def cap1(s):
    return (s[0].upper() + s[1:]) if s else s


_DANGLING = {"and", "or", "&", "of", "for", "the", "to", "with", "a", "an", "in", "on", "by", "from", "at", "into", "via", "without", "plus", "+", "/", "per", "as",
             "due", "because", "since", "while", "so", "than", "if", "when", "which", "that", "whose", "where", "is", "are", "be"}
# clause and phrase boundaries a slot may be cut at (never ' to ', which splits infinitives)
_CLAUSE = re.compile(r"(?:;|:|,|\s\u2014\s|\s(?:and|&|or|with|without|while|so that|that|which|because|due to|since|across|before|after|through|via|including"
                     r"|under|in|into|for|from|on|by|per|where|when|whose)\s)")


def fit_text(text, max_len, ellipsis=True):
    """Fit text to a slot: drop asides, then trailing clauses, then whole words. Never cuts mid word;
    an ellipsis marks a cut sentence (names are shortened to a clean phrase without one)."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if not max_len or len(s) <= max_len:
        return s
    t = re.sub(r"\s*\([^)]*\)", "", s).strip()
    if len(t) <= max_len:
        return t
    best = ""
    for m in _CLAUSE.finditer(t):
        sep = m.group(0).strip()
        if sep == "," and (re.search(r",[^,;:]{1,30}$", t[: m.start()]) or re.search(r"(?:ed|al|ive|ous|ic|ful)$", t[: m.start()])):
            continue  # mid list ('Azure, AWS, Databricks') or between adjectives ('standardized, self service')
        if sep in ("and", "or", "&") and re.search(r",[^,;:]{1,25}$", t[: m.start()]):
            continue  # the last item of a list
        cand = t[: m.start()].rstrip(" ,;:")
        words = cand.split()
        if len(cand) <= max_len and len(cand) >= max_len * 0.4 and len(words) >= 3 and words[-1].lower() not in _DANGLING:
            best = cand
    if best:
        return best
    room = max_len - (1 if ellipsis else 0)
    words = t[:room].split()
    if len(t) > room and not t[room].isspace():
        words = words[:-1]
    while words and words[-1].lower().strip(",;:") in _DANGLING:
        words.pop()
    out = " ".join(words).rstrip(" ,;:")
    return out + ("\u2026" if ellipsis and out != t else "")


def joined(items, last="and"):
    items = [x for x in items if x]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {last} " + items[-1]


# ---------------------------------------------------------------- dates
def parse_date(s):
    return dt.date.fromisoformat(s) if s else None


def fmt_date(d, year=True):
    if not d:
        return ""
    s = f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"
    return s + (f" {d.year}" if year else "")


def fmt_long(d):
    return f"{d.strftime('%A')} {d.day} {d.strftime('%B')} {d.year}" if d else ""


def weekday_before(d, days):
    """d minus `days` calendar days, moved back to a weekday."""
    x = d - dt.timedelta(days=days)
    while x.weekday() >= 5:
        x -= dt.timedelta(days=1)
    return x


def business_days_before(d, n):
    x = d
    while n > 0:
        x -= dt.timedelta(days=1)
        if x.weekday() < 5:
            n -= 1
    return x


def workshop_dates(spec):
    ws = spec.get("workshop", {}) or {}
    return [parse_date(x) for x in ws.get("dates", []) or [] if x]


def is_half_days(spec):
    return (spec.get("workshop", {}) or {}).get("format", "two-day") == "half-days"


def dates_line(spec):
    ds = workshop_dates(spec)
    if not ds:
        return "Dates to be agreed"
    if is_half_days(spec):
        return " · ".join(fmt_date(d, year=False) for d in ds) + f" {ds[-1].year}"
    if len(ds) >= 2 and ds[0].month == ds[1].month and ds[0].year == ds[1].year:
        return f"{ds[0].strftime('%a')} {ds[0].day} and {ds[1].strftime('%a')} {ds[1].day} {ds[1].strftime('%B')} {ds[1].year}"
    return " and ".join(fmt_date(d) for d in ds)


def day_dates(spec):
    """(day1, day2); for half days the first session of each day."""
    ds = workshop_dates(spec)
    if is_half_days(spec) and len(ds) >= 4:
        return ds[0], ds[2]
    if len(ds) >= 2:
        return ds[0], ds[1]
    if len(ds) == 1:
        return ds[0], ds[0] + dt.timedelta(days=1)
    return None, None


def half_dates(spec):
    ds = workshop_dates(spec)
    return ds if is_half_days(spec) and len(ds) >= 4 else None


def block_date(spec, day_id, t):
    """The date a block runs on: its day, or for half days its morning or afternoon session."""
    hd = half_dates(spec)
    if hd:
        return hd[(0 if day_id == "d1" else 2) + (1 if t >= "12:00" else 0)]
    d1, d2 = day_dates(spec)
    return d1 if day_id == "d1" else d2


def before_steps(spec):
    """The four dated steps the customer sees before Day 1."""
    d1, _ = day_dates(spec)
    env = env_mode(spec)
    env_line = {
        "customer": "Intake back. We build in your environment with your data; access granted ten business days before Day 1.",
        "synthetic": "Intake back. We build in a Microsoft environment with synthetic data modeled on yours.",
    }.get(env, "Intake back. Your environment with your data, or ours with synthetic data modeled on yours.")
    steps = [
        (21, "Intake and intake call", "About 30 minutes, then a 30 minute call with the business owner and the platform lead.", "both"),
        (14, "Environment agreed", env_line, "both"),
        (7, "Use case agent ready", "Our Solution Engineer has your use case agent, organization IQ Business Plugin and Toolbox dry run end to end.", "microsoft"),
        (6, "Prep call", "45 minutes with the sponsor and the platform lead: outcomes, attendees and what we show.", "both"),
    ]
    return [{"date": weekday_before(d1, n) if d1 else None, "days": n, "title": t, "line": l, "owner": o} for n, t, l, o in steps]


def timeline(spec, W):
    """The internal dated timeline (prep guide)."""
    d1, _ = day_dates(spec)
    return [{"when": b["when"], "date": weekday_before(d1, b["days"]) if d1 else None, "what": b["what"]} for b in W["twoDay"]["before"]]


# ---------------------------------------------------------------- the use case & Microsoft IQ
_SMALL = {"a", "an", "and", "or", "of", "for", "the", "to", "with", "in", "on", "by", "at", "&"}
# vendor names whose product follows them (SAP Ariba, AWS Lambda, IBM Maximo): keep the product's capital
_VENDOR_ACRONYMS = {"SAP", "AWS", "IBM", "GCP", "SAS", "PTC", "GE", "ESRI", "AVEVA", "HP", "NICE"}


def _keep_case(w, prev):
    """Acronyms (SAP, QC, R&D), mixed-case brands (OneLake) and a product after a vendor acronym (SAP Ariba) keep their case."""
    core = w.strip(",.;:()")
    if len(core) > 1 and (core.isupper() or "&" in core or any(c.isdigit() for c in core)):
        return True
    if any(c.isupper() for c in core[1:]):
        return True
    return bool(core[:1].isupper() and (prev or "").strip(",.;:()") in _VENDOR_ACRONYMS)


def derive_agent1(name, max_len=45):
    """'the <use case> agent' in one consistent case and within max_len: a Title Case name is lowered word by word
    (acronyms and brands kept); a long name keeps its first clause."""
    n = re.sub(r"\s+", " ", (name or "").strip().rstrip("."))
    n = re.sub(r"(?i)\s+agent$", "", n).strip()
    if not n:
        return ""
    n = re.sub(r"(?i)^the\s+", "", n)
    n = fit_text(n, max_len - len("the  agent"), ellipsis=False)
    words = n.split()
    sig = [w for w in words[1:] if w.lower() not in _SMALL and len(w) > 2 and w[:1].isalpha()]
    title_case = bool(sig) and sum(1 for w in sig if w[:1].isupper()) >= 0.7 * len(sig)
    out = []
    for i, w in enumerate(words):
        prev = words[i - 1] if i else ""
        if _keep_case(w, prev):
            out.append(w)
        elif i == 0 or title_case:
            out.append(w.lower())
        else:
            out.append(w)
    return f"the {' '.join(out)} agent"


def agent1(spec):
    ws = spec.get("workshop", {}) or {}
    return (ws.get("agent1") or derive_agent1((spec.get("useCase", {}) or {}).get("name")) or "your use case agent").strip()


def pilots_and_candidates(spec):
    """(confirmed pilots, candidate use cases), both without the use case itself. Pilots are only what the customer confirmed;
    candidate use cases are ideas to test (workshop.candidates, with their evidence status)."""
    ws = spec.get("workshop", {}) or {}
    me = ((spec.get("useCase", {}) or {}).get("name") or "").lower()
    pil = [p if isinstance(p, str) else (p or {}).get("name", "") for p in ws.get("pilots") or []]
    pil = [p for p in pil if p and p.lower() != me]
    cand = [c.get("name", "") if isinstance(c, dict) else str(c) for c in ws.get("candidates") or []]
    cand = [c for c in cand if c and c.lower() != me and c not in pil]
    return pil, cand


def short_name(spec):
    c = spec.get("customer", {}) or {}
    return c.get("short") or c.get("name") or "your team"


def org_iq_name(spec):
    u = spec.get("useCase", {}) or {}
    explicit = (u.get("orgIqName") or "").strip()
    if explicit:
        return explicit
    sh = short_name(spec)
    return f"{sh} IQ" if sh and sh.lower() != "your team" else "your organization IQ"


def toolbox_name(spec):
    u = spec.get("useCase", {}) or {}
    explicit = (u.get("toolboxName") or "").strip()
    if explicit:
        return explicit
    sh = short_name(spec)
    return f"{sh} Toolbox" if sh and sh.lower() != "your team" else "your shared Toolbox"


def business_plugin(spec):
    u = spec.get("useCase", {}) or {}
    bp = u.get("businessPlugin")
    iq = org_iq_name(spec)
    if isinstance(bp, dict):
        return {
            "name": (bp.get("name") or f"{iq} Business Plugin").strip(),
            "owner": (bp.get("owner") or "").strip(),
            "skills": [x for x in (bp.get("skills") or []) if x],
        }
    if isinstance(bp, str) and bp.strip():
        return {"name": bp.strip(), "owner": "", "skills": []}
    return {"name": f"{iq} Business Plugin", "owner": "", "skills": []}


def run_seconds(spec):
    u = spec.get("useCase", {}) or {}
    val = u.get("runSeconds")
    if isinstance(val, (int, float)) and val > 0:
        return int(round(val))
    return 42


def uc(spec):
    u = spec.get("useCase", {}) or {}
    o = u.get("outcome", {}) or {}
    return {
        "name": u.get("name", ""),
        "decision": u.get("decision", ""),
        "users": u.get("users", ""),
        "channel": u.get("channel", ""),
        "measure": o.get("measure", ""),
        "baseline": o.get("baseline", ""),
        "target": o.get("target", ""),
        "success": u.get("success", ""),
        "never": [x for x in (u.get("never") or []) if x],
        "orgIqName": org_iq_name(spec),
        "toolboxName": toolbox_name(spec),
        "businessPlugin": business_plugin(spec),
        "runSeconds": run_seconds(spec),
    }


def outcome_line(spec):
    u = uc(spec)
    if not u["measure"]:
        return ""
    s = u["measure"]
    if u["baseline"]:
        s += f": {u['baseline']} today"
    if u["target"]:
        s += f", target {u['target']}" if u["baseline"] else f": target {u['target']}"
    return s


def env_mode(spec):
    m = ((spec.get("environment", {}) or {}).get("mode") or "").strip()
    return m if m in ("customer", "synthetic") else ""


def env_phrase(spec):
    return {
        "customer": "in your environment, on your data",
        "synthetic": "in a Microsoft environment, on synthetic data modeled on yours",
    }.get(env_mode(spec), "in your environment on your data, or in a Microsoft environment on synthetic data modeled on yours")


def skills_list(spec):
    """[(name, does, folder)] from agent.skills: 'Name: what it does' strings or {name, does} objects."""
    out = []
    for s in (spec.get("agent", {}) or {}).get("skills") or []:
        if isinstance(s, dict):
            nm, does = s.get("name", ""), s.get("does", "")
        elif ":" in s:
            nm, does = [x.strip() for x in s.split(":", 1)]
        else:
            does = s.strip()
            nm = " ".join(does.split()[:3])
        if nm or does:
            out.append((nm, does, snake(nm)))
    return out


def tools_list(spec):
    out = []
    for t in (spec.get("agent", {}) or {}).get("tools") or []:
        if not isinstance(t, dict):
            continue
        out.append({
            "name": t.get("name", ""),
            "system": t.get("system", ""),
            "action": t.get("action", ""),
            "identity": t.get("identity") if t.get("identity") in IDENTITY else "user",
            "approval": bool(t.get("approval")),
        })
    return out


def agent_part(spec, key):
    return [x for x in ((spec.get("agent", {}) or {}).get(key) or []) if x]


def data_part(spec):
    d = spec.get("data", {}) or {}
    return {
        "sources": [s for s in d.get("sources") or [] if isinstance(s, dict)],
        "models": [m for m in d.get("models") or [] if isinstance(m, dict)],
        "entities": [x for x in d.get("entities") or [] if x],
        "measures": [x for x in d.get("measures") or [] if x],
        "sensitivity": d.get("sensitivity", ""),
        "freshness": d.get("freshness", ""),
    }


def model_phrase(spec):
    ms = data_part(spec)["models"]
    cert = [m for m in ms if m.get("certified")] or ms
    return f"your {cert[0]['name']} model" if cert and cert[0].get("name") else "your semantic model"


# ---------------------------------------------------------------- tailoring
def framing(spec, P):
    f = spec.get("framing", {}) or {}
    data = f.get("data", {}) or {}
    primary = data.get("primary") or "unknown"
    if primary not in P["data"]:
        primary = "unknown"
    others = [o for o in (data.get("others") or []) if o in P["data"] and o != primary]
    pbi = (f.get("powerbi", {}) or {}).get("level") or "unknown"
    if pbi not in P["powerbi"]:
        pbi = "unknown"
    agents = [a for a in ((f.get("agents", {}) or {}).get("platforms") or []) if a in P["agents"]]
    gh = (f.get("github", {}) or {}).get("level") or "unknown"
    if gh not in P["github"]:
        gh = "unknown"
    return {
        "primary": primary,
        "others": others,
        "pbi": pbi,
        "agents": agents,
        "gh": gh,
        "D": P["data"][primary],
        "B": P["powerbi"][pbi],
        "G": P["github"][gh],
        "A": [P["agents"][a] for a in agents],
    }


def see_lines(spec, P, W):
    """What the room sees in the use case agent at each layer, on this customer's estate (customer safe)."""
    fr = framing(spec, P)
    A1 = agent1(spec)
    ctx = {
        "Agent": cap1(A1),
        "agent": A1,
        "model": model_phrase(spec),
        "orgIq": org_iq_name(spec),
        "toolbox": toolbox_name(spec),
        "runSeconds": run_seconds(spec),
    }
    lines = {
        "align": P["see"]["align"].format(**ctx),
        "build": fr["G"]["seeBuild"].format(**ctx),
        "data": fr["D"]["see"].format(**ctx),
        "quality": fr["G"]["seeQuality"].format(**ctx),
    }
    for k in ("tools", "controls", "trust", "optimize", "govern"):
        lines[k] = P["see"][k].format(**ctx)
    return lines


def status_of(W, capability):
    for x in W["status"]:
        if x["capability"] == capability:
            return x["status"]
    raise KeyError(capability)


def others_phrase(fr):
    words = {
        "crm": "the agents in your CRM",
        "itsm": "your service desk agents",
        "erp": "your ERP agents",
        "other-cloud": "agents on other clouds",
        "copilot-studio": "Copilot Studio agents",
    }
    return joined([words[k] for k in fr["agents"] if k in words][:2])


def landscape_tiles(spec, P):
    """Tiles for the landscape slide: (name, line, confidence)."""
    fr = framing(spec, P)
    f = spec.get("framing", {}) or {}
    conf = lambda k: (f.get(k, {}) or {}).get("confidence", "unknown")
    tiles = []
    for k in [fr["primary"]] + fr["others"]:
        t = P["data"][k]["tile"]
        tiles.append((t[0], t[1], conf("data")))
    t = fr["B"]["tile"]
    tiles.append((t[0], t[1], conf("powerbi")))
    for a in fr["agents"]:
        t = P["agents"][a]["tile"]
        tiles.append((t[0], t[1], conf("agents")))
    t = fr["G"]["tile"]
    tiles.append((t[0], t[1], conf("github")))
    for e in (spec.get("deck", {}) or {}).get("extraTiles") or []:
        tiles.append((e[0], e[1], "confirmed"))
    seen, out = set(), []
    for t in tiles:
        if t[0] in seen:
            continue
        seen.add(t[0])
        out.append(t)
    return out[:8]


def stakeholder_org_tag(s):
    tag = (s.get("orgTag") or "").strip()
    if tag in ORG_TAGS:
        return tag
    return ORG_TAG_FOR_ROLE.get(s.get("role", ""), "Business")


def stakeholders_by_role(spec):
    out = {}
    for s in spec.get("stakeholders", []) or []:
        out.setdefault(s.get("role", ""), []).append(s)
    return out


def first_name_for(spec, *roles):
    by = stakeholders_by_role(spec)
    for r in roles:
        if by.get(r):
            return by[r][0].get("name", "")
    return ""


# ---------------------------------------------------------------- Skill 1 engagement-brief.json ingestion
def sanitize_customer_str(text, P=None, max_len=None, ellipsis=True):
    """Clean a discovery brief string so it satisfies customer-safe punctuation and framing checks."""
    s = str(text or "").strip()
    if not s:
        return ""
    s = s.replace("—", ", ").replace("–", " to ").replace(" - ", ": ")
    # Replace joined hyphens outside URLs (e.g. '30-day' -> '30 day', 'Care-Gap' -> 'Care Gap')
    def _clean_word_hyphens(seg):
        return re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", " ", seg)
    parts = re.split(r"(https?://\S+)", s)
    s = "".join(p if p.startswith("http") else _clean_word_hyphens(p) for p in parts)
    if P:
        for w in P.get("bannedCustomer", []):
            ws = w.strip()
            if ws:
                s = re.sub(r"(?<![A-Za-z0-9])" + re.escape(ws) + r"(?![A-Za-z0-9])", "", s, flags=re.I)
        for w in P.get("bannedFraming", []):
            ws = w.strip()
            if ws:
                s = re.sub(r"(?<![A-Za-z0-9])" + re.escape(ws) + r"(?![A-Za-z0-9])", "", s, flags=re.I)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,;:")
    if max_len and len(s) > max_len:
        s = fit_text(s, max_len, ellipsis=ellipsis)
    return s


SLIDE_LINE = 76  # fallback budget for a goal or blocker on slide 2
SLIDE_CPL = 41  # characters per line in a slide 2 card at 15 pt (twb_deck: card text width / (15 pt x 0.58 em))


def _slide_lines(text, cpl=SLIDE_CPL):
    lines, cur = 1, 0
    for w in str(text).split():
        if cur and cur + 1 + len(w) > cpl:
            lines, cur = lines + 1, len(w)
        else:
            cur += len(w) + (1 if cur else 0)
    return lines


def summarize_line(text, P=None, budget=SLIDE_LINE):
    """One goal or blocker as a short complete line: the first sentence or clause that carries the point, asides and
    seller annotations ('; seller hypothesis', '(illustrative)') dropped, then fitted without cutting a word."""
    s = sanitize_customer_str(text, P)
    s = re.sub(r"\s*\([^)]*\)", "", s)
    s = re.sub(r"[;:,]\s*(?:seller|our)\s+(?:hypothesis|assumption|read)\.?$", "", s, flags=re.I).strip()
    first = re.split(r"(?<=[.!?;])\s+", s)[0].rstrip(" .;")
    if len(first) >= 24:
        s = first
    s = s.rstrip(" .;:,")
    if budget == SLIDE_LINE and _slide_lines(s) <= 2:
        return s  # already two lines on the card: keep the whole sentence
    return fit_text(s, budget, ellipsis=True)


def _map_data_platform(raw):
    v = (raw or "").strip().lower()
    if "databricks" in v or v == "dbx":
        return "databricks"
    if "fabric" in v or "onelake" in v or v == "fab":
        return "fabric"
    if "snowflake" in v:
        return "snowflake"
    if any(k in v for k in ("multi", "aws", "gcp", "google", "bigquery")):
        return "multicloud"
    if any(k in v for k in ("sap", "oracle", "sql", "erp", "operational", "epic")):
        return "operational"
    return "unknown"


def brief_to_spec(brief, base_spec=None):
    """Map Skill 1's canonical engagement-brief.json (schemaVersion 2.0-vnext) into a workshop spec.json.
    If base_spec is supplied, explicit fields in base_spec override values inferred from brief.
    """
    _, P = load_assets()
    acct = brief.get("account") or {}
    aud = brief.get("audience") or {}
    land = brief.get("landscape") or {}
    ctx = brief.get("contextSummary") or {}
    sel = brief.get("selectedUseCase") or {}
    cands = brief.get("candidateUseCases") or []
    pos = brief.get("positioning") or {}

    cust_name = acct.get("customer") or acct.get("name") or "Customer"
    cust_short = sanitize_customer_str(acct.get("shortName") or acct.get("short") or cust_name.split()[0], P, 22)
    industry = sanitize_customer_str(acct.get("industry") or acct.get("vertical") or "", P, 48)

    # Stakeholders with preserved orgTag
    stakeholders = []
    sponsor_line = ""
    for st in aud.get("stakeholders") or []:
        slot = st.get("slot") or ""
        org_tag = st.get("orgTag") if st.get("orgTag") in ORG_TAGS else None
        role_key = ROLE_FOR_BRIEF_SLOT.get(slot) or ROLE_FOR_ORG_TAG.get(org_tag or "", "owner")
        title = sanitize_customer_str(st.get("role") or st.get("title") or "", P, 64)
        name = (st.get("name") or "").strip()
        if not name:
            continue
        item = {"name": name, "title": title, "role": role_key, "orgTag": org_tag or ORG_TAG_FOR_ROLE.get(role_key, "Business")}
        stakeholders.append(item)
        if role_key == "sponsor" and not sponsor_line:
            sponsor_line = f"{name}, {title}" if title else name

    # Platforms & framing
    platforms = [str(x) for x in (land.get("platformsInPlay") or []) if x]
    plat_lower = " ".join(platforms).lower()
    primary_data = _map_data_platform(land.get("primaryDataPlatform") or land.get("narrativeLead") or plat_lower)
    others_data = []
    for cand_p, key in (("databricks", "databricks"), ("fabric", "fabric"), ("snowflake", "snowflake"), ("sap", "operational"), ("oracle", "operational"), ("epic", "operational")):
        if cand_p in plat_lower and key != primary_data and key not in others_data:
            others_data.append(key)

    front_door = (land.get("frontDoor") or {}).get("key", "")
    if front_door in ("both", "pbi") or "power bi" in plat_lower:
        pbi_level = "standard" if front_door in ("both", "pbi") else "some"
    else:
        pbi_level = "unknown"

    agent_plats = []
    for needle, code in (
        ("copilot studio", "copilot-studio"),
        ("microsoft 365 copilot", "m365"),
        ("m365 copilot", "m365"),
        ("salesforce", "crm"),
        ("dynamics", "crm"),
        ("servicenow", "itsm"),
        ("sap", "erp"),
        ("workday", "erp"),
        ("aws", "other-cloud"),
        ("google cloud", "other-cloud"),
        ("langgraph", "oss"),
        ("crewai", "oss"),
    ):
        if needle in plat_lower and code not in agent_plats:
            agent_plats.append(code)
    if not agent_plats and "foundry" in plat_lower:
        agent_plats.append("oss")

    gh_level = "ghe-copilot" if "github copilot" in plat_lower else ("github" if "github" in plat_lower else ("ado" if "azure devops" in plat_lower else "unknown"))

    # Use case + orgIqName + businessPlugin
    uc_name_raw = sel.get("title") or sel.get("name") or ""
    if len(uc_name_raw) > 40:
        uc_name_raw = re.sub(r"(?i)\s+agent$", "", uc_name_raw.strip())
    uc_name = sanitize_customer_str(uc_name_raw, P, 40, ellipsis=False)
    hero = sel.get("heroMetric") or {}
    org_iq = sanitize_customer_str(sel.get("orgIqName") or f"{cust_short} IQ", P, 40)
    tb_name = sanitize_customer_str(sel.get("toolboxName") or f"{cust_short} Toolbox", P, 40)
    bp_raw = sel.get("businessPlugin") or {}
    if isinstance(bp_raw, dict):
        bp_obj = {
            "name": sanitize_customer_str(bp_raw.get("name") or f"{org_iq} Business Plugin", P, 64),
            "owner": sanitize_customer_str(bp_raw.get("owner") or "", P, 64),
            "skills": [sanitize_customer_str(x, P, 48) for x in (bp_raw.get("skills") or []) if x],
        }
    else:
        bp_obj = {"name": sanitize_customer_str(str(bp_raw) or f"{org_iq} Business Plugin", P, 64), "owner": "", "skills": []}

    run_s = sel.get("runSeconds")
    run_s = int(run_s) if isinstance(run_s, (int, float)) and run_s >= 15 else 42

    skills_prefill = []
    for sk in bp_obj.get("skills") or []:
        label = cap1(sk)
        skills_prefill.append(f"{label}: run the {sk.lower()} step inside {bp_obj['name']}")

    # the brief's other candidate use cases are ideas to test, never existing pilots: pilots stay empty until the customer confirms one
    candidates = []
    sel_id = sel.get("id")
    for c in cands:
        if sel_id and c.get("id") == sel_id:
            continue
        t = sanitize_customer_str(c.get("title") or c.get("name") or "", P, 48, ellipsis=False)
        if t and t.lower() != uc_name.lower() and t not in [x["name"] for x in candidates]:
            candidates.append({"name": t, "evidence": c.get("evidenceStatus") or "hypothesis", "source": "discovery brief candidate use case"})

    goals = [x for x in (summarize_line(g, P) for g in (ctx.get("customerGoals") or []) if g) if x][:3]
    blockers = [x for x in (summarize_line(b, P) for b in (ctx.get("painPoints") or []) if b) if x][:3]
    pathway = land.get("pathway") or {}
    dep = pathway.get("deployment") if isinstance(pathway.get("deployment"), dict) else {}
    acts = sel.get("actions") if isinstance(sel.get("actions"), dict) else {}
    draft_only = acts.get("mode") == "draft"
    sign_off = sanitize_customer_str(acts.get("signOff") or "", P, 48, ellipsis=False) or "a named reviewer"
    uc_evidence = sel.get("evidenceStatus") or "hypothesis"
    never = [cap1(sanitize_customer_str(x, P, 80, ellipsis=False)) for x in (acts.get("prohibited") or []) if x][:3]
    if draft_only:
        never.append("Write to a system of record or make the final decision")
    never = never or ["Change a system of record without human approval"]
    never.append("Expose sensitive records to anyone without source permissions")

    # Data sources inferred cleanly
    sources = []
    for p_key in [primary_data] + others_data:
        if p_key == "databricks":
            sources.append({"platform": "Azure Databricks with Unity Catalog", "holds": "Curated domain tables", "path": "mirror"})
        elif p_key == "fabric":
            sources.append({"platform": "Microsoft Fabric and OneLake", "holds": "Analytics lakehouse and semantic models", "path": "in place"})
        elif p_key == "snowflake":
            sources.append({"platform": "Snowflake", "holds": "Enterprise warehouse tables", "path": "mirror"})
        elif p_key == "operational":
            sources.append({"platform": "Core systems of record", "holds": "Operational records and workflows", "path": "in place"})

    facts = []
    src_note = ", ".join(ctx.get("sourcesUsed") or ["Discovery engagement brief"])
    if pos.get("leadLine"):
        facts.append({"text": pos["leadLine"], "source": src_note, "confidence": "likely", "audience": "internal"})
    if pathway.get("label"):
        facts.append({"text": f"Seller recommendation: {pathway['label']}. Agent deployment: {dep.get('label') or pathway.get('stageLabel') or 'not confirmed'}.",
                      "source": "Discovery brief (reconciled recommendation)", "confidence": "confirmed" if dep.get("confirmed") else "unknown", "audience": "internal"})
    for ev in (dep.get("evidence") or [])[:2]:
        if isinstance(ev, dict) and ev.get("kind") != "pipeline":
            facts.append({"text": f"{ev.get('kind', 'evidence').capitalize()} evidence: \u201c{ev.get('quote')}\u201d", "source": f"{ev.get('source')}, {ev.get('date')}",
                          "confidence": "likely", "audience": "internal"})
    facts.append({"text": f"Use case '{uc_name}' rests on " + ("dated account evidence" if uc_evidence != "hypothesis" else "a seller hypothesis (no dated account evidence)")
                  + ("; the other candidate use cases are ideas to test, not pilots" if candidates else "") + ".",
                  "source": "Discovery brief", "confidence": "likely" if uc_evidence != "hypothesis" else "unknown", "audience": "internal"})
    ur_sig = {s.get("key"): s for s in ((brief.get("usageRead") or {}).get("signals") or []) if isinstance(s, dict)}
    usage_bits = [f"{s.get('name')}: {s.get('value')}" for k, s in ur_sig.items()
                  if k in ("copilotSeats", "powerBiUsers", "fabric", "databricks", "foundryModels") and s.get("status") == "observed" and s.get("value")]
    if usage_bits:
        facts.append({"text": "Usage read (internal): " + "; ".join(usage_bits[:5]) + ".", "source": "Discovery brief usage read", "confidence": "likely", "audience": "internal"})

    # intake answers we can prefill from the brief: internal and unconfirmed until the customer confirms them
    persona = sanitize_customer_str(sel.get("persona") or "", P, 48, ellipsis=False)
    uc_src = "Discovery brief: selected use case (" + ("dated account evidence" if uc_evidence != "hypothesis" else "seller hypothesis") + "); confirm with the business owner"
    uc_conf = "likely" if uc_evidence != "hypothesis" else "unknown"
    intake = {}

    def pre(qid, answer, conf, source):
        a = sanitize_customer_str(answer, P, 240)
        if a:
            intake[qid] = {"answer": a, "share": False, "confidence": conf, "source": source}
    pre("A1", sel.get("dailyDecision") or "", uc_conf, uc_src)
    if persona:
        pre("A2", f"{persona} role, in Microsoft Teams and Microsoft 365 Copilot (numbers to confirm)", "unknown", uc_src)
    if hero.get("label"):
        pre("A4", f"{hero.get('label')}: {hero.get('before', '?')} today, target {hero.get('after', '?')}", "unknown", uc_src + "; the figures are a hypothesis")
    if acts.get("prohibited"):
        pre("A6", "Never " + "; never ".join(x[:1].lower() + x[1:] for x in never[:-1]), uc_conf, "Discovery brief: use case action boundary")
    if bp_obj.get("skills"):
        pre("B2", ", ".join(s.replace("-", " ") for s in bp_obj["skills"]), uc_conf, uc_src)
    if draft_only:
        pre("B4", f"The {sign_off} reviews and signs off every draft; the agent writes nothing", uc_conf, "Discovery brief: use case action boundary")
    data_plats = [x for x in platforms if re.search(r"databricks|fabric|onelake|snowflake|sql|sap|oracle|power bi|bigquery|redshift|epic", x, re.I)]
    if data_plats:
        pre("C1", ", ".join(data_plats) + " (from the discovery read; confirm which ones hold this use case's data)", "likely", "Discovery brief: platforms in play")
    models = [m.get("name") if isinstance(m, dict) else str(m) for m in ((brief.get("walkthrough") or {}).get("powerBiModels") or [])]
    if [m for m in models if m]:
        pre("C2", ", ".join(m for m in models if m), "likely", "Discovery brief: Power BI models named in the context")
    dated = [e for e in (dep.get("evidence") or []) if isinstance(e, dict) and e.get("kind") in ("production", "pilot", "planned", "telemetry") and e.get("date")]
    if dated:
        pre("D1", f"{dep.get('label')}: {dated[0].get('quote')} ({dated[0].get('source')}, {dated[0].get('date')})", "likely", "Discovery brief: agent deployment evidence")
    for opp in (ctx.get("activeOpportunities") or [])[:3]:
        facts.append({
            "text": f"Active opportunity {opp.get('number', '')} ({opp.get('name', '')}, stage {opp.get('stage', '')}).",
            "source": "MSX via Skill 1 engagement brief",
            "confidence": "confirmed",
            "audience": "internal",
        })
    for g in goals:
        facts.append({"text": g, "source": src_note, "confidence": "likely", "audience": "customer"})

    mapped = {
        "customer": {
            "name": cust_name,
            "short": cust_short,
            "industry": industry,
            "brandColor": acct.get("brandColor") or "#5A2FC4",
        },
        "workshop": {
            "format": "two-day",
            "dates": [],
            "location": sanitize_customer_str(acct.get("region") or "", P, 48),
            "sponsor": sponsor_line,
            "goals": goals,
            "blockers": blockers,
            "pilots": [],
            "candidates": candidates[:4],
        },
        "useCase": {
            "name": uc_name or f"{cust_short} trusted agent",
            "decision": sanitize_customer_str(sel.get("dailyDecision") or "", P, 128),
            "users": f"Frontline and operations teams across {cust_short}",
            "channel": "Microsoft Teams and Microsoft 365 Copilot",
            "outcome": {
                "measure": sanitize_customer_str(hero.get("label") or "", P, 64),
                "baseline": sanitize_customer_str(hero.get("before") or "", P, 32),
                "target": sanitize_customer_str(hero.get("after") or "", P, 32),
            },
            "success": sanitize_customer_str(sel.get("businessOutcome") or "", P, 128),
            "never": never,
            "evidenceStatus": uc_evidence,
            "actions": {k: acts[k] for k in ("mode", "allowed", "prohibited", "signOff") if k in acts} if acts else {},
            "orgIqName": org_iq,
            "toolboxName": tb_name,
            "businessPlugin": bp_obj,
            "runSeconds": run_s,
        },
        "agent": {
            "instructions": [f"Follow {cust_short} standard operating procedures and escalation rules"],
            "skills": skills_prefill[:4],
            "tools": [
                {
                    "name": f"{snake(cust_short)}_iq_query",
                    "system": f"{org_iq} Business Plugin via {tb_name}",
                    "action": "Query certified semantic measures and policy knowledge",
                    "identity": "user",
                    "approval": False,
                },
                {
                    "name": f"{snake(cust_short)}_review_handoff",
                    "system": f"{org_iq} Business Plugin via {tb_name}",
                    "action": f"Hand the cited draft to the {sign_off} for sign off; nothing is written to a system of record",
                    "identity": "user",
                    "approval": True,
                } if draft_only else {
                    "name": f"{snake(cust_short)}_action_submit",
                    "system": f"Core system of record via {tb_name}",
                    "action": "Submit the approved recommendation into the system of record",
                    "identity": "agent",
                    "approval": True,
                },
            ],
            "knowledge": [f"{cust_short} policies and standard operating procedures in Foundry IQ"],
            "requests": [
                f"Prepare a cited recommendation for a real {uc_name.lower() or 'use case'} request",
                "Compare two users with different row level access on the same question",
                f"Hand the cited draft to the {sign_off} with every source attached" if draft_only else "Route the approved action with full evidence attached",
            ],
            "refuse": (f"Approve, change or write a record instead of leaving the decision to the {sign_off}" if draft_only
                       else "Bypass approval rules and execute an unverified change directly"),
        },
        "data": {
            "sources": sources,
            "models": [{"name": f"{cust_short} Operations", "owner": "Analytics team", "certified": pbi_level == "standard"}],
            "entities": ["Account", "Case", "Policy", "Reviewer"],
            "measures": [sanitize_customer_str(hero.get("label") or "Cycle time", P, 40), "Approval rate", "Exception rate"],
            "sensitivity": "Row level security by business unit and Purview sensitivity labels on confidential documents",
            "freshness": "Operational status hourly; analytical measures daily",
        },
        "environment": {
            "mode": "synthetic",
            "region": acct.get("region") or "East US 2",
            "notes": "Prepopulated from Skill 1 engagement-brief.json. Confirm customer tenant vs synthetic build during the intake call.",
        },
        "framing": {
            "data": {"primary": primary_data, "others": others_data, "confidence": "likely", "note": f"Platforms in play: {', '.join(platforms)}"},
            "powerbi": {"level": pbi_level, "confidence": "likely"},
            "agents": {"platforms": agent_plats, "confidence": "likely"},
            "github": {"level": gh_level, "confidence": "likely" if gh_level != "unknown" else "unknown"},
        },
        "stakeholders": stakeholders,
        "team": [],
        "facts": facts,
        "intake": intake,
        "risks": [],
        "followUps": [f"Confirm workshop dates, environment choice and intake answers with {cust_short}"],
        "gaps": [str(q) for q in (ctx.get("openQuestions") or [])[:8]],
        "deck": {},
        "discoveryBrief": {
            "schemaVersion": brief.get("schemaVersion", ""),
            "archetype": land.get("archetype") or {},
            "pathway": land.get("pathway") or {},
            "excludeVendors": land.get("excludeVendors") or [],
            "leadLine": pos.get("leadLine") or "",
            "competeStances": pos.get("competeStances") or [],
            "objectionsToPrepare": pos.get("objectionsToPrepare") or [],
            "recommendedLearnSections": pos.get("recommendedLearnSections") or [],
            "commercialPlays": pos.get("commercialPlays") or {},
        },
    }

    if base_spec:
        return merge_spec(mapped, base_spec)
    return mapped


def merge_spec(defaults, overrides):
    """Deep merge spec dicts: explicit non-empty values in overrides win over defaults."""
    out = copy.deepcopy(defaults)
    for k, v in (overrides or {}).items():
        if v is None or v == "" or v == [] or v == {}:
            if k not in out:
                out[k] = copy.deepcopy(v)
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge_spec(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


# ---------------------------------------------------------------- customer safety checks
JOINED = re.compile(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])")
NAME_PATHS = ("customer.name", "customer.short", "stakeholders.name")


def _strings(prefix, v):
    if isinstance(v, str):
        yield prefix, v
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _strings(f"{prefix}[{i}]", x)
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _strings(f"{prefix}.{k}", x)


def customer_texts(spec):
    """Every string that can reach a customer file, with its path."""
    out = []
    c = spec.get("customer", {}) or {}
    for k in ("name", "short", "industry"):
        if c.get(k):
            out.append((f"customer.{k}", c[k]))
    ws = spec.get("workshop", {}) or {}
    for k in ("agent1", "location", "sponsor", "goals", "blockers", "pilots"):
        out += list(_strings(f"workshop.{k}", ws.get(k)))
    for i, c in enumerate(ws.get("candidates") or []):
        out.append((f"workshop.candidates[{i}].name", c.get("name", "") if isinstance(c, dict) else str(c)))
    out += list(_strings("useCase", spec.get("useCase")))
    out += list(_strings("agent", spec.get("agent")))
    out += list(_strings("data", spec.get("data")))
    dk = spec.get("deck", {}) or {}
    for k in ("subtitle", "next", "dataConfirm", "extraTiles"):
        out += list(_strings(f"deck.{k}", dk.get(k)))
    for s in spec.get("stakeholders", []) or []:
        out.append(("stakeholders.name", s.get("name", "")))
        out.append(("stakeholders.title", s.get("title", "")))
    for k, v in (spec.get("intake", {}) or {}).items():
        if isinstance(v, dict) and v.get("share"):
            out.append((f"intake.{k}.answer", v.get("answer", "")))
            if v.get("source"):
                out.append((f"intake.{k}.source", v.get("source", "")))
    return [(p, t) for p, t in out if isinstance(t, str) and t]


def text_issues(text, P, names=False):
    """Problems in one customer facing string: banned words, the old framing, dashes and joined words."""
    out = []
    for w in P["bannedCustomer"]:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(w.strip()) + r"(?![A-Za-z0-9])", text, re.I):
            out.append(("banned", w.strip()))
    for w in P.get("bannedFraming", []):
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(w.strip()) + r"(?![A-Za-z0-9])", text, re.I):
            out.append(("framing", w.strip()))
    for d in P["dashes"]:
        if d in text:
            out.append(("dash", d))
    if not names:
        s = re.sub(r"https?://\S+", "", text)
        m = JOINED.search(s)
        if m:
            a, b = max(0, m.start() - 12), m.end() + 12
            out.append(("hyphen", s[a:b].strip()))
    return out


MSG = {
    "banned": "customer files name no other vendor's agent product, make no comparisons and carry nothing internal",
    "framing": "this is a strategy workshop made real on one use case; never say we build your agent, a build sprint or a hackathon",
    "dash": "rewrite with a comma, a colon or two sentences",
    "hyphen": "no hyphens joining words: write 'two day', 'end to end', 'row level'",
}


def scan_customer_text(spec, P):
    errors = []
    for path, text in customer_texts(spec):
        for kind, what in text_issues(text, P, names=path in NAME_PATHS):
            errors.append(f"{kind}: {path} contains '{what}' ({MSG[kind]})")
    return errors, []


def proper_names(spec):
    c = spec.get("customer", {}) or {}
    names = [c.get("name"), c.get("short")] + [s.get("name") for s in spec.get("stakeholders", []) or []]
    return sorted({n for n in names if n}, key=len, reverse=True)


def scan_output_texts(texts, P, where, spec=None):
    """Warnings for generated customer facing text (deck, workbook, Blueprint). Proper names are left as written."""
    names = proper_names(spec or {})
    warn = []
    for path, text in texts:
        if not isinstance(text, str) or not text:
            continue
        for n in names:
            text = text.replace(n, "")
        for kind, what in text_issues(text, P):
            warn.append(f"output: {where} {path} has a {kind} issue near '{what}'")
    return warn

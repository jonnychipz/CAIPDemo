"""Use case catalog tools for the microsoft-iq-use-case-explorer skill. Python 3 standard library only: jsonschema is used
when it is installed (a built-in validator covers the schema otherwise) and Playwright for Python runs verify-html.

python explorer.py new --company "Name" --out use-case-catalog.json [--short S] [--industry I] [--fictional] [--date YYYY-MM-DD]
python explorer.py check use-case-catalog.json [--audience internal|customer]
python explorer.py prompts use-case-catalog.json [--write] [--force]        each use case's experience builder prompt
python explorer.py build use-case-catalog.json explorer.html [--audience internal|customer] [--brand-kit DIR]
                         [--brand "#primary,#primaryDark,#accent"] [--logo FILE] [--account-brief FILE]
python explorer.py verify-html explorer.html [--shots DIR]                  headless browser check; prints a JSON verdict
python explorer.py export explorer.html [customer.html] [--account-brief FILE]   the customer copy, without a browser

It reads and writes only the files you name. check and build exit 1 on an ERROR; verify-html exits 0 (good), 1 (problems)
or 3 (no browser could start). The internal build with --account-brief adds the internal layers (the seller's work context
and the IQ pipeline from microsoft-iq-account-positioning, with suggested links to use cases). The customer build strips the
seller-only fields, never carries the internal layers, and refuses to write a page that carries an internal term, a competitor
name, an internal link or, with --account-brief, any of the brief's internal content (account_brief.leaks, the field leak gate).
Every internal build also carries that customer build of the same catalog, gated the same way: the page's Customer copy button
downloads it, and export writes it (--no-customer-copy leaves it out)."""
import argparse
import base64
import copy
import datetime
import difflib
import gzip
import html
import json
import os
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KIND = "microsoft-iq-use-case-catalog"
BRIEF_KIND = "microsoft-iq-account-brief"
BUILDER_SKILL = "microsoft-iq-field-experience-builder"
BUILDER_PUBLIC = "the Microsoft IQ Experience Builder"
# The name of the field builder's internal guide, as its build_guide.py titles the page; build_field_plugin.py fails when they differ
GUIDE_NAME = "Seller Prep Guide"
TEMPLATE = os.path.join(HERE, "house-template.html")
PLACEHOLDER = "__CATALOG_DATA__"
IQS = [
    {"key": "work", "name": "Work IQ", "descriptor": "How your people work", "question": "Who is working on this?"},
    {"key": "fabric", "name": "Fabric IQ", "descriptor": "The state of your business", "question": "What is the business impact?"},
    {"key": "foundry", "name": "Foundry IQ", "descriptor": "Your institutional knowledge", "question": "What do we already know?"},
    {"key": "web", "name": "Web IQ", "descriptor": "How you connect to the real world", "question": "What is happening outside?"},
]
IQ_NAME = {q["key"]: q["name"] for q in IQS}
LEVERS = {"faster": "Faster (revenue)", "smarter": "Smarter (margin)", "leaner": "Leaner (cost)", "safer": "Safer (risk)"}
EXPERIENCES = {"console": "console", "copilot": "Microsoft Copilot", "teams": "Teams", "website": "website", "voice": "voice"}
DEFAULT_BRAND = {"primary": "#0F4C81", "primaryDark": "#0A3559", "accent": "#E0592A"}
DEFAULT_FLOORS = [{"id": "customer", "name": "Customer-facing"}, {"id": "operations", "name": "Operations"}, {"id": "corporate", "name": "Corporate"}]
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
INTERNAL_SKILLS = re.compile(r"\bmicrosoft-iq-(?:field-experience-builder|account-positioning|use-case-explorer|field-guide)\b")
# The make-it-real slot of the draft composer: microsoft-iq-field-make-it-real fills the skill name and its prompt template when it
# ships (placeholders {company}, {short}, {useCase}, {department}, {plugin}, {iqs}, {persona}). Empty: the composer hides the draft.
MAKE_IT_REAL = {"skill": "", "prompt": ""}
# The internal layers' labels travel in the internal build's data only, so the customer page never carries these words.
INTERNAL_UI = {"classification": "Microsoft Confidential", "layer": "Microsoft internal \u00b7 from your account brief",
               "work": "Work context", "workLong": "Your work context (Work IQ)", "pipe": "IQ pipeline", "open": "Open in MSX",
               "confirmed": "Confirmed", "suggested": "Suggested", "unlinked": "Not linked to a room yet", "item": "milestone",
               "items": "milestones", "workItem": "work item", "workItems": "work items", "matched": "matched",
               "confirmHow": "Confirm a suggestion by adding it to the catalog\u2019s links, then build again.",
               "owners": "with", "noWork": "Work context was not collected in the brief.", "related": "Related use case",
               "inRoom": "In this room", "elsewhere": "Elsewhere in the house", "via": "from the brief\u2019s use case",
               "cardHow": "Select an IQ: its links light up across the house and the list opens in the panel.",
               "badgeWork": "work items", "badgePipe": "milestones", "toggle": "Microsoft internal: from your account brief",
               "buildNote": "Every prompt starts from your account brief, so the builder also focuses its prep guide on this account."}
MSX_ID = re.compile(r"\b7-[0-9A-F]{10}\b")
# The seller-note labels and the seller's Web IQ access check travel in the internal build's data too, so a customer page carries none
# of them, not even in its code.
SELLER_UI = {"note": "Seller note \u00b7 internal", "noteShort": "Seller note", "notes": "Seller notes", "notesDesc": "Internal: seller notes",
             "notesWork": " and your work context", "notesHead": "seller notes", "never": "never send this draft to the customer.",
             "wqAccess": "Check the current access on the Web IQ page before you offer it.", "wqPage": "Web IQ page",
             "wqUrl": "https://www.microsoft.com/en-us/webiq"}
# The internal page's customer copy: the same catalog built for the customer audience and gated like build --audience customer, carried
# gzip-compressed (mtime 0, so a build is reproducible) and base64-encoded in one script element. The Customer copy dialog's words
# travel in the internal build's data; {short}, {date} and {name} are filled in the page.
COPY_TAG = re.compile(r'<script type="application/octet-stream" id="customer-copy" data-name="([^"]*)">([A-Za-z0-9+/=\s]*)</script>')
SHARE_UI = {"button": "Customer copy", "aria": "Customer copy: this explorer without the internal content, to share with {short}",
            "title": "A copy to share with {short}",
            "lead": "The same house, rooms, use cases and business plugins, as one page you can send. It was built for the customer audience and "
                    "passed the customer gate.",
            "keepsT": "It keeps", "leavesT": "It leaves out", "ok": "Built and checked on {date}. Review every line before you share it.",
            "none": "This page has no customer copy:", "fix": "Fix these in the catalog for the customer audience, then build the page again.",
            "preview": "Preview", "download": "Download", "close": "Close the customer copy",
            "blocked": "The browser blocked the preview window: use Download.", "done": "Downloaded {name}. Review every line before you share it.",
            "unsupported": "This browser cannot unpack the copy: open the page in Microsoft Edge or Chrome, or run explorer.py export."}
# What only a later release ships: no page names it while the make-it-real slot is empty
LATER_ONLY = ("microsoft-iq-field-make-it-real", "Dev Pack", "MAKE-IT-REAL.md")
# Web IQ Playground: the vocabulary shared with the account brief and the customer edition (webiq-vocabulary.json). house-template.html
# draws the block from its WQ; the build checks each use case's webIq against these. No access or release state, price or performance figure.
WQ_PLAY = {"cta": "Test it in the Web IQ Playground", "link": "Open the Web IQ Playground", "url": "https://webiq.microsoft.ai/playground"}
WQ_PORTAL = "https://webiq.microsoft.ai/"
WQ_KEYS = ("auto", "web", "news", "images", "videos", "places", "browse")
WQ_STATE = re.compile(r"\b(?:limited access|private preview|public preview|in preview|generally available|general availability|broadly available|latency|"
                      r"milliseconds|benchmarks?|per 1,?000 (?:calls|queries|requests|transactions))\b", re.I)
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------- the customer gate ----------
# TERMS and ALLOWED are copied unchanged from internal_terms.py (Microsoft IQ Experience Builder repository, 30 Nov 2026):
# the Microsoft-internal terms the customer edition must never carry, and the boundary rules allowed to name them.
TERMS = re.compile(r"\bMSX\b|\bTPID\b|\bFY\d\d\s+Conversation|\bATM\s+tag\b|frontier-discovery|IQ\s+Accelerator|industry[- ]packs?\b"
                   r"|Seller\s+Prep\s+Guide|seller\s+edition|Microsoft-internal", re.I)
ALLOWED = (
    "They never carry the IQ Accelerator, Microsoft-internal execution or commercial positioning.",
    "no IQ Accelerator or Microsoft-internal execution content.",
    "no IQ Accelerator, industry-pack steps or Microsoft-internal engagement positioning.",
    "The customer edition never includes the IQ Accelerator or its industry-pack steps, Microsoft-internal workshop or engagement "
    "positioning, or hidden accelerator output.",
    "accelerator: /IQ Accelerator|industry pack/i.test(document.body.innerText)",
    "the customer guide mentions the IQ Accelerator or an industry pack",
)
# the field terms this skill adds: all-caps acronyms match case-sensitively, words case-insensitively, at word boundaries
FIELD_CS = re.compile(r"\b(?:MSX|TPID|ACR|MACC|PBO|ECIF)\b")
FIELD_CI = re.compile(r"\b(?:pipelines?|milestones?|archetypes?|propensity|propensities|attainment|Go\s+Big|Microsoft\s+Confidential|Microsoft\s+internal|"
                      r"Deal\s+Desk|quotas?)\b", re.I)
COMPETITOR_CS = re.compile(r"\bAWS\b")
COMPETITOR_CI = re.compile(r"\b(?:Google|Salesforce|Snowflake|Databricks)\b", re.I)
DATA_URI = re.compile(r"data:image/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=]+")

# ---------- the content rules ----------
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
PCT = re.compile(r"\d\s*(?:%|percent\b|per\s*cent\b|pct\b)", re.I)
MONEY = re.compile(r"[$\u20ac\u00a3\u00a5]\s*\d|\b\d[\d,.]*\s*(?:k|m|mn|bn|million|billion|thousand)?\s*(?:USD|EUR|GBP|dollars?|euros?)\b", re.I)
MULT = re.compile(r"\b\d+(?:\.\d+)?\s*[x\u00d7](?=\W|$)|\b\d+(?:\.\d+)?\s*times\s+(?:faster|quicker|more|less|fewer|higher|lower|better|greater|cheaper|as)\b", re.I)
DURATION = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:hours?|hrs?|h|minutes?|mins?|days?|weeks?|months?)\b", re.I)
SAVED = re.compile(r"\b(?:sav(?:e|es|ed|ing|ings)|faster|sooner|earlier|quicker|less|fewer|shorter|reduc\w*|cuts?|back|freed?|reclaim\w*|instead\s+of)\b", re.I)
BY_N = re.compile(r"\b(?:by|up to|over|more than|at least)\s+\d|\bfrom\s+\d[\d,.]*\s*\w*\s+(?:down |up )?to\s+\d", re.I)
LABEL_NUMBER = re.compile(r"\b(?:Scope|Tier|Level|Phase|Class|Type|Grade|Stage|Category|Gen|Generation|Wave|Day|Q|H|FY)\s?-?\d+"
                          r"(?:\s*(?:,|and|&|/|or)\s*\d+)*\b", re.I)
RELEASE = re.compile(r"\bgenerally available\b|\bgeneral availability\b|\bpreview\b|\bbeta\b|\bcoming soon\b|\brelease state\b", re.I)
RELEASE_GA = re.compile(r"\bGA\b")
MIQ_STATE = re.compile(r"\bMicrosoft IQ\b[^.;]{0,40}?\b(?:is|are|now)\b[^.;]{0,24}?(?:\bGA\b|generally available|general availability|\bpreview\b)", re.I)
IQ_MODEL = re.compile(r"\b(?:Microsoft|Work|Fabric|Foundry|Web)\s+IQ\s+(?:is\s+(?:an?\s+|the\s+)?)?(?:(?:AI|language|foundation|large language|reasoning|frontier)\s+)?"
                      r"(?:models?|LLMs?|model tiers?)\b|\bIQs?\s+(?:is|are)\s+(?:an?\s+)?(?:(?:AI|language|foundation)\s+)?(?:models?|LLMs?)\b", re.I)
# pricing: a price word in the same clause as a Microsoft offering (business words like "commodity price" or "pricing
# decisions" stay fine on their own)
PRICE = re.compile(r"[$\u20ac\u00a3]\s*\d|\bpriced\b|\bper\s+(?:user|seat)(?:\s+per\s+month)?\b|\blicen[cs]e (?:fees?|costs?|prices?)\b|"
                   r"\bat no (?:extra |additional )?cost\b|\blist prices?\b|\bIQ\s+SKUs?\b|\bSKUs?\s+(?:for|of)\s+(?:Microsoft|Work|Fabric|Foundry|Web)\s+IQ\b|"
                   r"\b(?:Microsoft|Work|Fabric|Foundry|Web)\s+IQ\s+(?:costs?|prices?|pricing)\b", re.I)
MSFT = re.compile(r"\bMicrosoft\b|\b(?:Work|Fabric|Foundry|Web)\s+IQ\b|\bCopilot\b|\bAzure\b|\bAgent 365\b|\bE[57]\b", re.I)
NOT_PRICED = re.compile(r"\b(?:no|not an?|never|without)\b[^.;]{0,24}\b(?:SKUs?|prices?|pricing|quote)\b", re.I)
DATABRICKS_AGAINST = re.compile(r"(?:replac\w*|instead of|versus|\bvs\b\.?|against|displac\w*|migrat\w*\s+(?:off|from|away)|move\s+(?:off|away)|rip\w*\s+out|"
                                r"retir\w*|sunset\w*)[^.;]{0,60}\bDatabricks\b|\bDatabricks\b[^.;]{0,60}(?:replac\w*|displac\w*|retir\w*|sunset\w*)", re.I)
PUBLIC_ONLY = re.compile(r"sharepoint\.com|sharepoint-df|onedrive\.|1drv\.ms|teams\.microsoft\.com|teams\.cloud\.microsoft|outlook\.(?:office|live|cloud)|"
                         r"\.crm\d*\.dynamics\.com|msxinsights|microsoftsales|\.corp\.microsoft\.com|\beng\.ms\b|powerbi\.com/groups", re.I)
FICTIONAL_HOST = re.compile(r"^https?://(?:[\w-]+\.)*example\.(?:com|org|net)(?:[/:?#]|$)", re.I)
NAME_LIKE = re.compile(r"^(?:Dr\.?\s|Mr\.?\s|Ms\.?\s|Mrs\.?\s)?[A-Z][a-z\u00e0-\u00ff'\u2019-]+(?:\s[A-Z][a-z\u00e0-\u00ff'\u2019-]+){1,2}$")
ROLE_WORDS = set("""manager engineer director lead leader head chief officer vp president analyst specialist planner buyer owner coordinator
supervisor inspector agent representative rep consultant controller accountant technician operator executive advisor adviser architect developer
designer nurse physician clinician counsel lawyer recruiter scientist partner associate principal underwriter adjuster steward administrator
assistant marketer strategist auditor merchandiser dispatcher pharmacist therapist educator teacher caseworker officer clerk agent""".split())


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(obj, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


SCHEMA = load(os.path.join(HERE, "catalog.schema.json"))


# ---------- the schema: jsonschema when installed, else the subset catalog.schema.json uses ----------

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
            out.append(f"{path}: {inst[:80]!r} does not match {schema['pattern']}")
    if isinstance(inst, list):
        if len(inst) < schema.get("minItems", 0):
            out.append(f"{path}: {len(inst)} items; at least {schema['minItems']}")
        if len(inst) > schema.get("maxItems", 10 ** 9):
            out.append(f"{path}: {len(inst)} items; at most {schema['maxItems']}")
        if schema.get("uniqueItems"):
            seen = [json.dumps(v, sort_keys=True) for v in inst]
            if len(set(seen)) != len(seen):
                out.append(f"{path}: items must be unique")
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


def schema_errors(cat):
    try:
        import jsonschema
        v = jsonschema.Draft202012Validator(SCHEMA)
        out = []
        for e in sorted(v.iter_errors(cat), key=lambda e: [str(p) for p in e.absolute_path]):
            p = "$" + "".join(f"[{x}]" if isinstance(x, int) else f".{x}" for x in e.absolute_path)
            out.append(f"{p}: {e.message[:300]}")
        return out
    except ImportError:
        return validate(cat, SCHEMA)


# ---------- helpers ----------

def arr(x):
    return x if isinstance(x, list) else []


def obj(x):
    return x if isinstance(x, dict) else {}


def text(x):
    return x if isinstance(x, str) else ""


def clauses(s):
    return [c for c in re.split(r"(?<=[.;!?])\s+|\s+[\u2014\u2013-]\s+", s) if c.strip()]


def value_claim(s):
    """The first digit-bearing value claim in s (a %, a currency amount, 'Nx faster', time saved, 'by N'), else None.
    Years are not claims."""
    for c in clauses(s):
        t = YEAR.sub("the year", c)
        for rx in (PCT, MONEY, MULT, BY_N):
            if rx.search(t):
                return c.strip()[:90]
        if DURATION.search(t) and SAVED.search(t):
            return c.strip()[:90]
    return None


def other_number(s):
    t = LABEL_NUMBER.sub("", YEAR.sub("", s))
    m = re.search(r"\d[\d,.]*", t)
    return m.group(0) if m else None


def article(role):
    w = role.split()[0] if role.split() else ""
    if w.isupper() and len(w) > 1:
        return "an" if w[0] in "AEFHILMNORSX" else "a"
    lw = w.lower()
    if re.match(r"(?:uni|use|usa|eu|one)", lw):
        return "a"
    return "an" if lw[:1] in "aeiou" else "a"


def lower_first(s):
    return s[:1].lower() + s[1:] if len(s) > 1 and not s[1:2].isupper() else s


def iq_list(keys):
    names = [IQ_NAME[k] for k in ("work", "fabric", "foundry", "web") if k in keys]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else "Work IQ"


def one_line_process(steps, limit=330):
    out = ""
    for s in [text(x).strip().rstrip(".") for x in arr(steps) if text(x).strip()]:
        nxt = s if not out else out + " \u2192 " + s
        if len(nxt) > limit and out:
            return out + " \u2192 \u2026"
        out = nxt
    return out


def build_prompt(cat, dept, uc, customer=False):
    co = obj(cat.get("company"))
    who = BUILDER_PUBLIC if customer else f"the {BUILDER_SKILL} skill"
    role = text(obj(uc.get("persona")).get("role")).strip() or "business user"
    plugin = obj(uc.get("plugin"))
    keys = [text(obj(q).get("iq")) for q in arr(uc.get("iqs"))]
    exp = EXPERIENCES.get(text(uc.get("leadExperience")), "Microsoft Copilot")
    app = text(uc.get("app")).strip()
    head = (f"Use {who} to build the Microsoft IQ experience for {text(co.get('name'))}: the use case is \"{text(uc.get('name'))}\" in "
            f"{text(dept.get('name'))}" + (f", and the app is \"{app}\"" if app else "") + f"; the persona is {article(role)} {lower_first(role)}; "
            f"the business plugin is \"{text(plugin.get('name'))}\" ({one_line_process(plugin.get('process'))})")
    tail = f"; ground the agents in {iq_list(keys)}; lead with the {exp} experience."
    # what is inside the plugin, so the demo's business plugin matches the one the seller explored; trimmed to keep the prompt short
    sk = [text(obj(s).get("name")).strip() for s in arr(plugin.get("skills")) if text(obj(s).get("name")).strip()]
    tb = text(obj(plugin.get("toolbox")).get("name")).strip()
    quote = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    for n, t in ((3, tb), (2, tb), (3, ""), (2, ""), (1, ""), (0, "")):
        names = ['"' + s + '"' for s in sk[:n]]
        mid = ("; its skills are " + quote(names) if names else "") + ('; its Foundry toolbox is "' + t + '"' if t else "")
        if len(head + mid + tail) <= 990 or not (sk or tb):
            return head + mid + tail
    return head + tail


# The account brief clause: the internal build adds it to every prompt when --account-brief matches, and nowhere else
BRIEF_CLAUSE = re.compile(r"\s+and its [A-Z][\w ]{0,30}?Prep Guide(?= for )|,\s*starting from (?:its|the) account brief from the "
                          r"microsoft-iq-account-positioning skill(?=:)|\s*Start from the account brief from the microsoft-iq-account-positioning "
                          r"skill[^.]*\.", re.I)
PROMPT_HEAD = re.compile(r"^(Use the microsoft-iq-field-experience-builder skill to build the Microsoft IQ experience) for (.+?):")


def base_prompt(prompt):
    return BRIEF_CLAUSE.sub("", text(prompt)).strip()


def with_brief(prompt):
    """The internal prompt when the build has the seller's account brief: the builder starts from it and focuses its prep guide."""
    p = base_prompt(prompt)
    m = PROMPT_HEAD.match(p)
    if m:
        return (f"{m.group(1)} and its {GUIDE_NAME} for {m.group(2)}, starting from its account brief from the microsoft-iq-account-positioning "
                f"skill:" + p[m.end():])
    return p + f" Start from the account brief from the microsoft-iq-account-positioning skill, so its {GUIDE_NAME} is focused on this account."


def customer_prompt(prompt, cat, dept, uc):
    q = re.sub(r"(?:\bthe\s+)?\bmicrosoft-iq-field-experience-builder\b(?:\s+skill\b)?", BUILDER_PUBLIC, base_prompt(prompt), flags=re.I)
    q = re.sub(r"^Use the Microsoft IQ", "Use the Microsoft IQ", q)
    internal = INTERNAL_SKILLS.search(q) or re.search(r"account brief|Prep Guide", q, re.I)
    return build_prompt(cat, dept, uc, customer=True) if internal or not q.strip() else q


def gate_hits(page):
    """Every internal term or competitor name in the text, outside the allowed boundary rules and data URIs."""
    masked = DATA_URI.sub(lambda m: "\0" * len(m.group(0)), page)
    for a in ALLOWED:
        masked = masked.replace(a, "\0" * len(a))
    hits = []
    for rx, label in ((TERMS, "internal term"), (FIELD_CS, "internal term"), (FIELD_CI, "internal term"),
                      (COMPETITOR_CS, "competitor name"), (COMPETITOR_CI, "competitor name")):
        for m in rx.finditer(masked):
            ctx = re.sub(r"\s+", " ", page[max(0, m.start() - 50):m.end() + 50])
            hits.append((page.count("\n", 0, m.start()) + 1, m.group(0), label, ctx))
    return sorted(set(hits))


# a third-party platform is named by its category unless a cited public source shows the company uses a product
CATEGORY = re.compile(r"\b(?:platform|system|systems|service|services|portal|suite|app|application|applications|database|exchange|network|"
                      r"marketplace|registry|feed|feeds|gateway|hub|engine|store|tool|tools|connector|clearinghouse|repository|directory|"
                      r"ledger|desk|interface|api|crm|erp|ehr|emr|lims|qms|mes|wms|tms|hris|pbm|software|solution|solutions)\)?$", re.I)


def check_plugin_parts(plugin, up, keys, errs, warns, cite):
    """What is inside a business plugin: its skills, its Foundry toolbox and the third-party platforms the toolbox reaches."""
    skills = [obj(s) for s in arr(plugin.get("skills"))]
    tools = [obj(t) for t in arr(obj(plugin.get("toolbox")).get("tools"))]
    plats = [obj(p) for p in arr(plugin.get("platforms"))]
    steps = len(arr(plugin.get("process")))
    for what, items in (("skills", skills), ("toolbox.tools", tools), ("platforms", plats)):
        seen = set()
        for i, x in enumerate(items):
            if text(x.get("id")) in seen:
                errs.append(f"{up}.plugin.{what}[{i}].id: {text(x.get('id'))!r} is used twice")
            seen.add(text(x.get("id")))
    tids, pids = {text(t.get("id")) for t in tools}, {text(p.get("id")) for p in plats}
    for i, s in enumerate(skills):
        sp = f"{up}.plugin.skills[{i}]"
        for t in arr(s.get("tools")):
            if t not in tids:
                errs.append(f"{sp}.tools: {t!r} is not a tool of the plugin's toolbox" + (f" ({', '.join(sorted(tids))})" if tids else " (add plugin.toolbox)"))
        for n in arr(s.get("steps")):
            if isinstance(n, int) and n > steps:
                errs.append(f"{sp}.steps: step {n}, but the process has {steps} steps")
    for i, t in enumerate(tools):
        tp = f"{up}.plugin.toolbox.tools[{i}]"
        if text(t.get("platform")) and text(t.get("platform")) not in pids:
            errs.append(f"{tp}.platform: {text(t.get('platform'))!r} is not one of plugin.platforms" + (f" ({', '.join(sorted(pids))})" if pids else ""))
        if text(t.get("iq")) and keys and text(t.get("iq")) not in keys:
            warns.append(f"{tp}.iq: the tool reads {IQ_NAME.get(text(t.get('iq')), text(t.get('iq')))}, but the use case's iqs do not list it")
        if t.get("access") == "write" and t.get("approval") is not True:
            warns.append(f"{tp}: a write tool; a person approves each change to a record and anything sent out (approval: true)")
    for i, p in enumerate(plats):
        pp = f"{up}.plugin.platforms[{i}]"
        cite(p.get("sources"), f"{pp}.sources", required=False)
        if not arr(p.get("sources")) and not CATEGORY.search(text(p.get("name")).strip()):
            warns.append(f"{pp}.name: {text(p.get('name'))!r} reads as a product; name the category (\"Claims administration platform\") "
                         f"unless a cited public source shows the company uses it")
    if plats and not any(text(t.get("platform")) for t in tools):
        warns.append(f"{up}.plugin.platforms: no toolbox tool reaches them; set platform on the tools that do")
    if not skills or not tools:
        warns.append(f"{up}.plugin: add skills and a toolbox (references/catalog.md, section 3a) so the plugin view shows what is inside it; "
                     f"without them the page sketches them from the process and the IQs")


def walk_strings(o, path="$"):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from walk_strings(v, f"{path}.{k}")


SELLER_ONLY = re.compile(r"\.positioning\.seller$")


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except Exception:
        return None


# ---------- check ----------

def check_catalog(cat, audience=None):
    errs, warns = [], []
    if not isinstance(cat, dict):
        return ["$: the catalog must be a JSON object"], []
    audience = audience or cat.get("audience") or "internal"
    errs += schema_errors(cat)
    co, research = obj(cat.get("company")), obj(cat.get("research"))
    sources = [obj(s) for s in arr(research.get("sources"))]
    known = {text(s.get("id")) for s in sources}
    cited = set()

    def cite(ids, path, required=True):
        ids = [i for i in arr(ids) if isinstance(i, str)]
        if required and not ids:
            errs.append(f"{path}: cite at least one source id from research.sources")
        for i in ids:
            cited.add(i)
            if i not in known:
                errs.append(f"{path}: unknown source id {i!r}" + (f" (did you mean {difflib.get_close_matches(i, sorted(known), n=1)[0]}?)"
                                                                 if difflib.get_close_matches(i, sorted(known), n=1) else ""))

    def dup(items, what, path):
        seen = {}
        for i, x in enumerate(items):
            k = text(obj(x).get("id"))
            if k and k in seen:
                errs.append(f"{path}[{i}].id: {what} id {k!r} is already used at {path}[{seen[k]}]")
            seen.setdefault(k, i)

    # the fixed IQ block
    got = [{k: obj(q).get(k) for k in ("key", "name", "descriptor", "question")} for q in arr(cat.get("iqs"))]
    if got != IQS:
        errs.append("$.iqs: the IQ block is fixed (work, fabric, foundry, web with their descriptors and questions); write it as explorer.py new does")
    # sources
    dup(sources, "source", "$.research.sources")
    rdate = parse_date(text(research.get("date")))
    if text(research.get("date")) and not rdate:
        errs.append(f"$.research.date: {research.get('date')!r} is not a real date")
    fictional = co.get("fictional") is True
    for i, s in enumerate(sources):
        p, url = f"$.research.sources[{i}]", text(s.get("url"))
        d = parse_date(text(s.get("retrieved")))
        if text(s.get("retrieved")) and not d:
            errs.append(f"{p}.retrieved: {s.get('retrieved')!r} is not a real date")
        elif d and rdate and d > rdate:
            warns.append(f"{p}.retrieved: {d} is after the research date {rdate}")
        if PUBLIC_ONLY.search(url):
            errs.append(f"{p}.url: public sources only; {url[:80]} is internal or tenant content")
        if fictional and not (s.get("fictional") is True and FICTIONAL_HOST.match(url)):
            warns.append(f"{p}: a fictional example's sources should be example.com pages marked \"fictional\": true")
        if not fictional and (s.get("fictional") is True or FICTIONAL_HOST.match(url)):
            errs.append(f"{p}: a real company's catalog cannot cite fictional or example.com sources")
    for i, pr in enumerate(arr(co.get("priorities"))):
        cite(obj(pr).get("sources"), f"$.company.priorities[{i}].sources")
    # floors and departments
    floors = [obj(f) for f in arr(cat.get("floors"))]
    dup(floors, "floor", "$.floors")
    floor_ids = {text(f.get("id")) for f in floors}
    depts = [obj(d) for d in arr(cat.get("departments"))]
    if not 4 <= len(depts) <= 12:
        errs.append(f"$.departments: {len(depts)} departments; the house holds 4 to 12 rooms")
    dup(depts, "department", "$.departments")
    names = {}
    uc_seen = {}
    short = text(co.get("short")).strip()
    ciq = obj(cat.get("companyIq"))
    splugs = [obj(p) for p in arr(ciq.get("plugins"))]
    dup(splugs, "shared plugin", "$.companyIq.plugins")
    shared_ids = {text(p.get("id")) for p in splugs if text(p.get("id"))}
    shared_use = {}
    for di, d in enumerate(depts):
        dp = f"$.departments[{di}]"
        nm = text(d.get("name")).strip().lower()
        if nm in names:
            errs.append(f"{dp}.name: {d.get('name')!r} is already a room at $.departments[{names[nm]}]")
        names.setdefault(nm, di)
        if text(d.get("floor")) not in floor_ids:
            errs.append(f"{dp}.floor: {d.get('floor')!r} is not a floor id ({', '.join(sorted(floor_ids))})")
        ucs = [obj(u) for u in arr(d.get("useCases"))]
        if not 2 <= len(ucs) <= 5:
            errs.append(f"{dp}.useCases: {len(ucs)} use cases; each room holds 2 to 5")
        for fi, fa in enumerate(arr(d.get("focusAreas"))):
            cite(obj(fa).get("sources"), f"{dp}.focusAreas[{fi}].sources")
        for qi, q in enumerate(arr(d.get("discovery"))):
            if isinstance(q, str) and not q.rstrip().endswith("?"):
                warns.append(f"{dp}.discovery[{qi}]: a discovery question should end with a question mark")
        pos = obj(d.get("positioning"))
        cite(pos.get("sources"), f"{dp}.positioning.sources", required=False)
        for k in ("customer", "seller"):
            claim = value_claim(text(pos.get(k)))
            if claim and not arr(pos.get("sources")):
                errs.append(f"{dp}.positioning.{k}: a number claim ({claim!r}) with no source: cite one in positioning.sources or say it in words")
        if audience == "internal" and not text(pos.get("seller")).strip():
            warns.append(f"{dp}.positioning.seller: add a short seller note (how to open, who to involve)")
        for ui, u in enumerate(ucs):
            up = f"{dp}.useCases[{ui}]"
            uid = text(u.get("id"))
            if uid and uid in uc_seen:
                errs.append(f"{up}.id: use case id {uid!r} is already used at {uc_seen[uid]}")
            uc_seen.setdefault(uid, up)
            keys = [text(obj(q).get("iq")) for q in arr(u.get("iqs"))]
            if len(set(keys)) != len(keys):
                errs.append(f"{up}.iqs: each IQ at most once")
            if len(set(keys)) == 1:
                warns.append(f"{up}.iqs: one IQ only; most use cases tie two or more together (see references/catalog.md)")
            wq = u.get("webIq")
            if "web" in keys and not isinstance(wq, dict):
                warns.append(f"{up}.webIq: it draws on Web IQ; add the Web IQ Playground verticals it needs and one public query (see references/catalog.md)")
            elif isinstance(wq, dict):
                if "web" not in keys:
                    warns.append(f"{up}.webIq: the use case does not draw on Web IQ, so the page does not show it; add the web IQ or drop webIq")
                q = text(wq.get("query")).strip()
                if not q:
                    warns.append(f"{up}.webIq.query: write one public query from the use case, as someone would type it")
                else:
                    m = WQ_STATE.search(q)
                    if m:
                        errs.append(f"{up}.webIq.query: {m.group(0)!r}: a sample query carries no access, release or performance words")
                    if MSX_ID.search(q) or re.search(r"\b\d{6,}\b", q) or MONEY.search(q):
                        errs.append(f"{up}.webIq.query: an ID or an amount in a public query")
                    if len(q.split()) > 25:
                        warns.append(f"{up}.webIq.query: {len(q.split())} words; keep it under about 20")
            plugin = obj(u.get("plugin"))
            if short and not text(plugin.get("name")).lower().startswith(short.lower()):
                warns.append(f"{up}.plugin.name: frame it as \"{short} <process> plugin\"")
            for sp, s in walk_strings(plugin, f"{up}.plugin"):
                m = RELEASE.search(s) or RELEASE_GA.search(s)
                if m:
                    errs.append(f"{sp}: release-state wording ({m.group(0)!r}) on a business plugin: business plugins have no release state to quote"
                                + (" (for a process step, say review or check)" if m.group(0).lower() == "preview" else ""))
            check_plugin_parts(plugin, up, keys, errs, warns, cite)
            val = obj(u.get("value"))
            cite(val.get("sources"), f"{up}.value.sources", required=False)
            vsrc = bool(arr(val.get("sources")))
            for k, s in [("hypothesis", text(val.get("hypothesis")))] + [(f"kpis[{i}]", text(x)) for i, x in enumerate(arr(val.get("kpis")))]:
                claim = value_claim(s) or (PCT.search(s) and s)
                if claim and not vsrc:
                    errs.append(f"{up}.value.{k}: a number claim ({claim[:90]!r}) with no source: name the KPI and the lever, or cite a dated source in value.sources")
                elif not claim and other_number(s) and not vsrc:
                    warns.append(f"{up}.value.{k}: {other_number(s)!r} reads as a number claim; cite a source in value.sources or drop it")
            for i, k in enumerate(arr(val.get("kpis"))):
                if isinstance(k, str) and len(k.split()) > 6:
                    warns.append(f"{up}.value.kpis[{i}]: a KPI is a name (six words at most)")
            pos = obj(u.get("positioning"))
            cite(pos.get("sources"), f"{up}.positioning.sources", required=False)
            for k in ("customer", "seller"):
                claim = value_claim(text(pos.get(k)))
                if claim and not arr(pos.get("sources")):
                    errs.append(f"{up}.positioning.{k}: a number claim ({claim!r}) with no source: cite one in positioning.sources or say it in words")
            if audience == "internal" and not text(pos.get("seller")).strip():
                warns.append(f"{up}.positioning.seller: add a short seller note")
            for k, s in [("summary", text(u.get("summary")))] + [(f"iqs[{i}].why", text(obj(q).get("why"))) for i, q in enumerate(arr(u.get("iqs")))]:
                claim = value_claim(s)
                if claim:
                    errs.append(f"{up}.{k}: a number claim ({claim!r}) where no source can be cited: say it in words")
            cite(obj(u.get("resonance")).get("sources"), f"{up}.resonance.sources")
            role = text(obj(u.get("persona")).get("role")).strip()
            if role and NAME_LIKE.match(role) and not (set(re.findall(r"[a-z]+", role.lower())) & ROLE_WORDS):
                errs.append(f"{up}.persona.role: {role!r} looks like a person's name; use a role")
            prompt = text(u.get("prompt"))
            if prompt:
                need = [("the company", [text(co.get("name")), short]), ("the use case name", [text(u.get("name"))]),
                        ("the plugin name", [text(plugin.get("name"))]), ("the department", [text(d.get("name"))])]
                miss = [w for w, alts in need if not any(a and a.lower() in prompt.lower() for a in alts)]
                if miss:
                    warns.append(f"{up}.prompt: it does not name {', '.join(miss)}; explorer.py prompts --write --force rewrites it from the template")
                if BUILDER_SKILL not in prompt and BUILDER_PUBLIC.lower() not in prompt.lower():
                    warns.append(f"{up}.prompt: it should start \"Use the {BUILDER_SKILL} skill to build ...\"")
                if BRIEF_CLAUSE.search(prompt) or re.search(r"account brief|Prep Guide", prompt, re.I):
                    warns.append(f"{up}.prompt: leave the account brief and the prep guide to the build: with --account-brief it adds them to every "
                                 f"internal prompt; explorer.py prompts --write --force rewrites it from the template")
            if not arr(u.get("customerPrompts")):
                warns.append(f"{up}.customerPrompts: add one to three prompts the {role or 'persona'} would type to the agent (the try-it prompts in the drafts)")
            for si, sid in enumerate(arr(u.get("shared"))):
                if sid not in shared_ids:
                    errs.append(f"{up}.shared[{si}]: {sid!r} is not a companyIq.plugins id" + (f" ({', '.join(sorted(shared_ids))})" if shared_ids else " (add companyIq first)"))
                else:
                    shared_use.setdefault(sid, {"rooms": set(), "ucs": 0})
                    shared_use[sid]["rooms"].add(text(d.get("id")))
                    shared_use[sid]["ucs"] += 1
    # the company's own IQ: shared business plugins, reused across rooms
    if not ciq:
        warns.append("$.companyIq: add the company's own IQ (2 to 8 shared business plugins the rooms reuse) so the house shows its base")
    for pi, sp in enumerate(splugs):
        pp, sid = f"$.companyIq.plugins[{pi}]", text(sp.get("id"))
        if short and not text(sp.get("name")).lower().startswith(short.lower()):
            warns.append(f"{pp}.name: frame it as \"{short} <process> plugin\"")
        use = shared_use.get(sid)
        if not use:
            warns.append(f"{pp}: no use case reuses {sid!r}; list it in the shared field of the use cases that reuse it, or drop it")
        elif len(use["rooms"]) < 2:
            warns.append(f"{pp}: {sid!r} is reused in one room only; a shared plugin is captured once and reused across rooms")
        for k, s in [("summary", text(sp.get("summary")))] + [(f"captures[{i}]", text(x)) for i, x in enumerate(arr(sp.get("captures")))]:
            claim = value_claim(s)
            if claim:
                errs.append(f"{pp}.{k}: a number claim ({claim!r}) where no source can be cited: say it in words")
        seen_sk = set()
        for ki, s in enumerate(obj(x) for x in arr(sp.get("skills"))):
            if text(s.get("id")) in seen_sk:
                errs.append(f"{pp}.skills[{ki}].id: {text(s.get('id'))!r} is used twice")
            seen_sk.add(text(s.get("id")))
            if arr(s.get("tools")) or arr(s.get("steps")):
                warns.append(f"{pp}.skills[{ki}]: a shared plugin has no toolbox or process of its own; leave tools and steps out")
    claim = value_claim(text(ciq.get("summary")))
    if claim:
        errs.append(f"$.companyIq.summary: a number claim ({claim!r}) where no source can be cited: say it in words")
    seen_links = set()
    dept_ids = {text(d.get("id")) for d in depts}
    for li, ln in enumerate(arr(cat.get("links"))):
        ln = obj(ln)
        if not (text(ln.get("milestone")) or text(ln.get("workItem"))):
            errs.append(f"$.links[{li}]: name the milestone or the workItem it links")
        if not (text(ln.get("useCase")) or text(ln.get("room"))):
            errs.append(f"$.links[{li}]: name the useCase or the room it links to")
        if text(ln.get("useCase")) and text(ln.get("useCase")) not in uc_seen:
            errs.append(f"$.links[{li}].useCase: {ln.get('useCase')!r} is not a use case id")
        if text(ln.get("room")) and text(ln.get("room")) not in dept_ids:
            errs.append(f"$.links[{li}].room: {ln.get('room')!r} is not a department id")
        key = (text(ln.get("milestone")), text(ln.get("workItem")), text(ln.get("useCase")), text(ln.get("room")))
        if key in seen_links:
            warns.append(f"$.links[{li}]: the same link is listed twice")
        seen_links.add(key)
    per_floor = {}
    for d in depts:
        per_floor[text(d.get("floor"))] = per_floor.get(text(d.get("floor")), 0) + 1
    for f in floors:
        n = per_floor.get(text(f.get("id")), 0)
        if n == 0:
            warns.append(f"$.floors: {f.get('name')!r} has no rooms; drop it")
        elif n > 6:
            warns.append(f"$.floors: {f.get('name')!r} holds {n} rooms; spread them over more floors so the house stays readable")
    for s in sources:
        if text(s.get("id")) and text(s.get("id")) not in cited:
            warns.append(f"$.research.sources: {s.get('id')!r} is never cited")
    # the guardrails, over every string the page shows
    for p, s in walk_strings({k: v for k, v in cat.items() if k not in ("brand", "iqs", "links")}):
        if p.endswith(".url") or p.endswith(".id") or re.search(r"\.sources\[\d+\]$|\.shared\[\d+\]$", p):
            continue
        seller = bool(SELLER_ONLY.search(p))
        if MIQ_STATE.search(s):
            errs.append(f"{p}: never one release state for Microsoft IQ as a whole; give a state per capability, dated, or none")
        if p.startswith("$.companyIq.plugins"):
            m = RELEASE.search(s) or RELEASE_GA.search(s)
            if m:
                errs.append(f"{p}: release-state wording ({m.group(0)!r}) on a shared business plugin: business plugins have no release state to quote")
        elif not p.split(".")[-1].startswith("plugin") and ".plugin." not in p:
            for c in clauses(s):
                if re.search(r"\bplug-?ins?\b", c, re.I) and (RELEASE.search(c) or RELEASE_GA.search(c)):
                    errs.append(f"{p}: release-state wording next to a business plugin ({c[:80]!r}); business plugins have no release state to quote")
                    break
        m = IQ_MODEL.search(s)
        if m:
            errs.append(f"{p}: {m.group(0)!r}: no IQ is a model; say semantic models, knowledge bases or grounding")
        for c in clauses(s):
            if PRICE.search(c) and MSFT.search(c) and not NOT_PRICED.search(c):
                errs.append(f"{p}: pricing wording ({c[:80]!r}); Microsoft IQ is not a SKU and has no price to quote")
                break
        if DATABRICKS_AGAINST.search(s):
            errs.append(f"{p}: never position against Azure Databricks; it coexists (Fabric, Power BI, Purview and Foundry integrate with it)")
        if seller:
            continue
        shown = s if not p.endswith(".prompt") else customer_prompt(s, cat, {}, {})
        for line, term, label, _ in gate_hits(shown):
            msg = f"{p}: {label} {term!r}"
            if audience == "customer":
                errs.append(msg + " in customer content; remove or reword it")
            else:
                warns.append(msg + ": fine for the internal build; the customer build refuses it")
    if audience == "customer" and fictional is False and cat.get("audience") == "internal":
        warns.append("$.audience: building for a customer from an internal catalog: review every customer-facing line first")
    return errs, warns


def summary_line(cat):
    depts = [obj(d) for d in arr(obj(cat).get("departments"))]
    floors = {text(d.get("floor")) for d in depts}
    ucs = sum(len(arr(d.get("useCases"))) for d in depts)
    return f"{len(depts)} rooms on {len(floors)} floor{'s' if len(floors) != 1 else ''} · {ucs} use cases · {len(arr(obj(obj(cat).get('research')).get('sources')))} sources"


def print_findings(errs, warns, cat, path):
    for e in errs:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print(f"{os.path.basename(path)}: {summary_line(cat)} · {len(errs)} error{'s' if len(errs) != 1 else ''}, {len(warns)} warning{'s' if len(warns) != 1 else ''}")


def cmd_check(a):
    cat = load(a.catalog)
    errs, warns = check_catalog(cat, a.audience)
    print_findings(errs, warns, cat, a.catalog)
    sys.exit(1 if errs else 0)


# ---------- new and prompts ----------

def taxonomy():
    try:
        return load(os.path.join(HERE, "departments.json"))
    except Exception:
        return {}


def cmd_new(a):
    if os.path.exists(a.out) and not a.force:
        raise SystemExit(f"{a.out} exists; pass --force to replace it")
    date = a.date or datetime.date.today().isoformat()
    if not parse_date(date):
        raise SystemExit(f"--date {date!r} is not YYYY-MM-DD")
    short = a.short or a.company.split()[0]
    cat = {"kind": KIND, "schemaVersion": 1, "audience": "internal",
           "company": {"name": a.company, "short": short, "industry": a.industry or "", "hq": "", "summary": "", "priorities": [],
                       "fictional": bool(a.fictional)},
           "brand": dict(DEFAULT_BRAND), "research": {"date": date, "sources": []}, "iqs": copy.deepcopy(IQS),
           "floors": copy.deepcopy(DEFAULT_FLOORS), "departments": []}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    save(cat, a.out)
    print(f"Wrote {a.out}: the fixed IQ block, three floors and no departments yet. Research the company (references/research.md), then fill it.")
    T = taxonomy()
    core = [r["name"] for r in arr(T.get("core"))]
    if core:
        print("Starter rooms (keep only what the research supports): " + ", ".join(core))
    ind = (a.industry or "").lower()
    for key, v in obj(T.get("industries")).items():
        if ind and (ind == key or any(m in ind for m in arr(v.get("match")))):
            print(f"{v.get('label')}: " + ", ".join(r["name"] for r in arr(v.get("rooms"))))


def cmd_prompts(a):
    cat = load(a.catalog)
    n = 0
    for d in arr(cat.get("departments")):
        for u in arr(obj(d).get("useCases")):
            if not isinstance(u, dict):
                continue
            p = build_prompt(cat, d, u)
            if a.write:
                if a.force or not text(u.get("prompt")).strip():
                    u["prompt"] = p
                    n += 1
            else:
                print(f"[{u.get('id')}] {p}\n")
    if a.write:
        save(cat, a.catalog)
        print(f"Wrote {n} prompt{'s' if n != 1 else ''} into {a.catalog}" + ("" if a.force else " (existing prompts kept; --force rewrites them)"))


# ---------- build ----------

def mime_of(path, raw):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".svg" or raw[:200].lstrip().startswith(b"<svg") or b"<svg" in raw[:400]:
        return "image/svg+xml"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if raw[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    raise SystemExit(f"{path}: not a PNG, JPEG, GIF, WebP or SVG logo")


def logo_uri(path):
    import base64
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) > 400_000:
        raise SystemExit(f"{path}: {len(raw):,} bytes; use a logo under 400 KB")
    return f"data:{mime_of(path, raw)};base64,{base64.b64encode(raw).decode('ascii')}"


def resolve_brand(brand, kit=None, palette=None, logo=None):
    b = dict(DEFAULT_BRAND)
    b.update({k: v for k, v in obj(brand).items() if v})
    notes = []
    if kit:
        bj = os.path.join(kit, "brand.json")
        if not os.path.isfile(bj):
            raise SystemExit(f"--brand-kit {kit}: no brand.json there (run brand_kit.py --out {kit} first)")
        K = load(bj)
        pal = obj(K.get("palette"))
        for k in ("primary", "primaryDark", "accent"):
            if re.match(r"^#[0-9A-Fa-f]{6}$", text(pal.get(k))):
                b[k] = pal[k]
        lp = text(K.get("logo"))
        cands = [lp, os.path.join(kit, os.path.basename(lp))] if lp else []
        cands += [os.path.join(kit, f"logo.{e}") for e in ("svg", "png", "jpg", "jpeg", "webp", "gif")]
        found = next((c for c in cands if c and os.path.isfile(c)), None)
        if found:
            b["logo"] = logo_uri(found)
        notes.append(f"brand kit {kit}" + (" with its logo" if found else " (no logo: the monogram shows)"))
    if palette:
        parts = [p.strip() for p in palette.split(",")]
        if len(parts) != 3 or not all(re.match(r"^#[0-9A-Fa-f]{6}$", p) for p in parts):
            raise SystemExit('--brand takes "#primary,#primaryDark,#accent", e.g. "#0F4C81,#0A3559,#E0592A"')
        b.update(dict(zip(("primary", "primaryDark", "accent"), parts)))
        notes.append("--brand palette")
    if logo:
        b["logo"] = logo_uri(logo)
        notes.append("--logo")
    return b, notes


def word_in(name, hay):
    if not name:
        return False
    flags = 0 if (name.isupper() or len(name) <= 3) else re.I
    return re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", hay, flags) is not None


# ---------- the internal layers: the seller's account brief on the house (internal build only) ----------
# Words that never make a match on their own: product and program words, generic business words and the company's own name.
GENERIC = set("""about across after also among and are back based been before being between both but can could each every from
further have into just more most must only other over same should some such than that their them then there these they this those
through under using very what when where which while will with within without your ours its fictional synthetic example microsoft
azure foundry fabric search bing grounding copilot studio agent agents service services databricks dbu data platform program programme
programs phase pilot proof concept expansion consumption workload workloads opportunity account accounts deal renewal usage capacity
knowledge base model models analytics insight insights assistant solution solutions project initiative enablement implementation
deployment migration modernization modernisation scale adoption agentic intelligence enterprise global team teams company group
business plan plans new next first wave stage""".split())


def read_brief(path):
    """The account brief, or (None, reason) when it cannot be used. Soft: the internal layers are optional."""
    try:
        B = load(path)
    except Exception as e:
        return None, f"not readable JSON ({e})"
    if not isinstance(B, dict) or B.get("kind") != BRIEF_KIND:
        return None, f"not a {BRIEF_KIND}"
    return B, ""


def name_key(s):
    """A company name for matching: lower case, apostrophes dropped (MSX writes CHILDRENS for Children's), other punctuation as spaces."""
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"['\u2019`]", "", text(s).lower())))


def brief_matches(cat, B):
    """The brief is for this company when one name holds the other as whole words, ignoring case, punctuation and apostrophes."""
    acct = name_key(obj(B.get("account")).get("name"))
    co = obj(cat.get("company"))
    names = [x for x in (name_key(co.get("name")), name_key(co.get("short"))) if x]
    return bool(acct) and any(f" {acct} " in f" {n} " or f" {n} " in f" {acct} " for n in names)


def stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("sses"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def terms(s, drop=()):
    """The distinctive words of s: four letters or more, stemmed, without the generic words and the company's name."""
    out = set()
    for w in re.findall(r"[a-z][a-z0-9]+", text(s).lower().replace("\u2019", "'")):
        w = stem(w)
        if len(w) >= 4 and w not in GENERIC and w not in drop:
            out.add(w)
    return out


def norm_words(s):
    return re.sub(r"[^a-z0-9]+", " ", text(s).lower()).strip()


def same_room(dep, did, dname):
    """A brief's department names a room when it equals the room's id or name, or one holds the other as whole words
    ("Operations" and "Plant Operations", "Supply chain" and "Supply Chain and Procurement")."""
    dep, did, dname = norm_words(dep), norm_words(did), norm_words(dname)
    return bool(dep) and (dep in (did, dname) or word_in(dep, dname) or word_in(dname, dep))


def internal_layers(cat, B):
    """The seller's work context and the IQ pipeline on the rooms of the house. Work items carry titles, dates and owners only
    (never message content); milestones carry name, stage, close month and the MSX link. Links to use cases are suggested from
    matched terms and confirmed by the catalog's links. Returns (layers, activity, lines to print)."""
    co = obj(cat.get("company"))
    drop = terms(" ".join([text(co.get("name")), text(co.get("short")), text(obj(B.get("account")).get("name"))]))
    depts = [obj(d) for d in arr(cat.get("departments"))]
    ucs = [(obj(u), d) for d in depts for u in arr(d.get("useCases"))]
    uc_strong = {text(u.get("id")): terms(text(u.get("name")) + " " + text(obj(u.get("plugin")).get("name")), drop) for u, d in ucs}
    uc_terms = {text(u.get("id")): uc_strong[text(u.get("id"))] | terms(" ".join([text(u.get("summary")), text(d.get("name")),
                                                                                  text(obj(u.get("persona")).get("role"))]), drop) for u, d in ucs}
    uc_iqs = {text(u.get("id")): {text(obj(q).get("iq")) for q in arr(u.get("iqs"))} for u, d in ucs}
    uc_room = {text(u.get("id")): text(d.get("id")) for u, d in ucs}
    room_terms = {text(d.get("id")): terms(text(d.get("name")) + " " + text(d.get("id")).replace("-", " "), drop) for d in depts}
    W, H, P = obj(B.get("workiq")), obj(B.get("handoff")), obj(obj(B.get("positioning")).get("pipeline"))

    def room_of(dep):
        for d in depts:
            if same_room(dep, d.get("id"), d.get("name")):
                return text(d.get("id"))
        return ""

    def best_ucs(tt, room=None, iq=None, top=2):
        """Use cases whose words match: two matched terms or more, one of them in the use case's or its plugin's name. Name
        matches count double; the runners-up must score at least three quarters of the best."""
        rows = []
        for u, d in ucs:
            uid = text(u.get("id"))
            if (room and uc_room[uid] != room) or (iq and iq not in uc_iqs[uid]):
                continue
            m, strong = tt & uc_terms[uid], tt & uc_strong[uid]
            if len(m) >= 2 and strong:
                rows.append((-(len(m) + len(strong)), uid, sorted(m)))
        rows.sort()
        rows = [r for r in rows if rows and -r[0] >= 0.75 * -rows[0][0]]
        return [{"useCase": uid, "room": uc_room[uid], "terms": m} for _, uid, m in rows[:top]]

    # work items: titles, dates and owners only; each with its room links (suggested from the brief or matched words, confirmed by links)
    confirmed_ms, confirmed_wi = {}, {}
    for ln in arr(cat.get("links")):
        ln = obj(ln)
        tgt = {"useCase": text(ln.get("useCase")), "room": text(ln.get("room")) or uc_room.get(text(ln.get("useCase")), "")}
        if not tgt["room"]:
            continue
        if text(ln.get("milestone")):
            confirmed_ms.setdefault(text(ln.get("milestone")), []).append(tgt)
        if text(ln.get("workItem")):
            confirmed_wi.setdefault(text(ln.get("workItem")), []).append(tgt)

    def add_link(links, new):
        """One link per room and use case; a confirmed link replaces a suggestion for the same room."""
        for x in links:
            if x["room"] == new["room"] and (x["useCase"] == new["useCase"] or not x["useCase"] or not new["useCase"]):
                if new["state"] == "confirmed" and x["state"] != "confirmed":
                    x.update(new)
                elif x["state"] == new["state"]:
                    x["terms"] = sorted(set(x["terms"]) | set(new["terms"]))
                    x["useCase"] = x["useCase"] or new["useCase"]
                return
        links.append(new)

    items, by_id, hay = [], {}, {}
    for t in arr(W.get("timeline")):
        t = obj(t)
        it = {"id": text(t.get("id")), "kind": text(t.get("kind")) or "meeting", "title": text(t.get("title")), "date": text(t.get("date")),
              "owners": [w for w in (text(x).strip() for x in arr(t.get("who"))) if w and w.lower() != "you"][:3], "links": []}
        hay[it["id"]] = text(t.get("title")) + " " + text(t.get("what"))
        items.append(it)
    for x in arr(W.get("documents")):
        x = obj(x)
        it = {"id": text(x.get("id")), "kind": "document", "title": text(x.get("title")), "date": text(x.get("date")), "owners": [], "links": []}
        hay[it["id"]] = text(x.get("title")) + " " + text(x.get("why"))
        items.append(it)
    for it in items:
        if it["id"]:
            by_id[it["id"]] = it
    brief_ucs = []
    for k, u in enumerate(arr(H.get("useCases"))):
        u = obj(u)
        room = room_of(u.get("department"))
        ev = [text(obj(x).get("ref")) for x in arr(u.get("evidence")) if text(obj(x).get("ref")) in by_id]
        rel = best_ucs(terms(text(u.get("name")) + " " + text(u.get("why")), drop), room=room, top=1) if room else []
        if room:
            for r in ev:
                add_link(by_id[r]["links"], {"room": room, "useCase": rel[0]["useCase"] if rel else "", "state": "suggested", "via": text(u.get("name")),
                                             "terms": sorted(terms(text(u.get("department")), drop) & room_terms[room]) or [norm_words(u.get("department"))]})
        brief_ucs.append({"name": text(u.get("name")), "department": text(u.get("department")), "rank": u.get("rank") or k + 1, "room": room,
                          "iqs": [q for q in arr(u.get("iqs")) if q in IQ_NAME], "evidence": ev, "related": rel[0] if rel else None})
    for it in items:
        tt = terms(hay[it["id"]], drop)
        for d in depts:
            did = text(d.get("id"))
            mt = sorted(tt & room_terms[did])
            if mt and (word_in(text(d.get("name")), hay[it["id"]]) or len(mt) >= 2):
                add_link(it["links"], {"room": did, "useCase": "", "state": "suggested", "via": "", "terms": mt})
        for tgt in confirmed_wi.get(it["id"], []):
            add_link(it["links"], {"room": tgt["room"], "useCase": tgt["useCase"], "state": "confirmed", "via": "",
                                   "terms": sorted(tt & uc_terms.get(tgt["useCase"], room_terms.get(tgt["room"], set())))})
    # the IQ pipeline: suggested from matched terms, confirmed by the catalog's links; unmatched ones stay under their IQ
    lines, mss, known = [], [], set()
    for m in arr(P.get("milestones")):
        m = obj(m)
        iq, mid = text(m.get("iq")), text(m.get("id"))
        if iq not in ("fabric", "foundry", "web"):
            continue
        known.add(mid)
        tt = terms(text(m.get("name")) + " " + text(m.get("workload")), drop)
        links = []
        for tgt in confirmed_ms.get(mid, []):
            add_link(links, {"useCase": tgt["useCase"], "room": tgt["room"], "state": "confirmed", "via": "",
                             "terms": sorted(tt & uc_terms.get(tgt["useCase"], room_terms.get(tgt["room"], set())))})
        have = {x["useCase"] for x in links}
        for s in best_ucs(tt, iq=iq):
            if s["useCase"] not in have:
                add_link(links, dict(s, state="suggested", via=""))
                lines.append(f"Suggested link: {mid} \u2192 {s['useCase']} (matched: {', '.join(s['terms'])}); add {{\"milestone\": \"{mid}\", "
                             f"\"useCase\": \"{s['useCase']}\"}} to the catalog's links to confirm it")
        if not links:
            for d in depts:
                did = text(d.get("id"))
                mt = sorted(tt & room_terms[did])
                if mt and any(iq in uc_iqs[text(obj(u).get("id"))] for u in arr(d.get("useCases"))):
                    add_link(links, {"useCase": "", "room": did, "state": "suggested", "via": "", "terms": mt})
                    lines.append(f"Suggested room: {mid} \u2192 {did} (matched: {', '.join(mt)})")
                    break
        mss.append({"id": mid, "name": text(m.get("name")), "workload": text(m.get("workload")), "iq": iq, "stage": text(m.get("stage")),
                    "month": text(m.get("month")), "link": text(m.get("link")) if re.match(r"^https://microsoftsales\.crm\.dynamics\.com/", text(m.get("link"))) else "",
                    "links": links})
    for mid in confirmed_ms:
        if mid not in known:
            lines.append(f"WARN  links: milestone {mid!r} is not in the brief's IQ pipeline; it is not shown")
    for wid in confirmed_wi:
        if wid not in by_id:
            lines.append(f"WARN  links: work item {wid!r} is not in the brief's work context; it is not shown")
    if not text(P.get("note")):
        lines.append("WARN  the brief carries no pipeline note (positioning.pipeline.note); rebuild it with microsoft-iq-account-positioning")
    rooms = {}
    for d in depts:
        did = text(d.get("id"))
        w = sum(1 for it in items if any(x["room"] == did for x in it["links"]))
        p = sum(1 for m in mss if any(x["room"] == did for x in m["links"]))
        if w or p:
            rooms[did] = {"work": w, "pipe": p}
    layers = {"account": {"name": text(obj(B.get("account")).get("name")), "fictional": obj(B.get("account")).get("fictional") is True},
              "ui": dict(INTERNAL_UI), "rooms": rooms,
              "work": {"collected": W.get("collected") is not False and bool(items or brief_ucs),
                       "asOf": text(obj(obj(obj(B.get("run")).get("workiq")).get("window")).get("to")) or text(B.get("generated")),
                       "items": items, "useCases": brief_ucs},
              "pipe": {"note": text(P.get("note")), "asOf": text(P.get("asOf")), "items": mss}}
    placed = sum(1 for it in items if it["links"])
    count = lambda L, s: sum(1 for x in L for y in x["links"] if y["state"] == s)
    lines.insert(0, f"Account brief matched: {placed} of {len(items)} work items placed in rooms ({count(items, 'confirmed')} confirmed, "
                    f"{count(items, 'suggested')} suggested); {len(mss)} IQ {INTERNAL_UI['items'] if len(mss) != 1 else INTERNAL_UI['item']} "
                    f"({count(mss, 'confirmed')} confirmed, {count(mss, 'suggested')} suggested, {sum(1 for m in mss if not m['links'])} under their IQ only)")
    return layers, lines


def words(s):
    return re.findall(r"[a-z0-9]+", text(s).lower())


def workiq_leaks(B, page, public=""):
    """What account_brief.leaks leaves to this skill: a person a Work IQ item names; a quote, eight words in a row from a Work IQ note,
    reason, ask, decision, follow-up, reaction or summary or from the brief's reasons for its use cases; an evidence title; and a Work IQ
    date unless the catalog's research or the page template carries it (public: the research as text; the template's dates are API
    versions)."""
    W, H = obj(B.get("workiq")), obj(B.get("handoff"))
    low, found, quotes, titles, names, dates = page.lower(), [], [], [], set(), set()
    for t in arr(W.get("timeline")):
        t = obj(t)
        quotes.append(("Work IQ meeting or thread", text(t.get("what"))))
        names |= {text(w).strip() for w in arr(t.get("who"))}
        dates.add(text(t.get("date")))
    for d in arr(W.get("documents")):
        quotes.append(("Work IQ document", text(obj(d).get("why"))))
        dates.add(text(obj(d).get("date")))
    for k, who, when in (("asks", "from", "date"), ("decisions", "by", "date"), ("followUps", "owner", "due"), ("positioned", "", "when")):
        for x in arr(W.get(k)):
            x = obj(x)
            quotes += [(f"Work IQ {k}", text(x.get("text") or x.get("what"))), (f"Work IQ {k}", text(x.get("reaction")))]
            if who:
                names.add(text(x.get(who)).strip())
            dates.add(text(x.get(when)))
    for x in arr(W.get("stakeholders")):
        quotes.append(("Work IQ notes on a person", text(obj(x).get("notes"))))
        dates.add(text(obj(x).get("lastTouch")))
    quotes.append(("Work IQ summary", text(W.get("summary"))))
    for u in arr(H.get("useCases")):
        quotes.append(("the brief's reason for a use case", text(obj(u).get("why"))))
        titles += [("Work IQ evidence", text(obj(e).get("title"))) for e in arr(obj(u).get("evidence"))]
    pw = words(page)
    grams = {tuple(pw[i:i + 8]) for i in range(len(pw) - 7)}
    for what, tx in quotes:
        tx, ws = tx.strip(), words(tx)
        hit = next((" ".join(ws[i:i + 8]) for i in range(len(ws) - 7) if tuple(ws[i:i + 8]) in grams), "")
        if hit or (len(tx) >= 24 and tx.lower() in low):
            found.append((what, hit or tx[:60]))
    for what, tx in titles:
        if len(tx.strip()) >= 16 and tx.strip().lower() in low:
            found.append((what, tx.strip()[:60]))
    for nm in sorted(x for x in names if " " in x and len(x) >= 5):
        if re.search(r"(?<!\w)" + re.escape(nm) + r"(?!\w)", page, re.I):
            found.append(("Work IQ person", nm))
    with open(TEMPLATE, encoding="utf-8") as f:
        public = public + f.read()
    for dt in sorted(x for x in dates if ISO_DATE.match(x)):
        if dt in page and dt not in public:
            found.append(("Work IQ date", dt))
    return found


def public_text(cat):
    """The catalog's research (its date and every source's dates): the only place a customer page may carry a date that Work IQ also has."""
    return json.dumps(obj(obj(cat).get("research")), ensure_ascii=False)


def leak_hits(page, B=None, public=""):
    """The customer page's internal links and MSX ids, and, with the account brief, the field leak gate (account_brief.leaks,
    the same function the experience builder's build_demo.py runs on a demo) and the Work IQ checks of workiq_leaks."""
    masked = DATA_URI.sub(lambda m: "\0" * len(m.group(0)), page)
    hits = [("internal or tenant link", m.group(0)) for m in PUBLIC_ONLY.finditer(masked)]
    hits += [("MSX id", m.group(0)) for m in MSX_ID.finditer(masked)]
    if B:
        sys.path.insert(0, HERE)
        import account_brief
        hits += list(account_brief.leaks(B, masked))
        hits += workiq_leaks(B, masked, public)
    out = []
    for h in hits:
        if h not in out:
            out.append(h)
    return out


def customer_copy(cat):
    c = copy.deepcopy(cat)
    c["audience"] = "customer"
    c.pop("links", None)
    for d in arr(c.get("departments")):
        obj(d.get("positioning")).pop("seller", None)
        for u in arr(d.get("useCases")):
            obj(u.get("positioning")).pop("seller", None)
            u["prompt"] = customer_prompt(u.get("prompt"), c, d, u)
    return c


def render(envelope, carry=None):
    """The page: the template with the envelope in its catalog script; carry ({"name", "b64"}) adds the customer copy right after it."""
    with open(TEMPLATE, encoding="utf-8") as f:
        t = f.read()
    if t.count(PLACEHOLDER) != 1:
        raise SystemExit(f"house-template.html must hold {PLACEHOLDER} exactly once")
    js = json.dumps(envelope, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "\\u003c!--")
    head, tail = t.split(PLACEHOLDER)
    if not carry:
        return head + js + tail
    if not tail.startswith("</script>"):
        raise SystemExit(f"house-template.html: the catalog script must close right after {PLACEHOLDER}")
    return (head + js + "</script>\n" + f'<script type="application/octet-stream" id="customer-copy" data-name="{html.escape(carry["name"], quote=True)}">'
            + carry["b64"] + "</script>" + tail[len("</script>"):])


def build_date():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%d %b %Y").lstrip("0")


def customer_envelope(data, generated):
    """The customer build's envelope, from the catalog with its brand resolved: seller fields and links out, customer prompts in."""
    co = obj(data.get("company"))
    return {"catalog": customer_copy(data), "build": {"audience": "customer", "badge": f"Prepared for {text(co.get('short')) or text(co.get('name'))} \u00b7 ideation workshop",
                                                      "generated": generated, "builder": BUILDER_PUBLIC}}


def copy_name(cat):
    """The customer copy's file name: the company and the page's title."""
    nm = re.sub(r'[\\/:*?"<>|]+', " ", text(obj(obj(cat).get("company")).get("name"))).strip() or "Company"
    return f"{nm} - Microsoft IQ use case explorer.html"


def pack(page):
    return base64.b64encode(gzip.compress(page.encode("utf-8"), compresslevel=9, mtime=0)).decode("ascii")


def unpack(page):
    """The customer copy an internal page carries: (file name, the page), or None."""
    m = COPY_TAG.search(page)
    if not m:
        return None
    return html.unescape(m.group(1)), gzip.decompress(base64.b64decode(re.sub(r"\s+", "", m.group(2)))).decode("utf-8")


def page_envelope(page):
    m = re.search(r'<script type="application/json" id="catalog-data">(.*?)</script>', page, re.S)
    return json.loads(m.group(1)) if m else {}


def customer_structure(page):
    """A customer page's own shape: the customer audience, no internal build data, no links, no seller notes, no customer copy inside."""
    env = page_envelope(page)
    bld, cat = obj(env.get("build")), obj(env.get("catalog"))
    out = []
    if text(bld.get("audience")) != "customer":
        out.append("the page is not built for the customer audience")
    extra = sorted(set(bld) - {"audience", "badge", "generated", "builder"})
    if extra:
        out.append("internal build data in the page: " + ", ".join(extra))
    if "links" in cat:
        out.append("the catalog's links (work items and milestones) are in the page")
    notes = [p for p, v in walk_strings(cat) if p.endswith(".seller") and v.strip()]
    if notes:
        out.append(f"{len(notes)} seller note{'s' if len(notes) != 1 else ''} in the page")
    if COPY_TAG.search(page):
        out.append("a customer copy inside the customer page")
    return out


def customer_problems(page, B=None, public=""):
    """Every reason a customer page must not be written: the customer gate (internal terms, competitor names), internal links and MSX
    ids, the page's shape and, with the account brief, its internal content. -> lines."""
    out = [f"{label} {term!r} on line {line}: \u2026{ctx}\u2026" for line, term, label, ctx in gate_hits(page)]
    out += [f"{what}: {str(val)[:80]!r} is internal and cannot reach the customer page" for what, val in leak_hits(page, B, public)]
    return out + customer_structure(page)


def customer_copy_of(cat, brand, B, generated):
    """The internal page's customer copy: the same catalog built for the customer audience and gated exactly like build --audience
    customer. -> (the page or None, problems, warnings)."""
    errs, warns = check_catalog(cat, "customer")
    if errs:
        return None, [e + " (customer audience)" for e in errs], warns
    data = copy.deepcopy(cat)
    data["audience"] = "customer"
    data["brand"] = copy.deepcopy(brand)
    page = render(customer_envelope(data, generated))
    probs = customer_problems(page, B, public_text(cat))
    return (None if probs else page), probs, warns


def readable(cat, msg):
    """A catalog path in a finding, as the seller reads it: the room and use case by name (the build's own lines keep the path)."""
    def name(m):
        d = obj((arr(obj(cat).get("departments")) or [None])[int(m.group(1))] if int(m.group(1)) < len(arr(obj(cat).get("departments"))) else None)
        u = obj(arr(d.get("useCases"))[int(m.group(2))]) if m.group(2) and int(m.group(2)) < len(arr(d.get("useCases"))) else {}
        where = " \u203a ".join(x for x in (text(d.get("name")), text(u.get("name"))) if x) or "the catalog"
        return where + (f" ({m.group(3)})" if m.group(3) else "") + ":"
    return re.sub(r"^\$\.departments\[(\d+)\](?:\.useCases\[(\d+)\])?\.?([\w.\[\]]*):", name, msg)


def share_ui(data, layers):
    """The Customer copy dialog's words for this catalog."""
    depts = [obj(d) for d in arr(data.get("departments"))]
    n_uc, n_fl = sum(len(arr(d.get("useCases"))) for d in depts), len({text(d.get("floor")) for d in depts})
    return dict(SHARE_UI, keeps=[f"The house: {len(depts)} room{'s' if len(depts) != 1 else ''} on {n_fl} floor{'s' if n_fl != 1 else ''}, with {n_uc} use case{'s' if n_uc != 1 else ''}",
                                 "Every business plugin with its skills, Foundry toolbox, IQs and platforms, and the shared plugins of the base",
                                 "How the IQs come together, the discovery questions and the value for each room",
                                 "The customer prompts, the customer-ready drafts and every public source"],
                leaves=[("Your work context and the IQ pipeline from the account brief" if layers else "Anything from an account brief: work context, IQ pipeline, usage"),
                        "Seller notes, the internal notes draft and the prompts for the field builder",
                        f"The {INTERNAL_UI['classification']} label and the {SHARE_UI['button']} button",
                        "Anything the customer gate refuses: internal terms, competitor names, internal links and MSX ids"])


def cmd_build(a):
    cat = load(a.catalog)
    audience = a.audience or text(obj(cat).get("audience")) or "internal"
    errs, warns = check_catalog(cat, audience)
    print_findings(errs, warns, cat, a.catalog)
    if errs:
        raise SystemExit("fix every ERROR, then build again")
    data = copy.deepcopy(cat)
    data["audience"] = audience
    data["brand"], notes = resolve_brand(data.get("brand"), a.brand_kit, a.brand, a.logo)
    # the brief: the internal layers when it is for this company; the leak gate of every customer page (and customer copy) either way
    layers, B, gate_b = None, None, None
    if a.account_brief:
        B, why = read_brief(a.account_brief)
        gate_b = B
        if not B:
            print(f"WARN  --account-brief {a.account_brief}: {why}; " + ("the leak gate runs without it" if audience == "customer" else "no internal layers"))
        elif not brief_matches(data, B):
            print(f"WARN  --account-brief is for {text(obj(B.get('account')).get('name'))!r}, not {text(obj(data.get('company')).get('name'))!r}; "
                  + ("the leak gate still uses it" if audience == "customer" else "no internal layers; the customer copy's leak gate still uses it"))
            if audience != "customer":
                B = None
        elif audience == "customer":
            print("Account brief: the customer page never carries the internal layers; the brief is used only for the leak gate")
        else:
            layers, lines = internal_layers(data, B)
            for ln in lines:
                print(ln)
    generated, carry, copied = build_date(), None, ""
    if audience == "customer":
        env = customer_envelope(data, generated)
    else:
        # one template per build: every internal prompt starts from the account brief when one matched, and none does without it
        for d in arr(data.get("departments")):
            for u in arr(obj(d).get("useCases")):
                if isinstance(u, dict):
                    u["prompt"] = with_brief(u.get("prompt")) if layers else base_prompt(u.get("prompt"))
        bld = {"audience": audience, "badge": "", "generated": generated, "builder": BUILDER_SKILL}
        # every internal page carries its classification in the header; the customer page never does
        bld["classification"] = INTERNAL_UI["classification"]
        bld["makeItReal"] = dict(MAKE_IT_REAL)
        bld["sellerUi"] = dict(SELLER_UI)
        if layers:
            bld["internal"] = layers
        if not a.no_customer_copy:
            cpage, why, cwarns = customer_copy_of(cat, data["brand"], gate_b, generated)
            name = copy_name(cat)
            if cpage:
                carry = {"name": name, "b64": pack(cpage)}
                bld["customerCopy"] = {"ok": True, "name": name, "chars": len(cpage)}
                copied = f" \u00b7 customer copy {len(cpage):,} characters ({len(carry['b64']):,} packed)"
            else:
                bld["customerCopy"] = {"ok": False, "name": name, "why": [readable(cat, w) for w in why[:8]]}
                for w in why[:8]:
                    print(f"WARN  customer copy: {w}")
                print(f"WARN  customer copy: not in the page ({len(why)} problem{'s' if len(why) != 1 else ''}); its button says why. "
                      "Fix the catalog for the customer audience (explorer.py check --audience customer), then build again")
                copied = " \u00b7 no customer copy"
            bld["share"] = share_ui(data, layers)
        env = {"catalog": data, "build": bld}
    page = render(env, carry)
    if audience == "customer":
        hits = gate_hits(page)
        leaks = leak_hits(page, gate_b, public_text(cat))
        shape = customer_structure(page)
        for line, term, label, ctx in hits:
            print(f"ERROR {label} {term!r} on line {line}: \u2026{ctx}\u2026")
        for what, val in leaks:
            print(f"ERROR {what}: {str(val)[:80]!r} is internal and cannot reach the customer page")
        for x in shape:
            print(f"ERROR {x}")
        if hits or leaks or shape:
            n = len(hits) + len(leaks) + len(shape)
            raise SystemExit(f"the customer page carries {n} internal or competitor hit{'s' if n != 1 else ''}; {a.out} was not written")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"Wrote {a.out}: {summary_line(data)} \u00b7 {audience} audience \u00b7 brand {data['brand']['primary']}"
          + (" with logo" if data["brand"].get("logo") else " with monogram") + (f" ({'; '.join(notes)})" if notes else "")
          + (" \u00b7 customer gate passed" if audience == "customer" else copied) + (f" \u00b7 {len(page):,} characters"))
    print(f"Check it in a browser: python {os.path.join(HERE, 'explorer.py')} verify-html {os.path.abspath(a.out)} --shots <folder>")


def cmd_export(a):
    """The customer copy an internal page carries, written as its own page without a browser; the gates run again on it."""
    src = os.path.abspath(a.html)
    with open(src, encoding="utf-8") as f:
        page = f.read()
    env = page_envelope(page)
    if not env:
        raise SystemExit(f"{a.html}: no embedded catalog; build the page with explorer.py build")
    bld = obj(env.get("build"))
    if text(bld.get("audience")) == "customer":
        raise SystemExit(f"{a.html} is already the customer build: review it and share it as it is")
    got = unpack(page)
    if not got:
        why = [text(x) for x in arr(obj(bld.get("customerCopy")).get("why"))]
        raise SystemExit(f"{a.html} carries no customer copy" + (": " + "; ".join(why) if why else ": build it again with explorer.py build "
                                                                  "(without --no-customer-copy)"))
    name, out_page = got
    B = None
    if a.account_brief:
        B, why = read_brief(a.account_brief)
        if not B:
            print(f"WARN  --account-brief {a.account_brief}: {why}; the leak gate runs without it")
    probs = customer_problems(out_page, B, public_text(obj(env.get("catalog"))))
    for x in probs:
        print(f"ERROR {x}")
    if probs:
        raise SystemExit(f"the customer copy carries {len(probs)} internal hit{'s' if len(probs) != 1 else ''}; nothing was written")
    out = a.out or os.path.join(os.path.dirname(src), name)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(out_page)
    print(f"Wrote {out}: the customer copy of {os.path.basename(src)} \u00b7 customer gate passed \u00b7 {len(out_page):,} characters")
    print(f"Review every line before you share it. Check it in a browser: python {os.path.join(HERE, 'explorer.py')} verify-html {os.path.abspath(out)}")


# ---------- verify-html ----------

CLIP_STUB = r"""(() => {
  const keep = t => { window.__clip = String(t); };
  const stub = { writeText: t => { keep(t); return Promise.resolve(); },
    write: async items => { for (const it of items) { if (it.types.includes('text/plain')) { const b = await it.getType('text/plain'); keep(await b.text()); } } } };
  try { Object.defineProperty(Navigator.prototype, 'clipboard', { get: () => stub, configurable: true }); } catch (e) {}
  const ex = document.execCommand.bind(document);
  document.execCommand = function (c) { if (c === 'copy') { const a = document.activeElement; keep((a && 'value' in a && a.value) || String(window.getSelection())); return true; } return ex.apply(document, arguments); };
})();"""


def embedded(path):
    with open(path, encoding="utf-8") as f:
        page = f.read()
    m = re.search(r'<script type="application/json" id="catalog-data">(.*?)</script>', page, re.S)
    if not m:
        raise ValueError("no embedded catalog: build the page with explorer.py build")
    return json.loads(m.group(1)), page


def launch(p):
    tried = []
    for how, kw in (("chromium", {}), ("msedge", {"channel": "msedge"}), ("edge-path", {"executable_path": EDGE_PATH})):
        if how == "edge-path" and not os.path.isfile(EDGE_PATH):
            tried.append(f"{how}: {EDGE_PATH} not found")
            continue
        try:
            return p.chromium.launch(headless=True, **kw), how, tried
        except Exception as e:
            tried.append(f"{how}: {str(e).strip().splitlines()[0][:160]}")
    return None, None, tried


def cmd_verify(a):
    path = os.path.abspath(a.html)
    out = {"ok": False, "file": path, "browser": None, "checks": [], "problems": [], "console": [], "network": [], "shots": []}

    def done(code):
        out["ok"] = code == 0
        print(json.dumps(out, ensure_ascii=False, indent=1))
        sys.exit(code)
    try:
        env, raw = embedded(path)
    except Exception as e:
        out["problems"].append(f"{path}: {e}")
        done(1)
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        out["problems"].append(f"Playwright for Python is not available ({e}); review the page by hand")
        done(3)
    cat = obj(env.get("catalog"))
    depts = [obj(d) for d in arr(cat.get("departments"))]
    ucs = [obj(u) for d in depts for u in arr(d.get("useCases"))]
    sources = arr(obj(cat.get("research")).get("sources"))
    shots = a.shots
    if shots:
        os.makedirs(shots, exist_ok=True)
    import pathlib
    url = pathlib.Path(path).as_uri()

    def check(name, cond, detail=""):
        out["checks"].append({"check": name, "ok": bool(cond), **({"detail": detail} if detail and not cond else {})})
        if not cond:
            out["problems"].append(f"{name}: {detail}" if detail else name)

    def shot(page, name):
        if shots:
            f = os.path.join(shots, name)
            page.screenshot(path=f)
            out["shots"].append(f)

    def step(name, fn):
        try:
            fn()
        except Exception as e:
            check(name, False, f"{type(e).__name__}: {str(e).strip().splitlines()[0][:220]}")

    with sync_playwright() as p:
        browser, how, tried = launch(p)
        if not browser:
            out["problems"].append("no browser could start: " + "; ".join(tried))
            done(3)
        out["browser"] = how
        try:
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light", device_scale_factor=1)
            page = ctx.new_page()
            page.add_init_script(CLIP_STUB)
            page.on("console", lambda m: out["console"].append(f"{m.type}: {m.text[:200]}") if m.type == "error" else None)
            page.on("pageerror", lambda e: out["console"].append(f"pageerror: {str(e)[:200]}"))
            page.on("requestfailed", lambda r: out["network"].append(f"failed: {r.url[:160]}"))
            page.on("request", lambda r: None if r.url.split("#")[0] == url or r.url.startswith(("data:", "blob:", "about:"))
                    else out["network"].append(f"request: {r.url[:160]}"))
            page.goto(url)
            # always the "() => ..." form: Playwright evals a plain expression again on every poll, which the page's CSP blocks
            page.wait_for_function("() => window.__explorerReady === true", timeout=30000)
            page.wait_for_timeout(1500)
            T = lambda: page.evaluate("() => window.__explorer.state()")

            def house():
                n = page.locator(".rb[data-room]").count()
                check("house: one room per department", n == len(depts), f"{n} rooms for {len(depts)} departments")
                labels = page.eval_on_selector_all(".rb[data-room]", "els => els.map(e => e.getAttribute('aria-label') || '')")
                check("house: every room has a screen-reader label", all(len(x) > 3 for x in labels), "a room without aria-label")
                ink = page.evaluate("() => window.__explorer.ink()")
                check("house: the canvas draws the house", ink > 40, f"only {ink} distinct samples")
                check("house: the title names the company", text(obj(cat.get("company")).get("name")) in page.title(), page.title())
                hb = obj(env.get("build"))
                hd = page.evaluate("() => { const a = document.querySelector('#aud'), c = document.querySelector('#conf');"
                                   " return {aud: a.hidden ? null : a.textContent.trim(), conf: c.hidden ? null : c.textContent.trim()}; }")
                if text(hb.get("audience")) == "customer":
                    check("header: the customer page says who it was prepared for, with no classification", hd["aud"] == text(hb.get("badge")) and hd["conf"] is None, str(hd))
                else:
                    check("header: the internal page shows its classification and no audience tag", hd["aud"] is None and hd["conf"] == text(hb.get("classification")) and hd["conf"], str(hd))
                shot(page, "01-house.png")
            step("house", house)

            def rooms():
                for i, d in enumerate(depts):
                    did, n = text(d.get("id")), len(arr(d.get("useCases")))
                    page.locator(f'.rb[data-room="{did}"]').dispatch_event("click")
                    page.wait_for_selector(f'#panel[data-room="{did}"]', timeout=8000)
                    got = page.locator("#panel .uc[data-uc]").count()
                    head = page.locator("#panel h2").first.inner_text()
                    check(f"room {did}: opens its panel with its use cases", got == n and text(d.get("name")) in head, f"{got} cards for {n}, heading {head!r}")
                    if i == 0:
                        page.wait_for_timeout(1600)
                        shot(page, "02-room-open.png")
                    page.locator("#panel [data-close]").first.click()
                    page.wait_for_selector("#panel:not([data-room])", timeout=8000)
            step("rooms", rooms)

            def keyboard():
                page.evaluate("() => { window.scrollTo(0, 0); document.querySelector('[data-view=\"house\"]').focus(); }")
                reached = None
                for _ in range(90):
                    page.keyboard.press("Tab")
                    reached = page.evaluate("() => { const a = document.activeElement; return a && a.classList.contains('rb') ? a.getAttribute('data-room') : null; }")
                    if reached:
                        break
                check("keyboard: Tab reaches the rooms", bool(reached), "no room took focus after 90 Tab presses")
                if not reached:
                    return
                page.keyboard.press("Enter")
                page.wait_for_selector(f'#panel[data-room="{reached}"]', timeout=8000)
                check("keyboard: Enter opens the room", True)
                page.keyboard.press("Escape")
                page.wait_for_selector("#panel:not([data-room])", timeout=8000)
                back = page.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-room')")
                check("keyboard: Esc closes it and focus returns to the room", back == reached, f"focus on {back!r}")
                live_ok = True
                try:
                    page.wait_for_function("() => document.getElementById('live').textContent.trim().length > 0", timeout=4000)
                except Exception:
                    live_ok = False
                check("keyboard: the live region announces rooms", live_ok, "empty aria-live region")
            step("keyboard", keyboard)

            def iq_filter():
                counts = {k: sum(1 for d in depts if any(text(obj(q).get("iq")) == k for u in arr(d.get("useCases")) for q in arr(obj(u).get("iqs"))))
                          for k in IQ_NAME}
                k = min(counts, key=lambda x: (counts[x] == 0, counts[x]))
                page.locator(f'[data-iq="{k}"]').first.click()
                on = page.locator('.rb[data-match="1"]').count()
                off = page.locator('.rb[data-match="0"]').count()
                check(f"IQ filter: {IQ_NAME[k]} highlights its rooms", on == counts[k] and on + off == len(depts), f"{on} lit and {off} dimmed; expected {counts[k]} lit")
                check("IQ filter: the state follows the chip", T().get("filter") == k, str(T().get("filter")))
                page.locator(f'[data-iq="{k}"]').first.click()
                check("IQ filter: clearing it lights every room", page.locator(".rb[data-match]").count() == 0, "rooms still marked")
            step("iq filter", iq_filter)

            def plan():
                page.locator('[data-view="plan"]').first.click()
                page.wait_for_selector("#v-plan:not([hidden])", timeout=8000)
                n = page.locator("#v-plan .tile[data-room]").count()
                check("floor plan: lists every room", n == len(depts), f"{n} tiles for {len(depts)} rooms")
                d = max(depts, key=lambda x: len(arr(x.get("useCases"))))
                page.locator(f'#v-plan .tile[data-room="{text(d.get("id"))}"]').click()
                page.wait_for_selector(f'#panel[data-room="{text(d.get("id"))}"]', timeout=8000)
                got = page.locator("#panel .uc[data-uc]").count()
                check("floor plan: a tile opens the same panel", got == len(arr(d.get("useCases"))), f"{got} cards")
                page.wait_for_timeout(300)
                shot(page, "03-floor-plan.png")
                page.keyboard.press("Escape")
            step("floor plan", plan)

            def catalog():
                page.locator('[data-view="catalog"]').first.click()
                page.wait_for_selector("#v-catalog:not([hidden])", timeout=8000)
                n = page.locator("#v-catalog .cc[data-uc]").count()
                check("catalog: lists every use case", n == len(ucs), f"{n} cards for {len(ucs)} use cases")
                body = page.locator("#v-catalog").inner_text()
                miss = [text(u.get("name")) for u in ucs if text(u.get("name")) not in body]
                check("catalog: every use case name shows", not miss, ", ".join(miss[:3]))
                opts = page.eval_on_selector_all("#fDept option", "els => els.map(e => e.value)")
                check("catalog: every room is a filter", all(text(d.get("id")) in opts for d in depts), f"options {opts}")
                lever = "safer"
                exp = sum(1 for u in ucs if lever in arr(obj(u.get("value")).get("levers")))
                page.select_option("#fLever", lever)
                got = page.locator("#v-catalog .cc[data-uc]:not([hidden])").count()
                check("catalog: the value lever filter works", got == exp, f"{got} shown, {exp} expected")
                page.select_option("#fLever", "")
                target = text(ucs[-1].get("name"))
                page.fill("#fSearch", target)
                got = page.locator("#v-catalog .cc[data-uc]:not([hidden])").count()
                check("catalog: search narrows the grid", 1 <= got < len(ucs), f"{got} shown for {target!r}")
                page.fill("#fSearch", "")
                d0 = text(depts[0].get("id"))
                page.select_option("#fDept", d0)
                got = page.locator("#v-catalog .cc[data-uc]:not([hidden])").count()
                check("catalog: the department filter works", got == len(arr(depts[0].get("useCases"))), f"{got} shown")
                page.select_option("#fDept", "")
                page.wait_for_timeout(200)
                shot(page, "04-catalog.png")
            step("catalog", catalog)

            def tray():
                adds = page.locator("#v-catalog .cc[data-uc] [data-add]")
                adds.nth(0).click()
                adds.nth(1).click()
                check("tray: the badge counts two picks", page.locator("#trayCount").inner_text().strip() == "2", page.locator("#trayCount").inner_text())
                page.locator("[data-tray-open]").first.click()
                page.wait_for_selector("#tray:not([hidden])", timeout=8000)
                check("tray: lists the two picks", page.locator("#tray .tray-item").count() == 2, str(page.locator("#tray .tray-item").count()))
                page.evaluate("() => { window.__clip = ''; }")
                page.locator("[data-copy-prompts]").first.click()
                page.wait_for_function("() => (window.__clip || '').length > 0", timeout=8000)
                clip = page.evaluate("() => window.__clip")
                picked = page.evaluate("() => window.__explorer.state().tray")
                first = [u for u in ucs if text(u.get("id")) in picked]
                check("tray: Copy prompts writes numbered blocks", "1. " in clip and "2. " in clip and all(text(u.get("prompt"))[:60] in clip for u in first),
                      clip[:160])
                page.wait_for_timeout(250)
                shot(page, "05-tray.png")
                page.reload()
                page.wait_for_function("() => window.__explorerReady === true", timeout=30000)
                check("tray: picks persist for the session", page.locator("#trayCount").inner_text().strip() == "2", "lost after reload")
                page.locator("[data-tray-open]").first.click()
                page.locator("[data-tray-clear]").first.click()
                check("tray: Clear empties it", page.locator("#trayCount").inner_text().strip() in ("", "0"), page.locator("#trayCount").inner_text())
                page.keyboard.press("Escape")
            step("tray", tray)

            build = obj(env.get("build"))
            B = obj(build.get("internal")) if text(build.get("audience")) != "customer" else {}
            ui = obj(B.get("ui"))
            hasi = bool(ui.get("work"))
            internal = text(build.get("audience")) != "customer"
            shared = [obj(x) for x in arr(obj(cat.get("companyIq")).get("plugins")) if text(obj(x).get("id"))]
            co = obj(cat.get("company"))
            base_name = (text(co.get("short")) or text(co.get("name"))) + " IQ"
            keys = ["labels"] + (["shared"] if shared else []) + ["stack"] + (["work", "pipe"] if hasi else [])

            def overlays():
                page.locator('[data-view="house"]').first.click()
                st = T()
                check("overlays: only room labels are on at first, the internal layers off", st["ov"] == {"labels": True, "shared": False, "stack": False, "work": False, "pipe": False},
                      str(st["ov"]))
                got = page.eval_on_selector_all("#ovbar [data-ov]", "els => els.map(e => e.getAttribute('data-ov'))")
                check("overlays: one toggle per overlay", got == keys, f"{got}, expected {keys}")
                for k in keys[1:]:
                    b = page.locator(f'#ovbar [data-ov="{k}"]')
                    b.click()
                    check(f"overlays: {k} turns on, with aria-pressed", b.get_attribute("aria-pressed") == "true" and T()["ov"][k] is True, str(T()["ov"]))
                cards = page.eval_on_selector_all("#ovDock .ovc:not([hidden])", "els => els.map(e => e.getAttribute('data-card'))")
                exp = (["shared"] if shared else []) + ["stack"] + (["brief"] if hasi else [])
                check("overlays: each overlay docks one card in one column", cards == exp, f"{cards}, expected {exp}")
                check("overlays: one card open at a time", page.locator("#ovDock .ovc-b:not([hidden])").count() == 1, str(page.locator("#ovDock .ovc-b:not([hidden])").count()))
                page.locator("#ovDock [data-dock]").first.click()
                ex = page.eval_on_selector_all("#ovDock [data-dock]", "els => els.map(e => e.getAttribute('aria-expanded'))")
                check("overlays: opening a card closes the others", ex[:1] == ["true"] and all(x == "false" for x in ex[1:]), str(ex))
                if hasi:
                    for theme in ("light", "dark"):
                        if page.evaluate("() => document.documentElement.dataset.theme") != theme:
                            page.locator("[data-theme-toggle]").first.click()
                        mark = page.eval_on_selector_all("#ovbar .ovt.int", "els => els.map(e => getComputedStyle(e, '::after').backgroundColor)")
                        check(f"overlays: the internal toggles keep their marker in {theme}", len(mark) == 2 and all(m not in ("", "rgba(0, 0, 0, 0)", "transparent") for m in mark), str(mark))
                    if page.evaluate("() => document.documentElement.dataset.theme") != "light":
                        page.locator("[data-theme-toggle]").first.click()
                page.wait_for_timeout(500)
                shot(page, "07-overlays.png")
            step("overlays", overlays)

            def company_iq():
                if not shared:
                    return
                page.locator("#baseBtn").dispatch_event("click")
                page.wait_for_selector('#panel[data-view="base"]', timeout=8000)
                head = page.locator("#panel h2").first.inner_text().strip()
                check("company IQ: the base of the house opens its panel", head == base_name, head)
                body = page.locator("#panel").inner_text()
                check("company IQ: labelled as the organization's IQ, built on Microsoft IQ", "built on Microsoft IQ" in body, body[:120])
                n = page.locator("#panel .spl > button[data-shared]").count()
                check("company IQ: lists every shared business plugin", n == len(shared), f"{n} of {len(shared)}")
                sid = text(shared[0].get("id"))
                rooms_with = {text(d.get("id")) for d in depts for u in arr(d.get("useCases")) if sid in arr(obj(u).get("shared"))}
                if T()["sharedSel"] != sid:
                    page.locator(f'#panel .spl > button[data-shared="{sid}"]').click()
                n = page.locator("#panel .reuse li").count()
                check("company IQ: a shared plugin lists every room that reuses it", n == len(rooms_with), f"{n} rooms listed, {len(rooms_with)} expected")
                page.wait_for_timeout(500)
                check("company IQ: arcs draw its reuse across the house", T()["arcs"] > 0, str(T()["arcs"]))
                shot(page, "08-company-iq.png")
                page.keyboard.press("Escape")
                check("company IQ: Esc closes it", T()["pview"] is None, str(T()["pview"]))
            step("company IQ", company_iq)

            def brief():
                if not hasi:
                    return
                W = arr(obj(B.get("work")).get("items"))
                P = obj(B.get("pipe"))
                if not page.locator('#ovDock [data-brief="work"]:visible').count():
                    page.locator('#ovDock [data-dock="brief"]').click()
                chips = page.eval_on_selector_all("#ovDock [data-brief]", "els => els.map(e => [e.getAttribute('data-brief'), e.getAttribute('aria-label')])")
                unit = text(ui.get("workItem")) if len(W) == 1 else text(ui.get("workItems"))
                check("brief: Work IQ counts work items, not pipeline", chips[:1] == [["work", f"Work IQ \u00b7 {len(W)} {unit}"]], str(chips[:1]))
                check("brief: the IQ pipeline lists Fabric, Foundry and Web IQ only", [c[0] for c in chips[1:]] == ["fabric", "foundry", "web"], str(chips))
                page.locator('#ovDock [data-brief="work"]').click()
                page.wait_for_selector('#panel [data-brief-list="work"]', timeout=8000)
                order = page.evaluate("""() => { const L = document.querySelector('#panel [data-brief-list]'), n = L.querySelector('.pnote'), s = L.querySelector('.lsec');
                    return {note: n ? n.textContent : '', first: !!(n && s && (n.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING))}; }""")
                note = text(P.get("note"))
                # every brief from microsoft-iq-account-positioning says what counts as IQ pipeline; a page without it came from an older brief
                check("brief: the not-counted note heads the Work IQ list", bool(note) and order["first"] and note[:40] in order["note"],
                      str(order)[:160] if note else "the brief carries no pipeline note (positioning.pipeline.note); rebuild it with microsoft-iq-account-positioning")
                rows = page.locator('#panel [data-brief-list] [data-witem]').count()
                check("brief: the list shows every work item", rows == len(W), f"{rows} of {len(W)}")
                page.wait_for_timeout(400)
                check("brief: its links light up across the house", T()["arcs"] > 0 or not any(arr(obj(w).get("links")) for w in W), str(T()["arcs"]))
                page.keyboard.press("Escape")
                check("brief: Esc closes the list", T()["pview"] is None and T()["briefIq"] is None, str(T()))
                rc = obj(B.get("rooms"))
                did = next((k for k, v in rc.items() if obj(v).get("work")), None)
                if did:
                    page.locator(f'.rb[data-room="{did}"]').dispatch_event("click")
                    page.locator('#ovDock [data-brief="work"]').click()
                    page.wait_for_selector('#panel [data-brief-list="work"]', timeout=8000)
                    h3 = page.locator('#panel [data-brief-list] .lsec h3').first.inner_text()
                    check("brief: with a room open, its items come first", h3.lower().startswith(text(ui.get("inRoom")).lower()), h3)
                    shot(page, "09-brief-room.png")
                    page.keyboard.press("Escape")
                    page.locator("#panel [data-close]").first.click()
            step("brief", brief)

            def panel_modes():
                d = depts[0]
                page.locator(f'.rb[data-room="{text(d.get("id"))}"]').dispatch_event("click")
                page.wait_for_timeout(400)
                s0 = T()
                page.locator('#panel [data-pw="wide"]').first.click()
                page.wait_for_timeout(700)
                s1 = T()
                check("panel: Wider widens it and the house reflows", s1["pw"] == "wide" and s1["panelWidth"] > s0["panelWidth"] + 40 and s1["houseWidth"] < s0["houseWidth"],
                      f"{s0['panelWidth']}->{s1['panelWidth']}, house {s0['houseWidth']}->{s1['houseWidth']}")
                check("panel: the width toggle reports aria-pressed", page.locator('#panel [data-pw="wide"]').first.get_attribute("aria-pressed") == "true")
                page.locator('#panel [data-pw="focus"]').first.click()
                page.wait_for_timeout(500)
                s2 = T()
                check("panel: full-width focus fills the stage", s2["pw"] == "focus" and s2["panelWidth"] >= 1400, f"{s2['pw']} {s2['panelWidth']}")
                page.locator('#panel [data-pw="focus"]').first.click()
                page.wait_for_timeout(300)
                page.locator("#pgrip").focus()
                w = T()["panelWidth"]
                for _ in range(3):
                    page.keyboard.press("ArrowLeft")
                page.wait_for_timeout(500)
                s3 = T()
                check("panel: the grip resizes it from the keyboard", s3["pw"] == "custom" and s3["panelWidth"] >= w + 100, f"{w}->{s3['panelWidth']} ({s3['pw']})")
                page.keyboard.press("Home")
                page.wait_for_timeout(300)
                page.locator("#panel [data-close]").first.click()
            step("panel", panel_modes)

            def detail():
                u, d = ucs[0], depts[0]
                uid = text(u.get("id"))
                page.locator(f'.rb[data-room="{text(d.get("id"))}"]').dispatch_event("click")
                page.locator(f'#panel [data-ucd="{uid}"]').first.click()
                page.wait_for_selector(f'#panel[data-uc="{uid}"]', timeout=8000)
                pre = page.locator("#panel .pr pre").first.inner_text()
                check("detail: the build prompt, in full", pre.strip() == text(u.get("prompt")).strip(), pre[:100])
                check("detail: the prompt shows its length", f"{len(text(u.get('prompt'))):,} characters" in page.locator("#panel .pr-h").first.inner_text())
                n = page.locator("#panel .say").count()
                check("detail: the customer prompts", n == max(1, len(arr(u.get("customerPrompts")))), str(n))
                check("detail: how the IQs come together, agent to base", page.locator("#panel .mst .row").count() == 6, str(page.locator("#panel .mst .row").count()))
                check("detail: the business plugin card sits under the use case", page.locator("#panel .ucd > .bp-card").count() == 1 and
                      text(obj(u.get("plugin")).get("name")) in page.locator("#panel .bp-card").first.inner_text())
                shot(page, "10-detail.png")
                page.keyboard.press("Escape")
                check("detail: Esc returns to the room", T()["uc"] is None and T()["open"] == text(d.get("id")), str(T()["uc"]))
                page.locator("#panel [data-close]").first.click()
            step("detail", detail)

            def plugin_view():
                d = depts[0]
                u = obj(arr(d.get("useCases"))[0])
                uid, p = text(u.get("id")), obj(u.get("plugin"))
                page.locator(f'.rb[data-room="{text(d.get("id"))}"]').dispatch_event("click")
                page.locator(f'#panel .uc[data-uc="{uid}"] [data-plug]').first.click()
                page.wait_for_selector(f'#panel[data-view="plugin"] .bp[data-plugin="{uid}"]', timeout=8000)
                page.wait_for_timeout(300)
                sk = [obj(x) for x in arr(p.get("skills")) if text(obj(x).get("id"))]
                tl = [obj(x) for x in arr(obj(p.get("toolbox")).get("tools")) if text(obj(x).get("id"))]
                pf = [obj(x) for x in arr(p.get("platforms")) if text(obj(x).get("id"))]
                got = page.evaluate("""() => { const P = document.querySelector('#panel .bp');
                    return {h: P.querySelector('h2').textContent.trim(), sk: P.querySelectorAll('.sk-c').length, tl: P.querySelectorAll('.tl-list li').length,
                      pf: P.querySelectorAll('.pf-c').length, iq: P.querySelectorAll('.bp-map .bp-n.iq').length, wires: P.querySelectorAll('.bp-map svg path').length,
                      big: getComputedStyle(P.querySelector('.bp-big')).backgroundColor, ap: P.querySelectorAll('.tl-list .appr').length}; }""")
                check("business plugin: opens from the use case's plugin chip, by name", got["h"] == text(p.get("name")), got["h"])
                check("business plugin: its skills, toolbox tools and platforms, from the catalog",
                      (got["sk"] == len(sk) if sk else got["sk"] >= 1) and (got["tl"] == len(tl) if tl else got["tl"] >= 1) and got["pf"] == len(pf),
                      f"{got['sk']} skills, {got['tl']} tools, {got['pf']} platforms for {len(sk)}, {len(tl)}, {len(pf)}")
                check("business plugin: every write tool in the toolbox waits for an approval", got["ap"] == sum(1 for t in tl if t.get("approval") is True),
                      f"{got['ap']} approval tags")
                check("business plugin: the map shows the four IQs, with wires from the skills to the toolbox", got["iq"] == 4 and got["wires"] > 0, str(got))
                check("business plugin: the experience builder's purple framing", got["big"] == "rgb(91, 63, 208)", got["big"])
                page.locator('#panel .bp-map [data-bpn^="s:"]').first.hover()
                page.wait_for_timeout(200)
                check("business plugin: pointing at a skill follows it through the plugin", page.locator("#panel .bp-map .bp-n.on").count() >= 2,
                      str(page.locator("#panel .bp-map .bp-n.on").count()))
                shot(page, "11-business-plugin.png")
                page.locator('#panel .bp-hero [data-pfile="plugin.json"]').first.click()
                page.wait_for_selector('#panel .fv[data-file="plugin.json"]', timeout=8000)
                files = set(page.eval_on_selector_all("#panel .fv-tree [data-pfile]", "els => els.map(e => e.getAttribute('data-pfile'))"))
                need = {"plugin.json", "guidance/process.md", "tools/toolbox.json", "sources/sources.json", "policies/approvals.yaml"} | ({"tools/platforms.json"} if pf else set())
                need |= {f"skills/{text(x.get('id'))}/SKILL.md" for x in sk}
                check("business plugin: its files, generated from the catalog", need <= files and len([f for f in files if f.endswith("SKILL.md")]) == got["sk"], str(sorted(files))[:220])
                if sk:
                    page.locator(f'#panel .fv-tree [data-pfile="skills/{text(sk[0].get("id"))}/SKILL.md"]').click()
                    body = page.locator("#panel .fv-code").inner_text()
                    check("business plugin: a skill's SKILL.md names the skill and its tools",
                          f"name: {text(sk[0].get('id'))}" in body and all(text(t) in body for t in arr(sk[0].get("tools"))), body[:160])
                check("business plugin: the file view says it is illustrative", "illustrative" in page.locator("#panel .fv-tag").inner_text().lower())
                shot(page, "12-business-plugin-file.png")
                page.keyboard.press("Escape")
                st = T()
                check("business plugin: Esc closes the file first", st["pview"] == f"plugin:{uid}" and st["pfile"] is None, f"{st['pview']} {st['pfile']}")
                sh = page.locator("#panel .bp-inh [data-plug-sp]")
                if sh.count():
                    sid = sh.first.get_attribute("data-plug-sp")
                    sh.first.click()
                    page.wait_for_selector(f'#panel .bp[data-plugin-sp="{sid}"]', timeout=8000)
                    page.wait_for_timeout(400)
                    st = T()
                    back = page.locator("#panel .pbar [data-pview-back] span").first.inner_text().strip()
                    check("business plugin: a shared plugin opens from it, with Back to the use case's plugin",
                          st["pview"] == f"plugin:{sid}" and st["pstack"] == 1 and back and back in text(p.get("name")), f"{st['pview']} stack {st['pstack']} back {back!r}")
                    check("business plugin: the shared plugin's reuse arcs light up in the house", st["arcs"] > 0, str(st["arcs"]))
                    page.keyboard.press("Escape")
                    check("business plugin: Back returns to the use case's plugin", T()["pview"] == f"plugin:{uid}", str(T()["pview"]))
                page.keyboard.press("Escape")
                check("business plugin: Esc returns where it was opened, the room's use cases", T()["pview"] is None and T()["uc"] is None and T()["open"] == text(d.get("id")) and
                      page.locator(f'#panel .uc[data-uc="{uid}"]').count() == 1, f"{T()['pview']} {T()['uc']}")
                page.locator("#panel [data-close]").first.click()
            step("business plugin", plugin_view)

            def web_iq():
                web = [(obj(u), d) for d in depts for u in arr(d.get("useCases")) if "web" in [text(obj(q).get("iq")) for q in arr(obj(u).get("iqs"))]]
                if not web:
                    return
                full = [(u, d) for u, d in web if arr(obj(u.get("webIq")).get("verticals"))]
                u, d = (full or web)[0]
                uid, wq = text(u.get("id")), obj(u.get("webIq"))
                page.locator(f'.rb[data-room="{text(d.get("id"))}"]').dispatch_event("click")
                page.locator(f'#panel [data-ucd="{uid}"]').first.click()
                page.wait_for_selector(f'#panel[data-uc="{uid}"] .wq', timeout=8000)
                g = page.evaluate("""() => { const w = document.querySelector('#panel .wq'), a = w.querySelector('.wq-h a.btn'), n = w.querySelector('.wq-a'),
                      na = n && n.querySelector('a'), pa = w.querySelector('.wq-h span a');
                    return {head: (w.querySelector('.wq-h b') || {textContent: ''}).textContent.trim(), link: a ? a.textContent.trim() : '', href: a ? a.getAttribute('href') : '',
                      target: a ? a.target : '', rel: a ? a.rel : '', keys: [...w.querySelectorAll('.wq-v li')].map(l => l.dataset.wq),
                      q: (w.querySelector('.wq-q q') || {textContent: ''}).textContent.trim(), portal: pa ? pa.getAttribute('href') : '',
                      note: n ? n.textContent.trim() : '', noteHref: na ? na.getAttribute('href') : '', text: w.textContent, wide: w.scrollWidth - w.clientWidth,
                      after: !!w.previousElementSibling && w.previousElementSibling.classList.contains('iqrows')}; }""")
                check("Web IQ Playground: under the use case's IQs, with the agreed heading and its link (a new tab)",
                      g["after"] and g["head"] == WQ_PLAY["cta"] and g["link"] == WQ_PLAY["link"] and g["href"] == WQ_PLAY["url"] and g["target"] == "_blank"
                      and "noopener" in g["rel"], str({k: g[k] for k in ("after", "head", "link", "href", "target", "rel")}))
                if full:
                    check("Web IQ Playground: the catalog's verticals, in its order, described by the Web IQ portal",
                          g["keys"] == [text(v) for v in arr(wq.get("verticals"))] and g["portal"] == WQ_PORTAL, f"{g['keys']} {g['portal']}")
                    check("Web IQ Playground: the use case's query", g["q"] == text(wq.get("query")), g["q"])
                    page.locator("#panel [data-copy-wq]").first.click()
                    lc = page.evaluate("() => window.__explorerLastCopy || {}")
                    check("Web IQ Playground: Copy puts the query on the clipboard", text(lc.get("text")) == text(wq.get("query")), text(lc.get("text"))[:80])
                if internal:
                    check("Web IQ Playground: internal, the seller's access check links to the Web IQ page",
                          g["note"] == SELLER_UI["wqAccess"] and g["noteHref"] == SELLER_UI["wqUrl"], g["note"])
                else:
                    check("Web IQ Playground: the customer page has no access check, not even in its code",
                          not g["note"] and SELLER_UI["wqAccess"] not in raw, g["note"])
                m = WQ_STATE.search(g["text"])
                check("Web IQ Playground: no access, release or performance words", not m, m.group(0) if m else "")
                check("Web IQ Playground: it fits the panel", g["wide"] <= 1, f"{g['wide']}px wider")
                page.locator(f'#wq-{uid}').scroll_into_view_if_needed()
                shot(page, "10b-web-iq.png")
                page.keyboard.press("Escape")
                page.locator(f'#panel .uc[data-uc="{uid}"] [data-plug]').first.click()
                page.wait_for_selector(f'#panel[data-view="plugin"] .bp[data-plugin="{uid}"]', timeout=8000)
                ln = page.evaluate("""() => { const s = document.querySelector('#panel #bp-iqs .iqr.q-web .wq-l'), a = s && s.querySelector('a');
                    return s ? {t: s.textContent.trim(), href: a ? a.getAttribute('href') : '', target: a ? a.target : ''} : null; }""")
                check("Web IQ Playground: the business plugin's Web IQ row links to it", bool(ln) and ln["href"] == WQ_PLAY["url"] and ln["target"] == "_blank"
                      and ln["t"].startswith(WQ_PLAY["cta"]), str(ln))
                page.keyboard.press("Escape")
                page.locator("#panel [data-close]").first.click()
            step("web iq", web_iq)

            def layers():
                page.locator('[data-view="layers"]').first.click()
                page.wait_for_selector("#v-layers:not([hidden]) #lyNav", timeout=8000)
                sl = page.eval_on_selector_all("#lyNav [data-ly]", "els => els.map(e => e.getAttribute('data-ly'))")
                check("IQ layers: one stack, from the agent through the four IQs to the company base", sl == ["agent", "work", "fabric", "foundry", "web", "base"], str(sl))
                check("IQ layers: the replay waits for a use case", page.locator("[data-ly-replay]").is_disabled())
                u = ucs[0]
                used = [k for k in ("work", "fabric", "foundry", "web") if k in [text(obj(q).get("iq")) for q in arr(u.get("iqs"))]]
                k = "fabric" if "fabric" in used else (used[0] if used else "work")
                page.select_option("#lySel", text(u.get("id")))
                page.wait_for_timeout(300)
                page.locator(f'#lyNav [data-ly="{k}"]').click()
                page.wait_for_timeout(300)
                check("IQ layers: selecting a layer drills into it", T()["lyK"] == k and page.locator("#lyDetail .lyd").count() == 1 and
                      page.locator(f'#lyDetail .lyd[data-lyd="{k}"]').count() == 1 and page.locator(f'#lyNav [data-ly="{k}"]').get_attribute("aria-pressed") == "true", str(T()["lyK"]))
                check("IQ layers: a use case lights the sources it reads", page.locator("#lyDetail .srct.on").count() > 0)
                check("IQ layers: three steps, then what the IQ hands the agent", page.locator("#lyDetail .lyd .bx").count() == 3 and page.locator("#lyDetail .lyd .fl-out").count() == 1)
                page.keyboard.press("ArrowDown")
                check("IQ layers: the arrow keys move through the stack", T()["lyK"] == sl[sl.index(k) + 1], str(T()["lyK"]))
                page.locator("[data-ly-all]").click()
                page.wait_for_timeout(300)
                check("IQ layers: All layers shows every layer", page.locator("#lyDetail .lyd").count() == 6 and page.locator("[data-ly-all]").get_attribute("aria-pressed") == "true")
                rows = page.eval_on_selector_all("#lyDetail .perm-row .t", "els => els.map(e => [e.textContent, Math.round(e.getBoundingClientRect().height)])")
                check("IQ layers: one access note per IQ, each one line", len(rows) == 4 and all(h <= 22 for _, h in rows), str([(t[:24], h) for t, h in rows]))
                notes = " ".join(t for t, _ in rows)
                check("IQ layers: per-IQ access, no blanket permission claim", "Microsoft 365 access" in notes and "document-level access" in notes and
                      not re.search(r"permissions respected", page.locator("#v-layers").inner_text(), re.I), notes[:120])
                more = page.locator("#lyDetail .perm-row .more:visible")
                if more.count():
                    more.first.click()
                    check("IQ layers: more opens the full note", page.locator('#lyDetail .perm-row[data-clamp="0"]').count() == 1)
                links = page.eval_on_selector_all("#v-layers .lk a", "els => els.map(e => e.href)")
                check("IQ layers: links go to Microsoft Learn", links and all(h.startswith("https://learn.microsoft.com/") for h in links), str([h for h in links if not h.startswith("https://learn.microsoft.com/")][:3]))
                shot(page, "13-iq-layers.png")
                page.locator("[data-ly-all]").click()
                page.locator("[data-ly-replay]").click()
                page.wait_for_timeout(300)
                check("IQ layers: the replay starts with the agent and says each step", T()["lyStep"] == 0 and T()["lyK"] == "agent" and
                      "Stop the replay" in page.locator("[data-ly-replay]").inner_text() and page.locator("#lyCap").inner_text().strip(), str(T()["lyStep"]))
                page.wait_for_function("() => window.__explorer.state().lyStep >= 1", timeout=9000)
                check("IQ layers: the replay moves down to the IQs the question needs", T()["lyK"] in used, str(T()["lyK"]))
                page.keyboard.press("Escape")
                check("IQ layers: Esc stops the replay", T()["lyStep"] == -1 and "Replay the question" in page.locator("[data-ly-replay]").inner_text(), str(T()["lyStep"]))
            step("IQ layers", layers)

            def drafts():
                page.locator('[data-view="catalog"]').first.click()
                adds = page.locator("#v-catalog .cc[data-uc] [data-add]")
                adds.nth(0).click()
                adds.nth(2).click()
                page.locator("[data-tray-open]").first.click()
                page.locator('[data-cart-tab="drafts"]').first.click()
                page.wait_for_selector("#tray [data-draft]", timeout=8000)
                names = page.eval_on_selector_all("#tray [data-draft]", "els => els.map(e => [e.getAttribute('data-draft'), e.innerText.trim()])")
                exp = ["build", "ask", "disc", "value", "agenda", "email", "base"] + (["mir"] if MAKE_IT_REAL.get("prompt") else []) + (["notes"] if internal else [])
                check("drafts: every draft, and no empty slot", [n[0] for n in names] == exp and all(n[1] for n in names), str(names))
                picked = T()["tray"]
                blocks = page.locator("#tray [data-draft-block]").count()
                check("drafts: one build prompt per pick, each with its length", blocks == len(picked) and page.locator("#tray .dblock-h .cc2").count() == len(picked), f"{blocks} for {len(picked)}")
                P = [u for u in ucs if text(u.get("id")) in picked]
                heads = {text(u.get("prompt")).split(":")[0] for u in P}
                check("drafts: the build prompts follow one template", len(heads) == 1 and all(("account brief" in text(u.get("prompt"))) == hasi for u in P), str(heads)[:200])
                D = page.evaluate("() => window.__explorer.drafts()")
                secret = [text(obj(x.get("positioning")).get("seller")) for x in depts + ucs]
                secret += [text(obj(w).get("title")) for w in arr(obj(B.get("work")).get("items"))]
                secret += [o for w in arr(obj(B.get("work")).get("items")) for o in arr(obj(w).get("owners")) if isinstance(o, str)]
                secret += [text(obj(m).get("name")) for m in arr(obj(B.get("pipe")).get("items"))]
                secret = [s for s in secret if len(s) >= 8]
                bad = []
                for k in ("ask", "disc", "value", "agenda", "email", "base"):
                    t = text(obj(D.get(k)).get("text"))
                    if not t:
                        bad.append(f"{k} is empty")
                    bad += [f"{k}: {h[1]}" for h in gate_hits(t)]
                    bad += [f"{k}: internal text {s[:30]!r}" for s in secret if s in t]
                    bad += [f"{k}: {m.group(0)}" for m in INTERNAL_SKILLS.finditer(t)]
                    bad += [f"{k}: {m.group(0)}" for m in MSX_ID.finditer(t)]
                    if re.search(re.escape(text(co.get("name"))) + "\u2019s", t):
                        bad.append(f"{k}: a possessive on the company name")
                check("drafts: the customer-facing drafts carry no internal content", not bad, "; ".join(bad[:4]))
                wqp = [u for u in P if "web" in [text(obj(q).get("iq")) for q in arr(u.get("iqs"))] and text(obj(u.get("webIq")).get("query"))]
                bt = text(obj(D.get("base")).get("text"))
                check(f"drafts: the IQ blueprint gives each Web IQ pick ({len(wqp)}) its Playground query and link",
                      all(text(obj(u.get("webIq")).get("query")) in bt for u in wqp) and (not wqp or WQ_PLAY["url"] in bt), bt[-240:])
                check("drafts: no customer-facing draft carries the seller's Web IQ access check",
                      not any(SELLER_UI["wqAccess"] in text(obj(D.get(k)).get("text")) for k in ("ask", "disc", "value", "agenda", "email", "base")))
                page.locator('#tray [data-draft="value"]').click()
                page.wait_for_selector("#draftDoc", timeout=8000)
                check("drafts: rich text, with a heading, sections, lists and a formatting bar",
                      page.locator("#draftDoc h2").count() == 1 and page.locator("#draftDoc h3").count() >= 1 and page.locator("#draftDoc li").count() > 0 and
                      page.locator("#tray .rtb [data-rt]").count() == 6, f"{page.locator('#draftDoc h2').count()} h2, {page.locator('#draftDoc li').count()} items")
                page.locator("#tray [data-draft-copy]").click()
                lc = page.evaluate("() => window.__explorerLastCopy || {}")
                head = f"{text(co.get('name'))} and Microsoft IQ: the value story"
                check("drafts: Copy puts rich text and plain text on the clipboard",
                      "<h2>" in text(lc.get("html")) and text(lc.get("text")).split("\n")[0] == head and "**" not in text(lc.get("text")), text(lc.get("text"))[:80])
                page.locator("#draftDoc h2").click()
                page.keyboard.press("End")
                page.keyboard.type(" (edited)")
                page.wait_for_timeout(200)
                check("drafts: an edit is kept, and Reset comes on", "(edited)" in text(obj(page.evaluate("() => window.__explorer.draftDoc()")).get("md")) and
                      page.locator("#tray [data-draft-reset]").is_enabled())
                page.locator("#tray [data-draft-reset]").click()
                check("drafts: Reset returns to the compiled draft", "(edited)" not in page.locator("#draftDoc").inner_text())
                if internal:
                    page.locator('#tray [data-draft="notes"]').click()
                    check("drafts: seller notes are marked internal", page.locator("#tray .intnote").count() > 0)
                shot(page, "14-drafts.png")
                page.locator('[data-cart-tab="picks"]').first.click()
                page.locator("[data-tray-clear]").first.click()
                page.keyboard.press("Escape")
            step("drafts", drafts)

            def customer_copy_step():
                hb = obj(env.get("build"))
                btn = page.locator("[data-share-open]")
                cc = obj(hb.get("customerCopy"))
                if text(hb.get("audience")) == "customer" or not cc:
                    why = "the customer page" if text(hb.get("audience")) == "customer" else "built with --no-customer-copy"
                    check(f"customer copy: {why} has no Customer copy button and carries no copy", btn.count() == 0 and COPY_TAG.search(raw) is None,
                          f"{btn.count()} buttons")
                    return
                page.locator('[data-view="house"]').first.click()
                check("customer copy: the internal header has the Customer copy button", btn.count() == 1 and btn.is_visible()
                      and btn.get_attribute("aria-haspopup") == "dialog", f"{btn.count()} buttons")
                btn.focus()
                page.keyboard.press("Enter")
                page.wait_for_selector("#share:not([hidden])", timeout=5000)
                st = page.evaluate("() => ({inside: document.getElementById('share').contains(document.activeElement),"
                                   " exp: document.querySelector('[data-share-open]').getAttribute('aria-expanded')})")
                check("customer copy: Enter opens the dialog, with the focus inside it", st["inside"] and st["exp"] == "true", str(st))
                shot(page, "16-customer-copy.png")
                if not cc.get("ok"):
                    n = page.locator("#share [data-share-why] li").count()
                    check("customer copy: with no copy, the dialog says why and offers no download", n >= 1 and page.locator("#share [data-share-dl]").count() == 0
                          and COPY_TAG.search(raw) is None, f"{n} reasons")
                    page.keyboard.press("Escape")
                    return
                got = unpack(raw)
                check("customer copy: the page carries it, named for the company", bool(got) and got[0] == text(cc.get("name")) and len(got[1]) == cc.get("chars"),
                      str(got[0] if got else None))
                if not got:
                    page.keyboard.press("Escape")
                    return
                name, want = got
                d2 = copy.deepcopy(cat)
                d2["audience"] = "customer"
                again = render(customer_envelope(d2, text(hb.get("generated"))))
                at = next((i for i, (x, y) in enumerate(zip(again, want)) if x != y), min(len(again), len(want)))
                check("customer copy: byte for byte the customer build of this catalog", again == want, f"differs at character {at:,} of {len(want):,}")
                keep = tempfile.mkdtemp(prefix="explorer-copy-")
                try:
                    with page.expect_download(timeout=20000) as di:
                        page.keyboard.press("Enter")
                    dl = di.value
                    f = os.path.join(keep, "copy.html")
                    dl.save_as(f)
                    with open(f, "rb") as fh:
                        saved = fh.read()
                finally:
                    shutil.rmtree(keep, ignore_errors=True)
                if shots:
                    with open(os.path.join(shots, "customer-copy.html"), "wb") as fh:
                        fh.write(saved)
                check("customer copy: Download (keyboard) saves exactly that page", saved == want.encode("utf-8"),
                      f"{len(saved):,} bytes for {len(want.encode('utf-8')):,}")
                check("customer copy: the file is named for the company", dl.suggested_filename == name, dl.suggested_filename)
                with open(TEMPLATE, encoding="utf-8") as fh:
                    public = fh.read() + json.dumps(cat, ensure_ascii=False)
                lay, inside = obj(hb.get("internal")), []
                for it in arr(obj(lay.get("work")).get("items")):
                    it = obj(it)
                    inside += [text(it.get("title")), text(it.get("date"))] + [text(o) for o in arr(it.get("owners")) if " " in text(o)]
                for ms in arr(obj(lay.get("pipe")).get("items")):
                    ms = obj(ms)
                    inside += [text(ms.get(k)) for k in ("id", "name", "stage", "link")]
                inside.append(text(obj(lay.get("pipe")).get("note")))
                inside = [x for x in inside if len(x) >= 10 or ISO_DATE.match(x)]
                for D in (INTERNAL_UI, SELLER_UI, {k: v for k, v in SHARE_UI.items() if k not in ("preview", "download")}):
                    for v in D.values():
                        frag = max(re.split(r"\{\w+\}", v), key=len).strip() if isinstance(v, str) else ""
                        if len(frag) >= 8:
                            inside.append(frag)
                leaked = sorted({x for x in inside if x in want and x not in public})
                probs = customer_problems(want, None, public_text(cat))
                check("customer copy: nothing internal (the customer gate, its shape, the internal layers' data and every internal label)",
                      not probs and not leaked, "; ".join((probs + leaked)[:4]))
                later = [w for w in LATER_ONLY if w in want]
                check("customer copy: it names nothing only a later release ships", not later, ", ".join(later))
                perr, pnet = [], []
                on_c = lambda m: perr.append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None
                on_e = lambda e: perr.append(str(e)[:160])
                on_r = lambda r: None if r.url.startswith(("data:", "blob:", "about:")) or r.url.split("#")[0] == url else pnet.append(r.url[:120])
                ctx.on("console", on_c)
                ctx.on("weberror", on_e)
                ctx.on("request", on_r)
                try:
                    with ctx.expect_page(timeout=20000) as pi:
                        page.locator("#share [data-share-preview]").focus()
                        page.keyboard.press("Enter")
                    pv = pi.value
                    pv.wait_for_function("() => window.__explorerReady === true", timeout=30000)
                    pv.wait_for_timeout(600)
                    hd = pv.evaluate("() => { const a = document.querySelector('#aud'), c = document.querySelector('#conf'); return {aud: a && !a.hidden ? a.textContent.trim() : null,"
                                     " conf: c && !c.hidden ? c.textContent.trim() : null, btn: document.querySelectorAll('[data-share-open]').length,"
                                     " rooms: document.querySelectorAll('.rb[data-room]').length, copy: !!document.getElementById('customer-copy')}; }")
                    cb = obj(page_envelope(want).get("build"))
                    check("customer copy: Preview (keyboard) opens it as the customer sees it, offline, with no errors",
                          hd["aud"] == text(cb.get("badge")) and hd["conf"] is None and hd["btn"] == 0 and not hd["copy"] and hd["rooms"] == len(depts)
                          and not perr and not pnet, f"{hd}; {perr[:2]}; {pnet[:2]}")
                    shot(pv, "17-customer-copy-preview.png")
                    pv.close()
                finally:
                    ctx.remove_listener("console", on_c)
                    ctx.remove_listener("weberror", on_e)
                    ctx.remove_listener("request", on_r)
                page.bring_to_front()
                page.keyboard.press("Escape")
                st = page.evaluate("() => ({hidden: document.getElementById('share').hidden, back: !!(document.activeElement && document.activeElement.hasAttribute('data-share-open')),"
                                   " exp: document.querySelector('[data-share-open]').getAttribute('aria-expanded')})")
                check("customer copy: Escape closes the dialog and the focus returns to the button", st["hidden"] and st["back"] and st["exp"] == "false", str(st))
            step("customer copy", customer_copy_step)

            def themes():
                page.locator('[data-view="house"]').first.click()
                light = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                page.locator("[data-theme-toggle]").first.click()
                page.wait_for_timeout(900)
                dark = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                check("themes: dark renders", page.evaluate("() => document.documentElement.dataset.theme") == "dark" and dark != light, f"{light} -> {dark}")
                check("themes: the house draws in dark", page.evaluate("() => window.__explorer.ink()") > 40)
                shot(page, "06-dark.png")
                page.locator("[data-theme-toggle]").first.click()
                check("themes: light comes back", page.evaluate("() => document.documentElement.dataset.theme") == "light")
            step("themes", themes)

            def sources_view():
                page.locator('[data-view="sources"]').first.click()
                page.wait_for_selector("#v-sources:not([hidden])", timeout=8000)
                n = page.locator("#v-sources tr[data-src]").count()
                check("sources: every source listed with its date", n == len(sources), f"{n} rows for {len(sources)} sources")
            step("sources", sources_view)

            def wording():
                bad = []
                for v in ("house", "plan", "layers", "catalog", "sources"):
                    page.locator(f'[data-view="{v}"]').first.click()
                    page.wait_for_timeout(150)
                    t = page.evaluate("() => document.body.innerText + '\\n' + Array.from(document.querySelectorAll('[aria-label],[title],[placeholder]'))"
                                      ".map(e => [e.getAttribute('aria-label'), e.getAttribute('title'), e.getAttribute('placeholder')].filter(Boolean).join(' ')).join('\\n')")
                    for w, rx in (("undefined", r"\bundefined\b"), ("NaN", r"\bNaN\b"), ("[object Object]", r"\[object Object\]"),
                                  ("animation wording", r"animat"), ("Built by", r"\bbuilt\s+by\b"), ("synthetic", r"synthetic")):
                        if re.search(rx, t, re.I if w in ("animation wording", "Built by", "synthetic") else 0):
                            bad.append(f"{w} in the {v} view")
                if re.search(r"\bbuilt\s+by\b", raw, re.I):
                    bad.append("Built by in the page source")
                check("wording: no undefined, NaN, [object Object], animation, Built by or synthetic", not bad, "; ".join(bad))
                if not text(obj(obj(env.get("build")).get("makeItReal")).get("prompt")):
                    later = [w for w in LATER_ONLY if w in raw]
                    check("release: with the make-it-real slot empty, the page names nothing only a later release ships", not later, ", ".join(later))
            step("wording", wording)

            def motion():
                page.locator('[data-view="house"]').first.click()
                page.evaluate("() => { Object.defineProperty(document, 'hidden', {get: () => true, configurable: true}); document.dispatchEvent(new Event('visibilitychange')); }")
                page.wait_for_timeout(200)
                check("motion: rendering pauses when the tab is hidden", T().get("running") is False, str(T()))
                page.evaluate("() => { Object.defineProperty(document, 'hidden', {get: () => false, configurable: true}); document.dispatchEvent(new Event('visibilitychange')); }")
                rm = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
                q = rm.new_page()
                q.on("pageerror", lambda e: out["console"].append(f"pageerror (reduced motion): {str(e)[:200]}"))
                q.goto(url)
                q.wait_for_function("() => window.__explorerReady === true", timeout=30000)
                st = q.evaluate("() => window.__explorer.state()")
                check("motion: reduced motion shows a static view with no auto orbit", st.get("reducedMotion") is True and st.get("auto") is False, str(st))
                if q.locator("[data-share-open]").count():
                    q.locator("[data-share-open]").click()
                    q.wait_for_selector("#share:not([hidden])", timeout=5000)
                    an = q.evaluate("() => getComputedStyle(document.getElementById('share')).animationName")
                    check("motion: with reduced motion the Customer copy dialog opens without movement", an == "none", an)
                rm.close()
            step("motion", motion)

            def boxes_meet(a, b):
                return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]

            def layout():
                for vw in (1500, 820):
                    lc = browser.new_context(viewport={"width": vw, "height": 920}, reduced_motion="reduce", device_scale_factor=1)
                    try:
                        q = lc.new_page()
                        q.on("pageerror", lambda e: out["console"].append(f"pageerror (layout): {str(e)[:200]}"))
                        q.goto(url)
                        q.wait_for_function("() => window.__explorerReady === true", timeout=30000)
                        for k in keys[1:]:
                            q.locator(f'#ovbar [data-ov="{k}"]').click()
                        settle = lambda: (q.wait_for_function("() => !window.__explorer.state().running", timeout=10000), q.wait_for_timeout(250))
                        settle()
                        g = q.evaluate("() => window.__explorer.geom()")
                        R = g["rects"]
                        hit = [(a["n"], b["n"]) for i, a in enumerate(R) for b in R[i + 1:] if boxes_meet(a, b)]
                        check(f"layout {vw}: with every overlay on, no two panels intersect", not hit, str(hit))
                        check(f"layout {vw}: the house and its whole foundation stay in view", (g.get("found") or 0) >= 0.95, str(g.get("found")))
                        H = g["header"]
                        hh = [(a["n"], b["n"]) for i, a in enumerate(H) for b in H[i + 1:]
                              if not ((a.get("inner") or b.get("inner")) and (a["n"].startswith("ttl") or b["n"].startswith("ttl"))) and boxes_meet(a, b)]
                        check(f"layout {vw}: no header text overlaps", not hh, str(hh))
                        d = max(depts, key=lambda x: len(arr(x.get("useCases"))))
                        q.locator(f'.rb[data-room="{text(d.get("id"))}"]').dispatch_event("click")
                        settle()
                        g = q.evaluate("() => window.__explorer.geom()")
                        R = g["rects"]
                        hit = [(a["n"], b["n"]) for i, a in enumerate(R) for b in R[i + 1:] if boxes_meet(a, b)]
                        check(f"layout {vw}: with a room open, still no overlap", not hit, str(hit))
                        check(f"layout {vw}: the open room and the foundation under it stay visible", g.get("room") == 1 and (g.get("foundRoom") or 0) >= 0.95,
                              f"room {g.get('room')}, foundation {g.get('foundRoom')}")
                        shot(q, f"15-layout-{vw}.png")
                    finally:
                        lc.close()
            step("layout", layout)
            check("no console errors", not out["console"], "; ".join(out["console"][:4]))
            check("no network requests", not out["network"], "; ".join(out["network"][:4]))
        finally:
            browser.close()
    done(0 if not out["problems"] else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="write an empty catalog to fill in")
    n.add_argument("--company", required=True); n.add_argument("--out", required=True); n.add_argument("--short")
    n.add_argument("--industry"); n.add_argument("--fictional", action="store_true"); n.add_argument("--date"); n.add_argument("--force", action="store_true")
    c = sub.add_parser("check", help="the schema and the content rules")
    c.add_argument("catalog"); c.add_argument("--audience", choices=["internal", "customer"])
    p = sub.add_parser("prompts", help="each use case's experience builder prompt, from the template")
    p.add_argument("catalog"); p.add_argument("--write", action="store_true", help="fill empty prompts in the file"); p.add_argument("--force", action="store_true")
    b = sub.add_parser("build", help="the interactive explorer page")
    b.add_argument("catalog"); b.add_argument("out"); b.add_argument("--audience", choices=["internal", "customer"])
    b.add_argument("--brand-kit", help="a folder brand_kit.py wrote (brand.json and the logo)")
    b.add_argument("--brand", help='"#primary,#primaryDark,#accent"'); b.add_argument("--logo", help="a PNG, JPEG, GIF, WebP or SVG logo file")
    b.add_argument("--account-brief", help="internal: the layers from a microsoft-iq-account-brief JSON (microsoft-iq-account-positioning); "
                   "customer: the leak gate")
    b.add_argument("--no-customer-copy", action="store_true", help="internal only: leave the customer copy and its button out of the page")
    x = sub.add_parser("export", help="write the customer copy an internal page carries, without a browser")
    x.add_argument("html"); x.add_argument("out", nargs="?", help="default: the copy's own name beside the page")
    x.add_argument("--account-brief", help="also run the brief's leak gate on the copy")
    v = sub.add_parser("verify-html", help="headless browser check (Playwright for Python)")
    v.add_argument("html"); v.add_argument("--shots", help="a folder for screenshots")
    a = ap.parse_args(argv)
    {"new": cmd_new, "check": cmd_check, "prompts": cmd_prompts, "build": cmd_build, "export": cmd_export, "verify-html": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    main()

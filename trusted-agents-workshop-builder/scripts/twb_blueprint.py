"""The Trusted Agents Blueprint document from the filled workbook (Ignite vNext, Nov 2026):
Reads EITHER a filled Blueprint Workbook (.xlsx directly via openpyxl) OR a JSON export (cells/sheets/grid),
and writes BOTH a native Word document (.docx via python-docx) AND blueprint.md + patches.json.
"""
import datetime as dt, json, os, re
from twb_lib import (
    agent1,
    business_plugin,
    cap1,
    dates_line,
    load_assets,
    org_iq_name,
    outcome_line,
    run_seconds,
    scan_output_texts,
    short_name,
    toolbox_name,
    uc,
)

READ = ["Decisions", "Use Case Agent", "Positioning Framework", "Trust Profile", "Action Plan"]


# ---------------------------------------------------------------- reading the export (.xlsx or JSON)
def load_export(export_or_path):
    """Accept an already-parsed dict, a JSON file path, or a native .xlsx Blueprint Workbook path."""
    if isinstance(export_or_path, dict):
        return export_or_path
    path = str(export_or_path)
    if path.lower().endswith(".xlsx"):
        from openpyxl import load_workbook

        wb = load_workbook(path, data_only=True)
        cells = {}
        for name in wb.sheetnames:
            ws = wb[name]
            vals = []
            for row in ws.iter_rows(values_only=True):
                cleaned = []
                for v in row:
                    if isinstance(v, (dt.datetime, dt.date)):
                        cleaned.append(f"{v.day} {v.strftime('%b')} {v.year}")
                    elif isinstance(v, str) and v.startswith("="):
                        cleaned.append("")
                    else:
                        cleaned.append("" if v is None else v)
                vals.append(cleaned)
            cells[name] = {"address": "A1", "values": vals}
        return {"cells": cells}
    return json.load(open(path, encoding="utf-8-sig"))


def _sheets(export):
    if isinstance(export.get("cells"), dict):
        return export["cells"]
    if isinstance(export.get("sheets"), dict):
        return export["sheets"]
    return export


def _a1(ref):
    m = re.match(r"\$?([A-Z]+)\$?(\d+)", ref or "A1")
    c = 0
    for ch in m.group(1):
        c = c * 26 + ord(ch) - 64
    return int(m.group(2)), c


def grid(export, name):
    """The sheet as a list of rows of strings, anchored at A1."""
    e = _sheets(export).get(name)
    if e is None:
        return None
    values = e.get("values") if isinstance(e, dict) else e
    addr = (e.get("address") if isinstance(e, dict) else None) or "A1"
    addr = addr.split("!")[-1].split(":")[0].replace("'", "")
    r0, c0 = _a1(addr)
    out = [[""] * 0 for _ in range(r0 - 1)]
    for row in values or []:
        out.append([""] * (c0 - 1) + ["" if v is None else v for v in row])
    return out


def cell(row, i):
    v = row[i] if i is not None and i < len(row) else ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip() if v is not None else ""


def find_header(g, first, also=None):
    for r, row in enumerate(g or []):
        if row and cell(row, 0) == first and (also is None or also in [cell(row, i) for i in range(len(row))]):
            return r, {cell(row, i): i for i in range(len(row)) if cell(row, i)}
    return None, {}


def rows_after(g, r, stop_first=()):
    out = []
    for row in g[r + 1 :]:
        if not any(cell(row, i) for i in range(len(row))) or cell(row, 0) in stop_first:
            break
        out.append(row)
    return out


def from_serial(v):
    if isinstance(v, str) and not re.match(r"^\d+(\.\d+)?$", v.strip()):
        return v.strip()
    try:
        n = float(v)
    except (TypeError, ValueError):
        return str(v or "")
    if n < 20000:
        return str(v)
    d = dt.date(1899, 12, 30) + dt.timedelta(days=int(n))
    return f"{d.day} {d.strftime('%b')} {d.year}"


def read_export(export):
    warn = []
    got = {}
    g = grid(export, "Decisions")
    r, h = find_header(g, "ID", "Status")
    dec = {}
    if r is None:
        warn.append("export: no Decisions table (header row starting 'ID'); every decision is shown as open")
    else:
        for row in rows_after(g, r):
            i = cell(row, h.get("ID"))
            if not re.match(r"^\d+\.\d+$", i):
                continue
            dec[i] = {
                k: cell(row, h.get(col))
                for k, col in [
                    ("decision", "Your decision"),
                    ("why", "Why"),
                    ("owner", "Owner"),
                    ("status", "Status"),
                    ("evidence", "Evidence from the use case agent"),
                ]
            }
    got["decisions"] = dec
    g = grid(export, "Use Case Agent")
    r, h = find_header(g, "Area", "Detail")
    ua = []
    if r is not None:
        for row in rows_after(g, r):
            ua.append({
                k: cell(row, h.get(col))
                for k, col in [
                    ("area", "Area"),
                    ("item", "Item"),
                    ("detail", "Detail"),
                    ("runs", "Runs as"),
                    ("approval", "Approval"),
                    ("notes", "Notes"),
                ]
            })
    else:
        warn.append("export: no Use Case Agent table; the design comes from the spec")
    got["useCase"] = ua
    g = grid(export, "Positioning Framework")
    r, h = find_header(g, "Candidate", "Tier")
    cands = []
    if r is not None:
        for row in rows_after(g, r, stop_first=("Step",)):
            c = {
                k: cell(row, h.get(col))
                for k, col in [
                    ("name", "Candidate"),
                    ("serves", "Serves"),
                    ("does", "Does"),
                    ("data", "Data"),
                    ("door", "Door"),
                    ("context", "Context"),
                    ("tier", "Tier"),
                    ("next", "Next step"),
                ]
            }
            if c["name"]:
                cands.append(c)
    got["candidates"] = cands
    g = grid(export, "Trust Profile")
    r, h = find_header(g, "Answer", "Evidence")
    tp = {}
    if r is not None:
        for row in rows_after(g, r):
            nm = cell(row, h.get("Answer"))
            if nm:
                tp[nm] = {
                    "evidence": cell(row, h.get("Evidence")),
                    "owner": cell(row, h.get("Owner")),
                    "set": cell(row, h.get("For the use case agent")),
                    "signed": cell(row, h.get("Signed off")),
                }
    got["trust"] = tp
    g = grid(export, "Action Plan")
    r, h = find_header(g, "Window", "Milestone")
    plan, forum = [], {}
    if r is not None:
        for row in rows_after(g, r):
            w = cell(row, h.get("Window"))
            plan.append({
                "window": f"{w} days" if w.isdigit() else w,
                "milestone": cell(row, h.get("Milestone")),
                "owner": cell(row, h.get("Owner")),
                "date": from_serial(row[h["Target date"]] if h.get("Target date") is not None and h["Target date"] < len(row) else ""),
                "status": cell(row, h.get("Status")),
            })
        r2, _ = find_header(g, "Governance forum")
        if r2 is not None:
            for row in rows_after(g, r2):
                forum[cell(row, 0)] = cell(row, 1)
    got["plan"], got["forum"] = plan, forum
    return got, warn


# ---------------------------------------------------------------- writing the Blueprint (.md + native .docx)
class Doc:
    def __init__(self):
        self.L = []
        self.widths = []
        self.blocks = []

    def a(self, s=""):
        self.L.append(s)
        if s and not s.startswith("---"):
            self.blocks.append(("md", s))

    def table(self, head, rows, widths):
        assert len(head) == len(widths)
        self.widths.append(widths)
        self.L.append("| " + " | ".join(head) + " |")
        self.L.append("|" + "---|" * len(head))
        cleaned_rows = []
        for r in rows:
            assert len(r) == len(head), (head, r)
            cr = [clean(c) for c in r]
            cleaned_rows.append(cr)
            self.L.append("| " + " | ".join(c or " " for c in cr) + " |")
        self.L.append("")
        self.blocks.append(("table", head, cleaned_rows, widths))


def clean(s):
    return re.sub(r"\s+", " ", str(s or "").replace("|", "/")).strip()


def lc1(s):
    """Lower case the first letter unless the first word is an acronym or a name such as OneLake."""
    if not s:
        return s
    w = s.split()[0]
    return s if (len(w) > 1 and (w.isupper() or any(c.isupper() for c in w[1:]))) else s[:1].lower() + s[1:]


def personalize(text, A1, ORG_IQ, TB_NAME):
    A1c = cap1(A1)
    t = text.replace("Your use case agent", A1c).replace("your use case agent", A1)
    t = t.replace("Your agent's", f"{A1c}'s").replace("your agent's", f"{A1}'s")
    t = t.replace("Your agent", A1c).replace("your agent", A1)
    t = t.replace("<Customer> IQ", ORG_IQ).replace("your organization IQ", ORG_IQ).replace("Your organization IQ", ORG_IQ)
    t = t.replace("<Customer> Toolbox", TB_NAME).replace("your shared Toolbox", TB_NAME)
    return t


def _set_cell_shading(cell_obj, hex_color):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tcPr = cell_obj._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _set_cell_margins(cell_obj, top=70, bottom=70, left=100, right=100):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tcPr = cell_obj._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(tbl, color="E3DCF7"):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def _add_formatted_runs(p, text, base_color, base_pt=10):
    from docx.shared import Pt, RGBColor

    # Parse simple **bold** and *italic* segments
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for tok in tokens:
        if not tok:
            continue
        run = p.add_run()
        run.font.name = "Segoe UI"
        run.font.size = Pt(base_pt)
        run.font.color.rgb = RGBColor.from_string(base_color)
        if tok.startswith("**") and tok.endswith("**"):
            run.text = tok[2:-2]
            run.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            run.text = tok[1:-1]
            run.italic = True
        else:
            run.text = tok


def render_docx(d, NAME, out_docx):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor, Twips

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.875)
        sec.bottom_margin = Inches(0.875)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)
        hdr = sec.header
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run(f"Trusted Agents Blueprint · {NAME}")
        hr.font.name = "Segoe UI"
        hr.font.size = Pt(9)
        hr.font.color.rgb = RGBColor.from_string("6B6585")

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor.from_string("1E0E4A")

    for blk in d.blocks:
        if blk[0] == "md":
            for raw in blk[1].splitlines():
                ln = raw.strip()
                if not ln:
                    continue
                if ln.startswith("# "):
                    p = doc.add_paragraph()
                    p.paragraph_format.space_before = Pt(4)
                    p.paragraph_format.space_after = Pt(4)
                    p.paragraph_format.keep_with_next = True
                    r = p.add_run(ln[2:])
                    r.font.name = "Segoe UI"
                    r.font.size = Pt(22)
                    r.bold = True
                    r.font.color.rgb = RGBColor.from_string("1E0E4A")
                elif ln.startswith("## "):
                    p = doc.add_paragraph()
                    p.paragraph_format.space_before = Pt(14)
                    p.paragraph_format.space_after = Pt(4)
                    p.paragraph_format.keep_with_next = True
                    r = p.add_run(ln[3:])
                    r.font.name = "Segoe UI"
                    r.font.size = Pt(14)
                    r.bold = True
                    r.font.color.rgb = RGBColor.from_string("5A2FC4")
                elif ln.startswith("### "):
                    p = doc.add_paragraph()
                    p.paragraph_format.space_before = Pt(10)
                    p.paragraph_format.space_after = Pt(3)
                    p.paragraph_format.keep_with_next = True
                    r = p.add_run(ln[4:])
                    r.font.name = "Segoe UI"
                    r.font.size = Pt(11.5)
                    r.bold = True
                    r.font.color.rgb = RGBColor.from_string("3B1F8C")
                elif re.match(r"^\d+\.\s+", ln):
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.25)
                    p.paragraph_format.space_after = Pt(2)
                    _add_formatted_runs(p, ln, "1E0E4A", 9.5)
                else:
                    p = doc.add_paragraph()
                    p.paragraph_format.space_after = Pt(5)
                    col_hex = "6B6585" if (ln.startswith("*") and ln.endswith("*")) else "1E0E4A"
                    _add_formatted_runs(p, ln, col_hex, 9.5)
        elif blk[0] == "table":
            _, head, rows, widths = blk
            tbl = doc.add_table(rows=1 + len(rows), cols=len(head))
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            _set_table_borders(tbl)
            # Header row
            hdr_row = tbl.rows[0]
            trPr = hdr_row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:tblHeader"))
            trPr.append(OxmlElement("w:cantSplit"))
            for ci, text in enumerate(head):
                c = hdr_row.cells[ci]
                c.width = Twips(widths[ci])
                _set_cell_shading(c, "5A2FC4")
                _set_cell_margins(c)
                p = c.paragraphs[0]
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                r = p.add_run(text)
                r.font.name = "Segoe UI"
                r.font.size = Pt(9)
                r.bold = True
                r.font.color.rgb = RGBColor.from_string("FFFFFF")
            # Body rows
            for ri, row in enumerate(rows):
                trow = tbl.rows[ri + 1]
                trow._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                shade = "F6F3FF" if ri % 2 == 1 else "FFFFFF"
                for ci, text in enumerate(row):
                    c = trow.cells[ci]
                    c.width = Twips(widths[ci])
                    if shade != "FFFFFF":
                        _set_cell_shading(c, shade)
                    _set_cell_margins(c)
                    p = c.paragraphs[0]
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.space_after = Pt(1)
                    r = p.add_run(text or "")
                    r.font.name = "Segoe UI"
                    r.font.size = Pt(8.5)
                    r.bold = ci == 0 and len(head) >= 4
                    r.font.color.rgb = RGBColor.from_string("1E0E4A")
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(4)

    os.makedirs(os.path.dirname(os.path.abspath(out_docx)), exist_ok=True)
    doc.save(out_docx)
    return out_docx


def build(spec, export_or_path, out_dir, docx_path=None):
    W, P = load_assets()
    NAME = spec["customer"]["name"]
    SH = short_name(spec)
    A1 = agent1(spec)
    A1c = cap1(A1)
    ORG_IQ = org_iq_name(spec)
    TB_NAME = toolbox_name(spec)
    BP = business_plugin(spec)
    RUN_S = run_seconds(spec)
    export = load_export(export_or_path)
    got, warn = read_export(export)
    dec = got["decisions"]
    os.makedirs(out_dir, exist_ok=True)
    d = Doc()
    d.a(f"---\ntitle: {NAME} Trusted Agents Blueprint\nsubject: Decisions from the Trusted Agents Workshop\nauthor: Microsoft\n---\n")
    d.a("# Trusted Agents Blueprint\n")
    d.a(f"*{NAME} · Decisions from the Trusted Agents Workshop · {dates_line(spec)}*\n")
    d.a(
        f"This Blueprint records how {SH} will ground, build, prove, control, trust, improve and govern agents across cloud, partner platforms and employee devices. "
        f"Each decision was made in the workshop and seen working in {A1}, powered by {BP['name']} ({ORG_IQ}) and {TB_NAME}. "
        "Use it to set the standard for every agent your teams build or buy, and to position each new agent with one framework.\n"
    )
    d.a(
        "**How to use it.** Leaders read the Blueprint on a page. The teams that run each layer own their section of decisions by layer. Anyone "
        f"proposing a new agent starts with the positioning framework. {A1c} is the reference design, and the path to production is the plan.\n"
    )

    # 1 on a page
    st = {"Decided": 0, "To validate": 0, "Open": 0}
    for L in W["layers"]:
        for x in L["decisions"]:
            s = (dec.get(x["id"]) or {}).get("status") or "Open"
            st[s if s in st else "Open"] += 1
    n = sum(st.values())
    d.a("## 1. The Blueprint on a page\n")
    d.a("### Principles\n")
    for i, x in enumerate(W["principles"], 1):
        d.a(f"{i}. {x}")
    d.a("")
    d.a("### Every decision\n")
    d.a(f"**Status.** {st['Decided']} of {n} decisions decided, {st['To validate']} to validate and {st['Open']} open.\n")
    rows = []
    for L in W["layers"]:
        for x in L["decisions"]:
            r = dec.get(x["id"]) or {}
            rows.append([x["id"], L["short"], r.get("decision") or x["decision"], r.get("owner", ""), r.get("status") or "Open"])
    d.table(["ID", "Layer", "Decision", "Owner", "Status"], rows, [640, 1600, 5000, 1200, 920])

    # 2 by layer
    d.a("## 2. Decisions by layer\n")
    for L in W["layers"]:
        d.a(f"### {L['act']} · {L['topic']}\n")
        d.a(f"**What we learned.** {L['learn']}\n")
        d.a(f"**What we saw in your use case agent.** {personalize(L['see'], A1, ORG_IQ, TB_NAME)}\n")
        rows, ev = [], []
        for x in L["decisions"]:
            r = dec.get(x["id"]) or {}
            status = r.get("status") or "Open"
            if r.get("decision"):
                yours = f"{status}: {r['decision'].rstrip('.')}." + (f" Why: {r['why'].rstrip('.')}." if r.get("why") else "")
            else:
                yours = status
            rows.append([x["id"], f"{x['decision']} Options: {x['options']}.", x["start"], yours, r.get("owner", "")])
            if r.get("evidence"):
                ev.append(f"{x['id']}: {r['evidence'].rstrip('.')}")
        d.table(["ID", "Decision and options", "A common starting point", "Your decision and why", "Owner"], rows, [600, 2900, 2400, 2460, 1000])
        if ev:
            d.a(f"**Evidence from your use case agent.** {'; '.join(ev)}.\n")

    # 3 framework
    d.a("## 3. The agent positioning framework\n")
    d.a("Every new agent goes through the same five steps. The trust tier it lands in sets the controls it needs, the evaluation bar and who approves it.\n")
    d.table(["Step", "What you decide"], [[x["step"], x["text"]] for x in W["positioning"]], [1900, 7460])
    d.table(["Trust tier", "What the agent does", "Required controls"], [[x["tier"], x["does"], x["controls"]] for x in W["tiers"]], [1900, 2400, 5060])
    d.a("### Your agents, placed\n")
    cands = got["candidates"] or [{"name": f"{uc(spec)['name'] or 'Your use case agent'}", "serves": "", "does": "", "data": "", "door": "", "context": "", "tier": "", "next": ""}]
    rows = [
        [
            c["name"],
            ", ".join(x for x in (c["serves"], c["does"].lower() if c["does"] else "") if x),
            c["data"],
            "; ".join(x for x in (c["door"], c["context"]) if x),
            c["tier"],
            c["next"],
        ]
        for c in cands
    ]
    while len(rows) < 4:
        rows.append(["", "", "", "", "", ""])
    d.table(["Agent", "Serves and does", "Data", "Door and context", "Tier", "Next step"], rows, [1800, 1800, 1300, 2060, 900, 1500])

    # 4 the use case agent
    ua = got["useCase"]

    def items(area, fmt):
        return [fmt(x) for x in ua if x["area"] == area and (x["detail"] or x["notes"] or x["runs"])]

    def one(area, item):
        for x in ua:
            if x["area"] == area and x["item"] == item:
                return x["detail"]
        return ""

    if ua:
        u = {
            "name": one("Purpose", "Use case"),
            "decision": one("Purpose", "Decision it supports"),
            "measure": one("Outcome", "Measure"),
            "baseline": one("Outcome", "Baseline"),
            "target": one("Outcome", "Target"),
            "users": one("Users", "Who and how many"),
            "channel": one("Users", "Channel"),
            "timing": one("Users", "Typical completion time") or f"About {RUN_S} seconds",
            "success": one("Success", "What success looks like"),
        }
    else:
        u = uc(spec)
        u["timing"] = f"About {RUN_S} seconds"
    outc = u["measure"] + (f": {u['baseline']} today" if u["baseline"] else "") + (f", target {u['target']}" if u["target"] else "") if u["measure"] else outcome_line(spec)
    runs = lambda r: {
        "on behalf of the user": "runs on behalf of the user",
        "agent identity": "runs as the agent's own identity",
        "": "identity still to set",
    }.get((r or "").strip().lower(), f"runs as {lc1(r)}")
    tools = items("Tools", lambda x: f"{x['item']}: {x['detail']}; {runs(x['runs'])}" + ("; a person approves before it runs" if x["approval"] == "Yes" else ""))
    data_ = items("Data", lambda x: f"{x['item']}: {x['detail']}" + (f" ({lc1(x['notes'])})" if x["notes"] else ""))

    def meaning(x):
        if x["item"] in ("Entities", "Measures"):
            return f"{x['item']}: {x['detail']}"
        own = x["detail"][len("Owner: ") :] if x["detail"].startswith("Owner: ") else x["detail"]
        return f"{x['item']} semantic model" + (f", owned by the {lc1(own)}" if own else "") + (f", {lc1(x['notes'])}" if x["notes"] else "")

    mean = items("Business meaning", meaning)
    ec_items = items("Enterprise context", lambda x: f"{x['item']}: {x['detail']}")
    ec_line = "; ".join(ec_items) if ec_items else f"{BP['name']} ({ORG_IQ}) exposed once through {TB_NAME}"
    golden = [x for x in ua if x["area"] == "Evaluation" and x["item"] == "Golden request" and x["detail"]]
    rub = one("Evaluation", "Rubric and threshold")
    design = [
        ("Purpose and the decision it supports", ": ".join(x for x in (u["name"], lc1(u["decision"])) if x)),
        ("Outcome, measure, baseline and target", ". ".join(x for x in (outc, f"Success: {lc1(u['success'])}" if u["success"] else "") if x)),
        ("Users, channel and typical completion time", "; ".join(x for x in (u["users"], u["channel"], u.get("timing", "")) if x)),
        ("Enterprise context: organization IQ Business Plugin and shared Toolbox", ec_line),
        ("Instructions and policies", "; ".join(items("Instructions", lambda x: x["detail"]))),
        ("Skills", "; ".join(items("Skills", lambda x: f"{x['item']}: {x['detail']}"))),
        ("Tools, the identity each runs as, and approvals", "; ".join(tools)),
        ("Data and business meaning", "; ".join(data_ + mean)),
        ("Knowledge", "; ".join(items("Knowledge", lambda x: x["detail"]))),
        (
            "Guardrails and Agent controls",
            ". ".join(
                x
                for x in (
                    (
                        "Never " + "; ".join(lc1(x["detail"]) for x in ua if x["area"] == "Guardrails" and x["item"] == "Never" and x["detail"])
                    )
                    if any(x["area"] == "Guardrails" and x["item"] == "Never" and x["detail"] for x in ua)
                    else "",
                    "; ".join(f"Refuses: {x['detail']}" for x in ua if x["area"] == "Guardrails" and x["item"] == "Refuse" and x["detail"]),
                )
                if x
            ),
        ),
        ("Evaluation: rubric, golden data and threshold", "; ".join(x for x in (f"{len(golden)} golden requests from real work" if golden else "", rub) if x)),
        ("What changed in the workshop", one("Workshop", "What changed in the workshop")),
    ]
    assert [a for a, _ in design] == W["useCaseDesign"]
    d.a("## 4. Your use case agent\n")
    d.a(f"{A1c}: the reference design every new agent can start from.\n")
    d.table(["Design", "Detail"], [[a, b] for a, b in design], [3000, 6360])
    d.a("### Trust profile\n")
    tp = got["trust"]
    d.table(
        ["Answer", "What it covers", "Evidence", "Owner"],
        [[t["name"], t["covers"], (tp.get(t["name"]) or {}).get("evidence", ""), (tp.get(t["name"]) or {}).get("owner", "")] for t in W["trustProfile"]],
        [1500, 3800, 2760, 1300],
    )

    # 5 path to production
    d.a("## 5. Path to production and roadmap\n")
    plan = got["plan"] or [{"window": f"{x['days']} days", "milestone": x["milestone"], "owner": "", "date": ""} for x in W["actionPlan"]]
    d.table(["When", "Milestone", "Owner", "Date"], [[p["window"], p["milestone"], p["owner"], p["date"]] for p in plan], [1300, 5560, 1400, 1100])
    d.a("### Governance forum\n")
    d.table(["", "Detail"], [[x, got["forum"].get(x, "")] for x in W["governanceForum"]], [2400, 6960])

    d.a("## Capability status\n")
    d.a(f"Status as of {W['kit']['asOf']}. Microsoft confirms it again before each release decision.\n")
    d.table(["Capability", "Status", "Act"], [[x["capability"], x["status"], x["where"]] for x in W["status"]], [5300, 2300, 1760])
    d.a(f"*{NAME} owns this Blueprint and its decisions. Prepared with Microsoft.*")
    md = "\n".join(d.L)
    open(os.path.join(out_dir, "blueprint.md"), "w", encoding="utf-8").write(md)

    docx_out = None
    if docx_path:
        docx_out = render_docx(d, NAME, docx_path)

    patches = [
        {"op": "set_theme", "accent": "5A2FC4", "ink": "1E0E4A", "muted": "6B6585"},
        {"op": "set_section", "marginLeftTwips": 1440, "marginRightTwips": 1440, "marginTopTwips": 1260, "marginBottomTwips": 1260},
        {"op": "set_paragraph_style", "paragraph": 0, "style": "Title"},
        {"op": "set_header_footer", "kind": "header", "text": f"Trusted Agents Blueprint · {NAME}", "align": "right"},
    ]
    for i, w in enumerate(d.widths):
        patches.append({"op": "set_table_style", "table": i, "style": "MediumShading1-Accent1"})
        patches.append({"op": "set_table_row_format", "table": i, "row": 0, "headerRow": True})
        for c, wt in enumerate(w):
            patches.append({"op": "set_table_column_width", "table": i, "col": c, "widthTwips": wt})
    json.dump(patches, open(os.path.join(out_dir, "patches.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    body = md.split("---\n", 2)[-1]
    vis = re.sub(r"https?://\S+", "", body)
    warn += scan_output_texts([(f"line {i + 1}", ln) for i, ln in enumerate(vis.splitlines())], P, "blueprint", spec)
    cwd = os.getcwd()
    rel = lambda p: os.path.relpath(os.path.abspath(os.path.join(out_dir, p)), cwd)
    return {
        "docx": docx_out,
        "markdown": rel("blueprint.md"),
        "patches": rel("patches.json"),
        "tables": len(d.widths),
        "patchCount": len(patches),
        "decisions": {"total": n, **st},
        "candidates": len(got["candidates"]),
        "trustEvidence": sum(1 for v in tp.values() if v.get("evidence")),
        "warnings": warn,
        "apply": "Native .docx generated directly via python-docx; blueprint.md + patches.json also available for live editing",
    }

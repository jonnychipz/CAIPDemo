"""Blueprint workbook (Ignite vNext, Nov 2026):
Generates BOTH a native 9-sheet Excel workbook (.xlsx) via openpyxl (with live formulas, styling, freeze panes,
data validations and conditional formatting) AND Workbook Markdown seed + patch batches (workbook-N.json).
"""
import datetime as dt, json, math, os, re
from twb_lib import (
    ORG_TAG_FOR_ROLE,
    PATHS,
    agent1,
    pilots_and_candidates,
    agent_part,
    block_date,
    business_plugin,
    cap1,
    data_part,
    dates_line,
    day_dates,
    env_mode,
    first_name_for,
    framing,
    load_assets,
    org_iq_name,
    outcome_line,
    run_seconds,
    scan_output_texts,
    short_name,
    skills_list,
    toolbox_name,
    tools_list,
    uc,
)

FONT = "Segoe UI"
HDR = "5A2FC4"
INK = "1E0E4A"
BAND = "F6F3FF"
ACC = "FFF1D6"
LINE = "E3DCF7"
SUB = "ECE6FF"
INPUT = "FFFBEF"
MUTED = "6B6585"
SHEETS = [
    "README",
    "Two Day Agenda",
    "Intake",
    "Use Case Agent",
    "Decisions",
    "Positioning Framework",
    "Trust Profile",
    "Scorecard",
    "Action Plan",
]
LEADS = {
    "AE": "Account executive",
    "SE": "Solution engineer",
    "GBB": "Global black belt",
    "CSA": "Cloud solution architect",
    "Data SE": "Data solution engineer",
    "Specialist": "Specialist",
}
ROLE_FOR_LAYER = {
    "build": "engineering",
    "data": "data",
    "tools": "identity",
    "quality": "owner",
    "controls": "security",
    "trust": "owner",
    "optimize": "engineering",
    "govern": "risk",
}
STATUS3 = ["Not started", "In progress", "Done"]
DSTATUS = ["Open", "To validate", "Decided"]
RUNS = {"user": "On behalf of the user", "agent": "Agent identity"}


def serial(d):
    return (d - dt.date(1899, 12, 30)).days


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def lead_words(lead):
    parts = re.split(r"\s+and\s+", lead or "")
    return " and ".join(LEADS.get(p.strip(), p.strip()) for p in parts if p.strip())


def kind_label(b):
    if b["kind"] == "learn":
        return "Learn and see it" if "Learn and see it" in b["title"] else "Learn"
    return {"talk": "Talk", "see": "See it", "decide": "Decide", "wrap": "Wrap", "readout": "Readout", "break": "Break"}[b["kind"]]


def used_in_map(W):
    out = {}
    for x in W["intakeToBuild"]:
        key = x["intake"]
        m = re.match(r"([A-G])(\d)\s+to\s+([A-G])(\d)", key)
        ids = [f"{m.group(1)}{i}" for i in range(int(m.group(2)), int(m.group(4)) + 1)] if m else [k.strip() for k in key.split(",")]
        for i in ids:
            out[i] = x["shown"]
    out.setdefault("A2", "Act 5")
    out.setdefault("G1", "Before Day 1")
    out.setdefault("G2", "Before Day 1")
    return out


class Sheet:
    def __init__(self, name, title, header, widths):
        self.name, self.n = name, len(header)
        self.rows = [[title] + [None] * (self.n - 1), list(header)]
        self.widths = widths

    def add(self, cells):
        r = list(cells) + [None] * (self.n - len(cells))
        self.rows.append([None if (x == "" or x is None) else x for x in r[: self.n]])
        return len(self.rows)

    @property
    def last(self):
        return len(self.rows)


# ---------------------------------------------------------------- native openpyxl renderer
def _apply_format(cell, f):
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    cur_font = cell.font
    if any(k in f for k in ("fontName", "fontSize", "bold", "italic", "fontColor")):
        cell.font = Font(
            name=f.get("fontName", cur_font.name or FONT),
            size=f.get("fontSize", cur_font.size or 10),
            bold=f.get("bold", cur_font.bold),
            italic=f.get("italic", cur_font.italic),
            color=f.get("fontColor", cur_font.color.rgb if cur_font.color and cur_font.color.type == "rgb" else INK),
        )
    if "fillColor" in f:
        cell.fill = PatternFill("solid", fgColor=f["fillColor"])
    cur_al = cell.alignment
    if any(k in f for k in ("horizontal", "vertical", "wrapText")):
        cell.alignment = Alignment(
            horizontal=f.get("horizontal", cur_al.horizontal),
            vertical=f.get("vertical", cur_al.vertical or "top"),
            wrap_text=f.get("wrapText", cur_al.wrap_text),
        )
    if "border" in f:
        side = Side(style=f["border"].get("style", "thin"), color=f["border"].get("color", LINE))
        cell.border = Border(left=side, right=side, top=side, bottom=side)
    if "numberFormat" in f:
        cell.number_format = f["numberFormat"]


def render_xlsx(S, Pp, out_xlsx):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import column_index_from_string
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    wb.remove(wb.active)
    ws_map = {}

    for name in SHEETS:
        sh = S[name]
        ws = wb.create_sheet(title=name)
        ws.views.sheetView[0].showGridLines = True
        for ri, row in enumerate(sh.rows, start=1):
            for ci, val in enumerate(row, start=1):
                if val is not None:
                    ws.cell(row=ri, column=ci, value=val)
        ws_map[name] = ws

    explicit_heights = {}
    for op in Pp:
        kind = op["op"]
        ws = ws_map[op["sheet"]]
        if kind == "merge_cells":
            ws.merge_cells(op["range"])
        elif kind == "format_range":
            rng_str = op["range"]
            if ":" in rng_str:
                for row_cells in ws[rng_str]:
                    for cell in row_cells:
                        _apply_format(cell, op["format"])
            else:
                _apply_format(ws[rng_str], op["format"])
        elif kind == "set_row_heights":
            for rspec in op["rows"]:
                ws.row_dimensions[rspec["row"]].height = rspec["height"]
                explicit_heights[(op["sheet"], rspec["row"])] = rspec["height"]
        elif kind == "set_freeze_panes":
            ws.freeze_panes = op["cell"]
        elif kind == "set_column_widths":
            for cspec in op["columns"]:
                ws.column_dimensions[cspec["column"]].width = cspec["width"]
        elif kind == "add_data_validation":
            v = op["validation"]
            dv = DataValidation(
                type=v.get("validationType", "list"),
                operator=v.get("operator"),
                formula1=v.get("formula1"),
                formula2=v.get("formula2"),
                allow_blank=v.get("allowBlank", True),
            )
            if v.get("errorTitle"):
                dv.errorTitle = v["errorTitle"]
            if v.get("errorMessage"):
                dv.error = v["errorMessage"]
            if v.get("promptTitle"):
                dv.promptTitle = v["promptTitle"]
            if v.get("prompt"):
                dv.prompt = v["prompt"]
            ws.add_data_validation(dv)
            dv.add(op["range"])
        elif kind == "add_conditional_format":
            rule = op["rule"]
            st = rule.get("style", {})
            fill = PatternFill("solid", fgColor=st["fillColor"]) if st.get("fillColor") else None
            font = Font(color=st.get("fontColor", INK), bold=bool(st.get("bold", False)))
            if rule.get("kind") == "cellIs":
                cf_rule = CellIsRule(operator=rule.get("operator", "equal"), formula=[str(rule["formula"])], fill=fill, font=font)
            else:
                # containsText using standard Excel SEARCH formula anchored on top-left cell
                tl = op["range"].split(":")[0]
                txt = str(rule.get("text", "")).replace('"', '""')
                cf_rule = FormulaRule(formula=[f'ISNUMBER(SEARCH("{txt}",{tl}))'], fill=fill, font=font)
            ws.conditional_formatting.add(op["range"], cf_rule)

    # Smart auto row heights for wrapped data rows without explicit heights
    for name in SHEETS:
        sh = S[name]
        ws = ws_map[name]
        col_widths = {column_index_from_string(c): w for c, w in sh.widths.items()}
        for ri in range(3, sh.last + 1):
            if (name, ri) in explicit_heights:
                continue
            max_lines = 1
            for ci, val in enumerate(sh.rows[ri - 1], start=1):
                if isinstance(val, str) and val and not val.startswith("="):
                    w = max(8, col_widths.get(ci, 16) - 2)
                    lines = sum(max(1, math.ceil(len(p) / w)) for p in val.split("\n"))
                    max_lines = max(max_lines, lines)
            ws.row_dimensions[ri].height = max(20, min(95, max_lines * 15 + 6))

    os.makedirs(os.path.dirname(os.path.abspath(out_xlsx)), exist_ok=True)
    wb.save(out_xlsx)
    return out_xlsx


def build(spec, out_dir, xlsx_path=None):
    W, P = load_assets()
    fr = framing(spec, P)
    A1 = agent1(spec)
    A1c = cap1(A1)
    NAME = spec["customer"]["name"]
    SH = short_name(spec)
    ORG_IQ = org_iq_name(spec)
    TB_NAME = toolbox_name(spec)
    BP = business_plugin(spec)
    RUN_S = run_seconds(spec)
    ws = spec.get("workshop", {}) or {}
    u = uc(spec)
    env = env_mode(spec)
    dp = data_part(spec)
    d1, d2 = day_dates(spec)
    T = lambda s: f"{NAME} · {s}"
    team = ", ".join(f"{t.get('name', '')} ({t.get('role', '')})" for t in (spec.get("team") or []))
    S = {}
    Pp = []

    def fmt(sheet, rng, **f):
        Pp.append({"op": "format_range", "sheet": sheet, "range": rng, "format": f})

    def merge(sheet, rng):
        Pp.append({"op": "merge_cells", "sheet": sheet, "range": rng})

    def dv(sheet, rng, items, title):
        Pp.append({
            "op": "add_data_validation",
            "sheet": sheet,
            "range": rng,
            "validation": {
                "validationType": "list",
                "formula1": '"' + ",".join(items) + '"',
                "allowBlank": True,
                "errorTitle": title,
                "errorMessage": "Choose one of: " + ", ".join(items),
            },
        })

    def cf(sheet, rng, text, fill, ink, bold=False):
        st = {"fillColor": fill, "fontColor": ink}
        if bold:
            st["bold"] = True
        Pp.append({"op": "add_conditional_format", "sheet": sheet, "range": rng, "rule": {"kind": "containsText", "operator": "containsText", "text": text, "style": st}})

    def border(sheet, rng):
        fmt(sheet, rng, border={"style": "thin", "color": LINE})

    def base(sh, bands=(), hdr_h=24):
        L = col(sh.n)
        s = sh.name
        merge(s, f"A1:{L}1")
        fmt(s, f"A1:{L}{sh.last}", fontName=FONT, fontSize=10, vertical="top", wrapText=True, fontColor=INK)
        fmt(s, f"A1:{L}1", bold=True, fontSize=14, fontColor=INK, vertical="center", wrapText=False)
        fmt(s, f"A2:{L}2", bold=True, fillColor=HDR, fontColor="FFFFFF", vertical="center")
        for a, b in bands:
            fmt(s, f"A{a}:{L}{b}", fillColor=BAND)
        Pp.append({"op": "set_row_heights", "sheet": s, "rows": [{"row": 1, "height": 30}, {"row": 2, "height": hdr_h}]})
        Pp.append({"op": "set_freeze_panes", "sheet": s, "cell": "A3"})

    def spans(keys, start=3):
        out = []
        s0 = start
        for i in range(1, len(keys) + 1):
            if i == len(keys) or keys[i] != keys[i - 1]:
                out.append((s0, start + i - 1))
                s0 = start + i
        return out

    # ------------------------------------------------ Two Day Agenda (built first: other sheets point at its cells)
    ag = Sheet(
        "Two Day Agenda",
        T(f"Two day agenda · {dates_line(spec)}"),
        ["Day", "Date", "Start", "Minutes", "Block", "Kind", "Act", "Decisions", "Microsoft lead", "Owner on your side", "Function", "Status"],
        {"A": 8, "B": 13, "C": 8, "D": 9, "E": 50, "F": 17, "G": 10, "H": 12, "I": 28, "J": 22, "K": 16, "L": 13},
    )
    meta = []
    d2_first = None
    for d in W["twoDay"]["days"]:
        for b in d["blocks"]:
            date = block_date(spec, d["id"], b["t"])
            lay = b.get("layer") or ""
            if b["kind"] == "break":
                owner, func = "", ""
            elif lay == "align":
                rk = "sponsor" if b["kind"] in ("talk", "learn") else "owner"
                owner, func = first_name_for(spec, rk), ORG_TAG_FOR_ROLE[rk]
            elif lay:
                rk = ROLE_FOR_LAYER.get(lay, "owner")
                owner, func = first_name_for(spec, rk), ORG_TAG_FOR_ROLE[rk]
            elif b["kind"] == "readout" or b["t"] == "16:00":
                owner, func = first_name_for(spec, "sponsor"), "Executive"
            else:
                rk = "owner" if d["id"] == "d1" else "engineering"
                owner, func = first_name_for(spec, rk), ORG_TAG_FOR_ROLE[rk]
            decs = b.get("decisions") or []
            r = ag.add([
                d["name"],
                date or "",
                b["t"],
                b["min"],
                b["title"],
                kind_label(b),
                b.get("act") or "",
                f"{decs[0]} to {decs[-1]}" if decs else "",
                "" if b["kind"] == "break" else lead_words(b.get("lead")),
                owner,
                func,
                "" if b["kind"] == "break" else "Not started",
            ])
            meta.append((r, d["id"], b["kind"]))
            if d["id"] == "d2" and d2_first is None:
                d2_first = r
    AGL = ag.last
    ag.add([])
    r_d1 = ag.add(["", "", "", "", "Day 1 session minutes", f'=SUMIFS(D3:D{AGL},A3:A{AGL},"Day 1",F3:F{AGL},"<>Break")'])
    r_d2 = ag.add(["", "", "", "", "Day 2 session minutes", f'=SUMIFS(D3:D{AGL},A3:A{AGL},"Day 2",F3:F{AGL},"<>Break")'])
    r_h = ag.add(["", "", "", "", "Total session hours", f"=(F{r_d1}+F{r_d2})/60"])
    r_done = ag.add(["", "", "", "", "Blocks done", f'=COUNTIF(L3:L{AGL},"Done")&" of "&COUNTA(L3:L{AGL})'])
    S[ag.name] = ag

    # ------------------------------------------------ Decisions
    de = Sheet(
        "Decisions",
        T("Decisions by layer"),
        ["ID", "Layer", "Decision", "Options", "Common starting point", "Your decision", "Why", "Owner", "Status", "Evidence from the use case agent"],
        {"A": 6, "B": 20, "C": 48, "D": 44, "E": 46, "F": 46, "G": 36, "H": 18, "I": 13, "J": 44},
    )
    keys = []
    for L in W["layers"]:
        for x in L["decisions"]:
            de.add([x["id"], L["short"], x["decision"], x["options"], x["start"], "", "", "", "Open", ""])
            keys.append(L["id"])
    DEL = de.last
    de.add([])
    r_dec = de.add(["", "Decided", f'=COUNTIF(I3:I{DEL},"Decided")&" of "&COUNTA(A3:A{DEL})'])
    r_val = de.add(["", "To validate", f'=COUNTIF(I3:I{DEL},"To validate")'])
    r_open = de.add(["", "Open", f'=COUNTIF(I3:I{DEL},"Open")'])
    S[de.name] = de

    # ------------------------------------------------ Trust Profile
    tp = Sheet(
        "Trust Profile",
        T("Trust profile of the use case agent"),
        ["Answer", "What it covers", "For the use case agent", "Evidence", "Owner", "Act", "Signed off"],
        {"A": 14, "B": 48, "C": 44, "D": 40, "E": 20, "F": 10, "G": 11},
    )
    for t in W["trustProfile"]:
        tp.add([t["name"], t["covers"], "", "", "", t["act"], "No"])
    TPL = tp.last
    tp.add([])
    r_ev = tp.add(["Answers with evidence", f'=COUNTA(D3:D{TPL})&" of "&COUNTA(A3:A{TPL})'])
    r_so = tp.add(["Signed off", f'=COUNTIF(G3:G{TPL},"Yes")&" of "&COUNTA(A3:A{TPL})'])
    S[tp.name] = tp

    # ------------------------------------------------ Positioning Framework
    pf = Sheet(
        "Positioning Framework",
        T("Agent positioning framework"),
        ["Candidate", "Serves", "Does", "Data", "Door", "Context", "Tier", "Next step"],
        {"A": 34, "B": 14, "C": 13, "D": 14, "E": 22, "F": 32, "G": 20, "H": 34},
    )
    pil, cand_uc = pilots_and_candidates(spec)
    cands = [f"{u['name']} (the use case agent)" if u["name"] else "Your use case agent"] + [f"{p} (existing pilot)" for p in pil] + [f"{c} (candidate use case)" for c in cand_uc]
    PF0 = pf.last + 1
    for i in range(6):
        pf.add([cands[i] if i < len(cands) else ""])
    PFL = pf.last
    pf.add([])
    r_steps = pf.add(["Step", "What you decide"])
    for x in W["positioning"]:
        pf.add([x["step"], x["text"]])
    STL = pf.last
    pf.add([])
    r_tiers = pf.add(["Trust tier", "What the agent does", "", "Required controls"])
    for x in W["tiers"]:
        pf.add([x["tier"], x["does"], "", x["controls"]])
    TIL = pf.last
    pf.add([])
    r_note = pf.add(["Classify each candidate with the five steps, then set its tier. The tier sets the controls, the evaluation bar and who approves."])
    S[pf.name] = pf

    # ------------------------------------------------ Scorecard
    qn = [q["name"] for q in W["fiveQuestions"]]
    sc = Sheet(
        "Scorecard",
        T("Five question scorecard, before and after"),
        ["Candidate"] + [f"Before · {q}" for q in qn] + ["Before total"] + [f"After · {q}" for q in qn] + ["After total", "Change"],
        {"A": 32, **{col(i): 12 for i in range(2, 7)}, "G": 10, **{col(i): 12 for i in range(8, 13)}, "M": 10, "N": 9},
    )
    SC0 = sc.last + 1
    for i in range(5):
        r = sc.last + 1
        sc.add([
            cands[i] if i < len(cands) else "",
            "", "", "", "", "",
            f'=IF(COUNT(B{r}:F{r})<COLUMNS(B{r}:F{r}),"",SUM(B{r}:F{r}))',
            "", "", "", "", "",
            f'=IF(COUNT(H{r}:L{r})<COLUMNS(H{r}:L{r}),"",SUM(H{r}:L{r}))',
            f'=IF(OR(G{r}="",M{r}=""),"",M{r}-G{r})',
        ])
    SCL = sc.last
    avg = sc.last + 1
    sc.add(
        ["Average by question"]
        + [f'=IF(COUNT({c}{SC0}:{c}{SCL})=0,"",AVERAGE({c}{SC0}:{c}{SCL}))' for c in "BCDEF"]
        + [""]
        + [f'=IF(COUNT({c}{SC0}:{c}{SCL})=0,"",AVERAGE({c}{SC0}:{c}{SCL}))' for c in "HIJKL"]
    )
    r_lb = sc.add(["Lowest question before", f'=IF(COUNT(B{avg}:F{avg})=0,"",SUBSTITUTE(INDEX($B$2:$F$2,MATCH(MIN(B{avg}:F{avg}),B{avg}:F{avg},0)),"Before · ",""))'])
    r_la = sc.add(["Lowest question after", f'=IF(COUNT(H{avg}:L{avg})=0,"",SUBSTITUTE(INDEX($H$2:$L$2,MATCH(MIN(H{avg}:L{avg}),H{avg}:L{avg},0)),"After · ",""))'])
    sc.add([])
    r_qh = sc.add(["Question", "What it asks", "", "", "", "", "", "", "", "", "", "Where the two days answer it"])
    for q in W["fiveQuestions"]:
        sc.add([f"{q['k']} {q['name']}", q["text"], "", "", "", "", "", "", "", "", "", q["where"]])
    QL = sc.last
    r_leg = sc.add(["Scoring: 2 = we can show it; 1 = we believe it; 0 = we can't answer. Score before on Day 1 morning and after at the Blueprint readout."])
    S[sc.name] = sc

    # ------------------------------------------------ Action Plan
    apn = Sheet(
        "Action Plan",
        T("Path to production: 30, 60 and 90 days"),
        ["Window", "Milestone", "Owner", "Target date", "Status", "Notes"],
        {"A": 11, "B": 72, "C": 22, "D": 15, "E": 13, "F": 40},
    )
    AP0 = apn.last + 1
    for x in W["actionPlan"]:
        r = apn.last + 1
        apn.add([x["days"], x["milestone"], "", f"=IF('Two Day Agenda'!$B${d2_first}=\"\",\"\",'Two Day Agenda'!$B${d2_first}+A{r})", "Not started", ""])
    APL = apn.last
    apn.add([])
    r_gf = apn.add(["Governance forum", "Detail"])
    for x in W["governanceForum"]:
        apn.add([x, ""])
    GFL = apn.last
    S[apn.name] = apn

    # ------------------------------------------------ Use Case Agent (with Microsoft IQ Business Plugin & Toolbox!)
    ua = Sheet(
        "Use Case Agent",
        T(f"The use case agent: {A1}" if u["name"] else "The use case agent"),
        ["Area", "Item", "Detail", "Runs as", "Approval", "Notes"],
        {"A": 20, "B": 30, "C": 70, "D": 24, "E": 11, "F": 36},
    )
    areas = []

    def ua_add(area, item, detail="", runs="", appr="", notes=""):
        ua.add([area, item, detail, runs, appr, notes])
        areas.append(area)

    ua_add("Purpose", "Use case", u["name"])
    ua_add("Purpose", "Decision it supports", u["decision"])
    ua_add("Outcome", "Measure", u["measure"])
    ua_add("Outcome", "Baseline", u["baseline"])
    ua_add("Outcome", "Target", u["target"])
    ua_add("Users", "Who and how many", u["users"])
    ua_add("Users", "Channel", u["channel"])
    ua_add("Users", "Typical completion time", f"About {RUN_S} seconds across identity, IQ retrieval, tool calls and guardrails")
    ua_add("Success", "What success looks like", u["success"])
    ua_add("Enterprise context", "Organization IQ", f"{ORG_IQ} (Work IQ, Fabric IQ, Foundry IQ and Web IQ)", notes="Bring your Enterprise Context and make it yours")
    ua_add("Enterprise context", "Business Plugin", BP["name"], notes=f"Owner: {BP['owner']}" if BP["owner"] else "Reusable across Copilot and Foundry")
    ua_add("Enterprise context", "Shared Toolbox", TB_NAME, notes="Connect once, govern once, remove N×M rewiring")
    for x in agent_part(spec, "instructions") or [""]:
        ua_add("Instructions", "Instruction or policy", x)
    for n, does, _ in skills_list(spec) or [("", "", "")]:
        ua_add("Skills", n or "Skill", does)
    for t in tools_list(spec) or [None]:
        if t:
            ua_add("Tools", t["name"], f"{t['action']} ({t['system']})" if t["system"] else t["action"], RUNS[t["identity"]], "Yes" if t["approval"] else "No")
        else:
            ua_add("Tools", "Tool")
    for s_ in dp["sources"] or [None]:
        if s_:
            ua_add("Data", s_["platform"], s_.get("holds", ""), notes=PATHS.get(s_.get("path"), ""))
        else:
            ua_add("Data", "Source")
    ua_add("Data", "Who may see what", dp["sensitivity"])
    ua_add("Data", "Freshness", dp["freshness"])
    for m in dp["models"] or [None]:
        if m:
            ua_add("Business meaning", m["name"], f"Owner: {m['owner']}" if m.get("owner") else "", notes="Certified" if m.get("certified") else "Not certified")
        else:
            ua_add("Business meaning", "Semantic model")
    ua_add("Business meaning", "Entities", ", ".join(dp["entities"]))
    ua_add("Business meaning", "Measures", ", ".join(dp["measures"]))
    for x in agent_part(spec, "knowledge") or [""]:
        ua_add("Knowledge", "Knowledge source", x)
    for x in u["never"] or [""]:
        ua_add("Guardrails", "Never", x)
    ua_add("Guardrails", "Refuse", (spec.get("agent") or {}).get("refuse", ""))
    for x in agent_part(spec, "requests") or [""]:
        ua_add("Evaluation", "Golden request", x)
    ua_add("Evaluation", "Rubric and threshold", "", notes="Set by the business owner in Act 3")
    ua_add("Environment", "Where it runs", {"customer": "Your environment, with your data", "synthetic": "A Microsoft environment, with synthetic data modeled on yours"}.get(env, ""))
    ua_add("Workshop", "What changed in the workshop", "")
    UAL = ua.last
    S[ua.name] = ua

    # ------------------------------------------------ Intake
    intake = spec.get("intake", {}) or {}
    used = used_in_map(W)
    it = Sheet(
        "Intake",
        T("Intake answers"),
        ["Section", "#", "Question", "Answer", "Source", "Confirmed", "Used in"],
        {"A": 32, "B": 6, "C": 70, "D": 60, "E": 30, "F": 12, "G": 14},
    )
    secs = []
    G = W["logisticsSection"]
    for s_ in W["intake"] + [{"code": G["code"], "name": G["name"], "questions": W["logistics"]}]:
        for q in s_["questions"]:
            a = intake.get(q["id"]) or {}
            ans = a.get("answer", "") if a.get("share") else ""
            it.add([f"{s_['code']} · {s_['name']}", q["id"], q["q"], ans, a.get("source", "") if ans else "", "No" if ans else "", used.get(q["id"], "")])
            secs.append(s_["code"])
    ITL = it.last
    S[it.name] = it

    # ------------------------------------------------ README
    rd = Sheet("README", T("Trusted Agents Workshop · Blueprint Workbook"), ["Item", "Detail"], {"A": 36, "B": 110})
    rd.add(["Purpose", "Record the intake, every decision, the use case agent and the plan from the two days, so they become your Trusted Agents Blueprint."])
    rd.add(["Customer", NAME])
    rd.add(["The workshop", W["kit"]["kind"] + ". " + W["kit"]["tagline"]])
    rd.add(["Use case", f"{A1c}: {u['decision']}" if u["decision"] else (A1c if u["name"] else "")])
    rd.add(["Enterprise context", f"{BP['name']} ({ORG_IQ}) exposed through {TB_NAME}"])
    rd.add(["Outcome", outcome_line(spec)])
    rd.add(["Executive sponsor", ws.get("sponsor", "")])
    rd.add(["Microsoft account team", team])
    rd.add(["Workshop dates", dates_line(spec) + (f" · {ws.get('location')}" if ws.get("location") else "")])
    r_rh = rd.add(["Session hours", f"='Two Day Agenda'!F{r_h}"])
    r_rd = rd.add(["Decisions decided", f"=Decisions!C{r_dec}"])
    rd.add(["Decisions to validate", f"=Decisions!C{r_val}"])
    rd.add(["Trust profile answers with evidence", f"='Trust Profile'!B{r_ev}"])
    rd.add(["Agents placed with the framework", f"=COUNTA('Positioning Framework'!G{PF0}:G{PFL})&\" of \"&COUNTA('Positioning Framework'!A{PF0}:A{PFL})"])
    r_rl = rd.add(["Lowest question before the workshop", f"=Scorecard!B{r_lb}"])
    g0 = rd.last + 1
    for nm, txt in [
        ("Two Day Agenda", "The two days block by block: date, time, kind (Learn, See it, Decide), decisions, leads, enterprise function and status."),
        ("Intake", "The intake, sections A to G. Prefilled answers come from our conversations: please confirm or correct them."),
        ("Use Case Agent", "The design of the use case agent, organization IQ Business Plugin, shared Toolbox, tools, data, guardrails and evaluation."),
        ("Decisions", "The 33 decisions across nine layers: your decision, why, the owner, the status and live evidence from the use case agent."),
        ("Positioning Framework", "The five steps and three trust tiers, and every candidate agent placed through them."),
        ("Trust Profile", "The eight answers for the use case agent, with evidence, owner and sign off."),
        ("Scorecard", "The five questions for each candidate, scored before the workshop and again at the Blueprint readout."),
        ("Action Plan", "The path to production for 30, 60 and 90 days, and the federated governance forum."),
    ]:
        rd.add([f"Sheet: {nm}", txt])
    gl = rd.last
    rd.add(["Status values", "Decisions: Open, To validate, Decided. Blocks and milestones: Not started, In progress, Done."])
    rd.add(["Scoring", "2 = we can show it; 1 = we believe it; 0 = we can't answer"])
    rd.add(["Sharing", "Shared between your team and Microsoft. Keep personal data, credentials and confidential records out of this workbook."])
    rd.add(["Source", f"Trusted Agents Workshop (Ignite vNext), prepared for {NAME} on {dt.date.today().strftime('%d %B %Y').lstrip('0')}."])
    S[rd.name] = rd

    # ------------------------------------------------ formats
    s = "README"
    base(rd)
    border(s, f"A3:B{rd.last}")
    fmt(s, f"A3:A{rd.last}", bold=True)
    fmt(s, f"B4:B{r_rh - 1}", fillColor=INPUT)
    fmt(s, f"A{r_rh}:B{r_rl}", fillColor=ACC)
    fmt(s, f"B{r_rh}:B{r_rl}", bold=True, horizontal="left")
    fmt(s, f"B{r_rh}", numberFormat="0.0")
    fmt(s, f"A{g0}:B{gl}", fillColor=BAND)

    s = "Two Day Agenda"
    d2rows = [r for r, did, k in meta if did == "d2"]
    base(ag, bands=[(min(d2rows), max(d2rows))])
    border(s, f"A3:L{AGL}")
    fmt(s, f"A3:C{AGL}", bold=True, fontColor=HDR, horizontal="center")
    fmt(s, f"D3:D{AGL}", horizontal="center", numberFormat="0")
    fmt(s, f"F3:H{AGL}", horizontal="center")
    fmt(s, f"K3:L{AGL}", horizontal="center")
    fmt(s, f"B3:B{AGL}", numberFormat="ddd d mmm")
    for r, did, k in meta:
        if k == "break":
            fmt(s, f"A{r}:L{r}", italic=True, fontColor=MUTED)
        elif k == "decide":
            fmt(s, f"E{r}:F{r}", bold=True)
            fmt(s, f"F{r}", fillColor=SUB)
    fmt(s, f"E{r_d1}:F{r_done}", bold=True, fillColor=ACC)
    fmt(s, f"F{r_d1}:F{r_done}", horizontal="center")
    fmt(s, f"F{r_d1}:F{r_d2}", numberFormat="0")
    fmt(s, f"F{r_h}", numberFormat="0.0")
    border(s, f"E{r_d1}:F{r_done}")
    fmt(s, f"J3:J{AGL}", fillColor=INPUT)
    dv(s, f"L3:L{AGL}", STATUS3, "Status")
    cf(s, f"L3:L{AGL}", "Done", "DDF3E4", "1B5E20", True)
    cf(s, f"L3:L{AGL}", "In progress", "FFF1CC", "7A4B00")

    s = "Intake"
    base(it, bands=[sp for i, sp in enumerate(spans(secs)) if i % 2 == 1])
    border(s, f"A3:G{ITL}")
    fmt(s, f"A3:A{ITL}", bold=True, fontColor=HDR)
    fmt(s, f"B3:B{ITL}", horizontal="center", fontColor=HDR, bold=True)
    fmt(s, f"D3:D{ITL}", fillColor=INPUT)
    fmt(s, f"E3:E{ITL}", italic=True, fontColor=MUTED)
    fmt(s, f"F3:G{ITL}", horizontal="center")
    dv(s, f"F3:F{ITL}", ["Yes", "No"], "Confirmed")
    cf(s, f"F3:F{ITL}", "Yes", "DDF3E4", "1B5E20", True)

    s = "Use Case Agent"
    base(ua, bands=[sp for i, sp in enumerate(spans(areas)) if i % 2 == 1])
    border(s, f"A3:F{UAL}")
    fmt(s, f"A3:A{UAL}", bold=True, fontColor=HDR)
    fmt(s, f"B3:B{UAL}", bold=True)
    fmt(s, f"C3:C{UAL}", fillColor=INPUT)
    fmt(s, f"D3:E{UAL}", horizontal="center")
    fmt(s, f"F3:F{UAL}", italic=True, fontColor=MUTED)
    dv(s, f"D3:D{UAL}", list(RUNS.values()), "Runs as")
    dv(s, f"E3:E{UAL}", ["Yes", "No"], "Approval")
    cf(s, f"E3:E{UAL}", "Yes", "FFF1CC", "7A4B00", True)

    s = "Decisions"
    base(de, bands=[sp for i, sp in enumerate(spans(keys)) if i % 2 == 1])
    border(s, f"A3:J{DEL}")
    fmt(s, f"A3:A{DEL}", bold=True, fontColor=HDR, horizontal="center")
    fmt(s, f"B3:B{DEL}", bold=True)
    fmt(s, f"D3:E{DEL}", fontColor=MUTED)
    fmt(s, f"F3:H{DEL}", fillColor=INPUT)
    fmt(s, f"J3:J{DEL}", fillColor=INPUT)
    fmt(s, f"I3:I{DEL}", horizontal="center")
    fmt(s, f"B{r_dec}:C{r_open}", bold=True, fillColor=ACC)
    border(s, f"B{r_dec}:C{r_open}")
    fmt(s, f"C{r_val}:C{r_open}", numberFormat="0", horizontal="left")
    dv(s, f"I3:I{DEL}", DSTATUS, "Status")
    cf(s, f"I3:I{DEL}", "Decided", "DDF3E4", "1B5E20", True)
    cf(s, f"I3:I{DEL}", "To validate", "FFF1CC", "7A4B00")

    s = "Positioning Framework"
    base(pf)
    border(s, f"A{PF0}:H{PFL}")
    fmt(s, f"A{PF0}:A{PFL}", bold=True)
    fmt(s, f"B{PF0}:H{PFL}", fillColor=INPUT)
    fmt(s, f"A{r_steps}:H{r_steps}", bold=True, fillColor=SUB, fontColor=HDR)
    merge(s, f"B{r_steps}:H{r_steps}")
    for r in range(r_steps + 1, STL + 1):
        merge(s, f"B{r}:H{r}")
    border(s, f"A{r_steps}:H{STL}")
    fmt(s, f"A{r_steps + 1}:A{STL}", bold=True)
    fmt(s, f"A{r_tiers}:H{r_tiers}", bold=True, fillColor=SUB, fontColor=HDR)
    merge(s, f"B{r_tiers}:C{r_tiers}")
    merge(s, f"D{r_tiers}:H{r_tiers}")
    for r in range(r_tiers + 1, TIL + 1):
        merge(s, f"B{r}:C{r}")
        merge(s, f"D{r}:H{r}")
    border(s, f"A{r_tiers}:H{TIL}")
    fmt(s, f"A{r_tiers + 1}:A{TIL}", bold=True)
    merge(s, f"A{r_note}:H{r_note}")
    fmt(s, f"A{r_note}:H{r_note}", italic=True, fontColor=MUTED)
    Pp.append({
        "op": "set_row_heights",
        "sheet": s,
        "rows": [{"row": r, "height": 44} for r in range(r_steps + 1, STL + 1)] + [{"row": r, "height": 46} for r in range(r_tiers + 1, TIL + 1)],
    })
    dv(s, f"C{PF0}:C{PFL}", ["Informs", "Recommends", "Acts"], "Does")
    dv(s, f"E{PF0}:E{PFL}", ["Microsoft 365 Copilot", "Copilot Studio", "Microsoft Foundry"], "Door")
    dv(s, f"G{PF0}:G{PFL}", [x["tier"] for x in W["tiers"]], "Tier")

    s = "Trust Profile"
    base(tp, bands=[(r, r) for r in range(4, TPL + 1, 2)])
    border(s, f"A3:G{TPL}")
    fmt(s, f"A3:A{TPL}", bold=True, fontColor=HDR)
    fmt(s, f"C3:E{TPL}", fillColor=INPUT)
    fmt(s, f"F3:G{TPL}", horizontal="center")
    fmt(s, f"A{r_ev}:B{r_so}", bold=True, fillColor=ACC)
    border(s, f"A{r_ev}:B{r_so}")
    dv(s, f"G3:G{TPL}", ["Yes", "No"], "Signed off")
    cf(s, f"G3:G{TPL}", "Yes", "DDF3E4", "1B5E20", True)

    s = "Scorecard"
    base(sc, hdr_h=34)
    fmt(s, "B2:N2", horizontal="center")
    border(s, f"A{SC0}:N{r_la}")
    fmt(s, f"B{SC0}:F{SCL}", fillColor=INPUT, horizontal="center", numberFormat="0")
    fmt(s, f"H{SC0}:L{SCL}", fillColor=INPUT, horizontal="center", numberFormat="0")
    fmt(s, f"G{SC0}:G{SCL}", horizontal="center", bold=True, numberFormat="0")
    fmt(s, f"M{SC0}:M{SCL}", horizontal="center", bold=True, numberFormat="0")
    fmt(s, f"N{SC0}:N{SCL}", horizontal="center", numberFormat="+0;-0;0")
    fmt(s, f"A{avg}:N{r_la}", fillColor=ACC, bold=True)
    fmt(s, f"B{avg}:L{avg}", horizontal="center", numberFormat="0.0")
    merge(s, f"B{r_lb}:F{r_lb}")
    merge(s, f"B{r_la}:F{r_la}")
    fmt(s, f"A{r_qh}:N{r_qh}", bold=True, fillColor=SUB, fontColor=HDR)
    merge(s, f"B{r_qh}:K{r_qh}")
    merge(s, f"L{r_qh}:N{r_qh}")
    for r in range(r_qh + 1, QL + 1):
        merge(s, f"B{r}:K{r}")
        merge(s, f"L{r}:N{r}")
    border(s, f"A{r_qh}:N{QL}")
    fmt(s, f"A{r_qh + 1}:A{QL}", bold=True)
    merge(s, f"A{r_leg}:N{r_leg}")
    fmt(s, f"A{r_leg}:N{r_leg}", italic=True, fontColor=MUTED)
    for rg in (f"B{SC0}:F{SCL}", f"H{SC0}:L{SCL}"):
        Pp.append({
            "op": "add_data_validation",
            "sheet": s,
            "range": rg,
            "validation": {
                "validationType": "whole",
                "operator": "between",
                "formula1": "0",
                "formula2": "2",
                "allowBlank": True,
                "errorTitle": "Score",
                "errorMessage": "Score 0, 1 or 2: 2 = we can show it, 1 = we believe it, 0 = we can't answer.",
                "promptTitle": "Score 0 to 2",
                "prompt": "2 = we can show it, 1 = we believe it, 0 = we can't answer",
            },
        })
        Pp.append({
            "op": "add_conditional_format",
            "sheet": s,
            "range": rg,
            "rule": {"kind": "cellIs", "operator": "equal", "formula": "2", "style": {"fillColor": "DDF3E4", "fontColor": "1B5E20", "bold": True}},
        })
        Pp.append({
            "op": "add_conditional_format",
            "sheet": s,
            "range": rg,
            "rule": {"kind": "cellIs", "operator": "equal", "formula": "1", "style": {"fillColor": "FFF1CC", "fontColor": "7A4B00", "bold": True}},
        })

    s = "Action Plan"
    base(apn, bands=[(r, r) for r in range(AP0 + 1, APL + 1, 2)])
    border(s, f"A{AP0}:F{APL}")
    fmt(s, f"A{AP0}:A{APL}", bold=True, fontColor=HDR, horizontal="center", numberFormat='0 "days"')
    fmt(s, f"C{AP0}:C{APL}", fillColor=INPUT)
    fmt(s, f"D{AP0}:E{APL}", horizontal="center")
    fmt(s, f"D{AP0}:D{APL}", numberFormat="d mmm yyyy")
    fmt(s, f"A{r_gf}:F{r_gf}", bold=True, fillColor=SUB, fontColor=HDR)
    merge(s, f"B{r_gf}:F{r_gf}")
    for r in range(r_gf + 1, GFL + 1):
        merge(s, f"B{r}:F{r}")
    border(s, f"A{r_gf}:F{GFL}")
    fmt(s, f"A{r_gf + 1}:A{GFL}", bold=True)
    fmt(s, f"B{r_gf + 1}:F{GFL}", fillColor=INPUT)
    dv(s, f"E{AP0}:E{APL}", STATUS3, "Status")
    cf(s, f"E{AP0}:E{APL}", "Done", "DDF3E4", "1B5E20", True)
    cf(s, f"E{AP0}:E{APL}", "In progress", "FFF1CC", "7A4B00")

    for name in SHEETS:
        Pp.append({"op": "set_column_widths", "sheet": name, "columns": [{"column": c, "width": float(w)} for c, w in S[name].widths.items()]})

    # ------------------------------------------------ native .xlsx + JSON batches
    xlsx_out = None
    if xlsx_path:
        xlsx_out = render_xlsx(S, Pp, xlsx_path)

    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    seed = []
    for name in SHEETS:
        seed += [f"## {name}", "header: plain", "", "| . |", "|---|", ""]
    open(os.path.join(out_dir, "seed.md"), "w", encoding="utf-8").write("\n".join(seed))
    cwd = os.getcwd()
    data_ops, formula_ops, texts = [], [], []
    for name in SHEETS:
        grid = []
        edits = []
        for ri, r in enumerate(S[name].rows, start=1):
            g = []
            for ci, v in enumerate(r, start=1):
                if isinstance(v, str) and v.startswith("="):
                    edits.append({"row": ri, "column": ci, "value": {"type": "formula", "formula": v}})
                    g.append(None)
                elif isinstance(v, dt.date):
                    g.append(serial(v))
                else:
                    g.append(v)
                    if isinstance(v, str):
                        texts.append((f"{name}!{col(ci)}{ri}", v))
            grid.append(g)
        p = os.path.join(out_dir, "data", name.replace(" ", "-").lower() + ".json")
        json.dump(grid, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        data_ops.append({"op": "insert_tabular_data", "file": os.path.relpath(os.path.abspath(p), cwd), "sheet": name, "anchor": "A1", "header": False})
        if edits:
            formula_ops.append({"op": "set_cells", "sheet": name, "edits": edits})
    ops = data_ops + formula_ops + Pp
    batches = []
    for i in range(0, len(ops), 190):
        p = os.path.join(out_dir, f"workbook-{len(batches) + 1}.json")
        json.dump(ops[i : i + 190], open(p, "w", encoding="utf-8"), ensure_ascii=False)
        batches.append({"file": os.path.relpath(os.path.abspath(p), cwd), "ops": len(ops[i : i + 190])})
    layout = {
        "Two Day Agenda": {"blocks": f"A3:L{AGL}", "totals": f"F{r_d1}:F{r_done}", "day2FirstRow": d2_first},
        "Decisions": {"rows": f"A3:J{DEL}", "decided": f"C{r_dec}", "toValidate": f"C{r_val}", "open": f"C{r_open}"},
        "Trust Profile": {"rows": f"A3:G{TPL}", "evidence": f"B{r_ev}", "signedOff": f"B{r_so}"},
        "Positioning Framework": {"candidates": f"A{PF0}:H{PFL}", "steps": f"A{r_steps}:H{STL}", "tiers": f"A{r_tiers}:H{TIL}"},
        "Scorecard": {"candidates": f"A{SC0}:N{SCL}", "lowestBefore": f"B{r_lb}", "lowestAfter": f"B{r_la}"},
        "Action Plan": {"milestones": f"A{AP0}:F{APL}", "forum": f"A{r_gf}:F{GFL}"},
        "Use Case Agent": {"rows": f"A3:F{UAL}"},
        "Intake": {"rows": f"A3:G{ITL}"},
        "README": {"values": f"B{r_rh}:B{r_rl}"},
    }
    nblk = sum(1 for _, _, k in meta if k != "break")
    m = W["twoDay"]["minutes"]
    expect = {"Two Day Agenda": [m["d1"], m["d2"], (m["d1"] + m["d2"]) / 60, f"0 of {nblk}"], "Decisions": f"0 of {de.last - 5 - 2}"}
    warn = scan_output_texts(texts, P, "workbook", spec)
    return {
        "xlsx": xlsx_out,
        "seed": os.path.relpath(os.path.join(os.path.abspath(out_dir), "seed.md"), cwd),
        "batches": batches,
        "sheets": SHEETS,
        "layout": layout,
        "verify": {
            "Two Day Agenda": {"range": f"F{r_d1}:F{r_done}", "expect": expect["Two Day Agenda"]},
            "Decisions": {"range": f"C{r_dec}", "expect": f"0 of {DEL - 2}"},
            "README": {"range": f"B{r_rh}:B{r_rl}", "expect": "no error tokens"},
        },
        "warnings": warn,
        "apply": "Native .xlsx generated directly via openpyxl; seed.md + workbook-N.json patch batches also available for live editing",
    }

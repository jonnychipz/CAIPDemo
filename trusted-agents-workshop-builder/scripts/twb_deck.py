"""Customer workshop deck (Ignite vNext, Nov 2026):
Generates BOTH a native 12-slide 16:9 PowerPoint (.pptx) via python-pptx AND live patch batches (deck-1.json..deck-N.json).
"""
import io, json, os, shutil
from twb_lib import (
    PATHS,
    agent1,
    before_steps,
    business_plugin,
    cap1,
    data_part,
    dates_line,
    day_dates,
    env_mode,
    env_phrase,
    fmt_date,
    framing,
    half_dates,
    is_half_days,
    joined,
    landscape_tiles,
    load_assets,
    org_iq_name,
    outcome_line,
    run_seconds,
    scan_output_texts,
    see_lines,
    short_name,
    stakeholders_by_role,
    status_of,
    toolbox_name,
)

W, H = 12192000, 6858000
X0 = 600000
XR = W - 600000
CW = XR - X0
INK, PURPLE, DEEP, LAV = "1E0E4A", "5A2FC4", "3B1F8C", "CFC4FF"
CARD, CARD2, GREY, WHITE, AMBER = "F5F2FF", "ECE6FF", "57506E", "FFFFFF", "C9851B"
GA_FILL, GA_INK, PV_FILL, PV_INK = "DDF3E4", "1B5E20", "FFF1CC", "7A4B00"
TAG_COLORS = {
    "Executive": ("EAE3FF", "3B1F8C"),
    "Business": ("E0F2FE", "075985"),
    "Engineering": ("EDE9FE", "5B21B6"),
    "Data": ("DCFCE7", "166534"),
    "Security": ("FEE2E2", "991B1B"),
    "Quality & Risk": ("FEF3C7", "92400E"),
}
FONT = "Segoe UI"
SHADOW = {"color": INK, "alpha": 12}
NSLIDES = 12


def emu_line(pt):
    return int(pt * 12700 * 1.22)


def wrap_lines(text, width, pt, f=0.58):
    cpl = max(1, int((width - 182880) / (pt * 12700 * f)))
    lines = 0
    for para in str(text).split("\n"):
        words = para.split()
        cur = 0
        n = 1
        for wd in words:
            L = len(wd) + (1 if cur else 0)
            if cur + L > cpl and cur:
                n += 1
                cur = len(wd)
            else:
                cur += L
        lines += n
    return lines


def h_for(paras, width):
    return sum(wrap_lines(t, width, pt) * emu_line(pt) for t, pt in paras) + 182880


class Deck:
    def __init__(self):
        self.ops, self.pics, self.notes, self.warn = [], [], [], []

    def _fit(self, s, paras, w, h, what):
        need = sum(wrap_lines(t, w, pt) * emu_line(pt) for t, pt in paras) + 91440
        if h and need > h * 1.06:
            self.warn.append(f"fit: slide {s + 1} {what!r} needs about {need / 914400:.2f} in, box is {h / 914400:.2f} in; shorten it")

    def tb(self, s, x, y, w, text, pt, color=INK, bold=False, align="left", h=None, italic=False, spacing=None):
        hh = h or h_for([(text, pt)], w)
        if h:
            self._fit(s, [(text, pt)], w, h, text[:40])
        op = {
            "op": "add_text_box",
            "slide": s,
            "x": int(x),
            "y": int(y),
            "cx": int(w),
            "cy": int(hh),
            "text": text,
            "sizePt": pt,
            "color": color,
            "fontFamily": FONT,
            "bold": bold,
            "align": align,
        }
        if italic:
            op["italic"] = True
        if spacing:
            op["letterSpacingPt"] = spacing
        self.ops.append(op)
        return hh

    def tbp(self, s, x, y, w, paras, align="left", h=None):
        hh = h or h_for([(t, pt) for t, pt, c, b in paras], w)
        if h:
            self._fit(s, [(t, pt) for t, pt, c, b in paras], w, h, paras[0][0][:40])
        op = {
            "op": "add_text_box",
            "slide": s,
            "x": int(x),
            "y": int(y),
            "cx": int(w),
            "cy": int(hh),
            "fontFamily": FONT,
            "paragraphs": [{"text": t, "sizePt": pt, "color": c, "bold": b} for t, pt, c, b in paras],
        }
        if align != "left":
            op["align"] = align
        self.ops.append(op)
        return hh

    def rect(self, s, x, y, w, h, fill, line=None, lw=None, shadow=False, preset="rect", text=None, pt=None, color=None, bold=False, align="center"):
        op = {
            "op": "add_shape",
            "slide": s,
            "preset": preset,
            "x": int(x),
            "y": int(y),
            "cx": int(w),
            "cy": int(h),
            "fill": fill,
            "line": line or fill,
        }
        if lw:
            op["lineWidth"] = lw
        if shadow:
            op["shadow"] = SHADOW
        if text is not None:
            self._fit(s, [(text, pt)], w, h, text[:40])
            op.update({"text": text, "sizePt": pt, "color": color, "bold": bold, "fontFamily": FONT})
            if align != "center":
                op["align"] = align
        self.ops.append(op)

    def disc(self, s, cx, cy, d, label, fill=PURPLE, pt=16, color=WHITE):
        self.rect(s, cx - d / 2, cy - d / 2, d, d, fill, preset="ellipse", text=label, pt=pt, color=color, bold=True)

    def chip(self, s, x, y, w, label, status, h=270000):
        st_short = "GA" if status == "GA" else ("GA / Preview" if status.startswith("GA") else ("Frontier" if "Frontier" in status else "Preview"))
        ga = status == "GA"
        self.rect(s, x, y, w, h, GA_FILL if ga else PV_FILL, preset="roundRect", text=f"{label} · {st_short}", pt=11, color=GA_INK if ga else PV_INK, bold=True)

    def eyebrow(self, s, text):
        self.tb(s, X0, 380000, 9000000, text.upper(), 12, PURPLE, True, spacing=1.5, h=290000)

    def title(self, s, text, pt=28):
        return self.tb(s, X0, 680000, CW, text, pt, INK, True)

    def note(self, s, text):
        self.notes.append({"op": "set_notes", "slide": s, "text": text})

    def pic(self, s, path, x, y, w, h, alt, abs_path=None):
        self.pics.append({
            "op": "add_image",
            "slide": s,
            "path": path,
            "abs_path": abs_path,
            "x": int(x),
            "y": int(y),
            "cx": int(w),
            "cy": int(h),
            "fit": "cover",
            "altText": alt,
        })


def chip_w(label, status):
    st_short = "GA" if status == "GA" else ("GA / Preview" if status.startswith("GA") else ("Frontier" if "Frontier" in status else "Preview"))
    return int(len(f"{label} · {st_short}") * 11 * 12700 * 0.60) + 280000


def logo_box(logo, max_w, max_h):
    if not logo:
        return None
    from PIL import Image
    w, h = Image.open(logo["abs"]).size
    r = w / h
    bw, bh = max_w, max_w / r
    if bh > max_h:
        bh, bw = max_h, max_h * r
    return int(bw), int(bh)


def footer(D, s, n, spec, logo):
    q = 95000
    g = 18000
    y = 6430000
    for i, c in enumerate(["F25022", "7FBA00", "00A4EF", "FFB900"]):
        D.rect(s, X0 + (i % 2) * (q + g), y + (i // 2) * (q + g), q, q, c)
    D.tb(s, X0 + 2 * q + g + 60000, y - 95000, 5600000, f"Microsoft · Trusted Agents Workshop for {short_name(spec)}", 12, GREY, h=400000)
    if logo:
        bw, bh = logo_box(logo, 1500000, 280000)
        D.pic(s, logo["rel"], XR - 700000 - bw, y + 95000 - bh / 2 + 10000, bw, bh, f"{spec['customer']['name']} logo", abs_path=logo["abs"])
    D.tb(s, XR - 600000, 6335000, 600000, str(n), 12, GREY, align="right", h=400000)


# ---------------------------------------------------------------- native python-pptx renderer
def _rgb(hex_str):
    from pptx.dml.color import RGBColor
    h = (hex_str or "1E0E4A").lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _align(name):
    from pptx.enum.text import PP_ALIGN
    return {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(name or "left", PP_ALIGN.LEFT)


def _crop_cover_bytes(img_path, target_w, target_h):
    from PIL import Image
    im = Image.open(img_path)
    iw, ih = im.size
    tr = target_w / max(1, target_h)
    ir = iw / max(1, ih)
    if abs(ir - tr) > 0.02:
        if ir > tr:
            nw = int(round(ih * tr))
            left = max(0, (iw - nw) // 2)
            im = im.crop((left, 0, left + nw, ih))
        else:
            nh = int(round(iw / tr))
            top = max(0, (ih - nh) // 2)
            im = im.crop((0, top, iw, top + nh))
    buf = io.BytesIO()
    fmt = "PNG" if img_path.lower().endswith(".png") else "JPEG"
    if fmt == "JPEG" and im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    im.save(buf, format=fmt, quality=92)
    buf.seek(0)
    return buf


def render_pptx(D, out_pptx, cwd):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Emu, Pt

    prs = Presentation()
    prs.slide_width = Emu(W)
    prs.slide_height = Emu(H)
    blank = prs.slide_layouts[6]
    slides = []
    for _ in range(NSLIDES):
        sl = prs.slides.add_slide(blank)
        bg = sl.background
        bg.fill.solid()
        bg.fill.fore_color.rgb = _rgb(WHITE)
        slides.append(sl)

    # 1. Pictures first (background layer)
    for pic in D.pics:
        sl = slides[pic["slide"]]
        p = pic.get("abs_path") or (pic["path"] if os.path.isabs(pic["path"]) else os.path.join(cwd, pic["path"]))
        if not os.path.exists(p):
            continue
        stream = _crop_cover_bytes(p, pic["cx"], pic["cy"]) if pic.get("fit") == "cover" else p
        sl.shapes.add_picture(stream, Emu(pic["x"]), Emu(pic["y"]), Emu(pic["cx"]), Emu(pic["cy"]))

    preset_map = {
        "rect": MSO_SHAPE.RECTANGLE,
        "roundRect": MSO_SHAPE.ROUNDED_RECTANGLE,
        "ellipse": MSO_SHAPE.OVAL,
        "rightArrow": MSO_SHAPE.RIGHT_ARROW,
    }

    # 2. Shapes & text boxes
    for op in D.ops:
        sl = slides[op["slide"]]
        if op["op"] == "add_shape":
            shp = sl.shapes.add_shape(
                preset_map.get(op.get("preset", "rect"), MSO_SHAPE.RECTANGLE),
                Emu(op["x"]),
                Emu(op["y"]),
                Emu(op["cx"]),
                Emu(op["cy"]),
            )
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(op["fill"])
            if op.get("line") and op["line"] != op["fill"]:
                shp.line.color.rgb = _rgb(op["line"])
                if op.get("lineWidth"):
                    shp.line.width = Emu(op["lineWidth"])
            else:
                shp.line.fill.background()
            shp.shadow.inherit = False
            if op.get("text") is not None:
                tf = shp.text_frame
                tf.word_wrap = True
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf.margin_left = Emu(55000)
                tf.margin_right = Emu(55000)
                tf.margin_top = Emu(25000)
                tf.margin_bottom = Emu(25000)
                p = tf.paragraphs[0]
                p.alignment = _align(op.get("align", "center"))
                run = p.add_run()
                run.text = str(op["text"])
                run.font.name = op.get("fontFamily", FONT)
                run.font.size = Pt(op.get("sizePt", 12))
                run.font.bold = bool(op.get("bold", False))
                run.font.color.rgb = _rgb(op.get("color", INK))
        elif op["op"] == "add_text_box":
            tb = sl.shapes.add_textbox(Emu(op["x"]), Emu(op["y"]), Emu(op["cx"]), Emu(op["cy"]))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = Emu(45000)
            tf.margin_right = Emu(45000)
            tf.margin_top = Emu(20000)
            tf.margin_bottom = Emu(20000)
            if "paragraphs" in op:
                tf.vertical_anchor = MSO_ANCHOR.TOP
                for idx, pd in enumerate(op["paragraphs"]):
                    p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
                    p.alignment = _align(op.get("align", "left"))
                    p.space_after = Pt(3)
                    run = p.add_run()
                    run.text = str(pd["text"])
                    run.font.name = op.get("fontFamily", FONT)
                    run.font.size = Pt(pd.get("sizePt", 12))
                    run.font.bold = bool(pd.get("bold", False))
                    run.font.color.rgb = _rgb(pd.get("color", INK))
            else:
                tf.vertical_anchor = MSO_ANCHOR.TOP
                for idx, line in enumerate(str(op.get("text", "")).split("\n")):
                    p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
                    p.alignment = _align(op.get("align", "left"))
                    run = p.add_run()
                    run.text = line
                    run.font.name = op.get("fontFamily", FONT)
                    run.font.size = Pt(op.get("sizePt", 12))
                    run.font.bold = bool(op.get("bold", False))
                    run.font.italic = bool(op.get("italic", False))
                    run.font.color.rgb = _rgb(op.get("color", INK))

    # 3. Speaker notes
    for nt in D.notes:
        sl = slides[nt["slide"]]
        sl.notes_slide.notes_text_frame.text = nt["text"]

    os.makedirs(os.path.dirname(os.path.abspath(out_pptx)), exist_ok=True)
    prs.save(out_pptx)
    return out_pptx


def build(spec, out_dir, cwd=None, pptx_path=None):
    W_, P_ = load_assets()
    cwd = cwd or os.getcwd()
    os.makedirs(out_dir, exist_ok=True)
    rel = lambda p: os.path.relpath(os.path.abspath(p), cwd)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    img_abs = {}
    for img in ("cover-band.jpg", "closing-band.jpg"):
        dst = os.path.join(out_dir, img)
        shutil.copy(os.path.join(here, "assets", img), dst)
        img_abs[img] = os.path.abspath(dst)
    logo = None
    lp = (spec.get("customer", {}) or {}).get("logo")
    if lp:
        ap = lp if os.path.isabs(lp) else os.path.join(cwd, lp)
        ext = os.path.splitext(ap)[1].lower()
        if os.path.exists(ap) and ext in (".png", ".jpg", ".jpeg"):
            dst = os.path.join(out_dir, "customer-logo" + ext)
            shutil.copy(ap, dst)
            logo = {"abs": os.path.abspath(dst), "rel": rel(dst)}

    fr = framing(spec, P_)
    A1 = agent1(spec)
    A1c = cap1(A1)
    SH = short_name(spec)
    NAME = spec["customer"]["name"]
    ORG_IQ = org_iq_name(spec)
    TB_NAME = toolbox_name(spec)
    BP = business_plugin(spec)
    RUN_S = run_seconds(spec)
    half = is_half_days(spec)
    d1, d2 = day_dates(spec)
    hd = half_dates(spec)
    see = see_lines(spec, P_, W_)
    L = {x["id"]: x for x in W_["layers"]}
    env = env_mode(spec)
    D = Deck()
    brand = (spec.get("customer", {}).get("brandColor") or "#" + DEEP).lstrip("#")
    when = {}
    for d in W_["twoDay"]["days"]:
        for b in d["blocks"]:
            if b["kind"] == "learn" and b["layer"] and b["layer"] not in when:
                when[b["layer"]] = f"{d['name']} · {b['t']}"

    # ------------------------------------------------ 1 cover
    s = 0
    D.pic(
        s,
        rel(img_abs["cover-band.jpg"]),
        0,
        1490000,
        W,
        H - 1490000,
        "A bridge of purple planks being laid from a small agent workshop to a modern office campus",
        abs_path=img_abs["cover-band.jpg"],
    )
    x = X0
    ty = 380000
    if logo:
        bw, bh = logo_box(logo, 2600000, 440000)
        D.pic(s, logo["rel"], x, ty + (440000 - bh) / 2, bw, bh, f"{NAME} logo", abs_path=logo["abs"])
        x += bw + 220000
    else:
        ww = min(5200000, int(len(NAME) * 20 * 12700 * 0.62) + 200000)
        D.tb(s, x, ty, ww, NAME, 20, brand, True, h=440000)
        x += ww + 120000
    D.rect(s, x, ty + 40000, 12700, 360000, LAV)
    x += 200000
    q = 120000
    g = 22000
    for i, c in enumerate(["F25022", "7FBA00", "00A4EF", "FFB900"]):
        D.rect(s, x + (i % 2) * (q + g), ty + 90000 + (i // 2) * (q + g), q, q, c)
    D.tb(s, x + 2 * q + g + 80000, ty + 40000, 1800000, "Microsoft", 18, GREY, True, h=400000)
    loc = spec.get("workshop", {}).get("location")
    D.tb(s, XR - 4600000, ty + 20000, 4600000, dates_line(spec) + (f"\n{loc}" if loc else ""), 12, GREY, align="right", h=520000)
    D.tb(s, X0, 900000, 10500000, "Trusted Agents Workshop", 40, INK, True)
    D.tb(s, X0, 1640000, 9000000, W_["kit"]["taglineHalfDays"] if half else W_["kit"]["tagline"], 22, PURPLE, True)
    sub = (spec.get("deck", {}) or {}).get("subtitle") or (
        f"Define how {SH} grounds, builds, proves, governs and scales trusted agents, and see every decision live on {A1}."
    )
    hs = D.tb(s, X0, 2120000, 7600000, sub, 16, INK)
    if 2120000 + hs > 3250000:
        D.warn.append("fit: slide 1 subtitle runs into the picture; shorten deck.subtitle")
    D.note(
        s,
        f"SAY (30 seconds): Welcome, and thank you for making two days for this. This is a strategy workshop made real on one of your own use cases. "
        f"Over these two days we define how {SH} builds, grounds with {ORG_IQ}, proves, controls, optimizes and governs trusted agents, and you will see every decision "
        f"working live in {A1}, which our Solution Engineer stood up before today {env_phrase(spec)}. You leave with the Trusted Agents Blueprint: your 33 decisions, "
        f"a repeatable framework to position every future agent, and a clear path to production.\n\n"
        f"TIP: Anchor immediately on the sponsor's business outcome for {A1}" + (f" ({outcome_line(spec)})." if outcome_line(spec) else "."),
    )

    # ------------------------------------------------ 2 why we are here
    s = 1
    D.eyebrow(s, "Why we are here")
    D.title(s, "Anyone can build an agent. Trusting it with real data is the hard part.")
    goals = (spec.get("workshop", {}).get("goals") or [
        "Faster, cited decisions in the work that matters most",
        "Trusted agents people reach right where they already work",
        "Measurable value that shows up in the KPIs leaders track",
    ])[:3]
    blockers = (spec.get("workshop", {}).get("blockers") or [
        "Security review stops agents before they touch real data",
        "Teams rebuild connectors and access rules for every agent",
        "No single inventory of cloud, partner and laptop agents",
    ])[:3]
    cw2 = (CW - 250000) / 2
    cy = 1900000
    ch = 3150000
    for k, (head, items) in enumerate([(f"What {SH} wants agents to achieve", goals), ("What gets in the way today", blockers)]):
        cx = X0 + k * (cw2 + 250000)
        D.rect(s, cx, cy, cw2, ch, CARD if k == 0 else CARD2, shadow=(k == 0))
        D.tb(s, cx + 200000, cy + 160000, cw2 - 400000, head, 18, PURPLE if k == 0 else INK, True)
        yy = cy + 760000
        for it in items:
            D.rect(s, cx + 220000, yy + 110000, 90000, 90000, PURPLE if k == 0 else GREY)
            hh = D.tb(s, cx + 420000, yy, cw2 - 640000, it, 15, INK)
            yy += max(hh, 480000) + 50000
        if yy > cy + ch:
            D.warn.append("fit: slide 2 goals or blockers run past the card; shorten them")
    D.rect(
        s,
        X0,
        5230000,
        CW,
        760000,
        PURPLE,
        preset="roundRect",
        text="One platform to build, govern, optimize and operate trusted agents, wherever your data lives and wherever your agents run.",
        pt=16,
        color=WHITE,
        bold=True,
    )
    footer(D, s, 2, spec, logo)
    D.note(
        s,
        f"SAY (1:00): Here is what we heard coming into today. On the left are the outcomes {SH} wants agents to move. On the right is what stands between today and a trusted agent in production. "
        "Notice none of those blockers are about model intelligence. They are all about trust: output quality, spend, enforced controls and run time oversight. "
        f"Over the next two days we settle each one together, first for {A1}, and then as a repeatable blueprint for every agent after it.\n\n"
        "ASK: Did we capture what matters most, and is there anything you want to add before we dive in?",
    )

    # ------------------------------------------------ 3 landscape and the trust boundary
    s = 2
    D.eyebrow(s, "Your agent landscape")
    D.title(s, "Agents run in three places now. Where do you draw the trust boundary?")
    tiles = landscape_tiles(spec, P_)
    fy = 1860000
    fh = 3680000
    D.rect(s, X0, fy, CW, fh, CARD2)
    D.tbp(
        s,
        X0 + 250000,
        fy + 130000,
        CW - 500000,
        [
            ("ONE TRUST BOUNDARY ACROSS YOUR CLOUD, PARTNER PLATFORMS AND EMPLOYEE DEVICES", 12, DEEP, True),
            ("An identity, an owner, a policy boundary, evidence and one off switch for every agent, whoever built it.", 13, GREY, False),
        ],
        h=580000,
    )
    cols = 4
    tg = 180000
    tw = (CW - 500000 - (cols - 1) * tg) / cols
    th = 1240000
    rows = [tiles[:4], tiles[4:8]] if len(tiles) > 4 else [tiles]
    for r, rowt in enumerate(rows):
        off = (CW - 500000 - (len(rowt) * tw + (len(rowt) - 1) * tg)) / 2
        for i, (nm, ln, cf) in enumerate(rowt):
            tx = X0 + 250000 + off + i * (tw + tg)
            tyy = fy + 830000 + r * (th + 150000)
            D.rect(s, tx, tyy, tw, th, WHITE, shadow=True)
            paras = [(nm, 15, INK, True), (ln, 12, GREY, False)]
            if cf == "unknown":
                paras.append(("To confirm", 12, AMBER, True))
            hh = h_for([(p[0], p[1]) for p in paras], tw - 200000)
            D.tbp(s, tx + 100000, tyy + max(20000, (th - hh) / 2), tw - 200000, paras, h=min(hh, th - 40000))
    D.tb(s, X0, 5660000, CW, "Built on Microsoft Foundry. Grounded in Microsoft IQ. Governed with Agent 365. Protected by Microsoft Security.", 14, PURPLE, True)
    footer(D, s, 3, spec, logo)
    D.note(
        s,
        "SAY (1:30): Here is how we see your landscape today. Agents are no longer confined to one tool. They run in three places: your cloud apps and Foundry, "
        "your partner platforms across data, CRM, service desk and ERP, and locally on employees' laptops as coding agents. "
        "The goal is not to rip and replace what already works. The goal is drawing one enterprise trust boundary around all three places so every agent has an identity, "
        f"an owner, a boundary and one off switch.\n\nASK: What is missing from this picture, and which systems does {A1} touch first?",
    )

    # ------------------------------------------------ 4 the five questions
    s = 3
    D.eyebrow(s, "The five questions")
    D.title(s, f"Five questions decide whether {A1} ships.")
    ry = 1900000
    rh = 680000
    rg = 70000
    for i, q in enumerate(W_["fiveQuestions"]):
        y = ry + i * (rh + rg)
        D.rect(s, X0, y, CW, rh, CARD if i % 2 == 0 else WHITE, line=CARD2)
        D.disc(s, X0 + 330000, y + rh / 2, 440000, str(i + 1), pt=14)
        hn = h_for([(q["name"].upper(), 12)], 2100000)
        hq = h_for([(q["text"], 15)], 6050000)
        D.tb(s, X0 + 700000, y + (rh - hn) / 2, 2100000, q["name"].upper(), 12, PURPLE, True, spacing=1.0, h=hn)
        D.tb(s, X0 + 2850000, y + max(0, (rh - hq) / 2), 6050000, q["text"], 15, INK, h=min(hq, rh))
        D.rect(s, XR - 1950000, y + (rh - 400000) / 2, 1850000, 400000, CARD2, preset="roundRect", text=q["where"], pt=12, color=PURPLE, bold=True)
    D.tb(
        s,
        X0,
        ry + 5 * (rh + rg) + 40000,
        CW,
        f"We score {A1} and your other candidates on Day 1 morning and again at the Blueprint readout: "
        "2 = we can show it, 1 = we believe it, 0 = we can't answer.",
        12,
        GREY,
    )
    footer(D, s, 4, spec, logo)
    D.note(
        s,
        "SAY (1:30): Strip away the jargon and five practical questions decide whether an agent clears production. Does it see only what the person asking may see? "
        "Is sensitive data protected on every tool call? Can hidden instructions talk it into the wrong action? How do we prove it stays accurate over time? "
        f"And once it is live, who owns it and who can stop it? We score {A1} against these five questions this morning and score it again tomorrow afternoon with live evidence.\n\n"
        "ASK: Looking around the room, which of these five questions comes up first in your security and risk reviews?",
    )

    # ------------------------------------------------ 5 how it works
    s = 4
    D.eyebrow(s, "How the two days work" if not half else "How the four half days work")
    D.title(s, "A strategy workshop, made real on your use case.")
    env_short = {"customer": "in your environment, on your data", "synthetic": "on synthetic data modeled on yours"}.get(
        env, "on your data or on synthetic data"
    )
    steps5 = [
        ("The intake", "The use case, its outcome and success, what the agent and IQ plugin need, your data and where to build. About 30 minutes.", None),
        (
            "Your use case agent",
            f"Before Day 1 our Solution Engineer stands up {A1} with {ORG_IQ} and {TB_NAME}, {env_short}.",
            ("Hosted agents", status_of(W_, "Foundry hosted agents, managed by Microsoft")),
        ),
        ("Learn · See it · Decide", "Every act explains one layer, shows it live in your use case agent, then your team refines it and records its decision.", None),
        ("The Trusted Agents Blueprint", f"33 decisions across 9 layers, a positioning framework for every future agent, and the path to production for {A1}.", None),
    ]
    gw = 180000
    sw = (CW - 3 * gw) / 4
    sy = 1450000
    sh = 2850000
    for i, (hd_, txt, ch_) in enumerate(steps5):
        x = X0 + i * (sw + gw)
        D.rect(s, x, sy, sw, sh, CARD if i % 2 == 0 else CARD2, shadow=(i % 2 == 0))
        D.disc(s, x + 330000, sy + 360000, 420000, str(i + 1), pt=14)
        bottom = sh - (430000 if ch_ else 120000)
        D.tbp(s, x + 140000, sy + 640000, sw - 280000, [(hd_, 15, PURPLE, True), (txt, 12, INK, False)], h=bottom - 640000)
        if ch_:
            D.chip(s, x + 140000, sy + sh - 400000, sw - 280000, ch_[0], ch_[1])
        if i < 3:
            D.rect(s, x + sw + 25000, sy + sh / 2 - 90000, 130000, 180000, LAV, preset="rightArrow")
    ry = sy + sh + 140000
    rw = (CW - 2 * 150000) / 3
    rh5 = 1120000
    for i, r in enumerate(W_["rhythm"]):
        x = X0 + i * (rw + 150000)
        D.rect(s, x, ry, rw, rh5, WHITE, line=CARD2)
        D.rect(s, x, ry, 60000, rh5, PURPLE if r["step"] != "Decide" else AMBER)
        D.tbp(
            s,
            x + 160000,
            ry + 30000,
            rw - 220000,
            [(r["step"], 14, PURPLE if r["step"] != "Decide" else INK, True), (r["text"], 12, INK, False)],
            h=rh5 - 60000,
        )
    D.tb(
        s,
        X0,
        ry + rh5 + 50000,
        CW,
        f"Your use case agent is a working reference (about {RUN_S} seconds per run), not a production build, so every decision happens on something real.",
        11,
        GREY,
        h=460000,
    )
    footer(D, s, 5, spec, logo)
    D.note(
        s,
        f"SAY (1:30): Let's be clear on how these two days work. This is not a slide marathon and it is not a theory only session. Before Day 1 you share a short 30 minute intake, "
        f"and our Solution Engineer stands up a working reference of {A1} grounded in {ORG_IQ} and {TB_NAME}, {env_phrase(spec)}. "
        "Then every act follows one rhythm: Learn the architecture choices, See it working live in your use case agent, and Decide together in the room by refining the agent "
        "and locking in your organization's standard for the Blueprint.\n\n"
        "ASK: Who on your side is best placed to coordinate the intake with the business owner?",
    )

    # ------------------------------------------------ 6 the two days
    s = 5
    D.eyebrow(s, "The two days" if not half else "Four half days")
    D.title(s, "Design the approach, then govern and scale it.")
    colw = (CW - 300000) / 2
    if hd:
        subs = [
            f"{fmt_date(hd[0], False)} morning · {fmt_date(hd[1], False)} afternoon",
            f"{fmt_date(hd[2], False)} morning · {fmt_date(hd[3], False)} afternoon",
        ]
    else:
        subs = [(fmt_date(d1) if d1 else "Day 1") + " · 09:00 to 17:00", (fmt_date(d2) if d2 else "Day 2") + " · 09:00 to 16:30"]
    heads = [d["title"] for d in W_["twoDay"]["days"]]
    RH = 280000
    top = 2060000
    ends = []
    for k, key in enumerate(["d1", "d2"]):
        x = X0 + k * (colw + 300000)
        D.rect(s, x, 1400000, colw, 620000, DEEP)
        D.tbp(s, x + 120000, 1420000, colw - 240000, [(heads[k], 20, WHITE, True), (subs[k], 13, LAV, False)], h=580000)
        y = top
        for t, label, kind in W_["agendaShort"][key]:
            if kind == "decide":
                D.rect(s, x, y + 10000, colw, RH - 20000, CARD2)
            if kind in ("learn", "see"):
                D.rect(s, x, y + 50000, 50000, RH - 100000, PURPLE if kind == "learn" else AMBER)
            D.tb(s, x + 120000, y, 700000, t, 12, PURPLE, True, h=RH)
            D.tb(s, x + 820000, y, colw - 900000, label, 12, INK, bold=(kind in ("readout",)), h=RH)
            y += RH
        D.tb(s, x + 120000, y + 30000, colw - 240000, W_["agendaShort"]["breaks"][k], 12, GREY, h=280000)
        ends.append(y + 310000)
    lx = X0 + colw + 300000
    D.tb(
        s,
        lx + 120000,
        ends[1] + 60000,
        colw - 240000,
        "Purple mark: Learn and see it. Amber mark: See it in your use case agent. "
        "Shaded: Decide, where your team refines the agent and records its Blueprint decisions.",
        12,
        GREY,
        h=min(760000, 6300000 - ends[1] - 60000),
    )
    if ends[0] > 6300000:
        D.warn.append("fit: slide 6 Day 1 rows run into the footer")
    footer(D, s, 6, spec, logo)
    D.note(
        s,
        f"SAY (1:30): Here is how the two days flow. Day 1 designs the foundation: your sponsor and security team align on the outcome and watch {A1} run end to end; "
        f"then Acts 1 to 3 settle where agents run, how {ORG_IQ} and {TB_NAME} ground them without moving data, and what quality bar must pass before merge. "
        "Day 2 governs and scales: enforced controls and Agent controls, trust tiers and the positioning framework, the continuous improvement loop, and fleet governance "
        "covering cloud, partner and local laptop agents plus FinOps. At 15:15 on Day 2 your sponsor returns for the Blueprint readout.\n\n"
        "TIP: Point out the overnight loop between Day 1 and Day 2 so the room knows their feedback actually changes the agent live.",
    )

    # ------------------------------------------------ 7 act by act
    s = 6
    D.eyebrow(s, "Act by act, in your use case agent")
    D.title(s, f"Seven acts, seen live in {A1}.")
    y0 = 1380000
    rh = 580000
    rg = 8000
    nx = X0 + 490000
    nw = 2900000
    sx = nx + nw + 90000
    sw7 = 4460000
    cx7 = sx + sw7 + 90000
    cw7 = XR - cx7
    for i, a in enumerate(W_["acts"]):
        lay = L[a["layer"]]
        y = y0 + i * (rh + rg)
        D.rect(s, X0, y, CW, rh, CARD if i % 2 == 0 else WHITE, line=CARD2)
        D.disc(s, X0 + 250000, y + rh / 2, 420000, str(a["n"]), pt=14)
        nd = len(lay["decisions"])
        pn = [(a["name"], 12, INK, True), (f"{when.get(a['layer'], '')} · {nd} decisions", 10, GREY, False)]
        hn = h_for([(t, pt) for t, pt, c_, b_ in pn], nw)
        hs7 = h_for([(see[a["layer"]], 10)], sw7)
        D.tbp(s, nx, y + max(0, (rh - hn) / 2), nw, pn, h=min(hn, rh))
        D.tb(s, sx, y + max(0, (rh - hs7) / 2), sw7, see[a["layer"]], 10, INK, h=min(hs7, rh))
        chips = a["chips"]
        chh = 260000
        cg = 14000
        tot = len(chips) * chh + (len(chips) - 1) * cg
        cyy = y + (rh - tot) / 2
        for c in chips:
            D.chip(s, cx7, cyy, cw7, c["label"], status_of(W_, c["capability"]), h=chh)
            cyy += chh + cg
    if y0 + len(W_["acts"]) * (rh + rg) > 6300000:
        D.warn.append("fit: slide 7 rows run into the footer")
    footer(D, s, 7, spec, logo)
    D.note(
        s,
        f"SAY (2:00): Here is the exact seven act arc we walk through on {A1}: "
        + " ".join(
            f"Act {a['n']}, {a['name']}: {see[a['layer']]} Then your team settles {len(L[a['layer']]['decisions'])} Blueprint decisions."
            for a in W_["acts"]
        )
        + "\n\nTIP: Call out GA, Preview or Frontier clearly on every chip so technical and compliance leaders know exactly what is ready for production today.",
    )

    # ------------------------------------------------ 8 the data path & Enterprise Context
    s = 7
    Dd = fr["D"]
    dp = data_part(spec)
    D.eyebrow(s, f"Data where it lives · {ORG_IQ} and {TB_NAME}")
    th8 = D.title(s, Dd["headline"])
    top = max(1480000, 680000 + th8 + 70000)
    bot = 4220000
    lx = X0
    lw = 3650000
    if dp["sources"]:
        paras = [(f"{ORG_IQ.upper()} AND YOUR SOURCES", 11, PURPLE, True)]
        for src in dp["sources"][:3]:
            paras.append((src["platform"], 12, INK, True))
            paras.append((PATHS.get(src.get("path"), ""), 11, GREY, False))
        cert = [m["name"] for m in dp["models"] if m.get("certified")]
        if cert:
            paras.append((("Certified models: " if len(cert) > 1 else "Certified model: ") + joined(cert), 11, INK, False))
        paras.append((f"Packaged as {BP['name']} and exposed once through {TB_NAME} to remove N×M rewiring.", 11, DEEP, True))
        if env == "synthetic":
            paras.append(("In the workshop the agent reads synthetic data modeled on these sources.", 11, GREY, False))
    else:
        paras = [(Dd["deck"], 14, INK, False), (f"Packaged as {BP['name']} and exposed once through {TB_NAME}.", 12, DEEP, True)]
        if fr["pbi"] in ("standard", "some", "none"):
            paras.append((fr["B"]["deck"], 12, GREY, False))
    hl = h_for([(t, pt) for t, pt, c, b in paras], lw)
    if top + hl > bot + 80000:
        D.warn.append("fit: slide 8 sources list is too long; keep up to three sources with short platform names")
    D.tbp(s, lx, top, lw, paras, h=max(hl, 400000))
    px = X0 + 3920000
    pw = (XR - px - 2 * 220000) / 3
    ph = bot - top
    cur = (spec.get("framing", {}).get("data", {}) or {}).get("currentStep")
    for i, (t, ln) in enumerate(Dd["path"]):
        x = px + i * (pw + 220000)
        here = cur == i + 1
        D.rect(s, x, top, pw, ph, CARD if not here else WHITE, line=PURPLE if here else CARD, lw=(28575 if here else None), shadow=True)
        D.disc(s, x + 330000, top + 340000, 400000, str(i + 1), pt=14)
        D.tbp(s, x + 120000, top + 600000, pw - 240000, [(t, 15, PURPLE, True), (ln, 11, INK, False)], h=ph - 600000 - (410000 if here else 90000))
        if here:
            D.rect(s, x + (pw - 1400000) / 2, top + ph - 360000, 1400000, 280000, PURPLE, preset="roundRect", text="You are here", pt=12, color=WHITE, bold=True)
        if i < 2:
            D.rect(s, x + pw + 35000, top + ph / 2 - 85000, 150000, 170000, LAV, preset="rightArrow")
    chips8 = [(c["label"], status_of(W_, c["capability"])) for c in W_["dataChips"]]
    cyy = bot + 90000
    xx = X0
    for lab, st in chips8:
        w_ = chip_w(lab, st)
        if xx + w_ > XR:
            xx = X0
            cyy += 300000
        D.chip(s, xx, cyy, w_, lab, st, h=260000)
        xx += w_ + 100000
    by = cyy + 340000
    custom = (spec.get("deck", {}) or {}).get("dataConfirm")
    cards = custom[:3] if custom else [f"{d_['id']} {d_['decision']}" for d_ in L["data"]["decisions"] if d_["id"] in ("2.1", "2.2", "2.4")]
    D.tb(s, X0, by, CW, "WHAT WE WILL CONFIRM TOGETHER" if custom else "THE DECISIONS YOU MAKE IN ACT 2", 11, PURPLE, True, spacing=1.0, h=290000)
    qw = (CW - 2 * 200000) / 3
    qh = min(660000, 6280000 - (by + 300000))
    for i, qx in enumerate(cards):
        x = X0 + i * (qw + 200000)
        D.rect(s, x, by + 300000, qw, qh, CARD2)
        D.tb(s, x + 120000, by + 310000, qw - 240000, qx, 11, INK, h=qh - 20000)
    footer(D, s, 8, spec, logo)
    conf = (Dd["confirm"] + fr["B"]["confirm"])[:3]
    D.note(
        s,
        f"SAY (1:30): {Dd['say']} "
        + (fr["B"]["say"] + " " if fr["pbi"] != "unknown" else "")
        + f"Instead of every team wiring N×M custom connectors and guessing KPI definitions in prompts, we package Work IQ, Fabric IQ, Foundry IQ and Web IQ into {BP['name']}, "
        f"and expose your enterprise systems once through {TB_NAME}. Every agent and Copilot reuses that same governed context with zero copied extracts.\n\n"
        "ASK: " + " ".join(conf),
    )

    # ------------------------------------------------ 9 what you leave with
    s = 8
    D.eyebrow(s, "What you leave with")
    D.title(s, "You leave with the Trusted Agents Blueprint.")
    nd_all = sum(len(x["decisions"]) for x in W_["layers"])
    cards9 = [
        ("Decisions by layer", f"{nd_all} decisions across {len(W_['layers'])} layers, each with an owner, a status and live evidence from {A1}."),
        ("The positioning framework", "Five steps and three trust tiers to position every future agent: informs, recommends or acts."),
        ("Your use case agent", f"The design of {A1}, {ORG_IQ} and {TB_NAME}, plus its signed eight answer trust profile."),
        ("The path to production", "30, 60 and 90 days with named owners, the next agents, FinOps budgets and the governance forum."),
    ]
    gw = 180000
    cw9 = (CW - 3 * gw) / 4
    cy9 = 1500000
    ch9 = 2450000
    for i, (hd_, txt) in enumerate(cards9):
        x = X0 + i * (cw9 + gw)
        D.rect(s, x, cy9, cw9, ch9, CARD if i % 2 == 0 else CARD2, shadow=(i % 2 == 0))
        D.disc(s, x + 330000, cy9 + 360000, 420000, str(i + 1), pt=14)
        D.tbp(s, x + 140000, cy9 + 640000, cw9 - 280000, [(hd_, 15, PURPLE, True), (txt, 12, INK, False)], h=ch9 - 760000)
    ly = cy9 + ch9 + 200000
    D.tb(s, X0, ly, CW, f"THE {len(W_['layers'])} LAYERS OF DECISIONS", 12, PURPLE, True, spacing=1.0, h=280000)
    pg = 120000
    pw9 = (CW - 4 * pg) / 5
    ph9 = 330000
    for i, lay in enumerate(W_["layers"]):
        x = X0 + (i % 5) * (pw9 + pg)
        y = ly + 320000 + (i // 5) * (ph9 + 80000)
        D.rect(s, x, y, pw9, ph9, WHITE, line=LAV, text=lay["short"], pt=12, color=DEEP, bold=True)
    D.tb(s, X0, ly + 320000 + 2 * (ph9 + 80000) + 40000, CW, "Within two business days: the Blueprint document and workbook, with every decision, owner and date.", 11, GREY, h=330000)
    footer(D, s, 9, spec, logo)
    D.note(
        s,
        f"SAY (1:00): You do not walk out with another deck. You leave with the Trusted Agents Blueprint: {nd_all} explicit organizational decisions across {len(W_['layers'])} layers, "
        f"each backed by evidence you saw live in {A1}; a five step positioning framework with three trust tiers for every future request; "
        f"the reference architecture for {A1}, {ORG_IQ} and {TB_NAME}; and a concrete 30, 60 and 90 day path to production.\n\n"
        "TIP: We capture every decision live in the Blueprint workbook during the workshop and deliver the polished Blueprint document within two business days.",
    )

    # ------------------------------------------------ 10 who joins when (with Enterprise Function tags!)
    s = 9
    D.eyebrow(s, "Who joins when")
    D.title(s, "The right enterprise functions for each half day.")
    keys = ["D1AM", "D1PM", "D2AM", "D2PM", "R"]
    if hd:
        cols = [
            ("Day 1 AM", fmt_date(hd[0], False)),
            ("Day 1 PM", fmt_date(hd[1], False)),
            ("Day 2 AM", fmt_date(hd[2], False)),
            ("Day 2 PM", fmt_date(hd[3], False)),
            ("Readout", fmt_date(hd[3], False)),
        ]
    else:
        a_, b_ = (fmt_date(d1, False) if d1 else ""), (fmt_date(d2, False) if d2 else "")
        cols = [("Day 1 AM", a_), ("Day 1 PM", a_), ("Day 2 AM", b_), ("Day 2 PM", b_), ("Readout", b_)]
    fc = 1320000
    rc = 2800000
    nc = 1720000
    dc = (CW - fc - rc - nc) / len(cols)
    hy = 1340000
    hh0 = 580000
    D.rect(s, X0, hy, CW, hh0, DEEP)
    D.tb(s, X0 + 90000, hy + 140000, fc - 90000, "FUNCTION", 11, WHITE, True, spacing=1.0, h=300000)
    D.tb(s, X0 + fc, hy + 140000, rc, "ROLE", 11, WHITE, True, spacing=1.0, h=300000)
    D.tb(s, X0 + fc + rc, hy + 140000, nc, "WHO", 11, WHITE, True, spacing=1.0, h=300000)
    for j, (t1, t2) in enumerate(cols):
        D.tbp(
            s,
            X0 + fc + rc + nc + j * dc,
            hy + 30000,
            dc,
            [(t1, 11, WHITE, True)] + ([(t2, 10, LAV, False)] if t2 else []),
            align="center",
            h=hh0 - 50000,
        )
    byrole = stakeholders_by_role(spec)
    y = hy + hh0
    for i, a in enumerate(W_["attendees"]):
        names = ", ".join(p.get("name", "") for p in byrole.get(a["key"], [])[:2])
        otag = a.get("orgTag", "Business")
        if byrole.get(a["key"]) and byrole[a["key"]][0].get("orgTag"):
            otag = byrole[a["key"]][0]["orgTag"]
        hr = h_for([(a["role"], 10.5)], rc - 90000)
        hn = h_for([(names or " ", 10.5)], nc - 70000)
        rh10 = max(395000, hr, hn)
        D.rect(s, X0, y, CW, rh10, CARD if i % 2 == 0 else WHITE)
        tfill, tink = TAG_COLORS.get(otag, (CARD2, DEEP))
        D.rect(s, X0 + 70000, y + (rh10 - 250000) / 2, fc - 140000, 250000, tfill, preset="roundRect", text=otag, pt=9.5, color=tink, bold=True)
        D.tb(s, X0 + fc, y + (rh10 - hr) / 2, rc - 90000, a["role"], 10.5, INK, True, h=hr)
        if names:
            D.tb(s, X0 + fc + rc, y + (rh10 - hn) / 2, nc - 70000, names, 10.5, GREY, h=hn)
        for j, k in enumerate(keys):
            if k in a["halves"]:
                dd = 165000
                D.rect(s, X0 + fc + rc + nc + j * dc + (dc - dd) / 2, y + (rh10 - dd) / 2, dd, dd, PURPLE, preset="ellipse")
        y += rh10
    D.tb(
        s,
        X0,
        y + 70000,
        CW,
        "Security on Day 1 morning is the one role we never skip. The executive sponsor opens Day 1 until 10:45 and returns for the readout at 15:15 on Day 2.",
        11,
        GREY,
        h=460000,
    )
    if y + 410000 > 6320000:
        D.warn.append("fit: slide 10 rows run into the footer")
    footer(D, s, 10, spec, logo)
    D.note(
        s,
        "SAY (0:45): Real trust decisions cross six enterprise functions: Executive, Business, Engineering, Data, Security, and Quality & Risk. "
        "We respect everyone's calendar by bringing each function in for the half days where their decisions happen. "
        "The one non negotiable is Security in the room on Day 1 morning so we design with them from minute one rather than surprising them later.\n\n"
        f"ASK: Looking at the names here, who should we add, and who owns {A1} on the business side?",
    )

    # ------------------------------------------------ 11 before Day 1
    s = 10
    D.eyebrow(s, "Before Day 1")
    th11 = D.title(s, f"Four steps make the two days about {SH}.")
    steps = before_steps(spec)
    gw = 180000
    sw = (CW - 3 * gw) / 4
    sy = max(1500000, 680000 + th11 + 120000)
    sh = 4000000 - sy
    owner_lab = {"customer": f"{SH}", "microsoft": "Microsoft", "both": "Together"}
    for i, st in enumerate(steps):
        x = X0 + i * (sw + gw)
        D.rect(s, x, sy, sw, sh, CARD if i % 2 == 0 else CARD2, shadow=(i % 2 == 0))
        D.tbp(
            s,
            x + 140000,
            sy + 110000,
            sw - 280000,
            [(fmt_date(st["date"], False) if st["date"] else "To agree", 17, PURPLE, True), (st["title"], 14, INK, True), (st["line"], 11, GREY, False)],
            h=sh - 540000,
        )
        D.rect(s, x + 140000, sy + sh - 400000, sw - 280000, 290000, WHITE, line=CARD2, preset="roundRect", text=owner_lab[st["owner"]], pt=12, color=PURPLE, bold=True)
    secs = [(x["code"], x["name"]) for x in W_["intake"]] + [(W_["logisticsSection"]["code"], W_["logisticsSection"]["name"])]
    iy = sy + sh + 150000
    D.tb(s, X0, iy, CW, f"THE INTAKE: {len(secs)} SHORT SECTIONS, ABOUT 30 MINUTES", 12, PURPLE, True, spacing=1.0, h=280000)
    cw11 = (CW - 3 * 120000) / 4
    chh11 = 540000
    for i, (c, nm) in enumerate(secs):
        x = X0 + (i % 4) * (cw11 + 120000)
        y = iy + 320000 + (i // 4) * (chh11 + 70000)
        D.rect(s, x, y, cw11, chh11, CARD2)
        D.disc(s, x + 250000, y + chh11 / 2, 360000, c, pt=12)
        hn = h_for([(nm, 12)], cw11 - 560000)
        D.tb(s, x + 500000, y + max(0, (chh11 - hn) / 2), cw11 - 560000, nm, 12, INK, True, h=min(hn, chh11))
    ny = iy + 320000 + 2 * (chh11 + 70000)
    D.tb(s, X0, ny, CW, "We prefill what we know from our conversations. Please omit personal data, credentials and confidential records.", 11, GREY, h=320000)
    if ny + 320000 > 6330000:
        D.warn.append("fit: slide 11 intake tiles run into the footer")
    footer(D, s, 11, spec, logo)
    D.note(
        s,
        f"SAY (1:00): Four light steps make these two days completely tailored to {SH}. Three weeks out we send the prefilled intake and jump on a 30 minute call. "
        f"Two weeks out we confirm where to build ({env_phrase(spec)}). One week out our Solution Engineer has {A1}, {ORG_IQ} and {TB_NAME} dry run end to end, "
        "and we hold a crisp 45 minute prep call with your sponsor and platform lead.\n\n"
        "ASK: Who is the right single point of contact to coordinate the intake return?",
    )

    # ------------------------------------------------ 12 next step
    s = 11
    ih = int(W * 427 / 1680)
    D.pic(
        s,
        rel(img_abs["closing-band.jpg"]),
        0,
        H - ih,
        W,
        ih,
        "The finished bridge: agents and people crossing together from the workshop to the office campus",
        abs_path=img_abs["closing-band.jpg"],
    )
    D.eyebrow(s, "Next step")
    D.title(s, "Start with two days. Prove one agent. Then scale.")
    when2 = f"{fmt_date(d1, False)} and {fmt_date(d2, False)}" if d1 and d2 else "The two days"
    st3 = [
        ("1  ·  The two days", f"{when2}: your enterprise approach decided layer by layer, made real on {A1}."),
        ("2  ·  Prove it, two to six weeks", f"{A1c} in production with {ORG_IQ}, {TB_NAME} and the signed trust profile."),
        ("3  ·  Scale", "Every new agent placed with the positioning framework, reusing the same Toolbox and trust contract."),
    ]
    gx = 200000
    c3 = (CW - 2 * gx) / 3
    y0 = 1360000
    chh = 1660000
    for i, (h1, dtx) in enumerate(st3):
        x = X0 + i * (c3 + gx)
        D.rect(s, x, y0, c3, chh, CARD, shadow=True)
        D.tbp(s, x + 120000, y0 + 100000, c3 - 240000, [(h1, 15, PURPLE, True), (dtx, 11.5, INK, False)], h=chh - 140000)
    nxt = (spec.get("deck", {}) or {}).get("next") or (
        f"Next step: the intake back by {fmt_date(steps[1]['date'], False)}" if steps[1]["date"] else "Next step: agree the two dates and send the intake"
    )
    cta_w = min(CW, int(len(nxt) * 16 * 12700 * 0.62) + 480000)
    D.rect(s, X0, 3140000, cta_w, 480000, PURPLE, preset="roundRect", text=nxt, pt=16, color=WHITE, bold=True)
    D.note(
        s,
        f"SAY (1:00): That gives us a clear three step rhythm. First, two focused days to align every function on {A1}. "
        f"Second, two to six weeks to prove {A1} in production on {ORG_IQ} and {TB_NAME}. Third, scale every next agent on the exact same trust contract and Toolbox. "
        f"{nxt}.\n\nASK: Do these dates work for your leaders, and who should receive the calendar holds today?",
    )

    # ------------------------------------------------ native .pptx + JSON batches
    pptx_out = None
    if pptx_path:
        pptx_out = render_pptx(D, pptx_path, cwd)

    setup = [{"op": "set_slide_size", "preset": "16:9"}] + [{"op": "add_slide"} for _ in range(NSLIDES - 1)] + [{"op": "set_slide_background", "fill": WHITE}]
    files = []

    def dump(name, ops):
        p = os.path.join(out_dir, name)
        json.dump(ops, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        files.append({"file": rel(p), "ops": len(ops)})

    dump("deck-1.json", setup)
    dump("deck-2.json", [{k: v for k, v in p.items() if k != "abs_path"} for p in D.pics])
    body = D.ops + D.notes
    k = 3
    for i in range(0, len(body), 190):
        dump(f"deck-{k}.json", body[i : i + 190])
        k += 1
    texts = []
    for o in D.ops + D.notes + D.pics:
        for key in ("text", "altText"):
            if o.get(key):
                texts.append((f"slide {o['slide'] + 1}", o[key]))
        for p in o.get("paragraphs", []):
            texts.append((f"slide {o['slide'] + 1}", p["text"]))
    warn = D.warn + scan_output_texts(texts, P_, "deck", spec)
    check = {
        "slides": NSLIDES,
        "pptx": pptx_out,
        "batches": files,
        "warnings": warn,
        "logo": bool(logo),
        "apply": "Native .pptx generated directly via python-pptx; deck-N.json patch batches also available for live editing",
    }
    json.dump(check, open(os.path.join(out_dir, "deck-check.json"), "w", encoding="utf-8"), indent=1)
    return check

#!/usr/bin/env python3
"""PowerPoint for a curated walkthrough, in storyboard order.

Master framing slides come across as native, editable PowerPoint shapes (with their click builds) through the
same TAPPTX exporter the Master deck viewer uses, run headless in Chromium. Every interactive UI scene comes
across as a crisp full-bleed 2x screenshot at its final build. Every slide carries speaker notes: the talk
track, the key points and the room question.

    python tacw_pptx.py <slug>-curated-walkthrough.html [--storyboard storyboard.json] [--run biz]
        [--out <slug>-curated-walkthrough.pptx] [--no-headless]

Without Playwright (or with --no-headless) a reduced python-pptx deck is written instead: one slide per
storyboard item with its title, why it is there and the same speaker notes.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import base64
import json
import os
import re
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SETTLE_JS = "() => { for (const a of document.getAnimations()) { try { const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : null; if (t && t.iterations !== Infinity) a.finish(); } catch (e) {} } return true; }"
SECTION_NAME = {"opening": "Opening", "act1": "Act 1 \u00b7 Build your way", "act2": "Act 2 \u00b7 Data where it lives", "act3": "Act 3 \u00b7 Proven quality",
                "act4": "Act 4 \u00b7 Enforced controls", "act5": "Act 5 \u00b7 Trust profile", "act6": "Act 6 \u00b7 Optimize loop", "act7": "Act 7 \u00b7 Run-time governance",
                "close": "Close and next steps"}
SLOW = {"build3d", "iq", "runtime", "journey", "landscape", "retrieval", "optimizer"}


def asset(name):
    for d in [os.environ.get("TACW_ASSETS") or "", os.path.join(HERE, "..", "assets")]:
        p = os.path.join(d, name)
        if d and os.path.exists(p):
            return p
    sys.exit(f"assets/{name} is missing (or set TACW_ASSETS)")


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def block(html, sid):
    m = re.search(r'<script id="%s" type="[^"]+">(.*?)</script>' % re.escape(sid), html, re.S)
    return m.group(1) if m else ""


def clean_say(s, ui):
    s = str(s or "")
    s = s.replace("<\\/", "</")
    if ui:
        s = re.sub(r"\[Click \d+\]\s*", "", s)
    return re.sub(r"[ \t]+", " ", s).strip()


def plan(html, sb_path, run):
    spec = json.loads(block(html, "ta-spec").replace("<\\/", "</"))
    wt = spec.get("walkthrough") or {}
    by = {s.get("id"): s for s in wt.get("scenes") or [] if isinstance(s, dict)}
    ids = []
    if sb_path and os.path.exists(sb_path):
        ids = [it.get("id") for it in jload(sb_path).get("items") or [] if it.get("id") in by]
    if not ids:
        ids = [i for i in (wt.get("runs") or {}).get(run) or [] if i in by]
    if not ids:
        sys.exit("nothing to export: no storyboard items or run '%s' in this walkthrough" % run)
    items = []
    for i in ids:
        sc = by[i]
        ui = sc.get("preset") != "master"
        p = ((sc.get("p") or {}).get("biz") or {}) if isinstance(sc.get("p"), dict) else {}
        kp = [str(x) for x in (p.get("kp") or sc.get("kp") or []) if str(x).strip()]
        dq = [str(x) for x in (p.get("dq") or sc.get("dq") or []) if str(x).strip()]
        say = clean_say(p.get("say") or sc.get("say") or sc.get("caption") or "", ui)
        if ui:
            say = ("Interactive scene: click through it live in the HTML walkthrough.\n\n" + say).strip()
        for q in sc.get("ifAsked") or []:
            if isinstance(q, dict) and q.get("q") and q.get("a"):
                say += "\n\nIF THEY ASK: " + str(q["q"]) + "\n" + str(q["a"])
        items.append({"id": i, "ui": ui, "preset": sc.get("preset"), "slide": sc.get("slide"), "title": str(sc.get("title") or ""), "section": sc.get("section") or "",
                      "n": say, "kp": kp, "dq": dq, "focus": bool(sc.get("focus")), "why": str(sc.get("why") or "")})
    return spec, items


def shots(page, items):
    page.add_style_tag(content="#hud,#toast,#rail{display:none!important}")
    out = {}
    for it in items:
        if not it["ui"]:
            continue
        page.evaluate("(i) => window.__ta.go(i)", it["id"])
        page.wait_for_timeout(150)
        page.evaluate(SETTLE_JS)
        for _ in range(40):
            st = page.evaluate("() => window.__ta.state()")
            if st["scene"] != it["id"] or st["build"] >= st["builds"]:
                break
            page.evaluate("() => window.__ta.next()")
            page.wait_for_timeout(90)
            page.evaluate(SETTLE_JS)
        page.wait_for_timeout(1500 if it["preset"] in SLOW else 450)
        page.evaluate(SETTLE_JS)
        r = page.evaluate("() => { const r = document.getElementById('stage').getBoundingClientRect(); return { x: r.left, y: r.top, width: r.width, height: r.height }; }")
        png = page.screenshot(type="png", clip=r, timeout=60000)
        out[it["id"]] = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
    return out


def mini_doc(html, items, pics):
    media = jload(asset("media-pack.json"))
    msm = json.loads(block(html, "ta-ms-media") or "{}")
    media = dict(media, **msm)
    run = json.loads(block(html, "ta-ms-run") or "{}")
    lib_b64 = block(html, "ta-ms-lib").strip()
    if lib_b64:
        try:
            run = dict(json.loads(zlib.decompress(base64.b64decode(lib_b64)).decode("utf-8")), **run)
        except Exception:
            pass
    msmeta = json.loads(block(html, "ta-ms-meta") or "{}")
    mp = jload(asset("meta-pack.json"))
    S0 = json.loads(zlib.decompress(base64.b64decode(mp["meta"])).decode("utf-8")).get("s") or []
    tok = re.compile(r"__M(\d+)__")
    secs, S = [], []
    for k, it in enumerate(items):
        if it["ui"]:
            u = pics.get(it["id"])
            if not u:
                continue
            secs.append('<section class="slide" data-i="%d"><div class="s pi" data-id="ui%d" aria-label="%s" style="left:0px;top:0px;width:1280px;height:720px;background-image:url(%s)"></div></section>'
                        % (k, k, it["title"].replace('"', "&quot;"), u))
            s = {"st": [], "h": []}
        else:
            n = str(it["slide"])
            h = run.get(n)
            if not h:
                continue
            h = tok.sub(lambda m: media.get("m" + m.group(1), ""), h)
            h = re.sub(r'(<section\b[^>]*?)\bdata-i="\d+"', r'\1data-i="%d"' % k, h, count=1)
            secs.append(h)
            s = dict(S0[int(n)]) if int(n) < len(S0) and isinstance(S0[int(n)], dict) else {}
            if n in msmeta:
                s["st"], s["h"] = msmeta[n].get("st") or [], msmeta[n].get("h") or []
        s.update({"no": len(S) + 1, "t": it["title"], "sec": SECTION_NAME.get(it["section"], "Walkthrough"), "n": it["n"], "kp": it["kp"], "dq": it["dq"], "int": 0, "hid": 0})
        S.append(s)
    doc = ('<!doctype html><html><head></head><body><div id="stage">' + "".join(secs) + '</div><script id="meta" type="application/json">' +
           json.dumps({"s": S}, ensure_ascii=False).replace("</", "<\\/") + "</script></body></html>")
    return doc, len(S)


def headless(html_path, items, out_path, customer):
    from playwright.sync_api import sync_playwright
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    st = jload(asset("master-styles-and-pptx.json"))
    media = jload(asset("media-pack.json"))
    tok = re.compile(r"__M(\d+)__")
    css = st["slideCss"] + "\n" + tok.sub(lambda m: media.get("m" + m.group(1), ""), st["imgCss"]) + "\n" + st.get("tpCss", "") + "\n[data-pg]{display:none!important}"
    # the screenshots never need the recorded narration: a copy without it loads several times faster (deleted afterwards)
    lite = os.path.join(os.path.dirname(os.path.abspath(out_path)), "." + os.path.basename(out_path) + ".src.html")
    with open(lite, "w", encoding="utf-8", newline="\n") as f:
        f.write(CLIPS_RE.sub("", html))
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(args=["--mute-audio"])
            pg = br.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
            pg.goto("file:///" + lite.replace("\\", "/"), timeout=180000)
            pg.wait_for_function("() => Boolean(window.__ta && window.__ta.state)", timeout=60000)
            pg.wait_for_timeout(800)
            pics = shots(pg, items)
            pg.close()
            res = build_deck(br, html, items, pics, st, css, out_path, customer)
            br.close()
    finally:
        try:
            os.remove(lite)
        except OSError:
            pass
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(res["b64"]))
    return res["slides"], res["n"]


CLIPS_RE = re.compile(r'\n?<script type="application/json" id="ta-voice-clips(?:-[a-z0-9]+)?">.*?</script>', re.S)


def build_deck(br, html, items, pics, st, css, out_path, customer):
    """The deck from the storyboard order: Master slides native through the Master deck's TAPPTX exporter, UI scenes as pictures."""
    doc, n = mini_doc(html, items, pics)
    host = br.new_page()
    boot = ("<!doctype html><html><head><meta charset='utf-8'><style>" + css.replace("</style", "<\\/style") + "</style></head><body>" +
            "<script>" + st.get("sc3Js", "").replace("</script", "<\\/script") + "</script>" +
            "<script>window.TA={_:{M:{customer:false,export:true},SC3:typeof SC3!=='undefined'?SC3:null}};</script>" +
            "<script>" + st["pptxJs"].replace("</script", "<\\/script") + "</script></body></html>")
    host.set_content(boot)
    host.wait_for_function("() => Boolean(window.TAPPTX && window.TAPPTX.ok)", timeout=20000)
    res = host.evaluate("""async ([doc, name, cust]) => {
        const r = await window.TAPPTX.build({ html: doc, name }, { notes: true, customer: cust });
        const u = new Uint8Array(await r.blob.arrayBuffer()); let s = '';
        for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
        return { b64: btoa(s), slides: r.slides };
    }""", [doc, os.path.basename(out_path).replace(".pptx", ".html"), customer])
    res["n"] = n
    return res


def fallback(items, out_path, customer):
    from pptx import Presentation
    from pptx.util import Emu, Pt
    from pptx.dml.color import RGBColor
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    blank = prs.slide_layouts[6]
    for it in items:
        s = prs.slides.add_slide(blank)
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = RGBColor(0xF7, 0xF5, 0xFC)
        tb = s.shapes.add_textbox(Emu(600000), Emu(520000), Emu(11000000), Emu(500000)).text_frame
        tb.text = SECTION_NAME.get(it["section"], "Walkthrough").upper() + ("  \u00b7  FOCUS" if it["focus"] else "")
        tb.paragraphs[0].runs[0].font.size, tb.paragraphs[0].runs[0].font.bold = Pt(14), True
        tb.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x5A, 0x2F, 0xC4)
        tt = s.shapes.add_textbox(Emu(600000), Emu(1050000), Emu(11000000), Emu(1600000)).text_frame
        tt.word_wrap = True
        tt.text = it["title"]
        tt.paragraphs[0].runs[0].font.size, tt.paragraphs[0].runs[0].font.bold = Pt(34), True
        tt.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x1E, 0x0E, 0x4A)
        bx = s.shapes.add_textbox(Emu(600000), Emu(2900000), Emu(11000000), Emu(3200000)).text_frame
        bx.word_wrap = True
        pts = it["kp"] or ([it["why"]] if it["why"] else [])
        for j, x in enumerate(pts[:5]):
            para = bx.paragraphs[0] if j == 0 else bx.add_paragraph()
            para.text = "\u2022 " + x
            para.runs[0].font.size = Pt(20)
        notes = it["n"]
        if it["kp"]:
            notes += "\n\nKEY POINTS\n" + "\n".join("\u2022 " + x for x in it["kp"])
        if it["dq"]:
            notes += "\n\nDISCOVERY QUESTIONS\n" + "\n".join("\u2022 " + x for x in it["dq"])
        s.notes_slide.notes_text_frame.text = notes or it["title"]
    prs.save(out_path)
    return len(items), len(items)


def verify(out_path, expect):
    from pptx import Presentation
    prs = Presentation(out_path)
    rep = {"slides": len(prs.slides), "expected": expect, "withNotes": 0, "nativeShapeSlides": 0, "pictureSlides": 0}
    for s in prs.slides:
        if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
            rep["withNotes"] += 1
        kinds = [sh.shape_type for sh in s.shapes]
        if len(kinds) == 1 and str(kinds[0]).startswith("PICTURE"):
            rep["pictureSlides"] += 1
        elif len(kinds) > 1:
            rep["nativeShapeSlides"] += 1
    rep["ok"] = rep["slides"] == expect and rep["withNotes"] == expect
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("html")
    ap.add_argument("--storyboard")
    ap.add_argument("--run", default="biz")
    ap.add_argument("--out")
    ap.add_argument("--no-headless", action="store_true")
    ap.add_argument("--spec", help="the spec the page was rendered from (default: spec.json beside it): adds the vendor policy and the use case to the scan")
    a = ap.parse_args()
    src = os.path.abspath(a.html)
    with open(src, encoding="utf-8") as f:
        html = f.read()
    sb = a.storyboard or os.path.join(os.path.dirname(src), "storyboard.json")
    spec, items = plan(html, sb, a.run)
    slug = (spec.get("meta") or {}).get("slug") or "walkthrough"
    out = os.path.abspath(a.out or os.path.join(os.path.dirname(src), slug + "-curated-walkthrough.pptx"))
    customer = (spec.get("meta") or {}).get("customer") or ""
    mode = "headless TAPPTX"
    if a.no_headless:
        made, n = fallback(items, out, customer)
        mode = "python-pptx fallback"
    else:
        try:
            made, n = headless(src, items, out, customer)
        except Exception as e:
            print("headless export unavailable (%s); writing the python-pptx fallback" % str(e)[:200], file=sys.stderr)
            made, n = fallback(items, out, customer)
            mode = "python-pptx fallback"
    rep = verify(out, len(items))
    rep.update({"pptx": out, "mode": mode, "bytes": os.path.getsize(out), "storyboardItems": len(items)})
    # the same rules as the pages, on every slide's text, table, alt text and notes: internal-only capabilities, Contoso on another
    # account, vendors kept out and the story the approved use case replaced. Any hit fails the export, with the slide number.
    try:
        sys.path.insert(0, HERE)
        import tacw_check as C
        terms, off, _ = C.load_policy(html, a.spec or os.path.join(os.path.dirname(src), "spec.json"))
        rep["leaks"] = C.scan_pptx(out, terms, off)
    except Exception as e:
        rep["leaks"] = ["the PowerPoint text scan could not run (%s): run tacw_check.py with --pptx" % str(e)[:160]]
    if rep["leaks"]:
        rep["ok"] = False
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()

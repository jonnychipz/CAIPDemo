#!/usr/bin/env python3
"""Smoke and safety check for a rendered curated walkthrough.

Opens the presenter guide (and the customer edition) in headless Chromium, walks every scene of the chosen
runs through every click build at each viewport, and reports console or page errors, empty stages, text
outside the frame, clipped text, overlapping text and unrealistic run durations. It then exercises the
presenter view, Organize Run (reorder and apply), the Toolbox Before/After autoplay and, in the customer
edition, the built-in Microsoft Learn drawer. In both editions it opens the voice-over bar (muted) and checks the
narration script (v2: Ava and Andrew), the recorded narrators and their sentence timings, the Voice button, the narrator switch
and that the bar sits under the stage; in the presenter guide it checks that the speaker coach is mounted in the presenter view
and fits it. It scans the customer edition and the narration of both editions (Export for customer copies it) for internal
wording; every narrator's recorded audio and embedded images are skipped, since base64 can spell anything.
With the spec beside the page (or --spec) it applies the renderer's own rules everywhere a person can read: internal-only
capabilities, Contoso on a named account, vendors excluded or not in play, and the industry story the approved use case replaced,
in every embedded Master slide (the run's and the compressed Organize Run library), on screen, in the narration and in the
PowerPoint (--pptx, default beside the page: slide text, tables, alt text and notes), each reported with its slide or scene.
The first viewport walks every scene; --full walks them at every viewport.

    python tacw_check.py <slug>-curated-walkthrough.html [--customer <slug>-curated-walkthrough-customer.html]
        [--viewports 1600x900,1280x720] [--runs biz,tech] [--shots DIR] [--out report.json] [--spec spec.json] [--pptx deck.pptx] [--full]

Exit code 0 when no issues are found. Needs Playwright with Chromium (preinstalled); no network.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import base64
import glob
import html as htmlmod
import json
import os
import re
import zipfile
import zlib

CUSTOMER_FORBIDDEN = [r"Microsoft Confidential", r"talk track", r"\bcompete\b", r"\bcommercials?\b", r"Go Big", r"AI Flex", r"\bMSX\b",
                      r"Propensity", r"\bSurround\b"]

MEASURE_JS = r"""
(master) => {
  const stage = document.getElementById('stage');
  if (!stage) return { err: 'no #stage' };
  const sr = stage.getBoundingClientRect();
  const out = { w: Math.round(sr.width), h: Math.round(sr.height), outside: [], clipped: [], overlap: [], dur: [] };
  if (sr.width < 50 || sr.height < 50) return out;
  const vis = (e) => (e.checkVisibility ? e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) : true);
  // the part of an element actually on screen, after every clipping box between it and the stage
  const shown = (e) => {
    const r = e.getBoundingClientRect();
    let L = r.left, T = r.top, R = r.right, B = r.bottom, hard = false, p = e.parentElement;
    while (p && p !== stage) {
      const pc = getComputedStyle(p);
      if (pc.overflowX !== 'visible' || pc.overflowY !== 'visible') {
        const pr = p.getBoundingClientRect();
        const nl = Math.max(L, pr.left), nt = Math.max(T, pr.top), nr = Math.min(R, pr.right), nb = Math.min(B, pr.bottom);
        if (nl >= nr - 1 || nt >= nb - 1) return null;
        const vcut = (nt > T + 3 || nb < B - 3) && (nb - nt) < 0.8 * (B - T);
        if (vcut && !/auto|scroll/.test(pc.overflowY) && pc.textOverflow !== 'ellipsis' && !/-webkit-box/.test(pc.display)) hard = true;
        L = nl; T = nt; R = nr; B = nb;
      }
      p = p.parentElement;
    }
    return { L, T, R, B, hard };
  };
  const leaves = [];
  for (const e of stage.querySelectorAll('*')) {
    if (e.closest('[data-noqa],.ms-miss,.thb')) continue;
    let txt = '';
    for (const n of e.childNodes) if (n.nodeType === 3) txt += n.nodeValue;
    txt = txt.replace(/\s+/g, ' ').trim();
    if (!txt || !vis(e)) continue;
    if (parseFloat(getComputedStyle(e).opacity) < 0.05) continue;
    const s = shown(e);
    if (!s || s.R - s.L < 2 || s.B - s.T < 2) continue;
    leaves.push({ e, s, txt });
  }
  const lab = (x) => (x.e.tagName.toLowerCase() + (x.e.className && typeof x.e.className === 'string' ? '.' + x.e.className.split(' ')[0] : '') + ' "' + x.txt.slice(0, 40) + '"');
  for (const x of leaves) {
    const m = x.txt.match(/Done in (\d+) seconds/);
    if (m) out.dur.push(+m[1]);
    if (master) continue;
    const s = x.s;
    if (s.L < sr.left - 2 || s.R > sr.right + 2 || s.T < sr.top - 2 || s.B > sr.bottom + 2) { out.outside.push(lab(x)); continue; }
    if (s.hard) out.clipped.push(lab(x));
  }
  if (!master) {
    // glyph boxes of each text run (not element boxes), clipped to what is on screen
    const G = [];
    for (const x of leaves) {
      for (const n of x.e.childNodes) {
        if (n.nodeType !== 3 || !n.nodeValue.trim()) continue;
        const rg = document.createRange(); rg.selectNodeContents(n);
        for (const r of rg.getClientRects()) {
          const L = Math.max(r.left, x.s.L), T = Math.max(r.top, x.s.T), R = Math.min(r.right, x.s.R), B = Math.min(r.bottom, x.s.B);
          if (R - L > 2 && B - T > 2) G.push({ x, L, T, R, B });
        }
      }
    }
    const opaque = (n) => { const c = getComputedStyle(n); const m = c.backgroundColor.match(/rgba?\(([^)]+)\)/); const al = m ? (m[1].split(',')[3] !== undefined ? parseFloat(m[1].split(',')[3]) : 1) : 0; return al > 0.85 || c.backgroundImage !== 'none'; };
    const covered = (a, b, px, py) => {
      const st = document.elementsFromPoint(px, py), ia = st.indexOf(a), ib = st.indexOf(b);
      if (ia < 0 || ib < 0) return false;
      const hi = Math.min(ia, ib), lo = Math.max(ia, ib), low = st[lo];
      for (let k = hi; k < lo; k++) if (!st[k].contains(low) && opaque(st[k])) return true;
      return false;
    };
    const seen = new Set();
    for (let i = 0; i < G.length && out.overlap.length < 8; i++) {
      for (let j = i + 1; j < G.length; j++) {
        const a = G[i], b = G[j];
        if (a.x === b.x) continue;
        const ix = Math.min(a.R, b.R) - Math.max(a.L, b.L), iy = Math.min(a.B, b.B) - Math.max(a.T, b.T);
        if (ix <= 2 || iy <= 3) continue;
        const small = Math.min((a.R - a.L) * (a.B - a.T), (b.R - b.L) * (b.B - b.T));
        if (small < 30 || ix * iy < 0.25 * small) continue;
        if (covered(a.x.e, b.x.e, (Math.max(a.L, b.L) + Math.min(a.R, b.R)) / 2, (Math.max(a.T, b.T) + Math.min(a.B, b.B)) / 2)) continue;
        const k = lab(a.x) + ' x ' + lab(b.x);
        if (!seen.has(k)) { seen.add(k); out.overlap.push(k); }
        break;
      }
    }
  }
  // what a person can read on the stage: the visible text plus the alt, title and aria-label of what is shown
  out.text = leaves.map((x) => x.txt).join('\n') + '\n' + [...stage.querySelectorAll('[alt],[title],[aria-label]')].filter((e) => vis(e) && e.getBoundingClientRect().width > 2)
    .map((e) => [e.getAttribute('alt'), e.getAttribute('title'), e.getAttribute('aria-label')].filter(Boolean).join(' ')).join('\n');
  return out;
}
"""

SETTLE_JS = r"""
() => { for (const a of document.getAnimations()) { try { const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : null; if (t && t.iterations !== Infinity) a.finish(); } catch (e) {} } return true; }
"""


def settle(pg, ms=160):
    pg.evaluate(SETTLE_JS)
    pg.wait_for_timeout(ms)
    pg.evaluate(SETTLE_JS)


VOICE_SCRIPT_RE = re.compile(r'<script type="application/json" id="ta-voice-script">(.*?)</script>', re.S)
# every recording block: v1 (id="ta-voice-clips") and v2, one per narrator (id="ta-voice-clips-ava", "-andrew")
VOICE_CLIPS_RE = re.compile(r'\n?<script type="application/json" id="ta-voice-clips(?:-[a-z0-9]+)?">.*?</script>', re.S)
VOICE_BLOCK_RE = re.compile(r'<script type="application/json" id="ta-voice-clips(?:-([a-z0-9]+))?">(.*?)</script>', re.S)
DATA_URI_RE = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+")
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tacw_voice as _V  # the shared recorder: the same pattern the renderer and the 3D experience use
    VOICE_CLIPS_RE = getattr(_V, "CLIPS_BLOCK_RE", VOICE_CLIPS_RE)
except Exception:
    _V = None


def _render_mod():
    """The renderer's own rules (what a run keeps out: internal-only capabilities, Contoso on another account, vendors not in play)."""
    try:
        argv, sys.argv = sys.argv, sys.argv[:1]
        import tacw_render as R
        return R
    except Exception:
        return None
    finally:
        sys.argv = argv


def page_spec(html):
    m = re.search(r'<script id="ta-spec"[^>]*>(.*?)</script>', html, re.S)
    try:
        return json.loads(m.group(1).replace("<\\/", "</")) if m else {}
    except ValueError:
        return {}


def load_policy(html, spec_path):
    """[(label, regex)] this run may never show, and the industry story the approved use case replaced (meta.useCase.offTopic). The
    spec beside the page adds the vendor policy and the use case; without it the page's own customer name still decides Contoso."""
    spec = {}
    if spec_path and os.path.isfile(spec_path):
        with open(spec_path, encoding="utf-8-sig") as f:
            spec = json.load(f)
    meta = dict(page_spec(html).get("meta") or {})
    meta.update({k: v for k, v in (spec.get("meta") or {}).items() if k in ("customer", "customerShort")})
    R = _render_mod()
    base = {"meta": meta, "curation": spec.get("curation") or {}}
    if R and hasattr(R, "leak_terms"):
        terms = R.leak_terms(base)
    else:
        terms = [("internal-only capability", re.compile(r"\b(?:Perception|PERCEPTION)\b"))]
        if not str(meta.get("customer") or "").lower().startswith("contoso"):
            terms.append(("Contoso on another account", re.compile(r"\bContoso\b")))
    off = [str(w) for w in ((spec.get("meta") or {}).get("useCase") or {}).get("offTopic") or []]
    return terms, off, R


def term_hits(text, terms, off, where, skip_internal_wording=False):
    hits = []
    for label, rx in terms:
        if skip_internal_wording and label == "internal wording":
            continue
        m = rx.search(text)
        if m:
            hits.append("%s: %s '%s' near ...%s..." % (where, label, m.group(0), text[max(0, m.start() - 50):m.end() + 40].replace("\n", " ")))
    for w in off:
        m = re.search(r"\b" + re.escape(w) + r"s?\b", text, re.I)
        if m:
            hits.append("%s: the approved use case was replaced by another story ('%s' near ...%s...)" % (where, m.group(0), text[max(0, m.start() - 50):m.end() + 40].replace("\n", " ")))
            break
    return hits


def master_slides(html):
    """Every Master slide a page embeds: the run's (JSON) and the Organize Run library's (compressed), as {(where, slide): html}."""
    out = {}
    m = re.search(r'<script id="ta-ms-run" type="application/json">(.*?)</script>', html, re.S)
    if m:
        for k, v in json.loads(m.group(1).replace("<\\/", "</")).items():
            out[("run", k)] = v
    m = re.search(r'<script id="ta-ms-lib" type="text/plain">([^<]*)</script>', html)
    if m and m.group(1).strip():
        for k, v in json.loads(zlib.decompress(base64.b64decode(m.group(1))).decode("utf-8")).items():
            out[("library", k)] = v
    return out


def readable(h):
    attrs = " ".join(x.group(2) for x in re.finditer(r'\b(aria-label|title|alt)="([^"]*)"', h))
    return htmlmod.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h) + " " + attrs))


def scan_masters(html, who, terms, off):
    """The Master slides as embedded, read the way a person reads them (text, alt, title, aria-label; entities decoded)."""
    hits = []
    for (where, n), h in sorted(master_slides(html).items(), key=lambda x: int(x[0][1])):
        hits += term_hits(readable(h), terms, [], "%s Master slide %d (%s)" % (who, int(n) + 1, where))
    return hits


def pptx_text(path):
    """Every text run, table cell and alt text of each slide and its notes, straight from the PowerPoint XML."""
    out = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            m = re.match(r"ppt/(slides/slide|notesSlides/notesSlide)(\d+)\.xml$", n)
            if not m:
                continue
            x = z.read(n).decode("utf-8", "replace")
            txt = "\n".join(re.findall(r"<a:t>([^<]*)</a:t>", x)) + "\n" + " ".join(re.findall(r'\b(?:descr|title)="([^"]*)"', x))
            out.append(("slide" if m.group(1).startswith("slides") else "notes", int(m.group(2)), htmlmod.unescape(txt)))
    return sorted(out, key=lambda x: (x[1], x[0]))


def scan_pptx(path, terms, off):
    """The PowerPoint: what each slide shows (every rule) and its speaker notes (no internal-only capability, no other company, no
    vendor kept out). Reported with the slide number."""
    hits = []
    for kind, n, txt in pptx_text(path):
        if kind == "slide":
            hits += term_hits(txt, terms, off, "PowerPoint slide %d" % n)
        else:
            hits += term_hits(txt, terms, off, "PowerPoint slide %d notes" % n, skip_internal_wording=True)
    return hits


def strip_lib(html):
    """What a reader could see: no 3D library, no recorded audio and no embedded images (base64 can spell anything)."""
    html = re.sub(r"<script>[^<]*WebGLRenderer.*?</script>", "", html, flags=re.S)
    html = VOICE_CLIPS_RE.sub("", html)
    return DATA_URI_RE.sub("data:", html)


def voice_script(html):
    m = VOICE_SCRIPT_RE.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace("<\\/", "</").replace("<\\!--", "<!--"))
    except ValueError:
        return None


def narration(html):
    """The voice-over narration the page carries, as spoken text plus the coach's cues (None when there is no script)."""
    sc = voice_script(html)
    if sc is None:
        return None
    return "\n".join(str(s.get("t") or "") + ("\n" + str(s["cue"]) if s.get("cue") else "") for s in sc.get("segments") or [] if isinstance(s, dict))


def voice_static(html, who):
    """The narration script and the recordings in the file: version, declared narrators, recorded parts and sentence timings per
    narrator (a v1 block counts as Ava's)."""
    sc = voice_script(html) or {}
    keys = {str(s.get("k")) for s in sc.get("segments") or [] if isinstance(s, dict)}
    out = {"v": sc.get("v", 1), "segments": len(keys), "declared": [str(v.get("id")) for v in sc.get("voices") or [] if isinstance(v, dict)],
           "defaultVoice": sc.get("defaultVoice") or "ava", "cues": sum(1 for s in sc.get("segments") or [] if isinstance(s, dict) and s.get("cue")), "recorded": {}}
    issues = []
    for m in VOICE_BLOCK_RE.finditer(html):
        vid = m.group(1) or "ava"
        try:
            clips = json.loads(m.group(2).replace("<\\/", "</")).get("clips") or {}
        except ValueError:
            issues.append(f"{who}: the {vid} recording block is not valid JSON")
            continue
        stray = [k for k in clips if k not in keys]
        out["recorded"][vid] = {"parts": len(clips), "timed": sum(1 for c in clips.values() if isinstance(c, dict) and c.get("s")),
                                "minutes": round(sum(float(c.get("d") or 0) for c in clips.values() if isinstance(c, dict)) / 60, 1),
                                "MB": round(len(m.group(0)) / 1048576, 2)}
        if stray:
            issues.append(f"{who}: {len(stray)} {vid} recording(s) match no narration part (re-record with tacw_voice.py)")
    if sc and out["v"] < 2:
        issues.append(f"{who}: the narration script is v1 (re-render with tacw_render.py for Ava and Andrew)")
    bare = [s.get("k") for s in sc.get("segments") or [] if isinstance(s, dict) and re.match(r"^(?:build|click|step)\s*\d+$", str(s.get("cue") or ""), re.I)]
    if bare:
        issues.append(f"{who}: {len(bare)} coach cue(s) say a bare 'Build n' (re-render with tacw_render.py), e.g. {bare[0]}")
    return out, issues


def scan_narration(html, who):
    hits = []
    said = narration(html)
    if said is None:
        return [f"{who}: no voice-over narration script (re-render with tacw_render.py)"]
    for pat in CUSTOMER_FORBIDDEN:
        m = re.search(pat, said, re.I)
        if m:
            hits.append(f"{who} narration says internal wording '{m.group(0)}' near ...{said[max(0, m.start() - 50):m.end() + 50]!r}...")
    hits += term_hits(said, POLICY[0], POLICY[1], f"{who} narration", skip_internal_wording=True)
    return hits


def scan_customer(path, presenter=None):
    with open(path, encoding="utf-8") as f:
        h = strip_lib(f.read())
    hits = []
    for pat in CUSTOMER_FORBIDDEN:
        m = re.search(pat, h, re.I)
        if m:
            hits.append(f"customer edition carries internal wording '{m.group(0)}' near ...{h[max(0, m.start() - 50):m.end() + 50]!r}...")
    if "TA_LEARN_DRAWER" not in h:
        hits.append("customer edition: the Microsoft Learn drawer is missing")
    hits += scan_narration(h, "customer edition")
    # the Master slides as embedded (run and library, escaped or compressed): every edition and the PowerPoint come from them
    hits += scan_masters(h, "customer edition", POLICY[0], POLICY[1])
    # Export for customer copies the presenter's narration and slides, so they reach the room too
    if presenter and os.path.exists(presenter):
        with open(presenter, encoding="utf-8") as f:
            ph = strip_lib(f.read())
        hits += scan_narration(ph, "presenter guide")
        hits += scan_masters(ph, "presenter guide", POLICY[0], POLICY[1])
    return hits


VOICE_JS = r"""
() => {
  const V = window.TAVoice, b = document.getElementById('b-voice');
  if (!V) return { err: 'no voice player' };
  const q = V.qa();
  return { version: V.version || 1, segments: q.segments, recorded: q.recorded, source: q.source, voice: q.voice, voices: q.voices, coaches: q.coaches,
           button: !!(b && !b.hidden && b.getBoundingClientRect().width > 10) };
}
"""

VOICE_LAYOUT_JS = r"""
() => {
  const r = (q) => { const e = document.querySelector(q); if (!e) return null; const x = e.getBoundingClientRect(); return x.width > 1 && getComputedStyle(e).opacity > 0.05 ? { l: x.left, t: x.top, r: x.right, b: x.bottom } : null; };
  const hit = (a, b) => !!(a && b && Math.min(a.r, b.r) - Math.max(a.l, b.l) > 2 && Math.min(a.b, b.b) - Math.max(a.t, b.t) > 2);
  const bar = r('.tav-bar.on'), stage = r('#stage > *'), hud = r('#hud'), top = r('#top'), who = document.querySelector('.tav-bar.on .tav-who[data-v="voice"]');
  return { bar: !!bar, narratorButton: !!who, narrator: who ? who.querySelector('.tav-name').textContent : '', onStage: hit(bar, stage), onHud: hit(bar, hud), onTop: hit(bar, top), offScreen: !!(bar && (bar.b > innerHeight + 1 || bar.l < -1 || bar.r > innerWidth + 1)) };
}
"""

# the speaker coach in the presenter view: mounted, inside the cockpit, nothing in it wider than the cockpit or cut off
COACH_JS = r"""
() => {
  const pv = document.getElementById('pv'), c = document.querySelector('#pvx-coach .tvc');
  if (!c) return { mounted: false, coaches: window.TAVoice ? window.TAVoice.qa().coaches : 0 };
  const P = pv.getBoundingClientRect(), R = c.getBoundingClientRect(), wide = [];
  for (const e of c.querySelectorAll('*')) {
    const x = e.getBoundingClientRect();
    if (!x.width || getComputedStyle(e).display === 'none') continue;
    if (x.left < R.left - 1 || x.right > R.right + 1 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'hidden') wide.push((e.className || e.tagName) + ' ' + Math.round(x.width));
  }
  return { mounted: true, coaches: window.TAVoice.qa().coaches, w: Math.round(R.width), h: Math.round(R.height), inside: R.left >= P.left - 1 && R.right <= P.right + 1, wide: wide.slice(0, 4) };
}
"""


def voice_check(pg, issues, where, presenter=False):
    """The voice-over: a v2 narration script, the Voice button, a bar with the narrator switch that sits under the stage (never on
    it), and, in the presenter guide, the speaker coach in the presenter view."""
    v = pg.evaluate(VOICE_JS)
    if v.get("err"):
        issues.append(f"{where}: {v['err']}")
        return v
    if v.get("version", 1) < 2:
        issues.append(f"{where}: the voice player is v1 (rebuild the engine for Ava, Andrew and the speaker coach)")
    if not v["segments"]:
        issues.append(f"{where}: the voice-over has no narration segments")
    if not v["recorded"] and v.get("source") not in ("captions", "live", "none"):
        issues.append(f"{where}: without a recording the voice must be the narrator live or captions, not '{v.get('source')}'")
    if not v["button"]:
        issues.append(f"{where}: the Voice button is missing from the top bar")
        return v
    pg.click("#b-voice")
    pg.wait_for_timeout(700)
    lay = pg.evaluate(VOICE_LAYOUT_JS)
    # a busy machine can take longer than the bar's transition: give it up to three more seconds before calling it missing
    for _ in range(10):
        if lay.get("bar"):
            break
        pg.wait_for_timeout(300)
        lay = pg.evaluate(VOICE_LAYOUT_JS)
    v["layout"] = lay
    if not lay["bar"]:
        issues.append(f"{where}: the Voice button did not open the voice bar")
    elif not lay["narratorButton"]:
        issues.append(f"{where}: the voice bar has no narrator switch")
    for k, label in (("onStage", "covers the stage"), ("onHud", "covers the scene pill"), ("onTop", "covers the top bar"), ("offScreen", "is off screen")):
        if lay.get(k):
            issues.append(f"{where}: the voice bar {label}")
    pg.click("#b-voice")
    pg.wait_for_timeout(300)
    if presenter:
        pg.evaluate("() => window.__ta.pv(true)")
        pg.wait_for_timeout(500)
        co = pg.evaluate(COACH_JS)
        v["coach"] = co
        if not co.get("mounted") or co.get("coaches", 0) < 1:
            issues.append(f"{where}: the speaker coach is not in the presenter view ({co})")
        elif not co.get("inside") or co.get("wide"):
            issues.append(f"{where}: the speaker coach does not fit the presenter view ({co})")
        pg.evaluate("() => window.__ta.pv(false)")
        pg.wait_for_timeout(200)
    elif v.get("coaches"):
        issues.append(f"{where}: the customer edition shows a speaker coach")
    return v


POLICY = ([], [])
SEEN = set()


def walk(pg, run, issues, shots=None, tag=""):
    pg.evaluate("(k) => window.__ta.setRun(k)", run)
    pg.wait_for_timeout(200)
    ids = pg.evaluate("() => window.__ta.state().run")
    seen = 0
    for sid in ids:
        pg.evaluate("(i) => window.__ta.go(i)", sid)
        settle(pg)
        for _ in range(40):
            st = pg.evaluate("() => window.__ta.state()")
            if st["scene"] != sid or st["build"] >= st["builds"]:
                break
            pg.evaluate("() => window.__ta.next()")
            settle(pg, 90)
        settle(pg, 260)
        st = pg.evaluate("() => window.__ta.state()")
        m = pg.evaluate(MEASURE_JS, st["preset"] == "master")
        where = f"{tag} {run} {sid} ({st['preset']})"
        if m.get("err"):
            issues.append(f"{where}: {m['err']}")
            continue
        if m["w"] < 50 or m["h"] < 50:
            issues.append(f"{where}: the stage is {m['w']}x{m['h']}")
        for k, label in (("outside", "text outside the frame"), ("clipped", "clipped text"), ("overlap", "overlapping text")):
            if m[k]:
                issues.append(f"{where}: {label}: " + "; ".join(m[k][:4]))
        for d in m["dur"]:
            if d < 15:
                issues.append(f"{where}: an agent run says 'Done in {d} seconds' (multi-step runs take 15 seconds or more)")
        for h in term_hits(m.get("text") or "", POLICY[0], POLICY[1], where + " on screen"):
            if h not in SEEN:
                SEEN.add(h)
                issues.append(h)
        if st["preset"] == "master":
            art = pg.evaluate("() => { const s = document.querySelector('#stage .msl section'); if (!s) return -1; const r = s.getBoundingClientRect(); if (r.width < 100 || r.height < 60) return -2; return [...s.querySelectorAll('.s')].filter((e) => e.checkVisibility({ opacityProperty: true }) && e.getBoundingClientRect().width > 4).length; }")
            if art < 3:
                issues.append(f"{where}: the Master slide did not render ({art})")
        if shots:
            pg.screenshot(path=os.path.join(shots, f"{tag}-{run}-{seen:02d}-{sid}.png"))
        seen += 1
    return seen


def features(pg, issues, tag):
    """Presenter view, Organize Run reorder and apply, the Toolbox autoplay."""
    pg.evaluate("() => window.__ta.setRun('biz')")
    ids = pg.evaluate("() => window.__ta.state().run")
    pg.evaluate("(i) => window.__ta.go(i)", ids[min(2, len(ids) - 1)])
    settle(pg)
    pg.evaluate("() => window.__ta.pv(true)")
    pg.wait_for_timeout(500)
    pv = pg.evaluate("() => { const p = document.getElementById('pv'); if (!p) return null; const r = p.getBoundingClientRect(); const s = document.getElementById('stage').getBoundingClientRect(); return { w: r.width, h: r.height, sw: s.width, sh: s.height, txt: p.innerText.length, next: !!p.querySelector('.thb, [data-up], .pv-next') }; }")
    if not pv or pv["w"] < 200 or pv["txt"] < 80:
        issues.append(f"{tag}: the presenter view did not open ({pv})")
    elif pv["sw"] < 300:
        issues.append(f"{tag}: the stage collapsed to {pv['sw']}px with the presenter view open")
    pg.evaluate("() => window.__ta.pv(false)")
    pg.wait_for_timeout(200)
    pg.evaluate("() => window.__ta.organize(true)")
    pg.wait_for_timeout(700)
    org = pg.evaluate("""() => { const m = document.getElementById('cw-org'); if (!m || m.hidden) return null;
        const rows = m.querySelectorAll('#org-ol li[data-id]');
        const lib = m.querySelectorAll('[data-lib]');
        return { rows: rows.length, lib: lib.length, vis: m.getBoundingClientRect().width }; }""")
    if not org or not org["rows"] or not org["lib"]:
        issues.append(f"{tag}: Organize Run did not open with a run order and a library ({org})")
    else:
        before = pg.evaluate("() => window.__ta.state().run.slice(0, 3)")
        moved = pg.evaluate("""() => { const b = document.querySelector('#org-ol li[data-id] button[data-mv=\"dn\"]'); if (!b) return false; b.click(); return true; }""")
        pg.wait_for_timeout(150)
        applied = pg.evaluate("""() => { const b = document.getElementById('org-apply'); if (!b) return false; b.click(); return true; }""")
        pg.wait_for_timeout(300)
        after = pg.evaluate("() => window.__ta.state().run.slice(0, 3)")
        if not moved or not applied:
            issues.append(f"{tag}: Organize Run controls missing (move {moved}, apply {applied})")
        elif before == after:
            issues.append(f"{tag}: Organize Run apply did not change the run order ({before})")
        pg.evaluate("() => window.__ta.setRun('biz')")
        pg.evaluate("() => { try { window.__ta.organize(false); } catch (e) {} }")
    rw = None
    sc = pg.evaluate("() => { const sp = JSON.parse(document.getElementById('ta-spec').textContent); const x = sp.walkthrough.scenes.find((s) => s.preset === 'rewire'); return x ? x.id : null; }")
    if sc:
        pg.evaluate("(i) => window.__ta.go(i)", sc)
        settle(pg)
        first = pg.evaluate("() => document.getElementById('stage').innerText.slice(0, 4000)")
        if not re.search(r"Before", first):
            issues.append(f"{tag}: the Toolbox Before/After scene does not open on Before")
        pg.evaluate("() => window.__ta.play(true)")
        # the autoplay steps every 4.2 seconds; give a busy machine a little longer
        playing = 0
        for _ in range(16):
            pg.wait_for_timeout(500)
            playing = pg.evaluate("() => window.__ta.state().build")
            if playing:
                break
        pg.evaluate("() => window.__ta.play(false)")
        if not playing:
            issues.append(f"{tag}: Play did not advance the Toolbox Before/After scene")
    return rw


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("presenter")
    ap.add_argument("--customer")
    ap.add_argument("--viewports", default="1600x900,1280x720")
    ap.add_argument("--runs", default="biz")
    ap.add_argument("--shots")
    ap.add_argument("--out")
    ap.add_argument("--spec", help="the spec the pages were rendered from (default: spec.json beside the presenter guide): adds the vendor "
                                   "policy and the approved use case to the checks")
    ap.add_argument("--pptx", help="the exported PowerPoint to scan (default: <slug>-curated-walkthrough.pptx beside the presenter guide, if any)")
    ap.add_argument("--full", action="store_true", help="also walk every scene at the second viewport (default: the second viewport loads, "
                                                         "measures each scene of the customer edition and checks the features)")
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        sys.exit("Playwright is not available; open the HTML in Edge and step through the run by hand")
    pres = os.path.abspath(a.presenter)
    cust = os.path.abspath(a.customer) if a.customer else pres.replace("-curated-walkthrough.html", "-curated-walkthrough-customer.html")
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    issues = []
    report = {"presenter": pres, "customer": cust, "viewports": {}, "issues": issues}
    folder = os.path.dirname(pres)
    spec_path = a.spec or os.path.join(folder, "spec.json")
    with open(pres, encoding="utf-8") as f:
        terms, off, _R = load_policy(f.read(), spec_path)
    POLICY[0][:] = terms
    POLICY[1][:] = off
    report["policy"] = {"spec": spec_path if os.path.isfile(spec_path) else None, "keptOut": [lb for lb, _ in terms], "offTopic": off}
    pptx = a.pptx or pres.replace("-curated-walkthrough.html", "-curated-walkthrough.pptx")
    if os.path.isfile(pptx):
        report["pptx"] = pptx
        issues += scan_pptx(pptx, terms, off)
    stray = [os.path.basename(x) for x in glob.glob(os.path.join(folder, "*learn*.html"))]
    if stray:
        issues.append("a standalone Learn file was written (Learn lives inside the customer edition): " + ", ".join(stray))
    if os.path.exists(cust):
        issues += scan_customer(cust, pres)
    else:
        issues.append("the customer edition is missing")
    # the narration and the recordings in each file: which narrators are recorded, how much, with sentence timings
    report["narration"] = {}
    for who, path in (("presenter", pres), ("customer", cust)):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                st, vi = voice_static(f.read(), who)
            report["narration"][who] = st
            issues += vi
    with sync_playwright() as p:
        # muted: the check never plays the voice-over aloud
        br = p.chromium.launch(args=["--mute-audio", "--autoplay-policy=no-user-gesture-required"])
        for vp in [v for v in a.viewports.split(",") if v]:
            w, h = (int(x) for x in vp.lower().split("x"))
            pg = br.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.goto("file:///" + pres.replace("\\", "/"), timeout=180000)
            pg.wait_for_timeout(2600)
            n = 0
            first_vp = vp == a.viewports.split(",")[0]
            for run in [r for r in a.runs.split(",") if r] if (first_vp or a.full) else []:
                n += walk(pg, run, issues, a.shots if a.shots and first_vp else None, f"{w}x{h}")
            features(pg, issues, f"{w}x{h}")
            report["viewports"][vp] = {"scenesChecked": n, "voice": voice_check(pg, issues, f"{w}x{h} presenter", presenter=True)}
            if errs:
                issues.extend(f"{w}x{h} presenter: console error: {e[:200]}" for e in errs[:10])
            report["viewports"][vp]["errors"] = len(errs)
            pg.close()
            if os.path.exists(cust):
                pg = br.new_page(viewport={"width": w, "height": h})
                errs = []
                pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.goto("file:///" + cust.replace("\\", "/"), timeout=180000)
                pg.wait_for_timeout(2200)
                st = pg.evaluate("() => window.__ta.state()")
                cn = 0
                for sid in st["run"]:
                    pg.evaluate("(i) => window.__ta.go(i)", sid)
                    settle(pg, 120)
                    m = pg.evaluate(MEASURE_JS, False)
                    if m.get("w", 0) < 50:
                        issues.append(f"{w}x{h} customer {sid}: empty stage")
                    for hh in term_hits(m.get("text") or "", POLICY[0], POLICY[1], f"{w}x{h} customer {sid} on screen"):
                        if hh not in SEEN:
                            SEEN.add(hh)
                            issues.append(hh)
                    cn += 1
                report["viewports"][vp]["customerVoice"] = voice_check(pg, issues, f"{w}x{h} customer")
                txt = pg.evaluate("() => document.body.innerText")
                for pat in CUSTOMER_FORBIDDEN:
                    mm = re.search(pat, txt, re.I)
                    if mm:
                        issues.append(f"{w}x{h} customer: visible internal wording '{mm.group(0)}'")
                pg.evaluate("() => window.__ta.learn()")
                pg.wait_for_timeout(700)
                lv = pg.evaluate("() => { const d = document.querySelector('.tald-root .tald-panel, .tald-root, #tald-root'); if (d && !d.querySelector('a')) return 0; if (!d) return 0; const r = d.getBoundingClientRect(); return r.width > 100 && r.height > 100 ? d.querySelectorAll('a').length : 0; }")
                if not lv:
                    issues.append(f"{w}x{h} customer: the Learn drawer did not open with links")
                if errs:
                    issues.extend(f"{w}x{h} customer: console error: {e[:200]}" for e in errs[:10])
                report["viewports"][vp]["customerScenes"] = cn
                report["viewports"][vp]["learnLinks"] = lv
                pg.close()
        br.close()
    report["ok"] = not issues
    js = json.dumps(report, indent=2, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(js)
    print(js)
    sys.exit(0 if not issues else 1)


if __name__ == "__main__":
    main()

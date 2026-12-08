#!/usr/bin/env python3
"""Trusted Agents Discovery & Prep Guide Renderer (Skill 1: trusted-agents-discovery-prep).

Renders a standalone, offline, Microsoft Confidential HTML Discovery & Prep Guide
(<slug>-discovery-prep-guide.html) from:
  - engagement-brief.json
  - analysis.json
  - assets/kb-bundle.json
  - assets/prep-guide-template.html

When the brief carries usageRead (propensity framework v2) the guide adds: What Their Usage Tells Us,
Clarifying Questions, How to Position, Commercial Motion (internal, dated) and Call Log.

Pure Python stdlib only. Zero network calls.

Usage:
  python -B scripts/tadp_guide.py --brief path/to/engagement-brief.json \\
      --analysis path/to/analysis.json --out-dir path/to/out
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"

LEVEL_LABELS = {
    "high": "High",
    "emerging": "Emerging",
    "low": "Below bar",
    "unobserved": "Unobserved",
}

STANCE_CLASS = {
    "LEAD": "st-lead",
    "LEAD + COEXIST": "st-coexist",
    "COEXIST": "st-coexist",
    "WIN-BACK + COEXIST": "st-winback",
    "WIN-BACK": "st-winback",
    "DISCOVER": "st-discover",
    "SHAPE": "st-discover",
    "CHECK": "soft",
}

# usageRead level keys -> chip tone (strong signal / partial or ambiguous signal)
LEVEL_OK = {"wallToWall", "seats10k", "atScale", "high", "hi", "grounding", "makers", "production", "scaling",
            "tier1", "tier2", "tagged", "inPlace"}
LEVEL_WARN = {"emerging", "em", "present", "light", "lo", "highNoData", "tier3", "tier4", "untagged", "renewal", "exploring"}


def esc(val) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def chip(text: str, cls: str = "") -> str:
    c = f" {cls}" if cls else ""
    return f'<span class="chip{c}">{esc(text)}</span>'


def fmt_val(val, unit: str) -> str:
    if val is None:
        return "Unobserved"
    if unit == "$":
        a = abs(val)
        if a >= 1_000_000:
            return f"${val / 1_000_000:.1f}M"
        if a >= 1_000:
            return f"${val / 1_000:.0f}K"
        return f"${val:.0f}"
    return f"{int(round(val)):,}"


def sparkline_svg(series: list | None, w: int = 148, h: int = 34) -> str:
    vals = [v for v in (series or []) if v is not None]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or (hi or 1)
    n = len(series or [])
    pts = []
    for i, v in enumerate(series or []):
        if v is None:
            continue
        x = 4 + i * (w - 8) / max(1, n - 1)
        y = h - 5 - ((v - lo) / rng) * (h - 10)
        pts.append((x, y))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pts[0][0]:.1f},{h - 3} {poly} {pts[-1][0]:.1f},{h - 3}"
    lx, ly = pts[-1]
    return (
        f'<svg class="spk" viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true">'
        f'<polygon points="{area}" class="sa"/><polyline points="{poly}" class="sl"/>'
        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.6" class="sd"/></svg>'
    )


def status_chip(status: str) -> str:
    st = str(status or "").strip()
    low = st.lower()
    if low == "ga":
        return chip(st, "ga")
    if "frontier" in low:
        return chip(st, "frontier")
    if "preview" in low or "announced" in low or "rolling" in low or "mixed" in low:
        return chip(st, "preview")
    return chip(st or "Check Learn", "soft")


def section_html(sid: str, title: str, lede: str, inner: str) -> str:
    sub = f'<p class="lede">{esc(lede)}</p>' if lede else ""
    return f'<section id="{esc(sid)}" class="sec"><h2>{esc(title)}</h2>{sub}{inner}</section>'


def role_chip(role: str) -> str:
    r = str(role or "").strip().upper()
    return chip(r or "LEAD", STANCE_CLASS.get(r, "st-lead"))


def ul(items, cls: str = "tight") -> str:
    li = "".join(f"<li>{esc(x)}</li>" for x in (items or []) if str(x or "").strip())
    return f'<ul class="{cls}">{li}</ul>' if li else ""


def level_chip(row: dict) -> str:
    st = str(row.get("status") or "")
    lvl = str(row.get("level") or "")
    if st == "not observed":
        return chip("Not observed", "unobserved")
    if st == "always ask":
        return chip("Always ask", "st-discover")
    tone = "ok" if lvl in LEVEL_OK else "warn" if lvl in LEVEL_WARN else "soft"
    return chip(row.get("levelLabel") or lvl, tone)


def copy_block(cid: str, text: str, label: str, hidden: bool = True) -> str:
    h = " hidden" if hidden else ""
    return f'<div class="copybox"><pre id="{esc(cid)}"{h}>{esc(text)}</pre><button type="button" class="cp" data-copy="{esc(cid)}">{esc(label)}</button></div>'


def render_recommendation(pw: dict, fr: dict) -> str:
    """The one seller recommendation and the three separate reads it reconciles. Only this block carries a verdict badge."""
    key = str(pw.get("key") or fr.get("key") or "qualify")
    label = pw.get("label") or fr.get("label") or "Qualify first"
    ui = pw.get("usageIndicators") or fr.get("usageIndicators") or {}
    sr = pw.get("salesReadiness") or fr.get("rulesRead") or {}
    dep = pw.get("deployment") or {}
    ev = [e for e in dep.get("evidence") or [] if isinstance(e, dict)]
    ev_li = "".join(
        f'<li>&ldquo;{esc(e.get("quote"))}&rdquo; <span>({esc(e.get("source"))}{", " + esc(e.get("date")) if e.get("date") else ""})</span></li>'
        for e in ev[:3]
    )
    nc = [e for e in dep.get("notConfirmed") or [] if isinstance(e, dict)] if not dep.get("confirmed") else []
    nc_li = "".join(f'<li>Not counted ({esc(e.get("reason"))}): &ldquo;{esc(e.get("quote"))}&rdquo;</li>' for e in nc[:2])
    dep_lbl = dep.get("label") or pw.get("stageLabel") or "Not confirmed"
    inputs = (
        '<div class="rec-inputs">'
        f'<div><div class="k">Usage indicators</div><div class="rv">{esc(ui.get("strength") or "Not observed")}</div>'
        f'{ul((ui.get("why") or [])[:3], "ev")}</div>'
        f'<div><div class="k">Sales readiness (fit rules)</div><div class="rv">{esc(sr.get("when") or sr.get("label") or "")}</div>'
        '<p class="mut" style="margin:4px 0 0;font-size:12.5px">Sponsor, timing, decision forum and agent platform of choice come from discovery, not telemetry.</p></div>'
        f'<div><div class="k">Confirmed agent deployment</div><div class="rv">{esc(dep_lbl)}</div>'
        + (f'<ul class="ev">{ev_li}</ul>' if ev_li else "")
        + (f'<ul class="ev">{nc_li}</ul>' if nc_li else "")
        + '</div></div>'
    )
    why = [w for w in (pw.get("why") or []) if w]
    cond = pw.get("conditions") or fr.get("conditions") or []
    return (
        '<div class="rec" id="rec" data-searchable>'
        f'<div class="rec-head"><div class="k" style="margin:0">Seller recommendation</div><span class="rec-badge {esc(key)}">{esc(label)}</span>'
        f'<span class="mut">{esc(pw.get("next") or fr.get("next") or "")}</span></div>'
        + inputs
        + (f'<div class="k" style="margin-top:10px">Why</div>{ul(why)}' if why else "")
        + (f'<div class="k" style="margin-top:6px">What would make it Pursue now</div>{ul(cond)}' if cond and key != "pursue" else "")
        + (f'<p class="note">{esc(dep.get("rule"))}</p>' if dep.get("rule") else "")
        + '</div>'
    )


def render_usage_read(ur: dict, customer: str) -> str:
    """'What their usage tells us': Learn -> Ask -> Position strip, then one row per usage signal."""
    rows = ur.get("signals") or []
    clar = ur.get("clarifyingQuestions") or []
    gap_keys = {q.get("signal") for q in clar}
    steps = ur.get("ruleSteps") or []
    flow = "".join(
        f'<div class="fs{" ask" if (s.get("step") or "").lower() == "ask" else ""}"><b><span class="n">{i}</span>{esc(s.get("step"))}</b>{esc(s.get("do"))}</div>'
        for i, s in enumerate(steps, 1)
    )
    observed = ur.get("observedSignals", 0)
    head = (
        (f'<div class="flow">{flow}</div>' if flow else "")
        + f'<p class="say"><b>{esc(observed)} of {len(rows)} signals observed</b> for {esc(customer)}; '
        f'<b>{len(clar)}</b> clarifying question{"s" if len(clar) != 1 else ""} to ask before you position (next section). {esc(ur.get("rule") or "")}</p>'
    )
    if not ur.get("usageObserved"):
        head += ('<div class="callout warn"><b>No usage telemetry in this run.</b> Every telemetry signal reads <em>Not observed</em>: '
                 'do not assume front-door scale, a data platform or agent maturity either way. Ask, then re-run the analyzer with the answers.</div>')

    trs = []
    for r in rows:
        imp = r.get("implication") or {}
        tells = [f'<p>{esc(r.get("meaning"))}</p>'] if r.get("meaning") else []
        mom = r.get("momentum") or {}
        if mom.get("label"):
            tells.append(f'<p><b>Momentum {esc(mom.get("code"))} &middot; {esc(mom.get("label"))}:</b> {esc(mom.get("meaning"))}</p>')
        nw = r.get("newWorkloads") or {}
        if nw.get("meaning"):
            tells.append(f'<p><b>Pipeline:</b> {esc(nw.get("meaning"))}</p>')
        if isinstance(r.get("momentumRead"), str) and r["momentumRead"]:
            tells.append(f'<p class="mut">{esc(r["momentumRead"])}</p>')
        see = f'<div class="sn">{esc(r.get("name"))}</div><div class="sv">{level_chip(r)}'
        if r.get("status") == "inferred from context":
            see += " " + chip("Inferred from context", "soft")
        see += "</div>"
        if r.get("value"):
            see += f'<div class="sval">{esc(r.get("value"))}</div>'
        if nw.get("value"):
            see += f'<div class="sval">{esc(nw.get("value"))}</div>'
        how = []
        if imp.get("leadLayer"):
            how.append(f'<div><span class="lay">{esc(imp.get("leadLayer"))}</span> {role_chip(imp.get("role"))}</div>')
        if imp.get("play"):
            how.append(f'<p>{esc(imp.get("play"))}</p>')
        if mom.get("play"):
            how.append(f'<p>{esc(mom.get("play"))}</p>')
        if nw.get("play"):
            how.append(f'<p>{esc(nw.get("play"))}</p>')
        if imp.get("firstAgent"):
            how.append(f'<p><b>First agent:</b> {esc(imp.get("firstAgent"))}</p>')
        if isinstance(r.get("packRenewal"), str) and r["packRenewal"]:
            how.append(f'<p>{esc(r["packRenewal"])}</p>')
        if not how:
            how.append('<p class="mut">Position after you ask: the data cannot tell you yet.</p>')
        ask = ""
        q = r.get("question")
        if q and r.get("key") in gap_keys:
            ask = f'<div class="ask-q"><b>Ask:</b> {esc(q)}</div>'
            if r.get("branches"):
                ask += '<p class="mut">Answer branches in Clarifying Questions.</p>'
        elif q:
            ask = f'<div class="deepen-q"><b>To go deeper:</b> {esc(q)}</div>'
        else:
            ask = '<span class="mut">The data answers this one.</span>'
        if r.get("contextHint"):
            ask += f'<div class="hint">{esc(r.get("contextHint"))}</div>'
        measured = " ".join(x for x in (r.get("measures"), r.get("threshold")) if x)
        if measured:
            see += f'<details class="mini"><summary>How it is measured</summary><p>{esc(measured)}</p></details>'
        trs.append(f'<tr data-searchable><td>{see}</td><td>{"".join(tells)}</td><td>{"".join(how)}</td><td>{ask}</td></tr>')

    table = (
        '<table class="t sig"><thead><tr><th style="width:22%">Signal &middot; what we see</th><th style="width:25%">What it tells us</th>'
        '<th style="width:30%">How to position</th><th>Ask (only what the data can&rsquo;t tell)</th></tr></thead>'
        f'<tbody>{"".join(trs)}</tbody></table>'
    )
    cav = ur.get("caveats") or []
    foot = ""
    if cav:
        foot = f'<div class="callout"><b>What Azure consumption cannot see</b>{ul(cav)}</div>'
    if ur.get("note"):
        foot += f'<p class="note">{esc(ur.get("note"))} Framework as of {esc(ur.get("asOf"))}.</p>'
    return head + table + foot


def render_clarify(ur: dict, open_questions: list) -> str:
    """Gap-driven clarifying questions: every absent, ambiguous or invisible signal, with answer branches."""
    clar = ur.get("clarifyingQuestions") or []
    cards, plain = [], []
    seen_br: dict = {}
    for i, q in enumerate(clar, 1):
        st = str(q.get("status") or "")
        meta = chip(q.get("name") or q.get("signal"), "soft") + " " + chip(q.get("level") or st, "unobserved" if st == "not observed" else "warn")
        body = f'<div class="qt">{i}. {esc(q.get("question"))}</div><div class="qm">{meta}</div>'
        if q.get("why"):
            body += f'<p class="why"><b>Why ask:</b> {esc(q.get("why"))}</p>'
        if q.get("contextHint"):
            body += f'<div class="hint">{esc(q.get("contextHint"))}</div>'
        brs = q.get("branches") or []
        sig = tuple((b.get("if"), b.get("then")) for b in brs)
        if brs and sig in seen_br:
            body += f'<p class="mut">Same answer branches as question {seen_br[sig]}: pick the one that matches.</p>'
        elif brs:
            seen_br[sig] = i
            btr = "".join(
                f'<tr><td><b>{esc(b.get("if"))}</b></td><td>{role_chip(b.get("stance"))}</td><td>{esc(b.get("then"))}</td></tr>'
                for b in brs
            )
            body += ('<table class="t br"><thead><tr><th style="width:26%">If they say</th><th style="width:13%">Stance</th><th>Then position</th></tr></thead>'
                     f'<tbody>{btr}</tbody></table>')
        cards.append(f'<div class="qcard clar" data-searchable>{body}</div>')
        plain.append(f"{i}. {q.get('question')}")
    if not cards:
        cards.append('<div class="callout ok"><b>The usage read leaves no open signal.</b> Still confirm the sponsor, the timing and the agent platform of choice.</div>')
    shown = {str(q.get("question") or "") for q in clar}
    extra = [q for q in (open_questions or []) if q and q not in shown]
    extra_html = ""
    if extra:
        extra_html = f'<h3>Also confirm (from the account context)</h3>{ul(extra)}'
        plain += [f"- {q}" for q in extra]
    rule = ('<div class="callout"><b>Learn first, ask what the data cannot tell you, then position.</b> '
            'Read the usage before the call. Ask only these questions when the data is absent, ambiguous or invisible to Azure '
            'consumption, and pick the branch that matches the answer. Never fill a gap with a guess.</div>')
    return rule + "".join(cards) + extra_html + copy_block("clarifyCopy", "\n".join(plain), "Copy clarifying questions")


def render_positioning(pos: dict, customer: str) -> str:
    """How to position: archetype play, front-door scale, stack layers, lead acts + Master slides, first agent, plays, proof."""
    ap = pos.get("archetypePlay") or {}
    fds = pos.get("frontDoorScale") or {}
    hook = pos.get("openingHook") or {}
    fa = pos.get("firstAgent") or {}
    fr = pos.get("fitRead") or {}
    nar = ap.get("narrative") or {}
    dv = ap.get("deckVariant") or {}

    infer = (f'<div class="callout warn">{esc(ap.get("note"))}</div>' if ap.get("contextInferred") and ap.get("note") else "")
    top = (
        infer
        + '<div class="grid2">'
        '<div class="card hero">'
        '<div class="k">Archetype play</div>'
        f'<div class="big">{esc(ap.get("label"))} {chip(ap.get("key") or "", "soft")}</div>'
        f'<p>{esc(ap.get("def"))}</p>'
        + (f'<p><b>Narrative: {esc(nar.get("name"))}.</b> &ldquo;{esc(nar.get("lead"))}&rdquo;</p>' if nar.get("name") else "")
        + (f'<p class="mut"><b>Deck variant:</b> {esc(dv.get("v"))}. {esc(dv.get("d"))}</p>' if dv.get("v") else "")
        + '</div>'
        '<div class="card white">'
        '<div class="k">Opening line</div>'
        f'<p class="quote">&ldquo;{esc(ap.get("openingLine"))}&rdquo;</p>'
        f'<div class="k" style="margin-top:10px">Front-door scale</div>'
        f'<p>{chip(fds.get("label") or "Confirm in discovery", "ok" if fds.get("key") in ("both", "w2w", "pbi", "cpl") else "soft")}</p>'
        + (f'<p>{esc(fds.get("opener"))}</p>' if fds.get("opener") else "")
        + (f'<p>{esc(fds.get("play"))}</p>' if fds.get("play") else "")
        + (f'<p class="mut">{esc(fds.get("note"))}</p>' if fds.get("note") else "")
        + '</div></div>'
    )

    hook_html = (
        '<div class="grid2">'
        '<div class="card white">'
        f'<div class="k">Opening hook &middot; {esc(hook.get("title") or hook.get("industry"))}</div>'
        f'<p class="say">{esc(hook.get("hook"))}</p>'
        + (f'<p class="mut">{esc(hook.get("anchor"))}</p>' if hook.get("anchor") else "")
        + (f'<p class="mut">{esc(hook.get("note"))}</p>' if hook.get("note") else "")
        + '</div>'
        '<div class="card white">'
        f'<div class="k">Why Trusted Agents for {esc(customer)}</div>'
        f'{ul(fr.get("signalsFor"))}'
        + (f'<p class="mut">{esc(nar.get("open"))}</p>' if nar.get("open") else "")
        + '</div></div>'
    )

    lay_rows = "".join(
        f'<tr data-searchable><td><span class="lay">{esc(ly.get("layer"))}</span></td><td>{role_chip(ly.get("role"))}</td>'
        f'<td>{esc(ly.get("play"))}'
        + (f'<div class="cw">Coexist with: {"".join(chip(x, "st-coexist") for x in ly.get("coexistWith") or [])}</div>' if ly.get("coexistWith") else "")
        + '</td></tr>'
        for ly in pos.get("leadLayers") or []
    )
    layers = (
        '<h3>Stack layers: what to lead, what to coexist with</h3>'
        '<table class="t"><thead><tr><th style="width:19%">Layer</th><th style="width:14%">Role</th><th>Play for this customer</th></tr></thead>'
        f'<tbody>{lay_rows}</tbody></table>'
    ) if lay_rows else ""

    ms = pos.get("masterSlides") or {}
    deck = ms.get("deck") or ""
    act_cards = []
    for a in pos.get("leadActs") or []:
        sl = a.get("masterSlides") or {}
        bits = []
        if sl.get("opener"):
            bits.append(f"opener {sl['opener']}")
        if sl.get("key"):
            bits.append("key " + ", ".join(str(k) for k in sl["key"]))
        new = "".join(f'<li>Slide {esc(n.get("slide"))}: {esc(n.get("title"))}</li>' for n in sl.get("newSlides") or [])
        act_cards.append(
            '<div class="act lead">'
            f'<div class="ah"><span class="an">Act {esc(a.get("act"))}</span><b>{esc(a.get("name"))}</b>{chip(a.get("stance") or "Lead", "lead")}</div>'
            f'<p>{esc(a.get("line"))}</p>'
            + (f'<p class="mut">{esc(a.get("why"))}</p>' if a.get("why") else "")
            + (f'<p class="slides"><b>Master deck slides:</b> {esc(" · ".join(bits))}</p>' if bits else "")
            + (f'<ul class="tight">{new}</ul>' if new else "")
            + '</div>'
        )
    acts = ""
    if act_cards:
        link = f' <a href="{esc(deck)}" target="_blank" rel="noopener">Open the Master deck</a>' if deck.startswith("https://") else ""
        acts = f'<h3>Lead acts and the Master slides to use</h3><p class="mut">Slide numbers from the Trusted Agents Master deck.{link}</p><div class="acts">{"".join(act_cards)}</div>'

    cands = fa.get("industryCandidates") or []
    first = (
        '<div class="grid2">'
        '<div class="card hero">'
        '<div class="k">First agent to show</div>'
        f'<div class="big">{esc(fa.get("useCase"))}</div>'
        + (f'<p><b>Daily decision:</b> {esc(fa.get("dailyDecision"))}</p>' if fa.get("dailyDecision") else "")
        + f'<p>{esc(fa.get("playLine"))}</p>'
        + (f'<p class="mut">{esc(fa.get("charter"))}</p>' if fa.get("charter") else "")
        + '</div>'
        '<div class="card white">'
        '<div class="k">Proof to show</div>'
        f'{ul(pos.get("proof"))}'
        + (f'<div class="k" style="margin-top:10px">First agents this industry starts with</div>{ul(cands)}' if cands else "")
        + '</div></div>'
    )

    plays = pos.get("plays") or {}
    play_cards = []
    main = plays.get("copilotPowerBi") or plays.get("archetype") or {}
    if main:
        tag = f' {chip("Front-door scale: " + main["frontDoorScale"], "ok")}' if main.get("frontDoorScale") else ""
        play_cards.append(
            '<div class="card white">'
            f'<div class="k">The play{" (Copilot + Power BI)" if "copilotPowerBi" in plays else ""}</div>'
            f'<div class="big">{esc(main.get("name"))}{tag}</div>'
            + (f'<p class="say">&ldquo;{esc(main.get("say"))}&rdquo;</p>' if main.get("say") else "")
            + ul(main.get("points"))
            + (f'<p class="mut"><b>IP:</b> {esc(main.get("ip"))}</p>' if main.get("ip") else "")
            + '</div>'
        )
    side = []
    bd = plays.get("databricksBand") or {}
    if bd.get("play"):
        side.append(f'<p><b>Databricks band &middot; {esc(bd.get("label"))}:</b> {esc(bd.get("play"))}</p>')
    dm = plays.get("databricksMomentum") or {}
    if dm.get("label"):
        mv = "".join(f'<li><b>{esc(m.get("t"))}</b> {esc(m.get("d"))}</li>' for m in dm.get("moves") or [])
        side.append(f'<p><b>Databricks momentum &middot; {esc(dm.get("code"))} {esc(dm.get("label"))}:</b> {esc(dm.get("angle"))}</p>'
                    + (f'<ul class="tight">{mv}</ul>' if mv else "") + ul(dm.get("watch"), "tight watch"))
    fs = plays.get("fabricSegment") or {}
    if fs.get("label"):
        mv = "".join(f'<li><b>{esc(m.get("t"))}</b> {esc(m.get("d"))}</li>' for m in fs.get("moves") or [])
        side.append(f'<p><b>Fabric segment &middot; {esc(fs.get("code"))} {esc(fs.get("label"))}:</b> {esc(fs.get("why"))}</p>'
                    + (f'<ul class="tight">{mv}</ul>' if mv else "") + ul(fs.get("watch"), "tight watch"))
    if plays.get("whitespace"):
        side.append(f'<p><b>White space</b></p>{ul(plays.get("whitespace"))}')
    if side:
        play_cards.append(f'<div class="card white"><div class="k">Band, momentum and white space</div>{"".join(side)}</div>')
    plays_html = f'<h3>The play</h3><div class="grid2">{"".join(play_cards)}</div>' if play_cards else ""

    fr_html = ""
    if fr:
        rr = fr.get("rulesRead") or {}
        fr_html = (
            '<h3>Pursue, qualify or park</h3>'
            '<div class="grid2">'
            '<div class="card white">'
            f'<p>The seller recommendation is <b>{esc(fr.get("label") or "")}</b> (<a href="#rec">one read, reconciled in section 1</a>).</p>'
            + (f'<p class="mut">The fit rules alone read: {esc(rr.get("when") or rr.get("label"))}</p>' if rr else f'<p class="mut">{esc(fr.get("when"))}</p>')
            + f'<p><b>Next:</b> {esc(fr.get("next"))}</p>'
            + (f'<div class="k" style="margin-top:8px">Open questions</div>{ul(fr.get("gaps"))}' if fr.get("gaps") else "")
            + '</div>'
            '<div class="card white">'
            f'<div class="k">Pursue when</div>{ul(fr.get("pursueWhen"))}'
            f'<div class="k" style="margin-top:8px">Park when</div>{ul(fr.get("parkWhen"))}'
            + (f'<p class="mut">{esc(fr.get("rulesNote"))}</p>' if fr.get("rulesNote") else "")
            + '</div></div>'
        )

    out = pos.get("outreach") or {}
    out_html = ""
    if out.get("askFor") or out.get("open"):
        out_html = (
            '<h3>Who to ask for and how to open</h3>'
            + (f'<p class="mut">{esc(out.get("align"))}</p>' if out.get("align") else "")
            + '<div class="grid2">'
            f'<div class="card white"><div class="k">Ask for</div>{ul(out.get("askFor"))}</div>'
            f'<div class="card white"><div class="k">How to open</div>{ul(out.get("open"))}</div>'
            '</div>'
        )

    wb = pos.get("winBackPlays") or []
    wb_html = ""
    if wb:
        wb_sorted = sorted(wb, key=lambda r: not r.get("supported"))
        wtr = "".join(
            f'<tr data-searchable><td><b>{esc(r.get("ifTheySay"))}</b>' + (f'<div>{chip("Signals point here", "ok")}</div>' if r.get("supported") else "")
            + f'</td><td>{role_chip(r.get("stance"))}</td><td>{esc(r.get("play"))}</td></tr>'
            for r in wb_sorted
        )
        wb_html = (
            '<details class="blk"><summary>If they already have an agent platform of choice (win-back and coexist plays)</summary>'
            '<table class="t"><thead><tr><th style="width:26%">If their agents run on</th><th style="width:13%">Stance</th><th>Play</th></tr></thead>'
            f'<tbody>{wtr}</tbody></table></details>'
        )

    ns = pos.get("nextStep") or {}
    ns_html = ""
    if ns:
        ns_html = (
            '<div class="callout ok">'
            f'<b>Next step: {esc(ns.get("align"))}.</b> {esc(ns.get("first"))} {esc(ns.get("leaveWith"))}'
            + (f'<div class="mut" style="margin-top:4px">{esc(ns.get("realize"))}</div>' if ns.get("realize") else "")
            + '</div>'
        )
    frame = pos.get("customerFraming") or ""
    frame_html = (f'<div class="callout"><b>Customer-safe line:</b> &ldquo;{esc(frame)}&rdquo; Everything above this line is internal framing for you, '
                  'not words for a customer slide.</div>') if frame else ""
    return top + hook_html + layers + acts + first + plays_html + fr_html + out_html + wb_html + ns_html + frame_html


def render_commercial_motion(cm: dict) -> str:
    """Commercial motion (internal, dated): CM rules applied to the input."""
    wk = "".join(chip(w, "ok") for w in cm.get("workloads") or []) or chip("No Microsoft AI workload at scale yet", "soft")
    win = "".join(
        f'<tr><td class="dt"><b>{esc(w.get("date"))}</b></td><td>{esc(w.get("what"))}</td></tr>'
        for w in cm.get("window") or [] if isinstance(w, dict)
    )
    verify = cm.get("verify") or "Confirm current terms in the Empowerment Guide or with your CE before quoting."
    guard = cm.get("guard") or []
    return (
        f'<p>{chip("Internal only", "st-winback")} {chip("As of " + str(cm.get("asOf") or "the build date"), "soft")}</p>'
        '<div class="grid2">'
        '<div class="card hero">'
        '<div class="k">Commercial motion</div>'
        f'<div class="big">{esc(cm.get("label") or "None yet")}</div>'
        + (f'<p class="say">{esc(cm.get("one"))}</p>' if cm.get("one") else "")
        + (f'<p class="mut"><b>When it applies:</b> {esc(cm.get("when"))}</p>' if cm.get("when") else "")
        + f'<div class="k" style="margin-top:8px">Why for this account</div>{ul(cm.get("why"))}'
        + '</div>'
        '<div class="card white">'
        f'<div class="k">Next moves</div>{ul(cm.get("next"))}'
        f'<div class="k" style="margin-top:8px">Microsoft AI workloads at scale</div><div class="chiprow">{wk}</div>'
        + '</div></div>'
        + (f'<h3>Dates that matter</h3><table class="t"><thead><tr><th style="width:16%">Date</th><th>What changes</th></tr></thead><tbody>{win}</tbody></table>' if win else "")
        + (f'<div class="card warn-card"><div class="k">Commercial guardrails</div>{ul(guard)}</div>' if guard else "")
        + (f'<p class="note">{esc(verify)}</p>' if verify not in guard else "")
    )


def render_call_log(pos: dict, ctx: dict, aud: dict, ur: dict) -> str:
    """CALL_LOG template with a 'before the call' hypothesis column."""
    cl = pos.get("callLog") or {}
    fields = cl.get("fields") or []
    fr = pos.get("fitRead") or {}
    ns = pos.get("nextStep") or {}
    sponsor = next((s for s in aud.get("stakeholders") or [] if s.get("slot") == "sponsor" or s.get("orgTag") == "Executive"), {})
    likely = [r.get("ifTheySay") for r in pos.get("winBackPlays") or [] if r.get("supported")]
    pains = ctx.get("painPoints") or []

    def hint(f: str) -> str:
        low = f.lower()
        if "platform of choice" in low:
            return ("Signals point to: " + "; ".join(likely[:2])) if likely else "Unknown: Azure consumption cannot see it. Ask."
        if "other agent platforms" in low:
            return "Azure consumption cannot see other clouds, SaaS vendors' agents or developer frameworks."
        if "trust blocker" in low:
            return pains[0] if pains else ""
        if "sponsor" in low:
            return f"{sponsor.get('name')} ({sponsor.get('role')})" if sponsor.get("name") else ""
        if "my read" in low:
            return f"Hypothesis before the call: {fr.get('label')}" if fr.get("label") else ""
        if "next step" in low:
            return ns.get("align") or ""
        return ""

    rows = "".join(
        f'<tr><td><b>{esc(f)}</b></td><td class="mut">{esc(hint(f))}</td><td class="fill"></td></tr>'
        for f in fields
    )
    plain = "\n".join([str(cl.get("title") or "Call log")] + [f"- {f}: " for f in fields])
    return (
        f'<p class="say"><b>{esc(cl.get("title") or "Call log")}</b></p>'
        '<table class="t log"><thead><tr><th style="width:26%">Capture</th><th style="width:30%">Before the call (hypothesis)</th><th>After the call (your notes)</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
        + copy_block("callLogCopy", plain, "Copy call log template")
        + '<p class="note">Add the answers to <code>account-context-input.json</code> (meeting notes, platforms in play) and re-run <code>tadp_analyze.py</code>: the usage read, the clarifying questions and the positioning update with them.</p>'
    )


def render_guide(brief: dict, analysis: dict, kb: dict, template_text: str) -> str:
    acc = brief.get("account") or {}
    aud = brief.get("audience") or {}
    land = brief.get("landscape") or {}
    ctx = brief.get("contextSummary") or {}
    sel = brief.get("selectedUseCase") or {}
    cands = brief.get("candidateUseCases") or []
    pos = brief.get("positioning") or {}

    customer = acc.get("customer") or "Customer"
    slug = acc.get("slug") or "customer"
    arch = land.get("archetype") or {}
    fd = land.get("frontDoor") or {}
    pw = land.get("pathway") or {}
    usage_obs = bool(analysis.get("usageObserved"))
    today_str = analysis.get("todayDisplay") or (brief.get("generatedAt") or "")[:10]

    # ---------------------------------------------------------------- Hero
    dep = pw.get("deployment") or {}
    hero_chips = [
        chip(arch.get("label") or "Discovery Read", "arch"),
        chip(f"Recommendation: {pw.get('label', 'Qualify first')}"),
        chip("Agent deployment: " + ("confirmed, " + str(pw.get("stageLabel") or "").lower() if pw.get("stageConfirmed") else "not confirmed")
             if dep else f"Stage: {pw.get('stageLabel', 'Exploring')}"),
    ]
    if fd.get("active"):
        hero_chips.append(chip(f"Front-door scale: {fd.get('label')}"))
    else:
        hero_chips.append(chip("Front-door scale: confirm in discovery" if not usage_obs else f"Front-door scale: {fd.get('label') or 'not yet'}"))
    hero_chips.append(chip(f"Lead: {(land.get('narrativeLead') or 'new').upper()}"))

    hero_html = (
        '<header class="band">'
        '<div>'
        '<div class="eyebrow">Trusted Agents Ignite vNext &middot; Internal Seller Discovery &amp; Prep Guide</div>'
        f'<h1>{esc(customer)}</h1>'
        f'<div class="hsub">{esc(acc.get("industry"))} &middot; {esc(acc.get("vertical"))} &middot; {esc(acc.get("region"))} &middot; Primary room cut: <b>{esc((aud.get("primaryCut") or "exec").upper())}</b></div>'
        f'<div class="chips">{"".join(hero_chips)}</div>'
        '</div>'
        '<div class="conf">'
        '<b>Microsoft Confidential</b>'
        '<span>Internal seller preparation only. Never share this guide externally; hand off <code>engagement-brief.json</code> to <code>trusted-agents-3d-experience</code>, <code>trusted-agents-curated-walkthrough</code> and <code>trusted-agents-workshop-builder</code> to build the customer-safe 3D experience, curated walkthrough and strategy workshop.</span>'
        f'<span>Generated {esc(today_str)} &middot; Brief schema {esc(brief.get("schemaVersion"))} &middot; Telemetry: {esc("Observed (" + str(analysis.get("closedThrough")) + ")" if usage_obs else "Unobserved (notes/context mode)")}</span>'
        '</div>'
        '</header>'
    )

    ur = brief.get("usageRead") if isinstance(brief.get("usageRead"), dict) else {}
    has_pos = bool(ur) and isinstance(pos.get("archetypePlay"), dict)

    # ---------------------------------------------------------------- 1. Executive Account Fit Read
    estate = analysis.get("estate") or {}
    lenses = analysis.get("lenses") or {}
    dbx_l = lenses.get("databricks") or {}
    fab_l = lenses.get("fabric") or {}
    arch_det = analysis.get("archetypeDetail") or {}

    tiles_html = []
    partial = []
    for r in estate.get("rows") or []:
        lvl = r.get("level") or "unobserved"
        val_txt = fmt_val(r.get("latest"), r.get("unit") or "") if r.get("observed") else "Unobserved"
        spk = sparkline_svg(r.get("series")) if r.get("observed") else ""
        cov = r.get("coverage") if r.get("observed") else None
        cov_html = ""
        if isinstance(cov, dict) and cov.get("window"):
            cov_html = f'<span class="cov{" partial" if not cov.get("complete") else ""}">{esc(cov.get("observed"))} of {esc(cov.get("window"))} months observed</span>'
            if not cov.get("complete"):
                partial.append(f'{r.get("label")}: {cov.get("observed")} of {cov.get("window")} months')
        elif r.get("observed") and r.get("snapshot"):
            cov_html = '<span class="cov">Snapshot</span>'
        tiles_html.append(
            f'<div class="tile {esc(lvl)}">'
            f'<div class="tl">{esc(r.get("label"))}</div>'
            f'<div class="tw">{esc(r.get("what"))}</div>'
            f'<div class="tv">{esc(val_txt)}{cov_html}</div>'
            f'{spk}'
            f'<div class="ts">{esc(r.get("sub"))}</div>'
            f'<div class="tlv">{chip(LEVEL_LABELS.get(lvl, lvl), lvl)}<span class="src">{esc(r.get("source"))}</span></div>'
            '</div>'
        )

    usage_banner = (
        '<div class="callout warn"><b>No ACR / M365 telemetry provided in this run.</b> '
        'Every usage metric below is marked <em>Unobserved</em> rather than estimated. Confirm Databricks, Fabric, Foundry, Microsoft 365 Copilot, and Power BI scale during discovery, then re-run <code>tadp_analyze.py</code> if you later attach telemetry.</div>'
        if not usage_obs
        else '<div class="callout ok"><b>Propensity telemetry observed.</b> Signal bars match the Trusted Agents Propensity methodology ($250K high / $50K emerging trailing 12m ACR; Copilot 10,000+ seats or wall-to-wall; Power BI 10,000+ MAU or 50%+ eligible).'
        + (f' <b>Partial history:</b> {esc("; ".join(partial))}. Totals cover observed months only; a month without a value is not observed, not zero.' if partial else "")
        + '</div>'
    )

    gaps_list = analysis.get("gaps") or []
    gaps_html = (
        '<div class="callout warn"><b>Context Gaps &amp; Signals to Confirm Before Finalizing</b><ul class="tight">'
        + "".join(f"<li>{esc(g)}</li>" for g in gaps_list)
        + "</ul></div>"
        if gaps_list
        else '<div class="callout ok"><b>No major context gaps flagged.</b> Confirm stakeholder names and selected use case before launching downstream skills.</div>'
    )

    talk_track = pos.get("talkTrack60s") or ""
    fit_read_inner = (
        render_recommendation(pw, pos.get("fitRead") or {})
        + usage_banner
        + '<div class="grid2">'
        '<div class="card hero">'
        '<div class="k">Propensity Classification</div>'
        f'<div class="big">{esc(arch.get("label"))}</div>'
        f'<p>{esc(arch_det.get("def") or "")}</p>'
        f'<p><b>Tier:</b> {esc(arch.get("tier"))} &middot; <b>Front-door scale:</b> {esc(fd.get("label"))}</p>'
        f'<p><b>Agent deployment:</b> {esc((pw.get("deployment") or {}).get("label") or pw.get("stageLabel") or "Exploring")}</p>'
        '<div class="k" style="margin-top:10px">Growth Lenses</div>'
        f'<p><b>Databricks Lens:</b> {esc(dbx_l.get("code"))} &middot; {esc(dbx_l.get("label"))}'
        + (f' (Run-rate {esc(fmt_val(dbx_l.get("runRate"), "$"))})' if dbx_l.get("runRate") else "")
        + f'<br><b>Fabric Lens:</b> {esc(fab_l.get("code"))} &middot; {esc(fab_l.get("label"))}</p>'
        '</div>'
        '<div class="card">'
        '<div class="k">Lead Line &amp; 60-Second Executive Talk Track</div>'
        f'<p class="quote">&ldquo;{esc(pos.get("leadLine"))}&rdquo;</p>'
        f'<p class="say">{esc(talk_track)}</p>'
        f'<div class="copybox"><pre id="talkTrackCopy" hidden>{esc(talk_track)}</pre><button type="button" class="cp" data-copy="talkTrackCopy">Copy 60-second talk track</button></div>'
        '</div>'
        '</div>'
        f'<h3>Estate &amp; Signal Read</h3><div class="tiles">{"".join(tiles_html)}</div>'
        + gaps_html
    )

    # ---------------------------------------------------------------- 2. Context Synthesis
    discussions = analysis.get("discussions") or []
    disc_rows = "".join(
        f'<tr data-searchable><td>{chip(d.get("channel") or "Context", "soft")}<div class="mut">{esc(d.get("date"))}</div></td>'
        f'<td><b>{esc(d.get("title"))}</b><div class="mut">{esc(d.get("from"))}</div></td>'
        f'<td>{esc(d.get("summary"))}'
        + (f'<div class="mut"><b>Relevance:</b> {esc(d.get("relevance"))}</div>' if d.get("relevance") else "")
        + '</td></tr>'
        for d in discussions
    )
    disc_table = (
        f'<table class="t"><thead><tr><th style="width:15%">Source</th><th style="width:27%">Thread / Meeting</th><th>Key Signal Extracted</th></tr></thead><tbody>{disc_rows}</tbody></table>'
        if disc_rows
        else '<p class="mut">No Teams meetings, chats, emails, or shared document excerpts were attached. Add Work IQ notes to deepen account grounding.</p>'
    )

    opps = ctx.get("activeOpportunities") or []
    opp_rows = "".join(
        f'<tr data-searchable><td><b>{esc(o.get("name"))}</b><div class="mut">{esc(o.get("number"))}</div></td>'
        f'<td>{esc(o.get("stage"))}</td>'
        f'<td class="num">{esc(fmt_val(o.get("foundry"), "$") if o.get("foundry") else "—")}</td>'
        f'<td class="num">{esc(fmt_val(o.get("total"), "$") if o.get("total") else "—")}</td>'
        f'<td>{esc(", ".join(o.get("workloads") or []))}</td>'
        f'<td>{chip("Tagged", "ok") if o.get("taTagged") else chip("Not tagged", "warn")}</td></tr>'
        for o in opps
    )
    opp_table = (
        f'<table class="t"><thead><tr><th>Opportunity</th><th>Stage</th><th class="num">Foundry</th><th class="num">Total</th><th>Workloads</th><th>TA Program</th></tr></thead><tbody>{opp_rows}</tbody></table>'
        if opp_rows
        else '<p class="mut">No active MSX opportunities attached. Confirm pipeline and tag with <b>AI Apps GBB | Trusted Agents</b> once an opportunity opens.</p>'
    )

    st_cards = "".join(
        f'<div class="st-card"><b>{esc(s.get("name"))}</b><div>{esc(s.get("role"))}</div>'
        f'<div style="margin-top:5px">{chip(s.get("orgTag") or "Business", "org")} {chip(s.get("slot") or "", "soft")}</div></div>'
        for s in (aud.get("stakeholders") or [])
    )

    context_inner = (
        '<div class="grid2">'
        '<div class="card white"><div class="k">Customer Goals</div><ul class="tight">'
        + "".join(f"<li>{esc(g)}</li>" for g in (ctx.get("customerGoals") or []))
        + '</ul></div>'
        '<div class="card white"><div class="k">Pain Points &amp; Trust Blockers</div><ul class="tight">'
        + "".join(f"<li>{esc(p)}</li>" for p in (ctx.get("painPoints") or []))
        + '</ul></div>'
        '</div>'
        f'<h3>Stakeholder Map &amp; Enterprise Ownership Tags</h3><div class="stakeholders">{st_cards}</div>'
        f'<h3>Work IQ &amp; Meeting Notes Synthesis</h3>{disc_table}'
        f'<h3>MSX Pipeline &amp; Opportunities</h3>{opp_table}'
        '<p class="note">Sources used: ' + esc(" · ".join(ctx.get("sourcesUsed") or [])) + '. Confirm customer quotes before referencing externally.</p>'
    )

    # ---------------------------------------------------------------- 3. Platforms in Play & Compete
    stance_rows = "".join(
        f'<tr data-searchable><td><b>{esc(st.get("layer"))}</b></td>'
        f'<td>{chip(st.get("stance") or "LEAD", STANCE_CLASS.get(st.get("stance") or "", "st-lead"))}</td>'
        f'<td>{esc(st.get("play"))}</td></tr>'
        for st in (pos.get("competeStances") or [])
    )

    coex_rows = "".join(
        f'<tr data-searchable><td><b>{esc(p.get("name"))}</b><div class="mut">{esc(p.get("vendor"))}</div></td>'
        f'<td>{esc(p.get("plain"))}</td>'
        f'<td>{esc(p.get("governedAs"))}</td></tr>'
        for p in (analysis.get("platformCoexistence") or [])
    )

    acts_cards = "".join(
        f'<div class="act {esc((a.get("emphasis") or "later").lower())}">'
        f'<div class="ah"><span class="an">Act {a.get("act")} &middot; {esc(a.get("group"))}</span>'
        f'<b>{esc(a.get("name"))}</b>{chip(a.get("emphasis") or "Support", (a.get("emphasis") or "support").lower())}</div>'
        '<ul class="tight">' + "".join(f"<li>{esc(w)}</li>" for w in (a.get("why") or [])) + '</ul></div>'
        for a in (pos.get("recommendedActs") or [])
    )

    in_play_chips = "".join(chip(p, "ok") for p in (land.get("platformsInPlay") or [])) or chip("Confirm in discovery", "warn")
    excl_chips = "".join(chip(v, "soft") for v in (land.get("excludeVendors") or [])) or chip("None excluded", "soft")

    # Optional Databricks Surround & Expand callout when Databricks is in play
    dbx_surround = ""
    if "Azure Databricks" in (land.get("platformsInPlay") or []) or land.get("narrativeLead") in ("dbx", "dual"):
        sur = (kb.get("kit") or {}).get("surround") or {}
        plays_li = "".join(
            f'<li><b>{esc(pl.get("name"))}.</b> {esc(pl.get("say"))}</li>'
            for pl in (sur.get("plays") or [])
        )
        if plays_li:
            dbx_surround = (
                '<h3>Databricks Estate: Surround &amp; Expand Plays (Internal Only)</h3>'
                f'<div class="callout"><b>{esc(sur.get("line") or "Start from the business and AI outcome, then work back to the data.")}</b>'
                f'<ol class="tight">{plays_li}</ol></div>'
            )

    guard_li = "".join(f"<li data-searchable>{esc(g)}</li>" for g in (analysis.get("guardrails") or []))
    compete_inner = (
        '<div class="grid2">'
        f'<div class="card white"><div class="k">Platforms Detected in Play</div><div style="display:flex;flex-wrap:wrap;gap:6px">{in_play_chips}</div></div>'
        f'<div class="card white"><div class="k">Vendors Excluded From Customer Slides &amp; 3D Demo</div><div style="display:flex;flex-wrap:wrap;gap:6px">{excl_chips}</div>'
        '<p class="note">Automatically passed as <code>landscape.excludeVendors</code> to the 3D experience, the curated walkthrough and the workshop so irrelevant competitors never appear on customer deliverables.</p></div>'
        '</div>'
        '<h3>Competitive Stance Plays by Architectural Layer</h3>'
        f'<table class="t"><thead><tr><th style="width:24%">Layer</th><th style="width:16%">Stance</th><th>Play</th></tr></thead><tbody>{stance_rows}</tbody></table>'
        + (
            '<h3>Platform Agents as Governed Tools</h3>'
            f'<table class="t"><thead><tr><th style="width:24%">Platform</th><th style="width:34%">Role Today</th><th>How It Joins the Trusted Agent</th></tr></thead><tbody>{coex_rows}</tbody></table>'
            if coex_rows
            else ""
        )
        + dbx_surround
        + f'<h3>Acts 1–7 Priority Map</h3><div class="acts">{acts_cards}</div>'
        + '<div class="card warn-card"><div class="k">Ignite vNext Compete &amp; Customer-Safe Guardrails</div>'
        + f'<ul class="tight">{guard_li}</ul></div>'
    )

    # ---------------------------------------------------------------- 4. Proposed Top 4+ Trusted Agent Use Cases
    uc_blocks = []
    ordered_ucs = sorted(cands, key=lambda c: not bool(c.get("selected")))
    for idx, u in enumerate(ordered_ucs, 1):
        is_sel = bool(u.get("selected"))
        hm = u.get("heroMetric") or {}
        bp = u.get("businessPlugin") or {}
        skill_chips = "".join(chip(sk, "soft") for sk in (bp.get("skills") or []))
        vmap = u.get("valueMap") or []
        vmap_html = ""
        if vmap:
            vrows = "".join(
                f'<tr><td>{esc(r.get("pain"))}</td><td>{esc(r.get("how"))} {chip(r.get("act") or "", "soft") if r.get("act") else ""}</td><td>{esc(r.get("outcome"))}</td></tr>'
                for r in vmap
            )
            vmap_html = f'<table class="t"><thead><tr><th>Pain Today</th><th>How the Trusted Agent Solves It</th><th>Outcome &amp; Value</th></tr></thead><tbody>{vrows}</tbody></table>'
        ev_li = "".join(
            f'<li>{chip(e.get("source") or "Signal", "soft")} {esc(e.get("text"))}'
            + (f' <span class="mut">({esc(e.get("ref"))})</span>' if e.get("ref") else "")
            + '</li>'
            for e in (u.get("evidence") or [])
        )
        plugin_block = (
            '<div class="plugin-box">'
            f'<b>{esc(u.get("orgIqName") or (customer + " IQ"))} Business Plugin:</b> {esc(bp.get("name"))} &middot; '
            f'<b>Owner:</b> {esc(bp.get("owner"))} &middot; '
            f'<b>Reusable Tools:</b> {esc(u.get("toolboxName") or (customer + " Toolbox"))}'
            f'<div class="plugin-skills">{skill_chips}</div>'
            '</div>'
        )
        head_block = (
            f'<div class="uh"><span class="un">{idx}</span><b>{esc(u.get("title"))}</b>'
            + (chip("Selected Anchor Use Case", "ok") if is_sel else chip("Candidate Alternative", "soft"))
            + chip(f"~{u.get('runSeconds', 42)}s multi-step run", "soft")
            + chip(f"ID: {u.get('id')}", "soft")
            + '</div>'
            f'<p><b>Daily Decision:</b> {esc(u.get("dailyDecision"))}</p>'
            '<div class="kv3">'
            f'<div><span>Business Outcome</span>{esc(u.get("businessOutcome"))}</div>'
            f'<div><span>Technical Outcome</span>{esc(u.get("technicalOutcome"))}</div>'
            f'<div><span>Hero Metric (Validate)</span><b>{esc(hm.get("label"))}</b><br>{esc(hm.get("before"))} &rarr; {esc(hm.get("after"))}</div>'
            '</div>'
            + plugin_block
        )
        detail_block = (
            vmap_html
            + f'<p><b>Platforms Touched:</b> {esc(", ".join(u.get("platforms") or []))} &middot; <b>Lead Acts:</b> {esc(", ".join("Act " + str(a) for a in (u.get("actsFocus") or [])))}</p>'
            + (f'<div class="k">Account Evidence</div><ul class="tight">{ev_li}</ul>' if ev_li else "")
        )
        if is_sel:
            uc_blocks.append(f'<div class="uc chosen" data-searchable>{head_block}{detail_block}</div>')
        else:
            uc_blocks.append(
                f'<div class="uc" data-searchable>{head_block}<details><summary>Value map, platforms &amp; evidence</summary>{detail_block}</details></div>'
            )

    use_cases_inner = (
        f'<div class="ucs">{"".join(uc_blocks)}</div>'
        '<p class="note">Hero metric ranges are hypotheses to validate with business sponsors. Every candidate uses realistic multi-step orchestration runtimes (35–55s) and frames reuse through a <b>'
        + esc(sel.get("orgIqName") or f"{customer} IQ")
        + ' Business Plugin</b> backed by <b>'
        + esc(f"{customer} Toolbox")
        + '</b>. To promote an alternative use case, re-run <code>tadp_analyze.py --pick &lt;uc-id&gt; --confirmed</code>.</p>'
    )

    # ---------------------------------------------------------------- 5. Conversational Discovery Questions
    dqs = analysis.get("discoveryQuestions") or []
    q_tabs = [
        ("all", "All Questions"),
        ("CISO 5 Questions", "CISO 5 Questions"),
        ("Security", "Security"),
        ("Data", "Data"),
        ("Engineering", "Engineering"),
        ("Business", "Business"),
        ("Executive", "Executive"),
    ]
    q_tab_btns = "".join(
        f'<button type="button" class="tab{" on" if i == 0 else ""}" data-tab-val="{esc(val)}">{esc(lbl)}</button>'
        for i, (val, lbl) in enumerate(q_tabs)
    )
    q_cards = []
    q_plain_lines = []
    for i, q in enumerate(dqs, 1):
        tags = "|".join([q.get("category") or "", q.get("orgTag") or "", q.get("actRef") or ""])
        q_cards.append(
            f'<div class="qcard" data-tab-item="dq" data-tab-tags="{esc(tags)}" data-searchable>'
            f'<div class="qt">{i}. {esc(q.get("question"))}</div>'
            f'<div class="qm">{chip(q.get("cisoRef") or "", "soft")} {chip(q.get("actRef") or "", "support")} {chip(q.get("orgTag") or "Business", "org")} '
            f'<span><b>Listen for:</b> {esc(q.get("listenFor"))}</span></div>'
            '</div>'
        )
        q_plain_lines.append(f"{i}. [{q.get('cisoRef')} | {q.get('actRef')} | {q.get('orgTag')}] {q.get('question')}")

    discovery_inner = (
        f'<div class="tabs" data-tab-group="dq">{q_tab_btns}</div>'
        + "".join(q_cards)
    )
    pb_groups = pos.get("discoveryQuestions") if isinstance(pos.get("discoveryQuestions"), list) else []
    n_q = len(dqs)
    for g in pb_groups:
        items = []
        for q in g.get("questions") or []:
            n_q += 1
            items.append(
                f'<div class="qcard" data-searchable><div class="qt">{n_q}. {esc(q.get("q"))}</div>'
                + (f'<div class="qm">{chip(q.get("p"), "support")}</div>' if q.get("p") else "")
                + '</div>'
            )
            q_plain_lines.append(f"{n_q}. [{g.get('title')}] {q.get('q')}")
        if items:
            discovery_inner += f'<h3>{esc(g.get("title"))}</h3><p class="mut">{esc(g.get("subtitle"))}</p>' + "".join(items)
    discovery_inner += (
        f'<div class="copybox"><pre id="dqCopy" hidden>{esc(chr(10).join(q_plain_lines))}</pre>'
        '<button type="button" class="cp" data-copy="dqCopy">Copy conversational discovery pack</button></div>'
    )

    # ---------------------------------------------------------------- 6. Objections & Ignite Nov 2026 Status Cheat Sheet
    expected = {str(o.get("hear") or "") for o in (pos.get("objectionsToExpect") or [])}
    obj_list = list(pos.get("objectionsToPrepare") or [])
    have = {str(o.get("hear") or "") for o in obj_list}
    obj_list += [o for o in (pos.get("objectionsToExpect") or []) if str(o.get("hear") or "") not in have]
    obj_list.sort(key=lambda o: str(o.get("hear") or "") not in expected)
    obj_rows = "".join(
        f'<tr data-searchable><td><b>&ldquo;{esc(o.get("hear"))}&rdquo;</b>'
        + (f'<div style="margin-top:4px">{chip("Expected for this usage pattern", "warn")}</div>' if str(o.get("hear") or "") in expected else "")
        + '</td>'
        f'<td>{esc(o.get("reframe"))}</td>'
        f'<td>{esc(o.get("bring"))}</td>'
        f'<td class="mut">{esc(o.get("proof"))}</td></tr>'
        for o in obj_list
    )

    # Curated Ignite Nov 2026 GA / Preview / Frontier cheat sheet from kb-bundle
    nov_block = (kb.get("kit") or {}).get("nov2026") or {}
    nov_rows = nov_block.get("rows") or []
    st_tabs = (
        '<div class="tabs" data-tab-group="st">'
        '<button type="button" class="tab on" data-tab-val="all">All Capabilities</button>'
        '<button type="button" class="tab" data-tab-val="ga">GA</button>'
        '<button type="button" class="tab" data-tab-val="preview">Preview / Rolling Out</button>'
        '<button type="button" class="tab" data-tab-val="frontier">Frontier</button>'
        '</div>'
    )
    status_trs = []
    for r in nov_rows[:36]:
        st_val = str(r.get("status") or "")
        st_low = st_val.lower()
        bucket = "ga" if st_low == "ga" else "frontier" if "frontier" in st_low else "preview"
        status_trs.append(
            f'<tr data-tab-item="st" data-tab-tags="{bucket}" data-searchable>'
            f'<td><b>{esc(r.get("capability"))}</b>'
            + (f'<div class="mut">{esc(r.get("detail"))}</div>' if r.get("detail") else "")
            + f'</td><td>{status_chip(st_val)}</td><td>{esc(r.get("say"))}</td></tr>'
        )

    objections_status_inner = (
        '<h3>Objections to Prepare For</h3>'
        f'<table class="t"><thead><tr><th style="width:22%">You&rsquo;ll Hear</th><th style="width:28%">Reframe</th><th style="width:28%">Bring Them On</th><th>Proof / Lever</th></tr></thead><tbody>{obj_rows}</tbody></table>'
        f'<h3>Ignite November 2026 Status Cheat Sheet (GA vs. Preview vs. Frontier)</h3>'
        f'<p class="mut">Internal awareness only — never display raw GA/Preview labels on customer slides unless verified on Microsoft Learn for the customer&rsquo;s tenant and region. Status snapshot as of {esc(nov_block.get("asOf") or kb.get("asOf"))}.</p>'
        + st_tabs
        + f'<table class="t"><thead><tr><th style="width:34%">Capability</th><th style="width:16%">Status</th><th>Seller Framing</th></tr></thead><tbody>{"".join(status_trs)}</tbody></table>'
    )

    # ---------------------------------------------------------------- 7. Commercials, IP Plays & Workshop Bridge
    cplays = pos.get("commercialPlays") or {}
    gb = cplays.get("goBig") or {}
    fx = cplays.get("aiFlexPlan") or {}
    msx_tag = cplays.get("msxTagging") or {}
    comm_kb = kb.get("commercials") or {}
    gb_kb_levers = (comm_kb.get("goBig") or {}).get("levers") or []
    rec_levers = set(gb.get("levers") or [])

    lever_cards = "".join(
        f'<div class="lever{" on" if lv.get("k") in rec_levers else ""}">'
        f'<div class="lvv">{esc(lv.get("v"))}</div>'
        f'<div class="lvt">{esc(lv.get("t"))}</div>'
        f'<p>{esc(lv.get("d"))}</p>'
        + (chip("Lead lever", "ok") if lv.get("k") in rec_levers else chip("Check eligibility", "soft"))
        + '</div>'
        for lv in gb_kb_levers
    )

    stages = (kb.get("ipLibrary") or {}).get("stages") or []
    ip_recs = analysis.get("ipRecommendations") or []
    mcem_cols = "".join(
        '<div class="js">'
        f'<div class="jst">Stage {s.get("n")}</div>'
        f'<div class="jsm">{esc(s.get("mcem"))}</div>'
        f'<div class="mut">{esc(s.get("motion"))}</div>'
        + "".join(
            f'<div class="jsip">{esc(ip.get("name"))}</div>'
            for ip in ip_recs
            if s.get("n") in (ip.get("stages") or [])
        )
        + f'<div class="mut" style="margin-top:auto">Exit: {esc(s.get("exit"))}</div>'
        '</div>'
        for s in stages
    )

    ae_q_text = "\n".join(f"{i}. {q}" for i, q in enumerate(fx.get("aeCeQuestions") or [], 1))
    tag_req_text = msx_tag.get("requestText") or ""

    commercials_inner = (
        '<div class="grid2">'
        '<div class="card white">'
        '<div class="k">Foundry Go Big — Win the Workload</div>'
        f'<p class="big">{chip("Fit: " + str(gb.get("fit") or "Good"), "ok" if gb.get("fit") == "Strong" else "soft")}</p>'
        '<ul class="tight">' + "".join(f"<li>{esc(w)}</li>" for w in (gb.get("why") or [])) + '</ul>'
        '</div>'
        '<div class="card white">'
        '<div class="k">AI Flex Plan — Win the Commitment</div>'
        f'<p class="big">{chip("Fit: " + str(fx.get("fit") or "Possible"), "ok" if fx.get("fit") == "Strong" else "soft")} {chip("Path: " + str(fx.get("path") or "confirm"), "soft")}</p>'
        '<ul class="tight">' + "".join(f"<li>{esc(w)}</li>" for w in (fx.get("why") or [])) + '</ul>'
        f'<div class="copybox"><pre id="aeqCopy" hidden>{esc(ae_q_text)}</pre><button type="button" class="cp" data-copy="aeqCopy">Copy AE / CE sizing questions</button></div>'
        '</div>'
        '</div>'
        f'<h3>Go Big Levers (Credits First, Empowerment Only for Recurring Price Gaps)</h3><div class="levers">{lever_cards}</div>'
        f'<h3>MCEM Stage Mapping &amp; IP Plays ({esc(cplays.get("mcemStage"))})</h3><div class="jstrip">{mcem_cols}</div>'
        '<div class="grid2">'
        '<div class="card hero">'
        '<div class="k">2-Day Strategy Workshop Bridge</div>'
        f'<p>{esc(cplays.get("workshopBridge"))}</p>'
        '<p class="mut">Hand off <code>engagement-brief.json</code> directly to <code>trusted-agents-workshop-builder</code> to generate the workshop deck, Blueprint workbook, environment guide, prep guide, and post-workshop Blueprint.</p>'
        '</div>'
        '<div class="card white">'
        f'<div class="k">MSX Sales Program Tagging ({esc(msx_tag.get("program"))})</div>'
        f'<p>{esc(str(msx_tag.get("taggedCount", 0)))} of {esc(str(msx_tag.get("openFoundryCount", 0)))} open Foundry opportunities currently tagged.</p>'
        f'<div class="copybox"><pre id="msxCopy">{esc(tag_req_text)}</pre><button type="button" class="cp" data-copy="msxCopy">Copy MSX tagging request</button></div>'
        '</div>'
        '</div>'
        f'<p class="note">Commercial terms change frequently (snapshot as of {esc(cplays.get("asOf"))}). Verify incentives, CAF scope, and AI Flex Plan eligibility in EmpGuide and with Deal Desk / CE before quoting.</p>'
    )

    # ---------------------------------------------------------------- 8. Next-Skill Handoff Commands
    wt = brief.get("walkthrough") if isinstance(brief.get("walkthrough"), dict) else {}
    wt_cut = wt.get("audienceCut") or aud.get("primaryCut") or "exec"
    wt_min = wt.get("timeBudgetMinutes") or 30
    wt_acts = ", ".join(f"Act {a}" for a in (wt.get("focusActs") or [])) or "the lead acts"
    wt_models = ", ".join(str(m.get("name") if isinstance(m, dict) else m) for m in (wt.get("powerBiModels") or [])) or "none named yet"
    wt_stance = (wt.get("positioningStance") or {}).get("stance") or "discover"
    handoffs = [
        (
            "3D Experience (customer edition)",
            "trusted-agents-3d-experience",
            f"Build the customer-safe 7-Act 3D Trusted Agents Experience featuring {sel.get('title')} (~{sel.get('runSeconds', 42)}s realistic agent run, {sel.get('orgIqName')} Business Plugin & {customer} Toolbox), with the Microsoft Learn drawer built in and focused on {wt_acts}.",
            f'Run trusted-agents-3d-experience using engagement-brief.json for {customer} anchored on {sel.get("id")} ({sel.get("title")}); customer edition, Learn drawer focused on {wt_acts}.',
        ),
        (
            "Curated Walkthrough",
            "trusted-agents-curated-walkthrough",
            f"Curate the interactive walkthrough for {customer}: {wt_cut.upper()} cut in about {wt_min} minutes, proof moments on {wt_acts}, {wt_stance} stance, excluding {', '.join((land.get('excludeVendors') or [])[:4]) or 'none'}.",
            f'Run trusted-agents-curated-walkthrough using engagement-brief.json for {customer} (cut: {wt_cut}, {wt_min} min, proof moments: {wt_acts}, Power BI models: {wt_models}, use case: {sel.get("id")} ({sel.get("title")})).',
        ),
        (
            "2-Day Strategy Workshop",
            "trusted-agents-workshop-builder",
            f"Tailor the 2-Day Trusted Agents Strategy Workshop package for {customer} (workshop deck, Blueprint workbook, environment guide, prep guide, and post-workshop Blueprint) around {sel.get('title')}.",
            f'Run trusted-agents-workshop-builder using engagement-brief.json for {customer} to build the 2-day workshop kit around {sel.get("id")} ({sel.get("title")}).',
        ),
    ]
    handoff_cards = []
    for idx, (title, sk_name, desc, cmd) in enumerate(handoffs, 1):
        cid = f"hoCopy{idx}"
        handoff_cards.append(
            '<div class="hcard">'
            f'<div class="k">{esc(sk_name)}</div>'
            f'<h4>{esc(title)}</h4>'
            f'<p class="mut">{esc(desc)}</p>'
            f'<div class="copybox"><pre id="{cid}">{esc(cmd)}</pre><button type="button" class="cp" data-copy="{cid}">Copy handoff prompt</button></div>'
            '</div>'
        )

    proof_rows = "".join(
        f'<tr><td>Act {esc(str(pm.get("act")))}</td><td><code>{esc(pm.get("beat"))}</code></td><td>{esc(pm.get("moment"))}</td><td class="mut">{esc(pm.get("why"))}</td></tr>'
        for pm in (wt.get("proofMoments") or []) if isinstance(pm, dict)
    )
    fctx = wt.get("fabricContext") or {}
    wt_inner = (
        '<h3>Walkthrough Intent (pre-fills the curated walkthrough and the 3D Learn focus)</h3>'
        f'<p>{chip("Cut: " + str(wt_cut).upper(), "soft")} {chip(f"About {wt_min} min", "soft")} {chip("Focus: " + wt_acts, "soft")} '
        f'{chip("Stance: " + str(wt_stance), "soft")} {chip("Power BI models: " + wt_models, "soft")}</p>'
        + (f'<p class="mut">{esc(fctx.get("oneLakeJoin"))}. {esc(fctx.get("fabricIq"))}.</p>' if fctx.get("oneLakeJoin") else '')
        + (f'<table class="t"><thead><tr><th style="width:9%">Act</th><th style="width:14%">Beat</th><th style="width:40%">Proof moment</th><th>Why for this customer</th></tr></thead><tbody>{proof_rows}</tbody></table>' if proof_rows else '')
    ) if wt else ''

    handoff_inner = (
        f'<p>Your validated handoff artifact <code>engagement-brief.json</code> (schema <code>{esc(brief.get("schemaVersion"))}</code>) carries every account signal, stakeholder <code>orgTag</code>, vendor exclusion, and the selected <b>{esc(sel.get("orgIqName"))}</b> Business Plugin use case directly into the 3D experience, the curated walkthrough and the workshop with zero re-entry.</p>'
        f'<div class="handoff-grid">{"".join(handoff_cards)}</div>'
        + wt_inner
    )

    sections = [
        ("fit-read", "Executive Account Fit Read", "Executive Fit Read", "Propensity-style classification, estate signals, growth lenses, and gaps to confirm.", fit_read_inner),
    ]
    if has_pos:
        sections += [
            ("usage-read", "What Their Usage Tells Us", "What Their Usage Tells Us",
             "Learn first: what each usage signal measures, what it says about this customer, and how it shapes the positioning.", render_usage_read(ur, customer)),
            ("clarify", "Clarifying Questions: Ask What the Data Can't Tell You", "Clarifying Questions",
             "Gap-driven: one question for every signal that is absent, ambiguous or invisible to Azure consumption, with the play for each answer.",
             render_clarify(ur, ctx.get("openQuestions") or [])),
            ("positioning", f"How to Position for {customer}", "How to Position",
             "The archetype play chosen from the usage read: where to open, which stack layers to lead or coexist with, the first agent and the proof.",
             render_positioning(pos, customer)),
        ]
    sections += [
        ("context", "Context Synthesis", "Context Synthesis", "Consolidated intelligence from Work IQ (Teams meetings, chats, emails, docs), MSX pipeline, and stakeholder roles.", context_inner),
        ("compete", "Platforms in Play & Competitive Stance Plays", "Platforms & Compete", "Lead, Coexist, and Win-back plays aligned to Ignite vNext guardrails and vendor exclusions.", compete_inner),
        ("use-cases", "Proposed Top 4 Trusted Agent Use Cases", "Top 4 Use Cases", f"Tailored to {customer}'s business outcomes, {sel.get('orgIqName')} Business Plugin framing, and {customer} Toolbox reuse.", use_cases_inner),
        ("discovery", "Conversational Discovery Questions", "Discovery Questions", "Natural, human phrasing mapped to the CISO 5 Questions, Acts 1–7, and enterprise roles — never read as a script.", discovery_inner),
        ("objections-status", "Objection Handling & Ignite Nov 2026 Status Cheat Sheet", "Objections & Nov 2026 Status", "Account-matched reframes paired with an internal GA / Preview / Frontier capability reference.", objections_status_inner),
    ]
    if has_pos and isinstance(pos.get("commercialMotion"), dict):
        sections.append(("commercial-motion", "Commercial Motion (Internal, Dated)", "Commercial Motion",
                         "The propensity commercial-motion rules applied to what this account's input carries. Internal only; terms change, so verify before quoting.",
                         render_commercial_motion(pos["commercialMotion"])))
    sections.append(("commercials", "Commercials, IP Plays & 2-Day Workshop Bridge", "Commercials & IP Plays", "Foundry Go Big, AI Flex Plan, MCEM stage IP mapping, and MSX Sales Program tagging.", commercials_inner))
    if has_pos:
        sections.append(("call-log", "Call Log", "Call Log",
                         "Fill it in during or right after the call. Your read after the call feeds the next run of the analyzer.",
                         render_call_log(pos, ctx, aud, ur)))
    sections.append(("handoff", "Next-Skill Handoff Commands", "Next-Skill Handoff", "Launch the 3D experience, the curated walkthrough or the strategy workshop directly from your validated engagement-brief.json.", handoff_inner))

    nav_links_html = "".join(f'<a href="#{sid}">{i}. {esc(nav)}</a>' for i, (sid, _t, nav, _l, _h) in enumerate(sections, 1))
    body_html = "".join(section_html(sid, f"{i}. {title}", lede, inner) for i, (sid, title, _n, lede, inner) in enumerate(sections, 1))

    page_title = f"{customer} · Trusted Agents Discovery & Prep Guide (Microsoft Confidential)"
    nav_meta = f"{customer} · {slug}-discovery-prep-guide.html"

    rendered = template_text
    replacements = {
        "{{PAGE_TITLE}}": esc(page_title),
        "{{HERO_HTML}}": hero_html,
        "{{NAV_LINKS_HTML}}": nav_links_html,
        "{{NAV_META_TEXT}}": esc(nav_meta),
        "{{BODY_HTML}}": body_html,
    }
    for tok, val in replacements.items():
        rendered = rendered.replace(tok, val)
    return rendered


def check_shapes(brief, analysis) -> list[str]:
    """Fail before rendering, with the path and the expected shape, instead of a traceback halfway through the page.
    Texts where objects are expected (use-case evidence, value-map rows) are normalized, not refused."""
    errs: list[str] = []
    if not isinstance(brief, dict):
        return ["engagement-brief.json: expected a JSON object"]
    if not isinstance(analysis, dict):
        return ["analysis.json: expected a JSON object"]

    def need(obj, path, typ, name):
        if obj is not None and not isinstance(obj, typ):
            errs.append(f"{path}: expected {name}, got {type(obj).__name__}")
            return False
        return True
    for k in ("account", "audience", "landscape", "contextSummary", "selectedUseCase", "positioning", "usageRead", "walkthrough"):
        need(brief.get(k), k, dict, "an object")
    if need(brief.get("candidateUseCases"), "candidateUseCases", list, "a list of use-case objects"):
        for i, c in enumerate(brief.get("candidateUseCases") or []):
            if not isinstance(c, dict):
                errs.append(f"candidateUseCases[{i}]: expected an object, got {type(c).__name__}")
                continue
            ev = c.get("evidence")
            if isinstance(ev, (str, dict)):
                ev = [ev]
            if ev is not None and not isinstance(ev, list):
                errs.append(f"candidateUseCases[{i}].evidence: expected a list of {{text, source, ref}} objects, got {type(ev).__name__}")
            elif ev is not None:
                c["evidence"] = [e if isinstance(e, dict) else {"source": "seller", "text": str(e), "ref": ""} for e in ev if e not in (None, "")]
            vm = c.get("valueMap")
            if vm is not None and not isinstance(vm, list):
                errs.append(f"candidateUseCases[{i}].valueMap: expected a list of {{pain, how, act, outcome}} objects")
            elif vm:
                c["valueMap"] = [r if isinstance(r, dict) else {"pain": "", "how": str(r), "outcome": ""} for r in vm]
            for k, typ, name in (("heroMetric", dict, "{label, before, after}"), ("businessPlugin", dict, "{name, owner, skills[]}"),
                                 ("platforms", list, "a list"), ("actsFocus", list, "a list of act numbers")):
                need(c.get(k), f"candidateUseCases[{i}].{k}", typ, name)
    for k in ("stakeholders", "rolesInRoom"):
        need((brief.get("audience") or {}).get(k) if isinstance(brief.get("audience"), dict) else None, f"audience.{k}", list, "a list")
    est = analysis.get("estate")
    if need(est, "analysis.estate", dict, "an object") and est:
        for i, r in enumerate(est.get("rows") or []):
            if not isinstance(r, dict):
                errs.append(f"analysis.estate.rows[{i}]: expected an object")
    for k in ("discussions", "discoveryQuestions", "ipRecommendations", "platformCoexistence", "gaps"):
        if need(analysis.get(k), f"analysis.{k}", list, "a list"):
            if k != "gaps" and any(not isinstance(x, dict) for x in analysis.get(k) or []):
                errs.append(f"analysis.{k}: every item must be an object")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Render <slug>-discovery-prep-guide.html from engagement-brief.json and analysis.json")
    ap.add_argument("--brief", required=True, help="Path to engagement-brief.json")
    ap.add_argument("--analysis", required=True, help="Path to analysis.json")
    ap.add_argument("--out-dir", required=True, help="Output directory for <slug>-discovery-prep-guide.html")
    ap.add_argument("--kb", default=str(ASSETS / "kb-bundle.json"), help="Path to kb-bundle.json")
    ap.add_argument("--template", default=str(ASSETS / "prep-guide-template.html"), help="Path to prep-guide-template.html")
    args = ap.parse_args()

    for label, p in (("brief", args.brief), ("analysis", args.analysis), ("kb", args.kb), ("template", args.template)):
        if not Path(p).is_file():
            print(json.dumps({"ok": False, "error": f"Missing {label} file: {p}"}), file=sys.stderr)
            return 2

    try:
        brief = json.loads(Path(args.brief).read_text(encoding="utf-8-sig"))
        analysis = json.loads(Path(args.analysis).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "error": f"Invalid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    shape_errors = check_shapes(brief, analysis)
    if shape_errors:
        print(json.dumps({"ok": False, "error": "The brief or analysis does not match the expected shape (references/brief-schema-and-examples.md); nothing was rendered.",
                          "errors": shape_errors}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    kb = json.loads(Path(args.kb).read_text(encoding="utf-8"))
    tpl = Path(args.template).read_text(encoding="utf-8")

    html_doc = render_guide(brief, analysis, kb, tpl)
    slug = (brief.get("account") or {}).get("slug") or "customer"
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{slug}-discovery-prep-guide.html"
    out_file.write_text(html_doc, encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "file": str(out_file),
                "bytes": out_file.stat().st_size,
                "customer": (brief.get("account") or {}).get("customer"),
                "sections": html_doc.count('<section id="'),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

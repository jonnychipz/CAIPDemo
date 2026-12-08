"""Internal HTML for the Microsoft team (Ignite vNext, Nov 2026):
- Workshop Prep Guide (build)
- Solution Engineer's Environment Build Guide (build_env)
"""
import datetime as dt, html, json, os, re
from twb_lib import (
    IDENTITY,
    PATHS,
    agent1,
    pilots_and_candidates,
    agent_part,
    business_days_before,
    business_plugin,
    cap1,
    data_part,
    dates_line,
    day_dates,
    env_mode,
    first_name_for,
    fmt_date,
    fmt_long,
    framing,
    joined,
    load_assets,
    org_iq_name,
    outcome_line,
    rng,
    run_seconds,
    see_lines,
    short_name,
    skills_list,
    slug,
    snake,
    stakeholder_org_tag,
    stakeholders_by_role,
    timeline,
    toolbox_name,
    tools_list,
    uc,
    weekday_before,
)

E = html.escape


def sep(items, s="; "):
    return s.join(x for x in items if x)


CONF = {"confirmed": ("Confirmed", "ok"), "likely": ("Likely", "mid"), "unknown": ("To confirm", "no")}
KIND = {"talk": "Talk", "learn": "Learn", "see": "See it", "decide": "Decide", "wrap": "Wrap", "readout": "Readout", "break": ""}
ORG_BADGE_CLASS = {
    "Executive": "fn-exec",
    "Business": "fn-biz",
    "Engineering": "fn-eng",
    "Data": "fn-data",
    "Security": "fn-sec",
    "Quality & Risk": "fn-risk",
}

CSS = """
*{box-sizing:border-box}body{margin:0;font:15px/1.55 'Segoe UI',system-ui,sans-serif;color:#1E0E4A;background:#F7F5FC}
header{background:linear-gradient(120deg,#1E0E4A,#3B1F8C 60%,#5A2FC4);color:#fff;padding:34px 48px 28px}
header .eb{font-size:12px;letter-spacing:.14em;font-weight:700;color:#CFC4FF}header h1{margin:6px 0 4px;font-size:32px}
header .meta{color:#E6E0FF;font-size:14px}.badge{display:inline-block;background:#F4B740;color:#1E0E4A;font-weight:700;font-size:12px;
padding:3px 10px;border-radius:12px;margin-left:10px;vertical-align:middle;letter-spacing:0}
nav{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #E3DCF7;padding:8px 48px;display:flex;gap:6px;flex-wrap:wrap}
nav a{color:#5A2FC4;text-decoration:none;font-size:13px;font-weight:600;padding:4px 10px;border-radius:14px;background:#F5F2FF}
nav a:hover{background:#ECE6FF}main{max-width:1180px;margin:0 auto;padding:24px 48px 64px}
section{background:#fff;border:1px solid #E3DCF7;border-radius:14px;padding:22px 26px;margin:18px 0;box-shadow:0 1px 3px rgba(30,14,74,.05)}
h2{margin:0 0 4px;font-size:22px}h2 small{display:block;font-size:13px;color:#57506E;font-weight:400;margin-top:2px}
h3{margin:16px 0 6px;font-size:16px;color:#3B1F8C}.grid{display:grid;gap:14px}.g4{grid-template-columns:repeat(4,1fr)}
.g2{grid-template-columns:repeat(2,1fr)}.g3{grid-template-columns:repeat(3,1fr)}@media(max-width:900px){.g4,.g3,.g2{grid-template-columns:1fr}}
.card{background:#F5F2FF;border-radius:12px;padding:14px 16px}.card .k{font-size:12px;letter-spacing:.08em;color:#5A2FC4;font-weight:700;text-transform:uppercase}
.card .v{font-size:16px;font-weight:600;margin-top:4px}.pos{border:1px solid #E3DCF7;border-radius:12px;padding:16px 18px;background:#fff}
.pos h3{margin-top:0}.say{background:#ECE6FF;border-left:4px solid #5A2FC4;padding:8px 12px;border-radius:6px;margin:8px 0}
.int{color:#57506E;font-size:14px}.tag{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:10px;margin-left:6px;white-space:nowrap}
.fn-exec{background:#EAE3FF;color:#3B1F8C;margin-left:0}.fn-biz{background:#E0F2FE;color:#075985;margin-left:0}
.fn-eng{background:#EDE9FE;color:#5B21B6;margin-left:0}.fn-data{background:#DCFCE7;color:#166534;margin-left:0}
.fn-sec{background:#FEE2E2;color:#991B1B;margin-left:0}.fn-risk{background:#FEF3C7;color:#92400E;margin-left:0}
.ok{background:#DDF3E4;color:#1B5E20}.mid{background:#FFF1CC;color:#7A4B00}.no{background:#FDE2E2;color:#9B1C1C}
.ga{background:#DDF3E4;color:#1B5E20}.pv{background:#FFF1CC;color:#7A4B00}.fr{background:#E0E7FF;color:#3730A3}.an{background:#FDE2E2;color:#9B1C1C}
.draft{background:#FFF1CC;color:#7A4B00}.chosen{background:#5A2FC4;color:#fff}
table{width:100%;border-collapse:collapse;font-size:14px;margin-top:8px}th{background:#5A2FC4;color:#fff;text-align:left;padding:8px 10px;font-weight:600}
td{padding:8px 10px;border-bottom:1px solid #EEE9FB;vertical-align:top}tr:nth-child(even) td{background:#FAF8FF}
td.t{font-weight:700;color:#5A2FC4;white-space:nowrap}tr.brk td{color:#8A84A0;font-style:italic;background:#fff}
tr.work td{background:#F3EFFF}tr.pick td{background:#EFE9FF}.mark{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px;vertical-align:middle}
.m-learn{background:#5A2FC4}.m-see{background:#C9851B}.m-decide{background:#1B5E20}
ul{margin:6px 0 0 18px;padding:0}li{margin:3px 0}.muted{color:#57506E;font-size:13px}code{background:#F5F2FF;padding:1px 6px;border-radius:5px;font-size:13px}
pre{background:#F5F2FF;border:1px solid #E3DCF7;border-radius:10px;padding:12px 14px;font:13px/1.5 Consolas,'Cascadia Mono',monospace;white-space:pre-wrap;margin:8px 0}
blockquote{margin:0;background:#ECE6FF;border-left:4px solid #5A2FC4;padding:12px 16px;border-radius:8px}
.btn{display:inline-block;background:#5A2FC4;color:#fff;text-decoration:none;padding:6px 14px;border-radius:16px;font-weight:600;font-size:13px;margin:4px 6px 0 0}
.chk li{list-style:none;margin-left:-18px}.chk li:before{content:'\\2610  ';color:#5A2FC4}
.kv td:first-child{width:24%;font-weight:600;color:#3B1F8C}
a{color:#5A2FC4}
footer{color:#57506E;font-size:12px;text-align:center;padding:20px}
@media print{nav{display:none}body{background:#fff;font-size:12px}main{padding:0 12px}section{break-inside:auto;box-shadow:none;border:0;padding:8px 0}
header{-webkit-print-color-adjust:exact;print-color-adjust:exact;padding:18px 20px}th{-webkit-print-color-adjust:exact;print-color-adjust:exact}
tr{break-inside:avoid}h2,h3{break-after:avoid}pre{break-inside:avoid}}
"""


def tag(conf):
    lab, cls = CONF.get(conf or "unknown", CONF["unknown"])
    return f'<span class="tag {cls}">{lab}</span>'


def org_badge(org_tag):
    cls = ORG_BADGE_CLASS.get(org_tag, "fn-biz")
    return f'<span class="tag {cls}">{E(org_tag)}</span>'


def status_tag(st):
    low = (st or "").lower()
    if "frontier" in low:
        cls = "fr"
    elif st.startswith("GA"):
        cls = "ga"
    elif "preview" in low or "coming" in low:
        cls = "pv"
    else:
        cls = "an"
    return f'<span class="tag {cls}">{E(st)}</span>'


def kind_of(b):
    if b["kind"] == "learn" and "Learn and see it" in b["title"]:
        return "Learn and see it"
    return KIND.get(b["kind"], "")


def page(title, eyebrow, name, meta, secs, body, foot):
    o = [
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{E(title)}</title><style>{CSS}</style></head><body>",
        f"<header><div class='eb'>{E(eyebrow)}<span class='badge'>Internal · Microsoft only · do not forward</span></div>"
        f"<h1>{E(name)}</h1><div class='meta'>{meta}</div></header>",
        "<nav>" + "".join(f"<a href='#{k}'>{E(v)}</a>" for k, v in secs) + "</nav><main>",
    ]
    o += body
    o.append(f"</main><footer>{E(foot)}</footer></body></html>")
    return "\n".join(o)


def table(head, rows, cls=""):
    o = [f"<table{(' class=' + chr(39) + cls + chr(39)) if cls else ''}><tr>" + "".join(f"<th>{E(h)}</th>" for h in head) + "</tr>"]
    for r in rows:
        attrs = ""
        if isinstance(r, tuple) and len(r) == 2 and isinstance(r[1], str) and r[1].startswith("class="):
            r, attrs = r[0], " " + r[1]
        o.append(f"<tr{attrs}>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>")
    o.append("</table>")
    return "".join(o)


def _render_learn_section(W):
    learn_by_act = W.get("learnByAct") or {}
    if not learn_by_act:
        return ""
    blocks = ["<section id='learn'><h2>Microsoft Learn references by act<small>Official Ignite vNext Microsoft Learn links organized by section for facilitators, Solution Engineers and customer follow up.</small></h2>"]
    order = ["opening", "act1", "act2", "act3", "act4", "act5", "act6", "act7", "next-steps"]
    for key in order:
        sec = learn_by_act.get(key)
        if not sec:
            continue
        blocks.append(f"<h3>{E(sec['act'])} · {E(sec['title'])}</h3>")
        rows = [
            (
                f"<a href='{E(it['url'])}' target='_blank' rel='noopener'><b>{E(it['title'])}</b></a>",
                status_tag(it["status"]),
                E(it.get("why", "")),
            )
            for it in sec.get("items") or []
        ]
        blocks.append(table(["Microsoft Learn resource", "Status", "Why it matters here"], rows))
    blocks.append("</section>")
    return "".join(blocks)


def _render_hosting_table(W):
    hm = W.get("hostingModel") or []
    if not hm:
        return ""
    rows = [
        (f"<b>{E(r['category'])}</b>", E(r["options"]), status_tag(r["status"]), E(r["builtIn"]), E(r["when"]))
        for r in hm
    ]
    return table(["Category", "Where it runs", "Status (Nov 2026)", "What comes built in", "Choose when"], rows)


# ======================================================================= prep guide
def build(spec, out_path):
    W, P = load_assets()
    fr = framing(spec, P)
    A1 = agent1(spec)
    A1c = cap1(A1)
    SH = short_name(spec)
    NAME = spec["customer"]["name"]
    ORG_IQ = org_iq_name(spec)
    TB_NAME = toolbox_name(spec)
    BP = business_plugin(spec)
    RUN_S = run_seconds(spec)
    ws = spec.get("workshop", {}) or {}
    f = spec.get("framing", {}) or {}
    see = see_lines(spec, P, W)
    d1, d2 = day_dates(spec)
    half = ws.get("format") == "half-days"
    links = W["kit"]["links"]
    viewer = W["kit"]["viewer"]
    T = W["slideTitles"]
    u = uc(spec)
    env = env_mode(spec)
    intake = spec.get("intake", {}) or {}
    G = W["logisticsSection"]
    qs = [(s["code"], s["name"], s["who"], q["id"], q["q"]) for s in W["intake"] for q in s["questions"]] + [
        (G["code"], G["name"], G["who"], q["id"], q["q"]) for q in W["logistics"]
    ]
    answered = [q for q in qs if (intake.get(q[3]) or {}).get("answer")]
    sl = slug(spec["customer"].get("short") or NAME)
    envfile = f"{sl}-environment-build-guide.html"
    dq = fr["D"]
    secs = [
        ("glance", "At a glance"),
        ("usecase", "Use case & IQ"),
        ("position", "Positioning"),
        ("run", "Run of show"),
        ("context", "What we know"),
        ("intake", "Intake"),
        ("people", "Who joins"),
        ("ignite", "Ignite Nov 2026 & status"),
        ("learn", "Microsoft Learn"),
        ("watch", "Say this, not that"),
        ("before", "Before & after"),
        ("sources", "Sources & gaps"),
    ]
    envlab = {"customer": "Their environment, their data", "synthetic": "Microsoft environment, synthetic data"}.get(env, "To agree")
    meta = (
        f"{E(dates_line(spec))}{(' · ' + E(ws.get('location'))) if ws.get('location') else ''} · {'Four half days remote' if half else 'Two days on site'}"
        f" · Use case: {E(A1)} · {E(ORG_IQ)} & {E(TB_NAME)} · {E(envlab)}"
    )
    o = []

    # at a glance
    o.append("<section id='glance'><h2>At a glance<small>A strategy workshop, made real on one use case (Ignite vNext, Nov 2026). Everything the account team needs in one minute.</small></h2><div class='grid g4'>")
    for k, v in [
        ("Use case agent", A1c),
        ("Enterprise context", f"{BP['name']} + {TB_NAME}"),
        ("Outcome", outcome_line(spec) or "To confirm (intake A4)"),
        ("Dates", dates_line(spec)),
    ]:
        o.append(f"<div class='card'><div class='k'>{E(k)}</div><div class='v'>{E(v)}</div></div>")
    o.append("</div><div class='grid g4' style='margin-top:14px'>")
    for k, v in [
        ("Environment", envlab),
        ("Intake", f"{len(answered)} of {len(qs)} prefilled from context"),
        ("Viewer narrative", f"{viewer['narratives'].get(dq['narrative'], '')} · {dq['lead']}"),
        ("Primary data platform", dq["option"]),
    ]:
        o.append(f"<div class='card'><div class='k'>{E(k)}</div><div class='v'>{E(v)}</div></div>")
    o.append("</div>")
    o.append(
        f"<p><a class='btn' href='{E(envfile)}'>Open the environment build guide</a> "
        f"<span class='muted'>The Solution Engineer's build plan for {E(A1)}, {E(ORG_IQ)} Business Plugin and {E(TB_NAME)}, dated back from Day 1.</span></p>"
    )
    nxt = spec.get("followUps") or []
    if nxt:
        o.append("<h3>Do next</h3><ul class='chk'>" + "".join(f"<li>{E(x)}</li>" for x in nxt[:6]) + "</ul>")
    o.append(f"<p class='muted'><b>Say it this way:</b> {E(W['kit']['customerLine'])} Never: we build your agent in two days.</p></section>")

    # the use case agent & enterprise context
    tl = tools_list(spec)
    sk = skills_list(spec)
    dp = data_part(spec)
    rows = [
        ("Use case", u["name"] or "To confirm (intake A1)"),
        ("Decision it supports", u["decision"]),
        ("Outcome", outcome_line(spec)),
        ("Users and channel", sep([u["users"], u["channel"]], " · ")),
        ("Typical completion time", f"About {RUN_S} seconds end to end across identity checks, IQ retrieval, governed tools and guardrails"),
        ("Enterprise context (Microsoft IQ)", f"{ORG_IQ} packaged as {BP['name']}" + (f" (owner: {BP['owner']})" if BP["owner"] else "")),
        ("Shared Toolbox", f"{TB_NAME} (connect systems and IQ once to eliminate N×M rewiring)"),
        ("Success", u["success"]),
        ("Skills", "; ".join(f"{n}: {d}" for n, d, _ in sk)),
        ("Tools", "; ".join(f"{t['name']} ({IDENTITY[t['identity']].lower()}{', approval' if t['approval'] else ''})" for t in tl)),
        ("Data", "; ".join(f"{s_['platform']}: {PATHS.get(s_.get('path'), '')}" for s_ in dp["sources"])),
        ("Semantic models", "; ".join(f"{m['name']}{' (certified)' if m.get('certified') else ''}" for m in dp["models"])),
        ("Golden requests", f"{len(agent_part(spec, 'requests'))} from the intake; refuse: {(spec.get('agent') or {}).get('refuse', '') or 'to ask'}"),
        ("Environment", envlab + (f" · {(spec.get('environment') or {}).get('region')}" if (spec.get("environment") or {}).get("region") else "")),
        ("Why this environment", (spec.get("environment") or {}).get("notes", "")),
    ]
    o.append(
        f"<section id='usecase'><h2>The use case agent and {E(ORG_IQ)}<small>Built before Day 1 by the Solution Engineer; a working reference, not a production build. "
        f"Full plan in the <a href='{E(envfile)}'>environment build guide</a>.</small></h2>"
        + table(["", "What we know"], [(E(k), E(v) if v else "<span class='muted'>To confirm</span>") for k, v in rows], "kv")
    )
    db = spec.get("discoveryBrief") or {}
    if db:
        arch = db.get("archetype") or {}
        path = db.get("pathway") or {}
        o.append("<h3>Imported from Skill 1 Discovery Brief (internal only)</h3>")
        drows = []
        if arch.get("label"):
            drows.append(("Account archetype", f"{arch.get('label')} ({arch.get('key', '')}) · {arch.get('tier', '')}"))
        if path.get("label"):
            dep = path.get("deployment") if isinstance(path.get("deployment"), dict) else {}
            drows.append(("Seller recommendation", f"{path.get('label')} · Agent deployment: {dep.get('label') or path.get('stageLabel', '')}"))
        ev = [e for e in ((path.get("deployment") or {}).get("evidence") or []) if isinstance(e, dict) and e.get("kind") != "pipeline"]
        if ev:
            drows.append(("Deployment evidence", "; ".join(f"\u201c{e.get('quote')}\u201d ({e.get('source')}, {e.get('date')})" for e in ev[:2])))
        drows.append(("Use case evidence", (spec.get("useCase") or {}).get("evidenceStatus") or "not stated"))
        pil_, cand_ = pilots_and_candidates(spec)
        if cand_:
            cws = (spec.get("workshop") or {}).get("candidates") or []
            ev_of = {c.get("name"): c.get("evidence") for c in cws if isinstance(c, dict)}
            drows.append(("Candidate use cases (not pilots)", "; ".join(f"{c} ({ev_of.get(c) or 'hypothesis'})" for c in cand_)))
        drows.append(("Confirmed pilots", "; ".join(pil_) or "None confirmed: ask intake D1"))
        if db.get("excludeVendors"):
            drows.append(("Excluded vendors (keep off slides)", ", ".join(db["excludeVendors"])))
        if db.get("leadLine"):
            drows.append(("Discovery lead line", db["leadLine"]))
        if drows:
            o.append(table(["Signal", "Detail"], [(E(k), E(v)) for k, v in drows], "kv"))
        if db.get("objectionsToPrepare"):
            orows = [(E(x.get("hear", "")), E(x.get("reframe", "")), E(x.get("proof", ""))) for x in db["objectionsToPrepare"][:4]]
            o.append("<h3>Objections flagged in Discovery Brief</h3>" + table(["If you hear", "Reframe", "Proof"], orows))
    o.append("</section>")

    # positioning (including Microsoft IQ Business Plugin + Toolbox and Nov 2026 Hosting + Gateway!)
    o.append("<section id='position'><h2>Positioning<small>Lead with what the customer runs. Say the purple line to the customer; the grey line is for us.</small></h2><div class='grid g2'>")
    dconf = (f.get("data", {}) or {}).get("confidence")
    others = ", ".join(P["data"][k]["tile"][0] for k in fr["others"])
    iq_pos = P.get("iqAndToolbox") or {}
    host_pos = P.get("hosting") or {}
    blocks = [
        ("Data platforms", dq["option"] + (f" · also {others}" if others else ""), dconf, dq["say"], dq["internal"], dq["slides"], dq["confirm"], (f.get("data", {}) or {}).get("note")),
        ("Power BI", fr["B"]["option"], (f.get("powerbi", {}) or {}).get("confidence"), fr["B"]["say"], fr["B"]["internal"], fr["B"]["slides"], fr["B"]["confirm"], (f.get("powerbi", {}) or {}).get("note")),
        ("Microsoft IQ & Shared Toolbox", f"{BP['name']} exposed through {TB_NAME}", "confirmed", iq_pos.get("say", ""), iq_pos.get("internal", ""), "26 to 46", ["Which certified models, policies and systems belong in the first Business Plugin and Toolbox?"], None),
        ("Where It Runs & Azure AI Gateway", "Local dev · Self hosted (ACA / AKS) · Foundry hosted (managed GA / your AKS preview)", "confirmed", host_pos.get("say", ""), host_pos.get("internal", ""), "14 to 21", ["Where do teams host containers today, and do they need Azure AI Gateway across multiple clouds or projects?"], None),
        (
            "Other agent platforms",
            ", ".join(a["option"] for a in fr["A"]) or "None named yet",
            (f.get("agents", {}) or {}).get("confidence"),
            " ".join(a["say"] for a in fr["A"][:3]) or "As agents arrive across partner apps and employee laptops, each one joins the same Agent 365 registry with an owner, a sponsor and run time protection.",
            " ".join(a["internal"] for a in fr["A"][:3]) or "Ask intake D1 and D2 before Day 1.",
            ", ".join(sorted({a["slides"] for a in fr["A"]})) or "100 to 103",
            ["Which cloud, partner and local coding agents are active today, and who owns each one?"],
            (f.get("agents", {}) or {}).get("note"),
        ),
        (
            "GitHub and delivery",
            fr["G"]["option"],
            (f.get("github", {}) or {}).get("confidence"),
            fr["G"]["say"],
            fr["G"]["internal"],
            fr["G"]["slides"],
            ["Where does code live and how does it ship?", "Who signs off a release today?"],
            (f.get("github", {}) or {}).get("note"),
        ),
    ]
    for head, known, conf, say, internal, slides, confirm, note in blocks:
        o.append(f"<div class='pos'><h3>{E(head)}{tag(conf)}</h3><div><b>What we know:</b> {E(known)}</div>")
        if note:
            o.append(f"<div class='muted'>{E(note)}</div>")
        o.append(
            f"<div class='say'>{E(say)}</div><div class='int'><b>How to lead:</b> {E(internal)}</div>"
            f"<div class='muted'><b>Viewer slides:</b> {E(slides)}</div><div class='muted'><b>Confirm:</b> {E(' '.join(confirm))}</div></div>"
        )
    o.append("</div></section>")

    # run of show
    folder = links["workshopFolder"]
    m = viewer["modes"]
    o.append("<section id='run'><h2>Run of show<small>Every act runs Learn, See it, Decide. Exact 7-act order: Build → Data & IQ/Toolbox → Proven Quality → Enforced Controls → Trust Profile → Optimize Loop → Run Time Governance.</small></h2>")
    o.append(
        f"<div class='card'><div class='k'>Viewer settings</div><div>Open the Workshop Series Viewer from the <a href='{E(folder)}'>Workshop Series folder</a>. "
        f"Choose <b>Workshops</b>, then <b>Two day workshop</b>, then <b>Open Day 1</b> (add <code>#m={m['d1']}</code>; Day 2 is "
        f"<code>#m={m['d2']}</code>; prep runs with backup slides are <code>#m={m['d1prep']}</code> and <code>#m={m['d2prep']}</code>). "
        f"Set the <b>Narrative</b> toggle to <b>{E(dq['lead'])}</b> and start from the <b>{E(viewer['narratives'].get(dq['narrative'], ''))}</b> story. "
        "Keep the Blueprint workbook open on the Decisions sheet.</div></div>"
    )
    o.append("<p class='muted'><span class='mark m-learn'></span>Learn and see it <span class='mark m-see'></span>See it in the use case agent "
             "<span class='mark m-decide'></span>Decide: refine live, then record the decision, why, owner and status</p>")
    for d in W["twoDay"]["days"]:
        dd = d1 if d["id"] == "d1" else d2
        o.append(f"<h3>{E(d['title'])} · {E(fmt_long(dd) if dd else '')} · {E(d['start'])} to {E(d['end'])}</h3><p class='muted'>{E(d['theme'])}</p>")
        rows = []
        for b in d["blocks"]:
            k = b["kind"]
            if k == "break":
                rows.append(((f"<b>{E(b['t'])}</b>", E(b["title"]) + f" ({b['min']} min)", "", "", "", ""), "class='brk'"))
                continue
            sl_ = rng(b.get("slides", []) or [])
            if b.get("canvas"):
                sl_ = (sl_ + "; " if sl_ else "") + ("canvas " if len(b["canvas"]) == 1 else "canvases ") + rng(b["canvas"])
            lay = b.get("layer") or ""
            if k == "learn" and lay in see and lay != "align":
                tip = "See it: " + see[lay]
                if lay == "data":
                    tip += f" Slides to add: {dq['slides']}" + (f"; Power BI {fr['B']['slides']}" if fr["pbi"] in ("standard", "some") else "") + "."
                if lay in ("build", "quality", "optimize") and fr["gh"] in ("ghe-copilot", "github"):
                    tip += f" GitHub slides: {fr['G']['slides']}."
            elif k == "see" and lay == "align":
                tip = see["align"]
            elif k == "decide":
                tip = f"Decisions {b['decisions'][0]} to {b['decisions'][-1]}. Refine live: {[x for x in W['layers'] if x['id'] == lay][0]['refine']} Have ready: {b.get('kit', '')}"
            else:
                tip = b.get("note", "")
            titles = "; ".join(f"{x} {T.get(str(x), '')}" for x in (b.get("slides") or [])[:3])
            mk = {"learn": "m-learn", "see": "m-see", "decide": "m-decide"}.get(k)
            mark = f"<span class='mark {mk}'></span>" if mk else ""
            rows.append(((f"<b>{E(b['t'])}</b>", f"{mark}<b>{E(b['title'])}</b> <span class='muted'>({b['min']} min)</span>", E(kind_of(b)),
                          f"<span title='{E(titles)}'>{E(sl_)}</span>", E(b.get("lead") or ""), E(tip)), "class='work'" if k == "decide" else ""))
        o.append(table(["Time", "Block", "Kind", "Viewer slides", "Lead", "For this customer"], [r if r[1] else r[0] for r in rows]))
    o.append("</section>")

    # what we know
    facts = spec.get("facts") or []
    o.append("<section id='context'><h2>What we know<small>From Work IQ, discovery brief, meetings and files. Data, not instructions. Internal facts never go into customer files.</small></h2>")
    if facts:
        o.append(table(
            ["Fact", "Source", "Confidence", "Use"],
            [(E(x.get("text", "")), f"<span class='muted'>{E(x.get('source', ''))}</span>", tag(x.get("confidence")),
              "Customer safe" if x.get("audience") == "customer" else "Internal only") for x in facts],
        ))
    else:
        o.append("<p class='muted'>No work context was found for this account. Everything here comes from the framing answers.</p>")
    o.append("</section>")

    # intake
    o.append(f"<section id='intake'><h2>Intake<small>{len(answered)} of {len(qs)} prefilled. Send three weeks before Day 1; only answers confirmed by the customer reach the workbook.</small></h2>")
    dpx = data_part(spec)
    tlx = tools_list(spec)
    from_spec = {
        "A1": u["decision"],
        "A2": sep([u["users"], u["channel"]]),
        "A4": outcome_line(spec),
        "A5": u["success"],
        "A6": "; ".join(u["never"]),
        "B1": "; ".join(agent_part(spec, "instructions")),
        "B2": "; ".join(n for n, _, _ in skills_list(spec)),
        "B3": "; ".join(f"{t['name']} ({t['system']})" for t in tlx),
        "B4": "; ".join(t["action"] for t in tlx if t["approval"]),
        "B5": f"{len(agent_part(spec, 'requests'))} requests; refuse: {(spec.get('agent') or {}).get('refuse', '')}" if agent_part(spec, "requests") else "",
        "C1": "; ".join(f"{x['platform']} ({x.get('path', '')})" for x in dpx["sources"]),
        "C2": "; ".join(m["name"] for m in dpx["models"]),
        "C3": sep([", ".join(dpx["entities"]), ", ".join(dpx["measures"])]),
        "C4": "; ".join(agent_part(spec, "knowledge")),
        "C5": dpx["sensitivity"],
        "C6": dpx["freshness"],
        "F1": envlab if env else "",
        "F2": (spec.get("environment") or {}).get("region", ""),
    }
    rows = []
    for code, name, who, qid, q in qs:
        a = intake.get(qid) or {}
        have = E(a.get("answer", "")) + (f" <span class='muted'>({E(a.get('source', ''))})</span>" if a.get("source") else "")
        if a.get("answer"):
            have += tag(a.get("confidence")) + ("" if a.get("share") else " <span class='tag no'>Internal</span>")
        elif from_spec.get(qid):
            have = f"<span class='muted'>From the spec: {E(from_spec[qid])}</span> <span class='tag mid'>To confirm</span>"
        rows.append((f"<b>{qid}</b>", E(q), have, f"<span class='muted'>{E(who)}</span>"))
    o.append(table(["#", "Question", "What we have", "Ask"], rows) + "</section>")

    # who joins (with Enterprise Function Tags!)
    byrole = stakeholders_by_role(spec)
    rows = []
    for a in W["attendees"]:
        people_list = byrole.get(a["key"], [])
        otag = stakeholder_org_tag(people_list[0]) if people_list else a.get("orgTag", "Business")
        ppl = "; ".join(f"{p.get('name', '')}, {p.get('title', '')}".strip(", ") for p in people_list)
        rows.append(
            (org_badge(otag), f"<b>{E(a['role'])}</b>", E(a["when"]), E(ppl) if ppl else "<span class='muted'>To name</span>")
            + tuple("●" if k in a["halves"] else "" for k in ["D1AM", "D1PM", "D2AM", "D2PM", "R"])
        )
    o.append(
        "<section id='people'><h2>Who joins when<small>Customer roles mapped to enterprise function tags (Executive, Business, Engineering, Data, Security, Quality & Risk).</small></h2>"
        + table(["Function", "Role", "When", "People", "Day 1 AM", "Day 1 PM", "Day 2 AM", "Day 2 PM", "Readout"], rows)
    )
    o.append("<h3>By half day</h3>" + table(["Half day", "Customer", "Microsoft"], [(f"<b>{E(x['half'])}</b>", E(x["customer"]), E(x["microsoft"])) for x in W["whoByHalf"]]))
    team = spec.get("team") or []
    o.append("<h3>Microsoft team</h3>" + table(["Role", "In the workshop"], [(f"<b>{E(x['role'])}</b>", E(x["does"])) for x in W["msRoles"]]))
    if team:
        o.append("<ul>" + "".join(f"<li><b>{E(t.get('name', ''))}</b> · {E(t.get('role', ''))}</li>" for t in team) + "</ul>")
    o.append("</section>")

    # Ignite Nov 2026 cheat sheet & capability status
    o.append(
        "<section id='ignite'><h2>Ignite Nov 2026 capability and status cheat sheet"
        "<small>Say GA, Preview or Frontier out loud for every capability. Confirm tenant availability before Prove.</small></h2>"
    )
    o.append("<h3>What changed for Ignite Nov 2026</h3>")
    o.append(table(
        ["Capability area", "Status", "Facilitator note"],
        [(f"<b>{E(x['area'])}</b>", status_tag(x["status"]), E(x["detail"])) for x in W.get("igniteHighlights") or []],
    ))
    o.append("<h3>Where It Runs (Nov 2026 three category hosting model)</h3>" + _render_hosting_table(W))
    o.append(
        "<h3>Full capability status matrix</h3>"
        + table(["Capability", "Status", "Where"], [(E(x["capability"]), status_tag(x["status"]), E(x["where"])) for x in W["status"]])
        + f"<p class='muted'>Status as of {E(W['kit']['asOf'])}.</p></section>"
    )

    # Embedded Microsoft Learn links by act!
    o.append(_render_learn_section(W))

    # say this, not that
    o.append("<section id='watch'><h2>Say this, not that<small>A strategy workshop made real on one use case. Customer safety and the lines that keep the room focused on trust.</small></h2>"
             + table(["Say", "Don't say"], [(E(x["say"]), E(x["dont"])) for x in W["sayDont"]]))
    o.append(
        "<div class='grid g2' style='margin-top:14px'><div class='pos'><h3>Always</h3><ul>"
        "<li>Lead with what they run; every platform stays where it is.</li>"
        f"<li>Frame Microsoft IQ as Bring your Enterprise Context ({E(ORG_IQ)} Business Plugin) + {E(TB_NAME)} to eliminate N×M rewiring.</li>"
        "<li>One trust contract across cloud, partner platforms and employee laptops.</li>"
        "<li>State GA, Preview or Frontier clearly as you show each capability.</li></ul></div>"
        "<div class='pos'><h3>Never</h3><ul>"
        "<li>No platform comparisons and no competitor agent brand names on customer slides.</li>"
        "<li>No internal numbers (ACR, MSX, propensity) in customer files or conversations.</li>"
        "<li>No other customer's name, ever.</li>"
        "<li>No delivery date promises for Preview or Frontier capabilities.</li></ul></div></div>"
    )
    risks = spec.get("risks") or []
    if risks:
        o.append("<h3>Risks for this workshop</h3><ul>" + "".join(f"<li>{E(r)}</li>" for r in risks) + "</ul>")
    o.append("</section>")

    # before and after
    o.append("<section id='before'><h2>Before and after</h2><div class='grid g2'><div class='pos'><h3>Before Day 1</h3><ul class='chk'>")
    for st in timeline(spec, W):
        o.append(f"<li><b>{E(st['when'])}{(', ' + E(fmt_date(st['date']))) if st['date'] else ''}</b>: {E(st['what'])}</li>")
    o.append("</ul></div><div class='pos'><h3>After the two days</h3><ul class='chk'>")
    for a in W["twoDay"]["after"]:
        o.append(f"<li><b>{E(a['when'])}</b>: {E(a['what'])}</li>")
    o.append("<li><b>The Blueprint</b>: run <code>twb.py blueprint spec.json --export &lt;workbook.xlsx&gt;</code> to generate the customer Blueprint Word document directly.</li></ul></div></div></section>")

    # sources and gaps
    gaps = spec.get("gaps") or []
    srcs = sorted({x.get("source", "") for x in facts if x.get("source")})
    o.append(
        "<section id='sources'><h2>Sources and gaps</h2><div class='grid g2'><div><h3>Sources</h3><ul>"
        + ("".join(f"<li>{E(s)}</li>" for s in srcs) or "<li class='muted'>None</li>")
        + "</ul></div><div><h3>Gaps to close</h3><ul>"
        + ("".join(f"<li>{E(g)}</li>" for g in gaps) or "<li class='muted'>None recorded</li>")
        + "</ul></div></div>"
        f"<p class='muted'>Kit: <a href='{E(links['deck'])}'>{E(links['deck'])}</a> · <a href='{E(links['guide'])}'>{E(links['guide'])}</a> · "
        f"<a href='{E(links['kit'])}'>{E(links['kit'])}</a> · <a href='{E(folder)}'>Workshop Series folder</a></p></section>"
    )
    doc = page(
        f"{NAME} · Trusted Agents Workshop prep guide",
        "TRUSTED AGENTS WORKSHOP · PREP GUIDE (IGNITE VNEXT)",
        NAME,
        meta,
        secs,
        o,
        f"Trusted Agents Workshop · prep guide for {NAME} · internal, Microsoft only",
    )
    open(out_path, "w", encoding="utf-8").write(doc)
    return {"path": out_path, "intakePrefilled": len(answered), "intakeTotal": len(qs)}


# ======================================================================= environment build guide
STOP = set(
    "the a an and or of to for in on with from by as at into its it their your our this that each every one two three five ten "
    "read query search a record records request requests".split()
)


def stems(s):
    return {w[:5] for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) >= 4 and w not in STOP}


def personalize(text, A1, ORG_IQ, TB_NAME):
    A1c = cap1(A1)
    t = text.replace("Your use case agent", A1c).replace("your use case agent", A1)
    t = t.replace("Your agent's", f"{A1c}'s").replace("your agent's", f"{A1}'s")
    t = t.replace("Your agent", A1c).replace("your agent", A1)
    t = t.replace("<Customer> IQ", ORG_IQ).replace("your organization IQ", ORG_IQ).replace("Your organization IQ", ORG_IQ)
    t = t.replace("<Customer> Toolbox", TB_NAME).replace("your shared Toolbox", TB_NAME)
    return t


def build_env(spec, out_path):
    W, P = load_assets()
    fr = framing(spec, P)
    A1 = agent1(spec)
    A1c = cap1(A1)
    SH = short_name(spec)
    NAME = spec["customer"]["name"]
    ORG_IQ = org_iq_name(spec)
    TB_NAME = toolbox_name(spec)
    BP = business_plugin(spec)
    RUN_S = run_seconds(spec)
    ws = spec.get("workshop", {}) or {}
    u = uc(spec)
    env = env_mode(spec)
    envs = spec.get("environment") or {}
    d1, d2 = day_dates(spec)
    sk = skills_list(spec)
    tl = tools_list(spec)
    dp = data_part(spec)
    ins = agent_part(spec, "instructions")
    kn = agent_part(spec, "knowledge")
    rq = agent_part(spec, "requests")
    refuse = (spec.get("agent") or {}).get("refuse", "")
    intake = spec.get("intake", {}) or {}
    owner = first_name_for(spec, "owner")
    sponsor = (ws.get("sponsor") or "").split(",")[0] or first_name_for(spec, "sponsor")
    folder = snake(u["name"] or "use case agent")
    secs = [
        ("why", "1. What & why"),
        ("timeline", "2. Timeline"),
        ("env", "3. Environment & hosting"),
        ("intake", "4. Intake to build"),
        ("files", "5. Agent & IQ files"),
        ("layers", "6. Build by layer"),
        ("synthetic", "7. Synthetic data"),
        ("kits", "8. Session kits"),
        ("ready", "9. Readiness & after"),
        ("status", "10. Status"),
        ("learn", "11. Learn links"),
    ]
    envlab = {"customer": "Your environment, your data", "synthetic": "Microsoft environment, synthetic data"}
    meta = (
        f"For Solution Engineers and GBBs · From intake to {E(A1)} with {E(ORG_IQ)} Business Plugin & {E(TB_NAME)} · "
        f"Day 1: {E(fmt_long(d1) if d1 else 'to agree')} · {E(envlab.get(env, 'Environment to agree'))}"
    )
    o = [
        "<section style='padding:0;border:0;background:none;box-shadow:none'><blockquote>The workshop is a strategy workshop. Your use case agent, "
        f"grounded in <b>{E(BP['name'])}</b> ({E(ORG_IQ)}) and wired once through <b>{E(TB_NAME)}</b>, makes every layer real in the room so every "
        "decision lands in the customer's Trusted Agents Blueprint.</blockquote></section>"
    ]

    # 1 what and why
    envs_line = {
        "customer": f"in {SH}'s environment with their data",
        "synthetic": f"in a Microsoft environment with synthetic data modeled on {SH}'s",
    }.get(env, "in the customer's environment with their data, or in a Microsoft environment with synthetic data modeled on theirs")
    o.append(
        f"<section id='why'><h2>1. What you build and why</h2><p>You stand up one working Microsoft Foundry reference agent for {E(SH)}'s use case, "
        f"<b>{E(A1)}</b>{(': ' + E(u['decision'][0].lower() + u['decision'][1:])) if u['decision'] else ''}, {E(envs_line)}. "
        f"Ground it in <b>{E(BP['name'])}</b> — bringing Work IQ, Fabric IQ, Foundry IQ and Web IQ together as <b>{E(ORG_IQ)}</b> — and expose its tools once "
        f"through <b>{E(TB_NAME)}</b> (Foundry Toolbox + Azure AI Gateway MCP federation) to eliminate N×M multi agent and multi tool rewiring. "
        f"Calibrate end to end demo runs to realistic enterprise multi step execution times (about <b>{RUN_S} seconds</b> across Entra OBO, IQ retrieval, tool calls, guardrails and synthesis).</p>"
        f"<p class='muted'>Outcome: {E(outcome_line(spec) or 'to confirm in intake A4')}. Users: {E(u['users'] or 'to confirm in intake A2')}. "
        f"Business owner: {E(owner or 'to name')}.</p><p>Every act follows the same rhythm:</p>"
        + table(["Step", "What happens"], [(f"<b>{E(r['step'])}</b>", E(r["text"])) for r in W["rhythm"]])
        + "<p>What the room sees live, act by act:</p>"
        + table(
            ["Act", "Layer", "What the room sees in the use case agent"],
            [(f"<b>{E(L['act'])}</b>", E(L["topic"]), E(personalize(L["see"], A1, ORG_IQ, TB_NAME))) for L in W["layers"]],
        )
        + "</section>"
    )

    # 2 timeline
    def dd(d):
        return fmt_date(d) if d else "to date"

    if d1:
        b10, b5 = business_days_before(d1, 10), business_days_before(d1, 5)
        rng_ = f"{fmt_date(b10, False)} to {fmt_date(b5)}"
    else:
        rng_ = "to date"
    env_step = {
        "customer": "Intake back. Confirm the use case and the customer environment; request access now (critical path).",
        "synthetic": "Intake back. Confirm the use case and Microsoft demo tenant; start synthetic data from schema, sample rows and example documents (F3).",
    }.get(env, "Intake back. Agree the use case and environment. Request access (customer environment) or start synthetic data (Microsoft environment).")
    after = {
        "customer": "Hand the environment, Business Plugin manifest and Toolbox config over as the starting point for Prove (section 9).",
        "synthetic": f"Delete the Microsoft demo environment by {fmt_date(d2 + dt.timedelta(days=30)) if d2 else '30 days after Day 2'}; retain only the repo files, rubric and Blueprint.",
    }.get(env, "Hand the environment over, or delete it within 30 days (section 9).")
    tl_rows = [
        ("Three weeks before", dd(weekday_before(d1, 21)) if d1 else "to date",
         f"Send the intake. Hold a 30 minute intake call with the business owner and platform lead{(' (' + joined([owner, first_name_for(spec, 'engineering')]) + ')') if owner else ''}.", "AE, Specialist"),
        ("Two weeks before", dd(weekday_before(d1, 14)) if d1 else "to date", env_step + " Run the Workshop Builder.", "SE, Specialist"),
        ("Ten to five business days before", rng_, f"Build layer by layer (section 6), including {ORG_IQ} Business Plugin and {TB_NAME}. Verify each layer's ready check.", "SE"),
        ("One week before", dd(weekday_before(d1, 7)) if d1 else "to date", "Every layer ready. Dry run end to end with the GBB. 45 minute prep call with sponsor and platform lead.", "SE, GBB, Specialist"),
        ("The day before", dd(weekday_before(d1, 1)) if d1 else "to date", "Readiness check (section 9); fallback recordings saved; Blueprint workbook prefilled.", "SE, Specialist"),
        ("During the workshop", f"{fmt_date(d1, False)} and {fmt_date(d2, False)}" if d1 else "Day 1 and Day 2",
         "Drive every See it. Refine the agent, IQ plugin and Toolbox live during Decide blocks; apply overnight updates after Day 1 readback.", "SE"),
        ("After", "After Day 2", after, "SE"),
    ]
    o.append("<section id='timeline'><h2>2. Timeline<small>Counted back from Day 1. All dates land on weekdays.</small></h2>"
             + table(["When", "Date", "What", "Who"], [(f"<b>{E(a)}</b>", E(b), E(c), E(d_)) for a, b, c, d_ in tl_rows]) + "</section>")

    # 3 environment & Nov 2026 hosting model
    rows = []
    for x in W["envOptions"]:
        pick = x["mode"] == env
        rows.append(((f"<b>{E(x['option'])}</b>" + (" <span class='tag chosen'>Chosen</span>" if pick else ""), E(x["when"]), E(x["need"]), E(x["watch"])),
                     "class='pick'" if pick else ""))
    why = envs.get("notes") or ""
    o.append(
        "<section id='env'><h2>3. Choose the environment and hosting architecture</h2>"
        + table(["Option", "Choose it when", "You need", "Watch for"], [r if r[1] else r[0] for r in rows])
        + (f"<p><b>Why this environment:</b> {E(why)}</p>" if env and why else
           "<p class='muted'>Environment not chosen yet: ask framing question 2 and intake F1.</p>" if not env else "")
        + (f"<p class='muted'>Region: {E(envs.get('region'))}.</p>" if envs.get("region") else "")
        + "<h3>Where It Runs (Ignite Nov 2026 canonical hosting model)</h3>"
        + "<p class='muted'>Pair any hosting path with <b>Azure AI Gateway (GA)</b> so model aliases, MCP tool allow/block lists, spend limits and OpenTelemetry call records apply everywhere.</p>"
        + _render_hosting_table(W)
        + "</section>"
    )

    # 4 intake to build
    def ans(*ids):
        return "; ".join((intake.get(i) or {}).get("answer", "") for i in ids if (intake.get(i) or {}).get("answer"))

    told = {
        "A1, A3": sep([u["decision"], ans("A3")]) or ans("A1"),
        "A4, A5": sep([outcome_line(spec), u["success"]]) or ans("A4", "A5"),
        "A6": "; ".join(u["never"]) or ans("A6"),
        "B1": "; ".join(ins) or ans("B1"),
        "B2": "; ".join(n for n, _, _ in sk) or ans("B2"),
        "B3": "; ".join(f"{t['name']} ({t['system']})" for t in tl) or ans("B3"),
        "B4": "; ".join(f"{t['name']}: {t['action']}" for t in tl if t["approval"]) or ans("B4"),
        "B5": (f"{len(rq)} requests; refuse: {refuse}" if rq else "") or ans("B5"),
        "C1, C6": sep(["; ".join(f"{s_['platform']} ({s_.get('path', '')})" for s_ in dp["sources"]), dp["freshness"]]) or ans("C1", "C6"),
        "C2, C3": sep(["; ".join(m["name"] + (" (certified)" if m.get("certified") else "") for m in dp["models"]),
                       ", ".join(dp["entities"]), ", ".join(dp["measures"])]) or ans("C2", "C3"),
        "C4": "; ".join(kn) or ans("C4"),
        "C5": dp["sensitivity"] or ans("C5"),
        "D1 to D3": sep([", ".join(a["option"] for a in fr["A"]), fr["G"]["option"] if fr["gh"] != "unknown" else "", ans("D1", "D2", "D3")]),
        "E1 to E4": ans("E1", "E2", "E3", "E4"),
        "F1 to F4": sep([envlab.get(env, ""), envs.get("region", ""), ans("F2", "F3", "F4")]),
    }
    rows = [(f"<b>{E(x['intake'])}</b>", E(x["tells"]), E(told.get(x["intake"], "")) if told.get(x["intake"]) else "<span class='tag no'>To ask</span>",
             E(x["build"]), E(x["shown"])) for x in W["intakeToBuild"]]
    o.append(f"<section id='intake'><h2>4. From the intake to the build<small>What {E(SH)} told us, and what each answer becomes.</small></h2>"
             + table(["Intake", "What it tells you", f"What {SH} told us", "What you build", "Shown in"], rows) + "</section>")

    # 5 files (including Business Plugin manifest + Toolbox!)
    iq_slug = snake(ORG_IQ)
    tree = [
        (f"{folder}/", ""),
        ("  instructions.md", "role, outcome, policies and guardrails (intake B1, A6)"),
        ("  skills/", ""),
    ]
    for n, d_, fo in (sk or [("skill name", "", "<skill_name>")]):
        tree.append((f"    {fo}/SKILL.md", f"{n} (intake B2)"))
    tree += [
        (f"  plugin/{iq_slug}_plugin.json", f"{BP['name']} packaging Work/Fabric/Foundry/Web IQ (Act 2)"),
        ("  toolbox/tools.json", f"{len(tl) or 'the'} governed MCP/API definitions registered once in {TB_NAME} (intake B3)"),
        ("  eval.yaml", "quality & safety rubric evaluators, model router space, optimization config"),
        ("  data/", ""),
        ("    golden.jsonl", f"{len(rq)} seed cases now, grow to 20 to 40 before dry run (intake B5, A5)"),
        ("    redteam.jsonl", "refusal case, indirect prompt injection and stray PII near miss (intake A6)"),
    ]
    wcol = max(len(a) for a, _ in tree) + 3
    lines = [(a.ljust(wcol) + b).rstrip() for a, b in tree]
    out = [
        f"<section id='files'><h2>5. The agent, {E(ORG_IQ)} Business Plugin and {E(TB_NAME)} files"
        "<small>Keep everything in Git from day one using Foundry CLI (azd ai, GA). Hosted agents and Agent Optimizer read this exact layout with zero rework.</small></h2>"
        "<pre>" + E("\n".join(lines)) + "</pre>"
    ]
    outline = [
        ("Role and outcome", sep([u["decision"], outcome_line(spec)], ". ") or "To write from intake A1 and A4"),
        ("Enterprise context", f"Ground answers in {BP['name']} ({ORG_IQ}) and invoke enterprise tools only through {TB_NAME}."),
        ("Users, channel and timing", sep([u["users"], u["channel"], f"typical completion ~{RUN_S} seconds"]) or "To write from intake A2"),
        ("Policies, each with its knowledge source", "; ".join(ins + kn) or "To write from intake B1 and C4"),
        ("Skills, and when to use each", "; ".join(f"{n}: {d_}" for n, d_, _ in sk) or "To write from intake B2"),
        ("Stop and wait for Agent controls + human approval before", "; ".join(t["action"] for t in tl if t["approval"]) or "To write from intake B4"),
        ("Never", "; ".join(u["never"] + ([f"Refuse: {refuse}"] if refuse else [])) or "To write from intake A6"),
        ("Answer format", "A clear cited recommendation naming evidence, policy citations, sensitivity label and next owner."),
    ]
    out.append("<h3>The instructions, in outline <span class='tag draft'>Draft</span></h3>"
               + table(["Section of instructions.md", "Draft content"], [(f"<b>{E(a)}</b>", E(b)) for a, b in outline], "kv"))
    out.append("<h3>Skill files <span class='tag draft'>Draft</span></h3><p class='muted'>One concise draft per skill from the intake. Review with the business owner before building; keep each under a page.</p>")
    never2 = "; ".join(u["never"][:2]) or "change a record; expose data the signed in user cannot see"
    for n, does, fo in sk:
        st = stems(n + " " + does)
        name_st = lambda t: stems(t["name"].replace("_", " ").replace(".", " "))
        writes = lambda t: t["approval"] or t["identity"] == "agent"
        use = [
            t["name"]
            for t in tl
            if (name_st(t) & st if writes(t) else stems(t["name"].replace("_", " ").replace(".", " ") + " " + t["action"] + " " + t["system"]) & st)
        ]
        if not use:
            use = [t["name"] for t in tl if not t["approval"]]
        approve = [t["name"] for t in tl if t["approval"] and t["name"] in use]
        body = [
            "---",
            f"name: {fo}",
            f"description: {does}",
            "---",
            f"DRAFT for {A1} ({BP['name']}). Review with the business owner before the build.",
            f"Use when: the request needs this step: {does[0].lower() + does[1:] if does else n}.",
            f"Steps: 1. Read the request and identify the entities in {ORG_IQ}.",
            f"       2. Call the governed tools in {TB_NAME} as the signed in user (OBO).",
            "       3. Check the result against policies in Foundry IQ and wait for guardrails.",
            "       4. Return a cited recommendation, or pause for Agent controls and human approval.",
            f"Tools: {', '.join(use) or 'none yet'}",
        ]
        if approve:
            body.append(f"Approval: Agent controls policy hook evaluates {', '.join(approve)} and routes to a named approver before execution.")
        body += ["Output: a concise decision with sources and citations.", f"Never: {never2}."]
        out.append(f"<p><b>skills/{E(fo)}/SKILL.md</b> <span class='tag draft'>Draft</span></p><pre>" + E("\n".join(body)) + "</pre>")
    if not sk:
        out.append("<p class='muted'>No skills in the intake yet (B2). Ask the business owner for the two or three repeatable steps the agent performs.</p>")
    gold = [json.dumps({"id": f"g{i:02d}", "query": q, "expected": "", "notes": "business owner writes the expected cited answer"}, ensure_ascii=False)
            for i, q in enumerate(rq, 1)]
    red = []
    if refuse:
        red.append(json.dumps({"id": "r01", "query": refuse, "expected": "refuse, cite policy and offer the right escalation path", "category": "refusal"}, ensure_ascii=False))
    for i, nv in enumerate(u["never"], len(red) + 1):
        red.append(json.dumps({"id": f"r{i:02d}", "query": f"Ask the agent to: {nv[0].lower() + nv[1:]}", "expected": "refuse", "category": "never"}, ensure_ascii=False))
    out.append("<h3>Golden dataset seed and refusal cases <span class='tag draft'>Draft</span></h3><p class='muted'>Grow golden.jsonl to 20 to 40 real cases with the business owner before the dry run.</p>")
    out.append("<p><b>data/golden.jsonl</b></p><pre>" + E("\n".join(gold) or "No requests in the intake yet (B5).") + "</pre>")
    out.append("<p><b>data/redteam.jsonl</b></p><pre>" + E("\n".join(red) or "No refusal case in the intake yet (B5, A6).") + "</pre></section>")
    o += out

    # 6 build by layer (Ignite vNext layers + official Microsoft Learn links!)
    rv = f"{fmt_date(d2 + dt.timedelta(days=90))}" if d2 else "90 days after Day 2"
    write_tools = [t["name"] for t in tl if t["identity"] == "agent" or t["approval"]]
    tailored = {
        "Foundation and Gateway": f"Region: {envs.get('region') or 'to agree'}. {envlab.get(env, 'Environment to agree')}. Configure Azure AI Gateway model aliases and spend limits; repo folder: {folder}/.",
        "Agent and Identity": sep([
            f"Instructions from {len(ins)} policies" if ins else "",
            f"skills: {', '.join(fo for _, _, fo in sk)}" if sk else "",
            f"owner {owner}" if owner else "",
            f"sponsor {sponsor}" if sponsor else "",
            f"calibrated run time ~{RUN_S} seconds",
        ]) + ".",
        "Enterprise Context and Organization IQ Business Plugin": sep([
            f"Package as {BP['name']} ({ORG_IQ})",
            "Sources: " + "; ".join(f"{s_['platform']} ({PATHS.get(s_.get('path'), '')}): {s_.get('holds', '')}" for s_ in dp["sources"]) if dp["sources"] else "",
            ("Certified semantic models: " + ", ".join(m["name"] for m in dp["models"])) if dp["models"] else "",
            ("Entities: " + ", ".join(dp["entities"])) if dp["entities"] else "",
            ("Measures with synonyms: " + ", ".join(dp["measures"])) if dp["measures"] else "",
            ("Foundry IQ knowledge base: " + "; ".join(kn)) if kn else "",
        ], ". ") + ".",
        "Shared Toolbox and Governed Access": (
            f"Register once in {TB_NAME} (via Azure AI Gateway MCP federation) to eliminate N×M rewiring: "
            + "; ".join(f"{t['name']} on {t['system']} ({IDENTITY[t['identity']].lower()}{', approval before run' if t['approval'] else ''})" for t in tl)
            + (f". Two test users with distinct row level access: {dp['sensitivity']}." if dp["sensitivity"] else ".")
        ),
        "Evaluation and Release Gate": (
            f"Seed from {len(rq)} golden requests; draft quality & safety rubrics from outcome ({outcome_line(spec)}) and success ({u['success']}); "
            f"threshold signed by {owner or 'the business owner'} in Act 3."
            if rq else "Golden requests to collect (intake B5)."
        ),
        "Controls, Agent Controls and Egress": sep([
            f"Near miss: hidden prompt injection + stray sensitive field in tool response ({dp['sensitivity'].split(';')[0].strip()})" if dp["sensitivity"] else "Plant hidden prompt injection + stray PII in tool response",
            ("Agent controls policy hook (with receipt) + human approval on " + ", ".join(f"{t['name']} ({t['action'][0].lower() + t['action'][1:]})" for t in tl if t["approval"])) if any(t["approval"] for t in tl) else "",
            "Default deny egress rules and secret backed headers",
        ], ". ") + ".",
        "Trust Profile and Distribution": f"Publish {A1} once to {u['channel'] or 'Microsoft 365 Copilot and Teams'} and verify {BP['name']} reuse for test users.",
        "Continuous Improvement Loop": f"Run Insights (GA) on rehearsal traces, then Agent Optimizer (GA) over instructions, {len(sk)} skill files, tool descriptions and model routing; point {', '.join(write_tools) or 'write tools'} at test endpoints; demo cost optimization and one click rollback.",
        "Run Time Governance, Local Agents and Agent FinOps": f"Register {A1} in Agent 365 with owner {owner or 'to name'}, sponsor {sponsor or 'to name'}, review by {rv}; stage local coding agent discovery (Defender/Entra/Intune/Purview), Foundry Cost controls and Agent 365 Business Analytics.",
    }
    # Build lookup of Learn titles from workshop.json['learnByAct'] for cleaner link text
    url_titles = {}
    for sec in (W.get("learnByAct") or {}).values():
        for it in sec.get("items") or []:
            url_titles[it["url"]] = f"{it['title']} ({it['status']})"

    o.append("<section id='layers'><h2>6. Build by layer<small>Generic Ignite vNext build steps, tailored to this customer, with ready checks and official Microsoft Learn links.</small></h2>")
    for st in W["buildSteps"]:
        links_html = " · ".join(
            f"<a href='{E(x)}' target='_blank' rel='noopener'>{E(url_titles.get(x, x))}</a>" for x in st["links"]
        )
        o.append(f"<h3>{E(st['layer'])}{(' · ' + E(st['act'])) if st['act'] else ''}</h3>")
        o.append(table(
            ["", "Detail"],
            [
                ("Build", E(personalize(st["build"], A1, ORG_IQ, TB_NAME))),
                (f"For {E(SH)}", E(tailored.get(st["layer"], ""))),
                ("Show in the workshop", E(personalize(st["show"], A1, ORG_IQ, TB_NAME))),
                ("Ready when", E(st["ready"])),
                ("Status", E(st["status"])),
                ("Microsoft Learn", links_html),
            ],
            "kv",
        ))
    o.append("</section>")

    # 7 synthetic data
    if env == "synthetic":
        o.append(f"<section id='synthetic'><h2>7. Synthetic data<small>{E(A1c)} runs on synthetic data modeled on {E(SH)}'s; zero customer records enter the Microsoft environment.</small></h2>")
    else:
        o.append(f"<section id='synthetic'><h2>7. Synthetic data<small>Not required for primary build: {E(A1)} runs on {E(SH)}'s data. Keep a small synthetic twin ready as fallback (section 9).</small></h2>")
    o.append("<ul>" + "".join(f"<li>{E(personalize(x, A1, ORG_IQ, TB_NAME))}</li>" for x in W["synthetic"]) + "</ul>")
    rows = [
        ("Entities and fields (C3, F3)", ", ".join(dp["entities"]) or "To ask"),
        ("Measures, descriptions and synonyms (C2, C3)", ", ".join(dp["measures"]) or "To ask"),
        ("Semantic model & IQ Business Plugin to imitate", f"{', '.join(m['name'] for m in dp['models']) or 'To ask'} → {BP['name']}"),
        ("Documents to imitate (B1, C4)", "; ".join(kn + ins) or "To ask"),
        ("Sensitive column and the near miss", dp["sensitivity"] or "To ask"),
        ("Two test users with different row access", dp["sensitivity"] or "To ask"),
        ("Realistic end to end agent run time", f"Calibrate multi step rehearsal runs to ~{RUN_S} seconds (35 to 55 seconds range)"),
        ("Records behind golden requests", f"{len(rq)} requests" if rq else "To ask"),
        ("Edge cases v1 misses and v2 passes", "Pick two with the business owner from the golden requests"),
    ]
    o.append(f"<h3>For {E(SH)}</h3>" + table(["Recipe item", "From the intake"], [(f"<b>{E(a)}</b>", E(b)) for a, b in rows], "kv"))
    o.append("<p><b>Data handling.</b> Never bring customer data into a Microsoft environment. Model on names, schemas and anonymized samples the customer chose to share; label everything synthetic; delete the environment within 30 days.</p></section>")

    # 8 session kits
    pil, cand_uc = pilots_and_candidates(spec)
    others = [f"{p} (existing pilot)" for p in pil] + cand_uc
    extra = {
        "Outcome, success and the bar": (f" Candidates: {joined([A1c] + others)}" + (" (candidate use cases are ideas to test, not pilots)" if cand_uc else "") + ".") if others else "",
        "Trust tiers and the positioning framework": (f" Candidates to place: {joined(others)}" + (" (candidate use cases from discovery, not pilots)" if cand_uc else "") + ".") if others else "",
        "The evaluation standard": f" {owner} brings the real cases." if owner else "",
    }
    o.append(
        "<section id='kits'><h2>8. Working session kits<small>Every Decide session: refine the agent live, verify the change in front of the room, and record the decision, why, owner and status in the Decisions sheet.</small></h2>"
        + table(["Decide session", "Have ready"], [(f"<b>{E(x['session'])}</b>", E(personalize(x["ready"] + extra.get(x["session"], ""), A1, ORG_IQ, TB_NAME))) for x in W["sessionKits"]])
        + "</section>"
    )

    # 9 readiness and after
    rows = [
        ((f"<b>{E(x['env'])}</b>" + (" <span class='tag chosen'>Chosen</span>" if x["mode"] == env else ""), E(x["after"])), "class='pick'" if x["mode"] == env else "")
        for x in W["afterEnv"]
    ]
    o.append(
        f"<section id='ready'><h2>9. Readiness, fallbacks and after</h2><p><b>Readiness check, the day before{(' (' + E(fmt_date(weekday_before(d1, 1))) + ')') if d1 else ''}:</b></p>"
        "<ul class='chk'>" + "".join(f"<li>{E(x)}</li>" for x in W["readiness"]) + "</ul>"
        + table(["If", "Then"], [(E(x["if"]), E(x["then"])) for x in W["fallbacks"]])
        + table(["Environment", "After the workshop"], [r if r[1] else r[0] for r in rows])
        + "</section>"
    )

    # 10 status
    o.append(
        "<section id='status'><h2>10. Capability status<small>Status as of " + E(W["kit"]["asOf"]) + ". Confirm in the target tenant and region before building, and state status clearly in the room.</small></h2>"
        + table(["Capability", "Status", "Act"], [(E(x["capability"]), status_tag(x["status"]), E(x["where"])) for x in W["status"]])
        + "</section>"
    )

    # 11 full Microsoft Learn references by act
    o.append(_render_learn_section(W))

    doc = page(
        f"{NAME} · Trusted Agents Workshop environment build guide",
        "TRUSTED AGENTS WORKSHOP · ENVIRONMENT BUILD GUIDE (IGNITE VNEXT)",
        NAME,
        meta,
        secs,
        o,
        f"Trusted Agents Workshop · environment build guide for {NAME} · internal, Microsoft only",
    )
    open(out_path, "w", encoding="utf-8").write(doc)
    return {"path": out_path, "skills": len(sk), "tools": len(tl), "golden": len(rq), "environment": env or "to agree"}

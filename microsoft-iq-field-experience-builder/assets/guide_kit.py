"""Shared guide sections for the customer Demo Guide and the Seller Prep Guide.
The same Microsoft IQ story, rendered the same way in both guides: Foundry IQ from traditional RAG to agentic
retrieval, how the query is built, the value people have today with Microsoft 365 Copilot, runtime choices and
developer tools, and a Learn list readers can select and copy. Bundled unchanged in each standalone skill."""
import html
import json
import os
import re
from experience_contract import half_up, pattern_summary

HERE = os.path.dirname(os.path.abspath(__file__))
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
KS = {"sharepoint": ("SharePoint", "Indexed or remote"), "onelake": ("OneLake", "Indexed"), "blob": ("Azure Blob Storage", "Indexed"),
      "search": ("Search index", "Indexed"), "web": ("Web", "Remote"), "work": ("Work IQ", "Remote"), "fabric-agent": ("Fabric data agent", "Remote"),
      "ontology": ("Fabric IQ ontology", "Remote"), "mcp": ("MCP server", "Remote · MCP Server knowledge source")}
RT = {"prompt": "Prompt agent", "hosted": "Hosted agent", "copilot-studio": "Copilot Studio agent"}


_DATA = None


def _data(key, name):
    """The skill keeps its data in iqx-data.json (one companion file); a working copy with the separate files reads the same."""
    global _DATA
    if _DATA is None:
        p = os.path.join(HERE, "iqx-data.json")
        _DATA = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    if key in _DATA:
        return _DATA[key]
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def learn_catalog():
    return _data("learnCatalog", "learn-catalog.json")


def fq(s, cites=None):
    out = E(s or "")
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    return re.sub(r"\[(\d+)\]", lambda m: f'<span class="gk-n" title="{E((cites or [""] * 99)[int(m.group(1)) - 1] if cites and int(m.group(1)) <= len(cites) else "")}">{m.group(1)}</span>', out)


def ks_name(s):
    return s.get("name") or KS.get(s.get("kind"), (s.get("kind", ""), ""))[0]


def ks_mode(s):
    return "MCP Server knowledge source" if s.get("kind") == "mcp" else (s.get("mode") or KS.get(s.get("kind"), ("", ""))[1])


def _agents(D):
    ags = D["scenario"]["agents"]
    ids = (D.get("foundryIQ", {}).get("kb") or {}).get("sharedBy") or []
    by = {a["id"]: a for a in ags}
    L = [by[i] for i in ids if i in by]
    return L if len(L) > 1 else ags


def foundry_evolution(D):
    F = D["foundryIQ"]
    S = F.get("sources") or []
    n, A = len(S), len(_agents(D))
    cites = [s.get("cite", "") for s in S]
    mcp = [s for s in S if s.get("kind") == "mcp"]
    docs = [ks_name(s) for s in S if s.get("kind") in ("sharepoint", "blob", "onelake", "search")] or [ks_name(s) for s in S[:2]]
    rag = (F.get("compare") or {}).get("rag") or ""
    h = '<div class="gk-ev">'
    h += ('<div class="gk-lane rag"><p class="gk-k"><span>1</span>Traditional RAG</p><p class="gk-sub">A common pattern, not a product</p><ol class="gk-pipe">'
          f'<li><b>Documents copied out</b>{E(" · ".join(docs))}, exported on a schedule</li><li><b>One vector index for the app</b>Chunked and embedded; the source permissions stay behind unless rebuilt</li>'
          '<li><b>Top-k similar chunks</b>The same chunks for everyone who asks, unless the app filters them</li>'
          f'<li><b>An answer from whatever came back</b><span class="gk-q">{fq(rag)}</span></li></ol>'
          '<p class="gk-x">' + "".join(f"<span>✕ {E(x)}</span>" for x in ("One index for each app", "Copies go stale", "Permissions to rebuild in each app", "No plan for multi-part questions", "Citations to build yourself")) + "</p></div>")
    h += ('<div class="gk-lane bur"><p class="gk-k"><span>2</span>More sources, more burden</p><p class="gk-sub">Each agent wires every source itself</p><ol class="gk-calls">'
          + "".join(f'<li class="{"mcp" if s.get("kind") == "mcp" else ""}"><b>{E(ks_name(s))}</b>{"MCP tool call" if s.get("kind") == "mcp" else "Tool call"} · {E(s.get("subquery", ""))}</li>' for s in S)
          + f'</ol><p class="gk-m"><b>{n}</b> tool calls per question · <b>{n}</b> round trips · <b>{n}</b> permission checks in your code · ranking and citations in your code</p>'
          f'<p class="gk-mult"><b>{A} agents × {n} sources = {A * n} integrations</b> to secure, test and keep current, and {A} different answers to one question.</p></div>')
    h += ('<div class="gk-lane fiq"><p class="gk-k"><span>3</span>Foundry IQ</p><p class="gk-sub">One knowledge base, shared by every agent</p>'
          f'<p class="gk-kb"><b>Knowledge base <code>{E((F.get("kb") or {}).get("name", ""))}</code></b>{n} knowledge sources, indexed and remote · one retrieve call · reasoning effort {E(F.get("effort", "low"))}</p>'
          '<ul class="gk-fan">' + "".join(f'<li class="{"mcp" if s.get("kind") == "mcp" else ""}"><b>{E(ks_name(s))}</b>{E(ks_mode(s))} · as the caller</li>' for s in S) + "</ul>"
          f'<p class="gk-ans"><b>Merged, reranked, cited.</b> {fq(F.get("answer"), cites)}</p></div>')
    h += "</div>"
    rows = [("Integrations to build", f"{A} × {n}", "1 knowledge base"), ("Calls for each question", str(n), "1"), ("Citations", "None to check", "Every claim"),
            ("Access", "Lost in the copy", "As the caller"), ("Freshness", "Copies age", "Live and indexed sources")]
    h += '<div class="gk-dx">' + "".join(f"<div><span>{E(a)}</span><p><s>{E(b)}</s> → <b>{E(c)}</b></p></div>" for a, b, c in rows) + "</div>"
    if mcp:
        h += (f'<p class="gk-note"><b>{E(ks_name(mcp[0]))} joins as an MCP Server knowledge source.</b> An internal system with an MCP endpoint answers live at retrieval time, '
              'with no ingestion pipeline, next to the indexed and remote sources. MCP Server knowledge sources need low or medium reasoning effort.</p>')
    return h


def retrieve_request(F, q):
    kb = (F.get("kb") or {}).get("name", "knowledge-base")
    ef = q.get("effort") or F.get("effort") or "low"
    mcp = any(s.get("kind") == "mcp" for s in F.get("sources") or [])
    api = "2026-11-01-preview" if mcp else "2026-10-01"
    M = lambda s: f'<mark>{E(json.dumps(str(s))[1:-1])}</mark>'
    if ef == "minimal":
        body = f'{{\n  "intents": [\n    {{ "type": "semantic", "search": "{M(q["question"])}" }}\n  ],\n  "retrievalReasoningEffort": {{ "kind": "{M("minimal")}" }},\n  "outputMode": "extractiveData",\n  "includeActivity": true\n}}'
    else:
        body = (f'{{\n  "messages": [\n    {{ "role": "user",\n      "content": [ {{ "type": "text", "text": "{M(q["question"])}" }} ] }}\n  ],\n'
                f'  "retrievalReasoningEffort": {{ "kind": "{M(ef)}" }},\n  "outputMode": "extractiveData",\n  "includeActivity": true\n}}')
    return f"POST https://{{search-service}}.search.windows.net/knowledgebases('{M(kb)}')/retrieve?api-version={api}\nAuthorization: Bearer {{token}}\nContent-Type: application/json\n\n{body}"


def query_examples(D, uid="gkq"):
    F = D["foundryIQ"]
    S = F.get("sources") or []
    cites = [s.get("cite", "") for s in S]
    Q = F.get("queryExamples") or []
    if not Q:
        return ""
    kinds = {"lookup": "Look up", "missing": "Missing or conflicting", "restricted": "Restricted caller"}
    h = '<div class="gk-qs">'
    for i, q in enumerate(Q):
        used = [S[n - 1] for n in q.get("sourceIndexes") or [] if 1 <= n <= len(S)]
        h += (f'<div class="gk-qc"><p class="gk-qh"><span>{i + 1}</span>{E(q.get("label") or kinds.get(q.get("kind"), "Question"))}<em>reasoning effort {E(q.get("effort") or F.get("effort", "low"))}</em></p>'
              f'<p class="gk-qq">“{E(q["question"])}”</p><p class="gk-mut">{E(q.get("caller", ""))}{" · " + E(q["scope"]) if q.get("scope") else ""}</p>'
              '<p class="gk-t">Planned subqueries</p><ol class="gk-sq">' + "".join(f"<li>{E(x)}</li>" for x in q.get("subqueries") or []) + "</ol>"
              '<p class="gk-t">Knowledge sources reached</p><p class="gk-srcs">' + "".join(f'<span class="{"mcp" if s.get("kind") == "mcp" else ""}">{E(ks_name(s))} <i class="gk-n">{S.index(s) + 1}</i></span>' for s in used) + "</p>"
              f'<p class="gk-t">Cited answer</p><p>{fq(q.get("expected"), cites)}</p><p class="gk-t">Asked by someone without access</p><p class="gk-mut">{E(q.get("denied", ""))}</p>'
              f'<details class="gk-code"><summary><span>Retrieve request</span><em>Highlighted = set by this scenario</em><button type="button" class="gk-copy" data-gk-copy="{uid}{i}">Copy</button></summary><pre id="{uid}{i}">{retrieve_request(F, q)}</pre></details></div>')
    return h + "</div>"


def models_phrase(D):
    LS = ((D.get("iqx") or {}).get("estate") or {}).get("landscape") or {}
    M = [m.get("n") or m.get("name") for m in LS.get("models") or [] if isinstance(m, dict)] or [m.get("name") for m in (D.get("fabricIQ") or {}).get("models") or []]
    M = [re.sub(r"\s+semantic models?$", "", m or "", flags=re.I) for m in M if m]
    if not M:
        return "the Power BI semantic models people already trust"
    return f"the {M[0]} semantic model" if len(M) == 1 else "the " + ", ".join(M[:-1]) + f" and {M[-1]} semantic models"


def value_today(D):
    per = (D["meta"].get("persona") or {}).get("name")
    who = (per.split()[0] + " and the team") if per else "People"
    return ('<div class="gk-vt"><span class="gk-vtt">✓ Value you have today</span><div><b>Ask data questions in Microsoft Copilot, from the semantic models you already trust.</b>'
            f'<p>With a Microsoft 365 Copilot license, {E(who)} can ask in plain language in Copilot Chat and get answers from {E(models_phrase(D))}, with their own Power BI permissions, '
            'row-level security and sensitivity labels. Foundry agents can query the same models today through the Fabric IQ MCP server, as the person asking. Where those models are in place, there is nothing new to build to start; '
            'the agents in this demo then add the context and the actions around those numbers.</p></div></div>')


def runtimes(D):
    ags = D["scenario"]["agents"]
    by = {}
    for a in ags:
        by.setdefault(a.get("runtime"), []).append(a["name"])
    voice = ((D.get("experiences") or {}).get("voice") or {})
    vname = voice.get("agentName") or ("Voice agent" if voice else "")
    R = [("Prompt agent", "Configured in Foundry, no code to host", "Instructions, model, knowledge and toolbox tools. Choose it when configuration is enough.", by.get("prompt", [])),
         ("Hosted agent", "Your code, run by Foundry", "Agent Framework, LangGraph, the Copilot SDK or your own code, run by Foundry with its own identity, endpoint, scaling and tracing.", by.get("hosted", [])),
         ("Copilot Studio agent", "Low code, built and owned by a business team", "Makers build it in Copilot Studio and keep it current for their team, in the same flow as the Foundry agents.", by.get("copilot-studio", [])),
         ("Voice agent", "A prompt agent with real-time speech", "Voice Live handles speech in and out, interruptions and turn-taking for the same agent.", [vname] if vname else []),
         ("Your own app", "Models and tools through the Responses API", "Your application owns hosting and lifecycle and calls models and tools directly.", [])]
    rows = "".join(f'<tr><th scope="row">{E(t)}<span>{E(s)}</span></th><td>{E(w)}</td><td>{"".join(f"<i>{E(x)}</i>" for x in used) or "<em>Not used here</em>"}</td></tr>' for t, s, w, used in R)
    return (f'<div class="gk-tw"><table class="gk-rt"><thead><tr><th>Runtime</th><th>Choose it when</th><th>In this scenario</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="gk-dev"><b>Developer tools: the Foundry Dev Pack.</b> Build, test and deploy these agents from the editor and terminal: the Foundry CLI, the Microsoft Foundry skill for coding agents '
            'and editor integrations. It is developer tooling, not a runtime. Agent Framework, LangGraph and the Copilot SDK are harnesses that run inside a hosted agent or your own app, '
            'and a team of agents runs as a Microsoft Agent Framework workflow on a hosted agent (from 1 December 2026, Foundry no longer supports its visual workflow designer).</p>')


def learn_topics():
    return _data("learnTopics", "learn-topics.json")


def _canon(u):
    return re.sub(r"/+$", "", str(u or "").replace("/en-us/", "/", 1)).lower()


def _topic_of(it, topics, pins):
    cu = _canon(it["u"])
    for frag, k in pins.items():
        if frag in cu:
            return k
    kind, full, short = str(it.get("k", "")).lower(), " ".join([it.get("t", ""), it.get("c", ""), it.get("u", "")]).lower(), " ".join([it.get("t", ""), it.get("c", "")]).lower()
    for T in topics:
        if T.get("kinds") and kind in [str(z).lower() for z in T["kinds"]]:
            return T["k"]
    for T in topics:
        if T.get("re") and re.search(T["re"], short if T.get("on") == "t" else full, re.I):
            return T["k"]
    return "more"


def _kind(it):
    """The kind a reader sees in the guides: a learning path or a module rather than Training, a code sample rather than GitHub.
    Topics are set before this, from the catalog kind, so the grouping matches the demo."""
    u, t = str(it.get("u", "")).lower(), str(it.get("t", "")).lower()
    if "/training/paths/" in u:
        return "Learning path"
    if "/training/modules/" in u:
        return "Module"
    if re.search(r"youtube\.com/|youtu\.be/|/shows/", u):
        return "Video"
    if "/samples/" in u or ("github.com/" in u and "sample" in u + " " + t):
        return "Code sample"
    return it.get("k") or "Docs"


def learn_library_items(D):
    """Every Microsoft Learn and developer resource behind the demo: the How it works tab lists (defaults, then the demo's own)
    and the whole catalog, deduplicated and grouped by the Learn topics, the same grouping as the demo's export."""
    T = learn_topics(); topics, pins = T.get("topics", []), T.get("pin", {})
    try:
        lists = dict(_data("defaults", "iqx-defaults.json").get("learn") or {})
    except (OSError, ValueError):
        lists = {}
    lists.update(((D.get("iqx") or {}).get("learn")) or {})
    seen, out = {}, []
    def add(it):
        if not it or not it.get("u"):
            return
        c = _canon(it["u"])
        if c in seen:
            return
        o = {"t": it.get("t", ""), "u": it["u"], "k": it.get("k") or "Docs", "d": it.get("d", ""), "c": it.get("c", "")}
        o["topic"] = _topic_of(o, topics, pins); o["k"] = _kind(o); seen[c] = o; out.append(o)
    for X in lists.values():
        for it in (X or {}).get("items", []):
            add(it)
    for it in learn_catalog():
        add(it)
    return out, topics


def learn_library(D, uid="gkl", actions=True):
    """All the Learn resources as topic cards: select or clear a topic or a single page, and search. With actions (the Seller Prep
    Guide) the header also has Copy selected and Email selected; without (the Demo Guide) the learning plan's bar acts on the
    selection. Everything is selected until the reader takes it out; the choice is kept on this device and shared with the email
    composer and the learning plan."""
    items, topics = learn_library_items(D)
    by = {}
    for it in items:
        by.setdefault(it["topic"], []).append(it)
    cats = [t for t in topics if by.get(t["k"])]
    key = "gk-learn:" + D["meta"].get("customer", "") + ":" + D["meta"].get("useCase", "")
    kk = lambda k: re.sub("[^a-z]", "", str(k).lower())
    say = ("All are selected until you take them out; copy them, or email them with the agent blueprint and the build paths." if actions
           else "All are selected until you take them out; what you keep goes into the learning plan.")
    h = (f'<div class="gk-lib" id="{uid}" data-key="{E(key)}"><div class="gk-libh"><div class="gk-libs"><b>{len(items)} Microsoft Learn and developer resources in {len(cats)} topics</b>'
         f'<span>Everything behind the demo, grouped the same way as its How it works tabs. {say}</span></div>'
         '<input type="search" class="gk-libq" placeholder="Search the resources" data-gkq aria-label="Search the resources"><span class="gk-libn" data-gkn aria-live="polite"></span>'
         '<button type="button" class="gk-btn" data-gk-all="1">Select all</button><button type="button" class="gk-btn" data-gk-clear="1">Clear</button>'
         + ('<button type="button" class="gk-btn" data-gk-lcopy="1">Copy selected</button><button type="button" class="gk-btn pri" data-gk-mail="learn">Email selected</button>' if actions else '')
         + '</div><div class="gk-cats">')
    for t in cats:
        L = by[t["k"]]
        lid = f'{uid}-{kk(t["k"])}'
        h += (f'<div class="gk-cat" data-cat="{E(t["k"])}" data-t="{E(t["t"])}" data-d="{E(t.get("d", ""))}"><div class="gk-cath"><label class="gk-ck" title="Select or clear {E(t["t"])}"><input type="checkbox" data-gk-cat="{E(t["k"])}" checked aria-label="Select all in {E(t["t"])}"><span></span></label>'
              f'<button type="button" class="gk-catt" aria-expanded="false" aria-controls="{E(lid)}"><span class="gk-ct"><b>{E(t["t"])}</b><em>{E(t.get("d", ""))}</em></span><span class="gk-cn" data-gk-cn>{len(L)}</span><i aria-hidden="true"></i></button></div><div class="gk-cl" id="{E(lid)}">'
              + "".join(f'<label class="gk-li on" data-q="{E((x["t"] + " " + x["d"] + " " + x["k"] + " " + x["c"]).lower())}"><input type="checkbox" checked data-u="{E(x["u"])}" data-t="{E(x["t"])}" data-k="{E(x["k"])}" data-g="{E(t["t"])}" data-d="{E(x["d"])}">'
                        f'<span><b>{E(x["t"])}</b><em>{E(x["d"])}</em></span><i class="gk-lk k-{kk(x["k"])}">{E(x["k"])}</i><a href="{E(x["u"])}" target="_blank" rel="noopener noreferrer">Open</a></label>' for x in L)
              + '</div></div>')
    return h + '</div></div>'


MAIL_ICON = '<svg width="15" height="15" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="14" height="10.5" rx="1.8"/><path d="M3.5 6l6.5 5 6.5-5"/></svg>'


def _js(o):
    return json.dumps(o, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "\\u003c!--")


def mail_button(label="Email", tip="Choose what to send by email", aria=""):
    """The header Email button. tip is the tooltip; aria, when given, is the full accessible name (it starts with the label)."""
    return f'<button type="button" class="btn gk-mailb" data-gk-mail="all" aria-label="{E(aria or label)}" title="{E(tip)}">{MAIL_ICON}<span>{E(label)}</span></button>'


def mail_config(D, guide, note="", internal=(), focus=(), parts=None, title="", lede=""):
    """The email composer settings: the subject, an opening line, an optional note and the sections that stay inside Microsoft.
    focus: the items that lead every email, selected by default and in this order ({id, kind: learn | plan | sec, t, d, short,
    tag, subj}); every other section waits, unselected, under More from this guide. parts: for a focus section, the email text
    and HTML the builder wrote ({text, html, short, prompts}): full for copy and download, short for the mailto body. A
    [[gk-pre:<id>]] token in text or HTML takes the text of that <pre> on the page (the prompts), so nothing is embedded twice."""
    M = D.get("meta", {})
    cfg = {"subject": f'{M.get("customerShort") or M.get("customer", "")} · {M.get("useCase", "")} · {guide}',
           "intro": f'Prepared from the Microsoft IQ demo for {M.get("customer", "")}. The agents, people and records in the demo are illustrative.',
           "note": note, "internal": list(internal), "focus": [dict(f) for f in focus], "parts": parts or {}, "title": title, "lede": lede}
    return "<script>window.GK_MAIL = " + _js(cfg) + ";</script>"


def plan_bar():
    """The learning plan's action bar: export the plan as one standalone HTML file, copy it or email it. The counts follow the
    Learn selection on the page."""
    dl = '<svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3.5v9M6.2 9l3.8 3.8L13.8 9M4 15.5h12"/></svg>'
    cp = '<svg width="15" height="15" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"/><path d="M13 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/></svg>'
    return ('<div class="gk-plan"><div class="gk-planl"><p class="gk-plane">Your learning plan</p><b>One file your teams can open anywhere, share and print</b>'
            '<p>The topics in the order the demo shows them, why each matters and the resources you keep selected below, then learning paths by role, the Microsoft IQ Series, the certifications that fit and a 90-day plan.</p>'
            '<p class="gk-plann" data-gk-plann aria-live="polite"></p></div>'
            f'<div class="gk-plana"><button type="button" class="gk-pb pri" data-gk-plan="export">{dl}<span>Export the learning plan</span></button>'
            f'<div class="gk-plar"><button type="button" class="gk-pb" data-gk-plan="copy" aria-label="Copy the learning plan">{cp}<span>Copy</span></button>'
            f'<button type="button" class="gk-pb" data-gk-mail="plan" aria-label="Email the learning plan">{MAIL_ICON}<span>Email</span></button></div></div>'
            '<p class="gk-plans" data-gk-plans role="status" aria-live="polite"></p></div>')


def plan_config(data):
    """What the learning plan carries besides the Learn selection on the page (paths by role, the IQ Series and labs, the
    certifications, a 90-day plan), its title parts and the brand colors, for export, copy and email."""
    return "<script>window.GK_PLAN = " + _js(data) + ";</script>"

KIT_CSS = r"""
.gk-ev{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0}
.gk-lane{border:1.5px solid #e1dfdd;border-radius:14px;padding:12px 14px;background:#fff;break-inside:avoid}
.gk-lane.rag{border-color:#f3c3cb;background:linear-gradient(180deg,#fff7f8,#fff 40%)}.gk-lane.bur{border-color:#f4d7a6;background:linear-gradient(180deg,#fffaf0,#fff 40%)}.gk-lane.fiq{border-color:#d9d0f8;background:linear-gradient(180deg,#f7f4ff,#fff 40%)}
.gk-k{display:flex;align-items:center;gap:8px;margin:0;font-weight:700;font-size:15px}.gk-k span{width:24px;height:24px;border-radius:8px;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:12px}
.rag .gk-k span{background:#C4314B}.bur .gk-k span{background:#C27C0E}.fiq .gk-k span{background:#5B3FD0}
.gk-sub{margin:2px 0 8px;font-size:12px;color:#605e5c}
.gk-pipe,.gk-calls{margin:0;padding-left:18px;font-size:12.5px}.gk-pipe li,.gk-calls li{margin:0 0 6px}.gk-pipe b,.gk-calls b{display:block;color:#1b1a19}
.gk-calls li.mcp b:after,.gk-fan li.mcp b:after,.gk-srcs span.mcp:after{content:"MCP";margin-left:6px;font-size:9px;font-weight:800;letter-spacing:.06em;color:#fff;background:#7B5CD6;border-radius:999px;padding:1px 6px;vertical-align:1px}
.gk-q{display:block;margin-top:4px;padding:5px 8px;border-radius:8px;background:#faf9f8;color:#484644;font-size:12px}
.gk-x{display:flex;flex-wrap:wrap;gap:4px;margin:8px 0 0}.gk-x span{font-size:11px;font-weight:600;color:#a4262c;background:#fdecee;border:1px solid #f6c7cf;border-radius:999px;padding:1px 8px}
.gk-m{font-size:12px;color:#8a5a00;background:#fff8eb;border:1px solid #f4d7a6;border-radius:10px;padding:6px 9px;margin:8px 0 6px}.gk-mult{font-size:12px;border:1.5px dashed #e8b45a;border-radius:10px;padding:6px 9px;margin:0}
.gk-kb{background:linear-gradient(120deg,#2a1b72,#5B3FD0);color:#fff;border-radius:12px;padding:8px 10px;font-size:12px;margin:0 0 8px}.gk-kb b{display:block;font-size:12.8px}.gk-kb code{background:rgba(255,255,255,.16);border-radius:5px;padding:0 4px}
.gk-fan{list-style:none;margin:0 0 8px;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:5px}.gk-fan li{border:1px solid #e3dcf7;border-radius:9px;padding:5px 7px;font-size:11px;color:#605e5c}.gk-fan li b{display:block;color:#1b1a19;font-size:11.8px}
.gk-ans{font-size:12.3px;border:1.5px solid #d9d0f8;border-radius:10px;padding:7px 9px;margin:0}
.gk-n{display:inline-flex;align-items:center;justify-content:center;min-width:16px;height:16px;border-radius:8px;background:#EEEAFB;color:#4B2FB8;font-size:10px;font-weight:700;font-style:normal;padding:0 4px;vertical-align:1px}
.gk-dx{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;border:1px solid #e6e1f7;border-radius:12px;padding:8px 12px;margin:6px 0 10px}.gk-dx span{display:block;font-size:10px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#7a7574}.gk-dx p{margin:2px 0 0;font-size:12.5px}.gk-dx s{color:#a4262c}.gk-dx b{color:#107C41}
.gk-note{font-size:12.5px;background:#faf8ff;border:1px solid #d9d0f8;border-radius:10px;padding:8px 10px}
.gk-qs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0}
.gk-qc{border:1px solid #e6e1f7;border-radius:14px;padding:10px 12px;background:linear-gradient(180deg,#fbfaff,#fff 40%);break-inside:avoid;font-size:12.6px}
.gk-qh{display:flex;align-items:center;gap:7px;margin:0;font-weight:700;color:#4B2FB8}.gk-qh span{width:20px;height:20px;border-radius:50%;background:#5B3FD0;color:#fff;font-size:11px;display:inline-flex;align-items:center;justify-content:center}.gk-qh em{margin-left:auto;font-style:normal;font-weight:600;font-size:11px;color:#605e5c;background:#f3f2f1;border-radius:999px;padding:1px 8px}
.gk-qq{font-weight:700;color:#1b1a19;margin:6px 0 2px;font-size:13.2px}.gk-mut{color:#605e5c;font-size:12px;margin:0}
.gk-t{font-size:10.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:#7a7574;margin:10px 0 3px}
.gk-sq{margin:0;padding-left:18px}.gk-srcs{display:flex;flex-wrap:wrap;gap:5px;margin:0}.gk-srcs span{border:1px solid #e3dcf7;border-radius:8px;padding:2px 7px;font-size:11.5px;background:#fff}
.gk-code{margin-top:10px;border-radius:10px;overflow:hidden;background:#17152e;color:#e6e3ff;border:1px solid #2b2a4a}
.gk-code summary{list-style:none;display:flex;align-items:center;gap:8px;cursor:pointer;padding:7px 10px;font-weight:700;font-size:12px;background:linear-gradient(90deg,#2a1b72,#3d2a96)}
.gk-code summary::-webkit-details-marker{display:none}.gk-code summary:before{content:"\25B8";transition:transform .2s}.gk-code[open] summary:before{transform:rotate(90deg)}
.gk-code summary{min-width:0}.gk-code summary>span{white-space:nowrap;flex:none}.gk-code summary>em{flex:1 1 auto}.gk-code summary em{font-style:normal;font-weight:500;font-size:10.5px;color:#c9bff5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.gk-code pre{margin:0;padding:9px 11px;font:11.5px/1.55 Consolas,"Cascadia Mono",monospace;white-space:pre-wrap;word-break:break-word}
.gk-code mark,.gk-hl mark{background:rgba(255,213,74,.22);color:#FFE38A;border-radius:3px;padding:0 2px}
.gk-copy{margin-left:auto;border:1px solid rgba(255,255,255,.4);background:rgba(255,255,255,.12);color:#fff;border-radius:7px;font-size:11px;font-weight:700;padding:2px 9px;cursor:pointer}
.gk-copy.ok{background:#107C41;border-color:#107C41}
.gk-vt{display:flex;gap:12px;align-items:flex-start;border:1.5px solid #8fd1aa;background:linear-gradient(100deg,#e9f7ef,#f6fcf8 60%,#fff);border-radius:14px;padding:10px 14px;margin:8px 0 12px;break-inside:avoid}
.gk-vtt{flex:none;background:#107C41;color:#fff;font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;border-radius:999px;padding:3px 10px;margin-top:2px}
.gk-vt b{color:#0b4d2a;font-size:14px}.gk-vt p{margin:3px 0 0;font-size:13px}
.gk-tw{overflow-x:auto}.gk-rt{width:100%;border-collapse:collapse;font-size:12.8px}.gk-rt th,.gk-rt td{border-bottom:1px solid #edebe9;padding:7px 9px;text-align:left;vertical-align:top}.gk-rt thead th{font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:#7a7574}
.gk-rt tbody th span{display:block;font-weight:500;font-size:11.5px;color:#5B3FD0}.gk-rt i{font-style:normal;display:inline-block;background:#efeafd;color:#4B2FB8;border-radius:999px;padding:1px 8px;margin:0 4px 3px 0;font-size:11.5px}.gk-rt em{color:#8a8886}
.gk-dev{font-size:12.8px;border:1px dashed #b9a7f2;border-radius:10px;padding:8px 10px;background:#fff}
.gk-btn{border:1px solid #c8d6e8;background:#fff;color:#0b3a66;border-radius:8px;padding:4px 10px;font-size:12px;font-weight:600;cursor:pointer;font-family:inherit}.gk-btn:hover{border-color:#9fc2ea}.gk-btn.pri{background:#0F6CBD;border-color:#0F6CBD;color:#fff}.gk-btn:disabled{opacity:.45;cursor:not-allowed}.gk-btn.ok{background:#107C41;border-color:#107C41;color:#fff}.gk-btn:focus-visible{outline:2px solid #0F6CBD;outline-offset:2px}
.gk-lib{border:1px solid #dfe7f3;border-radius:16px;background:linear-gradient(180deg,#f6f9fe,#fff 50%);padding:12px 14px;margin:8px 0}
.gk-libh{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 12px}
.gk-libs{flex:1 1 100%;min-width:0;margin:0 0 2px}.gk-libs b{display:block;font-size:14px;color:#201f1e}.gk-libs span{display:block;font-size:12.3px;color:#605e5c;margin-top:1px;line-height:1.45}
.gk-libq{flex:1 1 220px;max-width:340px;border:1px solid #c8d6e8;border-radius:999px;padding:5px 12px;font:inherit;font-size:12.5px;min-width:0;background:#fff}.gk-libq:focus{outline:none;border-color:#0F6CBD;box-shadow:0 0 0 3px rgba(15,108,189,.16)}
.gk-libn{font-size:12px;font-weight:700;color:#0F6CBD;white-space:nowrap;margin-right:auto}
.gk-mailb{display:inline-flex;align-items:center;gap:6px}.gk-mailb svg{flex:none}
@media (max-width:560px){.gk-mailb span{display:none}.gk-mailb{padding-left:9px;padding-right:9px}}
.gk-cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:10px;align-items:start}
.gk-cat{--cc:#0F6CBD;border:1px solid #e3e8ef;border-radius:14px;background:#fff;overflow:hidden;break-inside:avoid;transition:border-color .15s ease,box-shadow .2s ease}
.gk-cat:hover{border-color:#cdd9ea}.gk-cat.open{grid-column:1/-1;border-color:color-mix(in srgb,var(--cc) 45%,#fff);box-shadow:0 8px 24px rgba(16,24,40,.07)}.gk-cat.hid{display:none}
:is(.gk-cat,.gk-mt)[data-cat=learning]{--cc:#5a3fae}:is(.gk-cat,.gk-mt)[data-cat=foundryiq]{--cc:#7B5CD6}:is(.gk-cat,.gk-mt)[data-cat=web]{--cc:#B07A00}:is(.gk-cat,.gk-mt)[data-cat=improve]{--cc:#0b6a5b}:is(.gk-cat,.gk-mt)[data-cat=trust]{--cc:#C4314B}:is(.gk-cat,.gk-mt)[data-cat=fabric]{--cc:#0d7a5f}:is(.gk-cat,.gk-mt)[data-cat=orchestration]{--cc:#8764B8}:is(.gk-cat,.gk-mt)[data-cat=tools]{--cc:#0F6CBD}:is(.gk-cat,.gk-mt)[data-cat=iq]{--cc:#0078D4}:is(.gk-cat,.gk-mt)[data-cat=build]{--cc:#33475b}:is(.gk-cat,.gk-mt)[data-cat=agents]{--cc:#0B556A}:is(.gk-cat,.gk-mt)[data-cat=models]{--cc:#605e5c}
.gk-cath{display:flex;align-items:flex-start;gap:10px;padding:10px 12px}
.gk-catt{flex:1;min-width:0;display:flex;align-items:flex-start;gap:10px;border:0;background:none;padding:0;text-align:left;cursor:pointer;font-family:inherit;color:inherit}.gk-catt:focus-visible{outline:2px solid var(--cc);outline-offset:3px;border-radius:6px}
.gk-ct{flex:1;min-width:0}.gk-ct b{display:flex;align-items:center;gap:7px;font-size:13.5px;color:#1b1a19}.gk-ct b:before{content:"";width:9px;height:9px;border-radius:3px;background:var(--cc);flex:none}.gk-ct em{display:block;font-style:normal;font-size:11.8px;color:#605e5c;margin-top:2px;line-height:1.4}
.gk-cn{flex:none;font-size:11px;font-weight:800;color:var(--cc);background:color-mix(in srgb,var(--cc) 12%,#fff);border-radius:999px;padding:2px 9px;white-space:nowrap}
.gk-catt>i{flex:none;width:7px;height:7px;margin:6px 2px 0;border-right:2px solid #8a8886;border-bottom:2px solid #8a8886;transform:rotate(-45deg);transition:transform .2s ease}.gk-cat.open .gk-catt>i{transform:rotate(45deg)}
.gk-cl{display:none;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:6px;padding:0 12px 12px}.gk-cat.open .gk-cl{display:grid}
.gk-ck{position:relative;display:inline-flex;width:18px;height:18px;flex:none;align-items:center;justify-content:center;margin-top:1px;cursor:pointer}
.gk-ck input{position:absolute;inset:0;opacity:0;margin:0;cursor:pointer;width:100%;height:100%}
.gk-ck span{width:16px;height:16px;border-radius:5px;border:1.6px solid #a8b8cc;background:#fff;position:relative;box-sizing:border-box;pointer-events:none;transition:background .15s ease,border-color .15s ease}
.gk-ck input:checked+span,.gk-ck input:indeterminate+span{background:var(--cc,#0F6CBD);border-color:var(--cc,#0F6CBD)}
.gk-ck input:checked+span:after{content:"";position:absolute;left:4px;top:1px;width:4px;height:8px;border-right:2px solid #fff;border-bottom:2px solid #fff;transform:rotate(45deg)}
.gk-ck input:indeterminate+span:after{content:"";position:absolute;left:3px;top:5.5px;width:7px;height:2px;background:#fff;border-radius:1px}
.gk-ck input:focus-visible+span{outline:2px solid var(--cc,#0F6CBD);outline-offset:2px}
.gk-li{display:flex;gap:8px;align-items:flex-start;border:1px solid #e3e8ef;border-radius:10px;background:#fff;padding:7px 9px;cursor:pointer;font-size:12.3px;transition:border-color .15s ease,background .15s ease}
.gk-li:hover{border-color:#b8cdea}.gk-li.on{border-color:color-mix(in srgb,var(--cc,#0F6CBD) 55%,#fff);background:color-mix(in srgb,var(--cc,#0F6CBD) 5%,#fff)}.gk-li.hid{display:none}
.gk-li input{margin:2px 0 0;accent-color:var(--cc,#0F6CBD);flex:none}
.gk-li>span{flex:1;min-width:0}.gk-li b{display:block;color:#201f1e}.gk-li em{display:block;font-style:normal;color:#605e5c;font-size:11.5px}.gk-li a{font-size:11px;font-weight:600;white-space:nowrap}
.gk-li:not(.on) b{color:#8a8886}
.gk-lk{flex:none;font-style:normal;font-size:9.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;border-radius:999px;padding:1px 7px;background:#e6f1fb;color:#0b5a99;white-space:nowrap}.gk-lk.k-certification{background:#efeafd;color:#5a3fae}.gk-lk.k-training{background:#e3f6f0;color:#0b6a5b}.gk-lk.k-blog{background:#fff4ce;color:#6b4a00}.gk-lk.k-github{background:#f0f0f0;color:#24292f}.gk-lk.k-developertools{background:#e8f4f7;color:#0B556A}.gk-lk.k-learningpath,.gk-lk.k-module{background:#e3f6f0;color:#0b6a5b}.gk-lk.k-codesample{background:#f0f0f0;color:#24292f}.gk-lk.k-video{background:#fde7e9;color:#a4262c}
.gk-mdb{position:fixed;inset:0;background:rgba(17,24,39,.42);z-index:900;opacity:0;pointer-events:none;transition:opacity .2s ease}.gk-mdb.on{opacity:1;pointer-events:auto}
.gk-md{position:fixed;z-index:901;top:50%;left:50%;transform:translate(-50%,-46%);width:min(860px,94vw);max-height:88vh;display:flex;flex-direction:column;background:#fff;border-radius:16px;box-shadow:0 30px 80px rgba(0,0,0,.3);overflow:hidden;opacity:0;visibility:hidden;transition:opacity .2s ease,transform .25s cubic-bezier(.2,.8,.2,1),visibility 0s linear .25s}
.gk-md.on{opacity:1;visibility:visible;transform:translate(-50%,-50%);transition:opacity .2s ease,transform .25s cubic-bezier(.2,.8,.2,1),visibility 0s}
.gk-mdh{display:flex;gap:12px;align-items:flex-start;padding:16px 18px 12px;border-bottom:1px solid #edebe9}
.gk-mdi{flex:none;width:38px;height:38px;border-radius:12px;background:var(--brand,#0F6CBD);color:#fff;display:flex;align-items:center;justify-content:center}
.gk-mdh>div{flex:1;min-width:0}.gk-mdh>div>b{display:block;font-size:16px;color:#1b1a19}.gk-mdh>div>span{display:block;font-size:12.3px;color:#605e5c;line-height:1.45}
.gk-mdx{border:0;background:none;font-size:22px;line-height:1;cursor:pointer;color:#605e5c;border-radius:8px;padding:2px 7px}.gk-mdx:hover{background:#f3f2f1}
.gk-mdy{overflow:auto;padding:12px 18px}
.gk-mto{display:flex;align-items:center;gap:8px;margin:0 0 12px}.gk-mto label{font-size:12px;font-weight:700;color:#484644}.gk-mto input{flex:1;border:1px solid #c8c6c4;border-radius:8px;padding:6px 9px;font:inherit;font-size:12.5px}.gk-mto input:focus{outline:none;border-color:var(--brand,#0F6CBD);box-shadow:0 0 0 3px rgba(15,108,189,.15)}
.gk-mnote{margin:0 0 12px;font-size:12.2px;color:#8a5a00;background:#fff8eb;border:1px solid #f4d7a6;border-radius:10px;padding:7px 10px}
.gk-mg{margin:0 0 12px}.gk-mgh{display:flex;align-items:center;gap:8px;margin:0 0 5px}.gk-mgh b{font-size:10.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:#7a7574}.gk-mgh button{border:0;background:none;color:var(--brand,#0F6CBD);font:inherit;font-size:11.5px;font-weight:600;cursor:pointer;padding:0}
.gk-ms{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:5px}
.gk-mi{display:flex;align-items:center;gap:8px;border:1px solid #e3e8ef;border-radius:10px;padding:6px 9px;cursor:pointer;font-size:12.5px;color:#1b1a19;transition:border-color .15s ease,background .15s ease}
.gk-mi.on{border-color:color-mix(in srgb,var(--brand,#0F6CBD) 55%,#fff);background:color-mix(in srgb,var(--brand,#0F6CBD) 5%,#fff)}
.gk-mi input{accent-color:var(--brand,#0F6CBD);margin:0;flex:none}.gk-mi .t{flex:1;min-width:0;overflow-wrap:anywhere}.gk-mi .n{flex:none;font-size:10.5px;font-weight:800;color:#605e5c;background:#f3f2f1;border-radius:6px;padding:0 6px}.gk-mi .x{margin-left:auto;font-size:9.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:#8a5a00;background:#fff4ce;border-radius:999px;padding:1px 7px}
.gk-mdf{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:12px 18px;border-top:1px solid #edebe9;background:#fafbfd}
.gk-mdn{margin-left:auto;font-size:12px;color:#605e5c}
.gk-mds{flex-basis:100%;margin:0;font-size:12px;color:#107C41}.gk-mds:empty{display:none}
.gk-mfs{display:flex;flex-direction:column;gap:8px;margin:0 0 12px}
.gk-mfl{border:1px solid color-mix(in srgb,var(--brand,#0F6CBD) 24%,#fff);background:linear-gradient(180deg,color-mix(in srgb,var(--brand,#0F6CBD) 6%,#fff),#fff 150px);border-radius:14px;padding:12px 12px 10px}
.gk-mflh{display:flex;align-items:flex-start;gap:10px}.gk-mflh .gk-ck{--cc:var(--brand,#0F6CBD)}.gk-ckb{width:20px;height:20px;margin-top:2px}.gk-ckb span{width:18px;height:18px}
.gk-mflt{flex:1;min-width:0}.gk-mflt>b{display:flex;align-items:center;flex-wrap:wrap;gap:5px 8px;font-size:15px;color:#1b1a19;line-height:1.3}.gk-mflt>span{display:block;font-size:12.3px;color:#605e5c;line-height:1.45;margin-top:2px}
.gk-mflt .n,.gk-mfc .n{flex:none;font-size:10.5px;font-weight:800;color:#605e5c;background:#f3f2f1;border-radius:6px;padding:0 6px;line-height:1.6}
.gk-tag{font-size:9.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#fff;background:var(--brand,#0F6CBD);border-radius:999px;padding:2px 8px;white-space:nowrap}
.gk-mflb{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:8px 0 0 30px}.gk-mfln{font-size:12px;font-weight:700;color:var(--brand-d,#0F6CBD);margin-right:auto}
.gk-mts{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px;margin:8px 0 0 30px}.gk-mfl.off .gk-mts,.gk-mfl.off .gk-mflb{opacity:.5}
.gk-mt{--cc:#0F6CBD;border:1px solid #e3e8ef;border-radius:10px;background:#fff;min-width:0;transition:border-color .15s ease}.gk-mt.open{grid-column:1/-1;border-color:color-mix(in srgb,var(--cc) 45%,#fff)}
.gk-mth{display:flex;align-items:center;gap:8px;padding:6px 8px}.gk-mth .gk-ck{margin-top:0}
.gk-mtt{flex:1;min-width:0;display:flex;align-items:center;gap:8px;border:0;background:none;padding:0;cursor:pointer;text-align:left;font:inherit;color:inherit}.gk-mtt:focus-visible{outline:2px solid var(--cc);outline-offset:3px;border-radius:6px}
.gk-mtn{flex:1;min-width:0;display:flex;align-items:center;gap:7px;font-size:12.8px;font-weight:600;color:#1b1a19;line-height:1.3}.gk-mtn:before{content:"";width:8px;height:8px;border-radius:3px;background:var(--cc);flex:none}.gk-mt.off .gk-mtn{color:#8a8886}
.gk-mtt>i{flex:none;width:6px;height:6px;margin:0 3px 2px;border-right:2px solid #8a8886;border-bottom:2px solid #8a8886;transform:rotate(-45deg);transition:transform .2s ease}.gk-mt.open .gk-mtt>i{transform:rotate(45deg)}
.gk-mtl{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:4px;padding:0 8px 8px}.gk-mtl[hidden]{display:none}.gk-mtd{grid-column:1/-1;margin:0 0 2px;font-size:12px;color:#605e5c;line-height:1.45}
.gk-mr{display:flex;align-items:flex-start;gap:7px;border:1px solid #edf0f4;border-radius:8px;padding:5px 7px;font-size:12px;line-height:1.35;cursor:pointer;min-width:0;transition:border-color .15s ease,background .15s ease}
.gk-mr.on{border-color:color-mix(in srgb,var(--cc) 40%,#fff);background:color-mix(in srgb,var(--cc) 5%,#fff)}.gk-mr input{margin:1px 0 0;accent-color:var(--cc);flex:none}.gk-mr>span{flex:1;min-width:0;overflow-wrap:anywhere;color:#201f1e}.gk-mr:not(.on)>span{color:#8a8886}
.gk-mfx{margin:8px 0 0 30px;font-size:12.3px;color:#484644}
.gk-mfc{display:flex;align-items:flex-start;gap:10px;border:1px solid #e3e8ef;border-radius:12px;padding:9px 12px;cursor:pointer;background:#fff;transition:border-color .15s ease,background .15s ease}
.gk-mfc.on{border-color:color-mix(in srgb,var(--brand,#0F6CBD) 40%,#fff);background:color-mix(in srgb,var(--brand,#0F6CBD) 5%,#fff)}.gk-mfc input{margin:3px 0 0;accent-color:var(--brand,#0F6CBD);flex:none}.gk-mfc .n{margin-top:2px}
.gk-mfct{flex:1;min-width:0}.gk-mfct b{display:block;font-size:13.5px;color:#1b1a19;line-height:1.35}.gk-mfct em{display:block;font-style:normal;font-size:12px;color:#605e5c;line-height:1.45;margin-top:1px}
.gk-mfc .x{flex:none;font-size:9.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:#8a5a00;background:#fff4ce;border-radius:999px;padding:1px 7px;margin-top:2px}
.gk-more{border:1px solid #e3e8ef;border-radius:12px;background:#fafbfd}.gk-more>summary{list-style:none;display:flex;align-items:center;gap:8px;padding:9px 12px;cursor:pointer;font-size:13px;font-weight:700;color:#1b1a19;border-radius:12px}
.gk-more>summary::-webkit-details-marker{display:none}.gk-more>summary:before{content:"";width:6px;height:6px;border-right:2px solid #605e5c;border-bottom:2px solid #605e5c;transform:rotate(-45deg);transition:transform .2s ease;margin:0 4px 0 2px;flex:none}.gk-more[open]>summary:before{transform:rotate(45deg)}
.gk-more>summary em{margin-left:auto;font-style:normal;font-weight:600;font-size:12px;color:#605e5c;white-space:nowrap}.gk-more>summary:focus-visible{outline:2px solid var(--brand,#0F6CBD);outline-offset:2px}.gk-moreb{padding:4px 12px 2px;border-top:1px solid #edebe9}.gk-moreb .gk-mnote{margin:8px 0 10px}
.gk-plan{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px 22px;align-items:center;border:1px solid color-mix(in srgb,var(--brand,#0F6CBD) 26%,#fff);background:linear-gradient(115deg,color-mix(in srgb,var(--brand,#0F6CBD) 9%,#fff),#fff 72%);border-radius:18px;padding:16px 20px;margin:18px 0 8px;box-shadow:0 2px 10px rgba(16,24,40,.05)}
.gk-planl{min-width:0}.gk-plane{margin:0;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--brand-d,#0F6CBD)}.gk-planl>b{display:block;font-size:18px;line-height:1.3;color:#1b1a19;margin-top:2px}
.gk-planl>p:not(.gk-plane):not(.gk-plann){margin:4px 0 0;font-size:13.5px;color:#484644;line-height:1.5;max-width:640px}
.gk-plann{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}.gk-plann span{font-size:12px;color:#484644;background:#fff;border:1px solid #dfe7f3;border-radius:999px;padding:2px 10px;white-space:nowrap}.gk-plann b{color:#1b1a19}
.gk-plana{display:flex;flex-direction:column;gap:8px;min-width:230px}.gk-plar{display:flex;gap:8px}.gk-plar .gk-pb{flex:1}
.gk-pb{display:inline-flex;align-items:center;justify-content:center;gap:8px;border:1px solid #c8d6e8;background:#fff;color:#1b1a19;border-radius:10px;padding:8px 14px;font:inherit;font-size:14px;font-weight:600;line-height:1.2;cursor:pointer;white-space:nowrap;transition:background .15s ease,border-color .15s ease}
.gk-pb:hover{border-color:#9fc2ea;background:#f8fbff}.gk-pb svg{flex:none}.gk-pb.pri{background:var(--brand,#0F6CBD);border-color:var(--brand,#0F6CBD);color:#fff;font-size:15px;padding:11px 18px}.gk-pb.pri:hover{background:var(--brand-d,#0b5a99);border-color:var(--brand-d,#0b5a99)}
.gk-pb.ok,.gk-pb.ok:hover{background:#107C41;border-color:#107C41;color:#fff}.gk-pb:focus-visible{outline:2px solid var(--brand,#0F6CBD);outline-offset:2px}
.gk-plans{grid-column:1/-1;margin:0;font-size:12.5px;color:#107C41}.gk-plans:empty{display:none}
@media (max-width:760px){.gk-plan{grid-template-columns:minmax(0,1fr);padding:14px 16px}.gk-plana{min-width:0}.gk-pb{white-space:normal}}
@media (max-width:560px){.gk-mts,.gk-mflb,.gk-mfx{margin-left:0}.gk-md{width:96vw;max-height:92vh}.gk-mdh{padding:12px 14px 10px}.gk-mdy{padding:10px 12px}.gk-mdf{padding:10px 12px}.gk-mdn{margin-left:0;flex-basis:100%}.gk-mtl{grid-template-columns:minmax(0,1fr)}.gk-mfc{flex-wrap:wrap}}
.gk-val{border:1px solid #e1dfdd;border-radius:14px;padding:12px 14px;background:#fff}
.gk-vh{display:grid;grid-template-columns:auto minmax(240px,1fr) auto;gap:16px;align-items:center}.gk-big{min-width:240px}.gk-tiles div{max-width:190px}
.gk-seg{display:inline-flex;background:#f3f2f1;border-radius:999px;padding:3px}.gk-seg button{border:0;background:none;border-radius:999px;padding:5px 12px;font-weight:600;font-size:12.5px;cursor:pointer;color:#323130}.gk-seg button.on{background:var(--brand,#0F6CBD);color:#fff}
.gk-big span{display:block;font-size:12px;color:#605e5c}.gk-big strong{display:block;font-size:34px;letter-spacing:-.02em;color:#1b1a19;line-height:1.1}.gk-big em{font-style:normal;font-size:12.5px;color:#484644}
.gk-tiles{display:flex;gap:8px}.gk-tiles div{background:#f8f9fb;border:1px solid #edebe9;border-radius:10px;padding:6px 10px;min-width:120px}.gk-tiles b{display:block;font-size:18px}.gk-tiles span{font-size:11px;color:#605e5c}
.gk-kpi{margin:10px 0 0;font-size:13px;background:#eef4fb;border-radius:10px;padding:7px 10px}
.gk-two{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:8px}.gk-lv{margin:0;font-size:17px;font-weight:700}
.gk-acc{margin-top:10px;border:1px solid #edebe9;border-radius:10px;padding:6px 10px}.gk-acc summary{cursor:pointer;font-weight:600;font-size:13px}
.gk-in input{width:110px;border:1px solid #c8c6c4;border-radius:6px;padding:4px 6px;font:inherit}
.gk-src{font-size:10.5px;font-weight:700;border-radius:999px;padding:1px 8px}.gk-src.as{background:#fff4ce;color:#6b4a00}.gk-src.ok{background:#dff6e6;color:#107C41}.gk-src.pub{background:#e6f1fb;color:#0b5a99}.gk-src.np{background:#f3f2f1;color:#605e5c}
.bpk{border:1px solid #e1dfdd;border-radius:14px;background:#fff;padding:12px 14px}
.bpk-h{display:flex;gap:12px;align-items:flex-start}.bpk-h>div{flex:1}.bpk-h b{display:block;font-size:14.5px}.bpk-h span{display:block;font-size:12.5px;color:#605e5c}
.bpk-f{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:12px 0;padding:10px;background:#f8f9fb;border-radius:12px}
.bpk-n{display:inline-flex;flex-direction:column;align-items:flex-start;gap:1px;border:1.5px solid #e1dfdd;border-radius:10px;background:#fff;padding:5px 9px 5px 9px;font-size:11px;color:#605e5c;position:relative;box-shadow:0 3px 8px rgba(16,24,40,.05)}
.bpk-n i{position:absolute;top:-8px;right:-6px;width:20px;height:20px;border-radius:50%;background:var(--c);color:#fff;font-style:normal;font-size:9px;font-weight:800;display:flex;align-items:center;justify-content:center}
.bpk-n b{font-size:12.5px;color:#1b1a19}.bpk-ar{color:#a19f9d;font-weight:700}.bpk-ar.par{color:#1FB89A;font-size:15px}.bpk-ar.chat{color:#8764B8;font-size:15px}
.bpk-g{display:inline-flex;flex-direction:column;border:1.5px dashed #8764B8;border-radius:10px;background:#f7f4ff;padding:5px 9px;font-size:11px;color:#4B2FB8}.bpk-g b{font-size:12.5px}
.bpk-l{display:flex;flex-direction:column;gap:6px;margin-top:8px}
.bpk-a{border:1px solid #e3e8ef;border-radius:12px;background:#fff}.bpk-a>summary{list-style:none;display:flex;align-items:center;gap:10px;padding:8px 12px;cursor:pointer}.bpk-a>summary::-webkit-details-marker{display:none}
.bpk-a>summary b{display:block;font-size:13.5px}.bpk-a>summary>div>span{display:block;font-size:11.8px;color:#605e5c}.bpk-a>summary>div{flex:1}
.bpk-av{flex:none;width:30px;height:30px;border-radius:50%;background:var(--c);color:#fff;font-size:11px;font-weight:800;display:flex;align-items:center;justify-content:center}
.bpk-iq{font-style:normal;font-size:10.5px;font-weight:700;border-radius:999px;padding:1px 8px;color:#fff;background:var(--c)}
.bpk-a[open]>summary{border-bottom:1px solid #edebe9}.bpk-b{padding:8px 12px 12px;font-size:13px}.bpk-b p{margin:0 0 6px}
.bpk-c{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}.bpk-c ul{margin:0;padding-left:18px;font-size:12.5px}
.gk-pr summary .gk-pn{flex:none;width:22px;height:22px;border-radius:50%;background:#FFD54A;color:#2a1b72;font-weight:800;display:inline-flex;align-items:center;justify-content:center}
.gk-pr pre{max-height:440px;overflow:auto}
@media (max-width:1000px){.gk-ev,.gk-qs{grid-template-columns:minmax(0,1fr)}.gk-qc{min-width:0;overflow-wrap:anywhere}.gk-dx{grid-template-columns:1fr 1fr}.gk-vh{grid-template-columns:1fr}.gk-tiles{flex-wrap:wrap}}
@media print{.gk-code{display:none}.gk-libh .gk-btn,.gk-libq,.gk-md,.gk-mdb,.gk-mailb,.gk-plana,.gk-plans{display:none!important}.gk-cl{display:grid!important}.gk-plan{display:block}}
.gk-wq{border:1px solid #f0dca8;border-radius:14px;padding:12px 14px;background:linear-gradient(180deg,#fffaf0,#fff 120px);margin:10px 0;break-inside:avoid-page}
.gk-wqh{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.gk-wqh>div{flex:1;min-width:240px}.gk-wqh b{display:block;font-size:15px;color:#5c3d00}.gk-wqh span{display:block;margin-top:2px;font-size:12.5px;color:#605e5c}
.gk-wqh .gk-btn.pri{background:#8A5A00;border-color:#8A5A00;color:#fff;text-decoration:none;display:inline-flex;align-items:center;padding:6px 12px}
.gk-wqs{display:flex;flex-wrap:wrap;gap:4px 22px;margin:10px 0;padding-left:18px;font-size:12.5px;color:#323130}.gk-wqs li{margin:0}
.gk-wqtw{overflow-x:auto}
.gk-wqt{width:100%;border-collapse:collapse;font-size:12.5px}.gk-wqt th{text-align:left;font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#8A5A00;border-bottom:1.5px solid #f0dca8;padding:6px 8px}
.gk-wqt td{vertical-align:top;border-bottom:1px solid #f3f2f1;padding:8px}.gk-wqt td:first-child{width:22%}.gk-wqt td:nth-child(2){width:40%}.gk-wqt td>.gk-mut{margin-top:2px}
.gk-wqd{display:block;margin-top:2px;font-style:italic;font-size:11.5px;color:#605e5c}.gk-wqf{display:inline-block;margin-top:5px;font-size:10.5px;font-weight:700;color:#5c3d00;background:#fff6dd;border-radius:999px;padding:0 8px}
.gk-wqq{display:flex;align-items:center;gap:6px;margin:0 0 5px}.gk-wqq em{flex:none;font-style:normal;font-size:10px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#8A5A00}
.gk-wqq code{flex:1;min-width:0;font:12px/1.45 Consolas,"Cascadia Mono",monospace;color:#3d2a00;background:#fdfaf2;border:1px solid #f0dca8;border-radius:7px;padding:3px 7px;overflow-wrap:anywhere}
.gk-wqq .gk-btn{flex:none;padding:2px 9px;font-size:11.5px}
.gk-wqn{font-size:12.5px;line-height:1.45;color:#3d2a00;border-left:3px solid #F2A900;padding-left:10px;margin:10px 0 6px}
@media print{.gk-wq .gk-btn{display:none!important}}
"""

KIT_JS = r"""(function(){
function flash(btn, label){ if (!btn) return; var s = btn.querySelector('span') || btn; if (s._gkt == null) s._gkt = s.textContent; s.textContent = label || 'Copied'; btn.classList.add('ok'); clearTimeout(btn._gkto); btn._gkto = setTimeout(function(){ s.textContent = s._gkt; btn.classList.remove('ok'); }, 1500); }
function copy(text, html, btn, label){ function ok(){ flash(btn, label); }
  function fallback(){ var ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); ok(); } catch(e){ window.prompt('Copy this text:', text); } ta.remove(); }
  try { if (html && window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) { navigator.clipboard.write([new ClipboardItem({'text/plain': new Blob([text], {type:'text/plain'}), 'text/html': new Blob([html], {type:'text/html'})})]).then(ok, fallback); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(ok, fallback); return; } } catch(e){}
  fallback(); }
document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('[data-gk-copy]'); if (!b) return; e.preventDefault(); e.stopPropagation(); var p = document.getElementById(b.getAttribute('data-gk-copy')); if (p) copy(p.textContent, '', b); }, true);
function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function each(L, f){ Array.prototype.forEach.call(L, f); }
function canon(u){ return String(u||'').replace('/en-us/', '/').replace(/\/+$/, '').toLowerCase(); }
function kk(k){ return String(k||'').toLowerCase().replace(/[^a-z]/g, ''); }
function slug(s){ return String(s||'').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80); }
function encLen(s){ return encodeURIComponent(String(s).replace(/\n/g, '\r\n')).length; }
function cssVar(n){ try { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); } catch(e){ return ''; } }
function plural(n, one, many){ return n+' '+(n===1 ? one : (many || one+'s')); }
function download(name, doc){ try { var bl = new Blob([doc], {type:'text/html'}), l = document.createElement('a'); l.href = URL.createObjectURL(bl); l.download = name; document.body.appendChild(l); l.click(); setTimeout(function(){ URL.revokeObjectURL(l.href); l.remove(); }, 400); } catch(err){} }
window.__gk = window.__gk || {};
var CFG = window.GK_MAIL || {}, PLAN = window.GK_PLAN || null, LIMIT = 1700;
var MI = '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="14" height="10.5" rx="1.8"/><path d="M3.5 6l6.5 5 6.5-5"/></svg>';
/* ---------- one Learn selection, shared by the page library, the email composer and the learning plan ---------- */
var LIB = {key:'gk-learn', X:{}, topics:[], items:[], by:{}}, VIEWS = [];
(function(){ var box = document.querySelector('.gk-lib'); if (!box) return; LIB.key = box.getAttribute('data-key') || LIB.key;
  try { LIB.X = JSON.parse(localStorage.getItem(LIB.key) || '{}') || {}; } catch(e){ LIB.X = {}; }
  each(box.querySelectorAll('.gk-cat'), function(cat){ var T = {k:cat.getAttribute('data-cat'), t:cat.getAttribute('data-t') || '', d:cat.getAttribute('data-d') || '', c:(getComputedStyle(cat).getPropertyValue('--cc') || '').trim() || '#0F6CBD', items:[]};
    each(cat.querySelectorAll('.gk-li input[data-u]'), function(cb){ var c = canon(cb.getAttribute('data-u')); if (LIB.by[c]) return; var it = {u:cb.getAttribute('data-u'), t:cb.getAttribute('data-t') || '', k:cb.getAttribute('data-k') || 'Docs', d:cb.getAttribute('data-d') || '', topic:T.k, c:c}; LIB.by[c] = it; T.items.push(it); LIB.items.push(it); });
    if (T.items.length) LIB.topics.push(T); }); })();
function isOn(it){ return !LIB.X[it.c]; }
function topicOf(k){ for (var i = 0; i < LIB.topics.length; i++) if (LIB.topics[i].k===k) return LIB.topics[i]; return null; }
function setOn(list, on){ (list||[]).forEach(function(it){ if (!it) return; if (on) delete LIB.X[it.c]; else LIB.X[it.c] = 1; }); try { localStorage.setItem(LIB.key, JSON.stringify(LIB.X)); } catch(e){} VIEWS.forEach(function(f){ f(); }); }
function libSel(){ return LIB.topics.map(function(T){ return {k:T.k, t:T.t, d:T.d, c:T.c, of:T.items.length, items:T.items.filter(isOn)}; }).filter(function(g){ return g.items.length; }); }
function libCount(G){ return (G || libSel()).reduce(function(n, g){ return n + g.items.length; }, 0); }
var KC = {learningpath:['#e3f6f0','#0b6a5b'], module:['#e3f6f0','#0b6a5b'], training:['#e3f6f0','#0b6a5b'], lab:['#e3f6f0','#0b6a5b'], labs:['#e3f6f0','#0b6a5b'], workshop:['#e3f6f0','#0b6a5b'], session:['#e3f6f0','#0b6a5b'], certification:['#efeafd','#5a3fae'], exam:['#efeafd','#5a3fae'], blog:['#fff4ce','#6b4a00'], github:['#f0f0f0','#24292f'], codesample:['#f0f0f0','#24292f'], video:['#fde7e9','#a4262c'], developertools:['#e8f4f7','#0B556A'], quickstart:['#e8f4f7','#0B556A'], community:['#e8f4f7','#0B556A'], challenge:['#e8f4f7','#0B556A'], badge:['#e8f4f7','#0B556A'], handson:['#e8f4f7','#0B556A']};
function badge(k){ var c = KC[kk(k)] || ['#e6f1fb','#0b5a99']; return '<span style="display:inline-block;font-size:10px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;border-radius:999px;padding:0 7px;background:'+c[0]+';color:'+c[1]+'">'+esc(k||'Docs')+'</span>'; }
function learnText(G){ return G.map(function(g){ return g.t+' ('+g.items.length+')'+(g.d ? '\n'+g.d : '')+'\n'+g.items.map(function(x){ return '- '+x.t+' · '+(x.k||'Docs')+'\n  '+x.u; }).join('\n'); }).join('\n\n'); }
function learnHtml(G){ return G.map(function(g){ return '<h3 style="font-size:15px;margin:16px 0 2px;color:#1b1a19"><span style="display:inline-block;width:9px;height:9px;border-radius:3px;background:'+esc(g.c)+';margin-right:7px"></span>'+esc(g.t)+' <span style="color:#605e5c;font-weight:400">('+g.items.length+')</span></h3>'+(g.d ? '<p style="margin:0 0 6px;color:#605e5c;font-size:13px">'+esc(g.d)+'</p>' : '')+'<ul style="margin:0 0 8px 18px;padding:0">'+g.items.map(function(x){ return '<li style="margin:3px 0"><a href="'+esc(x.u)+'">'+esc(x.t)+'</a> '+badge(x.k)+'</li>'; }).join('')+'</ul>'; }).join(''); }
/* ---------- the Microsoft Learn library on the page: topic cards, search, everything selected until taken out ---------- */
each(document.querySelectorAll('.gk-lib'), function(box){
  var inputs = box.querySelectorAll('.gk-li input[data-u]'), q = box.querySelector('[data-gkq]'), N = box.querySelector('[data-gkn]');
  function mine(L){ var out = []; each(L, function(cb){ out.push(LIB.by[canon(cb.getAttribute('data-u'))]); }); return out; }
  function sync(){ var on = 0; each(inputs, function(cb){ var c = !LIB.X[canon(cb.getAttribute('data-u'))]; cb.checked = c; cb.closest('.gk-li').classList.toggle('on', c); if (c) on++; });
    if (N) N.textContent = on+' of '+inputs.length+' selected';
    each(box.querySelectorAll('.gk-cat'), function(cat){ var L = cat.querySelectorAll('.gk-li input[data-u]'), k = 0; each(L, function(cb){ if (cb.checked) k++; }); var g = cat.querySelector('[data-gk-cat]'); if (g){ g.checked = k===L.length; g.indeterminate = k>0 && k<L.length; } var n = cat.querySelector('[data-gk-cn]'); if (n) n.textContent = k===L.length ? String(L.length) : k+' of '+L.length; }); }
  VIEWS.push(sync);
  box.addEventListener('change', function(e){ var t = e.target;
    if (t.hasAttribute('data-u')) setOn([LIB.by[canon(t.getAttribute('data-u'))]], t.checked);
    else if (t.hasAttribute('data-gk-cat')) setOn(mine(t.closest('.gk-cat').querySelectorAll('.gk-li input[data-u]')), t.checked); });
  box.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('.gk-catt, [data-gk-all], [data-gk-clear], [data-gk-lcopy]'); if (!t) return;
    if (t.classList.contains('gk-catt')){ var cat = t.closest('.gk-cat'), open = !cat.classList.contains('open'); cat.classList.toggle('open', open); t.setAttribute('aria-expanded', String(open)); return; }
    if (t.hasAttribute('data-gk-all') || t.hasAttribute('data-gk-clear')){ setOn(mine(inputs), t.hasAttribute('data-gk-all')); return; }
    var G = libSel(), n = libCount(G); if (!n) return; var txt = learnText(G), h = learnHtml(G); window.__gk.lastCopy = {text:txt, html:h, n:n, kind:'learn'}; copy(txt, h, t, 'Copied '+n); });
  if (q) q.addEventListener('input', function(){ var v = q.value.trim().toLowerCase();
    each(box.querySelectorAll('.gk-cat'), function(cat){ var hit = 0; each(cat.querySelectorAll('.gk-li'), function(li){ var ok = !v || li.getAttribute('data-q').indexOf(v)>=0; li.classList.toggle('hid', !ok); if (ok) hit++; }); cat.classList.toggle('hid', !!v && !hit);
      if (v){ if (!cat._wasOpen) cat._wasOpen = cat.classList.contains('open') ? 'y' : 'n'; cat.classList.toggle('open', hit>0); } else if (cat._wasOpen){ cat.classList.toggle('open', cat._wasOpen==='y'); cat._wasOpen = null; }
      var tb = cat.querySelector('.gk-catt'); if (tb) tb.setAttribute('aria-expanded', String(cat.classList.contains('open'))); }); });
  sync(); });
/* ---------- the learning plan: one standalone HTML file to export, copy or email ---------- */
var PLAN_CSS = '*{box-sizing:border-box}body{margin:0;font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,Roboto,Arial,sans-serif;color:#1b1a19;background:#f6f7f9;line-height:1.5;font-size:15px}a{color:var(--bd)}'
  + '.w{max-width:1000px;margin:0 auto;padding:0 24px}.hero{background:linear-gradient(135deg,var(--b),var(--bd));color:#fff;padding:28px 0 26px}'
  + '.lg{display:inline-flex;align-items:center;height:42px;background:#fff;border-radius:10px;padding:5px 10px;margin:0 0 16px}.lg img{height:100%;width:auto;max-width:170px;object-fit:contain}'
  + '.eye{margin:0;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;opacity:.9}'
  + 'h1{margin:6px 0 10px;font-size:32px;line-height:1.15;letter-spacing:-.02em;overflow-wrap:anywhere}h1 span{display:block;font-size:20px;font-weight:600;letter-spacing:0;opacity:.92;margin-top:4px}'
  + '.intro{margin:0;max-width:760px;font-size:16px;opacity:.96}'
  + '.chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0;padding:0;list-style:none}.chips li{font-size:13px;font-weight:600;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.38);border-radius:999px;padding:3px 12px}'
  + 'main.w{padding-top:24px;padding-bottom:40px}.toc{background:#fff;border:1px solid #e3e8ef;border-radius:14px;padding:12px 18px}.toc b{font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;color:#605e5c}.toc ol{margin:6px 0 0;padding-left:20px;columns:2;column-gap:32px}.toc li{margin:2px 0;break-inside:avoid}'
  + 'h2{display:flex;align-items:center;gap:10px;font-size:22px;line-height:1.25;margin:34px 0 8px;letter-spacing:-.01em}h2 span{width:32px;height:32px;border-radius:10px;background:var(--b);color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:15px;flex:none}'
  + '.lede{margin:0 0 12px;color:#484644;max-width:780px}.topic,.role,.card{background:#fff;border:1px solid #e3e8ef;border-radius:14px;padding:14px 16px;margin:12px 0}'
  + '.topic{background:linear-gradient(180deg,color-mix(in srgb,var(--c) 7%,#fff),#fff 90px);border-color:color-mix(in srgb,var(--c) 24%,#e3e8ef)}'
  + 'h3{display:flex;align-items:center;flex-wrap:wrap;gap:6px 9px;margin:0;font-size:17px;line-height:1.3}h3 i{width:11px;height:11px;border-radius:4px;background:var(--c,var(--b));flex:none}h3 .n{margin-left:auto;font-size:12px;font-weight:700;color:var(--c);background:#fff;border:1px solid color-mix(in srgb,var(--c) 30%,#fff);border-radius:999px;padding:1px 10px;white-space:nowrap}'
  + '.why{margin:4px 0 10px;color:#484644;font-size:14px}.why b{font-size:10.5px;letter-spacing:.07em;text-transform:uppercase;color:#605e5c;margin-right:7px}'
  + '.res{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.res li{border:1px solid #edf0f4;border-radius:10px;padding:8px 10px;background:#fff;min-width:0;break-inside:avoid}'
  + '.res a{display:block;font-weight:600;color:#1b1a19;text-decoration:none;overflow-wrap:anywhere}.res a:hover{color:var(--bd);text-decoration:underline}.res .d{display:block;font-size:13px;color:#605e5c;margin-top:2px;overflow-wrap:anywhere}'
  + '.k{display:inline-block;font-size:10px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;border-radius:999px;padding:1px 8px;margin:0 0 4px;background:#e6f1fb;color:#0b5a99;white-space:nowrap}.k-learningpath,.k-module,.k-training,.k-lab,.k-labs,.k-workshop,.k-session{background:#e3f6f0;color:#0b6a5b}.k-certification,.k-exam{background:#efeafd;color:#5a3fae}.k-blog{background:#fff4ce;color:#6b4a00}.k-github,.k-codesample{background:#f0f0f0;color:#24292f}.k-video{background:#fde7e9;color:#a4262c}.k-developertools,.k-quickstart,.k-community,.k-challenge,.k-badge,.k-handson{background:#e8f4f7;color:#0B556A}'
  + '.roles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.roles .role{margin:0}.role .res{grid-template-columns:minmax(0,1fr)}'
  + '.tw{overflow-x:auto;background:#fff;border:1px solid #e3e8ef;border-radius:14px;margin:10px 0}.card .tw{margin:10px 0 0}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid #edebe9}thead th{background:#f8f9fb;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#605e5c}tbody tr:last-child>*{border-bottom:0}'
  + '.btn{display:inline-block;background:var(--b);color:#fff;text-decoration:none;font-weight:600;border-radius:9px;padding:7px 14px;margin:0 0 4px}.nw{white-space:nowrap}footer{margin:36px 0 0;padding:14px 0 0;border-top:1px solid #e3e8ef;font-size:13px;color:#605e5c}'
  + '@media (max-width:700px){.w{padding:0 16px}h1{font-size:25px}h1 span{font-size:17px}.intro{font-size:15px}.res,.roles{grid-template-columns:minmax(0,1fr)}.toc ol{columns:1}h2{font-size:19px}h3 .n{margin-left:0}}'
  + '@media print{body{background:#fff;font-size:10.5pt}.hero{background:none;color:#1b1a19;border-bottom:3px solid var(--b);padding:0 0 12px}.lg{padding:0}.chips li{border-color:#c8c6c4;background:none}.toc{display:none}.topic{background:#fff}.topic,.role,.card,.tw{border-color:#d1d1d1}.res li{break-inside:avoid}.res a:after{content:" " attr(href);display:block;font-weight:400;font-size:8pt;color:#605e5c;overflow-wrap:anywhere}h2,h3{break-after:avoid}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}';
function planTitle(){ var P = PLAN || {}; return ['Learning plan', P.customer, P.useCase].filter(Boolean).join(' · '); }
function planName(){ var P = PLAN || {}; return 'learning-plan-'+(slug([P.short || P.customer, P.useCase].filter(Boolean).join(' ')) || 'microsoft-iq')+'.html'; }
function planParts(){ var P = PLAN || {}, S = [{id:'topics', t:'Microsoft Learn by topic'}];
  if ((P.roles||[]).length) S.push({id:'roles', t:'Learning paths by role'});
  if (P.series || (P.labs||[]).length) S.push({id:'series', t:P.seriesTitle || 'The Microsoft IQ Series and hands-on labs'});
  if ((P.certs||[]).length) S.push({id:'certs', t:'Certifications'});
  if (P.days && (P.days.rows||[]).length) S.push({id:'days', t:P.days.title || 'A 90-day plan alongside the pilot'});
  return {P:P, G:libSel(), S:S}; }
function planBits(){ var P = PLAN || {}, G = libSel(), b = [plural(libCount(G), 'Learn resource')+' in '+plural(G.length, 'topic')];
  if ((P.roles||[]).length) b.push('learning paths for '+plural(P.roles.length, 'role'));
  if (P.series || (P.labs||[]).length) b.push('the Microsoft IQ Series, labs and community');
  if ((P.certs||[]).length) b.push(plural(P.certs.length, 'certification'));
  if (P.days && (P.days.rows||[]).length) b.push('a 90-day plan alongside the pilot');
  return b; }
function planText(){ var X = planParts(), P = X.P, G = X.G, L = [planTitle()]; if (P.intro) L.push(P.intro);
  X.S.forEach(function(s, i){ L.push('', (i+1)+'. '+s.t.toUpperCase());
    if (s.id==='topics') L.push(plural(libCount(G), 'resource')+' in '+plural(G.length, 'topic')+', in the order the demo shows them.', '', learnText(G));
    if (s.id==='roles') P.roles.forEach(function(r){ L.push('', r.r+(r.why ? ': '+r.why : '')); r.links.forEach(function(x){ L.push('- '+x.t+' · '+x.k+'\n  '+x.u); }); });
    if (s.id==='series'){ if (P.series){ L.push(P.series.intro, P.series.url); (P.series.rows||[]).forEach(function(r){ L.push('- '+r[0]+': '+r[1]+' ('+r[2]+')'); }); } if ((P.labs||[]).length){ L.push('', 'Hands-on labs and community'); P.labs.forEach(function(x){ L.push('- '+x.t+' · '+x.k+'\n  '+x.u); }); } }
    if (s.id==='certs'){ if (P.certNote) L.push(P.certNote); P.certs.forEach(function(c){ L.push('- '+c.c+' · '+c.n+': '+c.w+'\n  '+c.u); }); }
    if (s.id==='days') P.days.rows.forEach(function(r){ L.push('', r[0]); P.days.cols.slice(1).forEach(function(c, j){ if (r[j+1]) L.push('  '+c+': '+r[j+1]); }); }); });
  if (P.footer) L.push('', P.footer);
  return L.join('\n'); }
function planEmailHtml(){ var X = planParts(), P = X.P, G = X.G, b = P.brand || cssVar('--brand') || '#0F6CBD', td = 'style="border:1px solid #d1d1d1;padding:6px 8px;text-align:left;vertical-align:top"', th = 'style="border:1px solid #d1d1d1;padding:6px 8px;text-align:left;vertical-align:top;background:#f6f7f9"';
  var li = function(x){ return '<li style="margin:3px 0"><a href="'+esc(x.u)+'">'+esc(x.t)+'</a> '+badge(x.k)+'</li>'; }, h = P.intro ? '<p style="margin:0 0 10px;color:#484644">'+esc(P.intro)+'</p>' : '';
  X.S.forEach(function(s, i){ h += '<h3 style="font-size:16px;margin:22px 0 6px;color:'+esc(b)+'">'+(i+1)+'. '+esc(s.t)+'</h3>';
    if (s.id==='topics') h += '<p style="margin:0 0 4px;color:#605e5c">'+plural(libCount(G), 'resource')+' in '+plural(G.length, 'topic')+', in the order the demo shows them.</p>'+learnHtml(G);
    if (s.id==='roles') h += P.roles.map(function(r){ return '<p style="margin:12px 0 2px"><b>'+esc(r.r)+'</b>'+(r.why ? ' <span style="color:#605e5c">'+esc(r.why)+'</span>' : '')+'</p><ul style="margin:0 0 6px 18px;padding:0">'+r.links.map(li).join('')+'</ul>'; }).join('');
    if (s.id==='series'){ if (P.series) h += '<p style="margin:0 0 4px">'+esc(P.series.intro)+' <a href="'+esc(P.series.url)+'">Open the IQ Series on GitHub</a></p><ul style="margin:0 0 6px 18px;padding:0">'+(P.series.rows||[]).map(function(r){ return '<li style="margin:2px 0"><b>'+esc(r[0])+'</b>: '+esc(r[1])+' <span style="color:#605e5c">('+esc(r[2])+')</span></li>'; }).join('')+'</ul>';
      if ((P.labs||[]).length) h += '<p style="margin:10px 0 2px"><b>Hands-on labs and community</b></p><ul style="margin:0 0 6px 18px;padding:0">'+P.labs.map(li).join('')+'</ul>'; }
    if (s.id==='certs') h += (P.certNote ? '<p style="margin:0 0 6px;color:#605e5c">'+esc(P.certNote)+'</p>' : '')+'<table style="border-collapse:collapse;width:100%;font-size:13px"><tr><th '+th+'>Exam</th><th '+th+'>Certification</th><th '+th+'>Who it is for</th></tr>'+P.certs.map(function(c){ return '<tr><td '+td+'><a href="'+esc(c.u)+'">'+esc(c.c)+'</a></td><td '+td+'>'+esc(c.n)+'</td><td '+td+'>'+esc(c.w)+'</td></tr>'; }).join('')+'</table>';
    if (s.id==='days') h += '<table style="border-collapse:collapse;width:100%;font-size:13px"><tr>'+P.days.cols.map(function(c){ return '<th '+th+'>'+esc(c)+'</th>'; }).join('')+'</tr>'+P.days.rows.map(function(r){ return '<tr>'+r.map(function(c, j){ return '<td '+td+'>'+(j ? esc(c) : '<b>'+esc(c)+'</b>')+'</td>'; }).join('')+'</tr>'; }).join('')+'</table>'; });
  if (P.footer) h += '<p style="margin:18px 0 0;color:#605e5c;font-size:12px">'+esc(P.footer)+'</p>';
  return h; }
function planDoc(){ var X = planParts(), P = X.P, G = X.G, n = libCount(G), b = P.brand || cssVar('--brand') || '#0F6CBD', bd = P.brandD || cssVar('--brand-d') || b, title = planTitle();
  var im = document.querySelector('.cover .mono img, .top .mono img'), src = im ? (im.getAttribute('src') || '') : '', logo = /^data:image\//.test(src) ? '<span class="lg"><'+'img src="'+esc(src)+'" alt="'+esc(P.customer || '')+'"></span>' : ''; /* the tag is split so page checks that look for images after the feedback section skip this script */
  var li = function(x){ return '<li><span class="k k-'+kk(x.k)+'">'+esc(x.k || 'Docs')+'</span><a href="'+esc(x.u)+'">'+esc(x.t)+'</a>'+(x.d ? '<span class="d">'+esc(x.d)+'</span>' : '')+'</li>'; };
  var chips = '<li>'+plural(n, 'Learn resource')+'</li><li>'+plural(G.length, 'topic')+'</li>'+((P.roles||[]).length ? '<li>'+plural(P.roles.length, 'role')+'</li>' : '')+((P.certs||[]).length ? '<li>'+plural(P.certs.length, 'certification')+'</li>' : '')+(P.date ? '<li>Prepared '+esc(P.date)+'</li>' : '');
  var h = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title><style>:root{--b:'+esc(b)+';--bd:'+esc(bd)+'}'+PLAN_CSS+'</style></head><body>'
    + '<header class="hero"><div class="w">'+logo+'<p class="eye">Learning plan</p><h1>'+esc(P.customer || '')+'<span>'+esc(P.useCase || '')+'</span></h1>'+(P.intro ? '<p class="intro">'+esc(P.intro)+'</p>' : '')+'<ul class="chips">'+chips+'</ul></div></header><main class="w">'
    + '<nav class="toc" aria-label="In this plan"><b>In this plan</b><ol>'+X.S.map(function(s){ return '<li><a href="#'+s.id+'">'+esc(s.t)+'</a></li>'; }).join('')+'</ol></nav>';
  X.S.forEach(function(s, i){ h += '<section id="'+s.id+'"><h2><span>'+(i+1)+'</span>'+esc(s.t)+'</h2>';
    if (s.id==='topics') h += '<p class="lede">'+plural(n, 'resource')+' in '+plural(G.length, 'topic')+', in the order the demo shows them, each with why it matters.</p>'+G.map(function(g){ return '<article class="topic" style="--c:'+esc(g.c)+'"><h3><i aria-hidden="true"></i>'+esc(g.t)+'<span class="n">'+plural(g.items.length, 'resource')+'</span></h3>'+(g.d ? '<p class="why"><b>Why it matters</b>'+esc(g.d)+'</p>' : '')+'<ul class="res">'+g.items.map(li).join('')+'</ul></article>'; }).join('');
    if (s.id==='roles') h += '<p class="lede">Where each team starts, with the resources that fit its job.</p><div class="roles">'+P.roles.map(function(r){ return '<article class="role"><h3>'+esc(r.r)+'</h3>'+(r.why ? '<p class="why">'+esc(r.why)+'</p>' : '')+'<ul class="res">'+r.links.map(li).join('')+'</ul></article>'; }).join('')+'</div>';
    if (s.id==='series'){ if (P.series) h += '<div class="card"><p class="lede">'+esc(P.series.intro)+'</p><a class="btn" href="'+esc(P.series.url)+'">Open the IQ Series on GitHub</a><div class="tw"><table><thead><tr><th>Track</th><th>Episodes</th><th>Hands-on</th></tr></thead><tbody>'+(P.series.rows||[]).map(function(r){ return '<tr><td><b>'+esc(r[0])+'</b></td><td>'+esc(r[1])+'</td><td>'+esc(r[2])+'</td></tr>'; }).join('')+'</tbody></table></div></div>';
      if ((P.labs||[]).length) h += '<article class="card"><h3>Hands-on labs and community</h3><p class="why">'+esc(P.labsNote || 'Labs with their repositories, workshops and the community around Microsoft IQ.')+'</p><ul class="res">'+P.labs.map(li).join('')+'</ul></article>'; }
    if (s.id==='certs') h += (P.certNote ? '<p class="lede">'+esc(P.certNote)+'</p>' : '')+'<div class="tw"><table><thead><tr><th>Exam</th><th>Certification</th><th>Who it is for</th></tr></thead><tbody>'+P.certs.map(function(c){ return '<tr><td class="nw"><a href="'+esc(c.u)+'"><b>'+esc(c.c)+'</b></a></td><td>'+esc(c.n)+'</td><td>'+esc(c.w)+'</td></tr>'; }).join('')+'</tbody></table></div>';
    if (s.id==='days') h += (P.days.lede ? '<p class="lede">'+esc(P.days.lede)+'</p>' : '')+'<div class="tw"><table><thead><tr>'+P.days.cols.map(function(c){ return '<th>'+esc(c)+'</th>'; }).join('')+'</tr></thead><tbody>'+P.days.rows.map(function(r){ return '<tr>'+r.map(function(c, j){ return '<td>'+(j ? esc(c) : '<b>'+esc(c)+'</b>')+'</td>'; }).join('')+'</tr>'; }).join('')+'</tbody></table></div>';
    h += '</section>'; });
  return h+(P.footer ? '<footer>'+esc(P.footer)+'</footer>' : '')+'</main></body></html>'; }
function planStatus(m){ each(document.querySelectorAll('[data-gk-plans]'), function(s){ s.textContent = m; }); }
function planExport(btn){ var doc = planDoc(), name = planName(); window.__gk.lastDownload = {name:name, size:doc.length, html:doc, kind:'plan'}; download(name, doc);
  planStatus('Downloaded '+name+': '+planBits().join(', ')+'. Open it in any browser, share it or print it.'); flash(btn, 'Downloaded'); }
function planCopy(btn){ var t = planText(), h = '<h2 style="font-size:19px;margin:0 0 6px">'+esc(planTitle())+'</h2>'+planEmailHtml(); window.__gk.lastCopy = {text:t, html:h, n:libCount(), kind:'plan'}; copy(t, h, btn, 'Copied');
  planStatus('Copied the learning plan with every link: paste it into an email, a chat or a document.'); }
each(document.querySelectorAll('[data-gk-plann]'), function(el){ function f(){ var P = PLAN || {}, G = libSel(); el.innerHTML = '<span><b>'+libCount(G)+'</b> Learn resources</span><span><b>'+G.length+'</b> topics</span>'+((P.roles||[]).length ? '<span><b>'+P.roles.length+'</b> roles</span>' : '')+((P.certs||[]).length ? '<span><b>'+P.certs.length+'</b> certifications</span>' : ''); } VIEWS.push(f); f(); });
/* ---------- the email composer: the focus items lead, selected; the rest of the guide waits under More, unselected ---------- */
var FOCUS = (CFG.focus || []).filter(function(f){ return f && f.id; }), PARTS = CFG.parts || {}, INTERNAL = CFG.internal || [], LAST = null;
function isFocus(id){ return FOCUS.some(function(f){ return f.id===id; }); }
function secs(){ return Array.prototype.slice.call(document.querySelectorAll('main section[id]')).filter(function(s){ return s.id!=='cover' && s.id!=='feedback' && s.querySelector('h2'); }).map(function(s){ var h = s.querySelector('h2'), n = s.querySelector('.num'), g = s.querySelector('.eye'), l = s.querySelector('.ps-l, .lead');
  return {id:s.id, n:n ? n.textContent.trim() : '', t:h.textContent.trim(), g:g ? g.textContent.trim() : '', l:l ? l.textContent.trim() : '', el:s}; }); }
function secOf(id){ var S = secs(); for (var i = 0; i < S.length; i++) if (S[i].id===id) return S[i]; return null; }
function clean(el){ var c = el.cloneNode(true), body = c.querySelector(':scope > details > .ps-b');
  if (body) c = body; else { each(c.querySelectorAll(':scope > .sh, :scope > .lead'), function(x){ x.remove(); }); }
  each(c.querySelectorAll('.gk-lib'), function(x){ var d = document.createElement('div'); d.innerHTML = learnHtml(libSel()); x.parentNode.replaceChild(d, x); });
  each(c.querySelectorAll('script,style,button,input,select,textarea,svg,canvas,dialog,iframe,.gk-copy,.gk-plan,.acts,.ps-t,.nocopy'), function(x){ x.remove(); });
  each(c.querySelectorAll('details'), function(d){ var div = document.createElement('div'), s = d.querySelector(':scope > summary'); if (s){ var p = document.createElement('p'); p.innerHTML = '<b>'+esc(s.textContent.replace(/\s+/g, ' ').trim())+'</b>'; div.appendChild(p); s.remove(); } while (d.firstChild) div.appendChild(d.firstChild); d.parentNode.replaceChild(div, d); });
  each(c.querySelectorAll('table'), function(t){ t.setAttribute('style', 'border-collapse:collapse;width:100%;font-size:13px;margin:6px 0'); });
  each(c.querySelectorAll('th,td'), function(x){ x.setAttribute('style', 'border:1px solid #d1d1d1;padding:6px 8px;text-align:left;vertical-align:top'); });
  each(c.querySelectorAll('pre'), function(x){ x.setAttribute('style', 'white-space:pre-wrap;font-family:Consolas,monospace;font-size:12px;background:#f6f6f8;border:1px solid #e1dfdd;border-radius:6px;padding:8px'); });
  each(c.querySelectorAll('a[href^="#"]'), function(a){ a.removeAttribute('href'); });
  each(c.querySelectorAll('[class],[id],[data-q]'), function(x){ x.removeAttribute('class'); x.removeAttribute('id'); x.removeAttribute('data-q'); });
  return c.innerHTML; }
function nUrls(t){ return (String(t).match(/https?:\/\/[^\s)]+/g) || []).length; }
function secPart(s){ var head = (s.n ? s.n+' · ' : '')+s.t, T = [], seen = {}, links = 0; if (s.l) T.push(s.l);
  each(s.el.querySelectorAll('a[href^="http"]'), function(a){ if (seen[a.href]) return; seen[a.href] = 1; links++; T.push('- '+(a.textContent.replace(/\s+/g, ' ').trim() || a.href)+': '+a.href); });
  return {head:head, text:T.join('\n'), html:(s.l ? '<p><i>'+esc(s.l)+'</i></p>' : '')+clean(s.el), short:head, links:links}; }
function partOf(f){ var s = secOf(f.id), G, n;
  if (f.kind==='learn'){ G = libSel(); n = libCount(G); if (!n) return null; var sub = plural(n, 'resource')+' in '+plural(G.length, 'topic')+', grouped like the How it works tabs in the demo.';
    return {head:f.t, text:sub+'\n\n'+learnText(G), html:'<p style="margin:0 0 4px;color:#605e5c">'+esc(sub)+'</p>'+learnHtml(G), short:f.t+': '+plural(n, 'resource')+' in '+plural(G.length, 'topic')+': '+G.map(function(g){ return g.t+' ('+g.items.length+')'; }).join('; '), links:n}; }
  if (f.kind==='plan'){ G = libSel(); var pt = planText().split('\n').slice(1).join('\n');
    return {head:planTitle(), text:pt, html:planEmailHtml(), short:(f.t || 'Learning plan')+': '+planBits().join('; ')+'. Topics: '+G.map(function(g){ return g.t+' ('+g.items.length+')'; }).join('; '), links:nUrls(pt)}; }
  var P = PARTS[f.id]; if (!s && !P) return null; if (!P) return secPart(s);
  var fill = function(x, h){ return String(x || '').replace(/\[\[gk-pre:([\w-]+)\]\]/g, function(_, id){ var el = document.getElementById(id), t = el ? el.textContent : ''; return h ? esc(t) : t; }); }, ft = fill(P.text, false);
  return {head:(s && s.n ? s.n+' · ' : '')+(s ? s.t : f.t), text:ft, html:fill(P.html, true), short:(f.t || (s && s.t))+': '+(P.short || ''), links:nUrls(ft), prompts:!!P.prompts}; }
function build(o){ var items = [], subj = CFG.subject || document.title, prompts = false;
  FOCUS.forEach(function(f){ if (!o.f[f.id]) return; var p = partOf(f); if (p){ p.id = f.id; p.focus = f; items.push(p); if (p.prompts) prompts = true; } });
  secs().forEach(function(s){ if (isFocus(s.id) || !o.m[s.id]) return; var p = secPart(s); p.id = s.id; items.push(p); });
  if (items.length===1 && items[0].focus && items[0].focus.subj) subj = items[0].focus.subj;
  var text = [subj], html = '<h1 style="font-size:21px;margin:0 0 6px;color:#1b1a19">'+esc(subj)+'</h1>', links = 0, short = [];
  if (CFG.intro){ text.push(CFG.intro); html += '<p style="color:#605e5c;margin:0 0 8px">'+esc(CFG.intro)+'</p>'; }
  items.forEach(function(p, i){ links += p.links || 0; text.push('', p.head.toUpperCase(), p.text); html += '<h2 style="font-size:17px;margin:24px 0 6px;padding-top:12px;border-top:1px solid #e1dfdd;color:#1b1a19">'+esc(p.head)+'</h2>'+p.html; short.push((i+1)+'. '+p.short); });
  return {subject:subj, text:text.join('\n'), html:html, short:short.join('\n'), n:items.length, links:links, ids:items.map(function(p){ return p.id; }), prompts:prompts}; }
function fit(head, lines){ var out = head, tail = '\n… and the rest in the pasted version.';
  for (var i = 0; i < lines.length; i++){ var nx = out+'\n'+lines[i]; if (encLen(nx+(i < lines.length-1 ? tail : '')) <= LIMIT){ out = nx; continue; }
    var s = lines[i]; while (s.length > 30 && encLen(out+'\n'+s+'…'+tail) > LIMIT) s = s.slice(0, Math.floor(s.length*0.8));
    if (s.length > 30) out += '\n'+s.replace(/[\s,;:(]+[^\s,;:(]*$/, '')+'…';
    return out+tail; }
  return out; }
function mailto(B){ var to = (document.getElementById('gkmto')||{}).value || '', body = B.text, copied = false;
  if (encLen(body) > LIMIT){ copied = true; window.__gk.lastCopy = {text:B.text, html:B.html, kind:'mail'}; copy(B.text, B.html, null); body = fit('The full email is on your clipboard: paste it here. It has every link'+(B.prompts ? ' and the prompts in full' : '')+'.\n\nIncluded:', B.short.split('\n')); }
  var href = 'mailto:'+encodeURIComponent(to.trim()).replace(/%40/g, '@').replace(/%2C/gi, ',')+'?subject='+encodeURIComponent(B.subject)+'&body='+encodeURIComponent(body.replace(/\n/g, '\r\n'));
  window.__gk.lastMail = {href:href, length:href.length, body:body, full:B.text.length, sections:B.n, items:B.ids, links:B.links, copied:copied};
  try { var m = document.createElement('a'); m.href = href; m.style.display = 'none'; document.body.appendChild(m); m.click(); setTimeout(function(){ m.remove(); }, 300); } catch(err){}
  return copied; }
function mailDoc(B){ var b = cssVar('--brand') || '#0F6CBD'; return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(B.subject)+'</title><style>body{font-family:"Segoe UI",-apple-system,Arial,sans-serif;max-width:960px;margin:28px auto;padding:0 18px;color:#1b1a19;line-height:1.5}a{color:'+esc(b)+'}h1{color:'+esc(b)+'}pre{overflow-x:auto}</style></head><body>'+B.html+'</body></html>'; }
function topicBlock(f, num){ var h = '<section class="gk-mfl" data-gkf-box="'+esc(f.id)+'" aria-labelledby="gkmflt"><div class="gk-mflh"><label class="gk-ck gk-ckb"><input type="checkbox" data-gkf="'+esc(f.id)+'" checked aria-labelledby="gkmflt" aria-describedby="gkmfld"><span></span></label><div class="gk-mflt"><b id="gkmflt">'+(num ? '<span class="n">'+esc(num)+'</span>' : '')+'<span>'+esc(f.t)+'</span><span class="gk-tag">'+esc(f.tag || 'Leads the email')+'</span></b><span id="gkmfld">'+esc(f.d || '')+'</span></div></div>'
    + '<div class="gk-mflb"><span class="gk-mfln" data-gkln></span><button type="button" class="gk-btn" data-gkl="all">Select all</button><button type="button" class="gk-btn" data-gkl="none">Clear</button></div><div class="gk-mts" role="group" aria-label="Microsoft Learn topics">';
  LIB.topics.forEach(function(T){ var id = 'gkmt-'+slug(T.k);
    h += '<div class="gk-mt" data-cat="'+esc(T.k)+'"><div class="gk-mth"><label class="gk-ck" title="Select or clear '+esc(T.t)+'"><input type="checkbox" data-gkt="'+esc(T.k)+'" aria-label="Select all in '+esc(T.t)+'"><span></span></label><button type="button" class="gk-mtt" aria-expanded="false" aria-controls="'+id+'" title="'+esc(T.d)+'"><span class="gk-mtn">'+esc(T.t)+'</span><span class="gk-cn" data-gkc></span><i aria-hidden="true"></i></button></div>'
      + '<div class="gk-mtl" id="'+id+'" hidden>'+(T.d ? '<p class="gk-mtd">'+esc(T.d)+'</p>' : '')+T.items.map(function(x){ return '<label class="gk-mr"><input type="checkbox" data-gku="'+esc(x.c)+'"><span>'+esc(x.t)+'</span><i class="gk-lk k-'+kk(x.k)+'">'+esc(x.k)+'</i></label>'; }).join('')+'</div></div>'; });
  h += '</div>';
  if (f.kind==='plan'){ var bits = planBits().slice(1); if (bits.length) h += '<p class="gk-mfx">Also in the plan: '+esc(bits.join(', '))+'.</p>'; }
  return h+'</section>'; }
function pickSync(){ var d = document.getElementById('gkmd'); if (!d) return;
  each(d.querySelectorAll('input[data-gku]'), function(cb){ var c = !LIB.X[cb.getAttribute('data-gku')]; cb.checked = c; var r = cb.closest('.gk-mr'); if (r) r.classList.toggle('on', c); });
  each(d.querySelectorAll('.gk-mt'), function(box){ var T = topicOf(box.getAttribute('data-cat')); if (!T) return; var k = T.items.filter(isOn).length, g = box.querySelector('[data-gkt]'), n = box.querySelector('[data-gkc]');
    if (g){ g.checked = k===T.items.length; g.indeterminate = k>0 && k<T.items.length; } if (n) n.textContent = k===T.items.length ? String(k) : k+' of '+T.items.length; box.classList.toggle('off', !k); });
  var G = libSel(), c = d.querySelector('[data-gkln]'); if (c) c.textContent = libCount(G)+' of '+plural(LIB.items.length, 'resource')+' · '+plural(G.length, 'topic');
  count(); }
function chosen(){ var o = {f:{}, m:{}}; each(document.querySelectorAll('#gkmd input[data-gkf]'), function(cb){ if (cb.checked) o.f[cb.getAttribute('data-gkf')] = 1; }); each(document.querySelectorAll('#gkmd input[data-sec]'), function(cb){ if (cb.checked) o.m[cb.getAttribute('data-sec')] = 1; }); return o; }
function count(){ var d = document.getElementById('gkmd'); if (!d) return; var o = chosen(), parts = [];
  each(d.querySelectorAll('.gk-mfc, .gk-mi'), function(l){ var i = l.querySelector('input'); l.classList.toggle('on', !!(i && i.checked)); });
  each(d.querySelectorAll('.gk-mfl'), function(b){ b.classList.toggle('off', !o.f[b.getAttribute('data-gkf-box')]); });
  FOCUS.forEach(function(f){ if (!o.f[f.id]) return; if (f.kind==='learn' || f.kind==='plan') parts.push((f.kind==='plan' ? 'Learning plan with ' : '')+plural(libCount(), 'Learn resource')); else parts.push(f.short || f.t); });
  var m = Object.keys(o.m).length, total = d.querySelectorAll('input[data-sec]').length, mm = d.querySelector('[data-gkmore]'); if (m) parts.push(plural(m, 'more section'));
  if (mm) mm.textContent = plural(total, 'section')+' · '+(m ? m+' selected' : 'none selected');
  var nn = document.getElementById('gkmdn'); if (nn) nn.textContent = parts.join(' · ') || 'Nothing selected yet'; }
function status(t){ var s = document.getElementById('gkmds'); if (s) s.textContent = t; }
function trap(e){ if (e.key!=='Tab') return; var d = document.getElementById('gkmd'), F = Array.prototype.filter.call(d.querySelectorAll('button, [href], input, select, textarea, summary'), function(x){ return !x.disabled && x.getClientRects().length; }); if (!F.length) return; var a = F[0], z = F[F.length-1];
  if (e.shiftKey && document.activeElement===a){ e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement===z){ e.preventDefault(); a.focus(); } }
function md(){ var d = document.getElementById('gkmd'); if (d) return d;
  document.body.insertAdjacentHTML('beforeend', '<div class="gk-mdb" id="gkmdb"></div><div class="gk-md" id="gkmd" role="dialog" aria-modal="true" aria-labelledby="gkmdt" aria-describedby="gkmdd"><div class="gk-mdh"><span class="gk-mdi">'+MI+'</span><div><b id="gkmdt">'+esc(CFG.title || 'Email this guide')+'</b><span id="gkmdd">'+esc(CFG.lede || 'Choose what to send. Long emails are copied in full: paste them into the message.')+'</span></div><button type="button" class="gk-mdx" data-gkm="close" aria-label="Close">\u00d7</button></div><div class="gk-mdy" id="gkmdy"></div><div class="gk-mdf"><button type="button" class="gk-btn pri" data-gkm="mail">Open in email</button><button type="button" class="gk-btn" data-gkm="copy">Copy for email</button><button type="button" class="gk-btn" data-gkm="dl">Download HTML</button><span class="gk-mdn" id="gkmdn" aria-live="polite"></span><p class="gk-mds" id="gkmds" role="status" aria-live="polite"></p></div></div>');
  d = document.getElementById('gkmd');
  document.getElementById('gkmdb').addEventListener('click', close);
  d.addEventListener('change', function(e){ var t = e.target;
    if (t.hasAttribute('data-gku')) setOn([LIB.by[t.getAttribute('data-gku')]], t.checked);
    else if (t.hasAttribute('data-gkt')){ var T = topicOf(t.getAttribute('data-gkt')); if (T) setOn(T.items, t.checked); }
    count(); });
  d.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('[data-gkm],[data-gkg],[data-gkl],.gk-mtt'); if (!t) return;
    if (t.classList.contains('gk-mtt')){ var box = t.closest('.gk-mt'), open = t.getAttribute('aria-expanded')!=='true', L = document.getElementById(t.getAttribute('aria-controls')); t.setAttribute('aria-expanded', String(open)); box.classList.toggle('open', open); if (L) L.hidden = !open; return; }
    e.preventDefault();
    if (t.hasAttribute('data-gkl')){ setOn(LIB.items, t.getAttribute('data-gkl')==='all'); return; }
    if (t.hasAttribute('data-gkg')){ var on = t.getAttribute('data-on')==='1'; each(d.querySelectorAll('input[data-sec][data-grp="'+t.getAttribute('data-gkg')+'"]'), function(cb){ cb.checked = on; }); count(); return; }
    var a = t.getAttribute('data-gkm'); if (a==='close') return close(); var B = build(chosen());
    if (!B.n){ status('Choose at least one thing to send.'); return; }
    if (a==='copy'){ window.__gk.lastCopy = {text:B.text, html:B.html, kind:'mail'}; copy(B.text, B.html, t, 'Copied'); status('Copied '+plural(B.n, 'part')+' with '+plural(B.links, 'link')+'. Paste them into an email.'); }
    else if (a==='dl'){ var plan = B.ids.length===1 && FOCUS.some(function(f){ return f.id===B.ids[0] && f.kind==='plan'; }), doc = plan ? planDoc() : mailDoc(B), name = plan ? planName() : (slug(B.subject) || 'email')+'.html';
      window.__gk.lastDownload = {name:name, size:doc.length, html:doc, kind:plan ? 'plan' : 'mail'}; download(name, doc); status('Downloaded '+name+'.'); }
    else { var long = mailto(B); status(long ? 'Opened your email app with a short note. The full content is on your clipboard: paste it into the message.' : 'Opened your email app with '+plural(B.n, 'part')+'.'); } });
  d.addEventListener('keydown', trap);
  document.addEventListener('keydown', function(e){ if (e.key==='Escape' && d.classList.contains('on')){ e.preventDefault(); close(); } });
  VIEWS.push(pickSync);
  return d; }
function open(mode){ var d = md(), S = secs(); LAST = document.activeElement;
  var h = '<div class="gk-mto"><label for="gkmto">To</label><input id="gkmto" type="text" placeholder="Optional: email addresses, separated by commas" autocomplete="email"></div>';
  if (FOCUS.length){ h += '<div class="gk-mfs">'; FOCUS.forEach(function(f){ var s = secOf(f.id), num = s && s.n ? s.n : '';
      if (f.kind==='learn' || f.kind==='plan') h += topicBlock(f, num);
      else h += '<label class="gk-mfc on"><input type="checkbox" data-gkf="'+esc(f.id)+'" checked>'+(num ? '<span class="n">'+esc(num)+'</span>' : '')+'<span class="gk-mfct"><b>'+esc(f.t || (s && s.t) || f.id)+'</b>'+(f.d ? '<em>'+esc(f.d)+'</em>' : '')+'</span>'+(INTERNAL.indexOf(f.id)>=0 ? '<span class="x">Internal</span>' : '')+'</label>'; });
    h += '</div>'; }
  var rest = S.filter(function(s){ return !isFocus(s.id); }), groups = [], by = {};
  rest.forEach(function(s){ var g = s.g || 'Guide'; if (!by[g]){ by[g] = []; groups.push(g); } by[g].push(s); });
  if (rest.length) h += '<details class="gk-more"'+(FOCUS.length ? '' : ' open')+'><summary><span>More from this guide</span><em data-gkmore></em></summary><div class="gk-moreb">'+(CFG.note ? '<p class="gk-mnote">'+esc(CFG.note)+'</p>' : '')
    + groups.map(function(g){ return '<div class="gk-mg"><div class="gk-mgh"><b>'+esc(g)+'</b><button type="button" data-gkg="'+esc(g)+'" data-on="1" aria-label="Select all in '+esc(g)+'">All</button><button type="button" data-gkg="'+esc(g)+'" data-on="0" aria-label="Clear '+esc(g)+'">None</button></div><div class="gk-ms">'+by[g].map(function(s){ var on = !FOCUS.length && INTERNAL.indexOf(s.id)<0;
      return '<label class="gk-mi'+(on ? ' on' : '')+'"><input type="checkbox" data-sec="'+esc(s.id)+'" data-grp="'+esc(g)+'"'+(on ? ' checked' : '')+'>'+(s.n ? '<span class="n">'+esc(s.n)+'</span>' : '')+'<span class="t">'+esc(s.t)+'</span>'+(INTERNAL.indexOf(s.id)>=0 ? '<span class="x">Internal</span>' : '')+'</label>'; }).join('')+'</div></div>'; }).join('')+'</div></details>';
  document.getElementById('gkmdy').innerHTML = h; document.getElementById('gkmdy').scrollTop = 0; status(''); pickSync(); count();
  d.classList.add('on'); document.getElementById('gkmdb').classList.add('on'); var f = d.querySelector('#gkmto'); if (f) f.focus(); }
function close(){ var d = document.getElementById('gkmd'), b = document.getElementById('gkmdb'); if (d) d.classList.remove('on'); if (b) b.classList.remove('on'); if (LAST && LAST.focus && document.contains(LAST)){ try { LAST.focus(); } catch(e){} } LAST = null; }
document.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('[data-gk-mail],[data-gk-plan]'); if (!t) return; e.preventDefault();
  if (t.hasAttribute('data-gk-mail')) return open(t.getAttribute('data-gk-mail'));
  if (t.getAttribute('data-gk-plan')==='export') planExport(t); else planCopy(t); });
function pick(ids){ var o = {f:{}, m:{}}; if (!ids){ FOCUS.forEach(function(f){ o.f[f.id] = 1; }); return o; } ids.forEach(function(i){ if (isFocus(i)) o.f[i] = 1; else o.m[i] = 1; }); return o; }
function state(){ var d = document.getElementById('gkmd'), o = d ? chosen() : pick(), G = libSel(), more = d && d.querySelector('details.gk-more');
  return {open:!!(d && d.classList.contains('on')), order:d ? Array.prototype.map.call(d.querySelectorAll('input[data-gkf]'), function(x){ return x.getAttribute('data-gkf'); }) : FOCUS.map(function(f){ return f.id; }), f:o.f, m:o.m,
    learn:{n:libCount(G), of:LIB.items.length, topics:G.length, names:G.map(function(g){ return g.t; })}, more:{total:d ? d.querySelectorAll('input[data-sec]').length : 0, on:Object.keys(o.m).length, open:!!(more && more.open)}}; }
window.__gk.mail = {open:open, close:close, state:state, build:function(ids){ return build(pick(ids)); }, sections:function(){ return secs().map(function(s){ return {id:s.id, n:s.n, t:s.t, g:s.g, focus:isFocus(s.id)}; }); }};
window.__gk.lib = {sel:libSel, count:function(){ return libCount(); }, topics:function(){ return LIB.topics.map(function(T){ return {k:T.k, t:T.t, n:T.items.length, on:T.items.filter(isOn).length}; }); }, set:function(k, on){ var T = topicOf(k); setOn(T ? T.items : [LIB.by[canon(k)]], on!==false); }};
window.__gk.plan = {title:planTitle, text:planText, html:planEmailHtml, doc:planDoc, name:planName, export:function(){ planExport(null); }, copy:function(){ planCopy(null); }};
})();"""


# ---------------- Value and ROI: the same arithmetic as the demo's Impact view, framed for the reader ----------------
SCN = ("conservative", "expected", "stretch")


def _money(v):
    return f"${half_up(v / 1e6, 1):.1f}M" if v >= 1e6 else (f"${int(half_up(v / 1000)):,}K" if v >= 1000 else f"${int(half_up(v)):,}")


def value_calc(V, key):
    s = V["scenarios"][key]
    v = lambda k: float((V["inputs"].get(k) or {}).get("value") or 0)
    per = v("volumePerMonth") * 12
    hours = per * v("minutesPerItem") / 60 * s["timeReduction"] * s["adoption"]
    avoided = per * v("errorRate") * s["errorReduction"] * s["adoption"]
    return {"hours": hours, "avoided": avoided, "annual": hours * v("loadedRatePerHour") + avoided * v("costPerError"),
            "capacity": hours / float(V.get("productiveHoursPerPerson") or 1800)}


SRC = {"you-told-us": ("Customer number", "ok"), "benchmark": ("Public benchmark", "pub"), "assumption": ("Assumption to replace", "as"), "not-provided": ("Not provided", "np")}


def value_roi(D, lead_kpi=""):
    V = D["impact"]["value"]
    dsc = V.get("defaultScenario", "expected")
    r = {k: value_calc(V, k) for k in SCN}
    inp = V["inputs"]
    order = ["volumePerMonth", "minutesPerItem", "loadedRatePerHour", "errorRate", "costPerError"]
    rows = ""
    for k in order:
        x = inp.get(k) or {}
        pct = k == "errorRate"
        val = x.get("value")
        shown = "" if val is None else (f"{val * 100:g}" if pct else f"{val:g}")
        lab, cls = SRC.get(x.get("source", "assumption"), ("Assumption to replace", "as"))
        cite = (x.get("cite") or {})
        rows += (f'<tr><th scope="row"><label for="gv-{k}">{E(x.get("label", k))}</label></th><td><input type="number" id="gv-{k}" data-gv="{k}"{" data-pct=1" if pct else ""} value="{shown}" step="any" min="0"></td>'
                 f'<td>{E("%" if pct else x.get("unit", ""))}</td><td><span class="gk-src {cls}">{E(lab)}</span>' + (f'<br><a href="{E(cite["url"])}" target="_blank" rel="noopener noreferrer">{E(cite.get("title", "Source"))}</a>' if cite.get("url") else "") + f'</td><td class="gk-mut">{E(x.get("note", ""))}</td></tr>')
    rates = "".join(f'<tr><th scope="row">{lab}</th>' + "".join(f'<td><input type="number" data-gr="{k}.{rk}" value="{V["scenarios"][k][rk] * 100:g}" min="0" max="100" step="1" aria-label="{lab}, {k}"> %</td>' for k in SCN) + "</tr>"
                    for rk, lab in (("timeReduction", "Hands-on time reduction"), ("adoption", "Adoption"), ("errorReduction", "Fewer costly outcomes")))
    LL = V.get("leverLabels") or {}
    data = json.dumps({"V": V}, ensure_ascii=False).replace("</", "<\\/")
    return ('<div class="gk-val" id="gkv">'
            f'<div class="gk-vh"><div class="gk-seg" role="group" aria-label="Scenario">' + "".join(f'<button type="button" data-gs="{k}" class="{"on" if k == dsc else ""}">{k.capitalize()}</button>' for k in SCN) + '</div>'
            f'<div class="gk-big"><span>Estimated annual value · <b data-go="scn">{dsc.capitalize()}</b></span><strong data-go="annual">{_money(r[dsc]["annual"])}</strong><em>Range <b data-go="range">{_money(r["conservative"]["annual"])} to {_money(r["stretch"]["annual"])}</b> per year</em></div>'
            f'<div class="gk-tiles"><div><b data-go="hours">{int(half_up(r[dsc]["hours"] / 10)) * 10:,}</b><span>hours returned a year</span></div><div><b data-go="capacity">{half_up(r[dsc]["capacity"], 1):g}</b><span>people-equivalents redirected to higher-value work</span></div>'
            f'<div><b data-go="avoided">{int(half_up(r[dsc]["avoided"])):,}</b><span>{E(V.get("outcomeLabel") or "costly outcomes")} avoided a year</span></div></div></div>'
            + (f'<p class="gk-kpi"><b>Ties to the customer KPI:</b> {E(lead_kpi)}</p>' if lead_kpi else "")
            + f'<div class="gk-two"><div><p class="gk-t">{E(LL.get("time") or "Time returned")}</p><p class="gk-lv" data-go="timeValue"></p></div><div><p class="gk-t">{E(LL.get("quality") or "Fewer costly outcomes")}</p><p class="gk-lv" data-go="qualityValue"></p></div></div>'
            f'<details class="gk-acc"><summary>Assumptions and scenario rates · edit to test the customer\'s numbers</summary><div class="gk-tw"><table class="gk-rt gk-in"><thead><tr><th>Input</th><th>Value</th><th>Unit</th><th>Source</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<div class="gk-tw"><table class="gk-rt gk-in"><thead><tr><th>Rate</th><th>Conservative</th><th>Expected</th><th>Stretch</th></tr></thead><tbody>{rates}</tbody></table></div>'
            '<p><button type="button" class="gk-btn" data-gv-reset="1">Reset to the demo</button> <button type="button" class="gk-btn" data-gv-copy="1">Copy the value case</button></p>'
            '<p class="gk-mut">Annual value = hours returned × loaded cost per hour + costly outcomes avoided × cost of one. Hours returned = items a year × hands-on minutes ÷ 60 × time reduction × adoption. The demo\'s Impact view runs the same model.</p></details>'
            f'<script type="application/json" id="gkv-data">{data}</script></div>')


VALUE_JS = r"""(function(){
var box = document.getElementById('gkv'); if (!box) return; var D0 = JSON.parse(document.getElementById('gkv-data').textContent).V, V = JSON.parse(JSON.stringify(D0)), scn = V.defaultScenario || 'expected';
function money(v){ return v>=1e6 ? '$'+(v/1e6).toFixed(1)+'M' : (v>=1000 ? '$'+Math.round(v/1000).toLocaleString('en-US')+'K' : '$'+Math.round(v).toLocaleString('en-US')); }
function num(k){ var x = V.inputs[k]; return x && x.value!=null ? Number(x.value) : 0; }
function calc(k){ var s = V.scenarios[k], per = num('volumePerMonth')*12, h = per*num('minutesPerItem')/60*s.timeReduction*s.adoption, av = per*num('errorRate')*s.errorReduction*s.adoption; return {hours:h, avoided:av, tv:h*num('loadedRatePerHour'), qv:av*num('costPerError'), annual:h*num('loadedRatePerHour')+av*num('costPerError'), cap:h/(Number(V.productiveHoursPerPerson)||1800)}; }
function out(k, t){ Array.prototype.forEach.call(box.querySelectorAll('[data-go="'+k+'"]'), function(el){ el.textContent = t; }); }
function render(){ var r = calc(scn), lo = calc('conservative'), hi = calc('stretch'); out('scn', scn.charAt(0).toUpperCase()+scn.slice(1)); out('annual', money(r.annual)); out('range', money(lo.annual)+' to '+money(hi.annual));
  out('hours', (Math.round(r.hours/10)*10).toLocaleString('en-US')); out('capacity', String(Math.round(r.cap*10)/10)); out('avoided', Math.round(r.avoided).toLocaleString('en-US')); out('timeValue', money(r.tv)+' a year'); out('qualityValue', money(r.qv)+' a year');
  Array.prototype.forEach.call(box.querySelectorAll('[data-gs]'), function(b){ b.classList.toggle('on', b.getAttribute('data-gs')===scn); }); }
function load(){ Array.prototype.forEach.call(box.querySelectorAll('[data-gv]'), function(i){ var x = V.inputs[i.getAttribute('data-gv')]; i.value = x && x.value!=null ? (i.hasAttribute('data-pct') ? Math.round(x.value*1000)/10 : x.value) : ''; });
  Array.prototype.forEach.call(box.querySelectorAll('[data-gr]'), function(i){ var p = i.getAttribute('data-gr').split('.'); i.value = Math.round(V.scenarios[p[0]][p[1]]*100); }); }
box.addEventListener('input', function(e){ var i = e.target, k = i.getAttribute('data-gv'), r = i.getAttribute('data-gr'), v = parseFloat(i.value);
  if (k){ V.inputs[k] = V.inputs[k] || {}; V.inputs[k].value = isNaN(v) ? null : (i.hasAttribute('data-pct') ? v/100 : v); }
  if (r && !isNaN(v)){ var p = r.split('.'); V.scenarios[p[0]][p[1]] = Math.max(0, Math.min(100, v))/100; } render(); });
box.addEventListener('click', function(e){ var b = e.target.closest('button'); if (!b) return;
  if (b.hasAttribute('data-gs')){ scn = b.getAttribute('data-gs'); render(); }
  if (b.hasAttribute('data-gv-reset')){ V = JSON.parse(JSON.stringify(D0)); load(); render(); }
  if (b.hasAttribute('data-gv-copy')){ var r = calc(scn), lo = calc('conservative'), hi = calc('stretch'), t = 'Value hypothesis ('+scn+'): '+money(r.annual)+' a year; range '+money(lo.annual)+' to '+money(hi.annual)+'.\n'+Object.keys(V.inputs).filter(function(k){ return V.inputs[k] && V.inputs[k].value!=null; }).map(function(k){ var x = V.inputs[k]; return '- '+(x.label||k)+': '+(k==='errorRate' ? Math.round(x.value*1000)/10+'%' : x.value)+' '+(x.unit||'')+' ('+(x.source||'assumption')+')'; }).join('\n');
    try { navigator.clipboard.writeText(t).then(function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Copy the value case'; }, 1400); }); } catch(x){ window.prompt('Copy this text:', t); } } });
render(); })();"""


# ---------------- Agent blueprint: the spec both build paths start from ----------------
STG_NAME = {"investigates": "Investigates", "alternatives": "Develops alternatives", "coordinates": "Coordinates", "executes": "Executes approved work", "monitors": "Monitors"}
STG_ORDER = ["investigates", "alternatives", "coordinates", "executes", "monitors"]
IQN = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ"}
IQC = {"work": "#0078D4", "fabric": "#1FB89A", "foundry": "#7B5CD6", "web": "#F2A900"}


def _initials(n):
    return "".join(w[0] for w in re.split(r"\s+", n) if w and w[0].isalnum())[:2].upper()


def _pat_of(O, aid):
    for s in O.get("segments") or []:
        if aid in (s.get("agents") or []):
            return s.get("pattern")
    p = O.get("pattern") or "sequential"
    return "sequential" if p == "combined" else p


def _link(O, a, b):
    """The connector between two agents in the blueprint flow: ‖ when they run at the same time, ⇄ in a group chat, → otherwise."""
    if a["stage"] == b["stage"] and a["stage"] not in ("executes", "monitors") and a["id"] not in (b.get("dependsOn") or []) and b["id"] not in (a.get("dependsOn") or []):
        pa, pb = _pat_of(O, a["id"]), _pat_of(O, b["id"])
        if pa == pb == "group-chat":
            return '<span class="bpk-ar chat" title="Take turns in one thread">⇄</span>'
        if pa == pb and pa in ("concurrent", "manager", "magentic"):
            return '<span class="bpk-ar par" title="Run at the same time">‖</span>'
    return '<span class="bpk-ar">→</span>'


def blueprint(D, instructions):
    sc = D["scenario"]
    ags = sorted(sc["agents"], key=lambda a: STG_ORDER.index(a["stage"]) if a["stage"] in STG_ORDER else 9)
    per = D["meta"].get("persona") or {}
    tbn = {t["id"]: t["name"] for t in D["architecture"].get("toolboxes", [])}
    O = sc.get("orchestration") or {}
    wq = {a["id"]: v for a, v in webiq_agents(D)}
    flow = ""
    gate_done = False
    for i, a in enumerate(ags):
        gate_now = False
        if a["stage"] in ("executes", "monitors") and not gate_done:
            flow += f'<span class="bpk-ar">→</span><span class="bpk-g"><b>{E(per.get("name", "Decision-maker"))}</b>approves, revises or rejects</span>'
            gate_done = gate_now = True
        flow += ((f'<span class="bpk-ar">→</span>' if gate_now else _link(O, ags[i - 1], a)) if i else "") + f'<span class="bpk-n" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}"><i>{E(_initials(a["name"]))}</i><b>{E(a["name"])}</b>{E(STG_NAME.get(a["stage"], a["stage"]))}</span>'
    md_lines = [f"# Agent blueprint: {D['meta'].get('useCase', '')} ({D['meta'].get('customer', '')})", "",
                f"Team: {len(ags)} agents, {pattern_summary(O)}. Human decision: {per.get('role', '')}.", ""]
    cards = ""
    for a in ags:
        c = a.get("contract") or {}
        deps = ", ".join(next((x["name"] for x in ags if x["id"] == d), d) for d in a.get("dependsOn", [])) or "Starts the work"
        lists = "".join(f'<div><p class="gk-t">{t}</p><ul>' + "".join(f"<li>{E(x)}</li>" for x in c.get(k, [])) + "</ul></div>" for k, t in (("inputs", "Receives"), ("outputs", "Hands off"), ("instructions", "Instructions"), ("failure", "When something fails"), ("tests", "Acceptance tests")) if c.get(k))
        cards += (f'<details class="bpk-a"><summary><span class="bpk-av" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}">{E(_initials(a["name"]))}</span><div><b>{E(a["name"])}</b><span>{E(STG_NAME.get(a["stage"], ""))} · {E(RT.get(a["runtime"], a["runtime"]))} · {E(a.get("model", ""))} model</span></div>'
                  + "".join(f'<i class="bpk-iq" style="--c:{IQC[k]}">{IQN[k]}</i>' for k in a.get("iq", [])) + '</summary>'
                  f'<div class="bpk-b"><p>{E(a.get("role", ""))}</p><p class="gk-mut"><b>Waits for:</b> {E(deps)} · <b>Toolboxes:</b> {E(", ".join(tbn.get(t, t) for t in a.get("toolboxes", [])))} · <b>Tools:</b> {E(", ".join(a.get("tools", [])))}'
                  + (f' · <b>Web IQ:</b> {E(", ".join(wq[a["id"]]))}' if a["id"] in wq else "") + '</p>'
                  f'<div class="bpk-c">{lists}</div><details class="gk-code"><summary><span>Agent instructions</span><em>ready for Foundry</em><button type="button" class="gk-copy" data-gk-copy="bpk-{E(a["id"])}">Copy</button></summary><pre id="bpk-{E(a["id"])}">{E(instructions(a))}</pre></details></div></details>')
        md_lines += [f"## {a['name']} ({STG_NAME.get(a['stage'], a['stage'])})", a.get("role", ""), f"- Runtime: {RT.get(a['runtime'], a['runtime'])}; model {a.get('model', '')}; waits for {deps}",
                     f"- Toolboxes: {', '.join(tbn.get(t, t) for t in a.get('toolboxes', []))}; tools: {', '.join(a.get('tools', []))}"] + ([f"- Web IQ: {', '.join(wq[a['id']])}"] if a["id"] in wq else []) + [f"- {t}: {'; '.join(c.get(k, []))}" for k, t in (("inputs", "Receives"), ("outputs", "Hands off"), ("failure", "On failure")) if c.get(k)] + [""]
    pat_name = _pat_name(O)
    head = (f'<div class="bpk-h"><div><b>{len(ags)} agents · {E(pat_name)}</b>'
            f'<span>{E(O.get("patternWhy") or O.get("rationale", ""))}</span></div><button type="button" class="gk-btn pri" data-gk-copy="bpk-md">Copy blueprint (Markdown)</button></div>')
    budget = (f'<p class="gk-mut">Budget per {E(((D.get("meta") or {}).get("recordNoun")) or "case")}: {E(O.get("maxTurns"))} turns · {E(O.get("maxToolCalls"))} tool calls · {E(O.get("timeoutSeconds"))} s. {E(O.get("failurePolicy", ""))}</p>' if O else "")
    return (f'<div class="bpk">{head}<div class="bpk-f">{flow}</div>{budget}<div class="bpk-l">{cards}</div><pre id="bpk-md" hidden>{E(chr(10).join(md_lines))}</pre></div>')


def _pat_name(O):
    return "concurrent readers, then serial writes" if O.get("pattern") == "concurrent" else pattern_summary(O).lower().replace("magentic", "Magentic")


# ---------------- Web IQ Playground: this demo's own questions, to run live (both guides; a link out, nothing calls Web IQ) ----------------
WQ_NAME = {"auto": "Auto", "web": "Web", "news": "News", "images": "Images", "videos": "Videos", "places": "Places", "browse": "Browse"}


def webiq_play(D):
    """iqx.webiq.playground, as build_demo.fill_iqx derives it from the demo."""
    return (((D.get("iqx") or {}).get("webiq") or {}).get("playground")) or {}


def webiq_agents(D):
    """[(agent, ["Auto (Advanced)", "Browse"])]: the Web IQ verticals each agent calls, while its context keeps Web IQ."""
    by = {a["id"]: a for a in D["scenario"]["agents"]}
    out = []
    for g in webiq_play(D).get("agents") or []:
        a = by.get(g.get("id"))
        if a and "web" in (a.get("iq") or []):
            out.append((a, [WQ_NAME.get(v, v) + (" (Advanced)" if v == "auto" and g.get("advanced") else "") for v in g.get("verticals") or []]))
    return out


def webiq_try(D, uid="gkwq", lead=""):
    """The Web IQ Playground exercise: one row per vertical with this demo's sample query (Copy), the field it goes into, what to
    look for and who uses that vertical in the demo, under a link that opens the Playground in a new tab."""
    P = webiq_play(D); T = P.get("tests") or []
    if not T:
        return ""
    blank = ' target="_blank" rel="noopener noreferrer"'

    def q(i, lbl, text):
        tag = f"<em>{E(lbl)}</em>" if lbl else ""
        return f'<div class="gk-wqq">{tag}<code id="{uid}-{i}">{E(text)}</code><button type="button" class="gk-btn" data-gk-copy="{uid}-{i}"><span>Copy</span></button></div>'
    rows = ""
    for t in T:
        cell = (q(t["k"] + "-url", "URL", t["url"]) + q(t["k"], "Query", t["q"])) if t.get("url") else q(t["k"], "", t["q"])
        tip = f'<p class="gk-mut">{E(t["tip"])}</p>' if t.get("tip") else ""
        who = E(", ".join(t.get("by") or [])) or '<span class="gk-mut">Not used yet</span>'
        rows += (f'<tr data-wq="{E(t["k"])}"><td><b>{E(t["name"])}</b><span class="gk-wqd">\u201c{E(t["d"])}\u201d</span><span class="gk-wqf">{E(t["field"])}</span></td>'
                 f'<td>{cell}{tip}</td><td>{E(t["look"])}</td><td>{who}</td></tr>')
    Qt = P.get("quote") or {}
    return (f'<div class="gk-wq" id="{uid}"><div class="gk-wqh"><div><b>{E(P.get("title", ""))}</b><span>{E(lead or P.get("lead", ""))}</span></div>'
            f'<a class="gk-btn pri" href="{E(P.get("url", ""))}"{blank}>{E(P.get("link", ""))}</a></div>'
            '<ol class="gk-wqs">' + "".join(f"<li>{E(s)}</li>" for s in P.get("steps") or []) + "</ol>"
            '<div class="gk-wqtw"><table class="gk-wqt"><thead><tr><th>Vertical</th><th>Sample query from this demo</th><th>Look for</th><th>Used in the demo by</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            + (f'<p class="gk-wqn">\u201c{E(Qt.get("text", ""))}\u201d <a href="{E(Qt.get("u", ""))}"{blank}>{E((P.get("product") or {}).get("t", "Microsoft Web IQ"))}</a></p>' if Qt.get("text") else "")
            + f'<p class="gk-mut">{E(P.get("descNote", ""))} <a href="{E(P.get("portal", ""))}"{blank}>Web IQ portal</a> · {E(P.get("rule", ""))} {E(P.get("linkOut", ""))}</p></div>')


def blueprint_mail(D):
    """The agent blueprint for email, in replay order: what each agent does, its runtime, model family and toolboxes, what it
    receives and what it hands off, with the human decision where the flow pauses. Full text and HTML, plus a one-line summary."""
    sc = D["scenario"]; O = sc.get("orchestration") or {}; per = D["meta"].get("persona") or {}
    ags = sorted(sc["agents"], key=lambda a: STG_ORDER.index(a["stage"]) if a["stage"] in STG_ORDER else 9)
    tbn = {t["id"]: t["name"] for t in D["architecture"].get("toolboxes", [])}
    wq = {a["id"]: v for a, v in webiq_agents(D)}
    who = ", ".join(x for x in (per.get("name"), per.get("role")) if x) or "A person"
    gate = f"Human decision: {who} approves, revises or rejects. Nothing changes before that."
    lead = f"{len(ags)} agents, {_pat_name(O)}. The agents in replay order:"
    T, H = [lead], [f'<p style="margin:0 0 6px">{E(lead)}</p>']
    gate_h = f'<p style="margin:8px 0;padding:6px 10px;border-radius:8px;background:#fff4e0;color:#5c3d00"><b>{E(gate)}</b></p>'
    done = False
    for i, a in enumerate(ags, 1):
        if a["stage"] in ("executes", "monitors") and not done:
            done = True; T += ["", gate]; H.append(gate_h)
        c = a.get("contract") or {}
        rt = RT.get(a.get("runtime"), a.get("runtime", "")) + (f" ({a.get('framework') or 'Agent Framework'})" if a.get("runtime") == "hosted" else "")
        rows = [(k, v) for k, v in (("What it does", a.get("role", "")), ("Runtime", rt), ("Model family", a.get("model", "")),
                                    ("Toolboxes", ", ".join(tbn.get(t, t) for t in a.get("toolboxes", []))), ("Web IQ", ", ".join(wq.get(a["id"], []))),
                                    ("Receives", "; ".join(c.get("inputs") or [])), ("Hands off", "; ".join(c.get("outputs") or []))) if v]
        T += ["", f"{i}. {a['name']} · {STG_NAME.get(a['stage'], a['stage'])}"] + [f"   {k}: {v}" for k, v in rows]
        H.append('<div style="border:1px solid #e3e8ef;border-radius:10px;padding:8px 12px;margin:6px 0">'
                 f'<p style="margin:0 0 4px"><b>{i}. {E(a["name"])}</b> <span style="color:#605e5c">· {E(STG_NAME.get(a["stage"], a["stage"]))}</span></p>'
                 '<table style="border-collapse:collapse;font-size:13px">' + "".join(f'<tr><td style="color:#605e5c;padding:2px 14px 2px 0;vertical-align:top;white-space:nowrap">{E(k)}</td><td style="padding:2px 0;vertical-align:top">{E(v)}</td></tr>' for k, v in rows) + '</table></div>')
    if not done:
        T += ["", gate]; H.append(gate_h)
    short = f"{len(ags)} agents in replay order ({', '.join(a['name'] for a in ags)}); human decision: {per.get('role') or 'a person'}"
    return {"text": "\n".join(T), "html": "".join(H), "short": short}


def highlight(text, terms):
    """Escape a prompt and mark every scenario-specific value in one pass, so readers see what was customized."""
    out = E(text)
    alts = sorted({E(t) for t in terms if t and len(t) > 2}, key=len, reverse=True)
    if not alts:
        return out, 0
    rx = re.compile(r"(?<![\w-])(" + "|".join(re.escape(a) for a in alts) + r")(?![\w-])")
    n = len(rx.findall(out))
    return rx.sub(r"<mark>\1</mark>", out), n


def scenario_terms(D):
    M = D["meta"]
    sc = D["scenario"]
    F = D.get("foundryIQ") or {}
    terms = [M.get("customer"), M.get("customerShort"), M.get("useCase"), M.get("appName"), (M.get("persona") or {}).get("role"), (M.get("persona") or {}).get("name"), sc.get("recordId")]
    terms += [a["name"] for a in sc["agents"]] + [t["name"] for t in D["architecture"].get("toolboxes", [])]
    terms += [(F.get("kb") or {}).get("name"), ((D.get("fabricIQ") or {}).get("ontology") or {}).get("name")]
    terms += [m.get("name") for m in (D.get("fabricIQ") or {}).get("models", [])] + [s.get("name") for s in F.get("sources", []) if s.get("name")]
    return [t for t in terms if isinstance(t, str)]


def prompt_block(pid, title, text, D, num):
    body, n = highlight(text, scenario_terms(D))
    return (f'<details class="gk-code gk-pr" id="{pid}-box"><summary><span class="gk-pn">{num}</span><span>{E(title)}</span><em>{n} scenario values highlighted</em>'
            f'<button type="button" class="gk-copy" data-gk-copy="{pid}">Copy</button></summary><pre id="{pid}">{body}</pre></details>')

# ---------- the labels a guide may name in bold (shared by the Demo Guide and the Seller Prep Guide checks)
XP_KEYS = ("console", "website", "teams", "voice", "copilot")
CH_NAME = {"console": "Operations console", "copilot": "Microsoft Copilot", "teams": "Teams channel", "website": "Customer website", "voice": "Voice agent"}


def _xp_list(D):
    """The experiences the demo shows: experiences.include in tab order, else every experience with data."""
    X = D.get("experiences") or {}; inc = X.get("include")
    if isinstance(inc, list) and inc:
        return [k for k in inc if k in XP_KEYS and (k == "console" or (k == "copilot" and D.get("m365")) or (k not in ("console", "copilot") and X.get(k)))]
    return ["console"] + [k for k in ("website", "teams", "voice") if X.get(k)] + (["copilot"] if D.get("m365") else [])


def _oiq_name(D):
    return (((D.get("iqx") or {}).get("orgIQ") or {}).get("name")) or ((D["meta"].get("customerShort") or D["meta"]["customer"]) + " IQ")


KEY_LABEL = re.compile(r"[A-Z?]|Esc|F11|Space|Enter|Tab|Shift|[←→↑↓]")


def demo_labels(D, extra=()):
    """Every control, tab, record, name and number a guide may set in bold as something to select or point to in the demo
    (the walkthrough Do steps, the operator script's clicks). extra: more labels, such as the demo file name."""
    sc = D["scenario"]; M = D.get("m365") or {"turns": [], "suggestions": []}
    labels = {sc["launchLabel"], "See the impact", "How it works", "Sources", "Guided tour", "Reset", "Skip replay", "Reset scenario", "Play the request", "Play the handoffs",
              "Ask the question", "Run the retrieval", "Show all", "Next", "Back", "Finish", "Run optimization", "Promote winner", "Optimize with Agent Optimizer",
              "Open in Microsoft Copilot", "Conservative", "Expected", "Stretch", "References", "Customization", "See the trust controls", "Versus traditional RAG", "How it answers", "Knowledge graph", "Walk the graph", "Open the plugin", "Play: one plugin, many agents", "Continue in Cowork", "Stay in Chat", "Promote", "Phone line", "Website voice", "Action receipts", "Walk the loop", "Follow the data", "Where the data comes from", "From models to meaning", "Current landscape", "Play the transition", "With OneLake", "How the ontology is used", "Reaches the ontology through", "What it did", "Show reasoning", "Hide reasoning", "Talk to your data", "Got it", "Before agents", "With agents", "See it with agents", "Send to Agent Optimizer", "+ New optimization run", "Add to evaluation dataset", "Open Insights", "Continuous improvement", "Traces", "Insights", "Monitor", "Evaluation", "Optimize", "Details", "Fabric IQ · from your data to meaning", "Agent details · harness and models", "Agents and Copilot today", "See how the ontology works", "Watch it evolve", "Evolve to version 2", "One case", "Entity types", "How it evolves", "Entity", "Ways in", "Open SKILL.md", "Browse the plugin files", "Compare all agents side by side", "Close", "Copy", "Web IQ", "Walk the call", "What it provides", "Where it's used", "Versus open web search", "Test it in the Playground", "Open the Web IQ Playground", "Show all", "Data Everywhere Unlocked for Agents", "Current landscape", "Value you have today", "Adjust the estimate", "Change the platform", "Side by side", "From RAG to Foundry IQ", "Play the evolution", "How the query is built", "Show the design", "Select all on this tab", "Copy list", "3D", "Flat", "Powered by", "Returned", "Extended to agents through Fabric IQ", "Foundry IQ knowledge sources", "How knowledge graphs work", "Learn more", "Copy selected", "Select all", "Copy table", "Reset edits", "Rubric evaluators", "Copy as JSON", "Multi-IQ grounding", "Save as new version", "Add dimension",
              "Copy assumptions", "Why a toolbox", "One copy, any engine",
              "Agents working together", "Harness and models", "Agent details", "Show each step's details", "Show each step\u2019s details", "Open", "Send", "Dashboard", "Post", "Edit"}
    pn = D["meta"].get("platformName") or "Microsoft IQ"
    labels |= {_oiq_name(D) + " · business plugins", _oiq_name(D) + " business plugin"}
    labels |= {"Fabric IQ · from models to meaning", "Foundry IQ · knowledge agents can trust", D["meta"].get("platformTab") or ("Microsoft IQ · how it fits together" if pn == "Microsoft IQ" else pn), "How it works · " + pn}
    labels |= {o["label"] for o in sc["hitl"]["options"]} | set(((D.get("iqx") or {}).get("ask") or {}).get("options", [])) | {"Open " + ((((D.get("iqx") or {}).get("loop") or {}).get("slug")) or "") + " in Foundry"} | {p["q"] for p in D["chat"]["prompts"]} | set(M.get("suggestions", [])) | {t["user"] for t in M["turns"]}
    for t in M["turns"]:
        if t.get("card"): labels |= {t["card"].get("primary"), t["card"].get("secondary")}
    labels |= {sc["recordId"]} | {a["name"] for a in sc["agents"]} | {r["id"] for r in D["records"]}
    X = D.get("experiences") or {}; shown = _xp_list(D)
    labels |= {CH_NAME[k] for k in shown} | {"Restart", "Next handoff", "Play the handoffs", "Save blueprint", "Copy blueprint", "Copy image", "Save image", "Copy as JSON", "Open a saved blueprint", "Reset to the demo", "Edit", "Done", "Expand all", "Copy prompt", "+ Add an agent", "+ Add a toolbox", "+ Add a tool…", "Citations", "More"}
    if "console" not in shown: labels |= {"How it works"}
    if "copilot" in shown: labels |= {"Open in Microsoft Copilot", "Open Microsoft Copilot"}
    if "website" in shown or "teams" in shown: labels |= {"Behind the scenes"}
    if "voice" in shown: labels |= {"Start the call", "Next line", "Pause", "Resume", "Replay", "Trace", "Agent setup", "Audio off", "Audio on", "Voices", "Agent voice", "Caller voice"}
    labels |= {{"website": "Open the customer website", "teams": "Open the Teams channel", "voice": "Start the voice agent"}[k] for k in shown if k in ("website", "teams", "voice")}
    W = (X.get("website") or {}) if "website" in shown else {}
    labels |= {t.get("user") for t in W.get("turns", [])} | {(W.get("launch") or {}).get("label"), (W.get("hero") or {}).get("cta"), (W.get("assistant") or {}).get("name")}
    for th in ((X.get("teams") or {}) if "teams" in shown else {}).get("threads", []): labels |= set((th.get("reply") or {}).get("actions", []))
    def _dur(v):
        v = int(round(v)); return f"{v}s" if v < 60 else (f"{v // 60}m" + (f" {v % 60}s" if v % 60 else ""))
    for t in M["turns"]:
        tot = sum(st.get("secs", 0) for st in t.get("steps", [])) + (t["composeSecs"] if t.get("composeSecs") is not None else (3 if t.get("kind") == "data" else 4))
        labels |= {"Reasoning for " + _dur(tot), "Sources · " + str(len(t.get("cites", [])))}
    labels |= {"Auto"}
    labels |= {k.get("label") for k in D.get("kpis") or [] if isinstance(k, dict)}
    Q = D.get("queue") or {}
    for key in ("columns", "filters", "tabs", "stages"):
        for x in Q.get(key) or []:
            labels.add(x if isinstance(x, str) else (x or {}).get("label") or (x or {}).get("name"))
    labels |= {t.get("title") for t in D.get("tour") or [] if isinstance(t, dict)} | set(extra or ())
    labels |= {"← Dashboard", "Compare in the Agent Optimizer", "Succeeded", "Queued", "Work IQ", "Fabric IQ", "Foundry IQ", "Web IQ", "Microsoft IQ"}
    return {l for l in labels if isinstance(l, str) and l}

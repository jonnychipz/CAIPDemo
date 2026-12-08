"""Render the Seller Prep Guide from guide JSON + the demo JSON: a cover, three groups of collapsible sections
(Account and opportunity · Discovery, demo prep and coaching · Make it real) and, collapsed at the end, the feedback
section addressed to the Americas AI & Data Global Black Belt team. No outputs carry a "Built by" credit line.
Usage: python3 build_guide.py guide.json demo.json out.html"""
import json, sys, html, re
sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
from experience_contract import validate_experience, build_prompt, agent_instructions, relabel, FABRIC_ONE, leftover_terms, guide_copy_findings
from build_demo import fill_iqx
from guide_kit import (foundry_evolution, query_examples, value_today, runtimes, learn_library, mail_button, mail_config, value_roi, value_calc, blueprint, blueprint_mail, prompt_block,
                       demo_labels, webiq_try, webiq_play, webiq_agents, KEY_LABEL, KIT_CSS, KIT_JS, VALUE_JS, SCN, _money, _initials)
E = lambda s: html.escape(str(s if s is not None else ""))
IQN = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ"}
IQC = {"work": "#0078D4", "fabric": "#1FB89A", "foundry": "#7B5CD6", "web": "#F2A900"}
RTN = {"hosted": "Foundry hosted agent", "prompt": "Foundry prompt agent", "copilot-studio": "Copilot Studio agent"}
STG = {"investigates": "Investigates", "alternatives": "Develops alternatives", "coordinates": "Coordinates", "executes": "Executes approved work", "monitors": "Monitors"}

# ---- Feedback: Seller Prep Guide only (never the demo or the Demo Guide). ----
SKILL_NAME = "Microsoft IQ Experience Builder"
FB_TEAM = "Americas AI & Data Global Black Belt team"
POC = {"name": "Johanson Sandrasagra", "teams": "johasand@microsoft.com", "mail": "Johanson.S@microsoft.com"}
FB_KINDS = [["win", "🏆", "A win", "A meeting it helped you land", "What happened? Who was in the room, what did they react to, and what did it lead to?"],
            ["use", "🧭", "How I use it", "Your own way of running it", "How do you use it? When in the cycle, with whom, and what do you change?"],
            ["idea", "💡", "An idea", "What would make it better", "What would you add, change or remove, and what would that let you do?"],
            ["fix", "🛠", "Something to fix", "It broke or it got in the way", "What went wrong? What did you ask for, and what did you get?"]]
FB_ABOUT = [["demo", "The demo"], ["guide", "This prep guide"], ["run", "Running the skill"], ["other", "Something else"]]
FB_ROLES = ["Account Executive", "Account Technology Strategist", "Specialist", "Solution Engineer", "Cloud Solution Architect",
            "Global Black Belt", "Customer Success", "Partner team", "Other"]
ICON = {
    "chat": '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M4 4.5h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1z"/></svg>',
    "mail": '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4.5" width="14" height="11" rx="1.5"/><path d="m3.5 5.5 6.5 5 6.5-5"/></svg>',
    "copy": '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"/><path d="M13 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/></svg>',
}

def fb_header_button():
    return f'<a class="fbbtn" href="#feedback" aria-label="Share feedback">{ICON["chat"]}<span>Share feedback</span></a>'

def fb_nav():
    return f'<p class="eye">Feedback</p><ol><li><a href="#feedback"><span class="fbn">{ICON["chat"]}</span>Share feedback</a></li></ol>'

def feedback_block():
    kinds = "".join(f'<button type="button" role="radio" aria-checked="{"true" if i == 0 else "false"}" class="kind{" on" if i == 0 else ""}" data-kind="{k[0]}"><i aria-hidden="true">{k[1]}</i><b>{E(k[2])}</b><span>{E(k[3])}</span></button>' for i, k in enumerate(FB_KINDS))
    about = "".join(f'<button type="button" class="chip{" on" if i == 0 else ""}" aria-pressed="{"true" if i == 0 else "false"}" data-fba="{a[0]}">{E(a[1])}</button>' for i, a in enumerate(FB_ABOUT))
    roles = "".join(f"<option>{E(r)}</option>" for r in FB_ROLES)
    body = (f'<p>This guide, the demo and the skill behind them are built and managed by the <b>{E(FB_TEAM)}</b>. Share a win, how you use it, an idea or something to fix. '
            f'The form opens a Teams chat or an email to <b>{E(POC["name"])}</b>, the team\'s point of contact; nothing is sent until you press send.</p>'
            f'<h3>What do you want to share?</h3><div class="kinds" role="radiogroup" aria-label="Kind of feedback">{kinds}</div>'
            f'<div class="form"><div class="f full"><label id="fbAboutL">About</label><div class="fbchips" id="fbAbout" role="group" aria-labelledby="fbAboutL">{about}</div></div>'
            f'<div class="f full"><label for="fbText" id="fbLbl">{E(FB_KINDS[0][4])}</label><textarea id="fbText" rows="5" placeholder="A few lines are plenty."></textarea>'
            f'<div class="help">Leave out anything customer confidential. Name the industry rather than the account unless the story is public.</div></div>'
            f'<div class="f"><label for="fbRole">Your role <span>(optional)</span></label><select id="fbRole"><option value="">Choose</option>{roles}</select></div>'
            f'<div class="f"><label for="fbArea">Industry or area <span>(optional)</span></label><input id="fbArea" autocomplete="off" placeholder="For example, Healthcare · US"></div></div>'
            f'<div class="actions"><span class="fbnote">Point of contact: {E(POC["name"])}, {E(FB_TEAM)}.</span>'
            f'<div class="fbb"><button type="button" class="btn primary" data-send="teams">{ICON["chat"]}Send in Teams</button>'
            f'<button type="button" class="btn" data-send="mail">{ICON["mail"]}Send by email</button>'
            f'<button type="button" class="btn" data-send="copy">{ICON["copy"]}Copy</button></div></div>')
    return (f'<section id="feedback" class="ps fbx"><details><summary class="ps-h"><span class="num fbi">{ICON["chat"]}</span>'
            f'<div><p class="eye">Feedback</p><h2>Share feedback with the {E(FB_TEAM)}</h2>'
            f'<p class="ps-l">Wins, ideas and fixes go to {E(POC["name"])}, the team\'s point of contact for this skill.</p></div>'
            f'<span class="ps-t" aria-hidden="true"></span></summary><div class="ps-b">{body}</div></details></section>')

def fb_script():
    data = {"title": SKILL_NAME + " feedback", "teams": POC["teams"], "mail": POC["mail"], "kinds": FB_KINDS, "about": FB_ABOUT}
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<div class="fbtoast" id="fbToast" role="status" aria-live="polite"></div><script type="application/json" id="fbData">{js}</script><script>{FB_JS}</script><script>{G8_JS}</script>'

FB_JS = r"""(function () {
  var v = document.getElementById('feedback'), d = document.getElementById('fbData'); if (!v || !d) return;
  var C = JSON.parse(d.textContent), F = { kind: C.kinds[0][0], about: C.about[0][0] };
  function q(s) { return v.querySelector(s); }
  function qa(s) { return Array.prototype.slice.call(v.querySelectorAll(s)); }
  function pick(list, k) { for (var i = 0; i < list.length; i++) if (list[i][0] === k) return list[i]; return list[0]; }
  function clean(s) { return String(s || '').replace(/\s+/g, ' ').replace(/[.\s]+$/, '').trim(); }
  var tt = 0;
  function toast(m) { var t = document.getElementById('fbToast'); if (!t) return; t.textContent = m; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('on'); }, 2800); }
  function copyText(text, okMsg) {
    function fallback() { try { var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); var ok = document.execCommand('copy'); ta.remove(); toast(ok ? okMsg : 'Select the text and copy it'); } catch (e) { toast('Select the text and copy it'); } }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { toast(okMsg); }, fallback); else fallback();
  }
  function compose() {
    var kind = pick(C.kinds, F.kind), ab = pick(C.about, F.about), txt = q('#fbText').value.trim(), role = q('#fbRole').value, area = clean(q('#fbArea').value);
    if (!txt) { toast('Add a line or two first'); q('#fbText').focus(); return null; }
    return { kind: kind[2], text: C.title + '\nType: ' + kind[2] + '\nAbout: ' + ab[1] + (role ? '\nRole: ' + role : '') + (area ? '\nIndustry or area: ' + area : '') + '\n\n' + txt };
  }
  function links(kind, text) {
    return { teams: 'https://teams.microsoft.com/l/chat/0/0?users=' + encodeURIComponent(C.teams) + '&message=' + encodeURIComponent(text),
             mail: 'mailto:' + C.mail + '?subject=' + encodeURIComponent(C.title + ': ' + kind) + '&body=' + encodeURIComponent(text.replace(/\n/g, '\r\n')) };
  }
  function openMail(href) { var a = document.createElement('a'); a.href = href; a.style.display = 'none'; document.body.appendChild(a); a.click(); a.remove(); }
  v.addEventListener('click', function (e) {
    var b;
    if ((b = e.target.closest('[data-kind]'))) { F.kind = b.getAttribute('data-kind'); qa('[data-kind]').forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-checked', on ? 'true' : 'false'); }); q('#fbLbl').textContent = pick(C.kinds, F.kind)[4]; return; }
    if ((b = e.target.closest('[data-fba]'))) { F.about = b.getAttribute('data-fba'); qa('[data-fba]').forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); }); return; }
    if ((b = e.target.closest('[data-send]'))) {
      var m = compose(); if (!m) return; var u = links(m.kind, m.text), how = b.getAttribute('data-send');
      if (how === 'teams') { window.open(u.teams, '_blank', 'noopener'); toast('Opening Teams with your note. Press send there'); }
      else if (how === 'mail') { openMail(u.mail); toast('Opening your email with the note. Press send there'); }
      else copyText(m.text, 'Note copied');
    }
  });
})();"""

FB_CSS = """
.fbbtn{display:inline-flex;gap:6px;align-items:center;white-space:nowrap;border:1px solid #c8c6c4;background:#fff;color:#1b1a19;text-decoration:none;border-radius:8px;padding:6px 12px;font-weight:600;font-size:13px;flex:none}
.fbbtn:hover{background:#f3f2f1}.fbbtn svg{width:15px;height:15px;flex:none}
.toc .fbn svg{width:14px;height:14px;vertical-align:-2px}
.ps-h .num.fbi{background:#f3f2f1;color:var(--brand-d)}.ps-h .num.fbi svg{width:19px;height:19px}
.fbx .kinds{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:4px 0 16px}
.fbx .kind{border:1px solid #e1dfdd;border-radius:12px;padding:10px 12px;background:#fff;text-align:left;font:inherit;color:inherit;cursor:pointer;display:flex;flex-direction:column;gap:2px;transition:border-color .15s,box-shadow .15s}
.fbx .kind i{font-style:normal;font-size:18px;line-height:1.2}
.fbx .kind b{font-size:13.5px;color:#1b1a19}.fbx .kind span{color:#605e5c;font-size:12px;line-height:1.35}
.fbx .kind:hover{border-color:#c8c6c4}
.fbx .kind.on{border-color:var(--brand);box-shadow:0 0 0 3px color-mix(in srgb,var(--brand) 16%,transparent);background:color-mix(in srgb,var(--brand) 4%,#fff)}
.fbx .form{display:grid;grid-template-columns:1fr 1fr;gap:12px 16px}
.fbx .f label{display:block;font-weight:600;font-size:12.5px;margin-bottom:5px;color:#323130}.fbx .f label span{color:#605e5c;font-weight:400}
.fbx .f input,.fbx .f select,.fbx .f textarea{width:100%;padding:8px 11px;border:1px solid #c8c6c4;border-radius:8px;background:#fff;color:#1b1a19;font:inherit;font-size:13.5px}
.fbx .f textarea{resize:vertical;min-height:104px}
.fbx .f input:focus,.fbx .f select:focus,.fbx .f textarea:focus{outline:2px solid color-mix(in srgb,var(--brand) 40%,transparent);outline-offset:1px;border-color:var(--brand)}
.fbx .f.full{grid-column:1/-1}.fbx .help{font-size:12px;color:#605e5c;margin-top:4px}
.fbx .fbchips{display:flex;gap:6px;flex-wrap:wrap}
.fbx .chip{padding:5px 11px;border-radius:999px;border:1px solid #c8c6c4;background:#fff;color:#323130;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}
.fbx .chip:hover{background:#f3f2f1}.fbx .chip.on{background:var(--brand);border-color:var(--brand);color:#fff}
.fbx .actions{display:flex;justify-content:space-between;align-items:center;margin-top:16px;padding-top:12px;border-top:1px solid #f0efee;gap:12px;flex-wrap:wrap}
.fbx .fbnote{font-size:12.5px;color:#605e5c}.fbx .fbb{display:flex;gap:8px;flex-wrap:wrap}.fbx .btn svg{width:15px;height:15px;flex:none}
.fbx button:focus-visible,.fbbtn:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.fbtoast{position:fixed;bottom:26px;left:50%;transform:translateX(-50%) translateY(20px);background:#1b1a19;color:#fff;padding:10px 18px;border-radius:999px;opacity:0;transition:all .3s;z-index:80;font-weight:600;pointer-events:none;max-width:92vw;text-align:center;font-size:13.5px}
.fbtoast.on{opacity:1;transform:translateX(-50%)}
@media (max-width:1100px){.fbx .kinds{grid-template-columns:1fr 1fr}}
@media (max-width:640px){.fbx .form,.fbx .kinds{grid-template-columns:1fr}}
@media print{#feedback,.fbbtn,.fbtoast{display:none!important}}
"""


def md(s):
    """tiny inline markdown: **bold**, [text](url), bare urls"""
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<)]+)', r'<a href="\1" target="_blank" rel="noopener">\1</a>', s)
    return s

def ul(items): return "<ul>" + "".join(f"<li>{md(i)}</li>" for i in items) + "</ul>" if items else ""
def chip(k): return f'<span class="iq" style="--c:{IQC[k]}"><i></i>{IQN[k]}</span>'

def bars(series, months):
    vals = [v for v in series["values"] if isinstance(v, (int, float))]
    mx = max(vals) if vals else 1
    W, H, L, B = 420, 150, 8, 34
    n = len(months); bw = (W - L * 2) / n
    g = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{E(series["name"])} by month">']
    for i, (m, v) in enumerate(zip(months, series["values"])):
        x = L + i * bw + bw * 0.18; w = bw * 0.64
        if isinstance(v, (int, float)) and mx > 0:
            h = max(2, (H - B - 18) * v / mx); y = H - B - h
            partial = "MTD" in m
            g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="{series.get("color","#0078D4")}" fill-opacity="{0.45 if partial else 0.95}"/>')
            g.append(f'<text x="{x+w/2:.1f}" y="{y-4:.1f}" font-size="10.5" text-anchor="middle" fill="#323130">{E(fmt(v, series.get("unit","")))}</text>')
        else:
            g.append(f'<text x="{x+w/2:.1f}" y="{H-B-6}" font-size="9.5" text-anchor="middle" fill="#8a8886">n/p</text>')
        g.append(f'<text x="{x+w/2:.1f}" y="{H-B+14}" font-size="10.5" text-anchor="middle" fill="#605e5c">{E(m)}</text>')
    g.append(f'<line x1="{L}" x2="{W-L}" y1="{H-B}" y2="{H-B}" stroke="#c8c6c4"/></svg>')
    return "".join(g)

def fmt(v, unit):
    if unit == "$":
        return f"${v/1000:.1f}K" if v >= 1000 else f"${v:,.0f}"
    return f"{v:,.0f}"

DOCS = [
    ("Generate a Fabric IQ ontology from semantic models", "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-generate-from-semantic-models"),
    ("Hosted agents in Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents"),
    ("Host Microsoft Agent Framework agents in Foundry", "https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent"),
    ("Host LangGraph agents in Foundry", "https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/langchain-hosted-agents"),
    ("Toolbox in Microsoft Foundry", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview"),
    ("Foundry Agent Optimizer", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview"),
    ("Foundry Models (10,000+ models)", "https://learn.microsoft.com/en-us/azure/foundry/concepts/foundry-models-overview"),
    ("What is Foundry IQ", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq"),
    ("Connect a Foundry IQ knowledge base to Foundry Agent Service", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect"),
    ("Ground a Foundry IQ agent in a Fabric IQ ontology", "https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-create-agent-foundry-iq"),
    ("Set the retrieval reasoning effort", "https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-set-retrieval-reasoning-effort"),
]

def other_ip(G):
    docs = G.get("G", {}).get("docs") or [{"name": n, "url": u} for n, u in DOCS]
    return '<h3>Product documentation behind the demo</h3><ul>' + "".join(f'<li><a href="{E(d["url"])}" target="_blank" rel="noopener">{E(d["name"])}</a></li>' for d in docs) + '</ul>'

def fw(a):
    return a.get("framework", "Agent Framework") if a["runtime"] == "hosted" else ("Configured in Foundry" if a["runtime"] == "prompt" else "Copilot Studio")


# ---------------- Microsoft IQ launch assets (internal) for reference and positioning
IQ_ASSETS = [
    ("IQ Use Case Catalog (GBB IQ Central)", "https://aka.ms/IQCentral", "Catalog", "Tried-and-tested industry and functional scenarios for Microsoft IQ, with the IQ value proposition for each. Start here to land the first use case."),
    ("Industry Activation Map", "https://aka.ms/industrymap", "Map", "Hero industry and departmental agentic use cases by vertical, with connected assets. Select an industry, pitch the hero use case, then run the technical workshop."),
    ("Microsoft Copilot Scenario Library", "https://adoption.microsoft.com/en-us/scenario-library/", "Library", "Departmental scenarios to pitch by function. Public, so it can be shared with customers."),
    ("Frontier Discovery Questions", "https://microsoft.seismic.com/Link/Content/DC8pQM9HhPjVHGWBX2mhHVJRCpPP", "Seismic", "Curated discovery questions to uncover the first use case (the source for Section C)."),
    ("Microsoft IQ Use Case Repository", "", "Power Apps", "Define the IQ each selected use case needs. Open it from IQ Central."),
    ("Amplify Your Intelligence technical workshops", "https://caip-tech-workshops.azurewebsites.net/amplify/context-build-your-iq", "Workshop", "Technical workshop content to capture data and context requirements with the customer."),
]
IQ_DEMOS = [
    ("Financial services", "FSI Lending Agents", "Level 200 · IT Pro · 15 min", [("Sim", "https://cdx.transform.microsoft.com/experience-detail/38e7a8c9-93ae-4c45-ae11-95249362f193"), ("Demo", "https://demos.microsoft.com/app/present/7191#/0/0")]),
    ("Manufacturing", "Factory Automation", "Sim L200 · Live L300 · BDM · 15 min", [("Sim", "https://cdx.transform.microsoft.com/experience-detail/473c0aab-d1bb-46d4-887e-58f2d68210dc"), ("Demo", "https://demos.microsoft.com/app/present/7186#/0/0")]),
    ("Retail", "Retail Assistant", "Level 200 · IT Pro · Live", [("Live", "https://cdx.transform.microsoft.com/experience-detail/3717c99a-b321-4c49-9d32-1d2fa29b1537"), ("Demo", "https://demos.microsoft.com/app/present/7190#/0/0")]),
    ("Telco and media", "Telco Operations", "Level 200 · IT Pro · 15 min", [("Sim", "https://cdx.transform.microsoft.com/experience-detail/bc2db2e9-f7ac-455e-ae8f-9ba87a8d0957"), ("Live", "https://cdx.transform.microsoft.com/experience-detail/7a795c50-e124-4b88-adba-ce3bece21bf3"), ("Demo", "https://demos.microsoft.com/app/present/7187#/0/0")]),
    ("Healthcare · Pharma", "Clinical Trial Manager", "Level 200 · 20 min", [("Demo", "https://demos.microsoft.com/app/present/6698")]),
    ("Healthcare · Payor", "Claims Manager (prior authorization)", "Level 200 · 20 min", [("Demo", "https://demos.microsoft.com/app/present/7315")]),
    ("Healthcare · Provider", "Care Coordinator", "Level 100 · 30 min", [("Sim", "https://cdx.transform.microsoft.com/experience-detail/4c373fc6-f459-48a4-bbe7-c92a33d23417")]),
    ("Healthcare · MedTech", "Clinical Affairs Manager", "Level 200 · 30 min", [("Sim", "https://cdx.transform.microsoft.com/experience-detail/db65d393-851c-4578-a723-43e85b75595f"), ("Demo", "https://demos.microsoft.com/app/present/6699")]),
]
IQ_EXPAND = [("Copilot or Copilot Studio", "User and work context (Work IQ is already there)", "Governed data or trusted knowledge", "Add Fabric IQ, then Foundry IQ or Web IQ", "Outcome-specific workflows"),
             ("Fabric", "Governed data and semantic meaning", "Activation in work and agent experiences", "Turn on Copilot on the semantic models; add Work IQ and Foundry IQ", "From insights to action"),
             ("Foundry", "Custom agents and models", "Business data and user context", "Add Fabric IQ and Work IQ", "Production business agents"),
             ("GitHub Copilot", "Developer workflow", "Enterprise and business grounding", "Add the relevant IQ layers", "Reusable grounded applications")]
def iq_assets_html(G, D):
    ind = (G.get("meta") or {}).get("vertical", "") + " " + (D.get("meta") or {}).get("useCase", "")
    hls = any(w in ind.lower() for w in ("health", "payor", "payer", "provider", "pharma", "medtech", "hospital", "claim"))
    cards = "".join(f'<div class="iqa"><span class="iqk">{E(k)}</span><b>{(f"<a href={chr(34)}{E(u)}{chr(34)} target={chr(34)}_blank{chr(34)} rel={chr(34)}noopener{chr(34)}>{E(t)}</a>") if u else E(t)}</b><p>{E(d)}</p></div>' for t, u, k, d in IQ_ASSETS)
    demos = "".join(f'<tr class="{"hl" if (hls and i.startswith("Healthcare")) else ""}"><td>{E(i)}</td><td><b>{E(n)}</b></td><td>{E(l)}</td><td>' + " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(x)}</a>' for x, u in links) + '</td></tr>' for i, n, l, links in IQ_DEMOS)
    expand = "".join(f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td><td>{E(e)}</td></tr>' for a, b, c, d, e in IQ_EXPAND)
    return ('<div class="iqpanel"><div class="iqph"><b>Microsoft IQ launch assets for reference and positioning</b><span>Internal. From the Microsoft IQ Platform launch sales playbook (draft, November 2026). Do not share with customers; confirm the latest at IQ Central.</span></div>'
            '<h3>Find and land the first use case</h3><div class="iqgrid">' + cards + '</div>'
            '<h3>Industry IQ demos to land the first use case</h3><p class="note">Run the Simulated clickthrough to land, the Live experience for deeper sessions. All four layers apply; add Web IQ where external freshness matters.' + (' Healthcare rows are highlighted for this customer.' if hls else '') + '</p><table class="iqdemos"><tr><th>Industry</th><th>Demo</th><th>Level and time</th><th>Open</th></tr>' + demos + '</table>'
            '<h3>Positioning on a page</h3><div class="iqmot"><div><span>1</span><b>Land</b><p>Find the pain and land the first use case: discover with the Frontier questions or inspire with a hero use case.</p></div><div><span>2</span><b>Expand</b><p>Add the missing IQ to what they already run: Map, Connect, Add, Scale.</p></div><div><span>3</span><b>Industrialize</b><p>Manage agent sprawl with an agent factory, security and governance built in.</p></div></div>'
            '<div class="iqctx"><div style="--c:#0078D4"><b>Work IQ</b><span>People, collaboration and workflows. Included in Microsoft Copilot.</span></div><div style="--c:#1FB89A"><b>Fabric IQ</b><span>Business entities, systems of record and actions.</span></div><div style="--c:#7B5CD6"><b>Foundry IQ</b><span>Policies, authoritative documents and knowledge bases.</span></div><div style="--c:#C27C0E"><b>Web IQ</b><span>The web, news, images and video.</span></div></div>'
            '<div class="callout"><b>Open with Copilot on their Power BI data</b>Fabric IQ in Microsoft 365 Copilot Chat is generally available. Customers ask questions of the Power BI semantic models they already trust, inside Copilot, with their row-level and object-level security and their sensitivity labels, and without building and running a separate agent just to answer governed data questions. That is the first Copilot turn in the demo. Then show what agents add.</div>'
            '<p class="eye2">Ideal customer</p><div class="iqchips"><span>Existing Microsoft 365 customer</span><span>Large data landscape: many systems or vendors, M&amp;A sprawl</span><span>A business problem causing risk or revenue loss</span><span>AI ambitions with an executive sponsor</span></div>'
            '<p class="eye2">Expand from what they already run</p><table><tr><th>Starting workload</th><th>Existing strength</th><th>Missing context</th><th>Expansion move</th><th>Outcome</th></tr>' + expand + '</table>'
            '<div class="iqsay"><b>Say it right</b><ul><li>Lead with where context lives and who governs it. Do not say other platforms lack a context layer.</li><li>Do not claim head-to-head wins over other platforms on price or accuracy; there is no head-to-head test.</li><li>Keep internal field results out of customer conversations.</li><li>Use only the announced names for new platform components, and keep release status to Section M.</li></ul></div></div>')


VOICE_HD_URL = "https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices"
WQ_ACCESS = "Check the current access on the Web IQ page before you offer it."


def release_row(r):
    """A release-status row. A Web IQ row never states an access or release state or a price (the published states conflict):
    it always shows the access check, with the Web IQ page."""
    if re.match(r"Web IQ\b", str(r.get("cap", ""))):
        if str(r.get("status", "")).strip() != WQ_ACCESS:
            print(f"WARN: M.release '{r.get('cap')}': a Web IQ row shows only the access check, not '{r.get('status')}'")
        return (f'<tr><td>{E(r["cap"])}</td><td>{E(WQ_ACCESS)} <a href="https://www.microsoft.com/en-us/webiq" target="_blank" rel="noopener noreferrer">Microsoft Web IQ</a></td>'
                f'<td>{E(r.get("checked", ""))}</td></tr>')
    return f'<tr><td>{E(r["cap"])}</td><td>{E(r["status"])}</td><td>{E(r["checked"])}</td></tr>'


def webiq_prep_html(D):
    """Section E: Web IQ to position, then to test live before the meeting with this demo's own sample queries, and the access check."""
    P = webiq_play(D)
    if not P.get("tests"):
        return ""
    A = [f'{E(a["name"])} ({E(", ".join(v))})' for a, v in webiq_agents(D)]
    who = (", ".join(A[:-1]) + " and " + A[-1]) if len(A) > 1 else (A[0] if A else "")
    W, Pr = P.get("why") or {}, P.get("product") or {}
    link = f'<a href="{E(Pr.get("u", ""))}" target="_blank" rel="noopener noreferrer">{E(Pr.get("t", "Microsoft Web IQ"))}</a>'
    return ('<h3>Web IQ: position it, then test it live before the meeting</h3>'
            '<p>Position Web IQ where this use case depends on what is changing in the world: the public rules, notices and news the agents check'
            + (f'. In this demo, {who} call it, inside the scopes the team manages' if who else '') + '. '
            + (f'In Microsoft\'s words: \u201c{E(W["text"])}\u201d {link}' if W.get("text") else '') + '</p>'
            '<p>Before the meeting, run every sample query below in the Web IQ Playground, so you can show live results when the customer asks how the agents know what changed. '
            f'<b>{E(WQ_ACCESS)}</b> {link}</p>'
            + webiq_try(D, "gkwqs", "This demo's own questions, ready to run live: one vertical at a time."))


def voice_note_seller(D):
    X = D.get("experiences") or {}; inc = X.get("include"); V = X.get("voice")
    if not V or (isinstance(inc, list) and inc and "voice" not in inc): return ""
    n = (V.get("voiceName") or "").strip(); hd = (not n) or bool(re.search(r"\bHD\b|Dragon", n, re.I))
    who = (f"{n}, an Azure Speech HD voice" if hd else f"{n}, a production Azure Speech voice") if n else "an Azure Speech HD voice"
    return ('<div class="callout"><b>About the voice line</b>The room hears a <b>synthetic preview voice</b> built into the browser. Say so before the call starts: the live agent speaks with '
            + E(who) + ', which sounds far more natural' + (': it reads the emotion in the words and speaks with natural pauses and emphasis, and Voice Live handles turn-taking, interruptions, noise and echo.' if hd else '.')
            + ' If someone says the voice sounds robotic, that is the browser standing in, not the product. Offer a follow-up where they talk to a voice agent with the HD voice in Microsoft Foundry. '
            + f'<a href="{VOICE_HD_URL}" target="_blank" rel="noopener">HD voices on Microsoft Learn</a></div>')

def ign_cls(x): return ' class="ign"' if x.get("new") else ""
def ign_pill(x): return '<br><span class="ignp">New</span>' if x.get("new") else ""
IG_SCSS = """
.callout.igs{border-left-color:#5B3FD0;background:linear-gradient(135deg,#f6f2ff,#fff)}.callout.igs .ln{font-weight:700;color:#3b2a7a;margin:4px 0 6px;display:block}
tr.ign td{background:#faf7ff}.ignp{display:inline-block;margin-top:4px;font-size:10px;font-weight:700;color:#fff;background:#5B3FD0;border-radius:999px;padding:1px 7px;white-space:nowrap}
h3.ign{color:#3b2a7a}table.reg td,table.reg th{font-size:13px}.st-ga{color:#0b6a0b;font-weight:700}.st-pv{color:#8a5a00;font-weight:700}.st-fr{color:#5B3FD0;font-weight:700}
"""


# ---------------- coach each experience, how to make this real
G8_INTERNAL = {}
XP8_NAME = {"console": "Operations console", "copilot": "Microsoft Copilot", "teams": "Teams channel", "website": "Customer website", "voice": "Voice agent"}
XP8_KEY = {"console": "D", "copilot": "M", "teams": "C", "website": "W", "voice": "V"}
XP8_MIN = {"console": 6, "copilot": 4, "teams": 3, "website": 3, "voice": 3}
XP8_LAND = {
    "console": "The agents assemble authorized evidence, a person approves the consequential action, and the action returns a receipt.",
    "copilot": "Talking to the data people already trust comes with a Copilot license. One more question hands the work to the agents, on the same models and permissions.",
    "teams": "The agents work where the team already talks. Questions, answers and approvals stay in the thread, so nobody switches tools.",
    "website": "Customers get answers from their own records and the plan documents, personalized and cited. The same knowledge serves employees and customers, without Work IQ.",
    "voice": "One call resolves it. The voice agent uses the same agents and knowledge as everyone else, and hands over with the whole story when a person is needed."}
XP8_WATCH = {
    "console": "If the room wants to move faster, use the pace control (1x, 2x, 4x) or press S to skip the replay; R resets the scenario.",
    "copilot": "Let the knowledge bubble fade, or close it, before the next question. Keep the first question about the data; save the agents for the second.",
    "teams": "Post one message at a time and let the reply land before the next. If a thread repeats, press R to reset.",
    "website": "Keep Work IQ out of this story: the assistant sees only the signed-in customer's own records, the plan documents and public rules.",
    "voice": "Say before the call that the browser plays a synthetic preview voice. Turn the sound on with Audio off; captions always run."}
XP8_AUD = {"console": "Employees", "copilot": "Employees", "teams": "Employees", "website": "Customers", "voice": "Customers"}

def _e8(x):
    return (str(x) if x is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def _m8(x):
    import re as _re
    return _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _e8(x))
def _sent8(x):
    x = (x or "").strip()
    return x if not x or x[-1] in ".?!" else x + "."

def _hist8(D):
    H = ((D.get("iqx") or {}).get("estate") or {}).get("hist") or {}
    return H.get("platform") or "Databricks"

def ig8_hist_sub(D):
    """Replace the {hist} token with the historical lakehouse platform everywhere in the demo data."""
    name = _hist8(D)
    def walk(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, str): o[k] = v.replace("{hist}", name)
                else: walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str): o[i] = v.replace("{hist}", name)
                else: walk(v)
    walk(D)
    return D

def _xp8_list(D):
    X = D.get("experiences") or {}
    inc = X.get("include")
    if isinstance(inc, list) and inc: return [k for k in inc if k in XP8_NAME]
    out = ["console"]
    if D.get("m365"): out.append("copilot")
    for k in ("teams", "website", "voice"):
        if X.get(k): out.append(k)
    return out

def _xp8_steps(D, k):
    X = D.get("experiences") or {}; sc = D.get("scenario") or {}; M = D.get("meta") or {}
    if k == "console":
        h = sc.get("hitl") or {}
        return [f"Open the **{M.get('appName') or 'operations console'}** and select **{sc.get('launchLabel') or 'Run'}** on {sc.get('recordId') or 'the record'}.",
                "Point to **Powered by** on a reasoning step and the answer it returned; when an agent finishes, open **What it returned**.",
                f"At the decision, read the recommendation, select **{next((o.get('label') for o in (h.get('options') or []) if o.get('id') == 'approve'), 'Approve')}**, then show the action receipts and the work that follows."]
    if k == "copilot":
        T = (D.get("m365") or {}).get("turns") or []
        q0 = T[0].get("user") if T else ""; q1 = T[1].get("user") if len(T) > 1 else ""
        s = [f"Ask: \u201c{q0}\u201d" if q0 else "Ask a plain question about the data.",
             "Point to the knowledge bubble: the answer comes from the Power BI semantic model, with the person's own permissions and the sensitivity label."]
        if q1: s.append(f"Then ask: \u201c{q1}\u201d, and watch the agents do the work behind the answer.")
        return s
    if k == "teams":
        T = X.get("teams") or {}; th = T.get("threads") or []
        s = [f"Open the **{T.get('channel') or 'team'}** channel" + (f" in {T.get('team')}" if T.get("team") else "") + "."]
        if th: s.append(f"Post: \u201c{th[0].get('text', '')}\u201d")
        s.append("Show the agent working in the thread, its answer with sources and the approval card." if any(t.get("approve") for t in th) else "Show the agent's answer with its sources in the thread.")
        return s
    if k == "website":
        W = X.get("website") or {}; tu = W.get("turns") or []; A = W.get("assistant") or {}
        s = [f"Open **{W.get('siteName') or 'the website'}** and select **{(W.get('hero') or {}).get('cta') or 'the chat button'}**, or the chat button at the bottom right."]
        if tu: s.append(f"Ask as {(W.get('customer') or {}).get('name') or 'the customer'}: \u201c{tu[0].get('user', '')}\u201d")
        s.append(f"Show how the {A.get('name') or 'assistant'} answers from the customer's own records, then follow the next step it offers." + (f" Ask: \u201c{tu[1].get('user', '')}\u201d" if len(tu) > 1 else ""))
        return s
    if k == "voice":
        V = X.get("voice") or {}; c = V.get("caller") or {}
        return ["Select **Audio off** to turn the sound on for the room; captions always run.",
                f"Play the call: {c.get('name') or 'the caller'} calls the {V.get('agentName') or 'voice agent'}" + (f" ({V.get('channels')})" if V.get("channels") else "") + ".",
                "Show the trace of what the agent checked and the call summary" + (f": {_sent8(V.get('outcome'))}" if V.get("outcome") else ".")]
    return []

def _xp8_say(D, k):
    X = D.get("experiences") or {}; why = (X.get("why") or {}).get(k)
    base = {"console": "This is where the team works the case today. Watch what the agents do before anyone is asked to decide.",
            "copilot": "Start where everyone already is: ask the data a question in plain words.",
            "teams": "Now the same agents, in the channel where the team already works.",
            "website": "Now the customer's side: the same knowledge, on the website, answering from their own records.",
            "voice": "Plenty of people still prefer to call. Here is the same help by voice, on the first call."}[k]
    return (_sent8(why) + " " if why else "") + base

def ig8_coach_html(D, kind="cx"):
    ks = _xp8_list(D)
    if not ks: return ""
    X = D.get("experiences") or {}; lead = X.get("lead") if X.get("lead") in ks else ks[0]
    over = {}
    cards = ""
    for k in ks:
        o = over.get(k) or {}
        steps = o.get("show") or _xp8_steps(D, k)
        extra = ""
        if k == "voice":
            vn = ((X.get("voice") or {}).get("voiceName") or "").strip()
            extra = f'<p class="g8v">The room hears a synthetic preview voice from the browser. The live agent speaks with {_e8(vn) + ", an Azure Speech HD voice," if vn else "an Azure Speech HD voice,"} which sounds far more natural.</p>'
        cards += (f'<div class="g8c x-{k}"><div class="g8ch"><b>{_e8(XP8_NAME[k])}</b>' + ('<span class="g8l">Opens first</span>' if k == lead else "")
                  + f'<span class="g8a">{_e8(XP8_AUD[k])}</span><span class="g8t">about {XP8_MIN[k]} min</span><kbd>{XP8_KEY[k]}</kbd></div>'
                  + f'<dl class="g8d"><dt>Open</dt><dd>Select <b>{_e8(XP8_NAME[k])}</b> at the top of the demo, or press {XP8_KEY[k]}.</dd>'
                  + '<dt>Show</dt><dd><ol>' + "".join(f"<li>{_m8(x)}</li>" for x in steps) + "</ol></dd>"
                  + f'<dt>Say</dt><dd class="g8s">{_m8(o.get("say") or _xp8_say(D, k))}</dd>'
                  + f'<dt>Land it</dt><dd>{_m8(o.get("land") or XP8_LAND[k])}</dd>'
                  + f'<dt>Watch for</dt><dd>{_m8(o.get("watch") or XP8_WATCH[k])}</dd></dl>{extra}</div>')
    order = " \u2192 ".join(XP8_NAME[k] for k in ks)
    head = "Coach each experience" if kind == "cx" else "Coach each experience in the demo"
    lead_txt = (f"The demo has {len(ks)} experiences. A suggested order: {order}. For each one: how to open it, what to show, what to say, the point to land and what to watch for."
                if len(ks) > 1 else "How to open it, what to show, what to say, the point to land and what to watch for.")
    tag = "h3" if kind == "cx" else "h3"
    return f'<{tag} class="g8h">{head}</{tag}><p class="g8lead">{_e8(lead_txt)}</p><div class="g8g">{cards}</div>'

def _ag8(D):
    return (D.get("scenario") or {}).get("agents") or []

def ig8_prompt(D, G, kind="cx"):
    M = D.get("meta") or {}; org = M.get("customer") or "the organization"; uc = M.get("useCase") or "this use case"
    sc = D.get("scenario") or {}; h = sc.get("hitl") or {}; A = D.get("architecture") or {}; ig = D.get("iqx") or {}
    E = ig.get("estate") or {}; F = D.get("fabricIQ") or {}; X = D.get("experiences") or {}
    STG = {"investigates": "Investigates", "alternatives": "Develops alternatives", "coordinates": "Coordinates", "executes": "Executes approved work", "monitors": "Monitors"}
    RT = {"prompt": "prompt agent configured in Foundry", "hosted": "hosted agent (your own code)", "copilot-studio": "Copilot Studio agent, built and owned by a business team"}
    IQ = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ"}
    L = []
    L.append(f"You are helping me build a working prototype of \u201c{uc}\u201d for {org}, on Microsoft Foundry and grounded in Microsoft IQ (Work IQ, Fabric IQ, Foundry IQ and Web IQ).")
    if kind == "se" and G8_INTERNAL.get("prompt"):
        L.append(G8_INTERNAL["prompt"])
    else:
        L.append("Start from the Microsoft IQ Solution Accelerator (https://github.com/microsoft/microsoft-iq-solution-accelerator) and adapt it into an industry pack for this use case, following its How to customize guidance.")
    L.append("")
    L.append("THE PROCESS")
    if h.get("summary"): L.append("- What the agents do: " + _sent8(h.get("summary")))
    if h.get("title"): L.append(f"- The one human decision: {h.get('title')}. Approve, revise or reject; nothing changes before approval.")
    L.append("")
    L.append("AGENTS (Microsoft Foundry Agent Service), in this order")
    for i, a in enumerate(_ag8(D), 1):
        L.append(f"{i}. {a.get('name')} ({STG.get(a.get('stage'), a.get('stage', ''))}): {_sent8(a.get('role', ''))}")
        L.append(f"   Runtime: {RT.get(a.get('runtime'), a.get('runtime', ''))}. Model family: {a.get('model', '')}. Context: {', '.join(IQ.get(x, x) for x in a.get('iq', []))}.")
        if a.get("tools"): L.append(f"   Tools: {'; '.join(a.get('tools'))}.")
    L.append("")
    L.append("TOOLBOXES (Foundry Toolbox: one MCP endpoint, Microsoft Entra ID pass-through, versions, guardrails and tool search)")
    for t in A.get("toolboxes") or []:
        L.append(f"- {t.get('name')}: tools {', '.join(x.get('name', '') for x in t.get('tools') or [])}" + (f"; skills {', '.join(s.get('name', '') for s in t.get('skills') or [])}" if t.get("skills") else "") + ". Require approval on every tool that changes a record.")
    L.append("")
    L.append("DATA AND KNOWLEDGE")
    ents = [e.get("label") for e in ((F.get("ontology") or {}).get("entities") or []) if e.get("label")]
    mods = [m.get("name") for m in (E.get("models") or F.get("models") or []) if isinstance(m, dict) and m.get("name")]
    srcs = [f"{s.get('name')} ({'shortcut' if s.get('mode') == 'shortcut' else 'one copy' if s.get('mode') == 'onecopy' else 'mirror'})" for s in E.get("sources") or []]
    if mods: L.append(f"- Fabric IQ semantic models to reuse: {', '.join(mods)}. Agents query them through the Fabric IQ MCP server as the signed-in person.")
    if ents: L.append(f"- Fabric IQ ontology entity types: {', '.join(ents)}.")
    if srcs: L.append(f"- OneLake: bring each source in with mirroring or shortcuts, no ETL: {', '.join(srcs)}. The historical lakehouse stays on {_hist8(D)}.")
    ks = [s.get("cite") or s.get("kind") for s in (D.get("foundryIQ") or {}).get("sources") or []]
    if ks: L.append(f"- Foundry IQ knowledge base sources: {', '.join(x for x in ks if x)}.")
    xs = _xp8_list(D)
    L.append("")
    L.append("EXPERIENCES")
    L.append(f"- Publish to: {', '.join(XP8_NAME[k] for k in xs)}." + (" The website and voice agents serve customers: no Work IQ there, only the signed-in customer's own records, plan documents and public rules." if ("website" in xs or "voice" in xs) else ""))
    R = (ig.get("rubrics") or {}).get("items") or []
    if R:
        r0 = R[0]; dims = ", ".join(f"{d.get('id')} (weight {d.get('weight')})" for d in (r0.get("dims") or []) if d.get("id"))
        L.append("")
        L.append("EVALUATION")
        L.append(f"- Create the rubric evaluator \u201c{r0.get('name') or r0.get('id', '')}\u201d" + (f" with dimensions {dims}" if dims else "") + ". Run it on 20 synthetic past cases before anyone uses the agents, and trace every run.")
    L.append("")
    L.append("WHAT TO DELIVER, STEP BY STEP")
    L.append("1. A plan of the changes to the accelerator (infrastructure, data, knowledge, agents, toolboxes, evaluation) before you write code.")
    L.append("2. Synthetic sample data for the entity types above, using the accelerator's data generation pattern. No real customer data.")
    L.append("3. The agent definitions and instructions, wired to the toolboxes, with the human decision as a required approval.")
    L.append("4. The evaluation dataset and the rubric evaluator.")
    L.append("5. A README: how to deploy with azd up, how to run the demo, and what to change for production.")
    L.append("Ask me before you assume anything that is not listed here.")
    return "\n".join(L)

def ig8_real_html(D, G, kind="cx"):
    M = D.get("meta") or {}; org = M.get("customerShort") or M.get("customer") or "your organization"
    sc = D.get("scenario") or {}; h = sc.get("hitl") or {}; A = D.get("architecture") or {}; ig = D.get("iqx") or {}
    E = ig.get("estate") or {}; F = D.get("fabricIQ") or {}
    ents = [e.get("label") for e in ((F.get("ontology") or {}).get("entities") or []) if e.get("label")][:7]
    mods = [m.get("name") for m in (E.get("models") or []) if isinstance(m, dict) and m.get("name")]
    srcs = [s.get("name") for s in (E.get("sources") or []) if s.get("name")]
    docs = [s.get("cite") for s in ((D.get("foundryIQ") or {}).get("sources") or []) if s.get("cite")]
    tbs = [t.get("name") for t in (A.get("toolboxes") or []) if t.get("name")]
    ags = [a.get("name") for a in _ag8(D)]
    rub = ((ig.get("rubrics") or {}).get("items") or [{}])[0]
    xs = [XP8_NAME[k] for k in _xp8_list(D)]
    j = lambda a: ", ".join(a) if a else "[Add yours]"
    steps = [
        ("Data", f"Swap the accelerator's sample lakehouse tables for yours: {j(ents)}. Bring the sources into OneLake with mirroring or shortcuts ({j(srcs)}), and regenerate synthetic sample data with the accelerator's data generation code."),
        ("Meaning", f"Point Fabric IQ at the semantic models people already trust ({j(mods)}) and build the ontology from them."),
        ("Knowledge", f"Connect what the agents cite to a Foundry IQ knowledge base: {j(docs)}."),
        ("Agents", f"Replace the sample agents with yours, in the same order: {j(ags)}. Keep one human decision: {_sent8(h.get('title') or 'a person approves before anything changes')}"),
        ("Tools", f"Put the tools in Foundry Toolboxes ({j(tbs)}): sign in once with Microsoft Entra ID, version them, add guardrails and approvals, and turn on tool search."),
        ("Experiences", f"Publish the agents to {j(xs)}."),
        ("Proof", f"Run the rubric evaluator{(' ' + chr(8220) + (rub.get('name') or '') + chr(8221)) if rub.get('name') else ''} on 20 past cases before anyone relies on it, then trace and improve every week.")]
    acc_pub = ('<div class="g8r"><span class="g8n">1</span><div><b>Start from the Microsoft IQ Solution Accelerator</b>'
               '<p><a href="https://github.com/microsoft/microsoft-iq-solution-accelerator" target="_blank" rel="noopener noreferrer">github.com/microsoft/microsoft-iq-solution-accelerator</a>: a ready-to-deploy solution built on Microsoft Copilot, Microsoft Foundry and Microsoft Fabric that combines Work IQ, Foundry IQ and Fabric IQ. '
               'One command (azd up) provisions the Fabric IQ and Foundry parts; the Work IQ agent is then imported into Copilot Studio. Its worked example is supply chain disruption; the architecture is built to be adapted, and its README explains how to customize it.</p></div></div>')
    acc_int = G8_INTERNAL.get("acc", "").replace("{org}", _e8(M.get("customer") or org))
    pack = ('<div class="g8r"><span class="g8n">2</span><div><b>Customize the industry pack for ' + _e8(org) + '</b><p>Map the demo to the pack, one layer at a time. Everything below comes from this demo, so the build matches what the room saw.</p><ol class="g8st">'
            + "".join(f'<li><b>{_e8(t)}</b> {_e8(d)}</li>' for t, d in steps) + '</ol></div></div>')
    prompt = ig8_prompt(D, G, kind)
    gh = ('<div class="g8r"><span class="g8n">3</span><div><b>Build it with GitHub Copilot</b><p>Paste this prompt into GitHub Copilot in Visual Studio Code, in agent mode, with the accelerator open. It describes the same use case, the same agents in the same order and the same story.</p>'
          '<details class="g8p"><summary><span>GitHub Copilot prompt: ' + _e8(M.get("useCase") or "this use case") + '</span><span class="g8sp"></span><button type="button" class="btn sm" data-cp8="g8prompt">Copy prompt</button></summary>'
          f'<pre id="g8prompt">{_e8(prompt)}</pre></details></div></div>')
    note = ('<p class="g8note">Some capabilities the accelerator uses are in preview; its documentation lists them. Use synthetic data until your security and data owners approve the real sources.</p>' if kind == "cx"
            else '<p class="g8note">Keep the customer on the public accelerator; the IQ Accelerator and its industry packs are for Microsoft and partner builders. Release status for each capability is in Section M.</p>')
    return '<div class="g8real">' + (acc_int if (kind == "se" and acc_int) else acc_pub) + pack + gh + '</div>' + note

G8_CSS = """
.g8h{margin-top:22px}.g8lead{color:#5f5a72;margin:4px 0 10px}
.g8g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:8px 0 14px}
.g8c{border:1px solid #e1dfdd;border-radius:12px;background:#fff;overflow:hidden;break-inside:avoid}
.g8ch{display:flex;align-items:center;gap:8px;padding:9px 12px;color:#fff;background:#0F6CBD}
.g8c.x-copilot .g8ch{background:linear-gradient(90deg,#5B3FD0,#0F6CBD)}.g8c.x-teams .g8ch{background:#5B5FC7}.g8c.x-website .g8ch{background:#0B7A64}.g8c.x-voice .g8ch{background:#B4560B}
.g8ch b{font-size:14px;flex:1}.g8ch span{font-size:10.5px;font-weight:700;border-radius:999px;padding:1px 8px;background:rgba(255,255,255,.2)}.g8ch .g8l{background:#fff;color:#0F6CBD}
.g8ch kbd{background:#fff;color:#323130;border-radius:5px;padding:0 6px;font-size:11px;font-weight:700}
.g8d{display:grid;grid-template-columns:78px 1fr;gap:6px 10px;margin:0;padding:10px 12px;font-size:13px;line-height:1.45}
.g8d dt{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;color:#8a8886;padding-top:2px}.g8d dd{margin:0}.g8d ol{margin:0;padding-left:18px}.g8d li{margin:0 0 3px}
.g8d dd.g8s{background:#f6f8fc;border-left:3px solid #0F6CBD;border-radius:4px;padding:5px 8px;font-style:italic}
.g8v{margin:0 12px 10px;font-size:12px;color:#8a4b08;background:#fff6ec;border-radius:8px;padding:6px 9px}
.g8real{display:flex;flex-direction:column;gap:12px;margin:6px 0 10px}
.g8r{display:flex;gap:12px;align-items:flex-start;border:1px solid #e1dfdd;border-radius:12px;padding:12px 14px;background:#fff}
.g8n{width:28px;height:28px;border-radius:50%;background:#5B3FD0;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;flex:none}
.g8r>div{flex:1;min-width:0}.g8r b{font-size:14px}.g8r p{margin:4px 0 6px}
.g8st{margin:6px 0 0;padding-left:18px}.g8st li{margin:0 0 5px}.g8st b{font-size:13px;color:#3b2a7a;margin-right:4px}
.g8p{border:1px solid #d6cdf5;border-radius:10px;background:#faf8ff;margin-top:6px}
.g8p>summary{display:flex;align-items:center;gap:10px;padding:8px 12px;cursor:pointer;font-weight:600;color:#3b2a7a;list-style:none}
.g8p>summary::-webkit-details-marker{display:none}.g8p>summary::before{content:"\\25B8";font-size:12px;transition:transform .2s}.g8p[open]>summary::before{transform:rotate(90deg)}
.g8sp{flex:1}.g8p pre{margin:0;padding:12px 14px;color:#1b1a19;opacity:1;font-family:Consolas,'Cascadia Mono',Menlo,monospace;border-top:1px solid #e6e0fa;white-space:pre-wrap;font-size:12px;line-height:1.5;max-height:420px;overflow:auto;background:#fff;border-radius:0 0 10px 10px}
.g8note{font-size:12.5px;color:#605e5c}
@media (max-width:900px){.g8g{grid-template-columns:1fr}}
@media print{.g8p pre{max-height:none}.g8p:not([open]) pre{display:block}}
"""

G8_JS = ("document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cp8]');if(!b)return;e.preventDefault();e.stopPropagation();"
         "var el=document.getElementById(b.getAttribute('data-cp8'));if(!el)return;var t=el.textContent;window.__g8LastCopy=t;"
         "var o=b.textContent,ok=function(){b.textContent='Copied';setTimeout(function(){b.textContent=o;},1500);};"
         "var fb=function(){var ta=document.createElement('textarea');ta.value=t;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();try{document.execCommand('copy');}catch(x){}document.body.removeChild(ta);};"
         "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,function(){fb();ok();});}else{fb();ok();}},true);")
G8_INTERNAL = {'prompt': 'Start from the IQ Accelerator (https://github.com/mcaps-microsoft/iq-accelerator/) and follow docs/industry-packs.md to create an industry pack curated to this customer. If you do not have access, use the public Microsoft IQ Solution Accelerator (https://github.com/microsoft/microsoft-iq-solution-accelerator).'}
ACC_URL = "https://github.com/mcaps-microsoft/iq-accelerator/"
ACC_PACKS = "https://github.com/mcaps-microsoft/iq-accelerator/blob/main/docs/industry-packs.md"
ACC_PUBLIC = "https://github.com/microsoft/microsoft-iq-solution-accelerator"
PLUGIN_URL = "https://github.com/github/awesome-copilot/tree/main/plugins/foundry-agentic-loop"
WORKSHOP_URL = "https://aiappsgbb.github.io/agentic-loop/workshop"
DEVPACK_URL = "https://devblogs.microsoft.com/foundry/the-foundry-dev-pack-is-here-build-foundry-agents-your-way/"


def psec(i, num, group, title, lead, body, open_=False):
    return (f'<section id="{i}" class="ps"><details{" open" if open_ else ""}><summary class="ps-h"><span class="num">{E(num)}</span>'
            f'<div><p class="eye">{E(group)}</p><h2>{E(title)}</h2><p class="ps-l">{lead}</p></div><span class="ps-t" aria-hidden="true"></span></summary>'
            f'<div class="ps-b">{body}</div></details></section>')


def flow_html(steps):
    return '<ol class="pfl">' + "".join(f'<li><span class="pfl-n">{i + 1}</span><div><b>{t}</b><p>{d}</p></div></li>' for i, (t, d) in enumerate(steps)) + "</ol>"


def _paths_data(D, G):
    """The two build paths as data: the steps of each, the industry-pack map, the four prompts and the Agentic Loop readiness.
    The guide renders them as step flows (paths_html); the email composer gets them as text and HTML (paths_mail)."""
    M = D.get("meta") or {}; org = M.get("customer") or "the customer"; short = M.get("customerShort") or org
    sc = D.get("scenario") or {}; h = sc.get("hitl") or {}; A = D.get("architecture") or {}; ig = D.get("iqx") or {}
    Es = ig.get("estate") or {}; F = D.get("fabricIQ") or {}
    ents = [e.get("label") for e in ((F.get("ontology") or {}).get("entities") or []) if e.get("label")][:7]
    mods = [m.get("name") for m in (Es.get("models") or F.get("models") or []) if isinstance(m, dict) and m.get("name")]
    srcs = [s.get("name") for s in (Es.get("sources") or []) if s.get("name")]
    docs = [s.get("cite") for s in ((D.get("foundryIQ") or {}).get("sources") or []) if s.get("cite")]
    tbs = [t.get("name") for t in (A.get("toolboxes") or []) if t.get("name")]
    ags = [a.get("name") for a in _ag8(D)]
    rub = ((ig.get("rubrics") or {}).get("items") or [{}])[0]
    xs = [XP8_NAME[k] for k in _xp8_list(D)]
    j = lambda a: ", ".join(a) if a else "the ones from discovery"
    pack = [("Data", f"Swap the sample lakehouse tables for {E(j(ents))}; bring {E(j(srcs))} into OneLake with mirroring or shortcuts."),
            ("Meaning", f"Point Fabric IQ at {E(j(mods))} and build the ontology from them."),
            ("Knowledge", f"Connect what the agents cite to a Foundry IQ knowledge base: {E(j(docs))}."),
            ("Agents", f"Replace the sample agents with {E(j(ags))}, in the same order, with one human decision: {E(_sent8(h.get('title') or 'a person approves before anything changes'))}"),
            ("Tools", f"Put the tools in {E(j(tbs))}: sign in once with Microsoft Entra ID, version them, add guardrails and approvals, turn on tool search."),
            ("Experiences", f"Publish to {E(j(xs))}."),
            ("Proof", "Run the rubric evaluator" + (f" &ldquo;{E(rub.get('name'))}&rdquo;" if rub.get("name") else "") + " on 20 past cases before anyone relies on it.")]
    acc_steps = [("Open the IQ Accelerator and its industry packs", f'<a href="{ACC_URL}" target="_blank" rel="noopener">github.com/mcaps-microsoft/iq-accelerator</a> and <a href="{ACC_PACKS}" target="_blank" rel="noopener">docs/industry-packs.md</a> (access may require the internal GitHub organization). The customer\'s own team starts from the public <a href="{ACC_PUBLIC}" target="_blank" rel="noopener">Microsoft IQ Solution Accelerator</a>.'),
                 (f"Map this demo to an industry pack curated to {E(short)}", '<span class="pmap">' + "".join(f"<span><b>{E(t)}</b>{d}</span>" for t, d in pack) + "</span>"),
                 ("Build it with GitHub Copilot", 'Open the accelerator in Visual Studio Code, switch GitHub Copilot to agent mode and paste prompt <span class="gk-pn">1</span>. It carries the same use case, agents, toolboxes and story the room saw.'),
                 ("Review, deploy and prove", "Review the plan Copilot proposes before code, deploy with azd up into the team's subscription, then run the evaluation on synthetic cases before anyone relies on it.")]
    al_steps = [("Install the plugin and the tools", f'In the GitHub Copilot app, open <b>Customize</b>, then <b>Plugins</b>, and install <a href="{PLUGIN_URL}" target="_blank" rel="noopener">foundry-agentic-loop</a>, or run <code>copilot plugin install foundry-agentic-loop@awesome-copilot</code>. The <a href="{DEVPACK_URL}" target="_blank" rel="noopener">Foundry Dev Pack</a> brings the Foundry CLI, the Azure Developer CLI with its Foundry extensions and the Microsoft Foundry skill (installed only after the team agrees). Walk through the <a href="{WORKSHOP_URL}" target="_blank" rel="noopener">technical workshop</a> first if the team is new to it.'),
                ("Open the agentic loop and choose the mode", "Ask Copilot to <b>open the agentic loop</b>. <b>SDD</b> for a new project: Specify (with planning), Implement, Verify, Deploy, with a spec approval and a separate deployment approval. <b>Rapid</b> only for an existing Foundry project the team has explicitly chosen; it builds and verifies locally first."),
                ("Paste the scenario prompt", 'Prompt <span class="gk-pn">2</span> for SDD or <span class="gk-pn">3</span> for Rapid. Both carry the team design and its orchestration pattern, the human decision and the per-agent instructions from this demo; the highlights show what this scenario sets. The demo carries the same steps and prompts under <b>How it works · Agent details · Get started</b>, so the customer\'s team can pick them up after the session.'),
                ("Approve the spec, then build the agents", 'The agents are built from the instruction drafts in prompt <span class="gk-pn">4</span> and the blueprint above. Copying a prompt is not an approval to provision or deploy.'),
                ("Verify, then deploy with approval", "Normal, missing evidence, denied access, approval, revision and rejection paths are tested before deployment, which needs its own approval.")]
    prompts = [("1", "pr-acc", "GitHub Copilot prompt · IQ Accelerator industry pack", ig8_prompt(D, G, "se")),
               ("2", "pr-sdd", "Agentic Loop prompt · SDD (new project)", build_prompt(D, "sdd")),
               ("3", "pr-rapid", "Agentic Loop prompt · Rapid (existing project)", build_prompt(D, "rapid")),
               ("4", "pr-agents", "Per-agent instruction drafts", "\n\n".join(agent_instructions(a) for a in D["scenario"]["agents"]))]
    Nn = G.get("N") or {}
    return {"pack": pack, "acc": acc_steps, "al": al_steps, "prompts": prompts, "rd": str(Nn.get("readiness") or "").strip().lower(),
            "why": Nn.get("why") or "", "clar": Nn.get("clarify") or Nn.get("improve") or []}


def paths_html(D, G, P=None):
    P = P or _paths_data(D, G)
    p1, p2, p3, p4 = (prompt_block(pid, t, x, D, n) for n, pid, t, x in P["prompts"])
    cmp_ = ('<div class="gk-tw"><table class="gk-rt"><thead><tr><th></th><th>IQ Accelerator</th><th>Agentic Loop · SDD</th><th>Agentic Loop · Rapid</th></tr></thead><tbody>'
            '<tr><th scope="row">Choose it when</th><td>The customer wants the full Microsoft IQ reference solution, adapted into an industry pack</td><td>A new Foundry project, built from an approved spec</td><td>An existing Foundry project the team has explicitly chosen</td></tr>'
            '<tr><th scope="row">Starts from</th><td>The accelerator and its industry packs</td><td>This scenario prompt and the blueprint</td><td>This scenario prompt and the existing project</td></tr>'
            '<tr><th scope="row">You get</th><td>Data, ontology, knowledge base, agents, toolboxes and evaluation, deployed with azd up</td><td>Spec, agents, contracts, tests and a deployment plan</td><td>Agents built and verified locally, ready for an approved deployment</td></tr>'
            '<tr><th scope="row">Approvals</th><td>Plan review before code; deployment by the team</td><td>Spec approval, then a separate deployment approval</td><td>Separate deployment approval</td></tr>'
            '<tr><th scope="row">Who runs it</th><td colspan="3">The customer\'s build team, a Microsoft partner or the Microsoft team engaged on the account, in the customer\'s own subscription</td></tr></tbody></table></div>')
    rd, clar = P["rd"], P["clar"]
    ready = ('<div class="pth-rd ' + rd + '"><b>' + ("Agentic Loop readiness: ready to build" if rd == "ready" else "Agentic Loop readiness: clarify these first") + '</b>'
             + (f'<span>{md(P["why"])}</span>' if P["why"] else "") + (ul(clar) if rd == "enhance" else "") + '</div>') if rd in ("ready", "enhance") else ""
    return ('<p>Two ways to turn this demo into working agents. Both start from the same scenario, the same agents and the same human decision, so the build matches what the room saw.</p>'
            '<div class="pth"><div class="pth-c acc"><div class="pth-h"><span>Path 1</span><b>IQ Accelerator</b><em>The Microsoft IQ reference solution, adapted into an industry pack</em></div>' + flow_html(P["acc"]) + p1 + '</div>'
            '<div class="pth-c al"><div class="pth-h"><span>Path 2</span><b>Agentic Loop</b><em>Build with GitHub Copilot, run on Microsoft Foundry: SDD or Rapid</em></div>' + ready + flow_html(P["al"]) + p2 + p3 + p4 + '</div></div>'
            + '<p class="gk-t" style="margin-top:14px">Which path, when</p>' + cmp_
            + '<p class="note">Keep the customer on the public accelerator; the IQ Accelerator and its industry packs are for Microsoft and partner builders. Release status for each capability is in Architecture, runtimes and governance.</p>'
            + (('<h3>Also useful for this account</h3>' + ul((G.get("G") or {}).get("extra") or [])) if (G.get("G") or {}).get("extra") else ''))


def _mtxt(h):
    """A build step as plain email text: links become 'text (address)', or just the address when the text is the address."""
    def a(m):
        u, t = html.unescape(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        return u if t.rstrip("/").split("://")[-1] in u else f"{t} ({u})"
    s = re.sub(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', a, str(h))
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s))).strip()


def _mhtml(h):
    """A build step as email HTML: no classes or targets, prompt numbers in bold, code with an inline style."""
    s = re.sub(r'<span class="gk-pn">(\d+)</span>', r"<b>\1</b>", str(h)).replace("<code>", '<code style="background:#f3f2f1;border-radius:4px;padding:0 4px">')
    return re.sub(r'\s(?:class|target|rel)="[^"]*"', "", s)


def paths_mail(D, G, P=None):
    """How to make this real, for the email composer: both paths step by step, with prompts 1 to 4 in full (copy and download)
    and a one-line summary that names them (the short mailto body)."""
    P = P or _paths_data(D, G)
    pre = 'style="white-space:pre-wrap;font-family:Consolas,monospace;font-size:12px;background:#f6f6f8;border:1px solid #e1dfdd;border-radius:6px;padding:8px;margin:4px 0 10px"'
    intro = "Two ways to turn this demo into working agents. Both start from the same scenario, the same agents and the same human decision."
    T, H, S = [intro], [f'<p style="margin:0 0 6px">{E(intro)}</p>'], []
    for lab, name, sub, steps, prs in (("Path 1", "IQ Accelerator", "The Microsoft IQ reference solution, adapted into an industry pack", P["acc"], P["prompts"][:1]),
                                       ("Path 2", "Agentic Loop", "Build with GitHub Copilot, run on Microsoft Foundry: SDD or Rapid", P["al"], P["prompts"][1:])):
        T += ["", f"{lab} · {name}: {sub}"]
        H.append(f'<h3 style="font-size:15px;margin:16px 0 2px">{lab} · {name}</h3><p style="margin:0 0 6px;color:#605e5c">{E(sub)}</p>')
        if lab == "Path 2" and P["rd"] in ("ready", "enhance"):
            rl = "Agentic Loop readiness: " + ("ready to build" if P["rd"] == "ready" else "clarify these first")
            more = ([_mtxt(md(P["why"]))] if P["why"] else []) + ([_mtxt(md(x)) for x in P["clar"]] if P["rd"] == "enhance" else [])
            T += [rl] + [f"- {x}" for x in more]
            H.append(f'<p style="margin:0 0 6px;padding:6px 10px;border-radius:8px;background:{"#edf8f1" if P["rd"] == "ready" else "#fff7e8"}"><b>{E(rl)}</b>' + "".join(f"<br>{E(x)}" for x in more) + "</p>")
        H.append('<ol style="margin:0 0 8px 20px;padding:0">')
        for i, (t, d) in enumerate(steps, 1):
            if 'class="pmap"' in d:
                T += [f"{i}. {_mtxt(t)}"] + [f"   - {html.unescape(k)}: {_mtxt(v)}" for k, v in P["pack"]]
                H.append(f'<li style="margin:0 0 6px"><b>{_mhtml(t)}</b><ul style="margin:2px 0 0 16px;padding:0">' + "".join(f"<li><b>{E(k)}</b> {_mhtml(v)}</li>" for k, v in P["pack"]) + "</ul></li>")
            else:
                T.append(f"{i}. {_mtxt(t)}. {_mtxt(d)}")
                H.append(f'<li style="margin:0 0 6px"><b>{_mhtml(t)}</b><br>{_mhtml(d)}</li>')
        H.append("</ol>")
        for n, pid, title, text in prs:
            T += ["", f"PROMPT {n} · {title}", f"[[gk-pre:{pid}]]"]
            H.append(f'<p style="margin:10px 0 2px"><b>Prompt {n} · {E(title)}</b></p><pre {pre}>[[gk-pre:{pid}]]</pre>')
        S.append(f"{lab} {name} ({len(steps)} steps, prompt{'s' if len(prs) > 1 else ''} {', '.join(p[0] for p in prs)})")
    W = [("IQ Accelerator", "the customer wants the full Microsoft IQ reference solution, adapted into an industry pack; data, ontology, knowledge base, agents, toolboxes and evaluation, deployed with azd up"),
         ("Agentic Loop · SDD", "a new Foundry project, built from an approved spec, with a spec approval and then a separate deployment approval"),
         ("Agentic Loop · Rapid", "an existing Foundry project the team has explicitly chosen; agents built and verified locally, ready for an approved deployment")]
    note = ("Keep the customer on the public accelerator; the IQ Accelerator and its industry packs are for Microsoft and partner builders. "
            "The customer's build team, a Microsoft partner or the Microsoft team engaged on the account runs it, in the customer's own subscription.")
    T += ["", "Which path, when"] + [f"- {a}: {b}." for a, b in W] + ["", note]
    H.append('<p style="margin:14px 0 4px"><b>Which path, when</b></p><ul style="margin:0 0 8px 18px;padding:0">' + "".join(f"<li><b>{E(a)}</b>: {E(b)}.</li>" for a, b in W) + f'</ul><p style="color:#605e5c">{E(note)}</p>')
    return {"text": "\n".join(T), "html": "".join(H), "short": "; ".join(S) + "; the prompts are in full in the pasted version", "prompts": True}


# ---------------- the account brief (scaffold.py --account-brief): P, account positioning, and W, your Work IQ context. Microsoft Confidential.
LVN = {"hi": "High", "em": "Emerging", "no": "None"}


def account_positioning_html(P):
    """Section P: where Microsoft IQ starts at the account, from the account brief (microsoft-iq-account-positioning)."""
    ar, per = P.get("archetype") or {}, P.get("period") or {}
    s = (f'<div class="callout"><b>Open with</b>{md(P.get("opener", ""))}</div>'
         f'<div class="grid4"><div class="fact"><b>Archetype</b>{E(ar.get("name", ""))}<br><span class="muted">Tier {E(P.get("tier", ""))}: {E(P.get("tierText", ""))}</span></div>'
         f'<div class="fact"><b>Entry IQ</b>{E(P.get("entryName") or "None yet")}' + (f'<br><span class="muted">&ldquo;{E(P["entryQuestion"])}&rdquo;</span>' if P.get("entryQuestion") else "") + '</div>'
         f'<div class="fact"><b>IQ pipeline</b>{E((P.get("pipeline") or {}).get("caseName", ""))}<br><span class="muted">{E((P.get("pipeline") or {}).get("stateName", ""))}</span></div>'
         f'<div class="fact"><b>IQ emphasis</b>{E(" → ".join((P.get("emphasis") or {}).get("order") or []))}</div></div>')
    s += f'<p>{md(ar.get("why", ""))} <span class="muted">Rule: {E(ar.get("rule", ""))}</span></p>'
    s += ('<h3>Where the IQ starts: the five layers against their bars</h3><table><tr><th>Layer</th><th>Level</th><th>What the data shows</th><th>The next bar</th></tr>'
          + "".join(f'<tr><td><b>{E(L.get("name"))}</b></td><td>{E(LVN.get(L.get("level"), L.get("level")))}</td><td>{E("; ".join(L.get("evidence") or []))}</td><td>{E(L.get("next"))}</td></tr>'
                    for L in P.get("layers") or []) + '</table>')
    s += '<h3>Usage across services</h3><div class="tw"><table><tr><th>Service</th><th>Measure</th><th>Value</th><th>Source · period</th></tr>' + "".join(
        "".join(f'<tr><td>{E(sv.get("name")) if i == 0 else ""}</td><td>{E(m.get("label"))}</td><td><b>{E(m.get("display"))}</b></td><td class="muted">{E(m.get("source"))} · {E(m.get("period"))}</td></tr>'
                for i, m in enumerate(sv.get("metrics") or [])) for sv in P.get("usage") or []) + '</table></div>'
    if P.get("plays"):
        s += '<h3>Plays the usage opens</h3>' + ul([f'**{p.get("name")}.** {p.get("line")}' for p in P["plays"]])
    if P.get("frontier"):
        s += '<h3>Frontier Accelerate plays that fit</h3>' + ul([f'**{p.get("name")}.** {p.get("d", "")}' for p in P["frontier"]])
    if P.get("patterns"):
        s += ('<h3>IQ patterns that fit</h3><table><tr><th>Pattern</th><th>IQs</th><th>Why here</th><th>Release states (verify before quoting)</th></tr>'
              + "".join(f'<tr><td><b>{E(p.get("name"))}</b></td><td>{" ".join(chip(k) for k in p.get("iqs") or [] if k in IQN)}</td><td>{md(p.get("why"))}</td><td class="muted">{md(p.get("status"))}</td></tr>'
                        for p in P["patterns"]) + '</table>')
    if P.get("otherIqs"):
        s += '<h3>The value of the other IQs</h3>' + ul([f'**{x.get("name")}** adds: {x.get("adds")}' for x in P["otherIqs"]])
    mo = P.get("motions") or {}
    if mo.get("items"):
        s += (f'<h3>Commercial motions, in order (internal; as of {E(mo.get("asOf", ""))}, confirm before quoting)</h3>'
              + "<ol>" + "".join(f'<li><b>{E(m.get("name"))}.</b> {md(m.get("why"))} {md(m.get("line"))}</li>' for m in mo["items"]) + "</ol>"
              + (f'<p class="note">AI Flex Plan path: {E(mo.get("path"))}.</p>' if mo.get("path") else ""))
    en = P.get("engagement") or {}
    s += (f'<h3>Engagement path</h3><p>Technical Workshop, <b>{E(en.get("module", ""))}</b> module. {md(en.get("path", ""))}</p>'
          + ul([f'**{x.get("k")}** ({x.get("s")}): {x.get("d")}' for x in en.get("stages") or []]))
    if P.get("nextSteps"):
        s += '<h3>Next steps at this account</h3><ol>' + "".join(f'<li>{md(x)}</li>' for x in P["nextSteps"]) + '</ol>'
    src = ", ".join(f'{x.get("name")} ({x.get("workspace")}){"" if x.get("collected") else " not collected"}' for x in P.get("sources") or [])
    s += (f'<p class="note">From the account brief of {E(P.get("generated", ""))} (microsoft-iq-account-positioning), usage to {E(per.get("lastClosedMonthName", ""))}, '
          f'{E(per.get("window12", ""))} for the 12-month figures. Sources: {E(src)}. {E(P.get("priority", ""))} Archetypes direct effort; they are not a forecast. '
          'Microsoft Confidential: never show this section, its numbers or its archetype to a customer.</p>')
    return s


def work_context_html(W):
    """Section W: the seller's own Work IQ context about the account, from the account brief."""
    if not W.get("collected"):
        return f'<div class="callout gap"><b>Not collected</b>{md(W.get("why", ""))} Read your Work IQ context with microsoft-iq-account-positioning, then rebuild.</div>'
    win, sk, calls = W.get("window") or {}, W.get("skipped") or {}, W.get("calls") or {}
    ns = int(sk.get("sensitive") or 0)
    s = f'<p class="lead">{md(W.get("summary", ""))}</p>'
    s += (f'<p class="note">Read only, from your own Microsoft 365{(", the " + str(win.get("days")) + " days to " + str(win.get("to"))) if win else ""}'
          f'{(", " + ", ".join(f"{v} {k}" for k, v in calls.items() if v)) if calls else ""}. {ns} sensitive item{"" if ns == 1 else "s"} skipped and never described.</p>')
    if W.get("timeline"):
        s += ('<h3>What has happened</h3><table><tr><th>Date</th><th>What</th><th>Who</th></tr>' + "".join(
            f'<tr><td>{E(t.get("date"))}<br><span class="muted">{E(t.get("kind"))}</span></td><td><b>{E(t.get("title"))}</b><br>{md(t.get("what", ""))}</td><td class="muted">{E(", ".join(t.get("who") or []))}</td></tr>'
            for t in W["timeline"]) + '</table>')
    if W.get("stakeholders"):
        s += ('<h3>Who is involved</h3><table><tr><th>Name</th><th>Role</th><th>Side</th><th>Notes</th></tr>' + "".join(
            f'<tr><td><b>{E(p.get("name"))}</b></td><td>{E(p.get("role"))}</td><td>{E(p.get("org"))}</td><td>{md(p.get("notes", ""))}</td></tr>' for p in W["stakeholders"]) + '</table>')
    cols = ""
    if W.get("asks"):
        cols += '<div><h3>Open asks</h3>' + ul([f'{x.get("text")} ({x.get("from", "")}, {x.get("date", "")})'.replace(" (, )", "") for x in W["asks"]]) + '</div>'
    if W.get("decisions"):
        cols += '<div><h3>Decisions</h3>' + ul([f'{x.get("text")}' + (f' ({x["date"]})' if x.get("date") else "") for x in W["decisions"]]) + '</div>'
    if cols:
        s += f'<div class="cols">{cols}</div>'
    if W.get("followUps"):
        s += ('<h3>Next steps and follow-ups</h3><table><tr><th>Follow-up</th><th>Owner</th><th>Due</th><th>Status</th></tr>' + "".join(
            f'<tr><td>{md(x.get("text"))}</td><td>{E(x.get("owner"))}</td><td>{E(x.get("due"))}</td><td>{E(x.get("status"))}</td></tr>' for x in W["followUps"]) + '</table>')
    if W.get("positioned"):
        s += '<h3>Already positioned</h3>' + ul([f'**{x.get("what")}** ({x.get("when", "")}): {x.get("reaction", "")}' for x in W["positioned"]])
    if W.get("documents"):
        s += '<h3>Documents</h3>' + ul([f'{x.get("title")}' + (f' ({x["date"]})' if x.get("date") else "") + (f': {x["why"]}' if x.get("why") else "") for x in W["documents"]])
    s += '<p class="note">Microsoft Confidential: your own work context, for your preparation only. Never show it to a customer or put it in the demo.</p>'
    return s


def build(gpath, dpath, out):
    def _rj(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    # the guide reads the demo exactly as the demo builder fills it (defaults, no release status on screen)
    G = relabel(_rj(gpath)); D = ig8_hist_sub(fill_iqx(relabel(_rj(dpath)), "seller"))
    errors = validate_experience(D)
    if errors: sys.exit("ERROR: " + "; ".join(errors))
    if (D.get("meta") or {}).get("scenarioFrom") != "example" and (D.get("meta") or {}).get("customer") != "Contoso Health Plans":
        lo = leftover_terms(G, (D.get("meta") or {}).get("customer"))
        if lo: print("WARN: guide.json still carries the reference example's names, rewrite these: " + "; ".join(lo))
    ce, cw = guide_copy_findings(G, D)
    for w in cw: print("WARN:", w)
    if ce: sys.exit("ERROR: " + "; ".join(ce))
    # the operator script names controls in bold: each must be a label the demo shows
    labs, odd = demo_labels(D, {(G.get("meta") or {}).get("demoFile")}), []
    for i, s in enumerate((G.get("D") or {}).get("scenes") or []):
        odd += [f"D.scenes[{i}] ({s.get('time', '')}): '{b}'" for b in re.findall(r"\*\*(.+?)\*\*", str(s.get("clicks") or "")) if b not in labs and not KEY_LABEL.fullmatch(b)]
    if odd: print(f"WARN: {len(odd)} bold label{'s' if len(odd) != 1 else ''} in the operator script {'are' if len(odd) != 1 else 'is'} not on screen in the demo; use the exact control, tab or record label: " + "; ".join(odd[:8]) + (" …" if len(odd) > 8 else ""))
    _es = (D.get("iqx") or {}).get("estate") or {}
    if _es and not _es.get("oneLabel"): _es["oneLabel"] = FABRIC_ONE
    M = G["meta"]; ag = D["scenario"]["agents"]; tbs = D["architecture"]["toolboxes"]; dm = D["meta"]
    tbn = {t["id"]: t["name"] for t in tbs}; per = dm.get("persona") or {}
    brand = dm["brand"]["primary"]; brand_d = dm["brand"].get("primaryDark") or brand
    V = D["impact"]["value"]; val = {k: value_calc(V, k) for k in SCN}
    rng = f"{_money(val['conservative']['annual'])} to {_money(val['stretch']['annual'])}"
    A = G["A"]; f = A["fy27"]
    # section numbers: the account brief's two sections follow the executive summary when guide.json has them
    order = ["A"] + [x for x in ("P", "W") if G.get(x)] + ["B", "J", "F", "H", "L", "C", "D", "E", "I", "value", "blueprint", "real", "K", "M", "learn"]
    N = {k: str(i + 1) for i, k in enumerate(order)}
    # ---------------- cover
    avatars = "".join(f'<span class="av" style="--c:{IQC[(a.get("iq") or ["fabric"])[0]]}" title="{E(a["name"])}">{E(_initials(a["name"]))}</span>' for a in ag)
    ncs = sum(1 for a in ag if a.get("runtime") == "copilot-studio")
    logo = dm["brand"].get("logo")
    mono = f'<span class="mono"><img src="{E(logo)}" alt=""></span>' if logo else f'<span class="mono">{E(dm["brand"].get("initials") or _initials(M["customer"]))}</span>'
    cover = (f'<section id="cover" class="cover"><div class="cv"><div class="cvb">{mono}<div><b>{E(M["customer"])}</b><span>{E(M["vertical"])}</span></div><span class="int">Microsoft internal · seller-facing</span></div>'
             f'<p class="eye lt">Seller Prep Guide</p><h1>{E(M["useCase"])}</h1><p class="promise">{md(A["narrative"])}</p>'
             f'<div class="chips"><span>TPID {E(M["tpid"])}</span><span>Prepared {E(M["date"])}</span><span>Lead IQ: {E(_plainmd(A["leadIQ"]))}</span></div>'
             f'<a class="btn white" href="{E(M["demoFile"])}">Open the demo</a></div>'
             f'<div class="glance"><div><p class="eye">The conversation</p><p><b>{E(_plainmd(f["lead"]))}</b></p><p class="mut">KPI: {E(_plainmd(f["kpi"]))}</p></div>'
             f'<div><p class="eye">The agents</p><p class="avs">{avatars}</p><p>{len(ag)} agents sized to this process: ' + (f'{len(ag) - ncs} built in Microsoft Foundry and {ncs} in Copilot Studio, built and owned by a business team' if ncs else 'built in Microsoft Foundry') + '.</p></div>'
             f'<div><p class="eye">The human decision</p><p><b>{E(per.get("name", ""))}</b>, {E(per.get("role", ""))}, approves, revises or rejects.</p></div>'
             f'<div><p class="eye">The value hypothesis</p><p class="big">{rng}</p><p class="mut">per year, to validate with the customer</p></div></div></section>')
    # ---------------- 1 executive summary
    s = f'<p class="lead">{md(A["summary"])}</p><div class="grid4">' + "".join(f'<div class="fact"><b>{E(x["label"])}</b>{md(x["value"])}</div>' for x in A["snapshot"]) + '</div>'
    if A.get("whatsnew"): s += '<div class="callout igs"><b>' + E(A["whatsnew"]["title"]) + '</b><span class="ln">' + E(A["whatsnew"]["line"]) + '</span>' + ul(A["whatsnew"].get("points", [])) + '</div>'
    s += f'<h3>FY27 Conversation (seller hypothesis — validate)</h3><table class="kv"><tr><th>Lead Conversation</th><td>{md(f["lead"])}</td></tr><tr><th>Entry-point Conversation</th><td>{md(f["entryPoint"])}</td></tr><tr><th>Cue that triggered it</th><td>{md(f["cue"])}</td></tr><tr><th>Customer outcome and KPI</th><td>{md(f["outcome"])} · <b>{md(f["kpi"])}</b></td></tr><tr><th>Rationale</th><td>{md(f["rationale"])}</td></tr><tr><th>Validate with the customer</th><td>{ul(f["validation"])}</td></tr><tr><th>Lead IQ</th><td>{md(A["leadIQ"])}</td></tr><tr><th>ATM alignment</th><td>{md(A["atm"])}</td></tr></table>'
    s += '<h3>Use cases considered</h3><table><tr><th>Use case</th><th>Seeded by</th><th>Agents and IQs</th><th>Why</th></tr>' + "".join(
        f'<tr class="{"chosen" if o.get("chosen") else ""}"><td><b>{E(o["name"])}</b>{" <span class=pill>Selected</span>" if o.get("chosen") else ""}</td><td>{md(o["seed"])}</td><td>{md(o["agents"])}</td><td>{md(o["why"])}</td></tr>' for o in A["options"]) + '</table>'
    s += f'<p class="note">{md(A["selectionNote"])}</p>'
    sA = psec("A", N["A"], "Account and opportunity", "Executive summary", "The story for this account, the FY27 conversation to validate and why this use case was chosen.", s, True)
    sP = psec("P", N["P"], "Account and opportunity", "Account positioning", "Where Microsoft IQ starts at this account, from its usage across services: the archetype, entry IQ and opener, the plays, IQ patterns, commercial motions and engagement path. Microsoft Confidential.", account_positioning_html(G["P"])) if G.get("P") else ""
    sW = psec("W", N["W"], "Account and opportunity", "Your Work IQ context", "What has happened with this account in your own work: meetings and threads, who is involved, open asks, decisions and next steps. Microsoft Confidential.", work_context_html(G["W"])) if G.get("W") else ""
    B = G["B"]
    if B.get("opportunities"):
        s = f'<p>{md(B["intro"])}</p><table><tr><th>Opportunity (MSX)</th><th>Stage</th><th>Solution area · play</th><th>Azure pipeline</th></tr>' + "".join(f'<tr><td>{md(o["name"])}</td><td>{E(o["stage"])}</td><td>{E(o["area"])} · {E(o["play"])}</td><td>{E(o["pipe"])}</td></tr>' for o in B["opportunities"]) + '</table>'
    else:
        s = f'<div class="callout gap"><b>Opportunities not shown</b>{md(B["intro"])}</div>'
    s += f'<h3>Usage headline</h3>{ul(B["usageHeadline"])}' + (f'<p class="note">{md(" ".join(B.get("notes", [])))}</p>' if B.get("notes") else "")
    sB = psec("B", N["B"], "Account and opportunity", "Opportunity context", "Open opportunities and the usage headline, as visible to the preparer.", s)
    J = G["J"]
    if J.get("series"):
        s = f'<p>{md(J["intro"])}</p><div class="charts">' + "".join(f'<div class="chartc"><b>{E(se["name"])}</b><div class="sub">{md(se["source"])}</div>{bars(se, J["months"])}</div>' for se in J["series"]) + '</div>'
        s += '<table><tr><th>Measure</th>' + "".join(f'<th>{E(m)}</th>' for m in J["months"]) + '</tr>' + "".join('<tr><td>' + E(se["name"]) + '</td>' + "".join(f'<td>{E(fmt(v, se.get("unit","")) if isinstance(v,(int,float)) else (v or "not yet published"))}</td>' for v in se["values"]) + '</tr>' for se in J["series"]) + '</table>'
        s += f'<h3>Read-out</h3>{ul(J["readout"])}<p class="note">{md(" ".join(J["notes"]))}</p>'
    else:
        s = f'<div class="callout gap"><b>Usage not shown</b>{md(J["intro"])}</div>' + (f'<p class="note">{md(" ".join(J.get("notes", [])))}</p>' if J.get("notes") else "")
    sJ = psec("J", N["J"], "Account and opportunity", "Usage, last six months", "Consumption trends behind the conversation.", s)
    sF = psec("F", N["F"], "Account and opportunity", "Offers and programs", "AI Flex Plan, Frontier Accelerate and Microsoft IQ commercial notes. Confirm before quoting.", offers_html(G, M))
    H = G["H"]
    s = ("<ul>" + "".join(f'<li><b>{E(p["title"])}</b> — {md(p["detail"])} <span class="src">{md(p["source"])}</span></li>' for p in H["proof"]) + "</ul>" if H["proof"] else "<p>No verified proof point matched yet.</p>") + (f'<p class="note">{md(H.get("note",""))}</p>' if H.get("note") else "")
    sH = psec("H", N["H"], "Account and opportunity", "Customer proof points", "Public stories that match this scenario.", s)
    L = G["L"]
    s = '<p>' + md(L["note"]) + '</p>' + ('<table><tr><th>Present at this customer</th><th>How to position</th><th>Seller next step</th></tr>' + "".join(f'<tr><td><b>{E(r["who"])}</b></td><td>{md(r["position"])}</td><td>{md(r["next"])}</td></tr>' for r in L["rows"]) + '</table>' if L["rows"] else "") + '<p class="note">Guardrails: lead with the use case; acknowledge strengths; argue where the context lives and who governs it; no "no other platform" claims; no price or accuracy claims without a head-to-head test.</p>'
    sL = psec("L", N["L"], "Account and opportunity", "Competitive edge", "Where the context lives and who governs it.", s)
    # ---------------- discovery, demo prep and coaching
    C = G["C"]
    source_note = (f'From <i>Frontier Discovery Questions — Approach and Questions</i> (October 2026), vertical <b>{E(C["vertical"])}</b>, pages {E(C["pages"])}. The industry, compete, persona and Amplify questions are quoted from the deck as written; the Microsoft IQ Platform questions are this guide\'s own, and the questions to ask first are picked from both.'
                   if C.get("pages") and C["pages"] != "not applicable" else 'Scenario-specific discovery prompts, not quotations from an official discovery document.')
    s = f'<p>{source_note}</p><h3>Ask these first</h3><table><tr><th>#</th><th>Question</th><th>Listen for</th></tr>' + "".join(f'<tr><td>{i+1}</td><td>{md(q["q"])}</td><td>{md(q["listen"])}</td></tr>' for i, q in enumerate(C["priority"])) + '</table>'
    s += f'<div class="cols"><div><h3>{E(C["vertical"])} — general industry questions</h3>{ul(C["general"])}</div><div><h3>{E(C["vertical"])} — compete questions</h3>{ul(C["compete"])}</div></div>'
    if C.get("persona"): s += f'<h3>Persona questions · {E(C["persona"]["name"])}</h3>{ul(C["persona"]["questions"])}'
    s += '<h3>Cue → use case → entry-point Conversation</h3><table><tr><th>If you hear</th><th>Use case</th><th>Entry-point Conversation</th><th>Heard at this customer?</th></tr>' + "".join(f'<tr><td>{md(c["cue"])}</td><td>{md(c["useCase"])}</td><td>{md(c["entry"])}</td><td>{md(c["heard"])}</td></tr>' for c in C["cues"]) + '</table>'
    s += f'<div class="cols"><div><h3>Amplify your intelligence — hero questions (p.256)</h3>{ul(C["amplifyHero"])}</div><div><h3>Indicators to listen for (p.266)</h3>{ul(C["amplifyIndicators"])}</div></div><h3>Microsoft IQ Platform questions</h3>{ul(C["platform"])}'
    sC = psec("C", N["C"], "Discovery, demo prep and coaching", "Discovery questions", "What to ask first, what to listen for and how cues map to use cases.", s)
    Dd = G["D"]
    s = f'<div class="callout"><b>Opening (30–60 seconds)</b>{md(Dd["opening"])}</div><p class="note">Demo file: <b>{E(M["demoFile"])}</b>. Presenter keys: T tour · K sources · A how it works · I impact · O Agent Optimizer and improvement loop · P business plugin · M Microsoft Copilot · W customer website · C Teams channel · V voice agent · D back to the console · S skip replay · R reset · Esc close.</p>'
    s += '<div class="tw"><table class="script"><tr><th>Time</th><th>Seller says</th><th>Clicks / shows</th><th>Expected UI</th><th>Why it matters</th><th>Pause / question</th><th>Recovery</th><th>Transition</th></tr>' + "".join(
        f'<tr{ign_cls(x)}><td>{E(x["time"])}{ign_pill(x)}</td><td>{md(x["says"])}</td><td>{md(x["clicks"])}</td><td>{md(x["expect"])}</td><td>{md(x["why"])}</td><td>{md(x["pause"])}</td><td>{md(x["recovery"])}</td><td>{md(x["transition"])}</td></tr>' for x in Dd["scenes"]) + '</table></div>'
    s += ig8_coach_html(D, "se") + voice_note_seller(D) + f'<div class="callout"><b>Close</b>{md(Dd["close"])}</div>'
    sD = psec("D", N["D"], "Discovery, demo prep and coaching", "Demo walkthrough and operator script", "Scene by scene: what to say, what to click and how to recover.", s)
    Ee = G["E"]
    s = "".join(f'<p>{md(p)}</p>' for p in Ee["paras"]) + f'<h3>What the demo proves</h3>{ul(Ee["proves"])}' + iq_assets_html(G, D) + webiq_prep_html(D)
    sE = psec("E", N["E"], "Discovery, demo prep and coaching", "Strategy and positioning", "What the demo proves, the assets that land the first use case and Web IQ to test live before the meeting.", s)
    I = G["I"]
    s = (f'<div class="callout"><b>Lead with this</b>"We build your agents once in Microsoft Foundry and put them where your people want to work, in Microsoft Copilot and Teams. Your business teams build and own their Copilot Studio agents, working in the same flow."</div>'
         f'<div class="cols3"><div><h3>Before the demo</h3>{ul(I["pre"])}</div><div><h3>During the demo</h3>{ul(I["during"])}</div><div><h3>After the demo</h3>{ul(I["post"])}</div></div><h3>Questions to expect</h3><table>' + "".join(f'<tr><th>{md(q["q"])}</th><td>{md(q["a"])}</td></tr>' for q in I["faq"]) + '</table>')
    sI = psec("I", N["I"], "Discovery, demo prep and coaching", "Coaching", "Before, during and after the demo, and the questions to expect.", s)
    # ---------------- make it real
    sV = psec("value", N["value"], "Make it real", "Value and ROI", "The value hypothesis to test with the customer. Every number is an assumption until the customer replaces it; the demo's Impact view runs the same model.",
              value_roi(D, _plainmd(f["kpi"])) + '<h3>What to validate with the customer</h3>' + ul(["Replace the volume, the hands-on minutes and the loaded cost with the customer's own numbers.", "Confirm which costly outcome the agents reduce, and what one costs today.", "Agree how the baseline is measured before a pilot starts, and who owns each measure."]))
    sBP = psec("blueprint", N["blueprint"], "Make it real", "Agent blueprint", "The spec both build paths start from: the agents in replay order, what each receives and hands off, and the instructions ready for Foundry.", blueprint(D, agent_instructions))
    PD = _paths_data(D, G)
    sR = psec("real", N["real"], "Make it real", "How to make this real: two build paths", "The IQ Accelerator and the Agentic Loop, step by step, with prompts that carry this scenario. Open a prompt to see the customization.", paths_html(D, G, PD))
    K = G["K"]
    s = f'<div class="callout"><b>The ask</b>{md(K["decision"])}</div><div class="cols"><div><h3>1 · Choose a build path: Agentic Loop SDD or Rapid, or the IQ Accelerator</h3>{ul(K["walkthrough"])}</div><div><h3>2 · IQ Workshop on their use case</h3>{ul(K["workshop"])}</div></div><h3>Invite</h3>{ul(K["invite"])}<h3>Follow-up</h3><p>{md(K["followup"])}</p><p class="note">Nothing has been booked; this is the recommended ask.</p>'
    sK = psec("K", N["K"], "Make it real", "Next customer decision", "The ask, the invite and the follow-up.", s)
    Mm = G["M"]
    s = f'<p>{md(Mm["summary"])}</p><h3>Agents</h3><div class="tw"><table><tr><th>Agent</th><th>Step</th><th>Runtime and why</th><th>Harness</th><th>Model and why</th><th>Toolboxes</th><th>IQ</th></tr>' + "".join(
        f'<tr><td><b>{E(a["name"])}</b><br><span class="muted">{E(a["role"])}</span></td><td>{STG[a["stage"]]}</td><td>{E(RTN[a["runtime"]])}<br><span class="muted">{E(a.get("runtimeWhy",""))}</span></td><td>{E(fw(a))}<br><span class="muted">{E(a.get("frameworkWhy",""))}</span></td><td>{E(a["model"])}<br><span class="muted">{E(a.get("modelWhy",""))}</span></td><td>{"<br>".join(E(tbn[t]) for t in a["toolboxes"])}</td><td>{" ".join(chip(k) for k in a["iq"])}</td></tr>' for a in ag) + '</table></div>'
    s += '<h3>Runtime choices and developer tools</h3>' + runtimes(D)
    s += '<h3>Toolboxes</h3><table><tr><th>Toolbox</th><th>Scope</th><th>Tools</th></tr>' + "".join(f'<tr><td><b>{E(t["name"])}</b></td><td>{E(t["scope"])}</td><td>' + "<br>".join(E(x["name"]) + (' <span class="pill amber">Approval</span>' if x.get("approval") else "") for x in t["tools"]) + '</td></tr>' for t in tbs) + '</table>'
    s += '<h3>Foundry IQ: from traditional RAG to agentic retrieval</h3>' + foundry_evolution(D) + '<h3>How the query is built: three questions from this scenario</h3>' + query_examples(D)
    s += '<h3>The value people have today</h3>' + value_today(D)
    s += f'<h3>Governance and trust</h3>{ul(Mm["governance"])}<h3>Release status (verify before quoting)</h3><table><tr><th>Capability shown</th><th>Status</th><th>Checked</th></tr>' + "".join(release_row(r) for r in Mm["release"]) + '</table>'
    sM = psec("M", N["M"], "Make it real", "Architecture, runtimes and governance", "How the agents run, how Foundry IQ answers in this scenario and what is generally available.", s)
    sLx = psec("learn", N["learn"], "Make it real", "Microsoft Learn library", "Every Microsoft Learn and developer resource behind the demo, by topic. Keep what fits: Email leads with it, followed by the agent blueprint and the two build paths.", learn_library(D))
    groups = [("Account and opportunity", [("A", N["A"], "Executive summary")] + [(k, N[k], t) for k, t in (("P", "Account positioning"), ("W", "Your Work IQ context")) if G.get(k)]
               + [("B", N["B"], "Opportunity context"), ("J", N["J"], "Usage, last six months"), ("F", N["F"], "Offers and programs"), ("H", N["H"], "Customer proof points"), ("L", N["L"], "Competitive edge")]),
              ("Discovery, demo prep and coaching", [("C", N["C"], "Discovery questions"), ("D", N["D"], "Demo walkthrough"), ("E", N["E"], "Strategy and positioning"), ("I", N["I"], "Coaching")]),
              ("Make it real", [("value", N["value"], "Value and ROI"), ("blueprint", N["blueprint"], "Agent blueprint"), ("real", N["real"], "Two build paths"), ("K", N["K"], "Next customer decision"), ("M", N["M"], "Architecture and governance"), ("learn", N["learn"], "Learn library")])]
    nav = ('<a class="nv-c" href="#cover">Cover</a>' + "".join(f'<p class="eye">{E(g)}</p><ol>' + "".join(f'<li><a href="#{i}"><span>{n}</span>{E(t)}</a></li>' for i, n, t in items) + "</ol>" for g, items in groups)
           + fb_nav() + '<div class="nv-x"><button type="button" class="nvb" data-ps="open">Expand all</button><button type="button" class="nvb" data-ps="close">Collapse all</button></div>')
    looked = bool(G["B"].get("opportunities") or G["J"].get("series"))
    fnote = (f'Usage and pipeline figures come from Microsoft internal Power BI models and MSX as visible to the preparer on {E(M["date"])}. Demo figures are simulated.'
             if looked else f'Opportunity and usage lookups were not run for this guide; sections {N["B"]} and {N["J"]} say so. Demo figures are simulated.')
    css = SELLER_CSS.replace("__BRAND__", brand).replace("__BRAND_D__", brand_d) + FB_CSS + IG_SCSS + G8_CSS + KIT_CSS
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Seller Prep Guide · {E(M["customer"])}</title><style>:root{{--brand:{E(brand)};--brand-d:{E(brand_d)}}}{css}</style></head><body>'
            f'<header class="top">{mono.replace("mono", "mono sm")}<b>{E(M["customer"])}</b><span class="mut">Seller Prep Guide</span><span class="sp"></span><a class="btn primary" href="{E(M["demoFile"])}">Open the demo</a>{mail_button(tip="Email Microsoft Learn by topic, the agent blueprint and the two build paths. Add more from this guide if you need it.", aria="Email Microsoft Learn by topic, the agent blueprint and the build paths")}{fb_header_button()}</header>'
            f'<div class="lay"><nav class="toc" aria-label="Contents"><button type="button" class="toc-tg" aria-expanded="false" aria-controls="toc-l">Sections<span aria-hidden="true">▾</span></button><div class="toc-l" id="toc-l">{nav}</div></nav><main>{cover}{sA}{sP}{sW}{sB}{sJ}{sF}{sH}{sL}{sC}{sD}{sE}{sI}{sV}{sBP}{sR}{sK}{sM}{sLx}{feedback_block()}'
            f'<p class="fnote">{fnote}</p></main></div>'
            f'{fb_script()}<script>{G8_JS}</script>{seller_mail(D, G, PD)}<script>{KIT_JS}</script><script>{VALUE_JS}</script><script>{NAV_JS}</script></body></html>')
    for must in ('id="feedback"', 'data-send="teams"', 'data-send="mail"', 'data-send="copy"', E(FB_TEAM), E(POC["name"])):
        if must not in page: sys.exit("ERROR: the guide is missing its feedback section: " + must)
    if re.search(r"Built by the Microsoft AI|Skill built by the", page): sys.exit("ERROR: outputs carry no 'Built by' credit line")
    if "<img" in page.split('id="feedback"')[1]: sys.exit("ERROR: the feedback section carries no photo")
    # the rule is about who builds; the people in the seller's own Work IQ context (section W) keep their real titles
    if re.search(r"Solution Engineer", re.sub(r'<section id="W" class="ps">.*?</section>', "", page.split('id="feedback"')[0], flags=re.S)): sys.exit("ERROR: the build paths must not assign the work to a Solution Engineer")
    open(out, "w", encoding="utf-8").write(page)
    print(f"value hypothesis in the guide: {rng} per year (computed)")
    print("wrote", out, len(page.encode("utf-8")), "bytes")


def seller_mail(D, G, PD):
    """The email composer of the Seller Prep Guide: Microsoft Learn by topic leads, then the agent blueprint (12) and the two
    build paths (13), all selected; every other section waits, unselected, under More from this guide."""
    n = len(D["scenario"]["agents"])
    focus = [{"id": "learn", "kind": "learn", "t": "Microsoft Learn by topic", "tag": "Leads the email",
              "d": "Every resource behind the demo, grouped by topic, with its kind and link. Select or clear a whole topic, or open one to pick single pages."},
             {"id": "blueprint", "kind": "sec", "t": "Agent blueprint", "short": "Agent blueprint",
              "d": f"The {n} agents in replay order: what each does, runtime, model family, toolboxes, what it receives and what it hands off."},
             {"id": "real", "kind": "sec", "t": "How to make this real: two build paths", "short": "Two build paths",
              "d": "The IQ Accelerator and the Agentic Loop, step by step. Prompts 1 to 4 go in full into the copied and downloaded email; the short email names them. The IQ Accelerator path is for Microsoft and partner builders."}]
    return mail_config(D, "Seller Prep Guide", note="Sections marked Internal carry Microsoft account, pipeline, usage or coaching notes: send them only inside Microsoft.",
                       internal=("A", "B", "J", "F", "H", "L", "C", "D", "E", "I", "K") + tuple(x for x in ("P", "W") if G.get(x)), focus=focus,
                       parts={"blueprint": blueprint_mail(D), "real": paths_mail(D, G, PD)},
                       title="Email Microsoft Learn, the agent blueprint and the build paths",
                       lede="Microsoft Learn by topic leads the email, then the agent blueprint and the two build paths. Add more from this guide below. Long emails are copied in full: paste them into the message.")


def _plainmd(t): return re.sub(r"\*\*(.+?)\*\*", r"\1", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(t or "")))


def offers_html(G, M):
    return ('<p class="note">Inherited reference material dated 22 Nov 2026; this builder does not verify commercial terms. Confirm at <a href="https://aka.ms/AIFlexPlan" target="_blank" rel="noopener">aka.ms/AIFlexPlan</a> and the current Field FAQ before quoting. Never put pricing or terms in the customer demo.</p>'
            '<h3>AI Flex Plan</h3><ul><li><b>What it is:</b> commit an amount once and flex spend across eligible Microsoft AI services as needs evolve. 1- or 3-year term; pay monthly or upfront.</li>'
            '<li><b>How it fits:</b> decrements MACC and inherits the Azure Consumption Discount; ME7 and MACC are not prerequisites; complements the ME7+ consumption motion. Field is empowered to negotiate a discount (check the current terms). Empowerment lever — no nomination needed.</li>'
            '<li><b>Eligible services:</b> GitHub AI Credits · Microsoft Copilot Credits (usage-based billing across Copilot, Cowork, Copilot Studio, Fabric, Dynamics 365, Windows 365 for Agents, Contact Center Intelligence) · Microsoft IQ (Work IQ, Web IQ, Foundry IQ, Fabric IQ — Fabric IQ billed through Copilot Credits) · Microsoft Foundry (excluding models bought through Marketplace) · Microsoft Perception · Microsoft Security Copilot.</li>'
            '<li><b>Availability:</b> available from 17 Nov 2026 for MCA-E customers buying direct. Not within EA (EA keeps Agent P3 through field empowerment only, no programmatic discount); not for CSP today (CSP: ME7 with Copilot Credit packs). Replaces the Agent Pre-Purchase Plan (P3); P3 deprecation planned Jan–Feb 2027.</li></ul>'
            '<h3>Also in Frontier Accelerate</h3><ul><li><b>Agent credits (Service-Specific Conditional Azure Credit Offer):</b> 33% Azure credits on incremental eligible agent spend (Foundry Models excluding Anthropic, Foundry Tools, GitHub), up to $500K; direct MCA-E, MACC or non-MACC; nominate in Sales Agent or the FAFA tool.</li>'
            '<li><b>Trusted Expertise:</b> Cloud Accelerate Factory (Microsoft-invested deployment assistance) and specialized partners.</li>'
            '<li><b>Skilled Teams:</b> Executive immersion (90 minutes) · Frontier CxO Design Session (2 hours to a 90-day proof of value) · Frontier Build Challenge (3-hour build event). Subject to eligibility, approval and availability.</li>'
            '<li><b>Complementary (purchased separately):</b> Frontier Co (FDE, ISD) co-builds the customer\'s IQ and agents (Industry Advisor assessment); Unified Agents EDE (18% one-year / 25% multi-year empowerment).</li></ul>'
            '<h3>Microsoft IQ commercial notes</h3><ul><li>No new SKU and no platform price: underlying licenses and consumption apply. Never quote a platform price.</li><li>Work IQ is included in licensed Copilot Chat; custom and third-party agent API use is billed in Copilot Credits.</li><li>Fabric IQ base usage comes with Copilot for Power BI Pro; advanced use through Copilot Credits or Fabric capacity.</li><li>Foundry IQ and Web IQ are Azure consumption (MACC eligible).</li></ul>'
            + (f'<h3 class="ign">Microsoft IQ commercial notes, checked 22 Nov 2026</h3>{ul(G["F"]["whatsnew"])}' if G.get("F", {}).get("whatsnew") else "")
            + (f'<h3>For {E(M["customer"])}</h3>{ul(G["F"]["extra"])}' if G.get("F", {}).get("extra") else ""))


NAV_JS = r"""(function(){
function openTo(id){ var s = document.getElementById(id); if (!s) return; var d = s.querySelector(':scope > details'); if (d) d.open = true; }
var toc = document.querySelector('.toc'), tg = toc && toc.querySelector('.toc-tg');
if (tg) tg.addEventListener('click', function(){ var on = !toc.classList.contains('open'); toc.classList.toggle('open', on); tg.setAttribute('aria-expanded', on); });
document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('a[href^="#"]'); if (a){ var id = a.getAttribute('href').slice(1); if (id){ openTo(id); } if (toc && a.closest('.toc')){ toc.classList.remove('open'); if (tg) tg.setAttribute('aria-expanded', 'false'); } }
  var b = e.target.closest && e.target.closest('[data-ps]'); if (b){ var on = b.getAttribute('data-ps')==='open'; Array.prototype.forEach.call(document.querySelectorAll('.ps > details'), function(d){ d.open = on; }); } });
if (location.hash) openTo(location.hash.slice(1));
var links = Array.prototype.slice.call(document.querySelectorAll('.toc a[href^="#"]'));
var obs = window.IntersectionObserver ? new IntersectionObserver(function(es){ es.forEach(function(en){ if (en.isIntersecting){ links.forEach(function(l){ l.classList.toggle('on', l.getAttribute('href')==='#'+en.target.id); }); } }); }, {rootMargin:'-20% 0px -70% 0px'}) : null;
if (obs) Array.prototype.forEach.call(document.querySelectorAll('main > section[id]'), function(s){ obs.observe(s); });
window.addEventListener('beforeprint', function(){ Array.prototype.forEach.call(document.querySelectorAll('.ps > details'), function(d){ d.open = true; }); });
})();"""

SELLER_CSS = r"""
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:"Segoe UI",-apple-system,Arial,sans-serif;color:#1b1a19;background:#f4f6f9;font-size:14px;line-height:1.5}
a{color:var(--brand-d)}
.top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:10px;background:#fff;border-bottom:1px solid #e1dfdd;padding:10px 22px}.top b{font-size:15px}.top .mut{color:#605e5c}.top .sp{flex:1}
.mono{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:12px;background:#fff;color:var(--brand);font-weight:800;font-size:16px;overflow:hidden}.mono img{width:auto;height:100%;max-width:160px;object-fit:contain}.mono:has(img){width:auto;min-width:44px;max-width:180px;padding:5px 9px;background:#fff}
.mono.sm{width:30px;height:30px;border-radius:8px;font-size:12px;background:var(--brand);color:#fff}.mono.sm:has(img){background:#fff;padding:3px 7px;width:auto;min-width:30px;max-width:130px}.mono.sm img{max-width:116px}
.btn{display:inline-flex;align-items:center;gap:6px;border:1px solid #c8c6c4;background:#fff;color:#1b1a19;border-radius:8px;padding:6px 12px;font-weight:600;font-size:13px;text-decoration:none;cursor:pointer}.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}.btn.white{background:#fff;border-color:#fff;color:var(--brand-d)}
.lay{display:grid;grid-template-columns:250px minmax(0,1fr);gap:28px;max-width:1460px;margin:0 auto;padding:22px 22px 40px}
.toc{position:sticky;top:72px;align-self:start;max-height:calc(100vh - 90px);overflow:auto;font-size:13px}.toc-tg{display:none}
.toc .eye{margin:14px 0 4px}.toc ol{list-style:none;margin:0;padding:0}.toc li a{display:flex;gap:10px;padding:5px 10px;border-radius:8px;color:#323130;text-decoration:none}.toc li a span{width:18px;color:#8a8886;font-weight:700;text-align:right}
.toc a:hover{background:#eef2f7}.toc a.on{background:#fff;color:var(--brand-d);font-weight:700;box-shadow:0 1px 3px rgba(0,0,0,.06)}.nv-c{display:block;padding:5px 10px;border-radius:8px;color:#323130;text-decoration:none}
.nv-x{display:flex;gap:6px;margin:14px 0 8px}.nvb{border:1px solid #c8c6c4;background:#fff;border-radius:8px;padding:4px 9px;font-size:12px;font-weight:600;cursor:pointer}
.eye{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#605e5c;margin:0}
.cover{border-radius:20px;overflow:hidden;background:#fff;box-shadow:0 8px 30px rgba(16,24,40,.08);margin-bottom:22px}
.cv{background:linear-gradient(135deg,var(--brand),var(--brand-d));color:#fff;padding:26px 30px 24px}.cvb{display:flex;align-items:center;gap:12px}.cvb .mono{flex:none}.cvb b{display:block;font-size:17px}.cvb span{font-size:13px;opacity:.9}
@media (max-width:560px){.cvb{flex-wrap:wrap}.cvb .mono:has(img){max-width:100%}}
.cvb .int{margin-left:auto;border:1px dashed rgba(255,255,255,.7);border-radius:999px;padding:3px 12px;font-size:12px;font-weight:600}
.cv .eye.lt{color:rgba(255,255,255,.85);margin-top:18px}.cv h1{margin:4px 0 8px;font-size:32px;letter-spacing:-.02em}.promise{max-width:860px;font-size:15.5px;opacity:.95}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 16px}.chips span{border:1px solid rgba(255,255,255,.55);border-radius:999px;padding:3px 12px;font-size:12.5px;font-weight:600}
.glance{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}.glance>div{padding:16px 18px;border-right:1px solid #edebe9}.glance>div:last-child{border:0}.glance p{margin:4px 0 0;font-size:13.5px}.glance .big{font-size:22px;font-weight:800;color:#1b1a19}
.avs{display:flex}.av{width:28px;height:28px;border-radius:50%;background:color-mix(in srgb,var(--c) 18%,#fff);border:2px solid var(--c);color:#1b1a19;font-size:10px;font-weight:800;display:inline-flex;align-items:center;justify-content:center;margin-right:-4px}
.mut,.muted{color:#605e5c}.ps{margin-bottom:12px}
.ps>details{background:#fff;border:1px solid #e1dfdd;border-radius:16px;overflow:hidden;box-shadow:0 1px 3px rgba(16,24,40,.04)}
.ps-h{list-style:none;display:flex;align-items:flex-start;gap:14px;padding:16px 20px;cursor:pointer}.ps-h::-webkit-details-marker{display:none}
.ps-h .num{flex:none;width:38px;height:38px;border-radius:12px;background:var(--brand);color:#fff;font-weight:800;font-size:15px;display:flex;align-items:center;justify-content:center}
.ps-h>div{flex:1}.ps-h h2{margin:2px 0 2px;font-size:20px;letter-spacing:-.01em}.ps-l{margin:0;color:#605e5c;font-size:13px}
.ps-t{flex:none;width:28px;height:28px;border-radius:50%;background:#f3f2f1;position:relative;margin-top:6px}.ps-t:before{content:"";position:absolute;left:10px;top:8px;width:7px;height:7px;border-right:2px solid #605e5c;border-bottom:2px solid #605e5c;transform:rotate(45deg);transition:transform .2s}
details[open]>.ps-h .ps-t:before{transform:rotate(225deg);top:11px}.ps-h:hover .ps-t{background:#e6f1fb}
.ps-b{padding:2px 22px 20px;border-top:1px solid #f0efee}
h3{font-size:15px;margin:18px 0 6px}
table{width:100%;border-collapse:collapse;font-size:13px;margin:6px 0}th,td{text-align:left;vertical-align:top;padding:7px 8px;border-bottom:1px solid #edebe9}th{color:#605e5c;font-size:12px}table tr:first-child th{background:#faf9f8}
table.kv th{width:220px;background:#faf9f8}.tw{overflow-x:auto}
.script td,.script th{font-size:12.5px}.lead{font-size:15px}.note{font-size:12.5px;color:#605e5c}
.callout{background:#eef4fb;border-left:4px solid var(--brand);border-radius:8px;padding:10px 14px;margin:10px 0}.callout>b:first-child{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.4px;color:#605e5c;margin-bottom:4px}.callout.gap{background:#fff8ec;border-color:#c27c0e}
.grid4{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:10px 0}.fact{background:#faf9f8;border:1px solid #edebe9;border-radius:10px;padding:8px 10px;font-size:13px}.fact b{display:block;font-size:11px;color:#605e5c;text-transform:uppercase;letter-spacing:.3px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}.cols3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px}
.pill{display:inline-block;font-size:11px;font-weight:700;background:#e6f4ea;color:#107c41;padding:1px 8px;border-radius:999px}.pill.amber{background:#fff6e0;color:#8a5a00}
tr.chosen td{background:#f3faf5}.iq{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:700;padding:1px 8px;border-radius:999px;background:#f3f2f1;margin:1px}.iq i{width:7px;height:7px;border-radius:50%;background:var(--c)}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:14px}.chartc{border:1px solid #edebe9;border-radius:10px;padding:10px}.chartc .sub{font-size:11.5px;color:#605e5c}
.src{font-size:12px;color:#605e5c}.fnote{font-size:12px;color:#605e5c;margin:16px 4px}
.pth{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:10px 0}
.pth-c{border-radius:16px;padding:14px 16px;border:1.5px solid #e1dfdd;background:#fff}.pth-rd{border-radius:10px;padding:8px 12px;margin:8px 0 4px;font-size:13px;line-height:1.45}.pth-rd b{display:block}.pth-rd.ready{background:#edf8f1;border:1px solid #a8dcbc}.pth-rd.enhance{background:#fff7e8;border:1px solid #f0c987}.pth-rd ul{margin:4px 0 0;padding-left:18px}.pth-c.acc{border-color:#bcd9f2;background:linear-gradient(180deg,#f1f8fe,#fff 30%)}.pth-c.al{border-color:#d9d0f8;background:linear-gradient(180deg,#f7f4ff,#fff 30%)}
.pth-h span{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;border-radius:999px;padding:2px 10px;color:#fff;background:#0F6CBD}.pth-c.al .pth-h span{background:#5B3FD0}
.pth-h b{display:block;font-size:19px;margin:6px 0 0}.pth-h em{display:block;font-style:normal;color:#605e5c;font-size:12.5px}
.pfl{list-style:none;margin:12px 0;padding:0;position:relative}.pfl:before{content:"";position:absolute;left:13px;top:6px;bottom:6px;width:2px;background:repeating-linear-gradient(180deg,#c8d6e8 0 4px,transparent 4px 8px)}
.pfl li{position:relative;display:flex;gap:12px;margin:0 0 12px}.pfl-n{flex:none;width:28px;height:28px;border-radius:50%;background:#fff;border:2px solid #0F6CBD;color:#0F6CBD;font-weight:800;display:flex;align-items:center;justify-content:center;z-index:1}.pth-c.al .pfl-n{border-color:#5B3FD0;color:#5B3FD0}
.pfl b{font-size:14px}.pfl p{margin:2px 0 0;font-size:13px;color:#323130}
.pmap{display:grid;grid-template-columns:1fr;gap:4px;margin-top:4px}.pmap span{display:block;font-size:12.5px}.pmap b{display:inline-block;min-width:86px;color:#0b5a99;font-size:12px}
.gk-pn{display:inline-flex;width:20px;height:20px;border-radius:50%;background:#FFD54A;color:#2a1b72;font-weight:800;font-size:11px;align-items:center;justify-content:center}
.top .fbbtn{border-color:#c8c6c4;color:#1b1a19;padding:6px 13px}.top .fbbtn:hover{background:#f3f2f1}.pth>.pth-c{min-width:0}.pth{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
@media (max-width:1100px){.pth,.cols,.cols3,.charts{grid-template-columns:1fr}.glance{grid-template-columns:1fr 1fr}.grid4{grid-template-columns:1fr 1fr}}
@media (max-width:820px){.lay{grid-template-columns:minmax(0,1fr);padding:14px 12px 32px;gap:16px}.lay>main{min-width:0}.toc{position:sticky;top:64px;z-index:15;max-height:none;overflow:visible}.toc-tg{display:flex;align-items:center;justify-content:space-between;width:100%;border:1px solid #c8c6c4;background:#fff;border-radius:10px;padding:9px 14px;font:600 14px "Segoe UI",Arial,sans-serif;color:#1b1a19;box-shadow:0 2px 8px rgba(0,0,0,.06);cursor:pointer}.toc .toc-l{display:none}.toc.open .toc-l{display:block;position:absolute;left:0;right:0;margin-top:6px;max-height:62vh;overflow:auto;background:#fff;border:1px solid #e1dfdd;border-radius:12px;padding:4px 8px 10px;box-shadow:0 10px 28px rgba(0,0,0,.14)}.toc.open .toc-tg span{transform:rotate(180deg)}.glance,.grid4{grid-template-columns:1fr}.cover .cv{padding:22px 18px}.ps-b{padding-left:14px;padding-right:14px}.fbp{grid-template-columns:1fr!important}}@media (max-width:560px){.top{padding:8px 12px;gap:8px}.top .mut{display:none}.top .mono{flex:none}.top b{min-width:0;font-size:13.5px;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.top .btn,.top .fbbtn{white-space:nowrap;padding:6px 10px;font-size:12.5px}.top .fbbtn svg{display:none}.top .mono:has(img){max-width:84px}.top .mono img{max-width:70px}}@media (max-width:440px){.top .fbbtn span{display:none}.top .fbbtn svg{display:block}.top .fbbtn{padding:6px 9px}}
@media print{.toc,.top{display:none}.lay{grid-template-columns:1fr}.ps>details{break-inside:avoid}}
"""


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3: sys.exit("Usage: python3 build_guide.py guide.json demo.json prep-guide.html")
    build(args[0], args[1], args[2])

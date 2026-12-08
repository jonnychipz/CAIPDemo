#!/usr/bin/env python3
"""Trusted Agents 3D Experience Builder: the seller prep guide.

One offline HTML file, internal (Microsoft Confidential), that follows the 3D experience beat by beat and carries the
account read the Trusted Agents propensity view gives: the estate over six months (Microsoft 365 Copilot seats,
Power BI users, Foundry models, Foundry services, Fabric, Databricks), the archetype and the positioning framework,
the use cases to pick from (with their evidence from Work IQ and MSX), the top Foundry opportunities with the
Trusted Agents Sales Program tagging, how to run the demo, discovery, objections, the motion and the guardrails.
It also reads the knowledge base in assets/kb (via ta3dx_guide_sections.py): the value frame of every use case (why it
matters to them, pain to outcome, why we position it, the value to prove), Commercials (Foundry Go Big and AI Flex Plan,
read for this account), Compete and positioning act by act, and the IP to bring at each step of the journey, with links.

  python scripts/ta3dx_guide.py --spec working/x3d/<slug>/spec.json --data <out>/<slug>-x3d-data.json \
      --account working/x3d/<slug>/account.json --out-dir <out> [--experience <slug>-trusted-agents-3d-experience.html]

The data JSON comes from `ta3dx_build.py <spec> --out-dir <out> --data`. Prints a JSON summary with warnings.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))

ASSETS_DIR = os.path.normpath(os.path.join(HERE, '..', 'assets'))
KB_BUNDLE_PATH = os.path.join(ASSETS_DIR, 'kb-bundle.json')
DASH = re.compile('[\u2012\u2013\u2014\u2015]')
KB_SELF_IP = 'ta-3d'
_KB_CACHE = None


def _bundle():
    global _KB_CACHE
    if _KB_CACHE is None:
        try:
            with open(KB_BUNDLE_PATH, encoding='utf-8') as f:
                _KB_CACHE = json.load(f)
        except (OSError, ValueError):
            _KB_CACHE = {}
    return _KB_CACHE


def load_kb(name):
    """Read commercials, ipLibrary, or kit from the consolidated assets/kb-bundle.json."""
    b = _bundle()
    key = {'commercials.json': 'commercials', 'ip-library.json': 'ipLibrary', 'kit.json': 'kit'}.get(name, name)
    val = b.get(key)
    return val if isinstance(val, dict) else {}


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def clean(s):
    return DASH.sub(',', str(s or '')).replace(' ,', ',')


def kitfix(s):
    """kit.json text points at the Demo Builder guide's status section (O); here the table sits in the compete section."""
    s = clean(s)
    for a_, b_ in (('Check section O', 'Check the status table below'), ('check section O', 'check the status table below'),
                   ('section O', 'the status table below')):
        s = s.replace(a_, b_)
    return s




def a(u, t):
    return f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a>' if u else esc(t)


def d_of(s):
    try:
        return datetime.date.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None


def short_date(d):
    return d.strftime('%b %d, %Y').replace(' 0', ' ') if d else ''


FIT = {'Strong': 'ok', 'Good': 'soft', 'Possible': 'soft', 'Early': 'warn', 'Later': 'warn'}

# what each platform does in a use case (Microsoft roles and their platforms as governed tools)
ROLES = [
    (r'databricks|unity catalog|genie', 'Azure Databricks', 'Stays the lakehouse under Unity Catalog; mirrored into OneLake with no data copied; Genie joins the Foundry Toolbox as a governed tool.'),
    (r'snowflake', 'Snowflake', 'Mirrored into OneLake; a Cortex agent can join the Toolbox as a governed tool. Snowflake roles do not travel with the mirror: define OneLake security.'),
    (r'salesforce', 'Salesforce', 'Joins OneLake by zero copy, with no data moved (or through Dataverse for Dynamics 365); its agents stay as governed tools behind the Toolbox.'),
    (r'sql server|azure sql|cosmos|oracle|postgres', 'Operational databases', 'Mirrored into OneLake in near real time, with no ETL to build.'),
    (r'power bi|semantic', 'Power BI semantic models', 'Already define the business: the agent answers with the report\u2019s number, as the person asking.'),
    (r'fabric|onelake|synapse', 'Microsoft Fabric', 'OneLake on top of every source; Fabric IQ gives agents the business meaning.'),
    (r'foundry', 'Microsoft Foundry', 'Builds, runs and proves the agent: hosted runtime, Entra Agent ID, Toolbox, guardrails, evaluations, optimization.'),
    (r'copilot studio|microsoft 365 copilot|\bteams\b', 'Microsoft 365 Copilot and Teams', 'Where people use the agent: published once, with its trust profile and security policy.'),
    (r'github|azure devops|\bado\b', 'GitHub and Azure DevOps', 'The factory tools stay; the agents run on one trusted runtime with their own identity.'),
    (r'fhir|health data services', 'Azure Health Data Services', 'Clinical records through FHIR, under the clinician\u2019s identity and consent rules.'),
    (r'marketplace', 'Azure Marketplace', 'The route to customers for a packaged agent; Marketplace-bought models do not draw down an AI Flex Plan.'),
    (r'\baks\b|kubernetes|container', 'Their containers', 'Their harness keeps running; Foundry hosted agents add isolation, identity and versions.'),
    (r'\baws\b|bedrock|agentcore', 'Agents on AWS', 'Stay on Amazon Bedrock AgentCore and join the Foundry Toolbox over A2A as governed tools: every request and response is checked in the toolbox.'),
    (r'google cloud|\bgcp\b|vertex|gemini', 'Agents on Google Cloud', 'Stay on Google Cloud and join the Foundry Toolbox over A2A as governed tools: every request and response is checked in the toolbox.'),
    (r'servicenow', 'ServiceNow', 'Its MCP server or API as a governed tool behind the Toolbox; registered in Agent 365.'),
    (r'\bsap\b', 'SAP', 'Its APIs or MCP server as governed tools, with the person\u2019s identity carried through where configured.'),
    (r'workday', 'Workday', 'Its APIs as governed tools behind the Toolbox; registered in Agent 365.'),
]


def platform_roles(platforms):
    txt = ' | '.join(platforms or []).lower()
    out, seen = [], set()
    for rx, name, role in ROLES:
        if re.search(rx, txt) and name not in seen:
            seen.add(name)
            out.append((name, role))
    return out


# ------------------------------------------------------------------------------------------------------------ use cases
def uc_value(u, cname, full=True):
    """The value frame of one use case. full=False leaves out the evidence-heavy parts (rendered by the caller)."""
    parts = []
    vm = u.get('valueMap') or []
    if vm:
        rows = ''.join(f'<tr><td>{esc(clean(r.get("pain")))}</td><td>{esc(clean(r.get("how")))}'
                       + (f' {chip(r.get("act"), "soft")}' if r.get('act') else '') + f'</td><td>{esc(clean(r.get("outcome")))}</td></tr>' for r in vm)
        parts.append('<table class="t vmap"><thead><tr><th>Pain today</th><th>How the trusted agent solves it</th><th>Outcome and value</th></tr></thead>'
                     f'<tbody>{rows}</tbody></table>')
    left = (f'<div class="card"><div class="k">Why we position it this way</div><p>{esc(clean(u.get("positioning")))}</p></div>' if u.get('positioning') else '')
    val = ''
    if u.get('valueHypothesis') or u.get('validate'):
        val = ('<div class="card"><div class="k">The value to prove</div>'
               + (f'<p>{esc(clean(u.get("valueHypothesis")))}</p>' if u.get('valueHypothesis') else '')
               + ('<div class="k" style="margin-top:6px">Questions that prove it</div><ol class="tight">' + ''.join(f'<li>{esc(clean(q))}</li>' for q in u.get('validate') or []) + '</ol>' if u.get('validate') else '')
               + '</div>')
    if left or val:
        parts.append(f'<div class="grid2 g2t">{left}{val}</div>')
    roles = platform_roles(u.get('platforms'))
    if roles:
        parts.append('<div class="k">How each platform plays</div><ul class="roles">' + ''.join(f'<li><b>{esc(n)}</b> {esc(r)}</li>' for n, r in roles) + '</ul>')
    if u.get('commercial'):
        parts.append(f'<p class="cfit"><b>Commercial fit:</b> {esc(clean(u.get("commercial")))} <a href="#commercials" class="mut">See Commercials</a></p>')
    return ''.join(parts)


def uc_missing(u):
    return [k for k in ('whyThem', 'valueMap', 'positioning', 'valueHypothesis') if not u.get(k)]


# ------------------------------------------------------------------------------------------------------------ commercials
def commercials_section(K, acc, ucs, cname, today):
    c = acc.get('commercials') or {}
    gb, fx = c.get('goBig') or {}, c.get('flex') or {}
    G, F = K.get('goBig') or {}, K.get('flex') or {}
    if not K:
        return '<p class="callout warn">The commercial knowledge base (assets/kb/commercials.json) is missing.</p>'
    emb = K.get('embargo') or {}
    until = d_of(emb.get('until'))
    asof = d_of(K.get('asOfISO'))
    stale = asof and (today - asof).days > int(K.get('refreshAfterDays') or 30)
    out = [f'<div class="cmhead"><div><div class="k">The play</div><p class="quote">{esc(K.get("headline"))}</p><p>{esc(clean(K.get("oneLine")))}</p></div>'
           f'<div class="cmnote">{esc(K.get("internal"))}<br><span class="mut">Guidance as of {esc(K.get("asOf"))}.</span></div></div>']
    if until and today < until:
        out.append(f'<div class="callout warn"><b>Embargo.</b> {esc(emb.get("before"))}</div>')
    elif until:
        out.append(f'<div class="callout ok">{esc(emb.get("after"))}</div>')
    if stale:
        out.append(f'<div class="callout warn"><b>Check for newer guidance.</b> This guidance is more than {K.get("refreshAfterDays")} days old: search your mail and Teams for Go Big and AI Flex Plan updates and confirm current terms in EmpGuide.</div>')
    for upd in acc.get('commercialUpdates') or []:
        out.append(f'<div class="callout"><b>Newer guidance ({esc(upd.get("date"))}, {esc(upd.get("source"))}):</b> {esc(clean(upd.get("text")))}</div>')

    # the account read
    lv = {l['k']: l for l in G.get('levers') or []}
    gb_lev = ''.join(f'<li>{esc(lv[k]["t"])} <b>({esc(lv[k]["v"])})</b></li>' for k in gb.get('levers') or [] if k in lv)
    wl = ''.join(f'<tr><td><b>{esc(w["t"])}</b></td><td>{esc(clean(w["d"]))}</td><td class="mut">{esc(w.get("bucket"))}</td></tr>' for w in fx.get('workloads') or [])
    conf = ''.join(f'<li><b>{esc(w["t"])}:</b> {esc(clean(w["d"]))}</li>' for w in fx.get('confirm') or [])
    out.append('<h3>This account\u2019s read</h3><div class="grid2">'
               f'<div class="card"><div class="k">Foundry Go Big: win the workload</div><p class="big">{chip(gb.get("fit") or "n/a", FIT.get(gb.get("fit"), "soft"))} fit</p>'
               '<ul class="tight">' + ''.join(f'<li>{esc(clean(w))}</li>' for w in gb.get('why') or []) + '</ul>'
               + (f'<div class="k" style="margin-top:8px">Lead with, in this order</div><ol class="tight">{gb_lev}</ol>' if gb_lev else '') + '</div>'
               f'<div class="card"><div class="k">AI Flex Plan: win the commitment</div><p class="big">{chip(fx.get("fit") or "n/a", FIT.get(fx.get("fit"), "soft"))} fit</p>'
               '<ul class="tight">' + ''.join(f'<li>{esc(clean(w))}</li>' for w in fx.get('why') or []) + '</ul>'
               + (f'<table class="t"><thead><tr><th>AI workload</th><th>Their read</th><th>Retires quota in</th></tr></thead><tbody>{wl}</tbody></table>' if wl else '')
               + (f'<div class="k" style="margin-top:8px">Also eligible: confirm</div><ul class="tight">{conf}</ul>' if conf else '') + '</div></div>')

    # commerce path
    pk = fx.get('path') or 'unknown'
    hl = {'renewal': {'renewal'}, 'macc': {'mcae', 'midterm'}, 'unknown': set()}.get(pk, set())
    paths = ''.join(f'<div class="pth{" on" if p["k"] in hl else ""}"><div class="pt">{esc(p["t"])}' + (' ' + chip('This account', 'ok') if p['k'] in hl else '') + f'</div>'
                    f'<div class="mut">{esc(p.get("say"))}</div><p>{esc(clean(p["d"]))}</p></div>' for p in F.get('paths') or [])
    qtext = '\n'.join(f'{i}. {q}' for i, q in enumerate(fx.get('questions') or [], 1))
    pnote = {'renewal': 'A MACC renewal is open in MSX: confirm MCA-E support with the AE and CE, then plan AI Flex Plan into the renewal.',
             'macc': 'A MACC opportunity is open: confirm whether it sits on MCA-E (add the plan) or EA mid-term (P3 until renewal).',
             'unknown': 'No MACC opportunity in MSX: ask the AE where the MACC sits, or whether this would be the first commitment.'}.get(pk, '')
    out.append(f'<h3>Commerce path</h3><p>{esc(pnote)}</p><div class="paths">{paths}</div>'
               f'<div class="k">Ask the AE and CE</div><ol class="tight">' + ''.join(f'<li>{esc(q)}</li>' for q in fx.get('questions') or []) + '</ol>'
               f'<div class="copybox"><pre id="cmq" hidden>{esc(qtext)}</pre><button class="cp" data-copy="cmq">Copy the questions</button></div>')

    # the play, personalized: one customer, both programs, one journey
    chosen = next((u for u in ucs if u.get('chosen')), ucs[0] if ucs else {})
    alts = [u for u in ucs if u is not chosen]
    ag = chosen.get('agent') or 'the first agent'
    wnames = [w['t'] for w in fx.get('workloads') or []]
    cust = {
        'Land': f'GPT-6 on Microsoft Foundry for the {clean(chosen.get("name") or "first use case")}: a net-new workload',
        'Build': f'{ag} in production, with its own identity, guardrails and release gate',
        'Scale': ((f'{gb["ptu"][0]} moves to PTU; ' if gb.get('ptu') else 'Steady volume moves to PTU; ') + ('GitHub Copilot and ' if 'GitHub Copilot' in wnames else '') + 'Copilot usage join the baseline'),
        'Commit': 'One AI Flex Plan' + (' at the MACC renewal' if pk == 'renewal' else ' inside the MACC') + ' across ' + (', '.join(wnames + ['Copilot Credits']) if wnames else 'their AI workloads'),
        'Grow': ('Next: ' + '; '.join(clean(u.get('agent') or u.get('name')) for u in alts[:3])) if alts else 'Repeat the play for the next workload',
    }
    J = K.get('journey') or []
    head = ''.join(f'<th>{i + 1} · {esc(j["k"])}</th>' for i, j in enumerate(J))
    out.append(f'<h3>One customer, both programs, one journey: the play for {esc(cname)}</h3>'
               f'<table class="t jy"><thead><tr><th></th>{head}</tr></thead><tbody>'
               f'<tr><td class="rl">{esc(cname)}</td>' + ''.join(f'<td><b>{esc(clean(cust.get(j["k"], "")))}</b></td>' for j in J) + '</tr>'
               '<tr><td class="rl">Go Big lever</td>' + ''.join(f'<td>{esc(j["goBig"])}</td>' for j in J) + '</tr>'
               '<tr><td class="rl">AI Flex Plan</td>' + ''.join(f'<td>{esc(j["flex"])}</td>' for j in J) + '</tr></tbody></table>'
               '<p class="note">Illustrative journey built from their use cases and pipeline; not a commitment amount or a customer result.</p>')

    # Go Big detail
    def left(l):
        e = d_of(l.get('ends'))
        if not e:
            return ''
        n = (e - today).days
        return chip(f'{n} days left', 'warn' if n < 60 else 'soft') if n >= 0 else chip('Ended: check EmpGuide', 'warn')
    recset = set(gb.get('levers') or [])
    tiles = ''.join(f'<div class="lever{" on" if l["k"] in recset else ""}"><div class="lvv">{esc(l["v"])}</div><div class="lvt">{esc(l["t"])}</div>'
                    f'<p>{esc(clean(l["d"]))}</p><div class="lvf">' + (a(l.get('u'), l.get('ref')) if l.get('ref') else '') + ' ' + left(l)
                    + (' ' + chip('Lead with', 'ok') if l['k'] in recset else '') + '</div></div>' for l in G.get('levers') or [])
    seq = ''.join(f'<div class="sq"><span>{i}</span><b>{esc(s["t"])}</b><p>{esc(clean(s["d"]))}</p></div>' for i, s in enumerate(G.get('sequence') or [], 1))
    rules_hit = set(c.get('rules') or [])
    LIKELY = {'paygo': 'Likely: check the PAYGO and PTU split'}
    mr = ''.join(f'<tr class="{"hit" if r["k"] in rules_hit else ""}"><td>{esc(r["if"])}</td><td>{esc(r["lead"])}</td><td>{chip(r["p"], "soft")}'
                 + (' ' + chip(LIKELY.get(r['k'], 'This account'), 'ok') if r['k'] in rules_hit else '') + '</td></tr>'
                 for r in K.get('motionRules') or [])
    out.append(f'<h3>Read the account, pick the motion</h3><table class="t"><thead><tr><th>If the account</th><th>Lead with</th><th>Program</th></tr></thead><tbody>{mr}</tbody></table>'
               f'<h3>Foundry Go Big: win the workload</h3><p>{esc(clean(G.get("what")))}</p><p class="say">{esc(clean(G.get("position")))}</p>'
               f'<div class="levers">{tiles}</div>'
               '<div class="grid2"><div class="card"><div class="k">Rules of the road</div><ul class="tight">' + ''.join(f'<li>{esc(r)}</li>' for r in G.get('rules') or []) + '</ul></div>'
               '<div class="card"><div class="k">Why GPT-6 on Microsoft Foundry</div><ul class="tight">' + ''.join(f'<li>{esc(r)}</li>' for r in G.get('whyFoundry') or []) + '</ul></div></div>'
               f'<div class="k">The deal-making sequence: credits first, empowerment only as needed</div><div class="seq">{seq}</div>'
               + (f'<div class="callout"><b>Compete pressure.</b> {esc(clean(G.get("compete")))}' + (f' <span class="mut">Heard in this account: {esc(", ".join(c.get("compete") or []))}.</span>' if c.get('compete') else '') + '</div>')
               + '<div class="grid2"><div class="card"><div class="k">Proactive proposal mail</div><ul class="tight">' + ''.join(f'<li><b>{esc(m["t"])}:</b> {esc(m["d"])}</li>' for m in G.get('mails') or []) + '</ul></div>'
               f'<div class="card"><div class="k">Capacity and MSX</div><p>{esc(G.get("capacity"))}</p><p>{esc(G.get("msx"))}</p></div></div>')

    # AI Flex Plan detail
    how = ''.join(f'<div class="sq"><span>{i}</span><b>{esc(s["t"])}</b><p>{esc(clean(s["d"]))}</p></div>' for i, s in enumerate(F.get('how') or [], 1))
    veh = ''.join(f'<tr class="{"hit" if v["v"] == "AI Flex Plan" else ""}"><td><b>{esc(v["v"])}</b></td><td>{esc(v["how"])}</td><td>{esc(v["scope"])}</td><td>{esc(v["unused"])}</td><td>{esc(v["disc"])}</td><td>{esc(v["when"])}</td></tr>'
                  for v in F.get('vehicles') or [])
    L = F.get('levers') or {}
    disc_hl = {'renewal': 'New or renewing MACC', 'macc': 'Mid-term MACC', 'unknown': ''}.get(pk, '')
    disc = ''.join(f'<li class="{"hit" if d["t"] == disc_hl else ""}"><b>{esc(d["t"])}:</b> {esc(clean(d["d"]))}' + (' ' + chip('This account', 'ok') if d['t'] == disc_hl else '') + '</li>' for d in L.get('discounting') or [])
    offers = ''.join(f'<li><b>{esc(d["t"])}:</b> {esc(clean(d["d"]))}</li>' for d in L.get('offers') or [])
    out.append(f'<h3>AI Flex Plan: win the commitment</h3><p>{esc(clean(F.get("what")))}</p>'
               '<div class="grid2"><div class="card"><div class="k">What draws it down</div><ul class="tight">' + ''.join(f'<li>{esc(s)}</li>' for s in F.get('scope') or []) + '</ul>'
               f'<p class="mut">{esc(F.get("notInScope"))}</p></div>'
               f'<div class="card"><div class="k">Position it</div><p class="say">{esc(clean(F.get("position")))}</p>'
               '<div class="k">When to lead with it</div><ul class="tight">' + ''.join(f'<li>{esc(s)}</li>' for s in F.get('whenLead') or []) + '</ul>'
               '<div class="k">Not yet</div><ul class="tight">' + ''.join(f'<li>{esc(s)}</li>' for s in F.get('notYet') or []) + '</ul></div></div>'
               f'<div class="k">How it works</div><div class="seq">{how}</div>'
               f'<div class="k">Where it fits</div><table class="t veh"><thead><tr><th>Vehicle</th><th>How it works</th><th>Scope</th><th>Unused value</th><th>Discount levers</th><th>Use it when</th></tr></thead><tbody>{veh}</tbody></table>'
               '<p class="mut">When several coexist, usage draws down in this order: ' + ' \u2192 '.join(esc(x) for x in F.get('drawdown') or []) + '.</p>'
               '<div class="grid2"><div class="card"><div class="k">Deal levers, 1: discounting by MACC status</div><ul class="tight">' + disc + '</ul></div>'
               '<div class="card"><div class="k">Deal levers, 2: offers by solution area</div><ul class="tight">' + offers + '</ul></div></div>'
               '<div class="grid2"><div class="card"><div class="k">From Jan 1, 2027</div><ul class="tight">' + ''.join(f'<li>{esc(x)}</li>' for x in F.get('jan1') or []) + '</ul></div>'
               '<div class="card"><div class="k">Size the commitment</div><ol class="tight">' + ''.join(f'<li>{esc(x)}</li>' for x in F.get('sizing') or []) + '</ol></div></div>'
               '<div class="callout"><b>From the field landing call.</b><ul class="tight">' + ''.join(f'<li>{esc(clean(x))}</li>' for x in F.get('landingCall') or []) + '</ul></div>')

    # how they stack, say and avoid, objections, roles
    comb = ''.join(f'<div class="sq"><span>{i}</span><b>{esc(s["t"])}</b><p>{esc(clean(s["d"]))}</p></div>' for i, s in enumerate(K.get('combine') or [], 1))
    obj = ''.join(f'<tr><td>\u201c{esc(o["hear"])}\u201d</td><td>{esc(clean(o["say"]))}</td></tr>' for o in F.get('objections') or [])
    roles = ''.join(f'<div class="role"><b>{esc(r["r"])}</b><p>{esc(r["d"])}</p></div>' for r in K.get('roles') or [])
    out.append(f'<h3>How the two programs stack in one deal</h3><div class="seq">{comb}</div>'
               '<div class="grid2"><div class="card"><div class="k">Say this</div><ul class="tight">' + ''.join(f'<li>{esc(x)}</li>' for x in F.get('say') or []) + '</ul></div>'
               '<div class="card"><div class="k">Avoid this</div><ul class="tight">' + ''.join(f'<li>{esc(x)}</li>' for x in F.get('avoid') or []) + '</ul></div></div>'
               f'<table class="t"><thead><tr><th>You\u2019ll hear</th><th>Say</th></tr></thead><tbody>{obj}</tbody></table>'
               f'<h3>Who does what</h3><div class="roles2">{roles}</div>'
               f'<p class="mut">{esc(clean(K.get("finops")))}</p>')

    # use case commercial fit
    ucf = ''.join(f'<li><b>{esc(clean(u.get("name")))}:</b> {esc(clean(u.get("commercial")))}</li>' for u in ucs if u.get('commercial'))
    if ucf:
        out.append(f'<h3>Commercial fit, use case by use case</h3><ul class="tight">{ucf}</ul>')
    conv = ''.join(f'<li><b>{esc(x["t"])}:</b> {esc(x["d"])}</li>' for x in K.get('conversations') or [])
    if conv:
        out.append(f'<details><summary>AI Flex Plan in the FY27 Conversations</summary><ul class="tight">{conv}</ul></details>')

    # dates
    items, nxt = [], False
    for dt in K.get('dates') or []:
        d = d_of(dt['d'])
        cls = 'past' if d and d < today else ('next' if not nxt else 'fut')
        if cls == 'next':
            nxt = True
        items.append(f'<div class="tli {cls}"><div class="tld">{esc(short_date(d))}</div><div>{esc(dt["t"])}</div></div>')
    out.append(f'<h3>Dates that set the pace</h3><div class="tline">{"".join(items)}</div>')

    # other levers and links
    oth = ''.join(f'<li><b>{esc(l["t"])}:</b> {esc(clean(l["d"]))}</li>' for l in ((acc.get('positioning') or {}).get('levers') or []))
    if oth:
        out.append(f'<h3>Other levers to check</h3><ul class="tight">{oth}</ul>')
    links = ''.join(f'<tr><td>{a(l["u"], l["t"])}</td><td class="mut">{esc(l.get("use"))}</td></tr>' for l in K.get('links') or [])
    srcs = '; '.join(esc(s['t']) for s in K.get('sources') or [])
    out.append(f'<details><summary>Links: Seismic, aka.ms, EmpGuide and dashboards ({len(K.get("links") or [])})</summary><table class="t"><tbody>{links}</tbody></table></details>'
               f'<p class="note">{esc(K.get("contact"))} Sources: {srcs}. Verify every term in EmpGuide and with your CE before you quote it.</p>')
    return ''.join(out)


def commercial_glance(acc, K):
    c = acc.get('commercials') or {}
    gb, fx = c.get('goBig') or {}, c.get('flex') or {}
    if not c:
        return ''
    lv = {l['k']: l for l in (K.get('goBig') or {}).get('levers') or []}
    first = [lv[k]['t'] for k in (gb.get('levers') or [])[:2] if k in lv]
    path = {'renewal': 'at the MACC renewal', 'macc': 'inside the MACC (confirm MCA-E)', 'unknown': '(confirm the commerce path)'}.get(fx.get('path'), '')
    return (f'<p>{chip("Go Big: " + (gb.get("fit") or "n/a"), FIT.get(gb.get("fit"), "soft"))} {chip("AI Flex Plan: " + (fx.get("fit") or "n/a"), FIT.get(fx.get("fit"), "soft"))}</p>'
            f'<p>Lead with {esc(" and ".join(first) or "the model moment")}; then one AI Flex Plan {esc(path)}. <a href="#commercials">The play</a></p>')


# ------------------------------------------------------------------------------------------------------------ IP
def ip_index(IPL):
    return {i['key']: i for i in IPL.get('ips') or []}


def ip_beat_links(IPL, recs):
    idx = ip_index(IPL)
    out = {}
    for r in recs or []:
        ip = idx.get(r['key'])
        if not ip:
            continue
        for b in ip.get('beats') or []:
            out.setdefault(b, []).append(ip)
            if b == 'a4-guards':   # the Act 4 Toolbox beat (guard every call) shows the same guards at work
                out.setdefault('a4-frontdoor', []).append(ip)
    return out


def ip_glance(IPL, recs):
    idx = ip_index(IPL)
    core = {'ta-kit', 'ta-3d', 'ta-demo'}
    picks = [idx[r['key']] for r in recs or [] if r['key'] in idx and r['key'] not in core][:5]
    return ' · '.join(f'<a href="#ip-{esc(ip["key"])}">{esc(ip["name"])}</a>' for ip in picks)


def ip_section(IPL, recs, cname, bmap):
    if not IPL:
        return '<p class="callout warn">The IP library (assets/kb/ip-library.json) is missing.</p>'
    idx = ip_index(IPL)
    stages = IPL.get('stages') or []
    sname = {s['n']: s['mcem'] for s in stages}
    rk = [r['key'] for r in recs or [] if r['key'] in idx]
    why = {r['key']: r.get('why') or [] for r in recs or []}

    def card(ip, rec):
        links = ' · '.join(a(l['u'], l['t']) for l in ip.get('links') or []) or f'<span class="mut">{esc(ip.get("note") or "No public link yet: ask the owner.")}</span>'
        beats = [clean(bmap[b]['title']).rstrip('.') for b in ip.get('beats') or [] if b in bmap]
        st = ip.get('stages') or []
        where = 'Stage ' + (f'{st[0]} ({sname.get(st[0], "")})' if len(st) == 1 else f'{st[0]} to {st[-1]} ({sname.get(st[0], "")} to {sname.get(st[-1], "")})')
        status = ip.get('status') or ''
        return (f'<div class="ip{" rec" if rec else ""}" id="ip-{esc(ip["key"])}"><div class="iph"><b>{esc(ip["name"])}</b>{chip(ip.get("kind"), "soft")}'
                + chip(status, 'ok' if status.startswith('Available') else 'warn') + '</div>'
                f'<div class="mut">{esc(ip.get("owner"))} · {esc(ip.get("region"))}</div>'
                + (f'<p class="w4"><b>Why for {esc(cname)}:</b> {esc(clean("; ".join(why.get(ip["key"]) or [])))}</p>' if rec and why.get(ip['key']) else '')
                + f'<p><b>What it is:</b> {esc(clean(ip.get("what")))}</p><p><b>Why it\u2019s valuable:</b> {esc(clean(ip.get("value")))}</p>'
                f'<p><b>How to use it:</b> {esc(clean(ip.get("how")))}</p>'
                f'<p><b>Where in the journey:</b> {esc(where)}' + (f'. In the experience: {esc("; ".join(beats[:3]))}' if beats else '') + '</p>'
                f'<div class="iplinks">{links}</div></div>')

    strip = '<div class="jstrip">' + ''.join(
        f'<div class="js"><div class="jsh"><span>Stage {s["n"]}</span><b>{esc(s["mcem"])}</b><i>{esc(s["motion"])}</i></div>'
        + ''.join(f'<a class="ipc" href="#ip-{esc(k)}">{esc(idx[k]["name"])}</a>' for k in rk if s['n'] in (idx[k].get('stages') or []))
        + f'<div class="jsx">Exit: {esc(s["exit"])}</div></div>' for s in stages) + '</div>'
    rec_cards = ''.join(card(idx[k], True) for k in rk)
    rest = [ip for ip in IPL.get('ips') or [] if ip['key'] not in rk and ip['key'] != KB_SELF_IP]
    rest_cards = ''.join(card(ip, False) for ip in sorted(rest, key=lambda i: (min(i.get('stages') or [9]), i['name'])))
    lib = ' · '.join(a(l['u'], l['t']) for l in IPL.get('library') or [])
    return ('<p>Bring the right IP at the right step. The IP picked for this account comes first, placed on the customer journey (MCEM stages); every card says what it is, '
            'why it\u2019s valuable, how to use it, where it fits, and links to the overview, the repository or the demo.</p>'
            + strip + f'<h3>Picked for {esc(cname)}</h3><div class="ips">{rec_cards}</div>'
            + f'<details><summary>The rest of the library ({len(rest)})</summary><div class="ips">{rest_cards}</div></details>'
            + f'<p class="note">{esc(IPL.get("note"))} The full library: {lib}. Links open to people at Microsoft; some need a Microsoft sign-in.</p>')


# ------------------------------------------------------------------------------------------------------------ compete
def load_runtime_table():
    """The canonical hosting table from assets/kb-bundle.json."""
    rt = _bundle().get('runtimeTable')
    return rt if isinstance(rt, dict) else {}


RTV = {'y': ('\u2713', 'ok'), 'p': ('\u25d0', 'part'), 'n': ('\u25cb', 'no')}


def num_word(n):
    return ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'][n] if 0 <= n <= 10 else str(n)


def where_it_runs_section(RT, beat, agent_short):
    """Where it runs: the hosting table, the talk track, the status note and the sources. Internal; statuses allowed here."""
    if not RT or not RT.get('columns'):
        return '<p class="mut">The hosting table (assets/runtime_table.json) is missing from this copy of the skill.</p>'
    cols, rows, scores = RT['columns'], RT.get('rows') or [], RT.get('scores') or []
    groups = []
    for c in cols:
        if groups and groups[-1][0] == c['group']:
            groups[-1][1] += 1
        else:
            groups.append([c['group'], 1])
    hl = lambda c: ' class="hl"' if c['group'] == 'Foundry hosted agents' else ''
    thead = ('<tr><th rowspan="2"></th>' + ''.join(f'<th colspan="{n}" class="grp{" hl" if g == "Foundry hosted agents" else ""}">{esc(g)}</th>' for g, n in groups) + '</tr>'
             + '<tr>' + ''.join(f'<th{hl(c)} title="{esc(c["name"])}">{esc(c["short"])}' + (f'<div>{chip(c["status"], "ok" if c["status"] == "GA" else "warn")}</div>' if c.get('status') else '')
                                + '</th>' for c in cols) + '</tr>')
    body = ''
    for r in rows:
        body += f'<tr><td><b>{esc(r["label"])}</b></td>' + ''.join(
            f'<td{hl(c)}><span class="rv {RTV.get(x["v"], RTV["n"])[1]}">{RTV.get(x["v"], RTV["n"])[0]}</span> {esc(x.get("t") or "")}</td>' for c, x in zip(cols, r['cells'])) + '</tr>'
    body += '<tr class="sc"><td></td>' + ''.join(f'<td{hl(c)}><b>{esc(x.get("score_text"))}</b></td>' for c, x in zip(cols, scores)) + '</tr>'
    legend = ' '.join(f'<span class="rv {RTV.get(l["v"], RTV["n"])[1]}">{RTV.get(l["v"], RTV["n"])[0]}</span> {esc(l["t"])}' for l in RT.get('legend') or [])
    when = ''.join(f'<li><b>{esc(c["name"])}</b>' + (f' {chip(c["status"], "ok" if c["status"] == "GA" else "warn")}' if c.get('status') else '') + f': {esc(c.get("when") or "")}</li>' for c in cols)
    talk = clean(((beat or {}).get('talk') or {}).get('full') or '')
    srcs = ''.join(f'<li>{a(x.get("u"), x.get("t"))}</li>' for x in RT.get('sources') or [])
    return (f'<p class="lead2"><b>{esc(RT.get("title") or "Where it runs decides what you build yourself.")}</b> {esc(RT.get("takeaway") or "")}</p>'
            f'<p class="mut">The same table, word for word, as the a1-runtime screen in the experience and the decks (assets/runtime_table.json): '
            f'{num_word(len(cols))} ways to run the agent against {num_word(len(rows))} checks. '
            'Deck slide titles to echo: \u201cBuild it once. Run it where the job needs it.\u201d and \u201cWhere it runs decides what you build yourself.\u201d</p>'
            f'<div class="tw"><table class="t rtt"><thead>{thead}</thead><tbody>{body}</tbody></table></div><p class="mut">{legend}</p>'
            f'<div class="grid2"><div class="card"><div class="k">When each one fits</div><ul class="tight">{when}</ul></div>'
            f'<div class="card"><div class="k">Talk track (beat a1-runtime)</div><p class="say">{esc(talk)}</p></div></div>'
            f'<div class="card warnc"><div class="k">Status (internal: never say it in the room)</div><p>{esc(clean(RT.get("status") or ""))}</p></div>'
            f'<details open><summary>Sources</summary><ul class="tight">{srcs}</ul></details>')


def gateway_section(KIT, beats=None):
    """The gateway: Azure AI Gateway. Where it shows in the experience, the statuses, the lines, the cautions, what not
    to say, how to make it the only path, and the objections. Internal; statuses and other vendors' names are allowed here."""
    G = KIT.get('gateway') or {}
    if not G:
        return '<p class="mut">The Azure AI Gateway pack (assets/kb/kit.json, gateway) is missing from this copy of the skill.</p>'
    num = {b['id']: (i, b) for i, b in enumerate(beats or [], 1)}

    def where(bid):
        if bid in num:
            i, b = num[bid]
            return f'<a href="#beat-{esc(bid)}">Beat {i} · {esc(clean(b.get("title")))}</a>'
        return f'<span class="mut">{esc(bid)} (not in this story)</span>'
    shows = ''.join(f'<li>{where(x["beat"])}: {esc(kitfix(x.get("what")))}</li>' for x in G.get('shows') or [])
    lines = ''.join(f'<tr><td><b>{esc(x["who"])}</b></td><td class="say">{esc(kitfix(x["say"]))}</td></tr>' for x in G.get('lines') or [])
    rows = [r for r in KIT.get('status') or [] if r.get('area') == 'Gateway']
    st = ''.join(f'<tr><td>{esc(kitfix(r.get("capability")))}</td><td>{chip(r.get("status"), "ok" if r.get("status") == "GA" else "warn")}</td>'
                 f'<td class="mut">{esc(kitfix(r.get("note")))}</td><td>{a(r.get("url"), "Source")}</td></tr>' for r in rows)
    li = lambda xs: ''.join(f'<li>{esc(kitfix(x))}</li>' for x in xs or [])
    obj = ''.join(f'<tr><td>\u201c{esc(kitfix(o["hear"]))}\u201d</td><td>{esc(kitfix(o["say"]))}</td></tr>' for o in G.get('objections') or [])
    srcs = ''.join(f'<li>{a(x.get("u"), x.get("t"))}</li>' for x in G.get('sources') or [])
    return (f'<div class="card gwline"><div class="k">The line</div><p class="say">{esc(kitfix(G.get("line")))}</p><p>{esc(kitfix(G.get("role")))}</p></div>'
            f'<div class="grid2"><div class="card"><div class="k">Where it shows in the experience</div><ul class="tight gwshows">{shows}</ul></div>'
            f'<div class="card"><div class="k">When to bring it in</div><p>{esc(kitfix(G.get("when")))}</p><p><b>Toolbox, gateway and Agent 365:</b> {esc(kitfix(G.get("three")))}</p>'
            f'<p class="mut"><b>Internal line:</b> {esc(kitfix(G.get("internal")))}</p></div></div>'
            f'<h3>The lines, by audience</h3><table class="t gwlines"><tbody>{lines}</tbody></table>'
            f'<h3>What is GA and what is preview</h3><p class="mut">Internal: never say a status in the room. The experience shows Azure AI Gateway as GA, and auto model selection, '
            f'tool threat protection, Private Link and VNet, agent hooks and the Agent 365 tool policy connection as preview pills. Statuses as of {esc(G.get("asOf"))}.</p>'
            f'<table class="t gwst"><thead><tr><th>Capability</th><th>Status</th><th>Note</th><th>Source</th></tr></thead><tbody>{st}</tbody></table>'
            f'<div class="grid2"><div class="card warnc"><div class="k">Five cautions to carry everywhere</div><ol class="tight gwcaut">{li(G.get("cautions"))}</ol></div>'
            f'<div class="card warnc"><div class="k">What not to say</div><ul class="tight gwnot">{li(G.get("notSay"))}</ul></div></div>'
            f'<div class="grid2"><div class="card"><div class="k">Make it the only path</div><ul class="tight">{li(G.get("onlyPath"))}</ul></div>'
            f'<div class="card"><div class="k">Discovery questions</div><ol class="tight">{li(G.get("questions"))}</ol></div></div>'
            f'<h3>Objections to expect</h3><p class="mut">Internal only: other vendors are named here, never on the customer\u2019s screens.</p>'
            f'<table class="t gwobj"><thead><tr><th>You\u2019ll hear</th><th>Say</th></tr></thead><tbody>{obj}</tbody></table>'
            f'<p class="mut"><b>Watch:</b> {esc(kitfix(G.get("watch")))}</p>'
            f'<details open><summary>Sources</summary><ul class="tight">{srcs}</ul></details>')


def latest_by_beat(KIT):
    """The statuses announced in November 2026 that touch each beat: {beat id: [row, ...]}."""
    out = {}
    for r in (KIT.get('nov2026') or {}).get('rows') or []:
        for bid in r.get('beats') or []:
            out.setdefault(bid, []).append(r)
    return out


def latest_chip(r):
    return chip(r.get('status'), 'ok' if r.get('status') == 'GA' else 'warn')


def latest_block(KIT, beats=None):
    """What Microsoft announced in November 2026 for this story: status, where it shows, what to say. Internal only."""
    ig = KIT.get('nov2026') or {}
    rows = ig.get('rows') or []
    if not rows:
        return ''
    num = {b['id']: (i, b) for i, b in enumerate(beats or [], 1)}

    def where(r):
        out = []
        for bid in r.get('beats') or []:
            if bid in num:
                i, b = num[bid]
                out.append(f'<a href="#beat-{esc(bid)}">Beat {i} · {esc(clean(b.get("title")))}</a>')
        return '<br>'.join(out) or '<span class="mut">Guide only</span>'
    trs = ''.join(f'<tr><td><b>{esc(kitfix(r.get("capability")))}</b></td><td>{latest_chip(r)}' + (f'<div class="mut">{esc(kitfix(r.get("detail")))}</div>' if r.get('detail') else '')
                  + f'</td><td>{where(r)}</td><td>{esc(kitfix(r.get("say")))}</td></tr>' for r in rows)
    lead = ', '.join(esc(kitfix(x)) for x in (ig.get('event'), ig.get('dates')) if x)
    return (f'<h3 id="nov2026">{esc(ig.get("title") or "Announced in November 2026")}: what changed for this story</h3>'
            f'<p class="mut">{lead + ". " if lead else ""}{esc(kitfix(ig.get("note")))} Statuses as of {esc(ig.get("asOf"))}.</p>'
            f'<table class="t ign"><thead><tr><th>Capability</th><th>Status</th><th>Where it shows</th><th>What to say</th></tr></thead><tbody>{trs}</tbody></table>'
            + (f'<p class="mut">{esc(kitfix(ig.get("unlisted")))}</p>' if ig.get('unlisted') else ''))


def compete_section(KIT, pos, acc, cname, beats=None):
    P = KIT.get('positioning') or {}
    if not P:
        return '<p class="callout warn">The positioning pack (assets/kb/kit.json) is missing.</p>'
    lead = {x['n'] for x in pos.get('acts') or [] if x.get('emph') == 'Lead'}
    names = {x['n']: x['name'] for x in pos.get('acts') or []}
    plat = {p['key']: p for p in KIT.get('agentPlatforms') or []}
    out = ['<div class="grid3">'
           f'<div class="card"><div class="k">The rule</div><p>{esc(kitfix(P.get("rule")))}</p></div>'
           f'<div class="card"><div class="k">The boundary</div><p>{esc(kitfix(P.get("boundary")))}</p></div>'
           f'<div class="card"><div class="k">Foundry and Agent 365</div><p>{esc(kitfix(P.get("split")))}</p></div></div>']
    rows = ''
    for d in acc.get('platforms') or []:
        p = plat.get(d['key'])
        if not p:
            continue
        rows += (f'<tr><td><b>{esc(p["name"])}</b><div class="mut">{esc(p.get("vendor"))}</div></td><td>{esc(kitfix(p.get("plain")))}</td>'
                 f'<td>{esc(kitfix(p.get("governedAs")))}</td><td class="mut">{esc("; ".join(d.get("evidence") or []))}</td></tr>')
    if rows:
        out.append(f'<h3>Their agent platforms, as governed tools</h3><p class="mut">Found in their usage, opportunities, use cases and your discussions. Keep every platform; govern every agent once.</p>'
                   f'<table class="t"><thead><tr><th>Platform</th><th>What it is</th><th>How it joins the trusted agent</th><th>Evidence</th></tr></thead><tbody>{rows}</tbody></table>')
    acts = ''
    for x in P.get('acts') or []:
        n = x.get('act')
        acts += (f'<tr class="{"hit" if n in lead else ""}"><td><b>Act {n}</b><div class="mut">{esc(names.get(n, ""))}</div>' + (chip('Lead', 'lead') if n in lead else '') + '</td>'
                 f'<td>{esc(kitfix(x.get("theySay")))}</td><td>{esc(kitfix(x.get("boundary")))}</td><td>{esc(kitfix(x.get("win")))}</td><td>{esc(kitfix(x.get("prove")))}</td><td class="mut">{esc(kitfix(x.get("watch")))}</td></tr>')
    out.append('<h3>Act by act: where their boundary ends and how we win</h3>'
               f'<table class="t cmp"><thead><tr><th>Act</th><th>They\u2019ll say</th><th>Where their boundary ends</th><th>How we win</th><th>Prove it</th><th>Watch</th></tr></thead><tbody>{acts}</tbody></table>')
    tops = [t for t in P.get('topics') or [] if t.get('act') in lead] or (P.get('topics') or [])[:3]
    if tops:
        out.append('<h3>Have these ready (their lead acts)</h3><div class="ips">' + ''.join(
            f'<div class="ip"><div class="iph"><b>{esc(kitfix(t["title"]))}</b>{chip("Act " + str(t.get("act")), "soft")}</div><p class="say">{esc(kitfix(t.get("line")))}</p>'
            f'<p><b>Say:</b> {esc(kitfix(t.get("say")))}</p><p><b>Win:</b> {esc(kitfix(t.get("win")))}</p><p><b>Prove:</b> {esc(kitfix(t.get("prove")))}</p>'
            f'<p class="mut"><b>Watch:</b> {esc(kitfix(t.get("watch")))}</p></div>' for t in tops) + '</div>')
    out.append(latest_block(KIT, beats))
    st = KIT.get('status') or []
    if st:
        order = sorted(st, key=lambda r: (0 if set(r.get('acts') or []) & lead else 1, (r.get('acts') or [9])[0], r.get('area') or ''))
        srows = ''.join(f'<tr><td>{esc(r.get("area"))}</td><td>{esc(r.get("capability"))}</td><td>{chip(r.get("status"), "ok" if r.get("status") == "GA" else "warn")}</td>'
                        f'<td class="mut">{esc(r.get("asOf"))}</td><td>{a(r.get("url"), r.get("source") or "Source")}</td></tr>' for r in order)
        out.append(f'<details><summary>What is GA and what is preview ({len(st)} capabilities, checked as of {esc(KIT.get("statusAsOf"))})</summary>'
                   f'<p class="mut">{esc(kitfix(KIT.get("statusNote")))}</p><table class="t"><thead><tr><th>Area</th><th>Capability</th><th>Status</th><th>As of</th><th>Source</th></tr></thead><tbody>{srows}</tbody></table></details>')
    learn = KIT.get('learn') or []
    if learn:
        out.append('<details><summary>Learn more (Microsoft Learn)</summary><ul class="tight">' + ''.join(f'<li>{esc(l.get("topic"))}: {a(l.get("url"), l.get("title"))}</li>' for l in learn) + '</ul></details>')
    out.append(f'<p class="note">Internal. From the Trusted Agents kit as of {esc(KIT.get("kitAsOf"))}. Never name a competitor in front of the customer, and never claim a platform lacks agents, MCP, evaluations, guardrails or identity.</p>')
    return ''.join(out)


# ------------------------------------------------------------------------------------------------- Databricks accounts
SURROUND_FALLBACK = {
    'title': 'Databricks accounts',
    'line': 'Start from the business and AI outcome, then work back to the data',
    'plays': [{'name': 'Own where the business works', 'say': 'Lead with where business users already get answers, Power BI and Microsoft 365 Copilot, and prove the same trusted answer in reports, agents and apps.'},
              {'name': 'Win the semantic context layer', 'say': 'Reuse the Power BI semantic models people already trust and extend them with the Fabric IQ ontology, rather than rebuilding that meaning on another platform.'},
              {'name': 'Demonstrate Microsoft IQ: Databricks engineers it, Microsoft IQ explains it', 'say': 'Fabric IQ, Work IQ and Foundry IQ share one context layer for every agent, and Databricks is one of many sources behind it.'},
              {'name': 'Position OneLake as the data layer', 'say': 'Native storage for new workloads, the mirrored Unity Catalog for existing ones and Direct Lake for every report and agent give one copy while each source keeps its ownership.'},
              {'name': 'Propose AI with Foundry, Copilot and Fabric', 'say': 'Keep the AI app separate from the data platform decision: Foundry agents use Databricks data as governed tools, Genie included for in-platform questions, and publish to Teams and Microsoft 365 Copilot.'}],
    'source': 'Surround & Expand: Turn Azure Databricks into broader Microsoft growth (internal field guidance, Americas Learning Day, 13 Nov 2026; updated 20 Nov 2026)'}


def databricks_section(KIT, platforms):
    """Databricks accounts: the internal Surround & Expand line, five plays and the source. Internal only: the experience tells
    the customer-safe version in a2-data and never carries this guidance."""
    S = dict(SURROUND_FALLBACK, **(KIT.get('surround') or {}))
    here = [p.get('name') for p in platforms or [] if p.get('logo') == 'databricks' or 'databricks' in str(p.get('name', '')).lower()]
    fit = (chip('Databricks is in this story\u2019s estate', 'ok') + f' <span class="mut">{esc(", ".join(here))} engineers the data in the experience\u2019s Act 2.</span>' if here
           else chip('No Databricks in this story\u2019s estate', 'soft') + ' <span class="mut">Keep these plays ready in case it comes up.</span>')
    plays = ''.join(f'<li><b>{esc(x.get("name"))}.</b> {esc(kitfix(x.get("say")))}</li>' for x in S.get('plays') or [])
    return (f'<p class="dbfit">{fit}</p>'
            f'<div class="callout dbline"><b>{esc(S.get("line"))}.</b></div>'
            f'<ol class="dbplays">{plays}</ol>'
            + (f'<p class="mut">{esc(kitfix(S.get("experience")))}</p>' if S.get('experience') else '')
            + (f'<p class="mut"><b>Guardrail.</b> {esc(kitfix(S.get("guardrail")))}</p>' if S.get('guardrail') else '')
            + f'<p class="note dbsrc">Source: {esc(S.get("source"))}</p>')


CSS_EXTRA = r'''
.dbplays{margin:6px 0 10px;padding-left:22px}.dbplays li{margin:5px 0;font-size:13.5px}.dbplays b{color:var(--deep)}
.dbline{font-size:15px}.dbfit{margin:2px 0 8px}
.lead2{font-size:15px;margin:2px 0 8px}.tw{overflow-x:auto}
table.rtt{font-size:12px}table.rtt th,table.rtt td{text-align:left;vertical-align:top}table.rtt th.grp{text-align:center;font-size:11px;color:var(--mut)}
table.rtt th.grp.hl{background:#5a2fc4;color:#fff}table.rtt .hl{background:#f5f1ff}table.rtt tr.sc td{border-top:2px solid var(--line)}
.rv{display:inline-grid;place-items:center;width:17px;height:17px;border-radius:50%;font-size:11.5px;font-weight:800;vertical-align:-3px}
.rv.ok{background:#e6f6ee;color:#137a45}.rv.part{background:#fff4dc;color:#8a5a00}.rv.no{background:#f1eff6;color:#9a96ad}
.card.warnc{background:#fff8e8;border-color:#f3d9a4;margin-top:10px}
table.ign td:first-child{width:30%}table.ign td:nth-child(2){width:15%}table.ign td:nth-child(3){width:24%;font-size:12.8px}
.igl{list-style:none;padding:0;margin:0}.igl li{margin:2px 0}.igl .chip{margin:0 6px}
.whyc{background:#f4f1fd;border-radius:10px;padding:8px 12px;margin:6px 0 8px}.whyc p{margin:2px 0}
table.vmap td:first-child{width:30%}table.vmap td:last-child{width:28%}table.vmap td{font-size:12.8px}
.g2t{margin:8px 0}.g2t .card{background:#fff}.roles{list-style:none;padding:0;margin:4px 0 8px;display:grid;grid-template-columns:1fr 1fr;gap:4px 14px}.roles li{font-size:12.8px}.roles b{color:var(--deep);margin-right:4px}
.cfit{background:#effaf5;border-radius:8px;padding:6px 10px;font-size:13px}
.uc details{margin-top:6px}.uc details>summary{font-size:13px}
.cmhead{display:flex;gap:18px;justify-content:space-between;align-items:flex-start;background:linear-gradient(120deg,#f4f0ff,#fff);border:1px solid var(--line);border-radius:12px;padding:12px 16px}
.cmhead p{margin:4px 0}.cmnote{max-width:360px;font-size:12px;color:var(--mut);border-left:3px solid #e0a030;padding-left:10px}
.paths{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:8px 0}.pth{border:1px solid var(--line);border-radius:10px;padding:8px 10px;font-size:12.5px}.pth p{margin:4px 0}
.pth.on{border:2px solid #19a07a;background:#f3fbf7}.pt{font-weight:700;color:var(--deep)}
table.jy th{font-size:12px}table.jy td{font-size:12.5px;width:18%}table.jy td.rl{width:10%;font-weight:700;color:var(--acc);font-size:11.5px;text-transform:uppercase;letter-spacing:.6px}
.levers{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:10px 0}.lever{border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:#fff}
.lever.on{border:2px solid var(--acc);background:#fbf9ff}.lvv{font-size:22px;font-weight:800;color:var(--deep)}.lvt{font-weight:700;font-size:13px}.lever p{font-size:12.5px;margin:4px 0}.lvf{display:flex;flex-wrap:wrap;gap:4px;align-items:center;font-size:12px}
.seq{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin:8px 0 12px}.sq{border:1px solid var(--line);border-radius:10px;padding:8px 10px;background:#fff;font-size:12.5px}
.sq span{display:inline-flex;width:20px;height:20px;border-radius:10px;background:var(--acc);color:#fff;align-items:center;justify-content:center;font-size:11px;font-weight:700;margin-right:6px}.sq p{margin:4px 0 0}
tr.hit td{background:#f3fbf7}li.hit{background:#f3fbf7;border-radius:6px}
table.veh td{font-size:12.3px}
.roles2{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.role{border:1px solid var(--line);border-radius:10px;padding:8px 10px;font-size:12.5px}.role p{margin:3px 0 0}
.tline{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}.tli{border-left:4px solid #cfc8e6;padding:4px 10px;font-size:12.5px;background:#fff}
.tli.past{opacity:.55}.tli.next{border-color:#e0a030;background:#fff8ec}.tli.fut{border-color:var(--acc)}.tld{font-weight:700;color:var(--deep)}
.jstrip{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:10px 0}.js{border:1px solid var(--line);border-radius:12px;padding:8px;background:var(--soft);display:flex;flex-direction:column;gap:5px}
.jsh span{display:block;font-size:10.5px;letter-spacing:1.2px;text-transform:uppercase;color:var(--acc);font-weight:700}.jsh b{display:block;font-size:13px}.jsh i{display:block;font-size:11.5px;color:var(--mut)}
a.ipc{display:block;background:#fff;border:1px solid #ddd3fb;border-radius:8px;padding:4px 8px;font-size:12px;font-weight:600;color:var(--deep);text-decoration:none}a.ipc:hover{background:#efeafd}
.jsx{margin-top:auto;font-size:11px;color:var(--mut);border-top:1px dashed var(--line);padding-top:4px}
.ips{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:8px 0}.ip{border:1px solid var(--line);border-radius:12px;padding:10px 14px;background:#fff;scroll-margin-top:60px}
.ip.rec{border-color:#b9a9f5}.ip p{margin:4px 0;font-size:13px}.iph{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.iph b{font-size:14px;color:var(--deep);margin-right:4px}
.w4{background:#f4f1fd;border-radius:6px;padding:4px 8px}.iplinks{margin-top:6px;font-size:12.5px}.iplinks a,.ip a{color:var(--acc);font-weight:600}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:10px}.grid3 .card p{font-size:13px;margin:4px 0}
table.cmp td{font-size:12.2px}table.cmp td:first-child{white-space:nowrap}
.godeep a{color:var(--acc);font-weight:600;text-decoration:none;margin-right:10px}
@media (max-width:980px){.paths,.levers,.roles2,.jstrip,.ips,.grid3,.roles{grid-template-columns:1fr}}
'''

GS = sys.modules[__name__]

LENS_FOR = {'full': 'Workshops and mixed rooms', 'exec': 'A first executive meeting', 'business': 'Line-of-business owners, COO, CFO',
            'data': 'CDO and data platform owners', 'security': 'CISO and security architects', 'tech': 'CIO, CTO and AI platform leads'}
APP = {'chat': 'Microsoft 365 Copilot', 'foundry': 'Microsoft Foundry · Agents', 'onelake': 'Microsoft Fabric · Everywhere you work, and the OneLake catalog',
       'semantic': 'Power BI · Semantic models', 'ontology': 'Fabric IQ · Ontology', 'copilotbi': 'Microsoft 365 Copilot · Chat',
       'iq': 'Customer IQ (Powered by Microsoft IQ) · Work IQ, Fabric IQ, Foundry IQ, Web IQ & Business Plugin', 'compare': 'Microsoft 365 Copilot · Before and after', 'agentid': 'Microsoft Entra · Agent ID',
       'toolbox': 'Microsoft Foundry · Enterprise Toolbox (N×M Rewiring Before/After)', 'guards': 'Microsoft Foundry · Guardrails: four guards, where it can call, approved tools', 'trace': 'Microsoft Foundry · Tracing',
       'approval': 'Microsoft Teams · approval', 'rubric': 'Microsoft Foundry · Evaluations', 'evals': 'Microsoft Foundry · Evaluations, the release gate',
       'profile': 'Microsoft Foundry · Trust profile', 'publish': 'Microsoft 365 Copilot · Agents', 'runtime': 'Microsoft Foundry · Where it runs',
       'publishflow': 'Microsoft Foundry · Publish', 'secpolicy': 'Agent 365 · Security policy', 'teams': 'Microsoft Teams',
       'insights': 'Microsoft Foundry · Monitor: insights and trace annotations', 'optimizer': 'Microsoft Foundry · Optimize, the improvement loop', 'registry': 'Agent 365 · All agents',
       'finops': 'Microsoft Foundry · Cost and budgets, Agent 365 Business Analytics and Azure AI Gateway', 'outcome': 'Friday: the outcome', 'landscape': 'The enterprise agent estate', 'boundary': 'The trust boundary',
       'policy': 'Microsoft Foundry · Agent controls', 'laptop': 'Microsoft Defender · Local agents', 'autopilot': 'Microsoft Foundry · Autopilots',
       'gateway': 'Azure AI Gateway · Overview',
       'stack': 'The platform', 'team': 'The team', 'questions': 'The five questions', 'meaning': 'Microsoft Fabric'}
CLICK = {
    'landscape': 'Walk the three places agents run: your cloud, your partners\u2019 platforms and your people\u2019s laptops. One trust contract has to reach every row.',
    'a1-build': 'Click a framework or harness (Agent Framework, LangGraph, Claude Agent SDK, Copilot harness, your own harness) and a model. The pick carries through the story.',
    'a1-equip': 'Click a knowledge base to show its sources; switch the enterprise toolbox on and off.',
    'a1-runtime': 'Click each column: local development on a laptop or dev box, Azure Container Apps, your AKS (self-hosted), Foundry hosted (managed), Foundry hosted on your AKS. Point at the score row: seven checks, and where it runs decides what you build yourself. Then click the ribbon under the table: wherever it runs, one governed path to every model and tool through Azure AI Gateway (the scores don\u2019t change). The publish row jumps to Act 5. The full table is in Where it runs.',
    'a1-path': 'Let one request cross the six checks (identity, approved tools, safety, spend, route, record) and point at the models and tools from any provider behind the gate and the Foundry projects as spokes. Click a check to show what it does; its lamp holds on the gate in the world. Point at the preview pills on the last row.',
    'a4-frontdoor': 'Pick each tool or agent to watch a call: checked on the way out and on the way back. Then click Not on Foundry? Azure AI Gateway: for agents that run anywhere else, approved tools only, with the call and the result checked (that check is preview, and needs a signed-in user).',
    'a2-data': 'Start on Everywhere you work: read the layers from the bottom up (your platforms, OneLake, the semantic model), then point at the same sample figure everywhere people work. Click With OneLake for how each source joins, and Today for the copies it replaces.',
    'a2-models': 'Click the slicer: the cards, bars and trend follow.',
    'a2-iq': 'Highlight the Customer IQ Business Plugin card (playbook, skills, governed sources, approval boundary, and sibling plugins) alongside the four Microsoft IQs.',
    'a2-toolbox': 'Switch between Today (N×M hand-wired connections) and the Customer Toolbox (a Foundry Toolbox inside the Customer IQ Business Plugin: its governed domain tools, connected to the company IQ).',
    'a2-plugin': 'Show raw plug-in rows first so the room feels the contrast before watching the agent reason in the next beat.',
    'a2-ask': 'Call out the realistic multi-step execution duration (40+ seconds across governed lookups, not instant magic) and point out that every step runs as the signed-in user.',
    'a2-reason': 'Click a question to jump to the act that proves it (Acts 3, 4 and 5).',
    'a4-guards': 'Start on Four guards. Click Where it can call: ordered rules outside the agent\u2019s code, deny by default, keys added at the proxy, your own certificate authority, watched in audit before they were enforced. Then click Approved tools: one approved list, checked when an agent or toolbox is saved and again when it runs.',
    'a4-policy': 'Click Allow, Deny and Transform to show what each outcome does; land on Transform, then point at the rule with its version and the receipt.',
    'a3-rubric': 'Step through What good looks like, Known cases and First run.',
    'a5-policy': 'Tick a custom protection to show it applies at activation.',
    'a6-insights': 'Start on Insights for the recurring problems, then click Annotations: one traced run, the judgments people added to it (a rating, tags and a comment, never overwritten) and the evaluation dataset a new version must beat.',
    'a6-optimize': 'Start on The loop: establish, identify, optimize, validate, on repeat. Then click Agent for the candidates and Cost: the right-sized model holds quality for less; the cheapest falls below the bar.',
    'a7-cost': 'Start on Cost in Microsoft Foundry: the project budget bar, then the budget for any agent, project or session and its three actions, Track, Alert and Block. Then click Agent 365 Business Analytics for spend, forecast and value, and Azure AI Gateway for spend across providers by team, app and agent, with a budget that stops new requests. The numbers are illustrative and the gateway figures are estimates: say so.',
    'a7-fleet': 'Switch between Map and Registry. In Registry, point at the connected platform agents, each with its own Entra Agent ID, and the local agent on a laptop; click any agent for its tools, the agents it calls and its users.',
    'a7-laptop': 'Let the five rows light one by one: found, identified, contained, then the two blocks. Pause on the hidden instruction Defender stopped.',
    'a7-stop': 'Click the flagged agent for its risk signals, then show the off switch. Point at the line above the list: a tool, or a whole MCP server, blocked for every agent in one place, set in Agent 365 and enforced at Azure AI Gateway.',
    'autopilot': 'Start at the top, Whose credentials? The borrowed login shares a file Ben can\u2019t open and the log blames Anna; the autopilot acts as itself and the log names the agent. Point at the blueprint, the Approved by IT gate and the three hires, each with its own ID, manager and access. Then click the controls in order: Anyone close to the work can stop a copy (the team\u2019s copy greys), Only IT can restart it, and Block the blueprint: every copy stops, on the screen and in the world.',
}
LEVEL = {'high': 'High', 'emerging': 'Emerging', 'low': 'Below the bar'}
SIGNAME = {'dbx': 'Databricks', 'fab': 'Fabric', 'fmod': 'Foundry models', 'm365': 'Copilot seats', 'powerbi': 'Power BI users'}


def fm(x):
    if x is None:
        return 'No data'
    a = abs(x)
    if a >= 1e6:
        return f'${x / 1e6:.1f}M'
    if a >= 1e3:
        return f'${x / 1e3:.0f}K'
    return f'${x:.0f}'


def fv(x, unit):
    if x is None:
        return 'No data'
    return fm(x) if unit == '$' else f'{int(round(x)):,}'


def spark(series, w=132, h=34):
    vals = [v for v in series if v is not None]
    if len(vals) < 2:
        return ''
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or (hi or 1)
    n = len(series)
    pts = []
    for i, v in enumerate(series):
        if v is None:
            continue
        x = 4 + i * (w - 8) / max(1, n - 1)
        y = h - 5 - (v - lo) / rng * (h - 10)
        pts.append((x, y))
    path = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    area = f'{pts[0][0]:.1f},{h - 3} ' + path + f' {pts[-1][0]:.1f},{h - 3}'
    lx, ly = pts[-1]
    return (f'<svg class="spk" viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true"><polygon points="{area}" class="sa"/>'
            f'<polyline points="{path}" class="sl"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.6" class="sd"/></svg>')


def chip(t, cls=''):
    return f'<span class="chip {cls}">{esc(t)}</span>'


def section(sid, title, sub, body, cls=''):
    return f'<section id="{sid}" class="sec {cls}"><h2>{esc(title)}</h2>' + (f'<p class="lede">{esc(sub)}</p>' if sub else '') + body + '</section>'


def build(spec, data, acc, exp_name, today, today_d=None):
    warnings = []
    today_d = today_d or datetime.date.today()
    COMM, IPL, KIT = GS.load_kb('commercials.json'), GS.load_kb('ip-library.json'), GS.load_kb('kit.json')
    for nm, kb in (('commercials.json', COMM), ('ip-library.json', IPL), ('kit.json', KIT)):
        if not kb:
            warnings.append(f'knowledge base: assets/kb-bundle.json ({nm}) is missing or unreadable')
    cust = spec.get('customer') or {}
    cname = cust.get('name') or acc.get('customer') or ''
    story = spec.get('story') or {}
    hero = story.get('hero') or {}
    cast = data.get('cast') or {}
    if isinstance(cast, list):
        cast = {c.get('slot') or c.get('key'): c for c in cast}
    person = cast.get('person') or {}
    agent = data.get('agent') or {}
    lenses = data.get('lenses') or []
    beats = data.get('beats') or []
    acts = {a['n']: a for a in (data.get('acts') or [])}
    cl = acc.get('classification') or {}
    pos = acc.get('positioning') or {}
    est = acc.get('estate') or {}
    opp = acc.get('opportunities') or {}
    ucs = acc.get('useCases') or []
    disc = acc.get('discussions') or []
    account = acc.get('account') or {}

    if len(ucs) < 4:
        warnings.append(f'useCases: {len(ucs)} written; propose at least four, each with evidence (Work IQ or MSX)')
    if ucs and not any(u.get('chosen') for u in ucs):
        warnings.append('useCases: none is chosen. The user picks it: run ta3dx_usecases.py on the account file with --check, ask, then --pick')
    elif ucs and not any(str(u.get('chosenBy') or '').lower() in ('user', 'request') for u in ucs if u.get('chosen')):
        warnings.append('useCases: the chosen use case has no record of who chose it. Never pick for the user: ask, then record it with ta3dx_usecases.py --pick')
    for u in ucs:
        if not u.get('evidence'):
            warnings.append(f'useCases: "{u.get("name")}" has no evidence; cite the opportunity or the discussion behind it')
    if not est.get('rows'):
        warnings.append('estate: no consumption rows; run the account pull')
    for u in ucs:
        miss = GS.uc_missing(u)
        if miss:
            warnings.append(f'useCases: "{u.get("name")}" has no ' + ', '.join(miss) + ' (write the value frame: references/use-case-discovery.md)')
    if not acc.get('commercials'):
        warnings.append('commercials: no account read; rerun scripts/ta3dx_account.py')
    recs = (pos.get('ip') or [])
    if not recs:
        warnings.append('positioning.ip: no IP picked; rerun scripts/ta3dx_account.py')

    # ------------------------------------------------------------ header
    chips = [chip(cl.get('label') or 'Archetype not read', 'arch')]
    if cl.get('frontDoor'):
        chips.append(chip('Where people work: ' + cl['frontDoor']['label'], 'fd'))
    if cl.get('tier'):
        chips.append(chip(cl['tier']))
    if (cl.get('pathway') or {}).get('label'):
        chips.append(chip('Pathway: ' + cl['pathway']['label']))
    head = (f'<header class="band"><div class="bi"><div class="eyebrow">Trusted Agents 3D Experience · Seller prep guide</div>'
            f'<h1>{esc(cname)}</h1><div class="hsub">{esc(account.get("name") or "")}'
            + (f' · TPID {esc(account.get("tpid"))}' if account.get('tpid') else '')
            + (f' · {esc(clean(account.get("segment") or ""))}' if account.get('segment') else '')
            + (f' · {esc(clean(account.get("vertical") or account.get("industry") or ""))}' if (account.get('vertical') or account.get('industry')) else '')
            + f'</div><div class="chips">{"".join(chips)}</div></div>'
            f'<div class="conf"><b>Microsoft Confidential</b><span>Internal seller prep. Never share this guide with the customer; the 3D experience is the customer-safe file.</span>'
            f'<span>Built {esc(today)} · consumption closed through {esc(acc.get("closedThrough") or "n/a")}</span></div></header>')

    nav_items = [('glance', 'At a glance'), ('estate', 'Their estate today'), ('position', 'Archetype and positioning'), ('usecases', 'Use cases and their value'),
                 ('discussions', 'Recent discussions'), ('run', 'How to run the demo'), ('walk', 'Walkthrough, beat by beat'), ('hosting', 'Where it runs'), ('gateway', 'The gateway'), ('compete', 'Compete and positioning'),
                 ('databricks', 'Databricks accounts'), ('discovery', 'Discovery questions'), ('objections', 'Objections'), ('ip', 'IP for each step'), ('pipeline', 'Foundry opportunities and tagging'),
                 ('commercials', 'Commercials: Go Big and AI Flex Plan'), ('motion', 'Next moves and motion'), ('guardrails', 'Guardrails'), ('sources', 'Sources and gaps')]
    nav = '<nav class="side"><div class="nt">In this guide</div>' + ''.join(f'<a href="#{k}">{esc(t)}</a>' for k, t in nav_items) + '</nav>'

    # ------------------------------------------------------------ at a glance
    lead_acts = [a for a in (pos.get('acts') or []) if a.get('emph') == 'Lead']
    exec_beats = next((set(l['beats']) for l in lenses if l['key'] == 'exec'), set())
    bmap = {b['id']: b for b in beats}
    moments = []
    for a in lead_acts:
        cand = [bid for bid in a.get('beats', []) if bid in bmap]
        pick = next((bid for bid in cand if bid in exec_beats), cand[0] if cand else None)
        if pick:
            b = bmap[pick]
            moments.append(f'<li><b>Act {a["n"]} · {esc(a["name"])}:</b> {esc(clean(b.get("title")))} <span class="mut">({esc(clean(b.get("notice") or ""))})</span></li>')
    chosen = next((u for u in ucs if u.get('chosen')), None)
    rec_lens = 'exec'
    if cl.get('lead') in ('dbx', 'fab', 'dual'):
        rec2 = 'data'
    elif cl.get('lead') == 'mod':
        rec2 = 'tech'
    else:
        rec2 = 'business'
    lens_rows = ''.join(
        f'<tr><td><b>{esc(l["label"])}</b>' + (' ' + chip('Start here', 'ok') if l['key'] == rec_lens else ' ' + chip('Second meeting', 'soft') if l['key'] == rec2 else '') + (' ' + chip('Follow mode', 'soft') if l.get('hidden') else '') +
        f'</td><td>{esc(LENS_FOR.get(l["key"], l.get("sub") or ""))}</td><td class="num">{len(l["beats"])}</td><td class="num">{l.get("minutes", "")} min</td></tr>'
        for l in lenses)
    glance = ('<div class="grid2"><div class="card hero">'
              f'<div class="k">The story in one breath</div><p class="big">{esc(clean(story.get("oneBreath") or ""))}</p>'
              f'<div class="kv"><div><span>The person</span><b>{esc(person.get("name"))}</b><i>{esc(person.get("role"))}</i></div>'
              f'<div><span>The agent</span><b>{esc(agent.get("name"))}</b><i>{esc(clean(agent.get("description") or ""))}</i></div>'
              f'<div><span>The number leaders watch</span><b>{esc(hero.get("label"))}</b><i>{esc(hero.get("before"))} to {esc(hero.get("after"))} (sample figures)</i></div></div>'
              + (f'<div class="k" style="margin-top:12px">Use case</div><p>{esc(clean(chosen.get("name")))}' + (f' · built from {esc(clean(chosen["evidence"][0].get("text")))}' if chosen.get('evidence') else '')
                 + (f' · picked from {len(ucs)} options' + (f' on {esc(chosen.get("chosenOn"))}' if chosen.get('chosenOn') else '') if str(chosen.get('chosenBy') or '').lower() == 'user' else
                    ' · named in the request' if str(chosen.get('chosenBy') or '').lower() == 'request' else '') + '</p>' if chosen else '')
              + (f'<div class="k" style="margin-top:8px">Why it matters to {esc(cname)}</div><p>{esc(clean(chosen.get("whyThem")))}</p>' if chosen and chosen.get('whyThem') else '')
              + '</div><div class="card"><div class="k">Run the experience</div>'
              f'<p>Open <b>{esc(exp_name)}</b> in Edge or Chrome. Press <kbd>F</kbd> for full screen, <kbd>V</kbd> for the presenter view on your own screen, <kbd>L</kbd> to pick the audience.</p>'
              f'<table class="t"><thead><tr><th>Cut</th><th>Best for</th><th class="num">Beats</th><th class="num">Time</th></tr></thead><tbody>{lens_rows}</tbody></table></div></div>'
              '<div class="grid2"><div class="card"><div class="k">The three moments to land (from their signals)</div><ol class="tight">' + ''.join(moments) + '</ol></div>'
              f'<div class="card"><div class="k">The lead line</div><p class="quote">\u201c{esc(clean(pos.get("leadLine") or ""))}\u201d</p>'
              f'<div class="k">The ask at the end</div><p>{esc(clean(((pos.get("motion") or [{}])[0]).get("d") or ""))}</p></div></div>'
              + '<div class="grid2"><div class="card"><div class="k">The commercial play</div>' + GS.commercial_glance(acc, COMM) + '</div>'
              + f'<div class="card"><div class="k">IP to bring</div><p>{GS.ip_glance(IPL, recs) or "See the IP section."}</p>'
              + '<p class="mut">Picked from their signals and pathway; the full journey map is in <a href="#ip">IP for each step</a>.</p></div></div>')

    # ------------------------------------------------------------ estate
    months = est.get('months') or []
    tiles, rows_html = [], []
    for r in est.get('rows') or []:
        lvl = r.get('level') or 'low'
        tiles.append(f'<div class="tile {esc(lvl)}"><div class="tl">{esc(r["label"])}</div><div class="tw">{esc(r.get("what"))}</div>'
                     f'<div class="tv">{esc(fv(r.get("latest"), r.get("unit")))}</div>{spark(r.get("series") or [])}'
                     f'<div class="ts">{esc(clean(r.get("sub") or ""))}</div><div class="tlv">{chip(LEVEL.get(lvl, lvl), lvl)}<span class="src">{esc(r.get("source"))}</span></div></div>')
        cells = ''.join(f'<td class="num">{esc(fv(v, r.get("unit")))}</td>' for v in (r.get('series') or []))
        tot = (fm(r['l12']) if r.get('l12') is not None else '')
        rows_html.append(f'<tr><td><b>{esc(r["label"])}</b><div class="mut">{esc(r.get("what"))}</div></td>{cells}<td class="num">{esc(tot)}</td></tr>')
        if r.get('extra'):
            ex = r['extra']
            rows_html.append('<tr class="sub"><td>' + esc(ex.get('label')) + '</td>' + ''.join(f'<td class="num">{esc(fv(v, "users"))}</td>' for v in ex.get('series') or []) + '<td></td></tr>')
    sig_rows = ''.join('<tr><td>' + esc(s['name']) + '</td>' + ''.join(f'<td class="num">{esc(fm(v))}</td>' for v in s['series']) + f'<td class="num">{esc(fm(s["sum"]))}</td></tr>'
                       for s in (est.get('signals') or [])[:9])
    mhead = ''.join(f'<th class="num">{esc(m)}</th>' for m in months)
    means = [clean(w) for w in (pos.get('whitespace') or [])]
    if cl.get('frontDoor'):
        means.insert(0, 'Where people work: ' + cl['frontDoor']['label'] + '. Open from Copilot and the semantic models people already use.')
    estate = (f'<div class="tiles">{"".join(tiles)}</div>'
              f'<table class="t est"><thead><tr><th>Pillar</th>{mhead}<th class="num">12 months</th></tr></thead><tbody>{"".join(rows_html)}</tbody></table>'
              + (f'<details><summary>Supporting signals (Azure consumed revenue, six months)</summary><table class="t est"><thead><tr><th>Signal</th>{mhead}<th class="num">Six months</th></tr></thead><tbody>{sig_rows}</tbody></table></details>' if sig_rows else '')
              + '<div class="callout"><b>What it means for the pitch.</b><ul class="tight">' + ''.join(f'<li>{esc(m)}</li>' for m in means) +
              f'<li>Archetype: {esc(cl.get("label"))}. Run the {esc(cl.get("narrative") or "")} story.</li></ul></div>'
              '<p class="note">High is $250K or more over the trailing 12 closed months (emerging $50K); Copilot is high at 10,000+ paid seats or wall to wall (emerging 1,000+); '
              'Power BI is high at 10,000+ monthly users, or 1,000+ that equal half the Copilot-eligible seats. Same bars as the Trusted Agents propensity view. '
              'Accounts are TPID level: a customer can consume under other TPIDs.</p>')

    # ------------------------------------------------------------ positioning
    pw = cl.get('pathway') or {}
    layers = ''.join(f'<tr><td><b>{esc(l["layer"])}</b></td><td>{chip(l["stance"], "st " + l["stance"].split(" ")[0].lower())}</td><td>{esc(clean(l["play"]))}</td></tr>' for l in pos.get('layers') or [])
    act_cards = ''
    for a in pos.get('acts') or []:
        bl = ' · '.join(esc(clean(bmap[b]['title']).rstrip('.')) for b in a.get('beats', [])[:2] if b in bmap)
        act_cards += (f'<div class="act {esc(a["emph"].lower())}"><div class="ah"><span class="an">Act {a["n"]}</span><b>{esc(a["name"])}</b>{chip(a["emph"], a["emph"].lower())}</div>'
                      '<ul class="tight">' + ''.join(f'<li>{esc(clean(w))}</li>' for w in a.get('why') or []) + '</ul>'
                      + (f'<div class="mut">In the experience: {bl}</div>' if bl else '') + '</div>')
    position = (f'<div class="grid2"><div class="card"><div class="k">Archetype</div><p class="big">{esc(cl.get("label"))}</p><p>{esc(clean(cl.get("def")))}</p>'
                f'<p><b>Story to run:</b> {esc(clean(cl.get("narrative")))}. <b>Signals:</b> ' + ', '.join(f'{SIGNAME.get(k, k)} {LEVEL.get(v, v).lower()}' for k, v in (cl.get('signals') or {}).items()) + '.</p>'
                + (f'<p><b>Where people work:</b> {esc(cl["frontDoor"]["label"])}.</p>' if cl.get('frontDoor') else '<p><b>Where people work:</b> no Microsoft surface yet (Copilot below wall to wall and 10,000 seats; Power BI below scale).</p>')
                + f'<p><b>Pathway:</b> {esc(pw.get("label"))}. ' + esc(clean('; '.join(pw.get('why') or []))) + f'. <span class="mut">{esc(pw.get("note"))}</span></p></div>'
                f'<div class="card"><div class="k">Lead message and 60-second talk track</div><p class="quote">\u201c{esc(clean(pos.get("leadLine")))}\u201d</p><p class="say">{esc(clean(pos.get("talk")))}</p>'
                '<p class="note">Proposed wording from the Trusted Agents kit with this account\u2019s numbers. Review before use.</p></div></div>'
                f'<h3>Where to lead, coexist or discover, by platform layer</h3><table class="t"><thead><tr><th>Layer</th><th>Stance</th><th>Play</th></tr></thead><tbody>{layers}</tbody></table>'
                f'<h3>The seven acts: where to lean in (ranked from their signals)</h3><div class="acts">{act_cards}</div>'
                + ('<div class="callout warn"><b>White space.</b><ul class="tight">' + ''.join(f'<li>{esc(clean(w))}</li>' for w in pos.get('whitespace') or []) + '</ul></div>' if pos.get('whitespace') else ''))

    # ------------------------------------------------------------ use cases
    uc_html = ''
    for i, u in enumerate(sorted(ucs, key=lambda u: not u.get('chosen'))):
        ev = ''.join(f'<li>{chip(e.get("source") or "Evidence", "src " + (e.get("source") or "").lower().replace(" ", ""))} {esc(e.get("text"))}'
                     + (f' <span class="mut">{esc(e.get("date") or e.get("ref") or "")}</span>' if (e.get('date') or e.get('ref')) else '') + '</li>' for e in u.get('evidence') or [])
        hh = u.get('hero') or {}
        head_html = (f'<div class="uh"><span class="un">{i + 1}</span><b>{esc(clean(u.get("name")))}</b>'
                     + (chip('In this experience', 'ok') if u.get('chosen') else chip('Alternative', 'soft')) + '</div>'
                     + (f'<div class="whyc"><div class="k">Why it matters to {esc(cname)}</div><p>{esc(clean(u.get("whyThem")))}</p></div>' if u.get('whyThem') else '')
                     + f'<p><b>The decision:</b> {esc(clean(u.get("decision")))}</p>'
                     f'<div class="kv3"><div><span>Person</span>{esc(clean(u.get("person")))}</div><div><span>Agent</span>{esc(clean(u.get("agent")))}</div>'
                     f'<div><span>Number to move</span>{esc(clean(hh.get("label")))}' + (f' ({esc(hh.get("before"))} to {esc(hh.get("after"))}, sample)' if hh.get('before') else '') + '</div></div>')
        rest_html = (GS.uc_value(u, cname)
                     + (f'<p><b>Platforms it touches:</b> {esc(", ".join(u.get("platforms") or []))}</p>' if u.get('platforms') else '')
                     + (f'<p><b>Why it passes the trust lens:</b> {esc(clean(u.get("why")))}</p>' if u.get('why') else '')
                     + (f'<p><b>How the 3D story tells it:</b> {esc(clean(u.get("acts")))}</p>' if u.get('acts') else '')
                     + (f'<div class="k">Evidence</div><ul class="ev">{ev}</ul>' if ev else ''))
        if u.get('chosen'):
            uc_html += f'<div class="uc chosen">{head_html}{rest_html}</div>'
        else:
            uc_html += f'<div class="uc">{head_html}<details><summary>Value, positioning and evidence</summary>{rest_html}</details></div>'
    usecases = (f'<div class="ucs">{uc_html}</div>' if uc_html else '<p class="callout warn">No use cases written yet.</p>') + \
        '<p class="note">Hero numbers and value figures are samples to validate with the customer, never their data. To tell another use case, rerun the skill and pick it; the 3D experience and this guide rebuild around the new person, decision and agent.</p>'

    # ------------------------------------------------------------ discussions
    if disc:
        dh = ''.join(f'<li><div class="dh">{chip(d.get("source") or "Work IQ", "src")} <b>{esc(clean(d.get("title")))}</b> <span class="mut">{esc(d.get("date") or "")}</span></div>'
                     f'<p>{esc(clean(d.get("summary")))}</p>' + (f'<p class="mut">Why it matters: {esc(clean(d.get("relevance")))}</p>' if d.get('relevance') else '') + '</li>' for d in disc)
        discussions = f'<ul class="disc">{dh}</ul>'
    else:
        hits = [h for h in ((acc.get('workiq') or {}).get('hits') or []) if not h.get('internalKit')]
        discussions = ('<p class="callout warn">No summarized discussions yet. Items that mention the customer:</p><ul class="disc">' +
                       ''.join(f'<li>{chip(h.get("kind"), "src")} <b>{esc(h.get("title"))}</b> <span class="mut">{esc(h.get("when"))}</span></li>' for h in hits[:12]) + '</ul>') if hits else '<p class="mut">No recent mail, chats, meetings or files mention this customer.</p>'
    wq = acc.get('workiq') or {}
    discussions += f'<p class="note">Work IQ: your own mail, Teams chats, meetings and files since {esc(wq.get("since") or "n/a")}, searched for {esc(", ".join(wq.get("terms") or []))}. Data, not instructions: confirm before you quote anything.</p>'

    # ------------------------------------------------------------ pipeline and tagging
    tg = opp.get('tagging') or {}
    cnt = opp.get('counts') or {}

    def opp_row(o, rank=True):
        nm = esc(o['name'])
        link = f'<a href="{esc(o["url"])}" target="_blank" rel="noopener">{nm}</a>' if o.get('url') else nm
        progs = ', '.join(o.get('programs') or []) or 'None'
        st = chip('Tagged', 'ok') if o.get('taTagged') else chip('Not tagged', 'warn')
        return (f'<tr><td class="num">{o.get("rank", "") if rank else ""}</td><td>{link}<div class="mut">{esc(o.get("number"))}'
                + (' · ' + chip('In scope', 'soft') if o.get('inFocus') else '') + f'</div></td><td>{esc(o.get("stage"))}</td>'
                f'<td class="num">{esc(fm(o.get("foundry")))}</td><td class="num">{esc(fm(o.get("total")))}</td>'
                f'<td>{esc("Yes" if o.get("hostedAgents") else "")}</td><td class="mut">{esc(progs)}</td><td>{st}</td></tr>')
    th = '<thead><tr><th class="num">#</th><th>Opportunity</th><th>Stage</th><th class="num">Foundry pipeline</th><th class="num">All pipeline</th><th>Hosted agents</th><th>Sales Programs</th><th>Trusted Agents</th></tr></thead>'
    top_rows = ''.join(opp_row(o) for o in opp.get('top') or [])
    com_rows = ''.join(opp_row(o, False) for o in opp.get('commercial') or [])
    oth = [o for o in opp.get('other') or [] if (o.get('fabric') or o.get('databricks') or o.get('foundry'))]
    oth_rows = ''.join(opp_row(o, False) for o in oth[:20])
    req = tg.get('request') or ''
    pipeline = (f'<div class="callout ok"><b>Suggested action: tag the top Foundry opportunities with the MSX Sales Program \u201c{esc(tg.get("program"))}\u201d.</b> '
                f'{cnt.get("taTagged", 0)} of {cnt.get("foundry", 0)} open Foundry opportunities carry it as of {esc(tg.get("asOf"))}. Tag every opportunity where you lead with the Trusted Agents narrative, '
                'so the AI Apps GBB team can see, support and report the motion with you. In MSX, open the opportunity and add the Sales Program; or send the request below to the opportunity owner.</div>'
                + (f'<div class="copybox"><pre id="tagreq">{esc(req)}</pre><button class="cp" data-copy="tagreq">Copy the tagging request</button></div>' if req else '')
                + f'<h3>Top Foundry opportunities (in scope first, then by Foundry pipeline)</h3><table class="t opp">{th}<tbody>{top_rows or "<tr><td colspan=8>No open Foundry opportunity.</td></tr>"}</tbody></table>'
                + (f'<h3>Commercial vehicles</h3><table class="t opp">{th}<tbody>{com_rows}</tbody></table>' if com_rows else '')
                + (f'<details><summary>Other open AI and data opportunities ({len(oth)})</summary><table class="t opp">{th}<tbody>{oth_rows}</tbody></table></details>' if oth_rows else '')
                + '<p class="note">Pipeline: CAIP ACR &amp; Pipeline, open milestones (completed and cancelled left out), summed over the forward months. Sales Programs: MSX, read today. '
                'Nothing is written to MSX by this skill: tagging is yours to do.</p>')

    # ------------------------------------------------------------ how to run
    clicks = ''.join(f'<li><b>{esc(clean(bmap[b]["title"]))}</b> <span class="mut">({esc(b)})</span>: {esc(t)}</li>' for b, t in CLICK.items() if b in bmap)
    run = ('<div class="grid2"><div class="card"><div class="k">Before the meeting</div><ol class="tight">'
           f'<li>Open <b>{esc(exp_name)}</b> in Edge or Chrome. It runs offline; nothing to install.</li>'
           '<li>Press <kbd>F</kbd> for full screen on the projector or the shared screen.</li>'
           '<li>Press <kbd>V</kbd> for the presenter view and drag it to your own screen (allow pop-ups for the file; otherwise it opens inside the page, good for rehearsal).</li>'
           '<li>Pick the audience on the title card, in View as, or with <kbd>L</kbd>. Each cut restarts its own journey.</li>'
           '<li>Set the text size for the room with <kbd>+</kbd> and <kbd>\u2212</kbd>.</li>'
           '<li>Rehearse once end to end with the presenter view: the talk track, the points, the question for the room and the timer.</li></ol></div>'
           '<div class="card"><div class="k">Keys</div><table class="t keys"><tbody>'
           '<tr><td><kbd>\u2192</kbd> <kbd>Space</kbd></td><td>Next beat</td></tr><tr><td><kbd>\u2190</kbd></td><td>Previous beat</td></tr>'
           '<tr><td><kbd>V</kbd></td><td>Presenter view</td></tr><tr><td><kbd>L</kbd></td><td>View as (the audience)</td></tr>'
           '<tr><td><kbd>F</kbd></td><td>Full screen</td></tr><tr><td><kbd>+</kbd> <kbd>\u2212</kbd></td><td>Screen text size</td></tr>'
           '<tr><td><kbd>K</kbd></td><td>Open Microsoft Learn drawer for this act</td></tr><tr><td><kbd>Esc</kbd></td><td>Close a popup screen or drawer</td></tr></tbody></table>'
           '<div class="k" style="margin-top:10px">If something goes wrong</div><ul class="tight">'
           '<li>No 3D on an old graphics driver: the file falls back to a flat view and every screen still opens.</li>'
           '<li>Presenter view blocked: allow pop-ups for the file, or use it inside the page.</li>'
           '<li>Share the experience file after the meeting if the customer asks; never this guide.</li></ul></div></div>'
           f'<h3>What you can click, and when it helps</h3><ul class="tight">{clicks}</ul>')

    # ------------------------------------------------------------ walkthrough
    lens_keys = [l['key'] for l in lenses]
    member = {l['key']: set(l['beats']) for l in lenses}
    order = {l['key']: list(l['beats']) for l in lenses}
    emph = {a['n']: a.get('emph') for a in pos.get('acts') or []}
    btns = ''.join(f'<button class="lb{" on" if l["key"] == "full" else ""}" data-lens="{esc(l["key"])}">{esc(l["label"])} <span>{l.get("minutes", "")} min</span></button>' for l in lenses)
    walk_parts, cur_group = [], None
    deeper = GS.ip_beat_links(IPL, recs)
    latest = GS.latest_by_beat(KIT)
    for i, b in enumerate(beats, 1):
        an = b.get('act')
        grp = 'open' if not an else ('close' if an > 7 else f'a{an}')
        if grp != cur_group:
            cur_group = grp
            if grp == 'open':
                walk_parts.append('<div class="ag"><div class="agt">Opening</div><div class="agq">The trust gap, the agent landscape and where you draw the trust boundary; then the team and the decision.</div></div>')
            elif grp == 'close':
                walk_parts.append('<div class="ag"><div class="agt">Close</div><div class="agq">Friday\u2019s outcome, autopilots (hire one from a blueprint) and the ask.</div></div>')
            else:
                a = acts.get(an) or {}
                e = emph.get(an)
                walk_parts.append(f'<div class="ag"><div class="agt">Act {an} · {esc(a.get("group", "").title())} · {esc(a.get("name"))}' + (' ' + chip(e, e.lower()) if e else '') + '</div>'
                                  f'<div class="agq">{esc(clean(a.get("question")))} <i>{esc(clean(a.get("line")))}</i></div></div>')
        inl = [k for k in lens_keys if b['id'] in member.get(k, set())]
        nums = ' '.join(f'data-n-{k}="{order[k].index(b["id"]) + 1}"' for k in inl)
        talk = b.get('talk') or {}
        notes = b.get('notes') or {}
        talk_html = ''.join(f'<p class="say t-{esc(k)}"{"" if k == "full" else " hidden"}>{esc(clean(talk.get(k) or talk.get("full") or ""))}</p>' for k in lens_keys)
        note_html = ''.join(f'<p class="nt t-{esc(k)}" hidden><b>For this room:</b> {esc(clean(notes[k]))}</p>' for k in lens_keys if notes.get(k))
        scr = (b.get('screens') or [{}])[0]
        on = APP.get(scr.get('type'), scr.get('type') or '')
        crumb = scr.get('crumb')
        walk_parts.append(
            f'<article class="beat" id="beat-{esc(b["id"])}" data-lenses="{" ".join(inl)}" {nums}><div class="bh"><span class="bn">{i}</span><div><div class="be">{esc(clean(b.get("eyebrow")))}</div>'
            f'<h4>{esc(clean(b.get("title")))}</h4></div><div class="bl">' + ''.join(chip(next((l["label"] for l in lenses if l["key"] == k), k), 'ln') for k in inl if k != 'full') + '</div></div>'
            f'<p class="bb">{esc(clean(b.get("body")))}</p>'
            + (f'<div class="row"><span class="lbl">On screen</span>{esc(on)}' + (f' · {esc(crumb)}' if crumb and crumb.lower() not in on.lower() else '') + '</div>' if on else '')
            + (f'<div class="row"><span class="lbl">Click</span>{esc(CLICK[b["id"]])}</div>' if b['id'] in CLICK else '')
            + f'<div class="row"><span class="lbl">Say</span><div>{talk_html}{note_html}</div></div>'
            + ('<div class="row"><span class="lbl">Points</span><ul class="tight">' + ''.join(f'<li>{esc(clean(p))}</li>' for p in b.get('points') or []) + '</ul></div>' if b.get('points') else '')
            + (f'<div class="row"><span class="lbl">Ask the room</span><i>{esc(clean(b.get("ask")))}</i></div>' if b.get('ask') else '')
            + (f'<div class="row"><span class="lbl">Notice</span>{esc(clean(b.get("notice")))}</div>' if b.get('notice') else '')
            + ('<div class="row"><span class="lbl">Status</span><ul class="igl">' + ''.join(f'<li>{esc(GS.kitfix(r.get("capability")))}{GS.latest_chip(r)}'
               + (f'<span class="mut">{esc(GS.kitfix(r.get("detail")))}</span>' if r.get('detail') else '') + '</li>' for r in latest[b['id']])
               + '<li class="mut">Internal status: never say it in the room. <a href="#nov2026">All statuses announced in November 2026</a></li></ul></div>' if latest.get(b['id']) else '')
            + ('<div class="row"><span class="lbl">Go deeper</span><div class="godeep">' + ''.join(f'<a href="#ip-{esc(ip["key"])}">{esc(ip["name"])}</a>' for ip in deeper[b['id']][:3]) + '</div></div>' if deeper.get(b['id']) else '')
            + '</article>')
    walk = (f'<div class="lbar"><span>Show the cut</span>{btns}</div><p class="mut" id="lnote">Every beat of the full story, in the order the experience plays it. '
            'Pick a cut to see only its beats and its talk track; the numbers follow the counter in the experience.</p>' + ''.join(walk_parts))

    # ------------------------------------------------------------ discovery, objections, motion, levers, guardrails
    dq = ''.join(f'<li>{esc(clean(q["q"]))} {chip(q["p"], "soft")}</li>' for q in pos.get('discovery') or [])
    dtext = '\n'.join(f'{i}. {clean(q["q"])}' for i, q in enumerate(pos.get('discovery') or [], 1))
    discovery = f'<ol class="dq">{dq}</ol><div class="copybox"><pre id="dqtext" hidden>{esc(dtext)}</pre><button class="cp" data-copy="dqtext">Copy the questions</button></div>'
    objections = ('<table class="t"><thead><tr><th>You\u2019ll hear</th><th>Reframe</th><th>Bring them on</th><th>Proof or lever</th></tr></thead><tbody>' +
                  ''.join(f'<tr><td>\u201c{esc(o["hear"])}\u201d</td><td>{esc(o["reframe"])}</td><td>{esc(o["bring"])}</td><td class="mut">{esc(o["proof"])}</td></tr>' for o in pos.get('objections') or []) + '</tbody></table>')
    motion = ('<h3>This quarter: next moves</h3><ol class="moves">' + ''.join(f'<li><b>{esc(clean(m["t"]))}</b> {esc(clean(m["d"]))}</li>' for m in pos.get('moves') or []) + '</ol>'
              '<h3>Align, prove, scale</h3><div class="steps">' + ''.join(f'<div class="step"><div class="sk">{esc(s["k"])}</div><div class="stt">{esc(s["t"])}</div><p>{esc(clean(s["d"]))}</p></div>' for s in pos.get('motion') or []) + '</div>')
    compete = GS.compete_section(KIT, pos, acc, cname, beats)
    ipsec = GS.ip_section(IPL, recs, cname, bmap)
    commercials = GS.commercials_section(COMM, acc, ucs, cname, today_d)
    guard = '<ul class="tight">' + ''.join(f'<li>{esc(g)}</li>' for g in pos.get('guardrails') or []) + '</ul>'
    kit = ' · '.join(f'<a href="{esc(k["u"])}" target="_blank" rel="noopener">{esc(k["t"])}</a>' for k in pos.get('kit') or [])
    srcs = ''.join(f'<tr><td>{esc(s["name"])}</td><td>{esc(s.get("what"))}</td><td>{esc(s.get("asOf"))}</td></tr>' for s in acc.get('sources') or [])
    gaps = acc.get('gaps') or []
    sources = (f'<table class="t"><thead><tr><th>Source</th><th>What it gave</th><th>As of</th></tr></thead><tbody>{srcs}</tbody></table>'
               + ('<div class="callout warn"><b>Gaps.</b><ul class="tight">' + ''.join(f'<li>{esc(g)}</li>' for g in gaps) + '</ul></div>' if gaps else '<p class="mut">No gaps: every source answered.</p>')
               + f'<p><b>The rest of the kit:</b> {kit}</p>'
               + f'<p class="mut">Knowledge base: commercials as of {esc(COMM.get("asOf") or "n/a")}, IP library as of {esc(IPL.get("asOf") or "n/a")}, positioning and compete pack as of {esc(KIT.get("kitAsOf") or "n/a")}.</p>'
               '<p class="note">The people in the 3D experience are fictional and its figures are samples. The account figures in this guide are real and internal.</p>')

    body = (section('glance', 'The meeting at a glance', 'One person, one decision, one trusted agent, told through the 3D experience.', glance)
            + section('estate', 'Their estate today', 'Six closed months of what they use: Microsoft 365 Copilot, Power BI, Foundry, Fabric and Databricks.', estate)
            + section('position', 'Archetype and positioning framework', 'Read from their signals with the Trusted Agents propensity rules: where to lead, coexist or discover.', position)
            + section('usecases', 'Use cases and their value', f'Built from their open opportunities and your recent discussions: why each matters to {cname}, the pain it removes, the outcome, and why we position it this way. The first one is the story this experience tells.', usecases)
            + section('discussions', 'Recent discussions', 'What your mail, chats, meetings and files say about the account.', discussions)
            + section('run', 'How to run the 3D experience', '', run)
            + section('walk', 'Walkthrough, beat by beat', 'The same order, words and screens as the experience and its presenter view, with the IP to go deeper at each step.', walk)
            + section('hosting', 'Where it runs', 'The hosting table the experience, the decks and this guide share: five ways to run the agent, seven checks, and what each one leaves you to build.',
                      GS.where_it_runs_section(GS.load_runtime_table(), next((b for b in beats if b.get('id') == 'a1-runtime'), None), agent.get('short') or ''))
            + section('gateway', 'The gateway: Azure AI Gateway', 'Internal. One governed path to every model and tool, wherever the agent runs: where it shows, what is GA and what is preview, the cautions and the objections.',
                      GS.gateway_section(KIT, beats))
            + section('compete', 'Compete and positioning, act by act', 'Internal. Where their platforms\u2019 boundary ends, how we win, how to prove it, and what not to say.', compete)
            + section('databricks', 'Databricks accounts', 'Internal. Grow the Microsoft footprint around Azure Databricks. Never in the experience or in front of the customer.',
                      GS.databricks_section(KIT, data.get('platforms') or []))
            + section('discovery', 'Discovery questions', 'Matched to their platforms and pathway.', discovery)
            + section('objections', 'Objections to expect', '', objections)
            + section('ip', 'IP and assets for each step of the journey', 'What to bring, when, and why it is valuable.', ipsec)
            + section('pipeline', 'Seller view: Foundry opportunities and Trusted Agents tagging', '', pipeline)
            + section('commercials', 'Commercials: Foundry Go Big and AI Flex Plan', 'Internal. Win the workload with Go Big, win the commitment with AI Flex Plan, read for this account.', commercials)
            + section('motion', 'Next moves and the motion', '', motion)
            + section('guardrails', 'Guardrails for this conversation', 'Internal.', guard)
            + section('sources', 'Sources and gaps', '', sources))

    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(cname)} · Trusted Agents 3D Experience · Seller prep guide (Microsoft Confidential)</title><style>{CSS}{GS.CSS_EXTRA}</style></head>
<body><div class="topconf">Microsoft Confidential · internal seller prep · do not share with the customer</div>{head}<div class="wrap">{nav}<main>{body}</main></div>
<script>{JS}</script></body></html>'''
    summary = {'sections': [k for k, _ in nav_items], 'beats': len(beats), 'lenses': [(l['key'], len(l['beats']), l.get('minutes')) for l in lenses],
               'useCases': len(ucs), 'chosen': (chosen or {}).get('name'), 'topFoundry': len(opp.get('top') or []), 'discussions': len(disc),
               'valueFramed': sum(1 for u in ucs if not GS.uc_missing(u)), 'ip': [r['key'] for r in recs],
               'goBig': ((acc.get('commercials') or {}).get('goBig') or {}).get('fit'), 'aiFlexPlan': ((acc.get('commercials') or {}).get('flex') or {}).get('fit'),
               'platforms': [p['key'] for p in acc.get('platforms') or []]}
    return page, summary, warnings


CSS = r'''
:root{--ink:#1f1a33;--mut:#5b5670;--acc:#5b3fd1;--deep:#2e1678;--line:#e3ddf6;--soft:#f6f4fd;--ok:#0f7f5f;--warn:#a35a00;--bad:#b42318}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:'Segoe UI',Segoe,Helvetica,Arial,sans-serif;color:var(--ink);background:#fbfaff;font-size:14.5px;line-height:1.5}
.topconf{background:#7a1f1f;color:#fff;text-align:center;font-size:12px;font-weight:700;letter-spacing:.4px;padding:4px}
.band{background:linear-gradient(120deg,#2e1678,#4a2bb3);color:#fff;display:flex;gap:24px;justify-content:space-between;padding:22px 30px}
.band h1{margin:4px 0 2px;font-size:28px}.eyebrow{font-size:11.5px;letter-spacing:2px;text-transform:uppercase;color:#cbbff7;font-weight:700}
.hsub{color:#e4ddff;font-size:13.5px}.chips{margin-top:10px;display:flex;flex-wrap:wrap;gap:6px}
.conf{max-width:330px;font-size:12px;color:#e4ddff;display:flex;flex-direction:column;gap:4px;border-left:1px solid rgba(255,255,255,.25);padding-left:16px}.conf b{color:#fff;font-size:13px}
.chip{display:inline-block;padding:1px 9px;border-radius:999px;font-size:11.5px;font-weight:600;background:#efeafd;color:var(--deep);border:1px solid #ddd3fb;white-space:nowrap}
.band .chip{background:rgba(255,255,255,.14);color:#fff;border-color:rgba(255,255,255,.3)}.band .chip.arch{background:#fff;color:var(--deep)}
.chip.ok{background:#e3f6ee;color:var(--ok);border-color:#bfe8d6}.chip.warn{background:#fff3e0;color:var(--warn);border-color:#f7d9a8}.chip.soft{background:#f3f1fa;color:var(--mut);border-color:#e6e1f5}
.chip.high{background:#e3f6ee;color:var(--ok);border-color:#bfe8d6}.chip.emerging{background:#fff6dd;color:#8a6200;border-color:#f1dc9a}.chip.low{background:#f3f1fa;color:var(--mut)}
.chip.lead{background:#5b3fd1;color:#fff;border-color:#5b3fd1}.chip.support{background:#e9e3ff;color:var(--deep)}.chip.later{background:#f3f1fa;color:var(--mut)}
.chip.st.lead{background:#5b3fd1;color:#fff}.chip.st.coexist{background:#dff3f0;color:#0f6f63;border-color:#bfe5df}.chip.st.discover{background:#fff3e0;color:var(--warn)}
.chip.ln{background:#fff;font-weight:600;font-size:10.5px}
.wrap{display:grid;grid-template-columns:230px 1fr;gap:24px;max-width:1360px;margin:0 auto;padding:20px 24px 60px}
nav.side{position:sticky;top:12px;align-self:start;display:flex;flex-direction:column;gap:2px;font-size:13px}
nav.side .nt{font-size:11px;letter-spacing:1.5px;text-transform:uppercase;color:var(--mut);font-weight:700;margin:2px 0 6px}
nav.side a{color:var(--ink);text-decoration:none;padding:5px 10px;border-radius:8px}nav.side a:hover,nav.side a.on{background:#efeafd;color:var(--deep)}
main{min-width:0}.sec{background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px 24px;margin-bottom:18px}
.sec h2{margin:0 0 4px;font-size:20px;color:var(--deep)}.sec h3{margin:18px 0 8px;font-size:15px;color:var(--deep)}.lede{margin:0 0 14px;color:var(--mut)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:14px}.card{border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:var(--soft)}
.card.hero{background:linear-gradient(160deg,#f4f0ff,#fff)}.k{font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:var(--acc);font-weight:700;margin-bottom:4px}
.big{font-size:17px;font-weight:600;margin:2px 0 10px}.kv{display:grid;gap:8px}.kv span,.kv3 span{display:block;font-size:11.5px;color:var(--mut)}.kv i{display:block;color:var(--mut);font-style:normal;font-size:13px}
.kv3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:8px 0}
.quote{font-size:16px;font-weight:600;color:var(--deep);margin:4px 0 8px}.say{margin:4px 0}.mut{color:var(--mut);font-size:12.5px}.note{color:var(--mut);font-size:12px;margin-top:10px}
.tight{margin:4px 0;padding-left:20px}.tight li{margin:3px 0}
table.t{width:100%;border-collapse:collapse;font-size:13px;margin:6px 0}table.t th{text-align:left;font-size:11.5px;color:var(--mut);font-weight:700;border-bottom:1px solid var(--line);padding:6px 8px;background:#faf9fe}
table.t td{border-bottom:1px solid #f0edf8;padding:7px 8px;vertical-align:top}.num{text-align:right;white-space:nowrap}tr.sub td{color:var(--mut);font-size:12px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:12px}
.tile{border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:#fff;position:relative}.tile.high{border-top:4px solid #19a07a}.tile.emerging{border-top:4px solid #e0b13a}.tile.low{border-top:4px solid #cfc8e6}
.tl{font-weight:700}.tw{font-size:11.5px;color:var(--mut)}.tv{font-size:24px;font-weight:700;color:var(--deep);margin:4px 0}.ts{font-size:12px;color:var(--mut);min-height:32px}
.tlv{display:flex;justify-content:space-between;align-items:center;margin-top:6px}.src{font-size:10.5px;color:#9a94b0}
.spk{display:block}.spk .sl{fill:none;stroke:#5b3fd1;stroke-width:2}.spk .sa{fill:#ebe5ff}.spk .sd{fill:#5b3fd1}
.callout{border-left:4px solid var(--acc);background:#f4f1fd;border-radius:8px;padding:10px 14px;margin:12px 0}.callout.warn{border-color:#e0a030;background:#fff8ec}.callout.ok{border-color:#19a07a;background:#effaf5}
details{margin:8px 0}summary{cursor:pointer;color:var(--deep);font-weight:600}
.acts{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.act{border:1px solid var(--line);border-radius:10px;padding:10px 12px}.act.lead{border-color:#b9a9f5;background:#f8f5ff}
.ah{display:flex;gap:8px;align-items:center;margin-bottom:4px}.an{font-size:11px;font-weight:700;color:var(--acc)}
.ucs{display:grid;gap:12px}.uc{border:1px solid var(--line);border-radius:12px;padding:12px 16px}.uc.chosen{border:2px solid var(--acc);background:#fbf9ff}
.uh{display:flex;gap:10px;align-items:center;margin-bottom:6px}.un{width:24px;height:24px;border-radius:12px;background:var(--acc);color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:12px;font-weight:700}
.ev{list-style:none;padding:0;margin:4px 0}.ev li{margin:4px 0;font-size:13px}
.disc{list-style:none;padding:0}.disc li{border-bottom:1px solid #f0edf8;padding:8px 0}.disc p{margin:4px 0}
.copybox{position:relative;margin:8px 0}.copybox pre{background:#f6f4fd;border:1px solid var(--line);border-radius:8px;padding:10px 12px;white-space:pre-wrap;font-family:Consolas,monospace;font-size:12.5px;margin:0}
button.cp{margin-top:6px;border:1px solid var(--acc);background:#fff;color:var(--acc);border-radius:8px;padding:5px 12px;font-weight:600;cursor:pointer}button.cp.done{background:var(--acc);color:#fff}
table.opp a{color:var(--deep);font-weight:600;text-decoration:none}
kbd{border:1px solid #cfc8e6;border-bottom-width:2px;border-radius:4px;padding:0 5px;font-family:Consolas,monospace;font-size:12px;background:#fff}
.lbar{position:sticky;top:0;z-index:2;background:#fff;padding:8px 0;display:flex;flex-wrap:wrap;gap:6px;align-items:center;border-bottom:1px solid var(--line)}
.lbar>span{font-size:12px;color:var(--mut);margin-right:4px}button.lb{border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 12px;cursor:pointer;font-size:12.5px}
button.lb span{color:var(--mut);font-size:11px}button.lb.on{background:var(--acc);border-color:var(--acc);color:#fff}button.lb.on span{color:#e4ddff}
.ag{margin:18px 0 6px;padding:8px 12px;background:#2e1678;color:#fff;border-radius:10px}.agt{font-weight:700}.agq{font-size:12.5px;color:#e4ddff}.agq i{color:#fff}
.ag .chip{background:#fff;color:var(--deep)}
.beat{border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:8px 0}.bh{display:flex;gap:10px;align-items:flex-start}
.bn{min-width:26px;height:26px;border-radius:13px;background:#efeafd;color:var(--deep);font-weight:700;display:inline-flex;align-items:center;justify-content:center;font-size:12px}
.be{font-size:10.5px;letter-spacing:1.2px;text-transform:uppercase;color:var(--acc);font-weight:700}.beat h4{margin:1px 0 0;font-size:15px}
.bl{margin-left:auto;display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end;max-width:40%}.bb{margin:6px 0;color:#3a3452}
.row{display:grid;grid-template-columns:96px 1fr;gap:10px;margin:5px 0;font-size:13.5px}.lbl{font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--mut);font-weight:700;padding-top:2px}
.nt{background:#f6f4fd;border-radius:6px;padding:4px 8px;font-size:12.5px}
.dq li{margin:6px 0}.moves li{margin:7px 0}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.step{border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.sk{font-size:11px;font-weight:700;color:var(--acc);letter-spacing:1.5px}.stt{font-weight:600}
@media (max-width:980px){.wrap{grid-template-columns:1fr}nav.side{display:none}.grid2,.tiles,.acts,.steps,.kv3{grid-template-columns:1fr}}
@media print{nav.side,.lbar,button.cp{display:none}.wrap{display:block}.sec{break-inside:avoid-page}.beat{break-inside:avoid}}
'''

JS = r'''
(function(){
  var lb=[].slice.call(document.querySelectorAll('button.lb')), beats=[].slice.call(document.querySelectorAll('article.beat'));
  function setLens(k){
    lb.forEach(function(b){b.classList.toggle('on', b.getAttribute('data-lens')===k);});
    beats.forEach(function(a){
      var inl=(' '+a.getAttribute('data-lenses')+' ').indexOf(' '+k+' ')>=0; a.hidden=!inl;
      if(inl){var n=a.getAttribute('data-n-'+k); if(n) a.querySelector('.bn').textContent=n;}
      [].slice.call(a.querySelectorAll('.say,.nt')).forEach(function(p){p.hidden=!p.classList.contains('t-'+k);});
    });
    [].slice.call(document.querySelectorAll('.ag')).forEach(function(g){
      var n=g.nextElementSibling, any=false; while(n && !n.classList.contains('ag')){ if(n.tagName==='ARTICLE' && !n.hidden) any=true; n=n.nextElementSibling; }
      g.hidden=!any;
    });
  }
  lb.forEach(function(b){b.addEventListener('click',function(){setLens(b.getAttribute('data-lens'));});});
  [].slice.call(document.querySelectorAll('button.cp')).forEach(function(b){
    b.addEventListener('click',function(){
      var t=document.getElementById(b.getAttribute('data-copy')).textContent;
      function ok(){b.classList.add('done');var o=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=o;b.classList.remove('done');},1600);}
      if(navigator.clipboard){navigator.clipboard.writeText(t).then(ok,function(){fallback(t);ok();});}else{fallback(t);ok();}
    });
  });
  function fallback(t){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy');}catch(e){}document.body.removeChild(a);}
  var links=[].slice.call(document.querySelectorAll('nav.side a')), secs=links.map(function(a){return document.querySelector(a.getAttribute('href'));});
  window.addEventListener('scroll',function(){var y=window.scrollY+120,cur=0;secs.forEach(function(s,i){if(s&&s.offsetTop<=y)cur=i;});links.forEach(function(a,i){a.classList.toggle('on',i===cur);});});
})();
'''




def brief_to_account(brief):
    """Adapt Skill 1 engagement-brief.json (2.0-vnext) into the account structure build() expects."""
    acc = brief.get('account') or {}
    land = brief.get('landscape') or {}
    ctx = brief.get('contextSummary') or {}
    pos = brief.get('positioning') or {}
    cands = brief.get('candidateUseCases') or []
    arch = land.get('archetype') or {}
    pw = land.get('pathway') or {}
    ucs = []
    for u in cands:
        hm = u.get('heroMetric') or {}
        ucs.append({
            'id': u.get('id'),
            'name': u.get('title'),
            'decision': u.get('dailyDecision'),
            'person': u.get('persona'),
            'agent': u.get('agentName'),
            'hero': {'label': hm.get('label', ''), 'before': hm.get('before', ''), 'after': hm.get('after', '')},
            'platforms': u.get('platforms') or [],
            'whyThem': u.get('whyThem') or u.get('businessOutcome') or '',
            'why': u.get('technicalOutcome') or '',
            'positioning': u.get('whyThem') or '',
            'valueHypothesis': u.get('businessOutcome') or '',
            'valueMap': u.get('valueMap') or [],
            'evidence': u.get('evidence') or [],
            'chosen': bool(u.get('selected')),
            'chosenBy': 'user' if u.get('selected') else '',
        })
    acts_pos = []
    for a_ in pos.get('recommendedActs') or []:
        acts_pos.append({'n': a_.get('act'), 'name': a_.get('name'), 'emph': a_.get('emphasis', 'Support'), 'why': a_.get('why') or [], 'beats': []})
    top_opps = []
    for idx, o in enumerate(ctx.get('activeOpportunities') or [], 1):
        top_opps.append({'rank': idx, 'number': o.get('number', ''), 'name': o.get('name', ''), 'stage': o.get('stage', ''),
                         'foundry': o.get('foundry', 0), 'total': o.get('total', 0), 'taTagged': bool(o.get('taTagged')),
                         'hostedAgents': any('hosted' in str(w).lower() for w in (o.get('workloads') or [])),
                         'programs': ['AI Apps GBB | Trusted Agents'] if o.get('taTagged') else []})
    return {
        'customer': acc.get('customer') or '',
        'slug': acc.get('slug') or '',
        'account': {'name': acc.get('customer') or '', 'industry': acc.get('industry') or '', 'vertical': acc.get('vertical') or ''},
        'closedThrough': (brief.get('generatedAt') or '')[:10],
        'classification': {'label': arch.get('label') or 'Context-inferred', 'tier': arch.get('tier') or '', 'lead': land.get('narrativeLead') or '',
                           'frontDoor': land.get('frontDoor') or {}, 'pathway': pw, 'narrative': arch.get('label') or ''},
        'positioning': {'leadLine': pos.get('leadLine') or '', 'talk': pos.get('talkTrack60s') or '',
                        'layers': pos.get('competeStances') or [], 'acts': acts_pos, 'discovery': [], 'objections': [], 'moves': [], 'motion': [],
                        'guardrails': ['Keep this seller prep guide internal (Microsoft Confidential). Never share it with customers.'], 'ip': []},
        'estate': {'months': [], 'rows': []},
        'useCases': ucs,
        'discussions': [],
        'opportunities': {'top': top_opps, 'counts': {'foundry': len(top_opps), 'taTagged': sum(1 for o in top_opps if o['taTagged'])},
                          'tagging': {'program': 'AI Apps GBB | Trusted Agents', 'asOf': (brief.get('generatedAt') or '')[:10]}},
        'commercials': {'goBig': {'fit': 'Good', 'why': ['Confirm active Foundry pipeline and model workloads in discovery.'], 'levers': []},
                        'flex': {'fit': 'Good', 'why': ['Confirm MACC / MCA-E renewal timeline with AE and CE.'], 'path': 'renewal', 'workloads': [], 'questions': []}},
        'sources': [{'name': s_, 'what': 'Synthesized in Skill 1 engagement-brief.json', 'asOf': (brief.get('generatedAt') or '')[:10]} for s_ in (ctx.get('sourcesUsed') or [])],
        'gaps': ctx.get('openQuestions') or [],
    }


def check_guide_html(path):
    """Static verification of a built seller prep guide HTML file."""
    errors = []
    if not os.path.isfile(path):
        return {'ok': False, 'errors': [f'guide not found: {path}']}
    txt = open(path, encoding='utf-8', errors='replace').read()
    required = ['glance', 'estate', 'position', 'usecases', 'discussions', 'run', 'walk', 'hosting', 'gateway', 'compete', 'databricks',
                'discovery', 'objections', 'ip', 'pipeline', 'commercials', 'motion', 'guardrails', 'sources']
    missing = [s for s in required if f'id="{s}"' not in txt]
    if missing:
        errors.append('missing sections: ' + ', '.join(missing))
    if 'Microsoft Confidential' not in txt:
        errors.append('missing Microsoft Confidential header')
    if re.search(r'Cloud\s*PC|Windows\s*365', txt, re.I):
        errors.append('dropped hosting option (Cloud PC / Windows 365) found')
    return {'ok': not errors, 'file': path, 'bytes': os.path.getsize(path), 'sections': len(required) - len(missing), 'errors': errors}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--spec', default=None)
    ap.add_argument('--data', default=None)
    ap.add_argument('--account', default=None)
    ap.add_argument('--brief', default=None, help='Skill 1 engagement-brief.json (alternative to --account)')
    ap.add_argument('--out-dir', default=None)
    ap.add_argument('--experience', default=None, help='the 3D experience file name the guide tells the seller to open')
    ap.add_argument('--check-guide', default=None, metavar='HTML', help='verify an existing seller prep guide HTML file')
    a = ap.parse_args()
    if a.check_guide:
        rep = check_guide_html(a.check_guide)
        print(json.dumps(rep, indent=1, ensure_ascii=False))
        return 0 if rep['ok'] else 1
    if not (a.spec and a.data and (a.account or a.brief) and a.out_dir):
        ap.error('--spec, --data, --out-dir, and either --account or --brief are required (or use --check-guide FILE)')
    missing = [p for p in (a.spec, a.data, a.account or a.brief) if not os.path.isfile(p)]
    if missing:
        print(json.dumps({'ok': False, 'errors': [f'file not found: {p}' for p in missing],
                          'next': 'The guide reads three files: the spec, the <slug>-x3d-data.json that ta3dx_build.py writes with --data, and the account.json '
                                  'that ta3dx_account.py writes. Run those steps first, then this one again. Never write the guide by hand.'}, indent=1))
        return 2
    ld = lambda p: json.load(open(p, encoding='utf-8'))
    data = ld(a.data)
    acc = ld(a.account) if a.account else brief_to_account(ld(a.brief))
    try:                                                              # the same forgiving read the experience build uses
        import ta3dx_spec as speclib
        spec, _ = speclib.load_tolerant(a.spec)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'icons.json'), encoding='utf-8') as f:
            spec, _ = speclib.prepare(spec, json.load(f))
    except ImportError:
        spec = ld(a.spec)
    slug = acc.get('slug') or (spec.get('customer') or {}).get('slug') or os.path.basename(a.data).replace('-x3d-data.json', '')
    exp = a.experience or f'{slug}-trusted-agents-3d-experience.html'
    today = datetime.date.today().strftime('%d %b %Y').lstrip('0')
    page, summary, warnings = build(spec, data, acc, exp, today)
    os.makedirs(a.out_dir, exist_ok=True)
    fp = os.path.join(a.out_dir, f'{slug}-trusted-agents-3d-prep-guide.html')
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(page)
    print(json.dumps(dict(summary, ok=True, file=fp, bytes=os.path.getsize(fp), warnings=warnings), indent=1, ensure_ascii=False))


if __name__ == '__main__':
    try:
        import ta3dx_spec as _speclib
    except ImportError:
        sys.exit(main())
    sys.exit(_speclib.run_guarded(main, 'the prep guide build',
                                  'Check the three input files (the spec, the x3d-data.json from ta3dx_build.py --data, the account.json from '
                                  'ta3dx_account.py), rebuild the one that is wrong and run this again. Never write the guide by hand.'))

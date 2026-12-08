#!/usr/bin/env python3
"""Microsoft IQ account positioning (the microsoft-iq-account-positioning skill): one account, read only.

The propensity view's sources and rules (scripts/miq_lib and scripts/miq_build.py, copied unchanged from the
microsoft-iq-propensity-builder skill) applied to one account, plus the seller's own Work IQ context, in an internal brief
(HTML, Microsoft Confidential) and account-brief.json, the hand-off to microsoft-iq-field-experience-builder.

  python account.py resolve  --run <run> --name "<account>" [--tpid <tpid>]   find the account (TPID) in MSX Insights
  python account.py pull     --run <run> [--tpid <tpid>]                      its usage across services (rerun on exit 3)
  python account.py programs --run <run>                                      optional: Microsoft IQ program tags and MSX accounts
  python account.py build    --run <run> [--date YYYY-MM-DD] [--peer-page <propensity data.json>]
  python account.py check    <account-brief.json>
  python account.py report   <account-brief.json> [<out.html>]
  python account.py verify-html <brief.html> [--shots <folder>]

Sign-in for resolve, pull and programs: --auth auto|wam|azcli|browser|device|token (default auto: a token in the environment,
the Windows sign-in, Azure CLI, then a browser), --mode mcp|rest|exchange (default mcp: the Fabric Power BI MCP endpoint, Read
access to each semantic model is enough). Everything is read only; nothing is written anywhere but the run folder.
Cowork: copy this file to .aether/scripts/account.py and run it with the script runner and
{"lib": "<skill>/scripts", "run": "<run>", "cmd": "resolve" | "pull", "name": "<account>", "tpid": <tpid>}.
Exit codes: 0 done, 1 check problems, 2 usage, 3 paused (run again with the same arguments), 4 stopped (`why` says what to
settle), 5 failed, 6 several accounts match (ask which one, then pass --tpid)."""
import argparse
import collections
import datetime
import hashlib
import html
import json
import math
import os
import re
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ASSETS = os.path.join(SKILL, 'assets')
KIND = 'microsoft-iq-account-brief'
SCHEMA_VERSION = 1
BUILDER = 'microsoft-iq-field-experience-builder'
STEPS1 = ['models', 'period', 'flags', 'acr', 'pipeline', 'cstudio', 'cat', 'signals', 'fadopt', 'mwork', 'pbicop', 'ghub']
NORM1 = ['models', 'period', 'flags', 'acr', 'pipeline', 'cs', 'cat', 'signals', 'fadopt', 'mwork', 'pbicop', 'ghub']
IQN = {'work': 'Work IQ', 'fabric': 'Fabric IQ', 'foundry': 'Foundry IQ', 'web': 'Web IQ'}
IQV = {'work': 'var(--iqw)', 'fabric': 'var(--iqb)', 'foundry': 'var(--iqk)', 'web': 'var(--iqx)'}
IQ_KEYS = ('work', 'fabric', 'foundry', 'web')
LK = ('W', 'B', 'K', 'X', 'A')
OPEN = ('On Track', 'At Risk', 'Blocked')
# what counts as IQ pipeline, as the propensity view's Method tab says it (scripts/miq_build.py notes); the brief carries it in
# positioning.pipeline.note, and microsoft-iq-use-case-explorer shows it when Work IQ is selected
PIPE_NOTE = ('IQ pipeline is the Foundry, Fabric and Databricks milestones whose workload names an IQ layer (the IQ map of '
             'microsoft-iq-account-positioning). Work IQ milestones sit with Modern Work, outside CAIP, so they are not counted.')
EXPERIENCES = ('console', 'copilot', 'teams', 'website', 'voice')
RUNTIMES = ('prompt', 'hosted', 'copilot-studio')
SENSITIVE = re.compile(r'\bHR\b|(?i:human resources|medical|diagnos|health condition|sick leave|disabilit|lawsuit|litigation|privileged|'
                       r'attorney|legal hold|salary|salaries|compensation|bonus|layoff|termination|disciplinary|performance review|'
                       r'harass|grievance|pregnan|divorce|immigration|visa status)')


def lib(path=None):
    p = path or HERE
    if p not in sys.path:
        sys.path.insert(0, p)


_KIT = None


def kit():
    global _KIT
    if _KIT is None:
        _KIT = json.load(open(os.path.join(ASSETS, 'kit.json'), encoding='utf-8'))
    return _KIT


# ------------------------------------------------------------------------------------------ formatting (as the propensity pages)
def nz(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else 0


def jr(x):
    """Math.round: halves toward +infinity."""
    return int(math.floor(nz(x) + 0.5))


def fn(v):
    return '{:,}'.format(jr(v))


def fm(v):
    v = nz(v)
    a = abs(v)
    if a >= 1e6:
        return '$' + re.sub(r'\.0$', '', ('%.0f' if a >= 1e7 else '%.1f') % (v / 1e6)) + 'M'
    if a >= 1e3:
        return '$' + str(jr(v / 1e3)) + 'K'
    return '$' + str(jr(v))


def fk(v):
    v = nz(v)
    a = abs(v)
    if a >= 1e9:
        return re.sub(r'\.0$', '', '%.1f' % (v / 1e9)) + 'B'
    if a >= 1e6:
        return str(jr(v / 1e6)) + 'M'
    return fn(v)


def pc(v):
    p = nz(v) * 100
    return (str(jr(p)) if p >= 10 or p == 0 else re.sub(r'\.0$', '', '%.1f' % (math.floor(p * 10 + 0.5) / 10))) + '%'


def join(a):
    a = [x for x in a if x]
    if len(a) <= 1:
        return a[0] if a else ''
    return ', '.join(a[:-1]) + ' and ' + a[-1]


def plural(n, w):
    return fn(n) + ' ' + w + ('' if jr(n) == 1 else 's')


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', str(s or '').lower()).strip('-')


def save_json(path, obj):
    open(path, 'w', encoding='utf-8').write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')


# ------------------------------------------------------------------------------------------ runtimes: the Copilot app and Cowork
class Log(object):
    def __init__(self, run):
        os.makedirs(run, exist_ok=True)
        self.f = open(os.path.join(run, 'pull.log'), 'a', encoding='utf-8')

    def __call__(self, msg, *args):
        try:
            line = (msg % args) if args else str(msg)
        except Exception:
            line = '%s %s' % (msg, args)
        line = time.strftime('%H:%M:%S ') + line
        try:
            print(line, file=sys.stderr)
        except Exception:
            print(line.encode('ascii', 'replace').decode('ascii'), file=sys.stderr)
        self.f.write(line + '\n')
        self.f.flush()


def local_ctx(a, log):
    """The pull context on this machine: the propensity view's local runtime, without the directory (no people are read)."""
    lib()
    from miq_lib import steps, local_tools as L
    args = {'kind': 'account', 'scope': a.name or a.tpid or 'account', 'force': list(a.force or []), 'ignore_schema': bool(a.ignore_schema),
            'no_photos': True}
    tools = L.LocalTools(a.run, mode=a.mode, auth=a.auth, tenant=a.tenant, directory=False, log=log, login_hint=a.login_hint,
                         auth_timeout=a.auth_timeout)
    if a.mode in ('rest', 'mcp'):
        tools.tokens.get(L.FABRIC_SCOPE if a.mode == 'mcp' else L.PBI_SCOPE)      # sign in once, up front, so a failure is plain
    ctx = steps.Ctx(tools, log, a.run, args)
    ctx.P = L.McpPBI(tools, log, models=steps.MODELS) if a.mode == 'mcp' else L.LocalPBI(tools, log, models=steps.MODELS, mode=a.mode)
    return ctx, tools


# ------------------------------------------------------------------------------------------ resolve: name -> TPID
LEGAL = re.compile(r'(?:,?\s+(?:inc|incorporated|corp|corporation|co|company|llc|l\.l\.c|lp|ltd|limited|plc|ag|sa|nv|gmbh|group|holdings?)\.?)+$', re.I)


def norm_name(s):
    s = LEGAL.sub('', str(s or '').strip())
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9&]+', ' ', s.lower())).strip()


def q_resolve(text):
    """MSX Insights (AzureBlueParadox) accounts whose top parent name contains the text (case-insensitive), at most 60."""
    cols = ', '.join("'DimCustomer'[%s]" % c for c in ('TPID', 'TPAccountName', 'FieldAccountabilityUnit', 'ATUName', 'SalesTerritory', 'FieldSegment'))
    lit = '"' + str(text).replace('"', '""') + '"'
    return ("EVALUATE TOPN(60, SUMMARIZECOLUMNS(%s, FILTER(ALL('DimCustomer'[TPAccountName]), CONTAINSSTRING('DimCustomer'[TPAccountName], %s)), "
            "\"n\", COUNTROWS('DimCustomer')), 'DimCustomer'[TPAccountName], ASC)" % (cols, lit))


def _segw(s):
    """Managed segments first: Strategic, then Major, then Corporate, then SMB and Elevate, then the rest."""
    s = str(s or '').lower()
    return 0 if 'strategic' in s else 1 if 'major' in s else 2 if 'corporate' in s else 3 if ('smb' in s or 'elevate' in s or 'sme&c' in s) else 4


def _rank(cands, text):
    t = norm_name(text)

    def score(c):
        n = norm_name(c['name'])
        return (0 if n == t else 1 if n.startswith(t) else 2 if re.search(r'\b' + re.escape(t) + r'\b', n) else 3, _segw(c.get('segment')), len(n), c['name'])
    return sorted(cands, key=score)


def _pick(c, acc, how, text, others=0):
    if c.has('roster'):
        old = c.load('roster')['accounts'][0]
        if str(old['tpid']) != str(acc['tpid']):
            return {'status': 'stopped', 'why': 'This run folder already holds %s (TPID %s). Use a new run folder for %s.' % (old['name'], old['tpid'], acc['name'])}
    nm = acc['name']
    scope = {'kind': 'account', 'input': text, 'value': acc['tpid'], 'label': nm, 'long': nm + ' (one account)', 'all': nm, 'allUp': nm,
             'file': nm, 'resolvedFrom': how, 'others': others}
    c.save('roster', {'scope': scope, 'accounts': [acc], 'ouList': {}})
    return {'status': 'resolved', 'how': how, 'account': {k: acc.get(k) for k in ('tpid', 'name', 'ou', 'segment', 'atu')}, 'otherMatches': others}


def do_resolve(c, text, tpid=None):
    """-> resolved (roster written), choose (several match: candidates), or stopped."""
    lib()
    from miq_lib import team_recipe as T
    abp = c.ds('abp')
    if tpid:
        t = str(int(str(tpid).strip()))
        rows, _ = c.P.run_chunked(abp, lambda ch: T.Q_ROSTER_TPIDS(ch), [t], 1, c.raw('resolve'), 'tp')
        found = [x for x in T.parse_roster(rows) if str(x['tpid']) == t]
        if not found:
            return {'status': 'stopped', 'why': 'TPID %s is not in MSX Insights (AzureBlueParadox) as this person can see it.' % t}
        return _pick(c, found[0], 'tpid', t)
    text = str(text or '').strip()
    if len(text) < 2:
        return {'status': 'stopped', 'why': 'Give the account name (two characters or more) or its TPID.'}
    terms = [text]
    words = sorted((w for w in norm_name(text).split() if len(w) >= 4), key=len, reverse=True)
    if words and words[0] != norm_name(text):
        terms.append(words[0])
    cands, used = [], text
    for term in terms:
        tag = 'resolve_' + hashlib.sha1(term.lower().encode('utf-8')).hexdigest()[:12]
        got, _ = c.P.run_jobs(abp, [c.fixed(tag, q_resolve(term), 'resolve', term)], c.raw('resolve'))
        cands, used = T.parse_roster(got[tag]), term
        if cands:
            break
    seen, uniq = set(), []
    for x in _rank(cands, text):
        if x['tpid'] not in seen:
            seen.add(x['tpid'])
            uniq.append(x)
    c.save('resolve', {'query': text, 'searched': used, 'candidates': uniq[:25], 'more': max(0, len(uniq) - 25)})
    if not uniq:
        return {'status': 'stopped', 'why': 'No account named like "%s" in MSX Insights as this person can see it. Check the spelling, try the '
                                          'top parent name, or pass --tpid.' % text}
    exact = [x for x in uniq if norm_name(x['name']) == norm_name(text)]
    if len(exact) == 1 or len(uniq) == 1:
        return _pick(c, (exact or uniq)[0], 'name', text, len(uniq) - 1)
    # one Strategic or Major account among smaller ones: the field means that one. Two or more managed accounts: always ask.
    managed = [x for x in uniq if _segw(x.get('segment')) <= 1]
    if not exact and len(managed) == 1 and norm_name(managed[0]['name']).startswith(norm_name(text)):
        r = _pick(c, managed[0], 'name (the only Strategic or Major account that matches)', text, len(uniq) - 1)
        if r['status'] == 'resolved':
            r['others'] = {'count': len(uniq) - 1, 'note': '%s other accounts also match "%s", none of them Strategic or Major (for example %s). Before the pull, say '
                                                           'in one line which account this is and how many others matched; if the person meant another, run resolve '
                                                           'again in a new run folder with --tpid.' % (
                len(uniq) - 1, text, ', '.join(['%s (%s)' % (x['name'], x['tpid']) for x in uniq if x is not managed[0]][:4]))}
        return r
    return {'status': 'choose', 'why': 'Several accounts match "%s": ask which one, then run resolve again with --tpid.' % text,
            'candidates': [{k: x.get(k) for k in ('tpid', 'name', 'ou', 'segment', 'atu')} for x in uniq[:12]], 'more': max(0, len(uniq) - 12)}


def do_pull(c, args):
    """Run the propensity view's steps for the one account in the roster. -> the run_steps result."""
    t = args.get('tpid')
    if t and not (c.has('roster') and str(c.load('roster')['accounts'][0]['tpid']) == str(int(str(t)))):
        r = do_resolve(c, str(t), tpid=t)
        if r['status'] != 'resolved':
            return r
    if not c.has('roster'):
        return {'status': 'stopped', 'why': 'Resolve the account first (resolve --name "<account>"), or pass --tpid.'}
    lib()
    from miq_lib import steps
    res = steps.run_steps(c, only=STEPS1, force=tuple(args.get('force') or ()), budget=int(args.get('budget') or 3000))
    left = [s for s, n in zip(STEPS1, NORM1) if not c.has(n)]
    if res.get('status') == 'partial' and not left:
        res['status'] = 'complete'
        res.pop('missing', None)
    res['account'] = {k: c.load('roster')['accounts'][0].get(k) for k in ('tpid', 'name', 'ou', 'segment')}
    meta_p = c.path('pull-meta')
    meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {'calls': 0, 'seconds': 0, 'runs': 0}
    meta.update({'calls': meta.get('calls', 0) + (res.get('calls') or 0), 'seconds': meta.get('seconds', 0) + (res.get('seconds') or 0),
                 'runs': meta.get('runs', 0) + 1, 'last': time.strftime('%Y-%m-%dT%H:%M:%S'), 'host': args.get('host') or '', 'mode': args.get('mode') or '',
                 'auth': args.get('auth_how') or meta.get('auth') or ''})
    c.save('pull-meta', meta)
    return res
# ------------------------------------------------------------------------------------------ programs: MSX, read only (Copilot app)
MSX_ORG = 'https://microsoftsales.crm.dynamics.com'
FV = '@OData.Community.Display.V1.FormattedValue'
# kind, entity, entity set, id, link table to msp_salesprogram, account lookup (as scripts/miq_programs_local.py of the propensity skill)
MSX_KINDS = (
    ('opportunity', 'opportunity', 'opportunities', 'opportunityid', 'msp_opportunitysalesprograms', 'parentaccountid'),
    ('milestone', 'msp_engagementmilestone', 'msp_engagementmilestones', 'msp_engagementmilestoneid', 'msp_msp_engagementmilestone_msp_salesprogra', 'msp_parentaccount'),
    ('engagement', 'msp_engagement', 'msp_engagements', 'msp_engagementid', 'msp_engagement_msp_salesprogram', 'msp_accountid'))
DEAD = re.compile(r'cancel|lost|duplicate|hygiene|disqualif', re.I)


def _live(kind, state, status):
    if kind == 'opportunity':
        return state in (0, 1)
    if DEAD.search(status or ''):
        return False
    if kind == 'engagement':
        return state == 0 or bool(re.search(r'complet', status or '', re.I))
    return True


def do_programs(a, log):
    """The account's live records on the Microsoft IQ sales programs (assets/kit.json programs) and its MSX accounts. Writes
    norm/programs.json and tags.json (the build reads both). Soft: a refusal is recorded and the brief says not collected."""
    import requests
    lib()
    from miq_lib import local_tools as L
    nd = os.path.join(a.run, 'norm')
    if os.path.exists(os.path.join(nd, 'fixture.json')):
        return {'status': 'stopped', 'why': 'This run folder is a fictional example: no MSX reads.'}
    if not os.path.exists(os.path.join(nd, 'roster.json')):
        return {'status': 'stopped', 'why': 'Resolve and pull the account first.'}
    acc = json.load(open(os.path.join(nd, 'roster.json'), encoding='utf-8'))['accounts'][0]
    tp = str(acc['tpid'])
    tok = L.Tokens(auth=a.auth, tenant=a.tenant, log=log, timeout=a.auth_timeout, login_hint=a.login_hint)
    calls = [0]

    def get(path, params=None):
        for k in range(3):
            h = {'Authorization': 'Bearer ' + tok.get(MSX_ORG + '/.default'), 'Accept': 'application/json', 'OData-MaxVersion': '4.0',
                 'OData-Version': '4.0', 'Prefer': 'odata.include-annotations="*"'}
            try:
                r = requests.get(MSX_ORG + '/api/data/v9.2/' + path, headers=h, params=params, timeout=180)
            except requests.exceptions.RequestException as e:
                if k < 2:
                    time.sleep(10 * (k + 1))
                    continue
                raise RuntimeError('MSX did not answer: %s' % str(e)[:300])
            calls[0] += 1
            if r.status_code in (429, 500, 502, 503, 504) and k < 2:
                time.sleep(min(60, int(r.headers.get('Retry-After') or 10 * (k + 1))))
                continue
            if r.status_code in (401, 403):
                raise PermissionError('MSX refused the request (%d)' % r.status_code)
            if r.status_code >= 400:
                raise RuntimeError('MSX answered %d: %s' % (r.status_code, r.text[:300]))
            return r.json()
        raise RuntimeError('no answer from MSX')

    progs = kit()['programs']['programs']
    pname = {p['id'].lower(): p['name'] for p in progs}
    links, warn = [], []
    for kind, entity, eset, idattr, inter, acct in MSX_KINDS:
        try:
            nm = get("EntityDefinitions(LogicalName='%s')" % entity, {'$select': 'PrimaryNameAttribute'}).get('PrimaryNameAttribute')
            attrs = [idattr, 'statecode', 'statuscode'] + ([nm] if nm else []) + (['msp_milestonestatus'] if kind == 'milestone' else [])
            via = ('<link-entity name="opportunity" from="opportunityid" to="msp_opportunityid" link-type="outer" alias="o">'
                   '<link-entity name="account" from="accountid" to="parentaccountid" link-type="outer" alias="oa">'
                   '<attribute name="msp_mstopparentid"/></link-entity></link-entity>') if kind == 'milestone' else ''
            xml = ('<fetch version="1.0" mapping="logical" count="5000" page="{page}"><entity name="%s">%s<order attribute="%s"/>'
                   '<link-entity name="%s" from="%s" to="%s" intersect="true" link-type="inner" alias="sp">'
                   '<attribute name="msp_salesprogramid"/><filter><condition attribute="msp_salesprogramid" operator="in">%s</condition></filter>'
                   '</link-entity><link-entity name="account" from="accountid" to="%s" link-type="outer" alias="a">'
                   '<attribute name="msp_mstopparentid"/><attribute name="name"/></link-entity>%s</entity></fetch>') % (
                entity, ''.join('<attribute name="%s"/>' % x for x in attrs), idattr, inter, idattr, idattr,
                ''.join('<value>%s</value>' % p['id'] for p in progs), acct, via)
            page = 1
            while True:
                j = get(eset, {'fetchXml': xml.replace('{page}', str(page))})
                for r in j.get('value') or []:
                    t = str(r.get('a.msp_mstopparentid') or r.get('oa.msp_mstopparentid') or '').strip()
                    if t != tp:
                        continue
                    status = ' / '.join(x for x in (r.get('statecode' + FV), r.get('statuscode' + FV), r.get('msp_milestonestatus' + FV)) if x)
                    links.append({'kind': kind, 'id': r.get(idattr), 'name': r.get(nm) if nm else None, 'program': pname.get((r.get('sp.msp_salesprogramid') or '').lower(), ''),
                                  'status': status, 'live': _live(kind, r.get('statecode'), status)})
                if not j.get('@Microsoft.Dynamics.CRM.morerecords') or page >= 40:
                    break
                page += 1
        except PermissionError as e:
            warn.append('%s links not read: %s (the MSX role may not allow it)' % (kind, e))
        except Exception as e:
            warn.append('%s links not read: %s' % (kind, str(e)[:200]))
    accounts = []
    try:
        j = get('accounts', {'$select': 'accountid,name', '$filter': "msp_mstopparentid eq '%s'" % tp, '$top': '50'})
        accounts = [{'id': x.get('accountid'), 'name': x.get('name')} for x in j.get('value') or []]
    except Exception as e:
        warn.append('MSX accounts not read: %s' % str(e)[:200])
    live = sorted({x['program'] for x in links if x['live'] and x['program']})
    out = {'collected': not (len(warn) >= 4), 'tpid': tp, 'programs': live, 'links': links, 'msxAccounts': accounts, 'calls': calls[0],
           'warnings': warn, 'read': time.strftime('%Y-%m-%d'), 'how': tok.how or a.auth}
    save_json(os.path.join(nd, 'programs.json'), out)
    save_json(os.path.join(a.run, 'tags.json'), {'miq': [tp] if live else [], 'miqPrograms': {tp: ', '.join(live)} if live else {},
                                                 'note': 'Microsoft IQ program list from MSX for this account, read %s.' % out['read']})
    return {'status': 'complete', 'programs': live, 'links': len(links), 'msxAccounts': len(accounts), 'calls': calls[0], 'warnings': warn}
# ------------------------------------------------------------------------------------------ positioning: ports of assets/app.js and miq_guide.js
# of the propensity skill (openerFor, reflect, dataPath, flexPath, the overlays, the nine pattern fit tests, motionWhy). The
# classification itself is never ported: it is scripts/miq_lib/rules.py, the same code the propensity view checks its pages against.
def account_values(acc, inp):
    v = dict(inp)
    v['hind'] = (acc.get('ttd') or {}).get('hi') or 0
    v['np'] = (acc.get('fa') or {}).get('np') if acc.get('fa') else None
    return v


def pipe_of(acc):
    opn = [m for m in acc.get('ms') or [] if m.get('st') in OPEN]
    iq = [m for m in opn if m.get('iq')]
    fy = lambda m: float(m.get('fy') or 0)
    return {'n': len(iq), 'open': sum(fy(m) for m in iq), 'com': sum(fy(m) for m in iq if m.get('c') == 'Committed'),
            'nb': sum(1 for m in iq if m.get('st') == 'Blocked'), 'blk': sum(fy(m) for m in iq if m.get('st') == 'Blocked'), 'ms': iq}


def bar_strength(v, c):
    """How far each layer is toward its high bar (1.0 = at the bar). For one account this replaces the page's percentiles."""
    g = lambda k: nz(v.get(k))
    return {'W': g('seats') / c['tW'], 'B': max(g('pbiU') / c['tPB'], g('fab') / c['tF'], g('dbx') / c['tD']), 'K': g('srch') / c['tK'],
            'X': g('web') / c['tX'], 'A': max(g('fbld') / c['tA'], g('cs') / c['tCS'], g('packs') / c['tPK'], g('pub') / c['tAG'], g('agTok') / c['tAT'])}


def entry_single(k, S, v, c, RL):
    """The entry IQ. Archetypes A to E and G as the propensity rules; Emerging (F): the emerging layer closest to its high bar."""
    if k != 'F':
        return RL.entry(k, S, v, None)
    s = bar_strength(v, c)
    em = sorted((x for x in LK if S[x][1]), key=lambda x: -s[x])
    return RL.LAYER_IQ[em[0]] if em else ''


def entry_layer(e, S):
    if e == 'work':
        return 'W'
    if e == 'fabric':
        return 'B'
    if e == 'web':
        return 'X'
    return 'K' if (S['K'][0] or (not S['A'][0] and S['K'][1])) else 'A'


def data_path(v, c):
    pbi = nz(v['pbiU']) >= c['tPBE']
    if v['dbx'] >= c['tD'] and pbi:
        return 'pbidbx'
    if v['dbx'] >= c['tD']:
        return 'dbx'
    if v['fab'] >= c['tF']:
        return 'fab'
    if pbi:
        return 'pbi'
    if v['dbx'] >= 25000 and v['dbx'] >= v['fab']:
        return 'dbx'
    if v['fab'] >= 25000:
        return 'fab'
    return 'none'


def overlays(S, v, q, F, c):
    test = {'web': S['X'][1] or S['X'][0], 'dbx': v['dbx'] >= c['tD'], 'makers': F['CSH'], 'dev': v['gh'] >= c['tGH'], 'pipe': q['open'] >= c['tP']}
    return [o for o in ('web', 'dbx', 'makers', 'dev', 'pipe') if test[o]]


def flex_path(macc, renew_by):
    if not macc or not macc.get('s'):
        return 'unknown'
    if macc['s'] != 'Y':
        return 'nomacc'
    renewing = bool(macc.get('end')) and macc['end'] <= renew_by
    if 'Modern' in (macc.get('t') or ''):
        return 'renewal' if renewing else 'mcae'
    return 'renewal' if renewing else 'midterm'


def cs_text(v, last_long):
    p = []
    if v['cs'] >= 1000:
        p.append(fm(v['cs']) + ' ACR over 12 months')
    if v['packs']:
        p.append(plural(v['packs'], 'credit pack') + ' in ' + last_long)
    if v['pub']:
        p.append(fn(v['pub']) + ' published agents')
    if v['m28'] >= 1000:
        p.append(fk(v['m28']) + ' messages in 28 days')
    return ', '.join(p) or 'Copilot Studio'


def opener(k, e, S, F, v, c):
    """openerFor: the account's own evidence first, then the archetype's lead line."""
    K = kit()
    cl = {'W': ('your people', '{a}work in Copilot (' + ('wall to wall, ' if F['w2w'] else '') + fn(v['seats']) + ' seats)'),
          'B': (('your people', '{a}run the business on Power BI (' + fn(v['pbiU']) + ' monthly users)') if v['pbiU'] >= c['tPBE']
                else ('your data', '{a}runs on Azure Databricks') if v['dbx'] >= v['fab'] else ('your business data', '{a}lives in OneLake, in Fabric')),
          'K': ('your teams', '{a}run retrieval on Azure AI Search'), 'X': ('your agents', '{a}ground their answers on the web'),
          'A': (('your developers', '{a}build on Microsoft Foundry') if (v['fbld'] >= c['tA'] or (not F['CSH'] and v['fbld'] >= c['tAE']))
                else ('your makers', '{a}build agents in Copilot Studio' + (' (' + fn(v['pub']) + ' published)' if v['pub'] else '')))}
    s = bar_strength(v, c)
    first = entry_layer(e, S) if e else None
    rest = sorted((x for x in LK if x != first and S[x][0]), key=lambda x: -s[x]) + sorted((x for x in LK if x != first and not S[x][0] and S[x][1]), key=lambda x: -s[x])
    use = ([first] if first and (S[first][0] or S[first][1]) else []) + rest
    use = use[:2]
    lead = K['ARCH'][k]['lead']
    if not use:
        return lead
    c1, c2 = cl[use[0]], cl[use[1]] if len(use) > 1 else None
    txt = c1[0] + ' ' + c1[1].replace('{a}', 'already ')
    if c2:
        txt += (' and ' + c2[1].replace('{a}', '')) if c2[0] == c1[0] else (', and ' + c2[0] + ' ' + c2[1].replace('{a}', 'already '))
    cut = lead.find('. ')
    same = lambda w: ' '.join(w.lower().split()[:5])
    tail = lead[cut + 2:] if cut > 0 and same(lead) == same(txt) else lead
    return txt[:1].upper() + txt[1:] + '. ' + tail


def next_steps(k, e, S, F, v, q, dpath, ov, plays, flexW, path, c, per):
    """reflect: what to do at the account, in order, every number from the data."""
    K = kit()
    L = []
    put = lambda key, t: L.append((key, t))
    fy, last_long = per['fy'], per['lastLong']
    pen = jr(v['pen'] * 100) if v.get('pen') is not None else None
    if q['nb'] > 0:
        put('blk', plural(q['nb'], 'IQ milestone') + ' blocked (' + fm(q['blk']) + ' in ' + fy + '): clear the blocker first.')
    fab_ev = ', '.join(x for x in [fn(v['pbiU']) + ' people use Power BI every month' if v['pbiU'] else '', 'Fabric runs at ' + fm(v['fab']) + ' over 12 months' if v['fab'] >= 1000 else '',
                                   'Azure Databricks at ' + fm(v['dbx']) if v['dbx'] >= 1000 else ''] if x) or 'business data is not on record yet'
    fdy_ev = ', '.join(x for x in ['Azure AI Search runs at ' + fm(v['srch']) + ' over 12 months' if v['srch'] >= 1000 else '', 'Foundry builders at ' + fm(v['fbld']) if v['fbld'] >= 1000 else '',
                                   'Copilot Studio with ' + cs_text(v, last_long) if (v['cs'] >= 1000 or v['packs'] or v['pub']) else ''] if x) or 'the first agents are starting'
    if e == 'work':
        w = ('Copilot runs wall to wall (' + fn(v['seats']) + ' seats' + (', ' + str(pen) + '% of eligible' if pen is not None else '') + ')') if F['w2w'] else \
            (fn(v['seats']) + ' people work in Copilot' + (' (' + str(pen) + '% of ' + fn(v['elig']) + ' eligible)' if pen is not None and v['elig'] else ''))
        put('entry', 'Lead with Work IQ: ' + w + '. ' + ('Start with meeting and account preparation inside the licensed Copilot experience.' if k == 'F'
                                                        else 'Take that context into their own agents through the Work IQ API and MCP server.'))
    elif e == 'fabric':
        put('entry', 'Lead with Fabric IQ: ' + fab_ev + '. Start with the semantic model leaders trust most: Copilot answers from it today.')
    elif e == 'foundry':
        put('entry', 'Lead with Foundry IQ: ' + fdy_ev + '. ' + ('Move one retrieval pipeline to a Foundry IQ knowledge base and reuse it from a second agent.' if S['K'][1]
                                                             else 'Build one knowledge base with agentic retrieval and plug it into the agents they already build.'))
    elif e == 'web':
        put('entry', 'Lead with Web IQ: Web IQ and Grounding with Bing run at ' + fm(v['web']) + ' over 12 months. Add fresh, cited evidence to their agents, with Foundry IQ for what they already know.')
    else:
        put('entry', 'No layer of the context estate at the emerging bar yet: share aka.ms/MicrosoftIQ and route the account to partner-led or digital programs.')
    if k in ('A', 'B', 'D'):
        P = K['DPATH'].get(dpath) or K['DPATH']['none']
        nums = [fn(v['pbiU']) + ' monthly Power BI users' if v['pbiU'] else '', 'Fabric ' + fm(v['fab']) + ' a year' if v['fab'] >= 1000 else '',
                'Databricks ' + fm(v['dbx']) + ' a year' if v['dbx'] >= 1000 else '']
        nums = [x for x in nums if x]
        put('dp', 'Data path: ' + P['t'] + (' (' + ', '.join(nums) + ')' if nums else '') + '. ' + P['lead'] + '.')
    if 'web' in ov and e != 'web':
        put('web', 'Web IQ already runs here (' + fm(v['web']) + ' over 12 months on Web IQ and Grounding with Bing): add market and competitive intelligence, with Web IQ beside Foundry IQ and Work IQ.')
    if F['CSH']:
        put('makers', 'Copilot Studio runs at scale (' + cs_text(v, last_long) + '): Foundry IQ is generally available in Copilot Studio, so makers reuse approved knowledge instead of rebuilding it.')
    if v['gh'] >= c['tGH']:
        put('dev', 'GitHub Copilot runs at ' + fm(v['gh']) + ' over 12 months: position the product engineering agent on Foundry IQ and Work IQ, working from current specifications, code context and team standards.')
    if v['dbx'] >= c['tD'] and not (any(x[0] == 'dp' for x in L) and dpath in ('dbx', 'pbidbx')):
        put('dbx', 'Azure Databricks runs at ' + fm(v['dbx']) + ' over 12 months: coexist. Bring the business meaning into Fabric IQ on the semantic models built on the Databricks gold, and never position against Azure Databricks.')
    case = q['case']
    if case == 'protect':
        put('pipe', 'Protect the IQ pipeline in flight: ' + fm(q['open']) + ' still to land in ' + fy + ' on ' + plural(q['n'], 'open IQ milestone') + ' (' + fm(q['com']) + ' committed). Commit the rest and keep usage current in MSX.')
    elif case == 'refresh':
        put('pipe', ('Azure AI Search runs at ' + fm(v['srch']) if S['K'][0] else 'Web grounding runs at ' + fm(v['web'])) + ' over 12 months with ' +
            ('only ' + fm(q['open']) + ' of' if q['open'] > 0 else 'no') + ' IQ pipeline: open the IQ milestones so the run rate is not the ceiling.')
    elif case == 'create':
        put('pipe', ('Only ' + fm(q['open']) + ' of IQ pipeline is open' if q['n'] else 'No IQ pipeline is open') + ': create the first ' + (IQN.get(e) or 'IQ') + ' milestone behind one starter scenario.')
    com = []
    if len(flexW) >= 2:
        com.append('one AI Flex Plan across ' + join(flexW) + ' (' + K['FLEXP'][path]['t'] + ')')
    if 'credits' in plays:
        com.append('agent credits on new Foundry spend (' + ('Foundry builders ' + fm(v['fbld']) + ' over 12 months' if v['fbld'] >= c['tAE'] else fm(v['fdyOpen']) + ' of Foundry pipeline') + ')')
    if k == 'A':
        com.append('the Microsoft Frontier Company to build their IQ with them, after an Industry Advisor assessment')
    elif 'caf' in plays:
        com.append('the Cloud Accelerate Factory for the first predefined agent scenario')
    if com:
        put('com', 'Fund it: ' + join(com) + '.')
    order = {'A': ['blk', 'entry', 'dp', 'web', 'makers', 'dev', 'dbx', 'pipe', 'com'], 'B': ['blk', 'entry', 'dp', 'makers', 'dev', 'web', 'dbx', 'pipe', 'com'],
             'C': ['blk', 'entry', 'makers', 'dev', 'web', 'dbx', 'pipe', 'com'], 'D': ['blk', 'entry', 'dp', 'dbx', 'web', 'makers', 'dev', 'pipe', 'com'],
             'E': ['blk', 'entry', 'makers', 'dev', 'web', 'dbx', 'pipe', 'com'], 'F': ['blk', 'entry', 'web', 'makers', 'dev', 'dbx', 'pipe', 'com'],
             'G': ['blk', 'entry', 'pipe', 'com', 'web', 'makers', 'dev', 'dbx']}[k]
    return [t for _, t in sorted(L, key=lambda x: order.index(x[0]))]


def _pw(k, v, use):
    """The nine IQ patterns' fit tests (miq_guide.js PATTERNS[].why): the account's reason, or '' when the pattern does not fit."""
    if k == 'why':
        if v['pbiU'] < 1000 or (v['spMau'] < 1000 and v['srch'] < 10000):
            return ''
        return fn(v['pbiU']) + ' Power BI users and ' + (fn(v['spMau']) + ' SharePoint users' if v['spMau'] >= 1000 else fm(v['srch']) + ' of Azure AI Search') + ': the numbers and the documents behind them are both in use.'
    if k == 'meeting':
        if v['seats'] < 1000 or v['pbiU'] < 1000:
            return ''
        return fn(v['seats']) + ' Microsoft 365 Copilot seats and ' + fn(v['pbiU']) + ' Power BI users: decisions happen in meetings, on numbers from the semantic models.'
    if k == 'docs':
        if (v['fab'] < 50000 and v['dbx'] < 50000) or (v['spMau'] < 1000 and v['fdy'] < 25000):
            return ''
        return 'A data platform in use (' + join(['Fabric ' + fm(v['fab']) if v['fab'] >= 50000 else '', 'Databricks ' + fm(v['dbx']) if v['dbx'] >= 50000 else '']) + \
            ' over 12 months) and documents in use: extract the fields once and query them everywhere.'
    if k == 'kb':
        if v['spMau'] < 10000 and v['srch'] < 50000:
            return ''
        return (fn(v['spMau']) + ' SharePoint users' if v['spMau'] >= 10000 else '') + (' and ' if v['spMau'] >= 10000 and v['srch'] >= 50000 else '') + \
            (fm(v['srch']) + ' of Azure AI Search over 12 months' if v['srch'] >= 50000 else '') + ': build the knowledge once and reuse it in every agent.'
    if k == 'market':
        if v['web'] >= 1000:
            return 'Web IQ or Grounding with Bing already runs (' + fm(v['web']) + ' over 12 months): add the business context and the people who act.'
        if v['pbiU'] >= 10000 and v['seats'] >= 1000:
            return 'Large Power BI (' + fn(v['pbiU']) + ' users) and Copilot (' + fn(v['seats']) + ' seats) estates: add the outside signal that moves the numbers.'
        return ''
    if k == 'plugins':
        if v['cwU'] > 0:
            return 'Cowork in use (' + fn(v['cwU']) + ' credit users last month): capture the processes they run most.'
        if v['cs'] >= 10000:
            return 'Copilot Studio at ' + fm(v['cs']) + ' over 12 months: makers already automate processes; capture them once.'
        return ''
    if k == 'agents':
        if v['fbld'] < 50000 and v['agTok'] <= 0 and v['cs'] < 25000:
            return ''
        return 'Builders already ship agents (' + join(['Foundry builders ' + fm(v['fbld']) if v['fbld'] >= 50000 else '', fk(v['agTok']) + ' agent tokens last month' if v['agTok'] > 0 else '',
                                                        'Copilot Studio ' + fm(v['cs']) if v['cs'] >= 25000 else '']) + '): give every agent the same context.'
    if k == 'dev':
        if 'ghiq' not in use and v['ghc'] < 100:
            return ''
        return fn(v['ghc']) + ' GitHub Copilot seats' + (', ' + fn(v['ghe']) + ' GitHub Enterprise seats' if v['ghe'] else '') + \
            (', with Microsoft 365 Copilot and Power BI at scale' if 'ghiq' in use else '') + ': bring the IQs to where the developers work.'
    if k == 'meaning':
        if v['fab'] < 50000 and not (v['pbiU'] >= 10000 and v['dbx'] >= 50000):
            return ''
        return ('Fabric ' + fm(v['fab']) if v['fab'] >= 50000 else 'Power BI ' + fn(v['pbiU']) + ' users on Databricks ' + fm(v['dbx'])) + ' over 12 months: give every agent the same business meaning.'
    return ''


def fit_patterns(v, use, entry, n=3):
    out = []
    for i, p in enumerate(kit()['PATTERNS']):
        why = _pw(p['k'], v, use)
        if not why:
            continue
        lead = 0 if entry and p['iqs'][0] == entry else 1 if entry and entry in p['iqs'] else 2
        out.append((lead * 100 + i, p, why))
    out.sort(key=lambda x: x[0])
    return [(p, why) for _, p, why in out[:n]]


def play_line(u, v, miss):
    if u == 'ttd':
        return 'Turn on talk to your data: ' + fn(v['pbiU']) + ' Power BI users and Copilot at scale, few people talk to their data yet' + \
            (' (' + fn(v['hind']) + ' hindered last month: a switch is off)' if v['hind'] else '') + '.'
    if u == 'fiqsp':
        return 'Foundry IQ on SharePoint, permission-aware: ' + fn(v['spMau']) + ' SharePoint users, Foundry IQ below the high bar.'
    if u == 'cowork':
        return 'Work IQ in use through Cowork (' + fn(v['cwU']) + ' credit users): capture the processes they run most as business plugins.'
    if u == 'pillars':
        nm = {'mu': 'model usage', 'ti': 'Tools & IQ', 'au': 'agent usage', 'ao': 'AI Ops'}
        return 'Foundry acquired, not adopted: close the missing pillars' + (' (' + ', '.join(nm[x] for x in miss) + ')' if miss else '') + '.'
    if u == 'ghiq':
        return 'Bring the IQs into GitHub: ' + fn(v['ghc']) + ' GitHub Copilot and ' + fn(v['ghe']) + ' Enterprise seats, with Copilot and Power BI at scale.'
    return ''


def motion_why(m, v, fgb, flexW, path):
    if m == 'fgb':
        if fgb == 'list':
            return 'On the Fabric Go Big program list' + (' (Fabric ' + fm(v['fab']) + ' over 12 months)' if v['fab'] else '')
        return 'Fits Fabric Go Big: ' + join(['Fabric ' + fm(v['fab']) + ' over 12 months' if v['fab'] else '', fn(v['pbiU']) + ' Power BI users' if v['pbiU'] else '',
                                              'Databricks ' + fm(v['dbx']) if v['dbx'] else ''])
    if m == 'gb':
        return 'Foundry Go Big candidate: ' + join(['Foundry ' + fm(v['fdy']) + ' over 12 months' if v['fdy'] else '', fm(v['fdyOpen']) + ' of Foundry pipeline open' if v['fdyOpen'] else ''])
    if m == 'flex':
        return 'AI Flex Plan fit: ' + join(flexW) + ' run together' + (' (path: ' + kit()['PATHN'].get(path, path) + ')' if path else '')
    if m == 'fa':
        return 'No commercial motion yet: land the first scenario'
    return ''


def readiness(v, S, F, c):
    """Each layer against its bars: the level, the evidence and the next bar (one account has no peers, so the bars are the yardstick)."""
    lvl = lambda x: 'hi' if S[x][0] else 'em' if S[x][1] else 'no'
    pen = jr(v['pen'] * 100) if v.get('pen') is not None else None
    out = collections.OrderedDict()
    w_ev = [fn(v['seats']) + ' paid Microsoft 365 Copilot seats' + (' of ' + fn(v['elig']) + ' eligible (' + str(pen) + '%)' if v['elig'] and pen is not None else '')] + (['wall to wall'] if F['w2w'] else [])
    out['W'] = (w_ev, 'At the high bar' + (' (wall to wall)' if F['w2w'] else ' (10,000+ seats)') if S['W'][0] else
                'High at 10,000 seats or wall to wall (80% of eligible): ' + fn(c['tW'] - v['seats']) + ' seats to go' if S['W'][1] else
                'Emerging at 1,000 seats: ' + fn(c['tWE'] - v['seats']) + ' to go')
    b_ev = [x for x in [fn(v['pbiU']) + ' Power BI monthly users' if v['pbiU'] else '', 'Fabric ' + fm(v['fab']) + ' over 12 months' if v['fab'] else '',
                        'Azure Databricks ' + fm(v['dbx']) + ' over 12 months' if v['dbx'] else ''] if x] or ['no Power BI, Fabric or Databricks on record']
    gapB = c['tPB'] - v['pbiU']
    out['B'] = (b_ev, 'At the high bar' if S['B'][0] else
                'High at 10,000 Power BI users (or 1,000 who are half of the eligible seats), or $250K of Fabric or Databricks over 12 months: ' +
                join([fn(gapB) + ' Power BI users', fm(c['tF'] - max(v['fab'], v['dbx'])) + ' of Fabric or Databricks']) + ' to go, whichever comes first' if S['B'][1] else
                'Emerging at 1,000 Power BI users or $50K of Fabric or Databricks over 12 months')
    k_ev = ['Azure AI Search ' + fm(v['srch']) + ' over 12 months' if v['srch'] else 'no Azure AI Search on record'] + (['the Tools & IQ Foundry pillar is met'] if v.get('ti') else [])
    out['K'] = (k_ev, 'At the high bar ($50K+ of Azure AI Search)' if S['K'][0] else
                'High at $50K of Azure AI Search over 12 months: ' + fm(c['tK'] - v['srch']) + ' to go' if S['K'][1] else
                'Emerging at $10K of Azure AI Search, or the Tools & IQ Foundry pillar')
    out['X'] = (['Web IQ and Grounding with Bing ' + fm(v['web']) + ' over 12 months' if v['web'] else 'no web grounding on record'],
                'At the high bar ($15K+)' if S['X'][0] else 'High at $15K over 12 months: ' + fm(c['tX'] - v['web']) + ' to go' if S['X'][1] else 'Emerging at $1K over 12 months')
    a_ev = [x for x in ['Foundry builders ' + fm(v['fbld']) + ' over 12 months' if v['fbld'] else '', 'Copilot Studio ' + fm(v['cs']) + ' over 12 months' if v['cs'] else '',
                        plural(v['packs'], 'credit pack') + ' last month' if v['packs'] else '', fk(v['m28']) + ' Copilot Studio messages in 28 days' if v['m28'] else '',
                        fn(v['pub']) + ' published agents' if v['pub'] else '', fk(v['agTok']) + ' agent tokens last month (' + pc(v['agSh']) + ' of Foundry tokens)' if v['agTok'] else ''] if x] or ['no agent builders on record']
    out['A'] = (a_ev, 'At the high bar' if S['A'][0] else
                'High at $250K of Foundry builders, Copilot Studio at scale ($25K, 20 packs, 100,000 messages in 28 days or 1,000 published agents), or 5M agent tokens with a 5% share' if S['A'][1] else
                'Emerging at $50K of Foundry builders, $10K of Copilot Studio, 5 packs or 50,000 messages, 5M agent tokens or a 1% agent share')
    K = kit()
    return [{'layer': x, 'name': K['LAY'][x]['n'], 'iq': K['LAY'][x]['iq'], 'represents': K['LAY'][x]['rep'], 'level': lvl(x), 'evidence': out[x][0], 'next': out[x][1]} for x in LK]
# ------------------------------------------------------------------------------------------ build: the run folder -> the brief
SRC_DEFAULT = {'abp': ('AzureBlueParadox', 'BICOE_Prod_BICore_Azure03'), 'caip': ('CAIP ACR & Pipeline', 'Business Precision'),
               'cs': ('Copilot Studio E2E Pipeline', 'BizApps Reporting'), 'cat': ('Copilot Studio CAT', 'Power CAT Team'),
               'm365': ('M365 Copilot', 'Modern Work & Security Reporting'), 'adi': ('Azure Data Insights', 'HelixFabric-Insights'),
               'macc': ('MACC Finance', 'MACC Finance'), 'aifd': ('AI Foundry Dashboard', 'Business Precision'), 'p360': ('Power BI 360', 'Power BI'),
               'aiwf': ('MSXI_AIWFUsageAndExcellence', 'BICOE_Prod_BICore_AIBS'), 'rw': ('MSXI_Remote_Work_GTM_FY27', 'ABS LXP for Managed - Prod'),
               'ghub': ('GHCP and Dev Services Hub', 'Business Precision')}


def load_run(run):
    """The norm files of a pull, with empty stand-ins for what one account does not read (attainment, the team, people)."""
    nd = os.path.join(run, 'norm')
    N = {}
    for k in ('roster', 'period', 'flags', 'acr', 'pipeline', 'cs', 'cat', 'signals', 'models'):
        p = os.path.join(nd, k + '.json')
        if not os.path.exists(p):
            raise SystemExit('The pull is not finished: %s is missing. Run pull again until it reports complete.' % p)
        N[k] = json.load(open(p, encoding='utf-8'))
    for k in ('fadopt', 'mwork', 'pbicop', 'ghub'):
        p = os.path.join(nd, k + '.json')
        try:
            N[k] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'collected': False, 'why': 'not pulled in this run'}
        except Exception:
            N[k] = {'collected': False, 'why': 'the file could not be read'}
    N['att'] = {k: [] for k in ('acct_fy', 'acct_pillar', 'acct_ai_prod', 'acct_month', 'tot', 'tot_pillar', 'tot_ai_prod', 'tot_month')}
    N['team'] = {'team': {}, 'managers': {}}
    N['people'] = {'people': {}}
    N['photos'] = {}
    for k, f in (('programs', 'programs.json'), ('pullMeta', 'pull-meta.json'), ('fixture', 'fixture.json')):
        p = os.path.join(nd, f)
        N[k] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    return N


def classify(N, today, tags=None):
    """The account as the propensity view builds and classifies it (miq_build.build_data with the OU view, then rules.py). -> dict."""
    lib()
    import miq_build as MB
    from miq_lib import rules as RL, period as PER
    K = kit()
    c = RL.DEF
    D = MB.build_data(N, None, tags, today=today, comm=K['commercials'], iqmap=K['iqMap'], view='ou')
    acc = D['accounts'][0]
    inp = RL.input_from_page_account(acc)
    S, F = RL.signals(inp, c)
    k = RL.archetype(S)
    t = RL.tier(S)
    pstate, pcase = RL.pipeline_case(inp, S, t, c)
    plays, flexW, use = RL.plays(inp, k, S, F, c)
    gb, fgb, seq = RL.commercial(inp, k, F, flexW, c)
    v = account_values(acc, inp)
    e = entry_single(k, S, inp, c, RL)
    q = pipe_of(acc)
    q.update({'state': pstate, 'case': pcase})
    per = dict(N['period'])
    last = per['last']
    per['lastLong'] = PER.MNL[int(last[5:7]) - 1] + ' ' + last[:4]
    per['window'] = PER.my(per['months'][1]) + ' to ' + PER.my(last)
    path = flex_path(acc.get('macc'), per.get('renewBy') or '')
    fa = acc.get('fa') or {}
    miss = [x for x in ('mu', 'ti', 'au', 'ao') if not fa.get(x)] if fa.get('acq') and not fa.get('adp') else []
    return {'D': D, 'acc': acc, 'inp': inp, 'v': v, 'S': S, 'F': F, 'k': k, 'tier': t, 'entry': e, 'plays': plays, 'flexW': flexW, 'use': use, 'gb': gb,
            'fgb': fgb, 'seq': seq, 'q': q, 'per': per, 'path': path, 'dpath': data_path(v, c), 'ov': overlays(S, v, q, F, c), 'miss': miss, 'c': c}


def _met(label, value, fmt, src, period, collected=True, why=''):
    if not collected:
        disp = 'not collected'
    elif value is None or (fmt in ('n', '$', 'k', '%') and not value):
        disp = 'none on record'
    elif fmt == 'n':
        disp = fn(value)
    elif fmt == '$':
        disp = fm(value)
    elif fmt == 'k':
        disp = fk(value)
    elif fmt == '%':
        disp = '<0.1%' if 0 < value < 0.0005 else pc(value)
    elif fmt == 'yn':
        disp = 'Yes' if value else 'No'
    else:
        disp = str(value)
    m = {'label': label, 'value': value, 'display': disp, 'format': fmt, 'collected': bool(collected), 'source': src, 'period': period}
    if why and not collected:
        m['why'] = why
    return m


def usage_block(N, R):
    """Usage across services, GitHub first (as the propensity pages): every value with its source and period, or not collected."""
    lib()
    from miq_lib import period as PER
    acc, v, per, F = R['acc'], R['v'], R['per'], R['F']
    src = lambda key: '%s (%s)' % (((N.get('models') or {}).get(key) or {}).get('name') or SRC_DEFAULT[key][0],
                                   ((N.get('models') or {}).get(key) or {}).get('workspace') or SRC_DEFAULT[key][1])
    W12, LM = per['window'], per['lastLong']
    l12 = lambda key: sum((acc['acr'].get(key) or [0] * 13)[1:13])
    GH, FA, MW, TT = N['ghub'], N['fadopt'], N['mwork'], N['pbicop']
    gh_ok, fa_ok, tt_ok = bool(GH.get('collected')), bool(FA.get('collected')), bool(TT.get('collected'))
    mwc = MW.get('collected') if isinstance(MW.get('collected'), dict) else {}
    gh, fa, ttd, sp, cw, pos = acc.get('gh') or {}, acc.get('fa') or {}, acc.get('ttd') or {}, acc.get('sp') or {}, acc.get('cw') or {}, acc.get('mw') or {}
    m365, pbi, csx, macc = acc.get('m365') or {}, acc.get('pbi') or {}, acc.get('csx') or {}, acc.get('macc') or {}
    ghm = GH.get('hubMonth') or GH.get('month') or per['last']
    ghm = PER.MNL[int(ghm[5:7]) - 1] + ' ' + ghm[:4] if re.match(r'^\d{4}-\d{2}$', str(ghm)) else LM
    pulled = (N.get('pullMeta') or {}).get('last', '')[:10] or 'the pull date'
    sh = (ttd.get('cwyd') or 0) / ttd['pbi'] if ttd.get('pbi') else None
    progs = N.get('programs') or {}
    services = [
        {'k': 'github', 'n': 'GitHub', 'c': 'var(--gh)', 'metrics': [
            _met('GitHub Copilot seats', gh.get('c'), 'n', src('ghub'), ghm, gh_ok, GH.get('why', '')),
            _met('GitHub Enterprise seats, licensed and metered', (gh.get('e') or 0) + (gh.get('m') or 0) if gh else None, 'n', src('ghub'), ghm, gh_ok, GH.get('why', '')),
            _met('GitHub Copilot active users', gh.get('au'), 'n', src('ghub'), ghm, gh_ok, GH.get('why', '')),
            _met('GitHub Copilot ACR, 12 months', l12('gh'), '$', src('caip'), W12)]},
        {'k': 'work', 'n': 'Work IQ: Microsoft 365 Copilot and Cowork', 'iq': 'work', 'metrics': [
            _met('Microsoft 365 Copilot paid seats', m365.get('s'), 'n', src('m365'), 'latest in the source, pulled ' + pulled),
            _met('Eligible seats', m365.get('e'), 'n', src('m365'), 'latest in the source'),
            _met('Penetration of eligible seats', m365.get('p'), '%', src('m365'), 'latest in the source'),
            _met('Wall to wall', bool(F['w2w']), 'yn', src('m365'), 'paid flag, or 80%+ of eligible'),
            _met('Cowork credit users', cw.get('cu'), 'n', src('m365'), LM + ', month to date at the month end', mwc.get('cowork', False), '; '.join(MW.get('notes') or []) or MW.get('why', '')),
            _met('Cowork credits', cw.get('cr'), 'n', src('m365'), LM, mwc.get('cowork', False), MW.get('why', '')),
            _met('Microsoft 365 Copilot agent monthly users', pos.get('agMau'), 'n', src('rw'), 'FY27 Modern Work position', mwc.get('position', False), MW.get('why', ''))]},
        {'k': 'fabric', 'n': 'Fabric IQ: Power BI and the data estate', 'iq': 'fabric', 'metrics': [
            _met('Power BI monthly users', pbi.get('u'), 'n', src('adi'), 'last 28 days, pulled ' + pulled),
            _met('Power BI users, year on year', pbi.get('uy'), '%', src('adi'), 'year on year'),
            _met('Talk to your data users', ttd.get('cwyd'), 'n', src('p360'), LM, tt_ok, TT.get('why', '')),
            _met('Share of Power BI users who talk to their data', sh, '%', src('p360'), LM, tt_ok, TT.get('why', '')),
            _met('Hindered: met Copilot in Power BI switched off', ttd.get('hi'), 'n', src('p360'), LM, tt_ok, TT.get('why', '')),
            _met('Fabric ACR, 12 months', l12('fab'), '$', src('caip'), W12),
            _met('Azure Databricks ACR, 12 months', l12('dbx'), '$', src('caip'), W12)]},
        {'k': 'foundry', 'n': 'Foundry IQ: knowledge and retrieval', 'iq': 'foundry', 'metrics': [
            _met('Azure AI Search ACR, 12 months', l12('srch'), '$', src('caip'), W12),
            _met('SharePoint monthly active users', sp.get('mau'), 'n', src('aiwf'), 'latest in the source', mwc.get('sharepoint', False), MW.get('why', '')),
            _met('Tools & IQ Foundry pillar met', bool(fa.get('ti')) if fa else None, 'yn', src('aifd'), LM, fa_ok, FA.get('why', ''))]},
        {'k': 'web', 'n': 'Web IQ: web grounding', 'iq': 'web', 'metrics': [
            _met('Web IQ ACR, 12 months', l12('wiq'), '$', src('caip'), W12),
            _met('Grounding with Bing ACR, 12 months', l12('bing'), '$', src('caip'), W12)]},
        {'k': 'agents', 'n': 'Agents: Microsoft Foundry and Copilot Studio', 'c': 'var(--iqa)', 'metrics': [
            _met('Microsoft Foundry ACR, 12 months', v['fdy'], '$', src('caip'), W12),
            _met('Foundry builders (without the IQ meters), 12 months', v['fbld'], '$', src('caip'), W12),
            _met('Foundry adoption pillars met', ('%d of 4, %s' % (fa.get('np') or 0, 'adopted' if fa.get('adp') else 'acquired' if fa.get('acq') else 'not yet acquired')) if fa else None,
                 'txt', src('aifd'), LM, fa_ok, FA.get('why', '')),
            _met('Agent tokens', fa.get('tok') if fa else None, 'k', src('aifd'), LM, fa_ok, FA.get('why', '')),
            _met('Agent share of all Foundry tokens', fa.get('sh') if fa else None, '%', src('aifd'), LM, fa_ok, FA.get('why', '')),
            _met('Copilot Studio ACR, 12 months', v['cs'], '$', src('cs'), W12),
            _met('Copilot Studio credit packs', v['packs'], 'n', src('cs'), LM),
            _met('Copilot Studio messages, 28 days', csx.get('m28'), 'k', src('cat'), 'last 28 days'),
            _met('Published Copilot Studio agents', csx.get('pub'), 'n', src('cat'), 'latest')]},
        {'k': 'pipeline', 'n': 'IQ pipeline and commercial', 'c': 'var(--brand)', 'metrics': [
            _met('Open IQ pipeline, ' + per['fy'], R['q']['open'], '$', src('caip'), per['fy'] + ', milestones created to ' + str(N['pipeline'].get('asOf') or '')),
            _met('Open IQ milestones', R['q']['n'], 'n', src('caip'), per['fy']),
            _met('Open Foundry pipeline, ' + per['fy'], v['fdyOpen'], '$', src('caip'), per['fy']),
            _met('MACC', ('In place, ' + (macc.get('t') or 'agreement to confirm') + (', ends ' + macc['end'] if macc.get('end') else '')) if macc.get('s') == 'Y' else
                 ('No MACC' if macc.get('s') else None), 'txt', src('macc'), 'latest MACC month'),
            _met('Microsoft IQ sales programs', ', '.join(progs.get('programs') or []) or ('none' if progs.get('collected') else None), 'txt', 'MSX (Dynamics 365 Sales)',
                 progs.get('read') or 'not read', bool(progs.get('collected')), 'Not read: run programs in the Copilot app (Cowork has no MSX reader).')]},
    ]
    months = per['months'][7:13]
    series = []
    for key, name, srck in (('fab', 'Fabric ACR', 'caip'), ('dbx', 'Azure Databricks ACR', 'caip'), ('fdy', 'Microsoft Foundry ACR', 'caip'), ('srch', 'Azure AI Search ACR', 'caip'),
                            ('wiq', 'Web IQ ACR', 'caip'), ('bing', 'Grounding with Bing ACR', 'caip'), ('cs', 'Copilot Studio ACR', 'cs'), ('gh', 'GitHub Copilot ACR', 'caip')):
        vals = [round(x or 0) for x in (acc['acr'].get(key) or [0] * 13)[7:13]]
        if any(vals):
            series.append({'name': name, 'unit': '$', 'source': src(srck), 'values': vals})
    return {'services': services, 'monthly': {'months': [PER.MN[int(m[5:7]) - 1] + ' ' + m[2:4] for m in months], 'series': series}}
def load_workiq(run):
    """workiq.json, written by the agent from the seller's own Work IQ context (read only; see references/workiq-and-brief.md)."""
    p = os.path.join(run, 'workiq.json')
    if not os.path.exists(p):
        return {'collected': False, 'why': 'Work IQ was not read for this brief.'}, []
    w = json.load(open(p, encoding='utf-8'))
    w.setdefault('collected', True)
    for key in ('timeline', 'asks', 'decisions', 'stakeholders', 'documents', 'followUps', 'positioned'):
        if not isinstance(w.get(key), list):
            w[key] = []
    for i, t in enumerate(w['timeline']):
        t.setdefault('id', 't%d' % (i + 1))
    for i, d in enumerate(w['documents']):
        d.setdefault('id', 'd%d' % (i + 1))
    warn = []
    for key in ('summary', 'timeline', 'asks', 'decisions', 'stakeholders', 'documents', 'followUps', 'positioned'):
        for i, item in enumerate(w.get(key) if isinstance(w.get(key), list) else [w.get(key)]):
            m = SENSITIVE.search(json.dumps(item, ensure_ascii=False)) if item else None
            if m:
                warn.append('workiq.%s[%d] mentions "%s": if it is about HR, health, legal or personal matters, remove it and count it in skipped.sensitive' % (key, i, m.group(0)))
    return w, warn


def _evidence(ev, w):
    refs = {x['id']: x for x in (w.get('timeline') or []) + (w.get('documents') or []) if isinstance(x, dict) and x.get('id')}
    out = []
    for x in ev or []:
        x = dict(x) if isinstance(x, dict) else {'ref': str(x)}
        r = refs.get(x.get('ref'))
        if r:
            for k2 in ('kind', 'title', 'date', 'link'):
                x.setdefault(k2, r.get(k2) or ('document' if k2 == 'kind' and str(x['ref']).startswith('d') else ''))
        out.append(x)
    return out


def _wq_cues(u):
    """The Web IQ Playground verticals a use case needs, from its own words and its Web IQ agents' jobs: at most three, Auto and Web when none fits."""
    t = ' '.join([str(u.get(k) or '') for k in ('name', 'why', 'department')] +
                 [' '.join([str(a.get('job') or '')] + [str(s) for s in a.get('sources') or []]) for a in u.get('agents') or []
                  if isinstance(a, dict) and 'web' in (a.get('iqs') or [])])
    return [k for k, rx in WQ_CUES if re.search(rx, t, re.I)][:3] or ['auto', 'web']


def wq_norm(u, warn=None):
    """A use case's webIq for the Web IQ Playground, in the shared vocabulary's shape {verticals, query}: known vertical keys once each, in the
    use case's order ('auto' may lead, 'web' is implied), and one query in plain words. None when the use case does not draw on Web IQ."""
    x = u.get('webIq') if isinstance(u.get('webIq'), dict) else {}
    say = warn.append if warn is not None else (lambda m: None)
    if 'web' not in (u.get('iqs') or []):
        if x:
            say('use case "%s" has webIq but does not draw on Web IQ: add "web" to its iqs, or drop webIq' % u.get('name'))
        return None
    vs, bad = [], []
    for v in x.get('verticals') or []:
        k = str(v).strip().lower()
        k = WQ_SYN.get(k, k)
        if k in WQ_VERT:
            vs += [] if k in vs else [k]
        elif k:
            bad.append(str(v))
    if bad:
        say('use case "%s": webIq leaves out %s; the Playground verticals are %s' % (u.get('name'), join(['"%s"' % s for s in bad]), join([v[0] for v in WQ_VERT.values()])))
    q = re.sub(r'\s+', ' ', str(x.get('query') or '')).strip()
    out = {'verticals': vs or _wq_cues(u)}
    chose = 'the build chose %s from its words' % join([WQ_VERT[k][0] for k in out['verticals']])
    if q:
        out['query'] = q
    if not vs and not q:
        say('use case "%s" draws on Web IQ but has no webIq: %s; write one public query from the use case (references/workiq-and-brief.md)' % (u.get('name'), chose))
    elif not vs:
        say('use case "%s": webIq names no verticals, so %s' % (u.get('name'), chose))
    elif not q:
        say('use case "%s": webIq has no query; write one public query from the use case (references/workiq-and-brief.md)' % u.get('name'))
    return out


def _wq_name(name):
    """The account's public name as someone would type it: 'ABBOTT LABORATORIES (HQ)' -> 'Abbott Laboratories'."""
    n = re.sub(r'\s*\([^)]*\)', '', str(name or '')).strip()
    return ' '.join(w.capitalize() for w in n.split()) if n.isupper() else n


def _wq_vert(vert):
    """The vertical in a query's words: 'Health Payor' -> 'health payor'; 'MedTech' keeps its capitals; none -> 'industry'."""
    return ' '.join(w.lower() if w[:1].isupper() and w[1:] == w[1:].lower() else w for w in str(vert or '').split()) or 'industry'


def load_usecases(run, w):
    """usecases.json, written by the agent: use cases curated from the seller's work context, each citing its evidence."""
    p = os.path.join(run, 'usecases.json')
    if not os.path.exists(p):
        return [], []
    j = json.load(open(p, encoding='utf-8'))
    items = j.get('items') if isinstance(j, dict) else j
    warn, out = [], []
    pat = {p['k']: p for p in kit()['PATTERNS']}
    known = {x.get('id') for x in (w.get('timeline') or []) + (w.get('documents') or []) if isinstance(x, dict)}
    for i, u in enumerate(items or []):
        if not isinstance(u, dict) or not u.get('name'):
            warn.append('usecases.json item %d has no name' % i)
            continue
        u = dict(u)
        for x in u.get('evidence') or []:
            ref = x.get('ref') if isinstance(x, dict) else str(x)
            if ref and ref not in known and not (isinstance(x, dict) and x.get('title')):
                warn.append('use case "%s" cites %s, which is not in workiq.json (timeline or documents)' % (u['name'], ref))
        u['evidence'] = _evidence(u.get('evidence'), w)
        if not u['evidence']:
            warn.append('use case "%s" cites no meeting, thread or document from the Work IQ context' % u['name'])
        if u.get('pattern') in pat and not u.get('patternName'):
            u['patternName'] = pat[u['pattern']]['n']
        u['iqs'] = [x for x in u.get('iqs') or [] if x in IQ_KEYS]
        wq = wq_norm(u, warn)
        if wq:
            u['webIq'] = wq
        else:
            u.pop('webIq', None)
        if u.get('entryIq') not in IQ_KEYS:
            u['entryIq'] = (u['iqs'] or ['work'])[0]
        if u.get('leadExperience') not in EXPERIENCES:
            u['leadExperience'] = 'console'
        for a in u.get('agents') or []:
            if a.get('runtime') not in RUNTIMES:
                warn.append('use case "%s": agent "%s" needs a runtime of prompt, hosted or copilot-studio' % (u['name'], a.get('name')))
        out.append(u)
    return out, warn


def starters(R, name, vert, fits, hub, gen):
    """Use cases from the archetype and the patterns that fit, for when Work IQ finds nothing about the account."""
    K = kit()
    e = R['entry'] or 'work'
    role = K['HUB']['persona'].get(e, 'CIO and CTO')
    items = []
    if hub:
        items.append({'name': hub['s'], 'why': 'The IQ Experience Hub already has an experience for %s (%s): start from it.' % (hub['org'], hub['t']), 'iqs': [e], 'entryIq': e,
                      'hub': {'title': hub['t'], 'url': 'https://aka.ms/IQExperienceHub#/explore/iq-' + hub['k']}})
    for p, why in fits:
        items.append({'name': p['uc'], 'why': why, 'iqs': list(p['iqs']), 'entryIq': p['iqs'][0], 'pattern': p['k'], 'patternName': p['n'], '_wq': 'p:' + p['k']})
    for sid in K['ARCH'][R['k']].get('scen') or []:
        s = K['SCEN'].get(sid)
        if s:
            items.append({'name': s['t'], 'why': s['d'] + ' (a starter scenario of the ' + K['ARCH'][R['k']]['short'] + ' archetype)', 'iqs': list(s['iqs']), 'entryIq': e,
                          '_wq': 's:' + sid})
    if gen and len(items) < 3:
        items.append({'name': gen['s'], 'why': 'The IQ Experience Hub example for the industry (%s, fictional): %s.' % (gen['org'], gen['t']), 'iqs': [e], 'entryIq': e})
    seen, out = set(), []
    for u in items:
        if u['name'].lower() in seen:
            continue
        seen.add(u['name'].lower())
        u.update({'department': '', 'evidence': [], 'personas': [{'role': role}], 'leadExperience': 'console', 'agents': [], 'basis': 'starter'})
        k = u.pop('_wq', '')
        if 'web' in u['iqs']:
            vs, q = WQ_STARTER.get(k) or WQ_STARTER['']
            u['webIq'] = {'verticals': list(vs), 'query': q.format(name=_wq_name(name), vert=_wq_vert(vert))}
        out.append(u)
    return out[:5]


def emphasis(R, ucs):
    """The IQ emphasis of the experience: the archetype's entry IQ, unless the first use case from the seller's work context does not use it
    (then that use case's entry IQ leads); the other IQs follow the account's own usage."""
    S, v, c = R['S'], R['v'], R['c']
    lay = {'work': 'W', 'fabric': 'B', 'foundry': 'K', 'web': 'X'}
    s = bar_strength(v, c)
    top = ucs[0] if ucs else {}
    if R['entry'] and not (top and top.get('basis') != 'starter' and R['entry'] not in (top.get('iqs') or [])):
        lead, why = R['entry'], 'The entry IQ of the %s archetype' % kit()['ARCH'][R['k']]['short']
    elif top:
        lead = top['entryIq']
        why = ('The entry IQ of the first use case from your work context (it does not use %s, the archetype\u2019s entry IQ)' % IQN[R['entry']]) if R['entry'] else \
            'No layer at the emerging bar: lead with the IQ of the first use case'
    else:
        lead, why = 'work', 'No layer at the emerging bar and no use case: lead with Work IQ'
    lvl = lambda iq: 2 if S[lay[iq]][0] or (iq == 'foundry' and S['A'][0]) else 1 if S[lay[iq]][1] or (iq == 'foundry' and S['A'][1]) else 0
    order = [lead] + sorted((x for x in IQ_KEYS if x != lead), key=lambda x: (-lvl(x), -s[lay[x]]))
    return {'lead': lead, 'order': order, 'why': why + '; the others follow the account\u2019s own usage (high, then emerging, then none).'}


def usage_facts(R):
    """miq_guide.js usageFacts: one line per IQ, for the guide's usage headline."""
    v = R['v']
    out = ['Work IQ: ' + (fn(v['seats']) + ' Microsoft 365 Copilot seats' + (' (' + pc(v['pen']) + ' of eligible)' if v.get('pen') else '') if v['seats'] else 'no Copilot seats on record') +
           ('; Cowork: ' + fn(v['cwU']) + ' credit users' if v['cwU'] else ''),
           'Fabric IQ: ' + (fn(v['pbiU']) + ' Power BI users' if v['pbiU'] else 'no Power BI users on record') + ('; ' + pc(v['chat'] / v['ttdPbi']) + ' talk to their data' if v.get('ttdPbi') else '') +
           ('; ' + fn(v['hind']) + ' hindered last month' if v['hind'] else '') + ('; Fabric ' + fm(v['fab']) if v['fab'] else '') + ('; Databricks ' + fm(v['dbx']) if v['dbx'] else ''),
           'Foundry IQ: ' + (join([fn(v['spMau']) + ' SharePoint users' if v['spMau'] else '', 'Azure AI Search ' + fm(v['srch']) if v['srch'] else '']) or 'no SharePoint or Azure AI Search on record')]
    if v['web'] >= 1000:
        out.append('Web IQ: Web IQ and Grounding with Bing ' + fm(v['web']))
    out.append('Agents: ' + (join(['Foundry ' + fm(v['fdy']) + (' (builders ' + fm(v['fbld']) + ')' if v['fbld'] else '') if v['fdy'] else '',
                                   fk(v['agTok']) + ' agent tokens (' + pc(v['agSh']) + ' of Foundry tokens)' if v['agTok'] else '', 'Copilot Studio ' + fm(v['cs']) if v['cs'] else '',
                                   (str(v['np']) + ' of 4 Foundry pillars') if v.get('np') not in (None, '') else '']) or 'none on record'))
    if v['ghc'] or v['ghe']:
        out.append('GitHub: ' + join([fn(v['ghc']) + ' Copilot seats' if v['ghc'] else '', fn(v['ghe']) + ' Enterprise seats' if v['ghe'] else '', fn(v['ghau']) + ' active Copilot users' if v['ghau'] else '']))
    return out


def next_prompt(name, uc, emph, path):
    iqs = [IQN[x] for x in emph['order'] if x in (uc.get('iqs') or [])] or [IQN[emph['lead']]]
    roles = [p.get('role') for p in uc.get('personas') or [] if p.get('role')]
    return ('Use the %s skill to build the Microsoft IQ experience and its Seller Prep Guide for %s, starting from the account brief at %s. '
            'Lead with the use case "%s"%s; the persona is a %s; lead with %s and ground the agents in %s; lead with the %s experience. '
            'Design the team from the process.' % (BUILDER, name, path, uc['name'], (' in ' + uc['department']) if uc.get('department') else '',
                                                   (roles or ['business owner'])[0], IQN[emph['lead']], join(iqs), uc.get('leadExperience') or 'console'))
def make_brief(run, today, peer=None, as_path=None):
    """The run folder (norm/, tags.json, workiq.json, usecases.json) -> the account brief (a dict, validated by check).
    as_path: the path the build prompt names (default: the run's own account-brief.json)."""
    lib()
    from miq_lib import rules as RL
    K = kit()
    N = load_run(run)
    tp = os.path.join(run, 'tags.json')
    R = classify(N, today, json.load(open(tp, encoding='utf-8')) if os.path.exists(tp) else None)
    # priority and, for archetype F, the entry IQ come from a propensity page when one holds the account, so the brief and the page agree
    pri = {'shown': False, 'why': 'Priority in the propensity view is a percentile within one page of accounts (an OU or a team). One account has no peers, '
                                  'so this brief shows the IQ depth, each layer against its bars and the IQ pipeline case instead.'}
    entry_how = 'single' if R['k'] == 'F' else 'archetype'
    if peer:
        P = json.load(open(peer, encoding='utf-8'))
        ids = [str(x['id']) for x in P.get('accounts') or []]
        if str(R['acc']['id']) in ids:
            cl = RL.classify_all([RL.input_from_page_account(x) for x in P['accounts']])[ids.index(str(R['acc']['id']))]
            sc = (P.get('meta') or {}).get('scope') or {}
            pri = {'shown': True, 'value': cl['pri'], 'scope': sc.get('label', ''), 'built': (P.get('meta') or {}).get('builtOn', ''), 'accounts': len(ids),
                   'why': 'From the propensity page of %s built %s: a percentile within its %d accounts (60%% the pull of the estate, 40%% the gap in open IQ pipeline).'
                          % (sc.get('label', 'its scope'), (P.get('meta') or {}).get('builtOn', ''), len(ids))}
            if R['k'] == 'F':
                R['entry'], entry_how = cl['entry'], 'peer'
        else:
            pri['why'] += ' The peer page given does not hold this account.'
    acc, v, S, F, k, e, per, c, q = R['acc'], R['v'], R['S'], R['F'], R['k'], R['entry'], R['per'], R['c'], R['q']
    A, comm = K['ARCH'][k], K['commercials']
    fixture = N['fixture'] is not None
    ro = N['roster']['accounts'][0]
    fl = N['flags'].get(acc['id']) or {}
    name = acc['n']
    vert = fl.get('vertical') or acc.get('vert') or ''
    hub = next((x for x in K['XB']['ex'] if re.search(x['re'], name, re.I)), None)
    gen = next((g for g in K['XB']['gen'] if re.search(g['re'], ' '.join([fl.get('industry') or '', vert]), re.I)), None)
    fits = fit_patterns(v, R['use'], e, 3)
    w, warn = load_workiq(run)
    ucs, uwarn = load_usecases(run, w)
    warn += uwarn
    if ucs:
        basis, note = 'work-context', 'Curated from your own work context about the account: each use case cites the meeting, thread or document it came from.'
    else:
        basis = 'starters'
        note = ('Work IQ found nothing about this account, so these use cases come from the archetype and the IQ patterns its usage fits. '
                'Read your Work IQ context, then rebuild.') if w.get('collected') else ('Work IQ was not read, so these use cases come from the archetype and '
                                                                                         'the IQ patterns its usage fits. Read your Work IQ context, then rebuild.')
        ucs = starters(R, name, vert, fits, hub, gen)
    for i, u in enumerate(ucs):
        u['rank'] = i + 1
    emph = emphasis(R, ucs)
    bpath = as_path or os.path.abspath(os.path.join(run, 'account-brief.json'))
    mods = N.get('models') or {}
    mwc = N['mwork'].get('collected') if isinstance(N['mwork'].get('collected'), dict) else {}
    soft = {'aifd': N['fadopt'].get('collected'), 'p360': N['pbicop'].get('collected'), 'aiwf': mwc.get('sharepoint'), 'rw': mwc.get('position'), 'ghub': N['ghub'].get('collected')}
    sources = [{'key': key, 'name': (mods.get(key) or {}).get('name') or SRC_DEFAULT[key][0], 'workspace': (mods.get(key) or {}).get('workspace') or SRC_DEFAULT[key][1],
                'collected': bool(soft[key]) if key in soft else True, 'resolved': (mods.get(key) or {}).get('resolved', '')} for key in SRC_DEFAULT]
    meta = N.get('pullMeta') or {}
    stale = False
    try:
        stale = (today - datetime.date.fromisoformat(comm.get('asOfISO'))).days > int(comm.get('refreshAfterDays') or 30)
    except Exception:
        pass
    if stale:
        warn.append('The commercial guidance is dated %s, older than %s days: confirm every term before quoting.' % (comm.get('asOf'), comm.get('refreshAfterDays')))
    lever = lambda g: [{'t': x.get('t'), 'v': x.get('v'), 'd': x.get('d', '')} for x in (g or {}).get('levers') or []]
    MOT = {'fgb': comm.get('fabricGoBig') or {}, 'gb': comm.get('goBig') or {}, 'flex': comm.get('flex') or {}}
    fpath = dict(K['FLEXP'][R['path']])
    fpath['s'] = fpath['s'].replace('{renewBy}', str(per.get('renewBy') or '')[:4])
    module = 'end to end' if k == 'A' else {'work': 'work context', 'fabric': 'business context', 'foundry': 'knowledge integration', 'web': 'knowledge integration'}.get(e, 'one module')
    disc = [{'id': d, 'group': K['DISC'][d]['g'], 'q': K['DISC'][d]['q']} for d in A.get('disc') or [] if d in K['DISC']]
    disc += [{'id': 'pattern-' + p['k'], 'group': 'IQ pattern: ' + p['n'], 'q': p['ask']} for p, _ in fits]
    ms = sorted(q['ms'], key=lambda m: -(m.get('fy') or 0))
    milestones = [{'id': m.get('id'), 'name': m.get('n'), 'workload': m.get('w'), 'iq': m.get('iq'), 'status': m.get('st'), 'commitment': m.get('c'), 'fy': m.get('fy') or 0,
                   'month': m.get('e'), 'stage': m.get('ss'), 'link': ('https://microsoftsales.crm.dynamics.com/main.aspx?etn=msp_engagementmilestone&pagetype=entityrecord&id=' + m['ml']) if m.get('ml') else ''}
                  for m in ms]
    positioning = {
        'archetype': {'key': k, 'name': A['name'], 'short': A['short'], 'color': A['color'], 'rule': A['rule'], 'why': A['why'], 'lead': A['lead'], 'steps': A.get('steps') or [],
                      'watch': A.get('watch') or []},
        'tier': R['tier'], 'tierText': {1: 'three or more layers high', 2: 'two layers high', 3: 'one layer high', 4: 'emerging only', 5: 'nothing at the emerging bar'}[R['tier']],
        'entryIq': e, 'entryName': IQN.get(e, ''), 'entryQuestion': K['IQS'][e]['q'] if e else '', 'entrySay': K['IQS'][e]['say'] if e else '',
        'entryHow': entry_how,
        'entryNote': {'single': 'Archetype F (Emerging): the entry IQ here is the emerging layer closest to its high bar (value against the high bar). A propensity '
                                'page ranks the layers among its accounts instead; build with --peer-page <data.json> to use the page\u2019s entry IQ.',
                      'peer': 'Archetype F (Emerging): the entry IQ is the one the propensity page of %s gives this account (its emerging layer that ranks '
                              'highest among the page\u2019s accounts), so the brief and the page agree.' % (pri.get('scope') or 'the peer page'),
                      'archetype': ''}[entry_how],
        'opener': opener(k, e, S, F, v, c), 'layers': readiness(v, S, F, c),
        'overlays': [{'k': o, 'name': K['OVERLAY'][o]['n'], 'd': K['OVERLAY'][o]['d']} for o in R['ov']],
        'dataPath': dict(K['DPATH'][R['dpath']], k=R['dpath']),
        'usagePlays': [{'k': u, 'name': K['USEP'][u]['n'], 'line': play_line(u, v, R['miss'])} for u in R['use']],
        'frontierPlays': [{'k': p['k'], 'name': p['t'], 'when': p.get('when', ''), 'd': p.get('d', '')} for p in comm.get('plays') or [] if p.get('k') in R['plays']],
        'patterns': [{'k': p['k'], 'name': p['n'], 'iqs': p['iqs'], 'why': why, 'line': p['line'], 'useCase': p['uc'], 'how': p['how'], 'where': p['where'], 'status': p['status'],
                      'say': p['say'], 'ask': p['ask']} for p, why in fits],
        'otherIqs': [{'iq': x, 'name': IQN[x], 'adds': K['PAIRS'][e][x]} for x in IQ_KEYS if e and x != e and x in K['PAIRS'][e]],
        'motions': {'line': K['MOTION']['line'], 'sequence': R['seq'], 'fgb': R['fgb'], 'flexWorkloads': R['flexW'], 'path': dict(fpath, k=R['path']),
                    'items': [{'k': m, 'name': K['MOTION'][m]['n'], 'line': K['MOTION'][m]['line'], 'why': motion_why(m, v, R['fgb'], R['flexW'], R['path']),
                               'levers': lever(MOT.get(m)) if m != 'flex' else [{'t': p.get('t'), 'v': '', 'd': p.get('d', '')} for p in MOT['flex'].get('paths') or [] if p.get('k') == R['path']]}
                              for m in R['seq']],
                    'asOf': comm.get('asOf'), 'internal': comm.get('internal'), 'stale': stale},
        'pipeline': {'state': q['state'], 'stateName': K['PSTATE'][q['state']], 'case': q['case'], 'caseName': K['PCASE'][q['case']]['t'], 'caseText': K['PCASE'][q['case']]['d'],
                     'open': q['open'], 'committed': q['com'], 'blocked': q['nb'], 'milestones': milestones, 'asOf': N['pipeline'].get('asOf'), 'note': PIPE_NOTE},
        'engagement': {'module': module, 'path': A.get('engage') or '', 'workshop': K['ENGAGE']['workshop'], 'stages': K['ENGAGE']['stages'], 'phases': K['ENGAGE'].get('phases') or [],
                       'frontierPublic': K['ENGAGE'].get('frontierPublic') if k in ('A', 'B') else ''},
        'nextSteps': next_steps(k, e, S, F, v, q, R['dpath'], R['ov'], R['plays'], R['flexW'], R['path'], c, per),
        'discovery': disc, 'listenFor': K['LISTEN'],
        'objections': [{'k': o, 'hear': K['OBJ'][o]['hear'], 'say': K['OBJ'][o]['say']} for o in K['OBJ_ORDER']],
        'priority': pri,
        'hub': ({'kind': 'named', 'org': hub['org'], 'title': hub['t'], 'line': hub['s'], 'url': 'https://aka.ms/IQExperienceHub#/explore/iq-' + hub['k']} if hub else
                {'kind': 'industry', 'org': gen['org'], 'title': gen['t'], 'line': gen['s'], 'url': 'https://aka.ms/IQExperienceHub#/explore' + ('/' + gen['set'] if gen.get('set') else '')} if gen else None),
    }
    usage = usage_block(N, R)
    talk = [positioning['opener']] + ([positioning['entrySay']] if positioning['entrySay'] else []) + ['%s adds: %s' % (x['name'], x['adds']) for x in positioning['otherIqs']]
    brief = {
        'kind': KIND, 'schemaVersion': SCHEMA_VERSION, 'classification': 'Microsoft Confidential', 'skill': 'microsoft-iq-account-positioning', 'generated': today.isoformat(),
        'run': {'date': today.isoformat(), 'mode': 'fixture' if fixture else 'live', 'host': meta.get('host') or '', 'pulled': meta.get('last') or '',
                'runtime': {'mode': meta.get('mode') or '', 'auth': meta.get('auth') or '', 'calls': meta.get('calls') or 0, 'seconds': meta.get('seconds') or 0},
                'period': {'lastClosedMonth': per['last'], 'lastClosedMonthName': per['lastLong'], 'fiscalYear': per['fy'], 'window12': per['window'],
                           'pipelineAsOf': N['pipeline'].get('asOf')},
                'sources': sources, 'workiq': {k2: w.get(k2) for k2 in ('collected', 'why', 'window', 'host', 'calls', 'skipped') if k2 in w}, 'warnings': warn},
        'account': {'name': name, 'tpid': str(acc['id']), 'ou': ro.get('ou') or '', 'segment': acc.get('seg') or '', 'industry': fl.get('industry') or '', 'vertical': vert,
                    'territory': ro.get('atu') or '', 'resolvedFrom': (N['roster'].get('scope') or {}).get('resolvedFrom', ''), 'fictional': fixture,
                    'resolution': {'query': str((N['roster'].get('scope') or {}).get('input') or ''), 'how': (N['roster'].get('scope') or {}).get('resolvedFrom', ''),
                                   'otherMatches': int((N['roster'].get('scope') or {}).get('others') or 0)},
                    'msxAccounts': [{'id': x.get('id'), 'name': x.get('name')} for x in ((N.get('programs') or {}).get('msxAccounts') or [])[:5]]},
        'usage': usage, 'positioning': positioning,
        'workiq': {k2: w.get(k2) for k2 in ('collected', 'why', 'summary', 'timeline', 'asks', 'decisions', 'stakeholders', 'documents', 'followUps', 'positioned') if k2 in w},
        'handoff': {
            'useCases': ucs, 'useCasesBasis': basis, 'useCasesNote': note, 'emphasis': emph,
            'prepGuide': {
                'meta': {'tpid': str(acc['id']), 'vertical': vert, 'ou': ro.get('ou') or '', 'segment': acc.get('seg') or ''},
                'snapshot': [{'label': 'Archetype', 'value': A['name']}, {'label': 'IQ depth', 'value': 'Tier %d: %s' % (R['tier'], positioning['tierText'])},
                             {'label': 'Entry IQ', 'value': IQN.get(e) or 'None yet'},
                             {'label': 'Lead usage play', 'value': K['USEP'][R['use'][0]]['n'] if R['use'] else 'None'},
                             {'label': 'First commercial motion', 'value': K['MOTION'][R['seq'][0]]['n'] if R['seq'] else 'None'},
                             {'label': 'IQ pipeline', 'value': '%s (%s)' % (K['PSTATE'][q['state']], K['PCASE'][q['case']]['t'])}],
                'usageHeadline': usage_facts(R),
                'opportunities': [{'name': '%s (%s)' % (m['name'], m['id']), 'stage': m['stage'] or m['status'], 'area': m['workload'] or '', 'play': IQN.get(m['iq'], ''),
                                   'pipe': '%s %s · %s · %s' % (fm(m['fy']), per['fy'], m['status'], m['commitment'])} for m in milestones],
                'usage6m': usage['monthly'],
                'discovery': [{'q': d['q'], 'listen': K['LISTEN'][i % len(K['LISTEN'])] if K['LISTEN'] else ''} for i, d in enumerate(disc)],
                'talkTrack': talk,
                'objections': [{'q': o['hear'], 'a': o['say']} for o in positioning['objections']],
                'engagement': ['Technical Workshop, %s module: %s' % (module, positioning['engagement']['path'])] + ['%s (%s): %s' % (s['k'], s['s'], s['d']) for s in K['ENGAGE']['stages']],
                'nextSteps': positioning['nextSteps'],
                'commercial': [{'motion': x['name'], 'why': x['why'], 'line': x['line']} for x in positioning['motions']['items']],
                'commercialAsOf': comm.get('asOf')},
            'nextPrompt': next_prompt(name, ucs[0], emph, bpath),
            'scaffold': 'python3 assets/scaffold.py --account-brief "%s" --out <work-folder>' % bpath},
        'guardrails': K['GUARDRAILS'] + ['This brief, its usage numbers, its archetype and its Work IQ context are Microsoft Confidential: they never go into a demo, a '
                                         'customer email or anything a customer sees.'],
    }
    return brief


def do_build(a):
    today = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    brief = make_brief(a.run, today, a.peer_page, a.brief_path)
    out = os.path.join(a.run, 'account-brief.json')
    save_json(out, brief)
    errs, warns = check_brief(brief)
    page = render(brief)
    name = '%s%s - Microsoft IQ account positioning brief - %s - Microsoft Confidential.html' % (
        'FICTIONAL EXAMPLE - ' if brief['run']['mode'] == 'fixture' else '', re.sub(r'[\\/:*?"<>|]', ' ', brief['account']['name']).strip(), today.isoformat())
    hp = os.path.join(a.run, name)
    open(hp, 'w', encoding='utf-8').write(page)
    P = brief['positioning']
    return {'status': 'complete' if not errs else 'check failed', 'brief': out, 'html': hp, 'errors': errs, 'warnings': warns + brief['run']['warnings'],
            'account': brief['account']['name'], 'archetype': P['archetype']['name'], 'tier': P['tier'], 'entryIq': P['entryName'],
            'usagePlays': [x['k'] for x in P['usagePlays']], 'motions': P['motions']['sequence'], 'useCases': len(brief['handoff']['useCases']),
            'useCasesBasis': brief['handoff']['useCasesBasis'], 'notCollected': [m['label'] for s in brief['usage']['services'] for m in s['metrics'] if not m['collected']]}
# ------------------------------------------------------------------------------------------ report: the brief -> one self-contained HTML page
E = lambda s: html.escape(str(s if s is not None else ''))


def md(s):
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', E(s))
    t = re.sub(r'(?<![/\w])(https?://[^\s<)"]+)', r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r'(?<![/\w.])(aka\.ms/[A-Za-z0-9_/-]+)', r'<a href="https://\1" target="_blank" rel="noopener">\1</a>', t)
    # the Web IQ access check links its "Web IQ page", wherever the brief says it
    return t.replace(E(WQ_ACCESS), E(WQ_ACCESS).replace(WQ_PAGE[0], '<a href="%s" target="_blank" rel="noopener">%s</a>' % (WQ_PAGE[1], WQ_PAGE[0]), 1))


def ul(items, cls=''):
    items = [x for x in items or [] if x]
    return ('<ul%s>' % (' class="%s"' % cls if cls else '') + ''.join('<li>%s</li>' % md(x) for x in items) + '</ul>') if items else ''


def chip(iq):
    return '<span class="iq" style="--c:%s"><i></i>%s</span>' % (IQV[iq], IQN[iq]) if iq in IQN else ''


def lvp(lv):
    return '<span class="pill lv-%s">%s</span>' % (lv, {'hi': 'High', 'em': 'Emerging', 'no': 'None'}.get(lv, lv))


GROUPS = [('Overview', [('signals', 'From signals to agents', 'What the account\u2019s usage, your work context and its IQ pipeline point to, the use cases '
                                                            'they support, and how each use case grows with the IQs and agents. Pick a use case to follow it.')]),
          ('The account', [('usage', 'Usage across services', 'What the account runs today, GitHub first, with the source and period of every number.'),
                           ('starts', 'Where the IQ starts', 'The five layers against their bars, the archetype, the entry IQ and the next bar to reach.')]),
          ('What to say and do', [('say', 'What to say', 'The opener from the account\u2019s own usage, the entry IQ and the value of the other IQs.'),
                                  ('next', 'Next steps', 'What to do at this account, in order, from its own numbers.'),
                                  ('plays', 'Plays the usage opens', 'The usage plays and the Frontier Accelerate plays that fit.'),
                                  ('patterns', 'IQ patterns that fit', 'Ways to tie the IQs together, tested on this account\u2019s usage, with release states per capability.'),
                                  ('commercial', 'Commercial motions', 'Fabric Go Big, Foundry Go Big and AI Flex Plan in the order they build on each other. Internal: confirm before quoting.'),
                                  ('engage', 'Engagement path', 'Technical Workshop, then Demonstrate, Validate and Scale.')]),
          ('Your context and the build', [('workiq', 'Your Work IQ context', 'What has happened with this account in your own work: meetings, threads, people, asks and follow-ups.'),
                                          ('discovery', 'Discovery and objections', 'What to ask, what to listen for and how to answer.'),
                                          ('usecases', 'Use cases and the build', 'Ranked use cases with their evidence, the IQ emphasis and the prompt that builds the experience.'),
                                          ('method', 'Sources and method', 'Every source, the bars, what was not collected and the guardrails.')])]


def _usage_html(b):
    U = b['usage']
    cards = []
    for s in U['services']:
        col = IQV.get(s.get('iq'), s.get('c') or 'var(--brand)')
        rows = ''.join('<div class="met"><span>%s<span class="src">%s · %s</span></span><b class="%s"%s>%s</b></div>' % (
            E(m['label']), E(m['source']), E(m['period']), 'nc' if not m['collected'] else 'nr' if m['display'] == 'none on record' else '',
            ' title="%s"' % E(m.get('why', '')) if m.get('why') else '', E(m['display'])) for m in s['metrics'])
        cards.append('<div class="card" style="--c:%s"><h4>%s</h4>%s</div>' % (col, E(s['n']), rows))
    h = '<div class="svc">%s</div>' % ''.join(cards)
    M = U['monthly']
    if M['series']:
        mx = lambda vals: max(vals) or 1
        h += '<h3>The last six closed months</h3><div class="tw"><table><tr><th>ACR by service</th>' + ''.join('<th class="r">%s</th>' % E(m) for m in M['months']) + '<th>Trend</th><th>Source</th></tr>'
        for se in M['series']:
            bars = ''.join('<i style="height:%d%%"></i>' % max(4, round(100 * x / mx(se['values']))) for x in se['values'])
            h += '<tr><td>%s</td>%s<td><div class="bars">%s</div></td><td class="note">%s</td></tr>' % (E(se['name']), ''.join('<td class="r">%s</td>' % fm(x) for x in se['values']), bars, E(se['source']))
        h += '</table></div>'
    nc = [m['label'] for s in U['services'] for m in s['metrics'] if not m['collected']]
    if nc:
        h += '<div class="callout gap"><b>Not collected</b>%s. These are shown as not collected and never estimated; the rest of the brief does not depend on them.</div>' % E(join(nc))
    return h


def _starts_html(b):
    P = b['positioning']
    A = P['archetype']
    h = ('<div class="cols"><div class="card"><h4>Archetype</h4><p><span class="arch" style="--c:%s">%s</span></p><p>%s</p><p class="note"><b>Rule:</b> %s</p></div>'
         '<div class="card"><h4>Entry IQ</h4><p>%s %s</p><p>%s</p><p class="note">IQ depth: tier %d, %s.</p></div></div>') % (
        E(A['color']), E(A['name']), md(A['why']), md(A['rule']), chip(P['entryIq']) or '<b>None yet</b>',
        ('<b>&ldquo;' + E(P['entryQuestion']) + '&rdquo;</b>') if P['entryQuestion'] else '', md(P['entrySay']), P['tier'], E(P['tierText']))
    names = {u['rank']: u['name'] for u in b['handoff']['useCases']}
    hits = {s['id']: [l['uc'] for l in s['links']] for s in signals_model(b)['signals'] if s['group'] == 'usage'}
    h += ('<h3>The five layers against their bars</h3><div class="tw"><table class="layers"><tr><th>Layer</th><th>Level</th><th>What the data shows</th><th>The next bar</th>'
          '<th>Use cases</th></tr>') + ''.join(
        '<tr><td>%s<div class="note">%s</div></td><td>%s</td><td>%s</td><td>%s</td><td class="ucs">%s</td></tr>' % (
            E(L['name']), E(L['represents']), lvp(L['level']), E('; '.join(L['evidence'])), E(L['next']),
            ''.join(_ucl(r, names) for r in hits.get('sg-u-' + str(L.get('layer') or '').lower(), [])) or '<span class="note">none</span>')
        for L in P['layers']) + '</table></div>'
    if P['overlays']:
        h += '<h3>Overlays</h3>' + ul(['**%s.** %s' % (o['name'], o['d']) for o in P['overlays']])
    dp = P['dataPath']
    h += '<h3>Fabric IQ data path: %s</h3><p>%s. %s</p>' % (E(dp['t']), md(dp['lead']), md(dp.get('d', '')))
    pr = P['priority']
    h += '<div class="callout"><b>Priority</b>%s%s</div>' % (('<b>%s</b> on %s. ' % (E(pr['value']), E(pr['scope']))) if pr.get('shown') else '', md(pr['why']))
    return h


def _say_html(b):
    P = b['positioning']
    A = P['archetype']
    h = '<div class="callout"><b>Open with</b><span class="lead">%s</span></div>' % md(P['opener'])
    if P['otherIqs']:
        h += '<h3>The value of the other IQs</h3><table><tr><th>IQ</th><th>What it adds to %s</th></tr>%s</table>' % (
            E(P['entryName']), ''.join('<tr><td>%s</td><td>%s</td></tr>' % (chip(x['iq']), md(x['adds'])) for x in P['otherIqs']))
    fq = kit()['FRAME'].get('fourQ') or []
    if fq:
        h += '<h3>One question per IQ</h3><p>' + ' '.join('%s <b>&ldquo;%s&rdquo;</b>' % (chip(x['iq']), E(x['q'])) for x in fq) + '</p>'
    h += '<h3>How to run the conversation (%s)</h3><ol class="steps">%s</ol>' % (E(A['short']), ''.join('<li>%s</li>' % md(s) for s in A['steps']))
    if A['watch']:
        h += '<h3>Watch</h3>' + ul(A['watch'])
    return h


def _plays_html(b):
    P, K = b['positioning'], kit()
    det = {'ttd': K['TTD'].get('steps') or [], 'fiqsp': (K['FIQSP'].get('points') or [])[:2] + [K['FIQSP'].get('care', '')],
           'cowork': [K['WIQUSE'].get('line', ''), K['WIQUSE'].get('meter', ''), K['WIQUSE'].get('next', '')],
           'pillars': ['%s: %s' % (x['n'], x['d']) for x in K['FADOPT'].get('pillars') or []], 'ghiq': ['%s: %s' % (x['t'], x['d']) for x in K['GHIQ'].get('steps') or []]}
    h = ''
    if P['usagePlays']:
        for u in P['usagePlays']:
            h += '<div class="card" style="margin:10px 0"><h4>%s</h4><p>%s</p>%s</div>' % (E(u['name']), md(u['line']), ul(det.get(u['k'])))
    else:
        h += '<p>No usage play is open on this account yet.</p>'
    if P['frontierPlays']:
        h += '<h3>Frontier Accelerate plays that fit</h3><table><tr><th>Play</th><th>When</th><th>What</th></tr>' + ''.join(
            '<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>' % (E(p['name']), md(p['when']), md(p['d'])) for p in P['frontierPlays']) + '</table>'
    return h


def _patterns_html(b):
    P = b['positioning']
    if not P['patterns']:
        return '<p>No IQ pattern fits the usage on record yet. Start from the archetype\u2019s starter scenarios.</p>'
    h = ''
    for p in P['patterns']:
        h += ('<div class="card" style="margin:10px 0"><h4>%s %s</h4><p><b>Why here:</b> %s</p><p>%s</p><div class="cols"><div><h4>How</h4>%s</div><div><h4>Where it runs</h4>%s'
              '<h4>Release states (verify before quoting)</h4><p class="note">%s</p></div></div><p><b>Say:</b> %s</p><p><b>Ask:</b> %s</p></div>') % (
            E(p['name']), ''.join(chip(x) for x in p['iqs']), md(p['why']), md(p['line']), ul(p['how']), ul(p['where']), md(p['status']), md(p['say']), md(p['ask']))
    return h


def _commercial_html(b):
    M = b['positioning']['motions']
    h = '<p class="lead">%s</p>' % md(M['line'])
    for i, x in enumerate(M['items']):
        h += '<div class="card" style="margin:10px 0"><h4>%d · %s</h4><p><b>%s.</b> %s</p>' % (i + 1, E(x['name']), md(x['why']), md(x['line']))
        if x['levers']:
            h += '<table><tr><th>Lever</th><th>Value</th><th>Detail</th></tr>' + ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (E(l['t']), E(l['v']), md(l['d'])) for l in x['levers']) + '</table>'
        h += '</div>'
    if not M['items']:
        h += '<p>Below threshold: no commercial motion yet.</p>'
    h += '<p><b>AI Flex Plan path:</b> %s: %s.</p>' % (E(M['path']['t']), md(M['path']['s']))
    h += '<div class="callout %s"><b>Dated guidance</b>As of %s. %s</div>' % ('gap' if M['stale'] else '', E(M['asOf']), md(M['internal']))
    return h


def _engage_html(b):
    G, P = b['positioning']['engagement'], b['positioning']
    h = '<div class="callout"><b>Engage</b>Technical Workshop, <b>%s</b> module. %s</div>' % (E(G['module']), md(G['path']))
    h += '<table><tr><th>Stage</th><th></th><th>What it proves</th></tr>' + ''.join('<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>' % (E(s['k']), E(s['s']), md(s['d'])) for s in G['stages']) + '</table>'
    if G['phases']:
        h += '<h3>How the workshop runs</h3><ol class="steps">%s</ol>' % ''.join('<li>%s</li>' % md(x) for x in G['phases'])
    if G['frontierPublic']:
        h += '<p class="note">%s</p>' % md(G['frontierPublic'])
    hub = P.get('hub')
    if hub:
        h += '<h3>Envision it first</h3><p>%s experience in the IQ Experience Hub: <b>%s</b>, %s. <a href="%s" target="_blank" rel="noopener">Open it</a>.</p>' % (
            'The' if hub['kind'] == 'named' else 'The industry (fictional)', E(hub['title']), E(hub['line']), E(hub['url']))
    h += '<p class="note">Make it real once the outcome is defined: the experience builder\u2019s prep guide lays out the build paths for the chosen use case.</p>'
    return h


def _workiq_html(b):
    W = b['workiq']
    if not W.get('collected'):
        return '<div class="callout gap"><b>Not collected</b>%s Read your own Work IQ context for this account (read only), then rebuild the brief.</div>' % md(W.get('why', ''))
    r = b['run'].get('workiq') or {}
    win, sk, calls = r.get('window') or {}, r.get('skipped') or {}, r.get('calls') or {}
    h = '<p class="lead">%s</p>' % md(W.get('summary', ''))
    h += '<p class="note">Read only, from your own Microsoft 365: %s%s%s. %d item%s skipped as sensitive (HR, health, legal or personal), never described.</p>' % (
        ('the %s days to %s' % (win.get('days'), win.get('to'))) if win else 'your recent work', (', ' + ', '.join('%s %s' % (v2, k2) for k2, v2 in calls.items() if v2)) if calls else '',
        (' (unavailable: %s)' % ', '.join(sk.get('unavailable'))) if sk.get('unavailable') else '', jr(sk.get('sensitive') or 0), '' if jr(sk.get('sensitive') or 0) == 1 else 's')
    names = {u['rank']: u['name'] for u in b['handoff']['useCases']}
    cites = {}
    for u in b['handoff']['useCases']:
        for x in u.get('evidence') or []:
            if isinstance(x, dict) and x.get('ref') and u['rank'] not in cites.setdefault(x['ref'], []):
                cites[x['ref']].append(u['rank'])
    sup = lambda ref: ('<span class="sup">Supports %s</span>' % ''.join(_ucl(r, names) for r in cites[ref])) if cites.get(ref) else ''
    if W.get('timeline'):
        h += '<h3>What has happened</h3><ul class="tl">' + ''.join('<li id="wi-%s"><span class="d">%s · %s</span>%s<br><b>%s</b>%s%s</li>' % (
            E(t.get('id', '')), E(t.get('date', '')), E(t.get('kind', '')), sup(t.get('id')),
            (('<a href="%s" target="_blank" rel="noopener">%s</a>' % (E(t['link']), E(t.get('title', '')))) if t.get('link') else E(t.get('title', ''))),
            (' — ' + md(t['what'])) if t.get('what') else '', ('<div class="note">%s</div>' % E(', '.join(t['who']))) if t.get('who') else '') for t in W['timeline']) + '</ul>'
    if W.get('stakeholders'):
        h += '<h3>Who is involved</h3><table><tr><th>Name</th><th>Role</th><th>Organization</th><th>Last touch</th><th>Notes</th></tr>' + ''.join(
            '<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (E(s.get('name')), E(s.get('role')), E(s.get('org')), E(s.get('lastTouch')), md(s.get('notes', '')))
            for s in W['stakeholders']) + '</table>'
    cols = ''
    if W.get('asks'):
        cols += '<div><h3>Open asks</h3>%s</div>' % ul(['%s%s' % (x.get('text', ''), (' (%s, %s)' % (x.get('from', ''), x.get('date', ''))).replace(' (, )', '')) for x in W['asks']])
    if W.get('decisions'):
        cols += '<div><h3>Decisions</h3>%s</div>' % ul(['%s%s' % (x.get('text', ''), (' (%s)' % x['date']) if x.get('date') else '') for x in W['decisions']])
    if cols:
        h += '<div class="cols">%s</div>' % cols
    if W.get('followUps'):
        h += '<h3>Follow-ups and next steps</h3><table><tr><th>Follow-up</th><th>Owner</th><th>Due</th><th>Status</th></tr>' + ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (md(x.get('text')), E(x.get('owner')), E(x.get('due')), E(x.get('status'))) for x in W['followUps']) + '</table>'
    if W.get('documents'):
        h += '<h3>Documents</h3><ul>' + ''.join('<li id="wi-%s">%s%s%s%s</li>' % (
            E(d.get('id', '')), ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (E(d['link']), E(d.get('title', '')))) if d.get('link') else E(d.get('title', '')),
            (' (%s)' % E(d['date'])) if d.get('date') else '', (': ' + md(d['why'])) if d.get('why') else '', sup(d.get('id'))) for d in W['documents']) + '</ul>'
    if W.get('positioned'):
        h += '<h3>Already positioned</h3><table><tr><th>What</th><th>When</th><th>Reaction</th></tr>' + ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (md(x.get('what')), E(x.get('when')), md(x.get('reaction'))) for x in W['positioned']) + '</table>'
    return h


def _discovery_html(b):
    P = b['positioning']
    h = '<table><tr><th>#</th><th>Ask</th><th>About</th></tr>' + ''.join('<tr><td>%d</td><td>%s</td><td class="note">%s</td></tr>' % (i + 1, md(d['q']), E(d['group'])) for i, d in enumerate(P['discovery'])) + '</table>'
    h += '<h3>Listen for</h3>' + ul(P['listenFor'])
    h += '<h3>Objections</h3><table><tr><th>They say</th><th>You say</th></tr>' + ''.join('<tr><td>%s</td><td>%s</td></tr>' % (md(o['hear']), md(o['say'])) for o in P['objections']) + '</table>'
    return h


def _usecases_html(b):
    Hd = b['handoff']
    h = '<div class="callout %s"><b>%s</b>%s</div>' % ('' if Hd['useCasesBasis'] == 'work-context' else 'gap', 'From your work context' if Hd['useCasesBasis'] == 'work-context' else 'Starters',
                                                       md(Hd['useCasesNote']))
    rt = {'prompt': 'Foundry prompt agent', 'hosted': 'Foundry hosted agent', 'copilot-studio': 'Copilot Studio agent'}
    for u in Hd['useCases']:
        ev = ''.join('<li>%s · %s · %s</li>' % (E(x.get('kind', '')), E(x.get('date', '')), ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (E(x['link']), E(x.get('title', ''))))
                                                if x.get('link') else E(x.get('title') or x.get('ref', ''))) for x in u.get('evidence') or [])
        ag = ''
        if u.get('agents'):
            ag = '<div class="tw"><table><tr><th>Agent</th><th>Runtime</th><th>IQ sources</th><th>Human approval</th></tr>' + ''.join(
                '<tr><td><b>%s</b><div class="note">%s</div></td><td>%s%s</td><td>%s</td><td>%s</td></tr>' % (
                    E(a.get('name')), E(a.get('job', '')), E(rt.get(a.get('runtime'), a.get('runtime'))), (' · ' + E(a['framework'])) if a.get('framework') else '',
                    ''.join(chip(x) for x in a.get('iqs') or []) + ('<div class="note">%s</div>' % E('; '.join(a['sources'])) if a.get('sources') else ''), E(a.get('approval', '')))
                for a in u['agents']) + '</table></div>'
        orch = u.get('orchestration') or {}
        h += ('<div class="uc" id="uc-%d"><div class="uc-h"><span class="uc-n">%d</span><div><b>%s</b>%s<div>%s%s</div></div></div><p>%s</p>%s%s%s%s<p class="note">%s%s · '
              '<a href="#sg-p%d" data-uc="%d">See how it grows</a></p></div>') % (
            u['rank'], u['rank'], E(u['name']), (' <span class="pill">%s</span>' % E(u['department'])) if u.get('department') else '', ''.join(chip(x) for x in u.get('iqs') or []),
            (' <span class="pill">%s</span>' % E(u['patternName'])) if u.get('patternName') else '', md(u.get('why', '')),
            ('<ul class="ev">%s</ul>' % ev) if ev else '', ag, ('<p class="note"><b>Orchestration:</b> %s%s</p>' % (E(orch.get('pattern', '')), (' — ' + E(orch['how'])) if orch.get('how') else '')) if orch else '', _wq_line(u),
            'Persona: ' + E(', '.join(p.get('role', '') for p in u.get('personas') or [])), ' · Lead experience: ' + E(u.get('leadExperience', '')), u['rank'], u['rank'])
    em = Hd['emphasis']
    h += '<h3>IQ emphasis</h3><p>%s %s</p><p class="note">%s</p>' % (' → '.join(chip(x) for x in em['order']), '', md(em['why']))
    h += '<h3>Build the experience</h3><p>Run this in the agent that has the field experience builder:</p><div class="prompt" id="next-prompt">%s</div><p><button class="btn primary" data-copy="next-prompt">Copy the prompt</button></p>' % E(Hd['nextPrompt'])
    h += '<p class="note">From a terminal, the experience builder starts from this brief with <code>%s</code>.</p>' % E(Hd['scaffold'])
    return h


def _resolved_text(acc):
    res = acc.get('resolution') or {}
    if str(res.get('how') or '').startswith('tpid'):
        return 'Resolved from TPID %s' % (res.get('query') or acc.get('tpid'))
    if not res.get('query'):
        return ''
    n = int(res.get('otherMatches') or 0)
    return "Resolved from '%s'; %s" % (res['query'], 'no other matches' if not n else '%d other match%s' % (n, '' if n == 1 else 'es'))


def _method_html(b):
    R = b['run']
    acc = b['account']
    res = acc.get('resolution') or {}
    h = '<p><b>Account.</b> %s%s. To use a different account, start a new run folder: <code>account.py resolve --run &lt;new run folder&gt; --tpid &lt;tpid&gt;</code>, then pull and build.</p>' % (
        E(_resolved_text(acc) or 'Resolved'), (' (%s)' % E(res.get('how'))) if res.get('how') and not str(res.get('how')).startswith(('name', 'tpid')) or str(res.get('how', '')).startswith('name (') else '')
    if (b['positioning'].get('entryNote') or ''):
        h += '<p><b>Entry IQ.</b> %s</p>' % md(b['positioning']['entryNote'])
    h += '<table><tr><th>Source</th><th>Workspace</th><th>Status</th></tr>' + ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        E(s['name']), E(s['workspace']), 'read' if s['collected'] else '<span class="nc">not collected</span>') for s in R['sources']) + '</table>'
    p = R['period']
    h += '<p>Last closed month <b>%s</b> (%s); ACR over the 12 months %s; IQ pipeline for %s, milestones created to %s. Pulled %s%s.</p>' % (
        E(p['lastClosedMonthName']), E(p['fiscalYear']), E(p['window12']), E(p['fiscalYear']), E(p['pipelineAsOf']), E(R['pulled'] or 'n/a'),
        (' (%s calls, %s, %s)' % (R['runtime']['calls'], E(R['runtime']['mode']), E(R['runtime']['auth']))) if R['runtime'].get('calls') else '')
    if b['positioning']['pipeline'].get('note'):
        h += '<p><b>IQ pipeline.</b> %s</p>' % E(b['positioning']['pipeline']['note'])
    h += ('<h3>The bars</h3><p class="note">Work IQ: 1,000 Copilot seats emerging, 10,000 or wall to wall high. Fabric IQ: 1,000 Power BI users or $50K Fabric or Databricks emerging; '
          '10,000 users (or 1,000 at half the eligible seats) or $250K high. Foundry IQ: $10K Azure AI Search (or the Tools & IQ pillar) emerging, $50K high. Web IQ: $1K emerging, $15K high. '
          'Agent builders: $50K Foundry builders, Copilot Studio emerging, 5M agent tokens or a 1%% share emerging; $250K, Copilot Studio at scale, or 5M tokens with a 5%% share high. '
          'The archetype is the first match: Compound IQ, IQ-ready, Work IQ-led, Fabric IQ-led, Foundry IQ-led, Emerging, Below threshold. These are the propensity view\u2019s rules '
          '(scripts/miq_lib/rules.py), unchanged. Archetypes direct effort; they are not a forecast or a measure of IQ adoption.</p>')
    h += '<h3>Guardrails</h3>' + ul(b['guardrails'])
    if R['warnings']:
        h += '<h3>Warnings from the build</h3>' + ul(R['warnings'])
    pv = kit().get('_provenance') or {}
    h += '<p class="note">Positioning content from %s (exported %s).</p>' % (E(pv.get('source', '')), E(pv.get('exported', '')))
    return h


# ------------------------------------------------------------------------------------------ report: From signals to agents (the first section)
# The use-case explorer's generic words (its assets/explorer.py GENERIC), so the brief and the explorer suggest the same links
SIG_GENERIC = set("""about across after also among and are back based been before being between both but can could each every from
further have into just more most must only other over same should some such than that their them then there these they this those
through under using very what when where which while will with within without your ours its fictional synthetic example microsoft
azure foundry fabric search bing grounding copilot studio agent agents service services databricks dbu data platform program programme
programs phase pilot proof concept expansion consumption workload workloads opportunity account accounts deal renewal usage capacity
knowledge base model models analytics insight insights assistant solution solutions project initiative enablement implementation
deployment migration modernization modernisation scale adoption agentic intelligence enterprise global team teams company group
business plan plans new next first wave stage""".split())
LAYER_IQ = {'W': 'work', 'B': 'fabric', 'K': 'foundry', 'X': 'web'}
IQ_LAYER = {v: k for k, v in LAYER_IQ.items()}
RT = {'prompt': 'Foundry prompt agent', 'hosted': 'Foundry hosted agent', 'copilot-studio': 'Copilot Studio agent'}
KINDS = {'meeting': 'Meeting', 'mail': 'Mail', 'chat': 'Chat', 'document': 'Document'}
# Microsoft Learn, word for word (no release states, dates or prices)
LEARN = {'iq': ('What is Fabric IQ?', 'https://learn.microsoft.com/fabric/iq/overview'),
         'hosted': ('What are hosted agents?', 'https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents'),
         'orch': ('Workflow orchestrations', 'https://learn.microsoft.com/agent-framework/workflows/orchestrations/')}
IQ_PROVIDES = {'work': 'Work IQ provides context on how employees work', 'fabric': 'Fabric IQ provides context on business entities and data',
               'foundry': "Foundry IQ provides context on an organization's policies and authoritative documents", 'web': 'Web IQ provides context from the web'}
HOSTED_LEARN = 'Hosted agents are containerized agentic AI applications that run on Agent Service.'
ORCH = [('sequential', 'Sequential', 'Agents execute one after another in a defined order'), ('concurrent', 'Concurrent', 'Agents execute in parallel'),
        ('handoff', 'Handoff', 'Agents transfer control to each other based on context'), ('group chat', 'Group Chat', 'Agents collaborate in a shared conversation'),
        ('magentic', 'Magentic', 'A manager agent dynamically coordinates specialized agents')]
APPROVAL_LEARN = 'Agents can use approval-required tools that pause the workflow for human review before execution.'
# Make it real: the build paths of the field experience builder's Seller Prep Guide, word for word (its paths and "Which path, when").
# MAKE_IT_REAL is the slot for a make-it-real skill: empty here, so the brief shows the guide's two paths and names no such skill. The
# release that ships one fills it (skill: its name, wrapped in code where the lead names it; lead; paths: (path, name, what, rows)).
MAKE_IT_REAL = {"skill": "", "lead": "", "paths": []}
MIR_LEAD_NOW = ('Two ways to turn this demo into working agents. Both start from the same scenario, the same agents and the same human decision, '
                'so the build matches what the room saw.')
MIR_PATHS_NOW = [('Path 1', 'IQ Accelerator', 'The Microsoft IQ reference solution, adapted into an industry pack',
                  [('Choose it when', 'The customer wants the full Microsoft IQ reference solution, adapted into an industry pack'),
                   ('You get', 'Data, ontology, knowledge base, agents, toolboxes and evaluation, deployed with azd up')]),
                 ('Path 2', 'Agentic Loop', 'Build with GitHub Copilot, run on Microsoft Foundry: SDD or Rapid',
                  [('SDD', 'A new Foundry project, built from an approved spec'), ('You get', 'Spec, agents, contracts, tests and a deployment plan'),
                   ('Rapid', 'An existing Foundry project the team has explicitly chosen'), ('You get', 'Agents built and verified locally, ready for an approved deployment')])]
MIR_NOTE = 'Keep the customer on the public accelerator; the IQ Accelerator and its industry packs are for Microsoft and partner builders.'
# Web IQ Playground: the vocabulary shared with the customer edition (webiq-vocabulary.json, agreed with its builder), word for word. The brief
# states no access or release state, price or performance figure: the seller checks the current access on the Web IQ page before offering it.
WQ_PLAY = {'cta': 'Test it in the Web IQ Playground', 'link': 'Open the Web IQ Playground', 'url': 'https://webiq.microsoft.ai/playground'}
WQ_PAGE = ('Web IQ page', 'https://www.microsoft.com/en-us/webiq')
WQ_PORTAL = ('Web IQ portal', 'https://webiq.microsoft.ai/')
WQ_ACCESS = 'Check the current access on the Web IQ page before you offer it.'
# Each vertical: its name, the Web IQ portal's own one-line description, what to look for in the results, and a tip for the Playground's form
WQ_VERT = {'auto': ('Auto', 'Typed multi-answer evidence with result-scoped citations.',
                    'Which types of results it picked, and the citations that come with each piece of evidence.', 'Try Mode: Advanced as well.'),
           'web': ('Web', 'Ground AI experiences with up-to-date web results.',
                   'Passages that answer the question, not just links, each with its source and when it was crawled.', ''),
           'news': ('News', 'Find recent, trusted news from the web.', 'The source and the publish time on every article, and how recent the newest one is.',
                    "Set Freshness to Week for this week's articles only."),
           'images': ('Images', 'Find relevant images with rich metadata and filtering options.', 'The page each image comes from, so it is never used without its source.', ''),
           'videos': ('Videos', 'Find relevant videos with AI-generated summaries and key moments.', 'The publisher and the date of each video.', ''),
           'places': ('Places', 'Find local places with details, reviews, photos, and opening hours.',
                      'Addresses, phone numbers and opening hours as fields an agent can use, not text to parse.', ''),
           'browse': ('Browse', 'Retrieve web page content from a URL.', 'The passages of that one page that answer the question.', 'Put the page in URL and the question in Query.')}
WQ_PASTE = 'Paste it into Search Query, then Send Request.'
WQ_SYN = {'video': 'videos', 'image': 'images', 'place': 'places'}
# The verticals a use case needs, from its own words, when usecases.json names none ('web' is implied, so it is listed only when nothing fits)
WQ_CUES = (('news', r'regulat|\brules?\b|guidance|\blaws?\b|recall|alert|\bmarkets?\b|announce|\bnews\b|competit|outside event'),
           ('images', r'\bimages?\b|photo|packaging|\blabels?\b|visual'),
           ('videos', r'\bvideos?\b|tutorial'),
           ('places', r'\bstores?\b|\blocations?\b|clinic|pharmac|provider director|address|opening hours|\bbranch(?:es)?\b|(?<!web )\bsites?\b'),
           ('browse', r'web ?sites?|web ?pages?|documentation|\bfilings?\b|public (?:guidance|notices?|records?)'))
# Words a sample query never carries: access, release or performance states (topics such as pricing stay allowed)
WQ_STATE = (r'\b(?:limited access|private preview|public preview|in preview|generally available|general availability|broadly available|latency|'
            r'milliseconds|benchmarks?|per 1,?000 (?:calls|queries|requests|transactions))\b')
# A sentence of the brief that names Web IQ never states its access or release state: none of WQ_STATE, the release words or the access
# phrasings the positioning content used. The access check (WQ_ACCESS) is exempt: it is the one thing the brief says about access.
WQ_CLAIM = re.compile(WQ_STATE + r'|\b(?:GA|preview|beta)\b|\bavailab\w* to (?:every|all)\b|\bbroad(?:ly)? availab\w*|\bno waitlist\b|\bpaid subscription\b', re.I)
# Starters: one public query for each pattern or scenario that draws on Web IQ, from the account's public name and its vertical
WQ_STARTER = {'p:market': (['news', 'browse'], '{name} news and {vert} regulation changes this month'),
              'p:agents': (['auto'], 'What has {name} announced publicly this month?'),
              's:brief': (['auto', 'news'], 'Latest news and announcements from {name} this quarter'),
              's:supplier': (['news'], 'Supplier disruptions, port closures and severe weather affecting {vert} supply chains this week'),
              's:market': (['news'], '{name} competitors: product launches and news this month'),
              '': (['auto'], 'What is new at {name} this month?')}
SG_STAGES = (('Signals', 'What we saw'), ('Use case', 'What the signals point to'), ('IQ', 'Which IQs it draws on'), ('Agents', 'How it grows'))
SG_ICONS = ('<svg class="sg-sprite" aria-hidden="true" focusable="false"><defs>'
            '<symbol id="sgi-meeting" viewBox="0 0 16 16"><rect x="2" y="3" width="12" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/>'
            '<path d="M2 6.5h12M5.5 1.5v3M10.5 1.5v3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>'
            '<symbol id="sgi-mail" viewBox="0 0 16 16"><rect x="1.5" y="3" width="13" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/>'
            '<path d="M2.5 4.5 8 9l5.5-4.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></symbol>'
            '<symbol id="sgi-chat" viewBox="0 0 16 16"><path d="M2.5 3h11a1 1 0 0 1 1 1v6.5a1 1 0 0 1-1 1H7.5L4.5 14v-2.5h-2a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z" '
            'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></symbol>'
            '<symbol id="sgi-document" viewBox="0 0 16 16"><path d="M4 1.5h5L12.5 5v8.5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-11a1 1 0 0 1 1-1z" fill="none" '
            'stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M9 1.5V5h3.5M5.5 8.5h5M5.5 11h3.5" fill="none" stroke="currentColor" '
            'stroke-width="1.5" stroke-linecap="round"/></symbol>'
            '<symbol id="sgi-milestone" viewBox="0 0 16 16"><path d="M8 1.5 14.5 8 8 14.5 1.5 8z" fill="currentColor"/></symbol>'
            '<symbol id="sgi-starter" viewBox="0 0 16 16"><path d="M8 1.5l1.9 4.2 4.6.5-3.4 3.1 1 4.5L8 11.5l-4.1 2.3 1-4.5L1.5 6.2l4.6-.5z" fill="none" '
            'stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></symbol></defs></svg>')


def _sig_terms(s, drop=()):
    """The distinctive words of s, as the use-case explorer reads them: four letters or more, stemmed, without the generic words."""
    out = set()
    for w in re.findall(r'[a-z][a-z0-9]+', str(s or '').lower().replace('\u2019', "'")):
        if len(w) > 4 and w.endswith('ies'):
            w = w[:-3] + 'y'
        elif len(w) > 4 and w.endswith('sses'):
            w = w[:-2]
        elif len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is')):
            w = w[:-1]
        if len(w) >= 4 and w not in SIG_GENERIC and w not in drop:
            out.add(w)
    return out


def signals_model(b):
    """From signals to agents, from the brief's own items (render only: nothing new is stored).
    Signals: the usage layers link to the use cases that draw on their IQ (Agent builders: those with a hosted agent); the work-context
    items to the use cases that cite them; starters to their basis; the IQ pipeline (Fabric, Foundry and Web IQ milestones; Work IQ
    milestones are not counted) by matched words, with the use-case explorer's rule (two shared words or more, one of them in the use
    case's name; the runners-up within three quarters of the best), always as suggested. Each agent grows in one step: scale with agents
    when it is hosted, add the next IQ when one of its IQs is below the emerging bar, start now otherwise."""
    P, Hd, W = b['positioning'], b['handoff'], b.get('workiq') or {}
    ucs = [u for u in Hd.get('useCases') or [] if isinstance(u, dict)]
    lay = {L.get('layer'): L for L in P.get('layers') or []}
    lvl = {iq: (lay.get(k) or {}).get('level') or 'no' for k, iq in LAYER_IQ.items()}
    drop = _sig_terms(b['account']['name'])
    sig = []
    for k in LK:
        L = lay.get(k)
        if not L:
            continue
        hit = [u['rank'] for u in ucs if (any(a.get('runtime') == 'hosted' for a in u.get('agents') or [] if isinstance(a, dict)) if k == 'A'
                                          else LAYER_IQ[k] in (u.get('iqs') or []))]
        sig.append({'id': 'sg-u-' + k.lower(), 'group': 'usage', 'how': 'usage', 'iq': LAYER_IQ.get(k, 'agents'), 'title': L['name'], 'level': L['level'],
                    'sub': '; '.join(L.get('evidence') or []), 'links': [{'uc': r} for r in hit]})
    cited = {}
    for u in ucs:
        for x in u.get('evidence') or []:
            key = (x.get('ref') or x.get('title')) if isinstance(x, dict) else None
            if not key:
                continue
            s = cited.get(key)
            if not s:
                ref = str(x.get('ref') or '')
                s = cited[key] = {'id': 'sg-w-' + ref if re.match(r'^[A-Za-z0-9_-]+$', ref) else 'sg-w%d' % (len(cited) + 1), 'group': 'work', 'how': 'cited',
                                  'kind': x.get('kind') if x.get('kind') in KINDS else 'document' if ref.startswith('d') else 'meeting', 'ref': ref,
                                  'title': x.get('title') or ref, 'date': x.get('date') or '', 'link': x.get('link') or '', 'links': []}
            if all(l['uc'] != u['rank'] for l in s['links']):
                s['links'].append({'uc': u['rank']})
    sig += sorted(cited.values(), key=lambda s: (s['date'] or '9999', s['kind'] == 'document', s['ref']))
    if Hd.get('useCasesBasis') != 'work-context':
        bas = {}
        for u in ucs:
            if u.get('hub'):
                key, title, sub = 'hub', (u['hub'] or {}).get('title') or 'IQ Experience Hub', 'An IQ Experience Hub experience'
            elif u.get('pattern'):
                key, title, sub = 'pattern-' + str(u['pattern']), u.get('patternName') or str(u['pattern']), 'An IQ pattern that fits the usage'
            else:
                key, title, sub = 'archetype', 'The %s archetype' % P['archetype']['short'], 'Its starter scenarios'
            s = bas.setdefault(key, {'id': 'sg-s-' + re.sub(r'[^a-z0-9]+', '-', key.lower()), 'group': 'starter', 'how': 'basis', 'title': title, 'sub': sub, 'links': []})
            s['links'].append({'uc': u['rank']})
        sig += list(bas.values())
    words = {u['rank']: (_sig_terms(u['name'], drop), _sig_terms(' '.join([u['name'], u.get('why') or '', u.get('department') or ''] + [
        p.get('role') or '' for p in u.get('personas') or [] if isinstance(p, dict)]), drop)) for u in ucs}
    for i, m in enumerate((P.get('pipeline') or {}).get('milestones') or []):
        iq = m.get('iq') if isinstance(m, dict) else None
        if iq not in ('fabric', 'foundry', 'web'):
            continue
        tt = _sig_terms((m.get('name') or '') + ' ' + (m.get('workload') or ''), drop)
        rows = []
        for u in ucs:
            strong, allt = words[u['rank']]
            mt, st = tt & allt, tt & strong
            if iq in (u.get('iqs') or []) and len(mt) >= 2 and st:
                rows.append((-(len(mt) + len(st)), u['rank'], sorted(mt)))
        rows.sort()
        rows = [r for r in rows if -r[0] >= 0.75 * -rows[0][0]][:2] if rows else []
        link = m.get('link') or ''
        sig.append({'id': 'sg-m%d' % (i + 1), 'group': 'pipeline', 'how': 'suggested', 'iq': iq, 'title': m.get('name') or m.get('id') or 'Milestone', 'mid': m.get('id') or '',
                    'sub': ' · '.join(x for x in (IQN[iq], m.get('workload'), m.get('status'), m.get('stage')) if x),
                    'link': link if re.match(r'^https://microsoftsales\.crm\.dynamics\.com/', link) else '', 'links': [{'uc': r, 'terms': mt} for _, r, mt in rows]})
    order = (Hd.get('emphasis') or {}).get('order') or list(IQ_KEYS)
    grow = []
    for u in ucs:
        own = [q for q in u.get('iqs') or [] if q in IQN]
        iqs = [q for q in order if q in own] + [q for q in own if q not in order]
        ag = {'now': [], 'next': [], 'scale': []}
        for a in u.get('agents') or []:
            if isinstance(a, dict):
                ag['scale' if a.get('runtime') == 'hosted' else 'next' if any(lvl.get(q) not in ('hi', 'em') for q in a.get('iqs') or [] if q in IQN) else 'now'].append(a)
        grow.append({'u': u, 'iqs': iqs, 'ready': [q for q in iqs if lvl.get(q) in ('hi', 'em')], 'next': [q for q in iqs if lvl.get(q) not in ('hi', 'em')], 'agents': ag,
                     'signals': [s['id'] for s in sig if any(l['uc'] == u['rank'] for l in s['links'])]})
    return {'signals': sig, 'grow': grow, 'level': lvl, 'layers': lay}


def _sg_ico(kind, color=''):
    return '<svg class="sg-ico" aria-hidden="true" focusable="false"%s><use href="#sgi-%s"/></svg>' % (' style="color:%s"' % color if color else '', kind)


def _sg_q(q, lvl):
    return '<i class="sg-q%s" style="--c:%s" title="%s"></i>' % ('' if lvl.get(q) in ('hi', 'em') else ' no', IQV[q],
                                                                E('%s · %s' % (IQN[q], {'hi': 'High', 'em': 'Emerging'}.get(lvl.get(q), 'None'))))


def _sg_qi(q, lvl):
    """An IQ with its dot, hollow and muted when it is below the emerging bar."""
    ok = lvl.get(q) in ('hi', 'em')
    return '<span class="sg-qi%s">%s%s</span>' % ('' if ok else ' no', _sg_q(q, lvl), IQN[q])


def _sg_words(terms):
    return 'suggested · matched ' + ', '.join('"%s"' % w for w in terms)


def _sg_learn(k):
    return '<a href="%s" target="_blank" rel="noopener" title="Microsoft Learn: %s">Learn</a>' % (LEARN[k][1], E(LEARN[k][0]))


def _ucl(r, names):
    return '<a class="ucl" href="#signals" data-uc="%d" title="%s">%d</a>' % (r, E('Use case %d: %s' % (r, names.get(r, ''))), r)


def _wq_html(u):
    """Test it in the Web IQ Playground: the verticals that matter for the use case in the Web IQ portal's words, what to look for and how to
    set the Playground's form, one public query to try, and the seller's access check. A brief built before webIq gets the verticals
    from the use case's words and the hint to write a query."""
    x = wq_norm(u)
    if not x:
        return ''
    r, ks = u['rank'], x['verticals']
    link = lambda t, href: '<a href="%s" target="_blank" rel="noopener">%s</a>' % (href, E(t))
    vs = ''.join('<li data-wq="%s"><b>%s</b><span>%s</span><span class="sg-wql">Look for %s</span>%s</li>' % (
        k, E(WQ_VERT[k][0]), E(WQ_VERT[k][1]), E(WQ_VERT[k][2][:1].lower() + WQ_VERT[k][2][1:]),
        ('<span class="sg-wql">%s</span>' % E(WQ_VERT[k][3])) if WQ_VERT[k][3] else '') for k in ks)
    if x.get('query'):
        q = '<div class="prompt" id="wq-q%d">%s</div><button class="btn" type="button" data-copy="wq-q%d">Copy the query</button>%s' % (
            r, E(x['query']), r, ('<p class="note">%s</p>' % E(WQ_PASTE)) if any(k != 'browse' for k in ks) else '')
    else:
        q = '<p class="sg-wqn">No query yet. Write one from the use case, in plain words and with public facts only.</p>'
    return ('<div class="sg-wq" id="wq-%d" style="--c:%s"><div class="sg-wqh"><div><p class="sg-iqh"><i class="sg-dot"></i><b>%s</b></p>'
            '<p class="note">The verticals that matter for this use case, as the %s describes them, and one query to try.</p></div>'
            '<a class="btn" href="%s" target="_blank" rel="noopener">%s<span aria-hidden="true">&#8599;</span></a></div>'
            '<ul class="sg-wqv">%s</ul><div class="sg-wqq">%s</div><p class="note sg-wqa">%s</p></div>') % (
        r, IQV['web'], E(WQ_PLAY['cta']), link(*WQ_PORTAL), WQ_PLAY['url'], E(WQ_PLAY['link']), vs, q, E(WQ_ACCESS).replace(WQ_PAGE[0], link(*WQ_PAGE), 1))


def _wq_line(u):
    """The use case card's pointer to its Web IQ Playground block in From signals to agents."""
    x = wq_norm(u)
    if not x:
        return ''
    return '<p class="note sg-wqc"><b>%s:</b> %s. <a href="#wq-%d" data-uc="%d">%s</a></p>' % (
        E(WQ_PLAY['cta']), E(join([WQ_VERT[k][0] for k in x['verticals']])), u['rank'], u['rank'],
        'See the query to try' if x.get('query') else 'See the verticals to try')


def _signals_html(b):
    M = signals_model(b)
    S, G, lvl, lay = M['signals'], M['grow'], M['level'], M['layers']
    if not G:
        return '<p>No use case yet, so there is nothing to link: read your Work IQ context, or let the build fall back to the starters.</p>'
    col = lambda iq: IQV.get(iq, 'var(--iqa)')
    W = b.get('workiq') or {}

    def to(s):
        if not s['links']:
            return '<span class="sg-to none">no use case yet</span>'
        return '<span class="sg-to" title="%s">&rarr; %s</span>' % (E('Supports use case%s %s' % ('s' if len(s['links']) > 1 else '', join([str(l['uc']) for l in s['links']]))),
                                                                   ' · '.join(str(l['uc']) for l in s['links']))

    def li(s):
        a = 'class="sg-s sg-%s" id="%s" data-uc="%s" data-how="%s"' % (s['group'], s['id'], ' '.join(str(l['uc']) for l in s['links']), s['how'])
        t = (('<a href="%s" target="_blank" rel="noopener" tabindex="-1">%s</a>' % (E(s['link']), E(s['title']))) if s.get('link') else E(s['title']))
        if s['group'] == 'usage':
            a += ' data-lv="%s" style="--c:%s"' % (s['level'], col(s['iq']))
            body = '<i class="sg-dot"></i><span class="sg-t"><b>%s</b> %s</span>%s<span class="sg-d">%s</span>' % (E(s['title']), lvp(s['level']), to(s), E(s['sub'] or 'none on record'))
        elif s['group'] == 'work':
            a += ' data-ref="%s"' % E(s['ref'])
            body = '%s<span class="sg-t" title="%s">%s</span>%s<span class="sg-d">%s</span>' % (_sg_ico(s['kind']), E(s['title']), t, to(s),
                                                                                                E(KINDS.get(s['kind'], 'Item') + (' · ' + s['date'] if s['date'] else '')))
        elif s['group'] == 'pipeline':
            a += ' data-mid="%s" style="--c:%s"' % (E(s['mid']), col(s['iq']))
            body = '%s<span class="sg-t" title="%s">%s</span><span class="sg-d">%s</span>' % (_sg_ico('milestone', col(s['iq'])), E(s['title']), t, E(s['sub']))
            body += ''.join('<span class="sugg">&rarr; %d · %s</span>' % (l['uc'], E(_sg_words(l['terms']))) for l in s['links']) or \
                '<span class="sugg none">No use case yet: it stays under %s</span>' % IQN[s['iq']]
        else:
            body = '%s<span class="sg-t"><b>%s</b></span>%s<span class="sg-d">%s</span>' % (_sg_ico('starter'), E(s['title']), to(s), E(s['sub']))
        return '<li %s>%s</li>' % (a, body)

    cols = []
    for g, h in (('usage', 'Usage'), ('work', 'Your work context'), ('starter', 'Starters'), ('pipeline', 'IQ pipeline')):
        items = [s for s in S if s['group'] == g]
        if g == 'starter' and not items:
            continue
        empty = {'usage': 'No usage layer.', 'work': 'No meeting, thread or document is cited.' if W.get('collected') else 'Work IQ was not read for this brief.',
                 'pipeline': 'No Fabric, Foundry or Web IQ milestone is open.'}.get(g, '')
        cols.append('<div class="sg-g"><h4 class="sg-gh">%s</h4><ul>%s</ul></div>' % (h, ''.join(li(s) for s in items) or '<li class="sg-empty">%s</li>' % empty))

    tabs, panels = [], []
    for i, g in enumerate(G):
        u, ag = g['u'], g['agents']
        n = sum(len(v) for v in ag.values())
        ns = len(g['signals'])
        stat = '%d signal%s · %s' % (ns, '' if ns == 1 else 's', ('%d agent%s: %s' % (n, '' if n == 1 else 's', join(
            ['%d %s' % (len(ag[k]), lab) for k, lab in (('now', 'start now'), ('next', 'with the next IQ'), ('scale', 'to scale')) if ag[k]]))) if n else 'no agents yet')
        bar = ('<span class="sg-ug" aria-hidden="true">%s</span>' % ''.join('<i class="g-%s" style="flex:%d"></i>' % (k, len(ag[k])) for k in ('now', 'next', 'scale') if ag[k])) if n else ''
        tabs.append(('<button type="button" role="tab" class="sg-u" id="sg-t%d" aria-controls="sg-p%d" aria-selected="%s" data-uc="%d" data-agents="%d">'
                     '<span class="sg-un">%d</span><span class="sg-ub"><b>%s</b><span class="sg-um">%s</span><span class="sg-uq">%s</span>%s<span class="sg-us">%s</span></span></button>') % (
            u['rank'], u['rank'], 'true' if i == 0 else 'false', u['rank'], n, u['rank'], E(u['name']), E(u.get('department') or u.get('patternName') or 'Starter'),
            ''.join(_sg_qi(q, lvl) for q in g['iqs']), bar, E(stat)))

        def agent(a):
            return ('<div class="sg-a" data-agent="%s"><p class="sg-an"><b>%s</b><span class="sg-aq">%s</span></p><p class="sg-rt">%s%s</p>%s%s</div>' % (
                E(a.get('name')), E(a.get('name')), ''.join(_sg_q(q, lvl) for q in a.get('iqs') or [] if q in IQN), E(RT.get(a.get('runtime'), a.get('runtime') or '')),
                (' · ' + E(a['framework'])) if a.get('framework') else '', ('<p class="sg-job">%s</p>' % E(a['job'])) if a.get('job') else '',
                ('<p class="sg-ap"><b>Approval</b>%s</p>' % E(a['approval'])) if a.get('approval') else ''))

        now = '<p class="sg-why">%s</p>' % ('With %s, at or above the emerging usage bar.' % join([IQN[q] for q in g['ready']]) if g['ready'] else
                                            'None of its IQs is at the emerging usage bar yet.') + ''.join(agent(a) for a in ag['now'])
        if g['next']:
            nx = ''
            for q in g['next']:
                L = lay.get(IQ_LAYER[q]) or {}
                pl = ''.join('<p class="sg-pl">%s<span>In the IQ pipeline: <b>%s</b><span class="sugg">%s</span></span></p>' % (_sg_ico('milestone', col(q)), E(s['title']), E(_sg_words(l['terms'])))
                             for s in S if s['group'] == 'pipeline' and s['iq'] == q for l in s['links'] if l['uc'] == u['rank'])
                nx += '<div class="sg-nx" style="--c:%s"><p class="sg-iqh"><i class="sg-dot"></i><b>%s</b> %s</p><p class="sg-why">Next bar: %s</p>%s</div>' % (
                    col(q), IQN[q], lvp(lvl.get(q, 'no')), E(L.get('next') or 'see the layers'), pl)
        else:
            nx = '<p class="sg-why">Every IQ it draws on is at or above the emerging usage bar.</p>'
        nx += ''.join(agent(a) for a in ag['next'])
        orch = u.get('orchestration') if isinstance(u.get('orchestration'), dict) else {}
        sc = ''.join(agent(a) for a in ag['scale'])
        sc += ('<p class="sg-learn">%s %s</p>' % (E(HOSTED_LEARN), _sg_learn('hosted'))) if ag['scale'] else '<p class="sg-why">No hosted agent in this use case yet.</p>'
        team = []
        if orch.get('pattern') or orch.get('how'):
            o = next((x for x in ORCH if x[0] in (orch.get('pattern') or '').lower()), None)
            team.append(('Orchestration', E(orch.get('pattern') or '') + ((': ' + E(orch['how'])) if orch.get('how') else ''),
                         ('%s: %s. %s' % (o[1], E(o[2]), _sg_learn('orch'))) if o else ''))
        else:
            team.append(('Orchestration', 'None named for this use case yet.', ''))
        apv = [a.get('name') for a in u.get('agents') or [] if isinstance(a, dict) and a.get('approval')]
        team.append(('Human approval', ('%d agent%s a person first: %s.' % (len(apv), ' asks' if len(apv) == 1 else 's ask', E(join(apv)))) if apv else
                     'None named for this use case yet.', ('%s %s' % (E(APPROVAL_LEARN), _sg_learn('orch'))) if apv else ''))
        A = lay.get('A')
        if A:
            team.append(('Agent builders', '%s %s' % (lvp(A['level']), E('; '.join(A.get('evidence') or []) or 'none on record')),
                         ('Next bar: ' + E(A['next'])) if A.get('next') and A.get('level') != 'hi' else ''))
        strip = '<div class="sg-team"><p class="sg-tt">How the agents work together</p><dl class="sg-tg">%s</dl></div>' % ''.join(
            '<div><dt>%s</dt><dd>%s</dd>%s</div>' % (t, body, ('<dd class="sg-learn">%s</dd>' % learn) if learn else '') for t, body, learn in team)
        track = ('<p class="sg-why sg-noag">No agents yet: the field experience builder designs the team from the process.</p>' if not n else '') + \
            '<ol class="sg-track">%s</ol>' % ''.join('<li class="sg-st %s"><p class="sg-sth"><i></i>%s<span>%s</span></p>%s</li>' % (
                k, t, ('%d agent%s' % (len(ag[k]), '' if len(ag[k]) == 1 else 's')) if ag[k] else '', body)
                for k, t, body in (('now', 'Start now', now), ('next', 'Add the next IQ', nx), ('scale', 'Scale with agents', sc))) + strip
        tiles = ''.join('<div class="sg-iq" style="--c:%s"><p class="sg-iqh"><i class="sg-dot"></i><b>%s</b> %s%s</p><p class="sg-ev">%s</p><p class="sg-learn">%s. %s</p></div>' % (
            col(q), IQN[q], lvp(lvl.get(q, 'no')), ' <span class="pill">Entry IQ</span>' if q == u.get('entryIq') else '',
            E('; '.join((lay.get(IQ_LAYER[q]) or {}).get('evidence') or []) or 'none on record'), E(IQ_PROVIDES[q]), _sg_learn('iq')) for q in g['iqs'])
        meta = ' · '.join(x for x in (u.get('department'), u.get('patternName'), ('Lead experience: ' + u['leadExperience']) if u.get('leadExperience') else '') if x)
        panels.append(('<section class="sg-p" id="sg-p%d" role="tabpanel" aria-labelledby="sg-t%d">'
                       '<div class="sg-ph"><span class="sg-un">%d</span><div class="sg-pt"><h3>%s</h3><p class="note">%s</p></div><a class="sg-more" href="#uc-%d">The use case in full</a></div>'
                       '<p class="sg-ch"><span class="sg-sn">3</span><b>IQ</b><span>Which IQs it draws on, against the account\u2019s usage</span></p><div class="sg-iqs">%s</div>%s'
                       '<p class="sg-ch"><span class="sg-sn">4</span><b>Agents</b><span>How it grows</span></p>%s</section>') % (
            u['rank'], u['rank'], u['rank'], E(u['name']), E(meta), u['rank'], tiles or '<p class="sg-why">No IQ named.</p>', _wq_html(u), track))

    hows = {s['how'] for s in S if s['links']} | {'use-' + ('ok' if s['level'] in ('hi', 'em') else 'below') for s in S if s['group'] == 'usage' and s['links']}
    line = lambda c, d: '<span><svg viewBox="0 0 26 8" aria-hidden="true"><path d="M1 4h24" class="%s"/></svg>%s</span>' % (c, d)
    key = ('<div class="sg-key"><div><b>Links</b>%s</div><div><b>Agents</b>%s</div></div>') % (''.join(line(c, d) for h, c, d in (
        ('cited', 'k-cited', 'Cited by the use case'), ('basis', 'k-cited', 'The starter\u2019s basis'), ('suggested', 'k-sugg', 'Suggested from matched words'),
        ('use-ok', 'k-use', 'Usage at or above the emerging bar, in its IQ\u2019s color'), ('use-below', 'k-below', 'Usage below the bar')) if h in hows),
        ''.join('<span><i class="g-%s"></i>%s</span>' % (k, t) for k, t in (('now', 'Start now'), ('next', 'Add the next IQ'), ('scale', 'Scale with agents'))))
    rail = '<ol class="sg-rail">%s</ol>' % ''.join('<li><span class="sg-sn">%d</span><b>%s</b><span>%s</span></li>' % (i + 1, a, d) for i, (a, d) in enumerate(SG_STAGES))
    slot = MAKE_IT_REAL if MAKE_IT_REAL.get('skill') and MAKE_IT_REAL.get('paths') else {}
    mir = slot.get('paths') or MIR_PATHS_NOW
    paths = ''.join('<div class="sg-path%s"><h4>%s<span>%s%s</span></h4><p>%s</p><dl>%s</dl></div>' % (
        ' kit' if slot and i == 0 else '', E(n), E(p), ' · default' if slot and i == 0 else '', E(sub),
        ''.join('<dt>%s</dt><dd>%s</dd>' % (E(dt), E(dd)) for dt, dd in rows)) for i, (p, n, sub, rows) in enumerate(mir))
    lead = (E(slot.get('lead') or '').replace(E(slot['skill']), '<code>%s</code>' % E(slot['skill'])) if slot else E(MIR_LEAD_NOW)) + ' '
    real = ('<div class="sg-real"><p class="sg-ch"><span class="sg-sn sg-go" aria-hidden="true">&rarr;</span><b>Make it real</b><span>After the demo</span></p>'
            '<p>%sThe Seller Prep Guide lays out each path\u2019s steps and prompts.</p><div class="sg-paths" style="--n:%d">%s</div><p class="note">%s</p></div>') % (
        lead, len(mir), paths, E(MIR_NOTE))
    src = ('<p class="note sg-src">A link is <b>cited</b> when the use case cites the item, and <b>suggested</b> when a milestone and a use case share two words or more, one '
           'of them in the use case\u2019s name (the use-case explorer\u2019s rule); confirm suggested links before you use them. Each usage layer links to the use cases '
           'that draw on its IQ, and Agent builders to those with a hosted agent. The usage bars are the propensity view\u2019s internal thresholds. Microsoft Learn: %s.</p>') % join(
        ['<a href="%s" target="_blank" rel="noopener">%s</a>' % (LEARN[k][1], E(LEARN[k][0])) for k in ('iq', 'hosted', 'orch')])
    return (SG_ICONS + rail + '<div class="sg-map" id="sg-map"><svg class="sg-wires" aria-hidden="true" focusable="false"></svg>'
            '<div class="sg-col sg-sigs"><p class="sg-ch"><span class="sg-sn">1</span><b>Signals</b></p>%s</div>'
            '<div class="sg-col sg-ucs"><p class="sg-ch" id="sg-uch"><span class="sg-sn">2</span><b>Use case</b></p>'
            '<div class="sg-tabs" role="tablist" aria-orientation="vertical" aria-labelledby="sg-uch">%s</div>%s</div></div>'
            '<div class="sg-panels">%s</div>%s%s') % (''.join(cols), ''.join(tabs), key, ''.join(panels), real, src)


def render(b):
    tpl = open(os.path.join(ASSETS, 'brief-template.html'), encoding='utf-8').read()
    P, acc = b['positioning'], b['account']
    A = P['archetype']
    nm = acc['name']
    ini = ''.join(w[0] for w in re.split(r'\s+', nm) if w[:1].isalnum())[:2].upper() or 'IQ'
    header = ('<span class="mono">%s</span><b>%s</b><span class="mut">Microsoft IQ account positioning brief</span><span class="sp"></span><span class="conf">Microsoft Confidential</span>'
              '<button class="btn" data-ps="open" type="button">Expand all</button><button class="btn" data-ps="close" type="button">Collapse all</button><button class="btn" id="theme" type="button">Dark</button>') % (E(ini), E(nm))
    banner = ('<div class="banner"><div>Fictional example: %s, its usage, its people and its meetings are invented to show the brief. Never use it with a customer.</div></div>' % E(nm)) if b['run']['mode'] == 'fixture' else ''
    use0 = P['usagePlays'][0]['name'] if P['usagePlays'] else 'None open'
    mot = P['motions']['items']
    glance = ''.join('<div><p class="eye">%s</p>%s</div>' % x for x in (
        ('Archetype', '<p><span class="arch" style="--c:%s">%s</span></p><p class="mut">Tier %d: %s</p>' % (E(A['color']), E(A['short']), P['tier'], E(P['tierText']))),
        ('Entry IQ', '<p>%s</p><p class="mut">%s</p>' % (chip(P['entryIq']) or '<b>None yet</b>', ('&ldquo;%s&rdquo;' % E(P['entryQuestion'])) if P['entryQuestion'] else '')),
        ('Lead usage play', '<p class="big">%s</p><p class="mut">%s</p>' % (E(use0), ('+%d more' % (len(P['usagePlays']) - 1)) if len(P['usagePlays']) > 1 else '')),
        ('First motion', '<p class="big">%s</p><p class="mut">%s</p>' % (E(mot[0]['name'] if mot else 'None yet'), E(' → '.join(x['name'] for x in mot[1:])))),
        ('IQ pipeline', '<p class="big">%s</p><p class="mut">%s: %s</p>' % (fm(P['pipeline']['open']) if P['pipeline']['open'] else 'None open', E(P['pipeline']['caseName']), E(P['pipeline']['stateName'])))))
    chips = ['TPID ' + acc['tpid']] + [x for x in (acc['ou'], acc['segment'], acc['vertical'] or acc['industry']) if x] + ['Usage to ' + b['run']['period']['lastClosedMonthName']] + \
        ([_resolved_text(acc)] if _resolved_text(acc) else [])
    cover = ('<section class="cover" id="cover"><div class="cv"><div class="cvb"><span class="tag c">Microsoft Confidential</span>'
             '<span class="sp"></span><span class="tag">%s</span></div><p class="eye">Microsoft IQ account positioning brief</p><h1>%s</h1><p class="promise">%s</p><div class="chips">%s</div></div>'
             '<div class="glance">%s</div></section>') % (E(b['generated']), E(nm), md(P['opener']), ''.join('<span>%s</span>' % E(x) for x in chips), glance)
    body = {'signals': _signals_html, 'usage': _usage_html, 'starts': _starts_html, 'say': _say_html, 'next': lambda x: '<ol class="steps">%s</ol>' % ''.join('<li>%s</li>' % md(s) for s in x['positioning']['nextSteps']),
            'plays': _plays_html, 'patterns': _patterns_html, 'commercial': _commercial_html, 'engage': _engage_html, 'workiq': _workiq_html, 'discovery': _discovery_html,
            'usecases': _usecases_html, 'method': _method_html}
    main, nav, n = [cover], ['<a class="nv-c" href="#cover">Cover</a>'], 0
    for g, items in GROUPS:
        nav.append('<p class="eye">%s</p><ol>' % E(g))
        for sid, title, lead in items:
            n += 1
            main.append('<section class="ps" id="%s"><details open><summary class="ps-h"><span class="num">%d</span><div><p class="eye">%s</p><h2>%s</h2><p class="ps-l">%s</p></div>'
                        '<span class="ps-t" aria-hidden="true"></span></summary><div class="ps-b">%s</div></details></section>' % (sid, n, E(g), E(title), E(lead), body[sid](b)))
            nav.append('<li><a href="#%s"><span>%d</span>%s</a></li>' % (sid, n, E(title)))
        nav.append('</ol>')
    nav.append('<div class="nv-x"><button type="button" class="nvb" data-ps="open">Expand all</button><button type="button" class="nvb" data-ps="close">Collapse all</button></div>')
    main.append('<p class="fnote">Microsoft Confidential · internal field preparation only. Never send this brief, its numbers, its archetype or its Work IQ context to a customer. '
                'Usage from Microsoft internal Power BI models as visible to the preparer; Work IQ context from the preparer\u2019s own Microsoft 365, read only. Built %s.</p>' % E(b['generated']))
    title = '%s · Microsoft IQ account positioning brief · Microsoft Confidential' % nm
    out = tpl
    for k2, v2 in (('__TITLE__', E(title)), ('__HEADER__', header), ('__BANNER__', banner), ('__NAV__', ''.join(nav)), ('__MAIN__', ''.join(main))):
        if out.count(k2) != 1:
            raise RuntimeError('brief-template.html: placeholder %s found %d times' % (k2, out.count(k2)))
        out = out.replace(k2, v2)
    return out
# ------------------------------------------------------------------------------------------ check: the schema and the brief's own rules
def _is(x, t):
    return {'object': isinstance(x, dict), 'array': isinstance(x, list), 'string': isinstance(x, str), 'boolean': isinstance(x, bool), 'null': x is None,
            'integer': isinstance(x, int) and not isinstance(x, bool), 'number': isinstance(x, (int, float)) and not isinstance(x, bool)}.get(t, False)


def _validate(x, s, root, path, errs):
    """A small JSON Schema validator (the subset account-brief.schema.json uses), for hosts without jsonschema."""
    if '$ref' in s:
        node = root
        for part in s['$ref'].lstrip('#/').split('/'):
            node = node[part]
        return _validate(x, node, root, path, errs)
    p = path or '$'
    t = s.get('type')
    if t and not any(_is(x, y) for y in (t if isinstance(t, list) else [t])):
        errs.append('%s: expected %s' % (p, '/'.join(t if isinstance(t, list) else [t])))
        return
    if 'const' in s and x != s['const']:
        errs.append('%s: must be %r' % (p, s['const']))
    if 'enum' in s and x not in s['enum']:
        errs.append('%s: %r is not one of %s' % (p, x, ', '.join(map(str, s['enum']))))
    if isinstance(x, str):
        if len(x) < s.get('minLength', 0):
            errs.append('%s: too short' % p)
        if s.get('pattern') and not re.search(s['pattern'], x):
            errs.append('%s: does not match %s' % (p, s['pattern']))
    if _is(x, 'number'):
        if 'minimum' in s and x < s['minimum']:
            errs.append('%s: below %s' % (p, s['minimum']))
        if 'maximum' in s and x > s['maximum']:
            errs.append('%s: above %s' % (p, s['maximum']))
    if isinstance(x, list):
        if len(x) < s.get('minItems', 0) or len(x) > s.get('maxItems', 10 ** 9):
            errs.append('%s: %d items (allowed %s to %s)' % (p, len(x), s.get('minItems', 0), s.get('maxItems', 'any')))
        if isinstance(s.get('items'), dict):
            for i, y in enumerate(x):
                _validate(y, s['items'], root, '%s[%d]' % (p, i), errs)
    if isinstance(x, dict):
        for r in s.get('required') or []:
            if r not in x:
                errs.append('%s: %s is missing' % (p, r))
        props = s.get('properties') or {}
        for k2, y in x.items():
            if k2 in props:
                _validate(y, props[k2], root, '%s.%s' % (p, k2), errs)
            elif s.get('additionalProperties') is False:
                errs.append('%s: unexpected field %s' % (p, k2))
            elif isinstance(s.get('additionalProperties'), dict):
                _validate(y, s['additionalProperties'], root, '%s.%s' % (p, k2), errs)


def wq_claims(text):
    """The sentences of text that name Web IQ and state its access or release state (WQ_CLAIM) -> [(sentence, the words)]. Text splits
    into lines, then at the end of each sentence, so a "Web IQ:" subject stays with its claim; the access check (WQ_ACCESS) is exempt."""
    out = []
    for line in str(text or '').split('\n'):
        for s in re.split(r'(?<=[.!?])\s+', re.sub(r'\s+', ' ', line).strip()):
            rest = s.replace(WQ_ACCESS, ' ')
            m = WQ_CLAIM.search(rest) if re.search(r'\bWeb IQ\b', rest) else None
            if m:
                out.append((s, m.group(0)))
    return out


WQ_BLOCKS = re.compile(r'</?(?:p|div|li|ul|ol|dl|dt|dd|table|thead|tbody|tr|td|th|h[1-6]|section|article|header|footer|main|nav|aside|details|summary|'
                       r'figure|figcaption|blockquote|pre|br|hr|button|label|option)\b[^>]*>', re.I)


def page_text(page):
    """A page's visible text: scripts, styles and inline SVG dropped, one line per block element, inline tags read as spaces."""
    t = re.sub(r'(?is)<(script|style|svg|template)\b.*?</\1\s*>|<!--.*?-->', ' ', str(page or ''))
    t = html.unescape(re.sub(r'<[^>]+>', ' ', WQ_BLOCKS.sub('\n', t)))
    lines = (re.sub(r'([(\[])\s+', r'\1', re.sub(r'\s+([.,;:!?)\]])', r'\1', re.sub(r'\s+', ' ', ln))).strip() for ln in t.split('\n'))
    return '\n'.join(ln for ln in lines if ln)


def wq_quoted(b):
    """What the brief quotes rather than says: your Work IQ context, the use cases' evidence, and the MSX milestone, opportunity and
    account names. Longest first."""
    out = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and len(o.strip()) >= 4:
            out.add(re.sub(r'\s+', ' ', o).strip())
    H, P = b.get('handoff') or {}, b.get('positioning') or {}
    walk(b.get('workiq'))
    walk([u.get('evidence') for u in H.get('useCases') or [] if isinstance(u, dict)])
    walk((P.get('pipeline') or {}).get('milestones'))
    walk((H.get('prepGuide') or {}).get('opportunities'))
    walk((b.get('account') or {}).get('msxAccounts'))
    return sorted(out, key=len, reverse=True)


def wq_page_claims(page, quoted=()):
    """-> (errors, warnings): the sentences of a brief page that name Web IQ and state its access or release state. One the brief says
    fails; one it only quotes (a work item or an MSX milestone that says it) warns, since the build cannot change it."""
    errs, warns, seen = [], [], set()
    qc = [q for q in quoted if WQ_CLAIM.search(q)]
    for s, w in wq_claims(page_text(page)):
        if s in seen:
            continue
        seen.add(s)
        rest = s
        for q in qc:
            rest = rest.replace(q, ' ')
        if WQ_CLAIM.search(rest.replace(WQ_ACCESS, ' ')):
            errs.append('the brief states a Web IQ access or release state ("%s" in: %s): a sentence that names Web IQ says only "%s"; reword it in '
                        'usecases.json, or report it when it comes from the skill\u2019s positioning content (assets/kit.json)' % (w, s[:200], WQ_ACCESS))
        else:
            warns.append('your work context or MSX says "%s" about Web IQ (%s): the brief quotes it as it is; check the current access on the Web IQ '
                         'page before you repeat it' % (w, s[:200]))
    return errs, warns


def kit_wq_claims(K=None):
    """-> [(path, sentence, words)]: the positioning content's sentences that state Web IQ's access or release state. Under the Web IQ
    product, its overlay and its layer every sentence is about Web IQ; elsewhere, a sentence that names it. The access check is exempt."""
    K = kit() if K is None else K
    out = []

    def walk(o, p, web):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, '%s.%s' % (p, k), web or '%s.%s' % (p, k) in ('$.IQS.web', '$.OVERLAY.web', '$.LAY.X'))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, '%s[%d]' % (p, i), web)
        elif isinstance(o, str):
            if web:
                out.extend((p, s, m.group(0)) for s in re.split(r'(?<=[.!?])\s+', o) for m in [WQ_CLAIM.search(s.replace(WQ_ACCESS, ' '))] if m)
            else:
                out.extend((p, s, w) for s, w in wq_claims(o))
    walk(K, '$', False)
    return out


def wq_check(b):
    """-> (errors, warnings) for the Web IQ Playground queries: public words only (no person or item title from the Work IQ context, no ID,
    amount or usage number of the brief), no access, release or performance words, and under about 20 words."""
    errs, warns = [], []
    W, acc = b.get('workiq') or {}, b.get('account') or {}
    aname = str(acc.get('name') or '')
    own = {w.lower() for w in re.findall(r"[A-Za-z][\w'\u2019-]*", aname)}
    raw = [s.get('name') for s in W.get('stakeholders') or [] if isinstance(s, dict)] + \
        [p for t in W.get('timeline') or [] if isinstance(t, dict) for p in t.get('who') or []] + \
        [x.get('from') for x in W.get('asks') or [] if isinstance(x, dict)] + [x.get('owner') for x in W.get('followUps') or [] if isinstance(x, dict)]
    part = {'van', 'von', 'de', 'del', 'della', 'da', 'di', 'du', 'la', 'le', 'dos', 'das', 'bin', 'al'}
    ppl = sorted({p for p in (re.split(r'[(,;]', n)[0].strip() for n in raw if isinstance(n, str))
                  if 2 <= len(p.split()) <= 4 and p.split()[0][:1].isupper() and p.split()[-1][:1].isupper()
                  and all(t[:1].isupper() or t in part for t in p.split())})
    nums = sorted({str(m.get('display') or '') for s in (b.get('usage') or {}).get('services') or [] for m in s.get('metrics') or []
                   if m.get('collected') and (len(re.findall(r'\d', str(m.get('display') or ''))) >= 4 or re.search(r'[$\u20ac\u00a3]\s?\d', str(m.get('display') or '')))})
    titles = sorted({x['title'].strip() for x in (W.get('timeline') or []) + (W.get('documents') or [])
                     if isinstance(x, dict) and isinstance(x.get('title'), str) and len(x['title'].strip()) >= 12})
    word = lambda w, s, fl=0: re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(w), s, fl)
    for u in (b.get('handoff') or {}).get('useCases') or []:
        x, web, nm = u.get('webIq'), 'web' in (u.get('iqs') or []), u.get('name')
        if not isinstance(x, dict):
            if web:
                warns.append('use case "%s" draws on Web IQ but has no webIq: rebuild, or give it the verticals and one public query' % nm)
            continue
        if not web:
            warns.append('use case "%s" has webIq but does not draw on Web IQ, so the brief does not show it' % nm)
        q = str(x.get('query') or '')
        if not q:
            continue
        why = []
        who = [p for p in ppl if word(p, q, re.I) or (len(p.split()[-1]) >= 4 and p.split()[-1].lower() not in own and word(p.split()[-1], q))]
        if who:
            why.append('names %s from your Work IQ context' % join(who))
        t = [s for s in titles if s.lower() in q.lower()]
        if t:
            why.append('quotes a Work IQ item title ("%s")' % t[0])
        if re.search(r'\b7-[0-9A-Z]{6,}\b', q, re.I) or re.search(r'\b\d{6,}\b', q) or (acc.get('tpid') and word(str(acc['tpid']), q)):
            why.append('carries an ID')
        if re.search(r'[$\u20ac\u00a3\u00a5]\s?\d|\b\d[\d,.]*\s?(?:k|m|mn|bn|million|billion|thousand)?\s?(?:usd|eur|gbp|dollars?|euros?)\b', q, re.I):
            why.append('carries an amount')
        n = [x for x in nums if x in q]
        if n:
            why.append('carries a usage number of the brief (%s)' % n[0])
        m = re.search(WQ_STATE, q, re.I)
        if m:
            why.append('says "%s" (no access, release or performance words)' % m.group(0))
        if why:
            errs.append('use case "%s": the Web IQ Playground query must be public words only: it %s' % (nm, join(why)))
        if len(q.split()) > 25:
            warns.append('use case "%s": the Web IQ Playground query has %d words; keep it under about 20' % (nm, len(q.split())))
    return errs, warns


def check_brief(b):
    """-> (errors, warnings). The schema (jsonschema when installed, else the built-in validator) and the rules the schema cannot say."""
    errs, warns = [], []
    sp = os.path.join(ASSETS, 'account-brief.schema.json')
    if os.path.exists(sp):
        sch = json.load(open(sp, encoding='utf-8'))
        try:
            import jsonschema
            errs += ['%s: %s' % ('.'.join(map(str, e.path)) or '$', e.message) for e in jsonschema.Draft202012Validator(sch).iter_errors(b)]
        except ImportError:
            _validate(b, sch, sch, '', errs)
    if errs:
        return errs[:40], warns
    if (b['run']['mode'] == 'fixture') != bool(b['account']['fictional']):
        errs.append('run.mode and account.fictional disagree: a fixture is fictional, a live run is not')
    for s in b['usage']['services']:
        for m in s['metrics']:
            if not m['collected'] and m['display'] != 'not collected':
                errs.append('usage %s: a value that was not collected must say "not collected"' % m['label'])
    H = b['handoff']
    if H['useCasesBasis'] == 'work-context':
        for u in H['useCases']:
            if not u.get('evidence'):
                errs.append('use case "%s" is from the work context but cites no meeting, thread or document' % u['name'])
    if BUILDER not in H['nextPrompt']:
        errs.append('handoff.nextPrompt must name the %s skill' % BUILDER)
    W = b.get('workiq') or {}
    if W.get('collected') and not (b['run'].get('workiq') or {}).get('skipped'):
        warns.append('run.workiq.skipped is missing: record how many sensitive items were skipped (0 when none)')
    for u in H['useCases']:
        for a in u.get('agents') or []:
            if a.get('runtime') == 'hosted' and not a.get('framework'):
                warns.append('use case "%s": the hosted agent "%s" should name its framework' % (u['name'], a.get('name')))
    e2, w2 = wq_check(b)
    try:
        e3, w3 = wq_page_claims(render(b), wq_quoted(b))
    except Exception as ex:
        e3, w3 = ['the brief could not be rendered to check its Web IQ wording: %s' % ex], []
    return errs + e2 + e3, warns + w2 + w3


# ------------------------------------------------------------------------------------------ verify-html: the brief in a headless browser
def verify_html(path, shots=None):
    from pathlib import Path
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {'ok': False, 'noBrowser': 'Playwright for Python is not installed'}, 3
    probs, errs, reqs, last = [], [], [], ''
    with sync_playwright() as p:
        br = None
        for how in (lambda: p.chromium.launch(), lambda: p.chromium.launch(channel='msedge'),
                    lambda: p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')):
            try:
                br = how()
                break
            except Exception as e:
                last = str(e)[:200]
        if not br:
            return {'ok': False, 'noBrowser': last}, 3
        pg = br.new_page(viewport={'width': 1400, 'height': 950})
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('request', lambda r: reqs.append(r.url) if not r.url.startswith(('file:', 'data:', 'about:', 'blob:')) else None)
        pg.add_init_script("window.__clip=[];Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__clip.push(t);return Promise.resolve();}},configurable:true});")
        pg.goto(Path(path).resolve().as_uri())
        pg.wait_for_load_state('load')
        pg.add_style_tag(content='html{scroll-behavior:auto!important}')
        ids = ['cover'] + [sid for _, items in GROUPS for sid, _, _ in items]
        miss = [i for i in ids if not pg.query_selector('#' + i)]
        if miss:
            probs.append('missing sections: ' + ', '.join(miss))
        if 'Microsoft Confidential' not in (pg.title() + pg.inner_text('header.top')):
            probs.append('no Microsoft Confidential marking in the title and header')
        txt = pg.inner_text('body')
        for bad in ('undefined', 'NaN', '[object Object]', 'Built by'):
            if re.search(r'(?<![A-Za-z])' + re.escape(bad) + r'(?![A-Za-z])', txt):
                probs.append('the page shows "%s"' % bad)
        empty = pg.eval_on_selector_all('.met b', 'els => els.filter(e => !e.textContent.trim()).length')
        if empty:
            probs.append('%d usage values are empty' % empty)
        src = Path(path).read_text(encoding='utf-8')
        if not MAKE_IT_REAL.get('skill'):
            later = [w for w in ('microsoft-iq-field-make-it-real', 'Dev Pack', 'MAKE-IT-REAL.md', 'governed toolboxes') if w in src]
            if later:
                probs.append('the brief names what only a later release ships (the make-it-real slot is empty): ' + ', '.join(later))
        pg.wait_for_timeout(300)
        if shots:
            os.makedirs(shots, exist_ok=True)
            pg.screenshot(path=os.path.join(shots, 'brief-top.png'))
            for sid in ('signals', 'sg-p1', 'usage', 'starts', 'workiq', 'usecases'):
                if not pg.query_selector('#' + sid):
                    continue
                pg.eval_on_selector('#' + sid, 'e => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 60)')
                pg.wait_for_timeout(250)
                pg.screenshot(path=os.path.join(shots, 'brief-%s.png' % {'sg-p1': 'grow'}.get(sid, sid)))
            _shot(pg.locator('#signals'), os.path.join(shots, 'brief-signals-full.png'))
            pg.evaluate('window.scrollTo(0,0)')
        sg = _sg_verify(pg, probs, shots)
        wq = _wq_verify(pg, probs, shots) if sg else None
        pg.click('header.top [data-ps="close"]')
        if pg.eval_on_selector_all('.ps>details', 'ds => ds.filter(d => d.open).length'):
            probs.append('Collapse all left sections open')
        pg.click('header.top [data-ps="open"]')
        n_open = pg.eval_on_selector_all('.ps>details', 'ds => ds.filter(d => d.open).length')
        if n_open != len(ids) - 1:
            probs.append('Expand all opened %d of %d sections' % (n_open, len(ids) - 1))
        pg.wait_for_timeout(300)
        if sg and sg['want'] and pg.eval_on_selector_all('#sg-map .sg-wires path', 'ps => ps.length') != sg['want']:
            probs.append('signals: the wires were not drawn again after Expand all')
        if pg.query_selector('[data-copy="next-prompt"]'):
            pg.click('[data-copy="next-prompt"]')
            pg.wait_for_timeout(300)
            clip = pg.evaluate('window.__clip')
            if not clip or BUILDER not in clip[-1]:
                probs.append('the build prompt was not copied')
        else:
            probs.append('no Copy the prompt button')
        before = pg.get_attribute('html', 'data-theme')
        pg.click('#theme')
        after = pg.get_attribute('html', 'data-theme')
        if after == before or after not in ('dark', 'light'):
            probs.append('the theme switch did not change the theme')
        if shots:
            pg.evaluate('window.scrollTo(0,0)')
            pg.wait_for_timeout(250)
            pg.screenshot(path=os.path.join(shots, 'brief-top-%s.png' % after))
            if pg.query_selector('#signals'):
                _shot(pg.locator('#signals'), os.path.join(shots, 'brief-signals-full-%s.png' % after))
        br.close()
    if errs:
        probs.append('console errors: ' + '; '.join(errs[:5]))
    if reqs:
        probs.append('network requests (the page must make none): ' + ', '.join(reqs[:5]))
    return {'ok': not probs, 'problems': probs, 'sections': len(ids), 'shots': shots or '',
            'map': {'useCases': sg['tabs'], 'links': sg['want'], 'wires': sg['paths']} if sg else None, 'webIq': wq}, (0 if not probs else 1)


def _shot(loc, path):
    """An element screenshot without the sticky header stamped across it (the style option needs Playwright 1.41 or later)."""
    try:
        loc.screenshot(path=path, style='header.top{position:static!important}')
    except TypeError:
        loc.screenshot(path=path)


SG_PROBE = '''() => {
  const m = document.getElementById('sg-map'); if (!m) return {none: true, cards: document.querySelectorAll('#usecases .uc').length};
  const tabs = [...m.querySelectorAll('[role="tab"]')], sigs = [...m.querySelectorAll('.sg-s')], paths = [...m.querySelectorAll('.sg-wires path')];
  const ids = new Set(sigs.map(s => s.id)), ucs = new Set(tabs.map(t => t.dataset.uc)), of = s => (s.dataset.uc || '').split(' ').filter(Boolean);
  const ov = els => { const r = els.map(e => e.getBoundingClientRect()).filter(b => b.width && b.height); let n = 0;
    for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const a = r[i], b = r[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) n++; } return n; };
  const words = x => /suggested · matched "/.test(x.textContent), body = document.querySelector('#signals .ps-b');
  return {tabs: tabs.length, cards: document.querySelectorAll('#usecases .uc').length, want: sigs.reduce((n, s) => n + of(s).length, 0), paths: paths.length,
    wires: getComputedStyle(m.querySelector('.sg-wires')).display !== 'none', badEnds: paths.filter(p => !ids.has(p.dataset.from) || !ucs.has(p.dataset.to)).length,
    unresolved: sigs.filter(s => of(s).some(u => !ucs.has(u))).map(s => s.id),
    noAnchor: document.querySelector('#workiq .tl') ? sigs.filter(s => s.dataset.ref && !document.getElementById('wi-' + s.dataset.ref)).map(s => s.dataset.ref) : [],
    noWords: sigs.filter(s => s.dataset.how === 'suggested' && of(s).length && ([...s.querySelectorAll('.sugg')].length < of(s).length ||
      [...s.querySelectorAll('.sugg')].some(x => !words(x)))).map(s => s.id),
    panelWords: [...document.querySelectorAll('#signals .sg-pl .sugg')].filter(x => !words(x)).length,
    panels: tabs.map(t => { const p = document.getElementById(t.getAttribute('aria-controls')); if (!p) return {uc: t.dataset.uc, missing: true};
      const names = [...p.querySelectorAll('.sg-a')].map(a => a.dataset.agent);
      return {uc: t.dataset.uc, steps: p.querySelectorAll('.sg-track > .sg-st').length, agents: names.length, want: +t.dataset.agents,
              dup: names.length - new Set(names).size, iqs: p.querySelectorAll('.sg-iq').length, hidden: p.hidden}; }),
    selected: tabs.filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.dataset.uc),
    overlap: ov([...m.querySelectorAll('.sg-s, .sg-u')]) + ov([...document.querySelectorAll('#signals .sg-st, #signals .sg-iq, #signals .sg-path')]),
    overflow: body ? body.scrollWidth - body.clientWidth : 0, page: document.documentElement.scrollWidth - innerWidth,
    chips: sigs.filter(s => of(s).length && s.dataset.how !== 'suggested' && !(s.querySelector('.sg-to') && s.querySelector('.sg-to').offsetParent)).length,
    mir: [...document.querySelectorAll('#signals .sg-path h4')].map(h => h.firstChild ? h.firstChild.textContent.trim() : ''),
    mirSkill: !!document.querySelector('#signals .sg-real code')};
}'''


def _sg_probe(pg, probs, tag):
    """The map's own rules: every use case has a row and a full growth track, every link resolves and is drawn, suggested links show their
    words, one use case is selected, nothing overlaps or overflows."""
    r = pg.evaluate(SG_PROBE)
    if r.get('none'):
        if r['cards']:
            probs.append('From signals to agents: the map is missing')
        return None
    if not r['tabs'] or r['tabs'] != r['cards']:
        probs.append('%s: %d use cases in the map, %d in Use cases and the build' % (tag, r['tabs'], r['cards']))
    if r['wires'] and r['paths'] != r['want']:
        probs.append('%s: %d wires drawn for %d links' % (tag, r['paths'], r['want']))
    if r['badEnds'] or r['unresolved']:
        probs.append('%s: links that resolve to nothing (%s)' % (tag, ', '.join(r['unresolved']) or '%d wires' % r['badEnds']))
    if r['noAnchor']:
        probs.append('%s: cited items missing from Your Work IQ context: %s' % (tag, ', '.join(r['noAnchor'])))
    if r['noWords'] or r['panelWords']:
        probs.append('%s: suggested links without their matched words (%s)' % (tag, ', '.join(r['noWords']) or '%d in the growth track' % r['panelWords']))
    for p in r['panels']:
        if p.get('missing') or p['steps'] != 3 or p['agents'] != p['want'] or p['dup'] or not p['iqs']:
            probs.append('%s: use case %s has no full growth track (%s)' % (tag, p['uc'], 'no panel' if p.get('missing') else '%d steps, %d IQs, %d of %d agents, %d twice' % (
                p['steps'], p['iqs'], p['agents'], p['want'], p['dup'])))
    shown = sum(1 for p in r['panels'] if not p.get('missing') and not p['hidden'])
    if len(r['selected']) != 1 or shown != 1:
        probs.append('%s: %d use cases selected and %d growth tracks shown (one each expected)' % (tag, len(r['selected']), shown))
    if r['overlap']:
        probs.append('%s: %d overlapping signals, use cases or steps' % (tag, r['overlap']))
    if r['overflow'] > 1 or r['page'] > 1:
        probs.append('%s: the section is wider than the page by %dpx' % (tag, max(r['overflow'], r['page'])))
    if r['chips']:
        probs.append('%s: %d signals do not say which use cases they support' % (tag, r['chips']))
    want = [x[1] for x in MAKE_IT_REAL.get('paths') or []] if r['mirSkill'] else [x[1] for x in MIR_PATHS_NOW]
    if r['mir'] != want:
        probs.append('%s: Make it real shows %s; %s the make-it-real skill named, the Seller Prep Guide\u2019s paths are %s' % (
            tag, ', '.join(r['mir']) or 'no paths', 'with' if r['mirSkill'] else 'without', ', '.join(want)))
    return r


def _sg_verify(pg, probs, shots):
    """From signals to agents at 1400px (wires, keyboard, reduced motion, the links from the use case cards) and at 820px (stacked, no wires)."""
    r = _sg_probe(pg, probs, 'signals at 1400px')
    if r is None:
        return None
    if r['want'] and (not r['wires'] or not r['paths']):
        probs.append('signals at 1400px: no wires drawn')
    tabs = pg.eval_on_selector_all('#sg-map [role="tab"]', 'ts => ts.map(t => t.dataset.uc)')
    state = ("() => ({a: document.activeElement && document.activeElement.dataset.uc, s: [...document.querySelectorAll('#sg-map [role=tab]')]"
             ".filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.dataset.uc), v: [...document.querySelectorAll('#signals .sg-p')].filter(p => !p.hidden).map(p => p.id)})")
    if len(tabs) > 1:
        pg.focus('#sg-map [role="tab"][aria-selected="true"]')
        for key, want in (('ArrowDown', tabs[1]), ('End', tabs[-1]), ('Home', tabs[0])):
            pg.keyboard.press(key)
            k = pg.evaluate(state)
            if k['a'] != want or k['s'] != [want] or k['v'] != ['sg-p' + want]:
                probs.append('signals: %s on the use cases did not select and show use case %s' % (key, want))
    pg.focus('#signals > details > summary')
    pg.keyboard.press('Tab')
    f = pg.evaluate("() => { const e = document.activeElement; if (!e || !e.classList.contains('sg-s')) return {ok: false, el: e ? e.tagName + '.' + e.className : ''};"
                    " return {ok: true, id: e.id, outline: getComputedStyle(e).outlineStyle, want: (e.dataset.uc || '').split(' ').filter(Boolean).length,"
                    " on: [...document.querySelectorAll('#sg-map .sg-wires path.on')].filter(p => p.dataset.from === e.id).length}; }")
    if not f['ok']:
        probs.append('signals: Tab from the section heading did not reach the first signal (%s)' % f['el'])
    else:
        if f['outline'] in ('none', ''):
            probs.append('signals: the focused signal shows no focus outline')
        if f['on'] != f['want']:
            probs.append('signals: focusing a signal lit %d of its %d links' % (f['on'], f['want']))
        pg.keyboard.press('ArrowDown')
        if pg.evaluate("() => document.activeElement && document.activeElement.id") == f['id']:
            probs.append('signals: ArrowDown did not move to the next signal')
    pg.emulate_media(reduced_motion='reduce')
    rm = pg.evaluate("() => ['#sg-map .sg-u', '#sg-map .sg-s', '#sg-map .sg-wires path'].map(s => { const e = document.querySelector(s); return e ? getComputedStyle(e).transitionDuration : '0s'; })")
    if any(x.strip() not in ('0s', '') for d in rm for x in d.split(',')):
        probs.append('signals: transitions still run with reduced motion (%s)' % '; '.join(rm))
    pg.emulate_media(reduced_motion='no-preference')
    if tabs and pg.query_selector('#usecases a[data-uc="%s"]' % tabs[-1]):
        pg.click('#usecases a[data-uc="%s"]' % tabs[-1])
        pg.wait_for_timeout(200)
        if pg.evaluate(state)['s'] != [tabs[-1]]:
            probs.append('signals: "See how it grows" on use case %s did not select it' % tabs[-1])
    if tabs:
        pg.click('#sg-t' + tabs[0])
    pg.set_viewport_size({'width': 820, 'height': 1000})
    pg.wait_for_timeout(400)
    n = _sg_probe(pg, probs, 'signals at 820px')
    if n and (n['wires'] or n['paths']):
        probs.append('signals at 820px: the wires should give way to the use case numbers on each signal')
    if shots:
        _shot(pg.locator('#signals'), os.path.join(shots, 'brief-signals-full-820.png'))
    pg.set_viewport_size({'width': 1400, 'height': 950})
    pg.wait_for_timeout(400)
    pg.evaluate('window.scrollTo(0,0)')
    return r


WQ_PROBE = '''() => [...document.querySelectorAll('#signals .sg-p')].map(p => {
  const web = [...p.querySelectorAll('.sg-iq')].some(t => (t.getAttribute('style') || '').includes('--iqx')), w = p.querySelector('.sg-wq');
  if (!w) return {id: p.id, web: web, wq: false};
  const a = w.querySelector('.sg-wqh a.btn'), q = w.querySelector('.sg-wqq .prompt'), n = w.querySelector('.sg-wqa'), na = n && n.querySelector('a'),
    pa = w.querySelector('.sg-wqh .note a');
  return {id: p.id, web: web, wq: true, href: a ? a.getAttribute('href') : '', target: a ? a.target : '', rel: a ? a.rel : '',
    link: a && a.firstChild ? a.firstChild.textContent.trim() : '', head: (w.querySelector('.sg-iqh b') || {textContent: ''}).textContent.trim(),
    keys: [...w.querySelectorAll('.sg-wqv li')].map(l => l.dataset.wq), query: q ? q.textContent.trim() : '', qid: q ? q.id : '',
    copy: !!(q && w.querySelector('[data-copy="' + q.id + '"]')), hint: !!w.querySelector('.sg-wqn'),
    note: n ? n.textContent.trim() : '', noteHref: na ? na.getAttribute('href') : '', portal: pa ? pa.getAttribute('href') : '', text: w.textContent,
    wide: w.scrollWidth - w.clientWidth};
})'''


def _wq_verify(pg, probs, shots):
    """Test it in the Web IQ Playground: a block for each use case that draws on Web IQ, and only those, with the agreed heading and link, known
    verticals, a query that copies (or the hint to write one), the access check, and no access, release or performance words; the use case
    card's link opens the block."""
    r = pg.evaluate(WQ_PROBE)
    blocks = [p for p in r if p['wq']]
    for p in r:
        t = 'Web IQ Playground (use case %s)' % p['id'][4:]
        if p['web'] != p['wq']:
            probs.append('%s: %s' % (t, 'it draws on Web IQ but has no Playground block' if p['web'] else 'a Playground block, but it does not draw on Web IQ'))
        if not p['wq']:
            continue
        if (p['head'], p['link'], p['href'], p['target']) != (WQ_PLAY['cta'], WQ_PLAY['link'], WQ_PLAY['url'], '_blank') or 'noopener' not in p['rel']:
            probs.append('%s: the heading or the link is not the agreed one (%s, %s)' % (t, p['link'], p['href']))
        if not p['keys'] or any(k not in WQ_VERT for k in p['keys']) or len(set(p['keys'])) != len(p['keys']):
            probs.append('%s: verticals %s' % (t, ', '.join(map(str, p['keys'])) or 'none'))
        if not (p['query'] and p['copy']) and not p['hint']:
            probs.append('%s: no query to copy and no hint to write one' % t)
        if p['note'] != WQ_ACCESS or p['noteHref'] != WQ_PAGE[1]:
            probs.append('%s: the access check is missing or changed' % t)
        if p['portal'] != WQ_PORTAL[1]:
            probs.append('%s: the descriptions do not name the Web IQ portal as their source' % t)
        m = re.search(WQ_STATE, p['text'], re.I)
        if m:
            probs.append('%s: it says "%s" (no access, release or performance words)' % (t, m.group(0)))
        if p['wide'] > 1:
            probs.append('%s: the block is wider than its panel by %dpx' % (t, p['wide']))
    cards = pg.eval_on_selector_all('#usecases .sg-wqc', 'ls => ls.length')
    if cards != len(blocks):
        probs.append('Web IQ Playground: %d use case cards point to it, for %d blocks' % (cards, len(blocks)))
    first = next((p for p in blocks if p['query']), None)
    if first and r:
        n, home = first['id'][4:], '#sg-t' + r[0]['id'][4:]
        pg.click('#sg-t' + n)
        pg.click('[data-copy="%s"]' % first['qid'])
        pg.wait_for_timeout(250)
        clip = pg.evaluate('window.__clip')
        if not clip or clip[-1] != first['query']:
            probs.append('Web IQ Playground: Copy the query did not copy the query of use case %s' % n)
        if shots:
            _shot(pg.locator('#wq-' + n), os.path.join(shots, 'brief-webiq.png'))
        pg.click(home)
        if pg.query_selector('#usecases .sg-wqc a[data-uc="%s"]' % n):
            pg.click('#usecases .sg-wqc a[data-uc="%s"]' % n)
            pg.wait_for_timeout(250)
            if not pg.evaluate("n => { const t = document.getElementById('sg-t' + n), w = document.getElementById('wq-' + n);"
                               " return !!(t && t.getAttribute('aria-selected') === 'true' && w && w.offsetParent); }", n):
                probs.append('Web IQ Playground: the use case card link did not open use case %s at its Playground block' % n)
            if shots:
                pg.eval_on_selector('#uc-' + n, 'e => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 60)')
                pg.wait_for_timeout(200)
                _shot(pg.locator('#uc-' + n), os.path.join(shots, 'brief-webiq-card.png'))
            pg.click(home)
        pg.evaluate('window.scrollTo(0,0)')
    return {'blocks': len(blocks), 'withQuery': sum(1 for p in blocks if p['query'])}


# ------------------------------------------------------------------------------------------ entry points
def cowork():
    """The Cowork script runner: resolve and pull through the session's Power BI tools (the same steps as the Copilot app)."""
    global HERE, SKILL, ASSETS
    from aether_tools import tools, log, args, set_result
    A = dict(args() if callable(args) else (args or {}))
    if not A.get('lib') or not A.get('run'):
        set_result({'status': 'stopped', 'why': 'Pass lib (the skill\u2019s scripts folder) and run (the run folder).'})
        return
    HERE = A['lib']
    SKILL = os.path.dirname(os.path.abspath(HERE))
    ASSETS = os.path.join(SKILL, 'assets')
    lib(HERE)
    from miq_lib import steps
    A.setdefault('kind', 'account')
    A['no_photos'] = True
    ctx = steps.Ctx(tools, log, A['run'], A)
    if (A.get('cmd') or 'pull') == 'resolve':
        set_result(do_resolve(ctx, A.get('name'), A.get('tpid')))
    else:
        A.update({'host': 'Copilot Cowork (script runner)', 'mode': 'Cowork Power BI tools', 'budget': A.get('budget') or 540})
        set_result(do_pull(ctx, A))


EXIT = {'complete': 0, 'resolved': 0, 'partial': 0, 'choose': 6, 'paused': 3, 'stopped': 4, 'failed': 5}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def signin(p):
        p.add_argument('--run', required=True, help='the run folder: one account, one snapshot')
        p.add_argument('--name')
        p.add_argument('--tpid')
        p.add_argument('--auth', default='auto', choices=['auto', 'wam', 'azcli', 'browser', 'device', 'token'])
        p.add_argument('--mode', default='mcp', choices=['mcp', 'rest', 'exchange'])
        p.add_argument('--tenant', default='72f988bf-86f1-41af-91ab-2d7cd011db47')
        p.add_argument('--login-hint')
        p.add_argument('--auth-timeout', type=int, default=600)
        p.add_argument('--force', nargs='*', default=[])
        p.add_argument('--budget', type=int, default=3000)
        p.add_argument('--ignore-schema', action='store_true')
    for nm in ('resolve', 'pull', 'programs'):
        signin(sub.add_parser(nm))
    p = sub.add_parser('build')
    p.add_argument('--run', required=True)
    p.add_argument('--date')
    p.add_argument('--peer-page', help='a propensity page data.json that holds this account: shows its priority there, labeled with that page\u2019s scope and date')
    p.add_argument('--brief-path', help='the path the build prompt names (default: this run\u2019s account-brief.json)')
    p = sub.add_parser('check')
    p.add_argument('brief')
    p = sub.add_parser('report')
    p.add_argument('brief')
    p.add_argument('out', nargs='?')
    p = sub.add_parser('verify-html')
    p.add_argument('html')
    p.add_argument('--shots')
    a = ap.parse_args()
    if a.cmd in ('resolve', 'pull', 'programs'):
        log = Log(a.run)
        lib()
        from miq_lib import local_tools as L
        try:
            if a.cmd == 'programs':
                res = do_programs(a, log)
            else:
                ctx, tools = local_ctx(a, log)
                if a.cmd == 'resolve':
                    res = do_resolve(ctx, a.name, a.tpid)
                else:
                    res = do_pull(ctx, {'tpid': a.tpid, 'force': a.force, 'budget': a.budget, 'host': 'Copilot app (local Python)', 'mode': a.mode, 'auth_how': tools.tokens.how or a.auth})
                res['runtime'] = {'mode': a.mode, 'auth': tools.tokens.how or a.auth}
        except L.AuthError as e:
            res = {'status': 'stopped', 'why': str(e)}
        except Exception as e:
            res = {'status': 'failed', 'why': '%s: %s' % (type(e).__name__, str(e)[:900])}
        print(json.dumps(res, indent=1, default=str, ensure_ascii=False))
        sys.exit(EXIT.get(res.get('status'), 5))
    if a.cmd == 'build':
        res = do_build(a)
        print(json.dumps(res, indent=1, ensure_ascii=False))
        sys.exit(0 if not res['errors'] else 1)
    if a.cmd == 'check':
        errs, warns = check_brief(json.load(open(a.brief, encoding='utf-8')))
        print(json.dumps({'ok': not errs, 'errors': errs, 'warnings': warns}, indent=1, ensure_ascii=False))
        sys.exit(0 if not errs else 1)
    if a.cmd == 'report':
        b = json.load(open(a.brief, encoding='utf-8'))
        out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.brief)), '%s - Microsoft IQ account positioning brief - %s - Microsoft Confidential.html' % (
            re.sub(r'[\\/:*?"<>|]', ' ', b['account']['name']).strip(), b['generated']))
        open(out, 'w', encoding='utf-8').write(render(b))
        print(json.dumps({'html': out}))
        return
    if a.cmd == 'verify-html':
        res, code = verify_html(a.html, a.shots)
        print(json.dumps(res, indent=1))
        sys.exit(code)


if __name__ == '__main__':
    try:
        import aether_tools  # noqa: F401  (only the Cowork script runner has it)
        COWORK = True
    except ImportError:
        COWORK = False
    cowork() if COWORK else main()

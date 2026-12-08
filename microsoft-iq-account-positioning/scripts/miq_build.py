#!/usr/bin/env python3
"""Microsoft IQ propensity view: build the page from a finished pull.

  python miq_build.py --run working/miq-runs/us-hls-2026-11-29 --date 2026-11-29 [--view territory|ou] [--profile us-oge] [--tags tags.json] [--out-name "..."]

Reads <run>/norm/*.json (written by miq_pull.py or miq_pull_local.py) and <run>/tags.json when it is there (the MSX program list
from miq_programs_local.py; --tags names another file), writes the data (<run>/data.json, or data-ou.json for the OU deep dive)
and the HTML file into <run>/. Two views from the same pull: territory (territories and the accounts within them, with teams and
attainment) and ou (an OU deep dive without territory or team breakdown, attainment or PBO). The Americas all-up view has its own
pull and build (miq_allup_local.py, miq_allup_build.py).
Pure Python: no tool calls, nothing leaves the workspace. The data logic is the one of the Foundry propensity view, plus the
Microsoft IQ meters (Azure AI Search, Web IQ, Grounding with Bing), GitHub Copilot, the IQ layer of each milestone, Foundry
adoption and agent tokens, Work IQ in use (Cowork), SharePoint usage and talk to your data in Power BI."""
import argparse, json, os, re, sys, collections, datetime, html

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True          # keep the skill folder clean (it may be read-only)
sys.path.insert(0, HERE)
from miq_lib import pbi_util as U          # noqa: E402
from miq_lib import period as PER          # noqa: E402
from miq_lib import team_recipe as T       # noqa: E402

ASSETS = os.path.join(os.path.dirname(HERE), 'assets')
PILLAR = {'Foundry Models': 'fdy', 'Foundry Services': 'fdy', 'Fabric F SKU': 'fab', 'Databricks': 'dbx'}
ATT_KEYS = [('Tgt', 't'), ('TgtCl', 'ty'), ('ACR', 'a'), ('PBO', 'p'), ('Base', 'b'), ('QP', 'qp'), ('CP', 'cp'), ('UPx', 'up'), ('BCP', 'bc'), ('BUP', 'bu'), ('TotP', 'tp')]
FY_MONTHS = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
ACR_KEYS = ('dbx', 'fab', 'fmod', 'fsvc', 'gh', 'srch', 'wiq', 'bing')
IQ_KEYS = ('work', 'fabric', 'foundry', 'web')
LEGAL = r'(?:,?\s+(?:inc\.?|incorporated|corp\.?|corporation|co\.?|llc|l\.l\.c\.|lp|l\.p\.|ltd\.?|limited|plc|ag|s\.a\.|sa|n\.v\.|nv|gmbh))+$'
KEEP_UPPER = {'USA', 'US', 'UK', 'AG', 'SA', 'NV', 'II', 'III', 'IV', 'LLC', 'LP', 'IBM', 'AT&T', 'BP', 'GE', 'HP', '3M', 'SAP', 'AES', 'NRG', 'PPL', 'UGI', 'CMS', 'DTE', 'EOG', 'EQT', 'APA', 'BHP', 'RWE', 'SLB', 'NOV', 'AIG', 'UPS', 'CVS', 'HCA', 'UPMC'}


def r0(x):
    return int(round(x or 0))


def guid(u):
    m = re.search(r'[?&]id=([0-9a-fA-F-]{36})', u or '')
    if m:
        return m.group(1)
    return u if re.fullmatch(r'[0-9a-fA-F-]{36}', u or '') else ''


NOT_ACRONYMS = {'ST', 'MT', 'FT', 'DR', 'MR', 'MRS', 'JR', 'SR', 'LTD'}
SMALL_WORDS = {'of', 'and', 'the', 'for', 'in', 'at', 'on', 'de', 'la', 'del', 'y'}
TITLE_ACRONYMS = ['GBB', 'GTM', 'AI', 'ATU', 'IBB', 'AE', 'MW', 'STU', 'IW', 'CSA', 'EPG', 'II', 'III', 'IV', 'GM', 'SEC', 'US', 'HLS', 'SMB',
                  'CVP', 'VP', 'CTO', 'BI', 'ERP', 'CRM']


def _name_word(w, first):
    """One word of an account name the source wrote in capitals."""
    m = re.match(r'^(\W*)(.*?)(\W*)$', w)
    pre, core, post = m.groups()
    if not core:
        return w
    if w in KEEP_UPPER or core in KEEP_UPPER or '&' in w or re.search(r'\d', w):
        return w
    if (pre.endswith('(') and post.startswith(')') and len(core) <= 6) or (
            len(core) <= 5 and not re.search(r'[AEIOUY]', core.upper()) and core.upper() not in NOT_ACRONYMS):
        return w                                          # an acronym: (HCSC), CHS, RCM
    if not first and core.lower() in SMALL_WORDS:
        return pre + core.lower() + post

    def cap(x):
        x = x.lower()
        return 'Mc' + x[2:3].upper() + x[3:] if x.startswith('mc') and len(x) > 3 else x[:1].upper() + x[1:]
    return pre + '-'.join(cap(x) for x in core.split('-')) + post


def nice_name(raw, overrides):
    """Account display name: a curated name when the profile has one, otherwise the source name without its legal suffix
    (and in title case when the source wrote it all in capitals or all in lower case)."""
    if raw in overrides:
        return overrides[raw]
    s = re.sub(r'\s*\(internal\)\s*$', '', (raw or '').strip(), flags=re.I)
    base = re.sub(LEGAL, '', s, flags=re.I).strip(' ,') or s
    if base and base.upper() == base and re.search('[A-Z]{4}', base):
        base = ' '.join(_name_word(w, k == 0) for k, w in enumerate(base.split()))
    elif base and base.lower() == base and re.search('[a-z]', base):
        base = ' '.join(w[:1].upper() + w[1:] for w in base.split())
    return base


def title_text(t):
    """A job title as the directory has it, in title case, with the usual acronyms kept in capitals."""
    tt = (t or '').title().replace('Data&Ai', 'Data & AI')
    return re.sub(r'\b(%s)\b' % '|'.join(a.title() for a in TITLE_ACRONYMS), lambda m: m.group(1).upper(), tt)


# ------------------------------------------------------------------------------------------ IQ layer of a milestone
def iq_rules(iqmap):
    """assets/iq_map.json -> [(iq key, compiled regex)] in the order the first match wins."""
    iqmap = iqmap or {}
    rules = iqmap.get('rules') or {}
    order = [k for k in (iqmap.get('order') or IQ_KEYS) if k in IQ_KEYS]
    return [(k, re.compile(rules[k], re.I)) for k in order if rules.get(k)]


def iq_of(workload, rules):
    """Milestone workload name -> 'work' | 'fabric' | 'foundry' | 'web' | ''."""
    w = workload or ''
    for k, rx in rules:
        if rx.search(w):
            return k
    return ''


# ------------------------------------------------------------------------------------------ attainment
def att_pack(r):
    return {s: round(U.num(r.get(k))) for k, s in ATT_KEYS if round(U.num(r.get(k)))}


def att_group(name):
    n = name or ''
    if 'Foundry' in n:
        return 'fd'
    if 'GPU IaaS' in n:
        return 'gp'
    if 'Copilot Studio' in n:
        return 'cs'
    return 'oa'


def att_build(att):
    """Raw attainment rows -> (per account, roster all-up). Foundry and GPU IaaS include their SAP Tenant Consumption and
    Dual Credit variants (grouped by product name); Copilot Studio is its own product; the rest of AI is 'other AI'."""
    pil = {'AI': 'ai', 'Analytics': 'an', 'Developer': 'dv'}
    acc = collections.defaultdict(dict)
    tp = lambda r: str(r.get('TPID')).strip().lstrip("'").split('.')[0]
    for r in att['acct_fy']:
        acc[tp(r)]['t'] = att_pack(r)
    for r in att['acct_pillar']:
        k = pil.get(r.get('SuperStrategicPillar'))
        if k:
            acc[tp(r)][k] = att_pack(r)
    prods = collections.defaultdict(lambda: collections.defaultdict(dict))
    names = collections.defaultdict(set)
    for r in att['acct_ai_prod']:
        g = att_group(r.get('ProductName'))
        d = prods[tp(r)][g]
        for k, s in ATT_KEYS:
            v = U.num(r.get(k))
            if v:
                d[s] = d.get(s, 0) + v
        names[g].add(r.get('ProductName'))
    for t, G in prods.items():
        for g, d in G.items():
            dd = {k: round(v) for k, v in d.items() if round(v)}
            if dd:
                acc[t][g] = dd
    mo = collections.defaultdict(dict)
    for r in att['acct_month']:
        m = (r.get('FiscalMonth') or '')[-3:]
        if m in FY_MONTHS:
            mo[tp(r)][m] = [round(U.num(r.get('ACR'))), round(U.num(r.get('Tgt'))), round(U.num(r.get('PBO')))]
    for t, M in mo.items():
        acc[t]['mo'] = [M.get(m, [0, 0, 0]) for m in FY_MONTHS]
    t0 = att['tot'][0] if att['tot'] else {}
    ou = {'t': att_pack(t0), 'n': int(U.num(t0.get('n')))}
    ou['pil'] = {(r.get('SuperStrategicPillar') or 'Unassigned'): att_pack(r) for r in att['tot_pillar']}
    og = collections.defaultdict(dict)
    for r in att['tot_ai_prod']:
        d = og[att_group(r.get('ProductName'))]
        for k, s in ATT_KEYS:
            v = U.num(r.get(k))
            if v:
                d[s] = d.get(s, 0) + v
    ou['ai'] = {g: {k: round(v) for k, v in d.items()} for g, d in og.items()}
    om = {}
    for r in att['tot_month']:
        m = (r.get('FiscalMonth') or '')[-3:]
        om[m] = [round(U.num(r.get('ACR'))), round(U.num(r.get('Tgt'))), round(U.num(r.get('PBO'))), round(U.num(r.get('Base'))),
                 round(U.num(r.get('CP'))), round(U.num(r.get('UPx'))), r.get('IsAzureClosed')]
    ou['mo'] = [om.get(m) for m in FY_MONTHS]
    ou['closed'] = [m for m in FY_MONTHS if (om.get(m) or [None] * 7)[6] == 'Y']
    ou['groups'] = {g: sorted(x for x in v if x) for g, v in names.items()}
    return dict(acc), ou


# ------------------------------------------------------------------------------------------ Copilot Studio partner
_OPP_RANK = {'Open': 0, 'Won': 1, 'Lost': 2}


def _stage(o):
    try:
        return int(str(o.get('ss') or '0').strip()[0])
    except Exception:
        return 0


def pick_partner(opps, known=None):
    """The Copilot Studio specialist to partner with: among the account's Copilot Studio opportunities, an owner whose
    standard title is a specialist and who is in the directory today; open before won before lost, then the most advanced
    sales stage, then the largest value, then the most recent."""
    L = [o for o in opps if (o.get('ow') or '').strip() and 'specialist' in (o.get('ot') or '').lower()
         and (known is None or o['ow'].strip().lower() in known)]
    if not L:
        return ''
    L.sort(key=lambda o: (_OPP_RANK.get(o.get('st'), 3), -_stage(o), -(o.get('pv') or 0), ''.join(chr(255 - ord(ch)) for ch in str(o.get('cr') or ''))))
    return L[0]['ow'].strip().lower()


# ------------------------------------------------------------------------------------------ territories
def terr_sort_key(code):
    up = code.upper()
    return (2 if 'ENTERPRISEDS' in up else 1 if 'GLOBALDS' in up else 0, code)


def is_ds(code):
    up = (code or '').upper()
    return 'GLOBALDS' in up or 'ENTERPRISEDS' in up


def unit_of(code):
    """The OU token of an ATU code (OGE, HLS, RET ...), to tell apart equal labels from different OUs."""
    parts = [p for p in (code or '').split('.') if p]
    for p in parts:
        if p.upper() not in ('USA', 'US', 'EC', 'STR', 'UM', 'MG', 'MJR', 'ENT', 'GLOBALDS', 'ENTERPRISEDS', '001') and not p.isdigit():
            return p.upper()
    return ''


def build_terr(accounts, team, profile):
    by = collections.defaultdict(list)
    for a in accounts:
        by[a['atu']].append(a)
    order = sorted(by, key=terr_sort_key)
    labels = {c: T.atu_label(c) for c in order}
    dup = {l for l, n in collections.Counter(labels.values()).items() if n > 1}
    for c in order:
        if labels[c] in dup and unit_of(c):
            labels[c] = '%s (%s)' % (labels[c], unit_of(c))
    desc_ov = profile.get('terrDesc') or {}
    terr = {}
    for c in order:
        A = by[c]
        mg = collections.Counter(a['_mgr'] for a in A if a.get('_mgr'))
        segs = collections.Counter(a['seg'] for a in A if a['seg'] and a['seg'] != 'Other')
        if is_ds(c):
            sub = 'Downstream'
        else:
            sub = segs.most_common(1)[0][0] if segs else 'Other'
        if c in desc_ov:
            desc = desc_ov[c]
        elif 'ENTERPRISEDS' in c.upper():
            desc = 'Enterprise downstream'
        elif 'GLOBALDS' in c.upper():
            up = c.upper().split('.')
            desc = 'Global downstream' + (', Strategic' if 'STR' in up else ', Upper Majors' if 'UM' in up else '')
        else:
            top = sorted(A, key=lambda a: -a['_size'])[:4]
            desc = '%s: %s' % (sub, ', '.join(a['n'] for a in top))
        terr[c] = {'code': labels[c], 'desc': desc, 'mgr': mg.most_common(1)[0][0] if mg else '', 'sub': sub}
    return terr, order


def common_prefix(codes):
    parts = [c.split('.') for c in codes if c]
    if not parts:
        return ''
    out = []
    for i in range(min(len(p) for p in parts)):
        if len({p[i] for p in parts}) == 1:
            out.append(parts[0][i])
        else:
            break
    return '.'.join(out) if len(out) >= 3 else ''


# ------------------------------------------------------------------------------------------ the data object
def merge_tags(*parts):
    """Program lists from the profile, then a tags file (the MSX program list): lists joined, maps updated, notes kept in order."""
    out = {}
    for p in parts:
        for k, v in (p or {}).items():
            if isinstance(v, list):
                out[k] = list(dict.fromkeys(list(out.get(k) or []) + v))
            elif isinstance(v, dict):
                out[k] = dict(out.get(k) or {}, **{str(x): y for x, y in v.items()})
            elif k == 'note' and out.get('note'):
                out['note'] = out['note'] + ' ' + v
            else:
                out[k] = v
    return out


VIEWS = {'territory': 'Territories and accounts', 'ou': 'OU deep dive'}


def build_data(N, profile=None, tags=None, today=None, comm=None, iqmap=None, view='territory'):
    """N = {'roster','period','flags','acr','pipeline','cs','cat','att','signals','team','people','models'} (the norm files),
    plus the soft IQ usage files ('fadopt', 'mwork', 'pbicop', 'ghub') when the pull read them.
    view = 'territory' (territories and the accounts within them, with teams and attainment) or 'ou' (an OU deep dive: no
    territory or team breakdown and no attainment or PBO, so those fields are left out of the data altogether).
    -> the data object the page reads."""
    if view not in VIEWS:
        raise SystemExit('view must be one of: %s' % ', '.join(VIEWS))
    profile = profile or {}
    today = today or datetime.date.today()
    rules = iq_rules(iqmap)
    per = N['period']; MONTHS = per['months']; last, op, packM = per['last'], per['open'], per['packMonths']
    roster, flags, acr, sig = N['roster'], N['flags'], N['acr'], N['signals']
    team, mgrs = N['team']['team'], N['team']['managers']
    P = {k.lower(): v for k, v in N['people']['people'].items()}
    photos = (N.get('photos') or {}).get('photos') or N['people'].get('photos') or {}
    name_of = lambda al: (P.get((al or '').lower()) or {}).get('n') or ''
    ov = profile.get('names') or {}
    tg = merge_tags(profile.get('tags'), tags)
    f100, fgb = set(map(str, tg.get('f100') or [])), set(map(str, tg.get('fgb') or []))
    rf, fpr = {str(k): v for k, v in (tg.get('rf') or {}).items()}, {str(k): v for k, v in (tg.get('fpr') or {}).items()}
    miq = set(map(str, tg.get('miq') or []))
    miqp = {str(k): v for k, v in (tg.get('miqPrograms') or {}).items()}
    att_acc, att_tot = att_build(N['att'])

    ms_by = collections.defaultdict(list)
    for m in N['pipeline']['rows']:
        ms_by[m['tp']].append(m)
    ccr, packs, msgs = N['cs']['ccr'], N['cs']['packs'], N['cs']['msgs']
    cat = N['cat']
    # IQ usage (soft sources): Foundry adoption, Work IQ in use and SharePoint, talk to your data. Absent or not collected = None per account.
    FA, MW, TT, GH = N.get('fadopt') or {}, N.get('mwork') or {}, N.get('pbicop') or {}, N.get('ghub') or {}
    fa_rows = (FA.get('rows') or {}) if FA.get('collected') else {}
    fa_prev = (FA.get('prev') or {}) if FA.get('collected') else {}
    mw_ok = MW.get('collected') or {}
    cw_rows, pos_rows, sp_rows = MW.get('cw') or {}, MW.get('pos') or {}, MW.get('sp') or {}
    tt_rows = (TT.get('rows') or {}) if TT.get('collected') else {}
    gh_rows = (GH.get('rows') or {}) if GH.get('collected') else {}
    FA_KEEP = ('mu', 'ti', 'au', 'ao', 'np', 'acq', 'adp', 'tok', 'all', 'sh', 'ag', 'runs', 'tp', 'th', 'te', 'ap', 'ah', 'fiq', 'wiq', 'tia', 'tit',
               'mua', 'mut', 'tr', 'ev', 'opt')

    def fa_of(t):
        x = fa_rows.get(t)
        if not x:
            return None
        o = {k: x.get(k, 0) for k in FA_KEEP}
        o['ent'] = 1 if str(x.get('seg') or '').lower().startswith('enterprise') else 0
        p = fa_prev.get(t)
        o['pv'] = {k: p.get(k, 0) for k in ('np', 'acq', 'adp', 'tok', 'sh')} if p else None
        return o
    opp_by = collections.defaultdict(list)
    for o in cat['opps']:
        opp_by[o['tpid']].append(o)
    prj_by = collections.defaultdict(list)
    for p in cat['projects']:
        prj_by[p['tpid']].append({'n': p['n'], 'pm': p['pm'], 'st': p['st'], 'stage': p['stage'], 'lvl': p['lvl'], 'go': p['go']})

    # industry groups: the profile's mapping when there is one, else the five most common verticals and Other
    vraw = {a['tpid']: (flags.get(a['tpid']) or {}).get('vertical') or '' for a in roster['accounts']}
    if profile.get('vertMap'):
        vmap = profile['vertMap']; vert_of = lambda v: vmap.get(v, 'Other')
        verts = list(profile.get('verts') or [])
    else:
        topv = [v for v, _ in collections.Counter(v for v in vraw.values() if v).most_common(5)]
        vert_of = lambda v: v if v in topv else 'Other'
        verts = []

    def person(d):
        return (d or {}).get('name') or (d or {}).get('alias') or ''

    accounts = []
    for a in roster['accounts']:
        t = a['tpid']; fl = flags.get(t) or {}
        raw = fl.get('name') or a['name']
        atu = fl.get('atu') or a['atu'] or ''
        seg_src = fl.get('segment') or a.get('segment') or ''
        seg = (seg_src or 'Other').replace(' \u2014 Commercial', '').replace(' \u2014 Public Sector', ' (Public Sector)')
        sk = 'ds' if is_ds(atu) else 'mg' if seg_src.startswith('Majors Growth') else 'core'
        tm = team.get(t) or {}
        ssp_al = ((tm.get('ssp') or {}).get('alias') or '').lower()
        mg = mgrs.get(ssp_al) or {}
        lead = mg.get('mgr_name') or name_of(mg.get('mgr')) or ''
        A = acr.get(t) or {}
        arr = {k: [round(x, 2) if x else 0 for x in (A.get(k) or [0] * 13)] for k in ACR_KEYS}
        fdy = [round((arr['fmod'][i] or 0) + (arr['fsvc'][i] or 0), 2) for i in range(13)]
        # Foundry builders: Foundry Models and Foundry Tools without the IQ meters (Azure AI Search, Web IQ, Grounding with Bing)
        fbld = [round(fdy[i] - (arr['srch'][i] or 0) - (arr['wiq'][i] or 0) - (arr['bing'][i] or 0), 2) for i in range(13)]
        cm, pk, mg_ = ccr.get(t) or {}, packs.get(t) or {}, msgs.get(t) or {}
        cs_arr = [round(cm.get(m, 0), 2) for m in MONTHS]
        msg_last = mg_.get(last, 0)
        util = (msg_last / (pk.get(last, 0) * 25000)) if pk.get(last, 0) else None
        m365, pbi, macc = sig['m365'].get(t), sig['pbi'].get(t), sig['macc'].get(t)
        ag, us = cat['agents'].get(t) or {}, cat['usage'].get(t) or {}
        csx = None
        if ag or us:
            csx = {'ag': ag.get('agents', 0), 'pub': ag.get('pub', 0), 'ca': ag.get('cas', 0), 'pca': ag.get('pcas', 0), 'da': ag.get('das', 0),
                   'pda': ag.get('pdas', 0), 'env': ag.get('envs', 0), 'ten': ag.get('tenants', 0), 'm28': us.get('m28', 0), 'pm28': us.get('pm28', 0),
                   'gm28': us.get('gm28', 0), 'gm365': us.get('gm365', 0), 'ent': us.get('ent', 0)}
        csop = [{'id': o['id'], 'n': o['n'], 'ow': o['ow'], 'st': o['st'], 'due': o['due'], 'ss': o['ss'], 'pv': o['pv'], 'bt': o['bt'], 'ol': guid(o.get('url'))}
                for o in opp_by.get(t, []) if o['st'] in ('Open', 'Won')]
        partner = pick_partner(opp_by.get(t, []), P)
        ms = [{'id': m['id'], 'n': m['n'], 'p': PILLAR.get(m['sp'], 'oth'), 'w': m['w'], 'st': m['st'], 'c': m['c'], 'e': m['e'], 'on': m['on'],
               'ss': re.sub(r'^(\d)\s*\u2014\s*', r'Stage \1 ', m['ss'] or ''), 'ow': m['ow'], 'oo': m['oo'], 'ml': guid(m['ml']), 'ol': guid(m['ol']),
               'u': m['u'], 'fy': m['fy'], 'o': m['o'], 'os': m['os'], 'cd': m['cd'], 'co': m['co'], 'od': m['od'], 'cb': m['cb'], 'iq': iq_of(m['w'], rules)}
              for m in sorted(ms_by.get(t, []), key=lambda m: str(m['id']))]          # a fixed order: the source returns rows in any order
        accounts.append({
            'id': t, 'n': nice_name(raw, ov), 'atu': atu, 'seg': seg, 'sk': sk, 'vert': vert_of(vraw[t]), 'f300': bool(fl.get('fabric300')),
            'team': {'ae': person(tm.get('ae')), 'ats': person(tm.get('ats')), 'ssp': person(tm.get('ssp')), 'se': person(tm.get('se')), 'lead': lead},
            'acr': {'dbx': [r0(x) for x in arr['dbx']], 'fab': [r0(x) for x in arr['fab']], 'fdy': [r0(x) for x in fdy], 'cs': [r0(x) for x in cs_arr],
                    'srch': [r0(x) for x in arr['srch']], 'wiq': [r0(x) for x in arr['wiq']], 'bing': [r0(x) for x in arr['bing']],
                    'gh': [r0(x) for x in arr['gh']], 'fbld': [r0(x) for x in fbld]},
            'csNov': r0(round(cm.get(op, 0), 2)), 'packs': [r0(pk.get(m, 0)) for m in packM], 'util': None if util is None else round(util, 3),
            'm365': {k: m365.get(k) for k in ('s', 'e', 'p', 'w', 'o', 'ws')} if m365 else None,
            'pbi': {k: pbi.get(k) for k in ('u', 'uy')} if pbi else None,
            'macc': macc, 'tags': {'f100': t in f100, 'rf': rf.get(t), 'fgb': True if t in fgb else None, 'fpr': fpr.get(t), 'miq': (miqp.get(t) or True) if t in miq else None}, 'ms': ms,
            'fmod': r0(sum(arr['fmod'][1:13])), 'att': att_acc.get(t, {}), 'csx': csx, 'csop': csop, 'cat': prj_by.get(t, []),
            'csp': name_of(partner) or partner,
            'fa': fa_of(t), 'cw': cw_rows.get(t), 'mw': pos_rows.get(t), 'sp': sp_rows.get(t), 'ttd': tt_rows.get(t), 'gh': gh_rows.get(t),
            '_mgr': person(tm.get('atu_mgr')), '_size': sum(arr['dbx'][1:]) + sum(arr['fab'][1:]) + sum(fdy[1:]) + sum(cs_arr[1:]),
            '_ssp': ssp_al, '_lead': (mg.get('mgr') or '').lower(), '_csp': partner, '_mgrAlias': ((tm.get('atu_mgr') or {}).get('alias') or '').lower(),
            '_who': [(person(tm.get(r)), ((tm.get(r) or {}).get('alias') or '').lower()) for r in ('ae', 'ats', 'ssp', 'se', 'atu_mgr')] + [(lead, (mg.get('mgr') or '').lower()), (name_of(partner) or partner, partner)],
        })

    # Two people can share a display name (two specialists both called Matthew Brown). The page keys people by name, so a name that
    # two aliases on the account teams share is written with the alias: "Matthew Brown (mattbrown)". Other names stay as they are.
    seen = collections.defaultdict(set)
    for a in accounts:
        for nm, al in a['_who']:
            if nm and al:
                seen[nm].add(al)
    shared = {nm for nm, als in seen.items() if len(als) > 1}
    tag = lambda nm, al: '%s (%s)' % (nm, al) if nm in shared and al else nm
    if shared:
        for a in accounts:
            w = a['_who']                       # ae, ats, ssp, se, ATU manager, specialist M1, Copilot Studio partner
            for i, r in enumerate(('ae', 'ats', 'ssp', 'se')):
                a['team'][r] = tag(*w[i])
            a['_mgr'], a['team']['lead'], a['csp'] = tag(*w[4]), tag(*w[5]), tag(*w[6])
            a['_who'] = [(tag(nm, al), al) for nm, al in w]

    terr, order = build_terr(accounts, team, profile)
    if not verts:
        cnt = collections.Counter(a['vert'] for a in accounts)
        verts = sorted(cnt, key=lambda v: (v == 'Other', -cnt[v], v))

    # people cards (lead specialists, their M1s, ATU managers, Copilot Studio partners) and the alias directory
    card_al = set()
    for a in accounts:
        card_al.update(x for x in (a['_ssp'], a['_lead'], a['_csp'], a['_mgrAlias']) if x)
    ppl = {}
    for al in sorted(card_al):
        nm = tag(name_of(al), al)
        if nm:
            ppl[nm] = {'t': title_text((P.get(al) or {}).get('t')), 'ph': photos.get(al, '')}
    people = {al: dict({'n': tag(v.get('n', ''), al), 't': v.get('t', '')}, **({'m': v['m']} if v.get('m') else {})) for al, v in sorted(P.items()) if v.get('n')}
    # Mail addresses of the people on the account teams, by the name the page shows for them. They come from the directory lookup of
    # the pull, through the person's alias. A name two of them share gets no address rather than the wrong one.
    tmail, clash = {}, set()
    for a in accounts:
        for nm, al in a['_who']:
            m = (P.get(al) or {}).get('m') if al else None
            if not (nm and m):
                continue
            if nm in tmail and tmail[nm].lower() != m.lower():
                clash.add(nm)
            else:
                tmail[nm] = m
    for nm in clash:
        tmail.pop(nm, None)

    # scope, period labels and the text that describes the pull
    sc = dict(roster['scope'])
    # no industry stories in the IQ kit (v1): the page shows no industry card
    scope = {'kind': sc['kind'], 'label': sc['label'], 'long': profile.get('long') or sc.get('long') or sc['label'], 'all': sc['all'], 'allUp': sc['allUp'],
             'file': sc['file'], 'ind': '', 'indLabel': '', 'corePrefix': common_prefix([a['atu'] for a in accounts if a['sk'] == 'core'])}
    for a in accounts:
        for k in [k for k in a if k.startswith('_')]:
            del a[k]

    # which milestone workloads count as IQ pipeline (shown on the Method tab), and the busiest ones that do not
    wl_all = collections.Counter(m['w'] or 'Unspecified' for a in accounts for m in a['ms'])
    matched = {w: iq_of(w, rules) for w in wl_all if iq_of(w, rules)}
    unmatched = [w for w, _ in wl_all.most_common() if w not in matched][:25]
    n_iq_ms = sum(1 for a in accounts for m in a['ms'] if m.get('iq'))
    iq_meter_acc = {k: sum(1 for a in accounts if sum(a['acr'][k][1:]) > 0) for k in ('srch', 'wiq', 'bing', 'gh')}

    d = lambda s: datetime.date.fromisoformat(s)
    dm = lambda dt: '%d %s %d' % (dt.day, PER.MN[dt.month - 1], dt.year)
    pulled = dm(today)
    asof = N['pipeline']['asOf']
    n_acc = len(accounts)
    n_ms = sum(len(a['ms']) for a in accounts)
    no_t = sum(1 for a in accounts if not (a['att'].get('t') or {}).get('t'))
    no_team = sum(1 for a in accounts if not any(a['team'][k] for k in ('ae', 'ats', 'ssp', 'se')))
    mo_long = lambda ym: PER.MNL[int(ym[5:7]) - 1]
    fwd = per['fwdMonths']
    macc_asof = (sig.get('asof') or {}).get('macc') or ''
    models = N.get('models') or {}
    mlabel = lambda k, dflt: '%s (%s)' % ((models.get(k) or {}).get('name') or dflt[0], (models.get(k) or {}).get('workspace') or dflt[1])
    src = {
        'abp': mlabel('abp', ('AzureBlueParadox', 'BICOE_Prod_BICore_Azure03')), 'caip': mlabel('caip', ('CAIP ACR & Pipeline', 'Business Precision')),
        'cs': mlabel('cs', ('Copilot Studio E2E Pipeline', 'BizApps Reporting')), 'cat': mlabel('cat', ('Copilot Studio CAT', 'Power CAT Team')),
        'm365': mlabel('m365', ('M365 Copilot', 'Modern Work & Security Reporting')), 'adi': mlabel('adi', ('Azure Data Insights', 'HelixFabric-Insights')),
        'macc': mlabel('macc', ('MACC Finance', 'MACC Finance'))}
    ytd = '%s to %s' % (PER.MN[6], PER.MN[int(last[5:7]) - 1]) if per['fyStart'] != last else PER.MN[6]
    w13 = '%s to %s' % (PER.my(MONTHS[0]), PER.my(last))
    fwd_txt = ('%s to %s' % (PER.my(fwd[0]), PER.my(fwd[-1])) if len(fwd) > 1 else PER.my(fwd[0])) if fwd else ''
    # the IQ usage sources: what was read, for how many accounts, and what was not
    cnt = lambda k: sum(1 for a in accounts if a.get(k))
    nc = 'Not collected in this run: %s'
    iqu = {'month': last, 'cwAsOf': MW.get('cwAsOf') or '', 'ghMonth': GH.get('hubMonth') or '',
           'collected': {'fa': bool(FA.get('collected')), 'cowork': bool(mw_ok.get('cowork')), 'position': bool(mw_ok.get('position')),
                         'sharepoint': bool(mw_ok.get('sharepoint')), 'ttd': bool(TT.get('collected')), 'gh': bool(GH.get('collected'))},
           'why': {'fa': FA.get('why') or '', 'ttd': TT.get('why') or '', 'mwork': ' '.join(MW.get('notes') or []) or MW.get('why') or '',
                   'gh': GH.get('why') or ''}}
    iqu_sources = [
        {'t': mlabel('aifd', ('AI Foundry Dashboard', 'Business Precision')) + ': MSXI 2.0 AI Foundry Adoption',
         'd': ('Foundry adoption for %s, per account: the four pillars (model usage, Tools & IQ, agent usage, AI Ops), Foundry acquired (2 or 3 pillars) and adopted (all 4), agent tokens and their share of all Foundry tokens, split by prompt agents, hosted agents and agents called through the API, with %s for the month-on-month change. Pulled %s for %s accounts (aka.ms/FoundryAdoptionDashboard).'
               % (mo_long(last), mo_long(FA.get('prevMonth') or last), pulled, '{:,}'.format(cnt('fa')))) if iqu['collected']['fa'] else nc % (iqu['why']['fa'] or 'no access')},
        {'t': src['m365'] + ': Copilot Cowork',
         'd': ('Cowork credits and the people using them, for %s (month to date at the month end) and the last 28 days to %s, pulled %s for %s accounts with Cowork use.'
               % (mo_long(last), dm(d(iqu['cwAsOf'])) if iqu['cwAsOf'] else 'the latest date', pulled, '{:,}'.format(cnt('cw')))) if iqu['collected']['cowork'] else nc % iqu['why']['mwork']},
        {'t': mlabel('rw', ('MSXI_Remote_Work_GTM_FY27', 'ABS LXP for Managed - Prod')),
         'd': ('The FY27 Modern Work position: ME5, ME7 and Agent 365 seats, Microsoft 365 Copilot agent monthly users, Copilot paid active users, Cowork monthly users, the Cowork whitespace and the FY27 Lead with Cowork and Lead with Agent 365 flags. Pulled %s for %s accounts.'
               % (pulled, '{:,}'.format(cnt('mw')))) if iqu['collected']['position'] else nc % iqu['why']['mwork']},
        {'t': mlabel('aiwf', ('MSXI_AIWFUsageAndExcellence', 'BICOE_Prod_BICore_AIBS')),
         'd': ('SharePoint monthly active users, the latest the source holds: where the company\u2019s content lives and is in use. Pulled %s for %s accounts.'
               % (pulled, '{:,}'.format(cnt('sp')))) if iqu['collected']['sharepoint'] else nc % iqu['why']['mwork']},
        {'t': mlabel('p360', ('Power BI 360', 'Power BI')) + ': talk to your data',
         'd': ('Power BI monthly users in %s and how many of them talk to their data: Copilot in Power BI, chat with your data, the standalone agent, the Power BI agent in Microsoft 365 Copilot, the users Copilot is enabled for and the users who met it switched off (hindrance). Pulled %s for %s accounts.'
               % (mo_long(last), pulled, '{:,}'.format(cnt('ttd')))) if iqu['collected']['ttd'] else nc % (iqu['why']['ttd'] or 'no access')},
        {'t': mlabel('ghub', ('GHCP and Dev Services Hub', 'Business Precision')) + ': GitHub',
         'd': ('GitHub for %s, per account: GitHub Copilot seats (the month\u2019s average of paid Business and Enterprise seats), GitHub Enterprise seats (licensed and metered), GitHub Copilot penetration as the hub measures it (Copilot seats over Copilot plus whitespace seats), whitespace seats, AI credits and GitHub Copilot active users. Pulled %s for %s accounts with GitHub on record.'
               % (mo_long(last), pulled, '{:,}'.format(cnt('gh')))) if iqu['collected']['gh'] else nc % (iqu['why']['gh'] or 'no access')},
    ]
    sources = [
        {'t': 'MSX Insights PTEP: ' + src['abp'], 'd': '%s attainment and pipeline based outlook for the %s roster accounts (%s), pulled %s with the native measures: $ ACR, $ ACR Target, $ PBO, $ Projected Baseline and the qualified, committed, uncommitted and blocked pipe. Total Azure is unfiltered; AI, Analytics and Developer use the SuperStrategicPillar; Foundry and GPU IaaS include their SAP Tenant Consumption and Dual Credit variants; Copilot Studio is its native product; other AI is the native residual products. Actuals use the native Azure closure (%s closed). The roster, the account teams and the manager mapping come from the same model.' % (per['fy'], '{:,}'.format(n_acc), scope['label'], pulled, ytd)},
        {'t': src['caip'], 'd': 'ACR for Databricks, Fabric, Foundry Models, Foundry Tools and GitHub Copilot, %s (%s closed; pulled %s), with the Microsoft IQ meters inside Foundry Tools: Azure AI Search (Foundry IQ runs on it), Web IQ and Grounding with Bing (sub-pillars of Foundry Services; on record for %s, %s and %s accounts). %s milestone pipeline from the pipeline fact: %s Foundry, Fabric and Databricks milestones on the roster accounts, %s of them on an IQ workload (Method tab), with their created, committed and opportunity created dates. The latest milestone in the source was created on %s. Segment, industry and account flags from the account dimension.' % (w13, mo_long(last), pulled, '{:,}'.format(iq_meter_acc['srch']), '{:,}'.format(iq_meter_acc['wiq']), '{:,}'.format(iq_meter_acc['bing']), per['fy'], '{:,}'.format(n_ms), '{:,}'.format(n_iq_ms), dm(d(asof)))},
        {'t': src['cs'], 'd': 'Copilot Studio ACR (Copilot Studio Platform pillar), %s and %s to date; paid Copilot Studio units (credit packs) by month and prepaid credits consumed. Pulled %s.' % (w13, mo_long(op), pulled)},
        {'t': src['cat'], 'd': 'Agent inventory by tenant (agents, published agents, custom and declarative agents, environments), Copilot Studio messages in the last 28 days (prepaid and PAYG), Copilot Studio opportunities (owner, stage, value; created since %s) and Copilot Studio CAT engagements, pulled %s for %s of the %s roster accounts.' % (dm(d(cat.get('since') or per['csSince'])), pulled, '{:,}'.format(len(set(cat['agents']) | set(cat['usage']))), '{:,}'.format(n_acc))},
        {'t': 'Microsoft IQ commercial guidance', 'd': 'As of %s: Frontier Accelerate seller execution guidance (FY27 H2), the Microsoft IQ Field FAQ (licensing and commercialization) and the AI Flex Plan seller guidance and Field FAQ (aka.ms/AIFlexPlan, aka.ms/AIFlexPlanFacts).' % ((comm or {}).get('asOf') or 'the date in the kit')},
        {'t': src['m365'], 'd': 'Paid seats, eligible seats, penetration and the paid wall to wall flag, pulled %s.' % pulled},
        {'t': src['adi'], 'd': 'Power BI monthly active users (last 28 days), pulled %s.' % pulled},
        {'t': src['macc'], 'd': 'MACC status%s and the latest MACC deal, pulled %s.' % (' for ' + PER.my(macc_asof) if macc_asof else '', pulled)},
        {'t': 'The directory', 'd': ('Names, titles and photos of account team members, managers and milestone owners, read on %s.' % pulled) if P else 'Not read in this run: people show by alias and draft notes carry no mail addresses.'},
        {'t': 'Microsoft IQ field assets', 'd': 'Microsoft IQ L100, the Business Narrative (GBB), the Amplify Your Intelligence L200 Discussion Guide, the Microsoft IQ Battlecards, the Field FAQ, Frontier Accelerate seller guidance and the Agents Battlecards FY27Q2, read 29 Nov 2026.'},
    ] + iqu_sources + ([{'t': 'Program lists', 'd': tg['note']}] if tg.get('note') else [])
    caveats = [
        'Attainment and PBO use the native measures with Total Azure unfiltered, so the target includes the MBS co-sell quota and ACR excludes marketplace. The MSX Insights PBO Target Benchmark page adds marketplace and drops AVD, some Dual Credit lines and Power Apps consumed revenue, so its gap reads smaller. Use this page to direct effort and MSX Insights for the commit call.',
        'YTD attainment compares %s ACR with the %s target. PBO is actuals for closed months plus projected baseline and committed pipe (excluding blocked) for open months.%s' % (ytd, ytd, (' %s roster account%s no %s target in the source, so %s n/a and sit%s outside the attainment flags.' % ('{:,}'.format(no_t), ' carries' if no_t == 1 else 's carry', per['fy'], 'it shows' if no_t == 1 else 'they show', 's' if no_t == 1 else '')) if no_t else ''),
        '%s is open: ACR stops at %s. Copilot Studio shows %s to date in the account view only.' % (mo_long(op), mo_long(last), mo_long(op)),
        ('The CAIP pipeline holds forward months only, so %s pipeline still to land covers %s. Milestones can include part of today\u2019s run rate: read pipeline as an upper bound on growth.' % (per['fy'], fwd_txt)) if fwd else ('The fiscal year has no open months left, so %s pipeline still to land is empty.' % per['fy']),
        'Credit packs are paid Copilot Studio units in the month (MCA included). They are billed revenue, not ACR, so they sit beside the ACR figures rather than inside them.',
        'Account teams are the active MSX assignments on %s.%s' % (pulled, (' %s account%s no team on record.' % ('{:,}'.format(no_team), ' has' if no_team == 1 else 's have')) if no_team else ''),
        'The lead specialist is the Cloud & AI specialist assigned to the account (where several are assigned: the one without an Accelerate qualifier, then the one with the fewest accounts). Their M1 comes from the manager mapping; titles and photos from the directory. The Copilot Studio partner is inferred from who owns the account\u2019s Copilot Studio opportunity; confirm with the AE.',
        'Copilot Studio agent counts include every agent created across the account\u2019s tenants and environments, not only production agents. Use them to size the joint review, not as a count of enterprise agents.',
        'The IQ meters come from CAIP sub-pillars of Foundry Services. Azure AI Search is the retrieval estate Foundry IQ runs on, so its ACR is not Foundry IQ use alone; Web IQ and Grounding with Bing are web grounding. Work IQ use by agents is billed in Copilot Credits (it shows in Copilot Studio ACR) and Fabric IQ use in Fabric capacity or Copilot Credits: neither has a meter of its own here.',
        'Work IQ readiness uses Microsoft 365 Copilot seats. Work IQ has no consumption meter of its own: Cowork credits (Copilot Cowork works from Work IQ) and Microsoft 365 Copilot agent users are the closest signs of Work IQ in use. ME5, ME7 and Agent 365 seats are context from the FY27 Modern Work position; they do not change an archetype.',
        'Foundry adoption follows the MSXI 2.0 AI Foundry Adoption definitions for the last closed month: model usage is Foundry Models ACR above $10K (Enterprise; $1K otherwise); Tools & IQ is Foundry Services ACR above $5K (Enterprise; $1K otherwise), Foundry IQ (Azure AI Search) included; agent usage is agent tokens above 30% of all Foundry tokens; AI Ops is tracing together with evaluations and/or optimize. Acquired is 2 or 3 pillars, adopted all 4. A pillar is a report signal, not proof of production use.',
        'Talk to your data counts monthly users of Copilot in Power BI: chat with your data, the standalone agent and the Power BI agent in Microsoft 365 Copilot. Hindrance users opened Copilot in Power BI and found it unavailable (licensing, capacity or tenant settings), the clearest sign of a switch to turn on. Power BI 360 counts users its own way, so its Power BI users can differ a little from Azure Data Insights.',
        'SharePoint monthly active users show where the company\u2019s content lives and is in use; they are not a count of content Foundry IQ indexes. A Foundry IQ knowledge base on SharePoint honors each user\u2019s access: check the release state of each SharePoint option before quoting.',
        'GitHub seats are for the last closed month: GitHub Copilot seats are the month\u2019s average of paid seats, so they can carry decimals in the source (shown rounded). Bring the IQs into GitHub marks accounts where Microsoft 365 Copilot, GitHub and Power BI are all at scale: the developers who build the agents already work in GitHub, and the business context the IQs carry can reach them there. It is a play, not a measure of IQ use.',
        'Commercial motions per account follow the example of the Foundry propensity views: Foundry Go Big where Foundry is $250K or more over 12 months or $50K or more of Foundry pipeline is open; Fabric Go Big where the account is on the Fabric Go Big program list, or fits it (Fabric $100K or more over 12 months, or Power BI high with Fabric or Databricks at $50K or more); AI Flex Plan where two or more AI workloads run (Foundry, Copilot Credits, GitHub Copilot). Eligibility, approval and funding are decided in the programs, not here.',
        'IQ pipeline is the Foundry, Fabric and Databricks milestones whose workload names an IQ layer (rules and matches on the Method tab). Work IQ milestones sit with Modern Work, outside CAIP, so they are not counted.'
        + (' The CAIP workload behind Fabric IQ is shared with Real-Time Intelligence, so Fabric IQ pipeline is an upper bound.' if any(re.search(r'real.?time', w, re.I) for w, k in matched.items() if k == 'fabric') else ''),
        'AI Flex Plan is generally available on MCA-E since 17 Nov 2026. Frontier Accelerate benefits are subject to eligibility, approval and availability. MACC renewal timing is only used where the MACC end date is on record.',
        'Release states are the internal working view at Ignite 2026 (Nov 2026), per capability: check current status before quoting, and never give one release state for Microsoft IQ.',
        'IQ pipeline growth counts IQ milestones by the date they were created, as they stand today. The source keeps no history of pipeline values, so a change to an older milestone does not show as growth, and milestones removed since then are not counted. The window ends on %s, the latest milestone date in the source.' % dm(d(asof)),
        'Archetypes, tier and priority are rules to direct effort, not a forecast or a measure of IQ adoption. Commercial terms are as of %s: verify before quoting.' % ((comm or {}).get('asOf') or 'the date in the kit'),
    ]
    rx = {k: r.pattern for k, r in rules}
    meta = {
        'months': MONTHS, 'pipeAsOf': asof, 'att': att_tot, 'fyStart': per['fyStart'], 'renewBy': per.get('renewBy'),
        'scope': scope, 'verts': verts,
        'per': dict({'roster': PER.MNL[today.month - 1]}, **({'macc': PER.my(macc_asof)} if macc_asof else {})),
        'asOf': '%s close (ACR to %s) \u00b7 every source pulled %s (milestones created through %s) \u00b7 %s roster account%s' % (mo_long(last), PER.my(last), pulled, '%d %s' % (d(asof).day, PER.MN[d(asof).month - 1]), '{:,}'.format(n_acc), '' if n_acc == 1 else 's'),
        'builtOn': pulled,
        'sourceLine': 'Sources: %s for attainment, PBO, the roster and account teams, %s, %s, %s, %s, %s, %s, the directory and the Microsoft IQ field assets.' % (src['abp'], src['caip'], src['cs'], src['cat'], src['m365'], src['adi'], src['macc']),
        'sources': sources, 'caveats': caveats, 'mail': tmail,
        'iqMap': {'rules': rx, 'order': [k for k, _ in rules], 'matched': matched, 'unmatched': unmatched, 'note': (iqmap or {}).get('note', '')},
        'iqu': iqu, 'view': view, 'viewLabel': VIEWS[view],
    }
    D = {'meta': meta, 'ppl': ppl, 'comm': comm or {}, 'terr': terr, 'terrOrder': order, 'people': people, 'accounts': accounts}
    if view == 'ou':
        strip_for_ou(D, src, n_acc, scope, pulled)
    return D


def strip_for_ou(D, src, n_acc, scope, pulled):
    """The OU deep dive carries no territory or team breakdown and no attainment or PBO: those fields are emptied here, so no
    table, export or note of that page can show them. Territory codes stay on the accounts (no names, no managers)."""
    for a in D['accounts']:
        a['team'] = {k: '' for k in ('ae', 'ats', 'ssp', 'se', 'lead')}
        a['att'] = {}
        a['csp'] = ''
        for m in a['ms']:
            m['ow'] = m['oo'] = m['cb'] = ''
        for o in a['csop']:
            o['ow'] = ''
    for t in D['terr'].values():
        t['mgr'] = ''
    D['ppl'], D['people'] = {}, {}
    m = D['meta']
    m['mail'], m['att'] = {}, {}
    drop = re.compile(r'attainment|\bPBO\b|account teams|lead specialist|the directory', re.I)
    m['caveats'] = [c for c in m['caveats'] if not drop.search(c)]
    srcs = []
    for s in m['sources']:
        if s['t'] == 'The directory':
            continue
        if s['t'].startswith('MSX Insights PTEP'):
            s = {'t': 'MSX Insights: ' + src['abp'], 'd': 'The roster of the %s accounts (%s), with their segment and territory codes, and the native Azure closure calendar, pulled %s.'
                 % ('{:,}'.format(n_acc), scope['label'], pulled)}
        srcs.append(s)
    m['sources'] = srcs
    m['sourceLine'] = 'Sources: ' + '; '.join(s['t'] for s in srcs) + '.'


# ------------------------------------------------------------------------------------------ checks and rendering
def check_data(D):
    """The contracts the page relies on. -> list of problems (empty = good)."""
    bad = []
    m = D['meta']
    if len(m['months']) != 13:
        bad.append('meta.months must hold 13 months')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', m.get('pipeAsOf') or ''):
        bad.append('meta.pipeAsOf must be a date')
    if not D['accounts']:
        bad.append('no accounts')
    for a in D['accounts']:
        for k in ('dbx', 'fab', 'fdy', 'cs', 'srch', 'wiq', 'bing', 'gh', 'fbld'):
            if len(a['acr'][k]) != 13:
                bad.append('%s: acr.%s must hold 13 values' % (a['id'], k)); break
        if any(m.get('iq', '') not in ('',) + IQ_KEYS for m in a['ms']):
            bad.append('%s: a milestone carries an unknown IQ layer' % a['id'])
        if len(a['packs']) != 5:
            bad.append('%s: packs must hold 5 values' % a['id'])
        if a['atu'] not in D['terr']:
            bad.append('%s: territory %r is not in the territory table' % (a['id'], a['atu']))
        if a['sk'] not in ('core', 'mg', 'ds'):
            bad.append('%s: segment group %r' % (a['id'], a['sk']))
        if a['vert'] not in m['verts']:
            bad.append('%s: industry %r is not in meta.verts' % (a['id'], a['vert']))
    if sorted(D['terrOrder']) != sorted(D['terr']):
        bad.append('terrOrder and terr disagree')
    for a in D['accounts']:
        fa = a.get('fa')
        if fa is not None and not all(k in fa for k in ('mu', 'ti', 'au', 'ao', 'np', 'acq', 'adp', 'tok', 'all', 'sh')):
            bad.append('%s: fa (Foundry adoption) is missing a field' % a['id']); break
        if fa is not None and not 0 <= (fa.get('sh') or 0) <= 1:
            bad.append('%s: fa.sh (agent share) must be between 0 and 1' % a['id']); break
        if a.get('ttd') is not None and not all(k in a['ttd'] for k in ('pbi', 'cp', 'cwyd', 'm365', 'sa', 'en', 'hi')):
            bad.append('%s: ttd (talk to your data) is missing a field' % a['id']); break
        if a.get('gh') is not None and not all(k in a['gh'] for k in ('c', 'e', 'm', 'au', 'pen', 'ws', 'aic')):
            bad.append('%s: gh (GitHub) is missing a field' % a['id']); break
    if m.get('view') not in VIEWS:
        bad.append('meta.view must be one of %s' % ', '.join(VIEWS))
    if m.get('view') == 'ou' and (D.get('people') or D.get('ppl') or m.get('att') or any(a['team'].get('ssp') or a.get('att') for a in D['accounts'])):
        bad.append('the OU deep dive must carry no people, teams or attainment')
    ids = [a['id'] for a in D['accounts']]
    if len(ids) != len(set(ids)):
        bad.append('duplicate account ids')
    return bad[:40]


def render(D, assets=ASSETS):
    rd = lambda f: open(os.path.join(assets, f), encoding='utf-8').read()
    js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    out = rd('template.html')
    for a, b in (('{{SCOPE_LABEL}}', html.escape(D['meta']['scope']['label'])), ('{{SCOPE_LONG}}', html.escape(D['meta']['scope']['long'])),
                 ('/*__CSS__*/', rd('style.css') + '\n' + rd('exec.css')), ('/*__LOGOS__*/', rd('logos.css')),
                 ('/*__KIT__*/', rd('miq_kit.js') + '\n' + rd('miq_guide.js') + '\n' + rd('miq_ui.js')), ('/*__XL__*/', rd('miq_xl.js')),
                 ('/*__APP__*/', rd('app.js')), ('/*__DATA__*/', js)):
        if out.count(a) != 1:
            raise RuntimeError('template placeholder %s found %d times' % (a, out.count(a)))
        out = out.replace(a, b)
    return out


def load_norm(run):
    N = {}
    for k in ('roster', 'period', 'flags', 'acr', 'pipeline', 'cs', 'cat', 'att', 'signals', 'team', 'people', 'models'):
        p = os.path.join(run, 'norm', k + '.json')
        if not os.path.exists(p):
            raise SystemExit('The pull is not finished: %s is missing. Run the pull again until it reports complete.' % p)
        N[k] = json.load(open(p, encoding='utf-8'))
    p = os.path.join(run, 'norm', 'photos.json')           # optional: initials are shown without it
    try:
        N['photos'] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    except Exception:
        N['photos'] = {}
    for k in ('fadopt', 'mwork', 'pbicop', 'ghub'):        # the IQ usage sources: soft, the page says "not collected" without them
        p = os.path.join(run, 'norm', k + '.json')
        try:
            N[k] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'collected': False, 'why': 'not pulled in this run'}
        except Exception:
            N[k] = {'collected': False, 'why': 'the file could not be read'}
    return N


def load_profiles(roster, assets=ASSETS, name=None):
    """Curated values (assets/profiles/<ou>.json) are optional. -> (profile, [profiles used]).
    OU scope: the OU's profile applies in full. Manager or specialist scope: the account-level parts (display names and program
    lists) of every OU present in the roster apply, and the industry grouping applies when all accounts sit in one OU."""
    slug = lambda v: re.sub(r'[^a-z0-9]+', '-', (v or '').lower()).strip('-')

    def rd(sl):
        if sl and sl.lower().endswith('.json') and os.path.exists(sl):          # a profile file of your own
            return json.load(open(sl, encoding='utf-8'))
        f = os.path.join(assets, 'profiles', (sl or '') + '.json')
        return json.load(open(f, encoding='utf-8')) if sl and os.path.exists(f) else None
    scope = roster['scope']
    if name:
        prof = rd(name)
        if prof is None:
            raise SystemExit('Profile not found: %s' % name)
        return prof, [os.path.splitext(os.path.basename(name))[0]]
    if scope.get('kind') == 'ou':
        sl = slug(scope.get('value'))
        prof = rd(sl)
        return (prof, [sl]) if prof else ({}, [])
    ous = collections.Counter(a['ou'] for a in roster['accounts'])
    out, used, notes = {'names': {}, 'tags': {'f100': [], 'fgb': [], 'rf': {}, 'fpr': {}, 'miq': []}}, [], []
    for ou in ous:
        prof = rd(slug(ou))
        if not prof:
            continue
        used.append(slug(ou))
        out['names'].update(prof.get('names') or {})
        t = prof.get('tags') or {}
        out['tags']['f100'] += list(t.get('f100') or [])
        out['tags']['fgb'] += list(t.get('fgb') or [])
        out['tags']['miq'] += list(t.get('miq') or [])
        out['tags']['rf'].update(t.get('rf') or {})
        out['tags']['fpr'].update(t.get('fpr') or {})
        if t.get('note'):
            notes.append(t['note'])
        if len(ous) == 1:
            for k in ('vertMap', 'verts', 'ind', 'indLabel'):
                if k in prof:
                    out[k] = prof[k]
    if notes:
        out['tags']['note'] = ' '.join(notes)
    return (out, used) if used else ({}, [])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--run', required=True, help='the run folder the pull wrote to')
    ap.add_argument('--date', help="the user's local date, YYYY-MM-DD (default: this machine's date)")
    ap.add_argument('--profile', help='a profile to force: a name in assets/profiles, or the path of a profile file of your own')
    ap.add_argument('--tags', help='JSON file with program lists (default: <run>/tags.json when it is there): {"miq": [tpid], "miqPrograms": {tpid: "program"}, "f100": [tpid], "fgb": [tpid], "rf": {tpid: label}, "fpr": {tpid: label}, "note": "..."}')
    ap.add_argument('--out-name', help='file name of the page')
    ap.add_argument('--view', default='territory', choices=sorted(VIEWS),
                    help='territory: territories and the accounts within them, with teams and attainment (default); '
                         'ou: an OU deep dive with no territory or team breakdown and no attainment or PBO')
    ap.add_argument('--assets', default=ASSETS)
    a = ap.parse_args()
    today = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    N = load_norm(a.run)
    profile, used = load_profiles(N['roster'], a.assets, a.profile)
    tags_file = a.tags or (os.path.join(a.run, 'tags.json') if os.path.exists(os.path.join(a.run, 'tags.json')) else None)
    tags = json.load(open(tags_file, encoding='utf-8')) if tags_file else None
    comm = json.load(open(os.path.join(a.assets, 'commercials.json'), encoding='utf-8'))
    iqmap = json.load(open(os.path.join(a.assets, 'iq_map.json'), encoding='utf-8'))
    D = build_data(N, profile, tags, today=today, comm=comm, iqmap=iqmap, view=a.view)
    fixture = os.path.exists(os.path.join(a.run, 'norm', 'fixture.json'))
    if fixture:                     # synthetic test data: the page says so on every tab and the file name says so too
        D['meta']['fixture'] = True
    bad = check_data(D)
    if bad:
        print('DATA CHECK FAILED:')
        for x in bad:
            print('  -', x)
        raise SystemExit(2)
    open(os.path.join(a.run, 'data.json' if a.view == 'territory' else 'data-%s.json' % a.view), 'w', encoding='utf-8').write(json.dumps(D, ensure_ascii=False))
    name = a.out_name or '%sMicrosoft IQ Propensity - %s - %s - %s - Microsoft Confidential.html' % (
        'TEST FIXTURE - ' if fixture else '', re.sub(r'[\\/:*?"<>|]', ' ', D['meta']['scope']['file']).strip(), VIEWS[a.view], today.isoformat())
    page = render(D, a.assets)
    out = os.path.join(a.run, name)
    open(out, 'w', encoding='utf-8').write(page)
    acc = D['accounts']
    tg = [x for x in acc if x['tags']['miq'] or x['tags']['f100'] or x['tags']['fgb'] or x['tags']['rf'] or x['tags']['fpr']]
    l12 = lambda x, k: sum(x['acr'][k][1:])
    print(json.dumps({'file': out, 'bytes': len(page.encode('utf-8')), 'fixture': fixture, 'view': a.view, 'scope': D['meta']['scope']['label'], 'profiles': used or 'none',
                      'accounts': len(acc), 'territories': len(D['terr']), 'milestones': sum(len(x['ms']) for x in acc),
                      'iqMilestones': sum(1 for x in acc for m in x['ms'] if m.get('iq')),
                      'withIqMeters': {k: sum(1 for x in acc if l12(x, k) > 0) for k in ('srch', 'wiq', 'bing', 'gh')},
                      'iqUsage': {'collected': D['meta']['iqu']['collected'], 'foundryAdoption': sum(1 for x in acc if x.get('fa')),
                                  'acquired': sum(1 for x in acc if (x.get('fa') or {}).get('acq')), 'adopted': sum(1 for x in acc if (x.get('fa') or {}).get('adp')),
                                  'cowork': sum(1 for x in acc if x.get('cw')), 'sharepoint': sum(1 for x in acc if x.get('sp')),
                                  'talkToData': sum(1 for x in acc if x.get('ttd')), 'github': sum(1 for x in acc if x.get('gh'))},
                      'unmatchedWorkloads': D['meta']['iqMap']['unmatched'][:10],
                      'withTeam': sum(1 for x in acc if x['team']['ssp'] or x['team']['ae']), 'withLeadSpecialist': sum(1 for x in acc if x['team']['ssp']),
                      'withTarget': sum(1 for x in acc if (x['att'].get('t') or {}).get('t')), 'withProgramTag': len(tg),
                      'withMicrosoftIqProgram': sum(1 for x in acc if x['tags']['miq']), 'tagsFile': tags_file or 'none',
                      'peopleCards': len(D['ppl']), 'photos': sum(1 for v in D['ppl'].values() if v.get('ph')),
                      'lastClosedMonth': D['meta']['months'][-1], 'pipelineAsOf': D['meta']['pipeAsOf'],
                      'industryCard': D['meta']['scope']['ind'] or 'none'}, indent=1))


if __name__ == '__main__':
    main()

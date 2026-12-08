"""The Americas all-up pull: every account of Americas Markets & Industries and US Commercial Industries, read as one row per account
per source (aggregates, not detail), so the all-up page can classify about 11,000 accounts with the same rules as the territory and
OU pages (rules.py). No people, teams, attainment or MACC: the all-up page is about the OUs.

Steps (after models): au_roster (the accounts of the field areas, paged), period, au_acr (12 months of ACR by family with the IQ
meters), au_pipe (IQ pipeline per account and IQ layer: open, committed, open milestones, new in the last 60 days and the 60 days
before), au_cs (Copilot Studio ACR and credit packs), au_cat (published agents and messages), au_sig (Copilot seats and Power BI
users), then the usage steps of usage.py (Foundry adoption, Cowork and SharePoint, talk to your data).
A scope can be "Americas" (both field areas), one field area, or a comma list of OUs (for a check against an OU page). Read only."""
import collections, json, os, re

from . import pbi_util as U
from . import team_recipe as T
from . import signals_recipe as S

AREAS = ('Americas Markets & Industries', 'US Commercial Industries')
PIPE = '\u273d Pipeline'
PILLARS = '{"Foundry Models","Foundry Services","Fabric F SKU","Databricks"}'
OPEN = ('On Track', 'At Risk', 'Blocked')
IQ_KEYS = ('work', 'fabric', 'foundry', 'web')
GROWTH_DAYS = 60
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets')

STEPS = ['models', 'au_roster', 'period', 'au_acr', 'au_pipe', 'au_cs', 'au_cat', 'au_sig', 'fadopt', 'mwork', 'pbicop', 'ghub']
NORM = {'au_roster': 'roster', 'au_acr': 'au_acr', 'au_pipe': 'au_pipe', 'au_cs': 'au_cs', 'au_cat': 'au_cat', 'au_sig': 'au_sig'}
CHUNK = {'acr': 300, 'pipe': 200, 'cs': 300, 'cat': 900, 'sig': 150}


def _stop(msg):
    from .steps import Stop          # imported here: steps imports this module
    raise Stop(msg)


def _ids(tpids):
    return ', '.join(str(int(t)) for t in tpids)


def _tp(v):
    return str(v).strip().lstrip("'").split('.')[0]


def _s(v):
    return ' '.join(str(v or '').split())


def _d(ym):
    return 'DATE(%d,%d,1)' % (int(ym[:4]), int(ym[5:7]))


def _day(iso):
    return 'DATE(%d,%d,%d)' % (int(iso[:4]), int(iso[5:7]), int(iso[8:10]))


def _q(text):
    return '"' + str(text).replace('"', '""') + '"'


def _chunk(c, k):
    return int((c.args.get('chunks') or {}).get(k) or CHUNK[k])


# ---------------------------------------------------------------------------------------------- roster
def scope_of(value):
    """'Americas' -> both field areas; a field area name -> that area; otherwise a comma list of OUs."""
    v = ' '.join(str(value or '').split())
    if v.lower() in ('americas', 'americas all-up', 'all-up', 'allup', ''):
        return 'FieldArea', list(AREAS)
    for a in AREAS:
        if v.lower() == a.lower():
            return 'FieldArea', [a]
    return 'FieldAccountabilityUnit', [x.strip() for x in v.split(',') if x.strip()]


def q_roster(col, values, after=None):
    D = T.D
    cols = ', '.join('%s[%s]' % (D, x) for x in ('TPID', 'TPAccountName', 'FieldArea', 'FieldAccountabilityUnit', 'ATUName', 'FieldSegment'))
    core = 'SUMMARIZECOLUMNS(%s, TREATAS({%s}, %s[%s])' % (cols, ', '.join(_q(x) for x in values), D, col)
    if after is not None:
        core += ', KEEPFILTERS(FILTER(ALL(%s[TPID]), %s[TPID] > %d))' % (D, D, int(after))
    core += ', "n", COUNTROWS(%s))' % D
    return 'EVALUATE TOPN(%d, %s, %s[TPID], ASC) ORDER BY %s[TPID]' % (U.MAX_ROWS, core, D, D)


def step_roster(c):
    """The accounts of the field areas (or OUs) in scope, paged by TPID."""
    from .steps import _closure_job
    col, values = scope_of(c.args.get('scope'))
    abp = c.ds('abp')
    pre = [] if c.args.get('last_closed') else [_closure_job(c)]
    rows, after, n = [], None, 0
    while True:
        tag = 'area_page%d' % n
        got, _ = c.P.run_jobs(abp, [c.fixed(tag, q_roster(col, values, after), 'roster', '-'.join(values)[:40])] + (pre if n == 0 else []), c.raw('roster'))
        page = got[tag]
        rows.extend(page)
        if len(page) < U.MAX_ROWS:
            break
        after = int(_tp(U.strip_keys(page, ['DimCustomer'])[-1].get('TPID'))); n += 1
    acc, seen = [], set()
    for r in U.strip_keys(rows, ['DimCustomer']):
        t = _tp(r.get('TPID'))
        if not t or t in seen:
            continue
        seen.add(t)
        acc.append({'tpid': t, 'name': _s(r.get('TPAccountName')), 'area': _s(r.get('FieldArea')), 'ou': _s(r.get('FieldAccountabilityUnit')),
                    'atu': _s(r.get('ATUName')), 'segment': _s(r.get('FieldSegment')), 'territory': '', 'atu_group': ''})
    if not acc:
        _stop('No accounts found for %s = %s. Check the name (field areas: %s).' % (col, ', '.join(values), ', '.join(AREAS)))
    acc.sort(key=lambda a: int(a['tpid']))
    label = 'Americas' if col == 'FieldArea' and len(values) == 2 else ', '.join(values)
    scope = {'kind': 'allup', 'input': c.args.get('scope') or 'Americas', 'value': values, 'level': col, 'label': label, 'long': label + ' all-up',
             'all': 'All %s accounts' % label, 'allUp': label + ' all-up', 'file': label}
    c.save('roster', {'scope': scope, 'accounts': acc, 'ouList': dict(collections.Counter(a['ou'] for a in acc))})
    return {'scope': label, 'accounts': len(acc), 'areas': dict(collections.Counter(a['area'] for a in acc)),
            'ous': dict(collections.Counter(a['ou'] for a in acc))}


# ---------------------------------------------------------------------------------------------- ACR, 12 closed months, one row per account
_ACR = [('dbx', 'Databricks', None), ('fab', 'Fabric F SKU', None), ('fmod', 'Foundry Models', None), ('fsvc', 'Foundry Services', None),
        ('aml', 'Foundry Services', 'Azure Machine Learning'), ('gh', 'GitHub Copilot', None), ('srch', 'Foundry Services', 'Search'),
        ('wiq', 'Foundry Services', 'WebIQ'), ('bing', 'Foundry Services', 'Non-Azure Bing')]
_M = "'1) Calendar'[Fiscal Month]"


def _rd(expr):
    """A monthly value to whole dollars, as the OU page receives it (the ACR measure's format rounds each month, and the page adds up
    those whole-dollar months). Without it a few dollars spread over the months would count as usage here and not on the OU page, and
    shift the percentiles of priority."""
    return 'ROUND(%s, 0)' % expr


def q_acr(ids, m0, m1):
    acr = lambda p, s=None: ("CALCULATE([ACR (Total By Closed Month)], '3) Product'[StrategicPillar] = \"%s\"%s)"
                             % (p, (", '3) Product'[SubStrategicPillar] = \"%s\"" % s) if s else ''))
    cols = ['"%s", SUMX(VALUES(%s), %s)' % (k, _M, _rd(acr(p, s))) for k, p, s in _ACR]
    return ("EVALUATE SUMMARIZECOLUMNS('2) Account'[TPID], TREATAS({%s}, '2) Account'[TPID]), "
            "FILTER(ALL(%s), %s >= %s && %s <= %s), %s)" % (_ids(ids), _M, _M, _d(m0), _M, _d(m1), ', '.join(cols)))


def step_acr(c):
    """Databricks, Fabric, Foundry Models, Foundry Tools (Foundry Services without Azure Machine Learning) and GitHub Copilot ACR over
    the last 12 closed months, with the IQ meters inside Foundry Tools (Azure AI Search, Web IQ, Grounding with Bing). Every month of
    every part is rounded to whole dollars before the months are added up, so Foundry (Models plus Tools) and the Foundry builders
    (Foundry less the IQ meters), worked out from these parts by the build, come to the same dollar as on the OU page."""
    per = c.load('period'); m0, m1 = per['months'][1], per['last']
    rows, capped = c.P.run_chunked(c.ds('caip'), lambda ch: q_acr(ch, m0, m1), c.tpids(), _chunk(c, 'acr'), c.raw('au_acr'), 'acr12w_' + m1)
    out = {}
    for r in U.strip_keys(rows, ['2) Account']):
        v = {k: U.num(r.get(k)) for k, _, _ in _ACR}
        v['fsvc'] -= v.pop('aml')
        v = {k: round(x, 2) for k, x in v.items()}
        if any(v.values()):
            out[_tp(r.get('TPID'))] = v
    c.save('au_acr', {'from': m0, 'to': m1, 'rows': out, 'capped': capped, 'rounding': 'monthly, whole dollars'})
    return {'accounts': len(out), 'total12m': {k: round(sum(a[k] for a in out.values())) for k in ('dbx', 'fab', 'fmod', 'fsvc', 'gh', 'srch', 'wiq', 'bing')}}


# ---------------------------------------------------------------------------------------------- IQ pipeline, one row per account
def iq_map():
    m = json.load(open(os.path.join(ASSETS, 'iq_map.json'), encoding='utf-8'))
    order = [k for k in (m.get('order') or IQ_KEYS) if k in IQ_KEYS]
    return [(k, re.compile(m['rules'][k], re.I)) for k in order if (m.get('rules') or {}).get(k)]


def iq_of(w, rules):
    for k, rx in rules:
        if rx.search(w or ''):
            return k
    return ''


def _add_days(iso, n):
    import datetime
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=n)).isoformat()


def q_pipe(ids, fy, wl, win):
    P = "'%s'" % PIPE
    st = lambda vals: 'TREATAS({%s}, %s[MilestoneStatus])' % (', '.join(_q(x) for x in vals), P)
    fyf = "'1) Calendar'[Fiscal Year] = \"%s\"" % fy
    # whole days, as the OU page compares the created day: [a, b] includes milestones created at any time on day b
    created = lambda a, b: '%s[MilestoneCreatedDate] >= %s && %s[MilestoneCreatedDate] < %s + 1' % (P, _day(a), P, _day(b))
    # the fiscal-year value of each milestone to whole dollars, then added up, as the OU page adds up its milestones
    fysum = lambda *f: 'CALCULATE(SUMX(VALUES(%s[MilestoneID]), ROUND(CALCULATE(SUM(%s[PipelineACR])), 0)), %s)' % (P, P, ', '.join((fyf,) + f))
    cols = []
    for k, w in wl.items():
        f = 'TREATAS({%s}, %s[MilestoneWorkload])' % (', '.join(_q(x) for x in w), P)
        cols += ['"%so", %s' % (k, fysum(f, st(OPEN))),
                 '"%sc", %s' % (k, fysum(f, st(OPEN), '%s[MilestoneCommitment] = "Committed"' % P)),
                 '"%sn", CALCULATE(DISTINCTCOUNT(%s[MilestoneID]), %s, %s)' % (k, P, f, st(OPEN)),
                 '"%sg", %s' % (k, fysum(f, created(win['s'], win['e']))),
                 '"%sgn", CALCULATE(DISTINCTCOUNT(%s[MilestoneID]), %s, %s)' % (k, P, f, created(win['s'], win['e'])),
                 '"%sp", %s' % (k, fysum(f, created(win['ps'], win['pe'])))]
    cols += ['"fdyo", %s' % fysum(st(OPEN), 'TREATAS({"Foundry Models", "Foundry Services"}, %s[StrategicPillar])' % P),
             '"allo", %s' % fysum(st(OPEN))]
    return ("DEFINE VAR _p = TREATAS(%s, %s[StrategicPillar])\nEVALUATE SUMMARIZECOLUMNS('2) Account'[TPID], TREATAS({%s}, '2) Account'[TPID]), _p, %s)"
            % (PILLARS, P, _ids(ids), ', '.join(cols)))


def step_pipe(c):
    """IQ pipeline per account and IQ layer: the milestone workloads are mapped to an IQ layer with assets/iq_map.json (the same
    rules as the OU pages), then the open pipeline still to land in the fiscal year, its committed part, the open milestones, and the
    pipeline created in the last 60 days to the latest milestone date (and the 60 days before) are read per account."""
    per = c.load('period'); fy = per['fy']
    P = "'%s'" % PIPE
    q_wl = ('EVALUATE SUMMARIZECOLUMNS(%s[StrategicPillar], %s[MilestoneWorkload], TREATAS(%s, %s[StrategicPillar]), "n", COUNTROWS(%s))'
            % (P, P, PILLARS, P, P))
    q_asof = 'EVALUATE ROW("created", MAX(%s[MilestoneCreatedDate]), "committed", MAX(%s[MilestoneCommittedOn]))' % (P, P)
    caip = c.ds('caip')
    got, _ = c.P.run_jobs(caip, [c.fixed('workloads', q_wl, 'au_pipe'), c.fixed('asof', q_asof, 'au_pipe')], c.raw('au_pipe'))
    rules = iq_map()
    wl = collections.defaultdict(list)
    all_wl = collections.Counter()
    for r in U.strip_keys(got['workloads'], [PIPE]):
        w = r.get('MilestoneWorkload') or ''
        all_wl[w] += int(round(U.num(r.get('n'))))
        k = iq_of(w, rules)
        if k and w not in wl[k]:
            wl[k].append(w)
    asof = ''
    if got['asof']:
        ds_ = sorted(x for x in (U.day(v) for v in got['asof'][0].values()) if x)
        asof = ds_[-1] if ds_ else ''
    if not asof:
        _stop('The latest milestone date could not be read from the CAIP pipeline.')
    g = GROWTH_DAYS
    win = {'d': g, 's': _add_days(asof, -(g - 1)), 'e': asof, 'ps': _add_days(asof, -(2 * g - 1)), 'pe': _add_days(asof, -g)}
    wl = {k: sorted(wl[k]) for k in IQ_KEYS if wl.get(k)}
    rows, capped = c.P.run_chunked(caip, lambda ch: q_pipe(ch, fy, wl, win), c.tpids(), _chunk(c, 'pipe'), c.raw('au_pipe'),
                                   'iqpw_%s_%s_%s' % (fy, asof, U.fingerprint(sorted(x for v in wl.values() for x in v))))
    out = {}
    keys = [k + s for k in wl for s in ('o', 'c', 'n', 'g', 'gn', 'p')] + ['fdyo', 'allo']
    for r in U.strip_keys(rows, ['2) Account']):
        v = {k: round(U.num(r.get(k)), 2) for k in keys}
        if any(v.values()):
            out[_tp(r.get('TPID'))] = v
    c.save('au_pipe', {'fy': fy, 'asOf': asof, 'window': win, 'workloads': wl, 'unmatched': [w for w, _ in all_wl.most_common() if not iq_of(w, rules)][:25],
                       'rows': out, 'capped': capped})
    return {'accounts': len(out), 'asOf': asof, 'iqWorkloads': {k: len(v) for k, v in wl.items()},
            'iqOpen': round(sum(sum(v.get(k + 'o', 0) for k in wl) for v in out.values()))}


# ---------------------------------------------------------------------------------------------- Copilot Studio, one row per account
def q_cs(ids, m0, last):
    rng = "FILTER(ALL('Calendar'[FiscalMonth]), 'Calendar'[FiscalMonth] >= %s && 'Calendar'[FiscalMonth] <= %s)" % (_d(m0), _d(last))
    return ("EVALUATE SUMMARIZECOLUMNS('Accounts'[TPID], TREATAS({%s}, 'Accounts'[TPID]), TREATAS({\"Daily\"}, 'Version'[Version]), "
            "\"ccr\", CALCULATE(SUMX(VALUES('Calendar'[FiscalMonth]), %s), %s), \"packs\", CALCULATE([# of InitiatedUnits], TREATAS({1}, 'Product'[CopilotorPVA]), "
            "'Calendar'[FiscalMonth] = %s))" % (_ids(ids), _rd('[CCR]'), rng, _d(last)))


def step_cs(c):
    """Copilot Studio ACR over the last 12 closed months (each month to whole dollars, as the OU page) and the credit packs of the
    last closed month."""
    per = c.load('period'); m0, last = per['months'][1], per['last']
    rows, _ = c.P.run_chunked(c.ds('cs'), lambda ch: q_cs(ch, m0, last), c.tpids(), _chunk(c, 'cs'), c.raw('au_cs'), 'cs12w_' + last)
    out = {}
    for r in U.strip_keys(rows, ['Accounts']):
        v = {'ccr': round(U.num(r.get('ccr')), 2), 'packs': int(round(U.num(r.get('packs'))))}
        if v['ccr'] or v['packs']:
            out[_tp(r.get('TPID'))] = v
    c.save('au_cs', {'rows': out})
    return {'accounts': len(out), 'ccr12m': round(sum(v['ccr'] for v in out.values()))}


# ---------------------------------------------------------------------------------------------- published agents and messages
def step_cat(c):
    """Published Copilot Studio agents and messages in the last 28 days (Copilot Studio CAT)."""
    cat = c.ds('cat'); tp = c.tpids(); ch = _chunk(c, 'cat')
    state = {'text': False}
    lst = lambda ids: (', '.join('"%s"' % int(t) for t in ids) if state['text'] else _ids(ids))
    q_ag = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('Tenants'[TPId], TREATAS({%s}, 'Tenants'[TPId]), \"agents\", [Agents], \"pub\", [Published Agents])" % lst(ids))
    q_us = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('MCSUsage'[TPId], TREATAS({%s}, 'MCSUsage'[TPId]), \"m28\", SUM('MCSUsage'[Messages 28d]))" % lst(ids))
    got, _ = c.P.run_jobs(cat, [('ag', q_ag, tp, ch), ('us', q_us, tp, ch)], c.raw('au_cat'))
    ag, us = got['ag'], got['us']
    if not ag and not us:
        state['text'] = True
        try:
            got, _ = c.P.run_jobs(cat, [('agT', q_ag, tp, ch), ('usT', q_us, tp, ch)], c.raw('au_cat'))
            ag, us = got['agT'], got['usT']
        except (U.Throttled, U.Paused):
            raise
        except Exception as e:
            c.log('no Copilot Studio agents or messages for these accounts (text key not accepted: %s)', str(e)[:120])
    ci = lambda rows, tab: [{('TPId' if str(kk).lower() == 'tpid' else kk): v for kk, v in r.items()} for r in U.strip_keys(rows, [tab])]
    out = {}
    for r in ci(ag, 'Tenants'):
        out.setdefault(_tp(r.get('TPId')), {})['pub'] = int(round(U.num(r.get('pub'))))
        out[_tp(r.get('TPId'))]['ag'] = int(round(U.num(r.get('agents'))))
    for r in ci(us, 'MCSUsage'):
        out.setdefault(_tp(r.get('TPId')), {})['m28'] = int(round(U.num(r.get('m28'))))
    c.save('au_cat', {'rows': out})
    return {'accounts': len(out), 'published': sum(v.get('pub', 0) for v in out.values())}


# ---------------------------------------------------------------------------------------------- Copilot seats and Power BI users
def step_sig(c):
    tp = c.tpids(); ch = _chunk(c, 'sig'); d = c.raw('au_sig')
    got, _ = c.P.run_jobs(c.ds('m365'), [('m365', lambda x: S.Q_M365(x), tp, ch)], d)
    m365 = S.parse_m365(got['m365'])
    got, _ = c.P.run_jobs(c.ds('adi'), [('pbia', lambda x: S.Q_PBI_A(x), tp, ch)], d)
    pbi = S.parse_pbi(got['pbia'], None)
    c.save('au_sig', {'m365': m365, 'pbi': {t: {'u': v['u'], 'uy': v['uy']} for t, v in pbi.items()}})
    return {'seats': len(m365), 'powerBi': len(pbi), 'seatsTotal': sum(v['s'] for v in m365.values())}


FUNCS = {'au_roster': step_roster, 'au_acr': step_acr, 'au_pipe': step_pipe, 'au_cs': step_cs, 'au_cat': step_cat, 'au_sig': step_sig}

"""The Microsoft IQ archetype rules in Python: signals, archetype, tier, entry IQ, priority, the IQ pipeline case and the plays
the usage data opens.

The same rules run in the page (assets/app.js, classifyAll). This module is the second, independent implementation: the page
check compares the page with it account by account (tests/reference_rules.py), and the Americas all-up build classifies with it,
so all three views count an account the same way. Change a rule in both places, and in references/data-and-logic.md.

One account's input (`inp`), every value over the last 12 closed months unless said otherwise:
  seats, elig, pen (0..1 or None), paid (paid wall to wall flag 0/1), pbiU (Power BI monthly users),
  fab, dbx, srch (Azure AI Search), web (Web IQ + Grounding with Bing), fbld (Foundry builders), fdy (Foundry), cs (Copilot Studio ACR), gh,
  packs (credit packs, last closed month), m28 (Copilot Studio messages, 28 days), pub (published Copilot Studio agents),
  agTok (agent tokens, last closed month), agSh (agent share of all Foundry tokens, 0..1), ti (Tools & IQ pillar 0/1),
  iqOpen (open IQ pipeline, fiscal year), iqN (open IQ milestones), fdyOpen (open Foundry pipeline),
  ttdPbi, chat (Power BI 360: Power BI users and chat with your data users, last closed month; None when not on record),
  spMau (SharePoint monthly active users), cwU, cwCr (Cowork credit users and credits), acq, adp (Foundry acquired, adopted 0/1),
  np (pillars met), pillars ({'mu','ti','au','ao'} 0/1),
  ghc, ghe, ghau (GitHub Copilot seats, GitHub Enterprise seats licensed and metered, GitHub Copilot active users: last closed month),
  fgbTag (on the Fabric Go Big program list, 0/1: the OU pages read program lists, the all-up does not)."""
import bisect, math

DEF = dict(tW=10000, tWE=1000, wPen=0.8, tPB=10000, tPBE=1000, pbUtil=0.5, tF=250000, tD=250000, tDE=50000, tK=50000, tKE=10000,
           tX=15000, tXE=1000, tA=250000, tAE=50000, tCS=25000, tCSE=10000, tPK=20, tPKE=5, tMS=100000, tMSE=50000, tAG=1000, tGH=25000,
           tP=50000, tAT=5000000, tAS=0.05, tASE=0.01, tTDp=1000, tTDs=1000, tTDr=0.05, tSP=10000, tSPE=1000,
           tGHS=100, tGHW=1000, tGBF=250000, tGBP=50000, tFGB=100000)
LK = ('W', 'B', 'K', 'X', 'A')
LAYER_IQ = {'W': 'work', 'B': 'fabric', 'K': 'foundry', 'X': 'web', 'A': 'foundry'}
IQ_KEYS = ('work', 'fabric', 'foundry', 'web')
OPEN = ('On Track', 'At Risk', 'Blocked')
USE = ('ttd', 'fiqsp', 'cowork', 'pillars', 'ghiq')
MOTIONS = ('fgb', 'gb', 'flex', 'fa')      # Fabric Go Big, Foundry Go Big, AI Flex Plan, Frontier Accelerate (land)
ORDER = ('A', 'B', 'C', 'D', 'E', 'F', 'G')
PILLAR_N = {'mu': 'Model usage', 'ti': 'Tools & IQ', 'au': 'Agent usage', 'ao': 'AI Ops'}


def _z(x):
    return x or 0


def signals(inp, c=DEF):
    """-> {layer: (high, emerging)} and the flags the plays use."""
    g = lambda k: _z(inp.get(k))
    seats, elig, pbiu, pen = g('seats'), g('elig'), g('pbiU'), inp.get('pen')
    w2w = seats > 0 and (inp.get('paid') == 1 or (pen is not None and pen >= c['wPen']))
    util = pbiu / elig if (elig and pbiu) else None
    pbihi = pbiu >= c['tPB'] or (pbiu >= c['tPBE'] and util is not None and util >= c['pbUtil'])
    csh = g('cs') >= c['tCS'] or g('packs') >= c['tPK'] or g('m28') >= c['tMS'] or g('pub') >= c['tAG']
    cse = g('cs') >= c['tCSE'] or g('packs') >= c['tPKE'] or g('m28') >= c['tMSE']
    tok, sh = g('agTok'), g('agSh')
    agh = tok >= c['tAT'] and sh >= c['tAS']
    age = agh or tok >= c['tAT'] or (tok > 0 and sh >= c['tASE'])
    tip = bool(inp.get('ti'))
    S = {'W': (w2w or seats >= c['tW'], seats >= c['tWE']),
         'B': (pbihi or g('fab') >= c['tF'] or g('dbx') >= c['tD'], pbiu >= c['tPBE'] or g('fab') >= c['tDE'] or g('dbx') >= c['tDE']),
         'K': (g('srch') >= c['tK'], g('srch') >= c['tKE'] or tip),
         'X': (g('web') >= c['tX'], g('web') >= c['tXE']),
         'A': (g('fbld') >= c['tA'] or csh or agh, g('fbld') >= c['tAE'] or cse or age)}
    tp = inp.get('ttdPbi')
    chat_sh = (g('chat') / tp) if tp else 0.0
    gh = max(g('ghc'), g('ghe')) >= c['tGHS']
    F = {'w2w': w2w, 'pbiHi': pbihi, 'CSH': csh, 'CSE': cse, 'AGH': agh, 'AGE': age, 'TIP': tip,
         'TTD': tp is not None and pbiu >= c['tTDp'] and seats >= c['tTDs'] and chat_sh < c['tTDr'],
         'TTL': tp is not None and g('chat') > 0 and chat_sh >= c['tTDr'], 'chatSh': chat_sh,
         'SPH': g('spMau') >= c['tSP'], 'SPE': g('spMau') >= c['tSPE'], 'CW': g('cwU') > 0 or g('cwCr') > 0,
         'FAQ': bool(inp.get('acq')), 'FAD': bool(inp.get('adp')),
         'GH': gh, 'GHIQ': gh and seats >= c['tGHW'] and pbihi}
    return S, F


def archetype(S):
    hi = {k: v[0] for k, v in S.items()}
    em = {k: v[1] for k, v in S.items()}
    if hi['W'] and hi['B'] and (hi['A'] or hi['K']):
        return 'A'
    if hi['W'] and hi['B']:
        return 'B'
    if hi['W']:
        return 'C'
    if hi['B']:
        return 'D'
    if hi['A'] or hi['K'] or hi['X']:
        return 'E'
    if any(em.values()):
        return 'F'
    return 'G'


def tier(S):
    n = sum(1 for v in S.values() if v[0])
    return 1 if n >= 3 else 2 if n == 2 else 3 if n == 1 else 4 if any(v[1] for v in S.values()) else 5


def level(S, k):
    return 'hi' if S[k][0] else 'em' if S[k][1] else 'no'


class Pct(object):
    """Percentile of a positive value among the positive values of a population (0 for zero), as the page computes it."""

    def __init__(self, vals):
        self.pos = sorted(v for v in vals if v and v > 0)

    def __call__(self, v):
        n = len(self.pos)
        if not (v and v > 0) or not n:
            return 0.0
        lo = bisect.bisect_left(self.pos, v)
        eq = bisect.bisect_right(self.pos, v) - lo
        return 100.0 * (lo + 0.5 * eq) / n


def population(inps):
    """The percentile maps of one page (an OU, a manager's team): computed over all its accounts, whatever the filters."""
    col = lambda k: [_z(x.get(k)) for x in inps]
    return {k: Pct(col(k)) for k in ('seats', 'pbiU', 'fab', 'dbx', 'srch', 'web', 'fbld', 'cs', 'packs', 'pub', 'agTok', 'iqOpen')}


def strength(inp, P):
    g = lambda k: _z(inp.get(k))
    return {'W': P['seats'](g('seats')), 'B': max(P['pbiU'](g('pbiU')), P['fab'](g('fab')), P['dbx'](g('dbx'))), 'K': P['srch'](g('srch')),
            'X': P['web'](g('web')), 'A': max(P['fbld'](g('fbld')), P['cs'](g('cs')), P['packs'](g('packs')), P['pub'](g('pub')), P['agTok'](g('agTok')))}


def entry(k, S, inp, P):
    """The IQ to lead with."""
    if k in ('A', 'B', 'C'):
        return 'work'
    if k == 'D':
        return 'fabric'
    if k == 'E':
        return 'web' if S['X'][0] and not S['A'][0] and not S['K'][0] else 'foundry'
    if k == 'F':
        s = strength(inp, P)
        em = sorted((x for x in LK if S[x][1]), key=lambda x: -s[x])
        return LAYER_IQ[em[0]] if em else ''
    return ''


def js_round(x):
    """Math.round: the nearest integer, halves toward +infinity."""
    f = math.floor(x)
    return int(f + 1 if x - f >= 0.5 else f)


def priority(inp, P):
    g = lambda k: _z(inp.get(k))
    sig = sorted([P['seats'](g('seats')), P['pbiU'](g('pbiU')), P['fab'](g('fab')), P['dbx'](g('dbx')), P['srch'](g('srch')), P['web'](g('web')),
                  P['fbld'](g('fbld')), max(P['cs'](g('cs')), P['packs'](g('packs')), P['pub'](g('pub')), P['agTok'](g('agTok')))], reverse=True)
    pull = (sig[0] + sig[1] + sig[2]) / 3
    gap = 100 - P['iqOpen'](g('iqOpen'))
    return js_round(0.6 * pull + 0.4 * gap)


def pipeline_case(inp, S, t, c=DEF):
    n, op = _z(inp.get('iqN')), _z(inp.get('iqOpen'))
    flight = n > 0 and op >= c['tP']
    state = 'none' if n == 0 else 'flight' if flight else 'thin'
    case = 'protect' if flight else 'refresh' if (S['K'][0] or S['X'][0]) else 'create' if t <= 3 else 'later'
    return state, case


def plays(inp, k, S, F, c=DEF):
    """Frontier Accelerate plays and AI Flex Plan fit (as the page), and the four plays the usage data opens."""
    g = lambda x: _z(inp.get(x))
    flex = [w for w, ok in (('Foundry', g('fdy') >= 25000), ('Copilot Credits', F['CSE']), ('GitHub', g('gh') >= c['tGH'])) if ok]
    fa = []
    if k != 'G':
        fa.append('workshop')
    if k in 'BCDE':
        fa.append('caf')
    if g('fbld') >= c['tAE'] or g('fdyOpen') >= 50000:
        fa.append('credits')
    if k == 'A':
        fa.append('fde')
    if len(flex) >= 2:
        fa.append('flex')
    if k in ('A', 'B'):
        fa.append('frontier')
    use = []
    if F['TTD']:
        use.append('ttd')            # turn on talk to your data: Power BI and Copilot seats at scale, few people talk to their data yet
    if F['SPH'] and not S['K'][0]:
        use.append('fiqsp')          # Foundry IQ on SharePoint: the content is there, Foundry IQ is not at the high bar
    if F['CW']:
        use.append('cowork')         # Work IQ in use through Cowork: capture business plugins
    if F['FAQ'] and not F['FAD']:
        use.append('pillars')        # Foundry acquired, not adopted: close the missing pillars
    if F['GHIQ']:
        use.append('ghiq')           # Microsoft 365 Copilot, GitHub and Power BI all at scale: bring the IQs into GitHub
    return fa, flex, use


def commercial(inp, k, F, flex, c=DEF):
    """The commercial motions an account fits and their order: Fabric Go Big builds the data foundation, Foundry Go Big lands the
    agent workload, AI Flex Plan wins the commitment; Frontier Accelerate lands the rest (workshop, assessment). -> (gb, fgb, seq)."""
    g = lambda x: _z(inp.get(x))
    gb = g('fdy') >= c['tGBF'] or g('fdyOpen') >= c['tGBP']
    fit = g('fab') >= c['tFGB'] or (F['pbiHi'] and (g('fab') >= c['tDE'] or g('dbx') >= c['tDE']))
    fgb = 'list' if inp.get('fgbTag') else 'fit' if fit else ''
    seq = [m for m, ok in (('fgb', bool(fgb)), ('gb', gb), ('flex', len(flex) >= 2)) if ok]
    if not seq and k != 'G':
        seq = ['fa']
    return gb, fgb, seq


def classify_all(inps, c=DEF):
    """inps: list of input dicts (one page). -> list of results aligned with inps."""
    P = population(inps)
    out = []
    for inp in inps:
        S, F = signals(inp, c)
        k = archetype(S)
        t = tier(S)
        st, case = pipeline_case(inp, S, t, c)
        fa, flex, use = plays(inp, k, S, F, c)
        gb, fgb, seq = commercial(inp, k, F, flex, c)
        out.append({'k': k, 'tier': t, 'entry': entry(k, S, inp, P), 'pri': priority(inp, P), 'lv': {x: level(S, x) for x in LK},
                    'pstate': st, 'pcase': case, 'plays': fa, 'flexW': flex, 'flexFit': len(flex) >= 2, 'use': use, 'F': F,
                    'gb': gb, 'fgb': fgb, 'seq': seq})
    return out


def l12(arr):
    t = 0
    for i in range(1, 13):                 # in the page's order, so the sums agree to the last bit
        t += (arr[i] if arr and i < len(arr) else 0) or 0
    return t


def input_from_page_account(a):
    """data.json account (the territory and OU pages) -> the rules input."""
    m, p, x, A = a.get('m365') or {}, a.get('pbi') or {}, a.get('csx') or {}, a['acr']
    fa, ttd, sp, cw, gh = a.get('fa') or {}, a.get('ttd'), a.get('sp') or {}, a.get('cw') or {}, a.get('gh') or {}
    fy = lambda ms: float(ms.get('fy') or 0)
    opn = [ms for ms in a.get('ms') or [] if ms.get('st') in OPEN]
    iq = [ms for ms in opn if ms.get('iq') in IQ_KEYS]
    iq_open = fdy_open = 0
    for ms in iq:
        iq_open += fy(ms)
    for ms in opn:
        if ms.get('p') == 'fdy':
            fdy_open += fy(ms)
    return {'seats': m.get('s') or 0, 'elig': m.get('e') or 0, 'pen': m.get('p'), 'paid': m.get('w'), 'pbiU': p.get('u') or 0,
            'fab': l12(A['fab']), 'dbx': l12(A['dbx']), 'srch': l12(A['srch']), 'web': l12([(w or 0) + (b or 0) for w, b in zip(A['wiq'], A['bing'])]),
            'fbld': l12(A['fbld']), 'fdy': l12(A['fdy']), 'cs': l12(A['cs']), 'gh': l12(A['gh']), 'packs': (a.get('packs') or [0] * 5)[3] or 0,
            'm28': x.get('m28') or 0, 'pub': x.get('pub') or 0, 'agTok': fa.get('tok') or 0, 'agSh': fa.get('sh') or 0, 'ti': fa.get('ti') or 0,
            'iqOpen': iq_open, 'iqN': len(iq), 'fdyOpen': fdy_open,
            'ttdPbi': max(ttd.get('pbi') or 0, 0) if ttd else None, 'chat': (ttd or {}).get('cwyd') or 0, 'spMau': sp.get('mau') or 0,
            'cwU': cw.get('cu') or 0, 'cwCr': cw.get('cr') or 0, 'acq': fa.get('acq') or 0, 'adp': fa.get('adp') or 0,
            'ghc': gh.get('c') or 0, 'ghe': (gh.get('e') or 0) + (gh.get('m') or 0), 'ghau': gh.get('au') or 0,
            'fgbTag': 1 if (a.get('tags') or {}).get('fgb') else 0}

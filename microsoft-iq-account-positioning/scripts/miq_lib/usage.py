"""IQ usage pulls: Foundry adoption (agent tokens and the four pillars), Work IQ in use (Cowork credits, Microsoft 365 Copilot
agent use, the FY27 Modern Work position), SharePoint usage (the content Foundry IQ grounds on), talk to your data in
Power BI (the Fabric IQ front door) and GitHub (Copilot and Enterprise seats: where the developers who build agents work).

Each step reads the roster and the period, asks one row per account in chunks well under the 1,000-row answer cap, and writes
one file under <run>/norm. The sources are soft: a source this person cannot read, or one whose schema changed, is recorded
as not collected and the pull goes on. Every value is for the last closed month unless the field says otherwise. Read only."""
import calendar, collections

from . import pbi_util as U

SOFT = ('fadopt', 'mwork', 'pbicop', 'ghub')

# What each pull needs from the visible schema (checked live, like every other source).
REQ = {
    'aifd': {'tables': {'Dim_AI_metrics': ['TPID', 'FiscalMonth', 'FieldSuperSummarySegment', 'Model_Usage_Pillar', 'Tools_IQ_Pillar',
                                           'Agent_Usage_Pillar', 'AI_Ops_Pillar', 'Num_Pillars', 'Foundry_acquired', 'Foundry_adopted',
                                           'num_tokens_total', 'TotalTokens', 'Agent_Tokens_per', 'num_agents_total', 'num_runs_total',
                                           'num_tokens_prompt', 'num_tokens_hosted', 'num_tokens_eRAPI', 'num_agents_prompt', 'num_agents_hosted',
                                           'Foundry_IQ_ACR', 'Web_IQ_ACR', 'Tools_IQ_ACR', 'Tools_IQ_Threshold', 'Model_Usage_ACR',
                                           'Model_Usage_Threshold', 'Tracing', 'Evaluation', 'Optimization']}, 'measures': []},
    'p360': {'tables': {'Account': ['TPID'], 'Calendar': ['Calendar Date']},
             'measures': ['Power BI MAU', 'Power BI Copilot MAU', 'Chat with your Data MAU', 'Power BI M365 Copilot MAU',
                          'Standalone Agent (CWYD) MAU', 'Enabled MAU', 'Hindrance MAU']},
    'aiwf': {'tables': {'Actual Usage Accounts': ['TPIDINT']}, 'measures': ['SPO MAU Daily', '% SPO MAU AU']},
    'rw': {'tables': {'FY27 Account Position': ['TPID', 'ME5_Seats', 'ME7_Seats', 'Agent365Seats', 'AgentMAU', 'CopilotPAU', 'LeadwithCowork',
                                                'LeadwithAgent365', 'CoworkWhitespace'],
                      'Copilot Cowork': ['TPID', 'Cowork_MAU', 'Cowork_Credit_Users_Monthly', 'Cowork_Total_Credits_Monthly']}, 'measures': []},
    'ghub': {'tables': {'Dim_Account': ['TPID'], 'Dim_Calendar': ['FiscalMonth', 'IsClosed'],
                        'Dim_DevServices_telemetry': ['TPID', 'FiscalMonth', 'GHCP_Active_Users']},
             'measures': ['LCM GHCP Seats', 'LCM GHE License Seats', 'LCM GHE metered Seats', 'GHCP Penetration (%) LCM',
                          'GHCP Monthly Whitespace Seats LCM', 'LCM AIC ($)']},
}
COWORK = "'Fact_CoworkUsage_Managed'"      # in the M365 Copilot model (the seats source): Cowork credits and the people using them


def _ids(tpids):
    return ', '.join(str(int(t)) for t in tpids)


def _tp(v):
    return str(v).strip().lstrip("'").split('.')[0]


def _d(ym):
    return 'DATE(%d,%d,%d)' % (int(ym[:4]), int(ym[5:7]), 1)


def _end(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return 'DATE(%d,%d,%d)' % (y, m, calendar.monthrange(y, m)[1])


def _prev(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return '%04d-%02d' % ((y, m - 1) if m > 1 else (y - 1, 12))


def _n(v):
    x = U.num(v)
    return round(x, 6) if abs(x) < 1 else round(x, 2)


def _soft(c, key):
    """The model for a soft source, or (None, reason)."""
    try:
        return c.ds(key), ''
    except (U.Throttled, U.Paused):
        raise
    except Exception as e:
        return None, str(e)[:300]


# ---------------------------------------------------------------------------------------------- Foundry adoption
_FA_COLS = [('seg', 'FieldSuperSummarySegment', 0), ('mu', 'Model_Usage_Pillar', 1), ('ti', 'Tools_IQ_Pillar', 1), ('au', 'Agent_Usage_Pillar', 1),
            ('ao', 'AI_Ops_Pillar', 1), ('np', 'Num_Pillars', 1), ('acq', 'Foundry_acquired', 1), ('adp', 'Foundry_adopted', 1),
            ('tok', 'num_tokens_total', 1), ('all', 'TotalTokens', 1), ('sh', 'Agent_Tokens_per', 1), ('ag', 'num_agents_total', 1),
            ('runs', 'num_runs_total', 1), ('tp', 'num_tokens_prompt', 1), ('th', 'num_tokens_hosted', 1), ('te', 'num_tokens_eRAPI', 1),
            ('ap', 'num_agents_prompt', 1), ('ah', 'num_agents_hosted', 1), ('fiq', 'Foundry_IQ_ACR', 1), ('wiq', 'Web_IQ_ACR', 1),
            ('tia', 'Tools_IQ_ACR', 1), ('tit', 'Tools_IQ_Threshold', 1), ('mua', 'Model_Usage_ACR', 1), ('mut', 'Model_Usage_Threshold', 1),
            ('tr', 'Tracing', 1), ('ev', 'Evaluation', 1), ('opt', 'Optimization', 1)]


def q_fadopt(ids, months):
    t = "'Dim_AI_metrics'"
    cols = ', '.join('"%s", %s[%s]%s' % (k, t, col, ' + 0' if num else '') for k, col, num in _FA_COLS)
    return ("EVALUATE CALCULATETABLE(SELECTCOLUMNS(%s, \"TPID\", %s[TPID], \"M\", %s[FiscalMonth], %s), TREATAS({%s}, %s[TPID]), "
            "%s[FiscalMonth] IN {%s})" % (t, t, t, cols, _ids(ids), t, t, ', '.join(_d(m) for m in months)))


def parse_fadopt(rows, last):
    cur, prev = {}, {}
    for r in U.strip_keys(rows, ['Dim_AI_metrics']):
        m = U.ym(r.get('M'))
        rec = {k: (r.get(k) or '') if not num else _n(r.get(k)) for k, _, num in _FA_COLS}
        for k in ('mu', 'ti', 'au', 'ao', 'np', 'acq', 'adp', 'tr', 'ev', 'opt', 'ag', 'ap', 'ah', 'runs', 'tok', 'all', 'tp', 'th', 'te'):
            rec[k] = int(round(rec[k]))
        (cur if m == last else prev)[_tp(r.get('TPID'))] = rec
    return cur, prev


def step_fadopt(c):
    """The Foundry adoption pillars, agent tokens and the agent share of all Foundry tokens (MSXI 2.0 AI Foundry Adoption)."""
    per = c.load('period'); last = per['last']; prv = _prev(last)
    ds, why = _soft(c, 'aifd')
    if not ds:
        c.save('fadopt', {'collected': False, 'why': why, 'month': last})
        return {'collected': False, 'why': why}
    rows, capped = c.P.run_chunked(ds, lambda ch: q_fadopt(ch, [last, prv]), c.tpids(), 450, c.raw('fadopt'), 'fa_' + last)
    cur, prev = parse_fadopt(rows, last)
    keep = ('np', 'acq', 'adp', 'tok', 'all', 'sh', 'mu', 'ti', 'au', 'ao')
    c.save('fadopt', {'collected': True, 'month': last, 'prevMonth': prv, 'rows': cur,
                      'prev': {t: {k: v[k] for k in keep} for t, v in prev.items()}, 'capped': capped})
    return {'accounts': len(cur), 'acquired': sum(1 for v in cur.values() if v['acq']), 'adopted': sum(1 for v in cur.values() if v['adp']),
            'agentTokens': sum(v['tok'] for v in cur.values()), 'withAgentShare5pct': sum(1 for v in cur.values() if v['sh'] >= 0.05)}


# ---------------------------------------------------------------------------------------------- Work IQ in use, SharePoint, Modern Work position
def q_cowork(ids, last):
    f = COWORK
    mtd = lambda col: "CALCULATE(MAX(%s[%s]), %s[TrendType] = \"MTD\", %s[FiscalMonth] = %s)" % (f, col, f, f, _d(last))
    rl = lambda col: "CALCULATE(SUM(%s[%s]), %s[TrendType] = \"RL28\", %s[Date] = _d)" % (f, col, f, f)
    return ("DEFINE VAR _d = CALCULATE(MAX(%s[Date]), ALL(%s))\nEVALUATE SUMMARIZECOLUMNS(%s[TPID], TREATAS({%s}, %s[TPID]), "
            "\"cr\", %s + 0, \"cu\", %s + 0, \"cr28\", %s + 0, \"cu28\", %s + 0, \"d\", _d)"
            % (f, f, f, _ids(ids), f, mtd('TotalWorkUnitCredits'), mtd('CreditUsers'), rl('TotalWorkUnitCredits'), rl('CreditUsers')))


def q_position(ids):
    t = "'FY27 Account Position'"
    cols = ['ME5_Seats', 'ME7_Seats', 'Agent365Seats', 'AgentMAU', 'CopilotPAU', 'CoworkWhitespace']
    return ("EVALUATE CALCULATETABLE(SELECTCOLUMNS(%s, \"TPID\", %s[TPID], %s, \"lc\", %s[LeadwithCowork], \"la\", %s[LeadwithAgent365]), TREATAS({%s}, %s[TPID]))"
            % (t, t, ', '.join('"%s", %s[%s] + 0' % (x, t, x) for x in cols), t, t, _ids(ids), t))


def q_cwmau(ids):
    t = "'Copilot Cowork'"
    return ("EVALUATE CALCULATETABLE(SELECTCOLUMNS(%s, \"TPID\", %s[TPID], \"mau\", %s[Cowork_MAU] + 0, \"cu\", %s[Cowork_Credit_Users_Monthly] + 0, "
            "\"cr\", %s[Cowork_Total_Credits_Monthly] + 0), TREATAS({%s}, %s[TPID]))" % (t, t, t, t, t, _ids(ids), t))


def q_spo(ids):
    t = "'Actual Usage Accounts'"
    return ("EVALUATE SUMMARIZECOLUMNS(%s[TPIDINT], TREATAS({%s}, %s[TPIDINT]), \"spo\", [SPO MAU Daily] + 0, \"pct\", [%% SPO MAU AU] + 0)"
            % (t, _ids(ids), t))


def step_mwork(c):
    """Work IQ in use and the content behind Foundry IQ: Cowork credits and the people using them (M365 Copilot), Cowork monthly
    users and the FY27 Modern Work position (ME5, ME7 and Agent 365 seats, Microsoft 365 Copilot agent users), and SharePoint
    monthly active users (MSXI AI Workforce usage). Each source on its own: one that cannot be read is noted and skipped."""
    per = c.load('period'); last = per['last']; tp = c.tpids()
    out = {'month': last, 'cw': {}, 'pos': {}, 'sp': {}, 'collected': {}, 'notes': []}
    # Cowork credits, month-to-date at the end of the last closed month (the whole month) and the last 28 days
    try:
        rows, _ = c.P.run_chunked(c.ds('m365'), lambda ch: q_cowork(ch, last), tp, 450, c.raw('mwork'), 'cowork_' + last)
        for r in U.strip_keys(rows, ['Fact_CoworkUsage_Managed']):
            v = {k: int(round(U.num(r.get(k)))) for k in ('cr', 'cu', 'cr28', 'cu28')}
            if any(v.values()):
                v['d'] = U.day(r.get('d')) or ''
                out['cw'][_tp(r.get('TPID'))] = v
        out['collected']['cowork'] = True
    except (U.Throttled, U.Paused):
        raise
    except Exception as e:
        out['collected']['cowork'] = False; out['notes'].append('Cowork credits not read: %s' % str(e)[:240])
    # FY27 Modern Work position and Cowork monthly users (MSXI Remote Work GTM FY27): context for the OU pages, not read for the all-up
    ds, why = _soft(c, 'rw') if (c.args.get('kind') or '') != 'allup' else (None, 'not read for the all-up page')
    if ds:
        try:
            got, _ = c.P.run_jobs(ds, [('pos', q_position, tp, 450), ('cwmau', q_cwmau, tp, 450)], c.raw('mwork'))
            for r in U.strip_keys(got['pos'], ['FY27 Account Position']):
                v = {k: int(round(U.num(r.get(k)))) for k in ('ME5_Seats', 'ME7_Seats', 'Agent365Seats', 'AgentMAU', 'CopilotPAU', 'CoworkWhitespace')}
                v = {'me5': v['ME5_Seats'], 'me7': v['ME7_Seats'], 'a365': v['Agent365Seats'], 'agMau': v['AgentMAU'], 'pau': v['CopilotPAU'],
                     'cwWs': v['CoworkWhitespace'], 'lc': (r.get('lc') or '').strip(), 'la': (r.get('la') or '').strip()}
                out['pos'][_tp(r.get('TPID'))] = v
            for r in U.strip_keys(got['cwmau'], ['Copilot Cowork']):
                t = _tp(r.get('TPID'))
                v = {'mau': int(round(U.num(r.get('mau')))), 'cuM': int(round(U.num(r.get('cu')))), 'crM': int(round(U.num(r.get('cr'))))}
                if any(v.values()):
                    out['pos'].setdefault(t, {}).update(v)
            out['collected']['position'] = True
        except (U.Throttled, U.Paused):
            raise
        except Exception as e:
            out['collected']['position'] = False; out['notes'].append('Modern Work position not read: %s' % str(e)[:240])
    else:
        out['collected']['position'] = False; out['notes'].append('Modern Work position not read: %s' % why)
    # SharePoint monthly active users (the latest the source holds)
    ds, why = _soft(c, 'aiwf')
    if ds:
        try:
            rows, _ = c.P.run_chunked(ds, q_spo, tp, 450, c.raw('mwork'), 'spo')
            for r in U.strip_keys(rows, ['Actual Usage Accounts']):
                mau = int(round(U.num(r.get('spo'))))
                if mau:
                    out['sp'][_tp(r.get('TPIDINT'))] = {'mau': mau, 'pct': round(U.num(r.get('pct')), 4)}
            out['collected']['sharepoint'] = True
        except (U.Throttled, U.Paused):
            raise
        except Exception as e:
            out['collected']['sharepoint'] = False; out['notes'].append('SharePoint usage not read: %s' % str(e)[:240])
    else:
        out['collected']['sharepoint'] = False; out['notes'].append('SharePoint usage not read: %s' % why)
    asof = sorted({v.get('d') for v in out['cw'].values() if v.get('d')})
    out['cwAsOf'] = asof[-1] if asof else ''
    c.save('mwork', out)
    return {'cowork': len(out['cw']), 'position': len(out['pos']), 'sharepoint': len(out['sp']), 'collected': out['collected'], 'notes': out['notes']}


# ---------------------------------------------------------------------------------------------- talk to your data (Power BI 360)
_TTD = [('pbi', 'Power BI MAU'), ('cp', 'Power BI Copilot MAU'), ('cwyd', 'Chat with your Data MAU'), ('m365', 'Power BI M365 Copilot MAU'),
        ('sa', 'Standalone Agent (CWYD) MAU'), ('en', 'Enabled MAU'), ('hi', 'Hindrance MAU')]


def q_ttd(ids, last):
    rng = "FILTER(ALL('Calendar'[Calendar Date]), 'Calendar'[Calendar Date] >= %s && 'Calendar'[Calendar Date] <= %s)" % (_d(last), _end(last))
    return ("EVALUATE SUMMARIZECOLUMNS('Account'[TPID], TREATAS({%s}, 'Account'[TPID]), %s, %s)"
            % (_ids(ids), rng, ', '.join('"%s", [%s] + 0' % (k, m) for k, m in _TTD)))


def step_pbicop(c):
    """Talk to your data in Power BI for the last closed month: Power BI users, Copilot in Power BI, chat with your data, the
    Power BI agent in Microsoft 365 Copilot, the users Copilot is enabled for and the users who met it switched off (Power BI 360)."""
    per = c.load('period'); last = per['last']
    ds, why = _soft(c, 'p360')
    if not ds:
        c.save('pbicop', {'collected': False, 'why': why, 'month': last})
        return {'collected': False, 'why': why}
    rows, _ = c.P.run_chunked(ds, lambda ch: q_ttd(ch, last), c.tpids(), 450, c.raw('pbicop'), 'ttd_' + last)
    out = {}
    for r in U.strip_keys(rows, ['Account']):
        v = {k: int(round(U.num(r.get(k)))) for k, _ in _TTD}
        if any(v.values()):
            out[_tp(r.get('TPID'))] = v
    c.save('pbicop', {'collected': True, 'month': last, 'rows': out})
    return {'accounts': len(out), 'withChat': sum(1 for v in out.values() if v['cwyd'] > 0), 'hindrance': sum(v['hi'] for v in out.values()),
            'chatUsers': sum(v['cwyd'] for v in out.values())}


# ---------------------------------------------------------------------------------------------- GitHub (GHCP and Dev Services Hub)
_GH = [('c', 'LCM GHCP Seats'), ('e', 'LCM GHE License Seats'), ('m', 'LCM GHE metered Seats'), ('pen', 'GHCP Penetration (%) LCM'),
       ('ws', 'GHCP Monthly Whitespace Seats LCM'), ('aic', 'LCM AIC ($)')]
_GHT = "'Dim_DevServices_telemetry'"


def q_ghseats(ids):
    return ("EVALUATE SUMMARIZECOLUMNS('Dim_Account'[TPID], TREATAS({%s}, 'Dim_Account'[TPID]), %s)"
            % (_ids(ids), ', '.join('"%s", [%s] + 0' % (k, m) for k, m in _GH)))


def q_ghusers(ids, ym):
    return ("EVALUATE CALCULATETABLE(SELECTCOLUMNS(%s, \"TPID\", %s[TPID], \"au\", %s[GHCP_Active_Users] + 0), TREATAS({%s}, %s[TPID]), %s[FiscalMonth] = %s)"
            % (_GHT, _GHT, _GHT, ', '.join('"%d"' % int(t) for t in ids), _GHT, _GHT, _d(ym)))


Q_GHLCM = "EVALUATE ROW(\"lcm\", CALCULATE(MAX('Dim_Calendar'[FiscalMonth]), 'Dim_Calendar'[IsClosed] = TRUE()))"


def step_ghub(c):
    """GitHub for the last closed month: GitHub Copilot seats, GitHub Enterprise seats (licensed and metered), GitHub Copilot
    penetration as the hub measures it (Copilot over Copilot plus whitespace seats), whitespace seats, AI credits and GitHub Copilot
    active users (GHCP and Dev Services Hub). Where Microsoft 365 Copilot, GitHub and Power BI are all at scale, the IQs come together
    in the developer workflow."""
    per = c.load('period'); last = per['last']; tp = c.tpids()
    ds, why = _soft(c, 'ghub')
    if not ds:
        c.save('ghub', {'collected': False, 'why': why, 'month': last})
        return {'collected': False, 'why': why}
    got, _ = c.P.run_jobs(ds, [c.fixed('ghlcm_' + last, Q_GHLCM, 'ghub', last), ('ghs_' + last, q_ghseats, tp, 450),
                               ('gha_' + last, lambda ch: q_ghusers(ch, last), tp, 450)], c.raw('ghub'))
    lcm = ''
    for r in U.strip_keys(got['ghlcm_' + last], []):
        lcm = str(r.get('lcm') or '')[:7]
    rows = {}
    for r in U.strip_keys(got['ghs_' + last], ['Dim_Account']):
        v = {k: U.num(r.get(k)) for k, _ in _GH}
        o = {k: int(round(v[k])) for k in ('c', 'e', 'm', 'ws', 'aic')}
        o['pen'] = round(v['pen'], 4)
        if o['c'] or o['e'] or o['m'] or o['aic']:
            rows[_tp(r.get('TPID'))] = o
    for r in U.strip_keys(got['gha_' + last], ['Dim_DevServices_telemetry']):
        au = int(round(U.num(r.get('au'))))
        if au:
            rows.setdefault(_tp(r.get('TPID')), {'c': 0, 'e': 0, 'm': 0, 'ws': 0, 'aic': 0, 'pen': 0.0})['au'] = au
    for v in rows.values():
        v.setdefault('au', 0)
    notes = [] if (not lcm or lcm == last) else ['The GitHub hub closes its months on its own calendar: its last closed month is %s, the period is %s.' % (lcm, last)]
    c.save('ghub', {'collected': True, 'month': last, 'hubMonth': lcm or last, 'rows': rows, 'notes': notes})
    return {'accounts': len(rows), 'withCopilot': sum(1 for v in rows.values() if v['c'] > 0), 'copilotSeats': sum(v['c'] for v in rows.values()),
            'enterpriseSeats': sum(v['e'] + v['m'] for v in rows.values()), 'activeUsers': sum(v['au'] for v in rows.values()), 'hubMonth': lcm, 'notes': notes}


FUNCS = {'fadopt': step_fadopt, 'mwork': step_mwork, 'pbicop': step_pbicop, 'ghub': step_ghub}
NORM = {'fadopt': 'fadopt', 'mwork': 'mwork', 'pbicop': 'pbicop', 'ghub': 'ghub'}

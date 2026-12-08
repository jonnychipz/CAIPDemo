"""Pull steps for the Microsoft IQ propensity view (the pull of the Foundry propensity view, with the IQ meters added).

Each step reads what earlier steps saved under <run>/norm and writes one file there. A finished step is skipped on a
rerun (pass force to redo it), and inside a step every finished chunk is cached under <run>/raw, so an interrupted or
throttled run picks up where it stopped. Nothing here writes outside the run folder."""
import json, os, re, time, hashlib, collections

from . import pbi_util as U
from . import period as PER
from . import team_recipe as T
from . import signals_recipe as S
from . import usage as IQU
from . import allup as AU

STEPS = ['models', 'roster', 'period', 'flags', 'acr', 'pipeline', 'cstudio', 'cat', 'attain', 'signals', 'fadopt', 'mwork', 'pbicop',
         'ghub', 'team', 'people', 'photos']
OPTIONAL = ('photos',)          # the build never waits for these
SOFT = IQU.SOFT                 # IQ usage sources: one this person cannot read is recorded as not collected, and the pull goes on

PIPE = '\u273d Pipeline'
PILLARS = '{"Foundry Models","Foundry Services","Fabric F SKU","Databricks"}'
FAMILY = {'Databricks': 'dbx', 'Fabric F SKU': 'fab', 'Foundry Models': 'fmod', 'Foundry Services': 'fsvc'}
# Usage adds GitHub Copilot (developer overlay, AI Flex Plan workload). The IQ meters are sub-pillars of Foundry Services in CAIP:
# Azure AI Search (Foundry IQ runs on it), Web IQ and Grounding with Bing (web grounding).
ACR_PILLARS = '{"Foundry Models","Foundry Services","Fabric F SKU","Databricks","GitHub Copilot"}'
ACR_FAMILY = dict(FAMILY, **{'GitHub Copilot': 'gh'})
IQ_SUBS = (('srch', 'Search'), ('wiq', 'WebIQ'), ('bing', 'Non-Azure Bing'))
ACR_KEYS = ('dbx', 'fab', 'fmod', 'fsvc', 'gh', 'srch', 'wiq', 'bing')

# The documented sources of the view. Every run checks each one live: the id is confirmed against the model's own name and
# workspace, and its schema against what the pulls need. `known` is the id seen on 13 Nov 2026: a starting point, never trusted
# on its own. AzureBlueParadox is always resolved from its report first (the MSX Insights report the page is reconciled to).
MODELS = collections.OrderedDict([
    ('abp', dict(label='AzureBlueParadox (MSX Insights PTEP)', name='AzureBlueParadox', workspace='BICOE_Prod_BICore_Azure03',
                 known='72d3b0c8-e058-4bbc-84e6-53e0c83d81bd', report='fd02bbb7-660c-4427-9e5b-594d8a102038', from_report=True)),
    ('caip', dict(label='CAIP ACR & Pipeline', name='CAIP ACR & Pipeline', workspace='Business Precision',
                  known='f71df8c0-e435-4354-b444-e4014e964b5f')),
    ('cs', dict(label='Copilot Studio E2E Pipeline', name_suffix='Copilot Studio E2E Pipeline', workspace='BizApps Reporting',
                known='796ceedb-5aaa-4c44-9848-a937580e5caa')),
    ('cat', dict(label='Copilot Studio CAT', name='Copilot Studio CAT', workspace='Power CAT Team',
                 known='8598a145-e727-4336-b4a4-716d728c500e', report='b2ef4df4-8317-45e5-a1d0-d39945d5cd54')),
    ('m365', dict(label='M365 Copilot', name='M365 Copilot', workspace='Modern Work & Security Reporting',
                  known='cb65020c-c74e-4369-8469-a8a5cda6167a', report='18981e8c-19d9-4b0f-bac2-737ec8e5dfc4')),
    ('adi', dict(label='Azure Data Insights', name='Azure Data Insights', workspace='HelixFabric-Insights',
                 known='27b59ca8-3fcf-47ee-9db3-f05f0f2b4188')),
    ('macc', dict(label='MACC Finance', name='MACC Finance', workspace='MACC Finance', known='66637e76-c8c5-4c75-9c0e-5a54afd02b99')),
    # IQ usage (soft sources, confirmed by the step that reads them; seen live on 29 Nov 2026)
    ('aifd', dict(label='AI Foundry Dashboard (MSXI 2.0 AI Foundry Adoption)', name='AI Foundry Dashboard', workspace='Business Precision',
                  known='e505f1f8-be11-4f15-88b0-6269ef8d85dd', report='e2714d32-472b-4509-84b8-c1cc73bdc215', soft=True)),
    ('p360', dict(label='Power BI 360', name='Power BI 360', workspace='Power BI', known='b4cc6c8c-94bc-4fdb-b2a1-04b38f8b9af3', soft=True)),
    ('aiwf', dict(label='MSXI AI Workforce Usage and Excellence', name='MSXI_AIWFUsageAndExcellence', workspace='BICOE_Prod_BICore_AIBS',
                  known='549a3979-0428-44e9-9b81-aa01d3de7b48', soft=True)),
    ('rw', dict(label='MSXI Remote Work GTM FY27', name='MSXI_Remote_Work_GTM_FY27', workspace='ABS LXP for Managed - Prod',
                known='eb5befdc-8c45-4a2d-97bd-1d38d66c9de5', soft=True)),
    ('ghub', dict(label='GHCP and Dev Services Hub', name='GHCP and Dev Services Hub', workspace='Business Precision',
                  known='a0239518-1109-45a3-a3eb-1872dc10ac15', report='0d5f46d6-5d27-4f78-82d6-8be082dd6c9b', soft=True)),
])

# What each pull needs from the visible schema. Tables and measures hidden from the schema listing (the PBO and target
# measures, the assignment and manager tables of AzureBlueParadox) are verified by their first query instead.
REQ = {
    'abp': {'tables': {'DimCustomer': ['TPID', 'TPAccountName', 'ATUName', 'SalesTerritory', 'FieldAccountabilityUnit',
                                       'LowerFieldAccountabilityUnit', 'FieldSegment'],
                       'DimDate': ['FiscalYear', 'FiscalMonth'],        # IsAzureClosed is hidden from the listing: the period step checks it
                       'Distinct ProductName': ['ProductName', 'SuperStrategicPillar']}, 'measures': []},
    'caip': {'tables': {'2) Account': ['TPID', 'TopParent', 'ATU', 'FieldAccountabilityUnit', 'Segment', 'Industry', 'Vertical',
                                       'Tag', 'MACCTPIDFlag', 'Fabric 300 Flag'],
                        '1) Calendar': ['Fiscal Month', 'Fiscal Year'],
                        '3) Product': ['StrategicPillar', 'SubStrategicPillar'],
                        PIPE: ['TPID', 'StrategicPillar', 'MilestoneWorkload', 'MilestoneID', 'MilestoneName', 'MilestoneStatus',
                               'MilestoneCommitment', 'MilestoneEstimatedMonth', 'OpportunityID', 'OpportunityName', 'OpportunityStatus',
                               'SalesStageShort', 'QualifiedFlag', 'MilestoneOwner', 'OpportunityOwner', 'MilestoneLink', 'OpportunityLink',
                               'EstimatedMonthlyMilestoneUsage', 'PipelineACR', 'MilestoneCreatedDate', 'MilestoneCommittedOn',
                               'OpportunityCreatedDate', 'MilestoneCreator']},
             'measures': ['ACR (Total By Closed Month)']},
    'cs': {'tables': {'Accounts': ['TPID'], 'Calendar': ['FiscalMonth'], 'Version': ['Version'], 'Product': ['ProductFamily', 'CopilotorPVA']},
           'measures': ['CCR', '# of InitiatedUnits', '# of Prepaid Messages']},
    'cat': {'tables': {'Tenants': ['TPId'],
                       'MCSUsage': ['TPId', 'Messages 28d', 'Prepaid Messages 28d', 'PayGo Messages 28d', 'PayGo Messages 365d', 'Entitlement'],
                       'Opportunities': ['TPID', 'CRM Opportunity ID', 'Opportunity Name', 'Opportunity Owner', 'Opportunity Owner Standard Title',
                                         'MSX Status', 'Opportunity Due Date', 'Opportunity Created Date', 'Sales Stage', 'PipelineValue',
                                         'Business Type', 'CRM Hyperlink'],
                       'Projects': ['TPID', 'Project Name', 'Project Manager', 'Overall Project Status', 'Current Stage', 'Engagement Level',
                                    'Go-Live Date', 'Project Type']},
            'measures': ['Agents', 'Published Agents', 'CAs', 'Published CAs', 'DAs', 'Published DAs', 'Envs', 'Tenants']},
}
_OPTIONAL_TABLES = ('-> Report Notifications', '_COPILOT_INSTRUCTIONS', 'DataRefreshTips')
for _k, _sig in (('m365', 'm365'), ('adi', 'pbi'), ('macc', 'macc')):
    _c = S.SCHEMA_CHECK[_sig]
    REQ[_k] = {'tables': {t: c for t, c in _c['tables'].items() if t not in _OPTIONAL_TABLES}, 'measures': list(_c['measures'])}
REQ.update(IQU.REQ)


class Stop(Exception):
    """A step cannot go on and the reason is for the person running it (bad scope, schema change, no access)."""


class Ctx(object):
    def __init__(self, tools, log, run, args):
        self.tools, self.log, self.run, self.args = tools, log, run, args or {}
        self.P = U.PBI(tools, log, server=self.args.get('pbi_server'))
        ps = self.args.get('people_server')
        self.people_servers = ([ps] if ps else []) + [x for x in U.PEOPLE_SERVERS if x != ps]
        self.dir_error = ''
        self._models = {}
        for d in ('norm', 'raw'):
            os.makedirs(os.path.join(run, d), exist_ok=True)

    def path(self, name):
        return os.path.join(self.run, 'norm', name + '.json')

    def has(self, name):
        try:
            json.load(open(self.path(name), encoding='utf-8'))
            return True
        except Exception:
            return False

    def load(self, name):
        return json.load(open(self.path(name), encoding='utf-8'))

    def save(self, name, obj):
        # written in place: this workspace does not always allow a rename over an existing file
        open(self.path(name), 'w', encoding='utf-8').write(json.dumps(obj, ensure_ascii=False))

    def raw(self, sub):
        d = os.path.join(self.run, 'raw', sub)
        os.makedirs(d, exist_ok=True)
        return d

    def model(self, key):
        """One source, confirmed live: its id checked against the model's own name and workspace, and the visible schema
        against what the pulls need. Kept under <run>/raw/models, so each source is confirmed once per run folder."""
        if key in self._models:
            return self._models[key]
        f, r = os.path.join(self.raw('models'), key + '.json'), None
        if os.path.exists(f) and 'models' not in (self.args.get('force') or ()):
            try:
                r = json.load(open(f, encoding='utf-8'))
                if [x for x in (r.get('missing') or []) if x != 'schema answer unreadable']:
                    r = None        # an earlier call found gaps: check the source again
            except Exception:
                r = None
        if r is None:
            m = MODELS[key]
            r = _resolve_model(self, key, m)
            if getattr(self.P, 'note', ''):         # the local runner says what it could and could not check
                r['resolved'] = '%s (%s)' % (r['resolved'], self.P.note)
            r.update({'label': m['label'], 'checkedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
            if not [x for x in (r.get('missing') or []) if x != 'schema answer unreadable']:
                open(f, 'w', encoding='utf-8').write(json.dumps(r))      # kept only when the source has everything the pulls need
            self.log('source %s -> %s in %s (%s); schema gaps: %s', key, r['name'], r['workspace'], r['resolved'], r['missing'] or 'none')
        gaps = [x for x in (r.get('missing') or []) if x != 'schema answer unreadable']
        if gaps and not self.args.get('ignore_schema'):
            raise Stop('The schema of the Power BI semantic model "%s" (workspace "%s") changed. Missing: %s. Nothing was pulled from it. '
                       'Fix the recipe, or rerun with ignore_schema to try anyway.' % (r['name'], r['workspace'], '; '.join(gaps)[:700]))
        self._models[key] = r
        return r

    def ds(self, key):
        return self.model(key)['id']

    def tpids(self):
        return [a['tpid'] for a in self.load('roster')['accounts']]

    def fixed(self, tag, query, sub, label='all'):
        """A job for run_jobs made of one query that does not depend on a list of ids (kept under <run>/raw/<sub>)."""
        return (tag, lambda _ids: query, [label], 1, self.raw(sub))


def _dax_date(ym):
    return 'DATE(%d,%d,1)' % (int(ym[:4]), int(ym[5:7]))


def _ids(tpids):
    return ', '.join(str(int(t)) for t in tpids)


def _tp(v):
    return str(v).strip().lstrip("'").split('.')[0]


def _h(ids):
    """Short fingerprint of an id list, for the cache name of a query that covers the whole list."""
    return '%d-%s' % (len(ids), U.fingerprint(ids))


def _closure_job(c):
    """The calendar query behind the last closed month. It travels with the first roster call and is kept on disk,
    so the period step finds it there instead of asking again."""
    t = time.gmtime()
    fy_now = (t.tm_year + 1 if t.tm_mon >= 7 else t.tm_year) % 100
    fys = ', '.join('"FY%02d"' % y for y in (fy_now - 1, fy_now))
    q = ("EVALUATE SUMMARIZECOLUMNS('DimDate'[FiscalYear], 'DimDate'[FiscalMonth], 'DimDate'[IsAzureClosed], "
         "TREATAS({%s}, 'DimDate'[FiscalYear]), \"n\", COUNTROWS('DimDate'))" % fys)
    return c.fixed('closure', q, 'period', 'FY%02d' % fy_now)


# ---------------------------------------------------------------------------------------------- models
def _name_ok(m, name, ws):
    if not name:
        return False
    good = (name == m['name']) if m.get('name') else name.endswith(m['name_suffix'])
    return good and (not ws or ws == m['workspace'])


def _resolve_model(c, key, m):
    """-> {'id', 'name', 'workspace', 'resolved', 'missing'} for one source, checked live."""
    tries, notes = [], []
    if m.get('from_report'):
        try:
            mid, nm, ws = c.P.report_model(m['report'])
            tries.append((mid, 'from its report'))
        except U.Paused:
            raise
        except Exception as e:
            notes.append('report lookup failed: %s' % str(e)[:140])
    tries.append((m['known'], 'last known id, confirmed against the model'))
    for mid, how in tries:
        try:
            name, ws, miss = c.P.identify(mid, REQ[key]['tables'], REQ[key]['measures'])
        except U.Paused:
            raise
        except Exception as e:
            notes.append('%s: %s' % (how, str(e)[:140]))
            continue
        if _name_ok(m, name, ws):
            return {'id': mid, 'name': name, 'workspace': ws, 'resolved': how, 'missing': miss, 'notes': notes}
        notes.append('%s points to "%s" in "%s"' % (how, name, ws))
    # slow path: find it by name and workspace, directly or through its report
    mid = None
    try:
        mid, _, _ = c.P.discover(m.get('name') or m['name_suffix'], name=m.get('name'), workspace=m['workspace'], name_suffix=m.get('name_suffix'))
        how = 'found by name and workspace'
    except U.Paused:
        raise
    except Exception as e:
        notes.append(str(e)[:200])
        if m.get('report'):
            try:
                mid, _, _ = c.P.report_model(m['report']); how = 'from its report'
            except U.Paused:
                raise
            except Exception as e2:
                notes.append('report lookup failed: %s' % str(e2)[:140])
    if mid:
        name, ws, miss = c.P.identify(mid, REQ[key]['tables'], REQ[key]['measures'])
        if _name_ok(m, name, ws):
            return {'id': mid, 'name': name, 'workspace': ws, 'resolved': how, 'missing': miss, 'notes': notes}
        notes.append('%s points to "%s" in "%s"' % (how, name, ws))
    raise Stop('Could not confirm the Power BI semantic model "%s" in workspace "%s". %s'
               % (m.get('name') or ('*' + m['name_suffix']), m['workspace'], ' | '.join(notes)[:600]))


def step_models(c):
    """Confirm every semantic model live and check the parts of its schema the pulls rely on, before anything is pulled.
    One model per call, kept as it goes. (A run limited with `only` confirms just the sources its steps read.)
    The IQ usage sources are soft: one that cannot be confirmed is recorded here and its step notes it as not collected."""
    out = collections.OrderedDict()
    for key, m in MODELS.items():
        if key in ('macc', 'rw') and c.args.get('kind') == 'allup':
            continue                    # the all-up page reads no MACC and no Modern Work position
        if not m.get('soft'):
            out[key] = c.model(key)
            continue
        try:
            out[key] = c.model(key)
        except (U.Throttled, U.Paused):
            raise
        except Exception as e:
            out[key] = {'id': None, 'name': m.get('name'), 'workspace': m['workspace'], 'resolved': 'not confirmed', 'missing': [str(e)[:300]],
                        'label': m['label'], 'soft': True}
    c.save('models', out)
    return {k: {'name': v['name'], 'resolved': v['resolved'], 'gaps': v['missing'] or 'none'} for k, v in out.items()}


# ---------------------------------------------------------------------------------------------- roster
def _people(c, aliases):
    """Directory profiles for aliases -> {ALIAS: {name, title, upn, mail}} (unknown aliases are simply absent)."""
    out, als = {}, sorted({T.alias_of(a) for a in aliases if a})
    for i in range(0, len(als), 40):
        ups = T.upns(als[i:i + 40])
        try:
            r = c.P._call(U.pick(c.tools, c.people_servers, 'GetMultipleUsersDetails'), user_ids=ups)
            p = r.payload
            vals = p.get('value') if hasattr(p, 'get') else None
            if vals is None:
                txt = U.text_of(r); j = txt.find('{')
                vals = (json.JSONDecoder().raw_decode(txt[j:])[0].get('value') if j >= 0 else None) or []
            out.update(T.parse_people(vals))
        except U.Paused:
            raise
        except Exception as e:
            c.log('directory lookup failed for %d people: %s', len(ups), str(e)[:200])
            c.dir_error = str(e)[:300]
        time.sleep(1)
    return out


def step_roster(c):
    """Scope -> the list of accounts. kind = ou | manager | specialist."""
    a = c.args
    kind, value = (a.get('kind') or '').lower(), (a.get('scope') or '').strip()
    if kind not in ('ou', 'manager', 'specialist') or not value:
        raise Stop('Say what to cover: kind = ou, manager or specialist, and scope = the OU name or the person\'s alias.')
    abp = c.ds('abp')
    pre = [] if a.get('last_closed') else [_closure_job(c)]      # the calendar query rides along with the first call
    scope = {'kind': kind, 'input': value}
    ou_tot = {}
    if kind == 'ou':
        got, _ = c.P.run_jobs(abp, [c.fixed('ou_list', T.Q_OU_LIST(), 'roster')] + pre, c.raw('roster'))
        ou_list = T.parse_ou_list(U.strip_keys(got['ou_list'], ['DimCustomer']))
        ou_tot = T.ou_totals(ou_list)
        hit = T.match_ou(value, ou_list)
        if 'candidates' in hit:
            raise Stop('No single OU matches "%s". The OUs you can see are: %s' % (value, ', '.join('%s (%d)' % (k, v) for k, v in ou_tot.items())))
        rows, after, n = [], None, 0
        while True:
            tag = 'ou_page%d' % n
            got, _ = c.P.run_jobs(abp, [c.fixed(tag, T.Q_ROSTER_OU(hit['value'], hit['level'], after_tpid=after), 'roster', hit['value'])], c.raw('roster'))
            page = got[tag]
            rows.extend(page)
            if len(page) < U.MAX_ROWS:
                break
            after = T.parse_roster(page)[-1]['tpid']; n += 1
        accounts = T.parse_roster(rows)
        scope.update({'value': hit['value'], 'level': hit['level'], 'label': hit['value'], 'long': hit['value'],
                      'all': 'All %s roster accounts' % hit['value'], 'allUp': '%s all-up' % hit['value'], 'file': hit['value']})
    else:
        alias = T.alias_of(value).lower()
        who = _people(c, [alias]).get(alias.upper())
        if not who:
            if c.dir_error:
                raise Stop('The directory lookup did not work, so "%s" could not be checked: %s' % (value, c.dir_error))
            raise Stop('"%s" was not found in the directory. Pass the person\'s alias (the part of their sign-in name before @).' % value)
        reports = []
        if kind == 'manager':
            depth, seen = int(a.get('depth') or 1), set()
            for lvl in range(1, depth + 1):
                tag = 'reports_L%d' % lvl
                got, _ = c.P.run_jobs(abp, [c.fixed(tag, T.Q_REPORTS([alias], levels=(lvl,)), 'roster', alias)] + (pre if lvl == 1 else []), c.raw('roster'))
                new = [x for x in T.parse_reports(got[tag]).get(alias, []) if x not in seen]
                if not new:
                    break
                seen.update(new); reports.extend(new)
        people = [alias] + reports
        got, _ = c.P.run_jobs(abp, [('alias', lambda ch: T.Q_ROSTER_ALIAS(ch), people, 25, c.raw('roster_alias'))] + (pre if kind == 'specialist' else []), c.raw('roster'))
        ar = T.parse_roster_alias(got['alias'])
        res = T.resolve_manager_scope(alias, reports, ar) if kind == 'manager' else T.resolve_seller_scope(alias, ar)
        if not res['tpids']:
            raise Stop('%s (%s) is on no account team in the source, %s.' % (who['name'], alias, 'and neither are their reports' if kind == 'manager' else 'so there is nothing to show'))
        rows2, _ = c.P.run_chunked(abp, lambda ch: T.Q_ROSTER_TPIDS(ch), res['tpids'], 400, c.raw('roster_tpids'), 'tp')
        accounts = T.parse_roster(rows2)
        nm, ap = who['name'], '\u2019s'
        if kind == 'manager':
            scope.update({'label': nm + ap + ' team', 'long': nm + ap + ' team' + (' \u00b7 ' + who['title'] if who.get('title') else ''),
                          'all': 'All accounts in ' + nm + ap + ' team', 'allUp': nm + ap + ' team all-up', 'file': nm + ' team',
                          'reports': reports, 'own': len(res.get('own', [])), 'viaReports': len(res.get('via_reports', []))})
        else:
            scope.update({'label': nm + ap + ' accounts', 'long': nm + ap + ' accounts' + (' \u00b7 ' + who['title'] if who.get('title') else ''),
                          'all': 'All of ' + nm + ap + ' accounts', 'allUp': nm + ap + ' accounts all-up', 'file': nm + ' accounts',
                          'roles': res.get('roles', {})})
        scope.update({'alias': alias, 'person': {'name': nm, 'title': who.get('title', '')}})
    if not accounts:
        raise Stop('The scope resolved to no accounts.')
    lim = int(a.get('max_accounts') or 800)
    if len(accounts) > lim:
        raise Stop('%d accounts is more than this view is built for (limit %d). Narrow the scope to a manager or a specialist, or raise max_accounts.' % (len(accounts), lim))
    c.save('roster', {'scope': scope, 'accounts': accounts, 'ouList': ou_tot})
    return {'scope': scope['label'], 'accounts': len(accounts), 'ous': dict(collections.Counter(x['ou'] for x in accounts)),
            'territories': len({x['atu'] for x in accounts})}


# ---------------------------------------------------------------------------------------------- period
def step_period(c):
    """The last closed month, from the native Azure closure flag of AzureBlueParadox."""
    if c.args.get('last_closed'):
        p = PER.make(c.args['last_closed']); p['source'] = 'set by the person running it'
        c.save('period', p)
        return {'last': p['last'], 'fy': p['fy'], 'source': p['source']}
    try:
        got, _ = c.P.run_jobs(c.ds('abp'), [_closure_job(c)], c.raw('period'))
    except (U.Throttled, U.Paused):
        raise
    except Exception as e:
        raise Stop('The closure flag of the AzureBlueParadox calendar could not be read: %s' % str(e)[:300])
    rows = U.strip_keys(got['closure'], ['DimDate'])
    closed = sorted({U.ym(r.get('FiscalMonth')) for r in rows if str(r.get('IsAzureClosed')).strip().upper() == 'Y' and U.ym(r.get('FiscalMonth'))})
    allm = sorted({U.ym(r.get('FiscalMonth')) for r in rows if U.ym(r.get('FiscalMonth'))})
    if not closed:
        raise Stop('Could not read the closed months from the source calendar (%d rows).' % len(rows))
    p = PER.make(closed[-1])
    p['source'] = 'AzureBlueParadox calendar, native Azure closure'
    p['closedSeen'] = closed[-6:]; p['calendarTo'] = allm[-1] if allm else ''
    c.save('period', p)
    return {'last': p['last'], 'fy': p['fy'], 'open': p['open'], 'monthsLeft': len(p['fwdMonths'])}


# ---------------------------------------------------------------------------------------------- flags (CAIP account attributes)
def step_flags(c):
    rows, _ = c.P.run_chunked(c.ds('caip'), lambda ch: T.Q_FLAGS(ch), c.tpids(), 400, c.raw('flags'), 'flags')
    fl = T.parse_flags(rows)
    c.save('flags', fl)
    return {'accounts': len(fl), 'notInCaip': len(set(c.tpids()) - set(fl))}


# ---------------------------------------------------------------------------------------------- usage by product family
def step_acr(c):
    """ACR for Databricks, Fabric, Foundry Models, Foundry Tools and GitHub Copilot over the 13 month window, with the IQ meters
    inside Foundry Services: Azure AI Search, Web IQ and Grounding with Bing.
    Foundry Tools = the Foundry Services pillar without Azure Machine Learning (as the Foundry propensity view, regression-tested
    there against the US OGE page). The IQ meters stay inside Foundry Tools; the build subtracts them for the builders signal."""
    per = c.load('period'); m0, m1 = per['months'][0], per['months'][-1]
    sub = lambda k, s: "\"%s\", CALCULATE([ACR (Total By Closed Month)], '3) Product'[SubStrategicPillar] = \"%s\")" % (k, s)

    def q(ids):
        return ("EVALUATE SUMMARIZECOLUMNS('2) Account'[TPID], '1) Calendar'[Fiscal Month], '3) Product'[StrategicPillar], "
                "TREATAS({%s}, '2) Account'[TPID]), TREATAS(%s, '3) Product'[StrategicPillar]), "
                "FILTER(ALL('1) Calendar'[Fiscal Month]), '1) Calendar'[Fiscal Month] >= %s && '1) Calendar'[Fiscal Month] <= %s), "
                "\"acr\", [ACR (Total By Closed Month)], %s, %s)"
                % (_ids(ids), ACR_PILLARS, _dax_date(m0), _dax_date(m1), sub('aml', 'Azure Machine Learning'), ', '.join(sub(k, s) for k, s in IQ_SUBS)))
    rows, capped = c.P.run_chunked(c.ds('caip'), q, c.tpids(), 12, c.raw('acr'), 'acriq_' + m1, per_call=4)
    idx = {m: i for i, m in enumerate(per['months'])}
    out = {}
    for r in U.strip_keys(rows, ['2) Account', '1) Calendar', '3) Product']):
        f, m = ACR_FAMILY.get(r.get('StrategicPillar')), U.ym(r.get('Fiscal Month'))
        if not f or m not in idx:
            continue
        a = out.setdefault(_tp(r.get('TPID')), {k: [0.0] * 13 for k in ACR_KEYS})
        v = U.num(r.get('acr')) - (U.num(r.get('aml')) if f == 'fsvc' else 0.0)
        a[f][idx[m]] = round(a[f][idx[m]] + v, 2)
        if f == 'fsvc':
            for k, _ in IQ_SUBS:
                a[k][idx[m]] = round(a[k][idx[m]] + U.num(r.get(k)), 2)
    c.save('acr', out)
    return {'accountsWithUsage': len(out), 'rows': len(rows), 'capped': capped,
            'total12m': {k: round(sum(sum(a[k][1:]) for a in out.values())) for k in ACR_KEYS},
            'accountsWithIq': {k: sum(1 for a in out.values() if sum(a[k][1:]) > 0) for k, _ in IQ_SUBS}}


# ---------------------------------------------------------------------------------------------- milestone pipeline
_MS_COLS = ['TPID', 'StrategicPillar', 'MilestoneWorkload', 'MilestoneID', 'MilestoneName', 'MilestoneStatus', 'MilestoneCommitment',
            'MilestoneEstimatedMonth', 'OpportunityID', 'OpportunityName', 'OpportunityStatus', 'SalesStageShort', 'QualifiedFlag',
            'MilestoneOwner', 'OpportunityOwner', 'MilestoneLink', 'OpportunityLink',
            'MilestoneCreatedDate', 'MilestoneCommittedOn', 'OpportunityCreatedDate', 'MilestoneCreator']


def ms_norm(rows):
    """Raw milestone rows -> one record per milestone (the shape the build reads)."""
    out, seen = [], set()
    for r in U.strip_keys(rows, [PIPE]):
        mid = r.get('MilestoneID')
        if not mid or mid in seen:
            continue
        seen.add(mid)
        out.append({'tp': _tp(r.get('TPID')), 'id': mid, 'n': (r.get('MilestoneName') or '').strip(), 'sp': r.get('StrategicPillar'),
                    'w': r.get('MilestoneWorkload'), 'st': r.get('MilestoneStatus') or '', 'c': r.get('MilestoneCommitment'),
                    'e': U.ym(r.get('MilestoneEstimatedMonth')), 'o': r.get('OpportunityID') or '', 'on': (r.get('OpportunityName') or '').strip(),
                    'os': r.get('OpportunityStatus') or '', 'ss': r.get('SalesStageShort'), 'q': r.get('QualifiedFlag'),
                    'ow': (r.get('MilestoneOwner') or '').lower(), 'oo': (r.get('OpportunityOwner') or '').lower(),
                    'ml': r.get('MilestoneLink') or '', 'ol': r.get('OpportunityLink') or '',
                    'u': round(U.num(r.get('u'))), 'fy': round(U.num(r.get('fy'))), 'fw': round(U.num(r.get('fwd'))), 'al': round(U.num(r.get('allp'))),
                    'cd': U.day(r.get('MilestoneCreatedDate')), 'co': U.day(r.get('MilestoneCommittedOn')), 'od': U.day(r.get('OpportunityCreatedDate')),
                    'cb': (r.get('MilestoneCreator') or '').lower()})
    return out


def step_pipeline(c):
    """Foundry, Fabric and Databricks milestones with their value in the fiscal year and the dates they were created."""
    per = c.load('period'); fy, op = per['fy'], per['open']
    cols = ', '.join("'%s'[%s]" % (PIPE, x) for x in _MS_COLS)

    def q(ids):
        return ("DEFINE\nVAR _t = TREATAS({%s}, '2) Account'[TPID])\nVAR _p = TREATAS(%s, '%s'[StrategicPillar])\n"
                "EVALUATE\nSUMMARIZECOLUMNS(%s, _t, _p,\n"
                " \"u\", MAX('%s'[EstimatedMonthlyMilestoneUsage]),\n"
                " \"fy\", CALCULATE(SUM('%s'[PipelineACR]), '1) Calendar'[Fiscal Year] = \"%s\"),\n"
                " \"fwd\", CALCULATE(SUM('%s'[PipelineACR]), '1) Calendar'[Fiscal Year] = \"%s\", '1) Calendar'[Fiscal Month] >= %s),\n"
                " \"allp\", SUM('%s'[PipelineACR]),\n \"nrows\", COUNTROWS('%s'))"
                % (_ids(ids), PILLARS, PIPE, cols, PIPE, PIPE, fy, PIPE, fy, _dax_date(op), PIPE, PIPE))
    q_asof = "EVALUATE ROW(\"created\", MAX('%s'[MilestoneCreatedDate]), \"committed\", MAX('%s'[MilestoneCommittedOn]))" % (PIPE, PIPE)
    tag = 'ms_%s_%s' % (fy, op)
    got, cap = c.P.run_jobs(c.ds('caip'), [(tag, q, c.tpids(), 20), c.fixed('asof', q_asof, 'pipeline')], c.raw('pipeline'))
    rows, capped, asof = got[tag], cap[tag], ''
    if got['asof']:
        ds_ = sorted(x for x in (U.day(v) for v in got['asof'][0].values()) if x)
        asof = ds_[-1] if ds_ else ''
    out = ms_norm(rows)
    if not asof:
        ds_ = sorted(x for m in out for x in (m['cd'], m['co']) if x)
        asof = ds_[-1] if ds_ else time.strftime('%Y-%m-%d', time.gmtime())
    c.save('pipeline', {'asOf': asof, 'rows': out, 'capped': capped})
    by = collections.Counter(FAMILY.get(m['sp'], 'oth')[:3] for m in out)
    return {'milestones': len(out), 'accounts': len({m['tp'] for m in out}), 'byFamily': dict(by), 'negative': sum(1 for m in out if m['u'] < 0 or m['fy'] < 0),
            'asOf': asof, 'capped': capped}


# ---------------------------------------------------------------------------------------------- Copilot Studio ACR and credit packs
def step_cstudio(c):
    """Copilot Studio ACR by month, paid Copilot Studio units (credit packs) and prepaid credits consumed."""
    per = c.load('period'); cs = c.ds('cs'); tp = c.tpids()
    m0, last, op, pk0 = per['months'][0], per['last'], per['open'], per['packMonths'][0]
    rng = lambda a, b: ("FILTER(ALL('Calendar'[FiscalMonth]), 'Calendar'[FiscalMonth] >= %s && 'Calendar'[FiscalMonth] <= %s)" % (_dax_date(a), _dax_date(b)))
    acc = lambda ids: "TREATAS({%s}, 'Accounts'[TPID])" % _ids(ids)
    q_ccr = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('Accounts'[TPID], 'Calendar'[FiscalMonth], %s, TREATAS({\"Daily\"}, 'Version'[Version]), %s, \"ccr\", [CCR])"
                         % (acc(ids), rng(m0, op)))
    q_pack = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('Accounts'[TPID], 'Calendar'[FiscalMonth], 'Product'[ProductFamily], %s, TREATAS({1}, 'Product'[CopilotorPVA]), "
                          "TREATAS({\"Daily\"}, 'Version'[Version]), %s, \"packs\", [# of InitiatedUnits])" % (acc(ids), rng(pk0, op)))
    q_msg = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('Accounts'[TPID], 'Calendar'[FiscalMonth], %s, %s, \"msgs\", [# of Prepaid Messages])" % (acc(ids), rng(last, last)))
    tabs = ['Accounts', 'Calendar', 'Product']
    out = {'ccr': {}, 'packs': {}, 'msgs': {}}
    got, _ = c.P.run_jobs(cs, [('%s_%s' % (key, last), q, tp, ch) for key, q, ch in (('ccr', q_ccr, 60), ('packs', q_pack, 40), ('msgs', q_msg, 400))], c.raw('cs'))
    for key in ('ccr', 'packs', 'msgs'):
        for r in U.strip_keys(got['%s_%s' % (key, last)], tabs):
            m = U.ym(r.get('FiscalMonth'))
            if not m:
                continue
            d = out[key].setdefault(_tp(r.get('TPID')), {})
            d[m] = round(d.get(m, 0.0) + U.num(r.get(key)), 2)
    c.save('cs', out)
    return {'accountsWithAcr': len(out['ccr']), 'accountsWithPacks': len(out['packs']), 'accountsWithCredits': len(out['msgs'])}


# ---------------------------------------------------------------------------------------------- Copilot Studio CAT
def step_cat(c):
    """Agent inventory, messages, Copilot Studio opportunities and CAT engagements."""
    per = c.load('period'); cat = c.ds('cat'); tp = c.tpids()
    y, mth = int(per['csSince'][:4]), int(per['csSince'][5:7])
    state = {'text': False}
    lst = lambda ids: (', '.join('"%s"' % int(t) for t in ids) if state['text'] else _ids(ids))
    q_ag = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('Tenants'[TPId], TREATAS({%s}, 'Tenants'[TPId]), \"agents\", [Agents], \"pub\", [Published Agents], "
                        "\"cas\", [CAs], \"pcas\", [Published CAs], \"das\", [DAs], \"pdas\", [Published DAs], \"envs\", [Envs], \"tenants\", [Tenants]) "
                        "ORDER BY 'Tenants'[TPId]" % lst(ids))
    q_us = lambda ids: ("EVALUATE SUMMARIZECOLUMNS('MCSUsage'[TPId], TREATAS({%s}, 'MCSUsage'[TPId]), \"m28\", SUM('MCSUsage'[Messages 28d]), "
                        "\"pm28\", SUM('MCSUsage'[Prepaid Messages 28d]), \"gm28\", SUM('MCSUsage'[PayGo Messages 28d]), "
                        "\"gm365\", SUM('MCSUsage'[PayGo Messages 365d]), \"ent\", SUM('MCSUsage'[Entitlement])) ORDER BY 'MCSUsage'[TPId]" % lst(ids))
    q_op = lambda ids: ("EVALUATE CALCULATETABLE(SELECTCOLUMNS('Opportunities', \"tpid\", 'Opportunities'[TPID], \"id\", 'Opportunities'[CRM Opportunity ID], "
                        "\"n\", 'Opportunities'[Opportunity Name], \"ow\", 'Opportunities'[Opportunity Owner], \"ot\", 'Opportunities'[Opportunity Owner Standard Title], "
                        "\"st\", 'Opportunities'[MSX Status], \"due\", 'Opportunities'[Opportunity Due Date], \"cr\", 'Opportunities'[Opportunity Created Date], "
                        "\"ss\", 'Opportunities'[Sales Stage], \"pv\", 'Opportunities'[PipelineValue], \"bt\", 'Opportunities'[Business Type], "
                        "\"url\", 'Opportunities'[CRM Hyperlink]), TREATAS({%s}, 'Opportunities'[TPID]), 'Opportunities'[Opportunity Created Date] >= DATE(%d,%d,1)) "
                        "ORDER BY [tpid], [pv] DESC" % (_ids(ids), y, mth))
    q_pr = lambda ids: ("EVALUATE CALCULATETABLE(SELECTCOLUMNS('Projects', \"tpid\", 'Projects'[TPID], \"n\", 'Projects'[Project Name], \"pm\", 'Projects'[Project Manager], "
                        "\"st\", 'Projects'[Overall Project Status], \"stage\", 'Projects'[Current Stage], \"lvl\", 'Projects'[Engagement Level], "
                        "\"golive\", 'Projects'[Go-Live Date], \"type\", 'Projects'[Project Type]), TREATAS({%s}, 'Projects'[TPID])) ORDER BY [tpid]" % _ids(ids))
    got, _ = c.P.run_jobs(cat, [('ag', q_ag, tp, 300), ('us', q_us, tp, 300), ('op_%d' % y, q_op, tp, 120), ('pr', q_pr, tp, 300)], c.raw('cat'))
    ag, us, op, pr = got['ag'], got['us'], got['op_%d' % y], got['pr']
    if not ag and not us:           # nothing found: the tenant tables may key the account as text, so ask once that way
        state['text'] = True
        try:
            got2, _ = c.P.run_jobs(cat, [('agT', q_ag, tp, 300), ('usT', q_us, tp, 300)], c.raw('cat'))
            ag, us = got2['agT'], got2['usT']
        except (U.Throttled, U.Paused):
            raise
        except Exception as e:      # a type error here means the key is a number after all: no agents or messages for this scope
            c.log('no Copilot Studio agents or messages for these accounts (text key not accepted: %s)', str(e)[:120])
    k = lambda r, x: int(round(U.num(r.get(x))))
    # The model renamed TPId to TPID after 13 Nov 2026. DAX ignores the case of names, the result columns do not: match either.
    ci = lambda rows, tab: [{('TPId' if str(kk).lower() == 'tpid' else kk): v for kk, v in r.items()} for r in U.strip_keys(rows, [tab])]
    agents = {_tp(r.get('TPId')): {x: k(r, x) for x in ('agents', 'pub', 'cas', 'pcas', 'das', 'pdas', 'envs', 'tenants')} for r in ci(ag, 'Tenants')}
    usage = {_tp(r.get('TPId')): {x: k(r, x) for x in ('m28', 'pm28', 'gm28', 'gm365', 'ent')} for r in ci(us, 'MCSUsage')}
    opps = [{'tpid': _tp(r.get('tpid')), 'id': r.get('id'), 'n': (r.get('n') or '').strip(), 'ow': (r.get('ow') or '').strip().lower(), 'ot': r.get('ot') or '',
             'st': r.get('st') or '', 'due': r.get('due') or '', 'cr': U.day(r.get('cr')) or (r.get('cr') or ''), 'ss': r.get('ss') or '',
             'pv': round(U.num(r.get('pv'))), 'bt': r.get('bt') or '', 'url': r.get('url') or ''} for r in U.strip_keys(op)]
    projects = [{'tpid': _tp(r.get('tpid')), 'n': r.get('n'), 'pm': r.get('pm'), 'st': r.get('st'), 'stage': r.get('stage'), 'lvl': r.get('lvl'),
                 'go': r.get('golive')} for r in U.strip_keys(pr)]
    c.save('cat', {'agents': agents, 'usage': usage, 'opps': opps, 'projects': projects, 'since': per['csSince']})
    return {'accountsWithAgents': len(agents), 'accountsWithMessages': len(usage), 'opportunities': len(opps), 'engagements': len(projects)}


# ---------------------------------------------------------------------------------------------- attainment and PBO
ATT_FULL = [('Tgt', '[$ ACR Target]'), ('TgtCl', None), ('ACR', '[$ ACR]'), ('PBO', '[$ PBO]'), ('Base', '[$ Projected Baseline]'),
            ('QP', '[$ Qualified Pipe]'), ('CP', '[$ Committed Pipe Excl Blocked]'), ('UPx', '[$ Uncommitted Pipe Excl Blocked]'),
            ('BCP', '[$ Blocked Committed Pipe]'), ('BUP', '[$ Blocked Uncommitted Pipe]'), ('TotP', '[$ Total Pipe]')]


def step_attain(c):
    """Fiscal year attainment and pipeline based outlook: native measures, Total Azure unfiltered."""
    per = c.load('period'); abp = c.ds('abp'); tp = c.tpids(); fy = per['fy']
    FY = "TREATAS({\"%s\"}, 'DimDate'[FiscalYear])" % fy
    CL = "TREATAS({\"Y\"}, 'DimDate'[IsAzureClosed])"
    PIL3 = "TREATAS({\"AI\", \"Analytics\", \"Developer\"}, 'Distinct ProductName'[SuperStrategicPillar])"
    AI = "TREATAS({\"AI\"}, 'Distinct ProductName'[SuperStrategicPillar])"
    TPF = lambda ids: "TREATAS({%s}, 'DimCustomer'[TPID])" % _ids(ids)
    m = lambda n, e: '"%s", %s' % (n, e)
    FULL = [m(n, e if e else "CALCULATE([$ ACR Target], " + CL + ")") for n, e in ATT_FULL]
    MON = [m('ACR', '[$ ACR]'), m('Tgt', '[$ ACR Target]'), m('PBO', '[$ PBO]')]
    sc = lambda groups, filters, measures, order: ("EVALUATE SUMMARIZECOLUMNS(" + ", ".join(groups + filters + measures) + ")" + (" ORDER BY " + order if order else ""))
    T_, P_, D_ = "'DimCustomer'[TPID]", "'Distinct ProductName'", "'DimDate'"
    specs = [
        ('acct_fy', lambda ch: sc([T_, "'DimCustomer'[TPAccountName]"], [TPF(ch), FY], FULL, T_), 150),
        ('acct_pillar', lambda ch: sc([T_, P_ + "[SuperStrategicPillar]"], [TPF(ch), FY, PIL3], FULL, T_), 100),
        ('acct_ai_prod', lambda ch: sc([T_, P_ + "[ProductName]"], [TPF(ch), FY, AI], FULL, T_), 40),
        ('acct_month', lambda ch: sc([T_, D_ + "[FiscalMonth]", D_ + "[IsAzureClosed]"], [TPF(ch), FY], MON, T_), 60),
    ]
    tabs = ['DimCustomer', 'DimDate', 'Distinct ProductName']
    lab = '%s_%s' % (fy, _h(tp))
    tot_q = [('tot_pillar', sc([P_ + "[SuperStrategicPillar]"], [TPF(tp), FY], FULL, None)),
             ('tot_ai_prod', sc([P_ + "[ProductName]"], [TPF(tp), FY, AI], FULL, None)),
             ('tot_month', sc([D_ + "[FiscalMonth]", D_ + "[IsAzureClosed]"], [TPF(tp), FY],
                              MON + [m('Base', '[$ Projected Baseline]'), m('CP', '[$ Committed Pipe Excl Blocked]'), m('UPx', '[$ Uncommitted Pipe Excl Blocked]')], None)),
             ('tot', sc([], [TPF(tp), FY], FULL + [m('n', '[# Accounts]')], None))]
    jobs = [('%s_%s' % (name, fy), q, tp, ch) for name, q, ch in specs] + [c.fixed(name, q, 'att', lab) for name, q in tot_q]
    try:
        got, _ = c.P.run_jobs(abp, jobs, c.raw('att'))
    except (U.Throttled, U.Paused):
        raise
    except Exception as e:
        if re.search(r'cannot find|not found|does not exist|could not be resolved', str(e), re.I):
            raise Stop('An attainment measure or column is no longer in AzureBlueParadox: %s' % str(e)[:400])
        raise
    out = {name: U.strip_keys(got['%s_%s' % (name, fy)], tabs) for name, _, _ in specs}
    for name, _ in tot_q:
        out[name] = U.strip_keys(got[name], tabs)
    out['fy'] = fy
    c.save('att', out)
    tt = out['tot'][0] if out['tot'] else {}
    return {'accountsWithTarget': sum(1 for r in out['acct_fy'] if U.num(r.get('Tgt')) > 0), 'accounts': len(out['acct_fy']),
            'target': round(U.num(tt.get('Tgt'))), 'pbo': round(U.num(tt.get('PBO'))), 'acr': round(U.num(tt.get('ACR')))}


# ---------------------------------------------------------------------------------------------- Copilot seats, Power BI users, MACC
def step_signals(c):
    tp = c.tpids(); ch = S.SUGGESTED_CHUNK; d = c.raw('sig')
    m365 = c.ds('m365')
    jm = ('m365', lambda x: S.Q_M365(x), tp, ch)
    try:
        got, _ = c.P.run_jobs(m365, [jm, c.fixed('m365_asof', S.Q_M365_ASOF(), 'sig')], d)
    except (U.Throttled, U.Paused):
        raise
    except Exception as e:          # the feed dates are a nicety: never let them block the seats
        c.log('seat feed dates not read (%s): asking for the seats alone', str(e)[:160])
        got, _ = c.P.run_jobs(m365, [jm], d)
        got['m365_asof'] = []
    r_m = got['m365']
    try:
        seat_asof = S.parse_m365_asof(got['m365_asof']) if got['m365_asof'] else {}
    except Exception:
        seat_asof = {}
    got, _ = c.P.run_jobs(c.ds('adi'), [('pbia', lambda x: S.Q_PBI_A(x), tp, ch), ('pbib', lambda x: S.Q_PBI_B(x), tp, ch)], d)
    r_a, r_b = got['pbia'], got['pbib']
    r_c, _ = c.P.run_chunked(c.ds('macc'), lambda x: S.Q_MACC(x), tp, ch, d, 'macc')
    asof = {'macc': S.macc_asof(r_c) or '', 'm365': seat_asof}
    out = {'m365': S.parse_m365(r_m), 'pbi': S.parse_pbi(r_a, r_b), 'macc': S.parse_macc(r_c), 'asof': asof}
    c.save('signals', out)
    return {'seats': len(out['m365']), 'powerBi': len(out['pbi']), 'macc': len(out['macc']),
            'maccInPlace': sum(1 for v in out['macc'].values() if v.get('s') == 'Y'), 'maccAsOf': asof['macc']}


# ---------------------------------------------------------------------------------------------- account team and managers
def step_team(c):
    abp = c.ds('abp'); tp = c.tpids()
    try:
        rows, capped = c.P.run_chunked(abp, lambda ch: T.Q_TEAM(ch), tp, 60, c.raw('team'), 'team')
    except U.Throttled:
        raise
    except Exception as e:
        if re.search(r'cannot find|not found|does not exist|could not be resolved', str(e), re.I):
            raise Stop('The account assignment table of AzureBlueParadox changed: %s' % str(e)[:400])
        raise
    people = _people(c, T.aliases_in(rows))
    team = T.parse_team(rows, people)
    al = sorted(T.team_aliases(team, ('ssp', 'se')))
    mrows = []
    if al:
        mrows, _ = c.P.run_chunked(abp, lambda ch: T.Q_MANAGERS(ch), al, 150, c.raw('team'), 'mgr')
    mg = T.parse_managers(mrows, people)
    need = sorted({v.get('mgr') for v in mg.values() if v.get('mgr')} - {k.lower() for k in people})
    if need:
        people.update(_people(c, need))
        mg = T.parse_managers(mrows, people)
    c.save('team', {'team': team, 'managers': mg, 'people': people})
    cnt = collections.Counter(r for v in team.values() for r in ('ae', 'ats', 'ssp', 'se', 'atu_mgr') if v.get(r))
    return {'accountsWithTeam': len(team), 'roles': dict(cnt), 'peopleResolved': len(people), 'managers': len({v.get('mgr') for v in mg.values() if v.get('mgr')})}


# ---------------------------------------------------------------------------------------------- names and titles
def step_people(c):
    """Display names and titles for everyone the page names, and the list of people whose photo the page can show."""
    team = c.load('team'); pipe = c.load('pipeline'); cat = c.load('cat')
    known = {k.lower(): v for k, v in team['people'].items()}
    want = set()
    for m in pipe['rows']:
        want.update(x for x in (m['ow'], m['oo'], m['cb']) if x)
    want.update(o['ow'] for o in cat['opps'] if o['ow'])
    want = {re.sub(r'@.*$', '', x.strip().lower()) for x in want if x and re.match(r'^[A-Za-z0-9._\-@]+$', x.strip())}
    more = _people(c, sorted(want - set(known)))
    known.update({k.lower(): v for k, v in more.items()})
    leads = set()
    for v in team['team'].values():
        for r in ('ssp', 'atu_mgr'):
            if v.get(r):
                leads.add(v[r]['alias'].lower())
    leads.update(v['mgr'] for v in team['managers'].values() if v.get('mgr'))
    leads.update(o['ow'] for o in cat['opps'] if o['ow'] and 'specialist' in (o['ot'] or '').lower())
    leads = sorted(x for x in leads if x in known)
    c.save('people', {'people': {k: {'n': v.get('name', ''), 't': v.get('title', ''), 'm': v.get('mail') or v.get('upn') or ''}
                                 for k, v in known.items()}, 'leads': leads,
                      'unresolved': sorted(want - set(known))[:200]})
    return {'people': len(known), 'unresolved': len(want - set(known)), 'photoCandidates': len(leads)}


# ---------------------------------------------------------------------------------------------- photos (optional)
def _thumb_at(f):
    """One image file -> a small image for the page, or '' when it is not there or cannot be read."""
    from PIL import Image
    import base64, io
    try:
        im = Image.open(f).convert('RGB'); im.thumbnail((64, 64))
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=78)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ''


def _thumb(path, folder):
    """A saved profile photo -> a small image kept inside the page ('' when the file cannot be read)."""
    for f in (path, os.path.join(os.getcwd(), path), os.path.join(folder, os.path.basename(path))):
        uri = _thumb_at(f)
        if uri:
            return uri
    return ''


def _ask_photos(c, batch, rel, folder):
    """One call for up to 20 people -> (photos {alias: image}, aliases with no photo on file, aliases to ask again later).
    Only a clear 'no photo' answer is final. A service error (5xx, 429, no answer) is never remembered as 'no photo'."""
    try:
        r = c.P._call(U.pick(c.tools, c.people_servers, 'GetProfilePhotos'), user_ids=T.upns(batch), size='96x96', output_directory=rel)
        txt = r.payload if isinstance(r.payload, str) else U.text_of(r)
    except U.Paused:
        raise
    except Exception as e:
        c.log('the photo service did not answer for %d people: %s', len(batch), str(e)[:160])
        return {}, [], list(batch)
    got, none, again = {}, [], []
    for line in (txt or '').splitlines():
        m = re.search(r'([\w.\-]+)@[\w.\-]+:\s*(.*)$', line)
        if not m:
            continue
        al, rest = m.group(1).lower(), m.group(2).strip()
        if al not in batch or al in got:
            continue
        f = re.match(r'(\S+\.(?:jpe?g|png))\s*$', rest, re.I)
        if f:
            uri = _thumb(f.group(1), folder)
            if uri:
                got[al] = uri
            else:
                again.append(al)
            continue
        code = re.search(r'returned (\d{3})', rest)
        if (code and code.group(1) == '404') or (not code and re.search(r'no (profile )?photo|not found|does not have', rest, re.I)):
            none.append(al)
        else:
            again.append(al)
    seen = set(got) | set(none) | set(again)
    again += [x for x in batch if x not in seen]
    return got, none, again


def step_photos(c):
    """Profile photos of the lead specialists, their managers, the ATU managers and the Copilot Studio partners, kept as small
    images inside the page. Optional: the page shows initials for anyone without a photo and the build never waits for this step.
    Answers are kept per person under <run>/raw/photos, so a later call only asks for the people still missing."""
    if c.args.get('no_photos'):
        c.save('photos', {'photos': {}, 'asked': 0, 'retry': [], 'note': 'skipped on request'})
        return {'photos': 0, 'note': 'skipped on request'}
    leads = c.load('people').get('leads') or []
    try:
        from PIL import Image          # noqa: F401
    except Exception:
        c.save('photos', {'photos': {}, 'asked': len(leads), 'retry': [], 'note': 'no image library here'})
        return {'photos': 0, 'note': 'no image library here'}
    d = c.raw('photos')
    rel = os.path.relpath(os.path.abspath(d), os.getcwd())      # the photo tool takes a folder relative to the workspace
    if rel.startswith('..'):
        rel = d
    part = os.path.join(d, '_done.json')
    try:
        done = json.load(open(part, encoding='utf-8'))
    except Exception:
        done = {}
    done = {k: v for k, v in done.items() if v or v == ''}
    todo, retry = [a for a in leads if a not in done], []
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        got, none, again = _ask_photos(c, batch, rel, d)
        if again:                                               # one more try, then leave them for a later call
            time.sleep(3)
            g2, n2, again = _ask_photos(c, again, rel, d)
            got.update(g2); none += n2
        done.update(got)
        done.update({x: '' for x in none})
        retry += again
        open(part, 'w', encoding='utf-8').write(json.dumps(done))
        if len(again) == len(batch):                            # the service is down: do not keep asking
            retry += todo[i + 20:]
            break
        time.sleep(1)
    photos = {k: done[k] for k in leads if done.get(k)}
    c.save('photos', {'photos': photos, 'asked': len(leads), 'retry': retry})
    res = {'photos': len(photos), 'asked': len(leads), 'noPhotoOnFile': sum(1 for k in leads if done.get(k) == '')}
    if retry:
        res['tryAgain'] = len(retry)
        res['note'] = ('The photo service did not answer for %d people, so the page shows their initials. To try again later, run the '
                       'pull with only ["photos"] and force ["photos"], then build the page again.' % len(retry))
    return res


FUNCS = {'models': step_models, 'roster': step_roster, 'period': step_period, 'flags': step_flags, 'acr': step_acr, 'pipeline': step_pipeline,
         'cstudio': step_cstudio, 'cat': step_cat, 'attain': step_attain, 'signals': step_signals, 'team': step_team, 'people': step_people, 'photos': step_photos}
NORM = {'models': 'models', 'roster': 'roster', 'period': 'period', 'flags': 'flags', 'acr': 'acr', 'pipeline': 'pipeline', 'cstudio': 'cs',
        'cat': 'cat', 'attain': 'att', 'signals': 'signals', 'team': 'team', 'people': 'people', 'photos': 'photos'}
FUNCS.update(IQU.FUNCS)
NORM.update(IQU.NORM)
FUNCS.update(AU.FUNCS)
NORM.update(AU.NORM)


def run_steps(c, only=None, force=(), budget=560):
    """Run the steps in order. -> {'status': complete | partial | paused | stopped | failed, 'steps': {...}, ...}.
    paused   this call used its time, or Power BI is rate-limited: call again with the same arguments to continue.
    stopped  something the person running it must settle (scope not found, a source changed, no access): `why` says what.
    failed   an unexpected error: `why` carries it.
    The script runner allows about ten minutes of tool time per call, so a whole pull takes several calls. Nothing is asked
    twice: finished steps are kept under <run>/norm and finished queries under <run>/raw.
    kind = allup runs the steps of the Americas all-up pull (allup.STEPS) instead."""
    t0, out = time.time(), collections.OrderedDict()
    c.P.deadline = t0 + budget
    seq = AU.STEPS if (c.args.get('kind') or '').lower() == 'allup' else STEPS
    done = lambda: [x for x in seq if c.has(NORM[x])]
    tail = lambda: {'steps': out, 'done': done(), 'calls': c.P.calls, 'seconds': round(time.time() - t0), 'toolSeconds': round(c.P.seconds)}
    for s in seq:
        if only and s not in only:
            continue
        if c.has(NORM[s]) and s not in force:
            out[s] = 'kept from an earlier call'
            continue
        if time.time() > c.P.deadline:
            return dict({'status': 'paused', 'at': s, 'why': 'this call used its time: run again with the same arguments to continue'}, **tail())
        try:
            out[s] = FUNCS[s](c)
        except Exception as e:
            if s in SOFT and not isinstance(e, (U.Throttled, U.Paused)) and not U.is_budget(e):
                c.save(NORM[s], {'collected': False, 'why': '%s: %s' % (type(e).__name__, str(e)[:400])})   # the page says not collected
                out[s] = {'note': 'not collected (%s). The page says so; run the pull again with only ["%s"] and force ["%s"] to retry.'
                                  % (str(e)[:200] or type(e).__name__, s, s)}
                continue
            if s in OPTIONAL:                       # an optional step never holds the pull back
                out[s] = {'note': 'not finished (%s). The page can be built without it; run the pull again later with only ["%s"] to add it.'
                                  % (str(e)[:200] or type(e).__name__, s)}
                continue
            if isinstance(e, (U.Throttled, U.Paused)):
                return dict({'status': 'paused', 'at': s, 'why': str(e)}, **tail())
            if isinstance(e, Stop):
                return dict({'status': 'stopped', 'at': s, 'why': str(e)}, **tail())
            if U.is_budget(e):
                return dict({'status': 'paused', 'at': s, 'why': U.BUDGET_MSG}, **tail())
            return dict({'status': 'failed', 'at': s, 'why': '%s: %s' % (type(e).__name__, str(e)[:900])}, **tail())
    todo = [s for s in seq if not c.has(NORM[s]) and s not in OPTIONAL]
    res = dict({'status': 'complete' if not todo else 'partial', 'missing': todo}, **tail())
    later = [s for s in OPTIONAL if not c.has(NORM[s]) and not (only and s not in only)]
    if later:
        res['optionalNotFinished'] = later
    return res

"""Scope -> roster and account-team recipes (Power BI DAX builders + row parsers).

Plain module: nothing runs at import time. Every Q_* builder returns ONE DAX string (a single EVALUATE);
every parse_* function takes the raw rows that query returned (a list of dicts whose keys look like
"DimCustomer TPID", "'DimCustomer'[TPID]" or "[n]") and returns plain Python structures.

Sources (regression-tested 2026-11-13 against the 151-account US OGE page, see team_recipe.md):
  B = AzureBlueParadox (workspace BICOE_Prod_BICore_Azure03): roster, OU list, account team, managers.
  A = CAIP ACR & Pipeline (workspace Business Precision): account flags only (and a roster cross-check).
  Directory (people profiles): display name and job title for an alias (the models carry aliases only).

Typical flow (the caller owns the tool calls and the chunking):
  1. ou_list = parse_ou_list(run(B, Q_OU_LIST()));  hit = match_ou("US OGE", ou_list)
  2. roster  = parse_roster(run(B, Q_ROSTER_OU(hit['value'], hit['level'])))
  3. rows    = run_chunked(B, Q_TEAM, [a['tpid'] for a in roster], chunk=60)
  4. people  = parse_people(directory lookup of upns(aliases_in(rows)))
  5. team    = parse_team(rows, people)
  6. mgrs    = parse_managers(run(B, Q_MANAGERS(team_aliases(team, ('ssp', 'se')))), people)
"""
import re
import collections

# ----------------------------------------------------------------------------------------------
# sources
# ----------------------------------------------------------------------------------------------
MODEL_B = {'model': 'AzureBlueParadox', 'workspace': 'BICOE_Prod_BICore_Azure03',
           'artifact_id': '72d3b0c8-e058-4bbc-84e6-53e0c83d81bd'}
MODEL_A = {'model': 'CAIP ACR & Pipeline', 'workspace': 'Business Precision',
           'artifact_id': None,  # session alias only (dataset_5 on 2026-11-13): resolve with DiscoverArtifacts
           'discover': 'CAIP ACR & Pipeline'}

A = "'DimCustomerAssignments'"      # hidden in B: one row per (account, seller, role) assignment, active rows only
M = "'DimAliasToManagerMapping'"    # hidden in B: one row per (user, manager, hops up); ManagerLevel 1 = direct manager
D = "'DimCustomer'"
ACC = "'2) Account'"                # model A

# role vocabulary of DimCustomerAssignments (validated on US OGE and US HLS)
ROLE_AE = 'ATU Account Executive'
ROLE_ATS = 'ATU Account Technology Strategist'
ROLE_ATU_MGR = 'ATU Manager'
ROLE_ATU_SECONDARY = 'Secondary ATU Assignment'   # with ReportingRole 'ATU Manager' = the industry-level (second-line) ATU manager
ROLE_STU = 'Specialist Sales'
SSP_IC = ('Solution Area Specialists IC', 'Digital Solution Area Specialists IC')   # RoleSummary of a specialist
SSP_M = ('Solution Area Specialists M', 'Digital Solution Area Specialists M')      # RoleSummary of a specialist manager
SE_IC = 'Solution Engineering IC'
SE_M = 'Solution Engineering M'
POOLED_Q1 = ('Hub', 'Global Black Belt')   # Qualifier1 of pooled people assigned to every account of a unit: never the account's own team
SOLUTION_AREA = 'Cloud & AI'               # Qualifier2 of the Cloud & AI Solution Area Specialist
SE_AREAS = ('Cloud & AI Software',)        # Qualifier2 of the "Cloud & AI Software Solution Engineer" the page shows
SE_AREAS_ALL = ('Cloud & AI Software', 'Cloud & AI Apps', 'Cloud & AI Data', 'Cloud & AI Infrastructure')

SCHEMA_CHECK = {
    'B': {
        'model': MODEL_B['model'], 'workspace': MODEL_B['workspace'], 'artifact_id': MODEL_B['artifact_id'],
        'tables': {
            'DimCustomer': {
                'hidden': False,
                'columns': ['TPID', 'TPAccountName', 'FieldAccountabilityUnit', 'LowerFieldAccountabilityUnit',
                            'ATUName', 'SalesTerritory', 'FieldSegment'],
                'measures': ['# Accounts'],
                'used_by': ['Q_OU_LIST', 'Q_ROSTER_OU', 'Q_ROSTER_TPIDS', 'Q_ATU_CODES']},
            'DimCustomerAssignments': {
                'hidden': True,   # not in the schema listing: pre-flight with Q_PREFLIGHT_TEAM(any roster tpid)
                'columns': ['MSSalesTPID', 'EmailAlias', 'TPAccountName', 'Role', 'RoleSummary', 'ReportingRole',
                            'Qualifier1', 'Qualifier2', 'AssignmentStartDate'],
                'used_by': ['Q_TEAM', 'Q_ROSTER_ALIAS']},
            'DimAliasToManagerMapping': {
                'hidden': True,   # pre-flight with Q_PREFLIGHT_MANAGERS(any alias)
                'columns': ['UserAlias', 'ManagerAlias', 'ManagerLevel'],
                'used_by': ['Q_MANAGERS', 'Q_REPORTS']},
            'DimCustomerAttributes': {
                'hidden': False, 'columns': ['TPID', 'TagName'], 'used_by': ['Q_TAGS_B']},
        }},
    'A': {
        'model': MODEL_A['model'], 'workspace': MODEL_A['workspace'], 'artifact_id': MODEL_A['artifact_id'],
        'tables': {
            '2) Account': {
                'hidden': False,
                'columns': ['TPID', 'TopParent', 'FieldAccountabilityUnit', 'ATU', 'ATUGroup', 'Segment', 'Industry', 'Vertical',
                            'Tag', 'MACCTPIDFlag', 'Fabric 300 Flag', 'GCP 100 Flag', 'EDEGitHubFlag', 'UnifiedSupportFlag',
                            'FieldAreaShorter', 'FieldAreaDetail'],
                'used_by': ['Q_FLAGS', 'Q_ROSTER_OU_A']},
        }},
    'directory': {
        'what': 'display name and job title per alias (the models carry aliases only)',
        'lookup': "people profiles by userPrincipalName = alias@microsoft.com (batch of 40; GetMultipleUsersDetails, or the "
                  "users relation: SELECT userPrincipalName, displayName, jobTitle FROM users WHERE userPrincipalName IN (...))",
        'used_by': ['parse_people', 'parse_team', 'parse_managers']},
}


def schema_missing(model_key, schema_tables, schema_measures=None):
    """Pre-flight for the visible tables. schema_tables = {table name: [column names]} read from the model schema;
    schema_measures = {table name: [measure names]} (optional: measures are checked only when it is given).
    Returns ['Table[Column]', ...] that the queries need and the schema does not list (hidden tables are skipped:
    probe them with Q_PREFLIGHT_TEAM / Q_PREFLIGHT_MANAGERS and check_columns)."""
    miss = []
    for t, spec in SCHEMA_CHECK[model_key]['tables'].items():
        if spec['hidden']:
            continue
        have = set(schema_tables.get(t) or [])
        if not have:
            miss.append(t)
            continue
        miss.extend('%s[%s]' % (t, c) for c in spec['columns'] if c not in have)
        if schema_measures is not None:
            miss.extend('%s[%s] (measure)' % (t, m) for m in spec.get('measures', []) if m not in set(schema_measures.get(t) or []))
    return miss


def check_columns(rows, columns):
    """Columns a probe result does not carry (empty list = fine; an empty result proves nothing: returns None)."""
    rr = _rows(rows)
    if not rr:
        return None
    return [c for c in columns if c not in rr[0]]


# ----------------------------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------------------------
_TABLES = sorted(['DimCustomerAssignments', 'DimAliasToManagerMapping', 'DimCustomerAttributes', 'DimCustomer', '2) Account'],
                 key=len, reverse=True)


def _short(k):
    k = str(k)
    m = re.search(r'\[([^\]]+)\]\s*$', k)
    if m:
        return m.group(1)
    for t in _TABLES:
        if k.startswith(t + ' '):
            return k[len(t) + 1:]
    return k


def _rows(rows):
    return [{_short(k): v for k, v in r.items()} for r in (rows or [])]


def _tp(v):
    s = str(v).replace(',', '').strip()
    return s[:-2] if s.endswith('.0') else s


def _s(v):
    return '' if v is None else str(v).strip()


def _date(v):
    s = _s(v)
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m:
        return '%s-%02d-%02d' % (m.group(3), int(m.group(1)), int(m.group(2)))
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    return m.group(0) if m else ''


def _true(v):
    return str(v).strip().lower() in ('true', 'yes', 'y', '1')


def _ids(tpids):
    out = []
    for t in tpids:
        s = _tp(t)
        if not s.isdigit():
            raise ValueError('not a TPID: %r' % (t,))
        out.append(s)
    if not out:
        raise ValueError('no TPIDs')
    return ', '.join(out)


def _q(text):
    return '"' + str(text).replace('"', '""') + '"'


def _strs(values):
    vals = [_q(v) for v in values]
    if not vals:
        raise ValueError('empty list')
    return ', '.join(vals)


def alias_of(value):
    """'JaneDoe@microsoft.com' / 'janedoe' -> 'JANEDOE' (the models store aliases upper-case)."""
    a = str(value).strip().split('@')[0].upper()
    if not re.match(r'^[A-Z0-9._\-]+$', a):
        raise ValueError('not an alias: %r' % (value,))
    return a


def _aliases(aliases):
    if isinstance(aliases, str):
        aliases = [aliases]
    vals = sorted({alias_of(a) for a in aliases})
    if not vals:
        raise ValueError('no aliases')
    return ', '.join(_q(a) for a in vals)


def upns(aliases, domain='microsoft.com'):
    """Aliases -> userPrincipalNames for the directory lookup."""
    return [alias_of(a).lower() + '@' + domain for a in aliases]


def norm_name(s):
    """Display name -> comparison key (accents, case, punctuation and '(…)' suffixes removed)."""
    import unicodedata
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r'\(.*?\)', '', s)
    s = re.sub(r'[^a-z0-9 ]+', ' ', s)
    return ' '.join(s.split())


def parse_people(values):
    """Directory profiles (dicts with userPrincipalName, displayName, jobTitle) -> {ALIAS: {name, title, upn, mail}}."""
    out = {}
    for u in values or []:
        upn = _s(u.get('userPrincipalName') or u.get('upn'))
        if not upn:
            continue
        out[upn.split('@')[0].upper()] = {'name': _s(u.get('displayName') or u.get('name')), 'title': _s(u.get('jobTitle') or u.get('title')),
                                         'upn': upn, 'mail': _s(u.get('mail'))}
    return out


# ----------------------------------------------------------------------------------------------
# 1. scope -> roster : OU
# ----------------------------------------------------------------------------------------------
def Q_OU_LIST():
    # Model B. One row per (field accountability unit, lower unit) the caller can see: 25 rows on 2026-11-13
    # (Americas only under the model's row-level security). "accounts" is the model's own [# Accounts] measure; it equalled
    # COUNTROWS('DimCustomer') (= the rows Q_ROSTER_OU returns) on all 25 rows.
    return ("EVALUATE SUMMARIZECOLUMNS(%s[FieldAccountabilityUnit], %s[LowerFieldAccountabilityUnit], \"accounts\", [# Accounts]) "
            "ORDER BY %s[FieldAccountabilityUnit], %s[LowerFieldAccountabilityUnit]" % (D, D, D, D))


def parse_ou_list(rows):
    """-> [{'ou', 'lower', 'accounts'}] (one per FAU / lower-FAU pair)."""
    out = []
    for r in _rows(rows):
        out.append({'ou': _s(r.get('FieldAccountabilityUnit')), 'lower': _s(r.get('LowerFieldAccountabilityUnit')),
                    'accounts': int(float(str(r.get('accounts') or 0).replace(',', '')))})
    return out


def ou_totals(ou_list):
    """-> {ou: accounts} summed over the lower units."""
    tot = collections.OrderedDict()
    for o in ou_list:
        tot[o['ou']] = tot.get(o['ou'], 0) + o['accounts']
    return tot


def match_ou(name, ou_list):
    """Validate an OU name against Q_OU_LIST. -> {'level': 'fau' | 'lower', 'value': canonical name, 'accounts': n},
    or {'candidates': [...]} when nothing or several things match. Case-insensitive; 'OGE' finds 'US OGE'."""
    key = ' '.join(str(name).lower().split())
    tot = ou_totals(ou_list)
    for ou, n in tot.items():
        if ou.lower() == key:
            return {'level': 'fau', 'value': ou, 'accounts': n}
    for o in ou_list:
        if o['lower'].lower() == key:
            return {'level': 'lower', 'value': o['lower'], 'accounts': o['accounts']}
    hits = [ou for ou in tot if key and key in ou.lower().replace('-', ' ').split()]
    if len(hits) == 1:
        return {'level': 'fau', 'value': hits[0], 'accounts': tot[hits[0]]}
    return {'candidates': hits or list(tot)}


# ATUGroup is not asked for: nothing on the page uses it, and AzureBlueParadox stopped listing it on 13 Nov 2026.
_ROSTER_COLS = ['TPID', 'TPAccountName', 'FieldAccountabilityUnit', 'ATUName', 'SalesTerritory', 'FieldSegment']


def _roster(filter_arg, after_tpid=None):
    cols = ', '.join('%s[%s]' % (D, c) for c in _ROSTER_COLS)
    core = "SUMMARIZECOLUMNS(%s, %s" % (cols, filter_arg)
    if after_tpid is not None:
        core += ", KEEPFILTERS(FILTER(ALL(%s[TPID]), %s[TPID] > %s))" % (D, D, _ids([after_tpid]))
    core += ", \"n\", COUNTROWS(%s))" % D
    if after_tpid is not None:
        return "EVALUATE TOPN(1000, %s, %s[TPID], ASC) ORDER BY %s[TPID]" % (core, D, D)
    return "EVALUATE %s ORDER BY %s[TPID]" % (core, D)


def Q_ROSTER_OU(ou_name, level='fau', after_tpid=None):
    # Model B. 1 row per TPID: 151 for "US OGE", 335 for "US HLS". A unit above 1,000 accounts (MCSA, SDP, CAN, the SMB and
    # Elevate units) needs paging: call again with after_tpid = the last TPID received until fewer than 1,000 rows come back.
    col = 'LowerFieldAccountabilityUnit' if level == 'lower' else 'FieldAccountabilityUnit'
    return _roster("TREATAS({%s}, %s[%s])" % (_q(ou_name), D, col), after_tpid)


def Q_ROSTER_TPIDS(tpids):
    # Model B. 1 row per TPID that exists in DimCustomer (names, OU and territory for a roster that came from an alias scope).
    return _roster("TREATAS({%s}, %s[TPID])" % (_ids(tpids), D))


def parse_roster(rows):
    """-> [{'tpid', 'name', 'ou', 'atu', 'atu_group', 'territory', 'segment'}] sorted by TPID (ascending, numeric)."""
    out = []
    for r in _rows(rows):
        out.append({'tpid': _tp(r.get('TPID')), 'name': _s(r.get('TPAccountName')), 'ou': _s(r.get('FieldAccountabilityUnit')),
                    'atu': _s(r.get('ATUName')), 'atu_group': _s(r.get('ATUGroup')), 'territory': _s(r.get('SalesTerritory')),
                    'segment': _s(r.get('FieldSegment'))})
    out.sort(key=lambda a: int(a['tpid']))
    return out


def Q_ROSTER_OU_A(ou_name):
    # Model A (cross-check only). 1 row per TPID: 152 for "US OGE" (the 151 plus Equinor ASA 51110504), 334 for "US HLS".
    return ("EVALUATE SUMMARIZECOLUMNS(%s[TPID], %s[TopParent], %s[ATU], %s[ATUGroup], TREATAS({%s}, %s[FieldAccountabilityUnit]), "
            "\"n\", COUNTROWS(%s)) ORDER BY %s[TPID]" % (ACC, ACC, ACC, ACC, _q(ou_name), ACC, ACC, ACC))


def parse_roster_a(rows):
    out = [{'tpid': _tp(r.get('TPID')), 'name': _s(r.get('TopParent')), 'atu': _s(r.get('ATU')), 'atu_group': _s(r.get('ATUGroup'))}
           for r in _rows(rows)]
    out.sort(key=lambda a: int(a['tpid']))
    return out


# ----------------------------------------------------------------------------------------------
# 2. scope -> roster : a seller, a specialist or a manager (alias)
# ----------------------------------------------------------------------------------------------
def Q_ROSTER_ALIAS(aliases, include_pooled=False):
    # Model B. 1 row per (alias, TPID, role): the accounts where each person sits on the account team.
    # Measured: specialist 3-8, AE 1-5, ATS 1, first-line specialist manager 38, ATU manager 4 (19 aliases -> 93 rows);
    # a second-line manager is on hundreds of accounts (Marc Denzien: 122 in US OGE alone).
    # Pooled people (Qualifier1 Hub / Global Black Belt) are assigned to every account of a unit (thousands of rows): they are
    # left out unless include_pooled=True. Chunk the aliases (30 per query worked for first-line teams) and split on a 1,000-row result.
    cond = ("(%s[Role] IN {%s} || (%s[Role] = %s && %s[ReportingRole] = \"ATU Manager\"))"
            % (A, _strs([ROLE_AE, ROLE_ATS, ROLE_ATU_MGR, ROLE_STU]), A, _q(ROLE_ATU_SECONDARY), A))
    if not include_pooled:
        cond += " && NOT (%s[Qualifier1] IN {%s})" % (A, _strs(POOLED_Q1))
    cols = ['EmailAlias', 'MSSalesTPID', 'TPAccountName', 'Role', 'RoleSummary', 'ReportingRole', 'Qualifier1', 'Qualifier2']
    return ("EVALUATE SUMMARIZECOLUMNS(" + ', '.join('%s[%s]' % (A, c) for c in cols) +
            ", TREATAS({%s}, %s[EmailAlias])" % (_aliases(aliases), A) +
            ", KEEPFILTERS(FILTER(ALL(%s[Role], %s[ReportingRole], %s[Qualifier1]), %s))" % (A, A, A, cond) +
            ", \"n\", COUNTROWS(%s)) ORDER BY %s[EmailAlias], %s[MSSalesTPID]" % (A, A, A))


def role_key(role, role_summary='', reporting_role=''):
    """DimCustomerAssignments role fields -> 'ae' | 'ats' | 'atu_mgr' | 'atu_mgr2' | 'ssp' | 'ssp_mgr' | 'se' | 'se_mgr' | 'other'."""
    role, rs = _s(role), _s(role_summary)
    if role == ROLE_AE:
        return 'ae'
    if role == ROLE_ATS:
        return 'ats'
    if role == ROLE_ATU_MGR:
        return 'atu_mgr'
    if role == ROLE_ATU_SECONDARY:
        return 'atu_mgr2' if _s(reporting_role) == 'ATU Manager' else 'other'
    if role == ROLE_STU:
        if rs in SSP_IC:
            return 'ssp'
        if rs in SSP_M:
            return 'ssp_mgr'
        if rs == SE_IC:
            return 'se'
        if rs == SE_M:
            return 'se_mgr'
    return 'other'


def parse_roster_alias(rows):
    """-> [{'tpid', 'alias', 'role', 'name' (account), 'area' (Qualifier2), 'q1', 'role_raw'}] sorted by alias, TPID.
    role is the role_key(); 'area' tells a Cloud & AI specialist from a Security one."""
    out = []
    for r in _rows(rows):
        out.append({'tpid': _tp(r.get('MSSalesTPID')), 'alias': _s(r.get('EmailAlias')).lower(),
                    'role': role_key(r.get('Role'), r.get('RoleSummary'), r.get('ReportingRole')),
                    'name': _s(r.get('TPAccountName')), 'area': _s(r.get('Qualifier2')), 'q1': _s(r.get('Qualifier1')),
                    'role_raw': _s(r.get('ReportingRole')) or _s(r.get('Role'))})
    out.sort(key=lambda x: (x['alias'], int(x['tpid']), x['role']))
    return out


def resolve_seller_scope(alias, alias_roster):
    """Specialist / seller scope. alias_roster = parse_roster_alias(...). -> {'tpids': [...], 'roles': {role: n accounts}}."""
    a = alias_of(alias).lower()
    mine = [x for x in alias_roster if x['alias'] == a]
    roles = collections.Counter()
    for t, role in {(x['tpid'], x['role']) for x in mine}:
        roles[role] += 1
    return {'tpids': sorted({x['tpid'] for x in mine}, key=int), 'roles': dict(roles)}


def resolve_manager_scope(manager_alias, reports, alias_roster):
    """Manager scope = the accounts where the manager is assigned (ATU manager, specialist manager, ...) plus the accounts
    where a direct report sits on the account team. reports = parse_reports(...)[manager]; alias_roster = parse_roster_alias
    of Q_ROSTER_ALIAS([manager] + reports). -> {'tpids', 'own', 'via_reports', 'by_report': {alias: [tpids]}}."""
    m = alias_of(manager_alias).lower()
    rep = {alias_of(a).lower() for a in reports}
    own = {x['tpid'] for x in alias_roster if x['alias'] == m}
    by = collections.defaultdict(set)
    for x in alias_roster:
        if x['alias'] in rep:
            by[x['alias']].add(x['tpid'])
    via = set().union(*by.values()) if by else set()
    srt = lambda s: sorted(s, key=int)
    return {'tpids': srt(own | via), 'own': srt(own), 'via_reports': srt(via), 'by_report': {a: srt(t) for a, t in sorted(by.items())}}


# ----------------------------------------------------------------------------------------------
# 3. account team per TPID
# ----------------------------------------------------------------------------------------------
def _team_cond(solution_area, se_areas):
    return ("%s[Role] IN {%s}"
            " || (%s[Role] = %s && %s[ReportingRole] = \"ATU Manager\")"
            " || (%s[Role] = %s && NOT (%s[Qualifier1] IN {%s}) && ("
            "(%s[Qualifier2] = %s && %s[RoleSummary] IN {%s})"
            " || (%s[Qualifier2] IN {%s} && %s[RoleSummary] = %s)))"
            % (A, _strs([ROLE_AE, ROLE_ATS, ROLE_ATU_MGR]),
               A, _q(ROLE_ATU_SECONDARY), A,
               A, _q(ROLE_STU), A, _strs(POOLED_Q1),
               A, _q(solution_area), A, _strs(SSP_IC + SSP_M),
               A, _strs(se_areas), A, _q(SE_IC)))


def Q_TEAM(tpids, solution_area=SOLUTION_AREA, se_areas=SE_AREAS):
    # Model B. 1 row per (TPID, person, role) for: account executive, account technology strategist, ATU manager, the
    # industry-level ATU manager, the Cloud & AI specialists and their managers, and the Cloud & AI Software solution engineer.
    # Expected rows per TPID with the defaults (measured 2026-11-13): US OGE mean 6.2, max 8 (151 accounts -> 937 rows);
    # US HLS mean 9.5, max 12 (335 accounts -> 3,171 rows; four pooled solution engineers and two or three specialist
    # managers per account). -> chunk 60 TPIDs per query (the caller halves a chunk that reaches 1,000 rows).
    # se_areas=SE_AREAS_ALL adds the Apps / Data / Infrastructure engineers: mean 13.2, max 23 rows per TPID -> chunk 30.
    cols = ['MSSalesTPID', 'EmailAlias', 'Role', 'RoleSummary', 'ReportingRole', 'Qualifier1', 'Qualifier2', 'AssignmentStartDate']
    return ("EVALUATE SUMMARIZECOLUMNS(" + ', '.join('%s[%s]' % (A, c) for c in cols) +
            ", TREATAS({%s}, %s[MSSalesTPID])" % (_ids(tpids), A) +
            ", KEEPFILTERS(FILTER(ALL(%s[Role], %s[RoleSummary], %s[ReportingRole], %s[Qualifier1], %s[Qualifier2]), %s))"
            % (A, A, A, A, A, _team_cond(solution_area, se_areas)) +
            ", \"n\", COUNTROWS(%s)) ORDER BY %s[MSSalesTPID], %s[Role], %s[EmailAlias]" % (A, A, A, A))


def Q_PREFLIGHT_TEAM(tpid):
    # Model B. Pre-flight for the hidden assignments table: 0-10 rows; fails with "cannot find table/column" when the table changed.
    return Q_TEAM([tpid])


TEAM_COLUMNS = ['MSSalesTPID', 'EmailAlias', 'Role', 'RoleSummary', 'ReportingRole', 'Qualifier1', 'Qualifier2', 'AssignmentStartDate']


def aliases_in(rows, column='EmailAlias'):
    """Distinct aliases (upper-case) of raw assignment rows, for the directory lookup."""
    return sorted({_s(r.get(column)).upper() for r in _rows(rows) if _s(r.get(column))})


def _person(alias, people, **extra):
    p = (people or {}).get(alias.upper()) or {}
    d = {'alias': alias.lower(), 'name': p.get('name', ''), 'title': p.get('title', '')}
    d.update(extra)
    return d


def parse_team(rows, people=None, solution_area=SOLUTION_AREA, se_areas=SE_AREAS, load=None):
    """Raw Q_TEAM rows (all chunks together) -> {tpid: {'ae': {...}, 'ats': {...}, 'ssp': {...}, 'se': {...}, 'atu_mgr': {...}}}.
    Each person is {'alias', 'name', 'title', 'q1', 'since', 'accounts'}; name and title are '' unless `people` (parse_people)
    has the alias; 'accounts' = how many accounts of this pull the person holds that role on (a large number = a pooled role).
    Missing roles are omitted. Extra keys, present only when they apply:
      'atu_mgr2'  the industry-level ATU manager (Secondary ATU Assignment), useful where no ATU manager is on record
      'ssp_all'   every Cloud & AI specialist on the account, lead first (only when there are several)
      'ssp_mgrs'  the specialist managers assigned to the account, nearest (fewest accounts) first
      'se_all'    every solution engineer of se_areas on the account (only when there are several)
    ONE-PER-ROLE RULES
      ae / ats / atu_mgr / atu_mgr2: the latest AssignmentStartDate, then alias A-Z (no account had two on 2026-11-13).
      ssp (lead specialist): 1) a specialist whose Qualifier1 has no "Accelerate" suffix (Strategic / Major / Enterprise)
          before one that has it (Strategic Accelerate / Major Accelerate); 2) then the one assigned to the fewest accounts
          in this pull (the most dedicated); 3) then alias A-Z. The model has no "lead" marker: this is a convention that
          reproduces the page on its two accounts with two specialists (see team_recipe.md); 'ssp_all' keeps everyone.
      se: the order of se_areas, then the fewest accounts in this pull, then alias A-Z.
    "Fewest accounts in this pull" depends on the scope of the pull (an OU pull sees all of a specialist's accounts in that
    OU, a one-account pull sees one). To make the pick scope-independent pass load = {alias: number of accounts overall}
    (count the TPIDs per alias of parse_roster_alias(Q_ROSTER_ALIAS(the tied aliases))).
    """
    load_override = {alias_of(k): int(v) for k, v in (load or {}).items()}
    people = {k.upper(): v for k, v in (people or {}).items()}
    cand = collections.defaultdict(lambda: collections.defaultdict(dict))   # tpid -> role -> alias -> info
    load = collections.defaultdict(set)                                      # (role, alias) -> tpids in this pull
    se_rank = {a: i for i, a in enumerate(se_areas)}
    for r in _rows(rows):
        role = role_key(r.get('Role'), r.get('RoleSummary'), r.get('ReportingRole'))
        q1, q2 = _s(r.get('Qualifier1')), _s(r.get('Qualifier2'))
        if role in ('ssp', 'ssp_mgr') and (q2 != solution_area or q1 in POOLED_Q1):
            continue
        if role == 'se' and (q2 not in se_rank or q1 in POOLED_Q1):
            continue
        if role in ('other', 'se_mgr'):
            continue
        tpid, alias = _tp(r.get('MSSalesTPID')), _s(r.get('EmailAlias')).upper()
        if not alias:
            continue
        since = _date(r.get('AssignmentStartDate'))
        cur = cand[tpid][role].get(alias)
        if cur is None or since > cur['since']:
            cand[tpid][role][alias] = {'q1': q1, 'area': q2, 'since': since}
        load[(role, alias)].add(tpid)

    def mk(role, alias, info):
        extra = {'q1': info['q1'], 'since': info['since'], 'accounts': len(load[(role, alias)])}
        if role in ('se',):
            extra['area'] = info['area']
        return _person(alias, people, **extra)

    def n_acc(role, alias):
        return load_override.get(alias, len(load[(role, alias)]))

    def neg(d):   # newest first
        return tuple(-int(x) for x in d.split('-')) if d else (0, 0, 0)

    out = {}
    for tpid in sorted(cand, key=int):
        by, t = cand[tpid], {}
        for role in ('ae', 'ats', 'atu_mgr', 'atu_mgr2'):
            if by.get(role):
                order = sorted(by[role], key=lambda a: (neg(by[role][a]['since']), a))
                t[role] = mk(role, order[0], by[role][order[0]])
        if by.get('ssp'):
            order = sorted(by['ssp'], key=lambda a: (1 if by['ssp'][a]['q1'].lower().endswith('accelerate') else 0, n_acc('ssp', a), a))
            t['ssp'] = mk('ssp', order[0], by['ssp'][order[0]])
            if len(order) > 1:
                t['ssp_all'] = [mk('ssp', a, by['ssp'][a]) for a in order]
        if by.get('ssp_mgr'):
            order = sorted(by['ssp_mgr'], key=lambda a: (n_acc('ssp_mgr', a), a))
            t['ssp_mgrs'] = [mk('ssp_mgr', a, by['ssp_mgr'][a]) for a in order]
        if by.get('se'):
            order = sorted(by['se'], key=lambda a: (se_rank[by['se'][a]['area']], n_acc('se', a), a))
            t['se'] = mk('se', order[0], by['se'][order[0]])
            if len(order) > 1:
                t['se_all'] = [mk('se', a, by['se'][a]) for a in order]
        if t:
            out[tpid] = t
    return out


def team_aliases(team, roles=('ae', 'ats', 'ssp', 'se', 'atu_mgr')):
    """Aliases (lower-case) holding the given roles in a parse_team() result (ssp includes every specialist of 'ssp_all')."""
    out = set()
    for t in team.values():
        for role in roles:
            if role in t:
                out.add(t[role]['alias'])
            for p in t.get(role + '_all', []) if role in ('ssp', 'se') else []:
                out.add(p['alias'])
    return sorted(out)


# ----------------------------------------------------------------------------------------------
# 4. managers
# ----------------------------------------------------------------------------------------------
def Q_MANAGERS(aliases, levels=(1,)):
    # Model B. 1 row per (alias, level): level 1 = direct manager (M1), 2 = skip level ... -> len(aliases) x len(levels) rows
    # (an alias that is not in the mapping returns nothing). 150 aliases x 2 levels per query stayed under the cap.
    return ("EVALUATE SUMMARIZECOLUMNS(%s[UserAlias], %s[ManagerAlias], %s[ManagerLevel], TREATAS({%s}, %s[UserAlias]), "
            "TREATAS({%s}, %s[ManagerLevel]), \"n\", COUNTROWS(%s)) ORDER BY %s[UserAlias], %s[ManagerLevel]"
            % (M, M, M, _aliases(aliases), M, ', '.join(str(int(l)) for l in levels), M, M, M, M))


def Q_PREFLIGHT_MANAGERS(alias):
    # Model B. Pre-flight for the hidden manager mapping: 1 row for a current employee.
    return Q_MANAGERS([alias])


MANAGER_COLUMNS = ['UserAlias', 'ManagerAlias', 'ManagerLevel']


def parse_managers(rows, people=None):
    """-> {alias: {'mgr': direct manager alias, 'name': the person's name, 'title': the person's title,
                  'mgr_name': ..., 'mgr_title': ..., 'chain': [m1, m2, ...]}} (aliases lower-case).
    Names and titles are '' unless `people` (parse_people) has the alias."""
    people = {k.upper(): v for k, v in (people or {}).items()}
    chain = collections.defaultdict(dict)
    for r in _rows(rows):
        u, m = _s(r.get('UserAlias')).upper(), _s(r.get('ManagerAlias')).upper()
        if u and m:
            chain[u][int(float(str(r.get('ManagerLevel'))))] = m
    out = {}
    for u, lv in chain.items():
        m1 = lv.get(1) or lv[min(lv)]
        pu, pm = people.get(u) or {}, people.get(m1) or {}
        out[u.lower()] = {'mgr': m1.lower(), 'name': pu.get('name', ''), 'title': pu.get('title', ''),
                          'mgr_name': pm.get('name', ''), 'mgr_title': pm.get('title', ''),
                          'chain': [lv[k].lower() for k in sorted(lv)]}
    return out


def Q_REPORTS(manager_aliases, levels=(1,)):
    # Model B. 1 row per person reporting to each manager: level 1 = direct reports (a first-line manager: 5-15 rows);
    # levels=(1, 2) adds the skip-level reports. A senior leader with several levels exceeds the cap: page by level.
    return ("EVALUATE SUMMARIZECOLUMNS(%s[ManagerAlias], %s[UserAlias], %s[ManagerLevel], TREATAS({%s}, %s[ManagerAlias]), "
            "TREATAS({%s}, %s[ManagerLevel]), \"n\", COUNTROWS(%s)) ORDER BY %s[ManagerAlias], %s[UserAlias]"
            % (M, M, M, _aliases(manager_aliases), M, ', '.join(str(int(l)) for l in levels), M, M, M, M))


def parse_reports(rows):
    """-> {manager alias: [report aliases]} (lower-case, sorted)."""
    out = collections.defaultdict(set)
    for r in _rows(rows):
        u, m = _s(r.get('UserAlias')).lower(), _s(r.get('ManagerAlias')).lower()
        if u and m:
            out[m].add(u)
    return {m: sorted(v) for m, v in out.items()}


# ----------------------------------------------------------------------------------------------
# 5. account flags and territory codes
# ----------------------------------------------------------------------------------------------
_FLAG_COLS = ['TPID', 'TopParent', 'ATU', 'FieldAccountabilityUnit', 'Segment', 'Industry', 'Vertical', 'Tag', 'MACCTPIDFlag',
              'Fabric 300 Flag', 'GCP 100 Flag', 'EDEGitHubFlag', 'UnifiedSupportFlag', 'FieldAreaShorter', 'FieldAreaDetail']


def Q_FLAGS(tpids):
    # Model A (CAIP ACR & Pipeline). 1 row per TPID -> chunk up to 900 TPIDs. No calendar filter: dimension-only.
    return ("EVALUATE SUMMARIZECOLUMNS(" + ', '.join('%s[%s]' % (ACC, c) for c in _FLAG_COLS) +
            ", TREATAS({%s}, %s[TPID]), \"n\", COUNTROWS(%s)) ORDER BY %s[TPID]" % (_ids(tpids), ACC, ACC, ACC))


def parse_flags(rows):
    """-> {tpid: {'name', 'atu', 'atu_group', 'ou', 'segment', 'industry', 'vertical', 'tags': [...], 'macc': bool,
                 'fabric300': bool, 'gcp100': bool, 'ede_github': 'Yes' | 'No' | 'N/A', 'unified': bool}}."""
    out = {}
    for r in _rows(rows):
        out[_tp(r.get('TPID'))] = {
            'name': _s(r.get('TopParent')), 'atu': _s(r.get('ATU')), 'atu_group': _s(r.get('ATUGroup')), 'ou': _s(r.get('FieldAccountabilityUnit')),
            'segment': _s(r.get('Segment')), 'industry': _s(r.get('Industry')), 'vertical': _s(r.get('Vertical')),
            'tags': [t.strip() for t in _s(r.get('Tag')).split(',') if t.strip()],
            'macc': _true(r.get('MACCTPIDFlag')), 'fabric300': _true(r.get('Fabric 300 Flag')), 'gcp100': _true(r.get('GCP 100 Flag')),
            'ede_github': _s(r.get('EDEGitHubFlag')), 'unified': _true(r.get('UnifiedSupportFlag'))}
    return out


def Q_TAGS_B(tpids):
    # Model B alternative for the tag list (same vocabulary as model A's Tag, one row per tag): 0-8 rows per TPID, mean 2.5
    # (151 US OGE accounts -> 379 rows) -> chunk 100.
    T = "'DimCustomerAttributes'"
    return ("EVALUATE SUMMARIZECOLUMNS(%s[TPID], %s[TagName], TREATAS({%s}, %s[TPID]), \"n\", COUNTROWS(%s)) ORDER BY %s[TPID], %s[TagName]"
            % (T, T, _ids(tpids), T, T, T, T))


def parse_tags_b(rows):
    out = collections.defaultdict(list)
    for r in _rows(rows):
        if _s(r.get('TagName')):
            out[_tp(r.get('TPID'))].append(_s(r.get('TagName')))
    return {k: sorted(v) for k, v in out.items()}


def Q_ATU_CODES(ou_names):
    # Model B. 1 row per (OU, ATU group, ATU code): about 10-30 rows per OU.
    return ("EVALUATE SUMMARIZECOLUMNS(%s[FieldAccountabilityUnit], %s[ATUGroup], %s[ATUName], TREATAS({%s}, %s[FieldAccountabilityUnit]), "
            "\"accounts\", COUNTROWS(%s)) ORDER BY %s[FieldAccountabilityUnit], %s[ATUGroup], %s[ATUName]"
            % (D, D, D, _strs(ou_names), D, D, D, D, D))


def parse_atu_codes(rows):
    return [{'ou': _s(r.get('FieldAccountabilityUnit')), 'atu_group': _s(r.get('ATUGroup')), 'atu': _s(r.get('ATUName')),
             'label': atu_label(r.get('ATUName')), 'accounts': int(float(str(r.get('accounts') or 0).replace(',', '')))} for r in _rows(rows)]


def atu_label(code):
    """ATU code -> short label.
      USA.EC.OGE.07            -> 'OGE 07'          (<country>.EC.<unit>.<nn>: the unit and the number)
      USA.OGE.STR.GLOBALDS.01  -> 'Global DS STR'   (global downstream; the STR / UM qualifier when the code has one)
      GLOBALDS.001.US.HLS      -> 'Global DS'
      USA.OGE.EnterpriseDS     -> 'Enterprise DS'
      anything else            -> the last two dot-separated parts
    """
    c = _s(code)
    parts = [p for p in c.split('.') if p]
    up = [p.upper() for p in parts]
    if 'GLOBALDS' in up:
        qual = [p for p in up if p in ('STR', 'UM', 'MG', 'MJR', 'ENT')]
        return 'Global DS' + (' ' + qual[0] if qual else '')
    if 'ENTERPRISEDS' in up:
        return 'Enterprise DS'
    m = re.match(r'^[A-Za-z]{2,3}\.EC\.([A-Za-z0-9&]+)\.(\d+)$', c)
    if m:
        return '%s %s' % (m.group(1).upper(), m.group(2))
    return ' '.join(parts[-2:]) if parts else ''


def atu_summary(roster):
    """parse_roster() list -> [{'atu', 'label', 'atu_group', 'accounts', 'segments': {segment: n}}] in code order."""
    by = collections.OrderedDict()
    for a in sorted(roster, key=lambda x: x['atu']):
        d = by.setdefault(a['atu'], {'atu': a['atu'], 'label': atu_label(a['atu']), 'atu_group': a['atu_group'], 'accounts': 0,
                                     'segments': collections.Counter()})
        d['accounts'] += 1
        d['segments'][a['segment']] += 1
    return [dict(d, segments=dict(d['segments'])) for d in by.values()]

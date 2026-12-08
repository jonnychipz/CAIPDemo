"""Account signal recipes: M365 Copilot seats, Power BI usage, MACC status, for ANY list of TPIDs.

Plain module: no tool calls at import time. Each Q_* function returns ONE DAX string (a single EVALUATE) for a
list of TPID strings; the caller runs it (ExecuteQuery, max 4 queries per call) and hands the raw row dicts to
the matching parse_* function, which returns {tpid_str: {...compact dict...}} and omits accounts not found.
Every query returns AT MOST ONE ROW PER TPID, so a chunk of 75 TPIDs stays far below the 1,000-row cap.

No month or date is written into the default queries. "Latest" is resolved by the models themselves:
  * M365 Copilot  - the measure [Actual Seats (Current/Closed Month)] picks the month (closed month until the
                    seats refresh passes the 5th of the month, the current month after that).
  * Power BI      - [MAU] and [CU Hours (28d)] anchor on the latest date with data (rolling 28 days).
  * MACC Finance  - VAR _asof = MAX('ACR_Fact_Table'[Fiscal Month]), the latest month loaded in the ACR fact.
The optional asof / asof_month arguments exist only to back-test against a stored pull; nothing in this module
supplies a date for them.

FILTERS APPLIED AND WHY
-----------------------
1) M365 Copilot (semantic model "M365 Copilot", workspace "Modern Work & Security Reporting"; report of the same
   name, Main Page > "Account Details" and page "W2W" > "Which Account to Act on?")
   * TREATAS on 'Account'[TPID]: the account list.
   * MANDATORY - 'Segment'[SubSegment] not in the five SMB sub-segments (hidden, locked filter on the account
     table and on the W2W page). The SMB facts are keyed by sub-segment, not by TPID, so without this filter
     every account comes back as its own seats PLUS the all-up SMB total (1.7M seats, 51M eligible seats).
   * Report-level filters, kept in a date-free form (report_filters=True): MSX status <> Lost, pipeline
     category = Deal Based Pipeline, sub-segment <> Non Retail NRO, parenting level not blank/Child,
     field super summary segment not blank, time zone not blank/EMEA HQ/UNKNOWN,
     and fiscal year in (previous, current) written as 'Calendar'[RelativeFiscalYear] IN {-1, 0} (the report
     hard-codes 'FY26', 'FY27'). (The report's former "has configuration plan = true" filter was removed from the
     report and the model on 25 Nov 2026.) They change no seat, eligible-seat, penetration or paid-W2W value for the 151
     regression accounts; the fiscal-year window only trims the open-opportunity seats behind the W2W flags.
   * NOT applied: (a) the visual's "DS accounts excluded by default" ('Account'[HQDSFlag] <> "DS") - the stored
     pull kept DS accounts, which come back with zero seats; (b) the report-level engagement-milestone date
     filter (a relative "this month or later" date that only scopes the agent/chat consumption pipeline;
     verified no effect); (c) the "(RLS)" measure variants the account table binds - they return blank outside
     the caller's own assigned accounts, the plain measures were used by the stored pull and are used here;
     (d) the FAQ-page slicer state saved inside the model's verified answers (a named person, MAL flag,
     segment list, FY27): it belongs to that page, not to the account-level table the page documents.
2) Power BI usage (semantic model "Azure Data Insights", workspace "HelixFabric-Insights")
   * Q_PBI_A (topic "usage"): [MAU] and its [MAU YoY %] companion with 'Product Master'[Product] = "Power BI"
     - the exact product the stored page documents ("Product = Power BI"). The model's own vocabulary maps the
     words "Power BI MAU" to the wider product "Power BI Backend"; pass product="Power BI Backend" for that.
   * Q_PBI_B (topic "consumption"): [CU Hours (28d)] and [CU Hours (28d) YoY %] with
     'Fabric Capacity Units'[Product Flag] = "Power BI" (the model author's rule for "Power BI CU").
   * One query per topic and the leading /*AskADIA*/ comment are the model author's rules (instruction rows
     "workflow", "usage", "consumption" in '_COPILOT_INSTRUCTIONS'). No report is involved, so no report filter.
3) MACC status (semantic model "MACC Finance", workspace "MACC Finance"; report of the same name, pages
   "TPID Detail", "YR1 NNR" and "Milestone Signature Trends")
   * TREATAS on 'Account'[TPID] (the dimension that filters all three fact tables).
   * 'ACR_Fact_Table'[Fiscal Month] = latest month in the fact (the TPID Detail page says "must filter on one
     month only"); report-level filter 'ACR_Fact_Table'[Mid Segment] <> "Downstream".
   * Page filters of "YR1 NNR" on 'NNR_Summary' (data-quality exclusions): FY-Q not in FY00-Q3/FY21-Q3,
     Summary Segment not blank/"SME&C - SMB"/"Elevate", Timezone <> "0". The two FY-Q labels are fixed
     exclusions copied from the page, not an as-of (the table holds sign dates as old as December 1899).
   * 'Milestones'[MACC Status] = "Active" ("active milestone MACCs"; the other value is "Pending").
   * NOT applied: the hidden visual filter 'MACC_Fact_Table'[MACC Status] = "Active" on the TPID Detail "Yes"
     table (that table cannot filter the ACR fact; verified identical rows with and without it) and the
     Yes/No split of the two TPID Detail tables (both are read at once, the status column tells them apart).
"""
import re
import datetime as _dt

__all__ = [
    'Q_M365', 'Q_M365_ASOF', 'parse_m365', 'parse_m365_asof',
    'Q_PBI', 'Q_PBI_A', 'Q_PBI_B', 'Q_PBI_NOTICES', 'parse_pbi', 'parse_pbi_notices',
    'Q_MACC', 'parse_macc', 'macc_asof',
    'SCHEMA_CHECK', 'missing_from_schema', 'schema_check_queries', 'parse_schema_check',
    'QUERIES', 'ROWS_PER_TPID', 'SUGGESTED_CHUNK',
]

ROWS_PER_TPID = 1      # every Q_* below returns at most one row per TPID
SUGGESTED_CHUNK = 75   # TPIDs per query; one ExecuteQuery call of up to 4 such chunks took about 30 s on each model


# --------------------------------------------------------------------------------------------------------------
# helpers (the tool returns typed JSON for small results and CSV text for large ones: both shapes are handled)
# --------------------------------------------------------------------------------------------------------------
def _ids(tpids):
    """['54', '520497'] -> '54, 520497'. Digits only (TPIDs are integers in all three models), duplicates dropped."""
    out = []
    for t in tpids:
        s = str(t).strip()
        if not re.fullmatch(r'\d+', s):
            raise ValueError('TPID must be all digits: %r' % (t,))
        s = str(int(s))
        if s not in out:
            out.append(s)
    if not out:
        raise ValueError('empty TPID list')
    return ', '.join(out)


def _norm_key(k):
    """'Account TPID', "'Account'[TPID]" and 'Account[TPID]' -> 'Account TPID'; '[Seats]' -> 'Seats'."""
    return re.sub(r'\s+', ' ', str(k).replace("'", '').replace('[', ' ').replace(']', ' ')).strip()


def _row(r):
    return {_norm_key(k): v for k, v in r.items()}


def _blank(v):
    return v is None or (isinstance(v, str) and v.strip() == '')


def _num(v):
    """1234, '1,234', '$1,234', '(1,234)', "'-890.02", '35.0%' (-> 35.0) -> float; blank/unreadable -> None."""
    if _blank(v):
        return None
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lstrip("'").strip()
    neg = s.startswith('(') and s.endswith(')')
    s = s.strip('()').replace('$', '').replace(',', '').replace('%', '').strip()
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def _frac(v):
    """A percentage measure as a fraction: '35.0%' -> 0.35; a bare number is already a fraction."""
    x = _num(v)
    if x is None:
        return None
    return x / 100.0 if isinstance(v, str) and v.strip().endswith('%') else x


_MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']


def _ymd(v):
    """Any date-ish value -> (y, m, d) or None. ISO, 'M/D/YYYY ...', 'September 2026', 'Sep 2026', date objects."""
    if _blank(v):
        return None
    if isinstance(v, (_dt.date, _dt.datetime)):
        return (v.year, v.month, v.day)
    s = str(v).strip()
    m = re.match(r'(\d{4})-(\d{1,2})(?:-(\d{1,2}))?', s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m:
        return (int(m.group(3)), int(m.group(1)), int(m.group(2)))
    m = re.match(r'([A-Za-z]{3})[A-Za-z]*\.?[ -](\d{4})', s)
    if m and m.group(1).lower() in _MONTHS:
        return (int(m.group(2)), _MONTHS.index(m.group(1).lower()) + 1, 1)
    return None


def _ym(v):
    d = _ymd(v)
    return '%04d-%02d' % (d[0], d[1]) if d else None


def _date(v):
    d = _ymd(v)
    return '%04d-%02d-%02d' % d if d else None


def _tpid(r):
    for k in ('Account TPID', 'TPID'):
        x = _num(r.get(k))
        if x is not None:
            return str(int(x))
    return None


def _dax_list(values):
    return ', '.join('"%s"' % str(v).replace('"', '""') for v in values)


def _dax_date(s):
    d = _ymd(s)
    if not d:
        raise ValueError('date must look like YYYY-MM-DD: %r' % (s,))
    return 'DATE(%d, %d, %d)' % d


# --------------------------------------------------------------------------------------------------------------
# 1) M365 Copilot seats
# --------------------------------------------------------------------------------------------------------------
M365_SMB_SUBSEGMENTS = ('MS Elevate SMB EDU', 'MS Elevate SMB Nonprofit', 'SME&C - SMB Commercial',
                        'SME&C - SMB Government', 'SME&C Commercial - SMB Default')

# mandatory: removes the all-up SMB seats that are not keyed by TPID
_M365_SMB_FILTER = ("KEEPFILTERS(FILTER(ALL('Segment'[SubSegment]), NOT 'Segment'[SubSegment] IN {%s}))"
                    % _dax_list(M365_SMB_SUBSEGMENTS))

# report-level filters of the "M365 Copilot" report, date-free
_M365_REPORT_FILTERS = [
    "KEEPFILTERS(FILTER(ALL('Dim_MSXStatus'[MSXStatus]), 'Dim_MSXStatus'[MSXStatus] <> \"Lost\"))",
    "TREATAS({\"Deal Based Pipeline\"}, 'Dim_PipelineCategory'[PipelineCategory])",
    "KEEPFILTERS(FILTER(ALL('Segment'[SubSegment]), 'Segment'[SubSegment] <> \"Non Retail NRO\"))",
    "KEEPFILTERS(FILTER(ALL('Dim_ParentingLevel'[ParentingLevel]), NOT ISBLANK('Dim_ParentingLevel'[ParentingLevel]) && 'Dim_ParentingLevel'[ParentingLevel] <> \"Child\"))",
    # 'Dim_HasConfigurationPlan'[HasConfigurationPlan] = TRUE was dropped from the report and the model on 25 Nov 2026
    "KEEPFILTERS(FILTER(ALL('Segment'[Field Super Summary Segment]), NOT ISBLANK('Segment'[Field Super Summary Segment])))",
    "KEEPFILTERS(FILTER(ALL('Field Geography'[TimeZone]), NOT ISBLANK('Field Geography'[TimeZone]) && NOT 'Field Geography'[TimeZone] IN {\"EMEA HQ\", \"UNKNOWN\"}))",
    # the report says 'Calendar'[FiscalYear] in ('FY26', 'FY27'): previous and current fiscal year, written relative
    "KEEPFILTERS(FILTER(ALL('Calendar'[RelativeFiscalYear]), 'Calendar'[RelativeFiscalYear] IN {-1, 0}))",
]

_M365_COLUMNS = [
    '"Seats", [Actual Seats (Current/Closed Month)]',           # report label: Copilot EOP
    '"EligibleSeats", [Copilot Eligible Seats]',                 # IW + EDU eligible seats (FLW is not included)
    '"Penetration", [M365 Copilot Actual Seats /(IW+EDU CES)]',  # report label: Copilot Penetration (capped at 1)
    '"W2WPaid", [W2W Paid TPID]',                                # 1 when the account is a paid wall-to-wall TPID
    '"W2WOppty50", [W2W Oppty TPID (50%)]',                      # 1 when open W2W opportunity seats reach 50% of eligible
    '"Whitespace", [M365 Copilot Whitespace Seats]',
]


def Q_M365(tpids, report_filters=True):
    """Paid Copilot seats, eligible seats, penetration, paid-W2W flag, open-W2W flag, whitespace seats.

    Rows: at most 1 per TPID. A TPID with no value at all (not a managed account in the model, or excluded by
    the report filters) returns no row. report_filters=False keeps only the mandatory SMB exclusion."""
    f = ["TREATAS({%s}, 'Account'[TPID])" % _ids(tpids), _M365_SMB_FILTER]
    if report_filters:
        f += _M365_REPORT_FILTERS
    return ("EVALUATE\nSUMMARIZECOLUMNS(\n  'Account'[TPID],\n  " + ",\n  ".join(f + _M365_COLUMNS)
            + "\n)\nORDER BY 'Account'[TPID]")


def Q_M365_ASOF():
    """Optional label query: when the seats, eligible-seats and pipeline feeds were last loaded (3 rows)."""
    return ("EVALUATE\nSELECTCOLUMNS(\n  FILTER('DataRefreshTips', 'DataRefreshTips'[Data] IN {\"Copilot EOP\", \"Copilot Eligible Seats\", \"BilledPipeline\"}),\n"
            "  \"Data\", 'DataRefreshTips'[Data],\n  \"ETLDate\", 'DataRefreshTips'[ETLDate]\n)\nORDER BY [Data]")


def parse_m365(rows):
    """-> {tpid: {'s': seats, 'e': eligible seats, 'p': penetration 0..1, 'w': 0/1, 'o': 0/1, 'ws': whitespace}}"""
    out = {}
    for raw in rows or []:
        r = _row(raw)
        t = _tpid(r)
        v = {k: _num(r.get(k)) for k in ('Seats', 'EligibleSeats', 'Penetration', 'W2WPaid', 'W2WOppty50', 'Whitespace')}
        if t is None or all(x is None for x in v.values()):
            continue
        out[t] = {
            's': int(round(v['Seats'] or 0)),
            'e': int(round(v['EligibleSeats'] or 0)),
            'p': round(v['Penetration'] or 0.0, 3),
            'w': 1 if (v['W2WPaid'] or 0) > 0 else 0,
            'o': 1 if (v['W2WOppty50'] or 0) > 0 else 0,
            'ws': int(round(v['Whitespace'] or 0)),
        }
    return out


def parse_m365_asof(rows):
    """-> {'Copilot EOP': 'YYYY-MM-DD', 'Copilot Eligible Seats': ..., 'BilledPipeline': ...}"""
    out = {}
    for raw in rows or []:
        r = _row(raw)
        if not _blank(r.get('Data')):
            out[str(r.get('Data'))] = _date(r.get('ETLDate'))
    return out


# --------------------------------------------------------------------------------------------------------------
# 2) Power BI usage (Azure Data Insights). One query per topic, as the model's instruction rows require.
# --------------------------------------------------------------------------------------------------------------
def Q_PBI_A(tpids, product='Power BI', asof=None):
    """Topic "usage": Power BI monthly active users (rolling 28 days) and the YoY % companion.

    Rows: at most 1 per TPID (no row when the account has no usage for the product).
    asof='YYYY-MM-DD' is for back-testing only: it pins 'Calendar'[Calendar Date] to one snapshot day. It works
    for recent days only (the usage fact holds snapshot days, not every day: when this was written it had each
    of the latest 11 days and sparse anchors before that), and the YoY % companion comes back blank because
    the prior-year snapshot of a past day is no longer in the model: MAU can be back-tested, its YoY cannot."""
    f = ["TREATAS({%s}, 'Account'[TPID])" % _ids(tpids),
         "KEEPFILTERS(TREATAS({%s}, 'Product Master'[Product]))" % _dax_list([product])]
    if asof:
        f.append("TREATAS({%s}, 'Calendar'[Calendar Date])" % _dax_date(asof))
    cols = ['"MAU", [MAU]', '"MAU YoY %", [MAU YoY %]']
    return ("/*AskADIA*/\nEVALUATE\nSUMMARIZECOLUMNS(\n  'Account'[TPID],\n  " + ",\n  ".join(f + cols)
            + "\n)\nORDER BY 'Account'[TPID]")


Q_PBI = Q_PBI_A   # the required half (u, uy); add Q_PBI_B for the nice-to-have CU hours (c, cy)


def Q_PBI_B(tpids, product_flag='Power BI', asof=None):
    """Topic "consumption": Power BI CU hours (rolling 28 days) and the YoY % companion. Nice to have.

    Rows: at most 1 per TPID. asof='YYYY-MM-DD' pins the window end for back-testing; here the YoY % companion
    keeps working, because the capacity fact holds every day."""
    f = ["TREATAS({%s}, 'Account'[TPID])" % _ids(tpids),
         "KEEPFILTERS(TREATAS({%s}, 'Fabric Capacity Units'[Product Flag]))" % _dax_list([product_flag])]
    if asof:
        f.append("TREATAS({%s}, 'Calendar'[Calendar Date])" % _dax_date(asof))
    cols = ['"CU Hours (28d)", [CU Hours (28d)]', '"CU Hours (28d) YoY %", [CU Hours (28d) YoY %]']
    return ("/*AskADIA*/\nEVALUATE\nSUMMARIZECOLUMNS(\n  'Account'[TPID],\n  " + ",\n  ".join(f + cols)
            + "\n)\nORDER BY 'Account'[TPID]")


def Q_PBI_NOTICES():
    """Optional pre-flight the model author asks for: the newest 100 data notices (delays, known issues)."""
    return ("/*AskADIA*/\nEVALUATE\nTOPN(100, '-> Report Notifications', '-> Report Notifications'[Creation Date PST], DESC)\n"
            "ORDER BY '-> Report Notifications'[Creation Date PST] DESC")


def parse_pbi(rows_a, rows_b=None):
    """-> {tpid: {'u': MAU, 'uy': YoY fraction or None, 'c': CU hours or None, 'cy': YoY fraction or None}}

    rows_a = Q_PBI_A rows (required), rows_b = Q_PBI_B rows (optional). An account is "found" when it has MAU;
    an account with CU hours but no MAU row still gets an entry, with u = 0."""
    out = {}
    for raw in rows_a or []:
        r = _row(raw)
        t = _tpid(r)
        u = _num(r.get('MAU'))
        if t is None or u is None:
            continue
        uy = _frac(r.get('MAU YoY %'))      # the model's own companion, never recomputed here
        out[t] = {'u': int(round(u)), 'uy': None if uy is None else round(uy, 3), 'c': None, 'cy': None}
    for raw in rows_b or []:
        r = _row(raw)
        t = _tpid(r)
        c = _num(r.get('CU Hours (28d)'))
        cy = _frac(r.get('CU Hours (28d) YoY %'))
        if t is None or (c is None and cy is None):
            continue
        d = out.setdefault(t, {'u': 0, 'uy': None, 'c': None, 'cy': None})
        d['c'] = None if c is None else int(round(c))
        d['cy'] = None if cy is None else round(cy, 3)
    return out


def parse_pbi_notices(rows, pattern=r'power ?bi|\bMAU\b|\bCU\b|capacity unit|usage'):
    """-> [{'date','report','icm','text','relevant'}], newest first. relevant = Report is 'All' or the text matches."""
    out = []
    for raw in rows or []:
        r = {k.replace('-> Report Notifications ', ''): v for k, v in _row(raw).items()}
        text = str(r.get('Notification') or '').replace('\u00a0', ' ').strip()
        rep = str(r.get('Report') or '')
        out.append({'date': _date(r.get('Creation Date PST')), 'report': rep, 'icm': r.get('IcM'), 'text': text,
                    'relevant': rep.strip().lower() == 'all' or bool(re.search(pattern, text, re.I))})
    return out


# --------------------------------------------------------------------------------------------------------------
# 3) MACC status (MACC Finance)
# --------------------------------------------------------------------------------------------------------------
_MACC_REPORT_FILTER = "KEEPFILTERS(FILTER(ALL('ACR_Fact_Table'[Mid Segment]), 'ACR_Fact_Table'[Mid Segment] <> \"Downstream\"))"
_MACC_NNR_PAGE_FILTERS = [
    "KEEPFILTERS(FILTER(ALL('NNR_Summary'[FY-Q]), NOT 'NNR_Summary'[FY-Q] IN {\"FY00-Q3\", \"FY21-Q3\"}))",
    "KEEPFILTERS(FILTER(ALL('NNR_Summary'[Summary Segment]), NOT ISBLANK('NNR_Summary'[Summary Segment]) && NOT 'NNR_Summary'[Summary Segment] IN {\"SME&C - SMB\", \"Elevate\"}))",
    "KEEPFILTERS(FILTER(ALL('NNR_Summary'[Timezone]), 'NNR_Summary'[Timezone] <> \"0\"))",
]
_MACC_COLUMNS = [
    # TPID Detail: the account's status row for the as-of month (one value per TPID and month in this model)
    '"AsOfMonth", MAX(\'ACR_Fact_Table\'[Fiscal Month])',
    '"MaccAccountStatus", MAX(\'ACR_Fact_Table\'[MACC Account Status])',
    '"MaccRecurrence", MAX(\'ACR_Fact_Table\'[ACR MACC Recurrence])',
    '"MaccDealType", MAX(\'ACR_Fact_Table\'[ACR MACC Deal Type])',
    '"MilestoneMacc", MAX(\'ACR_Fact_Table\'[ACR MACC Milestone])',
    '"ACR", SUM(\'ACR_Fact_Table\'[ACR])',
    # YR1 NNR: the latest MACC deal (by sign date)
    '"SignDate", MAX(\'NNR_Summary\'[Sign Date])',
    '"ContractYear", VAR _sd = MAX(\'NNR_Summary\'[Sign Date]) RETURN CALCULATE(MAX(\'NNR_Summary\'[Current Contract Year]), \'NNR_Summary\'[Sign Date] = _sd)',
    '"HealthFlag", VAR _sd = MAX(\'NNR_Summary\'[Sign Date]) RETURN CALCULATE(MAX(\'NNR_Summary\'[Health Flag]), \'NNR_Summary\'[Sign Date] = _sd)',
    '"NnrDeals", COUNTROWS(\'NNR_Summary\')',
    # active milestone MACC (the one ending last)
    '"MaccEndDate", MAX(\'Milestones\'[MACC End Date])',
    '"MaccTerm", VAR _e = MAX(\'Milestones\'[MACC End Date]) RETURN CALCULATE(MAX(\'Milestones\'[MACC Term]), \'Milestones\'[MACC End Date] = _e)',
]


def Q_MACC(tpids, report_filters=True, asof_month=None):
    """MACC account status for the latest month, the latest MACC deal and the active milestone MACC.

    Rows: at most 1 per TPID (no row when the account is in none of the three tables).
    asof_month='YYYY-MM' is for back-testing only; by default the month is the latest one in the ACR fact."""
    if asof_month:
        d = _ymd(asof_month)
        asof = 'DATE(%d, %d, 1)' % (d[0], d[1])
    else:
        asof = "MAX('ACR_Fact_Table'[Fiscal Month])"
    f = ["TREATAS({%s}, 'Account'[TPID])" % _ids(tpids),
         "TREATAS({_asof}, 'ACR_Fact_Table'[Fiscal Month])",
         "TREATAS({\"Active\"}, 'Milestones'[MACC Status])"]
    if report_filters:
        f += [_MACC_REPORT_FILTER] + _MACC_NNR_PAGE_FILTERS
    return ("DEFINE\n  VAR _asof = " + asof + "\nEVALUATE\nSUMMARIZECOLUMNS(\n  'Account'[TPID],\n  "
            + ",\n  ".join(f + _MACC_COLUMNS) + "\n)\nORDER BY 'Account'[TPID]")


def parse_macc(rows, require_acr=True):
    """-> {tpid: {'s': 'Y'|'N'}} and, for s == 'Y': 'r' New/Renewed, 't' deal type, 'ms' 'Y'|'N' milestone MACC,
    'sd' sign month, 'cy' current contract year, 'h' Healthy/Unhealthy, plus 'end' and 'term' when the account
    has an active milestone MACC.

    An account is "found" when it has a status row for the as-of month. require_acr=True also asks for ACR in
    that month, which is what the stored pull did; False keeps status rows whose ACR is blank."""
    out = {}
    for raw in rows or []:
        r = _row(raw)
        t = _tpid(r)
        status = r.get('MaccAccountStatus')
        if t is None or _blank(status):
            continue            # e.g. a deal in NNR_Summary but no ACR row for the month: status unknown
        if require_acr and _num(r.get('ACR')) is None:
            continue
        if str(status).strip().lower() != 'yes':
            out[t] = {'s': 'N'}
            continue
        d = {'s': 'Y'}
        if not _blank(r.get('MaccRecurrence')):
            d['r'] = str(r.get('MaccRecurrence')).strip()
        if not _blank(r.get('MaccDealType')):
            d['t'] = str(r.get('MaccDealType')).strip()
        d['ms'] = 'Y' if str(r.get('MilestoneMacc') or '').strip().lower() == 'yes' else 'N'
        if _ym(r.get('SignDate')):
            d['sd'] = _ym(r.get('SignDate'))
        cy = _num(r.get('ContractYear'))
        if cy is not None:
            d['cy'] = int(round(cy))
        if not _blank(r.get('HealthFlag')):
            d['h'] = str(r.get('HealthFlag')).strip()
        if _ym(r.get('MaccEndDate')):
            d['end'] = _ym(r.get('MaccEndDate'))
            if not _blank(r.get('MaccTerm')):
                d['term'] = str(r.get('MaccTerm')).strip()
        out[t] = d
    return out


def macc_asof(rows):
    """The as-of month of a Q_MACC pull, 'YYYY-MM' (None when no account had a status row)."""
    for raw in rows or []:
        m = _ym(_row(raw).get('AsOfMonth'))
        if m:
            return m
    return None


# --------------------------------------------------------------------------------------------------------------
# what the recipes depend on (pre-flight: confirm against GetSemanticModelSchema before each pull)
# --------------------------------------------------------------------------------------------------------------
SCHEMA_CHECK = {
    'm365': {
        'model': 'M365 Copilot',
        'workspace': 'Modern Work & Security Reporting',
        'report': 'M365 Copilot',
        'tables': {
            'Account': ['TPID'],
            'Segment': ['SubSegment', 'Field Super Summary Segment'],
            'Field Geography': ['TimeZone'],
            'Calendar': ['RelativeFiscalYear'],
            'Dim_MSXStatus': ['MSXStatus'],
            'Dim_PipelineCategory': ['PipelineCategory'],
            'Dim_ParentingLevel': ['ParentingLevel'],
            'DataRefreshTips': ['Data', 'ETLDate'],                  # Q_M365_ASOF only
        },
        'measures': [
            'Actual Seats (Current/Closed Month)', 'Copilot Eligible Seats', 'M365 Copilot Actual Seats /(IW+EDU CES)',
            'W2W Paid TPID', 'W2W Oppty TPID (50%)', 'M365 Copilot Whitespace Seats',
        ],
        'values': {'Segment[SubSegment]': list(M365_SMB_SUBSEGMENTS) + ['Non Retail NRO']},
    },
    'pbi': {
        'model': 'Azure Data Insights',
        'workspace': 'HelixFabric-Insights',
        'report': None,
        'tables': {
            'Account': ['TPID'],
            'Product Master': ['Product'],
            'Fabric Capacity Units': ['Product Flag'],
            'Calendar': ['Calendar Date'],                            # back-test (asof) only
            '-> Report Notifications': ['Notification', 'Creation Date PST', 'Report', 'IcM'],   # Q_PBI_NOTICES only
            '_COPILOT_INSTRUCTIONS': ['Key', 'Instructions'],         # the model's query rules: workflow, usage, consumption
        },
        'measures': ['MAU', 'MAU YoY %', 'CU Hours (28d)', 'CU Hours (28d) YoY %'],
        'values': {'Product Master[Product]': ['Power BI'], 'Fabric Capacity Units[Product Flag]': ['Power BI']},
    },
    'macc': {
        'model': 'MACC Finance',
        'workspace': 'MACC Finance',
        'report': 'MACC Finance',
        'tables': {
            'Account': ['TPID'],
            'ACR_Fact_Table': ['TPID', 'Fiscal Month', 'MACC Account Status', 'ACR MACC Recurrence', 'ACR MACC Deal Type',
                               'ACR MACC Milestone', 'ACR', 'Mid Segment'],
            'NNR_Summary': ['TPID', 'Sign Date', 'Current Contract Year', 'Health Flag', 'FY-Q', 'Summary Segment', 'Timezone'],
            'Milestones': ['TPID', 'MACC Status', 'MACC End Date', 'MACC Term'],
        },
        'measures': [],
        'values': {'Milestones[MACC Status]': ['Active'], 'ACR_Fact_Table[MACC Account Status]': ['Yes', 'No']},
    },
}


def missing_from_schema(signal, tables, measures):
    """Pre-flight helper. tables = {table name: [column names]} and measures = [measure names] as read from the
    live schema. Returns the list of things the recipe needs that are not there (empty list = good to go)."""
    need = SCHEMA_CHECK[signal]
    miss = []
    for t, cols in need['tables'].items():
        if t not in tables:
            miss.append('table %s' % t)
            continue
        have = set(tables[t] or [])
        miss.extend("column '%s'[%s]" % (t, c) for c in cols if c not in have)
    have_m = set(measures or [])
    miss.extend('measure [%s]' % m for m in need['measures'] if m not in have_m)
    return miss


def schema_check_queries(signal):
    """JMESPath strings for GetSemanticModelSchema(artifactId, queries=[...]): (1) the tables the recipe needs,
    each with its column names, (2) the measures the recipe needs that the model still has."""
    need = SCHEMA_CHECK[signal]
    q = ["schema.Tables[?%s].{Name: Name, Columns: Columns[].Name}" % ' || '.join("Name == '%s'" % t for t in need['tables'])]
    if need['measures']:
        q.append("schema.Tables[].Measures[?%s].Name | []" % ' || '.join("Name == '%s'" % m for m in need['measures']))
    return q


def parse_schema_check(signal, text):
    """text = what the schema tool returned for schema_check_queries(signal) ('--- Query N: ... ---' blocks of
    JSON). Returns the list of missing tables, columns and measures; an empty list means good to go."""
    import json
    dec = json.JSONDecoder()
    blocks = []
    for part in re.split(r'(?m)^--- Query \d+:.*---\s*$', text)[1:]:
        m = re.search(r'[\[{]', part)
        if not m:
            blocks.append(None)
            continue
        try:
            blocks.append(dec.raw_decode(part, m.start())[0])
        except ValueError:
            return ['schema answer unreadable or truncated: ask again with narrower queries']
    need = SCHEMA_CHECK[signal]
    if len(blocks) < (2 if need['measures'] else 1):
        return ['schema answer incomplete: %d of %d query blocks' % (len(blocks), 2 if need['measures'] else 1)]
    tables = {t.get('Name'): (t.get('Columns') or []) for t in (blocks[0] or [])}
    measures = (blocks[1] or []) if need['measures'] else []
    return missing_from_schema(signal, tables, measures)


QUERIES = {'m365': [Q_M365], 'pbi': [Q_PBI_A, Q_PBI_B], 'macc': [Q_MACC]}

"""Power BI helpers for the Microsoft IQ propensity pulls (used inside the tool script, and by the local runner).

num(), ym(), strip_keys()   parsing helpers for the formatted text Power BI returns
tables_from(result)         one list of row dicts per query of an ExecuteQuery call
PBI(tools, log)             resolves models live, checks schemas, runs queries with pacing, throttle handling and caching
"""
import json, csv, io, os, re, time, hashlib, collections

MAX_ROWS = 1000
_dec = json.JSONDecoder()
_MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def num(v):
    """'$1,234' -> 1234.0, '($302,922)' -> -302922.0, '12.5%' -> 12.5, '' / None -> 0.0.
    Large results arrive as CSV text, where a value starting with - + = or @ is prefixed with an apostrophe
    (for example '-99999.99). Without stripping it a negative number would silently read as 0."""
    if v is None or v == '':
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lstrip("'").strip()
    neg = (s.startswith('(') and s.endswith(')')) or s.startswith('-')
    s = s.strip('()').lstrip('-+').replace('$', '').replace(',', '').replace('%', '').strip()
    try:
        x = float(s)
    except Exception:
        return 0.0
    return -x if neg else x


def ym(v):
    """Any month-ish value -> 'YYYY-MM' ('' when unreadable): 10/01/2026, 2026-10-01T.., Oct 2026, FY27-Oct."""
    s = str(v or '').strip().lstrip("'")
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m:
        return '%s-%02d' % (m.group(3), int(m.group(1)))
    m = re.match(r'(\d{4})-(\d{2})', s)
    if m:
        return '%s-%s' % (m.group(1), m.group(2))
    m = re.match(r'([A-Za-z]{3})[a-z]* (\d{4})', s)
    if m and m.group(1).title() in _MON:
        return '%s-%02d' % (m.group(2), _MON.index(m.group(1).title()) + 1)
    m = re.match(r'FY(\d{2})-([A-Za-z]{3})', s)
    if m and m.group(2).title() in _MON:
        mo = _MON.index(m.group(2).title()) + 1
        return '%d-%02d' % (2000 + int(m.group(1)) - (1 if mo >= 7 else 0), mo)
    return ''


def day(v):
    """Date-ish value -> 'YYYY-MM-DD' ('' when unreadable)."""
    s = str(v or '').strip().lstrip("'")
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m:
        return '%s-%02d-%02d' % (m.group(3), int(m.group(1)), int(m.group(2)))
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        return m.group(0)
    return ''


def strip_keys(rows, tables=()):
    """Column names come back as 'Table Column', "'Table'[Column]" or '[measure]'. -> plain column / measure names."""
    tabs = sorted(tables, key=len, reverse=True)
    cache, out = {}, []
    for r in rows or []:
        d = {}
        for k, v in r.items():
            kk = cache.get(k)
            if kk is None:
                kk = k
                m = re.search(r'\[([^\]]+)\]\s*$', k)
                if m:
                    kk = m.group(1)
                else:
                    for t in tabs:
                        if k.startswith(t + ' '):
                            kk = k[len(t) + 1:]
                            break
                cache[k] = kk
            d[kk] = v
        out.append(d)
    return out


def _items(r):
    if getattr(r, 'spilled', False) and getattr(r, 'spill_path', None):
        txt = open(r.spill_path, encoding='utf-8').read()
        try:
            obj = json.loads(txt)
        except Exception:
            return [{'text': txt}]
        if hasattr(obj, 'get') and obj.get('content') is not None:
            return obj.get('content')
        if isinstance(obj, list):
            return obj
        return [{'text': txt}]
    raw = getattr(r, 'raw', None)
    items = raw.get('content') if hasattr(raw, 'get') else None
    if items is None:
        items = getattr(r, 'content', None)
    return items or []


def text_of(r):
    """All text of a tool result (also when the runtime saved a large result to a file)."""
    parts = []
    for it in _items(r):
        if hasattr(it, 'get'):
            if isinstance(it.get('text'), str):
                parts.append(it.get('text'))
            elif it.get('resource') is not None and isinstance(it.get('resource').get('text'), str):
                parts.append(it.get('resource').get('text'))
    if not parts and isinstance(getattr(r, 'text', None), str):
        parts.append(r.text)
    return '\n'.join(parts)


def tables_from(r):
    """Result of one ExecuteQuery call -> (tables, errors). A table is a list of row dicts.
    A large result arrives as a 'preview' text item followed by a CSV resource item: they collapse into one table.
    Other text items (query suggestions, notes) are ignored."""
    blocks, errs = [], []
    for it in _items(r):
        if not hasattr(it, 'get'):
            continue
        res = it.get('resource')
        if res is not None and isinstance(res.get('text'), str):
            rows = [dict(x) for x in csv.DictReader(io.StringIO(res.get('text')))]
            if blocks and blocks[-1] is None:
                blocks[-1] = rows
            else:
                blocks.append(rows)
            continue
        txt = it.get('text')
        if not isinstance(txt, str):
            continue
        i = 0
        while i < len(txt):
            while i < len(txt) and txt[i] in ' \r\n\t':
                i += 1
            if i >= len(txt) or txt[i] != '{':
                break
            try:
                obj, j = _dec.raw_decode(txt, i)
            except Exception:
                break
            i = j
            if not hasattr(obj, 'get'):
                continue
            er = obj.get('executionResult')
            if hasattr(er, 'get'):
                if er.get('error'):
                    errs.append(str(er.get('error'))[:600]); blocks.append([]); continue
                rows = []
                for t in er.get('tables', []) or []:
                    cols = [c['name'] for c in t['columns']]
                    rows.extend(dict(zip(cols, rr)) for rr in t['rows'])
                blocks.append(rows)
            elif isinstance(er, str):
                blocks.append(None)  # preview: the CSV resource that follows fills it
            elif obj.get('error') or obj.get('errorMessage'):
                errs.append(json.dumps(obj)[:600]); blocks.append([])
    return [b if b is not None else [] for b in blocks], errs


def fingerprint(ids):
    """Short, stable fingerprint of a list of ids, used only to name cache files (not a security use)."""
    return hashlib.md5(','.join(str(x) for x in ids).encode('utf-8'), usedforsecurity=False).hexdigest()[:8]


class Throttled(Exception):
    """Power BI refused twice with a rate limit: stop the step, keep what is cached, try again later."""


class Paused(Exception):
    """This call of the script has used its time: stop cleanly, the next call continues from the cache."""


BUDGET_MSG = "this call used the script runner's time for tool calls: run again with the same arguments to continue (finished work is kept)"


def is_budget(e):
    """True for the script runner's own 'budget for tool calls is spent' refusal (about ten minutes of tool time per run)."""
    return 'budget for tool calls' in str(e)


PBI_SERVERS = ('pbi_fabricaihub', 'powerbi', 'pbi')              # tool-server names the Power BI tools are known under
PEOPLE_SERVERS = ('me_profile_deferred', 'me_profile')          # and the directory tools


def pick(tools, servers, name):
    """The tool `name` from the first of these servers that this session has."""
    last = None
    for sv in servers:
        try:
            fn = getattr(getattr(tools, sv), name)
            if fn is not None:
                return fn
        except Exception as e:
            last = e
    raise RuntimeError('The tool %s is not available in this session under %s (%s). Load it first, or pass the name of its tool server.'
                       % (name, ' or '.join(servers), str(last)[:120] if last else 'not found'))


class PBI(object):
    """Runs Power BI calls one at a time, with a pause between calls.
    When Power BI says it is rate-limited the call is repeated once after a wait; a second refusal stops the step
    (Throttled) so the run can be resumed later: finished chunks are cached on disk and never asked for again."""

    def __init__(self, tools, log=None, pause=3, wait=90, server=None):
        self.tools, self.log, self.pause, self.wait = tools, log, pause, wait
        self.servers = ([server] if server else []) + [x for x in PBI_SERVERS if x != server]
        self.calls, self.seconds = 0, 0.0
        self.deadline = None      # epoch seconds: no new call is started after it

    def _call(self, fn, **kw):
        """Every tool call goes through here: no call starts after the deadline, and the runner's own time limit
        becomes a clean pause instead of an error."""
        if self.deadline and time.time() > self.deadline:
            raise Paused('time for this call is used: run again with the same arguments to continue (finished work is kept)')
        t = time.time()
        try:
            r = fn(**kw)
        except Exception as e:
            if is_budget(e):
                raise Paused(BUDGET_MSG)
            raise
        self.calls += 1
        self.seconds += time.time() - t
        return r

    def _say(self, *a):
        if self.log:
            try:
                self.log(*a)
            except Exception:
                self.log = None           # the logger is gone: stop using it, the pull goes on

    # ---- resolving models: always live, by name and workspace ----
    def discover(self, search, name=None, workspace=None, kind='Semantic Model', name_suffix=None):
        """-> (artifact id, name, workspace) of the one artifact that matches, or raises with what was seen."""
        seen = []
        for q in (search, '%s %s' % (search, workspace or '')):
            r = self._call(pick(self.tools, self.servers, 'DiscoverArtifacts'), searchQuery=q.strip(), maxResults=10)
            txt = text_of(r)
            i = txt.find('{')
            try:
                obj = _dec.raw_decode(txt[i:])[0] if i >= 0 else {}
            except Exception:
                obj = {}
            for a in obj.get('artifacts', []) or []:
                seen.append((a.get('Name'), a.get('WorkspaceName'), a.get('ArtifactType')))
                if a.get('ArtifactType') != kind:
                    continue
                if workspace and a.get('WorkspaceName') != workspace:
                    continue
                nm = a.get('Name') or ''
                if (name and nm == name) or (name_suffix and nm.endswith(name_suffix)):
                    return a.get('ArtifactId'), nm, a.get('WorkspaceName')
            time.sleep(1)
        raise RuntimeError('could not find the %s "%s" in workspace "%s". Seen: %s'
                           % (kind.lower(), name or ('*' + (name_suffix or '')), workspace, sorted(set(seen))[:12]))

    def report_model(self, report_id):
        """Report id -> (model id, model name, workspace name), read from the report itself.
        A small report answers in JSON; a large one answers with a text overview that names its model in the header."""
        r = self._call(pick(self.tools, self.servers, 'GetReportMetadata'), reportObjectId=report_id)
        txt = text_of(r)
        m = re.search(r'\*\*Semantic Model\*\*:\s*(.+?)\s*\((?:artifactId:\s*)?`?([0-9a-fA-F-]{36})`?\)', txt)
        if m:
            w = re.search(r'\*\*Workspace\*\*:\s*(.+)', txt)
            return m.group(2), m.group(1).strip(), (w.group(1).strip() if w else None)
        i = txt.find('{')
        obj = _dec.raw_decode(txt[i:])[0] if i >= 0 else {}
        sm, ws = obj.get('SemanticModel') or {}, obj.get('Workspace') or {}
        if not sm.get('Id'):
            raise RuntimeError('the report did not name its semantic model')
        return sm.get('Id'), sm.get('Name'), ws.get('Name')

    def identify(self, ds, tables, measures=()):
        """One schema call that says which model an id points to and whether it still has what the pulls need.
        -> (name, workspace, missing). tables = {table: [columns]}, measures = [names].
        Tables, columns and measures hidden from the schema listing cannot be checked this way: their first query checks them."""
        esc = lambda s: s.replace("'", "\\'")
        q = ["semanticModel.{Id: ArtifactId, Name: Name, Description: Description}",
             "schema.Tables[?%s].{Name: Name, Columns: Columns[].Name}" % ' || '.join("Name == '%s'" % esc(t) for t in tables)]
        if measures:
            q.append("schema.Tables[].Measures[?%s].Name | []" % ' || '.join("Name == '%s'" % esc(m) for m in measures))
        r = self._call(pick(self.tools, self.servers, 'GetSemanticModelSchema'), artifactId=ds, queries=q)
        txt = text_of(r)
        blocks = []
        for part in re.split(r'(?m)^--- Query \d+:.*$', txt)[1:]:
            m = re.search(r'[\[{]', part)
            if not m:
                blocks.append(None); continue
            try:
                blocks.append(_dec.raw_decode(part, m.start())[0])
            except ValueError:
                blocks.append(None)
        if not blocks or not hasattr(blocks[0], 'get'):
            raise RuntimeError('the schema answer could not be read: %s' % txt[:200])
        name = blocks[0].get('Name')
        ws = re.sub(r'^Semantic Model in ', '', blocks[0].get('Description') or '')
        if len(blocks) < 2 or blocks[1] is None:
            return name, ws, ['schema answer unreadable']
        have = {t.get('Name'): set(t.get('Columns') or []) for t in (blocks[1] or []) if hasattr(t, 'get')}
        miss = []
        for t, cols in tables.items():
            if t not in have:
                miss.append('table %s' % t); continue
            miss.extend("column '%s'[%s]" % (t, c) for c in cols if c not in have[t])
        if measures:
            got = set(blocks[2] or []) if len(blocks) > 2 and blocks[2] is not None else set()
            miss.extend('measure [%s]' % m for m in measures if m not in got)
        return name, ws, miss

    # ---- queries ----
    def run(self, ds, queries, max_rows=MAX_ROWS):
        """Up to 4 DAX queries in one call -> a list of tables aligned with `queries`. Raises on a query error."""
        if not 1 <= len(queries) <= 4:
            raise ValueError('run() takes 1 to 4 queries per call, got %d' % len(queries))
        last = None
        for attempt in (1, 2):
            try:
                r = self._call(pick(self.tools, self.servers, 'ExecuteQuery'), artifactId=ds, daxQueries=list(queries), maxRows=max_rows)
                tabs, errs = tables_from(r)
                if errs:
                    raise RuntimeError(errs[0])
                if len(tabs) != len(queries):
                    raise RuntimeError('expected %d result tables, got %d' % (len(queries), len(tabs)))
                time.sleep(self.pause)
                return tabs
            except Paused:
                raise
            except Exception as e:
                last = str(e)
                limited = 'rate-limited' in last.lower() or '429' in last
                if limited and attempt == 1:
                    self._say('Power BI is rate-limited: waiting %ds, then one more try', self.wait)
                    time.sleep(self.wait)
                    continue
                if limited:
                    raise Throttled('Power BI is rate-limited. Run the same step again in a few minutes: finished chunks are kept.')
                raise
        raise RuntimeError(last or 'query failed')

    def run_jobs(self, ds, jobs, cache_dir, per_call=4, max_rows=MAX_ROWS):
        """Several kinds of query against one model, packed into as few calls as possible.
        jobs = [(tag, make_query, ids, chunk)] or [(tag, make_query, ids, chunk, own_cache_dir)]; make_query(list_of_ids) -> DAX.
        -> ({tag: rows}, {tag: [first id of each chunk that still hit the row cap]}).
        Chunks of different jobs travel in the same call (up to per_call queries), so a small scope needs few calls.
        A chunk whose result reaches the row cap is split in two and asked again. Every finished chunk is saved on disk,
        so a rerun never asks for it twice."""
        key = lambda tag, c: '%s_%s_%d_%s.json' % (tag, re.sub(r'[^A-Za-z0-9_.-]+', '-', str(c[0]))[:40], len(c), fingerprint(c))
        rows, capped, pending = collections.OrderedDict(), collections.OrderedDict(), []
        for job in jobs:
            tag, mk, ids, chunk = job[:4]
            d = job[4] if len(job) > 4 else cache_dir
            os.makedirs(d, exist_ok=True)
            rows[tag], capped[tag] = [], []
            ids = list(ids)
            pending.extend((tag, mk, ids[i:i + chunk], d) for i in range(0, len(ids), chunk))
        while pending:
            batch = []
            while pending and len(batch) < per_call:
                tag, mk, c, d = pending.pop(0)
                f = os.path.join(d, key(tag, c))
                kept = None
                if os.path.exists(f):
                    try:
                        kept = json.load(open(f, encoding='utf-8'))
                    except Exception:
                        kept = None     # a half-written file from an interrupted run: ask again
                if isinstance(kept, list):
                    rows[tag].extend(kept)
                    continue
                batch.append((tag, mk, c, d))
            if not batch:
                continue
            try:
                tabs = self.run(ds, [mk(c) for _, mk, c, _ in batch], max_rows=max_rows)
            except (Throttled, Paused):
                raise
            except Exception as e:
                raise RuntimeError('%s [queries: %s]' % (str(e)[:900], ', '.join(b[0] for b in batch)))
            for (tag, mk, c, d), t in zip(batch, tabs):
                if len(t) >= max_rows and len(c) > 1:
                    h = (len(c) + 1) // 2
                    pending = [(tag, mk, c[:h], d), (tag, mk, c[h:], d)] + pending
                    continue
                if len(t) >= max_rows:
                    capped[tag].append(c[0])
                json.dump(t, open(os.path.join(d, key(tag, c)), 'w', encoding='utf-8'))
                rows[tag].extend(t)
            self._say('%s: %d rows so far, %d chunks to go', ' + '.join(sorted({b[0] for b in batch})), sum(len(v) for v in rows.values()), len(pending))
        return rows, capped

    def run_chunked(self, ds, make_query, ids, chunk, cache_dir, tag, per_call=4, max_rows=MAX_ROWS):
        """One kind of query over a list of ids -> (rows, capped). See run_jobs."""
        rows, capped = self.run_jobs(ds, [(tag, make_query, ids, chunk)], cache_dir, per_call, max_rows)
        return rows[tag], capped[tag]

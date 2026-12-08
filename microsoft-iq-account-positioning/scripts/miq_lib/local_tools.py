"""Local runtime for the Microsoft IQ propensity pull: the same steps as the Cowork script runner, run from Python on this machine.

The steps call tools through a `tools` object (tools.pbi_fabricaihub.ExecuteQuery, tools.me_profile_deferred.GetMultipleUsersDetails,
...). LocalTools gives them the same interface, backed by:
  - the Fabric Power BI MCP endpoint (default) or the Power BI REST API (datasets/{id}/executeQueries) for the semantic models, and
  - Microsoft Graph for names, titles, mail addresses and photos (optional),
with a token for the signed-in person (the Windows sign-in, Azure CLI, a browser sign-in, a device code, or a token passed in the
environment: Tokens.TOKEN_VARS). Tokens also serves miq_programs_local.py (MSX).
Exchange mode is the fallback when neither can be called: each query is written to <run>/exchange/pending.json for the
agent to run with its Power BI tool, and read back from <run>/exchange/answers/<id>.json on the next call.
Read only: nothing is written to any source; everything this writes goes under the run folder (and the token cache)."""
import hashlib, json, os, re, subprocess, sys, time

from . import pbi_util as U

CORP_TENANT = '72f988bf-86f1-41af-91ab-2d7cd011db47'
PBI_SCOPE = 'https://analysis.windows.net/powerbi/api/.default'
FABRIC_SCOPE = 'https://api.fabric.microsoft.com/.default'
GRAPH_SCOPE = 'https://graph.microsoft.com/.default'
PBI_API = 'https://api.powerbi.com/v1.0/myorg'
GRAPH_API = 'https://graph.microsoft.com/v1.0'
MCP_URL = 'https://api.fabric.microsoft.com/v1/mcp/powerbi'      # the Power BI MCP endpoint (the server behind powerbi-remote)


class AuthError(Exception):
    """No token could be had for the signed-in person."""


class Result(object):
    """The shape pbi_util reads from a tool call: .raw = {'content': [...]}, and .payload for the directory tools."""

    def __init__(self, content=None, payload=None):
        self.raw = {'content': content or []}
        self.payload = payload
        self.spilled = False


# ------------------------------------------------------------------------------------------------ tokens
class Tokens(object):
    """Tokens for the signed-in person, cached until five minutes before they expire.
    auth = auto | wam | azcli | browser | device | token. auto tries a token passed in the environment (TOKEN_VARS), then the
    Windows sign-in, then Azure CLI for the tenant, then a browser sign-in."""

    TOKEN_VARS = (('analysis.windows.net', 'MIQ_PBI_TOKEN'), ('api.fabric.microsoft.com', 'MIQ_FABRIC_TOKEN'),
                  ('graph.microsoft.com', 'MIQ_GRAPH_TOKEN'), ('crm.dynamics.com', 'MIQ_MSX_TOKEN'))

    def __init__(self, auth='auto', tenant=CORP_TENANT, cache_dir=None, log=None, timeout=600, login_hint=None):
        self.auth, self.tenant, self.log, self.timeout, self.login_hint = auth or 'auto', tenant or CORP_TENANT, log, timeout, login_hint
        self.cache_dir = cache_dir or os.path.join(os.path.expanduser('~'), '.miq-propensity')
        self._tok, self._cred, self.how = {}, None, ''

    def _say(self, *a):
        if self.log:
            self.log(*a)

    def get(self, scope):
        t = self._tok.get(scope)
        if t and t[1] - time.time() > 300:
            return t[0]
        errs = []
        order = {'auto': ('token', 'wam', 'azcli', 'browser'), 'token': ('token',), 'wam': ('wam',), 'azcli': ('azcli',), 'browser': ('browser',),
                 'device': ('device',)}.get(self.auth, ('azcli',))
        for how in order:
            try:
                tok, exp = getattr(self, '_' + how)(scope)
                if tok:
                    self._tok[scope] = (tok, exp)
                    if self.how != how:
                        self._say('signed in with %s for %s', how, scope.split('/')[2])
                    self.how = how
                    return tok
            except Exception as e:
                errs.append('%s: %s' % (how, str(e)[:240]))
        raise AuthError('No token for %s. Tried %s. Sign in with your Microsoft corporate account: install azure-identity-broker for the '
                        'Windows sign-in (--auth wam), run "az login --tenant %s", or use --auth browser.'
                        % (scope, ' | '.join(errs) or 'nothing', self.tenant))

    def _token(self, scope):
        var = next((v for host, v in self.TOKEN_VARS if host in scope), None)
        tok = os.environ.get(var) if var else None
        if not tok:
            raise AuthError('%s not set' % (var or 'no token variable for this scope'))
        return tok, time.time() + 3000

    def _wam(self, scope):
        """Windows single sign-on (the Web Account Manager broker) with the account signed in to Windows: silent on a
        Microsoft-joined machine. Needs `pip install azure-identity-broker` (or MIQ_PYDEPS pointing at a folder that holds it)."""
        if os.name != 'nt':
            raise AuthError('Windows only')
        if getattr(self, '_wcred', None) is None:
            extra = os.environ.get('MIQ_PYDEPS')
            if extra and os.path.isdir(extra) and extra not in sys.path:
                sys.path.insert(0, extra)
            import azure.identity
            if extra:
                p = os.path.join(extra, 'azure', 'identity')       # a --target install: let azure.identity find its broker module
                if os.path.isdir(p) and p not in list(azure.identity.__path__):
                    azure.identity.__path__.append(p)
            try:
                from azure.identity.broker import InteractiveBrowserBrokerCredential
            except ImportError:
                raise AuthError('the broker is not installed (pip install azure-identity-broker)')
            import ctypes
            hwnd = ctypes.windll.kernel32.GetConsoleWindow() or ctypes.windll.user32.GetForegroundWindow()
            self._wcred = InteractiveBrowserBrokerCredential(parent_window_handle=hwnd, use_default_broker_account=True, tenant_id=self.tenant,
                                                             timeout=self.timeout)
        t = self._wcred.get_token(scope)
        return t.token, t.expires_on

    def _azcli(self, scope):
        res = scope.replace('/.default', '')
        az = 'az.cmd' if os.name == 'nt' else 'az'
        r = subprocess.run([az, 'account', 'get-access-token', '--resource', res, '--tenant', self.tenant, '-o', 'json'],
                           capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise AuthError((r.stderr or r.stdout or 'az failed').strip().splitlines()[-1] if (r.stderr or r.stdout) else 'az failed')
        d = json.loads(r.stdout)
        exp = d.get('expires_on') or 0
        try:
            exp = float(exp)
        except Exception:
            exp = time.time() + 3000
        return d['accessToken'], exp or time.time() + 3000

    def _credential(self, device=False):
        if self._cred is not None:
            return self._cred
        from azure.identity import InteractiveBrowserCredential, DeviceCodeCredential, TokenCachePersistenceOptions, AuthenticationRecord
        os.makedirs(self.cache_dir, exist_ok=True)
        rec_file = os.path.join(self.cache_dir, 'auth_record.json')
        rec = None
        if os.path.exists(rec_file):
            try:
                rec = AuthenticationRecord.deserialize(open(rec_file, encoding='utf-8').read())
            except Exception:
                rec = None
        try:
            cache = TokenCachePersistenceOptions(name='miq-propensity')
        except Exception:
            cache = None
        kw = dict(tenant_id=self.tenant, authentication_record=rec)
        Cls = DeviceCodeCredential if device else InteractiveBrowserCredential
        if not device and self.login_hint:
            kw['login_hint'] = self.login_hint          # pre-selects the account: with single sign-on the page can finish on its own
        cred = None
        if cache is not None:
            try:
                cred = Cls(timeout=self.timeout, cache_persistence_options=cache, **kw)
                if rec is None:
                    self._say('a browser window (or a device code) asks you to sign in with your Microsoft corporate account')
                    rec = cred.authenticate(scopes=[PBI_SCOPE])
            except Exception as e:
                if not re.search(r'persist|encrypt|keyring|libsecret|msal.extensions|msal_extensions', str(e), re.I):
                    raise
                self._say('the encrypted token cache is not available here (%s): the sign-in lasts for this run only', str(e)[:120])
                cred = None
        if cred is None:
            cred = Cls(timeout=self.timeout, **kw)
            if rec is None:
                self._say('a browser window (or a device code) asks you to sign in with your Microsoft corporate account')
                rec = cred.authenticate(scopes=[PBI_SCOPE])
        if rec is not None and not os.path.exists(rec_file):
            try:
                open(rec_file, 'w', encoding='utf-8').write(rec.serialize())
            except Exception:
                pass
        self._cred = cred
        return cred

    def _browser(self, scope):
        t = self._credential().get_token(scope)
        return t.token, t.expires_on

    def _device(self, scope):
        t = self._credential(device=True).get_token(scope)
        return t.token, t.expires_on


# ------------------------------------------------------------------------------------------------ HTTP
def _http(method, url, token, body=None, timeout=180, raw=False):
    import requests
    h = {'Authorization': 'Bearer ' + token}
    if body is not None:
        h['Content-Type'] = 'application/json'
    r = requests.request(method, url, headers=h, data=json.dumps(body) if body is not None else None, timeout=timeout)
    if raw:
        return r
    try:
        js = r.json() if r.content else {}
    except Exception:
        js = {'text': r.text[:2000]}
    return r.status_code, js, r.headers


def _rest_error(js):
    e = (js or {}).get('error') or {}
    det = e.get('pbi.error') or {}
    parts = [e.get('code') or '', e.get('message') or '']
    for d in det.get('details') or []:
        v = (d.get('detail') or {}).get('value') if isinstance(d.get('detail'), dict) else d.get('detail')
        if v:
            parts.append(str(v))
    return ' '.join(p for p in parts if p)[:900] or json.dumps(js)[:900]


def rest_tables(js):
    """REST executeQueries answer -> (list of rows as dicts, error text or '')."""
    res = (js or {}).get('results') or []
    if not res:
        return [], _rest_error(js) if (js or {}).get('error') else 'no results in the answer'
    r0 = res[0]
    if r0.get('error'):
        return [], _rest_error(r0)
    rows = []
    for t in r0.get('tables') or []:
        if t.get('error'):
            return [], _rest_error(t)
        rows.extend(t.get('rows') or [])
    return rows, ''


def as_execution_result(rows, error=''):
    """Rows as dicts -> one MCP-style content item that pbi_util.tables_from() reads."""
    if error:
        return {'type': 'text', 'text': json.dumps({'executionResult': {'error': error}})}
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    return {'type': 'text', 'text': json.dumps({'executionResult': {'tables': [{'columns': [{'name': c} for c in cols],
                                                                               'rows': [[r.get(c) for c in cols] for r in rows]}]}})}


# ------------------------------------------------------------------------------------------------ Power BI tools
class PbiRest(object):
    """ExecuteQuery over the Power BI REST API. Up to four DAX queries per call, as the tool server allows, sent one by one."""

    def __init__(self, tokens, log=None):
        self.tokens, self.log = tokens, log
        self.calls = 0

    def query(self, ds, dax, tries=3):
        for k in range(tries):
            code, js, hd = _http('POST', '%s/datasets/%s/executeQueries' % (PBI_API, ds), self.tokens.get(PBI_SCOPE),
                                 {'queries': [{'query': dax}], 'serializerSettings': {'includeNulls': True}})
            self.calls += 1
            if code == 200:
                return rest_tables(js)
            if code == 429:
                raise RuntimeError('429 rate-limited (retry after %s s)' % hd.get('Retry-After', '?'))
            if code == 401 and k == 0:
                self.tokens._tok.pop(PBI_SCOPE, None)          # an expired token: ask once more
                continue
            if code in (500, 502, 503, 504) and k < tries - 1:
                time.sleep(10 * (k + 1))
                continue
            msg = _rest_error(js)
            if code in (401, 403):
                raise RuntimeError('Power BI refused the query (%d): %s. You need Build permission on this semantic model, and the tenant must allow '
                                   'the Execute Queries REST API. Otherwise use --mode exchange.' % (code, msg))
            return [], '%d %s' % (code, msg)
        return [], 'no answer after %d tries' % tries

    def ExecuteQuery(self, artifactId, daxQueries, maxRows=U.MAX_ROWS, **_):
        content = []
        for q in daxQueries:
            rows, err = self.query(artifactId, q)
            content.append(as_execution_result(rows[:maxRows] if maxRows else rows, err))     # the same row cap as the tool server
        return Result(content)

    def DiscoverArtifacts(self, searchQuery='', maxResults=10, **_):
        raise RuntimeError('artifact search is not available over the REST API')


class PbiMcp(object):
    """The Power BI tools of the Fabric MCP endpoint (the server behind the powerbi-remote MCP server and the Cowork Power BI tools),
    called over HTTP as the signed-in person. Read access to a semantic model is enough, as in Cowork. Answers come back in the
    shape pbi_util already reads (text items with executionResult JSON; a CSV resource for large results)."""

    def __init__(self, tokens, log=None, url=MCP_URL):
        self.tokens, self.log, self.url = tokens, log, url
        self.calls, self._id, self._ready = 0, 0, False

    def _headers(self):
        return {'Authorization': 'Bearer ' + self.tokens.get(FABRIC_SCOPE), 'Content-Type': 'application/json',
                'Accept': 'application/json, text/event-stream', 'X-Variants': 'Fabric.Routing.LargeModelJMESPath'}

    @staticmethod
    def _message(r, want_id):
        """One JSON-RPC answer from a JSON body or a server-sent event stream."""
        if 'text/event-stream' in (r.headers.get('content-type') or ''):
            msgs = []
            for line in r.text.splitlines():
                if line.startswith('data:'):
                    try:
                        msgs.append(json.loads(line[5:].strip()))
                    except Exception:
                        pass
            for m in msgs:
                if isinstance(m, dict) and m.get('id') == want_id:
                    return m
            return msgs[-1] if msgs else {}
        return r.json() if r.content else {}

    def _post(self, body, notify=False, tries=3):
        import requests
        for k in range(tries):
            try:
                r = requests.post(self.url, headers=self._headers(), data=json.dumps(body), timeout=900)
            except requests.exceptions.RequestException as e:
                if k < tries - 1:
                    time.sleep(10 * (k + 1)); continue
                raise RuntimeError('the Power BI MCP endpoint did not answer: %s' % str(e)[:300])
            if r.status_code == 401 and k == 0:
                self.tokens._tok.pop(FABRIC_SCOPE, None)            # an expired token: ask once more
                continue
            if r.status_code == 429:
                raise RuntimeError('429 rate-limited (retry after %s s)' % r.headers.get('Retry-After', '?'))
            if r.status_code in (500, 502, 503, 504) and k < tries - 1:
                time.sleep(10 * (k + 1)); continue
            if r.status_code >= 400:
                raise RuntimeError('the Power BI MCP endpoint answered %d: %s' % (r.status_code, r.text[:400]))
            return {} if notify else self._message(r, body.get('id'))
        raise RuntimeError('no answer from the Power BI MCP endpoint')

    def _init(self):
        if self._ready:
            return
        self._post({'jsonrpc': '2.0', 'id': 0, 'method': 'initialize',
                    'params': {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'microsoft-iq-propensity-builder', 'version': '1'}}})
        try:
            self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, notify=True)
        except Exception:
            pass
        self._ready = True

    def call(self, name, args):
        self._init()
        self._id += 1
        msg = self._post({'jsonrpc': '2.0', 'id': self._id, 'method': 'tools/call', 'params': {'name': name, 'arguments': args}})
        self.calls += 1
        if msg.get('error'):
            raise RuntimeError('%s failed: %s' % (name, json.dumps(msg['error'])[:600]))
        res = msg.get('result') or {}
        content = res.get('content') or []
        if res.get('isError'):
            txt = ' '.join(c.get('text', '') for c in content if isinstance(c, dict))[:700]
            if re.search(r'throttl|too many requests|rate.?limit', txt, re.I):
                raise RuntimeError('429 rate-limited: ' + txt)
            raise RuntimeError('%s failed: %s' % (name, txt))
        return Result(content)

    def ExecuteQuery(self, artifactId, daxQueries, maxRows=U.MAX_ROWS, **_):
        return self.call('ExecuteQuery', {'artifactId': artifactId, 'daxQueries': list(daxQueries), 'maxRows': maxRows})

    def GetSemanticModelSchema(self, artifactId, **_):
        return self.call('GetSemanticModelSchema', {'artifactId': artifactId})

    def GetReportMetadata(self, reportObjectId, **_):
        return self.call('GetReportMetadata', {'reportObjectId': reportObjectId})

    def DiscoverArtifacts(self, searchQuery='', maxResults=10, **_):
        raise RuntimeError('artifact search is not offered by the Power BI MCP endpoint')


class PbiExchange(object):
    """ExecuteQuery through the agent: the query is written to <run>/exchange/pending.json and the call pauses; the agent runs it
    with its Power BI tool and saves the tool's answer as <run>/exchange/answers/<id>.json; the next call reads it."""

    def __init__(self, run):
        self.dir = os.path.join(run, 'exchange')
        self.ans = os.path.join(self.dir, 'answers')
        os.makedirs(self.ans, exist_ok=True)

    @staticmethod
    def key(ds, queries, max_rows):
        return hashlib.sha1(json.dumps([ds, list(queries), max_rows]).encode('utf-8')).hexdigest()[:16]

    def ExecuteQuery(self, artifactId, daxQueries, maxRows=U.MAX_ROWS, **_):
        k = self.key(artifactId, daxQueries, maxRows)
        f = os.path.join(self.ans, k + '.json')
        if os.path.exists(f):
            txt = open(f, encoding='utf-8').read()
            try:
                obj = json.loads(txt)
            except Exception:
                obj = None
            if isinstance(obj, dict) and obj.get('results'):                    # a REST-style answer
                return Result([as_execution_result(*rest_tables({'results': [x]})) for x in obj['results']])
            if isinstance(obj, dict) and obj.get('content'):                    # a saved tool result
                return Result(obj['content'])
            return Result([{'type': 'text', 'text': txt}])                      # the tool's text, as returned
        json.dump({'id': k, 'artifactId': artifactId, 'daxQueries': list(daxQueries), 'maxRows': maxRows,
                   'answerFile': f, 'how': 'Run the Power BI ExecuteQuery tool with artifactId, daxQueries and maxRows exactly as given, '
                                           'save its full text answer to answerFile, then run the pull again with the same arguments.'},
                  open(os.path.join(self.dir, 'pending.json'), 'w', encoding='utf-8'), indent=1)
        raise U.Paused('waiting for the agent to run one Power BI query: see %s' % os.path.join(self.dir, 'pending.json'))

    def DiscoverArtifacts(self, searchQuery='', maxResults=10, **_):
        raise RuntimeError('artifact search is not available in exchange mode')


# ------------------------------------------------------------------------------------------------ directory tools (Microsoft Graph)
class Directory(object):
    def __init__(self, tokens, log=None):
        self.tokens, self.log = tokens, log

    def GetMultipleUsersDetails(self, user_ids=(), **_):
        tok = self.tokens.get(GRAPH_SCOPE)
        out = []
        ids = list(user_ids or [])
        for i in range(0, len(ids), 20):
            reqs = [{'id': str(n), 'method': 'GET', 'url': '/users/%s?$select=displayName,jobTitle,mail,userPrincipalName' % u}
                    for n, u in enumerate(ids[i:i + 20])]
            code, js, _ = _http('POST', GRAPH_API + '/$batch', tok, {'requests': reqs})
            if code != 200:
                raise RuntimeError('Graph batch failed (%d): %s' % (code, json.dumps(js)[:300]))
            for r in js.get('responses') or []:
                if r.get('status') == 200 and isinstance(r.get('body'), dict):
                    out.append(r['body'])
        return Result([{'type': 'text', 'text': json.dumps({'value': out})}], payload={'value': out})

    def GetProfilePhotos(self, user_ids=(), size='96x96', output_directory='.', **_):
        tok = self.tokens.get(GRAPH_SCOPE)
        os.makedirs(output_directory, exist_ok=True)
        lines = []
        for u in user_ids or []:
            r = _http('GET', '%s/users/%s/photos/%s/$value' % (GRAPH_API, u, size), tok, raw=True, timeout=60)
            if r.status_code == 200 and r.content:
                f = os.path.join(output_directory, u.split('@')[0].lower() + '.jpg')
                open(f, 'wb').write(r.content)
                lines.append('%s: %s' % (u, f))
            else:
                lines.append('%s: returned %d' % (u, r.status_code))
        txt = '\n'.join(lines)
        return Result([{'type': 'text', 'text': txt}], payload=txt)

    def SearchPeople(self, query='', **_):
        tok = self.tokens.get(GRAPH_SCOPE)
        code, js, _ = _http('GET', "%s/users?$top=10&$select=displayName,jobTitle,mail,userPrincipalName&$filter=startswith(displayName,'%s')"
                            % (GRAPH_API, query.replace("'", "''")), tok)
        vals = js.get('value') or []
        return Result([{'type': 'text', 'text': json.dumps({'value': vals})}], payload={'value': vals})


class NoDirectory(object):
    def __getattr__(self, name):
        def fn(**_):
            raise RuntimeError('the directory is not read in this run (--no-directory)')
        return fn


class LocalTools(object):
    """The `tools` object the steps expect, for this machine."""

    def __init__(self, run, mode='rest', auth='auto', tenant=CORP_TENANT, directory=True, log=None, login_hint=None, auth_timeout=600):
        self.tokens = Tokens(auth, tenant, log=log, timeout=auth_timeout, login_hint=login_hint)
        self.pbi_fabricaihub = PbiExchange(run) if mode == 'exchange' else PbiRest(self.tokens, log) if mode == 'rest' else PbiMcp(self.tokens, log)
        self.me_profile_deferred = Directory(self.tokens, log) if (directory and mode != 'exchange') else NoDirectory()


# ------------------------------------------------------------------------------------------------ model checks without the schema tool
class LocalPBI(U.PBI):
    """pbi_util.PBI for this machine. The REST API exposes neither the model's name and workspace to people who are not members of
    its workspace nor the schema listing the tool server returns, so: the documented id is used, and the schema is checked with the
    DAX INFO.VIEW functions (when they answer). Every query result is checked as usual."""

    def __init__(self, tools, log=None, models=None, mode='rest', **kw):
        U.PBI.__init__(self, tools, log, server='pbi_fabricaihub', **kw)
        self.models, self.mode = models or {}, mode
        self.note = ('documented id; not checked in exchange mode: the first query checks it' if mode == 'exchange'
                     else 'documented id; schema checked with INFO.VIEW over the REST API, name and workspace not visible there')

    def _known(self, ds):
        for m in self.models.values():
            if m.get('known') == ds:
                return m
        return {}

    def report_model(self, report_id):
        for m in self.models.values():
            if m.get('report') == report_id:
                return m['known'], m.get('name') or m.get('name_suffix'), m['workspace']
        raise RuntimeError('unknown report')

    def discover(self, search, name=None, workspace=None, kind='Semantic Model', name_suffix=None):
        raise RuntimeError('the model search is not available on this machine: the documented id is used')

    def identify(self, ds, tables, measures=()):
        m = self._known(ds)
        name = m.get('name') or m.get('name_suffix') or ''
        ws = m.get('workspace') or ''
        if self.mode == 'exchange':
            return name, ws, ['schema answer unreadable']
        api = self.tools.pbi_fabricaihub
        cols, err = api.query(ds, 'EVALUATE SELECTCOLUMNS(INFO.VIEW.COLUMNS(), "t", [Table], "c", [Name])')
        if err:
            if self.log:
                self.log('schema check skipped for %s (INFO.VIEW not answered: %s); the first query checks it', name, err[:160])
            rows, err2 = api.query(ds, 'EVALUATE ROW("ok", 1)')
            if err2:
                raise RuntimeError('the semantic model %s does not answer: %s' % (ds, err2[:300]))
            return name, ws, ['schema answer unreadable']
        have = {}
        for r in U.strip_keys(cols):
            have.setdefault(r.get('t'), set()).add(r.get('c'))
        got = set()
        if measures:
            ms_, err = api.query(ds, 'EVALUATE SELECTCOLUMNS(INFO.VIEW.MEASURES(), "m", [Name])')
            got = {r.get('m') for r in U.strip_keys(ms_)} if not err else set(measures)
        return name, ws, schema_gaps(have, got, tables, measures, self.log, name)


def _dq(xs):
    return ', '.join('"%s"' % str(x).replace('"', '""') for x in xs)


class McpPBI(LocalPBI):
    """pbi_util.PBI over the Power BI MCP endpoint. Each source is confirmed live as in Cowork: the model's own name and workspace
    come back with every query answer, and the schema is checked with a filtered DAX INFO.VIEW query (the endpoint's schema tool
    takes no filter, and the full schema of a large model is too big to read). Reports resolve through GetReportMetadata."""

    def __init__(self, tools, log=None, models=None, **kw):
        LocalPBI.__init__(self, tools, log, models=models, mode='mcp', **kw)
        self.note = 'checked live over the Power BI MCP endpoint'

    def report_model(self, report_id):
        try:
            return U.PBI.report_model(self, report_id)
        except (U.Paused, U.Throttled):
            raise
        except Exception as e:
            if self.log:
                self.log('report %s not read (%s): the documented model id is checked instead', report_id, str(e)[:120])
            return LocalPBI.report_model(self, report_id)

    def identify(self, ds, tables, measures=()):
        qs = ['EVALUATE FILTER(SELECTCOLUMNS(INFO.VIEW.COLUMNS(), "t", [Table], "c", [Name]), [t] IN {%s})' % _dq(tables.keys())]
        if measures:
            qs.append('EVALUATE FILTER(SELECTCOLUMNS(INFO.VIEW.MEASURES(), "m", [Name]), [m] IN {%s})' % _dq(measures))
        r = self._call(U.pick(self.tools, self.servers, 'ExecuteQuery'), artifactId=ds, daxQueries=qs, maxRows=U.MAX_ROWS)
        name, ws = None, None
        dec = json.JSONDecoder()
        for it in U._items(r):
            txt = it.get('text') if hasattr(it, 'get') else None
            i = txt.find('{') if isinstance(txt, str) else -1
            while i >= 0 and name is None:
                try:
                    obj, j = dec.raw_decode(txt, i)
                except Exception:
                    break
                sm = obj.get('semanticModel') if hasattr(obj, 'get') else None
                if hasattr(sm, 'get') and sm.get('Name'):
                    name = sm.get('Name')
                    ws = re.sub(r'^Semantic Model in ', '', sm.get('Description') or '')
                i = txt.find('{', j)
        tabs, errs = U.tables_from(r)
        if name is None:            # no model block in the answer: fall back to the documented name, and say so in the log
            m = self._known(ds)
            name, ws = m.get('name') or m.get('name_suffix') or '', m.get('workspace') or ''
            if self.log:
                self.log('the answer for %s carried no model name: the documented name is used', ds)
        if errs or len(tabs) < len(qs):
            if self.log:
                self.log('schema check skipped for %s (INFO.VIEW not answered: %s); the first query checks it', name, (errs or ['no table'])[0][:160])
            return name, ws, ['schema answer unreadable']
        have = {}
        for row in U.strip_keys(tabs[0]):
            have.setdefault(row.get('t'), set()).add(row.get('c'))
        got = {row.get('m') for row in U.strip_keys(tabs[1])} if measures else set()
        return name, ws, schema_gaps(have, got, tables, measures, self.log, name)


def schema_gaps(have, got, tables, measures, log=None, model=''):
    """What the pulls need that the model does not have. DAX ignores the case of names, so a name that differs only in case is not a
    gap; it is logged, because a parser that reads result columns by name must then match them without regard to case."""
    low = {str(t).lower(): {str(c).lower(): c for c in cs} for t, cs in have.items()}
    tnames = {str(t).lower(): t for t in have}
    miss, case = [], []
    for t, cs in tables.items():
        lt = low.get(str(t).lower())
        if lt is None:
            miss.append('table %s' % t)
            continue
        if tnames[str(t).lower()] != t:
            case.append('table %s is %s' % (t, tnames[str(t).lower()]))
        for c in cs:
            real = lt.get(str(c).lower())
            if real is None:
                miss.append("column '%s'[%s]" % (t, c))
            elif real != c:
                case.append("'%s'[%s] is [%s]" % (t, c, real))
    if measures:
        gl = {str(x).lower(): x for x in got}
        for x in measures:
            real = gl.get(str(x).lower())
            if real is None:
                miss.append('measure [%s]' % x)
            elif real != x:
                case.append('[%s] is [%s]' % (x, real))
    if case and log:
        log('%s: names that differ only in letter case (DAX ignores case): %s', model, '; '.join(case)[:400])
    return miss

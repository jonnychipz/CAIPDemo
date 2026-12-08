#!/usr/bin/env python3
"""Trusted Agents 3D Experience: consolidated doctor, static verifier, and headless Playwright smoke test.

Combines health/integrity checks (--doctor) with full headless Chromium Playwright verification of a built
3D Experience HTML file, including all Ignite vNext checks:
  1. Enterprise orgTag pills visible on the `team` beat (Business, Engineering, Data, Security, Quality & Risk, Executive)
  2. <Customer> IQ Business Plugin visible on `a2-iq` (4 IQs + Business Plugin card + Powered by Microsoft IQ badge)
  3. N×M rewiring Before/After interactive tabs working on `a2-toolbox` (spaghetti SVG, 4 failure cards, switch-back CTA)
  4. Realistic duration >= 15 seconds and zero "6 seconds" on `a2-ask` / `a2-meaning`
  5. Revised Act 2 order: `a2-plugin` appears before `a2-ask` (and `a2-meaning`) in every lens containing them
  6. Customer-safe: zero internal-only words (account planning, commercials, compete fields, internal programs,
     retired hosting names, "trust dies") anywhere in data or rendered screens
  7. The built-in Microsoft Learn drawer: `#learnBtn` opens it on the active act (Opening, Act 2, 3, 4, 7) at 1600x900 and
     1280x720 with the active section expanded, 0 clipped sections, 0 right-edge overflow, a tailored Recommended filter
     (focus sections + recommended items), multi-select and a clean close
  8. The voice-over: the narration script (one segment per beat for the default lens, keyed <beatId>|<lens>|0) is in the
     page and customer-safe; only Ava and Andrew narrate; the player loads it (TAVoice.qa()), every narrator's recorded
     clips are counted (the summary reports the recorded narrators), and the first beat's source is a recording, the
     chosen narrator's natural voice or captions, never a robotic one

Usage:
  python -B scripts/ta3dx_verify.py --doctor
  python -B scripts/ta3dx_verify.py out/<slug>-trusted-agents-3d-experience.html [--quick] [--shots dir] [--lens full]

Exit codes: 0 = pass (or browser skipped with "skipped": true), 1 = fail, 3 = skill folder not whole.
"""
import argparse
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ta3dx_build as tb  # noqa: E402
import ta3dx_safe as safelib  # noqa: E402

EXPECTED_ORG_TAGS = {'Business', 'Engineering', 'Data', 'Security', 'Quality & Risk', 'Executive'}
# with --quick --shots: the beats a reviewer looks at first
QUICK_SHOTS = ('title', 'decision', 'a2-iq', 'a2-bplugin', 'a2-toolbox', 'a2-ask', 'a4-approve', 'a4-policy', 'a5-teams', 'friday')


def run_doctor():
    ok, problems, marks = tb.asset_report()
    fr = tb.folder_report()
    problems = list(problems)
    if tb._IMPORT_PROBLEM:
        problems.append(tb._IMPORT_PROBLEM)
    problems += [f'{m} is missing' for m in fr['missing'] if m in tb.RUN_FILES and f'{m} is missing' not in problems]
    if problems:
        print(json.dumps(tb.not_whole(problems, fr), indent=1, ensure_ascii=False))
        return 3
    print(json.dumps(tb.doctor(marks, fr), indent=1, ensure_ascii=False))
    return 0


def static_vnext_checks(html_text, data):
    """Static checks on built HTML and embedded x3d-data JSON."""
    errors, warnings, checks = [], [], {}

    # Customer safety: zero internal-only words anywhere on the page (the verified engine and inline images are skipped)
    eng = open(os.path.join(tb.ASSETS, 'engine.min.js'), encoding='utf-8').read().replace('</script', '<\\/script')
    found = safelib.scan_page(html_text, skip=[eng])
    checks['customerSafe'] = not found
    checks['internalTerms'] = found
    for b in found:
        errors.append(f'page carries internal-only wording: {b}')

    # Check revised Act 2 order: a2-iq -> a2-bplugin -> a2-toolbox -> a2-plugin -> a2-ask -> a2-meaning -> a2-reason
    beats = data.get('beats') or []
    beat_ids = [b.get('id') for b in beats]
    order_issues = []
    if len(beats) != 44:
        order_issues.append(f'beats[]: expected 44 beats, found {len(beats)}')
    def _chk_order(ids_list, label):
        pairs = [('a2-iq', 'a2-bplugin'), ('a2-bplugin', 'a2-toolbox'), ('a2-bplugin', 'a2-plugin'), ('a2-plugin', 'a2-ask'), ('a2-plugin', 'a2-meaning')]
        for a_, b_ in pairs:
            if a_ in ids_list and b_ in ids_list and ids_list.index(a_) > ids_list.index(b_):
                order_issues.append(f'{label}: {a_} appears after {b_}')
    _chk_order(beat_ids, 'beats[]')
    for l in (data.get('lenses') or []):
        lids = l.get('beats') or []
        if 'a2-iq' in lids and 'a2-bplugin' not in lids:
            order_issues.append(f"lens {l.get('key')}: has a2-iq without a2-bplugin")
        _chk_order(lids, f"lens {l.get('key')}")
    checks['act2OrderAnd44Beats'] = len(order_issues) == 0
    errors.extend(order_issues)

    # Check realistic duration in chat screens (>= 15s and no "6 seconds")
    dur_ok = True
    found_dur = None
    for b in beats:
        if b.get('id') in ('a2-ask', 'a2-meaning'):
            for sc in (b.get('screens') or []):
                if sc.get('type') == 'chat':
                    run = sc.get('run') or {}
                    sec = run.get('seconds')
                    done_txt = str(run.get('done') or '')
                    foot_txt = str(run.get('footer') or '')
                    if '6 seconds' in done_txt.lower() or '6 seconds' in foot_txt.lower():
                        dur_ok = False
                        errors.append(f"{b['id']}: chat run still says '6 seconds'")
                    if isinstance(sec, (int, float)):
                        found_dur = sec
                        if sec < 15:
                            dur_ok = False
                            errors.append(f"{b['id']}: chat run.seconds={sec} (< 15s)")
                    else:
                        m = re.search(r'(\d+)\s*seconds', done_txt, re.I)
                        if m and int(m.group(1)) < 15:
                            dur_ok = False
                            errors.append(f"{b['id']}: chat duration '{done_txt}' < 15s")
    checks['realisticDuration'] = {'ok': dur_ok, 'seconds': found_dur}

    # The voice-over: the narration script, one segment per beat for the default lens, customer-safe like every word on the page
    vf = tb.voice_facts(html_text)
    if vf is None:
        errors.append('voice: the narration script (ta-voice-script) is missing')
        checks['voice'] = {'ok': False}
    else:
        dl = data.get('defaultLens') or 'full'
        want = sum(1 for b in beats if ((b.get('talk') or {}).get(dl) or (b.get('talk') or {}).get('full')))
        m = re.search(r'<script type="application/json" id="ta-voice-script">(.*?)</script>', html_text, re.S)
        sc = json.loads(m.group(1).replace('<\\/', '</').replace('<\\!--', '<!--'))
        have = sum(1 for s in sc.get('segments') or [] if s.get('lens') == dl)
        narr = safelib.find_internal_leaks(vf.get('text') or '')
        known = {'ava', 'andrew'}
        odd = sorted(set(vf.get('voices') or []) - known) + sorted(set(vf.get('narrators') or {}) - known)
        checks['voice'] = {'ok': have == want and not narr and vf.get('defaultLens') == dl and not odd, 'segments': vf.get('segments'), 'defaultLensSegments': have,
                           'beatsWithTalk': want, 'defaultLens': vf.get('defaultLens'), 'narrators': vf.get('voices'), 'recorded': vf.get('narrators') or {},
                           'internalTerms': narr}
        if odd:
            errors.append(f"voice: unknown narrator(s) {', '.join(odd)}: only Ava and Andrew, Microsoft's natural voices, narrate")
        if have != want:
            errors.append(f'voice: {have} narration segments for the {dl} lens, expected {want} (one per beat)')
        if vf.get('defaultLens') != dl:
            errors.append(f"voice: the narration's default lens is {vf.get('defaultLens')}, the page's is {dl}")
        for x in narr:
            errors.append(f'voice: the narration carries internal-only wording: {x}')

    return errors, warnings, checks


def run_browser_python_playwright(html_path, cfg):
    """Run comprehensive browser smoke test using Python playwright.sync_api."""
    from playwright.sync_api import sync_playwright

    res = {
        'ok': True, 'runner': 'python-playwright', 'errors': [], 'warnings': [],
        'checked': 0, 'lenses': {}, 'vnext': {}, 'shots': [],
    }
    file_url = pathlib.Path(html_path).resolve().as_uri()
    status_re = re.compile(r'\b(generally available|public preview|private preview|preview|beta|coming soon|rolling out|announced)\b|\bGA\b', re.I)
    frontier_re = re.compile(r'\bFrontier\b')
    bare_gw_re = re.compile(r'(?<!Azure )\bAI gateway\b', re.I)
    ph_re = re.compile(r'\{[A-Za-z][A-Za-z0-9]*\}')

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
        )

        def open_page(nogl=False):
            page = browser.new_page(viewport={'width': 1600, 'height': 900})
            page.on('console', lambda m: res['errors'].append('console: ' + m.text[:300]) if m.type == 'error' else None)
            page.on('pageerror', lambda e: res['errors'].append('pageerror: ' + str(e)[:300]))
            page.add_init_script(f"window.__QA = true; {'window.__X3D_NOGL = true;' if nogl else ''}")
            page.goto(file_url, wait_until='commit', timeout=120000)
            page.wait_for_function('() => !!window.__x3d', timeout=180000)
            return page

        try:
            page = open_page(False)
            res['gl'] = page.evaluate('() => window.__x3d.gl()')
            data = page.evaluate('() => JSON.parse(document.getElementById("x3d-data").textContent)')
            by_id = {b['id']: b for b in data['beats']}
            wd = data.get('world') or {}
            own_names = [
                n for n in [
                    (data.get('meta') or {}).get('customer'),
                    (data.get('meta') or {}).get('customerShort'),
                    *[pl.get('name') for pl in (data.get('platforms') or [])],
                    *[x for ap in (wd.get('agentPlatforms') or []) for x in (ap.get('name'), ap.get('short'))],
                ] if n and 'Frontier' in str(n)
            ]

            lenses = [cfg['lens']] if cfg.get('lens') else [l['key'] for l in data['lenses']]
            for lk in lenses:
                page.evaluate('(k) => window.__x3d.setLens(k)', lk)
                ids = page.evaluate('() => window.__x3d.ids')
                res['lenses'][lk] = len(ids)
                for bid in ids:
                    shoot = bool(cfg.get('shots')) and (not cfg.get('beats') or bid in cfg['beats']) and (cfg.get('lens') or lk == 'full' or cfg.get('allShots'))
                    page.evaluate('([x, draw]) => { window.__x3d.goId(x); window.__x3d.settle(); if (draw) window.__x3d.step(2); }', [bid, shoot])
                    st = page.evaluate('''() => {
                        const t = (s) => (document.querySelector(s) || {}).textContent || '';
                        const dock = document.querySelector('#dock');
                        const m = /scale\\(([0-9.]+)\\)/.exec(dock.style.transform || '');
                        const pills = [...document.querySelectorAll('#stage .rel, #stage .reltx')];
                        pills.forEach((x) => { x.dataset.d = x.style.display; x.style.display = 'none'; });
                        const text = document.querySelector('#stage').innerText;
                        pills.forEach((x) => { x.style.display = x.dataset.d || ''; });
                        return {
                            eyebrow: t('#cap .eyebrow'),
                            title: t('#cap h2'),
                            screens: window.__x3d.screens(),
                            text,
                            scale: m ? +m[1] : 1,
                            notice: t('#dock .scr-note'),
                            apps: [...document.querySelectorAll('#dock .sw:not(.out) .scr-top .app')].map((x) => x.tagName === 'IMG' && !!x.getAttribute('src')),
                        };
                    }''')
                    b = by_id[bid]
                    res['checked'] += 1
                    if b.get('kind') not in ('hero', 'finale') and (not st['eyebrow'].strip() or not st['title'].strip()):
                        res['errors'].append(f'{lk}/{bid}: empty caption')
                    want = [s.get('sid') or s.get('type') for s in (b.get('screens') or [])]
                    if b.get('kind') not in ('hero', 'finale') and want != st['screens']:
                        res['errors'].append(f'{lk}/{bid}: screens {st["screens"]} expected {want}')
                    ph = ph_re.search(st['text'])
                    if ph:
                        res['errors'].append(f'{lk}/{bid}: placeholder {ph.group(0)} on screen')
                    cleaned = st['text']
                    for nm in own_names:
                        cleaned = cleaned.replace(nm, '')
                    sw = status_re.search(st['text']) or frontier_re.search(cleaned)
                    if sw:
                        res['errors'].append(f'{lk}/{bid}: status word "{sw.group(0)}" on screen')
                    bare = bare_gw_re.search(st['text'])
                    if bare:
                        res['errors'].append(f'{lk}/{bid}: "{bare.group(0)}" on screen without "Azure"')
                    if re.search(r'\btrust dies\b', st['text'], re.I):
                        res['errors'].append(f'{lk}/{bid}: rigid phrase "trust dies" on screen')
                    if b.get('notice') and (b.get('screens') or []) and b['notice'][:24] not in st['notice']:
                        res['errors'].append(f'{lk}/{bid}: screen missing What to notice line')
                    if any(not x for x in st['apps']):
                        res['errors'].append(f'{lk}/{bid}: screen title bar missing product logo')
                    if st['scale'] < 0.85:
                        res['warnings'].append(f'{lk}/{bid}: screens squeezed to {round(st["scale"] * 100)}%')
                    if shoot:
                        sp = os.path.join(cfg['shots'], f'{lk}-{bid}.png')
                        page.screenshot(path=sp)
                        res['shots'].append(sp)

            # Core look & customer branding check
            look = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-toolbox'); X.settle();
                const rgb = (c) => (c.match(/[0-9.]+/g) || []).slice(0, 3).map(Number);
                const bright = (c) => { const [r, g, b] = rgb(c); return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; };
                const a = document.querySelector('#credit');
                const d = JSON.parse(document.getElementById('x3d-data').textContent);
                const cust = document.querySelector('#brandCust');
                const org = document.querySelector('#dock .scr-top .org');
                return {
                    engine: X.engine || null,
                    htmlLook: document.documentElement.dataset.look,
                    page: bright(getComputedStyle(document.body).backgroundColor),
                    cap: bright(getComputedStyle(document.querySelector('#cap')).backgroundColor),
                    scr: bright(getComputedStyle(document.querySelector('#dock .scr')).backgroundColor),
                    creditOk: !!a && a.textContent === (d.meta.credit || {}).text && ((d.meta.credit || {}).to
                        ? a.tagName === 'A' && (a.getAttribute('href') || '').startsWith('mailto:' + (d.meta.credit || {}).to)
                        : a.tagName !== 'A' && !a.getAttribute('href')),
                    creditLink: !!a && a.tagName === 'A',
                    hasLogo: !!(d.icons && d.icons.customer_logo),
                    custShown: !!cust && getComputedStyle(cust).display !== 'none' && !!cust.querySelector('img'),
                    org: !!org,
                    brandOn: document.body.classList.contains('has-brand'),
                };
            }''')
            res['look'] = look
            if not look['engine'] or look['engine'].get('name') != 'trusted-agents-3d-experience':
                res['errors'].append('page does not run the Trusted Agents 3D engine')
            if look['htmlLook'] != 'light' or not (look['page'] > 0.8 and look['cap'] > 0.8 and look['scr'] > 0.8):
                res['errors'].append('page is not in the light theme')
            if not look['creditOk']:
                res['errors'].append('credit line missing or malformed')
            if look['hasLogo'] and not (look['custShown'] and look['org'] and look['brandOn']):
                res['errors'].append('customer logo in data is not shown in top bar and screen title bars')

            # ----- The voice-over: the player reads the script, starts on the first beat, never a robotic voice -----
            v_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId(X.ids[0]); X.settle();
                const btn = document.querySelector('#voiceBtn');
                const q0 = X.voice();
                return { btn: !!btn && getComputedStyle(btn).display !== 'none', qa: q0, help: /Voice-over/.test((document.querySelector('#help') || {}).textContent || '') };
            }''')
            res['vnext']['voice'] = v_chk
            q0 = v_chk.get('qa') or {}
            vf = tb.voice_facts(open(html_path, encoding='utf-8', errors='replace').read()) or {}
            if not (v_chk.get('btn') and v_chk.get('help') and q0.get('segments', 0) >= 40 and q0.get('keyAt')):
                res['errors'].append(f'voice: the Voice button, the help entry or the narration script is missing in the page: {v_chk}')
            if q0.get('source') not in ('recorded', 'live', 'captions'):
                res['errors'].append(f"voice: the first beat's voice source is {q0.get('source')}")
            seen = {v.get('id'): v.get('recorded', 0) for v in q0.get('voices') or []}
            res['vnext']['voice']['narrators'] = seen
            for vid, n in (vf.get('narrators') or {}).items():
                if n and not seen.get(vid):
                    res['errors'].append(f'voice: the page embeds {vid} recordings but the player found none')
            if set(seen) - {'ava', 'andrew'}:
                res['errors'].append(f'voice: the player offers an unknown narrator: {sorted(seen)}')

            # ----- vNext Check 1: Enterprise orgTag pills visible on `team` -----
            team_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('team'); X.settle();
                const rows = document.querySelectorAll('#dock .t-team .tmr').length;
                const tags = [...document.querySelectorAll('#dock .t-team .tm-tag')].map((e) => e.textContent.trim());
                return { rows, tags };
            }''')
            res['vnext']['teamOrgTags'] = team_chk
            if team_chk['rows'] != 6 or len(team_chk['tags']) != 6 or not EXPECTED_ORG_TAGS.issubset(set(team_chk['tags'])):
                res['errors'].append(f"team: expected 6 enterprise orgTag pills ({sorted(EXPECTED_ORG_TAGS)}), got {team_chk['tags']}")

            # ----- vNext Check 2: a2-data reversed tab order (Today -> OneLake -> Doors), SVG visibility fix & Play/Pause -----
            data_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-data'); X.settle();
                const d = document.querySelector('#dock');
                const tabVals = [...d.querySelectorAll('.olv2 [data-grp="olv"]')].map((e) => e.dataset.val);
                const apCtl = !!d.querySelector('.olv2 .ap-ctl');
                const vis = (sel) => { const n = d.querySelector(sel); return !!n && !n.hasAttribute('hidden') && getComputedStyle(n).display !== 'none'; };
                const t0 = { sel: (d.querySelector('.olw') || {}).dataset?.sel, svgToday: vis('g[data-when="olv:today"]'), svgOL: vis('g[data-when="olv:onelake"]'), doors: vis('[data-when="olv:doors"]') };
                const olTab = d.querySelector('[data-grp="olv"][data-val="onelake"]');
                if (olTab) olTab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const t1 = { sel: (d.querySelector('.olw') || {}).dataset?.sel, svgToday: vis('g[data-when="olv:today"]'), svgOL: vis('g[data-when="olv:onelake"]'), doors: vis('[data-when="olv:doors"]') };
                const drTab = d.querySelector('[data-grp="olv"][data-val="doors"]');
                if (drTab) drTab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const t2 = { sel: (d.querySelector('.olw') || {}).dataset?.sel, doors: vis('[data-when="olv:doors"]'), estVis: vis('.olest') };
                const tdTab = d.querySelector('[data-grp="olv"][data-val="today"]');
                if (tdTab) tdTab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const t3 = { sel: (d.querySelector('.olw') || {}).dataset?.sel, svgToday: vis('g[data-when="olv:today"]'), svgOL: vis('g[data-when="olv:onelake"]') };
                return { tabVals, apCtl, t0, t1, t2, t3 };
            }''')
            res['vnext']['dataTabsAndSvg'] = data_chk
            if not (data_chk['tabVals'] == ['today', 'onelake', 'doors'] and data_chk['apCtl']
                    and data_chk['t0']['sel'] == 'today' and data_chk['t0']['svgToday'] and not data_chk['t0']['svgOL'] and not data_chk['t0']['doors']
                    and data_chk['t1']['sel'] == 'onelake' and not data_chk['t1']['svgToday'] and data_chk['t1']['svgOL']
                    and data_chk['t2']['sel'] == 'doors' and data_chk['t2']['doors'] and not data_chk['t2']['estVis']
                    and data_chk['t3']['sel'] == 'today' and data_chk['t3']['svgToday'] and not data_chk['t3']['svgOL']):
                res['errors'].append(f'a2-data: reversed tab order / SVG Today-vs-OneLake visibility check failed: {data_chk}')

            # ----- vNext Check 3: Clean above-the-fold <Customer> IQ on `a2-iq` -----
            iq_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-iq'); X.settle();
                const d = document.querySelector('#dock');
                const body = d.querySelector('.t-iq .scr-body');
                const badge = (d.querySelector('.iq-badge') || {}).textContent || '';
                const title = (d.querySelector('.eh b') || {}).textContent || '';
                const cards = d.querySelectorAll('.iqc').length;
                const hasBridge = !!d.querySelector('.iq-next[data-go="beat:a2-bplugin"]');
                const overflow = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 999;
                return { title, badge, cards, hasBridge, overflow };
            }''')
            res['vnext']['customerIqAboveFold'] = iq_chk
            if iq_chk['cards'] != 4 or 'Powered by Microsoft IQ' not in iq_chk['badge'] or not iq_chk['hasBridge'] or iq_chk['overflow'] > 4:
                res['errors'].append(f'a2-iq: above-the-fold Customer IQ check failed: {iq_chk}')

            # ----- vNext Check 4: Dedicated Business Plugin window on `a2-bplugin` (above the fold, Foundry Toolboxes inside) -----
            bp_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-bplugin'); X.settle();
                const d = document.querySelector('#dock');
                const body = d.querySelector('.t-bplugin .scr-body');
                const hasHero = !!d.querySelector('.bp-hero');
                const connTxt = (d.querySelector('.bp-conn') || {}).textContent || '';
                const iqRows = d.querySelectorAll('.bp-iqr').length;
                const skills = d.querySelectorAll('.bp-skc').length;
                const hasAppr = !!d.querySelector('.bp-appr');
                const tbCol = !!d.querySelector('.bp-col.bp-tb');
                const tbCards = d.querySelectorAll('.bp-tbc').length;
                const govPills = d.querySelectorAll('.bp-gov span').length;
                const inhSurfs = d.querySelectorAll('.bp-surfs span').length;
                // Click second skill if present to verify interactive playbook switching
                let skillSwitched = true;
                const sk2 = d.querySelector('.bp-skc[data-val="1"]');
                if (sk2) {
                    sk2.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    const p1 = d.querySelector('.bp-skp[data-when="bpsk:1"]');
                    skillSwitched = !!p1 && !p1.hasAttribute('hidden');
                }
                const overflow = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 999;
                return { hasHero, connTxt, iqRows, skills, hasAppr, tbCol, tbCards, govPills, inhSurfs, skillSwitched, overflow };
            }''')
            res['vnext']['businessPluginWindow'] = bp_chk
            if not (bp_chk['hasHero'] and 'Connected to' in bp_chk['connTxt'] and bp_chk['iqRows'] == 4 and bp_chk['skills'] >= 2
                    and bp_chk['hasAppr'] and bp_chk['tbCol'] and bp_chk['tbCards'] >= 2 and bp_chk['govPills'] >= 4
                    and bp_chk['inhSurfs'] >= 4 and bp_chk['skillSwitched'] and bp_chk['overflow'] <= 4):
                res['errors'].append(f'a2-bplugin: dedicated Business Plugin window check failed: {bp_chk}')

            # ----- vNext Check 5: Reversed Before -> After N×M rewiring tabs + Play/Pause on `a2-toolbox` -----
            tb_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-toolbox'); X.settle();
                const d = document.querySelector('#dock');
                const tabVals = [...d.querySelectorAll('.tbvt [data-grp="tbv"]')].map((e) => e.dataset.val);
                const apCtl = !!d.querySelector('.tbvt .ap-ctl');
                const beforeVis0 = !d.querySelector('[data-when="tbv:before"]').hasAttribute('hidden');
                const afterHid0 = d.querySelector('[data-when="tbv:after"]').hasAttribute('hidden');
                const hasSpag = !!d.querySelector('.tb-spag svg');
                const fails = d.querySelectorAll('.tb-fail').length;
                const cta = d.querySelector('.tb-cta');
                if (cta) cta.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const afterVis1 = !d.querySelector('[data-when="tbv:after"]').hasAttribute('hidden');
                const beforeHid1 = d.querySelector('[data-when="tbv:before"]').hasAttribute('hidden');
                const mathTxt = (d.querySelector('.tmath') || {}).textContent || '';
                const bpBadges = d.querySelectorAll('.tb-bp').length;
                const befTab = d.querySelector('[data-grp="tbv"][data-val="before"]');
                if (befTab) befTab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const backBefore = !d.querySelector('[data-when="tbv:before"]').hasAttribute('hidden');
                const body = d.querySelector('.t-toolbox .scr-body');
                const beforeOverflow = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 999;
                return { tabVals, apCtl, beforeVis0, afterHid0, hasSpag, fails, afterVis1, beforeHid1, mathTxt, bpBadges, backBefore, beforeOverflow };
            }''')
            res['vnext']['toolboxRewiringTabs'] = tb_chk
            fit_js = '''() => {
                const X = window.__x3d; X.setLens('full'); X.goId('a2-toolbox'); X.settle();
                const d = document.querySelector('#dock');
                const bef = d.querySelector('[data-grp="tbv"][data-val="before"]');
                if (bef) bef.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                const body = d.querySelector('.t-toolbox .scr-body');
                const inn = body && body.querySelector('.scr-in');
                const tb = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 999;
                X.goId('a2-iq'); X.settle();
                const ib = document.querySelector('#dock .t-iq .scr-body');
                return { toolboxBefore: tb, toolboxZoom: inn ? (inn.style.zoom || '1') : '1', iq: ib ? Math.max(0, ib.scrollHeight - ib.clientHeight) : 999 };
            }'''
            label_js = '''(bid) => {
                const X = window.__x3d; X.setLens('full'); X.goId(bid); X.settle(); X.step(8);
                const labs = [...document.querySelectorAll('.lbl.on')].filter((e) => !e.classList.contains('occl')).map((e) => ({ t: e.innerText.split('\\n')[0], r: e.getBoundingClientRect() }))
                    .filter((x) => x.r.width && x.r.right > 0 && x.r.left < innerWidth && x.r.bottom > 0 && x.r.top < innerHeight);
                const over = [];
                for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) {
                    const a = labs[i].r, b = labs[j].r;
                    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                    if (w > 4 && h > 4) over.push([labs[i].t, labs[j].t, Math.round(w), Math.round(h)]);
                }
                return { beat: bid, labels: labs.map((x) => x.t), overlaps: over };
            }'''
            fits = {}
            for vw, vh in ((1600, 900), (1280, 720)):
                page.set_viewport_size({'width': vw, 'height': vh})
                f_ = page.evaluate(fit_js)
                f_['labels'] = [page.evaluate(label_js, b_) for b_ in ('a2-models', 'a2-data')]
                fits[f'{vw}x{vh}'] = f_
                if f_['toolboxBefore'] > 4:
                    res['errors'].append(f"a2-toolbox: the Before pane overflows by {f_['toolboxBefore']} px at {vw}x{vh}")
                if f_['iq'] > 4:
                    res['errors'].append(f"a2-iq: the IQ cards overflow by {f_['iq']} px at {vw}x{vh}")
                for lb in f_['labels']:
                    for o_ in lb['overlaps']:
                        res['errors'].append(f"{lb['beat']}: the labels \"{o_[0]}\" and \"{o_[1]}\" overlap ({o_[2]}x{o_[3]} px) at {vw}x{vh}")
            page.set_viewport_size({'width': 1600, 'height': 900})
            res['vnext']['fitAndLabels'] = fits
            if not (tb_chk['tabVals'] == ['before', 'after'] and tb_chk['apCtl'] and tb_chk['beforeVis0'] and tb_chk['afterHid0']
                    and tb_chk['hasSpag'] and tb_chk['fails'] == 4 and tb_chk['afterVis1'] and tb_chk['beforeHid1']
                    and tb_chk['bpBadges'] >= 2 and tb_chk['backBefore'] and tb_chk['beforeOverflow'] <= 4):
                res['errors'].append(f'a2-toolbox: reversed Before->After N×M rewiring check failed: {tb_chk}')

            # ----- vNext Check 4: Realistic duration >= 15s and zero "6 seconds" on `a2-ask` & `a2-meaning` -----
            dur_chk = page.evaluate('''() => {
                const X = window.__x3d; X.setLens('full');
                X.goId('a2-ask'); X.settle();
                const askTxt = document.querySelector('#dock').innerText;
                X.goId('a2-meaning'); X.settle();
                const meanTxt = document.querySelector('#dock').innerText;
                const m = /Done in (\\d+)\\s*seconds|Done in (\\d+)\\s*min/i.exec(meanTxt);
                const secs = m ? (m[2] ? parseInt(m[2], 10) * 60 : parseInt(m[1], 10)) : null;
                return { askHas6s: /6 seconds/i.test(askTxt), meanHas6s: /6 seconds/i.test(meanTxt), parsedSecs: secs, doneMatch: m ? m[0] : '' };
            }''')
            res['vnext']['realisticDurationDom'] = dur_chk
            if dur_chk['askHas6s'] or dur_chk['meanHas6s'] or not dur_chk['parsedSecs'] or dur_chk['parsedSecs'] < 15:
                res['errors'].append(f'a2-ask/a2-meaning: realistic duration check failed: {dur_chk}')

            # ----- vNext Check 5: the built-in Microsoft Learn drawer opens on the active act, tailored, with nothing clipped -----
            learn_js = '''(targets) => {
                const X = window.__x3d;
                const btn = document.querySelector('#learnBtn');
                const visible = !!btn && getComputedStyle(btn).display !== 'none';
                if (!visible) return { visible: false };
                const root = () => document.querySelector('.tald-root');
                const geom = () => {
                    const r = root(), vw = window.innerWidth;
                    const secs = [...r.querySelectorAll('.tald-sec')];
                    const over = new Set();
                    for (const sel of ['.tald-panel', '.tald-x', '.tald-cn', '.tald-rl', '.tald-sh', '.tald-secsel']) {
                        for (const el of r.querySelectorAll(sel)) { const b = el.getBoundingClientRect(); if (b.width && b.right > vw + 0.5) over.add(sel); }
                    }
                    const act = r.querySelector('.tald-sec-active');
                    return { open: r.classList.contains('tald-open'), activeSec: act ? act.dataset.sec : '', activeExpanded: !!act && !act.classList.contains('tald-col'),
                             sections: secs.length, collapsed: secs.filter((s) => s.classList.contains('tald-col')).length,
                             clipped: secs.filter((s) => s.scrollHeight > s.clientHeight + 2).map((s) => s.dataset.sec), overflow: [...over],
                             cards: r.querySelectorAll('.tald-card').length };
                };
                const close = () => { const x = root().querySelector('.tald-x'); if (x) x.click(); return !root().classList.contains('tald-open'); };
                const opens = targets.map(([beat, want]) => {
                    X.setLens('full'); X.goId(beat); X.settle(); btn.click();
                    const g = geom(); g.beat = beat; g.want = want; g.closed = close();
                    return g;
                });
                X.setLens('full'); X.goId(targets[0][0]); X.settle(); btn.click();
                const all = root().querySelectorAll('.tald-card').length;
                const rc = root().querySelector('.tald-rc');
                if (rc) rc.click();
                const rec = root().querySelectorAll('.tald-card').length;
                if (rc) root().querySelector('.tald-rc').click();
                const sel = () => (window.TA_LEARN_DRAWER && window.TA_LEARN_DRAWER.getSelected) ? window.TA_LEARN_DRAWER.getSelected().length : 0;
                const inp = root().querySelector('.tald-sec-active .tald-inp:not(:checked)') || root().querySelector('.tald-inp:not(:checked)');
                const before = sel();
                if (inp) inp.click();
                const selCount = sel() - before;
                if (inp && selCount === 1) inp.click();
                const closed = close();
                const m = window.__TA_LEARN_META__ || {};
                return { visible, opens, all, rec, hasRecButton: !!rc, selCount, closed,
                         focusSections: m.focusSections || [], recommendedIds: (m.recommendedIds || []).length };
            }'''

            def learn_check(label, targets):
                chk = page.evaluate(learn_js, targets)
                res['vnext'][label] = chk
                bad = []
                if not chk.get('visible'):
                    bad.append('Learn button not visible')
                for g in chk.get('opens') or []:
                    if not (g['open'] and g['activeSec'] == g['want'] and g['activeExpanded'] and g['sections'] == 9 and g['collapsed'] == 8
                            and g['cards'] >= 20 and g['closed']):
                        bad.append(f"{g['beat']}: opened on {g['activeSec'] or 'nothing'} (want {g['want']}), expanded={g['activeExpanded']}, "
                                   f"sections={g['sections']}, collapsed={g['collapsed']}, cards={g['cards']}, closed={g['closed']}")
                    if g['clipped']:
                        bad.append(f"{g['beat']}: clipped sections {g['clipped']}")
                    if g['overflow']:
                        bad.append(f"{g['beat']}: right-edge overflow {g['overflow']}")
                if chk.get('visible') and not (chk.get('hasRecButton') and 0 < chk.get('rec', 0) < chk.get('all', 0)):
                    bad.append(f"Recommended filter shows {chk.get('rec')} of {chk.get('all')} cards")
                if chk.get('visible') and not (chk.get('focusSections') and chk.get('recommendedIds', 0) >= 8):
                    bad.append(f"drawer is not tailored: focus {chk.get('focusSections')}, {chk.get('recommendedIds')} recommended")
                if chk.get('visible') and not (chk.get('selCount') == 1 and chk.get('closed')):
                    bad.append(f"multi-select or close failed (selected {chk.get('selCount')}, closed {chk.get('closed')})")
                if bad:
                    res['errors'].append(f'learnDrawer ({label}): ' + '; '.join(bad))

            learn_check('learnDrawer', [['a2-iq', 'act2'], ['a4-guards', 'act4'], ['a7-fleet', 'act7'], ['gap', 'opening']])
            page.set_viewport_size({'width': 1280, 'height': 720})
            learn_check('learnDrawer1280', [['a2-iq', 'act2'], ['a3-rubric', 'act3']])
            page.set_viewport_size({'width': 1600, 'height': 900})

            # Core interactive checks (lens switch, keyboard, screen controls, in-page presenter, flat fallback)
            core_chk = page.evaluate('''() => {
                const X = window.__x3d;
                X.setLens('full'); X.goId('a3-gate'); X.setLens('security');
                const d = JSON.parse(document.getElementById('x3d-data').textContent);
                const l = d.lenses.find((x) => x.key === 'security');
                const restarted = X.cur === 1 && X.beat === l.beats[1];
                X.setLens('full'); X.goId('a2-reason'); X.settle();
                const g = document.querySelector('#dock [data-go]');
                let bridgeOk = false;
                if (g) { const want = g.dataset.go.split(':')[1]; g.click(); X.settle(); bridgeOk = X.beat === want; }
                window.open = () => null;
                X.key('v');
                const pvOn = document.querySelector('#pvIn').classList.contains('on');
                X.key('Escape');
                const pvOff = !document.querySelector('#pvIn').classList.contains('on');
                return { restarted, bridgeOk, pvOn, pvOff };
            }''')
            res['coreInteractions'] = core_chk
            if not all(core_chk.values()):
                res['errors'].append(f'core interactions failed: {core_chk}')

            page.close()

            # Flat fallback without WebGL
            p2 = open_page(True)
            ng = p2.evaluate('() => { window.__x3d.goInstant(5); return { gl: window.__x3d.gl(), map: !!document.querySelector("#map2d svg") }; }')
            if ng['gl'] or not ng['map']:
                res['errors'].append('WebGL fallback did not show flat map')
            p2.close()
        except Exception as exc:
            res['errors'].append(f'run: {type(exc).__name__}: {exc}')
        finally:
            browser.close()

    res['ok'] = len(res['errors']) == 0
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html', nargs='?', help='Built 3D Experience HTML file to verify & smoke test')
    ap.add_argument('--doctor', action='store_true', help='Check skill runtime files and asset digests')
    ap.add_argument('--shots', default=None, help='Directory to save screenshots')
    ap.add_argument('--lens', default=None, help='Test a single lens only')
    ap.add_argument('--beats', default='', help='Comma-separated beat IDs to screenshot')
    ap.add_argument('--all-shots', action='store_true')
    ap.add_argument('--quick', action='store_true', help='The release check without the extra screenshots: with --shots it saves the key beats only')
    ap.add_argument('--static-only', action='store_true', help='Run engine & static vNext checks without browser')
    a = ap.parse_args()

    if a.doctor:
        return run_doctor()
    if not a.html:
        ap.error('Provide an HTML file to verify, or pass --doctor')

    html_path = os.path.abspath(a.html)
    whole, problems, marks = tb.asset_report()
    if not whole:
        print(json.dumps({'ok': False, 'errors': ['skill assets incomplete: ' + p for p in problems]}, indent=1))
        return 3

    ok, vp, facts = tb.verify(html_path, marks)
    if not ok:
        print(json.dumps({'ok': False, 'engine': facts.get('stamp', {}).get('engine') == marks.get('engine.min.js'),
                          'customerSafe': facts.get('customerSafe'), 'errors': ['build check failed: ' + p for p in vp],
                          'facts': facts, 'next': 'Fix the spec (or the install) and rebuild with ta3dx_build.py. Never edit the page by hand.'}, indent=1))
        return 1

    html_text = open(html_path, encoding='utf-8', errors='replace').read()
    dm = re.search(r'<script type="application/json" id="x3d-data">(.*?)</script>', html_text, re.S)
    data = json.loads(dm.group(1).replace('<\\/', '</')) if dm else {}

    s_errors, s_warnings, s_checks = static_vnext_checks(html_text, data)
    if a.static_only:
        out = {'ok': not s_errors, 'file': html_path, 'engine': (facts.get('stamp') or {}).get('engine'), 'customerSafe': s_checks.get('customerSafe'),
               'learn': facts.get('learn'), 'facts': facts, 'staticChecks': s_checks, 'warnings': s_warnings, 'errors': s_errors}
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return 0 if out['ok'] else 1

    shots = None
    if a.shots:
        shots = os.path.abspath(a.shots)
        os.makedirs(shots, exist_ok=True)
    if shots and a.quick and not a.beats and not a.all_shots:
        a.beats = ','.join(QUICK_SHOTS)
    cfg = {'shots': shots, 'lens': a.lens, 'beats': [b for b in a.beats.split(',') if b], 'allShots': a.all_shots, 'quick': a.quick}

    try:
        import playwright.sync_api  # noqa: F401
        has_py_pw = True
    except ImportError:
        has_py_pw = False

    if has_py_pw:
        res = run_browser_python_playwright(html_path, cfg)
    else:
        res = {'ok': True, 'skipped': True, 'reason': 'Python playwright not installed', 'errors': [], 'warnings': []}

    res['engine'] = (facts.get('stamp') or {}).get('engine')
    res['customerSafe'] = s_checks.get('customerSafe')
    res['learn'] = facts.get('learn')
    res['staticChecks'] = s_checks
    res['warnings'] = s_warnings + (res.get('warnings') or [])
    res['errors'] = s_errors + (res.get('errors') or [])
    res['ok'] = len(res['errors']) == 0
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())

// Browser check of the discovery report built by discovery.py (Playwright, headless Chromium).
// Usage: node check_report.js <report.html> <screenshots-dir> [tag]
// Env: PLAYWRIGHT_CORE (path to the playwright-core module, tried first), CHROMIUM_PATH (a Chromium or Edge executable).
// At 1600x950, 1366x768 and 1280x720 it checks the header, every section, the KPIs, the pattern cards and filters, every
// use case (detail, evolution, brief, Build this experience and the prompt), the keyboard, systems, documents, the layout
// (no sideways scroll, nothing past the edge, one-line pills, no cut text, no overlaps), security (no on* attributes, no
// markup from the brief, no network), and at 1600 also print and the copy fallbacks. When the brief has them, it also checks
// the semantic models, the content the person returns to, each use case's grounding and starter skills, and the starter
// skills section: the SKILL.md parity with discovery.py, the filters, the edit form at every size and, at 1600, the whole
// edit flow (Save, Cancel, the rules, Copy, Download, Copy all (JSON), the prompt, Reset, a reload, Reset all edits).
// Signals to agents: the graph and its lines (stated, or suggested with the words they matched), selection, the IQ filter,
// the growth path with Microsoft Learn's sentences quoted exactly, the lanes, the IQ cards (and the Fabric IQ note), play
// (at 1600), and the team lens when a manager turned it on; the growth band over the evolution path; Enhance with Copilot.
// A few minutes (longer on a busy machine); ~65 screenshots.
// Prints one JSON object {errors, problems, checks, shots} and exits 0 (2 when Playwright is missing): read the JSON.
// Ship the report only when errors and problems are both empty, after looking at the screenshots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* try the next one */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path (or install playwright-core), or review the report by hand.'); process.exit(2); }
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');

const VIEWPORTS = [[1600, 950], [1366, 768], [1280, 720]];
// the sections in order; skills, data and content appear only when the brief has items for them, the team lens only when a manager turned it on
const ALL_SECTIONS = [['overview', 'Overview'], ['reasoning', 'Signals to agents'], ['patterns', 'Patterns'], ['team', 'Team lens'], ['usecases', 'Use cases'], ['skills', 'Starter skills'], ['data', 'Semantic models'], ['content', 'Content'], ['systems', 'Systems'], ['documents', 'Documents'], ['method', 'Method and privacy']];
const NEW_SECTIONS = ['reasoning', 'team', 'skills', 'data', 'content'];
const UC_KEYS = ['work', 'fabric', 'foundry', 'web', 'connectors', 'plugin'];
const START = { assist: 'copilot', agent: 'agent', team: 'team', improve: 'agent' };
const STATUS_ORDER = { 'in-use': 0, piloting: 1, considered: 2, retiring: 3 };
// graph nodes and outcome buttons are two-line cards by design; a long "suggested" badge may wrap
const ONE_LINE = 'button:not(.rg-n):not(.enh-o), .btn, .pill, .chip, .badge:not(.sug), .hpill, .navlink';
const CHECKS = [['chat', 'Copilot Chat'], ['powerBI', 'Copilot in Power BI'], ['approved', 'Approved for Copilot'], ['prepared', 'Prepared for AI']];
const CANON = ['name', 'title', 'description', 'when', 'steps', 'output', 'guardrails', 'where', 'stage', 'useCase', 'uses'];
const EDITED_NOTE = "I edited these starter skills in the report; use this text instead of the brief's (their links stay as in the brief):";
const LEARN = /^https:\/\/learn\.microsoft\.com\//;
// Microsoft Learn, quoted exactly by Signals to agents (checked against the live pages on 2 December 2026); the citations link only to these pages
const LEARN_URL = { iq: 'https://learn.microsoft.com/fabric/iq/overview', m365: 'https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview',
  hosted: 'https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents', orch: 'https://learn.microsoft.com/agent-framework/workflows/orchestrations/' };
const LEARN_IQ = { work: 'Work IQ provides context on how employees work', fabric: 'Fabric IQ provides context on business entities and data',
  foundry: 'Foundry IQ provides context on an organization\'s policies and authoritative documents', web: 'Web IQ provides context from the web' };
const LEARN_M365 = { what: 'Fabric IQ brings Power BI data answers directly into Microsoft 365 Copilot Chat.',
  license: 'Microsoft 365 Copilot Premium license: Required to use Fabric IQ in the Microsoft 365 Copilot app or web experience. Basic licenses support Fabric IQ through the Microsoft Copilot entry points embedded in Power BI and Fabric.',
  access: 'Power BI access: The user must have both permission and licensed access to view the Power BI reports and semantic models they want to ask questions about. The user doesn\'t need access to Copilot in Fabric.' };
const LEARN_AGENTS = { hosted: 'Hosted agents are containerized agentic AI applications that run on Agent Service.',
  sequential: 'Agents execute one after another in a defined order', concurrent: 'Agents execute in parallel', handoff: 'Agents transfer control to each other based on context',
  'group-chat': 'Agents collaborate in a shared conversation', magentic: 'A manager agent dynamically coordinates specialized agents',
  approvals: 'Agents can use approval-required tools that pause the workflow for human review before execution.' };
const IQ4 = ['work', 'fabric', 'foundry', 'web'];
const GROWTH = ['Start now', 'Add the next IQ', 'Scale with agents', 'Make it real'];
// the IQ colors go on dots, rules and fills, never on text
const IQ_RGB = ['rgb(0, 120, 212)', 'rgb(31, 184, 154)', 'rgb(123, 92, 214)', 'rgb(242, 169, 0)'];

const num = x => { const n = Number(x); return isFinite(n) ? n : 0; };
const arr = x => (Array.isArray(x) ? x : []);
const obj = x => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const truthy = x => x != null && String(x).trim() !== '';
const iqNorm = k => (k === 'connectors' ? 'connector' : k);
const fmtN = n => (Math.round(num(n) * 10) / 10).toLocaleString('en-US', { maximumFractionDigits: 1 });
const plural = (n, one, many) => fmtN(n) + ' ' + (num(n) === 1 ? one : (many || one + 's'));
const cap = s => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '');
// the report's count phrases: "about 9", "12 (you said)", "14 documents opened", "about 8 visits"
const basis = (n, b, unit) => { const s = fmtN(n) + (unit ? ' ' + unit : ''); return b === 'about' ? 'about ' + s : b === 'told' ? s + ' (you said)' : b === 'estimate' ? s + ' (estimate)' : s; };
const openedText = o => { o = obj(o); const n = num(o.count), u = o.unit === 'documents' ? (n === 1 ? 'document opened' : 'documents opened') : o.unit === 'visits' ? (n === 1 ? 'visit' : 'visits') : null; return u ? basis(n, o.basis, u) : 'opened ' + basis(n, o.basis, n === 1 ? 'time' : 'times'); };
// discovery.py's copilot_status: not-available when neither Copilot can use it; ready when one can and it is approved or prepared
const copilotStatus = c => { c = obj(c); const can = [c.chat, c.powerBI]; if (can.every(v => v === 'no')) return 'not-available'; if (can.includes('yes')) { const prep = [c.approved, c.prepared]; if (prep.includes('yes')) return 'ready'; if (prep.every(v => v === 'no')) return 'needs-prep'; } return 'to-check'; };
// the demo engine's elapsed format: minutes below 90, hours from 90 minutes, days from two days
const dur = m => { m = num(m); if (m >= 2880) return fmtN(Math.round(m / 144) / 10) + ' days'; if (m >= 90) return fmtN(Math.round(m / 6) / 10) + ' h'; return fmtN(Math.round(m)) + ' min'; };
const sum = (a, f) => arr(a).reduce((t, x) => t + num(f(obj(x))), 0);

function expectations(E) {
  const B = obj(E.brief), S = obj(B.signals), O = obj(B.organization), P = obj(B.persona);
  const patterns = arr(B.patterns), cases = arr(B.useCases).slice().sort((a, b) => num(a.rank) - num(b.rank));
  const docs = arr(obj(S.documents).items), systems = arr(S.systems);
  const signals = sum(obj(S.mail).clusters, c => c.count) + sum(obj(S.chat).clusters, c => c.count) + sum(obj(S.meetings).recurring, m => m.occurrences) + sum(obj(S.tasks).clusters, t => t.count) + docs.length;
  const chosen = B.chosen && cases.some(u => u.id === B.chosen.useCase) ? B.chosen : null;
  const themes = {};
  for (const [k, list, f] of [['mail', obj(S.mail).clusters, 'theme'], ['chat', obj(S.chat).clusters, 'theme'], ['meetings', obj(S.meetings).recurring, 'purpose'], ['tasks', obj(S.tasks).clusters, 'theme'], ['documents', docs, 'title']]) arr(list).forEach(x => { if (x && x.id) themes[x.id] = String(x[f] || ''); });
  const models = arr(obj(S.semanticModels).items).filter(m => m && m.id), content = arr(obj(S.content).items).filter(r => r && r.id), skills = arr(E.skills).filter(k => k && k.id);
  const RX = obj(E.reasoning), rx = arr(RX.sources).length ? { focus: String(RX.focus || ''), sources: arr(RX.sources), edges: arr(RX.edges), links: obj(RX.links), growth: obj(RX.growth),
    growthMeta: obj(RX.growthMeta), iqmap: obj(RX.iqmap), play: arr(RX.play), team: obj(RX.team), enhance: obj(RX.enhance) } : null;
  const team = !!rx && obj(S.team).optIn === true && !!RX.team && typeof RX.team === 'object';
  const sections = ALL_SECTIONS.filter(([id]) => (id !== 'reasoning' || rx) && (id !== 'team' || team) && (id !== 'skills' || skills.length) && (id !== 'data' || models.length) && (id !== 'content' || content.length));
  const ground = u => { const G = obj(u.grounding); return { models: arr(G.models).filter(id => models.some(m => m.id === id)), content: arr(G.content).filter(id => content.some(r => r.id === id)), skills: skills.filter(k => k.useCaseId === u.id).map(k => k.id), note: String(G.note || '') }; };
  return {
    B, O, P, run: obj(B.run), patterns, cases, docs, systems, signals, chosen, themes,
    short: String(O.short || O.name || ''), role: String(P.role || ''), label: String(B.label || ''),
    inUse: systems.filter(s => s.status === 'in-use').length, later: systems.filter(s => s.status === 'considered' || s.status === 'piloting').length,
    defaultSel: chosen ? chosen.useCase : (cases[0] || {}).id,
    stages: arr(E.stages), prompts: obj(E.prompts), partial: !!E.partial, generated: String(E.generated || ''),
    models, content, skills, ground, skillMd: obj(E.skillMd), labels: obj(E.labels), sections: sections.map(s => s[0]), nav: sections.map(s => s[1]), rx, team
  };
}

// ---------- probes that run inside the page ----------
function pageLayout(oneLineSel) {
  const vw = window.innerWidth, out = { vw, scrollW: document.scrollingElement.scrollWidth };
  const desc = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; if (typeof el.className === 'string' && el.className.trim()) s += '.' + el.className.trim().split(/\s+/).slice(0, 3).join('.'); const d = Object.keys(el.dataset || {})[0]; if (d) s += '[data-' + d.replace(/[A-Z]/g, c => '-' + c.toLowerCase()) + '=' + el.dataset[d] + ']'; const t = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40); return s + (t ? ' "' + t + '"' : ''); };
  const vis = el => { const r = el.getBoundingClientRect(); if (!r.width || !r.height) return null; const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') return null; return r; };
  const all = Array.from(document.body.querySelectorAll('*'));
  out.beyond = []; out.clipped = []; out.cardOverflow = [];
  for (const el of all) {
    const r = vis(el); if (!r) continue;
    if (r.right > vw + 1) out.beyond.push(desc(el) + ' right=' + Math.round(r.right));
    const cs = getComputedStyle(el);
    if ((cs.textOverflow === 'ellipsis' && cs.overflowX !== 'visible') || (cs.webkitLineClamp && cs.webkitLineClamp !== 'none')) {
      if (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 2) out.clipped.push(desc(el));
    }
  }
  for (const el of document.querySelectorAll('.card, .sec, .evo-card, .box, .pbox, .dgrp, .plug, .token, td')) { const r = vis(el); if (r && el.scrollWidth > el.clientWidth + 1) out.cardOverflow.push(desc(el) + ' ' + el.scrollWidth + '>' + el.clientWidth); }
  out.wrapped = [];
  for (const el of document.querySelectorAll(oneLineSel)) {
    const r = vis(el); if (!r) continue;
    const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize) || 14; const lh = parseFloat(cs.lineHeight) || fs * 1.4;
    const inner = r.height - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0) - (parseFloat(cs.borderTopWidth) || 0) - (parseFloat(cs.borderBottomWidth) || 0);
    if (inner > Math.max(lh, 16) * 1.5 + 1) out.wrapped.push(desc(el) + ' (' + Math.round(inner) + 'px tall for a ' + Math.round(lh) + 'px line)');
  }
  const over = sel => { const rs = Array.from(document.querySelectorAll(sel)).map(e => [e, vis(e)]).filter(x => x[1]); const bad = [];
    for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) { const a = rs[i][1], b = rs[j][1]; const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (w > 1 && h > 1) bad.push(desc(rs[i][0]) + ' / ' + desc(rs[j][0])); }
    return bad; };
  out.overlap = { ucCards: over('.uc-card'), patternCards: over('.pcard'), kpis: over('[data-kpi]'), docCards: over('.doc-card'), evoStages: over('.evo-stage'),   headerParts: over('.apphead .logo, .apphead .apptitle, .apphead .hpill'),
    glance: over('[data-glance]'), modelCards: over('.bm-card'), contentCards: over('.rc-card'), skillCards: over('.sk-card'), formFields: over('.sk-form .fld'),
    graphNodes: over('.rg-n'), iqCards: over('.iqm-c'), teamCards: over('.tm-c'), growthBand: over('.gb-s') };
  const det = document.querySelector('#uc-detail');
  if (det) {
    const dr = det.getBoundingClientRect(), pr = det.parentElement.getBoundingClientRect();
    out.detailFits = dr.left >= pr.left - 1 && dr.right <= pr.right + 1 && det.scrollWidth <= det.clientWidth + 1;
    const evo = det.querySelector('.evo');
    if (evo) { const er = evo.getBoundingClientRect(); out.evoFits = er.left >= dr.left - 1 && er.right <= dr.right + 1 && evo.scrollWidth <= evo.clientWidth + 1 && Array.from(evo.querySelectorAll('.evo-stage')).every(s => { const r = s.getBoundingClientRect(); return r.left >= er.left - 1 && r.right <= er.right + 1 && s.scrollWidth <= s.clientWidth + 1; }); }
  }
  out.tables = Array.from(document.querySelectorAll('table')).filter(t => vis(t)).filter(t => { const p = t.parentElement; return t.getBoundingClientRect().right > p.getBoundingClientRect().right + 1 || p.scrollWidth > p.clientWidth + 1; }).map(desc);
  const nv = document.querySelector('.nv'), hd = document.querySelector('.apphead');
  out.navOverflow = nv ? nv.scrollWidth > nv.clientWidth + 1 : true;
  out.navRows = new Set(Array.from(document.querySelectorAll('.navlink')).map(a => Math.round(a.getBoundingClientRect().top))).size;
  out.headerHeight = hd ? Math.round(hd.getBoundingClientRect().height) : 0;
  return out;
}
function pageSecurity() {
  const out = { onAttrs: [], external: [], badTags: [], scripts: [], learn: [], xss: typeof window.__xss !== 'undefined' };
  for (const el of document.querySelectorAll('*')) for (const a of Array.from(el.attributes)) {
    if (/^on/i.test(a.name)) out.onAttrs.push(el.tagName.toLowerCase() + '[' + a.name + ']');
    if (/^(src|href|action|formaction|xlink:href|srcset|poster|data)$/i.test(a.name) && /^\s*(https?:|\/\/|javascript:)/i.test(a.value)) {
      // the one exception: plain links to Microsoft Learn, opened in a new tab without a referrer
      if (el.tagName === 'A' && a.name === 'href' && /^https:\/\/learn\.microsoft\.com\//.test(a.value)) out.learn.push({ href: a.value, target: el.getAttribute('target'), rel: el.getAttribute('rel') || '', cite: el.classList.contains('lcite') });
      else out.external.push(el.tagName.toLowerCase() + '[' + a.name + '=' + a.value.slice(0, 60) + ']');
    }
  }
  out.badTags = Array.from(document.querySelectorAll('img, iframe, object, embed, frame, base, form, link, audio, video, source, meta[http-equiv="refresh" i]')).map(e => e.tagName.toLowerCase());
  out.scripts = Array.from(document.scripts).map(s => (s.id || '') + ':' + (s.type || 'text/javascript') + (s.src ? ':src' : ''));
  const t = document.body.innerText;
  const leak = t.match(/\bundefined\b|\bNaN\b|\[object Object\]|__TITLE__|__DISCOVERY_DATA__/);
  out.leak = leak ? leak[0] : null;
  return out;
}

// ---------- the walk ----------
(async () => {
  const file = process.argv[2], outdir = process.argv[3] || 'report-shots', tag = (process.argv[4] || 'report').replace(/[^\w.-]+/g, '-');
  const errors = [], problems = [], checks = {}, shots = [];
  const report = () => { console.log(JSON.stringify({ file: file ? path.basename(file) : null, tag, errors: [...new Set(errors)], problems: [...new Set(problems)], checks, shots: shots.length }, null, 1)); };
  if (!file || !fs.existsSync(file)) { console.error('usage: node check_report.js <report.html> <screenshots-dir> [tag]'); errors.push('the report file was not found: ' + (file || '(none given)')); report(); process.exit(0); }
  fs.mkdirSync(outdir, { recursive: true });
  const exe = process.env.CHROMIUM_PATH;
  let browser;
  try { browser = await pw.chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] }); }
  catch (e) { errors.push('Chromium could not start: ' + String(e.message || e).split('\n')[0] + ' (set CHROMIUM_PATH, or run: npx playwright install chromium)'); report(); process.exit(0); }
  const url = pathToFileURL(path.resolve(file)).href;
  let X = null;

  for (const [w, h] of VIEWPORTS) {
    const vp = w + 'x' + h, c = {};
    const P = m => problems.push(vp + ': ' + m);
    let ctx;
    try {
      ctx = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce', acceptDownloads: true });
      try { await ctx.grantPermissions(['clipboard-read', 'clipboard-write']); } catch (e) { c.clipboardPermission = 'not granted'; }
      const page = await ctx.newPage();
      page.on('pageerror', e => errors.push(vp + ': ' + e.message));
      page.on('console', m => { if (m.type() === 'error') errors.push(vp + ': console: ' + m.text()); });
      page.on('request', r => { if (!/^(file|data|blob|about):/i.test(r.url())) P('the report asked the network for ' + r.url().slice(0, 80) + ': it must work offline, with no requests'); });
      const ev = (f, a) => page.evaluate(f, a);
      const W = ms => page.waitForTimeout(ms);
      const shot = async (name, full) => { const p = path.join(outdir, `${tag}-${vp}-${name}.png`); await page.screenshot({ path: p, fullPage: !!full }); shots.push(p); };
      const scrollTo = async sel => { await ev(s => { const el = document.querySelector(s); if (!el) return; const tb = document.getElementById('topbar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - (tb ? tb.offsetHeight : 0) - 12); }, sel); await W(150); };

      await page.goto(url);
      const ready = await page.waitForFunction(() => window.__report && document.querySelector('#uc-detail[data-detail-uc]'), null, { timeout: 15000 }).then(() => true, () => false);
      if (!ready) { P('the report did not finish drawing (no window.__report or no #uc-detail[data-detail-uc] after 15 s)'); continue; }
      const E = await ev(() => JSON.parse(document.getElementById('discovery-data').textContent));
      X = X || expectations(E);
      const Q = X;

      // header, title, sections, nav, footer
      const hd = await ev(() => { const hd = document.querySelector('.apphead'); const pills = hd ? Array.from(hd.querySelectorAll('.hpill')) : []; return { title: document.title, text: hd ? hd.textContent : '', logo: ((hd && hd.querySelector('.logo')) || {}).textContent || '', ro: pills.some(p => /Read only/.test(p.textContent) && /nothing was sent or changed/.test(p.textContent)), fx: pills.some(p => /Fictional/.test(p.textContent)), iq: pills.some(p => /Microsoft IQ/.test(p.textContent) && p.querySelectorAll('.dots i').length === 4), sticky: getComputedStyle(document.getElementById('topbar')).position }; });
      if (!hd.title.includes(Q.short) || !hd.title.includes(Q.role) || /__TITLE__/.test(hd.title)) P('title: "' + hd.title + '" should name ' + Q.short + ' and the role ' + Q.role);
      if (!hd.text.includes('Discovery \u00b7 ' + Q.short)) P('header: the title "Discovery \u00b7 ' + Q.short + '" is missing');
      if (!hd.text.includes(Q.role)) P('header: the role "' + Q.role + '" is missing');
      if (Q.label && !hd.text.includes(Q.label)) P('header: the label "' + Q.label + '" is missing from the header pill');
      if (!hd.ro) P('header: the "Read only \u00b7 nothing was sent or changed" pill is missing');
      if (!hd.iq) P('header: the "Microsoft IQ" pill with four IQ dots is missing');
      if (hd.fx !== (Q.O.fictional === true)) P('header: the "Fictional example" pill should ' + (Q.O.fictional === true ? 'show' : 'not show') + ' (organization.fictional is ' + Q.O.fictional + ')');
      if (!hd.logo.trim()) P('header: the monogram tile is empty');
      if (hd.sticky !== 'sticky') P('header: the bar with the section nav is not sticky');
      c.header = { logo: hd.logo, fictional: hd.fx };
      const sec = await ev(ids => ids.map(id => { const s = document.querySelector('[data-section="' + id + '"]'); return { id, ok: !!s && s.getBoundingClientRect().height > 40 && !!s.querySelector('h2') }; }), Q.sections);
      sec.filter(s => !s.ok).forEach(s => P('section ' + s.id + ': missing, empty or without its heading ([data-section="' + s.id + '"] with an h2)'));
      const extra = await ev(ids => ids.filter(id => document.querySelector('[data-section="' + id + '"]') || document.querySelector('.navlink[data-target="' + id + '"]')), NEW_SECTIONS.filter(id => !Q.sections.includes(id)));
      if (extra.length) P('sections: ' + extra.join(', ') + ' should not render: the brief has nothing for them');
      const nav = await ev(() => Array.from(document.querySelectorAll('.navlink')).map(a => ({ t: a.firstChild ? a.firstChild.textContent.trim() : '', target: a.dataset.target, n: ((a.querySelector('.n') || {}).textContent || '') })));
      if (nav.map(n => n.t).join('|') !== Q.nav.join('|') || nav.map(n => n.target).join('|') !== Q.sections.join('|')) P('nav: the links should be ' + Q.nav.join(' \u00b7 ') + ' (found ' + nav.map(n => n.t).join(' \u00b7 ') + ')');
      for (const [id, n] of [['skills', Q.skills.length], ['data', Q.models.length], ['content', Q.content.length]]) { const l = nav.find(x => x.target === id); if (l && l.n !== String(n)) P('nav: the ' + id + ' link counts ' + l.n + ', expected ' + n); }
      const foot = await ev(() => (document.querySelector('.foot') || {}).textContent || '');
      for (const s of ['Discovery report', 'generated ' + Q.generated, Q.label, 'Read only: nothing was sent, posted or changed']) if (s && !foot.includes(s)) P('footer: "' + s + '" is missing');

      // overview
      const ov = await ev(() => { const k = {}; document.querySelectorAll('[data-kpi]').forEach(e => { k[e.dataset.kpi] = { v: ((e.querySelector('.kpi-v') || {}).textContent || '').replace(/[^\d.]/g, ''), t: e.textContent }; }); const t = s => ((document.querySelector(s) || {}).textContent || ''); return { k, lead: t('#lead'), read: t('#read'), skipped: t('#skipped'), consent: t('#consent'), banner: t('#partial-banner') }; });
      const kpiWant = { signals: Q.signals, patterns: Q.patterns.length, usecases: Q.cases.length, systems: Q.systems.length };
      for (const k of Object.keys(kpiWant)) if (!ov.k[k] || num(ov.k[k].v) !== kpiWant[k]) P('overview: the ' + k + ' KPI shows ' + (ov.k[k] ? ov.k[k].v : 'nothing') + ', expected ' + kpiWant[k]);
      if (ov.k.systems && !(ov.k.systems.t.includes(Q.inUse + ' in use') && ov.k.systems.t.includes(Q.later + ' considered or piloting'))) P('overview: the systems hint should say "' + Q.inUse + ' in use \u00b7 ' + Q.later + ' considered or piloting"');
      const top = Q.cases[0];
      if (!ov.lead.includes(fmtN(Q.patterns.length) + ' pattern') || (top && (!ov.lead.includes(top.name) || !ov.lead.includes('(score ' + top.score + ')')))) P('overview: the lead sentence should give the pattern count and the top use case with its score');
      for (const s of arr(obj(Q.run.consent).sources)) if (!ov.read.includes(s)) P('overview: "What was read" misses the source "' + s + '"');
      const S = obj(Q.B.signals);
      const counts = [[obj(S.mail).sent, 'sent mail'], [obj(S.meetings).total, 'meetings'], [obj(S.tasks).open != null || obj(S.tasks).done != null ? num(obj(S.tasks).open) + num(obj(S.tasks).done) : null, 'tasks'], [Q.docs.length, 'documents']];
      for (const [n, what] of counts) if (n != null && !ov.read.includes(fmtN(n))) P('overview: "What was read" should show the ' + what + ' count ' + n);
      const sens = num(obj(Q.run.skipped).sensitive);
      if (!ov.skipped.includes(fmtN(sens) + ' sensitive item')) P('overview: "What was skipped" should say "' + sens + ' sensitive items skipped"');
      for (const u of arr(obj(Q.run.skipped).unavailable)) if (!ov.skipped.includes(u)) P('overview: "What was skipped" misses "' + u + '"');
      for (const f of arr(obj(Q.run.consent).files)) if (!ov.consent.includes(f)) P('overview: the consent card misses the file ' + f);
      if (Q.partial && !ov.banner.includes('No use case chosen yet')) P('overview: the brief has no chosen use case, but the "No use case chosen yet" banner is missing');
      if (!Q.partial && ov.banner) P('overview: the "No use case chosen yet" banner shows although a use case is chosen');
      c.kpis = Object.fromEntries(Object.keys(ov.k).map(k => [k, num(ov.k[k].v)]));
      // the work-context strip under the KPIs: semantic models (and how many are ready for Copilot), content, starter skills
      const gl = await ev(() => Object.fromEntries(Array.from(document.querySelectorAll('[data-glance]')).map(e => [e.dataset.glance, { n: ((e.querySelector('.gv b') || {}).textContent || '').trim(), t: e.textContent }])));
      const glWant = { models: Q.models.length, content: Q.content.length, skills: Q.skills.length };
      for (const k of Object.keys(glWant)) {
        if (!glWant[k] && gl[k]) P('overview: the work-context strip shows ' + k + ' although the brief has none');
        if (glWant[k] && (!gl[k] || gl[k].n !== fmtN(glWant[k]))) P('overview: the work-context strip should count ' + glWant[k] + ' ' + k + ' (found ' + (gl[k] ? gl[k].n : 'nothing') + ')');
      }
      const readyN = Q.models.filter(m => copilotStatus(m.copilot) === 'ready').length;
      if (Q.models.length && gl.models && !gl.models.t.includes(fmtN(readyN) + ' ready for Copilot')) P('overview: the semantic models in the strip should say "' + readyN + ' ready for Copilot"');
      c.glance = Object.fromEntries(Object.keys(gl).map(k => [k, num(gl[k].n)]));
      await ev(() => window.scrollTo(0, 0)); await W(100);
      await shot('1-overview');

      // patterns: cards, literal text, strength, filters
      const pc = await ev(() => Array.from(document.querySelectorAll('.pcard[data-pattern]')).map(e => ({ id: e.dataset.pattern, text: e.textContent, on: e.querySelectorAll('.meter .d i.on').length })));
      if (pc.length !== Q.patterns.length) P('patterns: ' + pc.length + ' cards for ' + Q.patterns.length + ' patterns');
      for (const p of Q.patterns) {
        const card = pc.find(x => x.id === p.id);
        if (!card) { P('patterns: no card for ' + p.id); continue; }
        if (!card.text.includes(p.title)) P('patterns: the card for ' + p.id + ' does not show its title literally');
        if (card.on !== num(p.strength)) P('patterns: ' + p.id + ' shows strength ' + card.on + ', expected ' + p.strength);
        for (const s of arr(p.signals)) if (Q.themes[s] && !card.text.includes(Q.themes[s])) P('patterns: the card for ' + p.id + ' does not show its signal ' + s + ' literally ("' + Q.themes[s].slice(0, 40) + '")');
      }
      const visible = () => ev(() => Array.from(document.querySelectorAll('.pcard[data-pattern]')).filter(e => !e.hidden && e.getBoundingClientRect().height > 0).length);
      const countText = () => ev(() => (document.querySelector('#pattern-count') || {}).textContent || '');
      const M = Q.patterns.length;
      const kinds = [...new Set(Q.patterns.map(p => p.kind))], iqs = [...new Set(Q.patterns.flatMap(p => arr(p.iq).map(iqNorm)))];
      const chipsN = await ev(() => ({ kind: document.querySelectorAll('[data-filter-kind]').length, iq: document.querySelectorAll('[data-filter-iq]').length }));
      if (chipsN.kind !== kinds.length + 1 || chipsN.iq !== iqs.length + 1) P('patterns: expected ' + (kinds.length + 1) + ' kind chips and ' + (iqs.length + 1) + ' IQ chips (All + each one present), found ' + chipsN.kind + ' and ' + chipsN.iq);
      const kindPick = kinds.slice().sort((a, b) => Q.patterns.filter(p => p.kind === b).length - Q.patterns.filter(p => p.kind === a).length)[0];
      const iqPick = iqs.slice().sort((a, b) => Q.patterns.filter(p => p.kind === kindPick && arr(p.iq).map(iqNorm).includes(b)).length - Q.patterns.filter(p => p.kind === kindPick && arr(p.iq).map(iqNorm).includes(a)).length)[0];
      const fl = {};
      if (kindPick) {
        await page.click(`[data-filter-kind="${kindPick}"]`); await W(120);
        const want1 = Q.patterns.filter(p => p.kind === kindPick).length, got1 = await visible(), t1 = await countText();
        if (got1 !== want1 || !t1.includes('Showing ' + want1 + ' of ' + M)) P('patterns: the "' + kindPick + '" filter shows ' + got1 + ' cards ("' + t1.trim() + '"), expected ' + want1);
        await page.click(`[data-filter-iq="${iqPick}"]`); await W(120);
        const want2 = Q.patterns.filter(p => p.kind === kindPick && arr(p.iq).map(iqNorm).includes(iqPick)).length, got2 = await visible(), t2 = await countText();
        if (got2 !== want2 || !t2.includes('Showing ' + want2 + ' of ' + M)) P('patterns: "' + kindPick + '" with "' + iqPick + '" shows ' + got2 + ' cards ("' + t2.trim() + '"), expected ' + want2);
        const pressed = await ev(() => ({ k: Array.from(document.querySelectorAll('[data-filter-kind][aria-pressed="true"]')).map(b => b.dataset.filterKind), q: Array.from(document.querySelectorAll('[data-filter-iq][aria-pressed="true"]')).map(b => b.dataset.filterIq) }));
        if (pressed.k.join() !== kindPick || pressed.q.join() !== iqPick) P('patterns: the pressed chips do not match the filters (' + JSON.stringify(pressed) + ')');
        await scrollTo('[data-section="patterns"]'); await shot('2-patterns-filtered');
        await page.click('[data-filter-kind="all"]'); await W(120);
        const want3 = Q.patterns.filter(p => arr(p.iq).map(iqNorm).includes(iqPick)).length, got3 = await visible();
        if (got3 !== want3) P('patterns: the "' + iqPick + '" filter alone shows ' + got3 + ' cards, expected ' + want3);
        await page.click('[data-filter-iq="all"]'); await W(120);
        const got4 = await visible(), t4 = await countText();
        if (got4 !== M || !t4.includes('Showing ' + M + ' of ' + M)) P('patterns: All and All show ' + got4 + ' cards ("' + t4.trim() + '"), expected all ' + M);
        Object.assign(fl, { kind: kindPick, iq: iqPick, kindShown: got1, bothShown: got2, iqShown: got3, allShown: got4 });
      }
      c.patterns = { cards: pc.length, filter: fl };

      // use cases: cards, rank order, the IQ fit matrix
      const uc = await ev(() => ({ cards: Array.from(document.querySelectorAll('.uc-card[data-uc]')).map(e => ({ id: e.dataset.uc, rank: ((e.querySelector('.rank') || {}).textContent || '').trim(), role: e.getAttribute('role'), tab: e.getAttribute('tabindex'), pressed: e.getAttribute('aria-pressed') })),
        rows: Array.from(document.querySelectorAll('#iq-matrix tbody tr')).map(r => ({ id: r.dataset.rowUc, fits: Array.from(r.querySelectorAll('td[data-iq]')).map(td => !!td.querySelector('.fit:not(.no)')) })), sel: document.querySelector('#uc-detail').dataset.detailUc }));
      if (uc.cards.length !== Q.cases.length) P('use cases: ' + uc.cards.length + ' cards for ' + Q.cases.length + ' use cases');
      if (uc.cards.map(x => x.id).join() !== Q.cases.map(u => u.id).join()) P('use cases: the cards are not in rank order (' + uc.cards.map(x => x.id).join(', ') + ' instead of ' + Q.cases.map(u => u.id).join(', ') + ')');
      if (uc.cards.some((x, i) => x.rank !== String(Q.cases[i] && Q.cases[i].rank))) P('use cases: the rank numbers on the cards do not match the ranks');
      if (uc.cards.some(x => x.role !== 'button' || x.tab !== '0' || !/^(true|false)$/.test(x.pressed || ''))) P('use cases: every card needs role=button, tabindex=0 and aria-pressed');
      if (uc.sel !== Q.defaultSel) P('use cases: the detail opens on ' + uc.sel + ', expected ' + Q.defaultSel + (Q.chosen ? ' (the chosen one)' : ' (rank 1)'));
      if (uc.rows.length !== Q.cases.length) P('use cases: the IQ fit matrix has ' + uc.rows.length + ' rows for ' + Q.cases.length + ' use cases');
      for (const [i, u] of Q.cases.entries()) {
        const row = uc.rows[i];
        if (!row || row.id !== u.id) { P('use cases: matrix row ' + (i + 1) + ' should be ' + u.id); continue; }
        const want = UC_KEYS.map(k => truthy(obj(u.iq)[k]));
        if (row.fits.join() !== want.join()) P('use cases: the matrix row for ' + u.id + ' shows dots ' + row.fits.map(Number).join('') + ', expected ' + want.map(Number).join('') + ' (work, fabric, foundry, web, connectors, plugin)');
      }
      // the cards' work-context line ("2 models · 4 sources · 3 skills") when the use case has a grounding or starter skills
      const ucg = await ev(() => Object.fromEntries(Array.from(document.querySelectorAll('.uc-card[data-uc]')).map(e => [e.dataset.uc, ((e.querySelector('.uc-gs') || {}).textContent || '')])));
      for (const u of Q.cases) {
        const g = Q.ground(u), want = [g.models.length ? plural(g.models.length, 'model') : null, g.content.length ? plural(g.content.length, 'source') : null, g.skills.length ? plural(g.skills.length, 'skill') : null].filter(Boolean);
        const got = ucg[u.id] || '';
        if (want.some(x => !got.includes(x)) || (!want.length && got)) P('use cases: the card for ' + u.id + ' should show "' + (want.join(' \u00b7 ') || 'no work-context line') + '" (found "' + got + '")');
      }
      // select every use case by clicking its card
      const sel = {};
      for (const u of Q.cases) {
        await page.click(`.uc-card[data-uc="${u.id}"]`); await W(150);
        const d = await ev(() => { const el = document.querySelector('#uc-detail'); const st = Array.from(el.querySelectorAll('.evo-stage')); return { id: el.dataset.detailUc, text: el.textContent, stages: st.map(s => s.dataset.stage), titles: st.map(s => ((s.querySelector('.evo-title') || {}).textContent || '').trim()), texts: st.map(s => ((s.querySelector('.evo-text') || {}).textContent || '').trim()), start: st.filter(s => s.classList.contains('start')).map(s => s.dataset.stage),
          pressed: Array.from(document.querySelectorAll('.uc-card[aria-pressed="true"]')).map(e => e.dataset.uc), brief: !!el.querySelector('#brief'), note: ((el.querySelector('#brief-note') || {}).textContent || ''),
          today: el.querySelectorAll('#brief-today tbody tr[data-step]').length, elapsed: Array.from(el.querySelectorAll('#brief-today tbody tr[data-step]')).map(r => (r.lastElementChild || {}).textContent), hands: ((el.querySelector('#brief-today [data-total="hands"]') || {}).textContent || ''), kpis: el.querySelectorAll('#brief-kpis tbody tr').length, briefText: ((el.querySelector('#brief') || {}).textContent || '') }; });
        const r = { stages: d.stages.length };
        if (d.id !== u.id) P('use cases: clicking the card for ' + u.id + ' shows ' + d.id + ' in the detail');
        if (d.pressed.join() !== u.id) P('use cases: after selecting ' + u.id + ', aria-pressed is true on ' + (d.pressed.join(', ') || 'no card'));
        if (!d.text.includes(u.name)) P('use cases: the detail for ' + u.id + ' does not show its name');
        if (!d.text.includes(u.why)) P('use cases: the detail for ' + u.id + ' does not show its why');
        if (d.stages.join() !== Q.stages.map(s => s.stage).join()) P('use cases: the evolution of ' + u.id + ' has stages ' + d.stages.join(', ') + ', expected ' + Q.stages.map(s => s.stage).join(', '));
        if (d.titles.join('|') !== Q.stages.map(s => s.title).join('|')) P('use cases: the evolution titles of ' + u.id + ' differ from data.stages (' + d.titles.join(' | ') + ')');
        const evoText = Object.fromEntries(arr(u.evolution).map(e => [e.stage, e.text]));
        Q.stages.forEach((s, i) => { if (evoText[s.stage] && d.texts[i] !== evoText[s.stage]) P('use cases: the ' + s.stage + ' stage of ' + u.id + ' does not show its text'); });
        if (d.start.join() !== (START[u.shape] || '')) P('use cases: ' + u.id + ' (shape ' + u.shape + ') marks "Build this" on ' + (d.start.join() || 'nothing') + ', expected ' + START[u.shape]);
        // its grounding (semantic models and content, with status badges and opened counts) and its starter skills
        const gd = await ev(() => { const el = document.querySelector('#uc-detail'), q = s => Array.from(el.querySelectorAll(s));
          return { models: q('#ud-grounding [data-goto-model]').map(a => [a.dataset.gotoModel, a.textContent]), content: q('#ud-grounding [data-goto-content]').map(a => [a.dataset.gotoContent, a.textContent]),
            skills: q('#ud-skills [data-skill]').map(li => [li.dataset.skill, li.textContent, !!li.querySelector('[data-open-skill]')]), note: ((el.querySelector('#ud-grounding .gnote') || {}).textContent || '') }; });
        const g = Q.ground(u);
        if (gd.models.map(x => x[0]).join() !== g.models.join()) P('use cases: "Grounded in your work" of ' + u.id + ' lists the models ' + (gd.models.map(x => x[0]).join(', ') || 'none') + ', expected ' + (g.models.join(', ') || 'none'));
        if (gd.content.map(x => x[0]).join() !== g.content.join()) P('use cases: "Grounded in your work" of ' + u.id + ' lists the content ' + (gd.content.map(x => x[0]).join(', ') || 'none') + ', expected ' + (g.content.join(', ') || 'none'));
        if (gd.skills.map(x => x[0]).join() !== g.skills.join()) P('use cases: the starter skills of ' + u.id + ' are ' + (gd.skills.map(x => x[0]).join(', ') || 'none') + ', expected ' + (g.skills.join(', ') || 'none'));
        gd.models.forEach(([id, t]) => { const m = Q.models.find(x => x.id === id), lab = cap(String(obj(Q.labels.status)[copilotStatus(m && m.copilot)] || '')); if (m && (!t.includes(m.name) || !t.includes(lab))) P('use cases: the grounding of ' + u.id + ' should show ' + id + ' "' + m.name + '" with its status "' + lab + '"'); });
        gd.content.forEach(([id, t]) => { const rc = Q.content.find(x => x.id === id); if (rc && (!t.includes(rc.title) || !t.includes(openedText(rc.opened)))) P('use cases: the grounding of ' + u.id + ' should show ' + id + ' "' + rc.title + '" with "' + openedText(rc.opened) + '"'); });
        gd.skills.forEach(([id, t, open]) => { const k = Q.skills.find(x => x.id === id), wl = cap(String(obj(Q.labels.where)[k && k.where] || '')); if (k && (!t.includes(k.title) || !t.includes(k.name) || !t.includes(wl) || !open)) P('use cases: the starter skill ' + id + ' of ' + u.id + ' should show its title, its name, where to start it (' + wl + ') and an Open button'); });
        if (g.note && (g.models.length || g.content.length) && !gd.note.includes(g.note)) P('use cases: the grounding note of ' + u.id + ' is missing');
        Object.assign(r, { models: gd.models.length, content: gd.content.length, skills: gd.skills.length });
        const isChosen = !!(Q.chosen && Q.chosen.useCase === u.id);
        if (isChosen) {
          const T = arr(obj(Q.chosen.process).today), K = arr(Q.chosen.kpis);
          if (!d.brief) P('use cases: the chosen use case ' + u.id + ' does not show The brief (#brief)');
          if (d.today !== T.length) P('use cases: #brief-today has ' + d.today + ' step rows, expected ' + T.length);
          const wantEl = T.map(s => dur(Math.max(num(s.elapsed), num(s.minutes))));
          if (d.elapsed.map(x => String(x).trim()).join('|') !== wantEl.join('|')) P('use cases: the elapsed times read ' + d.elapsed.join(' | ') + ', expected ' + wantEl.join(' | '));
          const hands = T.reduce((t, s) => t + num(s.minutes), 0);
          if (!d.hands.includes(fmtN(hands) + ' min')) P('use cases: the hands-on total should be ' + hands + ' min (found "' + d.hands + '")');
          if (d.kpis !== K.length) P('use cases: #brief-kpis has ' + d.kpis + ' rows, expected ' + K.length);
          for (const a of arr(Q.chosen.approvals)) if (!d.briefText.includes(a.decision) || !d.briefText.includes(a.who)) P('use cases: the approval "' + a.decision + '" (' + a.who + ') is not shown in the brief');
          if (Q.chosen.humanDecision && !d.briefText.includes(Q.chosen.humanDecision)) P('use cases: the human decision is not shown in the brief');
          for (const q of arr(Q.chosen.openQuestions)) if (!d.briefText.includes(q)) P('use cases: the open question "' + q.slice(0, 40) + '" is missing from the brief');
          if (Q.chosen.plugin && !d.briefText.includes(Q.chosen.plugin.name)) P('use cases: the business plugin "' + Q.chosen.plugin.name + '" is missing from the brief');
          Object.assign(r, { today: d.today, kpis: d.kpis });
        } else {
          if (d.brief) P('use cases: ' + u.id + ' is not the chosen use case but shows a brief');
          if (!d.note.includes('Its brief is not complete yet')) P('use cases: ' + u.id + ' should say "Its brief is not complete yet\u2026"');
        }
        // Build this experience copies the prompt
        await ev(() => { window.__report.lastCopied = null; });
        await page.click('#build-btn');
        const status = await page.waitForFunction(() => { const s = document.querySelector('#copy-status'); return s && /Copied|blocked/i.test(s.textContent) ? s.textContent.trim() : false; }, null, { timeout: 6000 }).then(x => x.jsonValue(), () => '');
        let copied = null, how = 'clipboard';
        try { copied = await ev(() => navigator.clipboard.readText()); if (typeof copied === 'string') copied = copied.replace(/\r\n?/g, '\n'); } catch (e) { copied = null; }
        if (copied !== Q.prompts[u.id]) { copied = await ev(() => window.__report.lastCopied); how = 'lastCopied'; }
        if (copied !== Q.prompts[u.id]) P('use cases: Build this experience for ' + u.id + ' did not copy data.prompts.' + u.id + ' (got ' + (copied == null ? 'nothing' : JSON.stringify(String(copied).slice(0, 60))) + ')');
        else {
          const names = [u.name].concat(isChosen && Q.chosen.name ? [Q.chosen.name] : []);
          if (!names.some(n => copied.includes(n))) P('use cases: the copied prompt for ' + u.id + ' does not mention "' + u.name + '"');
          const skill = isChosen ? 'iq-experience-builder' : 'iq-use-case-discovery';
          if (!copied.includes(skill)) P('use cases: the copied prompt for ' + u.id + ' should ask for the ' + skill + ' skill');
        }
        if (!/Copied/.test(status)) P('use cases: no "Copied" confirmation after Build this experience (' + u.id + ')');
        r.copied = how;
        // Show the prompt opens and closes it
        await page.click('#prompt-btn'); await W(100);
        const pr = await ev(() => { const p = document.querySelector('#prompt-text'); return { shown: !!p && !p.hidden && p.getBoundingClientRect().height > 0, text: p ? p.textContent : '', exp: document.querySelector('#prompt-btn').getAttribute('aria-expanded') }; });
        if (!pr.shown || pr.text !== Q.prompts[u.id] || pr.exp !== 'true') P('use cases: Show the prompt does not show data.prompts.' + u.id + ' in #prompt-text');
        if (u.id === Q.cases[Q.cases.length - 1].id) { const lay = await ev(pageLayout, ONE_LINE); if (lay.beyond.length || !lay.detailFits || lay.cardOverflow.length) P('use cases: with the prompt open, the detail overflows: ' + lay.beyond.concat(lay.cardOverflow).slice(0, 3).join('; ')); }
        await page.click('#prompt-btn'); await W(80);
        if (await ev(() => !document.querySelector('#prompt-text').hidden)) P('use cases: Show the prompt does not close the prompt again');
        sel[u.id] = r;
      }
      c.useCases = sel;
      // keyboard: Enter on a focused card selects it; Tab reaches the cards with a visible focus ring
      const kbTarget = Q.cases.find(u => u.id !== Q.defaultSel);
      await page.click(`.uc-card[data-uc="${Q.defaultSel}"]`); await W(100);
      if (kbTarget) {
        await ev(() => { const rows = document.querySelectorAll('#iq-matrix tbody tr'); rows[rows.length - 1].focus(); });
        await page.keyboard.press('Tab'); await W(60);
        const kb = await ev(() => { const a = document.activeElement; const cs = getComputedStyle(a); return { uc: a && a.dataset ? a.dataset.uc : null, outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0 }; });
        if (kb.uc !== Q.cases[0].id) P('keyboard: Tab from the matrix should reach the first use-case card (reached ' + kb.uc + ')');
        else if (!kb.outline) P('keyboard: the focused use-case card shows no focus outline');
        await page.focus(`.uc-card[data-uc="${kbTarget.id}"]`); await page.keyboard.press('Enter'); await W(120);
        const kbSel = await ev(() => ({ d: document.querySelector('#uc-detail').dataset.detailUc, p: Array.from(document.querySelectorAll('.uc-card[aria-pressed="true"]')).map(e => e.dataset.uc).join() }));
        if (kbSel.d !== kbTarget.id || kbSel.p !== kbTarget.id) P('keyboard: Enter on the focused card ' + kbTarget.id + ' did not select it');
        c.keyboard = { enter: kbSel.d === kbTarget.id, focusRing: kb.outline };
        await scrollTo('#uc-detail'); await shot('3b-usecase-other');
        await page.click(`.uc-card[data-uc="${Q.defaultSel}"]`); await W(150);
      }
      await scrollTo('[data-section="usecases"]'); await shot('3-usecases');
      await scrollTo('#uc-detail'); await shot('4-usecase-detail');
      if (await ev(() => !!document.querySelector('#ud-work'))) { await scrollTo('#ud-work'); await shot('4b-usecase-grounding'); }
      if (Q.chosen) { await scrollTo('#brief'); await shot('5-brief'); }

      // systems and documents
      const sy = await ev(() => Array.from(document.querySelectorAll('tr.sys-row[data-system]')).map(r => ({ id: r.dataset.system, text: r.textContent })));
      if (sy.length !== Q.systems.length) P('systems: ' + sy.length + ' rows for ' + Q.systems.length + ' systems');
      const order = sy.map(r => STATUS_ORDER[(Q.systems.find(s => s.id === r.id) || {}).status] ?? 9);
      if (order.some((v, i) => i && v < order[i - 1])) P('systems: rows should run in use, piloting, considered, retiring');
      for (const s of Q.systems) { const r = sy.find(x => x.id === s.id); if (r && !r.text.includes(s.name)) P('systems: the row for ' + s.id + ' does not show its name literally'); }
      const dc = await ev(() => Array.from(document.querySelectorAll('.doc-card[data-doc]')).map(e => ({ id: e.dataset.doc, text: e.textContent })));
      if (dc.length !== Q.docs.length) P('documents: ' + dc.length + ' cards for ' + Q.docs.length + ' documents');
      for (const d of Q.docs) { const x = dc.find(y => y.id === d.id); if (!x) P('documents: no card for ' + d.id); else if (!x.text.includes(d.title)) P('documents: the card for ' + d.id + ' does not show its title literally'); }
      c.systems = sy.length; c.documents = dc.length;
      // the nav scrolls to a section and highlights it
      await page.click('.navlink[data-target="systems"]'); await W(400);
      const nv = await ev(() => ({ on: (document.querySelector('.navlink.on') || {}).dataset, top: Math.round(document.querySelector('[data-section="systems"]').getBoundingClientRect().top - document.getElementById('topbar').getBoundingClientRect().bottom) }));
      if (!nv.on || nv.on.target !== 'systems' || nv.top < -4 || nv.top > 60) P('nav: the Systems link should scroll to its section and highlight it (offset ' + nv.top + 'px, active ' + (nv.on && nv.on.target) + ')');
      await shot('6-systems');
      await scrollTo('[data-section="documents"]'); await shot('7-documents');
      await scrollTo('[data-section="method"]'); await shot('8-method');

      // ---------- the work context: semantic models, content you return to, starter skills ----------
      const wc = {};
      const copied = async sel => { await ev(() => { window.__report.lastCopied = null; }); await page.click(sel); return page.waitForFunction(() => window.__report.lastCopied, null, { timeout: 6000 }).then(x => x.jsonValue(), () => null); };
      const actOf = s => ev(q => { const c = document.querySelector(q), a = document.activeElement; return c && a && c.contains(a) && a.dataset ? a.dataset.act || null : null; }, s);
      if (Q.models.length) {
        const dm = await ev(() => ({ cards: Array.from(document.querySelectorAll('.bm-card[data-model]')).map(e => ({ id: e.dataset.model, status: e.dataset.status, badge: ((e.querySelector('.bm-top .badge.cs') || {}).textContent || '').trim(),
          checks: Array.from(e.querySelectorAll('[data-check]')).map(x => [x.dataset.check, x.dataset.value, x.textContent.trim()]), grounds: Array.from(e.querySelectorAll('[data-goto-uc]')).map(a => a.dataset.gotoUc), text: e.textContent })),
          legend: Array.from(document.querySelectorAll('#model-legend li[data-status]')).map(e => e.dataset.status) }));
        if (dm.cards.length !== Q.models.length) P('semantic models: ' + dm.cards.length + ' cards for ' + Q.models.length + ' models');
        if (dm.legend.join() !== 'ready,needs-prep,to-check,not-available') P('semantic models: the legend should explain the four statuses with a next step each (found ' + (dm.legend.join(', ') || 'none') + ')');
        for (const m of Q.models) {
          const card = dm.cards.find(x => x.id === m.id);
          if (!card) { P('semantic models: no card for ' + m.id); continue; }
          const st = copilotStatus(m.copilot), lab = cap(String(obj(Q.labels.status)[st] || ''));
          if (card.status !== st || card.badge !== lab) P('semantic models: ' + m.id + ' shows "' + card.badge + '" (' + card.status + '), expected "' + lab + '" (' + st + ')');
          const want = CHECKS.map(([k, l]) => { const v = ['yes', 'no', 'to-check'].includes(obj(m.copilot)[k]) ? obj(m.copilot)[k] : 'to-check'; return [k, v, l + ': ' + (v === 'to-check' ? 'to check' : v)]; });
          if (JSON.stringify(card.checks) !== JSON.stringify(want)) P('semantic models: the checks of ' + m.id + ' read ' + card.checks.map(x => x[2]).join(', ') + ', expected ' + want.map(x => x[2]).join(', '));
          for (const s of [m.name, m.generic, m.workspace, m.roleUse, obj(m.copilot).note, m.label]) if (truthy(s) && !card.text.includes(s)) P('semantic models: the card for ' + m.id + ' does not show "' + String(s).slice(0, 40) + '"');
          const use = obj(m.use), used = basis(use.count, use.basis, num(use.count) === 1 ? 'time' : 'times');
          if (use.count != null && !card.text.includes(used)) P('semantic models: the card for ' + m.id + ' should say how often it is used ("' + used + '")');
          if (truthy(m.roleUse) && !card.text.includes('How it helps your role')) P('semantic models: the card for ' + m.id + ' should say how it helps the role');
          const wantG = Q.cases.filter(u => arr(obj(u.grounding).models).includes(m.id)).map(u => u.id);
          if (card.grounds.join() !== wantG.join()) P('semantic models: ' + m.id + ' should link the use cases it grounds (' + (wantG.join(', ') || 'none') + '), found ' + (card.grounds.join(', ') || 'none'));
          for (const s of arr(m.systems).map(id => (Q.systems.find(x => x.id === id) || {}).name).filter(Boolean)) if (!card.text.includes(s)) P('semantic models: the card for ' + m.id + ' does not show the system "' + s + '" that feeds it');
        }
        const g0 = await ev(() => { const a = document.querySelector('.bm-card [data-goto-uc]'); return a ? a.dataset.gotoUc : null; });
        if (g0) {
          await page.click('.bm-card [data-goto-uc]'); await W(300);
          const d0 = await ev(() => ({ uc: document.querySelector('#uc-detail').dataset.detailUc, focus: document.activeElement === document.querySelector('#uc-detail') }));
          if (d0.uc !== g0 || !d0.focus) P('semantic models: a use-case link should open that use case\'s detail (' + g0 + '; the detail shows ' + d0.uc + ')');
        }
        await scrollTo('[data-section="data"]'); await shot('5d-semantic-models');
        wc.models = dm.cards.length;
      }
      if (Q.content.length) {
        const dcs = await ev(() => Array.from(document.querySelectorAll('.rc-card[data-content]')).map(e => ({ id: e.dataset.content, opened: ((e.querySelector('[data-opened]') || {}).textContent || ''), docs: Array.from(e.querySelectorAll('[data-doc]')).map(x => x.dataset.doc),
          grounds: Array.from(e.querySelectorAll('[data-goto-uc]')).map(a => a.dataset.gotoUc), path: ((e.querySelector('[data-iq-path]') || {}).textContent || '').trim(), text: e.textContent })));
        if (dcs.length !== Q.content.length) P('content: ' + dcs.length + ' cards for ' + Q.content.length + ' items');
        for (const rc of Q.content) {
          const card = dcs.find(x => x.id === rc.id);
          if (!card) { P('content: no card for ' + rc.id); continue; }
          if (!card.text.includes(rc.title)) P('content: the card for ' + rc.id + ' does not show its title literally');
          if (!card.opened.includes(openedText(rc.opened))) P('content: ' + rc.id + ' should say "' + openedText(rc.opened) + '" (found "' + card.opened.trim() + '")');
          if (truthy(rc.lastUsed) && !card.opened.includes('last used')) P('content: ' + rc.id + ' should say when it was last used');
          const wantDocs = arr(rc.documents).filter(id => Q.docs.some(d => d.id === id));
          if (card.docs.join() !== wantDocs.join()) P('content: ' + rc.id + ' should list the documents ' + (wantDocs.join(', ') || 'none') + ' (found ' + (card.docs.join(', ') || 'none') + ')');
          for (const d of Q.docs.filter(x => wantDocs.includes(x.id))) if (!card.text.includes(d.title)) P('content: ' + rc.id + ' should show the document "' + d.title + '"');
          const wantPath = rc.iqPath === 'foundry' ? 'Foundry IQ knowledge source' : rc.iqPath === 'work' ? 'Work IQ' : '';
          if (card.path !== wantPath) P('content: ' + rc.id + ' should carry the IQ path "' + wantPath + '" (found "' + card.path + '")');
          for (const s of [rc.location, rc.what, rc.label]) if (truthy(s) && !card.text.includes(s)) P('content: the card for ' + rc.id + ' does not show "' + String(s).slice(0, 40) + '"');
          const wantG = Q.cases.filter(u => arr(obj(u.grounding).content).includes(rc.id)).map(u => u.id);
          if (card.grounds.join() !== wantG.join()) P('content: ' + rc.id + ' should link the use cases it grounds (' + (wantG.join(', ') || 'none') + '), found ' + (card.grounds.join(', ') || 'none'));
        }
        await scrollTo('[data-section="content"]'); await shot('5e-content');
        wc.content = dcs.length;
      }
      if (Q.skills.length) {
        const sk = await ev(() => Array.from(document.querySelectorAll('.sk-card[data-skill]')).map(e => ({ id: e.dataset.skill, uc: e.dataset.skillUc, text: e.textContent, where: ((e.querySelector('.badge.where') || {}).textContent || '').trim(), edited: !!e.querySelector('[data-edited]'), acts: Array.from(e.querySelectorAll('.sk-acts [data-act]')).map(b => b.dataset.act).join() })));
        if (sk.length !== Q.skills.length) P('starter skills: ' + sk.length + ' cards for ' + Q.skills.length + ' skills');
        for (const k of Q.skills) {
          const card = sk.find(x => x.id === k.id);
          if (!card) { P('starter skills: no card for ' + k.id); continue; }
          const U = obj(k.uses), texts = [k.title, k.name, k.description, k.output].concat(arr(k.when), arr(k.steps), arr(k.guardrails).length ? arr(k.guardrails) : [Q.labels.guardrail], arr(U.data), arr(U.knowledge), arr(U.systems));
          for (const s of texts) if (truthy(s) && !card.text.includes(s)) P('starter skills: the card for ' + k.id + ' does not show "' + String(s).slice(0, 40) + '"');
          const wl = 'Start in ' + String(obj(Q.labels.where)[k.where] || obj(Q.labels.where)['copilot-chat'] || '');
          if (card.where !== wl) P('starter skills: ' + k.id + ' should say "' + wl + '" (found "' + card.where + '")');
          if (card.uc !== k.useCaseId) P('starter skills: the card for ' + k.id + ' belongs to ' + card.uc + ', expected ' + k.useCaseId);
          if (card.edited || card.acts !== 'edit,copy,download') P('starter skills: ' + k.id + ' should start unedited, with Edit, Copy SKILL.md and Download SKILL.md and no Reset (found ' + card.acts + ')');
        }
        // the page's SKILL.md generator matches discovery.py's skill_md, byte for byte
        const par = await ev(() => { const R = window.__report, D = R.data; return D.skills.map(s => ({ id: s.id, pure: R.skillMd(s) === D.skillMd[s.id], live: R.skillMd(s.id) === D.skillMd[s.id] })); });
        const bad = par.filter(x => !x.pure || !x.live).map(x => x.id);
        if (bad.length) P('starter skills: skillMd() differs from data.skillMd (discovery.py) for ' + bad.join(', '));
        wc.skills = sk.length; wc.skillMdParity = (par.length - bad.length) + ' of ' + par.length;
        // the filter chips: All, then one per use case with skills, by rank
        const withSkills = Q.cases.filter(u => Q.skills.some(k => k.useCaseId === u.id));
        const chipIds = await ev(() => Array.from(document.querySelectorAll('[data-filter-skill]')).map(b => b.dataset.filterSkill));
        if (chipIds.join() !== ['all'].concat(withSkills.map(u => u.id)).join()) P('starter skills: the filter chips should be All and one per use case with skills, by rank (found ' + chipIds.join(', ') + ')');
        const shown = () => ev(() => ({ ids: Array.from(document.querySelectorAll('.sk-card[data-skill]')).filter(e => !e.hidden && e.getBoundingClientRect().height > 0).map(e => e.dataset.skill), pressed: Array.from(document.querySelectorAll('[data-filter-skill][aria-pressed="true"]')).map(b => b.dataset.filterSkill).join(), count: ((document.getElementById('skill-count') || {}).textContent || '').trim() }));
        const pick = withSkills.slice().sort((a, b) => Q.skills.filter(k => k.useCaseId === b.id).length - Q.skills.filter(k => k.useCaseId === a.id).length)[0];
        if (pick) {
          await page.click(`[data-filter-skill="${pick.id}"]`); await W(120);
          const f1 = await shown(), want1 = Q.skills.filter(k => k.useCaseId === pick.id).map(k => k.id);
          if (f1.ids.slice().sort().join() !== want1.slice().sort().join() || f1.pressed !== pick.id || !f1.count.includes('Showing ' + want1.length + ' of ' + Q.skills.length)) P('starter skills: the ' + pick.id + ' filter shows ' + (f1.ids.join(', ') || 'nothing') + ' ("' + f1.count + '"), expected ' + want1.join(', '));
          await page.click('[data-filter-skill="all"]'); await W(120);
          const f2 = await shown();
          if (f2.ids.length !== Q.skills.length || f2.pressed !== 'all') P('starter skills: All should show every skill again (' + f2.ids.length + ' shown)');
          wc.filter = { useCase: pick.id, shown: f1.ids.length, all: f2.ids.length };
        }
        await scrollTo('[data-section="skills"]'); await shot('5b-skills');
        // from the use case: a grounding link reaches its card; Open reaches the skill, filtered to the use case, and focuses it
        const tk = Q.skills.find(k => Q.chosen && k.useCaseId === Q.chosen.useCase) || Q.skills.find(k => Q.cases.some(u => u.id === k.useCaseId)) || Q.skills[0];
        if (Q.cases.some(u => u.id === tk.useCaseId)) {
          await page.click(`.uc-card[data-uc="${tk.useCaseId}"]`); await W(150);
          const gm = await ev(() => { const a = document.querySelector('#ud-grounding [data-goto-model], #ud-grounding [data-goto-content]'); return a ? [a.dataset.gotoModel ? 'bm-card' : 'rc-card', a.dataset.gotoModel || a.dataset.gotoContent] : null; });
          if (gm) {
            await page.click('#ud-grounding .gitem'); await W(400);
            if (!(await ev(([c, i]) => { const a = document.activeElement; return !!a && a.classList.contains(c) && (a.dataset.model || a.dataset.content) === i; }, gm))) P('use cases: an item in "Grounded in your work" should take you to its card (' + gm[1] + ')');
          }
          await page.click(`#ud-skills [data-open-skill="${tk.id}"]`); await W(400);
          const os = await ev(i => { const c = document.querySelector('.sk-card[data-skill="' + i + '"]'); return { filter: window.__report.skillFilter, focus: document.activeElement === c, top: Math.round(c.getBoundingClientRect().top - document.getElementById('topbar').getBoundingClientRect().bottom) }; }, tk.id);
          if (os.filter !== tk.useCaseId || !os.focus || os.top < -4 || os.top > 80) P('use cases: Open on ' + tk.id + ' should filter Starter skills to ' + tk.useCaseId + ', scroll to the skill and focus it (filter ' + os.filter + ', focused ' + os.focus + ', ' + os.top + 'px below the bar)');
          await page.click('[data-filter-skill="all"]'); await W(100);
        }
        // the edit form, at every size: labeled fields, focus on the name, nothing past the edge
        const sel = `.sk-card[data-skill="${tk.id}"]`;
        await page.click(`${sel} [data-act="edit"]`); await W(150);
        const f0 = await ev(s => { const c = document.querySelector(s), a = document.activeElement, v = c.querySelector('.sk-view');
          return { form: !!c.querySelector('.sk-form'), viewHidden: !v || v.hidden, field: a && a.dataset ? a.dataset.field || null : null, save: !(c.querySelector('[data-act="save"]') || {}).disabled,
            labels: Array.from(c.querySelectorAll('.sk-form [data-field]')).every(el => { const l = el.id && document.querySelector('label[for="' + el.id + '"]'); return !!(l && l.textContent.trim()); }) }; }, sel);
        if (!f0.form || !f0.viewHidden) P('starter skills: Edit should open the form in place of the skill\'s text');
        if (f0.field !== 'name') P('starter skills: Edit should move focus to the name field (focus is on ' + f0.field + ')');
        if (!f0.labels) P('starter skills: every field of the edit form needs a label');
        if (!f0.save) P('starter skills: Save should be on while the skill is unchanged');
        await scrollTo(sel); await shot('5c-skill-edit');
        const LF = await ev(pageLayout, ONE_LINE), lf = LF.beyond.concat(LF.cardOverflow, LF.wrapped, LF.clipped, LF.overlap.formFields);
        if (LF.scrollW > LF.vw + 1 || lf.length) P('starter skills: with the edit form open the layout breaks: ' + (lf.slice(0, 3).join('; ') || 'the page scrolls sideways'));
        if (w !== VIEWPORTS[0][0]) {
          await page.click(`${sel} [data-act="cancel"]`); await W(120);
          if (await ev(s => !!document.querySelector(s + ' .sk-form'), sel) || (await actOf(sel)) !== 'edit') P('starter skills: Cancel should close the form and return focus to Edit');
        } else {
          // the whole flow, once: a valid edit, Copy, Download, Copy all (JSON), the prompt, the rules, Cancel, Reset, a reload, Reset all edits
          const id = tk.id, uid = tk.useCaseId, orig = String(Q.skillMd[id]), max = num(Q.labels.descriptionMax) || 1000;
          const newDesc = String(tk.description).slice(0, max - 100) + ' Edited in the check: it keeps "quotes" and a back\\slash.';
          await page.fill(`${sel} [data-field="description"]`, newDesc); await W(150);
          const e1 = await ev(s => { const f = document.querySelector(s + ' .sk-form'); return { ctr: ((f.querySelector('[data-counter="description"]') || {}).textContent || ''), save: f.querySelector('[data-act="save"]').disabled }; }, sel);
          const counter = Array.from(newDesc).length.toLocaleString('en-US') + ' / ' + max.toLocaleString('en-US');
          if (!e1.ctr.includes(counter)) P('starter skills: the description counter reads "' + e1.ctr + '", expected "' + counter + '"');
          if (e1.save) P('starter skills: Save is off after a valid edit');
          await page.click(`${sel} [data-act="save"]`); await W(200);
          const e2 = await ev(s => { const c = document.querySelector(s); return { form: !!c.querySelector('.sk-form'), desc: ((c.querySelector('[data-part="description"]') || {}).textContent || ''), edited: !!c.querySelector('[data-edited]'), reset: !!c.querySelector('[data-act="reset"]'), resetAll: !document.getElementById('skills-reset').hidden }; }, sel);
          if (e2.form || (await actOf(sel)) !== 'edit') P('starter skills: Save should close the form and return focus to Edit');
          if (e2.desc !== newDesc || !e2.edited || !e2.reset || !e2.resetAll) P('starter skills: after Save the card should show the new description, an Edited badge, Reset and Reset all edits');
          const md = await copied(`${sel} [data-act="copy"]`), live = await ev(i => window.__report.skillMd(i), id);
          const said = await page.waitForFunction(s => { const e = document.querySelector(s + ' [data-skill-status]'); return e && /Copied/.test(e.textContent); }, sel, { timeout: 6000 }).then(() => true, () => false);
          const want2 = orig.replace('\ndescription: ' + JSON.stringify(String(tk.description)) + '\n', () => '\ndescription: ' + JSON.stringify(newDesc) + '\n').replace('\n\n' + tk.description + '\n\n', () => '\n\n' + newDesc + '\n\n');
          if (!said) P('starter skills: no "Copied" after Copy SKILL.md');
          if (md !== live) P('starter skills: Copy SKILL.md did not copy the skill\'s SKILL.md');
          if (!String(md).includes('\ndescription: ' + JSON.stringify(newDesc) + '\n') || !String(md).includes('\n\n' + newDesc + '\n\n')) P('starter skills: the copied SKILL.md should carry the edited description in the frontmatter (JSON-quoted) and in the body');
          if (live !== want2) P('starter skills: after editing the description, the SKILL.md differs from discovery.py\'s in more than the description');
          let dl = { name: null, text: null, how: 'download event' };
          try {
            const [d] = await Promise.all([page.waitForEvent('download', { timeout: 8000 }), page.click(`${sel} [data-act="download"]`)]);
            const p = await d.path();
            dl = { name: d.suggestedFilename(), text: p ? fs.readFileSync(p, 'utf8') : null, how: 'download event' };
          } catch (e) { const x = await ev(() => window.__report.lastDownload); dl = { name: x && x.filename, text: x && x.text, how: 'lastDownload' }; }
          if (dl.name !== 'SKILL.md') P('starter skills: Download SKILL.md saves "' + dl.name + '", expected SKILL.md');
          if (dl.text !== live) P('starter skills: the downloaded SKILL.md differs from the generated one');
          let J = null;
          try { J = JSON.parse(await copied('#skills-json')); } catch (e) { J = null; }
          if (!J) P('starter skills: Copy all (JSON) did not copy JSON');
          else {
            const kind = String(Q.labels.kind || 'microsoft-iq-starter-skills');
            if (J.kind !== kind || J.version !== 1 || arr(J.skills).length !== Q.skills.length) P('starter skills: Copy all (JSON) should hold {"kind": "' + kind + '", "version": 1} and ' + Q.skills.length + ' skills');
            if (!arr(J.skills).every(s => Object.keys(obj(s)).join() === CANON.join())) P('starter skills: each skill in Copy all (JSON) should have exactly ' + CANON.join(', ') + ' (no id or useCaseId)');
            Q.skills.forEach((k, i) => { const want = {}; CANON.forEach(f => { want[f] = k[f]; }); if (k.id === id) want.description = newDesc; if (JSON.stringify(arr(J.skills)[i]) !== JSON.stringify(want)) P('starter skills: Copy all (JSON) holds ' + k.id + ' differently from the resolved skill' + (k.id === id ? ' with the edited description' : '')); });
          }
          await page.click(`.uc-card[data-uc="${uid}"]`); await W(150);
          const bp = await copied('#build-btn'), pre = await ev(() => (document.querySelector('#prompt-text') || {}).textContent), list = await ev(() => ((document.querySelector('#ud-skills') || {}).textContent || ''));
          const headP = Q.prompts[uid] + '\n\n' + EDITED_NOTE + '\n';
          let ej = null;
          if (typeof bp === 'string' && bp.startsWith(headP)) { try { ej = JSON.parse(bp.slice(headP.length)); } catch (e) { ej = null; } }
          if (!Array.isArray(ej) || ej.length !== 1 || ej[0].id !== id || ej[0].description !== newDesc || Object.keys(ej[0]).join() !== 'id,name,title,description,when,steps,output,guardrails') P('starter skills: after the edit, Build this experience for ' + uid + ' should copy data.prompts.' + uid + ', a blank line, "' + EDITED_NOTE.slice(0, 36) + '..." and the edited skill as JSON');
          if (pre !== bp) P('starter skills: after an edit, Show the prompt should show what Build this experience copies');
          if (!list.includes('Edited')) P('starter skills: the use case\'s starter skills should mark ' + id + ' as Edited');
          const other = Q.cases.find(u => u.id !== uid);
          if (other && (await ev(i => window.__report.prompt(i), other.id)) !== Q.prompts[other.id]) P('starter skills: ' + other.id + ' has no edited skill, so its prompt should stay data.prompts.' + other.id);
          // the rules: a bad name and a description over the limit turn Save off, with a visible and announced message; Cancel discards
          await page.click(`${sel} [data-act="edit"]`); await W(150);
          await page.fill(`${sel} [data-field="name"]`, 'Bad Name'); await W(150);
          const v1 = await ev(s => { const f = document.querySelector(s + ' .sk-form'), m = f.querySelector('[data-form-msg]'); return { save: f.querySelector('[data-act="save"]').disabled, msg: m ? m.textContent : '', shown: !!m && m.getBoundingClientRect().height > 0, invalid: f.querySelector('[data-field="name"]').getAttribute('aria-invalid'), err: ((f.querySelector('[data-err="name"]') || {}).textContent || '') }; }, sel);
          if (!v1.save || !/Name/.test(v1.msg) || !v1.shown || v1.invalid !== 'true' || !v1.err) P('starter skills: the name "Bad Name" should turn Save off, with a visible message, an error under the field and aria-invalid');
          if (!(await page.waitForFunction(() => /Save is off/.test((document.getElementById('sr-live') || {}).textContent || ''), null, { timeout: 6000 }).then(() => true, () => false))) P('starter skills: the reason Save is off is not announced (#sr-live)');
          await page.fill(`${sel} [data-field="name"]`, String(tk.name));
          await page.fill(`${sel} [data-field="description"]`, 'A description that runs on and on. '.repeat(Math.ceil((max + 200) / 35))); await W(150);
          const v2 = await ev(s => { const f = document.querySelector(s + ' .sk-form'), c = f.querySelector('[data-counter="description"]'); return { save: f.querySelector('[data-act="save"]').disabled, msg: ((f.querySelector('[data-form-msg]') || {}).textContent || ''), over: !!c && c.classList.contains('over') }; }, sel);
          if (!v2.save || !/Description/.test(v2.msg) || !v2.over) P('starter skills: a description over ' + max + ' characters should turn Save off, mark the counter and say why');
          await scrollTo(sel); await shot('5f-skill-invalid');
          await page.click(`${sel} [data-act="cancel"]`); await W(150);
          const v3 = await ev(s => { const c = document.querySelector(s); return { form: !!c.querySelector('.sk-form'), desc: ((c.querySelector('[data-part="description"]') || {}).textContent || ''), name: ((c.querySelector('[data-part="name"]') || {}).textContent || '').trim() }; }, sel);
          if (v3.form || (await actOf(sel)) !== 'edit') P('starter skills: Cancel should close the form and return focus to Edit');
          if (v3.desc !== newDesc || v3.name !== tk.name) P('starter skills: Cancel should discard the draft and keep the saved text');
          // Reset brings back the brief's text, and the prompt becomes data.prompts again
          await page.click(`${sel} [data-act="reset"]`); await W(150);
          const r1 = await ev(i => { const c = document.querySelector('.sk-card[data-skill="' + i + '"]'); return { md: window.__report.skillMd(i), edited: window.__report.edited(), badge: !!c.querySelector('[data-edited]') }; }, id);
          if (r1.md !== orig || r1.edited.length || r1.badge) P('starter skills: Reset should bring back the brief\'s text (skillMd equal to data.skillMd, no Edited badge)');
          if ((await actOf(sel)) !== 'edit') P('starter skills: after Reset, focus should return to Edit');
          if ((await copied('#build-btn')) !== Q.prompts[uid]) P('starter skills: with nothing edited, Build this experience for ' + uid + ' should copy data.prompts.' + uid + ' exactly');
          // edits survive a reload; Reset all edits clears them, in the page and in storage
          const second = Q.skills.find(k => k.id !== id), sel2 = `.sk-card[data-skill="${second.id}"]`;
          const newTitle = String(tk.title).slice(0, 48) + ' (edited)', desc2 = String(second.description).slice(0, max - 20) + ' Edited too.';
          await page.click(`${sel} [data-act="edit"]`); await W(120);
          await page.fill(`${sel} [data-field="title"]`, newTitle); await page.click(`${sel} [data-act="save"]`); await W(150);
          await page.click(`${sel2} [data-act="edit"]`); await W(120);
          await page.fill(`${sel2} [data-field="description"]`, desc2); await page.click(`${sel2} [data-act="save"]`); await W(150);
          const ready2 = () => page.waitForFunction(() => window.__report && document.querySelector('#uc-detail[data-detail-uc]'), null, { timeout: 15000 }).catch(() => {});
          await page.reload(); await ready2();
          const rl = await ev(([a, b]) => { const R = window.__report, ca = document.querySelector('.sk-card[data-skill="' + a + '"]');
            return { edited: R.edited().slice().sort(), title: R.skill(a).title, desc: R.skill(b).description, shown: ((ca && ca.querySelector('[data-part="title"]')) || {}).textContent || '', badge: !!(ca && ca.querySelector('[data-edited]')), resetAll: !document.getElementById('skills-reset').hidden }; }, [id, second.id]);
          if (rl.edited.join() !== [id, second.id].sort().join() || rl.title !== newTitle || rl.desc !== desc2 || rl.shown !== newTitle || !rl.badge || !rl.resetAll) P('starter skills: edits should survive a reload (found ' + JSON.stringify(rl).slice(0, 160) + ')');
          await page.click('#skills-reset'); await W(200);
          const ra = await ev(() => { const R = window.__report, D = R.data; let stored = null; try { stored = localStorage.getItem(R.storageKey); } catch (e) { stored = 'unavailable'; }
            return { edited: R.edited(), same: D.skills.every(s => R.skillMd(s.id) === D.skillMd[s.id]), hidden: document.getElementById('skills-reset').hidden, focus: (document.activeElement || {}).id, stored, badges: document.querySelectorAll('.sk-card [data-edited]').length }; });
          if (ra.edited.length || !ra.same || !ra.hidden || ra.badges || ra.stored !== null) P('starter skills: Reset all edits should clear every edit, in the page and in storage (' + JSON.stringify(ra) + ')');
          if (ra.focus !== 'skills-json') P('starter skills: after Reset all edits, focus should move to Copy all (JSON)');
          await page.reload(); await ready2();
          if ((await ev(() => window.__report.edited().length)) !== 0) P('starter skills: after Reset all edits and a reload, skills are still edited');
          wc.editFlow = { download: dl.how, json: !!J, prompt: Array.isArray(ej), reload: rl.edited.length, resetAll: ra.edited.length === 0 };
        }
      }
      if (Object.keys(wc).length) c.workContext = wc;

      // signals to agents: the graph and its lines (stated, or suggested with the words they matched), selection, the IQ filter, the growth
      // path, play, the lanes and the IQ cards; the team lens when a manager turned it on; the growth band; Enhance with Copilot
      if (Q.rx) {
        const R = Q.rx, foc = R.focus, meE = R.edges.filter(e => e.lens !== 'team'), tmE = R.edges.filter(e => e.lens === 'team'), rc = {};
        const fu = Q.cases.find(u => u.id === foc) || {}, build = START[fu.shape] || '', GR = arr(R.growth[foc]), step = k => obj(GR.find(s => obj(s).kind === k));
        await scrollTo('[data-section="reasoning"]');
        const G = await ev(() => { const q = s => Array.from(document.querySelectorAll(s)), gr = document.getElementById('rg-graph'), g = gr ? gr.getBoundingClientRect() : { left: 0, right: 0 };
          return { nodes: q('.rg-n').filter(n => !n.hidden).map(n => n.dataset.node), edges: q('#rg-edges path').length, sug: q('#rg-edges path.sug').length,
            sel: (document.querySelector('.rg-n.sel') || { dataset: {} }).dataset.node, steps: q('#gp-block .gp-s > b').map(b => b.textContent),
            paths: q('#gp-block .gp-paths li > b').map(b => b.firstChild.textContent), stage: q('.rg-ch .stg').map(s => s.textContent),
            badges: q('#reasoning .badge.sug').map(b => b.textContent), learn: q('#gp-block .gp-learn q').map(x => x.textContent),
            far: q('#rg-edges path').filter(p => { const b = p.getBoundingClientRect(); return b.right > g.right + 2 || b.left < g.left - 2; }).length,
            ovs: q('#ovs .ovs-s li').length, lens: !!document.querySelector('.rg-sb[data-grp="Lens"]'), text: document.body.innerText }; });
        const wantNodes = R.sources.filter(s => s.lens !== 'team').length + Q.patterns.filter(p => R.edges.some(e => e.to === 'P:' + p.id || e.from === 'P:' + p.id)).length + Q.cases.length + 4;
        if (G.ovs !== 4) P('overview: the "How we got here" strip should show the four stages: Signals, Use case, IQ, Agents');
        if (G.nodes.length !== wantNodes) P('signals to agents: the graph has ' + G.nodes.length + ' nodes, expected ' + wantNodes);
        if (G.edges !== meE.length || G.sug !== meE.filter(e => e.kind === 'suggested').length) P('signals to agents: ' + G.edges + ' lines (' + G.sug + ' dashed), expected ' + meE.length + ' (' + meE.filter(e => e.kind === 'suggested').length + ' suggested)');
        if (G.far) P('signals to agents: ' + G.far + ' lines run outside the graph');
        if (G.sel !== 'U:' + foc) P('signals to agents: the graph should open on ' + foc + ' (found ' + G.sel + ')');
        if (G.stage.join('|') !== '1Signals|1Signals|2Use case|3IQ') P('signals to agents: the columns should carry the stages 1 Signals, 1 Signals, 2 Use case, 3 IQ (found ' + G.stage.join(', ') + ')');
        if (G.steps.join('|') !== GROWTH.join('|')) P('growth path: the steps read ' + G.steps.join(' > ') + ', expected ' + GROWTH.join(' > '));
        if (G.paths.join('|') !== arr(step('real').paths).map(x => obj(x).name).join('|')) P('growth path: Make it real shows ' + (G.paths.join(', ') || 'no paths'));
        const wantLearn = arr(step('scale').learn).map(k => LEARN_AGENTS[k]).filter(Boolean);
        if (G.learn.join('|') !== wantLearn.join('|')) P('growth path: Scale with agents should quote Microsoft Learn exactly (found ' + G.learn.join(' | ') + ')');
        if (G.badges.some(b => !/^suggested \u00b7 matched \u201c/.test(b))) P('signals to agents: a suggested link should read: suggested \u00b7 matched \u201cword\u201d (found ' + G.badges.find(b => !/^suggested \u00b7 matched \u201c/.test(b)) + ')');
        if (/Accelerator|make-it-real/i.test(G.text)) P('text: the report names a path this edition never shows (an accelerator, or the make-it-real skill)');
        if (G.lens !== Q.team) P('team lens: the Me / Me and my team switch should show only when the team lens is on');
        const colored = await ev(rgbs => Array.from(document.querySelectorAll('#reasoning *, #team *, .enh *, #ovs *, #evo-band *')).filter(e => Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim()) && rgbs.includes(getComputedStyle(e).color)).map(e => e.tagName.toLowerCase() + '.' + e.className + ' "' + e.textContent.trim().slice(0, 30) + '"'), IQ_RGB);
        if (colored.length) P('signals to agents: an IQ color is used on text (it belongs on dots, rules and fills): ' + colored.slice(0, 3).join('; '));
        await shot('r1-reasoning');
        // a pattern lights its path; the IQ filter opens the IQ's panel, quoting Learn; its link brings the IQ card under the bar
        const pid = (meE.find(e => e.to === 'U:' + foc) || {}).from;
        if (pid) {
          await page.click('.rg-n[data-node="' + pid + '"]'); await W(250);
          const pp = await ev(() => ({ dim: document.querySelectorAll('.rg-n.dim').length, on: document.querySelectorAll('#rg-edges path.on').length, sigs: document.querySelectorAll('#rg-side .rg-sig').length }));
          if (!pp.dim || !pp.on || !pp.sigs) P('signals to agents: selecting a pattern should light its path, dim the rest and list its signals (' + JSON.stringify(pp) + ')');
        }
        await page.click('.rg-sb[data-v="fabric"]'); await W(250);
        const fq = await ev(() => ({ q: (document.querySelector('#rg-side blockquote') || {}).textContent, link: (document.querySelector('#rg-side a.lcite') || {}).href, sug: !!document.querySelector('#rg-side .fsug') }));
        if (fq.q !== LEARN_IQ.fabric || fq.link !== LEARN_URL.iq) P('signals to agents: the Fabric IQ panel should quote Microsoft Learn exactly, with its link (found "' + fq.q + '")');
        if (fq.sug !== !!obj(R.iqmap.fabric).suggest) P('signals to agents: the Fabric IQ note should show in its panel only when no semantic model Copilot can answer from turned up');
        await page.click('#rg-side .rs-go a'); await W(700);
        const jump = await ev(() => { const el = document.getElementById('iqc-fabric'); if (!el) return null; const r = el.getBoundingClientRect(), tb = document.getElementById('topbar').getBoundingClientRect().bottom;
          return { inside: !!el.closest('#reasoning'), top: Math.round(r.top - tb), flash: el.classList.contains('flash') }; });
        if (!jump || !jump.inside || jump.top < -4 || jump.top > 60 || !jump.flash) P('signals to agents: the IQ panel\u2019s link should bring the IQ card, inside the section, under the bar and flash it (' + JSON.stringify(jump) + ')');
        await page.click('.rg-sb[data-v="all"]'); await W(150);
        await scrollTo('[data-section="reasoning"]');
        await page.click('.rg-n[data-node="U:' + foc + '"]'); await W(250);
        // the growth path names the evolution stages each step covers, and marks the one Build this experience shows
        const GP = await ev(() => ({ steps: Array.from(document.querySelectorAll('#gp-block .gp-s')).map(li => ({ kind: li.dataset.kind, stages: Array.from(li.querySelectorAll('.gp-stg .badge.stg')).map(b => b.dataset.stage),
          build: Array.from(li.querySelectorAll('.gp-stg .badge.stg')).filter(b => b.querySelector('.bt')).map(b => b.dataset.stage) })), today: !!document.querySelector('#gp-block .gp-today') }));
        GP.steps.forEach(g => { const want = arr(step(g.kind).stages).join(); if (g.stages.join() !== want) P('growth path: ' + g.kind + ' names the stages ' + (g.stages.join() || 'none') + ', expected ' + (want || 'none')); });
        if (GP.steps.flatMap(g => g.build).join() !== build) P('growth path: "Build this" sits on ' + (GP.steps.flatMap(g => g.build).join() || 'nothing') + ', expected ' + build + ' (shape ' + fu.shape + ')');
        if (GP.today !== truthy(obj(R.growthMeta[foc]).today)) P('growth path: the Today line should show the use case\u2019s Today stage');
        // the team lens: off by default, its themes join on the left when the manager turns it on
        if (Q.team) {
          await page.click('.rg-sb[data-v="team"]'); await W(350);
          const T = await ev(() => ({ node: Array.from(document.querySelectorAll('.rg-n')).some(n => n.dataset.node === 'S:team' && !n.hidden), team: document.querySelectorAll('#rg-edges path.team').length }));
          if (!T.node || T.team !== tmE.length) P('team lens: "Me and my team" should show the team and its ' + tmE.length + ' lines (found ' + T.team + ')');
          await page.click('.rg-n[data-node="S:team"]'); await W(250);
          await shot('r2-team-lens');
          await page.click('.rg-sb[data-v="me"]'); await W(300);
          if (await ev(() => document.querySelectorAll('#rg-edges path.team').length)) P('team lens: the team\u2019s lines remain after switching back to Me');
          await page.click('.rg-n[data-node="U:' + foc + '"]'); await W(200);
        }
        // play the reasoning (one step every 900 ms with reduced motion)
        if (w === VIEWPORTS[0][0] && R.play.length) {
          await page.click('#rg-play'); await W(300);
          const p1 = await ev(() => ({ play: document.getElementById('rg-graph').dataset.play, wait: document.querySelectorAll('.rg-col.wait').length, cap: document.querySelector('#rg-cap span').textContent }));
          if (p1.play !== '0' || p1.wait !== 3 || p1.cap !== obj(R.play[0]).text) P('play: the first step should light the first column and caption it (' + JSON.stringify(p1).slice(0, 140) + ')');
          const last = await page.waitForFunction(t => document.querySelector('#rg-cap span').textContent === t, obj(R.play[R.play.length - 1]).text, { timeout: 9000 }).then(() => true, () => false);
          const end = await page.waitForFunction(() => document.getElementById('rg-graph').dataset.play === undefined && document.querySelector('#rg-play .bl').textContent === 'Play the reasoning', null, { timeout: 6000 }).then(() => true, () => false);
          if (!last || !end) P('play: it should reach its last step, then end and reset (last step ' + last + ', ended ' + end + ')');
          rc.play = { steps: R.play.length, ended: end };
        }
        // the lanes: one row per use case, four cells, instead of the graph
        await page.click('#rg-listbtn'); await W(250);
        const LN = await ev(() => ({ rows: document.querySelectorAll('#rgl > li').length, cells: Array.from(document.querySelectorAll('#rgl > li')).every(li => li.querySelectorAll(':scope > .cell').length === 4), graph: document.getElementById('rg-body').hidden }));
        if (LN.rows !== Q.cases.length || !LN.cells || !LN.graph) P('lanes: "Read as lanes" should show one row of four cells per use case instead of the graph (' + JSON.stringify(LN) + ')');
        await shot('r3-lanes');
        await page.click('#rg-listbtn'); await W(300);
        const back = await ev(() => document.querySelectorAll('#rg-edges path').length);
        if (back !== meE.length) P('lanes: back on the graph, ' + back + ' lines instead of ' + meE.length);
        // the IQ cards, inside Signals to agents: Learn's line for each IQ, where it comes back in the work, and the Fabric IQ note
        await scrollTo('#iqmap');
        const M = await ev(() => Array.from(document.querySelectorAll('#reasoning #iqmap .iqm-c')).map(el => ({ iq: el.dataset.iq, q: (el.querySelector('.iqm-q') || {}).textContent, sc: el.querySelectorAll('.iqm-sc li').length, sug: !!el.querySelector('.fsug') })));
        if (M.map(x => x.iq).join() !== IQ4.join()) P('IQ cards: expected Work IQ, Fabric IQ, Foundry IQ and Web IQ inside Signals to agents (found ' + M.map(x => x.iq).join(', ') + ')');
        M.forEach(x => {
          if (x.q !== LEARN_IQ[x.iq]) P('IQ cards: the ' + x.iq + ' card should quote Microsoft Learn exactly (found "' + x.q + '")');
          if (x.sc !== arr(obj(R.iqmap[x.iq]).scenarios).length) P('IQ cards: the ' + x.iq + ' card shows ' + x.sc + ' scenarios, expected ' + arr(obj(R.iqmap[x.iq]).scenarios).length);
        });
        const fm = M.find(x => x.iq === 'fabric') || {};
        if (fm.sug !== !!obj(R.iqmap.fabric).suggest) P('IQ cards: the Fabric IQ note should show only when no semantic model Copilot can answer from turned up');
        await shot('r4-iq-cards');
        if (fm.sug) {
          await page.click('.iqm-c[data-iq="fabric"] details.fsd > summary'); await W(200);
          const FQ = await ev(() => { const el = document.querySelector('.iqm-c[data-iq="fabric"]'); return { lead: (el.querySelector('.fsug .fq q') || {}).textContent, pre: Array.from(el.querySelectorAll('.fpre q')).map(x => x.textContent), link: (el.querySelector('.fsd a.lcite') || {}).href }; });
          if (FQ.lead !== LEARN_M365.what || FQ.pre.join('|') !== [LEARN_M365.license, LEARN_M365.access].join('|') || FQ.link !== LEARN_URL.m365) P('IQ cards: the Fabric IQ note should quote Microsoft Learn exactly (the lead line, both licenses and Power BI access in full), with its link');
          await scrollTo('.iqm-c[data-iq="fabric"]'); await shot('r4-fabric-note');
          await page.click('.iqm-c[data-iq="fabric"] details.fsd > summary'); await W(100);
        }
        // the team lens section: work themes only, each from 3 or more different people, never 1:1s
        if (Q.team) {
          await scrollTo('[data-section="team"]');
          const TS = await ev(() => { const t = s => (document.querySelector(s) || {}).textContent || '', q = s => Array.from(document.querySelectorAll(s));
            return { cards: q('.tm-c').length, held: t('.tm-k .held'), optin: t('#team .badge.optin'), kinds: q('.tm-c .tm-kind').map(b => b.textContent), where: q('.tm-c .tm-w .chip').map(x => x.textContent),
              people: q('.tm-c .tm-n').map(b => parseInt(b.textContent, 10)), priv: t('#team .tm-priv'), nouc: q('.tm-c .badge.nouc').length }; });
          const themes = arr(R.team.themes), unlinked = themes.filter(id => !arr(R.links[id]).length).length;
          if (TS.cards !== themes.length) P('team lens: ' + TS.cards + ' theme cards, expected ' + themes.length);
          if (num(R.team.heldBack) && !TS.held.includes(plural(R.team.heldBack, 'theme') + ' held back: fewer than 3 different people')) P('team lens: the held-back count is missing');
          if (!/On for this run/.test(TS.optin)) P('team lens: the "On for this run" badge is missing');
          if (TS.kinds.length !== TS.cards || TS.kinds.some(k => !['Request', 'Process', 'Tool'].includes(k))) P('team lens: every theme needs its kind: Request, Process or Tool (found ' + TS.kinds.join(', ') + ')');
          if (TS.where.some(x => /1:1|one-on-one/i.test(x))) P('team lens: a theme shows up in 1:1s');
          if (TS.people.some(n => !(n >= 3))) P('team lens: a theme involves fewer than 3 people');
          if (!/never 1:1 meetings/.test(TS.priv) || !/never sentiment or performance/.test(TS.priv)) P('team lens: the privacy lines are missing');
          if (TS.nouc !== unlinked) P('team lens: ' + TS.nouc + ' themes say "no use case yet", expected ' + unlinked);
          await shot('r5-team');
          rc.team = { themes: TS.cards, heldBack: num(R.team.heldBack) };
        }
        // the growth band over the evolution path: each step over the stages it names, numbered 1 to 4, and one "Build this" marker
        await page.click(`.uc-card[data-uc="${foc}"]`); await W(150);
        await scrollTo('#uc-detail .evo-wrap');
        const EB = await ev(() => { const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { l: r.left, r: r.right }; }, st = k => box('#uc-detail .evo-stage[data-stage="' + k + '"]');
          return { band: !!document.getElementById('evo-band'), now: box('#evo-band .c-now'), scale: box('#evo-band .c-scale'), real: box('#evo-band .c-real'), nx: box('#evo-band .gb-next'),
            copilot: st('copilot'), agent: st('agent'), team: st('team'), plugin: st('plugin'), nums: Array.from(document.querySelectorAll('#evo-band .gbn')).map(n => n.textContent),
            pills: Array.from(document.querySelectorAll('#uc-detail .evo-stage .pill.here')).map(p => p.textContent.trim()) }; });
        const near = (a, b) => Math.abs(a - b) <= 1.5;
        if (!EB.band || !EB.now || !EB.scale || !EB.real || !EB.nx || !EB.copilot || !EB.agent || !EB.team || !EB.plugin) P('evolution path: the growth band over the stages is missing a step');
        else if (!near(EB.now.l, EB.copilot.l) || !near(EB.now.r, EB.copilot.r) || !near(EB.scale.l, EB.agent.l) || !near(EB.scale.r, EB.team.r) || !near(EB.real.l, EB.plugin.l) || !near(EB.real.r, EB.plugin.r)
          || Math.abs((EB.nx.l + EB.nx.r) / 2 - (EB.copilot.r + EB.agent.l) / 2) > 2 || EB.nums.slice().sort().join() !== '1,2,3,4') P('evolution path: each growth step should sit over the stages it names, numbered 1 to 4');
        if (EB.pills.join('|') !== 'Build this') P('evolution path: one stage should be marked "Build this" (found ' + (EB.pills.join(', ') || 'none') + ')');
        await shot('r6-growth-band');
        // Enhance with Copilot: each starter skill offers its outcomes; the prompt carries the current SKILL.md; it hides while the skill is edited
        if (Q.skills.length) {
          const E2 = obj(R.enhance), outcomes = id => (arr(E2[id]).length ? arr(E2[id]) : arr(E2['*']));
          const cards = await ev(() => Array.from(document.querySelectorAll('.sk-card[data-skill]')).map(x => ({ id: x.dataset.skill, n: x.querySelectorAll('details.enh .enh-o').length })));
          const bad = cards.filter(x => x.n !== outcomes(x.id).length);
          if (!cards.length || bad.length) P('Enhance with Copilot: every starter skill should offer its outcomes (' + bad.map(x => x.id + ' offers ' + x.n).join(', ') + ')');
          const kid = Object.keys(E2).find(k => k !== '*' && cards.some(x => x.id === k)) || (cards[0] || {}).id;
          if (kid) {
            const card = '.sk-card[data-skill="' + kid + '"]', o = obj(outcomes(kid)[0]);
            await page.click('[data-filter-skill="all"]').catch(() => {});
            await scrollTo(card);
            await page.click(card + ' details.enh > summary'); await W(150);
            await page.click(card + ' .enh-o >> nth=0'); await W(150);
            const EN = await ev(([cs, id]) => { const pre = document.querySelector(cs + ' .enh-p'), R2 = window.__report; return { t: pre ? pre.textContent : '', md: R2.skillMd(id), name: R2.skill(id).name }; }, [card, kid]);
            if (!EN.t.startsWith('Improve my starter skill "' + EN.name + '"') || !EN.t.includes(' so that ' + o.goal + '.') || !EN.t.includes(String(o.change)) || !EN.t.endsWith(EN.md)) P('Enhance with Copilot: the prompt should name the skill, the outcome and its change, and end with the current SKILL.md');
            await page.click(card + ' [data-act="copy-enhance"]'); await W(200);
            if (!(await ev(cs => window.__report.lastCopied === document.querySelector(cs + ' .enh-p').textContent, card))) P('Enhance with Copilot: Copy the prompt did not copy the prompt');
            await shot('r7-enhance');
            await page.click(card + ' [data-act="edit"]'); await W(150);
            if ((await ev(cs => getComputedStyle(document.querySelector(cs + ' details.enh')).display, card)) !== 'none') P('Enhance with Copilot: it should hide while the skill is being edited');
            await page.click(card + ' [data-act="cancel"]').catch(() => {}); await W(100);
            await ev(cs => { const d = document.querySelector(cs + ' details.enh'); if (d) d.open = false; }, card);
            rc.enhance = { skills: cards.length, prompt: EN.t.length };
          }
        }
        c.reasoning = Object.assign({ nodes: G.nodes.length, lines: G.edges, suggested: G.sug, citations: G.learn.length }, rc);
      }
      await page.click(`.uc-card[data-uc="${Q.defaultSel}"]`); await W(150);

      // layout, in the default state with the brief open
      await ev(() => window.scrollTo(0, 0)); await W(100);
      const L = await ev(pageLayout, ONE_LINE);
      if (L.scrollW > L.vw + 1) P('layout: the page scrolls sideways (' + L.scrollW + 'px wide for ' + L.vw + ')');
      if (L.beyond.length) P('layout: ' + L.beyond.length + ' elements end beyond the right edge: ' + L.beyond.slice(0, 4).join('; '));
      if (L.wrapped.length) P('layout: these should stay on one line: ' + L.wrapped.slice(0, 5).join('; '));
      if (L.clipped.length) P('layout: text is cut off: ' + L.clipped.slice(0, 5).join('; '));
      if (L.cardOverflow.length) P('layout: content overflows its box: ' + L.cardOverflow.slice(0, 4).join('; '));
      for (const [k, v] of Object.entries(L.overlap)) if (v.length) P('layout: ' + k + ' overlap: ' + v.slice(0, 2).join('; '));
      if (L.detailFits === false) P('layout: the use-case detail panel is wider than its column');
      if (L.evoFits === false) P('layout: the evolution stepper does not fit inside the detail panel');
      if (L.tables.length) P('layout: tables wider than their box: ' + L.tables.join('; '));
      if (L.navOverflow || L.navRows > 1) P('layout: the section nav does not fit on one row');
      if (L.headerHeight > 84) P('layout: the header is ' + L.headerHeight + 'px tall; its pills should fit on one row');
      c.layout = { scrollWidth: L.scrollW, headerHeight: L.headerHeight, beyond: L.beyond.length, wrapped: L.wrapped.length, clipped: L.clipped.length };

      // security
      const sc = await ev(pageSecurity);
      if (sc.onAttrs.length) P('security: elements carry event-handler attributes: ' + sc.onAttrs.slice(0, 5).join(', '));
      if (sc.xss) P('security: window.__xss was set: markup from the brief ran');
      if (sc.badTags.length) P('security: unexpected elements: ' + sc.badTags.join(', ') + ' (brief text must stay text)');
      if (sc.external.length) P('security: links or sources point outside the file: ' + sc.external.slice(0, 3).join(', '));
      if (sc.scripts.length !== 2 || sc.scripts.some(s => /:src$/.test(s))) P('security: expected the data script and the app script only, found ' + sc.scripts.join(', '));
      if (sc.leak) P('text: "' + sc.leak + '" is visible (a value of the wrong shape, or a token not replaced)');
      const learnWant = Q.models.length ? 2 : 0, cites = sc.learn.filter(l => l.cite), allowed = Object.values(LEARN_URL);
      if (sc.learn.filter(l => !l.cite).length !== learnWant || sc.learn.some(l => l.target !== '_blank' || !/noopener/.test(l.rel) || !/noreferrer/.test(l.rel))) P('security: expected ' + learnWant + ' Microsoft Learn links plus the citations, each in a new tab with rel="noopener noreferrer", found ' + JSON.stringify(sc.learn).slice(0, 160));
      if (cites.some(l => !allowed.includes(l.href))) P('security: a Microsoft Learn citation points to a page the report does not quote: ' + cites.filter(l => !allowed.includes(l.href)).map(l => l.href).join(', '));
      if (Q.rx && !cites.length) P('security: Signals to agents should cite the Microsoft Learn pages it quotes');
      c.security = { onAttributes: sc.onAttrs.length, xss: sc.xss, scripts: sc.scripts.length, learnLinks: sc.learn.length, citations: cites.length };

      if (w === VIEWPORTS[0][0]) {
        // print: every section, all patterns, every starter skill as text (even filtered out or open for editing), no nav and no buttons
        await page.click('[data-filter-kind="' + kindPick + '"]').catch(() => {}); await W(80);
        const skp = Q.skills.find(k => Q.skills.some(x => x.useCaseId !== k.useCaseId)) || Q.skills[0];
        if (skp) { await page.click('[data-filter-skill="' + skp.useCaseId + '"]').catch(() => {}); await page.click('.sk-card[data-skill="' + skp.id + '"] [data-act="edit"]').catch(() => {}); await W(100); }
        await page.emulateMedia({ media: 'print' });
        const pm = await ev(ids => ({ nav: getComputedStyle(document.querySelector('.secnav')).display, buttons: Array.from(document.querySelectorAll('button, .btn')).filter(b => getComputedStyle(b).display !== 'none').length, sections: ids.filter(id => document.querySelector('[data-section="' + id + '"]').getBoundingClientRect().height > 40).length, patterns: Array.from(document.querySelectorAll('.pcard')).filter(e => getComputedStyle(e).display !== 'none').length,
          skills: Array.from(document.querySelectorAll('.sk-card .sk-view')).filter(e => e.getClientRects().length > 0).length, fields: Array.from(document.querySelectorAll('.sk-form, .sk-form input, .sk-form textarea')).filter(e => e.getClientRects().length > 0).length,
          lanes: (() => { const l = document.getElementById('rg-list'), g = document.getElementById('rg-body'); return l && g ? { shown: getComputedStyle(l).display !== 'none', rows: l.querySelectorAll('#rgl > li').length, graph: getComputedStyle(g).display } : null; })() }), Q.sections);
        await page.setViewportSize({ width: 700, height: 1000 }); await W(150);
        pm.paperWidth = await ev(() => document.scrollingElement.scrollWidth);
        await page.setViewportSize({ width: w, height: h });
        await page.emulateMedia({ media: 'screen' }); await W(150);
        await page.click('[data-filter-kind="all"]').catch(() => {}); await W(80);
        if (skp) { await page.click('.sk-card[data-skill="' + skp.id + '"] [data-act="cancel"]').catch(() => {}); await page.click('[data-filter-skill="all"]').catch(() => {}); await W(80); }
        if (pm.nav !== 'none' || pm.buttons) P('print: the nav and the buttons should not print (' + pm.buttons + ' buttons visible)');
        if (pm.sections !== Q.sections.length || pm.patterns !== M) P('print: every section and every pattern should print (' + pm.sections + ' sections, ' + pm.patterns + ' patterns)');
        if (pm.skills !== Q.skills.length || pm.fields) P('print: every starter skill should print as text, without the edit form (' + pm.skills + ' of ' + Q.skills.length + ' skills, ' + pm.fields + ' form fields visible)');
        if (Q.rx && (!pm.lanes || !pm.lanes.shown || pm.lanes.rows !== Q.cases.length || pm.lanes.graph !== 'none')) P('print: Signals to agents should print as lanes, one per use case, instead of the graph (' + JSON.stringify(pm.lanes) + ')');
        if (pm.paperWidth > 701) P('print: on paper (about 700px wide) the report is ' + pm.paperWidth + 'px wide; something does not fit the page');
        // motion: smooth scrolling only without prefers-reduced-motion
        const sb = await ev(() => getComputedStyle(document.documentElement).scrollBehavior);
        await page.emulateMedia({ reducedMotion: 'no-preference' });
        const sb2 = await ev(() => getComputedStyle(document.documentElement).scrollBehavior);
        await page.emulateMedia({ reducedMotion: 'reduce' });
        if (sb !== 'auto') P('motion: smooth scrolling stays on under prefers-reduced-motion');
        c.print = pm; c.motion = { reduce: sb, normal: sb2 };
        // copy fallbacks: the async clipboard refuses, then execCommand too
        await scrollTo('#uc-detail');
        await ev(() => { window.__cs = navigator.clipboard.writeText; navigator.clipboard.writeText = () => Promise.reject(new DOMException('refused', 'NotAllowedError')); window.__report.lastCopied = null; document.querySelector('#copy-status').textContent = ''; });
        await page.click('#build-btn');
        const fb1 = await page.waitForFunction(() => { const s = document.querySelector('#copy-status'); return s && /Copied|blocked/i.test(s.textContent) ? { t: s.textContent.trim(), last: window.__report.lastCopied } : false; }, null, { timeout: 6000 }).then(x => x.jsonValue(), () => null);
        if (!fb1 || !/Copied/.test(fb1.t) || fb1.last !== Q.prompts[Q.defaultSel]) P('copy: when the async clipboard is refused, Build this experience should fall back to execCommand("copy") and still say Copied');
        await ev(() => { window.__ec = document.execCommand; document.execCommand = () => false; window.__report.lastCopied = null; document.querySelector('#copy-status').textContent = ''; });
        await page.click('#build-btn');
        const fb2 = await page.waitForFunction(() => { const s = document.querySelector('#copy-status'), p = document.querySelector('#prompt-text'); return s && s.textContent.trim() && !/Copied/.test(s.textContent) ? { t: s.textContent.trim(), open: !!p && !p.hidden, last: window.__report.lastCopied } : false; }, null, { timeout: 6000 }).then(x => x.jsonValue(), () => null);
        if (!fb2 || !fb2.open || fb2.last !== null) P('copy: when both copy methods fail, the prompt should open for copying by hand, with a message (and nothing stored as copied)');
        await ev(() => { navigator.clipboard.writeText = window.__cs; document.execCommand = window.__ec; });
        if (await ev(() => !document.querySelector('#prompt-text').hidden)) await page.click('#prompt-btn');
        c.copyFallbacks = { execCommand: !!(fb1 && /Copied/.test(fb1.t)), byHand: !!(fb2 && fb2.open) };
      }
      await ev(() => window.scrollTo(0, 0)); await W(100);
      await shot('0-full', true);
    } catch (e) {
      errors.push(vp + ': the check stopped: ' + String(e && e.message || e).split('\n')[0]);
    } finally {
      checks[vp] = c;
      if (ctx) await ctx.close().catch(() => {});
    }
  }
  await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  report();
  process.exit(0);
})().catch(e => { console.log(JSON.stringify({ errors: ['the check crashed: ' + String(e && e.message || e)], problems: [], checks: {}, shots: 0 })); process.exit(0); });

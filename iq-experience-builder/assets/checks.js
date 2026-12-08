// The browser checks of this skill, in one file (Playwright, headless).
// Usage: node checks.js <check> <file.html> <screenshots-dir> [tag]. Each prints {errors, problems, checks}: ship only when both lists are empty.
// Checks: experience (The whole experience: every tab, view, replay and experience, Learn and the export, the tour); demo (The first screen, the replay, impact, How it works and the tour); experiences (Microsoft Copilot, the website, Teams and voice); iq (The Microsoft IQ layer: the plugin, toolboxes, value today and the estate); team (The team: the pattern in the replay, Inside each agent, where it runs, Get started); guide (The Demo Guide).
const CHECKS = {};
CHECKS["experience"] = function(){
// Full walk of a built demo: brand, the console replay (parallel agents, revise, approve), every How it works tab and view with
// its replay, Foundry IQ from RAG (evolution, query builder, MCP source, 3D knowledge graph), Fabric IQ value today and Ready for
// agents, runtimes inside "Where to run these agents", Learn grouped by topic and collapsed on every load, with one export (Learn, references
// and the editable blueprint; it starts empty on every load and holds what the reader adds; copy, email, download), the full window, the fitted Fabric IQ landscape, the Foundry IQ
// answer replay, topics and entities in the knowledge graph, the continuous improvement walk-through, Agent 365 in detail,
// every experience, impact, optimizer and the guided tour.
// Usage: node checks.js experience <demo.html> <screenshots-dir> [tag]
// Prints a JSON report {errors, problems, checks, shots}. Ship only when errors and problems are empty, after looking at the shots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* next */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or skip this check and review the demo by hand.'); process.exit(2); }
const path = require('path'); const fs = require('fs');

(async () => {
  const file = process.argv[2], outdir = process.argv[3] || 'xp-shots', tag = process.argv[4] || 'demo';
  if (!file || !fs.existsSync(file)) { console.error('usage: node checks.js experience <demo.html> <screenshots-dir> [tag]'); process.exit(2); }
  fs.mkdirSync(outdir, { recursive: true });
  const exe = process.env.CHROMIUM_PATH;
  const browser = await pw.chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 950 } });
  const page = await ctx.newPage();
  const errors = [], problems = [], checks = {}, shots = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const url = 'file://' + path.resolve(file);
  await page.goto(url); await page.waitForTimeout(1200);
  const ev = (f, a) => page.evaluate(f, a); const W = ms => page.waitForTimeout(ms);
  const shot = async (name) => { const p = `${outdir}/${tag}-${name}.png`; await page.screenshot({ path: p }); shots.push(p); };
  const words = async (where) => { const t = await ev(() => document.body.innerText); if (/\banimation/i.test(t)) problems.push(where + ': the screen says "animation"; use replay'); if (/\{[a-z]+\}/.test(t)) problems.push(where + ': a {token} is visible'); if (/Bring data anywhere|Ready for agents/i.test(t)) problems.push(where + ': still names the Fabric view "Bring data anywhere" or "Ready for agents"'); if (/Built by the Microsoft AI/i.test(t)) problems.push(where + ': a Built by credit line is visible'); const leak = t.match(/\bNaN\b|\bundefined\b|\[object Object\]/); if (leak) problems.push(where + ': "' + leak[0] + '" is visible (a value of the wrong shape in demo.json)'); };
  const until = async (fn, ms, step = 150) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await ev(fn)) return true; await W(step); } return false; };
  const D = await ev(() => { const d = window.DEMO || {}; const sc = d.scenario || {}; return { meta: d.meta, rec: sc.recordId, agents: (sc.agents || []).map(a => ({ id: a.id, stage: a.stage, dep: a.dependsOn || [] })), orch: sc.orchestration || null, inc: ((d.experiences || {}).include) || [], fq: d.foundryIQ || {}, kg: !!(d.iqx || {}).kgraph, turns: ((d.m365 || {}).turns || []).length, threads: (((d.experiences || {}).teams || {}).threads || []).length, wturns: (((d.experiences || {}).website || {}).turns || []).length, vlines: (((d.experiences || {}).voice || {}).lines || []).length, tour: (d.tour && d.tour.steps) ? d.tour.steps.length : (d.tour || []).length }; });
  checks.scenario = { agents: D.agents.length, pattern: D.orch && D.orch.pattern, experiences: D.inc, tour: D.tour };

  // 1. brand, header, console
  await ev(() => localStorage.clear());
  const hd = await ev(() => { const h = document.querySelector('#head') || document.body, lg = h.querySelector('.logo'); return { img: !!(lg && lg.querySelector('img')), txt: lg ? lg.textContent.trim() : '', sim: /Simulated experience/.test(document.body.innerText), brand: getComputedStyle(document.documentElement).getPropertyValue('--brand').trim().toLowerCase() }; });
  if (D.meta.brand.logo && !hd.img) problems.push('header: brand.logo is set but the logo image is not shown');
  if (!D.meta.brand.logo && !hd.txt) problems.push('header: no monogram in the logo');
  if (!hd.sim) problems.push('header: the "Simulated experience" badge is missing');
  if (hd.brand !== String(D.meta.brand.primary).toLowerCase()) problems.push('brand: --brand is ' + hd.brand + ', expected ' + D.meta.brand.primary);
  const con = await ev(r => ({ rec: document.body.innerText.indexOf(r) >= 0, kpis: document.querySelectorAll('.kpi, [data-kpi]').length }), D.rec);
  if (!con.rec) problems.push('console: the scenario record ' + D.rec + ' is not on the first screen');
  checks.header = hd; await words('console'); await shot('01-console');

  // 2. replay: parallel readers, guardrail, revise, approve, monitor
  await ev(r => { window.__demo.openWorkspace(r); window.__demo.S.pace = 4; }, D.rec); await W(600);
  await ev(() => { window.__demo.runScenario(); });
  let maxPar = 0; const t0 = Date.now();
  while (Date.now() - t0 < 120000) {
    const st = await ev(() => { const S = window.__demo.S, r = S.runs[window.DEMO.scenario.recordId] || {}; const st = r.agentState || {}; return { par: Object.keys(st).filter(k => st[k] === 'run').length, idx: r.stageIdx, running: r.running }; });
    maxPar = Math.max(maxPar, st.par); if (st.idx === 3 && !st.running) break; await W(120);
  }
  const ids = new Set(D.agents.map(a => a.id)); const stageOf = Object.fromEntries(D.agents.map(a => [a.id, a.stage]));
  const readers = ['investigates', 'alternatives'].map(s => D.agents.filter(a => a.stage === s && a.dep.every(x => !ids.has(x) || stageOf[x] !== s)).length);
  // the engine's own replay plan says which waves run agents together (concurrent, manager, Magentic, a group chat, or such a part of a combined design)
  const plan = await ev(() => (window.__demo.team && window.__demo.team.plan) ? window.__demo.team.plan() : null);
  const parWaves = plan ? plan.filter(w => ['investigates', 'alternatives', 'coordinates'].indexOf(w.stage) >= 0 && (w.ids || []).length >= 2) : null;
  const expectPar = parWaves ? parWaves.length > 0 : (D.orch && /concurrent|manager|magentic/.test(D.orch.pattern) && readers.some(n => n >= 2));
  checks.replay = { maxParallel: maxPar, expectParallel: !!expectPar, parallelWaves: parWaves ? parWaves.map(w => (w.chat ? 'chat:' : '') + w.ids.length) : null, seconds: Math.round((Date.now() - t0) / 1000) };
  if (expectPar && maxPar < 2) problems.push('replay: the orchestration (' + D.orch.pattern + ') runs agents together, but no two agents ran at once');
  // the chat pane waits while the agents work, so the run has the room; it opens by itself when they finish
  const chatRun = await ev(() => { const b = document.querySelector('#ws .wsbody'); return { min: !!(b && b.classList.contains('chat-min')), rail: !!document.querySelector('#hwrail') }; });
  checks.chatDuringRun = chatRun; if (!chatRun.min || !chatRun.rail) problems.push('console: the chat pane should stay collapsed while the agents work ' + JSON.stringify(chatRun));
  const atGate = await ev(() => { const r = window.__demo.S.runs[window.DEMO.scenario.recordId] || {}; return r.stageIdx === 3 && !r.running; });
  if (!atGate) problems.push('replay: the run did not reach the human decision within 120 s');
  const gr = await ev(() => { const g = (window.DEMO.scenario.guardrail || {}).title || ''; return !g || document.querySelector('#ws').innerText.indexOf(g) >= 0; });
  if (!gr) problems.push('replay: the guardrail moment is not shown in the stream');
  await shot('02-decision');
  await ev(() => window.__demo.decide('revise')); await W(500);
  const rv = await ev(() => { const r = window.__demo.S.runs[window.DEMO.scenario.recordId]; return { rev: r.revision, dec: r.decision }; });
  if (rv.rev < 2 || rv.dec !== 'revise') problems.push('replay: Revise did not create revision 2');
  await ev(() => window.__demo.decide('approve'));
  const done = await until(() => { const r = window.__demo.S.runs[window.DEMO.scenario.recordId] || {}; return r.done || r.stageIdx >= 5; }, 90000, 200);
  if (!done) problems.push('replay: execute and monitor did not finish after approval');
  await W(800); await words('workspace'); await shot('03-workspace-done');
  // each finished agent says it once, each handoff @mentions who takes it next, and a toolbox shows what it holds
  const cc = await ev(() => { const S = document.querySelector('#stream'), A = window.DEMO.scenario.agents, H = Array.from(S.querySelectorAll('.ho'));
    const named = A.filter(a => a.handoff && A.some(b => b.id !== a.id && a.handoff.indexOf(b.name) >= 0));
    return { table: S.querySelectorAll('.rx-out').length, handoffs: H.length, expected: A.filter(a => a.handoff).length, mentions: S.querySelectorAll('.ho .ho-men').length, named: named.length,
      namedChips: named.filter(a => { const h = S.querySelector('.ho[data-ho="' + a.id + '"]'); return h && h.querySelector('.ho-men'); }).length,
      kinds: H.filter(h => h.querySelector('.ho-k')).length, wide: H.filter(h => h.scrollWidth > h.clientWidth + 2).length, toolboxes: document.querySelectorAll('#wsleft [data-tbh]').length }; });
  checks.consoleCards = cc;
  if (cc.table) problems.push('console: a finished agent still lists what it returned under the card, which repeats Show reasoning');
  if (cc.handoffs < cc.expected) problems.push('console: ' + (cc.expected - cc.handoffs) + ' finished agents do not show their handoff');
  if (cc.namedChips < cc.named) problems.push('console: a handoff names the next agent without the @mention chip');
  if (cc.wide) problems.push('console: a handoff overflows its card');
  const rso = await ev(() => { const b = document.querySelector('#stream .rs.rx.done:not(.open) .rs-sum'); if (!b) return null; b.click(); const o = document.querySelector('#stream .rs.rx.open'); return o ? { steps: o.querySelectorAll('.rx-l > li').length, returned: o.querySelectorAll('.rx-ret').length, sources: o.querySelectorAll('.rx-ret .srcl').length } : null; });
  checks.reasoningOpen = rso; if (rso && (!rso.steps || !rso.returned)) problems.push('console: Show reasoning does not list the steps and what each returned ' + JSON.stringify(rso));
  await ev(() => { const b = document.querySelector('#stream .rs.rx.open .rs-sum'); if (b) b.click(); });
  if (!cc.toolboxes) problems.push('console: Toolboxes in use has no toolbox to point to');
  else {
    await page.hover('#wsleft [data-tbh]'); await W(350);
    const tp = await ev(() => { const e = document.querySelector('#tbpop'); if (!e) return null; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return { shown: cs.visibility !== 'hidden' && +cs.opacity > 0.5, tools: e.querySelectorAll('.tb8r').length, users: e.querySelectorAll('.tbp-u span').length, inView: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 }; });
    checks.toolboxHover = tp; if (!tp || !tp.shown || !tp.tools || !tp.inView) problems.push('console: pointing to a toolbox does not show what it holds ' + JSON.stringify(tp));
    await shot('03b-toolbox-hover'); await page.mouse.move(700, 8); await W(500);
    const gone = await ev(() => { const e = document.querySelector('#tbpop'); return !e || !e.classList.contains('show'); });
    if (!gone) problems.push('console: the toolbox card stays open after the pointer leaves');
  }
  const chatDone = await ev(() => { const b = document.querySelector('#ws .wsbody'), c = document.querySelector('#chat'); return { min: !!(b && b.classList.contains('chat-min')), visible: !!(c && c.offsetWidth > 200) }; });
  checks.chatAfterRun = chatDone; if (chatDone.min || !chatDone.visible) problems.push('console: the chat pane should open by itself when the agents finish ' + JSON.stringify(chatDone));
  checks.kpiUpdated = await ev(() => !!window.__demo.S.kpi);
  if (!checks.kpiUpdated) problems.push('replay: the monitored KPI did not update');
  await ev(() => { window.__demo.S.pace = 1; window.__demo.closeWorkspace(); });

  // 3. How it works: every tab, its Learn panel and its replay
  await ev(() => window.__demo.openArch('platform')); await W(900);
  const tabs = await ev(() => Array.from(document.querySelectorAll('#archtabs [data-at]')).map(b => b.getAttribute('data-at')));
  checks.tabs = tabs;
  const help = await ev(() => (document.querySelector('#help') || {}).textContent || '');
  if (/animation/i.test(help)) problems.push('presenter keys: the help panel says "animation"; use Skip replay');
  for (const need of ['platform', 'workflow', 'fabric', 'foundry', 'web', 'harness', 'improve']) if (!tabs.includes(need)) problems.push('How it works: the ' + need + ' tab is missing');
  const playAll = async (label, max = 14) => {
    const has = await ev(() => { const p = document.querySelector('#archplay'); return !!p && getComputedStyle(p).display !== 'none'; });
    if (!has) return 0; let n = 0; const caps = new Set();
    for (; n < max; n++) {
      const t = await ev(() => { const b = document.querySelector('#apNext'); return b ? b.textContent : null; });
      if (!t || (n > 0 && /Finish/.test(t))) break;
      await ev(() => document.querySelector('#apNext').click()); await W(650);
      caps.add(await ev(() => (document.querySelector('#archcap') || {}).textContent || ''));
    }
    if (n > 1 && caps.size < 2) problems.push(label + ': the replay caption did not change between steps');
    return n;
  };
  const lxTabs = {};
  for (const k of tabs) {
    await ev(t => window.__demo.openArch(t), k); await W(1100);
    const info = await ev(() => { const b = document.querySelector('#archb'); return { len: (b && b.innerText.length) || 0, lx: !!document.querySelector('#archb .lx.lxq, #archb .lx'), refs: document.querySelectorAll('#archb .lxr .lxp').length, cards: document.querySelectorAll('#archb .lx-c').length }; });
    lxTabs[k] = info.cards;
    if (info.len < 200) problems.push('How it works · ' + k + ': the tab is nearly empty');
    if (!info.lx || info.cards < 2) problems.push('How it works · ' + k + ': the Microsoft Learn panel is missing or thin');
    await words('How it works · ' + k); await shot('10-arch-' + k);
    if (k === 'workflow') { await shot('10-arch-workflow-today'); await ev(() => { const b = document.querySelector('#archb [data-wfm="after"]'); if (b) b.click(); }); await W(1200); await shot('10-arch-workflow-agents');
      const tm = await ev(() => { const t = document.querySelector('#archb .tmd'); return t ? t.innerText : ''; }); if (D.orch && !tm) problems.push('workflow: the "Why N agents" team card is missing'); checks.teamCard = tm.slice(0, 120); }
    if (k === 'harness') { const rt = await ev(() => { const w = document.querySelector('#archb .hw-run'); if (w) w.open = true; const r = document.querySelector('#archb .rtx'); return r ? { n: r.querySelectorAll('.rtx-c').length, used: r.querySelectorAll('.rtx-c.used').length, dev: /Dev Pack/.test(r.innerText), inRun: !!(w && w.contains(r)) } : null; }); if (!rt || rt.n < 4 || !rt.dev) problems.push('harness: runtime choices or the Foundry Dev Pack panel is missing'); else if (!rt.inRun) problems.push('harness: the runtime choices should sit inside "Where to run these agents"'); checks.runtimes = rt; await ev(() => { const w = document.querySelector('#archb .hw-run'); if (w) w.open = false; }); }
    if (k === 'foundry') continue;
    if (k === 'fabric') continue;
    const n = await playAll('How it works · ' + k); if (n) { await W(1300); await shot('11-arch-' + k + '-played'); }
  }
  checks.learnCards = lxTabs;

  // 3a. Fabric IQ: value today, Ready for agents, meaning
  await ev(() => window.__demo.igGo('arch:estate-before')); await W(1500);
  const vt = await ev(() => { const v = document.querySelector('#archb .vt'); return v ? v.innerText.slice(0, 160) : ''; });
  if (!/Value you have today/i.test(vt)) problems.push('Fabric IQ: the "Value you have today" banner is missing'); checks.valueToday = vt;
  await shot('20-fabric-landscape');
  await ev(() => window.__demo.igGo('arch:estate')); await W(3800);
  const ra = await ev(() => document.querySelector('#archb').innerText);
  if (!/Data Everywhere Unlocked for Agents/.test(ra)) problems.push('Fabric IQ: "Data Everywhere Unlocked for Agents" is not shown'); await words('Fabric IQ · data everywhere');
  await shot('21-fabric-unlocked');
  const ne = await playAll('Fabric IQ · data everywhere', 10); if (ne) { await words('Fabric IQ · data everywhere replay'); await shot('21b-fabric-unlocked-played'); } checks.fabricEstateSteps = ne;
  await ev(() => window.__demo.igGo('arch:meaning')); await W(1200);
  const nm = await playAll('Fabric IQ · meaning'); await shot('22-fabric-meaning-played'); checks.fabricMeaningSteps = nm;

  // 3b. Foundry IQ: evolution, query builder, MCP, compare, 3D graph
  await ev(() => window.__demo.openArch('foundry')); await W(1300);
  const evo = await ev(() => ({ on: !!document.querySelector('#fq.ev'), steps: (window.__demo.plus && window.__demo.plus.evSteps() || []).length, lanes: document.querySelectorAll('#fq .ev-c, #fq .ev-l').length, sw: Array.from(document.querySelectorAll('#fq [data-fv]')).map(b => b.getAttribute('data-fv')) }));
  checks.evolution = evo;
  if (!evo.on) problems.push('Foundry IQ: does not open on "From RAG to Foundry IQ"');
  if (evo.steps !== 8) problems.push('Foundry IQ: the evolution should have 8 steps, has ' + evo.steps);
  for (const v of ['evolve', 'answer', 'compare', 'graph']) if (!evo.sw.includes(v)) problems.push('Foundry IQ: the ' + v + ' view is missing from the switcher');
  await shot('30-foundry-evolve');
  const litTrail = [];
  for (let i = 0; i < 8; i++) { await ev(() => document.querySelector('#apNext').click()); await W(900); litTrail.push(await ev(() => document.querySelectorAll('#fq .lit, #fq .on-lit, #fq [data-ev].lit').length)); if (i === 4) await shot('31-foundry-evolve-step5'); }
  await shot('32-foundry-evolve-step8'); checks.evolutionLit = litTrail;
  if (Math.max(...litTrail) === 0) problems.push('Foundry IQ: nothing lights up while the evolution plays');
  const wires = await ev(() => document.querySelectorAll('#fq svg path, #fq svg line').length); if (!wires) problems.push('Foundry IQ: the evolution wires were not drawn');
  await ev(() => document.querySelector('#fq [data-fv="answer"]').click()); await W(1300);
  const qb = await ev(() => { const q = document.querySelector('#qb'); return q ? { tabs: q.querySelectorAll('[data-qb]').length, mcp: q.querySelectorAll('.qb-s.mcp').length, req: (q.querySelector('pre') || {}).textContent || '' } : null; });
  const mcpRow = await ev(() => document.querySelectorAll('#fq .fq-row.mcp').length);
  checks.queryBuilder = qb && { tabs: qb.tabs, mcp: qb.mcp, mcpRow };
  if (!qb) problems.push('Foundry IQ: "How the query is built" is missing'); else {
    if (qb.tabs < 3) problems.push('Foundry IQ: the query builder needs 3 questions, has ' + qb.tabs);
    const hasMcp = (D.fq.sources || []).some(s => s.kind === 'mcp');
    if (hasMcp && !mcpRow) problems.push('Foundry IQ: the MCP Server knowledge source row is not marked');
    for (let i = 0; i < Math.min(3, qb.tabs); i++) {
      const r = await ev(i => { const b = document.querySelectorAll('#qb [data-qb]')[i]; b.click(); const q = document.querySelector('#qb'); const pre = q.querySelector('pre'); return { req: pre ? pre.textContent : '', ans: (q.querySelector('.qb-a') || {}).textContent || '' }; }, i);
      await W(350);
      if (!/"(messages|intents)"/.test(r.req)) problems.push('Foundry IQ: query ' + (i + 1) + ' has no retrieve request body');
      if (!r.ans) problems.push('Foundry IQ: query ' + (i + 1) + ' shows no answer');
    }
  }
  await ev(() => { const q = document.querySelector('#qb'); if (q) q.scrollIntoView({ block: 'start', behavior: 'instant' }); }); await W(300); await shot('33-foundry-query');
  await ev(() => document.querySelector('#fq [data-fv="compare"]').click()); await W(1200); await shot('34-foundry-compare');
  if (D.kg) {
    await ev(() => document.querySelector('#fq [data-fv="graph"]').click()); await W(2200);
    const kg1 = await ev(() => window.__demo.plus.kg());
    await W(1200); const kg2 = await ev(() => window.__demo.plus.kg());
    checks.graph3d = kg2;
    if (!kg2 || kg2.nodes < 6) problems.push('Foundry IQ: the 3D knowledge graph has too few entities');
    if (!kg1 || !kg2 || kg2.frames <= kg1.frames) problems.push('Foundry IQ: the 3D knowledge graph is not rendering frames');
    const cv = await ev(() => { const c = document.querySelector('#kg3c'); if (!c) return null; const r = c.getBoundingClientRect(); return { w: r.width, h: r.height }; });
    if (!cv || cv.w < 300 || cv.h < 200) problems.push('Foundry IQ: the 3D canvas is missing or too small');
    await shot('35-foundry-graph3d');
    const ng = await playAll('Foundry IQ · knowledge graph', 8); await shot('36-foundry-graph-played'); checks.graphSteps = ng;
    const flat = await ev(() => { const b = document.querySelector('[data-kg3="2d"]'); if (!b) return null; b.click(); return null; }); await W(800);
    const fl = await ev(() => { const c = document.querySelector('#kg3c'), s = document.querySelector('#kgg .kg-svg'); return { has: !!document.querySelector('[data-kg3="2d"]'), canvasHidden: !!c && getComputedStyle(c).display === 'none', svg: !!s && getComputedStyle(s).display !== 'none' }; });
    checks.graphFlat = fl;
    if (!fl.has) problems.push('Foundry IQ: no 3D/Flat toggle');
    else if (!fl.canvasHidden || !fl.svg) problems.push('Foundry IQ: Flat does not switch the graph to the flat view');
    else { await shot('37-foundry-graph-flat'); await ev(() => { const b = document.querySelector('[data-kg3="3d"]'); if (b) b.click(); }); await W(600);
      const back = await ev(() => { const c = document.querySelector('#kg3c'); return !!c && getComputedStyle(c).display !== 'none'; }); if (!back) problems.push('Foundry IQ: 3D does not come back after Flat'); }
  }
  await words('Foundry IQ');

  // 3c. Learn and the export: grouped by topic and collapsed on every load; one export across every tab that starts empty and holds what the reader adds
  await ev(() => window.__demo.openArch('platform')); await W(900);
  if (!(await ev(() => !!window.__demo.hiw))) problems.push('How it works: the Learn topics and export layer is missing');
  else {
    const c0 = await ev(() => Object.assign(window.__demo.hiw.cart(), { badge: (document.querySelector('#hwcn') || {}).textContent }));
    if (c0.learn || c0.refs || c0.bp || c0.badge !== '0') problems.push('Export: the export should start empty (Export 0) ' + JSON.stringify(c0));
    const lx = await ev(() => { const s = document.querySelector('#archb > .hw-lx'); if (!s) return null; return { open: s.querySelector('details').open, groups: s.querySelectorAll('.hw-lg').length, filters: s.querySelectorAll('[data-hwf]').length }; });
    if (!lx) problems.push('Learn: the topic-grouped Learn section is missing'); else { if (lx.open) problems.push('Learn: Learn more should start collapsed'); if (lx.groups < 2 || lx.filters < 3) problems.push('Learn: resources are not grouped by topic ' + JSON.stringify(lx)); }
    await ev(() => { const s = document.querySelector('#archb > .hw-lx'); if (s) s.scrollIntoView({ block: 'end', behavior: 'instant' }); }); await W(300); await shot('39a-learn-collapsed');
    const added = await ev(() => { const d = document.querySelector('#archb > .hw-lx details'); if (d) d.open = true; const c = document.querySelectorAll('#archb > .hw-lx input[data-hwu]'); if (c.length < 2) return null; c[0].click(); c[1].click(); return { learn: window.__demo.hiw.cart().learn, badge: (document.querySelector('#hwcn') || {}).textContent }; });
    if (!added || added.learn !== 2 || added.badge !== '2') problems.push('Learn: adding two resources did not update the export ' + JSON.stringify(added));
    await shot('39-learn-topics');
    await ev(() => window.__demo.openArch('foundry')); await W(900);
    const chip = await ev(() => { const r = document.querySelector('#archb .lxr .lxp') || document.querySelector('#archb .lxp'); if (!r) return null; const u = r.getAttribute('data-lxu'); window.__demo.hiw.set(u, false); const before = window.__demo.hiw.has(u); r.click(); return { before, after: window.__demo.hiw.has(u), learn: window.__demo.hiw.cart().learn }; });
    if (!chip || chip.before || !chip.after) problems.push('Learn: clicking a referenced term did not add it to the export ' + JSON.stringify(chip));
    await ev(() => document.querySelector('#hwcart').click()); await W(700);
    const cu = await ev(() => { const d = document.querySelector('#hwcd'); return d ? { on: d.classList.contains('on'), sections: d.querySelectorAll('.hw-cs').length, bp: !!d.querySelector('input[data-hwbp]:checked'), refs: d.querySelectorAll('input[data-hwr]').length, refsOn: d.querySelectorAll('input[data-hwr]:checked').length, learn: d.querySelectorAll('input[data-hwu]').length, learnOn: d.querySelectorAll('input[data-hwu]:checked').length } : null; });
    if (!cu || !cu.on || cu.sections !== 3 || !cu.learn) problems.push('Export: the drawer should list the blueprint, the references and Learn ' + JSON.stringify(cu));
    else if (cu.bp || cu.refsOn || cu.learnOn !== (chip ? chip.learn : 3)) problems.push('Export: the drawer should hold only what was added ' + JSON.stringify(cu));
    await ev(() => document.querySelector('#hwcd [data-hwx="copy"]').click()); await W(400);
    const ex0 = await ev(() => { const t = (window.__igLastCopy || {}).text || ''; return { bp: /agent blueprint/i.test(t), refs: /references in this demo/i.test(t), links: (t.match(/^\s+https?:\/\//gm) || []).length, len: t.length }; });
    if (ex0.bp || ex0.refs || ex0.links !== (chip ? chip.learn : 3)) problems.push('Export: the copied export should hold only the Learn resources that were added ' + JSON.stringify(ex0));
    await ev(() => { const d = document.querySelector('#hwcd'); const b = d.querySelector('input[data-hwbp]'); if (b && !b.checked) b.click(); const r = d.querySelector('input[data-hwrall]'); if (r && !r.checked) r.click(); }); await W(400);
    await ev(() => document.querySelector('#hwcd [data-hwx="copy"]').click()); await W(400);
    const ex = await ev(() => { const t = (window.__igLastCopy || {}).text || ''; return { bp: /agent blueprint/i.test(t), refs: /references in this demo/i.test(t), learn: /microsoft learn \(\d+ resources\)/i.test(t), len: t.length }; });
    if (!ex.bp || !ex.refs || !ex.learn) problems.push('Export: after adding the blueprint and the references, the copied export misses one of them or Learn ' + JSON.stringify(ex));
    await shot('40-export');
    await ev(() => document.querySelector('#hwcd [data-hwx="mail"]').click()); await W(300);
    const ml = await ev(() => window.__hwLastMail || null);
    if (!ml || !/^mailto:/.test(ml.href) || ml.length > 2000) problems.push('Export: the email draft is missing or longer than a mail client accepts');
    await ev(() => document.querySelector('#hwcd [data-hwx="html"]').click()); await W(200);
    if (!/\.html$/.test(await ev(() => (window.__hwLastDownload || {}).name || ''))) problems.push('Export: Download HTML did not produce a file');
    await page.keyboard.press('Escape'); await W(400);
    if (await ev(() => document.querySelector('#hwcd').classList.contains('on'))) problems.push('Export: Escape did not close the drawer');
    checks.learn = { c0, added, chip, drawer: cu, copiedFirst: ex0, copied: ex.len, mail: ml && ml.length };

    // 3d. How it works, easier to consume: the full window, the landscape fitted, the answer replayed, topics, the blueprint, the improvement walk, Agent 365
    await ev(() => document.querySelector('#hwfs').click()); await W(700);
    const fs1 = await ev(() => { const a = document.querySelector('#arch').getBoundingClientRect(); return { on: document.querySelector('#arch').classList.contains('hw-full'), w: Math.round(a.width), h: Math.round(a.height), vw: innerWidth, vh: innerHeight }; });
    if (!fs1.on || fs1.w < fs1.vw - 2 || fs1.h < fs1.vh - 2) problems.push('How it works: Full window does not fill the browser window ' + JSON.stringify(fs1));
    if (await ev(() => !!document.fullscreenElement)) problems.push('How it works: Full window should not use the browser full screen');
    await page.keyboard.press('Escape'); await W(500);
    const fsEsc = await ev(() => ({ full: window.__demo.hiw.isFull(), open: document.querySelector('#arch').classList.contains('on') }));
    checks.fullEscape = fsEsc;
    if (fsEsc.full || !fsEsc.open) problems.push('How it works: Escape should leave the full window and keep How it works open ' + JSON.stringify(fsEsc));
    for (const full of [true, false]) {
      await ev(f => window.__demo.hiw.full(f), full); await ev(() => window.__demo.igGo('arch:estate-before')); await W(1400);
      const lf = await ev(() => { const ab = document.querySelector('#archb'), w = document.querySelector('#lsr .hw-fitw'); if (!w) return null; const r = w.getBoundingClientRect(), a = ab.getBoundingClientRect(); return { scale: +window.__demo.hiw.landScale().toFixed(2), fits: r.bottom <= a.bottom + 2, side: ab.scrollWidth - ab.clientWidth }; });
      checks['landscape' + (full ? 'Full' : 'Window')] = lf;
      if (!lf) problems.push('Fabric IQ: the current landscape is not fitted to the window');
      else { if (!lf.fits) problems.push('Fabric IQ: the current landscape still needs scrolling ' + (full ? 'in the full window' : 'in the popup')); if (lf.side > 4) problems.push('Fabric IQ: the landscape scrolls sideways by ' + lf.side + 'px'); }
      await shot(full ? '20a-landscape-full' : '20b-landscape-window');
    }
    await ev(() => window.__demo.openArch('foundry')); await W(800); await ev(() => document.querySelector('#fq [data-fv="answer"]').click()); await W(500);
    const ksx = await ev(() => { const d = document.querySelector('#archb details.ksx'); return d ? { open: d.open, rows: d.querySelectorAll('.ksx-r').length } : null; });
    checks.fqSources = ksx; if (ksx && ksx.open) problems.push('Foundry IQ: the indexed and remote knowledge sources should start collapsed');
    await ev(() => { const b = document.querySelector('#fq [data-hwa="fqplay"]'); if (b && !b.disabled) b.click(); }); await W(1800);
    const fqa = await ev(() => ({ busy: window.__demo.hiw.fqBusy(), status: (document.querySelector('#hwfqt') || {}).textContent || '' }));
    await shot('33a-foundry-answer-playing');
    const fqDone = await until(() => document.querySelector('#fq') && document.querySelector('#fq').classList.contains('hw-fqdone'), 16000);
    checks.answerReplay = { started: fqa.busy, finished: fqDone };
    if (!fqa.busy) problems.push('Foundry IQ: "Watch it answer" did not start'); if (!fqDone) problems.push('Foundry IQ: "Watch it answer" did not reach the cited answer');
    await shot('33b-foundry-answer-done');
    if (D.kg) { await ev(() => document.querySelector('#fq [data-fv="graph"]').click()); await W(1500);
      const kt = await ev(() => { const T = window.__demo.hiw.kgTopics(); const c = document.querySelector('.hw-kgtc'); if (c) c.click(); return { topics: T.length, pills: document.querySelectorAll('.kg-svg .hw-kgtn').length, mode: document.querySelectorAll('.hw-kgm [data-hwkg]').length, lit: document.querySelectorAll('.kg-svg .kg-n.hw-kgh').length, legend: document.querySelectorAll('.kg-leg .hw-kgl').length }; });
      checks.graphTopics = kt;
      if (kt.topics < 2 || kt.pills !== kt.topics || kt.mode !== 3 || kt.legend !== 2) problems.push('Foundry IQ: the knowledge graph does not tell topics from entities ' + JSON.stringify(kt));
      else if (!kt.lit) problems.push('Foundry IQ: picking a topic does not show the entities it covers');
      await W(500); await shot('35a-foundry-graph-topics'); }
    await ev(() => window.__demo.openArch('harness')); await W(900);
    const bp = await ev(() => { const d = document.querySelector('#hwbp'), r = document.querySelector('#archb .hw-run'); if (!d) return null; const o = { open: d.open, runOpen: r ? r.open : null, rows: d.querySelectorAll('.hw-bpa').length }; d.open = true; const e = d.querySelector('[data-hwe]'); if (e) e.click(); const f = d.querySelector('.hw-bpa.open [data-bf="name"]'); if (f){ f.value = f.value + ' v2'; f.dispatchEvent(new Event('input', { bubbles: true })); } return o; });
    await W(600);
    const bp2 = await ev(() => ({ edits: window.__demo.hiw.bpEdits(), inExport: /\bv2\b/.test(window.__demo.hiw.exportText(false)) }));
    checks.blueprint = Object.assign({}, bp, bp2);
    if (!bp || bp.open || bp.runOpen) problems.push('Agent details: the blueprint and "Where to run these agents" should start collapsed');
    if (bp && bp.rows !== D.agents.length) problems.push('Agent details: the blueprint lists ' + (bp && bp.rows) + ' of ' + D.agents.length + ' agents');
    if (bp2.edits !== 1 || !bp2.inExport) problems.push('Agent details: a blueprint edit did not reach the export ' + JSON.stringify(bp2));
    await ev(() => { const d = document.querySelector('#hwbp'); if (d) d.scrollIntoView({ block: 'start', behavior: 'instant' }); }); await W(300); await shot('50a-blueprint-edit');
    await ev(() => document.querySelector('#hwbp [data-hwa="bpreset"]').click()); await W(300);
    await ev(() => window.__demo.openArch('improve')); await W(900);
    const ci = { nav: await ev(() => document.querySelectorAll('.hw-cin [data-hwci]').length), steps: {} };
    for (const k of ['traces', 'insights', 'rubric', 'evaluation', 'optimize', 'validate']) { await ev(s => { const b = document.querySelector('.hw-cin [data-hwci="' + s + '"]'); if (b) b.click(); }, k); await W(500);
      ci.steps[k] = await ev(() => { const p = document.querySelector('#hwcip'); return p ? { len: p.innerText.length, rb: p.querySelectorAll('.rb').length, learn: p.querySelectorAll('.lxp').length } : null; }); if (k === 'rubric') await shot('60a-improve-rubric'); }
    await ev(() => { const b = document.querySelector('.hw-cin [data-hwci="overview"]'); if (b) b.click(); });
    checks.improveWalk = ci;
    if (ci.nav !== 7) problems.push('Continuous improvement: the walk-through should have an overview and 6 steps, has ' + ci.nav);
    for (const k in ci.steps) { const s = ci.steps[k]; if (!s || s.len < 160) problems.push('Continuous improvement: the ' + k + ' step is empty'); }
    if (ci.steps.rubric && !ci.steps.rubric.rb) problems.push('Continuous improvement: the rubric step does not show the rubric');
    await ev(() => window.__demo.openArch('platform')); await W(900);
    const col = await ev(() => ({ tb: document.querySelector('#archb details.tb8v') ? !document.querySelector('#archb details.tb8v').open : null, fnd: document.querySelector('#archb [data-arch="foundation"] details') ? !document.querySelector('#archb [data-arch="foundation"] details').open : null, tc: document.querySelectorAll('#archb .trust .tc').length }));
    checks.platformCollapsed = col; if (col.tb === false) problems.push('Microsoft IQ: Why a toolbox should start collapsed'); if (col.fnd !== true || col.tc !== 4) problems.push('Microsoft IQ: the Foundation (four trust controls) should start collapsed with its four controls inside ' + JSON.stringify(col));
    // Agent 365 is one collapsed view on the Microsoft IQ tab: no open side box, and Play the request lights it without opening it
    const a3c = await ev(() => { const d = document.querySelector('#hwa365'); const st = ((window.DEMO.architecture || {}).steps || []).findIndex(s => (s.targets || []).indexOf('a365') >= 0); return { side: document.querySelectorAll('#archb .archw > .a365').length, open: d ? d.open : null, step: st }; });
    if (a3c.side) problems.push('Microsoft IQ: an open Agent 365 box is still shown; Agent 365 should be one collapsed view');
    if (a3c.step >= 0) { for (let i = 0; i <= a3c.step; i++) { await ev(() => document.querySelector('#apNext').click()); await W(500); }
      const lit = await ev(() => { const d = document.querySelector('#hwa365'); return d ? { lit: d.classList.contains('lit'), open: d.open } : null; });
      a3c.replay = lit; if (!lit || !lit.lit || lit.open) problems.push('Microsoft IQ: Play the request should light the collapsed Agent 365 view without opening it ' + JSON.stringify(lit));
      await shot('12-agent365-lit'); await ev(() => document.querySelector('#apAll').click()); await W(300); }
    const a3 = await ev(() => { const d = document.querySelector('#hwa365'); if (!d) return null; const o = { open: d.open }; d.open = true; return Object.assign(o, { rows: d.querySelectorAll('.hw-a3t tbody tr').length, pillars: d.querySelectorAll('.hw-a3pc').length, learn: d.querySelectorAll('.lxp').length, len: d.innerText.length }); });
    checks.agent365 = Object.assign({}, a3, { collapsedView: a3c });
    if (!a3) problems.push('Microsoft IQ: the Agent 365 detail is missing'); else { if (a3.open || a3c.open) problems.push('Microsoft IQ: the Agent 365 detail should start collapsed'); if (a3.rows !== D.agents.length || a3.pillars !== 4 || a3.learn < 6) problems.push('Microsoft IQ: the Agent 365 detail is incomplete ' + JSON.stringify(a3)); }
    await W(1200); await ev(() => { const d = document.querySelector('#hwa365'); if (d) d.scrollIntoView({ block: 'start', behavior: 'instant' }); }); await W(300); await shot('12a-agent365');
    await words('How it works, full window and export');
  }
  await ev(() => window.__demo.hideAll());

  // 4. experiences
  if (D.inc.includes('copilot')) {
    await ev(() => window.__demo.igGo('m365')); await W(1200);
    await ev(n => window.__demo.igJump(n), Math.max(0, D.turns - 1));
    const ok = await until(() => { const s = window.__demo.S.m365; return s && !s.busy && s.turn >= window.DEMO.m365.turns.length - 1; }, 120000, 300);
    await W(1500);
    const m = await ev(() => ({ turns: (window.__demo.S.m365 || {}).turn, vt: !!document.querySelector('#m365 .vt-tag'), txt: document.querySelector('#m365').innerText.length }));
    checks.copilot = m; if (!ok) problems.push('Copilot: the turns did not finish playing');
    if (!m.vt) problems.push('Copilot: the data question is missing its "Value today" tag');
    await words('Copilot'); await shot('50-copilot');
    await ev(() => window.__demo.hideAll());
  }
  if (D.inc.includes('teams')) {
    await ev(() => window.__demo.igGo('teams')); await W(1200);
    for (let i = 0; i < D.threads; i++) { await ev(() => { window.__demo.S.pace = 4; window.__demo.tPlay(); }); await until(() => !(window.__demo.S.xs || {}).busy, 60000, 250); await W(400); }
    const t = await ev(() => document.querySelectorAll('#tposts .tpost').length); checks.teamsPosts = t;
    if (t < D.threads) problems.push('Teams: ' + t + ' of ' + D.threads + ' threads played');
    await words('Teams'); await shot('51-teams');
  }
  if (D.inc.includes('website')) {
    await ev(() => window.__demo.igGo('website')); await W(1200);
    for (let i = 0; i < D.wturns; i++) { await ev(() => window.__demo.webPlay()); await until(() => !(window.__demo.S.xs || {}).busy, 60000, 250); await W(400); }
    const w = await ev(() => document.querySelectorAll('#wmsgs .wm, #wmsgs > div').length); checks.websiteMessages = w;
    if (w < D.wturns * 2) problems.push('Website: the chat did not play every turn');
    await words('Website'); await shot('52-website');
    await ev(() => window.__demo.webLaunch()); await W(1200); await shot('53-website-flow');
  }
  if (D.inc.includes('voice')) {
    await ev(() => window.__demo.igGo('voice')); await W(1200);
    let steps = 0; for (; steps < D.vlines + 2; steps++) { const more = await ev(() => window.__demo.xvStep()); await W(120); if (more === false) break; }
    const v = await ev(() => document.querySelector('#xp').innerText.length); checks.voice = { steps, textLength: v };
    if (steps < Math.min(10, D.vlines)) problems.push('Voice: the call stopped after ' + steps + ' lines');
    await words('Voice'); await shot('54-voice');
  }
  await ev(() => { if (window.__demo.xpClose) window.__demo.xpClose(true); window.__demo.hideAll(); });

  // 5. impact and optimizer
  if (await ev(() => !!window.__demo.openImpact)) { await ev(() => window.__demo.openImpact()); await W(1000); await words('Impact'); await shot('60-impact');
    const ib = await ev(() => { const b = document.querySelector('#impb .hw-iba'); if (!b) return null; const o = { before: document.querySelectorAll('#hwbfg .bf-c').length, paths: document.querySelectorAll('#hwbfsvg path').length }; b.querySelector('[data-hwim="after"]').click(); return o; });
    await W(900); if (ib) { Object.assign(ib, await ev(() => ({ nodes: document.querySelectorAll('#hwiwfg .wn').length, edges: document.querySelectorAll('#hwiwfg path.wfe').length, side: (() => { const w = document.querySelector('#impb .hw-iwf'); return w ? w.scrollWidth - w.clientWidth : 0; })() }))); await ev(() => document.querySelector('#impb .hw-iba').scrollIntoView({ block: 'start' })); await W(300); await shot('60b-impact-with-agents'); }
    checks.impactBA = ib; if (!ib) problems.push('Impact: the before-and-after view of Agents working together is missing'); else if (ib.before < 3 || ib.paths < 2 || ib.nodes < 3 || ib.edges < 2) problems.push('Impact: the before-and-after view is incomplete ' + JSON.stringify(ib));
    await ev(() => window.__demo.hideAll()); }
  await ev(() => window.__demo.openOpt()); await W(900); await ev(() => window.__demo.runOpt && window.__demo.runOpt()); await W(6000); await words('Optimizer'); await shot('61-optimizer'); await ev(() => window.__demo.hideAll());

  // 6. guided tour: every How it works tab, the optimizer, Copilot and Teams, then voice and the website as a choice
  await ev(() => window.__demo.resetAll()); await W(600);
  const TI = await ev(() => window.__demo.hiw && window.__demo.hiw.tour ? window.__demo.hiw.tour() : null);
  checks.tour = TI;
  const inc = D.inc.length ? D.inc : ['console'];
  if (TI) {
    const need = ['arch', 'workflow', 'ontology', 'foundryiq', 'harness', 'optchart'].concat(inc.indexOf('copilot') >= 0 ? ['m365'] : []).concat(inc.indexOf('teams') >= 0 ? ['xp:teams'] : []);
    const miss = need.filter(t => TI.targets.slice(0, TI.main).indexOf(t) < 0 && !(t === 'm365' && TI.targets.slice(0, TI.main).some(x => /^m365/.test(x))));
    if (miss.length) problems.push('Tour: the main tour misses ' + miss.join(', '));
    if ((inc.indexOf('voice') >= 0 || inc.indexOf('website') >= 0) && TI.targets.indexOf('xp:choice') !== TI.main) problems.push('Tour: no choice of the voice and website experiences at the end');
  }
  await ev(() => window.__demo.startTour()); await W(1200);
  const missed = [], seenXp = {}; let guard = 0;
  while (guard++ < 80) {
    const s = await ev(() => { const sp = document.querySelector('#tspot'), r = sp.getBoundingClientRect(), tip = document.querySelector('#ttip'); return { i: window.__demo.S.tour, w: Math.round(r.width), h: Math.round(r.height), l: Math.round(r.left), t: Math.round(r.top), title: (tip.querySelector('h4') || {}).textContent || '', vis: getComputedStyle(sp).display !== 'none', choice: !!tip.querySelector('[data-hwt]'), xp: window.__demo.S.xp, tipIn: (() => { const q = tip.getBoundingClientRect(); return q.left >= 0 && q.top >= 0 && q.right <= innerWidth + 1 && q.bottom <= innerHeight + 1; })() }; });
    if (s.i < 0) break;
    if (!s.tipIn) missed.push((s.i + 1) + ' ' + s.title + ' (tip off screen)');
    if (s.choice) {
      if (s.i === TI.main) await shot('70-tour-choice');
      const k = await ev(() => { const b = Array.from(document.querySelectorAll('#ttip [data-hwt]')).map(x => x.getAttribute('data-hwt')); return b; });
      const nextK = k.find(x => !seenXp[x]);
      if (nextK) { seenXp[nextK] = 1; await ev(x => document.querySelector('#ttip [data-hwt="' + x + '"]').click(), nextK); await W(1500);
        const xs = await ev(() => window.__demo.S.xp); if (xs !== nextK) problems.push('Tour: choosing ' + nextK + ' did not open that experience (' + xs + ')'); await shot('70-tour-' + nextK); continue; }
      await ev(() => document.querySelector('#tNext').click()); await W(600); break;
    }
    if (!s.vis || s.w < 8 || s.h < 8 || s.t > 950 || s.l > 1600) missed.push((s.i + 1) + ' ' + s.title);
    if (s.i === 0 || s.i === Math.floor((TI ? TI.main : D.tour) / 2)) await shot('70-tour-' + (s.i + 1));
    const next = await ev(() => { const b = document.querySelector('#tNext'); if (!b) return false; b.click(); return true; });
    if (!next) break; await W(1300);
  }
  checks.tourMissed = missed; checks.tourBranches = Object.keys(seenXp);
  if (missed.length) problems.push('Tour: ' + missed.length + ' stops did not find their target: ' + missed.slice(0, 4).join(' | '));
  await ev(() => window.__demo.endTour && window.__demo.endTour()); await ev(() => { if (window.__demo.S.xp && window.__demo.S.xp !== 'console' && window.__demo.xpHas('console')) window.__demo.xpClose(); });

  // 7. every load starts again: Learn collapsed, the export empty with its actions unavailable, and no choice kept on the device
  const before = await ev(() => window.__demo.hiw ? window.__demo.hiw.cart() : null);
  await page.reload(); await W(1200);
  await ev(() => window.__demo.openArch('platform')); await W(900);
  const after = await ev(() => { const c = window.__demo.hiw ? window.__demo.hiw.cart() : null, s = document.querySelector('#archb > .hw-lx details'); return { cart: c, badge: (document.querySelector('#hwcn') || {}).textContent, open: s ? s.open : null, stored: Object.keys(localStorage).filter(k => /^iqx-(cart|learn):/.test(k)) }; });
  await ev(() => document.querySelector('#hwcart').click()); await W(500);
  const empty = await ev(() => { const b = document.querySelector('#hwcd [data-hwx="copy"]'), n = document.querySelector('#hwcd .hw-cdn'); return { copyDisabled: !!(b && b.disabled), note: n ? n.textContent : '' }; });
  await page.keyboard.press('Escape'); await W(300);
  checks.reloadStartsEmpty = { before, after, empty };
  if (!before || !(before.learn + before.refs)) problems.push('Export: nothing was added before the reload, so the empty start after a reload was not tested');
  if (!after.cart || after.cart.learn || after.cart.refs || after.cart.bp || after.badge !== '0') problems.push('Export: the export did not start empty after a reload ' + JSON.stringify(after));
  if (after.open !== false) problems.push('Learn: Learn more was not collapsed after a reload (' + after.open + ')');
  if (after.stored.length) problems.push('Export: export or Learn choices are still stored on the device: ' + after.stored.join(', '));
  if (!empty.copyDisabled) problems.push('Export: Copy should be unavailable while the export is empty ' + JSON.stringify(empty));
  await page.reload(); await W(1200);  // the smaller-window checks start from a fresh load, as before

  // 8. a smaller window: the evolution and the graph still fit
  await page.setViewportSize({ width: 1366, height: 768 }); await W(500);
  await ev(() => window.__demo.openArch('foundry')); await W(1300);
  const fit = await ev(() => { const g = document.querySelector('#evg') || document.querySelector('#fq'); const b = document.querySelector('#archb'); if (!g || !b) return null; const r = g.getBoundingClientRect(), a = b.getBoundingClientRect(); return { over: Math.round(r.right - a.right) }; });
  if (fit && fit.over > 4) problems.push('1366x768: the Foundry IQ evolution overflows to the right by ' + fit.over + 'px');
  await shot('80-foundry-1366');
  const lost = [];
  for (let i = 0; i < 8; i++) { await ev(() => document.querySelector('#apNext').click()); await W(1100);
    const v = await ev(() => { const box = document.querySelector('#archb').getBoundingClientRect(); return Array.from(document.querySelectorAll('#fq [data-ev].cur')).filter(c => { const r = c.getBoundingClientRect(); return r.height && (r.top < box.top - 2 || r.bottom > box.bottom + 2); }).length; });
    if (v) lost.push(i + 1); }
  checks.evolutionFollow1366 = lost; if (lost.length) problems.push('1366x768: the Foundry IQ replay leaves highlighted parts out of view at steps ' + lost.join(', '));
  await shot('81-foundry-1366-step8');
  await ev(() => { const b = document.querySelector('#fq [data-fv="answer"]'); if (b) b.click(); }); await W(1300);
  const lostA = [];
  for (let i = 0; i < 4; i++) { await ev(() => document.querySelector('#apNext').click()); await W(1100);
    const v = await ev(() => { const box = document.querySelector('#archb').getBoundingClientRect(); const cs = Array.from(document.querySelectorAll('#fq [data-fs].cur')).map(c => c.getBoundingClientRect()).filter(r => r.height);
      if (!cs.length) return false; const top = Math.min(...cs.map(r => r.top)), bot = Math.max(...cs.map(r => r.bottom));
      return top < box.top - 2 || (bot > box.bottom + 2 && bot - top <= box.height); });
    if (v) lostA.push(i + 1); }
  checks.answerFollow1366 = lostA; if (lostA.length) problems.push('1366x768: the Foundry IQ "How it answers" replay leaves its highlight out of view at steps ' + lostA.join(', '));
  await shot('82-foundry-1366-answer-step4');

  const rep = { file: path.basename(file), tag, errors: [...new Set(errors)], problems, checks, shots: shots.length };
  console.log(JSON.stringify(rep, null, 1));
  await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(rep.errors.length || rep.problems.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(3); });
};
CHECKS["demo"] = function(){
// Headless check of a built demo. Usage: node checks.js demo <demo.html> <screenshots-dir> [tag]
// Needs Playwright (or playwright-core) and a Chromium build. Set PLAYWRIGHT_CORE to the module path and CHROMIUM_PATH to the
// browser binary when they are not in the default places. Ship only when "errors" and "problems" are both empty, after looking at the screenshots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* try the next one */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or skip this check and review the demo by hand.'); process.exit(2); }
const { chromium } = pw; const fs = require('fs');
const path = require('path');
(async () => {
  const file = process.argv[2]; const out = process.argv[3]; const tag = process.argv[4] || 'demo';
  const exe = process.env.CHROMIUM_PATH || undefined;
  const browser = await chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 950 } });
  const errors = []; const checks = {};
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  await page.goto('file://' + path.resolve(file));
  await page.waitForTimeout(500);
  const shot = async (n) => page.screenshot({ path: `${out}/${tag}-${n}.png` });
  await shot('1-dashboard');
  const fit = await page.evaluate(() => ({ chips: Array.from(document.querySelectorAll('.rc, .tile, #qbody tr, .kpi, .alert')).filter(c => Array.from(c.querySelectorAll('.st, b, span')).some(x => x.getBoundingClientRect().width > 0 && x.getBoundingClientRect().right > c.getBoundingClientRect().right + 1)).length, side: document.documentElement.scrollWidth - document.documentElement.clientWidth, board: (b => b ? b.scrollWidth - b.clientWidth : 0)(document.querySelector('.qalt.board')) }));
  checks.firstScreen = await page.evaluate(() => { const c = document.querySelector('footer.credit'); const r = c ? c.getBoundingClientRect() : null; return { layout: window.DEMO.meta.layout || 'table', scenarioStatus: ((document.querySelector('[data-tour="scenario-row"] .st') || {}).textContent || '').trim(), records: document.querySelectorAll('#qbody tr, #qalt [data-r]').length, platform: (document.querySelector('.iqpill') || {}).textContent, simulated: (document.querySelector('.simpill') || {}).textContent, credit: c ? c.textContent.trim() : null, creditAtBottom: !!r && Math.abs(r.bottom + window.scrollY - document.documentElement.scrollHeight) < 2 }; });
  await page.click('#launch'); await page.waitForTimeout(3500); await shot('2-workspace-running');
  await page.evaluate(() => { window.__demo.skip(); }); await page.waitForTimeout(1500); await shot('3-decision');
  await page.click('#stream [data-dec="revise"]'); await page.waitForTimeout(400);
  await page.click('#stream [data-dec="approve"]'); await page.evaluate(() => { window.__demo.skip(); });
  await page.waitForTimeout(2500); await shot('4-done');
  checks.guardrail = await page.evaluate(() => { const g = document.querySelector('#stream .guard'); return g ? { shown: true, text: g.querySelector('.gt').textContent.length, after: (window.DEMO.scenario.guardrail || {}).afterAgent } : { shown: false }; });
  // impact: value and before and after
  await page.evaluate(() => window.__demo.openImpact()); await page.waitForTimeout(400); await shot('4b-impact');
  checks.impact = await page.evaluate(() => { const v1 = document.querySelector('#ivn').textContent; document.querySelector('#impb [data-scn="stretch"]').click(); const v2 = document.querySelector('#ivn').textContent; document.querySelector('#impb [data-scn="conservative"]').click(); const v0 = document.querySelector('#ivn').textContent; const box = document.querySelector('#impb').getBoundingClientRect(); const steps = Array.from(document.querySelectorAll('#impb .lst')); return { conservative: v0, shown: v1, stretch: v2, recomputes: v0 !== v2, todaySteps: document.querySelectorAll('#impb .lane2.before .lst').length, agentSteps: document.querySelectorAll('#impb .lane2.after .lst.ag').length, humanSteps: document.querySelectorAll('#impb .lane2.after .lst.hu').length, clipped: steps.filter(e => { const r = e.getBoundingClientRect(); return Array.from(e.querySelectorAll('b,.lw,.lt')).some(c => c.getBoundingClientRect().right > r.right + 1 || c.getBoundingClientRect().bottom > r.bottom + 1); }).length, deltas: Array.from(document.querySelectorAll('#impb .dl .dla')).map(e => e.textContent), laneScroll: Array.from(document.querySelectorAll('#impb .lane2')).filter(e => e.scrollWidth > e.clientWidth + 2).length, wide: Array.from(document.querySelectorAll('#impb .dls, #impb .impv')).filter(e => e.getBoundingClientRect().right > box.right + 2).length }; });
  await page.evaluate(() => window.__demo.hideAll());
  await page.click('#sugg [data-p="0"]'); await page.waitForTimeout(1200);
  { const np = await page.$$eval('#sugg [data-p]', e => e.length); checks.chatPrompts = np; await page.click('#sugg [data-p="' + Math.max(0, Math.min(2, np - 1)) + '"]'); } await page.waitForTimeout(1200); await shot('5-chat');
  await page.evaluate(() => { const A = window.DEMO.scenario.agents.find(a => (a.findings || []).some(f => (f.sources || []).length)); if (A && window.__demo.igRsToggle && document.querySelector('#rsn-' + A.id) && !document.querySelector('#rsn-' + A.id + '.open')) window.__demo.igRsToggle(A.id); }); await page.waitForTimeout(300);
  await page.click('#stream .rs.open .srcl, #stream .finds .srcl'); await page.waitForTimeout(400); await shot('6-knowledge');
  await page.click('#kp [data-kt="cust"]'); await page.waitForTimeout(200); await shot('6b-knowledge-cust');
  await page.keyboard.press('Escape');
  // How it works opens on the platform view
  await page.evaluate(() => { window.__demo.S.skip = false; window.__demo.openArch(); });
  await page.waitForTimeout(400);
  checks.tabs = await page.$$eval('#archtabs .tab', els => els.map(e => e.textContent));
  checks.openTab = await page.$eval('#archtabs .tab.on', el => el.textContent);
  // agents working together
  await page.evaluate(() => window.__demo.openArch('workflow')); await page.evaluate(() => { const b = document.querySelector('#archb [data-wfm="after"]'); if (b) b.click(); });
  await page.waitForTimeout(600); await shot('7-workflow');
  checks.workflowNodes = await page.$$eval('#wfg .wn', els => els.length);
  checks.workflowEdges = await page.$$eval('#wfg path.wfe', els => els.length);
  checks.workflowOverflow = await page.evaluate(() => { const g = document.querySelector('#wfg'); const r = g.getBoundingClientRect(); let bad = []; document.querySelectorAll('#wfg .wn, #wfg .wfl').forEach(n => { const b = n.getBoundingClientRect(); if (b.left < r.left - 2 || b.right > r.right + 2 || b.top < r.top - 2 || b.bottom > r.bottom + 2) bad.push(n.textContent.slice(0, 30)); }); return bad; });
  checks.nodeOverlap = await page.evaluate(() => { const ns = Array.from(document.querySelectorAll('#wfg .wn')).map(n => n.getBoundingClientRect()); let c = 0; for (let i = 0; i < ns.length; i++) for (let j = i + 1; j < ns.length; j++) { const a = ns[i], b = ns[j]; if (a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top) c++; } return c; });
  checks.labelOverlap = await page.evaluate(() => { const ls = Array.from(document.querySelectorAll('#wfg .wfl')).map(n => [n.textContent, n.getBoundingClientRect()]); const ns = Array.from(document.querySelectorAll('#wfg .wn')).map(n => n.getBoundingClientRect()); let out = []; ls.forEach(([t, a], i) => { ns.forEach(b => { if (a.left < b.right - 4 && a.right > b.left + 4 && a.top < b.bottom - 4 && a.bottom > b.top + 4) out.push('label/node: ' + t); }); ls.forEach(([t2, b], j) => { if (j > i && a.left < b.right - 2 && a.right > b.left + 2 && a.top < b.bottom - 2 && a.bottom > b.top + 2) out.push('label/label: ' + t + ' | ' + t2); }); }); return out; });
  await page.click('#apNext'); await page.click('#apNext'); await page.waitForTimeout(500); await shot('7a-workflow-step2');
  for (let i = 0; i < 5; i++) await page.click('#apNext');
  await page.waitForTimeout(400); await shot('7a2-workflow-step7');
  await page.click('#wfg .wn.person'); await page.waitForTimeout(400); await shot('7b-workflow-person');
  // platform
  await page.evaluate(() => window.__demo.openArch('platform')); await page.waitForTimeout(400); await shot('7c-platform');
  checks.platform = await page.evaluate(() => ({ title: document.querySelector('#archtitle').textContent, trustControls: document.querySelectorAll('#archb .trust .tc').length, toolboxes: document.querySelectorAll('#archb .tbxc').length, agents: document.querySelectorAll('#archb .ach').length }));
  await page.click('#apNext'); await page.click('#apNext'); await page.click('#apNext'); await page.waitForTimeout(300); await shot('7d-platform-step3');
  // fabric iq
  await page.evaluate(() => window.__demo.openArch('fabric')); await page.waitForTimeout(500); await shot('7e-fabric');
  checks.ontoOverflow = await page.evaluate(() => { const g = document.querySelector('#ontog'); if (!g) return []; const r = g.getBoundingClientRect(); let bad = []; document.querySelectorAll('#ontog .onode, #ontog .olbl').forEach(n => { const b = n.getBoundingClientRect(); if (b.left < r.left || b.right > r.right || b.top < r.top || b.bottom > r.bottom) bad.push(n.textContent); }); return bad; });
  checks.ontoOverlap = await page.evaluate(() => { const ns = Array.from(document.querySelectorAll('#ontog .onode, #ontog .olbl')).map(n => [n.textContent, n.getBoundingClientRect()]); let out = []; for (let i = 0; i < ns.length; i++) for (let j = i + 1; j < ns.length; j++) { const a = ns[i][1], b = ns[j][1]; if (a.left < b.right - 3 && a.right > b.left + 3 && a.top < b.bottom - 3 && a.bottom > b.top + 3) out.push(ns[i][0] + ' | ' + ns[j][0]); } return out; });
  await page.click('#apNext'); await page.click('#apNext'); await page.waitForTimeout(300); await shot('7f-fabric-step2');
  await page.evaluate(() => { const b = document.querySelector('#archb'); b.scrollTop = b.scrollHeight; }); await page.waitForTimeout(200); await shot('7f2-fabric-bottom');
  // Foundry IQ: knowledge agents can trust
  await page.evaluate(() => { window.__demo.openArch('foundry'); const b = document.querySelector('#fq [data-fv="answer"]'); if (b) b.click(); }); await page.waitForTimeout(900); await shot('7j-foundry');
  const fqCheck = () => page.evaluate(() => { const bad = []; document.querySelectorAll('#fq .fq-row > *, #fq .fq-merge, #fq .fq-plan, #fq .fq-caller, #fq .fq-kb, #fq .fqc-st, #fq .fqc-c, #fq .fqc-src, #fq .fqc-ans, #fq .fqc-p').forEach(n => { const r = n.getBoundingClientRect(); const over = Array.from(n.querySelectorAll('*')).some(c => { const q = c.getBoundingClientRect(); return q.width > 0 && (q.right > r.right + 2 || q.bottom > r.bottom + 2); }); const clipped = getComputedStyle(n).overflow === 'hidden' && n.scrollWidth > n.clientWidth + 2; if (over || clipped) bad.push((n.className || '') + ': ' + n.textContent.slice(0, 40)); }); const m = document.querySelector('#archb'); const sw = document.querySelector('.fq-sw .on'); const hide = Array.from(document.querySelectorAll('#archb .ksx, #archb .kh, #archb .lx, #archb #qb, #archb .fq-bot')); hide.forEach(e => e.style.display = 'none'); const eh = m.scrollHeight - m.clientHeight; hide.forEach(e => e.style.display = ''); return { bad, extraHeight: eh, view: sw ? sw.textContent : '' }; });
  checks.foundryAnswer = await fqCheck();
  await page.click('#apNext'); await page.waitForTimeout(400); await shot('7k-foundry-plan');
  await page.click('#apNext'); await page.waitForTimeout(600); await shot('7l-foundry-search');
  await page.click('#apNext'); await page.waitForTimeout(400); await shot('7l2-foundry-answer');
  await page.click('#apNext'); await page.waitForTimeout(400); await shot('7m-foundry-caller');
  await page.click('#apNext'); await page.waitForTimeout(700); await shot('7n-foundry-rag');
  await page.click('#apNext'); await page.waitForTimeout(700); await shot('7o-foundry-fiq');
  checks.foundryCompare = await fqCheck();
  await page.click('#apAll'); await page.waitForTimeout(300); await shot('7p-foundry-compare-all');
  // harness
  await page.evaluate(() => window.__demo.openArch('harness')); await page.waitForTimeout(400); await shot('7g-harness');
  await page.click('#hcard [data-hc="md"][data-hv="Anthropic"]:not(.on), #hcard [data-hc="md"][data-hv="MAI"]:not(.on)'); await page.waitForTimeout(300); await shot('7h-harness-whatif');
  await page.evaluate(() => window.__demo.openArch('details')); await page.waitForTimeout(300); await shot('7i-details');
  await page.evaluate(() => window.__demo.hideAll());
  // optimizer
  await page.evaluate(() => window.__demo.openOpt()); await page.waitForTimeout(300);
  if (await page.$('#optRun')) { await page.click('#optRun'); await page.waitForTimeout(4200); await page.click('#optPro'); await page.waitForTimeout(300); } await shot('8-optimizer');
  await page.evaluate(() => window.__demo.hideAll());
  // Microsoft 365 Copilot: three turns, each with a thinking panel (agent, toolbox, IQ tool, result), sources and details
  await page.evaluate(() => window.__demo.openM365()); await page.waitForTimeout(150);
  checks.m365Labels = await page.evaluate(() => { const m = document.querySelector('#m365'); const tx = m.innerText; return { auto: /Auto ▾/.test(m.querySelector('.ctop').innerText), chat: Array.from(m.querySelectorAll('.comp .tg span')).some(x => x.textContent.trim() === 'Chat'), automatic: /Automatic/.test(tx), conversation: /\bConversation\b/.test(tx) }; });
  await page.waitForTimeout(450); await shot('9a-m365-hello');
  await page.evaluate(() => { window.__demo.S.pace = 4; });
  const think = (i) => page.evaluate((i) => { const mt = document.querySelector('#mt' + i); if (!mt) return null; const t = window.DEMO.m365.turns[i] || {}; const st = Array.from(mt.querySelectorAll('.mstep:not(.mcomp)')); const box = mt.getBoundingClientRect(); const over = Array.from(mt.querySelectorAll('.mtool,.mtbx,.mtx,.ms3,.msum')).filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > box.right + 1; }).length; return { kind: t.kind || 'agent', steps: st.length, agent: st.filter(x => x.querySelector('.ms1 .mav') && (t.kind === 'data' || x.querySelector('.mtx b'))).length, tool: st.filter(x => x.querySelector('.mtool')).length, result: st.filter(x => x.querySelector('.ms3')).length, plan: t.kind === 'data' || !!(mt.querySelector('.mtp span') && mt.querySelector('.mtp span').textContent.length > 20), compose: !!mt.querySelector('.mcomp.done'), closed: mt.classList.contains('closed'), head: (mt.querySelector('.mtl') || {}).textContent, overflow: over }; }, i);
  const nTurns = await page.evaluate(() => window.DEMO.m365.turns.length); checks.m365Thinking = [];
  await page.waitForSelector('#mts0 .mstep.done', { timeout: 20000 }); await page.waitForTimeout(250); await shot('9a2-m365-thinking');
  for (let i = 0; i < nTurns; i++) {
    if (i > 0) await page.click('#cfoot [data-next]');
    await page.waitForSelector('#mt' + i + ':not(.live)', { timeout: 60000 }); await page.waitForTimeout(500); await shot('9b-m365-turn' + (i + 1));
    checks.m365Thinking.push(await think(i));
  }
  checks.m365EarlierClosed = await page.evaluate(() => document.querySelector('#mt0').classList.contains('closed'));
  checks.m365SourcesClosed = await page.evaluate(() => !document.querySelector('#cop').classList.contains('src'));
  if (await page.$('#conv [data-acgo]')) { await page.click('#conv [data-acgo]'); await page.waitForTimeout(300); }
  await page.click('#am' + (nTurns - 1) + ' .mans .cm'); await page.waitForTimeout(400); await shot('9e-m365-cite-details');
  await page.click('#mt1 [data-mt]'); await page.evaluate(() => { const b = document.querySelector('#cbody'), u = document.querySelector('#um1'); b.scrollTop += u.getBoundingClientRect().top - b.getBoundingClientRect().top - 8; }); await page.waitForTimeout(300); await shot('9f-m365-thinking-details');
  checks.m365Details = await page.evaluate(() => { const mt = document.querySelector('#mt1'); return { open: !mt.classList.contains('closed'), results: Array.from(mt.querySelectorAll('.ms3')).filter(e => e.offsetParent).length }; });
  checks.m365Turns = await page.$$eval('#conv .um', els => els.length);
  checks.m365Markers = await page.$$eval('#conv .cm', els => els.length);
  await page.evaluate(() => window.__demo.hideAll());
  await page.evaluate(() => window.__demo.closeWorkspace()); await page.waitForTimeout(300); await shot('10-dashboard-after');
  checks.afterRun = await page.evaluate(() => ({ status: ((document.querySelector('[data-tour="scenario-row"] .st') || {}).textContent || '').trim(), kpiUpdated: !!document.querySelector('.kpi.upd'), alerts: Array.from(document.querySelectorAll('.alert p')).map(e => e.textContent.slice(0, 60)) }));
  // tour
  await page.evaluate(() => window.__demo.resetAll()); await page.waitForTimeout(300);
  await page.evaluate(() => window.__demo.startTour());
  const tour = await page.evaluate(() => { const T = window.__demo.hiw && window.__demo.hiw.tour ? window.__demo.hiw.tour() : null; return T ? T.targets.slice(0, T.main) : (window.DEMO.tour || []).map(t => t.target); });
  for (let i = 0; i < tour.length; i++) { await page.waitForTimeout(900); if (['guardrail', 'impact', 'arch', 'workflow', 'ontology', 'foundryiq', 'harness', 'm365'].includes(tour[i]) || i === 3) await shot('11-tour-' + (i + 1) + '-' + tour[i].replace(/[:]/g, '_')); if (i < tour.length - 1) await page.click('#tNext'); }
  await page.click('#tNext'); await page.waitForTimeout(300); await page.evaluate(() => window.__demo.endTour());
  const stats = await page.evaluate(() => ({ html: document.documentElement.outerHTML.length, ext: Array.from(document.querySelectorAll('script[src],link[href]')).length }));
  // one list of everything that must be fixed before shipping
  const problems = []; const add = (bad, msg) => { if (bad) problems.push(msg); };
  const F = checks.firstScreen || {}, I = checks.impact || {}, P = checks.platform || {}, L = checks.m365Labels || {};
  add(!F.credit || !F.creditAtBottom, 'first screen: the footer note is missing or is not the last visible element');
  add(/Built by/i.test(F.credit || ''), 'first screen: the footer still carries a Built by credit line');
  add(!/simulated/i.test(F.simulated || ''), 'first screen: the simulation label is missing');
  add(!(F.records >= 8), 'first screen: fewer than 8 records are shown');
  add(!(checks.guardrail || {}).shown, 'the safety check card did not appear in the agent run');
  add(!I.recomputes, 'impact: the value does not change between scenarios');
  add(I.clipped > 0 || I.wide > 0 || I.laneScroll > 0, 'impact: a lane or a step does not fit on the screen; use 8 steps or fewer per lane and shorter step text');
  add((checks.afterRun || {}).status === F.scenarioStatus, 'first screen: the scenario record looks the same after the agents finish; add scenario.monitor.recordUpdate');
  add(fit.chips > 0, 'first screen: text leaves its card; shorten the status, the label or the first column');
  add(fit.side > 2, 'first screen: the page scrolls sideways');
  add(fit.board > 2, 'first screen: the board scrolls sideways; use five stages or fewer');
  add(checks.chatPrompts < 3, 'chat: fewer than three suggested prompts');
  add((checks.tabs || []).length < 5, 'How it works shows fewer than five tabs');
  add(P.trustControls !== 4 || P.toolboxes < 2, 'How it works: four trust controls and two toolboxes are expected');
  add((checks.workflowOverflow || []).length > 0 || checks.nodeOverlap > 0 || (checks.labelOverlap || []).length > 0, 'Agents working together: nodes or labels overlap or leave the canvas (' + [(checks.workflowOverflow || []).length ? 'outside: ' + checks.workflowOverflow.slice(0, 3).join(', ') : '', checks.nodeOverlap ? checks.nodeOverlap + ' node pairs overlap' : '', (checks.labelOverlap || []).slice(0, 3).join('; ')].filter(Boolean).join(' · ') + '); move nodes to free cells or shorten edge labels');
  add((checks.ontoOverflow || []).length > 0 || (checks.ontoOverlap || []).length > 0, 'Fabric IQ: the ontology graph overlaps or leaves its area');
  for (const [k, name] of [['foundryAnswer', 'How it answers'], ['foundryCompare', 'Versus traditional RAG']]) { const v = checks[k] || {}; add((v.bad || []).length > 0, 'Foundry IQ, ' + name + ': text overflows its box'); add(v.extraHeight > 32, 'Foundry IQ, ' + name + ': the view needs scrolling; shorten the question or the answers'); }
  add(!L.auto || !L.chat || L.automatic || L.conversation, 'Copilot screen: the model picker must read Auto and the composer Chat | Cowork');
  add(!(checks.m365Turns >= 3) || checks.m365Turns < (checks.m365Thinking || []).length, 'Copilot screen: not every turn played');
  add(!checks.m365SourcesClosed, 'Copilot screen: the references pane opened by itself; it must stay collapsed until selected');
  (checks.m365Thinking || []).forEach((t, i) => { const n = 'Copilot turn ' + (i + 1) + ': ';
    add(!t, n + 'no thinking panel'); if (!t || t.kind === 'cowork') return;
    add(i === 0 && t.kind !== 'data', n + 'the first turn must be the data question answered from Power BI semantic models');
    add(t.agent !== t.steps || t.tool !== t.steps || t.result !== t.steps, n + 'a thinking step lacks its ' + (t.kind === 'data' ? 'source chip' : 'agent, its toolbox and tool') + ', or its result');
    add(!t.plan, n + 'the plan (thought) is missing'); add(t.overflow > 0, n + 'text overflows the thinking panel');
    add(!t.closed || !/^Reasoning for /.test(t.head || ''), n + 'the thinking did not collapse to "Reasoning for ..." at the end'); });
  add(!(checks.m365Details || {}).open || !((checks.m365Details || {}).results > 0), 'Copilot screen: selecting "Reasoning for ..." did not show the steps');
  checks.firstScreenFit = fit; console.log(JSON.stringify({ errors, problems, checks, stats }));
  await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(errors.length || problems.length ? 1 : 0);
})().catch(e => { console.error('TEST FAILED', e); process.exit(1); });
};
CHECKS["experiences"] = function(){
// Headless check of realistic agent time, the Copilot data question (labels, collapsed thinking and references),
// and the customer website, Teams channel and voice agent experiences. Usage: node checks.js experiences <demo.html> <screenshots-dir> [tag]
// Ship only when "errors" and "problems" are both empty, after looking at the screenshots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* next */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or review the demo by hand.'); process.exit(2); }
const { chromium } = pw; const fs = require('fs'); const path = require('path');
(async () => {
  const file = process.argv[2], out = process.argv[3], tag = process.argv[4] || 'experiences';
  const exe = process.env.CHROMIUM_PATH || undefined;
  const browser = await chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 950 } });
  const errors = [], problems = [], checks = {};
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  await page.goto('file://' + path.resolve(file)); await page.waitForTimeout(600);
  const shot = (n) => page.screenshot({ path: `${out}/${tag}-${n}.png` });
  const add = (c, m) => { if (c) problems.push(m); };
  const overflow = (sel) => page.evaluate((sel) => { const root = document.querySelector(sel); if (!root) return -1; const R = root.getBoundingClientRect(); return Array.from(root.querySelectorAll('*')).filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).position !== 'fixed' && (r.right > R.right + 2 || r.left < R.left - 2) && !e.closest('.wsite,.tposts,.vtr,.vtp,.cbody,.cside,.stream,.wmsgs,.xbtsp'); }).length; }, sel);
  const X = await page.evaluate(() => window.DEMO.experiences || {});
  const inc = await page.evaluate(() => window.__demo.xpKeys());
  const has = (k) => inc.indexOf(k) >= 0;
  const con = has('console');
  checks.include = inc;
  await page.waitForTimeout(400);
  if (con) {
    // header switcher (only when there is more than one experience)
    checks.switcher = await page.evaluate(() => Array.from(document.querySelectorAll('#head .xsw [data-xp]')).map(b => b.getAttribute('data-xp')));
    const lead = await page.evaluate(() => window.__demo.xpLead());
    if (lead !== 'console') await page.evaluate(() => window.__demo.xpClose());
    checks.helpKeys = await page.evaluate(() => Array.from(document.querySelectorAll('#help kbd')).map(k => k.textContent.trim()));
    checks.tourM365 = await page.evaluate(() => window.__demo.tourTargets().filter(t => /^m365/.test(t || '')).length);
    await shot('a-dashboard');
  } else {
    // focused demo: it opens on the lead experience, with How it works in the bar and no way back to a console
    checks.focused = await page.evaluate(() => ({ open: document.querySelector('#xp').classList.contains('on'), xp: window.__demo.S.xp, lead: window.__demo.xpLead(), close: !!document.querySelector('#xclose'), arch: !!document.querySelector('#xarch'), tabs: Array.from(document.querySelectorAll('#xp .xbar .xsw [data-xp]')).map(b => b.getAttribute('data-xp')), one: !!document.querySelector('#xp .xbar .xone') }));
    await shot('a-focused-lead');
    await page.click('#xarch'); await page.waitForTimeout(500);
    checks.focusedArch = await page.evaluate(() => document.querySelector('#arch').classList.contains('on'));
    await shot('a2-focused-how-it-works');
    await page.evaluate(() => window.__demo.hideAll()); await page.waitForTimeout(200);
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    checks.focusedEsc = await page.evaluate(() => document.querySelector('#xp').classList.contains('on'));
  }
  // console: realistic time
  if (con) {
  await page.evaluate(() => { window.__demo.S.pace = 4; }); await page.evaluate(() => window.__demo.openWorkspace(window.DEMO.scenario.recordId, false));
  await page.waitForTimeout(300); await page.click('#runbtn');
  await page.waitForFunction(() => !!document.querySelector('#stream .runclk #rcel') && /Working/.test(Array.from(document.querySelectorAll('#stream .stline')).map(x => x.textContent).join(' ')) && !!document.querySelector('#stream .aprog i'), null, { timeout: 15000 }).catch(() => {}); await shot('b-agent-time');
  checks.agentTime = await page.evaluate(() => ({ clock: !!document.querySelector('#stream .runclk #rcel'), working: Array.from(document.querySelectorAll('#stream .stline')).map(x => x.textContent).join(' | '), bar: !!document.querySelector('#stream .aprog i'), line: ((document.querySelector('#stream .aline') || {}).textContent || '').length }));
  await page.evaluate(() => window.__demo.skip()); await page.waitForTimeout(1500);
  checks.agentDone = await page.evaluate(() => Array.from(document.querySelectorAll('#stream .stline')).map(x => x.textContent));
  await page.evaluate(() => window.__demo.fastForward('done')); await page.waitForSelector('#stream .nextbar', { timeout: 30000 }); await page.waitForTimeout(400); await shot('b2-nextbar');
  checks.nextBtn = await page.evaluate(() => { const b = document.querySelector('#stream .nextbar .btn.primary'); return b ? (b.getAttribute('data-go') || b.getAttribute('data-xp')) : null; });
  await page.evaluate(() => window.__demo.closeWorkspace());
  }
  // Copilot
  if (has('copilot')) {
  await page.evaluate(() => { window.__demo.S.pace = 2; window.__demo.xpOpen('copilot'); }); await page.waitForTimeout(150);
  await page.waitForSelector('#mts0 .mstep.done', { timeout: 20000 }); await shot('c-m365-thinking');
  await page.waitForSelector('#mt0:not(.live)', { timeout: 30000 }); await page.waitForTimeout(500); await shot('d-m365-data-answer');
  checks.m365Data = await page.evaluate(() => { const mt = document.querySelector('#mt0'); return { kind: (window.DEMO.m365.turns[0] || {}).kind, closed: mt.classList.contains('closed'), head: (mt.querySelector('.mtl') || {}).textContent, srcOpen: document.querySelector('#cop').classList.contains('src'), label: document.querySelector('#mlab').classList.contains('on'), chart: !!document.querySelector('#ans0 .pbiv svg'), callout: !!document.querySelector('#ans0 .pbix, #igkbp, #igkb'), lblchip: !!document.querySelector('#ans0 .lblc'), agentChips: document.querySelectorAll('#mt0 .mtbx:not(.pbic)').length }; });
  await page.click('#mlab'); await page.waitForTimeout(250); await shot('e-m365-label');
  checks.labelPop = await page.evaluate(() => { const p = document.querySelector('#mlpop'); return { on: p.classList.contains('on'), text: p.innerText.slice(0, 80) }; });
  await page.click('#cbody'); await page.click('#ans0 [data-srcbtn]'); await page.waitForTimeout(300); await shot('f-m365-references');
  checks.refs = await page.evaluate(() => ({ open: document.querySelector('#cop').classList.contains('src'), groups: Array.from(document.querySelectorAll('#cside .rgrp')).map(b => b.textContent.trim()), labeled: document.querySelectorAll('#cside .lbli').length }));
  await page.click('#csx');
  await page.click('#cfoot [data-next]'); await page.waitForSelector('#mts1 .mstep', { timeout: 20000 }); await page.waitForTimeout(1500); await shot('g-m365-agent-thinking');
  await page.waitForSelector('#mt1:not(.live)', { timeout: 60000 }); await page.waitForTimeout(400); await shot('h-m365-agent-answer');
  checks.m365Agent = await page.evaluate(() => { const mt = document.querySelector('#mt1'); return { closed: mt.classList.contains('closed'), head: (mt.querySelector('.mtl') || {}).textContent, earlier: document.querySelector('#mt0').classList.contains('closed'), srcOpen: document.querySelector('#cop').classList.contains('src') }; });
  await page.click('#mt1 [data-mt]'); await page.waitForTimeout(250); await shot('i-m365-expanded');
  checks.expanded = await page.evaluate(() => ({ open: !document.querySelector('#mt1').classList.contains('closed'), steps: Array.from(document.querySelectorAll('#mt1 .mstep')).filter(e => e.offsetParent).length }));
  await page.evaluate(() => window.__demo.hideAll());
  }
  // website
  if (has('website')) {
    await page.evaluate(() => window.__demo.xpOpen('website')); await page.waitForTimeout(1200); await shot('j-website');
    checks.siteOverflow = await overflow('#xstage');
    await page.click('#wfab'); await page.waitForTimeout(300);
    for (let k = 0; k < (X.website.turns || []).length; k++) { await page.click('#wchips [data-wnext]'); await page.waitForFunction((k) => window.__demo.S.xs.turn > k && !window.__demo.S.xs.busy, k, { timeout: 30000 }); await page.waitForTimeout(300); if (k === 0) await shot('k-website-chat'); }
    await page.click('#wmsgs [data-wlaunch]'); await page.waitForSelector('#wfdone .wfok', { timeout: 30000 }); await page.waitForTimeout(300); await shot('l-website-launched');
    await page.click('#wfx'); await page.click('#xbts'); await page.waitForTimeout(300); await shot('m-website-behind');
    checks.website = await page.evaluate(() => ({ msgs: document.querySelectorAll('#wmsgs .wm').length, noWork: !!document.querySelector('#xbtsp .xno'), turns: document.querySelectorAll('#xbtsp .xturn').length, handoff: !!document.querySelector('#xbtsp .xho') }));
  }
  if (has('teams')) {
    await page.evaluate(() => window.__demo.xpOpen('teams')); await page.waitForTimeout(500); await shot('n-teams');
    for (let k = 0; k < (X.teams.threads || []).length; k++) { await page.click('#tpost'); if (k === 0) { await page.waitForTimeout(3500); await shot('o-teams-working'); } await page.waitForFunction((k) => window.__demo.S.xs.th > k && !window.__demo.S.xs.busy, k, { timeout: 60000 }); await page.waitForTimeout(300); if (k === 0) { await shot('p-teams-card'); const ap = await page.$('#tp0a [data-tact="0"]'); if (ap && X.teams.threads[0].approve) { await ap.click(); await page.waitForTimeout(1800); await shot('q-teams-approved'); } } }
    await page.click('#xbts'); await page.waitForTimeout(300); await shot('r-teams-behind');
    checks.teams = await page.evaluate(() => ({ posts: document.querySelectorAll('#tposts .tpost').length, cards: document.querySelectorAll('#tposts .acd.fin').length, worked: Array.from(document.querySelectorAll('#tposts .tpt')).map(x => x.textContent).filter(t => /worked/.test(t)), yes: !!document.querySelector('#xbtsp .xyes') }));
    checks.teamsOverflow = await overflow('#xstage');
  }
  if (has('voice')) {
    await page.evaluate(() => window.__demo.xpOpen('voice')); await page.waitForTimeout(500); await shot('s-voice');
    checks.voiceStart = await page.evaluate(() => ({ audioOff: window.__demo.XV.on === false && document.querySelector('#vaud').getAttribute('aria-pressed') === 'false' && /Audio off/.test(document.querySelector('#vaud').textContent), pickers: !!document.querySelector('#vsa') && !!document.querySelector('#vsc'), hint: !!document.querySelector('#vtr .vnote'),
      syn: (document.querySelector('#vsyn') || {}).textContent || '', hintSyn: /synthetic/i.test((document.querySelector('#vtr .vnote') || {}).textContent || '') }));
    // the synthetic preview voice: the status says so with the audio on, and the notice flashes; then the audio goes back off
    await page.click('#vaud'); await page.waitForTimeout(150);
    checks.voiceStart.audSyn = await page.evaluate(() => /synthetic/i.test((document.querySelector('#vaudst') || {}).textContent || '') && document.querySelector('#vsyn').classList.contains('flash'));
    await page.click('#vaud'); await page.waitForTimeout(100);
    await page.evaluate(() => { window.__demo.S.pace = 4; }); await page.click('#vplay');
    await page.waitForTimeout(5000); await shot('t-voice-call');
    await page.waitForFunction(() => /Call ended/.test((document.querySelector('#vstate') || {}).textContent || ''), null, { timeout: 120000 });
    await page.waitForTimeout(400); await shot('u-voice-ended');
    checks.voice = await page.evaluate(() => ({ lines: document.querySelectorAll('#vtr .vl:not(.vnote)').length, tools: document.querySelectorAll('#vtr .vtc').length, spans: document.querySelectorAll('#vtp .vsp, #vtp .ig-vbar i').length, outcome: !!document.querySelector('#vtr .vout'), summary: !!document.querySelector('#vtr .vout .vsumk'),
      unlit: Array.from(document.querySelectorAll('#vtr .vl:not(.cutoff) .vcap span')).filter(x => !x.classList.contains('on')).length, words: document.querySelectorAll('#vtr .vcap span').length, cut: document.querySelectorAll('#vtr .vl.cutoff').length, bargeIn: document.querySelectorAll('#vtr .vbi').length,
      sum2: /synthetic/i.test((document.querySelector('#vtr .vout .vsyn2') || {}).textContent || '') }));
    checks.voiceBargeData = (X.voice.lines || []).filter(l => l.interrupt).length;
    await page.click('[data-vt="setup"]'); await page.waitForTimeout(250); await shot('v-voice-setup');
    checks.voiceSetup = await page.evaluate(() => ({ ins: document.querySelectorAll('#vtp .vins').length, noWork: !!document.querySelector('#vtp .xno'), syn3: /synthetic/i.test((document.querySelector('#vtp .vsyn3') || {}).textContent || '') }));
    checks.voiceOverflow = await overflow('#xstage');
  }
  const C = checks;
  if (con) {
  add(inc.length > 1 && (C.switcher || []).join() !== inc.join(), 'header: the experience switcher does not match the experiences in this demo: ' + (C.switcher || []).join());
  add(has('copilot') ? C.nextBtn !== 'm365' : (inc.length > 1 && C.nextBtn === 'm365'), 'console: the closing bar button does not follow the experiences in this demo');
  add(!has('copilot') && C.tourM365 > 0, 'tour: a Copilot stop is still in the tour without Copilot');
  add(['M', 'W', 'C', 'V'].some((k, i) => (C.helpKeys || []).indexOf(k) >= 0 && !has(['copilot', 'website', 'teams', 'voice'][i])), 'help: a key for an experience that is not in the demo');
  add(!(C.agentTime && C.agentTime.clock && /Working/.test(C.agentTime.working) && C.agentTime.bar), 'console: the run clock, the working clock or the progress bar is missing');
  add(!(C.agentDone || []).every(t => /Done in/.test(t)), 'console: an agent card does not show its time when done');
  } else {
  const F = C.focused || {};
  add(!F.open || F.xp !== F.lead, 'focused demo: it does not open on the lead experience');
  add(F.close, 'focused demo: shows a close button that leads to a hidden console');
  add(!F.arch || !C.focusedArch, 'focused demo: How it works is missing from the bar or does not open');
  add(!C.focusedEsc, 'focused demo: Escape closed the experience');
  add(inc.length > 1 ? F.tabs.join() !== inc.join() : !F.one, 'focused demo: the experience tabs do not match the experiences in this demo');
  }
  const md = has('copilot') ? (C.m365Data || {}) : null;
  if (md) {
  add(md.kind !== 'data', 'Copilot turn 1 is not the data question');
  add(!md.closed, 'Copilot turn 1: the thinking did not collapse at the end');
  add(!/^Reasoning for \d+s$/.test(md.head || ''), 'Copilot turn 1: the collapsed line is not "Reasoning for Ns": ' + md.head);
  add(md.srcOpen, 'Copilot: the references pane opened by itself; it must stay collapsed');
  add(!md.label || !md.lblchip, 'Copilot turn 1: the sensitivity label is not shown on the conversation and the answer');
  add(!md.chart || !md.callout, 'Copilot turn 1: the Power BI chart or the talk-to-your-data callout is missing');
  add(md.agentChips > 0, 'Copilot turn 1: shows an agent toolbox; the data answer must not use agents');
  add(!(C.labelPop || {}).on, 'Copilot: the label popover did not open');
  add(!(C.refs || {}).open || !(C.refs.groups || []).some(g => /Citations/.test(g)) || !(C.refs.labeled > 0), 'Copilot: references do not open with Citations and a labeled item');
  add(!(C.m365Agent || {}).closed || !(C.m365Agent || {}).earlier, 'Copilot agent turn: thinking did not collapse');
  add(!/^Reasoning for (\d+m( \d+s)?|\d+s)$/.test((C.m365Agent || {}).head || ''), 'Copilot agent turn: bad reasoning label ' + (C.m365Agent || {}).head);
  add(!(C.expanded || {}).open || !((C.expanded || {}).steps > 1), 'Copilot: expanding the reasoning line does not show the steps');
  }
  if (has('website')) { add(!(C.website.msgs >= 5 && C.website.noWork && C.website.turns >= 2), 'website: the chat, the behind-the-scenes turns or the no-Work-IQ note is missing'); add(C.siteOverflow > 0, 'website: ' + C.siteOverflow + ' elements overflow'); }
  if (has('teams')) { add(!(C.teams.cards === (X.teams.threads || []).length && C.teams.worked.length === C.teams.cards && C.teams.yes), 'teams: a request did not get its card or work time'); add(C.teamsOverflow > 0, 'teams: ' + C.teamsOverflow + ' elements overflow'); }
  if (has('voice')) { add(!(C.voice.lines >= (X.voice.lines || []).length && C.voice.spans >= 6 && C.voice.outcome && C.voice.summary), 'voice: the call did not play through with its trace and call summary');
    add(!(C.voiceStart || {}).audioOff, 'voice: the audio does not start off');
    add(!/Synthetic preview voice/.test((C.voiceStart || {}).syn || '') || (X.voice.voiceName && ((C.voiceStart || {}).syn || '').indexOf(X.voice.voiceName) < 0), 'voice: the synthetic preview voice notice or the production voice name is missing');
    add(!((C.voiceStart || {}).hintSyn && (C.voiceStart || {}).audSyn), 'voice: the audio hint or the audio status does not say the voice is a synthetic preview');
    add(!C.voice.sum2, 'voice: the call summary does not say the voice was a synthetic preview'); add(!(C.voiceSetup || {}).syn3, 'voice: the agent setup does not say the demo voice is a synthetic preview'); add(!(C.voiceStart || {}).pickers, 'voice: the agent and caller voice pickers are missing');
    add(C.voice.unlit > 0 || !(C.voice.words > 20), 'voice: the live captions did not light every spoken word (' + C.voice.unlit + ' left)');
    add(C.voiceBargeData > 0 && !(C.voice.cut >= C.voiceBargeData && C.voice.bargeIn >= C.voiceBargeData), 'voice: the barge-in was not shown'); add(!(C.voiceSetup.ins >= 3), 'voice: the agent setup is missing the instructions'); add(C.voiceOverflow > 0, 'voice: ' + C.voiceOverflow + ' elements overflow'); }
  console.log(JSON.stringify({ errors, problems, checks }, null, 1));
  await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(errors.length || problems.length ? 1 : 0);
})();
};
CHECKS["iq"] = function(){
// Headless check of the Microsoft IQ layer in a built demo: collapsed plugin and toolboxes with skills, Agents working together sized to the window,
// the historical lakehouse platform and One copy, any engine (when iqx.estate is set), the impact levers (customer edition), the experience switcher.
// Usage: node checks.js iq <demo.html> <screenshots-dir> [tag]. Prints {errors, problems, info}: ship only when both lists are empty, after looking at the screenshots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* next */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or skip this check and review the demo by hand.'); process.exit(2); }
const path = require('path'); const fs = require('fs');
(async () => {
  const file = process.argv[2], outdir = process.argv[3] || 'iq-shots', tag = process.argv[4] || 'demo'; fs.mkdirSync(outdir, { recursive: true });
  const exe = process.env.CHROMIUM_PATH; const b = await pw.chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] }); const problems = [], errors = []; const info = {};
  for (const [vw, vh] of [[1600, 950], [1366, 768]]) {
    const page = await (await b.newContext({ viewport: { width: vw, height: vh } })).newPage(); const errs = [];
    page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await page.goto('file://' + path.resolve(file)); await page.waitForTimeout(700);
    const ev = (f, a) => page.evaluate(f, a); const W = ms => page.waitForTimeout(ms); const k = vw + 'x' + vh;
    // no What's new, readable switcher with the website
    const X = await ev(() => { const D = window.DEMO || {}, I = D.iqx || {}; return { inc: ((D.experiences || {}).include) || [], plug: !!I.plugin, est: !!(I.estate && I.estate.landscape), hist: ((I.estate || {}).hist || {}).platform || '', eng: !!(((I.estate || {}).onelake || {}).engines), tb: (((D.architecture || {}).toolboxes) || []).length }; });
    const nav = await ev(() => ({ rev: !!document.querySelector('#igrb, .igr-b'), xs: document.querySelectorAll('.apphead .xsw button .xs').length, web: !!document.querySelector('.apphead .xsw [data-xp="website"]'), help: /What is new/.test(document.body.innerHTML.replace(/<script[\s\S]*?<\/script>/g, '')) }));
    if (nav.rev) problems.push(k + ": a What's new button is still on screen"); if (X.inc.includes('website') && !nav.web) problems.push(k + ': the customer website is missing from the switcher'); if (X.inc.length > 1 && !nav.xs) problems.push(k + ': switcher has no short labels'); 
    // Microsoft IQ tab
    await ev(() => window.__demo.igGo('arch:platform')); await W(900);
    const pl = await ev(() => { const p = document.querySelector('#archb .ig-pl8'), t = Array.from(document.querySelectorAll('#archb .tb8')); return { plug: !!p, plugOpen: p && p.open, tb: t.length, tbOpen: t.filter(x => x.open).length, val: document.querySelectorAll('#archb .tb8vi').length }; });
    if (X.plug && (!pl.plug || pl.plugOpen)) problems.push(k + ': the business plugin lane is not collapsed'); if (X.tb && (pl.tb < 1 || pl.tbOpen)) problems.push(k + ': toolboxes are missing or open'); if (X.tb && pl.val !== 4) problems.push(k + ': why-a-toolbox should have 4 items, has ' + pl.val);
    const sk = await ev(() => { const t = document.querySelector('#archb .tb8'); if (!t) return -1; t.open = true; return t.querySelectorAll('.tb8s').length; }); if (X.tb && sk === 0) problems.push(k + ': no skills in the first toolbox');
    info[k + '-platform'] = pl;
    // Agents working together fits
    const hasBA = await ev(() => { window.__demo.igGo('arch:before'); return !!document.querySelector('#archb [data-wfm]'); }); await W(500);
    for (const m of (hasBA ? ['before', 'after'] : ['after'])) {
      await ev(() => window.__demo.igGo('arch:before')); await W(700);
      if (m === 'after' && hasBA) { await ev(() => document.querySelector('#archb [data-wfm="after"]').click()); await W(900); } else await W(300);
      const f = await ev(m => { const ab = document.querySelector('#archb'), el = m === 'before' ? document.querySelector('#archb .bf-w') : document.querySelector('#archb .wf8fit') || document.querySelector('#wfg'); const a = ab.getBoundingClientRect(), r = el.getBoundingClientRect(); const pb = document.querySelector('#archplay'); const pbt = pb && getComputedStyle(pb).display !== 'none' ? pb.getBoundingClientRect().top : a.bottom; return { bottom: Math.round(r.bottom), limit: Math.round(Math.min(a.bottom, pbt)), right: Math.round(r.right), aright: Math.round(a.right) }; }, m);
      if (f.bottom > f.limit + 2) problems.push(k + ': ' + m + ' view overflows the window by ' + (f.bottom - f.limit) + 'px'); if (f.right > f.aright + 2) problems.push(k + ': ' + m + ' view overflows to the right');
      await page.screenshot({ path: `${outdir}/iq-${tag}-${k}-wf-${m}.png` });
    }
    // Fabric IQ
    if (X.est) {
    await ev(() => window.__demo.igGo('arch:estate-before')); await W(1500);
    const fb = await ev(() => { const s = document.querySelector('#lsr [data-h8]'); return { sel: !!s, val: s && s.value, lh: (document.querySelector('#lsr .etl-lh') || {}).textContent || '', aws: /on AWS/.test(document.querySelector('#archb').innerText) }; });
    if (!fb.sel || fb.val !== X.hist || fb.lh.indexOf(X.hist) < 0) problems.push(k + ': the historical lakehouse should show ' + X.hist + ' with a platform choice'); if (fb.aws) problems.push(k + ': "on AWS" is still shown');
    const alt = X.hist === 'Snowflake' ? 'Databricks' : 'Snowflake'; await ev(a => { const s = document.querySelector('#lsr [data-h8]'); s.value = a; s.dispatchEvent(new Event('change', { bubbles: true })); }, alt); await W(900);
    const fb2 = await ev(() => ({ lh: (document.querySelector('#lsr .etl-lh') || {}).textContent || '', tok: /\{hist\}/.test(document.querySelector('#archb').innerHTML) }));
    if (fb2.lh.indexOf(alt) < 0) problems.push(k + ': changing the platform did not update the lakehouse'); if (fb2.tok) problems.push(k + ': a {hist} token leaked onto the screen');
    await ev(h => { const s = document.querySelector('#lsr [data-h8]'); s.value = h; s.dispatchEvent(new Event('change', { bubbles: true })); }, X.hist); await W(500);
    await ev(() => window.__demo.igGo('arch:estate')); await W(3600);
    const en = await ev(() => ({ n: document.querySelectorAll('#lsr .en8c').length, txt: (document.querySelector('#lsr .en8') || {}).textContent || '' }));
    if (X.eng && en.n < 2) problems.push(k + ': One copy, any engine should show the engines');
    await ev(() => { const e = document.querySelector('#lsr .en8'); if (e) e.scrollIntoView({ block: 'center' }); }); await W(300); await page.screenshot({ path: `${outdir}/iq-${tag}-${k}-engines.png` });
    }
    // impact levers (customer edition)
    const hasImp = await ev(() => !!window.__demo.openImpact);
    if (hasImp) {
      await ev(() => window.__demo.igGo('console:done')); await W(600); await ev(() => window.__demo.openImpact()); await W(700);
      const v0 = await ev(() => ({ n: document.querySelectorAll('#lv8 input[type=range]').length, ivn: document.querySelector('#ivn').textContent }));
      await ev(() => { const r = document.querySelector('#lv8-adoption'); r.value = r.max; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); }); await W(300);
      const v1 = await ev(() => document.querySelector('#ivn').textContent);
      await ev(() => document.querySelector('[data-lv8="reset"]').click()); await W(300);
      const v2 = await ev(() => document.querySelector('#ivn').textContent);
      if (v0.n < 7) problems.push(k + ': expected at least 7 levers, found ' + v0.n); if (v1 === v0.ivn) problems.push(k + ': moving a lever did not change the estimate'); if (v2 !== v0.ivn) problems.push(k + ': reset did not restore the estimate');
      info[k + '-impact'] = { levers: v0.n, before: v0.ivn, moved: v1, reset: v2 };
    }
    errs.forEach(e => errors.push(k + ': ' + e));
    await page.close();
  }
  const res = { tag, errors, problems, info }; fs.writeFileSync(`${outdir}/iq-${tag}.json`, JSON.stringify(res, null, 1)); console.log(JSON.stringify(res, null, 1));
  await Promise.race([b.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(errors.length || problems.length ? 1 : 0);
})();
};
CHECKS["team"] = function(){
// Check the team layer of a built demo: the orchestration pattern in the replay (group chat, Magentic task ledger, parts of a
// combined design), Inside each agent (one card per agent and a full detail panel for each), the hosting options on Agent
// details and the collapsed Foundry Agentic Loop section with prompts that name every agent.
// Usage: node checks.js team <demo.html> <screenshots-dir> [tag]
// Prints a JSON report {errors, problems, checks} before closing the browser (a stuck close never loses the report).
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* next */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path.'); process.exit(2); }
const path = require('path'); const fs = require('fs');

(async () => {
  const file = process.argv[2], outdir = process.argv[3] || 'team-shots', tag = process.argv[4] || 'team';
  if (!file || !fs.existsSync(file)) { console.error('usage: node checks.js team <demo.html> <screenshots-dir> [tag]'); process.exit(2); }
  fs.mkdirSync(outdir, { recursive: true });
  const exe = process.env.CHROMIUM_PATH;
  const browser = await pw.chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  const report = { errors: [], problems: [], checks: {} };
  const finish = async (code) => { console.log(JSON.stringify(report, null, 1)); await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]); process.exit(code); };
  try {
    const page = await (await browser.newContext({ viewport: { width: 1600, height: 950 } })).newPage();
    page.setDefaultTimeout(60000);
    page.on('pageerror', e => report.errors.push(e.message)); page.on('console', m => { if (m.type() === 'error') report.errors.push(m.text()); });
    await page.goto('file://' + path.resolve(file)); await page.waitForTimeout(1200);
    const ev = (f, a) => page.evaluate(f, a), W = ms => page.waitForTimeout(ms), shot = n => page.screenshot({ path: `${outdir}/${tag}-${n}.png` });
    const until = async (fn, ms, step = 150) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await ev(fn)) return true; await W(step); } return false; };
    const D = await ev(() => { const sc = window.DEMO.scenario, O = sc.orchestration || {}; return { rec: sc.recordId, n: sc.agents.length, pat: O.pattern, segs: (O.segments || []).map(s => s.pattern), plan: window.__demo.team ? window.__demo.team.plan() : null }; });
    report.checks.scenario = D;
    if (!D.plan) report.problems.push('the team layer is not loaded (window.__demo.team is missing)');

    // 1. the replay follows the pattern
    await ev(r => { window.__demo.openWorkspace(r); window.__demo.S.pace = 4; }, D.rec); await W(500);
    const ready = await ev(() => ({ pat: !!document.querySelector('#stream .patl'), btn: !!document.querySelector('#runbtn') }));
    if (!ready.pat) report.problems.push('workspace: the pattern line is missing on the ready panel');
    await ev(() => { window.__demo.runScenario(); });
    let sawChat = false, sawSpeaker = false, sawLedger = false, segs = 0, maxPar = 0; const t0 = Date.now();
    while (Date.now() - t0 < 150000) {
      const st = await ev(() => { const S = window.__demo.S, r = S.runs[window.DEMO.scenario.recordId] || {}, a = r.agentState || {};
        return { par: Object.keys(a).filter(k => a[k] === 'run').length, idx: r.stageIdx, running: r.running, chat: !!document.querySelector('#stream .gchat'), sp: !!document.querySelector('#stream .gchat .acard.speaking'), led: !!document.querySelector('#stream .ledger'), seg: document.querySelectorAll('#stream .segb').length }; });
      maxPar = Math.max(maxPar, st.par); sawChat = sawChat || st.chat; sawSpeaker = sawSpeaker || st.sp; sawLedger = sawLedger || st.led; segs = Math.max(segs, st.seg);
      if (st.chat && !report.checks.chatShot) { report.checks.chatShot = true; await shot('10-group-chat'); }
      if (st.led && !report.checks.ledgerShot) { report.checks.ledgerShot = true; await shot('10-ledger'); }
      if (st.idx === 3 && !st.running) break; await W(200);
    }
    const wantChat = (D.plan || []).some(w => w.chat && w.stage !== 'executes' && w.stage !== 'monitors'), wantLedger = D.pat === 'magentic' || D.segs.indexOf('magentic') >= 0;
    const wantPar = (D.plan || []).some(w => !w.chat && w.ids.length > 1);
    report.checks.replay = { maxPar, sawChat, sawSpeaker, sawLedger, segmentBanners: segs };
    if (wantPar && maxPar < 2) report.problems.push('replay: the plan runs agents in parallel but no two agents ran at once');
    if (wantChat && !sawChat) report.problems.push('replay: the plan has a group chat but no group chat appeared');
    if (wantChat && !sawSpeaker) report.problems.push('replay: the group chat never highlighted the agent who is speaking');
    if (wantLedger && !sawLedger) report.problems.push('replay: Magentic pattern but no task ledger appeared');
    if (D.segs.length > 1 && segs < 1) report.problems.push('replay: a combined design shows no part banners');
    await shot('11-at-decision');
    await ev(() => { window.__demo.decide('approve'); });
    if (!await until(() => { const r = window.__demo.S.runs[window.DEMO.scenario.recordId] || {}; return r.done; }, 120000, 200)) report.problems.push('replay: did not finish after approval');
    await shot('12-done');
    await ev(() => { window.__demo.S.pace = 1; window.__demo.closeWorkspace(); });

    // 2. Agents working together, with agents: the team design and Inside each agent
    await ev(() => { window.__demo.S.wfMode = 'after'; window.__demo.openArch('workflow'); }); await W(1300);
    const ia = await ev(() => ({ cards: document.querySelectorAll('#archb .igt .igt-c').length, team: !!document.querySelector('#archb .tmd'), patName: (document.querySelector('#archb .tmd-pn') || {}).textContent || '' }));
    report.checks.inside = ia;
    if (ia.cards !== D.n) report.problems.push(`Inside each agent: ${ia.cards} cards for ${D.n} agents`);
    if (!ia.team || !ia.patName) report.problems.push('Agents working together: the team design panel or its pattern is missing');
    await ev(() => { const s = document.querySelector('#archb .igt'); if (s) s.scrollIntoView(); }); await W(400); await shot('20-inside-agents');
    for (let i = 0; i < D.n; i++) {
      const m = await ev(i => { const c = document.querySelectorAll('#archb .igt .igt-c')[i]; if (!c) return null; c.click(); const M = document.querySelector('.igt-m'); if (!M) return null; const b = M.querySelector('.igt-mb');
        return { flow: M.querySelectorAll('.igt-fc').length, pre: M.querySelectorAll('.igt-sm pre').length, ins: M.querySelectorAll('.igt-fc.in li').length, outs: M.querySelectorAll('.igt-fc.out li').length, why: M.querySelectorAll('.igt-why > div').length, over: b.scrollWidth - b.clientWidth, leak: /\bundefined\b|\bNaN\b|\[object Object\]/.test(M.innerText) }; }, i);
      if (!m) { report.problems.push(`Inside the agent ${i + 1}: the detail panel did not open`); continue; }
      if (m.flow !== 3 || m.pre !== 2 || m.why !== 3) report.problems.push(`Inside the agent ${i + 1}: incomplete panel ${JSON.stringify(m)}`);
      if (!m.ins || !m.outs) report.problems.push(`Inside the agent ${i + 1}: inputs or outputs are empty (scenario.agents[].contract)`);
      if (m.over > 2) report.problems.push(`Inside the agent ${i + 1}: the panel scrolls sideways by ${m.over}px`);
      if (m.leak) report.problems.push(`Inside the agent ${i + 1}: undefined, NaN or [object Object] is visible`);
      if (i === 0) { await W(250); await shot('21-agent-detail'); }
      await page.keyboard.press('Escape'); await W(150);
      if (await ev(() => !!document.querySelector('.igt-m'))) { report.problems.push('Inside the agent: Escape did not close the panel'); await ev(() => document.querySelectorAll('.igt-m').forEach(x => x.remove())); }
    }
    const sb = await ev(() => { const n = document.querySelector('#wfg .wn.agent'); if (!n) return 'no agent node'; n.click(); const b = document.querySelector('#wfside [data-igt-open]'); if (!b) return 'no button'; b.click(); return document.querySelector('.igt-m') ? 'ok' : 'no panel'; });
    if (sb !== 'ok') report.problems.push('workflow: selecting an agent should offer Inside the agent (' + sb + ')');
    await page.keyboard.press('Escape'); await W(150);

    // 3. Agent details: where to run these agents (collapsed, holding the runtime choices and the hosting options) and the collapsed Agentic Loop
    await ev(() => window.__demo.openArch('harness')); await W(1200);
    const hz = await ev(() => { const R = document.querySelector('#archb .hw-run'), T = document.querySelector('#archb .igt-host table'), L = document.querySelector('#archb .igt-loop');
      return { run: !!R, runOpen: R ? R.open : null, inside: !!(R && R.querySelector('.rtx') && R.querySelector('.igt-host')), rows: T ? T.querySelectorAll('tbody tr').length : 0, cols: T ? T.querySelectorAll('thead .hcol').length : 0, foot: T ? Array.from(T.querySelectorAll('tfoot td')).map(t => t.textContent) : [], loop: !!L, open: L ? L.open : null, status: T ? /\b(GA|preview|coming soon)\b/i.test(T.innerText) : false }; });
    report.checks.hosting = hz;
    if (!hz.run || !hz.inside) report.problems.push('Agent details: "Where to run these agents" should hold the runtime choices and the hosting options');
    else if (hz.runOpen) report.problems.push('Agent details: "Where to run these agents" should start collapsed');
    if (hz.rows !== 7 || hz.cols !== 5) report.problems.push(`hosting options: expected 7 rows and 5 columns, found ${hz.rows} and ${hz.cols}`);
    if (hz.status) report.problems.push('hosting options: a release status word is on screen');
    if (!hz.loop) report.problems.push('Agent details: the Agentic Loop get-started section is missing');
    else if (hz.open) report.problems.push('Agent details: the Agentic Loop section should start collapsed');
    await ev(() => { const r = document.querySelector('#archb .hw-run'); if (r) r.open = true; const s = document.querySelector('#archb .igt-host'); if (s) s.scrollIntoView(); }); await W(400); await shot('30-hosting');
    const lp = await ev(() => { const L = document.querySelector('#archb .igt-loop'); if (!L) return null; L.open = true; L.querySelectorAll('.igt-pr').forEach(d => { d.open = true; });
      const names = window.DEMO.scenario.agents.map(a => a.name), pres = Array.from(L.querySelectorAll('pre')).map(p => p.textContent);
      return { modes: L.querySelectorAll('.igt-mode').length, prompts: pres.length, named: pres.map(t => names.filter(n => t.indexOf(n) >= 0).length), steps: L.querySelectorAll('.igt-steps li').length, links: L.querySelectorAll('.igt-links a').length, cli: /copilot plugin install foundry-agentic-loop@awesome-copilot/.test(L.innerText) }; });
    report.checks.loop = lp;
    if (!lp || lp.prompts !== 2 || lp.named.some(n => n < D.n)) report.problems.push('Agentic Loop: both prompts must name every agent ' + JSON.stringify(lp));
    if (lp && !lp.cli) report.problems.push('Agentic Loop: the plugin install command is missing');
    await ev(() => { const s = document.querySelector('#archb .igt-loop'); if (s) s.scrollIntoView(); }); await W(400); await shot('31-agentic-loop');

    // 4. a laptop screen: nothing scrolls sideways
    await page.setViewportSize({ width: 1366, height: 768 }); await W(500);
    await ev(() => { window.__demo.openArch('harness'); }); await W(900);
    const side = await ev(() => { const b = document.querySelector('#archb'); return b ? b.scrollWidth - b.clientWidth : 0; });
    if (side > 4) report.problems.push(`Agent details at 1366x768: the tab scrolls sideways by ${side}px`);
    await ev(() => { window.__demo.S.wfMode = 'after'; window.__demo.openArch('workflow'); }); await W(1000);
    const side2 = await ev(() => { const s = document.querySelector('#archb .igt'); return s ? s.scrollWidth - s.clientWidth : 0; });
    if (side2 > 4) report.problems.push(`Inside each agent at 1366x768: the section scrolls sideways by ${side2}px`);
  } catch (e) { report.errors.push('script: ' + e.message); }
  await finish(report.errors.length || report.problems.length ? 1 : 0);
})();
};
CHECKS["guide"] = function(){
// Headless check of a built Demo Guide. Usage: node checks.js guide <demo-guide.html> <screenshots-dir> [tag]
// Needs Playwright (or playwright-core) and a Chromium build. Set PLAYWRIGHT_CORE to the module path and CHROMIUM_PATH to the
// browser binary when they are not in the default places. Ship only when "errors" and "problems" are both empty, after looking at the screenshots.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* try the next one */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or skip this check and review the guide by hand.'); process.exit(2); }
const { chromium } = pw; const fs = require('fs'); const path = require('path');
(async () => {
  const file = process.argv[2]; const out = process.argv[3]; const tag = process.argv[4] || 'guide';
  const exe = process.env.CHROMIUM_PATH || undefined;
  const browser = await chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  const errors = []; const c = {};
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  await page.goto('file://' + path.resolve(file)); await page.waitForTimeout(500);
  const text = async (sel) => page.$eval(sel, e => e.textContent.trim()).catch(() => null);
  c.title = await page.title();
  c.sections = await page.$$eval('main > section', els => els.map(e => e.id));
  // the value calculator: three scenarios, an edit, a clear and a reset
  c.expected = await text('.res [data-out="annual"]');
  await page.click('.res [data-scn="stretch"]'); c.stretch = await text('.res [data-out="annual"]');
  await page.click('.res [data-scn="conservative"]'); c.conservative = await text('.res [data-out="annual"]');
  await page.click('.res [data-scn="expected"]');
  const vol = await page.$eval('#in-volumePerMonth', e => Number(e.value));
  await page.fill('#in-volumePerMonth', String(vol * 2)); c.doubled = await text('.res [data-out="annual"]'); c.coverFollows = await text('.glance [data-out="range"]');
  await page.fill('#in-volumePerMonth', ''); c.empty = await text('.res [data-out="annual"]');
  await page.click('#reset'); c.reset = await text('.res [data-out="annual"]');
  c.sensitivityRows = await page.$$eval('#tornado .tr', els => els.length);
  // the script: scenes, the short path and the copy buttons
  c.scenes = await page.$$eval('details.scene', els => els.length);
  await page.click('[data-path="short"]'); c.shortScenes = await page.$$eval('details.scene', els => els.filter(e => e.offsetParent !== null).length); await page.click('[data-path="full"]');
  c.copyButtons = await page.$$eval('[data-copy]', els => els.length);
  // Section 8: build and deploy these agents yourself, with the Agentic Loop prompts collapsed and naming every agent
  c.build = await page.evaluate(() => { const s = document.getElementById('build'); if (!s) return null;
    const pr = Array.from(s.querySelectorAll('details.loopp')); const txt = pr.map(d => (d.querySelector('pre') || {}).textContent || '').join('\n');
    const agents = Array.from(s.querySelectorAll('.built-agents tbody tr')).map(r => ((r.querySelector('td b') || {}).textContent || '').trim()).filter(Boolean);
    return { steps: s.querySelectorAll('ol.steps > li').length, prompts: pr.length, closed: pr.every(d => !d.open), copy: s.querySelectorAll('[data-copy^="loop-"]').length,
      plugin: /foundry-agentic-loop/.test(s.textContent), accelerator: /IQ Accelerator|industry pack/i.test(document.body.innerText), agents: agents.length, missing: agents.filter(n => txt.indexOf(n) < 0) }; });
  // layout
  c.sideScroll = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  c.overflow = await page.evaluate(() => { const bad = []; document.querySelectorAll('main .card, main .t td, main .say, main .glance > div, main .deltas div, main .tiles div').forEach(e => { if (e.scrollWidth > e.clientWidth + 3 && getComputedStyle(e).overflowX === 'visible') bad.push((e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 40)); }); return bad.slice(0, 12); });
  c.credit = await page.evaluate(() => { const f = document.querySelector('footer.credit'); if (!f) return null; const r = f.getBoundingClientRect(); return { text: f.textContent.trim(), last: Math.abs(r.bottom + scrollY - document.documentElement.scrollHeight) < 2 }; });
  c.externals = await page.evaluate(() => Array.from(document.querySelectorAll('script[src],link[href],img[src]')).filter(e => !/^data:/.test(e.getAttribute('src') || e.getAttribute('href') || '')).length);
  c.unresolved = await page.evaluate(() => (document.documentElement.outerHTML.match(/__[A-Z_]{3,}__/g) || []).slice(0, 5));
  c.links = await page.$$eval('main a[href^="http"]', els => els.length);
  // Architecture at a glance, the experiences, the agent blueprint, skilling and Learn links
  c.more = {};
  // rule 9: no release status anywhere in the customer guide (the browser's "synthetic preview voice" is not a status)
  c.more.status = await page.evaluate(() => { const t = document.body.innerText.replace(/synthetic preview voice/ig, ''); const m = t.match(/\b(in (public |private )?preview|early access|generally available|general availability|Frontier program)\b|\(preview\)/i); return m ? m[0] : ''; });
  c.more.archAgents = await page.$$eval('#arch2 .ag:not(.person)', els => els.length);
  if (await page.$('#hand-next')) { await page.click('#hand-next'); c.more.handLit = await page.$$eval('#arch2 .ag.lit', els => els.length); await page.click('#hand-all'); }
  c.more.xpCards = await page.$$eval('#script .xpc', els => els.length);
  c.more.xpChannels = await page.$$eval('#arch2 .chn', els => els.length);
  c.more.scorecard = await page.$$eval('main h3', els => els.some(e => /Pilot scorecard/i.test(e.textContent)));
  c.more.voiceIn = await page.$$eval('#arch2 .chn b', els => els.some(e => /Voice agent/.test(e.textContent)));
  c.more.voiceCard = await page.$$eval('#script .xpc p.xpv', els => els.some(e => /synthetic preview voice/i.test(e.textContent)));
  c.more.voiceScene = await page.$$eval('#script .sr.vsn', els => els.length >= 1 && els.every(e => /synthetic preview voice/i.test(e.textContent) && !!e.querySelector('a[href*="high-definition-voices"]')));
  c.more.bpSvg = await page.$$eval('#bp-dia svg', els => els.length);
  const n0 = await page.$$eval('#bp-agents .bpa', els => els.length);
  c.more.collapsed = await page.$$eval('#bp-agents .bpa', els => els.length > 0 && els.every(e => !e.classList.contains('open') && !e.querySelector('.bpab')));
  const top = async (sel, off) => page.evaluate(([sel, off]) => { const e = document.querySelector(sel); document.documentElement.style.scrollBehavior = 'auto'; if (e) window.scrollTo(0, e.getBoundingClientRect().top + scrollY - off); }, [sel, off]);
  await top('#bp', 70); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-bp-0-top.png` });
  await top('#bp-agents', 190); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-bp-1-collapsed.png` });
  await page.click('#bp-agents .bpa[data-i="0"] .bpah [data-edit="0"]'); await page.waitForTimeout(200);
  c.more.editOpens = (await page.$$eval('#bp-agents .bpa.open .bpab', els => els.length)) === 1;
  await page.fill('#bp-agents .bpa.open input[data-a="name"]', 'Renamed Test Agent'); await page.waitForTimeout(200);
  c.more.diagramFollows = await page.$eval('#bp-dia svg', s => s.textContent.indexOf('Renamed Test Agent') >= 0);
  c.more.rowFollows = (await page.$eval('#bp-agents .bpa[data-i="0"] .bpat b', e => e.textContent)) === 'Renamed Test Agent';
  await top('#bp-agents .bpa.open', 190); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-bp-2-editing.png` });
  await page.click('#bp-agents .bpa.open .bpx [data-edit="0"]'); await page.waitForTimeout(150);
  c.more.closes = (await page.$$eval('#bp-agents .bpa.open', els => els.length)) === 0;
  await page.click('#bp-add'); await page.waitForTimeout(200); c.more.added = (await page.$$eval('#bp-agents .bpa', els => els.length)) === n0 + 1 && (await page.$$eval('#bp-agents .bpa:last-child.open', els => els.length)) === 1;
  const recs0 = await page.$eval('#bp-recs', e => e.textContent);
  await page.click('#bp-head [data-ch="voice"]'); await page.waitForTimeout(150); const recs1 = await page.$eval('#bp-recs', e => e.textContent); c.more.recsFollow = recs0 !== recs1;
  await page.click('#bp-agents .bpa:last-child [data-rm]'); await page.waitForTimeout(150); c.more.removed = (await page.$$eval('#bp-agents .bpa', els => els.length)) === n0;
  // the toolbox: add Azure Databricks Genie and an agent-to-agent connection, then a toolbox of our own
  const t0 = await page.$$eval('#bp-tbx .tbc[data-t="0"] .tbtl li', els => els.length);
  await page.selectOption('#bp-tbx select[data-tbadd="0"]', 'genie'); await page.waitForTimeout(200);
  await page.selectOption('#bp-tbx select[data-tbadd="0"]', 'a2a'); await page.waitForTimeout(200);
  c.more.toolAdded = (await page.$$eval('#bp-tbx .tbc[data-t="0"] .tbtl li', els => els.length)) === t0 + 2;
  c.more.genieRec = await page.$eval('#bp-recs', e => /Databricks Genie/.test(e.textContent) && /agent-to-agent/i.test(e.textContent));
  c.more.diagramTools = await page.$eval('#bp-dia svg', s => /A2A/.test(s.textContent) && /MCP/.test(s.textContent));
  const tb0 = await page.$$eval('#bp-tbx .tbc', els => els.length); await page.click('#bp-addtb'); await page.waitForTimeout(150); c.more.tbAdded = (await page.$$eval('#bp-tbx .tbc', els => els.length)) === tb0 + 1;
  await top('.bptbx', 190); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-bp-3-toolboxes.png` }); await top('.bprecs', 190); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-bp-3b-recs.png` });
  c.more.markdown = await page.evaluate(() => { const m = window.__bp.md(); return { prompts: (m.match(/Starter prompt/g) || []).length, toolbox: /## Foundry Toolboxes/.test(m), recs: /## Architecture recommendations/.test(m), genie: /Azure Databricks Genie/.test(m) }; });
  await page.click('#bp-copy'); await page.waitForTimeout(300); c.more.copyStatus = await page.$eval('#bp-status', e => e.textContent);
  c.more.png = await page.evaluate(() => new Promise(res => { const s = document.querySelector('#bp-dia svg'); const img = new Image(); img.onload = () => { const cv = document.createElement('canvas'); cv.width = 600; cv.height = 400; cv.getContext('2d').drawImage(img, 0, 0, 600, 400); res(cv.toDataURL('image/png').length); }; img.onerror = () => res(0); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(s)); }));
  // Save blueprint: one standalone HTML file with the edits and the broader context
  const html = await page.evaluate(() => window.__bp.html());
  c.more.export = { size: html.length, noCredit: !/Built (by|with) the Microsoft/.test(html), json: /id="iq-blueprint"/.test(html), renamed: html.indexOf('Renamed Test Agent') >= 0, genie: html.indexOf('Azure Databricks Genie') >= 0, sections: (html.match(/<section id=/g) || []).length, value: /estimated annual value/.test(html), prompts: (html.match(/class="pr"/g) || []).length };
  try { const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 8000 }), page.click('#bp-html')]); c.more.download = dl.suggestedFilename(); } catch (e) { c.more.download = 'none: ' + e.message.slice(0, 80); }
  const p2 = await browser.newPage({ viewport: { width: 1360, height: 900 } }); const e2 = []; p2.on('pageerror', e => e2.push(e.message)); p2.on('console', m => { if (m.type() === 'error') e2.push(m.text()); });
  await p2.setContent(html); await p2.waitForTimeout(400); await p2.screenshot({ path: `${out}/${tag}-bp-4-saved-top.png` });
  await p2.locator('#agents').scrollIntoViewIfNeeded(); await p2.screenshot({ path: `${out}/${tag}-bp-5-saved-agents.png` });
  await p2.locator('#toolboxes').scrollIntoViewIfNeeded(); await p2.screenshot({ path: `${out}/${tag}-bp-6-saved-toolboxes.png` });
  c.more.savedPage = { errors: e2, sections: await p2.$$eval('main section', els => els.length), svg: await p2.$$eval('#architecture svg', els => els.length), overflow: await p2.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) };
  await p2.close();
  await page.evaluate(() => window.__bp.load('{"oops":1}', 'bad.json'));
  c.more.reload = await page.evaluate((h) => window.__bp.load(h, 'saved.html') && window.__bp.state().agents[0].name === 'Renamed Test Agent', html);
  await page.click('#bp-more'); await page.waitForTimeout(100); c.more.menu = await page.$eval('#bp-menu', e => e.classList.contains('on'));
  await page.click('#bp-reset'); await page.waitForTimeout(150); c.more.reset = await page.evaluate(() => window.__bp.state().agents[0].name !== 'Renamed Test Agent');
  c.more.glossaryLinks = await page.$$eval('#glossary .gll', els => els.length);
  c.more.learnInAfter = await page.$$eval('#after a[href^="https://learn.microsoft.com"]', els => els.length);
  c.more.iqSeries = await page.$$eval('#learn a[href="https://github.com/microsoft/iq-series"]', els => els.length);
  c.more.certRows = await page.$$eval('#learn table.t tbody tr', els => els.length);
  // the Microsoft Learn library (every resource, by topic, all selected) inside the learning plan
  c.more.library = await page.evaluate(() => { const x = document.querySelector('#learn .gk-lib'); if (!x) return null; const items = x.querySelectorAll('.gk-li input[data-u]'); const on = x.querySelectorAll('.gk-li input[data-u]:checked').length; const t = x.querySelector('.gk-catt'); if (t) t.click(); const g = x.querySelector('[data-gk-cat]'); if (g) g.click(); return { items: items.length, cats: x.querySelectorAll('.gk-cat').length, allOn: on === items.length, after: x.querySelectorAll('.gk-li input[data-u]:checked').length }; });
  // the learning plan: its action bar comes first; Export downloads one standalone HTML plan, Copy and Email carry the same plan
  const org = await page.$eval('.top b', e => e.textContent.trim()), escH = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  c.more.plan = await page.evaluate(() => { const s = document.getElementById('learn'); if (!s) return null; const bar = s.querySelector('.gk-plan'), lib = s.querySelector('.gk-lib'), first = [...s.children].filter(x => !x.matches('.sh, .lead'))[0];
    return { bar: !!bar, first: !!bar && first === bar, beforeLib: !!(bar && lib && (bar.compareDocumentPosition(lib) & Node.DOCUMENT_POSITION_FOLLOWING)), exp: !!s.querySelector('.gk-plan [data-gk-plan="export"]'), copy: !!s.querySelector('.gk-plan [data-gk-plan="copy"]'), mail: !!s.querySelector('.gk-plan [data-gk-mail="plan"]'), counts: ((s.querySelector('[data-gk-plann]') || {}).textContent || '').trim() }; });
  await top('#learn', 60); await page.waitForTimeout(150); await page.screenshot({ path: `${out}/${tag}-plan-1-section.png` });
  try { const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 8000 }), page.click('#learn [data-gk-plan="export"]')]); c.more.planDownload = dl.suggestedFilename(); } catch (e) { c.more.planDownload = 'none: ' + e.message.slice(0, 80); }
  const planHtml = await page.evaluate(() => ((window.__gk || {}).lastDownload || {}).html || '');
  c.more.planExport = { size: planHtml.length, kind: await page.evaluate(() => ((window.__gk || {}).lastDownload || {}).kind || ''), org: planHtml.indexOf(escH(org)) >= 0, topics: (planHtml.match(/<article class="topic"/g) || []).length,
    links: (planHtml.match(/href="https?:/g) || []).length, script: /<script/i.test(planHtml), roles: /<section id="roles"/.test(planHtml), certs: /<section id="certs"/.test(planHtml), title: (planHtml.match(/<title>([^<]*)<\/title>/) || [])[1] || '', placeholders: /\[Add /.test(planHtml) };
  const OVF = () => { const bad = []; document.querySelectorAll('body *').forEach(e => { const cs = getComputedStyle(e); if (!e.children.length && e.textContent.trim() && cs.display !== 'inline' && cs.overflowX === 'visible' && e.scrollWidth > e.clientWidth + 2) bad.push(e.tagName + '.' + e.className + ': ' + e.textContent.trim().slice(0, 40)); }); return { side: document.documentElement.scrollWidth - innerWidth, bad: bad.slice(0, 6) }; };
  const p3 = await browser.newPage({ viewport: { width: 1360, height: 900 } }); const e3 = []; p3.on('pageerror', e => e3.push(e.message)); p3.on('console', m => { if (m.type() === 'error') e3.push(m.text()); });
  await p3.setContent(planHtml || '<p>none</p>'); await p3.waitForTimeout(300); await p3.screenshot({ path: `${out}/${tag}-plan-3-export.png` }); const pd = await p3.evaluate(OVF);
  await p3.setViewportSize({ width: 390, height: 844 }); await p3.waitForTimeout(250); await p3.screenshot({ path: `${out}/${tag}-plan-4-export-phone.png` }); const pp = await p3.evaluate(OVF);
  await p3.emulateMedia({ media: 'print' }); await p3.setViewportSize({ width: 820, height: 1100 }); await p3.waitForTimeout(200); await p3.screenshot({ path: `${out}/${tag}-plan-5-export-print.png` });
  c.more.planPage = { errors: e3, desktop: pd, phone: pp }; await p3.close();
  await page.click('#learn [data-gk-plan="copy"]'); await page.waitForTimeout(300);
  c.more.planCopy = await page.evaluate(() => { const x = window.__gk.lastCopy || {}, t = x.text || '', names = window.__gk.mail.state().learn.names; return { kind: x.kind, len: t.length, urls: (t.match(/https?:\/\//g) || []).length, topics: names.filter(n => t.indexOf(n + ' (') >= 0).length, of: names.length, html: /<a href="https/.test(x.html || '') }; });
  await page.click('#learn [data-gk-mail="plan"]'); await page.waitForTimeout(500);
  c.more.planMail = await page.evaluate(() => { const d = document.querySelector('#gkmd'), st = window.__gk.mail.state(); return { open: st.open, order: st.order.join(), f: st.f, more: st.more, all: d.querySelectorAll('input[data-sec]').length, on: d.querySelectorAll('input[data-sec]:checked').length }; });
  await page.screenshot({ path: `${out}/${tag}-plan-2-composer.png` });
  await page.evaluate(() => document.querySelector('#gkmd [data-gkm="mail"]').click()); await page.waitForTimeout(300);
  c.more.planMail.mail = await page.evaluate(() => { const m = window.__gk.lastMail || {}, cp = window.__gk.lastCopy || {}; return { len: m.length || 0, links: m.links || 0, copied: !!m.copied, items: (m.items || []).join(), clip: !!(cp.text && cp.text.length === m.full), body: /clipboard/i.test(decodeURIComponent((m.href || '').split('&body=')[1] || '')) }; });
  await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  // Email in the header: the learning plan first and selected; every other section offered under a collapsed More, unselected
  await page.click('.top [data-gk-mail]'); await page.waitForTimeout(500);
  c.more.email = await page.evaluate(() => { const d = document.querySelector('#gkmd'); if (!d) return null; const st = window.__gk.mail.state(), b = document.querySelector('.top [data-gk-mail]'); return { open: st.open, order: st.order.join(), plan: !!st.f.learn, all: d.querySelectorAll('input[data-sec]').length, on: d.querySelectorAll('input[data-sec]:checked').length, moreOpen: st.more.open, tip: (b.getAttribute('title') || '') + ' | ' + (b.getAttribute('aria-label') || '') }; });
  await page.screenshot({ path: `${out}/${tag}-email.png` }); await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  // the navigation and the section numbers: one sequence, the same in the nav and the headers, and every "Section N" in the text exists
  c.nav = await page.evaluate(() => { const items = [...document.querySelectorAll('nav.toc a[href^="#"]')].map(a => { const id = a.getAttribute('href').slice(1), s = document.getElementById(id); let grp = ''; for (let e = a.closest('ol'); e; e = e.previousElementSibling) { if (e.matches('p.eye')) { grp = e.textContent.trim(); break; } }
      return { id, n: ((a.querySelector('span') || {}).textContent || '').trim(), t: a.textContent.trim(), grp, head: s && s.querySelector('.sh .num') ? s.querySelector('.sh .num').textContent.trim() : null }; });
    return { items, cites: [...new Set((document.querySelector('main').innerText.match(/\bSection (\d+)\b/g) || []).map(x => x.split(' ')[1]))] }; });
  c.placeholders = await page.evaluate(() => { const b = document.body.cloneNode(true); b.querySelectorAll('script,style').forEach(x => x.remove()); return (b.textContent.match(/\[Add [^\]]*\]/g) || []).slice(0, 5); });
  // screenshots: each section (the cover is the first) and the whole page
  await page.waitForTimeout(700); await page.evaluate(() => { document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, 0); }); await page.waitForTimeout(200);
  for (let i = 0; i < c.sections.length; i++) { await page.evaluate(id => { const e = document.getElementById(id); if (e) window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 60); }, c.sections[i]); await page.waitForTimeout(200); await page.screenshot({ path: `${out}/${tag}-${i + 1}-${c.sections[i]}.png` }); }
  await page.screenshot({ path: `${out}/${tag}-full.png`, fullPage: true });
  // one list of everything that must be fixed before shipping
  const problems = []; const add = (bad, msg) => { if (bad) problems.push(msg); };
  add(!!c.more.status, 'the guide shows a release status ("' + c.more.status + '"); the customer edition shows none (rule 9)');
  add(!c.credit || !c.credit.last, 'the footer note is missing or is not the last visible element');
  add(!!c.credit && /Built by/i.test(c.credit.text), 'the footer still carries a Built by credit line');
  add(c.sideScroll > 2, 'the page scrolls sideways');
  add(c.overflow.length > 0, 'text overflows its box: ' + c.overflow.join(' | '));
  add(c.externals > 0, 'the file loads something from outside itself');
  add(c.unresolved.length > 0, 'a placeholder was left unfilled: ' + c.unresolved.join(', '));
  add(!c.expected || c.conservative === c.stretch, 'the value calculator does not change between scenarios');
  add(c.doubled === c.expected, 'the value calculator does not follow an edited input');
  add(c.reset !== c.expected, 'the reset button does not restore the value');
  add(!(c.scenes >= 6), 'the script has fewer than six scenes');
  add(!(c.shortScenes > 0 && c.shortScenes <= c.scenes), 'the short path of the script shows no scenes');
  add(c.sections.length < 8, 'a section of the guide is missing');
  add(c.sections.indexOf('prepare') >= 0 || c.sections.indexOf('brief-a') >= 0, 'Prepare for the session or the separate prototype brief is still in the guide');
  add(['architecture', 'after', 'learn'].some(id => c.sections.indexOf(id) < 0), 'the architecture, blueprint or learning plan section is missing');
  add(c.sections.indexOf('skilling') >= 0, 'the old Skilling and certifications section is still in the guide; the learning plan replaces it');
  const B = c.build;
  add(!B, 'Section 8, Build and deploy these agents yourself, is missing');
  if (B) {
    add(B.steps < 6 || !B.plugin, 'Section 8: the Agentic Loop steps or the plugin link are missing');
    add(B.prompts < 2 || !B.closed || B.copy < 2, 'Section 8: the Rapid and spec-driven prompts must both be collapsed, each with a Copy button');
    add(B.missing.length > 0, 'Section 8: the prompts do not name ' + B.missing.join(', '));
    add(B.accelerator, 'the customer guide mentions the IQ Accelerator or an industry pack');
  }
  add(c.more.archAgents !== n0, 'the architecture diagram does not match the scenario agent count');
  add(c.more.handLit === 0, 'Play the handoffs does not light up the agents');
  add(!(c.more.xpCards >= 1) || c.more.xpCards !== c.more.xpChannels, 'the experiences block does not match the experiences in the demo');
  add(c.more.scorecard, 'the pilot scorecard is still in the guide');
  add(c.more.voiceIn && !(c.more.voiceCard && c.more.voiceScene), 'the guide does not say the voice call plays a synthetic preview voice (the experiences card and the About the voice note on the voice scene)');
  add(!c.more.bpSvg || !c.more.diagramFollows, 'the blueprint diagram is missing or does not follow an edit');
  add(!c.more.collapsed, 'the blueprint agents do not start collapsed');
  add(!c.more.editOpens || !c.more.rowFollows || !c.more.closes, 'Edit does not open an agent, the row does not follow the edit, or Done does not close it');
  add(!c.more.added || !c.more.removed, 'adding or removing an agent in the blueprint does not work');
  add(!c.more.recsFollow, 'the architecture recommendations do not update when a channel changes');
  add(!c.more.toolAdded || !c.more.genieRec || !c.more.diagramTools, 'adding Azure Databricks Genie or an A2A connection to a toolbox does not work, or the recommendations and diagram do not follow');
  add(!c.more.tbAdded, 'adding a toolbox does not work');
  add(!(c.more.markdown.prompts === n0 && c.more.markdown.toolbox && c.more.markdown.recs && c.more.markdown.genie), 'the copied blueprint lacks starter prompts, toolboxes, recommendations or the added tools');
  add(!/copied|Copy is blocked/i.test(c.more.copyStatus || ''), 'Copy blueprint gave no feedback');
  add(!(c.more.png > 1000), 'the blueprint image cannot be drawn');
  const X = c.more.export || {};
  add(!(X.size > 20000 && X.noCredit && X.json && X.renamed && X.genie && X.sections >= 8 && X.value && X.prompts === n0), 'the saved blueprint lacks the edits, the context or the prompts, or still carries a credit line: ' + JSON.stringify(X));
  add(!/-agent-blueprint\.html$/.test(c.more.download || ''), 'Save blueprint did not download an HTML file: ' + c.more.download);
  add((c.more.savedPage.errors || []).length || !(c.more.savedPage.sections >= 8) || !c.more.savedPage.svg || c.more.savedPage.overflow > 2, 'the saved blueprint does not open cleanly: ' + JSON.stringify(c.more.savedPage));
  add(!c.more.reload || !c.more.menu || !c.more.reset, 'opening a saved blueprint, the More menu or the reset does not work');
  add(!(c.more.glossaryLinks >= 10), 'the glossary has fewer than ten Microsoft Learn links');
  add(!(c.more.learnInAfter >= 15), 'After the demo has fewer than fifteen Microsoft Learn links');
  add(!c.more.iqSeries || !(c.more.certRows >= 6), 'the learning plan lacks the IQ Series or the certifications');
  const LB = c.more.library;
  add(!LB || LB.items < 100 || LB.cats < 6, 'the Microsoft Learn library should hold every resource by topic: ' + JSON.stringify(LB));
  add(!!LB && (!LB.allOn || LB.after >= LB.items), 'the Microsoft Learn library should start with everything selected, and clearing a topic should change it');
  const PL = c.more.plan || {};
  add(!PL.bar || !PL.first || !PL.beforeLib || !PL.exp || !PL.copy || !PL.mail, 'the learning plan should open with its action bar (Export the learning plan, Copy, Email), before the library: ' + JSON.stringify(PL));
  add(!/\.html$/.test(c.more.planDownload || ''), 'Export the learning plan did not download an HTML file: ' + c.more.planDownload);
  const PX = c.more.planExport || {};
  add(!(PX.kind === 'plan' && PX.org && PX.topics >= 3 && PX.links >= 50 && !PX.script && PX.roles && PX.certs && PX.title.indexOf('Learning plan · ') === 0 && !PX.placeholders), 'the exported learning plan lacks the organization, three topics, the links, the roles or the certifications, or carries a script or a placeholder: ' + JSON.stringify(PX));
  const PP = c.more.planPage || {};
  add((PP.errors || []).length > 0 || !PP.desktop || PP.desktop.side > 2 || PP.phone.side > 2 || PP.desktop.bad.length > 0 || PP.phone.bad.length > 0, 'the exported learning plan does not open cleanly at 1360 and 390 px: ' + JSON.stringify(PP));
  const PC = c.more.planCopy || {};
  add(PC.kind !== 'plan' || PC.urls < 50 || PC.topics < Math.min(3, PC.of) || !PC.html, 'Copy did not copy the learning plan with its topics and links: ' + JSON.stringify(PC));
  const PM = c.more.planMail || {};
  add(!PM.open || PM.order !== 'learn' || !(PM.f || {}).learn || PM.on !== 0 || PM.all < 8 || (PM.more || {}).open, 'Email on the learning plan should open the composer with the plan selected and every other section unselected under a collapsed More: ' + JSON.stringify(PM));
  const PMM = PM.mail || {};
  add(!PMM.links || !PMM.len || PMM.len > 2000 || !PMM.copied || !PMM.clip || !PMM.body || PMM.items !== 'learn', 'Email of the learning plan: the full plan should be copied and the mailto kept short: ' + JSON.stringify(PMM));
  const EM = c.more.email;
  add(!EM || !EM.open || EM.order !== 'learn' || !EM.plan || EM.on !== 0 || EM.all < 8 || EM.moreOpen, 'Email in the header should open with the learning plan selected first and every other section unselected: ' + JSON.stringify(EM));
  add(!!EM && !/learning plan/i.test(EM.tip), 'Email in the header: the tooltip should name the learning plan: ' + (EM && EM.tip));
  const NV = c.nav || { items: [], cites: [] }, numbered = NV.items.filter(x => /^\d+$/.test(x.n));
  add(!NV.items.some(x => x.id === 'learn' && /Learning plan/.test(x.t) && x.grp === 'Follow through'), 'the navigation should list Learning plan in the Follow through group');
  add(NV.items.some(x => x.id !== 'cover' && x.head !== x.n), 'the navigation numbers do not match the section headers: ' + JSON.stringify(NV.items.filter(x => x.id !== 'cover' && x.head !== x.n)));
  add(numbered.some((x, i) => +x.n !== i + 1), 'the section numbers are not one sequence from 1: ' + numbered.map(x => x.n).join(','));
  add(NV.cites.some(n => !numbered.some(x => x.n === n)), 'the text cites a section number that does not exist: ' + NV.cites.join(','));
  add(c.placeholders.length > 0, 'the guide still shows placeholders: ' + c.placeholders.join(', '));
  // phone width: the guide must not scroll sideways
  await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(600);
  c.phone = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  add(c.phone > 2, 'phone width (390 px): the guide scrolls sideways by ' + c.phone + ' px; a section is too wide to stack');
  // the learning plan section: no text overflows at desktop, laptop and phone widths
  const planOvf = () => page.evaluate(() => { const bad = []; document.querySelectorAll('#learn *').forEach(e => { const cs = getComputedStyle(e); if (!e.children.length && e.textContent.trim() && cs.display !== 'inline' && cs.overflowX === 'visible' && e.offsetParent && e.scrollWidth > e.clientWidth + 2) bad.push((e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 40)); });
    const R = [...document.querySelectorAll('#learn .gk-plana button')].map(e => e.getBoundingClientRect()); for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j]; if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) bad.push('the plan buttons overlap'); }
    return [...new Set(bad)].slice(0, 6); });
  await top('#learn', 60); await page.waitForTimeout(200); await page.screenshot({ path: `${out}/${tag}-plan-6-phone.png` });
  c.planLayout = {};
  for (const w of [390, 1280, 1440]) { await page.setViewportSize({ width: w, height: w > 500 ? 900 : 844 }); await page.waitForTimeout(300); c.planLayout[w] = await planOvf(); add(c.planLayout[w].length > 0, 'the learning plan at ' + w + ' px: ' + c.planLayout[w].join(' | ')); }
  // the starter skills, only when guide.json carries them: a card per skill, each SKILL.md as the use-case discovery's template writes it, the edit form,
  // Copy, Download, Copy all (JSON), Reset, the edits kept on the device, layout and print. A context of its own keeps the checks above as they are.
  if (await page.$('#sks-data')) {
    const K = c.skills = {}, ctx = await browser.newContext({ viewport: { width: 1360, height: 900 }, acceptDownloads: true }), se = [];
    await ctx.addInitScript(() => { window.__clip = []; try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: t => { window.__clip.push(String(t)); return Promise.resolve(); } } }); } catch (e) { /* the page falls back to execCommand */ } });
    const sp = await ctx.newPage(); sp.on('pageerror', e => se.push(e.message)); sp.on('console', m => { if (m.type() === 'error') se.push(m.text()); });
    // the template of the use-case discovery (discovery.py skill_md), run in the page on the page's own data
    const skillMdRef = r => { const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), U = r.uses || {};
      const IQ = { work: 'Work IQ', fabric: 'Fabric IQ', foundry: 'Foundry IQ', web: 'Web IQ', connector: 'connectors', plugin: 'the business plugin' }, W = { 'copilot-chat': 'Microsoft 365 Copilot Chat', cowork: 'Copilot Cowork', plugin: 'the business plugin' };
      const uses = [...((U.iq || []).length ? ['Context: ' + U.iq.map(x => own(IQ, x) ? IQ[x] : x).join(', ')] : []), ...(U.data || []).map(x => 'Power BI semantic model: ' + x), ...(U.knowledge || []).map(x => 'SharePoint: ' + x), ...((U.systems || []).length ? ['Systems: ' + U.systems.join(', ')] : [])];
      return ['---', 'name: ' + r.name, 'description: ' + JSON.stringify(r.description), '---', '', '# ' + r.title, '', r.description, '',
        ...((r.when || []).length ? ['## When to use it', '', ...r.when.map(w => '- ' + w), ''] : []), ...((r.steps || []).length ? ['## Steps', '', ...r.steps.map((s, i) => (i + 1) + '. ' + s), ''] : []),
        ...(uses.length ? ['## What it uses', '', ...uses.map(x => '- ' + x), ''] : []), '## What it gives you', '', r.output, '', '## Guardrails', '',
        ...((r.guardrails || []).length ? r.guardrails : ['You review every draft before anything is sent or changed.']).map(g => '- ' + g), '',
        '---', '', 'Starter skill from Microsoft IQ use-case discovery' + (r.useCase ? ' (' + r.useCase + ')' : '') + '. Start it in ' + (own(W, r.where) ? W[r.where] : W['copilot-chat']) + '. Review and edit it before you use it.', ''].join('\n'); };
    const card = i => `#sks .sk-card[data-i="${i}"]`, clip = () => sp.evaluate(() => window.__clip[window.__clip.length - 1] || ''), mdOf = i => sp.evaluate(k => window.__sk.md(k), i);
    const focusIn = sel => sp.evaluate(s => { const e = document.querySelector(s); return !!e && (e === document.activeElement || e.contains(document.activeElement)); }, sel);
    const diff = (a, b) => { const A = String(a).split('\n'), B = String(b).split('\n'); for (let i = 0; i < Math.max(A.length, B.length); i++) if (A[i] !== B[i]) return `line ${i + 1}: ${JSON.stringify((A[i] || '').slice(0, 60))} vs ${JSON.stringify((B[i] || '').slice(0, 60))}`; return ''; };
    const at = (sel, off) => sp.evaluate(([s, o]) => { document.documentElement.style.scrollBehavior = 'auto'; const e = document.querySelector(s); if (e) window.scrollTo(0, e.getBoundingClientRect().top + scrollY - o); }, [sel, off]);
    const ovf = () => sp.evaluate(() => { const bad = []; document.querySelectorAll('#sks-block *').forEach(e => { const cs = getComputedStyle(e); if (e.offsetParent && cs.display !== 'inline' && cs.overflowX === 'visible' && !/^(INPUT|TEXTAREA)$/.test(e.tagName) && e.scrollWidth > e.clientWidth + 2) bad.push(e.tagName + '.' + e.className + ': ' + e.textContent.trim().slice(0, 30)); });
      return { side: document.documentElement.scrollWidth - innerWidth, wide: document.getElementById('sks-block').getBoundingClientRect().right > innerWidth + 1, bad: bad.slice(0, 6) }; });
    const open = async i => { await sp.click(card(i) + ' [data-sk="edit"]'); await sp.waitForSelector(card(i) + ' form', { timeout: 5000 }).catch(() => {}); };
    await sp.goto('file://' + path.resolve(file)); await sp.waitForSelector('#sks .sk-card', { timeout: 15000 }).catch(() => {});
    const S = await sp.evaluate(() => JSON.parse(document.getElementById('sks-data').textContent).skills), L = S.length - 1, j = S.length > 1 ? 1 : 0;
    K.cards = { data: S.length, shown: await sp.$$eval('#sks .sk-card', els => els.length) };
    // every unedited skill: Copy SKILL.md gives the template's text
    K.md = []; for (let i = 0; i < S.length; i++) { const want = await sp.evaluate(skillMdRef, S[i]); await sp.click(card(i) + ' [data-sk="copy"]'); await sp.waitForTimeout(120); const got = await clip(); K.md.push({ name: S[i].name, same: got === want, diff: got === want ? '' : diff(got, want) }); }
    // the edit flow: Edit opens the form with the focus in it, the counter follows the description, Save closes it and returns the focus to Edit,
    // and Copy SKILL.md carries the new description in the body and in the JSON-quoted frontmatter line
    const desc = 'Edited by the check: drafts a "quick" follow-up for each overdue item, with what is missing.', E = K.edit = {};
    await open(0); E.opens = !!(await sp.$(card(0) + ' form')); E.focusIn = await focusIn(card(0) + ' form');
    E.labelled = await sp.$$eval(card(0) + ' form input, ' + card(0) + ' form textarea', els => els.length >= 7 && els.every(e => e.labels && e.labels.length && e.labels[0].textContent.trim()));
    await sp.fill('#skf0-description', desc); E.counter = await sp.$eval('#skf0-description-c', e => e.textContent.trim());
    await at(card(0), 70); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-3-edit.png` });
    await sp.click(card(0) + ' [data-sk="save"]'); await sp.waitForTimeout(250);
    E.closes = !(await sp.$(card(0) + ' form')); E.focusBack = await focusIn(card(0) + ' [data-sk="edit"]');
    E.shown = await sp.$eval(card(0), (e, d) => e.classList.contains('edited') && !!e.querySelector('[data-sk="reset"]') && e.querySelector('.sk-desc').textContent === d, desc);
    const want0 = await sp.evaluate(skillMdRef, Object.assign({}, S[0], { description: desc }));
    await sp.click(card(0) + ' [data-sk="copy"]'); await sp.waitForTimeout(150); const md0 = await clip();
    E.copy = { body: md0.indexOf('\n\n' + desc + '\n\n') > 0, frontmatter: md0.indexOf('\ndescription: ' + JSON.stringify(desc) + '\n') > 0, same: md0 === want0 };
    // an invalid name and a description over 1,000 characters turn Save off with a message; Cancel and Escape discard and return the focus to Edit
    const V = K.invalid = {}, before = await mdOf(j), saveState = () => sp.evaluate(s => { const f = document.querySelector(s + ' form'), b = f && f.querySelector('[data-sk="save"]'), m = f && f.querySelector('.sk-msg'); return { off: !!b && b.disabled, msg: m ? m.textContent.trim() : '', shown: !!m && !!m.offsetParent }; }, card(j));
    await open(j); await sp.fill(`#skf${j}-name`, 'Bad Name'); V.name = await saveState(); V.nameErr = await sp.$eval(`#skf${j}-name-e`, e => e.textContent.trim());
    await sp.fill(`#skf${j}-name`, S[j].name); V.fixed = await saveState();
    await sp.fill(`#skf${j}-description`, 'x'.repeat(1100)); V.long = await saveState(); V.counter = await sp.$eval(`#skf${j}-description-c`, e => e.textContent.trim());
    await at(card(j), 70); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-4-invalid.png` });
    await sp.click(card(j) + ' [data-sk="cancel"]'); await sp.waitForTimeout(250);
    V.cancel = { closed: !(await sp.$(card(j) + ' form')), focusBack: await focusIn(card(j) + ' [data-sk="edit"]'), discarded: (await mdOf(j)) === before };
    await sp.focus(card(j) + ' [data-sk="edit"]'); await sp.keyboard.press('Enter'); await sp.waitForTimeout(250); V.keyOpens = await focusIn(card(j) + ' form');
    await sp.keyboard.type('x'); await sp.keyboard.press('Escape'); await sp.waitForTimeout(250);
    V.escape = !(await sp.$(card(j) + ' form')) && (await focusIn(card(j) + ' [data-sk="edit"]')) && (await mdOf(j)) === before;
    // Download SKILL.md: a file named SKILL.md with the generated text, the edit included
    try { const [dl] = await Promise.all([sp.waitForEvent('download', { timeout: 10000 }), sp.click(card(0) + ' [data-sk="download"]')]); const t = fs.readFileSync(await dl.path(), 'utf8'); K.download = { name: dl.suggestedFilename(), same: t === want0, diff: t === want0 ? '' : diff(t, want0) }; } catch (e) { K.download = { name: 'none: ' + e.message.slice(0, 80) }; }
    // Copy all (JSON): the skills in guide.json's shape, with the edit
    await sp.click('#sks-copyall'); await sp.waitForTimeout(150);
    try { const J = JSON.parse(await clip()), X = J.skills || []; K.json = { kind: J.kind, version: J.version, n: X.length, edit: (X[0] || {}).description === desc, shape: X.length === S.length && X.every((x, i) => Object.keys(S[i]).every(k => k in x)), rest: X.slice(1).every((x, i) => JSON.stringify(x) === JSON.stringify(S[i + 1])) }; } catch (e) { K.json = { error: e.message.slice(0, 80) }; }
    // the edits stay on this device: a reload keeps them, Reset restores the skill, Reset all edits clears every edit, after a reload too
    await sp.reload(); await sp.waitForSelector('#sks .sk-card', { timeout: 15000 }).catch(() => {}); await sp.waitForTimeout(300);
    K.reload = await sp.evaluate(([d, w]) => { const a = document.querySelector('#sks .sk-card[data-i="0"]'); return { desc: !!a && a.querySelector('.sk-desc').textContent === d, edited: !!a && a.classList.contains('edited'), md: window.__sk.md(0) === w, resetAll: !document.getElementById('sks-resetall').hidden }; }, [desc, want0]);
    await sp.click(card(0) + ' [data-sk="reset"]'); await sp.waitForTimeout(250);
    K.reset = await sp.evaluate(([w, d]) => { const a = document.querySelector('#sks .sk-card[data-i="0"]'); return { md: window.__sk.md(0) === w, desc: a.querySelector('.sk-desc').textContent === d, gone: !a.querySelector('[data-sk="reset"]'), focus: document.activeElement === a.querySelector('[data-sk="edit"]') }; }, [await sp.evaluate(skillMdRef, S[0]), S[0].description]);
    await open(L); await sp.fill(`#skf${L}-title`, 'A title edited by the check'); await sp.click(card(L) + ' [data-sk="save"]'); await sp.waitForTimeout(250);
    K.resetAll = { before: await sp.evaluate(() => !document.getElementById('sks-resetall').hidden && Object.keys(window.__sk.edits()).length) };
    await sp.click('#sks-resetall'); await sp.waitForTimeout(250); K.resetAll.after = await sp.evaluate(() => ({ edits: Object.keys(window.__sk.edits()).length, hidden: document.getElementById('sks-resetall').hidden }));
    await sp.reload(); await sp.waitForSelector('#sks .sk-card', { timeout: 15000 }).catch(() => {}); await sp.waitForTimeout(300);
    K.resetAll.reload = await sp.evaluate(S => ({ edits: Object.keys(window.__sk.edits()).length, same: window.__sk.state().every((x, i) => JSON.stringify(x) === JSON.stringify(S[i])) }), S);
    // layout: the block, a skill with its details open and one in edit mode, at 1360 px and at phone width; print shows the skills' text and no controls
    await at('#sks-block', 140); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-1-block.png` });
    await sp.click(card(0) + ' [data-sk="toggle"]'); await sp.waitForTimeout(250);
    K.details = await sp.$eval(card(0), e => e.classList.contains('open') && !!e.querySelector('.sk-body').offsetParent && e.querySelector('[data-sk="toggle"]').getAttribute('aria-expanded') === 'true');
    await at(card(0), 70); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-2-details.png` });
    await open(L); K.layout = { desktop: await ovf() };
    await sp.setViewportSize({ width: 390, height: 844 }); await sp.waitForTimeout(400); K.layout.phone = await ovf();
    await at('#sks-block', 120); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-5-phone.png` });
    await at(card(L), 60); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-6-phone-edit.png` });
    await sp.setViewportSize({ width: 820, height: 1100 }); await sp.emulateMedia({ media: 'print' }); await sp.waitForTimeout(300);
    K.print = await sp.evaluate(() => { const b = document.getElementById('sks-block'), vis = e => !!e.offsetParent; return { cards: b.querySelectorAll('.sk-card').length, text: [...b.querySelectorAll('.sk-body')].filter(vis).length, controls: [...b.querySelectorAll('button, input, textarea')].filter(vis).length }; });
    await at('#sks-block', 10); await sp.waitForTimeout(150); await sp.screenshot({ path: `${out}/${tag}-skills-7-print.png` });
    await ctx.close().catch(() => {});
    // with storage blocked, a saved edit still applies for the visit, and the page says so
    const ctx2 = await browser.newContext({ viewport: { width: 1360, height: 900 } }), be = [];
    await ctx2.addInitScript(() => { try { Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new Error('storage is blocked'); } }); } catch (e) { /* not blocked here */ } });
    const bp2 = await ctx2.newPage(); bp2.on('pageerror', e => be.push(e.message));
    await bp2.goto('file://' + path.resolve(file)); await bp2.waitForSelector('#sks .sk-card', { timeout: 15000 }).catch(() => {});
    await bp2.click(card(0) + ' [data-sk="edit"]'); await bp2.waitForSelector(card(0) + ' form', { timeout: 5000 }).catch(() => {}); await bp2.fill('#skf0-title', 'Kept for this visit'); await bp2.click(card(0) + ' [data-sk="save"]'); await bp2.waitForTimeout(300);
    K.blocked = { errors: be, kept: await bp2.evaluate(() => window.__sk.state()[0].title === 'Kept for this visit' && document.querySelector('#sks .sk-card[data-i="0"] h4').textContent.indexOf('Kept for this visit') === 0), said: await bp2.$eval('#sks-status', e => e.textContent.trim()) };
    await ctx2.close().catch(() => {});
    se.forEach(m => errors.push('starter skills: ' + m));
    const sk = (bad, msg) => add(bad, 'starter skills: ' + msg);
    sk(K.cards.shown !== K.cards.data, `${K.cards.shown} cards for ${K.cards.data} skills in the page data`);
    sk(K.md.some(x => !x.same), 'Copy SKILL.md of an unedited skill differs from the discovery template: ' + K.md.filter(x => !x.same).map(x => x.name + ' (' + x.diff + ')').join('; '));
    sk(!E.opens || !E.focusIn || E.counter !== `${desc.length} / 1,000` || !E.closes || !E.focusBack || !E.shown || !E.copy.body || !E.copy.frontmatter || !E.copy.same, 'the edit flow fails (Edit opens the form with the focus in it, the counter follows, Save closes it and returns the focus to Edit, Copy SKILL.md carries the new description): ' + JSON.stringify(E));
    sk(!E.labelled, 'a field of the edit form has no label');
    sk(!V.name.off || !V.name.msg || !V.name.shown || !V.nameErr || V.fixed.off || !V.long.off || !V.long.msg || V.counter !== '1,100 / 1,000', 'an invalid name or a description over 1,000 characters does not turn Save off with a message: ' + JSON.stringify(V));
    sk(!V.cancel.closed || !V.cancel.focusBack || !V.cancel.discarded || !V.keyOpens || !V.escape, 'Cancel or Escape does not discard the changes and return the focus to Edit: ' + JSON.stringify(V.cancel) + ', keyboard ' + V.keyOpens + '/' + V.escape);
    sk(K.download.name !== 'SKILL.md' || !K.download.same, 'Download SKILL.md did not save SKILL.md with the generated text: ' + JSON.stringify(K.download));
    sk(!K.json || K.json.kind !== 'microsoft-iq-starter-skills' || K.json.version !== 1 || !K.json.edit || !K.json.shape || !K.json.rest, 'Copy all (JSON) does not parse, or lacks the edit or the guide.json shape: ' + JSON.stringify(K.json));
    sk(!K.reload.desc || !K.reload.edited || !K.reload.md || !K.reload.resetAll, 'the edits do not survive a reload: ' + JSON.stringify(K.reload));
    sk(!K.reset.md || !K.reset.desc || !K.reset.gone || !K.reset.focus, 'Reset does not restore the skill from the discovery: ' + JSON.stringify(K.reset));
    sk(!K.resetAll.before || K.resetAll.after.edits || !K.resetAll.after.hidden || K.resetAll.reload.edits || !K.resetAll.reload.same, 'Reset all edits does not clear the edits, after a reload too: ' + JSON.stringify(K.resetAll));
    sk(!K.details, 'Show details does not open the skill');
    for (const [w, x] of [['1360 px', K.layout.desktop], ['390 px', K.layout.phone]]) sk(x.side > 2 || x.wide || x.bad.length > 0, `at ${w} the block scrolls sideways or text overflows: ` + JSON.stringify(x));
    sk(K.print.controls > 0 || K.print.text !== K.print.cards, 'print shows the controls or hides the skills\' text: ' + JSON.stringify(K.print));
    sk(!K.blocked.kept || !/this visit/.test(K.blocked.said) || K.blocked.errors.length > 0, 'with storage blocked, a saved edit is lost or not explained: ' + JSON.stringify(K.blocked));
  }
  console.log(JSON.stringify({ errors, problems, checks: c }));
  await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(errors.length || problems.length ? 1 : 0);
})().catch(e => { console.error('TEST FAILED', e); process.exit(1); });
};
const NAME = process.argv[2];
if (!CHECKS[NAME]) { console.error('usage: node checks.js <' + Object.keys(CHECKS).join('|') + '> <file.html> <screenshots-dir> [tag]'); process.exit(2); }
process.argv.splice(2, 1);
CHECKS[NAME]();

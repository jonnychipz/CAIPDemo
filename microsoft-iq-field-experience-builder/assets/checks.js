// The browser checks of this skill, in one file (Playwright, headless).
// Usage: node checks.js <check> <file.html> <screenshots-dir> [tag]. Each prints {errors, problems, checks}: ship only when both lists are empty.
// Checks: experience (The whole experience: every tab, view, replay and experience, Learn and the export, the tour); demo (The first screen, the replay, impact, How it works and the tour); experiences (Microsoft Copilot, the website, Teams and voice); iq (The Microsoft IQ layer: the plugin, toolboxes, value today and the estate); team (The team: the pattern in the replay, Inside each agent, where it runs, Get started); prep-guide (The Seller Prep Guide).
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
  // a demo that leads with another experience opens on it, over the console (Copilot as a window, the others in a frame): close it to walk the console
  const toConsole = async () => { if (await page.evaluate(() => window.__demo.xpKeys().indexOf('console') >= 0 && window.__demo.xpLead() !== 'console')) { await page.evaluate(() => { window.__demo.xpClose(); window.__demo.hideAll(); }); await page.waitForTimeout(300); } };
  await toConsole();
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

  // 3c. Web IQ: Test it in the Playground: one card per vertical with this demo's own query, Copy, and a link out (never a call)
  if (tabs.includes('web')) {
    await ev(() => window.__demo.igGo('arch:web:try')); await W(1400);
    const wq = await ev(() => { const g = document.querySelector('#wqg'); if (!g) return null; const a = g.querySelector('.wqg-open');
      return { cards: Array.from(g.querySelectorAll('.wqg-c')).map(c => [c.getAttribute('data-wqg'), Array.from(c.querySelectorAll('code')).map(x => x.textContent.trim())]),
        href: a && a.getAttribute('href'), target: a && a.getAttribute('target'), rel: a && a.getAttribute('rel'),
        wide: Array.from(g.querySelectorAll('.wqg-c, .wqg-q, .wqg-h, .wqg-st li')).filter(e => e.scrollWidth > e.clientWidth + 2).length }; });
    if (!wq) problems.push('Web IQ: the "Test it in the Playground" view is missing');
    else {
      const got = wq.cards.map(c => c[0]), order = ['auto', 'web', 'videos', 'browse', 'news', 'images', 'places'];
      checks.webiqPlayground = got.join(' ');
      if (got.join() !== order.filter(k => got.includes(k)).join() || !order.filter(k => k !== 'browse').every(k => got.includes(k)))
        problems.push('Web IQ · Playground: the cards are ' + got.join(', ') + '; expected Auto, Web, Videos, Browse, News, Images and Places in that order (Browse only with a page to read)');
      wq.cards.forEach(c => { if (!c[1].length || c[1].some(q => !q)) problems.push('Web IQ · Playground: the ' + c[0] + ' card has no sample query'); });
      if (wq.href !== 'https://webiq.microsoft.ai/playground' || wq.target !== '_blank' || !/noopener/.test(wq.rel || '')) problems.push('Web IQ · Playground: the link must open https://webiq.microsoft.ai/playground in a new tab');
      if (wq.wide) problems.push('Web IQ · Playground: ' + wq.wide + ' blocks overflow sideways');
      await ev(() => { const b = document.querySelector('#wqg .wqg-cp'); if (b) b.click(); }); await W(300);
      if (!/Copied/.test(await ev(() => ((document.querySelector('#wqg .wqg-cp span') || {}).textContent) || ''))) problems.push('Web IQ · Playground: Copy did not confirm');
      await words('Web IQ · Test it in the Playground'); await shot('12-webiq-playground');
    }
  }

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
  await page.reload(); await W(1200); await toConsole();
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
  await page.reload(); await W(1200); await toConsole();  // the smaller-window checks start from a fresh load, as before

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
  // a demo that leads with another experience opens on it, over the console (Copilot as a window, the others in a frame): close it to walk the console
  if (await page.evaluate(() => window.__demo.xpKeys().indexOf('console') >= 0 && window.__demo.xpLead() !== 'console')) { await page.evaluate(() => { window.__demo.xpClose(); window.__demo.hideAll(); }); await page.waitForTimeout(300); }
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
    if (lead !== 'console') await page.evaluate(() => { window.__demo.xpClose(); window.__demo.hideAll(); });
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
    // a demo that leads with another experience opens on it, over the console (Copilot as a window, the others in a frame): close it to walk the console
    if (await page.evaluate(() => window.__demo.xpKeys().indexOf('console') >= 0 && window.__demo.xpLead() !== 'console')) { await page.evaluate(() => { window.__demo.xpClose(); window.__demo.hideAll(); }); await page.waitForTimeout(300); }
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
CHECKS["prep-guide"] = function(){
// Headless check of a Seller Prep Guide: grouped navigation, collapsible sections, Expand and Collapse all, the value
// calculator, the agent blueprint, the two build paths with collapsed highlighted prompts, the Learn library, the email
// composer (Microsoft Learn by topic first, then the blueprint and the build paths; the rest unselected under More), layout
// at desktop, laptop and phone widths, and the rules (no role-specific build owner, replay wording, feedback form and credit line).
// Usage: node checks.js prep-guide <prep-guide.html> <screenshots-dir> [tag]. Ship only when errors and problems are empty.
let pw; for (const m of [process.env.PLAYWRIGHT_CORE, 'playwright-core', 'playwright']) { if (!m) continue; try { pw = require(m); break; } catch (e) { /* next */ } }
if (!pw) { console.error('Playwright was not found. Set PLAYWRIGHT_CORE to its module path, or skip this check and review the guide by hand.'); process.exit(2); }
const path = require('path'); const fs = require('fs');
(async () => {
  const file = process.argv[2], outdir = process.argv[3] || 'guide-shots', tag = process.argv[4] || 'guide';
  if (!file || !fs.existsSync(file)) { console.error('usage: node checks.js prep-guide <prep-guide.html> <screenshots-dir> [tag]'); process.exit(2); }
  fs.mkdirSync(outdir, { recursive: true });
  const exe = process.env.CHROMIUM_PATH;
  const b = await pw.chromium.launch(exe ? { executablePath: exe, args: ['--no-sandbox'] } : { args: ['--no-sandbox'] });
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const errors = [], problems = [], checks = {};
  p.on('pageerror', e => errors.push(e.message)); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await p.goto('file://' + path.resolve(file)); await p.waitForTimeout(800);
  const ev = (f, a) => p.evaluate(f, a); const W = ms => p.waitForTimeout(ms);
  const top = () => ev(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  const go = id => ev(id => { const e = document.getElementById(id); if (e) window.scrollTo({ top: e.getBoundingClientRect().top + scrollY - 70, behavior: 'instant' }); }, id);

  const s = await ev(() => {
    const secs = [...document.querySelectorAll('main section.ps')].map(x => ({ id: x.id, open: x.querySelector(':scope > details').open }));
    const groups = [...document.querySelectorAll('nav.toc p.eye')].map(e => e.textContent.trim());
    const body = document.body.innerText, fbs = document.querySelector('#feedback'), pre = fbs ? body.split(fbs.innerText.slice(0, 40))[0] : body;
    return { secs, groups, cover: !!document.querySelector('#cover'), role: /Solution Engineer/.test(pre), anim: /\banimation/i.test(body), tok: /\{[a-z]+\}/.test(pre),
      feedback: !!fbs, fbStyle: !!(fbs && fbs.classList.contains('ps') && fbs.querySelector(':scope > details > summary.ps-h')), fbOpen: !!(fbs && fbs.querySelector(':scope > details').open),
      fbPhoto: !!(fbs && fbs.querySelector('img')), fbTeam: !!(fbs && /Americas AI & Data Global Black Belt team/.test(fbs.textContent)), fbPoc: !!(fbs && /Johanson Sandrasagra/.test(fbs.textContent)),
      fbNav: !!document.querySelector('.toc a[href="#feedback"]'), credit: /Built by the Microsoft AI|Skill built by the/.test(document.body.textContent) };
  });
  checks.sections = s.secs.length; checks.groups = s.groups;
  const cg = s.groups.filter(g => !/^Feedback$/i.test(g)); if (cg.length !== 3) problems.push('navigation: expected 3 content groups, found ' + cg.length);
  if (s.secs.length < 16) problems.push('expected 16 sections, found ' + s.secs.length);
  if (!s.cover) problems.push('the cover is missing');
  if (!s.secs.length || !s.secs[0].open || s.secs.slice(1).some(x => x.open)) problems.push('only the executive summary should start open (feedback included)');
  for (const need of ['value', 'blueprint', 'real', 'learn', 'M', 'K']) if (!s.secs.some(x => x.id === need)) problems.push('section ' + need + ' is missing');
  if (s.role) problems.push('the guide assigns the build to a specific role (Solution Engineer)');
  if (s.anim) problems.push('the guide says "animation"; use replay');
  if (s.tok) problems.push('a {token} is visible');
  if (!s.feedback) problems.push('the feedback section is missing');
  if (s.feedback && (!s.fbStyle || s.fbOpen)) problems.push('the feedback section should be a collapsed section in the guide style');
  if (s.fbPhoto) problems.push('the feedback section shows a photo');
  if (s.feedback && (!s.fbTeam || !s.fbPoc)) problems.push('the feedback section should address the Americas AI & Data Global Black Belt team with Johanson Sandrasagra as point of contact');
  if (!s.fbNav) problems.push('the navigation has no feedback entry');
  if (s.credit) problems.push('a Built by credit line is still on the page');
  checks.feedback = { style: s.fbStyle, open: s.fbOpen, team: s.fbTeam, poc: s.fbPoc };
  // built from an account brief: Account positioning (P) and Your Work IQ context (W) follow the executive summary, filled, in the navigation, Microsoft Confidential
  const ab = await ev(() => { const ids = [...document.querySelectorAll('main section.ps')].map(x => x.id), P = document.getElementById('P'), Wk = document.getElementById('W');
    return { P: !!P, W: !!Wk, first: ids.slice(0, 3).join(','), pRows: P ? P.querySelectorAll('table tr').length : 0,
      conf: !!P && /Microsoft Confidential/.test(P.textContent) && !!Wk && /Microsoft Confidential/.test(Wk.textContent),
      nav: !!document.querySelector('nav.toc a[href="#P"]') && !!document.querySelector('nav.toc a[href="#W"]') }; });
  if (ab.P || ab.W) { checks.accountBrief = ab; if (!(ab.P && ab.W) || ab.first !== 'A,P,W' || ab.pRows < 8 || !ab.conf || !ab.nav) problems.push('account brief: P and W should follow the executive summary, filled, in the navigation and marked Microsoft Confidential: ' + JSON.stringify(ab)); }
  await p.screenshot({ path: `${outdir}/${tag}-01-cover.png` });

  await ev(() => document.querySelector('[data-ps="open"]').click()); await W(300);
  const allOpen = await ev(() => [...document.querySelectorAll('main section.ps > details')].every(d => d.open));
  await ev(() => document.querySelector('[data-ps="close"]').click()); await W(300);
  const allClosed = await ev(() => [...document.querySelectorAll('main section.ps > details')].every(d => !d.open));
  if (!allOpen || !allClosed) problems.push('Expand all / Collapse all did not open and close every section');
  // Section E: Web IQ to position, then to test live before the meeting: the access check, then this demo's sample query per vertical, each with Copy
  await ev(() => { const d = document.querySelector('#E > details'); if (d) d.open = true; }); await W(200);
  const wq = await ev(() => { const x = document.querySelector('#E #gkwqs'); if (!x) return null; const a = x.querySelector('a.gk-btn.pri');
    return { rows: [...x.querySelectorAll('tbody tr')].map(r => r.getAttribute('data-wq')), empty: [...x.querySelectorAll('code')].filter(q => !q.textContent.trim()).length,
      copies: x.querySelectorAll('[data-gk-copy]').length, codes: x.querySelectorAll('code[id]').length, href: a && a.getAttribute('href'), target: a && a.getAttribute('target'),
      access: /Check the current access on the Web IQ page before you offer it\./.test(document.getElementById('E').innerText), state: /limited access|broadly available|generally available|\$\s?\d/i.test(x.innerText) }; });
  if (wq) {
    checks.webiq = wq.rows.join(' ');
    if (!['auto', 'web', 'videos', 'news', 'images', 'places'].every(k => wq.rows.includes(k))) problems.push('Section E: expected a Web IQ row per vertical, found ' + wq.rows.join(', '));
    await ev(() => document.querySelector('#gkwqs [data-gk-copy]').click()); await W(250);
    const copied = await ev(() => /Copied/.test(document.querySelector('#gkwqs [data-gk-copy]').textContent));
    if (wq.empty > 0 || wq.copies !== wq.codes || !copied) problems.push('Section E: every Web IQ sample query needs its text and a Copy button that confirms');
    if (wq.href !== 'https://webiq.microsoft.ai/playground' || wq.target !== '_blank') problems.push('Section E: the link must open the Web IQ Playground in a new tab');
    if (!wq.access) problems.push('Section E: the Web IQ block needs the access check: "Check the current access on the Web IQ page before you offer it."');
    if (wq.state) problems.push('Section E: the Web IQ block asserts an access or release state, or a price');
    await go('gkwqs'); await W(150); await p.screenshot({ path: `${outdir}/${tag}-webiq.png` });
    await ev(() => { const d = document.querySelector('#E > details'); if (d) d.open = false; });
  }
  // Section M: a Web IQ release row shows only the access check, with the Web IQ page (never an access or release state, or a price)
  const rel = await ev(() => { const M = document.getElementById('M'); return M ? [...M.querySelectorAll('table tr')].filter(r => r.cells.length > 1 && /^Web IQ\b/.test(r.cells[0].textContent)).map(r => ({ s: r.cells[1].textContent.trim(), a: !!r.cells[1].querySelector('a[href="https://www.microsoft.com/en-us/webiq"]') })) : []; });
  checks.webiqRelease = rel.length;
  if (rel.some(r => !/^Check the current access on the Web IQ page before you offer it\./.test(r.s) || !r.a)) problems.push('Section M: a Web IQ release row must show only the access check, with the Web IQ page: ' + JSON.stringify(rel));
  await ev(() => { const a = document.querySelector('nav.toc a[href="#real"]'); if (a) a.click(); }); await W(700);
  const navOpen = await ev(() => document.querySelector('#real > details').open);
  if (!navOpen) problems.push('a navigation link did not open its section');

  await ev(() => { document.querySelector('#value > details').open = true; }); await go('value'); await W(300);
  const v = await ev(async () => {
    const box = document.querySelector('#value'), inp = box.querySelector('input[type=range], input[type=number]');
    if (!inp) return null; const before = box.innerText.match(/\$[\d.,]+[MK]?/g) || [];
    inp.value = String((+inp.value || 5) * 2); inp.dispatchEvent(new Event('input', { bubbles: true })); inp.dispatchEvent(new Event('change', { bubbles: true }));
    await new Promise(r => setTimeout(r, 300)); const after = box.innerText.match(/\$[\d.,]+[MK]?/g) || [];
    return { before: before.slice(0, 3), after: after.slice(0, 3) };
  });
  checks.value = v; if (!v) problems.push('Value and ROI: no editable input'); else if (v.before.join() === v.after.join()) problems.push('Value and ROI: changing an input did not change the result');
  await p.screenshot({ path: `${outdir}/${tag}-02-value.png` });

  await ev(() => { document.querySelector('#blueprint > details').open = true; }); await go('blueprint'); await W(300);
  const bp = await ev(() => { const x = document.querySelector('#blueprint'); return { cards: x.querySelectorAll('details').length, copy: !!x.querySelector('button'), text: x.innerText.length }; });
  checks.blueprint = bp; if (bp.cards < 2 || !bp.copy) problems.push('Agent blueprint: agent cards or the copy button are missing');
  await p.screenshot({ path: `${outdir}/${tag}-03-blueprint.png` });

  await ev(() => { document.querySelector('#real > details').open = true; }); await go('real'); await W(300);
  const pr = await ev(() => { const box = document.querySelector('#real'); const ds = [...box.querySelectorAll('details.gk-pr')];
    return { paths: box.querySelectorAll('.pth-c').length, steps: box.querySelectorAll('.pfl li').length, prompts: ds.map(d => ({ open: d.open, marks: d.querySelectorAll('mark').length, copy: !!d.querySelector('summary button, summary [data-copy], button'), len: (d.querySelector('pre') || d).textContent.length })) }; });
  checks.paths = { paths: pr.paths, steps: pr.steps, prompts: pr.prompts.length };
  if (pr.paths !== 2) problems.push('How to make this real: expected two path cards');
  if (pr.prompts.length < 4) problems.push('How to make this real: expected 4 prompts, found ' + pr.prompts.length);
  pr.prompts.forEach((x, i) => { if (x.open) problems.push('prompt ' + (i + 1) + ' should start collapsed'); if (!x.marks) problems.push('prompt ' + (i + 1) + ' highlights no scenario values'); if (x.len < 400) problems.push('prompt ' + (i + 1) + ' is too short'); });
  await p.screenshot({ path: `${outdir}/${tag}-04-paths.png` });
  await ev(() => { const d = document.querySelector('#real details.gk-pr'); if (d) { d.open = true; window.scrollTo({ top: d.getBoundingClientRect().top + scrollY - 80, behavior: 'instant' }); } }); await W(300);
  await p.screenshot({ path: `${outdir}/${tag}-05-prompt-open.png` });

  await ev(() => { document.querySelector('#learn > details').open = true; }); await go('learn'); await W(300);
  const lx = await ev(() => { const x = document.querySelector('#learn .gk-lib'); if (!x) return null; const items = x.querySelectorAll('.gk-li input[data-u]'), on = x.querySelectorAll('.gk-li input[data-u]:checked').length; const t = x.querySelector('.gk-catt'); if (t) t.click(); const g = x.querySelector('[data-gk-cat]'); if (g) g.click(); return { items: items.length, cats: x.querySelectorAll('.gk-cat').length, allOn: on === items.length, after: x.querySelectorAll('.gk-li input[data-u]:checked').length, n: (x.querySelector('[data-gkn]') || {}).textContent }; });
  checks.learn = lx;
  if (!lx) problems.push('Microsoft Learn library: missing');
  else { if (lx.items < 100 || lx.cats < 6) problems.push('Microsoft Learn library: expected every resource by category, found ' + lx.items + ' in ' + lx.cats); if (!lx.allOn) problems.push('Microsoft Learn library: every resource should start selected'); if (lx.after >= lx.items) problems.push('Microsoft Learn library: clearing a category did not change the selection'); }
  await p.screenshot({ path: `${outdir}/${tag}-06b-learn.png` });
  // the email composer: Microsoft Learn by topic leads, then the agent blueprint and the build paths; every other section waits, unselected, under More
  const tip = await ev(() => { const b = document.querySelector('.top [data-gk-mail]'); return b ? (b.getAttribute('title') || '') + ' | ' + (b.getAttribute('aria-label') || '') : ''; });
  await ev(() => document.querySelector('.top [data-gk-mail]').click()); await W(500);
  const mc = await ev(() => { const d = document.querySelector('#gkmd'); if (!d || !window.__gk.mail.state) return null; const st = window.__gk.mail.state();
    return { open: d.classList.contains('on'), st, secs: d.querySelectorAll('input[data-sec]').length, internal: d.querySelectorAll('.gk-more .gk-mi .x').length, moreOpen: !!d.querySelector('details.gk-more[open]'), topicCards: d.querySelectorAll('.gk-mt').length }; });
  await p.screenshot({ path: `${outdir}/${tag}-06c-email.png` });
  checks.email = { tip, composer: mc && { open: mc.open, order: mc.st.order, f: mc.st.f, learn: { n: mc.st.learn.n, of: mc.st.learn.of, topics: mc.st.learn.topics }, more: mc.st.more, internal: mc.internal, topicCards: mc.topicCards } };
  if (!/learn/i.test(tip) || !/blueprint/i.test(tip)) problems.push('Email: the header button tooltip should name Microsoft Learn and the agent blueprint: ' + tip);
  if (!mc || !mc.open) problems.push('Email: the composer did not open');
  else {
    if (mc.st.order.join() !== 'learn,blueprint,real') problems.push('Email: the composer should lead with Microsoft Learn by topic, then the blueprint and the build paths: ' + mc.st.order.join());
    if (!mc.st.f.learn || !mc.st.f.blueprint || !mc.st.f.real) problems.push('Email: Learn, the blueprint and the build paths should start selected');
    if (!(mc.st.learn.n > 0) || mc.st.learn.topics < 6 || mc.topicCards < 6) problems.push('Email: the Learn resources should start selected and grouped by topic: ' + JSON.stringify(mc.st.learn));
    if (mc.st.more.on !== 0 || mc.secs < 12) problems.push('Email: every other section should be offered under More, unselected: ' + JSON.stringify(mc.st.more));
    if (mc.moreOpen) problems.push('Email: More from this guide should start collapsed');
    if (mc.internal < 11) problems.push('Email: the internal sections should stay marked Internal under More (found ' + mc.internal + ')');
  }
  // the email itself: topic headings with links, every blueprint agent, both paths with the prompts in full, in that order
  const be = await ev(() => { const B = window.__gk.mail.build(), t = B.text, names = window.__gk.mail.state().learn.names, rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const agents = [...document.querySelectorAll('#blueprint .bpk-a > summary b')].map(b => b.textContent.trim()), pr = (document.getElementById('pr-sdd') || {}).textContent || '';
    return { ids: B.ids.join(), headings: names.filter(nm => new RegExp('^' + rx(nm) + ' \\(\\d+\\)$', 'm').test(t)).length, topics: names.length, urls: (t.match(/https?:\/\//g) || []).length, htmlLinks: (B.html.match(/<a href="https?:/g) || []).length,
      agents: agents.length, agentsIn: agents.filter(a => t.indexOf(a) >= 0).length, paths: /Path 1 · IQ Accelerator/.test(t) && /Path 2 · Agentic Loop/.test(t), prompt: pr.length > 200 && t.indexOf(pr.slice(0, 160)) >= 0,
      order: t.indexOf('MICROSOFT LEARN BY TOPIC') >= 0 && t.indexOf('MICROSOFT LEARN BY TOPIC') < t.indexOf('AGENT BLUEPRINT') && t.indexOf('AGENT BLUEPRINT') < t.indexOf('HOW TO MAKE THIS REAL') }; });
  checks.email.built = be;
  if (be.ids !== 'learn,blueprint,real' || !be.order) problems.push('Email: the email should hold Learn by topic, then the blueprint, then the build paths: ' + be.ids);
  if (be.topics < 3 || be.headings !== be.topics) problems.push('Email: the email should list the resources under their topic headings: ' + be.headings + ' of ' + be.topics);
  if (be.urls < 50 || be.htmlLinks < 50) problems.push('Email: the email should carry the Learn links: ' + be.urls + ' in the text, ' + be.htmlLinks + ' in the HTML');
  if (!be.agents || be.agentsIn !== be.agents) problems.push('Email: the email should name every agent of the blueprint');
  if (!be.paths || !be.prompt) problems.push('Email: the email should carry both build paths and the prompts in full');
  // clear a whole topic, then pick a single page: the counts and the library on the page follow
  const tg = await ev(() => { const d = document.querySelector('#gkmd'), n0 = window.__gk.mail.state().learn.n, cb = [...d.querySelectorAll('.gk-mt [data-gkt]')].find(x => x.checked); if (!cb) return null; const k = cb.getAttribute('data-gkt'); cb.click(); const n1 = window.__gk.mail.state().learn.n;
    d.querySelector('.gk-mt[data-cat="' + k + '"] .gk-mtt').click(); const list = d.querySelector('.gk-mt[data-cat="' + k + '"] .gk-mtl'); list.querySelector('input[data-gku]').click(); const n2 = window.__gk.mail.state().learn.n;
    return { n0, n1, n2, shown: !list.hidden, page: document.querySelectorAll('#learn .gk-li input[data-u]:checked').length }; });
  checks.email.toggle = tg;
  if (!tg || !(tg.n1 < tg.n0) || tg.n2 !== tg.n1 + 1 || !tg.shown || tg.page !== tg.n2) problems.push('Email: clearing a topic or picking a single page did not work, or the library on the page did not follow: ' + JSON.stringify(tg));
  await p.screenshot({ path: `${outdir}/${tag}-06d-email-topic.png` });
  await ev(() => { const m = document.querySelector('#gkmd details.gk-more'); if (m) { m.open = true; m.scrollIntoView(); } }); await W(250);
  await p.screenshot({ path: `${outdir}/${tag}-06e-email-more.png` });
  await ev(() => { const m = document.querySelector('#gkmd details.gk-more'); if (m) m.open = false; document.querySelector('#gkmd [data-gkl="all"]').click(); }); await W(150);
  // a long email: the full content goes to the clipboard and the mailto stays short; Copy for email and Download HTML still work
  await ev(() => document.querySelector('#gkmd [data-gkm="mail"]').click()); await W(400);
  const ml = await ev(() => { const m = window.__gk.lastMail, c = window.__gk.lastCopy; return m ? { len: m.length, copied: m.copied, full: m.full, links: m.links, clip: !!(c && c.text && c.text.length === m.full), body: decodeURIComponent((m.href.split('&body=')[1] || '')).slice(0, 200) } : null; });
  const cd = await ev(() => { const d = document.querySelector('#gkmd'); d.querySelector('[data-gkm="copy"]').click(); const c = window.__gk.lastCopy; d.querySelector('[data-gkm="dl"]').click(); const x = window.__gk.lastDownload; return { copy: c ? c.text.length : 0, dl: x ? { name: x.name, size: x.size, pre: (x.html.match(/<pre/g) || []).length } : null }; });
  checks.email.mail = ml; checks.email.copyDownload = cd;
  if (!ml || !ml.links) problems.push('Email: the email draft is missing or has no links');
  else { if (!ml.copied || !ml.clip) problems.push('Email: a long email should be copied in full to the clipboard'); if (ml.len > 2000) problems.push('Email: the mailto link is too long for a mail client: ' + ml.len); if (!/clipboard/i.test(ml.body)) problems.push('Email: the short email should say the full content is on the clipboard'); }
  if (!cd.copy || !cd.dl || !/\.html$/.test(cd.dl.name) || cd.dl.pre < 4) problems.push('Email: Copy for email or Download HTML did not work, or the download lacks the prompts: ' + JSON.stringify(cd));
  // no text overflows or overlaps in the composer at desktop, laptop and phone widths
  const ovf = () => ev(() => { const bad = []; document.querySelectorAll('#gkmd *').forEach(e => { const cs = getComputedStyle(e); if (!e.children.length && e.textContent.trim() && cs.display !== 'inline' && cs.overflowX === 'visible' && e.scrollWidth > e.clientWidth + 2) bad.push((e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 40)); });
    const r = document.querySelector('#gkmd').getBoundingClientRect(); if (r.left < 0 || r.right > innerWidth) bad.push('the composer is wider than the window');
    for (const s of ['#gkmd .gk-mdf > *', '#gkmd .gk-mflb > *', '#gkmd .gk-mflt > b > *']) { const R = [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).map(e => e.getBoundingClientRect()); for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j]; if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) bad.push('overlap in ' + s); } }
    return [...new Set(bad)].slice(0, 6); });
  for (const w of [1440, 1280, 390]) { await p.setViewportSize({ width: w, height: w > 500 ? 900 : 844 }); await W(300); const bad = await ovf(); if (bad.length) problems.push('Email composer at ' + w + ' px: ' + bad.join(' | ')); if (w === 390) await p.screenshot({ path: `${outdir}/${tag}-06f-email-phone.png` }); }
  await p.setViewportSize({ width: 1440, height: 900 }); await p.keyboard.press('Escape'); await W(300);
  // Email selected in the library opens the same composer
  const lb = await ev(() => { const b = document.querySelector('#learn [data-gk-mail="learn"]'); if (!b) return null; b.click(); const st = window.__gk.mail.state(); return { order: st.order.join(), f: st.f, more: st.more.on }; });
  checks.email.library = lb;
  if (!lb || lb.order !== 'learn,blueprint,real' || !lb.f.learn || !lb.f.blueprint || !lb.f.real || lb.more) problems.push('Email selected in the library should open the same composer: ' + JSON.stringify(lb));
  await p.keyboard.press('Escape'); await W(300);

  await ev(() => { const a = document.querySelector('.top a.fbbtn'); if (a) a.click(); }); await W(700);
  const fbo = await ev(() => { const f = document.querySelector('#feedback'); const d = f && f.querySelector(':scope > details'); const r = f ? f.getBoundingClientRect() : null; return { open: !!(d && d.open), inView: !!r && r.top < innerHeight && r.bottom > 0 }; });
  if (!fbo.open || !fbo.inView) problems.push('Share feedback in the header did not open and show the feedback section');
  await p.screenshot({ path: `${outdir}/${tag}-07-feedback.png` });
  const send = await ev(() => { const f = document.querySelector('#feedback'); f.querySelector('[data-kind="idea"]').click(); f.querySelector('#fbText').value = 'Test note'; let href = ''; const o = window.open; window.open = (u) => { href = u; return null; }; f.querySelector('[data-send="teams"]').click(); window.open = o; return href; });
  if (!/teams\.microsoft\.com\/l\/chat\/0\/0\?users=johasand%40microsoft\.com/.test(send)) problems.push('Send in Teams does not open a chat with the point of contact: ' + send.slice(0, 90));
  await ev(() => document.querySelector('[data-ps="open"]').click()); await W(300);
  const wide = await ev(() => ({ sw: document.documentElement.scrollWidth, w: innerWidth }));
  if (wide.sw > wide.w + 2) problems.push('desktop: the page scrolls sideways by ' + (wide.sw - wide.w) + 'px');
  await p.setViewportSize({ width: 390, height: 844 }); await W(400);
  const phone = await ev(() => ({ sw: document.documentElement.scrollWidth, w: innerWidth }));
  if (phone.sw > phone.w + 2) problems.push('phone: the page scrolls sideways by ' + (phone.sw - phone.w) + 'px');
  await top(); await W(200); await p.screenshot({ path: `${outdir}/${tag}-06-phone.png` });

  const rep = { file: path.basename(file), errors: [...new Set(errors)], problems, checks };
  console.log(JSON.stringify(rep, null, 1));
  await Promise.race([b.close().catch(() => {}), new Promise(r => setTimeout(r, 15000))]);
  process.exit(rep.errors.length || rep.problems.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(3); });
};
const NAME = process.argv[2];
if (!CHECKS[NAME]) { console.error('usage: node checks.js <' + Object.keys(CHECKS).join('|') + '> <file.html> <screenshots-dir> [tag]'); process.exit(2); }
process.argv.splice(2, 1);
CHECKS[NAME]();

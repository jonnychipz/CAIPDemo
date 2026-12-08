(function(){
var GATE_SVG = '<svg width="14" height="14" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" style="vertical-align:-2px"><circle cx="10" cy="6" r="3"/><path d="M4 17c.6-3.4 3-5.2 6-5.2s5.4 1.8 6 5.2"/></svg>';
"use strict";
var D = window.DEMO;
var PN = (D.meta && D.meta.platformName) || 'Microsoft IQ';
var PT = (D.meta && D.meta.platformTab) || (PN==='Microsoft IQ' ? 'Microsoft IQ · how it fits together' : PN);
var PB = (D.meta && D.meta.platformBox) || (PN==='Microsoft IQ' ? 'Agents grounded in Microsoft IQ' : PN);
var LAYOUT = (D.meta && D.meta.layout) || 'table';
var SIM = (D.meta && D.meta.simulatedNote) || 'Simulated experience · illustrative data';
function simPill(cls){ return '<span class="'+cls+'" title="'+esc(SIM)+'" data-short="'+(D.meta && D.meta.simulatedNote ? 'Simulated' : 'Simulated · illustrative data')+'" data-tiny="Simulated"><span class="sl">'+esc(SIM)+'</span></span>'; }
var $ = function(s, r){ return (r||document).querySelector(s); };
var $$ = function(s, r){ return Array.prototype.slice.call((r||document).querySelectorAll(s)); };
/* the word for one record of work (meta.recordNoun): "case" unless the scenario sets "referral", "order", "claim"... */
function RN(){ return String(((typeof D!=='undefined' && D.meta)||{}).recordNoun||'case'); }
function RNs(){ return String(((typeof D!=='undefined' && D.meta)||{}).recordNounPlural||(RN()+'s')); }
function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
var IQN = {work:'Work IQ', fabric:'Fabric IQ', foundry:'Foundry IQ', web:'Web IQ'};
var IQC = {work:'#0078D4', fabric:'#1FB89A', foundry:'#7B5CD6', web:'#F2A900'};
var IQG = {work:'W', fabric:'F', foundry:'K', web:'@'};
var RTN = {hosted:'Foundry hosted agent', prompt:'Foundry prompt agent', 'copilot-studio':'Copilot Studio agent'};
var STAGES = [{k:'investigates',l:'Investigates'},{k:'alternatives',l:'Develops alternatives'},{k:'coordinates',l:'Coordinates'},{k:'decision',l:'Human decision',gate:true},{k:'executes',l:'Executes approved work'},{k:'monitors',l:'Monitors'}];
var SC = D.scenario;
var AG = SC.agents;
function agent(id){ for (var i=0;i<AG.length;i++) if (AG[i].id===id) return AG[i]; return null; }
/* the team's platform mix in words: "4 Microsoft Foundry agents", or "3 Microsoft Foundry agents and 1 Copilot Studio agent" */
function agPlat(short){ var cs = AG.filter(function(a){ return a.runtime==='copilot-studio'; }).length, f = AG.length - cs, F = short ? 'Foundry' : 'Microsoft Foundry';
  return cs ? f+' '+F+' agent'+(f===1?'':'s')+' and '+cs+' Copilot Studio agent'+(cs===1?'':'s') : AG.length+' '+F+' agents'; }
function agHasCS(){ return AG.some(function(a){ return a.runtime==='copilot-studio'; }); }
function src(id){ for (var i=0;i<D.sources.length;i++) if (D.sources[i].id===id) return D.sources[i]; return null; }
function tbName(id){ var t = (D.architecture.toolboxes||[]).filter(function(x){return x.id===id;})[0]; return t ? t.name : id; }
function recView(r){
  var u = SC.monitor && SC.monitor.recordUpdate, run = S && S.runs && S.runs[r.id];
  if (!u || !r.scenario || !run || !run.done) return r;
  var o = {}, k; for (k in r) o[k] = r[k];
  if (u.status) o.status = u.status; if (u.tone) o.tone = u.tone;
  if (u.cells){ o.cells = {}; for (k in r.cells) o.cells[k] = r.cells[k]; for (k in u.cells) o.cells[k] = u.cells[k]; }
  if (u.facts || u.note){ var p = r.profile||{}, np = {}; for (k in p) np[k] = p[k];
    if (u.facts){ var seen = {}; np.facts = (p.facts||[]).map(function(f){ var m = u.facts.filter(function(x){ return x.label===f.label; })[0]; if (m){ seen[f.label] = 1; return m; } return f; }).concat(u.facts.filter(function(x){ return !seen[x.label] && !(p.facts||[]).some(function(f){ return f.label===x.label; }); })); }
    if (u.note) np.note = u.note; o.profile = np; }
  return o;
}
function rec(id){ var r = D.records.filter(function(r){return r.id===id;})[0]; return r ? recView(r) : r; }
function initials(n){ return n.split(/\s+/).filter(function(w){ return /^[A-Za-z0-9]/.test(w); }).slice(0,2).map(function(w){return w[0];}).join('').toUpperCase(); }
function iqChip(k){ return '<span class="iq '+k+'"><i></i>'+IQN[k]+'</span>'; }
function rtChip(r){ return '<span class="rt '+r+'">'+esc(RTN[r]||r)+'</span>'; }
function mdChip(m){ return '<span class="mdl">'+esc(m)+' model</span>'; }
var ARROW = '<svg width="14" height="14" viewBox="0 0 16 16" fill="none"><path d="M3 8h9M9 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/* ---------- state ---------- */
var S = { filters:{}, search:'', selected: SC.recordId, runs:{}, chats:{}, kpi:null, optimized:false, wsOpen:false, token:0, skip:false, fresh:{}, optState:null, m365:null, tour:-1, archStep:-1, archTab:null, wfSel:null, hSel:null };
function R(){ if (!S.runs[SC.recordId]) S.runs[SC.recordId] = {started:false, running:false, stageIdx:-1, agentState:{}, findings:{}, decision:null, revision:1, executed:false, monitored:false, done:false, stopped:false}; return S.runs[SC.recordId]; }
function sleep(ms, tok){ return new Promise(function(res){ if (S.skip) return res(); var left = ms, last = Date.now();
  (function tick(){ if (S.skip || (tok!=null && tok!==S.token)) return res(); var now = Date.now(); left -= (now-last)*(S.pace||1); last = now; if (left<=0) return res(); setTimeout(tick, Math.max(16, Math.min(100, left/(S.pace||1)))); })(); }); }

/* ---------- theme ---------- */
function inkOn(hex){ var m = /^#?([0-9a-f]{6})$/i.exec(hex||''); if (!m) return '#fff'; var v = parseInt(m[1], 16), f = function(c){ c /= 255; return c<=0.03928 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4); };
  var L = 0.2126*f(v>>16&255) + 0.7152*f(v>>8&255) + 0.0722*f(v&255); return 1.05/(L+0.05) >= 3 ? '#fff' : '#1b1a19'; }
function theme(){
  var b = D.meta.brand || {}; var st = document.documentElement.style;
  if (b.primary) st.setProperty('--brand', b.primary);
  if (b.primaryDark) st.setProperty('--brand-d', b.primaryDark);
  if (b.accent){ st.setProperty('--accent', b.accent); st.setProperty('--accent-ink', inkOn(b.accent)); }
  document.title = D.meta.appName + ' · ' + D.meta.customer;
}

/* ---------- header + dashboard ---------- */
function renderHead0(){
  $('#head').innerHTML = '<div class="logo" aria-hidden="true">'+esc(D.meta.brand.initials||initials(D.meta.customer))+'</div>'+
   '<div class="apptitle"><b>'+esc(D.meta.appName)+'</b><span title="'+esc(D.meta.customer+' · '+D.meta.appSubtitle)+'">'+esc(D.meta.customer)+' · '+esc(D.meta.appSubtitle)+'</span></div><div class="headsp"></div>'+
   '<div class="iqpill" data-tour="iqpill" title="'+esc(PN)+'"><span class="dots"><i style="background:#0078D4"></i><i style="background:#1FB89A"></i><i style="background:#7B5CD6"></i><i style="background:#F2A900"></i></span>'+esc(PN)+'</div>'+
   simPill('simpill')+
   '<button class="btn sm" id="hTour">Guided tour</button><button class="btn sm" id="hSrc">Sources</button><button class="btn sm" id="hArch">How it works</button><button class="btn sm" id="hReset" title="Reset scenario">Reset</button>';
  $('#hTour').onclick = function(){ startTour(); };
  $('#hSrc').onclick = function(){ openKnowledge(); };
  $('#hArch').onclick = function(){ openArch('platform'); };
  $('#hReset').onclick = function(){ resetAll(); };
}
function alertView(a){ var ups = (SC.monitor && SC.monitor.alertUpdates) || [], run = S.runs[SC.recordId]; if (!run || !run.done) return a; var u = ups.filter(function(x){ return x.id===a.id; })[0]; if (!u) return a; return {id:a.id, severity:u.severity||'info', text:u.text||a.text, recordId:a.recordId}; }
function kpiVals(k){ if (S.kpi && S.kpi.kpiId===k.id) return {value:S.kpi.value, delta:S.kpi.delta, tone:S.kpi.tone||'good', upd:true}; return {value:k.value, delta:k.delta, tone:k.tone, upd:false}; }
function renderDash(){
  var p = D.meta.persona||{};
  var h = '<div class="greet"><div><h1>'+esc(D.meta.greeting||'Good morning')+', '+esc(firstOf(p.name))+'</h1><p>'+esc(D.meta.today)+' · '+esc(p.role||'')+'</p></div><div style="text-align:right;color:var(--ink3);font-size:12.5px">Focus today<br><b style="color:var(--ink)">'+esc(D.meta.useCase)+'</b></div></div>';
  h += '<div class="kpis" data-tour="kpis">'+D.kpis.map(function(k){ var v = kpiVals(k); return '<div class="kpi'+(v.upd?' upd':'')+'" data-kpi="'+esc(k.id)+'">'+(v.upd?'<span class="tag">Updated by agents</span>':'')+'<div class="l">'+esc(k.label)+'</div><div class="v">'+esc(v.value)+'</div><div class="d '+esc(v.tone)+'">'+esc(v.delta)+'</div><div class="h">'+esc(k.hint||'')+'</div></div>'; }).join('')+'</div>';
  h += '<div class="alerts'+(D.alerts.length===4?' n4':'')+'" data-tour="alerts">'+D.alerts.map(alertView).map(function(a){ return '<div class="alert '+esc(a.severity)+'"><div style="flex:1"><div class="sev">'+esc(a.severity==='high'?'Priority alert':a.severity==='medium'?'Watch':'Update')+'</div><p>'+esc(a.text)+'</p></div>'+(a.recordId?'<button class="btn sm" data-open="'+esc(a.recordId)+'">Open</button>':'')+'</div>'; }).join('')+'</div>';
  h += '<div class="grid2"><div class="card" data-tour="queue"><div class="cardh"><h2>'+esc(D.queue.title)+'</h2><span style="font-size:12px;color:var(--ink3)" id="qcount"></span></div><div class="filters">'+
    (D.queue.filters||[]).map(function(f){ return '<select data-f="'+esc(f.key)+'" aria-label="'+esc(f.label)+'"><option value="">'+esc(f.label)+': All</option>'+f.options.map(function(o){ return '<option'+(S.filters[f.key]===o?' selected':'')+'>'+esc(o)+'</option>'; }).join('')+'</select>'; }).join('')+
    '<input id="qsearch" placeholder="'+esc(D.queue.search||'Search')+'" value="'+esc(S.search)+'" aria-label="Search"></div><div class="tblwrap" id="tblwrap">'+(LAYOUT==='table' ? '<table class="q"><thead><tr>'+D.queue.columns.map(function(c){ return '<th>'+esc(c.label)+'</th>'; }).join('')+'<th>Status</th></tr></thead><tbody id="qbody"></tbody></table>' : '<div class="qalt '+esc(LAYOUT)+'" id="qalt"></div>')+'</div></div>'+
    '<div class="card" id="preview" data-tour="preview"></div></div>';
  $('#dash').innerHTML = h;
  $$('#dash [data-open]').forEach(function(b){ b.onclick = function(){ S.selected = b.getAttribute('data-open'); renderQueue(); renderPreview(); var r = rec(S.selected); if (r && r.scenario) openWorkspace(S.selected, true); }; });
  $$('#dash select[data-f]').forEach(function(s){ s.onchange = function(){ S.filters[s.getAttribute('data-f')] = s.value; renderQueue(); }; });
  $('#qsearch').oninput = function(e){ S.search = e.target.value; renderQueue(); };
  $('#tblwrap').onscroll = function(e){ S.scroll = e.target.scrollTop; };
  renderQueue(); renderPreview();
  $('#tblwrap').scrollTop = S.scroll;
}
function visibleRecords(){
  return D.records.map(recView).filter(function(r){
    for (var k in S.filters){ if (S.filters[k] && String(r.cells[k])!==S.filters[k]) return false; }
    if (S.search){ var t = (r.id+' '+Object.keys(r.cells).map(function(k){return r.cells[k];}).join(' ')).toLowerCase(); if (t.indexOf(S.search.toLowerCase())<0) return false; }
    return true; });
}
function renderQueue(){
  var rows = visibleRecords();
  $('#qcount').textContent = rows.length+' of '+D.records.length;
  if (LAYOUT!=='table') return renderAlt(rows);
  $('#qbody').innerHTML = rows.map(function(r){
    var run = r.scenario && S.runs[r.id];
    var mark = r.scenario ? agReadyMark() : '';
    if (run && run.done) mark = '<span class="agentmark" style="color:var(--good)">✓ Agents finished</span>'; else if (run && run.started) mark = '<span class="agentmark">◐ In progress</span>';
    return '<tr data-r="'+esc(r.id)+'" class="'+(r.id===S.selected?'sel':'')+(r.scenario && !(run && run.started)?' scen':'')+'" '+(r.scenario?'data-tour="scenario-row"':'')+'>'+D.queue.columns.map(function(c, i){ return '<td>'+(i===0?'<b>'+esc(r.cells[c.key])+'</b>'+mark:esc(r.cells[c.key]))+'</td>'; }).join('')+'<td><span class="st '+esc(r.tone||'')+'">'+esc(r.status)+'</span></td></tr>';
  }).join('');
  $$('#qbody tr').forEach(function(tr){ tr.onclick = function(){ S.selected = tr.getAttribute('data-r'); renderQueue(); renderPreview(); }; tr.ondblclick = function(){ var r = rec(tr.getAttribute('data-r')); if (r.scenario) openWorkspace(r.id, true); }; });
}
function recMark(r){ var run = r.scenario && S.runs[r.id]; if (run && run.done) return '<span class="agentmark" style="color:var(--good)">✓ Agents finished</span>'; if (run && run.started) return '<span class="agentmark">◐ In progress</span>'; return r.scenario ? agReadyMark() : ''; }
function agReadyMark(){ var n = AG.length; return '<span class="agentmark ready" title="'+agPlat()+' are prepared for this '+RN()+'"><i class="amp" aria-hidden="true"></i>'+n+' agents ready</span>'; }
function agReadyStrip(){ return '<div class="agready" aria-label="'+AG.length+' agents ready"><span class="agr-h"><span class="agr-t"><i class="amp" aria-hidden="true"></i><b>'+AG.length+' agents ready</b></span><em>'+(agHasCS() ? 'Foundry and Copilot Studio agents' : 'Microsoft Foundry agents')+', prepared for this '+RN()+'</em></span><span class="agr-av">'+AG.map(function(a){ var c = IQC[(a.iq||['fabric'])[0]]||'var(--brand)'; return '<i style="--c:'+c+'" title="'+esc(a.name)+'">'+esc(initials(a.name))+'</i>'; }).join('')+'</span></div>'; }
function recCard(r, keys){
  var cols = D.queue.columns, lines = (keys && keys.length) ? keys : cols.slice(1, 3).map(function(c){ return c.key; });
  return '<button type="button" class="rc '+esc(r.tone||'')+(r.id===S.selected?' sel':'')+'" data-r="'+esc(r.id)+'"'+(r.scenario?' data-tour="scenario-row"':'')+'><span class="rc1"><b>'+esc(r.cells[cols[0].key])+'</b>'+recMark(r)+'</span>'+lines.map(function(k){ return '<span class="rc2">'+esc(r.cells[k])+'</span>'; }).join('')+'<span class="st '+esc(r.tone||'')+'">'+esc(r.status)+'</span></button>';
}
function renderAlt(rows){
  var Q = D.queue, h = '';
  if (LAYOUT==='board'){
    var B = Q.board||{};
    h = (B.columns||[]).map(function(c){ var list = rows.filter(function(r){ return String(r.cells[B.key])===c; });
      return '<div class="bcol"><div class="bh"><b>'+esc(c)+'</b><span>'+list.length+'</span></div>'+(list.map(function(r){ return recCard(r, B.lines); }).join('')||'<div class="bempty">Nothing here</div>')+'</div>'; }).join('');
  } else {
    var T = Q.tiles||{};
    h = rows.map(function(r){ return '<button type="button" class="tile '+esc(r.tone||'')+(r.id===S.selected?' sel':'')+'" data-r="'+esc(r.id)+'"'+(r.scenario?' data-tour="scenario-row"':'')+'><span class="tl1">'+esc(r.cells[T.title||Q.columns[0].key])+'</span><span class="tl2">'+esc(T.metric?r.cells[T.metric]:'')+'</span><span class="tl3">'+esc(T.sub?r.cells[T.sub]:'')+'</span><span class="st '+esc(r.tone||'')+'">'+esc(r.status)+'</span>'+recMark(r)+'</button>'; }).join('');
  }
  $('#qalt').innerHTML = h || '<div class="bempty">No records match</div>';
  $$('#qalt [data-r]').forEach(function(b){ b.onclick = function(){ S.selected = b.getAttribute('data-r'); renderQueue(); renderPreview(); }; b.ondblclick = function(){ var r = rec(b.getAttribute('data-r')); if (r.scenario) openWorkspace(r.id, true); }; });
}
function renderPreview(){
  var r = rec(S.selected) || recView(D.records[0]); var p = r.profile||{};
  var run = S.runs[r.id];
  var h = '<div class="prev"><div style="font-size:11.5px;color:var(--ink3);font-weight:700;text-transform:uppercase;letter-spacing:.4px">Selected record</div><h3>'+esc(p.title||r.id)+'</h3><div class="sub">'+esc(p.subtitle||'')+'</div><span class="st '+esc(r.tone||'')+'">'+esc(r.status)+'</span>'+
   '<div class="facts">'+(p.facts||[]).map(function(f){ return '<div><b>'+esc(f.label)+'</b>'+esc(f.value)+'</div>'; }).join('')+'</div>'+(p.note?'<div class="note">'+esc(p.note)+'</div>':'');
  if (r.scenario){ if (!(run && run.started)) h += agReadyStrip(); h += '<button class="btn primary launch" id="launch" data-tour="launch">'+esc(run&&run.started?(run.done?'Open agent workspace':'Resume agent workspace'):SC.launchLabel)+'</button>'; }
  else { h += '<div class="prepared">Agents in this demo are prepared for <b>'+esc(SC.recordId)+'</b>. <button class="srcl" id="goscn">Select it</button></div>'; }
  h += '</div>';
  $('#preview').innerHTML = h;
  if ($('#launch')) $('#launch').onclick = function(){ openWorkspace(r.id, true); };
  if ($('#goscn')) $('#goscn').onclick = function(){ S.selected = SC.recordId; renderQueue(); renderPreview(); };
}

/* ---------- workspace ---------- */
function openWorkspace(id, start){
  S.selected = id; S.wsOpen = true; $('#ov').classList.add('on'); $('#ws').classList.add('on');
  renderWorkspace();
  var run = R();
  if (start && !run.started) runScenario();
}
function closeWorkspace(){ S.wsOpen = false; $('#ov').classList.remove('on'); $('#ws').classList.remove('on'); renderDash(); }
function recPaneInner(r){ var p = r.profile||{}; return '<h4>Record</h4><div style="font-weight:700">'+esc(p.title||r.id)+'</div><div style="font-size:12.5px;color:var(--ink3);margin-bottom:8px">'+esc(p.subtitle||'')+'</div><div class="facts" style="grid-template-columns:1fr">'+(p.facts||[]).map(function(f){ return '<div><b>'+esc(f.label)+'</b>'+esc(f.value)+'</div>'; }).join('')+'</div>'+(p.note?'<div class="note">'+esc(p.note)+'</div>':''); }
/* after the run the record reads true in the workspace too, not only on the first screen */
function refreshWsRecord(){ var r = rec(S.selected); if (!r) return; var st = $('#wshead .st'); if (st){ st.className = 'st '+(r.tone||''); st.textContent = r.status; } var pane = $('#wsrec'); if (pane) pane.innerHTML = recPaneInner(r); }
function renderWorkspace(){
  var r = rec(S.selected); var p = r.profile||{}; var run = R();
  $('#wshead').innerHTML = '<button class="btn sm" id="wsBack" aria-label="Back to dashboard">← Dashboard</button><span class="rid">'+esc(r.id)+'</span><span class="rt2">'+esc(p.title||'')+'</span><span class="st '+esc(r.tone||'')+'">'+esc(r.status)+'</span><span class="sp"></span><span class="tbx" id="revchip">Revision '+run.revision+'</span><button class="btn sm" id="wsSrc">Sources</button><button class="btn sm" id="wsSkip" title="Finish the current step instantly (S)">Skip replay</button><button class="btn sm" id="wsReset">Reset scenario</button>';
  $('#wsBack').onclick = closeWorkspace; $('#wsSrc').onclick = function(){ openKnowledge(); }; $('#wsSkip').onclick = skipAnim; $('#wsReset').onclick = function(){ resetScenario(true); };
  var tbs = {}; AG.forEach(function(a){ (a.toolboxes||[]).forEach(function(t){ tbs[t]=1; }); });
  $('#wsleft').innerHTML = '<div class="pane" id="wsrec">'+recPaneInner(r)+'</div>'+
    '<div class="pane" data-tour="roster"><h4>Agents on this '+RN()+'</h4><ul class="roster" id="roster"></ul></div>'+
    '<div class="pane"><h4>Toolboxes in use</h4>'+Object.keys(tbs).map(function(t){ return '<div style="margin-bottom:6px">'+tbChip(t)+'</div>'; }).join('')+'<div style="font-size:11.5px;color:var(--ink3)">Agents reach every IQ and tool through these toolboxes. Point to one to see what it holds.</div></div>';
  renderRoster(); renderStepper(); renderStream(); renderChat();
}
function renderRoster(){
  var run = R();
  $('#roster').innerHTML = AG.map(function(a){ var st = run.agentState[a.id]; return '<li><span class="dot '+(st||'')+'"></span><span style="flex:1">'+esc(a.name)+'</span>'+(a.iq||[]).map(function(k){ return '<i title="'+IQN[k]+'" style="width:8px;height:8px;border-radius:50%;background:'+IQC[k]+';display:inline-block"></i>'; }).join('')+'</li>'; }).join('');
}
function renderStepper(){
  var run = R(), n = 0;
  /* number only the phases this team uses, so an empty phase leaves no gap and no trailing arrow */
  $('#stepper').innerHTML = STAGES.map(function(s, i){
    if (!s.gate && !stageAgents(s.k).length) return '';
    var cls = 'stp'+(s.gate?' gate':''); if (!s.gate) n++;
    if (run.stopped && i>=3) cls += (i===3?' stopped':'');
    else if (i < run.stageIdx || (run.done && i<=5)) cls += ' done';
    else if (i === run.stageIdx){ cls += s.gate ? ' wait' : ' active'; }
    if (s.gate && run.decision==='approve') cls = 'stp gate done';
    return '<div class="'+cls+'"><span class="n">'+(s.gate?GATE_SVG:n)+'</span>'+esc(s.l)+'</div>';
  }).filter(Boolean).join('<span class="arr">›</span>');
}
function findingHTML(a, f, i, fresh){
  return '<li class="'+(fresh?'':'nofx')+'" data-tour="finding:'+esc(a.id)+':'+i+'"><span class="fdot" style="background:'+IQC[f.iq]+'"></span><div class="fb">'+esc(f.text)+'<span class="pb '+f.iq+'">Powered by '+IQN[f.iq]+'</span>'+((f.sources&&f.sources.length)?'<button class="srcl" data-src="'+esc(f.sources.join(','))+'">Sources ('+f.sources.length+')</button>':'')+'</div></li>';
}
function agentCardHTMLX(a){
  var run = R(); var st = run.agentState[a.id]; var n = run.findings[a.id]||0;
  var opt = S.optimized && D.optimizer && D.optimizer.agentId===a.id;
  var model = a.model; if (opt){ var w = winner(); if (w && w.model) model = w.model; }
  var h = '<div class="acard'+(S.fresh['card:'+a.id]?'':' nofx')+'" data-tour="agent:'+esc(a.id)+'" id="card-'+esc(a.id)+'"><div class="ah"><div class="av">'+esc(initials(a.name))+'</div><div class="t"><div class="nm">'+esc(a.name)+' '+(opt?'<span class="optb">Optimized</span>':'')+'</div><div class="rl">'+esc(a.role)+'</div><div class="badges">'+rtChip(a.runtime)+mdChip(model)+(a.toolboxes||[]).map(tbChip).join('')+'</div><div class="badges">'+(a.iq||[]).map(iqChip).join('')+'</div></div></div>';
  h += '<div class="stline">'+stLine(a, st)+' · '+esc(STAGES.filter(function(s){return s.k===a.stage;})[0].l)+'</div>'+runExtra(a, st);
  h += '<div class="tools">Tools: '+esc((a.tools||[]).join(', '))+'</div>';
  h += '<ul class="finds">'+a.findings.slice(0, n).map(function(f, i){ return findingHTML(a, f, i, S.fresh['f:'+a.id+':'+i]); }).join('')+'</ul>';
  if (st==='done' && a.workProduct){ h += '<div class="wp"><b>'+esc(a.workProduct.title)+'</b><ul>'+a.workProduct.lines.map(function(l){ return '<li>'+esc(l)+'</li>'; }).join('')+'</ul></div>'; }
  if (st==='done' && a.handoff){ h += handoffHTML(a); }
  return h + '</div>';
}

/* ---------- console: a handoff reads like one, as on How it works: its kind, the next agent or person
   @mentioned, the IQs as chips, and every other recipient the workflow names ---------- */
var HO_KIND = {a2a:'Agent-to-agent call', handoff:'Handoff with context', approval:'Person approves', chat:'Group chat turn', loop:'Learns and repeats'};
var HO_IQ = {'Work IQ':'work', 'Fabric IQ':'fabric', 'Foundry IQ':'foundry', 'Web IQ':'web'};
var HO_LOOP = '<svg width="14" height="14" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15.5 7.5A6 6 0 004.6 6.2M4.5 12.5a6 6 0 0010.9 1.3"/><path d="M4.3 2.8v3.6h3.6M15.7 17.2v-3.6h-3.6"/></svg>';
var HOW = null, HORE = null;
function hoCol(e){ return e.iq ? IQC[e.iq] : ({approval:'#C27C0E', loop:'#7B5CD6', action:'#1b1a19', chat:'#8764B8'}[e.kind] || '#5B6B7B'); }
function hoNodes(){ var N = {}; (((D.workflow||{}).nodes)||[]).forEach(function(n){ N[n.id] = n; }); return N; }
/* who a handoff can name: every agent, and every person in the workflow, by full name or first name */
function hoWho(){ if (HOW) return HOW; var L = [], N = hoNodes(), P = ((D.meta||{}).persona)||{}, ppl = [];
  AG.forEach(function(a){ L.push({t:a.name, id:a.id, name:a.name, p:false}); });
  Object.keys(N).forEach(function(k){ if (N[k].kind==='person' && N[k].label) ppl.push({id:k, name:N[k].label}); });
  if (P.name && !ppl.some(function(x){ return x.name===P.name; })){ var hit = ppl.filter(function(x){ return x.name.indexOf(P.name)>=0 || P.name.indexOf(x.name)>=0; })[0]; ppl.push({id:hit ? hit.id : 'persona', name:P.name}); }
  ppl.forEach(function(x){ L.push({t:x.name, id:x.id, name:x.name, p:true}); var f = x.name.split(/\s+/)[0];
    if (f.length>=3 && f!==x.name && /^[A-Z]/.test(f) && !AG.some(function(a){ return a.name.split(/\s+/)[0]===f; }) && !L.some(function(y){ return y.t===f; })) L.push({t:f, id:x.id, name:x.name, p:true}); });
  L.sort(function(a, b){ return b.t.length - a.t.length; }); return (HOW = L); }
function hoRe(){ if (HORE) return HORE; var W = hoWho().map(function(w){ return w.t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
  return (HORE = new RegExp('(\\([^()]*\\b(?:Work|Fabric|Foundry|Web) IQ\\b[^()]*\\))|('+(W.length ? W.join('|') : '(?!)')+')|\\b((?:Work|Fabric|Foundry|Web) IQ)\\b', 'g')); }
function hoIq(k){ return '<span class="rx-pb '+esc(k)+'"><i></i>'+esc(IQN[k]||k)+'</span>'; }
function hoMen(w, live, ps){ var t = live ? 'button' : 'span';
  return '<'+t+(live ? ' type="button" data-ho-go="'+esc(w.p ? 'hitl' : w.id)+'"' : '')+' class="ho-men'+(w.p?' p':'')+(ps?' ps':'')+'" title="'+esc((w.p ? 'Waits for ' : 'Hands off to ')+w.name)+'"><i>'+esc(initials(w.name))+'</i>@'+esc(w.t)+'</'+t+'>'; }
/* the text of a handoff, with every agent or person it names as a mention and every IQ as a chip */
function hoText(s, seen, live){ s = String(s||''); var re = hoRe(), W = hoWho(), out = '', last = 0, m; re.lastIndex = 0;
  var txt = function(x){ return esc(x).replace(/\s*(?:\u2192|-&gt;)\s*/g, ' <span class="ho-ar">\u2192</span> '); };
  while ((m = re.exec(s))){ var i = m.index, t = m[0]; if (!t){ re.lastIndex++; continue; }
    if (m[2] && (/[A-Za-z0-9]/.test(s.charAt(i-1)) || /[A-Za-z0-9]/.test(s.charAt(i+t.length)))) continue;
    out += txt(s.slice(last, i));
    if (m[1]) out += '<span class="ho-ctx">'+m[1].slice(1, -1).split(/\s*,\s*|\s+and\s+/).filter(function(p){ return p.trim(); }).map(function(p){ p = p.trim(); return HO_IQ[p] ? hoIq(HO_IQ[p]) : '<span class="ho-tag">'+esc(p)+'</span>'; }).join('')+'</span>';
    else if (m[2]){ var w = W.filter(function(x){ return x.t===t; })[0]; seen[w.id] = 1; out += hoMen(w, live, /^['\u2019]s\b/.test(s.slice(i + t.length))); }
    else out += hoIq(HO_IQ[t]);
    last = i + t.length; }
  return out + txt(s.slice(last)); }
function hoBody(s, seen, live){ s = String(s||''); var m = /\s*(?:\u2192|->)\s*/.exec(s);
  if (!m || !m.index) return '<span class="ho-nx">'+hoText(m ? s.slice(m[0].length) : s, seen, live)+'</span>';
  return '<span class="ho-what">'+hoText(s.slice(0, m.index), seen, live)+'</span><span class="ho-arw">'+ARROW+'</span><span class="ho-nx">'+hoText(s.slice(m.index + m[0].length), seen, live)+'</span>'; }
/* the workflow edges that leave this agent for another agent or a person (actions on systems are not handoffs) */
function hoEdges(a){ var N = hoNodes(); return (((D.workflow||{}).edges)||[]).filter(function(e){ return e.from===a.id && e.kind!=='action'; }).map(function(e){ var b = agent(e.to), n = N[e.to];
  return b ? {e:e, id:b.id, name:b.name, p:false} : ((n && n.kind==='person') ? {e:e, id:n.id, name:n.label||n.id, p:true} : null); }).filter(Boolean); }
var HO_IN = 650;
function handoffHTML(a){ if (!a.handoff) return ''; var run = R(), E = hoEdges(a), seen = {}, body = hoBody(a.handoff, seen, true), kinds = [];
  E.forEach(function(x){ var k = HO_KIND[x.e.kind||'handoff']; if (k && kinds.indexOf(k)<0) kinds.push(k); });
  var more = E.filter(function(x){ return !seen[x.id]; }), k0 = E.length ? (E[0].e.kind||'handoff') : '';
  var at = run.hoAt || (run.hoAt = {}), now = Date.now(); if (!at[a.id]) at[a.id] = S.skip ? -1 : now;
  var gone = at[a.id] < 0 ? 1e9 : now - at[a.id], fx = gone < HO_IN + 900;
  var ic = k0==='approval' ? GATE_SVG : (k0==='loop' ? HO_LOOP : (k0==='chat' ? CHAT_SVG : ARROW));
  return '<div class="handoff ho'+(fx?' fx':'')+'" data-ho="'+esc(a.id)+'" style="--hc:'+(E.length ? hoCol(E[0].e) : 'var(--brand)')+(fx?';--hod:'+(HO_IN - gone)+'ms':'')+'">'+
    '<span class="ho-ic">'+ic+'</span><div class="ho-b">'+(kinds.length ? '<div class="ho-k">'+esc(kinds.join(' \u00b7 '))+'</div>' : '')+'<div class="ho-t">'+body+'</div>'+
    more.slice(0, 4).map(function(x){ return '<div class="ho-x"><span class="ho-xi">'+(x.e.kind==='loop' ? '\u21bb' : '+')+'</span>'+hoMen({t:x.name, id:x.id, name:x.name, p:x.p}, true)+(x.e.label ? '<span class="ho-xl">'+esc(x.e.label)+'</span>' : '')+(x.e.iq ? hoIq(x.e.iq) : '')+'</div>'; }).join('')+
    (more.length > 4 ? '<div class="ho-x"><span class="ho-xi">+</span><span class="ho-xl">'+(more.length-4)+' more in How it works</span></div>' : '')+'</div></div>'; }
/* select a mention to bring that agent's card (or the decision) into view */
document.addEventListener('click', function(e){ var b = e.target && e.target.closest ? e.target.closest('[data-ho-go]') : null; if (!b) return;
  var id = b.getAttribute('data-ho-go'), el = id==='hitl' ? $('#stream [data-tour="hitl"]') : $('#card-'+id); if (!el) return;
  if (el.scrollIntoView) el.scrollIntoView({block:'center', behavior:'smooth'}); el.classList.remove('ho-hit'); void el.offsetWidth; el.classList.add('ho-hit'); setTimeout(function(){ el.classList.remove('ho-hit'); }, 1500); });

/* ---------- console: point to a toolbox to see what it holds, as on How it works ---------- */
function tbById(id){ return (((D.architecture||{}).toolboxes)||[]).filter(function(x){ return x.id===id; })[0] || null; }
function tbChip(id){ var t = tbById(id); if (!t) return '<span class="tbx">'+esc(tbName(id))+'</span>';
  return '<button type="button" class="tbx tbh" data-tbh="'+esc(id)+'" aria-label="'+esc(t.name)+', show what this toolbox holds">'+esc(t.name)+'</button>'; }
function tbPopHTML(t){ var tools = t.tools||[], sk = t.skills||[], more = (t.total && t.total>tools.length) ? t.total : 0, I = (typeof I8!=='undefined' && I8) || {};
  var users = AG.filter(function(a){ return (a.toolboxes||[]).indexOf(t.id)>=0; }), gov = [['auth','Sign-in',t.auth],['ver','Version',t.version],['guard','Guardrails',t.guardrail]].filter(function(x){ return x[2]; });
  return '<div class="tbp-h"><span class="tb8ic">'+(I.box||TB_ICO)+'</span><div><b>'+esc(t.name)+'</b>'+(t.scope?'<em>'+esc(t.scope)+'</em>':'')+'</div></div>'+
    '<div class="tbp-b"><h6>'+tools.length+' tool'+(tools.length===1?'':'s')+(more ? ' here \u00b7 '+more+' in all, found by tool search' : '')+'</h6>'+tools.slice(0, 10).map(igTbxTool8).join('')+(tools.length > 10 ? '<p class="tbp-m">And '+(tools.length-10)+' more</p>' : '')+
    (sk.length ? '<h6>'+sk.length+' skill'+(sk.length===1?'':'s')+'</h6>'+sk.slice(0, 4).map(function(s){ return '<div class="tb8r tbp-sk"><span class="tbp-si">'+(I.skill||'')+'</span><span>'+esc(s.name)+'</span>'+(s.v ? '<em>version '+esc(s.v)+'</em>' : '')+'</div>'; }).join('') : '')+'</div>'+
    (users.length ? '<div class="tbp-u"><h6>Used on this '+esc(RN())+' by</h6><div>'+users.map(function(a){ return '<span><i>'+esc(initials(a.name))+'</i>'+esc(a.name)+'</span>'; }).join('')+'</div></div>' : '')+
    (gov.length ? '<div class="tb8g">'+gov.map(function(x){ return '<span>'+(I[x[0]]||'')+'<b>'+esc(x[1])+'</b><em>'+esc(x[2])+'</em></span>'; }).join('')+'</div>' : ''); }
var TBP = {el:null, on:null, t:0};
function tbPopHide(now){ clearTimeout(TBP.t); var go = function(){ if (TBP.el) TBP.el.classList.remove('show'); if (TBP.on){ TBP.on.classList.remove('on'); TBP.on.removeAttribute('aria-describedby'); } TBP.on = null; };
  if (now) go(); else TBP.t = setTimeout(go, 120); }
function tbPopShow(b){ var t = tbById(b.getAttribute('data-tbh')); if (!t) return; clearTimeout(TBP.t);
  var e = TBP.el; if (!e){ e = TBP.el = document.createElement('div'); e.id = 'tbpop'; e.className = 'tbpop'; e.setAttribute('role', 'tooltip'); document.body.appendChild(e); }
  if (TBP.on!==b){ if (TBP.on){ TBP.on.classList.remove('on'); TBP.on.removeAttribute('aria-describedby'); } e.innerHTML = tbPopHTML(t); TBP.on = b; b.classList.add('on'); b.setAttribute('aria-describedby', 'tbpop'); }
  e.classList.add('show'); tbPopPlace(b); }
/* beside the left pane when it fits (the pointer marks the toolbox), else beside the chip, else below it */
function tbPopPlace(b){ var e = TBP.el; if (!e) return; var r = b.getBoundingClientRect(), pane = b.closest ? b.closest('#wsleft') : null, ar = pane ? pane.getBoundingClientRect() : r, w = e.offsetWidth, h = e.offsetHeight, m = 10, left, top, side = 'b';
  if (innerWidth - ar.right - m >= w + 8){ left = ar.right + m; side = 'r'; } else if (r.left - m >= w + 8){ left = r.left - w - m; side = 'l'; }
  if (side==='b'){ left = Math.min(Math.max(8, r.left), innerWidth - w - 8); top = r.bottom + 8; if (top + h > innerHeight - 8) top = Math.max(8, r.top - h - 8); }
  else top = Math.min(Math.max(8, r.top - 14), innerHeight - h - 8);
  top = Math.max(8, top); e.setAttribute('data-side', side); e.style.setProperty('--ay', Math.round(Math.min(Math.max(16, r.top + r.height/2 - top), h - 16))+'px');
  e.style.left = Math.round(left)+'px'; e.style.top = Math.round(top)+'px'; }
function tbOf(e){ return e.target && e.target.closest ? e.target.closest('[data-tbh]') : null; }
document.addEventListener('mouseover', function(e){ var b = tbOf(e); if (b) tbPopShow(b); else if (TBP.on && !TBP.on.isConnected) tbPopHide(true); });
document.addEventListener('mouseout', function(e){ var b = tbOf(e); if (b && !(e.relatedTarget && b.contains(e.relatedTarget))) tbPopHide(); });
document.addEventListener('focusin', function(e){ var b = tbOf(e); if (b) tbPopShow(b); });
document.addEventListener('focusout', function(e){ if (tbOf(e)) tbPopHide(); });
document.addEventListener('click', function(e){ var b = tbOf(e); if (b) tbPopShow(b); else if (TBP.on) tbPopHide(true); }, true);
document.addEventListener('keydown', function(e){ if (e.key==='Escape' && TBP.on){ tbPopHide(true); e.stopPropagation(); } }, true);
window.addEventListener('scroll', function(){ if (!TBP.on) return; var r = TBP.on.isConnected ? TBP.on.getBoundingClientRect() : null;
  if (!r || !r.width || r.bottom < 0 || r.top > innerHeight) tbPopHide(true); else tbPopPlace(TBP.on); }, true);
var SHIELD = '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M10 2l6.5 2.6v4.7c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V4.6z"/><path d="M7 10l2.2 2.2L13.3 8" stroke-linecap="round"/></svg>';
function guardHTML(a){
  var G = SC.guardrail; if (!G || G.afterAgent!==a.id || R().agentState[a.id]!=='done') return '';
  return '<div class="guard'+(S.fresh.guard?'':' nofx')+'" data-tour="guardrail" role="status"><div class="gh">'+SHIELD+'<b>'+esc(G.title||'Safety check')+'</b><span class="gtag">Checked before the agent acted</span></div><div class="gt">'+esc(G.text)+'</div>'+(G.tech?'<div class="gk">'+esc(G.tech)+'</div>':'')+'<button class="srcl" data-go="trust">See the trust controls</button></div>';
}
function hitlHTML(){
  var run = R(); var H = SC.hitl;
  var rec2 = run.revision>1 && H.reviseRecommendation ? H.reviseRecommendation : H.recommendation;
  var h = '<div class="hitl" data-tour="hitl"><h3>'+GATE_SVG+' '+esc(H.title)+'</h3><div style="font-size:13px">'+esc(H.summary)+'</div><div class="rec"><b>Recommendation'+(run.revision>1?' (revised)':'')+':</b> '+esc(rec2)+'</div>';
  if (!run.decision || run.decision==='revise'){
    h += '<div class="acts">'+H.options.filter(function(o){ return !(run.decision==='revise' && o.id==='revise'); }).map(function(o){ return '<button class="btn '+(o.id==='approve'?'ok':o.id==='reject'?'no':'')+'" data-dec="'+o.id+'">'+esc(o.label)+'</button>'; }).join('')+'</div>';
    if (run.decision==='revise'){ var rv = H.options.filter(function(o){return o.id==='revise';})[0]; h += '<div class="res" style="color:var(--warn)">'+esc(rv?rv.result:'Plan revised.')+'</div>'; }
  } else {
    var o = H.options.filter(function(x){return x.id===run.decision;})[0];
    h += '<div class="res" style="color:'+(run.decision==='approve'?'var(--good)':'var(--bad)')+'">'+(run.decision==='approve'?'✓ Approved by '+esc((D.meta.persona||{}).name||'reviewer')+'. ':'✕ ')+esc(o?o.result:'')+'</div>';
  }
  return h + '</div>';
}
function execHTMLX(){ var E = SC.execute, items = (R().revision>1 && E.reviseItems) ? E.reviseItems : E.items; return '<div class="excard'+(S.fresh.exec?'':' nofx')+'" data-tour="execute"><h3>'+esc(E.title)+'</h3><ul class="exl">'+items.map(function(it){ return '<li><span>'+esc(it.text)+'</span><span class="st good">'+esc(it.status)+'</span></li>'; }).join('')+'</ul></div>'; }
function monHTML(){ var M = SC.monitor; var k = D.kpis.filter(function(x){return x.id===M.kpiUpdate.kpiId;})[0];
  return '<div class="moncard'+(S.fresh.mon?'':' nofx')+'" data-tour="monitor"><h3>'+esc(M.title)+'</h3><div style="font-size:13px;margin-bottom:6px">'+esc(M.summary)+'</div>'+(k?'<div class="note" style="margin-bottom:6px">Dashboard updated: <b>'+esc(k.label)+'</b> '+esc(k.value)+' → <b>'+esc(M.kpiUpdate.value)+'</b> ('+esc(M.kpiUpdate.delta)+')</div>':'')+
  '<table class="trk"><thead><tr><th>Action</th><th>Owner</th><th>Due</th><th>Status</th></tr></thead><tbody>'+M.tracker.map(function(t){ return '<tr><td>'+esc(t.item)+'</td><td>'+esc(t.owner)+'</td><td>'+esc(t.due)+'</td><td><span class="st '+(/done|complete|sent|submitted|approved|resolved|closed|confirmed|posted|filed|issued|paid|cleared|scheduled|signed/i.test(t.status)?'good':'warn')+'">'+esc(t.status)+'</span></td></tr>'; }).join('')+'</tbody></table></div>'; }
function nextHTMLX(){ return '<div class="nextbar" data-tour="nextbar"><b>The work is done. Now show what it is worth, how it runs, how it gets better and cheaper, and where people use it.</b><button class="btn" data-go="impact">See the impact</button><button class="btn" data-go="arch">How it works · '+esc(PN)+'</button><button class="btn" data-go="opt">Optimize with Agent Optimizer</button>'+xpNextBtn('Open in Microsoft Copilot')+'<button class="btn" data-go="src">Sources</button></div>'; }
var LEDGER_SVG = '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><rect x="3.5" y="2.5" width="13" height="15" rx="2"/><path d="M7 7h6M7 10.5h6M7 14h3.5"/></svg>';
var CHAT_SVG = '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true"><path d="M3 4.5h10a1.5 1.5 0 011.5 1.5v5A1.5 1.5 0 0113 12.5H8l-3.5 3v-3H3A1.5 1.5 0 011.5 11V6A1.5 1.5 0 013 4.5z"/><path d="M15.5 8H17a1.5 1.5 0 011.5 1.5v4A1.5 1.5 0 0117 15h-.5v2.5L13.5 15H10"/></svg>';
function patLine(){ var O = SC.orchestration||{}; if (!O.pattern) return ''; var sg = patSegs();
  return '<div class="patl"><span class="patn">'+esc(PATN[O.pattern]||O.pattern)+'</span>'+(sg.length ? sg.map(function(s, i){ return '<i>'+(i?'→ ':'')+esc(s.label||PATN[s.pattern]||s.pattern)+'</i>'; }).join('') : '<em>'+esc(PATD[O.pattern]||'')+'</em>')+'</div>'; }
function segBannerHTML(a, seen){ var i = patSeg(a), sg = patSegs(); if (i<0 || seen[i] || sg.length<2) return ''; seen[i] = 1; var s = sg[i];
  return '<div class="segb"><span class="segn">Part '+(i+1)+' of '+sg.length+' · '+esc(PATN[s.pattern]||s.pattern)+'</span><b>'+esc(s.label||PATN[s.pattern]||s.pattern)+'</b><em>'+esc(s.why||PATD[s.pattern]||'')+'</em></div>'; }
function chatHTML(w){ var run = R(), key = w.ids.join('-'), live = (run.chats||[]).filter(function(c){ return c.ids.join('-')===key; })[0], O = SC.orchestration||{};
  var si = patSeg(agent(w.ids[0])), sg = si>=0 ? patSegs()[si] : (O.groupChat||{}), mod = agent(sg.moderator || (O.groupChat||{}).moderator || '');
  var done = w.ids.every(function(id){ return run.agentState[id]==='done'; }), sp = live && live.speaker, ms = w.ids.map(agent);
  var st = done ? 'Agreed after '+((live && live.rounds) || Math.max.apply(null, ms.map(function(a){ return (a.findings||[]).length; })))+' rounds' : (live && live.round ? 'Round '+live.round+' of '+live.rounds+(sp ? ' · '+esc(agent(sp).name)+' is speaking' : '') : 'Taking turns');
  var h = '<div class="gchat'+(done?' done':'')+(live && !live.shown ? ' rise' : '')+'" id="gc-'+esc(key)+'" data-tour="groupchat"><div class="gch"><span class="gcic">'+CHAT_SVG+'</span><div><b>Group chat · '+ms.length+' agents in one thread</b><span>'+st+' · '+(mod ? 'moderated by '+esc(mod.name) : 'a moderator picks who speaks next')+'</span></div><div class="gcav">'+
    ms.map(function(a){ return '<i class="'+(a.id===sp?'sp':'')+'" style="background:'+RTC[a.runtime]+'" title="'+esc(a.name)+'">'+esc(initials(a.name))+'</i>'; }).join('')+'</div></div>'+
    (done && (sg.outcome || (O.groupChat||{}).outcome) ? '<div class="gco">'+esc(sg.outcome || O.groupChat.outcome)+'</div>' : '')+'<div class="gcb">';
  ms.forEach(function(a){ var c = agentCardHTML(a); if (a.id===sp) c = c.replace('class="acard', 'class="acard speaking'); h += c + guardHTML(a); });
  if (live) live.shown = true;
  return h + '</div></div>'; }
function ledgerHTML(){ var O = SC.orchestration||{}, mag = AG.filter(function(a){ return patOf(a)==='magentic'; }); if (!mag.length) return '';
  var run = R(), mgr = agent(O.coordinator) || mag[0], si = patSeg(mag[0]), sg = si>=0 ? patSegs()[si] : {}, facts = sg.ledger || O.ledger || [];
  var items = mag.filter(function(a){ return a.id!==mgr.id; }); if (!items.length) items = mag;
  var nd = items.filter(function(a){ return run.agentState[a.id]==='done'; }).length, rise = !run.ledgerShown; run.ledgerShown = true;
  return '<div class="ledger'+(nd===items.length?' done':'')+(rise?' rise':'')+'" data-tour="ledger"><div class="ldh"><span class="ldic">'+LEDGER_SVG+'</span><b>Task ledger</b><span>'+esc(mgr.name)+' plans, delegates, checks progress and re-plans · '+nd+' of '+items.length+' done</span></div>'+
    '<ol class="ldl">'+items.map(function(a){ var s = run.agentState[a.id]; return '<li class="'+(s==='done'?'done':(s==='run'?'doing':'todo'))+'" title="'+esc(s==='done' && a.workProduct ? 'Returned: '+a.workProduct.title : a.role)+'"><span class="ldi">'+(s==='done'?'✓':(s==='run'?'<span class="spin"></span>':''))+'</span>'+esc(a.name)+'</li>'; }).join('')+'</ol>'+
    (facts.length ? '<div class="ldf" title="'+esc(facts.join('\n'))+'"><em>Facts and plan</em>'+esc(facts.join(' · '))+'</div>' : '')+'</div>'; }
function renderStreamX(){
  var run = R(); var h = '';
  if (!run.started){ h = '<div class="pane" style="text-align:center;padding:30px"><div style="font-size:15px;font-weight:700;margin-bottom:6px">'+esc(agPlat())+(AG.length===1?' is':' are')+' ready for '+esc(SC.recordId)+'</div><div style="color:var(--ink3);margin-bottom:12px">They will investigate, develop alternatives and coordinate, then ask for your decision before they act.</div>'+patLine()+'<button class="btn primary" id="runbtn">'+esc(SC.launchLabel)+'</button></div>'; }
  else {
    h += runClkHTML() + ledgerHTML();
    var segSeen = {}, chatDone = {};
    var cardsFor = function(test){ AG.forEach(function(a){ if (!run.agentState[a.id] || !test(a)) return; var w = patChatOf(a.id);
      if (w){ var key = w.ids.join('-'); if (chatDone[key]) return; chatDone[key] = 1; h += segBannerHTML(a, segSeen) + chatHTML(w); return; }
      h += segBannerHTML(a, segSeen) + agentCardHTML(a) + guardHTML(a); }); };
    cardsFor(function(a){ return a.stage!=='executes' && a.stage!=='monitors'; });
    if (run.stageIdx>=3) h += hitlHTML();
    cardsFor(function(a){ return a.stage==='executes'; });
    if (run.executed) h += execHTML();
    cardsFor(function(a){ return a.stage==='monitors'; });
    if (run.monitored) h += monHTML();
    if (run.done || run.stopped) h += run.stopped ? '<div class="nextbar"><b>No changes were made. Reset the scenario to run it again.</b><button class="btn" id="rs2">Reset scenario</button></div>' : nextHTML();
  }
  var el = $('#stream'); el.innerHTML = h;
  $$('#stream .nofx').forEach(function(x){ x.style.animation='none'; });
  if ($('#runbtn')) $('#runbtn').onclick = function(){ runScenario(); };
  if ($('#rs2')) $('#rs2').onclick = function(){ resetScenario(true); };
  $$('#stream [data-dec]').forEach(function(b){ b.onclick = function(){ decide(b.getAttribute('data-dec')); }; });
  $$('#stream [data-src]').forEach(function(b){ b.onclick = function(){ openKnowledge(b.getAttribute('data-src').split(',')); }; });
  $$('#stream [data-go]').forEach(function(b){ b.onclick = function(){ var g = b.getAttribute('data-go'); if (g==='arch') openArch(archTabs()[0].k); else if (g==='impact') openImpact(); else if (g==='trust'){ openArch('platform'); litTargets(['foundation']); var fe = $('#archb [data-arch="foundation"]'), fd = fe && fe.querySelector('details'); if (fd) fd.open = true; if (fe && fe.scrollIntoView) fe.scrollIntoView({block:'center'}); } else if (g==='opt') openOpt(); else if (g==='m365') openM365(); else openKnowledge(); }; });
  S.fresh = {};
}
function scrollStream(){ var el = $('#stream'); if (el) el.scrollTop = el.scrollHeight; }
function stageAgents(k){ return AG.filter(function(a){ return a.stage===k; }); }
async function runScenario(){
  var run = R(); if (run.running) return; run.started = true; run.running = true; var tok = ++S.token;
  if ($('#tblwrap')) renderQueue();
  var order = ['investigates','alternatives','coordinates'];
  for (var i=0;i<order.length;i++){ var ok = await runStage(order[i], tok); if (!ok) return; }
  run.stageIdx = 3; run.running = false; S.skip = false; renderStepper(); renderStream(); scrollStream(); refreshChatCtx();
}
async function decide(d){
  var run = R(); if (run.running || !run.started || run.stageIdx!==3 || run.stopped || run.done) return;
  if (['approve','revise','reject'].indexOf(d)<0) return;
  if (d==='revise'){ run.decision = 'revise'; run.revision++; $('#revchip') && ($('#revchip').textContent = 'Revision '+run.revision); renderStream(); scrollStream(); addSys('Plan revised. The earlier approval request was withdrawn. Revision '+run.revision+'.'); refreshChatCtx(); return; }
  if (d==='reject'){ run.decision = 'reject'; run.stopped = true; renderStepper(); renderStream(); scrollStream(); addSys('Plan rejected. No changes were made.'); return; }
  run.decision = 'approve'; run.running = true; var tok = ++S.token; renderStepper(); renderStream();
  var ok = await runStage('executes', tok); if (!ok) return;
  run.executed = true; S.fresh.exec = 1; renderStream(); scrollStream(); await sleep(600, tok); if (tok!==S.token) return;
  ok = await runStage('monitors', tok); if (!ok) return;
  run.monitored = true; S.fresh.mon = 1; S.kpi = SC.monitor.kpiUpdate; run.done = true; run.stageIdx = 6; run.running = false; S.skip = false;
  renderStepper(); renderStream(); scrollStream(); refreshWsRecord(); refreshChatCtx(); var mons = stageAgents('monitors');
  addSys(SC.monitor.chatNote || (mons.length ? 'Monitoring is on: '+mons.map(function(a){ return a.name; }).join(' and ')+(mons.length===1 ? ' keeps watching and flags' : ' keep watching and flag')+' anything that changes.' : 'The tracker is set: anything still open is flagged for the team.'));
}
function skipAnim(){ S.skip = true; }
function fastForward(target){
  // complete state up to a target synchronously (used by the tour)
  var run = R(); run.started = true; S.token++; run.running = false; S.skip = false;
  var need = {investigates:0, alternatives:1, coordinates:2, decision:3, executes:4, monitors:5, done:6}[target];
  ['investigates','alternatives','coordinates'].forEach(function(k, i){ if (i<=need) stageAgents(k).forEach(function(a){ run.agentState[a.id]='done'; run.findings[a.id]=a.findings.length; }); });
  run.stageIdx = Math.max(run.stageIdx, Math.min(need, 3));
  if (need>=4){ run.decision = 'approve'; stageAgents('executes').forEach(function(a){ run.agentState[a.id]='done'; run.findings[a.id]=a.findings.length; }); run.executed = true; run.stageIdx = 4; }
  if (need>=5){ stageAgents('monitors').forEach(function(a){ run.agentState[a.id]='done'; run.findings[a.id]=a.findings.length; }); run.monitored = true; run.done = true; run.stageIdx = 6; S.kpi = SC.monitor.kpiUpdate; }
  renderRoster(); renderStepper(); renderStream(); refreshWsRecord(); refreshChatCtx();
}

/* ---------- chat ---------- */
function chatArr(){ if (!S.chats[S.selected]) S.chats[S.selected] = [{role:'a', text:D.chat.greeting, by:D.chat.agentName}]; return S.chats[S.selected]; }
function renderChat(){
  var a0 = AG.filter(function(a){ return a.name===D.chat.agentName; })[0];
  $('#chat').innerHTML = '<div class="chh"><div class="nm"><span class="av" style="width:26px;height:26px;font-size:10px;border-radius:7px">'+esc(initials(D.chat.agentName))+'</span>'+esc(D.chat.agentName)+(a0?rtChip(a0.runtime):'')+'</div><div class="ctx" id="chctx"></div></div><div class="msgs" id="msgs" aria-live="polite"></div><div class="sugg" id="sugg"></div><form class="cin" id="cin"><input id="cq" placeholder="Ask about this '+RN()+'…" aria-label="Ask the agents"><button class="btn primary sm">Send</button></form>';
  refreshChatCtx(); renderMsgs();
  $('#sugg').innerHTML = D.chat.prompts.map(function(p, i){ return '<button class="chip" data-p="'+i+'">'+esc(p.q)+'</button>'; }).join('');
  $$('#sugg [data-p]').forEach(function(b){ b.onclick = function(){ ask(D.chat.prompts[+b.getAttribute('data-p')].q); }; });
  $('#cin').onsubmit = function(e){ e.preventDefault(); var q = $('#cq').value.trim(); if (q){ $('#cq').value=''; ask(q); } };
}
function refreshChatCtx(){ var run = R(); var n = AG.filter(function(a){ return run.agentState[a.id]==='done'; }).length; if ($('#chctx')) $('#chctx').textContent = 'About '+S.selected+' · Revision '+run.revision+' · '+n+' of '+AG.length+' agents finished'+(run.decision==='approve'?' · plan approved':''); }
function renderMsgs(){
  var arr = chatArr();
  $('#msgs').innerHTML = arr.map(function(m){
    if (m.role==='u') return '<div class="m u">'+esc(m.text)+'</div>';
    if (m.role==='sys') return '<div class="m sys">'+esc(m.text)+'</div>';
    if (m.role==='typing') return '<div class="m a"><span class="typing"><span></span><span></span><span></span></span></div>';
    return '<div class="m a"><div class="by">'+esc(m.by||D.chat.agentName)+'</div>'+esc(m.text)+(m.sources&&m.sources.length?'<div><button class="srcl" data-src="'+esc(m.sources.join(','))+'">Sources ('+m.sources.length+')</button></div>':'')+'</div>';
  }).join('');
  $$('#msgs [data-src]').forEach(function(b){ b.onclick = function(){ openKnowledge(b.getAttribute('data-src').split(',')); }; });
  $('#msgs').scrollTop = $('#msgs').scrollHeight;
}
function addSys(t){ chatArr().push({role:'sys', text:t}); if ($('#msgs')) renderMsgs(); }
function match(q){
  var ql = q.toLowerCase(); var best = null, bs = 0;
  D.chat.prompts.forEach(function(p){ var w = p.q.toLowerCase().split(/\W+/).filter(function(x){ return x.length>3; }); var s = w.filter(function(x){ return ql.indexOf(x)>=0; }).length / Math.max(1, w.length); if (s>bs){ bs=s; best=p; } });
  return bs>=0.34 ? best : null;
}
function ask(q){
  var arr = chatArr(); arr.push({role:'u', text:q}); arr.push({role:'typing'}); renderMsgs();
  var r = rec(S.selected); var p = r.scenario ? match(q) : null;
  setTimeout(function(){ arr.pop();
    if (!r.scenario) arr.push({role:'a', text:'In this demo the agents are prepared for '+SC.recordId+'. Open that record to ask about its findings.', by:D.chat.agentName});
    else if (p) arr.push({role:'a', text:p.a, sources:p.sources, by:p.by||D.chat.agentName});
    else arr.push({role:'a', text:D.chat.fallback, by:D.chat.agentName});
    renderMsgs(); }, S.skip?50:900);
}

/* ---------- knowledge popup ---------- */
var kpTab = 'refs';
function openKnowledge(filter){
  var K = SC.knowledge; var ids = (filter && filter.length) ? filter : (K.sourceIds||D.sources.map(function(s){return s.id;}));
  var order = ids.concat(D.sources.map(function(s){return s.id;}).filter(function(i){ return ids.indexOf(i)<0; }));
  var left = '<div class="kpl"><div style="font-size:11.5px;color:var(--ink3);font-weight:700;text-transform:uppercase;letter-spacing:.4px">How the agents built this answer</div><div class="q" style="margin-top:6px">Question: <b>'+esc(K.question)+'</b></div><table class="kt"><thead><tr><th style="width:120px">IQ</th><th>What it found</th><th>Why it matters</th></tr></thead><tbody>'+
    K.rows.map(function(r){ return '<tr><td>'+iqChip(r.iq)+'</td><td>'+esc(r.found)+'</td><td>'+esc(r.why)+'</td></tr>'; }).join('')+'</tbody></table><div class="comb"><b>Combined answer</b>'+esc(K.combined)+'</div></div>';
  var right = '<div class="srcp" data-tour="sources"><h3>Sources</h3><div class="pills"><button class="pill'+(kpTab==='refs'?' on':'')+'" data-kt="refs">References</button><button class="pill'+(kpTab==='cust'?' on':'')+'" data-kt="cust">Customization</button></div><div id="kpbody"></div><div class="simf">Illustrative sources, shown for demo purposes. Public web pages, where listed, are real.</div></div>';
  $('#kpb').innerHTML = '<div class="kpgrid">'+left+right+'</div>';
  function body(){
    if (kpTab==='refs'){
      $('#kpbody').innerHTML = '<div class="cith">Citations</div>'+order.map(function(id){ var s = src(id); if (!s) return ''; var hl = filter && filter.indexOf(id)>=0;
        return '<div class="cit'+(hl?' hl':'')+'"><span class="ic" style="background:'+IQC[s.iq]+'">'+IQG[s.iq]+'</span><div><div class="ct">'+esc(s.title)+'</div><div class="cd">'+esc(IQN[s.iq])+' · '+esc(s.detail)+'</div>'+(s.iq==='web'?'<div class="cd">'+esc(s.domain||'')+(s.retrieved?' · retrieved '+esc(s.retrieved):'')+(s.illustrative?' · <span class="illus">Illustrative source</span>':(s.url?' · <a href="'+esc(s.url)+'" target="_blank" rel="noopener">Open source</a>':''))+'</div>':'')+'</div></div>'; }).join('');
    } else {
      var tb = {}; var md = {}; AG.forEach(function(a){ (a.toolboxes||[]).forEach(function(t){ tb[t]=1; }); md[a.model]=(md[a.model]||[]).concat(a.name); });
      $('#kpbody').innerHTML = '<div class="cust"><div><b>Toolboxes</b>'+Object.keys(tb).map(function(t){ return esc(tbName(t)); }).join(' · ')+'</div><div><b>Models</b>'+Object.keys(md).map(function(m){ return esc(m)+' ('+md[m].length+' agent'+(md[m].length>1?'s':'')+')'; }).join(' · ')+'</div><div><b>Grounding</b>Permission-aware retrieval · citations required · public web only through Web IQ</div><div><b>Human control</b>Changes to records require approval in the toolbox</div><div><b>Signed in as</b>'+esc((D.meta.persona||{}).name||'')+' · agents act on behalf of the user for work content</div></div>';
    }
    $$('#kp [data-kt]').forEach(function(b){ b.onclick = function(){ kpTab = b.getAttribute('data-kt'); $$('#kp [data-kt]').forEach(function(x){ x.classList.toggle('on', x===b); }); body(); }; });
  }
  body(); showModal('kp');
}

/* ---------- How it works (tabbed) ---------- */
var ARCH_TABS = [{k:'platform', l:PT}, {k:'workflow', l:'Agents working together'}, {k:'fabric', l:'Fabric IQ · from models to meaning'}, {k:'foundry', l:'Foundry IQ · knowledge agents can trust'}, {k:'harness', l:'Harness and models'}, {k:'details', l:'Agent details'}];
var FWK = ['Agent Framework','LangGraph','Claude Agent SDK','GitHub Copilot SDK','OpenAI Agents SDK','Your own code'];
var MDLS = [{k:'OpenAI'},{k:'Anthropic'},{k:'MAI', l:'Microsoft MAI'},{k:'Meta'},{k:'Mistral AI'},{k:'xAI'},{k:'DeepSeek'},{k:'Cohere'}];
var RTC = {hosted:'#0B556A', prompt:'#605e5c', 'copilot-studio':'#7A3E9D'};
var PBI_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="8" width="3.4" height="6.5" rx="1" fill="#F2C811"/><rect x="6.3" y="5" width="3.4" height="9.5" rx="1" fill="#E8B10C"/><rect x="11.1" y="1.5" width="3.4" height="13" rx="1" fill="#C99A06"/></svg>';
var FIQ_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1l6 3.5v7L8 15l-6-3.5v-7z" fill="#1FB89A"/><path d="M8 5l3 1.7v3.6L8 12l-3-1.7V6.7z" fill="#fff" opacity=".85"/></svg>';
var OL_ICON = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="8" fill="#0F6CBD"/><path d="M3 10.5c2-1.6 4-1.6 6 0s4 1.6 6 0V13a6 6 0 01-12 0z" fill="#58D3C0"/></svg>';
var SHD_ICON = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 1.5l6 2.5v4.5c0 3.8-2.6 6.4-6 8-3.4-1.6-6-4.2-6-8V4z" fill="#5B3FD0"/><path d="M6 9l2 2 4-4" stroke="#fff" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>';
var HEX_ICON = '<svg width="48" height="48" viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="hxg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3B5BDB"/><stop offset="1" stop-color="#8E44EC"/></linearGradient></defs><path d="M24 3l18 10.5v21L24 45 6 34.5v-21z" fill="url(#hxg)"/><path d="M24 13l9 5.2v10.6L24 34l-9-5.2V18.2z" fill="none" stroke="#fff" stroke-width="3.2" stroke-linejoin="round"/></svg>';
function rtShort(r){ return {hosted:'Hosted agent', prompt:'Prompt agent', 'copilot-studio':'Copilot Studio agent'}[r] || r; }
function fwName(a){ return a.runtime==='hosted' ? (a.framework || 'Agent Framework') : (a.runtime==='prompt' ? 'Configured in Foundry' : 'Copilot Studio'); }
function mdName(k){ var m = ((D.harness||{}).models || MDLS).filter(function(x){ return x.k===k; })[0]; return m ? (m.l||m.k) : k; }
function archTabs(){ return ARCH_TABS.filter(function(t){ return (t.k!=='workflow' || D.workflow) && (t.k!=='fabric' || D.fabricIQ) && (t.k!=='foundry' || D.foundryIQ); }); }
function openArch(tab){
  var tabs = archTabs(); S.archTab = tab || S.archTab || tabs[0].k;
  if (!tabs.some(function(t){ return t.k===S.archTab; })) S.archTab = tabs[0].k;
  $('#archtabs').innerHTML = tabs.map(function(t){ return '<button class="tab'+(S.archTab===t.k?' on':'')+'" data-at="'+t.k+'">'+(typeof igTabLabel==='function' ? igTabLabel(t.l) : esc(t.l))+'</button>'; }).join('');
  $$('#archtabs [data-at]').forEach(function(b){ b.onclick = function(){ openArch(b.getAttribute('data-at')); }; });
  showModal('arch'); S.archStep = -1; S.wfSel = null; S.fqView = 'evolve';
  var body = $('#archb'); body.scrollTop = 0;
  if (S.archTab==='details') renderDetails(); else if (S.archTab==='workflow') renderWorkflow(); else if (S.archTab==='fabric') renderFabric(); else if (S.archTab==='foundry') renderFoundry(); else if (S.archTab==='harness') renderHarness(); else renderPlatform();
  $('#archplay').style.display = playSteps() ? 'flex' : 'none';
  playCaption();
}
function playStepsX(){ if (S.archTab==='platform') return D.architecture.steps; if (S.archTab==='workflow') return D.workflow ? D.workflow.steps : null; if (S.archTab==='fabric') return (D.fabricIQ && D.fabricIQ.query) ? D.fabricIQ.query.steps : null; if (S.archTab==='foundry') return D.foundryIQ ? fqSteps() : null; return null; }
function playCaptionX(){
  var st = playSteps(); if (!st) return; var i = S.archStep, n = st.length;
  var intro = {platform:['Play the request','Walk one request through the platform, step by step ('+n+' steps). Select an agent to light its path.','Play the request'],
               workflow:['Play the handoffs','Watch the agents work together, step by step ('+n+' steps). Select any agent or person to see what it receives and hands off.','Play the handoffs'],
               fabric:['Ask in business terms','Follow one question through the ontology to governed numbers ('+n+' steps).','Ask the question'],
               foundry:['Run the retrieval','Follow one question through Foundry IQ: plan, search every source as the caller, answer with citations, then compare with traditional RAG ('+n+' steps).','Run the retrieval']}[S.archTab];
  if (i<0) $('#archcap').innerHTML = '<b>'+esc(intro[0])+'</b>'+esc(intro[1]);
  else { var s = st[i]; $('#archcap').innerHTML = '<b>Step '+(i+1)+' of '+n+' · '+esc(s.title)+'</b>'+esc(s.caption); }
  if (S.archTab==='platform'){ if (i<0) clearLit(); else litTargets(st[i].targets); }
  if (S.archTab==='workflow'){ wfLight(); wfSide(); }
  if (S.archTab==='fabric') ontoLight();
  if (S.archTab==='foundry') fqLight();
  $('#apPrev').disabled = i<=0; $('#apNext').textContent = i<0 ? intro[2] : (i>=n-1 ? 'Finish' : 'Next');
}
function playMove(d){ var st = playSteps(); if (!st) return; if (d===0) S.archStep = -1; else if (d<0) S.archStep = Math.max(0, S.archStep-1); else { if (S.archStep>=st.length-1) S.archStep = -1; else S.archStep++; } S.wfSel = null; playCaption(); }
function litTargets(t){ $$('#archb [data-arch]').forEach(function(el){ var k = el.getAttribute('data-arch'); var on = t.indexOf(k)>=0 || (k.indexOf('agent:')===0 && t.indexOf('agents')>=0); el.classList.toggle('dim', !on); el.classList.toggle('lit', on); }); }
function clearLit(){ $$('#archb [data-arch]').forEach(function(el){ el.classList.remove('dim','lit'); }); }

/* platform */
var TRUST = [
 {id:'identity', title:'Identity and access', promise:'Every agent has its own ID and only the access it needs.', items:['Microsoft Entra Agent ID for each agent','Least-privilege access, granted per tool','Acts for the signed-in person when it reads work content']},
 {id:'data', title:'Data protection', promise:'Agents see only what people may see, and labels stay with the data.', items:['Permission-aware retrieval in every IQ','Microsoft Purview sensitivity labels and data policies','Row-level security on business data']},
 {id:'safety', title:'Safety and threat protection', promise:'Every step is checked before an agent acts.', items:['Guardrails on prompts, tool calls, tool responses and answers','Checks for instructions hidden in documents, emails and web pages','Threat signals in Microsoft Defender']},
 {id:'oversight', title:'Oversight and governance', promise:'People decide, and every step can be traced.', items:['Approval before any record changes','Tracing, evaluations and the Agent Optimizer in Foundry','Microsoft Agent 365 across every agent']}
];
function trustList(){ var over = {}; ((D.architecture||{}).trust||[]).forEach(function(t){ over[t.id] = t; }); return TRUST.map(function(t){ var o = over[t.id]||{}; return {id:t.id, title:t.title, promise:o.promise||t.promise, items:o.items||t.items, here:o.here||''}; }); }
function renderPlatformX(){
  var A = D.architecture;
  var models = {}; AG.forEach(function(a){ models[mdName(a.model)] = 1; });
  var usedIQ = {}; AG.forEach(function(a){ (a.iq||[]).forEach(function(k){ usedIQ[k]=1; }); });
  var h = '<div class="archw"><div>';
  h += '<div class="lane people" data-arch="channels"><h5>Where people work</h5><div class="chips">'+A.channels.map(function(c){ return '<span class="chn">'+esc(c)+'</span>'; }).join('')+'</div></div>';
  h += '<div class="platform"><div class="pt"><span class="dots"><i style="background:#0078D4"></i><i style="background:#1FB89A"></i><i style="background:#7B5CD6"></i><i style="background:#F2A900"></i></span>'+esc(PB)+'</div>';
  h += '<div class="lane" style="background:#fff;border:1px solid var(--line)"><h5>Agents · Microsoft Foundry Agent Service</h5><div class="chips">'+AG.map(function(a){ return '<div class="ach" data-arch="agent:'+esc(a.id)+'" data-ag="'+esc(a.id)+'"><b>'+esc(a.name)+'</b><div class="bd">'+rtChip(a.runtime)+mdChip(a.model)+'</div><div class="bd"><span class="fwk">'+esc(fwName(a))+'</span>'+(a.iq||[]).map(function(k){ return '<i title="'+IQN[k]+'" style="width:9px;height:9px;border-radius:50%;background:'+IQC[k]+';display:inline-block;margin-top:4px"></i>'; }).join('')+'</div></div>'; }).join('')+'</div>'+
    '<div class="models" data-arch="models"><b>Models in Foundry:</b> <span class="mdl">OpenAI</span><span class="mdl">Anthropic</span><span class="mdl">Microsoft MAI</span><span class="mdl" style="border-style:dashed">10,000+ in the catalog</span><span style="color:var(--ink3)">· each agent uses the model that fits its job ('+esc(Object.keys(models).join(', '))+' in this scenario)</span></div></div>';
  h += '<div class="lane" style="background:#fff;border:1px solid var(--line)"><h5>Context · Foundry Toolboxes holding the IQs</h5><div class="tbxs">'+A.toolboxes.map(function(t){ return '<div class="tbxc" data-arch="toolbox:'+esc(t.id)+'"><div class="tn">'+esc(t.name)+'</div><div class="ts">'+esc(t.scope)+'</div>'+t.tools.map(function(x){ return '<div class="tool '+esc(x.iq||'')+'" title="'+esc(x.desc||'')+'"><span>'+esc(x.name)+'</span>'+(x.approval?'<span class="appr">Approval</span>':(x.iq?'<span style="font-size:10.5px;color:var(--ink3)">'+IQN[x.iq]+'</span>':'<span style="font-size:10.5px;color:var(--ink3)">'+esc(x.kind||'')+'</span>'))+'</div>'; }).join('')+'</div>'; }).join('')+'</div>'+
    '<div class="iqs">'+['work','fabric','foundry','web'].filter(function(k){ return usedIQ[k]; }).map(function(k){ var tg = {work:'How your people work', fabric:'How your business runs', foundry:'What your organization knows', web:'What is happening in the world'}[k]; var extra = (k==='fabric' && D.fabricIQ) ? '<div class="onto">Ontology: '+esc(D.fabricIQ.ontology.name)+'</div>' : ((k==='foundry' && D.foundryIQ) ? '<div class="onto" style="color:#4B2FB8">Knowledge base: '+esc(D.foundryIQ.kb.name)+'</div>' : ''); return '<div class="iqt '+k+'" data-arch="iq:'+k+'"><b>'+IQN[k]+'</b><div class="tg">'+tg+'</div>'+esc(((A.iqSources||{})[k]||[]).join(' · '))+extra+'</div>'; }).join('')+'</div></div>';
  h += '<div class="lane" style="background:#fff;border:1px solid var(--line)" data-arch="foundation"><details class="fnd-d"><summary><h5>Foundation · four trust controls around every step</h5><span class="fnd-sum">'+trustList().map(function(t){ return '<i>'+esc(t.title)+'</i>'; }).join('')+'</span><em class="hw-tgl"><span class="o">Show the controls</span><span class="c">Hide</span></em></summary><div class="trust">'+trustList().map(function(t){ return '<div class="tc"><b>'+esc(t.title)+'</b><div class="tp">'+esc(t.promise)+'</div><ul>'+t.items.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul>'+(t.here?'<div class="th2">'+esc(t.here)+'</div>':'')+'</div>'; }).join('')+'</div><div class="fnd">'+A.foundation.map(function(f){ return '<span>'+esc(f)+'</span>'; }).join('')+'</div></details></div>';
  h += '</div><p class="concept">Conceptual view of how this simulated experience would run. Every agent reaches context only through a toolbox; changes to records require a person\'s approval.</p></div>';
  h += '<div class="a365" data-arch="a365"><b>Agent 365 · alongside</b><div style="font-size:12px;color:var(--ink3);margin-bottom:6px">Observe, govern and secure every agent</div><ul>'+A.agent365.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul></div></div>';
  $('#archb').innerHTML = h;
  $$('#archb [data-ag]').forEach(function(el){ el.onclick = function(){ var a = agent(el.getAttribute('data-ag')); litTargets(['agent:'+a.id].concat((a.toolboxes||[]).map(function(t){return 'toolbox:'+t;})).concat((a.iq||[]).map(function(k){return 'iq:'+k;}))); $('#archcap').innerHTML = '<b>'+esc(a.name)+'</b>'+esc(a.role)+' · '+esc(RTN[a.runtime])+' · '+esc(fwName(a))+' · '+esc(mdName(a.model))+' model · calls '+(a.toolboxes||[]).map(tbName).map(esc).join(' and '); }; });
}

/* details */
function renderDetails(){
  $('#archb').innerHTML = '<div style="padding:14px 16px"><table class="ad"><thead><tr><th>Agent</th><th>Step</th><th>Runtime and why</th><th>Harness</th><th>Model and why</th><th>Toolboxes and tools</th><th>IQ</th></tr></thead><tbody>'+AG.map(function(a){ return '<tr><td><b>'+esc(a.name)+'</b><br><span style="color:var(--ink3)">'+esc(a.role)+'</span></td><td>'+esc(STAGES.filter(function(s){return s.k===a.stage;})[0].l)+'</td><td>'+rtChip(a.runtime)+'<div style="margin-top:4px">'+esc(a.runtimeWhy||'')+'</div></td><td><b>'+esc(fwName(a))+'</b><div style="margin-top:4px">'+esc(a.frameworkWhy||'')+'</div></td><td>'+mdChip(a.model)+'<div style="margin-top:4px">'+esc(a.modelWhy||'')+'</div></td><td>'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span> '; }).join('')+'<div style="margin-top:4px;font-family:Consolas,monospace;font-size:11.5px">'+esc((a.tools||[]).join(', '))+'</div></td><td>'+(a.iq||[]).map(iqChip).join(' ')+'</td></tr>'; }).join('')+'</tbody></table><p class="concept">'+(agHasCS() ? 'The Foundry agents run in Microsoft Foundry Agent Service and the Copilot Studio agents in Copilot Studio; every agent reaches context only through its toolboxes.' : 'Every agent runs in Microsoft Foundry Agent Service and reaches context only through its toolboxes.')+' Conceptual view of a simulated experience.</p></div>';
}

/* agents working together */
function wfNodes(){ return D.workflow.nodes; }
function wfLabelOf(id){ var a = agent(id); if (a) return a.name; var n = wfNodes().filter(function(x){ return x.id===id; })[0]; return n ? (n.label||id) : id; }
function renderWorkflowX(){
  var W = D.workflow;
  var h = '<div class="wfw"><div class="wfintro">'+esc(W.intro||'')+'</div><div class="wfg" id="wfg" data-tour="workflow"></div><div class="wfbot"><div class="wfside" id="wfside"></div><div class="wflegend"><b>Legend</b><span><i class="lg a2a"></i>Agent-to-agent call</span><span><i class="lg"></i>Handoff with context</span>'+((W.edges||[]).some(function(e){ return e.kind==='chat'; })?'<span><i class="lg gchat"></i>Group chat turn</span>':'')+'<span><i class="lg approval"></i>Person approves</span><span><i class="lg action"></i>Approved action through a toolbox</span><span><i class="lg loop"></i>Learns and repeats</span><span class="iqrow">'+
    ['work','fabric','foundry','web'].map(function(k){ return '<span><i class="dot" style="background:'+IQC[k]+'"></i>'+IQN[k]+'</span>'; }).join('')+'</span></div></div></div>';
  $('#archb').innerHTML = h;
  drawWorkflow(); wfSide();
}
/* an edge's kind as a CSS class; "chat" would pick up the record chat panel's .chat styles */
function wfKc(e, d){ var k = e.kind || d; return k==='chat' ? 'gchat' : k; }
function drawWorkflowX(into){
  var W = D.workflow, box = into || $('#wfg'); if (!box) return;
  var width = Math.max(900, box.clientWidth || 1400);
  var cols = 0, rows = 0; W.nodes.forEach(function(n){ cols = Math.max(cols, n.col+1); rows = Math.max(rows, n.row+1); });
  box.style.minWidth = cols > 8 ? (cols * 170)+'px' : '';
  if (cols > 8) width = Math.max(width, cols * 170);
  var byId = {}; W.nodes.forEach(function(n){ byId[n.id] = n; });
  var back = W.edges.some(function(e){ var a = byId[e.from], b = byId[e.to]; return e.kind==='loop' || (a && b && b.col < a.col); });
  var colW = width/cols, rowH = cols > 8 ? 152 : 128, nw = Math.min(190, colW-34), nh = cols > 8 ? 116 : 88, top = 24;
  var height = rows*rowH + top + (back ? 74 : 16);
  var pos = {}, rects = [];
  W.nodes.forEach(function(n){ var cx = colW*n.col + colW/2, cy = top + rowH*n.row + rowH/2; pos[n.id] = {cx:cx, cy:cy, x:cx-nw/2, y:cy-nh/2, w:nw, h:nh}; rects.push({l:cx-nw/2-4, r:cx+nw/2+4, t:cy-nh/2-4, b:cy+nh/2+4}); });
  var gaps = []; for (var r=0; r<=rows; r++) gaps.push(top + rowH*r);
  var placed = [];
  function hit(b){ return rects.some(function(q){ return b.l < q.r && b.r > q.l && b.t < q.b && b.b > q.t; }) || placed.some(function(q){ return b.l < q.r + 4 && b.r > q.l - 4 && b.t < q.b + 2 && b.b > q.t - 2; }); }
  function place(mx, my, w){ var hh = 22; var cands = [[mx, my]]; gaps.slice().sort(function(a, b){ return Math.abs(a-my) - Math.abs(b-my); }).forEach(function(g){ cands.push([mx, g]); }); [[-1,0],[1,0]].forEach(function(d){ gaps.forEach(function(g){ cands.push([mx + d[0]*w*0.55, g]); }); });
    for (var k=0; k<cands.length; k++){ var c = cands[k]; var b = {l:c[0]-w/2, r:c[0]+w/2, t:c[1]-hh/2, b:c[1]+hh/2}; if (b.l < 2 || b.r > width-2 || b.t < 1 || b.b > height-1) continue; if (!hit(b)){ placed.push(b); return c; } }
    var c0 = [Math.min(width-2-w/2, Math.max(2+w/2, mx)), Math.min(height-1-hh/2, Math.max(1+hh/2, my))]; placed.push({l:c0[0]-w/2, r:c0[0]+w/2, t:c0[1]-hh/2, b:c0[1]+hh/2}); return c0; }
  var cols2 = {}, paths = '', dots = '', labels = '';
  W.edges.forEach(function(e, i){
    var a = pos[e.from], b = pos[e.to]; if (!a || !b) return; var d, mx, my;
    if (e.kind==='loop' || b.cx < a.cx - 5){ var y0 = a.y + a.h, y1 = b.y + b.h, yb = height - 12; d = 'M'+a.cx+','+y0+' C'+a.cx+','+yb+' '+b.cx+','+yb+' '+b.cx+','+(y1+3); mx = (a.cx+b.cx)/2; my = (y0 + 6*yb + y1)/8; }
    else if (Math.abs(b.cx - a.cx) < 5){ var down = b.cy > a.cy; var ys = down ? a.y+a.h : a.y, ye = down ? b.y-3 : b.y+b.h+3; d = 'M'+a.cx+','+ys+' L'+b.cx+','+ye; mx = a.cx; my = (ys+ye)/2; }
    else { var x0 = a.x + a.w, x1 = b.x - 3, y0b = a.cy, y1b = b.cy; var c = Math.max(24, (x1-x0)/2); d = 'M'+x0+','+y0b+' C'+(x0+c)+','+y0b+' '+(x1-c)+','+y1b+' '+x1+','+y1b; mx = (x0+x1)/2; my = (y0b + y1b)/2; }
    var col = e.iq ? IQC[e.iq] : ({approval:'#C27C0E', loop:'#7B5CD6', action:'#1b1a19', chat:'#8764B8'}[e.kind] || '#5B6B7B');
    cols2[col.replace('#','')] = col;
    paths += '<path class="wfe '+esc(wfKc(e, 'handoff'))+'" data-e="'+i+'" d="'+d+'" stroke="'+col+'" marker-end="url(#wa'+col.replace('#','')+')"/>';
    dots += '<circle class="wfdot" data-ed="'+i+'" r="5.5" fill="'+col+'" stroke="#fff" stroke-width="1.5"><animateMotion dur="'+(e.kind==='loop'?2.6:1.7)+'s" repeatCount="indefinite" path="'+d+'"/></circle>';
    var lw = Math.min(210, (e.label||'').length*6.1 + (e.step?34:16)); var pl = place(mx, my, lw);
    labels += '<div class="wfl '+esc(wfKc(e, ''))+'" data-el="'+i+'" style="left:'+pl[0].toFixed(1)+'px;top:'+pl[1].toFixed(1)+'px;max-width:'+Math.ceil(lw+6)+'px;border-color:'+col+'" title="'+esc(e.label)+'">'+(e.step?'<b style="background:'+col+'">'+e.step+'</b>':'')+'<span>'+esc(e.label)+'</span></div>';
  });
  var defs = '<defs>'+Object.keys(cols2).map(function(k){ return '<marker id="wa'+k+'" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="'+cols2[k]+'"/></marker>'; }).join('')+'</defs>';
  var nodes = W.nodes.map(function(n){ var p = pos[n.id]; var a = agent(n.id); var inner, cls; var O = SC.orchestration||{};
    if (a){ var mgr = a.id===O.coordinator && (patOf(a)==='magentic' || patOf(a)==='manager'), mag = patOf(a)==='magentic'; cls = 'agent '+a.runtime; inner = '<div class="wn-h"><span class="wn-ic" style="background:'+RTC[a.runtime]+'">'+esc(initials(a.name))+'</span><b>'+esc(a.name)+'</b></div><div class="wn-s">'+esc({hosted:'Hosted', prompt:'Prompt agent', 'copilot-studio':'Copilot Studio'}[a.runtime])+(a.runtime==='hosted'?' · '+esc(fwName(a)):'')+'</div><div class="wn-f"><span class="mdl">'+esc(mdName(a.model))+'</span>'+(a.iq||[]).map(function(k){ return '<i class="dot" title="'+IQN[k]+'" style="background:'+IQC[k]+'"></i>'; }).join('')+(mgr?'<span class="wn-b" title="'+(mag?'Magentic manager: keeps the task ledger and re-plans':'Manager: sends the specialists out and decides what reaches the person')+'">'+(mag && nw>=170 ? 'Magentic manager' : 'Manager')+'</span>':'')+'</div>'; }
    else if (n.kind==='person'){ cls = 'person'; inner = '<div class="wn-h"><span class="wn-ic" style="background:#C27C0E">'+esc(initials(n.label||'Person'))+'</span><b>'+esc(n.label)+'</b></div><div class="wn-s">'+esc(n.sub||'Approves before anything changes')+'</div><div class="wn-f"><span class="appr">Human decision</span></div>'; }
    else if (n.kind==='group'){ cls = 'group'; inner = '<div class="wn-h"><span class="wn-ic" style="background:#8764B8">'+CHAT_SVG.replace(/width="18" height="18"/, 'width="13" height="13"')+'</span><b>'+esc(n.label||'Group chat')+'</b></div><div class="wn-s">'+esc(n.sub||'Agents take turns in one thread')+'</div>'; }
    else { cls = n.kind==='start' ? 'start' : 'system'; inner = '<div class="wn-h"><span class="wn-ic" style="background:'+(n.kind==='start'?'var(--brand)':'#5B6B7B')+'">'+(n.kind==='start'?'▶':'⇄')+'</span><b>'+esc(n.label)+'</b></div><div class="wn-s">'+esc(n.sub||'')+'</div>'; }
    return '<div class="wn '+cls+'" data-wn="'+esc(n.id)+'" tabindex="0" style="left:'+p.x.toFixed(1)+'px;top:'+p.y.toFixed(1)+'px;width:'+p.w.toFixed(1)+'px;height:'+p.h+'px">'+inner+'</div>'; }).join('');
  box.style.height = height+'px';
  box.innerHTML = '<svg class="wfsvg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" aria-hidden="true">'+defs+paths+dots+'</svg>'+labels+nodes;
  if (into) return;  /* a copy drawn elsewhere (See the impact) is a picture: no selection or replay state */
  $$('#wfg [data-wn]').forEach(function(el){ el.onclick = function(){ var id = el.getAttribute('data-wn'); S.wfSel = (S.wfSel===id ? null : id); wfLight(); wfSide(); }; });
  wfLight();
}
function wfEdgeState(e){
  var cur = S.archStep >= 0 ? S.archStep + 1 : -1;
  if (S.wfSel) return (e.from===S.wfSel || e.to===S.wfSel) ? 'lit' : 'dim';
  if (cur < 0) return 'all';
  if (e.step === cur) return 'lit';
  return e.step < cur ? 'done' : 'dim';
}
function wfLight(){
  var W = D.workflow; if (!W || !$('#wfg')) return;
  var nodeSt = {}; W.nodes.forEach(function(n){ nodeSt[n.id] = (S.wfSel || S.archStep>=0) ? 'dim' : ''; });
  W.edges.forEach(function(e, i){ var st = wfEdgeState(e);
    var p = $('#wfg [data-e="'+i+'"]'); if (p) p.setAttribute('class', 'wfe '+wfKc(e, 'handoff')+' '+st);
    var dt = $('#wfg [data-ed="'+i+'"]'); if (dt) dt.setAttribute('class', 'wfdot'+((st==='lit'||st==='all')?' on':''));
    var lb = $('#wfg [data-el="'+i+'"]'); if (lb) lb.className = 'wfl '+wfKc(e, '')+' '+st;
    if (st==='lit'){ nodeSt[e.from] = 'lit'; nodeSt[e.to] = 'lit'; }
    else if (st==='done'){ if (nodeSt[e.from]!=='lit') nodeSt[e.from] = 'done'; if (nodeSt[e.to]!=='lit') nodeSt[e.to] = 'done'; }
  });
  if (S.wfSel) nodeSt[S.wfSel] = 'sel';
  $$('#wfg [data-wn]').forEach(function(el){ var st = nodeSt[el.getAttribute('data-wn')]; el.classList.remove('lit','dim','done','sel'); if (st) el.classList.add(st); });
}
function wfSide(){
  var W = D.workflow, el = $('#wfside'); if (!el) return; var h = '';
  function hop(e, dir){ var other = dir==='in' ? e.from : e.to; var col = e.iq ? IQC[e.iq] : ({approval:'#C27C0E', loop:'#7B5CD6', action:'#1b1a19', chat:'#8764B8'}[e.kind] || '#5B6B7B'); return '<div class="hop"><i style="background:'+col+'"></i><div><b style="display:inline;text-transform:none;letter-spacing:0;font-size:12.5px;color:var(--ink)">'+esc(wfLabelOf(other))+'</b> · '+esc(e.label)+(e.iq?' <span style="color:var(--ink3)">('+IQN[e.iq]+')</span>':'')+'</div></div>'; }
  if (S.wfSel){
    var id = S.wfSel, a = agent(id), n = wfNodes().filter(function(x){ return x.id===id; })[0] || {};
    var ins = W.edges.filter(function(e){ return e.to===id; }), outs = W.edges.filter(function(e){ return e.from===id; });
    if (a){ h += '<h4>'+esc(a.name)+'</h4><div class="r">'+esc(a.role)+'</div><div style="display:flex;gap:4px;flex-wrap:wrap">'+rtChip(a.runtime)+'<span class="fwk">'+esc(fwName(a))+'</span>'+mdChip(a.model)+'</div>'+
      '<div class="sec"><b>Receives</b>'+(ins.length?ins.map(function(e){ return hop(e,'in'); }).join(''):'<div>Starts the work</div>')+'</div>'+
      '<div class="sec"><b>Hands off</b>'+(outs.length?outs.map(function(e){ return hop(e,'out'); }).join(''):'<div>Final step</div>')+'</div>'+
      '<div class="sec"><b>Calls</b>'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span> '; }).join('')+'</div>'+
      '<div class="sec"><b>Context</b>'+(a.iq||[]).map(iqChip).join(' ')+'</div>'+
      (a.workProduct?'<div class="sec"><b>Produces</b>'+esc(a.workProduct.title)+'</div>':'')+
      (typeof igtOpen==='function'?'<button class="btn sm primary" data-igt-open="'+esc(a.id)+'" style="margin-top:10px">Inside the agent</button> ':''); }
    else { h += '<h4>'+esc(n.label||id)+'</h4><div class="r">'+esc(n.sub||'')+'</div>'+(n.kind==='person' ? '<div class="sec"><b>Decides</b>'+(SC.hitl.options||[]).map(function(o){ return esc(o.label); }).join(' · ')+'</div><div class="sec"><b>Rule</b>Nothing changes until this person approves.</div>' : '')+
      (ins.length?'<div class="sec"><b>Receives</b>'+ins.map(function(e){ return hop(e,'in'); }).join('')+'</div>':'')+(outs.length?'<div class="sec"><b>Hands off</b>'+outs.map(function(e){ return hop(e,'out'); }).join('')+'</div>':''); }
    h += '<button class="btn sm" id="wfclr" style="margin-top:10px">Show everything</button>';
  } else if (S.archStep >= 0){
    var cur = S.archStep + 1, s = W.steps[S.archStep]; var es = W.edges.filter(function(e){ return e.step===cur; });
    h += '<h4>Step '+cur+' of '+W.steps.length+'</h4><div class="r">'+esc(s.title)+'</div><div class="sec"><b>What moves</b>'+es.map(function(e){ var col = e.iq ? IQC[e.iq] : ({approval:'#C27C0E', loop:'#7B5CD6', action:'#1b1a19', chat:'#8764B8'}[e.kind] || '#5B6B7B'); return '<div class="hop"><i style="background:'+col+'"></i><div><b style="display:inline;text-transform:none;letter-spacing:0;font-size:12.5px;color:var(--ink)">'+esc(wfLabelOf(e.from))+' → '+esc(wfLabelOf(e.to))+'</b><br>'+esc(e.label)+(e.iq?' <span style="color:var(--ink3)">('+IQN[e.iq]+')</span>':'')+'</div></div>'; }).join('')+'</div>';
  } else {
    var nA = AG.length, nP = wfNodes().filter(function(x){ return x.kind==='person'; }).length;
    h += '<h4>How the agents work together</h4><div class="r">'+esc(agPlat(true))+' · '+W.edges.length+' handoffs · '+nP+' human decision'+(nP===1?'':'s')+'</div><div class="sec"><b>What to notice</b><ul>'+(W.notes||['Agents call each other directly, agent to agent, and pass context, not just a message.','Each handoff names the IQ that informed it.','One person approves before anything changes.','The watcher feeds what it learns back to the orchestrator.']).map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul></div><div class="sec"><b>Try it</b>Select an agent to see what it receives and hands off, or play the handoffs.</div>';
  }
  el.innerHTML = h;
  var c = $('#wfclr'); if (c) c.onclick = function(){ S.wfSel = null; wfLight(); wfSide(); };
}

/* Fabric IQ: from models to meaning */
function renderFabricX(){
  var F = D.fabricIQ, O = F.ontology;
  var h = '<div class="fiq"><div class="fiq-h"><h3>'+esc(F.title||'From models to meaning')+'</h3><p>'+esc(F.subtitle||'')+'</p></div>';
  h += '<div class="fiq-flow"><div class="ff"><div class="ffh">'+PBI_ICON+' Power BI semantic models</div>'+F.models.map(function(m){ return '<div class="ffi"><b>'+esc(m.name)+'</b><span>'+esc(m.note||'')+'</span></div>'; }).join('')+'<div class="ffn">Tables, relationships and DAX measures the business already trusts</div></div>'+
    '<div class="ffa">'+ARROW+'<span>Generate the ontology</span></div>'+
    '<div class="ff on"><div class="ffh">'+FIQ_ICON+' Fabric IQ ontology</div><div class="ffi"><b>'+esc(O.name)+'</b><span>'+O.entities.length+' entity types · '+O.relations.length+' relationships · '+(F.metrics||[]).length+' metrics · '+((F.rules||[]).length)+' business rule'+((F.rules||[]).length===1?'':'s')+'</span></div><div class="ents">'+O.entities.map(function(e){ return '<span'+(e.center?' class="c"':'')+'>'+esc(e.label)+'</span>'; }).join('')+'</div><div class="ffn">One business vocabulary, bound to OneLake data</div></div>'+
    '<div class="ffa">'+ARROW+'<span>Ask in business terms</span></div>'+
    '<div class="ff"><div class="ffh">Used by</div>'+(F.usedBy||['Foundry agents, through the toolbox','Microsoft Copilot','Copilot Studio agents','Power BI reports']).map(function(u){ return '<div class="ffu">'+esc(u)+'</div>'; }).join('')+'</div></div>';
  h += '<div class="fiq-mid"><div class="ontog" id="ontog" data-tour="ontology"></div><div class="fiq-r"><div class="fsec"><div class="fst">'+PBI_ICON+' Metrics from the semantic models</div><div class="mchips">'+(F.metrics||[]).map(function(m){ return '<span class="mchip"><b>'+esc(m.entity)+'</b>'+esc(m.name)+'</span>'; }).join('')+'</div></div>'+
    (F.query?'<div class="fsec"><div class="fst">'+FIQ_ICON+' Ask in business terms</div><div class="qask">“'+esc(F.query.ask)+'”</div><ol class="qsteps" id="qsteps">'+F.query.steps.map(function(s, i){ return '<li data-qs="'+i+'"><b>'+esc(s.title)+'</b> '+esc(s.caption)+'</li>'; }).join('')+'</ol><div class="qans"><b>Answer</b>'+esc(F.query.answer)+'</div></div>':'')+'</div></div>';
  h += '<div class="fiq-b"><div class="fcol"><div class="fst">'+OL_ICON+' Organizes your data in OneLake</div><div class="lakec"><div><b>'+esc(F.onelake.name)+'</b><span>'+esc(F.onelake.note||'')+'</span></div><div class="medal">'+(F.onelake.layers||['Bronze','Silver','Gold']).map(function(l){ return '<span class="md '+esc(l.toLowerCase())+'">'+esc(l)+'</span>'; }).join('')+'</div></div>'+F.bindings.map(function(b){ return '<div class="bind"><b>'+esc(b.entity)+'</b><span class="la">←</span><span>'+esc(b.source)+'</span><span class="bm">'+esc(b.mode)+'</span></div>'; }).join('')+'</div>'+
    '<div class="fcol"><div class="fst">'+SHD_ICON+' Guardrails the data</div>'+(F.rules||[]).concat(F.security||[]).map(function(r){ return '<div class="guard"><b>'+esc(r.kind)+'</b> '+esc(r.text)+'</div>'; }).join('')+'</div></div>';
  h += '<p class="concept">Conceptual view: an ontology generated from the semantic models named here and bound to OneLake. Names and numbers are simulated.</p></div>';
  $('#archb').innerHTML = h;
  drawOnto();
}
function drawOntoX(){
  var F = D.fabricIQ, O = F.ontology, box = $('#ontog'); if (!box) return;
  var W = box.clientWidth || 800, H = box.clientHeight || 330;
  var P = {}; O.entities.forEach(function(e){ P[e.id] = {x: e.x/100*W, y: e.y/100*H}; });
  var svg = '<svg width="'+W+'" height="'+H+'" aria-hidden="true">', lbl = '';
  O.relations.forEach(function(r, i){ var a = P[r.from], b = P[r.to]; if (!a || !b) return; svg += '<line class="oline" data-or="'+i+'" x1="'+a.x.toFixed(1)+'" y1="'+a.y.toFixed(1)+'" x2="'+b.x.toFixed(1)+'" y2="'+b.y.toFixed(1)+'"/>'; lbl += '<div class="olbl" data-orl="'+i+'" style="left:'+((a.x+b.x)/2).toFixed(1)+'px;top:'+((a.y+b.y)/2).toFixed(1)+'px">'+esc(r.label)+'</div>'; });
  svg += '</svg>';
  var nodes = O.entities.map(function(e){ return '<div class="onode'+(e.center?' center':'')+'" data-on="'+esc(e.id)+'" style="left:'+P[e.id].x.toFixed(1)+'px;top:'+P[e.id].y.toFixed(1)+'px">'+esc(e.label)+'</div>'; }).join('');
  box.innerHTML = svg + lbl + nodes;
  ontoLight();
}
function ontoLight(){
  var F = D.fabricIQ; if (!F || !$('#ontog')) return; var O = F.ontology; var i = S.archStep; var st = (F.query && i>=0) ? F.query.steps[i] : null;
  var on = {}; if (st) (st.nodes||[]).forEach(function(n){ on[n] = 1; });
  $$('#ontog [data-on]').forEach(function(el){ var k = el.getAttribute('data-on'); el.classList.toggle('lit', !!(st && on[k])); el.classList.toggle('dim', !!(st && !on[k])); });
  O.relations.forEach(function(r, j){ var lit = !!(st && on[r.from] && on[r.to]); var ln = $('#ontog [data-or="'+j+'"]'); if (ln) ln.setAttribute('class', 'oline'+(st?(lit?' lit':' dim'):'')); var lb = $('#ontog [data-orl="'+j+'"]'); if (lb) lb.className = 'olbl'+(st&&!lit?' dim':''); });
  $$('#qsteps [data-qs]').forEach(function(li){ var k = +li.getAttribute('data-qs'); li.classList.toggle('on', i>=0 && k<=i); li.classList.toggle('cur', k===i); });
}

/* Foundry IQ: knowledge your agents can trust */
var KS = {sharepoint:['SharePoint','Indexed or remote'], onelake:['OneLake','Indexed'], blob:['Azure Blob Storage','Indexed'], search:['Search index','Indexed'], web:['Web','Remote'], work:['Work IQ','Remote'], 'fabric-agent':['Fabric data agent','Remote'], ontology:['Fabric IQ ontology','Remote'], mcp:['MCP server','Remote']};
var KSI = {
  sharepoint:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><circle cx="17.5" cy="10" r="7.5" fill="#0B8A8F"/><circle cx="22" cy="17.5" r="6" fill="#1FB2B8"/><circle cx="17" cy="23.5" r="4.8" fill="#6FD6DA"/><rect x="3" y="8.5" width="13.5" height="13.5" rx="2.6" fill="#036C70"/><text x="9.75" y="19" font-size="10" font-weight="700" fill="#fff" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif">S</text></svg>',
  onelake:'<svg width="30" height="30" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="8" fill="#0F6CBD"/><path d="M3 10.5c2-1.6 4-1.6 6 0s4 1.6 6 0V13a6 6 0 01-12 0z" fill="#58D3C0"/></svg>',
  blob:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><ellipse cx="15" cy="8" rx="10" ry="3.5" fill="#50A0E6"/><path d="M5 8v14c0 2 4.5 3.5 10 3.5s10-1.5 10-3.5V8c0 2-4.5 3.5-10 3.5S5 10 5 8z" fill="#0078D4"/></svg>',
  search:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="2" y="2" width="26" height="26" rx="7" fill="#EAF2FB"/><circle cx="13" cy="13" r="6.5" fill="none" stroke="#0078D4" stroke-width="2.6"/><path d="M18 18l6 6" stroke="#0078D4" stroke-width="2.8" stroke-linecap="round"/></svg>',
  web:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><circle cx="15" cy="15" r="11.5" fill="none" stroke="#2b2b2b" stroke-width="2.2"/><ellipse cx="15" cy="15" rx="5" ry="11.5" fill="none" stroke="#2b2b2b" stroke-width="2"/><path d="M3.8 11h22.4M3.8 19h22.4" stroke="#2b2b2b" stroke-width="2"/></svg>',
  work:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="3" y="4" width="15" height="18" rx="6" fill="#0FA5E9"/><rect x="12" y="8" width="15" height="18" rx="6" fill="#7B5CD6" opacity=".92"/><rect x="12" y="8" width="6" height="14" fill="#3D6FE0" opacity=".9"/><circle cx="23" cy="22" r="3.2" fill="#F2A900"/></svg>',
  'fabric-agent':'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="1.5" y="1.5" width="27" height="27" rx="7" fill="#fff" stroke="#D6E9E4"/><path d="M15 6l7 4v8l-7 4-7-4v-8z" fill="#1FB89A"/><circle cx="12.5" cy="15" r="2.3" fill="#0E7C66"/><circle cx="18" cy="12.2" r="2" fill="#E8F7F2"/><circle cx="18" cy="17.8" r="2" fill="#E8F7F2"/></svg>',
  ontology:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><path d="M9 9l12 4M9 9l3 13M21 13l-9 9" stroke="#C0C7CF" stroke-width="2"/><circle cx="9" cy="9" r="5" fill="#E0592A"/><circle cx="21.5" cy="13" r="4" fill="#F28C28"/><circle cx="12" cy="22" r="4.5" fill="#C43D1F"/></svg>',
  mcp:'<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="2" y="2" width="26" height="26" rx="7" fill="#F3F2F1"/><path d="M11 8v5M19 8v5M8 13h14v3a7 7 0 01-14 0zM15 23v3" stroke="#3B3A39" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>'
};
var FQ_CHAT = '<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><path d="M5 7h18a3 3 0 013 3v9a3 3 0 01-3 3h-9l-6 5v-5H5a3 3 0 01-3-3v-9a3 3 0 013-3z" fill="#2E3A8C"/><path d="M28 13h3a3 3 0 013 3v8a3 3 0 01-3 3h-1v4l-5-4h-7a3 3 0 01-3-3" fill="none" stroke="#2E3A8C" stroke-width="2"/></svg>';
var FQ_BULB = '<svg width="46" height="46" viewBox="0 0 46 46" aria-hidden="true"><path d="M19 6a12 12 0 00-7 21.8V33h14v-5.2A12 12 0 0019 6z" fill="#2E2A6E"/><rect x="13" y="35" width="12" height="4" rx="2" fill="#2E2A6E"/><circle cx="31" cy="12" r="8.5" fill="#7B5CD6"/><path d="M27.3 12.2l2.6 2.6 4.6-5" stroke="#fff" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var FQ_BULB_SM = '<svg width="26" height="26" viewBox="0 0 46 46" aria-hidden="true"><path d="M19 6a12 12 0 00-7 21.8V33h14v-5.2A12 12 0 0019 6z" fill="#2E2A6E"/><rect x="13" y="35" width="12" height="4" rx="2" fill="#2E2A6E"/><circle cx="31" cy="12" r="8.5" fill="#7B5CD6"/><path d="M27.3 12.2l2.6 2.6 4.6-5" stroke="#fff" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var FQ_LOCK = '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="1.8" y="5.2" width="8.4" height="6" rx="1.3" fill="#3B2A80"/><path d="M3.8 5.2V3.8a2.2 2.2 0 014.4 0v1.4" stroke="#3B2A80" stroke-width="1.4" fill="none"/></svg>';
var FQ_LOCK_BIG = '<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><circle cx="9" cy="8" r="4" fill="#3B3A39"/><path d="M1.5 21c.7-4.6 3.6-7 7.5-7 2 0 3.7.6 5 1.8" fill="#3B3A39"/><rect x="13" y="13.5" width="11" height="9" rx="2" fill="#5B3FD0"/><path d="M15.5 13.5v-2a3 3 0 016 0v2" stroke="#5B3FD0" stroke-width="2" fill="none"/></svg>';
var FQ_LOCK_RED = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="7" width="11" height="7.5" rx="1.6" fill="#5B3FD0"/><path d="M5 7V5.2a3 3 0 016 0V7" stroke="#5B3FD0" stroke-width="1.8" fill="none"/></svg>';
var FQ_ENTRA = '<svg width="26" height="26" viewBox="0 0 28 28" aria-hidden="true"><path d="M14 2l10 12-10 12L4 14z" fill="#0F6CBD"/><path d="M14 2l10 12H14z" fill="#50A0E6"/><path d="M14 14h10L14 26z" fill="#0B4F8C"/></svg>';
var FQ_RERANK = '<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><path d="M3 21h20" stroke="#5B6B7B" stroke-width="2"/><path d="M4 17l5-6 4 3 6-8" stroke="#2E3A8C" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var FQ_DOC = '<svg width="24" height="26" viewBox="0 0 24 26" aria-hidden="true"><path d="M4 2h11l5 5v17H4z" fill="#2E3A8C"/><path d="M8 11h8M8 15h8M8 19h5" stroke="#fff" stroke-width="1.8"/></svg>';
var FQ_OK = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#107C41"/><path d="M4.8 8.2l2.1 2.1 4.3-4.6" stroke="#fff" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>';
var FQ_X = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#3B3A8F"/><path d="M5.5 5.5l5 5M10.5 5.5l-5 5" stroke="#fff" stroke-width="1.7" stroke-linecap="round"/></svg>';
var FQ_SHIELD = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1l6 2.5v4.2c0 3.5-2.6 6-6 7.3-3.4-1.3-6-3.8-6-7.3V3.5z" fill="#C4314B"/><path d="M8 4.5v4.2M8 10.8v.2" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>';
var FQ_HEX = '<svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 3l18 10.5v21L24 45 6 34.5v-21z" fill="#5B3FD0"/><path d="M24 13l9 5.2v10.6L24 34l-9-5.2V18.2z" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round"/></svg>';
var FQ_LOGO = '<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><rect x="1" y="1" width="18" height="18" rx="5" fill="#5B3FD0"/><path d="M10 4.5v11M4.5 10h11" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/><circle cx="10" cy="10" r="2.6" fill="#5B3FD0" stroke="#fff" stroke-width="1.6"/></svg>';
var RAG_STEPS = [{ic:'doc', t:'Copied out', s:'Documents exported from their sources'}, {ic:'db', t:'One vector index', s:'Chunked and embedded; permissions lost', bad:true}, {ic:'find', t:'One vector search', s:'Same query, same index, for everyone'}, {ic:'chunks', t:'Top-k chunks', s:'Restricted chunks come back too', bad:true}, {ic:'chat', t:'Model answer', s:'Built from whatever came back'}];
var RAG_ICON = {
  doc:'<svg width="22" height="24" viewBox="0 0 24 26" aria-hidden="true"><path d="M4 2h11l5 5v17H4z" fill="#3B3A8F"/><path d="M8 11h8M8 15h8M8 19h5" stroke="#fff" stroke-width="1.8"/></svg>',
  db:'<svg width="24" height="24" viewBox="0 0 26 26" aria-hidden="true"><ellipse cx="11" cy="6" rx="8" ry="3" fill="#3B3A8F"/><path d="M3 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6c0 1.7-3.6 3-8 3S3 7.7 3 6z" fill="#3B3A8F"/><circle cx="20" cy="19" r="5.5" fill="#fff" stroke="#C4314B" stroke-width="1.6"/><path d="M16.5 22.5l7-7" stroke="#C4314B" stroke-width="1.6"/></svg>',
  find:'<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6.5" fill="none" stroke="#3B3A8F" stroke-width="2.4"/><path d="M15 15l6 6" stroke="#3B3A8F" stroke-width="2.6" stroke-linecap="round"/></svg>',
  chunks:'<svg width="30" height="20" viewBox="0 0 30 20" aria-hidden="true"><rect x="1" y="2" width="26" height="3.5" rx="1.7" fill="#9A8FD0"/><rect x="1" y="8.2" width="22" height="3.5" rx="1.7" fill="#C4314B"/><rect x="1" y="14.4" width="18" height="3.5" rx="1.7" fill="#9A8FD0"/></svg>',
  chat:'<svg width="24" height="22" viewBox="0 0 24 22" aria-hidden="true"><path d="M3 3h14a3 3 0 013 3v7a3 3 0 01-3 3h-7l-5 4v-4H3a3 3 0 01-3-3V6a3 3 0 013-3z" fill="#3B3A8F"/></svg>'
};
var RAG_X = ['One pipeline per app', 'Stale copies', 'No citations'];
var KB_CHIPS = ['Shared by many agents', 'Indexed or remote sources', 'ACLs and Purview labels enforced', 'A citation for every claim', 'Runs as the caller (Entra)', 'Connects to Copilot Studio'];
function fqPerson(letter, col){ return '<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><circle cx="14" cy="11" r="6" fill="#3B3A39"/><path d="M3 30c1-6.8 5.5-10.5 11-10.5s10 3.7 11 10.5z" fill="#3B3A39"/><circle cx="26" cy="25" r="7.2" fill="'+col+'" stroke="#fff" stroke-width="2"/><text x="26" y="28.6" font-size="9.5" font-weight="700" fill="#fff" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif">'+letter+'</text></svg>'; }
function firstOf(n){ var w = String(n||'').trim().split(/\s+/); return (w.length>1 && /^(dr|mr|mrs|ms|mx|prof)\.?$/i.test(w[0])) ? w[0]+' '+w[w.length-1] : w[0]; }
function fqText(s, cites){ var out = esc(s||'').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>'); return out.replace(/\s*\[(\d+)\]/g, function(_, n){ var t = cites && cites[+n-1]; return '<span class="fqn"'+(t?' title="'+esc(t)+'"':'')+'>'+n+'</span>'; }); }
function fqAsk(){ var F = D.foundryIQ, p = D.meta.persona||{}, a = F.ask||{}; return {name:a.name||p.name, role:a.role||p.role, question:a.question}; }
function fqSteps(){
  var F = D.foundryIQ; if (F.steps && F.steps.length) return F.steps;
  var a = fqAsk(), n = F.sources.length, c = F.caller, cp = F.compare, fn = firstOf(a.name);
  return [
    {title:'Plan', caption:'An LLM splits '+fn+'\u2019s question into '+n+' focused subqueries, one per knowledge source. Retrieval reasoning is set to '+(F.effort||'low')+'.'},
    {title:'Search every source in parallel, as the caller', caption:'All '+n+' subqueries run at once with '+fn+'\u2019s Entra identity, so each source applies the permissions, sensitivity labels and row-level security it supports.'},
    {title:'Merge, rerank, answer', caption:'Results are merged and reranked across every source, and every claim in the answer cites its source.'},
    {title:'Same question, different person', caption:'Asked as '+c.as+', the same knowledge base returns only what that person may see.'},
    {title:'Traditional RAG overshares', caption:'Copied into one vector index, the documents lose their permissions: '+firstOf(cp.a.name)+' and '+cp.b.ref+' get the same uncited answer, '+cp.restricted+' included.'},
    {title:'Foundry IQ answers as the caller', caption:firstOf(cp.a.name)+' gets the full answer with citations; '+cp.b.ref+' gets a trimmed answer with '+cp.restricted+' withheld.'}];
}
function renderFoundryX(){
  if (!S.fqView) S.fqView = 'answer';
  var h = '<div class="fq" id="fq"><div class="fq-h"><h3>Foundry IQ: <span>knowledge your agents can trust.</span></h3><div class="fq-sw"><button data-fv="answer">How it answers</button><button data-fv="compare">Versus traditional RAG</button></div><p><b>A managed knowledge layer.</b> One knowledge base, many sources, shared by many agents. Agentic retrieval plans the question, searches every source in parallel and returns cited answers, as the caller.</p></div>';
  h += S.fqView==='compare' ? fqCompareHTML() : fqAnswerHTML();
  h += '<p class="concept" style="margin:8px 0 0">Conceptual view of a simulated experience: questions, sources and answers are illustrative.</p></div>';
  $('#archb').innerHTML = h;
  $$('#fq [data-fv]').forEach(function(b){ b.onclick = function(){ S.fqView = b.getAttribute('data-fv'); S.archStep = -1; renderFoundry(); playCaption(); }; });
  fqDraw(); fqLight();
}
function fqAnswerHTML(){
  var F = D.foundryIQ, a = fqAsk(), ef = F.effort||'low', cites = F.sources.map(function(s){ return s.cite; });
  var h = '<div class="fq-q">'+FQ_CHAT+'<div><b>\u201c'+esc(a.question)+'\u201d</b><span>Asked by '+esc(a.name)+(a.role?' · '+esc(a.role):'')+'</span></div></div>';
  h += '<div class="fq-grid" id="fqg" data-tour="foundryiq"><svg class="fq-lines" id="fql" aria-hidden="true"></svg>';
  h += '<div class="fq-plan" data-fs="0"><div class="fq-t"><span class="fq-n">1</span>Plan</div>'+FQ_BULB+'<p>An LLM splits the question into focused subqueries, one per knowledge source.</p><div class="fq-eff"><b>Retrieval reasoning</b><div>'+['minimal','low','medium'].map(function(x){ return '<span'+(x===ef?' class="on"':'')+'>'+x+'</span>'; }).join('')+'</div></div></div>';
  h += '<div class="fq-mid"><div class="fq-t"><span class="fq-n">2</span>Search every source in parallel, as the caller</div>'+F.sources.map(function(s, i){ var k = KS[s.kind]||[s.kind,'']; return '<div class="fq-row" data-ri="'+i+'"><span class="fq-ic" data-fs="1">'+(KSI[s.kind]||'')+'</span><div class="fq-src" data-fs="1"><b>'+esc(s.name||k[0])+'</b><span>'+esc(s.mode||k[1])+'</span><em>'+FQ_LOCK+'as the caller</em></div><div class="fq-sub" data-fs="0">'+esc(s.subquery)+'</div><span class="fq-ar" data-fs="1">\u2192</span><div class="fq-res" data-fs="1">'+esc(s.result)+'</div><span class="fq-cn" data-fs="1">'+(i+1)+'</span></div>'; }).join('')+'</div>';
  h += '<div class="fq-merge" data-fs="2"><div class="fq-t"><span class="fq-n">3</span>Merge, rerank, answer</div><div class="fq-ans">'+fqText(F.answer, cites)+'</div><ol class="fq-cites">'+cites.map(function(c, i){ return '<li><span class="fqn">'+(i+1)+'</span>'+esc(c)+'</li>'; }).join('')+'</ol></div></div>';
  h += '<div class="fq-bar" data-fs="1">'+FQ_LOCK_BIG+'<span><b>Only what this person may see:</b> each source applies the permissions, sensitivity labels and row-level security it supports</span></div>';
  var c = F.caller, kb = F.kb||{};
  h += '<div class="fq-bot"><div class="fq-caller" data-fs="3"><div class="fq-ct"><span>Runs as the caller</span><b>Ask as '+esc(c.as)+'</b></div><p>'+fqText(c.answer, cites)+'</p><span class="fq-trim">Trimmed: '+esc(c.trimmed)+'</span></div>';
  h += '<div class="fq-kb"><div class="fq-kt">Knowledge base · <code>'+esc(kb.name||'')+'</code></div><div class="fq-chips">'+KB_CHIPS.map(function(x){ return '<span>'+esc(x)+'</span>'; }).join('')+'</div><div class="fq-shared"><b>Shared by</b>'+(kb.sharedBy||[]).map(function(id){ var g = agent(id); return g ? '<span class="fq-ag">'+FQ_HEX+esc(g.name)+'</span>' : ''; }).join('')+'</div></div></div>';
  return h;
}
function fqCompareHTML(){
  var F = D.foundryIQ, cp = F.compare, cc = cp.cites||[];
  var h = '<div class="fqc">';
  h += '<div class="fqc-q">'+FQ_CHAT+'<span class="fqc-l">Same question</span><b>\u201c'+esc(cp.question)+'\u201d</b></div>';
  h += [['a','#5B3FD0'],['b','#0F6CBD']].map(function(k){ var p = cp[k[0]]; return '<div class="fqc-p">'+fqPerson(k[0].toUpperCase(), k[1])+'<div><b>'+esc(p.name)+'</b><span>'+esc(p.note||'')+'</span></div></div>'; }).join('');
  h += '<div class="fqc-pipe rag" data-fs="4"><div class="fqc-ph"><b>Traditional RAG</b><i>A common pattern, not a product</i></div><div class="fqc-steps">'+RAG_STEPS.map(function(r){ return '<div class="fqc-st'+(r.bad?' bad':'')+'">'+RAG_ICON[r.ic]+'<b>'+esc(r.t)+'</b><span>'+esc(r.s)+'</span></div>'; }).join('')+'</div><div class="fqc-x">'+RAG_X.map(function(x){ return '<span>\u2715 '+esc(x)+'</span>'; }).join('')+'</div></div>';
  h += '<div class="fqc-ans same" data-fs="4"><span class="fqc-tag">Same chunks for both</span><p>'+fqText(cp.rag)+'</p><div class="fqc-f">'+FQ_X+'No citations to check</div></div>';
  h += '<div class="fqc-ans over" data-fs="4"><span class="fqc-tag">Overshared</span><p>'+fqText(cp.rag)+'</p><div class="fqc-f">'+FQ_SHIELD+'Not authorized for '+esc(cp.restricted)+'</div></div>';
  h += '<div class="fqc-pipe fiq" data-fs="5" id="fqp"><svg class="fq-lines" id="fqpl" aria-hidden="true"></svg><div class="fqc-ph"><b>'+FQ_LOGO+'Foundry IQ</b><i>One knowledge base over indexed and remote sources</i><span class="fqc-sh">Shared by many agents '+FQ_HEX+FQ_HEX+FQ_HEX+'</span></div>'+
    '<div class="fqc-flow"><div class="fqc-c" id="fqa1">'+FQ_BULB_SM+'<b>Plan</b><span>An LLM splits the question into focused subqueries</span></div><div class="fqc-c" id="fqa2">'+FQ_ENTRA+'<b>As the caller</b><span>The person\u2019s Entra identity rides on every subquery</span></div><div class="fqc-fan" id="fqfan">'+
    F.sources.map(function(s){ var k = KS[s.kind]||[s.kind,'']; return '<div class="fqc-src">'+(KSI[s.kind]||'')+'<b>'+esc(s.name||k[0])+'</b><span>· '+esc((s.mode||k[1]).toLowerCase())+'</span></div>'; }).join('')+
    '</div><div class="fqc-c" id="fqa3">'+FQ_RERANK+'<b>Semantic rerank</b><span>Merged and reranked across every source</span></div><div class="fqc-c" id="fqa4">'+FQ_DOC+'<b>Cited results</b><span class="fqc-nums">'+cc.map(function(c, i){ return '<span class="fqn" title="'+esc(c)+'">'+(i+1)+'</span>'; }).join('')+'</span><span>Extractive text, trimmed to what the caller may see</span></div></div></div>';
  h += '<div class="fqc-ans full" data-fs="5"><span class="fqc-tag">Full answer · cited</span><p>'+fqText(cp.full, cc)+'</p><div class="fqc-f">'+FQ_OK+'Authorized for all of it</div></div>';
  h += '<div class="fqc-ans trim" data-fs="5"><span class="fqc-tag">Trimmed · as the caller</span><p>'+fqText(cp.trimmed, cc)+'</p><div class="fqc-f">'+FQ_LOCK_RED+'Withheld: not authorized</div></div>';
  h += '<div class="fqc-key">'+cc.map(function(c, i){ return '<span><span class="fqn">'+(i+1)+'</span>'+esc(c)+'</span>'; }).join('')+'</div>';
  return h + '</div>';
}
function fqPath(x1, y1, x2, y2){ var dx = Math.max(12, (x2-x1)/2); return 'M'+x1.toFixed(1)+','+y1.toFixed(1)+' C'+(x1+dx).toFixed(1)+','+y1.toFixed(1)+' '+(x2-dx).toFixed(1)+','+y2.toFixed(1)+' '+x2.toFixed(1)+','+y2.toFixed(1); }
function fqLinesInto(box, svg, pairs){
  if (!box || !svg) return; var R = box.getBoundingClientRect(); var W = box.scrollWidth, H = box.scrollHeight;
  svg.setAttribute('width', W); svg.setAttribute('height', H); svg.setAttribute('viewBox', '0 0 '+W+' '+H);
  var p = '', dots = '';
  pairs.forEach(function(q){ if (!q[0] || !q[1]) return; var a = q[0].getBoundingClientRect(), b = q[1].getBoundingClientRect();
    var d = fqPath(a.right - R.left, a.top + a.height/2 - R.top, b.left - R.left - 2, b.top + b.height/2 - R.top);
    p += '<path class="fql" data-fl="'+q[2]+'" d="'+d+'"/>'; dots += '<circle class="fqdot" data-fl="'+q[2]+'" r="4"><animateMotion dur="1.3s" repeatCount="indefinite" path="'+d+'"/></circle>'; });
  svg.innerHTML = p + dots;
}
function fqDrawX(){
  var g = $('#fqg'); if (g){ var plan = $('#fqg .fq-plan'), merge = $('#fqg .fq-merge'), pairs = []; $$('#fqg .fq-row').forEach(function(r){ pairs.push([plan, r, 1]); pairs.push([r, merge, 2]); }); fqLinesInto(g, $('#fql'), pairs); }
  var p = $('#fqp'); if (p){ var a2 = $('#fqa2'), a3 = $('#fqa3'), pr = [[$('#fqa1'), a2, 5]]; $$('#fqfan .fqc-src').forEach(function(s){ pr.push([a2, s, 5]); pr.push([s, a3, 5]); }); pr.push([a3, $('#fqa4'), 5]); fqLinesInto(p, $('#fqpl'), pr); }
}
function fqLightX(){
  var F = D.foundryIQ; if (!F || S.archTab!=='foundry' || !$('#fq')) return; var i = S.archStep;
  if (i>=0){ var want = i>=4 ? 'compare' : 'answer'; if (want!==S.fqView){ S.fqView = want; renderFoundry(); return; } }
  $('#fq').classList.toggle('playing', i>=0);
  $$('#fq [data-fs]').forEach(function(el){ var k = +el.getAttribute('data-fs'); el.classList.toggle('on', i<0 || k<=i); el.classList.toggle('cur', i>=0 && k===i); });
  $$('#fq .fql').forEach(function(el){ el.classList.toggle('lit', i>=0 && +el.getAttribute('data-fl')===i); });
  $$('#fq .fqdot').forEach(function(el){ el.classList.toggle('on', i>=0 && +el.getAttribute('data-fl')===i); });
  $$('#fq [data-fv]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-fv')===S.fqView); });
  if (i>=0 && typeof igpFollow==='function') setTimeout(function(){ igpFollow('#fq [data-fs].cur'); }, 60);
}

/* harness and models */
function renderHarness(){
  var Hh = D.harness || {};
  if (!S.hSel || !agent(S.hSel)) S.hSel = (AG.filter(function(a){ return a.runtime==='hosted'; })[0] || AG[0]).id;
  var fw = {}, md = {}, rt = {}; AG.forEach(function(a){ if (a.runtime==='hosted') fw[fwName(a)] = 1; md[a.model] = 1; rt[a.runtime] = 1; });
  var h = '<div class="hw"><div class="hhead"><div><b>'+esc(Hh.headline||'Bring any harness. Pick the model per job. Keep one set of toolboxes, identity and governance.')+'</b><span>'+AG.length+' agents · '+Object.keys(rt).length+' runtimes · '+Object.keys(fw).length+' code harness'+(Object.keys(fw).length===1?'':'es')+' · '+Object.keys(md).length+' model families in this scenario</span></div></div>';
  h += '<div class="hgrid"><div class="hlist">'+AG.map(function(a){ return '<button class="hli'+(a.id===S.hSel?' on':'')+'" data-ha="'+esc(a.id)+'"><b>'+esc(a.name)+'</b><span>'+esc(rtShort(a.runtime))+' · '+esc(fwName(a))+' · '+esc(mdName(a.model))+'</span></button>'; }).join('')+'</div><div class="hcard" id="hcard" data-tour="harness"></div></div></div>';
  $('#archb').innerHTML = h;
  $$('#archb [data-ha]').forEach(function(b){ b.onclick = function(){ S.hSel = b.getAttribute('data-ha'); $$('#archb [data-ha]').forEach(function(x){ x.classList.toggle('on', x===b); }); drawHarness(); }; });
  drawHarness();
}
function hrow(l, inner){ return '<div class="hrow"><div class="hl">'+esc(l)+'</div><div class="hv">'+inner+'</div></div>'; }
function hchip(t, v, l, on){ return '<button class="hchip'+(on?' on':'')+'" data-hc="'+t+'" data-hv="'+esc(v)+'">'+esc(l)+(on?' ✓':'')+'</button>'; }
function drawHarnessX(){
  var a = agent(S.hSel), Hh = D.harness || {}; var fws = Hh.frameworks || FWK, mds = Hh.models || MDLS;
  var h = '<div class="hc-h"><span class="hc-ic">'+HEX_ICON+'</span><div><h3>'+esc(a.name)+'</h3><div class="hc-s">'+esc(rtShort(a.runtime))+' · <b>'+esc(fwName(a))+'</b> + <b>'+esc(mdName(a.model))+'</b></div></div><span class="ready">'+esc(Hh.status||'Ready · simulated')+'</span></div>';
  h += hrow('Runtime', [{k:'hosted', l:'Hosted agent · your code'}, {k:'prompt', l:'Prompt agent · no code'}, {k:'copilot-studio', l:'Copilot Studio agent · low code'}].map(function(r){ return hchip('rt', r.k, r.l, r.k===a.runtime); }).join(''));
  if (a.runtime==='hosted') h += hrow('Framework or harness', fws.map(function(f){ return hchip('fw', f, f, f===fwName(a)); }).join(''));
  else h += hrow('Framework or harness', '<div class="hnote">'+(a.runtime==='prompt' ? 'No harness to run: instructions, model and toolbox tools only. Move it to a hosted agent when it needs your own code or framework.' : 'A business team builds and owns it in Copilot Studio, low code, working in the same flow as the Foundry agents.')+'</div>');
  h += hrow('Model', mds.map(function(m){ return hchip('md', m.k, m.l||m.k, m.k===a.model); }).join('')+'<span class="hchip cat">'+esc(Hh.catalog||'10,000+ in the catalog')+'</span>');
  h += '<div class="hwhat" id="hwhat"></div>';
  h += '<div class="hstay"><div class="hst">Stays the same whatever you choose</div><div class="hsg"><div><b>Identity</b>Microsoft Entra Agent ID</div><div><b>Toolboxes</b>'+(a.toolboxes||[]).map(tbName).map(esc).join(' · ')+'</div><div><b>Context</b>'+(a.iq||[]).map(iqChip).join(' ')+'</div><div><b>Trust</b>Guardrails, evaluations and tracing</div><div><b>Governance</b>Registered in Agent 365</div><div><b>Used in</b>'+esc((D.architecture.channels||[]).slice(0,3).join(' · '))+'</div></div></div>';
  h += '<div class="hwhy"><div><b>Why this runtime</b>'+esc(a.runtimeWhy||'')+'</div><div><b>Why this harness</b>'+esc(a.frameworkWhy || (a.runtime==='prompt' ? 'Nothing to host: configuration only.' : 'Makers extend the Foundry agents without code.'))+'</div><div><b>Why this model</b>'+esc(a.modelWhy||'')+'</div></div>';
  $('#hcard').innerHTML = h;
  $$('#hcard [data-hc]').forEach(function(b){ b.onclick = function(){ whatIf(a, b.getAttribute('data-hc'), b.getAttribute('data-hv')); }; });
}
function whatIf(a, t, v){
  var cur = t==='md' ? a.model : (t==='fw' ? fwName(a) : a.runtime); var box = $('#hwhat');
  $$('#hcard [data-hc]').forEach(function(b){ b.classList.toggle('try', b.getAttribute('data-hc')===t && b.getAttribute('data-hv')===v && v!==cur); });
  if (v===cur){ box.classList.remove('on'); box.innerHTML = ''; return; }
  var msg;
  if (t==='md') msg = '<b>Try '+esc(mdName(v))+' for '+esc(a.name)+'</b><div>Only the model changes. Instructions, toolboxes, identity, guardrails and Agent 365 policies stay the same. Run the same evaluation set in the Agent Optimizer and promote only if quality holds and cost drops.</div><button class="btn sm primary" id="hopt" style="margin-top:8px">Compare in the Agent Optimizer</button>';
  else if (t==='fw') msg = '<b>Rebuild '+esc(a.name)+' with '+esc(v)+'</b><div>Only the code inside the hosted agent changes. Foundry still runs it with the same endpoint pattern, Entra Agent ID, session state, tracing, toolboxes and Agent 365 registration.</div>';
  else msg = '<b>Run '+esc(a.name)+' as a '+esc(rtShort(v).toLowerCase())+'</b><div>'+esc({hosted:'Bring your own code and framework; Foundry runs it with its own identity, endpoint, scaling and session state.', prompt:'Configure instructions, model and toolbox tools in Foundry: no code to run or host.', 'copilot-studio':'Makers extend the Foundry agents for a team in Copilot Studio; the Foundry agents keep the logic, tools and evaluations.'}[v]||'')+'</div>';
  box.innerHTML = msg + '<div class="simlbl">Illustration: in a real build this is a configuration or code change, tested before it is promoted.</div>'; box.classList.add('on');
  var o = $('#hopt'); if (o) o.onclick = function(){ openOpt(); };
}

/* ---------- optimizer ---------- */
function winner(){ var O = D.optimizer; return O ? O.candidates.filter(function(c){ return c.winner; })[0] : null; }
function openOptX(){
  var O = D.optimizer; var a = agent(O.agentId);
  if (!S.optState) S.optState = {evaluated:0, running:false, promoted:false};
  $('#opth').innerHTML = '<h2>Foundry Agent Optimizer · '+esc(a.name)+'</h2><span class="sub">'+rtChip(a.runtime)+' '+mdChip(a.model)+'</span><button class="x" data-close="opt" aria-label="Close">×</button>';
  $('#optb').innerHTML = '<div class="optg"><div class="opts"><div style="font-size:13px">Make the agent measurably better and cheaper before it scales. The optimizer evaluates the current version, generates candidates, scores each one on the same tasks with its relative cost, and lets the team promote the winner.</div>'+
   '<h4>Evaluation dataset</h4><ul><li>'+esc(O.dataset.cases)+' test cases</li><li>Generated from '+esc(O.dataset.from)+'</li></ul><h4>Evaluators</h4><ul>'+O.evaluators.map(function(e){ return '<li>'+esc(e)+'</li>'; }).join('')+'</ul><h4>What it can change</h4><ul>'+O.targets.map(function(e){ return '<li>'+esc(e)+'</li>'; }).join('')+'</ul>'+
   '<div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap"><button class="btn primary" id="optRun">Run optimization</button><button class="btn" id="optPro" disabled>Promote winner</button></div><div class="simlbl">Simulated optimization run with illustrative values.</div></div>'+
   '<div class="optm" data-tour="optchart"><div style="font-weight:700;margin-bottom:6px">Quality score against relative cost per 1,000 runs</div><div class="chartbox" id="chart"></div><table class="ct"><thead><tr><th>Candidate</th><th>Change</th><th>Model</th><th>Quality score</th><th>Relative cost per 1,000 runs</th><th>Status</th></tr></thead><tbody id="ctb"></tbody></table><div class="resb" id="resb"></div></div></div>';
  $('#optRun').onclick = runOpt; $('#optPro').onclick = promote;
  drawOpt(); showModal('opt');
}
function drawOptX(){
  var O = D.optimizer, st = S.optState, C = O.candidates;
  var costs = C.map(function(c){return c.cost;}); var cmax = Math.max.apply(null, costs), cmin = Math.min.apply(null, costs);
  var pad = Math.max(2, (cmax-cmin)*0.12); var mx = cmax+pad, mn = Math.max(0, cmin-pad);
  var W=1000,H=300,L=64,B=46,T=20,Rr=24;
  function x(v){ return L + (v-mn)/(mx-mn)*(W-L-Rr); } function y(v){ return H-B - (v-0.5)/0.5*(H-B-T); }
  var g = '<svg viewBox="0 0 '+W+' '+H+'" width="100%" style="max-height:320px" role="img" aria-label="Quality score against cost per 1,000 runs for each candidate">';
  [0.5,0.6,0.7,0.8,0.9,1.0].forEach(function(v){ g += '<line x1="'+L+'" x2="'+(W-Rr)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#edebe9"/><text x="'+(L-10)+'" y="'+(y(v)+4)+'" font-size="12" text-anchor="end" fill="#605e5c">'+v.toFixed(1)+'</text>'; });
  var ticks = 5; for (var i=0;i<=ticks;i++){ var v = mn + (mx-mn)*i/ticks; g += '<text x="'+x(v)+'" y="'+(H-B+18)+'" font-size="12" text-anchor="middle" fill="#605e5c">'+Math.round(v)+'</text>'; }
  g += '<line x1="'+L+'" x2="'+L+'" y1="'+T+'" y2="'+(H-B)+'" stroke="#8a8886"/><line x1="'+L+'" x2="'+(W-Rr)+'" y1="'+(H-B)+'" y2="'+(H-B)+'" stroke="#8a8886"/>';
  g += '<text x="'+((W+L)/2)+'" y="'+(H-8)+'" font-size="12.5" text-anchor="middle" fill="#484644">Relative cost per 1,000 runs, in illustrative units (lower is better)</text><text x="18" y="'+((H-B+T)/2)+'" font-size="12.5" text-anchor="middle" fill="#484644" transform="rotate(-90 18 '+((H-B+T)/2)+')">Quality score</text>';
  var placed = [];
  function overlaps(b){ return placed.some(function(p){ return b.x1 < p.x2 && b.x2 > p.x1 && b.y1 < p.y2 && b.y2 > p.y1; }); }
  var shown = C.slice(0, st.evaluated).map(function(c){ return c; }).sort(function(a,b){ return (b.winner?1:0)-(a.winner?1:0); });
  shown.forEach(function(c){ var win = c.winner && st.evaluated>=C.length; var col = c.id==='baseline' ? '#8a8886' : (win ? '#107c41' : '#0078D4');
    var cx = x(c.cost), cy = y(c.score); placed.push({x1:cx-15,x2:cx+15,y1:cy-15,y2:cy+15});
    g += '<circle cx="'+cx+'" cy="'+cy+'" r="'+(win?9:7)+'" fill="'+col+'" fill-opacity="'+(win?1:.85)+'"'+(win?' stroke="#fff" stroke-width="2"':'')+'/>'+(win?'<circle cx="'+cx+'" cy="'+cy+'" r="15" fill="none" stroke="#107c41" stroke-width="2"/>':''); });
  shown.forEach(function(c){ var win = c.winner && st.evaluated>=C.length; var cx = x(c.cost), cy = y(c.score);
    var label = c.name+' · '+c.score.toFixed(2)+' · '+Math.round(c.cost)+' units'; var w = label.length*6.7+6, hgt = 16;
    var right = cx + w + 20 < W - 4; var cands = [];
    [[-12,0],[22,0],[-30,0],[36,0]].forEach(function(o){ cands.push({anchor: right?'start':'end', dx: right?(win?20:12):-(win?20:12), dy:o[0]}); cands.push({anchor: right?'end':'start', dx: right?-(win?20:12):(win?20:12), dy:o[0]}); });
    var pick = null; for (var k=0;k<cands.length;k++){ var cd = cands[k]; var lx = cx+cd.dx, ly = cy+cd.dy; var bx1 = cd.anchor==='start'?lx:lx-w, bx2 = cd.anchor==='start'?lx+w:lx; var bb = {x1:bx1,x2:bx2,y1:ly-hgt+3,y2:ly+4};
      if (bx1 < L+2 || bx2 > W-2 || bb.y1 < 2 || bb.y2 > H-B-2) continue; if (!overlaps(bb)){ pick = {cd:cd, lx:lx, ly:ly, bb:bb}; break; } }
    if (!pick){ var cd0 = cands[0]; pick = {cd:cd0, lx:cx+cd0.dx, ly:cy+cd0.dy, bb:{x1:0,x2:0,y1:0,y2:0}}; }
    placed.push(pick.bb);
    g += '<text x="'+pick.lx+'" y="'+pick.ly+'" font-size="12.5" text-anchor="'+pick.cd.anchor+'" fill="'+(win?'#107c41':'#1b1a19')+'" font-weight="'+(win?700:400)+'">'+esc(label)+'</text>'; });
  g += '</svg>';
  $('#chart').innerHTML = g;
  $('#ctb').innerHTML = C.map(function(c, i){ var done = i < st.evaluated; var running = st.running && i===st.evaluated; var win = c.winner && st.evaluated>=C.length;
    return '<tr class="'+(win?'win':'')+'"><td>'+esc(c.name)+'</td><td>'+esc(c.change)+'</td><td>'+esc(c.model)+'</td><td>'+(done?c.score.toFixed(2):'—')+'</td><td>'+(done?c.cost.toFixed(0)+' units':'—')+'</td><td>'+(done?(win?(st.promoted?'<span class="st good">Promoted</span>':'<span class="st good">Best</span>'):'<span class="st">Scored</span>'):(running?'<span class="spin" style="display:inline-block;vertical-align:middle"></span> Evaluating':'Queued'))+'</td></tr>'; }).join('');
  var Rz = D.optimizer.result;
  if (st.promoted){ $('#resb').classList.add('on'); $('#resb').innerHTML = '<div>Winner promoted · simulated</div><b>Quality '+Rz.scoreFrom.toFixed(2)+' → '+Rz.scoreTo.toFixed(2)+' · relative cost per 1,000 runs '+Rz.costFrom+' → '+Rz.costTo+' units ('+Math.round((Rz.costTo-Rz.costFrom)/Rz.costFrom*100)+'%)</b><div style="font-size:13px;margin-top:4px">'+esc(Rz.note)+'</div><div class="simlbl">Simulated optimization run with illustrative values.</div>'; }
  if ($('#optPro')) $('#optPro').disabled = !(st.evaluated>=C.length) || st.promoted;
  if ($('#optRun')) $('#optRun').disabled = st.running || st.evaluated>=C.length;
}
async function runOpt(){ var st = S.optState; if (st.running) return; st.running = true; drawOpt();
  while (st.evaluated < D.optimizer.candidates.length){ await new Promise(function(r){ setTimeout(r, S.skip?30:700); }); st.evaluated++; drawOpt(); }
  st.running = false; drawOpt(); }
function promote(){ S.optState.promoted = true; S.optimized = true; drawOpt(); if (S.wsOpen) renderStream(); }

/* ---------- impact: value and before and after ---------- */
var SCN = [{k:'conservative', l:'Conservative'}, {k:'expected', l:'Expected'}, {k:'stretch', l:'Stretch'}];
function vInX(k){ var i = ((D.impact.value.inputs||{})[k])||{}; var v = Number(i.value); return isFinite(v) ? v : 0; }
function computeValueX(sk){
  var V = D.impact.value, s = V.scenarios[sk], perYear = vIn('volumePerMonth')*12;
  var hours = perYear * vIn('minutesPerItem')/60 * s.timeReduction * s.adoption, timeValue = hours * vIn('loadedRatePerHour');
  var avoided = perYear * vIn('errorRate') * s.errorReduction * s.adoption, qualityValue = avoided * vIn('costPerError');
  var annual = timeValue + qualityValue, inv = vIn('investment');
  return {perYear:perYear, hours:hours, timeValue:timeValue, avoided:avoided, qualityValue:qualityValue, annual:annual, capacity:hours/(Number(V.productiveHoursPerPerson)||1800), payback:(inv>0 && annual>0) ? inv/(annual/12) : null};
}
function money(v){ var c = D.impact.value.currencySymbol||'$'; if (v>=1e6) return c+(v/1e6).toFixed(1)+'M'; if (v>=1000) return c+Math.round(v/1000)+'K'; return c+Math.round(v); }
function dur(m){ if (m>=2880) return (Math.round(m/144)/10)+' days'; if (m>=90) return (Math.round(m/6)/10)+' hours'; return Math.round(m)+' min'; }
function baTotals(list){ var hands = 0, el = 0, ho = 0, sys = {}; list.forEach(function(s){ var t = Number(s.minutes)||0; hands += t; el += Math.max(Number(s.elapsed)||0, t); if (s.handoff) ho++; (s.systems||[]).forEach(function(x){ sys[x] = 1; }); }); return {hands:hands, elapsed:el, handoffs:ho, systems:Object.keys(sys).length}; }
function laneHTML(list, kind){
  return '<div class="lane2 '+kind+'">'+list.map(function(s, i){
    var ids = (s.agent ? [s.agent] : []).concat((s.agents||[]).filter(function(x){ return x!==s.agent; })), ags = ids.map(agent).filter(Boolean), a = ags[0] || null, cls = 'lst', style = '';
    if (a){ cls += ' ag'+(ags.length>1?' multi':''); style = ' style="--c:'+IQC[(a.iq||['fabric'])[0]]+'"'; } else if (s.human) cls += ' hu'; else if (kind==='after') cls += ' pe';
    var t = Number(s.minutes)||0, e = Math.max(Number(s.elapsed)||0, t);
    var time = a ? 'about '+dur(e) : ((t ? dur(t)+' hands-on' : '')+(e>t ? (t?' · ':'')+dur(e-t)+' waiting' : ''));
    var who = ags.length>1 ? ags[0].name+' +'+(ags.length-1) : (a ? a.name : (s.who||'')), whoAll = ags.length>1 ? ags.map(function(g){ return g.name; }).join(', ') : who;
    return '<div class="'+cls+'"'+style+'>'+(s.pain?'<span class="pain" title="'+esc(s.pain)+'">!</span>':'')+(s.human?'<span class="hub">'+GATE_SVG+'</span>':'')+'<b>'+esc(s.step)+'</b><span class="lw" title="'+esc(whoAll)+'">'+esc(who)+'</span>'+(ags.length>1?'<span class="lpar">'+ags.length+' together</span>':'')+'<span class="lt">'+esc(time)+'</span></div>'+(i<list.length-1?'<span class="lcn'+(s.handoff?' ho':'')+'"></span>':'');
  }).join('')+'</div>';
}
function openImpact(){
  if (!D.impact) return;
  if (!S.scn) S.scn = D.impact.value.defaultScenario || 'expected';
  $('#imph').innerHTML = '<h2>Impact · before and after with agents</h2><span class="sub">Illustrative estimate. See the Demo Guide for assumptions.</span><button class="x" data-close="impact" aria-label="Close">×</button>';
  drawImpact(); showModal('impact');
}
function drawImpactX(){
  var I = D.impact, V = I.value, B = I.beforeAfter, r = computeValue(S.scn), lo = computeValue('conservative'), hi = computeValue('stretch');
  var tb = baTotals(B.today), ta = baTotals(B.agents), LL = V.leverLabels||{};
  function pct(b, a){ return b>0 ? Math.round((1-a/b)*100)+'% less' : ''; }
  function fewer(b, a){ return b>a ? (b-a)+' fewer' : 'No change'; }
  function delta(l, b, a, note){ return '<div class="dl"><div class="dll">'+esc(l)+'</div><div class="dlb">'+esc(b)+'</div><div class="dla">'+esc(a)+'</div><div class="dln">'+esc(note)+'</div></div>'; }
  var share = r.annual>0 ? Math.round(r.timeValue/r.annual*100) : 0;
  var qual = (V.levers||[]).filter(function(l){ return l.text; });
  var h = '<div class="impg" data-tour="impact"><div class="impv"><div class="seg2" role="group" aria-label="Scenario">'+SCN.map(function(s){ return '<button class="'+(S.scn===s.k?'on':'')+'" data-scn="'+s.k+'">'+s.l+'</button>'; }).join('')+'</div>'+
    '<div class="ivl">Estimated annual value · '+esc(SCN.filter(function(s){ return s.k===S.scn; })[0].l)+'</div><div class="ivn" id="ivn">'+money(r.annual)+'</div><div class="ivr">Range '+money(lo.annual)+' to '+money(hi.annual)+' per year</div>'+
    '<div class="ivt"><div><b>'+(Math.round(r.hours/10)*10).toLocaleString('en-US')+'</b><span>hours returned per year</span></div><div><b>'+(Math.round(r.capacity*10)/10)+'</b><span>people-equivalents of time redirected to higher-value work</span></div>'+(r.avoided>=1?'<div><b>'+Math.round(r.avoided).toLocaleString('en-US')+'</b><span>'+esc(V.outcomeLabel||'costly outcomes')+' avoided per year</span></div>':'')+'</div>'+
    '<div class="ivb"><div class="ivbl"><span>'+esc(LL.time||'Time returned')+'</span><b>'+money(r.timeValue)+'</b></div><div class="bar"><i style="width:'+share+'%"></i></div>'+(r.qualityValue>0?'<div class="ivbl"><span>'+esc(LL.quality||'Fewer costly outcomes')+'</span><b>'+money(r.qualityValue)+'</b></div><div class="bar q"><i style="width:'+(100-share)+'%"></i></div>':'')+'</div>'+
    (qual.length?'<div class="ivq"><b>Described, not valued</b>'+qual.map(function(l){ return '<div>'+esc(l.label)+': '+esc(l.text)+'</div>'; }).join('')+'</div>':'')+
    '<div class="ivf">'+(r.payback?'Payback in about '+(Math.round(r.payback*10)/10)+' months on the first-year investment entered. ':'Payback appears when a first-year investment is added in the Demo Guide. ')+'Every figure is computed from the assumptions in the Demo Guide.</div></div>'+
    '<div class="impl"><div class="dls">'+delta('Elapsed time', dur(tb.elapsed), dur(ta.elapsed), pct(tb.elapsed, ta.elapsed))+delta('Hands-on time', dur(tb.hands), dur(ta.hands), pct(tb.hands, ta.hands))+delta('Handoffs between people', tb.handoffs, ta.handoffs, fewer(tb.handoffs, ta.handoffs))+delta('Systems a person touches', tb.systems, ta.systems, fewer(tb.systems, ta.systems))+'</div>'+
    '<div class="lanet"><b>'+esc(B.title||'The same work, today and with agents')+'</b><span class="lleg"><i class="pain">!</i>Pain point<i class="lho"></i>Handoff between people<i class="lhu"></i>Human decision</span></div>'+
    '<div class="laneh">Today</div>'+laneHTML(B.today, 'before')+'<div class="laneh">With agents</div>'+laneHTML(B.agents, 'after')+
    ((B.staysHuman||[]).length?'<div class="stay"><b>What stays human</b>'+B.staysHuman.map(function(x){ return '<span>'+esc(x)+'</span>'; }).join('')+'</div>':'')+'</div></div>';
  $('#impb').innerHTML = h;
  $$('#impb [data-scn]').forEach(function(b){ b.onclick = function(){ S.scn = b.getAttribute('data-scn'); drawImpact(); }; });
}

/* ---------- Microsoft Copilot finale ---------- */
var ICO = {
  grid:'<svg width="18" height="18" viewBox="0 0 20 20" fill="#444"><circle cx="4" cy="4" r="1.6"/><circle cx="10" cy="4" r="1.6"/><circle cx="16" cy="4" r="1.6"/><circle cx="4" cy="10" r="1.6"/><circle cx="10" cy="10" r="1.6"/><circle cx="16" cy="10" r="1.6"/><circle cx="4" cy="16" r="1.6"/><circle cx="10" cy="16" r="1.6"/><circle cx="16" cy="16" r="1.6"/></svg>',
  search:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#444" stroke-width="1.6"><circle cx="8.5" cy="8.5" r="5.5"/><path d="M13 13l4.5 4.5"/></svg>',
  plus:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#333" stroke-width="1.6"><path d="M10 4v12M4 10h12"/></svg>',
  lib:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#444" stroke-width="1.5"><path d="M3 3v14M7 3v14M11 4l4 13"/></svg>',
  plug:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#444" stroke-width="1.5"><path d="M4 8h4V4h4v4h4v4h-4v4H8v-4H4z"/></svg>',
  auto:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#444" stroke-width="1.5"><path d="M4 10a6 6 0 0110-4.5L16 7M16 10a6 6 0 01-10 4.5L4 13"/></svg>',
  book:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#444" stroke-width="1.5"><path d="M3 5h5l2 2h7v9H3z"/></svg>',
  mic:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#333" stroke-width="1.5"><rect x="7" y="3" width="6" height="9" rx="3"/><path d="M4 10a6 6 0 0012 0M10 16v2"/></svg>',
  wave:'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="#fff" stroke-width="1.6"><path d="M4 8v4M7 5v10M10 7v6M13 4v12M16 8v4"/></svg>',
  shield:'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="#107c41" stroke-width="1.6"><path d="M10 2l6 3v5c0 4-3 6.5-6 8-3-1.5-6-4-6-8V5z"/><path d="M7 10l2 2 4-4"/></svg>',
  acts:'<span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="7" width="9" height="10" rx="2"/><path d="M13 7V5a2 2 0 00-2-2H6a2 2 0 00-2 2v7a2 2 0 002 2h1"/></svg></span><span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9v8H3V9zM6 9l3-6c1.2 0 2 .9 2 2v3h4.6a1.6 1.6 0 011.6 1.9l-1.1 5.6a1.6 1.6 0 01-1.6 1.5H6"/></svg></span><span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 11V3H3v8zM6 11l3 6c1.2 0 2-.9 2-2v-3h4.6a1.6 1.6 0 001.6-1.9l-1.1-5.6A1.6 1.6 0 0014.5 3H6"/></svg></span><span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M16 10a6 6 0 11-1.8-4.3M16 3v3.5h-3.5"/></svg></span><span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="4.5" cy="10" r=".9" fill="#605e5c"/><circle cx="10" cy="10" r=".9" fill="#605e5c"/><circle cx="15.5" cy="10" r=".9" fill="#605e5c"/></svg></span><span><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="10" cy="10" r="7"/><path d="M10 9v5M10 6.5v.2"/></svg></span>'
};
var TEAMS_ICON = '<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="2" y="5" width="16" height="16" rx="3" fill="#5B5FC7"/><path d="M6 9.5h8M10 9.5v8" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cx="21" cy="8" r="3" fill="#7B83EB"/><rect x="18" y="12" width="7" height="8" rx="3" fill="#7B83EB"/></svg>';
var MAIL_ICON = '<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="2" y="5" width="22" height="16" rx="3" fill="#0F6CBD"/><path d="M3 7l10 7 10-7" stroke="#fff" stroke-width="1.8" fill="none"/></svg>';
function cit(id){ return (D.m365.citations||[]).filter(function(c){ return c.id===id; })[0]; }
function uniq(a){ var o = []; a.forEach(function(x){ if (o.indexOf(x)<0) o.push(x); }); return o; }
function mwait(ms){ return new Promise(function(r){ setTimeout(r, S.skip ? 10 : Math.round(ms*0.9/(S.pace||1))); }); }
function scrollC(){ var b = $('#cbody'); if (b) b.scrollTop = b.scrollHeight; }
function citeNo(t, cid){ return (t.cites||[]).indexOf(cid) + 1; }
function cmBtn(i, cid, t){ var c = cit(cid), n = citeNo(t, cid); if (!c || !n) return ''; return '<button class="cm" data-cm="'+i+':'+esc(cid)+'" title="'+esc(c.title)+'" style="--c:'+IQC[c.iq]+'">'+n+'</button>'; }
function mdCite(s, t, i){ var out = esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>'); return out.replace(/\[\[([A-Za-z0-9_-]+)\]\]/g, function(_, cid){ return cmBtn(i, cid, t); }); }
function openM365(){
  var M = D.m365; var p = D.meta.persona||{};
  S.m365 = {turn:0, src:false, phase:'hello', srcTurn:0, open:null, tab:'refs', busy:false};
  $('#m365').innerHTML = '<div class="mcap"><b>'+esc(M.caption)+'</b><span class="sp"></span><span style="opacity:.8">Simulated Microsoft Copilot experience</span>'+paceCtl()+'<button class="x" data-close="m365" aria-label="Close">×</button></div>'+
   '<div class="cop" id="cop"><div class="crail"><div class="cbrand"><b>Copilot</b><span class="cicons">'+ICO.grid+ICO.search+'</span></div><div class="seg"><span class="on">Home</span><span>Code</span><span>Autopilot</span></div>'+
   '<ul class="cnav"><li class="on">'+ICO.plus+'New</li><li>'+ICO.search+'Search</li><li>'+ICO.lib+'Library</li><li>'+ICO.plug+'Plugins</li><li>'+ICO.auto+'Automations</li><li>'+ICO.book+'Notebooks</li></ul>'+
   '<div class="csec">Pinned</div><ul class="cnav">'+M.pinned.map(function(n){ var me = n===M.agentName; return '<li'+(me?' style="font-weight:600"':'')+'><span class="pin" style="background:'+(me?'var(--brand)':'linear-gradient(135deg,#7fb2ff,#b98cff)')+'"></span>'+esc(n)+'</li>'; }).join('')+'</ul>'+
   '<div class="csec">Projects</div><ul class="cnav"><li>View all projects</li></ul><div class="csec">Recent</div><ul class="cnav">'+M.recent.map(function(n){ return '<li style="font-size:13.5px">'+esc(n)+'</li>'; }).join('')+'</ul>'+
   '<div class="cuser"><span class="avt">'+esc(initials(p.name||'User'))+'</span><div><span class="wk">Work</span>'+esc(p.name||'')+'<small>Microsoft Copilot</small></div></div></div>'+
   '<div class="cmain"><div class="ctop"><span>Work IQ</span><span class="dd">Auto ▾</span><span class="sp"></span><button class="mlab" id="mlab" aria-label="Enterprise data protection">'+ICO.shield+'</button><div class="mlpop" id="mlpop" role="dialog" aria-label="Sensitivity label"></div><span style="color:#444">⟳</span><span style="color:#444">⋯</span></div><div class="cbody" id="cbody"></div><div class="cfoot" id="cfoot"></div></div>'+
   '<div class="cside" id="cside" data-tour="m365src"></div></div>';
  $$('#m365 [data-close]').forEach(function(b){ b.onclick = function(){ hideModal('m365'); }; });
  showModal('m365'); helloView(); if ($('#mlab')) $('#mlab').onclick = toggleLabelPop; setTimeout(function(){ playTurn(0); }, S.skip?10:700);
}
function helloViewX(){
  $('#cbody').innerHTML = '<div class="chello" data-tour="m365"><h2>'+esc(D.m365.greeting||'Hello, what can I do for you?')+'</h2><div class="comp"><div class="ph" id="cph">Message Copilot</div><div class="crow">'+ICO.plus+'<div class="tg"><span class="on">Chat</span><span>Cowork</span></div><span class="sp"></span>'+ICO.mic+'<span style="font-size:18px">ılıl</span></div></div><div class="aig">AI-generated content may be incorrect</div></div>';
  $('#cfoot').innerHTML = '';
}
async function typeInto(el, text){ if (typeof igType7==='function') return igType7(el, text, 2, 9); el.classList.add('typed'); el.textContent = ''; for (var i=0;i<text.length;i++){ el.textContent += text[i]; if (!S.skip) await new Promise(function(r){ setTimeout(r, 16); }); } }
var THINK_ICO = '<svg class="mtpi" width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="#7B5CD6" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7.5 14.5h5M8 17h4M10 3a5 5 0 00-3 9c.6.5 1 1.2 1 2h4c0-.8.4-1.5 1-2a5 5 0 00-3-9z"/></svg>';
var TB_ICO = '<svg width="13" height="13" viewBox="0 0 20 20" fill="none" stroke="#605e5c" stroke-width="1.6" stroke-linejoin="round"><rect x="2.5" y="6.5" width="15" height="10" rx="2"/><path d="M7 6.5v-2h6v2M2.5 10.5h15"/></svg>';
function tbShort(id){ var n = tbName(id)||''; return /Enterprise Toolbox$/.test(n) ? 'Enterprise Toolbox' : n; }
function mAv(a){ return '<span class="mav" style="background:'+(RTC[a.runtime]||'#605e5c')+'" title="'+esc(a.name)+'">'+esc(initials(a.name))+'</span>'; }
function chatAgent(){ var M = D.m365; return AG.filter(function(x){ return x.name===M.agentName; })[0] || AG[0]; }
function turnAgents(t){ return uniq((t.steps||[]).map(function(s){ return s.agent; }).filter(Boolean)).map(agent).filter(Boolean); }
function firstName(){ var p = D.meta.persona||{}; return firstOf(p.name||'you'); }
function composeText(t){
  if (t.compose) return t.compose; var f = firstName(), n = (t.cites||[]).length;
  if (t.card) return 'Drafted the '+(t.card.kind==='mail'?'email':'Teams post')+'. Nothing is sent until '+f+' selects '+(t.card.primary||'Post')+'.';
  return 'Wrote the answer with '+n+' citation'+(n===1?'':'s')+', using only what '+f+' may see.';
}
function mSummaryHTML(t){
  var ca = chatAgent();
  var rows = (t.steps||[]).map(function(s){ var a = agent(s.agent) || ca;
    return '<tr><td class="mca">'+mAv(a)+'<b>'+esc(a.name)+'</b>'+(a.id!==ca.id?'<span class="ma2a" title="Called by '+esc(ca.name)+', agent to agent">A2A</span>':'')+'</td><td class="mcc"><div class="mch">'+TB_ICO+'<span class="mtbx" title="'+esc(tbName(s.toolbox)||'')+'">'+esc(tbShort(s.toolbox))+'</span><span class="marr">›</span><span class="mtool" style="--c:'+IQC[s.iq]+'"><i></i>'+esc(s.tool||IQN[s.iq])+'</span></div></td><td class="mct"><span class="mok">✓</span>'+(s.secs?'<small>'+s.secs+'s</small>':'')+'</td></tr>'; }).join('');
  rows += '<tr class="mcr"><td class="mca">'+mAv(ca)+'<b>'+esc(ca.name)+'</b></td><td class="mcc">'+esc(composeText(t))+'</td><td class="mct"><span class="mok">✓</span><small>1s</small></td></tr>';
  return '<table class="msumt">'+rows+'</table>';
}
async function typeFast(el, text){ if (!el) return; if (typeof igType7==='function') return igType7(el, text, 8, 14, true); if (S.skip){ el.textContent = text; return; } for (var c=3; c<text.length+3; c+=3){ el.textContent = text.slice(0, c); await new Promise(function(r){ setTimeout(r, 16); }); } }
function fmtV(v, u){ if (u==='$') return v>=1e6 ? '$'+(v/1e6).toFixed(1)+'M' : (v>=1000 ? '$'+Math.round(v/1000)+'K' : '$'+v); if (u==='%') return v+'%'; return String(v); }
function visualHTML(v, t, i){
  var mx = Math.max.apply(null, v.rows.map(function(r){ return r.value; }));
  return '<div class="cvis" data-tour="m365vis"><div class="cvh"><span>'+esc(v.title)+'</span>'+(v.cite?cmBtn(i, v.cite, t):'')+'</div>'+v.rows.map(function(r){ var w = Math.max(3, Math.round(r.value/mx*100)); return '<div class="cvr'+(r.hl?' hl':'')+'"><span class="cvl">'+esc(r.label)+'</span><span class="cvb"><i style="width:'+w+'%"></i></span><span class="cvv">'+esc(r.display || fmtV(r.value, v.unit))+'</span></div>'; }).join('')+'<div class="cvf">'+iqChip('fabric')+' '+esc(v.note||'')+'</div></div>';
}
function cardHTML(c, t, i){
  return '<div class="acard" id="ac'+i+'"><div class="ach2">'+(c.kind==='mail'?MAIL_ICON:TEAMS_ICON)+'<div><b>'+esc(c.title)+'</b><span>'+esc(c.to)+'</span></div><span class="adr">Draft · not sent</span></div><div class="acb">'+(c.lines||[]).map(function(l){ return '<p>'+mdCite(l, t, i)+'</p>'; }).join('')+'</div><div class="acf" id="acf'+i+'"><button class="btn primary sm" data-acgo="'+i+'">'+esc(c.primary||'Post')+'</button><button class="btn sm">'+esc(c.secondary||'Edit')+'</button><span class="acn">Nothing is sent until you select '+esc(c.primary||'Post')+'.</span></div></div>';
}
function bindTurnX(i){
  var root = $('#am'+i); if (!root) return;
  $$('[data-md]', root).forEach(function(b){ b.onclick = function(){ var mt = $('#mt'+i); if (mt) mt.classList.toggle('cmp'); }; });
  $$('[data-mt]', root).forEach(function(b){ b.onclick = function(){ var mt = $('#mt'+i); if (!mt) return; var closed = mt.classList.toggle('closed'); b.setAttribute('aria-expanded', closed ? 'false' : 'true'); }; });
  $$('[data-cm]', root).forEach(function(b){ b.onclick = function(){ var p = b.getAttribute('data-cm').split(':'); openSources(+p[0], p[1]); }; });
  $$('[data-srcbtn]', root).forEach(function(b){ b.onclick = function(){ var st = S.m365; if (st.src && st.srcTurn===i){ closeSources(); return; } openSources(i, null); }; });
  $$('[data-acgo]', root).forEach(function(b){ b.onclick = function(){ var c = D.m365.turns[i].card; $('#acf'+i).innerHTML = '<span class="st good">✓ '+esc(c.done||(c.kind==='mail'?'Sent':'Posted'))+'</span><span class="acn">Simulated: nothing was actually sent.</span>'; var ad = $('#ac'+i+' .adr'); if (ad) ad.textContent = 'Posted'; }; });
}
function openSources(i, cid){ var st = S.m365; if (!st) return; st.src = true; st.srcTurn = i; st.open = cid || null; st.tab = 'refs'; $('#cop').classList.add('src'); drawSources(); }
function closeSources(){ var st = S.m365; if (!st) return; st.src = false; $('#cop').classList.remove('src'); $$('#conv .cm').forEach(function(x){ x.classList.remove('on'); }); }
function toggleSources(){ var st = S.m365; if (!st) return; if (st.src) closeSources(); else openSources(Math.max(0, st.turn-1), null); }

/* ---------- modals ---------- */
var openModals = [];
function showModal(id){ $('#mback').classList.add('on'); $('#'+id).classList.add('on'); if (openModals.indexOf(id)<0) openModals.push(id); }
function hideModal(id){ $('#'+id).classList.remove('on'); openModals = openModals.filter(function(x){ return x!==id; }); if (!openModals.length) $('#mback').classList.remove('on'); if (id==='arch') clearLit(); if (id==='m365') S.m365 = null; }
function hideAll(){ openModals.slice().forEach(hideModal); }

/* ---------- reset ---------- */
function resetScenario(keepOpen){ S.token++; S.runs = {}; S.chats = {}; S.kpi = null; S.optimized = false; S.optState = null; S.skip = false; if (keepOpen && S.wsOpen) renderWorkspace(); renderDashSafe(); }
function resetAll0(){ endTour(); hideAll(); S.filters = {}; S.search = ''; S.scroll = 0; S.selected = SC.recordId; resetScenario(false); if (S.wsOpen) closeWorkspace(); else renderDash(); }
function renderDashSafe(){ if (!S.wsOpen) renderDash(); }

/* ---------- tour ---------- */
var TT = D.tour || [];
function startTour(){ S.tour = 0; showTour(); }
function endTour(){ S.tour = -1; $('#tspot').style.display = 'none'; $('#ttip').style.display = 'none'; }
function ensure(target){
  var dashT = ['kpis','alerts','queue','preview','launch','scenario-row','iqpill','experiences'];
  var wsT = /^(stepper|roster|agent:|finding:|guardrail|hitl|execute|monitor|nextbar|chat)/;
  if (dashT.indexOf(target)>=0){ hideAll(); if (S.wsOpen) closeWorkspace(); return; }
  if (wsT.test(target)){
    hideAll(); if (!S.wsOpen){ S.selected = SC.recordId; S.wsOpen = true; $('#ov').classList.add('on'); $('#ws').classList.add('on'); renderWorkspace(); }
    var need = null;
    if (/^(agent|finding):/.test(target)){ var a = agent(target.split(':')[1]); if (a && R().agentState[a.id]!=='done') need = {investigates:'investigates', alternatives:'alternatives', coordinates:'coordinates', executes:'executes', monitors:'monitors'}[a.stage]; }
    if (target==='hitl' && R().stageIdx<3) need = 'decision';
    if (target==='guardrail' && SC.guardrail){ var ga = agent(SC.guardrail.afterAgent); if (ga && R().agentState[ga.id]!=='done') need = ga.stage; }
    if ((target==='execute'||target==='monitor'||target==='nextbar') && !R().done) need = 'done';
    if (target==='stepper' && !R().started) need = 'investigates';
    if (need) fastForward(need==='done'?'done':need);
    /* a finding lives in its agent's reasoning: open it so the tour can point at the step that returned it */
    if (/^finding:/.test(target) && IG && typeof igRs==='function'){ var fa = agent(target.split(':')[1]), rso = igRs(); if (fa && !rso.open[fa.id]){ rso.open[fa.id] = true; rso.shut[fa.id] = 1; var rse = $('#rsn-'+fa.id); if (rse) rse.outerHTML = igRsHTML(fa); } }
    return;
  }
  if (target==='sources'){ if (!$('#kp').classList.contains('on')){ hideAll(); openKnowledge(); } return; }
  if (target==='arch'){ if (!$('#arch').classList.contains('on') || S.archTab!=='platform'){ hideAll(); openArch('platform'); } return; }
  if (target==='workflow' || target==='ontology' || target==='harness' || target==='foundryiq'){ var tb = {workflow:'workflow', ontology:'fabric', harness:'harness', foundryiq:'foundry'}[target]; if (!$('#arch').classList.contains('on') || S.archTab!==tb){ hideAll(); openArch(tb); } return; }
  if (target==='impact'){ if (!$('#impact').classList.contains('on')){ hideAll(); openImpact(); } return; }
  if (target==='optchart'){ if (!$('#opt').classList.contains('on')){ hideAll(); openOpt(); } return; }
  if (target==='m365' || target==='m365src'){ if (!$('#m365').classList.contains('on')){ hideAll(); openM365(); } return; }
}
function tourEl(target){
  if (target==='arch') return $('#archb .platform') || $('#archb');
  if (target==='chat') return $('#chat');
  if (target==='stepper') return $('#stepper');
  return $('[data-tour="'+target+'"]');
}
function showTour(){
  if (S.tour<0 || S.tour>=TT.length){ endTour(); return; }
  var t = TT[S.tour]; ensure(t.target);
  setTimeout(function(){
    var el = tourEl(t.target); var sp = $('#tspot'), tip = $('#ttip');
    if (el && el.scrollIntoView) el.scrollIntoView({block:'center', behavior:'instant'});
    var r = el ? el.getBoundingClientRect() : {left:innerWidth/2-150, top:innerHeight/2-60, width:300, height:120};
    sp.style.display = 'block'; sp.style.left = (r.left-6)+'px'; sp.style.top = (r.top-6)+'px'; sp.style.width = (r.width+12)+'px'; sp.style.height = (r.height+12)+'px';
    tip.className = 'ttip'+(t.iq?' '+t.iq:''); tip.style.display = 'block';
    tip.innerHTML = '<div class="th">'+(t.iq?'Powered by '+IQN[t.iq]:'Guided tour')+'</div><h4>'+esc(t.title)+'</h4><p>'+esc(t.body)+'</p><div class="tb"><span class="cnt">'+(S.tour+1)+' of '+TT.length+'</span><span><button class="btn sm" id="tPrev"'+(S.tour===0?' disabled':'')+'>Back</button> <button class="btn sm primary" id="tNext">'+(S.tour===TT.length-1?'Finish':'Next')+'</button> <button class="btn sm" id="tEnd">End</button></span></div>';
    var tw = 340, th = tip.offsetHeight || 170; var left = Math.min(Math.max(12, r.left), innerWidth - tw - 12); var top = r.top + r.height + 14;
    if (top + th > innerHeight - 10) top = Math.max(10, r.top - th - 14);
    if (top < 10) top = Math.min(innerHeight - th - 10, r.top + 20);
    tip.style.left = left+'px'; tip.style.top = top+'px';
    $('#tPrev').onclick = function(){ S.tour--; showTour(); }; $('#tNext').onclick = function(){ S.tour++; showTour(); }; $('#tEnd').onclick = endTour;
  }, 260);
}

/* ---------- keys + boot ---------- */
function bind(){
  $$('[data-close]').forEach(function(b){ b.onclick = function(){ hideModal(b.getAttribute('data-close')); }; });
  document.addEventListener('click', function(e){ var b = e.target && e.target.closest ? e.target.closest('[data-close]') : null; if (b) hideModal(b.getAttribute('data-close')); });
  $('#mback').onclick = function(){ var top = openModals[openModals.length-1]; if (top) hideModal(top); };
  $('#apPrev').onclick = function(){ playMove(-1); };
  $('#apNext').onclick = function(){ playMove(1); };
  $('#apAll').onclick = function(){ playMove(0); };
  document.addEventListener('keydown', function(e){
    if (e.target && (e.target.tagName==='INPUT' || e.target.tagName==='SELECT' || e.target.tagName==='TEXTAREA')) return;
    var k = e.key;
    if (S.tour>=0 && (k==='ArrowRight' || k==='ArrowLeft')){ S.tour += (k==='ArrowRight'?1:-1); if (S.tour<0) S.tour = 0; showTour(); return; }
    if (k==='Escape'){ if (S.tour>=0){ endTour(); return; } var top = openModals[openModals.length-1]; if (top){ hideModal(top); return; } if ($('#help').classList.contains('on')){ $('#help').classList.remove('on'); return; } if (S.wsOpen) closeWorkspace(); return; }
    var lk = k.toLowerCase();
    if (lk==='t') startTour(); else if (lk==='a') { hideAll(); openArch(archTabs()[0].k); } else if (lk==='k') { hideAll(); openKnowledge(); } else if (lk==='i') { hideAll(); openImpact(); } else if (lk==='o') { hideAll(); openOpt(); } else if (lk==='m') { hideAll(); openM365(); } else if (lk==='s') skipAnim(); else if (lk==='r') resetAll(); else if (k==='?') $('#help').classList.toggle('on');
  });
  window.addEventListener('resize', function(){ if ($('#arch').classList.contains('on')){ if (S.archTab==='workflow') drawWorkflow(); if (S.archTab==='fabric') drawOnto(); if (S.archTab==='foundry'){ fqDraw(); fqLight(); } } if (S.tour>=0) showTour(); });
}
/* ===== Additions: the Copilot data question, honest agent time and the experiences ===== */
var SRC_NOTE = 'Illustrative sources, shown for demo purposes. Public web pages, where listed, are real.';
/* ===== Copilot: data question first, thinking that collapses, references collapsed, sensitivity labels ===== */
function isData(t){ return !!(t && t.kind==='data'); }
function fmtDur(s){ s = Math.max(0, Math.round(+s||0)); if (s<60) return s+'s'; var m = Math.floor(s/60), r = s%60; if (m<60) return m+'m'+(r?' '+r+'s':''); var h = Math.floor(m/60); return h+'h '+(m%60)+'m'; }
function turnSecs(t){ var n = 0; (t.steps||[]).forEach(function(s){ n += (+s.secs||0); }); return n + composeSecs(t); }
function composeSecs(t){ return t.composeSecs!=null ? (+t.composeSecs||1) : (isData(t) ? 3 : 4); }
function reasonLabel(t){ return 'Reasoning for '+fmtDur(turnSecs(t)); }
function paceMs(secs){ if (typeof igPace7==='function') return igPace7(secs); var p = igSpd(); return Math.round(Math.min(6500, Math.max(700, 650 + 520*Math.sqrt(Math.max(0.5, +secs||1))))/p); }
function setClk(i, n){ var c = $('#mclk'+i); if (c) c.textContent = '· '+fmtDur(n); }
function animClk(i, from, to, ms){ return new Promise(function(res){ if (S.skip){ setClk(i, to); return setTimeout(res, 10); } var t0 = Date.now(); var iv = setInterval(function(){ var f = Math.min(1, (Date.now()-t0)/ms); setClk(i, from + (to-from)*f); if (f>=1 || !S.m365){ clearInterval(iv); res(); } }, 90); }); }
var COP_AV = '<span class="mav cav" title="Microsoft Copilot"><svg width="14" height="14" viewBox="0 0 20 20" aria-hidden="true"><defs><linearGradient id="cpg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2A7BE4"/><stop offset=".5" stop-color="#7B5CD6"/><stop offset="1" stop-color="#E2489B"/></linearGradient></defs><path d="M10 1.5c4.7 0 8.5 3.8 8.5 8.5s-3.8 8.5-8.5 8.5S1.5 14.7 1.5 10 5.3 1.5 10 1.5z" fill="url(#cpg)"/><path d="M6.2 10.4c1.3-2.9 3.4-4.4 6.6-4.6-1 1.2-1.6 2.6-1.6 4.2 0 1.6.6 3 1.6 4.2-3.2-.2-5.3-1.5-6.6-3.8z" fill="#fff" opacity=".92"/></svg></span>';
var SM_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="1" width="14" height="14" rx="3" fill="#F2C811"/><path d="M4.5 4.5h7M4.5 8h7M4.5 11.5h4.5" stroke="#5c4500" stroke-width="1.4" stroke-linecap="round"/></svg>';
function lblShield(color, sz){ sz = sz||16; return '<svg width="'+sz+'" height="'+sz+'" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1.6l7 2.8v5c0 4.3-3 7.5-7 9-4-1.5-7-4.7-7-9v-5z" fill="'+(color||'#E8912D')+'"/><rect x="7.3" y="9" width="5.4" height="4.6" rx="1" fill="#1b1a19"/><path d="M8.3 9V7.9a1.7 1.7 0 013.4 0V9" stroke="#1b1a19" stroke-width="1.3" fill="none"/></svg>'; }
function labelInfo(n){ var L = (D.m365.labels||[]); for (var k=0;k<L.length;k++) if (L[k].name===n) return L[k]; return {name:n}; }
function labelRank(n){ var L = (D.m365.labels||[]); for (var k=0;k<L.length;k++) if (L[k].name===n) return L[k].rank!=null ? +L[k].rank : k; return -1; }
function lblChip(n){ if (!n) return ''; var L = labelInfo(n); return '<span class="lblc" title="Sensitivity label: '+esc(n)+'">'+lblShield(L.color, 13)+esc(n)+'</span>'; }
function updLabel(upto){ var best = null, br = -1; for (var j=0;j<=upto;j++){ var t = D.m365.turns[j]; if (!t) continue; (t.cites||[]).forEach(function(cid){ var c = cit(cid); if (c && c.label){ var r = labelRank(c.label); if (r>br){ br = r; best = c.label; } } }); } if (S.m365) S.m365.label = best; drawLabelBtn(); }
function drawLabelBtn(){ var b = $('#mlab'); if (!b) return; var n = S.m365 && S.m365.label; b.classList.toggle('on', !!n); b.innerHTML = n ? lblShield(labelInfo(n).color, 20) : ICO.shield; b.setAttribute('aria-label', n ? 'Conversation sensitivity label: '+n : 'Enterprise data protection applies to this chat'); b.title = n ? n : 'Enterprise data protection applies to this chat'; }
function toggleLabelPop(e){ if (e) e.stopPropagation(); var p = $('#mlpop'); if (!p) return; if (p.classList.contains('on')){ p.classList.remove('on'); return; } var n = S.m365 && S.m365.label, L = n ? labelInfo(n) : null;
  p.innerHTML = (L ? '<b>'+esc(L.name)+'</b><p>'+esc(L.desc||'This conversation uses labeled content. The most restrictive label applies, and anything you create from it inherits the label.')+'</p><hr>' : '<b>No sensitivity label yet</b><p>When Copilot uses labeled content, the most restrictive label shows here and applies to the whole conversation.</p><hr>')+'<div class="edp">'+'<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2l6.5 2.6v4.7c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V4.6z" fill="none" stroke="#107c41" stroke-width="1.6"/><path d="M7 10l2.2 2.2L13.3 8" stroke="#107c41" stroke-width="1.6" fill="none" stroke-linecap="round"/></svg><span><u>Enterprise data protection</u> applies to this chat.</span></div>';
  p.classList.add('on'); }
document.addEventListener('click', function(e){ var p = $('#mlpop'); if (p && p.classList.contains('on') && !(e.target.closest && (e.target.closest('#mlpop') || e.target.closest('#mlab')))) p.classList.remove('on'); });
function thinkHeadX(t, i, done){
  if (!done) return '<div class="mth"><span class="spin"></span><span class="mtl">Thinking</span><span class="mclk" id="mclk'+i+'"></span><span class="sp"></span><span class="mavs" id="mavs'+i+'">'+(isData(t)?COP_AV:'')+'</span></div>';
  var right = isData(t) ? '<span class="msum">'+SM_ICON+' Power BI semantic model · Work IQ</span>' : '<span class="mavs">'+turnAgents(t).map(mAv).join('')+'</span>';
  return '<button class="mth" data-mt="'+i+'" aria-expanded="false"><span class="mtl">'+esc(reasonLabel(t))+'</span><span class="mchev">›</span><span class="sp"></span>'+right+'</button>';
}
function thinkBodyX(t, i){
  var top;
  if (isData(t)){ var P = t.pbi||{};
    top = '<div class="mta">'+COP_AV+'<div><b>Microsoft Copilot</b><span>Answers from your Power BI semantic models with '+esc(firstName())+'\u2019s own access. No agent and no toolbox: this is Fabric IQ in Microsoft Copilot.</span></div></div>';
  } else { var ca = chatAgent();
    top = '<div class="mta">'+mAv(ca)+'<div><b>'+esc(ca.name)+'</b><span>'+esc(RTN[ca.runtime]||'Foundry agent')+(ca.framework?' · '+esc(ca.framework):'')+(ca.model?' · '+esc(ca.model)+' model':'')+' · running in Microsoft Copilot with '+esc(firstName())+'\u2019s permissions</span></div></div>';
  }
  return '<div class="mtb">'+top+(t.thought ? '<div class="mtp">'+THINK_ICO+'<div><b>Plan</b><span id="mtp'+i+'"></span></div></div>' : '')+'<ol class="mts" id="mts'+i+'"></ol></div>';
}
function dataChip(s, t){ var P = t.pbi||{};
  if (s.kind==='work') return '<span class="mtool" style="--c:'+IQC.work+'"><i></i>Work IQ · '+esc(s.tool||'your files, chats, meetings and email')+'</span>';
  if (s.kind==='search') return '<span class="mtbx pbic">'+PBI_ICON+'Power BI search</span><span class="marr">›</span><span class="mtool" style="--c:'+IQC.fabric+'"><i></i>'+esc(s.tool||('Report: '+(P.report||'')))+'</span>';
  return '<span class="mtbx pbic">'+SM_ICON+'Semantic model</span><span class="marr">›</span><span class="mtool" style="--c:'+IQC.fabric+'"><i></i>'+esc(s.tool||P.model||'')+'</span>';
}
function mStepHTMLX(s, i, k, t){
  var long = (+s.secs||0)>=45, bar = long ? '<div class="mprog"><i></i></div>' : '';
  if (isData(t)) return '<li class="mstep" data-k="'+k+'"><div class="ms1">'+COP_AV+'<span class="mtx"><span class="mdo">'+esc(s.text)+'</span></span><span class="mst"><span class="spin"></span></span></div><div class="ms2">'+dataChip(s, t)+'</div>'+bar+(s.result ? '<div class="ms3">'+esc(s.result)+' '+(s.cites||[]).map(function(c){ return cmBtn(i, c, t); }).join('')+'</div>' : '')+'</li>';
  var ca = chatAgent(), a = agent(s.agent) || ca;
  return '<li class="mstep" data-k="'+k+'"><div class="ms1">'+mAv(a)+'<span class="mtx"><b>'+esc(a.name)+'</b>'+(a.id!==ca.id?'<span class="ma2a" title="Called by '+esc(ca.name)+', agent to agent">A2A</span>':'')+' <span class="mdo">'+esc(s.text)+'</span></span><span class="mst"><span class="spin"></span></span></div>'+
    '<div class="ms2">'+TB_ICO+'<span class="mtbx" title="'+esc(tbName(s.toolbox)||'')+'">'+esc(tbShort(s.toolbox))+'</span><span class="marr">›</span><span class="mtool" style="--c:'+IQC[s.iq]+'"><i></i>'+esc(s.tool||IQN[s.iq])+'</span></div>'+bar+
    (s.result ? '<div class="ms3">'+esc(s.result)+' '+(s.cites||[]).map(function(c){ return cmBtn(i, c, t); }).join('')+'</div>' : '')+'</li>';
}
function mCompHTMLX(t){ if (isData(t)){ var n = (t.cites||[]).length; return '<li class="mstep mcomp" data-k="c"><div class="ms1">'+COP_AV+'<span class="mtx"><span class="mcx">'+esc(t.compose||('Wrote the answer with '+n+' citation'+(n===1?'':'s')+', using only the rows and columns '+firstName()+' may see.'))+'</span></span><span class="mst"><span class="spin"></span></span></div></li>'; }
  var ca = chatAgent(); return '<li class="mstep mcomp" data-k="c"><div class="ms1">'+mAv(ca)+'<span class="mtx"><b>'+esc(ca.name)+'</b> <span class="mcx">'+esc(composeText(t))+'</span></span><span class="mst"><span class="spin"></span></span></div></li>'; }
function mDone(li, secs){ if (!li) return; li.classList.add('done'); var m = li.querySelector('.mst'); if (m) m.innerHTML = '<span class="mok">✓</span>'+(secs?'<small>'+fmtDur(secs)+'</small>':''); var b = li.querySelector('.mprog i'); if (b){ b.style.transitionDuration = '0ms'; b.style.width = '100%'; } }
async function playTurn(i){
  var t = D.m365.turns[i]; if (!t || !S.m365) return; var st = S.m365; if (st.busy) return; st.busy = true; var own = st.own = (st.own||0) + 1;
  try { await playTurnX(i, t, st); } finally { if (st.own===own) st.busy = false; }
}
async function playTurnX(i, t, st){
  if (st.phase==='hello'){ await typeInto($('#cph'), t.user); await mwait(400); if (S.m365!==st) return; st.phase = 'conv'; $('#cbody').innerHTML = '<div id="conv" data-tour="m365"></div>'; }
  var conv = $('#conv'); if (!conv){ st.busy = false; return; }
  if (typeof igKbHide==='function') igKbHide();
  $('#cfoot').innerHTML = '';
  $$('#conv .mthink').forEach(function(x){ x.classList.add('closed'); var b = x.querySelector('[data-mt]'); if (b) b.setAttribute('aria-expanded', 'false'); });
  conv.insertAdjacentHTML('beforeend', '<div class="um" id="um'+i+'"><div>'+esc(t.user)+'</div></div><div class="am'+(isData(t)?' dturn':'')+'" id="am'+i+'"><div class="mthink live" id="mt'+i+'">'+thinkHead(t, i, false)+thinkBody(t, i)+'</div><div class="mans" id="ans'+i+'"></div></div>');
  if (t.cowork && typeof igCowork==='function'){ await igCowork(t, i); if (S.m365!==st) return; }
  scrollC(); var clk = 0; setClk(i, 0);
  if (t.thought){ await typeFast($('#mtp'+i), t.thought); await mwait(350); if (S.m365!==st) return; }
  var steps = t.steps || [], seen = [];
  for (var k=0; k<steps.length; k++){
    if (S.m365!==st) return; var ol = $('#mts'+i); if (!ol) return; var s = steps[k];
    ol.insertAdjacentHTML('beforeend', mStepHTML(s, i, k, t));
    if (!isData(t) && s.agent && seen.indexOf(s.agent)<0){ seen.push(s.agent); var a = agent(s.agent), av = $('#mavs'+i); if (a && av) av.insertAdjacentHTML('beforeend', mAv(a)); }
    scrollC(); var secs = +s.secs||3, ms = paceMs(secs), li = ol.querySelector('[data-k="'+k+'"]');
    var bar = li && li.querySelector('.mprog i'); if (bar && !S.skip){ bar.style.transitionDuration = ms+'ms'; setTimeout(function(b){ return function(){ b.style.width = '100%'; }; }(bar), 30); }
    await animClk(i, clk, clk+secs, ms); if (S.m365!==st) return;
    clk += secs; mDone(li, secs); scrollC();
  }
  var ol2 = $('#mts'+i); if (!ol2){ st.busy = false; return; }
  ol2.insertAdjacentHTML('beforeend', mCompHTML(t)); scrollC(); var cs2 = composeSecs(t); await animClk(i, clk, clk+cs2, paceMs(cs2)); if (S.m365!==st) return;
  mDone(ol2.lastElementChild, cs2); await mwait(S.skip ? 10 : 650); if (S.m365!==st) return;
  var mt = $('#mt'+i), an = $('#ans'+i); if (!mt || !an) return; mt.classList.remove('live'); mt.classList.add('closed'); var hd = mt.querySelector('.mth'); if (hd) hd.outerHTML = thinkHead(t, i, true);
  an.innerHTML = answerHTML(t, i); bindTurn(i); updLabel(i);
  st.turn = i + 1; st.busy = false; renderSugg();
  var um = $('#um'+i), cb = $('#cbody'); if (um && cb) cb.scrollTop += um.getBoundingClientRect().top - cb.getBoundingClientRect().top - 12;
  if (st.src) { st.srcTurn = i; st.open = null; drawSources(); }
}
function pbiChart(v, t, i){
  var rows = v.rows||[], W = 560, H = 210, L = 46, R = 14, T = 16, B = 34, n = rows.length; if (!n) return '';
  var mx = Math.max.apply(null, rows.map(function(r){ return +r.value||0; })); var mn = v.type==='line' ? Math.min.apply(null, rows.map(function(r){ return +r.value||0; })) : 0;
  function nice(x){ if (x<=0) return 1; var e = Math.pow(10, Math.floor(Math.log(x)/Math.LN10)), f = x/e; return (f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10)*e; }
  if (v.type==='line'){ var pad = (mx-mn)*0.15 || 1; mn = Math.max(0, mn-pad); mx = mx+pad; var st0 = nice((mx-mn)/4); mn = Math.floor(mn/st0)*st0; mx = mn + st0*Math.ceil((mx-mn)/st0); } else { var st1 = nice(mx*1.08/4); mx = st1*Math.ceil(mx*1.08/st1) || 1; }
  function y(val){ return T + (H-T-B) * (1 - (val-mn)/((mx-mn)||1)); }
  var ticks = Math.max(2, Math.min(6, Math.round((mx-mn)/nice((mx-mn)/4)))), g = '';
  for (var k=0;k<=ticks;k++){ var tv = mn + (mx-mn)*k/ticks, yy = y(tv); g += '<line x1="'+L+'" x2="'+(W-R)+'" y1="'+yy.toFixed(1)+'" y2="'+yy.toFixed(1)+'" stroke="#eee"/><text x="'+(L-6)+'" y="'+(yy+4).toFixed(1)+'" font-size="10.5" fill="#777" text-anchor="end">'+esc(fmtV(Math.round(tv*10)/10, v.unit))+'</text>'; }
  var bw = (W-L-R)/n, body = '';
  if (v.type==='line'){ var pts = rows.map(function(r, k){ return [L + bw*(k+0.5), y(+r.value||0)]; });
    body += '<polyline fill="none" stroke="#5B6CE0" stroke-width="2.2" points="'+pts.map(function(p){ return p[0].toFixed(1)+','+p[1].toFixed(1); }).join(' ')+'"/>'+pts.map(function(p, k){ return '<circle cx="'+p[0].toFixed(1)+'" cy="'+p[1].toFixed(1)+'" r="'+(rows[k].hl?4.6:3.2)+'" fill="'+(rows[k].hl?'#C4314B':'#5B6CE0')+'"/>'; }).join('');
  } else body += rows.map(function(r, k){ var x = L + bw*k + bw*0.18, w = bw*0.64, yy = y(+r.value||0); return '<rect x="'+x.toFixed(1)+'" y="'+yy.toFixed(1)+'" width="'+w.toFixed(1)+'" height="'+(H-B-yy).toFixed(1)+'" rx="3" fill="'+(r.hl?'#C4314B':'#5B6CE0')+'"/><text x="'+(x+w/2).toFixed(1)+'" y="'+(yy-4).toFixed(1)+'" font-size="10.5" fill="#444" text-anchor="middle">'+esc(r.display||fmtV(r.value, v.unit))+'</text>'; }).join('');
  var lab = rows.map(function(r, k){ return '<text x="'+(L + bw*(k+0.5)).toFixed(1)+'" y="'+(H-B+16)+'" font-size="10.5" fill="#555" text-anchor="middle">'+esc(r.label)+'</text>'; }).join('');
  return '<svg class="pbisvg" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(v.title||'Chart')+'">'+g+body+lab+(v.yLabel?'<text x="12" y="'+((H-B)/2+T)+'" font-size="10.5" fill="#777" transform="rotate(-90 12 '+((H-B)/2+T)+')" text-anchor="middle">'+esc(v.yLabel)+'</text>':'')+'</svg>';
}
function pbiVisualHTML(t, i){ var P = t.pbi||{}, v = P.visual||{}, mc = (t.cites||[]).filter(function(c){ var x = cit(c); return x && x.type==='semanticModel'; })[0];
  return '<div class="cvis pbiv" data-tour="m365vis"><div class="cvh"><span>'+esc(v.title||'')+'</span>'+(mc?cmBtn(i, mc, t):'')+'<span class="sp"></span><span class="pbiact" title="Copy as image">'+'<svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="#555" stroke-width="1.5"><rect x="3" y="4" width="14" height="12" rx="2"/><circle cx="8" cy="8.5" r="1.5"/><path d="M4 15l4.5-4 3 2.5L14 11l3 3"/></svg></span><span class="pbiact" title="Export (the label is inherited)"><svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="#555" stroke-width="1.6" stroke-linecap="round"><path d="M10 3v10M6 9l4 4 4-4M4 16h12"/></svg></span></div>'+pbiChart(v, t, i)+
    '<div class="cvf">'+PBI_ICON+'<span>Power BI · '+esc(P.report||'')+' report · '+esc(P.model||'')+' semantic model'+(P.endorsement?' · '+esc(P.endorsement):'')+'</span>'+lblChip(P.label)+'</div></div>'; }
function pbiCalloutHTMLX(t){ var P = t.pbi||{}, f = firstName();
  var li = ['Answered from your existing Power BI semantic model <b>'+esc(P.model||'')+'</b>'+(P.endorsement?' ('+esc(P.endorsement)+')':'')+'. No agent, no toolbox and nothing new to build.'];
  if (P.rls || P.ols) li.push(esc(f)+'\u2019s own access applied'+(P.rls?': row-level security (<b>'+esc(P.rls)+'</b>)':'')+(P.ols?(P.rls?' and ':': ')+'object-level security (<b>'+esc(P.ols)+'</b>)':'')+'.');
  if (P.reconcile) li.push('Reconciled with Work IQ: '+esc(P.reconcile));
  if (P.label) li.push('The conversation now carries the label <b>'+esc(P.label)+'</b>. Anything exported from it inherits the label.');
  return '<div class="pbix" data-tour="m365pbi"><div class="pbih">'+FIQ_ICON+'<b>'+esc(P.headline||'Talk to your data, included with your Copilot license')+'</b></div><ul>'+li.map(function(x){ return '<li>'+x+'</li>'; }).join('')+'</ul>'+(P.next?'<div class="pbin">'+esc(P.next)+'</div>':'')+'</div>'; }
function answerHTMLX(t, i){
  var M = D.m365, cs = (t.cites||[]).map(cit).filter(Boolean);
  var h = '<p>'+(isData(t)?'':'<b>'+esc(M.agentName)+'</b> ')+mdCite(t.lead, t, i)+'</p>';
  if (isData(t) && t.pbi && t.pbi.visual) h += pbiVisualHTML(t, i); else if (t.visual) h += visualHTML(t.visual, t, i);
  if (t.bullets && t.bullets.length) h += '<ul>'+t.bullets.map(function(b){ return '<li>'+mdCite(b, t, i)+'</li>'; }).join('')+'</ul>';
  if (t.card) h += cardHTML(t.card, t, i);
  if (t.close) h += '<p>'+mdCite(t.close, t, i)+'</p>';
  if (isData(t)) h += pbiCalloutHTML(t);
  h += '<div class="slin">'+esc(t.sourceLine||(isData(t)?'Source: Power BI · Microsoft Copilot':'Source: '+M.agentName+' • Microsoft Copilot'))+'</div><div class="acts2">'+ICO.acts+'</div>';
  h += '<button class="srcbtn" data-srcbtn="'+i+'" aria-expanded="false"><span class="sstack">'+uniq(cs.map(function(c){ return c.iq; })).map(function(k){ return '<span class="sic2" style="background:'+IQC[k]+'">'+IQG[k]+'</span>'; }).join('')+'</span>Sources · '+cs.length+'</button>';
  return h;
}
function renderSuggX(){
  var M = D.m365, st = S.m365; if (!st) return; var next = M.turns[st.turn], cur = M.turns[st.turn-1];
  var hint = (next && isData(cur) && !isData(next)) ? '<div class="sghint">'+esc(M.agentHint||('Now go further: ask '+M.agentName+' to do the work'))+'</div>' : '';
  $('#cfoot').innerHTML = hint+'<div class="csugg">'+(next?'<button data-next="1" class="nx">'+esc(next.user)+'</button>':'')+(M.suggestions||[]).slice(0, next?1:2).map(function(s){ return '<button data-sg="1">'+esc(s)+'</button>'; }).join('')+'</div><div class="cbox">'+ICO.plus+'<span>Message Copilot</span><span class="sp"></span>'+ICO.mic+'<span class="snd">'+ICO.wave+'</span></div><div class="aig" style="margin-top:8px">AI-generated content may be incorrect</div>';
  $$('#cfoot [data-next]').forEach(function(b){ b.onclick = function(){ playTurn(st.turn); }; });
  $$('#cfoot [data-sg]').forEach(function(b){ b.onclick = function(){ var conv = $('#conv'); conv.insertAdjacentHTML('beforeend', '<div class="um"><div>'+esc(b.textContent)+'</div></div><div class="am"><p>In this demo, '+esc(M.agentName)+' is prepared for the questions above. In a pilot it answers from the same toolboxes and sources.</p></div>'); scrollC(); }; });
}
var CIT_IC = {
  semanticModel: SM_ICON,
  report: '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="8" width="3.4" height="6.5" rx="1" fill="#F2C811"/><rect x="6.3" y="5" width="3.4" height="9.5" rx="1" fill="#E8B10C"/><rect x="11.1" y="1.5" width="3.4" height="13" rx="1" fill="#C99A06"/></svg>',
  email: '<svg width="16" height="16" viewBox="0 0 26 26" aria-hidden="true"><rect x="2" y="5" width="22" height="16" rx="3" fill="#0F6CBD"/><path d="M3 7l10 7 10-7" stroke="#fff" stroke-width="1.8" fill="none"/></svg>',
  meeting: '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="12" rx="2" fill="#5B5FC7"/><path d="M1.5 6h13" stroke="#fff" stroke-width="1.3"/><rect x="4" y="8" width="3" height="2.5" rx=".5" fill="#fff"/></svg>',
  chat: '<svg width="16" height="16" viewBox="0 0 26 26" aria-hidden="true"><rect x="2" y="5" width="16" height="16" rx="3" fill="#5B5FC7"/><path d="M6 9.5h8M10 9.5v8" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cx="21" cy="8" r="3" fill="#7B83EB"/><rect x="18" y="12" width="7" height="8" rx="3" fill="#7B83EB"/></svg>',
  file: '<svg width="16" height="16" viewBox="0 0 24 26" aria-hidden="true"><path d="M4 2h11l5 5v17H4z" fill="#185ABD"/><path d="M8 11h8M8 15h8M8 19h5" stroke="#fff" stroke-width="1.8"/></svg>',
  web: '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="#C27C0E" stroke-width="1.4"/><path d="M1.5 8h13M8 1.5c2 2 2 11 0 13M8 1.5c-2 2-2 11 0 13" stroke="#C27C0E" stroke-width="1.1" fill="none"/></svg>'
};
function citIcon(c){ if (c.type && CIT_IC[c.type]) return '<span class="ic ic2">'+CIT_IC[c.type]+'</span>'; return '<span class="ic" style="background:'+IQC[c.iq]+'">'+IQG[c.iq]+'</span>'; }
function drawSources(){
  var st = S.m365, M = D.m365, t = M.turns[st.srcTurn]; if (!t) return; var cs = (t.cites||[]).map(cit).filter(Boolean);
  if (!st.grp) st.grp = {cit:true, more:false};
  var a = AG.filter(function(x){ return x.name===M.agentName; })[0] || AG[0];
  var h = '<div class="csh"><span class="refpill">References</span><button class="x" id="csx" aria-label="Close references">×</button></div><div class="csq">For “'+esc(t.user)+'”</div>';
  h += '<button class="rgrp" data-grp="cit" aria-expanded="'+(st.grp.cit?'true':'false')+'"><span class="rchev'+(st.grp.cit?' on':'')+'">›</span>Citations<span class="rcount">'+cs.length+'</span></button>';
  if (st.grp.cit) h += cs.map(function(c, k){ var open = st.open===c.id; return '<div class="cit2'+(open?' open':'')+'" data-cid="'+esc(c.id)+'"><div class="cith2" data-ctg="'+esc(c.id)+'"><span class="cn">'+(k+1)+'</span>'+citIcon(c)+'<div><div class="ct">'+esc(c.title)+(c.label?' <span class="lbli" title="Sensitivity label: '+esc(c.label)+'">'+lblShield(labelInfo(c.label).color, 15)+'</span>':'')+'</div><div class="cd">'+esc(IQN[c.iq])+' · '+esc(c.detail)+'</div></div><span class="chev">'+(open?'▴':'▾')+'</span></div>'+
      (open ? '<div class="cdet">'+(c.where?'<div><b>Where it came from</b>'+esc(c.where)+'</div>':'')+(c.label?'<div><b>Sensitivity label</b>'+esc(c.label)+'</div>':'')+(c.snippet?'<blockquote>'+esc(c.snippet)+'</blockquote>':'')+(c.meta?'<div><b>Details</b>'+esc(c.meta)+'</div>':'')+(c.why?'<div><b>Used for</b>'+esc(c.why)+'</div>':'')+(c.illustrative?'<div><b>Link</b><span class="illus">Illustrative source</span></div>':(c.url?'<div><b>Link</b><a href="'+esc(c.url)+'" target="_blank" rel="noopener">'+esc(c.domain||c.url)+'</a></div>':''))+'</div>' : '')+'</div>'; }).join('');
  h += '<button class="rgrp" data-grp="more" aria-expanded="'+(st.grp.more?'true':'false')+'"><span class="rchev'+(st.grp.more?' on':'')+'">›</span>More</button>';
  if (st.grp.more){
    if (isData(t)){ var P = t.pbi||{}; h += '<div class="cust"><div><b>Answered by</b>Microsoft Copilot with Fabric IQ: Power BI data in Copilot Chat</div><div><b>Report and model</b>'+esc(P.report||'')+' · '+esc(P.model||'')+(P.workspace?' (workspace '+esc(P.workspace)+')':'')+'</div><div><b>Access</b>'+esc(firstName())+'\u2019s own permissions'+(P.rls?' · row-level security: '+esc(P.rls):'')+(P.ols?' · object-level security: '+esc(P.ols):'')+'</div><div><b>Context</b>Reconciled with Work IQ: files, chats, meetings and email '+esc(firstName())+' can see</div><div><b>What it needs</b>A Copilot license and access to the report. No agent to build.</div></div>'; }
    else h += '<div class="cust"><div><b>Agent</b>'+esc(M.agentName)+' · '+(a.runtime==='copilot-studio' ? 'built in Copilot Studio' : 'built in Microsoft Foundry')+'</div><div><b>Runtime, harness and model</b>'+esc(rtShort(a.runtime))+' · '+esc(fwName(a))+' · '+esc(mdName(a.model))+'</div><div><b>Grounding</b>Work IQ on behalf of '+esc((D.meta.persona||{}).name||'the user')+' · Fabric IQ'+(D.fabricIQ?' ('+esc(D.fabricIQ.ontology.name)+')':' semantic models')+' · Foundry IQ'+(D.foundryIQ?' ('+esc(D.foundryIQ.kb.name)+')':' knowledge base')+'</div><div><b>Toolboxes</b>'+D.architecture.toolboxes.map(function(x){ return esc(x.name); }).join(' · ')+'</div><div><b>Governance</b>Registered and governed in Agent 365</div></div>';
  }
  h += '<div class="simf">'+esc(typeof SRC_NOTE!=='undefined' ? SRC_NOTE : 'Illustrative sources, shown for demo purposes.')+'</div>';
  $('#cside').innerHTML = h;
  $('#csx').onclick = closeSources;
  $$('#cside [data-grp]').forEach(function(b){ b.onclick = function(){ var g = b.getAttribute('data-grp'); st.grp[g] = !st.grp[g]; drawSources(); }; });
  $$('#cside [data-ctg]').forEach(function(b){ b.onclick = function(){ var id = b.getAttribute('data-ctg'); st.open = (st.open===id ? null : id); drawSources(); }; });
  $$('#conv .cm').forEach(function(x){ var p = x.getAttribute('data-cm').split(':'); x.classList.toggle('on', +p[0]===st.srcTurn && p[1]===st.open); });
  $$('#conv [data-srcbtn]').forEach(function(x){ x.setAttribute('aria-expanded', (st.src && +x.getAttribute('data-srcbtn')===st.srcTurn) ? 'true' : 'false'); });
}
function paceCtl(){ var p = S.pace||1; return '<span class="pacec" role="group" aria-label="Playback pace"><span class="pcl">Pace</span>'+[1,2,4].map(function(v){ return '<button type="button" data-pace="'+v+'" class="'+(p===v?'on':'')+'" aria-pressed="'+(p===v)+'">'+v+'×</button>'; }).join('')+'</span>'; }

/* ===== Realistic agent time: 1 to 45 minutes of agent work, played as a time-lapse ===== */
function agMin(a){ var m = +a.minutes; if (!isFinite(m) || m<=0) m = 1 + (a.findings||[]).length*0.8; return Math.min(45, Math.max(0.25, m)); }
function agBeat(a){ return Math.round(1300 + 220*Math.sqrt(agMin(a))); }
function agMs(a){ return Math.round(agBeat(a)*(agLines(a).length + (a.findings||[]).length)/(S.pace||1)); }
function fmtMin(m){ var s = Math.round(m*60); if (s<60) return s+' s'; var mm = Math.floor(s/60), r = s%60; if (mm>=60) return Math.floor(mm/60)+' h '+(mm%60)+' min'; return mm+' min'+(r && mm<10 ? ' '+r+' s' : ''); }
function fmtClock(sec){ sec = Math.max(0, Math.round(sec)); var h = Math.floor(sec/3600), m = Math.floor((sec%3600)/60), s = sec%60; function p(n){ return (n<10?'0':'')+n; } return (h?h+':'+p(m):p(m))+':'+p(s); }
function agLines(a){ if (a.progress && a.progress.length) return a.progress.slice(0, 5); var out = [], tb = (a.toolboxes||[])[0];
  (a.tools||[]).slice(0, 3).forEach(function(t, k){ out.push((k===0?'Calling ':'Then ')+t+(tb && k===0 ? ' through the '+tbName(tb) : '')+'…'); });
  if (!out.length) out.push('Working through '+IQN[(a.iq||['fabric'])[0]]+'…'); return out; }
function runTotals(){ var run = R(), tot = 0, el = 0; AG.forEach(function(a){ var m = agMin(a); tot += m; var st = run.agentState[a.id]; if (st==='done') el += m; else if (st==='run') el += m*((run.agentFrac||{})[a.id]||0); }); return {tot:tot, el:el}; }
/* End-to-end minutes: the same waves runStage plays. Each agent follows its orchestration pattern (the part of a combined
   design it belongs to): concurrent, manager and Magentic agents whose inputs are ready run together, a group chat takes
   turns, sequential and handoff run one at a time; execute and monitor always run one at a time. */
var PATN = {sequential:'Sequential', concurrent:'Concurrent', handoff:'Handoff', 'group-chat':'Group chat', magentic:'Magentic', manager:'Manager with specialists', combined:'Combined patterns'};
var PATD = {sequential:'Each agent builds on the one before it.', concurrent:'Agents whose inputs are ready work at the same time; writes stay one at a time.',
  handoff:'Each agent hands control, with its context, to the agent best placed to continue.', 'group-chat':'Agents take turns in one shared thread until they agree; a moderator picks who speaks next.',
  magentic:'A manager plans with a task ledger, delegates to specialists, checks progress and re-plans when something changes.',
  manager:'A coordinator assigns the work to specialists and brings their results together.', combined:'Each part of the process uses the pattern that fits it.'};
function patSegs(){ var O = SC.orchestration||{}; return (O.segments||[]).filter(function(s){ return s && (s.agents||[]).length; }); }
function patSeg(a){ var sg = patSegs(); for (var i=0;i<sg.length;i++) if ((sg[i].agents||[]).indexOf(a.id)>=0) return i; return -1; }
function patOf(a){ var O = SC.orchestration||{}, i = patSeg(a); if (i>=0) return patSegs()[i].pattern||'sequential'; return (O.pattern && O.pattern!=='combined') ? O.pattern : 'sequential'; }
function patPar(p){ return p==='concurrent' || p==='manager' || p==='magentic'; }
function patWave(ready, k){ var p = patOf(ready[0]), serial = k==='executes' || k==='monitors'; ready = ready.filter(function(a){ return patOf(a)===p; });
  if (p==='group-chat' && !serial && ready.length>1) return {chat:true, list:ready};
  return {chat:false, list:(patPar(p) && !serial) ? ready : ready.slice(0, 1), magentic:p==='magentic'}; }
/* the waves the replay plays, worked out once from the data: the tour, the run clock and the stream all read the same plan */
function patPlan(){ if (S.plan) return S.plan; var done = {}, plan = [];
  STAGES.forEach(function(s){ var pend = stageAgents(s.k).slice(), guard = 0;
    while (pend.length && guard++ < 40){ var ready = pend.filter(function(a){ return (a.dependsOn||[]).every(function(id){ return done[id] || !agent(id); }); });
      if (!ready.length) ready = [pend[0]]; var w = patWave(ready, s.k);
      plan.push({stage:s.k, chat:w.chat, magentic:!!w.magentic, ids:w.list.map(function(a){ return a.id; })});
      w.list.forEach(function(a){ done[a.id] = 1; }); pend = pend.filter(function(a){ return w.list.indexOf(a)<0; }); } });
  return (S.plan = plan); }
function patChatOf(id){ var P = patPlan(); for (var i=0;i<P.length;i++) if (P[i].chat && P[i].ids.indexOf(id)>=0) return P[i]; return null; }
function runWall(){ return patPlan().reduce(function(t, w){ var m = w.ids.map(function(id){ return agMin(agent(id)); });
  return t + (w.chat ? m.reduce(function(x, y){ return x + y; }, 0) : Math.max.apply(null, m)); }, 0); }
function runClkHTML(){ var run = R(), T = runTotals(), done = run.done || run.stopped, wl = runWall(), par = wl < T.tot - 0.2;
  var who = esc(xFirst((D.meta.persona||{}).name||'The reviewer')), tip = par ? ' title="Agents whose inputs were ready ran in parallel, so their work on the '+RN()+' took about '+fmtMin(wl)+' of elapsed time for '+fmtMin(T.tot)+' of agent work, not counting the human decision."' : '';
  var head = done ? (par ? '<b>'+fmtMin(T.tot)+' of agent work in about '+fmtMin(wl)+' elapsed, agents in parallel.</b> ' : '<b>The agents worked '+fmtMin(T.tot)+' on their own.</b> ')+who+' spent one decision.'
    : 'Agent work time <b id="rcel">'+fmtClock(T.el*60)+'</b> of about <b>'+fmtMin(T.tot)+'</b>'+(par ? ' · about '+fmtMin(wl)+' elapsed in parallel · time-lapse' : ' · shown as a time-lapse');
  return '<div class="runclk" data-tour="runclock"'+tip+'><span class="rci">⏱</span><span class="rct">'+head+'</span><span class="sp"></span>'+paceCtl()+'</div>'; }
function tickRun(a){ var run = R(), f = (run.agentFrac||{})[a.id]||0, m = agMin(a);
  var c = $('#aclk-'+a.id); if (c) c.textContent = fmtClock(m*60*f);
  var b = $('#apbar-'+a.id); if (b) b.style.width = Math.round(f*100)+'%';
  var g = $('#rcel'); if (g) g.textContent = fmtClock(runTotals().el*60); }
function updLineX(a){ var el = $('#aline-'+a.id); if (el){ el.textContent = (R().agentLine||{})[a.id]||''; el.classList.remove('fl'); void el.offsetWidth; el.classList.add('fl'); } }
function stLine(a, st){ var run = R(), f = (run.agentFrac||{})[a.id]||0, m = agMin(a);
  if (st==='run') return '<span class="spin"></span>Working · <span class="aclk" id="aclk-'+esc(a.id)+'">'+fmtClock(m*60*f)+'</span> of about '+fmtMin(m);
  return '<span style="color:var(--good);font-weight:700">✓ Done in '+fmtMin(m)+'</span>'; }
function runExtra(a, st){ if (st!=='run') return ''; var run = R(), f = (run.agentFrac||{})[a.id]||0; return '<div class="aprog"><i id="apbar-'+esc(a.id)+'" style="width:'+Math.round(f*100)+'%"></i></div><div class="aline" id="aline-'+esc(a.id)+'">'+esc((run.agentLine||{})[a.id]||'')+'</div>'; }
async function runStage(k, tok){
  var run = R(); run.stageIdx = STAGES.map(function(s){return s.k;}).indexOf(k); renderStepper();
  if (!run.agentFrac) run.agentFrac = {}; if (!run.agentLine) run.agentLine = {};
  var list = stageAgents(k);
  async function runOne(a){
    var lines = agLines(a), F = a.findings||[];
    run.agentState[a.id] = 'run'; run.agentFrac[a.id] = 0; run.agentLine[a.id] = lines[0]; S.fresh['card:'+a.id] = 1; renderRoster(); renderStream(); scrollStream();
    var ev = [], li = 1, fi = (run.findings[a.id]||0);
    while (li<lines.length || fi<F.length){ if (fi<F.length) ev.push({f:fi++}); if (li<lines.length) ev.push({l:lines[li++]}); }
    var per = agBeat(a), total = per*(ev.length+1), vt = 0, last = Date.now();
    var iv = setInterval(function(){ var now = Date.now(); vt += (now-last)*(S.pace||1); last = now; run.agentFrac[a.id] = Math.min(0.99, vt/total); tickRun(a); }, 200);
    try {
      for (var e=0;e<ev.length;e++){
        await sleep(per, tok); if (tok!==S.token) return false;
        if (ev[e].l!=null){ run.agentLine[a.id] = ev[e].l; updLine(a); }
        else { var j = ev[e].f; run.findings[a.id] = j+1; S.fresh['f:'+a.id+':'+j] = 1; renderStream(); scrollStream(); }
      }
      await sleep(per, tok); if (tok!==S.token) return false;
    } finally { clearInterval(iv); }
    run.agentFrac[a.id] = 1; run.agentState[a.id] = 'done'; var gm = SC.guardrail && SC.guardrail.afterAgent===a.id; if (gm) S.fresh.guard = 1; renderRoster(); renderStream(); scrollStream(); await sleep(gm ? 1100 : 250, tok); if (tok!==S.token) return false;
    return true;
  }
  /* a group chat: the agents of one wave take turns in a shared thread, one finding or progress line per turn and round */
  async function runChat(list){
    var C = {ids:list.map(function(a){ return a.id; }), round:0, rounds:0, speaker:null, done:false}, evs = {}, per = {}, total = {}, vt = {};
    (run.chats = run.chats || []).push(C);
    list.forEach(function(a){ var lines = agLines(a), F = a.findings||[], ev = [], li = 1, fi = (run.findings[a.id]||0);
      while (li<lines.length || fi<F.length){ if (fi<F.length) ev.push({f:fi++}); if (li<lines.length) ev.push({l:lines[li++]}); }
      evs[a.id] = ev; per[a.id] = agBeat(a); total[a.id] = per[a.id]*(ev.length+1); vt[a.id] = 0; C.rounds = Math.max(C.rounds, ev.length);
      run.agentState[a.id] = 'run'; run.agentFrac[a.id] = 0; run.agentLine[a.id] = lines[0]; S.fresh['card:'+a.id] = 1; });
    renderRoster(); renderStream(); scrollStream();
    for (var r=0; r<C.rounds; r++){ C.round = r+1;
      for (var i=0; i<list.length; i++){ var a = list[i], e = evs[a.id][r]; if (!e) continue;
        C.speaker = a.id; renderStream(); scrollStream();
        await sleep(per[a.id], tok); if (tok!==S.token) return false;
        vt[a.id] += per[a.id]; run.agentFrac[a.id] = Math.min(0.99, vt[a.id]/total[a.id]); tickRun(a);
        if (e.l!=null){ run.agentLine[a.id] = e.l; updLine(a); }
        else { run.findings[a.id] = e.f+1; S.fresh['f:'+a.id+':'+e.f] = 1; renderStream(); scrollStream(); } } }
    C.speaker = null; C.done = true; var gm = false;
    list.forEach(function(a){ run.agentFrac[a.id] = 1; run.agentState[a.id] = 'done'; if (SC.guardrail && SC.guardrail.afterAgent===a.id) gm = true; });
    if (gm) S.fresh.guard = 1; renderRoster(); renderStream(); scrollStream(); await sleep(gm ? 1100 : 300, tok);
    return tok===S.token;
  }
  var pending = list.filter(function(a){ return run.agentState[a.id]!=='done'; });
  while (pending.length){
    var ready = pending.filter(function(a){ return (a.dependsOn||[]).every(function(id){ return run.agentState[id]==='done' || !agent(id); }); });
    if (!ready.length){ run.running = false; run.stopped = true; addSys('Replay stopped: unresolved agent dependencies. Check the scenario contract.'); renderStepper(); renderStream(); return false; }
    var wave = patWave(ready, k), results;
    if (wave.chat) results = [await runChat(wave.list)];
    else results = await Promise.all(wave.list.map(runOne));
    if (results.some(function(ok){ return !ok; }) || tok!==S.token) return false;
    pending = pending.filter(function(a){ return wave.list.indexOf(a)<0; });
  }
  return true;
}

/* ===== Experiences: customer website with a chat assistant, Teams channel, voice agent ===== */
function xFirst(n){ var w = String(n||'').trim().split(/\s+/); return (w.length>1 && /^(dr|mr|mrs|ms|mx|prof)\.?$/i.test(w[0])) ? w[0]+' '+w[w.length-1] : w[0]; }
var XP = D.experiences || {};
var XI = {
  console:'<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="1.5" y="2" width="13" height="12" rx="2"/><path d="M1.5 5.5h13M5.5 5.5V14"/></svg>',
  website:'<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="8" cy="8" r="6.3"/><path d="M1.7 8h12.6M8 1.7c2.2 2.2 2.2 10.4 0 12.6M8 1.7c-2.2 2.2-2.2 10.4 0 12.6"/></svg>',
  teams:'<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="3.5" width="9" height="9" rx="2" fill="currentColor"/><path d="M3.5 6h4M5.5 6v4.4" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/><circle cx="12.6" cy="4.6" r="1.8" fill="currentColor" opacity=".75"/><rect x="10.8" y="7" width="4.2" height="5" rx="1.8" fill="currentColor" opacity=".75"/></svg>',
  voice:'<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="5.5" y="1.5" width="5" height="8.5" rx="2.5"/><path d="M3 8a5 5 0 0010 0M8 13v1.8"/></svg>',
  copilot:'<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.2c3.8 0 6.8 3 6.8 6.8s-3 6.8-6.8 6.8S1.2 11.8 1.2 8 4.2 1.2 8 1.2z" fill="currentColor" opacity=".9"/><path d="M5 8.3c1-2.3 2.7-3.5 5.3-3.7-.8 1-1.3 2.1-1.3 3.4s.5 2.4 1.3 3.4C7.7 11.2 6 10.2 5 8.3z" fill="#fff"/></svg>'
};
var XPL = {console:'Operations console', website:'Customer website', teams:'Teams channel', voice:'Voice agent', copilot:'Microsoft Copilot'};
var XNEXT = {website:'Open the customer website', teams:'Open the Teams channel', voice:'Start the voice agent', copilot:'Open in Microsoft Copilot'};
var XALL = ['console','website','teams','voice','copilot'];
/* which experiences this demo shows: experiences.include (in tab order), else every experience that has data */
function xpInc(){ var src = (Array.isArray(XP.include) && XP.include.length) ? XP.include : XALL, seen = {};
  var out = src.filter(function(k){ if (seen[k] || XALL.indexOf(k)<0) return false; seen[k] = 1; return k==='console' || (k==='copilot' ? !!D.m365 : !!XP[k]); });
  if (!out.length) out = ['console'];
  if (out.indexOf('console')<0 && !out.some(function(k){ return k!=='copilot'; })) out.unshift('console');
  return out; }
var XINC = xpInc();
function xpHas(k){ return XINC.indexOf(k)>=0; }
function xpLead(){ var l = XP.lead; if (l && xpHas(l)) return l; if (xpHas('console')) return 'console'; return XINC.filter(function(k){ return k!=='copilot'; })[0] || XINC[0]; }
function xpKeys(){ return XINC.slice(); }
function xpSwitchHTML(cur){ return '<div class="xsw" role="tablist" aria-label="Experiences" data-tour="experiences">'+xpKeys().map(function(k){ return '<button type="button" role="tab" data-xp="'+k+'" class="'+(k===cur?'on':'')+'" aria-selected="'+(k===cur)+'" title="'+esc(XPL[k])+'">'+XI[k]+'<span>'+esc(XPL[k])+'</span></button>'; }).join('')+'</div>'; }
function xpHead(){ var h = $('#head'); if (!h || h.querySelector('.xsw') || xpKeys().length<2) return; var anchor = $('#hTour'); var w = document.createElement('div'); w.innerHTML = xpSwitchHTML(S.xp||'console'); if (anchor) h.insertBefore(w.firstChild, anchor); else h.appendChild(w.firstChild); }
function renderHead(){ renderHead0(); xpHead(); }
function xpMark(k){ $$('.xsw [data-xp]').forEach(function(b){ var on = b.getAttribute('data-xp')===k; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); }); }
/* the button that closes the console's story: Copilot when it is in the demo, else the first experience */
function xpNextBtn(lab){ if (xpHas('copilot')) return '<button class="btn primary" data-go="m365">'+esc(lab||XNEXT.copilot)+'</button>'; var k = XINC.filter(function(x){ return x!=='console' && x!=='copilot'; })[0]; return k ? '<button class="btn primary" data-xp="'+k+'">'+esc(XNEXT[k])+'</button>' : ''; }
function xpFrame(k){ var w = $('#xp'), con = xpHas('console');
  S.xp = k; S.xs = {turn:0, busy:false, bts:false, th:0, vi:0, vs:{}};
  w.innerHTML = '<div class="xbar"><span class="xdots"><i style="background:#0078D4"></i><i style="background:#1FB89A"></i><i style="background:#7B5CD6"></i><i style="background:#F2A900"></i></span><b class="xttl">'+esc(D.meta.customer)+'</b>'+(xpKeys().length>1 ? xpSwitchHTML(k) : '<span class="xone">'+XI[k]+esc(XPL[k])+'</span>')+'<span class="sp"></span>'+xpRejChip(k)+simPill('xsim')+
    (con ? '' : '<button class="btn sm" id="xarch" title="How it works: '+esc(PN)+'">How it works</button>')+(k==='website'||k==='teams' ? '<button class="btn sm" id="xbts" aria-pressed="false">Behind the scenes</button>' : '')+(k!=='copilot' ? '<button class="btn sm" id="xreset">Restart</button>' : '')+(con ? '<button class="x" id="xclose" aria-label="Back to the operations console">×</button>' : '')+'</div><div class="xbody"><div class="xstage" id="xstage"></div><aside class="xbtsp" id="xbtsp" aria-label="Behind the scenes"></aside></div>';
  w.className = 'xpwrap on x-'+k+(con ? '' : ' nocon'); w.setAttribute('aria-label', XPL[k]);
  if ($('#xclose')) $('#xclose').onclick = function(){ xpClose(); };
  if ($('#xreset')) $('#xreset').onclick = function(){ xpOpen(k); };
  if ($('#xarch')) $('#xarch').onclick = function(){ hideAll(); openArch(archTabs()[0].k); };
  if ($('#xbts')) $('#xbts').onclick = function(){ S.xs.bts = !S.xs.bts; w.classList.toggle('bts', S.xs.bts); this.setAttribute('aria-pressed', S.xs.bts); xpBts(); };
  xpMark(k); }
/* the channels replay the approved path; after a rejection on the console they say so instead of implying it happened */
function xpRejChip(k){ var r = (S.runs||{})[SC.recordId]; if (!r || r.decision!=='reject' || k==='copilot') return ''; return '<span class="xrej" title="'+esc(SC.recordId)+' was rejected on the console, so nothing was booked, sent or changed. This channel replays the approved path.">Rejected on the console · replaying the approved path</span>'; }
function xpOpen(k){
  if (k!=='console' && !xpHas(k)) return;
  xpStopVoice();
  if (k==='console'){ if (xpHas('console')) xpClose(); return; }
  if (k==='copilot'){
    if (xpHas('console')){ xpClose(); hideAll(); openM365(); return; }
    hideAll(); xpFrame('copilot');
    $('#xstage').innerHTML = '<div class="xcop"><div class="xcopc"><span class="xcopi">'+XI.copilot+'</span><h2>Microsoft Copilot</h2><p>A data question answered from the Power BI semantic models people already use, then the agents doing the work.</p><button class="btn primary" id="xcopgo">Open Microsoft Copilot</button></div></div>';
    $('#xcopgo').onclick = function(){ hideAll(); openM365(); }; openM365(); return; }
  if (!XP[k]) return;
  hideAll(); xpFrame(k);
  if (k==='website') webRender(); else if (k==='teams') teamsRender(); else if (k==='voice') voiceRender();
  xpBts();
}
function xpClose(stay){ xpStopVoice(); var w = $('#xp'); if (w){ w.className = 'xpwrap'; w.innerHTML = ''; } S.xp = 'console'; xpMark('console'); if (!stay && !xpHas('console')) xpOpen(xpLead()); }
function xpReset(){ xpClose(true); }
function resetAllX(){ xpReset(); resetAll0(); if (!xpHas('console')) xpOpen(xpLead()); }
function xpBts(){ var p = $('#xbtsp'); if (!p || !S.xs) return; if (S.xp==='website') p.innerHTML = webBts(); else if (S.xp==='teams') p.innerHTML = teamsBts(); }
function xpBoot(){
  var w = document.createElement('section'); w.id = 'xp'; w.className = 'xpwrap'; w.setAttribute('role', 'dialog'); document.body.appendChild(w);
  var con = xpHas('console');
  /* the tour and the help follow the experiences in this demo */
  TT = TT.filter(function(t){ var g = t.target||''; if (/^m365/.test(g)) return xpHas('copilot'); if (g==='experiences') return xpKeys().length>1; return true; });
  var need = {M:'copilot', W:'website', C:'teams', V:'voice', D:'console', T:'console'};
  $$('#help div').forEach(function(d){ var kb = d.querySelector('kbd'); var n = kb && need[(kb.textContent||'').trim().toUpperCase()]; if (n && (!xpHas(n) || (n==='console' && kb.textContent.trim().toUpperCase()==='D' && xpKeys().length<2))) d.parentNode.removeChild(d); });
  if (!con) document.body.classList.add('xp-nocon');
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('[data-xp]'); if (b){ xpOpen(b.getAttribute('data-xp')); return; } var p = e.target.closest && e.target.closest('[data-pace]'); if (p){ S.pace = +p.getAttribute('data-pace')||1; $$('[data-pace]').forEach(function(x){ var on = +x.getAttribute('data-pace')===S.pace; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); } });
  window.addEventListener('keydown', function(e){
    if (e.target && (e.target.tagName==='INPUT' || e.target.tagName==='SELECT' || e.target.tagName==='TEXTAREA')) return;
    var lk = (e.key||'').toLowerCase(), open = S.xp && S.xp!=='console';
    function stop(){ e.stopImmediatePropagation(); }
    if (e.key==='Escape' && open && !openModals.length && S.tour<0){ if (con) xpClose(); stop(); return; }
    if (lk==='w'){ if (xpHas('website')) xpOpen('website'); stop(); }
    else if (lk==='c'){ if (xpHas('teams')) xpOpen('teams'); stop(); }
    else if (lk==='v'){ if (xpHas('voice')) xpOpen('voice'); stop(); }
    else if (lk==='d'){ if (open && con) xpClose(); stop(); }
    else if (lk==='m'){ if (!xpHas('copilot')) stop(); else if (!con){ xpOpen('copilot'); stop(); } else if (open) xpClose(); }
    else if (lk==='t' && !con) stop();
  }, true);
  var lead = xpLead();
  if (!con) xpOpen(lead); else if (lead!=='console') setTimeout(function(){ xpOpen(lead); }, 60);
}
function xpIq(k){ return '<span class="xiq" style="--c:'+IQC[k]+'"><i></i>'+IQN[k]+'</span>'; }
function xpAgentName(id, fb){ var a = id && agent(id); return a ? a.name : (fb||''); }
function xwait(ms){ return new Promise(function(r){ setTimeout(r, S.skip ? 10 : Math.round(ms/igSpd())); }); }

/* ---------- customer website ---------- */
var WIC = {
  care:'<path d="M12 21s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 11c0 5.6-7 10-7 10z"/>', claims:'<path d="M6 3h9l4 4v14H6z"/><path d="M9 11h7M9 15h7M9 7h4"/>', pharmacy:'<rect x="4" y="9" width="16" height="7" rx="3.5" transform="rotate(-35 12 12.5)"/><path d="M10 7.5l4 7"/>',
  support:'<circle cx="12" cy="12" r="8"/><path d="M9.5 9.5a2.5 2.5 0 015 .5c0 1.6-2.5 2-2.5 3.5M12 16.5v.3"/>', doc:'<path d="M6 3h9l4 4v14H6z"/><path d="M9 12h7M9 16h5"/>', card:'<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18"/>',
  shield:'<path d="M12 3l7 3v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/>', chat:'<path d="M4 5h16v10H9l-5 4z"/>', truck:'<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="17" r="1.6"/><circle cx="17" cy="17" r="1.6"/>',
  bolt:'<path d="M13 3L5 13h6l-1 8 8-10h-6z"/>', home:'<path d="M4 11l8-7 8 7v9H4z"/><path d="M10 20v-5h4v5"/>', bank:'<path d="M3 9l9-5 9 5M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18"/>', cart:'<path d="M3 4h2l2.4 11h10.6l2-8H6.3"/><circle cx="9" cy="19" r="1.3"/><circle cx="17" cy="19" r="1.3"/>', phone:'<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>', globe:'<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.6 2.6 2.6 14.4 0 17M12 3.5c-2.6 2.6-2.6 14.4 0 17"/>'
};
function wIcon(k){ return '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">'+(WIC[k]||WIC.doc)+'</svg>'; }
var WCHAT = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"><path d="M4 5h16v11H10l-6 4z"/><path d="M8.5 10.5h.01M12 10.5h.01M15.5 10.5h.01" stroke-linecap="round" stroke-width="2.6"/></svg>';
function webRender(){ var W = XP.website, b = D.meta.brand||{}, cu = W.customer||{}, A = W.assistant||{}, H = W.hero||{}, AC = W.account||{};
  var mk = b.logo ? '<img src="'+esc(b.logo)+'" alt="">' : esc(W.initials || b.initials || initials(W.siteName||D.meta.customer));
  var sub = !!(W.siteName && W.siteName!==D.meta.customer && W.siteName!==D.meta.customerShort);
  $('#xstage').innerHTML = '<div class="wsite" id="wsite">'+
   '<div class="wutil"><span>Simulated website, built for this demo. Not the real site.</span><span class="sp"></span>'+(W.utility||['Contact us','Español','Accessibility']).map(function(u){ return '<span>'+esc(u)+'</span>'; }).join('')+'</div>'+
   '<header class="whead"><div class="wlogo"><span class="wmk'+(b.logo?' img':'')+'">'+mk+'</span><b data-sub="'+(sub?1:0)+'">'+esc(W.siteName||D.meta.customer)+'</b></div><nav>'+(W.nav||[]).map(function(n, k){ return '<span'+(k===0?' class="on"':'')+'>'+esc(n)+'</span>'; }).join('')+'</nav><span class="sp"></span><span class="wsrch">'+wIcon('globe')+'</span><span class="wacct"><span class="wav">'+esc(initials(cu.name||'Customer'))+'</span>'+esc('Hi, '+xFirst(cu.name||'there'))+'</span></header>'+
   '<section class="whero"><div class="whl">'+(H.eyebrow?'<span class="weye">'+esc(H.eyebrow)+'</span>':'')+'<h1>'+esc(H.title||'')+'</h1><p>'+esc(H.text||'')+'</p><button class="wcta" id="wcta">'+esc(H.cta||'Get started')+'</button></div>'+
   (AC.rows ? '<div class="wcard" data-tour="wpersonal"><div class="wct"><b>'+esc(AC.title||'Your account')+'</b><span class="wpers">Personalized for '+esc(xFirst(cu.name||''))+'</span></div>'+AC.rows.map(function(r){ return '<div class="wrow"><span>'+esc(r.label)+'</span><b>'+esc(r.value)+'</b></div>'; }).join('')+(AC.note?'<div class="wcn">'+esc(AC.note)+'</div>':'')+'</div>' : '')+'</section>'+
   (W.notice?'<div class="wnotice">'+wIcon('shield')+'<span>'+esc(W.notice)+'</span></div>':'')+
   '<section class="wtiles">'+(W.tiles||[]).map(function(t){ return '<div class="wtile"><span class="wti">'+wIcon(t.icon)+'</span><b>'+esc(t.title)+'</b><p>'+esc(t.text||'')+'</p><span class="wlink">Learn more ›</span></div>'; }).join('')+'</section>'+
   '<footer class="wfoot"><span>'+esc(W.siteName||D.meta.customer)+'</span><span>Privacy</span><span>Terms</span><span>Accessibility</span><span class="sp"></span><span>Simulated for a demo · illustrative data</span></footer>'+
   '<div class="wnudge" id="wnudge" role="status">'+esc(A.nudge||A.greeting||'Hi, how can I help?')+'</div>'+
   '<button class="wfab" id="wfab" aria-label="Chat with '+esc(A.name||'our assistant')+'" data-tour="wfab">'+WCHAT+'</button>'+
   '<div class="wchat" id="wchat" role="dialog" aria-label="'+esc(A.name||'Assistant')+'"><div class="wch"><span class="wcav">'+WCHAT+'</span><div><b>'+esc(A.name||'Assistant')+'</b><span>Signed in as '+esc(cu.name||'')+' · secure</span></div><span class="sp"></span><button class="x" id="wchx" aria-label="Minimize chat">–</button></div><div class="wmsgs" id="wmsgs" aria-live="polite"></div><div class="wchips" id="wchips"></div><div class="wcomp"><span>Type your question</span><span class="sp"></span>'+wIcon('chat')+'</div><div class="wfine">AI assistant · answers come from your account and our published policies</div></div>'+
   '<div class="wflow" id="wflow" role="dialog" aria-label="Guided experience"></div>'+
  '</div>';
  $('#wfab').onclick = webToggle; $('#wchx').onclick = webToggle; $('#wcta').onclick = function(){ if (!$('#wchat').classList.contains('on')) webToggle(); };
  setTimeout(function(){ var n = $('#wnudge'); if (n) n.classList.add('on'); }, S.skip?10:900);
}
function webToggle(){ var c = $('#wchat'); if (!c) return; var on = !c.classList.contains('on'); c.classList.toggle('on', on); $('#wnudge') && $('#wnudge').classList.remove('on'); if (on && !$('#wmsgs').children.length){ webMsg('a', (XP.website.assistant||{}).greeting||'Hi! How can I help today?'); webChips(); } }
function webMsg(who, html, cls){ var m = $('#wmsgs'); if (!m) return null; m.insertAdjacentHTML('beforeend', '<div class="wm '+who+(cls?' '+cls:'')+'">'+(who==='a'?'<span class="wma">'+WCHAT+'</span>':'')+'<div class="wmb">'+html+'</div></div>'); m.scrollTop = m.scrollHeight; return m.lastElementChild; }
function webChips(){ var W = XP.website, T = W.turns||[], i = S.xs.turn, el = $('#wchips'); if (!el) return; var next = T[i];
  var prev = T[i-1], extra = (!next && prev && prev.chips) ? prev.chips.slice(0, 2) : [];
  el.innerHTML = (next ? '<button class="wchip nx" data-wnext="1">'+esc(next.user)+'</button>' : '')+extra.map(function(c){ return '<button class="wchip" data-wsg="1">'+esc(c)+'</button>'; }).join('');
  $$('#wchips [data-wnext]').forEach(function(b){ b.onclick = function(){ webPlay(); }; });
  $$('#wchips [data-wsg]').forEach(function(b){ b.onclick = function(){ webMsg('u', esc(b.textContent)); webMsg('a', 'In this demo I am prepared for the questions shown. In a pilot I answer from the same sources, for any question within my scope.'); }; }); }
async function webPlay(){ var W = XP.website, t = (W.turns||[])[S.xs.turn]; if (!t || S.xs.busy) return; S.xs.busy = true; $('#wchips').innerHTML = '';
  webMsg('u', esc(t.user)); await xwait(450);
  var steps = t.steps||[], box = webMsg('a', '<div class="wwork"><b>Checking for you…</b><ul>'+steps.map(function(s, k){ return '<li data-k="'+k+'"><span class="wsp"></span>'+xpIq(s.iq)+'<span>'+esc(s.text)+'</span></li>'; }).join('')+'</ul></div>', 'wk');
  for (var k=0;k<steps.length;k++){ await xwait(Math.min(2200, 650 + 260*Math.sqrt(+steps[k].secs||2))); var li = box && box.querySelector('[data-k="'+k+'"]'); if (li) li.classList.add('done'); }
  await xwait(350); if (box) box.classList.add('fold');
  var h = '<p>'+esc(t.reply||'')+'</p>';
  if (t.card) h += '<div class="wrc"><b>'+esc(t.card.title||'')+'</b>'+(t.card.rows||[]).map(function(r){ return '<div class="wrow"><span>'+esc(r.label)+'</span><b>'+esc(r.value)+'</b></div>'; }).join('')+(t.card.note?'<div class="wcn">'+esc(t.card.note)+'</div>':'')+'</div>';
  if (t.launch && W.launch) h += '<button class="wgo" data-wlaunch="1">'+esc(W.launch.label||'Start')+' ›</button>';
  webMsg('a', h); $$('#wmsgs [data-wlaunch]').forEach(function(b){ b.onclick = webLaunch; });
  S.xs.turn++; S.xs.busy = false; webChips(); xpBts(); }
async function webLaunch(){ var L = XP.website.launch, f = $('#wflow'); if (!L || !f) return; $$('#wmsgs [data-wlaunch]').forEach(function(b){ b.disabled = true; });
  f.innerHTML = '<div class="wfc"><div class="wfh"><b>'+esc(L.title||L.label)+'</b><button class="x" id="wfx" aria-label="Close">×</button></div>'+(L.intro?'<p class="wfi">'+esc(L.intro)+'</p>':'')+'<ol class="wfs">'+(L.steps||[]).map(function(s, k){ return '<li data-k="'+k+'"><span class="wfn">'+(k+1)+'</span><div><b>'+esc(s.label)+'</b><span>'+esc(s.detail||'')+'</span></div><span class="wfst">Waiting</span></li>'; }).join('')+'</ol><div class="wfdone" id="wfdone"></div></div>';
  f.classList.add('on'); $('#wfx').onclick = function(){ f.classList.remove('on'); };
  var st = L.steps||[];
  for (var k=0;k<st.length;k++){ var li = f.querySelector('[data-k="'+k+'"]'); if (!li) return; li.classList.add('act'); li.querySelector('.wfst').textContent = 'In progress'; await xwait(1100); li.classList.remove('act'); li.classList.add('done'); li.querySelector('.wfst').textContent = '✓ Done'; }
  var Dn = L.done||{}; $('#wfdone').innerHTML = '<div class="wfok">✓</div><div><b>'+esc(Dn.title||'Submitted')+'</b><p>'+esc(Dn.text||'')+'</p>'+(Dn.ref?'<span class="wref">Reference '+esc(Dn.ref)+'</span>':'')+'</div>';
  S.xs.launched = true; xpBts();
  if (Dn.chat) setTimeout(function(){ webMsg('a', '<p>'+esc(Dn.chat)+'</p>'); }, S.skip?10:900); }
function webBts(){ var W = XP.website, T = (W.turns||[]).slice(0, S.xs.turn), A = W.assistant||{}, ag = A.agentId ? agent(A.agentId) : null;
  var h = '<h3>Behind the scenes</h3><div class="xno"><b>No Work IQ in this channel.</b> '+esc(W.noWorkIQ||'This assistant serves customers outside the organization, so it never reaches Work IQ. Work IQ stays with employees, inside Microsoft 365.')+'</div>';
  h += '<div class="xbk"><b>'+esc(A.name||'Assistant')+'</b><span>'+(ag ? (ag.runtime==='copilot-studio' ? 'Copilot Studio agent' : esc(rtShort(ag.runtime))+' in Microsoft Foundry')+' · '+esc(mdName(ag.model)) : 'Microsoft Foundry agent')+'</span><div class="xbtags">'+(A.iq||['fabric','foundry']).map(xpIq).join('')+'</div></div>';
  h += '<ul class="xtrust"><li><b>Identity.</b> '+esc(A.identity||'The customer signs in on the website. The agent acts for that session and sees only that customer\u2019s records.')+'</li><li><b>Data.</b> '+esc(A.data||'Fabric IQ returns only this customer\u2019s rows; Foundry IQ returns published policies and plan documents.')+'</li><li><b>Safety.</b> '+esc(A.safety||'Guardrails screen every message and every tool result before the agent answers.')+'</li></ul>';
  h += T.length ? T.map(function(t, k){ return '<div class="xturn"><span class="xtn">Turn '+(k+1)+'</span><p>“'+esc(t.user)+'”</p><ul>'+(t.steps||[]).map(function(s){ return '<li>'+xpIq(s.iq)+'<span><b>'+esc(s.tool||IQN[s.iq])+'</b> '+esc(s.text)+'</span></li>'; }).join('')+'</ul></div>'; }).join('') : '<p class="xmut">Open the chat in the bottom right and ask the first question. Each answer shows here: the agent, the IQ it used and why.</p>';
  if (S.xs.launched && W.handoff) h += '<div class="xho"><b>Handoff inside the organization</b><p>'+esc(W.handoff)+'</p></div>';
  return h; }

/* ---------- Teams channel ---------- */
var TAPP = [['Activity','<path d="M4 18h16M6 18V9a6 6 0 0112 0v9"/>'],['Chat','<path d="M4 5h16v11H9l-5 4z"/>'],['Teams','<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.2"/><path d="M3 19c.6-3.4 3-5 6-5s5.4 1.6 6 5M15 14.5c2.6-.3 4.5 1 5 4"/>'],['Calendar','<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 9.5h16M9 3v4M15 3v4"/>'],['Calls','<path d="M7 4l3 3-2 3c1 2 3 4 5 5l3-2 3 3-2 3C10 19 5 14 4 7z"/>'],['Files','<path d="M6 3h8l4 4v14H6z"/>'],['Apps','<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>']];
function tTime(base, addMin){ var m = /^(\d{1,2}):(\d{2})\s*(AM|PM)?$/i.exec(base||'9:10 AM') || [0,9,10,'AM']; var h = +m[1] % 12 + (/pm/i.test(m[3]||'')?12:0), mi = +m[2] + Math.round(addMin||0); h += Math.floor(mi/60); mi = mi%60; var ap = h>=12?'PM':'AM'; var hh = h%12||12; return hh+':'+(mi<10?'0':'')+mi+' '+ap; }
function tAv(name, col){ return '<span class="tpav" style="background:'+(col||'#6264A7')+'">'+esc(initials(name||'?'))+'</span>'; }
function tAgentAv(a){ return '<span class="tpav tag" style="background:'+(RTC[a&&a.runtime]||'#5B5FC7')+'" title="'+esc(a?a.name:'Agent')+'">'+esc(initials(a?a.name:'Agent'))+'</span>'; }
function tMention(s){ var out = esc(s), names = AG.map(function(a){ return a.name; }).concat(((XP.teams||{}).mentions)||[]).sort(function(a, b){ return b.length - a.length; }); names.forEach(function(n){ var e = esc(n); out = out.split('@'+e).join('\u0001'+e+'\u0002'); }); return out.replace(/\u0001/g, '<span class="tmen">@').replace(/\u0002/g, '</span>'); }
function teamsRenderX(){ var T = XP.teams, chs = T.channels || ['General', T.channel, 'Weekly review'], ag = agent(T.agentId) || AG[0];
  var tAgs = uniq([T.agentId].concat((T.threads||[]).map(function(x){ return x.agent; }))).map(agent).filter(Boolean), tCS = tAgs.filter(function(a){ return a.runtime==='copilot-studio'; }).length;
  var tPub = (!tCS ? 'Published from Microsoft Foundry to Teams.' : (tCS===tAgs.length ? 'Published to Teams from Copilot Studio.' : 'Published to Teams from Microsoft Foundry and Copilot Studio.'))+(tAgs.length===1 ? ' It answers' : ' They answer')+' when someone @mentions '+(tAgs.length===1 ? 'it' : 'them')+', with that person\u2019s permissions.';
  $('#xstage').innerHTML = '<div class="tms"><nav class="tapp" aria-label="Teams apps">'+TAPP.map(function(x){ return '<span class="'+(x[0]==='Teams'?'on':'')+'"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">'+x[1]+'</svg><small>'+x[0]+'</small></span>'; }).join('')+'</nav>'+
   '<div class="tlist"><div class="tlh">Teams</div><div class="tteam"><span class="tsq">'+esc(initials(T.team))+'</span><b>'+esc(T.team)+'</b></div><ul>'+uniq(chs).map(function(c){ return '<li class="'+(c===T.channel?'on':'')+'"># '+esc(c)+'</li>'; }).join('')+'</ul><div class="tlh">Agents in this team</div><ul class="tags">'+tAgs.map(function(a){ return '<li>'+tAgentAv(a)+'<span>'+esc(a.name)+'</span></li>'; }).join('')+'</ul><div class="tnote">'+tPub+'</div></div>'+
   '<div class="tmain"><div class="tch"><span class="tsq">'+esc(initials(T.team))+'</span><div><b>'+esc(T.channel)+'</b><span>'+esc(T.team)+'</span></div><div class="ttabs"><span class="on">Posts</span><span>Files</span><span>Agent activity</span></div></div><div class="tposts" id="tposts" aria-live="polite"></div><div class="tcomp" id="tcomp"></div></div></div>';
  tComposer(); }
function tComposerX(){ var T = XP.teams, th = (T.threads||[])[S.xs.th], el = $('#tcomp'); if (!el) return;
  el.innerHTML = th ? '<div class="tbox"><span class="tbt">'+tAv(th.from.name, th.from.color)+'<span>'+tMention(th.text)+'</span></span><button class="btn primary sm" id="tpost" data-tour="tpost">Post</button></div>' : '<div class="tbox done"><span>All requests in this channel are answered. Open <b>Behind the scenes</b> to see which agents and IQ did the work.</span></div>';
  if ($('#tpost')) $('#tpost').onclick = tPlay; }
async function tPlayX(){ var T = XP.teams, i = S.xs.th, th = (T.threads||[])[i]; if (!th || S.xs.busy) return; S.xs.busy = true; $('#tcomp').innerHTML = '';
  var ag = agent(th.agent) || agent(T.agentId) || AG[0], t0 = th.time || tTime(T.startTime, i*14), mins = +th.minutes || 3, steps = th.steps||[];
  var pid = 'tp'+i, P = $('#tposts');
  P.insertAdjacentHTML('beforeend', '<article class="tpost" id="'+pid+'"><div class="tph">'+tAv(th.from.name, th.from.color)+'<b>'+esc(th.from.name)+'</b><span class="tpr">'+esc(th.from.role||'')+'</span><span class="tpt">'+esc(t0)+'</span></div><div class="tpx">'+tMention(th.text)+'</div><div class="treps" id="'+pid+'r"></div></article>');
  P.scrollTop = P.scrollHeight; await xwait(700);
  var R2 = $('#'+pid+'r'); R2.insertAdjacentHTML('beforeend', '<div class="trep" id="'+pid+'w"><div class="tph">'+tAgentAv(ag)+'<b>'+esc(ag.name)+'</b><span class="tbot">Agent</span><span class="tpt">'+esc(t0)+'</span></div><div class="acd"><div class="acdh"><span class="spin"></span><b>'+esc(th.ack||'On it. I will post the result here.')+'</b></div><div class="acdt">Working · <span id="'+pid+'c">00:00</span> of about '+fmtMin(mins)+'</div><div class="aprog"><i id="'+pid+'b"></i></div><ul class="acds" id="'+pid+'s"></ul></div></div>');
  P.scrollTop = P.scrollHeight;
  var total = Math.min(26000, Math.max(4000, 2600 + 2600*Math.sqrt(mins))), per = total/(steps.length+1), tS = Date.now(), done = false;
  var iv = setInterval(function(){ var f = Math.min(1, (Date.now()-tS)/(total/igSpd())); var c = $('#'+pid+'c'); if (c) c.textContent = fmtClock(mins*60*f); var b = $('#'+pid+'b'); if (b) b.style.width = Math.round(f*100)+'%'; if (done || f>=1) clearInterval(iv); }, 200);
  for (var k=0;k<steps.length;k++){ var s = steps[k], sa = agent(s.agent) || ag; await xwait(per);
    $('#'+pid+'s').insertAdjacentHTML('beforeend', '<li>'+tAgentAv(sa)+'<span class="acdx"><b>'+esc(sa.name)+'</b> '+esc(s.text)+'</span>'+xpIq(s.iq)+(s.minutes?'<small>'+fmtMin(+s.minutes)+'</small>':'')+'</li>'); P.scrollTop = P.scrollHeight; }
  await xwait(per); done = true; clearInterval(iv);
  var Rp = th.reply||{}, tEnd = tTime(T.startTime || '9:10 AM', i*14 + mins);
  $('#'+pid+'w').outerHTML = '<div class="trep" id="'+pid+'w"><div class="tph">'+tAgentAv(ag)+'<b>'+esc(ag.name)+'</b><span class="tbot">Agent</span><span class="tpt">'+esc(tEnd)+' · worked '+fmtMin(mins)+'</span></div><div class="acd fin" data-tour="tcard"><div class="acdh"><b>'+esc(Rp.title||'Done')+'</b><span class="aig2">AI generated</span></div><p>'+tMention(Rp.summary||'')+'</p>'+
    (Rp.facts?'<table class="afs">'+Rp.facts.map(function(f){ return '<tr><td>'+esc(f.label)+'</td><td><b>'+esc(f.value)+'</b></td></tr>'; }).join('')+'</table>':'')+
    (Rp.bullets?'<ul class="abl">'+Rp.bullets.map(function(b){ return '<li>'+esc(b)+'</li>'; }).join('')+'</ul>':'')+
    (Rp.sources?'<div class="asrc">'+Rp.sources.map(function(s2, n){ return '<span class="asr" style="--c:'+IQC[s2.iq]+'"><i>'+(n+1)+'</i>'+esc(s2.title)+'</span>'; }).join('')+'</div>':'')+
    '<div class="aact" id="'+pid+'a">'+(Rp.actions||(xpHas('console') ? ['Approve','Open in the console'] : ['Approve','Open the '+RN()])).map(function(a2, n){ return '<button class="btn sm'+(n===0?' primary':'')+'" data-tact="'+n+'">'+esc(a2)+'</button>'; }).join('')+'</div></div></div>';
  P.scrollTop = P.scrollHeight;
  $$('#'+pid+'a [data-tact]').forEach(function(b){ b.onclick = function(){ var n = +b.getAttribute('data-tact'); if (n===0 && th.approve) tApprove(i, pid); else if (/console/i.test(b.textContent) && xpHas('console')){ xpClose(); openWorkspace(SC.recordId); } else b.classList.add('on'); }; });
  if (th.reactions) $('#'+pid).insertAdjacentHTML('beforeend', '<div class="treact">'+th.reactions.map(function(r){ return '<span>'+esc(r)+'</span>'; }).join('')+'</div>');
  S.xs.th++; S.xs.busy = false; tComposer(); xpBts(); }
async function tApprove(i, pid){ var th = XP.teams.threads[i], A = th.approve||{}, ag = agent(th.agent) || AG[0]; var el = $('#'+pid+'a'); if (!el || el.classList.contains('ok')) return;
  el.classList.add('ok'); el.innerHTML = '<span class="st good">✓ '+esc(A.by ? 'Approved by '+A.by : 'Approved')+'</span><span class="acn">'+esc(A.result||'The agents carry out the approved steps.')+'</span>';
  if (A.followup){ await xwait(1300); $('#'+pid+'r').insertAdjacentHTML('beforeend', '<div class="trep"><div class="tph">'+tAgentAv(ag)+'<b>'+esc(ag.name)+'</b><span class="tbot">Agent</span></div><div class="tpx">'+tMention(A.followup)+'</div></div>'); var P = $('#tposts'); if (P) P.scrollTop = P.scrollHeight; } }
function teamsBts(){ var T = XP.teams, done = (T.threads||[]).slice(0, S.xs.th);
  var h = '<h3>Behind the scenes</h3><div class="xyes"><b>Work IQ is in scope here.</b> '+esc(T.workIQ||'This is an internal channel. Agents read the Microsoft 365 context the asking employee can see: threads, meetings, email and files.')+'</div>';
  h += '<ul class="xtrust"><li><b>Where the agents live.</b> '+(agHasCS() ? 'Built in Microsoft Foundry, extended by makers in Copilot Studio, published to Microsoft Teams.' : 'Built and hosted in Microsoft Foundry, published to Microsoft Teams.')+'</li><li><b>Whose permissions.</b> Each request runs with the permissions of the person who asked.</li><li><b>Who decides.</b> Agents prepare the work; a person approves before anything changes.</li></ul>';
  h += done.length ? done.map(function(th, k){ return '<div class="xturn"><span class="xtn">Request '+(k+1)+' · '+fmtMin(+th.minutes||3)+'</span><p>'+esc(th.from.name)+': “'+esc(th.text)+'”</p><ul>'+(th.steps||[]).map(function(s){ var a = agent(s.agent); return '<li>'+xpIq(s.iq)+'<span><b>'+esc(a?a.name:'Agent')+'</b> '+esc(s.text)+'</span></li>'; }).join('')+'</ul></div>'; }).join('') : '<p class="xmut">Select <b>Post</b> to send the first request. Each answer shows here: the agents, the IQ they used and how long the work took.</p>';
  return h; }

/* ---------- voice agent ---------- */
/* Audio starts off. The most natural voice the browser offers is chosen by default: Microsoft Edge's online natural
   voices (Ava, Andrew, Emma and Brian first), then Apple premium and enhanced voices, then Google voices. Captions always run.
   The browser voice is a synthetic preview: the screen says so, and names the production voice the live agent speaks with
   (an Azure Speech HD voice through Voice Live), which sounds far more natural. */
var XV = {voices:[], agent:null, caller:null, pickA:null, pickC:null, on:false, timer:null, t0:0, el:0, spans:[], gen:0, cut:0, ra:[], rc:[]};
var VFEM = /\b(ava|emma|jenny|aria|michelle|sonia|libby|samantha|zira|allison|susan|joanna|ana|nova|zoe|karen|moira|tessa|fiona|serena|victoria|clara|hazel|jane|nancy|sara|ashley|amber|cora|elizabeth|monica|natasha|emily|olivia|female)\b/i;
var VMAL = /\b(andrew|brian|guy|christopher|eric|ryan|davis|tony|roger|steffan|daniel|alex|evan|nathan|tom|aaron|arthur|oliver|thomas|mark|david|george|jason|brandon|jacob|william|liam|male)\b/i;
function xvTier(v){ var n = (v.name||'')+' '+(v.voiceURI||'');
  if (/espeak|compact|novelty|bad news|good news|bells|boing|bubbles|cellos|whisper|zarvox|trinoids|pipe organ|jester|superstar|wobble|albert|bahh|deranged|hysterical/i.test(n)) return -100;
  if (/(Ava|Andrew|Emma|Brian)Multilingual/i.test(n)) return 100;
  if (/\b(Ava|Andrew|Emma|Brian)\b[^-]*(Online|Natural)/i.test(n)) return 96;
  if (/Online \(Natural\)|\(Natural\)/i.test(n)) return 88;
  if (/\(Premium\)/i.test(n)) return 82;
  if (/\(Enhanced\)/i.test(n)) return 72;
  if (/Google (US|UK) English/i.test(n)) return 64;
  if (/neural|online/i.test(n)) return 58;
  if (/^(Samantha|Alex|Daniel|Karen|Moira|Tessa|Fiona|Ava|Zoe|Evan|Nathan)\b/i.test(v.name||'')) return 45;
  if (/microsoft/i.test(n)) return 22;
  return 12; }
function xvLang(v){ var l = String(v.lang||'').toLowerCase().replace('_', '-'); return /^en-us/.test(l) ? 20 : (/^en/.test(l) ? 12 : -60); }
function xvScore(v, want){ var n = v.name||'', s = xvTier(v) + xvLang(v);
  if (want==='f'){ if (VFEM.test(n)) s += 14; else if (VMAL.test(n)) s -= 10; if (/\bAva/i.test(n)) s += 3; }
  if (want==='m'){ if (VMAL.test(n)) s += 14; else if (VFEM.test(n)) s -= 10; if (/\bAndrew/i.test(n)) s += 3; }
  return s; }
function xvLabel(v){ if (!v) return 'Captions only'; var t = xvTier(v), n = String(v.name||'').replace(/^Microsoft\s+/, '').replace(/\s*-\s*English.*$/, '').replace(/\s*\((Natural|Premium|Enhanced)\)/g, '').replace(/\s+Online\b/, '').replace(/Multilingual/, ' multilingual');
  return n + (t>=88 ? ' · natural' : (t>=80 ? ' · premium' : (t>=72 ? ' · enhanced' : ''))); }
function xvShort(n){ return String(n||'').split(/[\s,·(]/)[0] || 'Agent'; }
/* the synthetic preview voice and the production voice it stands in for */
var VHD = 'https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices';
var VLIVE = 'https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live';
var VSYNI = '<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M2.5 9v2M5.5 6.5v7M8.5 3.5v13M11.5 7v6M14.5 5v10M17.5 8.5v3"/></svg>';
function xvProd(){ var n = String((XP.voice||{}).voiceName||'').trim(); return {name:n, hd:!n || /\bHD\b|Dragon/i.test(n)}; }
function xvProdWho(){ var p = xvProd(); return p.name ? '<b>'+esc(p.name)+'</b>, '+(p.hd ? 'an Azure Speech HD voice' : 'a production Azure Speech voice') : 'an Azure Speech HD voice'; }
function xvSynLine(short){ var p = xvProd(); return 'The live agent speaks with '+xvProdWho()+' that sounds far more natural'+(short || !p.hd ? '.' : ': it reads the emotion in the words and speaks with natural pauses and emphasis.'); }
function xvSynFlash(){ var sy = $('#vsyn'); if (!sy) return; sy.classList.remove('flash'); void sy.offsetWidth; sy.classList.add('flash'); }
function xvNoVoice(){ var a = $('#vsa'), c = $('#vsc'); if (XV.voices.length) return; [a, c].forEach(function(x){ if (x){ x.innerHTML = '<option>Captions only in this browser</option>'; x.disabled = true; } }); var t = $('#vtip'); if (t) t.textContent = 'This browser has no speech voices, so the call plays with captions. For natural preview voices such as Ava and Andrew, open the demo in Microsoft Edge.'; var bv = $('#vbv'); if (bv) bv.textContent = 'captions only'; }
function xvLoad(){ if (!window.speechSynthesis){ xvNoVoice(); return; } var vs = speechSynthesis.getVoices() || []; if (!vs.length) return; XV.voices = vs;
  var V = XP.voice||{}, wa = V.agentVoice==='m' ? 'm' : 'f', wc = V.callerVoice || (wa==='f' ? 'm' : 'f');
  function rank(want){ var r = vs.filter(function(v){ return xvTier(v) > -50 && xvLang(v) > 0; }); if (!r.length) r = vs.slice(); return r.sort(function(a, b){ return xvScore(b, want) - xvScore(a, want); }); }
  XV.ra = rank(wa); XV.agent = XV.pickA || XV.ra[0];
  XV.rc = rank(wc).filter(function(v){ return v!==XV.agent; }); if (!XV.rc.length) XV.rc = [XV.agent]; XV.caller = XV.pickC || XV.rc[0];
  function fill(sel, list, cur, onpick){ if (!sel) return; sel.disabled = false; sel.innerHTML = list.slice(0, 16).map(function(v, k){ return '<option value="'+k+'"'+(v===cur?' selected':'')+'>'+esc(xvLabel(v))+(k===0?' (recommended)':'')+'</option>'; }).join(''); sel.onchange = function(){ onpick(list[+sel.value]); xvNames(); }; }
  fill($('#vsa'), XV.ra, XV.agent, function(v){ XV.agent = XV.pickA = v; });
  fill($('#vsc'), XV.rc, XV.caller, function(v){ XV.caller = XV.pickC = v; });
  var tip = $('#vtip'); if (tip) tip.textContent = xvTier(XV.agent) >= 88 ? 'These are synthetic voices built into this browser, used only to preview the call. The most natural ones (Ava and Andrew) are picked first.' : 'These are synthetic voices built into this browser. For the most natural preview (Ava, Andrew, Emma and Brian), open the demo in Microsoft Edge while online.';
  xvNames(); }
function xvNames(){ var bv = $('#vbv'); if (bv) bv.textContent = XV.agent ? xvLabel(XV.agent) : 'captions only'; }
if (window.speechSynthesis){ try { speechSynthesis.onvoiceschanged = xvLoad; } catch(e){} }
function xvChunks(text){ var out = [], re = /[^.!?]+[.!?]+["')\]]*\s*|[^.!?]+$/g, m; while ((m = re.exec(text))){ if (m[0].trim()) out.push(m[0]); } return out.length ? out : [text]; }
/* speak one line sentence by sentence; onb(charIndex) follows the words when the voice reports them */
function xvSpeak(text, who, onb){ return new Promise(function(res){ var words = String(text).split(/\s+/).length, est = Math.max(1200, words*360)/igSpd();
  if (S.skip) return setTimeout(res, 10);
  var v = who==='caller' ? XV.caller : XV.agent, gen = XV.gen, cut = XV.cut;
  if (!XV.on || !window.speechSynthesis || !v) return setTimeout(res, est);
  var parts = xvChunks(String(text)), off = 0, i = 0, done = false;
  function fin(){ if (done) return; done = true; res(); }
  setTimeout(fin, est*2 + 3000);
  function next(){ if (done) return; if (gen!==XV.gen || cut!==XV.cut || i>=parts.length || !XV.on){ fin(); return; } var p = parts[i++], base = off; off += p.length;
    var u = new SpeechSynthesisUtterance(p.trim()); u.voice = v; u.lang = v.lang || 'en-US'; u.rate = Math.min(1.6, (who==='caller'?1.03:1)*(S.pace>1?1.2:1.08)); u.pitch = 1;
    u.onboundary = function(e){ if (onb && e.name!=='sentence') onb(base + (e.charIndex||0)); };
    u.onend = function(){ setTimeout(next, 90); }; u.onerror = function(){ fin(); };
    try { speechSynthesis.speak(u); } catch(e){ fin(); } }
  next(); }); }
function xpStopVoice(){ XV.gen++; XV.cut++; if (XV.timer){ clearInterval(XV.timer); XV.timer = null; } try { if (window.speechSynthesis) speechSynthesis.cancel(); } catch(e){} }
var VORB = '<div class="vorb" id="vorb" aria-hidden="true"><div class="vo1"></div><div class="vo2"></div><div class="vring"></div><div class="vwave">'+[1,2,3,4,5,6,7,8,9,10,11].map(function(){ return '<i></i>'; }).join('')+'</div></div>';
var VSPK = {off:'<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M3 8h3l4-3.5v11L6 12H3z"/><path d="M13.5 8l4 4M17.5 8l-4 4"/></svg>', on:'<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M3 8h3l4-3.5v11L6 12H3z"/><path d="M13.5 7.5a3.5 3.5 0 010 5M15.5 5a7 7 0 010 10"/></svg>'};
function xvAudBtn(){ var b = $('#vaud'); if (!b) return; b.setAttribute('aria-pressed', XV.on); b.classList.toggle('on', XV.on); b.innerHTML = (XV.on ? VSPK.on : VSPK.off)+'<span>'+(XV.on ? 'Audio on' : 'Audio off')+'</span>'; b.title = XV.on ? 'Turn the audio off (captions keep running)' : 'Turn the audio on'; var st = $('#vaudst'); if (st) st.textContent = XV.on ? 'Audio on · synthetic preview voice' : 'Captions · audio off'; }
function voiceRenderX(){ var V = XP.voice, cu = V.caller||{}, ag = agent(V.agentId);
  $('#xstage').innerHTML = '<div class="vx"><div class="vleft"><div class="vcard"><div class="vtop"><span class="vch"><i class="vlive"></i>'+esc(V.channel==='web'?'Website voice':(V.channel==='teams'?'Teams call':'Phone · inbound call'))+'</span><span class="vtimer" id="vtimer">00:00</span></div>'+
   '<div class="vwho"><span class="vcav">'+esc(initials(cu.name||'Caller'))+'</span><div><b>'+esc(cu.name||'Caller')+'</b><span>'+esc(cu.detail||'')+'</span></div></div>'+VORB+'<div class="vstate" id="vstate">Ready</div>'+
   '<div class="vctl"><button class="btn primary" id="vplay" data-tour="vplay">Start the call</button><button class="btn sm" id="vnext">Next line</button><button type="button" class="vaud" id="vaud" aria-pressed="false"></button></div>'+
   '<div class="vchips"><span>'+esc(V.pipeline==='cascaded'?'Cascaded pipeline':'Speech-to-speech')+'</span><span>'+(xvProd().hd ? 'HD voice' : 'Natural voice')+' in production</span><span>Interruptions on</span><span>'+esc((V.audience||'customer')==='customer'?'Customer line':'Employee line')+'</span></div>'+
   '<details class="vopts" id="vopts"><summary>Voices</summary><label>Agent voice<select id="vsa"><option>Loading voices…</option></select></label><label>Caller voice<select id="vsc"><option>Loading voices…</option></select></label><p class="vtip" id="vtip"></p></details>'+
   '<div class="vagent"><b>'+esc(V.agentName||(ag?ag.name:'Voice agent'))+'</b><span>Microsoft Foundry voice agent · '+esc(V.voiceName||'natural HD voice')+(V.voiceStyle?' ('+esc(V.voiceStyle)+')':'')+'</span><span class="vbvl">Synthetic preview in this browser: <b id="vbv">checking voices…</b></span></div></div></div>'+
   '<div class="vmid"><div class="vtrh"><span>Live transcript</span><span class="vaudst" id="vaudst"></span></div>'+
   '<div class="vsyn" id="vsyn" role="note">'+VSYNI+'<div><b>Synthetic preview voice.</b> In this demo a voice built into your browser stands in for the real one. '+xvSynLine()+' <a href="'+VHD+'" target="_blank" rel="noopener noreferrer">About HD voices</a></div></div>'+
   '<div class="vtr" id="vtr" aria-live="polite"></div></div>'+
   '<div class="vright"><div class="vtabs"><button data-vt="trace" class="on">Trace</button><button data-vt="setup">Agent setup</button></div><div class="vtp" id="vtp"></div></div></div>';
  XV.spans = []; XV.tab = 'trace'; XV.el = 0; S.xs.vi = 0; S.xs.vplaying = false; S.xs.vstats = {tools:0, subs:0, hand:0}; xvAudBtn(); xvLoad(); vTab(); setTimeout(xvNoVoice, 1500);
  vLine('<div class="vhint">'+VSPK.off+'<span><b>Audio is off.</b> Captions show every word. Select <b>Audio off</b> to hear a synthetic preview of the call in the most natural voice this browser has.</span></div>', 'vnote');
  $('#vplay').onclick = function(){ if (S.xs.vplaying){ xvPause(); return; } xvStart(); };
  $('#vnext').onclick = function(){ if (!S.xs.vplaying) xvStep(); };
  $('#vaud').onclick = function(){ XV.on = !XV.on; xvAudBtn(); if (!XV.on){ XV.cut++; try { speechSynthesis.cancel(); } catch(e){} } var n = $('#vtr .vnote'); if (n && XV.on) n.parentNode.removeChild(n); if (XV.on) xvSynFlash(); };
  $$('#xstage [data-vt]').forEach(function(b){ b.onclick = function(){ XV.tab = b.getAttribute('data-vt'); $$('#xstage [data-vt]').forEach(function(x){ x.classList.toggle('on', x===b); }); vTab(); }; }); }
function vState(s, lbl){ var o = $('#vorb'), t = $('#vstate'); if (o) o.className = 'vorb '+s; if (t) t.textContent = lbl || s; }
function vTimerStart(){ if (XV.timer) return; XV.t0 = Date.now() - (XV.el||0); XV.timer = setInterval(function(){ XV.el = Date.now() - XV.t0; var t = $('#vtimer'); if (t) t.textContent = fmtClock(XV.el/1000); }, 500); }
function vSpanX(name, ms, kind){ XV.spans.push({n:name, ms:ms, k:kind||'model'}); if (XV.tab==='trace') vTab(); }
function vTabX(){ var p = $('#vtp'); if (!p) return; var V = XP.voice||{};
  if (XV.tab==='setup'){ var I = V.instructions||{}, tools = (V.lines||[]).filter(function(l){ return l.who==='tool'; }), subs = uniq((V.lines||[]).filter(function(l){ return l.who==='delegate'; }).map(function(l){ return l.agent; })).map(agent).filter(Boolean);
    p.innerHTML = '<div class="vset"><div class="vrow"><b>Interacts by</b><span class="vpill on">Voice</span><span class="vpill">Text</span></div>'+
     '<div class="vrow"><b>Model path</b><span class="vpill'+(V.pipeline!=='cascaded'?' on':'')+'">Speech-to-speech · realtime model</span><span class="vpill'+(V.pipeline==='cascaded'?' on':'')+'">Cascaded · recognition › language model › voice</span></div>'+
     (V.model ? '<div class="vrow"><b>Model</b><span>'+esc(mdName(V.model))+(V.pipeline==='cascaded' ? ' language model between Azure Speech recognition and the voice' : ' realtime speech-to-speech model')+', through <a href="'+VLIVE+'" target="_blank" rel="noopener noreferrer">Voice Live</a></span></div>' : '')+
     '<div class="vrow"><b>Voice</b><span>'+esc(V.voiceName||'Natural HD voice')+(V.voiceStyle?' · '+esc(V.voiceStyle):'')+'<em class="vsyn3">'+(xvProd().hd ? 'An Azure Speech HD voice' : 'An Azure Speech voice')+' in production. This demo previews the call with a synthetic voice from the browser.</em></span></div>'+
     ['personality','tone','goal','guardrails'].filter(function(k){ return I[k]; }).map(function(k){ return '<div class="vins"><b># '+k.charAt(0).toUpperCase()+k.slice(1)+'</b><p>'+esc(I[k])+'</p></div>'; }).join('')+
     (tools.length?'<div class="vrow col"><b>Tools</b>'+tools.map(function(l){ return '<span class="vtool">'+xpIq(l.iq||'fabric')+'<code>'+esc(l.name)+'</code></span>'; }).join('')+'</div>':'')+
     (subs.length?'<div class="vrow col"><b>Specialist agents it can call</b>'+subs.map(function(a){ return '<span class="vtool">'+tAgentAv(a)+esc(a.name)+'</span>'; }).join('')+'</div>':'')+
     '<div class="vrow col"><b>Channels</b><span>'+esc(V.channels||'Phone number · website voice · Microsoft Teams')+'</span></div>'+
     '<div class="vrow col"><b>Recording</b><span>'+esc(V.recording||'Off by default. Transcripts are kept for review only when the organization turns them on.')+'</span></div>'+
     ((V.audience||'customer')==='customer' ? '<div class="xno"><b>No Work IQ on this call.</b> The caller is a customer, so the agent uses Fabric IQ for their own records and Foundry IQ for published policy. Work IQ stays with employees.</div>' : '')+'</div>';
    return; }
  var tot = XV.spans.reduce(function(a, s){ return a + s.ms; }, 0), mx = Math.max.apply(null, [1].concat(XV.spans.map(function(s){ return s.ms; })));
  p.innerHTML = '<div class="vtrc"><div class="vtrt"><b>'+esc(V.traceTitle||'Conversation trace')+'</b><span>'+XV.spans.length+' spans · '+(tot/1000).toFixed(2)+' s</span></div>'+(XV.spans.length ? XV.spans.map(function(s, n){ return '<div class="vsp '+s.k+(n===XV.spans.length-1?' new':'')+'"><span class="vsn">'+esc(s.n)+'</span><span class="vsb"><i style="width:'+Math.max(3, Math.round(s.ms/mx*100))+'%"></i></span><span class="vsm">'+(s.ms>=1000 ? (s.ms/1000).toFixed(2)+' s' : s.ms+' ms')+'</span></div>'; }).join('') : '<p class="xmut">Start the call. Every step shows here as a span: speech recognition, the model\u2019s decisions, tool calls, specialist agents and speech.</p>')+'</div>'; }
function vLine(html, cls){ var T = $('#vtr'); if (!T) return null; T.insertAdjacentHTML('beforeend', '<div class="vl '+cls+'">'+html+'</div>'); T.scrollTop = T.scrollHeight; return T.lastElementChild; }
function vRand(k, a, b){ var x = Math.sin((k+1)*9301 + 49297) * 233280; x = x - Math.floor(x); return Math.round(a + x*(b-a)); }
/* live captions: words light up as they are spoken (or at speaking pace when the audio is off) */
async function vSay(el, text, who, cut){ var p = el.querySelector('.vcap'), words = String(text).split(/\s+/).filter(Boolean), n = cut ? Math.max(3, Math.round(words.length*cut)) : words.length;
  p.innerHTML = words.map(function(w){ return '<span>'+esc(w)+'</span>'; }).join(' '); var sp = p.children, k = 0, gen = XV.gen;
  function upto(j){ j = Math.min(n, j); for (; k<j; k++) sp[k].classList.add('on'); var T = $('#vtr'); if (T) T.scrollTop = T.scrollHeight; }
  var wps = (who==='caller' ? 2.9 : 2.7)*(XV.on ? igSpd()*1.08 : igSpd()), t0 = Date.now(), said = words.slice(0, n).join(' ');
  var iv = setInterval(function(){ if (gen!==XV.gen){ clearInterval(iv); return; } upto(Math.floor((Date.now()-t0)/1000*wps) + 1); }, 90);
  await xvSpeak(said, who, function(ci){ upto(said.slice(0, ci).split(/\s+/).length); });
  clearInterval(iv); if (gen!==XV.gen) return; upto(n);
  if (cut){ for (var j=n; j<words.length; j++) sp[j].classList.add('cut'); el.classList.add('cutoff'); el.insertAdjacentHTML('beforeend', '<span class="vcut">Interrupted · the agent stops and listens</span>'); try { speechSynthesis.cancel(); } catch(e){} } }
function vSummary(V){ var st = S.xs.vstats||{}, h = '<div class="vsumh"><b>Call summary</b><span>'+(st.hand ? 'Handed to a person with the full context' : 'Resolved by the voice agent')+'</span></div>'+(V.outcome?'<p>'+esc(V.outcome)+'</p>':'')+
  '<div class="vsumk"><div><b>'+fmtClock((XV.el||0)/1000)+'</b><span>call time</span></div><div><b>'+(st.tools||0)+'</b><span>tool call'+(st.tools===1?'':'s')+'</span></div><div><b>'+(st.subs||0)+'</b><span>specialist agent'+(st.subs===1?'':'s')+'</span></div><div><b>'+(st.hand||0)+'</b><span>handoff'+(st.hand===1?'':'s')+'</span></div></div>'+
  '<p class="vsyn2">Heard in a synthetic preview voice from this browser. '+xvSynLine(true)+'</p>';
  return h; }
async function xvStepX(){ var V = XP.voice, L = V.lines||[], i = S.xs.vi, l = L[i], gen = XV.gen;
  if (!l) { vState('ended', 'Call ended'); if (XV.timer){ clearInterval(XV.timer); XV.timer = null; } S.xs.vplaying = false; var b = $('#vplay'); if (b) b.textContent = 'Replay'; if (!S.xs.vout){ S.xs.vout = 1; vLine(vSummary(V), 'vout'); } return false; }
  S.xs.vi++; vTimerStart(); var vn = xvShort(V.voiceName || 'Agent'), nx = L[i+1], st = S.xs.vstats;
  if (l.who==='caller'){ vState('listening', l.interrupt ? 'Listening · barge-in' : 'Listening'); var el = vLine('<span class="vwho2">'+esc(xFirst((V.caller||{}).name||'Caller'))+(l.interrupt?' <i class="vbi">Barge-in</i>':'')+'</span><p class="vcap"></p>', 'vc'); vSpan(l.interrupt ? 'Barge-in detected' : 'Speech recognition', l.interrupt ? vRand(i, 90, 160) : vRand(i, 150, 260), 'asr'); await vSay(el, l.text, 'caller'); }
  else if (l.who==='agent'){ vState('thinking', 'Thinking'); await xwait(420); if (gen!==XV.gen) return false; vSpan('Model: response', vRand(i, 900, 1700), 'model'); vState('speaking', 'Speaking'); var ea = vLine('<span class="vwho2">'+esc(V.agentName||'Agent')+'</span><p class="vcap"></p>', 'va'); vSpan('Speech · '+vn, vRand(i+7, 600, 1500), 'tts'); await vSay(ea, l.text, 'agent', nx && nx.who==='caller' && nx.interrupt ? 0.55 : 0); }
  else if (l.who==='tool'){ st.tools++; vState('checking', 'Checking'); vSpan('Model: tool decision', vRand(i, 600, 900), 'model'); var args = Object.keys(l.args||{}).map(function(k){ return '<div><span>'+esc(k)+':</span> '+esc(l.args[k])+'</div>'; }).join('');
    var tl = vLine('<div class="vtc"><div class="vtch">'+xpIq(l.iq||'fabric')+'<code>'+esc(l.name)+'</code><span class="spin"></span></div><div class="vargs">'+args+'</div></div>', 'vt'); await xwait(Math.min(3200, 900 + 900*Math.sqrt(+l.secs||2))); if (gen!==XV.gen) return false;
    if (tl){ tl.querySelector('.spin').outerHTML = '<span class="vok">✓ '+((+l.secs||2).toFixed(1))+' s</span>'; tl.querySelector('.vtc').insertAdjacentHTML('beforeend', '<div class="vres">'+esc(l.result||'')+'</div>'); } vSpan('Tool: '+l.name, Math.round((+l.secs||2)*1000), 'tool'); }
  else if (l.who==='delegate'){ st.subs++; var sa = agent(l.agent); vState('checking', 'Working with a specialist'); var dl = vLine('<div class="vtc deleg"><div class="vtch">'+(sa?tAgentAv(sa):'')+'<b>'+esc(sa?sa.name:'Specialist agent')+'</b><span class="vtag">Specialist · text</span><span class="spin"></span></div><div class="vargs"><div>'+esc(l.task||'')+'</div></div></div>', 'vt'); await xwait(Math.min(4200, 1100 + 900*Math.sqrt(+l.secs||4))); if (gen!==XV.gen) return false;
    if (dl){ dl.querySelector('.spin').outerHTML = '<span class="vok">✓ '+((+l.secs||4).toFixed(1))+' s</span>'; dl.querySelector('.vtc').insertAdjacentHTML('beforeend', '<div class="vres">'+esc(l.result||'')+'</div>'); } vSpan('Specialist: '+(sa?sa.name:'agent'), Math.round((+l.secs||4)*1000), 'sub'); }
  else if (l.who==='handoff'){ st.hand++; vState('thinking', 'Handing off'); vLine('<div class="vtc hand"><div class="vtch"><b>Warm handoff to '+esc(l.to||'a specialist')+'</b></div><div class="vres">'+esc(l.summary||'')+'</div></div>', 'vt'); vSpan('Handoff with summary', vRand(i, 300, 600), 'sub'); await xwait(900); }
  if (gen!==XV.gen) return false;
  vState('idle', nx && nx.who==='caller' ? 'Listening' : 'Waiting'); return true; }
async function xvStart(){ var b = $('#vplay'); if (S.xs.vi >= (XP.voice.lines||[]).length){ voiceRender(); b = $('#vplay'); }
  S.xs.vplaying = true; if (b) b.textContent = 'Pause'; var gen = XV.gen;
  while (S.xs.vplaying && gen===XV.gen){ var more = await xvStep(); if (!more || gen!==XV.gen) break; var n2 = (XP.voice.lines||[])[S.xs.vi]; await xwait(n2 && n2.interrupt ? 60 : 380); } }
function xvPause(){ S.xs.vplaying = false; XV.cut++; var b = $('#vplay'); if (b) b.textContent = 'Resume'; try { speechSynthesis.cancel(); } catch(e){} }

/* ===== Microsoft IQ preview: the enterprise context platform, business plugins, knowledge graphs, continuous improvement,
   Copilot Home and Cowork, live meetings, voice lines, events, clarifying questions and agent controls.
   Wrappers call the engine's originals, renamed with an X suffix. Everything stays off when the demo has no "iqx" block. ===== */
var IG = D.iqx || null;
var IGX = {loop:0, pstep:-1, ask:{}, line:null, meet:{}, kg:null, review:false};
var NEWA = ' data-ignew="1"';
function igSvg(p, w){ return '<svg width="'+(w||16)+'" height="'+(w||16)+'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+p+'</svg>'; }
var IGI = {
  plug: igSvg('<path d="M7 3.5h3v2.2a1.6 1.6 0 103.2 0V3.5h3v4h-2.2a1.6 1.6 0 100 3.2h2.2v5.8H3.7v-5.8h2.2a1.6 1.6 0 100-3.2H3.7v-4z"/>'),
  loop: igSvg('<path d="M15.5 7.5A6 6 0 004.6 6.2M4.5 12.5a6 6 0 0010.9 1.3"/><path d="M15.8 3.8v3.9h-3.9M4.2 16.2v-3.9h3.9"/>'),
  bolt: igSvg('<path d="M11 2L4.5 11h5l-1 7 6.5-9h-5z"/>'),
  ask: igSvg('<path d="M4 4.5h12v8.5H9l-4 3v-3H4z"/><path d="M8.4 7.4a1.7 1.7 0 113 1.1c-.6.4-1.4.8-1.4 1.6"/><circle cx="10" cy="11.9" r=".4" fill="currentColor"/>'),
  receipt: igSvg('<path d="M5 2.5h10v15l-2-1.3-1.6 1.3-1.4-1.3-1.4 1.3L7 16.2 5 17.5z"/><path d="M7.5 6.5h5M7.5 9.5h5M7.5 12.5h3"/>'),
  meet: igSvg('<rect x="2.5" y="5" width="10.5" height="10" rx="2"/><path d="M13 8.5l4.5-2.5v8L13 11.5"/>'),
  phone: igSvg('<path d="M5 3h3l1.4 3.6-1.9 1.2a9 9 0 004.7 4.7l1.2-1.9L17 12v3a2 2 0 01-2.2 2A14 14 0 013 5.2 2 2 0 015 3z"/>'),
  globe: igSvg('<circle cx="10" cy="10" r="7.5"/><path d="M2.5 10h15M10 2.5c2.3 2.3 2.3 12.7 0 15M10 2.5c-2.3 2.3-2.3 12.7 0 15"/>'),
  mcp: igSvg('<path d="M4 9l5-5a2.4 2.4 0 013.4 3.4L8 12"/><path d="M8.5 7.5l4.3-4.3a2.4 2.4 0 013.4 3.4l-6 6a2.4 2.4 0 01-3.4 0"/><path d="M12 9.5l-5.5 5.5"/>'),
  studio: igSvg('<rect x="3" y="3" width="14" height="14" rx="3"/><path d="M7 10h6M10 7v6"/>'),
  chat: igSvg('<path d="M4 4.5h12v8.5H9l-4 3v-3H4z"/>'),
  check: igSvg('<path d="M4.5 10.5l3.5 3.5 7.5-8"/>'),
  block: igSvg('<circle cx="10" cy="10" r="7"/><path d="M5.2 14.8l9.6-9.6"/>'),
  spark: igSvg('<path d="M10 2.5l1.7 4.6 4.8 1.4-4.8 1.6L10 15l-1.7-4.9L3.5 8.5l4.8-1.4z"/>'),
  gh: '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 .5a7.5 7.5 0 00-2.4 14.6c.4.1.5-.2.5-.4v-1.4c-2.1.5-2.5-1-2.5-1-.3-.9-.8-1.1-.8-1.1-.7-.5 0-.5 0-.5.8.1 1.2.8 1.2.8.7 1.2 1.8.8 2.2.6.1-.5.3-.8.5-1-1.7-.2-3.4-.8-3.4-3.7 0-.8.3-1.5.8-2-.1-.2-.3-1 .1-2 0 0 .6-.2 2.1.8a7.2 7.2 0 013.8 0c1.4-1 2.1-.8 2.1-.8.4 1 .2 1.8.1 2 .5.5.8 1.2.8 2 0 2.9-1.8 3.5-3.4 3.7.3.2.5.7.5 1.4v2.1c0 .2.1.5.5.4A7.5 7.5 0 008 .5z"/></svg>',
  word: '<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2h10l5 5v15H6z" fill="#2B579A"/><path d="M16 2v5h5" fill="#5B85C9"/><rect x="2" y="8" width="11" height="10" rx="1.5" fill="#185ABD"/><path d="M4.3 10.5l1.3 5 1.3-3.6 1.3 3.6 1.3-5" stroke="#fff" stroke-width="1.1" fill="none" stroke-linejoin="round"/></svg>'
};
function igIcon(k){ if (typeof LOGO!=='undefined' && LOGO[k]) return LOGO[k]; return {copilot:XI.copilot, teams:TEAMS_ICON, foundry:FQ_HEX, voice:IGI.phone, github:IGI.gh, mcp:IGI.mcp, studio:IGI.studio, assistants:IGI.chat, web:IGI.globe}[k] || IGI.plug; }
function igBind(root){ $$('[data-ig]', root||document).forEach(function(b){ if (b._ig) return; b._ig = 1; b.onclick = function(e){ if (e) e.stopPropagation(); igGo(b.getAttribute('data-ig')); }; }); }
function igFirst(){ return xFirst((D.meta.persona||{}).name || 'you'); }
function igModal(id, label){ if (!$('#'+id)) document.body.insertAdjacentHTML('beforeend', '<section class="modal ig-modal" id="'+id+'" role="dialog" aria-label="'+esc(label)+'"><div class="mh" id="'+id+'h"></div><div class="mb" id="'+id+'b"></div></section>'); }
function igTurnIdx(){ var T = (D.m365||{}).turns||[]; for (var k=0;k<T.length;k++) if (T[k].cowork) return k; return -1; }
function igMeetIdx(){ var T = (XP.teams||{}).threads||[]; for (var k=0;k<T.length;k++) if (T[k].meeting) return k; return -1; }
function igGo(k){
  if (k==='plugin') return openPlugin();
  if (k==='opt'){ IGX.pt = null; hideAll(); return openOpt(); }
  if (k.indexOf('opt:')===0){ IGX.pt = k.slice(4); hideAll(); return openOpt(); }
  if (k==='arch:improve' || k==='arch:fabric' || k==='arch:workflow'){ hideAll(); return openArch(k.slice(5)); }
  if (k==='arch:estate'){ S.fbView = 'estate'; hideAll(); return openArch('fabric'); }
  if (k==='arch:estate-before'){ S.fbView = 'before'; hideAll(); return openArch('fabric'); }
  if (k==='arch:meaning'){ S.fbView = 'meaning'; hideAll(); return openArch('fabric'); }
  if (k==='arch:before'){ S.wfMode = 'before'; hideAll(); return openArch('workflow'); }
  if (k==='arch:platform'){ hideAll(); return openArch('platform'); }
  if (k==='arch:harness'){ hideAll(); return openArch('harness'); }
  if (k==='arch:foundry'){ S.fqView = 'answer'; hideAll(); return openArch('foundry'); }
  if (k==='arch:rubric'){ hideAll(); openArch('improve'); var cr = $('#archb .ci-rub'); if (cr) setTimeout(function(){ cr.scrollIntoView({block:'start'}); }, 80); return; }
  if (k==='arch:web'){ S.wqView = 'answer'; hideAll(); return openArch('web'); }
  if (k.indexOf('arch:web:')===0){ S.wqView = k.slice(9); hideAll(); return openArch('web'); }
  if (k==='arch:graph'){ hideAll(); openArch('foundry'); S.fqView = 'graph'; S.archStep = -1; renderFoundry(); $('#archplay').style.display = 'flex'; return playCaption(); }
  if (k==='m365'){ hideAll(); return openM365(); }
  if (k==='m365:cowork') return igJumpCopilot(igTurnIdx());
  if (k==='teams'){ hideAll(); return xpHas('teams') ? xpOpen('teams') : null; }
  if (k==='teams:meet'){ hideAll(); if (!xpHas('teams')) return; xpOpen('teams'); var m = igMeetIdx(); if (m>0 && S.xs.th<m && !S.xs.busy){ S.xs.th = m; tComposer(); } return; }
  if (k==='voice'){ hideAll(); return xpHas('voice') ? xpOpen('voice') : null; }
  if (k==='website'){ hideAll(); return xpHas('website') ? xpOpen('website') : null; }
  if (k==='sources'){ hideAll(); return openKnowledge(); }
  if (k==='console' || k==='console:done'){ hideAll(); if (typeof xpClose==='function' && $('#xp') && $('#xp').classList.contains('on')) xpClose(true); openWorkspace(SC.recordId); if (k==='console:done'){ fastForward('done'); renderStepper(); renderStream(); var s = $('#stream'); if (s) setTimeout(function(){ var r = $('#stream .ig-rc'); if (r) r.scrollIntoView({block:'center'}); }, 150); } return; }
}
async function igJumpCopilot(n){
  if (n<0) return; hideAll(); S.skip = true; openM365();
  for (var k=0; k<400; k++){ await new Promise(function(r){ setTimeout(r, 40); }); var st = S.m365; if (!st) break; if (!st.busy && st.turn>=n) break; if (!st.busy && st.phase==='conv' && st.turn<n) playTurn(st.turn); }
  S.skip = false; if (S.m365) renderSugg();
}

/* ---------- Microsoft IQ tab: business plugin lane, connectors, continuous improvement ---------- */
function renderPlatform(){
  if (S.archTab==='improve' && IG && IG.loop) return igImproveRender();
  if (S.archTab==='web' && typeof igWebOn==='function' && igWebOn()) return igWebRender();
  renderPlatformX(); if (!IG) return; var root = $('#archb'); if (!root) return;
  var P = IG.plugin, people = root.querySelector('.lane.people');
  if (P && people) people.insertAdjacentHTML('afterend', igPlugLane());
  var iqs = root.querySelector('.iqs'), C = IG.connectors;
  if (iqs && C){ iqs.insertAdjacentHTML('beforeend', '<div class="iqt ig-conn" data-arch="iq:conn"'+NEWA+'><b>'+esc(C.title)+'</b><div class="tg">'+esc(C.tag||'')+'</div>'+esc(C.list||'')+'</div>'); iqs.style.gridTemplateColumns = 'repeat('+iqs.children.length+',minmax(0,1fr))'; }
  var fnd = root.querySelector('[data-arch="foundation"]'), L = IG.loop;
  if (fnd && L) fnd.insertAdjacentHTML('beforebegin', '<div class="lane ig-llane" data-arch="loop"><h5>'+IGI.loop+' '+esc(L.laneTitle||'Continuous improvement · agents get better the longer they run')+'</h5><div class="ig-lchips">'+L.stages.map(function(s, n){ return (n?'<span class="ig-la">→</span>':'')+'<span class="ig-lc"><b>'+esc(s.title)+'</b>'+esc(s.tag||'')+'</span>'; }).join('')+'<button class="btn sm" data-ig="arch:improve">How it works</button><button class="btn sm" data-ig="opt">Open in Foundry</button></div></div>');
  var pt = root.querySelector('.platform .pt'); if (pt && IG.platformLine) pt.insertAdjacentHTML('beforeend', '<span class="ig-ptl">'+esc(IG.platformLine)+'</span>');
  if (IG.trustAdd && !root.querySelector('.trust')){ var fz = root.querySelector('[data-arch="foundation"] .fnd'); if (fz) fz.insertAdjacentHTML('beforeend', IG.trustAdd.map(function(x){ return '<span class="ig-fn"'+NEWA+'>'+esc(x)+'</span>'; }).join('')); }
  igBind(root);
}

/* ---------- Business plugin ---------- */
function openPlugin(){
  var P = IG && IG.plugin; if (!P) return; igModal('plug', orgIQ()+' business plugin'); IGX.pstep = -1;
  $('#plugh').innerHTML = '<span class="pg-ic">'+IGI.plug+'</span><h2>'+esc(orgIQ())+' · business plugin · '+esc(P.name)+'</h2><span class="sub">'+esc(P.kind||'Packaged know-how for one business process')+'</span><button class="x" data-close="plug" aria-label="Close">×</button>';
  var meta = [['Owner', P.owner], ['Curated by', P.curator], ['Version', P.version], ['Who can use it', P.access]].filter(function(x){ return x[1]; });
  var h = '<div class="pg"><div class="pg-l">';
  h += '<div class="pg-card"><div class="pg-ct"><span class="pg-big">'+IGI.plug+'</span><div><b>'+esc(P.name)+'</b><span>'+esc(P.summary||'')+'</span></div></div><div class="pg-meta">'+meta.map(function(x){ return '<div><span>'+esc(x[0])+'</span><b>'+esc(x[1])+'</b></div>'; }).join('')+'</div>'+(P.files && typeof igPlugFilesBar==='function' ? igPlugFilesBar(P) : '')+'</div>';
  h += '<div class="pg-sec" data-pg="guidance"><h4>Scenario guidance <em>agents load only the level they need</em></h4><div class="pg-guide">'+(P.guidance||[]).map(function(g, n){ return (n?'<span class="pg-gs">›</span>':'')+'<div class="pg-g"><span>'+esc(g.level)+'</span><b>'+esc(g.text)+'</b>'+(g.note?'<em>'+esc(g.note)+'</em>':'')+'</div>'; }).join('')+'</div></div>';
  if (P.files && typeof igPlugBody==='function') h += igPlugBody(P); else {
  h += '<div class="pg-two"><div class="pg-sec" data-pg="skills"><h4>Skills</h4><ul class="pg-list">'+(P.skills||[]).map(function(s){ return '<li><span class="pg-si">'+IGI.spark+'</span><div><b>'+esc(s.name)+'</b><span>'+esc(s.desc||'')+'</span></div></li>'; }).join('')+'</ul></div>';
  h += '<div class="pg-sec" data-pg="tools"><h4>Tools</h4><ul class="pg-list">'+(P.tools||[]).map(function(t){ return '<li><span class="pg-dot" style="background:'+(t.iq?IQC[t.iq]:'#8a8886')+'"></span><div><b>'+esc(t.name)+'</b><span>'+esc(t.desc||(t.iq?IQN[t.iq]:''))+'</span></div>'+(t.approval?'<span class="appr">Approval</span>':'')+'</li>'; }).join('')+'</ul></div></div>';
  h += '<div class="pg-two"><div class="pg-sec" data-pg="sources"><h4>Trusted sources</h4><ul class="pg-list">'+(P.sources||[]).map(function(s){ return '<li><span class="pg-dot" style="background:'+IQC[s.iq||'foundry']+'"></span><div><b>'+esc(s.title)+'</b><span>'+esc(s.desc||IQN[s.iq||'foundry'])+'</span></div></li>'; }).join('')+'</ul></div>';
  h += '<div class="pg-sec" data-pg="approvals"><h4>Approvals and guardrails</h4><div class="pg-chips">'+(P.approvals||[]).map(function(a){ return '<span>'+esc(a)+'</span>'; }).join('')+'</div>'+(P.guardrails?'<ul class="pg-gr">'+P.guardrails.map(function(g){ return '<li>'+esc(g)+'</li>'; }).join('')+'</ul>':'')+'</div></div>';
  }
  h += '</div><div class="pg-r"><h4>One plugin, used everywhere</h4><p class="pg-oiq">Part of <b>'+esc(orgIQ())+'</b>: '+esc((IG.orgIQ||{}).tagline||'the business plugins that capture how your teams work')+'</p><div class="pg-hub"><div class="pg-core"><span>'+IGI.plug+'</span><div><b>'+esc(P.name)+'</b><em>one governed source of know-how</em></div></div><div class="pg-users">'+(P.usedBy||[]).map(function(u, n){ return '<div class="pg-u" data-pu="'+n+'"><span class="pg-ui">'+igIcon(u.k)+'</span><div><b>'+esc(u.label)+'</b><span>'+esc(u.who||'')+'</span></div></div>'; }).join('')+'</div></div><div class="pg-cap" id="pgcap"></div><div class="pg-bt"><button class="btn sm" id="pgBack" disabled>Back</button><button class="btn sm primary" id="pgPlay">Play: one plugin, many agents</button></div>'+(P.governed?'<div class="pg-gov">'+esc(P.governed)+'</div>':'')+'</div></div>';
  h += '<p class="concept pg-foot">'+esc(P.note||'Conceptual view of a simulated experience. A business plugin packages the guidance, skills, tools, sources and approvals for one process, so every agent starts from the same playbook.')+'</p>';
  $('#plugb').innerHTML = h; igPlugCap();
  $('#pgPlay').onclick = function(){ igPlugMove(1); }; $('#pgBack').onclick = function(){ igPlugMove(-1); };
  showModal('plug'); if (typeof igPlugBind==='function') igPlugBind();
}
function igPlugMove(d){ var n = (IG.plugin.usedBy||[]).length; var i = IGX.pstep + d; if (i>=n) i = -1; if (i<-1) i = -1; if (d<0 && i<0) i = 0; IGX.pstep = i; igPlugCap(); }
function igPlugCap(){
  var U = IG.plugin.usedBy||[], i = IGX.pstep, cap = $('#pgcap'), u = U[i];
  $$('#plugb .pg-u').forEach(function(el){ var k = +el.getAttribute('data-pu'); el.classList.toggle('lit', k===i); el.classList.toggle('dim', i>=0 && k!==i); });
  $$('#plugb .pg-sec').forEach(function(el){ el.classList.toggle('lit', !!(u && (u.uses||[]).indexOf(el.getAttribute('data-pg'))>=0)); });
  if (cap) cap.innerHTML = i<0 ? '<b>One plugin, many agents.</b> '+esc(IG.plugin.playIntro||'Step through where the same plugin is used. Each place inherits the same guidance, skills, sources and approvals.') : '<b>'+(i+1)+' of '+U.length+' · '+esc(u.label)+'</b> '+esc(u.detail||'');
  var b = $('#pgPlay'); if (b) b.textContent = i<0 ? 'Play: one plugin, many agents' : (i>=U.length-1 ? 'Finish' : 'Next'); var bk = $('#pgBack'); if (bk) bk.disabled = i<=0;
}

/* ---------- Foundry IQ: knowledge graph view ---------- */
function fqDraw(){ if (S.fqView==='graph') return; return fqDrawX(); }
function fqLight(){ if (S.fqView==='graph') return igKgLight(); return fqLightX(); }
function igFqBind(){ $$('#fq [data-fv]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-fv')===S.fqView); b.onclick = function(){ S.fqView = b.getAttribute('data-fv'); S.archStep = -1; renderFoundry(); playCaption(); }; }); }
function renderFoundry(){
  var K = IG && IG.kgraph;
  if (!K || S.fqView!=='graph'){ renderFoundryX(); if (K){ var sw = $('#fq .fq-sw'); if (sw && !sw.querySelector('[data-fv="graph"]')) sw.insertAdjacentHTML('beforeend', '<button data-fv="graph"'+NEWA+'>Knowledge graph</button>'); igFqBind(); } if (typeof igFq7==='function') igFq7(); return; }
  var who = K.askedBy || fqAsk().name;
  var h = '<div class="fq ig-kg" id="fq"><div class="fq-h"><h3>Foundry IQ: <span>knowledge your agents can trust.</span></h3><div class="fq-sw"><button data-fv="answer">How it answers</button><button data-fv="compare">Versus traditional RAG</button><button data-fv="graph"'+NEWA+'>Knowledge graph</button></div><p><b>'+esc(K.headline||'Facts connected across your documents.')+'</b> '+esc(K.intro||'')+'</p></div>';
  h += '<div class="fq-q">'+FQ_CHAT+'<div><b>\u201c'+esc(K.question)+'\u201d</b><span>Asked by '+esc(who)+'</span></div></div>';
  h += '<div class="kg"><div class="kg-g" id="kgg">'+igKgSvg(K)+'<div class="kg-leg">'+(K.types||[]).map(function(t){ return '<span><i style="background:'+t.c+'"></i>'+esc(t.l)+'</span>'; }).join('')+'<span class="kg-legn"><i class="neg"></i>does not apply</span></div>'+igKgFacts(K)+'</div><div class="kg-side">';
  h += '<div class="kg-box" data-ks="plan"><div class="kg-bt">How it searched</div><div class="kg-plan">'+(K.plan||[]).map(function(p, n){ return '<div><span class="fq-n">'+(n+1)+'</span><span>'+esc(p)+'</span></div>'; }).join('')+'</div></div>';
  h += '<div class="kg-box kg-ans" data-ks="answer"><div class="kg-bt">Answer from the graph</div><div class="kg-at">'+fqText(K.answer, K.cites)+'</div><ol class="fq-cites">'+(K.cites||[]).map(function(c, i){ return '<li><span class="fqn">'+(i+1)+'</span>'+esc(c)+'</li>'; }).join('')+'</ol></div>';
  h += '<div class="kg-two"><div class="kg-box" data-ks="topics"><div class="kg-bt">Topics across the collection</div><div class="kg-tp">'+(K.topics||[]).map(function(t){ return '<span>'+esc(t)+'</span>'; }).join('')+'</div></div><div class="kg-box kg-perm" data-ks="perm"><div class="kg-bt">'+FQ_LOCK+' Answered as '+esc(xFirst(who))+'</div><p>'+esc(K.perm||'')+'</p></div></div>';
  h += '</div></div><p class="concept" style="margin:8px 0 0">Conceptual view of a simulated experience: entities, facts and documents are illustrative.</p></div>';
  $('#archb').innerHTML = h; igFqBind(); if (typeof igFq7==='function') igFq7(); igKgLight();
}
function igKgSvg(K){
  var W = K.w||640, H = K.h||372, bw = K.bw||150, bh = 40, N = {}; (K.nodes||[]).forEach(function(n){ N[n.id] = {x: n.x/100*W, y: n.y/100*H, n:n}; });
  var tc = {}; (K.types||[]).forEach(function(t){ tc[t.k] = t.c; });
  var g = '<svg viewBox="0 0 '+W+' '+H+'" class="kg-svg" role="img" aria-label="Knowledge graph of the facts behind the answer">';
  g += '<defs><marker id="kgar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#8a8886"/></marker></defs>';
  (K.edges||[]).forEach(function(e, k){ var a = N[e.from], b = N[e.to]; if (!a || !b) return;
    var dx = b.x - a.x, dy = b.y - a.y, len = Math.sqrt(dx*dx+dy*dy)||1, ux = dx/len, uy = dy/len;
    var ta = Math.min((bw/2+4)/Math.max(.01, Math.abs(ux)), (bh/2+4)/Math.max(.01, Math.abs(uy))), tb = ta + 4;
    var x1 = a.x + ux*ta, y1 = a.y + uy*ta, x2 = b.x - ux*tb, y2 = b.y - uy*tb, mx = (x1+x2)/2, my = (y1+y2)/2, lw = String(e.label).length*6.1 + 30;
    g += '<g class="kg-e'+(e.neg?' neg':'')+'" data-ke="'+k+'"><line x1="'+x1.toFixed(1)+'" y1="'+y1.toFixed(1)+'" x2="'+x2.toFixed(1)+'" y2="'+y2.toFixed(1)+'" marker-end="url(#kgar)"/><rect x="'+(mx-lw/2).toFixed(1)+'" y="'+(my-10).toFixed(1)+'" width="'+lw.toFixed(1)+'" height="20" rx="10"/><text x="'+(mx-9).toFixed(1)+'" y="'+(my+4).toFixed(1)+'" text-anchor="middle">'+esc(e.label)+'</text><circle cx="'+(mx+lw/2-11).toFixed(1)+'" cy="'+my.toFixed(1)+'" r="7.5"/><text class="kg-cn" x="'+(mx+lw/2-11).toFixed(1)+'" y="'+(my+3.6).toFixed(1)+'" text-anchor="middle">'+esc(e.cite)+'</text></g>'; });
  (K.nodes||[]).forEach(function(n){ var p = N[n.id], c = tc[n.type]||'#605e5c', L = String(n.label).split('|');
    g += '<g class="kg-n" data-kn="'+esc(n.id)+'"><rect x="'+(p.x-bw/2).toFixed(1)+'" y="'+(p.y-bh/2).toFixed(1)+'" width="'+bw+'" height="'+bh+'" rx="9" style="stroke:'+c+'"/><rect x="'+(p.x-bw/2).toFixed(1)+'" y="'+(p.y-bh/2).toFixed(1)+'" width="6" height="'+bh+'" rx="3" style="fill:'+c+'"/>'+L.map(function(t, j){ return '<text x="'+(p.x+3).toFixed(1)+'" y="'+(p.y + (L.length===1 ? 4.5 : (j===0 ? -2.5 : 12))).toFixed(1)+'" text-anchor="middle" class="'+(j?'kg-n2':'kg-n1')+'">'+esc(t)+'</text>'; }).join('')+'</g>'; });
  return g + '</svg>';
}
function igKgFacts(K){ var N = {}; (K.nodes||[]).forEach(function(n){ N[n.id] = String(n.label).split('|')[0]; });
  return '<div class="kg-facts" data-ks="facts"><div class="kg-bt">Facts in the graph · each one keeps its source</div>'+(K.edges||[]).map(function(e, k){ return '<div class="kg-f'+(e.neg?' neg':'')+'" data-kf="'+k+'"><span class="fqn">'+esc(e.cite)+'</span><span><b>'+esc(N[e.from]||e.from)+'</b> '+esc(e.label)+' <b>'+esc(N[e.to]||e.to)+'</b></span><em>'+esc((K.cites||[])[e.cite-1]||'')+'</em></div>'; }).join('')+'</div>'; }
function igKgLight(){
  var K = IG && IG.kgraph; if (!K || S.fqView!=='graph') return; var st = K.steps||[], i = S.archStep, s = i>=0 ? st[i] : null;
  $$('#kgg [data-kn]').forEach(function(el){ var on = !s || !s.nodes || s.nodes.indexOf(el.getAttribute('data-kn'))>=0; el.classList.toggle('dim', !on); el.classList.toggle('lit', !!(s && s.nodes && on)); });
  $$('#kgg [data-ke]').forEach(function(el){ var k = +el.getAttribute('data-ke'), on = !s || !s.edges || s.edges.indexOf(k)>=0; el.classList.toggle('dim', !on); el.classList.toggle('lit', !!(s && s.edges && on)); });
  $$('#fq [data-ks]').forEach(function(el){ var on = !s || !s.side || s.side.indexOf(el.getAttribute('data-ks'))>=0; el.classList.toggle('dim', !on); el.classList.toggle('lit', !!(s && s.side && on)); });
  $$('#fq [data-kf]').forEach(function(el){ var k = +el.getAttribute('data-kf'), on = !s || !s.edges || s.edges.indexOf(k)>=0; el.classList.toggle('dim', !on); });
}
/* ---------- Harness and models: the Copilot harness and where agents run ---------- */
function drawHarness(){
  drawHarnessX(); if (!IG || !IG.harness) return; var a = agent(S.hSel), card = $('#hcard'); if (!a || !card) return; var Hh = IG.harness, rows = card.querySelectorAll('.hrow');
  var where = a.runtime==='hosted' ? (Hh.where||[]).map(function(w){ var on = w.k===(a.where||Hh.whereDefault||'managed'); return '<span class="hchip ig-wr'+(on?' on':'')+'" title="'+esc(w.desc||'')+'">'+esc(w.l)+(on?' ✓':'')+'</span>'; }).join('')+'<div class="hnote">'+esc(Hh.whereNote||'')+'</div>'
    : '<div class="hnote">'+esc(a.runtime==='prompt' ? (Hh.promptWhere||'Microsoft Foundry runs prompt agents for you. There is nothing to host.') : (Hh.studioWhere||'Copilot Studio runs it for the business team that builds and owns it. There is nothing to host.'))+'</div>';
  if (rows[0]) rows[0].insertAdjacentHTML('afterend', '<div class="hrow"'+NEWA+'><div class="hl">Where it runs</div><div class="hv">'+where+'</div></div>');
  var acc = (typeof igAccessRow==='function') ? igAccessRow(a) : ''; if (acc && rows[rows.length-1]) rows[rows.length-1].insertAdjacentHTML('afterend', acc);
  if (a.runtime==='prompt' && Hh.copilotHarness && rows[1]){ var hv = rows[1].querySelector('.hv'); if (hv) hv.innerHTML = '<span class="hchip on">Standard prompt agent ✓</span><span class="hchip ig-ch"'+NEWA+'>Microsoft Copilot harness · managed by Foundry</span><div class="hnote">'+esc(Hh.copilotHarness)+'</div>'; }
  if (typeof igHarnessDetails==='function') igHarnessDetails(a, card);
}

/* ---------- Microsoft Copilot: Home, Auto, Cowork and Office output ---------- */
function helloView(){
  helloViewX(); if (!IG) return; var c = $('#cbody .crow .tg');
  if (c && !$('#cbody .ig-auto')) c.insertAdjacentHTML('afterend', '<span class="ig-auto" title="Auto picks the model and the effort for each request"'+NEWA+'>'+IGI.spark+'Auto</span>');
  var h = $('#cbody .chello h2'); if (h && IG.home) h.insertAdjacentHTML('beforebegin', '<div class="ig-home"'+NEWA+'>'+esc(IG.home)+'</div>');
}
function renderSugg(){
  renderSuggX(); if (!IG || !S.m365) return; var bx = $('#cfoot .cbox'); if (!bx || bx.querySelector('.ig-mode')) return;
  var cw = !!S.m365.cw, sv = bx.querySelector('svg');
  var chip = '<span class="ig-mode'+(cw?' cw':'')+'">'+(cw?'Cowork':'Chat')+'</span><span class="ig-auto sm">'+IGI.spark+'Auto</span>';
  if (sv) sv.insertAdjacentHTML('afterend', chip); else bx.insertAdjacentHTML('afterbegin', chip);
}
async function igCowork(t, i){
  var C = t.cowork||{}, am = $('#am'+i), um = $('#um'+i); if (!um) return; if (am) am.style.display = 'none';
  um.insertAdjacentHTML('afterend', '<div class="ig-cw" id="igcw'+i+'"'+NEWA+'><div class="ig-cwh"><span class="ig-auto">'+IGI.spark+'Auto</span><b>'+esc(C.title||'This looks like a job for Cowork')+'</b></div><p>'+esc(C.reason||'')+'</p><div class="ig-cwb" id="igcwb'+i+'"><button class="btn primary sm" data-cw="go">Continue in Cowork</button><button class="btn sm" data-cw="stay">Stay in Chat</button><span class="ig-cwt" id="igcwt'+i+'"></span></div></div>');
  scrollC();
  var choice = await new Promise(function(res){ var done = false, card = $('#igcw'+i), n = S.skip ? 0 : 3;
    $$('[data-cw]', card).forEach(function(b){ b.onclick = function(){ if (!done){ done = true; res(b.getAttribute('data-cw')); } }; });
    (function tick(){ if (done) return; var el = $('#igcwt'+i); if (el) el.textContent = n>0 ? 'Continuing in Cowork in '+n+'s' : ''; if (n<=0){ done = true; res('go'); return; } n--; setTimeout(tick, 1000); })(); });
  if (!S.m365) return; var cw = choice==='go'; S.m365.cw = cw;
  var bx = $('#igcwb'+i); if (bx) bx.innerHTML = cw ? '<span class="st good">✓ Continued in Cowork</span><span class="ig-carry"><b>Came with it:</b>'+(C.carried||[]).map(function(x){ return '<i>'+esc(x)+'</i>'; }).join('')+'</span>' : '<span class="st">Stayed in Chat</span><span class="ig-carry">Copilot does the same work here, one step at a time.</span>';
  if (cw){ var cp = $('#cop'); if (cp) cp.classList.add('igcw'); var dd = $('#m365 .ctop .dd'); if (dd && !$('#m365 .ig-cwtag')) dd.insertAdjacentHTML('afterend', '<span class="ig-cwtag">'+IGI.spark+'Cowork</span>'); }
  if (am) am.style.display = ''; scrollC(); await mwait(500);
}
var IGCW_AV = '<span class="mav ig-cwav" title="Copilot Cowork">'+IGI.spark+'</span>';
function thinkHead(t, i, done){ var h = igThinkHeadV(t, i, done); return (done && IG && typeof igThinkHead7==='function') ? igThinkHead7(t, i, h) : h; }
function igThinkHeadV(t, i, done){
  if (!t || t.kind!=='cowork') return thinkHeadX(t, i, done);
  if (!done) return '<div class="mth"><span class="spin"></span><span class="mtl">'+(S.m365 && S.m365.cw ? 'Working in Cowork' : 'Thinking')+'</span><span class="mclk" id="mclk'+i+'"></span><span class="sp"></span><span class="mavs" id="mavs'+i+'">'+IGCW_AV+'</span></div>';
  return '<button class="mth" data-mt="'+i+'" aria-expanded="false"><span class="mtl">'+esc(reasonLabel(t))+'</span><span class="mchev">›</span><span class="sp"></span><span class="msum">'+IGCW_AV+' '+esc(t.cowork.summary||'Cowork · Work IQ · Word')+'</span></button>';
}
function thinkBody(t, i){
  if (!t || t.kind!=='cowork') return thinkBodyX(t, i);
  var top = '<div class="mta">'+IGCW_AV+'<div><b>Copilot Cowork</b><span>'+esc(t.cowork.who||('Works across your apps with '+igFirst()+'\u2019s permissions. The context from this chat came with it.'))+'</span></div></div>';
  return '<div class="mtb">'+top+(t.thought ? '<div class="mtp">'+THINK_ICO+'<div><b>Plan</b><span id="mtp'+i+'"></span></div></div>' : '')+'<ol class="mts" id="mts'+i+'"></ol></div>';
}
function igCwChip(s){
  if (s.kind==='work') return '<span class="mtool" style="--c:'+IQC.work+'"><i></i>Work IQ · '+esc(s.tool||'your mail, chats and meetings')+'</span>';
  if (s.kind==='carry') return '<span class="mtbx ig-cc">'+IGI.loop+'From this chat</span><span class="marr">›</span><span class="mtool" style="--c:'+IQC[s.iq||'fabric']+'"><i></i>'+esc(s.tool||'earlier answers')+'</span>';
  if (s.kind==='word') return '<span class="mtbx ig-wd">'+IGI.word+'Word in Copilot</span><span class="marr">›</span><span class="mtool" style="--c:#185ABD"><i></i>'+esc(s.tool||'New document')+'</span>';
  return '<span class="mtbx">'+TEAMS_ICON+'Teams</span><span class="marr">›</span><span class="mtool" style="--c:#5B5FC7"><i></i>'+esc(s.tool||'Draft post')+'</span>';
}
function mStepHTML(s, i, k, t){
  if (!t || t.kind!=='cowork') return mStepHTMLX(s, i, k, t);
  var bar = (+s.secs||0)>=45 ? '<div class="mprog"><i></i></div>' : '';
  return '<li class="mstep" data-k="'+k+'"><div class="ms1">'+IGCW_AV+'<span class="mtx"><span class="mdo">'+esc(s.text)+'</span></span><span class="mst"><span class="spin"></span></span></div><div class="ms2">'+igCwChip(s)+'</div>'+bar+(s.result ? '<div class="ms3">'+esc(s.result)+' '+(s.cites||[]).map(function(c){ return cmBtn(i, c, t); }).join('')+'</div>' : '')+'</li>';
}
function mCompHTML(t){
  if (!t || t.kind!=='cowork') return mCompHTMLX(t);
  return '<li class="mstep mcomp" data-k="c"><div class="ms1">'+IGCW_AV+'<span class="mtx"><span class="mcx">'+esc(t.compose||'Wrote the brief and drafted the post. Nothing is shared until you select Post.')+'</span></span><span class="mst"><span class="spin"></span></span></div></li>';
}
function igDocHTML(Dc, i){
  var lab = Dc.label || (S.m365 && S.m365.label) || '';
  return '<div class="ig-doc" id="igdoc'+i+'"'+NEWA+'><div class="ig-dh"><span class="ig-di">'+IGI.word+'</span><div class="ig-dm"><b>'+esc(Dc.title)+'</b><span>'+esc(Dc.where||'Created in Word in Copilot · saved to your OneDrive')+'</span></div><span class="ig-dpg" aria-hidden="true"><i></i><i></i><i></i><i></i></span></div>'+
    (lab ? '<div class="ig-dl">'+lblChip(lab)+'<span>'+esc(Dc.labelNote||'Inherited from the most restrictive content it used. Permissions and compliance controls come with the file.')+'</span></div>' : '')+
    '<div class="ig-dout" id="igdo'+i+'" hidden>'+(Dc.outline||[]).map(function(o){ return '<div class="ig-do"><b>'+esc(o.h)+'</b>'+(o.p?'<p>'+esc(o.p)+'</p>':'')+'</div>'; }).join('')+'</div>'+
    '<div class="ig-db"><button class="btn sm primary" data-igdoc="'+i+'">Open in Word</button><button class="btn sm" data-igshare="'+i+'">Share</button><span class="acn">'+esc(Dc.note||'Simulated: nothing was saved or shared.')+'</span></div></div>';
}
function answerHTML(t, i){
  if (!t || t.kind!=='cowork') return answerHTMLX(t, i);
  var cs = (t.cites||[]).map(cit).filter(Boolean);
  var h = '<p>'+mdCite(t.lead, t, i)+'</p>';
  if (t.doc) h += igDocHTML(t.doc, i);
  if (t.bullets && t.bullets.length) h += '<ul>'+t.bullets.map(function(b){ return '<li>'+mdCite(b, t, i)+'</li>'; }).join('')+'</ul>';
  if (t.card) h += cardHTML(t.card, t, i);
  if (t.close) h += '<p>'+mdCite(t.close, t, i)+'</p>';
  h += '<div class="slin">'+esc(t.sourceLine||'Source: Copilot Cowork • Microsoft Copilot')+'</div><div class="acts2">'+ICO.acts+'</div>';
  h += '<button class="srcbtn" data-srcbtn="'+i+'" aria-expanded="false"><span class="sstack">'+uniq(cs.map(function(c){ return c.iq; })).map(function(k){ return '<span class="sic2" style="background:'+IQC[k]+'">'+IQG[k]+'</span>'; }).join('')+'</span>Sources · '+cs.length+'</button>';
  return h;
}

/* ---------- Teams: a live meeting the agent follows ---------- */
function teamsRender(){ IGX.meet = {}; return teamsRenderX(); }
function tComposer(){ tComposerX(); var T = XP.teams||{}, i = S.xs.th, th = (T.threads||[])[i]; if (IG && th && th.meeting && !IGX.meet[i]) igMeetCard(th, i); }
function igMeetCard(th, i){
  var M = th.meeting, P = $('#tposts'); if (!P) return; IGX.meet[i] = {on:1};
  P.insertAdjacentHTML('beforeend', '<article class="tpost ig-meet" id="igm'+i+'"'+NEWA+'><div class="ig-mh"><span class="ig-mic">'+IGI.meet+'</span><div><b>'+esc(M.title)+'</b><span>Meeting in progress · started '+esc(M.started||'')+' · <span id="igmc'+i+'">'+esc(M.elapsed||'00:00')+'</span> elapsed</span></div><span class="ig-live"><i></i>Live</span></div><div class="ig-mav">'+(M.attendees||[]).map(function(n){ return tAv(n.name, n.color); }).join('')+'<span class="ig-mn">'+esc(M.attendeesNote||'')+'</span></div><div class="ig-mtr"><div class="ig-mtl">'+xpIq('work')+'<span>'+esc(M.transcriptNote||'Live transcript · real-time meeting context for the agents in this team')+'</span></div><div class="ig-mls" id="igmt'+i+'"></div></div></article>');
  P.scrollTop = P.scrollHeight; IGX.meet[i].cap = igClk(M.postAt||M.elapsed) - 5; igMeetStream(th, i); igMeetClock(i, M.elapsed||'00:00');
}
function igClk(v){ var p = String(v||'0:0').split(':'); return (+p[0]||0)*60 + (+p[1]||0); }
function igMeetClock(i, start){ var s0 = igClk(start), t0 = Date.now();
  var iv = setInterval(function(){ var el = $('#igmc'+i), m = IGX.meet[i]; if (!el || !m){ clearInterval(iv); return; } var v; if (m.final!=null) v = m.final; else if (m.post!=null){ var w = $('#tp'+i+'c'); v = m.post + (w ? igClk(w.textContent) : 0); } else v = Math.min(s0 + (Date.now()-t0)/1000, m.cap||s0+45); el.textContent = fmtClock(v); }, 400); }
async function igMeetStream(th, i){ var L = th.meeting.lines||[];
  for (var k=0;k<L.length;k++){ await xwait(k<2 ? 300 : 2200); var el = $('#igmt'+i); if (!el) return; var l = L[k];
    el.insertAdjacentHTML('beforeend', '<div class="ig-ml">'+tAv(l.who, l.color)+'<div><b>'+esc(l.who)+'</b>'+(l.at?'<span class="tpt">'+esc(l.at)+'</span>':'')+'<p>'+esc(l.text)+'</p></div></div>'); var P = $('#tposts'); if (P && !S.xs.busy) P.scrollTop = P.scrollHeight; } }
async function tPlay(){
  var T = XP.teams||{}, i = S.xs.th, th = (T.threads||[])[i];
  if (IG && th && th.meeting){ var c = $('#igm'+i+' .ig-mh'); if (c && !c.querySelector('.ig-mag')) c.insertAdjacentHTML('beforeend', '<span class="ig-mag">'+esc((agent(th.agent)||{}).name||'Agent')+' is following</span>'); if (IGX.meet[i]) IGX.meet[i].post = igClk(th.meeting.postAt||th.meeting.elapsed); }
  await tPlayX();
  if (IG && th && th.meeting){ var m = $('#igm'+i+' .ig-mag'); if (m) m.textContent = th.meeting.doneNote||'Actions posted while the meeting was still running'; if (IGX.meet[i]) IGX.meet[i].final = igClk(th.meeting.postAt||th.meeting.elapsed) + Math.round((+th.minutes||3)*60); }
}

/* ---------- Voice: phone line or website voice, and a turn-by-turn trace ---------- */
function voiceRender(){
  XV.turnNo = 0; XV.turnText = {}; voiceRenderX(); if (!IG || !IG.voice) return; var V = XP.voice, G = IG.voice, ch = $('#xstage .vch'); if (!ch) return;
  if (!IGX.line) IGX.line = V.channel==='web' ? 'web' : 'phone';
  ch.outerHTML = '<span class="vch ig-vln" role="group" aria-label="Line"'+NEWA+'><i class="vlive"></i><button type="button" data-vln="phone">'+IGI.phone+'Phone line</button><button type="button" data-vln="web">'+IGI.globe+'Website voice</button></span>';
  var chips = $('#xstage .vchips'); if (chips) chips.insertAdjacentHTML('afterend', '<div class="ig-vcon" id="igvcon"></div>');
  $$('#xstage [data-vln]').forEach(function(b){ b.onclick = function(){ IGX.line = b.getAttribute('data-vln'); igVoiceLine(); }; });
  igVoiceLine();
}
function igVoiceLine(){ var G = IG.voice||{}, L = G.lines||{}; $$('#xstage [data-vln]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-vln')===IGX.line); b.setAttribute('aria-pressed', b.getAttribute('data-vln')===IGX.line ? 'true' : 'false'); }); var c = $('#igvcon'); if (c) c.textContent = L[IGX.line] || ''; if (XV.tab==='setup') vTab(); }
async function xvStep(){ var L = (XP.voice||{}).lines||[], l = L[S.xs.vi]; if (l && l.who==='caller'){ XV.turnNo = (XV.turnNo||0)+1; XV.turnText = XV.turnText||{}; XV.turnText[XV.turnNo] = l.text; } return xvStepX(); }
function vSpan(name, ms, kind){ XV.spans.push({n:name, ms:ms, k:kind||'model', t:XV.turnNo||0}); if (XV.tab==='trace') vTab(); }
var IGVK = {asr:['Recognition','#0F6CBD'], model:['Model','#7B5CD6'], tool:['Tool','#1FB89A'], sub:['Specialist','#C239B3'], tts:['Speech','#E8912D']};
function vTab(){
  if (!IG || !IG.voice) return vTabX();
  if (XV.tab!=='trace'){ vTabX(); var G = IG.voice, set = $('#vtp .vset'); if (set && !set.querySelector('.ig-vrow')){ var rows = (G.setup||[]).map(function(r){ return '<div class="vrow col ig-vrow"'+NEWA+'><b>'+esc(r.k)+'</b><span>'+esc(typeof r.v==='string' ? r.v : (r.v[IGX.line]||''))+'</span></div>'; }).join(''); var chn = Array.prototype.slice.call(set.querySelectorAll('.vrow')).filter(function(x){ return /Channels/.test(x.textContent); })[0]; if (chn) chn.insertAdjacentHTML('beforebegin', rows); else set.insertAdjacentHTML('beforeend', rows); } return; }
  var p = $('#vtp'); if (!p) return; var turns = {}, order = [];
  XV.spans.forEach(function(s){ if (!turns[s.t]){ turns[s.t] = []; order.push(s.t); } turns[s.t].push(s); });
  var tot = XV.spans.reduce(function(a, s){ return a + s.ms; }, 0);
  var h = '<div class="vtrc ig-vtr"'+NEWA+'><div class="vtrt"><b>Turn-by-turn trace</b><span>'+order.length+' turn'+(order.length===1?'':'s')+' · '+(tot/1000).toFixed(2)+' s</span></div><div class="ig-vlg">'+Object.keys(IGVK).map(function(k){ return '<span><i style="background:'+IGVK[k][1]+'"></i>'+IGVK[k][0]+'</span>'; }).join('')+'</div>';
  if (!order.length) h += '<p class="xmut">Start the call. Each turn shows where its time went: recognition, the model, tools, specialist agents and speech. Use it to find a slow turn fast.</p>';
  order.slice().reverse().forEach(function(t, n){ var S2 = turns[t], tt = S2.reduce(function(a, s){ return a + s.ms; }, 0), slow = S2.slice().sort(function(a, b){ return b.ms - a.ms; })[0], q = (XV.turnText||{})[t];
    h += '<div class="ig-vt'+(n===0?' new':'')+'"><div class="ig-vth"><b>'+(t===0 ? 'Greeting' : 'Turn '+t)+'</b>'+(q?'<span>\u201c'+esc(q.length>54 ? q.slice(0, 52)+'…' : q)+'\u201d</span>':'<span></span>')+'<em>'+(tt/1000).toFixed(2)+' s</em></div><div class="ig-vbar">'+S2.map(function(s){ var K = IGVK[s.k]||IGVK.model; return '<i title="'+esc(s.n)+' · '+s.ms+' ms" style="flex:'+Math.max(1, s.ms)+';background:'+K[1]+'"></i>'; }).join('')+'</div><div class="ig-vsl">Most of this turn: <b>'+esc(slow.n)+'</b> · '+(slow.ms>=1000 ? (slow.ms/1000).toFixed(2)+' s' : slow.ms+' ms')+'</div></div>'; });
  p.innerHTML = h + '</div>';
}

/* ---------- Operations console: started by an event, a clarifying question, the action receipt ---------- */
function renderStream(){ renderStreamX(); if (!IG) return; var st = $('#stream'); if (!st) return; var E = IG.listen;
  if (E) st.insertAdjacentHTML('afterbegin', '<div class="ig-evt"'+NEWA+'><span class="ig-evi">'+IGI.bolt+'</span><div><b>'+esc(E.title||'Started by an event')+'</b><span>'+esc(E.text)+'</span></div>'+xpIq(E.iq||'work')+'</div>');
  igBind(st); }
function nextHTML(){ var h = nextHTMLX(); if (!IG || !IG.plugin) return h; return h.replace('<button class="btn" data-go="src">', '<button class="btn" data-ig="plugin"'+NEWA+'>'+IGI.plug+' '+esc(orgIQ())+' business plugin</button><button class="btn" data-go="src">'); }
function agentCardHTML(a){
  var h = (typeof igRsCard==='function') ? igRsCard(a, agentCardHTMLX(a)) : agentCardHTMLX(a), Q = IG && IG.ask; if (!Q || Q.agent!==a.id) return h; var st = R().agentState[a.id]; if (st!=='run' && st!=='done') return h;
  var who = igFirst(), ans = IGX.ask[SC.recordId] || (st==='done' ? Q.default : null);
  var blk = '<div class="ig-ask"'+NEWA+'><div class="ig-aq"><span class="ig-aqi">'+IGI.ask+'</span><div><b>'+esc(a.name)+' asked '+esc(who)+'</b><p>'+esc(Q.question)+'</p></div></div>'+
    (ans ? '<div class="ig-aa"><span class="st good">✓ '+esc(who)+': '+esc(ans)+'</span><span>'+esc(Q.after||'The agent carried on with the answer.')+'</span></div>' : '<div class="ig-ab">'+(Q.options||[]).map(function(o){ return '<button class="btn sm" data-iga="'+esc(o)+'">'+esc(o)+'</button>'; }).join('')+'<span>'+esc(Q.hint||'The agent keeps working on the rest while it waits.')+'</span></div>')+'</div>';
  return h.replace(/<\/div>$/, blk+'</div>');
}
function execHTML(){ var h = execHTMLX(), Rc = IG && IG.receipt; if (!Rc) return h;
  return h + '<div class="ig-rc"'+NEWA+'><div class="ig-rch"><span class="ig-rci">'+IGI.receipt+'</span><div><b>'+esc(Rc.title||'Action receipts')+'</b><span>'+esc(Rc.sub||'Every action is checked outside the model before it runs, and leaves a receipt.')+'</span></div></div><table class="ig-rct"><thead><tr><th>Action</th><th>Agent</th><th>Policy checked</th><th>Verdict</th><th>Receipt</th></tr></thead><tbody>'+
    (Rc.rows||[]).map(function(r){ var ok = !/^(block|blocked|deny|denied|reject|rejected|stop|stopped)$/i.test(String(r.verdict||'').trim()); return '<tr class="'+(ok?'':'blk')+'"><td>'+esc(r.action)+'</td><td>'+esc(r.agent)+'</td><td>'+esc(r.policy)+'</td><td>'+(ok?'<span class="st good">✓ Allowed</span>':'<span class="ig-bl">'+IGI.block+'Blocked</span>')+'<small>'+esc(r.note||'')+'</small></td><td><code>'+esc(r.id||'')+'</code></td></tr>'; }).join('')+'</tbody></table>'+(Rc.ceiling?'<div class="ig-ceil">'+IGI.block+'<span>'+esc(Rc.ceiling)+'</span></div>':'')+'</div>'; }
function resetAll(){ IGX.rub = null; IGX.agl = {}; IGX.aglOpen = false; IGX.lx = {}; IGX.fpRub = null; IGX.ask = {}; IGX.meet = {}; IGX.loop = 0; IGX.pstep = -1; IGX.line = null; IGX.pt = null; IGX.run = null; IGX.ann = false; IGX.sent = false; S.wfMode = 'before'; S.fbView = 'estate'; resetAllX(); }

/* ---------- preview-only review panel: what is new in this version and where to see it ---------- */
function igReviewHTML(){ var R2 = (IG && IG.review)||[];
  return '<div class="igr-h"><b>'+esc(IG.reviewTitle||'What is new in this version')+'</b><button class="x" id="igrx" aria-label="Close">×</button></div><p class="igr-p">'+esc(IG.reviewIntro||'Open each new experience directly. This panel is for review only and is not part of the demo.')+'</p><label class="igr-t"><input type="checkbox" id="igrol"'+(document.body.classList.contains('ig-shownew')?' checked':'')+'> Outline what is new on screen</label><ol class="igr-l">'+R2.map(function(r, n){ return '<li><div><b>'+esc(r.title)+'</b><span>'+esc(r.what||'')+'</span></div>'+(r.open?'<button class="btn sm" data-igr="'+n+'">Open</button>':'')+'</li>'; }).join('')+'</ol>'; }
function igReview(on){ var p = $('#igrev'); if (!p) return; IGX.review = on==null ? !IGX.review : on; p.classList.toggle('on', IGX.review); if (IGX.review){ p.innerHTML = igReviewHTML();
  $('#igrx').onclick = function(){ igReview(false); }; $('#igrol').onchange = function(){ document.body.classList.toggle('ig-shownew', this.checked); };
  $$('#igrev [data-igr]').forEach(function(b){ b.onclick = function(){ var r = IG.review[+b.getAttribute('data-igr')]; igReview(false); igGo(r.open); }; }); } }
function igBoot(){
  if (!IG) return;
  if (IG.trust && typeof TRUST!=='undefined') TRUST = TRUST.map(function(t){ var o = IG.trust[t.id]; return o ? {id:t.id, title:t.title, promise:o.promise||t.promise, items:o.items||t.items} : t; });
  document.addEventListener('click', function(e){ var b = e.target && e.target.closest ? e.target.closest('[data-iga]') : null; if (b){ IGX.ask[SC.recordId] = b.getAttribute('data-iga'); renderStream(); return; }
    var d = e.target && e.target.closest ? e.target.closest('[data-igdoc]') : null; if (d){ var o = $('#igdo'+d.getAttribute('data-igdoc')); if (o){ o.hidden = !o.hidden; d.textContent = o.hidden ? 'Open in Word' : 'Close the preview'; } return; }
    var sh = e.target && e.target.closest ? e.target.closest('[data-igshare]') : null; if (sh){ sh.textContent = 'Share · simulated'; sh.disabled = true; } });
  document.addEventListener('keydown', function(e){ if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return; if (e.ctrlKey || e.metaKey || e.altKey) return; var k = (e.key||'').toLowerCase(); if (k==='p' && IG.plugin){ hideAll(); openPlugin(); } else if (k==='n' && IG.review) igReview(); });
  if (IG.review){ document.body.insertAdjacentHTML('beforeend', '<button class="igr-b" id="igrb" type="button">'+IGI.spark+'<span>'+esc(IG.reviewButton||'What is new')+'</span></button><aside class="igr" id="igrev" aria-label="What is new"></aside>'); $('#igrb').onclick = function(){ igReview(); }; }
}

/* ===== the organization's own IQ, product logos, the OneLake data estate, before and after agents,
   continuous improvement in How it works, a Foundry-style agent page for the optimizer, and faster playback. ===== */
var IG_SPEED = 1;
function igSpd(){ return (S.pace||1)*IG_SPEED; }
function orgIQ(){ var o = IG && IG.orgIQ; return (o && o.name) || ((D.meta.customerShort||D.meta.customer||'Your')+' IQ'); }
var IGC = igSvg('<circle cx="10" cy="10" r="7"/><path d="M10 6.2V10l2.6 1.7"/>', 12);
var IGL = igSvg('<rect x="4.5" y="9" width="11" height="8" rx="1.6"/><path d="M7 9V6.6a3 3 0 016 0V9"/>', 13);
var IGTU = igSvg('<path d="M6.5 9v8H3.5V9zM6.5 9l3-5.4c1 .1 1.8 1 1.6 2L10.6 9h4.8a1.5 1.5 0 011.5 1.8l-1.2 5A1.6 1.6 0 0114.1 17H6.5"/>', 14);

/* ---------- product logos, drawn simply so the file stays self-contained ---------- */
function lgS(p){ return '<svg viewBox="0 0 24 24" aria-hidden="true">'+p+'</svg>'; }
var LOGO = {
  databricks: lgS('<path d="M12 2.4l9.6 5.3L12 13 2.4 7.7z" fill="#FF3621"/><path d="M2.4 10.9L12 16.2l9.6-5.3v2.8L12 19 2.4 13.7z" fill="#FF3621"/><path d="M2.4 16.2L12 21.5l9.6-5.3v2.4L12 23.9l-9.6-5.3z" fill="#D92A16"/>'),
  snowflake: lgS('<g fill="none" stroke="#29B5E8" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.5v19M3.8 7.25l16.4 9.5M3.8 16.75l16.4-9.5"/><path d="M9.4 4.3L12 6.6l2.6-2.3M9.4 19.7L12 17.4l2.6 2.3M4.1 10.3l3.4-.8-.9-3.3M19.9 13.7l-3.4.8.9 3.3M4.1 13.7l3.4.8-.9 3.3M19.9 10.3l-3.4-.8.9-3.3"/></g>'),
  oracle: lgS('<rect x="2.2" y="7.2" width="19.6" height="9.6" rx="4.8" fill="none" stroke="#C74634" stroke-width="2.6"/>'),
  sql: lgS('<path d="M4.5 5.8v12.4c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3V5.8" fill="#0078D4"/><ellipse cx="12" cy="5.8" rx="7.5" ry="3" fill="#50E6FF"/><path d="M4.5 10.2c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3M4.5 14.4c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3" fill="none" stroke="#9AD7FF" stroke-width=".9"/>'),
  sap: lgS('<path d="M1.5 6h21l-9.6 12H1.5z" fill="#0A8FDB"/><text x="7.4" y="14.3" font-family="Arial, sans-serif" font-size="6.6" font-weight="700" fill="#fff" text-anchor="middle">SAP</text>'),
  aws: lgS('<text x="12" y="12.6" font-family="Arial, sans-serif" font-size="9.6" font-weight="700" fill="#232F3E" text-anchor="middle">aws</text><path d="M4.6 15.4c4.4 2.7 10.2 2.7 14.6 0" fill="none" stroke="#FF9900" stroke-width="1.8" stroke-linecap="round"/><path d="M17.3 14.1l2.3 1.2-1.1 2.3" fill="none" stroke="#FF9900" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'),
  gcp: lgS('<path d="M8.2 9.3A5.2 5.2 0 0117 8.7" fill="none" stroke="#EA4335" stroke-width="2.6" stroke-linecap="round"/><path d="M17 8.7a4.6 4.6 0 01.4 9.6" fill="none" stroke="#4285F4" stroke-width="2.6" stroke-linecap="round"/><path d="M17.4 18.3H8" fill="none" stroke="#34A853" stroke-width="2.6" stroke-linecap="round"/><path d="M8 18.3a4.5 4.5 0 01.2-9" fill="none" stroke="#FBBC05" stroke-width="2.6" stroke-linecap="round"/>'),
  onelake: lgS('<path d="M12 2.4c3.4 3.8 6.8 7.6 6.8 11.4a6.8 6.8 0 01-13.6 0c0-3.8 3.4-7.6 6.8-11.4z" fill="#0F6CBD"/><path d="M7.4 14.2c1.5-1 3.1-1 4.6 0s3.1 1 4.6 0" fill="none" stroke="#8FD6FF" stroke-width="1.6" stroke-linecap="round"/><path d="M9 17.2c1-.6 2-.6 3 0s2 .6 3 0" fill="none" stroke="#8FD6FF" stroke-width="1.4" stroke-linecap="round"/>'),
  powerbi: lgS('<rect x="14" y="2.5" width="5.6" height="19" rx="1.5" fill="#E8B007"/><rect x="9.2" y="7" width="5.6" height="14.5" rx="1.5" fill="#F2C811"/><rect x="4.4" y="11.5" width="5.6" height="10" rx="1.5" fill="#F8DB6B"/>'),
  fabric: lgS('<path d="M7.2 3h13.3l-2.9 5H4.3z" fill="#1FB89A"/><path d="M5.6 10h10.6l-2.9 5H2.7z" fill="#139C82"/><path d="M4 17h5.4l-2.9 5H1.1z" fill="#0B7A64"/>'),
  ontology: lgS('<path d="M6 6.5L12 4l6 2.5M6 6.5v8M18 6.5v8M6 14.5l6 5 6-5M12 4v15.5M6 6.5l12 8M18 6.5l-12 8" fill="none" stroke="#9C84E8" stroke-width="1.1"/><circle cx="12" cy="4" r="2.4" fill="#5B3FD0"/><circle cx="6" cy="6.5" r="2.3" fill="#7B5CD6"/><circle cx="18" cy="6.5" r="2.3" fill="#7B5CD6"/><circle cx="6" cy="14.5" r="2.3" fill="#9C84E8"/><circle cx="18" cy="14.5" r="2.3" fill="#9C84E8"/><circle cx="12" cy="19.5" r="2.4" fill="#5B3FD0"/>'),
  copilot: lgS('<path d="M8.4 3.4h5.4c1.2 0 2.1.9 1.7 2.1l-4.6 13.1c-.4 1.2-1.3 1.9-2.6 1.9H4.9c-1.3 0-2.1-1.2-1.7-2.4L6.6 5.3c.4-1.2 1-1.9 1.8-1.9z" fill="#2B88D8"/><path d="M15.6 3.5h3.5c1.3 0 2.1 1.2 1.7 2.4l-3.4 12.8c-.4 1.2-1 1.9-1.8 1.9h-5.4c-1.2 0-2.1-.9-1.7-2.1L13 5.4c.4-1.2 1.3-1.9 2.6-1.9z" fill="#E8508C" fill-opacity=".9"/><path d="M13 5.4l-2.8 8 1.2 3.2" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1"/>'),
  teams: lgS('<circle cx="17.6" cy="6.8" r="2.6" fill="#7B83EB"/><rect x="13.2" y="10.4" width="8.8" height="8.4" rx="2.6" fill="#7B83EB"/><circle cx="11.4" cy="5.6" r="3" fill="#5059C9"/><rect x="5.4" y="9.6" width="11.4" height="10.6" rx="2.8" fill="#5059C9"/><rect x="2" y="7.4" width="10.6" height="10.6" rx="1.8" fill="#4B53BC"/><path d="M4.6 10.4h5.4M7.3 10.4v5.4" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/>'),
  foundry: lgS('<path d="M12 1.8l9 5.2v10L12 22.2 3 17V7z" fill="#5B3FD0"/><path d="M12 1.8l9 5.2-9 5.2-9-5.2z" fill="#8A6CF0"/><path d="M12 12.2v10L3 17V7z" fill="#3F2AA3"/><path d="M9 9.6h6M9 12.6h4" stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity=".9"/>'),
  studio: lgS('<rect x="2.5" y="2.5" width="19" height="19" rx="5.5" fill="#0B6A61"/><path d="M15.9 8.4a5.2 5.2 0 100 7.2" fill="none" stroke="#86EBCF" stroke-width="2.4" stroke-linecap="round"/><circle cx="16.8" cy="12" r="1.5" fill="#86EBCF"/>'),
  github: lgS('<circle cx="12" cy="12" r="11" fill="#1F2328"/><path fill="#fff" d="M12 5.2a6.8 6.8 0 00-2.15 13.25c.34.06.46-.15.46-.33v-1.15c-1.9.41-2.3-.92-2.3-.92-.31-.79-.76-1-.76-1-.62-.42.05-.41.05-.41.69.05 1.05.71 1.05.71.61 1.04 1.6.74 1.99.57.06-.44.24-.74.43-.91-1.51-.17-3.1-.76-3.1-3.37 0-.74.27-1.35.7-1.83-.07-.17-.3-.86.07-1.8 0 0 .57-.18 1.87.7a6.5 6.5 0 013.4 0c1.3-.88 1.87-.7 1.87-.7.37.94.14 1.63.07 1.8.44.48.7 1.09.7 1.83 0 2.62-1.6 3.2-3.11 3.36.25.21.46.62.46 1.26v1.87c0 .18.12.4.47.33A6.8 6.8 0 0012 5.2z"/>'),
  mcp: lgS('<rect x="1.5" y="1.5" width="21" height="21" rx="5" fill="#111"/><g fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round"><path d="M5.5 11.5l5.6-5.6a2.4 2.4 0 013.4 3.4L10 13.8"/><path d="M10.2 9.6l4.2-4.2a2.4 2.4 0 013.4 3.4l-5.9 5.9a2.4 2.4 0 01-3.4 0"/><path d="M13.6 11.2l-5.4 5.4"/></g>'),
  salesforce: lgS('<g fill="#00A1E0"><circle cx="8.2" cy="11.2" r="4.1"/><circle cx="12.8" cy="8.8" r="4.4"/><circle cx="17.4" cy="11.4" r="3.9"/><circle cx="12.4" cy="14.4" r="3.7"/><circle cx="5.2" cy="13.8" r="2.9"/><circle cx="19.6" cy="14.4" r="2.7"/></g>'),
  cosmos: lgS('<circle cx="12" cy="12" r="6" fill="#2F7ED8"/><ellipse cx="12" cy="12" rx="10.4" ry="3.6" fill="none" stroke="#50E6FF" stroke-width="1.6" transform="rotate(-28 12 12)"/><circle cx="18.7" cy="6.5" r="1.5" fill="#50E6FF"/><circle cx="9.6" cy="10" r="1.6" fill="#fff" opacity=".55"/>'),
  postgres: lgS('<rect x="2" y="2" width="20" height="20" rx="5" fill="#336791"/><text x="12" y="16" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#fff" text-anchor="middle">Pg</text>'),
  mysql: lgS('<rect x="2" y="2" width="20" height="20" rx="5" fill="#00758F"/><text x="12" y="14.6" font-family="Arial, sans-serif" font-size="8.6" font-weight="700" fill="#fff" text-anchor="middle">My</text><path d="M5.2 18c4-1.5 9.4-1.3 13.6.5" stroke="#F29111" stroke-width="1.5" fill="none" stroke-linecap="round"/>'),
  dataverse: lgS('<path d="M12 2.6a9.4 9.4 0 010 18.8" fill="none" stroke="#0B556A" stroke-width="3.2"/><path d="M12 21.4a9.4 9.4 0 010-18.8" fill="none" stroke="#3FC1C9" stroke-width="3.2"/><circle cx="12" cy="12" r="3.3" fill="#1E8C99"/>'),
  bigquery: lgS('<path d="M12 1.8l8.8 5.1v10.2L12 22.2l-8.8-5.1V6.9z" fill="#4386FA"/><circle cx="11.2" cy="11.2" r="3.9" fill="none" stroke="#fff" stroke-width="1.9"/><path d="M14.1 14.1l3.1 3.1" stroke="#fff" stroke-width="2.1" stroke-linecap="round"/>'),
  adls: lgS('<rect x="2.5" y="4" width="19" height="16" rx="2.6" fill="#0078D4"/><path d="M2.5 9.3h19M2.5 14.6h19" stroke="#50E6FF" stroke-width="1.4"/><circle cx="6" cy="6.7" r="1" fill="#fff"/><circle cx="6" cy="12" r="1" fill="#fff"/><circle cx="6" cy="17.3" r="1" fill="#fff"/>'),
  sharepoint: lgS('<circle cx="13.6" cy="8.2" r="6.2" fill="#036C70"/><circle cx="16.8" cy="14.4" r="4.8" fill="#1A9BA1"/><circle cx="12.8" cy="18.8" r="3.6" fill="#37C6D0"/><rect x="2" y="7" width="10" height="10" rx="1.7" fill="#03787C"/><text x="7" y="15.1" font-family="Arial, sans-serif" font-size="8" font-weight="700" fill="#fff" text-anchor="middle">S</text>'),
  iceberg: lgS('<path d="M2.5 13.6h19" stroke="#0F6CBD" stroke-width="1.4" stroke-linecap="round"/><path d="M6.6 13.6l3.6-8.6 2.3 3.1 1.7-2.1 3.9 7.6z" fill="#BFE6FF" stroke="#0F6CBD" stroke-width="1.1" stroke-linejoin="round"/><path d="M5.4 13.6l2.8 7h7.6l3.1-7z" fill="#0F6CBD" opacity=".5"/>'),
  gateway: lgS('<rect x="2.5" y="4.5" width="11" height="15.5" rx="1.5" fill="#605E5C"/><path d="M5.5 8.2h5M5.5 11.4h5M5.5 14.6h5" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/><path d="M15.2 12.3h6.3M18.8 9.6l2.7 2.7-2.7 2.7" stroke="#0F6CBD" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
  mirror: lgS('<path d="M12 2.5v19" stroke="#8a94a6" stroke-width="1.2" stroke-dasharray="2 2"/><rect x="3" y="6.5" width="6.5" height="11" rx="1.4" fill="#0F6CBD"/><rect x="14.5" y="6.5" width="6.5" height="11" rx="1.4" fill="#0F6CBD" opacity=".42"/><path d="M8 12h7.4M13.3 9.9l2.1 2.1-2.1 2.1" stroke="#fff" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
  lakehouse: lgS('<path d="M3 11.2L12 4l9 7.2V20H3z" fill="#8a94a6"/><path d="M6 15.6c1.5-1 3-1 4.5 0s3 1 4.5 0 2.6-1 3 0" stroke="#fff" stroke-width="1.4" fill="none" stroke-linecap="round"/>'),
  excel: lgS('<rect x="3" y="3" width="18" height="18" rx="3.5" fill="#107C41"/><path d="M8.3 7.8l7.4 8.4M15.7 7.8l-7.4 8.4" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>'),
  entra: lgS('<path d="M12 2l9.5 11.6L12 22 2.5 13.6z" fill="#0F6CBD"/><path d="M12 2l9.5 11.6L12 17z" fill="#50E6FF"/><path d="M12 17l9.5-3.4L12 22z" fill="#1490DF"/>')
};
function lgRaw(k){ return LOGO[k] || ({voice:IGI.phone, web:IGI.globe, assistants:IGI.chat, word:IGI.word})[k] || IGI.plug; }
function lg(k, cls){ return '<span class="lgo'+(cls?' '+cls:'')+'">'+lgRaw(k)+'</span>'; }
function lgFor(t){ t = String(t||'').toLowerCase();
  var M = [[/copilot studio/,'studio'],[/github/,'github'],[/databricks/,'databricks'],[/teams/,'teams'],[/foundry/,'foundry'],[/mcp/,'mcp'],[/excel/,'excel'],[/power bi/,'powerbi'],[/copilot/,'copilot'],[/snowflake/,'snowflake'],[/oracle/,'oracle'],[/\bsap\b/,'sap'],[/salesforce/,'salesforce'],[/bigquery/,'bigquery'],[/cosmos/,'cosmos'],[/postgres/,'postgres'],[/mysql/,'mysql'],[/dataverse/,'dataverse'],[/sharepoint|onedrive/,'sharepoint'],[/iceberg/,'iceberg'],[/data lake storage|adls/,'adls'],[/on-premises|gateway/,'gateway'],[/open mirroring/,'mirror'],[/\bs3\b|aws|amazon/,'aws'],[/google/,'gcp'],[/onelake/,'onelake'],[/fabric/,'fabric'],[/sql|database/,'sql'],[/entra/,'entra']];
  for (var i=0;i<M.length;i++) if (M[i][0].test(t)) return M[i][1]; return 'plug'; }

/* ---------- Microsoft IQ tab: the organization's IQ, its business plugins and where the know-how is reused ---------- */
function igPlugLane(){ var P = IG.plugin, O = IG.orgIQ||{}, lib = O.plugins || [{name:P.name, owner:P.owner, here:true}];
  var cnt = [[(P.guidance||[]).length,'guidance levels'],[(P.skills||[]).length,'skills'],[(P.tools||[]).length,'tools'],[(P.sources||[]).length,'trusted sources'],[(P.approvals||[]).length,'approvals']];
  return '<div class="lane ig-plane" data-arch="plugin"><h5>'+IGI.plug+' '+esc(orgIQ())+' · business plugins: the know-how every agent inherits</h5>'+
    '<div class="ig-oiq"><div class="ig-oiqb"><span class="ig-oiqm">'+esc(O.mark || initials(D.meta.customerShort||D.meta.customer))+'<i>IQ</i></span><div><b>'+esc(orgIQ())+'</b><span>'+esc(O.tagline||'Your own IQ: the business plugins that capture how your teams work')+'</span></div></div>'+
    '<div class="ig-plib">'+lib.map(function(p){ return '<span class="ig-plg'+(p.here?' here':'')+'"'+(p.here?' data-ig="plugin" role="button" tabindex="0" title="Open the plugin"':'')+'>'+IGI.plug+'<b>'+esc(p.name)+'</b><em>'+esc(p.here?'In this demo':(p.owner||''))+'</em></span>'; }).join('')+'</div></div>'+
    '<div class="ig-pl"><div class="ig-plc"><b>'+esc(P.name)+'</b><span>Business plugin · '+esc(P.owner||'')+(P.version?' · version '+esc(P.version):'')+'</span></div><div class="ig-plp">'+cnt.map(function(x){ return '<span><b>'+x[0]+'</b>'+esc(x[1])+'</span>'; }).join('')+'</div><button class="btn sm" data-ig="plugin">Open the plugin</button></div>'+
    (IG.everywhere ? '<div class="ig-every"><span>Reuse the same context and know-how in</span>'+IG.everywhere.map(function(e){ return '<i>'+lg(lgFor(e))+esc(e)+'</i>'; }).join('')+'</div>' : '')+'</div>'; }

/* ---------- How it works: play steps for the new views ---------- */
function igPlayMode(){ if (!IG) return null;
  if (S.archTab==='foundry' && S.fqView==='graph' && IG.kgraph) return 'kg';
  if (S.archTab==='improve' && IG.loop) return 'ci';
  if (S.archTab==='fabric' && S.fbView==='meaning' && typeof igOn==='function' && igOn() && IG.estate) return 'on';
  if (S.archTab==='web' && typeof igWebOn==='function' && igWebOn() && (S.wqView||'answer')==='answer') return 'wq';
  if (S.archTab==='fabric' && (S.fbView==='estate' || S.fbView==='before') && IG.estate && igLand()) return 'es';
  if (S.archTab==='workflow' && S.wfMode==='before' && igBA()) return 'bf';
  return null; }
function playSteps(){ var m = igPlayMode(); if (m==='kg') return IG.kgraph.steps; if (m==='ci') return IG.loop.steps||null; if (m==='es') return IG.estate.steps||null; if (m==='on') return igOn().steps||null; if (m==='wq') return igWebOn().steps||null; if (m==='bf') return null; return playStepsX(); }
function playCaption(){
  var m = igPlayMode(); if (!m || m==='bf') return playCaptionX();
  var cfg = {kg:[IG.kgraph, 'Walk the graph', 'Follow one question across connected facts, every link cited'], ci:[IG.loop, 'Walk the loop', 'Follow one improvement round'], es:[IG.estate, 'Play the transition', 'From the dashboards people use today to OneLake and agents'], on:[IG.onto, 'Watch it evolve', 'From the semantic models to an ontology every agent shares, and how it grows'], wq:[IG.webiq, 'Walk the call', 'Follow one question from the agent to cited evidence']}[m];
  var st = cfg[0].steps||[], i = S.archStep, n = st.length;
  if (i<0) $('#archcap').innerHTML = '<b>'+esc(cfg[1])+'</b>'+esc(cfg[0].playIntro || (cfg[2]+' ('+n+' steps).'));
  else $('#archcap').innerHTML = '<b>Step '+(i+1)+' of '+n+' · '+esc(st[i].title)+'</b>'+esc(st[i].caption);
  if (m==='kg') igKgLight(); else if (m==='ci') igImproveLight(); else if (m==='on') igOnLight(); else if (m==='wq') igWqLight(); else igEstateLight();
  $('#apPrev').disabled = i<=0; $('#apNext').textContent = i<0 ? cfg[1] : (i>=n-1 ? 'Finish' : 'Next'); }
function igPlayBar(){ var p = $('#archplay'); if (p) p.style.display = playSteps() ? 'flex' : 'none'; playCaption(); }

/* ---------- Agents working together: before agents and with agents ---------- */
function igBA(){ return (D.impact && D.impact.beforeAfter) || (IG && IG.beforeAfter) || null; }
function igBaTot(list){ var hands = 0, el = 0, ho = 0, sys = {}; (list||[]).forEach(function(s){ var t = Number(s.minutes)||0; hands += t; el += Math.max(Number(s.elapsed)||0, t); if (s.handoff) ho++; (s.systems||[]).forEach(function(x){ sys[x] = 1; }); }); return {hands:hands, elapsed:el, handoffs:ho, systems:Object.keys(sys).length}; }
function igDur(m){ if (m>=2880) return (Math.round(m/144)/10)+' days'; if (m>=90) return (Math.round(m/6)/10)+' hours'; return Math.round(m)+' min'; }
var BFC = ['#0F6CBD','#8764B8','#C27C0E','#107C41','#C50F1F','#5B5FC7'];
function igRoles(T){ var r = []; T.forEach(function(s){ var w = s.who || 'Team'; if (r.indexOf(w)<0) r.push(w); }); return r; }
function igBAHead(){ var BA = igBA(), tb = igBaTot(BA.today), ta = igBaTot(BA.agents), m = S.wfMode;
  var K = [['Elapsed time', igDur(tb.elapsed), igDur(ta.elapsed)], ['Hands-on time', igDur(tb.hands), igDur(ta.hands)], ['Handoffs between people', String(tb.handoffs), String(ta.handoffs)], ['Systems a person touches', String(tb.systems), String(ta.systems)]];
  return '<div class="ba-h"><div class="ba-sw" role="tablist" aria-label="Before and with agents"><button role="tab" data-wfm="before" class="'+(m==='before'?'on':'')+'" aria-selected="'+(m==='before')+'"><span class="ba-d b"></span>Before agents</button><button role="tab" data-wfm="after" class="'+(m==='after'?'on':'')+'" aria-selected="'+(m==='after')+'"><span class="ba-d a"></span>With agents</button></div>'+
    '<div class="ba-ks">'+K.map(function(k){ return '<div class="ba-k"><span>'+esc(k[0])+'</span><div><b class="ba-v0'+(m==='before'?' cur':'')+'">'+esc(k[1])+'</b><i>→</i><b class="ba-v1'+(m==='after'?' cur':'')+'">'+esc(k[2])+'</b></div></div>'; }).join('')+'</div></div>'; }
function igBeforeHTML(){ var BA = igBA(), T = BA.today, R = igRoles(T), n = T.length, tb = igBaTot(T), sp = String(BA.span||'').trim();
  sp = sp ? (/^(from|between|across|over)\b/i.test(sp) ? sp : 'from '+sp) : 'end to end';
  var h = '<div class="bf"><div class="bf-t"><b>'+esc(BA.todayTitle||'Today: how one '+RN()+' moves without agents')+'</b><span>'+n+' steps · '+R.length+' people · '+tb.handoffs+' handoffs · '+esc(igDur(tb.elapsed))+' '+esc(sp)+'</span></div>';
  h += '<div class="bf-w"><div class="bf-g" id="bfg" style="grid-template-columns:132px repeat('+n+',minmax(136px,1fr));grid-template-rows:repeat('+R.length+',auto)">';
  R.forEach(function(r, i){ h += '<div class="bf-r" style="grid-row:'+(i+1)+';grid-column:1"><span class="bf-av" style="background:'+BFC[i%BFC.length]+'">'+esc(initials(r))+'</span><b>'+esc(r)+'</b></div>'; });
  T.forEach(function(s, i){ var ri = R.indexOf(s.who||'Team'), w = Math.max(0, (+s.elapsed||0)-(+s.minutes||0));
    h += '<div class="bf-c" data-bf="'+i+'" style="grid-row:'+(ri+1)+';grid-column:'+(i+2)+';--c:'+BFC[ri%BFC.length]+'"><div class="bf-ch"><span class="bf-n">'+(i+1)+'</span>'+(w>=60?'<span class="bf-wt">'+IGC+'waits '+esc(igDur(w))+'</span>':'')+'</div><b>'+esc(s.step)+'</b><div class="bf-sys">'+(s.systems||[]).map(function(x){ return '<i>'+esc(x)+'</i>'; }).join('')+'</div><div class="bf-m">'+esc(igDur(+s.minutes||0))+' hands-on</div>'+(s.pain?'<div class="bf-p">'+esc(s.pain)+'</div>':'')+'</div>'; });
  h += '<svg class="bf-svg" id="bfsvg" aria-hidden="true"></svg></div></div>';
  if ((BA.changes||[]).length) h += '<div class="bf-chg"><h4>With agents, each role changes</h4><div class="bf-cgs">'+BA.changes.map(function(c){ return '<div class="bf-cc"><b>'+esc(c.role)+'</b><span class="fr">'+esc(c.from)+'</span><span class="to">'+esc(c.to)+'</span></div>'; }).join('')+'</div></div>';
  if ((BA.staysHuman||[]).length) h += '<div class="bf-hu"><b>What stays human</b>'+BA.staysHuman.map(function(x){ return '<i>'+esc(String(x).replace(/\*\*/g,''))+'</i>'; }).join('')+'</div>';
  return h + '<div class="bf-cta"><button class="btn primary sm" data-wfm="after">See it with agents</button></div></div>'; }
function igBeforeDraw(){ var g = $('#bfg'), sv = $('#bfsvg'); if (!g || !sv) return; var T = igBA().today, gb = g.getBoundingClientRect(), W = g.scrollWidth, H = g.scrollHeight, out = '';
  sv.setAttribute('width', W); sv.setAttribute('height', H); sv.setAttribute('viewBox', '0 0 '+W+' '+H);
  var cs = $$('#bfg .bf-c'); for (var i=0;i<cs.length-1;i++){ var a = cs[i].getBoundingClientRect(), b = cs[i+1].getBoundingClientRect();
    var x1 = a.right-gb.left, y1 = a.top+a.height/2-gb.top, x2 = b.left-gb.left, y2 = b.top+b.height/2-gb.top, mx = (x1+x2)/2, ho = (T[i+1].who||'')!==(T[i].who||'');
    out += '<path d="M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+mx.toFixed(1)+' '+y1.toFixed(1)+' '+mx.toFixed(1)+' '+y2.toFixed(1)+' '+(x2-2).toFixed(1)+' '+y2.toFixed(1)+'" class="'+(ho?'ho':'')+'" marker-end="url(#bfa)"/>'; }
  sv.innerHTML = '<defs><marker id="bfa" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8a94a6"/></marker></defs>'+out; }
function renderWorkflow(){ var BA = igBA(); if (!IG || !BA || !D.workflow) return renderWorkflowX();
  if (S.tour>=0) S.wfMode = 'after'; if (!S.wfMode) S.wfMode = 'before';
  if (S.wfMode==='after'){ renderWorkflowX(); $('#archb').insertAdjacentHTML('afterbegin', igBAHead()); drawWorkflow(); }
  else { $('#archb').innerHTML = igBAHead()+igBeforeHTML(); setTimeout(igBeforeDraw, 40); }
  $$('#archb [data-wfm]').forEach(function(b){ b.onclick = function(){ S.wfMode = b.getAttribute('data-wfm'); S.archStep = -1; S.wfSel = null; $('#archb').scrollTop = 0; renderWorkflow(); igPlayBar(); }; }); }
function drawWorkflow(){ if (IG && S.archTab==='workflow' && S.wfMode==='before' && igBA()) return igBeforeDraw(); return drawWorkflowX(); }

/* ---------- Fabric IQ: where the data comes from (OneLake), and logos on the original view ---------- */
function igFabSwitch(){ var V = (IG.estate && IG.estate.before) ? [['before','Current landscape','b'],['estate',(typeof igFabOneLabel==='function' ? igFabOneLabel() : 'With OneLake'),'a'],['meaning','From models to meaning','mm']] : [['estate','Where the data comes from'],['meaning','From models to meaning']], cur = S.fbView||V[0][0];
  return '<div class="fq-sw es-sw'+(V.length>2?' ba-sw es-3':'')+'" role="tablist" aria-label="Fabric IQ view">'+V.map(function(v){ var on = cur===v[0]; return '<button role="tab" data-fbv="'+v[0]+'" class="'+(on?'on':'')+'" aria-selected="'+on+'">'+(v[2]?'<span class="ba-d '+v[2]+'"></span>':'')+esc(v[1])+'</button>'; }).join('')+'</div>'; }
function igFabBind(){ $$('#archb [data-fbv]').forEach(function(b){ b.onclick = function(){ var v = b.getAttribute('data-fbv');
  if ($('#lsr') && (v==='before' || v==='estate')){ S.archStep = -1; igLandSet(v==='estate' ? 'one' : 'cur', true); igPlayBar(); return; }
  if ($('#lsr') && v==='meaning' && typeof igOn==='function' && igOn()){ S.fbView = v; S.archStep = -1; IGX.onIntro = true; $('#lsr').classList.add('leave'); clearTimeout(IGX.lsL); IGX.lsL = setTimeout(function(){ if (S.fbView!=='meaning') return; $('#archb').scrollTop = 0; renderFabric(); igPlayBar(); }, 260); return; }
  S.fbView = v; S.archStep = -1; $('#archb').scrollTop = 0; renderFabric(); igPlayBar(); }; }); }
function igRpIcon(k){ return k==='Dashboard' ? igSvg('<rect x="3" y="3" width="6" height="6" rx="1"/><rect x="11" y="3" width="6" height="6" rx="1"/><rect x="3" y="11" width="6" height="6" rx="1"/><rect x="11" y="11" width="6" height="6" rx="1"/>', 12) : (k==='App' ? igSvg('<rect x="2.5" y="3.5" width="15" height="13" rx="2"/><path d="M2.5 7h15"/>', 12) : igSvg('<path d="M4 16V9M8.7 16V4M13.3 16v-5M18 16V7"/>', 12)); }
function igFabDecorate(){ var F = D.fabricIQ||{};
  $$('#archb .fiq-flow .ff:first-child .ffi').forEach(function(el, i){ var m = (F.models||[])[i]; if (m && m.reports && !el.querySelector('.ig-rps')) el.insertAdjacentHTML('beforeend', '<div class="ig-rps"><em>Powers today</em>'+m.reports.map(function(r){ return '<i>'+igRpIcon(r.k)+esc(r.n)+'</i>'; }).join('')+(m.users?'<small>'+esc(m.users)+'</small>':'')+'</div>'); });
  $$('#archb .ffu').forEach(function(el){ if (!el.querySelector('.lgo')) el.insertAdjacentHTML('afterbegin', lg(lgFor(el.textContent), 'sm')); });
  var uc = $('#archb .fiq-flow > .ff:last-child'); if (uc && IG && IG.ontoUse && !uc.querySelector('.ou')){ uc.innerHTML = igOntoUseHTML(); uc.classList.add('ou-c'); }
  var oc = $('#archb .fiq-flow > .ff.on'); if (oc && IG && IG.ontoUse && !oc.querySelector('.ou-hub')) oc.insertAdjacentHTML('beforeend', igOntoHub()); if (IG && IG.ontoUse) igOntoBind(); }
function drawOnto(){ if ($('#onv')){ igOnDraw(); return; } if (IG && IG.estate && S.archTab==='fabric' && S.fbView!=='meaning' && S.tour<0) return; return drawOntoX(); }
function renderFabric(){ if (!IG || !IG.estate){ renderFabricX(); igFabDecorate(); return; }
  if (S.tour>=0 || !igLand()) S.fbView = 'meaning'; if (!S.fbView) S.fbView = 'before';
  if (S.fbView==='meaning' && typeof igOn==='function' && igOn()){ $('#archb').innerHTML = igOnHTML(); igFabBind(); igBind($('#archb')); igOnInit(); return; }
  if (S.fbView==='meaning'){ renderFabricX(); igFabDecorate(); var hd = $('#archb .fiq-h'); if (hd) hd.insertAdjacentHTML('beforeend', igFabSwitch()); igFabBind(); return; }
  $('#archb').innerHTML = igLandHTML(); igFabBind(); igBind($('#archb')); igLandInit(); }
function igEstateLight(){ var Es = IG.estate||{}, st = (Es.steps||[])[S.archStep], on = st ? (st.light||[]) : null;
  if (st && st.state && $('#lsr')) igLandSet(st.state, true);
  var lr = $('#lsr'), off = lr ? (lr.classList.contains('one') ? 'k-cur' : 'k-one') : null;
  $$('#archb [data-es]').forEach(function(el){ if (off && el.classList.contains(off)){ el.classList.remove('dim'); el.classList.remove('lit'); return; } var ks = String(el.getAttribute('data-es')).split(' '), hit = !!on && ks.some(function(k){ return on.indexOf(k)>=0; }); el.classList.toggle('dim', !!on && !hit); el.classList.toggle('lit', hit); });
  if (on && on.length && typeof igLandScroll==='function') igLandScroll(); }

/* ---------- How it works: continuous improvement ---------- */
function igRing(stages, n, c1, c2){ var N = stages.length, cx = 160, cy = 134, r = 84, h = '<svg viewBox="0 0 320 272" class="ig-ring" role="img" aria-label="The improvement loop"><defs><marker id="igra" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#9ad9c6"/></marker></defs>';
  for (var k=0;k<N;k++){ var a1 = (-90 + k*360/N + 15)*Math.PI/180, a2 = (-90 + (k+1)*360/N - 15)*Math.PI/180; h += '<path d="M'+(cx+r*Math.cos(a1)).toFixed(1)+' '+(cy+r*Math.sin(a1)).toFixed(1)+' A'+r+' '+r+' 0 0 1 '+(cx+r*Math.cos(a2)).toFixed(1)+' '+(cy+r*Math.sin(a2)).toFixed(1)+'" class="ig-rarc'+(n>=0 && k<n?' past':'')+'" marker-end="url(#igra)"/>'; }
  for (k=0;k<N;k++){ var a = (-90 + k*360/N)*Math.PI/180, x = cx + r*Math.cos(a), y = cy + r*Math.sin(a), c = Math.cos(a), sn = Math.sin(a), an = c>0.3 ? 'start' : (c<-0.3 ? 'end' : 'middle'), lx = an==='middle' ? x : cx + (r+24)*c, ly = an==='middle' ? (sn<0 ? y-24 : y+34) : cy + (r+24)*sn + 4;
    h += '<g class="ig-rn'+(k===n?' on':(n>=0 && k<n?' past':''))+'"><circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="17"/><text x="'+x.toFixed(1)+'" y="'+(y+4.5).toFixed(1)+'" text-anchor="middle">'+(k+1)+'</text><text class="ig-rl" x="'+lx.toFixed(1)+'" y="'+ly.toFixed(1)+'" text-anchor="'+an+'">'+esc(stages[k].title)+'</text></g>'; }
  return h+'<text class="ig-rc1" x="'+cx+'" y="'+(cy-4)+'" text-anchor="middle">'+esc(c1||'Each version becomes')+'</text><text class="ig-rc1" x="'+cx+'" y="'+(cy+13)+'" text-anchor="middle">'+esc(c2||'the baseline to beat')+'</text></svg>'; }
function igBW(){ var C = D.optimizer.candidates; return {b:C.filter(function(c){ return c.id==='baseline'; })[0]||C[0], w:C.filter(function(c){ return c.winner; })[0]||C[C.length-1]}; }
function igSec(v){ if (v==null) return '—'; v = +v; return v>=90 ? fmtMin(v/60) : v.toFixed(1)+' s'; }
function igU(v){ return v==null ? '—' : Math.round(+v)+' units'; }
function igImproveRender(){ var L = IG.loop, a = agent(D.optimizer.agentId)||AG[0], bw = igBW(), b = bw.b, w = bw.w;
  var h = '<div class="ci"><div class="ci-h"><div><h3>'+esc(L.headline||'Continuous improvement: agents that get better the longer they run')+'</h3><p>'+esc(L.intro||'')+'</p></div><button class="btn primary sm" data-ig="opt">'+lg('foundry','sm')+' Open '+esc(L.slug||a.name)+' in Foundry</button></div>';
  h += '<div class="ci-g"><div class="ci-ring" data-ci="ring" id="ciring">'+igRing(L.stages, -1)+'</div><div class="ci-st">'+L.stages.map(function(s, n){ return '<div class="ci-s" data-ci="'+esc(s.k)+'"><div class="ci-sh"><span>'+(n+1)+'</span><b>'+esc(s.title)+'</b><em>'+esc(s.tag||'')+'</em></div><p>'+esc(s.desc||'')+'</p><div class="ci-caps">'+(s.caps||[]).map(function(c){ return '<i>'+esc(c)+'</i>'; }).join('')+'</div>'+(s.demo?'<div class="ci-demo"><b>In this demo</b>'+esc(s.demo)+'</div>':'')+'</div>'; }).join('')+'</div></div>';
  h += '<div class="ci-b"><div class="ci-box" data-ci="ladder"><h4>'+IGI.loop+' Improve progressively</h4><ol class="ci-lad">'+(L.ladder||[]).map(function(r, n){ return '<li><span>'+(n+1)+'</span><div><b>'+esc(r.title)+'</b><em>'+esc(r.desc||'')+'</em></div></li>'; }).join('')+'</ol></div>'+
    '<div class="ci-box" data-ci="signals"><h4>'+IGI.bolt+' Signals that feed the loop</h4><div class="ci-sig">'+(L.signals||[]).map(function(x){ return '<i>'+esc(x)+'</i>'; }).join('')+'</div></div>'+
    '<div class="ci-box" data-ci="control"><h4>'+IGI.check+' You decide what ships</h4><ul>'+(L.control||[]).map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul></div></div>';
  h += '<div class="ci-res" data-ci="result"><span class="ci-rl">'+lg('foundry','sm')+esc(a.name)+' · version '+esc(L.version||'6')+' → '+esc(L.nextVersion||'7')+'</span>'+[['Quality score', b.score.toFixed(2), w.score.toFixed(2)], ['Latency (median)', igSec(b.latency), igSec(w.latency)], ['Cost per successful case', igU(b.perSuccess), igU(w.perSuccess)]].map(function(x){ return '<span class="ci-rv"><em>'+esc(x[0])+'</em><s>'+esc(x[1])+'</s>→<b>'+esc(x[2])+'</b></span>'; }).join('')+'</div>';
  $('#archb').innerHTML = h+'<p class="concept">'+esc(L.note||'Conceptual view of a simulated experience: evaluations, insights, optimization and validation in Microsoft Foundry, with illustrative values.')+'</p></div>'; igBind($('#archb')); if (typeof igCi7==='function') igCi7(); igImproveLight(); }
function igImproveLight(){ var L = IG.loop, st = (L.steps||[])[S.archStep], on = st ? (st.light||[st.k]) : null, si = -1;
  if (st) L.stages.forEach(function(s, n){ if (s.k===st.k) si = n; });
  var rg = $('#ciring'); if (rg) rg.innerHTML = igRing(L.stages, st ? (si>=0 ? si : L.stages.length) : -1);
  $$('#archb [data-ci]').forEach(function(el){ var k = el.getAttribute('data-ci'); if (k==='ring'){ el.classList.remove('dim'); return; } el.classList.toggle('dim', !!on && on.indexOf(k)<0); el.classList.toggle('lit', !!on && on.indexOf(k)>=0); }); }

/* ---------- the agent's page in Microsoft Foundry: traces, evaluation, insights, optimize, monitor ---------- */
var FPT = [['playground','Playground'],['details','Details'],['traces','Traces'],['insights','Insights'],['monitor','Monitor'],['evaluation','Evaluation'],['optimize','Optimize']];
var FPORDER = ['traces','evaluation','insights','optimize','monitor','details'];
var FPSTAGE = {traces:'establish', evaluation:'establish', insights:'identify', optimize:'optimize', monitor:'validate', details:'optimize'};
var FPTAB = {establish:'evaluation', identify:'insights', optimize:'optimize', validate:'monitor'};
function igLoop(n){ var L = IG && IG.loop; if (!L || !L.stages[n]) return; if (!$('#opt').classList.contains('on')){ IGX.pt = FPTAB[L.stages[n].k]; return openOpt(); } igPortal(FPTAB[L.stages[n].k]); }
function fpSearch(t){ return '<span class="fp-sr">'+igSvg('<circle cx="9" cy="9" r="5.5"/><path d="M13 13l4 4"/>', 14)+esc(t)+'</span>'; }
function fpFb(f){ return f==='up' ? '<span class="fp-fb up">'+IGTU+'</span>' : (f==='down' ? '<span class="fp-fb dn">'+IGTU+'</span>' : '<span class="mut">—</span>'); }
function fpBar(v){ if (v==null) return '—'; var p = Math.round(Math.min(1, +v)*100); return '<span class="fp-bar"><i style="width:'+p+'%"></i></span><b class="fp-bv">'+(+v).toFixed(2)+'</b>'; }
function igSpark(t, cls){ t = t||[]; var mx = Math.max.apply(null, t.concat([1])), W = 600, H = cls ? 40 : 56, bw = W/Math.max(1, t.length); return '<svg viewBox="0 0 '+W+' '+H+'" class="ig-spk'+(cls?' '+cls:'')+'" preserveAspectRatio="none" aria-hidden="true">'+t.map(function(v, i){ var hh = Math.max(2, v/mx*(H-4)); return '<rect x="'+(i*bw+1).toFixed(1)+'" y="'+(H-hh).toFixed(1)+'" width="'+(bw-2).toFixed(1)+'" height="'+hh.toFixed(1)+'" rx="2" class="'+(i===t.length-1?'last':'')+'"/>'; }).join('')+'</svg>'; }
function igCurve(C){ var W = 1000, H = 170, L = 40, B = 26, T = 14, R2 = 16, n = C.length + 2, mn = 0.6, mx = 1.0; function x(i){ return L + i*(W-L-R2)/(n-1); } function y(v){ return H-B - (v-mn)/(mx-mn)*(H-B-T); }
  var g = '<svg viewBox="0 0 '+W+' '+H+'" class="ig-curve" role="img" aria-label="Quality score by version">'; [0.6,0.7,0.8,0.9,1.0].forEach(function(v){ g += '<line x1="'+L+'" x2="'+(W-R2)+'" y1="'+y(v)+'" y2="'+y(v)+'" class="gl"/><text x="'+(L-6)+'" y="'+(y(v)+4)+'" text-anchor="end">'+v.toFixed(1)+'</text>'; });
  g += '<polyline points="'+C.map(function(c, i){ return x(i)+','+y(c.v); }).join(' ')+'" class="ln"/>';
  var last = C[C.length-1]; g += '<polyline points="'+x(C.length-1)+','+y(last.v)+' '+x(C.length)+','+y(last.v+0.01)+' '+x(C.length+1)+','+y(last.v+0.015)+'" class="ln proj"/><text x="'+(x(C.length+1)-2)+'" y="'+(y(last.v+0.015)-10)+'" text-anchor="end" class="ann">If gains level off, train</text>';
  C.forEach(function(c, i){ g += '<circle cx="'+x(i)+'" cy="'+y(c.v)+'" r="4.5" class="'+(i===C.length-1?'pt now':'pt')+'"/><text x="'+x(i)+'" y="'+(H-8)+'" text-anchor="middle">'+esc(c.l)+'</text>'; });
  return g + '</svg>'; }
function openOpt(){ if (!IG || !IG.loop) return openOptX(); var L = IG.loop, a = agent(D.optimizer.agentId)||AG[0];
  if (!S.optState) S.optState = {evaluated:0, running:false, promoted:false};
  $('#opth').innerHTML = '<div class="fp-hd">'+lg('foundry','sm')+'<b>Microsoft Foundry</b><span class="fp-cr">'+esc(L.project||(D.meta.customerShort||D.meta.customer))+'</span><span class="fp-cr">Agents</span><span class="fp-sim">Simulated Foundry experience · illustrative values</span></div><button class="x" data-close="opt" aria-label="Close">×</button>';
  $('#optb').innerHTML = '<div class="fp"><div class="fp-top"><h2>'+esc(L.slug||a.name)+'</h2><span class="fp-okc" title="Healthy">'+IGI.check+'</span><span class="fp-v" id="fpver"></span>'+rtChip(a.runtime)+' '+mdChip(a.model)+'<span class="sp"></span><div class="fp-loop" id="fploop"></div></div><nav class="fp-tabs" role="tablist" id="fptabs"></nav><div class="fp-body" id="fpb"></div><div class="fp-foot"><div class="fp-cap" id="fpcap"></div><button class="btn sm" id="fpBack">Back</button><button class="btn sm primary" id="fpNext">Next</button></div></div>';
  $('#fpBack').onclick = function(){ igPortalMove(-1); }; $('#fpNext').onclick = function(){ igPortalMove(1); };
  showModal('opt'); igPortal(IGX.pt || L.startTab || 'insights'); }
function igPortal(t){ var L = IG.loop; if (!$('#fptabs')) return; IGX.pt = t; var stg = FPSTAGE[t], pro = S.optState && S.optState.promoted;
  $('#fptabs').innerHTML = FPT.map(function(x){ var dis = x[0]==='playground'; return '<button role="tab" data-fpt="'+x[0]+'" class="'+(x[0]===t?'on':'')+'"'+(dis?' disabled title="Not used in this demo"':'')+' aria-selected="'+(x[0]===t)+'">'+esc(x[1])+'</button>'; }).join('');
  $$('#fptabs [data-fpt]').forEach(function(b){ b.onclick = function(){ igPortal(b.getAttribute('data-fpt')); }; });
  $('#fploop').innerHTML = '<span class="fp-ll">'+IGI.loop+'Continuous improvement</span>'+L.stages.map(function(s, n){ return '<button data-fps="'+esc(s.k)+'" class="'+(s.k===stg?'on':'')+'"><span>'+(n+1)+'</span>'+esc(s.title)+'</button>'; }).join('<i>›</i>');
  $$('#fploop [data-fps]').forEach(function(b){ b.onclick = function(){ igPortal(FPTAB[b.getAttribute('data-fps')]); }; });
  $('#fpver').textContent = 'Version '+(pro ? (L.nextVersion||'7') : (L.version||'6'));
  var fn = {traces:fpTraces, evaluation:fpEval, insights:fpInsights, optimize:fpOptimize, monitor:fpMonitor, details:fpDetails}[t] || fpInsights;
  $('#fpb').innerHTML = fn(); $('#fpb').scrollTop = 0; fpBind(); if (typeof igFp7==='function') igFp7(t);
  var cap = (L.captions||{})[t]; $('#fpcap').innerHTML = cap ? '<b>'+esc(cap[0])+'</b> '+esc(cap[1]) : '';
  var k = FPORDER.indexOf(t); $('#fpBack').disabled = k<=0; $('#fpNext').textContent = k>=FPORDER.length-1 ? 'Back to the start' : 'Next: '+FPT.filter(function(x){ return x[0]===FPORDER[k+1]; })[0][1];
  if (t==='optimize') fpOptDraw(); }
function igPortalMove(d){ var k = FPORDER.indexOf(IGX.pt); k = k<0 ? 0 : k+d; if (k>=FPORDER.length) k = 0; if (k<0) k = 0; igPortal(FPORDER[k]); }
function fpTraces(){ var T = IG.loop.traces||{}, rows = T.rows||[], A = T.trace||{}, done = IGX.ann;
  return '<div class="fp-two"><div class="fp-main"><div class="fp-tools">'+fpSearch('Search traces')+'<span class="fp-f">Last 30 days ▾</span><span class="fp-f">Has feedback ▾</span></div><table class="fp-t"><thead><tr><th>Trace ID</th><th>Request</th><th>Duration</th><th>Tokens</th><th>Feedback</th><th>Annotation</th></tr></thead><tbody>'+rows.map(function(r, i){ return '<tr class="'+(i===0?'sel':'')+'"><td><code>'+esc(r.id)+'</code></td><td>'+esc(r.req)+'</td><td>'+esc(r.dur)+'</td><td>'+esc(r.tok)+'</td><td>'+fpFb(r.fb)+'</td><td>'+(i===0 && done ? '<span class="fp-ok2">'+IGI.check+'Annotated</span>' : esc(r.ann||'—'))+'</td></tr>'; }).join('')+'</tbody></table>'+(T.note?'<div class="fp-note">'+esc(T.note)+'</div>':'')+'</div>'+
    '<aside class="fp-side"><h4>Annotate trace <code>'+esc((rows[0]||{}).id||'')+'</code></h4><div class="fp-q"><span>Asked</span>'+esc(A.asked||'')+'</div><div class="fp-q"><span>Agent answered</span>'+esc(A.answer||'')+'</div><div class="fp-stars" aria-label="Rated '+(A.rating||0)+' of 5">'+[1,2,3,4,5].map(function(k){ return '<i class="'+(k<=(A.rating||0)?'on':'')+'">★</i>'; }).join('')+'</div><div class="fp-tags">'+(A.tags||[]).map(function(x){ return '<span>'+esc(x)+'</span>'; }).join('')+'</div><div class="fp-q"><span>'+esc(A.by||'Expert')+'</span>'+esc(A.comment||'')+'</div><div class="fp-q exp"><span>What the agent should have done</span>'+esc(A.expected||'')+'</div>'+(done?'<div class="fp-done">'+IGI.check+'<span>'+esc(T.added||'Added to the evaluation dataset. Foundry generated a rubric for this case.')+'</span></div>':'<button class="btn primary sm" id="fpAnn">Add to evaluation dataset</button>')+'</aside></div>'; }
function fpEval(){ var V = IG.loop.evaluation||{}, G = V.golden||{}, La = V.last||{};
  return '<div class="fp-two"><div class="fp-main"><h4 class="fp-h4">Evaluators <em>automated tests that score every version against your standard</em></h4><table class="fp-t"><thead><tr><th>Evaluator</th><th>Type</th><th>What it checks</th><th>Version '+esc(IG.loop.version||'6')+'</th></tr></thead><tbody>'+(V.evaluators||[]).map(function(e){ return '<tr><td><b>'+esc(e.name)+'</b></td><td><span class="fp-k'+(e.kind==='Rubric'?' rub':'')+'">'+esc(e.kind)+'</span></td><td>'+esc(e.desc||'')+'</td><td class="fp-sc">'+fpBar(e.score)+'</td></tr>'; }).join('')+'</tbody></table>'+(V.note?'<div class="fp-note">'+esc(V.note)+'</div>':'')+'</div>'+
    '<aside class="fp-side"><h4>Datasets</h4><div class="fp-ds gold"><b>'+IGL+esc(G.name||'Golden dataset')+'</b><span>'+esc(G.meta||'')+'</span><em>'+esc(G.note||'The answer key: every new version has to beat it.')+'</em></div><div class="fp-ds"><b>'+esc(V.dataset||'Evaluation dataset from annotated traces')+'</b><span>'+esc((IGX.ann && V.datasetMetaAfter) ? V.datasetMetaAfter : (V.datasetMeta||''))+'</span></div><h4>Latest evaluation</h4><div class="fp-last"><b>'+esc(La.score||'')+'</b><span>'+esc(La.text||'')+'</span></div></aside></div>'; }
function fpInsights(){ var I = IG.loop.insights||{};
  return '<div class="fp-in"><div class="fp-ks">'+(I.stats||[]).map(function(x){ return '<div class="fp-kp"><b>'+esc(x.v)+'</b><span>'+esc(x.l)+'</span></div>'; }).join('')+'</div>'+(I.trend?'<div class="fp-trd"><div class="ig-evh">'+esc(I.trendTitle||'')+'</div>'+igSpark(I.trend)+'</div>':'')+
    '<div class="fp-cls">'+(I.clusters||[]).map(function(c, n){ return '<div class="fp-cl'+(c.send?' hot':'')+'"><div class="fp-clh"><b>'+esc(c.title)+'</b><span class="fp-share">'+esc(c.share)+'</span></div><div class="fp-clr"><span>Likely cause</span>'+esc(c.cause)+'</div><div class="fp-clr"><span>Evidence</span>'+esc(c.evidence)+'</div><div class="fp-clf">'+(c.send ? (IGX.sent ? '<span class="fp-ok2">'+IGI.check+'Sent to Agent Optimizer</span><button class="btn sm" data-fpgo="optimize">See the run</button>' : '<button class="btn primary sm" data-fpsend="'+n+'">Send to Agent Optimizer</button>') : esc(c.next||''))+'</div></div>'; }).join('')+'</div></div>'; }
function fpOptimize(){ var L = IG.loop, R = IGX.run, st = S.optState||{}, C = D.optimizer.candidates, done = st.evaluated>=C.length && !st.running, bw = igBW(), b = bw.b, w = bw.w, rows = '';
  if (R){ var status = R.state==='queued' ? '<span class="fp-st q">'+IGC+'Queued</span>' : (!done ? '<span class="fp-st r"><span class="spin"></span>Running · candidate '+Math.min(st.evaluated+1, C.length)+' of '+C.length+'</span>' : '<span class="fp-st ok">'+IGI.check+'Succeeded</span>');
    rows += '<tr class="new"><td><a>'+esc(R.id)+'</a></td><td><span class="fp-k">'+esc(R.strategy)+'</span></td><td>'+esc(R.source)+'</td><td>'+status+'</td><td>'+(done?esc(w.name):'—')+'</td><td>'+(done?b.score.toFixed(2)+' → <b>'+w.score.toFixed(2)+'</b>':'—')+'</td><td>'+(done?igU(b.perSuccess)+' → <b>'+igU(w.perSuccess)+'</b>':'—')+'</td><td>'+(done?(st.promoted?'<span class="fp-pr">Promoted · version '+esc(L.nextVersion||'7')+'</span>':'Ready to promote'):'Just now')+'</td></tr>'; }
  rows += (L.runs||[]).map(function(r){ return '<tr><td><a>'+esc(r.id)+'</a></td><td><span class="fp-k">'+esc(r.strategy)+'</span></td><td>'+esc(r.source)+'</td><td><span class="fp-st ok">'+IGI.check+'Succeeded</span></td><td>'+esc(r.best)+'</td><td>'+esc(r.quality)+'</td><td>'+esc(r.cost)+'</td><td>'+esc(r.result)+'</td></tr>'; }).join('');
  var h = '<div class="fp-op"><div class="fp-tools">'+fpSearch('Search runs')+'<span class="fp-f">Status ▾</span><span class="fp-f">Strategy ▾</span><span class="sp"></span><button class="btn sm" id="optRun">+ New optimization run</button><button class="btn sm primary" id="optPro" disabled>Promote</button></div>';
  h += '<table class="fp-t fp-runs"><thead><tr><th>Run ID</th><th>Strategy</th><th>Source</th><th>Status</th><th>Best candidate</th><th>Quality score</th><th>Cost per successful case</th><th>Result</th></tr></thead><tbody>'+rows+'</tbody></table>';
  h += R ? '<div class="fp-rd"><div class="fp-rdh"><b>Run '+esc(R.id)+'</b><span>'+esc(R.strategy)+' · '+C.length+' candidates, each tested against the golden dataset ('+esc(D.optimizer.dataset.cases)+' cases)</span></div><div class="optm"><div class="chartbox" id="chart"></div><table class="ct"><thead><tr><th>Candidate</th><th>Change</th><th>Model</th><th>Quality score</th><th>Relative cost per 1,000 runs</th><th>Status</th></tr></thead><tbody id="ctb"></tbody></table><div class="resb" id="resb"></div></div></div>'
    : '<div class="fp-empty">'+IGI.spark+'<div><b>'+esc(L.emptyTitle||'Start from an insight, or run a new optimization')+'</b><span>'+esc(L.emptyText||'Agent Optimizer proposes changes to instructions, skills and model choice, tests each one against your evaluations and recommends the strongest. Nothing changes in production until you promote it.')+'</span></div><button class="btn sm" data-fpgo="insights">Open Insights</button></div>';
  return h+'</div>'; }
function fpOptDraw(){ var st = S.optState||{}, C = D.optimizer.candidates; if ($('#chart') && $('#ctb')){ drawOptX(); igOptCols(); }
  var r = $('#optRun'), p = $('#optPro'); if (r) r.disabled = !!st.running || st.evaluated>=C.length || !!(IGX.run && IGX.run.state==='queued'); if (p) p.disabled = !(st.evaluated>=C.length && !st.running) || !!st.promoted; }
function igOptCols(){ var O = D.optimizer, st = S.optState||{}, tr = $('#optb table.ct thead tr'); if (!tr) return;
  if (!tr.querySelector('.ig-th')){ tr.lastElementChild.insertAdjacentHTML('beforebegin', '<th class="ig-th">Latency (median)</th><th class="ig-th">Cost per successful case</th>'); }
  $$('#ctb tr').forEach(function(r, i){ var c = O.candidates[i], dn = i < st.evaluated; if (!c || r.querySelector('.ig-td')) return; r.lastElementChild.insertAdjacentHTML('beforebegin', '<td class="ig-td">'+(dn?igSec(c.latency):'—')+'</td><td class="ig-td">'+(dn?igU(c.perSuccess):'—')+'</td>'); }); }
function drawOpt(){ if (!IG || !IG.loop) return drawOptX(); if (!$('#fpb')) return;
  if (IGX.pt==='optimize'){ var bd = $('#fpb'), y = bd.scrollTop; bd.innerHTML = fpOptimize(); bd.scrollTop = y; fpBind(); fpOptDraw(); }
  else if (IGX.pt==='monitor' || IGX.pt==='details'){ igPortal(IGX.pt); }
  var v = $('#fpver'); if (v) v.textContent = 'Version '+(S.optState && S.optState.promoted ? (IG.loop.nextVersion||'7') : (IG.loop.version||'6')); }
async function igRunStart(fromInsight){ var L = IG.loop, st = S.optState||(S.optState = {evaluated:0, running:false, promoted:false}), nr = L.newRun||{};
  if (st.running || st.evaluated>=D.optimizer.candidates.length || (IGX.run && IGX.run.state==='queued')) return;
  IGX.run = {id:nr.id||'opt_8c41f2b7e6d94a0b9e3a7c15', strategy: fromInsight ? (nr.insightStrategy||'Fix an insight') : (nr.strategy||'Improve quality'), source: fromInsight ? (nr.insightSource||'Insights') : (nr.source||'Manual'), state:'queued'};
  if (IGX.pt!=='optimize') igPortal('optimize'); else drawOpt();
  await new Promise(function(r){ setTimeout(r, S.skip ? 20 : Math.round(1300/igSpd())); });
  IGX.run.state = 'running'; await runOpt(); IGX.run.state = 'done'; drawOpt(); }
function fpMonitor(){ var L = IG.loop, M = L.monitor||{}, st = S.optState||{}, C = D.optimizer.candidates, done = st.evaluated>=C.length && !st.running, pro = !!st.promoted, bw = igBW(), b = bw.b, w = bw.w;
  var rows = [['Quality score', b.score.toFixed(2), w.score.toFixed(2)], ['Latency (median)', igSec(b.latency), igSec(w.latency)], ['Cost per successful case', igU(b.perSuccess), igU(w.perSuccess)], ['Safety rubric', b.safety||'Pass', w.safety||'Pass']];
  var h = '<div class="fp-mo"><div class="fp-cmp"><div class="fp-cmh"><b>Version '+esc(L.version||'6')+' compared with '+(done ? esc(w.name)+' (version '+esc(L.nextVersion||'7')+')' : 'the next candidate')+'</b>'+(pro?'<span class="fp-ok2">'+IGI.check+'Promoted</span>':(done?'<span class="fp-wait">Waiting for the team to promote it</span>':'<span class="fp-wait">No candidate yet</span>'))+'</div>';
  if (done) h += '<table class="fp-t"><thead><tr><th></th><th>Version '+esc(L.version||'6')+'</th><th>'+esc(w.name)+'</th></tr></thead><tbody>'+rows.map(function(r){ return '<tr><td>'+esc(r[0])+'</td><td>'+esc(r[1])+'</td><td><b>'+esc(r[2])+'</b></td></tr>'; }).join('')+'</tbody></table><div class="fp-sig">'+IGI.check+'<span>'+esc(M.significance||'')+'</span></div><div class="fp-gate">'+lg('github','sm')+'<span>'+esc(M.gate||'')+'</span></div>'+(pro?'':'<button class="btn primary sm" data-fpgo="optimize">Promote in Optimize</button>');
  else h += '<div class="fp-empty">'+IGI.loop+'<div><b>Nothing to compare yet</b><span>Send an insight to Agent Optimizer, or start a run, and the best candidate is compared here with the version in production.</span></div><button class="btn sm" data-fpgo="insights">Open Insights</button></div>';
  h += '</div><div class="fp-tiles">'+(M.tiles||[]).map(function(t){ return '<div class="fp-tile"><span>'+esc(t.l)+'</span><b>'+esc(pro && t.after ? t.after : t.v)+'</b>'+igSpark(pro && t.trendAfter ? t.trendAfter : (t.trend||[]), 'sm')+'<em>'+esc(pro && t.noteAfter ? t.noteAfter : (t.note||''))+'</em></div>'; }).join('')+'</div>';
  h += '<div class="fp-ce"><div><h4>'+IGI.loop+' Continuous evaluation</h4><p>'+esc(M.continuous||'')+'</p></div><div><h4>'+IGI.bolt+' Alerts and scans</h4><ul>'+(M.alerts||[]).map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul></div></div>';
  return h + '<div class="fp-base'+(pro?' on':'')+'">'+IGI.loop+'<span>'+esc(pro ? (M.baselineAfter||'') : (M.baseline||''))+'</span></div></div>'; }
function fpDetails(){ var L = IG.loop, Dd = L.details||{}, st = S.optState||{};
  var vers = (Dd.versions||[]).map(function(v, k){ var on = v.next && st.promoted; return (k?'<span class="ig-la">→</span>':'')+'<div class="ig-vr'+(on?' on':'')+(v.next && !st.promoted?' cand':'')+'"><b>'+esc(v.v)+'</b><span>'+esc(v.s)+'</span><em>'+esc(v.next ? (st.promoted ? 'Promoted · the new baseline' : 'Candidate, waiting for approval') : v.note)+'</em></div>'; }).join('');
  return '<div class="fp-de"><div class="fp-dg"><div class="fp-dk"><h4>Agent</h4><dl>'+(Dd.facts||[]).map(function(f){ return '<dt>'+esc(f[0])+'</dt><dd>'+esc(f[1])+'</dd>'; }).join('')+'</dl></div><div class="fp-dv"><h4>Version history</h4><div class="ig-vrs">'+vers+'</div></div></div>'+
    '<div class="fp-lad"><h4>'+IGI.loop+' Improve progressively</h4><div class="fp-lg">'+(L.ladder||[]).map(function(r, n){ return '<div class="fp-ld"><span>'+(n+1)+'</span><b>'+esc(r.title)+'</b><em>'+esc(r.desc||'')+'</em></div>'; }).join('<i class="fp-la">→</i>')+'</div>'+(Dd.curve?'<div class="ig-cw2"><div class="ig-evh">'+esc(Dd.curveTitle||'')+'</div>'+igCurve(Dd.curve)+'</div>':'')+(Dd.now?'<div class="ig-now">'+IGI.check+'<span>'+esc(Dd.now)+'</span></div>':'')+'</div></div>'; }
function fpBind(){ var a = $('#fpAnn'); if (a) a.onclick = function(){ IGX.ann = true; igPortal('traces'); };
  $$('#fpb [data-fpsend]').forEach(function(b){ b.onclick = function(){ IGX.sent = true; igRunStart(true); }; });
  $$('#fpb [data-fpgo]').forEach(function(b){ b.onclick = function(){ igPortal(b.getAttribute('data-fpgo')); }; });
  var r = $('#optRun'); if (r) r.onclick = function(){ igRunStart(false); };
  var p = $('#optPro'); if (p) p.onclick = function(){ promote(); var cap = $('#fpcap'), M = (IG.loop.monitor||{}); if (cap) cap.innerHTML = '<b>Promoted.</b> '+esc(M.promotedNote||'The team approved it. Open Monitor to see it validated in production.'); }; }

/* ---------- boot additions ---------- */
function igBoot2(){ if (!IG) return;
  if (IG.loop && typeof ARCH_TABS!=='undefined' && !ARCH_TABS.some(function(t){ return t.k==='improve'; })){ var hi = -1; ARCH_TABS.forEach(function(t, i){ if (t.k==='harness') hi = i; }); ARCH_TABS.splice(hi>=0 ? hi+1 : ARCH_TABS.length, 0, {k:'improve', l:'Continuous improvement'}); }
  S.wfMode = S.wfMode || 'before'; S.fbView = S.fbView || 'before';
  if (IG.estate && typeof ARCH_TABS!=='undefined') ARCH_TABS.forEach(function(t){ if (t.k==='fabric') t.l = 'Fabric IQ · from your data to meaning'; });
 }

/* Microsoft IQ preview: reasoning in the console, the Copilot knowledge bubble,
   OneLake before and after, how the ontology is used, and how each agent reaches it. */
var IGW = igSvg('<path d="M10 3.2l7.3 12.8H2.7z"/><path d="M10 8.3v3.4"/><circle cx="10" cy="13.9" r=".45" fill="currentColor"/>', 13);
var IGG = igSvg('<circle cx="10" cy="10" r="2.6"/><path d="M10 2.8v2.1M10 15.1v2.1M2.8 10h2.1M15.1 10h2.1M4.9 4.9l1.5 1.5M13.6 13.6l1.5 1.5M4.9 15.1l1.5-1.5M13.6 6.4l1.5-1.5"/>', 14);
var IGUP = igSvg('<path d="M10 16V4M5.5 8.5L10 4l4.5 4.5"/>', 14);

/* ---------- Console: each agent reasons step by step, then folds it into one line that says what it did ---------- */
function igRs(){ var run = R(); if (!run.rs) run.rs = {seen:{}, shut:{}, open:{}}; return run.rs; }
function igRsCur(a){ var L = agLines(a), k = L.indexOf((R().agentLine||{})[a.id]); return k<0 ? 0 : k; }
function igRsDur(a){ var m = agMin(a); if (m<1) return Math.round(m*60)+' s'; var w = Math.floor(m), s = Math.round((m-w)*60); return w+' min'+(s ? ' '+s+' s' : ''); }
function igRsDid(a){ if (a.did) return a.did; if (a.workProduct) return a.workProduct.title+': '+((a.workProduct.lines||[])[0]||''); var F = a.findings||[]; return F.length ? F[F.length-1].text : ''; }
function igRsList(a, upto, live){ var L = agLines(a), T = a.reasoning||[], rs = igRs(), seen = rs.seen[a.id]==null ? -1 : rs.seen[a.id];
  var h = '<ol class="rs-l">'+L.slice(0, upto+1).map(function(l, k){ var cur = live && k===upto, fx = live && k>seen;
    return '<li class="'+(cur?'cur':'dn')+(fx?' fx':'')+'"><span class="rs-i">'+(cur?'<i class="rs-sp"></i>':IGI.check)+'</span><div><b>'+esc(l)+'</b>'+(T[k]?'<p>'+esc(T[k])+'</p>':'')+'</div></li>'; }).join('')+'</ol>';
  if (live) rs.seen[a.id] = Math.max(seen, upto); return h; }
function igRsTools(a){ return (a.tools||[]).length ? '<div class="rs-t"><span>Tools</span>'+a.tools.map(function(t){ return '<i>'+esc(t)+'</i>'; }).join('')+'</div>' : ''; }
var RS_FOLD = 1100;
function igRsHTML(a){ if (typeof igRxHTML==='function') return igRxHTML(a); var st = R().agentState[a.id], n = agLines(a).length; if ((st!=='run' && st!=='done') || !n) return '';
  if (st==='run'){ var k = igRsCur(a); return '<div class="rs live" id="rsn-'+esc(a.id)+'"'+NEWA+'><div class="rs-h"><span class="rs-pl"></span><b>Reasoning</b><span class="rs-c">Step '+(k+1)+' of '+n+'</span></div>'+igRsList(a, k, true)+igRsTools(a)+'</div>'; }
  var rs = igRs(), open = !!rs.open[a.id], live = rs.seen[a.id]!=null && !S.skip, now = Date.now();
  if (live && !rs.shut[a.id]) rs.shut[a.id] = now; var gone = live ? now - (rs.shut[a.id]||0) : RS_FOLD, fold = !open && live && gone < RS_FOLD;
  return '<div class="rs done'+(open?' open':'')+(fold?' fold':'')+'" id="rsn-'+esc(a.id)+'"'+NEWA+(fold?' style="--rsd:-'+gone+'ms"':'')+'><button type="button" class="rs-sum" data-rsn="'+esc(a.id)+'" aria-expanded="'+open+'"><span class="rs-ic">'+IGI.spark+'</span><span class="rs-tx"><em>What it did · '+n+' reasoning step'+(n===1?'':'s')+' · '+esc(igRsDur(a))+'</em><b>'+esc(igRsDid(a))+'</b></span><span class="rs-cv">'+(open?'Hide':'Show')+' reasoning</span></button><div class="rs-b">'+igRsList(a, n-1, false)+igRsTools(a)+'</div></div>'; }
function igRsCard(a, h){ if (!IG) return h; if (typeof igRxCard==='function') return igRxCard(a, h); var rs = igRsHTML(a); if (!rs) return h;
  h = h.replace(/<div class="tools">[^<]*<\/div>/, '').replace('<ul class="finds">', rs+'<ul class="finds">');
  return h.replace('<div class="acard', '<div class="acard rsc'); }
function updLine(a){ updLineX(a); if (!IG) return; var el = $('#rsn-'+a.id); if (el && R().agentState[a.id]==='run') el.outerHTML = igRsHTML(a); }
function igRsToggle(id){ var rs = igRs(), a = agent(id), el = $('#rsn-'+id); rs.open[id] = !rs.open[id]; rs.shut[id] = 1; if (a && el) el.outerHTML = igRsHTML(a); }

/* ---------- Microsoft Copilot: the first Power BI answer explains itself in a bubble that appears, then goes ---------- */
function pbiCalloutHTML(t){ return IG ? '' : pbiCalloutHTMLX(t); }
function bindTurn(i){ bindTurnX(i); if (!IG || !S.m365) return; var t = (D.m365.turns||[])[i]; if (!isData(t) || !t.pbi) return;
  S.m365.kb = S.m365.kb || {}; if (S.m365.kb[i]) return; S.m365.kb[i] = 1; igKbPill(i);
  if (S.skip){ igKbPillOn(); return; } setTimeout(function(){ if (S.m365 && $('#ans'+i)) igKbShow(i, true); }, Math.round(700/igSpd())); }
function igKbPill(i){ var top = $('#cop .ctop'); if (!top || $('#igkbp')) return; var b = document.createElement('button'); b.type = 'button'; b.className = 'ig-kbp'; b.id = 'igkbp'; b.setAttribute('data-ignew', '1');
  b.innerHTML = lg('powerbi','sm')+'<span>'+esc((IG.kb||{}).pill||'Talk to your data')+'</span>'; b.title = 'How Copilot answered from your Power BI data';
  b.onclick = function(){ if ($('#igkb')) igKbHide(); else igKbShow(i, false); }; top.insertBefore(b, $('#mlab')||null); }
function igKbPillOn(){ var p = $('#igkbp'); if (p) p.classList.add('show'); }
function igKbShow(i, auto){ var t = (D.m365.turns||[])[i], cm = $('#cop .cmain'); if (!t || !cm) return; igKbHide(true);
  var K = IG.kb||{}, el = document.createElement('div'); el.className = 'ig-kb'+(auto?' auto':''); el.id = 'igkb'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite'); el.setAttribute('data-ignew', '1');
  el.innerHTML = '<div class="ig-kbk">'+lg('powerbi','sm')+'<span class="ig-kbl">'+esc(K.kicker||'Knowledge · how this answer was made')+'</span><button type="button" class="ig-kbx" aria-label="Close">×</button></div>'+pbiCalloutHTMLX(t).replace(' data-tour="m365pbi"', '')+
    '<div class="ig-kbf">'+(auto?'<span class="ig-kbt"><i></i></span>':'<span class="sp"></span>')+'<button type="button" class="btn sm primary" data-kbok>Got it</button></div>';
  cm.appendChild(el);
  var cb = cm.getBoundingClientRect(), v = $('#ans'+i+' .pbiv') || $('#ans'+i), vb = v ? v.getBoundingClientRect() : null, w = Math.round(Math.min(440, Math.max(320, cb.width*0.34)));
  var side = !!vb && (cb.right - vb.right - 40) >= w, left = side ? vb.right - cb.left + 24 : cb.width - w - 22;
  el.style.width = w+'px'; el.style.left = Math.max(12, left)+'px';
  var top = vb ? vb.top - cb.top + 6 : 70; top = Math.max(62, Math.min(top, cb.height - el.offsetHeight - 96)); el.style.top = top+'px'; el.classList.toggle('side', side);
  var bar = el.querySelector('.ig-kbt i'); if (bar){ bar.style.animationDuration = Math.round((K.seconds||14)*1000/(S.pace||1))+'ms'; bar.addEventListener('animationend', function(){ if (el.id==='igkb') igKbHide(); }); }
  el.querySelector('[data-kbok]').onclick = function(){ igKbHide(); }; el.querySelector('.ig-kbx').onclick = function(){ igKbHide(); };
  $$('#ans'+i+' .cvf, #mt'+i+' .msum').forEach(function(x){ x.classList.add('ig-kbglow'); });
  requestAnimationFrame(function(){ el.classList.add('on'); }); var p = $('#igkbp'); if (p){ p.classList.add('show'); p.classList.add('act'); } }
function igKbHide(now){ var el = $('#igkb'); $$('.ig-kbglow').forEach(function(x){ x.classList.remove('ig-kbglow'); }); var p = $('#igkbp'); if (p) p.classList.remove('act');
  if (!el) return; el.removeAttribute('id'); if (p) p.classList.add('show'); if (now){ el.remove(); return; } el.classList.remove('on'); el.classList.add('off'); setTimeout(function(){ if (el.parentNode) el.remove(); }, 320); }

/* ---------- Fabric IQ: how the ontology is used, and how each agent reaches it ---------- */
function igOntoUseHTML(){ var U = IG.ontoUse; if (!U) return '';
  return '<div class="ffh">'+esc(U.title||'How the ontology is used')+'</div>'+(U.intro?'<p class="ou-i">'+esc(U.intro)+'</p>':'')+'<div class="ou">'+(U.rows||[]).map(function(r){ return '<div class="ou-r" data-ou="'+(U.rows.indexOf(r))+'"'+NEWA+'>'+lg(r.k||lgFor(r.name),'sm')+'<div><div class="ou-t"><b>'+esc(r.name)+'</b><span class="ou-v">'+esc(r.via||'')+'</span>'+(r.status?'<span class="ou-s">'+esc(r.status)+'</span>':'')+'</div><p>'+esc(r.d||'')+'</p></div></div>'; }).join('')+'</div>'; }
function igOntoHub(){ var U = IG.ontoUse, Rw = (U && U.rows) || []; if (!Rw.length) return ''; var n = Rw.length;
  var pts = Rw.map(function(r, k){ var an = -Math.PI/2 + k*2*Math.PI/n; return {x:50 + 39*Math.cos(an), y:50 + 37*Math.sin(an)}; });
  var svg = '<svg class="ou-hs" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'+pts.map(function(p, k){ return '<line x1="50" y1="50" x2="'+p.x.toFixed(1)+'" y2="'+p.y.toFixed(1)+'" data-oul="'+k+'" vector-effect="non-scaling-stroke"/>'; }).join('')+'</svg>';
  return '<div class="ou-hub"'+NEWA+'><div class="ou-ht">'+esc(U.hubTitle||'One ontology, every way in')+'</div><div class="ou-hb">'+svg+'<span class="ou-hc">'+lg('ontology')+'</span>'+Rw.map(function(r, k){ var p = pts[k]; return '<span class="ou-hn" data-ou="'+k+'" style="left:'+p.x.toFixed(1)+'%;top:'+p.y.toFixed(1)+'%" title="'+esc(r.name)+'">'+lg(r.k||lgFor(r.name),'sm')+'<em>'+esc(r.via||'')+'</em></span>'; }).join('')+'</div></div>'; }
function igOntoLight(k){ $$('#archb [data-ou]').forEach(function(el){ el.classList.toggle('ou-on', k!=null && el.getAttribute('data-ou')===String(k)); }); $$('#archb [data-oul]').forEach(function(el){ el.classList.toggle('ou-on', k!=null && el.getAttribute('data-oul')===String(k)); }); }
function igOntoBind(){ $$('#archb [data-ou]').forEach(function(el){ el.onmouseenter = function(){ igOntoLight(el.getAttribute('data-ou')); }; el.onmouseleave = function(){ igOntoLight(null); }; }); }
function igAccessRow(a){ var H = IG && IG.harness && IG.harness.access; if (!H || !a) return ''; var uses = (a.iq||[]).indexOf('fabric')>=0, sel = (H.byAgent||{})[a.id];
  var chips = (H.options||[]).map(function(o){ var on = uses && o.k===sel; return '<span class="hchip ig-acc'+(on?' on':'')+'" title="'+esc(o.desc||'')+'">'+lg(o.logo||'fabric','sm')+esc(o.l)+(on?' ✓':'')+(o.status?'<small class="ig-acs">'+esc(o.status)+'</small>':'')+'</span>'; }).join('');
  var note = uses ? (((H.why||{})[a.id]) || H.note || '') : (H.none || 'This agent does not query the ontology.');
  return '<div class="hrow ig-accr"'+NEWA+'><div class="hl">'+esc(H.label||'Reaches the ontology through')+'</div><div class="hv">'+chips+'<div class="hnote">'+esc(note)+(uses && H.note && (H.why||{})[a.id] ? ' '+esc(H.note) : '')+'</div></div></div>'; }

function igBoot3(){ if (!IG) return;
  document.addEventListener('click', function(e){ var b = e.target && e.target.closest ? e.target.closest('[data-rsn]') : null; if (b){ igRsToggle(b.getAttribute('data-rsn')); } });
  document.addEventListener('keydown', function(e){ if (e.key==='Escape' && $('#igkb')) igKbHide(); });
}

/* Microsoft IQ preview: Fabric IQ as one stage. The current landscape (dashboards on Import and
   DirectQuery semantic models, held together by ETL) animates into With OneLake (the same models on OneLake). */
function igLand(){ return (IG && IG.estate && IG.estate.landscape) || null; }
function igLandSt(){ return S.fbView==='estate' ? 'one' : 'cur'; }
function igFmt(v){ return Math.round(+v||0).toLocaleString('en-US'); }
function igSw(a, b, cls, sd, sr){ return '<span class="sw'+(cls?' '+cls:'')+'" style="--sd:'+(sd||0)+'ms;--sr:'+(sr||0)+'ms"><span class="s0">'+a+'</span><span class="s1">'+b+'</span></span>'; }
function igNumEl(tag, v0, v1, st){ return '<'+tag+' class="ls-num" data-v0="'+v0+'" data-v1="'+v1+'">'+igFmt(st==='one' ? v1 : v0)+'</'+tag+'>'; }
function igIsDQ(m){ return /directquery/i.test(((m||{}).mode||[])[0]||''); }
/* a dashboard names its model by id; a model's name (or most of it) works too, so the layout and its connectors never lose a model */
function igLandMid(ref){ var Ms = (igLand()||{}).models||[]; if (Ms.some(function(m){ return m.id===ref; })) return ref;
  var nm = function(s){ return String(s||'').toLowerCase().replace(/\bsemantic model\b/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim(); }, r = nm(ref);
  var hit = Ms.filter(function(m){ return nm(m.name)===r || nm(m.id)===r; })[0] || (r ? Ms.filter(function(m){ var n = nm(m.name); return n && (n.indexOf(r)===0 || r.indexOf(n)===0); })[0] : null);
  return hit ? hit.id : ref; }
function igLandMeta(){ var LS = igLand(), Ds = LS.dashboards||[], Ms = LS.models||[], out = {byModel:{}, span:{}, etl:[], dq:[], all:[]};
  Ds.forEach(function(d, i){ var k = igLandMid(d.model); (out.byModel[k] = out.byModel[k]||[]).push(i); out.all.push(d.id); });
  /* each model sits over the dashboards it feeds; when two would share columns, or one feeds none, they share the row evenly instead of stacking */
  var C = Ms.map(function(m){ var ix = out.byModel[m.id]; return ix && ix.length ? [2*ix[0]+1, 2*ix[ix.length-1]+3] : null; });
  var lap = function(a, b){ return a[0] < b[1] && b[0] < a[1]; };
  if (Ms.length > 1 && C.some(function(c, i){ return !c || C.some(function(o, j){ return j!==i && o && lap(c, o); }); })){ var w = 6/Ms.length; C = Ms.map(function(m, i){ return [Math.round(i*w)+1, Math.round((i+1)*w)+1]; }); }
  Ms.forEach(function(m, i){ var c = C[i] || [1, 3]; out.span[m.id] = c[0]+' / '+c[1];
    (out.byModel[m.id]||[]).forEach(function(n){ (igIsDQ(m) ? out.dq : out.etl).push(Ds[n].id); }); });
  /* the lakehouse runs under every model it fills, DirectQuery under the models that query live */
  var run = function(L){ var s = L.map(function(m){ return C[Ms.indexOf(m)] || [1, 3]; }); return s.length ? [Math.min.apply(null, s.map(function(c){ return c[0]; })), Math.max.apply(null, s.map(function(c){ return c[1]; }))] : null; };
  var fm = Ms.filter(function(m){ return !igIsDQ(m); }), dm = Ms.filter(igIsDQ), ec = run(fm), dc = run(dm);
  if (ec && dc && lap(ec, dc)){ ec = C[Ms.indexOf(fm[0])] || [1, 3]; dc = C[Ms.indexOf(dm[0])] || [5, 7]; }
  out.etlCol = ec ? ec[0]+' / '+ec[1] : '1 / 5'; out.dqCol = dc ? dc[0]+' / '+dc[1] : null; return out; }

/* ---------- the parts of the stage ---------- */
function igLandHead(B){ var K = B.kpis||[], kd = [600, 750, 1850, 2000];
  return '<div class="ba-h es-bah">'+igFabSwitch()+'<div class="ba-ks">'+K.map(function(k, n){ return '<div class="ba-k ls-k" style="--kd:'+(kd[n]||2000)+'ms"><span>'+esc(k.l)+'</span><div><b class="ba-v0">'+esc(k.before)+'</b><i>→</i><b class="ba-v1">'+esc(k.after)+'</b></div></div>'; }).join('')+'</div></div>'; }
function igAgentsHTML(E, LS){ var A0 = LS.agents0||{}, A1 = LS.agents1||{}, C = E.consumers||[], R = A0.reach||[], T = A0.stitch||[];
  var ag0 = (R.length || T.length) ?
    '<div class="ag0 ag0x"><div class="ag0-t"><span class="ag-ic">'+IGI.spark+'</span><div><b>'+esc(A0.title||'')+'</b><span>'+esc(A0.text||'')+'</span></div></div>'+
      '<div class="ag0-r"><em>'+IGI.check+esc(A0.reachTitle||'')+'</em>'+R.map(function(r){ return '<div class="ag-rc ls-node" data-tr="pbi" data-ln0="pbi" tabindex="0" title="Show the models they reach">'+lg(r.k,'sm')+'<div><b>'+esc(r.l)+'</b><small>'+esc(r.v||'')+'</small>'+(r.status?'<i class="ag-st">'+esc(r.status)+'</i>':'')+'</div></div>'; }).join('')+'</div>'+
      '<div class="ag0-s"><em>'+IGW+esc(A0.stitchTitle||'')+'</em><div class="ag-sg">'+T.map(function(t, i){ var k = 'st'+(t.s!=null ? t.s : i); return '<div class="ag-sc ls-node" data-tr="'+k+'" data-ln0="'+k+'" tabindex="0" title="Show where this context lives">'+lg(t.logo||lgFor(t.l),'sm')+'<div><b>'+esc(t.l)+'</b><small>'+esc(t.v||'')+'</small></div></div>'; }).join('')+'</div></div></div>'
    : '<div class="ag0"><span class="ag-ic">'+IGI.spark+'</span><div><b>'+esc(A0.title||'')+'</b><span>'+esc(A0.text||'')+'</span></div></div>';
  if (typeof igAg1v7==='function') return '<div class="ls-ag" data-es="agents">'+ag0+igAg1v7(E, LS)+'</div>';
  return '<div class="ls-ag" data-es="agents">'+ag0+
    '<div class="ag1">'+lg('ontology','lg-w')+'<div class="ag-t"><b>'+esc(A1.title||'')+'</b><span>'+esc(A1.text||'')+'</span></div><div class="ag-cs"><em>Used by</em>'+C.map(function(c, i){ return '<i style="--ci:'+i+'">'+lg(c.k,'sm')+esc(c.l)+'</i>'; }).join('')+'</div>'+(A1.button?'<button class="btn sm" data-fbv="meaning">'+esc(A1.button)+'</button>':'')+'</div></div>'; }
function igDashChart(c, st){ c = c||{}; var V0 = c.v0||[], V1 = c.v1||[], mx = Math.max.apply(null, V0.concat(V1).concat([1])) * (c.type==='col' ? 1.25 : 1);
  if (c.type==='col') return '<div class="ch"><div class="ch-l">'+esc(c.l||'')+'</div><div class="ch-cols">'+(c.cats||[]).map(function(k, i){ var a = V0[i]||0, b = V1[i]||0;
      return '<div class="cc"><div class="cc-t"><i style="--h0:'+(a/mx*100).toFixed(1)+'%;--h1:'+(b/mx*100).toFixed(1)+'%;--ci:'+i+'">'+igNumEl('em', a, b, st)+'</i></div><span>'+esc(k)+'</span></div>'; }).join('')+'</div></div>';
  if (c.type==='bar') return '<div class="ch"><div class="ch-l">'+esc(c.l||'')+'</div><div class="ch-bars">'+(c.cats||[]).map(function(k, i){ var a = V0[i]||0, b = V1[i]||0;
      return '<div class="cr"><span title="'+esc(k)+'">'+esc(k)+'</span><div class="cr-t"><i style="--w0:'+(a/mx*100).toFixed(1)+'%;--w1:'+(b/mx*100).toFixed(1)+'%;--ci:'+i+'"></i></div>'+igNumEl('em', a, b, st)+'</div>'; }).join('')+'</div></div>';
  if (c.type==='trend'){ var v = V1, W = 220, H = 60, lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), sp = (hi-lo)||1, n = v.length;
    var P = v.map(function(y, i){ return [(i/Math.max(1, n-1))*(W-10)+5, H-7-((y-lo)/sp)*(H-18)]; }), dl = P.map(function(p, i){ return (i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1); }).join(' ');
    var da = dl+' L'+P[n-1][0].toFixed(1)+' '+H+' L'+P[0][0].toFixed(1)+' '+H+' Z';
    return '<div class="ch"><div class="ch-l">'+esc(c.l||'')+'</div><div class="ch-tr"><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" aria-hidden="true"><path class="tr-a" d="'+da+'"/><path class="tr-l" pathLength="1" d="'+dl+'"/><circle class="tr-p" cx="'+P[n-1][0].toFixed(1)+'" cy="'+P[n-1][1].toFixed(1)+'" r="3"/></svg><div class="tr-none">'+IGW+'<span>'+esc(c.none||'No history')+'</span></div></div></div>'; }
  return ''; }
function igDashHTML(d, st){ var k = d.kpi||[0,0], fr = d.fresh||['',''], via = d.via||['',''], b0 = d.badge||['Differs','bad'];
  return '<div class="ls-d ls-node '+esc(b0[1])+'" data-d="'+esc(d.id)+'" data-ln0="'+esc(d.id)+'" data-ln1="'+esc(d.id)+'" tabindex="0" title="Trace where this data comes from">'+
    '<div class="ls-dh">'+lg('powerbi','sm')+'<b>'+esc(d.n)+'</b><small>'+esc(d.k||'Report')+'</small></div>'+
    '<div class="ls-dc"><div class="ls-kpi"><span>'+esc(d.kpiLabel||(igLand()||{}).kpiLabel||('Open '+RNs()))+'</span>'+igNumEl('b', k[0], k[1], st)+
      igSw('<i class="ls-bdg '+esc(b0[1])+'">'+esc(b0[0])+'</i>', '<i class="ls-bdg ok">'+IGI.check+'Same number</i>', 'ls-bd', 1900, 150)+'</div>'+igDashChart(d.chart, st)+'</div>'+
    '<div class="ls-df">'+IGC+igSw(esc(fr[0]), esc(fr[1]), 'ls-fr', 1850, 150)+'<span class="ls-via">'+igSw(esc(via[0]), esc(via[1]), '', 1900, 150)+'</span></div></div>'; }
function igModelHTML(m, i, M){ var mo = m.mode||['',''], nt = m.note||['',''], ln = (M.byModel[m.id]||[]).map(function(x){ return igLand().dashboards[x].id; }).join(' ');
  var cls = function(x){ return /direct ?lake/i.test(x) ? 'dl' : (/directquery/i.test(x) ? 'dq' : 'imp'); };
  return '<div class="ls-m ls-node" data-m="'+esc(m.id)+'" data-ln0="'+ln+' pbi" data-ln1="'+ln+'" style="grid-column:'+M.span[m.id]+'"><div class="ls-mh">'+lg('powerbi','sm')+'<b>'+esc(m.name)+'</b>'+(m.cert?'<span class="ls-cert">'+IGI.check+esc(m.cert)+'</span>':'')+'</div>'+
    '<div class="ls-mo">'+igSw('<span class="mo '+cls(mo[0])+'">'+esc(mo[0])+'</span><em>'+esc(nt[0])+'</em>', '<span class="mo '+cls(mo[1])+'">'+esc(mo[1])+'</span><em>'+esc(nt[1])+'</em>', 'ls-mode', 1250+i*100, 300)+'</div>'+
    '<div class="ls-mx">'+(m.measures||[]).map(function(x){ return '<i>'+esc(x)+'</i>'; }).join('')+(m.users?'<span>'+esc(m.users)+'</span>':'')+'</div>'+(m.more?'<div class="ls-mr">'+igRpIcon('Report')+esc(m.more)+'</div>':'')+'</div>'; }
function igMoveHTML(E, LS, M){ var T = LS.etl||{}, Q = LS.dq||{}, L = E.onelake||{}, St = T.steps||[];
  var etl = '<div class="ls-etl ls-node" data-ln0="'+M.etl.join(' ')+'" style="grid-column:'+M.etlCol+'">'+
    '<div class="etl-lh">'+lg(typeof igHistLogo8==='function' ? igHistLogo8() : 'lakehouse','sm')+'<div><b>'+esc(T.lake||'')+'</b><em>'+esc(T.lakeNote||'')+'</em></div>'+(typeof igHistSel8==='function' ? igHistSel8() : '')+'</div><span class="etl-up"></span>'+
    '<div class="etl-p"><span class="etl-t">'+IGG+'<b>'+esc(T.title||'')+'</b></span><span class="eb-chain">'+St.map(function(x, i){ return '<span style="--ci:'+i+'">'+esc(x)+'</span>'+(i<St.length-1?'<i>›</i>':''); }).join('')+'<b class="pk"></b></span></div><span class="etl-up"></span>'+
    '<div class="etl-cp"><span class="etl-cn">'+esc(T.copiesLabel||'')+'</span>'+(T.copies||[]).map(function(c, i){ return '<i style="--ci:'+i+'">'+esc(c)+'</i>'; }).join('')+'</div>'+
    (T.fail?'<div class="eb-fail">'+IGW+esc(T.fail)+'</div>':'')+'</div>';
  var dq = M.dqCol ? '<div class="ls-dq ls-node" data-ln0="'+M.dq.join(' ')+'" style="grid-column:'+M.dqCol+'"><div class="dq-h">'+lg('sql','sm')+'<div><b>'+esc(Q.title||'')+'</b><em>'+esc(Q.sub||'')+'</em></div></div><ul>'+(Q.points||[]).map(function(x){ return '<li>'+IGW+'<span>'+esc(x)+'</span></li>'; }).join('')+'</ul><span class="dq-pulse"></span></div>' : '';
  var ol = '<div class="ls-ol ls-node" data-ln1="'+M.all.join(' ')+'"><div class="ol-r1"><div class="ol-h">'+lg('onelake','lg-w')+'<div><b>OneLake</b><span>'+esc(L.note||'')+'</span></div></div><div class="es-items">'+(L.items||[]).map(function(x, i){ return '<span'+(L.hist && i===0 ? ' class="es-hi"' : '')+'>'+esc(x)+'</span>'; }).join('')+'</div>'+
    '<div class="es-modes"><span class="es-mo mir"><b>Mirroring</b>'+esc(L.mirror||'')+'</span><span class="es-mo sc"><b>Shortcuts</b>'+esc(L.shortcut||'')+'</span></div></div>'+
    (L.hist ? '<div class="es-hist"'+NEWA+'>'+lg(typeof igHistLogo8==='function' ? igHistLogo8() : 'lakehouse','sm')+'<b>'+esc(L.hist.t||'')+'</b><span>'+esc(L.hist.d||'')+'</span></div>' : '')+
    (L.engines && typeof igEngHTML8==='function' ? igEngHTML8(L.engines) : '')+
    ((L.value||[]).length ? '<div class="es-val">'+L.value.map(function(v, i){ return '<span style="--ci:'+i+'">'+IGI.check+esc(v)+'</span>'; }).join('')+'</div>' : '')+'</div>';
  return '<div class="ls-mv" data-es="move"><div class="mv0">'+etl+dq+'</div><div class="mv1">'+ol+'</div></div>'; }
function igSrcHTML(E, LS, M){ var T0 = LS.sources0||[];
  return '<div class="ls-src" data-es="sources">'+(E.sources||[]).map(function(s, i){ var md = s.mode||'mirror', t = T0[i]||{}, ln0 = M.etl.concat(s.dq ? M.dq : []).join(' ');
    return '<div class="ls-s ls-node '+md+'" data-s="'+i+'" data-ln0="'+ln0+' st'+i+'" data-ln1="'+M.all.join(' ')+'"><div class="es-st">'+lg(s.logo||lgFor(s.name))+'<b>'+esc(s.name)+'</b></div><div class="es-sd">'+esc(s.data||'')+'</div>'+
      igSw('<span class="ls-tg '+esc(t.k||'cp')+'">'+esc(t.t||'')+'</span>', '<span class="es-pill '+md+'">'+(md==='shortcut'?'Shortcut':(md==='onecopy'?'One copy':'Mirror'))+'</span><span class="ls-how">'+esc(s.how||'')+'</span>', 'ls-st', 760+i*90, 900+i*60)+'</div>'; }).join('')+'</div>'; }
function igMoreHTML(E){ var Mo = E.more||[], lab = function(md){ return md==='shortcut' ? 'Shortcut' : 'Mirror'; };
  return '<div class="ls-more" data-es="more"><div class="ls-mi"><span class="es-lt">'+esc(E.moreLabel||'')+'</span><div class="es-mg">'+Mo.map(function(s, i){ var md = s.mode||'mirror';
      return '<span class="es-mc '+md+'" style="--ci:'+i+'" title="'+esc((s.detail?s.detail+' · ':'')+lab(md))+'">'+lg(s.logo||lgFor(s.name),'sm')+'<b>'+esc(s.name)+'</b><em>'+lab(md)+'</em>'+(s.status?'<small>'+esc(s.status)+'</small>':'')+'</span>'; }).join('')+'</div>'+
    '<div class="es-l es-id">'+lg('entra')+'<b>Microsoft Entra ID</b><span>'+esc(E.identity||'')+'</span></div></div></div>'; }
function igSideHTML(E, B){ var P = E.path||[];
  return '<aside class="es-path ls-side" data-es="side"><div class="sd-st"><div class="sd0"><h4>'+esc(B.costTitle||'What this costs')+'</h4><ul>'+(B.pains||[]).map(function(p){ return '<li>'+IGW+'<span>'+esc(p)+'</span></li>'; }).join('')+'</ul>'+(B.agents?'<div class="eb-ag">'+IGI.spark+'<span>'+esc(B.agents)+'</span></div>':'')+'</div>'+
    '<div class="sd1"><h4>The path</h4><ol>'+P.map(function(p, n){ return '<li class="'+(n===P.length-1?'ideal':'')+'"><span class="es-pn">'+(n+1)+'</span><div><em>'+esc(p.t)+'</em><b>'+esc(p.h)+'</b><p>'+esc(p.d)+'</p>'+(p.status?'<span class="es-stat">'+esc(p.status)+'</span>':'')+'</div></li>'; }).join('')+'</ol></div></div>'+
    (E.research?'<div class="es-res">'+IGI.globe+'<span>'+esc(E.research)+'</span></div>':'')+'</aside>'; }
function igLandHTML(){ var E = IG.estate, B = E.before||{}, LS = igLand(), st = igLandSt(), M = igLandMeta();
  var h = '<div class="es ls '+st+'" id="lsr"'+NEWA+'>'+igLandHead(B)+
    '<div class="ls-tt"><div class="t0"><h3>'+esc(LS.title0||'')+'</h3><p>'+esc(LS.intro0||'')+'</p></div><div class="t1"><h3>'+esc(LS.title1||'')+'</h3><p>'+esc(LS.intro1||'')+'</p></div></div>'+
    '<div class="es-main"><div class="ls-stage" id="lsst">'+igAgentsHTML(E, LS)+
    '<div class="ls-rh"><span class="es-lt">'+igSw(esc(LS.dashHead0||''), esc(LS.dashHead1||''), '', 1900, 100)+'</span>'+igSw('<span class="eb-warn">'+IGW+esc(LS.warn0||'')+'</span>', '<span class="ls-okp">'+IGI.check+esc(LS.ok1||'')+'</span>', 'ls-pill', 1950, 100)+'<span class="ls-hint">'+igSvg('<path d="M7 3v9.5l2.4-2.3 1.9 4.3 1.7-.8-1.9-4.2h3.3z"/>', 13)+esc(LS.hint||'')+'</span></div>'+
    '<div class="ls-ds" data-es="dash">'+(LS.dashboards||[]).map(function(d){ return igDashHTML(d, st); }).join('')+'</div>'+
    '<div class="ls-ms" data-es="models">'+(LS.models||[]).map(function(m, i){ return igModelHTML(m, i, M); }).join('')+'</div>'+
    igMoveHTML(E, LS, M)+igSrcHTML(E, LS, M)+igMoreHTML(E)+
    '<svg class="ls-svg" id="lssvg" aria-hidden="true"></svg><div class="ls-labs" id="lslabs" aria-hidden="true"></div></div>'+igSideHTML(E, B)+'</div>';
  return h + '<p class="concept">'+igSw(esc(B.note||''), esc(E.note||''), '', 0, 0)+'</p></div>'; }

/* ---------- the connectors: computed from the layout, drawn for both states ---------- */
function igOff(el, root){ var x = 0, y = 0, e = el; while (e && e!==root){ x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; } return {x:x, y:y, w:el.offsetWidth, h:el.offsetHeight}; }
function igVC(x1, y1, x2, y2){ var m = (y1+y2)/2; return 'M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+x1.toFixed(1)+' '+m.toFixed(1)+' '+x2.toFixed(1)+' '+m.toFixed(1)+' '+x2.toFixed(1)+' '+y2.toFixed(1); }
var LSK = {etl:['#8764B8',16], imp:['#C27C0E',12], dq:['#D06A00',12], ext:['#8a8886',10], mir:['#1FB89A',12], sc:['#2b8fc4',10], dl:['#5B3FD0',12], use:['#7B5CD6',12]};
function igLandDraw(){ var st = $('#lsst'), sv = $('#lssvg'), lb = $('#lslabs'); if (!st || !sv || !lb || !st.offsetWidth) return false;
  var LS = igLand(), E = IG.estate, M = igLandMeta(), Lb = LS.labels||{}, W = st.offsetWidth, H = st.offsetHeight, links = [], labs = [];
  var q = function(s){ var el = st.querySelector(s); return el ? igOff(el, st) : null; };
  var mv = q('.ls-mv'), etl = q('.ls-etl'), lake = q('.etl-lh'), Sx = $$('#lsst .ls-s').map(function(el){ return igOff(el, st); });
  function add(k, kind, x1, y1, x2, y2, o){ o = o||{}; links.push({k:k, kind:kind, d:igVC(x1, y1, x2, y2), o:o, di:links.length*45});
    if (o.lab) labs.push({k:k, kind:kind, t:o.lab, x:o.at ? o.at[0] : (x1+x2)/2, y:o.at ? o.at[1] : (y1+y2)/2, o:o}); }
  (LS.dashboards||[]).forEach(function(d){ var mid = igLandMid(d.model), m = q('[data-m="'+mid+'"]'), b = q('[data-d="'+d.id+'"]'); if (!m || !b) return;
    var mine = M.byModel[mid]||[], j = mine.indexOf(LS.dashboards.indexOf(d)), x1 = m.x + m.w*((j+1)/(mine.length+1)), x2 = b.x + b.w/2, y2 = b.y + b.h;
    if (d.extract){ add('cur', 'ext', x1, m.y, x2, y2, {ln0:d.id, es:'models dash', d0:1050, lab:Lb.ext}); add('one', 'use', x1, m.y, x2, y2, {ln1:d.id, es:'models dash', d1:1650}); }
    else add('both', 'use', x1, m.y, x2, y2, {ln0:d.id, ln1:d.id, es:'models dash'}); });
  (LS.models||[]).forEach(function(m, i){ var b = q('[data-m="'+m.id+'"]'); if (!b || !mv) return; var x = b.x + b.w/2, ln = (M.byModel[m.id]||[]).map(function(n){ return LS.dashboards[n].id; }).join(' ');
    add('one', 'dl', x, mv.y, x, b.y + b.h, {ln1:ln, es:'move models', d1:1300 + i*120, lab:Lb.dl});
    if (!igIsDQ(m)){ if (lake) add('cur', 'imp', lake.x + lake.w/2, mv.y, x, b.y + b.h, {ln0:ln, es:'move models', d0:1100, lab:Lb.imp}); }
    else { var si = (E.sources||[]).map(function(s){ return !!s.dq; }).indexOf(true), sx = Sx[si]; if (sx) add('cur', 'dq', sx.x + sx.w/2, sx.y, x, b.y + b.h, {ln0:ln, es:'sources move models', d0:1000, lab:Lb.dq, at:[x + 4, (b.y + b.h + mv.y)/2]}); } });
  Sx.forEach(function(s, i){ var src = (E.sources||[])[i]||{}, cx = s.x + s.w/2;
    if (mv) add('one', src.mode==='shortcut' ? 'sc' : 'mir', cx, s.y, cx, mv.y + mv.h, {ln1:M.all.join(' '), es:'sources move', d1:860 + i*90});
    if (etl){ var inE = cx >= etl.x + 12 && cx <= etl.x + etl.w - 12, sx = inE ? cx : s.x + 24, tx = inE ? cx : etl.x + etl.w - 18;
      add('cur', 'etl', sx, s.y, tx, etl.y + etl.h, {ln0:M.etl.join(' '), es:'sources move', d0:900 + i*90, lab:i===1 ? Lb.etl : ''}); } });
  var defs = '<defs>'+Object.keys(LSK).map(function(k){ return '<marker id="lsa-'+k+'" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="'+LSK[k][0]+'"/></marker>'; }).join('')+'</defs>';
  sv.setAttribute('width', W); sv.setAttribute('height', H); sv.setAttribute('viewBox', '0 0 '+W+' '+H);
  var at = function(o){ return (o.es?' data-es="'+o.es+'"':'')+(o.ln0?' data-ln0="'+o.ln0+'"':'')+(o.ln1?' data-ln1="'+o.ln1+'"':''); };
  sv.innerHTML = defs + links.map(function(l){ return '<g class="lk k-'+l.k+' '+l.kind+'"'+at(l.o)+' style="--d1:'+(l.o.d1||0)+'ms;--d0:'+(l.o.d0||0)+'ms;--di:'+l.di+'ms;--per:'+LSK[l.kind][1]+'"><path class="lb" pathLength="1" d="'+l.d+'"/><path class="lf" d="'+l.d+'" marker-end="url(#lsa-'+l.kind+')"/></g>'; }).join('');
  lb.innerHTML = labs.map(function(x){ return '<span class="ls-lab k-'+x.k+' '+x.kind+'"'+at(x.o)+' style="left:'+x.x.toFixed(1)+'px;top:'+x.y.toFixed(1)+'px;--d1:'+((x.o.d1||0)+520)+'ms;--d0:'+((x.o.d0||0)+520)+'ms">'+esc(x.t)+'</span>'; }).join('');
  if (S.archStep>=0) igEstateLight(); return true; }

/* ---------- life of the stage: draw once, trace on hover, animate between the two states ---------- */
function igLandInit(){ var tries = 0;
  (function go(){ var r = $('#lsr'); if (!r) return; if (!igLandDraw()){ if (tries++ < 25) setTimeout(go, 60); return; }
    r.classList.add('intro'); requestAnimationFrame(function(){ requestAnimationFrame(function(){ r.classList.add('drawn'); clearTimeout(IGX.lsI); IGX.lsI = setTimeout(function(){ r.classList.remove('intro'); }, 1500); }); }); })();
  $$('#lsr .ls-d').forEach(function(d){ var k = d.getAttribute('data-d'); d.onmouseenter = d.onfocus = function(){ igLandTrace(k); }; d.onmouseleave = d.onblur = function(){ igLandTrace(null); }; });
  $$('#lsr [data-tr]').forEach(function(d){ var k = d.getAttribute('data-tr'); d.onmouseenter = d.onfocus = function(){ if ($('#lsr').classList.contains('cur')) igLandTrace(k); }; d.onmouseleave = d.onblur = function(){ igLandTrace(null); }; });
  if (typeof igOx7==='function') igOx7(igLandSt(), false); }
function igLandTrace(k){ var r = $('#lsr'); if (!r) return; var a = r.classList.contains('one') ? 'data-ln1' : 'data-ln0'; r.classList.toggle('tracing', !!k);
  $$('#lsr [data-ln0], #lsr [data-ln1]').forEach(function(el){ var v = el.getAttribute(a); el.classList.toggle('ln-on', !!k && !!v && (' '+v+' ').indexOf(' '+k+' ')>=0); }); }
function igLandSet(st, anim){ var r = $('#lsr'); if (!r) return; var was = r.classList.contains('one') ? 'one' : 'cur';
  S.fbView = st==='one' ? 'estate' : 'before';
  $$('#lsr .es-bah [data-fbv]').forEach(function(b){ var on = b.getAttribute('data-fbv')===S.fbView; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
  if (was===st) return; igLandTrace(null);
  if (!anim) r.classList.add('noanim');
  r.classList.remove('cur', 'one', 'intro'); r.classList.add(st); igLandCount(st, anim);
  if (anim){ r.classList.add('xing'); clearTimeout(IGX.lsX); IGX.lsX = setTimeout(function(){ r.classList.remove('xing'); }, st==='one' ? 3200 : 2200); }
  if (!anim) requestAnimationFrame(function(){ requestAnimationFrame(function(){ r.classList.remove('noanim'); }); });
  if (typeof igOx7==='function') igOx7(st, anim); }
function igLandCount(st, anim){ var k = st==='one' ? 'data-v1' : 'data-v0', dl = st==='one' ? 1700 : 150, dur = st==='one' ? 900 : 500;
  $$('#lsr .ls-num').forEach(function(el){ var to = +el.getAttribute(k), from = +String(el.textContent).replace(/[^0-9.\-]/g, '') || 0, tok = (el._t = (el._t||0)+1);
    if (!anim || from===to){ el.textContent = igFmt(to); return; }
    setTimeout(function(){ var t0 = 0; el.classList.add('tick');
      (function f(ts){ if (el._t!==tok) return; if (ts){ if (!t0) t0 = ts; var p = Math.min(1, (ts-t0)/dur), e = 1 - Math.pow(1-p, 3); el.textContent = igFmt(from + (to-from)*e); if (p>=1){ el.classList.remove('tick'); return; } } requestAnimationFrame(f); })(); }, dl); }); }
function igLandScroll(){ var b = $('#archb'); if (!b) return;
  var f = function(){ var lit = $$('#lsst > [data-es].lit'); if (!lit.length) return; var bb = b.getBoundingClientRect(), t = lit[0].getBoundingClientRect().top, bo = lit[lit.length-1].getBoundingClientRect().bottom, top = bb.top + 10, bot = bb.bottom - 14;
    if (t < top) b.scrollBy({top:t - top, behavior:'smooth'}); else if (bo > bot) b.scrollBy({top:Math.min(bo - bot, t - top), behavior:'smooth'}); };
  f(); clearTimeout(IGX.lsS); IGX.lsS = setTimeout(f, 2700); }
function igBoot4(){ if (!IG) return;
  window.addEventListener('resize', function(){ clearTimeout(IGX.lsR); IGX.lsR = setTimeout(function(){ var r = $('#lsr'); if (!r) return; r.classList.add('noanim'); igLandDraw(); requestAnimationFrame(function(){ requestAnimationFrame(function(){ r.classList.remove('noanim'); }); }); }, 140); }); }

/* Microsoft IQ preview: the ontology builds and evolves (From models to meaning), skill files in
   the business plugin, and agent details inside Harness and models. */
var ONI = {
  chart: igSvg('<path d="M4 16V9M8.7 16V4M13.3 16v-5M18 16V7"/>', 11),
  rule: igSvg('<path d="M10 2l6.5 2.6v4.7c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V4.6z"/><path d="M7 10l2.2 2.2L13.3 8"/>', 12),
  key: igSvg('<circle cx="7" cy="10" r="3.2"/><path d="M10.2 10H18M15 10v3M17.4 10v2"/>', 11),
  ent: igSvg('<rect x="3" y="4" width="14" height="12" rx="2.5"/><path d="M3 8h14"/>', 13),
  tbl: igSvg('<rect x="3" y="4" width="14" height="12" rx="1.5"/><path d="M3 8h14M8 8v8"/>', 12),
  fold: igSvg('<path d="M2.5 5.5a1.5 1.5 0 011.5-1.5h3.6l1.8 2h6.6a1.5 1.5 0 011.5 1.5v7a1.5 1.5 0 01-1.5 1.5H4a1.5 1.5 0 01-1.5-1.5z"/>', 13),
  file: igSvg('<path d="M5 2.5h7l3.5 3.5v11.5H5z"/><path d="M12 2.5V6h3.5"/>', 13),
  gen: igSvg('<path d="M10 3v9M6 8.5l4 4 4-4"/><path d="M4 16.5h12"/>', 14)
};

/* ========== Fabric IQ · From models to meaning ========== */
function igOn(){ return (IG && IG.onto) || null; }
function igOnEnt(id){ var O = igOn(); return O ? (O.entities||[]).filter(function(e){ return e.id===id; })[0] : null; }
function igOnSrc(id){ var O = igOn(); return (O && id) ? (O.sources||[]).filter(function(s){ return s.id===id; })[0] : null; }
function igOnLvOf(el){ return +el.getAttribute('data-lv') || 0; }
function igOnCounts(lv){ var O = igOn(), fl = function(L, d){ return L.filter(function(x){ return (x.lv||d) <= lv; }).length; };
  return {ent: lv>=1 ? fl(O.entities, 1) : 0, rel: lv>=2 ? fl(O.relations, 2) : 0, met: lv>=3 ? O.metrics.length : 0, bnd: lv>=4 ? O.sources.length : 0, rul: lv>=5 ? fl(O.rules, 5) : 0}; }
function igOnStats(){ return '<div class="on-stats" id="onstats">'+[['ent','Entity types'],['rel','Relationships'],['met','Metrics'],['bnd','Sources bound'],['rul','Rules']].map(function(x){ return '<div class="on-st"><span>'+esc(x[1])+'</span><b data-stat="'+x[0]+'">0</b></div>'; }).join('')+'<div class="on-st on-ver"><span>Ontology</span><b id="onver">Not generated yet</b></div></div>'; }
function igOnModels(){ var O = igOn();
  return '<div class="on-ms" data-ol="models">'+O.models.map(function(m){ return '<div class="on-m"><div class="on-mh">'+lg('powerbi','sm')+'<b>'+esc(m.name)+'</b><span class="mo dl">Direct Lake</span></div><div class="on-tbs">'+(m.tables||[]).map(function(t){ var e = igOnEnt(t.e);
      return '<span class="on-tb" data-e="'+esc(t.e)+'">'+ONI.tbl+'<b>'+esc(t.t)+'</b><i class="on-tbm">→ '+esc(e ? e.label : '')+'</i></span>'; }).join('')+'</div></div>'; }).join('')+
    '</div>'; }
function igOnNode(e){ var O = igOn(), inst = (O.instance||{})[e.id]||{}, src = igOnSrc(e.src), P = e.props||[];
  var base = P.filter(function(p){ return typeof p==='string'; }), extra = P.filter(function(p){ return typeof p!=='string'; });
  var props = base.slice(0, 3).map(function(p){ return '<i>'+esc(p)+'</i>'; }).join('')+(base.length>3?'<i class="more">+'+(base.length-3)+'</i>':'')+extra.map(function(p){ return '<i class="nw" data-lv="'+(p.lv||6)+'">'+esc(p.n)+'</i>'; }).join('');
  var mets = (O.metrics||[]).filter(function(m){ return m.e===e.id; }), rules = (O.rules||[]).filter(function(r){ return (r.ents||[]).indexOf(e.id)>=0; });
  return '<div class="on-n'+(e.center?' c':'')+((e.lv||1)>=6?' v2':'')+'" data-e="'+esc(e.id)+'" data-lv="'+(e.lv||1)+'" style="left:'+e.x+'%;top:'+e.y+'%" tabindex="0" role="button" aria-label="'+esc(e.label)+'">'+
    '<div class="on-nh"><span class="on-ic">'+ONI.ent+'</span><span class="on-sw on-nt"><b class="a">'+esc(e.label)+'</b><b class="b">'+esc(inst.v||e.label)+'</b></span>'+(src?'<span class="on-sb" data-lv="4" title="Bound to '+esc(src.name)+'">'+lg(src.logo,'sm')+'</span>':'')+'</div>'+
    '<div class="on-sw on-nb"><span class="a"><span class="on-key">'+ONI.key+esc(e.key||'')+'</span><span class="on-ps">'+props+'</span></span><span class="b"><span class="on-it">'+esc(e.label)+'</span><span class="on-iv">'+esc(inst.s||'')+'</span></span></div>'+
    (mets.length?'<div class="on-mets" data-lv="3">'+mets.map(function(m){ return '<span>'+ONI.chart+esc(m.n)+'</span>'; }).join('')+'</div>':'')+
    (rules.length?'<div class="on-rus">'+rules.map(function(r){ return '<span class="on-ru'+((r.lv||5)>=6?' v2':'')+'" data-lv="'+(r.lv||5)+'" title="'+esc(r.title+': '+r.text)+'">'+ONI.rule+esc(r.title)+'</span>'; }).join('')+'</div>':'')+
    ((e.lv||1)>=6?'<span class="on-new" data-lv="'+e.lv+'">New in version 2</span>':'')+'</div>'; }
function igOnCanvas(){ var O = igOn();
  return '<div class="on-bar"><div class="on-tg" role="tablist" aria-label="What the canvas shows"><button type="button" role="tab" data-oni="0" class="on">Entity types</button><button type="button" role="tab" data-oni="1">One case</button></div>'+
      '<div class="on-gen"><span>'+ONI.gen+'Fabric IQ generates the ontology from the models</span></div><div class="on-vc" id="onvc"></div></div>'+
    '<div class="on-c" id="onc" data-ol="canvas" data-tour="ontology"><svg class="on-rs" id="onrsvg" aria-hidden="true"></svg><div class="on-rls" id="onrls"></div>'+
    O.entities.map(igOnNode).join('')+'<div class="on-empty">'+ONI.gen+'<span>Generate the ontology to see the entity types</span></div><div class="on-tip" id="ontip" role="tooltip"></div></div>'; }
function igOnSources(){ var O = igOn();
  return '<div class="on-sos" data-ol="sources"><span class="es-lt">Bound to one copy in OneLake</span><div class="on-sg">'+O.sources.map(function(s){ return '<div class="on-so '+esc(s.mode)+'" data-s="'+esc(s.id)+'">'+lg(s.logo)+'<div><b>'+esc(s.name)+'</b><span>'+esc(s.what||'')+'</span></div><em class="es-pill '+esc(s.mode)+'">'+(s.mode==='shortcut'?'Shortcut':'Mirror')+'</em></div>'; }).join('')+'</div></div>'; }
function igOnRules(){ var O = igOn(), Sc = O.security||{};
  return '<div class="on-rst" data-ol="rules"><span class="es-lt">Rules and security everyone shares</span><div class="on-rg">'+O.rules.map(function(r){ return '<div class="on-rc'+((r.lv||5)>=6?' v2':'')+'" data-lv="'+(r.lv||5)+'">'+ONI.rule+'<div><b>'+esc(r.title)+((r.lv||5)>=6?'<i>New in version 2</i>':'')+'</b><span>'+esc(r.text)+'</span>'+(r.why?'<small>'+esc(r.why)+'</small>':'')+'</div></div>'; }).join('')+
    (Sc.text?'<div class="on-rc sec" data-lv="5">'+lg('entra','sm')+'<div><b>'+esc(Sc.title||'')+'</b><span>'+esc(Sc.text)+'</span></div></div>':'')+'</div></div>'; }
function igOnInsp(){ return '<aside class="on-in" data-ol="insp"><div class="on-tabs" role="tablist"><button type="button" role="tab" data-ont="evolve">How it evolves</button><button type="button" role="tab" data-ont="entity">Entity</button><button type="button" role="tab" data-ont="ways">Ways in</button></div><div class="on-ib" id="onib"></div></aside>'; }
function igOnHTML(){ var O = igOn();
  return '<div class="onv" id="onv"'+NEWA+'><div class="ba-h es-bah on-h">'+igFabSwitch()+igOnStats()+'</div>'+
    '<div class="on-tt"><h3>'+esc(O.title)+'</h3><p>'+esc(O.intro)+'</p>'+(O.status?'<span class="on-pv">'+esc(O.status)+'</span>':'')+'</div>'+
    '<div class="on-main"><div class="on-stage" id="onst"><svg class="on-bs" id="onbsvg" aria-hidden="true"></svg>'+igOnModels()+igOnCanvas()+igOnSources()+igOnRules()+'</div>'+igOnInsp()+'</div>'+
    '<p class="concept">Conceptual view: an ontology generated from the semantic models named here and bound to OneLake. Names, records and numbers are illustrative.</p></div>'; }

/* ---------- inspector: how it evolves, one entity, the ways in ---------- */
function igOnEvolveHTML(){ var O = igOn(), lv = IGX.onLv, V = O.version||{}, Q = O.question||{};
  var h = '<ol class="on-tl">'+O.steps.map(function(s, i){ var cls = s.lv<lv ? 'dn' : (s.lv===lv ? 'cur' : ''); return '<li class="'+cls+'" data-olv="'+s.lv+'" tabindex="0"><span class="n">'+(s.lv<lv ? IGI.check : (i+1))+'</span><div><b>'+esc(s.title)+'</b>'+(s.lv===lv ? '<p>'+esc(s.caption)+'</p>' : '')+'</div></li>'; }).join('')+'</ol>';
  h += '<div class="on-vcard'+(lv>=6?' v2':'')+'"><span class="on-vk">'+(lv>=6 ? 'Version 2' : 'Version 1')+'</span><b>'+esc(lv>=6 ? V.v2 : V.v1)+'</b>'+(lv>=7 ? '<p>'+esc(V.short||('Learned from this '+RN()+' and published as version 2.'))+'</p>' : lv>=6 ? '<ul>'+(V.adds||[]).map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul><p>'+esc(V.note||'')+'</p>' : '<p>Next, the team learns from this '+RN()+' and publishes version 2.</p><button type="button" class="btn sm primary" data-onlv="6">Evolve to version 2</button>')+'</div>';
  h += '<div class="on-q'+(lv>=7?' on':'')+'"><span class="on-vk">Ask in business terms</span><p class="on-qq">“'+esc(Q.ask||'')+'”</p>'+(lv>=7 ? '<ol class="on-qp">'+(Q.path||[]).map(function(p, k){ return '<li style="--k:'+k+'"><b>'+esc(p.t)+'</b><span>'+esc((igOnEnt(p.e)||{}).label||'')+(p.via?' · through '+esc((igOnEnt(p.via)||{}).label||''):'')+'</span></li>'; }).join('')+'</ol><div class="on-qa">'+IGI.check+'<b>'+esc(Q.answer||'')+'</b></div><p class="on-qt">'+esc(Q['this']||'')+'</p><p class="on-qg">'+esc(Q.governed||'')+'</p>' : '<button type="button" class="btn sm" data-onlv="7">Ask the question</button>')+'</div>';
  return h; }
function igOnEntityHTML(id){ var O = igOn(), e = igOnEnt(id); if (!e) return '<p class="on-hint">Select an entity type on the canvas to see its properties, relationships, data and rules.</p>';
  var lv = IGX.onLv, inst = (O.instance||{})[e.id]||{}, tb = null; (O.models||[]).forEach(function(m){ (m.tables||[]).forEach(function(t){ if (t.e===e.id) tb = {t:t.t, m:m.name}; }); });
  var rels = O.relations.filter(function(r){ return (r.from===e.id || r.to===e.id) && ((r.lv||2)<=lv || lv<2); });
  var mets = O.metrics.filter(function(m){ return m.e===e.id; }), rules = O.rules.filter(function(r){ return (r.ents||[]).indexOf(e.id)>=0 && (r.lv||5)<=Math.max(lv, 5); });
  var srcs = [e.src, e.src2].map(igOnSrc).filter(Boolean), sec = function(t, b){ return b ? '<div class="on-es"><span class="on-vk">'+esc(t)+'</span>'+b+'</div>' : ''; };
  var h = '<div class="on-eh"><span class="on-ic">'+ONI.ent+'</span><div><b>'+esc(e.label)+'</b>'+((e.lv||1)>=6?'<i class="on-nw">New in version 2</i>':'')+'<p>'+esc(e.desc||'')+'</p></div></div>';
  h += sec('Generated from', tb ? '<p>'+ONI.tbl+' '+esc(tb.t)+' table · '+esc(tb.m)+'</p>' : '<p>Added by the data team in version 2, bound to the provider directory.</p>');
  h += sec('Key and properties', '<div class="on-pl"><i class="k">'+ONI.key+esc(e.key||'')+'</i>'+(e.props||[]).map(function(p){ var o = typeof p==='string' ? {n:p} : p; return '<i'+(o.lv?' class="nw"':'')+'>'+esc(o.n)+(o.lv?' · new':'')+'</i>'; }).join('')+'</div>');
  h += sec('Relationships', rels.length ? '<ul class="on-rl2">'+rels.map(function(r){ var out = r.from===e.id, o = igOnEnt(out ? r.to : r.from); return '<li'+((r.lv||2)>=6?' class="nw"':'')+'><b>'+esc(out ? r.label+' →' : '← '+r.label)+'</b> '+esc(o ? o.label : '')+'<span>'+esc(r.card||'')+'</span></li>'; }).join('')+'</ul>' : '');
  h += sec('Bound to', srcs.map(function(s){ return '<p class="on-bd">'+lg(s.logo,'sm')+'<b>'+esc(s.name)+'</b><em class="es-pill '+esc(s.mode)+'">'+(s.mode==='shortcut'?'Shortcut':'Mirror')+'</em></p>'; }).join(''));
  h += sec('Metrics', mets.length ? '<div class="on-pl">'+mets.map(function(m){ return '<i class="m">'+ONI.chart+esc(m.n)+'</i>'; }).join('')+'</div>' : '');
  h += sec('Rules', rules.length ? rules.map(function(r){ return '<p class="on-rp">'+ONI.rule+'<span><b>'+esc(r.title)+'</b> '+esc(r.text)+'</span></p>'; }).join('') : '');
  h += sec('One case', inst.v ? '<p class="on-ex"><b>'+esc(inst.v)+'</b><span>'+esc(inst.s||'')+'</span></p>' : '');
  return h + sec('Security', (O.security||{}).text ? '<p>'+esc(O.security.text)+'</p>' : ''); }
function igOnWaysHTML(){ var U = IG.ontoUse||{};
  return '<p class="on-hint">'+esc(U.intro||'')+'</p><div class="ou">'+(U.rows||[]).map(function(r){ return '<div class="ou-r">'+lg(r.k||lgFor(r.name),'sm')+'<div><div class="ou-t"><b>'+esc(r.name)+'</b><span class="ou-v">'+esc(r.via||'')+'</span>'+(r.status?'<span class="ou-s">'+esc(r.status)+'</span>':'')+'</div><p>'+esc(r.d||'')+'</p></div></div>'; }).join('')+'</div>'; }
function igOnInspDraw(){ var b = $('#onib'); if (!b) return; var t = IGX.onTab || 'evolve';
  $$('#onv [data-ont]').forEach(function(x){ var on = x.getAttribute('data-ont')===t; x.classList.toggle('on', on); x.setAttribute('aria-selected', on); });
  b.innerHTML = t==='entity' ? igOnEntityHTML(IGX.onSel) : (t==='ways' ? igOnWaysHTML() : igOnEvolveHTML());
  $$('#onib [data-onlv]').forEach(function(x){ x.onclick = function(){ igOnUser(+x.getAttribute('data-onlv')); }; });
  $$('#onib [data-olv]').forEach(function(x){ x.onclick = function(){ igOnUser(+x.getAttribute('data-olv')); }; x.onkeydown = function(ev){ if (ev.key==='Enter') igOnUser(+x.getAttribute('data-olv')); }; });
  var q = $('#onib .on-q.on'); if (q && t==='evolve'){ clearTimeout(IGX.onQS); IGX.onQS = setTimeout(function(){ var ib = $('#onib'), qq = $('#onib .on-q.on'); if (ib && qq) ib.scrollBy({top:qq.getBoundingClientRect().top - ib.getBoundingClientRect().top - 8, behavior:'smooth'}); }, 250); } }

/* ---------- drawing: relationships inside the canvas, bindings across the stage ---------- */
function igOnGeom(){ var c = $('#onc'); if (!c || !c.offsetWidth) return null; var W = c.offsetWidth, H = c.offsetHeight, P = {};
  $$('#onc .on-n').forEach(function(n){ var e = igOnEnt(n.getAttribute('data-e')); if (e) P[e.id] = {x:e.x/100*W, y:e.y/100*H + n.offsetHeight/2, w:n.offsetWidth, h:n.offsetHeight}; });
  return {W:W, H:H, P:P}; }
function igOnSeg(r, P){ var a = P[r.from], b = P[r.to]; if (!a || !b) return null;
  var cut = function(p, dx, dy, pad){ return Math.min((p.w/2+pad)/Math.max(Math.abs(dx), .001), (p.h/2+pad)/Math.max(Math.abs(dy), .001), .45); };
  var dx = b.x-a.x, dy = b.y-a.y, t1 = cut(a, dx, dy, 4), t2 = cut(b, dx, dy, 9), x1 = a.x+dx*t1, y1 = a.y+dy*t1, x2 = b.x-dx*t2, y2 = b.y-dy*t2;
  return {d:'M'+x1.toFixed(1)+' '+y1.toFixed(1)+' L'+x2.toFixed(1)+' '+y2.toFixed(1), mx:(x1+x2)/2, my:(y1+y2)/2}; }
function igOnSetD(el, d){ el.setAttribute('d', d); el.style.d = "path('"+d+"')"; }
function igOnDraw(){ var c = $('#onc'), sv = $('#onrsvg'), lb = $('#onrls'), G = igOnGeom(); if (!c || !sv || !lb || !G) return false;
  var O = igOn(), W = G.W, H = G.H, P = G.P;
  var defs = '<defs><marker id="ona" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#7B5CD6"/></marker><marker id="ona2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#C239B3"/></marker></defs>', out = '', labs = '';
  O.relations.forEach(function(r, i){ var g = igOnSeg(r, P); if (!g) return; var d = g.d, v2 = (r.lv||2)>=6;
    out += '<g class="on-e'+(v2?' v2':'')+'" data-lv="'+(r.lv||2)+'" data-r="'+i+'" data-f="'+esc(r.from)+'" data-t="'+esc(r.to)+'" style="--i:'+i+'"><path class="lb" pathLength="1" d="'+d+'"/><path class="lf" d="'+d+'" marker-end="url(#'+(v2?'ona2':'ona')+')"/><path class="hit" data-r="'+i+'" d="'+d+'"/></g>';
    labs += '<span class="on-rl'+(v2?' v2':'')+'" data-lv="'+(r.lv||2)+'" data-r="'+i+'" style="left:'+g.mx.toFixed(1)+'px;top:'+g.my.toFixed(1)+'px;--i:'+i+'">'+esc(r.label)+'</span>'; });
  sv.setAttribute('width', W); sv.setAttribute('height', H); sv.setAttribute('viewBox', '0 0 '+W+' '+H); sv.innerHTML = defs + out; lb.innerHTML = labs;
  igOnBindings(); igOnEdgeBind(); if (IGX.onLv!=null) igOnApply(IGX.onLv, false); return true; }
/* nodes grow as metrics, rules and properties arrive: move the relationship ends with them */
function igOnReflow(){ var G = igOnGeom(); if (!G) return; var O = igOn();
  O.relations.forEach(function(r, i){ var g = igOnSeg(r, G.P), el = $('#onc .on-e[data-r="'+i+'"]'), l = $('#onc .on-rl[data-r="'+i+'"]'); if (!g || !el) return;
    $$('path', el).forEach(function(p){ igOnSetD(p, g.d); }); if (l){ l.style.left = g.mx.toFixed(1)+'px'; l.style.top = g.my.toFixed(1)+'px'; } });
  igOnBindings(); }
function igOnBindings(){ var st = $('#onst'), sv = $('#onbsvg'), c = $('#onc'); if (!st || !sv || !c) return; var O = igOn(), co = igOff(c, st), out = '', L = [];
  O.entities.forEach(function(e){ [e.src, e.src2].forEach(function(sid){ if (!sid) return; var chip = st.querySelector('.on-so[data-s="'+sid+'"]'), n = c.querySelector('.on-n[data-e="'+e.id+'"]'); if (!chip || !n) return;
    var so = igOff(chip, st), x1 = co.x + e.x/100*c.offsetWidth, y1 = co.y + e.y/100*c.offsetHeight + n.offsetHeight - 2, x2 = so.x + so.w/2, y2 = so.y + 2;
    var d = igVC(x1, y1, x2, y2); L.push(d); out += '<g class="on-b '+esc((igOnSrc(sid)||{}).mode||'mirror')+'" data-lv="'+Math.max(4, e.lv||1)+'" data-e="'+esc(e.id)+'" data-s="'+esc(sid)+'"><path class="lb" pathLength="1" d="'+d+'"/></g>'; }); });
  sv.setAttribute('width', st.offsetWidth); sv.setAttribute('height', st.offsetHeight); sv.setAttribute('viewBox', '0 0 '+st.offsetWidth+' '+st.offsetHeight);
  var ex = sv.querySelectorAll('.on-b .lb'); if (ex.length===L.length && L.length){ ex.forEach(function(p, k){ igOnSetD(p, L[k]); }); return; }
  sv.innerHTML = out; }

/* ---------- levels: what is generated so far ---------- */
function igOnApply(lv, anim){ var r = $('#onv'); if (!r || lv==null) return; var prev = r._lv==null ? -1 : r._lv; r._lv = lv;
  if (!anim) r.classList.add('noanim');
  $$('#onv [data-lv]').forEach(function(el){ el.classList.toggle('shown', igOnLvOf(el) <= lv); });
  var inst = lv>=7 || !!IGX.onInst;
  r.classList.toggle('lv0', lv<1); r.classList.toggle('lvb', lv===4); r.classList.toggle('v2', lv>=6); r.classList.toggle('ask', lv>=7); r.classList.toggle('inst', inst); r.classList.toggle('bound', lv>=4);
  $$('#onv .on-tb').forEach(function(t){ t.classList.toggle('mapped', lv>=1); });
  $$('#onv [data-oni]').forEach(function(b){ var on = (b.getAttribute('data-oni')==='1')===inst; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
  igOnStatsSet(lv, anim);
  var vc = $('#onvc'); if (vc) vc.innerHTML = lv>=1 ? '<span class="'+(lv>=6?'v2':'')+'">'+(lv>=6 ? 'Version 2' : 'Version 1')+'</span>' : '';
  if (anim && prev<1 && lv>=1) igOnFly('tb');
  if (anim && prev<6 && lv>=6) igOnFly('src');
  if (lv>=7) igOnAsk(anim && prev<7); else igOnAskClear();
  clearTimeout(IGX.onRf); IGX.onRf = setTimeout(igOnReflow, anim ? 560 : 40);
  if (!anim) requestAnimationFrame(function(){ requestAnimationFrame(function(){ r.classList.remove('noanim'); }); }); }
function igOnStatsSet(lv, anim){ var C = igOnCounts(lv);
  $$('#onstats [data-stat]').forEach(function(b){ var to = C[b.getAttribute('data-stat')], from = +b.textContent || 0, tok = (b._t = (b._t||0)+1); if (!anim || from===to){ b.textContent = to; return; }
    b.parentNode.classList.add('bump'); setTimeout(function(){ b.parentNode.classList.remove('bump'); }, 650); var t0 = 0;
    (function f(ts){ if (b._t!==tok) return; if (ts){ if (!t0) t0 = ts; var p = Math.min(1, (ts-t0)/550); b.textContent = Math.round(from + (to-from)*p); if (p>=1) return; } requestAnimationFrame(f); })(); });
  var v = $('#onver'); if (v){ var t = lv>=6 ? 'Version 2' : (lv>=1 ? 'Version 1' : 'Not generated yet'); if (v.textContent!==t){ v.textContent = t; if (anim){ v.parentNode.classList.add('bump'); setTimeout(function(){ v.parentNode.classList.remove('bump'); }, 650); } } } }
/* tables fly into entity types; version 2's entity rises out of its source */
function igOnFly(kind){
  $$('#onc .on-n').forEach(function(n, k){ var e = igOnEnt(n.getAttribute('data-e')), lv = e.lv||1; if ((kind==='tb' && lv!==1) || (kind==='src' && lv<6)) return;
    var from = kind==='tb' ? $('#onv .on-tb[data-e="'+e.id+'"]') : $('#onv .on-so[data-s="'+(e.from||e.src)+'"]'); if (!from) return;
    var fr = from.getBoundingClientRect(), nr = n.getBoundingClientRect(); if (!nr.width) return;
    var dx = fr.left+fr.width/2-(nr.left+nr.width/2), dy = fr.top+fr.height/2-(nr.top+nr.height/2), sc = Math.max(.3, Math.min(1, fr.width/nr.width)), dl = kind==='tb' ? k*85 : 120;
    n.style.transition = 'none'; n.style.transform = 'translate('+dx.toFixed(1)+'px,'+dy.toFixed(1)+'px) scale('+sc.toFixed(2)+')'; n.style.opacity = '.7'; void n.offsetWidth;
    n.style.transition = 'transform .95s cubic-bezier(.2,.8,.2,1) '+dl+'ms, opacity .45s ease '+dl+'ms'; n.style.transform = ''; n.style.opacity = '';
    setTimeout(function(){ n.style.transition = ''; }, 1100+dl); }); }
/* the question walks the relationships, one hop at a time */
function igOnAskClear(){ clearTimeout(IGX.onAT); $$('#onc .qp').forEach(function(x){ x.classList.remove('qp'); }); }
function igOnAsk(anim){ var Q = igOn().question||{}, seq = []; igOnAskClear();
  (Q.path||[]).forEach(function(p){ if (p.via) seq.push(p.via); seq.push(p.e); }); var lit = {}, k = 0;
  (function step(){ if (!$('#onv') || IGX.onLv<7) return; var id = seq[k]; lit[id] = 1; var n = $('#onc .on-n[data-e="'+id+'"]'); if (n) n.classList.add('qp');
    $$('#onc .on-e').forEach(function(g){ if (lit[g.getAttribute('data-f')] && lit[g.getAttribute('data-t')]){ g.classList.add('qp'); var l = $('#onc .on-rl[data-r="'+g.getAttribute('data-r')+'"]'); if (l) l.classList.add('qp'); } });
    k++; if (k<seq.length){ if (anim) IGX.onAT = setTimeout(step, 620); else step(); } })(); }

/* ---------- interaction ---------- */
function igOnHi(id){ var r = $('#onv'); if (!r) return; r.classList.toggle('hl', !!id); $$('#onv .hi').forEach(function(x){ x.classList.remove('hi'); }); if (!id) return;
  var nb = {}; nb[id] = 1;
  $$('#onc .on-e.shown').forEach(function(g){ var f = g.getAttribute('data-f'), t = g.getAttribute('data-t'); if (f===id || t===id){ g.classList.add('hi'); nb[f] = 1; nb[t] = 1; var l = $('#onc .on-rl[data-r="'+g.getAttribute('data-r')+'"]'); if (l) l.classList.add('hi'); } });
  $$('#onc .on-n').forEach(function(n){ if (nb[n.getAttribute('data-e')]) n.classList.add('hi'); });
  $$('#onbsvg .on-b').forEach(function(b){ if (b.getAttribute('data-e')===id){ b.classList.add('hi'); var s = $('#onv .on-so[data-s="'+b.getAttribute('data-s')+'"]'); if (s) s.classList.add('hi'); } });
  $$('#onv .on-tb').forEach(function(t){ if (t.getAttribute('data-e')===id) t.classList.add('hi'); }); }
function igOnEdgeHi(i){ var r = $('#onv'), tip = $('#ontip'); if (!r || !tip) return; $$('#onv .hi').forEach(function(x){ x.classList.remove('hi'); });
  if (i==null){ r.classList.remove('hl'); tip.classList.remove('on'); return; }
  var O = igOn(), R = O.relations[i], g = $('#onc .on-e[data-r="'+i+'"]'), l = $('#onc .on-rl[data-r="'+i+'"]'); if (!R || !g || !g.classList.contains('shown')) return;
  r.classList.add('hl'); g.classList.add('hi'); if (l) l.classList.add('hi'); [R.from, R.to].forEach(function(id){ var n = $('#onc .on-n[data-e="'+id+'"]'); if (n) n.classList.add('hi'); });
  var inst = r.classList.contains('inst'), I = O.instance||{}, nm = function(id){ return inst ? ((I[id]||{}).v || igOnEnt(id).label) : igOnEnt(id).label; };
  tip.innerHTML = '<b>'+esc(nm(R.from))+' <i>'+esc(R.label)+'</i> '+esc(nm(R.to))+'</b><span>'+esc(R.card||'')+'</span><p>'+esc(R.d||'')+'</p>';
  if (l){ tip.style.left = l.style.left; tip.style.top = l.style.top; } tip.classList.add('on'); }
function igOnEdgeBind(){ $$('#onc [data-r]').forEach(function(el){ if (el.tagName==='g') return; el.onmouseenter = function(){ igOnEdgeHi(+el.getAttribute('data-r')); }; el.onmouseleave = function(){ igOnEdgeHi(null); }; }); }
function igOnSelect(id){ IGX.onSel = id; IGX.onTab = id ? 'entity' : (IGX.onTab==='entity' ? 'evolve' : IGX.onTab); $$('#onc .on-n').forEach(function(n){ n.classList.toggle('sel', n.getAttribute('data-e')===id); }); igOnInspDraw(); }
function igOnBind(){
  $$('#onc .on-n').forEach(function(n){ var id = n.getAttribute('data-e');
    n.onmouseenter = n.onfocus = function(){ if (n.classList.contains('shown')) igOnHi(id); }; n.onmouseleave = n.onblur = function(){ igOnHi(null); };
    n.onclick = function(ev){ ev.stopPropagation(); if (n.classList.contains('shown')) igOnSelect(IGX.onSel===id ? null : id); }; n.onkeydown = function(ev){ if (ev.key==='Enter') n.onclick(ev); }; });
  $$('#onv .on-tb').forEach(function(t){ var id = t.getAttribute('data-e'); t.onmouseenter = function(){ if (IGX.onLv>=1) igOnHi(id); }; t.onmouseleave = function(){ igOnHi(null); }; });
  var c = $('#onc'); if (c) c.addEventListener('click', function(ev){ if (ev.target===c || ev.target.id==='onrsvg') igOnSelect(null); });
  $$('#onv [data-oni]').forEach(function(b){ b.onclick = function(){ IGX.onInst = b.getAttribute('data-oni')==='1'; if (IGX.onLv>=7 && !IGX.onInst) IGX.onLv = 6; if (IGX.onLv<1 && IGX.onInst) IGX.onLv = 5; igOnApply(IGX.onLv, true); igOnInspDraw(); }; });
  $$('#onv [data-ont]').forEach(function(b){ b.onclick = function(){ IGX.onTab = b.getAttribute('data-ont'); igOnInspDraw(); }; }); }
function igOnStop(){ (IGX.onTs||[]).forEach(clearTimeout); IGX.onTs = []; }
function igOnUser(lv){ igOnStop(); if (S.archStep>=0){ S.archStep = -1; $$('#onv [data-ol]').forEach(function(el){ el.classList.remove('dim', 'lit'); }); }
  if (lv<7 && IGX.onInst && lv>=6) IGX.onInst = false; IGX.onLv = lv; if (lv>=6) IGX.onTab = 'evolve'; igOnApply(lv, true); igOnInspDraw(); igPlayBar(); }
function igOnIntro(){ igOnStop(); IGX.onLv = 0; igOnApply(0, false); igOnInspDraw();
  [[1, 650], [2, 1800], [3, 2750], [4, 3500], [5, 4550]].forEach(function(s){ IGX.onTs.push(setTimeout(function(){ if (!$('#onv') || S.archStep>=0) return; IGX.onLv = s[0]; igOnApply(s[0], true); igOnInspDraw(); }, s[1])); }); }
function igOnLight(){ var O = igOn(), st = (O.steps||[])[S.archStep], on = st ? (st.light||[]) : null;
  if (st){ igOnStop(); IGX.onLv = st.lv; IGX.onInst = st.lv>=7; if (st.lv>=6) IGX.onTab = 'evolve'; igOnApply(st.lv, true); igOnInspDraw(); }
  $$('#onv [data-ol]').forEach(function(el){ var hit = !!on && on.indexOf(el.getAttribute('data-ol'))>=0; el.classList.toggle('dim', !!on && !hit); el.classList.toggle('lit', hit); });
  if (on && on.length) igOnScroll(); }
function igOnScroll(){ var b = $('#archb'); if (!b) return; var f = function(){ var lit = $$('#onv .on-stage > [data-ol].lit'); if (!lit.length) return; var bb = b.getBoundingClientRect(), t = lit[0].getBoundingClientRect().top, bo = lit[lit.length-1].getBoundingClientRect().bottom;
    if (t < bb.top + 8) b.scrollBy({top:t - bb.top - 8, behavior:'smooth'}); else if (bo > bb.bottom - 10) b.scrollBy({top:Math.min(bo - bb.bottom + 10, t - bb.top - 8), behavior:'smooth'}); }; f(); clearTimeout(IGX.onSS); IGX.onSS = setTimeout(f, 1300); }
function igOnInit(){ var tries = 0;
  (function go(){ if (!$('#onv')) return; if (!igOnDraw()){ if (tries++ < 25) setTimeout(go, 60); return; }
    igOnBind(); var intro = IGX.onIntro || IGX.onLv==null; IGX.onIntro = false;
    if (S.archStep>=0 && igPlayMode()==='on'){ igOnLight(); return; }
    if (intro && !S.skip && S.tour<0) igOnIntro(); else { if (IGX.onLv==null) IGX.onLv = igOn().rest||5; igOnApply(IGX.onLv, false); igOnInspDraw(); } })(); }

/* ========== Business plugin: skills as files ========== */
function igPlugFilesBar(P){ return '<div class="pg-fb"><button type="button" class="btn sm" data-pgf="plugin.json">'+ONI.fold+'Browse the plugin files</button><span>'+(P.files||[]).length+' files in '+esc(P.root||'')+'/ · guidance, skills, toolbox, sources and approvals</span></div>'; }
function igPlugBody(P){ var AP = P.approvers||{};
  var sk = '<div class="pg-sec pg-sk" data-pg="skills"><h4>Skills <em>each skill is a file the agents load when the task calls for it</em></h4><div class="sk-g">'+(P.skills||[]).map(function(s){
      return '<div class="sk-c"><div class="sk-h"><span class="pg-si">'+IGI.spark+'</span><div><b>'+esc(s.name)+'</b><code>'+esc(s.file||'')+'</code></div></div><p>'+esc(s.desc||'')+'</p>'+
        '<div class="sk-m">'+(s.steps?'<span><b>'+s.steps+'</b> steps</span>':'')+((s.tools||[]).length?'<span title="'+esc(s.tools.join(', '))+'"><b>'+s.tools.length+'</b> tools</span>':'')+((s.files||[]).length?'<span><b>'+s.files.length+'</b> files</span>':'')+(s.approval?'<span class="ap">Approval · '+esc(s.approval.toLowerCase())+'</span>':'')+'</div>'+
        ((s.usedBy||[]).length?'<div class="sk-u"><em>Used by</em>'+s.usedBy.map(function(u){ return '<i>'+esc(u)+'</i>'; }).join('')+'</div>':'')+
        '<div class="sk-b">'+(s.file?'<button type="button" class="btn sm primary" data-pgf="'+esc(s.file)+'">Open SKILL.md</button>':'')+(s.files||[]).filter(function(f){ return f!==s.file; }).map(function(f){ return '<button type="button" class="sk-fl" data-pgf="'+esc(f)+'">'+ONI.file+esc(f.split('/').slice(2).join('/'))+'</button>'; }).join('')+'</div></div>'; }).join('')+'</div></div>';
  var tl = '<div class="pg-sec" data-pg="tools"><h4>Tools <em>through the toolboxes, as the signed-in person</em></h4><ul class="pg-list">'+(P.tools||[]).map(function(t){ return '<li><span class="pg-dot" style="background:'+(t.iq?IQC[t.iq]:'#8a8886')+'"></span><div><b>'+esc(t.name)+'</b><span>'+esc(t.desc||(t.iq?IQN[t.iq]:''))+'</span>'+(t.via?'<span class="pg-via">'+esc(t.via)+' · '+esc(t.access||'')+'</span>':'')+'</div>'+(t.approval?'<span class="appr">Approval</span>':'')+'</li>'; }).join('')+'</ul></div>';
  var so = '<div class="pg-sec" data-pg="sources"><h4>Trusted sources</h4><ul class="pg-list">'+(P.sources||[]).map(function(s){ return '<li><span class="pg-dot" style="background:'+IQC[s.iq||'foundry']+'"></span><div><b>'+esc(s.title)+'</b><span>'+esc(s.desc||'')+'</span></div>'+(s.fresh?'<span class="pg-fr">'+esc(s.fresh)+'</span>':'')+'</li>'; }).join('')+'</ul></div>';
  var ap = '<div class="pg-sec" data-pg="approvals"><h4>Approvals and guardrails</h4><div class="pg-aps">'+(P.approvals||[]).map(function(a){ return '<span><b>'+esc(a)+'</b>'+(AP[a]?'<em>'+esc(AP[a])+'</em>':'')+'</span>'; }).join('')+'</div>'+(P.guardrails?'<ul class="pg-gr">'+P.guardrails.map(function(g){ return '<li>'+esc(g)+'</li>'; }).join('')+'</ul>':'')+'</div>';
  return sk + '<div class="pg-two">'+tl+so+'</div>' + ap; }
function igPlugBind(){ igFileClose(); $$('#plugb [data-pgf]').forEach(function(b){ b.onclick = function(){ igFileOpen(b.getAttribute('data-pgf')); }; }); }
function igFileTree(P, cur){ var root = {d:{}, f:[]};
  (P.files||[]).forEach(function(f){ var parts = f.path.split('/'), n = root; parts.slice(0, -1).forEach(function(p){ n.d[p] = n.d[p] || {d:{}, f:[]}; n = n.d[p]; }); n.f.push(f.path); });
  var draw = function(n, depth){ var h = ''; Object.keys(n.d).forEach(function(k){ h += '<li class="fv-fd" style="--d:'+depth+'">'+ONI.fold+esc(k)+'</li>'+draw(n.d[k], depth+1); });
    n.f.forEach(function(p){ h += '<li class="fv-ff'+(p===cur?' on':'')+'" data-pgf="'+esc(p)+'" style="--d:'+depth+'" tabindex="0">'+ONI.file+esc(p.split('/').pop())+'</li>'; }); return h; };
  return '<ul class="fv-tree"><li class="fv-fd root" style="--d:0">'+ONI.fold+esc(P.root||'plugin')+'</li>'+draw(root, 1)+'</ul>'; }
function igHl(path, lines){ var ext = (path.split('.').pop()||'').toLowerCase(), inFm = false;
  var inl = function(s){ return s.replace(/`([^`]+)`/g, '<span class="sx-c">`$1`</span>').replace(/\*\*([^*]+)\*\*/g, '<b class="sx-b">**$1**</b>').replace(/\{\{([^}]+)\}\}/g, '<span class="sx-v">{{$1}}</span>'); };
  return lines.map(function(l, i){ var h = esc(l), c = '';
    if (ext==='md'){ if (l==='---' && (i===0 || inFm)){ inFm = i===0; c = 'sx-m'; } else if (inFm){ h = h.replace(/^([\w-]+):/, '<span class="sx-k">$1</span>:'); c = 'sx-fm'; } else if (/^#{1,6} /.test(l)){ c = 'sx-h'; } else { h = inl(h).replace(/^(\s*)([-*]|\d+\.)\s/, '$1<span class="sx-l">$2</span> '); } }
    else if (ext==='json'){ h = h.replace(/(&quot;[^&]*?&quot;)(\s*:)/g, '<span class="sx-k">$1</span>$2').replace(/(:\s*)(&quot;[^&]*?&quot;)/g, '$1<span class="sx-s">$2</span>'); }
    else if (ext==='yaml' || ext==='yml'){ h = h.replace(/^(\s*)([\w-]+):/, '$1<span class="sx-k">$2</span>:').replace(/^(\s*)- /, '$1<span class="sx-l">-</span> '); }
    return '<div class="ln '+c+'"><i>'+(i+1)+'</i><span>'+(h || '&nbsp;')+'</span></div>'; }).join(''); }
function igFileOpen(path){ var P = IG && IG.plugin, f = P ? (P.files||[]).filter(function(x){ return x.path===path; })[0] : null, b = $('#plugb'); if (!f || !b) return;
  var host = $('#plug') || b.parentNode, v = $('#pgfv'); if (!v){ host.insertAdjacentHTML('beforeend', '<div class="pg-fv" id="pgfv" role="dialog" aria-label="Plugin files"></div>'); v = $('#pgfv'); } v.style.top = (b.offsetTop + 8)+'px';
  IGX.pgf = path; var lines = String(f.body).replace(/\n$/, '').split('\n');
  v.innerHTML = '<div class="fv-h"><span class="fv-ic">'+IGI.plug+'</span><div class="fv-bc">'+esc(P.root||'')+' / '+path.split('/').map(esc).join(' / ')+'</div><span class="fv-tag">Example file · illustrative</span><button type="button" class="btn sm" id="fvCopy">Copy</button><button type="button" class="btn sm" id="fvClose">Close</button></div>'+
    '<div class="fv-b">'+igFileTree(P, path)+'<div class="fv-code" tabindex="0"><div class="fv-ct">'+igHl(path, lines)+'</div></div></div>';
  v.classList.add('on'); var cd = v.querySelector('.fv-code'); if (cd) cd.scrollTop = 0;
  $$('#pgfv .fv-ff').forEach(function(li){ li.onclick = function(){ igFileOpen(li.getAttribute('data-pgf')); }; li.onkeydown = function(ev){ if (ev.key==='Enter') igFileOpen(li.getAttribute('data-pgf')); }; });
  $('#fvClose').onclick = igFileClose; $('#fvCopy').onclick = function(){ igCopy(f.body, $('#fvCopy')); }; }
function igFileClose(){ var v = $('#pgfv'); if (v) v.classList.remove('on'); IGX.pgf = null; }
function igCopy(text, btn){ var done = function(){ if (!btn) return; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = 'Copy'; }, 1400); };
  var fb = function(){ var ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); } catch (e) {} ta.remove(); done(); };
  try { if (navigator.clipboard && window.isSecureContext){ navigator.clipboard.writeText(text).then(done, fb); return; } } catch (e) {} fb(); }

/* ========== Agent details inside Harness and models ========== */
function igStage(a){ return ((STAGES.filter(function(s){ return s.k===a.stage; })[0])||{}).l || ''; }
function igHarnessDetails(a, card){ if (!IG || !a || !card) return;
  var hd = card.querySelector('.hc-h > div'); if (hd && !hd.querySelector('.ig-hrole')) hd.insertAdjacentHTML('beforeend', '<div class="ig-hrole">'+esc(a.role||'')+'</div><div class="ig-hmeta"><span>'+esc(igStage(a))+'</span><span>'+esc(igRsDur(a))+' of work on this '+RN()+'</span><span>'+agLines(a).length+' reasoning steps</span><span>'+(a.findings||[]).length+' findings</span></div>');
  var F = a.findings||[], wp = a.workProduct ? '<b>Work product</b><b class="ig-wpt">'+esc(a.workProduct.title)+'</b><ul>'+a.workProduct.lines.slice(0, 4).map(function(l){ return '<li>'+esc(l)+'</li>'; }).join('')+'</ul>'
    : (F.length ? '<b>What it found</b><ul>'+F.slice(0, 3).map(function(f){ return '<li>'+(f.iq?iqChip(f.iq)+' ':'')+esc(f.text||f)+'</li>'; }).join('')+'</ul>' : '<b>Work product</b><p class="mut">It reports to the team.</p>');
  var det = '<div class="ig-hd"'+NEWA+'><div class="ig-hdt">Agent details</div><div class="ig-hdg">'+
    '<div class="ig-hdc"><b>What it did on this '+RN()+'</b><p>'+esc(a.did || igRsDid(a))+'</p></div>'+
    '<div class="ig-hdc"><b>Toolboxes and tools</b><div class="ig-tbs">'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span>'; }).join('')+'</div><div class="ig-tls">'+(a.tools||[]).map(function(t){ return '<i>'+esc(t)+'</i>'; }).join('')+'</div></div>'+
    '<div class="ig-hdc">'+wp+'</div>'+
    '<div class="ig-hdc"><b>Hands off</b><p>'+(a.handoff ? hoBody(a.handoff, {}, false) : esc('Last in the chain: it keeps watching and reports to the team.'))+'</p></div></div></div>';
  var stay = card.querySelector('.hstay'); if (stay) stay.insertAdjacentHTML('beforebegin', det); else card.insertAdjacentHTML('beforeend', det);
  igAgentsGlance(); }
function igAgentsGlance(){
  $$('#archb .hli').forEach(function(b){ var ag = agent(b.getAttribute('data-ha')), sp = b.querySelector('span'); if (ag && sp && !sp.getAttribute('data-ig')){ sp.setAttribute('data-ig', '1'); sp.textContent = igStage(ag)+' · '+sp.textContent; } });
  var hw = $('#archb .hw'); if (!hw || hw.querySelector('.ig-agl')) return; var AC = ((IG.harness||{}).access)||{}, lab = {}; (AC.options||[]).forEach(function(o){ lab[o.k] = o.l; });
  hw.insertAdjacentHTML('beforeend', '<details class="ig-agl"'+NEWA+'><summary>Compare all agents side by side</summary><div class="ig-aglb"><table class="ad"><thead><tr><th>Agent</th><th>Step</th><th>Runtime</th><th>Harness</th><th>Model</th><th>Toolboxes and tools</th><th>Context</th><th>Reaches the ontology through</th></tr></thead><tbody>'+
    AG.map(function(a){ var k = (AC.byAgent||{})[a.id]; return '<tr><td><b>'+esc(a.name)+'</b><br><span class="mut">'+esc(a.role||'')+'</span></td><td>'+esc(igStage(a))+'</td><td>'+rtChip(a.runtime)+'</td><td>'+esc(fwName(a))+'</td><td>'+mdChip(a.model)+'</td><td>'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span> '; }).join('')+'<div class="ig-tls sm">'+(a.tools||[]).map(function(t){ return '<i>'+esc(t)+'</i>'; }).join('')+'</div></td><td>'+(a.iq||[]).map(iqChip).join(' ')+'</td><td>'+esc(k ? (lab[k]||k) : 'Not needed')+'</td></tr>'; }).join('')+
    '</tbody></table></div></details>'); if (typeof igAgl7==='function') igAgl7(); }

function igBoot5(){ if (!IG) return;
  if (typeof ARCH_TABS!=='undefined'){ ARCH_TABS = ARCH_TABS.filter(function(t){ return t.k!=='details'; }); ARCH_TABS.forEach(function(t){ if (t.k==='harness') t.l = 'Agent details · harness and models'; }); }
  document.addEventListener('keydown', function(e){ if (e.key==='Escape' && $('#pgfv.on')){ e.stopPropagation(); e.preventDefault(); igFileClose(); } }, true);
  window.addEventListener('resize', function(){ clearTimeout(IGX.onR); IGX.onR = setTimeout(function(){ if ($('#onv')) igOnDraw(); }, 150); }); }

/* Microsoft IQ preview: a Web IQ tab in How it works, next to Foundry IQ, framed on the use case:
   how one question becomes cited evidence, what Web IQ provides, where it is used, and how it compares with open web search. */
var WQI = {
  globe: igSvg('<circle cx="10" cy="10" r="7.3"/><ellipse cx="10" cy="10" rx="3.2" ry="7.3"/><path d="M2.7 10h14.6M4 6.2h12M4 13.8h12"/>', 15),
  lock: igSvg('<rect x="4.6" y="9" width="10.8" height="7.6" rx="1.6"/><path d="M7.1 9V6.8a2.9 2.9 0 015.8 0V9"/>', 12),
  send: igSvg('<path d="M3 10h12.5M11.5 6l4 4-4 4"/>', 14),
  funnel: igSvg('<path d="M3 4h14l-5.4 6.6V16l-3.2-1.6v-3.8z"/>', 13),
  heart: igSvg('<path d="M10 16.5s-6-3.6-6-8a3.4 3.4 0 016-2.2A3.4 3.4 0 0116 8.5c0 4.4-6 8-6 8z"/><path d="M8 9.4h4M10 7.4v4"/>', 15),
  news: igSvg('<rect x="3" y="4" width="11" height="12" rx="1.5"/><path d="M14 7h3v7.5a1.5 1.5 0 01-3 0M5.5 7h6M5.5 10h6M5.5 13h4"/>', 15),
  page: igSvg('<path d="M5 2.5h7l3.5 3.5v11.5H5z"/><path d="M12 2.5V6h3.5M7.5 10h5M7.5 13h5"/>', 15),
  pin: igSvg('<path d="M10 17.5s-5-5.2-5-9a5 5 0 0110 0c0 3.8-5 9-5 9z"/><circle cx="10" cy="8.5" r="1.8"/>', 15),
  sun: igSvg('<circle cx="8" cy="8" r="3"/><path d="M8 2v1.4M2 8h1.4M12.6 8H14M3.8 3.8l1 1M11.2 4.8l1-1M3.8 12.2l1-1"/><path d="M9.5 16.5h6a2.5 2.5 0 00-.4-5 3.4 3.4 0 00-5.8 1.3"/>', 15),
  img: igSvg('<rect x="3" y="4" width="14" height="12" rx="2"/><circle cx="7.5" cy="8.5" r="1.5"/><path d="M3.5 14l4.2-3.6 3 2.6 2.3-2 3.5 3"/>', 15),
  vid: igSvg('<rect x="2.5" y="5" width="11" height="10" rx="2"/><path d="M13.5 9l4-2.4v6.8l-4-2.4"/>', 15),
  key: igSvg('<circle cx="7" cy="10" r="3.2"/><path d="M10.2 10H18M15 10v3M17.4 10v2"/>', 15),
  cart: igSvg('<path d="M2.5 3.5h2.2l1.8 9h9l1.5-6.5H5.6"/><circle cx="8" cy="16" r="1.2"/><circle cx="14.5" cy="16" r="1.2"/>', 15),
  eye: igSvg('<path d="M1.8 10s3-5.5 8.2-5.5S18.2 10 18.2 10s-3 5.5-8.2 5.5S1.8 10 1.8 10z"/><circle cx="10" cy="10" r="2.4"/><path d="M3.5 16.5l13-13"/>', 15),
  shield: igSvg('<path d="M10 2l6.5 2.6v4.7c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V4.6z"/><path d="M7 10l2.2 2.2L13.3 8"/>', 14),
  id: igSvg('<rect x="2.5" y="4.5" width="15" height="11" rx="2"/><circle cx="7.5" cy="9.5" r="1.8"/><path d="M5 13.2c.6-1.2 1.5-1.7 2.5-1.7s1.9.5 2.5 1.7M12 8.5h3.5M12 11.5h2.5"/>', 15),
  code: igSvg('<path d="M7 6l-4 4 4 4M13 6l4 4-4 4"/>', 15),
  x: igSvg('<path d="M5.5 5.5l9 9M14.5 5.5l-9 9"/>', 12),
  passes: igSvg('<path d="M4 10a6 6 0 0110.3-4.2M16 10a6 6 0 01-10.3 4.2"/><path d="M14.6 2.8v3.3h-3.3M5.4 17.2v-3.3h3.3"/>', 13)
};
var WQC = {auto:'bolt', adv:'passes', scope:'funnel', health:'heart', news:'news', browse:'page', places:'pin', weather:'sun', lic:'key', commerce:'cart'};
var WQT = {web:'globe', news:'news', images:'img', videos:'vid', places:'pin', weather:'sun'};
var WQK = {phi:'lock', zql:'eye', cite:'check', crawl:'shield', id:'id'};
function wqIcon(k){ return WQI[k] || IGI[k] || WQI.globe; }
function igWebOn(){ return (IG && IG.webiq) || null; }
/* tab names over a short line, so seven tabs fit in one row */
function igTabLabel(l){ l = String(l||''); var i = l.indexOf(' · '); return i<0 ? '<b>'+esc(l)+'</b>' : '<b>'+esc(l.slice(0, i))+'</b><span class="tsub"><i class="tsep"> · </i>'+esc(l.slice(i+3))+'</span>'; }
function igWqMark(t, w){ var h = esc(t||''); if (!w) return h; return h.split(esc(w)).join('<mark>'+esc(w)+'</mark>'); }

/* ---------- the tab ---------- */
function igWebRender(){ var W = igWebOn(); if (!W) return renderPlatformX(); if (!S.wqView) S.wqView = 'answer'; var v = S.wqView;
  var h = '<div class="fq wq" id="wq" data-wv="'+esc(v)+'"><div class="fq-h wq-h"><h3>'+esc(W.h3)+' <span>'+esc(W.h3span)+'</span></h3><div class="fq-sw wq-sw" role="tablist" aria-label="Web IQ view">'+
    W.views.map(function(x){ var on = x[0]===v; return '<button role="tab" data-wqv="'+x[0]+'" class="'+(on?'on':'')+'" aria-selected="'+on+'">'+esc(x[1])+'</button>'; }).join('')+'</div>'+
    '<p><b>'+esc(W.lead)+'</b> '+esc(W.intro)+'</p>'+(W.status?'<span class="wq-st">'+esc(W.status)+'</span>':'')+'</div>';
  h += v==='provides' ? igWqProvides() : (v==='used' ? igWqUsed() : (v==='versus' ? igWqVersus() : (v==='try' ? igWqTry() : igWqAnswer())));
  h += '<p class="concept">'+esc(W.concept||'')+'</p></div>';
  $('#archb').innerHTML = h;
  $$('#wq [data-wqv]').forEach(function(b){ b.onclick = function(){ S.wqView = b.getAttribute('data-wqv'); S.archStep = -1; $('#archb').scrollTop = 0; igWebRender(); igPlayBar(); }; });
  igWqInit(v); }
function igWqInit(v){ var r = $('#wq'); if (!r) return; r.classList.add('intro'); clearTimeout(IGX.wqI); IGX.wqI = setTimeout(function(){ var x = $('#wq'); if (x) x.classList.remove('intro'); }, 1500);
  if (v==='answer'){ var tries = 0; (function go(){ if (!$('#wqa')) return; if (!igWqDraw()){ if (tries++ < 25) setTimeout(go, 60); return; } if (S.archStep>=0) igWqLight(); })(); }
  if (v==='used') igWqUsedBind();
  if (v==='try') igWqTryBind(); }

/* ---------- How it answers: one question, from the agent to cited evidence ---------- */
function igWqAnswer(){ var W = igWebOn(), A = W.ask||{}, B = A.browse||{}, N = A.answer||{}, SC0 = A.scope||{};
  var q = '<div class="wq-card wq-q" data-wq="q" style="--o:0"><div class="wq-qh"><span class="wq-av">'+lg('foundry','sm')+'</span><div><b>'+esc(A.who)+'</b><span>'+esc(A.kind)+'</span></div><em class="wq-need">'+esc(A.need)+'</em></div>'+
    '<p class="wq-qq">\u201c'+esc(A.question)+'\u201d</p><div class="wq-ctx">'+WQI.lock+'<span>'+esc(A.context)+'</span></div>'+
    (A.split ? '<div class="wq-split"><span>'+esc(A.splitTitle||'')+'</span><div>'+A.split.map(function(x){ return '<i class="'+esc(x.iq)+(x.on?' on':'')+'"><em>'+esc(x.l)+'</em>'+iqChip(x.iq)+'</i>'; }).join('')+'</div></div>' : '')+'</div>';
  var pv = '<div class="wq-card wq-priv" data-wq="priv" style="--o:1"><div class="wq-pk"><span class="wq-lbl">'+WQI.lock+esc(A.keptTitle)+'</span><div class="wq-kc">'+
    (A.kept||[]).map(function(k, i){ return '<span style="--k:'+i+'"><em>'+esc(k.l)+'</em><b>'+esc(k.v)+'</b>'+WQI.lock+'</span>'; }).join('')+'</div></div>'+
    '<div class="wq-ps"><span class="wq-lbl out">'+WQI.send+esc(A.sentTitle)+'</span><div class="wq-sent" id="wqsent">'+WQI.globe+'<b>'+esc(A.sent)+'</b></div><p>'+esc(A.privacy)+'</p></div></div>';
  var call = '<div class="wq-card wq-call" data-wq="call" style="--o:2"><span class="wq-lbl">'+WQI.code+'The call</span><div class="wq-th">'+lg('foundry','sm')+'<div><b>'+esc(A.toolbox)+'</b><span>'+esc(A.toolNote)+'</span></div></div>'+
    '<ul class="wq-tl">'+(A.tools||[]).map(function(t){ return '<li><code>'+esc(t[0])+'</code><span>'+esc(t[1])+'</span></li>'; }).join('')+'</ul><div class="wq-ep">'+esc(A.endpoint)+'</div><div class="fv-ct wq-code">'+igHl('request.json', A.request)+'</div></div>';
  var hub = '<div class="wq-card wq-hub" data-wq="call scope hub" style="--o:3"><div class="wq-hh"><span class="wq-logo">'+WQI.globe+'</span><div><b>'+esc(A.hub)+'</b><span>mode <code>'+esc(A.mode)+'</code> · one call</span></div></div>'+
    '<div class="wq-types">'+(A.types||[]).map(function(t, i){ return '<span class="wq-ty'+(t.on?' on':'')+'" style="--k:'+i+'" title="'+esc(t.on ? 'Requested for this question' : 'Not requested for this question')+'">'+wqIcon(WQT[t.k])+esc(t.l)+'</span>'; }).join('')+'</div><p class="wq-tn">'+esc(A.typesNote)+'</p>'+
    '<div class="wq-scope" data-wq="scope"><div class="wq-sh">'+WQI.funnel+'<b>Scope</b><code>'+esc(SC0.name||'')+'</code></div><div class="wq-inc">'+(SC0.include||[]).map(function(x, i){ return '<span style="--k:'+i+'">'+IGI.check+esc(x)+'</span>'; }).join('')+'</div>'+
    '<div class="wq-out"><em>Out of scope</em>'+(SC0.out||[]).map(function(x, i){ return '<span style="--k:'+i+'">'+esc(x)+'</span>'; }).join('')+'</div><p>'+esc(SC0.note||'')+'</p></div><div class="wq-health">'+WQI.heart+'<span>'+esc(A.health)+'</span></div></div>';
  var ps = '<div class="wq-card wq-pass" data-wq="passes" style="--o:4"><span class="wq-lbl">'+WQI.passes+'Auto Advanced · retrieval passes</span><ol class="wq-pl">'+
    (A.passes||[]).map(function(p, i){ return '<li class="'+esc(p.k)+'" style="--k:'+i+'"><span class="wq-pt">'+esc(p.t)+'</span><div>'+(p.k==='rw' ? '<code>'+esc(p.q)+'</code>' : '<b>'+esc(p.q)+'</b>')+(p.got ? '<ul>'+p.got.map(function(g){ return '<li>'+esc(g)+'</li>'; }).join('')+'</ul>' : '')+'</div></li>'; }).join('')+'</ol></div>';
  var ev = '<div class="wq-evs" data-wq="ev" style="--o:5"><span class="wq-lbl">'+IGI.check+'Cited passages returned</span><div class="wq-evg">'+(A.evidence||[]).map(function(e, i){
      return '<div class="wq-ev" style="--k:'+i+'"><div class="wq-eh"><span class="wq-et">'+esc(e.type)+'</span><b>'+esc(e.src)+'</b><span class="wq-in">'+IGI.check+'In scope</span></div><code class="wq-dom">'+esc(e.dom)+esc(e.path||'')+'</code><div class="wq-tt">'+esc(e.title)+'</div>'+
        '<p>\u201c'+igWqMark(e.text, e.mark || B.mark || '')+'\u201d</p><div class="wq-em">'+(e.meta||[]).map(function(m){ return '<span>'+esc(m)+'</span>'; }).join('')+'</div></div>'; }).join('')+'</div></div>';
  var br = '<div class="wq-card wq-br" data-wq="browse" style="--o:6"><div class="wq-bh">'+WQI.page+'<b>'+esc(B.t)+'</b><code>browse</code></div><div class="wq-url">'+esc(B.url)+'</div>'+
    '<div class="wq-doc"><b>'+esc(B.head||'')+'</b><p>'+igWqMark(B.text, B.mark)+'</p></div><p class="wq-bn">'+esc(B.note)+'</p></div>';
  var an = '<div class="wq-card wq-ans" data-wq="ans" style="--o:7"><span class="wq-lbl">'+esc(N.who)+'</span><div class="wq-ag"><div class="wq-parts">'+(N.parts||[]).map(function(p, i){ return '<div class="wq-part '+esc(p.iq)+'" style="--k:'+i+'">'+iqChip(p.iq)+'<b>'+esc(p.t)+'</b><span>'+esc(p.c)+'</span></div>'; }).join('')+'</div>'+
    '<span class="wq-arr">'+WQI.send+'</span><div class="wq-res">'+IGI.check+'<b>'+esc(N.text)+'</b></div></div></div>';
  return '<div class="wqa" id="wqa"><svg class="wqa-svg" id="wqsvg" aria-hidden="true"></svg><div class="wqa-r1">'+q+pv+'</div><div class="wqa-r2">'+call+hub+ps+'</div><div class="wqa-r3">'+ev+br+'</div>'+an+'</div>'; }
function igWqHC(x1, y1, x2, y2){ var m = (x1+x2)/2; return 'M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+m.toFixed(1)+' '+y1.toFixed(1)+' '+m.toFixed(1)+' '+y2.toFixed(1)+' '+x2.toFixed(1)+' '+y2.toFixed(1); }
function igWqDraw(){ var r = $('#wqa'), sv = $('#wqsvg'); if (!r || !sv || !r.offsetWidth) return false;
  var P = function(sel){ var el = r.querySelector(sel); return el && el.offsetWidth ? igOff(el, r) : null; };
  var q = P('.wq-q'), sn = P('#wqsent'), c = P('.wq-call'), h = P('.wq-hub'), ps = P('.wq-pass'), ev = P('.wq-evs'), br = P('.wq-br'), an = P('.wq-ans');
  if (!q || !sn || !c || !h || !ps || !ev || !br || !an) return false;
  var L = [], cx = c.x + c.w/2, hy = h.y + 34, py = ps.y + 34;
  L.push({k:'call', d:igVC(cx, q.y + q.h, cx, c.y)});
  L.push({k:'priv', d:igVC(sn.x + sn.w*0.35, sn.y + sn.h, h.x + h.w*0.62, h.y)});
  L.push({k:'call', d:igWqHC(c.x + c.w, hy, h.x, hy)});
  L.push({k:'hub passes', d:igWqHC(h.x + h.w, py, ps.x, py)});
  L.push({k:'ev', d:igVC(ps.x + ps.w*0.3, ps.y + ps.h, ev.x + ev.w*0.8, ev.y)});
  L.push({k:'browse', d:igWqHC(ev.x + ev.w, ev.y + 64, br.x, br.y + 64)});
  L.push({k:'ans', d:igVC(ev.x + ev.w*0.45, ev.y + ev.h, an.x + an.w*0.3, an.y)});
  L.push({k:'ans', d:igVC(br.x + br.w*0.5, br.y + br.h, an.x + an.w*0.72, an.y)});
  var W = r.offsetWidth, H = r.offsetHeight;
  sv.setAttribute('width', W); sv.setAttribute('height', H); sv.setAttribute('viewBox', '0 0 '+W+' '+H);
  sv.innerHTML = '<defs><marker id="wqm" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#D69A00"/></marker></defs>'+
    L.map(function(l, i){ return '<g class="wl" data-wq="'+l.k+'" style="--i:'+i+'"><path class="lb" d="'+l.d+'"/><path class="lf" d="'+l.d+'" marker-end="url(#wqm)"/></g>'; }).join('');
  return true; }
var WQG = {priv:'priv', call:'call', scope:'scope', hub:'hub', passes:'pass', ev:'evs', browse:'br', ans:'ans'};
function igWqGo(ks){ String(ks||'').split(' ').forEach(function(k){ var el = (k && WQG[k]) ? $('#wqa .wq-'+WQG[k]) : null;
  if (!el) return; el.classList.remove('go'); void el.offsetWidth; el.classList.add('go'); }); }
function igWqLight(){ var W = igWebOn(), st = (W.steps||[])[S.archStep], on = st ? (st.light||[]) : null; if (!$('#wqa')) return;
  $$('#wqa [data-wq]').forEach(function(el){ var ks = String(el.getAttribute('data-wq')).split(' '), hit = !!on && ks.some(function(k){ return on.indexOf(k)>=0; }); el.classList.toggle('dim', !!on && !hit); el.classList.toggle('lit', hit); });
  if (st && st.anim) igWqGo(st.anim);
  if (on && on.length) igWqScroll(); }
function igWqScroll(){ var b = $('#archb'); if (!b) return; var f = function(){ var lit = $$('#wqa .lit').filter(function(e){ return String(e.tagName).toLowerCase()!=='g'; }); if (!lit.length) return;
    var bb = b.getBoundingClientRect(), t = Math.min.apply(null, lit.map(function(e){ return e.getBoundingClientRect().top; })), bo = Math.max.apply(null, lit.map(function(e){ return e.getBoundingClientRect().bottom; }));
    if (t < bb.top + 8) b.scrollBy({top:t - bb.top - 8, behavior:'smooth'}); else if (bo > bb.bottom - 10) b.scrollBy({top:Math.min(bo - bb.bottom + 10, t - bb.top - 8), behavior:'smooth'}); };
  f(); clearTimeout(IGX.wqS); IGX.wqS = setTimeout(f, 900); }

/* ---------- What it provides ---------- */
function igWqConIcon(k){ if (k==='mcp') return lg('mcp','sm'); if (k==='foundry') return lg('foundry','sm'); if (k==='iq') return '<span class="wq-4">'+['work','fabric','foundry','web'].map(function(x){ return '<i style="background:'+IQC[x]+'"></i>'; }).join('')+'</span>'; return '<span class="lgo sm">'+WQI.code+'</span>'; }
function igWqProvides(){ var W = igWebOn(), se = !!W.status;
  var caps = '<span class="wq-lbl">'+WQI.globe+esc(W.capsTitle||'')+'</span><div class="wqp-g">'+W.caps.map(function(c, i){
      return '<div class="wqp-c'+(c.opt?' opt':'')+'" data-cap="'+esc(c.k)+'" style="--k:'+i+'"><div class="wqp-ch"><span class="wqp-ic">'+wqIcon(WQC[c.k])+'</span><b>'+esc(c.name)+'</b>'+
        (c.opt?'<em class="wqp-opt">'+(c.k==='places'?'Option':'Also available')+'</em>':'')+'</div>'+(se && c.st ? '<i class="wqp-st'+(/preview|confirm/i.test(c.st)?' pv':'')+'">'+esc(c.st)+'</i>' : '')+
        '<p>'+esc(c.d)+'</p><div class="wqp-here"><span>In this '+RN()+'</span>'+esc(c.here)+'</div></div>'; }).join('')+'</div>';
  var ctl = '<div class="wqp-sec"><span class="wq-lbl">'+WQI.shield+'Enterprise controls</span><div class="wqp-ctl">'+W.controls.map(function(c, i){ return '<div style="--k:'+i+'"><span class="wqp-ic">'+wqIcon(WQK[c.k])+'</span><b>'+esc(c.t)+'</b><span>'+esc(c.d)+'</span></div>'; }).join('')+'</div></div>';
  var con = '<div class="wqp-sec"><span class="wq-lbl">'+WQI.code+'Ways to connect</span><div class="wqp-con">'+W.connect.map(function(c){ return '<div>'+igWqConIcon(c.k)+'<b>'+esc(c.t)+'</b><span>'+esc(c.d)+'</span></div>'; }).join('')+'</div></div>';
  var pf = (W.perf||[]).length ? '<div class="wqp-sec"><span class="wq-lbl">'+IGI.bolt+'Built for agents</span><div class="wqp-pf">'+W.perf.map(function(p){ return '<div><b>'+esc(p.v)+'</b><span>'+esc(p.l)+'</span></div>'; }).join('')+'</div></div>' : '';
  var Pr = W.pricing, pr = Pr ? '<div class="wqp-sec wqp-pr"><span class="wq-lbl">'+esc(Pr.title)+'</span><table>'+Pr.rows.map(function(r){ return '<tr><td>'+esc(r[0])+'</td><td>'+esc(r[1])+'</td></tr>'; }).join('')+'</table><ul>'+Pr.notes.map(function(n){ return '<li>'+esc(n)+'</li>'; }).join('')+'</ul><small>'+esc(Pr.src)+'</small></div>' : '';
  return '<div class="wqp">'+caps+'<div class="wqp-b"><div class="wqp-bl">'+ctl+con+'</div><div class="wqp-br">'+pf+pr+'</div></div></div>'; }

/* ---------- Where it's used ---------- */
function igWqUsed(){ var U = igWebOn().used;
  var rows = U.rows.map(function(r, i){ var lo = r.logo==='voice' ? '<span class="lgo sm">'+IGI.phone+'</span>' : (r.logo==='web' ? '<span class="lgo sm wq-gl">'+WQI.globe+'</span>' : lg(r.logo,'sm'));
    return '<div class="wqu-r'+(r.opt?' opt':'')+'" data-sc="'+esc(r.scope)+'" style="--k:'+i+'"><div class="wqu-w">'+lo+'<div><b>'+esc(r.who)+'</b><span>'+esc(r.kind)+'</span></div>'+(r.opt?'<em class="wqp-opt">Option</em>':'')+'</div>'+
      '<div class="wqu-a"><span>Asks</span>\u201c'+esc(r.asks)+'\u201d</div><div class="wqu-h">'+r.how.map(function(x){ return '<i>'+esc(x)+'</i>'; }).join('')+'<code>'+WQI.funnel+esc(r.scope)+'</code></div>'+
      '<div class="wqu-y"><b>'+esc(r.when)+'</b><span>'+esc(r.why)+'</span>'+(r.via?'<small>Through the '+esc(r.via)+'</small>':'')+'</div></div>'; }).join('');
  var none = '<div class="wqu-none"><span class="wq-lbl">'+WQI.x+'Not using Web IQ in this '+RN()+'</span><div>'+U.none.map(function(n){ return '<span><b>'+esc(n.who)+'</b>'+esc(n.why)+'</span>'; }).join('')+'</div></div>';
  var sc = U.scopes.map(function(s, i){ return '<div class="wqu-s'+(s.exc?' exc':'')+'" data-sc="'+esc(s.exc ? '*' : s.name)+'" style="--k:'+i+'"><div class="wqu-sh">'+(s.exc?IGI.block:WQI.funnel)+'<code>'+esc(s.name)+'</code></div>'+
      (s.inc?'<div class="wq-inc">'+s.inc.map(function(x){ return '<span>'+IGI.check+esc(x)+'</span>'; }).join('')+'</div>':'')+'<p>'+esc(s.owner)+'</p><small>Used by '+esc(s.by)+'</small></div>'; }).join('');
  var gd = '<ul class="wqu-g">'+U.guard.map(function(g){ return '<li>'+IGI.check+'<span>'+esc(g)+'</span></li>'; }).join('')+'</ul>';
  return '<div class="wqu"><div class="wqu-l"><span class="wq-lbl">'+WQI.globe+esc(U.title)+'</span>'+rows+none+'</div><div class="wqu-rt"><span class="wq-lbl">'+WQI.funnel+'Scopes the team manages</span>'+sc+'<span class="wq-lbl wq-mt">'+WQI.shield+'Guardrails</span>'+gd+'</div></div>'; }
function igWqUsedBind(){ $$('#wq .wqu-r, #wq .wqu-s').forEach(function(el){ var k = el.getAttribute('data-sc'); el.onmouseenter = function(){ igWqScHi(k); }; el.onmouseleave = function(){ igWqScHi(null); }; }); }
function igWqScHi(k){ var r = $('#wq'); if (!r) return; r.classList.toggle('schl', !!k && k!=='*');
  $$('#wq .wqu-r, #wq .wqu-s').forEach(function(el){ var v = el.getAttribute('data-sc'); el.classList.toggle('schi', !!k && k!=='*' && (v===k || v==='*')); }); }

/* ---------- Versus open web search ---------- */
function igWqVersus(){ var V = igWebOn().versus;
  var row = function(l, a, b, i, cls){ return '<div class="wqv-r'+(cls?' '+cls:'')+'" style="--k:'+i+'"><span class="wqv-l">'+esc(l)+'</span><div class="a">'+WQI.x+'<span>'+esc(a)+'</span></div><div class="b">'+IGI.check+'<span>'+esc(b)+'</span></div></div>'; };
  return '<div class="wqv"><div class="wqv-hd"><span></span><div class="a"><b>'+esc(V.a)+'</b><i>'+esc(V.aNote)+'</i></div><div class="b"><span class="wq-logo">'+WQI.globe+'</span><b>'+esc(V.b)+'</b></div></div>'+
    V.rows.map(function(r, i){ return row(r.l, r.a, r.b, i); }).join('')+row(V.land, V.landA, V.landB, V.rows.length, 'land')+'</div>'; }

/* ---------- Test it in the Web IQ Playground: this demo's own questions, one card per vertical. A link out, never a call ---------- */
var WQY = {auto:'bolt', web:'globe', videos:'vid', browse:'page', news:'news', images:'img', places:'pin'};
function igWqQ(lbl, text, id){ return '<div class="wqg-q">'+(lbl?'<em>'+esc(lbl)+'</em>':'')+'<code>'+esc(text)+'</code><button type="button" class="btn sm wqg-cp" data-wqcp="'+esc(id)+'" aria-label="Copy '+esc(lbl||'query')+'">'+(typeof I7!=='undefined'?I7.copy:'')+'<span>Copy</span></button></div>'; }
function igWqTry(){ var P = igWebOn().playground || {}, T = P.tests || [], X = typeof I7!=='undefined' ? I7.ext : '';
  var card = function(t, i){ var main = '<div class="wqg-ch"><span class="wqp-ic">'+wqIcon(WQY[t.k])+'</span><b>'+esc(t.name)+'</b><em class="wqg-f">'+esc(t.field)+'</em></div>'+
      '<p class="wqg-d">\u201c'+esc(t.d)+'\u201d</p>'+(t.url ? igWqQ('URL', t.url, i+':url')+igWqQ('Query', t.q, i+':q') : igWqQ('', t.q, i+':q'))+(t.tip ? '<p class="wqg-tip">'+IGI.bolt+'<span>'+esc(t.tip)+'</span></p>' : '');
    var side = '<div class="wqg-lk"><span>Look for</span>'+esc(t.look)+'</div><div class="wqp-here'+(t.here?'':' none')+'"><span>In this '+RN()+'</span>'+esc(t.here || P.notUsed || '')+
      ((t.by||[]).length ? '<div class="wqg-by">'+t.by.map(function(b){ return '<i>'+esc(b)+'</i>'; }).join('')+'</div>' : '')+'</div>';
    return '<div class="wqg-c'+(t.k==='auto'?' lead':'')+'" data-wqg="'+esc(t.k)+'" style="--k:'+i+'">'+(t.k==='auto' ? '<div>'+main+'</div><div>'+side+'</div>' : main+side)+'</div>'; };
  return '<div class="wqg" id="wqg"><div class="wqg-h"><div class="wqg-hl"><span class="wq-logo">'+WQI.globe+'</span><div><b>'+esc(P.title)+'</b><span>'+esc(P.lead)+'</span></div></div>'+
    '<a class="btn primary wqg-open" href="'+esc(P.url)+'" target="_blank" rel="noopener noreferrer">'+esc(P.link)+X+'</a></div>'+
    '<ol class="wqg-st">'+(P.steps||[]).map(function(s, i){ return '<li><b>'+(i+1)+'</b><span>'+esc(s)+'</span></li>'; }).join('')+'</ol>'+
    '<div class="wqg-g">'+T.map(card).join('')+'</div>'+
    (P.quote ? '<blockquote class="wqg-qt">\u201c'+esc(P.quote.text)+'\u201d <a href="'+esc(P.quote.u)+'" target="_blank" rel="noopener noreferrer">'+esc((P.product||{}).t||'Microsoft Web IQ')+X+'</a></blockquote>' : '')+
    '<div class="wqg-ft"><span>'+WQI.lock+esc(P.rule||'')+'</span><span>'+esc(P.linkOut||'')+'</span><span>'+esc(P.descNote||'')+' <a href="'+esc(P.portal||P.url)+'" target="_blank" rel="noopener noreferrer">Web IQ portal'+X+'</a></span></div></div>'; }
function igWqTryBind(){ var T = (igWebOn().playground||{}).tests || [];
  $$('#wqg [data-wqcp]').forEach(function(b){ b.onclick = function(){ var p = String(b.getAttribute('data-wqcp')).split(':'), t = T[+p[0]]; if (!t) return; var lbl = b.querySelector('span');
    igCopy(p[1]==='url' ? t.url : t.q, lbl || b); }; }); }

function igBoot6(){ if (!igWebOn() || typeof ARCH_TABS==='undefined') return;
  if (!ARCH_TABS.some(function(t){ return t.k==='web'; })){ var fi = -1; ARCH_TABS.forEach(function(t, i){ if (t.k==='foundry') fi = i; }); ARCH_TABS.splice(fi>=0 ? fi+1 : ARCH_TABS.length, 0, {k:'web', l:igWebOn().label || 'Web IQ · what is happening in the world'}); }
  window.addEventListener('resize', function(){ clearTimeout(IGX.wqR); IGX.wqR = setTimeout(function(){ if ($('#wqa')) igWqDraw(); }, 150); }); }

/* Microsoft IQ preview: each answer comes out of its reasoning step, faster messages and shorter simple work,
   Power BI MCP and Bring data anywhere with an ontology example, every Foundry IQ knowledge source, how knowledge graphs work,
   learning picks on every How it works tab, an editable Compare all agents table and editable rubric evaluators. */
var I7 = {
  book: igSvg('<path d="M3.5 4.6c2.2-.9 4.4-.9 6.5.6 2.1-1.5 4.3-1.5 6.5-.6v11c-2.2-.9-4.4-.9-6.5.6-2.1-1.5-4.3-1.5-6.5-.6z"/><path d="M10 5.2v11"/>', 15),
  copy: igSvg('<rect x="6.5" y="6.5" width="10" height="10.5" rx="2"/><path d="M13.5 6.5V4.8a1.8 1.8 0 00-1.8-1.8H4.8A1.8 1.8 0 003 4.8v7a1.8 1.8 0 001.8 1.8h1.7"/>', 13),
  pen: igSvg('<path d="M12.8 3.6l3.6 3.6-9.2 9.2-4.2.6.6-4.2z"/><path d="M11.2 5.2l3.6 3.6"/>', 13),
  file: igSvg('<path d="M5 2.8h6.4L15.5 7v10.2H5z"/><path d="M11.2 2.8V7h4.3"/>', 16),
  plus: igSvg('<path d="M10 4.5v11M4.5 10h11"/>', 13),
  ret: igSvg('<path d="M5.5 3.5v6.4a2.3 2.3 0 002.3 2.3H16"/><path d="M12.8 9L16 12.2l-3.2 3.2"/>', 13),
  back: igSvg('<path d="M12.5 4.5L7 10l5.5 5.5"/>', 15),
  ext: igSvg('<path d="M11.5 3.5h5v5"/><path d="M16.5 3.5L9 11"/><path d="M14.5 11.5v4a1 1 0 01-1 1h-9a1 1 0 01-1-1v-9a1 1 0 011-1h4"/>', 12),
  cap: igSvg('<path d="M10 3.5L2.5 7.2 10 11l7.5-3.8z"/><path d="M5.5 8.8v4c1.4 1.3 3 2 4.5 2s3.1-.7 4.5-2v-4"/><path d="M17.5 7.2v4.6"/>', 15),
  lake: igSvg('<path d="M3 11.2L10 5l7 6.2V17H3z"/><path d="M5.5 14.3c1.2-.8 2.4-.8 3.6 0s2.4.8 3.6 0 2-.8 2.4 0"/>', 15)
};

/* ---------- pace: messages come out quickly; only complex work takes longer ---------- */
function igPace7(secs){ var s = Math.max(0.5, +secs||1), ms = s<=15 ? 750 + 110*s : (s<=90 ? 2400 + 24*(s-15) : 4200 + 6*Math.min(500, s-90)); return Math.round(Math.min(6500, ms)/(S.pace||1)); }
function igAgMs7(a){ return agMs(a); }
async function igType7(el, text, step, ms, plain){ if (!el) return; text = String(text==null ? '' : text); if (!plain) el.classList.add('typed');
  if (S.skip){ el.textContent = text; return; } el.textContent = '';
  for (var c = step; c < text.length + step; c += step){ if (S.skip){ el.textContent = text; return; } el.textContent = text.slice(0, c); await new Promise(function(r){ setTimeout(r, Math.max(4, Math.round(ms*1.6/(S.pace||1)))); }); } }

/* ---------- copy to the clipboard: rich text where the browser allows it, plain text always ---------- */
function igCopy7(text, html, btn, done){ window.__igLastCopy = {text:text, html:html||''};
  var lab = btn ? btn.innerHTML : '', ok = function(){ if (btn){ btn.innerHTML = I7.copy+esc(done||'Copied'); btn.classList.add('ok'); setTimeout(function(){ btn.innerHTML = lab; btn.classList.remove('ok'); }, 1500); } };
  var fb = function(){ try { if (html){ var d = document.createElement('div'); d.contentEditable = 'true'; d.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0'; d.innerHTML = html; document.body.appendChild(d);
        var r = document.createRange(); r.selectNodeContents(d); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand('copy'); s.removeAllRanges(); d.remove(); }
      else { var ta = document.createElement('textarea'); ta.value = text; ta.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); } } catch (e) {} ok(); };
  try { if (navigator.clipboard && window.isSecureContext){
      if (html && window.ClipboardItem){ navigator.clipboard.write([new ClipboardItem({'text/plain':new Blob([text], {type:'text/plain'}), 'text/html':new Blob([html], {type:'text/html'})})]).then(ok, fb); return; }
      navigator.clipboard.writeText(text).then(ok, fb); return; } } catch (e) {}
  fb(); }

/* ---------- console: each reasoning step shows the IQ that powers it, and the answer it returned ---------- */
function igRxFor(a, k){ var n = agLines(a).length, out = []; (a.findings||[]).forEach(function(f, j){ if (Math.min(j, n-1)===k) out.push(j); }); return out; }
function igRxIq(a, k){ var F = a.findings||[], J = igRxFor(a, k); if (J.length && F[J[0]].iq) return F[J[0]].iq;
  var m = /^(Fabric|Work|Foundry|Web) IQ/i.exec(String((a.tools||[])[k]||'')); if (m) return m[1].toLowerCase();
  var Q = a.iq||['fabric']; return Q[Math.min(k, Q.length-1)] || 'fabric'; }
function igRxChip(iq, lab){ return '<span class="rx-pb '+esc(iq)+'" title="Powered by '+esc(IQN[iq]||iq)+'">'+(lab?'<em>'+esc(lab)+'</em>':'')+'<i></i>'+esc(IQN[iq]||iq)+'</span>'; }
function igRxSrc(f){ return (f.sources && f.sources.length) ? '<button type="button" class="srcl rx-sr" data-src="'+esc(f.sources.join(','))+'">Sources ('+f.sources.length+')</button>' : '<span class="rx-sr"></span>'; }
function igRxRet(a, j, tour){ var f = (a.findings||[])[j], X = IG.rx||{}; if (!f) return ''; var fr = S.fresh['f:'+a.id+':'+j];
  return '<div class="rx-ret '+esc(f.iq||'fabric')+(fr?' fx':' nofx')+'"'+(tour?' data-tour="finding:'+esc(a.id)+':'+j+'"':'')+'><span class="rx-ar">'+I7.ret+'</span><div class="rx-rt"><em>'+esc(X.returned||'Returned')+'</em><span>'+esc(f.text)+'</span></div>'+igRxSrc(f)+'</div>'; }
function igRxSteps(a, upto, live, tour){ var L = agLines(a), T = a.reasoning||[], rs = igRs(), seen = rs.seen[a.id]==null ? -1 : rs.seen[a.id], nf = live ? (R().findings[a.id]||0) : (a.findings||[]).length, X = IG.rx||{};
  var h = '<ol class="rs-l rx-l">'+L.slice(0, upto+1).map(function(l, k){ var cur = live && k===upto, fx = live && k>seen;
    var rets = igRxFor(a, k).filter(function(j){ return j < nf; }).map(function(j){ return igRxRet(a, j, tour); }).join('');
    return '<li class="'+(cur?'cur':'dn')+(fx?' fx':'')+'"><span class="rs-i">'+(cur?'<i class="rs-sp"></i>':IGI.check)+'</span><div class="rx-s"><div class="rx-sh"><b>'+esc(l)+'</b>'+igRxChip(igRxIq(a, k), X.by||'Powered by')+'</div>'+(T[k]?'<p>'+esc(T[k])+'</p>':'')+rets+'</div></li>'; }).join('')+'</ol>';
  if (live) rs.seen[a.id] = Math.max(seen, upto); return h; }
/* a finished agent folds into one line that says what it did and which IQs powered it; Show reasoning holds every
   step, the IQ behind it and what it returned, with its sources, so nothing is listed twice */
function igRxHTML(a){ var st = R().agentState[a.id], n = agLines(a).length, X = IG.rx||{}; if ((st!=='run' && st!=='done') || !n) return '';
  if (st==='run'){ var k = igRsCur(a); return '<div class="rs rx live" id="rsn-'+esc(a.id)+'"'+NEWA+'><div class="rs-h"><span class="rs-pl"></span><b>Reasoning</b><span class="rs-c">Step '+(k+1)+' of '+n+'</span></div>'+igRxSteps(a, k, true, true)+igRsTools(a)+'</div>'; }
  var rs = igRs(), open = !!rs.open[a.id], live = rs.seen[a.id]!=null && !S.skip, now = Date.now();
  if (live && !rs.shut[a.id]) rs.shut[a.id] = now; var gone = live ? now - (rs.shut[a.id]||0) : RS_FOLD, fold = !open && live && gone < RS_FOLD;
  var iqs = []; (a.findings||[]).forEach(function(f){ if (f.iq && iqs.indexOf(f.iq)<0) iqs.push(f.iq); });
  return '<div class="rs rx done'+(open?' open':'')+(fold?' fold':'')+'" id="rsn-'+esc(a.id)+'"'+NEWA+(fold?' style="--rsd:-'+gone+'ms"':'')+'>'+
    '<button type="button" class="rs-sum" data-rsn="'+esc(a.id)+'" aria-expanded="'+open+'"><span class="rs-ic">'+IGI.spark+'</span><span class="rs-tx"><em>What it did · '+n+' reasoning step'+(n===1?'':'s')+' · '+esc(igRsDur(a))+'</em><b>'+esc(igRsDid(a))+'</b>'+
    (iqs.length?'<span class="rx-pbs"><small>'+esc(X.by||'Powered by')+'</small>'+iqs.map(function(q){ return igRxChip(q); }).join('')+'</span>':'')+'</span><span class="rs-cv">'+(open?'Hide':'Show')+' reasoning</span></button>'+
    '<div class="rs-b">'+igRxSteps(a, n-1, false, open)+igRsTools(a)+'</div></div>'; }
function igRxCard(a, h){ var rs = igRxHTML(a); if (!rs) return h;
  h = h.replace(/<div class="tools">[^<]*<\/div>/, '').replace(/<ul class="finds">[\s\S]*?<\/ul>/, rs);
  return h.replace('<div class="acard', '<div class="acard rsc rxc'); }

/* ---------- Microsoft Copilot: what powered the answer sits on the reasoning line, and the answer hangs from it ---------- */
function igThinkHead7(t, i, h){ var m = /^<button class="mth"([^>]*)>([\s\S]*?)<span class="sp"><\/span>([\s\S]*)<\/button>$/.exec(h||''); if (!m) return h;
  var iqs = []; (t.steps||[]).forEach(function(s){ if (s.iq && iqs.indexOf(s.iq)<0) iqs.push(s.iq); });
  var chips = (t.kind!=='cowork' && !(typeof isData==='function' && isData(t)) && iqs.length) ? '<span class="mpq">'+iqs.map(function(q){ return igRxChip(q); }).join('')+'</span>' : '';
  return '<button class="mth ig7h"'+m[1]+'>'+m[2]+'<span class="mpb"><em>'+esc((IG.rx||{}).by||'Powered by')+'</em>'+m[3]+chips+'</span></button>'; }

/* ---------- Fabric IQ: Bring data anywhere, and an ontology example where Fabric IQ extends the models to agents ---------- */
function igFabOneLabel(){ return (IG && IG.estate && IG.estate.oneLabel) || 'With OneLake'; }
function igOxHTML(X){ var N = {}; (X.nodes||[]).forEach(function(n, i){ N[n.id] = n; n._i = i; });
  var lines = (X.edges||[]).map(function(e, i){ var a = N[e.a], b = N[e.b]; if (!a || !b) return ''; return '<line x1="'+a.x+'" y1="'+a.y+'" x2="'+b.x+'" y2="'+b.y+'" pathLength="1" vector-effect="non-scaling-stroke" class="ox-e'+(e.path?' path':'')+'" style="--i:'+i+'"/>'; }).join('');
  var labs = (X.edges||[]).map(function(e, i){ var a = N[e.a], b = N[e.b]; if (!a || !b) return ''; var vert = Math.abs(a.x-b.x) < 1;
    return '<span class="ox-el'+(e.path?' path':'')+(vert?' v':'')+'" style="left:'+((a.x+b.x)/2)+'%;top:'+((a.y+b.y)/2)+'%;--i:'+i+'">'+esc(e.l)+'</span>'; }).join('');
  var nodes = (X.nodes||[]).map(function(n, i){ return '<span class="ox-n'+((X.edges||[]).some(function(e){ return e.path && (e.a===n.id || e.b===n.id); })?' path':'')+'" data-oxn="'+esc(n.id)+'" style="left:'+n.x+'%;top:'+n.y+'%;--c:'+esc(n.c||'#5B3FD0')+';--i:'+i+'" title="'+esc(n.l)+(n.m?' · metric: '+esc(n.m):'')+'">'+lg(n.src||'onelake','sm')+'<b>'+esc(n.l)+'</b>'+(n.m?'<i>'+esc(n.m)+'</i>':'')+'</span>'; }).join('');
  var A1 = ((igLand()||{}).agents1)||{};
  return '<div class="a1-ox"'+NEWA+'><div class="ox-h"><b>'+esc(X.title||'Ontology example')+'</b><span>'+esc(X.sub||'')+'</span>'+(A1.button?'<button class="btn sm ox-btn" data-fbv="meaning">'+esc(A1.button)+' \u2192</button>':'')+'</div>'+
    '<div class="ox-g"><svg class="ox-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'+lines+'</svg>'+labs+nodes+'</div>'+
    '<div class="ox-q"><span class="ox-qi">?</span><span class="ox-qt">'+esc(X.q||'')+'</span><span class="ox-qa"><i>'+esc(X.path||'')+'</i><b>'+esc(X.a||'')+'</b></span></div>'+
    '<div class="ox-f">'+(X.foot||[]).map(function(f, k){ return '<span>'+(k===0 ? FQ_LOCK : (k===1 ? lg('onelake','sm') : IGI.check))+esc(f)+'</span>'; }).join('')+'</div></div>'; }
function igAg1v7(E, LS){ var A1 = LS.agents1||{}, C = E.consumers||[], X = IG.ontoEx;
  var left = '<div class="a1-l"><div class="a1-h">'+lg('ontology','lg-w')+'<div class="ag-t"><b>'+esc(A1.title||'')+'</b><span>'+esc(A1.text||'')+'</span></div></div>'+
    '<div class="ag-cs"><em>Used by</em>'+C.map(function(c, i){ return '<i style="--ci:'+i+'">'+lg(c.k,'sm')+esc(c.l)+'</i>'; }).join('')+'</div>'+((A1.button && !X)?'<button class="btn sm" data-fbv="meaning">'+esc(A1.button)+'</button>':'')+'</div>';
  return X ? '<div class="ag1 ag1x">'+left+igOxHTML(X)+'</div>' : '<div class="ag1">'+left+'</div>'; }
function igOx7(st, anim){ var g = $('#lsr .a1-ox'); if (!g) return; clearTimeout(IGX.oxT); g.classList.remove('ox-go'); if (st!=='one') return;
  IGX.oxT = setTimeout(function(){ var h = $('#lsr .a1-ox'); if (!h) return; void h.offsetWidth; h.classList.add('ox-go'); }, anim ? 2300 : 120); }

/* ---------- Foundry IQ: every knowledge source, and how knowledge graphs work ---------- */
function igKsIco(k){ if (k==='file') return '<span class="ks-ic">'+I7.file+'</span>'; if (k==='spark') return '<span class="ks-ic">'+IGI.spark+'</span>';
  if (k==='sql' || k==='onelake' || k==='ontology') return lg(k,'sm'); if (typeof KSI!=='undefined' && KSI[k]) return '<span class="ks-ic">'+KSI[k]+'</span>'; return lg(k,'sm'); }
function igFqSrcHTML(){ var X = IG.fqSources; if (!X) return ''; var ga = !!X.showGA, C = X.cols||[];
  var nr = (X.groups||[]).reduce(function(t, g){ return t + (g.rows||[]).length; }, 0), nh = (X.groups||[]).reduce(function(t, g){ return t + (g.rows||[]).filter(function(r){ return r.here; }).length; }, 0);
  return '<details class="ksx"'+NEWA+'><summary class="ksx-h"><span class="ksx-hs"><h4>'+esc(X.title)+', <span>'+esc(X.span||'')+'.</span></h4><p>'+esc(X.intro||'')+'</p></span><span class="ksx-ct">'+nr+' source types'+(nh ? ' · '+nh+' '+esc(String(X.used||'Used here').toLowerCase()) : '')+'</span><i class="ksx-tg2"><span class="o">Show the knowledge sources</span><span class="c">Hide</span></i></summary><div class="ksx-g">'+
    (X.groups||[]).map(function(g){ return '<div class="ksx-col '+esc(g.k)+'"><div class="ksx-ch"><b>'+esc(g.title)+'</b><span>'+esc(g.sub||'')+'</span></div><div class="ksx-th"><span>'+esc(C[0]||'')+'</span><span>'+esc(C[1]||'')+'</span><span>'+esc(C[2]||'')+'</span></div>'+
      (g.rows||[]).map(function(r, i){ return '<div class="ksx-r'+(r.here?' here':'')+'" style="--i:'+i+'"><div class="ksx-k">'+igKsIco(r.ico)+'<div><b>'+esc(r.n)+'</b><span class="ksx-tg">'+((ga && r.ga)?'<i class="ksx-ga">GA</i>':'')+(r.here?'<i class="ksx-here">'+esc(X.used||'Used here')+'</i>':'')+'</span></div></div><span class="ksx-d">'+esc(r.d)+'</span><span class="ksx-p">'+FQ_LOCK+'<span>'+esc(r.p)+'</span></span></div>'; }).join('')+'</div>'; }).join('')+
    '</div><p class="ksx-n">'+esc(X.note||'')+(ga && X.gaNote ? ' '+esc(X.gaNote) : '')+'</p></details>'; }
function igGqlHl(l){ return esc(l).replace(/(&#39;|')[^']*?\1/g, function(m){ return '<i class="s">'+m+'</i>'; }).replace(/\b(MATCH|WHERE|RETURN|AS)\b/g, '<b>$1</b>').replace(/:([A-Z][A-Za-z]+)/g, ':<u>$1</u>'); }
function igKgHowHTML(){ var K = IG.kgHow; if (!K) return ''; var sp = K.spectrum||{}, ln = K.lanes||{}, pl = K.pipeline||{}, gq = K.gql||{}, tp = K.topics||{}, wh = K.when||{}, rs = K.results||{}, st = K.start||{}, n = 0;
  var hd = function(t){ n++; return '<div class="kh-ct"><span class="kh-n">'+n+'</span>'+esc(t||'')+'</div>'; };
  var h = '<section class="kh"'+NEWA+'><div class="kh-h"><h4>'+esc(K.title)+'</h4><p>'+esc(K.intro||'')+'</p></div><div class="kh-g">';
  h += '<div class="kh-c kh-sp">'+hd(sp.title)+'<div class="kh-spb">'+(sp.steps||[]).map(function(s, i){ return '<div class="kh-sps'+(s.new?' nw':'')+'" style="--i:'+i+'"><b>'+esc(s.n)+'</b><span>'+esc(s.d)+'</span>'+(s.new?'<em>New</em>':'')+'</div>'; }).join('')+'</div>'+
    ((sp.steps||[]).some(function(s){ return s.ex; }) ? '<div class="kh-spx"><em>'+esc(sp.exTitle||'In this demo')+'</em>'+(sp.steps||[]).map(function(s, i){ return '<div class="kh-spxr" style="--i:'+i+'"><b>'+esc(s.n)+'</b><code>'+esc(s.ex||'')+'</code></div>'; }).join('')+'</div>' : '')+
    '<div class="kh-ax"><span>'+esc(sp.lo||'')+'</span><i></i><span>'+esc(sp.hi||'')+'</span></div><p class="kh-nt">'+esc(sp.note||'')+'</p></div>';
  h += '<div class="kh-c kh-ln">'+hd(ln.title)+'<div class="kh-lq">'+FQ_CHAT+'<span>\u201c'+esc(ln.q||'')+'\u201d</span></div><div class="kh-kb">'+FQ_LOGO+'<b>Knowledge base</b><span>Agentic retrieval plans the search, as the person asking</span></div>'+
    '<div class="kh-lr">'+(ln.rows||[]).map(function(r, i){ return '<div class="kh-lrr '+esc(r.k)+'" style="--i:'+i+'"><span class="kh-lrn"><b>'+esc(r.n)+'</b><em>'+esc(r.via)+'</em>'+(r.tag?'<i>'+esc(r.tag)+'</i>':'')+'</span><span class="kh-lrx">'+esc(r.ex)+'</span></div>'; }).join('')+'</div><div class="kh-lo">'+IGI.check+'<span>'+esc(ln.out||'')+'</span></div></div>';
  h += '<div class="kh-c kh-pl">'+hd(pl.title)+'<ol class="kh-pls">'+(pl.steps||[]).map(function(s, i){ return '<li style="--i:'+i+'"><span>'+(i+1)+'</span>'+esc(s)+'</li>'; }).join('')+'</ol><p class="kh-nt">'+esc(pl.plus||'')+'</p>'+
    (pl.onto?'<div class="kh-pon"><em>'+esc(pl.onto.title)+'</em>'+(pl.onto.opts||[]).map(function(o){ return '<div class="kh-po">'+igKsIco(o.ico)+'<div><b>'+esc(o.n)+'</b><span>'+esc(o.d)+'</span></div></div>'; }).join('')+'</div>':'')+'</div>';
  h += '<div class="kh-c kh-gq">'+hd(gq.title)+'<div class="kh-gnl"><em>Plain language</em><span>\u201c'+esc(gq.nl||'')+'\u201d</span></div><div class="kh-gc"><em>GQL</em><pre>'+(gq.code||[]).map(igGqlHl).join('\n')+'</pre></div>'+
    '<table class="kh-gt"><thead><tr>'+(gq.cols||[]).map(function(c){ return '<th>'+esc(c)+'</th>'; }).join('')+'</tr></thead><tbody>'+(gq.rows||[]).map(function(r){ return '<tr>'+r.map(function(c){ return '<td>'+esc(c)+'</td>'; }).join('')+'</tr>'; }).join('')+'</tbody></table><div class="kh-ga">'+IGI.spark+'<span>'+esc(gq.ans||'')+'</span></div></div>';
  h += '<div class="kh-c kh-tp">'+hd(tp.title)+'<ol class="kh-tps">'+(tp.steps||[]).map(function(s, i){ return '<li style="--i:'+i+'"><span>'+(i+1)+'</span>'+esc(s)+'</li>'; }).join('')+'</ol>'+
    '<div class="kh-tree">'+(tp.tree||[]).map(function(t){ return '<div class="kh-tb"><b>'+esc(t.n)+'</b>'+(t.kids||[]).map(function(k){ return '<span>'+esc(k)+'</span>'; }).join('')+'</div>'; }).join('')+'</div>'+
    '<div class="kh-to">'+(tp.outs||[]).map(function(o){ return '<span><b>'+esc(o.n)+'</b>'+esc(o.d)+'</span>'; }).join('')+'</div><p class="kh-nt">'+esc(tp.plus||'')+'</p></div>';
  h += '<div class="kh-c kh-wh">'+hd(wh.title)+'<div class="kh-whg">'+[['ent', wh.ent||{}], ['top', wh.top||{}]].map(function(x){ var v = x[1]; return '<div class="kh-whc '+x[0]+'"><b>'+esc(v.n||'')+'</b><span>'+esc(v.d||'')+'</span><ul>'+(v.best||[]).map(function(b){ return '<li>'+esc(b)+'</li>'; }).join('')+'</ul></div>'; }).join('')+'</div>'+
    ((rs.items||[]).length ? '<div class="kh-rsg"><em>'+esc(rs.title||'')+'</em>'+rs.items.map(function(r){ return '<div class="kh-rsi"><span class="kh-rv"><b>'+esc(r.v)+'</b><s>'+esc(r.w)+'</s></span><span class="kh-rl">'+esc(r.l)+'<i>'+esc(r.s)+' · '+esc(r.src)+'</i></span></div>'; }).join('')+'<p class="kh-nt">'+esc(rs.note||'')+'</p></div>' : '')+'</div>';
  h += '</div><div class="kh-st"><span class="kh-sti">'+I7.cap+'</span><b>'+esc(st.title||'Get started')+'</b><span>'+esc(st.how||'')+'</span><code>'+esc(st.cmd||'')+'</code><span class="kh-tips">'+(st.tips||[]).map(function(t){ return '<i>'+esc(t)+'</i>'; }).join('')+'</span></div>';
  return h + '</section>'; }
function igFq7(){ var fq = $('#fq'); if (!fq || !IG) return; var v = S.fqView||'answer', c = fq.querySelector(':scope > .concept');
  var html = v==='graph' ? igKgHowHTML() : (v==='compare' ? '' : igFqSrcHTML()); if (!html) return;
  if (fq.querySelector('.ksx, .kh')) return; if (c) c.insertAdjacentHTML('beforebegin', html); else fq.insertAdjacentHTML('beforeend', html); }

/* ---------- learning picks at the bottom of every How it works tab: select several, copy them in one go ---------- */
function igLxSel(k){ IGX.lx = IGX.lx || {}; return IGX.lx[k] = IGX.lx[k] || []; }
function igLxHTML(k){ var X = (IG.learn||{})[k]; if (!X) return ''; var sel = igLxSel(k), n = sel.length, all = n===(X.items||[]).length;
  return '<section class="lx" data-lx="'+esc(k)+'"'+NEWA+'><div class="lx-h"><span class="lx-ic">'+I7.book+'</span><div><h4>'+esc(X.title||'Learn more')+'</h4><p>Microsoft Learn articles, training, GitHub and certifications. Select what to share, then copy the links in one go.</p></div>'+
    '<div class="lx-act"><button type="button" class="btn sm" data-lxa="all">'+(all?'Clear all':'Select all')+'</button><button type="button" class="btn sm primary" data-lxa="copy"'+(n?'':' disabled')+'>'+I7.copy+'Copy '+(n?n+' selected':'selected')+'</button></div></div>'+
    '<div class="lx-g">'+(X.items||[]).map(function(it, i){ var on = sel.indexOf(i)>=0, kk = String(it.k||'Docs').toLowerCase().replace(/[^a-z]/g, '');
      return '<label class="lx-c'+(on?' on':'')+'" style="--i:'+i+'"><input type="checkbox" data-lxi="'+i+'"'+(on?' checked':'')+'><span class="lx-cb"></span><span class="lx-k k-'+kk+'">'+esc(it.k||'Docs')+'</span><b>'+esc(it.t)+'</b><span class="lx-d">'+esc(it.d||'')+'</span><a href="'+esc(it.u)+'" target="_blank" rel="noopener noreferrer" class="lx-o" title="'+esc(it.u)+'">Open '+I7.ext+'</a></label>'; }).join('')+'</div></section>'; }
function igLxCopy(k, btn){ var X = (IG.learn||{})[k], sel = igLxSel(k).slice().sort(function(a, b){ return a-b; }), it = sel.map(function(i){ return X.items[i]; }).filter(Boolean); if (!it.length) return;
  var head = (D.meta.customerShort||D.meta.customer||'Microsoft IQ')+' · '+X.title;
  var text = head+'\n\n'+it.map(function(x){ return '• '+x.t+' ('+x.k+')\n  '+x.u; }).join('\n');
  var html = '<p><b>'+esc(head)+'</b></p><ul>'+it.map(function(x){ return '<li><a href="'+esc(x.u)+'">'+esc(x.t)+'</a> ('+esc(x.k)+'): '+esc(x.d||'')+'</li>'; }).join('')+'</ul>';
  igCopy7(text, html, btn, 'Copied '+it.length); }
function igLxBind(el){ if (!el) return; var k = el.getAttribute('data-lx');
  $$('input[data-lxi]', el).forEach(function(cb){ cb.onchange = function(){ var i = +cb.getAttribute('data-lxi'), s = igLxSel(k), p = s.indexOf(i); if (cb.checked && p<0) s.push(i); if (!cb.checked && p>=0) s.splice(p, 1); cb.closest('.lx-c').classList.toggle('on', cb.checked); igLxSync(el); }; });
  $$('a.lx-o', el).forEach(function(a){ a.onclick = function(e){ e.stopPropagation(); }; });
  el.querySelector('[data-lxa="all"]').onclick = function(){ var X = (IG.learn||{})[k], s = igLxSel(k), all = s.length===X.items.length; s.length = 0; if (!all) X.items.forEach(function(_, i){ s.push(i); });
    $$('input[data-lxi]', el).forEach(function(cb){ cb.checked = !all; cb.closest('.lx-c').classList.toggle('on', !all); }); igLxSync(el); };
  el.querySelector('[data-lxa="copy"]').onclick = function(){ igLxCopy(k, this); }; }
function igLxSync(el){ var k = el.getAttribute('data-lx'), X = (IG.learn||{})[k], n = igLxSel(k).length, b = el.querySelector('[data-lxa="copy"]'), a = el.querySelector('[data-lxa="all"]');
  if (b && !b.classList.contains('ok')){ b.disabled = !n; b.innerHTML = I7.copy+'Copy '+(n?n+' selected':'selected'); } if (a) a.textContent = n===X.items.length ? 'Clear all' : 'Select all'; }
function igLxEnsure(){ var b = $('#archb'); if (!b || !IG || !IG.learn || !$('#arch') || !$('#arch').classList.contains('on')) return; var k = S.archTab, X = IG.learn[k], cur = b.querySelector(':scope > .lx');
  if (!X){ if (cur) cur.remove(); return; }
  if (cur && cur.getAttribute('data-lx')===k){ if (cur!==b.lastElementChild) b.appendChild(cur); return; }
  if (cur) cur.remove(); b.insertAdjacentHTML('beforeend', igLxHTML(k)); igLxBind(b.lastElementChild); }

/* ---------- Compare all agents: every cell editable, edits kept, copy as a table ---------- */
function igCellText(c){ var out = [];
  (function walk(el){ Array.prototype.forEach.call(el.childNodes, function(nd){ if (nd.nodeType===3){ var t = nd.textContent.replace(/\s+/g, ' ').trim(); if (t) out.push(t); return; } if (nd.nodeType!==1 || nd.tagName==='BR') return;
      var kids = Array.prototype.filter.call(nd.children, function(x){ return x.tagName!=='BR' && x.tagName!=='SVG' && x.tagName!=='svg'; });
      if (!kids.length || /^(B|I|EM|STRONG|CODE|A)$/.test(nd.tagName)){ var t = (nd.innerText||nd.textContent||'').replace(/\s+/g, ' ').trim(); if (t) out.push(t); } else walk(nd); }); })(c);
  return out.join('; '); }
function igAglCopy(tb, btn){ var rows = Array.prototype.map.call(tb.querySelectorAll('tr'), function(tr){ return Array.prototype.map.call(tr.querySelectorAll('th,td'), igCellText); });
  var text = rows.map(function(r){ return r.map(function(v){ return v.replace(/\t/g, ' '); }).join('\t'); }).join('\n');
  var html = '<table style="border-collapse:collapse;font-family:Segoe UI,Arial,sans-serif;font-size:12px">'+rows.map(function(r, i){ return '<tr>'+r.map(function(v){ var t = i===0 ? 'th' : 'td'; return '<'+t+' style="border:1px solid #d1d1d1;padding:6px 8px;text-align:left;vertical-align:top'+(i===0?';background:#f3f2f1;font-weight:600':'')+'">'+esc(v)+'</'+t+'>'; }).join('')+'</tr>'; }).join('')+'</table>';
  igCopy7(text, html, btn, 'Copied'); }
function igAgl7(){ var d = $('#archb .ig-agl'); if (!d || d._ag7) return; d._ag7 = 1; var A = IG.agl||{}, tb = d.querySelector('table'), body = d.querySelector('.ig-aglb'); if (!tb || !body) return;
  IGX.agl = IGX.agl || {}; IGX.aglO = IGX.aglO || {};
  body.insertAdjacentHTML('afterbegin', '<div class="agl-bar"'+NEWA+'><span class="agl-hint">'+I7.pen+esc(A.hint||'Click any cell to edit it')+'</span><span class="sp"></span><button type="button" class="btn sm" data-agl="reset">'+esc(A.reset||'Reset edits')+'</button><button type="button" class="btn sm primary" data-agl="copy">'+I7.copy+esc(A.copy||'Copy table')+'</button></div>');
  Array.prototype.forEach.call(tb.querySelectorAll('tr'), function(tr, r){ Array.prototype.forEach.call(tr.querySelectorAll('th,td'), function(c, ci){ var key = r+':'+ci;
    if (IGX.aglO[key]==null) IGX.aglO[key] = c.innerHTML; if (IGX.agl[key]!=null){ c.innerHTML = IGX.agl[key]; c.classList.add('agl-ed'); }
    c.setAttribute('contenteditable', 'true'); c.setAttribute('spellcheck', 'false'); c.setAttribute('data-ak', key);
    c.addEventListener('input', function(){ IGX.agl[key] = c.innerHTML; c.classList.add('agl-ed'); }); }); });
  d.querySelector('[data-agl="copy"]').onclick = function(){ igAglCopy(tb, this); };
  d.querySelector('[data-agl="reset"]').onclick = function(){ IGX.agl = {}; Array.prototype.forEach.call(tb.querySelectorAll('[data-ak]'), function(c){ var o = IGX.aglO[c.getAttribute('data-ak')]; if (o!=null) c.innerHTML = o; c.classList.remove('agl-ed'); }); };
  if (IGX.aglOpen) d.open = true; d.addEventListener('toggle', function(){ IGX.aglOpen = d.open; }); }

/* ---------- rubric evaluators: dimensions and weights you can edit, with the score recomputed live ---------- */
function igRubState(){ if (!IGX.rub){ var X = IG.rubrics||{}, it = X.items||[]; IGX.rub = {sel:(it[0]||{}).id, R:{}, ver:{}, dirty:{}};
    it.forEach(function(r){ IGX.rub.R[r.id] = JSON.parse(JSON.stringify(r)); IGX.rub.ver[r.id] = r.version||1; }); } return IGX.rub; }
function igRubScore(R, k){ var W = 0, T = 0; ((R||{}).dims||[]).forEach(function(d){ var w = Math.max(1, Math.min(10, Math.round(+d.weight||1))), s = Math.max(1, Math.min(5, +d[k]||1)); W += w; T += w*(s-1)/4; }); return W ? T/W : 0; }
function igRubDot(s){ s = Math.max(1, Math.min(5, +s||1)); return '<span class="rb-dot"><i style="width:'+((s-1)/4*100).toFixed(0)+'%"></i></span><b>'+s.toFixed(1)+'</b>'; }
function igRubHTML(id, ctx){ var st = igRubState(), R = st.R[id], X = IG.rubrics||{}; if (!R) return ''; var bool = R.scoring==='boolean', dirty = !!st.dirty[id];
  var h = '<div class="rb'+(bool?' bool':'')+'" data-rb="'+esc(id)+'" data-rbx="'+esc(ctx)+'"'+NEWA+'><div class="rb-h"><div class="rb-t">'+(ctx==='fp'?'<button type="button" class="rb-bk" data-rba="back" title="Back to evaluators" aria-label="Back to evaluators">'+I7.back+'</button>':'')+'<b>'+esc(R.name)+'</b><span class="rb-tag">custom</span><span class="rb-ver">Version '+st.ver[id]+(dirty?' · unsaved changes':' (latest)')+'</span></div>'+
    '<div class="rb-btns">'+(bool?'':'<button type="button" class="btn sm" data-rba="add">'+I7.plus+'Add dimension</button>')+'<button type="button" class="btn sm" data-rba="copy">'+I7.copy+'Copy as JSON</button><button type="button" class="btn sm" data-rba="reset"'+(dirty?'':' disabled')+'>Reset</button>'+(ctx==='fp'?'<button type="button" class="btn sm primary" data-rba="save"'+(dirty?'':' disabled')+'>Save as new version</button>':'')+'</div></div>'+
    '<p class="rb-d">'+esc(R.desc||'')+'</p><div class="rb-cfg"><span><em>Type</em>'+esc(R.type||'Rubric-based')+'</span><span><em>Category</em>'+esc(R.category||'')+'</span><span><em>Scoring</em>'+(bool?'Pass or fail':'1 to 5 rating')+'</span><span><em>Level</em>'+esc(R.level||'Turn')+'</span>'+
    (bool?'':'<span><em>Overall score</em>'+esc(R.range||'0 to 1')+'</span><label class="rb-th0"><em>Pass at</em><input type="number" min="0" max="1" step="0.05" value="'+(+R.threshold||0.5).toFixed(2)+'" data-rbt aria-label="Pass threshold"></label>')+
    '<span><em>Judge model</em>'+esc(R.judge||'')+'</span><span><em>Target agent</em><code>'+esc(R.target||'')+'</code></span></div>';
  if (bool){
    h += '<div class="rb-tb"><div class="rb-hd b"><span>Check</span><span>What the judge looks for</span><span>Version '+esc((IG.loop||{}).version||'6')+'</span><span>Version '+esc((IG.loop||{}).nextVersion||'7')+'</span></div>'+(R.checks||[]).map(function(c){ return '<div class="rb-r b"><span class="rb-k '+esc(c.kind)+'">'+(c.kind==='dont'?'Don\u2019t':'Do')+'</span><span class="rb-ct">'+esc(c.t)+'</span><span class="rb-ok">Pass</span><span class="rb-ok">Pass</span></div>'; }).join('')+'</div><p class="rb-how">'+esc(X.boolNote||'')+'</p>';
    return h + '</div>'; }
  var tw = 0; (R.dims||[]).forEach(function(d){ tw += Math.max(1, Math.min(10, Math.round(+d.weight||1))); });
  h += '<div class="rb-tb"><div class="rb-hd"><span>Weight</span><span>Dimension ID and description</span><span>Version '+esc((IG.loop||{}).version||'6')+'</span><span>Version '+esc((IG.loop||{}).nextVersion||'7')+'</span><span></span></div>'+(R.dims||[]).map(function(d, i){ var w = Math.max(1, Math.min(10, Math.round(+d.weight||1)));
    return '<div class="rb-r" data-rbi="'+i+'"><div class="rb-w"><span class="rb-bars" role="group" aria-label="Weight '+w+' of 10">'+[1,2,3,4,5,6,7,8,9,10].map(function(n){ return '<i data-rbw="'+n+'" class="'+(n<=w?'on':'')+(n<=w && w>=8?' hi':'')+'" title="Set weight to '+n+'"></i>'; }).join('')+'</span><input type="number" min="1" max="10" step="1" value="'+w+'" data-rbn aria-label="Weight"><span class="rb-pc">'+Math.round(w/tw*100)+'%</span></div>'+
      '<div class="rb-dm"><code contenteditable="true" spellcheck="false" data-rbid>'+esc(d.id)+'</code><p contenteditable="true" data-rbd>'+esc(d.description||'')+'</p></div><span class="rb-sc">'+igRubDot(d.s6)+'</span><span class="rb-sc up">'+igRubDot(d.s7)+'</span><button type="button" class="rb-x" data-rbdel title="Remove this dimension" aria-label="Remove this dimension"'+((R.dims||[]).length<2?' disabled':'')+'>\u00d7</button></div>'; }).join('')+'</div>';
  var s6 = igRubScore(R, 's6'), s7 = igRubScore(R, 's7'), th = +R.threshold||0.5;
  h += '<div class="rb-sum"><span class="rb-sl">This rubric on the golden dataset</span><span class="rb-v"><em>Version '+esc((IG.loop||{}).version||'6')+'</em><b data-rbs="6">'+s6.toFixed(2)+'</b></span><i class="rb-ar">\u2192</i><span class="rb-v up"><em>Version '+esc((IG.loop||{}).nextVersion||'7')+'</em><b data-rbs="7">'+s7.toFixed(2)+'</b></span><span class="rb-pass'+(s7>=th?'':' no')+'">'+(s7>=th?'Passes':'Below')+' the '+th.toFixed(2)+' bar</span><span class="rb-tw">'+(R.dims||[]).length+' dimensions · total weight '+tw+'</span></div><p class="rb-how">'+esc(X.how||'')+'</p>';
  return h + '</div>'; }
function igRubRender(id, keep){ $$('.rb[data-rb="'+id+'"]').forEach(function(el){ if (keep && el.contains(document.activeElement)) return; el.outerHTML = igRubHTML(id, el.getAttribute('data-rbx')); }); igRubSync(id); }
function igRubSync(id){ var st = igRubState(), R = st.R[id]; if (!R) return; var s6 = igRubScore(R, 's6'), s7 = igRubScore(R, 's7'), th = +R.threshold||0.5, dirty = !!st.dirty[id];
  $$('.rb[data-rb="'+id+'"]').forEach(function(el){ var v = el.querySelector('.rb-ver'); if (v) v.textContent = 'Version '+st.ver[id]+(dirty?' · unsaved changes':' (latest)');
    $$('[data-rba="reset"], [data-rba="save"]', el).forEach(function(b){ b.disabled = !dirty; });
    if (R.scoring!=='boolean'){ var a = el.querySelector('[data-rbs="6"]'), b2 = el.querySelector('[data-rbs="7"]'), p = el.querySelector('.rb-pass'); if (a) a.textContent = s6.toFixed(2); if (b2) b2.textContent = s7.toFixed(2); if (p){ p.textContent = (s7>=th?'Passes':'Below')+' the '+th.toFixed(2)+' bar'; p.classList.toggle('no', s7<th); } } });
  $$('[data-rbsel="'+id+'"] em').forEach(function(e){ if (R.scoring!=='boolean') e.textContent = s6.toFixed(2)+' \u2192 '+s7.toFixed(2); });
  $$('#fpb tr[data-fprow="'+id+'"] .fp-sc').forEach(function(td){ if (R.scoring!=='boolean' && typeof fpBar==='function') td.innerHTML = fpBar(Math.round(s6*100)/100); }); }
function igRubJSON(R){ var o = {name:R.id, display_name:R.name, description:R.desc, type:'rubric', category:String(R.category||'quality').toLowerCase(), evaluation_level:String(R.level||'turn').toLowerCase()};
  if (R.scoring==='boolean'){ o.scoring_mode = 'boolean'; o.checks = (R.checks||[]).map(function(c){ return {kind:c.kind, description:c.t}; }); }
  else { o.scoring_mode = 'likert'; o.pass_threshold = +(+R.threshold||0.5).toFixed(2); o.dimensions = (R.dims||[]).map(function(d){ return {id:d.id, description:d.description, weight:Math.max(1, Math.min(10, Math.round(+d.weight||1)))}; }); }
  o.judge_model = R.judge; o.target_agent = R.target; return JSON.stringify(o, null, 2); }
function igRubAct(el, act, btn){ var id = el.getAttribute('data-rb'), ctx = el.getAttribute('data-rbx'), st = igRubState(), R = st.R[id]; if (!R) return;
  if (act==='copy') return igCopy7(igRubJSON(R), '', btn, 'Copied');
  if (act==='back'){ IGX.fpRub = null; return igPortal('evaluation'); }
  if (act==='reset'){ var o = ((IG.rubrics||{}).items||[]).filter(function(x){ return x.id===id; })[0]; if (o) st.R[id] = JSON.parse(JSON.stringify(o)); st.dirty[id] = false; return igRubRender(id); }
  if (act==='save'){ st.ver[id] = (st.ver[id]||1) + 1; st.dirty[id] = false; return igRubRender(id); }
  if (act==='add'){ var n = (R.dims||[]).length + 1; R.dims.push({id:'new_dimension_'+n, description:'Describe what a good answer does for this dimension.', weight:5, s6:3, s7:4}); st.dirty[id] = true; igRubRender(id);
    var row = $$('.rb[data-rb="'+id+'"][data-rbx="'+ctx+'"] .rb-r'); var last = row[row.length-1]; if (last){ var p = last.querySelector('[data-rbd]'); if (p){ p.focus(); var r = document.createRange(); r.selectNodeContents(p); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } } return; } }
function igCi7(){ var X = IG.rubrics; if (!X || !X.items) return; var res = $('#archb .ci-res'), st = igRubState(); if (!res || $('#archb .ci-rub')) return;
  var pills = X.items.map(function(r){ var R = st.R[r.id]; return '<button type="button" class="cr-p'+(st.sel===r.id?' on':'')+'" data-rbsel="'+esc(r.id)+'"><b>'+esc(r.name)+'</b><em>'+(r.scoring==='boolean'?'Pass or fail':igRubScore(R, 's6').toFixed(2)+' \u2192 '+igRubScore(R, 's7').toFixed(2))+'</em></button>'; }).join('');
  res.insertAdjacentHTML('beforebegin', '<div class="ci-rub" data-ci="rubric"'+NEWA+'><div class="cr-h"><div><h4>'+IGI.check+' '+esc(X.title||'Rubric evaluators')+'</h4><p>'+esc(X.sub||'')+'</p></div><div class="cr-ps">'+pills+'</div></div><div class="cr-b">'+igRubHTML(st.sel, 'ci')+'</div></div>');
  if (typeof igImproveLight==='function') igImproveLight(); }
function igFp7(t){ if (t!=='evaluation' || !IG.rubrics) return; var main = $('#fpb .fp-main'), st = igRubState(); if (!main) return;
  if (IGX.fpRub && st.R[IGX.fpRub]){ main.innerHTML = igRubHTML(IGX.fpRub, 'fp'); return; }
  var V = (IG.loop||{}).evaluation||{}, E = V.evaluators||[];
  $$('#fpb .fp-main table.fp-t tbody tr').forEach(function(tr, i){ var e = E[i]; if (!e || e.kind!=='Rubric' || !e.id || !st.R[e.id]) return; tr.setAttribute('data-fprow', e.id); tr.classList.add('fp-rr');
    var td = tr.querySelector('td'); if (td) td.insertAdjacentHTML('beforeend', ' <button type="button" class="btn sm fp-op" data-fprub="'+esc(e.id)+'">Open</button>');
    tr.onclick = function(ev){ if (ev.target.closest('a')) return; IGX.fpRub = e.id; igPortal('evaluation'); }; igRubSync(e.id); }); }

/* ---------- boot ---------- */
// typing in an editable cell or rubric field never triggers the demo's keyboard shortcuts (registered before the presenter keys)
window.addEventListener('keydown', function(e){ var t = e.target; if (t && t.isContentEditable){ if (e.key==='Escape'){ t.blur(); e.preventDefault(); } e.stopImmediatePropagation(); } }, true);
function igBoot7(){ if (!IG) return;
  document.addEventListener('click', function(e){ var t = e.target; if (!t || !t.closest) return;
    var s = t.closest('.rx [data-src]'); if (s && !s.onclick && typeof openKnowledge==='function'){ openKnowledge(s.getAttribute('data-src').split(',')); return; }
    var sel = t.closest('[data-rbsel]'); if (sel){ var st0 = igRubState(); st0.sel = sel.getAttribute('data-rbsel'); $$('.cr-p').forEach(function(p){ p.classList.toggle('on', p===sel); }); var cb = $('#archb .ci-rub .cr-b'); if (cb) cb.innerHTML = igRubHTML(st0.sel, 'ci'); return; }
    var rb = t.closest('.rb'); if (!rb) return; var id = rb.getAttribute('data-rb'), st = igRubState(), R = st.R[id]; if (!R) return;
    var w = t.closest('[data-rbw]'); if (w){ var row = w.closest('[data-rbi]'), i = +row.getAttribute('data-rbi'); R.dims[i].weight = +w.getAttribute('data-rbw'); st.dirty[id] = true; igRubRender(id); return; }
    var x = t.closest('[data-rbdel]'); if (x){ var r2 = x.closest('[data-rbi]'); if (r2 && R.dims.length>1){ R.dims.splice(+r2.getAttribute('data-rbi'), 1); st.dirty[id] = true; igRubRender(id); } return; }
    var b = t.closest('[data-rba]'); if (b && !b.disabled){ igRubAct(rb, b.getAttribute('data-rba'), b); } });
  document.addEventListener('change', function(e){ var t = e.target; if (!t || !t.closest) return; var rb = t.closest('.rb'); if (!rb) return; var id = rb.getAttribute('data-rb'), st = igRubState(), R = st.R[id]; if (!R) return;
    if (t.hasAttribute('data-rbn')){ var i = +t.closest('[data-rbi]').getAttribute('data-rbi'), v = Math.max(1, Math.min(10, Math.round(+t.value||1))); R.dims[i].weight = v; st.dirty[id] = true; igRubRender(id); }
    else if (t.hasAttribute('data-rbt')){ R.threshold = Math.max(0, Math.min(1, +t.value||0)); st.dirty[id] = true; igRubRender(id); } });
  document.addEventListener('input', function(e){ var t = e.target; if (!t || !t.closest) return; var rb = t.closest('.rb'); if (!rb) return; var id = rb.getAttribute('data-rb'), st = igRubState(), R = st.R[id]; if (!R) return; var row = t.closest('[data-rbi]'); if (!row) return; var i = +row.getAttribute('data-rbi');
    if (t.hasAttribute('data-rbid')){ R.dims[i].id = t.textContent.trim(); st.dirty[id] = true; igRubSync(id); }
    else if (t.hasAttribute('data-rbd')){ R.dims[i].description = t.textContent.replace(/\s+/g, ' ').trim(); st.dirty[id] = true; igRubSync(id); } });
  document.addEventListener('focusout', function(e){ var t = e.target; if (t && t.hasAttribute && t.hasAttribute('data-rbid')){ var clean = t.textContent.trim().toLowerCase().replace(/[^a-z0-9_]+/g, '_').replace(/^_+|_+$/g, '') || 'dimension';
      if (clean!==t.textContent){ t.textContent = clean; var rb = t.closest('.rb'), id = rb && rb.getAttribute('data-rb'), st = igRubState(), R = st.R[id], row = t.closest('[data-rbi]'); if (R && row) R.dims[+row.getAttribute('data-rbi')].id = clean; } } });
  var ab = $('#archb'); if (ab && window.MutationObserver){ new MutationObserver(function(){ if (IGX.lxBusy) return; IGX.lxBusy = true; try { igLxEnsure(); } finally { IGX.lxBusy = false; } }).observe(ab, {childList:true}); }
}

/* Microsoft IQ preview: the toolbox value and collapsed toolboxes and plugin lane on the Microsoft IQ tab,
   Agents working together sized to the window, the historical lakehouse (changeable) and one copy for every engine,
   levers that recalculate the impact estimate, and a clearer experience switcher */
function i8(p){ return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+p+'</svg>'; }
var I8 = {
  auth: i8('<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M15 8l2 2"/>'),
  ver: i8('<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>'),
  guard: i8('<path d="M12 3l8 3v6c0 4.5-3.4 7.6-8 9-4.6-1.4-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
  search: i8('<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>'),
  box: i8('<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 012-2h4a2 2 0 012 2v2M3 12h18M11 12v2h2v-2"/>'),
  skill: i8('<path d="M12 3l1.8 4.6L18 9l-4.2 1.4L12 15l-1.8-4.6L6 9l4.2-1.4z"/><path d="M19 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/>'),
  chev: i8('<path d="M6 9l6 6 6-6"/>'),
  rw: i8('<path d="M7 7h11l-3-3M17 17H6l3 3"/>'),
  sliders: i8('<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>'),
  reset: i8('<path d="M4 12a8 8 0 1 0 2.4-5.7L4 8.5"/><path d="M4 4v4.5h4.5"/>'),
  copy: i8('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 012-2h10"/>')
};

/* ---------- Microsoft IQ tab: the plugin lane and the toolboxes, collapsed, with why a toolbox matters ---------- */
var TBX8D = {title:'Why a toolbox: define the tools once, use them in every agent', items:[
  {k:'auth', t:'Single sign-in', d:'Credentials live in the toolbox, not in each agent. It signs in with Microsoft Entra ID and passes the signed-in person\'s identity through to each tool.'},
  {k:'ver', t:'One version across the enterprise', d:'Change a tool once, test it as a new version, then promote it. Every agent that uses the toolbox picks it up, with no code change and no redeploy.'},
  {k:'guard', t:'Guardrails at the toolbox', d:'Responsible AI guardrails check tool inputs and outputs for every agent, and actions that change records wait for a person\'s approval.'},
  {k:'search', t:'Tool search', d:'Agents start with two tools, search and call, and find the right one among dozens, so the context stays small and tool choice stays accurate.'}]};
function igTbxV8(){ var V = (IG && IG.tbx) || TBX8D;
  var n8 = (V.items||TBX8D.items).length;
  return '<details class="tb8v"><summary class="tb8vh">'+I8.box+'<b>'+esc(V.title||TBX8D.title)+'</b><span class="tb8vn">'+n8+' reasons</span><em class="hw-tgl"><span class="o">Show why</span><span class="c">Hide</span></em></summary><div class="tb8vg">'+(V.items||TBX8D.items).map(function(x){ return '<div class="tb8vi k-'+esc(x.k)+'"><span class="tb8vic">'+(I8[x.k]||I8.box)+'</span><div><b>'+esc(x.t)+'</b><p>'+esc(x.d)+'</p></div></div>'; }).join('')+'</div></details>'; }
function igTbxTool8(t){ var kind = t.approval ? '<em class="ap">Approval</em>' : '<em>'+esc(t.iq ? IQN[t.iq] : (t.kind==='mcp' ? 'MCP server' : (t.kind==='action' ? 'Action' : (t.kind==='a2a' ? 'Agent-to-agent' : 'Tool'))))+'</em>';
  return '<div class="tb8r" title="'+esc(t.desc||'')+'"><i style="background:'+(t.iq ? IQC[t.iq] : '#8a8886')+'"></i><span>'+esc(t.name)+'</span>'+kind+'</div>'; }
function igTbxCard8(t){ var tools = t.tools||[], sk = t.skills||[], iqs = [];
  tools.forEach(function(x){ if (x.iq && iqs.indexOf(x.iq)<0) iqs.push(x.iq); });
  var more = (t.total && t.total>tools.length) ? t.total - tools.length : 0;
  var chips = [tools.length+' tool'+(tools.length===1?'':'s')+' here'+(more ? ' · '+t.total+' in all' : ''), sk.length ? sk.length+' skill'+(sk.length===1?'':'s') : ''].filter(Boolean);
  return '<details class="tbxc tb8" data-arch="toolbox:'+esc(t.id)+'"><summary><span class="tb8ic">'+I8.box+'</span><span class="tb8n"><b>'+esc(t.name)+'</b><em>'+esc(t.scope||'')+'</em></span>'+
    '<span class="tb8ch">'+chips.map(function(c){ return '<i>'+esc(c)+'</i>'; }).join('')+(t.version ? '<i class="v">'+I8.ver+esc(String(t.version).split(' · ')[0])+'</i>' : '')+(t.search ? '<i class="s">'+I8.search+'Tool search</i>' : '')+'</span>'+
    '<span class="tb8d">'+iqs.map(function(k){ return '<i style="background:'+IQC[k]+'" title="'+esc(IQN[k])+'"></i>'; }).join('')+'</span><span class="tb8cv">'+I8.chev+'</span></summary>'+
    '<div class="tb8b"><div class="tb8col"><h6>Tools</h6>'+tools.map(igTbxTool8).join('')+(more ? '<p class="tb8more">'+I8.search+'And '+more+' more tools in this toolbox, found by tool search only when an agent needs them</p>' : '')+'</div>'+
    '<div class="tb8col"><h6>Skills</h6>'+(sk.length ? sk.map(function(s){ return '<div class="tb8s"><span>'+I8.skill+'</span><div><b>'+esc(s.name)+(s.v ? ' <em>version '+esc(s.v)+'</em>' : '')+'</b><p>'+esc(s.desc||'')+'</p></div></div>'; }).join('') : '<p class="tb8none">No skills attached yet. Skills package a multi-step workflow that any agent can call like a tool.</p>')+'</div></div>'+
    '<div class="tb8g">'+[['auth','Sign-in',t.auth],['ver','Version',t.version],['guard','Guardrails',t.guardrail],['search','Tool search',t.search]].filter(function(x){ return x[2]; }).map(function(x){ return '<span>'+I8[x[0]]+'<b>'+esc(x[1])+'</b>'+esc(x[2])+'</span>'; }).join('')+'</div></details>'; }
function igPlatTbx8(root){ var box = root.querySelector('.tbxs'); if (!box || box.classList.contains('tb8w')) return; var T = ((D.architecture||{}).toolboxes)||[]; if (!T.length) return;
  box.classList.add('tb8w'); box.innerHTML = T.map(igTbxCard8).join(''); box.insertAdjacentHTML('beforebegin', igTbxV8()); }
function igPlugSum8(){ var P = IG.plugin||{}, O = IG.orgIQ||{}, lib = O.plugins || [{name:P.name, here:true}];
  var cnt = [[(P.skills||[]).length,'skills'],[(P.tools||[]).length,'tools'],[(P.sources||[]).length,'trusted sources'],[(P.approvals||[]).length,'approvals']].filter(function(x){ return x[0]; });
  return '<summary><span class="pl8ic">'+IGI.plug+'</span><span class="pl8t"><b>'+esc(orgIQ())+' · business plugins</b><em>'+lib.length+' plugin'+(lib.length===1?'':'s')+', the know-how every agent inherits</em></span>'+
    '<span class="pl8h"><i>In this demo</i><b>'+esc(P.name||'')+'</b>'+cnt.map(function(x){ return '<span>'+x[0]+' '+esc(x[1])+'</span>'; }).join('')+'</span><span class="pl8bt"><button type="button" class="btn sm" data-ig="plugin">Open the plugin</button></span><span class="tb8cv">'+I8.chev+'</span></summary>'; }
if (typeof igPlugLane==='function') igPlugLane = (function(f){ return function(){ var h = f(); if (!IG || !IG.plugin) return h; return '<details class="ig-pl8" data-arch="plugin">'+igPlugSum8()+h.replace(' data-arch="plugin"', '')+'</details>'; }; })(igPlugLane);
if (typeof renderPlatform==='function') renderPlatform = (function(f){ return function(){ var r = f.apply(this, arguments); var root = $('#archb'); if (root && S.archTab!=='improve' && S.archTab!=='web') igPlatTbx8(root); return r; }; })(renderPlatform);

/* ---------- Agents working together: sized to the window ---------- */
function igAvailH8(el){ var ab = $('#archb'); if (!ab || !el) return 0; return ab.clientHeight - (el.getBoundingClientRect().top - ab.getBoundingClientRect().top + ab.scrollTop) - 12; }
if (typeof igBeforeDraw==='function') igBeforeDraw = (function(f){ return function(){ var w = $('#archb .bf-w'), g = $('#bfg'); if (!w || !g) return f();
  g.style.transform = ''; g.style.width = ''; g.style.minWidth = ''; w.style.height = ''; w.classList.remove('fit8');
  var aw = w.clientWidth - 26, ah = igAvailH8(w) - 26, W = Math.max(aw, 1060), s = 1;
  g.style.width = W+'px'; g.style.minWidth = W+'px';
  if (ah > 140){ for (var k=0; k<5; k++){ var H = g.scrollHeight; if (aw*H/W <= ah+1) break; var W2 = Math.min(aw/0.55, Math.max(W*1.04, aw*H/ah)); if (Math.abs(W2-W) < 4) break; W = W2; g.style.width = W+'px'; g.style.minWidth = W+'px'; } }
  s = Math.min(1, aw/W); f();
  if (s < 0.999){ g.style.transform = 'scale('+s.toFixed(4)+')'; g.style.transformOrigin = '0 0'; w.style.height = Math.ceil(g.scrollHeight*s + 26)+'px'; w.classList.add('fit8'); } }; })(igBeforeDraw);
function igWfFit8(f){ var box = $('#wfg'); if (!box || !(S.archTab==='workflow' && S.wfMode!=='before')) return;
  var fit = box.parentNode && box.parentNode.classList.contains('wf8fit') ? box.parentNode : null;
  if (!fit){ fit = document.createElement('div'); fit.className = 'wf8fit'; box.parentNode.insertBefore(fit, box); fit.appendChild(box); }
  box.style.transform = ''; box.style.width = ''; fit.style.height = ''; var aw = fit.clientWidth; f();
  var H = box.offsetHeight, ah = igAvailH8(fit) - 4, s = 1;
  if (ah > 160 && H > ah){ s = Math.max(0.6, ah/H); box.style.width = (aw/s)+'px'; f(); H = box.offsetHeight; }
  if (s < 0.999){ box.style.transform = 'scale('+s.toFixed(4)+')'; box.style.transformOrigin = '0 0'; fit.style.height = Math.ceil(H*s)+'px'; } }
if (typeof drawWorkflow==='function') drawWorkflow = (function(f){ return function(){ if (!(IG && S.archTab==='workflow' && S.wfMode!=='before') || !$('#wfg')) return f();
  igWfFit8(f); clearTimeout(IGX.wf8t); IGX.wf8t = setTimeout(function(){ igWfFit8(f); }, 60); }; })(drawWorkflow);

/* ---------- Fabric IQ: the historical lakehouse platform can be changed, and every engine shares one copy ---------- */
function igHistCfg8(){ return (IG && IG.estate && IG.estate.hist) || null; }
function igHistSub8(dst, src, name){ Object.keys(src).forEach(function(k){ var v = src[k]; if (typeof v==='string') dst[k] = v.split('{hist}').join(name); else if (v && typeof v==='object' && dst[k] && typeof dst[k]==='object') igHistSub8(dst[k], v, name); }); }
function igHistApply8(name){ var h = IGX.h8; if (!h) return; h.cur = name; igHistSub8(IG.estate, h.est, name); if (h.onto && IG.onto) igHistSub8(IG.onto, h.onto, name); if (h.ox && IG.ontoEx) igHistSub8(IG.ontoEx, h.ox, name);
  var H = IG.estate.hist; if (H){ var o = (H.options||[]).filter(function(x){ return x[0]===name; })[0]; H.platform = name; H.logo = o ? (o[1]||'') : ''; } }
function igHistInit8(){ var H = igHistCfg8(); if (!H || IGX.h8) return; IGX.h8 = {cur:H.platform, est:JSON.parse(JSON.stringify(IG.estate)), onto:IG.onto ? JSON.parse(JSON.stringify(IG.onto)) : null, ox:IG.ontoEx ? JSON.parse(JSON.stringify(IG.ontoEx)) : null}; igHistApply8(H.platform||'Databricks'); }
function igHistSel8(){ var H = igHistCfg8(); if (!H || !(H.options||[]).length) return '';
  return '<label class="h8" title="Choose the platform that holds the historical analytics today"><span>Change the platform</span><select data-h8 aria-label="Historical lakehouse platform">'+H.options.map(function(o){ return '<option'+(o[0]===H.platform ? ' selected' : '')+'>'+esc(o[0])+'</option>'; }).join('')+'</select></label>'; }
function igHistLogo8(){ var H = igHistCfg8(); return H && H.logo ? H.logo : 'lakehouse'; }
function igEngHTML8(G){ if (!G || !(G.items||[]).length) return '';
  return '<div class="en8"><div class="en8h"><b>'+esc(G.title||'One copy, any engine')+'</b><span>'+esc(G.sub||'')+'</span></div><div class="en8g">'+G.items.map(function(x, i){
      return '<div class="en8c" style="--ci:'+i+'"><span class="en8a" aria-hidden="true"><i class="u"></i><i class="d"></i></span><div class="en8t">'+lg(x.k,'sm')+'<b>'+esc(x.n)+'</b><em>'+I8.rw+esc(x.rw||'Reads and writes')+'</em></div><p>'+esc(x.d||'')+'</p></div>'; }).join('')+'</div>'+
    (G.note ? '<p class="en8n">'+IGI.check+'<span>'+esc(G.note)+'</span></p>' : '')+'</div>'; }

/* ---------- See the impact: levers that recalculate the estimate ---------- */
function vIn(k){ var o = IGX.vo; if (o && o[k]!=null && isFinite(o[k])) return Number(o[k]); return vInX(k); }
function computeValue(sk){ var V = D.impact.value, ov = IGX.vs && IGX.vs[sk]; if (!ov) return computeValueX(sk);
  var keep = V.scenarios[sk], tmp = {}; Object.keys(keep).forEach(function(k){ tmp[k] = keep[k]; }); Object.keys(ov).forEach(function(k){ tmp[k] = ov[k]; });
  V.scenarios[sk] = tmp; try { return computeValueX(sk); } finally { V.scenarios[sk] = keep; } }
function igStep8(v){ v = Math.abs(v)||1; var p = Math.pow(10, Math.floor(Math.log(v)/Math.LN10) - 2); return Math.max(1, p); }
function igLevDefs8(){ var V = D.impact.value, I = V.inputs||{}, out = [];
  function add(k, lo, hi, step, fmt){ if (!I[k]) return; var v0 = Number(I[k].value); out.push({k:k, t:'in', label:I[k].label||k, unit:I[k].unit||'', min:lo, max:hi, step:step, fmt:fmt, v0:isFinite(v0) ? v0 : 0}); }
  var vol = vInX('volumePerMonth'), mi = vInX('minutesPerItem'), rate = vInX('loadedRatePerHour'), er = vInX('errorRate'), ce = vInX('costPerError'), inv = vInX('investment');
  add('volumePerMonth', Math.max(1, Math.round(vol*0.2)), Math.max(10, Math.round(vol*3)), igStep8(vol), 'num');
  add('minutesPerItem', 1, Math.max(60, Math.round(mi*2.5)), 1, 'min');
  add('loadedRatePerHour', Math.max(5, Math.round(rate*0.4)), Math.max(60, Math.round(rate*2.5)), 1, 'money');
  if (I.errorRate) add('errorRate', 0, Math.max(0.2, Math.min(1, er*3)), 0.005, 'pct');
  if (I.costPerError) add('costPerError', 0, Math.max(500, Math.round(ce*3)), igStep8(ce||100), 'money');
  var sc = V.scenarios[S.scn]||{}, cur = (IGX.vs && IGX.vs[S.scn])||{}, L = V.leverLabels||{};
  [['timeReduction','Time saved on each '+RN()+' with agents',0.05,0.95,0.05],['adoption','Share of the work that goes through the agents',0.1,1,0.05],['errorReduction','Fewer '+(V.outcomeLabel||'costly outcomes'),0,0.9,0.05]].forEach(function(x){
    if (sc[x[0]]==null || (x[0]==='errorReduction' && !I.errorRate)) return; out.push({k:x[0], t:'sc', label:x[1], unit:'share', min:x[2], max:x[3], step:x[4], fmt:'pct', v0:Number(sc[x[0]])}); });
  var annual = computeValueX(V.defaultScenario||'expected').annual||0;
  add('investment', 0, Math.max(100000, Math.round((inv||annual*0.6)*2/10000)*10000), 10000, 'money');
  return out; }
function igLevVal8(L){ if (L.t==='sc'){ var o = (IGX.vs && IGX.vs[S.scn])||{}; return o[L.k]!=null ? o[L.k] : L.v0; } var v = IGX.vo && IGX.vo[L.k]; return v!=null ? v : L.v0; }
function igLevFmt8(L, v){ if (L.fmt==='pct') return (Math.round(v*1000)/10)+'%'; if (L.fmt==='money') return v>0 || L.k!=='investment' ? money(v) : 'Not set';
  if (L.fmt==='min') return Math.round(v)+' min'; return Math.round(v).toLocaleString('en-US')+(L.unit && L.unit!=='share' ? ' '+L.unit : ''); }
function igLevAdj8(){ return Object.keys(IGX.vo||{}).length>0 || Object.keys(IGX.vs||{}).some(function(k){ return Object.keys(IGX.vs[k]||{}).length>0; }); }
function igLev8(){ var v = $('#impb .impl') || $('#impb .impv'); if (!v || !D.impact || !D.impact.value) return; var Ls = igLevDefs8(); if (!Ls.length) return;
  var row = function(L){ var x = igLevVal8(L); return '<div class="lv8r'+(x!==L.v0 ? ' ch' : '')+'"><label for="lv8-'+L.k+'">'+esc(L.label)+'</label><output id="lv8o-'+L.k+'">'+esc(igLevFmt8(L, x))+'</output><input id="lv8-'+L.k+'" type="range" min="'+L.min+'" max="'+L.max+'" step="'+L.step+'" value="'+x+'" data-lv8k="'+L.k+'" data-lv8t="'+L.t+'"></div>'; };
  var lab = (SCN.filter(function(s){ return s.k===S.scn; })[0]||{}).l||'', adj = igLevAdj8();
  var h = '<div class="lv8" id="lv8"><div class="lv8h">'+I8.sliders+'<b>Adjust the estimate</b><span class="lv8sub">Move a lever and the estimate, the range and the payback update. Reset returns to the assumptions in the Demo Guide.</span>'+(adj ? '<span class="lv8x">Adjusted</span>' : '')+'<span class="sp"></span><button type="button" class="btn sm" data-lv8="copy">'+I8.copy+'Copy assumptions</button><button type="button" class="btn sm" data-lv8="reset"'+(adj ? '' : ' disabled')+'>'+I8.reset+'Reset</button></div>'+
    '<div class="lv8g"><div class="lv8c"><p class="lv8s">Your numbers</p>'+Ls.filter(function(L){ return L.t==='in' && L.k!=='investment'; }).map(row).join('')+'</div>'+
    '<div class="lv8c"><p class="lv8s">With agents · '+esc(lab)+' scenario</p>'+Ls.filter(function(L){ return L.t==='sc'; }).map(row).join('')+'</div>'+
    '<div class="lv8c"><p class="lv8s">Payback</p>'+Ls.filter(function(L){ return L.k==='investment'; }).map(row).join('')+'<p class="lv8f">Add the first-year investment to see the months to payback in the estimate.</p></div></div></div>';
  v.insertAdjacentHTML('beforeend', h);
  var f = $('#impb .ivf'); if (f && !f.querySelector('.lv8go')) f.insertAdjacentHTML('beforeend', ' <a href="#lv8" class="lv8go">Adjust the estimate</a>'); }
function igLevLive8(){ var r = computeValue(S.scn), lo = computeValue('conservative'), hi = computeValue('stretch'); var n = $('#ivn'); if (n) n.textContent = money(r.annual);
  var rg = $('#impb .ivr'); if (rg) rg.textContent = 'Range '+money(lo.annual)+' to '+money(hi.annual)+' per year'; }
function igLevCopy8(btn){ var Ls = igLevDefs8(), r = computeValue(S.scn), lab = (SCN.filter(function(s){ return s.k===S.scn; })[0]||{}).l||'';
  var lines = Ls.map(function(L){ return L.label+': '+igLevFmt8(L, igLevVal8(L)); });
  var text = 'Estimated annual value ('+lab+'): '+money(r.annual)+'\n'+lines.join('\n')+'\nIllustrative estimate, computed in the demo from these assumptions.';
  var html = '<p><b>Estimated annual value ('+esc(lab)+'): '+esc(money(r.annual))+'</b></p><ul>'+lines.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul><p>Illustrative estimate, computed in the demo from these assumptions.</p>';
  if (typeof igCopy7==='function') igCopy7(text, html, btn, 'Copied'); }
function drawImpact(){ var b = $('#impb'), st = b ? b.scrollTop : 0; drawImpactX(); igLev8(); if (b) b.scrollTop = st; }

/* ---------- the experience switcher: readable on the brand header, with short labels on smaller screens ---------- */
var XPS8 = {console:'Console', website:'Website', teams:'Teams', voice:'Voice', copilot:'Copilot'};
if (typeof xpSwitchHTML==='function') xpSwitchHTML = (function(f){ return function(cur){ return f(cur).replace(/<span>([^<]*)<\/span><\/button>/g, function(m, t){ var k = Object.keys(XPL).filter(function(x){ return esc(XPL[x])===t; })[0]; return '<span class="xl">'+t+'</span><span class="xs">'+esc(XPS8[k]||t)+'</span></button>'; }); }; })(xpSwitchHTML);

function igBoot8(){
  igHistInit8();
  document.addEventListener('change', function(e){ var t = e.target; if (!t || !t.hasAttribute) return;
    if (t.hasAttribute('data-h8')){ var ab = $('#archb'), st = ab ? ab.scrollTop : 0; igHistApply8(t.value); renderFabric(); if (ab) ab.scrollTop = st; return; }
    if (t.hasAttribute('data-lv8k')) drawImpact(); });
  document.addEventListener('input', function(e){ var t = e.target; if (!t || !t.hasAttribute || !t.hasAttribute('data-lv8k')) return; var k = t.getAttribute('data-lv8k'), v = Number(t.value);
    if (t.getAttribute('data-lv8t')==='sc'){ IGX.vs = IGX.vs||{}; (IGX.vs[S.scn] = IGX.vs[S.scn]||{})[k] = v; } else { IGX.vo = IGX.vo||{}; IGX.vo[k] = v; }
    var L = igLevDefs8().filter(function(x){ return x.k===k; })[0], o = $('#lv8o-'+k); if (L && o) o.textContent = igLevFmt8(L, v); var r = t.closest('.lv8r'); if (r) r.classList.add('ch'); igLevLive8(); });
  document.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('[data-lv8]') : null;
    if (t){ if (t.getAttribute('data-lv8')==='reset'){ IGX.vo = {}; IGX.vs = {}; drawImpact(); } else igLevCopy8(t); return; }
    var p = e.target && e.target.closest ? e.target.closest('.ig-pl8 > summary [data-ig]') : null; if (p) e.preventDefault(); }, true);
  var rz = null; window.addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(function(){ if ($('#arch') && $('#arch').classList.contains('on') && S.archTab==='workflow') drawWorkflow(); }, 160); });
}

/*__IQ_DATA__*//* ===== IQ plus, inlined inside the engine scope by build_demo.py.
   Foundry IQ starts with traditional RAG and evolves to agentic retrieval; a customer MCP Server knowledge source;
   how the query is built; a 3D knowledge graph; value you have today with Microsoft 365 Copilot; data ready for agents;
   runtimes and developer tools; why this many agents; one Learn list across every How it works tab.
   Every view is derived from the scenario data, so every run shows the same capabilities. ===== */
var IGP = {sel:null, q:0, kg:null, ev:{}};
var IGP_RM = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
var IGP_I = {
  plus:'<svg width="11" height="11" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1.5v9M1.5 6h9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
  check:'<svg width="11" height="11" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.2 6.4l2.4 2.4 5-5.4" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  x:'<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 2l6 6M8 2L2 8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>',
  agent:'<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="3" y="6" width="20" height="15" rx="5" fill="#5B3FD0"/><circle cx="9.5" cy="13.5" r="2" fill="#fff"/><circle cx="16.5" cy="13.5" r="2" fill="#fff"/><path d="M13 2.5v3.5" stroke="#5B3FD0" stroke-width="2" stroke-linecap="round"/><circle cx="13" cy="2.5" r="1.6" fill="#7B5CD6"/></svg>',
  copy:'<svg width="13" height="13" viewBox="0 0 16 16" aria-hidden="true"><rect x="5" y="5" width="9" height="9" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M11 3.5V3a1.5 1.5 0 00-1.5-1.5h-6A1.5 1.5 0 002 3v6A1.5 1.5 0 003.5 10.5H4" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
  book:'<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4.5A2.5 2.5 0 015.5 2H17v14H5.5A2.5 2.5 0 003 18.5z" fill="#0F6CBD"/><path d="M3 18.5A2.5 2.5 0 015.5 16H17v2.5H5.5" fill="#9CC3EC"/><path d="M7 6h7M7 9h5" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/></svg>',
  spark:'<svg width="15" height="15" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2l1.9 5.1L17 9l-5.1 1.9L10 16l-1.9-5.1L3 9l5.1-1.9z" fill="currentColor"/></svg>',
  rot:'<svg width="13" height="13" viewBox="0 0 16 16" aria-hidden="true"><path d="M13.5 8A5.5 5.5 0 113 5.2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><path d="M2.5 2.2v3.4h3.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
};

/* ---------- one Learn list across every tab: documentation for everything the tab references ---------- */
var IGP_DOCS = (typeof IQX_LEARN!=='undefined' ? IQX_LEARN : []).map(function(d){ var o = {}; for (var k in d) o[k] = d[k]; o.re = new RegExp(d.re, 'i'); return o; });
function igpCanon(u){ return String(u||'').replace(/\/en-us\//, '/').replace(/\/+$/, '').toLowerCase(); }
function igpKey(){ return 'iqx-learn:'+(D.meta.customer||'')+':'+(D.meta.useCase||''); }
function igpSel(){ if (IGP.sel) return IGP.sel; var v = []; try { v = JSON.parse(localStorage.getItem(igpKey())||'[]'); } catch(e){ v = []; } IGP.sel = Array.isArray(v) ? v.filter(function(x){ return x && x.u; }) : []; return IGP.sel; }
function igpSave(){ try { localStorage.setItem(igpKey(), JSON.stringify(igpSel())); } catch(e){} }
function igpHas(u){ var c = igpCanon(u); return igpSel().some(function(x){ return igpCanon(x.u)===c; }); }
function igpSet(it, on){ var s = igpSel(), c = igpCanon(it.u), i = -1; s.forEach(function(x, j){ if (igpCanon(x.u)===c) i = j; });
  if (on && i<0) s.push({t:it.t, u:it.u, k:it.k||'Docs', d:it.d||''}); if (!on && i>=0) s.splice(i, 1); igpSave(); }
function igpDoc(re){ for (var i=0;i<IGP_DOCS.length;i++){ if (re.test(IGP_DOCS[i].t)) return IGP_DOCS[i]; } return null; }
function igpLearn(title, label){ var d = typeof title==='string' ? igpDoc(new RegExp(title.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i')) : title; if (!d) return '';
  var on = igpHas(d.u); return '<button type="button" class="lxp'+(on?' on':'')+'" data-lxu="'+esc(d.u)+'" data-lxt="'+esc(d.t)+'" data-lxk="'+esc(d.k)+'" data-lxd="'+esc(d.d||'')+'" title="Add \u201c'+esc(d.t)+'\u201d to your Learn list">'+(on?IGP_I.check:IGP_I.plus)+esc(label||d.t)+'</button>'; }
function igpTabText(){ var b = $('#archb'); if (!b) return ''; var c = b.cloneNode(true); $$('.lx', c).forEach(function(x){ x.remove(); }); return c.textContent||''; }
function igpTabDocs(k){ var X = (IG && IG.learn && IG.learn[k]) || {}, base = (X.items||[]).slice(), seen = {}, out = [], txt = igpTabText();
  base.forEach(function(it){ var c = igpCanon(it.u); if (!seen[c]){ seen[c] = 1; out.push(it); } });
  var refs = []; IGP_DOCS.forEach(function(it){ var c = igpCanon(it.u); if (it.re && it.re.test(txt)){ refs.push(it); if (!seen[c]){ seen[c] = 1; out.push(it); } } });
  return {title:X.title || 'Learn more', items:out, refs:refs}; }
function igpLxHTML(k){ var T = igpTabDocs(k); if (!T.items.length) return ''; var n = igpSel().length;
  var refs = T.refs.slice(0, 16);
  var h = '<section class="lx lxq" data-lx="'+esc(k)+'"><div class="lx-h"><span class="lx-ic">'+IGP_I.book+'</span><div><h4>'+esc(T.title)+'</h4><p>Microsoft Learn and developer resources for everything on this tab. Click a card or a term to add it to your list, then copy the whole list in one go.</p></div>'+
    '<div class="lx-act"><button type="button" class="btn sm" data-lxa="all">Select all on this tab</button><button type="button" class="btn sm primary" data-lxa="copy"'+(n?'':' disabled')+'>'+IGP_I.copy+' Copy '+(n?n+' selected':'selected')+'</button></div></div>';
  if (refs.length) h += '<div class="lxr"><em>Referenced on this tab</em>'+refs.map(function(d){ return igpLearn(d, d.c || d.t); }).join('')+'</div>';
  h += '<div class="lx-g">'+T.items.map(function(it, i){ var on = igpHas(it.u), kk = String(it.k||'Docs').toLowerCase().replace(/[^a-z]/g, '');
    return '<label class="lx-c'+(on?' on':'')+'" style="--i:'+i+'"><input type="checkbox" data-lxu="'+esc(it.u)+'" data-lxt="'+esc(it.t)+'" data-lxk="'+esc(it.k||'Docs')+'" data-lxd="'+esc(it.d||'')+'"'+(on?' checked':'')+'><span class="lx-cb"></span><span class="lx-k k-'+kk+'">'+esc(it.k||'Docs')+'</span><b>'+esc(it.t)+'</b><span class="lx-d">'+esc(it.d||'')+'</span><a href="'+esc(it.u)+'" target="_blank" rel="noopener noreferrer" class="lx-o" title="'+esc(it.u)+'">Open '+(typeof I7!=='undefined' ? I7.ext : '')+'</a></label>'; }).join('')+'</div>';
  h += '<div class="lxl" aria-live="polite">'+igpListHTML()+'</div>';
  return h + '</section>'; }
function igpListHTML(){ var s = igpSel();
  if (!s.length) return '<div class="lxl-h"><b>Your list</b><span>Nothing selected yet. Pick cards or terms on any tab; the list follows you across tabs and is kept on this device.</span></div>';
  return '<div class="lxl-h"><b>Your list \u00b7 '+s.length+' link'+(s.length===1?'':'s')+' from every tab</b><button type="button" class="btn sm" data-lxa="clear">Clear</button><button type="button" class="btn sm primary" data-lxa="copy2">'+IGP_I.copy+' Copy list</button></div>'+
    '<ol class="lxl-i">'+s.map(function(x, i){ return '<li><span class="lxl-n">'+(i+1)+'</span><a href="'+esc(x.u)+'" target="_blank" rel="noopener noreferrer">'+esc(x.t)+'</a><em>'+esc(x.k||'Docs')+'</em><button type="button" class="lxl-x" data-lxrm="'+esc(x.u)+'" aria-label="Remove '+esc(x.t)+'">'+IGP_I.x+'</button></li>'; }).join('')+'</ol>'; }
function igpCopyList(btn){ var s = igpSel(); if (!s.length) return; var head = (D.meta.customerShort||D.meta.customer||'Microsoft IQ')+' \u00b7 Microsoft IQ learning list';
  var text = head+'\n\n'+s.map(function(x, i){ return (i+1)+'. '+x.t+' ('+(x.k||'Docs')+')\n   '+x.u; }).join('\n');
  var html = '<p><b>'+esc(head)+'</b></p><ol>'+s.map(function(x){ return '<li><a href="'+esc(x.u)+'">'+esc(x.t)+'</a> ('+esc(x.k||'Docs')+')'+(x.d?': '+esc(x.d):'')+'</li>'; }).join('')+'</ol>';
  if (typeof igCopy7==='function') igCopy7(text, html, btn, 'Copied '+s.length); }
function igpLxRefresh(root){ root = root || document; $$('[data-lxu]', root).forEach(function(el){ var on = igpHas(el.getAttribute('data-lxu'));
    if (el.tagName==='INPUT'){ el.checked = on; var c = el.closest('.lx-c'); if (c) c.classList.toggle('on', on); }
    else { el.classList.toggle('on', on); var lab = el.textContent; el.innerHTML = (on?IGP_I.check:IGP_I.plus)+esc(lab); } });
  $$('.lxq', root).forEach(function(sec){ var n = igpSel().length, b = sec.querySelector('[data-lxa="copy"]'); if (b && !b.classList.contains('ok')){ b.disabled = !n; b.innerHTML = IGP_I.copy+' Copy '+(n?n+' selected':'selected'); } var l = sec.querySelector('.lxl'); if (l) l.innerHTML = igpListHTML(); }); }
function igpItem(el){ return {t:el.getAttribute('data-lxt'), u:el.getAttribute('data-lxu'), k:el.getAttribute('data-lxk')||'Docs', d:el.getAttribute('data-lxd')||''}; }
function igpLxBind(){ if (IGP.lxb) return; IGP.lxb = 1;
  document.addEventListener('change', function(e){ var t = e.target; if (!t || !t.matches || !t.matches('.lxq input[data-lxu]')) return; igpSet(igpItem(t), t.checked); igpLxRefresh(); });
  document.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('button.lxp, [data-lxa], [data-lxrm]') : null; if (!t) return;
    if (t.classList.contains('lxp')){ e.preventDefault(); e.stopPropagation(); igpSet(igpItem(t), !igpHas(t.getAttribute('data-lxu'))); igpLxRefresh(); igpToast(igpHas(t.getAttribute('data-lxu')) ? 'Added to your Learn list' : 'Removed from your Learn list'); return; }
    if (t.hasAttribute('data-lxrm')){ e.preventDefault(); igpSet({u:t.getAttribute('data-lxrm')}, false); igpLxRefresh(); return; }
    var a = t.getAttribute('data-lxa'), sec = t.closest('.lxq'); if (!a || !sec) return; e.preventDefault();
    if (a==='all'){ $$('input[data-lxu]', sec).forEach(function(cb){ igpSet(igpItem(cb), true); }); igpLxRefresh(); }
    else if (a==='clear'){ IGP.sel = []; igpSave(); igpLxRefresh(); }
    else if (a==='copy' || a==='copy2') igpCopyList(t); }, true); }
function igpToast(msg){ var t = $('#igpt'); if (!t){ document.body.insertAdjacentHTML('beforeend', '<div class="igp-toast" id="igpt" role="status"></div>'); t = $('#igpt'); }
  t.textContent = msg; t.classList.add('on'); clearTimeout(IGP.tt); IGP.tt = setTimeout(function(){ t.classList.remove('on'); }, 1600); }
function igpLxEnsure(){ var b = $('#archb'); if (!b || !IG || !$('#arch') || !$('#arch').classList.contains('on')) return; var k = S.archTab, cur = b.querySelector(':scope > .lx');
  if (cur && cur.getAttribute('data-lx')===k && cur.classList.contains('lxq')){ if (cur!==b.lastElementChild) b.appendChild(cur); return; }
  if (cur) cur.remove(); var h = igpLxHTML(k); if (h) b.insertAdjacentHTML('beforeend', h); }

/* ---------- Foundry IQ, view 1: from traditional RAG to agentic retrieval ---------- */
function igpFQ(){ return D.foundryIQ || null; }
function igpMcp(){ var F = igpFQ(); return F ? (F.sources||[]).filter(function(s){ return s.kind==='mcp'; })[0] || null : null; }
function igpAgents(){ var F = igpFQ(), ids = (F && F.kb && F.kb.sharedBy) || []; var L = ids.map(agent).filter(Boolean); return L.length>1 ? L : AG; }
function igpSrcName(s){ var k = KS[s.kind]||[s.kind,'']; return s.name || k[0]; }
function igpSrcMode(s){ var k = KS[s.kind]||[s.kind,'']; return s.kind==='mcp' ? 'MCP Server knowledge source' : (s.mode || k[1]); }
function igpEvSteps(){ var F = igpFQ(); if (!F) return null; if (F.evolve && F.evolve.steps && F.evolve.steps.length) return F.evolve.steps;
  var a = fqAsk(), fn = firstOf(a.name), S0 = F.sources||[], n = S0.length, A = igpAgents().length, mc = igpMcp();
  var names = S0.map(igpSrcName); var list = names.length>1 ? names.slice(0, -1).join(', ')+' and '+names[names.length-1] : names.join('');
  return [
    {title:'Traditional RAG: copy, chunk and embed', caption:'Documents are exported from their sources, split into chunks and embedded into one vector index built for this app. In its basic form the copy starts aging the moment it is made, and the permissions stay behind in the source unless the team rebuilds them in the index.', lit:['r1','r2']},
    {title:'One similarity search for everyone', caption:'The question becomes one vector search against that one index. Unless the app adds its own security filters, the most similar chunks come back for '+fn+' and for anyone else who asks, including chunks they should not see.', lit:['r3']},
    {title:'An answer from whatever came back', caption:'The model answers from those chunks alone: a question with several parts gets a partial answer, nothing is planned across sources, and there are citations only if the app builds them.', lit:['r4','rx']},
    {title:'More sources: the agent becomes the integrator', caption:'To answer properly, the agent now calls '+n+' systems itself: '+list+'. Its code plans each call, runs them one after another, merges and ranks the results, checks who may see what and writes the citations.', lit:['b1','b2']},
    {title:'Every agent repeats the same work', caption:A+' agents need this context, so the same '+n+' integrations are built '+A+' times: '+(A*n)+' connections to secure, test and keep current, each with its own answer to the same question.', lit:['b3']},
    {title:'Foundry IQ: one knowledge base for every agent', caption:'The same '+n+' sources become knowledge sources in one knowledge base'+(mc ? ', including '+igpSrcName(mc)+' through an MCP Server knowledge source' : '')+'. Every agent makes one retrieve call.', lit:['f1','f2']},
    {title:'Plan, then retrieve in parallel, as the caller', caption:'Foundry IQ splits '+fn+'\u2019s question into focused subqueries and runs them across the sources at once, as '+fn+', so each source applies its own permissions.', lit:['f3']},
    {title:'Merge, rerank and cite', caption:'Results from every source are merged and reranked, and the answer comes back with a citation for every claim, ready for the agent to reason over. One call, shared by every agent.', lit:['f4','dx']}
  ]; }
function igpEvHTML(){ var F = igpFQ(), a = fqAsk(), S0 = F.sources||[], n = S0.length, AGs = igpAgents(), A = AGs.length, kb = F.kb||{}, cp = F.compare||{}, mc = igpMcp();
  var ev = F.evolve || {}, cites = S0.map(function(s){ return s.cite; });
  var h = '<div class="fq ev" id="fq"><div class="fq-h"><h3>Foundry IQ: <span>knowledge your agents can trust.</span></h3><div class="fq-sw"></div><p><b>From traditional RAG to agentic retrieval.</b> '+esc(ev.intro || ('The same question three ways: one vector index, an agent wiring '+n+' sources itself, and one knowledge base that plans, retrieves as the caller and cites.'))+'</p></div>';
  h += '<div class="fq-q">'+FQ_CHAT+'<div><b>\u201c'+esc(a.question)+'\u201d</b><span>Asked by '+esc(a.name)+(a.role?' \u00b7 '+esc(a.role):'')+'</span></div></div>';
  var docs = ev.ragSources || S0.filter(function(s){ return ['sharepoint','blob','onelake','search','file','sql'].indexOf(s.kind)>=0; }).map(igpSrcName);
  if (!docs.length) docs = S0.slice(0, 2).map(igpSrcName);
  var rag = cp.rag || F.answer || '';
  h += '<div class="ev-g" id="evg" data-tour="foundryiq">';
  // lane 1: traditional RAG
  h += '<section class="ev-l rag" data-ev="r"><header><span class="ev-k">1</span><div><b>Traditional RAG</b><i>A common pattern, not a product</i></div></header><div class="ev-pipe">'+
    '<div class="ev-s" data-ev="r1">'+RAG_ICON.doc+'<div><b>Documents copied out</b><span>'+esc(docs.join(' \u00b7 '))+', exported on a schedule</span></div></div>'+
    '<div class="ev-s bad" data-ev="r2">'+RAG_ICON.db+'<div><b>One vector index for this app</b><span>Chunked and embedded; the source permissions stay behind unless rebuilt</span></div></div>'+
    '<div class="ev-s" data-ev="r3">'+RAG_ICON.find+'<div><b>Top-k similar chunks</b><span>The same chunks for everyone who asks, unless the app filters them</span><div class="ev-ch"><i style="--w:92%"></i><i class="bad" style="--w:74%"></i><i class="old" style="--w:58%"></i></div></div></div>'+
    '<div class="ev-s" data-ev="r4">'+RAG_ICON.chat+'<div><b>An answer from whatever came back</b><span class="ev-qt">'+fqText(rag)+'</span></div></div></div>'+
    '<div class="ev-lim" data-ev="rx">'+(ev.limits || ['One index for each app','Copies go stale','Permissions to rebuild in each app','No plan for questions with several parts','Citations to build yourself']).map(function(x){ return '<span>\u2715 '+esc(x)+'</span>'; }).join('')+'</div></section>';
  // lane 2: many sources, the agent does the integration
  var lead = AGs[0] || AG[0];
  h += '<section class="ev-l bur" data-ev="b"><header><span class="ev-k">2</span><div><b>More sources, more burden</b><i>Each agent wires every source itself</i></div></header><div class="ev-bw" id="evb"><svg class="ev-svg" id="evsb" aria-hidden="true"></svg>'+
    '<div class="ev-hub" data-ev="b1">'+IGP_I.agent+'<div><b>'+esc(lead ? lead.name : 'Agent')+'</b><span>plans \u00b7 calls \u00b7 merges \u00b7 ranks \u00b7 checks access \u00b7 cites</span></div></div>'+
    '<div class="ev-calls">'+S0.map(function(s, i){ return '<div class="ev-c'+(s.kind==='mcp'?' mcp':'')+'" data-ev="b2" style="--d:'+(i*120)+'ms"><span class="ev-cn">'+(i+1)+'</span><span class="ev-ci">'+(KSI[s.kind]||'')+'</span><div><b>'+esc(igpSrcName(s))+'</b><span>'+(s.kind==='mcp'?'MCP tool call \u00b7 ':'Tool call \u00b7 ')+esc(s.subquery||'')+'</span></div></div>'; }).join('')+'</div></div>'+
    '<div class="ev-meter" data-ev="b2"><div><b data-evn="'+n+'">'+n+'</b><span>tool calls per question</span></div><div><b data-evn="'+n+'">'+n+'</b><span>round trips, one after another</span></div><div><b data-evn="'+n+'">'+n+'</b><span>permission checks in your code</span></div><div><b>Your code</b><span>ranking and citations</span></div></div>'+
    '<div class="ev-mult" data-ev="b3"><div class="ev-avs">'+AGs.slice(0, 8).map(function(g){ return '<span class="ev-av" title="'+esc(g.name)+'">'+esc(initials(g.name))+'</span>'; }).join('')+'</div><div><b>'+A+' agents \u00d7 '+n+' sources = '+(A*n)+' integrations</b><span>to secure, test and keep current, and '+A+' different answers to one question</span></div></div></section>';
  // lane 3: Foundry IQ
  h += '<section class="ev-l fiq" data-ev="f"><header><span class="ev-k">3</span><div><b>Foundry IQ</b><i>One knowledge base, shared by every agent</i></div></header><div class="ev-fw" id="evf"><svg class="ev-svg" id="evsf" aria-hidden="true"></svg>'+
    '<div class="ev-call" data-ev="f1"><div class="ev-avs">'+AGs.slice(0, 8).map(function(g){ return '<span class="ev-av f" title="'+esc(g.name)+'">'+esc(initials(g.name))+'</span>'; }).join('')+'</div><span class="ev-one">1 retrieve call each</span></div>'+
    '<div class="ev-kb" data-ev="f2">'+FQ_LOGO+'<div><b>Knowledge base <code>'+esc(kb.name||'knowledge-base')+'</code></b><span>'+n+' knowledge sources, indexed and remote \u00b7 reasoning effort '+esc(F.effort||'low')+'</span></div></div>'+
    '<div class="ev-fan" data-ev="f3">'+S0.map(function(s, i){ return '<div class="ev-fs'+(s.kind==='mcp'?' mcp':'')+'" style="--d:'+(i*90)+'ms">'+(KSI[s.kind]||'')+'<div><b>'+esc(igpSrcName(s))+'</b><span>'+esc(igpSrcMode(s))+'</span></div><em>'+FQ_LOCK+'as the caller</em></div>'; }).join('')+'</div>'+
    '<div class="ev-res" data-ev="f4"><div class="ev-rt">'+FQ_RERANK+'<b>Merged, reranked, cited</b></div><p>'+fqText(F.answer, cites)+'</p></div></div></section>';
  h += '</div>';
  var R0 = ev.changes || [['Integrations to build', A+' \u00d7 '+n, '1 knowledge base'], ['Calls for each question', String(n), '1'], ['Citations', 'None to check', 'Every claim'], ['Access', 'Lost in the copy', 'As the caller'], ['Freshness', 'Copies age', 'Live and indexed sources']];
  h += '<div class="ev-dx" data-ev="dx">'+R0.map(function(r){ return '<div><span>'+esc(r[0])+'</span><p><s>'+esc(r[1])+'</s><i>\u2192</i><b>'+esc(r[2])+'</b></p></div>'; }).join('')+'<button class="btn primary sm" data-fv="answer">See how it answers \u2192</button></div>';
  if (mc) h += '<div class="ev-mcp"><span class="ev-mt">'+(KSI.mcp||'')+'</span><div><b>'+esc(igpSrcName(mc))+' joins as an MCP Server knowledge source.</b><span>An internal system with an MCP endpoint answers live at retrieval time, with no ingestion pipeline, next to the indexed and remote sources. Ask it with low or medium reasoning effort.</span></div>'+igpLearn('MCP Server knowledge source', 'MCP Server knowledge source')+igpLearn('What is a knowledge source', 'Knowledge sources')+'</div>';
  h += '<p class="concept" style="margin:8px 0 0">Conceptual view of a simulated experience: questions, sources and answers are illustrative.</p></div>';
  return h; }
function igpCurve(x1, y1, x2, y2, v){ if (v){ var m = (y1+y2)/2; return 'M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+x1.toFixed(1)+' '+m.toFixed(1)+' '+x2.toFixed(1)+' '+m.toFixed(1)+' '+x2.toFixed(1)+' '+y2.toFixed(1); }
  var dx = Math.max(14, Math.abs(x2-x1)/2); return 'M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+(x1+dx).toFixed(1)+' '+y1.toFixed(1)+' '+(x2-dx).toFixed(1)+' '+y2.toFixed(1)+' '+x2.toFixed(1)+' '+y2.toFixed(1); }
function igpWire(box, svg, pairs){ if (!box || !svg || !box.offsetWidth) return; var R = box.getBoundingClientRect(), W = box.scrollWidth, H = box.scrollHeight, p = '', dots = '';
  svg.setAttribute('width', W); svg.setAttribute('height', H); svg.setAttribute('viewBox', '0 0 '+W+' '+H);
  pairs.forEach(function(q){ var A = q[0], B = q[1]; if (!A || !B) return; var a = A.getBoundingClientRect(), b = B.getBoundingClientRect(), d;
    if (q[3]==='v') d = igpCurve(a.left+a.width/2-R.left, a.bottom-R.top, b.left+b.width/2-R.left, b.top-R.top-2, true);
    else { var ax = a.left+18-R.left, ay = a.bottom-R.top, bx = b.left-R.left-2, by = b.top+b.height/2-R.top; d = 'M'+ax.toFixed(1)+' '+ay.toFixed(1)+' L'+ax.toFixed(1)+' '+(by-9).toFixed(1)+' Q'+ax.toFixed(1)+' '+by.toFixed(1)+' '+(ax+9).toFixed(1)+' '+by.toFixed(1)+' L'+bx.toFixed(1)+' '+by.toFixed(1); }
    p += '<path class="evl" data-evl="'+q[2]+'" d="'+d+'"/>'; if (!IGP_RM) dots += '<circle class="evd" data-evl="'+q[2]+'" r="3.6"><animateMotion dur="1.5s" repeatCount="indefinite" path="'+d+'"/></circle>'; });
  svg.innerHTML = p + dots; }
function igpEvDraw(){ var b = $('#evb'); if (b){ var hub = b.querySelector('.ev-hub'), pr = []; $$('.ev-c', b).forEach(function(c){ pr.push([hub, c, 'b2', 'l']); }); igpWire(b, $('#evsb'), pr); }
  var f = $('#evf'); if (f){ var call = f.querySelector('.ev-call'), kb = f.querySelector('.ev-kb'), res = f.querySelector('.ev-res'), pr2 = [[call, kb, 'f1', 'v']]; $$('.ev-fs', f).forEach(function(s){ pr2.push([kb, s, 'f3', 'v']); }); pr2.push([f.querySelector('.ev-fan'), res, 'f4', 'v']); igpWire(f, $('#evsf'), pr2); }
  igpEvLight(); }
function igpEvLight(){ var fq = $('#fq.ev'); if (!fq) return; var st = igpEvSteps()||[], i = S.archStep, on = {}, cur = {};
  if (i>=0) for (var k=0;k<=Math.min(i, st.length-1);k++) (st[k].lit||[]).forEach(function(x){ on[x] = 1; if (k===i) cur[x] = 1; });
  fq.classList.toggle('playing', i>=0);
  $$('#fq [data-ev]').forEach(function(el){ var key = el.getAttribute('data-ev'), lane = key.length===1, hit = lane ? Object.keys(on).some(function(x){ return x.charAt(0)===key; }) : !!on[key];
    el.classList.toggle('on', i<0 || hit); el.classList.toggle('cur', i>=0 && !lane && !!cur[key]); });
  $$('#fq [data-evl]').forEach(function(el){ var key = el.getAttribute('data-evl'); el.classList.toggle('lit', i<0 ? false : !!on[key]); el.classList.toggle('on', i<0 || !!on[key]); });
  if (i>=0 && cur.b2) igpCount(); 
  if (i>=0) igpEvFollow(); }
function igpEvFollow(){ igpFollow('#fq [data-ev].cur'); }
/* keep what a replay step highlights in view: scroll the How it works body just enough (smaller windows, longer views) */
function igpFollow(sel){ var box = $('#archb'); if (!box) return; var cs = $$(sel); if (!cs.length) return;
  var br = box.getBoundingClientRect(), top = Infinity, bot = -Infinity, pad = 56;
  cs.forEach(function(c){ var r = c.getBoundingClientRect(); if (r.height){ top = Math.min(top, r.top); bot = Math.max(bot, r.bottom); } });
  if (top===Infinity) return; var span = bot - top, d = 0;
  if (span <= br.height - pad*2){ if (top < br.top + pad) d = top - br.top - pad; else if (bot > br.bottom - pad) d = bot - br.bottom + pad; }
  else if (span <= br.height - 8){ var m = (br.height - span)/2; if (top < br.top + m - 2 || bot > br.bottom - m + 2) d = top - br.top - m; }
  else d = top - br.top - 8;
  if (Math.abs(d) > 4) box.scrollTo({top: box.scrollTop + d, behavior: IGP_RM ? 'auto' : 'smooth'}); }
/* customer website header: a wordmark logo carries the name, so the text name hides; a square mark keeps it */
function igpWebLogo(){ var wi = $('#wsite .wmk img'), nb = $('#wsite .wlogo b'); if (!wi || !nb || nb.getAttribute('data-sub')==='1') return;
  var f = function(){ if (wi.naturalWidth && wi.naturalWidth/(wi.naturalHeight||1) > 2.2) nb.style.display = 'none'; }; if (wi.complete) f(); else wi.addEventListener('load', f); }
function igpCount(){ $$('#fq [data-evn]').forEach(function(el){ var to = +el.getAttribute('data-evn'), t0 = null; if (IGP_RM){ el.textContent = to; return; }
  (function f(ts){ if (!t0) t0 = ts; var p = Math.min(1, (ts-t0)/700); el.textContent = Math.round(to*p); if (p<1) requestAnimationFrame(f); })(performance.now()); }); }
function igpEvRender(){ $('#archb').innerHTML = igpEvHTML(); igpFqSwitch(); setTimeout(igpEvDraw, 40); }

/* ---------- Foundry IQ switcher: one order for every run ---------- */
function igpFqSwitch(){ var sw = $('#fq .fq-sw'); if (!sw) return; var V = [['evolve','From RAG to Foundry IQ'], ['answer','How it answers'], ['compare','Side by side']];
  if (IG && IG.kgraph) V.push(['graph','Knowledge graph']);
  sw.innerHTML = V.map(function(v){ return '<button data-fv="'+v[0]+'"'+(S.fqView===v[0]?' class="on"':'')+'>'+esc(v[1])+'</button>'; }).join('');
  $$('#fq [data-fv]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-fv')===S.fqView && !!b.closest('.fq-sw')); b.onclick = function(){ S.fqView = b.getAttribute('data-fv'); S.archStep = -1; $('#archb').scrollTop = 0; renderFoundry(); igPlayBar(); }; }); }

/* ---------- Foundry IQ, how it answers: how the query is built, three questions from this scenario ---------- */
function igpQReq(F, q){ var kb = (F.kb||{}).name || 'knowledge-base', ef = q.effort || F.effort || 'low', mc = !!igpMcp();
  var api = mc ? '2026-11-01-preview' : '2026-10-01', E = function(s){ return esc(s); }, M = function(s){ return '<mark class="qb-cz">'+esc(String(s).replace(/\\/g, '\\\\').replace(/"/g, '\\"'))+'</mark>'; };
  var body = ef==='minimal'
    ? '{\n  "intents": [\n    { "type": "semantic", "search": "'+M(q.question)+'" }\n  ],\n  "retrievalReasoningEffort": { "kind": "'+M('minimal')+'" },\n  "outputMode": "extractiveData",\n  "includeActivity": true\n}'
    : '{\n  "messages": [\n    { "role": "user",\n      "content": [ { "type": "text", "text": "'+M(q.question)+'" } ] }\n  ],\n  "retrievalReasoningEffort": { "kind": "'+M(ef)+'" },\n  "outputMode": "extractiveData",\n  "includeActivity": true\n}';
  return '<span class="qb-v">POST</span> https://{search-service}.search.windows.net/knowledgebases(\''+M(kb)+'\')/retrieve?api-version='+E(api)+'\nAuthorization: Bearer {token}\nContent-Type: application/json\n\n'+body; }
function igpQB(){ var F = igpFQ(), Q = (F && F.queryExamples) || []; if (!Q.length) return ''; var i = Math.min(IGP.q||0, Q.length-1), q = Q[i], S0 = F.sources||[];
  var used = (q.sourceIndexes||[]).map(function(n){ return S0[n-1]; }).filter(Boolean), cites = S0.map(function(s){ return s.cite; }), ef = q.effort || F.effort || 'low';
  var kinds = {lookup:'Look up', missing:'Missing or conflicting', restricted:'Restricted caller'};
  var h = '<div class="qb" id="qb"><div class="qb-h"><div><b>How the query is built</b><span>Three questions from this scenario, sent to the same knowledge base <code>'+esc((F.kb||{}).name||'')+'</code>. Pick one to see the plan, the sources it reached, the cited answer and the request.</span></div>'+
    '<div class="qb-tabs" role="tablist">'+Q.map(function(x, j){ return '<button type="button" role="tab" data-qb="'+j+'" class="'+(j===i?'on':'')+'" aria-selected="'+(j===i)+'"><span>'+(j+1)+'</span>'+esc(x.label || kinds[x.kind] || ('Question '+(j+1)))+'</button>'; }).join('')+'</div></div>';
  h += '<div class="qb-b"><div class="qb-l"><div class="qb-q">'+FQ_CHAT+'<div><b>\u201c'+esc(q.question)+'\u201d</b><span>'+esc(q.caller||'')+(q.scope?' \u00b7 '+esc(q.scope):'')+'</span></div></div>'+
    '<div class="qb-eff"><em>Reasoning effort</em>'+['minimal','low','medium'].map(function(x){ return '<span class="'+(x===ef?'on':'')+(x==='minimal' && igpMcp()?' off':'')+'">'+x+'</span>'; }).join('')+'<small>'+(igpMcp() ? 'MCP Server knowledge sources need low or medium.' : 'Minimal skips the planning model.')+'</small></div>'+
    '<p class="qb-t">Planned subqueries</p><ol class="qb-sq">'+(q.subqueries||[]).map(function(s){ return '<li>'+esc(s)+'</li>'; }).join('')+'</ol>'+
    '<p class="qb-t">Knowledge sources it reached</p><div class="qb-src">'+used.map(function(s){ var n = S0.indexOf(s)+1; return '<span class="qb-s'+(s.kind==='mcp'?' mcp':'')+'">'+(KSI[s.kind]||'')+'<b>'+esc(igpSrcName(s))+'</b><i class="fqn">'+n+'</i></span>'; }).join('')+'</div></div>';
  h += '<div class="qb-r"><div class="qb-a"><p class="qb-t">Cited answer</p><p>'+fqText(q.expected, cites)+'</p></div><div class="qb-d"><p class="qb-t">'+FQ_LOCK+' Asked by someone without access</p><p>'+esc(q.denied||'')+'</p></div>'+
    '<details class="qb-c"><summary><span>Retrieve request</span><em>Highlighted: what this scenario sets</em><button type="button" class="btn sm" data-qbcopy="1">'+IGP_I.copy+' Copy</button></summary><pre>'+igpQReq(F, q)+'</pre></details>'+
    '<div class="qb-ln">'+igpLearn('Query a knowledge base with the retrieve action', 'Retrieve API')+igpLearn('Set retrieval reasoning effort', 'Reasoning effort')+(igpMcp()?igpLearn('MCP Server knowledge source', 'MCP knowledge source'):'')+'</div></div></div></div>';
  return h; }
function igpQBBind(){ $$('#qb [data-qb]').forEach(function(b){ b.onclick = function(){ IGP.q = +b.getAttribute('data-qb'); var o = $('#qb'); if (o){ o.outerHTML = igpQB(); igpQBBind(); } }; });
  var c = $('#qb [data-qbcopy]'); if (c) c.onclick = function(e){ e.preventDefault(); e.stopPropagation(); var pre = $('#qb pre'); if (pre && typeof igCopy7==='function') igCopy7(pre.textContent, '', c, 'Copied'); }; }

/* ---------- Foundry IQ, knowledge graph: a 3D view of the same facts, with the walk lit ---------- */
function igpHash(s){ var h = 0; s = String(s); for (var i=0;i<s.length;i++) h = (h*31 + s.charCodeAt(i))|0; return ((h>>>0)%1000)/1000; }
function igpRgb(hex){ var m = /^#?([0-9a-f]{6})$/i.exec(String(hex||'')); if (!m) return [123,92,214]; var v = parseInt(m[1], 16); return [(v>>16)&255, (v>>8)&255, v&255]; }
function igp3dInit(){ var K = IG && IG.kgraph, g = $('#kgg'); if (!K || !g || g.querySelector('.kg3')) return;
  var svg = g.querySelector('.kg-svg'); g.insertAdjacentHTML('afterbegin', '<div class="kg3" id="kg3"><canvas id="kg3c" aria-label="3D knowledge graph of the facts behind the answer" role="img"></canvas><div class="kg3-ui"><div class="kg3-sw"><button type="button" data-kg3="3d" class="on">3D</button><button type="button" data-kg3="2d">Flat</button></div><span class="kg3-h">'+IGP_I.rot+' Drag to turn</span></div><div class="kg3-tip" id="kg3tip"></div></div>');
  if (svg) svg.style.display = 'none';
  $$('#kg3 [data-kg3]').forEach(function(b){ b.onclick = function(){ var flat = b.getAttribute('data-kg3')==='2d'; $$('#kg3 [data-kg3]').forEach(function(x){ x.classList.toggle('on', x===b); }); var c = $('#kg3c'); if (c) c.style.display = flat ? 'none' : 'block'; if (svg) svg.style.display = flat ? 'block' : 'none'; $('#kg3').classList.toggle('flat', flat); }; });
  var types = (K.types||[]).map(function(t){ return t.k; }), tc = {}, hasTP = typeof hwKgTopics==='function' && hwKgTopics(K).length>0; (K.types||[]).forEach(function(t){ tc[t.k] = t.c; });
  var N = (K.nodes||[]).map(function(n){ var ti = Math.max(0, types.indexOf(n.type)), tn = Math.max(1, types.length-1), L = String(n.label).split('|');
    return {id:n.id, a:L[0], b:L[1]||'', c:tc[n.type]||'#7B5CD6', x:(n.x-50)/50, y:hasTP ? 0.12 + (n.y-50)/50*0.54 : (n.y-50)/50*0.66, z:(types.length>1 ? (ti/tn - 0.5)*1.05 : 0) + (igpHash(n.id)-0.5)*0.34}; });
  var idx = {}; N.forEach(function(n, i){ idx[n.id] = i; });
  var TP0 = typeof hwKgTopics==='function' ? hwKgTopics(K) : [], nT = TP0.length;
  var T = TP0.map(function(t, i){ var ids = (t.nodes||[]).map(function(id){ return idx[id]; }).filter(function(v){ return v!=null; }), cx = 0, cz = 0;
    ids.forEach(function(j){ cx += N[j].x; cz += N[j].z; }); if (ids.length){ cx /= ids.length; cz /= ids.length; }
    var th = -Math.PI/2 + (i + 0.5)*2*Math.PI/Math.max(1, nT), rr = nT>1 ? 0.8 : 0; return {n:t.n, ids:ids, x:Math.cos(th)*rr, y:-0.8, z:Math.sin(th)*rr}; });
  var E = (K.edges||[]).map(function(e, k){ return {k:k, a:idx[e.from], b:idx[e.to], l:e.label, cite:e.cite, neg:!!e.neg}; }).filter(function(e){ return e.a!=null && e.b!=null; });
  var stars = []; for (var s=0;s<70;s++) stars.push([igpHash('s'+s), igpHash('t'+s*7), 0.3+igpHash('u'+s)*0.7]);
  IGP.kg = {N:N, E:E, T:T, mode:(typeof HW!=='undefined' && HW.kgMode) || 'both', selT:-1, hoverT:-1, stars:stars, yaw:-0.5, pitch:-0.32, vy:IGP_RM?0:0.0026, drag:null, hover:-1, lit:null, front:false, frames:0};
  var c = $('#kg3c'); c.onpointerdown = function(e){ IGP.kg.drag = {x:e.clientX, y:e.clientY, yaw:IGP.kg.yaw, pitch:IGP.kg.pitch}; c.setPointerCapture && c.setPointerCapture(e.pointerId); c.classList.add('grab'); };
  c.onpointermove = function(e){ var G = IGP.kg; if (!G) return; var r = c.getBoundingClientRect(), mx = e.clientX-r.left, my = e.clientY-r.top;
    if (G.drag){ G.yaw = G.drag.yaw + (e.clientX-G.drag.x)*0.008; G.pitch = Math.max(-1.1, Math.min(0.5, G.drag.pitch + (e.clientY-G.drag.y)*0.006)); G.front = false; return; }
    var best = -1, bd = 22*22; (G.P||[]).forEach(function(p, i){ var dx = p.sx-mx, dy = p.sy-my, d = dx*dx+dy*dy; if (d<bd){ bd = d; best = i; } });
    var bt = -1, btd = 24*24; (G.TQ||[]).forEach(function(p, i){ var dx = p.sx-mx, dy = p.sy-my, d = dx*dx+dy*dy; if (d<btd){ btd = d; bt = i; } });
    if (bt>=0 && (best<0 || btd<bd)) best = -1; else bt = -1; G.hover = best; G.hoverT = bt;
    var tip = $('#kg3tip'); if (tip){ if (bt>=0){ var tt = G.T[bt]; tip.innerHTML = '<b>'+esc(tt.n)+'</b><span>Topic \u00b7 a theme across the collection</span><em>Covers '+tt.ids.map(function(j){ return esc(G.N[j].a); }).join(', ')+'</em>'; tip.style.left = Math.min(r.width-220, mx+14)+'px'; tip.style.top = Math.max(6, my-10)+'px'; tip.classList.add('on'); }
      else if (best>=0){ var n = G.N[best], facts = G.E.filter(function(x){ return x.a===best || x.b===best; }).length; tip.innerHTML = '<b>'+esc(n.a)+'</b>'+(n.b?'<span>Entity \u00b7 '+esc(n.b)+'</span>':'<span>Entity</span>')+'<em>'+facts+' cited fact'+(facts===1?'':'s')+'</em>'; tip.style.left = Math.min(r.width-200, mx+14)+'px'; tip.style.top = Math.max(6, my-10)+'px'; tip.classList.add('on'); } else tip.classList.remove('on'); } };
  c.onpointerup = c.onpointercancel = function(){ if (IGP.kg) IGP.kg.drag = null; c.classList.remove('grab'); };
  c.onpointerleave = function(){ if (IGP.kg){ IGP.kg.hover = -1; IGP.kg.hoverT = -1; } var tip = $('#kg3tip'); if (tip) tip.classList.remove('on'); };
  igpKgLit(); if (!IGP.kgRaf) IGP.kgRaf = requestAnimationFrame(igpKgFrame); }
function igpKgLit(){ var G = IGP.kg, K = IG && IG.kgraph; if (!G || !K) return; var st = (K.steps||[])[S.archStep]; G.lit = (S.fqView==='graph' && st) ? {n:st.nodes||null, e:st.edges||null} : null; G.front = !!G.lit; }
function igpKgFrame(ts){ IGP.kgRaf = 0; var c = document.getElementById('kg3c'), G = IGP.kg; if (!c || !G){ IGP.kg = c ? G : null; return; }
  IGP.kgRaf = requestAnimationFrame(igpKgFrame); if (c.style.display==='none' || !c.offsetWidth) return; G.frames++;
  var hasT = !!(G.T && G.T.length), dpr = Math.min(2, window.devicePixelRatio||1), W = c.clientWidth, H = hasT ? Math.max(420, Math.min(520, Math.round(W*0.64))) : Math.max(360, Math.min(470, Math.round(W*0.6))), yo = hasT ? 30 : 0;
  if (c.width!==Math.round(W*dpr) || c.height!==Math.round(H*dpr)){ c.width = Math.round(W*dpr); c.height = Math.round(H*dpr); c.style.height = H+'px'; }
  var x = c.getContext('2d'); x.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (!G.drag){ if (G.front){ var tgt = Math.round(G.yaw/(2*Math.PI))*2*Math.PI - 0.32; G.yaw += (tgt-G.yaw)*0.06; G.pitch += (-0.24-G.pitch)*0.06; } else G.yaw += G.vy; }
  var bg = x.createRadialGradient(W*0.5, H*0.42, 20, W*0.5, H*0.5, Math.max(W, H)*0.72); bg.addColorStop(0, '#2C2172'); bg.addColorStop(0.55, '#1A1450'); bg.addColorStop(1, '#0E0B2E');
  x.fillStyle = bg; x.fillRect(0, 0, W, H);
  G.stars.forEach(function(s){ x.fillStyle = 'rgba(255,255,255,'+(0.08+0.22*s[2]*(0.6+0.4*Math.sin(ts/1400+s[0]*9)))+')'; x.fillRect(s[0]*W, s[1]*H, 1.4, 1.4); });
  var cy = Math.cos(G.yaw), sy = Math.sin(G.yaw), cp = Math.cos(G.pitch), sp = Math.sin(G.pitch), dist = 3.1, f = Math.min(W*0.33, H*0.56)*dist;
  function pj(px, py, pz){ var x1 = px*cy + pz*sy, z1 = -px*sy + pz*cy, y2 = py*cp - z1*sp, z2 = py*sp + z1*cp, k = f/(dist - z2); return {sx:W/2 + x1*k, sy:H/2 + yo + y2*k, z:z2, k:k}; }
  x.save(); x.strokeStyle = 'rgba(160,140,255,.16)'; x.lineWidth = 1; for (var r=1;r<=3;r++){ x.beginPath(); for (var a=0;a<=64;a++){ var t0 = a/64*Math.PI*2, q0 = pj(Math.cos(t0)*0.42*r, 0.62, Math.sin(t0)*0.42*r); if (a===0) x.moveTo(q0.sx, q0.sy); else x.lineTo(q0.sx, q0.sy); } x.stroke(); } x.restore();
  var P = G.N.map(function(n){ return pj(n.x, n.y, n.z); }); G.P = P;
  var kmin = f/(dist+1), kmax = f/(dist-1), lit = G.lit, hov = G.hover;
  var md = G.mode||'both', TT = md==='entities' ? [] : (G.T||[]), TQ = TT.map(function(t){ return pj(t.x, t.y, t.z); }); G.TQ = TQ;
  var tsel = G.hoverT>=0 ? G.hoverT : (G.selT>=0 ? G.selT : -1), tcov = tsel>=0 && TT[tsel] ? TT[tsel].ids : null, fadeE = md==='topics';
  var eA = function(i){ return tcov ? (tcov.indexOf(i)>=0 ? 1 : 0.3) : (fadeE ? 0.36 : 1); };
  var litN = function(i){ return !lit || !lit.n || lit.n.indexOf(G.N[i].id)>=0; }, litE = function(e){ return !lit || !lit.e || lit.e.indexOf(e.k)>=0; }, hovE = function(e){ return hov>=0 && (e.a===hov || e.b===hov); };
  var F1 = function(d){ return '700 '+(11+1.5*d).toFixed(1)+'px "Segoe UI",Arial,sans-serif'; }, F2 = function(d){ return '400 '+(10+d).toFixed(1)+'px "Segoe UI",Arial,sans-serif'; };
  // node geometry and label boxes first, so edge labels can avoid them
  var L = P.map(function(p, i){ var n = G.N[i], d = Math.max(0, Math.min(1, (p.k-kmin)/(kmax-kmin))), rad = (7 + 6*d) * (i===hov ? 1.25 : 1);
    x.font = F1(d); var w1 = x.measureText(n.a).width; x.font = F2(d); var w2 = n.b ? x.measureText(n.b).width : 0;
    var bw = Math.max(w1, w2) + 16, bh = n.b ? 34 : 22, bx = p.sx + rad + 6, by = p.sy - bh/2; if (bx + bw > W - 6) bx = p.sx - rad - 6 - bw;
    return {d:d, rad:rad, bx:bx, by:by, bw:bw, bh:bh}; });
  var taken = L.map(function(l, i){ return [l.bx-2, l.by-2, l.bw+4, l.bh+4]; }).concat(P.map(function(p, i){ return [p.sx-L[i].rad-2, p.sy-L[i].rad-2, L[i].rad*2+4, L[i].rad*2+4]; }));
  var hit = function(r){ for (var k=0;k<taken.length;k++){ var t = taken[k]; if (r[0] < t[0]+t[2] && r[0]+r[2] > t[0] && r[1] < t[1]+t[3] && r[1]+r[3] > t[1]) return true; } return false; };
  // topics: a layer above the entities, each linked to the entities it covers by a dashed line
  var tOrd = TQ.map(function(q, i){ return i; }).sort(function(a, b){ return TQ[b].z - TQ[a].z; }), TL = [], tBox = [[W - 400, 0, 400, 48]];
  var tHit = function(r){ for (var k=0;k<tBox.length;k++){ var t = tBox[k]; if (r[0] < t[0]+t[2] && r[0]+r[2] > t[0] && r[1] < t[1]+t[3] && r[1]+r[3] > t[1]) return true; } return false; };
  tOrd.forEach(function(i){ var q = TQ[i], t = TT[i], rr = 10 + 4*Math.max(0, Math.min(1, (q.k-kmin)/(kmax-kmin))); x.font = '700 11.5px "Segoe UI",Arial,sans-serif'; var nw = x.measureText(t.n).width, bw = nw + 52, bh = 21, cand = [[q.sx + rr + 6, q.sy - bh/2], [q.sx - rr - 6 - bw, q.sy - bh/2], [q.sx - bw/2, q.sy - rr - bh - 4], [q.sx - bw/2, q.sy + rr + 4]], pick = null;
    cand.some(function(c){ var bx = Math.max(6, Math.min(W - 6 - bw, c[0])), by = Math.max(6, Math.min(H - 6 - bh, c[1])), r = [bx, by, bw, bh]; if (!pick) pick = r; if (!tHit(r)){ pick = r; return true; } return false; });
    tBox.push(pick); TL[i] = {rr:rr, bx:pick[0], by:pick[1], bw:bw, bh:bh}; });
  TL.forEach(function(l){ taken.push([l.bx-2, l.by-2, l.bw+4, l.bh+4]); });
  TQ.forEach(function(q, i){ var hi = i===tsel; TT[i].ids.forEach(function(j){ var p = P[j]; x.save(); x.setLineDash([3, 5]); x.lineDashOffset = IGP_RM ? 0 : -ts/80; x.strokeStyle = 'rgba(255,200,87,'+(hi ? 0.9 : (tsel>=0 ? 0.1 : (fadeE ? 0.6 : 0.28)))+')'; x.lineWidth = hi ? 2.1 : 1.3; x.beginPath(); x.moveTo(q.sx, q.sy); x.lineTo(p.sx, p.sy); x.stroke(); x.restore(); }); });
  var es = G.E.slice().sort(function(a, b){ return (P[a.a].z+P[a.b].z) - (P[b.a].z+P[b.b].z); }), pills = [];
  es.forEach(function(e){ var A = P[e.a], B = P[e.b], on = (lit && litE(e)) || hovE(e), dim = (lit && !litE(e)) || (hov>=0 && !hovE(e)), ca = igpRgb(G.N[e.a].c), cb = igpRgb(G.N[e.b].c);
    var gr = x.createLinearGradient(A.sx, A.sy, B.sx, B.sy), al = (dim ? 0.12 : (on ? 0.95 : 0.42)) * (on ? 1 : Math.min(eA(e.a), eA(e.b)));
    gr.addColorStop(0, 'rgba('+ca.join(',')+','+al+')'); gr.addColorStop(1, 'rgba('+cb.join(',')+','+al+')');
    x.save(); if (e.neg){ x.setLineDash([6, 5]); gr = 'rgba(255,120,140,'+(dim?0.16:(on?0.95:0.6))+')'; } x.strokeStyle = gr; x.lineWidth = on ? 2.6 : 1.4; if (on && !e.neg){ x.shadowColor = 'rgba(190,170,255,.75)'; x.shadowBlur = 12; }
    x.beginPath(); x.moveTo(A.sx, A.sy); x.lineTo(B.sx, B.sy); x.stroke(); x.restore();
    var ang = Math.atan2(B.sy-A.sy, B.sx-A.sx), rB = L[e.b].rad, hx = B.sx - Math.cos(ang)*(rB+3), hy = B.sy - Math.sin(ang)*(rB+3);
    x.fillStyle = e.neg ? 'rgba(255,120,140,'+(dim?0.2:0.9)+')' : 'rgba(225,215,255,'+(dim?0.15:(on?0.95:0.55))+')'; x.beginPath(); x.moveTo(hx, hy); x.lineTo(hx-Math.cos(ang-0.42)*8, hy-Math.sin(ang-0.42)*8); x.lineTo(hx-Math.cos(ang+0.42)*8, hy-Math.sin(ang+0.42)*8); x.closePath(); x.fill();
    if (on && !IGP_RM) for (var q=0;q<2;q++){ var t = ((ts/1300) + q*0.5) % 1; x.save(); x.fillStyle = 'rgba(255,255,255,.95)'; x.shadowColor = '#B9A6FF'; x.shadowBlur = 10; x.beginPath(); x.arc(A.sx+(B.sx-A.sx)*t, A.sy+(B.sy-A.sy)*t, 2.6, 0, Math.PI*2); x.fill(); x.restore(); }
    if (dim) return;
    x.font = '600 11px "Segoe UI",Arial,sans-serif'; var tw = on ? x.measureText(e.l).width + 30 : 15, th = on ? 20 : 15, best = null;
    var nx = -Math.sin(ang), ny = Math.cos(ang); [0.5, 0.4, 0.6, 0.32, 0.68, 0.25, 0.75].some(function(tt){ return [0, 15, -15, 28, -28].some(function(o){ var mx = A.sx+(B.sx-A.sx)*tt + nx*o, my = A.sy+(B.sy-A.sy)*tt + ny*o, rr = [mx-tw/2, my-th/2, tw, th]; if (!best) best = rr; if (!hit(rr)){ best = rr; return true; } return false; }); });
    taken.push(best); pills.push({e:e, r:best, on:on}); });
  var ord = P.map(function(p, i){ return i; }).sort(function(a, b){ return P[a].z - P[b].z; });
  ord.forEach(function(i){ var p = P[i], n = G.N[i], l = L[i], d = l.d, on = lit ? litN(i) : true, hv = i===hov, rgb = igpRgb(n.c), ea = eA(i), al = ((lit && !on) ? 0.22 : (0.55 + 0.45*d)) * ea;
    x.save(); if ((lit && on) || hv || (tcov && tcov.indexOf(i)>=0)){ x.shadowColor = 'rgba('+rgb.join(',')+',.95)'; x.shadowBlur = 18; }
    var gr = x.createRadialGradient(p.sx-l.rad*0.35, p.sy-l.rad*0.35, l.rad*0.15, p.sx, p.sy, l.rad); gr.addColorStop(0, 'rgba(255,255,255,'+al+')'); gr.addColorStop(0.35, 'rgba('+rgb.join(',')+','+al+')'); gr.addColorStop(1, 'rgba('+rgb.map(function(v){ return Math.round(v*0.55); }).join(',')+','+al+')');
    x.fillStyle = gr; x.beginPath(); x.arc(p.sx, p.sy, l.rad, 0, Math.PI*2); x.fill(); x.restore();
    x.globalAlpha = ((lit && !on) ? 0.3 : (0.74 + 0.26*d)) * (ea<1 ? Math.max(0.3, ea) : 1); x.fillStyle = 'rgba(255,255,255,.95)'; igpRR(x, l.bx, l.by, l.bw, l.bh, 8); x.fill(); x.fillStyle = n.c; igpRR(x, l.bx, l.by, 4, l.bh, 2); x.fill();
    x.fillStyle = '#1b1a19'; x.textAlign = 'left'; x.textBaseline = 'middle'; x.font = F1(d); x.fillText(n.a, l.bx+9, l.by + (n.b ? 11 : l.bh/2+0.5));
    if (n.b){ x.fillStyle = '#605e5c'; x.font = F2(d); x.fillText(n.b, l.bx+9, l.by+24); } x.globalAlpha = 1; });
  TQ.forEach(function(q, i){ var t = TT[i], l = TL[i], hi = i===tsel, a = (lit ? 0.55 : 1) * (tsel>=0 && !hi ? 0.55 : 1);
    x.save(); x.globalAlpha = a; if (hi){ x.shadowColor = 'rgba(255,200,87,.95)'; x.shadowBlur = 18; }
    x.fillStyle = 'rgba(255,200,87,'+(hi ? 0.34 : 0.17)+')'; x.beginPath(); x.arc(q.sx, q.sy, l.rr, 0, Math.PI*2); x.fill(); x.shadowBlur = 0;
    x.setLineDash([3.5, 3]); x.lineDashOffset = IGP_RM ? 0 : ts/150; x.strokeStyle = '#FFC857'; x.lineWidth = 2; x.beginPath(); x.arc(q.sx, q.sy, l.rr, 0, Math.PI*2); x.stroke(); x.setLineDash([]);
    x.fillStyle = '#FFC857'; x.beginPath(); x.arc(q.sx, q.sy, 3.2, 0, Math.PI*2); x.fill();
    x.fillStyle = 'rgba(30,22,78,.94)'; igpRR(x, l.bx, l.by, l.bw, l.bh, 11); x.fill(); x.strokeStyle = hi ? '#FFC857' : 'rgba(255,200,87,.6)'; x.lineWidth = 1.2; igpRR(x, l.bx, l.by, l.bw, l.bh, 11); x.stroke();
    x.textAlign = 'left'; x.textBaseline = 'middle'; x.fillStyle = '#FFC857'; x.font = '800 8.5px "Segoe UI",Arial,sans-serif'; x.fillText('TOPIC', l.bx + 9, l.by + l.bh/2 + 0.5);
    x.fillStyle = '#fff'; x.font = '700 11.5px "Segoe UI",Arial,sans-serif'; x.fillText(t.n, l.bx + 44, l.by + l.bh/2 + 0.5); x.restore(); });
  pills.forEach(function(o){ var e = o.e, r = o.r, mx = r[0]+r[2]/2, my = r[1]+r[3]/2; x.textBaseline = 'middle';
    if (o.on){ x.fillStyle = e.neg ? 'rgba(255,236,240,.97)' : 'rgba(255,255,255,.97)'; igpRR(x, r[0], r[1], r[2], r[3], 10); x.fill();
      x.fillStyle = e.neg ? '#a4262c' : '#2B1F6E'; x.textAlign = 'left'; x.font = '600 11px "Segoe UI",Arial,sans-serif'; x.fillText(e.l, r[0]+9, my+0.5);
      x.fillStyle = '#7B5CD6'; x.beginPath(); x.arc(r[0]+r[2]-11, my, 7.5, 0, Math.PI*2); x.fill(); x.fillStyle = '#fff'; x.font = '700 9.5px "Segoe UI",Arial,sans-serif'; x.textAlign = 'center'; x.fillText(String(e.cite), r[0]+r[2]-11, my+0.5); }
    else { x.fillStyle = 'rgba(123,92,214,.9)'; x.beginPath(); x.arc(mx, my, 7, 0, Math.PI*2); x.fill(); x.fillStyle = '#fff'; x.font = '700 9px "Segoe UI",Arial,sans-serif'; x.textAlign = 'center'; x.fillText(String(e.cite), mx, my+0.5); } }); }
function igpRR(x, l, t, w, h, r){ x.beginPath(); x.moveTo(l+r, t); x.lineTo(l+w-r, t); x.quadraticCurveTo(l+w, t, l+w, t+r); x.lineTo(l+w, t+h-r); x.quadraticCurveTo(l+w, t+h, l+w-r, t+h); x.lineTo(l+r, t+h); x.quadraticCurveTo(l, t+h, l, t+h-r); x.lineTo(l, t+r); x.quadraticCurveTo(l, t, l+r, t); x.closePath(); }

/* ---------- Fabric IQ and Microsoft Copilot: the value people have today ---------- */
function igpModels(){ var LS = (IG && IG.estate && IG.estate.landscape) || {}, M = (LS.models||[]).map(function(m){ return m.n || m.name; }).filter(Boolean);
  if (!M.length) M = ((D.fabricIQ||{}).models||[]).map(function(m){ return m.name; }).filter(Boolean); return M; }
function igpValueToday(cls){ var M = igpModels().map(function(m){ return String(m).replace(/\s+semantic models?$/i, ''); }), pn = (D.meta.persona||{}).name, who = pn ? xFirst(pn)+' and the team' : 'People';
  var on = !M.length ? 'the Power BI semantic models people already trust' : (M.length===1 ? 'the '+M[0]+' semantic model' : 'the '+M.slice(0, -1).join(', ')+' and '+M[M.length-1]+' semantic models');
  return '<div class="vt '+(cls||'')+'" data-es="agents"><span class="vt-tag">'+IGP_I.check+' Value you have today</span><div class="vt-b"><b>Ask data questions in Microsoft Copilot, from the semantic models you already trust.</b>'+
    '<span>With a Microsoft 365 Copilot license, '+esc(who)+' can ask in plain language in Copilot Chat and get answers from '+esc(on)+', with their own Power BI permissions, row-level security and sensitivity labels. Foundry agents can query the same models today through the Fabric IQ MCP server, as the person asking. Where those models are in place, there is nothing new to build to start.</span></div>'+
    '<div class="vt-l">'+igpLearn('Fabric IQ in Microsoft 365 Copilot Chat', 'Copilot Chat with Power BI')+igpLearn('Get started with the Fabric IQ MCP server', 'Fabric IQ MCP server')+'</div></div>'; }

function igpCopValue(t){ var P = (t && t.pbi) || {}, pn = (D.meta.persona||{}).name, who = pn ? xFirst(pn) : 'People';
  return '<div class="vt cop"><span class="vt-tag">'+IGP_I.check+' Value today</span><span class="vt-c"><b>Available today with a Microsoft 365 Copilot license.</b> '+esc(who)+' asked '+(P.model ? 'the <b>'+esc(P.model)+'</b> semantic model' : 'a Power BI semantic model')+' in plain language and got a governed answer with their own permissions. No agent, nothing new to build. Foundry agents use the same model through the Fabric IQ MCP server.</span></div>'; }

/* ---------- Agent details: runtimes and developer tools ---------- */
function igpRuntimeHTML(){ var by = {}; AG.forEach(function(a){ (by[a.runtime] = by[a.runtime] || []).push(a.name); });
  var XP = (D.experiences && D.experiences.voice) ? ((D.experiences.voice.agent||{}).name || 'Voice agent') : null;
  var R = [
    {k:'prompt', t:'Prompt agent', s:'Configured in Foundry, no code to host', w:'Instructions, model, knowledge and toolbox tools. Choose it when configuration is enough.', d:'Prompt agents'},
    {k:'hosted', t:'Hosted agent', s:'Your code, run by Foundry', w:'Bring Agent Framework, LangGraph, the Copilot SDK or your own code; Foundry runs it with its own identity, endpoint, scaling and tracing.', d:'Hosted agents in Foundry Agent Service'},
    {k:'copilot-studio', t:'Copilot Studio agent', s:'Low code, built and owned by a business team', w:'Makers build it in Copilot Studio and keep it current for their team, in the same flow as the Foundry agents.', d:'Copilot Studio overview'},
    {k:'voice', t:'Voice agent', s:'A prompt agent with real-time speech', w:'Voice Live handles speech in and out, interruptions and turn-taking for the same agent.', d:'Build a voice agent with Voice Live'},
    {k:'app', t:'Your own app', s:'Models and tools through the Responses API', w:'Your application owns hosting and lifecycle and calls models and tools directly. Choose it when an existing app needs AI inside it.', d:'Responses API quickstart'}];
  var h = '<div class="rtx"><div class="rtx-h"><div><b>Runtime choices in Microsoft Foundry</b><span>Pick the runtime per agent; the toolboxes, knowledge, identity and governance stay the same.</span></div></div><div class="rtx-g">';
  R.forEach(function(r){ var used = r.k==='voice' ? (XP ? [XP] : []) : (by[r.k]||[]);
    h += '<div class="rtx-c'+(used.length?' used':'')+'"><div class="rtx-t"><b>'+esc(r.t)+'</b><span>'+esc(r.s)+'</span></div><p>'+esc(r.w)+'</p><div class="rtx-u">'+(used.length ? '<em>Here</em>'+used.map(function(n){ return '<i>'+esc(n)+'</i>'; }).join('') : '<em class="no">Not used in this scenario</em>')+'</div>'+igpLearn(r.d, 'Learn')+'</div>'; });
  h += '</div><div class="rtx-dev"><div class="rtx-di">'+IGP_I.spark+'</div><div><b>Developer tools: the Foundry Dev Pack</b><span>Build, test and deploy these agents from the editor and terminal: the Foundry CLI, the Microsoft Foundry skill for coding agents and editor integrations. It is developer tooling, not a runtime. Agent Framework, LangGraph and the Copilot SDK are harnesses that run inside a hosted agent or your own app.</span></div><div class="rtx-dl">'+igpLearn('The Foundry Dev Pack', 'Foundry Dev Pack')+igpLearn('Use the Microsoft Foundry skill', 'Foundry skill')+igpLearn('Agent tracing in Foundry', 'Tracing')+'</div></div></div>';
  return h; }

/* ---------- Agents working together: why this many agents ---------- */
function igpTeamHTML(){ var O = SC.orchestration; if (!O) return ''; var n = AG.length, W = ['zero','one','two','three','four','five','six','seven','eight','nine','ten'];
  var P = O.pattern==='concurrent' ? 'Concurrent readers, then serial writes' : (typeof PATN!=='undefined' && PATN[O.pattern]) || O.pattern;
  var sg = typeof patSegs==='function' ? patSegs() : [], rts = {}; AG.forEach(function(a){ rts[a.runtime] = (rts[a.runtime]||0) + 1; });
  var J = {concurrent:' \u2016 ', manager:' \u2016 ', magentic:' \u2016 ', 'group-chat':' \u21c4 '};
  var flow = sg.length ? '<div class="tmd-f"><em>How the parts fit</em><div class="tmd-fl">'+sg.map(function(s, i){ return (i?'<span class="tmd-ar">\u2192</span>':'')+'<div class="tmd-fp p-'+esc(s.pattern)+'"><span>'+(i+1)+' \u00b7 '+esc(PATN[s.pattern]||s.pattern)+'</span><b>'+esc(s.label||'')+'</b><i>'+(s.agents||[]).map(function(id){ var g = agent(id); return esc(g ? g.name : id); }).join(J[s.pattern]||' \u2192 ')+'</i></div>'; }).join('')+'</div></div>' : '';
  var pat = '<div class="tmd-p"><span class="tmd-pn p-'+esc(O.pattern)+'">'+esc((typeof PATN!=='undefined' && PATN[O.pattern]) || O.pattern)+'</span><p>'+esc(O.patternWhy || (typeof PATD!=='undefined' && PATD[O.pattern]) || '')+'</p>'+
    '<div class="tmd-mix">'+[['prompt','Foundry prompt agent'],['hosted','Foundry hosted agent'],['copilot-studio','Copilot Studio agent']].filter(function(r){ return rts[r[0]]; }).map(function(r){ return '<span class="rt '+r[0]+'">'+rts[r[0]]+' \u00d7 '+r[1]+'</span>'; }).join('')+'</div></div>';
  var deps = AG.filter(function(a){ return (a.dependsOn||[]).length; }).map(function(a){ return '<li><b>'+esc(a.name)+'</b> waits for '+(a.dependsOn||[]).map(function(id){ var g = agent(id); return esc(g ? g.name : id); }).join(', ')+'</li>'; }).join('');
  return '<details class="tmd"'+NEWA+'><summary><span class="tmd-n">'+n+'</span><div><b>Why '+(W[n]||n)+' agent'+(n===1?'':'s')+' for this process</b><span>'+esc(P)+(sg.length ? ': '+sg.map(function(s){ return esc(PATN[s.pattern]||s.pattern); }).join(' \u2192 ') : '')+' \u00b7 sized to the work, not to a template</span></div><i>Show the design</i></summary>'+
    pat + flow +
    '<div class="tmd-g"><div><em>Why this team</em><p>'+esc(O.rationale||'')+'</p></div><div><em>Alternatives considered</em><p>'+esc(O.alternatives||'')+'</p></div><div><em>How results come together</em><p>'+esc(O.aggregation||'')+'</p></div><div><em>When something fails</em><p>'+esc(O.failurePolicy||'')+'</p></div></div>'+
    (deps ? '<div class="tmd-d"><em>Who waits for whom</em><ul>'+deps+'</ul></div>' : '')+
    '<div class="tmd-b"><span>Budget per '+RN()+'</span><i>'+esc(O.maxTurns)+' turns</i><i>'+esc(O.maxToolCalls)+' tool calls</i><i>'+esc(O.timeoutSeconds)+' s</i>'+igpLearn('Agent-to-agent (A2A) tool', 'A2A handoffs')+'</div></details>'; }

/* ---------- the customer's logo, when the builder embedded one; the brand monogram otherwise ---------- */
function igpLogo(){ var L = (D.meta.brand||{}).logo; if (!L || !/^data:image\//.test(L)) return;
  $$('.apphead .logo, .xph .logo, .xp-logo').forEach(function(el){ if (el.querySelector('img')) return; el.innerHTML = '<img src="'+esc(L)+'" alt="'+esc(D.meta.customer||'')+' logo">'; el.classList.add('has-img'); }); }

/* ---------- boot: wrap the engine once every earlier layer is in place ---------- */
var IGP_ONE = 'Data Everywhere Unlocked for Agents';
function igpRelabel(o){
  if (typeof o==='string') return o.replace(/bring data anywhere( for agents)?/gi, IGP_ONE).replace(/\*\*Ready for agents\*\*/gi, '**'+IGP_ONE+'**').replace(/^Ready for agents(?=$|:|\s[\u00b7\u2014-])/i, IGP_ONE);
  if (Array.isArray(o)){ for (var i=0;i<o.length;i++) o[i] = igpRelabel(o[i]); return o; }
  if (o && typeof o==='object'){ for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) o[k] = igpRelabel(o[k]); return o; }
  return o; }
function igPlusBoot(){
  igpRelabel(D); if (IG && IG !== D.iqx) igpRelabel(IG); var E = IG && IG.estate; if (E && !E.oneLabel) E.oneLabel = IGP_ONE;
  igLxHTML = function(k){ return igpLxHTML(k); }; igLxBind = function(){}; igLxEnsure = igpLxEnsure; igpLxBind();
  var _pm = igPlayMode; igPlayMode = function(){ if (S.archTab==='foundry' && S.fqView==='evolve' && igpFQ()) return 'ev'; return _pm(); };
  var _ps = playSteps; playSteps = function(){ if (igPlayMode()==='ev') return igpEvSteps(); return _ps(); };
  var _pc = playCaption; playCaption = function(){ if (igPlayMode()!=='ev') return _pc();
    var st = igpEvSteps()||[], i = S.archStep, n = st.length;
    if (i<0) $('#archcap').innerHTML = '<b>Play the evolution</b>From traditional RAG to an agent wiring every source, to one Foundry IQ knowledge base ('+n+' steps).';
    else $('#archcap').innerHTML = '<b>Step '+(i+1)+' of '+n+' \u00b7 '+esc(st[i].title)+'</b>'+esc(st[i].caption);
    igpEvLight(); $('#apPrev').disabled = i<=0; $('#apNext').textContent = i<0 ? 'Play the evolution' : (i>=n-1 ? 'Finish' : 'Next'); };
  var _rf = renderFoundry; renderFoundry = function(){ if (!igpFQ()) return _rf(); if (!S.fqView) S.fqView = 'evolve';
    if (S.fqView==='evolve'){ igpEvRender(); return; }
    _rf(); igpFqSwitch();
    if (S.fqView==='answer'){ var fq = $('#fq'), c = fq && (fq.querySelector(':scope > .ksx') || fq.querySelector(':scope > .concept')), qb = igpQB(); if (qb && fq && !$('#qb')){ if (c) c.insertAdjacentHTML('beforebegin', qb); else fq.insertAdjacentHTML('beforeend', qb); igpQBBind(); }
      $$('#fq .fq-row').forEach(function(r){ var s = (igpFQ().sources||[])[+r.getAttribute('data-ri')]; if (s && s.kind==='mcp'){ r.classList.add('mcp'); var sp = r.querySelector('.fq-src > span'); if (sp) sp.textContent = 'Remote \u00b7 MCP Server'; } }); }
    if (S.fqView==='graph') igp3dInit(); };
  var _kl = igKgLight; igKgLight = function(){ _kl(); igpKgLit(); };
  var _fd = fqDraw; fqDraw = function(){ if (S.fqView==='evolve') return igpEvDraw(); return _fd(); };
  var _fl = fqLight; fqLight = function(){ if (S.fqView==='evolve') return igpEvLight(); return _fl(); };
  if (typeof webRender==='function'){ var _wr = webRender; webRender = function(){ _wr.apply(this, arguments); igpWebLogo(); }; }
  if (typeof igAgentsHTML==='function'){ var _ah = igAgentsHTML; igAgentsHTML = function(E2, LS){ return igpValueToday('ls') + _ah(E2, LS); }; }
  if (typeof pbiCalloutHTMLX==='function'){ var _pb = pbiCalloutHTMLX; pbiCalloutHTMLX = function(t){ var h = _pb(t);
      h = h.replace('</b></div><ul>', '</b><span class="vt-tag sm">'+IGP_I.check+' Value today</span></div><ul>');
      return h.replace('</ul>', '<li>Foundry agents can query the same model today through the Fabric IQ MCP server, as the person asking.</li></ul>'); }; }
  if (typeof pbiCalloutHTML==='function'){ var _pci = pbiCalloutHTML; pbiCalloutHTML = function(t){ return _pci(t) + (IG ? igpCopValue(t) : ''); }; }
  if (typeof ensure==='function'){ var _en = ensure; ensure = function(target){ _en(target); if (target==='optchart' && IG && IG.loop && $('#opt').classList.contains('on')){ if (IGX.pt!=='optimize' && typeof igPortal==='function') igPortal('optimize'); var fb = $('#optb .fp') || $('#optb'); if (fb && !document.querySelector('[data-tour="optchart"]')) fb.setAttribute('data-tour', 'optchart'); } }; }
  var _rh = renderHarness; renderHarness = function(){ _rh(); var w = $('#archb .hw'); if (w && !w.querySelector('.rtx')) w.insertAdjacentHTML('beforeend', igpRuntimeHTML()); };
  if (typeof renderWorkflow==='function'){ var _rw = renderWorkflow; renderWorkflow = function(){ _rw(); if (S.wfMode==='before') return; var b = $('#archb'); if (b && SC.orchestration && !b.querySelector('.tmd')){ var top = b.querySelector('.wfintro') || b.querySelector('.ba-h'); var html = igpTeamHTML(); if (top) top.insertAdjacentHTML('afterend', html); else b.insertAdjacentHTML('afterbegin', html); } }; }
  igpLogo(); if (typeof renderHead==='function'){ var _hd = renderHead; renderHead = function(){ _hd(); igpLogo(); }; }
  var _rz; window.addEventListener('resize', function(){ clearTimeout(_rz); _rz = setTimeout(function(){ if ($('#fq.ev')) igpEvDraw(); }, 120); });
  window.__demo.plus = {evSteps:igpEvSteps, sel:igpSel, kg:function(){ return IGP.kg ? {frames:IGP.kg.frames, nodes:IGP.kg.N.length, edges:IGP.kg.E.length, lit:IGP.kg.lit} : null; }, q:function(){ return IGP.q; }};
  if (typeof igTeamBoot==='function') igTeamBoot();
}

/* ===== Microsoft IQ · the team layer =====
   Inside each agent (bottom of "Agents working together · With agents"): what every agent receives and returns, its model,
   framework and runtime, the IQs, tools and knowledge it uses, sample input and output shapes, failure handling and tests.
   Agent details: where agents run (hosting options side by side) and how to build and deploy this team in an Azure
   subscription with the Foundry Agentic Loop plugin, with prompts written from this scenario's agents at build time.
   Every view reads the demo data; any number of agents and every orchestration pattern renders. */
var IGT = {sel:null, bound:false};
function igtSvg(p, s){ return '<svg width="'+(s||15)+'" height="'+(s||15)+'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+p+'</svg>'; }
var IGT_I = {
  inb:igtSvg('<path d="M2.5 10h10M8.5 6l4 4-4 4"/><path d="M16.5 3.5v13"/>'), outb:igtSvg('<path d="M3.5 3.5v13"/><path d="M7 10h10.5M13.5 6l4 4-4 4"/>'),
  model:igtSvg('<rect x="5" y="5" width="10" height="10" rx="2"/><path d="M8 2.5v2.5M12 2.5v2.5M8 15v2.5M12 15v2.5M2.5 8h2.5M2.5 12h2.5M15 8h2.5M15 12h2.5"/>'),
  fw:igtSvg('<path d="M10 2.5l7 3.5-7 3.5-7-3.5z"/><path d="M3 10l7 3.5 7-3.5M3 13.5l7 3.5 7-3.5"/>'),
  box:igtSvg('<path d="M10 2l7 4v8l-7 4-7-4V6z"/><path d="M3 6l7 4 7-4M10 10v8"/>'),
  tool:igtSvg('<path d="M12.6 3.4a3.6 3.6 0 00-4.4 4.4L3 13l2 2 5.2-5.2a3.6 3.6 0 004.4-4.4l-2.1 2.1-2-2z"/>'),
  know:igtSvg('<path d="M4 3.5h9a2 2 0 012 2v11H6a2 2 0 01-2-2z"/><path d="M4 14.5a2 2 0 012-2h9"/>'),
  shield:igtSvg('<path d="M10 2l6.5 2.6v4.7c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V4.6z"/><path d="M7 10l2.2 2.2L13.3 8"/>'),
  test:igtSvg('<path d="M3.5 5l1.5 1.5L7.5 4M3.5 10l1.5 1.5L7.5 9M3.5 15l1.5 1.5L7.5 14M10.5 5h6M10.5 10h6M10.5 15h6"/>'),
  x:igtSvg('<path d="M5 5l10 10M15 5L5 15"/>', 16), copy:igtSvg('<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M13 7V5a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2"/>', 14),
  rocket:igtSvg('<path d="M10.2 13.2L6.8 9.8c1.6-4.2 4.6-6.6 9.7-7.3-.6 5.1-3 8.1-6.3 10.7z"/><path d="M6.8 9.8l-3.3.5 2.4-2.9M10.2 13.2l-.5 3.3 2.9-2.4"/><circle cx="12.8" cy="7.2" r="1.3"/>', 18),
  ext:igtSvg('<path d="M11 3h6v6M17 3l-8 8M14 12v4a1 1 0 01-1 1H4a1 1 0 01-1-1V7a1 1 0 011-1h4"/>', 12),
  laptop:igtSvg('<rect x="4" y="4.5" width="12" height="8" rx="1.2"/><path d="M2 15.5h16M8.5 7.5L7 9l1.5 1.5M11.5 7.5L13 9l-1.5 1.5"/>', 30),
  aca:igtSvg('<rect x="2.5" y="9" width="4.2" height="7.5" rx=".6"/><rect x="7.9" y="4.5" width="4.2" height="12" rx=".6"/><rect x="13.3" y="7" width="4.2" height="9.5" rx=".6"/>', 30),
  aks:igtSvg('<path d="M10 2.2l6.8 3.9v7.8L10 17.8l-6.8-3.9V6.1z"/><circle cx="10" cy="10" r="2.6"/><path d="M10 2.2v5.2M10 12.6v5.2M3.2 6.1l4.5 2.6M12.3 11.3l4.5 2.6M16.8 6.1l-4.5 2.6M7.7 11.3l-4.5 2.6"/>', 30),
  foundry:igtSvg('<path d="M4 15.5l6-12 6 12"/><path d="M6.5 10.5h7M8 15.5l2-4 2 4"/>', 30),
  'foundry-aks':igtSvg('<path d="M3 15.5l5-10 5 10"/><path d="M5 11.5h6"/><path d="M15 6.5l3 1.7v3.6l-3 1.7-3-1.7"/>', 30),
  gear:igtSvg('<circle cx="10" cy="10" r="2.6"/><path d="M10 2.5v2.2M10 15.3v2.2M2.5 10h2.2M15.3 10h2.2M4.7 4.7l1.6 1.6M13.7 13.7l1.6 1.6M15.3 4.7l-1.6 1.6M6.3 13.7l-1.6 1.6"/>', 17),
  lock:igtSvg('<rect x="4" y="8.5" width="12" height="8.5" rx="1.6"/><path d="M7 8.5V6a3 3 0 016 0v2.5"/>', 17),
  net:igtSvg('<circle cx="10" cy="4" r="1.8"/><circle cx="4" cy="15.5" r="1.8"/><circle cx="16" cy="15.5" r="1.8"/><path d="M9 5.6L5 14M11 5.6l4 8.4M5.8 15.5h8.4"/>', 17),
  id:igtSvg('<path d="M10 3a6.5 6.5 0 00-6.5 6.5c0 2 .6 3.8 1.6 5.3M10 6a3.5 3.5 0 00-3.5 3.5c0 2.6.8 4.9 2.3 6.8M10 9v.5c0 3 1 5.6 2.8 7.5M13.5 9.5A3.5 3.5 0 0010 6M16.5 9.5c0 1.6-.2 3.1-.6 4.5"/>', 17),
  gauge:igtSvg('<path d="M3.5 14.5a7 7 0 1113 0"/><path d="M10 14.5l3.5-5"/><circle cx="10" cy="14.5" r="1.2"/>', 17),
  teams:igtSvg('<rect x="2.5" y="5.5" width="9" height="9" rx="1.8"/><path d="M5 8.5h4M7 8.5v4"/><circle cx="14.8" cy="5.6" r="1.8"/><path d="M13 9h3.2a1.3 1.3 0 011.3 1.3v2.4a2.6 2.6 0 01-4.5 1.8"/>', 17)
};
function igtStage(a){ var s = STAGES.filter(function(x){ return x.k===a.stage; })[0]; return s ? s.l : a.stage; }
function igtFlow(a){ var C = a.contract||{}, ups = (a.dependsOn||[]).map(agent).filter(Boolean), downs = AG.filter(function(b){ return (b.dependsOn||[]).indexOf(a.id)>=0; });
  var pre = ['investigates','alternatives','coordinates'].indexOf(a.stage)>=0;
  return {ins:C.inputs||[], outs:C.outputs||[], ups:ups, downs:downs, human:(!downs.length && pre) ? ((SC.hitl||{}).title || 'The human decision') : ''}; }
function igtSources(a){ var ids = {}; (a.findings||[]).forEach(function(f){ (f.sources||[]).forEach(function(s){ ids[s] = 1; }); }); return (D.sources||[]).filter(function(s){ return ids[s.id]; }); }
function igtBoxes(a){ var T = ((D.architecture||{}).toolboxes)||[]; return (a.toolboxes||[]).map(function(id){ var t = T.filter(function(x){ return x.id===id; })[0]||{}; return {id:id, name:t.name||id, scope:t.scope||''}; }); }

/* ---------- Inside each agent: one card per agent, any team size ---------- */
function igtCard(a){ var F = igtFlow(a), p = patOf(a), src = igtSources(a);
  return '<button type="button" class="igt-c rt-'+esc(a.runtime)+'" data-igt-open="'+esc(a.id)+'" aria-label="Inside '+esc(a.name)+'">'+
    '<div class="igt-ch"><span class="igt-av" style="background:'+RTC[a.runtime]+'">'+esc(initials(a.name))+'</span><div><b>'+esc(a.name)+'</b><span>'+esc(igtStage(a))+' · '+esc(PATN[p]||p)+'</span></div></div>'+
    '<p class="igt-role">'+esc(a.role||'')+'</p>'+
    '<div class="igt-chips">'+rtChip(a.runtime)+'<span class="igt-md">'+IGT_I.model+esc(mdName(a.model))+'</span>'+(a.runtime==='hosted' ? '<span class="igt-fw">'+IGT_I.fw+esc(fwName(a))+'</span>' : '')+'</div>'+
    '<div class="igt-io"><div><em>'+IGT_I.inb+'Receives</em><span>'+esc(F.ins[0] || (F.ups.length ? F.ups.map(function(u){ return u.name; }).join(', ') : 'The '+RN()))+'</span></div>'+
    '<div><em>'+IGT_I.outb+'Returns</em><span>'+esc(F.outs[0] || ((a.workProduct||{}).title) || '')+'</span></div></div>'+
    '<div class="igt-ft"><span class="igt-iq">'+(a.iq||[]).map(function(k){ return '<i style="background:'+IQC[k]+'"></i>'+esc(IQN[k]); }).join('')+'</span><span class="igt-n">'+(a.tools||[]).length+' tools · '+src.length+' source'+(src.length===1?'':'s')+'</span></div>'+
    '<span class="igt-more">Inside the agent \u2192</span></button>'; }
function igtSectionHTML(){ if (!AG.length) return '';
  return '<section class="igt" data-tour="inside-agents"><div class="igt-h"><div><h3>Inside each agent</h3><p>What each agent receives and returns, the model and framework it runs on, and the IQs, tools and knowledge it uses. Select an agent for the full picture.</p></div>'+
    '<div class="igt-key">'+['prompt','hosted','copilot-studio'].map(function(r){ return '<span><i style="background:'+RTC[r]+'"></i>'+esc(rtShort(r))+'</span>'; }).join('')+'</div></div>'+
    '<div class="igt-g">'+AG.map(igtCard).join('')+'</div></section>'; }

/* sample input and output shapes, written from this scenario's own record, work products and findings */
function igtSample(a){ var F = igtFlow(a), r = rec(SC.recordId) || {}, p = r.profile||{}, inp, W = a.workProduct||{};
  if (F.ups.length) inp = F.ups.map(function(u){ var w = u.workProduct||{}; var o = {from:u.name, workProduct:w.title || ((u.contract||{}).outputs||[])[0] || ''}; if ((w.lines||[]).length) o.items = w.lines.slice(0, 3); return o; });
  else { inp = {recordId:SC.recordId, title:p.title||''}; if ((p.facts||[]).length){ inp.facts = {}; p.facts.slice(0, 5).forEach(function(f){ inp.facts[f.label] = f.value; }); } }
  var out = {agent:a.name, status:'complete'};
  if (W.title) out.workProduct = W.title; if ((W.lines||[]).length) out.items = W.lines.slice(0, 4);
  out.evidence = (a.findings||[]).slice(0, 2).map(function(f){ return {iq:IQN[f.iq]||f.iq, finding:f.text, sources:f.sources||[]}; });
  if (a.handoff) out.handoff = a.handoff;
  return {input:inp, output:out}; }
function igtJSON(o){ return esc(JSON.stringify(o, null, 2)).replace(/^(\s*)(&quot;[^&\n]+?&quot;):/gm, '$1<span class="jk">$2</span>:'); }
function igtList(arr, cls){ return (arr||[]).length ? '<ul'+(cls?' class="'+cls+'"':'')+'>'+arr.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul>' : ''; }
function igtOpen(id){ var a = agent(id); if (!a) return; igtClose(); IGT.sel = id;
  var F = igtFlow(a), Sm = igtSample(a), tbs = igtBoxes(a), src = igtSources(a), C = a.contract||{}, p = patOf(a), si = patSeg(a), O = SC.orchestration||{}, kb = (D.foundryIQ||{}).kb||{};
  var coord = a.id===O.coordinator && (p==='manager' || p==='magentic'), usesKb = (a.iq||[]).indexOf('foundry')>=0 && kb.name;
  var fwWhy = a.frameworkWhy || (a.runtime==='prompt' ? 'Nothing to host: instructions, model and toolbox tools are configured in Foundry.' : (a.runtime==='copilot-studio' ? 'Makers extend the Foundry agents in Copilot Studio; the logic, tools and evaluations stay in Foundry.' : ''));
  var learn = igpLearn(a.runtime==='hosted' ? 'Hosted agents in Foundry Agent Service' : (a.runtime==='prompt' ? 'Prompt agents' : 'Add a Foundry agent as a connected agent'), a.runtime==='hosted' ? 'Hosted agents' : (a.runtime==='prompt' ? 'Prompt agents' : 'Copilot Studio with Foundry'))+
    (a.runtime==='hosted' && /agent framework/i.test(fwName(a)) ? igpLearn('Host Microsoft Agent Framework agents in Foundry', 'Agent Framework') : '')+igpLearn('Foundry Toolbox', 'Toolbox')+((a.iq||[]).indexOf('foundry')>=0 ? igpLearn('What is Foundry IQ', 'Foundry IQ') : '');
  var h = '<div class="igt-m" role="dialog" aria-modal="true" aria-label="Inside '+esc(a.name)+'"><div class="igt-mb"><button type="button" class="igt-x" data-igt-close aria-label="Close">'+IGT_I.x+'</button>'+
    '<div class="igt-mh rt-'+esc(a.runtime)+'"><span class="igt-av lg" style="background:'+RTC[a.runtime]+'">'+esc(initials(a.name))+'</span><div><span class="igt-eyebrow">Inside the agent</span><h3>'+esc(a.name)+'</h3><p>'+esc(a.role||'')+'</p>'+
    '<div class="igt-chips">'+rtChip(a.runtime)+'<span class="igt-md">'+IGT_I.model+esc(mdName(a.model))+' model</span><span class="igt-fw">'+IGT_I.fw+esc(fwName(a))+'</span><span class="igt-st">'+esc(igtStage(a))+'</span><span class="igt-pt">'+esc(PATN[p]||p)+(si>=0 && patSegs().length>1 ? ' · part '+(si+1)+' of '+patSegs().length : '')+'</span>'+(coord ? '<span class="igt-mg">'+(p==='magentic'?'Magentic manager':'Coordinator')+'</span>' : '')+'</div></div></div>'+
    '<div class="igt-fl"><div class="igt-fc in"><em>'+IGT_I.inb+'Receives</em>'+igtList(F.ins)+'<div class="igt-from">'+(F.ups.length ? 'From '+F.ups.map(function(u){ return '<b>'+esc(u.name)+'</b>'; }).join(', ') : 'Starts from the '+esc(RN())+' <b>'+esc(SC.recordId)+'</b>')+'</div></div>'+
    '<div class="igt-fa" aria-hidden="true"></div><div class="igt-fc core"><span class="igt-av" style="background:'+RTC[a.runtime]+'">'+esc(initials(a.name))+'</span><b>'+esc(mdName(a.model))+'</b><span>'+esc(fwName(a))+'</span><div class="igt-iqs">'+(a.iq||[]).map(iqChip).join('')+'</div></div><div class="igt-fa" aria-hidden="true"></div>'+
    '<div class="igt-fc out"><em>'+IGT_I.outb+'Returns</em>'+igtList(F.outs)+'<div class="igt-from">'+(F.downs.length ? 'To '+F.downs.map(function(u){ return '<b>'+esc(u.name)+'</b>'; }).join(', ') : (F.human ? 'To <b>'+esc(F.human)+'</b>' : 'Recorded with its receipt'))+'</div></div></div>'+
    '<div class="igt-sm"><div><em>Sample input · the shape it receives</em><pre>'+igtJSON(Sm.input)+'</pre></div><div><em>Sample output · the shape it returns</em><pre>'+igtJSON(Sm.output)+'</pre></div></div>'+
    '<div class="igt-tk"><div><h4>'+IGT_I.tool+'Tools, through '+(tbs.length===1 ? 'one toolbox' : tbs.length+' toolboxes')+'</h4><div class="igt-tbs">'+tbs.map(function(t){ return '<div class="igt-tbx"><b>'+esc(t.name)+'</b>'+(t.scope?'<span>'+esc(t.scope)+'</span>':'')+'</div>'; }).join('')+'</div>'+
    '<ul class="igt-tl">'+(a.tools||[]).map(function(x){ var ap = /\(approval\)|approval/i.test(x); return '<li class="'+(ap?'ap':'')+'"><span>'+esc(String(x).replace(/\s*\(approval\)\s*$/i, ''))+'</span>'+(ap?'<i>Needs approval</i>':'')+'</li>'; }).join('')+'</ul></div>'+
    '<div><h4>'+IGT_I.know+'Knowledge and data</h4>'+(usesKb ? '<div class="igt-kb"><b>'+esc(kb.name)+'</b><span>Foundry IQ knowledge base'+((kb.sharedBy||[]).length>1 ? ' · shared by '+kb.sharedBy.length+' agents' : '')+'</span></div>' : '')+
    '<ul class="igt-src">'+src.map(function(s){ return '<li><i style="background:'+(IQC[s.iq]||'#8a8886')+'"></i><div><b>'+esc(s.title||s.id)+'</b><span>'+esc(IQN[s.iq]||s.iq||'')+(s.detail?' · '+esc(s.detail):'')+'</span></div></li>'; }).join('')+'</ul></div></div>'+
    '<div class="igt-why"><div><em>'+IGT_I.model+'Why this model</em><p>'+esc(a.modelWhy||'')+'</p></div><div><em>'+IGT_I.box+'Why this runtime</em><p>'+esc(a.runtimeWhy||'')+'</p></div><div><em>'+IGT_I.fw+'Why this framework</em><p>'+esc(fwWhy)+'</p></div></div>'+
    '<div class="igt-gt"><div><h4>'+IGT_I.shield+'When something goes wrong</h4>'+igtList(C.failure)+((SC.guardrail||{}).afterAgent===a.id ? '<div class="igt-gr"><b>'+esc(SC.guardrail.title||'Safety check')+'</b> '+esc(SC.guardrail.text||'')+'</div>' : '')+'</div>'+
    '<div><h4>'+IGT_I.test+'How it is tested</h4>'+igtList(C.tests)+'</div></div>'+
    '<div class="igt-mf"><span class="igt-lx">'+learn+'</span><button type="button" class="btn sm primary" data-igt-build>'+IGT_I.rocket+' Build and deploy these agents</button></div></div></div>';
  document.body.insertAdjacentHTML('beforeend', h); var x = document.querySelector('.igt-m .igt-x'); if (x) x.focus(); }
function igtClose(){ $$('.igt-m').forEach(function(m){ m.parentNode.removeChild(m); }); IGT.sel = null; }
function igtGoBuild(){ igtClose(); openArch('harness'); setTimeout(function(){ var d = document.querySelector('#archb .igt-loop'); if (d){ d.open = true; var b = $('#archb'); if (b) b.scrollTop = d.offsetTop - 12; } }, 80); }

/* ---------- Agent details: where it runs decides what you build yourself ---------- */
function igtHi(Hs, j){ var k = 0, gs = Hs.groups||[]; for (var i=0;i<gs.length;i++){ var n = gs[i].n||1; if (j>=k && j<k+n) return !!gs[i].hi; k += n; } return false; }
function igtHostingHTML(){ var Hs = IG && IG.hosting; if (!Hs || !(Hs.cols||[]).length || !(Hs.rows||[]).length) return '';
  var cols = Hs.cols, rows = Hs.rows, n = rows.length, L = Hs.legend||{}, MK = {yes:'<i class="hm yes" aria-label="'+esc(L.yes||'Built in')+'"></i>', wire:'<i class="hm wire" aria-label="'+esc(L.wire||'You wire it up')+'"></i>', no:'<i class="hm no" aria-label="'+esc(L.no||'Not there')+'"></i>'};
  var foot = cols.map(function(c, j){ var y = 0, w = 0; rows.forEach(function(r){ var s = ((r.c||[])[j]||[])[0]; if (s==='yes') y++; else if (s==='wire') w++; }); return y===n ? 'All '+n+' built in' : (y ? y+' of '+n+' built in' : (w<=1 ? 'Nothing built in' : '0 built in · '+w+' to wire up')); });
  var h = '<section class="igt-host" data-tour="hosting"><div class="igt-hh"><span class="igt-eyebrow">'+esc(Hs.eyebrow||'Host · build your way · where it runs, side by side')+'</span><h3>'+esc(Hs.title||'Where it runs decides what you build yourself')+'</h3>'+(Hs.lead?'<p>'+esc(Hs.lead)+'</p>':'')+'</div>';
  h += '<div class="igt-hw"><table class="igt-ht"><thead><tr><th class="hc0" rowspan="2"><span class="igt-eyebrow">How to read it</span>'+['yes','wire','no'].map(function(k){ return '<span class="hlg">'+MK[k]+esc(L[k]||k)+'</span>'; }).join('')+'</th>'+
    (Hs.groups||[]).map(function(g){ return '<th colspan="'+(g.n||1)+'" class="hg'+(g.hi?' hi':'')+'">'+esc(g.t)+'</th>'; }).join('')+'</tr><tr>'+
    cols.map(function(c, j){ return '<th class="hcol'+(igtHi(Hs, j)?' hi':'')+'"><span class="hic">'+(IGT_I[c.ic]||'')+'</span><b>'+esc(c.t)+'</b><span>'+esc(c.s||'')+'</span>'+(c.check?'<em class="hchk">'+esc(Hs.checkLabel||'Check availability')+'</em>':'')+'</th>'; }).join('')+'</tr></thead><tbody>';
  rows.forEach(function(r){ h += '<tr><th class="hrw"><span class="hri">'+(IGT_I[r.ic]||'')+'</span><span>'+esc(r.t)+'</span></th>'+cols.map(function(c, j){ var cell = (r.c||[])[j]||['no','']; return '<td class="s-'+esc(cell[0])+(igtHi(Hs, j)?' hi':'')+'">'+(MK[cell[0]]||'')+'<span>'+esc(cell[1]||'')+'</span></td>'; }).join('')+'</tr>'; });
  h += '</tbody><tfoot><tr><th class="hc0"></th>'+foot.map(function(f, j){ return '<td class="'+(igtHi(Hs, j)?'hi':'')+'">'+esc(f)+'</td>'; }).join('')+'</tr></tfoot></table></div>';
  return h + '<div class="igt-hn"><span>'+esc(Hs.note||'')+'</span><span class="igt-lx">'+(Hs.learn||[]).map(function(t){ return Array.isArray(t) ? igpLearn(t[0], t[1]) : igpLearn(t); }).join('')+'</span></div></section>'; }

/* ---------- Agent details: build and deploy this team with the Foundry Agentic Loop plugin ---------- */
function igtLoopHTML(){ var L = IG && IG.agenticLoop; if (!L) return ''; var P = L.prompts||{}, K = L.links||{};
  var modes = (L.modes||[]).map(function(m){ var pr = P[m.k]||'', lines = pr ? pr.split('\n').length : 0;
    return '<div class="igt-mode m-'+esc(m.k)+'"><div class="igt-mt"><b>'+esc(m.t)+'</b><span>Starts with '+esc(m.start||'')+'</span></div><p>'+esc(m.result||'')+'</p>'+
      (pr ? '<details class="igt-pr"><summary><span class="igt-pi">'+IGT_I.copy+'</span><span><b>The '+esc(String(m.t).toLowerCase())+' prompt for these '+AG.length+' agents</b><i>'+lines+' lines · written from this scenario\u2019s agents</i></span></summary>'+
        '<div class="igt-prb"><div class="igt-pra"><button type="button" class="btn sm primary" data-igt-copy="'+esc(m.k)+'">'+IGT_I.copy+' Copy prompt</button><span>'+esc(L.pasteHint||'Open the agentic loop in GitHub Copilot, then paste it.')+'</span></div><pre>'+esc(pr)+'</pre></div></details>' : '')+'</div>'; }).join('');
  var steps = (L.steps||[]).map(function(s, i){ return '<li><span class="igt-sn">'+(i+1)+'</span><div><b>'+esc(s.t)+'</b><p>'+esc(s.d||'')+'</p>'+(s.code?'<code>'+esc(s.code)+'</code>':'')+'</div></li>'; }).join('');
  var links = [[K.plugin, 'Foundry Agentic Loop plugin', 'GitHub'], [K.devPack, 'The Foundry Dev Pack', 'Developer tools'], [K.skill, 'Use the Microsoft Foundry skill', 'Docs'], [K.workshop, 'The Agentic Loop workshop', 'Workshop']].filter(function(x){ return x[0]; });
  return '<details class="igt-loop" data-tour="agentic-loop"><summary><span class="igt-li">'+IGT_I.rocket+'</span><span class="igt-ls"><b>'+esc(L.title||'Get started: build and deploy these agents in your Azure subscription')+'</b><span>'+esc(L.sub||'')+'</span></span><i>Show the steps and prompts</i></summary>'+
    '<div class="igt-lb">'+(L.lead?'<p class="igt-ll">'+esc(L.lead)+'</p>':'')+'<ol class="igt-steps">'+steps+'</ol><div class="igt-modes">'+modes+'</div>'+
    '<div class="igt-lr"><div class="igt-cost">'+(L.requirements?'<div><b>You need</b><span>'+esc(L.requirements)+'</span></div>':'')+(L.costs?'<div><b>Costs</b><span>'+esc(L.costs)+'</span></div>':'')+'</div>'+
    '<div class="igt-links">'+links.map(function(x){ return '<a href="'+esc(x[0])+'" target="_blank" rel="noopener noreferrer"><em>'+esc(x[2])+'</em><span>'+esc(x[1])+'</span>'+IGT_I.ext+'</a>'; }).join('')+'</div></div></div></details>'; }
function igtCopyPrompt(btn){ var L = IG && IG.agenticLoop, t = (((L||{}).prompts)||{})[btn.getAttribute('data-igt-copy')]; if (!t) return;
  if (typeof igCopy7==='function') igCopy7(t, '', btn, 'Copied'); else if (navigator.clipboard) navigator.clipboard.writeText(t); }

function igtBind(){ if (IGT.bound) return; IGT.bound = true;
  document.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('[data-igt-open],[data-igt-close],[data-igt-build],[data-igt-copy],.igt-m') : null; if (!t) return;
    if (t.hasAttribute('data-igt-open')){ e.preventDefault(); igtOpen(t.getAttribute('data-igt-open')); }
    else if (t.hasAttribute('data-igt-close')){ e.preventDefault(); igtClose(); }
    else if (t.hasAttribute('data-igt-build')){ e.preventDefault(); igtGoBuild(); }
    else if (t.hasAttribute('data-igt-copy')){ e.preventDefault(); igtCopyPrompt(t); }
    else if (t.classList.contains('igt-m') && e.target===t) igtClose(); });
  document.addEventListener('keydown', function(e){ if (e.key==='Escape' && document.querySelector('.igt-m')){ e.stopPropagation(); e.preventDefault(); igtClose(); } }, true); }
function igTeamBoot(){
  if (typeof renderWorkflow==='function'){ var _rw = renderWorkflow; renderWorkflow = function(){ _rw(); if (S.wfMode==='before') return; var w = $('#archb .wfw'); if (w && !w.querySelector('.igt')) w.insertAdjacentHTML('beforeend', igtSectionHTML()); }; }
  if (typeof renderHarness==='function'){ var _rh = renderHarness; renderHarness = function(){ _rh(); var w = $('#archb .hw'); if (!w) return;
    if (!w.querySelector('.igt-host')) w.insertAdjacentHTML('beforeend', igtHostingHTML()); if (!w.querySelector('.igt-loop')) w.insertAdjacentHTML('beforeend', igtLoopHTML()); }; }
  igtBind();
  if (window.__demo) window.__demo.team = {plan:patPlan, open:igtOpen, close:igtClose, pattern:function(){ return (SC.orchestration||{}).pattern; }};
}

/* ===== How it works, easier to consume. Inlined inside the engine scope after iq-team.js by build_demo.py.
   Full window; the Fabric IQ landscape sized to the window; Foundry IQ "How it answers" animated from the question to the
   cited answer; topics and entities in the knowledge graph; one collapsed "Where to run these agents"; an editable agent
   blueprint; Learn topics, collapsed on every load, and one export across every tab (Learn, references and the blueprint;
   it starts empty on every load and holds only what the reader adds); a guided walk through continuous improvement;
   Microsoft Agent 365 in detail. Every view is derived from the scenario data and the shared defaults, so every run of
   the skill shows the same capabilities. ===== */
var HW = {full:false, fit:true, cartOpen:false, fqTok:0, fqSeen:false, kgMode:'both', kgSel:null, ci:'overview', bpView:'edit', todayOpen:false, lxOpen:{}, lib:null, libBy:{}, cart:null, bp:null};
var HW_RM = typeof IGP_RM!=='undefined' ? IGP_RM : false;
var HW_TOP = (typeof IQX_TOPICS!=='undefined' && IQX_TOPICS) || {};
var HW_TOPICS = HW_TOP.topics || [], HW_PIN = HW_TOP.pin || {};
var HW_I = {
  full: igSvg('<path d="M3.5 8V3.5H8M12 3.5h4.5V8M16.5 12v4.5H12M8 16.5H3.5V12"/>', 14),
  exit: igSvg('<path d="M8 3.5V8H3.5M16.5 8H12V3.5M12 16.5V12h4.5M3.5 12H8v4.5"/>', 14),
  cart: igSvg('<path d="M3 4h2l1.6 8.2a1.5 1.5 0 001.5 1.2h6.2a1.5 1.5 0 001.5-1.1L17 7H6"/><circle cx="8.5" cy="16.5" r="1.1"/><circle cx="14" cy="16.5" r="1.1"/>', 15),
  mail: igSvg('<rect x="3" y="5" width="14" height="10.5" rx="1.8"/><path d="M3.5 6l6.5 5 6.5-5"/>', 14),
  dl: igSvg('<path d="M10 3.5v9M6.5 9l3.5 3.5L13.5 9"/><path d="M4 15.5h12"/>', 14),
  copy: (typeof I7!=='undefined' ? I7.copy : ''),
  ext: (typeof I7!=='undefined' ? I7.ext : ''),
  edit: (typeof I7!=='undefined' ? I7.pen : ''),
  play: igSvg('<path d="M6.5 4.5v11l9-5.5z"/>', 13),
  fit: igSvg('<path d="M3.5 7V3.5H7M13 3.5h3.5V7M16.5 13v3.5H13M7 16.5H3.5V13"/><rect x="7" y="7" width="6" height="6" rx="1"/>', 13),
  chev: igSvg('<path d="M7 5l5 5-5 5"/>', 12),
  check: (typeof IGP_I!=='undefined' ? IGP_I.check : ''),
  shield: igSvg('<path d="M10 2.5l6 2.4v4.6c0 3.7-2.6 6.3-6 7.9-3.4-1.6-6-4.2-6-7.9V4.9z"/><path d="M7.2 10l2 2 3.8-4"/>', 16),
  reg: igSvg('<rect x="3" y="3.5" width="14" height="13" rx="2"/><path d="M6.5 7.5h7M6.5 10.5h7M6.5 13.5h4"/>', 16),
  map: igSvg('<circle cx="5.5" cy="6" r="2"/><circle cx="14.5" cy="5.5" r="2"/><circle cx="10" cy="14.5" r="2"/><path d="M7.3 7l1.6 5.6M12.7 6.9L11 12.6M7.5 6h5"/>', 16),
  gov: igSvg('<path d="M4 16.5h12M5.5 14V8.5M10 14V8.5M14.5 14V8.5M3.5 7L10 3.5 16.5 7z"/>', 16),
  coin: igSvg('<circle cx="10" cy="10" r="6.5"/><path d="M12 7.6c-.5-.6-1.2-.9-2-.9-1.2 0-2 .6-2 1.5 0 2.1 4.2 1.2 4.2 3.4 0 .9-.9 1.6-2.2 1.6-.9 0-1.7-.3-2.3-.9M10 5.4v1.3M10 13.2v1.4"/>', 16),
  user: igSvg('<circle cx="10" cy="7" r="3"/><path d="M4.5 16.5c.6-3 2.8-4.6 5.5-4.6s4.9 1.6 5.5 4.6"/>', 14),
  bolt: igSvg('<path d="M11 2.5L4.5 11H10l-1 6.5L15.5 9H10z"/>', 14)
};
function hwKey(p){ return 'iqx-'+p+':'+(D.meta.customer||'')+':'+(D.meta.useCase||''); }
function hwLoad(p, def){ try { var v = JSON.parse(localStorage.getItem(hwKey(p))||'null'); return v || def; } catch(e){ return def; } }
function hwSave(p, v){ try { localStorage.setItem(hwKey(p), JSON.stringify(v)); } catch(e){} }
function hwArchOn(){ var a = $('#arch'); return !!(a && a.classList.contains('on')); }
function hwTeam(){ if (IG && IG.a365 && IG.a365.owner) return IG.a365.owner; var r = String(((D.meta.persona||{}).role)||''), t = r.indexOf(',')>=0 ? r.split(',').slice(1).join(',').trim() : '';
  return t || (D.meta.customerShort||D.meta.customer||'The business'); }
function hwPatName(){ var O = SC.orchestration||{}; return (typeof PATN!=='undefined' && PATN[O.pattern]) || O.pattern || 'Sequential'; }
function hwStage(a){ return ((STAGES.filter(function(s){ return s.k===a.stage; })[0])||{}).l || ''; }
function hwToast(m){ if (typeof igpToast==='function') igpToast(m); }

/* ================= 1. Full window: How it works fills the browser window (never the browser's full screen) ================= */
function hwHead(){ var mh = $('#arch .mh'); if (!mh || $('#hwfs')) return; var x = mh.querySelector('.x');
  var h = '<button type="button" class="hw-hb" id="hwcart" title="Export the Microsoft Learn links, the references and the agent blueprint (E)">'+HW_I.cart+'<span>Export</span><b id="hwcn">0</b></button>'+
    '<button type="button" class="hw-hb" id="hwfs" aria-pressed="false" title="Use the whole browser window for How it works (F)">'+HW_I.full+'<span>Full window</span></button>';
  if (x) x.insertAdjacentHTML('beforebegin', h); else mh.insertAdjacentHTML('beforeend', h);
  $('#hwfs').onclick = function(){ hwFull(!HW.full); }; $('#hwcart').onclick = function(){ hwCartOpen(); }; hwCartBadge(); }
function hwFull(on){ HW.full = !!on; var a = $('#arch'); if (!a) return; a.classList.toggle('hw-full', HW.full); document.body.classList.toggle('hw-fs', HW.full);
  var b = $('#hwfs'); if (b){ b.setAttribute('aria-pressed', String(HW.full)); b.innerHTML = (HW.full ? HW_I.exit : HW_I.full)+'<span>'+(HW.full ? 'Exit full window' : 'Full window')+'</span>'; b.title = HW.full ? 'Back to the popup (F or Esc)' : 'Use the whole browser window for How it works (F)'; }
  hwReflow(); }
function hwReflow(){ [60, 380, 900].forEach(function(ms){ setTimeout(function(){ try { window.dispatchEvent(new Event('resize')); } catch(e){} if (S.archTab==='fabric') hwLandFit(); }, ms); }); }

/* ================= 2. Fabric IQ: the landscape sized to the window ================= */
var HW_FL = 0.74;
function hwLandPrep(){ var r = $('#lsr'); if (!r || r._hw) return; r._hw = 1; var m = r.querySelector('.es-main'), st = $('#lsst'); if (!m || !st) return;
  var vt = st.querySelector(':scope > .vt'), ag = st.querySelector(':scope > .ls-ag'), LS = typeof igLand==='function' ? (igLand()||{}) : {}, A0 = LS.agents0||{}, A1 = LS.agents1||{};
  if (vt || ag){ var t = document.createElement('div'); t.className = 'hw-today'+(HW.todayOpen ? ' open' : '')+(vt && ag ? ' two' : '');
    t.innerHTML = (vt ? '<div class="hw-tdv"></div>' : '')+(ag ? '<div class="hw-tda"><div class="hw-tdl"><span class="hw-tdk">'+IGI.spark+'</span><span class="hw-tds"><b class="t0">'+esc(A0.title||'How agents reach this data today')+'</b><b class="t1">'+esc(A1.title||'Agents use one governed estate')+'</b>'+
      '<em class="t0">'+esc(A0.text||'')+'</em><em class="t1">'+esc(A1.text||'')+'</em></span><button type="button" class="hw-tdb" data-hwa="today" aria-expanded="'+(HW.todayOpen?'true':'false')+'">'+HW_I.chev+'<span>'+(HW.todayOpen ? 'Hide the details' : 'How agents reach the data')+'</span></button></div><div class="hw-tdx"></div></div>' : '');
    m.parentNode.insertBefore(t, m); if (vt) t.querySelector('.hw-tdv').appendChild(vt); if (ag) t.querySelector('.hw-tdx').appendChild(ag); }
  var tt = r.querySelector('.ls-tt'); if (tt){ tt.classList.add('hw-clamp'); if (!tt.querySelector('.hw-fitb')) tt.insertAdjacentHTML('beforeend', '<button type="button" class="hw-fitb" data-hwa="fit" aria-pressed="'+HW.fit+'" title="Fit the whole landscape in the window, or show it at full size">'+HW_I.fit+'<span>'+(HW.fit ? 'Actual size' : 'Fit to window')+'</span></button>'); }
  var w = document.createElement('div'), inner = document.createElement('div'); w.className = 'hw-fitw'; inner.className = 'hw-fiti'; w.appendChild(inner);
  var kids = Array.prototype.slice.call(r.children).filter(function(c){ return !c.classList.contains('concept'); }); r.insertBefore(w, kids[0] || null); kids.forEach(function(c){ inner.appendChild(c); }); }
function hwLandFit(){ var r = $('#lsr'), ab = $('#archb'); if (!r || !ab || !r.offsetWidth) return; hwLandPrep(); var w = r.querySelector('.hw-fitw'), m = w && w.querySelector('.hw-fiti'); if (!m) return;
  r.classList.add('hw-fitting'); r.classList.toggle('hw-fit', HW.fit);
  var fb = r.querySelector('.hw-fitb'); if (fb){ fb.setAttribute('aria-pressed', String(HW.fit)); fb.querySelector('span').textContent = HW.fit ? 'Actual size' : 'Fit to window'; }
  var done = function(s){ HW.landScale = s; r.style.setProperty('--hws', String(s)); if (typeof igLandDraw==='function'){ r.classList.add('noanim'); igLandDraw(); } requestAnimationFrame(function(){ requestAnimationFrame(function(){ r.classList.remove('noanim', 'hw-fitting'); }); }); };
  var aw = w.clientWidth; m.style.width = aw+'px';
  if (!HW.fit){ m.style.transform = ''; m.style.width = ''; w.style.height = ''; return done(1); }
  var top = w.getBoundingClientRect().top - ab.getBoundingClientRect().top + ab.scrollTop, ah = Math.max(ab.clientHeight*0.72, ab.clientHeight - top - 12);
  var W = aw, H = m.offsetHeight; if (H <= ah || aw < 420){ m.style.transform = ''; m.style.width = ''; w.style.height = ''; return done(1); }
  // never below HW_FL: past that point the labels stop being readable, so the area scrolls a little instead
  for (var k=0; k<6; k++){ var W2 = Math.min(aw/HW_FL, aw*H/ah); if (Math.abs(W2-W) < 6){ W = W2; break; } W = W2; m.style.width = W+'px'; H = m.offsetHeight; }
  var s = Math.max(HW_FL, Math.min(1, aw/W, ah/H)); m.style.width = (aw/s)+'px'; H = m.offsetHeight; if (H*s > ah){ s = Math.max(HW_FL, ah/H); m.style.width = (aw/s)+'px'; H = m.offsetHeight; }
  m.style.transformOrigin = '0 0'; m.style.transform = 'scale('+s.toFixed(4)+')'; w.style.height = Math.ceil(H*s)+'px'; done(s); }function hwLandBoot(){ if (typeof igLandInit!=='function') return;
  var _li = igLandInit; igLandInit = function(){ hwLandPrep(); _li.apply(this, arguments); hwLandFit(); setTimeout(hwLandFit, 380); };
  if (typeof igLandSet==='function'){ var _ls = igLandSet; igLandSet = function(st, anim){ _ls(st, anim); clearTimeout(HW.lsT); HW.lsT = setTimeout(hwLandFit, anim ? (st==='one' ? 3300 : 2300) : 40); }; }
  if (typeof igEstateLight==='function'){ var _el = igEstateLight; igEstateLight = function(){ _el.apply(this, arguments); var t = $('#lsr .hw-today'); if (t && S.archStep>=0){ var lit = !!t.querySelector('.ls-ag.lit'); if (lit !== t.classList.contains('open')) hwToday(lit, true); } }; }
  window.addEventListener('resize', function(){ clearTimeout(HW.lfR); HW.lfR = setTimeout(function(){ if (hwArchOn() && S.archTab==='fabric') hwLandFit(); }, 160); }); }
function hwToday(on, auto){ var t = $('#lsr .hw-today'); if (!t) return; if (!auto) HW.todayOpen = !!on; t.classList.toggle('open', !!on); var b = t.querySelector('.hw-tdb'); if (b){ b.setAttribute('aria-expanded', String(!!on)); b.lastChild.textContent = on ? 'Hide the details' : 'How agents reach the data'; }
  clearTimeout(HW.tdT); HW.tdT = setTimeout(hwLandFit, 30); }
/* ================= 3. Foundry IQ: watch the question become a cited answer ================= */
function hwFqPrep(){ var fq = $('#fq'); if (!fq || S.fqView!=='answer' || !$('#fqg')) return; var q = fq.querySelector('.fq-q'); if (!q || q.querySelector('.hw-fqc')) return;
  var F = D.foundryIQ, a = fqAsk(), kb = (F.kb||{}).name || 'knowledge base';
  q.insertAdjacentHTML('beforeend', '<div class="hw-fqc"><div class="hw-fqs" id="hwfqs" aria-live="polite"><span class="hw-fqd"></span><span id="hwfqt">The agent calls <code>'+esc(kb)+'</code> with the retrieve action, as '+esc(xFirst(a.name||'the caller'))+'.</span></div><button type="button" class="btn sm primary" data-hwa="fqplay">'+HW_I.play+' Watch it answer</button></div>');
  if (!HW.fqSeen && !HW_RM && S.tour<0 && S.archStep<0){ HW.fqSeen = true; setTimeout(function(){ if (S.fqView==='answer' && $('#fqg')) hwFqPlay(); }, 450); } }
function hwFqStatus(t){ var e = $('#hwfqt'); if (e) e.innerHTML = t; }
function hwFqPlay(){ var fq = $('#fq'), g = $('#fqg'); if (!fq || !g) return; var tok = ++HW.fqTok, F = D.foundryIQ, a = fqAsk(), who = esc(xFirst(a.name||'the caller')), rows = $$('#fqg .fq-row'), n = rows.length;
  var sp = Math.max(0.5, Math.min(3, S.pace||1)), T = function(ms){ return ms/sp; }, at = function(ms, f){ setTimeout(function(){ if (tok===HW.fqTok && $('#fq') && S.fqView==='answer') f(); }, T(ms)); };
  if (S.archStep>=0){ S.archStep = -1; if (typeof fqLight==='function') fqLight(); if (typeof playCaption==='function') playCaption(); }
  fq.classList.remove('hw-fqdone'); fq.classList.add('hw-fqa'); $$('#fq .hw-vis, #fq .hw-busy, #fq .hw-ok, #fq .hw-hot').forEach(function(e){ e.classList.remove('hw-vis', 'hw-busy', 'hw-ok', 'hw-hot'); });
  var b = fq.querySelector('[data-hwa="fqplay"]'); if (b){ b.disabled = true; b.innerHTML = HW_I.play+' Playing'; }
  var q = fq.querySelector('.fq-q'), plan = g.querySelector('.fq-plan'), merge = g.querySelector('.fq-merge');
  q.classList.add('hw-hot'); hwFqStatus('<b>1 · The call.</b> The agent sends the question to <code>'+esc((F.kb||{}).name||'the knowledge base')+'</code> with the retrieve action, as '+who+'.');
  at(500, function(){ q.classList.remove('hw-hot'); hwFly(q, plan, tok); });
  at(1250, function(){ plan.classList.add('hw-hot'); hwFqStatus('<b>2 · Plan.</b> An LLM reads the question and splits it into '+n+' focused subqueries, one per knowledge source ('+esc(F.effort||'low')+' retrieval reasoning).'); });
  rows.forEach(function(r, i){ at(1700 + i*230, function(){ var s = r.querySelector('.fq-sub'); if (s) s.classList.add('hw-vis'); }); });
  var t3 = 1900 + n*230;
  at(t3, function(){ plan.classList.remove('hw-hot'); hwFqStatus('<b>3 · Search in parallel, as the caller.</b> Every subquery runs at once, each source enforcing '+who+'\u2019s own permissions.');
    $$('#fq .fql[data-fl="1"]').forEach(function(l){ l.classList.add('lit'); }); $$('#fq .fqdot[data-fl="1"]').forEach(function(d){ d.classList.add('on'); });
    rows.forEach(function(r){ var s = r.querySelector('.fq-src'); if (s) s.classList.add('hw-busy'); }); });
  var done = 0, waits = rows.map(function(r, i){ return 650 + ((i*397) % 900); }), last = Math.max.apply(null, [0].concat(waits));
  rows.forEach(function(r, i){ at(t3 + waits[i], function(){ var s = r.querySelector('.fq-src'); if (s){ s.classList.remove('hw-busy'); s.classList.add('hw-ok'); }
    ['.fq-ar', '.fq-res', '.fq-cn'].forEach(function(c){ var e = r.querySelector(c); if (e) e.classList.add('hw-vis'); }); done++;
    hwFqStatus('<b>3 · Search in parallel, as the caller.</b> '+done+' of '+n+' sources answered.'); }); });
  var t4 = t3 + last + 450;
  at(t4, function(){ $$('#fq .fql[data-fl="1"]').forEach(function(l){ l.classList.remove('lit'); }); $$('#fq .fqdot[data-fl="1"]').forEach(function(d){ d.classList.remove('on'); });
    $$('#fq .fql[data-fl="2"]').forEach(function(l){ l.classList.add('lit'); }); $$('#fq .fqdot[data-fl="2"]').forEach(function(d){ d.classList.add('on'); });
    merge.classList.add('hw-hot'); hwFqStatus('<b>4 · Merge and rerank.</b> The passages from every source are merged, reranked for this question and trimmed to what '+who+' may see.'); });
  at(t4 + 1100, function(){ $$('#fq .fql[data-fl="2"]').forEach(function(l){ l.classList.remove('lit'); }); $$('#fq .fqdot[data-fl="2"]').forEach(function(d){ d.classList.remove('on'); });
    var an = merge.querySelector('.fq-ans'); if (an) an.classList.add('hw-vis');
    $$('.fq-cites li', merge).forEach(function(li, i){ setTimeout(function(){ if (tok===HW.fqTok) li.classList.add('hw-vis'); }, T(120*i)); });
    var nc = $$('.fq-cites li', merge).length; hwFqStatus('<b>5 · Answer.</b> A cited answer comes back: '+nc+' citation'+(nc===1?'':'s')+', each one traced to its source.'); });
  at(t4 + 2300, function(){ merge.classList.remove('hw-hot'); var bar = fq.querySelector('.fq-bar'); if (bar) bar.classList.add('hw-hot');
    hwFqStatus('<b>Only what '+who+' may see.</b> Each source applied the permissions, sensitivity labels and row-level security it supports.'); });
  at(t4 + 3800, function(){ var bar = fq.querySelector('.fq-bar'); if (bar) bar.classList.remove('hw-hot'); hwFqEnd(); }); }
function hwFqEnd(){ var fq = $('#fq'); if (!fq) return; fq.classList.remove('hw-fqa'); fq.classList.add('hw-fqdone'); $$('#fq .hw-busy').forEach(function(e){ e.classList.remove('hw-busy'); });
  var b = fq.querySelector('[data-hwa="fqplay"]'); if (b){ b.disabled = false; b.innerHTML = HW_I.play+' Replay'; } HW.fqLast = Date.now(); }
function hwFqStop(){ HW.fqTok++; var fq = $('#fq'); if (fq && fq.classList.contains('hw-fqa')) hwFqEnd(); }
function hwFly(from, to, tok){ if (!from || !to || HW_RM) return; var a = from.getBoundingClientRect(), b = to.getBoundingClientRect(), t = document.createElement('div'); t.className = 'hw-tok'; t.innerHTML = HW_I.bolt+'<span>retrieve</span>';
  document.body.appendChild(t); var x0 = a.left + 60, y0 = a.bottom - 12, x1 = b.left + b.width/2 - 40, y1 = b.top + 40;
  t.style.left = x0+'px'; t.style.top = y0+'px';
  if (t.animate){ var an = t.animate([{transform:'translate(0,0) scale(.85)', opacity:0}, {transform:'translate(0,0) scale(1)', opacity:1, offset:.15}, {transform:'translate('+(x1-x0)+'px,'+(y1-y0)+'px) scale(1)', opacity:1, offset:.85}, {transform:'translate('+(x1-x0)+'px,'+(y1-y0)+'px) scale(.6)', opacity:0}], {duration:900/Math.max(0.5, S.pace||1), easing:'cubic-bezier(.4,0,.2,1)'}); an.onfinish = function(){ t.remove(); }; }
  else setTimeout(function(){ t.remove(); }, 600); }

/* ================= 4. Knowledge graph: topics and entities ================= */
function hwWords(s){ return String(s||'').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(function(w){ return w.length>=4 && ['with','from','that','this','what','when','where','does','your','their','into','across'].indexOf(w)<0; }).map(function(w){ return w.replace(/(ings|ing|ies|es|s)$/, ''); }); }
function hwKgTopics(K){ K = K || (IG && IG.kgraph); if (!K) return []; if (K._hwT) return K._hwT; var N = K.nodes||[], ids = N.map(function(n){ return n.id; }), out = [];
  var TM = (K.topicMap||[]).filter(function(t){ return t && (t.n || t.name); });
  if (TM.length) out = TM.map(function(t){ return {n:t.n||t.name, d:t.d||'', nodes:(t.nodes||[]).filter(function(id){ return ids.indexOf(id)>=0; })}; });
  else { var deg = {}; (K.edges||[]).forEach(function(e){ deg[e.from] = (deg[e.from]||0)+1; deg[e.to] = (deg[e.to]||0)+1; });
    var byDeg = ids.slice().sort(function(a, b){ return (deg[b]||0) - (deg[a]||0); }), txt = {};
    N.forEach(function(n){ txt[n.id] = hwWords(String(n.label).replace('|', ' ')+' '+(K.edges||[]).filter(function(e){ return e.from===n.id || e.to===n.id; }).map(function(e){ return e.label; }).join(' ')); });
    (K.topics||[]).forEach(function(t, i){ var tw = hwWords(t), hit = ids.filter(function(id){ return tw.some(function(w){ return txt[id].indexOf(w)>=0; }); });
      if (!hit.length) hit = [byDeg[i % Math.max(1, byDeg.length)], byDeg[(i+2) % Math.max(1, byDeg.length)]].filter(function(x, j, A){ return x && A.indexOf(x)===j; });
      out.push({n:String(t), d:'', nodes:hit.slice(0, 3)}); }); }
  out = out.filter(function(t){ return t.nodes.length; }).slice(0, 6); K._hwT = out; return out; }
function hwKgName(K, id){ var n = (K.nodes||[]).filter(function(x){ return x.id===id; })[0]; return n ? String(n.label).split('|')[0] : id; }
function hwKgBand(svg, K, TP){ if (!svg || svg.querySelector('.hw-kgtp') || !TP.length) return; var vb = String(svg.getAttribute('viewBox')||'').split(/[\s,]+/).map(Number); if (vb.length<4) return;
  var W = vb[2], H = vb[3], bh = 40, gap = 10, pos = {}; (K.nodes||[]).forEach(function(n){ pos[n.id] = {x:n.x/100*W, y:n.y/100*H}; });
  var pw = TP.map(function(t){ var s = t.n.length>28 ? t.n.slice(0, 27)+'\u2026' : t.n; return {s:s, w:Math.round(s.length*6.4 + 64)}; }), rows = [[]], rw = 0;
  pw.forEach(function(p, i){ if (rw && rw + gap + p.w > W - 8){ rows.push([]); rw = 0; } rows[rows.length-1].push(i); rw += (rw ? gap : 0) + p.w; });
  rows = rows.slice(0, 2); var top = 22 + rows.length*34, at = {};
  rows.forEach(function(R, ri){ var tw = R.reduce(function(s, i){ return s + pw[i].w; }, 0) + gap*(R.length-1), x0 = Math.max(4, (W - tw)/2), y = -top + 8 + ri*34; R.forEach(function(i){ at[i] = {x:x0, y:y, cx:x0 + pw[i].w/2}; x0 += pw[i].w + gap; }); });
  svg.setAttribute('data-vb0', vb.join(' ')); svg.setAttribute('data-vb1', '0 '+(-top)+' '+W+' '+(H+top));
  var lines = '<g class="hw-kgtl">'+TP.map(function(t, i){ var a = at[i]; if (!a) return ''; return t.nodes.map(function(id){ var p = pos[id]; if (!p) return ''; var y1 = a.y + 24, y2 = p.y - bh/2 - 3;
      return '<path class="hw-kgc" data-ti="'+i+'" d="M'+a.cx.toFixed(1)+' '+y1.toFixed(1)+' C'+a.cx.toFixed(1)+' '+(y1+34).toFixed(1)+' '+p.x.toFixed(1)+' '+(y2-34).toFixed(1)+' '+p.x.toFixed(1)+' '+y2.toFixed(1)+'"/>'; }).join(''); }).join('')+'</g>';
  var pills = '<g class="hw-kgtp">'+TP.map(function(t, i){ var a = at[i]; if (!a) return ''; return '<g class="hw-kgtn" data-ti="'+i+'" tabindex="0" role="button" aria-label="Topic '+esc(t.n)+': show the entities it covers"><title>'+esc(t.n)+' covers '+esc(t.nodes.map(function(id){ return hwKgName(K, id); }).join(', '))+'</title><rect x="'+a.x.toFixed(1)+'" y="'+a.y.toFixed(1)+'" width="'+pw[i].w+'" height="24" rx="12"/><text class="hw-kgtt" x="'+(a.x+11).toFixed(1)+'" y="'+(a.y+15.5).toFixed(1)+'">TOPIC</text><text class="hw-kgtx" x="'+(a.x+50).toFixed(1)+'" y="'+(a.y+16.2).toFixed(1)+'">'+esc(pw[i].s)+'</text></g>'; }).join('')+'</g>';
  var defs = svg.querySelector('defs'); if (defs) defs.insertAdjacentHTML('afterend', lines); else svg.insertAdjacentHTML('afterbegin', lines); svg.insertAdjacentHTML('beforeend', pills); }
function hwKgPrep(){ var K = IG && IG.kgraph; if (!K || S.fqView!=='graph') return; var g = $('#kgg'); if (!g || g.getAttribute('data-hw')) return; g.setAttribute('data-hw', '1'); var TP = hwKgTopics(K), E0 = (K.nodes||[]).length;
  var ui = $('#kg3 .kg3-ui'); if (ui && TP.length && !ui.querySelector('.hw-kgm')) ui.insertAdjacentHTML('afterbegin', '<div class="kg3-sw hw-kgm" role="tablist" aria-label="Show entities, topics or both">'+[['both','Both'],['entities','Entities'],['topics','Topics']].map(function(m){ return '<button type="button" role="tab" data-hwkg="'+m[0]+'" class="'+(HW.kgMode===m[0]?'on':'')+'" aria-selected="'+(HW.kgMode===m[0])+'">'+esc(m[1])+'</button>'; }).join('')+'</div>');
  var leg = g.querySelector('.kg-leg'); if (leg && TP.length && !leg.querySelector('.hw-kgl')) leg.insertAdjacentHTML('afterbegin', '<span class="hw-kgl ent"><i></i>Entity</span><span class="hw-kgl top"><i></i>Topic</span><span class="hw-kgsep"></span>');
  hwKgBand(g.querySelector('svg.kg-svg'), K, TP);
  var tb = $('#fq [data-ks="topics"]'); if (tb && TP.length && !tb.querySelector('[data-hwkt]')){ var tp = tb.querySelector('.kg-tp'), rest = (K.topics||[]).filter(function(s){ return !TP.some(function(t){ return t.n===String(s); }); });
    if (tp) tp.innerHTML = TP.map(function(t, i){ return '<button type="button" class="hw-kgtc" data-hwkt="'+i+'" aria-pressed="false" title="Show the entities this topic covers"><i></i>'+esc(t.n)+'<small>'+t.nodes.length+'</small></button>'; }).join('') + rest.map(function(s){ return '<span>'+esc(s)+'</span>'; }).join('');
    var bt = tb.querySelector('.kg-bt'); if (bt) bt.insertAdjacentHTML('beforeend', '<em class="hw-kgbt">Pick a topic to see the entities it covers</em>'); }
  var side = $('#fq .kg-side'), e1 = (K.nodes||[])[0], t1 = TP[0], L = e1 ? String(e1.label).split('|') : ['',''];
  if (side && TP.length && !side.querySelector('.hw-kgx')) side.insertAdjacentHTML('afterbegin', '<div class="kg-box hw-kgx"'+NEWA+'><div class="kg-bt">Entities and topics in this graph</div><div class="hw-kgxg">'+
    '<div class="hw-kgxc ent"><b><i></i>'+E0+' entit'+(E0===1?'y':'ies')+'</b><p>Specific things the ontology names, such as <em>'+esc(L[0])+'</em>'+(L[1]?' ('+esc(L[1].toLowerCase())+')':'')+'. Cited facts link them: precise answers, lists and counts.</p></div>'+
    '<div class="hw-kgxc top"><b><i></i>'+TP.length+' topic'+(TP.length===1?'':'s')+'</b><p>Themes found across many passages, such as <em>'+esc(t1.n)+'</em>. Topics answer big-picture questions and point to the entities that matter.</p></div></div>'+
    '<p class="hw-kgxe">'+HW_I.chev+'<span>The topic <b>'+esc(t1.n)+'</b> covers '+t1.nodes.map(function(id){ return '<b>'+esc(hwKgName(K, id))+'</b>'; }).join(', ')+'.</span></p></div>');
  if (TP.length) hwKgMode(HW.kgMode); hwKgHover(HW.kgSel==null ? null : HW.kgSel); }
function hwKgMode(m){ HW.kgMode = m; if (IGP && IGP.kg) IGP.kg.mode = m; $$('[data-hwkg]').forEach(function(b){ var on = b.getAttribute('data-hwkg')===m; b.classList.toggle('on', on); b.setAttribute('aria-selected', String(on)); });
  var g = $('#kgg'); if (g){ g.classList.toggle('hw-kg-ent', m==='entities'); g.classList.toggle('hw-kg-top', m==='topics'); var sv = g.querySelector('svg.kg-svg'); if (sv && sv.getAttribute('data-vb1')) sv.setAttribute('viewBox', sv.getAttribute(m==='entities' ? 'data-vb0' : 'data-vb1')); }
  var cap = {both:'Entities are the specific things the ontology names; topics are themes found across the collection. Pick a topic to see the entities it covers.', entities:'Entities only: specific things and the cited facts that link them. Best for precise, connected answers.', topics:'Topics only: themes found across the collection, each linked to the entities it covers. Best for big-picture questions.'}[m];
  var c = $('#hwkgcap'); if (!c){ var leg = $('#kgg .kg-leg'); if (leg){ leg.insertAdjacentHTML('afterend', '<p class="hw-kgcap" id="hwkgcap"></p>'); c = $('#hwkgcap'); } } if (c) c.textContent = cap;
  if (m==='entities' && HW.kgSel!=null){ HW.kgSel = null; hwKgHover(null); } }
function hwKgHover(i){ var TP = hwKgTopics(), t = (i==null || i<0) ? null : TP[i];
  $$('#kgg .kg-n').forEach(function(n){ var on = !!t && t.nodes.indexOf(n.getAttribute('data-kn'))>=0; n.classList.toggle('hw-kgh', on); n.classList.toggle('hw-kgd', !!t && !on); });
  $$('#kgg .hw-kgc').forEach(function(p){ var on = !!t && +p.getAttribute('data-ti')===i; p.classList.toggle('on', on); p.classList.toggle('off', !!t && !on); });
  $$('#kgg .hw-kgtn').forEach(function(p){ var on = !!t && +p.getAttribute('data-ti')===i; p.classList.toggle('on', on); p.classList.toggle('off', !!t && !on); });
  $$('#fq .hw-kgtc').forEach(function(b){ var on = !!t && +b.getAttribute('data-hwkt')===i; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on && HW.kgSel===i)); });
  if (IGP && IGP.kg) IGP.kg.selT = t ? i : -1; }
function hwKgPick(i){ if (HW.kgMode==='entities') hwKgMode('both'); HW.kgSel = HW.kgSel===i ? null : i; hwKgHover(HW.kgSel); }
/* ================= 5. Agent details: where to run these agents, one collapsed section ================= */
function hwRunEnsure(){ var w = $('#archb .hw'); if (!w || w.querySelector('.hw-run')) return; var rt = w.querySelector('.rtx'), ho = w.querySelector('.igt-host'); if (!rt && !ho) return;
  var by = {}; AG.forEach(function(a){ by[a.runtime] = (by[a.runtime]||0)+1; }); var mix = [['prompt','prompt'],['hosted','hosted'],['copilot-studio','Copilot Studio']].filter(function(r){ return by[r[0]]; }).map(function(r){ return '<span class="rt '+r[0]+'">'+by[r[0]]+' '+r[1]+'</span>'; }).join('');
  var d = document.createElement('details'); d.className = 'hw-run'; d.setAttribute('data-tour', 'where-to-run');
  d.innerHTML = '<summary><span class="hw-runi">'+HW_I.map+'</span><span class="hw-runs"><b>Where to run these agents</b><span>Runtime choices and hosting options, side by side: prompt, hosted and Copilot Studio agents; a laptop, your own containers or Foundry hosted.</span></span><span class="hw-runm">'+mix+'</span><i>Show the options</i></summary><div class="hw-runb"><div class="hw-runst"><span>1</span><b>Choose the runtime for each agent</b><em>The toolboxes, knowledge, identity and governance stay the same.</em></div><div class="hw-runst"><span>2</span><b>Choose where hosted agents run</b><em>What changes is how much of the platform you build and wire up yourself.</em></div></div>';
  var lp = w.querySelector('.igt-loop'); if (lp) w.insertBefore(d, lp); else w.appendChild(d);
  var body = d.querySelector('.hw-runb'), st = body.querySelectorAll('.hw-runst'); if (rt) body.insertBefore(rt, st[1]); if (ho) body.appendChild(ho); }

/* ================= 6. The agent blueprint: compare and edit every agent ================= */
function hwBp(){ if (!HW.bp) HW.bp = hwLoad('bp', null) || {}; return HW.bp; }
function hwNeedsAp(a){ return a.stage==='executes' || (a.tools||[]).some(function(t){ return /approval|approve/i.test(String(t)); }); }
/* the Web IQ verticals an agent calls (iqx.webiq.playground.agents), while its context keeps Web IQ */
var HW_WQV = {auto:'Auto', web:'Web', news:'News', images:'Images', videos:'Videos', places:'Places', browse:'Browse'};
function hwWqOf(a){ var W = typeof igWebOn==='function' ? igWebOn() : null, g = W && W.playground ? (W.playground.agents||[]).filter(function(x){ return x.id===a.id; })[0] : null;
  if (!g || (a.iq||[]).indexOf('web')<0) return [];
  return (g.verticals||[]).map(function(v){ return (HW_WQV[v]||v)+(v==='auto' && g.advanced ? ' (Advanced)' : ''); }); }
function hwBpBase(a){ return {name:a.name, role:a.role||'', stage:a.stage, runtime:a.runtime, framework:a.runtime==='hosted' ? (a.framework||'Agent Framework') : '', model:a.model, toolboxes:(a.toolboxes||[]).slice(), iq:(a.iq||[]).slice(), tools:(a.tools||[]).slice(), approval:hwNeedsAp(a), instructions:((a.contract||{}).instructions||[]).join('\n') || a.role || ''}; }
function hwBpAgents(){ var E = hwBp(); return AG.map(function(a){ var b = hwBpBase(a), e = E[a.id]||{}, o = {id:a.id, contract:a.contract, minutes:a.minutes}; for (var k in b) o[k] = b[k]; for (k in e) o[k] = e[k]; o._edited = Object.keys(e).length; return o; }); }
function hwBpEdits(){ var E = hwBp(); return Object.keys(E).filter(function(id){ return E[id] && Object.keys(E[id]).length; }).length; }
function hwBpRow(a){ var ap = a.approval;
  return '<div class="hw-bpa'+(a._edited?' ed':'')+'" data-a="'+esc(a.id)+'"><div class="hw-bpr"><span class="hw-av" style="background:'+(RTC[a.runtime]||'#605e5c')+'">'+esc(initials(a.name))+'</span><div class="hw-bpm"><b>'+esc(a.name)+'</b><span>'+esc(a.role||'')+'</span></div>'+
    '<span class="hw-st">'+esc(hwStage(a))+'</span>'+rtChip(a.runtime)+'<span class="mdl">'+esc(mdName(a.model))+'</span><span class="hw-iqd">'+(a.iq||[]).map(function(k){ return '<i title="'+esc(IQN[k]||k)+'" style="background:'+(IQC[k]||'#999')+'"></i>'; }).join('')+'</span>'+
    '<span class="hw-tbn">'+(a.toolboxes||[]).length+' toolbox'+((a.toolboxes||[]).length===1?'':'es')+' · '+(a.tools||[]).length+' tools</span>'+(ap?'<span class="hw-ap">Asks first</span>':'')+(a._edited?'<span class="hw-edt">Edited</span>':'')+
    '<button type="button" class="btn sm" data-hwe="'+esc(a.id)+'" aria-expanded="false">'+HW_I.edit+' Edit</button></div><div class="hw-bpf"></div></div>'; }
function hwBpTable(A){ return '<table class="ad hw-bpt2"><thead><tr><th>Agent</th><th>Step</th><th>Runtime</th><th>Harness</th><th>Model</th><th>Toolboxes and tools</th><th>Context</th><th>Asks before acting</th></tr></thead><tbody>'+A.map(function(a){
    return '<tr'+(a._edited?' class="ed"':'')+'><td><b>'+esc(a.name)+'</b>'+(a._edited?' <span class="hw-edt">Edited</span>':'')+'<br><span class="mut">'+esc(a.role||'')+'</span></td><td>'+esc(hwStage(a))+'</td><td>'+rtChip(a.runtime)+'</td><td>'+esc(a.runtime==='hosted' ? (a.framework||'Agent Framework') : (a.runtime==='prompt' ? 'Configured in Foundry' : 'Copilot Studio'))+'</td><td>'+mdChip(mdName(a.model))+'</td><td>'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span> '; }).join('')+'<div class="ig-tls sm">'+(a.tools||[]).map(function(t){ return '<i>'+esc(t)+'</i>'; }).join('')+'</div></td><td>'+(a.iq||[]).map(iqChip).join(' ')+(hwWqOf(a).length ? '<div class="hw-wqv">Web IQ: '+esc(hwWqOf(a).join(' · '))+'</div>' : '')+'</td><td>'+(a.approval?'Yes':'No')+'</td></tr>'; }).join('')+'</tbody></table>'; }
function hwBpHTML(){ var A = hwBpAgents(), ed = hwBpEdits();
  return '<details class="ig-agl hw-bp" id="hwbp" data-tour="blueprint"><summary><span class="hw-bpi">'+HW_I.reg+'</span><span class="hw-bps"><b>Agent blueprint · compare and edit all '+A.length+' agents</b><span>Every agent starts collapsed. Edit its job, step, runtime, model, toolboxes, tools and instructions; the blueprint you export follows your edits.</span></span><span class="hw-bpc" data-hwbpn>'+(ed ? ed+' edited' : 'No edits yet')+'</span><i>Show the blueprint</i></summary><div class="hw-bpb">'+
    '<div class="hw-bptb"><div class="hw-seg" role="tablist"><button type="button" data-hwbv="edit" class="'+(HW.bpView==='edit'?'on':'')+'">Edit agents</button><button type="button" data-hwbv="table" class="'+(HW.bpView==='table'?'on':'')+'">Side by side</button></div><span class="hw-sp"></span>'+
    '<button type="button" class="btn sm" data-hwa="bpall">Expand all</button><button type="button" class="btn sm" data-hwa="bpreset">Reset edits</button><button type="button" class="btn sm" data-hwa="bpcopy">'+HW_I.copy+' Copy table</button><button type="button" class="btn sm primary" data-hwa="cart">'+HW_I.cart+' Open the export</button></div>'+
    '<div class="hw-bpl"'+(HW.bpView==='edit'?'':' hidden')+'>'+A.map(hwBpRow).join('')+'</div><div class="hw-bptab"'+(HW.bpView==='table'?'':' hidden')+'>'+hwBpTable(A)+'</div>'+
    '<p class="hw-bpn">'+HW_I.check+' Your edits change the blueprint you share and export (Export, at the top), not the simulated run. They are kept on this device.</p></div></details>'; }
function hwOpt(v, l, cur){ return '<option value="'+esc(v)+'"'+(String(v)===String(cur)?' selected':'')+'>'+esc(l)+'</option>'; }
function hwBpForm(id){ var a = hwBpAgents().filter(function(x){ return x.id===id; })[0]; if (!a) return ''; var tbs = D.architecture.toolboxes||[], md = MDLS.map(function(m){ return m.k; }); if (md.indexOf(a.model)<0) md.unshift(a.model);
  var chk = function(f, v, l, on){ return '<label class="hw-chip"><input type="checkbox" data-bf="'+f+'" value="'+esc(v)+'"'+(on?' checked':'')+'><span>'+esc(l)+'</span></label>'; };
  return '<div class="hw-bpg">'+
    '<label class="hw-f"><span>Name</span><input data-bf="name" value="'+esc(a.name)+'"></label>'+
    '<label class="hw-f w2"><span>Job</span><textarea data-bf="role" rows="2">'+esc(a.role)+'</textarea></label>'+
    '<label class="hw-f"><span>Step</span><select data-bf="stage">'+STAGES.filter(function(s){ return !s.gate; }).map(function(s){ return hwOpt(s.k, s.l, a.stage); }).join('')+'</select></label>'+
    '<label class="hw-f"><span>Runtime</span><select data-bf="runtime">'+[['prompt','Foundry prompt agent'],['hosted','Foundry hosted agent'],['copilot-studio','Copilot Studio agent']].map(function(r){ return hwOpt(r[0], r[1], a.runtime); }).join('')+'</select></label>'+
    '<label class="hw-f'+(a.runtime==='hosted'?'':' off')+'" data-bfw><span>Harness</span><select data-bf="framework">'+FWK.map(function(f){ return hwOpt(f, f, a.framework||'Agent Framework'); }).join('')+'</select></label>'+
    '<label class="hw-f"><span>Model family</span><select data-bf="model">'+md.map(function(m){ return hwOpt(m, mdName(m), a.model); }).join('')+'</select></label>'+
    '<div class="hw-f w2"><span>Toolboxes</span><div class="hw-chips">'+tbs.map(function(t){ return chk('toolboxes', t.id, t.name, (a.toolboxes||[]).indexOf(t.id)>=0); }).join('')+'</div></div>'+
    '<div class="hw-f w2"><span>Context</span><div class="hw-chips">'+['work','fabric','foundry','web'].map(function(k){ return chk('iq', k, IQN[k], (a.iq||[]).indexOf(k)>=0); }).join('')+'</div></div>'+
    '<label class="hw-f w2"><span>Tools · one per line</span><textarea data-bf="tools" rows="3">'+esc((a.tools||[]).join('\n'))+'</textarea></label>'+
    '<label class="hw-f w2 hw-tg"><input type="checkbox" data-bf="approval"'+(a.approval?' checked':'')+'><span>Asks a person before it changes anything</span></label>'+
    '<label class="hw-f w4"><span>Instructions</span><textarea data-bf="instructions" rows="4">'+esc(a.instructions||'')+'</textarea></label>'+
    '</div><div class="hw-bpfa"><button type="button" class="btn sm" data-hwa="bpone" data-id="'+esc(id)+'">Reset this agent</button><button type="button" class="btn sm primary" data-hwe="'+esc(id)+'">Done</button></div>'; }
function hwBpRead(row){ var id = row.getAttribute('data-a'), base = hwBpBase(agent(id)), E = hwBp(), e = {}, f = row.querySelector('.hw-bpf'); if (!f || !base) return;
  var val = function(n){ var el = f.querySelector('[data-bf="'+n+'"]'); return el ? el.value : null; }, multi = function(n){ return $$('[data-bf="'+n+'"]', f).filter(function(c){ return c.checked; }).map(function(c){ return c.value; }); };
  var cur = {name:val('name'), role:val('role'), stage:val('stage'), runtime:val('runtime'), framework:val('runtime')==='hosted' ? val('framework') : '', model:val('model'), toolboxes:multi('toolboxes'), iq:multi('iq'), tools:String(val('tools')||'').split('\n').map(function(t){ return t.trim(); }).filter(Boolean), approval:!!(f.querySelector('[data-bf="approval"]')||{}).checked, instructions:val('instructions')};
  Object.keys(cur).forEach(function(k){ if (JSON.stringify(cur[k])!==JSON.stringify(base[k])) e[k] = cur[k]; }); if (Object.keys(e).length) E[id] = e; else delete E[id]; hwSave('bp', E);
  var hw = f.querySelector('[data-bfw]'); if (hw) hw.classList.toggle('off', cur.runtime!=='hosted'); hwBpRefresh(id); }
function hwBpRefresh(id){ var root = $('#hwbp'); if (!root) return; var A = hwBpAgents(), ed = hwBpEdits(), n = root.querySelector('[data-hwbpn]'); if (n) n.textContent = ed ? ed+' edited' : 'No edits yet';
  A.forEach(function(a){ if (id && a.id!==id) return; var row = root.querySelector('.hw-bpa[data-a="'+a.id+'"]'); if (!row) return; var tmp = document.createElement('div'); tmp.innerHTML = hwBpRow(a); var r2 = tmp.firstChild;
    row.querySelector('.hw-bpr').innerHTML = r2.querySelector('.hw-bpr').innerHTML; row.classList.toggle('ed', !!a._edited); var open = row.classList.contains('open'), b = row.querySelector('.hw-bpr [data-hwe]'); if (b){ b.setAttribute('aria-expanded', String(open)); if (open) b.innerHTML = 'Close'; } });
  var tb = root.querySelector('.hw-bptab'); if (tb) tb.innerHTML = hwBpTable(A); if (HW.cartOpen) hwCartRender(); }
function hwBpToggle(id, force){ var row = $('#hwbp .hw-bpa[data-a="'+id+'"]'); if (!row) return; var open = force==null ? !row.classList.contains('open') : !!force, f = row.querySelector('.hw-bpf'), b = row.querySelector('.hw-bpr [data-hwe]');
  row.classList.toggle('open', open); if (open && !f.innerHTML) f.innerHTML = hwBpForm(id); if (!open) f.innerHTML = ''; if (b){ b.setAttribute('aria-expanded', String(open)); b.innerHTML = open ? 'Close' : HW_I.edit+' Edit'; } }
function hwBpEnsure(){ var w = $('#archb .hw'); if (!w) return; var old = w.querySelector('.ig-agl:not(.hw-bp)'), cur = w.querySelector('#hwbp');
  if (old){ var tmp = document.createElement('div'); tmp.innerHTML = hwBpHTML(); old.parentNode.replaceChild(tmp.firstChild, old); }
  else if (!cur){ var t2 = document.createElement('div'); t2.innerHTML = hwBpHTML(); var run = w.querySelector('.hw-run, .rtx, .igt-host, .igt-loop'); if (run) w.insertBefore(t2.firstChild, run); else w.appendChild(t2.firstChild); } }
function hwBpCopy(btn){ var A = hwBpAgents(), head = ['Agent','Job','Step','Runtime','Harness','Model','Toolboxes','Tools','Context','Asks before acting'];
  var rows = A.map(function(a){ return [a.name, a.role, hwStage(a), rtShort(a.runtime), a.runtime==='hosted' ? (a.framework||'Agent Framework') : (a.runtime==='prompt' ? 'Configured in Foundry' : 'Copilot Studio'), mdName(a.model), (a.toolboxes||[]).map(tbName).join(', '), (a.tools||[]).join('; '), (a.iq||[]).map(function(k){ return IQN[k]; }).join(', ')+(hwWqOf(a).length ? ' (Web IQ: '+hwWqOf(a).join(', ')+')' : ''), a.approval ? 'Yes' : 'No']; });
  var text = [head].concat(rows).map(function(r){ return r.map(function(v){ return String(v||'').replace(/\t/g, ' '); }).join('\t'); }).join('\n');
  var html = '<table style="border-collapse:collapse;font-family:Segoe UI,Arial,sans-serif;font-size:12px">'+[head].concat(rows).map(function(r, i){ return '<tr>'+r.map(function(v){ var t = i ? 'td' : 'th'; return '<'+t+' style="border:1px solid #d1d1d1;padding:6px 8px;text-align:left;vertical-align:top'+(i?'':';background:#f3f2f1')+'">'+esc(v)+'</'+t+'>'; }).join('')+'</tr>'; }).join('')+'</table>';
  igCopy7(text, html, btn, 'Copied'); }

/* ================= 7. Learn topics and one export: Learn, references and the blueprint ================= */
function hwTopicOf(it){ if (it.g) return it.g; var cu = igpCanon(it.u), f, i, T;
  for (f in HW_PIN) if (Object.prototype.hasOwnProperty.call(HW_PIN, f) && cu.indexOf(f)>=0) return HW_PIN[f];
  var k = String(it.k||'').toLowerCase(), full = [it.t||'', it.c||'', it.u||''].join(' ').toLowerCase(), short = [it.t||'', it.c||''].join(' ').toLowerCase();
  for (i=0;i<HW_TOPICS.length;i++){ T = HW_TOPICS[i]; if (T.kinds && T.kinds.map(function(z){ return String(z).toLowerCase(); }).indexOf(k)>=0) return T.k; }
  for (i=0;i<HW_TOPICS.length;i++){ T = HW_TOPICS[i]; if (!T.re) continue; if (!T._re) T._re = new RegExp(T.re, 'i'); if (T._re.test(T.on==='t' ? short : full)) return T.k; }
  return 'more'; }
function hwTopic(k){ for (var i=0;i<HW_TOPICS.length;i++) if (HW_TOPICS[i].k===k) return HW_TOPICS[i]; return {k:k, t:k, d:''}; }
function hwLib(){ if (HW.lib) return HW.lib; var seen = {}, out = [];
  var add = function(it, tab){ if (!it || !it.u) return; var c = igpCanon(it.u), o = seen[c]; if (o){ if (tab && o.tabs.indexOf(tab)<0) o.tabs.push(tab); return; }
    o = {t:it.t, u:it.u, k:it.k||'Docs', d:it.d||'', c:it.c||'', g:it.g||'', tabs:tab ? [tab] : []}; o.topic = hwTopicOf(o); seen[c] = o; out.push(o); };
  var L = (IG && IG.learn) || {}; Object.keys(L).forEach(function(tab){ (((L[tab]||{}).items)||[]).forEach(function(it){ add(it, tab); }); });
  (IGP_DOCS||[]).forEach(function(it){ add(it, null); }); HW.lib = out; HW.libBy = seen; return out; }
function hwLibItem(u){ hwLib(); return HW.libBy[igpCanon(u)] || null; }
/* the export starts empty on every load and holds only what the reader adds, in memory: nothing is stored on the device,
   so no earlier choice comes back after a reload */
function hwCart(){ if (!HW.cart) HW.cart = {inc:{}, rinc:{}, bp:false}; return HW.cart; }
function hwIn(u){ return !!hwCart().inc[igpCanon(u)]; }
function hwSetIn(u, on){ var C = hwCart(), k = igpCanon(u); if (on) C.inc[k] = 1; else delete C.inc[k]; }
function hwRefSet(id, on){ var C = hwCart(); if (on) C.rinc[id] = 1; else delete C.rinc[id]; }
function hwRefs(){ var seen = {}; return (D.sources||[]).filter(function(s){ if (!s || seen[s.id]) return false; seen[s.id] = 1; return true; }).map(function(s){ return {id:s.id, t:s.title||s.id, d:s.detail||'', u:(s.url && /^https:\/\//.test(s.url) && !s.illustrative) ? s.url : '', iq:s.iq||'', dom:s.domain||'', ill:!!s.illustrative, when:s.retrieved||''}; }); }
function hwRefIn(id){ return !!hwCart().rinc[id]; }
function hwCounts(){ var lib = hwLib(), R = hwRefs(); return {learn:lib.filter(function(x){ return hwIn(x.u); }).length, learnAll:lib.length, refs:R.filter(function(r){ return hwRefIn(r.id); }).length, refsAll:R.length, bp:!!hwCart().bp, agents:AG.length}; }
function hwCartBadge(){ var c = hwCounts(), b = $('#hwcn'); if (b) b.textContent = String(c.learn + c.refs + (c.bp ? 1 : 0)); }
function hwSync(){ hwCartBadge();
  $$('input[data-hwu]').forEach(function(cb){ var on = hwIn(cb.getAttribute('data-hwu')); cb.checked = on; var c = cb.closest('.lx-c, .hw-ci'); if (c) c.classList.toggle('on', on); });
  $$('button.lxp[data-lxu]').forEach(function(el){ var on = hwIn(el.getAttribute('data-lxu')); if (el.classList.contains('on')!==on){ el.classList.toggle('on', on); var lab = el.textContent; el.innerHTML = (on ? IGP_I.check : IGP_I.plus)+esc(lab); } });
  $$('.hw-lx').forEach(function(sec){ var ins = $$('input[data-hwu]', sec), n = ins.filter(function(c){ return c.checked; }).length, e = sec.querySelector('[data-hwlxn]'); if (e) e.textContent = n+' of '+ins.length+' in your export';
    $$('input[data-hwg]', sec).forEach(function(g){ var L = $$('.hw-lg[data-g="'+g.getAttribute('data-hwg')+'"] input[data-hwu]', sec), k = L.filter(function(c){ return c.checked; }).length; g.checked = k===L.length && k>0; g.indeterminate = k>0 && k<L.length; }); });
  if (HW.cartOpen) hwCartRender(); }
function hwLxHTML(k){ if (typeof igpTabDocs!=='function') return ''; var T = igpTabDocs(k); if (!T.items.length) return ''; hwLib();
  var items = T.items.map(function(it){ return hwLibItem(it.u) || it; }), groups = {}; items.forEach(function(it){ var g = it.topic || hwTopicOf(it); (groups[g] = groups[g] || []).push(it); });
  var order = HW_TOPICS.map(function(t){ return t.k; }).filter(function(g){ return groups[g]; }), inN = items.filter(function(x){ return hwIn(x.u); }).length, open = HW.lxOpen[k] === true;  /* Learn more starts collapsed on every load; on each tab it stays as the reader leaves it until the page reloads */
  var h = '<section class="lx hw-lx" data-lx="'+esc(k)+'"><details class="hw-lxd"'+(open?' open':'')+'><summary><span class="lx-ic">'+IGP_I.book+'</span><span class="hw-lxs"><b>'+esc(T.title)+'</b><span>'+items.length+' Microsoft Learn and developer resources in '+order.length+' topic'+(order.length===1?'':'s')+' · <em data-hwlxn>'+inN+' of '+items.length+' in your export</em></span></span>'+
    '<span class="hw-lxa"><button type="button" class="btn sm" data-hwa="cart">'+HW_I.cart+' Open the export</button><i>Show the resources</i></span></summary><div class="hw-lxb">';
  if (T.refs.length) h += '<div class="lxr"><em>Referenced on this tab</em>'+T.refs.slice(0, 16).map(function(d){ return igpLearn(d, d.c || d.t); }).join('')+'</div>';
  h += '<div class="hw-tf" role="tablist" aria-label="Topics">'+[['all','All topics', items.length]].concat(order.map(function(g){ return [g, hwTopic(g).t, groups[g].length]; })).map(function(x, i){ return '<button type="button" data-hwf="'+x[0]+'" class="'+(i?'':'on')+'">'+esc(x[1])+' <b>'+x[2]+'</b></button>'; }).join('')+'</div>';
  h += order.map(function(g){ var T0 = hwTopic(g), L = groups[g];
    return '<div class="hw-lg" data-g="'+g+'"><div class="hw-lgh"><label class="hw-ck" title="Include or leave out every resource in this topic"><input type="checkbox" data-hwg="'+g+'"><span></span></label><b>'+esc(T0.t)+'</b><span class="hw-lgn">'+L.length+'</span><p>'+esc(T0.d||'')+'</p></div><div class="lx-g">'+L.map(function(it, i){ var on = hwIn(it.u), kk = String(it.k||'Docs').toLowerCase().replace(/[^a-z]/g, '');
      return '<label class="lx-c'+(on?' on':'')+'" style="--i:'+i+'"><input type="checkbox" data-hwu="'+esc(it.u)+'"'+(on?' checked':'')+'><span class="lx-cb"></span><span class="lx-k k-'+kk+'">'+esc(it.k||'Docs')+'</span><b>'+esc(it.t)+'</b><span class="lx-d">'+esc(it.d||'')+'</span><a href="'+esc(it.u)+'" target="_blank" rel="noopener noreferrer" class="lx-o" title="'+esc(it.u)+'">Open '+HW_I.ext+'</a></label>'; }).join('')+'</div></div>'; }).join('');
  return h + '<p class="hw-lxn">Nothing is in your export until you add it: tick a resource or a topic here, or select a referenced term on any tab. The export can also carry the references in this demo and the agent blueprint.</p></div></details></section>'; }
function hwLxEnsure(){ var b = $('#archb'); if (!b || !IG || !hwArchOn()) return; var k = S.archTab, cur = b.querySelector(':scope > .lx');
  if (cur && cur.getAttribute('data-lx')===k && cur.classList.contains('hw-lx')){ if (cur!==b.lastElementChild) b.appendChild(cur); return; }
  if (cur) cur.remove(); var h = hwLxHTML(k); if (h){ b.insertAdjacentHTML('beforeend', h); hwSync(); } }
/* the export drawer */
function hwCartOpen(){ var d = $('#hwcd'); if (!d){ document.body.insertAdjacentHTML('beforeend', '<div class="hw-cdb" id="hwcdb"></div><aside class="hw-cd" id="hwcd" role="dialog" aria-modal="true" aria-label="Your export"></aside>'); d = $('#hwcd'); $('#hwcdb').onclick = hwCartClose; }
  HW.cartOpen = true; hwCartRender(); d.classList.add('on'); $('#hwcdb').classList.add('on'); var x = d.querySelector('.hw-cx'); if (x) x.focus(); }
function hwCartClose(){ HW.cartOpen = false; var d = $('#hwcd'), b = $('#hwcdb'); if (d) d.classList.remove('on'); if (b) b.classList.remove('on'); }
function hwCartRender(){ var d = $('#hwcd'); if (!d) return; var C = hwCounts(), lib = hwLib(), R = hwRefs(), A = hwBpAgents(), by = {}, keep = {}; lib.forEach(function(x){ (by[x.topic] = by[x.topic] || []).push(x); });
  $$('.hw-ct.open', d).forEach(function(t){ keep[t.getAttribute('data-ct')] = 1; }); var sc = (d.querySelector('.hw-cdy')||{}).scrollTop || 0;
  var T = HW_TOPICS.filter(function(t){ return by[t.k]; }), ed = hwBpEdits();
  var h = '<div class="hw-cdh"><span class="hw-cdi">'+HW_I.cart+'</span><div><b>Your export</b><span>'+esc(D.meta.customerShort||D.meta.customer)+' · '+esc(D.meta.useCase||'')+  '. Microsoft Learn, the references in this demo and the agent blueprint: the export starts empty, so add what you want to share.</span></div><button type="button" class="hw-cx" data-hwa="close" aria-label="Close the export">×</button></div>';
    h += '<div class="hw-cdk">'+[['bp', 'Agent blueprint', C.bp ? A.length+' agents'+(ed?' · '+ed+' edited':'') : 'Not added'], ['refs', 'References in this demo', C.refs+' of '+C.refsAll], ['learn', 'Microsoft Learn', C.learn+' of '+C.learnAll+' in '+T.length+' topics']].map(function(x){ return '<a href="#hwcs-'+x[0]+'" class="hw-cdkc"><b>'+esc(x[1])+'</b><span>'+esc(x[2])+'</span></a>'; }).join('')+'</div>';
  h += '<div class="hw-cdy">';
  h += '<section class="hw-cs" id="hwcs-bp"><header><label class="hw-ck"><input type="checkbox" data-hwbp'+(C.bp?' checked':'')+'><span></span></label><b>Agent blueprint</b><em>'+A.length+' agents · '+esc(hwPatName())+'</em><button type="button" class="btn sm" data-hwa="editbp">'+HW_I.edit+' Edit</button></header>'+
    '<ol class="hw-cbp'+(C.bp?'':' off')+'">'+A.map(function(a){ return '<li><span class="hw-av sm" style="background:'+(RTC[a.runtime]||'#605e5c')+'">'+esc(initials(a.name))+'</span><b>'+esc(a.name)+'</b><span>'+esc(hwStage(a))+' · '+esc(rtShort(a.runtime))+' · '+esc(mdName(a.model))+(a._edited?' · edited':'')+'</span></li>'; }).join('')+'</ol></section>';
  h += '<section class="hw-cs" id="hwcs-refs"><header><label class="hw-ck"><input type="checkbox" data-hwrall><span></span></label><b>References in this demo</b><em>'+C.refs+' of '+C.refsAll+'</em></header><div class="hw-crl">'+R.map(function(r){ var on = hwRefIn(r.id);
      return '<label class="hw-ci'+(on?' on':'')+'"><input type="checkbox" data-hwr="'+esc(r.id)+'"'+(on?' checked':'')+'><span class="hw-iq '+esc(r.iq)+'">'+esc(IQN[r.iq]||'Source')+'</span><span class="hw-cit">'+esc(r.t)+'</span>'+(r.u ? '<a href="'+esc(r.u)+'" target="_blank" rel="noopener noreferrer" title="'+esc(r.u)+'">'+HW_I.ext+'</a>' : '<em>'+(r.ill ? 'Illustrative' : 'In the demo')+'</em>')+'</label>'; }).join('')+'</div></section>';
  h += '<section class="hw-cs" id="hwcs-learn"><header><label class="hw-ck"><input type="checkbox" data-hwlall><span></span></label><b>Microsoft Learn</b><em>'+C.learn+' of '+C.learnAll+'</em></header>'+T.map(function(t){ var L = by[t.k], on = L.filter(function(x){ return hwIn(x.u); }).length;
      return '<div class="hw-ct'+(keep[t.k]?' open':'')+'" data-ct="'+t.k+'"><div class="hw-cth"><label class="hw-ck"><input type="checkbox" data-hwg="'+t.k+'" data-scope="cart"'+(on===L.length?' checked':'')+'><span></span></label><button type="button" class="hw-ctt" data-hwa="ct" data-k="'+t.k+'"><b>'+esc(t.t)+'</b><em>'+on+' of '+L.length+'</em>'+HW_I.chev+'</button></div><div class="hw-cil">'+L.map(function(x){ var o = hwIn(x.u), kk = String(x.k||'Docs').toLowerCase().replace(/[^a-z]/g, '');
        return '<label class="hw-ci'+(o?' on':'')+'"><input type="checkbox" data-hwu="'+esc(x.u)+'"'+(o?' checked':'')+'><span class="lx-k k-'+kk+'">'+esc(x.k||'Docs')+'</span><span class="hw-cit">'+esc(x.t)+'</span><a href="'+esc(x.u)+'" target="_blank" rel="noopener noreferrer" title="'+esc(x.u)+'">'+HW_I.ext+'</a></label>'; }).join('')+'</div></div>'; }).join('')+'</section>';
  var none = !(C.learn + C.refs) && !C.bp, dis = none ? ' disabled' : '';  /* nothing to export until the reader adds something */
  h += '</div><div class="hw-cdf"><button type="button" class="btn sm primary" data-hwx="copy"'+dis+'>'+HW_I.copy+' Copy</button><button type="button" class="btn sm" data-hwx="mail"'+dis+'>'+HW_I.mail+' Email</button><button type="button" class="btn sm" data-hwx="html"'+dis+'>'+HW_I.dl+' Download HTML</button><button type="button" class="btn sm" data-hwx="md"'+dis+'>'+HW_I.dl+' Markdown</button><span class="hw-cdn">'+(none ? 'Nothing added yet' : (C.learn + C.refs)+' links'+(C.bp?' and the blueprint':''))+'</span></div>';
  d.innerHTML = h; var y = d.querySelector('.hw-cdy'); if (y) y.scrollTop = sc;
  var ra = d.querySelector('[data-hwrall]'); if (ra){ ra.checked = C.refs===C.refsAll && C.refsAll>0; ra.indeterminate = C.refs>0 && C.refs<C.refsAll; }
  var la = d.querySelector('[data-hwlall]'); if (la){ la.checked = C.learn===C.learnAll; la.indeterminate = C.learn>0 && C.learn<C.learnAll; }
  $$('input[data-hwg][data-scope="cart"]', d).forEach(function(g){ var L = by[g.getAttribute('data-hwg')]||[], k = L.filter(function(x){ return hwIn(x.u); }).length; g.checked = k===L.length; g.indeterminate = k>0 && k<L.length; }); }
function hwExport(){ var M = D.meta, C = hwCart(), lib = hwLib().filter(function(x){ return hwIn(x.u); }), by = {}; lib.forEach(function(x){ (by[x.topic] = by[x.topic] || []).push(x); });
  return {title:(M.customerShort||M.customer)+' · '+(M.useCase||'')+' · Microsoft IQ resources', org:M.customer, uc:M.useCase||'', date:M.today||'', pattern:hwPatName(), why:(SC.orchestration||{}).patternWhy||'',
    agents:C.bp ? hwBpAgents() : [], toolboxes:(D.architecture.toolboxes||[]).map(function(t){ return t.name; }), refs:hwRefs().filter(function(r){ return hwRefIn(r.id); }),
    learn:HW_TOPICS.filter(function(t){ return by[t.k]; }).map(function(t){ return {t:t.t, items:by[t.k]}; }), n:lib.length}; }
function hwExText(X, md){ var out = [], H = function(s, l){ out.push(''); out.push(md ? (l===1 ? '# ' : '## ')+s : s.toUpperCase()); };
  out.push(md ? '# '+X.title : X.title); out.push((md ? '_' : '')+'Prepared from the Microsoft IQ demo for '+X.org+(X.date ? ', '+X.date : '')+'. The agents, people and records in the demo are illustrative.'+(md ? '_' : ''));
  if (X.agents.length){ H('Agent blueprint · '+X.agents.length+' agents · '+X.pattern); if (X.why) out.push(X.why);
    X.agents.forEach(function(a){ out.push((md ? '- **'+a.name+'**' : '- '+a.name)+' · '+hwStage(a)+' · '+rtShort(a.runtime)+(a.runtime==='hosted' ? ' ('+(a.framework||'Agent Framework')+')' : '')+' · '+mdName(a.model)+' model');
      out.push('  '+a.role); out.push('  Toolboxes: '+(a.toolboxes||[]).map(tbName).join(', ')+(a.tools && a.tools.length ? ' · Tools: '+a.tools.join('; ') : '')+' · Context: '+(a.iq||[]).map(function(k){ return IQN[k]; }).join(', ')+(a.approval ? ' · Asks a person before acting' : '')); }); }
  if (X.refs.length){ H('References in this demo ('+X.refs.length+')'); X.refs.forEach(function(r){ out.push('- '+(md && r.u ? '['+r.t+']('+r.u+')' : r.t)+(IQN[r.iq] ? ' · '+IQN[r.iq] : '')+(r.u && !md ? '\n  '+r.u : '')+(!r.u ? ' (illustrative, in the demo)' : '')); }); }
  if (X.learn.length){ H('Microsoft Learn ('+X.n+' resources)'); X.learn.forEach(function(g){ out.push(''); out.push(md ? '### '+g.t : g.t); g.items.forEach(function(x){ out.push(md ? '- ['+x.t+']('+x.u+') · '+x.k : '- '+x.t+' ('+x.k+')\n  '+x.u); }); }); }
  return out.join('\n'); }
function hwExHtml(X, frag){ var B = (D.meta.brand||{}).primary || '#0F6CBD', css = 'body{font-family:Segoe UI,Arial,sans-serif;color:#1b1a19;max-width:980px;margin:32px auto;padding:0 20px;line-height:1.45}h1{font-size:24px;margin:0 0 4px;color:'+B+'}h2{font-size:17px;margin:26px 0 8px;border-bottom:2px solid '+B+';padding-bottom:4px}h3{font-size:14px;margin:16px 0 6px;color:#323130}.m{color:#605e5c;font-size:13px}table{border-collapse:collapse;width:100%;font-size:12.5px}th,td{border:1px solid #e1dfdd;padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f2f1}ul{margin:4px 0 0 18px;padding:0}li{margin:3px 0;font-size:13px}a{color:'+B+'}.k{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#605e5c;margin-left:6px}';
  var h = '<h1>'+esc(X.title)+'</h1><p class="m">Prepared from the Microsoft IQ demo for '+esc(X.org)+(X.date ? ', '+esc(X.date) : '')+'. The agents, people and records in the demo are illustrative.</p>';
  if (X.agents.length) h += '<h2>Agent blueprint · '+X.agents.length+' agents · '+esc(X.pattern)+'</h2>'+(X.why ? '<p>'+esc(X.why)+'</p>' : '')+'<table><tr><th>Agent</th><th>Step</th><th>Runtime</th><th>Model</th><th>Toolboxes and tools</th><th>Context</th><th>Asks first</th></tr>'+X.agents.map(function(a){ return '<tr><td><b>'+esc(a.name)+'</b><br><span class="m">'+esc(a.role)+'</span></td><td>'+esc(hwStage(a))+'</td><td>'+esc(rtShort(a.runtime))+(a.runtime==='hosted' ? '<br><span class="m">'+esc(a.framework||'Agent Framework')+'</span>' : '')+'</td><td>'+esc(mdName(a.model))+'</td><td>'+esc((a.toolboxes||[]).map(tbName).join(', '))+'<br><span class="m">'+esc((a.tools||[]).join('; '))+'</span></td><td>'+esc((a.iq||[]).map(function(k){ return IQN[k]; }).join(', '))+'</td><td>'+(a.approval?'Yes':'No')+'</td></tr>'; }).join('')+'</table>';
  if (X.refs.length) h += '<h2>References in this demo ('+X.refs.length+')</h2><ul>'+X.refs.map(function(r){ return '<li>'+(r.u ? '<a href="'+esc(r.u)+'">'+esc(r.t)+'</a>' : esc(r.t)+' <span class="m">(illustrative, in the demo)</span>')+(IQN[r.iq] ? '<span class="k">'+esc(IQN[r.iq])+'</span>' : '')+(r.d ? '<br><span class="m">'+esc(r.d)+'</span>' : '')+'</li>'; }).join('')+'</ul>';
  if (X.learn.length) h += '<h2>Microsoft Learn ('+X.n+' resources)</h2>'+X.learn.map(function(g){ return '<h3>'+esc(g.t)+'</h3><ul>'+g.items.map(function(x){ return '<li><a href="'+esc(x.u)+'">'+esc(x.t)+'</a><span class="k">'+esc(x.k)+'</span>'+(x.d ? '<br><span class="m">'+esc(x.d)+'</span>' : '')+'</li>'; }).join('')+'</ul>'; }).join('');
  return frag ? h : '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>'+esc(X.title)+'</title><style>'+css+'</style></head><body>'+h+'</body></html>'; }
function hwSlug(s){ return String(s||'export').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60); }
function hwDownload(name, mime, text){ window.__hwLastDownload = {name:name, size:text.length}; try { var bl = new Blob([text], {type:mime}), a = document.createElement('a'); a.href = URL.createObjectURL(bl); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 500); } catch(e){} }
function hwMail(X){ var body = hwExText(X, false), subj = X.title, full = body;
  if (encodeURIComponent(body).length > 1700){ igCopy7(full, hwExHtml(X, true), null, 'Copied'); var links = []; X.learn.forEach(function(g){ g.items.forEach(function(x){ if (links.length < 6) links.push('- '+x.t+'\n  '+x.u); }); });
    body = 'The full export ('+(X.n + X.refs.length)+' links'+(X.agents.length ? ' and the agent blueprint' : '')+') is on your clipboard: paste it here.\n\nA few to start with:\n'+links.join('\n'); hwToast('Copied the full export: paste it into the email'); }
  var href = 'mailto:?subject='+encodeURIComponent(subj)+'&body='+encodeURIComponent(body.replace(/\n/g, '\r\n')); window.__hwLastMail = {href:href, length:href.length, full:full.length};
  try { var a = document.createElement('a'); a.href = href; a.style.display = 'none'; document.body.appendChild(a); a.click(); setTimeout(function(){ a.remove(); }, 300); } catch(e){} }
function hwDo(kind, btn){ var X = hwExport();
  if (kind==='copy'){ igCopy7(hwExText(X, false), hwExHtml(X, true), btn, 'Copied'); }
  else if (kind==='html') hwDownload(hwSlug(X.title)+'.html', 'text/html', hwExHtml(X, false));
  else if (kind==='md') hwDownload(hwSlug(X.title)+'.md', 'text/markdown', hwExText(X, true));
  else if (kind==='mail') hwMail(X); }

/* ================= 8. Continuous improvement: a guided walk from traces to the version you ship ================= */
var HW_CI = [
  {k:'overview', n:'', t:'Overview', s:'The loop at a glance'},
  {k:'traces', n:'1', t:'Traces', s:'Every run is recorded', fp:'traces'},
  {k:'insights', n:'2', t:'Insights', s:'What keeps going wrong', fp:'insights'},
  {k:'rubric', n:'3', t:'Rubric evaluators', s:'What good looks like', fp:'evaluation'},
  {k:'evaluation', n:'4', t:'Evaluation', s:'Score every version', fp:'evaluation'},
  {k:'optimize', n:'5', t:'Optimize', s:'Test candidate fixes', fp:'optimize'},
  {k:'validate', n:'6', t:'Validate and ship', s:'Prove it, then promote', fp:'monitor'}];
function hwCiNav(){ var c = $('#archb .ci'); if (!c || c.querySelector('.hw-cin')) return; var hd = c.querySelector('.ci-h');
  var h = '<nav class="hw-cin" role="tablist" aria-label="Walk through continuous improvement">'+HW_CI.map(function(x){ return '<button type="button" role="tab" data-hwci="'+x.k+'" class="'+(HW.ci===x.k?'on':'')+'" aria-selected="'+(HW.ci===x.k)+'">'+(x.n?'<span>'+x.n+'</span>':'<span class="o">'+HW_I.chev+'</span>')+'<b>'+esc(x.t)+'</b><em>'+esc(x.s)+'</em></button>'; }).join('')+'</nav><div class="hw-cip" id="hwcip"></div>';
  if (hd) hd.insertAdjacentHTML('afterend', h); else c.insertAdjacentHTML('afterbegin', h); hwCiShow(HW.ci, true); }
function hwCiFoot(k){ var i = HW_CI.map(function(x){ return x.k; }).indexOf(k), p = HW_CI[i-1], n = HW_CI[i+1], st = HW_CI[i];
  return '<div class="hw-cif">'+(p?'<button type="button" class="btn sm" data-hwci="'+p.k+'">\u2190 '+esc(p.t)+'</button>':'<span></span>')+(st.fp?'<button type="button" class="btn sm" data-hwfp="'+st.fp+'">'+lg('foundry','sm')+' Open '+esc(st.fp.charAt(0).toUpperCase()+st.fp.slice(1))+' in Foundry</button>':'<span></span>')+(n?'<button type="button" class="btn sm primary" data-hwci="'+n.k+'">Next: '+esc(n.t)+' \u2192</button>':'<span></span>')+'</div>'; }
function hwCiLearn(list){ return '<div class="hw-cil2">'+list.map(function(x){ return typeof igpLearn==='function' ? igpLearn(x[0], x[1]) : ''; }).join('')+'</div>'; }
function hwCiPanel(k){ var L = IG.loop||{}, a = agent(D.optimizer.agentId)||AG[0], O = D.optimizer||{}, ds = O.dataset||{}, an = esc(a.name), RB = (IG.rubrics||{}), R = (RB.items||[]).filter(function(r){ return r.featured; })[0] || (RB.items||[])[0];
  var bw = typeof igBW==='function' ? igBW() : {b:{score:0}, w:{score:0}};
  if (k==='traces'){ var rows = ((L.traces||{}).rows||[]).slice(0, 5);
    return '<div class="hw-cig"><div class="hw-cit2"><h4>Every run leaves a trace</h4><p>Tracing records each run of the '+an+': every model call, tool call and handoff, with timing and tokens. Experts and users rate runs and say what the agent should have done; annotated traces become evaluation datasets.</p><ul><li>One trace per run, kept for review</li><li>Annotations and user feedback on the same trace</li><li>Agents built outside Foundry can send traces too</li></ul>'+hwCiLearn([['Agent tracing in Foundry','Agent tracing'],['Annotate traces with human feedback','Annotations'],['Convert agent traces into evaluation datasets','Traces to datasets']])+'</div>'+
      '<div class="hw-civ"><div class="hw-cvt">Traces · '+an+'</div><table class="hw-ctab"><thead><tr><th>Trace</th><th>Request</th><th>Duration</th><th>Feedback</th><th>Annotation</th></tr></thead><tbody>'+rows.map(function(r){ return '<tr><td><code>'+esc(r.id||'')+'</code></td><td>'+esc(r.req||'')+'</td><td>'+esc(r.dur||'')+'</td><td>'+(r.fb==='down'?'<span class="hw-fb dn">\u2193</span>':(r.fb==='up'?'<span class="hw-fb up">\u2191</span>':'—'))+'</td><td>'+esc(r.ann||'')+'</td></tr>'; }).join('')+'</tbody></table></div></div>'; }
  if (k==='insights'){ var I = L.insights||{}, tr = I.trend||[], mx = Math.max.apply(null, [1].concat(tr)), st = (I.stats||[]).slice(0, 4), cl = (I.items || I.clusters || []).slice(0, 4);
    return '<div class="hw-cig"><div class="hw-cit2"><h4>Insights: what keeps going wrong</h4><p>Insights scans production traces, groups the problems that keep coming back, shows the evidence and points to the likely cause, so the team fixes what affects the most '+esc(RN())+'s first. An insight can go straight to the Agent Optimizer as a fix to test.</p>'+hwCiLearn([['Find recurring issues with insights','Insights'],['Fix insights with agent optimizer','Fix an insight']])+'</div>'+
      '<div class="hw-civ"><div class="hw-cvt">'+esc(I.trendTitle||'Runs with a recurring problem, per day')+'</div><div class="hw-spark">'+tr.map(function(v, i){ return '<i style="height:'+Math.max(6, Math.round(v/mx*100))+'%;--i:'+i+'"></i>'; }).join('')+'</div>'+
      (st.length?'<div class="hw-cis">'+st.map(function(s){ return '<div><b>'+esc(s.v)+'</b><span>'+esc(s.l)+'</span></div>'; }).join('')+'</div>':'')+
      (cl.length?'<ol class="hw-cic">'+cl.map(function(c){ return '<li'+(c.send?' class="hot"':'')+'><b>'+esc(c.title||c.t||'')+'</b><em>'+esc(c.share||'')+'</em><span>'+esc(c.cause ? 'Likely cause: '+c.cause : (c.evidence||''))+'</span>'+(c.send?'<i>Sent to the Agent Optimizer</i>':'')+'</li>'; }).join('')+'</ol>':'')+'</div></div>'; }
  if (k==='rubric'){ var st0 = typeof igRubState==='function' ? igRubState() : null, rid = st0 ? (st0.sel || (R||{}).id) : null, R0 = st0 && rid ? st0.R[rid] : R, bool = R0 && R0.scoring==='boolean';
    var s6 = R0 && !bool && typeof igRubScore==='function' ? igRubScore(R0, 's6') : null, s7 = R0 && !bool && typeof igRubScore==='function' ? igRubScore(R0, 's7') : null, dn = ((R0||{}).dims||[]).length;
    var pills = (RB.items||[]).map(function(r){ return '<button type="button" class="cr-p'+(r.id===rid?' on':'')+'" data-hwrb="'+esc(r.id)+'"><b>'+esc(r.name)+'</b><em>'+esc(r.scoring==='boolean' ? 'Pass or fail' : (r.category||'Quality'))+'</em></button>'; }).join('');
    return '<div class="hw-rbw1"><div class="hw-rbe"><h4>A rubric is what good looks like, written down</h4><p>A rubric evaluator turns expert judgement into a score an LLM judge can apply to every run. It names the <b>dimensions</b> that matter for this job, each with a <b>weight from 1 to 10</b>. The judge'+(R0 && R0.judge ? ' ('+esc(mdName(R0.judge))+' model)' : '')+' rates each dimension from <b>1 to 5</b>; the overall score is the <b>weighted average, normalized to 0 to 1</b>, and a run passes at <b>'+esc((R0 && R0.threshold!=null) ? R0.threshold : 0.5)+'</b> or above. Pass-or-fail rubrics check items instead and have no weights.</p>'+
      '<div class="hw-rbf"><div><span>1</span><b>Expert notes</b><em>Annotated runs show what the agent should have done.</em></div><i>\u2192</i><div><span>2</span><b>Dimensions and weights</b><em>The most decisive dimension gets 8 to 10; the rest 1 to 6.</em></div><i>\u2192</i><div><span>3</span><b>Judge scores 1 to 5</b><em>Every dimension, on every run of the golden dataset.</em></div><i>\u2192</i><div><span>4</span><b>One score, 0 to 1</b><em>The weighted average decides pass or fail. Change a weight below and the scores follow.</em></div></div>'+
      hwCiLearn([['Rubric evaluators','Rubric evaluators'],['Curate golden datasets','Golden datasets'],['Agent evaluators','Agent evaluators']])+'</div>'+
      (pills ? '<div class="cr-ps hw-rbp">'+pills+'</div>' : '')+'<div class="hw-rbed">'+(rid && typeof igRubHTML==='function' ? igRubHTML(rid, 'hw') : '')+'</div></div>'; }
  if (k==='evaluation'){ var EV = ((L.evaluation||{}).evaluators||[]).slice(0, 6);
    return '<div class="hw-cig"><div class="hw-cit2"><h4>Evaluation: score every version the same way</h4><p>Evaluators, built-in and rubric-based, run on the golden dataset'+(ds.cases ? ' of '+esc(ds.cases)+' '+esc(RN())+'s' : '')+(ds.from ? ' ('+esc(ds.from)+')' : '')+' for every candidate. Continuous evaluation keeps scoring live runs, and red-team scans check safety on a schedule.</p>'+hwCiLearn([['Evaluation in Microsoft Foundry','Evaluation'],['Agent evaluators','Agent evaluators'],['Set up continuous and scheduled evaluation','Continuous evaluation']])+'</div>'+
      '<div class="hw-civ"><div class="hw-cvt">Evaluators on '+an+'</div><div class="hw-evl">'+EV.map(function(e){ var s = +e.score; return '<div class="hw-evr"><b>'+esc(e.name||e.id)+'</b><em>'+esc(e.kind||'')+'</em><span class="hw-evb"><i style="width:'+(isFinite(s) ? Math.round(s*100) : 0)+'%"></i></span><span class="hw-evs">'+(isFinite(s) ? s.toFixed(2) : esc(e.score||''))+'</span><p>'+esc(e.desc||'')+'</p></div>'; }).join('')+'</div></div></div>'; }
  if (k==='optimize'){ var Cn = (O.candidates||[]), mxc = Math.max.apply(null, [1].concat(Cn.map(function(c){ return +c.cost||0; })));
    return '<div class="hw-cig"><div class="hw-cit2"><h4>The Agent Optimizer tests candidate fixes</h4><p>It proposes changes to the instructions, the skills or the model, runs every candidate against the same evaluators and recommends the strongest. Skills come first, then configuration; training is the last step, not the first. Nothing ships until you promote it.</p>'+hwCiLearn([['Agent optimizer in Foundry Agent Service','Agent Optimizer'],['Optimize skills in Microsoft Foundry','Skill optimization'],['What is model router?','Model router']])+'<button type="button" class="btn sm primary" data-hwa="opt">'+lg('foundry','sm')+' Run it in the Agent Optimizer</button></div>'+
      '<div class="hw-civ"><div class="hw-cvt">Candidates for '+an+' · quality score and relative cost per 1,000 runs (illustrative units)</div><div class="hw-cnh"><span>Candidate</span><span>Quality</span><span>Cost</span></div><div class="hw-cnl">'+Cn.map(function(c, i){ var s = +c.score||0; return '<div class="hw-cnr'+(c.winner?' win':'')+'" style="--i:'+i+'"><div><b>'+esc(c.name||c.id)+'</b><em>'+esc(c.change||'')+'</em></div><span class="hw-cnb q"><i style="width:'+Math.round(s*100)+'%"></i><small>'+s.toFixed(2)+'</small></span><span class="hw-cnb c"><i style="width:'+Math.round((+c.cost||0)/mxc*100)+'%"></i><small>'+Math.round(+c.cost||0)+'</small></span>'+(c.winner?'<span class="hw-win">Recommended</span>':'')+'</div>'; }).join('')+'</div></div></div>'; }
  if (k==='validate'){ var Mo = L.monitor||{}, tl = (Mo.tiles||[]).slice(0, 4);
    return '<div class="hw-cig"><div class="hw-cit2"><h4>Validate, ship, keep watching</h4><p>Statistical tests show whether a difference is real or noise; release gates in GitHub Actions or Azure DevOps block any version below the bar; continuous evaluation and monitoring keep watching live runs. The version you ship becomes the new baseline, and every version is kept so you can roll back.</p>'+hwCiLearn([['Run an evaluation in GitHub Actions','Release gates'],['Monitor agents with the Agent Monitoring Dashboard','Monitoring']])+'</div>'+
      '<div class="hw-civ"><div class="hw-cvt">'+an+' · version '+esc(L.version||'6')+' \u2192 '+esc(L.nextVersion||'7')+'</div>'+(Mo.significance?'<p class="hw-vl ok">'+HW_I.check+esc(Mo.significance)+'</p>':'')+(Mo.gate?'<p class="hw-vl">'+HW_I.shield+esc(Mo.gate)+'</p>':'')+
      (tl.length?'<div class="hw-cis hw-mt">'+tl.map(function(t){ return '<div><span>'+esc(t.l||'')+'</span><b><s>'+esc(t.v||'')+'</s> \u2192 '+esc(t.after||t.v||'')+'</b><em>'+esc(t.noteAfter||t.note||'')+'</em></div>'; }).join('')+'</div>':'')+'</div></div>'; }
  return ''; }
function hwCiShow(k, quiet){ HW.ci = k; var c = $('#archb .ci'); if (!c) return; c.classList.toggle('hw-step', k!=='overview'); c.setAttribute('data-hwci', k);
  $$('.hw-cin [data-hwci]', c).forEach(function(b){ var on = b.getAttribute('data-hwci')===k; b.classList.toggle('on', on); b.setAttribute('aria-selected', String(on)); });
  var p = $('#hwcip'); if (p) p.innerHTML = k==='overview' ? '' : hwCiPanel(k) + hwCiFoot(k);
  if (p && typeof igBind==='function') igBind(p);
  if (!quiet){ var b = $('#archb'), n = c.querySelector('.hw-cin'); if (b && n) b.scrollTop = Math.max(0, n.offsetTop - 8); } }

/* ================= 9. Microsoft Agent 365 in detail, on the Microsoft IQ tab ================= */
function hwWriters(){ return AG.filter(function(a){ return hwNeedsAp(a); }); }
function hwA365HTML(){ var n = AG.length, cs = AG.filter(function(a){ return a.runtime==='copilot-studio'; }), fo = AG.filter(function(a){ return a.runtime!=='copilot-studio'; }), team = hwTeam(), P = D.meta.persona||{}, who = xFirst(P.name||'the approver');
  var ch = (D.architecture.channels||[]).slice(0, 4), W = hwWriters(), tbs = (D.architecture.toolboxes||[]).map(function(t){ return t.name; }), labels = (((D.m365||{}).labels)||[]).map(function(l){ return l.name; }).filter(Boolean);
  var V = null; try { V = typeof computeValue==='function' ? computeValue((D.impact.value||{}).defaultScenario||'expected') : null; } catch(e){ V = null; }
  var hrs = V && V.hours ? Math.round(V.hours/10)*10 : null, G = SC.guardrail||{}, A3 = (D.architecture.agent365||[]);
  var plat = function(a){ return a.runtime==='copilot-studio' ? 'Copilot Studio' : 'Microsoft Foundry · '+(a.runtime==='hosted' ? 'hosted' : 'prompt'); };
  var lk = function(t, l){ return typeof igpLearn==='function' ? igpLearn(t, l) : ''; };
  var reg = '<div class="hw-a3r"><div class="hw-a3rh"><span class="hw-a3bc">Microsoft 365 admin center</span><span>Agents</span><span>All agents</span><b>Registry</b><em>Simulated view</em></div>'+
    '<div class="hw-a3k">'+[['Total agents', n, ''], ['Agents at risk', 0, 'ok'], ['Agents without owners', 0, 'ok'], ['Unmanaged agents', 0, 'ok']].map(function(x){ return '<div class="'+x[2]+'"><span>'+esc(x[0])+'</span><b>'+x[1]+'</b></div>'; }).join('')+'</div>'+
    '<table class="hw-a3t"><thead><tr><th>Agent</th><th>Platform</th><th>Owner</th><th>Data and tools</th><th>Status</th></tr></thead><tbody>'+AG.map(function(a){ var where = a.runtime==='copilot-studio' ? (ch.filter(function(c){ return /teams/i.test(c); })[0] || ch[0] || 'Microsoft Teams') : (ch[0]||'Microsoft Copilot');
      return '<tr><td><div class="hw-a3a"><span class="hw-av sm" style="background:'+(RTC[a.runtime]||'#605e5c')+'">'+esc(initials(a.name))+'</span><div><b>'+esc(a.name)+'</b><small>'+esc(hwStage(a))+' \u00b7 in '+esc(where)+'</small></div></div></td><td>'+esc(plat(a))+'</td><td>'+esc(team)+'</td><td>'+(a.toolboxes||[]).map(function(t){ return '<span class="tbx">'+esc(tbName(t))+'</span>'; }).join(' ')+'</td><td><span class="hw-ok2">Available</span>'+(hwNeedsAp(a)?'<span class="hw-ap">Writes with approval</span>':'')+'</td></tr>'; }).join('')+'</tbody></table></div>';  var map = hwA365Map(fo, cs);
  var pil = [
    {k:'man', ic:HW_I.reg, t:'Management', d:'See and run every agent from one place: the registry lists agents from Microsoft, partners and your own teams, with their owner, usage and risk; Agent Map groups them by the platform they were built on and shows how they connect.',
     here:[n+' agents in the registry: '+fo.length+' built in Microsoft Foundry'+(cs.length ? ' and '+cs.length+' in Copilot Studio' : '')+', side by side with every other agent in '+(D.meta.customerShort||D.meta.customer)+'.', 'Agent Map shows the '+((D.workflow||{}).edges||[]).filter(function(e){ return e.kind==='a2a' || e.kind==='handoff'; }).length+' agent-to-agent handoffs of this team, so ownerless or risky agents stand out.', 'Agents built on other platforms can be brought in through connected platforms, without changing their code.'],
     learn:[['Agent Registry in Microsoft 365 admin center','Agent Registry'],['Use Agent Map','Agent Map'],['Connected platforms','Connected platforms']]},
    {k:'gov', ic:HW_I.gov, t:'Governance', d:'Every agent has an owner, only the access it needs and a record of what it does. Agents are reviewed and approved before they are published, a standard policy template applies to each new agent, and Microsoft Purview keeps a record of agent activity for audits.',
     here:['Each agent is owned by '+team+'; if an owner leaves, the agent shows up to be reassigned.', 'Each agent reaches only its toolboxes: '+(tbs.join(' and ')||'its toolboxes')+', so access stays scoped to this job.', (W.length ? W.map(function(a){ return a.name; }).join(' and ')+' change records only after '+who+'\u2019s approval, and Purview audit records the approval and every action receipt.' : 'No agent changes a record without '+who+'\u2019s approval; Purview audit keeps the record.')],
     learn:[['Understand agent details in Microsoft 365 admin center','Agent details'],['Policy templates','Policy templates']]},
    {k:'sec', ic:HW_I.shield, t:'Security', d:'Find risky agents, control what they can do and keep them protected. The registry brings risk signals from Microsoft Defender, Microsoft Entra and Microsoft Purview together; a risky agent can be blocked right away while the security team investigates.',
     here:['Every agent has its own Microsoft Entra Agent ID, with Conditional Access and access packages scoped to it.', (labels.length ? 'Microsoft Purview keeps the '+labels.slice(0, 3).join(', ')+' labels on what agents read and write, and stops oversharing.' : 'Microsoft Purview keeps sensitivity labels on what agents read and write, and stops oversharing.'), (G.title ? 'Microsoft Defender and the guardrails watch every run; in this demo: '+String(G.title).replace(/\.$/, '')+'.' : 'Microsoft Defender watches for threats and blocks unsafe activity at runtime.')],
     learn:[['How does Microsoft Entra support Agent 365','Entra and Agent 365'],['Use Microsoft Purview to manage data security','Purview and Agent 365'],['Enable security for AI agents using Microsoft Defender','Defender for AI agents']]},
    {k:'val', ic:HW_I.coin, t:'Business value', d:'See what you spend on AI and what you get back. The Agent overview shows how many people use agents and how many hours agents run; cost management shows Copilot Credits by user, group, agent and service, with spending limits.',
     here:[(hrs ? 'This team returns about '+hrs.toLocaleString()+' hours a year in the expected estimate; the Agent overview tracks the real number once it runs.' : 'The Agent overview tracks usage and the hours these agents run once they are live.'), 'Copilot Credits for these agents can be followed per agent and per group, with a spending limit for '+team+'.', 'Usage, sessions and exceptions per agent show where to invest next.'],
     learn:[['Agent overview in Microsoft 365 admin center','Agent overview'],['Usage-based billing and cost management','Copilot Credits'],['Microsoft Agent 365: the control plane','Agent 365 product page']]}];
  var pol = ['Purview audit enabled', 'Sensitive information detection in AI interactions', 'Identity protection for agent identities', 'Real-time protection and investigation', 'Lifecycle management for Entra Agent IDs', 'Agent access insights for sites and files'];
  var h = '<details class="hw-a365" id="hwa365" data-arch="a365" data-tour="agent365"'+NEWA+'><summary><span class="hw-a3i">'+HW_I.shield+'</span><span class="hw-a3s"><b>Microsoft Agent 365 alongside · the control plane for these '+n+' agents</b><span>Manage, govern and secure every agent in this scenario alongside your people, in the admin tools you already use: the Microsoft 365 admin center, Microsoft Entra, Microsoft Purview and Microsoft Defender.</span></span>'+
    '<span class="hw-a3c"><span>'+n+' registered</span><span>'+n+' owned</span><span class="ok">0 at risk</span></span><i>Show Agent 365 in detail</i></summary><div class="hw-a3b">'+
    (A3.length ? '<div class="hw-a3l">'+A3.map(function(x){ return '<span>'+HW_I.check+esc(x)+'</span>'; }).join('')+'</div>' : '')+
    '<div class="hw-a3g">'+reg+map+'</div>'+
    '<div class="hw-a3p">'+pil.map(function(p, i){ return '<div class="hw-a3pc '+p.k+'" style="--i:'+i+'"><div class="hw-a3ph"><span>'+p.ic+'</span><b>'+esc(p.t)+'</b></div><p>'+esc(p.d)+'</p><em>In this scenario</em><ul>'+p.here.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul><div class="hw-a3pl">'+p.learn.map(function(l){ return lk(l[0], l[1]); }).join('')+'</div></div>'; }).join('')+'</div>'+
    '<div class="hw-a3x"><div><em>Policy template applied when each agent is activated</em><div class="hw-a3pt">'+pol.map(function(x){ return '<span>'+HW_I.check+esc(x)+'</span>'; }).join('')+'</div><p>Custom policies from Microsoft Entra add Conditional Access, access packages and custom security attributes for the agents that need them'+(W.length ? ', such as '+esc(W.map(function(a){ return a.name; }).join(' and ')) : '')+'.</p></div>'+
    '<div><em>What an admin can do in one step</em><div class="hw-a3pt">'+['Assign a new owner', 'Block a risky agent', 'Unblock', 'Install for a group', 'Pin for users'].map(function(x){ return '<span class="act">'+esc(x)+'</span>'; }).join('')+'</div><p>Actions taken in Agent Map show in the registry too. Blocking removes the agent from everyone who installed it.</p></div></div>'+
    '<p class="hw-a3n">Conceptual view of a simulated experience: the registry, the map and the counts are illustrative. '+lk('Microsoft Agent 365 overview', 'Microsoft Agent 365 on Microsoft Learn')+'</p></div></details>';
  return h; }
function hwA365Map(fo, cs){ var all = fo.concat(cs), Wd = 430, cl = cs.length ? [{t:'Microsoft Foundry', A:fo, x:12, w:250}, {t:'Copilot Studio', A:cs, x:274, w:144}] : [{t:'Microsoft Foundry', A:fo, x:12, w:406}], pos = {}, sp = 112, gy = 68, top = 52;
  cl.forEach(function(c){ c.cols = Math.max(1, Math.min(c.A.length, Math.floor((c.w-16)/sp))); c.rows = Math.max(1, Math.ceil(c.A.length/c.cols)); });
  var rmax = Math.max.apply(null, cl.map(function(c){ return c.rows; })), Hd = Math.max(200, top + rmax*gy + 22);
  cl.forEach(function(c){ var k = c.A.length, y0 = top + (rmax - c.rows)*gy/2 + 24; c.A.forEach(function(a, i){ var r = Math.floor(i/c.cols), cc = i % c.cols, inRow = Math.min(c.cols, k - r*c.cols); pos[a.id] = {x:c.x + c.w/2 + (cc - (inRow-1)/2)*Math.min(sp, (c.w-16)/Math.max(1, inRow)), y:y0 + r*gy}; }); });  var E = ((D.workflow||{}).edges||[]).filter(function(e){ return pos[e.from] && pos[e.to] && e.from!==e.to; }).slice(0, 14);
  var svg = '<svg viewBox="0 0 '+Wd+' '+Hd+'" class="hw-a3ms" role="img" aria-label="Agent Map of this team">'+cl.map(function(c){ return '<rect x="'+c.x+'" y="26" width="'+c.w+'" height="'+(Hd-34)+'" rx="14" class="hw-a3cl"/><text x="'+(c.x+12)+'" y="44" class="hw-a3ct">'+esc(c.t)+' · '+c.A.length+'</text>'; }).join('')+
    E.map(function(e, i){ var a = pos[e.from], b = pos[e.to], mx = (a.x+b.x)/2, my = Math.min(a.y, b.y) - 18; return '<path d="M'+a.x.toFixed(1)+' '+a.y.toFixed(1)+' Q'+mx.toFixed(1)+' '+my.toFixed(1)+' '+b.x.toFixed(1)+' '+b.y.toFixed(1)+'" pathLength="1" class="hw-a3e" style="--i:'+i+'"/>'; }).join('')+
    all.map(function(a, i){ var p = pos[a.id]; return '<g class="hw-a3n2" style="--i:'+i+'"><circle cx="'+p.x.toFixed(1)+'" cy="'+p.y.toFixed(1)+'" r="17" style="fill:'+(RTC[a.runtime]||'#605e5c')+'"/><text x="'+p.x.toFixed(1)+'" y="'+(p.y+4).toFixed(1)+'" text-anchor="middle" class="hw-a3nt">'+esc(initials(a.name))+'</text><text x="'+p.x.toFixed(1)+'" y="'+(p.y+30).toFixed(1)+'" text-anchor="middle" class="hw-a3nl">'+esc(a.name.length>19 ? a.name.slice(0, 18)+'\u2026' : a.name)+'</text></g>'; }).join('')+'</svg>';
  return '<div class="hw-a3m"><div class="hw-a3rh"><span class="hw-a3bc">Agent Map</span><b>Grouped by platform</b><em>'+E.length+' connections</em></div>'+svg+'<p>Agents cluster by the platform they were built on; lines are the handoffs between them. Filters slice the map by status, publisher, platform, channel or usage.</p></div>'; }
/* Agent 365 is one collapsed section under the platform picture: the open side box is folded into it, the platform takes the full width,
   and Play the request lights the collapsed section (data-arch="a365") without opening it */
function hwA365Ensure(){ if (S.archTab!=='platform') return; var root = $('#archb'); if (!root || root.querySelector('#hwa365')) return; var pl = root.querySelector('.platform'); if (!pl) return;
  var side = root.querySelector('.archw > .a365'); if (side) side.remove(); var aw = root.querySelector('.archw'); if (aw) aw.classList.add('hw-a3one');
  pl.insertAdjacentHTML('afterend', hwA365HTML());
  var d = $('#hwa365'); if (d) d.addEventListener('toggle', function(){ d.classList.toggle('drawn', d.open); }); }

/* ================= events ================= */
function hwBind(){ if (HW.bound) return; HW.bound = true;
  document.addEventListener('keydown', function(e){ if (S.tour<0 || (e.key!=='ArrowRight' && e.key!=='ArrowLeft')) return; if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    e.preventDefault(); e.stopImmediatePropagation(); var t = TT[S.tour]; if (e.key==='ArrowRight'){ if (t && t.choice) return; hwTourGo(hwTourNext()); } else hwTourGo(hwTourPrev()); }, true);
  document.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('#impb [data-hwim]') : null; if (!t) return; e.preventDefault(); HW.impMode = t.getAttribute('data-hwim'); hwImpDraw(); });
  window.addEventListener('resize', function(){ clearTimeout(HW.imR); HW.imR = setTimeout(function(){ var im = $('#impact'); if (im && im.classList.contains('on') && $('#hwibb')) hwImpDraw(); }, 160); });
  window.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('button.lxp[data-lxu]') : null; if (!t) return; e.preventDefault(); e.stopPropagation();
    var u = t.getAttribute('data-lxu'), was = hwIn(u); hwSetIn(u, true); hwSync(); hwToast(was ? 'Already in your export' : 'Added to your export'); }, true);
  document.addEventListener('change', function(e){ var t = e.target; if (!t || !t.matches) return;
    if (t.matches('input[data-hwu]')){ hwSetIn(t.getAttribute('data-hwu'), t.checked); hwSync(); return; }
    if (t.matches('input[data-hwg]')){ var g = t.getAttribute('data-hwg'), on = t.checked, sc = t.getAttribute('data-scope')==='cart' ? null : t.closest('.hw-lx');
      var L = sc ? $$('.hw-lg[data-g="'+g+'"] input[data-hwu]', sc).map(function(c){ return c.getAttribute('data-hwu'); }) : hwLib().filter(function(x){ return x.topic===g; }).map(function(x){ return x.u; });
      L.forEach(function(u){ hwSetIn(u, on); }); hwSync(); return; }
    if (t.matches('input[data-hwr]')){ hwRefSet(t.getAttribute('data-hwr'), t.checked); hwSync(); return; }
    if (t.matches('input[data-hwrall]')){ hwRefs().forEach(function(r){ hwRefSet(r.id, t.checked); }); hwSync(); return; }
    if (t.matches('input[data-hwlall]')){ hwLib().forEach(function(x){ hwSetIn(x.u, t.checked); }); hwSync(); return; }
    if (t.matches('input[data-hwbp]')){ hwCart().bp = t.checked; hwSync(); return; }
    if (t.closest && t.closest('.hw-bpf')) hwBpRead(t.closest('.hw-bpa')); });
  document.addEventListener('input', function(e){ var t = e.target; if (t && t.closest && t.closest('.hw-bpf') && /INPUT|TEXTAREA/.test(t.tagName) && t.type!=='checkbox'){ clearTimeout(HW.bpT); var row = t.closest('.hw-bpa'); HW.bpT = setTimeout(function(){ hwBpRead(row); }, 250); } });
  document.addEventListener('click', function(e){ var t = e.target && e.target.closest ? e.target.closest('[data-hwa],[data-hwe],[data-hwbv],[data-hwf],[data-hwci],[data-hwfp],[data-hwx],[data-hwkg],[data-hwkt],[data-hwrb],.hw-kgtn') : null; if (!t) return;
    if (t.hasAttribute('data-hwrb')){ e.preventDefault(); var rs = igRubState(), rid = t.getAttribute('data-hwrb'); rs.sel = rid; hwCiShow('rubric', true);
      $$('#archb .ci-rub [data-rbsel]').forEach(function(p){ p.classList.toggle('on', p.getAttribute('data-rbsel')===rid); }); var cb = $('#archb .ci-rub .cr-b'); if (cb) cb.innerHTML = igRubHTML(rid, 'ci'); return; }
    if (t.hasAttribute('data-hwkg')){ e.preventDefault(); hwKgMode(t.getAttribute('data-hwkg')); return; }
    if (t.hasAttribute('data-hwkt')){ e.preventDefault(); hwKgPick(+t.getAttribute('data-hwkt')); return; }
    if (t.classList && t.classList.contains('hw-kgtn')){ e.preventDefault(); hwKgPick(+t.getAttribute('data-ti')); return; }
    if (t.hasAttribute('data-hwx')){ e.preventDefault(); hwDo(t.getAttribute('data-hwx'), t); return; }
    if (t.hasAttribute('data-hwe')){ e.preventDefault(); hwBpToggle(t.getAttribute('data-hwe')); return; }
    if (t.hasAttribute('data-hwbv')){ e.preventDefault(); HW.bpView = t.getAttribute('data-hwbv'); var r = $('#hwbp'); if (r){ $$('[data-hwbv]', r).forEach(function(b){ b.classList.toggle('on', b===t); }); r.querySelector('.hw-bpl').hidden = HW.bpView!=='edit'; r.querySelector('.hw-bptab').hidden = HW.bpView!=='table'; } return; }
    if (t.hasAttribute('data-hwf')){ e.preventDefault(); var sec = t.closest('.hw-lx'), f = t.getAttribute('data-hwf'); $$('[data-hwf]', sec).forEach(function(b){ b.classList.toggle('on', b===t); }); $$('.hw-lg', sec).forEach(function(g){ g.hidden = f!=='all' && g.getAttribute('data-g')!==f; }); return; }
    if (t.hasAttribute('data-hwci')){ e.preventDefault(); hwCiShow(t.getAttribute('data-hwci')); return; }
    if (t.hasAttribute('data-hwfp')){ e.preventDefault(); var fp = t.getAttribute('data-hwfp'); IGX.pt = fp; hideAll(); openOpt(); if (typeof igPortal==='function') igPortal(fp); return; }
    var a = t.getAttribute('data-hwa'); if (!a) return; e.preventDefault();
    if (a==='cart') hwCartOpen(); else if (a==='close') hwCartClose();
    else if (a==='fqplay') hwFqPlay();
    else if (a==='fit'){ HW.fit = !HW.fit; hwLandFit(); }
    else if (a==='today'){ var td = t.closest('.hw-today'); hwToday(!(td && td.classList.contains('open'))); }
    else if (a==='ct'){ var ct = t.closest('.hw-ct'); if (ct) ct.classList.toggle('open'); }
    else if (a==='editbp'){ hwCartClose(); hideAll(); openArch('harness'); setTimeout(function(){ var d = $('#hwbp'); if (d){ d.open = true; var b = $('#archb'); if (b) b.scrollTop = Math.max(0, d.offsetTop - 12); } }, 120); }
    else if (a==='bpall'){ var rows = $$('#hwbp .hw-bpa'), open = rows.some(function(r){ return !r.classList.contains('open'); }); rows.forEach(function(r){ hwBpToggle(r.getAttribute('data-a'), open); }); t.textContent = open ? 'Collapse all' : 'Expand all'; }
    else if (a==='bpreset'){ HW.bp = {}; hwSave('bp', {}); var d2 = $('#hwbp'); if (d2){ var tmp = document.createElement('div'), op = d2.open; tmp.innerHTML = hwBpHTML(); d2.parentNode.replaceChild(tmp.firstChild, d2); if (op) $('#hwbp').open = true; } if (HW.cartOpen) hwCartRender(); hwToast('Blueprint edits cleared'); }
    else if (a==='bpone'){ var id = t.getAttribute('data-id'), E = hwBp(); delete E[id]; hwSave('bp', E); hwBpToggle(id, false); hwBpRefresh(id); hwBpToggle(id, true); }
    else if (a==='bpcopy') hwBpCopy(t);
    else if (a==='a365'){ var d3 = $('#hwa365'); if (d3){ d3.open = true; d3.classList.add('drawn'); var b3 = $('#archb'); if (b3) b3.scrollTop = Math.max(0, d3.offsetTop - 10); } }
    else if (a==='opt'){ hideAll(); openOpt(); if (typeof igPortal==='function') igPortal('optimize'); } });
  var kgOver = function(e){ var t = e.target && e.target.closest ? e.target.closest('[data-hwkt], .hw-kgtn') : null; if (!t) return; hwKgHover(t.hasAttribute('data-hwkt') ? +t.getAttribute('data-hwkt') : +t.getAttribute('data-ti')); };
  var kgOut = function(e){ var t = e.target && e.target.closest ? e.target.closest('[data-hwkt], .hw-kgtn') : null; if (!t) return; var to = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest('[data-hwkt], .hw-kgtn') : null; if (!to) hwKgHover(HW.kgSel==null ? null : HW.kgSel); };
  document.addEventListener('mouseover', kgOver); document.addEventListener('mouseout', kgOut); document.addEventListener('focusin', kgOver); document.addEventListener('focusout', kgOut);
  document.addEventListener('keydown', function(e){ var t = e.target; if ((e.key==='Enter' || e.key===' ') && t && t.classList && t.classList.contains('hw-kgtn')){ e.preventDefault(); e.stopPropagation(); hwKgPick(+t.getAttribute('data-ti')); } });
  document.addEventListener('toggle', function(e){ var d = e.target; if (d && d.classList && d.classList.contains('hw-lxd')){ var s = d.closest('.hw-lx'); if (s) HW.lxOpen[s.getAttribute('data-lx')] = d.open; } }, true);
  document.addEventListener('keydown', function(e){ if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return; if (e.target && e.target.isContentEditable) return; if (e.ctrlKey || e.metaKey || e.altKey) return; var k = (e.key||'').toLowerCase();
    if (k==='escape' && HW.cartOpen){ e.preventDefault(); e.stopImmediatePropagation(); hwCartClose(); return; }
    // Escape steps back one level: full window first, then (on the next press) How it works itself
    if (k==='escape' && HW.full && hwArchOn() && S.tour<0 && openModals[openModals.length-1]==='arch' && !$('#igkb') && !$('#pgfv.on')){ e.preventDefault(); e.stopImmediatePropagation(); hwFull(false); return; }
    if (!hwArchOn()) return; if (k==='f'){ e.preventDefault(); hwFull(!HW.full); } else if (k==='e'){ e.preventDefault(); if (HW.cartOpen) hwCartClose(); else hwCartOpen(); } }, true); }

/* ================= Console: the chat waits while the agents work, then opens by itself ================= */
var HW_CHAT = '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4.5h12a1.5 1.5 0 011.5 1.5v6.5a1.5 1.5 0 01-1.5 1.5H9l-3.5 3v-3H4a1.5 1.5 0 01-1.5-1.5V6A1.5 1.5 0 014 4.5z"/><path d="M6.5 8.5h7M6.5 11h4.5"/></svg>';
function hwChatOv(){ HW.chatOv = HW.chatOv || {}; return HW.chatOv; }
function hwChatOpen(){ var o = hwChatOv()[S.selected]; if (o===true || o===false) return o; var run = R(); return !!(run && (run.done || run.stopped)); }
function hwChatRail(){ var c = $('#chat'); if (!c || $('#hwrail')) return; c.insertAdjacentHTML('beforebegin', '<button type="button" class="hw-rail" id="hwrail" aria-label="Open the chat with the agents" title="The chat opens by itself when the agents finish. Select to open it now.">'+
    '<span class="hw-rli">'+HW_CHAT+'</span><span class="hw-rlt">Ask the agents</span><span class="hw-rls" aria-hidden="true"></span><i class="hw-rld" hidden></i></button>');
  $('#hwrail').onclick = function(){ hwChatOv()[S.selected] = true; hwChatApply(); setTimeout(function(){ var i = $('#chat input, #chat textarea'); if (i) i.focus({preventScroll:true}); }, 420); }; }
function hwChatHead(){ var h = $('#wshead'), src = $('#wsSrc'); if (!h || !src || $('#wsChat')) return;
  src.insertAdjacentHTML('beforebegin', '<button class="btn sm hw-wsc" id="wsChat" aria-pressed="false" title="Show or hide the chat with the agents">'+HW_CHAT+'<span>Chat</span></button>');
  $('#wsChat').onclick = function(){ hwChatOv()[S.selected] = !hwChatOpen(); hwChatApply(); }; }
function hwChatApply(quiet){ var b = $('#ws .wsbody'); if (!b) return; hwChatRail(); hwChatHead(); var open = hwChatOpen(), was = !b.classList.contains('chat-min'), run = R();
  b.classList.toggle('chat-min', !open);
  var c = $('#chat'); if (open && !was && !quiet && c){ c.classList.remove('hw-chin'); void c.offsetWidth; c.classList.add('hw-chin'); }
  if (open) HW.chatNew = 0;
  var t = $('#wsChat'); if (t){ t.setAttribute('aria-pressed', String(open)); t.lastChild.textContent = open ? 'Hide chat' : 'Chat'; }
  var r = $('#hwrail'); if (r){ var s = r.querySelector('.hw-rls'); r.classList.toggle('busy', !!(run && run.running)); if (s) s.textContent = run && run.running ? 'Agents working' : (run && run.started ? 'Waiting for you' : 'Opens when the agents finish'); var d = r.querySelector('.hw-rld'); if (d) d.hidden = !(HW.chatNew > 0); } }

/* ================= See the impact: the same before-and-after view as Agents working together ================= */
function hwImpBA(){ var I = $('#impb .impl'); if (!I || I.querySelector('.hw-iba') || typeof igBA!=='function' || !igBA() || !D.workflow) return;
  var ln = I.querySelector('.lanet'); if (!ln) return; var B = D.impact.beforeAfter||{}, nt = (B.today||[]).length, na = (B.agents||[]).length;
  ln.insertAdjacentHTML('beforebegin', '<section class="hw-iba" data-tour="impact-ba"><div class="hw-ibh"><div class="ba-sw" role="tablist" aria-label="Before and with agents"><button type="button" role="tab" data-hwim="before"><span class="ba-d b"></span>Before agents</button><button type="button" role="tab" data-hwim="after"><span class="ba-d a"></span>With agents</button></div>'+
    '<span class="hw-ibn">The same view as <b>Agents working together</b> in How it works</span><button type="button" class="btn sm" data-ig="arch:workflow">Open it there</button></div><div class="hw-ibb" id="hwibb"></div></section>');
  var d = document.createElement('details'); d.className = 'hw-ilanes'; d.innerHTML = '<summary><b>Step by step, today and with agents</b><span>'+nt+' steps today · '+na+' with agents</span><em class="hw-tgl"><span class="o">Show the steps</span><span class="c">Hide</span></em></summary>';
  var mv = []; for (var n = ln; n; n = n.nextElementSibling){ if (n.classList && n.classList.contains('stay')) break; mv.push(n); } ln.parentNode.insertBefore(d, ln); mv.forEach(function(x){ d.appendChild(x); });
  hwImpDraw(); }
function hwImpDraw(){ var b = $('#hwibb'); if (!b) return; var m = HW.impMode || 'before';
  $$('#impb [data-hwim]').forEach(function(x){ var on = x.getAttribute('data-hwim')===m; x.classList.toggle('on', on); x.setAttribute('aria-selected', String(on)); });
  if (m==='before'){ b.innerHTML = igBeforeHTML().replace('id="bfg"', 'id="hwbfg"').replace('id="bfsvg"', 'id="hwbfsvg"').replace(/data-wfm="after"/g, 'data-hwim="after"').replace('grid-template-columns:132px repeat(', 'grid-template-columns:112px repeat(').replace(',minmax(136px,1fr))', ',minmax(112px,1fr))'); requestAnimationFrame(hwImpFit); }
  else { b.innerHTML = '<div class="hw-iwf"><div class="wfg" id="hwiwfg"></div></div>'; hwImpWf(); } }
/* the agents graph keeps the width its nodes need, then scales to the column, as How it works does */
function hwImpWf(){ var box = $('#hwiwfg'), wrap = box && box.parentNode; if (!box) return; box.style.transform = ''; box.style.width = ''; wrap.style.height = '';
  var aw = wrap.clientWidth, cols = 0; (D.workflow.nodes||[]).forEach(function(n){ cols = Math.max(cols, (n.col||0)+1); }); var vw = Math.max(aw, Math.min(1500, cols*176));
  box.style.width = vw+'px'; drawWorkflowX(box); $$('#hwiwfg .wfdot').forEach(function(x){ x.classList.add('on'); });
  var sc = Math.min(1, aw/vw); if (sc < 0.999){ box.style.transformOrigin = '0 0'; box.style.transform = 'scale('+sc.toFixed(4)+')'; wrap.style.height = Math.ceil(box.offsetHeight*sc)+'px'; } }
function hwImpFit(){ var g = $('#hwbfg'), w = g && g.parentNode, sv = $('#hwbfsvg'); if (!g || !sv) return; g.style.transform = ''; g.style.width = ''; w.style.height = '';
  var nat = g.scrollWidth, cs = getComputedStyle(w), avail = w.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), s = Math.min(1, avail/nat);
  g.style.width = nat+'px'; var T = igBA().today, H = g.scrollHeight, out = '';
  sv.setAttribute('width', nat); sv.setAttribute('height', H); sv.setAttribute('viewBox', '0 0 '+nat+' '+H);
  var c = g.querySelectorAll('.bf-c'); for (var i=0; i<c.length-1; i++){ var a = c[i], z = c[i+1], x1 = a.offsetLeft+a.offsetWidth, y1 = a.offsetTop+a.offsetHeight/2, x2 = z.offsetLeft, y2 = z.offsetTop+z.offsetHeight/2, mx = (x1+x2)/2, ho = (T[i+1].who||'')!==(T[i].who||'');
    out += '<path d="M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+mx.toFixed(1)+' '+y1.toFixed(1)+' '+mx.toFixed(1)+' '+y2.toFixed(1)+' '+(x2-2).toFixed(1)+' '+y2.toFixed(1)+'" class="'+(ho?'ho':'')+'" marker-end="url(#hwbfa)"/>'; }
  sv.innerHTML = '<defs><marker id="hwbfa" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8a94a6"/></marker></defs>'+out;
  if (s < 0.999){ g.style.transformOrigin = '0 0'; g.style.transform = 'scale('+s.toFixed(4)+')'; w.style.height = Math.ceil(H*s + parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom))+'px'; } }

/* ================= Guided tour: every experience in order, then voice and the website as a choice ================= */
var HW_TOUR_HIW = [['platform','arch'], ['workflow','workflow'], ['fabric','ontology'], ['foundry','foundryiq'], ['web','webiq'], ['harness','harness'], ['improve','improve']];
function hwCut(s, n){ s = String(s||''); return s.length > n ? s.slice(0, n-1).replace(/[\s,;:]+\S*$/, '')+'\u2026' : s; }
function hwTourAuto(k){ var oa = agent((D.optimizer||{}).agentId)||AG[0]||{}, X = D.experiences||{}, on = function(t){ return TT.some(function(x){ return x.target===t; }); };
  if (k==='webiq'){ var A = ((typeof igWebOn==='function' && igWebOn())||{}).ask||{}; return {iq:'web', title:'Web IQ: what is happening in the world', body:A.who && A.question ? A.who+' asks the web through Web IQ, inside a scope the team manages: \u201c'+hwCut(A.question, 120)+'\u201d The answer comes back with cited, current public sources.' : 'Agents ask the web through Web IQ, inside a scope the team manages, and get cited, current public sources back.'}; }
  if (k==='improve') return {title:'Agents get better the longer they run', body:'Traces show what happened, insights find what keeps going wrong, rubric evaluators score it, and the Agent Optimizer tests candidate fixes for the '+(oa.name||'agent')+'. A person approves before anything ships.'};
  if (k==='harness') return {title:'Any harness, any model', body:'Each agent runs where its job needs it, a prompt agent, a hosted agent with its own code or Copilot Studio, with a model chosen for the job and the same toolboxes, identity and governance.'};
  if (k==='optchart') return {title:'Better and cheaper, measured', body:'The Agent Optimizer scores '+(((D.optimizer||{}).candidates||[]).length||'several')+' versions of the '+(oa.name||'agent')+' on the same cases and promotes the winner only when a person approves. Simulated run with illustrative values.'};
  if (k==='m365') return {title:'Where people already work: Microsoft Copilot', body:'The same agents answer inside Microsoft Copilot. Each answer shows its thinking, the agent it called and the toolbox it used, then its sources.'};
  if (k==='xp:teams'){ var T = X.teams||{}, ta = agent(T.agentId)||{}; return {title:'In the Teams channel', body:'People ask in '+(T.channel ? T.channel : 'the team\u2019s channel')+(T.team ? ' ('+T.team+')' : '')+' and '+(ta.name||'the agent')+' answers in the thread with the work it did and its sources. Select Post to play a request.'}; }
  if (k==='xp:voice'){ var V = X.voice||{}, c = V.caller||{}; return {title:'A call, answered by an agent', body:(c.name ? c.name+' calls '+(V.agentName||'the voice agent')+'. ' : '')+'Select Start the call to hear it: the same agents and guardrails work behind the voice, and a person takes over when it is needed. It speaks with a synthetic preview voice.'}; }
  if (k==='xp:website'){ var Wb = X.website||{}, cu = Wb.customer||{}; return {title:'On the website', body:(Wb.siteName||D.meta.customer)+', personalized for '+(cu.name||'the signed-in customer')+': what their own record needs, in one place.'}; }
  if (k==='xp:website-chat'){ var Wa = (X.website||{}).assistant||{}; return {title:'Ask the assistant', body:(Wa.name||'The assistant')+' answers from the customer\u2019s own record and published policies, while the same agents do the work behind the scenes. Open the chat to play the conversation.'}; }
  if (k==='xp:choice'){ var o = []; if (xpHas('voice')) o.push('on the phone'); if (xpHas('website')) o.push('on the website');
    return {choice:true, title:'Keep exploring', body:'You have seen the run, how it works'+(on('optchart') ? ', the Agent Optimizer' : '')+(xpHas('copilot') ? ', Microsoft Copilot' : '')+(xpHas('teams') ? ' and Teams' : '')+'. See the same agents serve people '+o.join(' and ')+', or finish here.'}; }
  return null; }
function hwTourBuild(){ if (HW.tourBuilt) return; HW.tourBuilt = true;
  var main = TT.filter(function(t){ return t && t.target; }), has = function(g){ return main.some(function(t){ return t.target===g; }); }, mk = function(g){ var a = hwTourAuto(g); if (a){ a.target = g; a.auto = true; } return a; };
  var tabs = archTabs().map(function(t){ return t.k; }), seq = HW_TOUR_HIW.filter(function(x){ return tabs.indexOf(x[0])>=0; }).map(function(x){ return x[1]; });
  var lastOf = function(gs){ var at = -1; main.forEach(function(t, n){ if (gs.indexOf(t.target)>=0) at = n; }); return at; };
  /* every How it works tab, beside the tabs the scenario already narrates and in tab order */
  seq.forEach(function(g, i){ if (has(g)) return; var a = mk(g); if (!a) return; var at = lastOf(seq.slice(0, i));
    if (at<0){ var nx = -1; main.forEach(function(t, n){ if (nx<0 && seq.slice(i+1).indexOf(t.target)>=0) nx = n; }); at = nx>=0 ? nx-1 : lastOf(['impact']); }
    main.splice(at<0 ? main.length : at+1, 0, a); });
  if (!has('optchart')){ var at1 = lastOf(seq); main.splice(at1<0 ? main.length : at1+1, 0, mk('optchart')); }
  if (xpHas('copilot') && !main.some(function(t){ return /^m365/.test(t.target); })) main.splice(lastOf(seq.concat(['optchart']))+1, 0, mk('m365'));
  if (xpHas('teams') && !has('xp:teams')) main.splice(lastOf(seq.concat(['optchart', 'm365', 'm365src', 'm365vis', 'm365pbi']))+1, 0, mk('xp:teams'));
  var out = main.slice(); HW.tourMain = main.length;
  if (xpHas('voice') || xpHas('website')){ out.push(mk('xp:choice'));
    if (xpHas('voice')){ var v = mk('xp:voice'); v.branch = 'voice'; out.push(v); }
    if (xpHas('website')){ var w1 = mk('xp:website'), w2 = mk('xp:website-chat'); w1.branch = w2.branch = 'website'; out.push(w1, w2); } }
  TT = out; }
function hwTourBranch(t){ return TT.filter(function(x){ return x.branch===t.branch; }); }
function hwTourNext(){ var t = TT[S.tour]; if (!t) return -1; if (t.choice) return -1;
  if (t.branch){ var L = hwTourBranch(t), i = L.indexOf(t); if (i < L.length-1) return S.tour+1; HW.tourSeen = HW.tourSeen||{}; HW.tourSeen[t.branch] = 1; return HW.tourMain; }
  return S.tour+1 < TT.length ? S.tour+1 : -1; }
function hwTourPrev(){ var t = TT[S.tour]; if (!t) return 0; if (t.branch){ var L = hwTourBranch(t), i = L.indexOf(t); return i>0 ? S.tour-1 : HW.tourMain; } return Math.max(0, S.tour-1); }
function hwTourGo(i){ if (i<0){ endTour(); return; } S.tour = i; showTour(); }
function hwShowTour(){ if (S.tour<0 || S.tour>=TT.length){ endTour(); return; } var t = TT[S.tour]; ensure(t.target);
  setTimeout(function(){ if (TT[S.tour]!==t) return; var el = t.choice ? null : tourEl(t.target), sp = $('#tspot'), tip = $('#ttip');
    if (el && el.scrollIntoView) el.scrollIntoView({block:'center', behavior:'instant'});
    var r = el ? el.getBoundingClientRect() : null; sp.style.display = 'block';
    if (r && r.width){ sp.style.left = (r.left-6)+'px'; sp.style.top = (r.top-6)+'px'; sp.style.width = (r.width+12)+'px'; sp.style.height = (r.height+12)+'px'; }
    else { sp.style.left = (innerWidth/2)+'px'; sp.style.top = (innerHeight/2)+'px'; sp.style.width = '0px'; sp.style.height = '0px'; }
    var L = t.branch ? hwTourBranch(t) : null, bi = L ? L.indexOf(t) : -1, seen = HW.tourSeen||{};
    var head = t.iq ? 'Powered by '+IQN[t.iq] : (t.branch ? 'Optional \u00b7 '+(t.branch==='voice' ? 'Voice agent' : 'Customer website') : 'Guided tour');
    var cnt = L ? (bi+1)+' of '+L.length : (t.choice ? 'Your choice' : (S.tour+1)+' of '+HW.tourMain), btns;
    if (t.choice){ var pv = xpHas('voice') && !seen.voice; btns = (xpHas('voice') ? '<button class="btn sm'+(pv ? ' primary' : '')+'" data-hwt="voice">See the voice agent</button>' : '')+(xpHas('website') ? '<button class="btn sm'+(!pv && !seen.website ? ' primary' : '')+'" data-hwt="website">See the website</button>' : '')+'<button class="btn sm" id="tNext">Finish the tour</button>'; }
    else btns = '<button class="btn sm" id="tPrev"'+(S.tour===0 ? ' disabled' : '')+'>Back</button> <button class="btn sm primary" id="tNext">'+(L && bi===L.length-1 ? 'Done' : 'Next')+'</button> <button class="btn sm" id="tEnd">End</button>';
    tip.className = 'ttip'+(t.iq ? ' '+t.iq : '')+(t.choice ? ' hw-tch' : ''); tip.style.display = 'block';
    tip.innerHTML = '<div class="th">'+esc(head)+'</div><h4>'+esc(t.title)+'</h4><p>'+esc(t.body)+'</p><div class="tb"><span class="cnt">'+esc(cnt)+'</span><span class="hw-tbs">'+btns+'</span></div>';
    var tw = tip.offsetWidth || 340, th = tip.offsetHeight || 170, left, top;
    var tall = r && r.height > innerHeight*0.45;
    if (r && r.width && tall && innerWidth - r.right > tw + 28){ left = r.right + 14; top = Math.min(Math.max(12, r.top + 16), innerHeight - th - 12); }
    else if (r && r.width && tall && r.left > tw + 28){ left = r.left - tw - 14; top = Math.min(Math.max(12, r.top + 16), innerHeight - th - 12); }
    else if (r && r.width){ left = Math.min(Math.max(12, r.left), innerWidth - tw - 12); top = r.top + r.height + 14; if (top + th > innerHeight - 10) top = Math.max(10, r.top - th - 14); if (top < 10) top = Math.min(innerHeight - th - 10, r.top + 20); }
    else { left = Math.max(12, (innerWidth - tw)/2); top = Math.max(12, (innerHeight - th)/2); }
    tip.style.left = left+'px'; tip.style.top = top+'px';
    var bp = $('#tPrev'), bn = $('#tNext'), be = $('#tEnd'); if (bp) bp.onclick = function(){ hwTourGo(hwTourPrev()); }; if (bn) bn.onclick = function(){ hwTourGo(hwTourNext()); }; if (be) be.onclick = endTour;
    $$('#ttip [data-hwt]').forEach(function(b){ b.onclick = function(){ var k = b.getAttribute('data-hwt'), i = -1; TT.forEach(function(x, n){ if (i<0 && x.branch===k) i = n; }); hwTourGo(i); }; });
    var f = tip.querySelector('[data-hwt].primary') || bn; if (t.choice && f) f.focus({preventScroll:true}); }, 260); }
function hwTourEnsure(target){ var g = String(target||'');
  if (g.indexOf('xp:')===0){ var k = g.slice(3).split('-')[0]; if (k==='choice') return true; if (S.xp!==k && xpHas(k)){ hideAll(); if (S.wsOpen) closeWorkspace(); xpOpen(k); } return true; }
  if (S.xp && S.xp!=='console' && xpHas('console')) xpClose(true);
  if (g==='webiq'){ if (!hwArchOn() || S.archTab!=='web'){ hideAll(); igGo('arch:web'); } return true; }
  if (g==='improve'){ if (!hwArchOn() || S.archTab!=='improve'){ hideAll(); openArch('improve'); } return true; }
  return false; }
function hwTourEl(g){ g = String(g||''); var q = function(s){ return $(s); };
  if (g==='xp:teams') return q('#tcomp') || q('#xstage');
  if (g==='xp:voice'){ var v = q('#vplay'); return (v && (v.closest('.vctl') || v)) || q('#xstage'); }
  if (g==='xp:website') return q('#xstage [data-tour="wpersonal"]') || q('#xstage .whero') || q('#xstage');
  if (g==='xp:website-chat') return q('#wfab') || q('#xstage');
  if (g==='webiq') return q('#archb .wq-q') || q('#archb');
  if (g==='improve') return q('#archb .hw-cin') || q('#archb .ci') || q('#archb');
  return undefined; }

/* ================= boot: wrap the engine once every earlier layer is in place ================= */
function igHiwBoot(){ if (!IG) return;
  /* earlier builds kept the export choices and the Learn list on the device: drop them, so every load starts empty */
  try { localStorage.removeItem(hwKey('cart')); if (typeof igpKey==='function') localStorage.removeItem(igpKey()); } catch(e){}
  hwLib(); hwCart(); hwHead(); hwBind();
  igpHas = function(u){ return hwIn(u); }; igpSet = function(it, on){ hwSetIn(it.u, on); hwSync(); }; igpSel = function(){ return hwLib().filter(function(x){ return hwIn(x.u); }); }; igpLxRefresh = function(){ hwSync(); };
  igLxHTML = function(k){ return hwLxHTML(k); }; igLxEnsure = hwLxEnsure; igpLxEnsure = hwLxEnsure;
  var _oa = openArch; openArch = function(tab){ hwFqStop(); _oa(tab); var a = $('#arch'); if (a) a.classList.toggle('hw-full', HW.full); hwLxEnsure(); hwCartBadge(); };
  var _hm = hideModal; hideModal = function(id){ _hm(id); if (id==='arch') hwFqStop(); };
  var _rf = renderFoundry; renderFoundry = function(){ hwFqStop(); _rf.apply(this, arguments); if (S.fqView==='answer') hwFqPrep(); if (S.fqView==='graph'){ hwKgPrep(); setTimeout(hwKgPrep, 80); } };
  if (typeof playMove==='function'){ var _pm = playMove; playMove = function(d){ if (S.archTab==='foundry') hwFqStop(); _pm(d); }; }
  hwLandBoot();
  var _rh = renderHarness; renderHarness = function(){ _rh.apply(this, arguments); hwBpEnsure(); hwRunEnsure(); };
  if (typeof drawHarness==='function'){ var _dh = drawHarness; drawHarness = function(){ _dh.apply(this, arguments); hwBpEnsure(); }; }
  if (typeof igImproveRender==='function'){ var _ir = igImproveRender; igImproveRender = function(){ _ir.apply(this, arguments); hwCiNav(); }; }
  if (typeof igImproveLight==='function'){ var _il = igImproveLight; igImproveLight = function(){ if (S.archStep>=0 && HW.ci!=='overview') hwCiShow('overview', true); _il.apply(this, arguments); }; }
  var _rp = renderPlatform; renderPlatform = function(){ _rp.apply(this, arguments); hwA365Ensure(); };
  if (typeof drawImpact==='function'){ var _di = drawImpact; drawImpact = function(){ _di.apply(this, arguments); hwImpBA(); }; }
  if (typeof litTargets==='function'){ var _lt = litTargets; litTargets = function(t){ _lt(t); if (S.archTab==='platform' && S.archStep>=0 && t && t.indexOf('a365')>=0 && typeof igpFollow==='function') setTimeout(function(){ igpFollow('#archb [data-arch="a365"].lit'); }, 60); }; }
  if (typeof tourEl==='function'){ var _te = tourEl; tourEl = function(t){ var el = _te(t), d = el && el.closest ? el.closest('details') : null; while (d){ d.open = true; d = d.parentElement ? d.parentElement.closest('details') : null; } return el; }; }
  /* the console chat pane: collapsed while the agents work, opened by itself when they finish (or a person rejects the plan) */
  var _rw = renderWorkspace; renderWorkspace = function(){ _rw.apply(this, arguments); hwChatApply(true); };
  var _rcc = refreshChatCtx; refreshChatCtx = function(){ _rcc.apply(this, arguments); hwChatApply(); };
  var _as = addSys; addSys = function(t){ _as(t); if (!hwChatOpen()){ HW.chatNew = (HW.chatNew||0)+1; hwChatApply(true); } };
  var _rsn = runScenario; runScenario = function(){ delete hwChatOv()[S.selected]; HW.chatNew = 0; var p = _rsn.apply(this, arguments); hwChatApply(true); return p; };
  var _dc = decide; decide = function(d){ var p = _dc.apply(this, arguments); hwChatApply(); if (p && p.then) p.then(function(){ hwChatApply(); }); return p; };
  var _rsc = resetScenario; resetScenario = function(){ HW.chatOv = {}; HW.chatNew = 0; _rsc.apply(this, arguments); hwChatApply(true); };
  if (typeof ensure==='function'){ var _en2 = ensure; ensure = function(target){ _en2(target); if (target==='chat'){ hwChatOv()[S.selected] = true; hwChatApply(true); } }; }
  /* the guided tour: every How it works tab, the optimizer, Copilot and Teams in order, then voice and the website as a choice */
  hwTourBuild(); showTour = hwShowTour;
  var _en4 = ensure; ensure = function(target){ if (hwTourEnsure(target)) return; _en4(target); };
  var _te3 = tourEl; tourEl = function(t){ var e = hwTourEl(t); return e===undefined ? _te3(t) : e; };
  var help = $('#help'); if (help && !help.querySelector('[data-hwk]')) help.insertAdjacentHTML('beforeend', '<div data-hwk="f"><kbd>F</kbd>How it works in the full window</div><div data-hwk="e"><kbd>E</kbd>Export Learn, references and the blueprint</div>');
  if (window.__demo){ if (window.__demo.plus) window.__demo.plus.sel = igpSel; window.__demo.openArch = openArch; window.__demo.igLxEnsure = hwLxEnsure; window.__demo.runScenario = runScenario; window.__demo.decide = decide;
    window.__demo.hiw = {full:hwFull, isFull:function(){ return HW.full; }, cart:function(){ return hwCounts(); }, set:function(u, on){ hwSetIn(u, !!on); hwSync(); }, has:function(u){ return hwIn(u); }, lib:function(){ return hwLib().map(function(x){ return {t:x.t, u:x.u, topic:x.topic}; }); }, topics:function(){ return HW_TOPICS.map(function(t){ return t.k; }); },
      exportText:function(md){ return hwExText(hwExport(), !!md); }, exportHtml:function(){ return hwExHtml(hwExport(), false); }, mail:function(){ hwMail(hwExport()); return window.__hwLastMail; }, openCart:hwCartOpen, closeCart:hwCartClose,
      fqPlay:hwFqPlay, fqBusy:function(){ var f = $('#fq'); return !!(f && f.classList.contains('hw-fqa')); }, kgTopics:function(){ return hwKgTopics(); }, kgMode:hwKgMode,
      bp:function(){ return hwBpAgents(); }, bpEdits:hwBpEdits, ci:hwCiShow, landScale:function(){ return HW.landScale||1; }, fit:function(on){ HW.fit = !!on; hwLandFit(); }, chatOpen:function(){ return hwChatOpen(); }, tour:function(){ return {main:HW.tourMain, total:TT.length, targets:TT.map(function(t){ return t.target; }), auto:TT.filter(function(t){ return t.auto; }).map(function(t){ return t.target; }), branches:TT.filter(function(t){ return t.branch; }).map(function(t){ return t.branch+':'+t.target; })}; }, tourGo:hwTourGo}; } }

function optNorm(){ var O = D.optimizer; if (!O || !O.candidates) return; O.candidates.forEach(function(c){ ['score','cost'].forEach(function(k){ c[k] = isFinite(+c[k]) ? +c[k] : 0; }); ['latency','perSuccess'].forEach(function(k){ if (c[k]!=null && !isFinite(+c[k])) c[k] = null; }); }); }
function boot(){ optNorm(); theme(); renderHead(); renderDash(); bind(); xpBoot(); igBoot(); igBoot2(); igBoot3(); igBoot4(); igBoot5(); igBoot6(); igBoot7(); igBoot8(); if (typeof igPlusBoot==='function') igPlusBoot(); if (typeof igHiwBoot==='function') igHiwBoot(); if ($('#archtitle')) $('#archtitle').textContent = 'How it works · '+PN; $('#footnote').textContent = SIM+' · '+(agHasCS() ? 'Agents run in Microsoft Foundry Agent Service and Copilot Studio, and reach context through Foundry Toolboxes' : 'Agents run in Microsoft Foundry Agent Service and reach context through Foundry Toolboxes')+' · Press ? for presenter keys'; }
window.__demo = { openImpact:(typeof openImpact==='function' ? openImpact : null), igHistApply8:igHistApply8, igLevDefs8:igLevDefs8, computeValue:computeValue, openPlugin:openPlugin, igGo:igGo, igLoop:igLoop, igJump:igJumpCopilot, IGX:IGX, igPortal:igPortal, igRunStart:igRunStart, igBeforeDraw:igBeforeDraw, igSpd:igSpd, igKbShow:igKbShow, igKbHide:igKbHide, igRsToggle:igRsToggle, igLandSet:igLandSet, igLandTrace:igLandTrace, igOnUser:igOnUser, igOnApply:igOnApply, igOnSelect:igOnSelect, igFileOpen:igFileOpen, igFileClose:igFileClose, igWebRender:igWebRender, igWqLight:igWqLight, igWqDraw:igWqDraw, igRubState:igRubState, igRubScore:igRubScore, igLxEnsure:igLxEnsure, igOx7:igOx7, igFq7:igFq7, igPace7:igPace7, igAgMs7:igAgMs7, xpOpen:xpOpen, xpClose:xpClose, xpKeys:xpKeys, xpHas:xpHas, xpLead:xpLead, XV:XV, tourTargets:function(){ return TT.map(function(t){ return t.target; }); }, webPlay:webPlay, webToggle:webToggle, webLaunch:webLaunch, tPlay:tPlay, xvStep:xvStep, S:S, openWorkspace:openWorkspace, runScenario:runScenario, decide:decide, openKnowledge:openKnowledge, openArch:openArch, openOpt:openOpt, openImpact:openImpact, runOpt:runOpt, promote:promote, openM365:openM365, startTour:startTour, endTour:endTour, skip:skipAnim, fastForward:fastForward, resetAll:resetAll, hideAll:hideAll, closeWorkspace:closeWorkspace, playTurn:playTurn, openSources:openSources, playMove:playMove, drawWorkflow:drawWorkflow };
boot();
})();

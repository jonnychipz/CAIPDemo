#!/usr/bin/env python3
"""Trusted Agents 3D Experience: customer-safety scan, brief sanitizer and Learn drawer tailoring.

The 3D Experience is a customer deliverable in every edition. This module keeps it that way:
  find_internal_leaks(text)        seller-only words found in customer-facing text (account planning, internal programs,
                                   commercials, compete fields, retired hosting names, rigid phrases, opportunity IDs)
  scan_page(html, ...)             the same scan over a built page, the narration script included (inline images, the
                                   recorded voice clips and the verified engine are skipped)
  sanitize_brief(brief, ...)       a customer-safe copy of Skill 1's engagement-brief.json: only the fields the story needs,
                                   every string cleaned, plus the seller strings that must never reach the page
  learn_focus(...) / learn_meta(...)
                                   the Learn drawer settings for this customer: focus sections and recommended items from
                                   the use case, the platforms in play and the brief's lead acts
Standard library only. Writes no bytecode.
"""
import copy
import json
import re
import sys

sys.dont_write_bytecode = True

# Assembled from parts so this file itself never reads as internal guidance.
_INTERNAL_PARTS = (
    ('Micro', 'soft ', 'Confi', 'dential'),
    ('Seller ', 'Prep'),
    ('Sur', 'round ', '& ', 'Expand'),
    ('Sur', 'round ', '&amp; ', 'Expand'),
    ('Sur', 'round ', 'and ', 'Expand'),
    ('Go ', 'Big'),
    ('AI ', 'Flex'),
    ('Win-', 'back'),
    ('Win ', 'back'),
    ('Win', 'back'),
    ('Propen', 'sity'),
    ('M', 'SX'),
    ('TP', 'ID'),
    ('Sales ', 'Program'),
    ('Project ', 'Percep', 'tion'),
    ('Cloud ', 'PC'),
    ('Win', 'dows ', '365'),
    ('MC', 'EM'),
    ('SS-', 'CACO'),
    ('EC', 'IF'),
    ('MA', 'CC'),
    ('Deal ', 'Desk'),
    ('Emp', 'Guide'),
    ('battle', 'card'),
    ('talk', 'Track60s'),
    ('compete', 'Stances'),
    ('commercial', 'Plays'),
    ('objections', 'ToPrepare'),
    ('active', 'Opportunities'),
    ('work back ', 'to the data'),
    ('6 ', 'seconds'),
    ('trust ', 'dies'),
)
OPP_ID = re.compile(r'(?<![A-Za-z0-9])\d-[A-Z0-9]{6,}(?![A-Za-z0-9])')
DATA_URI = re.compile(r'data:[a-z]+/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=]+', re.I)
# The recorded clips (Ava's and Andrew's: one block per narrator, ta-voice-clips-<voice>, or the older single ta-voice-clips) are
# base64 audio: random letters, never words, so they are left out of the scan (the narration they speak is the ta-voice-script
# block, which is scanned like every other word on the page)
VOICE_CLIPS = re.compile(r'<script type="application/json" id="ta-voice-clips(?:-[a-z0-9]+)?">.*?</script>', re.S)
SECTIONS = ('opening', 'act1', 'act2', 'act3', 'act4', 'act5', 'act6', 'act7', 'next-steps')


def _patterns():
    out = []
    for parts in _INTERNAL_PARTS:
        phrase = ''.join(parts)
        rx = re.escape(phrase).replace(r'\ ', r'\s+')
        out.append((phrase.replace('&amp;', '&'), re.compile(r'(?<![A-Za-z0-9])' + rx + r'(?![A-Za-z0-9])', re.I)))
    return out


PATTERNS = _patterns()


def find_internal_leaks(text, seller_strings=None):
    """-> sorted labels of the internal terms (and seller strings) found in the text."""
    t = str(text or '')
    hits = {label for label, rx in PATTERNS if rx.search(t)}
    m = OPP_ID.search(t)
    if m:
        hits.add(f'opportunity id {m.group(0)}')
    for s in seller_strings or []:
        if s and s in t:
            hits.add('seller field: ' + (s[:48] + '...' if len(s) > 48 else s))
    return sorted(hits)


def scan_page(html, seller_strings=None, skip=()):
    """Scan a built page. Inline images (base64), the recorded voice clips and verified bundled code passed in `skip` are
    left out; the narration script is scanned."""
    t = DATA_URI.sub('', VOICE_CLIPS.sub('', str(html or '')))
    for chunk in skip:
        if chunk:
            t = t.replace(chunk, '')
    return find_internal_leaks(t, seller_strings)


def sanitize_text(text):
    """Drop every sentence that carries an internal term; strip opportunity IDs."""
    if not isinstance(text, str):
        return text
    keep = []
    for sentence in re.split(r'(?<=[.!?])\s+', text.strip()):
        if not sentence or any(rx.search(sentence) for _, rx in PATTERNS):
            continue
        s = re.sub(r'\(\s*' + OPP_ID.pattern + r'\s*\)', '', sentence)
        s = re.sub(r'\s{2,}', ' ', OPP_ID.sub('', s)).strip()
        if s:
            keep.append(s)
    return ' '.join(keep).strip()


def _clean(v):
    if isinstance(v, str):
        return sanitize_text(v)
    if isinstance(v, list):
        out = [_clean(x) for x in v]
        return [x for x in out if x not in ('', None, [], {})]
    if isinstance(v, dict):
        out = {k: _clean(x) for k, x in v.items()}
        return {k: x for k, x in out.items() if x not in ('', None, [], {})}
    return v


def _pick(d, keys):
    d = d if isinstance(d, dict) else {}
    return {k: copy.deepcopy(d[k]) for k in keys if k in d and d[k] not in (None, '', [], {})}


UC_KEYS = ('id', 'title', 'agentName', 'persona', 'businessOutcome', 'technicalOutcome', 'heroMetric', 'dailyDecision', 'runSeconds',
           'orgIqName', 'toolboxName', 'platforms', 'selected', 'actions', 'allowedActions', 'prohibitedActions', 'constraints', 'guardrails',
           'readOnly', 'writeBoundary', 'actionBoundary', 'signOff')
WALK_KEYS = ('audienceCut', 'timeBudgetMinutes', 'focusActs', 'recommendedLearnSections', 'proofMoments', 'powerBiModels', 'fabricContext')
# seller-only parts of a brief: dropped from the story, and their words must never appear on the page
SELLER_ONLY = {
    'account': ('region',),
    'landscape': ('frontDoor', 'archetype', 'pathway'),
    'contextSummary': ('sourcesUsed', 'openQuestions', 'activeOpportunities'),
    'positioning': ('leadLine', 'talkTrack60s', 'competeStances', 'objectionsToPrepare', 'commercialPlays'),
    'walkthrough': ('positioningStance',),
}
SELLER_STRING_SOURCES = {
    'landscape': ('archetype', 'pathway'),
    'contextSummary': ('openQuestions', 'activeOpportunities'),
    'positioning': ('talkTrack60s', 'competeStances', 'objectionsToPrepare', 'commercialPlays'),
}


def _strings(v, out, min_len=30):
    if isinstance(v, str):
        s = v.strip()
        if len(s) >= min_len:
            out.append(s)
    elif isinstance(v, list):
        for x in v:
            _strings(x, out, min_len)
    elif isinstance(v, dict):
        for x in v.values():
            _strings(x, out, min_len)


def _uc(u):
    o = _pick(u, UC_KEYS)
    if isinstance(o.get('heroMetric'), dict):
        o['heroMetric'] = _pick(o['heroMetric'], ('label', 'before', 'after'))
    bp = (u or {}).get('businessPlugin') if isinstance(u, dict) else None
    if isinstance(bp, dict):
        o['businessPlugin'] = _pick(bp, ('name', 'owner', 'skills'))
    return _clean(o)


def sanitize_brief(brief, use_case_id=None):
    """A customer-safe copy of engagement-brief.json. -> (safe_brief, report)
    report = {'stripped': [dotted fields removed], 'sellerStrings': [...], 'useCase': id}"""
    b = brief if isinstance(brief, dict) else {}
    safe = {k: b[k] for k in ('schemaVersion', 'generatedAt') if k in b}
    safe['account'] = _clean(_pick(b.get('account'), ('customer', 'shortName', 'slug', 'industry', 'vertical', 'brandColor')))
    aud = b.get('audience') if isinstance(b.get('audience'), dict) else {}
    safe['audience'] = _clean({'primaryCut': aud.get('primaryCut'), 'rolesInRoom': aud.get('rolesInRoom') or [],
                               'stakeholders': [_pick(s, ('slot', 'name', 'role', 'orgTag')) for s in (aud.get('stakeholders') or []) if isinstance(s, dict)]})
    safe['landscape'] = _clean(_pick(b.get('landscape'), ('primaryDataPlatform', 'narrativeLead', 'platformsInPlay', 'excludeVendors')))
    safe['contextSummary'] = _clean(_pick(b.get('contextSummary'), ('customerGoals', 'painPoints')))
    cands = [_uc(u) for u in (b.get('candidateUseCases') or []) if isinstance(u, dict)]
    sel = _uc(b.get('selectedUseCase'))
    if use_case_id:
        hit = next((c for c in cands if str(c.get('id')) == str(use_case_id)), None)
        if hit:
            sel = copy.deepcopy(hit)
            for c in cands:
                c['selected'] = c is hit
    safe['selectedUseCase'] = sel
    safe['candidateUseCases'] = cands
    pos = b.get('positioning') if isinstance(b.get('positioning'), dict) else {}
    safe['positioning'] = _clean({'recommendedActs': [_pick(a, ('act', 'name', 'emphasis', 'score')) for a in (pos.get('recommendedActs') or [])
                                                      if isinstance(a, dict)],
                                  'recommendedLearnSections': pos.get('recommendedLearnSections') or []})
    if isinstance(b.get('walkthrough'), dict):
        safe['walkthrough'] = _clean(_pick(b['walkthrough'], WALK_KEYS))
    # the presenter's own feedback address, when the brief gives one for this page (never a default)
    fb = feedback_of(b.get('feedback'))
    if fb:
        safe['feedback'] = fb
    stripped = []
    for top, v in b.items():
        if top not in safe:
            stripped.append(top)
        elif isinstance(v, dict):
            stripped += [f'{top}.{k}' for k in v if k not in (safe.get(top) or {}) and k in SELLER_ONLY.get(top, ())]
    for u in (b.get('candidateUseCases') or [])[:1]:
        if isinstance(u, dict):
            stripped += [f'candidateUseCases[].{k}' for k in u if k not in UC_KEYS and k != 'businessPlugin']
    seller = []
    for top, keys in SELLER_STRING_SOURCES.items():
        for k in keys:
            _strings((b.get(top) or {}).get(k) if isinstance(b.get(top), dict) else None, seller)
    for u in b.get('candidateUseCases') or []:
        if isinstance(u, dict):
            _strings([u.get('evidence'), u.get('whyThem')], seller)
    for o in ((b.get('contextSummary') or {}).get('activeOpportunities') or []) if isinstance(b.get('contextSummary'), dict) else []:
        if isinstance(o, dict) and str(o.get('number') or '').strip():
            seller.append(str(o['number']).strip())
    seller = sorted(set(seller), key=len, reverse=True)
    return safe, {'stripped': sorted(set(stripped)), 'sellerStrings': seller, 'useCase': sel.get('id')}


# ----------------------------------------------------------------------------------------------- what the agent may do
# A use case can be read only: the agent finds, checks and drafts, and a person decides and signs off. The brief says so in
# its own words ("a read only pilot", "without letting the agent approve records or modify field assets") or in explicit
# fields (actions, allowedActions, prohibitedActions, constraints, guardrails, readOnly). The story then takes the
# draft-for-sign-off path, and a story that has the agent write anyway is refused (boundary_findings, page_boundary_findings).
ACTION_MODES = {'draft': 'draft', 'readonly': 'draft', 'read': 'draft', 'draftonly': 'draft', 'review': 'draft', 'signoff': 'draft',
                'act': 'act', 'write': 'act', 'approve': 'act', 'approvethenrun': 'act', 'change': 'act', 'run': 'act'}
_VERB = (r'(?:approv|modif|chang|updat|writ|sign|clos|submit|assign|dispatch|book|schedul|cancel|delet|creat|post|send|mark|start|edit|'
         r'mak|tak|grant|remov|alter|overrid|releas|publish|commit|execut|trigger|issu|transfer|pay|order|reassign|file|set|finaliz|certif|accept|reject)')
WRITE_STEM = re.compile(r'^(?:approv|modif|chang|updat|writ|sign|clos|submit|assign|dispatch|book|schedul|cancel|delet|creat|post|send|mark|'
                        r'edit|grant|remov|alter|overrid|releas|publish|commit|execut|trigger|issu|transfer|pay|reassign|finaliz|certif|accept|reject|mak)', re.I)
READ_ONLY_RX = re.compile(
    r"\bkeep(?:s|ing)? (?:every|each|all|the|final) [a-z -]+? decisions? with (?:a |the )?(?:person|people|human|humans|reviewer|manager|team)s?\b|"
    r"\bread[- ]?only\b|\bno (?:writes?|write access|record (?:updates?|changes?))\b|\bdrafts?[- ]only\b|\bonly drafts?\b|"
    r"\bwithout (?:letting|allowing|having) (?:the |an |any )?agents? (?:to )?" + _VERB + r"|"
    r"\bleaves? (?:the |every |all |final )?(?:decisions?|sign[- ]?offs?|approvals?) (?:to|with)\b|"
    r"\b(?:the )?agents? (?:must|may|can|should|will|does) (?:not|never) " + _VERB + r"|\b(?:the )?agents? (?:never|cannot|can't|won't) " + _VERB, re.I)
_PROHIB = [
    re.compile(r"\bwithout (?:letting|allowing|having) (?:the |an |any )?agents? (?:to )?(?P<x>[^.;:()]+)", re.I),
    re.compile(r"\b(?:the )?agents? (?:must|may|can|should|will|does) (?:not|never) (?P<x>[^.;:()]+)", re.I),
    re.compile(r"\b(?:the )?agents? (?:never|cannot|can't|won't) (?P<x>[^.;:()]+)", re.I),
    re.compile(r"\bwithout (?P<x>(?:making|changing|modifying|approving|updating|writing|signing|closing|dispatching|sending|submitting|assigning|deleting|"
               r"granting|removing|altering|overriding|releasing|publishing) [^.;:()]+)", re.I),
    re.compile(r"^\s*(?:no|never) (?P<x>(?:writes?|record (?:updates?|changes?)|sign[- ]?offs?|approvals?|changes?)\b[^.;:()]*)", re.I),
    # "keeping every employment decision with a person": the agent never makes that decision
    re.compile(r"\bkeep(?:s|ing)? (?:every|each|all|the|final) (?P<x>[a-z -]+? decisions?) with (?:a |the )?(?:person|people|human|humans|reviewer|manager|team)s?\b", re.I),
]


def _gerund(w):
    return w.lower().endswith('ing')


def _split_actions(x):
    """'approve records or modify field assets' -> two actions; 'making a safety or dispatch decision' stays one."""
    parts = [p.strip(' ,') for p in re.split(r'\s*,\s*(?:or |and )?|\s+(?:or|and|nor)\s+', x) if p.strip(' ,')]
    out = []
    for p in parts:
        w = p.split()[0] if p.split() else ''
        if out and not (WRITE_STEM.match(w) and _gerund(w) == _gerund(out[-1].split()[0])):
            out[-1] = out[-1] + ' or ' + p
        else:
            out.append(p)
    return out


def _tidy_action(t):
    t = re.sub(r'\s+', ' ', str(t or '')).strip(' .,;')
    t = re.sub(r'\b(on (?:its|their) own|by itself|itself|directly|automatically)$', '', t, flags=re.I).strip(' ,')
    return (t[:1].lower() + t[1:])[:80] if t else ''


def prohibited_from_text(text):
    """The actions a sentence forbids the agent: -> list of short phrases."""
    out = []
    for sent in re.split(r'(?<=[.;!?])\s+', str(text or '')):
        for rx in _PROHIB:
            for m in rx.finditer(sent):
                for a in _split_actions(m.group('x')):
                    a = _tidy_action(a)
                    if rx.pattern.startswith('\\bkeep'):
                        a = 'make ' + re.sub(r'decision$', 'decisions', re.sub(r'^(?:every|each|all|the|final)\s+', '', a))
                    if a and len(a.split()) <= 9 and a not in out:
                        out.append(a)
    return out


def _as_list(v):
    if v in (None, '', [], {}):
        return []
    if isinstance(v, str):
        return [x.strip() for x in re.split(r'\s*[;\n]\s*', v) if x.strip()]
    if isinstance(v, (list, tuple)):
        return [str(x.get('text') or x.get('name') or '') if isinstance(x, dict) else str(x) for x in v if x not in (None, '')]
    if isinstance(v, dict):
        return [str(x) for x in v.values() if isinstance(x, str)]
    return [str(v)]


def norm_mode(v):
    k = re.sub(r'[^a-z]', '', str(v or '').lower())
    return ACTION_MODES.get(k)


def action_boundary(uc, extra=None):
    """The action boundary of a use case (a brief's selectedUseCase or candidate): -> {'mode': 'draft'|'act', 'allowed': [...],
    'prohibited': [...], 'signOff': slot or role, 'from': [...]} where `from` names the words or fields it came from."""
    u = uc if isinstance(uc, dict) else {}
    ex = extra if isinstance(extra, dict) else {}
    act = u.get('actions') if isinstance(u.get('actions'), dict) else (ex.get('actions') if isinstance(ex.get('actions'), dict) else {})
    src, mode = [], norm_mode(act.get('mode') or u.get('actionMode') or u.get('writeBoundary') or u.get('actionBoundary'))
    if mode:
        src.append('actions.mode')
    allowed = _as_list(act.get('allowed')) + _as_list(u.get('allowedActions'))
    prohibited = [_tidy_action(x) for x in _as_list(act.get('prohibited')) + _as_list(u.get('prohibitedActions'))]
    if allowed or prohibited:
        src.append('explicit actions')
    if u.get('readOnly') is True or str(u.get('readOnly')).lower() in ('true', 'yes'):
        mode = mode or 'draft'
        src.append('readOnly')
    texts = [('constraints', x) for x in _as_list(u.get('constraints'))] + [('guardrails', x) for x in _as_list(u.get('guardrails'))]
    for k in ('businessOutcome', 'technicalOutcome', 'dailyDecision', 'writeBoundary', 'actionBoundary'):
        if isinstance(u.get(k), str):
            texts.append((k, u[k]))
    read_only_hit = False
    for k, t in texts:
        for p in prohibited_from_text(t) + ([_tidy_action(t)] if k in ('constraints', 'guardrails') and re.match(r'^\s*(?:no|never|do not|don\'t)\b', t, re.I)
                                           and not prohibited_from_text(t) else []):
            p = re.sub(r'^(?:no|never|do not|don\'t)\s+', '', p, flags=re.I)
            if p and p not in prohibited:
                prohibited.append(p)
                src.append(k)
        if READ_ONLY_RX.search(t):
            read_only_hit = True
            src.append(k)
    if not mode:
        writes = [p for p in prohibited if WRITE_STEM.match(p.split()[0] if p.split() else '')]
        mode = 'draft' if (read_only_hit or writes) else 'act'
    sign = act.get('signOff') or u.get('signOff') or ''
    return {'mode': mode, 'allowed': [a for a in dict.fromkeys(x.strip() for x in allowed if x.strip())][:8],
            'prohibited': [p for p in dict.fromkeys(prohibited) if p][:8], 'signOff': str(sign).strip(), 'from': list(dict.fromkeys(src))}


# the agent offering or doing a write, in its own words or in the change it asks a person to approve
OFFER_RX = re.compile(r"\b(?:shall|should|can|may) I\b[^.?!]*?\b(?:start|update|change|assign|close|book|approve|send|submit|schedule|dispatch|move|create|"
                      r"cancel|mark|modify|write|sign|post|file|reassign|order)\b|\bI(?:'ll| will)\b(?! not)(?![^.?!]*\b(?:wait|draft|leave)\b)[^.?!]*?"
                      r"\b(?:start|update|change|assign|close|book|approve|send|submit|schedule|dispatch|create|cancel|mark|modify|write|sign)\b", re.I)
WRITE_TOOL_RX = re.compile(r"\b(?:update|write|modify|change|create|delete|close|approve|submit|assign|dispatch|book|schedule|cancel|set|post|send|mark|edit)"
                           r"\w*\s+(?:the\s+)?\w*\s*(?:records?|orders?|tickets?|cases?|assets?|entr(?:y|ies)|status|items?|forms?|appointments?|bookings?|claims?|"
                           r"packets?|findings?|requests?|permissions?)\b", re.I)
WRITE_ACT_RX = re.compile(r"^\s*(?:start|update|change|assign|close|book|approve|send|submit|schedule|dispatch|create|cancel|mark|modify|write|order|move|"
                          r"reassign|post|file|set)\b", re.I)
WRITE_DONE_RX = re.compile(r"\b(?:assigned|updated|closed|scheduled|booked|dispatched|submitted|approved in the record|written|reassigned|cancelled|canceled)\b", re.I)
# wording the act-path template uses for this agent's own change: none of it may survive on a read-only story
REMNANT_RX = re.compile(r"\b(?:approves? writes|ran once|runs once|record updates?|update records?|changes? wait(?:s)? for|exact change|"
                        r"before (?:making|any) changes?|before changing|(?:a|the) live record|changing a live record|asks? before (?:any change|acting|changing)|"
                        r"shall I (?:start|update|change|assign|close|book|approve|send|submit|schedule|dispatch|move|create|cancel|mark|sign))\b", re.I)
NEGATED = re.compile(r"\b(?:not|never|no|cannot|can't|won't|without|nor)\b", re.I)


def _phrase_rx(p):
    """'approve records' -> the verb's stem followed within a few words by the object's head noun."""
    ws = [w for w in re.findall(r"[A-Za-z]+", p.lower()) if w not in ('the', 'a', 'an', 'any', 'or', 'and', 'of', 'to', 'its', 'their', 'own')]
    if len(ws) < 2:
        return None
    verb = re.sub(r'(?:ing|es|s|e|ed)$', '', ws[0]) or ws[0]
    noun = ws[-1].rstrip('s') if len(ws[-1]) > 3 else ws[-1]
    return re.compile(r'\b' + re.escape(verb[:max(4, len(verb))]) + r'\w*\b(?:\W+\w+){0,4}?\W+' + re.escape(noun) + r'\w*\b', re.I)


def _hit_unnegated(rx, text):
    for m in rx.finditer(str(text or '')):
        start = max(str(text).rfind('.', 0, m.start()), str(text).rfind('?', 0, m.start()), str(text).rfind('!', 0, m.start())) + 1
        if not NEGATED.search(str(text)[start:m.start()]):
            return m.group(0)
    return None


def _agent_texts(spec):
    s = spec if isinstance(spec, dict) else {}
    an, ac, tm = s.get('answer') or {}, s.get('action') or {}, s.get('teams') or {}
    card = tm.get('card') or {}
    say = [('answer.text', an.get('text')), ('teams.post', tm.get('post')), ('teams.reply', tm.get('reply'))]
    act = [('action.title', ac.get('title')), ('action.short', ac.get('short')), ('action.tool', ac.get('tool'))]
    act += [(f'action.rows[{i}]', ' '.join(str(x) for x in r)) for i, r in enumerate(ac.get('rows') or []) if isinstance(r, (list, tuple))]
    act += [('teams.card.title', card.get('title')), ('teams.card.primary', card.get('primary'))]
    act += [(f'teams.card.rows[{i}]', ' '.join(str(x) for x in r)) for i, r in enumerate(card.get('rows') or []) if isinstance(r, (list, tuple))]
    return [(k, str(v)) for k, v in say if v], [(k, str(v)) for k, v in act if v]


def boundary_findings(spec):
    """Where a spec's story contradicts its action boundary: -> list of plain findings (empty when it holds)."""
    s = spec if isinstance(spec, dict) else {}
    ab = s.get('actions') if isinstance(s.get('actions'), dict) else {}
    mode = norm_mode(ab.get('mode')) or 'act'
    prohibited = [p for p in (ab.get('prohibited') or []) if isinstance(p, str) and p.strip()]
    say, act = _agent_texts(s)
    out = []
    if mode == 'draft':
        why = 'the use case is read only: the agent finds, checks and drafts, and a person signs off'
        for k, t in say:
            m = OFFER_RX.search(t)
            if m:
                out.append(f'{k}: "{m.group(0)}" has the agent offering a change; {why}')
        ac = s.get('action') or {}
        if WRITE_TOOL_RX.search(str(ac.get('tool') or '')) or (ac.get('tool') and not re.search(r'draft|review|brief|finding|summar', str(ac['tool']), re.I)):
            out.append(f'action.tool: "{ac.get("tool")}" is a tool that changes a system; {why} (leave action.tool out)')
        for k in ('title', 'short'):
            if WRITE_ACT_RX.search(str(ac.get(k) or '')):
                out.append(f'action.{k}: "{ac.get(k)}" is a change the agent makes; on a read-only story it is the draft a person signs off')
        for k, t in act:
            if k.startswith(('action.rows', 'teams.card.rows')) and WRITE_DONE_RX.search(t):
                out.append(f'{k}: "{t}" records a change; {why}')
        for box in [((s.get('toolbox') or {}).get('tools') or [])] + [((s.get('toolboxes') or {}).get(k) or {}).get('tools') or [] for k in ('useCase', 'enterprise')]:
            for t in box:
                if isinstance(t, dict) and str(t.get('kind') or '') == 'do':
                    out.append(f'toolbox: "{t.get("name")}" can change a system ("kind": "do"); {why}')
        bp = s.get('businessPlugin') or {}
        if re.search(r'\bwrites?\b|\bchanges?\b', str(bp.get('approval') or ''), re.I):
            out.append(f'businessPlugin.approval: "{bp.get("approval")}" promises approved writes; {why}')
        pol = s.get('policy') or {}
        if str(pol.get('outcome') or '') in ('allow', 'transform'):
            out.append(f'policy.outcome: "{pol.get("outcome")}" lets a change through; a read-only agent\'s write is denied')
        for k, t in say + act:
            m = REMNANT_RX.search(t)
            if m and not any(m.group(0) in f for f in out):
                out.append(f'{k}: "{m.group(0)}" describes a change the agent makes; {why}')
    for p in prohibited:
        rx = _phrase_rx(p)
        if not rx:
            continue
        for k, t in say + act:
            if k.startswith(('action.title', 'action.short', 'teams.card.primary')) and mode == 'draft':
                continue                                              # the person's own sign off, not the agent's act
            hit = _hit_unnegated(rx, t)
            if hit:
                out.append(f'{k}: "{hit}" contradicts what the use case forbids the agent ("{p}")')
    return list(dict.fromkeys(out))


def page_boundary_findings(data):
    """The same rule on a built page's data (meta.actions): no write wording for this agent survives on a read-only story,
    no tool that changes a system is in its toolbox, the policy beat denies the write, and nothing the agent says or asks a
    person to approve does what the use case forbids."""
    d = data if isinstance(data, dict) else {}
    ab = ((d.get('meta') or {}).get('actions')) or {}
    mode = norm_mode(ab.get('mode')) or 'act'
    prohibited = [p for p in (ab.get('prohibited') or []) if isinstance(p, str) and p.strip()]
    out = []
    agent_say = []
    for b in d.get('beats') or []:
        for sc in b.get('screens') or []:
            t = sc.get('type')
            if t == 'chat':
                agent_say.append((f"{b['id']}.chat.answer", ((sc.get('answer') or {}).get('text')) or ''))
            elif t == 'teams':
                agent_say += [(f"{b['id']}.teams.post", sc.get('post') or ''), (f"{b['id']}.teams.reply", sc.get('reply') or '')]
            elif t == 'toolbox' and mode == 'draft':
                for bx in sc.get('boxes') or []:
                    for g in bx.get('groups') or []:
                        for it in g.get('items') or []:
                            if it.get('kind') == 'do':
                                out.append(f"{b['id']}: the toolbox gives the agent \"{it.get('name')}\", a tool that changes a system, on a read-only story")
            elif t == 'policy' and mode == 'draft':
                fired = next((o.get('key') for o in sc.get('outcomes') or [] if o.get('fired')), None)
                if fired != 'deny':
                    out.append(f"{b['id']}: the policy lets the agent's change through ({fired}); a read-only agent's write is denied")
    if mode == 'draft':
        # the write the policy beat shows being denied is named on purpose: its tool name is not a remnant
        denied = {str((sc.get('call') or {}).get('tool') or '') for b in d.get('beats') or [] for sc in b.get('screens') or [] if sc.get('type') == 'policy'} - {''}

        def walk(x, path):
            if isinstance(x, str):
                for t_ in denied:
                    x = x.replace(t_, '')
                m = REMNANT_RX.search(x)
                if m:
                    out.append(f'{path}: "{m.group(0)}" describes a change the agent makes, on a read-only story')
            elif isinstance(x, list):
                for i, y in enumerate(x):
                    walk(y, f'{path}[{i}]')
            elif isinstance(x, dict):
                for k, y in x.items():
                    if k not in ('icons', 'logo', 'icon', 'id', 'sid', 'type', 'anchor', 'view', 'world'):
                        walk(y, f'{path}.{k}')
        for b in d.get('beats') or []:
            walk({k: v for k, v in b.items() if k not in ('world',)}, b.get('id', 'beat'))
        for k, t in agent_say:
            m = OFFER_RX.search(t)
            if m:
                out.append(f'{k}: "{m.group(0)}" has the agent offering a change, on a read-only story')
    for p in prohibited:
        rx = _phrase_rx(p)
        if rx:
            for k, t in agent_say:
                hit = _hit_unnegated(rx, t)
                if hit:
                    out.append(f'{k}: "{hit}" contradicts what the use case forbids the agent ("{p}")')
    return list(dict.fromkeys(out))


# ----------------------------------------------------------------------------------------------- one story, one domain
# The story pack follows the selected use case's domain. Words that belong to one domain's story only (a patient in an HR
# story, a work order in a quality review) mean two packs were mixed, unless the brief itself said them.
DOMAIN_SIGNS = {
    'claims': ['prior authorization', 'denial', 'adjudication', 'policyholder'],
    'clinical': ['patient', 'discharge', 'clinical', 'clinician', 'readmission', 'care gap', 'inpatient', 'bedside', 'medication', 'EHR', 'diagnosis',
                 'care team', 'nurse'],
    'hr': ['open role', 'requisition', 'recruiter', 'job posting', 'payroll', 'internal mobility', 'shortlist'],
    'finance': ['ledger', 'accrual', 'journal entry', 'month end close', 'payables', 'receivables'],
    'supply': ['purchase order', 'procurement', 'redline', 'sourcing'],
    'field': ['work order', 'crew', 'feeder', 'outage', 'transformer', 'substation', 'truck roll'],
    'quality': ['nonconformance', 'CAPA', 'deviation'],
    'it': ['landing zone'],
}
DOMAIN_NAMES = {'claims': 'claims', 'hr': 'HR', 'finance': 'finance', 'supply': 'supply chain', 'field': 'field operations', 'quality': 'quality', 'clinical': 'clinical care',
                'it': 'IT and data', 'generic': 'general'}
_SIGN_RX = {d: [(t, re.compile(r'(?<![A-Za-z])' + re.escape(t) + r'(?:s|es|d|ed)?(?![A-Za-z])', re.I)) for t in ts] for d, ts in DOMAIN_SIGNS.items()}


def signs_in(text):
    """The domain-only words a text uses (the brief's own words are allowed in any story)."""
    t = str(text or '')
    return sorted({term for d, rxs in _SIGN_RX.items() for term, rx in rxs if rx.search(t)})


def domain_findings(texts, domain, allowed=()):
    """texts: [(path, text)]. -> findings for words of another domain's story (one per word)."""
    if not domain or domain not in DOMAIN_NAMES:
        return []
    ok = {a.lower() for a in allowed or ()}
    out = []
    for d, rxs in _SIGN_RX.items():
        if d == domain:
            continue
        for term, rx in rxs:
            if term.lower() in ok:
                continue
            for path, t in texts:
                m = rx.search(str(t or ''))
                if m:
                    out.append(f'{path}: "{m.group(0)}" belongs to a {DOMAIN_NAMES[d]} story, but this one is about {DOMAIN_NAMES[domain]} work '
                               '(the brief never says it): the story mixes two packs')
                    break
    return out


def data_texts(data):
    """Every word a built page shows or speaks for the story: captions, talk tracks, notes, screens and the platforms."""
    out = []

    def walk(x, path):
        if isinstance(x, str):
            out.append((path, x))
        elif isinstance(x, list):
            for i, y in enumerate(x):
                walk(y, f'{path}[{i}]')
        elif isinstance(x, dict):
            for k, y in x.items():
                if k not in ('icons', 'logo', 'icon', 'id', 'sid', 'type', 'anchor', 'view', 'world', 'color', 'key', 'slot', 'kind', 'state', 'rel'):
                    walk(y, f'{path}.{k}')
    d = data if isinstance(data, dict) else {}
    for b in d.get('beats') or []:
        walk({k: v for k, v in b.items() if k != 'world'}, b.get('id', 'beat'))
    walk([{k: p.get(k) for k in ('agent', 'holds')} for p in d.get('platforms') or []], 'platforms')
    return out


def page_domain_findings(data):
    m = (data or {}).get('meta') or {}
    dm = m.get('domain') if isinstance(m.get('domain'), dict) else {}
    return domain_findings(data_texts(data), dm.get('key'), dm.get('allowed') or ())


# ----------------------------------------------------------------------------------------------- personal details
# A customer page never carries a Microsoft person's address or a first-name greeting, unless the presenter gave one for
# that page (feedback.to). Personal OneDrive and SharePoint sites and the IP library's owner names never reach a page.
MS_EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@(?:microsoft|microsoftsupport|ntdev\.microsoft|corp\.microsoft)\.com', re.I)
ANY_EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
GREETING = re.compile(r'"greeting"\s*:\s*"(?:Hi|Hello|Dear|Hey)\s+([A-Z][A-Za-z\'-]+)\s*,?"')
PERSONAL_SITE = re.compile(r'https?://[A-Za-z0-9.-]*-my\.sharepoint\.com[^\s"\'<>)]*|/personal/[a-z0-9_]+_microsoft_com\b', re.I)


def feedback_of(v):
    """An explicit feedback address for one page: {'to', 'name'?} or None. Accepts {'to'|'email', 'name'|'greeting'} or a bare address."""
    if isinstance(v, str):
        v = {'to': v}
    if not isinstance(v, dict):
        return None
    to = str(v.get('to') or v.get('email') or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', to):
        return None
    name = str(v.get('name') or '').strip()
    g = re.match(r'^(?:Hi|Hello|Dear|Hey)\s+([^,]+),?$', str(v.get('greeting') or '').strip())
    name = name or (g.group(1).strip() if g else '')
    return {'to': to, **({'name': name[:40]} if name else {})}


def personal_findings(text, allowed=()):
    """Personal details in a page: Microsoft addresses, first-name greetings and personal site links not given for this page.
    `allowed`: the feedback address given for this page; its greeting is allowed with it."""
    t = DATA_URI.sub('', VOICE_CLIPS.sub('', str(text or '')))
    ok = {str(a).lower() for a in allowed or () if a}
    out = []
    for m in MS_EMAIL.finditer(t):
        if m.group(0).lower() not in ok:
            out.append(f'a Microsoft address ({m.group(0)})')
    if not ok:
        for m in GREETING.finditer(t):
            out.append(f'a first-name greeting ("{m.group(0)[-40:]}")')
    for m in PERSONAL_SITE.finditer(t):
        out.append(f'a personal site link ({m.group(0)[:60]})')
    return sorted(set(out))


def ip_owner_names(kb):
    """The people the IP library names as owners (seller material): never on a customer page."""
    names = set()
    lib = (kb or {}).get('ipLibrary') if isinstance(kb, dict) else None
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == 'owner' and isinstance(v, str):
                    for part in re.split(r'\s*[,;&/]\s*|\s+and\s+', re.sub(r'\([^)]*\)', '', v)):
                        part = part.strip()
                        if re.fullmatch(r"[A-Z][a-z'-]+(?: [A-Z][A-Za-z'-]+){1,3}", part) and not re.search(r'\b(GBB|Team|Apps|AI|Microsoft)\b', part):
                            names.add(part)
                else:
                    walk(v)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(lib)
    return sorted(names)


# ----------------------------------------------------------------------------------------------- Microsoft Learn drawer

def norm_section(v):
    if isinstance(v, int) and 0 <= v <= 8:
        return SECTIONS[v]
    raw = str(v or '').strip().lower()
    if raw in SECTIONS:
        return raw
    if raw.isdigit() and 0 <= int(raw) <= 8:
        return SECTIONS[int(raw)]
    m = re.search(r'act[\s_-]*([1-7])', raw)
    if m:
        return f'act{m.group(1)}'
    if 'open' in raw or 'intro' in raw:
        return 'opening'
    if 'close' in raw or 'next' in raw or 'autopilot' in raw:
        return 'next-steps'
    return None


def norm_sections(values):
    out = []
    for v in values or []:
        n = norm_section(v)
        if n and n not in out:
            out.append(n)
    return out


ACT_WORDS = {
    'act1': r'framework|langgraph|crewai|semantic kernel|prototype|hosted|runtime|container|build',
    'act3': r'quality|accura|rubric|evaluat|clinical|audit|regulat|release gate|red team',
    'act4': r'secur|ciso|phi|pii|privacy|complian|guardrail|mask|safety|permit|approval|egress|redact|consent',
    'act5': r'copilot|teams|outlook|front.?door|publish',
    'act6': r'cost|spend|token|budget|optimi|finops',
    'act7': r'fleet|registry|shadow|sprawl|kill switch|laptop|local agent|insider',
}


def _spec_text(spec):
    s = spec if isinstance(spec, dict) else {}
    story = s.get('story') or {}
    bits = [(s.get('useCase') or {}).get('name'), (s.get('customer') or {}).get('industry'), (s.get('agent') or {}).get('description'),
            story.get('decision'), story.get('oneBreath'), story.get('today'), story.get('ask'), (story.get('hero') or {}).get('label'),
            s.get('context')]
    bits += [p.get('name') for p in (s.get('platforms') or []) if isinstance(p, dict)]
    return ' '.join(str(x) for x in bits if x)


def learn_focus(spec, brief=None, override=None):
    """-> (sections, source). Order: --focus-sections, the spec, the brief's lead acts, then the use case's own words."""
    if override:
        got = norm_sections(re.split(r'[,;\s]+', override) if isinstance(override, str) else override)
        if got:
            return got, 'request'
    s = spec if isinstance(spec, dict) else {}
    from_brief = str((s.get('useCase') or {}).get('chosenBy') or '') == 'brief' if isinstance(s.get('useCase'), dict) else False
    for key in ('recommendedLearnSections', 'focusSections'):
        got = norm_sections(s.get(key))
        if got:
            return got, 'brief lead acts' if from_brief else 'spec'
    got = norm_sections((s.get('learn') or {}).get('focusSections') if isinstance(s.get('learn'), dict) else None)
    if got:
        return got, 'spec'
    b = brief if isinstance(brief, dict) else {}
    lead = lead_sections(b)
    if lead:
        return lead, 'brief'
    text = _spec_text(s).lower()
    scored = [(len(re.findall(rx, text)), k) for k, rx in ACT_WORDS.items()]
    picks = ['act2'] + [k for n, k in sorted(scored, key=lambda x: (-x[0], x[1])) if n > 0][:2]
    if len(picks) < 3:
        picks += [k for k in ('act4', 'act7', 'act1') if k not in picks][:3 - len(picks)]
    return sorted(picks, key=SECTIONS.index), 'use case'


def lead_sections(brief):
    """The brief's lead acts as Learn sections: walkthrough.focusActs, else positioning.recommendedActs marked Lead."""
    b = brief if isinstance(brief, dict) else {}
    wt = b.get('walkthrough') if isinstance(b.get('walkthrough'), dict) else {}
    got = norm_sections([f'act{a}' if isinstance(a, int) else a for a in (wt.get('focusActs') or [])])
    if got:
        return got
    acts = [a for a in ((b.get('positioning') or {}).get('recommendedActs') or []) if isinstance(a, dict)]
    lead = sorted([a for a in acts if str(a.get('emphasis') or '').lower() == 'lead'], key=lambda a: -(a.get('score') or 0))
    return norm_sections([f"act{a.get('act')}" for a in lead][:3])


CORE_IDS = ('what-is-microsoft-foundry', 'what-is-entra-agent-id', 'foundry-hosted-agents', 'what-is-foundry-iq', 'foundry-toolbox-overview',
            'foundry-guardrails-overview', 'foundry-publish-copilot-teams', 'microsoft-agent-365-overview')
KEYWORD_IDS = (
    (r'databricks|unity catalog|genie', ('databricks-genie-foundry-integration', 'databricks-onelake-external-locations', 'agent-365-connected-platforms-databricks')),
    (r'fabric|onelake|power bi|semantic model', ('fabric-iq-overview', 'fabric-iq-ontology-overview', 'fabric-iq-m365-copilot-chat')),
    (r'snowflake|\bs3\b|aws|gcs|google|iceberg|shortcut|bigquery', ('onelake-shortcuts',)),
    (r'copilot|teams|m365|work iq|outlook', ('work-iq-overview', 'cowork-plugin-development')),
    (r'copilot studio', ('copilot-studio-connect-foundry-agent', 'copilot-studio-entra-agent-identities')),
    (r'github|ci/cd|devops', ('foundry-evaluation-github-action', 'foundry-hosted-agent-cicd-quickstart', 'github-oidc-entra-workload-identity')),
    (r'secur|ciso|phi|hipaa|pii|complian|egress|vnet|private|redact|purview|defender|safety|permit', (
        'foundry-agent-controls-overview', 'foundry-hosted-agent-guardrails', 'foundry-govern-egress-azure-policy', 'purview-ai-agent-365',
        'defender-agent-real-time-protection')),
    (r'cost|finops|token|budget|spend|optimi|gateway', ('azure-ai-gateway-overview', 'foundry-cost-controls-overview', 'foundry-agent-optimizer-overview',
                                                        'agent-365-business-analytics-cost-forecast')),
    (r'rubric|evaluat|quality|red team|release gate|clinical|accura', ('foundry-evaluation-overview', 'foundry-rubric-evaluators', 'foundry-ai-red-teaming-agent')),
    (r'shadow|registry|kill switch|local agent|laptop|fleet', ('m365-agent-actions-registry', 'm365-local-agents-governance', 'entra-conditional-access-agent-id')),
    (r'autopilot|autonomous|blueprint', ('foundry-autopilot-overview',)),
)


def recommended_ids(catalog, text='', focus=None, explicit=None, max_items=18):
    """Verified catalog item IDs for this customer: explicit picks, the core anchors, platform and use-case picks, and at
    least one item in every focus section."""
    by_sec, valid = {}, set()
    for sec in (catalog or {}).get('sections') or []:
        ids = [it.get('id') for it in sec.get('items') or [] if it.get('id')]
        by_sec[sec.get('id')] = ids
        valid.update(ids)
    picks = []

    def add(i):
        if i in valid and i not in picks:
            picks.append(i)
    for i in explicit or []:
        add(str(i).strip())
    for i in CORE_IDS:
        add(i)
    blob = str(text or '').lower()
    sec_of = {i: sid for sid, ids in by_sec.items() for i in ids}
    cands = [i for rx, ids in KEYWORD_IDS if re.search(rx, blob) for i in ids if i in valid]
    cands.sort(key=lambda i: 0 if sec_of.get(i) in (focus or []) else 1)        # the customer's focus acts first
    for sid in focus or []:
        sec = by_sec.get(sid) or []
        if sec and not any(x in picks for x in sec):
            add(next((i for i in cands if sec_of.get(i) == sid), sec[0]))
    for i in cands:
        add(i)
    return picks[:max_items]


def learn_meta(catalog, spec, customer, focus, brief=None, explicit=None):
    """The settings the embedded Learn drawer reads (window.__TA_LEARN_META__)."""
    b = brief if isinstance(brief, dict) else {}
    goals = ' '.join(str(g) for g in ((b.get('contextSummary') or {}).get('customerGoals') or []))
    plats = ' '.join(str(p) for p in ((b.get('landscape') or {}).get('platformsInPlay') or []))
    rec = recommended_ids(catalog, ' '.join((_spec_text(spec), goals, plats)), focus, explicit)
    cust = sanitize_text(str(customer or '')) or 'Trusted Agents'
    return {'customerName': cust, 'engagementTitle': f'{cust} · Microsoft Learn resources', 'emailSubject': f'Trusted Agents for {cust}: Microsoft Learn resources',
            'focusSections': list(focus or []), 'recommendedIds': rec}


def check_learn(catalog, meta):
    """Static Learn checks -> list of problems (empty when the drawer is complete and tailored)."""
    problems = []
    secs = (catalog or {}).get('sections') or []
    items = [it for s in secs for it in s.get('items') or []]
    if [s.get('id') for s in secs] != list(SECTIONS):
        problems.append(f'Learn catalog sections are {[s.get("id") for s in secs]}, expected the 9 story sections')
    if len(items) < 80:
        problems.append(f'Learn catalog holds {len(items)} links, expected 80 or more')
    bad = [it.get('id') for it in items if not str(it.get('url') or '').startswith('https://learn.microsoft.com/')]
    if bad:
        problems.append(f'Learn links outside https://learn.microsoft.com/: {bad[:3]}')
    ids = {it.get('id') for it in items}
    m = meta if isinstance(meta, dict) else {}
    fs = m.get('focusSections') or []
    if not fs or any(x not in SECTIONS for x in fs):
        problems.append(f'Learn focus sections missing or unknown: {fs}')
    rec = m.get('recommendedIds') or []
    if len(rec) < 8 or any(x not in ids for x in rec):
        problems.append(f'Learn recommended items missing or unknown ({len(rec)} given)')
    return problems


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Scan a file for internal-only words, or print the customer-safe copy of a brief.')
    ap.add_argument('file')
    ap.add_argument('--brief', action='store_true', help='treat the file as engagement-brief.json and print its customer-safe copy')
    a = ap.parse_args()
    with open(a.file, encoding='utf-8', errors='replace') as f:
        raw = f.read()
    if a.brief:
        sb, rep = sanitize_brief(json.loads(raw))
        print(json.dumps({'ok': True, 'stripped': rep['stripped'], 'brief': sb}, indent=1, ensure_ascii=False))
    else:
        hits = scan_page(raw)
        print(json.dumps({'ok': not hits, 'file': a.file, 'internalTerms': hits}, indent=1, ensure_ascii=False))
        sys.exit(0 if not hits else 1)

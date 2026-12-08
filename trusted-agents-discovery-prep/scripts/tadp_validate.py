#!/usr/bin/env python3
"""Trusted Agents Discovery & Prep Validator (Skill 1: trusted-agents-discovery-prep).

Validates:
  1. engagement-brief.json against schemaVersion "2.0-vnext":
     - Required top-level & nested keys (account, audience, landscape, contextSummary,
       selectedUseCase, candidateUseCases, positioning)
     - Enterprise orgTag validity on every stakeholder
     - >= 4 candidate use cases, realistic multi-step runSeconds >= 15 (35-55s target),
       non-empty orgIqName and businessPlugin {name, owner, skills}
     - Zero fabricated usage numbers when analysis.usageObserved is false
     - Optional walkthrough intent (audienceCut, timeBudgetMinutes, focusActs, proofMoments, powerBiModels,
       fabricContext, positioningStance) when present; older briefs without it stay valid
     - Optional usageRead (signals with status, clarifyingQuestions) and the framework v2 positioning fields
       that come with it (archetypePlay, leadLayers roles, internal dated commercialMotion, callLog, ...)
     - No retired downstream skill names
  2. Rendered <slug>-discovery-prep-guide.html (when --html is supplied):
     - Standalone valid HTML5 document with Microsoft Confidential header
     - Zero unreplaced {{...}} placeholders or broken template markers
     - All 8 required guide sections present, plus the usage read, clarifying questions, positioning,
       commercial motion and call log sections when the brief carries usageRead
     - Next-Skill handoffs name trusted-agents-3d-experience, trusted-agents-curated-walkthrough and
       trusted-agents-workshop-builder, and no retired skill

Pure Python stdlib only.

Usage:
  python -B scripts/tadp_validate.py --brief path/to/engagement-brief.json \\
      [--analysis path/to/analysis.json] [--html path/to/<slug>-discovery-prep-guide.html]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

VALID_ORG_TAGS = {"Business", "Engineering", "Data", "Security", "Quality & Risk", "Executive"}
VALID_CUTS = {"exec", "business", "data", "security", "tech", "full"}
VALID_LEADS = {"dbx", "fab", "dual", "mod", "new"}
REQUIRED_HTML_SECTIONS = (
    'id="fit-read"',
    'id="context"',
    'id="compete"',
    'id="use-cases"',
    'id="discovery"',
    'id="objections-status"',
    'id="commercials"',
    'id="handoff"',
)
UNREPLACED_TOKEN_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
DOWNSTREAM_SKILLS = ("trusted-agents-3d-experience", "trusted-agents-curated-walkthrough", "trusted-agents-workshop-builder")
RETIRED_SKILLS = ("trusted-agents-slide-builder", "trusted-agents-customer-experience")
# Rendered only when the brief carries usageRead (propensity framework v2); older briefs stay valid without them
USAGE_HTML_SECTIONS = ('id="usage-read"', 'id="clarify"', 'id="positioning"', 'id="commercial-motion"', 'id="call-log"')
SIGNAL_STATUSES = {"observed", "not observed", "inferred from context", "always ask"}
LAYER_ROLES = {"LEAD", "LEAD + COEXIST", "COEXIST", "DISCOVER"}
REC_KEYS = {"pursue", "qualify", "explore", "low", "validate"}
REC_LABELS = {"Pursue now", "Qualify first", "Explore", "Low signal", "Validate fit"}
DATE_RE = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?$")
CLAIM_RE = re.compile(r"confirms? (?:active )?(?:agent )?(?:pilots?|prototypes?)|active (?:agent )?pilots|agents? (?:are )?in production|in production with", re.I)
VERDICT_CHIP_RE = re.compile(r'<span class="(?:chip[^"]*|rec-badge[^"]*)">(?:Recommendation: |Pathway: |Fit read: )?([^<]+)</span>')
ACTION_MODES = {"draft", "act"}
POSITIONING_V2_KEYS = ("archetypePlay", "frontDoorScale", "leadLayers", "leadActs", "openingHook", "firstAgent", "plays",
                       "commercialMotion", "fitRead", "objectionsToExpect", "discoveryQuestions", "callLog")


def validate_usage_read(ur: object, pos: dict, errors: list[str]) -> None:
    """Optional usageRead block + the positioning fields that come with it (additive to 2.0-vnext)."""
    if not isinstance(ur, dict):
        errors.append("usageRead must be an object when present")
        return
    sigs = ur.get("signals")
    if not isinstance(sigs, list) or not sigs:
        errors.append("usageRead.signals must be a non-empty list")
        sigs = []
    for i, s in enumerate(sigs):
        if not isinstance(s, dict) or not s.get("key") or s.get("status") not in SIGNAL_STATUSES:
            errors.append(f"usageRead.signals[{i}] needs a key and a status in {sorted(SIGNAL_STATUSES)}")
            continue
        if s["status"] == "not observed" and s.get("value") not in (None, ""):
            errors.append(f"usageRead.signals[{i}] ({s['key']}) is not observed but carries a value")
        if s["status"] == "not observed" and not str(s.get("question") or "").strip():
            errors.append(f"usageRead.signals[{i}] ({s['key']}) is not observed but has no clarifying question")
    cq = ur.get("clarifyingQuestions")
    if not isinstance(cq, list):
        errors.append("usageRead.clarifyingQuestions must be a list")
    else:
        for i, q in enumerate(cq):
            if not isinstance(q, dict) or not q.get("signal") or not str(q.get("question") or "").strip():
                errors.append(f"usageRead.clarifyingQuestions[{i}] needs a signal and a question")
    missing = [k for k in POSITIONING_V2_KEYS if k not in pos]
    if missing:
        errors.append(f"positioning is missing {missing} (required when usageRead is present)")
    for i, ly in enumerate(pos.get("leadLayers") or []):
        if not isinstance(ly, dict) or ly.get("role") not in LAYER_ROLES:
            errors.append(f"positioning.leadLayers[{i}].role must be one of {sorted(LAYER_ROLES)}")
    cm = pos.get("commercialMotion")
    if isinstance(cm, dict) and (cm.get("audience") != "internal" or not cm.get("asOf")):
        errors.append("positioning.commercialMotion must be marked audience 'internal' and carry asOf")


def validate_walkthrough(wt: object, errors: list[str]) -> None:
    """Optional walkthrough intent block (older briefs without it stay valid)."""
    if not isinstance(wt, dict):
        errors.append("walkthrough must be an object when present")
        return
    if wt.get("audienceCut") not in VALID_CUTS:
        errors.append(f"walkthrough.audienceCut must be one of {sorted(VALID_CUTS)}, got {wt.get('audienceCut')!r}")
    tbm = wt.get("timeBudgetMinutes")
    if not isinstance(tbm, int) or isinstance(tbm, bool) or not 10 <= tbm <= 240:
        errors.append(f"walkthrough.timeBudgetMinutes must be an integer between 10 and 240, got {tbm!r}")
    fa = wt.get("focusActs")
    if not isinstance(fa, list) or not fa or any(not isinstance(a, int) or not 1 <= a <= 7 for a in fa):
        errors.append(f"walkthrough.focusActs must be a non-empty list of act numbers 1-7, got {fa!r}")
    pm = wt.get("proofMoments")
    if not isinstance(pm, list) or not pm or any(not isinstance(m, dict) or not m.get("act") or not str(m.get("moment") or "").strip() for m in pm):
        errors.append("walkthrough.proofMoments must be a non-empty list of {act, beat, moment, why}")
    if not isinstance(wt.get("powerBiModels"), list):
        errors.append("walkthrough.powerBiModels must be a list (empty when none were named)")
    if not isinstance(wt.get("fabricContext"), dict) or not str((wt.get("fabricContext") or {}).get("oneLakeJoin") or "").strip():
        errors.append("walkthrough.fabricContext must be an object with oneLakeJoin")
    if not isinstance(wt.get("positioningStance"), dict) or not str((wt.get("positioningStance") or {}).get("stance") or "").strip():
        errors.append("walkthrough.positioningStance must be an object with stance")


def validate_recommendation(pw: dict, fr: dict | None, ur: dict | None, errors: list[str]) -> None:
    """One reconciled seller recommendation; pursue and any pilot or production claim rest on dated evidence."""
    dep = pw.get("deployment") or {}
    if pw.get("key") not in REC_KEYS:
        errors.append(f"landscape.pathway.key must be one of {sorted(REC_KEYS)}, got {pw.get('key')!r}")
    if fr is not None and (fr.get("key") != pw.get("key") or fr.get("label") != pw.get("label")):
        errors.append(f"conflicting recommendations: landscape.pathway says {pw.get('label')!r} but positioning.fitRead says {fr.get('label')!r}; "
                      "the brief must carry one reconciled recommendation")
    if dep.get("stage") not in ("exploring", "building", "production") or not isinstance(dep.get("confirmed"), bool):
        errors.append("landscape.pathway.deployment needs stage (exploring, building, production) and confirmed (true or false)")
        return
    if pw.get("stage") != dep.get("stage"):
        errors.append(f"landscape.pathway.stage {pw.get('stage')!r} differs from deployment.stage {dep.get('stage')!r}")
    ev = [e for e in dep.get("evidence") or [] if isinstance(e, dict)]
    dated = [e for e in ev if e.get("kind") in ("production", "pilot", "telemetry") and DATE_RE.match(str(e.get("date") or "").strip()) and str(e.get("quote") or "").strip()]
    if dep["stage"] != "exploring" and not (dep["confirmed"] and dated):
        errors.append(f"agent deployment '{dep['stage']}' is claimed without a dated, quoted pilot, production or telemetry evidence item")
    if dep["confirmed"] and dep["stage"] == "exploring":
        errors.append("deployment.confirmed is true but the stage is exploring")
    if pw.get("key") == "pursue":
        support = [e for e in ev if (e.get("kind") in ("production", "pilot", "telemetry", "planned") and DATE_RE.match(str(e.get("date") or "").strip()))
                   or e.get("kind") == "pipeline"]
        if not support:
            errors.append("'Pursue now' needs dated evidence of an agent pilot, a production agent, a planned pilot or an agent opportunity; otherwise qualify first")
    if not dep["confirmed"]:
        texts = [str(w) for w in pw.get("why") or []]
        for s in (ur or {}).get("signals") or []:
            if isinstance(s, dict) and s.get("key") == "agentMaturity":
                texts.append(str(s.get("value") or ""))
        for tx in texts:
            if CLAIM_RE.search(tx):
                errors.append(f"unsupported claim without dated evidence: {tx[:120]!r}")


def validate_coverage(analysis: dict, ur: dict | None, errors: list[str]) -> None:
    """Every observed ACR total shows how many closed months it covers."""
    for row in (analysis.get("estate") or {}).get("rows") or []:
        if row.get("unit") != "$" or not row.get("observed"):
            continue
        cov = row.get("coverage")
        if not isinstance(cov, dict) or not cov.get("window"):
            errors.append(f"estate row '{row.get('key')}': observed ACR needs coverage {{observed, window}}")
        elif f"{cov.get('observed')} of {cov.get('window')} months" not in str(row.get("sub") or ""):
            errors.append(f"estate row '{row.get('key')}': the ACR total must show its coverage ('{cov.get('observed')} of {cov.get('window')} months')")
    for s in (ur or {}).get("signals") or []:
        if isinstance(s, dict) and s.get("key") in ("fabric", "databricks", "foundryModels", "foundryServices") and s.get("status") == "observed":
            if not re.search(r"\b\d+ of \d+ months\b", str(s.get("value") or "")):
                errors.append(f"usageRead.signals ({s.get('key')}): the ACR value must show its coverage, e.g. '$305K over 5 of 12 months'")


def validate_use_case(uc: dict, label: str, errors: list[str], warnings: list[str]) -> None:
    req_str = ("id", "title", "businessOutcome", "technicalOutcome", "dailyDecision", "orgIqName")
    for k in req_str:
        if not str(uc.get(k) or "").strip():
            errors.append(f"{label}: missing non-empty '{k}'")

    hm = uc.get("heroMetric")
    if not isinstance(hm, dict):
        errors.append(f"{label}: missing 'heroMetric' object")
    else:
        for hk in ("label", "before", "after"):
            if not str(hm.get(hk) or "").strip():
                errors.append(f"{label}.heroMetric: missing '{hk}'")

    rs = uc.get("runSeconds")
    if not isinstance(rs, (int, float)) or isinstance(rs, bool):
        errors.append(f"{label}: 'runSeconds' must be a number, got {rs!r}")
    elif rs < 15:
        errors.append(f"{label}: 'runSeconds' ({rs}) must be >= 15 for realistic multi-step agent execution")
    elif rs < 30 or rs > 75:
        warnings.append(f"{label}: 'runSeconds' ({rs}s) is outside the recommended 35-55s multi-step window")

    ev = uc.get("evidence")
    if ev is not None and (not isinstance(ev, list) or any(not isinstance(e, dict) or not str(e.get("text") or "").strip() for e in ev)):
        errors.append(f"{label}.evidence must be a list of {{text, source, ref}} objects")

    bp = uc.get("businessPlugin")
    if not isinstance(bp, dict):
        errors.append(f"{label}: missing 'businessPlugin' object")
    else:
        if not str(bp.get("name") or "").strip():
            errors.append(f"{label}.businessPlugin: missing 'name'")
        if not str(bp.get("owner") or "").strip():
            errors.append(f"{label}.businessPlugin: missing 'owner'")
        skills = bp.get("skills")
        if not isinstance(skills, list) or len(skills) < 2:
            errors.append(f"{label}.businessPlugin: 'skills' must be a list of at least 2 skills")


def validate_brief(brief: dict, analysis: dict | None, errors: list[str], warnings: list[str]) -> None:
    if brief.get("schemaVersion") != "2.0-vnext":
        errors.append(f"schemaVersion must be '2.0-vnext', got {brief.get('schemaVersion')!r}")
    if not str(brief.get("generatedAt") or "").strip():
        errors.append("Missing 'generatedAt' ISO timestamp")

    for top in ("account", "audience", "landscape", "contextSummary", "selectedUseCase", "candidateUseCases", "positioning"):
        if top not in brief or brief[top] is None:
            errors.append(f"Missing required top-level field '{top}'")

    # Account
    acc = brief.get("account") or {}
    for k in ("customer", "shortName", "slug", "industry", "vertical", "region", "brandColor"):
        if not str(acc.get(k) or "").strip():
            errors.append(f"account.{k} must be non-empty")
    if acc.get("slug") and not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", str(acc["slug"])):
        errors.append(f"account.slug must be lowercase kebab-case, got {acc['slug']!r}")

    # Audience
    aud = brief.get("audience") or {}
    if aud.get("primaryCut") not in VALID_CUTS:
        errors.append(f"audience.primaryCut must be one of {sorted(VALID_CUTS)}, got {aud.get('primaryCut')!r}")
    if not isinstance(aud.get("rolesInRoom"), list) or not aud["rolesInRoom"]:
        errors.append("audience.rolesInRoom must be a non-empty list")
    sts = aud.get("stakeholders")
    if not isinstance(sts, list) or not sts:
        errors.append("audience.stakeholders must be a non-empty list")
    else:
        for i, st in enumerate(sts):
            for sk in ("slot", "name", "role", "orgTag"):
                if not str(st.get(sk) or "").strip():
                    errors.append(f"audience.stakeholders[{i}].{sk} must be non-empty")
            if st.get("orgTag") not in VALID_ORG_TAGS:
                errors.append(f"audience.stakeholders[{i}].orgTag invalid: {st.get('orgTag')!r} (allowed: {sorted(VALID_ORG_TAGS)})")

    # Landscape
    land = brief.get("landscape") or {}
    for k in ("primaryDataPlatform", "narrativeLead", "platformsInPlay", "excludeVendors", "frontDoor", "archetype", "pathway"):
        if k not in land or land[k] is None:
            errors.append(f"landscape.{k} is required")
    if land.get("narrativeLead") not in VALID_LEADS:
        errors.append(f"landscape.narrativeLead must be one of {sorted(VALID_LEADS)}, got {land.get('narrativeLead')!r}")
    if not isinstance(land.get("platformsInPlay"), list):
        errors.append("landscape.platformsInPlay must be a list")
    if not isinstance(land.get("excludeVendors"), list):
        errors.append("landscape.excludeVendors must be a list")

    # One reconciled recommendation (usage indicators, fit rules, confirmed deployment)
    pw = land.get("pathway") if isinstance(land.get("pathway"), dict) else {}
    pos_ = brief.get("positioning") or {}
    fr = pos_.get("fitRead") if isinstance(pos_.get("fitRead"), dict) else None
    if isinstance(pw.get("deployment"), dict):
        validate_recommendation(pw, fr, brief.get("usageRead") if isinstance(brief.get("usageRead"), dict) else None, errors)
    elif pw:
        warnings.append("landscape.pathway has no deployment evidence block (brief from an older analyzer): re-run tadp_analyze.py to reconcile the recommendation")
        if fr and fr.get("key") and fr.get("key") != pw.get("key"):
            warnings.append(f"conflicting recommendations: landscape.pathway {pw.get('label')!r} vs positioning.fitRead {fr.get('label')!r}")
    for i, c in enumerate([brief.get("selectedUseCase") or {}] + list(brief.get("candidateUseCases") or [])):
        acts = c.get("actions") if isinstance(c, dict) else None
        if acts is None:
            continue
        where = "selectedUseCase" if i == 0 else f"candidateUseCases[{i - 1}]"
        if not isinstance(acts, dict) or acts.get("mode") not in ACTION_MODES:
            errors.append(f"{where}.actions must be {{mode: draft|act, allowed[], prohibited[], signOff}}")
        elif any(not isinstance(acts.get(k, []), list) for k in ("allowed", "prohibited")):
            errors.append(f"{where}.actions.allowed and .prohibited must be lists of short phrases")

    # Context summary
    ctx = brief.get("contextSummary") or {}
    for k in ("sourcesUsed", "customerGoals", "painPoints", "openQuestions", "activeOpportunities"):
        if not isinstance(ctx.get(k), list):
            errors.append(f"contextSummary.{k} must be a list")

    # Use cases
    sel = brief.get("selectedUseCase") or {}
    validate_use_case(sel, "selectedUseCase", errors, warnings)
    cands = brief.get("candidateUseCases") or []
    if not isinstance(cands, list) or len(cands) < 4:
        errors.append(f"candidateUseCases must contain at least 4 use cases, got {len(cands) if isinstance(cands, list) else type(cands).__name__}")
    else:
        seen_ids = set()
        for i, c in enumerate(cands):
            validate_use_case(c, f"candidateUseCases[{i}]", errors, warnings)
            cid = c.get("id")
            if cid in seen_ids:
                errors.append(f"Duplicate candidateUseCases id: {cid!r}")
            seen_ids.add(cid)
        if sel.get("id") and sel.get("id") not in seen_ids:
            errors.append(f"selectedUseCase.id ({sel.get('id')!r}) not found in candidateUseCases")

    # Positioning
    pos = brief.get("positioning") or {}
    if not str(pos.get("leadLine") or "").strip():
        errors.append("positioning.leadLine must be non-empty")
    for k in ("recommendedActs", "recommendedLearnSections", "competeStances", "objectionsToPrepare"):
        if not isinstance(pos.get(k), list) or not pos[k]:
            errors.append(f"positioning.{k} must be a non-empty list")
    if not isinstance(pos.get("commercialPlays"), dict) or not pos["commercialPlays"]:
        errors.append("positioning.commercialPlays must be a non-empty object")

    if analysis is not None:
        validate_coverage(analysis, brief.get("usageRead") if isinstance(brief.get("usageRead"), dict) else None, errors)

    # Check unobserved telemetry honesty when analysis is provided
    if analysis is not None and not analysis.get("usageObserved"):
        arch = land.get("archetype") or {}
        if arch.get("usageObserved") is not False:
            errors.append("landscape.archetype.usageObserved must be false when analysis.usageObserved is false")
        for row in (analysis.get("estate") or {}).get("rows") or []:
            if row.get("observed") or row.get("latest") is not None or row.get("l12") is not None:
                errors.append(f"Fabricated telemetry detected in estate row '{row.get('key')}' while usageObserved is false")

    # Check no stray placeholder tokens inside brief JSON
    raw_txt = json.dumps(brief, ensure_ascii=False)
    toks = UNREPLACED_TOKEN_RE.findall(raw_txt)
    if toks:
        errors.append(f"Unreplaced template tokens in engagement-brief.json: {sorted(set(toks))}")

    # Optional walkthrough intent (pre-fills trusted-agents-curated-walkthrough)
    if "walkthrough" in brief:
        validate_walkthrough(brief.get("walkthrough"), errors)

    # Optional usage read + framework v2 positioning (additive)
    if "usageRead" in brief:
        validate_usage_read(brief.get("usageRead"), pos, errors)
    if "secure front door" in raw_txt.lower():
        errors.append("Wording: call the Toolbox 'the Foundry Toolbox', never 'secure front door'")

    # Handoffs name only the current downstream skills
    retired = [s for s in RETIRED_SKILLS if s in raw_txt]
    if retired:
        errors.append(f"engagement-brief.json still names retired skills: {retired}")


def validate_html(html_path: Path, brief: dict, analysis: dict | None, errors: list[str], warnings: list[str]) -> None:
    if not html_path.is_file():
        errors.append(f"Rendered HTML guide not found: {html_path}")
        return
    txt = html_path.read_text(encoding="utf-8")
    if len(txt) < 5000:
        errors.append(f"Rendered HTML guide appears truncated ({len(txt)} chars)")
    if "<!doctype html>" not in txt.lower() or "</html>" not in txt.lower():
        errors.append("Rendered HTML guide missing <!doctype html> or closing </html>")
    if "Microsoft Confidential" not in txt:
        errors.append("Rendered HTML guide missing required 'Microsoft Confidential' internal banner")
    toks = UNREPLACED_TOKEN_RE.findall(txt)
    if toks:
        errors.append(f"Rendered HTML guide contains unreplaced template tokens: {sorted(set(toks))}")
    for marker in REQUIRED_HTML_SECTIONS:
        if marker not in txt:
            errors.append(f"Rendered HTML guide missing required section {marker}")
    if isinstance(brief.get("usageRead"), dict):
        for marker in USAGE_HTML_SECTIONS:
            if marker not in txt:
                errors.append(f"Rendered HTML guide missing usage/positioning section {marker} (brief carries usageRead)")
    if "secure front door" in txt.lower():
        errors.append("Wording: the rendered guide calls something a 'secure front door'; say 'the Foundry Toolbox'")

    cust = (brief.get("account") or {}).get("customer") or ""
    if cust and cust not in txt:
        errors.append(f"Customer name {cust!r} not found in rendered HTML guide")

    # Next-Skill handoffs: every current downstream skill, no retired one
    missing_skills = [s for s in DOWNSTREAM_SKILLS if s not in txt]
    if missing_skills:
        errors.append(f"Rendered HTML guide handoff section is missing downstream skills: {missing_skills}")
    retired = [s for s in RETIRED_SKILLS if s in txt]
    if retired:
        errors.append(f"Rendered HTML guide still names retired skills: {retired}")

    # One verdict badge: every recommendation chip in the guide names the reconciled recommendation
    pw = (brief.get("landscape") or {}).get("pathway") or {}
    if isinstance(pw.get("deployment"), dict):
        if 'id="rec"' not in txt:
            errors.append("Rendered HTML guide is missing the reconciled seller recommendation block (id=\"rec\")")
        other = sorted({m.strip() for m in VERDICT_CHIP_RE.findall(txt) if m.strip() in REC_LABELS and m.strip() != pw.get("label")})
        if other:
            errors.append(f"Rendered HTML guide shows contradictory recommendation badges {other} next to {pw.get('label')!r}")
    for row in ((analysis or {}).get("estate") or {}).get("rows") or []:
        cov = row.get("coverage") if row.get("observed") else None
        if isinstance(cov, dict) and cov.get("window") and f"{cov.get('observed')} of {cov.get('window')} months" not in txt:
            errors.append(f"Rendered HTML guide does not show the coverage of {row.get('label')} ACR ({cov.get('observed')} of {cov.get('window')} months)")

    # If unobserved telemetry, verify the guide clearly marks it unobserved
    if analysis is not None and not analysis.get("usageObserved"):
        if "Unobserved" not in txt:
            errors.append("Unobserved telemetry run must clearly mark metrics as 'Unobserved' in HTML guide")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate engagement-brief.json and rendered Discovery & Prep Guide HTML")
    ap.add_argument("--brief", required=True, help="Path to engagement-brief.json")
    ap.add_argument("--analysis", default="", help="Optional path to analysis.json for cross-checks")
    ap.add_argument("--html", default="", help="Optional path to rendered <slug>-discovery-prep-guide.html")
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    brief_path = Path(args.brief)
    if not brief_path.is_file():
        print(json.dumps({"ok": False, "errors": [f"Brief file not found: {brief_path}"], "warnings": []}, indent=2))
        return 1

    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(json.dumps({"ok": False, "errors": [f"Invalid JSON in {brief_path}: {exc}"], "warnings": []}, indent=2))
        return 1

    analysis = None
    if args.analysis:
        ap_path = Path(args.analysis)
        if not ap_path.is_file():
            errors.append(f"Analysis file not found: {ap_path}")
        else:
            analysis = json.loads(ap_path.read_text(encoding="utf-8-sig"))

    validate_brief(brief, analysis, errors, warnings)

    if args.html:
        validate_html(Path(args.html), brief, analysis, errors, warnings)

    report = {
        "ok": len(errors) == 0,
        "brief": str(brief_path),
        "html": args.html or None,
        "schemaVersion": brief.get("schemaVersion"),
        "customer": (brief.get("account") or {}).get("customer"),
        "candidateUseCases": len(brief.get("candidateUseCases") or []),
        "stakeholders": len((brief.get("audience") or {}).get("stakeholders") or []),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

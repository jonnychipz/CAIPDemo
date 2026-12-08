#!/usr/bin/env python3
"""Trusted Agents Workshop Builder (Ignite vNext, Nov 2026).

  python scripts/twb.py init --brief <engagement-brief.json> --out <spec.json>
  python scripts/twb.py check [spec.json] [--brief <engagement-brief.json>]
  python scripts/twb.py build [spec.json] [--brief <engagement-brief.json>] --out-dir working/twb/<slug>/out
  python scripts/twb.py blueprint [spec.json] [--brief <engagement-brief.json>] --export <workbook.xlsx | workbook-export.json> --out-dir working/twb/<slug>/out

`build` checks the spec (optionally pre-populated from Skill 1's canonical engagement-brief.json), then writes:
  - <Customer> Trusted Agents Workshop.pptx (12-slide native PowerPoint + deck/deck-N.json patch batches)
  - <Customer> Trusted Agents Blueprint Workbook.xlsx (9-sheet native Excel workbook + workbook/seed.md & workbook-N.json)
  - <slug>-workshop-prep-guide.html (internal Microsoft facilitation & Ignite vNext prep guide)
  - <slug>-environment-build-guide.html (internal Solution Engineer build guide with <Customer> IQ Business Plugin & Toolbox)
  - build.json (all output paths, verify checks, and warnings)

`blueprint` reads a filled Blueprint Workbook (.xlsx directly or JSON export) and writes:
  - <Customer> Trusted Agents Blueprint.docx (native Word document + blueprint/blueprint.md & patches.json)
"""
import argparse, datetime as dt, json, os, sys
sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twb_lib import (
    ORG_TAGS,
    agent1,
    brief_to_spec,
    load_assets,
    scan_customer_text,
    slug,
    workshop_dates,
)

ROLES = {"sponsor", "owner", "process", "security", "data", "engineering", "identity", "risk"}
CONF = {"confirmed", "likely", "unknown"}
PATHS = {"mirror", "shortcut", "in place", "synthetic"}
BUDGET = [
    ("workshop", "agent1", 45),
    ("workshop", "location", 48),
    ("deck", "next", 60),
    ("deck", "subtitle", 160),
    ("customer", "short", 22),
    ("useCase", "name", 40),
    ("useCase", "decision", 130),
    ("useCase", "users", 70),
    ("useCase", "channel", 60),
    ("useCase", "success", 130),
]


def check(spec):
    W, P = load_assets()
    errors, warnings = [], []
    c = spec.get("customer", {}) or {}
    ws = spec.get("workshop", {}) or {}
    if not c.get("name"):
        errors.append("customer.name is required")
    fmt_ = ws.get("format", "two-day")
    if fmt_ not in ("two-day", "half-days"):
        errors.append("workshop.format must be two-day or half-days (the session series runs from the viewer)")
    try:
        ds = workshop_dates(spec)
    except ValueError as e:
        ds = []
        errors.append(f"workshop.dates: {e}")
    need = 4 if fmt_ == "half-days" else 2
    if not ds:
        warnings.append("dates: none given; the deck says 'Dates to be agreed' and the steps before Day 1 carry no dates")
    elif len(ds) != need:
        errors.append(f"dates: {fmt_} needs {need} dates, got {len(ds)}")
    else:
        if any(b <= a for a, b in zip(ds, ds[1:])):
            errors.append("dates: must be in order, one per day or half day")
        if any(d.weekday() >= 5 for d in ds):
            warnings.append("dates: a workshop date falls on a weekend")
        if ds[0] < dt.date.today():
            warnings.append("dates: Day 1 is in the past")
        elif (ds[0] - dt.date.today()).days < 21:
            warnings.append("dates: Day 1 is less than three weeks away; the intake and the use case agent build are already behind")

    # use case, agent, data and environment
    u = spec.get("useCase")
    if not u:
        warnings.append("useCase: none; the deck says 'your use case agent' and the build guide has no use case to build")
    else:
        if not u.get("name"):
            errors.append("useCase.name is required when useCase is given (workshop.agent1 is derived from it)")
        o = u.get("outcome") or {}
        if not o.get("measure"):
            warnings.append("useCase.outcome.measure: none; the rubric and the scorecard have no outcome to aim at")
        elif not (o.get("baseline") and o.get("target")):
            warnings.append("useCase.outcome: give both a baseline and a target")
        if u.get("never") is not None and not isinstance(u.get("never"), list):
            errors.append("useCase.never must be a list")
        rs = u.get("runSeconds")
        if rs is not None:
            if not isinstance(rs, (int, float)) or rs < 15:
                warnings.append("useCase.runSeconds: use realistic multi step agent completion times (35 to 55 seconds, minimum 15)")
    a = spec.get("agent") or {}
    for i, t in enumerate(a.get("tools") or []):
        if not isinstance(t, dict) or not t.get("name"):
            errors.append(f"agent.tools[{i}] needs a name")
            continue
        if t.get("identity") not in ("user", "agent"):
            errors.append(f"agent.tools[{i}].identity must be user or agent")
        if not isinstance(t.get("approval"), bool):
            errors.append(f"agent.tools[{i}].approval must be true or false")
    if a and not any(isinstance(t, dict) and t.get("approval") for t in a.get("tools") or []):
        warnings.append("agent.tools: no tool needs approval; Act 4 shows an approval before a consequential action, so mark one")
    sk = a.get("skills") or []
    if a and not sk:
        warnings.append("agent.skills: none; the build guide drafts no skill files")
    elif len(sk) > 5:
        warnings.append(f"agent.skills: {len(sk)} skills; build two or three for the workshop and list the rest as later")
    rq = a.get("requests") or []
    if a and len(rq) < 3:
        warnings.append("agent.requests: fewer than three golden requests; ask the business owner for three to five (intake B5)")
    if a and not a.get("refuse"):
        warnings.append("agent.refuse: none; add the one request it must refuse (intake B5)")
    d = spec.get("data") or {}
    for i, s in enumerate(d.get("sources") or []):
        if not isinstance(s, dict) or not s.get("platform"):
            errors.append(f"data.sources[{i}] needs a platform")
            continue
        if s.get("path") not in PATHS:
            errors.append(f"data.sources[{i}].path must be one of mirror, shortcut, in place, synthetic")
    for i, m in enumerate(d.get("models") or []):
        if not isinstance(m, dict) or not m.get("name"):
            errors.append(f"data.models[{i}] needs a name")
        elif not isinstance(m.get("certified"), bool):
            errors.append(f"data.models[{i}].certified must be true or false")
    env = spec.get("environment") or {}
    if not env.get("mode"):
        warnings.append("environment.mode: none; the deck offers both options and the build guide cannot choose; ask framing question 2")
    elif env["mode"] not in ("customer", "synthetic"):
        errors.append("environment.mode must be customer or synthetic")
    if env.get("mode") == "synthetic" and not (d.get("entities") and d.get("measures")):
        warnings.append("data.entities and data.measures: needed for the synthetic data recipe (intake C3 and F3)")

    # framing
    f = spec.get("framing", {}) or {}
    allowed = {"data": list(P["data"]), "powerbi": list(P["powerbi"]), "agents": list(P["agents"]), "github": list(P["github"])}
    fd = f.get("data", {}) or {}
    if fd.get("primary") and fd["primary"] not in P["data"]:
        errors.append(f"framing.data.primary must be one of {allowed['data']}")
    for o in fd.get("others") or []:
        if o not in P["data"]:
            errors.append(f"framing.data.others: {o!r} is not one of {allowed['data']}")
    if (f.get("powerbi", {}) or {}).get("level") not in (None, *P["powerbi"]):
        errors.append(f"framing.powerbi.level must be one of {allowed['powerbi']}")
    for x in (f.get("agents", {}) or {}).get("platforms") or []:
        if x not in P["agents"]:
            errors.append(f"framing.agents.platforms: {x!r} is not one of {allowed['agents']}")
    if (f.get("github", {}) or {}).get("level") not in (None, *P["github"]):
        errors.append(f"framing.github.level must be one of {allowed['github']}")
    for k in ("data", "powerbi", "agents", "github"):
        cf = (f.get(k, {}) or {}).get("confidence")
        if cf and cf not in CONF:
            errors.append(f"framing.{k}.confidence must be confirmed, likely or unknown")
        if not f.get(k):
            warnings.append(f"framing.{k}: not answered; the generic line is used and the prep guide marks it to confirm")

    # logo
    lp = c.get("logo")
    if lp:
        ap = lp if os.path.isabs(lp) else os.path.join(os.getcwd(), lp)
        ext = os.path.splitext(ap)[1].lower()
        if not os.path.exists(ap):
            errors.append(f"customer.logo: {lp} not found")
        elif ext not in (".png", ".jpg", ".jpeg"):
            errors.append("customer.logo must be PNG or JPG; convert it, or drop it and use the text wordmark")
        else:
            try:
                from PIL import Image
                w, _h = Image.open(ap).size
                if w < 200:
                    warnings.append(f"customer.logo is only {w}px wide; it may look soft on the cover")
            except Exception as e:
                errors.append(f"customer.logo unreadable: {e}")
    else:
        warnings.append("customer.logo: none; the cover uses a text wordmark")

    # people, orgTags, facts and the intake
    for s in spec.get("stakeholders") or []:
        if s.get("role") not in ROLES:
            errors.append(f"stakeholders: role {s.get('role')!r} for {s.get('name')!r} must be one of {sorted(ROLES)}")
        if s.get("orgTag") and s.get("orgTag") not in ORG_TAGS:
            errors.append(f"stakeholders: orgTag {s.get('orgTag')!r} for {s.get('name')!r} must be one of {list(ORG_TAGS)}")
    pil = ws.get("pilots") or []
    if any(not isinstance(p_, str) for p_ in pil):
        errors.append("workshop.pilots must be a list of pilot names the customer confirmed")
    if pil and spec.get("discoveryBrief"):
        warnings.append(f"workshop.pilots: {len(pil)} listed; keep only pilots the customer confirmed (intake D1). "
                        "Candidate use cases from the discovery brief belong in workshop.candidates, never in pilots")
    for i, c in enumerate(ws.get("candidates") or []):
        if not (isinstance(c, str) or (isinstance(c, dict) and c.get("name"))):
            errors.append(f"workshop.candidates[{i}] must be a name or {{name, evidence, source}}")
    if spec.get("discoveryBrief") and (spec.get("useCase") or {}).get("evidenceStatus") == "hypothesis":
        warnings.append("useCase: the anchor use case is a hypothesis from discovery (no dated account evidence); confirm it in intake A1 before Day 1")
    for x in spec.get("facts") or []:
        if x.get("confidence") not in CONF:
            errors.append(f"facts: confidence for {x.get('text', '')[:40]!r} must be confirmed, likely or unknown")
        if not x.get("source"):
            warnings.append(f"facts: {x.get('text', '')[:40]!r} has no source")
    ids = {q["id"] for s in W["intake"] for q in s["questions"]} | {q["id"] for q in W["logistics"]}
    for k, v in (spec.get("intake", {}) or {}).items():
        if k not in ids:
            errors.append(f"intake.{k}: not a question in the intake (A1 to F4, G1, G2)")
        elif not isinstance(v, dict):
            errors.append(f"intake.{k} must be an object with answer, source, confidence and share")
        elif v.get("share") and not v.get("source"):
            warnings.append(f"intake.{k}: shared with the customer but has no source")

    # words
    for a_, b_, n in BUDGET:
        v = (spec.get(a_, {}) or {}).get(b_)
        if isinstance(v, str) and len(v) > n:
            warnings.append(f"words: {a_}.{b_} is {len(v)} characters; keep it under {n}")
    for k in ("goals", "blockers"):
        for i, v in enumerate(ws.get(k) or []):
            if len(v) > 90:
                warnings.append(f"words: workshop.{k}[{i}] is {len(v)} characters; keep each under 90")
        if not ws.get(k):
            warnings.append(f"workshop.{k}: none; slide 2 uses the generic lines")
    if len(agent1(spec)) > 45:
        warnings.append(f"words: the agent name '{agent1(spec)}' is over 45 characters; set a shorter useCase.name or workshop.agent1")
    e2, w2 = scan_customer_text(spec, P)
    errors += e2
    warnings += w2
    return errors, warnings


def read_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{os.path.basename(path)} is not valid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}")


def load_spec_input(spec_path, brief_path):
    base = read_json(spec_path) if spec_path else None
    if brief_path:
        brief = read_json(brief_path)
        return brief_to_spec(brief, base_spec=base)
    if base is None:
        raise ValueError("Provide a spec.json path, --brief <engagement-brief.json>, or both.")
    return base


def main():
    ap = argparse.ArgumentParser(description="Trusted Agents Workshop Builder (Ignite vNext)")
    ap.add_argument("cmd", choices=["init", "check", "build", "blueprint"])
    ap.add_argument("spec", nargs="?", default=None, help="Path to workshop spec.json (optional when --brief is supplied)")
    ap.add_argument("--brief", default=None, help="Optional Skill 1 engagement-brief.json to pre-populate the workshop spec")
    ap.add_argument("--out", default=None, help="init: output path for generated spec.json")
    ap.add_argument("--out-dir", default=None, help="build/blueprint: output directory")
    ap.add_argument("--export", default=None, help="blueprint: filled Blueprint Workbook (.xlsx or JSON export)")
    a = ap.parse_args()

    try:
        spec = load_spec_input(a.spec, a.brief)
    except Exception as exc:
        print(json.dumps({"errors": [str(exc)], "warnings": []}, indent=1))
        sys.exit(2)

    if a.cmd == "init":
        if not a.brief:
            print(json.dumps({"errors": ["init requires --brief <engagement-brief.json>"]}, indent=1))
            sys.exit(2)
        sl = slug((spec.get("customer") or {}).get("short") or (spec.get("customer") or {}).get("name"))
        dest = a.out or os.path.join("working", "twb", sl, "spec.json")
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        json.dump(spec, open(dest, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        errors, warnings = check(spec)
        print(json.dumps({"spec": dest, "errors": errors, "warnings": warnings}, indent=1, ensure_ascii=False))
        sys.exit(2 if errors else 0)

    errors, warnings = check(spec)
    res = {"errors": errors, "warnings": warnings}
    if a.cmd == "check" or errors:
        print(json.dumps(res, indent=1, ensure_ascii=False))
        sys.exit(2 if errors else 0)

    name = spec["customer"]["name"]
    sl = slug(spec["customer"].get("short") or name)
    out = a.out_dir or os.path.join("working", "twb", sl, "out")
    os.makedirs(out, exist_ok=True)

    if a.brief and not a.spec:
        resolved_spec_path = os.path.join(out, f"{sl}-resolved-spec.json")
        json.dump(spec, open(resolved_spec_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        res["resolvedSpec"] = resolved_spec_path

    if a.cmd == "blueprint":
        if not a.export:
            print(json.dumps({"errors": ["blueprint needs --export <workbook.xlsx | workbook-export.json>"]}, indent=1))
            sys.exit(2)
        import twb_blueprint
        docx_path = os.path.join(out, f"{name} Trusted Agents Blueprint.docx")
        bp = twb_blueprint.build(spec, a.export, os.path.join(out, "blueprint"), docx_path=docx_path)
        res["warnings"] += bp.pop("warnings", [])
        res.update({"blueprint": bp, "name": f"{name} Trusted Agents Blueprint.docx", "docx": docx_path})
        json.dump(res, open(os.path.join(out, "blueprint", "blueprint.json"), "w", encoding="utf-8"), indent=1, default=str)
        print(json.dumps(res, indent=1, default=str, ensure_ascii=False))
        return

    import twb_deck, twb_prep, twb_book
    deck_pptx = os.path.join(out, f"{name} Trusted Agents Workshop.pptx")
    book_xlsx = os.path.join(out, f"{name} Trusted Agents Blueprint Workbook.xlsx")
    prep_html = os.path.join(out, f"{sl}-workshop-prep-guide.html")
    env_html = os.path.join(out, f"{sl}-environment-build-guide.html")

    deck = twb_deck.build(spec, os.path.join(out, "deck"), pptx_path=deck_pptx)
    prep = twb_prep.build(spec, prep_html)
    env = twb_prep.build_env(spec, env_html)
    book = twb_book.build(spec, os.path.join(out, "workbook"), xlsx_path=book_xlsx)

    for part in (deck, book):
        res["warnings"] += part.get("warnings", [])
    res.update({
        "slug": sl,
        "agent": agent1(spec),
        "deck": deck,
        "prep": prep,
        "envGuide": env,
        "workbook": book,
        "outputs": {
            "pptx": deck_pptx,
            "xlsx": book_xlsx,
            "prepHtml": prep_html,
            "envHtml": env_html,
        },
        "names": {
            "deck": f"{name} Trusted Agents Workshop.pptx",
            "workbook": f"{name} Trusted Agents Blueprint Workbook.xlsx",
            "blueprint": f"{name} Trusted Agents Blueprint.docx",
            "prep": f"{sl}-workshop-prep-guide.html",
            "envGuide": f"{sl}-environment-build-guide.html",
        },
    })
    json.dump(res, open(os.path.join(out, "build.json"), "w", encoding="utf-8"), indent=1, default=str, ensure_ascii=False)
    print(json.dumps(res, indent=1, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()

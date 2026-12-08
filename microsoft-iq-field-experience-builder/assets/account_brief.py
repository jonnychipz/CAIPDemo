"""Account brief support for the seller edition (Microsoft internal): scaffold.py --account-brief and the demo's account-data gate.

An account brief (account-brief.json, kind microsoft-iq-account-brief) comes from the microsoft-iq-account-positioning skill: one
account's usage across services, the Microsoft IQ positioning framework applied to it, the seller's own Work IQ context and ranked
use cases. It is Microsoft Confidential. It focuses the Seller Prep Guide (internal) and steers the demo's scenario, but nothing
internal from it may reach the demo, which is shown to the customer.

  read_account_brief(path)                 the brief, checked; exits with the reason when it cannot be used
  apply_account_brief(d, g, b, role_given) fill demo.json (business fields only) and guide.json (P, W and the account parts of
                                           A, B, J, C, E, I and K); returns the REWRITE.md lines ("## From your account brief")
  leaks(b, text)                           [(what, value)] of the brief's internal content found in text (build_demo.py refuses
                                           to build a demo that carries any)"""
import json
import re
import sys

KIND = "microsoft-iq-account-brief"
IQN = {"work": "Work IQ", "fabric": "Fabric IQ", "foundry": "Foundry IQ", "web": "Web IQ"}
EXPERIENCES = ("console", "copilot", "teams", "website", "voice")
RUNTIMES = {"prompt": "Foundry prompt agent", "hosted": "Foundry hosted agent", "copilot-studio": "Copilot Studio agent"}
# words that only ever belong to internal preparation, never on a customer's screen
INTERNAL_WORDS = re.compile(r"\b(?:TPID|MSX|Microsoft Confidential|account positioning brief)\b", re.I)


def read_account_brief(path):
    try:
        b = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"--account-brief: cannot read {path}: {e}")
    if not isinstance(b, dict) or b.get("kind") != KIND or b.get("schemaVersion") != 1:
        sys.exit(f"--account-brief: {path} is not an account brief (kind {KIND}, schemaVersion 1); build it with microsoft-iq-account-positioning")
    bad = []
    A, H, P = b.get("account") or {}, b.get("handoff") or {}, b.get("positioning") or {}
    if not A.get("name"): bad.append("account.name is missing")
    U = H.get("useCases") or []
    if not U or not all(isinstance(u, dict) and u.get("name") for u in U): bad.append("handoff.useCases needs at least one named use case")
    if not isinstance(H.get("prepGuide"), dict): bad.append("handoff.prepGuide is missing")
    if (H.get("emphasis") or {}).get("lead") not in IQN: bad.append("handoff.emphasis.lead must be one of work, fabric, foundry, web")
    if not (P.get("archetype") or {}).get("name"): bad.append("positioning.archetype is missing")
    if b.get("classification") != "Microsoft Confidential": bad.append("classification must be Microsoft Confidential")
    if bad:
        sys.exit("--account-brief: the brief cannot be used:\n  - " + "\n  - ".join(bad) + "\nRebuild it with microsoft-iq-account-positioning (account.py build, then account.py check).")
    return b


def customer_name(b):
    return b["account"]["name"]


def _evidence(u):
    ev = [f"{x.get('title') or x.get('ref')} ({x.get('date')})" if x.get("date") else str(x.get("title") or x.get("ref")) for x in u.get("evidence") or []]
    return "; ".join(ev) if ev else "the archetype and the IQ patterns (no work-context evidence)"


def _agents(u):
    names = ", ".join(a.get("name", "") for a in u.get("agents") or [])
    iqs = ", ".join(IQN[x] for x in u.get("iqs") or [] if x in IQN)
    return " · ".join(x for x in (names, iqs) if x)


def apply_account_brief(d, g, b, role_given):
    """Fill what the account brief knows. The demo gets the use case, the persona's role and the lead experience only; the
    guide (Microsoft Confidential) gets the account positioning (P), the Work IQ context (W) and the account parts of A, B, J,
    C, E, I and K. Returns the REWRITE.md lines."""
    A, Pz, H, W = b["account"], b["positioning"], b["handoff"], b.get("workiq") or {}
    PG, U = H["prepGuide"], H["useCases"]
    top = U[0]
    M = d["meta"]
    M["useCase"] = top["name"]
    if A.get("fictional"):
        M["research"] = "fictional"
    role = ((top.get("personas") or [{}])[0] or {}).get("role")
    if role and not role_given:
        M["persona"]["role"] = role
    lead = top.get("leadExperience") if top.get("leadExperience") in EXPERIENCES else None
    if lead:
        E = d.setdefault("experiences", {})
        E["include"] = [lead] + [x for x in (E.get("include") or EXPERIENCES) if x != lead]
        E["lead"] = lead
    emph = H["emphasis"]
    when = b.get("generated", "")
    if isinstance(g, dict):
        gm = g.setdefault("meta", {})
        gm["tpid"] = A.get("tpid") or gm.get("tpid")
        if A.get("vertical") or A.get("industry"):
            gm["vertical"] = A.get("vertical") or A.get("industry")
        gm["useCase"] = top["name"]
        GA = g.setdefault("A", {})
        GA["snapshot"] = [{"label": x["label"], "value": x["value"]} for x in PG.get("snapshot") or []] or GA.get("snapshot")
        GA["leadIQ"] = IQN[emph["lead"]]
        GA["useCaseName"] = top["name"]
        GA["options"] = [{"name": u["name"], "seed": ("Your work context: " if H.get("useCasesBasis") == "work-context" else "Starter: ") + _evidence(u),
                          "agents": _agents(u), "why": u.get("why", ""), **({"chosen": True} if i == 0 else {})} for i, u in enumerate(U)]
        GA["selectionNote"] = ((H.get("useCasesNote") or "") + " Validate the use case with the account team before you show it.").strip()
        GB = g.setdefault("B", {})
        ops = PG.get("opportunities") or []
        GB["intro"] = (f"Open IQ milestones from MSX Insights (CAIP ACR & Pipeline), as visible to the preparer, from the account brief of {when}."
                       if ops else f"No open IQ milestone for this account in the account brief of {when} (MSX Insights, CAIP ACR & Pipeline).")
        GB["opportunities"] = [{k: o.get(k, "") for k in ("name", "stage", "area", "play", "pipe")} for o in ops]
        GB["usageHeadline"] = list(PG.get("usageHeadline") or [])
        GB["notes"] = [f"From the account brief of {when} (microsoft-iq-account-positioning); last closed month "
                       f"{((b.get('run') or {}).get('period') or {}).get('lastClosedMonthName', '')}. Usage only: no quota, targets or attainment."]
        u6 = PG.get("usage6m") or {}
        GJ = g.setdefault("J", {})
        if u6.get("series"):
            GJ.update({"intro": f"ACR by service for the last six closed months, from the account brief of {when}.", "months": u6["months"],
                       "series": [{"name": s["name"], "source": s["source"], "unit": s.get("unit", "$"), "values": s["values"]} for s in u6["series"]],
                       "readout": [], "notes": ["From MSX Insights and the internal Power BI models as visible to the preparer. Usage only: no quota, targets or attainment."]})
        else:
            GJ.update({"intro": f"No ACR in the last six closed months for the services the brief reads (account brief of {when}).", "series": [], "readout": [],
                       "notes": ["Usage only: no quota, targets or attainment."]})
        GC = g.setdefault("C", {})
        if PG.get("discovery"):
            GC["priority"] = [{"q": x["q"], "listen": x.get("listen", "")} for x in PG["discovery"][:8]]
        GE = g.setdefault("E", {})
        if PG.get("talkTrack"):
            paras = list(GE.get("paras") or [])
            GE["paras"] = paras[:1] + [f"**For {A['name']}:** {t}" for t in PG["talkTrack"]] + paras[1:]
        GI = g.setdefault("I", {})
        if PG.get("objections"):
            GI["faq"] = [{"q": o["q"], "a": o["a"]} for o in PG["objections"]] + list(GI.get("faq") or [])
        GK = g.setdefault("K", {})
        if PG.get("engagement"):
            GK["workshop"] = list(PG["engagement"])
        mo = Pz.get("motions") or {}
        en = Pz.get("engagement") or {}
        g["P"] = {
            "account": {k: A.get(k, "") for k in ("name", "tpid", "ou", "segment", "vertical", "industry")}, "generated": when,
            "period": (b.get("run") or {}).get("period") or {},
            "archetype": {k: (Pz.get("archetype") or {}).get(k, "") for k in ("key", "name", "short", "color", "rule", "why")},
            "tier": Pz.get("tier"), "tierText": Pz.get("tierText", ""), "entryIq": Pz.get("entryIq", ""), "entryName": Pz.get("entryName", ""),
            "entryQuestion": Pz.get("entryQuestion", ""), "opener": Pz.get("opener", ""),
            "layers": [{k: L.get(k) for k in ("name", "level", "evidence", "next")} for L in Pz.get("layers") or []],
            "usage": [{"name": s.get("n"), "metrics": [{k: m.get(k) for k in ("label", "display", "collected", "source", "period")} for m in s.get("metrics") or []]}
                      for s in (b.get("usage") or {}).get("services") or []],
            "plays": [{"name": p.get("name"), "line": p.get("line")} for p in Pz.get("usagePlays") or []],
            "frontier": [{"name": p.get("name"), "d": p.get("d", "")} for p in Pz.get("frontierPlays") or []],
            "patterns": [{k: p.get(k) for k in ("name", "iqs", "why", "status")} for p in Pz.get("patterns") or []],
            "otherIqs": [{"name": x.get("name"), "adds": x.get("adds")} for x in Pz.get("otherIqs") or []],
            "motions": {"items": [{k: m.get(k) for k in ("name", "why", "line")} for m in mo.get("items") or []], "asOf": mo.get("asOf", ""),
                        "path": (mo.get("path") or {}).get("t", "")},
            "pipeline": {k: (Pz.get("pipeline") or {}).get(k) for k in ("stateName", "caseName", "caseText", "open")},
            "engagement": {"module": en.get("module", ""), "path": en.get("path", ""), "stages": [{k: s.get(k) for k in ("k", "s", "d")} for s in en.get("stages") or []]},
            "nextSteps": list(Pz.get("nextSteps") or []),
            "emphasis": {"order": [IQN[x] for x in emph.get("order") or [] if x in IQN], "why": emph.get("why", "")},
            "priority": (Pz.get("priority") or {}).get("why", ""),
            "sources": [{k: s.get(k) for k in ("name", "workspace", "collected")} for s in (b.get("run") or {}).get("sources") or []]}
        rw = (b.get("run") or {}).get("workiq") or {}
        g["W"] = ({"collected": True, "summary": W.get("summary", ""), "window": rw.get("window") or {}, "calls": rw.get("calls") or {}, "skipped": rw.get("skipped") or {},
                   **{k: list(W.get(k) or []) for k in ("timeline", "stakeholders", "asks", "decisions", "followUps", "documents", "positioned")}}
                  if W.get("collected") else {"collected": False, "why": W.get("why") or "Work IQ was not read for the account brief."})
    lines = ["## From your account brief", "",
             f"`--account-brief` focused this build on **{A['name']}** ({Pz['archetype']['name']}; entry IQ {Pz.get('entryName') or 'none yet'}). "
             f"It set `meta.useCase` to the top use case, **{top['name']}**" + (f", the persona's role ({M['persona'].get('role', '')})" if role and not role_given else "")
             + (f" and the lead experience (`experiences.lead`: {lead})" if lead else "") + ". In guide.json it filled the account positioning (`P`), your Work IQ "
             "context (`W`) and the account parts of A (snapshot, lead IQ, use cases considered), B (open IQ milestones, usage headline), J (six months of "
             "usage), C (the questions to ask first), E (the talk track), I (objections) and K (the engagement path).", "",
             "**Internal stays internal.** The demo is shown to the customer: never put the brief's usage numbers, its archetype, the TPID, MSX ids or "
             "anything from your Work IQ context (people, meetings, threads, documents) into `demo.json`. People in the demo stay fictional. "
             "`build_demo.py` reads `account-brief.json` in this folder and refuses to build a demo that carries any of it.", "",
             f"- **IQ emphasis** (lead with it in the scenario, the agents' IQs and How it works): {' → '.join(IQN[x] for x in emph.get('order') or [] if x in IQN)}. {emph.get('why', '')}",
             f"- **Use cases** ({'from your work context' if H.get('useCasesBasis') == 'work-context' else 'starters: Work IQ found nothing about the account'}); the first is this demo's:"]
    for i, u in enumerate(U):
        lines.append(f"  {i + 1}. **{u['name']}**" + (f" ({u['department']})" if u.get("department") else "") + f": {u.get('why', '')}")
    ag = top.get("agents") or []
    if ag:
        lines.append("- **Agents the brief suggests for the first use case** (design the team from the process; a starting point, not a template): " + "; ".join(
            f"{a.get('name')} ({RUNTIMES.get(a.get('runtime'), a.get('runtime'))}{', ' + a['framework'] if a.get('framework') else ''}; "
            f"{', '.join(IQN.get(x, x) for x in a.get('iqs') or [])}{'; approval: ' + a['approval'] if a.get('approval') else ''})" for a in ag)
            + ". Keep at least one Foundry agent and one Copilot Studio agent.")
    orch = top.get("orchestration") or {}
    if orch.get("how"):
        lines.append(f"- **Orchestration:** {orch.get('pattern', '')}: {orch['how']}")
    if top.get("personas"):
        lines.append("- **Personas:** " + ", ".join(p.get("role", "") for p in top["personas"]) + ". Give each a fictional name.")
    lines.append("- **The prep guide:** rewrite A's summary and narrative, the FY27 conversation, D, H, L and M for this account and use case; P and W are filled from the brief and render as their own sections.")
    return lines + [""]


def _num_tokens(m):
    v, f, disp = m.get("value"), m.get("format"), str(m.get("display") or "")
    if not m.get("collected") or not isinstance(v, (int, float)) or isinstance(v, bool):
        return []
    if (f == "n" and v >= 1000) or (f == "$" and v >= 10000) or (f == "k" and v >= 1e6):
        return [disp] + ([str(int(round(v)))] if f == "n" and v >= 10000 else [])
    return []


def leaks(b, text):
    """The brief's internal content found in text: [(what, value)]. Use-case names, departments and roles are the scenario and
    may appear; usage numbers, the archetype, the TPID, MSX ids and names, and Work IQ people, meetings, threads and documents
    may not."""
    found, low = [], text.lower()

    def has(tok):
        return bool(tok) and re.search(r"(?<![\w$.,])" + re.escape(tok) + r"(?![\w,])", text, re.I) is not None
    A, Pz, W = b.get("account") or {}, b.get("positioning") or {}, b.get("workiq") or {}
    t = str(A.get("tpid") or "")
    if len(t) >= 5 and has(t):
        found.append(("TPID", t))
    m = INTERNAL_WORDS.search(text)
    if m:
        found.append(("internal word", m.group(0)))
    ar = Pz.get("archetype") or {}
    for tok in sorted({ar.get("name") or "", ar.get("short") if ar.get("short") and ("IQ" in ar["short"] or "-" in ar["short"]) else ""} - {""}):
        if has(tok):
            found.append(("archetype", tok))
    for s in (b.get("usage") or {}).get("services") or []:
        for mt in s.get("metrics") or []:
            for tok in _num_tokens(mt):
                if has(tok):
                    found.append(("usage: " + str(mt.get("label")), tok))
    for ms in (Pz.get("pipeline") or {}).get("milestones") or []:
        if ms.get("id") and len(str(ms["id"])) >= 6 and has(str(ms["id"])):
            found.append(("MSX milestone", ms["id"]))
        if ms.get("name") and len(str(ms["name"])) >= 16 and str(ms["name"]).lower() in low:
            found.append(("MSX milestone", ms["name"]))
    for x in A.get("msxAccounts") or []:
        if x.get("id") and len(str(x["id"])) >= 6 and has(str(x["id"])):
            found.append(("MSX account", x["id"]))
    for p in W.get("stakeholders") or []:
        nm = str(p.get("name") or "").strip()
        if " " in nm and has(nm):
            found.append(("Work IQ person", nm))
    for k, what in (("timeline", "Work IQ meeting or thread"), ("documents", "Work IQ document")):
        for x in W.get(k) or []:
            ti = str(x.get("title") or "")
            if len(ti) >= 16 and ti.lower() in low:
                found.append((what, ti))
    for k in ("asks", "decisions", "followUps", "positioned"):
        for x in W.get(k) or []:
            tx = str(x.get("text") or x.get("what") or "")
            if len(tx) >= 24 and tx.lower() in low:
                found.append((f"Work IQ {k}", tx[:60]))
    seen, out = set(), []
    for w, v in found:
        if (w, str(v)) not in seen:
            seen.add((w, str(v)))
            out.append((w, v))
    return out

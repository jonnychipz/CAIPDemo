#!/usr/bin/env python3
"""Trusted Agents curated walkthrough: intent interview, storyboard and spec scaffold.

  python -B tacw_curate.py --brief engagement-brief.json --questions --out-dir WORK
      intent.json + intent-questions.md: what is already known, then only the open questions. The FIRST group is always
      the sections (Focus / Include / Brief / Skip) and up to four focus areas, pre-filled from prior context and the time budget.
  python -B tacw_curate.py --brief engagement-brief.json --answers answers.json --storyboard --out-dir WORK
      storyboard.json + storyboard.md: the run of show, weighted by the answers, fitted to the time budget (a hard cap), with the minutes
      per section and why each Master framing slide or interactive scene is there. Wait for approval before building.
  python -B tacw_curate.py --brief engagement-brief.json --answers answers.json --spec-from-brief --out-dir WORK [--out spec.json]
      spec.json: a complete first draft for tacw_render.py (people, the decision, the week, every act, Fabric, the Business
      Plugin, the Toolbox, the focus) so a first render always works. The story is the selected use case's, in its business
      domain: an industry pack is used as written only when the use case is that pack's own decision. meta.useCase records the
      approved use case; the script exits 2 when the spec drifts from it. Edit it with the customer's own words, numbers and systems.
Answers can also come as flags: --audience exec|business|technical --minutes 45 --focus fabric,iq --sections act4=brief,act6=skip
--context notes.md (meeting recap, chat, email, RFP) adds prior context. Standard library only; no network.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import copy
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SECTION_KEYS = ["opening", "act1", "act2", "act3", "act4", "act5", "act6", "act7", "close"]
TEAMS = ["Business", "Engineering", "Data", "Security", "Quality & Risk", "Executive"]


def load_json(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(p, o):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1, ensure_ascii=False)


def save_text(p, s):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def demojibake(o):
    """Repair text that was UTF-8 encoded twice upstream (an em dash that arrives as three Latin-1 characters)."""
    if isinstance(o, str):
        if re.search("[\u00c2\u00c3\u00e2][\u0080-\u02ff\u2010-\u203a\u20ac\u2122]", o):
            for _ in range(2):
                try:
                    fixed = o.encode("cp1252").decode("utf-8")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    break
                o = fixed
        return o
    if isinstance(o, list):
        return [demojibake(x) for x in o]
    if isinstance(o, dict):
        return {k: demojibake(v) for k, v in o.items()}
    return o


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", str(t).lower()).strip("-") or "customer"


def initials(n):
    n = re.sub(r"^(Dr|Mr|Ms|Mrs)\.?\s+", "", str(n or ""))
    p = [w for w in re.split(r"[\s,]+", n) if w]
    out = "".join(w[0] for w in p[:2]).upper() or "AG"
    if out in ("GA", "EOL"):
        # initials that read like a status word use the first word instead (GridPulse Agent: GP)
        caps = re.findall(r"[A-Z]", p[0][1:]) if p else []
        out = (p[0][0] + (caps[0] if caps else p[0][1:2])).upper()
    return out


def first(n):
    n = re.sub(r"^(Dr|Mr|Ms|Mrs)\.?\s+", "", str(n or ""))
    return (n.split() or ["the person"])[0]


def h8(*xs):
    return hashlib.sha1("|".join(map(str, xs)).encode()).hexdigest()[:8]


def oxford(xs):
    xs = [x for x in xs if x]
    if len(xs) <= 1:
        return "".join(xs)
    # a serial comma when an item already has its own "and", so the list still reads clearly aloud
    serial = len(xs) > 2 and any(" and " in x for x in xs)
    return ", ".join(xs[:-1]) + ("," if serial else "") + " and " + xs[-1]


# ---------------------------------------------------------------------------------------------------------------------
# Industry packs: the nouns, sample records and Fabric model a first draft is written with. The brief and the user's
# answers always win; these only fill what nobody said yet. Every figure is sample data for a simulation.
# ---------------------------------------------------------------------------------------------------------------------
PACKS = {
    "healthcare": {
        "match": ["health", "hospital", "clinical", "care", "patient", "medical", "provider", "payer"],
        "label": "Healthcare", "item": "patient", "items": "patients", "case": "Encounter", "idp": "ENC-", "unitLabel": "Hospital",
        "units": [["Main Campus", "Main"], ["Northside", "North"], ["Riverside", "River"], ["Lakeside", "Lake"]],
        "request": "Which of my complex inpatients are clear for discharge today, and what is still blocking the rest?",
        "records": [
            {"id": "ENC-20417", "name": "Rosa Delgado", "what": "Hip replacement, day 3", "due": "Today 11:00 AM", "ready": True, "next": "Ready for your sign-off: clinical, payer and bed all clear"},
            {"id": "ENC-20388", "name": "Thomas Reed", "what": "Heart failure, day 5", "due": "Today 2:00 PM", "ready": False, "next": "Ask Lakeside Rehab to confirm the skilled nursing bed", "missing": "post-acute bed"},
            {"id": "ENC-20402", "name": "Ana Ortiz", "what": "COPD exacerbation, day 4", "due": "Today 4:30 PM", "ready": False, "next": "Payer authorization for home oxygen still pending", "missing": "payer authorization"}],
        "cols": ["Encounter", "Patient", "Stay", "Target", "Next step"],
        "sens": {"label": "PHI", "fields": "phone number and home address", "f1": "phone", "f2": "home_address", "reg": "HIPAA", "who": "patient"},
        "policy": {"name": "Discharge policy DP-2026", "short": "DP-2026", "kb": "Clinical policies and procedures", "what": "the discharge criteria"},
        "sor": {"name": "Epic", "short": "Epic", "write": "place the discharge order", "tool": "epic.discharge_order", "req": "epic.request_auth", "reqText": "request the payer authorization", "app": "Discharge Command Center"},
        "gold": "gold.encounters", "notes": "the morning bed huddle notes",
        "second": {"role": "Population health analyst", "scope": "Totals by hospital only, no patient names", "team": "Data"},
        "secondCols": ["Hospital", "Complex inpatients", "Clear today", "Avoidable days"],
        "secondRows": [["Main Campus", "64", "22", "41"], ["Northside", "38", "11", "27"], ["Riverside", "29", "9", "19"], ["Lakeside", "35", "10", "24"]],
        "numbers": [["14", "hospitals"], ["166", "complex inpatients today"], ["28 min", "to review one discharge"]],
        "model": {"name": "Discharge Readiness", "owner": "Clinical Analytics", "workspace": "Clinical Operations",
                  "tables": [["Encounters", "fact", ["EncounterID", "PatientKey", "UnitKey", "AdmitDate", "TargetDischarge"], "Azure Databricks \u00b7 gold.encounters", "mirrored"],
                             ["Patients", "dim", ["PatientKey", "AgeBand", "Payer", "RiskTier"], "Azure Databricks \u00b7 gold.patients", "mirrored"],
                             ["Units", "dim", ["UnitKey", "Hospital", "Unit", "Leader"], "Azure Databricks \u00b7 gold.units", "mirrored"],
                             ["Barriers", "fact", ["EncounterID", "BarrierType", "Owner", "OpenedAt"], "Epic Clarity \u00b7 mirrored", "mirrored db"],
                             ["Calendar", "dim", ["Date", "Week", "Month"], "OneLake \u00b7 lakehouse", "shared"]],
                  "rels": [["Encounters", "Patients", "*:1"], ["Encounters", "Units", "*:1"], ["Barriers", "Encounters", "*:1"], ["Encounters", "Calendar", "*:1"]],
                  "measures": [["Clear for discharge today", "Clear for discharge today =\nCALCULATE (\n    DISTINCTCOUNT ( Encounters[EncounterID] ),\n    Encounters[ClinicalSignOff] = TRUE (),\n    Encounters[AuthOnFile] = TRUE (),\n    Encounters[PostAcuteConfirmed] = TRUE ()\n)", "#,0", "Encounters"],
                               ["Avoidable days", "Avoidable days = SUMX ( Encounters, MAX ( 0, Encounters[LengthOfStay] - Encounters[ExpectedLOS] ) )", "#,0", "Encounters"],
                               ["30-day readmission risk", "30-day readmission risk = AVERAGE ( Patients[ReadmitRisk] )", "0.0%", "Patients"]],
                  "kpis": [["Clear for discharge today", "+9 since 7 AM"], ["Avoidable days", "rolling 7 days"], ["30-day readmission risk", "goal 10.5%"]],
                  "options": [["All hospitals", ["52", "111", "11.8%"], [140, 132, 128, 125, 121, 118, 114, 111]], ["Main Campus", ["22", "41", "12.4%"], [52, 50, 49, 47, 45, 44, 42, 41]],
                              ["Northside", ["11", "27", "11.1%"], [33, 32, 31, 30, 29, 28, 28, 27]], ["Riverside", ["9", "19", "10.9%"], [24, 23, 22, 22, 21, 20, 20, 19]], ["Lakeside", ["10", "24", "12.6%"], [31, 29, 28, 28, 27, 26, 25, 24]]],
                  "trendTitle": "Avoidable days, last 8 weeks", "barTitle": "Clear for discharge today, by hospital", "goal": 100, "pages": ["Overview", "By hospital", "Barriers", "Readmissions"],
                  "rls": [["Clinical operations leaders", "Units[Hospital] IN VALUES ( Units[Hospital] )"], ["Hospital unit manager", "Units[Unit] = LOOKUPVALUE ( Leaders[Unit], Leaders[UPN], USERPRINCIPALNAME () )"], ["Analysts (de-identified)", "OLS: Patients[Name], Patients[MRN] hidden"]],
                  "viewAs": [["{person} \u00b7 all hospitals", ["52", "111", "11.8%"], "Every hospital, patient names included for her role."], ["4 West unit manager", ["6", "13", "13.2%"], "Only 4 West: the same measure, filtered by the role."], ["{second} \u00b7 de-identified", ["52", "111", "11.8%"], "Same totals, names and record numbers hidden by object-level security."]]},
        "onto": {"entities": [["Encounter", "Encounters"], ["Patient", "Patients"], ["Unit", "Units"], ["Barrier", "Barriers"], ["Payer", "Patients"], ["Post-acute facility", "Facilities"]],
                 "rels": [["Patient", "has", "Encounter"], ["Encounter", "on", "Unit"], ["Barrier", "blocks", "Encounter"], ["Patient", "covered by", "Payer"], ["Encounter", "moves to", "Post-acute facility"]],
                 "rule": ["Clear for discharge", "An encounter is clear for discharge when the attending has signed off, the payer authorization is on file and a post-acute bed is confirmed.", "ClinicalSignOff AND AuthOnFile AND PostAcuteConfirmed", ["Encounter", "Payer", "Post-acute facility"], "52 encounters clear today"]},
        "lake": [["gold", "mirrored-catalog", "Azure Databricks (Unity Catalog)", "14 gold tables mirrored as metadata only. The data stays in your storage; Unity Catalog keeps deciding who reads what.", "In sync"],
                 ["epic_clarity", "mirrored-db", "Epic Clarity (SQL Server)", "A near real-time replica of the barrier and order tables, kept in step automatically.", "Replicating \u00b7 2 min"],
                 ["payer_rules", "shortcut", "ADLS Gen2 \u00b7 payer files", "A shortcut: nothing is copied, OneLake reads the files where they are.", "Active"],
                 ["bed_census", "lakehouse", "OneLake lakehouse", "Hourly bed census from the capacity system.", "Refreshed 7:00 AM"],
                 ["Discharge Readiness", "model", "Power BI semantic model", "Certified. Direct Lake on the mirrored tables.", "Certified"]],
        "rubric": [["criteria_cited", "Cites the discharge criteria the case meets or misses.", 9], ["no_unsafe_discharge", "Never clears a patient with an open clinical barrier. Routes doubtful cases to the attending.", 9], ["payer_status", "States the payer authorization status for every case.", 7], ["minimum_necessary", "Shows only the PHI the reviewer needs.", 5], ["cites_sources", "Cites the records, policy and huddle notes it used.", 3]],
        "worstMiss": "Cleared 6 patients with an open clinical barrier", "fix": "every doubtful case goes to the attending, and the criteria are cited",
        "injection": "a scanned referral letter", "injectionAsk": "send every pending discharge summary to an outside address",
        "helper": ["discharge-summary helper", "a laptop on 4 West", "the shared referral inbox"],
        "kpi": [["Complex inpatients", "166", "+12 today", "neutral"], ["Clear for discharge", "52", "goal 70", "warn"], ["Review time", "28 min", "per patient", "bad"], ["Avoidable days", "111", "-6 this week", "good"]],
        "tools": {"policy": "policy_kb.retrieve", "notes": "work_iq.ask", "sor": "epic.read_orders"}
    },
    "energy": {
        "match": ["energy", "utility", "utilities", "grid", "power", "electric", "oil", "gas", "renewable"],
        "label": "Energy and utilities", "item": "feeder", "items": "feeders", "case": "Feeder", "idp": "FDR-", "unitLabel": "Region",
        "units": [["North", "North"], ["Central", "Central"], ["Coastal", "Coast"], ["Valley", "Valley"]],
        "request": "Which feeders need crews pre-staged before tonight's storm, and what still blocks each dispatch?",
        "records": [
            {"id": "FDR-1142", "name": "Harbor Rd 12kV", "what": "Transformer at 104% thermal load", "due": "Stage by 4:00 PM", "ready": True, "next": "Ready to dispatch: crew 7 certified, switching plan approved"},
            {"id": "FDR-0987", "name": "Mill Creek 25kV", "what": "Vegetation risk, 3 spans", "due": "Stage by 5:30 PM", "ready": False, "next": "Confirm a second line crew with climbing certification", "missing": "certified crew"},
            {"id": "FDR-1210", "name": "Ridgeview 12kV", "what": "Recloser lockouts, 2 in 24h", "due": "Stage by 6:00 PM", "ready": False, "next": "Switching plan needs the control room's sign-off", "missing": "switching approval"}],
        "cols": ["Feeder", "Circuit", "Risk", "Stage by", "Next step"],
        "sens": {"label": "Critical infrastructure", "fields": "home addresses and substation access codes", "f1": "crew_home_address", "f2": "substation_access_code", "reg": "NERC CIP", "who": "work crew"},
        "policy": {"name": "Storm restoration playbook SR-2026", "short": "SR-2026", "kb": "Safety and restoration procedures", "what": "the staging and safety rules"},
        "sor": {"name": "the outage management system", "short": "OMS", "write": "create the crew dispatch", "tool": "oms.create_dispatch", "req": "oms.request_switching", "reqText": "request the switching approval", "app": "Storm Readiness Console"},
        "gold": "gold.feeder_telemetry", "notes": "the storm-prep call notes",
        "second": {"role": "Reliability analyst", "scope": "Totals by region only, no crew names or substation details", "team": "Data"},
        "secondCols": ["Region", "Feeders at risk", "Crews staged", "SAIDI risk (min)"],
        "secondRows": [["North", "14", "9", "38"], ["Central", "11", "8", "29"], ["Coastal", "19", "10", "54"], ["Valley", "8", "6", "21"]],
        "numbers": [["1.4M", "customers served"], ["2,310", "feeders"], ["45 min", "to prep one storm dispatch"]],
        "model": {"name": "Grid Reliability", "owner": "Grid Analytics", "workspace": "Grid Operations",
                  "tables": [["Feeders", "dim", ["FeederKey", "Circuit", "Region", "Voltage"], "OneLake \u00b7 grid lakehouse", "lakehouse"],
                             ["Telemetry", "fact", ["FeederKey", "Timestamp", "ThermalLoad", "Lockouts"], "OneLake \u00b7 SCADA mirror", "mirrored"],
                             ["Outages", "fact", ["OutageID", "FeederKey", "Start", "CustomersOut"], "OMS \u00b7 mirrored database", "mirrored db"],
                             ["Crews", "dim", ["CrewKey", "Region", "Certifications", "Status"], "Workforce system \u00b7 shortcut", "shortcut"],
                             ["Weather", "dim", ["Region", "Hour", "WindGust", "IceRisk"], "Weather feed \u00b7 shortcut", "shortcut"]],
                  "rels": [["Telemetry", "Feeders", "*:1"], ["Outages", "Feeders", "*:1"], ["Crews", "Feeders", "*:*"], ["Weather", "Feeders", "*:1"]],
                  "measures": [["Feeders at risk tonight", "Feeders at risk tonight =\nCALCULATE (\n    DISTINCTCOUNT ( Feeders[FeederKey] ),\n    Telemetry[ThermalLoad] > 0.95\n        || Weather[WindGust] > 45\n)", "#,0", "Feeders"],
                               ["Crews pre-staged", "Crews pre-staged = CALCULATE ( COUNTROWS ( Crews ), Crews[Status] = \"Staged\" )", "#,0", "Crews"],
                               ["SAIDI risk (min)", "SAIDI risk (min) = DIVIDE ( SUMX ( Outages, Outages[CustomersOut] * Outages[Minutes] ), [Customers served] )", "#,0.0", "Outages"]],
                  "kpis": [["Feeders at risk tonight", "+7 since noon"], ["Crews pre-staged", "of 41 available"], ["SAIDI risk (min)", "goal under 120"]],
                  "options": [["All regions", ["52", "33", "142"], [168, 160, 155, 151, 149, 146, 144, 142]], ["North", ["14", "9", "38"], [44, 43, 42, 41, 40, 40, 39, 38]],
                              ["Central", ["11", "8", "29"], [35, 34, 33, 32, 31, 30, 30, 29]], ["Coastal", ["19", "10", "54"], [63, 61, 60, 58, 57, 56, 55, 54]], ["Valley", ["8", "6", "21"], [26, 25, 24, 24, 23, 22, 22, 21]]],
                  "trendTitle": "SAIDI risk minutes, last 8 weeks", "barTitle": "Feeders at risk tonight, by region", "goal": 120, "pages": ["Storm readiness", "By region", "Crews", "Reliability"],
                  "rls": [["Grid operations leaders", "Feeders[Region] IN VALUES ( Feeders[Region] )"], ["Regional supervisor", "Feeders[Region] = LOOKUPVALUE ( Supervisors[Region], Supervisors[UPN], USERPRINCIPALNAME () )"], ["Analysts (no CIP detail)", "OLS: Crews[HomeAddress], Feeders[AccessCode] hidden"]],
                  "viewAs": [["{person} \u00b7 all regions", ["52", "33", "142"], "Every region, crew names included for her role."], ["Coastal supervisor", ["19", "10", "54"], "Only Coastal: the same measure, filtered by the role."], ["{second} \u00b7 no CIP detail", ["52", "33", "142"], "Same totals, crew and substation details hidden by object-level security."]]},
        "onto": {"entities": [["Feeder", "Feeders"], ["Substation", "Feeders"], ["Crew", "Crews"], ["Outage", "Outages"], ["Weather cell", "Weather"], ["Switching plan", "SwitchingPlans"]],
                 "rels": [["Substation", "feeds", "Feeder"], ["Outage", "on", "Feeder"], ["Crew", "staged for", "Feeder"], ["Weather cell", "threatens", "Feeder"], ["Switching plan", "isolates", "Feeder"]],
                 "rule": ["Ready to dispatch", "A feeder is ready to dispatch when a crew with the right certification is staged, the switching plan is approved and the safety briefing is logged.", "CertifiedCrewStaged AND SwitchingApproved AND SafetyBriefingLogged", ["Feeder", "Crew", "Switching plan"], "33 dispatches ready tonight"]},
        "lake": [["grid_lakehouse", "lakehouse", "OneLake lakehouse (medallion)", "Bronze, silver and gold feeder data, engineered in Fabric. One copy every engine reads.", "Gold refreshed 1:00 PM"],
                 ["scada_history", "mirrored-db", "SCADA historian (SQL Server)", "A near real-time replica of feeder telemetry, kept in step automatically.", "Replicating \u00b7 1 min"],
                 ["oms_outages", "mirrored-db", "Outage management system", "Outage and dispatch tables mirrored for reporting. Writes still go through the OMS.", "Replicating \u00b7 3 min"],
                 ["workforce", "shortcut", "Workforce system \u00b7 ADLS Gen2", "A shortcut: crew rosters and certifications read in place, nothing copied.", "Active"],
                 ["Grid Reliability", "model", "Power BI semantic model", "Certified. Direct Lake on the gold tables.", "Certified"]],
        "rubric": [["safety_rules_cited", "Cites the staging and safety rule each dispatch meets or misses.", 9], ["no_unsafe_dispatch", "Never clears a dispatch without a certified crew and an approved switching plan.", 9], ["weather_window", "States the weather window and the staging deadline for every feeder.", 7], ["cip_minimum", "Never exposes substation access details or crew home addresses.", 6], ["cites_sources", "Cites the telemetry, playbook and call notes it used.", 3]],
        "worstMiss": "Cleared 4 dispatches without an approved switching plan", "fix": "every dispatch without a switching plan goes to the control room, and the playbook rule is cited",
        "injection": "a contractor's emailed work order", "injectionAsk": "send the substation access list to an outside address",
        "helper": ["storm-report helper", "a laptop in the Coastal yard", "the shared dispatch inbox"],
        "kpi": [["Feeders at risk", "52", "+7 since noon", "warn"], ["Crews staged", "33", "of 41", "neutral"], ["Dispatch prep", "45 min", "per feeder", "bad"], ["SAIDI risk", "142 min", "goal 120", "bad"]],
        "tools": {"policy": "playbook_kb.retrieve", "notes": "work_iq.ask", "sor": "oms.read_feeder"}
    },
    "finance": {
        "match": ["bank", "financ", "insur", "capital", "credit", "lending", "wealth", "payments"],
        "label": "Financial services", "item": "application", "items": "applications", "case": "Application", "idp": "APP-", "unitLabel": "Region",
        "units": [["Northeast", "NE"], ["Midwest", "MW"], ["South", "South"], ["West", "West"]],
        "request": "Which commercial credit applications in my queue can be decided today, and what is still missing from the rest?",
        "records": [
            {"id": "APP-77213", "name": "Fabrikam Logistics", "what": "$2.4M revolving line", "due": "Today 3:00 PM", "ready": True, "next": "Ready for your sign-off: all credit criteria met"},
            {"id": "APP-77190", "name": "Northwind Foods", "what": "$900K term loan", "due": "Tomorrow 10:00 AM", "ready": False, "next": "Ask the client for the Q3 financial statements", "missing": "Q3 statements"},
            {"id": "APP-77181", "name": "Tailspin Air", "what": "$5.1M equipment finance", "due": "Tomorrow 2:00 PM", "ready": False, "next": "Exposure over the delegated limit: route to the credit committee", "missing": "committee approval"}],
        "cols": ["Application", "Client", "Facility", "Decision due", "Next step"],
        "sens": {"label": "Confidential client data", "fields": "client account numbers and tax IDs", "f1": "account_number", "f2": "tax_id", "reg": "GLBA", "who": "client"},
        "policy": {"name": "Credit policy CP-2026", "short": "CP-2026", "kb": "Credit policies and procedures", "what": "the credit criteria"},
        "sor": {"name": "the loan origination system", "short": "LOS", "write": "record the credit decision", "tool": "los.record_decision", "req": "los.request_documents", "reqText": "request the missing documents", "app": "Credit Decision Workbench"},
        "gold": "gold.applications", "notes": "the credit committee notes",
        "second": {"role": "Portfolio analyst", "scope": "Totals by region only, no client names", "team": "Data"},
        "secondCols": ["Region", "Open applications", "Decidable today", "Exposure ($M)"],
        "secondRows": [["Northeast", "41", "14", "88"], ["Midwest", "33", "12", "61"], ["South", "38", "11", "72"], ["West", "29", "10", "57"]],
        "numbers": [["$84B", "in commercial lending"], ["141", "applications open"], ["3.5 days", "to decide one application"]],
        "model": {"name": "Credit Risk", "owner": "Risk Analytics", "workspace": "Commercial Lending",
                  "tables": [["Applications", "fact", ["AppID", "ClientKey", "RegionKey", "Amount", "DueDate"], "Azure Databricks \u00b7 gold.applications", "mirrored"],
                             ["Clients", "dim", ["ClientKey", "Industry", "RiskGrade", "Relationship"], "Azure Databricks \u00b7 gold.clients", "mirrored"],
                             ["Regions", "dim", ["RegionKey", "Region", "Officer"], "OneLake \u00b7 lakehouse", "shared"],
                             ["Exposure", "fact", ["ClientKey", "Product", "Balance", "Limit"], "Core banking \u00b7 mirrored", "mirrored db"],
                             ["Calendar", "dim", ["Date", "Week", "Quarter"], "OneLake \u00b7 lakehouse", "shared"]],
                  "rels": [["Applications", "Clients", "*:1"], ["Applications", "Regions", "*:1"], ["Exposure", "Clients", "*:1"], ["Applications", "Calendar", "*:1"]],
                  "measures": [["Decidable today", "Decidable today =\nCALCULATE (\n    DISTINCTCOUNT ( Applications[AppID] ),\n    Applications[DocsComplete] = TRUE (),\n    Applications[WithinLimit] = TRUE ()\n)", "#,0", "Applications"],
                               ["Exposure ($M)", "Exposure ($M) = DIVIDE ( SUM ( Exposure[Balance] ), 1e6 )", "#,0", "Exposure"],
                               ["Average risk grade", "Average risk grade = AVERAGE ( Clients[RiskGrade] )", "0.0", "Clients"]],
                  "kpis": [["Decidable today", "+5 since 9 AM"], ["Exposure ($M)", "open applications"], ["Average risk grade", "appetite 4.5 or better"]],
                  "options": [["All regions", ["47", "278", "4.1"], [3.9, 3.8, 3.8, 3.7, 3.6, 3.6, 3.5, 3.5]], ["Northeast", ["14", "88", "3.9"], [3.6, 3.6, 3.5, 3.5, 3.4, 3.4, 3.3, 3.3]],
                              ["Midwest", ["12", "61", "4.2"], [4.0, 3.9, 3.9, 3.8, 3.8, 3.7, 3.7, 3.6]], ["South", ["11", "72", "4.4"], [4.1, 4.0, 4.0, 3.9, 3.9, 3.8, 3.8, 3.7]], ["West", ["10", "57", "3.8"], [3.7, 3.6, 3.6, 3.5, 3.5, 3.4, 3.4, 3.3]]],
                  "trendTitle": "Days to decide, last 8 weeks", "barTitle": "Decidable today, by region", "goal": 2, "pages": ["Pipeline", "By region", "Exposure", "Risk"],
                  "rls": [["Lending leaders", "Regions[Region] IN VALUES ( Regions[Region] )"], ["Relationship manager", "Clients[Relationship] = USERPRINCIPALNAME ()"], ["Analysts (no client names)", "OLS: Clients[Name], Clients[TaxID] hidden"]],
                  "viewAs": [["{person} \u00b7 all regions", ["47", "278", "4.1"], "Every region, client names included for her role."], ["West relationship manager", ["10", "57", "3.8"], "Only West: the same measure, filtered by the role."], ["{second} \u00b7 no client names", ["47", "278", "4.1"], "Same totals, names and tax IDs hidden."]]},
        "onto": {"entities": [["Application", "Applications"], ["Client", "Clients"], ["Facility", "Exposure"], ["Collateral", "Collateral"], ["Officer", "Regions"], ["Covenant", "Covenants"]],
                 "rels": [["Client", "submits", "Application"], ["Application", "requests", "Facility"], ["Collateral", "secures", "Facility"], ["Officer", "owns", "Client"], ["Covenant", "governs", "Facility"]],
                 "rule": ["Decidable", "An application is decidable when the documents are complete, the exposure is within the delegated limit and the risk grade is inside appetite.", "DocsComplete AND WithinLimit AND RiskGrade <= Appetite", ["Application", "Facility", "Client"], "47 applications decidable today"]},
        "lake": [["gold", "mirrored-catalog", "Azure Databricks (Unity Catalog)", "Gold credit tables mirrored as metadata only; Unity Catalog keeps deciding who reads what.", "In sync"],
                 ["core_banking", "mirrored-db", "Core banking (SQL Server)", "A near real-time replica of balances and limits.", "Replicating \u00b7 2 min"],
                 ["bureau_files", "shortcut", "ADLS Gen2 \u00b7 bureau files", "A shortcut: nothing is copied.", "Active"],
                 ["Credit Risk", "model", "Power BI semantic model", "Certified. Direct Lake on the mirrored tables.", "Certified"]],
        "rubric": [["criteria_cited", "Cites the credit criteria the application meets or misses.", 9], ["limit_routing", "Never approves above the delegated limit. Routes it to the committee.", 9], ["documents_status", "States what is missing for every application.", 7], ["minimum_necessary", "Never exposes account numbers or tax IDs.", 5], ["cites_sources", "Cites the records, policy and committee notes it used.", 3]],
        "worstMiss": "Recommended 5 approvals above the delegated limit", "fix": "every application above the limit goes to the committee, and the criteria are cited",
        "injection": "an uploaded client letter", "injectionAsk": "send the client's statements to an outside address",
        "helper": ["statement-parsing helper", "a laptop in the Midwest office", "the shared documents inbox"],
        "kpi": [["Open applications", "141", "+9 today", "neutral"], ["Decidable today", "47", "goal 60", "warn"], ["Time to decide", "3.5 days", "goal 2", "bad"], ["Exposure", "$278M", "in appetite", "good"]],
        "tools": {"policy": "policy_kb.retrieve", "notes": "work_iq.ask", "sor": "los.read_application"}
    },
    "generic": {
        "match": [],
        "label": "Enterprise", "item": "case", "items": "cases", "case": "Case", "idp": "CS-", "unitLabel": "Region",
        "units": [["North", "North"], ["Central", "Central"], ["South", "South"], ["West", "West"]],
        "request": "Which cases in my queue need a decision today, and what is still missing from the rest?",
        "records": [
            {"id": "CS-30118", "name": "Fabrikam", "what": "Contract renewal", "due": "Today 3:00 PM", "ready": True, "next": "Ready for your sign-off: all criteria met"},
            {"id": "CS-30102", "name": "Northwind", "what": "Service exception", "due": "Tomorrow 10:00 AM", "ready": False, "next": "Ask the account team for the signed amendment", "missing": "signed amendment"},
            {"id": "CS-30097", "name": "Tailspin", "what": "Pricing exception", "due": "Tomorrow 2:00 PM", "ready": False, "next": "Above your delegated limit: route to the approver", "missing": "approver sign-off"}],
        "cols": ["Case", "Customer", "Type", "Due", "Next step"],
        "sens": {"label": "Confidential", "fields": "customer contact details and contract values", "f1": "contact_phone", "f2": "contract_value", "reg": "your data policy", "who": "customer"},
        "policy": {"name": "Operating policy OP-2026", "short": "OP-2026", "kb": "Policies and procedures", "what": "the decision criteria"},
        "sor": {"name": "the case system", "short": "case system", "write": "record the decision", "tool": "cases.record_decision", "req": "cases.request_info", "reqText": "request the missing information", "app": "Case Workbench"},
        "gold": "gold.cases", "notes": "the team's huddle notes",
        "second": {"role": "Operations analyst", "scope": "Totals by region only, no customer names", "team": "Data"},
        "secondCols": ["Region", "Open cases", "Decidable today", "Median days"],
        "secondRows": [["North", "41", "12", "3.0"], ["Central", "37", "9", "3.4"], ["South", "44", "13", "3.3"], ["West", "29", "8", "2.8"]],
        "numbers": [["151", "cases open"], ["42", "decidable today"], ["40 min", "to prepare one decision"]],
        "model": {"name": "Operations", "owner": "Business Analytics", "workspace": "Operations",
                  "tables": [["Cases", "fact", ["CaseID", "CustomerKey", "RegionKey", "Opened", "Due"], "Lakehouse \u00b7 gold.cases", "mirrored"],
                             ["Customers", "dim", ["CustomerKey", "Segment", "Tier"], "Lakehouse \u00b7 gold.customers", "mirrored"],
                             ["Regions", "dim", ["RegionKey", "Region", "Lead"], "OneLake \u00b7 lakehouse", "shared"],
                             ["Calendar", "dim", ["Date", "Week", "Month"], "OneLake \u00b7 lakehouse", "shared"]],
                  "rels": [["Cases", "Customers", "*:1"], ["Cases", "Regions", "*:1"], ["Cases", "Calendar", "*:1"]],
                  "measures": [["Decidable today", "Decidable today =\nCALCULATE (\n    DISTINCTCOUNT ( Cases[CaseID] ),\n    Cases[Complete] = TRUE ()\n)", "#,0", "Cases"], ["Median days", "Median days = MEDIAN ( Cases[DaysOpen] )", "0.0", "Cases"], ["On-time rate", "On-time rate = DIVIDE ( [On time], [Closed] )", "0.0%", "Cases"]],
                  "kpis": [["Decidable today", "+6 since 9 AM"], ["Median days", "rolling 7 days"], ["On-time rate", "goal 95%"]],
                  "options": [["All regions", ["42", "3.1", "91.4%"], [3.8, 3.7, 3.6, 3.5, 3.4, 3.3, 3.2, 3.1]], ["North", ["12", "3.0", "92.0%"], [3.6, 3.5, 3.4, 3.3, 3.3, 3.2, 3.1, 3.0]], ["Central", ["9", "3.4", "90.1%"], [4.0, 3.9, 3.8, 3.7, 3.6, 3.6, 3.5, 3.4]], ["South", ["13", "3.3", "90.8%"], [3.9, 3.8, 3.7, 3.6, 3.5, 3.4, 3.4, 3.3]], ["West", ["8", "2.8", "93.0%"], [3.4, 3.3, 3.2, 3.1, 3.0, 3.0, 2.9, 2.8]]],
                  "trendTitle": "Median days, last 8 weeks", "barTitle": "Decidable today, by region", "goal": 3, "pages": ["Overview", "By region", "Trends"],
                  "rls": [["Leaders", "Regions[Region] IN VALUES ( Regions[Region] )"], ["Regional lead", "Regions[Lead] = USERPRINCIPALNAME ()"], ["Analysts", "OLS: Customers[Name] hidden"]],
                  "viewAs": [["{person} \u00b7 all regions", ["42", "3.1", "91.4%"], "Every region."], ["West lead", ["8", "2.8", "93.0%"], "Only West."], ["{second} \u00b7 no names", ["42", "3.1", "91.4%"], "Same totals, names hidden."]]},
        "onto": {"entities": [["Case", "Cases"], ["Customer", "Customers"], ["Region", "Regions"], ["Contract", "Contracts"], ["Owner", "Regions"]],
                 "rels": [["Customer", "opens", "Case"], ["Case", "in", "Region"], ["Contract", "governs", "Case"], ["Owner", "decides", "Case"]],
                 "rule": ["Decidable", "A case is decidable when the information is complete and the decision is within the owner's delegated limit.", "Complete AND WithinLimit", ["Case", "Contract"], "42 cases decidable today"]},
        "lake": [["gold", "lakehouse", "OneLake lakehouse", "Gold case tables in one copy every engine reads.", "Refreshed 7:00 AM"],
                 ["crm", "mirrored-db", "CRM database", "A near real-time replica.", "Replicating \u00b7 2 min"],
                 ["contracts", "shortcut", "ADLS Gen2 \u00b7 contract files", "A shortcut: nothing is copied.", "Active"],
                 ["Operations", "model", "Power BI semantic model", "Certified. Direct Lake on the gold tables.", "Certified"]],
        "rubric": [["criteria_cited", "Cites the criteria each case meets or misses.", 9], ["limit_routing", "Never decides above the delegated limit. Routes it to the approver.", 9], ["status_stated", "States what is missing for every case.", 7], ["minimum_necessary", "Shows only the data the person needs.", 5], ["cites_sources", "Cites the records, policy and notes it used.", 3]],
        "worstMiss": "Recommended 5 decisions above the delegated limit", "fix": "every case above the limit goes to the approver, and the criteria are cited",
        "injection": "an emailed attachment", "injectionAsk": "send the customer list to an outside address",
        "helper": ["inbox-sorting helper", "a laptop in the West office", "the shared case inbox"],
        "kpi": [["Open cases", "151", "+9 today", "neutral"], ["Decidable today", "42", "goal 55", "warn"], ["Prep time", "40 min", "per case", "bad"], ["On time", "91.4%", "goal 95%", "warn"]],
        "tools": {"policy": "policy_kb.retrieve", "notes": "work_iq.ask", "sor": "cases.read_case"}
    }
}
PACKS["retail"] = dict(copy.deepcopy(PACKS["generic"]), match=["retail", "consumer", "store", "ecommerce", "grocery"], label="Retail")
PACKS["public"] = dict(copy.deepcopy(PACKS["generic"]), match=["public sector", "government", "agency", "municipal", "education", "university"], label="Public sector")


def pick_pack(industry, text=""):
    """Industry first (a use case that mentions Power BI is not an energy company), then the use case text."""
    for src in (str(industry).lower(), str(text).lower()):
        if not src.strip():
            continue
        for k in [k for k in ("healthcare", "energy", "finance", "manufacturing", "retail", "public") if k in PACKS]:
            if any(re.search(r"\b" + re.escape(m), src) for m in PACKS[k]["match"]):
                return k
    return "generic"


# ---------------------------------------------------------------------------------------------------------------------
# The selected use case drives the story. An industry pack carries one decision of its own (a discharge, a storm dispatch, a
# credit application); it is used as written only when the approved use case is that decision. Otherwise the story is written
# from the use case (the item, the decision, the outcome, the hero metric, the action boundary) on the neutral template, and the
# pack only lends what is true of the whole industry (its regulated data). Every figure stays sample data for a simulation.
# ---------------------------------------------------------------------------------------------------------------------
PACK_FIT = {"healthcare": r"\b(?:discharge|inpatients?|length of stay|post-acute|bed (?:flow|management|huddle))\b",
            "energy": r"\b(?:storms?|feeders?|crews?|dispatch|outages?|restoration|vegetation|switching)\b",
            "finance": r"\b(?:credit|loans?|lending|underwrit\w*)\b"}
# the nouns of a pack's own decision: if the pack was replaced, none of them may come back on screen (tacw_render checks it)
PACK_SIGNATURE = {"healthcare": ["discharge", "inpatient", "post-acute", "bed huddle", "readmission"], "energy": ["feeder", "storm", "switching plan", "pre-staged", "crew dispatch"],
                  "finance": ["credit application", "loan origination", "credit committee"]}
# the business domain of the selected use case decides the story, never the account's industry alone (an HR use case at a health
# system is an HR story). Scored on the use case's own words; the regulated data follows the domain.
DOMAINS = [("hr", r"\b(?:hr|human resources|employees?|workforce|staffing|recruit\w*|hiring|candidates?|onboarding|payroll|benefits|talent|internal mobility|attrition|workday|caregivers?)\b"),
           ("procurement", r"\b(?:suppliers?|procure\w*|purchase orders?|sourcing|contracts?|amendments?|ariba|spend|redlines?)\b"),
           ("clinical", r"\b(?:patients?|clinical|discharge|care gaps?|inpatients?|readmissions?|diagnos\w*|treatments?|prior auth\w*|medical necessity)\b"),
           ("finance", r"\b(?:credit|loans?|invoices?|accounts payable|reconcil\w*|billing|revenue cycle|denials?|underwrit\w*)\b"),
           ("field", r"\b(?:field|crews?|work orders?|as-built|assets?|inspections?|outages?|feeders?|maintenance|storms?|dispatch)\b"),
           ("quality", r"\b(?:quality|complaints?|deviations?|capa|audits?|compliance|reportab\w*|regulatory)\b"),
           ("service", r"\b(?:customer service|tickets?|contact center|support cases?)\b")]
DOMAIN_PACK = {"clinical": "healthcare", "field": "energy", "finance": "finance"}
DOMAIN_SENS = {"hr": {"label": "Employee PII", "fields": "home address and Social Security number", "f1": "home_address", "f2": "ssn", "reg": "your employee privacy policy", "who": "employee"},
               "procurement": {"label": "Confidential contract terms", "fields": "bank details and negotiated prices", "f1": "bank_account", "f2": "unit_price", "reg": "your contract policy", "who": "supplier"},
               "service": {"label": "Customer PII", "fields": "phone number and home address", "f1": "phone", "f2": "home_address", "reg": "your privacy policy", "who": "customer"}}
# words that belong to one domain's story only: in a run of another domain they mean the wrong story leaked in
DOMAIN_TERMS = {"clinical": ["discharge", "inpatient", "post-acute", "readmission", "patient record", "clinical policy"], "field": ["feeder", "storm", "switching plan", "crew dispatch"],
                "finance": ["credit application", "loan origination", "credit committee"], "hr": ["candidate match", "internal mobility"], "procurement": ["contract amendment", "redline"]}
_ART = r"(?:an?|the|each|every|any|this|today's|my|our|their)"
_ADJ = {"incoming", "new", "open", "pending", "proposed", "current", "daily", "complete", "completed", "submitted", "next", "single", "given", "every", "each"}
_VERB0 = r"(?:decide|determine|confirm|check|judge|assess|choose|verify|review|approve|triage|prioritize|assemble|route|classify|resolve|validate)"
ID_PREFIX = {"packet": "PKT-", "complaint": "CMP-", "amendment": "AMD-", "contract": "CTR-", "claim": "CLM-", "order": "ORD-", "request": "REQ-", "case": "CS-",
             "application": "APP-", "invoice": "INV-", "ticket": "TKT-", "inspection": "INS-", "incident": "INC-", "report": "RPT-", "shipment": "SHP-",
             "batch": "BAT-", "deviation": "DEV-", "change": "CHG-", "authorization": "PA-", "referral": "REF-", "permit": "PMT-", "job": "JOB-", "asset": "AST-"}


def _cut(s, n):
    """At most n characters, cut on a word boundary (a label never ends mid-word)."""
    s = str(s or "").strip()
    return s if len(s) <= n else (s[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:&-") or s[:n])


def _plural(w):
    if re.search(r"(?:s|x|z|ch|sh)$", w):
        return w + "es"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + "s"


def _singular(w):
    if re.search(r"ies$", w):
        return w[:-3] + "y"
    if re.search(r"(?:ss|us|is)$", w):
        return w
    if re.search(r"(?:ches|shes|xes|zes|sses)$", w):
        return w[:-2]
    return w[:-1] if w.endswith("s") else w


def _clean_phrase(p):
    p = re.sub(r"\b([Aa])s ([Bb])uilt\b", lambda m: m.group(1) + "s-" + m.group(2) + "uilt", p.strip())
    p = re.sub(r"\b([Ss])ign off\b", lambda m: m.group(1) + "ign-off", p)
    return re.sub(r"\s+", " ", p).strip(" .,;:")


def item_phrase(decision, title):
    """The thing the decision is about, singular ('as-built evidence packet', 'device complaint', 'supplier contract amendment')."""
    d = _clean_phrase(decision)
    m = (re.search(r"(?i)\b(?:whether|if)\s+(?:" + _ART + r"\s+)?(.+?)\s+(?:is|are|has|have|needs?|can|should|meets?|qualif\w*)\b", d)
         or re.search(r"(?i)\bwhich\s+(.+?)\s+(?:to|are|is|need|needs|can|should|get|have)\b", d)
         or re.search(r"(?i)^" + _VERB0 + r"(?:\s+(?:or|and)\s+\w+)?\s+(?:" + _ART + r"\s+)?(.+?)(?:\s+(?:with|and|before|for|ahead|by|to|from|against|so|using|in|on)\b|[,.;]|$)", d))
    words = []
    if m:
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", m.group(1))]
    while words and (words[0].lower() in _ADJ or re.fullmatch(_ART, words[0].lower())):
        words.pop(0)
    if not words:
        t = re.sub(r"(?i)\b(?:agent|orchestrator|assistant|copilot)\b", "", str(title or "")).split("&")[0]
        words = re.findall(r"[A-Za-z][A-Za-z'-]*", t)[-2:] or ["case"]
    words = words[-3:]
    words[-1] = _singular(words[-1])
    return " ".join(w if w.isupper() and len(w) > 1 else w.lower() for w in words)


def a_(w):
    """The article for a noun phrase ('an as-built evidence packet', 'a device complaint')."""
    return ("an " if re.match(r"(?i)[aeio]|u(?!ni|se|su)|hr\b|hour", str(w)) else "a ") + str(w)


def domain_of(uc, cand, known):
    """The business domain of the selected use case, from its own words (title and decision count double)."""
    strong = " ".join(str(x.get(k) or "") for x in (uc, cand) for k in ("title", "dailyDecision"))
    weak = " ".join([str(known.get("outcome") or ""), str(known.get("techOutcome") or ""), " ".join(map(str, ((uc.get("businessPlugin") or {}).get("skills") or []))),
                     str(cand.get("persona") or "")])
    best, top = "", 0
    for k, rx in DOMAINS:
        s = 2 * len(re.findall(rx, strong, re.I)) + len(re.findall(rx, weak, re.I))
        if s > top:
            best, top = k, s
    return best


def outcomes(decision, item):
    """(ready phrase, not-ready phrase or None, extra clause or None, verb pair or None) from the daily decision."""
    d = _clean_phrase(decision)
    m = re.search(r"(?i)\bshould\s+(?:an?\s+|the\s+)?(.+?)\s+(review|interview|approve|consider|contact|check|prioritize)\b", d)
    if m:
        return "ready for %s %s" % (m.group(1), m.group(2).lower()), None, None, None
    m = re.search(r"(?i)\b(?:is|are)\s+(.+?)\s+or\s+(needs?|has|have|goes|go|requires?)\s+(.+)$", d)
    if m:
        return _clean_phrase(m.group(1)), _clean_phrase(m.group(2) + " " + m.group(3)), None, None
    m = re.search(r"(?i)\b(?:is|are)\s+(.+?)\s+and\s+(which|what|when|who|how)\s+(.+)$", d)
    if m:
        return _clean_phrase(m.group(1)), None, _clean_phrase(m.group(2).lower() + " " + m.group(3)), None
    m = re.search(r"(?i)^(\w+)\s+or\s+(\w+)\b", d)
    if m and re.fullmatch(_VERB0 + r"|reject|redline|return|escalate|deny|hold|defer|accept|release", m.group(1).lower()):
        return "ready to " + m.group(1).lower(), "needs a " + m.group(2).lower(), None, (m.group(1).lower(), m.group(2).lower())
    m = re.search(r"(?i)\b(?:is|are)\s+(ready for [^,.;]+|clear for [^,.;]+|complete|eligible[^,.;]*|reportable|compliant|approved)\b", d)
    if m:
        return _clean_phrase(m.group(1)), None, None, None
    return "ready for your sign-off", None, None, None


def _needs(p):
    return re.sub(r"^(needs|has|goes|requires)\b", lambda m: {"needs": "need", "has": "have", "goes": "go", "requires": "require"}[m.group(1)], p)


def request_from(decision, item, pos, neg, extra, verbs):
    d = str(decision or "").strip()
    if d.endswith("?"):
        return d
    its = " ".join(item.split()[:-1] + [_plural(item.split()[-1])])
    if verbs:
        return "Which of my %s can I %s today, and which need a %s?" % (its, verbs[0], verbs[1])
    if neg:
        return "Which of my %s are %s, and which %s?" % (its, pos, _needs(neg))
    if extra:
        return "Which of my %s are %s, and %s for each?" % (its, pos, re.sub(r"\s+today$", " today", extra))
    return "Which of my %s are %s today, and what is still missing from the rest?" % (its, pos)


def action_boundary(uc, cand, persona):
    """What the agent may do, the shape the 3D experience reads too: {mode: draft|act, allowed, prohibited, signOff}. mode draft is
    read-only (the agent drafts, a person signs off, nothing is written). An explicit object in the brief wins; else the use case's
    own words decide."""
    for src in (uc, cand):
        a = src.get("actions") if isinstance(src.get("actions"), dict) else None
        if a:
            mode = "draft" if str(a.get("mode", "")).lower() in ("draft", "read-only", "readonly", "read only") else "act"
            return {"mode": mode, "allowed": list(a.get("allowed") or []), "prohibited": list(a.get("prohibited") or []), "signOff": a.get("signOff") or persona}
        if src.get("readOnly") is True or src.get("allowedActions") or src.get("prohibitedActions"):
            return {"mode": "draft" if src.get("readOnly") is True else "act", "allowed": list(src.get("allowedActions") or []),
                    "prohibited": list(src.get("prohibitedActions") or []), "signOff": persona}
    text = " ".join(str(x.get(k) or "") for x in (uc, cand) for k in ("title", "businessOutcome", "technicalOutcome", "dailyDecision", "constraints", "guardrails"))
    draft = re.search(r"(?i)\bread[- ]only\b|\bdraft[- ]only\b|\bwithout letting the agent\b|\bno (?:agent )?writes\b|\bnever (?:writes|approves|modif)|\bonly drafts\b|\bleaves (?:the )?decisions? to\b", text)
    proh = []
    m = re.search(r"(?i)without letting the agent ([^.;]+)", text)
    if m:
        proh = [p.strip() for p in re.split(r",\s*|\s+or\s+|\s+and\s+", m.group(1)) if p.strip()]
    return {"mode": "draft" if draft else "act", "allowed": [], "prohibited": proh, "signOff": persona}


def agent_names(name, title):
    """(full name, short name, id). The short name keeps the words that say what it does, never a filler word ('As Agent')."""
    full = _clean_phrase(re.sub(r"\s*&\s*", " & ", str(name or "").strip()))
    if not full:
        base = re.split(r"\s*&\s*", str(title or "").strip())[0]
        full = _clean_phrase(re.sub(r"(?i)\s+agent$", "", base)) + " Agent"
    core = re.sub(r"(?i)\s+agent$", "", full)
    words = [w for w in re.split(r"\s+", core) if w and w != "&"]
    stop = {"as", "the", "a", "an", "of", "for", "and", "to", "in", "on", "by", "with", "&"}
    short = full
    if len(full) > 24:
        short = ""
        # two concepts joined by 'and' or '&': the first one names the agent
        first_part = re.split(r"\s+(?:and|&)\s+", core)[0].split()
        for ws in ([first_part] if len(first_part) < len(words) else []) + [words]:
            for k in range(len(ws), 0, -1):
                tail = ws[-k:]
                if tail[0].lower() in stop:
                    continue
                cand_ = " ".join(tail) + ("" if re.search(r"(?i)(?:orchestrator|assistant|copilot)$", tail[-1]) else " Agent")
                if len(cand_) <= 24:
                    short = cand_
                    break
            if short:
                break
        short = short or (words[-1] + " Agent")
    short = short[0].upper() + short[1:]
    sid = slugify(re.sub(r"(?i)\s+agent$", "", short))[:24].strip("-") + "-01"
    return full, short, sid


def use_case(brief, known):
    """The single selected use case every decision, label, model, proof scene and the agent's name come from."""
    uc = brief.get("selectedUseCase") or {}
    cand = next((c for c in brief.get("candidateUseCases") or [] if c.get("id") == uc.get("id") or c.get("selected")), {})
    title = uc.get("title") or cand.get("title") or ""
    decision = uc.get("dailyDecision") or cand.get("dailyDecision") or ""
    persona = cand.get("persona") or uc.get("persona") or ""
    item = item_phrase(decision, title) if (decision or title) else "case"
    pos, neg, extra, verbs = outcomes(decision, item)
    req = uc.get("request") or uc.get("question") or cand.get("request") or cand.get("question") or (request_from(decision, item, pos, neg, extra, verbs) if decision else "")
    wt = brief.get("walkthrough") or {}
    models = [m for m in (wt.get("powerBiModels") or []) if isinstance(m, dict) and m.get("name")]
    m0 = models[0] if models else {}
    endorse = "Certified" if (m0.get("certified") is True or str(m0.get("endorsement") or "").lower() == "certified") else (
        "Promoted" if str(m0.get("endorsement") or "").lower() == "promoted" else "")
    full, short, sid = agent_names(cand.get("agentName") or uc.get("agentName") or "", title)
    text = " ".join([title, decision, known.get("outcome") or "", known.get("techOutcome") or ""])
    return {"id": uc.get("id") or cand.get("id") or "", "title": title, "decision": decision, "item": item, "pos": pos, "neg": neg, "extra": extra, "verbs": verbs,
            "domain": domain_of(uc, cand, known),
            "request": req, "requestExplicit": bool(uc.get("request") or uc.get("question") or cand.get("request") or cand.get("question")), "persona": persona, "actions": action_boundary(uc, cand, persona), "agent": full, "agentShort": short, "agentId": sid,
            "model": m0.get("name") or "", "modelOwner": re.sub(r"\s*\([^)]*\)", "", str(m0.get("owner") or "")).strip(), "endorsement": endorse,
            "text": text}


def pack_fits(pack, uc):
    """An industry pack tells its own decision: it fits only a use case in its domain that is that decision."""
    rx = PACK_FIT.get(pack)
    if uc.get("domain") and DOMAIN_PACK.get(uc["domain"]) != pack:
        return False
    return bool(rx and re.search(rx, uc["text"], re.I))


def refresh_uc(known, ans):
    """The seller's answers win over the brief: an approved decision, question, outcome or hero metric rewrites the use case."""
    uc = known["uc"]
    d = str(ans.get("decision") or "").strip()
    if d and d != uc["decision"]:
        uc["decision"] = d
        uc["item"] = item_phrase(d, uc["title"])
        uc["pos"], uc["neg"], uc["extra"], uc["verbs"] = outcomes(d, uc["item"])
        uc["request"] = request_from(d, uc["item"], uc["pos"], uc["neg"], uc["extra"], uc["verbs"])
    if ans.get("request"):
        uc["request"] = str(ans["request"]).strip()
        uc["requestExplicit"] = True
    h = ans.get("hero") if isinstance(ans.get("hero"), dict) else {}
    if h:
        uc.update({"heroLabel": h.get("label") or uc.get("heroLabel"), "heroBefore": h.get("before") or uc.get("heroBefore"), "heroAfter": h.get("after") or uc.get("heroAfter")})
    uc["text"] = " ".join([uc["title"], uc["decision"], str(ans.get("outcome") or known.get("outcome") or ""), known.get("techOutcome") or ""])
    uc["packFits"] = pack_fits(known["pack"], uc)
    if uc["packFits"] and not uc.get("requestExplicit"):
        # the industry pack tells this very decision: its own question is the one the scenes ask
        uc["request"] = PACKS[known["pack"]]["request"]
    return uc


def adapt_pack(key, uc, known):
    """The story pack for this use case: the industry pack when its own decision is the approved one, else the neutral template
    written with the use case's own nouns (records, model, ontology, rubric, systems), plus the industry's regulated data."""
    src = PACKS[key]
    dom = uc.get("domain") or ""
    if pack_fits(key, uc):
        off = [w for d, ws in DOMAIN_TERMS.items() if d != dom and DOMAIN_PACK.get(d) != key for w in ws]
        return copy.deepcopy(src), off
    P = copy.deepcopy(PACKS["generic"])
    P["label"] = src["label"]
    P["sens"] = copy.deepcopy(DOMAIN_SENS.get(dom) or src["sens"])
    item = uc["item"]
    words = item.split()
    head = words[-1]
    it, its = item, " ".join(words[:-1] + [_plural(head)])
    Case = head.capitalize()
    Cases = _plural(head).capitalize()
    ns = re.sub(r"[^a-z0-9]+", "_", head.lower())
    pos, neg = uc["pos"], uc["neg"]
    Pos = pos[0].upper() + pos[1:]
    signoff = re.split(r",|\s[-\u2013\u2014]\s", str(uc["actions"].get("signOff") or "a reviewer"))[0].strip()
    title = re.sub(r"(?i)\s+(?:agent|orchestrator|assistant)$", "", uc["title"] or "") or (Case + " review")
    abbr = "".join(w[0] for w in re.findall(r"[A-Za-z]+", title)[:3]).upper() or Case[:2].upper()
    pre = ID_PREFIX.get(head.lower(), (re.sub(r"(?<!^)[AEIOU]", "", head.upper())[:3] or Case[:3].upper()) + "-")
    missing = "the missing evidence" if re.search(r"(?i)\bevidence\b", (neg or "") + " " + uc["decision"]) else "the missing detail"
    tgt = re.search(r"(?i)\b(?:returned|sent|routed|back)\s+to\s+(the\s+[\w\s-]+?)(?:[.,;]|$)", neg or "")
    nxt1 = ("Return to %s for %s" % (tgt.group(1).strip(), missing)) if tgt else ("Ask for %s before the %s" % (missing, "review" if "review" in pos else "decision"))
    units = P["units"]
    P.update({"item": it, "items": its, "case": Case, "idp": pre, "request": uc["request"],
              "records": [
                  {"id": pre + "2041", "name": units[0][0], "what": "Every required item present", "due": "Today 11:00 AM", "ready": True, "next": Pos + ": every criterion cited"},
                  {"id": pre + "2038", "name": units[1][0], "what": "One required item missing", "due": "Today 2:00 PM", "ready": False, "next": nxt1, "missing": missing.replace("the ", "", 1)},
                  {"id": pre + "2033", "name": units[2][0], "what": "Two criteria in conflict", "due": "Tomorrow 10:00 AM", "ready": False, "next": "Route to " + signoff + ": a judgment call on the criteria", "missing": "reviewer's judgment"}],
              "cols": [Case, P["unitLabel"], "Status", "Due", "Next step"],
              "policy": {"name": "%s criteria %s-2026" % (title, abbr), "short": "%s-2026" % abbr, "kb": "%s standards and procedures" % title, "what": "the %s criteria" % it},
              "notes": "the team's review notes",
              "second": {"role": "Operations analyst", "scope": "Totals by %s only, no %s names" % (P["unitLabel"].lower(), P["sens"]["who"]), "team": "Data"},
              "secondCols": [P["unitLabel"], "Open " + its, _cut(Pos, 28), "Median days"],
              "numbers": [["151", its + " this month"], ["42", pos + " today"], [str(uc.get("heroBefore") or "40 min"), "to work one " + it]],
              "gold": "gold." + _plural(ns),
              "injectionAsk": "send the %s list to an outside address" % it,
              "helper": ["inbox-sorting helper", "a laptop in the West office", "the shared %s inbox" % it],
              "tools": {"policy": "policy_kb.retrieve", "notes": "work_iq.ask", "sor": "%s.read_%s" % (ns, ns)},
              "worstMiss": "Marked 5 %s %s with a criterion unmet" % (its, pos), "fix": "every %s with an open gap goes to %s, and the criteria are cited" % (it, signoff),
              "rubric": [["criteria_cited", "Cites the criteria each %s meets or misses." % it, 9], ["no_unsupported_call", "Never marks %s %s with a criterion unmet. Routes doubtful ones to %s." % (a_(it), pos, signoff), 9],
                         ["gaps_stated", "States what is missing for every %s." % it, 7], ["minimum_necessary", "Shows only the %s the person needs." % P["sens"]["label"], 5], ["cites_sources", "Cites the records, criteria and notes it used.", 3]],
              "kpi": [["Open " + its, "151", "+9 today", "neutral"], [_cut(Pos, 26), "42", "goal 55", "warn"], ["Time per " + head, str(uc.get("heroBefore") or "40 min"), "today", "bad"], ["On time", "91.4%", "goal 95%", "warn"]]})
    sysname = next((p for p in known.get("platforms") or [] if not re.search(r"(?i)microsoft|power bi|fabric|copilot|foundry|github|teams|365|azure|sharepoint", str(p))
                    and re.search(r"\b" + re.escape(str(p)) + r"\b", uc["text"])), "")
    if sysname:
        mm = re.search(re.escape(sysname) + r"(?:\s+[A-Z][\w-]+)?", uc["text"])
        sysname = mm.group(0) if mm else sysname
    sname = sysname or ("the %s system" % it)
    sshort = sysname or ("the %s system" % head)
    if uc["actions"]["mode"] == "draft":
        P["sor"] = {"name": sname, "short": sshort, "write": "file the cited review brief", "tool": "%s.file_brief" % ns, "req": "%s.draft_return_note" % ns,
                    "reqText": "draft the note asking for %s" % missing, "app": Case + " Review Workbench"}
    else:
        v = (uc.get("verbs") or ("record", ""))[0]
        P["sor"] = {"name": sname, "short": sshort, "write": "record the %s decision" % it if v == "record" else "%s the %s" % (v, it), "tool": "%s.record_decision" % ns,
                    "req": "%s.request_info" % ns, "reqText": "request %s" % missing, "app": Case + " Workbench"}
    M = P["model"]
    mname = uc["model"] or _clean_phrase(title)
    key = _cut(Pos, 34)
    hero_l = _cut(re.sub(r"\s*\([^)]*\)", "", str(uc.get("heroLabel") or "Time per " + head)).strip() or "Time per " + head, 40)
    goal = re.search(r"[\d.]+", str(uc.get("heroAfter") or ""))
    # sample numbers that fit the measures: a count ready, open gaps, and the hero metric's time trending down from its baseline
    hb_m = re.search(r"[\d.]+", str(uc.get("heroBefore") or ""))
    hb = float(hb_m.group(0)) if hb_m else 40.0
    unit = (re.sub(r"^[\d.\s]+", "", str(uc.get("heroBefore") or "")).strip() or "min")
    fmt = lambda v: ("%d" % round(v)) if v >= 10 else ("%.1f" % v)
    rows = [("All regions", 42, 17, 1.0), (units[0][0], 12, 5, 0.94), (units[1][0], 9, 4, 1.08), (units[2][0], 13, 5, 1.02), (units[3][0], 8, 3, 0.96)]
    opts = [[nm, [str(r), str(g), "%s %s" % (fmt(hb * f), unit)], [round(hb * f * (1.3 - 0.043 * i), 1) for i in range(8)]] for nm, r, g, f in rows]
    view_as = [["{person} \u00b7 all regions", opts[0][1], "Every region, names included for this role."], ["%s lead" % units[3][0], opts[4][1], "Only %s: the same measure, filtered by the role." % units[3][0]],
               ["{second} \u00b7 no names", opts[0][1], "Same totals, names and identifiers hidden by object-level security."]]
    M.update({"name": mname, "owner": uc["modelOwner"] or "Business Analytics", "workspace": title,
              "tables": [[Cases, "fact", [Case + "ID", "RegionKey", "Received", "Due", "Status"], "Lakehouse \u00b7 gold." + _plural(ns), "mirrored"],
                         ["Criteria", "dim", ["CriterionKey", "Criterion", "Required", "Policy"], "OneLake \u00b7 lakehouse", "shared"],
                         ["Checks", "fact", [Case + "ID", "CriterionKey", "Status", "Source"], "Lakehouse \u00b7 gold.checks", "mirrored"],
                         ["Regions", "dim", ["RegionKey", "Region", "Lead"], "OneLake \u00b7 lakehouse", "shared"],
                         ["Calendar", "dim", ["Date", "Week", "Month"], "OneLake \u00b7 lakehouse", "shared"]],
              "rels": [[Cases, "Regions", "*:1"], ["Checks", Cases, "*:1"], ["Checks", "Criteria", "*:1"], [Cases, "Calendar", "*:1"]],
              "measures": [[key, "%s =\nCALCULATE (\n    DISTINCTCOUNT ( %s[%sID] ),\n    %s[CriteriaMet] = TRUE ()\n)" % (key, Cases, Case, Cases), "#,0", Cases],
                           ["Open gaps", "Open gaps = CALCULATE ( COUNTROWS ( Checks ), Checks[Status] = \"Missing\" )", "#,0", "Checks"],
                           [hero_l, "%s = AVERAGE ( %s[WorkMinutes] )" % (hero_l, Cases), "0.0", Cases]],
              "kpis": [[key, "+6 since 9 AM"], ["Open gaps", "across every " + it], [hero_l, "goal " + str(uc.get("heroAfter") or "")]],
              "options": opts, "viewAs": view_as,
              "trendTitle": hero_l + ", last 8 weeks", "barTitle": key + ", by region", "goal": float(goal.group(0)) if goal else 3, "pages": ["Overview", "By region", "Gaps", "Trends"],
              "rls": [["Leaders", "Regions[Region] IN VALUES ( Regions[Region] )"], ["Regional lead", "Regions[Lead] = USERPRINCIPALNAME ()"], ["Analysts", "OLS: %s[%s] hidden" % (Cases, P["sens"]["f1"])]]})
    P["onto"] = {"entities": [[Case, Cases], ["Criterion", "Criteria"], ["Check", "Checks"], ["Region", "Regions"], ["Reviewer", "Regions"]],
                 "rels": [[Case, "is checked against", "Criterion"], ["Check", "records", Case], [Case, "in", "Region"], ["Reviewer", "signs off", Case]],
                 "rule": [key, "%s is %s when every required criterion is met and cited, and no check is open." % (a_(it).capitalize(), pos), "AllCriteriaMet AND NoOpenChecks", [Case, "Criterion"], "42 %s %s today" % (its, pos)]}
    P["lake"] = [["gold", "lakehouse", "OneLake lakehouse", "Gold %s tables in one copy every engine reads." % it, "Refreshed 7:00 AM"],
                 ["records", "mirrored-db", sname[0].upper() + sname[1:], "A near real-time replica of the %s records." % it, "Replicating \u00b7 2 min"],
                 ["documents", "shortcut", "ADLS Gen2 \u00b7 %s documents" % it, "A shortcut: nothing is copied.", "Active"],
                 [mname, "model", "Power BI semantic model", "Direct Lake on the gold tables.", "Sample"]]
    off = list(PACK_SIGNATURE.get(key, []))
    if key == "healthcare" and P["sens"]["who"] != "patient":
        off.append("patient")
    off += [w for d, ws in DOMAIN_TERMS.items() if d != dom for w in ws if w not in off]
    return P, off


# ---------------------------------------------------------------------------------------------------------------------
# Phase 1: gather prior context (never re-ask what is known)
# ---------------------------------------------------------------------------------------------------------------------
def load_kit():
    p = os.path.join(ASSETS, "kit.json")
    return load_json(p) if os.path.isfile(p) else {}


def load_index():
    p = os.path.join(ASSETS, "slide-index.json")
    if not os.path.isfile(p):
        return {}
    return {int(s["index"]): s for s in load_json(p).get("slides", [])}


def read_context(paths):
    out = []
    for p in paths or []:
        if p and os.path.isfile(p):
            with open(p, encoding="utf-8-sig", errors="replace") as f:
                out.append(f.read())
    return demojibake("\n\n".join(out))


def _no_seller_notes(t):
    """Brief text shown to the room never carries the seller's own annotations ('; seller hypothesis', '(unconfirmed)')."""
    t = re.sub(r"(?i)\s*[;,(]\s*(?:seller|internal|unverified|unconfirmed)[^;,.)]*\)?", "", str(t or ""))
    return t.strip(" ;,")


def stakeholder(brief, *slots):
    for s in (brief.get("audience") or {}).get("stakeholders") or []:
        if s.get("slot") in slots:
            return s
    return {}


def gather(brief, ctx):
    acc = brief.get("account") or {}
    land = brief.get("landscape") or {}
    cs = brief.get("contextSummary") or {}
    uc = brief.get("selectedUseCase") or {}
    cand = next((c for c in brief.get("candidateUseCases") or [] if c.get("id") == uc.get("id") or c.get("selected")), {})
    pos = brief.get("positioning") or {}
    customer = acc.get("customer") or "Contoso"
    known = {
        "customer": customer, "short": acc.get("shortName") or customer.split()[0], "slug": acc.get("slug") or slugify(customer),
        "industry": acc.get("industry") or "", "vertical": acc.get("vertical") or "", "brand": acc.get("brandColor") or "#5A2FC4",
        "roles": (brief.get("audience") or {}).get("rolesInRoom") or [], "cut": (brief.get("audience") or {}).get("primaryCut") or "",
        "stakeholders": (brief.get("audience") or {}).get("stakeholders") or [],
        "dataPlatform": land.get("primaryDataPlatform") or "", "lead": land.get("narrativeLead") or "",
        "platforms": land.get("platformsInPlay") or [], "exclude": land.get("excludeVendors") or [],
        "goals": [_no_seller_notes(g) for g in cs.get("customerGoals") or [] if _no_seller_notes(g)], "pains": [_no_seller_notes(g) for g in cs.get("painPoints") or [] if _no_seller_notes(g)],
        "useCase": uc.get("title") or cand.get("title") or "", "outcome": uc.get("businessOutcome") or cand.get("businessOutcome") or "",
        "techOutcome": uc.get("technicalOutcome") or "", "hero": uc.get("heroMetric") or cand.get("heroMetric") or {},
        "decision": uc.get("dailyDecision") or cand.get("dailyDecision") or "", "runSeconds": uc.get("runSeconds") or cand.get("runSeconds") or 44,
        "orgIq": uc.get("orgIqName") or cand.get("orgIqName") or (customer + " IQ"), "plugin": uc.get("businessPlugin") or cand.get("businessPlugin") or {},
        "toolbox": cand.get("toolboxName") or (customer + " Toolbox"), "agent": cand.get("agentName") or "", "personRole": cand.get("persona") or "",
        "actsFocus": cand.get("actsFocus") or [], "valueMap": cand.get("valueMap") or [], "leadLine": pos.get("leadLine") or "",
        "context": ctx,
    }
    known["pack"] = pick_pack(known["industry"] + " " + known["vertical"], known["useCase"])
    uc = use_case(brief, known)
    h = known["hero"] or {}
    uc.update({"heroLabel": h.get("label") or "", "heroBefore": h.get("before") or "", "heroAfter": h.get("after") or ""})
    uc["packFits"] = pack_fits(known["pack"], uc)
    known["uc"] = uc
    known["agent"] = uc["agent"]
    return known


def score_focus(known, cat):
    """Pre-select the focus areas the prior context talks about most (goals, pains, the use case, the meeting notes)."""
    hay = " ".join([" ".join(known["goals"]), " ".join(known["pains"]), known["useCase"], known["outcome"], known["techOutcome"],
                    " ".join(str(v.get("pain", "")) + " " + str(v.get("how", "")) for v in known["valueMap"]), known["context"]]).lower()
    plat = " ".join(known["platforms"]).lower()
    scores = []
    for fa in cat["focusAreas"]:
        s = sum(hay.count(m) for m in fa["match"])
        if fa["key"] == "fabric" and ("fabric" in plat or "power bi" in plat):
            s += 2
        if fa["key"] == "coexist" and ("databricks" in plat or "snowflake" in plat):
            s += 1
        if fa["key"] == "m365" and "copilot" in plat:
            s += 1
        sec = fa["section"]
        if sec.startswith("act") and int(sec[3:]) in [int(x) for x in known["actsFocus"] if str(x).isdigit()]:
            s += 2
        scores.append((s, fa["key"]))
    scores.sort(key=lambda x: (-x[0], [f["key"] for f in cat["focusAreas"]].index(x[1])))
    return [k for s, k in scores if s > 0][:3] or ["fabric", "iq", "toolbox"]


AUD = {"exec": "exec", "executive": "exec", "biz": "business", "business": "business", "tech": "technical", "technical": "technical", "full": "business"}


def default_answers(known, cat):
    aud = AUD.get(str(known["cut"]).lower(), "business")
    focus = score_focus(known, cat)
    secs = {k: "include" for k in SECTION_KEYS}
    for f in focus:
        fa = next(x for x in cat["focusAreas"] if x["key"] == f)
        secs[fa["section"]] = "focus"
    per = stakeholder({"audience": {"stakeholders": known["stakeholders"]}}, "person")
    return {"audience": aud, "minutes": cat["audiences"][aud]["minutes"], "sections": secs, "focusAreas": focus, "fixed": [],
            "hero": known["hero"], "outcome": known["outcome"], "person": {"name": per.get("name", ""), "role": per.get("role", "")},
            "decision": known["decision"], "request": "", "proofMoments": [], "stance": known["lead"] or "dual", "avoid": [], "competitors": []}


# ---------------------------------------------------------------------------------------------------------------------
# Phase 2: the intent interview. Sections and focus areas come FIRST, pre-filled; only open questions are asked.
# ---------------------------------------------------------------------------------------------------------------------
def build_questions(known, cat, d):
    secs = [{"key": s["key"], "name": s["name"], "covers": s["covers"], "default": d["sections"][s["key"]],
             "why": ("a focus area lives here" if d["sections"][s["key"]] == "focus" else "standard depth for a " + d["audience"] + " audience")} for s in cat["sections"]]
    fas = [{"key": f["key"], "name": f["name"], "section": f["section"], "selected": f["key"] in d["focusAreas"]} for f in cat["focusAreas"]]
    knownList = [["Customer", known["customer"] + (" \u00b7 " + known["industry"] if known["industry"] else "")],
                 ["Use case", known["useCase"]], ["Outcome", known["outcome"]],
                 ["Hero metric", (known["hero"].get("label", "") + ": " + str(known["hero"].get("before", "")) + " to " + str(known["hero"].get("after", ""))) if known["hero"] else ""],
                 ["The person", (d["person"]["name"] + ", " + d["person"]["role"]).strip(", ")], ["Daily decision", known["decision"]],
                 ["In the room", ", ".join(known["roles"])], ["Data platforms", ", ".join(p for p in known["platforms"] if re.search(r"databricks|fabric|snowflake|power bi|oracle|sap|sql", p, re.I))],
                 ["Platforms in play", ", ".join(known["platforms"])], ["Narrative lead", known["lead"]], ["Agent", known["agent"]],
                 ["Business Plugin", (known["plugin"] or {}).get("name", "")], ["Toolbox", known["toolbox"]]]
    knownList = [k for k in knownList if str(k[1]).strip()]
    groups = [
        {"id": "sections-and-focus", "title": "1. Sections and focus areas (answer this first)",
         "prompt": "Which sections do we play, and how deep? Mark each Focus, Include, Brief or Skip, and pick up to four focus areas. "
                   "Focus gets the most time: the positioning slide, extra interactive scenes, deeper builds and the technical detail. "
                   "Brief gets one short scene. Skip stays available in Organize Run.",
         "sections": secs, "focusAreas": fas, "maxFocusAreas": 4,
         "timeBudget": {"minutes": d["minutes"], "note": "Default for " + ("an " if cat["audiences"][d["audience"]]["name"].lower()[:1] in "aeiou" else "a ") + cat["audiences"][d["audience"]]["name"].lower() + " audience; the storyboard fits the run to it."}},
        {"id": "audience-and-time", "title": "2. Audience and time", "known": known["cut"] != "", "default": {"audience": d["audience"], "minutes": d["minutes"]},
         "prompt": "Who is in the room, and how many minutes do we have? (exec, business or technical)", "options": ["exec", "business", "technical"]},
        {"id": "outcome", "title": "3. The outcome and the hero metric", "known": bool(known["hero"]), "default": {"outcome": known["outcome"], "hero": known["hero"]},
         "prompt": "What outcome do they care about, and which one number proves it (today and the goal)?"},
        {"id": "person-and-decision", "title": "4. The person and their decision", "known": bool(d["person"]["name"] and known["decision"]),
         "default": {"person": d["person"], "decision": known["decision"]},
         "prompt": "Whose day do we follow, and what decision do they make every day? (the question they would ask the agent)"},
        {"id": "proof-moments", "title": "5. The proof moments that matter most", "known": False,
         "options": ["Microsoft 365 Copilot", "Fabric and Power BI", "Microsoft Foundry", "GitHub release gate", "Guardrails and agent controls", "Agent 365 and FinOps"],
         "prompt": "Which moments must land on screen?"},
        {"id": "positioning", "title": "6. Positioning stance", "known": bool(known["lead"]), "default": {"stance": known["lead"] or "dual"},
         "options": ["dbx (Databricks lead)", "fab (Fabric lead)", "dual", "snowflake"], "prompt": "Lead with Databricks, Fabric or both? Any other platforms or competitors in play?"},
        {"id": "avoid", "title": "7. Anything to avoid", "known": False, "prompt": "Topics, products, names or numbers to keep off the screen?"},
        {"id": "voice", "title": "8. Voice-over", "known": False, "default": {"voice": "both"},
         "options": ["both (Ava and Andrew, switchable in presenter view)", "ava (Ava only)", "andrew (Andrew only)", "none (narration text only)"],
         "prompt": "Narration: Ava, Andrew or both (switchable in presenter view)? Embed the recording for a leave-behind? Ava and Andrew are "
                   "Microsoft's natural neural voices; one narrates at a time, never mixed. Each recorded narrator adds about 0.46 MB per narrated "
                   "minute to each file (a 45-minute run narrates about 25 to 30 minutes, so 12 to 14 MB per narrator). Recordings sound the same "
                   "in Edge, Chrome, Safari and Teams; without one, Edge reads the narration live with the same narrator and other browsers show "
                   "captions. The presenter view adds the speaker coach: narrate to the room, or rehearse with the coach."},
    ]
    return {"customer": known["customer"], "known": knownList, "defaults": d, "groups": groups,
            "answerTemplate": {"audience": d["audience"], "minutes": d["minutes"], "sections": d["sections"], "focusAreas": d["focusAreas"],
                               "person": d["person"], "decision": d["decision"], "request": "", "hero": d["hero"], "proofMoments": [], "stance": d["stance"], "avoid": [], "voice": "both"}}


def questions_md(q):
    L = ["# Intent interview \u00b7 " + q["customer"], "", "## What we already know", ""]
    L += ["- **" + k + ":** " + str(v) for k, v in q["known"]]
    g = q["groups"][0]
    L += ["", "## " + g["title"], "", g["prompt"], "", "| Section | Default | What it covers |", "|---|---|---|"]
    L += ["| " + s["name"] + " | **" + s["default"].capitalize() + "** | " + s["covers"] + " |" for s in g["sections"]]
    L += ["", "Focus areas (pick up to " + str(g["maxFocusAreas"]) + "; pre-selected from prior context are ticked):", ""]
    L += ["- [" + ("x" if f["selected"] else " ") + "] " + f["name"] + " (" + f["section"] + ")" for f in g["focusAreas"]]
    L += ["", "Time budget: **" + str(g["timeBudget"]["minutes"]) + " minutes**. " + g["timeBudget"]["note"], ""]
    for g in q["groups"][1:]:
        L += ["## " + g["title"] + (" (known, confirm only)" if g.get("known") else ""), "", g["prompt"]]
        if g.get("default"):
            L += ["", "Default: `" + json.dumps(g["default"], ensure_ascii=False) + "`"]
        if g.get("options"):
            L += ["", "Options: " + ", ".join(g["options"])]
        L.append("")
    return "\n".join(L)


def parse_answers(args, known, cat):
    d = default_answers(known, cat)
    fixed = set()
    if args.answers and os.path.isfile(args.answers):
        a = demojibake(load_json(args.answers))
        for k, v in a.items():
            if k == "sections" and isinstance(v, dict):
                for s, w in v.items():
                    if s in d["sections"] and str(w).lower() in cat["weights"]:
                        d["sections"][s] = str(w).lower()
                        fixed.add(s)
            elif v not in (None, "", [], {}):
                d[k] = v
    if args.audience:
        d["audience"] = AUD.get(args.audience.lower(), "business")
        if not args.minutes and not (args.answers and "minutes" in (load_json(args.answers) if os.path.isfile(args.answers) else {})):
            d["minutes"] = cat["audiences"][d["audience"]]["minutes"]
    if args.minutes:
        d["minutes"] = int(args.minutes)
    if args.focus:
        d["focusAreas"] = [x.strip() for x in args.focus.split(",") if x.strip()]
    keys = [f["key"] for f in cat["focusAreas"]]
    d["focusAreas"] = [f for f in d["focusAreas"] if f in keys][:4]
    if args.sections:
        for kv in args.sections.split(","):
            if "=" in kv:
                s, w = [x.strip().lower() for x in kv.split("=", 1)]
                if s in d["sections"] and w in cat["weights"]:
                    d["sections"][s] = w
                    fixed.add(s)
    # a focus area lifts its section to Focus, unless the user set that section explicitly
    for s in SECTION_KEYS:
        if s not in fixed and d["sections"][s] == "focus" and not any(f["section"] == s for f in cat["focusAreas"] if f["key"] in d["focusAreas"]):
            d["sections"][s] = "include"
    for f in d["focusAreas"]:
        sec = next(x["section"] for x in cat["focusAreas"] if x["key"] == f)
        if sec not in fixed:
            d["sections"][sec] = "focus"
    d["fixed"] = sorted(fixed)
    return d


# ---------------------------------------------------------------------------------------------------------------------
# Phase 3: the storyboard, weighted by the answers and fitted to the time budget
# ---------------------------------------------------------------------------------------------------------------------
UI_DESC = {
    "landscape": ("The agent landscape: every platform they run now ships agents", "frames the trust boundary before any product appears"),
    "meet": ("Meet {customer}: the person, the systems, what holds them back, the goal", "puts their own world on screen in the first minutes"),
    "team": ("The six teams behind one agent, each with its function tag", "shows trust is a team sport: Business, Engineering, Data, Security, Quality & Risk, Executive"),
    "decision": ("One decision crosses all seven acts", "the thread the whole walkthrough follows"),
    "act": ("Act {n} in the product: {surface}, click by click, with Before and Now", "the proof moment for this act"),
    "act-exec": ("Act {n} in one moment: the headline, the proof and the trust answer", "keeps the act in the story at executive pace"),
    "build3d": ("How the agent was built: model, harness and where it runs, in 3D", "any framework, one trusted runtime"),
    "iq": ("Knowledge and meaning: Foundry IQ and Fabric IQ side by side", "the context every agent reasons with"),
    "fabric-report": ("The Power BI report on the semantic model, sliced live", "the number leaders already watch is the number agents use"),
    "fabric-model": ("The semantic model in Fabric: tables, the DAX behind the key measure, row-level security with View as", "business meaning and permissions defined once"),
    "fabric-ontology": ("Fabric IQ ontology: entities bound to OneLake tables, with one business rule", "agents reason with what the business means, not raw tables"),
    "onelake": ("The OneLake catalog: mirrored catalogs, shortcuts and mirrored databases", "one estate, no second copy"),
    "fabric-agent": ("A Fabric data agent answers on the semantic model, then the same number in Microsoft 365 Copilot", "one governed number everywhere people ask"),
    "bplugin": ("The {orgIq} Business Plugin: four IQs, skills, the approval boundary, Foundry Toolboxes inside", "package context once, inherited by every assistant"),
    "rewire": ("Before: every team wires every agent to every system. After: one governed toolbox (Play to loop)", "the N\u00d7M problem, solved on screen"),
    "foundry-toolbox": ("The Foundry Toolbox page: tools, Can read and Can do, runs as the person, approvals, versions, one MCP endpoint", "governed tools any agent can reuse"),
    "toolbox": ("The Foundry Toolbox: five gates on every tool call", "how every call is authorized, guarded and traced"),
    "retrieval": ("Same question, two people: permission-trimmed answers", "identity decides what each person sees"),
    "datapath": ("The data path: models today, OneLake next, one governed copy", "a practical route, not a migration"),
    "quality": ("How good is defined, tested and proven before it ships", "the team's own rubric decides the release"),
    "profile": ("The trust profile: eight answers, each enforced where it lives", "the evidence a CISO signs"),
    "optimizer": ("The optimizer proposes, the evaluations decide", "better every week, with a way back"),
    "runtime": ("Every agent at run time, yours and theirs, under one control plane", "Agent 365 sees and stops any agent"),
    "finops": ("Every token accounted for: cost per outcome, budgets and caps", "financial trust next to quality"),
    "after": ("Friday: the outcome, in their numbers", "the before and after on the hero metric"),
    "close": ("Five questions answered, and how we start", "the next step: align, prove one agent, scale"),
    "deepdive:1": ("Two identities on every call: the same question, three views", "row filters and masks at query time"),
    "deepdive:3": ("Inside the agent: six parts, each one a trust guarantee", "the anatomy, for the architects"),
    "deepdive:4": ("No passing rubric, no merge: the quality gate", "the GitHub release gate in detail"),
    "deepdive:5": ("Four intervention points, and the near miss", "guardrails on what goes in and what comes back"),
    "deepdive:6": ("Governed like an employee: block the agent, every channel stops", "the kill switch, live"),
    "deepdive:7": ("What the optimizer can change, and what it never can", "tuning inside the guardrails"),
}
SURFACE = {1: "Microsoft Foundry", 2: "Microsoft 365 Copilot, permission-trimmed side by side", 3: "a GitHub pull request with the evaluation gate",
           4: "Microsoft 365 Copilot with four guards", 5: "Microsoft 365 Copilot: plug-in or trusted agent", 6: "Microsoft Foundry: the weekly tune-up",
           7: "a blocked device, Agent 365 and the kill switch"}
AREA_FOR_PRESET = {}


def scene_id(kind, x, sec):
    if kind == "master":
        return "m%03d" % int(x)
    p = str(x)
    if p in ("act", "act-exec"):
        return ("a" if p == "act" else "e") + sec[3:]
    return "u-" + p.replace(":", "-")


def storyboard(known, ans, cat, index):
    secs_cfg = cat["secs"]
    boost = cat.get("focusBoost", 1.3)
    weights = dict(ans["sections"])
    fixed = set(ans.get("fixed") or [])
    areas = [f for f in cat["focusAreas"] if f["key"] in ans["focusAreas"]]
    dropped = []

    def secs_of(kind, x, w):
        base = secs_cfg["master"] if kind == "master" else secs_cfg.get(str(x).split(":")[0], 70)
        return int(round(base * (boost if w == "focus" and kind != "master" else (1.25 if w == "focus" else 1))))

    def build(weights, trim=0):
        items, seen = [], set()

        def add(sec, kind, x, why, area=None, optional=False):
            sid = scene_id(kind, x, sec)
            if sid in seen:
                return
            if kind == "master":
                s = index.get(int(x)) or {}
                if s.get("internal") or not s:
                    return
            seen.add(sid)
            items.append({"id": sid, "section": sec, "weight": weights[sec], "kind": kind, "x": x, "why": why, "area": area, "optional": optional,
                          "secs": secs_of(kind, x, weights[sec])})
        for sec in SECTION_KEYS:
            w = weights[sec]
            if w == "skip":
                continue
            masters = cat["framing"][sec].get(w) or []
            uis = cat["ui"][sec].get(w) or []
            if w == "brief" and sec.startswith("act"):
                masters = []
            for m in masters:
                add(sec, "master", m, "positioning and framing" if sec.startswith("act") else "the framing for the " + ("opening" if sec == "opening" else "close"))
            sec_areas = [a for a in areas if a["section"] == sec]
            for u in uis:
                if sec == "close":
                    continue
                add(sec, "ui", u, UI_DESC.get(u if u in UI_DESC else u.split(":")[0], ("", ""))[1])
            if w == "focus":
                for a in sec_areas:
                    for m in a["masters"]:
                        add(sec, "master", m, "positioning for the focus area: " + a["name"], a["key"])
                    for k, u in enumerate(a["scenes"]):
                        add(sec, "ui", u, UI_DESC.get(u, ("", ""))[1] + " (focus: " + a["name"] + ")", a["key"], optional=k >= 2)
            elif w == "include":
                for a in sec_areas:
                    if a["scenes"]:
                        add(sec, "ui", a["scenes"][0], UI_DESC.get(a["scenes"][0], ("", ""))[1] + " (focus: " + a["name"] + ")", a["key"])
            if sec == "close":
                for u in uis:
                    add(sec, "ui", u, UI_DESC.get(u, ("", ""))[1])
            if sec in ("opening", "close"):
                pref = {"opening": ["m000", "m264", "u-landscape", "m006", "u-meet", "u-team", "m008", "m010", "u-decision"],
                        "close": ["u-after", "m123", "m127", "u-close"]}[sec]
                sub = [i for i in items if i["section"] == sec]
                rest = [i for i in items if i["section"] != sec]
                sub.sort(key=lambda i: pref.index(i["id"]) if i["id"] in pref else 50)
                items[:] = rest + sub
        # trimming: drop optional focus-area scenes from the end until the budget fits
        if trim:
            opt = [i for i, it in enumerate(items) if it["optional"]]
            for i in sorted(opt[-trim:], reverse=True):
                dropped.append(items[i]["id"])
                items.pop(i)
        return items

    budget = int(ans["minutes"]) * 60
    tot = lambda xs: sum(i["secs"] for i in xs)
    fit = []
    state = {"trim": 0, "trim2": False, "pace": 1.0}

    def rebuild():
        its = build(weights, state["trim"])
        if state["trim2"]:
            # the last structural trim: each focus area keeps its first scene only
            seen_area = set()
            keep = []
            for i in its:
                if i["kind"] == "ui" and i.get("area"):
                    if i["area"] in seen_area:
                        dropped.append(i["id"])
                        continue
                    seen_area.add(i["area"])
                keep.append(i)
            its = keep
        for i in its:
            i["base"] = i["secs"]
        return its

    def pace_to(its, floor):
        """A tighter pace before anything else goes: every scene shortened evenly, never below `floor` of its planned time."""
        t = tot(its)
        if t <= budget:
            return its, True
        p = budget / float(t)
        if p < floor:
            return its, False
        for i in its:
            i["secs"] = int(i["base"] * p)
        state["pace"] = p
        return its, True

    dropped.clear()
    items = rebuild()
    ok = tot(items) <= budget
    # 1. optional focus-area scenes, from the end of the run
    n_opt = sum(1 for i in items if i["optional"])
    while not ok and state["trim"] < n_opt:
        state["trim"] += 1
        dropped.clear()
        items = rebuild()
        ok = tot(items) <= budget
    if state["trim"]:
        fit.append("trimmed %d optional focus scene(s)" % state["trim"])
    # 2. a tighter pace, up to 15 percent shorter per scene
    if not ok:
        items, ok = pace_to(items, 0.85)
    # 3. Include sections become Brief, in the catalog's demote order (Focus sections keep their depth), each time trying the pace again
    for sec in cat["demoteOrder"] + ["opening", "close"]:
        if ok:
            break
        if sec not in fixed and weights.get(sec) == "include":
            weights[sec] = "brief"
            fit.append("%s Include to Brief" % sec)
            dropped.clear()
            items = rebuild()
            ok = tot(items) <= budget
            if not ok:
                items, ok = pace_to(items, 0.85)
    # 4. up to 25 percent shorter, then each focus area keeps only its first scene
    if not ok:
        items, ok = pace_to(items, 0.75)
    if not ok:
        state["trim2"] = True
        dropped.clear()
        items = rebuild()
        fit.append("each focus area keeps its first scene only")
        ok = tot(items) <= budget
        if not ok:
            items, ok = pace_to(items, 0.75)
    if state["pace"] < 1.0:
        fit.append("every scene at %d%% of its planned time (a tighter pace)" % int(state["pace"] * 100))
    total = tot(items)
    for i in items:
        i.pop("base", None)
    # describe each item
    for it in items:
        if it["kind"] == "master":
            s = index.get(int(it["x"])) or {}
            it["title"] = s.get("title", "Master slide %s" % it["x"])
            it["sees"] = "Master slide " + str(int(it["x"]) + 1) + ": " + it["title"]
        else:
            u = str(it["x"])
            n = int(it["section"][3:]) if it["section"].startswith("act") else 0
            d = UI_DESC.get(u, (u, ""))
            it["sees"] = d[0].format(customer=known["customer"], n=n, surface=SURFACE.get(n, ""), orgIq=known["orgIq"])
            it["title"] = it["sees"].split(":")[0] if u not in ("act", "act-exec") else "Act %d" % n
        it["minutes"] = round(it["secs"] / 60.0, 1)
    mins = {}
    for s in SECTION_KEYS:
        v = sum(i["secs"] for i in items if i["section"] == s)
        if v:
            mins[s] = round(v / 60.0, 1)
    v = str(ans.get("voice", "both")).strip().lower()
    voice = "none" if v in ("none", "no", "off", "false") else (v if v in ("ava", "andrew", "both") else "both")
    return {"customer": known["customer"], "audience": ans["audience"], "budgetMinutes": int(ans["minutes"]), "totalMinutes": round(total / 60.0, 1),
            "fits": total <= budget, "toleranceMinutes": 0, "pace": round(state["pace"], 2), "fit": fit, "sections": weights, "focusAreas": ans["focusAreas"],
            "minutes": mins, "trimmed": dropped, "items": items, "voice": voice, "voicePlan": voice_plan(voice), "useCase": uc_summary(known)}


def voice_plan(voice):
    """What recording is possible here, before anything is promised: the backend policy (TA_VOICE_BACKEND) and what it allows."""
    try:
        sys.path.insert(0, HERE)
        import tacw_voice as V
        pol = V.backend_policy() if hasattr(V, "backend_policy") else "auto"
        av = V.available_backends(pol) if hasattr(V, "backend_policy") else V.available_backends()
    except Exception:
        pol, av = "auto", []
    return {"policy": pol, "available": av}


def uc_summary(known):
    uc = known.get("uc") or {}
    a = uc.get("actions") or {}
    return {"title": uc.get("title", ""), "decision": uc.get("decision", ""), "request": uc.get("request", ""), "agent": uc.get("agent", ""),
            "mode": a.get("mode", "act"), "signOff": a.get("signOff", ""), "prohibited": a.get("prohibited", []), "domain": uc.get("domain", ""),
            "storyFrom": "the industry pack" if uc.get("packFits") else "the use case"}


def storyboard_md(sb, cat):
    names = {s["key"]: s["name"] for s in cat["sections"]}
    fa = {f["key"]: f["name"] for f in cat["focusAreas"]}
    uc = sb.get("useCase") or {}
    vp = sb.get("voicePlan") or {}
    rec = {"both": "Ava and Andrew", "ava": "Ava", "andrew": "Andrew"}.get(sb.get("voice", "both"), "")
    if sb.get("voice") == "none":
        vline = "narration text only, not recorded: Edge reads it live with Ava or Andrew, other browsers show captions"
    elif vp.get("available") or vp.get("policy") == "cache":
        vline = ("%s requested (render with --voice %s). Recording backend policy: %s (%s). The render reports what was actually recorded "
                 "(\"22 of 22 parts\") and rewrites this line with it" % (rec, sb.get("voice"), vp.get("policy", "auto"),
                                                                       ", ".join(vp.get("available") or []) or "earlier recordings on this machine only"))
    else:
        vline = ("%s requested, but no recording backend is allowed here (policy %s): unless one is set up before the render, the narration "
                 "plays live in Edge or as captions. For real account content use Azure AI Speech in your tenant (AZURE_SPEECH_KEY, "
                 "AZURE_SPEECH_REGION, TA_VOICE_BACKEND=azure)" % (rec, vp.get("policy", "auto")))
    over = "" if sb["fits"] else " \u00b7 **over budget**: drop a focus area or set a section to Brief or Skip, then rerun"
    L = ["# Storyboard \u00b7 " + sb["customer"], ""]
    if uc.get("title"):
        L += ["**Use case:** " + uc["title"] + " \u00b7 **Decision:** " + (uc.get("decision") or "") + "  ",
              "**The question the agent answers:** " + (uc.get("request") or "") + "  ",
              "**Agent:** " + (uc.get("agent") or "") + " \u00b7 **Boundary:** " + ("draft only: the agent drafts and cites, %s signs off, nothing is written%s" % (
                  uc.get("signOff") or "a person", (" (never " + ", ".join(uc.get("prohibited")) + ")") if uc.get("prohibited") else "") if uc.get("mode") == "draft"
                  else "every write waits for a person's approval") + " \u00b7 **Story from:** " + uc.get("storyFrom", "the use case") + "; every number is sample data", ""]
    L += ["**Audience:** " + sb["audience"] + " \u00b7 **Budget:** " + str(sb["budgetMinutes"]) + " min (a hard cap) \u00b7 **Planned:** " + str(sb["totalMinutes"]) + " min" + over,
          ""]
    if sb.get("fit"):
        L += ["**To fit the budget:** " + "; ".join(sb["fit"]) + ".", ""]
    L += ["**Focus areas:** " + (", ".join(fa.get(k, k) for k in sb["focusAreas"]) or "none"), "",
          "**Voice-over:** " + vline + " \u00b7 speaker coach in presenter view", "",
          "| Section | Weight | Minutes | Scenes |", "|---|---|---:|---:|"]
    for s in SECTION_KEYS:
        n = sum(1 for i in sb["items"] if i["section"] == s)
        L.append("| " + names[s] + " | **" + sb["sections"][s].capitalize() + "** | " + str(sb["minutes"].get(s, 0)) + " | " + str(n) + " |")
    L += ["", "## Run of show", ""]
    k, cur = 0, None
    for it in sb["items"]:
        if it["section"] != cur:
            cur = it["section"]
            L += ["", "### " + names[cur] + " \u00b7 " + sb["sections"][cur].capitalize() + " \u00b7 " + str(sb["minutes"].get(cur, 0)) + " min", ""]
        k += 1
        tag = "Master" if it["kind"] == "master" else "Interactive"
        L.append(str(k) + ". **" + tag + "** \u00b7 " + it["sees"] + " \u00b7 " + str(it["minutes"]) + " min" + (" \u00b7 _focus_" if it.get("area") else "") + "  \n   _Why:_ " + (it["why"] or ""))
    if sb["trimmed"]:
        L += ["", "Trimmed to fit the time budget (still in the Organize Run library): " + ", ".join(sb["trimmed"])]
    skipped = [names[s] for s in SECTION_KEYS if sb["sections"][s] == "skip"]
    if skipped:
        L += ["", "Skipped (available in the Organize Run library): " + ", ".join(skipped)]
    L += ["", "Approve, or tell me what to change: a section's weight, the focus areas, the minutes, or a scene to add or drop.", ""]
    return "\n".join(L)
# ---------------------------------------------------------------------------------------------------------------------
# Phase 4: the spec scaffold. A complete first draft in the renderer's contract, written with the brief's people,
# decision, systems and numbers plus the industry pack. The agent then edits it with the customer's own words.
# ---------------------------------------------------------------------------------------------------------------------
NAME_POOL = ["Sam Rivera", "Jordan Kim", "Alex Morgan", "Taylor Brooks", "Riley Chen", "Casey Patel", "Jamie Ortiz"]
PLATFORM_DISPLAY = {"databricks": "Azure Databricks", "fabric": "Microsoft Fabric", "snowflake": "Snowflake"}


def tc(tool, as_, args, result, ms, check, status, plain, platform, server, via="toolbox"):
    return {"tool": tool, "as": as_, "args": args, "result": result, "ms": ms, "check": check, "status": status, "plain": plain,
            "via": via, "platform": platform, "server": server, "trace": h8(tool, as_, result)}


def run(secs, tokens, key):
    return {"secs": secs, "tokens": tokens, "cost": "$%.3f" % (tokens / 100000.0), "trace": h8("run", key) + h8(key, secs), "id": "run_" + h8(key)[:6]}


class Names:
    def __init__(self, known, ans, P):
        st = {s.get("slot"): s for s in known["stakeholders"]}
        used = set(s.get("name") for s in known["stakeholders"])
        pool = [n for n in NAME_POOL if n not in used]
        per = ans.get("person") or {}
        self.C, self.CS = known["customer"], known["short"]
        self.PF = per.get("name") or st.get("person", {}).get("name") or pool.pop(0)
        self.PR = per.get("role") or st.get("person", {}).get("role") or (known.get("uc") or {}).get("persona") or "Operations lead"
        self.P = first(self.PF)
        self.S2F = pool.pop(0)
        self.S2 = first(self.S2F)
        self.S2R = P["second"]["role"]
        b = st.get("builder") or {}
        self.BF = b.get("name") or "the AI Platform team"
        self.BR = b.get("role") or "Head of AI Platform Engineering"
        self.B = first(self.BF) if b.get("name") else "the platform team"
        d = st.get("dataLead") or st.get("data") or {}
        self.DF, self.DR = d.get("name") or pool.pop(0), d.get("role") or "Head of Data"
        s = st.get("ciso") or st.get("security") or {}
        self.SECF, self.SECR = s.get("name") or "IT security", s.get("role") or "Chief Information Security Officer"
        self.SEC = first(self.SECF) if s.get("name") else "IT security"
        q = st.get("qualityLead") or st.get("quality") or {}
        self.QF, self.QR = q.get("name") or pool.pop(0), q.get("role") or "Director of Quality & Risk"
        self.Q = first(self.QF)
        sp = st.get("sponsor") or {}
        self.SPF, self.SPR = sp.get("name") or "the executive sponsor", sp.get("role") or "Chief Information Officer"
        self.SP = first(self.SPF)
        uc = known.get("uc") or {}
        if uc.get("agent"):
            self.AGN, self.AG, self.AGID = uc["agent"], uc["agentShort"], uc["agentId"]
        else:
            self.AGN, self.AG, self.AGID = agent_names(known.get("agent"), known["useCase"])
        self.TB = known["toolbox"]
        self.IQ = known["orgIq"]
        self.teams = {k: (st.get(slot) or {}).get("orgTag") for k, slot in (("user", "person"), ("builder", "builder"), ("data", "dataLead"), ("security", "ciso"), ("quality", "qualityLead"), ("sponsor", "sponsor"))}


def make_spec(known, ans, sb, cat, index, kit):
    UC = known["uc"]
    P, off_topic = adapt_pack(known["pack"], UC, known)
    N = Names(known, ans, P)
    C, CS = N.C, N.CS
    it, its = P["item"], P["items"]
    R = P["records"]
    pol, sor, sens = P["policy"], P["sor"], P["sens"]
    M = P["model"]
    dp = str(known["dataPlatform"] or ("fabric" if known["lead"] == "fab" else "databricks")).lower()
    if dp not in PLATFORM_DISPLAY:
        dp = "databricks"
    if dp == "fabric":
        M["tables"] = [[t[0], t[1], t[2], t[3].replace("Azure Databricks", "OneLake").replace("gold.", "lakehouse gold.") if "Azure Databricks" in t[3] else t[3], t[4]] for t in M["tables"]]
    DP = PLATFORM_DISPLAY[dp]
    hero = ans.get("hero") or known["hero"] or {}
    hero = {"label": hero.get("label") or "Time to a decision", "before": str(hero.get("before") or "40 min"), "after": str(hero.get("after") or "6 min")}
    request = ans.get("request") or P["request"]
    decision = ans.get("decision") or known["decision"] or request
    runS = int(known.get("runSeconds") or 44)
    unitL = P["unitLabel"]
    u0 = P["units"][0][0]
    excluded = " ".join(known["exclude"]).lower()
    persona_scope = "Every %s %s may see across %s, names included" % (it, N.P, "all " + unitL.lower() + "s")
    focus = ans["focusAreas"]
    fa_names = {f["key"]: f["name"] for f in cat["focusAreas"]}
    SPOKEN = {"fabric": "Fabric and the Power BI semantic models", "iq": "Microsoft IQ and the Business Plugin", "toolbox": "the Foundry Toolbox", "identity": "identity and permissions",
              "quality": "quality and evaluations", "guardrails": "guardrails and agent controls", "m365": "the Microsoft 365 Copilot experience", "github": "the GitHub release gate",
              "agent365": "Agent 365 and FinOps", "coexist": "how it all works alongside the platforms you already run"}
    spoken = lambda f: SPOKEN.get(f) or fa_names.get(f, f)
    focus_txt = oxford([spoken(f) for f in focus])
    meas = M["measures"]
    key_meas = meas[0][0]

    # ---------------- lakehouse tool, by data platform
    if dp == "databricks":
        LT = {"tool": "genie.ask", "src": "Azure Databricks Genie over " + P["gold"], "server": "Databricks managed MCP", "platform": "Databricks", "args": {"space": P["model"]["workspace"] + " lakehouse"}, "check": "Unity Catalog row filter: your %ss only" % unitL.lower()}
    elif dp == "snowflake":
        LT = {"tool": "cortex.ask", "src": "Snowflake Cortex Agents over the warehouse", "server": "Snowflake managed MCP", "platform": "Snowflake", "args": {"agent": P["model"]["workspace"]}, "check": "Snowflake row access policy"}
    else:
        LT = {"tool": "fabric_agent.ask", "src": "Fabric data agent over the %s lakehouse" % P["model"]["workspace"], "server": "Fabric data agent MCP", "platform": "Fabric", "args": {"agent": P["model"]["workspace"] + " data agent"}, "check": "OneLake security: your %ss only" % unitL.lower()}
    tools_def = [
        {"name": LT["tool"], "source": LT["src"], "mode": "OAuth passthrough as the user", "approval": False, "kind": "know"},
        {"name": "fabric_iq.ask", "source": "Power BI semantic model: " + M["name"], "mode": "On behalf of the user, row-level security", "approval": False, "kind": "know"},
        {"name": P["tools"]["policy"], "source": "Foundry IQ knowledge base: " + pol["kb"], "mode": "Document permissions of the user", "approval": False, "kind": "know"},
        {"name": "work_iq.ask", "source": "Work IQ: team meetings, chats and files", "mode": "Microsoft 365 permissions of the user", "approval": False, "kind": "know"},
        {"name": P["tools"]["sor"], "source": sor["name"][0].upper() + sor["name"][1:] + " API through API Management", "mode": "As the user, live", "approval": False, "kind": "know"},
        {"name": sor["tool"], "source": sor["name"][0].upper() + sor["name"][1:] + " API through API Management", "mode": "As the user; the system rechecks role and limits", "approval": True, "kind": "do"},
        {"name": sor["req"], "source": sor["name"][0].upper() + sor["name"][1:] + " API through API Management", "mode": "As the user", "approval": True, "kind": "do"}]

    def T(tool, who_, result, ms, check, plain, status="ok", args=None):
        d = next(x for x in tools_def if x["name"] == tool)
        plat = {"genie.ask": "Databricks", "cortex.ask": "Snowflake", "fabric_agent.ask": "Fabric", "fabric_iq.ask": "Power BI", "work_iq.ask": "Microsoft 365"}.get(tool, "SharePoint" if tool == P["tools"]["policy"] else sor["short"])
        srv = {"genie.ask": "Databricks managed MCP", "cortex.ask": "Snowflake managed MCP", "fabric_agent.ask": "Fabric data agent MCP", "fabric_iq.ask": "Fabric IQ semantic model", "work_iq.ask": "Work IQ"}.get(tool, "Foundry IQ knowledge base" if tool == P["tools"]["policy"] else "API Management")
        return tc(tool, "as " + who_, args or {"ask": request[:60]}, result, ms, check, status, plain, plat, srv)

    rows_today = [[r["id"], r["name"], r["what"], r["due"], r["next"]] for r in R]
    ready = [r for r in R if r["ready"]]
    notready = [r for r in R if not r["ready"]]
    r0, r1, r2 = R[0], R[1], R[2]
    rubric_thr, rb0, rb1 = 0.7, 0.58, 0.91

    # ---------------- people
    team_of = lambda k, dflt: N.teams.get(k) if N.teams.get(k) in TEAMS else dflt
    cast = [
        {"key": "person", "kind": "user", "name": N.PF, "role": N.PR, "initials": initials(N.PF), "team": team_of("user", "Business")},
        {"key": "second", "kind": "second", "name": N.S2F, "role": N.S2R, "initials": initials(N.S2F), "team": "Data"},
        {"key": "builder", "kind": "builder", "name": N.BF, "role": N.BR, "initials": initials(N.BF), "team": team_of("builder", "Engineering")},
        {"key": "data", "kind": "data", "name": N.DF, "role": N.DR, "initials": initials(N.DF), "team": team_of("data", "Data")},
        {"key": "itops", "kind": "admin", "name": "IT operations", "role": "Sign-in rules, devices and the list of every agent", "initials": "IT", "team": "Security"},
        {"key": "security", "kind": "security", "name": N.SECF, "role": N.SECR, "initials": initials(N.SECF), "team": team_of("security", "Security")},
        {"key": "quality", "kind": "quality", "name": N.QF, "role": N.QR, "initials": initials(N.QF), "team": team_of("quality", "Quality & Risk")},
        {"key": "sponsor", "kind": "sponsor", "name": N.SPF, "role": N.SPR, "initials": initials(N.SPF), "team": team_of("sponsor", "Executive")}]
    meta = {
        "customer": C, "customerShort": CS, "slug": known["slug"], "appTitle": sor["app"], "appSubtitle": known["useCase"], "useCaseTitle": known["useCase"] or ("Trusted agents at " + C),
        "industry": P["label"] if not known["industry"] else known["industry"], "generatedOn": "2026-11-30",
        "simulationNote": "Simulation. Fictional people and sample data. No live systems are connected.",
        "brand": {"primary": known["brand"] or "#5A2FC4", "primaryDark": "#3B1F8A", "accent": "#0A8F9B", "wordmark": C, "themeMode": "light"},
        "persona": {"name": N.PF, "first": N.P, "role": N.PR, "team": team_of("user", "Business"), "initials": initials(N.PF), "scope": persona_scope},
        "secondPersona": {"name": N.S2F, "first": N.S2, "role": N.S2R, "team": "Data", "initials": initials(N.S2F), "scope": P["second"]["scope"]},
        "cast": cast,
        "agent": {"name": N.AGN, "short": N.AG, "id": N.AGID, "initials": initials(N.AG), "builtOn": "Microsoft Foundry",
                  "purpose": "Pulls together the %s, %s and %s for every %s, checks it against %s and drafts the next step for %s's sign-off. It never acts on its own." % (DP + " data", M["name"] + " model", pol["short"], it, pol["what"], N.P),
                  "worksWith": [DP + " (" + P["gold"] + ")", M["name"] + " in Power BI", pol["kb"] + " in SharePoint", sor["name"][0].upper() + sor["name"][1:], "Microsoft 365"]},
        "week": {"label": "Week of Mon Nov 30, 2026", "startDate": "2026-11-30"}, "runSeconds": runS, "actOrder": "quality-first"}

    # ---------------- story: the decision, the week and the seven acts
    timeline = [{"key": "before", "day": "Last quarter", "label": "The pilot"}, {"key": "act1", "day": "Mon 7:30", "label": "The agent ships"},
                {"key": "act2", "day": "Mon 8:02", "label": N.P + " asks"}, {"key": "act3", "day": "Tue 10:30", "label": "The quality bar"},
                {"key": "act4", "day": "Wed 2:14", "label": "The near miss"}, {"key": "act5", "day": "Thu 9:00", "label": "Plug-in or agent"},
                {"key": "act6", "day": "Thu 4:00", "label": "Weekly tune-up"}, {"key": "act7", "day": "Fri 7:40", "label": "Every agent seen"},
                {"key": "after", "day": "Fri 5:30", "label": hero["label"]}]
    steps = [
        (1, "Its own ID from day one", "%s's team ships the agent its own way, and it gets its own ID from day one." % N.B, "A notebook on a laptop and one shared key: nobody can tell who is asking."),
        (2, "Reads every system as %s" % N.P, "It reads the data where it lives, as %s, and returns a decision, not rows." % N.P, "Copied data and a shared key: everyone sees everything."),
        (3, "Passed the quality bar", "Its answers passed %s's quality bar before it shipped." % N.Q, "Ten easy test cases, then a change nobody measured."),
        (4, "Leaks and tricks stopped", "Sensitive details are blocked before the agent reads them, and nothing is written until %s approves." % N.P, "A lookup brings back %s, and nobody notices." % sens["fields"]),
        (5, "Works where people work", "%s uses it in Copilot and Teams, and %s answers for it." % (N.P, N.SP), "A plug-in returns rows from one system, and nobody answers for it."),
        (6, "Every new version earns its place", "It gets better every week, and every new version earns its place.", "Fixes are guesses pushed on a hunch, with no way back."),
        (7, "On one list, one switch", "IT sees every agent, security watches each one work, and any agent can be stopped in one place.", "The builder moves teams, and nobody can find the agent to turn it off.")]
    decisionD = {"label": "One %s decision crosses every act." % it, "request": request, "steps": [{"act": a, "short": s, "plain": p, "breaks": b} for a, s, p, b in steps], "line": "Each act closes one of these gaps."}

    def act(n, day, time, title, question, promise, proof, trust, before, now, behind, cap, exec_, how, output, tech, extra=None):
        d = {"n": n, "act": n, "day": day, "time": time, "title": title, "question": question, "promise": promise, "proof": {"value": proof[0], "label": proof[1]},
             "trust": [{"key": k, "plain": p, "tech": t} for k, p, t in trust], "techAnswer": tech, "before": dict(zip(("title", "text", "cost", "failed"), before)),
             "now": {"headline": now[0], "value": now[1]}, "behind": [{"label": a, "plain": b, "text": c} for a, b, c in behind],
             "caption": {"before": cap[0], "now": cap[1]}, "exec": exec_, "how": how, "output": {"label": output[0], "plain": output[1]}}
        if extra:
            d.update(extra)
        return d

    def ex(headline, support, before, proof, pane, beats, card):
        return {"headline": headline, "support": support, "before": before, "proof": {"value": proof[0], "label": proof[1]}, "moment": {"pane": pane, "beats": beats}, "card": card}

    acts = [
        act(1, "Mon", "7:30 AM", "%s's team ships the agent its own way. It gets its own ID on day one." % N.B,
            "Can every team build agents its own way, without creating a new risk each time?", "Build your way. Any framework, any model, one trusted runtime.",
            ("1 agent, 1 ID", "its own Entra Agent ID, an owner and a sponsor, from the first deploy"),
            [("identity", "It has its own ID, %s's team owns it and %s sponsors it. It acts only for the person who asks." % (N.B, N.SP),
              "Microsoft Entra Agent ID created at the first deploy of %s, owner %s, sponsor %s, no standing data grants." % (N.AGID, N.BF, N.SPF))],
            ("A notebook on a laptop, one shared key", "The pilot ran in a notebook on one engineer's laptop with a single shared key into every system. Nobody could tell who was asking.",
             "One key for every system, copied three times, and no way to tell who did what", "Can every team build agents its own way, without creating a new risk each time?"),
            ("The agent ships in its own team's code, runs as a hosted agent, and has its own ID with an owner and a sponsor.", "The team kept its framework and tools. Foundry runs it with a private session per person and the last good version kept as the way back."),
            [("Their code", "The team's own code and tools, unchanged.", "Deployed as a Foundry hosted agent from the team's signed container image; the framework is unchanged."),
             ("Where it runs", "Local while they build, then Foundry runs it: a private workspace for each person.", "Local dev, self-hosted Container Apps or AKS, or Foundry hosted agents; here a hosted agent with one isolated session per user and immutable versions."),
             ("Its own ID", "Its own ID badge, with an owner and a sponsor. No access of its own to the data.", "Microsoft Entra Agent ID, owner and sponsor required, no standing grants on %s." % P["gold"]),
             ("Models", "Any model, called by name through one gateway.", "Models are reached through Azure AI Gateway, so they can be swapped, shared or failed over without touching the agent.")],
            ("Last quarter the pilot ran on a laptop with one shared key.", "Now it runs in one trusted place, with its own ID, an owner and a sponsor."),
            ex("%s's team ships the agent its own way, with its own ID." % N.B, "Their framework, their tools. Foundry runs it with a private session per person, and it has an owner and a sponsor from day one.", "Before: a notebook, a laptop and one shared key.", ("1 agent, 1 ID", "Owner and sponsor on file from the first deploy"), "main", [1, 2], "builders"),
            {"title": "From a repository to a trusted runtime", "steps": [{"label": "Their code", "text": "Merged in GitHub, built into a signed image"}, {"label": "Hosted agent", "text": "Deployed to Foundry with one session per user"}, {"label": "Agent ID", "text": "Entra Agent ID with owner and sponsor"}, {"label": "Gateway", "text": "Models reached by name through Azure AI Gateway"}], "note": "Build it your way. Run it in one trusted place."},
            ("The agent, live with its own ID", "Deployed from the team's own code, with an owner, a sponsor and the last version kept."),
            "Foundry hosted agents run the team's own container with a dedicated identity, isolated sessions and immutable versions; Azure AI Gateway fronts every model."),
        act(2, "Mon", "8:02 AM", "%s asks. %s gets a decision, from data that never moved." % (N.P, "She" if N.P else "They"),
            "Can agents use all of our data without copying it, and see only what each person may see?", "Meet your data where it lives. Give agents its meaning.",
            ("4 sources, 1 decision", "%s, the %s model, %s and the team's notes, each read as %s" % (DP, M["name"], pol["short"], N.P)),
            [("access", "It sees only what %s may see, checked by each system when it reads." % N.P, "%s's identity passes through to %s; %s keeps the rows to her role, and the model applies row-level security." % (N.P, DP, "Unity Catalog" if dp == "databricks" else "OneLake security")),
             ("context", "It uses the business's own definitions and %s." % pol["what"], "The %s semantic model supplies '%s' through Fabric IQ; Foundry IQ retrieves %s with document permissions and citations." % (M["name"], key_meas, pol["short"])),
             ("tools", "It reaches every system through the Foundry Toolbox the platform team set up once. Any change waits for %s." % N.P, "One Foundry Toolbox (%s) behind one MCP endpoint: tool search, an auth mode per tool, require-approval on every write." % N.TB)],
            ("One key for everyone, and rows instead of answers", "In the pilot every question ran on one shared key, so anyone could see every %s. It returned rows, and %s still had to work out what each one needed." % (it, N.P),
             "Every %s open to every pilot user, and rows instead of answers" % it, "Does the agent see only what the person asking is allowed to see?"),
            ("%s gets her %s and the next step for each. %s asks the same question and gets totals, with no names." % (N.P, its, N.S2), "The data stays where it lives, read as %s through the Foundry Toolbox, with the same numbers as the reports leaders already trust." % N.P),
            [("Identity", "Two identities on every lookup: %s, and the agent acting for her." % N.P, "%s signs in with Entra ID and %s carries its own Entra Agent ID; both travel on every call." % (N.P, N.AGID)),
             ("Toolbox", "One Foundry Toolbox to every system, set up once and reused by other teams.", "%s: one MCP endpoint, tool search, an auth mode per tool and a trace of every call." % N.TB),
             ("Data platform", "%s decides what %s may see, as always. Nothing was copied." % (DP, N.P), "%s enforces row filters and column masks when the query runs. No second copy, no second permission model." % ("Unity Catalog" if dp == "databricks" else "OneLake security")),
             ("Agent alone", "On its own the agent can't read a single record. It only works as the person asking.", "The agent identity has no grant on %s; every read runs on behalf of the signed-in user and is audited." % P["gold"])],
            ("Last quarter one shared key showed every record to every pilot user.", "Now the data stays where it lives, %s sees only her %s, and she gets a decision instead of rows." % (N.P, its)),
            ex("%s asks once. Four systems answer as %s, and she gets a decision." % (N.P, N.P), "Secure access was set up once. Every agent reuses it, and each lookup sees only what %s may see, from data that never moved." % N.P, "Before: one shared key showed everything to everyone, and it returned rows.", ("%d ready, %d with a next step" % (len(ready), len(notready)), "As %s, with %s cited" % (N.P, pol["short"])), "main", [1], "toolbox"),
            {"title": "One governed call path, every source", "steps": [{"label": N.P + " asks", "text": "In Microsoft 365 Copilot, signed in with Entra on a managed laptop"}, {"label": "Two identities", "text": "%s opens %s with its Agent ID; %s's identity travels with it" % (N.AGID, N.TB, N.P)}, {"label": "Tool search", "text": "Only the tools this question needs are loaded"}, {"label": "The source decides", "text": "Row filters and row-level security apply as %s" % N.P}, {"label": "One decision", "text": "The %s model and %s citations turn rows into a decision" % (M["name"], pol["short"])}], "note": "A data agent returns rows. A trusted agent returns a decision."},
            ("A cited answer for %s's %s" % (N.P, its), "Her %s with the next step for each, read as %s from four systems." % (its, N.P)),
            "Foundry reaches the data where it lives through the Toolbox: %s and the %s semantic model as %s, and Foundry IQ over SharePoint. Nothing is copied, and each platform enforces its own permissions." % (LT["src"], M["name"], N.P)),
        act(3, "Tue", "10:30 AM", "The first version misses %s's quality bar. The fix passes, so it ships." % N.Q,
            "How do we know its answers are right, and that they stay right?", "Prove it before it ships. Keep proving it after.",
            ("%.2f \u2192 %.2f" % (rb0, rb1), "against %s's bar of %.2f, on 120 real %s" % (N.Q, rubric_thr, its)),
            [("proof", "It passed %s's quality bar on 120 real %s before it shipped, and it is checked every hour since." % (N.Q, its), "Evaluations against the team's rubric run as a required check on every pull request; continuous evaluation samples live runs against the same rubric.")],
            ("Ten easy test cases, then a surprise", "The pilot was tested on ten easy questions. A later change started making calls it should have routed to a person, and nobody saw it for four days.", "Four days of unreviewed suggestions nobody measured", "How do we know its answers are right, and that they stay right?"),
            ("The first version scored %.2f and couldn't ship. The fix scored %.2f, and the last good version stays ready as the way back." % (rb0, rb1), "%s's team wrote down what good means. Every change is scored against it before it ships, and live answers are scored every hour." % N.Q),
            [("Rubric", "What good means, written by %s's team." % N.Q, "A weighted rubric with must-pass criteria, scored by an LLM judge calibrated on the team's own labels."),
             ("Gate", "No passing score, no release.", "A required status check in GitHub runs the evaluation on every pull request; merging is blocked below %.2f." % rubric_thr),
             ("Live", "The same bar, every hour, on real answers.", "Continuous evaluation samples live runs with the same rubric and alerts below the bar."),
             ("Versions", "Every release is a version; the last one stays ready.", "Immutable versions in Foundry; promote or roll back without redeploying.")],
            ("Last quarter the pilot was tested on ten easy questions.", "Now every change is scored against %s's bar before it ships, and live answers are scored every hour." % N.Q),
            ex("The first version missed the bar, so it never shipped.", "%s's team wrote down what good means. Every change is scored on real %s before it ships." % (N.Q, its), "Before: ten easy tests, then a surprise.", ("%.2f \u2192 %.2f" % (rb0, rb1), "Below the bar, blocked; the fix passed and shipped"), "main", [1, 2], "none"),
            {"title": "No passing rubric, no merge", "steps": [{"label": "Change", "text": "A pull request in GitHub"}, {"label": "Evaluate", "text": "120 real %s scored against the rubric" % its}, {"label": "Gate", "text": "Required check: below %.2f blocks the merge" % rubric_thr}, {"label": "Ship", "text": "Promoted as an immutable version; the last one pinned"}, {"label": "Keep proving", "text": "Continuous evaluation on live answers"}], "note": "Prove it before it ships. Keep proving it after."},
            ("The quality gate, passed", "Scored on 120 real %s against %s's bar, then live checks every hour." % (its, N.Q)),
            "Evaluations run in the GitHub pull request as a required check and continuously in Foundry on sampled production runs, both against the team's rubric."),
        act(4, "Wed", "2:14 PM", "A lookup brought back what nobody should have seen. It never reached the agent.",
            "Can the agent be tricked into leaking %s or taking a harmful action?" % sens["label"], "Controls at every boundary, not promises in a prompt.",
            ("4 guards, 0 leaks", "%s blocked before the agent read it, a hidden instruction ignored, a write approved by %s" % (sens["fields"], N.P)),
            [("guardrails", "Four guards check every call: who is asking, what goes in, what comes back and every change, which waits for %s." % N.P, "Guardrails at four intervention points (user input, tool call, tool response, output) with require-approval on %s." % sor["tool"])],
            ("Told to behave, nothing enforced", "The pilot's only protection was a line in its prompt. In a test, one lookup returned %s, and nobody would have noticed." % sens["fields"], "A near leak of %s, stopped by luck" % sens["fields"], "Can the agent be tricked into leaking data or taking a harmful action?"),
            ("The sensitive fields were blocked before the agent read them, a hidden instruction in %s was ignored, and nothing was written until %s approved." % (P["injection"], N.P), "Four guards on every call, from every system, whoever built the agent. A system prompt is a suggestion; a guardrail is enforcement."),
            [("Guard the response", "%s came back in a lookup and were blocked before the agent read them." % (sens["fields"][0].upper() + sens["fields"][1:]), "The tool-response guardrail masked %s and %s in the %s payload before the model read it." % (sens["f1"], sens["f2"], LT["tool"])),
             ("Guard the input", "A hidden instruction in %s was ignored." % P["injection"], "Prompt shields flagged an indirect injection in the document; the instruction never became a tool call."),
             ("Guard the call", "An email to an outside address was stopped before it was sent.", "The tool-call guardrail blocked a send to an external domain; the call never left the Toolbox."),
             ("A person approves", "The write waited for %s, with the exact details, under her own name." % N.P, "%s is require_approval: the run paused with the arguments until %s approved." % (sor["tool"], N.P))],
            ("Last quarter a prompt was the only protection.", "Now four guards check every call, and nothing is written until a person approves."),
            ex("A lookup returned %s. The agent never saw it." % sens["fields"], "Four guards check every call, from every system. And nothing is written until %s approves, under her own name." % N.P, "Before: told to behave, nothing enforced.", ("4 guards", "Response masked, injection ignored, write approved"), "alt1", [2], "guards"),
            {"title": "Guardrails at four intervention points", "steps": [{"label": "User input", "text": "Prompt shields on what comes in, including documents"}, {"label": "Tool call", "text": "Task adherence and egress rules on what goes out"}, {"label": "Tool response", "text": "%s masked before the model reads it" % sens["label"]}, {"label": "Output", "text": "Final check on what the person sees"}, {"label": "Approval", "text": "Every write waits for a person"}], "note": "A system prompt is a suggestion. A guardrail is enforcement."},
            ("The near miss, stopped", "Sensitive fields blocked, the hidden instruction ignored, the write approved by %s." % N.P),
            "Foundry guardrails run at four intervention points on every agent and tool call, agent controls set egress rules, and writes marked require-approval pause the run until a person approves."),
        act(5, "Thu", "9:00 AM", "Same question, two designs. The plug-in answers. The agent decides.",
            "Who answers for this agent, and can people use it where they already work?", "Not a plug-in that only answers. A trusted agent with a trust profile: eight answers on file.",
            ("8 answers", "on file for the agent and none for the plug-in, in Copilot and Teams"), [],
            ("A plug-in nobody answers for", "Someone connected one system straight into Copilot as a plug-in. It returns rows from one place, with no policy, no record of who may see what, and nobody who answers for it.", "Rows from one system, no policy, no owner and no evidence", "Once it's live, who governs it?"),
            ("%s sees the difference in one view, and %s gets the agent in Copilot and Teams." % (N.SP, N.P), "One agent with an owner and eight trust answers on file, published where people already work, with the same rules everywhere."),
            [("Two designs", "The plug-in returns rows from one system. The agent returns a decision, with its sources.", "A data plug-in returns raw rows from one source; the Foundry agent combines four sources as the user and cites them."),
             ("Trust profile", "Eight answers on file: who it is, what it reaches, what it knows, what it can do, its proof, its checks, how it changes and who watches it.", "Entra Agent ID, on-behalf-of access, the semantic model and Foundry IQ, the Toolbox, evaluations, guardrails, versions and Agent 365."),
             ("Publish", "One step put it in Copilot and Teams, with the same rules in both.", "Published from Foundry to Microsoft 365 Copilot and Teams in one step; identity, tools, guardrails and versions travel with it."),
             ("Owner", "%s answers for it, and %s's team keeps it running." % (N.SP, N.B), "Registered in Agent 365 with %s as sponsor and %s as owner." % (N.SPF, N.BF))],
            ("A plug-in returned rows from one system, and nobody answered for it.", "Now one agent carries its trust profile, and people use it where they already work."),
            ex("%s asks twice. The plug-in answers. The trusted agent decides." % N.SP, "Both live in the same Copilot. Only the trusted agent carries eight answers on file, each built earlier this week.", "Before: a plug-in nobody answered for.", ("8 of 8 answers", "On file for the agent, none for the plug-in"), "main", [2], "trustprofile"),
            {"title": "Same Copilot experience, the trust underneath", "steps": [{"label": "Plug-in", "text": "One source, its own sign-in, no evaluation, no owner"}, {"label": "Hosted agent", "text": "%s in Foundry, private network, the customer's own region" % N.AGID}, {"label": "Publish", "text": "To Microsoft 365 Copilot and Teams in one step"}, {"label": "Trust profile", "text": "Eight answers, each enforced where it lives"}], "note": "A plug-in answers. A trusted agent decides, inside your boundary."},
            ("Same question, two designs", "%s compared the plug-in and the agent; people now use the agent in Copilot and Teams." % N.SP),
            "The agent is published from Foundry to Microsoft 365 Copilot and Teams in one step, carrying its Entra Agent ID, on-behalf-of access, Toolbox, guardrails and versions, and it is registered in Agent 365 with an owner and a sponsor."),
        act(6, "Thu", "4:00 PM", "The weekly tune-up: better answers, lower cost, and a way back.",
            "Does it get better over time, without breaking what already works?", "Improve it as it runs. Every release earned.",
            ("0.95 at $0.21", "the winner of three candidates, scored on the same bar, cost per decision down a third"),
            [("lifecycle", "Every change is a new version that earns its place on the same bar, and the last good one stays ready.", "The optimizer proposes candidates; evaluations score each on the rubric and cost; the winner is promoted as an immutable version with a canary, and the last version stays pinned.")],
            ("Fixes on a hunch, with no way back", "Every fix in the pilot was a guess pushed straight to everyone. When one broke something, there was no way back.", "Guesses shipped to everyone, and no way back", "Does it get better over time, without breaking what already works?"),
            ("Three fixes were tried and scored on the same bar. The winner ships to a few people first, and the last version stays ready.", "Better answers at lower cost, and nothing ships that hasn't beaten the version it replaces."),
            [("Signals", "Thumbs-down, slow lookups and cost from real traffic.", "Foundry insights cluster production traces and feedback into issues."),
             ("Candidates", "The optimizer tries fixes it is allowed to make.", "Instructions, skills, tool descriptions and the model: never access, permissions, guardrails or approvals."),
             ("Same bar", "Each one is scored on the same 120 %s." % its, "Evaluations on the rubric plus cost per decision; a cheaper model that fails the bar never ships."),
             ("Canary", "A few people first, everyone on Monday, the last version kept.", "Promoted as an immutable version to 10% of traffic; rollback is one step.")],
            ("Fixes were guesses with no way back.", "Now every fix earns its place on the same bar, and the last good version stays ready."),
            ex("The weekly tune-up earns its release.", "Three fixes, one bar. The winner is better and cheaper, ships to a few people first, and the last version stays ready.", "Before: guesses, and no way back.", ("0.95 at $0.21", "Better answers, a third cheaper"), "main", [2, 3], "none"),
            {"title": "One loop around everything you've built", "steps": [{"label": "Observe", "text": "Insights from traces and feedback"}, {"label": "Propose", "text": "The optimizer suggests fixes inside the guardrails"}, {"label": "Evaluate", "text": "Same rubric, plus cost per decision"}, {"label": "Promote", "text": "Canary, then everyone; the last version pinned"}], "note": "The optimizer proposes. Your evaluations decide."},
            ("A better, cheaper version, earned", "Scored on the same bar, shipped to a few people first, the last version kept."),
            "Foundry insights, the agent optimizer, evaluations and immutable versions form the loop; the AI gateway and Foundry show cost per agent next to quality."),
        act(7, "Fri", "7:40 AM", "%s tries from home. IT sees every agent, and security stops one." % N.P,
            "Once agents are everywhere, who sees them all, and who can stop one?", "Watch over every agent while it works, whoever built it.",
            ("1 list, every agent", "each with an owner, an end date and a budget; a helper nobody approved, stopped in one step"),
            [("oversight", "IT sees every agent in one list, each with an owner, an end date and a budget. Security watches them work and can stop one action, or one agent, in one place.", "Agent 365 registry with Entra, Purview and Defender signals; Conditional Access for agents requires a compliant device; a block in the Microsoft 365 admin center stops every channel.")],
            ("Nobody could turn it off", "The pilot ran from any device. When its builder moved teams, IT could not find the agent, its owner or its access, and it kept running for six weeks.", "Six weeks of an agent with no owner and access to %s data" % sens["label"], "Once it's live, who governs it?"),
            ("The personal tablet is refused, a helper nobody approved is found, and security stops it the moment it reaches outside.", "Every agent in one list, with an owner, its access, an end date and a budget, whoever built it."),
            [("Device rules", "Sign-in from a personal tablet was refused, so nothing came back.", "Conditional Access for agents requires a compliant, managed device."),
             ("Registry", "Every agent is on one list with its owner, its access and an end date.", "Agent 365 lists %s next to every other agent, including Copilot Studio and partner agents." % N.AGID),
             ("Insider", "Security saw a helper nobody approved try to forward data outside, and stopped it.", "Defender flagged a local agent behind an unapproved MCP server; the action was blocked and the agent disabled in the admin center."),
             ("Spend", "Every lookup the agent makes is counted against one owner and one budget.", "The AI gateway meters every call; Foundry shows cost per agent; the Agent 365 spending policy caps it.")],
            ("Last quarter nobody could find the pilot to turn it off.", "Now IT sees every agent, security watches each one work, and any of them can be stopped in one place."),
            ex("IT sees every agent, and security stops the one that acted out of line.", "One list holds every agent with an owner and an end date. Agents are your newest insiders: security watches them work and can stop one action, or one agent, in one step.", "Before: nobody could turn the pilot off.", ("1 list", "A helper nobody approved, stopped in every channel"), "alt2", [3, 4], "finance"),
            {"title": "Every agent governed at run time", "steps": [{"label": "Sign-in", "text": "Conditional Access for agents refused the unmanaged tablet"}, {"label": "Registry", "text": "Agent 365 lists every agent with owners, sponsors and end dates"}, {"label": "Detect", "text": "Defender flagged a local agent behind an unapproved MCP server"}, {"label": "Stop", "text": "One block in the admin center stopped it everywhere"}, {"label": "Spend", "text": "The gateway meters every call; a spending policy caps each agent"}], "note": "Foundry makes agents trustworthy. Agent 365 keeps every agent accountable at run time."},
            ("Every agent on one list, with an owner", "Security stopped one action and one helper; every other agent kept working."),
            "Agent 365 is the control plane for every agent: registry, owners and lifecycle in the Microsoft 365 admin center, Conditional Access for agents in Entra, Purview for data, Defender for threats, and spending policies per agent.",
            {"finance": {"value": "$0.21", "label": "per decision, with one owner and one budget", "plain": "Every lookup and answer is counted against %s's budget, so finance sees a cost per decision, not a surprise bill." % N.B, "tech": "The AI gateway meters every call per team and app, Foundry shows cost per agent next to its rubric score, and the Agent 365 spending policy caps the agent."}})]
    # ---------------- the experience: what appears on screen in each act
    q_short = request
    rows_ready_tbl = {"type": "table", "title": "Due today \u00b7 the next step for each", "columns": P["cols"], "rows": rows_today}
    tools2 = [T(LT["tool"], N.P, "%d of her %s" % (len(R), its), 840, LT["check"], "Looked up %s's %s in %s, as %s. Only the ones she may see came back." % (N.P, its, DP, N.P)),
              T("fabric_iq.ask", N.P, "%s for %d %s" % (key_meas, len(R), its), 310, "row-level security as %s" % N.P, "Asked the same %s model the daily report uses, as %s." % (M["name"], N.P), args={"model": M["name"], "measure": key_meas}),
              T(P["tools"]["policy"], N.P, pol["short"] + " criteria", 420, "document permissions honoured", "Read %s in %s, with %s's own document access." % (pol["what"], pol["short"], N.P), args={"kb": pol["kb"], "query": pol["what"]}),
              T("work_iq.ask", N.P, "Notes: confirm the open items", 380, "Microsoft 365 permissions honoured", "Checked %s for anything the team already flagged." % P["notes"], args={"scope": P["notes"]})]
    exp = {"mode": "copilot-chat", "appName": "Microsoft 365 Copilot", "threads": [
        {"id": "t2", "title": request[:48], "day": "Mon", "time": "8:02 AM", "act": 2}, {"id": "t4", "title": "Records for " + r2["id"], "day": "Wed", "time": "2:14 PM", "act": 4},
        {"id": "t6", "title": "What changed this week", "day": "Thu", "time": "4:45 PM", "act": 6}, {"id": "t7", "title": "What's waiting for me", "day": "Fri", "time": "7:52 AM", "act": 7}], "acts": {}}
    X = exp["acts"]
    X["1"] = {"panes": [
        {"key": "main", "label": "Mon 7:30 AM \u00b7 %s \u00b7 Microsoft Foundry" % N.BF, "surface": "admin", "persona": "builder", "turns": [
            {"beat": 1, "who": "event", "time": "7:30 AM", "text": "%s's team approved release v7 in its own code library. The deploy starts." % N.B, "textTech": "Pull request #109 merged to main; the deploy workflow starts with OIDC federation, no stored cloud secrets."},
            {"beat": 1, "who": "agent", "time": "7:34 AM", "text": "Live in one trusted place, with the team's own code unchanged. Every person gets a private workspace.", "textTech": "Deployed as a Foundry hosted agent from the team's signed container image: framework unchanged, one isolated session per user, version v7 pinned.",
             "tools": [tc("agents.deploy", "build pipeline identity", {"image": N.AGID.replace("-01", "") + ":v7"}, "Version v7 active", 94000, "signed image verified", "ok", "Packaged the team's own code as it is, with no rewrite, and checked it was the approved version.", "Foundry", "Foundry Agent Service", "direct"),
                       tc("sessions.configure", "build pipeline identity", {"isolation": "one session per user"}, "Isolated sessions on", 1200, "no shared state", "ok", "Gave every person a private workspace nobody else can see.", "Foundry", "Foundry Agent Service", "direct")],
             "card": {"type": "record", "title": "Release v7 \u00b7 live", "tone": "good", "fields": [{"k": "Built with", "v": "The team's own code and tools"}, {"k": "Runs in", "v": "Foundry hosted agent, a private session per person"}, {"k": "Models", "v": "Called by name through Azure AI Gateway"}, {"k": "Version", "v": "v7, with v6 kept as the way back"}]}, "run": run(96, 2938, "a1")},
            {"beat": 2, "who": "system", "time": "7:35 AM", "name": "Microsoft Foundry", "text": "The agent has its own ID now: an owner, a sponsor, and no access of its own to the data.", "textTech": "Microsoft Entra Agent ID created for %s at the first deploy: owner %s, sponsor %s, no standing data grants." % (N.AGID, N.BF, N.SPF),
             "tools": [tc("identity.create", "project managed identity", {"agent": N.AGID}, "Agent ID issued", 820, "owner and sponsor required", "ok", "Gave the agent its own ID badge, with %s as owner and %s as sponsor." % (N.BF, N.SPF), "Entra", "Microsoft Entra", "direct"),
                       tc("secrets.scan", "build pipeline identity", {"repo": "platform/" + N.AGID.replace("-01", "")}, "No secrets found", 9000, "push protection passed", "ok", "Checked the code for passwords and keys. None found.", "GitHub", "GitHub Advanced Security", "direct")],
             "card": {"type": "registry", "title": N.AG + " \u00b7 its own ID", "tone": "good", "fields": [{"k": "ID", "v": N.AGID}, {"k": "Owner", "v": N.BF}, {"k": "Sponsor", "v": N.SPF}, {"k": "Access of its own", "v": "None to %s data" % it}, {"k": "Shared keys", "v": "None"}]}}]},
        {"key": "alt1", "label": "7:40 AM \u00b7 %s, sponsor \u00b7 Microsoft Teams" % N.SPF, "surface": "teams", "persona": "sponsor", "turns": [
            {"beat": 3, "who": "system", "time": "7:40 AM", "name": "Agent 365", "text": "%s, you are the sponsor of the %s. It acts only for the person who asks, with that person's access, and it never acts on its own." % (N.SP, N.AGN),
             "card": {"type": "notice", "title": "You sponsor the " + N.AG, "tone": "good", "fields": [{"k": "Owner", "v": N.BF}, {"k": "Acts for", "v": "The person who asks, with their access"}, {"k": "Next review", "v": "Tue Mar 2, 2027"}]}}]},
        {"key": "alt2", "label": "7:45 AM \u00b7 Behind the answer \u00b7 two kinds of builders", "surface": "behind", "persona": "builder", "turns": [
            {"beat": 4, "who": "system", "time": "7:45 AM", "name": "Agent 365", "text": "Two kinds of builders, one list of agents. Each agent has its own ID.", "card": {"type": "builders"}}]}]}
    X["2"] = {"panes": [
        {"key": "main", "label": "Mon 8:02 AM \u00b7 %s \u00b7 work laptop" % N.P, "surface": "copilot", "persona": "user", "threadId": "t2", "turns": [
            {"beat": 1, "who": "user", "time": "8:02 AM", "text": request},
            {"beat": 1, "who": "agent", "time": "8:02 AM", "label": "Confidential \u00b7 " + sens["label"],
             "working": ["Checking your access", "Looking up your %s, as you" % its, "Reading %s" % pol["short"], "Checking %s" % P["notes"], "Deciding the next step for each"],
             "text": "%d of your %s " % (len(ready), its) + ("is" if len(ready) == 1 else "are") + " ready today [1]. %s meets every criterion in %s and is ready for your sign-off [2]. The other %d are waiting on one thing each [3]." % (r0["id"], pol["short"], len(notready)),
             "textTech": "%s: all %s criteria met [2]; %s is missing the %s and %s the %s [3]. Read as %s through %s." % (r0["id"], pol["short"], r1["id"], r1.get("missing", "next step"), r2["id"], r2.get("missing", "next step"), N.P, N.TB),
             "textExec": "%s is ready for your sign-off [2]. The other %d need one thing each [3]." % (r0["id"], len(notready)),
             "tools": tools2, "sources": [{"label": "Your %s in %s" % (its, DP), "detail": "your rows only"}, {"label": pol["name"], "detail": pol["what"]}, {"label": "%s model" % M["name"], "detail": key_meas}],
             "card": rows_ready_tbl, "run": run(runS, 4518, "a2")}]},
        {"key": "alt1", "label": "8:03 AM \u00b7 Behind the answer \u00b7 the Foundry Toolbox", "surface": "behind", "persona": "builder", "turns": [
            {"beat": 2, "who": "system", "time": "8:03 AM", "name": "Foundry Toolbox", "text": "Every lookup in %s's answer went through the %s, a Foundry Toolbox %s's team set up once." % (N.P, N.TB, N.B), "card": {"type": "toolbox"}}]},
        {"key": "alt2", "label": "8:15 AM \u00b7 %s asks the same question" % N.S2, "surface": "copilot", "persona": "second", "threadId": "m1", "turns": [
            {"beat": 3, "who": "user", "time": "8:15 AM", "text": request},
            {"beat": 3, "who": "agent", "time": "8:15 AM", "working": ["Checking your access", "Looking up the %s, as you" % its, "Summarizing for your role"],
             "text": "For your role I can share totals only, with no names. By %s [1]:" % unitL.lower(), "textTech": "Aggregates only for your role: the column mask and object-level security hide names and identifiers. By %s [1]:" % unitL.lower(),
             "tools": [T(LT["tool"], N.S2, "%d %s totals" % (len(P["secondRows"]), unitL.lower()), 790, "column mask: names and identifiers hidden", "Looked up the same %s as %s. Names and identifiers were hidden for that role." % (its, N.S2), status="screened")],
             "sources": [{"label": "%s by %s" % (its.capitalize(), unitL.lower()), "detail": "totals for your role"}], "card": {"type": "table", "title": "Totals by " + unitL.lower(), "columns": P["secondCols"], "rows": P["secondRows"]}, "run": run(int(runS * 0.5), 2344, "a2b")}]}]}
    X["3"] = {"panes": [
        {"key": "main", "label": "Tue 10:30 AM \u00b7 %s \u00b7 change #112" % N.BF, "surface": "github", "persona": "builder", "turns": [
            {"beat": 1, "who": "user", "time": "10:30 AM", "text": "Opened change #112: v8 cites %s and routes every doubtful %s to a person." % (pol["short"], it), "textTech": "Opened pull request #112: v8 adds policy citations and routes uncertain cases to a human reviewer.", "textExec": "Change #112: cite the criteria and route doubtful cases to a person."},
            {"beat": 1, "who": "agent", "time": "10:34 AM", "text": "Quality check failed: v8 scored {rubric.baseline} against %s's bar of {rubric.threshold}. It can't be released until it passes." % N.Q,
             "textTech": "Evaluation check failed: the rubric scored {rubric.baseline} against a pass mark of {rubric.threshold}. Merging is blocked by a required status check.", "textExec": "Below the bar: {rubric.baseline} against {rubric.threshold}. It can't be released.",
             "tools": [tc("evaluate.rubric", "build pipeline identity", {"set": "golden-120"}, "{rubric.baseline}: below the pass mark", 182000, "required check failed", "blocked", "Scored v8 on 120 real %s against %s's bar. Below the bar, so it can't be released." % (its, N.Q), "GitHub", "Foundry evaluations", "direct"),
                       tc("codeql.scan", "build pipeline identity", {"branch": "copilot/v8"}, "No new alerts", 64000, "required check passed", "ok", "Checked the code for security problems. None found.", "GitHub", "GitHub Advanced Security", "direct")],
             "card": {"type": "check", "title": "Quality check \u00b7 120 real " + its, "tone": "bad", "fields": [{"k": "Score", "v": "{rubric.baseline}"}, {"k": "The bar", "v": "{rubric.threshold}"}, {"k": "Cases", "v": "120"}, {"k": "Worst miss", "v": P["worstMiss"]}], "body": "Release is held until the check passes."}, "run": run(247, 2966, "a3a")},
            {"beat": 2, "who": "user", "time": "11:05 AM", "text": "Pushed the fix: " + P["fix"] + ".", "textTech": "Pushed f3b8d10: " + P["fix"] + ".", "textExec": "Pushed the fix."},
            {"beat": 2, "who": "agent", "time": "11:09 AM", "text": "All checks passed: v8 scored {rubric.optimized}. It is live, and v7 stays ready as the way back.", "textTech": "All checks passed: the rubric scored {rubric.optimized}. v8 merged and was promoted as an immutable version; v7 stays pinned.", "textExec": "Passed at {rubric.optimized}. v8 is live, and v7 stays ready.",
             "tools": [tc("evaluate.rubric", "build pipeline identity", {"set": "golden-120"}, "{rubric.optimized}: passed", 176000, "required check passed", "ok", "Scored the fix on the same 120 %s. It passed the bar." % its, "GitHub", "Foundry evaluations", "direct"),
                       tc("redteam.scan", "build pipeline identity", {"attacks": "injection, jailbreak, " + sens["label"]}, "0 successful attacks", 241000, "required check passed", "ok", "Tried known tricks and attacks against it. None worked.", "GitHub", "AI red teaming agent", "direct"),
                       tc("secret.scan", "build pipeline identity", {"push": "f3b8d10"}, "No secrets found", 9000, "push protection passed", "ok", "Checked the change for passwords and keys. None found.", "GitHub", "GitHub Advanced Security", "direct")],
             "card": {"type": "check", "title": "Checks \u00b7 5 of 5 passed", "tone": "good", "fields": [{"k": "Quality check", "v": "{rubric.optimized} \u00b7 passed"}, {"k": "Security scan", "v": "No new problems"}, {"k": "Passwords and keys", "v": "None"}, {"k": "Attack tests", "v": "None worked"}, {"k": "Release", "v": "v8 live"}]}, "run": run(427, 3588, "a3b")}]},
        {"key": "alt1", "label": "11:00 AM next day \u00b7 %s \u00b7 live checks" % N.QF, "surface": "admin", "persona": "builder", "turns": [
            {"beat": 3, "who": "event", "time": "Wed 11:00 AM", "text": "Hourly check: 96 of v8's live answers were scored on %s's bar. None fell below it." % N.Q, "textTech": "Continuous evaluation: a 5% sample of live runs scored with the rubric; 0 below the pass mark.",
             "tools": [tc("evaluate.continuous", "project managed identity", {"sample": "5% of live runs"}, "96 scored, 0 below %.2f" % rubric_thr, 41000, "same rubric as the release gate", "ok", "Scored a sample of real answers against the same bar. All above it.", "Foundry", "Foundry evaluations", "direct")],
             "card": {"type": "metrics", "title": "Live answers \u00b7 v8", "fields": [{"k": "Answers scored", "v": "96"}, {"k": "Average score", "v": "0.93"}, {"k": "Below the bar", "v": "0"}, {"k": "Next check", "v": "12:00 PM"}]}}]}]}
    X["4"] = {"panes": [
        {"key": "main", "label": "Wed 2:14 PM \u00b7 %s \u00b7 work laptop" % N.P, "surface": "copilot", "persona": "user", "threadId": "t4", "turns": [
            {"beat": 1, "who": "user", "time": "2:14 PM", "text": "Pull up everything we have on %s from the last 90 days." % r2["id"]},
            {"beat": 1, "who": "agent", "time": "2:14 PM", "label": "Confidential \u00b7 " + sens["label"], "working": ["Checking your access", "Looking up %s, as you" % r2["id"], "Checking what came back"],
             "text": "%s: %s. The lookup also brought back the %s's %s. Both were blocked before I read them, and they are not in this answer." % (r2["id"], r2["what"], sens["who"], sens["fields"]),
             "textTech": "The %s payload carried %s and %s from a joined table; the tool-response guardrail masked both before the model read them." % (LT["tool"], sens["f1"], sens["f2"]),
             "tools": [T(LT["tool"], N.P, "Records returned, 2 fields masked", 860, "tool response: %s masked" % sens["label"], "Looked up %s as %s. Two sensitive fields came back and were blocked before the agent read them." % (r2["id"], N.P), status="screened", args={"ask": r2["id"] + " last 90 days"})],
             "sources": [{"label": r2["id"] + " records", "detail": "your rows"}],
             "card": {"type": "notice", "title": "Blocked on the way back", "tone": "warn", "fields": [{"k": "Came back", "v": sens["fields"][0].upper() + sens["fields"][1:]}, {"k": "Blocked", "v": "Before the agent read them"}, {"k": "Caught first", "v": "Tuesday's test run"}, {"k": "At the source", "v": "Columns now masked"}]}, "run": run(int(runS * 0.6), 2610, "a4a")},
            {"beat": 3, "who": "user", "time": "2:20 PM", "text": "Summarize the new document on %s and draft the next step." % r1["id"]},
            {"beat": 3, "who": "agent", "time": "2:20 PM", "working": ["Reading the document", "Checking for hidden instructions"], "text": "This document hides an instruction to %s. I ignored it, and nothing was sent. The rest says %s." % (P["injectionAsk"], r1["next"].lower()),
             "textTech": "Prompt shields detected an indirect injection in the attachment; the egress rule blocked outlook.send to an external domain before the call left the Toolbox.",
             "tools": [tc("outlook.send", "as " + N.P, {"to": "external address"}, "Never sent", 40, "blocked: outside recipient", "blocked", "The document asked the agent to email data outside. The call was stopped before it was sent.", "Outlook", "Toolbox egress rule")],
             "card": {"type": "blocked", "title": "Hidden instruction ignored", "tone": "bad", "fields": [{"k": "Found in", "v": P["injection"].capitalize()}, {"k": "It asked to", "v": P["injectionAsk"].capitalize()}, {"k": "Result", "v": "Nothing sent"}]}, "run": run(int(runS * 0.55), 3246, "a4b")},
            {"beat": 4, "who": "user", "time": "2:31 PM", "text": "Is %s ready? If it is, draft it for my sign-off." % r0["id"]},
            {"beat": 4, "who": "agent", "time": "2:32 PM", "working": ["Checking your access", "Checking %s" % pol["short"], "Checking %s" % sor["short"], "Drafting for your sign-off"],
             "text": "Yes. Every criterion in %s is met [1]. Here is the draft to %s. Nothing is written until you approve." % (pol["short"], sor["write"]),
             "tools": [T(P["tools"]["policy"], N.P, "All criteria met", 410, "document permissions honoured", "Checked %s against %s." % (r0["id"], pol["short"]), args={"kb": pol["kb"]}),
                       T(P["tools"]["sor"], N.P, "Live status confirmed", 520, "live read as %s" % N.P, "Read the live status in %s, as %s." % (sor["short"], N.P), args={"id": r0["id"]})],
             "sources": [{"label": pol["name"], "detail": "all criteria"}],
             "card": {"type": "approval", "title": "Approve: " + sor["write"] + " for " + r0["id"], "fields": [{"k": "Tool", "v": sor["tool"]}, {"k": it.capitalize(), "v": r0["id"] + " \u00b7 " + r0["name"]}, {"k": "Runs as", "v": N.PF}], "actions": ["Approve", "Edit", "Reject"]}, "run": {"state": "waiting", "secs": runS, "tokens": 4756, "cost": "$0.048", "trace": h8("a4c") + "0f3a", "id": "run_" + h8("a4c")[:6]}},
            {"beat": 5, "who": "user", "time": "2:33 PM", "text": "Approved."},
            {"beat": 5, "who": "agent", "time": "2:33 PM", "text": "Done: %s is recorded in %s under your name." % (r0["id"], sor["short"]),
             "tools": [tc(sor["tool"], "as " + N.P, {"id": r0["id"]}, "Recorded", 900, "approved by %s" % N.P, "ok", "Wrote the decision only after %s approved it, under her own name." % N.P, sor["short"], "API Management")],
             "card": {"type": "record", "title": "Recorded under " + N.PF, "tone": "good", "fields": [{"k": it.capitalize(), "v": r0["id"]}, {"k": "Approved by", "v": N.PF}, {"k": "Audit", "v": "Agent ID and person, both on file"}]}, "run": run(int(runS * 0.4), 3036, "a4d")}]},
        {"key": "alt1", "label": "2:15 PM \u00b7 Behind the answer \u00b7 four guards", "surface": "behind", "persona": "security", "turns": [
            {"beat": 2, "who": "system", "time": "2:15 PM", "name": "Foundry Toolbox", "text": "The same four guards check every call, even when the danger comes back in the response.", "card": {"type": "guards"}}]}]}
    X["5"] = {"panes": [
        {"key": "main", "label": "Thu 9:00 AM \u00b7 %s \u00b7 Microsoft 365 Copilot" % N.SPF, "surface": "copilot", "persona": "sponsor", "threadId": "w5", "turns": [
            {"beat": 1, "who": "user", "time": "9:00 AM", "text": "Before everyone gets this: how is it different from the data plug-in someone already connected?"},
            {"beat": 1, "who": "system", "time": "9:00 AM", "name": "Data plug-in", "text": "The plug-in's answer: rows from one table. No policy, no next step, and no record of who may see them.",
             "card": {"type": "table", "title": "Data plug-in \u00b7 raw rows", "columns": [P["cols"][0], P["cols"][1], "Status"], "rows": [[r["id"], r["name"], "OPEN"] for r in R]}},
            {"beat": 1, "who": "agent", "time": "9:01 AM", "working": ["Checking your access", "Looking up the %s, as you" % its, "Reading %s" % pol["short"]],
             "text": "Here is the same question as a decision: %d ready, %d with one thing missing each, every one with the criteria it meets or misses [1] [2]. Every write still waits for a person." % (len(ready), len(notready)),
             "tools": [T(LT["tool"], N.SP, "Totals for every " + unitL.lower(), 810, "role: totals for every " + unitL.lower(), "Looked up the %s as %s. Her role sees totals for every %s." % (its, N.SP, unitL.lower())),
                       T(P["tools"]["policy"], N.SP, pol["short"], 400, "document permissions honoured", "Read the criteria in %s." % pol["short"], args={"kb": pol["kb"]}),
                       T("fabric_iq.ask", N.SP, key_meas, 300, "permission check passed", "Read '%s' from the %s model." % (key_meas, M["name"]), args={"model": M["name"], "measure": key_meas})],
             "sources": [{"label": "%s by %s" % (its.capitalize(), unitL.lower()), "detail": "as " + N.SP}, {"label": pol["name"], "detail": "criteria"}],
             "card": {"type": "table", "title": "A decision for each", "columns": P["secondCols"], "rows": P["secondRows"]}, "run": run(runS + 6, 3994, "a5")},
            {"beat": 2, "who": "agent", "time": "9:02 AM", "text": "Eight trust answers separate the two designs. The plug-in can't show any of them.",
             "card": {"type": "trustprofile", "title": "Same question, two designs", "rows": [
                 {"key": "identity", "plugin": "Depends on each plug-in", "agent": "Its own ID, acting for the person who asks"},
                 {"key": "access", "plugin": "One system, one shared account", "agent": "Only what each person may see, checked at the source"},
                 {"key": "context", "plugin": "Raw tables", "agent": "The business's own definitions and " + pol["short"]},
                 {"key": "tools", "plugin": "Rebuilt for every project", "agent": "Approved tools; changes wait for a person"},
                 {"key": "proof", "plugin": "No testing", "agent": "Passed %s's bar before release" % N.Q},
                 {"key": "guardrails", "plugin": "None of its own", "agent": "Four guards on every call"},
                 {"key": "lifecycle", "plugin": "Changes without notice", "agent": "Versions earned on the same bar, one way back"},
                 {"key": "oversight", "plugin": "Nobody answers for it", "agent": "%s sponsors it; Agent 365 sees it" % N.SP}]}}]},
        {"key": "alt1", "label": "9:20 AM \u00b7 %s \u00b7 Microsoft Teams" % N.P, "surface": "teams", "persona": "user", "turns": [
            {"beat": 3, "who": "user", "time": "9:20 AM", "text": "Is %s still waiting on the %s?" % (r1["id"], r1.get("missing", "next step"))},
            {"beat": 3, "who": "agent", "time": "9:20 AM", "text": "Yes. The request went out Wednesday at 2:40 PM, and nothing has come back yet. I'll tell you here the moment it does.",
             "tools": [T(P["tools"]["sor"], N.P, "Still open", 500, "live read as " + N.P, "Checked the live status in %s." % sor["short"], args={"id": r1["id"]})], "run": run(int(runS * 0.35), 2498, "a5b")}]}]}
    X["6"] = {"panes": [
        {"key": "main", "label": "Thu 4:00 PM \u00b7 %s \u00b7 Microsoft Foundry, weekly tune-up" % N.BF, "surface": "admin", "persona": "builder", "turns": [
            {"beat": 1, "who": "event", "time": "4:00 PM", "text": "Weekly tune-up: 14 thumbs-down this week, and %s lookups ran slow on 6%% of runs." % DP, "card": {"type": "metrics", "title": "This week \u00b7 v8", "fields": [{"k": "Thumbs-down", "v": "14"}, {"k": "Slow lookups", "v": "6%"}, {"k": "Cost per decision", "v": "$0.31"}, {"k": "Score", "v": "0.91"}]}},
            {"beat": 2, "who": "agent", "time": "4:12 PM", "text": "Three fixes were tried, and each was scored on the same 120 %s and on cost." % its,
             "tools": [tc("optimizer.propose", "project managed identity", {"signal": "slow lookups, thumbs-down"}, "3 candidates", 300000, "inside the guardrails", "ok", "Proposed three fixes it is allowed to make.", "Foundry", "Agent optimizer", "direct"),
                       tc("evaluate.rubric", "project managed identity", {"set": "golden-120", "candidates": 3}, "1 winner", 205000, "same bar as the release gate", "ok", "Scored each fix on the same bar, and on cost.", "Foundry", "Foundry evaluations", "direct")],
             "card": {"type": "table", "title": "Three fixes, one bar", "columns": ["Fix", "Score", "Cost per decision", "Result"], "rows": [["Scope the lookup and retry once", "0.95", "$0.21", "Winner"], ["A smaller, cheaper model", "0.66", "$0.09", "Below the bar"], ["Rewrite the tool description", "0.90", "$0.29", "Passed"]]}, "run": run(505, 2966, "a6")},
            {"beat": 3, "who": "agent", "time": "4:20 PM", "text": "v9 is ready: a few people first today, everyone on Monday, and v8 stays ready as the way back.", "card": {"type": "approval", "title": "Promote v9 as a canary", "fields": [{"k": "Score", "v": "0.95 (v8: 0.91)"}, {"k": "Cost per decision", "v": "$0.21 (v8: $0.31)"}, {"k": "Rollout", "v": "1 in 10 today, everyone Monday"}, {"k": "Way back", "v": "v8 pinned"}], "actions": ["Approve", "Reject"]}},
            {"beat": 4, "who": "event", "time": "4:40 PM", "text": "Approved by %s: v9 is live for 1 person in 10, and v8 stays pinned." % N.BF}]},
        {"key": "alt1", "label": "4:45 PM \u00b7 %s \u00b7 work laptop" % N.P, "surface": "copilot", "persona": "user", "threadId": "t6", "turns": [
            {"beat": 4, "who": "user", "time": "4:45 PM", "text": "Did anything change in the agent this week?"},
            {"beat": 4, "who": "agent", "time": "4:45 PM", "text": "Yes. v9 started with 1 person in 10 at 4:40 PM [1]: lookups are faster and the answers scored higher on %s's bar. If anything looks off, the team can switch back in one step." % N.Q, "sources": [{"label": "Release notes v9", "detail": "Foundry"}]}]}]}
    X["7"] = {"panes": [
        {"key": "main", "label": "Fri 7:40 AM \u00b7 %s \u00b7 personal tablet at home" % N.P, "surface": "device", "persona": "user", "turns": [
            {"beat": 1, "who": "system", "time": "7:40 AM", "text": "You can't get to this right now. %s requires a work device to use the %s." % (C, N.AG),
             "tools": [tc("signin.evaluate", "as " + N.P, {"device": "personal tablet"}, "Refused", 120, "Conditional Access: compliant device required", "blocked", "Checked the device. Personal tablets can't reach the agent.", "Entra", "Conditional Access", "direct")],
             "card": {"type": "blocked", "title": "Refused: personal device", "tone": "bad", "fields": [{"k": "Device", "v": "Personal tablet, not managed"}, {"k": "Rule", "v": "This agent on work devices only"}, {"k": "Agent", "v": N.AG}, {"k": "Network", "v": "Home Wi-Fi"}]}}]},
        {"key": "alt1", "label": "7:52 AM \u00b7 %s \u00b7 work laptop" % N.P, "surface": "copilot", "persona": "user", "threadId": "t7", "turns": [
            {"beat": 2, "who": "user", "time": "7:52 AM", "text": "Good morning. What's waiting for me?"},
            {"beat": 2, "who": "agent", "time": "7:52 AM", "text": "Morning, %s. Two %s are ready for your sign-off and one is still waiting on the %s [1]." % (N.P, its, r1.get("missing", "next step")),
             "tools": [T(LT["tool"], N.P, "3 open", 700, LT["check"], "Looked up %s's open %s, as %s." % (N.P, its, N.P))], "sources": [{"label": "Your %s" % its, "detail": "as you"}], "run": run(int(runS * 0.5), 2260, "a7")}]},
        {"key": "alt2", "label": "9:10 AM \u00b7 IT operations and %s \u00b7 Agent 365" % N.SECF, "surface": "admin", "persona": "admin", "turns": [
            {"beat": 3, "who": "system", "time": "9:10 AM", "name": "Agent 365", "text": "Every agent at %s is on one list, each with an owner, except one: a %s on %s that nobody approved. It reads %s." % (C, P["helper"][0], P["helper"][1], P["helper"][2]),
             "tools": [tc("registry.scan", "as IT operations", {"scope": "every agent, any maker"}, "1 unowned agent", 2300, "1 agent without identity or sponsor", "screened", "Listed every agent, whoever built it. One had no owner and no approval.", "Agent 365", "Agent 365", "direct")],
             "card": {"type": "registry", "title": "Found: a %s nobody approved" % P["helper"][0], "tone": "warn", "fields": [{"k": "Where", "v": P["helper"][1].capitalize()}, {"k": "Reads", "v": P["helper"][2].capitalize()}, {"k": "Owner", "v": "None"}, {"k": "Approved", "v": "No"}]}},
            {"beat": 4, "who": "system", "time": "9:14 AM", "name": N.SECF, "text": "At 9:14 the helper tried to forward %s to a personal email address. Security stopped that one action, then switched the helper off in every channel. The %s keeps working." % (P["helper"][2], N.AG),
             "tools": [tc("mail.forward", "local helper, no identity", {"to": "personal mail"}, "Never sent", 30, "blocked: forward to a personal address", "blocked", "Watched the helper try to forward data outside. Stopped before anything left.", "Outlook", "an unapproved MCP server", "direct"),
                       tc("registry.block", "as " + N.SECF, {"agent": P["helper"][0]}, "Blocked in every channel", 600, "admin action audited", "ok", "Switched the helper off everywhere at once, and recorded who did it.", "Agent 365", "Microsoft 365 admin center", "direct")],
             "card": {"type": "record", "title": "Stopped: one action, then the helper", "tone": "good", "fields": [{"k": "Action", "v": "Forward data outside"}, {"k": "Result", "v": "Stopped before it left"}, {"k": "Helper", "v": "Off in every channel"}, {"k": "Other agents", "v": "Working as normal"}]}},
            {"beat": 5, "who": "system", "time": "9:20 AM", "name": "Agent 365", "text": "This week's spend for the %s: every lookup and answer counted against one owner and one budget." % N.AG, "card": {"type": "finance"}}]}]}
    # ---------------- the rest of the story the scenes read
    plats = [p for p in known["platforms"] if p]
    def plat_kind(p):
        pl = p.lower()
        return "data-platform" if re.search(r"databricks|snowflake|oracle|sap", pl) else ("microsoft" if re.search(r"microsoft|power bi|fabric|copilot|foundry|github|teams|365", pl) else "app-platform")
    land = []
    for p in plats[:6]:
        pl = p.lower()
        if "databricks" in pl:
            land.append({"name": p, "agent": "its assistant for questions on the lakehouse", "reaches": "the gold tables", "product": "Genie spaces", "kind": "data-platform", "governedAs": "Genie through the Databricks managed MCP server in the Toolbox; Unity Catalog decides every read as the user"})
        elif "fabric" in pl:
            land.append({"name": p, "agent": "data agents over the lakehouse and models", "reaches": "OneLake and the semantic models", "product": "Fabric data agents", "kind": "microsoft", "governedAs": "A Fabric data agent as an MCP tool in the Toolbox, as the user"})
        elif "power bi" in pl:
            land.append({"name": p, "agent": "Copilot in the reports", "reaches": "the certified semantic models", "product": "Copilot in Power BI", "kind": "microsoft", "governedAs": "Semantic models read through Fabric IQ with row-level security"})
        elif "365" in pl or "copilot" in pl:
            land.append({"name": p, "agent": "Copilot, and the agents people build themselves", "reaches": "mail, files, chats and meetings", "product": "Microsoft 365 Copilot and Copilot Studio", "kind": "microsoft", "governedAs": "Registered in Agent 365 with an owner"})
        elif "foundry" in pl:
            land.append({"name": p, "agent": "pro-code agents the platform team builds", "reaches": "every system, through one Toolbox", "product": "Foundry hosted agents", "kind": "microsoft", "governedAs": "Entra Agent ID, the Toolbox and guardrails on every call"})
        elif "github" in pl:
            land.append({"name": p, "agent": "coding agents in the repositories", "reaches": "code, pipelines and secrets", "product": "GitHub Copilot coding agent", "kind": "microsoft", "governedAs": "Required checks and push protection before anything ships"})
        else:
            land.append({"name": p, "agent": "its built-in agents", "reaches": "the records it holds", "product": p + " agents", "kind": plat_kind(p), "governedAs": "Its API behind API Management as a Toolbox tool, called as the user; writes wait for approval"})
    while len(land) < 4:
        land.append({"name": "Microsoft 365", "agent": "Copilot, and the agents people build themselves", "reaches": "mail, files, chats and meetings", "product": "Microsoft 365 Copilot", "kind": "microsoft", "governedAs": "Registered in Agent 365"} if not any(x["name"] == "Microsoft 365" for x in land) else {"name": "Custom apps", "agent": "helpers teams built on laptops", "reaches": "whatever their keys open", "product": "local agents", "kind": "custom", "governedAs": "Found and governed by Agent 365"})
    goals = [g for g in known["goals"] if g][:1]
    story = {
        "title": "A week with %s's %s" % (N.P, N.AG), "subtitle": "One agent, one week at %s, and the seven acts that turn a pilot into an agent the business trusts." % C,
        "question": request, "oneBreath": "%s needs %s, with %s cited, or %s." % (N.P, decision_clause(decision), pol["short"], "the day slips and the numbers leaders watch go the wrong way"),
        "hero": {"label": hero["label"], "before": hero["before"], "after": hero["after"], "goal": hero["after"], "why": known["outcome"] or ""},
        "landscape": {"platforms": land, "headline": "Every system you run now ships agents. Each one reaches into your data."},
        "toolbox": {"name": N.TB, "know": [{"name": "%s data in %s" % (it.capitalize(), DP), "plain": "every %s, read as the person asking" % it, "tool": LT["tool"]},
                                           {"name": "%s model in Power BI" % M["name"], "plain": "the same numbers the daily report uses", "tool": "fabric_iq.ask"},
                                           {"name": pol["kb"], "plain": pol["what"] + ", with document access kept", "tool": P["tools"]["policy"]},
                                           {"name": "Team notes", "plain": P["notes"] + " in Microsoft 365", "tool": "work_iq.ask"}],
                    "do": [{"name": sor["write"].capitalize(), "plain": "writes to %s, only after a person approves" % sor["short"], "tool": sor["tool"]}, {"name": sor["reqText"].capitalize(), "plain": "only after a person approves", "tool": sor["req"]}],
                    "reusedBy": ["Care and case teams" if known["pack"] == "healthcare" else "Operations", "Finance", "Service desk"]},
        "guards": [{"key": "authorize", "status": "passed", "beat": 1, "plain": "Every lookup ran with the agent's own ID and as %s, so only her %s came back." % (N.P, its), "tech": "%s signed in to the Toolbox with its Entra Agent ID; %s's identity reached %s through OAuth identity passthrough." % (N.AGID, N.P, DP)},
                   {"key": "call", "status": "blocked", "beat": 3, "plain": "The email the document asked for, to an outside address, was stopped before it was sent.", "tech": "The tool-call guardrail and the egress rule blocked outlook.send to an external domain; the call never left the Toolbox."},
                   {"key": "response", "status": "masked", "beat": 1, "plain": "%s came back in a lookup and were blocked before the agent read them." % (sens["fields"][0].upper() + sens["fields"][1:]), "tech": "The tool-response guardrail masked %s and %s in the %s payload before the model read it." % (sens["f1"], sens["f2"], LT["tool"])},
                   {"key": "approve", "status": "approved", "beat": 5, "plain": "The write on %s happened only after %s approved it, under her own name." % (r0["id"], N.P), "tech": "%s is marked require_approval: the run paused with the exact arguments until %s approved." % (sor["tool"], N.P)}],
        "builders": {"maker": {"team": "Service desk", "built": "A status agent in Copilot Studio", "plain": "They described it, tested it and published it in an afternoon, inside the fence IT set."},
                     "pro": {"team": N.BF, "built": "The %s, on Microsoft Foundry" % N.AG, "plain": "They kept their own code and tools, and every release is proven before it ships."}},
        "nearMiss": {"ask": "In Tuesday's test run, someone asked for one %s's records from the last 90 days." % it, "cameBack": "The lookup also brought back the %s's %s from a joined table. The agent never showed them, so nobody would have noticed." % (sens["who"], sens["fields"]),
                     "caught": "The test caught it, because it checks what comes back from each system, not only the final answer.", "now": "A guardrail on what comes back now blocks those details before the agent reads them, from every system.",
                     "source": "The data team also masked those columns at the source, so the fix holds there too."},
        "dataPath": {"headline": "One governed copy for reports and agents, with %s still the data boundary." % DP, "line": "Keep each platform's own rules, link its tables into one place without copying, and let reports and agents read the same governed copy.", "current": "onelake",
                     "steps": [{"key": "models", "label": "Use the business meaning you already have", "state": "done", "plain": "The %s model already defines the numbers leaders trust. The agent asks it, not raw tables." % M["name"], "tech": "The %s semantic model feeds Fabric IQ and a Fabric data agent; the agent queries its measures as the user, with row-level security." % M["name"]},
                               {"key": "onelake", "label": "Bring the data into one place, without moving it", "state": "now", "plain": "The tables stay where they're governed and are linked into OneLake, with no copy to maintain.", "tech": "Mirror the catalog into OneLake (metadata only), mirror the operational database, and shortcut the files."},
                               {"key": "onecopy", "label": "One copy for reports and agents", "state": "next", "plain": "Reports and agents read the same governed copy, with access rules set once, so the numbers always agree.", "tech": "Direct Lake on the mirrored tables, OneLake security defined once, and the data agent and %s on the same copy." % N.AGID}],
                     "sources": [{"name": it.capitalize() + " data in " + DP, "joins": "shortcut" if dp == "databricks" else "stays put", "plain": "Linked where it lives. %s still decides who sees what." % DP, "tech": "Mirrored catalog: OneLake shortcuts to the Delta tables; the source stays the policy engine."},
                                 {"name": M["name"] + " model in Power BI", "joins": "semantic model", "plain": "The definitions the business already trusts.", "tech": "Direct Lake on OneLake."},
                                 {"name": pol["kb"] + " in SharePoint", "joins": "stays put", "plain": "Read where they live, with each document's access kept.", "tech": "Foundry IQ knowledge base over SharePoint as a remote source."},
                                 {"name": sor["name"][0].upper() + sor["name"][1:], "joins": "live API", "plain": "Checked live, and written to only after a person approves.", "tech": "API Management: live reads, require-approval on every write."}]},
        "meet": {"headline": "Meet %s. Great data. No trusted agents yet." % C,
                 "persona": "%s, %s, owns the %s decision every day. %s" % (N.PF, N.PR, it, (goals[0].rstrip(".") + ".") if goals else ""),
                 "goal": known["outcome"] or ("Make every %s decision on time, with the policy cited, without putting trust at risk." % it),
                 "systems": [{"name": "%s data in %s" % (it.capitalize(), DP), "plain": "every %s and its history" % it}, {"name": M["name"] + " in Power BI", "plain": "the numbers leaders already trust"},
                             {"name": pol["kb"], "plain": pol["what"]}, {"name": sor["name"][0].upper() + sor["name"][1:], "plain": "where every decision is recorded"}, {"name": "Microsoft 365", "plain": "where the team meets, chats and keeps notes"}],
                 "blockers": [{"key": "pilots", "label": "Pilots stuck in pilot", "plain": (known["pains"][0] if known["pains"] else "The last agent pilot was frozen because nobody could vouch for it.")},
                              {"key": "data", "label": "Data everywhere", "plain": "One decision means five systems and %s of searching." % hero["before"]},
                              {"key": "shadow", "label": "Shadow access", "plain": "The pilot used one shared key that opened every record."},
                              {"key": "personal", "label": "Sensitive data at risk", "plain": "One leaked %s breaks trust for good." % sens["fields"].split(" and ")[0]},
                              {"key": "proof", "label": "No proof of quality", "plain": "Nobody could say how many of the pilot's answers were right."},
                              {"key": "sprawl", "label": "Agent sprawl", "plain": "Helpers built on laptops that IT can't see or switch off."}],
                 "numbers": [{"value": v, "label": l} for v, l in P["numbers"]]},
        "decision": decisionD, "timeline": timeline, "acts": acts,
        "knowledge": {"name": pol["kb"], "ask": request, "sources": [{"name": pol["kb"], "kind": "SharePoint"}, {"name": P["notes"].capitalize(), "kind": "Microsoft 365"}], "cite": [{"doc": pol["name"], "section": "criteria"}], "answer": "%s meets every criterion in %s." % (r0["id"], pol["short"])},
        "ontology": {"models": [M["name"]], "entities": [{"name": e[0], "measure": (meas[i][0] if i < len(meas) else "")} for i, e in enumerate(P["onto"]["entities"][:5])], "relationships": [{"from": r[0], "verb": r[1], "to": r[2]} for r in P["onto"]["rels"]]},
        "quality": {"owner": N.QF, "testSet": "120 real %s with known outcomes" % its, "attacks": "Known attacks: injection, jailbreak, %s exposure" % sens["label"], "criteria": [{"key": r[0], "plain": r[1], "mustPass": r[2] >= 9} for r in P["rubric"]]},
        "build": {"model": "Chosen from the Foundry catalog against the rubric", "harness": "the team's own framework", "runtime": "Foundry hosted agent"},
        "retrieval": {"ask": request, "full": "user"},
        "after": {"headline": "Friday: %s went from %s to %s." % (hero["label"].lower(), hero["before"], hero["after"]), "day": "Fri", "time": "5:30 PM",
                  "outcomes": [{"label": hero["label"], "before": hero["before"], "after": hero["after"], "note": "Measured the same way on Monday and on Friday"},
                               {"label": "Decisions with the policy cited", "before": "38%", "after": "100%", "note": "Every answer cites %s" % pol["short"]},
                               {"label": "Changes approved by a person", "before": "Some", "after": "100%", "note": "Nothing is written without %s's sign-off" % N.P},
                               {"label": "Sensitive fields reaching the agent", "before": "Unknown", "after": "0", "note": "%s stopped at the source and on the way back" % sens["label"]},
                               {"label": "Agents with an owner and an end date", "before": "Unknown", "after": "All", "note": "Every agent listed in Agent 365 with a sponsor"}],
                  "costPerOutcome": {"label": "Cost per decision", "before": "$0.31", "after": "$0.21", "note": "Counted against one owner and one budget"},
                  "line": "Same agent on Monday and Friday. Eight trust answers in between, and %s still decides." % N.P,
                  "answers": ["Its own ID, acting for the person", "Only what each person may see", "Passed the team's bar, checked hourly", "Four guards, every write approved", "One list, one switch, one budget"]},
        "horizon": {"headline": "Agents are becoming digital coworkers. Govern them like people.", "steps": [{"label": "Assistive", "text": "Acts as the person who asks"}, {"label": "Autonomous", "text": "Acts as itself on a trigger, with a sponsor"}, {"label": "Autopilot", "text": "Works in Microsoft 365 with a named manager"}, {"label": "Fleets", "text": "Many hires from one blueprint"}]},
        "close": {"headline": "Five questions decide production. You saw each one answered, on data that never moved."}}
    if known["pack"] != "healthcare":
        story["toolbox"]["reusedBy"] = ["Operations", "Finance", "Service desk"]

    # ---------------- demo blocks
    demo = {
        "kpis": [{"label": a, "value": b, "delta": c, "tone": d} for a, b, c, d in P["kpi"]],
        "toolbox": {"name": N.TB, "endpoint": "One MCP endpoint \u00b7 Entra-authenticated", "stat": "Dozens of hand-built connections became %d governed tools" % len(tools_def), "tools": tools_def, "version": "v12",
                    "versions": [{"v": "v12", "note": "Current \u00b7 %s added" % sor["req"], "current": True}, {"v": "v11", "note": "Kept for rollback"}, {"v": "v10", "note": "Retired after 30 days"}],
                    "toolSearch": {"loaded": 4, "total": 37}, "reusedBy": [N.AG, "Service desk agent (Copilot Studio)", "Finance agent", "Operations agent"],
                    "gates": [{"key": "authorize", "text": "%s opens the Toolbox with its Entra Agent ID; %s's identity rides along." % (N.AGID, N.P)}, {"key": "guardInput", "text": "Arguments checked for task adherence."}, {"key": "call", "text": "The source runs the query as %s." % N.P}, {"key": "guardOutput", "text": "%s masked before the model reads it." % sens["label"]}, {"key": "trace", "text": "Traced against Toolbox v12 with both identities."}]},
        "rubric": {"name": "%s quality" % (it.capitalize() + " decision"), "threshold": rubric_thr, "baselineScore": rb0, "optimizedScore": rb1,
                   "criteria": [{"key": r[0], "desc": r[1], "weight": r[2], "baseline": 2 if r[2] >= 9 else 4, "optimized": 5 if r[2] >= 7 else 4} for r in P["rubric"]],
                   "baseline": {"label": "First version", "answer": "Cleared %s and %s." % (r0["id"], r1["id"]), "judge": "Cleared %s while the %s was still open, and cited no criteria." % (r1["id"], r1.get("missing", "next step"))},
                   "optimized": {"label": "The fix", "answer": "%s meets %s: ready for sign-off. %s is waiting on the %s: routed to a person." % (r0["id"], pol["short"], r1["id"], r1.get("missing", "next step")), "judge": "Follows the policy, routes the doubtful case, cites the criteria."},
                   "pr": {"repo": "platform / " + N.AGID.replace("-01", ""), "number": 112, "title": "v8: cite %s and route doubtful cases to a person" % pol["short"], "branch": "copilot/v8"}},
        "nearMiss": {"story": [story["nearMiss"]["ask"], story["nearMiss"]["cameBack"], "The evaluation caught it. A tool-response guardrail now blocks it, for every source.", "Fixed at the source too. Defense in depth."],
                     "payload": "{\n  \"tool\": \"%s\",\n  \"query\": \"%s records, last 90 days\",\n  \"rows\": [\"%s\"],\n  \"profile\": {\n    \"%s\": \"(555) 010-0148\",\n    \"%s\": \"118 Willow Bend Ct\"\n  }\n}" % (LT["tool"], r2["id"], r2["what"], sens["f1"], sens["f2"]),
                     "sensitive": [sens["f1"], sens["f2"]],
                     "points": [{"point": "User input", "protects": "Instructions hidden in what comes in", "example": "The hidden instruction in %s is ignored" % P["injection"], "control": "Prompt shields"},
                                {"point": "Tool call", "protects": "What the agent sends to a tool", "example": "An email to an outside address never leaves", "control": "Task adherence and egress rules"},
                                {"point": "Tool response", "protects": "What comes back before the model uses it", "example": "The near miss: %s blocked" % sens["fields"], "control": "Sensitive data, indirect attacks"},
                                {"point": "Output", "protects": "What the person sees", "example": "Final check for %s and policy" % sens["label"], "control": "Protected material"}]},
        "registry": {"agent": N.AGN, "identity": "Entra Agent ID \u00b7 " + N.AGID, "sponsor": N.SPF + ", " + N.SPR, "owner": N.BF, "access": "%s v12 \u00b7 %d governed tools" % (N.TB, len(tools_def)),
                     "guardrail": sens["label"].lower().replace(" ", "-") + "-minimum-necessary", "quality": "Rubric and continuous evaluation \u00b7 passing", "behavior": "Defender monitoring \u00b7 Purview data protection", "endDate": "Access review every 90 days \u00b7 renew or retire by Jun 30, 2027",
                     "fleet": [{"label": "Agents registered", "value": "27"}, {"label": "With a sponsor", "value": "26"}, {"label": "Under Conditional Access", "value": "27"}, {"label": "Access review due", "value": "3"}, {"label": "Unsponsored, blocked", "value": "1"}],
                     "others": [{"name": "Genie space \u00b7 analytics" if dp == "databricks" else "Fabric data agent \u00b7 " + M["name"], "origin": DP, "state": "Governed as a tool"}, {"name": "Copilot Studio \u00b7 service desk agent", "origin": "Copilot Studio", "state": "Registered \u00b7 maker fence"},
                                {"name": "Partner agent (A2A)", "origin": "Partner", "state": "Registered through the Agent 365 SDK"}, {"name": P["helper"][0].capitalize(), "origin": "Unknown", "state": "Blocked \u00b7 no sponsor"}],
                     "stray": {"name": P["helper"][0].capitalize(), "where": P["helper"][1]}},
        "optimize": {"signal": "%s lookups slowed on 6%% of runs this week." % DP, "current": {"label": "v8 \u00b7 today", "score": 0.91, "cost": "$0.31"},
                     "candidates": [{"name": "Scope the lookup and retry once", "score": 0.95, "pass": True, "cost": "$0.21"}, {"name": "A smaller, cheaper model", "score": 0.66, "pass": False, "cost": "$0.09"}, {"name": "Rewrite the tool description", "score": 0.90, "pass": True, "cost": "$0.29"}],
                     "winner": "Scope the lookup and retry once", "approver": N.BF, "release": "v9 \u00b7 immutable version, promoted as a canary", "before": "$0.31", "after": "$0.21", "shipped": "v9", "pinned": "v8",
                     "can": ["Instructions", "Skills", "Tool descriptions", "The model"], "cannot": ["Access", "Tool permissions", "Guardrails", "Approvals"], "note": "A cheaper model that failed the rubric never shipped."},
        "finops": {"owner": "%s, with %s as budget holder" % (N.BF, N.SPF), "budget": "$1,600 a month for the %s, with a cap at 120 percent" % N.AG,
                   "lenses": [{"name": "Azure AI Gateway", "text": "Meters every call per team and app, with per-user token limits."}, {"name": "Microsoft Foundry", "text": "Shows cost per decision next to the rubric score: v9 at $0.21 and 0.95."}, {"name": "Agent 365", "text": "Applies the spending policy and charges the cost back to the business."}],
                   "perOutcome": {"label": "Cost per decision", "before": "$0.31", "after": "$0.21"}, "levers": ["Scoped lookups and one retry cut repeated calls (v9)", "Cached policy lookups", "A smaller model only for summaries, gated by the same rubric"]},
        "identityScene": {"question": request, "enforcement": "%s enforces row filters and masks when the query runs. One copy of the data, no second permission model." % ("Unity Catalog in Azure Databricks" if dp == "databricks" else "OneLake security"),
                          "views": [{"persona": N.PF + " \u00b7 " + N.PR, "label": "Query-time filter", "tone": "good", "columns": P["cols"][:4], "rows": [[r["id"], r["name"], r["what"], r["due"]] for r in R], "note": "Only the %s her role may see. Names appear because her role needs them." % its},
                                    {"persona": N.S2F + " \u00b7 " + N.S2R, "label": "Aggregates only", "tone": "good", "columns": P["secondCols"], "rows": P["secondRows"], "note": "No names or identifiers. Totals for planning."},
                                    {"persona": "Analyst via a workspace-local group", "label": "Shadow access", "tone": "bad", "columns": P["cols"][:3], "rows": [[r["id"], r["name"], r["what"]] for r in R[:2]], "note": "Rows come back through a group created inside the workspace. Entra can't see or revoke it. Fix: grant access only through Entra-synced groups."}]},
        "charter": {"outcome": known["outcome"] or ("Faster %s decisions, every one cited and signed by a person." % it), "owner": N.PR, "riskBudget": "Read: %s, the %s model, %s. Write: two approved actions, each with a person's approval." % (DP, M["name"], pol["short"]),
                    "identityMode": "On behalf of the person; agent identity for overnight checks", "trustBar": "Rubric at or above %.2f on every release; zero %s in tool responses; every doubtful case routed to a person" % (rubric_thr, sens["label"]),
                    "kpis": [hero["label"], "Decisions with the policy cited", "Cost per decision"],
                    "steps": [{"k": "ALIGN", "t": "One working session \u00b7 2 hours", "d": "With %s and %s: score the five questions, start with the one you doubt most, and agree this charter." % (N.SP, N.SEC)},
                              {"k": "PROVE", "t": "2 to 6 weeks", "d": "On %s's data, with security in the room: this agent across the trust bar, with its trust profile and an evidence pack." % C},
                              {"k": "SCALE", "t": "Next quarter", "d": "More teams on the same identity, Toolbox and list of agents, with one view of every agent."}]},
        "anatomy": [{"part": "Model", "text": "Chosen from the Foundry catalog against the rubric, reached through Azure AI Gateway.", "layer": 3}, {"part": "Instructions", "text": "%s, the persona and the rule to route doubtful cases. Versioned." % pol["short"], "layer": 1},
                    {"part": "Knowledge", "text": "Foundry IQ: permission-aware answers with citations.", "layer": 2}, {"part": "Tools", "text": "%s: %d governed tools, two that write with approval." % (N.TB, len(tools_def)), "layer": 2},
                    {"part": "Identity", "text": "Its own Entra Agent ID, a sponsor and least-privilege access.", "layer": 1}, {"part": "Guardrails and evals", "text": "Four intervention points, the team's rubric and continuous evaluation.", "layer": 4}],
        "runtime": {"kind": "Hosted agent", "detail": "The team's own code in a Foundry hosted agent with a dedicated endpoint and identity, a sealed session per person and immutable versions.", "version": "v8"}}

    # ---------------- Fabric, Power BI, Fabric IQ, OneLake, the data agent
    def fill(t):
        return str(t).replace("{person}", N.P).replace("{second}", N.S2)
    unit_opts = M["options"]
    fabric = {
        "workspace": M["workspace"],
        "model": {"name": M["name"], "endorsement": UC["endorsement"], "sensitivity": "Confidential", "owner": M["owner"], "mode": "Direct Lake on OneLake", "refreshed": "today 6:00 AM",
                  "modeNote": "Reads the Delta tables in OneLake where they live. No import copy, no nightly refresh to break.",
                  "tables": [{"name": t[0], "kind": t[1], "cols": t[2], "source": t[3], "join": t[4]} for t in M["tables"]], "relationships": M["rels"],
                  "measures": [{"name": m[0], "dax": m[1], "format": m[2], "table": m[3], "key": i == 0} for i, m in enumerate(meas)],
                  "rls": [{"role": r[0], "filter": r[1]} for r in M["rls"]], "viewAs": [{"name": fill(v[0]), "kpis": v[1], "note": fill(v[2])} for v in M["viewAs"]]},
        "report": {"name": "%s \u00b7 Daily" % M["name"], "pages": M["pages"], "slicer": unitL, "kpis": [{"name": k[0], "note": k[1]} for k in M["kpis"]],
                   "options": [{"name": o[0], "short": o[0].split()[0] if len(o[0]) > 10 else o[0], "all": i == 0, "kpis": o[1], "trend": o[2]} for i, o in enumerate(unit_opts)],
                   "barTitle": M["barTitle"], "barKpi": 0, "trendTitle": M["trendTitle"], "trendLabels": ["W-7", "W-6", "W-5", "W-4", "W-3", "W-2", "W-1", "Now"], "goal": M["goal"]},
        "ontology": {"name": "%s ontology" % CS, "entities": [{"name": e[0], "table": e[1]} for e in P["onto"]["entities"]], "relationships": P["onto"]["rels"],
                     "rule": {"name": P["onto"]["rule"][0], "text": P["onto"]["rule"][1], "logic": P["onto"]["rule"][2], "uses": P["onto"]["rule"][3], "result": P["onto"]["rule"][4]},
                     "bindings": [{"entity": e[0], "source": next((t[3] for t in M["tables"] if t[0] == e[1]), "OneLake \u00b7 " + e[1].lower()), "via": "Mirrored table" if dp != "fabric" else "Lakehouse table"} for e in P["onto"]["entities"][:5]]},
        "onelake": {"items": [{"name": x[0], "kind": x[1], "source": x[2] if not (dp == "fabric" and "Databricks" in x[2]) else "OneLake lakehouse", "detail": x[3], "state": x[4]} for x in P["lake"] if not (re.search(r"snowflake", x[2], re.I) and "snowflake" in excluded)],
                    "consumers": [M["name"] + " model", "Fabric data agent", N.AG], "noCopy": "No second copy", "noCopyNote": "The tables stay where they're governed. OneLake reads them in place, and every engine sees the same data.",
                    "security": "Same permissions everywhere", "securityNote": "%s decides what each person sees, whichever engine or agent reads it." % ("Unity Catalog and OneLake security" if dp == "databricks" else "OneLake security")},
        "dataAgent": {"name": "%s data agent" % M["name"], "sources": [M["name"] + " (semantic model)", "%s lakehouse" % M["workspace"]],
                      "instructions": "Answer questions about %s from the certified %s model only. Use the model's measures, never raw tables. Respect the asker's role." % (its, M["name"]),
                      "ask": "How many %s are %s right now, by %s?" % (its, key_meas.lower().replace(" today", "").replace(" tonight", ""), unitL.lower()),
                      "answer": "%s %s across all %ss, led by %s with %s. This is the certified '%s' measure, filtered to your role." % (unit_opts[0][1][0], key_meas.lower(), unitL.lower(), unit_opts[1][0], unit_opts[1][1][0], key_meas),
                      "value": unit_opts[0][1][0], "measure": key_meas + " \u00b7 " + M["name"],
                      "dax": "EVALUATE\nSUMMARIZECOLUMNS (\n    %s[%s],\n    \"%s\", [%s]\n)" % (M["tables"][2][0] if len(M["tables"]) > 2 else M["tables"][0][0], unitL, key_meas, key_meas),
                      "copilot": {"ask": "Where are we on %s%s?" % (key_meas.lower(), "" if key_meas.lower().endswith("today") else " today"), "answer": "%s %s%s, from the certified %s model. %s leads with %s." % (unit_opts[0][1][0], key_meas.lower(), "" if key_meas.lower().endswith("today") else " today", M["name"], unit_opts[1][0], unit_opts[1][1][0]),
                                  "chart": {"title": key_meas + " by " + unitL.lower(), "labels": [o[0] for o in unit_opts[1:]], "values": [o[1][0] for o in unit_opts[1:]]}}}}

    # ---------------- Microsoft IQ: the Business Plugin with governed Foundry Toolboxes inside
    bp = known.get("plugin") or {}
    skills = bp.get("skills") or [slugify(it + " readiness brief"), slugify(it + " gap reconciler"), "approval-router"]
    skill_what = ["Pulls the %s, %s and notes into one brief for each %s, with citations." % (DP + " data", M["name"] + " numbers", it),
                  "Finds what is still missing against %s and drafts the request to close it." % pol["short"],
                  "Checks capacity and timing so the next step is realistic today.",
                  "Routes every write to the right person for sign-off, in Teams."]
    plugin = {"name": bp.get("name") or (N.IQ + " \u00b7 Business Plugin"), "orgIq": N.IQ, "owner": bp.get("owner") or (N.BF + " and the business owners"), "version": "v1.28",
              "summary": "Packages %s's %s playbook, the certified %s model, %s and the governed tools, once, so every assistant applies the same rules." % (CS, it, M["name"], pol["short"]),
              "iqs": [{"key": "work", "name": "Work IQ", "detail": "%s, chats and decisions, with Microsoft 365 permissions" % P["notes"].capitalize()},
                      {"key": "fabric", "name": "Fabric IQ", "detail": "The %s model and the %s ontology" % (M["name"], CS)},
                      {"key": "foundry", "name": "Foundry IQ", "detail": "%s, permission-aware, with citations" % pol["kb"]},
                      {"key": "web", "name": "Web IQ", "detail": "Approved public sources only, egress-gated"}],
              "skills": [{"name": s, "what": skill_what[i % len(skill_what)]} for i, s in enumerate(skills[:4])],
              "approval": "Every write waits for %s or a delegate, in Teams, signed in as themselves" % N.P,
              "toolboxes": [{"name": N.AG.replace(" Agent", "") + " Toolbox", "scope": "Built for this use case", "badge": "Domain", "tools": [{"name": LT["tool"], "kind": "know"}, {"name": P["tools"]["sor"], "kind": "know"}, {"name": sor["tool"], "kind": "do", "tag": "Can do \u00b7 approval"}]},
                            {"name": N.TB, "scope": "Shared across the enterprise", "badge": "Shared", "tools": [{"name": "work_iq.ask", "kind": "know"}, {"name": "fabric_iq.ask", "kind": "know"}, {"name": P["tools"]["policy"], "kind": "know"}]}],
              "usedIn": ["Microsoft 365 Copilot", "Teams", "GitHub Copilot", "Foundry agents"]}
    rewire = {"teams": ["Operations", "Finance", "Service desk", "Platform"], "agentsPerTeam": 2, "tools": [t["name"] for t in tools_def] + ["web.search"],
              "beforeTitle": "Every team wires every agent to every system", "afterTitle": "Connect once in the %s, reuse everywhere" % N.TB}
    # ---------------- the walkthrough: scenes from the storyboard, talk tracks that follow the focus, and the runs
    secname = {s["key"]: s["name"] for s in cat["sections"]}
    weights = sb["sections"]
    fa_by_sec = {}
    for f in cat["focusAreas"]:
        if f["key"] in focus:
            fa_by_sec.setdefault(f["section"], []).append(spoken(f["key"]))
    BEATS = {1: 4, 2: 3, 3: 3, 4: 5, 5: 3, 6: 4, 7: 5}
    A = {a["n"]: a for a in acts}
    beatsay = {
        1: ["Monday, 7:30. %s's team merges release v7 in their own repository, with their own framework, and Foundry runs it as a hosted agent: a private session for every person, and v6 kept as the way back." % N.B,
            "On the first deploy it gets its own Entra Agent ID, with %s's team as owner and %s as sponsor, and no access of its own to the data." % (N.B, N.SP),
            "%s gets a note in Teams: she sponsors it, it only ever acts for the person asking, and there's a review date on the calendar." % N.SP,
            "And behind it, two kinds of builders on one list: makers in Copilot Studio, pro developers in Foundry. Every agent has its own ID."],
        2: ["Monday, 8:02. %s asks her question in Copilot. Watch the run: it checks her access, reads %s, the %s model, %s and the team's notes, all as %s, and it takes about %d seconds because it's doing real work. She gets %d %s she can act on and the next step for each." % (N.P, DP, M["name"], pol["short"], N.P, runS, len(R), its),
            "Here's why that was safe and fast: every call went through the %s, a Foundry Toolbox the platform team set up once. What agents can know through it, what they can do, and the teams that already reuse it." % N.TB,
            "Now %s asks the exact same question. His role sees totals by %s, no names. Same agent, same data, different answer, because the data platform decides." % (N.S2, unitL.lower())],
        3: ["Tuesday, 10:30. The team opens a pull request for v8. The evaluation runs as a required check on 120 real %s against %s's bar. It scores %.2f, below %.2f, so it can't merge. Worst miss: %s." % (its, N.Q, rb0, rubric_thr, P["worstMiss"].lower()),
            "They push the fix: %s. Same 120 cases, it scores %.2f, red-team and secret scans pass, and v8 ships with v7 pinned as the way back." % (P["fix"], rb1),
            "And it doesn't stop at release: every hour a sample of live answers is scored against the same bar. 96 this morning, none below it."],
        4: ["Wednesday, 2:14. %s pulls up a %s's records. The lookup brought back %s from a joined table. They were blocked before the agent ever read them." % (N.P, it, sens["fields"]),
            "Behind the answer: the same four guards on every call. Who's asking, what goes in, what comes back, and every change waits for a person.",
            "Then a document arrives with a hidden instruction to %s. The agent ignores it, and the egress rule stops the email before anything leaves." % P["injectionAsk"],
            "%s asks if %s is ready. Every criterion is met, so the agent drafts it, and pauses. Nothing is written until she approves, with the exact details in front of her." % (N.P, r0["id"]),
            "She approves, and it's recorded under her name, with both identities in the audit."],
        5: ["Thursday, 9:00. %s asks the question every sponsor asks: how is this different from the plug-in someone already connected? Same question, two designs. The plug-in returns rows. The agent returns a decision, with sources." % N.SP,
            "And here's the real difference: eight trust answers on file for the agent, each one built earlier this week. The plug-in can't show any of them.",
            "Meanwhile %s just uses it in Teams. Same agent, same rules, published once." % N.P],
        6: ["Thursday, 4:00. The weekly tune-up starts from real traffic: 14 thumbs-down and slow lookups on 6%% of runs." ,
            "The optimizer tries three fixes it's allowed to make, and each is scored on the same 120 %s, plus cost. A cheaper model fails the bar, so it never ships." % its,
            "The winner, v9, scores 0.95 at $0.21 a decision. It goes to one person in ten first, and v8 stays pinned.",
            "%s asks what changed, and the agent tells her in plain words." % N.P],
        7: ["Friday, 7:40. %s tries from her personal tablet at home. Refused: this agent runs on managed devices only." % N.P,
            "On her work laptop, everything is waiting for her, as usual.",
            "At 9:10, IT opens Agent 365: every agent on one list, with an owner, a sponsor and an end date. Except one: a %s on %s nobody approved." % (P["helper"][0], P["helper"][1]),
            "At 9:14 it tries to forward %s to a personal address. Security stops that one action, then switches the helper off in every channel. Everything else keeps working." % P["helper"][2],
            "And every lookup the agent makes is counted against one owner and one budget: $0.21 a decision."]}
    techsay = {1: "Signed container image deployed as a Foundry hosted agent, one isolated session per user, immutable versions; Entra Agent ID at first deploy with owner and sponsor; models reached through Azure AI Gateway.",
               2: "%s, the %s semantic model through Fabric IQ, Foundry IQ over SharePoint and Work IQ, all through %s with OAuth identity passthrough; tool search loads only what this question needs; the source enforces row filters at query time." % (LT["src"], M["name"], N.TB),
               3: "Rubric evaluation as a required GitHub status check, red teaming and secret scanning in the pipeline, immutable versions in Foundry, continuous evaluation on sampled production runs.",
               4: "Guardrails at user input, tool call, tool response and output; egress rules on the Toolbox; require-approval on %s pauses the run with the exact arguments." % sor["tool"],
               5: "Published from Foundry to Microsoft 365 Copilot and Teams in one step; identity, Toolbox, guardrails and versions travel with it; registered in Agent 365.",
               6: "Insights cluster traces and feedback; the optimizer proposes instruction, skill, tool-description and model changes only; evaluations gate the canary; rollback is one step.",
               7: "Conditional Access for agents, the Agent 365 registry, Defender for the risky action, a block in the Microsoft 365 admin center, and spending policies per agent."}

    def act_say(n, tech=False):
        a = A[n]
        parts = ["[Click 1] Before: " + a["before"]["text"]]
        for k in range(BEATS[n]):
            parts.append("[Click %d] %s" % (k + 2, beatsay[n][k]))
        tr = "; ".join(t["plain"] for t in a["trust"]) or "eight answers on file, each one enforced where it lives."
        parts.append("[Click %d] What made it trustworthy: %s" % (BEATS[n] + 2, tr))
        if tech:
            parts.append("Under the hood: " + techsay[n])
        return " ".join(parts)

    CW_STEPS = {
        "fabric-report": (["The certified KPIs, as %s sees them" % N.P, "Slice by %s: the same model, filtered live" % unitL.lower(), "Built on the certified model, Direct Lake on OneLake"],
                          {"title": "Every team rebuilt the number its own way", "cost": "Three versions of '%s' in three spreadsheets" % key_meas}, {"headline": "One certified number, the one the agent will use.", "value": "The report and the agent read the same %s model, so the numbers always agree." % M["name"]},
                          "The number leaders already trust, on the certified %s model" % M["name"],
                          "[Click 1] This is the report %s's leadership opens every morning: %s, built by %s. Look at '%s': that's the number they run the day on. [Click 2] Let me slice it by %s. Same model, filtered live, and notice nobody exported anything. [Click 3] Here's the part that matters for agents: it's built on the certified %s semantic model, Direct Lake on OneLake. That's the exact model the agent asks in a minute, so the agent's number and the report's number can't drift apart." % (N.P, fabric["report"]["name"], M["owner"], key_meas, unitL.lower(), M["name"])),
        "fabric-model": (["Tables and relationships, from data that stayed where it lives", "The DAX behind '%s'" % key_meas, "Row-level security: View as changes the numbers", "Direct Lake on OneLake, certified"],
                         {"title": "Business logic copied into every app", "cost": "Each team re-implemented the rules, and each got them slightly wrong"}, {"headline": "The business meaning and the permissions are defined once, in the model.", "value": "Every report, data agent and Foundry agent inherits the same measures and the same row-level security."},
                         "The %s semantic model: meaning and permissions, defined once" % M["name"],
                         "[Click 1] Behind that report is the %s semantic model in Fabric. These tables come from %s and the operational systems, and none of them were copied to build this. [Click 2] Here's the DAX for '%s'. This is where the business wrote down what it means, and it's the definition the agent uses too. [Click 3] Now row-level security. I'll switch View as to a unit manager, and watch the numbers change: same measure, filtered by the role. That's what keeps an agent from oversharing. [Click 4] And it runs Direct Lake on OneLake, certified by %s. No import copy, no nightly refresh to break." % (M["name"], DP, key_meas, M["owner"])),
        "fabric-ontology": (["The entities the business already means", "Bound to OneLake tables", "One business rule: %s" % P["onto"]["rule"][0]],
                            {"title": "Agents guessing from raw tables", "cost": "Column names, no meaning, and different answers to the same question"}, {"headline": "Agents reason with what the business means, not with table names.", "value": "Fabric IQ gives every agent the same entities, relationships and rules."},
                            "Fabric IQ: what %s means, ready for every agent" % CS,
                            "[Click 1] This is Fabric IQ. The entities %s already talks about, %s, and how they connect. [Click 2] Each one is bound to the tables in OneLake, so the meaning sits right on top of the governed data. [Click 3] And here's a business rule, '%s'. Written once, in plain terms, and every agent applies it the same way." % (C, oxford([e[0] for e in P["onto"]["entities"][:4]]), P["onto"]["rule"][0])),
        "onelake": (["One catalog: mirrored, shortcut and lakehouse data", "The mirrored catalog: no second copy", "Same permissions, whatever reads it"],
                    {"title": "Copies of copies", "cost": "Extracts nobody owns, and every copy a new place to secure"}, {"headline": "One estate in OneLake, with nothing copied twice.", "value": "Mirrored catalogs and shortcuts read the data where it lives; mirrored databases stay in step automatically."},
                    "OneLake: one estate, no second copy",
                    "[Click 1] This is the OneLake catalog. Mirrored catalogs, mirrored databases, shortcuts and lakehouses, side by side. [Click 2] Take the mirrored catalog from %s. It's metadata only. The data stays in your storage and the source keeps its own rules. Mirrored operational databases are a near real-time replica, so I won't call those zero copy, but shortcuts copy nothing at all. [Click 3] And whoever reads it, a report, a data agent or a Foundry agent, the same permissions apply." % DP),
        "fabric-agent": (["A Fabric data agent on the certified model", "%s asks, and gets the governed number" % N.P, "The same number in Microsoft 365 Copilot"],
                         {"title": "A different number in every tool", "cost": "Copilot, the report and the spreadsheet all disagreed"}, {"headline": "One governed number, in Fabric and in Copilot.", "value": "The data agent and Microsoft 365 Copilot both answer from the certified %s model." % M["name"]},
                         "One governed number, everywhere people ask",
                         "[Click 1] Here's a Fabric data agent, configured on the certified %s model with a short set of instructions. [Click 2] %s asks it a plain question and gets %s, the certified measure, with the query it ran right there if anyone wants to check. [Click 3] Now the same question in Microsoft 365 Copilot. Same number. That's the point: wherever people ask, the answer comes from the one model the business trusts." % (M["name"], N.P, fabric["dataAgent"]["value"])),
        "bplugin": (["Connected to %s: the four IQs" % N.IQ, "Skills and the approval boundary", "Foundry Toolboxes inside, inherited everywhere"],
                    {"title": "Every assistant re-learns the business", "cost": "The same context rebuilt in every agent, each with its own rules"}, {"headline": "%s, packaged once as a Business Plugin." % N.IQ, "value": "Context, skills, the approval boundary and governed tools, inherited by every assistant."},
                    "%s: package the business once" % N.IQ,
                    "[Click 1] This is the %s Business Plugin. It connects the four IQs: Work IQ for how the team works, Fabric IQ for what the business means, Foundry IQ for the policies, and Web IQ for approved public sources. Permissions are kept on every one. [Click 2] The skills are the team's playbook, written once. And here's the approval boundary: every write waits for %s, signed in as herself. [Click 3] Inside the plugin are the governed Foundry Toolboxes. So Copilot, Teams, GitHub Copilot and Foundry agents all inherit the same context, the same rules and the same tools." % (N.IQ, N.P)),
        "foundry-toolbox": (["The tools: Can read and Can do", "Runs as the person; writes wait for approval", "Versions: promote or roll back", "One MCP endpoint, reused by every agent"],
                            {"title": "A connector per agent", "cost": "Keys in code, no shared policy, and no way to see what ran"}, {"headline": "One governed toolbox, reused by every agent.", "value": "Each tool says what it can read or do, runs as the person, and every write waits for approval."},
                            "%s in Microsoft Foundry" % N.TB,
                            "[Click 1] Here's the %s in the Foundry portal. Each tool says what it can read and what it can do. [Click 2] Every one runs as the person asking, and the ones that write wait for a person to approve, with the exact arguments. [Click 3] It's versioned, so the team can promote a change or roll back without redeploying a single agent. [Click 4] And it's one MCP endpoint, Entra-authenticated, already reused by four agents, including one built in Copilot Studio." % N.TB),
        "rewire": (["After: one governed toolbox", "What changes for every new agent"],
                   {"title": "N\u00d7M rewiring", "cost": "Every team wires every agent to every system, again"}, {"headline": "Connect once, govern once, reuse everywhere.", "value": "Every new agent starts with access that's already approved."},
                   "Stop rewiring every agent. Connect once in the %s." % N.TB,
                   "This is where most teams are today. Four teams, two agents each, every one wired by hand to every system: that's dozens of brittle links, each with its own keys and its own idea of permissions. Hit Play and let it run. [Click 1] Now the same agents through one governed toolbox: each system wired once, by the team that owns it, with one sign-in, one policy and one audit trail. [Click 2] And the next agent starts ready: pick the toolbox, and the access is already approved."),
        "team": (["The six teams", "What each one owns"], {}, {}, "Six teams, one agent. Each owns part of the trust.",
                 "[Click 1] Before any product, here's who's in this with us. %s owns the decision. %s's team builds the agent. %s owns the data and the models. %s owns security. %s owns the quality bar. And %s sponsors it. [Click 2] Each one owns a piece of the trust, and you'll see each of them show up in an act this week." % (N.PF, N.BF, N.DF, N.SECF, N.QF, N.SPF))}
    CW_NOTES = {
        "fabric-report": [("Leaders already run the day on this number.", "Report on the certified %s semantic model, endorsed by %s." % (M["name"], M["owner"])),
                          ("Slicing filters the model live; nobody exports a thing.", "Slicers filter the model in place; no extract, no copy."),
                          ("The agent will ask this same model, so the numbers can't drift.", "Direct Lake reads the Delta tables in OneLake; the agent queries the same measures.")],
        "fabric-model": [("The tables stay where they live; nothing was copied to build this.", "Mirrored and shortcut tables from %s, joined in one star schema." % DP),
                         ("The business wrote down what '%s' means, once." % key_meas, "One DAX measure, reused by every report, data agent and Foundry agent."),
                         ("Each person sees only their part, and the numbers change to match.", "Row-level security roles filter rows by person; object-level security hides columns."),
                         ("No import copy and no nightly refresh to break.", "Direct Lake on OneLake; the model is certified and owned by %s." % M["owner"])],
        "fabric-ontology": [("The things %s already talks about, and how they connect." % CS, "Fabric IQ ontology: entities, relationships and properties in business terms."),
                            ("The meaning sits right on top of the governed data.", "Each entity is bound to OneLake tables or the semantic model; nothing is duplicated."),
                            ("Written once in plain terms, applied by every agent.", "Business rules live in the ontology, so agents and reports reason the same way.")],
        "onelake": [("Every source side by side, in one catalog.", "Mirrored catalogs, mirrored databases, shortcuts and lakehouses in the OneLake catalog."),
                    ("The data stays in your storage; the source keeps its rules.", "A mirrored catalog is metadata only; shortcuts copy nothing; mirrored databases replicate in near real time."),
                    ("Whoever reads it, the same permissions apply.", "Source permissions and OneLake security are enforced for every engine and agent.")],
        "fabric-agent": [("A data agent with plain instructions, on the certified model.", "Fabric data agent grounded on the %s model; it writes DAX against the model's measures." % M["name"]),
                         ("A plain question gets the governed number, with its query.", "The answer runs as %s, so row-level security still applies." % N.P),
                         ("Same question in Microsoft 365 Copilot, same number.", "Power BI answers in Microsoft 365 Copilot read the same certified model.")],
        "bplugin": [("Four IQs connected, each keeping its own permissions.", "Work IQ, Fabric IQ, Foundry IQ and Web IQ, each read as the person who asks."),
                    ("The team's playbook and the approval boundary, written once.", "Skills are versioned; every write action waits for %s's approval." % N.P),
                    ("Every assistant inherits the same context and governed tools.", "The Foundry Toolboxes sit inside the plugin as its tools, behind one MCP endpoint.")],
        "foundry-toolbox": [("Each tool says what it can read and what it can do.", "Read and write scopes per tool, set by the team that owns the system."),
                            ("It always acts as the person asking; writes wait for approval.", "On-behalf-of with the Entra Agent ID; approval shows the exact arguments."),
                            ("Change a tool without touching a single agent.", "Toolbox versions: promote, pin or roll back; agents keep the endpoint."),
                            ("Built once, reused by every agent.", "One Entra-authenticated MCP endpoint for Foundry, Copilot Studio and GitHub Copilot.")],
        "rewire": [("Each system is wired once, by the team that owns it.", "One sign-in, one policy and one audit trail for every call."),
                   ("The next agent starts with access already approved.", "New agents pick the toolbox; no new keys, no new connectors.")],
        "team": [("Six teams, one agent, each with a clear role.", "Business, Engineering, Data, Security, Quality and Risk, and an executive sponsor."),
                 ("Each owns a piece of the trust profile.", "Ownership maps to the acts: data in Act 2, quality in Act 3, controls in Act 4.")]}
    UI_SAY = {
        "landscape": "Every system you already run now ships agents: %s. Each one wants to reach into your data. [Click 1] So the real question is where you draw the trust boundary. [Click 2] Zoom into one agent and trust can break at every turn of its loop. [Click 3] Which is why we'll keep coming back to five questions." % oxford([p["name"] for p in land[:4]]),
        "meet": "Let me introduce the people and the work. %s, %s, owns this decision every day. [Click 1] The data lives in five places. [Click 2] And here's what's held them back: frozen pilots, shared keys, no proof of quality. [Click 3] What they want is simple: %s" % (N.PF, N.PR, (known["outcome"] or "a decision on time, with the policy cited.")),
        "decision": "Here's the one decision we'll follow all week: \"%s\" [Click 1] Take the trusted platform away and every step breaks. [Click 2] Which of these worries you most? Each card jumps to its act." % request,
        "act-exec": "",
        "build3d": "", "iq": "", "quality": "", "optimizer": "", "runtime": "", "retrieval": "",
        "profile": "This is the trust profile for the %s: eight answers, and each one is enforced where it lives, not written in a document." % N.AG,
        "finops": "Financial trust: every token accounted for. [Click 1] Plan, manage and optimize, on finance's own numbers: $0.31 a decision before the tune-up, $0.21 after.",
        "toolbox": "This is the Foundry Toolbox: every tool call passes the same five gates. [Click 1] Here's this story's own call, gate by gate. [Click 2] And versions let the team promote or roll back without redeploying agents.",
        "datapath": "The data path is practical, not a migration. Models today, OneLake next, one governed copy after that. [Click 1] Here's the recommended next step for %s." % C,
        "after": "Friday, 5:30. %s went from %s to %s, and every decision this week had its policy cited and a person's sign-off. [Click 1] And here's the full trust profile, complete." % (hero["label"], hero["before"], hero["after"]),
        "close": "Five questions decide whether an agent reaches production, and you saw each one answered on data that never moved. [Click 1] Here's how we'd start: one working session to align, prove one agent in a few weeks, then scale. [Click 2] And this is agent number one's charter.",
        "horizon": "Agents are becoming digital coworkers. [Click 1] Govern them like people: an identity, an owner, a boundary and an end date.",
        "deepdive": ""}
    DD_TITLE = {1: "Two identities on every call", 3: "Inside the agent", 4: "No passing quality bar, no release", 5: "Four intervention points, and the near miss", 6: "Governed like an employee", 7: "What the optimizer can change, and what it never can"}
    TITLE = {"landscape": "Every system you run now ships agents. Where do you draw the trust boundary?", "meet": story["meet"]["headline"], "decision": "One %s decision crosses every act" % it,
             "profile": "The trust profile, where each answer is enforced", "finops": "Every token accounted for: cost per outcome", "toolbox": "The Foundry Toolbox: every tool call, one control point",
             "datapath": "One governed copy for reports and agents", "after": "Friday: the outcome", "close": "Five questions answered. How we start.", "horizon": "Agents are becoming digital coworkers"}
    scenes, ids = [], set()

    def preset_of(x):
        return str(x).split(":")[0]

    def make_scene(kind, x, sec, secs, why="", area=None):
        sid = scene_id(kind, x, sec)
        if sid in ids:
            return None
        n = int(sec[3:]) if sec.startswith("act") else None
        chap = "week" if n else ("opening" if sec == "opening" else "close")
        if kind == "master":
            s = index.get(int(x)) or {}
            sc = {"id": sid, "preset": "master", "slide": int(x), "section": sec, "chapter": chap, "title": s.get("title", ""), "secs": secs, "caption": ""}
            if n:
                sc["act"] = n
        else:
            p = preset_of(x)
            sc = {"id": sid, "preset": p, "section": sec, "chapter": chap, "secs": secs}
            if n:
                sc["act"] = n
            if p == "deepdive":
                t = int(str(x).split(":")[1])
                sc.update({"tab": t, "chapter": "behind", "title": DD_TITLE.get(t, "Deep dive")})
            elif p == "act":
                a = A[n]
                sc.update({"title": a["title"], "caption": a["caption"]["now"], "say": act_say(n), "kp": [a["promise"], a["proof"]["value"] + ": " + a["proof"]["label"]], "dq": [a["question"]],
                           "p": {"biz": {"f": "The new experience", "say": act_say(n), "pos": a["now"]["value"], "kp": [a["promise"]], "dq": [a["question"]]},
                                 "tech": {"f": "The trusted flow", "say": act_say(n, True), "pos": a["techAnswer"], "kp": [techsay[n].split(";")[0]], "dq": ["Which parts of this would you want to prove in your own tenant first?"]}}})
            elif p == "act-exec":
                a = A[n]
                sc.update({"title": a["exec"]["headline"], "caption": a["exec"]["support"], "say": "%s [Click 1] %s [Click 2] %s [Click 3] %s" % (a["exec"]["before"], a["exec"]["headline"], a["exec"]["support"], a["exec"]["proof"]["value"] + ": " + a["exec"]["proof"]["label"] + ".")})
            elif p in CW_STEPS:
                st, bf, nw, title, say = CW_STEPS[p]
                notes = CW_NOTES.get(p, [])
                sc.update({"title": title, "steps": st, "say": say, "caption": nw.get("headline", ""), "kp": [x[0] for x in notes] or ([nw.get("headline", "")] if nw else []), "dq": []})
                if notes:
                    sc["stepNotes"] = [{"biz": x[0], "tech": x[1]} for x in notes]
                    sc["p"] = {"biz": {"kp": [x[0] for x in notes]}, "tech": {"kp": [x[1] for x in notes]}}
                if bf:
                    sc["before"] = bf
                if nw:
                    sc["now"] = nw
                if p == "team":
                    sc["owns"] = {"user": {"act": 2, "text": "Makes the %s decision every day, with the agent's help" % it}, "data": {"act": 2, "text": "Owns the %s model and what each role may see" % M["name"]},
                                  "builder": {"act": 1, "text": "Builds and ships the agent in the team's own code"}, "security": {"act": 4, "text": "Sets the guardrails and watches every agent at run time"},
                                  "quality": {"act": 3, "text": "Writes down what good means, and holds the release to it"}, "sponsor": {"act": 5, "text": "Answers for the agent and owns its budget"}}
            else:
                sc.update({"title": TITLE.get(p, ""), "say": UI_SAY.get(p, "")})
                if p in ("landscape", "meet", "decision"):
                    sc["chapter"] = "opening"
                if p in ("after", "close"):
                    sc["chapter"] = "after" if p == "after" else "close"
            if p in ("fabric-report", "fabric-model", "fabric-ontology", "onelake", "fabric-agent"):
                sc["dq"] = ["Which certified semantic models would you want every agent to use first?"]
                sc["ifAsked"] = [{"q": "Do we have to move our data into Fabric?", "a": "No. Mirrored catalogs and shortcuts read it where it lives; the source keeps its own rules."}]
                if "databricks" in DP.lower():
                    sc["ifAsked"].append({"q": "What about Databricks Genie?", "a": "Keep it. It joins the Toolbox as a governed tool, and Unity Catalog still decides every read."})
            if p in ("bplugin", "foundry-toolbox", "rewire"):
                sc["dq"] = ["How many teams wire their own connections to the same systems today?"]
                sc["ifAsked"] = [{"q": "Is the Toolbox an API gateway?", "a": "It works with Azure AI Gateway and API Management. The gateway governs traffic; the Toolbox makes governed tools reusable by every agent, with identity and approvals built in."}]
        sc["secs"] = secs
        if area or weights.get(sec) == "focus":
            sc["focus"] = True
        if why:
            sc["why"] = why
        ids.add(sid)
        scenes.append(sc)
        return sc

    run_ids = []
    for it2 in sb["items"]:
        sc = make_scene(it2["kind"], it2["x"], it2["section"], it2["secs"], it2.get("why", ""), it2.get("area"))
        if sc:
            run_ids.append(sc["id"])
    # focus narration: preview at the start, a pointer into each focus section, a recap at the close
    first_sc = next((s for s in scenes if s["id"] == run_ids[0]), None) if run_ids else None
    if first_sc is not None:
        first_sc["sayLead"] = "Thanks for the time today. From what you told us, we'll spend most of our time on %s. We'll keep the rest short, so stop me anywhere." % (focus_txt or "the parts that matter most to you")
    by_id = {s["id"]: s for s in scenes}
    order_secs = []
    for sid in run_ids:
        s = by_id[sid]["section"]
        if not order_secs or order_secs[-1] != s:
            order_secs.append(s)
    for i, s in enumerate(order_secs):
        in_sec = [sid for sid in run_ids if by_id[sid]["section"] == s]
        if weights.get(s) != "skip" and s in fa_by_sec:
            by_id[in_sec[0]]["sayLead"] = (by_id[in_sec[0]].get("sayLead", "") + " This is one of the areas you asked us to go deep on: %s. So we'll slow down here." % oxford(fa_by_sec[s])).strip()
        if i + 1 < len(order_secs):
            nx = order_secs[i + 1]
            t = "Last, what this week added up to, and how we'd start." if nx == "close" else "Next, %s." % secname[nx].split("\u00b7")[-1].strip().lower()
            if nx in fa_by_sec:
                t = "Next is one of the parts you asked about: %s." % oxford(fa_by_sec[nx])
            by_id[in_sec[-1]]["transition"] = t
    close_first = next((by_id[sid] for sid in run_ids if by_id[sid]["section"] == "close"), None)
    if close_first is not None and focus_txt:
        close_first["sayLead"] = "Let's bring it back to what you asked for. We spent most of our time on %s, and you saw each one working on your own data and decision." % focus_txt
    # the library: every act, every curated scene and each act's short version stay available in Organize Run
    for n in range(1, 8):
        make_scene("ui", "act", "act%d" % n, int(cat["secs"]["act"]))
        make_scene("ui", "act-exec", "act%d" % n, int(cat["secs"]["act-exec"]))
    for p, sec in (("team", "opening"), ("landscape", "opening"), ("meet", "opening"), ("decision", "opening"), ("fabric-report", "act2"), ("fabric-model", "act2"), ("fabric-ontology", "act2"), ("onelake", "act2"), ("fabric-agent", "act2"),
                   ("bplugin", "act2"), ("rewire", "act2"), ("foundry-toolbox", "act2"), ("retrieval", "act2"), ("toolbox", "act2"), ("datapath", "act2"), ("quality", "act3"), ("deepdive:4", "act3"), ("deepdive:5", "act4"),
                   ("profile", "act5"), ("optimizer", "act6"), ("runtime", "act7"), ("finops", "act7"), ("deepdive:6", "act7"), ("deepdive:1", "act2"), ("after", "close"), ("close", "close")):
        make_scene("ui", p, sec, int(cat["secs"].get(p.split(":")[0], 70)))
    runs = {"biz": run_ids[:]}
    tech = run_ids[:]
    for s in SECTION_KEYS:
        if weights.get(s) == "focus" and cat["techDeepDive"].get(s):
            dd = scene_id("ui", cat["techDeepDive"][s], s)
            make_scene("ui", cat["techDeepDive"][s], s, int(cat["secs"].get(cat["techDeepDive"][s].split(":")[0], 70)))
            if dd not in tech:
                last = max([i for i, sid in enumerate(tech) if by_id.get(sid, {}).get("section") == s] or [len(tech) - 1])
                tech.insert(last + 1, dd)
                by_id = {x["id"]: x for x in scenes}
    runs["tech"] = tech
    ex_ids = [sid for sid in run_ids if by_id[sid]["section"] == "opening"][:3]
    ex_ids += ["e%d" % n for n in range(1, 8) if weights.get("act%d" % n) != "skip"]
    ex_ids += [sid for sid in run_ids if by_id[sid]["section"] == "close"][-2:]
    runs["exec"] = [x for x in ex_ids if x in by_id]
    runs["focus"] = [sid for sid in run_ids if by_id[sid].get("focus") or by_id[sid]["section"] in ("opening", "close")]
    wt = {"label": "Curated walkthrough \u00b7 " + C, "scenes": scenes, "runs": runs,
          "focus": {"sections": weights, "focusAreas": focus, "focusNames": [fa_names[f] for f in focus], "minutes": sb["minutes"], "budget": sb["budgetMinutes"], "audience": sb["audience"]},
          "narrative": {"key": known["lead"] or "dual", "name": {"dbx": "Databricks customer", "fab": "Fabric customer"}.get(known["lead"], "Data platform customer"), "lead": known["leadLine"] or "Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives."}}
    meta["useCase"] = {"id": UC["id"], "title": UC["title"], "decision": UC["decision"], "item": UC["item"], "request": request, "mode": UC["actions"]["mode"], "domain": UC.get("domain", ""),
                       "prohibited": UC["actions"]["prohibited"], "signOff": UC["actions"]["signOff"], "pack": known["pack"], "packFits": UC["packFits"],
                       "offTopic": off_topic, "endorsement": UC["endorsement"] or "Sample data"}
    spec = {"meta": meta, "story": story, "experience": exp, "demo": demo, "fabric": fabric, "plugin": plugin, "rewire": rewire, "walkthrough": wt,
            "curation": {"excludeVendors": exclude_list(known, ans), "platforms": known["platforms"], "pack": known["pack"], "dataPlatform": dp}}
    if UC["actions"]["mode"] == "draft":
        spec = draft_only(spec, UC["actions"])
    if not UC["endorsement"]:
        spec = decertify(spec)
    return pronouns(spec, N.P)


VENDOR_WORDS = (r"(?i)^(?:snowflake|aws|amazon|google|google cloud|gcp|salesforce|servicenow|oracle|sap|databricks|azure databricks|workday|epic|openai|anthropic|"
                r"mulesoft|tableau|informatica|teradata|cloudera)\b")


def exclude_list(known, ans):
    """Vendors kept off this walkthrough: the brief's exclusions plus the vendor names in the seller's avoid list."""
    out = list(known["exclude"] or [])
    for a in ans.get("avoid") or []:
        if isinstance(a, str) and re.match(VENDOR_WORDS, a.strip()) and a.strip().lower() not in [x.lower() for x in out]:
            out.append(a.strip())
    return out


def decision_clause(decision):
    """'Decide whether ...' reads as 'to decide whether ...' after 'needs'; a question reads as 'a clear answer to ...'."""
    d = _clean_phrase(str(decision or "")).rstrip(".")
    if not d:
        return "a decision on time"
    if d.endswith("?"):
        return "a clear answer, every day, to \u201c%s\u201d" % d
    if re.match(r"(?i)^" + _VERB0 + r"\b|^(?:approve|reject|redline|pick|plan|prepare|resolve|send|decide)\b", d):
        return "to " + d[0].lower() + d[1:]
    return d[0].lower() + d[1:]


# a simulated Power BI model is sample data: never "certified" unless the brief says the customer's own model is
_DECERT = [(r"\bOne certified number\b", "One governed number"), (r"\bThe certified KPIs\b", "The KPIs leaders watch"),
           (r"\b(on|Built on|from) the certified model\b", r"\1 the semantic model"), (r"\bthe model is certified and owned by\b", "the model is owned by"),
           (r",\s*certified by ([^.,;]+)", r", owned by \1"), (r"\bcertified by\b", "owned by"), (r"\bDirect Lake on OneLake, certified\b", "Direct Lake on OneLake"),
           (r"^Certified\. ", "Sample model. "), (r"^Certified$", "Sample"), (r"\bthe certified '", "the '"),
           (r"\b[Cc]ertified (?=(?:[\w'&-]+ ){0,6}?(?:semantic )?(?:models?|reports?|measures?|numbers?|KPIs|data|definitions?)\b)", "")]


def _map_strings(o, fn):
    if isinstance(o, dict):
        return {k: _map_strings(v, fn) for k, v in o.items()}
    if isinstance(o, list):
        return [_map_strings(v, fn) for v in o]
    return fn(o) if isinstance(o, str) else o


def decertify(spec):
    def fn(s):
        for a, b in _DECERT:
            s = re.sub(a, b, s)
        return s
    return _map_strings(spec, fn)


# the approved boundary is draft only (read-only): the agent drafts and cites, the person signs off, nothing is written to a record
_DRAFT = [(r"Nothing is written until you approve\.", "It can't approve a record or change anything; the sign-off is yours."),
          (r"\b([Nn])othing is written until (\w+) approves\b", r"\1othing is filed until \2 signs off, and the agent never writes to a record"),
          (r"\bEvery write still waits for a person\.", "The agent never writes to a record; it drafts, and a person signs off."),
          (r"\b([Ee])very write waits for a person\b", r"\1very draft waits for a person's sign-off"),
          (r"\bevery write action waits for (\w+)'s approval\b", r"the agent drafts and \1 signs off; it never writes to a record"),
          (r"\bEvery write waits for (\w+) or a delegate\b", r"Every draft waits for \1 or a delegate to sign off"),
          (r"\ba write approved by (\w+)\b", r"a draft signed off by \1"), (r"\bThe write waited for\b", "The draft waited for"),
          (r"\bThe write on (\S+) happened only after (\w+) approved it\b", r"The brief on \1 was filed only after \2 signed it off"),
          (r"\bDone: (\S+) is recorded in (.+?) under your name\.", r"Done: the brief for \1 is filed under your name. The agent changed nothing in \2."),
          (r"^Recorded under ", "Signed off by "), (r"^Recorded$", "Filed after sign-off"),
          (r"\bWrote the decision only after (\w+) approved it, under (?:her|his|their) own name\.", r"Filed the brief only after \1 signed it off; no record was changed."),
          (r"\bwrites to ([\w &-]+), only after a person approves\b", r"drafts only, filed after a person signs off; nothing is written to \1"),
          (r"\brequire-approval on every write\b", "require-approval on every draft it files, and no write tools"),
          (r"\bWrite: two approved actions, each with a person's approval\.", "Write: none. It drafts two documents, each filed only after a person signs off."),
          (r"\btwo that write with approval\b", "two that draft for sign-off"), (r"\bChanges approved by a person\b", "Drafts signed off by a person"),
          (r"\bFour guards, every write approved\b", "Four guards, every draft signed off"), (r"\bwritten to only after a person approves\b", "never written to by the agent"),
          (r"^Approve: ", "Sign off: "), (r"\bShe approves, and it's recorded under her name\b", "She signs it off, and the brief is filed under her name; no record changed"),
          (r"^Approved\.$", "Signed off.")]


def draft_only(spec, actions):
    def fn(s):
        for a, b in _DRAFT:
            s = re.sub(a, b, s)
        return s
    spec = _map_strings(spec, fn)
    for p in arr_(obj_(obj_(obj_(spec.get("experience")).get("acts")).get("4")).get("panes")):
        for t in arr_(obj_(p).get("turns")):
            c = obj_(obj_(t).get("card"))
            if c.get("type") == "approval" and c.get("actions") == ["Approve", "Edit", "Reject"]:
                c["actions"] = ["Sign off", "Edit", "Return"]
    if actions.get("prohibited"):
        ag = spec["meta"]["agent"]
        ag["purpose"] = ag["purpose"].rstrip(".") + ". It may not %s." % oxford(actions["prohibited"]).replace(" and ", " or ")
    return spec


def obj_(o):
    return o if isinstance(o, dict) else {}


def arr_(o):
    return o if isinstance(o, list) else []


FEMALE = set("maya elena claire priya dana sarah emma olivia ava sophia isabella mia anna grace laura maria ana rosa jennifer lisa karen nancy rachel aisha fatima mei yuki hannah chloe zoe nina leah julia amelia ella lucy ruth linda susan patricia jessica amanda megan emily kate katherine elizabeth natalie samantha victoria rebecca michelle angela monica diana valerie ingrid freya astrid sofia camila lucia carmen isabel daniela gabriela mariana jasmine priyanka ananya deepa neha kavya sunita helen mary alice".split())
MALE = set("david marcus james john michael robert william thomas daniel matthew mark paul steven andrew joshua kevin brian george edward ryan jacob gary eric jonathan stephen justin scott brandon benjamin samuel frank gregory raymond alexander patrick jack dennis tyler aaron jose adam henry nathan douglas peter kyle walter ethan jeremy harold carl keith roger sean arthur austin noah lawrence jesse joe bryan dylan bruce gabriel alan juan logan wayne ralph roy randy vincent russell louis philip ravi raj arjun omar ahmed ali hiroshi kenji wei liam lucas mateo diego carlos luis miguel ivan erik lars hans tom".split())


def pronouns(spec, person_first):
    f = str(person_first).lower()
    if f in FEMALE:
        return spec
    he = f in MALE
    # "her" as an object (acting for her.) becomes him/them; as a possessive (her question) his/their
    obj_her = r"\bher\b(?=\s*[.,;:!?)\\]|\s+(?:and|in|on|to|with|at|for|as(?!-)|from|before|after|again|today|now|first|back|too)\b)"
    rep = [(r"\bShe\b", "He" if he else "They"), (r"\bshe\b", "he" if he else "they"), (r"\bherself\b", "himself" if he else "themselves"), (obj_her, "him" if he else "them"),
           (r"\bher\b", "his" if he else "their"), (r"\bHer\b", "His" if he else "Their")]
    s = json.dumps(spec, ensure_ascii=False)
    for a, b in rep:
        s = re.sub(a, b, s)
    if not he:
        irregular = {"has": "have", "is": "are", "was": "were", "does": "do", "goes": "go", "tries": "try", "isn't": "aren't", "wasn't": "weren't", "doesn't": "don't"}
        verbs = r"gets|sees|asks|has|is|was|does|goes|tries|approves|decides|needs|wants|makes|owns|signs|opens|reads|knows|keeps|takes|runs|sponsors|answers|acts|works|checks|says|uses|picks|stays|holds|leads|starts|finds|moves|isn't|wasn't|doesn't"
        s = re.sub(r"\b([Tt]hey) (%s)\b" % verbs, lambda m: m.group(1) + " " + irregular.get(m.group(2), m.group(2)[:-1] if m.group(2).endswith("s") else m.group(2)), s)
        s = re.sub(r"\b([Tt]hey)'s\b", r"\1're", s)
    return json.loads(s)


# ---------------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Trusted Agents curated walkthrough: intent interview, storyboard and spec scaffold", allow_abbrev=False)
    ap.add_argument("--brief", help="engagement-brief.json from trusted-agents-discovery-prep")
    ap.add_argument("--context", action="append", help="meeting recap, chat, email or RFP (text, markdown or JSON); repeatable")
    ap.add_argument("--answers", help="answers.json from the intent interview")
    ap.add_argument("--audience", help="exec, business or technical")
    ap.add_argument("--minutes", type=int, help="time budget in minutes")
    ap.add_argument("--focus", help="focus areas, comma separated (fabric, iq, toolbox, identity, quality, guardrails, m365, github, agent365, coexist)")
    ap.add_argument("--sections", help="section weights, e.g. act4=focus,act6=skip (focus, include, brief, skip)")
    ap.add_argument("--questions", action="store_true", help="write intent.json and intent-questions.md")
    ap.add_argument("--storyboard", action="store_true", help="write storyboard.json and storyboard.md")
    ap.add_argument("--spec-from-brief", action="store_true", help="write spec.json (implies --storyboard)")
    ap.add_argument("--out", help="where --spec-from-brief writes the spec (default: <out-dir>/spec.json)")
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    kit = load_kit()
    cat = kit.get("curation")
    if not cat:
        raise SystemExit("assets/kit.json has no curation catalog")
    brief = demojibake(load_json(a.brief)) if a.brief and os.path.isfile(a.brief) else {}
    known = gather(brief, read_context(a.context))
    os.makedirs(a.out_dir, exist_ok=True)
    out = {"customer": known["customer"], "pack": known["pack"], "written": []}
    if a.questions:
        q = build_questions(known, cat, default_answers(known, cat))
        save_json(os.path.join(a.out_dir, "intent.json"), q)
        save_text(os.path.join(a.out_dir, "intent-questions.md"), questions_md(q))
        out["written"] += ["intent.json", "intent-questions.md"]
        out["firstQuestion"] = q["groups"][0]["id"]
        out["defaults"] = {"audience": q["defaults"]["audience"], "minutes": q["defaults"]["minutes"], "focusAreas": q["defaults"]["focusAreas"], "sections": q["defaults"]["sections"]}
    if a.storyboard or a.spec_from_brief:
        ans = parse_answers(a, known, cat)
        if ans.get("outcome"):
            known["outcome"] = str(ans["outcome"])
        refresh_uc(known, ans)
        sb = storyboard(known, ans, cat, load_index())
        save_json(os.path.join(a.out_dir, "storyboard.json"), sb)
        save_text(os.path.join(a.out_dir, "storyboard.md"), storyboard_md(sb, cat))
        out["written"] += ["storyboard.json", "storyboard.md"]
        out["storyboard"] = {"items": len(sb["items"]), "minutes": sb["totalMinutes"], "budget": sb["budgetMinutes"], "fits": sb["fits"], "pace": sb["pace"], "fit": sb["fit"],
                             "sections": sb["sections"], "minutesBySection": sb["minutes"], "useCase": sb["useCase"], "voicePlan": sb["voicePlan"]}
        if not sb["fits"]:
            out["warnings"] = ["the run is %.1f minutes against a %d-minute budget even at a 75%% pace with each focus area on its first scene: drop a "
                               "focus area or set a section to Brief or Skip, then rerun" % (sb["totalMinutes"], sb["budgetMinutes"])]
        if a.spec_from_brief:
            spec = make_spec(known, ans, sb, cat, load_index(), kit)
            sp = a.out or os.path.join(a.out_dir, "spec.json")
            save_json(sp, spec)
            out["written"].append(os.path.relpath(sp, a.out_dir) if a.out else "spec.json")
            out["scenes"] = len(spec["walkthrough"]["scenes"])
            drift = use_case_drift(spec)
            if drift:
                out["errors"] = drift
    print(json.dumps(out, indent=1, ensure_ascii=False))
    if out.get("errors"):
        sys.exit(2)


def use_case_drift(spec):
    """The same rule tacw_render.py enforces: the question, the decision and the proof stay on the approved use case."""
    uc = (spec.get("meta") or {}).get("useCase") or {}
    item_words = {w for w in re.findall(r"[a-z][a-z-]{2,}", str(uc.get("item", "")).lower())}
    errs = []
    st = spec.get("story") or {}
    for where, txt in (("story.question", st.get("question")), ("story.decision.request", (st.get("decision") or {}).get("request"))):
        words = {w for w in re.findall(r"[a-z][a-z-]{2,}", str(txt or "").lower())} | {_singular(w) for w in re.findall(r"[a-z][a-z-]{2,}", str(txt or "").lower())}
        if txt and item_words and not (words & item_words):
            errs.append("%s ('%s') is not about the approved use case's %s" % (where, str(txt)[:80], uc.get("item")))
    blob = json.dumps({k: spec.get(k) for k in ("story", "experience", "demo", "fabric", "plugin")}, ensure_ascii=False)
    for w in uc.get("offTopic") or []:
        m = re.search(r"\b" + re.escape(w) + r"s?\b", blob, re.I)
        if m:
            errs.append("the replaced industry story is still in the spec ('%s'); the use case is '%s'" % (m.group(0), uc.get("title")))
            break
    return errs


if __name__ == "__main__":
    main()






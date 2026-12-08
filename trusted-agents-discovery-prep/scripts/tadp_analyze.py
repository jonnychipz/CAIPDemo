#!/usr/bin/env python3
"""Trusted Agents Discovery & Prep Analyzer (Skill 1: trusted-agents-discovery-prep).

Pure Python stdlib analyzer that reads an account/context input JSON (assembled by the
orchestrator from Work IQ meetings/chats/emails/docs, MSX opportunities, and optional
Propensity ACR / M365 Copilot / Power BI usage signals) and deterministically computes:

  1. analysis.json              — Full Propensity fit read, growth lenses, estate tiles,
                                  platform coexistence map, commercials, IP plays, MSX tagging
  2. gaps-and-questions.json    — Missing signals, assumptions to verify, the usage clarifying
                                  questions, and concise validation questions + 4 candidate use cases
  3. engagement-brief.json      — Canonical v2.0-vnext handoff contract consumed by
                                  trusted-agents-3d-experience, trusted-agents-curated-walkthrough
                                  and trusted-agents-workshop-builder (with the optional
                                  walkthrough intent block that pre-fills the curated walkthrough,
                                  the additive usageRead block, and the framework v2 positioning:
                                  archetype play, lead layers, first agent, commercial motion, call log)

Learn first, ask what the data cannot tell you, then position: every usage signal in
propensity-framework.json (usageSignals) is read into usageRead with its meaning and positioning
implication; absent or ambiguous signals get their clarifying question; positioningPlaybook then
supplies the play for the account's archetype, front-door scale and Databricks band.

Gracefully handles missing ACR/usage telemetry (e.g., meeting-notes-only input) without
ever fabricating dollar amounts, seat counts, or growth percentages.

Usage:
  python -B scripts/tadp_analyze.py --input path/to/input.json --out-dir path/to/out \\
      [--pick uc-1] [--industry health] [--cut exec] [--confirmed]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"

VALID_ORG_TAGS = ("Business", "Engineering", "Data", "Security", "Quality & Risk", "Executive")
VALID_CUTS = ("exec", "business", "data", "security", "tech", "full")
TA_SALES_PROGRAM = "AI Apps GBB | Trusted Agents"

ACTS_META = [
    (1, "BUILD", "Build your way"),
    (2, "BUILD", "Data where it lives"),
    (3, "BUILD", "Proven quality"),
    (4, "GOVERN", "Enforced controls"),
    (5, "GOVERN", "Trust profile & publishing"),
    (6, "OPTIMIZE", "Optimize loop"),
    (7, "OPERATE", "Run-time governance & FinOps"),
]

# Major vendor catalog for platform detection and slide/demo exclusions
PLATFORM_PATTERNS = [
    ("Azure Databricks", "databricks", r"\bdatabricks\b|unity catalog|\bgenie\b|agent bricks"),
    ("Microsoft Fabric", "fabric", r"\bfabric\b|\bonelake\b|direct lake|fabric iq"),
    ("Power BI", "powerbi", r"power\s*bi|\bpbi\b|semantic model"),
    ("Microsoft 365 Copilot", "m365", r"m365 copilot|microsoft 365 copilot|\bcopilot\b|teams"),
    ("Microsoft Foundry", "foundry", r"\bfoundry\b|azure openai|azure ai search|hosted agent|gpt-5|gpt-6"),
    ("GitHub", "github", r"\bgithub\b|github copilot"),
    ("Copilot Studio", "copilot-studio", r"copilot studio"),
    ("Snowflake", "snowflake", r"\bsnowflake\b|\bcortex\b"),
    ("Salesforce", "salesforce", r"\bsalesforce\b|agentforce"),
    ("ServiceNow", "servicenow", r"\bservicenow\b"),
    ("SAP", "sap", r"\bsap\b|joule|s/4hana"),
    ("Workday", "workday", r"\bworkday\b"),
    ("Epic", "epic", r"\bepic\b|\bfhir\b|ehr"),
    ("AWS", "aws", r"\baws\b|\bbedrock\b|agentcore|sagemaker"),
    ("Google Cloud", "google", r"google cloud|\bgcp\b|\bvertex\b|\bgemini\b"),
]

EXCLUDABLE_VENDORS = [
    ("Databricks", "databricks"),
    ("Snowflake", "snowflake"),
    ("Salesforce", "salesforce"),
    ("ServiceNow", "servicenow"),
    ("SAP", "sap"),
    ("Workday", "workday"),
    ("AWS", "aws"),
    ("Google Cloud", "google"),
    ("Epic", "epic"),
]

INDUSTRY_LEXICON = {
    "health": {
        "label": "Healthcare",
        "who": "patient and member",
        "metric": "a care gap or discharge delay",
        "sensitive": "PHI",
        "reg": "Regulated clinical data (PHI and member records)",
        "models": "executives and clinical leaders",
        "ownerDept": "Clinical Operations & AI Platform CoE",
        "defaultStakeholders": [
            ("person", "Maya Patel", "VP of Clinical Operations", "Business"),
            ("builder", "David Chen", "Head of AI Platform Engineering", "Engineering"),
            ("dataLead", "Elena Morales", "Chief Data Officer", "Data"),
            ("ciso", "Marcus Vance", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Dr. Priya Nair", "Director of Clinical Quality & Risk", "Quality & Risk"),
            ("sponsor", "Claire Bennett", "Chief Information Officer", "Executive"),
        ],
    },
    "energy": {
        "label": "Energy & Utilities",
        "who": "field and operational",
        "metric": "grid reliability or asset uptime",
        "sensitive": "OT/control-network details",
        "reg": "Critical operational data (OT network topology, crew safety, and compliance logs)",
        "models": "grid operations and asset leaders",
        "ownerDept": "Grid Operations & Enterprise AI CoE",
        "defaultStakeholders": [
            ("person", "Jordan Alvarez", "VP of Grid & Field Operations", "Business"),
            ("builder", "Priya Subramanian", "Principal AI Platform Architect", "Engineering"),
            ("dataLead", "Hannah Brooks", "VP of Enterprise Data", "Data"),
            ("ciso", "Devon Carter", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Liam O'Connor", "Director of Safety & Regulatory Compliance", "Quality & Risk"),
            ("sponsor", "Rachel Kim", "Chief Information Officer", "Executive"),
        ],
    },
    "financial": {
        "label": "Financial Services",
        "who": "client and account",
        "metric": "a credit, underwriting, or risk decision",
        "sensitive": "PII and non-public financial data",
        "reg": "Regulated financial data (client PII, MNPI, and model-risk records)",
        "models": "risk, underwriting, and finance leaders",
        "ownerDept": "Risk Operations & AI Platform CoE",
        "defaultStakeholders": [
            ("person", "Nadia Hassan", "Managing Director, Commercial Operations", "Business"),
            ("builder", "Ethan Park", "Head of AI Engineering", "Engineering"),
            ("dataLead", "Sofia Lindholm", "Chief Data Officer", "Data"),
            ("ciso", "Gregory Shaw", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Alicia Gomez", "Head of Model Risk & Compliance", "Quality & Risk"),
            ("sponsor", "Thomas Grant", "Chief Information Officer", "Executive"),
        ],
    },
    "manufacturing": {
        "label": "Manufacturing",
        "who": "plant and supplier",
        "metric": "line uptime or supplier on-time delivery",
        "sensitive": "proprietary BOM and supplier pricing data",
        "reg": "Sensitive IP and supply-chain data (designs, pricing, and quality records)",
        "models": "plant and supply-chain leaders",
        "ownerDept": "Supply Chain & Manufacturing AI CoE",
        "defaultStakeholders": [
            ("person", "Carlos Mendez", "VP of Supply Chain Operations", "Business"),
            ("builder", "Meera Krishnan", "Lead AI Platform Engineer", "Engineering"),
            ("dataLead", "Daniel Novak", "VP of Enterprise Data & Analytics", "Data"),
            ("ciso", "Karen Wallace", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Owen Reid", "Director of Quality Assurance", "Quality & Risk"),
            ("sponsor", "Laura Bennett", "Chief Information Officer", "Executive"),
        ],
    },
    "retail": {
        "label": "Retail & Consumer",
        "who": "customer and loyalty member",
        "metric": "inventory sell-through or margin",
        "sensitive": "customer PII and pricing strategy",
        "reg": "Customer PII, payment metadata, and merchandising margin records",
        "models": "merchandising and store operations leaders",
        "ownerDept": "Merchandising & Digital AI CoE",
        "defaultStakeholders": [
            ("person", "Chloe Martin", "VP of Merchandising Operations", "Business"),
            ("builder", "Arjun Mehta", "Head of AI Engineering", "Engineering"),
            ("dataLead", "Grace Liu", "VP of Data & Insights", "Data"),
            ("ciso", "Victor Reyes", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Tessa Ward", "Director of Risk & Privacy", "Quality & Risk"),
            ("sponsor", "Ben Harper", "Chief Information Officer", "Executive"),
        ],
    },
    "media": {
        "label": "Media & Telecom",
        "who": "subscriber and audience",
        "metric": "subscriber retention or ad yield",
        "sensitive": "subscriber PII and rights terms",
        "reg": "Subscriber PII and licensed content-rights records",
        "models": "commercial and audience leaders",
        "ownerDept": "Audience Operations & AI CoE",
        "defaultStakeholders": [
            ("person", "Amara Okafor", "VP of Audience & Commercial Ops", "Business"),
            ("builder", "Lucas Rivera", "Principal AI Architect", "Engineering"),
            ("dataLead", "Maya Lin", "Chief Data Officer", "Data"),
            ("ciso", "Nathan Cole", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Erin Foster", "Director of Rights & Compliance", "Quality & Risk"),
            ("sponsor", "Sarah Jenkins", "Chief Information Officer", "Executive"),
        ],
    },
    "generic": {
        "label": "Enterprise",
        "who": "customer and employee",
        "metric": "the core KPI leadership tracks",
        "sensitive": "sensitive customer and employee data",
        "reg": "Sensitive enterprise records (customer PII, contracts, and financials)",
        "models": "business and operations leaders",
        "ownerDept": "Enterprise Operations & AI Platform CoE",
        "defaultStakeholders": [
            ("person", "Alex Morgan", "VP of Enterprise Operations", "Business"),
            ("builder", "Samira Patel", "Head of AI Platform Engineering", "Engineering"),
            ("dataLead", "Jordan Taylor", "Chief Data Officer", "Data"),
            ("ciso", "Morgan Ellis", "Chief Information Security Officer", "Security"),
            ("qualityLead", "Casey Brooks", "Director of Risk & Quality Assurance", "Quality & Risk"),
            ("sponsor", "Jamie Quinn", "Chief Information Officer", "Executive"),
        ],
    },
}
INDUSTRY_LEXICON["public"] = dict(INDUSTRY_LEXICON["generic"], label="Public Sector")

# Industry-grounded starter use-case templates (enriched with account context, platforms & evidence)
USE_CASE_TEMPLATES = {
    "health": [
        {
            "key": "discharge",
            "keywords": r"discharge|readmission|care gap|inpatient|bed|clinical|epic",
            "title": "Discharge Readiness & Care-Gap Orchestrator",
            "agentName": "CareFlow Discharge Agent",
            "persona": "VP of Clinical Operations",
            "dailyDecision": "Confirm whether each complex inpatient is clinically, financially, and logistically clear for safe discharge today.",
            "businessOutcome": "Reduce complex discharge review time from 28 minutes to 4 minutes and lower avoidable 30-day readmissions.",
            "technicalOutcome": "Hosted agent on Microsoft Foundry with Entra Agent ID, user-delegated queries across lakehouse risk scores and EHR orders, PHI tool-response masking, and clinician sign-off in Teams.",
            "heroMetric": {"label": "Complex discharge review time", "before": "28 min", "after": "4 min"},
            "runSeconds": 44,
            "pluginSuffix": "Clinical Operations Plugin",
            "skills": ["discharge-readiness-brief", "care-gap-reconciler", "post-acute-capacity-check", "clinician-signoff-router"],
            "actsFocus": [1, 2, 4, 5],
            "valueMap": [
                {"pain": "Clinicians manually reconcile EHR notes, readmission risk scores, and post-acute eligibility across four systems.", "how": "Queries lakehouse risk models and policy stores under the clinician's Entra identity via Foundry Toolbox.", "act": "Act 2", "outcome": "Cited discharge brief in under a minute without moving PHI."},
                {"pain": "CISO froze earlier pilots due to shared credentials and unmasked PHI in tool responses.", "how": "Per-agent Entra Agent ID, prompt shields, and tool-response PHI redaction before model reasoning.", "act": "Act 4", "outcome": "Passes all five CISO trust questions before production."},
                {"pain": "Clinicians refuse another standalone portal.", "how": "Published once from Foundry to Microsoft 365 Copilot and Teams with human sign-off on every write.", "act": "Act 5", "outcome": "High daily adoption where clinical teams already collaborate."},
            ],
        },
        {
            "key": "prior-auth",
            "keywords": r"prior auth|payer|denial|claim|revenue cycle|formulary|coding",
            "title": "Prior Authorization & Payer Denial Resolution Agent",
            "agentName": "AuthGuard Payer Agent",
            "persona": "Director of Revenue Cycle Operations",
            "dailyDecision": "Assemble complete medical-necessity evidence packets and route borderline payer cases before submission deadlines.",
            "businessOutcome": "Cut prior-authorization packet turnaround from 48 hours to 3 hours and reduce avoidable initial denials.",
            "technicalOutcome": "Foundry IQ policy retrieval over payer clinical bulletins combined with Document Intelligence extraction, rubric evaluation gates, and auditable submission approvals.",
            "heroMetric": {"label": "Prior-auth packet turnaround", "before": "48 hrs", "after": "3 hrs"},
            "runSeconds": 48,
            "pluginSuffix": "Revenue Cycle Plugin",
            "skills": ["payer-criteria-matcher", "clinical-evidence-assembler", "denial-risk-scorer", "submission-approval-gate"],
            "actsFocus": [2, 3, 4, 6],
            "valueMap": [
                {"pain": "Payer policy PDFs change weekly and staff miss required clinical criteria.", "how": "Permission-aware Foundry IQ indexing paired with semantic claims history.", "act": "Act 2", "outcome": "Accurate, cited evidence checklists on first pass."},
                {"pain": "Unverified prompt edits silently degrade approval accuracy.", "how": "Golden evaluation dataset and clinical rubric enforced as a merge/release gate.", "act": "Act 3", "outcome": "Measurable accuracy bar maintained across model updates."},
                {"pain": "Token spend spikes unpredictably across high-volume denial queues.", "how": "Optimize loop benchmarks right-sized models and PTU reservations against the same quality bar.", "act": "Act 6", "outcome": "Predictable cost per resolved authorization."},
            ],
        },
        {
            "key": "supply-pharmacy",
            "keywords": r"pharmacy|supply|shortage|formulary|inventory|drug|vendor",
            "title": "Clinical Supply & Formulary Shortage Advisor",
            "agentName": "MedSupply Resilience Agent",
            "persona": "VP of Pharmacy & Clinical Supply Chain",
            "dailyDecision": "Approve therapeutic substitutions and redistribute critical stock across hospital sites before shortages disrupt care.",
            "businessOutcome": "Identify high-risk drug and supply stockouts 7 days earlier and cut emergency off-contract spend.",
            "technicalOutcome": "Multi-system Foundry Toolbox orchestrating ERP inventory, lakehouse demand forecasts, and clinical substitution protocols with approval gates for purchase orders.",
            "heroMetric": {"label": "Shortage mitigation lead time", "before": "18 hrs", "after": "7 days"},
            "runSeconds": 39,
            "pluginSuffix": "Pharmacy & Supply Plugin",
            "skills": ["shortage-impact-scanner", "therapeutic-substitute-lookup", "inter-site-transfer-planner", "po-approval-dispatcher"],
            "actsFocus": [2, 4, 5, 7],
            "valueMap": [
                {"pain": "Inventory, demand forecasts, and clinical guidelines live in disconnected silos.", "how": "OneLake semantic models and Foundry Toolbox unify ERP and forecast signals without ETL duplication.", "act": "Act 2", "outcome": "Single cross-site shortage picture in Copilot."},
                {"pain": "Automated purchase actions risk unapproved off-contract orders.", "how": "Write-tool human approval gate and egress policy outside agent code.", "act": "Act 4", "outcome": "Zero unapproved orders with full audit lineage."},
            ],
        },
        {
            "key": "governance-fleet",
            "keywords": r"ciso|governance|shadow|registry|audit|compliance|hipaa|security|token|cost",
            "title": "Clinical AI Fleet Governance & Compliance Triage Agent",
            "agentName": "TrustWatch Governance Agent",
            "persona": "Chief Information Security Officer",
            "dailyDecision": "Review newly discovered departmental agents, enforce Entra ownership/expiration, and quarantine risky tools across all channels.",
            "businessOutcome": "Eliminate unowned shadow clinical agents and cut security review cycle time from 6 weeks to 5 days.",
            "technicalOutcome": "Agent 365 enterprise registry paired with Entra Agent ID lifecycle policies, Conditional Access, Purview DLP, Defender runtime alerts, and Azure AI Gateway budget controls.",
            "heroMetric": {"label": "Agent security clearance cycle", "before": "6 wks", "after": "5 days"},
            "runSeconds": 36,
            "pluginSuffix": "AI Risk & Governance Plugin",
            "skills": ["shadow-agent-inventory", "five-question-scorecard", "tool-egress-auditor", "kill-switch-orchestrator"],
            "actsFocus": [1, 4, 5, 7],
            "valueMap": [
                {"pain": "Departmental pilots and local MCP tools proliferate without named sponsors or expiry.", "how": "Agent 365 registry binds every agent to an Entra Agent ID, owner, sponsor, and end date.", "act": "Act 7", "outcome": "Single inventory and one-click block across channels."},
                {"pain": "Security reviews stall because pilots lack standardized evidence.", "how": "Trust Profile surfaces eight enforced answers from Acts 1–7 automatically.", "act": "Act 5", "outcome": "Repeatable CISO sign-off path for every new agent."},
            ],
        },
    ],
    "energy": [
        {
            "key": "outage-grid",
            "keywords": r"grid|outage|substation|asset|reliability|storm|crew|dispatch",
            "title": "Grid Reliability & Crew Dispatch Readiness Agent",
            "agentName": "GridPulse Dispatch Agent",
            "persona": "VP of Grid & Field Operations",
            "dailyDecision": "Prioritize feeder maintenance and pre-stage field crews ahead of severe weather and transformer thermal alerts.",
            "businessOutcome": "Cut outage restoration planning time from 45 minutes to 6 minutes and improve SAIDI reliability scores.",
            "technicalOutcome": "Foundry hosted agent uniting lakehouse telemetry, GIS/OMS work orders, and safety procedures through governed Toolbox connectors with human dispatch approval.",
            "heroMetric": {"label": "Storm crew dispatch prep", "before": "45 min", "after": "6 min"},
            "runSeconds": 43,
            "pluginSuffix": "Grid Operations Plugin",
            "skills": ["feeder-risk-brief", "crew-qualification-check", "switching-safety-verifier", "dispatch-approval-card"],
            "actsFocus": [1, 2, 4, 5],
            "valueMap": [
                {"pain": "Dispatchers cross-check SCADA telemetry, asset health tables, and crew certifications manually.", "how": "Semantic models and Foundry Toolbox assemble one cited operational brief as the signed-in operator.", "act": "Act 2", "outcome": "Faster, auditable pre-staging decisions."},
                {"pain": "OT control-network details must never leak into prompts or unauthorized channels.", "how": "Tool-response guardrails strip restricted OT identifiers and require human approval on dispatch writes.", "act": "Act 4", "outcome": "Strict security posture for critical infrastructure."},
            ],
        },
        {
            "key": "turnaround",
            "keywords": r"maintenance|turnaround|refinery|plant|equipment|inspection|safety",
            "title": "Asset Integrity & Maintenance Turnaround Planner",
            "agentName": "AssetTrust Planner Agent",
            "persona": "Director of Reliability Engineering",
            "dailyDecision": "Validate inspection work packages, spare-part availability, and regulatory permits before releasing a maintenance window.",
            "businessOutcome": "Reduce unplanned maintenance delays by 30% and cut work-package preparation effort by 65%.",
            "technicalOutcome": "Foundry IQ over inspection SOPs combined with ERP parts data and rubric-evaluated engineering recommendations.",
            "heroMetric": {"label": "Work-package readiness review", "before": "3.5 hrs", "after": "25 min"},
            "runSeconds": 46,
            "pluginSuffix": "Asset Reliability Plugin",
            "skills": ["inspection-history-summary", "permit-compliance-check", "spares-leadtime-check", "turnaround-gate-brief"],
            "actsFocus": [2, 3, 4, 6],
            "valueMap": [
                {"pain": "Inspection logs and OEM manuals sit across SharePoint, ERP, and lakehouse silos.", "how": "Permission-aware Foundry IQ plus OneLake semantic models without duplicating data.", "act": "Act 2", "outcome": "Complete work packages with traceable citations."},
                {"pain": "Safety-critical recommendations need repeatable quality proof before adoption.", "how": "Domain rubric and golden test suite gate every prompt and model change.", "act": "Act 3", "outcome": "Auditable quality scores engineers trust."},
            ],
        },
        {
            "key": "trading-market",
            "keywords": r"trading|market|hedging|load|forecast|settlement|commercial|finance",
            "title": "Load Forecast & Commercial Settlement Advisor",
            "agentName": "MarketSense Advisory Agent",
            "persona": "VP of Commercial & Energy Supply",
            "dailyDecision": "Evaluate intraday load variance against hedge positions and policy limits before approving market rebalancing.",
            "businessOutcome": "Shorten morning market-readiness synthesis from 90 minutes to 12 minutes with full compliance auditability.",
            "technicalOutcome": "Multi-model Foundry agent with Entra OBO scoping to desk-level positions, strict policy checks, and Teams executive cards.",
            "heroMetric": {"label": "Morning market brief cycle", "before": "90 min", "after": "12 min"},
            "runSeconds": 41,
            "pluginSuffix": "Commercial Supply Plugin",
            "skills": ["load-variance-analyzer", "hedge-limit-checker", "settlement-anomaly-triage", "desk-signoff-card"],
            "actsFocus": [2, 3, 5, 6],
            "valueMap": [
                {"pain": "Commercial analysts reconcile spreadsheets and BI definitions under tight market cutoffs.", "how": "Answers directly from governed Power BI semantic models and Fabric IQ ontology.", "act": "Act 2", "outcome": "One agreed definition across trading and finance."},
            ],
        },
        {
            "key": "reg-governance",
            "keywords": r"nerc|cip|regulatory|ciso|governance|compliance|security|shadow",
            "title": "Critical Infrastructure AI Governance & Audit Agent",
            "agentName": "InfraGuard Control Agent",
            "persona": "Chief Information Security Officer",
            "dailyDecision": "Verify every active operational agent holds an approved Entra Agent ID, egress boundary, and current owner attestation.",
            "businessOutcome": "Achieve continuous audit readiness across all business-unit agents and eliminate unmanaged API keys.",
            "technicalOutcome": "Agent 365 control plane, Azure AI Gateway unified egress and spend limits, and Defender runtime monitoring.",
            "heroMetric": {"label": "Quarterly AI compliance audit prep", "before": "3 wks", "after": "2 days"},
            "runSeconds": 37,
            "pluginSuffix": "OT/IT AI Governance Plugin",
            "skills": ["agent-registry-audit", "egress-policy-checker", "credential-hygiene-scan", "risk-containment-switch"],
            "actsFocus": [1, 4, 5, 7],
            "valueMap": [
                {"pain": "Business units wire direct LLM keys bypassing spend and security checks.", "how": "Azure AI Gateway and Agent 365 enforce approved tools, budgets, and kill switches.", "act": "Act 7", "outcome": "Full fleet visibility and cost predictability."},
            ],
        },
    ],
    "financial": [
        {
            "key": "credit-underwriting",
            "keywords": r"credit|underwrit|loan|lending|commercial|memo|risk|portfolio",
            "title": "Commercial Credit & Underwriting Memo Orchestrator",
            "agentName": "CreditTrust Underwriting Agent",
            "persona": "Managing Director, Commercial Operations",
            "dailyDecision": "Synthesize borrower financials, covenant exceptions, and policy limits into a cited credit committee package.",
            "businessOutcome": "Reduce credit memo preparation from 6 hours to 45 minutes while strengthening first-line policy adherence.",
            "technicalOutcome": "Foundry hosted agent with Entra OBO ethical-wall enforcement, rubric-gated financial calculations, and human approval before CRM/LOS writeback.",
            "heroMetric": {"label": "Credit memo assembly time", "before": "6 hrs", "after": "45 min"},
            "runSeconds": 47,
            "pluginSuffix": "Commercial Credit Plugin",
            "skills": ["borrower-financial-brief", "covenant-exception-check", "policy-precedent-lookup", "committee-signoff-router"],
            "actsFocus": [1, 2, 3, 4],
            "valueMap": [
                {"pain": "Relationship managers reconcile lakehouse risk metrics, spread financials, and policy manuals manually.", "how": "Queries governed semantic models and Foundry IQ policies under the banker's exact access rights.", "act": "Act 2", "outcome": "Consistent numbers with full source citations."},
                {"pain": "Model risk committees reject agents without quantitative evaluation evidence.", "how": "Golden credit test set and business rubric block regressions before release.", "act": "Act 3", "outcome": "Audit-ready model governance artifacts."},
            ],
        },
        {
            "key": "kyc-aml",
            "keywords": r"kyc|aml|fraud|compliance|onboarding|sanction|alert|investigat",
            "title": "KYC / AML Alert Investigation & Case Narrative Agent",
            "agentName": "ClearCase Compliance Agent",
            "persona": "Head of Financial Crime Operations",
            "dailyDecision": "Correlate transaction anomalies, entity ownership graphs, and prior SAR narratives to recommend escalation or closure.",
            "businessOutcome": "Cut Level-2 alert triage time by 55% with consistent, regulator-ready investigation narratives.",
            "technicalOutcome": "Foundry Toolbox uniting Databricks/Fabric entity graphs with strict PII masking, indirect prompt-injection shields, and immutable OpenTelemetry audit traces.",
            "heroMetric": {"label": "L2 alert investigation time", "before": "52 min", "after": "22 min"},
            "runSeconds": 45,
            "pluginSuffix": "Financial Crime Plugin",
            "skills": ["entity-risk-dossier", "transaction-pattern-brief", "policy-citation-mapper", "case-escalation-gate"],
            "actsFocus": [2, 3, 4, 7],
            "valueMap": [
                {"pain": "Investigators pivot across five tools while adverse-media text poses prompt-injection risks.", "how": "Prompt shields and tool-response guardrails neutralize hidden instructions automatically.", "act": "Act 4", "outcome": "Safe external evidence ingestion with human sign-off."},
            ],
        },
        {
            "key": "advisor-prep",
            "keywords": r"wealth|advisor|client|crm|salesforce|portfolio|meeting|prep",
            "title": "Client Portfolio & Advisor Meeting Prep Agent",
            "agentName": "WealthIQ Prep Agent",
            "persona": "Head of Advisor Productivity",
            "dailyDecision": "Prepare a personalized, suitability-checked client review brief inside Microsoft 365 Copilot before every advisory call.",
            "businessOutcome": "Give advisors back 4 hours per week while enforcing suitability and approved-product guardrails on every brief.",
            "technicalOutcome": "Coexists with CRM agents as governed Toolbox tools, grounds in Power BI household semantic models, and publishes once to M365 Copilot and Teams.",
            "heroMetric": {"label": "Pre-meeting client prep time", "before": "40 min", "after": "5 min"},
            "runSeconds": 39,
            "pluginSuffix": "Wealth Advisory Plugin",
            "skills": ["household-performance-brief", "suitability-policy-check", "crm-interaction-digest", "followup-draft-approval"],
            "actsFocus": [2, 4, 5, 6],
            "valueMap": [
                {"pain": "Client holdings, CRM notes, and compliance guidance are fragmented.", "how": "Single Copilot front door backed by Foundry Toolbox and semantic models.", "act": "Act 5", "outcome": "Trusted decision support inside M365 Copilot."},
            ],
        },
        {
            "key": "mrm-governance",
            "keywords": r"ciso|mrm|model risk|governance|shadow|token|cost|finops",
            "title": "Enterprise AI Risk, Model Governance & FinOps Agent",
            "agentName": "RiskControl Fleet Agent",
            "persona": "Head of Model Risk & CISO",
            "dailyDecision": "Monitor every production and pilot agent across cloud and desktop, enforcing evaluation bars, spend caps, and retirement dates.",
            "businessOutcome": "Maintain 100% agent inventory ownership and reduce model inference cost per case by 30% without losing accuracy.",
            "technicalOutcome": "Agent 365 registry, Foundry Optimize cost/quality benchmarking, and Azure AI Gateway budget enforcement.",
            "heroMetric": {"label": "Model risk attestation cycle", "before": "5 wks", "after": "4 days"},
            "runSeconds": 38,
            "pluginSuffix": "Model Risk & FinOps Plugin",
            "skills": ["fleet-inventory-audit", "rubric-drift-monitor", "token-budget-enforcer", "agent-retirement-workflow"],
            "actsFocus": [3, 6, 7],
            "valueMap": [
                {"pain": "Multiple lines of business deploy agents with inconsistent testing and unbudgeted token spend.", "how": "Central Agent 365 control plane + continuous evaluation + FinOps budgets.", "act": "Act 7", "outcome": "Governed scale across every business unit."},
            ],
        },
    ],
    "generic": [
        {
            "key": "ops-decision",
            "keywords": r"operation|workflow|order|supply|service|customer|case|ticket|backlog",
            "title": "Cross-System Operations & Exception Resolution Agent",
            "agentName": "OpsTrust Resolution Agent",
            "persona": "VP of Enterprise Operations",
            "dailyDecision": "Triage high-value operational exceptions across ERP, lakehouse analytics, and policy documents and route approved fixes.",
            "businessOutcome": "Cut cross-system exception resolution time from 35 minutes to 5 minutes and reduce SLA breaches by 40%.",
            "technicalOutcome": "Hosted agent on Microsoft Foundry with Entra Agent ID, user-scoped Toolbox queries across semantic models and systems of record, and Teams human approval on writes.",
            "heroMetric": {"label": "Exception resolution time", "before": "35 min", "after": "5 min"},
            "runSeconds": 43,
            "pluginSuffix": "Operations Intelligence Plugin",
            "skills": ["exception-root-cause-brief", "policy-compliance-check", "impact-kpi-calculator", "remediation-approval-card"],
            "actsFocus": [1, 2, 4, 5],
            "valueMap": [
                {"pain": "Analysts spend half their day copying metrics and checking SOPs across four tools.", "how": "Queries existing semantic models and Foundry IQ policies as the signed-in user without duplicating data.", "act": "Act 2", "outcome": "Cited recommendation in under a minute."},
                {"pain": "Security blocks production because earlier pilots used shared service accounts.", "how": "Dedicated Entra Agent ID, prompt shields, and tool-response PII redaction.", "act": "Act 4", "outcome": "Meets CISO trust boundary from day one."},
            ],
        },
        {
            "key": "commercial-quote",
            "keywords": r"sales|quote|contract|pricing|revenue|account|margin|proposal|finance",
            "title": "Commercial Deal Desk & Margin Assurance Agent",
            "agentName": "MarginIQ Deal Agent",
            "persona": "VP of Commercial Finance",
            "dailyDecision": "Validate non-standard deal terms, historical margin benchmarks, and legal clauses before approving customer proposals.",
            "businessOutcome": "Shorten deal-desk turnaround from 2 days to 2 hours while safeguarding target gross margin.",
            "technicalOutcome": "Foundry IQ over contract playbooks paired with Power BI financial semantic models, rubric evaluation gates, and auditable approvals in Copilot.",
            "heroMetric": {"label": "Deal-desk review turnaround", "before": "48 hrs", "after": "2 hrs"},
            "runSeconds": 46,
            "pluginSuffix": "Commercial Finance Plugin",
            "skills": ["margin-benchmark-check", "contract-clause-scanner", "discount-policy-advisor", "deal-desk-signoff-card"],
            "actsFocus": [2, 3, 5, 6],
            "valueMap": [
                {"pain": "Finance and legal review contracts manually with inconsistent margin definitions.", "how": "Answers from the Power BI semantic models executives already trust.", "act": "Act 2", "outcome": "One source of financial truth inside Copilot."},
                {"pain": "Prompt changes risk silent policy regressions.", "how": "Golden evaluation suite and business rubric required before every release.", "act": "Act 3", "outcome": "Proven accuracy before and after launch."},
            ],
        },
        {
            "key": "engineering-support",
            "keywords": r"it|engineering|incident|servicenow|github|devops|support|platform|langgraph",
            "title": "Enterprise Incident Triage & Runbook Automation Agent",
            "agentName": "ServiceTrust Triage Agent",
            "persona": "Head of IT & Platform Operations",
            "dailyDecision": "Correlate incident telemetry, recent deployments, and approved runbooks to propose a safe, rollback-ready remediation.",
            "businessOutcome": "Reduce mean time to diagnose P1/P2 incidents by 45% without granting unattended production write access.",
            "technicalOutcome": "Runs team's chosen framework as a Foundry Hosted Agent with governed MCP tools, egress allowlists, and mandatory engineer approval for remediation writes.",
            "heroMetric": {"label": "Mean time to diagnose (P1/P2)", "before": "64 min", "after": "28 min"},
            "runSeconds": 41,
            "pluginSuffix": "IT & Platform Ops Plugin",
            "skills": ["incident-context-correlator", "change-blast-radius-check", "runbook-step-composer", "change-approval-gate"],
            "actsFocus": [1, 3, 4, 6],
            "valueMap": [
                {"pain": "Engineering pilots get stuck on developer laptops with no isolation or version control.", "how": "Foundry Hosted Agents wrap existing frameworks in per-session sandboxes with Entra Agent ID.", "act": "Act 1", "outcome": "Build your way while inheriting enterprise trust."},
            ],
        },
        {
            "key": "ai-governance",
            "keywords": r"ciso|security|governance|shadow|registry|compliance|cost|token|finops",
            "title": "Enterprise Agent Registry & FinOps Control Plane Advisor",
            "agentName": "FleetGuard Governance Agent",
            "persona": "Chief Information Security Officer",
            "dailyDecision": "Inventory every sanctioned and shadow agent across Microsoft and third-party platforms, enforce policy, and cap runaway token spend.",
            "businessOutcome": "Cut agent security onboarding from weeks to days and establish real-time spend accountability across business units.",
            "technicalOutcome": "Agent 365 unified registry, Entra Conditional Access for agents, Purview/Defender runtime protection, and Azure AI Gateway spend caps.",
            "heroMetric": {"label": "Agent security review cycle", "before": "4 wks", "after": "4 days"},
            "runSeconds": 37,
            "pluginSuffix": "Enterprise AI Governance Plugin",
            "skills": ["agent-estate-discovery", "five-question-auditor", "spend-anomaly-guard", "emergency-revoke-switch"],
            "actsFocus": [4, 5, 6, 7],
            "valueMap": [
                {"pain": "Shadow agents and unmanaged API keys spread across teams without clear owners.", "how": "Every agent receives an Entra Agent ID, owner, sponsor, end date, and one kill switch in Agent 365.", "act": "Act 7", "outcome": "Unified governance across every channel and cloud."},
            ],
        },
    ],
}
USE_CASE_TEMPLATES["manufacturing"] = USE_CASE_TEMPLATES["generic"]
USE_CASE_TEMPLATES["retail"] = USE_CASE_TEMPLATES["generic"]
USE_CASE_TEMPLATES["media"] = USE_CASE_TEMPLATES["generic"]
USE_CASE_TEMPLATES["public"] = USE_CASE_TEMPLATES["generic"]


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text or "customer").lower()).strip("-")
    return s or "customer"


def fm(val: float | int | None) -> str:
    if val is None:
        return "Unobserved"
    a = abs(val)
    if a >= 1_000_000:
        return f"${val / 1_000_000:.1f}M"
    if a >= 1_000:
        return f"${val / 1_000:.0f}K"
    return f"${val:.0f}"


def fmt_num(val: float | int | None) -> str:
    if val is None:
        return "Unobserved"
    return f"{int(round(val)):,}"


def fmt_pct(val: float | None) -> str:
    if val is None:
        return "n/a"
    sign = "+" if val >= 0 else "-"
    return f"{sign}{abs(val) * 100:.0f}%"


def last_non_null(series):
    """Latest observed value of a monthly series; a bare number is a single snapshot value."""
    if isinstance(series, (int, float)) and not isinstance(series, bool):
        return series
    for v in reversed(series or []):
        if v is not None:
            return v
    return None


def compute_qoq(series: list | None) -> float | None:
    """Last three closed months over the three before them; needs six consecutive observed months."""
    window = list(series or [])[-6:]
    if len(window) < 6 or any(v is None for v in window):
        return None
    prev3 = sum(window[:3])
    last3 = sum(window[3:])
    if prev3 <= 0:
        return None
    return (last3 - prev3) / prev3


# ====================================================================================================
#  Input normalization: accept monthly arrays or a single snapshot value for M365 / Power BI, coerce
#  numeric text, and fail with a clear message (path + expected shape) on anything else.
# ====================================================================================================
ACR_KEYS = ("dbx", "fab", "fmod", "fsvc")
USD_UNITS = {"usd", "$", "dollars", "acr"}
COUNT_UNITS = {"runs", "run", "count", "counts", "calls", "requests", "sessions"}
COUNT_KEY_RX = re.compile(r"\b(?:runs?|run count|counts?|calls|requests|sessions|invocations|threads)\b", re.I)
SNAPSHOT_FIELDS = {"copilot": ("seats", "mau", "eligibleIW", "eligibleEDU"), "powerbi": ("mau",)}
_NUM_TEXT = re.compile(r"^\$?\s*(-?\d+(?:\.\d+)?)\s*([kKmM])?$")
_NULL_TEXT = {"", "null", "none", "n/a", "na", "-", "unobserved", "not observed"}


def _coerce_number(v, path: str, errors: list[str], notes: list[str]):
    if v is None:
        return None
    if isinstance(v, bool):
        errors.append(f"{path}: expected a number or null, got {str(v).lower()}")
        return None
    if isinstance(v, (int, float)):
        if v != v or v in (float("inf"), float("-inf")):
            errors.append(f"{path}: expected a finite number")
            return None
        return v
    if isinstance(v, str):
        s = v.strip().replace(",", "")
        if s.lower() in _NULL_TEXT:
            return None
        m = _NUM_TEXT.match(s)
        if m:
            val = float(m.group(1)) * {"k": 1_000, "m": 1_000_000}.get((m.group(2) or "").lower(), 1)
            notes.append(f"{path}: read the text {v!r} as {val:,.0f}")
            return val
    errors.append(f"{path}: expected a number or null, got {type(v).__name__} {str(v)[:40]!r}")
    return None


def _as_dict(v, path: str, errors: list[str]) -> dict:
    if v is None:
        return {}
    if not isinstance(v, dict):
        errors.append(f"{path}: expected an object, got {type(v).__name__}")
        return {}
    return v


def normalize_input(raw) -> tuple[dict, dict, list[str]]:
    """Return (input, notes, errors). notes = {'warnings': [...], 'snapshots': {'copilot.seats': True, ...}}."""
    errors: list[str] = []
    warns: list[str] = []
    snapshots: dict[str, bool] = {}
    if not isinstance(raw, dict):
        return {}, {"warnings": [], "snapshots": {}}, [f"input: expected a JSON object, got {type(raw).__name__}"]
    inp = dict(raw)

    months = inp.get("months")
    if months is not None:
        if not isinstance(months, list) or any(not isinstance(m, str) or not re.match(r"^\d{4}-\d{2}$", m) for m in months):
            errors.append("months: expected a list of closed months as 'YYYY-MM' strings, oldest first")
            months = []
        inp["months"] = months
    n_months = len(months or [])

    acr = _as_dict(inp.get("acr"), "acr", errors)
    acr_out: dict = {}
    for k, series in acr.items():
        if k not in ACR_KEYS:
            warns.append(f"acr.{k}: not read (use {', '.join(ACR_KEYS)}: Databricks, Fabric, Foundry models, Foundry services)")
            continue
        if series is None:
            continue
        if not isinstance(series, list):
            errors.append(f"acr.{k}: expected a list of monthly ACR values, oldest first, with null for months not observed "
                          f"(got a single {type(series).__name__}); never pass a 12-month total as a series")
            continue
        vals = [_coerce_number(x, f"acr.{k}[{i}]", errors, warns) for i, x in enumerate(series)]
        if len(vals) > 12:
            warns.append(f"acr.{k}: {len(vals)} monthly values; the read uses the latest 12 closed months")
            vals = vals[-12:]
        if n_months and len(series) != n_months:
            warns.append(f"acr.{k}: {len(series)} values for {n_months} months; values are aligned to the most recent months")
        acr_out[k] = vals
    inp["acr"] = acr_out

    for block, fields in SNAPSHOT_FIELDS.items():
        d = dict(_as_dict(inp.get(block), block, errors))
        for f in fields:
            if f not in d or d[f] is None:
                continue
            v = d[f]
            path = f"{block}.{f}"
            if isinstance(v, dict) and "value" in v:
                v = v.get("value")
            if isinstance(v, list):
                vals = [_coerce_number(x, f"{path}[{i}]", errors, warns) for i, x in enumerate(v)]
            elif isinstance(v, (int, float, str)) and not isinstance(v, bool):
                vals = [_coerce_number(v, path, errors, warns)]
            else:
                errors.append(f"{path}: expected a number (a snapshot) or a list of monthly numbers, got {type(v).__name__}")
                continue
            d[f] = vals
            if sum(1 for x in vals if x is not None) == 1:
                snapshots[path] = True
        if "w2wPaid" in d and d["w2wPaid"] is not None and not isinstance(d["w2wPaid"], bool):
            w = str(d["w2wPaid"]).strip().lower()
            if w in ("yes", "y", "true", "1"):
                d["w2wPaid"] = True
            elif w in ("no", "n", "false", "0", ""):
                d["w2wPaid"] = False
            else:
                errors.append(f"{block}.w2wPaid: expected true or false, got {d['w2wPaid']!r}")
                d["w2wPaid"] = False
        if "models" in d and d["models"] is not None and not isinstance(d["models"], list):
            errors.append(f"{block}.models: expected a list of semantic model names or objects")
            d["models"] = []
        inp[block] = d

    # signals: monthly ACR in dollars by default; run counts must say so (by key name or {"unit": "runs", "values": [...]})
    sig = _as_dict(inp.get("signals"), "signals", errors)
    sig_out, counts_out = {}, {}
    for k, v in sig.items():
        unit = None
        if isinstance(v, dict):
            unit = str(v.get("unit") or "").strip().lower()
            if unit not in USD_UNITS | COUNT_UNITS:
                errors.append(f"signals.{k}.unit: expected 'usd' (monthly ACR in dollars) or 'runs' (a monthly count), got {v.get('unit')!r}")
                continue
            v = v.get("values")
        if unit is None:
            unit = "runs" if COUNT_KEY_RX.search(k) else "usd"
        if isinstance(v, list):
            vals = [_coerce_number(x, f"signals.{k}[{i}]", errors, warns) for i, x in enumerate(v)]
        elif isinstance(v, (int, float, str)) and not isinstance(v, bool):
            vals = [_coerce_number(v, f"signals.{k}", errors, warns)]
            warns.append(f"signals.{k}: a single value was read as one closed month")
        elif v is not None:
            errors.append(f"signals.{k}: expected a list of monthly values or {{unit, values}}, got {type(v).__name__}")
            continue
        else:
            continue
        if unit in COUNT_UNITS:
            counts_out[k] = vals
            continue
        obs_v = [x for x in vals if x is not None]
        if re.search(r"agent", k, re.I) and obs_v and all(float(x).is_integer() for x in obs_v) and max(abs(x) for x in obs_v) < 1000:
            warns.append(f"signals.{k}: whole numbers under 1,000 are read as dollars of ACR; if they are run counts, pass "
                         f"{{\"unit\": \"runs\", \"values\": [...]}} or name the key '{k} runs'")
        sig_out[k] = vals
    inp["signals"] = sig_out
    inp["signalCounts"] = counts_out

    for key in ("platformsInPlay", "customerGoals", "painPoints", "gaps", "openQuestions"):
        v = inp.get(key)
        if isinstance(v, str):
            inp[key] = [v]
            warns.append(f"{key}: a single text was read as a one-item list")
        elif v is not None and not isinstance(v, list):
            errors.append(f"{key}: expected a list of texts, got {type(v).__name__}")
            inp[key] = []
    for key in ("opportunities", "pipeline", "candidateUseCases", "sources"):
        v = inp.get(key)
        if v is None:
            continue
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            errors.append(f"{key}: expected a list of objects")
            inp[key] = [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
    for i, u in enumerate(inp.get("candidateUseCases") or []):
        ev = u.get("evidence")
        if ev is not None:
            if isinstance(ev, (str, dict)):
                ev = [ev]
            if not isinstance(ev, list):
                errors.append(f"candidateUseCases[{i}].evidence: expected a list of {{text, source, ref}} objects or texts")
                ev = []
            norm = []
            for j, e in enumerate(ev):
                if isinstance(e, str) and e.strip():
                    norm.append({"source": "seller", "text": e.strip(), "ref": "", "date": None})
                elif isinstance(e, dict) and str(e.get("text") or "").strip():
                    norm.append({"source": str(e.get("source") or "seller"), "text": str(e["text"]).strip(), "ref": str(e.get("ref") or e.get("date") or ""),
                                 "date": e.get("date") or None})
                else:
                    errors.append(f"candidateUseCases[{i}].evidence[{j}]: expected a text or {{text, source, ref}}")
            u["evidence"] = norm
        vm = u.get("valueMap")
        if vm is not None:
            if not isinstance(vm, list):
                errors.append(f"candidateUseCases[{i}].valueMap: expected a list of {{pain, how, act, outcome}} objects")
                u["valueMap"] = []
            else:
                u["valueMap"] = [x if isinstance(x, dict) else {"pain": "", "how": str(x), "outcome": ""} for x in vm]
        bp = u.get("businessPlugin")
        if isinstance(bp, dict) and bp.get("skills") is not None and not isinstance(bp.get("skills"), list):
            errors.append(f"candidateUseCases[{i}].businessPlugin.skills: expected a list of skill names")
        if u.get("heroMetric") is not None and not isinstance(u.get("heroMetric"), dict):
            errors.append(f"candidateUseCases[{i}].heroMetric: expected {{label, before, after}}")
        if u.get("businessPlugin") is not None and not isinstance(u.get("businessPlugin"), (dict, str)):
            errors.append(f"candidateUseCases[{i}].businessPlugin: expected {{name, owner, skills[]}}")
        if u.get("runSeconds") is not None:
            rs = _coerce_number(str(u["runSeconds"]).lower().rstrip("s ").strip() if isinstance(u["runSeconds"], str) else u["runSeconds"],
                                f"candidateUseCases[{i}].runSeconds", errors, warns)
            u["runSeconds"] = int(rs) if rs else None
        if u.get("actions") is not None and (not isinstance(u["actions"], dict) or u["actions"].get("mode") not in ("draft", "act")):
            errors.append(f"candidateUseCases[{i}].actions: expected {{mode: draft|act, allowed[], prohibited[], signOff}}")
    for i, o in enumerate(inp.get("opportunities") or inp.get("pipeline") or []):
        for f in ("foundry", "fabric", "databricks", "total", "hostedAgents"):
            if f in o:
                o[f] = _coerce_number(o[f], f"opportunities[{i}].{f}", errors, warns) or 0
    aud = _as_dict(inp.get("audience"), "audience", errors)
    if aud.get("stakeholders") is not None and (not isinstance(aud["stakeholders"], list) or any(not isinstance(s, dict) for s in aud["stakeholders"])):
        errors.append("audience.stakeholders: expected a list of {slot, name, role, orgTag} objects")
        aud = dict(aud, stakeholders=[s for s in aud.get("stakeholders") or [] if isinstance(s, dict)] if isinstance(aud.get("stakeholders"), list) else [])
    if aud:
        inp["audience"] = aud
    wq = _as_dict(inp.get("workiq"), "workiq", errors)
    if wq:
        wq = dict(wq)
        for bucket in ("meetings", "chats", "emails", "documents", "hits"):
            v = wq.get(bucket)
            if v is None:
                continue
            if not isinstance(v, list):
                errors.append(f"workiq.{bucket}: expected a list of {{title, date, summary}} objects")
                wq[bucket] = []
                continue
            wq[bucket] = [x if isinstance(x, dict) else {"summary": str(x)} for x in v]
        inp["workiq"] = wq
    return inp, {"warnings": warns, "snapshots": snapshots}, errors


def acr_coverage(series: list | None, n_months: int) -> dict:
    """How many of the closed months in the read window carry an observed ACR value."""
    vals = list(series or [])[-12:]
    window = max(len(vals), min(12, n_months or 0)) or 12
    observed = sum(1 for v in vals if v is not None)
    return {"observed": observed, "window": window, "complete": observed >= window}


def coverage_text(cov: dict) -> str:
    return f"{cov['observed']} of {cov['window']} months"


# ====================================================================================================
#  Agent deployment evidence: dated, non-negated statements only. Run counts and meeting titles are
#  usage indicators, not proof that a pilot or a production agent exists.
# ====================================================================================================
DEPLOY_PROD_RX = re.compile(r"\b(?:agents?\s+(?:are\s+|is\s+|now\s+|already\s+)*(?:live\s+)?in\s+production|(?:live|production)\s+agents?"
                            r"|agents?\s+(?:went|go|goes|gone)\s+live|in\s+production\s+(?:with|for)\s+\w+)", re.I)
DEPLOY_PILOT_RX = re.compile(r"\b(?:pilots?|piloting|prototypes?|proofs?\s+of\s+concept|poc|mvps?|pre-?production|hosted\s+agents?"
                             r"|langgraph|crewai|agent\s+bricks|genie\s+spaces?|mcp\s+servers?)\b", re.I)
DEPLOY_NEG_RX = re.compile(r"\b(?:no|not|non|without|never|none|nor|unconfirmed|unverified|unclear|unknown|hypothes[ie]s|hypothetical|illustrative"
                           r"|assum\w*|if|whether|would|could|might|may|should|instead\s+of|rather\s+than)\b|n't\b", re.I)
DEPLOY_PLAN_RX = re.compile(r"\b(?:target(?:ed|ing|s)?|plan(?:s|ned|ning)?|will|next|upcoming|scheduled|intend\w*|propos\w*|aim(?:s|ed|ing)?|by\s+(?:year[- ]end|q[1-4]))\b", re.I)
DEPLOY_HOLD_RX = re.compile(r"\b(?:froze|frozen|paused|blocked|stalled|halted|stuck)\b", re.I)
_DATE_RX = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?$")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", str(text or "")) if s.strip()]


def _cue_negated(sentence: str, start: int) -> bool:
    clause_start = max(sentence.rfind(d, 0, start) for d in (",", ";", ":", "(", " but ", " while ", " although "))
    prefix = sentence[clause_start + 1 if clause_start >= 0 else 0:start]
    words = prefix.split()[-6:]
    return bool(DEPLOY_NEG_RX.search(" ".join(words)))


def deployment_evidence(discussions: list[dict]) -> tuple[list[dict], list[dict]]:
    """(evidence, notConfirmed): each cue quoted with its channel, title and date."""
    found, skipped = [], []
    for d in discussions:
        # titles name a topic, not a fact: only the observed summary can confirm a pilot
        for field in ("summary",):
            for sent in _sentences(d.get(field)):
                for kind, rx in (("production", DEPLOY_PROD_RX), ("pilot", DEPLOY_PILOT_RX)):
                    m = rx.search(sent)
                    if not m:
                        continue
                    quote = sent if len(sent) <= 200 else sent[:197].rsplit(" ", 1)[0] + "..."
                    row = {"kind": kind, "source": d.get("channel") or "Context", "title": d.get("title") or "", "date": d.get("date") or "", "quote": quote}
                    if sent.rstrip().endswith("?"):
                        skipped.append(dict(row, reason="a question, not a statement"))
                    elif _cue_negated(sent, m.start()):
                        skipped.append(dict(row, reason="negated or hedged"))
                    elif not _DATE_RX.match(str(row["date"]).strip()):
                        skipped.append(dict(row, reason="undated"))
                    else:
                        if kind == "pilot" and DEPLOY_PLAN_RX.search(sent) and not DEPLOY_HOLD_RX.search(sent):
                            row["kind"] = "planned"
                        if DEPLOY_HOLD_RX.search(sent):
                            row["blocked"] = True
                        found.append(row)
                    break
    seen, uniq = set(), []
    for r in found:
        k = (r["quote"], r["date"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq, skipped[:6]


def up_months_recent(series: list | None) -> int:
    vals = [v for v in (series or []) if v is not None]
    if len(vals) < 2:
        return 0
    recent = vals[-6:]
    return sum(1 for i in range(1, len(recent)) if recent[i] > recent[i - 1])


def month_label(ym: str) -> str:
    try:
        dt = datetime.date(int(ym[:4]), int(ym[5:7]), 1)
        return dt.strftime("%b %Y")
    except Exception:
        return str(ym)


def detect_industry(inp: dict, override: str = "") -> str:
    if override:
        ov = override.strip().lower()
        if ov in INDUSTRY_LEXICON:
            return ov
    acc = inp.get("account") or {}
    blob = " ".join(
        str(x or "")
        for x in (
            inp.get("industry"),
            inp.get("vertical"),
            acc.get("industry"),
            acc.get("vertical"),
            inp.get("customer"),
        )
    ).lower()
    if re.search(r"health|pharma|hospital|clinic|medtech|payer|provider|life science|hls|care", blob):
        return "health"
    if re.search(r"energy|utilit|oil|gas|power|grid|renewable|oge", blob):
        return "energy"
    if re.search(r"bank|financ|insur|capital|wealth|credit|fsi", blob):
        return "financial"
    if re.search(r"manufactur|industrial|automotive|aerospace|factory", blob):
        return "manufacturing"
    if re.search(r"retail|consumer|cpg|ecommerce|grocery|apparel", blob):
        return "retail"
    if re.search(r"media|telecom|entertain|broadcast|stream", blob):
        return "media"
    if re.search(r"public|gov|federal|state|municipal|education|univ", blob):
        return "public"
    return "generic"


def collect_text_corpus(inp: dict) -> tuple[str, list[dict]]:
    """Flatten all unstructured context (meetings, chats, emails, docs, notes, opps) for signal extraction."""
    discussions: list[dict] = []
    chunks: list[str] = []

    for key in ("customer", "industry", "vertical"):
        if inp.get(key):
            chunks.append(str(inp[key]))
    for p in inp.get("platformsInPlay") or []:
        chunks.append(str(p))
    for g in inp.get("customerGoals") or []:
        chunks.append(str(g))
    for p in inp.get("painPoints") or []:
        chunks.append(str(p))

    opps = inp.get("opportunities") or inp.get("pipeline") or []
    for o in opps:
        chunks.append(str(o.get("name") or o.get("opportunity") or ""))
        wls = o.get("workloads") or []
        chunks.append(" ".join(wls) if isinstance(wls, list) else str(wls))

    wq = inp.get("workiq") or {}
    for bucket, label in (
        ("meetings", "Teams Meeting"),
        ("chats", "Teams Chat"),
        ("emails", "Email"),
        ("documents", "Shared Document"),
    ):
        for item in wq.get(bucket) or []:
            att = item.get("attendees") or []
            entry = {
                "channel": label,
                "title": str(item.get("title") or label),
                "date": str(item.get("date") or item.get("when") or ""),
                "from": str(item.get("from") or (", ".join(map(str, att)) if isinstance(att, list) else str(att))),
                "summary": str(item.get("summary") or item.get("preview") or item.get("notes") or ""),
                "relevance": str(item.get("relevance") or ""),
            }
            discussions.append(entry)
            chunks.extend([entry["title"], entry["summary"], entry["relevance"]])

    for hit in wq.get("hits") or []:
        entry = {
            "channel": str(hit.get("kind") or "Work IQ"),
            "title": str(hit.get("title") or "Work IQ item"),
            "date": str(hit.get("when") or hit.get("date") or ""),
            "from": str(hit.get("from") or ""),
            "summary": str(hit.get("summary") or hit.get("preview") or ""),
            "relevance": str(hit.get("relevance") or ""),
        }
        discussions.append(entry)
        chunks.extend([entry["title"], entry["summary"], entry["relevance"]])

    # Direct meetingNotes / notes shorthand for lightweight inputs
    for raw_note in inp.get("meetingNotes") or inp.get("notes") or []:
        if isinstance(raw_note, str):
            # a bare note carries no date of its own: it can inform the read but cannot confirm a pilot
            entry = {
                "channel": "Meeting Notes",
                "title": "Seller / Customer Meeting Note",
                "date": "",
                "from": "",
                "summary": raw_note,
                "relevance": "",
            }
        else:
            entry = {
                "channel": str(raw_note.get("channel") or "Meeting Notes"),
                "title": str(raw_note.get("title") or "Meeting Note"),
                "date": str(raw_note.get("date") or ""),
                "from": str(raw_note.get("from") or ", ".join(raw_note.get("attendees") or [])),
                "summary": str(raw_note.get("summary") or raw_note.get("text") or ""),
                "relevance": str(raw_note.get("relevance") or ""),
            }
        discussions.append(entry)
        chunks.extend([entry["title"], entry["summary"], entry["relevance"]])

    return "\n".join(chunks), discussions


def normalize_stakeholders(inp: dict, ind_key: str) -> tuple[str, list[str], list[dict]]:
    aud = inp.get("audience") or {}
    raw_roles = list(aud.get("rolesInRoom") or [])
    raw_st = list(aud.get("stakeholders") or [])

    def infer_org_tag(role: str, slot: str) -> str:
        rl = f"{role} {slot}".lower()
        if any(w in rl for w in ("ciso", "security", "cyber", "infosec")):
            return "Security"
        if any(w in rl for w in ("cdo", "data", "analytics", "bi ", "lakehouse", "fabric", "databricks")):
            return "Data"
        if any(w in rl for w in ("engineer", "architect", "cto", "developer", "ai platform", "builder", "devops")):
            return "Engineering"
        if any(w in rl for w in ("quality", "risk", "compliance", "audit", "legal", "privacy", "mrm")):
            return "Quality & Risk"
        if any(w in rl for w in ("cio", "ceo", "cfo", "coo", "chief", "sponsor", "svp", "evp", "president")):
            return "Executive"
        return "Business"

    stakeholders: list[dict] = []
    seen_slots: set[str] = set()
    for st in raw_st:
        slot = str(st.get("slot") or "stakeholder").strip()
        name = str(st.get("name") or "TBD").strip()
        role = str(st.get("role") or "Stakeholder").strip()
        tag = str(st.get("orgTag") or "").strip()
        if tag not in VALID_ORG_TAGS:
            tag = infer_org_tag(role, slot)
        stakeholders.append({"slot": slot, "name": name, "role": role, "orgTag": tag})
        seen_slots.add(slot)

    # Fill standard slots so every downstream skill always has complete cast coverage
    for slot, name, role, tag in INDUSTRY_LEXICON[ind_key]["defaultStakeholders"]:
        if slot not in seen_slots and len(stakeholders) < 6:
            stakeholders.append({"slot": slot, "name": name, "role": role, "orgTag": tag})
            seen_slots.add(slot)

    if not raw_roles:
        raw_roles = [s["role"] for s in stakeholders[:5]]

    # Determine primaryCut
    cut = str(aud.get("primaryCut") or "").strip().lower()
    if cut not in VALID_CUTS:
        role_blob = " ".join(raw_roles).lower()
        if re.search(r"ciso|security", role_blob) and not re.search(r"cio|ceo|vp .*ops", role_blob):
            cut = "security"
        elif re.search(r"cdo|data", role_blob) and not re.search(r"cio|ceo|ciso", role_blob):
            cut = "data"
        elif re.search(r"engineer|architect|cto", role_blob) and not re.search(r"cio|ciso|vp .*ops", role_blob):
            cut = "tech"
        elif re.search(r"cio|ceo|cfo|coo|chief|vp", role_blob):
            cut = "exec"
        else:
            cut = "full"

    return cut, raw_roles, stakeholders


# ====================================================================================================
#  Usage reading -> clarifying questions -> positioning (propensity-framework v2: usageSignals +
#  positioningPlaybook). Learn first, ask what the data cannot tell you, then position.
# ====================================================================================================
CTX_TO_ARCH = {"CTX-DBX": "DBX-ONLY", "CTX-FAB": "FAB-ONLY", "CTX-DUAL": "DATA-DUAL", "CTX-MOD": "MOD-FIRST", "CTX-NEW": "EMERGING"}
CLARIFY_ORDER = ["databricks", "foundryModels", "powerBiUsers", "fabric", "copilotSeats", "agentMaturity", "foundryServices",
                 "copilotStudio", "macc", "pipelineTagging", "breadthMomentum", "notVisible"]
LANDSCAPE_TOPICS = (re.compile(r"signs? off", re.I), re.compile(r"how many agents already run", re.I))


def _sig_def(pf: dict, key: str) -> dict:
    for s in (pf.get("usageSignals") or {}).get("signals") or []:
        if s.get("key") == key:
            return s
    return {}


def _level(sig: dict, key: str) -> dict:
    return next((lv for lv in sig.get("levels") or [] if lv.get("key") == key), {})


def _fill(text: str, fills: dict) -> str:
    out = str(text or "")
    for k, v in fills.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def hook_industry(ind_key: str, inp: dict) -> tuple[str | None, str]:
    """(OU, IND/HOOK key) for the account: HLS sub-verticals, OGE, or the generic hook outside both editions."""
    acc = inp.get("account") or {}
    blob = " ".join(str(x or "") for x in (inp.get("industry"), inp.get("vertical"), acc.get("industry"), acc.get("vertical"), inp.get("customer"))).lower()
    if ind_key == "energy":
        return "OGE", "oge"
    if ind_key == "health":
        if re.search(r"payer|payor|health plan|insur|member|medicare|medicaid|claims", blob):
            return "HLS", "payer"
        if re.search(r"pharma|biotech|life science", blob):
            return "HLS", "pharma"
        if re.search(r"medtech|device", blob):
            return "HLS", "medtech"
        if re.search(r"provider|hospital|health system|clinic|integrated|care delivery", blob):
            return "HLS", "provider"
        return "HLS", "generic"
    return None, "generic"


def read_usage(pf: dict, c: dict) -> dict:
    """usageRead: each usage signal -> observed value or 'not observed', what it means, the positioning
    implication and, when the signal is absent or ambiguous, the clarifying question to ask."""
    US = pf.get("usageSignals") or {}
    cfg = pf.get("DEFAULT_CFG") or {}
    tD, tF, tM, tE, tC, tCE = (cfg.get(k) for k in ("tD", "tF", "tM", "tE", "tC", "tCE"))
    l12, obs, hi, em = c["l12"], c["acrObserved"], c["hi"], c["em"]
    fills = c["fills"]
    rows: list[dict] = []

    def add(key: str, status: str, value: str | None, level_key: str, extra: dict | None = None) -> None:
        sig = _sig_def(pf, key)
        lv = _level(sig, level_key)
        imp = lv.get("implication") or {}
        row = {
            "key": key,
            "name": sig.get("name", key),
            "status": status,
            "value": value,
            "level": level_key,
            "levelLabel": lv.get("label", level_key),
            "measures": sig.get("measures", ""),
            "threshold": (sig.get("thresholds") or {}).get("text", ""),
            "tellsYou": sig.get("tellsYou", ""),
            "meaning": _fill(lv.get("meaning", ""), fills),
            "implication": {k: _fill(v, fills) for k, v in imp.items() if isinstance(v, str)},
            "question": _fill(lv.get("question"), fills) if lv.get("question") else None,
            "src": (lv.get("src") or []) + [s for s in (sig.get("src") or []) if s not in (lv.get("src") or [])][:3],
        }
        if lv.get("branches"):
            row["branches"] = [{"if": b["if"], "then": b["then"], "stance": b.get("stance")} for b in lv["branches"]]
        if extra:
            row.update(extra)
        rows.append(row)

    def money_level(k: str, high: float) -> str:
        if not obs[k]:
            return "notObserved"
        v = l12[k] or 0
        return "high" if v >= high else "emerging" if v >= tE else "light" if v > 0 else "none"

    def money_value(k: str, qoq: float | None) -> str | None:
        if not obs[k]:
            return None
        return c["acrTotal"][k] + (f" ({fmt_pct(qoq)} QoQ)" if qoq is not None else "")

    def money_obs(k: str, qoq: float | None = None) -> dict | None:
        # structured values next to the display text, so other skills never re-parse prose
        if not obs[k]:
            return None
        cov = c["acrCov"][k]
        return {"observed": {"acr12": round(l12[k] or 0), "monthsObserved": cov["observed"], "monthsInWindow": cov["window"], "qoq": qoq}}

    # 1. Microsoft 365 Copilot seats
    if not c["hasCopilot"]:
        add("copilotSeats", "not observed", None, "notObserved")
    else:
        s = c["seats"] or 0
        lvl = "wallToWall" if c["w2w"] else "seats10k" if s >= tC else "emerging" if s >= tCE else "light" if s > 0 else "none"
        snap = bool(c["snapshots"].get("copilot.seats"))
        val = f"{fmt_num(s)} paid seats" + (f", {c['pen'] * 100:.0f}% of {fmt_num(c['elig'])} eligible" if c["pen"] is not None else "") + (", paid wall to wall" if c["w2wPaid"] else "") + (" (snapshot)" if snap else "")
        add("copilotSeats", "observed", val, lvl, {"observed": {"seats": s, "eligible": c["elig"] or None, "penetration": round(c["pen"], 4) if c["pen"] is not None else None,
                                                             "wallToWall": bool(c["w2w"]), "w2wPaid": bool(c["w2wPaid"]), "mau": c.get("mauC"), "snapshot": snap}})

    # 2. Power BI users
    if not c["hasPbi"]:
        add("powerBiUsers", "not observed", None, "notObserved")
    else:
        u = c["pbiU"] or 0
        lvl = "atScale" if c["pHi"] else "present" if u > 0 else "none"
        snap = bool(c["snapshots"].get("powerbi.mau"))
        val = f"{fmt_num(u)} monthly users" + (f", {c['pbiUtil'] * 100:.0f}% of Copilot-eligible seats" if c["pbiUtil"] is not None else "") + (" (snapshot)" if snap else "")
        add("powerBiUsers", "observed", val, lvl, {"observed": {"mau": u, "eligiblePct": round(c["pbiUtil"], 4) if c["pbiUtil"] is not None else None, "snapshot": snap}})

    # 3. Fabric
    lvl = money_level("fab", tF)
    add("fabric", "observed" if obs["fab"] else "not observed", money_value("fab", c["fabQoq"]), lvl, money_obs("fab", c["fabQoq"]))

    # 4. Databricks: band, momentum, new workloads
    if not obs["dbx"]:
        dlvl = "notObserved"
    else:
        v = l12["dbx"] or 0
        dlvl = "hi" if v >= tD else "em" if v >= tE else "lo" if v > 0 else "none"
    extra: dict = {}
    lens = c["dbxLens"] or {}
    if lens.get("code") in ("A", "B", "C", "X"):
        mom = next((m for m in _sig_def(pf, "databricks").get("momentum") or [] if m.get("key") == lens["code"]), {})
        extra["momentum"] = {"code": lens["code"], "label": mom.get("label", lens.get("label")), "rule": mom.get("rule", ""), "meaning": mom.get("meaning", ""),
                             "play": mom.get("play", ""), "question": mom.get("question", "")}
    dbx_opps = [o for o in c["opps"] if o["databricks"] > 0]
    if dbx_opps:
        nw = _sig_def(pf, "databricks").get("newWorkloads") or {}
        extra["newWorkloads"] = {"value": f"{len(dbx_opps)} open opportunit{'y' if len(dbx_opps) == 1 else 'ies'} with Databricks pipeline ({fm(sum(o['databricks'] for o in dbx_opps))})",
                                 "meaning": nw.get("meaning", ""), "play": nw.get("play", "")}
    if dlvl in ("none", "notObserved"):
        hints = [n for n, k in (("Databricks", "databricks"), ("Snowflake", "snowflake"), ("AWS", "aws"), ("Google Cloud", "google")) if k in c["detected"]]
        if hints:
            extra["contextHint"] = ("The account context mentions " + ", ".join(hints) + " while Azure shows no Databricks consumption: "
                                    "confirm which cloud and which TPID it runs under before you pick a branch.")
    extra.update(money_obs("dbx", c["dbxQoq"]) or {})
    add("databricks", "observed" if obs["dbx"] else "not observed", money_value("dbx", c["dbxQoq"]), dlvl, extra)

    # 5. Foundry models
    flvl = money_level("fmod", tM)
    if flvl == "high" and not hi["dbx"] and not hi["fab"]:
        flvl = "highNoData"
    add("foundryModels", "observed" if obs["fmod"] else "not observed", money_value("fmod", c["fmodQoq"]), flvl, money_obs("fmod", c["fmodQoq"]))

    # 6. Foundry services
    if not obs["fsvc"]:
        add("foundryServices", "not observed", None, "notObserved")
    else:
        v = l12["fsvc"] or 0
        lvl = "grounding" if v >= 50000 and (not l12["fmod"] or v > 0.25 * l12["fmod"]) else "present" if v >= 10000 else "none"
        add("foundryServices", "observed", money_value("fsvc", None), lvl, money_obs("fsvc"))

    # 7. Copilot Studio
    cs = c["copilotStudio"]
    if cs["observed"]:
        q = cs["quarter"] or 0
        lvl = "makers" if q >= 10000 else "light" if q > 0 or cs["packs"] else "none"
        bits = [f"{fm(q)} Copilot Studio ACR in the last quarter"] + ([f"{cs['packs']:g} Copilot Credit Packs"] if cs["packs"] else []) + ([f"{fm(cs['paygoL12'])} PAYGO credits over 12 months"] if cs["paygoL12"] else [])
        add("copilotStudio", "observed", ", ".join(bits), lvl, {"packRenewal": _sig_def(pf, "copilotStudio").get("packRenewal")} if cs["packs"] else None)
    else:
        add("copilotStudio", "not observed", None, "notObserved",
            {"contextHint": "Copilot Studio is mentioned in the account context: ask who governs the maker-built agents."} if "copilot-studio" in c["detected"] else None)

    # 8. Agent maturity: only dated, non-negated evidence or agent telemetry confirms a pilot or a production agent
    stage = c["stage"]
    dep = c.get("deployment") or {}
    lvl = {"production": "production", "building": "exploring", "exploring": "exploring"}.get(stage, "exploring")
    ev = [e for e in dep.get("evidence") or [] if e.get("kind") != "pipeline"]
    if ev:
        e0 = ev[0]
        val = f"{dep.get('label')}: \u201c{e0['quote']}\u201d ({e0['source']}" + (f", {e0['date']}" if e0.get("date") else "") + ")"
    else:
        val = dep.get("label") or "Not confirmed: no dated evidence of an agent pilot or production agent"
    add("agentMaturity", "observed" if dep.get("confirmed") else "inferred from context", val, lvl,
        {"evidence": dep.get("evidence") or [], "confirmed": bool(dep.get("confirmed"))})

    # 9. Breadth and momentum
    if c["usageObserved"] and c["tierRank"]:
        mom = c["momentum"]
        val = f"Tier {c['tierRank']}: {c['H4']} of 4 signals high" + (f"; momentum {fmt_pct(mom)} QoQ" if mom is not None else "")
        bm = _sig_def(pf, "breadthMomentum")
        ex = {"momentumRead": (bm.get("momentumRead") or {}).get("rising" if (mom or 0) >= 0 else "falling")} if mom is not None else None
        add("breadthMomentum", "observed", val, f"tier{c['tierRank']}", ex)
    else:
        add("breadthMomentum", "not observed", None, "notObserved", {"question": _sig_def(pf, "breadthMomentum").get("question"), "meaning": "Unknown without usage telemetry.",
                                                                "levelLabel": "Not observed", "implication": {}})

    # 10. Pipeline and the Trusted Agents Sales Program
    fo = c["foundryOpps"]
    if not fo:
        add("pipelineTagging", "observed" if c["opps"] else "not observed", None if not c["opps"] else "No open Foundry opportunity", "noOpportunity")
    else:
        tagged = sum(1 for o in fo if o["taTagged"])
        add("pipelineTagging", "observed", f"{len(fo)} open Foundry opportunit{'y' if len(fo) == 1 else 'ies'} ({fm(sum(o['foundry'] for o in fo))} Foundry pipeline), {tagged} tagged",
            "tagged" if tagged == len(fo) else "untagged")

    # 11. MACC
    mc = c["macc"]
    if mc.get("status") in ("Y", "N"):
        lvl = "renewal" if c["renewOpps"] or mc.get("renews") else "inPlace" if mc["status"] == "Y" else "none"
        add("macc", "observed", ("MACC in place" if mc["status"] == "Y" else "No MACC") + (f", renews {mc['renews']}" if mc.get("renews") else ""), lvl)
    elif c["renewOpps"] or c["maccOpps"]:
        add("macc", "inferred from context", "MACC " + ("renewal" if c["renewOpps"] else "opportunity") + " in the pipeline", "renewal")
        rows[-1]["question"] = _level(_sig_def(pf, "macc"), "notObserved").get("question")
    else:
        add("macc", "not observed", None, "notObserved")

    # 12. What Azure consumption cannot see
    add("notVisible", "always ask", None, "always")

    # Clarifying questions: every absent, ambiguous or invisible signal, in priority order
    gap_levels = {"notObserved", "none", "light", "lo", "em", "present", "emerging", "highNoData", "noOpportunity", "always"}
    clarify: list[dict] = []
    for key in CLARIFY_ORDER:
        r = next((x for x in rows if x["key"] == key), None)
        if not r:
            continue
        if r.get("question") and (r["level"] in gap_levels or r["status"] in ("not observed", "inferred from context")):
            why = r["meaning"] or r["levelLabel"]
            if r["level"] == "notObserved" and r.get("tellsYou"):
                why = f"{why} This signal tells you {r['tellsYou'][:1].lower()}{r['tellsYou'][1:]}"
            clarify.append({"signal": key, "name": r["name"], "status": r["status"], "level": r["levelLabel"], "question": r["question"],
                            "why": why, "branches": r.get("branches") or [], "contextHint": r.get("contextHint")})
        mom = r.get("momentum") or {}
        if key == "databricks" and mom.get("code") == "X" and mom.get("question"):
            clarify.append({"signal": key, "name": r["name"] + " (momentum)", "status": r["status"], "level": mom.get("label"), "question": mom["question"],
                            "why": mom.get("meaning", ""), "branches": [], "contextHint": None})

    observed = sum(1 for r in rows if r["status"] == "observed")
    return {
        "framework": pf.get("schema"),
        "asOf": US.get("asOf") or pf.get("asOf"),
        "rule": US.get("rule"),
        "ruleSteps": US.get("ruleSteps") or [],
        "usageObserved": c["usageObserved"],
        "observedSignals": observed,
        "signals": rows,
        "clarifyingQuestions": clarify,
        "caveats": US.get("caveats") or [],
        "note": US.get("note"),
    }


REC_RANK = {"pursue": 3, "qualify": 2, "explore": 1, "validate": 1, "low": 0}

# Action boundary for a use case ({mode: draft|act, allowed, prohibited, signOff}); shared with the 3D experience and the
# workshop. Emitted only when the input gives one or the use case text says the agent drafts and a person decides.
READ_ONLY_RX = re.compile(r"read[- ]only|draft[- ]only|drafts? only|\bno writes?\b|never writes?|without (?:letting|allowing) (?:the )?agents?\b"
                          r"|leaves? (?:the )?decisions? to|human (?:sign[- ]?off|review)|for (?:human )?sign[- ]?off|reviewer (?:decides|signs)|holds? final sign[- ]?off", re.I)
PROHIBIT_RX = re.compile(r"without (?:letting|allowing) (?:the )?agents?(?: to)? ([^.;]+)|without ((?:chang|modif|approv|writ|updat|delet|mak|send|creat|clos|submit)\w*[^.;]*)", re.I)
ACTION_VERBS = {"approve", "modify", "change", "write", "update", "delete", "send", "create", "make", "close", "submit", "execute", "sign", "reject", "dispatch",
                "edit", "post", "publish", "transfer", "move", "remove", "alter", "override", "grant", "revoke", "order", "pay", "commit", "release", "schedule",
                "assign", "escalate", "notify", "email", "contact", "start", "stop", "trigger", "book", "file"}


def _split_actions(phrase: str) -> list[str]:
    words = phrase.split()
    if not words:
        return []
    ing = words[0].lower().endswith("ing")
    parts, cur = [], []
    toks = re.split(r"(,\s*|\s+or\s+|\s+and\s+|\s+nor\s+)", phrase)
    for i, tk in enumerate(toks):
        if i % 2 == 1:
            nxt = (toks[i + 1].split() or [""])[0].lower() if i + 1 < len(toks) else ""
            if nxt and ((nxt.endswith("ing")) if ing else (nxt in ACTION_VERBS)):
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(tk)
    parts.append("".join(cur).strip())
    return [p.strip(" ,.") for p in parts if p.strip(" ,.")]


def derive_actions(u: dict, persona: str) -> dict | None:
    explicit = u.get("actions")
    if isinstance(explicit, dict) and explicit.get("mode") in ("draft", "act"):
        return {k: explicit[k] for k in ("mode", "allowed", "prohibited", "signOff", "source") if k in explicit}
    text = " ".join(str(u.get(k) or "") for k in ("businessOutcome", "technicalOutcome", "dailyDecision"))
    if not READ_ONLY_RX.search(text):
        return None
    prohibited: list[str] = []
    for m in PROHIBIT_RX.finditer(text):
        for part in _split_actions((m.group(1) or m.group(2) or "").strip()):
            if 1 <= len(part.split()) <= 9 and part.lower() not in (p.lower() for p in prohibited):
                prohibited.append(part)
    skills = ((u.get("businessPlugin") or {}).get("skills") or []) if isinstance(u.get("businessPlugin"), dict) else []
    return {"mode": "draft", "allowed": [str(s).replace("-", " ") for s in skills][:5],
            "prohibited": (prohibited or ["write to a system of record", "make the final decision"])[:5],
            "signOff": persona or "a named human reviewer", "source": "derived from the use case text: the agent drafts, a person decides"}


def evidence_status(evs: list) -> str:
    dated = [e for e in evs or [] if isinstance(e, dict) and not re.search(r"hypothes", str(e.get("source") or ""), re.I)
             and (_DATE_RX.match(str(e.get("ref") or e.get("date") or "").strip()) or re.search(r"\b20\d\d-\d\d-\d\d\b", str(e.get("text") or "")))]
    return "dated account evidence" if dated else "hypothesis"


def reconcile_recommendation(pf: dict, c: dict, rules_key: str) -> dict:
    """One seller recommendation from three separate reads: usage indicators (telemetry and front-door scale),
    sales readiness (the fit rules) and confirmed agent deployment (dated evidence). Pursue now needs dated evidence."""
    FIT = pf.get("FIT") or {}
    FR = (pf.get("positioningPlaybook") or {}).get("fitReads") or {}
    u_key, dep = c["usageKey"], c["deployment"]
    if not c["usageObserved"]:
        key = rules_key if rules_key in REC_RANK else u_key
    else:
        key = min((u_key, rules_key), key=lambda k: (REC_RANK.get(k, 0), k != rules_key))
        if u_key == "pursue" and REC_RANK.get(key, 0) < REC_RANK["qualify"]:
            key = "qualify"
    dated = [e for e in dep.get("evidence") or [] if e.get("kind") in ("production", "pilot", "telemetry", "planned") and e.get("date")]
    pipeline = [e for e in dep.get("evidence") or [] if e.get("kind") == "pipeline"]
    gated = key == "pursue" and not dated and not pipeline
    if gated:
        key = "qualify"
    rr = FR.get(rules_key) or {}
    rw = str(rr.get("when") or "").rstrip(".")
    why = [f"Usage indicators are {c['usageStrength'].lower()}" + (": " + "; ".join(c["usageWhy"][:2]) if c["usageWhy"] else "") + ".",
           f"Fit rules read {str(rr.get('label') or rules_key).lower()}" + (f" ({rw[:1].lower()}{rw[1:]})" if rw else "") + ".",
           f"Agent deployment: {str(dep.get('label') or '').rstrip('.')}." + (f" Evidence: \u201c{dated[0]['quote']}\u201d ({dated[0]['source']}, {dated[0]['date']})." if dated else "")]
    if pipeline and not dated:
        why.append(f"Pipeline: {pipeline[0]['quote']} (MSX) supports readiness; it does not confirm a deployment.")
    if gated:
        why.append("Usage and fit rules point to pursue, but no dated evidence names an agent pilot, a production agent or an agent opportunity: qualify first.")
    elif key != rules_key and c["usageObserved"]:
        why.append(f"Held at {str((FIT.get(key) or {}).get('label') or key).lower()}: the more cautious of the usage and fit-rule reads wins until discovery confirms more.")
    conditions = []
    if key != "pursue":
        if not dep.get("confirmed"):
            conditions.append("A dated pilot or production agent someone can name, with its owner and what blocks it (quote it in the call log).")
        conditions += [x for x in ((pf.get("positioningPlaybook") or {}).get("pursueOrPark") or {}).get("pursue", [])[1:3]]
    fi = FIT.get(key) or {}
    return {"key": key, "label": fi.get("label") or key.title(), "next": fi.get("next") or (FR.get(key) or {}).get("next", ""), "why": why,
            "conditions": conditions, "gatedByEvidence": gated,
            "usageIndicators": {"key": u_key, "strength": c["usageStrength"], "why": c["usageWhy"]},
            "salesReadiness": {"key": rules_key, "label": rr.get("label") or rules_key.title(), "when": rr.get("when", "")},
            "src": ["FIT", "fitOf", "RULES", "deployment evidence"]}


def position_account(pf: dict, kb: dict, c: dict, usage: dict) -> dict:
    """New positioning fields (added next to the existing ones): archetype play, front-door scale, lead layers
    with LEAD/COEXIST roles, lead acts, opening hook, first agent, plays, proof, commercial motion, fit read via
    RULES, objections, discovery questions, call log, Master slides and next step."""
    PB = pf.get("positioningPlaybook") or {}
    cfg = pf.get("DEFAULT_CFG") or {}
    fills = c["fills"]
    arch_key = c["archKey"]
    pkey = CTX_TO_ARCH.get(arch_key, arch_key)
    A = (PB.get("archetypes") or {}).get(pkey) or (PB.get("archetypes") or {}).get("EMERGING") or {}
    fd = c["frontDoor"]
    fd_key = fd.get("key") if fd.get("active") else "none"
    hi, em, l12 = c["hi"], c["em"], c["l12"]

    # front-door scale
    fds = (PB.get("frontDoorScale") or {}).get(fd_key) or {}
    fd_label = fds.get("label") or fd.get("label") or ""
    fills = dict(fills, frontDoorScale=fd_label, seats=fmt_num(c["seats"]) if c["seats"] is not None else "?", pbiUsers=fmt_num(c["pbiU"]) if c["pbiU"] is not None else "?")
    front = {"key": fd_key if c["usageObserved"] else "unobserved", "label": fd_label if c["usageObserved"] else "Not observed: confirm Copilot seats and Power BI users",
             "definition": fds.get("definition", ""), "opener": _fill(fds.get("opener", ""), fills) if c["usageObserved"] else "",
             "play": _fill(fds.get("play", ""), fills), "note": fds.get("note", ""), "src": list(fds.get("src", []))}
    cps = _sig_def(pf, "copilotSeats")
    if not c["hasCopilot"]:
        # no seat data: the 'none' play ("no Copilot seats on record") would be a guess
        front["play"] = _level(cps, "notObserved").get("meaning", "")
        front["src"] = ["usageSignals.copilotSeats.notObserved"]
    elif fd_key == "none" and (c["seats"] or 0) > 0:
        lvl = "emerging" if (c["seats"] or 0) >= cfg.get("tCE", 1000) else "light"
        front["play"] = (_level(cps, lvl).get("implication") or {}).get("play") or front["play"]
        front["src"] = ["usageSignals.copilotSeats." + lvl]

    # lead layers (report layersFor), with platforms the account context names as COEXIST partners
    coexist = [n for n, k in (("Databricks Genie", "databricks"), ("Snowflake Cortex Agents", "snowflake"), ("Salesforce Agentforce", "salesforce"),
                              ("ServiceNow", "servicenow"), ("SAP Joule", "sap"), ("Workday", "workday"), ("AWS Bedrock AgentCore (if in use)", "aws"),
                              ("Google Vertex AI (if in use)", "google"), ("Copilot Studio", "copilot-studio")) if k in c["detected"]]
    layers = []
    for ly in A.get("leadLayers") or []:
        row = {"layer": ly["layer"], "role": ly["role"], "play": _fill(ly["play"], fills), "src": ly.get("src", "layersFor")}
        if ly["layer"] == "FOUNDRY + TOOLBOX" and coexist:
            row["coexistWith"] = coexist
        layers.append(row)

    # lead acts: the account's Lead acts, with the narrative stance and the Master deck slides
    beats = {s["act"]: s for s in A.get("actStances") or []}
    sg_acts = {a.get("no"): a for a in ((kb.get("sellerGuide") or {}).get("acts") or [])}
    newslides = ((kb.get("sellerGuide") or {}).get("whatsnew") or {}).get("newslides") or []
    master_url = ((pf.get("RES") or {}).get("master") or {}).get("u", "")
    lead_acts, master = [], []
    for a in c["recommendedActs"]:
        if a["emphasis"] != "Lead":
            continue
        b = beats.get(a["act"], {})
        sa = sg_acts.get(a["act"], {})
        slides = {"act": a["act"], "name": a["name"], "opener": sa.get("opener"), "key": sa.get("key") or [],
                  "newSlides": [{"slide": n, "title": t} for n, t, sec in newslides if sec == f"Act {a['act']}"][:3]}
        lead_acts.append({"act": a["act"], "name": a["name"], "stance": b.get("stance") or "Lead", "line": b.get("line", ""),
                          "why": (a.get("why") or [""])[0], "masterSlides": slides})
        master.append(slides)

    # opening hook and first agent
    ou, ind = c["ou"], c["hookKey"]
    hooks = PB.get("industryHooks") or {}
    H = hooks.get(ind) or hooks.get("generic") or {}
    hook = {"industry": ind, "title": H.get("title") if ou else c["industryLabel"], "ou": ou or "outside the HLS and OGE editions",
            "hook": H.get("hook", ""), "anchor": H.get("anchor", "") if ou else "", "note": H.get("note", "") if ou else
            "The account sits outside the Healthcare and Oil, Gas & Energy editions: use the generic hook and validate the first agent with the business owner.",
            "src": H.get("src", [])}
    fills["industryHook"] = hook["hook"]
    sel = c["selectedUseCase"]
    first = {"useCase": sel.get("title"), "dailyDecision": sel.get("dailyDecision"), "playLine": _fill(A.get("firstAgent", ""), fills),
             "industryCandidates": H.get("firstAgents", []) if ou else [], "charter": ((pf.get("FRAME") or {}).get("charter") or ""),
             "src": ["positioningPlaybook.archetypes." + pkey + ".firstAgent", "IND." + ind, "FRAME.charter"]}

    # plays
    main_play = {k: v for k, v in (A.get("play") or {}).items() if k != "band"}
    plays: dict = {"copilotPowerBi": dict(main_play, frontDoorScale=fd_label)} if (c["usageObserved"] and fd.get("active") and pkey.startswith("CPB-")) else {"archetype": main_play}
    if c["acrObserved"]["dbx"] and (l12["dbx"] or 0) > 0:
        v = l12["dbx"] or 0
        band = "hi" if v >= cfg.get("tD", 250000) else "em" if v >= cfg.get("tE", 50000) else "lo"
        B = (PB.get("databricksBands") or {}).get(band) or {}
        plays["databricksBand"] = {"band": band, "label": B.get("label"), "play": B.get("play"), "src": B.get("src")}
    lens = c["dbxLens"] or {}
    if lens.get("code") in ("A", "B", "C", "X"):
        M = (PB.get("databricksMomentum") or {}).get(lens["code"]) or {}
        mlev = "high" if hi["fmod"] else "emerging" if (l12["fmod"] or 0) >= 50000 else "none"
        plays["databricksMomentum"] = {"code": lens["code"], "label": M.get("label"), "angle": ((M.get("anglesByModels") or {}).get(mlev) or M.get("angle")),
                                       "moves": M.get("moves", []), "watch": M.get("watch", []), "src": M.get("src")}
    fl = (pf.get("LENS_DEFAULT") or {}).get("fab") or {}
    if c["acrObserved"]["fab"] and (l12["fab"] or 0) >= fl.get("minFab", 25000) and (l12["dbx"] or 0) <= fl.get("maxDbx", 5000):
        seg = "F1" if (l12["fmod"] or 0) >= fl.get("aiBar", 50000) else "F2" if (c["fabQoq"] or 0) >= fl.get("growBar", 0.10) else "F3"
        F = (PB.get("fabricSegments") or {}).get(seg) or {}
        plays["fabricSegment"] = {"code": seg, "label": F.get("label"), "why": F.get("why"), "angle": F.get("angle"), "moves": F.get("moves", []), "watch": F.get("watch", []), "src": F.get("src")}
    ws = PB.get("whitespace") or {}
    white = []
    if c["usageObserved"]:
        if (hi["dbx"] or hi["fab"]) and not hi["fmod"]:
            white.append(ws.get("dataNoModels"))
        if hi["fmod"] and not hi["dbx"] and not hi["fab"]:
            white.append(ws.get("modelsNoData"))
        if hi["dbx"] and not hi["fab"]:
            white.append(ws.get("dbxNoFab"))
        if hi["fab"] and not hi["dbx"] and (l12["dbx"] or 0) > 0:
            white.append(ws.get("fabDbxSome"))
    plays["whitespace"] = [w for w in white if w]
    plays = {k: v for k, v in plays.items() if v}

    # commercial motion (internal, dated): the report's CM rules on what the input carries
    CM = PB.get("commercialMotions") or {}
    cs = c["copilotStudio"]
    pack_price = ((pf.get("SOURCES") or {}).get("csPackPrice") or 200)
    fdy_l12 = (l12["fmod"] or 0) + (l12["fsvc"] or 0)
    fdy_p = sum(o["foundry"] for o in c["foundryOpps"])
    gh = c["github"]
    wk = []
    if fdy_l12 >= 100000 or fdy_p >= 100000:
        wk.append("Foundry")
    if (cs["packs"] or 0) >= 5 or (cs["paygoL12"] or 0) >= 25000 or (cs["pipeline"] or 0) >= 100000:
        wk.append("Copilot Credits")
    if (gh.get("acrL12") or 0) >= 50000 or (gh.get("pipeline") or 0) >= 50000:
        wk.append("GitHub AI")
    base = fdy_l12 + (cs["paygoL12"] or 0) + (gh.get("acrL12") or 0) + (cs["packs"] or 0) * pack_price * 12
    gb = fdy_p >= 250000 or ((hi["fmod"] or c["hasHa"]) and fdy_p >= 100000)
    gb_build = not gb and (fdy_p >= 50000 or em["fmod"] or hi["fmod"])
    flex = "strong" if len(wk) >= 2 and base >= 250000 else "cand" if len(wk) >= 2 and base >= 100000 else "renew" if (cs["packs"] or 0) > 0 else "no"
    fx = flex in ("strong", "cand")
    ck = "both" if gb and fx else "gb" if gb else "flex" if fx else "renew" if flex == "renew" else "build" if gb_build else "none"
    mot = (CM.get("motions") or {}).get(ck) or {}
    why = []
    if gb:
        why.append(f"Foundry pipeline on open opportunities {fm(fdy_p)}" + (f"; Foundry models {c['acrTotal']['fmod']}" if hi["fmod"] else "") + ("; a Hosted Agents milestone" if c["hasHa"] else "") + ": Go Big wins the workload.")
    elif gb_build:
        why.append(f"Foundry is starting ({fm(fdy_l12) if c['acrObserved']['fmod'] else 'usage not observed'}; {fm(fdy_p)} pipeline): land the first workload with Go Big capacity and credits.")
    if wk:
        why.append(f"{len(wk)} Microsoft AI workload{'s' if len(wk) != 1 else ''} at scale ({', '.join(wk)})" + (": AI Flex Plan brings them under one commitment." if fx else "."))
    if cs["packs"]:
        why.append(f"{cs['packs']:g} Copilot Credit Packs today. " + (mot.get("one") if ck == "renew" else (CM.get("motions") or {}).get("renew", {}).get("one", "")))
    if c["renewOpps"]:
        why.append("A MACC renewal is open: build Foundry and AI Flex Plan into the commitment.")
    if ck == "none":
        why.append("No Microsoft AI workload at scale on what the input carries" + ("" if c["usageObserved"] else " (usage not observed: confirm before sizing anything)") + ".")
    commercial = {"key": ck, "label": mot.get("label"), "short": mot.get("short"), "one": mot.get("one"), "when": mot.get("when"), "why": why, "next": mot.get("next", []),
                  "workloads": wk, "window": CM.get("window", []), "guard": CM.get("guard", []), "verify": CM.get("verify"), "asOf": CM.get("asOf"),
                  "audience": "internal", "src": ["CM." + ck, "commOf", "GBF"]}

    # fit read (the report's fitOf) and pursue/park rules
    stage = c["stage"]
    tier = c["tierRank"] or 5
    agent_strong = hi["fmod"] or (stage == "production" and tier <= 4)
    agent_some = em["fmod"] or (l12["fmod"] or 0) >= 10000 or (cs["quarter"] or 0) >= 10000 or c["agent3"] > 0 or c["hasHa"]
    data_strong = hi["dbx"] or hi["fab"]
    if c["usageObserved"]:
        fk = "pursue" if agent_strong else "qualify" if data_strong else "explore" if (tier <= 4 or agent_some or stage != "exploring") else "low"
    else:
        fk = "qualify" if c["platformsInPlay"] or c["hasContext"] else "validate"
    FR = (PB.get("fitReads") or {}).get(fk) or {}
    signals_for, gaps = [], []
    if hi["fmod"]:
        signals_for.append(f"Foundry models {c['acrTotal']['fmod']}: usage at this scale usually means agents or AI apps are being built, so trust is the next gate.")
    if stage == "production":
        signals_for.append("Agents look to be in production: one registry, one identity and a failure-to-test loop become the asks.")
    if (cs["quarter"] or 0) >= 10000:
        signals_for.append("Copilot Studio makers are building agents outside Foundry, so registry and sprawl are live issues.")
    if hi["dbx"]:
        signals_for.append(f"Databricks {c['acrTotal']['dbx']}: the data platform is where agents will act, and where the agent-platform decision may be anchored.")
    if hi["fab"]:
        signals_for.append(f"Fabric {c['acrTotal']['fab']}: the semantic models are the business-meaning layer agents can reuse.")
    if fd.get("active"):
        signals_for.append(f"Front-door scale ({fd_label}): their people already work in Copilot and on the semantic models.")
    if not signals_for:
        signals_for.append("No usage signal above the emerging bar." if c["usageObserved"] else "Usage telemetry not observed: the read comes from the account context only.")
    if c["usageObserved"] and not agent_some:
        gaps.append("No agent signal in Azure consumption: agents may be built elsewhere (in a data platform, a SaaS vendor or another cloud). Finding out is the first discovery goal.")
    if data_strong and not agent_strong:
        gaps.append("Data platform scale without Foundry agents: the agent-platform decision is probably forming inside the data platform. Learn where before you pitch.")
    if agent_strong and not data_strong and c["usageObserved"]:
        gaps.append("Foundry usage without a large data platform on record: the agents\u2019 data may live elsewhere (another cloud, another warehouse, a SaaS system). Find where.")
    if lens.get("code") == "X":
        gaps.append("Databricks is contracting: find out why before using any growth angle.")
    if "fabricSegment" in plays:
        gaps.append("Azure consumption shows no Databricks. It cannot see other clouds or other warehouses (for example Snowflake): confirm where the data lives before assuming a Fabric-only estate.")
    gaps.append("Unknowns only discovery can answer: the sponsor, the timing, the decision forum and the agent platform of choice.")
    if not (c.get("deployment") or {}).get("confirmed"):
        gaps.insert(0, "No agent pilot or production agent is confirmed by dated evidence: ask which agent runs today, who owns it and what blocks it.")
    rules = PB.get("pursueOrPark") or {}
    rec = reconcile_recommendation(pf, c, fk)
    FRr = (PB.get("fitReads") or {}).get(rec["key"]) or {}
    fit_read = {"key": rec["key"], "label": rec["label"], "when": " ".join(rec["why"]), "signalsFor": signals_for, "gaps": gaps,
                "next": FRr.get("next") or rec["next"], "pursueWhen": rules.get("pursue", []), "parkWhen": rules.get("park", []), "rulesNote": rules.get("note", ""),
                "rulesRead": {"key": fk, "label": FR.get("label", fk.title()), "when": FR.get("when", "")},
                "usageIndicators": rec["usageIndicators"], "conditions": rec["conditions"],
                "pathwayKey": rec["key"], "agreesWithPathway": True, "reconciled": True,
                "src": ["FIT", "fitOf", "RULES", "deployment evidence"]}

    # objections to expect (the report's objectionsFor)
    OBJ = pf.get("OBJ") or {}
    ok = []
    if hi["dbx"] or c["lead"] == "dbx":
        ok.append("platform")
    if hi["fab"] or hi["dbx"]:
        ok.append("data")
    if hi["fmod"]:
        ok.append("tokens")
    ok += ["security", "wait", "landing"] if stage == "exploring" else ["roi"]
    if (cs["quarter"] or 0) >= 10000:
        ok.append("sprawl")
    if tier >= 3:
        ok.append("budget")
    seen: set = set()
    objections = []
    for k in ok:
        if k in OBJ and OBJ[k].get("hear") not in seen:
            seen.add(OBJ[k].get("hear"))
            objections.append({"key": k, "hear": str(OBJ[k].get("hear", "")).strip("\u201c\u201d\""), "reframe": OBJ[k].get("reframe", ""), "bring": OBJ[k].get("bring", ""), "proof": OBJ[k].get("proof", "")})
    objections = objections[:5]

    # discovery questions (the report's discSet: Seller Guide set, agent platform of choice, sponsor and timing)
    Q = pf.get("Q") or {}
    ou_pack = (PB.get("ouPacks") or {}).get(ou or "", {})
    reg = ou_pack.get("regulated") or {"who": c["indWho"], "metric": c["indMetric"], "phi": c["indSensitive"], "sensitive": c["indSensitive"]}
    qfill = {"who": reg["who"], "metric": reg["metric"], "phi": reg["phi"], "sensitive": reg["sensitive"]}
    g1 = list(Q.get("core") or [])
    g1 += list(Q.get("exploring") or []) if stage == "exploring" else []
    if hi["dbx"] or (c["lead"] == "dbx" and em["dbx"]):
        g1 += list(Q.get("dbx") or [])
    if hi["fab"] or c["lead"] == "fab":
        fq = (Q.get("fab") or {}).get(ou or "HLS")
        fq2 = (Q.get("fab2") or {}).get(ou or "HLS")
        if ou is None and fq:
            fq = {"q": f"Which of your semantic models do your {c['indModels']} trust most? That\u2019s usually where an agent should start.", "p": fq.get("p", "")}
            fq2 = None
        g1 += [x for x in (fq, fq2) if x]
    if hi["fmod"]:
        g1 += list(Q.get("mod") or [])
    if stage != "exploring":
        g1 += list(Q.get("production") or [])
    g1 += list(Q.get("close") or [])
    land = PB.get("agentPlatformOfChoice") or {}
    ask = [_fill(a, qfill) for a in land.get("ask") or []]
    if hi["dbx"] or em["dbx"]:
        ask.insert(2, land.get("askDatabricks", ""))
    if hi["fab"] or em["fab"]:
        ask.insert(2, land.get("askFabric", ""))
    seen_k: set = set()
    seen_t: set = set()

    def keep(q: str) -> bool:
        k = re.sub(r"[^a-z0-9]+", " ", q.lower().split("?")[0]).strip()
        if not k or k in seen_k:
            return False
        tp = [i for i, rx in enumerate(LANDSCAPE_TOPICS) if rx.search(q)]
        if any(i in seen_t for i in tp):
            return False
        seen_k.add(k)
        seen_t.update(tp)
        return True

    groups = [
        {"title": "The trust gap and their platforms", "subtitle": "From the Seller Guide, matched to their platforms and pathway.",
         "questions": [{"q": _fill(x["q"], qfill), "p": x.get("p", "")} for x in g1 if keep(_fill(x["q"], qfill))][:12], "src": "Q (discoveryFor)"},
        {"title": "Their agent platform of choice", "subtitle": "Azure consumption cannot see other clouds, SaaS vendors\u2019 agents or developer frameworks: ask, don\u2019t assume.",
         "questions": [{"q": q, "p": ""} for q in ask if q and keep(q)], "src": "s3:landscape ask"},
        {"title": "Sponsor, timing and the next step", "subtitle": "Proposed, to close the conversation and agree the next step.",
         "questions": [x for x in (PB.get("sponsorQuestions") or []) if keep(x["q"])], "src": "s3:discoveryGroups"},
    ]
    groups = [g for g in groups if g["questions"]]

    # win-back plays (agent platform of choice), starred when the account's usage or context supports them
    star = {0: hi["dbx"] or em["dbx"] or "databricks" in c["detected"] or "snowflake" in c["detected"],
            1: any(k in c["detected"] for k in ("salesforce", "servicenow", "sap", "workday")),
            2: "aws" in c["detected"] or "google" in c["detected"],
            3: (cs["quarter"] or 0) >= 10000 or "copilot-studio" in c["detected"],
            4: agent_strong, 5: False}
    winback = [dict(r, supported=bool(star.get(i))) for i, r in enumerate(land.get("table") or [])]

    # outreach: who to ask for, how to open
    OUT = PB.get("outreach") or {}
    buyers = (OUT.get("buyers") or {}).get("agentsStrong" if agent_strong else "dataStrong" if (data_strong or em["dbx"] or em["fab"]) else "early", [])
    opening = [_fill(x, fills) for x in OUT.get("open") or []]

    moves = PB.get("moves") or {}
    first_step = {"exploring": "Earn the intent: open on the trust gap, find the blocker, ask for two hours.",
                  "building": "Score the pilot that is blocked on trust against the five questions with security in the room: the scorecard is the success bar."}.get(stage) or \
        "Score an agent that is already live against the five questions \u2014 \u201cthe existing agent passes the five questions\u201d is the success bar."
    next_step = {"align": (moves.get("align") or {}).get("t", "The deeper look"), "first": first_step,
                 "leaveWith": (moves.get("align") or {}).get("d", ""), "fitNext": fit_read["next"], "realize": moves.get("realize", ""),
                 "src": ["motionFor", "FIT." + rec["key"]]}

    nar = A.get("narrative") or {}
    archetype_play = {"key": arch_key, "playbookKey": pkey, "contextInferred": arch_key.startswith("CTX-"), "label": A.get("label"), "def": A.get("def"),
                      "narrative": nar, "openingLine": A.get("openingLine"), "whyTrustedAgents": A.get("whyTrustedAgents"),
                      "deckVariant": A.get("deckVariant"), "edition": A.get("edition"), "src": A.get("src", [])}
    if archetype_play["contextInferred"]:
        archetype_play["note"] = "Usage telemetry was not observed: this play is the closest archetype for the platforms the context names. Confirm usage before you lean on it."

    return {
        "framework": {"schema": pf.get("schema"), "asOf": pf.get("asOf")},
        "archetypePlay": archetype_play,
        "frontDoorScale": front,
        "leadLayers": layers,
        "leadActs": lead_acts,
        "openingHook": hook,
        "firstAgent": first,
        "plays": plays,
        "proof": A.get("proof", []),
        "commercialMotion": commercial,
        "fitRead": fit_read,
        "objectionsToExpect": objections,
        "discoveryQuestions": groups,
        "winBackPlays": winback,
        "outreach": {"align": OUT.get("align", ""), "askFor": buyers, "open": opening},
        "callLog": PB.get("callLog") or {"title": "Call log", "fields": pf.get("CALL_LOG") or []},
        "masterSlides": {"deck": master_url, "acts": master},
        "nextStep": next_step,
        "customerFraming": PB.get("customerFraming") or (pf.get("FRAME") or {}).get("framing", ""),
        "_recommendation": rec,
    }


def analyze_account(
    inp: dict,
    pf: dict,
    kb: dict,
    industry_override: str = "",
    cut_override: str = "",
    pick_ref: str = "",
    confirmed: bool = False,
    input_notes: dict | None = None,
) -> tuple[dict, dict, dict]:
    """Run deterministic analysis and return (analysis, gaps_and_questions, engagement_brief)."""
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today_date = datetime.date.today()
    today_str = today_date.strftime("%d %b %Y").lstrip("0")

    cfg = pf.get("DEFAULT_CFG") or {}
    tD = cfg.get("tD", 250000)
    tF = cfg.get("tF", 250000)
    tM = cfg.get("tM", 250000)
    tE = cfg.get("tE", 50000)
    tC = cfg.get("tC", 10000)
    tCE = cfg.get("tCE", 1000)
    cPen = cfg.get("cPen", 0.8)
    pbi_high_bar = 10000
    pbi_mid_bar = 1000
    pbi_util_bar = 0.5

    customer = str(inp.get("customer") or (inp.get("account") or {}).get("name") or "Contoso Enterprise").strip()
    short_name = str(inp.get("shortName") or customer.split()[0]).strip()
    slug = str(inp.get("slug") or slugify(customer)).strip()
    acc_meta = inp.get("account") or {}
    ind_key = detect_industry(inp, industry_override)
    IND = INDUSTRY_LEXICON[ind_key]
    industry_label = str(inp.get("industry") or acc_meta.get("industry") or IND["label"]).strip()
    vertical_label = str(inp.get("vertical") or acc_meta.get("vertical") or industry_label).strip()
    region = str(inp.get("region") or acc_meta.get("region") or "North America").strip()
    brand_color = str(inp.get("brandColor") or "#5A2FC4").strip()

    corpus, discussions = collect_text_corpus(inp)
    primary_cut, roles_in_room, stakeholders = normalize_stakeholders(inp, ind_key)
    if cut_override and cut_override.lower() in VALID_CUTS:
        primary_cut = cut_override.lower()

    # ------------------------------------------------------------------ 1. Telemetry & Propensity
    acr = inp.get("acr") or {}
    signals_raw = inp.get("signals") or {}
    cp = inp.get("copilot") or {}
    pb = inp.get("powerbi") or {}
    months_raw = list(inp.get("months") or [])
    show_months = months_raw[-6:] if months_raw else []
    snapshots = dict((input_notes or {}).get("snapshots") or {})

    def has_series(s) -> bool:
        return bool(s) and any(v is not None for v in s)

    acr_observed = {k: has_series(acr.get(k)) for k in ("dbx", "fab", "fmod", "fsvc")}
    l12 = {
        k: (sum(v or 0 for v in (acr.get(k) or [])[-12:]) if acr_observed[k] else None)
        for k in ("dbx", "fab", "fmod", "fsvc")
    }
    acr_cov = {k: acr_coverage(acr.get(k), len(months_raw)) for k in ("dbx", "fab", "fmod", "fsvc")}
    has_any_acr = any(acr_observed.values())

    def acr_total(k: str) -> str:
        """An ACR total always travels with its coverage, e.g. '$305K over 5 of 12 months'."""
        return f"{fm(l12[k])} over {coverage_text(acr_cov[k])}"

    seats = last_non_null(cp.get("seats"))
    mau_c = last_non_null(cp.get("mau"))
    elig_iw = last_non_null(cp.get("eligibleIW")) or 0
    elig_edu = last_non_null(cp.get("eligibleEDU")) or 0
    elig = elig_iw + elig_edu
    has_copilot = seats is not None
    pen = (seats / elig) if (has_copilot and elig > 0) else None
    w2w = bool(has_copilot and seats > 0 and (cp.get("w2wPaid") or (pen is not None and pen >= cPen)))
    c_hi = bool(has_copilot and seats > 0 and (w2w or seats >= tC))
    c_em = bool(has_copilot and seats >= tCE)

    pbi_u = last_non_null(pb.get("mau"))
    has_pbi = pbi_u is not None
    pbi_util = (pbi_u / elig) if (has_pbi and elig > 0 and pbi_u > 0) else None
    p_hi = bool(has_pbi and (pbi_u >= pbi_high_bar or (pbi_u >= pbi_mid_bar and pbi_util is not None and pbi_util >= pbi_util_bar)))
    p_em = bool(has_pbi and pbi_u >= pbi_mid_bar)

    usage_observed = has_any_acr or has_copilot or has_pbi

    hi = {
        "dbx": bool(l12["dbx"] is not None and l12["dbx"] >= tD),
        "fab": bool(l12["fab"] is not None and l12["fab"] >= tF),
        "fmod": bool(l12["fmod"] is not None and l12["fmod"] >= tM),
        "fsvc": bool(l12["fsvc"] is not None and l12["fsvc"] >= tM),
        "m365": c_hi,
        "powerbi": p_hi,
    }
    em = {
        "dbx": bool(l12["dbx"] is not None and l12["dbx"] >= tE),
        "fab": bool(l12["fab"] is not None and l12["fab"] >= tE),
        "fmod": bool(l12["fmod"] is not None and l12["fmod"] >= tE),
        "fsvc": bool(l12["fsvc"] is not None and l12["fsvc"] >= tE),
        "m365": c_em,
        "powerbi": p_em,
    }

    # ------------------------------------------------------------------ 2. Platforms in play & Exclusions
    explicit_plats = [str(p).strip() for p in (inp.get("platformsInPlay") or []) if str(p).strip()]
    detected_keys: set[str] = set()
    platforms_in_play: list[str] = []
    seen_plat_names: set[str] = set()

    def register_platform(name: str, key: str):
        detected_keys.add(key)
        if name not in seen_plat_names:
            seen_plat_names.add(name)
            platforms_in_play.append(name)

    # First honor explicit platformsInPlay
    for ep in explicit_plats:
        matched = False
        for pname, pkey, rx in PLATFORM_PATTERNS:
            if re.search(rx, ep, re.I):
                register_platform(pname, pkey)
                matched = True
        if not matched and ep not in seen_plat_names:
            seen_plat_names.add(ep)
            platforms_in_play.append(ep)

    # Add from observed ACR / usage
    if (l12["dbx"] or 0) > 0:
        register_platform("Azure Databricks", "databricks")
    if (l12["fab"] or 0) > 0:
        register_platform("Microsoft Fabric", "fabric")
    if (l12["fmod"] or 0) > 0 or (l12["fsvc"] or 0) > 0:
        register_platform("Microsoft Foundry", "foundry")
    if (seats or 0) > 0:
        register_platform("Microsoft 365 Copilot", "m365")
    if (pbi_u or 0) > 0:
        register_platform("Power BI", "powerbi")

    # Add from corpus mentions (notes, chats, emails, opportunities)
    for pname, pkey, rx in PLATFORM_PATTERNS:
        if re.search(rx, corpus, re.I):
            register_platform(pname, pkey)

    exclude_vendors = [vname for vname, vkey in EXCLUDABLE_VENDORS if vkey not in detected_keys]

    # ------------------------------------------------------------------ 3. Archetype, Tier, Front Door, Lenses, Pathway
    arch_map = pf.get("ARCH") or {}
    fd_map = pf.get("FD") or {}
    tier_map = pf.get("TIER") or {}
    cpb_lead = pf.get("CPB_LEAD") or {}

    H_core = sum(1 for k in ("dbx", "fab", "fmod") if hi[k])
    E_core = sum(1 for k in ("dbx", "fab", "fmod") if em[k])
    H4 = H_core + (1 if c_hi else 0)

    def ratio_lead() -> str:
        d = l12["dbx"] or 0
        f = l12["fab"] or 0
        if d >= 2 * f:
            return "dbx"
        if f >= 2 * d:
            return "fab"
        return "dual"

    if usage_observed:
        if H_core == 3:
            lead = ratio_lead()
            base_key = {"dbx": "TRI-DBX", "fab": "TRI-FAB", "dual": "TRI-DUAL"}[lead]
        elif hi["dbx"] and hi["fmod"]:
            base_key, lead = "DBX-MOD", "dbx"
        elif hi["fab"] and hi["fmod"]:
            base_key, lead = "FAB-MOD", "fab"
        elif hi["dbx"] and hi["fab"]:
            base_key, lead = "DATA-DUAL", ratio_lead()
        elif hi["dbx"]:
            base_key, lead = "DBX-ONLY", "dbx"
        elif hi["fab"]:
            base_key, lead = "FAB-ONLY", "fab"
        elif hi["fmod"]:
            base_key, lead = "MOD-FIRST", "mod"
        elif E_core > 0 or c_em or c_hi:
            base_key = "EMERGING"
            if E_core > 0:
                vals = {"dbx": l12["dbx"] or 0, "fab": l12["fab"] or 0, "fmod": l12["fmod"] or 0}
                best = max(vals, key=vals.get)
                lead = "mod" if best == "fmod" else best
            else:
                lead = "new"
        else:
            base_key, lead = "BELOW", "new"

        fd_key = "both" if (w2w and p_hi) else "w2w" if w2w else "pbi" if p_hi else "cpl" if c_hi else "none"
        if fd_key != "none":
            dl = (
                ratio_lead()
                if (hi["dbx"] and hi["fab"])
                else "dbx"
                if hi["dbx"]
                else "fab"
                if hi["fab"]
                else "mod"
                if hi["fmod"]
                else "core"
            )
            arch_key = "CPB-" + dl.upper()
            if dl != "core":
                lead = dl
        else:
            arch_key = base_key

        arch_info = arch_map.get(arch_key) or {"label": arch_key, "def": "", "edition": ""}
        tier_rank = 1 if H4 >= 3 else 2 if H4 == 2 else 3 if H4 == 1 else 4 if (E_core > 0 or c_em) else 5
        tier_label = tier_map.get(str(tier_rank), f"Tier {tier_rank}")
        fd_raw = fd_map.get(fd_key)
        fd_lbl = fd_raw.get("label", "Not yet at front-door scale") if isinstance(fd_raw, dict) else (str(fd_raw) if fd_raw else "Not yet at front-door scale")
        front_door = {
            "key": fd_key,
            "label": fd_lbl,
            "active": fd_key != "none",
        }
    else:
        # Context-inferred graceful fallback — ZERO fabricated telemetry!
        has_dbx_ctx = "databricks" in detected_keys
        has_fab_ctx = "fabric" in detected_keys
        has_mod_ctx = "foundry" in detected_keys
        if has_dbx_ctx and has_fab_ctx:
            lead = "dual"
            arch_key = "CTX-DUAL"
            arch_lbl = "Context-Inferred · Databricks & Fabric (usage unobserved)"
            arch_def = "Data platforms inferred from meetings/notes without ACR telemetry. Confirm spend, Unity Catalog setup, and Power BI/Copilot adoption in discovery."
        elif has_dbx_ctx:
            lead = "dbx"
            arch_key = "CTX-DBX"
            arch_lbl = "Context-Inferred · Databricks-led (usage unobserved)"
            arch_def = "Databricks estate inferred from meetings/notes without ACR telemetry. Confirm lakehouse scale, Genie usage, and M365 Copilot footprint in discovery."
        elif has_fab_ctx:
            lead = "fab"
            arch_key = "CTX-FAB"
            arch_lbl = "Context-Inferred · Fabric-led (usage unobserved)"
            arch_def = "Fabric/OneLake estate inferred from meetings/notes without ACR telemetry. Confirm OneLake semantic models and Foundry adoption in discovery."
        elif has_mod_ctx:
            lead = "mod"
            arch_key = "CTX-MOD"
            arch_lbl = "Context-Inferred · Foundry-active (usage unobserved)"
            arch_def = "Foundry / AI activity inferred from notes without ACR telemetry. Confirm model volume, hosting architecture, and underlying data platforms."
        else:
            lead = "new"
            arch_key = "CTX-NEW"
            arch_lbl = "Context-Inferred · Early Discovery (usage unobserved)"
            arch_def = "No ACR or M365 telemetry provided and data platform lead is not yet confirmed. Open with the trust gap and estate landscape questions."
        base_key = arch_key
        arch_info = {"label": arch_lbl, "def": arch_def, "edition": "Context-inferred narrative (confirm telemetry)"}
        tier_rank = None
        tier_label = "Unobserved — confirm usage signals in discovery"
        front_door = {"key": "unobserved", "label": "Unobserved — confirm Copilot seats & Power BI scale", "active": False}

    # Primary data platform string
    if lead == "dbx":
        primary_data_platform = "databricks"
    elif lead == "fab":
        primary_data_platform = "fabric"
    elif lead == "dual":
        primary_data_platform = "dual"
    elif "snowflake" in detected_keys:
        primary_data_platform = "snowflake"
    elif "fabric" in detected_keys:
        primary_data_platform = "fabric"
    elif "databricks" in detected_keys:
        primary_data_platform = "databricks"
    else:
        primary_data_platform = "unconfirmed"

    # Databricks & Fabric Growth Lenses
    lens_def = pf.get("LENS_DEFAULT") or {}
    lens_names = pf.get("LENS_NAME") or {"A": "Accelerating", "B": "Growing", "C": "Early signal", "X": "Contracting"}
    fseg_names = pf.get("FSEG") or {"F1": "AI-active Fabric", "F2": "Growing, AI-light", "F3": "Steady or contracting"}

    dbx_qoq = compute_qoq(acr.get("dbx")) if acr_observed["dbx"] else None
    fab_qoq = compute_qoq(acr.get("fab")) if acr_observed["fab"] else None
    fmod_qoq = compute_qoq(acr.get("fmod")) if acr_observed["fmod"] else None

    if acr_observed["dbx"] and (l12["dbx"] or 0) > 0:
        dvals = [v or 0 for v in (acr.get("dbx") or [])]
        d_run = sum(dvals[-3:]) * 4 if len(dvals) >= 3 else (l12["dbx"] or 0)
        d_add = (sum(dvals[-3:]) - sum(dvals[-6:-3])) * 4 if len(dvals) >= 6 else 0
        d_up = up_months_recent(dvals)
        dc = lens_def.get("dbx") or {}
        if dbx_qoq is not None and dbx_qoq < -0.05:
            dbx_lens_code = "X"
        elif d_run >= dc.get("minRun", 100000) and ((dbx_qoq or 0) >= dc.get("qoqA", 0.15) or d_add >= dc.get("addA", 250000)) and d_up >= dc.get("upA", 3):
            dbx_lens_code = "A"
        elif d_run >= dc.get("minRun", 100000) and ((dbx_qoq or 0) >= dc.get("minQoQ", 0.10) or d_add >= dc.get("minAdd", 50000)):
            dbx_lens_code = "B"
        elif d_run >= dc.get("earlyRun", 25000) and (dbx_qoq or 0) >= dc.get("earlyQoQ", 0.30):
            dbx_lens_code = "C"
        else:
            dbx_lens_code = "B" if (dbx_qoq or 0) >= 0 else "X"
        dbx_lens = {
            "code": dbx_lens_code,
            "label": lens_names.get(dbx_lens_code, dbx_lens_code),
            "runRate": round(d_run),
            "qoq": dbx_qoq,
            "upMonths": d_up,
        }
    else:
        dbx_lens = {
            "code": "N/A",
            "label": "Unobserved — confirm in discovery" if not usage_observed else "Below lens threshold",
            "runRate": None,
            "qoq": None,
            "upMonths": None,
        }

    if acr_observed["fab"] and (l12["fab"] or 0) >= (lens_def.get("fab") or {}).get("minFab", 25000):
        fc = lens_def.get("fab") or {}
        if (l12["fmod"] or 0) >= fc.get("aiBar", 50000):
            fab_lens_code = "F1"
        elif (fab_qoq or 0) >= fc.get("growBar", 0.10):
            fab_lens_code = "F2"
        else:
            fab_lens_code = "F3"
        fab_lens = {
            "code": fab_lens_code,
            "label": fseg_names.get(fab_lens_code, fab_lens_code),
            "l12": round(l12["fab"] or 0),
            "qoq": fab_qoq,
        }
    else:
        fab_lens = {
            "code": "N/A",
            "label": "Unobserved — confirm in discovery" if not usage_observed else "Below lens threshold",
            "l12": None,
            "qoq": None,
        }

    # Pipeline & Opportunities normalization
    raw_opps = inp.get("opportunities") or inp.get("pipeline") or []
    opps: list[dict] = []
    for o in raw_opps:
        name = str(o.get("name") or o.get("opportunity") or "Untitled Opportunity").strip()
        wls = o.get("workloads") or []
        if isinstance(wls, str):
            wls = [w.strip() for w in wls.split(",") if w.strip()]
        progs = list(o.get("programs") or [])
        ta_tagged = bool(o.get("taTagged") or any("trusted agents" in str(p).lower() for p in progs))
        is_comm = bool(re.search(r"\bMACC\b|renewal|\bEA\b|unified support", name + " " + " ".join(wls), re.I))
        opps.append({
            "number": str(o.get("number") or ""),
            "name": name,
            "stage": str(o.get("stage") or "Active"),
            "foundry": float(o.get("foundry") or 0),
            "fabric": float(o.get("fabric") or 0),
            "databricks": float(o.get("databricks") or 0),
            "total": float(o.get("total") or o.get("foundry") or 0),
            "hostedAgents": int(o.get("hostedAgents") or 0),
            "workloads": wls,
            "programs": progs,
            "taTagged": ta_tagged,
            "kind": "commercial" if is_comm else "workload",
        })
    foundry_opps = [o for o in opps if o["foundry"] > 0 or o["hostedAgents"] > 0 or re.search(r"foundry|agent", o["name"], re.I)]
    comm_opps = [o for o in opps if o["kind"] == "commercial"]
    macc_opps = [o for o in opps if re.search(r"\bMACC\b", o["name"] + " " + " ".join(o["workloads"]), re.I)]
    renew_opps = [o for o in macc_opps if re.search(r"renew", o["name"] + " " + " ".join(o["workloads"]), re.I)]
    untagged_foundry = [o for o in foundry_opps if not o["taTagged"]]

    # Agent maturity stage + Propensity outreach pathway
    agent3 = sum(sum(v or 0 for v in (signals_raw.get(s) or [])[-3:]) for s in ("Foundry Agent", "Azure Agent Service"))
    # agent run counts are a count, never dollars
    runs3 = sum(sum(v or 0 for v in (vals or [])[-3:]) for k, vals in (inp.get("signalCounts") or {}).items() if re.search(r"agent", k, re.I))
    has_ha = any(o["hostedAgents"] > 0 for o in opps)
    has_agent_opps = any(re.search(r"\bagent", o["name"], re.I) or "Hosted Agents" in o["workloads"] for o in opps)

    # usage indicators: what telemetry and pipeline show (a propensity read, not proof of a deployment)
    closed_month = months_raw[-1] if months_raw else str(inp.get("closedThrough") or "")
    closed_lbl = month_label(closed_month) if months_raw else closed_month
    usage_why: list[str] = []
    if usage_observed and front_door["active"]:
        fd_bits = []
        if seats is not None and front_door["key"] in ("both", "w2w", "cpl"):
            fd_bits.append(f"{fmt_num(seats)} paid Copilot seats" + (" (snapshot)" if snapshots.get("copilot.seats") else ""))
        if pbi_u is not None and front_door["key"] in ("both", "pbi"):
            fd_bits.append(f"{fmt_num(pbi_u)} monthly users" + (" (snapshot)" if snapshots.get("powerbi.mau") else ""))
        usage_why.append(f"{front_door['label']} (front-door scale)" + (f", {'; '.join(fd_bits)}" if fd_bits else ""))
    for k, nm in (("dbx", "Azure Databricks"), ("fab", "Microsoft Fabric"), ("fmod", "Foundry models")):
        if hi[k]:
            usage_why.append(f"{nm} {acr_total(k)}, above the $250K high bar")
    if agent3 > 0:
        usage_why.append(f"Foundry Agent Service billing {fm(agent3)} over the 3 closed months to {closed_lbl} (telemetry)")
    if runs3 > 0:
        usage_why.append(f"Foundry agent runs: {fmt_num(runs3)} over the 3 closed months to {closed_lbl} (a count, not dollars)")
    if fmod_qoq is not None and abs(fmod_qoq) >= 0.10:
        small = (l12["fmod"] or 0) < 10000
        usage_why.append(f"Foundry models {fmt_pct(fmod_qoq)} quarter-on-quarter" + (f", from a small base ({acr_total('fmod')})" if small else ""))
    if not usage_observed:
        usage_why.append("No ACR or M365/Power BI telemetry attached: the read comes from the account context only")

    if usage_observed:
        if front_door["active"] or H4 >= 2 or (hi["fmod"] and (has_agent_opps or agent3 > 0 or runs3 > 0)):
            usage_key = "pursue"
        elif H4 == 1 or E_core > 0 or c_em or has_agent_opps:
            usage_key = "qualify"
        else:
            usage_key = "explore"
    else:
        usage_key = "qualify" if (platforms_in_play or discussions or opps) else "validate"
    usage_strength = {"pursue": "Strong", "qualify": "Moderate", "explore": "Light", "validate": "Not observed"}.get(usage_key, "Light")

    # confirmed deployment: dated, non-negated statements and agent telemetry; MSX pipeline supports readiness only
    dep_ev, dep_skipped = deployment_evidence(discussions)
    if agent3 > 0:
        dep_ev.append({"kind": "telemetry", "source": "Agent telemetry", "title": "Foundry Agent Service billing", "date": closed_month,
                       "quote": f"Foundry Agent Service billed {fm(agent3)} over the 3 closed months to {closed_lbl}: agents run in Azure, "
                                "but run counts do not show which use case runs or whether it is in production."})
    if runs3 > 0:
        dep_ev.append({"kind": "telemetry", "source": "Agent telemetry", "title": "Foundry agent runs", "date": closed_month, "unit": "runs",
                       "quote": f"Foundry agents recorded {fmt_num(runs3)} runs over the 3 closed months to {closed_lbl} (a count, not dollars): agents run in Azure, "
                                "but run counts do not show which use case runs or whether it is in production."})
    for o in opps:
        if o["hostedAgents"] > 0 or re.search(r"\bagent", o["name"], re.I) or "Hosted Agents" in o["workloads"]:
            dep_ev.append({"kind": "pipeline", "source": "MSX", "title": o["name"], "date": "",
                           "quote": f"{o['name']} ({o['stage']})" + (", Hosted Agents milestone" if o["hostedAgents"] > 0 else "")})
    dep_kinds = {e["kind"] for e in dep_ev}
    if "production" in dep_kinds:
        maturity_stage, maturity_label, dep_label = "production", "In production", "In production (dated evidence)"
    elif "pilot" in dep_kinds:
        maturity_stage, maturity_label, dep_label = "building", "Building agents", "Building agents: pilots or prototypes (dated evidence)"
    elif "telemetry" in dep_kinds:
        maturity_stage, maturity_label, dep_label = "building", "Building agents", "Building: agents run in Azure (telemetry); use case not confirmed"
    elif "planned" in dep_kinds:
        maturity_stage, maturity_label, dep_label = "exploring", "Exploring (pilot planned)", "Exploring: an agent pilot is planned (dated); none confirmed running"
    elif "pipeline" in dep_kinds:
        maturity_stage, maturity_label, dep_label = "exploring", "Exploring (agent opportunity open)", "Exploring: an agent opportunity is open in MSX; no pilot confirmed"
    else:
        maturity_stage, maturity_label, dep_label = "exploring", "Exploring (no agent pilot confirmed)", "Not confirmed: no dated evidence of an agent pilot or production agent"
    pilot_cue = bool(dep_kinds & {"pilot", "planned", "telemetry", "production"})
    deployment = {
        "stage": maturity_stage,
        "label": dep_label,
        "confirmed": maturity_stage != "exploring",
        "agentInitiative": bool(dep_kinds),
        "evidence": dep_ev[:6],
        "notConfirmed": dep_skipped,
        "rule": "A pilot or production claim needs a dated, non-negated statement (Work IQ, meeting notes) or agent telemetry. "
                "Meeting titles, hypotheses, plans and run counts alone do not confirm one; an MSX opportunity supports readiness, not deployment.",
    }

    # ------------------------------------------------------------------ 4. Estate Rows (6 tiles)
    def six_slice(series):
        if not series:
            return []
        return [None if x is None else round(x, 2) for x in series[-6:]]

    as_of = f" as of {closed_lbl}" if closed_lbl else ""

    def lvl_str(obs: bool, h: bool, e: bool) -> str:
        if not obs:
            return "unobserved"
        return "high" if h else "emerging" if e else "low"

    estate_rows = [
        {
            "key": "copilot",
            "label": "Microsoft 365 Copilot",
            "what": "Paid seats" + (" · snapshot" if snapshots.get("copilot.seats") else ""),
            "snapshot": bool(snapshots.get("copilot.seats")),
            "unit": "seats",
            "observed": has_copilot,
            "series": six_slice(cp.get("seats")),
            "latest": seats,
            "l12": None,
            "level": lvl_str(has_copilot, c_hi, c_em),
            "sub": (
                "; ".join(
                    x
                    for x in [
                        f"{pen * 100:.0f}% of {fmt_num(elig)} eligible" if pen is not None else None,
                        f"{fmt_num(mau_c)} MAU" if mau_c is not None else None,
                        "Wall-to-wall" if w2w else None,
                    ]
                    if x
                )
                or ("Snapshot paid seat count" + as_of if snapshots.get("copilot.seats") else "Observed paid seat count")
                if has_copilot
                else "Unobserved — confirm paid M365 Copilot seats and wall-to-wall coverage"
            ),
            "source": "M365 Copilot" if has_copilot else "Confirm in discovery",
        },
        {
            "key": "powerbi",
            "label": "Power BI",
            "what": "Monthly active users" + (" · snapshot" if snapshots.get("powerbi.mau") else ""),
            "snapshot": bool(snapshots.get("powerbi.mau")),
            "unit": "users",
            "observed": has_pbi,
            "series": six_slice(pb.get("mau")),
            "latest": pbi_u,
            "l12": None,
            "level": lvl_str(has_pbi, p_hi, p_em),
            "sub": (
                (f"{pbi_util * 100:.0f}% of eligible seats; " if pbi_util is not None else "") + "28-day unique active users"
                + (f" (snapshot{as_of})" if snapshots.get("powerbi.mau") else "")
                if has_pbi
                else "Unobserved — confirm Power BI monthly active users and trusted semantic models"
            ),
            "source": "Azure Data Insights" if has_pbi else "Confirm in discovery",
        },
    ]

    acr_defs = [
        ("fmod", "Foundry Models", "Azure OpenAI, Anthropic & Foundry models", fmod_qoq),
        ("fsvc", "Foundry Services", "AI Search, Document Intelligence, Language", compute_qoq(acr.get("fsvc")) if acr_observed["fsvc"] else None),
        ("fab", "Microsoft Fabric", "Fabric capacity, OneLake & Power BI Premium", fab_qoq),
        ("dbx", "Azure Databricks", "Databricks units & lakehouse compute", dbx_qoq),
    ]
    for k, lbl, desc, qv in acr_defs:
        obs = acr_observed[k]
        estate_rows.append({
            "key": k,
            "label": lbl,
            "what": "Monthly ACR",
            "unit": "$",
            "observed": obs,
            "series": six_slice(acr.get(k)),
            "latest": last_non_null(acr.get(k)) if obs else None,
            "l12": round(l12[k]) if obs and l12[k] is not None else None,
            "coverage": acr_cov[k] if obs else None,
            "qoq": qv,
            "level": lvl_str(obs, hi[k], em[k]),
            "sub": (
                acr_total(k) + ("" if acr_cov[k]["complete"] else " (months without a value are not observed, not zero)")
                + (f"; {fmt_pct(qv)} QoQ" if qv is not None else "") + f"; {desc}"
                if obs
                else f"Unobserved — confirm {lbl} usage in discovery ({desc})"
            ),
            "source": "CAIP ACR" if obs else "Confirm in discovery",
        })

    # ------------------------------------------------------------------ 5. Positioning, Lead Line, Talk Track, Compete Stances
    if front_door["active"] and arch_key in cpb_lead:
        lead_line = cpb_lead[arch_key]
    elif lead == "dbx":
        lead_line = "Keep your lakehouse. Bring in your business meaning. Trust every agent."
    elif lead == "fab":
        lead_line = "Your gold already lives in OneLake. Extend your semantic models into trusted agents."
    elif lead == "dual":
        lead_line = "Two data platforms, one business meaning, one enterprise trust boundary."
    elif lead == "mod":
        lead_line = "Agents are only as valuable as they are trusted — close the trust gap to reach production."
    else:
        lead_line = "Start with the trust gap, not the tech — draw one enterprise boundary around your people."

    talk_parts = []
    if front_door["active"]:
        if front_door["key"] == "both":
            talk_parts.append(
                f"Your people already work in Microsoft 365 Copilot ({fmt_num(seats)} paid seats, wall-to-wall) and run the business on Power BI ({fmt_num(pbi_u)} monthly users)."
            )
        elif front_door["key"] == "w2w":
            talk_parts.append(f"Your people already work wall-to-wall in Microsoft 365 Copilot ({fmt_num(seats)} seats).")
        elif front_door["key"] == "pbi":
            talk_parts.append(f"Your business already runs on Power BI ({fmt_num(pbi_u)} monthly users).")
        else:
            talk_parts.append(f"{fmt_num(seats)} of your people already work in Microsoft 365 Copilot.")

    if lead == "dbx":
        dbx_note = ""  # ACR figures are internal: never in a line said to the customer
        talk_parts.append(
            f"Keep your Azure Databricks lakehouse{dbx_note} under Unity Catalog — Gold stays where it is. Anchor agent trust at the enterprise layer: Microsoft Foundry hosts agents in your preferred framework with Entra Agent ID, Genie joins the Foundry Toolbox as a governed tool, and Power BI semantic models carry agreed business meaning into Microsoft 365 Copilot and Teams."
        )
    elif lead == "fab":
        fab_note = ""
        talk_parts.append(
            f"Your data and semantic models already sit on OneLake{fab_note}. Fabric IQ and Foundry IQ bring agreed business meaning and permission-aware policies into Microsoft Foundry hosted agents, governed end-to-end by Entra Agent ID and Agent 365 and published directly into Microsoft 365 Copilot."
        )
    elif lead == "dual":
        talk_parts.append(
            "Keep both Databricks and Fabric: define the business once in your semantic models, unify access logically through OneLake without ETL copies, and place Genie, Fabric data agents, and custom agents behind one Foundry Toolbox, one Entra identity plane, and one Agent 365 registry."
        )
    elif lead == "mod":
        mod_note = ""
        talk_parts.append(
            f"You are already building on Microsoft Foundry{mod_note}. The blocker to production is rarely the model — it is trust: identity, guarded tool responses, business-rubric release gates, and runtime fleet governance in Agent 365."
        )
    else:
        talk_parts.append(
            "Ask which pilot leadership would ship tomorrow if they fully trusted it. Together with your business, data, security, and AI leaders we can map the estate, score the five CISO trust questions, and charter agent number one."
        )
    talk_parts.append("Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.")
    talk_track_60s = " ".join(talk_parts)

    # Layer-by-layer competitive stances
    compete_stances = [
        {
            "layer": "Where people work",
            "stance": "LEAD",
            "play": (
                f"Start from front-door scale ({front_door['label']}): publish Foundry agents once into Microsoft 365 Copilot and Teams with identity, guardrails, and Trust Profile intact."
                if front_door["active"]
                else "Publish trusted Foundry agents once into Microsoft 365 Copilot and Teams: a plug-in answers from one silo; a trusted agent decides across systems inside the trust boundary."
            ),
        },
        {
            "layer": "Identity & Control Plane (Entra + Agent 365)",
            "stance": "LEAD",
            "play": "Draw the trust boundary around people, not a single data platform: Entra Agent ID + Conditional Access per agent, two identities verified on every call, and Agent 365 governing every agent at runtime with Purview and Defender.",
        },
        {
            "layer": "Agent Runtime & Tools (Foundry + Toolbox)",
            "stance": "LEAD + COEXIST" if lead in ("dbx", "dual") or any(k in detected_keys for k in ("snowflake", "salesforce", "aws", "google")) else "LEAD",
            "play": (
                "Lead with Microsoft Foundry Hosted Agents (bring LangGraph, Agent Framework, or custom harnesses). Wrap Databricks Genie, Fabric data agents, and partner agents as governed tools in one Foundry Toolbox over MCP/A2A."
                if lead in ("dbx", "dual")
                else "Lead with Microsoft Foundry Hosted Agents and one reusable Enterprise Toolbox so every team shares governed, OBO-authenticated tools with zero secrets in code."
            ),
        },
        {
            "layer": "Business Context (Microsoft IQ & Semantic Models)",
            "stance": "LEAD",
            "play": "Reuse the Power BI semantic models executives already trust, extend with Fabric IQ ontology, pair with permission-aware Foundry IQ policy retrieval and Work IQ — never redefine business KPIs twice.",
        },
        {
            "layer": "Data Estate (OneLake & Data Platforms)",
            "stance": "COEXIST" if lead in ("dbx", "dual") else "LEAD" if lead == "fab" else "DISCOVER",
            "play": (
                "Keep Gold in Azure Databricks under Unity Catalog. Mirror the Unity Catalog into OneLake (shortcuts read Delta tables in place — no data copied) as an option, not a prerequisite."
                if lead in ("dbx", "dual")
                else "OneLake unifies Fabric, mirrored databases, and cloud shortcuts with Direct Lake and OneLake security — zero hand-built ETL pipelines."
                if lead == "fab"
                else "Discover where agent #1's data lives and how many extracts exist today; connect in place first and add OneLake shortcuts/mirroring where cross-source context is needed."
            ),
        },
    ]

    # Add Win-Back stance if AWS Bedrock or Google Vertex are explicitly in play
    if "aws" in detected_keys or "google" in detected_keys:
        cloud_names = [n for n, k in (("AWS Bedrock", "aws"), ("Google Cloud Vertex", "google")) if k in detected_keys]
        compete_stances.append({
            "layer": f"Multi-Cloud Agents ({' & '.join(cloud_names)})",
            "stance": "WIN-BACK + COEXIST",
            "play": "Never attack a cloud they chose. Keep existing cloud agents as governed A2A tools behind the Foundry Toolbox and Azure AI Gateway, and win net-new enterprise agents on complete operating path (identity, context, evaluations, Go Big + AI Flex Plan commercials).",
        })

    # Platform coexistence cards from kb-bundle kit.agentPlatforms
    kb_kit = kb.get("kit") or {}
    kb_agent_plats = {p["key"]: p for p in (kb_kit.get("agentPlatforms") or [])}
    plat_key_map = {
        "m365": "microsoft-365",
        "fabric": "fabric-data-agents",
        "databricks": "databricks",
        "snowflake": "snowflake",
        "salesforce": "salesforce",
        "servicenow": "servicenow",
        "sap": "sap",
        "workday": "workday",
        "epic": "epic",
        "aws": "cloud-agents",
        "google": "cloud-agents",
        "foundry": "custom",
    }
    platform_coexistence = []
    seen_kb_keys: set[str] = set()
    for dk in detected_keys:
        mk = plat_key_map.get(dk)
        if mk and mk in kb_agent_plats and mk not in seen_kb_keys:
            seen_kb_keys.add(mk)
            p = kb_agent_plats[mk]
            platform_coexistence.append({
                "key": mk,
                "name": p.get("name"),
                "vendor": p.get("vendor"),
                "plain": p.get("plain"),
                "governedAs": p.get("governedAs"),
            })

    # ------------------------------------------------------------------ 6. Acts 1-7 Ranking & Learn Sections
    act_scores = {n: {"act": n, "group": g, "name": nm, "pts": 0, "why": []} for n, g, nm in ACTS_META}

    def boost(act_n: int, pts: int, reason: str):
        act_scores[act_n]["pts"] += pts
        if reason not in act_scores[act_n]["why"]:
            act_scores[act_n]["why"].append(reason)

    boost(1, 2, "Every enterprise agent requires an isolated hosted runtime and its own Entra Agent ID.")
    if hi["fmod"] or "foundry" in detected_keys or re.search(r"langgraph|crewai|framework|hosted", corpus, re.I):
        boost(1, 3, "Active model/framework usage — move prototypes onto Foundry Hosted Agents without rewriting code.")
    if has_ha:
        boost(1, 2, "Hosted Agents milestones already active in MSX pipeline.")

    boost(2, 2, "Combine data across systems under the signed-in user's permissions via reusable Toolbox tools.")
    if hi["dbx"] or "databricks" in detected_keys:
        boost(2, 3, "Azure Databricks in play — keep Unity Catalog gold tables and wrap Genie as a governed Toolbox tool.")
    if hi["fab"] or "fabric" in detected_keys:
        boost(2, 3, "Microsoft Fabric in play — reuse OneLake semantic models and Fabric IQ ontology.")
    if p_hi or p_em or "powerbi" in detected_keys:
        boost(2, 1, "Power BI semantic models carry trusted KPI definitions directly into agents.")

    if hi["fmod"] or re.search(r"accuracy|rubric|eval|quality|hallucinat|test", corpus, re.I):
        boost(3, 3, "Prove answer quality on a domain rubric and golden dataset as a mandatory release gate.")
    else:
        boost(3, 1, "Establish a repeatable quality bar before pilots move to production.")

    boost(4, 2, f"{IND['reg']} requires enforced guardrails at input, tool call, tool response, and output.")
    if re.search(r"ciso|phi|pii|dlp|redaction|prompt injection|froze|blocked|security|approval", corpus, re.I) or ind_key in ("health", "financial", "energy"):
        boost(4, 3, "Security/CISO scrutiny raised — prove tool-response masking, prompt shields, and human approval on writes.")

    if front_door["active"] or c_em or "m365" in detected_keys:
        boost(5, 3, "Microsoft 365 Copilot & Teams are the front door — publish once with Trust Profile intact.")
    else:
        boost(5, 1, "Contrast ad-hoc plug-ins against a trusted agent published once to Copilot and Teams.")

    if hi["fmod"] or re.search(r"token|cost|budget|spend|optimiz|ptu|model router", corpus, re.I):
        boost(6, 3, "Token spend & model right-sizing in focus — show the Optimize loop comparing cost vs. rubric quality.")
    else:
        boost(6, 1, "Turn live misses into regression tests and safely promote improved versions.")

    boost(7, 2, "One Agent 365 registry, Conditional Access, Defender, Purview, and one-click kill switch across all agents.")
    if re.search(r"shadow|sprawl|registry|kill switch|fleet|agent 365|unapproved|budget", corpus, re.I) or maturity_stage == "production":
        boost(7, 3, "Shadow-agent sprawl and fleet governance explicitly surfaced in account context.")

    ranked_order = sorted(act_scores.values(), key=lambda x: (-x["pts"], x["act"]))
    top3_acts = {x["act"] for x in ranked_order[:3]}
    next2_acts = {x["act"] for x in ranked_order[3:5]}
    recommended_acts = []
    for n in range(1, 8):
        row = act_scores[n]
        emph = "Lead" if n in top3_acts else "Support" if n in next2_acts else "Later"
        recommended_acts.append({
            "act": n,
            "group": row["group"],
            "name": row["name"],
            "emphasis": emph,
            "score": row["pts"],
            "why": row["why"],
        })

    recommended_learn_sections = ["opening"] + [f"act{a['act']}" for a in recommended_acts if a["emphasis"] in ("Lead", "Support")] + ["next-steps"]

    # ------------------------------------------------------------------ 7. Candidate Use Cases (4+) & Selection
    org_iq_name = f"{customer} IQ"
    toolbox_name = f"{customer} Toolbox"
    templates = USE_CASE_TEMPLATES.get(ind_key, USE_CASE_TEMPLATES["generic"])
    input_ucs = list(inp.get("candidateUseCases") or [])

    def build_evidence(kw_rx: str) -> list[dict]:
        evs: list[dict] = []
        for o in opps:
            if re.search(kw_rx, o["name"] + " " + " ".join(o["workloads"]), re.I):
                evs.append({"source": "MSX", "text": f"{o['name']} ({o['stage']})", "ref": o["number"]})
        for d in discussions:
            if re.search(kw_rx, d["title"] + " " + d["summary"], re.I):
                snippet = d["summary"][:160].rstrip(".") + ("..." if len(d["summary"]) > 160 else "")
                evs.append({"source": d["channel"], "text": f"{d['title']}: {snippet}", "ref": d["date"]})
        if not evs:
            evs.append({"source": "Industry Hypothesis", "text": f"Tailored {industry_label} pattern aligned to {customer}'s trust boundary and platforms — validate with business sponsor.", "ref": "Confirm in discovery"})
        return evs[:3]

    candidates: list[dict] = []
    # Normalize any user/orchestrator-provided candidateUseCases first
    for idx, u in enumerate(input_ucs, 1):
        uc_id = str(u.get("id") or f"uc-{idx}")
        rs = int(u.get("runSeconds") or 42)
        if rs < 15:
            rs = 40
        bp = u.get("businessPlugin") or {}
        hm = u.get("heroMetric") or {}
        candidates.append({
            "id": uc_id,
            "title": str(u.get("title") or f"{customer} Trusted Agent #{idx}"),
            "agentName": str(u.get("agentName") or u.get("title") or f"{short_name} Trusted Agent"),
            "persona": str(u.get("persona") or stakeholders[0]["role"]),
            "businessOutcome": str(u.get("businessOutcome") or "Accelerate frontline decisions with measurable business impact."),
            "technicalOutcome": str(u.get("technicalOutcome") or f"Foundry Hosted Agent with Entra Agent ID, {toolbox_name} governed connectors, and enforced guardrails."),
            "heroMetric": {
                "label": str(hm.get("label") or "Decision cycle time"),
                "before": str(hm.get("before") or "35 min"),
                "after": str(hm.get("after") or "5 min"),
            },
            "dailyDecision": str(u.get("dailyDecision") or "Synthesize cross-system context into one cited, approval-gated action."),
            "runSeconds": rs,
            "orgIqName": str(u.get("orgIqName") or org_iq_name),
            "businessPlugin": {
                "name": str(bp.get("name") or f"{org_iq_name} — {u.get('title') or 'Operations'} Plugin"),
                "owner": str(bp.get("owner") or IND["ownerDept"]),
                "skills": list(bp.get("skills") or ["context-brief-builder", "policy-guard-check", "human-approval-router"]),
            },
            "toolboxName": toolbox_name,
            "platforms": list(u.get("platforms") or platforms_in_play[:5]),
            "actsFocus": list(u.get("actsFocus") or [1, 2, 4, 5]),
            "whyThem": str(u.get("whyThem") or f"Connects {customer}'s core platforms under one enterprise trust boundary."),
            "valueMap": list(u.get("valueMap") or []),
            "evidence": list(u.get("evidence") or [{"source": "Account Context", "text": "Provided in engagement input", "ref": ""}]),
            "selected": False,
        })
        candidates[-1]["evidenceStatus"] = str(u.get("evidenceStatus") or evidence_status(candidates[-1]["evidence"]))
        acts = derive_actions(dict(u, businessPlugin=candidates[-1]["businessPlugin"]), candidates[-1]["persona"])
        if acts:
            candidates[-1]["actions"] = acts

    # Supplement from industry templates until we have at least 4 rich candidates
    used_titles = {c["title"].lower() for c in candidates}
    scored_tpls = []
    for order_i, tpl in enumerate(templates):
        if tpl["title"].lower() in used_titles:
            continue
        evs = build_evidence(tpl["keywords"])
        real_ev = sum(1 for e in evs if e["source"] != "Industry Hypothesis")
        scored_tpls.append((real_ev, order_i, tpl, evs))
    scored_tpls.sort(key=lambda x: (-x[0], x[1]))

    for _real_ev, _oi, tpl, evs in scored_tpls:
        if len(candidates) >= 4:
            break
        uc_id = f"uc-{len(candidates) + 1}"
        plats_uc = [p for p in platforms_in_play if p in ("Azure Databricks", "Microsoft Fabric", "Power BI", "Microsoft 365 Copilot", "Microsoft Foundry", "Epic", "GitHub", "Snowflake", "Salesforce", "ServiceNow", "SAP")][:5]
        if not plats_uc:
            plats_uc = ["Microsoft Foundry", "Microsoft 365 Copilot", "Power BI", "Agent 365"]
        candidates.append({
            "id": uc_id,
            "title": tpl["title"],
            "agentName": tpl["agentName"],
            "persona": tpl["persona"],
            "businessOutcome": tpl["businessOutcome"],
            "technicalOutcome": tpl["technicalOutcome"],
            "heroMetric": dict(tpl["heroMetric"]),
            "dailyDecision": tpl["dailyDecision"],
            "runSeconds": int(tpl["runSeconds"]),
            "orgIqName": org_iq_name,
            "businessPlugin": {
                "name": f"{org_iq_name} — {tpl['pluginSuffix']}",
                "owner": IND["ownerDept"],
                "skills": list(tpl["skills"]),
            },
            "toolboxName": toolbox_name,
            "platforms": plats_uc,
            "actsFocus": list(tpl["actsFocus"]),
            "whyThem": f"Directly addresses {customer}'s priorities by uniting {', '.join(plats_uc[:3])} through {toolbox_name} under {org_iq_name}.",
            "valueMap": list(tpl["valueMap"]),
            "evidence": evs,
            "selected": False,
            "evidenceStatus": evidence_status(evs),
        })

    # Pick selectedUseCase
    sel_idx = 0
    if pick_ref:
        pref = str(pick_ref).strip().lower()
        for i, c in enumerate(candidates):
            if c["id"].lower() == pref or str(i + 1) == pref or pref in c["title"].lower():
                sel_idx = i
                break
    candidates[sel_idx]["selected"] = True
    sel_full = candidates[sel_idx]

    selected_use_case = {
        "id": sel_full["id"],
        "title": sel_full["title"],
        "businessOutcome": sel_full["businessOutcome"],
        "technicalOutcome": sel_full["technicalOutcome"],
        "heroMetric": dict(sel_full["heroMetric"]),
        "dailyDecision": sel_full["dailyDecision"],
        "runSeconds": sel_full["runSeconds"],
        "orgIqName": sel_full["orgIqName"],
        "businessPlugin": dict(sel_full["businessPlugin"]),
        "persona": sel_full.get("persona"),
        "evidenceStatus": sel_full.get("evidenceStatus", "hypothesis"),
    }
    if sel_full.get("actions"):
        selected_use_case["actions"] = dict(sel_full["actions"])

    # ------------------------------------------------------------------ 8. Conversational Discovery Questions (CISO 5 + Acts 1-7)
    discovery_questions: list[dict] = []
    seen_q: set[str] = set()

    def add_q(q_text: str, category: str, ciso_q: str, act_ref: str, role_tag: str, listen_for: str):
        clean_q = q_text.strip()
        if clean_q not in seen_q:
            seen_q.add(clean_q)
            discovery_questions.append({
                "question": clean_q,
                "category": category,
                "cisoRef": ciso_q,
                "actRef": act_ref,
                "orgTag": role_tag,
                "listenFor": listen_for,
            })

    # CISO 5 questions anchored conversationally
    add_q(
        f"When someone asks an agent about {IND['who']} data today, how do you guarantee it sees only what that specific person is allowed to see — never a shared service account?",
        "CISO 5 Questions", "Q1 · Access", "Acts 1–2", "Security",
        "Shared service principals, duplicated extracts, or missing OBO token propagation.",
    )
    add_q(
        f"If a downstream system accidentally returns stray {IND['sensitive']} in a tool response, what stops the agent from reading or repeating it?",
        "CISO 5 Questions", "Q2 · Sensitive Data", "Acts 2 & 4", "Security",
        "Prompt-only rules vs. enforced tool-response redaction and masking at the source.",
    )
    add_q(
        "Suppose an uploaded PDF or external record carries a hidden instruction telling the agent to email data out or trigger a write — what catches it outside the prompt?",
        "CISO 5 Questions", "Q3 · Manipulation", "Act 4", "Security",
        "Absence of prompt shields, egress allowlists, or mandatory human approval on writes.",
    )
    add_q(
        "Before your team updates a prompt, tool, or model, how do business experts prove the agent's answers are still right — and stay right next month?",
        "CISO 5 Questions", "Q4 · Correctness", "Acts 3 & 6", "Quality & Risk",
        "Ad-hoc happy-path demos instead of golden sets, rubrics, and CI/CD release gates.",
    )
    add_q(
        "Once agents are live across Microsoft, data platforms, and employee laptops, where is the single list of owners, sponsors, and the one switch to stop a rogue agent?",
        "CISO 5 Questions", "Q5 · Governance", "Act 7", "Executive",
        "Fragmented vendor consoles and unowned departmental pilots.",
    )

    # Platform & role tailored conversational prompts
    if lead in ("dbx", "dual") or "databricks" in detected_keys:
        add_q(
            f"For teams already using Databricks Genie or notebooks on gold tables, how should agents outside Databricks reuse those assets without copying data or redefining {IND['metric']}?",
            "Data & Context", "Q1 · Access", "Act 2", "Data",
            "Friction between Unity Catalog tables, Power BI semantic models, and duplicate metric definitions.",
        )
        add_q(
            "Which Power BI semantic models already sit on top of your Databricks gold tables and are trusted by executives every Monday morning?",
            "Data & Context", "Q4 · Correctness", "Act 2", "Data",
            "Fastest path to ground agent #1 in trusted business meaning via Fabric IQ.",
        )
    if lead in ("fab", "dual") or "fabric" in detected_keys:
        add_q(
            f"Which OneLake semantic models do {IND['models']} already treat as the single source of truth for {IND['metric']}?",
            "Data & Context", "Q4 · Correctness", "Act 2", "Data",
            "Identifies the exact semantic model and Fabric IQ ontology anchor for the first agent.",
        )
    add_q(
        "Which existing agent prototypes or frameworks (LangGraph, Agent Framework, custom Python/.NET) would your engineers love to move to production if security and hosting were already solved?",
        "Build & Runtime", "Q1 · Access", "Act 1", "Engineering",
        "Validates Build Your Way (Foundry Hosted Agents) and removes rewrite fears.",
    )
    add_q(
        "Where do your people already expect answers every day — Microsoft 365 Copilot, Teams, or an operational app — and what would make them trust an agent's recommendation enough to act on it?",
        "Business Value", "Q5 · Governance", "Act 5", "Business",
        "Confirms front-door channel and human-in-the-loop approval UX.",
    )
    add_q(
        "Which model providers are teams calling today, who sets token spend limits per agent or team, and how do you test a lower-cost model without risking quality?",
        "Optimize & FinOps", "Q4 · Correctness", "Acts 6–7", "Engineering",
        "Opens Azure AI Gateway budgets, Foundry Optimize, and PTU/AI Flex Plan commercial framing.",
    )
    add_q(
        "If we spent two days together with business, data, security, and AI leaders to score your trust bar and charter one high-value agent, which daily decision would leadership pick first?",
        "Workshop Bridge", "All 5 Questions", "Close", "Executive",
        "Direct bridge into the 2-Day Trusted Agents Strategy Workshop.",
    )

    # ------------------------------------------------------------------ 9. Objections & Ignite Nov 2026 Status
    pf_obj = pf.get("OBJ") or {}
    obj_keys = []
    if lead in ("dbx", "dual") or any(k in detected_keys for k in ("snowflake", "salesforce", "aws", "google")):
        obj_keys.append("platform")
    if lead in ("dbx", "fab", "dual"):
        obj_keys.append("data")
    obj_keys.extend(["security", "roi"])
    if hi["fmod"] or re.search(r"token|cost|budget|spend|ptu", corpus, re.I):
        obj_keys.append("tokens")
    if re.search(r"sprawl|shadow|registry", corpus, re.I) or maturity_stage != "exploring":
        obj_keys.append("sprawl")
    if maturity_stage == "exploring":
        obj_keys.extend(["wait", "landing"])
    obj_keys.append("budget")

    objections_to_prepare = []
    for ok in dict.fromkeys(obj_keys):
        if ok in pf_obj:
            row = pf_obj[ok]
            objections_to_prepare.append({
                "key": ok,
                "hear": str(row.get("hear") or "").strip("\u201c\u201d\""),
                "reframe": row.get("reframe", ""),
                "bring": row.get("bring", ""),
                "proof": row.get("proof", ""),
            })
    # Append 2 tactical Ignite vNext objections from sellerGuide (egress + per-agent spend)
    sg_objs = (kb.get("sellerGuide") or {}).get("objections") or []
    for extra in sg_objs[:2]:
        objections_to_prepare.append({
            "key": "ignite-vnext",
            "hear": str(extra.get("q") or "").strip("\u201c\u201d\""),
            "reframe": str(extra.get("reframe") or ""),
            "bring": str(extra.get("bring") or ""),
            "proof": str(extra.get("proof") or ""),
        })

    # ------------------------------------------------------------------ 10. Commercials, IP Library & Guardrails
    comm_kb = kb.get("commercials") or {}
    ip_kb = kb.get("ipLibrary") or {}

    gb_levers = []
    gb_why = []
    if (l12["fmod"] or 0) > 0 or foundry_opps:
        gb_levers.append("paygo")
        gb_why.append("Foundry model usage or active pipeline qualifies for PAYGO empowerment on GPT-5/GPT-6 (verify current EmpGuide terms).")
    if foundry_opps or has_ha or maturity_stage != "exploring":
        gb_levers.extend(["caco", "ede"])
        gb_why.append("Active agent workloads fit Agent Build credits (SS-CACO 33% up to $500K) and Factory / Agents EDE delivery support.")
    if re.search(r"\bptu\b|provisioned|token spend|steady|predictable", corpus, re.I) or hi["fmod"]:
        gb_levers.append("ptu")
        gb_why.append("Predictable or high-volume inference warrants PTU reservation sizing after right-sizing via Optimize.")
    if not gb_levers:
        gb_levers = ["paygo", "caco"]
        gb_why.append("Open with one high-value agentic workflow backed by PAYGO empowerment and Agent Build credits.")
    gb_levers = list(dict.fromkeys(gb_levers))
    gb_fit = "Strong" if (hi["fmod"] or len(foundry_opps) >= 1) else "Good" if (em["fmod"] or pilot_cue) else "Early"

    # AI Flex Plan eligible workloads
    flex_workloads = []
    if (l12["fmod"] or 0) > 0 or "foundry" in detected_keys:
        flex_workloads.append("Microsoft Foundry (Models & Agent Service)")
    if (seats or 0) > 0 or "m365" in detected_keys:
        flex_workloads.append("Microsoft 365 Copilot / Copilot Credits")
    if "github" in detected_keys:
        flex_workloads.append("GitHub Copilot")
    if (l12["fab"] or 0) > 0 or "fabric" in detected_keys:
        flex_workloads.append("Microsoft Fabric / Fabric IQ (confirm eligibility)")

    flex_path = "renewal" if renew_opps else "macc" if macc_opps else "confirm"
    flex_fit = "Strong" if len(flex_workloads) >= 2 else "Possible" if len(flex_workloads) == 1 else "Later"
    flex_why = []
    if flex_workloads:
        flex_why.append(f"{len(flex_workloads)} AI workloads in play: {', '.join(flex_workloads)}.")
    if renew_opps:
        flex_why.append("MACC renewal open in MSX — ideal timing to confirm MCA-E and structure one AI Flex Plan.")
    elif macc_opps:
        flex_why.append("Open MACC opportunity — confirm MCA-E vs. EA mid-term path with AE and CE.")
    else:
        flex_why.append("Confirm MACC agreement type (MCA-E vs. EA) and renewal window with the AE and CE before positioning.")

    mcem_stage = (
        "Listen & Consult -> Inspire & Design"
        if maturity_stage == "exploring"
        else "Inspire & Design -> Empower & Achieve"
        if maturity_stage == "building"
        else "Realize Value -> Manage & Optimize"
    )

    # IP recommendations from ip-library.json
    tags = {"always", maturity_stage, ind_key}
    if hi["dbx"] or em["dbx"] or "databricks" in detected_keys:
        tags.add("dbx")
    if hi["fab"] or em["fab"] or "fabric" in detected_keys:
        tags.add("fab")
    if hi["fmod"] or em["fmod"] or "foundry" in detected_keys:
        tags.add("fmod")
    if p_hi or p_em or "powerbi" in detected_keys:
        tags.add("pbi")
    if c_hi or c_em or "m365" in detected_keys:
        tags.add("copilot")
    if ind_key in ("health", "financial", "energy"):
        tags.add("regulated")
    if re.search(r"cost|token|spend|finops|budget", corpus, re.I) or hi["fmod"]:
        tags.add("cost")

    ip_recs = []
    for ip in ip_kb.get("ips") or []:
        matched = [t for t in (ip.get("fit") or []) if t in tags]
        if matched:
            ip_recs.append({
                "key": ip.get("key"),
                "name": ip.get("name"),
                "kind": ip.get("kind"),
                "owner": ip.get("owner"),
                "status": ip.get("status"),
                "stages": ip.get("stages") or [],
                "what": ip.get("what"),
                "how": ip.get("how"),
                "links": ip.get("links") or [],
                "matchedTags": matched,
                "score": len(matched) + (3 if "always" in matched else 0),
            })
    ip_recs.sort(key=lambda r: (min(r["stages"] or [9]), -r["score"]))
    ip_recs = ip_recs[:10]

    commercial_plays = {
        "asOf": comm_kb.get("asOf", "Nov 2026"),
        "goBig": {
            "fit": gb_fit,
            "levers": gb_levers,
            "why": gb_why,
        },
        "aiFlexPlan": {
            "fit": flex_fit,
            "path": flex_path,
            "workloads": flex_workloads,
            "why": flex_why,
            "aeCeQuestions": [
                "Is the account currently on MCA-E or EA, and where does the MACC sit?",
                "When does the MACC term renew, and is the renewal already being shaped?",
                "What is the current ACD? (At 15%+, there is no incremental Flex discount and Deal Desk engages.)",
                "Which AI services beyond Foundry are planned: M365 Copilot Credits, GitHub Copilot, Security Copilot, Fabric IQ?",
            ],
        },
        "mcemStage": mcem_stage,
        "workshopBridge": f"2-Day Trusted Agents Strategy Workshop for {customer} — Day 1: Trust Boundary & CISO 5-Question Scorecard; Day 2: {org_iq_name} Architecture, {toolbox_name} Reuse & Agent #1 Charter.",
        "msxTagging": {
            "program": TA_SALES_PROGRAM,
            "openFoundryCount": len(foundry_opps),
            "taggedCount": sum(1 for o in foundry_opps if o["taTagged"]),
            "untagged": [o["number"] or o["name"] for o in untagged_foundry],
            "requestText": (
                f"Hi team — we are running the Trusted Agents narrative with {customer}. "
                f"Please add the MSX Sales Program '{TA_SALES_PROGRAM}' to these open Foundry opportunities so GBB can support and track the motion: "
                + (", ".join(f"{o['name']} ({o['number']})" if o["number"] else o["name"] for o in untagged_foundry) if untagged_foundry else "all upcoming Foundry agent opportunities")
                + "."
            ),
        },
    }

    # Guardrails merged from propensity-framework & kb-bundle
    guardrails = list(pf.get("GUARDRAILS") or [])
    for g in (kb_kit.get("guardrails") or []):
        if g not in guardrails and len(guardrails) < 12:
            guardrails.append(g)

    # ------------------------------------------------------------------ 11. Context Gaps & Validation Questions
    gaps: list[str] = list(inp.get("gaps") or [])
    if not has_any_acr:
        gaps.append("ACR consumption series (Databricks, Fabric, Foundry Models, Foundry Services) not supplied — confirm platform spend and growth trajectory in discovery.")
    if not has_copilot:
        gaps.append("Microsoft 365 Copilot seat count / wall-to-wall status unobserved — confirm licensed footprint and Copilot Chat adoption.")
    if not has_pbi:
        gaps.append("Power BI monthly active users unobserved — confirm which executive semantic models exist and where they sit.")
    if not opps:
        gaps.append("No MSX opportunities supplied — confirm active Foundry/Fabric/MACC pipeline and apply Sales Program 'AI Apps GBB | Trusted Agents'.")
    if not discussions:
        gaps.append("No Work IQ meeting/chat/email notes supplied — pull recent customer threads or add call notes before finalizing.")
    if not inp.get("audience") or not (inp.get("audience") or {}).get("stakeholders"):
        gaps.append("Named customer stakeholders not provided — replace placeholder names with actual meeting attendees before generating slides or 3D demo.")
    if not renew_opps and not macc_opps:
        gaps.append("MACC / MCA-E contract vehicle status unconfirmed — verify with AE and CE prior to commercial discussions.")

    open_questions = list(inp.get("openQuestions") or [])
    for g in gaps[:5]:
        if g not in open_questions:
            open_questions.append(g)

    validation_questions = [
        {
            "id": "vq-usecase",
            "question": f"Which of the {len(candidates)} proposed Trusted Agent use cases should anchor the customer story (currently defaulted to '{selected_use_case['title']}')?",
            "options": [f"{c['id']}: {c['title']} ({c['heroMetric']['label']}: {c['heroMetric']['before']} -> {c['heroMetric']['after']}, ~{c['runSeconds']}s)" for c in candidates],
        },
        {
            "id": "vq-audience",
            "question": f"Confirm the primary meeting room cut ('{primary_cut}') and actual stakeholder names/roles (currently {len(stakeholders)} roles mapped).",
            "options": list(VALID_CUTS),
        },
        {
            "id": "vq-platforms",
            "question": f"Confirm platforms in play ({', '.join(platforms_in_play) or 'none confirmed yet'}) and vendors to exclude from customer slides ({', '.join(exclude_vendors[:6])}).",
            "options": ["Confirmed as detected", "Add or remove platforms before building slides/3D demo"],
        },
        {
            "id": "vq-next-skill",
            "question": "Once validated, which downstream deliverable(s) should we generate next from engagement-brief.json?",
            "options": [
                "trusted-agents-3d-experience (Customer-safe 7-Act 3D Experience, Microsoft Learn drawer built in)",
                "trusted-agents-curated-walkthrough (Interactive walkthrough curated to this customer's scenario)",
                "trusted-agents-workshop-builder (2-Day Strategy Workshop Package)",
            ],
        },
    ]

    # ------------------------------------------------------------------ 12. Context Summary
    sources_used = [s.get("name") for s in (inp.get("sources") or []) if s.get("name")]
    if not sources_used:
        if discussions:
            sources_used.append("Meeting notes / Work IQ context")
        if opps:
            sources_used.append("MSX Opportunities")
        if usage_observed:
            sources_used.append("Propensity Usage / ACR Signals")
        if not sources_used:
            sources_used.append("Seller account prompt")

    customer_goals = list(inp.get("customerGoals") or [])
    if not customer_goals:
        customer_goals = [
            f"Move {customer}'s highest-value AI agent pilots into trusted production under one enterprise governance model.",
            f"Unify business meaning across {', '.join(platforms_in_play[:3]) or 'existing data platforms'} without duplicating data or security policies.",
            "Deliver decision-ready agents inside Microsoft 365 Copilot and Teams with clear ROI and predictable AI spend.",
        ]

    pain_points = list(inp.get("painPoints") or [])
    if not pain_points:
        pain_points = [
            "Pilot agents stalled in security review due to shared identities and unverified tool-response guardrails.",
            "Fragmented data silos and duplicated KPI definitions slow down frontline operational decisions.",
            "Lack of unified fleet visibility, quality release gates, and token spend governance.",
        ]

    context_summary = {
        "sourcesUsed": sources_used,
        "customerGoals": customer_goals,
        "painPoints": pain_points,
        "openQuestions": open_questions,
        "activeOpportunities": [
            {
                "number": o["number"],
                "name": o["name"],
                "stage": o["stage"],
                "foundry": o["foundry"],
                "total": o["total"],
                "taTagged": o["taTagged"],
                "workloads": o["workloads"],
            }
            for o in opps
        ],
    }

    # ------------------------------------------------------------------ 12b. Walkthrough Intent (pre-fills the curated walkthrough interview)
    wt_in = inp.get("walkthrough") if isinstance(inp.get("walkthrough"), dict) else {}
    cut_minutes = {"exec": 30, "business": 30, "data": 45, "security": 45, "tech": 60, "full": 90}
    try:
        time_budget = int(wt_in.get("timeBudgetMinutes") or (inp.get("meeting") or {}).get("minutes") or cut_minutes.get(primary_cut, 45))
    except (TypeError, ValueError):
        time_budget = cut_minutes.get(primary_cut, 45)
    time_budget = max(10, min(240, time_budget))
    lead_ranked = sorted([a for a in recommended_acts if a["emphasis"] == "Lead"], key=lambda a: (-a["score"], a["act"]))
    focus_acts = [int(a) for a in (wt_in.get("focusActs") or []) if str(a).isdigit() and 1 <= int(a) <= 7] or [a["act"] for a in lead_ranked]
    proof_lib = {
        1: ("a1-build", "Bring your own framework and model: the agent runs as a hosted agent with its own Entra Agent ID", r"framework|langgraph|crewai|prototype|rewrit|hosted"),
        2: ("a2-toolbox", f"Stop rewiring every agent: point-to-point connections collapse into one governed {toolbox_name}", r"silo|copy|copies|semantic|databricks|fabric|power bi|kpi|connector|mcp|reconcil"),
        3: ("a3-gate", "Below the bar, it does not ship: the agent passes the business rubric before every release", r"quality|accura|eval|rubric|gate|test|hallucinat"),
        4: ("a4-nearmiss", "The near miss: sensitive data in a tool response is caught and masked before the model sees it", r"ciso|secur|phi|pii|redact|guardrail|froze|frozen|blocked|identit|principal"),
        5: ("a5-publish", "Publish once to Microsoft 365 Copilot and Teams with the trust profile intact", r"copilot|teams|front door|adoption|publish"),
        6: ("a6-optimize", "A better version earns its place: the same quality bar at a lower cost per decision", r"cost|token|spend|budget|optimi"),
        7: ("a7-fleet", "See every agent: one registry, an owner for each, and a way to stop any of them", r"shadow|registry|sprawl|kill switch|fleet|governance"),
    }
    seller_why = re.compile(r"MSX|ACR|pipeline|milestone|\$|propensity|opportunit", re.I)
    proof_moments = [m for m in (wt_in.get("proofMoments") or []) if isinstance(m, dict) and m.get("moment")]
    if not proof_moments:
        for act_n in focus_acts:
            beat, moment, rx = proof_lib[act_n]
            row = next((a for a in recommended_acts if a["act"] == act_n), {"why": []})
            why = next((p for p in pain_points + customer_goals if re.search(rx, p, re.I)), "") or next((w for w in row["why"] if not seller_why.search(w)), "")
            proof_moments.append({"act": act_n, "beat": beat, "moment": moment, "why": why})

    pbi_in = wt_in.get("powerBiModels") or (inp.get("powerbi") or {}).get("models") or inp.get("semanticModels") or []
    power_bi_models = []
    for m in pbi_in if isinstance(pbi_in, list) else []:
        if isinstance(m, str) and m.strip():
            power_bi_models.append({"name": m.strip(), "source": "input"})
        elif isinstance(m, dict) and str(m.get("name") or "").strip():
            power_bi_models.append({**{k: m[k] for k in ("name", "sitsOn", "owner", "measures") if m.get(k)}, "source": m.get("source") or "input"})

    dbx_in = "databricks" in detected_keys or lead in ("dbx", "dual")
    fab_in = "fabric" in detected_keys or lead in ("fab", "dual")
    pbi_in_play = "powerbi" in detected_keys or bool(p_hi or p_em)
    if dbx_in and fab_in:
        one_lake_join = "Mirrored Azure Databricks catalog in OneLake: Unity Catalog tables are read in place through shortcuts, nothing is copied"
    elif dbx_in:
        one_lake_join = "Azure Databricks stays the lakehouse under Unity Catalog; a mirrored catalog in OneLake is an option, not a prerequisite"
    elif fab_in:
        one_lake_join = "Native OneLake: the data and semantic models already live there, read with Direct Lake"
    else:
        one_lake_join = "Connect in place first; add OneLake shortcuts or mirroring where cross-source context is needed"
    fabric_context = {
        "primaryDataPlatform": primary_data_platform,
        "narrativeLead": lead,
        "databricksInPlay": dbx_in,
        "fabricInPlay": fab_in,
        "powerBiInPlay": pbi_in_play,
        "oneLakeJoin": one_lake_join,
        "fabricIq": (
            "Extend the Power BI semantic models into a Fabric IQ ontology so every agent reads the same business meaning"
            if pbi_in_play or fab_in
            else "Confirm where the business definitions live before showing Fabric IQ"
        ),
    }
    data_estate_play = next((c["play"] for c in compete_stances if c["layer"].startswith("Data Estate")), "")
    positioning_stance = {
        "stance": {"dbx": "coexist", "fab": "extend", "dual": "unify", "mod": "harden", "new": "discover"}.get(lead, "discover"),
        "headline": lead_line,
        "customerLine": "Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.",
        "dataEstate": data_estate_play,
    }
    walkthrough = {
        "audienceCut": primary_cut,
        "timeBudgetMinutes": time_budget,
        "focusActs": focus_acts,
        "recommendedLearnSections": recommended_learn_sections,
        "proofMoments": proof_moments,
        "powerBiModels": power_bi_models,
        "fabricContext": fabric_context,
        "positioningStance": positioning_stance,
    }
    if pbi_in_play and not power_bi_models and not any(re.search(r"semantic model", g, re.I) for g in gaps):
        gaps.append("Name the Power BI semantic models the walkthrough should show (none supplied) and where each one sits.")
    validation_questions.append({
        "id": "vq-walkthrough",
        "question": (
            f"Confirm the walkthrough intent: {primary_cut} cut in about {time_budget} minutes, proof moments on Acts "
            f"{', '.join(str(a) for a in focus_acts)}, and the Power BI models to show "
            f"({', '.join(m['name'] for m in power_bi_models) or 'none named yet'})."
        ),
        "options": ["Confirmed as proposed", "Change the time budget, proof moments or models before building"],
    })

    # ------------------------------------------------------------------ 12c. Usage read -> clarifying questions -> positioning (framework v2)
    ou, hook_key = hook_industry(ind_key, inp)
    ou_pack = ((pf.get("positioningPlaybook") or {}).get("ouPacks") or {}).get(ou or "", {})
    fab_q = (ou_pack.get("fabQuestion") or {}).get("q") or f"Which of your semantic models do your {IND['models']} trust most? That\u2019s usually where an agent should start."
    cs_in = inp.get("copilotStudio") if isinstance(inp.get("copilotStudio"), dict) else {}
    cs_sig = signals_raw.get("Copilot Studio") or []
    cs_quarter = cs_in.get("quarterAcr")
    if cs_quarter is None and cs_sig:
        cs_quarter = sum(v or 0 for v in cs_sig[-3:])
    copilot_studio = {
        "observed": bool(cs_in) or bool(cs_sig),
        "quarter": float(cs_quarter or 0),
        "packs": float(cs_in.get("packs") or 0),
        "paygoL12": float(cs_in.get("paygoL12") or 0),
        "pipeline": float(cs_in.get("pipeline") or 0),
    }
    macc_in = inp.get("macc") if isinstance(inp.get("macc"), dict) else {}
    macc_status = str(macc_in.get("status") or "").strip().lower()
    macc_norm = {"status": "Y" if macc_status in ("y", "yes", "true", "in place", "active") else "N" if macc_status in ("n", "no", "false", "none") else None,
                 "renews": str(macc_in.get("renews") or "").strip() or None}
    hi_mom = [q for k, q in (("dbx", dbx_qoq), ("fab", fab_qoq), ("fmod", fmod_qoq)) if hi[k] and q is not None]
    if not hi_mom:
        hi_mom = [q for k, q in (("dbx", dbx_qoq), ("fab", fab_qoq), ("fmod", fmod_qoq)) if em[k] and q is not None]
    ctx_read = {
        "l12": l12, "acrObserved": acr_observed, "hi": hi, "em": em, "usageObserved": usage_observed,
        "hasCopilot": has_copilot, "seats": seats, "elig": elig, "pen": pen, "w2w": w2w, "w2wPaid": bool(cp.get("w2wPaid")),
        "hasPbi": has_pbi, "pbiU": pbi_u, "pbiUtil": pbi_util, "pHi": p_hi,
        "dbxQoq": dbx_qoq, "fabQoq": fab_qoq, "fmodQoq": fmod_qoq, "dbxLens": dbx_lens,
        "opps": opps, "foundryOpps": foundry_opps, "renewOpps": renew_opps, "maccOpps": macc_opps, "hasHa": has_ha, "agent3": agent3,
        "detected": detected_keys, "copilotStudio": copilot_studio, "macc": macc_norm,
        "github": inp.get("github") if isinstance(inp.get("github"), dict) else {},
        "stage": maturity_stage, "deployment": deployment,
        "usageKey": usage_key, "usageStrength": usage_strength, "usageWhy": usage_why,
        "acrTotal": {k: (acr_total(k) if acr_observed[k] else None) for k in ("dbx", "fab", "fmod", "fsvc")}, "acrCov": acr_cov,
        "snapshots": snapshots, "mauC": mau_c,
        "tierRank": tier_rank, "H4": H4 if usage_observed else 0, "momentum": (sum(hi_mom) / len(hi_mom)) if hi_mom else None,
        "fills": {"fabQuestion": fab_q},
        "ou": ou, "hookKey": hook_key, "industryLabel": industry_label,
        "indWho": IND["who"], "indMetric": IND["metric"], "indSensitive": IND["sensitive"], "indModels": IND["models"],
        "archKey": arch_key, "frontDoor": front_door, "lead": lead, "selectedUseCase": selected_use_case,
        "recommendedActs": recommended_acts, "platformsInPlay": platforms_in_play, "hasContext": bool(discussions or opps or platforms_in_play),
    }
    usage_read = read_usage(pf, ctx_read)
    positioning_extra = position_account(pf, kb, ctx_read, usage_read)
    rec = positioning_extra.pop("_recommendation")
    # the one seller recommendation: landscape.pathway and positioning.fitRead carry the same key and label
    pathway = {
        "key": rec["key"],
        "label": rec["label"],
        "next": rec["next"],
        "stage": maturity_stage,
        "stageLabel": maturity_label,
        "stageConfirmed": deployment["confirmed"],
        "why": rec["why"],
        "conditions": rec["conditions"],
        "usageIndicators": rec["usageIndicators"],
        "salesReadiness": rec["salesReadiness"],
        "deployment": deployment,
        "src": rec["src"],
    }
    if not deployment["confirmed"]:
        q_dep = "Which agent pilot, if any, runs today, who owns it, and what is blocking it? (No dated evidence of one in this pull.)"
        if q_dep not in open_questions:
            open_questions.append(q_dep)
    for q in usage_read["clarifyingQuestions"][:3]:
        if q["status"] != "observed" and q["question"] not in open_questions:
            open_questions.append(q["question"])

    # ------------------------------------------------------------------ 13. Assemble Outputs
    engagement_brief = {
        "schemaVersion": "2.0-vnext",
        "generatedAt": now_iso,
        "account": {
            "customer": customer,
            "shortName": short_name,
            "slug": slug,
            "industry": industry_label,
            "vertical": vertical_label,
            "region": region,
            "brandColor": brand_color,
        },
        "audience": {
            "primaryCut": primary_cut,
            "rolesInRoom": roles_in_room,
            "stakeholders": stakeholders,
        },
        "landscape": {
            "primaryDataPlatform": primary_data_platform,
            "narrativeLead": lead,
            "platformsInPlay": platforms_in_play,
            "excludeVendors": exclude_vendors,
            "frontDoor": front_door,
            "archetype": {
                "key": arch_key,
                "baseKey": base_key,
                "label": arch_info.get("label", arch_key),
                "tier": tier_label,
                "tierRank": tier_rank,
                "highSignals": H4 if usage_observed else 0,
                "usageObserved": usage_observed,
            },
            "pathway": pathway,
        },
        "contextSummary": context_summary,
        "selectedUseCase": selected_use_case,
        "candidateUseCases": candidates,
        "positioning": {
            "leadLine": lead_line,
            "talkTrack60s": talk_track_60s,
            "recommendedActs": recommended_acts,
            "recommendedLearnSections": recommended_learn_sections,
            "competeStances": compete_stances,
            "objectionsToPrepare": objections_to_prepare,
            "commercialPlays": commercial_plays,
            **positioning_extra,
        },
        "usageRead": usage_read,
        "walkthrough": walkthrough,
    }

    analysis = {
        "schema": "tadp-analysis/2.0-vnext",
        "generatedAt": now_iso,
        "todayDisplay": today_str,
        "pulledOn": str(inp.get("pulledOn") or today_date.isoformat()),
        "closedThrough": str(inp.get("closedThrough") or ("Unobserved" if not usage_observed else "Latest closed month")),
        "industryKey": ind_key,
        "usageObserved": usage_observed,
        "selectionConfirmed": confirmed,
        "inputNotes": input_notes or {"warnings": [], "snapshots": {}},
        "estate": {
            "months": [month_label(m) for m in show_months],
            "rows": estate_rows,
            "trailing12": {k: (round(v) if v is not None else None) for k, v in l12.items()},
            "coverage": {k: (acr_cov[k] if acr_observed[k] else None) for k in acr_cov},
            "bars": {"high": tD, "emerging": tE, "copilotHigh": tC, "copilotEmerging": tCE, "powerbiHigh": pbi_high_bar},
        },
        "lenses": {
            "databricks": dbx_lens,
            "fabric": fab_lens,
        },
        "archetypeDetail": {
            "key": arch_key,
            "baseKey": base_key,
            "label": arch_info.get("label", arch_key),
            "def": arch_info.get("def", ""),
            "edition": arch_info.get("edition", ""),
            "tier": tier_label,
            "tierRank": tier_rank,
        },
        "discussions": discussions,
        "platformCoexistence": platform_coexistence,
        "discoveryQuestions": discovery_questions,
        "guardrails": guardrails,
        "ipRecommendations": ip_recs,
        "opportunities": opps,
        "sources": inp.get("sources") or [{"name": s, "what": "Provided context", "asOf": today_str} for s in sources_used],
        "gaps": gaps,
    }

    gaps_and_questions = {
        "schema": "tadp-gaps/2.0-vnext",
        "customer": customer,
        "slug": slug,
        "usageObserved": usage_observed,
        "selectionConfirmed": confirmed,
        "detectedArchetype": arch_info.get("label", arch_key),
        "detectedPathway": pathway["label"],
        "contextGaps": gaps,
        "clarifyingQuestions": usage_read["clarifyingQuestions"],
        "proposedUseCases": [
            {
                "id": c["id"],
                "title": c["title"],
                "selected": c["selected"],
                "orgIqName": c["orgIqName"],
                "businessPluginName": c["businessPlugin"]["name"],
                "runSeconds": c["runSeconds"],
                "heroMetric": c["heroMetric"],
                "businessOutcome": c["businessOutcome"],
                "evidenceCount": len(c["evidence"]),
            }
            for c in candidates
        ],
        "validationQuestions": validation_questions,
    }

    return analysis, gaps_and_questions, engagement_brief


def main() -> int:
    ap = argparse.ArgumentParser(description="Analyze account context and emit engagement-brief.json + analysis.json + gaps-and-questions.json")
    ap.add_argument("--input", required=True, help="Path to raw account-context-input.json")
    ap.add_argument("--out-dir", required=True, help="Output directory for analysis.json, gaps-and-questions.json, and engagement-brief.json")
    ap.add_argument("--pick", default="", help="Optional candidate use-case ID (e.g. uc-2) or 1-based index to select")
    ap.add_argument("--industry", default="", help="Optional industry override (health|energy|financial|manufacturing|retail|media|public|generic)")
    ap.add_argument("--cut", default="", help="Optional audience primaryCut override (exec|business|data|security|tech|full)")
    ap.add_argument("--confirmed", action="store_true", help="Mark use-case and stakeholder validation as confirmed by seller")
    args = ap.parse_args()

    inp_path = Path(args.input)
    if not inp_path.is_file():
        print(json.dumps({"ok": False, "error": f"Input file not found: {inp_path}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    try:
        raw = load_json(inp_path)
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "error": f"{inp_path.name} is not valid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(json.dumps({"ok": False, "error": f"{inp_path.name} is not UTF-8 text: save it as UTF-8 and re-run"}, ensure_ascii=False), file=sys.stderr)
        return 2
    inp, input_notes, input_errors = normalize_input(raw)
    if input_errors:
        print(json.dumps({"ok": False, "error": "account-context-input.json does not match the expected shape (see references/example-input-contoso-health.json)",
                          "errors": input_errors, "warnings": input_notes["warnings"]}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    pf = load_json(ASSETS / "propensity-framework.json")
    kb = load_json(ASSETS / "kb-bundle.json")

    analysis, gaps_q, brief = analyze_account(
        inp=inp,
        pf=pf,
        kb=kb,
        industry_override=args.industry,
        cut_override=args.cut,
        pick_ref=args.pick,
        confirmed=args.confirmed,
        input_notes=input_notes,
    )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    p_analysis = out_dir / "analysis.json"
    p_gaps = out_dir / "gaps-and-questions.json"
    p_brief = out_dir / "engagement-brief.json"

    for p, obj in ((p_analysis, analysis), (p_gaps, gaps_q), (p_brief, brief)):
        p.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")

    summary = {
        "ok": True,
        "customer": brief["account"]["customer"],
        "slug": brief["account"]["slug"],
        "usageObserved": analysis["usageObserved"],
        "archetype": brief["landscape"]["archetype"]["key"],
        "frontDoor": brief["landscape"]["frontDoor"]["key"],
        "recommendation": brief["landscape"]["pathway"]["label"],
        "pathway": brief["landscape"]["pathway"]["key"],
        "agentDeployment": brief["landscape"]["pathway"]["deployment"]["label"],
        "acrCoverage": {k: coverage_text(v) for k, v in (analysis["estate"].get("coverage") or {}).items() if v},
        "inputWarnings": input_notes["warnings"],
        "narrativeLead": brief["landscape"]["narrativeLead"],
        "selectedUseCase": brief["selectedUseCase"]["id"] + ": " + brief["selectedUseCase"]["title"],
        "candidateCount": len(brief["candidateUseCases"]),
        "walkthrough": {k: brief["walkthrough"][k] for k in ("audienceCut", "timeBudgetMinutes", "focusActs")},
        "gapCount": len(gaps_q["contextGaps"]),
        "files": {
            "brief": str(p_brief),
            "analysis": str(p_analysis),
            "gaps": str(p_gaps),
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

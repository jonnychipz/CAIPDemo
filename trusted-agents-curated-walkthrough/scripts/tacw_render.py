#!/usr/bin/env python3
"""Trusted Agents curated walkthrough: renderer.

Takes the spec tacw_curate.py scaffolded (and the agent refined) and writes two self-contained HTML files:
  <slug>-curated-walkthrough.html            the presenter guide: the curated run in the storyboard order, Master deck slides as
                                             framing scenes and rich product scenes as the proof (Microsoft 365 Copilot, Microsoft
                                             Foundry, Fabric and Power BI, the Business Plugin, the Toolbox, GitHub, Intune, Agent 365),
                                             the Business and Technical lens, the presenter view with a second screen, Organize Run,
                                             the focus and section budgets, and Export for customer
  <slug>-curated-walkthrough-customer.html   the customer edition: captions only, no talk tracks or coaching, Microsoft Learn built in
Both carry the voice-over narration (Ava or Andrew, Microsoft's natural neural voices): the talk track split on its [Click n]
markers, without coaching, each part with its cue (the click that follows). --voice ava|andrew|both records it and embeds one
recording per narrator (tacw_voice.py: Azure AI Speech in your tenant or edge-tts, as TA_VOICE_BACKEND allows; the report gives
the coverage per narrator and rewrites the storyboard's voice line); without a recording Edge reads the narration live with the
chosen narrator and other browsers show captions. The presenter guide adds the speaker coach in the presenter view (narrate to the
room, or rehearse with the coach). The experience contract is references/voice-and-speaker-coach.md.
It fills Master talk tracks from the Master notes (spoken by a peer, without status words, absent vendors or internal lines),
adds every customer-safe Master slide to the Organize Run library, gives every person a team tag, makes agent runs take a
realistic time (spec meta.runSeconds, default 44), and checks the wording of both files: the Master slides as embedded (no
internal-only capability, Contoso becomes a named account's name, vendors not in play leave), the story against the approved use
case (meta.useCase), and the narration.

Usage:
  python -B tacw_render.py spec.json --out-dir OUT [--voice ava|andrew|both|none] [--voice-lens biz|tech|all]
  python -B tacw_render.py spec.json --check           (validate only; exit 2 on errors)
Assets come from the skill's assets/ folder (or TACW_ASSETS). Standard library only; no network unless --voice records.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import copy
import datetime
import hashlib
import json
import os
import re
import sys

PLACEHOLDER = "/*__TA_SPEC__*/"

# ---------------------------------------------------------------------------
# The inline kit: the fallback when assets/kit.json is missing or unreadable. assets/kit.json is the source of truth.
# Commercial terms are internal (guide only). Capability status is for the prep guide only.
# ---------------------------------------------------------------------------
KIT_INLINE = {
    "thesis": "Agents are only as valuable as they are trusted.",
    "punchline": "Don't let the data platform become the agent platform.",
    "position": "Microsoft Foundry is the platform to build, govern, optimize and operate trusted agents at enterprise scale, regardless of where your data resides.",
    "positionShort": "Build where your data is engineered. Govern where your enterprise runs.",
    "closeLine": "Build trust once. Prove it on every release.",
    "coexist": "Keep every platform's agents. Govern them once.",
    "layers": [
        {"n": 1, "grp": "BUILD", "name": "Secure access", "tag": "Your access, never more", "q": "Does the agent see only what this person is allowed to see?", "what": "Entra Agent ID for the agent, Entra ID for the person; both identities checked on every call; the data platform enforces its own rules when the query runs."},
        {"n": 2, "grp": "BUILD", "name": "Governed tools", "tag": "Connected once, governed", "q": "Can every team reuse secure access to every source, wherever it lives?", "what": "One Foundry Toolbox; MCP through one governed endpoint; platform agents (Genie, Cortex, Fabric data agents) wrapped as governed tools; an auth mode per tool."},
        {"n": 3, "grp": "BUILD", "name": "Trusted agents", "tag": "Grounded in your context", "q": "Can we combine sources without breaking access controls?", "what": "Your code on a hosted runtime with one session per person; grounded in Fabric IQ (semantic models, ontology), Foundry IQ (policies, procedures) and Work IQ."},
        {"n": 4, "grp": "BUILD", "name": "Proven quality", "tag": "Your definition of good", "q": "How do we know it's right, before and after we ship?", "what": "A golden set and a business rubric in the pull request: no passing rubric, no merge; continuous evaluation on live traffic."},
        {"n": 5, "grp": "GOVERN", "name": "Enforced controls", "tag": "Guardrails, not prompts", "q": "What stops it from leaking data or going off course?", "what": "Guardrails at user input, tool call, tool response and output; human approval on every write; masking at the source."},
        {"n": 6, "grp": "GOVERN", "name": "Run-time governance", "tag": "Governed like an employee", "q": "Who governs it once it's live?", "what": "Agent 365 registry and control plane; Conditional Access for agents; one switch to block every channel; Purview and Defender."},
        {"n": 7, "grp": "OPTIMIZE", "name": "Optimize loop", "tag": "Failures become tests", "q": "How does it keep getting better, safely, once it's live?", "what": "Traces and feedback, an optimizer, the same rubric, a canary release with human approval and one-click rollback."},
    ],
    "fiveQuestions": [
        {"n": 1, "q": "Does the agent see only what the person asking is allowed to see?", "short": "Sees only what you may see", "layers": [1, 3], "acts": [1, 2]},
        {"n": 2, "q": "Is sensitive data protected every time the agent calls a tool?", "short": "Protected at every tool call", "layers": [2, 5], "acts": [2, 4]},
        {"n": 3, "q": "Can the agent be manipulated into leaking data or taking a harmful action?", "short": "Can't be manipulated", "layers": [5], "acts": [4]},
        {"n": 4, "q": "How do we know its answers are right, and that they stay right?", "short": "Proven right, stays right", "layers": [4, 7], "acts": [3, 6]},
        {"n": 5, "q": "Once it's live, who governs it?", "short": "Governed once live", "layers": [6], "acts": [7]},
    ],
    # ---- v3 (a copy of assets/kit.json v3 for these keys, so the renderer works without it; kit.json wins):
    # the seven acts, the trust profile, the signature lines, meet, decision, horizon, the starting paths, close, plain language
    "acts": [
        {"n": 1,
         "group": "BUILD",
         "name": "Build your way",
         "promise": "Build your way. Any framework, one trusted runtime.",
         "promisePlain": "Build your way. Every agent runs in one trusted place, with its own ID.",
         "businessQuestion": "Can every team build agents its own way, without creating a new risk each time?",
         "outcome": "Teams keep the frameworks and models they already use, and every agent runs on one trusted runtime with its own identity from the first deploy.",
         "outcomePlain": "Every team builds its own way, and every agent gets its own ID badge and one safe place to run, from day one.",
         "proofPrompt": "One moment that shows the agent has its own identity and acts for one named person: its ID, its sponsor, and acting for the person with her access only.",
         "proofExample": {"value": "1 ID per agent", "label": "five frameworks, one runtime: every agent deployed with its own identity"},
         "trustAnswers": ["identity"],
         "fiveQuestions": [1],
         "techAnswer": "Foundry hosted agents run any framework or model in an isolated session per person, and every agent gets its own Microsoft Entra Agent ID at the first deploy, with versions and tracing.",
         "line": "Every team builds agents its own way. Production needs one trusted runtime.",
         "linePlain": "Every team builds its own way. Production needs one trusted place to run.",
         "breaks": "A shared account nobody can trace, and code running wherever it was built."},
        {"n": 2,
         "group": "BUILD",
         "name": "Data where it lives",
         "promise": "Meet your data where it lives. Give agents its meaning.",
         "promisePlain": "Meet your data where it lives. Give agents its meaning.",
         "businessQuestion": "Can agents use all of our data without copying it, and see only what each person may see?",
         "outcome": "Keep every data platform, with no new copies to govern. Agents use the business meaning you already run in your reports, and every lookup runs as the person asking.",
         "outcomePlain": "Your data stays where it is. The agent uses the definitions your reports already use, and it only sees what the person asking may see.",
         "proofPrompt": "One moment where rows from several systems become one cited decision for one person, and a second person asking the same question sees less.",
         "proofExample": {"value": "4 systems, 1 decision", "label": "rows from four systems became one cited decision, as the person asking"},
         "trustAnswers": ["access", "context", "tools"],
         "fiveQuestions": [1, 2],
         "techAnswer": "Every call carries the user's identity on behalf of the user, so each platform enforces its own row and column rules; semantic models and the Fabric IQ ontology carry the business meaning, Foundry IQ keeps document permissions, and the Toolbox wraps every source as a governed tool.",
         "line": "A data agent returns rows. A trusted agent returns a decision.",
         "linePlain": "A data agent returns rows. A trusted agent returns a decision.",
         "breaks": "Copied data that lost its permissions, keys hard-coded in a config file, and a guessed definition of a key business term."},
        {"n": 3,
         "group": "BUILD",
         "name": "Proven quality",
         "promise": "Prove it before it ships. Keep proving it after.",
         "promisePlain": "Prove it before it ships. Keep proving it after.",
         "businessQuestion": "How do we know its answers are right, and that they stay right?",
         "outcome": "You define what good means, in business terms. No release ships unless it passes, and live traffic keeps being checked after.",
         "outcomePlain": "Your experts write down what a good answer looks like. Nothing ships unless it passes that bar, and it keeps being checked after.",
         "proofPrompt": "One version that failed the quality bar and the fix that passed, in the team's own terms: the score, the bar and what changed.",
         "proofExample": {"value": "0.67 → 0.94", "label": "the first version failed the 0.70 bar; the fix passed before it shipped"},
         "trustAnswers": ["proof"],
         "fiveQuestions": [4],
         "techAnswer": "A golden dataset and a business rubric run as evaluators on every pull request and the rubric is a required check, so no passing rubric, no merge; red teaming runs before release and continuous evaluation after.",
         "line": "Same question, different answers. Trust what you measure, against your definition of good.",
         "linePlain": "No passing quality bar, no release.",
         "breaks": "Ten happy-path tests, and a demo nobody can prove."},
        {"n": 4,
         "group": "GOVERN",
         "name": "Enforced controls",
         "promise": "Controls at every boundary, not promises in a prompt.",
         "promisePlain": "Real controls at every door, not promises in the instructions.",
         "businessQuestion": "Can the agent be tricked into leaking data or taking a harmful action?",
         "outcome": "Personal data is stopped at the tool response, for every source, and consequential actions wait for a person's approval.",
         "outcomePlain": "Personal details are stopped before they reach the agent, from every system, and anything that matters waits for a person to approve it.",
         "proofPrompt": "One near miss: a hidden instruction or a stray personal detail that was stopped, and the action that waited for a named person.",
         "proofExample": {"value": "0 details leaked", "label": "the customer's email and home address never reached the agent"},
         "trustAnswers": ["guardrails"],
         "fiveQuestions": [2, 3],
         "techAnswer": "Guardrails run at four intervention points (user input, tool call, tool response and output), prompt shields catch indirect prompt injection, write tools require human approval, and regulated teams run the agent in a private network, in their region, with their own keys.",
         "line": "A system prompt is a suggestion. A guardrail is enforcement.",
         "linePlain": "Instructions are a suggestion. A guardrail is enforcement.",
         "breaks": "A pasted email that hijacks the agent, and tools with no approval step."},
        {"n": 5,
         "group": "GOVERN",
         "name": "Trust profile",
         "promise": "Not a plug-in. A trusted agent with a trust profile.",
         "promisePlain": "Not a plug-in that only answers. A trusted agent with a trust profile: eight answers on file.",
         "businessQuestion": "Who answers for this agent, and can people use it where they already work?",
         "outcome": "Every agent carries an owner, a scope and its evidence, and it is published once to Microsoft 365 Copilot, Teams and your apps.",
         "outcomePlain": "Every agent has a named owner, clear limits and its evidence on file, and people use it right inside Microsoft 365 Copilot and Teams.",
         "proofPrompt": "The same question asked in the same place two ways: a plug-in returns rows; the trusted agent returns a decision and shows its trust profile, eight answers, each built in an earlier act.",
         "proofExample": {"value": "8 of 8", "label": "same question, two designs: a plug-in answers; the trusted agent decides"},
         "trustAnswers": [],
         "assemblesProfile": True,
         "trustNote": "Assembles the eight answers into the trust profile, with the owner and the sponsor.",
         "fiveQuestions": [],
         "techAnswer": "The agent is published from Foundry to Microsoft 365 Copilot and Teams in one step, carrying its Entra Agent ID, on-behalf-of access, Toolbox, guardrails and versions, and it is registered in Agent 365 with an owner and a sponsor.",
         "line": "A plug-in answers. A trusted agent decides, inside your boundary.",
         "linePlain": "A plug-in answers. A trusted agent decides, inside your boundary.",
         "breaks": "A plug-in nobody answers for: identity depends on each plug-in, raw tables, no evaluation, and nobody watching."},
        {"n": 6,
         "group": "OPTIMIZE",
         "name": "Optimize loop",
         "promise": "Improve it as it runs. Every release earned.",
         "promisePlain": "It gets better as it runs. Every new version earns its place.",
         "businessQuestion": "How does the agent keep getting better without anyone guessing?",
         "outcome": "Production failures become tomorrow's tests, cheaper candidates ship only if quality holds, and the last version stays ready to roll back. Spend is part of the same loop.",
         "outcomePlain": "Real mistakes become tomorrow's tests. A better or cheaper version ships only if it passes the same bar, and the last good version stays ready.",
         "proofPrompt": "One release earned: the new version's score against the old one, the cost per outcome, who approved it, and the old version kept to roll back.",
         "proofExample": {"value": "0.78 → 0.89", "label": "v6 shipped only after it beat v5, with v5 kept to roll back"},
         "trustAnswers": ["lifecycle"],
         "fiveQuestions": [4],
         "techAnswer": "Traces from live traffic feed the agent optimizer, which proposes candidates across models, instructions and tools; the same rubric and the cost per outcome rank them, a person promotes the winner as a new immutable version, and rollback is re-pinning the previous one.",
         "line": "Trust isn't a launch. It's a loop.",
         "linePlain": "Trust isn't a launch. It's a loop.",
         "breaks": "Untested tweaks in production, nobody sure which version is live, and a surprise bill."},
        {"n": 7,
         "group": "OPERATE",
         "name": "Run-time governance",
         "promise": "Govern every agent at run time, yours and theirs.",
         "promisePlain": "Watch over every agent while it works, whoever built it.",
         "businessQuestion": "Once agents are everywhere, who sees them all, and who can stop one?",
         "outcome": "One registry for every agent, whoever built it, with owners, sponsors and end dates like employees, and run-time protection for people and data.",
         "outcomePlain": "One list of every agent, whoever built it. Each has an owner, a sponsor and an end date, like an employee, and one switch can stop it.",
         "proofPrompt": "One agent nobody approved, found, given an owner or blocked from one admin center, next to the trusted agent's record: owner, sponsor, access and end date.",
         "proofExample": {"value": "1 shadow bot blocked", "label": "a shadow export bot found, owned and blocked from one admin center"},
         "trustAnswers": ["oversight"],
         "fiveQuestions": [5],
         "techAnswer": "Agent 365 is the registry and control plane for every agent; Entra Agent ID and Conditional Access govern sign-in, Purview labels and DLP protect the data, Defender detects threats at run time, and blocking an agent stops it on every channel.",
         "line": "Agents leave the factory trusted. At run time, protect people and data, whoever built the agent.",
         "linePlain": "Agents leave the factory trusted. While they work, people and data stay protected, whoever built the agent.",
         "breaks": "No trace for the auditor, agents nobody approved, and no way to switch one off."},
    ],
    "trustProfile": [
        {"key": "identity",
         "label": "Identity",
         "question": "Who is it, and who is it acting for?",
         "act": 1,
         "plain": "It has its own ID and a named sponsor, and it acts for the person asking, with her access only.",
         "breaks": "A shared service account nobody can trace.",
         "plugin": "Depends on each plug-in.",
         "enforced": "Microsoft Entra Agent ID for the agent and Entra ID for the person; the user's identity travels on every call (on-behalf-of)."},
        {"key": "access",
         "label": "Access",
         "question": "What can it reach, and as whom?",
         "act": 2,
         "plain": "It reaches only the systems it needs, and every lookup runs as the person asking.",
         "breaks": "A broad connector that sees everything.",
         "plugin": "One system at a time.",
         "enforced": "Each data platform's own rules when the query runs: row filters and column masks, OneLake security, Snowflake policies, SharePoint permissions."},
        {"key": "context",
         "label": "Context",
         "question": "What does it know about the business?",
         "act": 2,
         "plain": "It uses the definitions the business already agreed, plus the policies and procedures, each with its permissions kept.",
         "breaks": "A guessed definition of a key business term.",
         "plugin": "Raw tables.",
         "enforced": "Power BI semantic models, the Fabric IQ ontology, Foundry IQ knowledge bases and Work IQ, all permission-aware."},
        {"key": "tools",
         "label": "Tools",
         "question": "What can it do, and through which doorway?",
         "act": 2,
         "plain": "Every system it uses is connected once as an approved tool; lookups run as the person, and changes wait for approval.",
         "breaks": "Tools with no approval step, and keys copied into a config file.",
         "plugin": "Rebuilt per project.",
         "enforced": "One Foundry Toolbox over MCP, an auth mode per tool, require-approval on write tools, and tracing on every call."},
        {"key": "proof",
         "label": "Proof",
         "question": "How do we know it's right?",
         "act": 3,
         "plain": "It is tested on real questions with known right answers, against a quality bar the experts wrote. No pass, no release.",
         "breaks": "Ten happy-path tests.",
         "plugin": "No evaluation.",
         "enforced": "A golden dataset and rubric evaluators as a required check, red teaming, and continuous evaluation on live traffic."},
        {"key": "guardrails",
         "label": "Guardrails",
         "question": "What stops it from going wrong?",
         "act": 4,
         "plain": "Checks on what goes in, every lookup, what comes back and every answer, and anything that matters waits for a person.",
         "breaks": "A pasted email that hijacks it.",
         "plugin": "Model level only.",
         "enforced": "Guardrails at user input, tool call, tool response and output; prompt shields; human approval on writes; private networking and customer-managed keys."},
        {"key": "lifecycle",
         "label": "Lifecycle",
         "question": "How does it change, and when does it retire?",
         "act": 6,
         "plain": "Every new version earns its place against the same bar, the last good version stays ready, and it has an end date.",
         "breaks": "An owner who left in March, and nobody knows which version is live.",
         "plugin": "Manual prompt tweaks.",
         "enforced": "Immutable versions, the agent optimizer, the same rubric as the release gate, one-step rollback, and an end date in the registry."},
        {"key": "oversight",
         "label": "Oversight",
         "question": "Who is watching, and who can stop it?",
         "act": 7,
         "plain": "It sits on one list with every other agent, with an owner and a sponsor; security watches it while it works, and one switch stops it.",
         "breaks": "No trace for the auditor.",
         "plugin": "Not centralized.",
         "enforced": "The Agent 365 registry and control plane, Conditional Access for agents, Purview audit and DLP, and Defender at run time; a block applies on every channel."},
    ],
    "lines": {
        "thesis": "Agents are only as valuable as they are trusted.",
        "hard": "Building an agent is easy. Trusting it with real data is hard.",
        "gap": "Every enterprise wants agents. Few trust them enough to ship them. The gap between pilot and production is a trust gap.",
        "loop": "Every agent lives inside a trust loop with eight turns, and trust can break at any of them.",
        "platform": "One platform to build, govern, optimize and operate trusted agents. Wherever your data lives.",
        "boundary": "Draw the trust boundary at the enterprise layer, where identity already lives.",
        "meet": "Great data. No trusted agents yet.",
        "decision": "One decision crosses every act. Trust has to hold at every step.",
        "takeAway": "Now take the trusted platform away. Every step still happens, and every step breaks.",
        "gaps": "Each act closes one of these gaps.",
        "act1": "Every team builds agents its own way. Production needs one trusted runtime.",
        "act2": "A data agent returns rows. A trusted agent returns a decision.",
        "act3": "Same question, different answers. Trust what you measure, against your definition of good.",
        "act4": "A system prompt is a suggestion. A guardrail is enforcement.",
        "act5": "A plug-in answers. A trusted agent decides, inside your boundary.",
        "act6": "Trust isn't a launch. It's a loop.",
        "act7": "Agents leave the factory trusted. At run time, protect people and data, whoever built the agent.",
        "profile": "One profile. Eight answers. Each enforced where it lives.",
        "horizon": "Agents are becoming digital coworkers. Govern them like people, from day one.",
        "horizonFour": "Every agent gets an identity, an owner, a boundary and an end date.",
        "closeQuestions": "Five questions decide production. You saw each one answered, on data that never moved.",
        "close": "Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.",
        "start": "Align in two hours. Prove one agent. Then scale.",
        "startContract": "Every path starts with one bounded process, one owner and a baseline. The trust contract stays the same, whichever path you choose.",
    },
    "meet": {
        "headline": "Meet <customer>. Great data. No trusted agents yet.",
        "idea": "Agents are only as valuable as they are trusted.",
        "goalPattern": "<Goal in the business's own words>, without risking <the trust that matters most: members, patients, customers, regulators>.",
        "blockers": [
            {"key": "pilots",
             "label": "Pilots stuck in pilot",
             "acts": [1, 5],
             "plain": "Promising pilots never reach real work, because nobody can vouch for them."},
            {"key": "data",
             "label": "Data everywhere",
             "acts": [2],
             "plain": "The data lives in many systems, and every copy is one more thing to protect."},
            {"key": "shadow",
             "label": "Shadow access",
             "acts": [1, 2],
             "plain": "Tools and agents reach data with shared accounts and keys nobody tracks."},
            {"key": "personal",
             "label": "Personal data at risk",
             "acts": [4],
             "plain": "One wrong answer could show someone's personal details to the wrong person."},
            {"key": "proof",
             "label": "No proof of quality",
             "acts": [3, 6],
             "plain": "Nobody can show the answers are right, or that they stay right."},
            {"key": "sprawl",
             "label": "Agent sprawl",
             "acts": [7],
             "plain": "Agents keep appearing in every app, with no single list and no way to switch one off."},
        ],
    },
    "decision": {
        "label": "One <decision> crosses every act. Trust has to hold at every step.",
        "takeAway": "Now take the trusted platform away. Every step still happens, and every step breaks.",
        "line": "Each act closes one of these gaps.",
        "steps": [
            {"act": 1,
             "plain": "It starts in its own safe space, with its own ID, acting for the person who asked.",
             "breaks": "A shared account nobody can trace."},
            {"act": 2,
             "plain": "It looks across the systems where the data already lives, as that person, using the business's own definitions.",
             "breaks": "Copied documents that lost their permissions, and keys hard-coded in a file."},
            {"act": 3,
             "plain": "Its answer was tested against the team's quality bar before the agent ever shipped.",
             "breaks": "A demo nobody can prove."},
            {"act": 4,
             "plain": "Personal details are stopped on the way in, and the action waits for a person's approval.",
             "breaks": "A hidden instruction or a stray personal detail goes straight through."},
            {"act": 5,
             "plain": "It is asked where people already work, and it carries its owner and its evidence.",
             "breaks": "A plug-in nobody answers for."},
            {"act": 6,
             "plain": "Once it is live, it keeps getting better, and every new version has to earn its place.",
             "breaks": "Untested tweaks, and nobody sure which version is running."},
            {"act": 7,
             "plain": "It sits on one list with every other agent, and someone can stop it.",
             "breaks": "An agent nobody can see or stop."},
        ],
    },
    "horizon": {
        "headline": "Agents are becoming digital coworkers. Govern them like people, from day one.",
        "steps": [
            {"key": "assist",
             "label": "Assists you",
             "plain": "It suggests and drafts while you do the work, with your access, and you watch every step.",
             "tech": "Assistive: on behalf of the signed-in user, bounded by that person's permissions and Conditional Access."},
            {"key": "behalf",
             "label": "Acts on your behalf",
             "plain": "It does tasks for you, as you, with only your access, and asks before anything that matters.",
             "tech": "Delegated: the user's identity is passed on every call (on-behalf-of); write tools require approval."},
            {"key": "own",
             "label": "Acts on its own, with a sponsor",
             "plain": "It runs on a schedule or when something happens, with its own ID and a named person who answers for it.",
             "tech": "Autonomous: its own Microsoft Entra Agent ID, a sponsor, least-privilege access packages and lifecycle policies."},
            {"key": "coworker",
             "label": "A digital coworker",
             "plain": "It holds a standing role on the team, with its own work account, a manager and a place on the org chart.",
             "tech": "Autopilot: an agent user account with a mailbox, calendar and Teams presence, a manager, and a blueprint approved by an admin."},
        ],
        "govern": ["An identity", "An owner", "A boundary", "An end date"],
        "likePeople": [
            "Hired with an owner and a sponsor",
            "An identity and a manager",
            "Only the access the job needs, and it expires unless renewed",
            "Sign-in checks every time",
            "Labels and data-loss rules on the data it touches",
            "Regular reviews against the quality bar",
            "A proper exit",
        ],
        "line": "Every agent gets an identity, an owner, a boundary and an end date.",
        "scale": "Controls that are inherited, not rebuilt, are the only way the hundredth agent is as safe as the first.",
    },
    "startingPaths": [
        {"key": "foundation",
         "name": "The governed foundation",
         "plain": "Set up one safe, shared place where many teams can build agents under the same rules.",
         "fits": "Many teams want to build agents, and there is no shared landing zone or rulebook yet.",
         "first": "Stand up the governance hub and the agent landing zone, so the rules are in place before the first agent ships."},
        {"key": "one-agent",
         "name": "One agent across your tools",
         "plain": "Build one agent that works across the systems people already use, and prove it on your data.",
         "fits": "One clear process spans several existing systems, and the business wants to see it working.",
         "first": "Run the Agentic Loop on one bounded process: a hosted agent with swappable tools, a quality bar and real test questions, and a person who approves every release."},
        {"key": "data-proof",
         "name": "The identity-first data proof",
         "plain": "Keep your data platform as it is, and prove that agents see only what each person may see.",
         "fits": "A strong data estate (Databricks, Snowflake or Fabric) and a security team that needs proof first.",
         "first": "Prove two people, two answers on your own data, with no copies and the platform's own rules enforced, aligned with Data Everywhere, Unlocked."},
        {"key": "close-loop",
         "name": "Close the loop on agents you already run",
         "plain": "Take an agent that is already live, measure it, improve it once, and make every next release earned.",
         "fits": "Agents already in production, with trust gaps showing.",
         "first": "Start from traces and evaluations on one live agent, then run one optimize-and-release cycle and register it with an owner and an end date."},
    ],
    "close": {
        "headline": "Five questions decide production. You saw each one answered, on data that never moved.",
        "line": "Build agents with your tools. Trusted to perform. Governed in the enterprise. Wherever your data lives.",
        "start": "Align in two hours. Prove one agent. Then scale.",
        "pathsLine": "Every path starts with one bounded process, one owner and a baseline. The trust contract stays the same, whichever path you choose.",
    },
    "plainLanguage": {
        "test": "Could a nurse manager or a distribution-center supervisor follow this?",
        "principles": [
            "Write for a layperson in the customer's industry: a nurse manager, a distribution-center supervisor, a claims lead. If they couldn't retell it, rewrite it.",
            "Use the customer's own words (members, patients, lots, holds, claims, shifts, orders), not platform words.",
            "Open with the business question, land the outcome, then give the proof: one concrete moment or number.",
            "One idea per sentence. Short sentences, active voice, and a named person doing something.",
            "Say what happened and why it matters: 'Only Markets A and B came back, because Tanya covers those two.'",
            "Numbers in the business's own units: hours, days, cases, members, dollars. Explain any score in one phrase (the quality bar).",
            "Brands people already know are fine: Microsoft 365 Copilot, Teams, Outlook, Excel and the customer's own systems (SAP, Epic, Databricks, Snowflake).",
            "Microsoft platform names (Microsoft Foundry, Agent 365, Copilot Studio) appear at most once per scene, each with a plain explanation.",
            "Jargon lives in the Technical lens, the behind-the-scenes drawer in Technical and the prep guide, never in a plain field.",
            "Tool activity reads as plain checks: what it looked up, as whom, and what it was allowed to see.",
            "Plain punctuation: no em dashes, no acronyms without the words, no arrows in sentences.",
            "Never show release status or roadmap words in the demo.",
        ],
        "brandsAllowed": ["Microsoft 365 Copilot", "Copilot Chat", "Teams", "Outlook", "Excel", "Word", "SharePoint", "the customer's own systems (for example SAP, Epic, Salesforce, ServiceNow, Databricks, Snowflake)"],
        "platformOncePerScene": ["Microsoft Foundry", "Agent 365", "Copilot Studio", "Microsoft Entra", "Microsoft Fabric"],
        "avoid": [
            {"term": "Entra Agent ID", "say": "the agent's own ID, like an employee badge"}, {"term": "Agent ID", "say": "the agent's own ID"}, {"term": "Entra ID", "say": "your company sign-in"},
            {"term": "Conditional Access", "say": "sign-in rules that check the device, the place and the risk"}, {"term": "on-behalf-of", "say": "acting for the person, with only her access"}, {"term": "OBO", "say": "acting for the person, with only her access"},
            {"term": "OAuth", "say": "a secure sign-in handshake"}, {"term": "token", "say": "a short-lived pass"}, {"term": "service principal", "say": "a shared system account"},
            {"term": "managed identity", "say": "the system's own sign-in"}, {"term": "least privilege", "say": "only the access the job needs"}, {"term": "RBAC", "say": "access by role"},
            {"term": "ABAC", "say": "access by attributes, such as region or team"}, {"term": "access package", "say": "time-limited access that must be renewed"}, {"term": "joiner-mover-leaver", "say": "joining, changing roles and leaving"},
            {"term": "agent user account", "say": "its own work account, like a new hire"}, {"term": "row-level security", "say": "each person sees only the rows (records) they may see"}, {"term": "RLS", "say": "each person sees only their own rows"},
            {"term": "row filter", "say": "each person sees only their own rows"}, {"term": "column mask", "say": "hiding sensitive fields from people who shouldn't see them"}, {"term": "Unity Catalog", "say": "the data platform's own access rules"},
            {"term": "semantic model", "say": "the business definitions your reports already use"}, {"term": "ontology", "say": "a map of the business: what things are and how they connect"}, {"term": "lakehouse", "say": "the company's main data store"},
            {"term": "medallion", "say": "the cleaned, trusted data"}, {"term": "gold layer", "say": "the cleaned, trusted data"}, {"term": "ETL", "say": "copying data from one system to another"},
            {"term": "mirroring", "say": "a copy kept in sync automatically"}, {"term": "OneLake shortcut", "say": "a link to the data where it already lives"}, {"term": "OneLake", "say": "one view over all your data, without copying it"},
            {"term": "schema", "say": "the structure of the data"}, {"term": "SQL", "say": "a data lookup"}, {"term": "JSON", "say": "the raw data"},
            {"term": "PII", "say": "personal details"}, {"term": "DLP", "say": "rules that stop sensitive data from leaving"}, {"term": "exfiltration", "say": "data being smuggled out"},
            {"term": "Foundry IQ", "say": "the agent's library of policies and documents, with their permissions kept"}, {"term": "Fabric IQ", "say": "the business definitions and map the agent reads"}, {"term": "Work IQ", "say": "what is happening in your email, meetings and chats"},
            {"term": "Genie", "say": "the data platform's question-answering assistant"}, {"term": "Cortex", "say": "the data platform's question-answering assistant"}, {"term": "LLM", "say": "the AI model"},
            {"term": "large language model", "say": "the AI model"}, {"term": "retrieval-augmented generation", "say": "looking things up before answering"}, {"term": "grounding", "say": "answering from your own documents and data"},
            {"term": "embedding", "say": "a search index that matches meaning"}, {"term": "vector", "say": "a search index that matches meaning"}, {"term": "hallucination", "say": "a made-up answer"},
            {"term": "inference", "say": "the AI's thinking time"}, {"term": "fine-tuning", "say": "training the model further on your examples"}, {"term": "model router", "say": "something that picks the right AI model for each question"},
            {"term": "provisioned throughput", "say": "reserved capacity at a set price"}, {"term": "PTU", "say": "reserved capacity at a set price"}, {"term": "MCP", "say": "a standard way to connect tools"},
            {"term": "A2A", "say": "agents handing work to other agents"}, {"term": "API", "say": "a system's doorway for other systems"}, {"term": "SDK", "say": "a developer toolkit"},
            {"term": "agent framework", "say": "the toolkit developers build agents with"}, {"term": "runtime", "say": "the place where agents run"}, {"term": "hosted agent", "say": "an agent running in its own safe space"},
            {"term": "sandbox", "say": "a sealed workspace"}, {"term": "endpoint", "say": "a web address other systems call"}, {"term": "webhook", "say": "an automatic message between systems"},
            {"term": "tool call", "say": "a lookup or action the agent takes"}, {"term": "tool response", "say": "what the system sends back"},
            {"term": "payload", "say": "what the system sent back"}, {"term": "orchestration", "say": "coordinating the steps"}, {"term": "latency", "say": "wait time"},
            {"term": "private endpoint", "say": "a private connection that never touches the public internet"}, {"term": "virtual network", "say": "your private network"}, {"term": "VNet", "say": "your private network"},
            {"term": "customer-managed keys", "say": "you hold the keys to your own data"}, {"term": "rubric", "say": "the team's quality bar: what a good answer must do"}, {"term": "evaluator", "say": "an automatic checker"},
            {"term": "evals", "say": "test runs against the quality bar"}, {"term": "golden dataset", "say": "real questions with known right answers"}, {"term": "golden set", "say": "real questions with known right answers"},
            {"term": "red teaming", "say": "trying to trick it on purpose, before anyone else does"}, {"term": "pull request", "say": "a proposed change waiting for review"}, {"term": "CI/CD", "say": "the release line every change goes through"},
            {"term": "canary", "say": "trying the new version with a few people first"}, {"term": "rollback", "say": "the way back to the last good version"}, {"term": "immutable version", "say": "a version that can't be changed once released"},
            {"term": "optimizer", "say": "a tool that proposes improvements, which your tests decide"}, {"term": "tracing", "say": "a step-by-step record of what the agent did"}, {"term": "telemetry", "say": "usage records"},
            {"term": "observability", "say": "seeing what the agent did, step by step"}, {"term": "intervention point", "say": "a checkpoint"}, {"term": "prompt injection", "say": "a hidden instruction slipped into a document or email"},
            {"term": "system prompt", "say": "the agent's written instructions"}, {"term": "jailbreak", "say": "talking the agent out of its rules"}, {"term": "prompt shield", "say": "a check that spots hidden instructions"},
            {"term": "Purview", "say": "the labels and rules that protect sensitive information"}, {"term": "Defender", "say": "the security team's watch"}, {"term": "DSPM", "say": "a check of where sensitive data sits and who can reach it"},
            {"term": "posture management", "say": "a regular security health check"}, {"term": "zero trust", "say": "check every request; trust nothing by default"}, {"term": "attack surface", "say": "ways in for an attacker"},
            {"term": "threat model", "say": "the list of what could go wrong, and the test for each"}, {"term": "control plane", "say": "one place to see and manage every agent"}, {"term": "agent registry", "say": "the list of every agent and who owns it"},
            {"term": "autopilot", "say": "a digital coworker that works on its own"}, {"term": "agentic", "say": "able to act on its own"}, {"term": "multi-agent", "say": "several agents working together"},
        ],
    },
    "trustGap": [
        {"value": "62%", "label": "of organizations are at least experimenting with AI agents", "source": "McKinsey, Nov 2025"},
        {"value": "23%", "label": "are scaling an agentic AI system anywhere", "source": "McKinsey, Nov 2025"},
        {"value": "40%+", "label": "of agentic AI projects will be canceled by the end of 2027", "source": "Gartner, Jun 2025"},
        {"value": "13%", "label": "think they have the right agent governance", "source": "Gartner, Apr 2026"},
    ],
    "trustGapSources": [
        {"title": "McKinsey, The state of AI in 2025: Agents, innovation, and transformation (Nov 2025)", "url": "https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai"},
        {"title": "Gartner press release, 25 Jun 2025: over 40% of agentic AI projects will be canceled by the end of 2027", "url": "https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027"},
        {"title": "Gartner press release, 28 Apr 2026: six steps to manage AI agent sprawl (13% think they have the right governance)", "url": "https://www.gartner.com/en/newsroom/press-releases/2026-04-28-gartner-identifies-six-steps-to-manage-artificial-intelligence-agent-sprawl"},
    ],
    "trustContract": ["An identity", "An owner", "A boundary", "An end date"],
    "highlights": [
        {"act": 1, "name": "Identity for people and agents", "line": "Two identities, checked on every call, enforced by the data platform when the query runs."},
        {"act": 4, "name": "Proving quality with a rubric", "line": "Your definition of good decides what ships, not a hunch."},
        {"act": 5, "name": "The poisoned input that goes nowhere", "line": "Caught at four intervention points, and nothing leaves without a person."},
    ],
    "trustLoop": ["Observe", "Optimize", "Evaluate", "Release"],
    "journey": {
        "kicker": "THE AGENT JOURNEY · ONE REQUEST, END TO END",
        "line": "One request crosses the whole platform. A trusted agent platform runs every step, every time.",
        "planes": [
            {"key": "trust", "name": "Trust", "sub": "identity, guardrails, governance", "items": ["Entra Agent ID", "Guardrails and approvals", "Purview and Defender", "Agent 365 and Control Plane"]},
            {"key": "run", "name": "Run and cost", "sub": "observe, evaluate, pay for what works", "items": ["Tracing and monitoring", "Continuous evaluation", "Cost per agent", "Prompt and semantic cache"]},
            {"key": "service", "name": "Foundry Agent Service", "sub": "the managed agent runtime", "items": ["Hosted agent", "Memory", "Toolbox and MCP", "Routines"]},
            {"key": "platform", "name": "Microsoft Foundry", "sub": "the AI platform", "items": ["AI gateway", "Foundry Tools", "Foundry Models", "Foundry IQ", "Evaluations"]},
            {"key": "data", "name": "Your data platform", "sub": "where your data already lives", "items": ["Your lakehouse", "Semantic models", "Ontology", "Systems of record"]},
        ],
        "steps": [
            {"n": 1, "title": "A request arrives", "plane": "you"},
            {"n": 2, "title": "Who's asking, who's acting", "plane": "trust"},
            {"n": 3, "title": "Through the gateway", "plane": "platform"},
            {"n": 4, "title": "A session spins up", "plane": "service"},
            {"n": 5, "title": "It remembers", "plane": "service"},
            {"n": 6, "title": "It reads what was sent", "plane": "platform"},
            {"n": 7, "title": "It picks the right tools", "plane": "service"},
            {"n": 8, "title": "It grounds in policy and data", "plane": "data"},
            {"n": 9, "title": "It reasons with the right model", "plane": "platform"},
            {"n": 10, "title": "Guardrails and a human gate", "plane": "trust"},
            {"n": 11, "title": "It answers", "plane": "you"},
            {"n": 12, "title": "Observe, evaluate, improve", "plane": "run"},
        ],
        "groups": [
            {"label": "Arrive", "steps": [1, 2, 3]},
            {"label": "Prepare", "steps": [4, 5, 6]},
            {"label": "Reason", "steps": [7, 8, 9]},
            {"label": "Act and learn", "steps": [10, 11, 12]},
        ],
    },
    "customerMotion": [
        {"k": "ALIGN", "t": "One working session · 2 to 3 hours", "d": "Align on systems and where agents will act; define the trust scorecard together. Leave with a scorecard, a systems map and a charter for agent number one."},
        {"k": "PROVE", "t": "2 to 6 weeks", "d": "On your data, with your security team: a governed foundation and one agent across the trust bar. Leave with a working, evaluated agent and an evidence pack."},
        {"k": "SCALE", "t": "Next quarter", "d": "Bring more teams and agents onto the same identity, Toolbox and registry. Leave with one view of every agent and a repeatable path to production."},
    ],
    "stages": [
        {"n": 1, "name": "Earn the intent", "mcem": "Listen & Consult", "owners": "Business lead (account team)", "move": "Open on the trust gap, not the tech. Send the sponsor and the CISO the five questions with the invitation to a 2-hour session.", "leave": "Trust named as the blocker, and a 2-hour session booked.", "blocker": "\"We'll wait for the market to settle.\" Agents are already in their estate: show the agent landscape."},
        {"n": 2, "name": "Deliver the session", "mcem": "Inspire & Design", "owners": "Business lead · Technical lead · GBB", "move": "Run the Business demo for the sponsor, the Technical demo for the architects. Score their pilots on the five questions.", "leave": "Their trust scorecard, a systems map and agent number one's charter.", "blocker": "\"Security won't let agents touch real data.\" Bring the CISO; make the five questions their bar."},
        {"n": 3, "name": "Land the next step", "mcem": "Inspire & Design → Empower & Achieve", "owners": "Technical lead · CSA · CAF · GBB · partner", "move": "Nominate CAF early. Book the Agentic Loop 'See it'. Line up Data Everywhere, Unlocked.", "leave": "Citadel governance hub in place and agent number one seen working on their data.", "blocker": "\"No AI landing zone, no people.\" CAF deploys Citadel hands-on (no cost for eligible scope); the GBB brings the Loop."},
        {"n": 4, "name": "Win with the proposal", "mcem": "Empower & Achieve", "owners": "Business lead · Technical lead · Deal Desk", "move": "Send a proactive proposal on a page. Compare compete offers before they ask.", "leave": "A funded plan: outcome, trust bar, foundation, first agent, 30/60/90.", "blocker": "\"We've standardized on another agent platform.\" Keep it; their agents become governed tools."},
        {"n": 5, "name": "Realize & expand", "mcem": "Realize Value → Manage & Optimize", "owners": "CSA/CSAM · partner · Unified", "move": "Land agent number one in production. Then federate: more teams, more workloads.", "leave": "One view of every agent and a repeatable path to production.", "blocker": "\"Cost and agent sprawl will run away.\" One control plane, FinOps for AI, PTU for steady state."},
    ],
    "pathways": {
        "exploring": {"label": "Exploring", "who": "Pilots only; often no AI landing zone.", "lead": "The Business demo and an executive session", "next": "Agentic Loop 'See it' + Data Everywhere, Unlocked → Citadel via CAF", "levers": "PAYGO empowerment · pre-sales Field ECIF", "mcem": "Listen & Consult → Inspire & Design", "success": "Agreed first agent, owner and trust bar"},
        "production": {"label": "In production", "who": "First agents live; trust gaps exposed.", "lead": "The Technical demo and a trust assessment on live traces and evals", "next": "Agentic Loop 'Prove it' on an existing agent → Agents EDE", "levers": "SS-CACO 33% up to $500K + PAYGO up to 25% + EDE", "mcem": "Inspire & Design → Empower & Achieve", "success": "Existing agent passes the five questions"},
        "scaling": {"label": "Scaling", "who": "Many agents and teams; sprawl risk.", "lead": "Governance at scale: Agent 365 registry, control plane", "next": "Federate (hub + LOB spokes), optimize loop + FinOps → AI Governance VBD + ECIF", "levers": "MACC + SS-CACO + PTU + EDE multi-year + Corp/Field ECIF post-sales", "mcem": "Realize Value → Manage & Optimize", "success": "LOBs onboarded as governed spokes"},
    },
    "ip": [
        {"name": "IQ Demo Builder", "role": "ENVISION", "stage": "Stages 1–2", "status": "Available", "hear": "\"Show us what agents could do for our business.\"", "leave": "A branded demo and an agreed use case", "link": "https://aka.ms/iqdemoskill"},
        {"name": "Data Everywhere, Unlocked", "role": "GROUND", "stage": "Stage 2", "status": "Details to come", "hear": "\"Our agents don't understand our business.\"", "leave": "A context map: models, ontology, knowledge", "link": ""},
        {"name": "Citadel via the Cloud Accelerate Factory", "role": "LAND", "stage": "Stage 3a", "status": "Available", "hear": "\"No AI landing zone, no people.\"", "leave": "A governed gateway and landing zone", "link": "https://aka.ms/foundry-citadel"},
        {"name": "Agentic Loop", "role": "BUILD & PROVE", "stage": "Stages 3b–4", "status": "Available", "hear": "\"Prove it works on our use case.\"", "leave": "An evaluated agent and an evidence pack", "link": "https://aka.ms/agentic-loop"},
        {"name": "Agent 365 workshop", "role": "GOVERN", "stage": "Stage 4", "status": "Details to come", "hear": "\"Security won't let agents go live.\"", "leave": "Every agent registered, owned, controlled", "link": ""},
        {"name": "Turnstile", "role": "OPTIMIZE", "stage": "Stage 5", "status": "Available", "hear": "\"AI spend will run away.\"", "leave": "Budgets, attribution and chargeback", "link": ""},
    ],
    "levers": [
        {"t": "Model discounts", "d": "PAYGO up to 25% (MACC ≥ $1M/yr) or 20% non-MACC on eligible GPT-5/GPT-6, net-new workloads (EmpGuide 3509, to 12/31/2026). PTU: 10% (1-month) / 5% (12-month), EmpGuide 3261."},
        {"t": "Agent building credits", "d": "Service-Specific CACO for Agents: 33% credits on incremental eligible ACR (3:1), up to $500K via the Frontier Accelerate for Azure tool. Foundry Models (excl. Anthropic), Foundry Tools, GitHub. Post-sales."},
        {"t": "Delivery", "d": "Cloud Accelerate Factory: no-cost, eligible scope. Agents EDE (paid Unified): up to 18% single-year / 25% multi-year empowerment, EmpGuide 2679. Unified AI Governance VBD."},
        {"t": "Capacity", "d": "PAYGO quota approvals across Global Standard and Data Zones. Request at aka.ms/oai/stuquotarequest."},
        {"t": "ECIF, partner-led", "d": "Frontier Accelerate for Azure: partner work beyond CAF scope. Field ECIF: pre-sales any size, post-sales > $500K ACR. Corp ECIF (Foundry, GitHub Copilot, Fabric, Databases): post-sales > $500K ACR."},
    ],
    "leverRules": "Up to 40% in customer incentives (discounts + credits) without Deal Desk escalation. Discounts don't stack with an existing ACD; PAYGO discount and SS-CACO can combine; not CSP; separate from Agent P3. As of Oct 2026: verify in EmpGuide/WCF before quoting.",
    "guardrails": [
        "Never claim a competitor lacks agents, MCP, evaluations, guardrails or identity: they have them. Compete on where trust is anchored.",
        "Azure Databricks is a first-party Azure service: never position it against Azure; in co-sell accounts plan jointly.",
        "Genie is free to users through 31 Jan 2027: place Genie as a governed tool; don't fight it.",
        "Mirroring replicates data into OneLake and manages the sync; shortcuts don't copy. Don't call mirrored databases \"zero copy\". The mirrored Azure Databricks catalog reads Unity Catalog tables through shortcuts.",
        "Capability status lives in this guide only (section O). The demo never shows a status label. Check the table before you promise anything, and confirm per tenant, region and licence.",
        "Agent 365 governs third-party agents at identity level only when they are onboarded with the Agent 365 SDK; others can self-register in the registry.",
        "Never name competitors on customer-facing material, and never show internal slides or this guide to a customer.",
        "Commercial numbers are as of Oct 2026: verify in EmpGuide/WCF before quoting. CAF = Cloud Accelerate Factory; no-cost only for eligible, approved scope.",
        "Always use the full workshop name \"Data Everywhere, Unlocked\".",
    ],
    "capabilityStatus": [
        {"area": "Identity", "capability": "Microsoft Entra Agent ID", "status": "GA"},
        {"area": "Identity", "capability": "Conditional Access for agents (Agent 365 licensing)", "status": "GA"},
        {"area": "Identity", "capability": "Agent risk in ID Protection", "status": "Preview"},
        {"area": "Identity", "capability": "Agent lifecycle policies", "status": "Preview"},
        {"area": "Runtime", "capability": "Foundry Agent Service (next generation) and prompt agents", "status": "GA", "note": "Since Mar 2026"},
        {"area": "Runtime", "capability": "Foundry hosted agents", "status": "GA"},
        {"area": "Runtime", "capability": "Voice Live integration with hosted agents", "status": "GA", "note": "Jul to Aug 2026 update"},
        {"area": "Runtime", "capability": "Routines (scheduled and event-based runs)", "status": "GA", "note": "24 Sep 2026"},
        {"area": "Runtime", "capability": "Reminder tool for hosted agents", "status": "Preview"},
        {"area": "Runtime", "capability": "Memory in Agent Service", "status": "Preview"},
        {"area": "Runtime", "capability": "Private networking (bring your own VNet, no public egress)", "status": "GA"},
        {"area": "Tools", "capability": "Foundry Toolboxes", "status": "GA", "note": "Jul to Aug 2026 update"},
        {"area": "Tools", "capability": "Tool search and agent skills", "status": "Preview"},
        {"area": "Tools", "capability": "OAuth identity passthrough on MCP connections", "status": "GA", "note": "Preview through the Genie, Snowflake and Fabric IQ Toolbox connectors"},
        {"area": "Tools", "capability": "Azure Databricks Genie as a Foundry tool", "status": "Preview"},
        {"area": "Tools", "capability": "Databricks managed MCP servers", "status": "Preview"},
        {"area": "Tools", "capability": "Snowflake-managed MCP server (Cortex Agents)", "status": "GA", "note": "On the Snowflake side"},
        {"area": "Context", "capability": "Foundry IQ knowledge bases", "status": "Mixed", "note": "GA and preview by feature and API version"},
        {"area": "Context", "capability": "Fabric IQ", "status": "GA", "note": "Since Jun 2026"},
        {"area": "Context", "capability": "Fabric IQ ontology", "status": "Preview"},
        {"area": "Context", "capability": "Ontologies as Foundry knowledge sources", "status": "Preview"},
        {"area": "Context", "capability": "Fabric IQ in Microsoft 365 Copilot Chat", "status": "GA", "note": "The Jun 2026 Build blog listed it for Frontier customers: confirm before promising"},
        {"area": "Context", "capability": "Work IQ APIs", "status": "GA", "note": "16 Jun 2026"},
        {"area": "Data", "capability": "OneLake shortcuts (S3, GCS, Iceberg, SharePoint, OneDrive)", "status": "GA"},
        {"area": "Data", "capability": "OneLake mirroring (most sources) and the mirrored Azure Databricks catalog", "status": "GA"},
        {"area": "Data", "capability": "OneLake security", "status": "GA"},
        {"area": "Quality", "capability": "Foundry evaluations and continuous evaluation", "status": "GA", "note": "Since Mar 2026"},
        {"area": "Quality", "capability": "Rubric evaluators", "status": "Preview"},
        {"area": "Quality", "capability": "Evaluation GitHub Action", "status": "Preview"},
        {"area": "Quality", "capability": "Agent optimizer", "status": "Preview"},
        {"area": "Quality", "capability": "AI red teaming", "status": "GA"},
        {"area": "Controls", "capability": "Prompt shields", "status": "GA"},
        {"area": "Controls", "capability": "Agent guardrails at tool call and tool response", "status": "Preview"},
        {"area": "Governance", "capability": "Microsoft Agent 365", "status": "GA", "note": "Commercial, per user, since 1 May 2026; some capabilities in preview"},
        {"area": "Governance", "capability": "Foundry Control Plane observability", "status": "GA", "note": "Since Apr 2026"},
        {"area": "Governance", "capability": "Foundry Control Plane fleet view across projects", "status": "Preview"},
        {"area": "Governance", "capability": "Publish to Agent 365 from Foundry", "status": "Preview"},
        {"area": "Governance", "capability": "Purview DSPM for AI and audit of agent interactions", "status": "GA"},
        {"area": "Governance", "capability": "Defender threat detection for agents", "status": "Preview"},
        {"area": "Distribution", "capability": "Publish Foundry agents to Microsoft 365 Copilot and Teams", "status": "GA"},
        {"area": "Autonomy", "capability": "Autopilots in Foundry (Frontier program)", "status": "Preview"},
    ],
    "statusAsOf": "22 Oct 2026",
    "capabilityStatusNote": "Checked 22 Oct 2026 against Microsoft Learn and the Microsoft Foundry blog. For your awareness only: the demo never shows a status label. Check this table before you promise anything, and confirm per tenant, region and licence.",
    "statusSources": [
        {"title": "Foundry Hosted Agents (Microsoft Learn)", "url": "https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent"},
        {"title": "Foundry Agent Service is GA (Microsoft Foundry blog, 16 Mar 2026)", "url": "https://devblogs.microsoft.com/foundry/foundry-agent-service-ga/"},
        {"title": "Routines in Microsoft Foundry are generally available (24 Sep 2026)", "url": "https://devblogs.microsoft.com/foundry/from-chatbots-to-automated-assistants-routines-in-microsoft-foundry-are-now-generally-available/"},
        {"title": "What's new in Microsoft Foundry: July and August 2026", "url": "https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-july-august-2026/"},
        {"title": "Microsoft Agent 365 overview (Microsoft Learn)", "url": "https://learn.microsoft.com/en-us/microsoft-agent-365/overview"},
        {"title": "What is Foundry IQ? (Microsoft Learn)", "url": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq"},
        {"title": "Microsoft Build 2026: Fabric and Microsoft Databases (Azure blog)", "url": "https://azure.microsoft.com/en-us/blog/microsoft-build-2026-building-agentic-apps-with-microsoft-fabric-and-microsoft-databases/"},
        {"title": "Announcing the new Work IQ APIs (2 Jun 2026)", "url": "https://www.microsoft.com/en-us/copilot/blog/2026/06/02/announcing-the-new-work-iq-apis/"},
        {"title": "Memory in Foundry Agent Service (Microsoft Learn)", "url": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-memory"},
        {"title": "Guardrails and controls overview in Microsoft Foundry (Microsoft Learn)", "url": "https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview"},
    ],
    "learn": [
        {"topic": "Runtime", "title": "What is Microsoft Foundry Agent Service?", "url": "https://learn.microsoft.com/en-us/azure/foundry/agents/overview"},
        {"topic": "Runtime", "title": "Foundry hosted agents with Microsoft Agent Framework", "url": "https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent"},
        {"topic": "Identity", "title": "What is Microsoft Entra Agent ID?", "url": "https://learn.microsoft.com/en-us/entra/agent-id/what-is-microsoft-entra-agent-id"},
        {"topic": "Governance", "title": "Microsoft Agent 365 overview", "url": "https://learn.microsoft.com/en-us/microsoft-agent-365/overview"},
        {"topic": "Context", "title": "What is Foundry IQ?", "url": "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq"},
        {"topic": "Controls", "title": "Guardrail intervention points in Microsoft Foundry", "url": "https://learn.microsoft.com/en-us/azure/foundry/guardrails/intervention-points"},
        {"topic": "Azure Databricks", "title": "Unity Catalog row filters and column masks", "url": "https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/filters-and-masks/"},
        {"topic": "Microsoft Fabric", "title": "Data security in OneLake", "url": "https://learn.microsoft.com/en-us/fabric/onelake/security/get-started-security"},
        {"topic": "Snowflake", "title": "Mirroring Snowflake in Microsoft Fabric", "url": "https://learn.microsoft.com/en-us/fabric/mirroring/snowflake"},
    ],
    "roles": {
        "order": ["biz", "tech"],
        "biz": {"name": "Business", "short": "Biz", "color": "#5a2fc4", "minutes": 15,
                "focus": "The pain today, the new experience, why it can be trusted and what it is worth",
                "fw": ["The pain today", "The new experience", "Why it can be trusted", "Value and outcomes", "Next decision"],
                "audience": "Business owners and executives: the line-of-business leader, the CFO or COO, the CIO or CDO, and the CISO"},
        "tech": {"name": "Technical", "short": "Tech", "color": "#0a8f9b", "minutes": 25,
                 "focus": "Today's gap, the trusted flow, how trust is enforced and how we prove it in your tenant",
                 "fw": ["Today's gap", "The trusted flow", "How trust is enforced", "Proof in your tenant", "Integration path and win criteria"],
                 "audience": "Enterprise and solution architects, AI platform leads, identity and security architects, data platform owners"},
    },
}

# ---- kit defaults (contract section 11 and later): inline defaults for every newer kit key, generated from assets/kit.json by
# _scratch/t/kit_v4_inline.py, so the template works when kit.json is missing; kit.json wins when present.
KIT_V4 = {'runs': {'order': ['exec', 'biz', 'tech'],
          'exec': {'name': 'Business · Executive cut',
                   'short': 'Exec',
                   'role': 'biz',
                   'lens': 'plain',
                   'minutes': 12,
                   'color': '#b4237a',
                   'focus': 'One story, one number and three moments: secure access set up once, the near miss, and a plug-in '
                            'against a trusted agent',
                   'audience': 'The executive sponsor, the line-of-business leader, the CFO or COO, the CIO and the CISO, when '
                               'time is short',
                   'runLine': 'About 12 minutes: the agent landscape and the trust boundary, meet the customer, the one decision, '
                              "seven short acts, Friday's outcome and how we start.",
                   'scenes': ['s00', 's01', 's03', 'e04', 'e05', 'e06', 'e07', 'e08', 'e09', 'e10', 's11', 's13']},
          'biz': {'name': 'Business · Full story',
                  'short': 'Biz',
                  'role': 'biz',
                  'lens': 'plain',
                  'minutes': 17,
                  'color': '#5a2fc4',
                  'focus': 'The pain today, the new experience, why it can be trusted and what it is worth',
                  'audience': 'Business owners and executives with a full hour: the line-of-business leader, the CFO or COO, the '
                              'CIO or CDO, and the CISO',
                  'runLine': 'About 17 minutes: the agent landscape, meet the customer, today, the decision, the seven acts in '
                             'full, Friday, the next horizon and how we start.',
                  'scenes': ['s00', 's01', 's02', 's03', 's04', 's05', 's06', 's07', 's08', 's09', 's10', 's11', 's12', 's13']},
          'tech': {'name': 'Technical',
                   'short': 'Tech',
                   'role': 'tech',
                   'lens': 'technical',
                   'minutes': 29,
                   'color': '#0a8f9b',
                   'focus': "Today's gap, the trusted flow, how trust is enforced and how we prove it in your tenant",
                   'audience': 'Enterprise and solution architects, AI platform leads, identity and security architects, data '
                               'platform owners',
                   'runLine': 'About 29 minutes plus backups: the same story in the technical lens, then one request end to end, '
                              'the trust profile, two identities, the Toolbox control point, the data path to one governed copy, '
                              'four intervention points and the near miss, the quality gate, cost per outcome and governed like an '
                              'employee.',
                   'scenes': ['s00',
                              's01',
                              's02',
                              's03',
                              's04',
                              's05',
                              's06',
                              's07',
                              's08',
                              's09',
                              's10',
                              's11',
                              's14',
                              's15',
                              's16',
                              's17',
                              's22',
                              's18',
                              's19',
                              's20',
                              's21',
                              's12',
                              's13',
                              'b01',
                              'b02',
                              'b03',
                              'b04',
                              'b05']}},
 'exec': {'headlineWords': 14,
          'supportWords': 35,
          'beforeWords': 16,
          'proofLabelWords': 12,
          'frameNumbers': 2,
          'momentWords': 110,
          'castNamed': 3,
          'requestWords': 28,
          'oneBreathWords': 32,
          'execMinutes': 13,
          'bizMinutes': 18,
          'techMinutes': 31,
          'outputLabelWords': 8,
          'outputPlainWords': 22},
 'lines': {'act4': 'A system prompt is a suggestion. A guardrail is enforcement.',
           'toolbox': 'Set up secure access once. Reuse it everywhere.',
           'builders': 'Makers build in Copilot Studio. Pro developers build on Foundry. Two kinds of builders, one governed agent '
                       'estate.',
           'landscape': 'Every system you run now ships agents. Each one reaches into your data.',
           'boundaryQ': 'Where do you draw your trust boundary?',
           'boundary': 'Draw the trust boundary at the enterprise layer, where identity already lives.',
           'keepAgents': 'Keep platform agents, use them as governed tools, govern once.',
           'zoom': 'Zoom into one agent. Trust can break at every turn of the loop.',
           'loopAsk': 'Which of these eight could you answer for your agents today?',
           'nearMiss': 'The near miss nobody would have noticed.',
           'guards': 'Every tool call passes the same four guards, even when the danger comes back in the response.',
           'insiders': 'Agents are your newest insiders.',
           'finance': 'Every token accounted for. From a surprise bill to a cost per outcome you can govern.',
           'alignAsk': 'Align in two hours on the one you doubt most. Prove one agent. Then scale.',
           'rowsDecision': 'A data agent returns rows. A trusted agent returns a decision.',
           'plugin': 'Same Copilot experience. A plug-in answers. A trusted agent decides, inside your boundary.',
           'inherit': 'Controls that are inherited, not rebuilt, are the only way the hundredth agent is as safe as the first.',
           'models': 'Your data stays where it lives. Your models already run the business.',
           'modelsValue': 'Fabric IQ brings that meaning to Microsoft 365 Copilot and every Foundry agent, as a governed tool: the '
                          'same measures and the same security, as each person. Nobody redefines anything.',
           'modelsPlain': 'The agent uses the same numbers as the reports your leaders already trust.'},
 'landscape': {'headline': 'Every system you run now ships agents. Each one reaches into your data.',
               'boundaryQ': 'Where do you draw your trust boundary?',
               'boundary': 'Draw the trust boundary at the enterprise layer, where identity already lives.',
               'keepAgents': 'Keep platform agents, use them as governed tools, govern once.',
               'zoom': 'Zoom into one agent. Trust can break at every turn of the loop.',
               'loopAsk': 'Which of these eight could you answer for your agents today?',
               'tiles': [{'name': 'Your data platform',
                          'agent': 'its own question-answering agent',
                          'reaches': 'the cleaned, trusted data'},
                         {'name': 'Microsoft 365', 'agent': 'Copilot', 'reaches': 'mail, files, chats and meetings'},
                         {'name': 'Your customer system', 'agent': 'its built-in agents', 'reaches': 'customers, cases and offers'},
                         {'name': 'Your service desk', 'agent': 'its built-in agents', 'reaches': 'tickets and requests'},
                         {'name': 'Your own apps',
                          'agent': 'agents your teams are building',
                          'reaches': 'orders, claims and records'},
                         {'name': 'Outside partners', 'agent': 'agents that call in', 'reaches': 'whatever you connect them to'}],
               'unseen': 'Then the part nobody can see: agents calling other agents and tools, some outside your walls, and shadow '
                         'agents nobody approved.',
               'shared': 'What can all of this share? Identity. Your people already sign in through Microsoft Entra, and every '
                         'agent you build can get its own ID.',
               'options': [{'key': 'platform',
                            'label': 'Draw it around one data platform',
                            'plain': 'It governs that platform well, but every other agent keeps its own rules, its own sign-in '
                                     'and its own audit trail.'},
                           {'key': 'enterprise',
                            'label': 'Draw it at the enterprise layer, where identity lives',
                            'plain': 'Every agent gets its own ID, is proven against your definition of good, is guarded at every '
                                     'call and sits on one list.'}],
               'governedTool': 'governed tool',
               'oneBoundary': 'One boundary, one identity plane, one audit trail.',
               'scaleNote': "Multiply one agent's eight answers by every agent in your landscape."},
 'trustLoopOrder': ['identity', 'access', 'context', 'tools', 'guardrails', 'proof', 'oversight', 'lifecycle'],
 'scorecard': {'prompt': "For your agents today, can you show it, do you only believe it, or can't you answer?",
               'states': ['We can show it', 'We believe it', "We can't answer"],
               'line': "By the end you'll see each one answered for <customer>.",
               'closePrompt': 'Score yourselves on the five. Which one do you doubt most?',
               'printNote': "Print this page and score each question with the room: we can show it, we believe it, or we can't "
                            'answer.',
               'unset': 'Score it'},
 'toolbox': {'name': 'Foundry Toolbox',
             'gloss': 'one Foundry Toolbox to every system, built once by the platform team and reused by every agent',
             'line': 'Set up secure access once. Reuse it everywhere.',
             'knowLabel': 'What agents know',
             'doLabel': 'What agents can do',
             'reuseLabel': 'Reused by',
             'reuseLine': 'The platform team builds it once. Every team reuses it.',
             'securityLine': "Security doesn't depend on every developer getting it right.",
             'searchLine': 'It loads only the tools each question needs.',
             'versionLine': 'A new version is promoted, or rolled back, without redeploying a single agent.',
             'sceneTitle': 'The Foundry Toolbox: every tool call, one control point.',
             'viaPlain': 'through the Foundry Toolbox',
             'viaTech': 'via Foundry Toolbox <toolbox> <version> · <server> · as <identity>',
             'guardsTitle': 'Four guards on every call',
             'guardsFooter': 'A system prompt is a suggestion. A guardrail is enforcement.',
             'guards': [{'key': 'authorize',
                         'label': 'Authorize',
                         'plainLabel': 'Check who is asking',
                         'plain': "Checks the agent's own ID and the person it acts for, on every call, so each system shows only "
                                  'what that person may see.',
                         'tech': "The agent signs in to the Toolbox with its own Microsoft Entra Agent ID; the user's identity "
                                 'reaches each tool through OAuth identity passthrough (on-behalf-of), and the source enforces its '
                                 'own permissions.'},
                        {'key': 'call',
                         'label': 'Guard the call',
                         'plainLabel': 'Check the request',
                         'plain': 'Checks what the agent is about to ask a system for: nothing outside its job, and no personal '
                                  "details sent where they don't belong.",
                         'tech': 'A guardrail at the tool call intervention point checks the arguments for personal data, prompt '
                                 'attacks and task adherence before the call leaves.'},
                        {'key': 'response',
                         'label': 'Guard the response',
                         'plainLabel': 'Check what comes back',
                         'plain': 'Checks what each system sends back before the agent reads it, and stops personal details or '
                                  'hidden instructions there.',
                         'tech': 'A guardrail at the tool response intervention point screens the payload for personal data and '
                                 'indirect prompt injection before the model reads it; the blocked run lands in the trace.'},
                        {'key': 'approve',
                         'label': 'Approve the write',
                         'plainLabel': 'A person approves',
                         'plain': 'Anything that changes a record waits for a named person to approve that exact change, and then '
                                  'runs once.',
                         'tech': 'Write tools are marked require_approval; the agent runtime pauses, shows the person the exact '
                                 'call and arguments, and invokes it once on approval.'}],
             'statusLabels': {'passed': 'Passed',
                              'blocked': 'Blocked',
                              'masked': 'Masked',
                              'approved': 'Approved',
                              'waiting': 'Waiting for a person'},
             'gates': [{'key': 'authorize',
                        'label': 'Authorize',
                        'tech': 'Credentials are injected and refreshed on the connection with Microsoft Entra and OAuth identity '
                                "passthrough, or the agent's own identity. No secrets in agent code."},
                       {'key': 'guardInput',
                        'label': 'Guard input',
                        'tech': 'Before a call leaves, a guardrail checks it for personal data, prompt attacks and whether it fits '
                                'the task.'},
                       {'key': 'call',
                        'label': 'Call',
                        'tech': "Tool search loads only the tools the request needs; anything that writes is marked for a person's "
                                'approval, which the agent runtime enforces; the source applies its own permissions.'},
                       {'key': 'guardOutput',
                        'label': 'Guard output',
                        'tech': 'The response is screened for personal data and hidden instructions before the model ever sees '
                                'it.'},
                       {'key': 'trace',
                        'label': 'Trace',
                        'tech': "Every call is traced against the Toolbox version, so tomorrow's failure becomes the next "
                                'evaluation.'}],
             'interventionPoints': [{'key': 'userInput',
                                     'label': 'User input',
                                     'plainLabel': 'What comes in',
                                     'plain': 'What the person types, or a document they paste in, is checked before the agent '
                                              'acts on it.',
                                     'tech': 'Prompt shields detect jailbreaks and instructions hidden in documents; the input is '
                                             'blocked before it reaches the model.'},
                                    {'key': 'toolCall',
                                     'label': 'Tool call',
                                     'plainLabel': 'What it asks for',
                                     'plain': 'What the agent is about to ask a system for is checked before the request leaves.',
                                     'tech': 'The proposed tool name and arguments are scanned (personal data, task adherence, '
                                             'harmful content); a failed check stops the call.'},
                                    {'key': 'toolResponse',
                                     'label': 'Tool response',
                                     'plainLabel': 'What comes back',
                                     'plain': 'What a system sends back is checked before the agent reads it. This is where the '
                                              'near miss was caught.',
                                     'tech': 'The full payload from each tool is scanned for indirect prompt injection and '
                                             "personal data before it enters the agent's context or memory."},
                                    {'key': 'output',
                                     'label': 'Output',
                                     'plainLabel': 'What it answers',
                                     'plain': 'The answer the person sees is checked before it is shown.',
                                     'tech': 'The final content is checked for protected material, groundedness and the business '
                                             'policy before it is returned.'}],
             'modelOnly': 'Guardrails applied only at the model level leave the tool paths exposed.',
             'techPoints': [{'key': 'endpoint',
                             'label': 'One endpoint',
                             'text': 'One Toolbox behind one MCP-compatible endpoint; agents discover every tool at run time, and '
                                     'tools are added or changed without touching agent code.'},
                            {'key': 'identity',
                             'label': 'Agent and user identity on every call',
                             'text': "The agent authenticates with its own Microsoft Entra Agent ID; the user's identity flows to "
                                     'each tool through OAuth identity passthrough, so every source enforces its own rules.'},
                            {'key': 'secrets',
                             'label': 'Credentials injected, no secrets in code',
                             'text': 'Keys and tokens live on the project connection; the Toolbox injects and refreshes them, so '
                                     'no agent carries a secret.'},
                            {'key': 'versions',
                             'label': 'Versions without redeploying agents',
                             'text': 'Toolbox versions are immutable snapshots; promote a new default or point it back at the last '
                                     'one, and every agent picks it up with no redeploy.'},
                            {'key': 'toolSearch',
                             'label': 'Tool search',
                             'text': 'The agent sees tool_search and call_tool plus any pinned tools, and loads only the tools a '
                                     'request needs, so hundreds of tools never flood the prompt.'},
                            {'key': 'trace',
                             'label': 'Every call traced',
                             'text': 'OpenTelemetry traces for every call, tied to the agent, the user and the Toolbox version.'},
                            {'key': 'guardrails',
                             'label': 'Guardrails set once',
                             'text': 'Guardrails attach to the Toolbox and screen tool inputs and outputs for every agent and MCP '
                                     'client that uses it.'},
                            {'key': 'approvals',
                             'label': 'Approvals the runtime enforces',
                             'text': 'require_approval is a flag on the tool; the agent runtime pauses the exact call for a '
                                     'person. A system prompt alone is not enforcement.'},
                            {'key': 'open',
                             'label': 'Foundry-homed, not Foundry-bound',
                             'text': 'Created and governed in Microsoft Foundry; Agent Framework, LangGraph or any MCP client can '
                                     'call the same endpoint.'},
                            {'key': 'platformAgents',
                             'label': 'Platform agents as governed tools',
                             'text': 'Platform agents you already run, such as Genie spaces, Fabric data agents or Cortex agents, '
                                     'plug in over their own managed MCP servers as governed tools; each platform keeps enforcing '
                                     'its own permissions.'}],
             'value': [{'key': 'extensible',
                        'label': 'Extensible',
                        'plain': 'Add a system once, and every agent can use it.',
                        'tech': 'Add a tool without touching agent code.'},
                       {'key': 'governed',
                        'label': 'Governed',
                        'plain': 'The same guards on every call, and a person approves every change.',
                        'tech': 'Guardrails set once at the Toolbox, with approvals before writes.'},
                       {'key': 'secure',
                        'label': 'Secure',
                        'plain': 'No passwords or keys hidden inside agents.',
                        'tech': 'Credentials injected and refreshed with Entra and OAuth identity passthrough; no secrets in '
                                'agents.'},
                       {'key': 'scalable',
                        'label': 'Scalable',
                        'plain': 'Hundreds of systems, and each question still loads only what it needs.',
                        'tech': 'Tool search keeps hundreds of tools out of the prompt.'}]},
 'builders': {'headline': 'Makers build in Copilot Studio. Pro developers build on Foundry. Two kinds of builders, one governed '
                          'agent estate.',
              'maker': {'label': 'Makers build in Copilot Studio',
                        'tool': 'Copilot Studio',
                        'who': 'People in the business who know the process best: operations, finance, HR, the service desk',
                        'plain': 'They describe an agent, test it and publish it in hours, without waiting for IT.',
                        'tech': "Copilot Studio agents run on Copilot Studio's own runtime; they can call Foundry agents as "
                                'connected agents and use Foundry models and Foundry IQ.'},
              'pro': {'label': 'Pro developers build on Microsoft Foundry',
                      'tool': 'Microsoft Foundry',
                      'who': 'Engineering teams that build the agents behind core workflows, with code, scale and proof',
                      'plain': 'They work in code, with any framework and any model, and every release is proven before it ships.',
                      'tech': 'Code-first agents run on Foundry Agent Service as prompt or hosted agents, each with its own '
                              'Microsoft Entra Agent ID, versions and tracing.'},
              'line': 'One registry. Each agent has its own ID.',
              'together': "A maker's agent can call a pro-built agent. Both use the same models and knowledge, both publish into "
                          'Microsoft 365 Copilot and Teams, and both are governed in one place.',
              'inside': [{'name': 'Models', 'plain': 'the brain'},
                         {'name': 'Prompt agents', 'plain': 'configured, not coded'},
                         {'name': 'Hosted agents', 'plain': 'your own code, in any framework, in a sealed workspace'},
                         {'name': 'Toolbox', 'plain': 'safe hands into your systems'},
                         {'name': 'Foundry IQ', 'plain': 'your knowledge, with its permissions kept'},
                         {'name': 'Memory', 'plain': 'it remembers what it should'},
                         {'name': 'Agent ID', 'plain': 'its badge'},
                         {'name': 'Evaluations', 'plain': 'its report card'},
                         {'name': 'Tracing', 'plain': 'its flight recorder'},
                         {'name': 'Versions', 'plain': 'its release train'}]},
 'finops': {'headline': 'Every token accounted for. From a surprise bill to a cost per outcome you can govern.',
            'sceneTitle': 'Every token accounted for: cost per outcome.',
            'plain': 'AI spend becomes a governed line item with an owner, a budget and a return, measured per outcome.',
            'lenses': [{'key': 'gateway',
                        'name': 'The AI gateway',
                        'text': 'Meters every call per team and app.',
                        'tech': 'API Management as the AI gateway meters every proxied model, MCP and agent-to-agent call per team '
                                'and app, with token quotas.'},
                       {'key': 'foundry',
                        'name': 'Microsoft Foundry',
                        'text': 'Shows cost per agent next to quality.',
                        'tech': 'Foundry shows cost, tokens, runs and latency per agent next to its evaluation scores, with '
                                'project token limits.'},
                       {'key': 'agent365',
                        'name': 'Agent 365',
                        'text': 'Spending policies and chargeback for every agent.',
                        'tech': 'Agent 365 covers Microsoft 365 Copilot, Copilot Studio and other agents with spending policies '
                                'and departmental chargeback.'}],
            'ledger': 'One ledger, shared numbers: cost per agent run, cost per outcome and anomalies, reconciled in Azure Cost '
                      'Management.',
            'plan': 'Plan: forecast per use case, choose models on price and performance, commit capacity where it pays.',
            'manage': 'Manage: meter every call and every agent, set budgets, caps and spending policies, and show back the cost '
                      'before you charge it back.',
            'optimize': 'Optimize: route to the right-sized model, cache, batch, trim the context, and let the optimizer find '
                        'better versions.',
            'questions': ['What are we spending?',
                          'Who pays?',
                          'How do we stop overspend?',
                          'How do we cut cost per outcome?',
                          "What's the return?"],
            'crawl': 'Crawl, walk, run: see every call, attribute it and cap it, then optimize and charge back.',
            'iceberg': 'Most enterprises see only the tip: model usage. Under the waterline sit retrieval, infrastructure, '
                       'monitoring and retries.',
            'goal': "The goal isn't cheaper AI usage; it's a better cost per outcome at the same or higher quality."},
 'trustProfile': [{'key': 'identity', 'analogy': 'a staff badge'},
                  {'key': 'access', 'analogy': "a key card that opens only that person's doors"},
                  {'key': 'context', 'analogy': "the team's playbook"},
                  {'key': 'tools', 'analogy': 'one front desk for every system'},
                  {'key': 'proof', 'analogy': 'an inspection before it ships'},
                  {'key': 'guardrails', 'analogy': 'security at the door and at the exit'},
                  {'key': 'lifecycle', 'analogy': 'a scheduled review, with the last version kept ready'},
                  {'key': 'oversight', 'analogy': 'building security that can switch any badge off'}],
 'plainLanguage': {'nameOnce': [{'term': 'Microsoft Foundry', 'gloss': 'where developers build, prove and run trusted agents'},
                                {'term': 'Foundry Toolbox',
                                 'gloss': 'one Foundry Toolbox to every system, built once by the platform team and reused by '
                                          'every agent'},
                                {'term': 'Agent 365', 'gloss': 'one list of every agent, with its owner and an off switch'},
                                {'term': 'Copilot Studio', 'gloss': 'where business teams build their own agents, without code'},
                                {'term': 'Microsoft Entra',
                                 'gloss': 'the company sign-in that already knows every person, and now every agent'}],
                   'allowed': [{'term': 'guardrail', 'gloss': 'a rule enforced outside the AI, on every call'}],
                   'allowLines': ['A system prompt is a suggestion. A guardrail is enforcement.',
                                  'Every token accounted for. From a surprise bill to a cost per outcome you can govern.',
                                  'Every token accounted for.',
                                  'Set up secure access once. Reuse it everywhere.',
                                  'Your data stays where it lives. Your models already run the business.',
                                  'Fabric IQ brings that meaning to Microsoft 365 Copilot and every Foundry agent, as a governed '
                                  'tool: the same measures and the same security, as each person. Nobody redefines anything.'],
                   'avoid': [{'term': 'Entra Agent ID', 'say': "the agent's own ID, like an employee badge"},
                             {'term': 'Agent ID', 'say': "the agent's own ID"},
                             {'term': 'Entra ID', 'say': 'your company sign-in'},
                             {'term': 'Conditional Access', 'say': 'sign-in rules that check the device, the place and the risk'},
                             {'term': 'on-behalf-of', 'say': 'acting for the person, with only her access'},
                             {'term': 'OBO', 'say': 'acting for the person, with only her access'},
                             {'term': 'OAuth', 'say': 'a secure sign-in handshake'},
                             {'term': 'token', 'say': 'a short-lived pass (for sign-in); for cost, say AI usage'},
                             {'term': 'service principal', 'say': 'a shared system account'},
                             {'term': 'managed identity', 'say': "the system's own sign-in"},
                             {'term': 'least privilege', 'say': 'only the access the job needs'},
                             {'term': 'RBAC', 'say': 'access by role'},
                             {'term': 'ABAC', 'say': 'access by attributes, such as region or team'},
                             {'term': 'access package', 'say': 'time-limited access that must be renewed'},
                             {'term': 'joiner-mover-leaver', 'say': 'joining, changing roles and leaving'},
                             {'term': 'agent user account', 'say': 'its own work account, like a new hire'},
                             {'term': 'row-level security', 'say': 'each person sees only the rows (records) they may see'},
                             {'term': 'RLS', 'say': 'each person sees only their own rows'},
                             {'term': 'row filter', 'say': 'each person sees only their own rows'},
                             {'term': 'column mask', 'say': "hiding sensitive fields from people who shouldn't see them"},
                             {'term': 'Unity Catalog', 'say': "the data platform's own access rules"},
                             {'term': 'semantic model', 'say': 'the business definitions your reports already use'},
                             {'term': 'ontology', 'say': 'a map of the business: what things are and how they connect'},
                             {'term': 'lakehouse', 'say': "the company's main data store"},
                             {'term': 'medallion', 'say': 'the cleaned, trusted data'},
                             {'term': 'gold layer', 'say': 'the cleaned, trusted data'},
                             {'term': 'ETL', 'say': 'copying data from one system to another'},
                             {'term': 'mirroring', 'say': 'a copy kept in sync automatically'},
                             {'term': 'OneLake shortcut', 'say': 'a link to the data where it already lives'},
                             {'term': 'OneLake', 'say': 'one view over all your data, without copying it'},
                             {'term': 'schema', 'say': 'the structure of the data'},
                             {'term': 'SQL', 'say': 'a data lookup'},
                             {'term': 'JSON', 'say': 'the raw data'},
                             {'term': 'PII', 'say': 'personal details'},
                             {'term': 'DLP', 'say': 'rules that stop sensitive data from leaving'},
                             {'term': 'exfiltration', 'say': 'data being smuggled out'},
                             {'term': 'Foundry IQ',
                              'say': "the agent's library of policies and documents, with their permissions kept"},
                             {'term': 'Fabric IQ', 'say': 'the business definitions and map the agent reads'},
                             {'term': 'Work IQ', 'say': 'what is happening in your email, meetings and chats'},
                             {'term': 'Genie', 'say': "the data platform's question-answering assistant"},
                             {'term': 'Cortex', 'say': "the data platform's question-answering assistant"},
                             {'term': 'LLM', 'say': 'the AI model'},
                             {'term': 'large language model', 'say': 'the AI model'},
                             {'term': 'retrieval-augmented generation', 'say': 'looking things up before answering'},
                             {'term': 'grounding', 'say': 'answering from your own documents and data'},
                             {'term': 'embedding', 'say': 'a search index that matches meaning'},
                             {'term': 'vector', 'say': 'a search index that matches meaning'},
                             {'term': 'hallucination', 'say': 'a made-up answer'},
                             {'term': 'inference', 'say': "the AI's thinking time"},
                             {'term': 'fine-tuning', 'say': 'training the model further on your examples'},
                             {'term': 'model router', 'say': 'something that picks the right AI model for each question'},
                             {'term': 'provisioned throughput', 'say': 'reserved capacity at a set price'},
                             {'term': 'PTU', 'say': 'reserved capacity at a set price'},
                             {'term': 'MCP', 'say': 'a standard way to connect tools'},
                             {'term': 'A2A', 'say': 'agents handing work to other agents'},
                             {'term': 'API', 'say': "a system's doorway for other systems"},
                             {'term': 'SDK', 'say': 'a developer toolkit'},
                             {'term': 'agent framework', 'say': 'the toolkit developers build agents with'},
                             {'term': 'runtime', 'say': 'the place where agents run'},
                             {'term': 'hosted agent', 'say': 'an agent running in its own safe space'},
                             {'term': 'sandbox', 'say': 'a sealed workspace'},
                             {'term': 'endpoint', 'say': 'a web address other systems call'},
                             {'term': 'webhook', 'say': 'an automatic message between systems'},
                             {'term': 'tool call', 'say': 'a lookup or action the agent takes'},
                             {'term': 'tool response', 'say': 'what the system sends back'},
                             {'term': 'payload', 'say': 'what the system sent back'},
                             {'term': 'orchestration', 'say': 'coordinating the steps'},
                             {'term': 'latency', 'say': 'wait time'},
                             {'term': 'private endpoint', 'say': 'a private connection that never touches the public internet'},
                             {'term': 'virtual network', 'say': 'your private network'},
                             {'term': 'VNet', 'say': 'your private network'},
                             {'term': 'customer-managed keys', 'say': 'you hold the keys to your own data'},
                             {'term': 'rubric', 'say': "the team's quality bar: what a good answer must do"},
                             {'term': 'evaluator', 'say': 'an automatic checker'},
                             {'term': 'evals', 'say': 'test runs against the quality bar'},
                             {'term': 'golden dataset', 'say': 'real questions with known right answers'},
                             {'term': 'golden set', 'say': 'real questions with known right answers'},
                             {'term': 'red teaming', 'say': 'trying to trick it on purpose, before anyone else does'},
                             {'term': 'pull request', 'say': 'a proposed change waiting for review'},
                             {'term': 'CI/CD', 'say': 'the release line every change goes through'},
                             {'term': 'canary', 'say': 'trying the new version with a few people first'},
                             {'term': 'rollback', 'say': 'the way back to the last good version'},
                             {'term': 'immutable version', 'say': "a version that can't be changed once released"},
                             {'term': 'optimizer', 'say': 'a tool that proposes improvements, which your tests decide'},
                             {'term': 'tracing', 'say': 'a step-by-step record of what the agent did'},
                             {'term': 'telemetry', 'say': 'usage records'},
                             {'term': 'observability', 'say': 'seeing what the agent did, step by step'},
                             {'term': 'intervention point', 'say': 'a checkpoint'},
                             {'term': 'prompt injection', 'say': 'a hidden instruction slipped into a document or email'},
                             {'term': 'system prompt',
                              'say': "the agent's written instructions (the Act 4 line may stay word for word)"},
                             {'term': 'jailbreak', 'say': 'talking the agent out of its rules'},
                             {'term': 'prompt shield', 'say': 'a check that spots hidden instructions'},
                             {'term': 'Purview', 'say': 'the labels and rules that protect sensitive information'},
                             {'term': 'Defender', 'say': "the security team's watch"},
                             {'term': 'DSPM', 'say': 'a check of where sensitive data sits and who can reach it'},
                             {'term': 'posture management', 'say': 'a regular security health check'},
                             {'term': 'zero trust', 'say': 'check every request; trust nothing by default'},
                             {'term': 'attack surface', 'say': 'ways in for an attacker'},
                             {'term': 'threat model', 'say': 'the list of what could go wrong, and the test for each'},
                             {'term': 'control plane', 'say': 'one place to see and manage every agent'},
                             {'term': 'agent registry', 'say': 'the list of every agent and who owns it'},
                             {'term': 'autopilot', 'say': 'a digital coworker that works on its own'},
                             {'term': 'agentic', 'say': 'able to act on its own'},
                             {'term': 'multi-agent', 'say': 'several agents working together'},
                             {'term': 'tool search', 'say': 'it loads only the tools this question needs'},
                             {'term': 'require_approval', 'say': 'it waits for a person to approve the exact change'},
                             {'term': 'OpenTelemetry', 'say': 'a step-by-step record of what the agent did'},
                             {'term': 'FinOps', 'say': 'managing what AI costs, per team and per outcome'},
                             {'term': 'chargeback', 'say': 'billing each team for what its agents use'},
                             {'term': 'showback', 'say': 'showing each team what its agents cost'},
                             {'term': 'AI gateway', 'say': 'the gate that meters every call'},
                             {'term': 'API Management', 'say': 'the gate that meters every call'},
                             {'term': 'identity passthrough', 'say': "the person's own sign-in travels with every lookup"},
                             {'term': 'indirect prompt injection',
                              'say': 'a hidden instruction that comes back inside a document or a lookup'},
                             {'term': 'task adherence', 'say': 'a check that the agent sticks to its job'},
                             {'term': 'hosted agents', 'say': 'agents running in their own safe space'},
                             {'term': 'Direct Lake', 'say': 'reports read the shared copy directly, with no extra copy'},
                             {'term': 'DirectQuery', 'say': 'the report asks the source live, every time'},
                             {'term': 'import model', 'say': 'a report that keeps its own copy of the data'},
                             {'term': 'Delta table', 'say': 'an open table format every tool can read'},
                             {'term': 'Iceberg', 'say': 'an open table format both platforms can read'},
                             {'term': 'semantic layer', 'say': 'the business definitions your reports already use'},
                             {'term': 'mirrored', 'say': 'kept in sync automatically'}],
                   'platformOncePerScene': ['Microsoft Foundry',
                                            'Foundry Toolbox',
                                            'Agent 365',
                                            'Copilot Studio',
                                            'Microsoft Entra']},
 'acts': [{'n': 1,
           'execCard': 'builders',
           'execMoment': "Two kinds of builders, one governed estate: the builders card, then the agent's own ID.",
           'line2': 'Makers build in Copilot Studio. Pro developers build on Foundry. Two kinds of builders, one governed agent '
                    'estate.',
           'line': 'Every team builds agents its own way. Production needs one trusted runtime.',
           'linePlain': 'Every team builds its own way. Production needs one trusted place to run.'},
          {'n': 2,
           'execCard': 'toolbox',
           'execMoment': 'The ask and the answer as the person, then the Toolbox card: secure access set up once, reused by every '
                         'agent.',
           'line2': 'Set up secure access once. Reuse it everywhere.',
           'line': 'A data agent returns rows. A trusted agent returns a decision.',
           'linePlain': 'A data agent returns rows. A trusted agent returns a decision.'},
          {'n': 3,
           'execCard': '',
           'execMoment': 'The quality bar decision in business terms: the first version failed it, the fix passed, then it '
                         'shipped.',
           'line': 'Same question, different answers. Trust what you measure, against your definition of good.',
           'linePlain': 'No passing quality bar, no release.'},
          {'n': 4,
           'execCard': 'guards',
           'execMoment': 'The near miss: a lookup came back with personal details nobody would have seen, now blocked before the '
                         'agent reads it; then the guards card.',
           'line2': 'The near miss nobody would have noticed.',
           'line': 'A system prompt is a suggestion. A guardrail is enforcement.',
           'linePlain': 'Instructions are a suggestion. A guardrail is enforcement.'},
          {'n': 5,
           'execCard': 'trustprofile',
           'execMoment': 'Same Copilot experience, two designs: the plug-in returns rows; the trusted agent returns a decision with eight '
                         'answers on file.',
           'line2': 'Same Copilot experience. A plug-in answers. A trusted agent decides, inside your boundary.',
           'line': 'A plug-in answers. A trusted agent decides, inside your boundary.',
           'linePlain': 'A plug-in answers. A trusted agent decides, inside your boundary.'},
          {'n': 6,
           'execCard': '',
           'execMoment': 'A release earned on the same bar, with the cost per outcome, and the last version kept ready.',
           'line': "Trust isn't a launch. It's a loop.",
           'linePlain': "Trust isn't a launch. It's a loop."},
          {'n': 7,
           'execCard': 'finance',
           'execMoment': 'One list of every agent and one switch, the insider moment (security sees the agent act and stops one '
                         'action), and every token accounted for.',
           'line2': 'Agents are your newest insiders.',
           'line': 'Agents leave the factory trusted. At run time, protect people and data, whoever built the agent.',
           'linePlain': 'Agents leave the factory trusted. While they work, people and data stay protected, whoever built the '
                        'agent.'}],
 'decision': {'worryAsk': 'Which of these worries you most?',
              'plainLabel': 'In plain words:',
              'steps': [{'act': 1,
                         'plain': 'It starts in its own safe space, with its own ID, acting for the person who asked.',
                         'breaks': 'A shared account nobody can trace.',
                         'short': 'Starts safe, with its own ID'},
                        {'act': 2,
                         'plain': 'It looks across the systems where the data already lives, through the Foundry Toolbox, as '
                                  "that person, using the business's own definitions.",
                         'breaks': 'Copied documents that lost their permissions, and keys hard-coded in a file.',
                         'short': 'Looks across systems, as the person'},
                        {'act': 3,
                         'plain': "Its answer was tested against the team's quality bar before the agent ever shipped.",
                         'breaks': 'A demo nobody can prove.',
                         'short': 'Answer tested before it shipped'},
                        {'act': 4,
                         'plain': 'Every lookup passes the same four guards: personal details are stopped on the way back, and the '
                                  "action waits for a person's approval.",
                         'breaks': 'A hidden instruction or a stray personal detail goes straight through.',
                         'short': 'Four guards on every call'},
                        {'act': 5,
                         'plain': 'It is asked where people already work, and it carries its owner and its evidence.',
                         'breaks': 'A plug-in nobody answers for.',
                         'short': 'Asked where people already work'},
                        {'act': 6,
                         'plain': 'Once it is live, it keeps getting better, and every new version has to earn its place.',
                         'breaks': 'Untested tweaks, and nobody sure which version is running.',
                         'short': 'Gets better, release by release'},
                        {'act': 7,
                         'plain': 'It sits on one list with every other agent, and someone can stop it.',
                         'breaks': 'An agent nobody can see or stop.',
                         'short': 'One list, one off switch'}]},
 'close': {'alignAsk': 'Align in two hours on the one you doubt most. Prove one agent. Then scale.',
           'scorecardLine': "Which of the five could you show today? We'll start with the one you doubt most."},
 'meet': {'heroLabel': 'The number that matters', 'goalLabel': 'Goal'},
 'howItWorks': [{'act': 1,
                 'title': 'One trusted runtime, one ID per agent',
                 'steps': [{'label': 'Build',
                            'text': 'Pro developers write <agent> in the framework they chose; makers build theirs in Copilot '
                                    'Studio.'},
                           {'label': 'Deploy',
                            'text': 'A Dockerfile and azd deploy put it on Foundry hosted agents: a VM-isolated sandbox per '
                                    'session that scales to zero.'},
                           {'label': 'Identity',
                            'text': 'The first deploy gives it a Microsoft Entra Agent ID, and <sponsor> is named as its sponsor.'},
                           {'label': 'Act for <first>',
                            'text': 'It acts on behalf of <first> through the Toolbox, and uses its own managed identity for '
                                    'background work.'},
                           {'label': 'Register',
                            'text': 'Versions, tracing and evaluation are on from day one, and it is registered in Agent 365 with '
                                    'an owner.'}],
                 'note': "Copilot Studio agents run on Copilot Studio's own runtime; they call Foundry agents as connected "
                         'agents.'},
                {'act': 2,
                 'title': 'One governed call path, every source',
                 'steps': [{'label': '<first> asks', 'text': 'In Microsoft 365 Copilot, signed in with Microsoft Entra.'},
                           {'label': 'Two identities',
                            'text': "<agent> opens <toolbox> with its Entra Agent ID; <first>'s identity travels with OAuth "
                                    'identity passthrough.'},
                           {'label': 'Tool search', 'text': 'Only the tools this request needs are loaded from the Toolbox.'},
                           {'label': 'Guard input', 'text': 'Task adherence and personal data checks run before the call leaves.'},
                           {'label': '<source> decides',
                            'text': 'The source enforces its own row and column rules for <first>; nothing is copied.'},
                           {'label': 'Guard output, trace',
                            'text': 'The response is screened before the model reads it, and the call is traced against the '
                                    'Toolbox version.'}],
                 'note': 'A data agent returns rows. The trusted agent adds the business definitions and the policy, and returns a '
                         'decision.'},
                {'act': 3,
                 'title': 'No passing quality bar, no release',
                 'steps': [{'label': 'Golden set', 'text': 'Real questions with answers the experts approved.'},
                           {'label': 'Rubric',
                            'text': "The business's definition of good, scored as an evaluator next to groundedness and tool call "
                                    'accuracy.'},
                           {'label': 'Required check',
                            'text': 'The evaluation runs on every pull request; below the pass mark, the merge is blocked.'},
                           {'label': 'Red team', 'text': 'AI red teaming tries to trick it before release.'},
                           {'label': 'Keep proving',
                            'text': 'Continuous evaluation on live traffic; every failure becomes a new test case.'}],
                 'note': "The same evaluation picks the model: the biggest model isn't always the best value."},
                {'act': 4,
                 'title': 'Four intervention points, one guardrail policy',
                 'steps': [{'label': 'User input',
                            'text': 'Prompt shields catch jailbreaks and instructions hidden in what <first> pastes in.'},
                           {'label': 'Tool call',
                            'text': 'Arguments are checked for personal data and task adherence before the call leaves.'},
                           {'label': 'Tool response',
                            'text': 'The payload from <source> is screened before the model reads it: the near miss stops here.'},
                           {'label': 'Approve',
                            'text': 'The write is marked require_approval; the runtime shows <sponsor> the exact call and runs it '
                                    'once.'},
                           {'label': 'Output',
                            'text': 'The answer is checked before <first> sees it, and the blocked run is in the trace.'}],
                 'note': 'Set once on the Toolbox and inherited by every agent. Regulated teams add private networking, their own '
                         'region and their own keys.'},
                {'act': 5,
                 'title': 'Published once, trust profile on file',
                 'steps': [{'label': 'Publish',
                            'text': '<agent> is published from Foundry to Microsoft 365 Copilot and Teams in one step.'},
                           {'label': 'Same Copilot experience', 'text': 'The person asks in the same place a plug-in would answer.'},
                           {'label': 'Carried with it',
                            'text': 'Its Entra Agent ID, on-behalf-of access, the Toolbox, guardrails at four points and '
                                    'versions.'},
                           {'label': 'Registered', 'text': 'Agent 365 records its owner and sponsor next to every other agent.'},
                           {'label': 'Eight answers',
                            'text': 'Each trust answer was built in an earlier act and is enforced where it lives.'}],
                 'note': 'Inside your boundary: private network, your region and your keys where policy requires them.'},
                {'act': 6,
                 'title': 'Every release earned',
                 'steps': [{'label': 'Traces',
                            'text': 'Live traffic shows what people ask, where it hesitates and what each answer costs.'},
                           {'label': 'Optimizer', 'text': 'Proposes candidates across models, instructions and tools.'},
                           {'label': 'Same bar', 'text': 'Each candidate is scored on the same rubric, plus cost per outcome.'},
                           {'label': 'Promote', 'text': 'A person promotes the winner as a new immutable version.'},
                           {'label': 'Way back', 'text': 'The previous version stays pinned, so rollback is one step.'}],
                 'note': "The goal isn't cheaper AI usage; it's a better cost per outcome at the same or higher quality."},
                {'act': 7,
                 'title': 'Run-time governance for every agent',
                 'steps': [{'label': 'Know',
                            'text': 'Agent 365 lists every agent, whoever built it, with an owner, a sponsor and an end date.'},
                           {'label': 'Sign-in',
                            'text': 'Microsoft Entra applies Conditional Access to agents, as it does to people.'},
                           {'label': 'Data', 'text': 'Purview labels, data loss rules and audit follow what the agent touches.'},
                           {'label': 'Threats', 'text': 'Defender detects and blocks agent threats at run time.'},
                           {'label': 'Stop',
                            'text': 'One switch stops the agent on every channel, and security can stop a single action.'},
                           {'label': 'Cost',
                            'text': 'Every call is metered per team and app, and shown as cost per outcome on one ledger.'}],
                 'note': 'Foundry makes agents trustworthy. Agent 365 keeps every agent accountable, at run time.'}],
 'followability': {'test': 'Could the executive retell it in 20 seconds, and would a person doing that job recognize their own '
                           'day?',
                   'gate': 'Pick a candidate only when it scores at least 9 of 12, with no zero on the number, the approval or the '
                           'plain question.',
                   'pass': 9,
                   'mustNotBeZero': ['kpi', 'approval', 'plainRequest'],
                   'criteria': [{'key': 'kpi',
                                 'label': 'A number they already track',
                                 'question': 'Does it move a number the executive already tracks?',
                                 's2': 'A named number on their own scorecard (members kept, days to decision, orders shipped on '
                                       'time)',
                                 's1': "A number they would recognize, but don't report",
                                 's0': 'No business number'},
                                {'key': 'owner',
                                 'label': 'An owner who would sponsor it',
                                 'question': 'Does one role own the decision and the number, and would they sponsor an agent?',
                                 's2': 'A named role owns both, and would sponsor',
                                 's1': 'The owner is plausible but not confirmed',
                                 's0': 'Nobody owns it'},
                                {'key': 'sensitive',
                                 'label': 'Sensitive data in the path',
                                 'question': 'Does the lookup touch data the room worries about?',
                                 's2': 'Personal or regulated data in the path',
                                 's1': 'Business-confidential data only',
                                 's0': 'Nothing sensitive'},
                                {'key': 'approval',
                                 'label': 'An action a person approves',
                                 'question': 'Does it end in an action a named person must approve?',
                                 's2': 'A write that changes a record',
                                 's1': 'A send, publish or route step',
                                 's0': 'An answer only'},
                                {'key': 'plainRequest',
                                 'label': 'One plain question',
                                 'question': 'Does the request fit one plain question of at most 28 words?',
                                 's2': 'One question, no acronym',
                                 's1': 'One question that needs an "In plain words" line',
                                 's0': 'Two questions, or insider jargon throughout'},
                                {'key': 'cast',
                                 'label': 'Three named people are enough',
                                 'question': 'Can the story be told with the person, a second person and a sponsor?',
                                 's2': 'Yes: everyone else is a team or a role',
                                 's1': 'One more role is needed, named by team',
                                 's0': 'It needs many named people'}]},
 'dataPath': {'steps': [{'key': 'models',
                         'label': 'Use the business meaning you already have',
                         'plain': 'Agents answer from the same definitions your reports already use, so a number means the same '
                                  'thing everywhere.',
                         'tech': 'Power BI semantic models (measures, relationships, row-level security) become agent context '
                                 'through Fabric data agents and Fabric IQ; the agent asks the model, not raw tables.'},
                        {'key': 'onelake',
                         'label': 'Bring the data into one place, without moving it',
                         'plain': 'Link the data where it already lives, or keep a copy in sync automatically, so every team '
                                  'starts from the same place.',
                         'tech': 'OneLake shortcuts (ADLS, S3, Azure Databricks Unity Catalog mirroring, Iceberg), mirroring '
                                 '(Snowflake, Azure SQL, Cosmos DB, Oracle and other operational databases), semantic model '
                                 'OneLake integration for import models.'},
                        {'key': 'onecopy',
                         'label': 'One copy for reports and agents',
                         'plain': 'Reports and agents read the same governed copy, with access rules set once, so there are no '
                                  'extra copies to reconcile.',
                         'tech': 'Direct Lake semantic models on Delta in OneLake, OneLake security defined once, Fabric data '
                                 'agents and Foundry agents read the same governed copy; no import copies to reconcile.'}],
              'joins': [{'key': 'shortcut',
                         'plain': 'linked where it lives, nothing copied',
                         'tech': 'A OneLake shortcut (ADLS Gen2, Blob, S3 and S3-compatible, Google Cloud Storage, Dataverse, '
                                 'Iceberg, OneDrive and SharePoint) or a mirrored Azure Databricks catalog (metadata only)'},
                        {'key': 'mirror',
                         'plain': 'a copy kept in sync automatically',
                         'tech': 'Fabric mirroring: near real-time replication into Delta tables in OneLake, with a read-only SQL '
                                 'analytics endpoint'},
                        {'key': 'Direct Lake',
                         'plain': 'reports read the shared copy directly, with no extra copy',
                         'tech': 'A Direct Lake semantic model on Delta tables in OneLake (Direct Lake on OneLake keeps the '
                                 "person's own access)"},
                        {'key': 'stays put',
                         'plain': 'stays where it is; agents ask it under its own rules',
                         'tech': "No movement: reached through its platform's agent or API as a governed tool in the Toolbox"},
                        {'key': 'semantic model',
                         'plain': 'the business definitions your reports already use',
                         'tech': "A Power BI semantic model; OneLake integration writes an import model's tables to OneLake as "
                                 'Delta'},
                        {'key': 'live API',
                         'plain': 'checked live before any decision',
                         'tech': "The system of record's API or MCP server as a governed tool; any write waits for a person's "
                                 'approval'}]},
 'runStates': {'order': ['starting', 'running', 'waiting', 'completed', 'blocked', 'failed'],
               'starting': {'plain': 'Starting', 'tech': 'queued'},
               'running': {'plain': 'Working through the Foundry Toolbox', 'tech': 'in_progress'},
               'waiting': {'plain': 'Waiting for <first>', 'tech': 'requires_action'},
               'completed': {'plain': 'Done in <secs> seconds', 'tech': 'completed'},
               'blocked': {'plain': 'Stopped by a guard', 'tech': 'failed', 'techNote': 'stopped by a guardrail'},
               'failed': {'plain': "Couldn't finish: handed to a person", 'tech': 'failed'},
               'execLine': 'Done in <secs> seconds · <calls> checks through the Foundry Toolbox · as <first>',
               'techFields': ['run id', 'calls', 'tokens', 'cost', 'trace id']}}

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET_DIRS = [os.environ.get("TACW_ASSETS", ""), os.path.join(HERE, "..", "assets"), os.path.join(HERE, "assets")]


def find_asset(name):
    for d in ASSET_DIRS:
        if d and os.path.isfile(os.path.join(d, name)):
            return os.path.normpath(os.path.join(d, name))
    return None


# Lists merged item by item (kit.json fields win, inline fields fill the gaps); every other list in kit.json replaces ours.
ITEM_MERGED = {"acts": ("n", "act"), "trustProfile": ("key",), "fiveQuestions": ("n",)}


def _item_id(x, ids):
    for f in ids:
        if isinstance(x, dict) and x.get(f) not in (None, ""):
            return str(x[f])
    return None


def merge_kit(base, data, key=None):
    """kit.json over the inline kit: dicts merge key by key, the v3 act, trust-profile and question lists merge item by item."""
    if isinstance(base, dict) and isinstance(data, dict):
        out = dict(base)
        for k, v in data.items():
            out[k] = merge_kit(base[k], v, k) if k in base else v
        return out
    if key in ITEM_MERGED and isinstance(base, list) and isinstance(data, list) and all(isinstance(x, dict) for x in data):
        ids = ITEM_MERGED[key]
        by_id = {_item_id(x, ids): x for x in base if _item_id(x, ids)}
        out = []
        for x in data:
            b = by_id.get(_item_id(x, ids))
            out.append(dict(b, **x) if b else x)
        return out
    return data


KIT_INLINE = merge_kit(KIT_INLINE, KIT_V4)


# ---- the act order: Enforced controls (Act 3) comes right after the data, then Proven quality (Act 4), the same order as the
# story deck. The inline kit was written in the earlier order, so it is swapped here; assets/kit.json is already in this order.
ACT_ORDER = "quality-first"
def _ob(x):
    return x if isinstance(x, dict) else {}


def _ar(x):
    return x if isinstance(x, list) else []


def _ai(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


_S34 = {3: 4, 4: 3}
_ACT_TEXT = re.compile(r"\b(Acts?)\s+([0-9](?:(?:,\s*|\s+and\s+|\s+to\s+)[0-9])*)\b")


def _s34(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return _S34.get(v, v)
    if isinstance(v, str) and v in ("3", "4"):
        return "4" if v == "3" else "3"
    return v


def _s34_text(t):
    def rep(m):
        if " to " in m.group(2):  # a range ("Acts 1 to 4") keeps its numbers
            return m.group(0)
        nums = re.sub(r"\b[34]\b", lambda x: "4" if x.group(0) == "3" else "3", m.group(2))
        if " to " not in nums:
            parts = re.split(r"(,\s*|\s+and\s+)", nums)
            vals = parts[::2]
            if len(vals) > 1 and all(v.strip().isdigit() for v in vals):
                parts[::2] = sorted(vals, key=int)
                nums = "".join(parts)
        return m.group(1) + " " + nums
    return _ACT_TEXT.sub(rep, t)


def _s34_walk(o, act_list=False):
    """Swap act numbers 3 and 4 in place: 'act' and 'filledIn' values, 'acts' lists of numbers, and 'Act 3' or 'Act 4' in text."""
    if isinstance(o, dict):
        for k in list(o.keys()):
            v = o[k]
            if k in ("act", "filledIn") and isinstance(v, (int, str)) and not isinstance(v, bool):
                o[k] = _s34(v)
            elif k == "acts" and isinstance(v, list) and v and all(isinstance(x, int) and not isinstance(x, bool) for x in v):
                o[k] = sorted(_s34(x) for x in v)
            elif k == "n" and act_list and isinstance(v, int):
                o[k] = _s34(v)
            elif isinstance(v, str):
                o[k] = _s34_text(v)
            else:
                _s34_walk(v, k == "acts" and isinstance(v, list))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str):
                o[i] = _s34_text(v)
            else:
                _s34_walk(v, act_list)
    return o


def _sorted_by(lst, key):
    vals = [_ai(_ob(x).get(key), -1) for x in lst] if isinstance(lst, list) else []
    return bool(vals) and all(isinstance(x, dict) for x in lst) and vals == sorted(vals)


def _swap_kit_acts(k):
    k = copy.deepcopy(k)
    lists = [("acts",), ("week", "acts"), ("decision", "steps"), ("positioning", "acts"), ("discovery", "acts"), ("howItWorks",), ("highlights",)]
    def at(path):
        o = k
        for p in path:
            o = _ob(o).get(p)
        return o
    was = {p: _sorted_by(at(p), "n" if p[-1] == "acts" and p[0] in ("acts", "week") else "act") for p in lists}
    _s34_walk(k)
    for p in lists:
        lst = at(p)
        key = "n" if p[-1] == "acts" and p[0] in ("acts", "week") else "act"
        if was[p] and isinstance(lst, list):
            lst.sort(key=lambda x: _ai(_ob(x).get(key), 99))
    for a in _ar(k.get("acts")):
        if isinstance(a, dict) and _ai(a.get("n")) in (3, 4, 5):
            a["group"] = "GOVERN"
    wa = {_ai(_ob(a).get("n")): a for a in _ar(_ob(k.get("week")).get("acts")) if isinstance(a, dict)}
    if 3 in wa and 4 in wa and "when" in wa[3] and "when" in wa[4]:
        wa[3]["when"], wa[4]["when"] = wa[4]["when"], wa[3]["when"]
    L = k.get("lines")
    if isinstance(L, dict) and "act3" in L and "act4" in L:
        L["act3"], L["act4"] = L["act4"], L["act3"]
    tp = k.get("trustProfile")
    if isinstance(tp, list):
        order = ["identity", "access", "context", "tools", "guardrails", "proof", "lifecycle", "oversight"]
        tp.sort(key=lambda t: order.index(_ob(t).get("key")) if _ob(t).get("key") in order else 99)
    return k


def drop_version_keys(kit):
    """Written files never name a build version: a kitVersion (any top-level *Version key) never reaches them."""
    for k in [k for k in kit if re.search(r"version$", str(k), re.I)]:
        kit.pop(k, None)
    return kit


def load_kit(path=None):
    """assets/kit.json when it exists (it owns the content), merged over the inline kit so no key the templates need is missing."""
    p = path or os.environ.get("TACW_KIT") or find_asset("kit.json")
    kit = copy.deepcopy(KIT_INLINE)
    if p and os.path.isfile(p):
        try:
            data = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"warning: could not read {p} ({e}); using the inline kit", file=sys.stderr)
            return drop_version_keys(kit), "inline"
        if isinstance(data, dict):
            return drop_version_keys(merge_kit(kit, data)), p
    return drop_version_keys(kit), "inline"


KIT, KIT_SOURCE = load_kit()

# The only kit content embedded in the presenter guide, so the only kit content Export for customer can carry (customer-safe:
# no status, levers, motion, IP, guardrails or links).
# v3: the seven acts, the trust profile, the signature lines, meet, decision, horizon, starting paths and close join;
# the retired v2 layer vocabulary (layers) no longer reaches the demo files.
KIT_PUBLIC_KEYS = ["thesis", "position", "positionShort", "closeLine", "coexist", "fiveQuestions", "trustGap",
                   "trustGapSources", "trustContract", "highlights", "trustLoop", "journey", "customerMotion",
                   "acts", "trustProfile", "lines", "meet", "decision", "horizon", "startingPaths", "close",
                   # v4: the landscape, the trust loop order, the scorecard, the Toolbox and its guards, builders, FinOps, Show me how
                   "landscape", "trustLoopOrder", "scorecard", "toolbox", "builders", "finops", "howItWorks",
                   # section 15: the run states (plain and technical labels) for the run panel
                   "runStates",
                   # the views and the scene selector's presets; the added story scenes (lifecycle, build, knowledge and meaning, quality)
                   "presets", "iq", "quality", "build3d", "lifecycle", "concepts"]
KIT_DROP_FIELDS = {"url", "link", "status", "statusAsOf", "asOf", "source_url", "levers", "mcem", "owners", "program",
                   "proofPrompt", "compete", "internal", "coach", "discovery", "objections", "positioning"}

# ---------------------------------------------------------------------------
# Vocabulary of the contract
# ---------------------------------------------------------------------------
MODES = ["copilot-chat", "workflow"]
SURFACES = ["copilot", "workbench", "teams", "outlook", "github", "admin", "device", "behind"]
PANE_KEYS = ["main", "alt1", "alt2"]
PANE_PERSONAS = ["user", "second", "builder", "admin", "sponsor", "agent", "security"]
CAST_KINDS = ["user", "second", "builder", "admin", "sponsor", "security"]
CAST_REQUIRED = ["user", "second", "builder", "admin", "sponsor"]
WHO = ["user", "agent", "event", "system"]
TOOL_STATUS = ["ok", "screened", "blocked"]
# section 15: a call goes through the Toolbox or direct; where a guard stopped or screened it; the run state of an agent turn
TOOL_VIA = ["toolbox", "direct"]
TOOL_GATES = ["authorize", "guardInput", "guardOutput"]
RUN_STATES = ["running", "waiting", "completed", "blocked", "failed"]
CARD_TYPES = ["table", "approval", "draft", "notice", "blocked", "record", "registry", "check", "metrics", "trustprofile",
              "toolbox", "guards", "builders", "finance", "iq", "rubric"]
STORY_CARDS = ["toolbox", "guards", "builders", "finance", "iq", "rubric"]  # v4: cards whose content comes from story (and demo in Technical)
GUARD_KEYS = ["authorize", "call", "response", "approve"]
GUARD_STATUS = ["passed", "blocked", "masked", "approved", "waiting"]
EXEC_CARDS = ["toolbox", "guards", "builders", "trustprofile", "finance", "none"]
GATE_KEYS = ["authorize", "guardInput", "call", "guardOutput", "trace"]
RUN_KEYS = ["exec", "biz", "tech"]
# section 14: the data path and the landscape read
DATAPATH_KEYS = ["models", "onelake", "onecopy"]
DATAPATH_STATES = ["done", "now", "next", "later"]
DATAPATH_JOINS = ["shortcut", "mirror", "Direct Lake", "stays put", "semantic model", "live API"]
PLATFORM_KINDS = ["microsoft", "data-platform", "app-platform", "cloud", "custom"]
LS_CONFIDENCE = ["confirmed", "likely", "unknown"]
LS_ROLES = ["lakehouse", "warehouse", "bi", "system-of-record", "app", "ml"]
LS_PRESENT = ["confirmed", "likely", "unknown", "no"]
TRUST_KEYS = ["identity", "access", "context", "tools", "guardrails", "proof", "lifecycle", "oversight"]
TRUST_ACT = {"identity": 1, "access": 2, "context": 2, "tools": 2, "guardrails": 3, "proof": 4, "lifecycle": 6, "oversight": 7}
TONES = ["good", "warn", "bad"]
RUN_STATUS = ["queued", "running", "waiting for approval", "done", "blocked"]
TIMELINE_KEYS = ["before", "act1", "act2", "act3", "act4", "act5", "act6", "act7", "after"]
PLANE_KEYS = ["trust", "run", "service", "platform", "data"]
TOPIC_KEYS = ["architecture", "identities", "permissions", "data-platform", "context-knowledge", "network",
              "runtime-protection", "control-plane", "threat-model", "integration",
              "toolbox-control-point", "governed-call-path", "financial-trust"]  # v4: the kit's three new topics
CHAPTERS = ["opening", "before", "week", "after", "behind", "close", "backup", "horizon"]
AREAS = ["open", "data", "ctx", "agents", "gov", "work", "close"]
PRESETS = ["meet", "decision", "horizon", "profile", "opening", "before-today", "before-pilot", "act", "after", "journey-glance",
           "journey", "deepdive", "tech", "case2", "close", "landscape", "act-exec", "toolbox", "finops", "datapath",
           # the story scenes the renderer adds when a spec leaves them out (kit.storyScenes): the lifecycle in 3D, how an agent
           # is built in 3D (Act 1), knowledge and meaning (Act 2: Foundry IQ and Fabric IQ), and how good is proven (Act 3)
           "lifecycle", "build3d", "iq", "quality",
           # the animated concept scenes: the business brain and agentic retrieval (Act 2), the optimizer (Act 6), run time and the
           # platform in layers (Act 7)
           "brain", "retrieval", "optimizer", "runtime", "platform"]

STATIC_BUILDS = {
    "meet": ["Where the data lives", "What's holding them back: six blockers", "The goal, and the week ahead"],
    "decision": ["Take the trusted platform away: every step breaks", "Which of these worries you most? Each card jumps to its act"],
    "landscape": ["Where do you draw your trust boundary?", "Zoom into one agent: the trust loop, eight turns",
                  "The five questions as a scorecard"],
    "toolbox": ["Five gates on every call, with this story's call", "Versions: promote or roll back without redeploying agents"],
    "finops": ["Plan, manage and optimize, with this story's numbers"],
    "datapath": ["The recommended next step, and the line"],
    "horizon": ["Govern them like people: an identity, an owner, a boundary and an end date"],
    "profile": [],
    "opening": ["The trust gap", "The cast", "The week"],
    "before-today": ["The KPIs and what it costs"],
    "after": ["The trust profile, complete: eight answers"],
    "journey-glance": [],
    "tech": [],
    "case2": ["Approve the alternative: routed to a person"],
    "close": ["How we start: align on the one you doubt most, prove one agent, then scale", "Agent number one's charter"],
}
# Deep-dive tabs keep their v2 meaning; ACT and TRUST say where each one sits in the v3 story.
DEEPDIVE = {
    1: ("identityScene", "Same question, three views", ["The second person: totals only", "Shadow access, and the fix"]),
    2: ("toolbox", "One approved set of tools", ["The tools that wait for a person"]),
    3: ("anatomy", "Inside the agent", ["Where it runs, and the business context"]),
    4: ("rubric", "The quality gate", ["Before the fix: below the bar, the release is blocked", "After the fix: it passes and ships"]),
    5: ("nearMiss", "The near miss", ["Stopped on the way back, and the four checkpoints"]),
    6: ("registry", "Governed like an employee", ["Block the agent: every channel stops", "Unblock the agent"]),
    7: ("optimize", "The optimize loop", ["What the tuning can change, and what it never can"]),
}
DEEPDIVE_ACT = {1: 2, 2: 2, 3: 2, 4: 4, 5: 3, 6: 7, 7: 6}
SCENE_PUBLIC_KEYS = ["id", "preset", "act", "tab", "topic", "chapter", "title", "area", "secs", "caption", "builds"]

# ---------------------------------------------------------------------------
# Wording checks
# ---------------------------------------------------------------------------
# Release-status wording: never in either demo file (status lives in the prep guide only).
STATUS_PATTERNS = [(r"\bGA\b", 0), (r"\bga\b", 0), (r"\bpreviews?\b", re.I), (r"public preview", re.I), (r"generally available", re.I),
                   (r"\bbeta\b", re.I), (r"coming soon", re.I), (r"\bannounced\b", re.I)]
# v4: an announced capability that lives in the prep guide only, never in either demo file
GUIDE_ONLY = [(r"\bPerception\b", 0)]
# Old presenter role labels: never in the demo files, the walkthrough or the coaching. The two roles are Business and Technical.
# ("Specialist" is matched capitalized, as a label; a clinical "specialist" in a sentence is fine.)
ROLE_PATTERNS = [(r"\bAEs?\b", 0), (r"\bSEs?\b", 0), (r"\bSpecialists?\b", 0), (r"\bSPECIALISTS?\b", 0), (r"Solution Engineer", re.I),
                 (r"Account Executive", re.I)]
# Private material: never anywhere (spec and every output). Written so the patterns never contain the strings they look for.
PRIVATE_PATTERNS = [(r"aka\.ms/trusted[a]gents", re.I), (r"joh[a]sand", re.I), (r"sharepoint\.com/personal", re.I), (r"-my\.sharepoint\.com", re.I),
                    (r"\bField\s+Decks?\b", re.I), (r"Master\s+Viewer", re.I), (r"\bPrim[e]r\b", re.I), (r"Executive\s+deck", re.I)]
COMMERCIAL = [r"\bECIF\b", r"\bEmpGuide\b", r"\bCACO\b", r"Deal Desk", r"\bGo Big\b", r"\bPTU\b", r"\bMACC\b", r"\bPAYGO\b",
              r"Pre-Purchase", r"\b(?:Agent|Copilot|Microsoft)\s+P3\b", r"\bEDE\b", r"\bVBD\b", r"Frontier Accelerate", r"\bTrifecta\b",
              r"\bpropensity\b", r"\bwin-back\b", r"Azure consumed revenue",
              r"\$\s?[\d.,]+\s?[KMB]?\s+(?:of\s+)?ACR\b", r"\bACR\s+(?:growth|run[- ]rate|trend|per month)\b", r"\bconsumption commitment\b",
              r"\bprice list\b"]
ARCHETYPES = [r"\barchetypes?\b", r"Databricks-led", r"Fabric-led", r"Snowflake-led", r"Models-first", r"Databricks-anchored", r"Fabric-anchored",
              r"Dual data platforms", r"Databricks customer", r"Fabric customer", r"Snowflake customer", r"Already building on Foundry",
              r"Early in the agent journey"]
COMPETITORS = [r"\bBedrock\b", r"\bAgentCore\b", r"Vertex AI", r"\bAgentspace\b", r"Gemini Enterprise", r"Google Agent Builder", r"\bAgentforce\b",
               r"Einstein Copilot", r"Now Assist", r"\bwatsonx\b", r"\bZenity\b", r"\bGlean\b", r"Amazon Q\b", r"ChatGPT Enterprise",
               r"\bMoveworks\b", r"\bAisera\b", r"Kore\.ai", r"Palantir AIP"]
# Words that are fine when they describe the customer's own business, never as a comparison or a Microsoft commercial term: a warning.
CUSTOMER_WARN = [r"\bACR\b", r"\bdiscounts?\b", r"\bpricing\b", r"\bquota\b", r"\bincentives?\b", r"\bcredits\b", r"\bcompete\b",
                 r"\bcompetitors?\b", r"\bsellers?\b", r"\bP3\b"]
# Internal markings: right on the presenter guide's label, never in customer-facing text.
INTERNAL_MARKS = [r"Microsoft Confidential", r"\binternal only\b", r"\bfor internal use\b"]
DEMO_BANNED = COMMERCIAL + INTERNAL_MARKS + ARCHETYPES + COMPETITORS
EXTERNAL_PATTERNS = [r"<script[^>]+src\s*=", r"<link[^>]+href\s*=\s*[\"']?(?:https?:)?//", r"@import\s+(?:url\()?\s*[\"']?(?:https?:)?//",
                     r"\bfetch\s*\(", r"XMLHttpRequest", r"<img[^>]+src\s*=\s*[\"']?(?:https?:)?//", r"<iframe[^>]+src\s*=\s*[\"']?(?:https?:)?//",
                     r"new\s+WebSocket", r"navigator\.sendBeacon", r"url\(\s*[\"']?(?:https?:)?//"]


def walk_replace(obj, mapping):
    if isinstance(obj, dict):
        return {k: walk_replace(v, mapping) for k, v in obj.items()}
    if isinstance(obj, list):
        return [walk_replace(v, mapping) for v in obj]
    if isinstance(obj, str):
        for k, v in mapping.items():
            obj = obj.replace(k, v)
        return obj
    return obj


def walk_strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)
    elif isinstance(obj, str):
        yield obj


def text_of(obj):
    return "\n".join(walk_strings(obj))


def find_all(patterns, text, label, limit=6):
    hits = []
    for p in patterns:
        pat, fl = (p if isinstance(p, tuple) else (p, re.I))
        for m in re.finditer(pat, text, flags=fl):
            s = max(0, m.start() - 40)
            hits.append(f"{label}: '{m.group(0)}' in \u2026{text[s:m.end() + 40].replace(chr(10), ' ')}\u2026")
            if len(hits) >= limit:
                return hits
    return hits


def as_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def obj(x):
    return x if isinstance(x, dict) else {}


def arr(x):
    return x if isinstance(x, list) else []


# ---------------------------------------------------------------------------
# Normalize
# ---------------------------------------------------------------------------
RENAMES = {"plank": "layer", "planks": "layers", "plankEmphasis": "layerEmphasis", "plankHints": "layerHints"}
DEFAULT_SIMULATION = "Simulation. Fictional people and sample data. No live systems are connected."


def renamed(o):
    if isinstance(o, dict):
        return {RENAMES.get(k, k): renamed(v) for k, v in o.items()}
    if isinstance(o, list):
        return [renamed(v) for v in o]
    return o


def normalize(spec):
    """Older vocabulary to v2 ('plank' to 'layer'), aliases the templates rely on, and the defaults the contract names."""
    spec = renamed(spec)
    meta = spec.setdefault("meta", {})
    agent = obj(meta.get("agent"))
    if agent:
        meta.setdefault("agentName", agent.get("name", ""))
        meta.setdefault("agentShort", agent.get("short", agent.get("name", "")))
    if not meta.get("simulationNote"):
        meta["simulationNote"] = DEFAULT_SIMULATION
    if isinstance(meta.get("brand"), dict):
        meta["brand"].setdefault("themeMode", "light")
    exp = spec.get("experience")
    if isinstance(exp, dict):
        mode = exp.get("mode")
        if not exp.get("appName"):
            exp["appName"] = "Microsoft 365 Copilot" if mode == "copilot-chat" else (meta.get("appTitle") or "")
        for pk in obj(exp.get("acts")).values():
            for p in arr(obj(pk).get("panes")):
                if isinstance(p, dict) and not p.get("surface"):
                    p["surface"] = "copilot" if mode == "copilot-chat" else "workbench"
                if isinstance(p, dict):
                    p.setdefault("persona", "user")
    story = spec.get("story")
    if isinstance(story, dict) and isinstance(story.get("acts"), list):
        story["acts"] = sorted([a for a in story["acts"] if isinstance(a, dict)], key=lambda a: as_int(a.get("n"), 99))
        for a in story["acts"]:
            # v3 renames the act's v2 'layer' to 'act'; a spec that still says 'layer' keeps working
            if a.get("act") in (None, "") and a.get("layer") not in (None, ""):
                a["act"] = a["layer"]
            a.pop("layer", None)
    jy = spec.get("journey")
    if isinstance(jy, dict):
        jy.setdefault("persona", "user")
    for sc in arr(obj(spec.get("walkthrough")).get("scenes")):
        if isinstance(sc, dict) and sc.get("preset") == "act" and sc.get("act") in (None, "") and sc.get("actNo"):
            sc["act"] = sc["actNo"]
    return spec


# ---------------------------------------------------------------------------
# Scene builds
# ---------------------------------------------------------------------------
def story_act(spec, n):
    for a in arr(obj(spec.get("story")).get("acts")):
        if as_int(a.get("n")) == n:
            return a
    return {}


def act_panes(spec, n):
    return [p for p in arr(obj(obj(obj(spec.get("experience")).get("acts")).get(str(n))).get("panes")) if isinstance(p, dict)]


def act_beats(spec, n):
    """{beat: [(pane, turn), ...]} across every pane of act n."""
    beats = {}
    for p in act_panes(spec, n):
        for t in arr(p.get("turns")):
            if isinstance(t, dict) and as_int(t.get("beat")) >= 1:
                beats.setdefault(as_int(t["beat"]), []).append((p, t))
    return beats


def clip(t, n=72):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + "\u2026"


def beat_label(spec, n, k, items):
    if not items:
        return f"Beat {k}"
    pane, first = items[0]
    first_beat = min((as_int(t.get("beat")) for t in arr(pane.get("turns")) if as_int(t.get("beat")) >= 1), default=k)
    if pane.get("key") != "main" and first_beat == k and pane.get("label"):
        return clip(pane["label"], 80)
    user = next((t for p, t in items if t.get("who") == "user" and t.get("text")), None)
    if user:
        return "\u201c" + clip(user["text"], 70) + "\u201d"
    ev = next((t for p, t in items if t.get("who") == "event" and t.get("text")), None)
    if ev:
        return "Event: " + clip(ev["text"], 66)
    t = next((t for p, t in items if t.get("text")), None)
    if t and any(obj(x.get("card")).get("type") == "approval" for p, x in items):
        return "Approval: " + clip(obj(next(x.get("card") for p, x in items if obj(x.get("card")).get("type") == "approval")).get("title") or t["text"], 64)
    return clip(t["text"], 72) if t else f"Beat {k}"


def act_builds(spec, n):
    """Build 1 is the Before card, then one build per beat (B = the highest beat), then What made it trustworthy."""
    a = story_act(spec, n)
    beats = act_beats(spec, n)
    top = max(beats) if beats else 0
    out = [{"label": "Before: " + clip(obj(a.get("before")).get("title") or "how it breaks today", 70), "kind": "before"}]
    for k in range(1, top + 1):
        out.append({"label": beat_label(spec, n, k, beats.get(k, [])), "kind": "beat", "beat": k})
    keys = [obj(t).get("key") for t in arr(a.get("trust")) if obj(t).get("key")]
    names = ", ".join(str(trust_label(k)).lower() for k in keys)
    tail = (": " + names) if names else (": the trust profile, assembled" if n == 5 else "")
    out.append({"label": "What made it trustworthy" + tail, "kind": "trust"})
    return out


def exec_moment(spec, n):
    """(pane, beats) of act n's Executive cut moment: exec.moment.pane (default main) and its beats (default: the first two
    beats that pane plays). pane is None when the key is unknown."""
    ex = obj(story_act(spec, n).get("exec"))
    mo = obj(ex.get("moment"))
    key = mo.get("pane") or "main"
    pane = next((p for p in act_panes(spec, n) if p.get("key") == key), None)
    if pane is None:
        return None, []
    have = sorted({as_int(t.get("beat")) for t in arr(pane.get("turns")) if isinstance(t, dict) and as_int(t.get("beat")) >= 1})
    beats = [as_int(b) for b in arr(mo.get("beats")) if as_int(b) >= 1] or have[:2]
    return pane, beats


def exec_builds(spec, n):
    """The Executive cut of act n: 1 the Before line, 2 the moment, 3 the proof (with the side card)."""
    ex = obj(story_act(spec, n).get("exec"))
    pane, beats = exec_moment(spec, n)
    items = [(pane, t) for t in arr(obj(pane).get("turns")) if isinstance(t, dict) and as_int(t.get("beat")) in beats] if pane else []
    card = next((obj(t.get("card")).get("type") for p, t in items if obj(t.get("card")).get("type") in STORY_CARDS), None)
    if card:
        mlab = "The " + card + " card"
    else:
        user = next((t for p, t in items if t.get("who") == "user" and t.get("text")), None)
        first = next((t for p, t in items if t.get("textExec") or t.get("text")), None)
        mlab = ("\u201c" + clip(user["text"], 64) + "\u201d") if user else clip((first or {}).get("textExec") or (first or {}).get("text") or "", 70)
    pf = obj(ex.get("proof"))
    side = ex.get("card") if ex.get("card") and ex.get("card") != "none" else ""
    return [{"label": "Before: " + clip(ex.get("before") or "how it breaks today", 70), "kind": "before"},
            {"label": "The moment: " + (mlab or "the agent at work"), "kind": "moment", "beats": beats},
            {"label": "The proof: " + clip(" \u00b7 ".join(x for x in (str(pf.get("value") or ""), str(pf.get("label") or "")) if x), 64) +
                      (f" (and the {side} card)" if side else ""), "kind": "proof"}]


def trust_label(key):
    for t in arr(KIT.get("trustProfile")):
        if obj(t).get("key") == key:
            return t.get("label") or key
    return key


def incident_groups(n):
    if n <= 0:
        return []
    if n <= 3:
        return [[i] for i in range(n)]
    base, rem = divmod(n, 3)
    sizes = [base, base, base]
    for i in range(rem):
        sizes[2 - i] += 1
    out, at = [], 0
    for s in sizes:
        out.append(list(range(at, at + s)))
        at += s
    return out


def pilot_builds(spec):
    inc = arr(obj(obj(spec.get("story")).get("frozenPilot")).get("incidents"))
    out = []
    for g in incident_groups(len(inc)):
        dates = [str(obj(inc[i]).get("date") or "") for i in g]
        lab = dates[0] if len(dates) == 1 else (" and ".join(dates) if len(dates) == 2 else dates[0] + " to " + dates[-1])
        out.append({"label": "Incidents: " + lab, "kind": "incidents", "items": g})
    out.append({"label": "The freeze, and seven gaps", "kind": "freeze"})
    return out


def journey_builds():
    groups = arr(obj(KIT.get("journey")).get("groups")) or [{"label": "Arrive", "steps": [1, 2, 3]}, {"label": "Prepare", "steps": [4, 5, 6]},
                                                           {"label": "Reason", "steps": [7, 8, 9]}, {"label": "Act and learn", "steps": [10, 11, 12]}]
    out = []
    for g in groups[:4]:
        st = [as_int(x) for x in arr(g.get("steps"))]
        out.append({"label": f"{g.get('label', '')}: steps {st[0]} to {st[-1]}" if st else str(g.get("label", "")), "kind": "group", "steps": st})
    return out


def scene_builds(sc, spec):
    pre = sc.get("preset")
    if pre == "act":
        return act_builds(spec, as_int(sc.get("act")))
    if pre == "act-exec":
        return exec_builds(spec, as_int(sc.get("act")))
    if pre == "before-pilot":
        return pilot_builds(spec)
    if pre == "journey":
        return journey_builds()
    if pre == "deepdive":
        d = DEEPDIVE.get(as_int(sc.get("tab")))
        return [{"label": x} for x in (d[2] if d else [])]
    if pre in ("lifecycle", "build3d", "iq", "quality") + KEEP_LEAD:
        t = obj(obj(KIT.get("storyScenes")).get(pre))
        return [{"label": str(x)} for x in arr(t.get("builds"))]
    return [{"label": x} for x in STATIC_BUILDS.get(pre, [])]


# ---------------------------------------------------------------------------
# The act order, and the story scenes the renderer adds
# ---------------------------------------------------------------------------
_WDAYS = [("Monday", "Mon"), ("Tuesday", "Tue"), ("Wednesday", "Wed"), ("Thursday", "Thu"), ("Friday", "Fri"), ("Saturday", "Sat"),
            ("Sunday", "Sun")]
_WD = re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b(,?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+)?(\d{1,2})?")


def _wd_idx(text):
    m = _WD.search(str(text or ""))
    if not m:
        return None
    w = m.group(1)
    for i, (full, ab) in enumerate(_WDAYS):
        if w in (full, ab):
            return i
    return None


def _shift_days(o, src, dst):
    """Move one act's weekday from src to dst (0 = Monday), in every string of o; a 'Tue Nov 17' style date moves its day too."""
    delta = dst - src
    def rep(m):
        w = m.group(1)
        i = next((x for x, (full, ab) in enumerate(_WDAYS) if w in (full, ab)), None)
        if i != src:
            return m.group(0)
        full, ab = _WDAYS[dst]
        out = full if len(w) > 3 else ab
        if m.group(2) and m.group(3):
            return out + m.group(2) + str(int(m.group(3)) + delta)
        return out + (m.group(2) or "") + (m.group(3) or "")
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(v, str):
                    x[k] = _WD.sub(rep, v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                if isinstance(v, str):
                    x[i] = _WD.sub(rep, v)
                else:
                    walk(v)
    walk(o)


def migrate_act_order(spec, info=None):
    """A spec written in the earlier order (3 Proven quality, 4 Enforced controls) is moved to the deck's order: 3 Enforced controls,
    4 Proven quality. Acts, panes, scenes, steps and text move together; the two acts trade weekdays so the week still reads in order."""
    meta = spec.setdefault("meta", {})
    if meta.get("actOrder") == ACT_ORDER:
        return spec
    st, ex, wt = obj(spec.get("story")), obj(spec.get("experience")), obj(spec.get("walkthrough"))
    acts = {as_int(obj(a).get("act")): a for a in arr(st.get("acts")) if isinstance(a, dict)}
    if not (3 in acts and 4 in acts):
        meta["actOrder"] = ACT_ORDER
        return spec
    # what belongs to each act before the swap (old 3: quality, old 4: controls)
    own = {3: [acts[3]], 4: [acts[4]]}
    for t in arr(st.get("timeline")):
        if isinstance(t, dict) and t.get("key") in ("act3", "act4"):
            own[int(t["key"][-1])].append(t)
    for n in (3, 4):
        if isinstance(obj(ex.get("acts")).get(str(n)), dict):
            own[n].append(ex["acts"][str(n)])
    for th in arr(ex.get("threads")):
        if isinstance(th, dict) and as_int(th.get("act")) in (3, 4):
            own[as_int(th.get("act"))].append(th)
    for sc in arr(wt.get("scenes")):
        if not isinstance(sc, dict):
            continue
        if sc.get("preset") in ("act", "act-exec") and as_int(sc.get("act")) in (3, 4):
            own[as_int(sc.get("act"))].append(sc)
    # the transitions that lead into Acts 3, 4 and 5 (on the scenes for Acts 2, 3 and 4), read before anything moves
    trans = {}
    for pre in ("act", "act-exec"):
        for n in (2, 3, 4):
            sc = next((x for x in arr(wt.get("scenes")) if isinstance(x, dict) and x.get("preset") == pre and as_int(x.get("act")) == n), None)
            if sc is not None:
                trans[(pre, n)] = (sc, str(sc.get("transition") or ""))
    d3 = _wd_idx(acts[3].get("day") or obj(next((t for t in arr(st.get("timeline")) if obj(t).get("key") == "act3"), {})).get("day"))
    d4 = _wd_idx(acts[4].get("day") or obj(next((t for t in arr(st.get("timeline")) if obj(t).get("key") == "act4"), {})).get("day"))
    if d3 is not None and d4 is not None and d3 != d4:
        for o in own[3]:
            _shift_days(o, d3, d4)
        for o in own[4]:
            _shift_days(o, d4, d3)
    # the transitions follow the new order: Act 2 now leads into the controls, the controls into the quality bar, the quality bar
    # into Act 5 (each keeps its words, with the weekday its act now has)
    for pre in ("act", "act-exec"):
        if all((pre, n) in trans for n in (2, 3, 4)):
            (s2, t2), (s3, t3), (s4, t4) = trans[(pre, 2)], trans[(pre, 3)], trans[(pre, 4)]
            # s3 is the quality scene (it becomes Act 4), s4 the controls scene (it becomes Act 3)
            into_controls, into_quality, into_five = t3, t2, t4
            if d3 is not None and d4 is not None and d3 != d4:
                tmp = {"t": into_controls}
                _shift_days(tmp, d4, d3)
                into_controls = tmp["t"]
                tmp = {"t": into_quality}
                _shift_days(tmp, d3, d4)
                into_quality = tmp["t"]
            s2["transition"], s4["transition"], s3["transition"] = into_controls, into_quality, into_five
    # remember which lists were in act order, then swap every act number (and 'Act 3' or 'Act 4' in text)
    def act_sorted(lst):
        return _sorted_by(lst, "act")
    lists = [st.get("acts"), obj(st.get("decision")).get("steps"), ex.get("threads"), obj(spec.get("guide")).get("actEmphasis"),
             obj(spec.get("guide")).get("execMoments"), obj(obj(spec.get("guide")).get("loopHandoff")).get("steps")]
    was = [act_sorted(x) for x in lists]
    _s34_walk(spec)
    for lst, w in zip(lists, was):
        if w and isinstance(lst, list):
            lst.sort(key=lambda x: as_int(obj(x).get("act"), 99))
    ea = obj(ex.get("acts"))
    if "3" in ea and "4" in ea:
        ea["3"], ea["4"] = ea["4"], ea["3"]
    for t in arr(st.get("timeline")):
        if isinstance(t, dict) and t.get("key") in ("act3", "act4"):
            t["key"] = "act4" if t["key"] == "act3" else "act3"
    if isinstance(st.get("timeline"), list):
        st["timeline"].sort(key=lambda t: TIMELINE_KEYS.index(obj(t).get("key")) if obj(t).get("key") in TIMELINE_KEYS else 99)
    # the act scenes trade ids (and places) so every run still plays s04 to s10 in order
    scenes = arr(wt.get("scenes"))
    for pre in ("act", "act-exec"):
        a3 = next((x for x in scenes if isinstance(x, dict) and x.get("preset") == pre and as_int(x.get("act")) == 3), None)
        a4 = next((x for x in scenes if isinstance(x, dict) and x.get("preset") == pre and as_int(x.get("act")) == 4), None)
        if a3 and a4:
            i3, i4 = scenes.index(a3), scenes.index(a4)
            if i3 > i4:
                a3["id"], a4["id"] = a4["id"], a3["id"]
                scenes[i3], scenes[i4] = a4, a3
    # the deep dives: the near miss (tab 5, Act 3) plays before the quality gate (tab 4, Act 4)
    t4 = next((x.get("id") for x in scenes if isinstance(x, dict) and x.get("preset") == "deepdive" and as_int(x.get("tab")) == 4), None)
    t5 = next((x.get("id") for x in scenes if isinstance(x, dict) and x.get("preset") == "deepdive" and as_int(x.get("tab")) == 5), None)
    for r, ids in obj(wt.get("runs")).items():
        if isinstance(ids, list) and t4 in ids and t5 in ids and ids.index(t5) < ids.index(t4):
            i, j = ids.index(t4), ids.index(t5)
            ids[i], ids[j] = ids[j], ids[i]
    meta["actOrder"] = ACT_ORDER
    if info is not None:
        info.append("Acts 3 and 4 were moved to the Ignite vNext order (3 Proven quality, 4 Enforced controls), with their panes, scenes and "
                    "weekdays: read those two acts once for any day or time words that still point the old way")
    return spec


def _cast_name(spec, kind, short=True):
    for c in arr(obj(spec.get("meta")).get("cast")):
        if obj(c).get("kind") == kind:
            n = str(obj(c).get("short") or obj(c).get("name") or "") if short else str(obj(c).get("name") or "")
            return n
    p = obj(obj(spec.get("meta")).get("persona" if kind == "user" else "secondPersona" if kind == "second" else kind))
    return str(p.get("short") or p.get("name") or "")


def story_tokens(spec):
    """The words the added story scenes are written with: the people, the agent, the models, the knowledge and the quality bar."""
    meta, st, dm = obj(spec.get("meta")), obj(spec.get("story")), obj(spec.get("demo"))
    on, kn, q, bd = obj(st.get("ontology")), obj(st.get("knowledge")), obj(st.get("quality")), obj(st.get("build"))
    models = [str(m) for m in arr(on.get("models")) if m]
    if not models:
        for t in arr(obj(dm.get("toolbox")).get("tools")):
            src = str(obj(t).get("source") or "")
            m = re.search(r"semantic model '([^']+)'", src)
            if m:
                models.append(m.group(1))
    rub = obj(dm.get("rubric"))
    first = (_cast_name(spec, "user") or "the person").split(" ")[0]
    toks = {
        "<customer>": str(meta.get("customer") or "the customer"),
        "<person>": first,
        "<personFull>": _cast_name(spec, "user", False) or first,
        "<second>": (_cast_name(spec, "second") or "a colleague").split(" ")[0],
        "<sponsor>": (_cast_name(spec, "sponsor") or "the sponsor").split(" ")[0],
        "<builder>": _cast_name(spec, "builder") or str(obj(obj(st.get("builders")).get("pro")).get("team") or "the platform team"),
        "<agent>": str(meta.get("agentName") or obj(meta.get("agent")).get("name") or "the agent"),
        "<agentShort>": str(meta.get("agentShort") or obj(meta.get("agent")).get("short") or "the agent"),
        "<models>": " and ".join(models[:2]) if models else "the Power BI models",
        "<kb>": str(kn.get("name") or "the knowledge base"),
        "<testSet>": str(q.get("testSet") or "past cases with known outcomes"),
        "<runtime>": str(bd.get("runtime") or obj(dm.get("runtime")).get("kind") or "Hosted agent"),
        "<harness>": str(bd.get("harness") or "the managed Copilot harness"),
        "<bar>": "{rubric.threshold}", "<base>": "{rubric.baseline}", "<fixed>": "{rubric.optimized}",
        "<rubric>": str(rub.get("name") or "the team's rubric"),
    }
    return toks


def _fill(o, toks):
    if isinstance(o, str):
        for k, v in toks.items():
            o = o.replace(k, v)
        return o
    if isinstance(o, list):
        return [_fill(x, toks) for x in o]
    if isinstance(o, dict):
        return {k: _fill(v, toks) for k, v in o.items()}
    return o


STORY_SCENE_IDS = {"lifecycle": "k01", "build3d": "k02", "iq": "k03", "quality": "k04", "brain": "k05", "retrieval": "k06",
                   "optimizer": "k07", "runtime": "k08", "platform": "k09"}


# the concept scenes keep their own lead-in: the presenter notes say the next scene's lead-in when a view plays it, so the scene
# before it keeps the transition it had (a view that leaves the concept scene out still flows)
KEEP_LEAD = ("brain", "retrieval", "optimizer", "runtime", "platform")
STORY_ORDER = ("build3d", "iq", "quality", "brain", "retrieval", "optimizer", "runtime", "platform")


def resolve_walkthrough(spec):
    for sc in arr(obj(spec.get("walkthrough")).get("scenes")):
        if not isinstance(sc, dict):
            continue
        sc["builds"] = scene_builds(sc, spec)
        if not sc.get("click"):
            sc["clickAuto"] = [f"Click {n + 1} \u2192 {b.get('label', '')}" for n, b in enumerate(sc["builds"])] or [
                "No clicks: the scene sets itself up when you arrive."]
    return spec


# ---------------------------------------------------------------------------
# What each file receives
# ---------------------------------------------------------------------------
def scrub(o):
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items() if k not in KIT_DROP_FIELDS}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    return o


def kit_public():
    kp = scrub(copy.deepcopy({k: KIT[k] for k in KIT_PUBLIC_KEYS if k in KIT}))
    # section 14: only the data path's steps reach the demo files (its rules and questions are seller-facing, guide only)
    steps = [{k: v for k, v in obj(x).items() if k in ("key", "label", "plain", "tech")} for x in arr(obj(KIT.get("dataPath")).get("steps"))]
    joins = [{k: v for k, v in obj(x).items() if k in ("key", "plain")} for x in arr(obj(KIT.get("dataPath")).get("joins"))]
    if steps:
        kp["dataPath"] = {"steps": steps, "joins": joins}
    return kp


def _clean_sentences(text):
    """Drops every sentence that names a release status, a competitor, a commercial term or a guide-only capability."""
    bad = STATUS_PATTERNS + GUIDE_ONLY + [(p, re.I) for p in COMPETITORS + COMMERCIAL + ARCHETYPES]
    keep = []
    for x in re.split(r"(?<=[.!?])\s+", str(text or "").strip()):
        if x and not any(re.search(pat, x, flags=fl) for pat, fl in bad):
            keep.append(x)
    return " ".join(keep)


def presenter_positioning():
    """v4: the coach card shows the kit's positioning for act scenes (presenter edition only; Export for customer drops it).
    Only line, win, prove and watch reach the demo file, each without status, competitor, commercial or guide-only wording."""
    out = []
    for a in arr(obj(KIT.get("positioning")).get("acts")):
        a = obj(a)
        n = as_int(a.get("act") or a.get("n"))
        if n not in range(1, 8):
            continue
        d = {"act": n}
        for k in ("line", "win", "prove", "watch"):
            t = _clean_sentences(a.get(k))
            if t:
                d[k] = t
        out.append(d)
    return {"acts": out}


META_PRIVATE = ("tpids", "customerLegal", "statusAsOf", "edition", "narrativeKey", "usage")


def meta_public(meta):
    return {k: v for k, v in obj(meta).items() if k not in META_PRIVATE}


def demo_payload(spec):
    """The customer-facing content the presenter guide carries (Export for customer keeps it too)."""
    return {k: copy.deepcopy(spec.get(k)) for k in ("story", "experience", "demo", "journey", "behind") if k in spec}


BUILD_PUBLIC_KEYS = ("label", "kind", "beat", "beats", "items", "steps")


def customer_walkthrough(wt):
    """What Export for customer keeps of the walkthrough: scene structure and captions only, no talk tracks, coaching,
    roles or narrative. The customer-facing checks read it."""
    scenes = []
    for sc in arr(wt.get("scenes")):
        d = {k: copy.deepcopy(sc[k]) for k in SCENE_PUBLIC_KEYS if k in sc}
        if isinstance(d.get("builds"), list):
            d["builds"] = [{k: b[k] for k in BUILD_PUBLIC_KEYS if k in b} for b in d["builds"]]
        scenes.append(d)
    return {"scenes": scenes}


def rubric_scores(rub):
    crit = arr(obj(rub).get("criteria"))
    try:
        w = sum(float(c.get("weight", 0)) for c in crit)
        if w <= 0:
            return None, None
        b = sum(float(c["weight"]) * float(c.get("baseline", 0)) for c in crit) / (5 * w)
        o = sum(float(c["weight"]) * float(c.get("optimized", 0)) for c in crit) / (5 * w)
    except (TypeError, ValueError, KeyError):
        return None, None
    return round(b, 2), round(o, 2)


def usage_figures(usage):
    """Money and big-number tokens from the usage read: none may reach customer-facing text."""
    out = set()
    for s in walk_strings(usage or {}):
        for m in re.finditer(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[KMB]?\b", s):
            tok = m.group(0).strip()
            if len(tok) >= 4:
                out.add(tok)
    return sorted(out)


# ---------------------------------------------------------------------------
# The spec contract (SCHEMA-V2)
# ---------------------------------------------------------------------------
def need(cond, msg, errs):
    if not cond:
        errs.append(msg)


def check_meta(spec, errs, warns):
    meta = obj(spec.get("meta"))
    for k in ("customer", "slug", "appTitle", "useCaseTitle"):
        need(meta.get(k), f"meta.{k} is required", errs)
    if meta.get("slug") and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(meta["slug"])):
        errs.append("meta.slug must be kebab-case")
    for k in ("customerLegal", "generatedOn", "narrativeKey", "industry", "appSubtitle"):
        if not meta.get(k):
            warns.append(f"meta.{k} is missing")
    if "tpids" in meta and not isinstance(meta["tpids"], list):
        errs.append("meta.tpids must be a list (it may be empty)")
    if meta.get("statusAsOf"):
        warns.append("meta.statusAsOf is ignored: capability status lives in the prep guide only")
    b = obj(meta.get("brand"))
    for k in ("primary", "primaryDark", "accent"):
        if b.get(k) and not re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", str(b[k])):
            errs.append(f"meta.brand.{k} must be a hex colour like #0E7C86")
        elif not b.get(k):
            warns.append(f"meta.brand.{k} is missing: a default colour is used")
    need(b.get("wordmark"), "meta.brand.wordmark is required (text only, never a logo image)", errs)
    if re.search(r"\.(png|jpe?g|svg|gif|webp)\b|^data:|https?:", str(b.get("wordmark", "")), re.I):
        errs.append("meta.brand.wordmark must be text, never an image")
    for k in ("persona", "secondPersona"):
        p = obj(meta.get(k))
        for f in ("name", "first", "role", "initials"):
            need(p.get(f), f"meta.{k}.{f} is required", errs)
        if not p.get("scope"):
            warns.append(f"meta.{k}.scope is missing (what this person may see)")
    cast = arr(meta.get("cast"))
    if not 4 <= len(cast) <= 6:
        errs.append(f"meta.cast needs 4 to 6 people (has {len(cast)})")
    kinds = [obj(c).get("kind") for c in cast]
    for c in cast:
        c = obj(c)
        for f in ("key", "name", "role", "initials", "kind"):
            need(c.get(f), f"meta.cast entry '{c.get('name', '?')}' needs {f}", errs)
        if c.get("kind") and c["kind"] not in CAST_KINDS:
            errs.append(f"meta.cast '{c.get('name')}' has kind '{c['kind']}' (use {', '.join(CAST_KINDS)})")
    for k in CAST_REQUIRED:
        if k not in kinds:
            errs.append(f"meta.cast must include a '{k}'")
    ag = obj(meta.get("agent"))
    for f in ("name", "short", "id", "initials", "purpose", "builtOn"):
        need(ag.get(f), f"meta.agent.{f} is required", errs)
    if ag.get("id") and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(ag["id"])):
        warns.append("meta.agent.id should look like care-continuity-agent-01")
    if not arr(ag.get("worksWith")):
        warns.append("meta.agent.worksWith is empty")
    wk = obj(meta.get("week"))
    need(wk.get("label"), "meta.week.label is required", errs)
    if wk.get("startDate") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(wk["startDate"])):
        errs.append("meta.week.startDate must be YYYY-MM-DD")


WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def parse_when(day, time, start):
    """(date, minutes or None, explicit AM/PM) for 'Mon' + '8:02 AM', 'Tue Nov 17' + '6:10 AM' or 'Mon 8:02'; None when unreadable.
    Weekdays count from the week's start date (meta.week.startDate)."""
    s = f"{day or ''} {time or ''}".strip()
    if not s:
        return None
    try:
        base = datetime.date.fromisoformat(str(start)) if start else None
    except ValueError:
        base = None
    d = None
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})\b", s, re.I)
    if m:
        try:
            d = datetime.date(base.year if base else 2026, MONTHS[m.group(1).lower()[:3]], int(m.group(2)))
        except ValueError:
            d = None
    if d is None:
        w = re.match(r"\s*(mon|tue|wed|thu|fri|sat|sun)", s, re.I)
        if not w:
            return None
        idx = WEEKDAYS.index(w.group(1).lower())
        d = (base + datetime.timedelta(days=(idx - base.weekday()) % 7)) if base else datetime.date(2026, 1, 5 + idx)
    t = re.search(r"\b(\d{1,2}):(\d{2})\s*([AaPp])\.?\s*[Mm]\.?(?![A-Za-z])", s)
    if t:
        h = int(t.group(1)) % 12 + (12 if t.group(3).lower() == "p" else 0)
        return d, h * 60 + int(t.group(2)), True
    t = re.search(r"\b(\d{1,2}):(\d{2})\b", s)
    if t:
        h = int(t.group(1))
        if h < 7:  # business-hours guess for a time written without AM or PM: 1:00 to 6:59 is afternoon
            h += 12
        return d, h * 60 + int(t.group(2)), False
    return d, None, False


def check_chronology(st, start, errs, warns):
    """The acts and the After moment run forward in time, and the timeline agrees with them."""
    seq = [(f"story.acts[{as_int(obj(a).get('n'))}]", parse_when(obj(a).get("day"), obj(a).get("time"), start)) for a in arr(st.get("acts"))]
    af = obj(st.get("after"))
    seq.append(("story.after", parse_when(af.get("day"), af.get("time"), start)))
    prev = None
    for where, w in seq:
        if not w:
            continue
        if prev and (w[0] < prev[1][0] or (w[0] == prev[1][0] and w[1] is not None and prev[1][1] is not None and w[1] < prev[1][1])):
            errs.append(f"{where} ({w[0].strftime('%a %b %d')}) comes before {prev[0]}: days and times may not go backwards")
        prev = (where, w)
    tl = arr(st.get("timeline"))
    prev = None
    for x in tl:
        x = obj(x)
        if x.get("key") == "before":
            continue
        w = parse_when(x.get("day"), "", start)
        if not w:
            continue
        if prev and (w[0] < prev[1][0] or (w[0] == prev[1][0] and w[1] is not None and prev[1][1] is not None and w[1] < prev[1][1])):
            (errs if w[0] < prev[1][0] else warns).append(
                f"story.timeline '{x.get('key')}' ({x.get('day')}) comes before '{prev[0]}': the timeline must be in chronological order")
        prev = (x.get("key"), w)
        k = str(x.get("key") or "")
        ref = story_act({"story": st}, as_int(k[3:])) if k.startswith("act") else (af if k == "after" else {})
        rw = parse_when(obj(ref).get("day"), obj(ref).get("time"), start) if ref else None
        if rw and rw[0] != w[0]:
            warns.append(f"story.timeline '{k}' says {x.get('day')} but the moment itself is on {obj(ref).get('day')}")


def trust_keys():
    keys = [obj(t).get("key") for t in arr(KIT.get("trustProfile")) if obj(t).get("key")]
    return keys or TRUST_KEYS


def kit_trust_act(key):
    for t in arr(KIT.get("trustProfile")):
        if obj(t).get("key") == key and as_int(obj(t).get("act")):
            return as_int(t["act"])
    return TRUST_ACT.get(key)


def check_story(spec, errs, warns):
    st = obj(spec.get("story"))
    start = obj(obj(spec.get("meta")).get("week")).get("startDate")
    for k in ("title", "question"):
        need(st.get(k), f"story.{k} is required", errs)
    if not st.get("subtitle"):
        warns.append("story.subtitle is missing")
    # meet (v3): the customer, the person, where the data lives, six blockers, the goal
    mt = st.get("meet")
    if not isinstance(mt, dict):
        errs.append("story.meet is required: headline, persona, goal, systems, blockers and numbers")
        mt = {}
    for k in ("headline", "persona", "goal"):
        need(mt.get(k), f"story.meet.{k} is required", errs)
    sy = arr(mt.get("systems"))
    if not 4 <= len(sy) <= 6:
        errs.append(f"story.meet.systems needs 4 to 6 systems (has {len(sy)})")
    for s in sy:
        if not (obj(s).get("name") and obj(s).get("plain")):
            errs.append("story.meet.systems entries need name and plain")
    bl = arr(mt.get("blockers"))
    if len(bl) != 6:
        errs.append(f"story.meet.blockers needs the six blockers, tailored to the industry (has {len(bl)})")
    kit_bk = [obj(b).get("key") for b in arr(obj(KIT.get("meet")).get("blockers"))]
    for b in bl:
        b = obj(b)
        for f in ("key", "label", "plain"):
            need(b.get(f), f"story.meet.blockers entry '{b.get('label', '?')}' needs {f}", errs)
        if b.get("key") and kit_bk and b["key"] not in kit_bk:
            warns.append(f"story.meet.blockers key '{b['key']}' is not one of the kit's six ({', '.join(kit_bk)})")
    nums = arr(mt.get("numbers"))
    if len(nums) > 3:
        errs.append(f"story.meet.numbers takes 0 to 3 numbers (has {len(nums)})")
    for x in nums:
        if not (obj(x).get("value") and obj(x).get("label")):
            errs.append("story.meet.numbers entries need value and label")
    # decision (v3): the one request, then one plain step per act and what breaks there
    dc = st.get("decision")
    if not isinstance(dc, dict):
        errs.append("story.decision is required: label, request, seven steps and the line")
        dc = {}
    for k in ("label", "request", "line"):
        need(dc.get(k), f"story.decision.{k} is required", errs)
    ds = arr(dc.get("steps"))
    if [as_int(obj(s).get("act")) for s in ds] != list(range(1, 8)):
        errs.append("story.decision.steps needs seven steps, act 1 to 7 in order")
    for s in ds:
        if not (obj(s).get("plain") and obj(s).get("breaks")):
            errs.append(f"story.decision.steps[act {obj(s).get('act')}] needs plain and breaks")
    tl = arr(st.get("timeline"))
    if [obj(x).get("key") for x in tl] != TIMELINE_KEYS:
        errs.append("story.timeline needs 9 stops with keys " + ", ".join(TIMELINE_KEYS) + " in order")
    for x in tl:
        if not (obj(x).get("day") and obj(x).get("label")):
            errs.append(f"story.timeline '{obj(x).get('key')}' needs day and label")
    bt = obj(st.get("beforeToday"))
    need(bt.get("headline"), "story.beforeToday.headline is required", errs)
    proc, kp = arr(bt.get("process")), arr(bt.get("kpis"))
    need(proc, "story.beforeToday.process is required (4 to 6 steps)", errs)
    if proc and not 4 <= len(proc) <= 6:
        warns.append(f"story.beforeToday.process should have 4 to 6 steps (has {len(proc)})")
    for p in proc:
        if not (obj(p).get("step") and obj(p).get("detail")):
            errs.append("story.beforeToday.process steps need step and detail (and time)")
    need(kp, "story.beforeToday.kpis is required (3 to 4)", errs)
    if kp and not 3 <= len(kp) <= 4:
        warns.append(f"story.beforeToday.kpis should have 3 or 4 entries (has {len(kp)})")
    need(bt.get("cost"), "story.beforeToday.cost is required", errs)
    # the frozen pilot is optional in v3 (a backup scene); when present it keeps the v2 shape
    fp = st.get("frozenPilot")
    uses_pilot = any(obj(s).get("preset") == "before-pilot" for s in arr(obj(spec.get("walkthrough")).get("scenes")))
    if fp is None and uses_pilot:
        errs.append("story.frozenPilot is required when a before-pilot scene is used")
    if isinstance(fp, dict):
        for k in ("headline", "intro", "line"):
            need(fp.get(k), f"story.frozenPilot.{k} is required", errs)
        inc = arr(fp.get("incidents"))
        if not 6 <= len(inc) <= 7:
            errs.append(f"story.frozenPilot.incidents needs 6 or 7 incidents (has {len(inc)})")
        cover = set()
        for i in inc:
            i = obj(i)
            if not (i.get("date") and i.get("text")):
                errs.append("story.frozenPilot.incidents need date and text")
            ls = [as_int(x) for x in arr(i.get("acts") or i.get("layers"))]
            if not ls or any(x not in range(1, 8) for x in ls):
                errs.append(f"story.frozenPilot incident '{i.get('date')}' needs acts (1 to 7) in 'acts' or 'layers'")
            cover.update(ls)
        if inc and not set(range(1, 8)) <= cover:
            warns.append(f"story.frozenPilot.incidents together should cover acts 1 to 7 (missing {sorted(set(range(1, 8)) - cover)})")
        fz = obj(fp.get("froze"))
        need(fz.get("date") and fz.get("text"), "story.frozenPilot.froze needs date and text", errs)
        stamp = fp.get("stamp")
        if stamp is not None and not isinstance(stamp, str):
            errs.append("story.frozenPilot.stamp must be a short text (default PILOT FROZEN)")
        elif stamp and len(stamp.strip()) > 28:
            warns.append(f"story.frozenPilot.stamp is long ({len(stamp.strip())} characters); two or three words read best")
    # the seven acts (v3 order)
    acts = arr(st.get("acts"))
    if [as_int(obj(a).get("n")) for a in acts] != list(range(1, 8)):
        errs.append("story.acts needs seven acts, n 1 to 7")
    keys_ok = trust_keys()
    filled = {}
    for a in acts:
        a = obj(a)
        n, w = as_int(a.get("n")), f"story.acts[{a.get('n')}]"
        if as_int(a.get("act")) != n:
            errs.append(f"{w}.act must be {n} (one act per step of the story, in order)")
        for k in ("day", "time", "title", "question", "promise"):
            need(a.get(k), f"{w}.{k} is required", errs)
        pr = obj(a.get("proof"))
        need(pr.get("value") and pr.get("label"), f"{w}.proof needs value and label (one concrete moment or number)", errs)
        if not a.get("techAnswer"):
            warns.append(f"{w}.techAnswer is missing: the Technical lens shows the kit's generic answer")
        tr = a.get("trust")
        if tr is not None and not isinstance(tr, list):
            errs.append(f"{w}.trust must be a list of {{key, plain, tech}}")
        tr = arr(tr)
        if not tr and n != 5:
            errs.append(f"{w}.trust is required: the trust answers this act fills (the kit fills "
                        f"{', '.join(k for k in keys_ok if kit_trust_act(k) == n) or 'none'} here)")
        for t in tr:
            t = obj(t)
            k = t.get("key")
            if k not in keys_ok:
                errs.append(f"{w}.trust key '{k}' is not a trust profile key ({', '.join(keys_ok)})")
                continue
            for f in ("plain", "tech"):
                need(t.get(f), f"{w}.trust '{k}' needs {f}", errs)
            if k in filled:
                warns.append(f"{w}.trust '{k}' was already filled in act {filled[k]}: the meter counts it once")
            else:
                filled[k] = n
            if kit_trust_act(k) and kit_trust_act(k) != n:
                warns.append(f"{w}.trust '{k}' is filled in act {kit_trust_act(k)} in the kit's trust profile")
        b = obj(a.get("before"))
        for k in ("title", "text", "cost", "failed"):
            need(b.get(k), f"{w}.before.{k} is required (build 1 of the act: how it breaks)", errs)
        nw = obj(a.get("now"))
        need(nw.get("headline") and nw.get("value"), f"{w}.now needs headline and value", errs)
        bh = arr(a.get("behind"))
        need(bh, f"{w}.behind is required (3 to 5 lines)", errs)
        if bh and not 3 <= len(bh) <= 5:
            warns.append(f"{w}.behind should have 3 to 5 lines (has {len(bh)})")
        for x in bh:
            x = obj(x)
            if not (x.get("label") and x.get("text")):
                errs.append(f"{w}.behind lines need label and text (technical)")
            if not x.get("plain"):
                errs.append(f"{w}.behind '{x.get('label', '?')}' needs plain (the plain-lens line)")
        cp = obj(a.get("caption"))
        need(cp.get("before") and cp.get("now"), f"{w}.caption needs before and now", errs)
    if acts:
        missing = [k for k in keys_ok if k not in filled]
        if missing:
            errs.append(f"story.acts trust answers must fill all eight trust profile keys by the end of act 7 (missing: {', '.join(missing)})")
    af = obj(st.get("after"))
    for k in ("day", "time", "headline", "line"):
        need(af.get(k), f"story.after.{k} is required", errs)
    if not af.get("profileLine"):
        warns.append("story.after.profileLine is missing: the kit's line is used under the complete trust profile")
    oc = arr(af.get("outcomes"))
    if not 4 <= len(oc) <= 5:
        errs.append(f"story.after.outcomes needs 4 or 5 outcomes (has {len(oc)})")
    for o in oc:
        if not all(obj(o).get(k) for k in ("label", "before", "after")):
            errs.append("story.after.outcomes need label, before and after")
    if len(arr(af.get("answers"))) != 5:
        errs.append(f"story.after.answers needs 5 lines, one per question (has {len(arr(af.get('answers')))})")
    # horizon (v3)
    hz = st.get("horizon")
    if not isinstance(hz, dict):
        errs.append("story.horizon is required: headline, the four steps of the autonomy dial and the line")
        hz = {}
    for k in ("headline", "line"):
        need(hz.get(k), f"story.horizon.{k} is required", errs)
    hs = arr(hz.get("steps"))
    if len(hs) != 4:
        errs.append(f"story.horizon.steps needs the four steps of the autonomy dial (has {len(hs)})")
    for s in hs:
        if not (obj(s).get("label") and obj(s).get("plain")):
            errs.append("story.horizon.steps need label and plain")
    # close (v3, optional overrides)
    cl = st.get("close")
    if cl is not None:
        if not isinstance(cl, dict):
            errs.append("story.close must be an object {headline, answers[5], paths[]}")
        else:
            if cl.get("answers") is not None and len(arr(cl.get("answers"))) != 5:
                errs.append(f"story.close.answers needs 5 lines, one per question (has {len(arr(cl.get('answers')))})")
            for p in arr(cl.get("paths")):
                if isinstance(p, dict) and not (p.get("name") or p.get("title")):
                    errs.append("story.close.paths entries need a name")
    check_chronology(st, start, errs, warns)


# ---------------------------------------------------------------------------
# v4 (SCHEMA-V4 section 9): the new story keys, the Executive cut budgets, the cast and the story cards
# ---------------------------------------------------------------------------
def words(t):
    return [w for w in re.split(r"\s+", str(t or "").strip()) if re.search(r"[A-Za-z0-9]", w)]


def digit_tokens(t):
    return [w for w in words(t) if re.search(r"\d", w)]


# words that make a cast name a team or a role, never a person ("UM Platform team", "IT security", "Ticket operations")
ORG_WORDS = {"team", "teams", "group", "operations", "ops", "security", "platform", "desk", "office", "department", "unit", "admin",
             "admins", "administrators", "administration", "engineering", "services", "service", "center", "centre", "council",
             "board", "committee", "leadership", "management", "it", "data", "analytics", "intake", "finance", "legal", "compliance",
             "risk", "support", "network", "identity", "governance", "architecture", "architects", "developers", "makers",
             "builders", "staff", "squad", "lab", "labs", "pharmacy", "nursing", "hr", "people", "owner", "owners", "lead", "leads",
             "manager", "managers", "director", "directors", "officer", "officers", "analyst", "analysts", "reviewers", "agent",
             "agents", "desk", "helpdesk", "partners", "vendor", "the", "and", "of"}
# product and place words that look like names in a pane label ("Microsoft Foundry", "Agent 365")
BRAND_WORDS = {"microsoft", "foundry", "copilot", "teams", "outlook", "github", "entra", "studio", "chat", "workbench", "center",
               "power", "fabric", "sharepoint", "azure", "databricks", "snowflake", "excel", "word", "workspace", "portal", "app",
               "laptop", "tablet", "phone", "home", "work", "inbox", "monitor", "registry"}


def personal_name(name, extra=None):
    """True when a name reads as a person ("Omar Haddad", "Dr. Helen Ward", "Dana Ruiz, RN"), not a team or a role."""
    n = re.sub(r",.*$", "", str(name or "")).strip()
    toks = re.findall(r"[A-Za-z][A-Za-z.'\u2019\-]*", n)
    if not toks or re.search(r"\d", n):
        return False
    low = {t.lower().strip(".") for t in toks}
    if low & (ORG_WORDS | (extra or set())):
        return False
    if re.match(r"(Dr|Mr|Mrs|Ms|Mx|Prof)\.?\s+[A-Z]", n):
        return True
    return 2 <= len(toks) <= 4 and all(t[0].isupper() for t in toks) and not any(t.isupper() and len(t) > 1 for t in toks)


def moment_words(pane, beats):
    """The words an Executive cut moment shows: each turn's textExec (or text) and the simple cards' title, body, fields and cells
    (the story cards keep their own fixed layout)."""
    out = 0
    for t in arr(obj(pane).get("turns")):
        t = obj(t)
        if as_int(t.get("beat")) not in beats:
            continue
        out += len(words(t.get("textExec") or t.get("text")))
        c = obj(t.get("card"))
        if c and c.get("type") not in STORY_CARDS + ["trustprofile"]:
            out += len(words(c.get("title"))) + len(words(c.get("body")))
            out += sum(len(words(obj(f).get("k"))) + len(words(obj(f).get("v"))) for f in arr(c.get("fields")))
            out += sum(len(words(x)) for r in arr(c.get("rows")) for x in arr(r))
    return out


def card_types_in(spec, n):
    return {obj(obj(t).get("card")).get("type") for p in act_panes(spec, n) for t in arr(p.get("turns")) if isinstance(t, dict)}


def check_story_v4(spec, errs, warns):
    st = obj(spec.get("story"))
    B = obj(KIT.get("exec"))
    # the story in one breath, and the number the executive already tracks
    ob = st.get("oneBreath")
    if not ob or not isinstance(ob, str):
        errs.append("story.oneBreath is required: the story in one breath, at most 32 words ('<Person> needs to <decision> by "
                    "<deadline>, or <consequence>.')")
    elif len(words(ob)) > as_int(B.get("oneBreathWords"), 32):
        warns.append(f"story: story.oneBreath has {len(words(ob))} words (at most {as_int(B.get('oneBreathWords'), 32)})")
    hero = st.get("hero")
    if not isinstance(hero, dict) or not all(obj(hero).get(k) for k in ("label", "before", "after")):
        errs.append("story.hero is required: {label, before, after, goal?, why}, the headline number the executive already tracks")
    elif not hero.get("why"):
        warns.append("story: story.hero.why is missing (why this number matters to the executive)")
    # the agent landscape: the customer's own systems that already ship agents
    ls = st.get("landscape")
    if not isinstance(ls, dict):
        errs.append("story.landscape is required: {headline?, platforms[3..6]{name, agent, reaches}, boundary?, agentName?}")
    else:
        pl = arr(ls.get("platforms"))
        if not 3 <= len(pl) <= 6:
            errs.append(f"story.landscape.platforms needs 3 to 6 of the customer's own systems that ship agents (has {len(pl)})")
        for x in pl:
            if not all(obj(x).get(k) for k in ("name", "agent", "reaches")):
                errs.append("story.landscape.platforms entries need name, agent and reaches")
    # the Toolbox, front stage
    tb = st.get("toolbox")
    if not isinstance(tb, dict):
        errs.append("story.toolbox is required: {name?, gloss?, know[3..6], do[2..5], reusedBy[2..4], line?}")
    else:
        for k, lo, hi in (("know", 3, 6), ("do", 2, 5)):
            xs = arr(tb.get(k))
            if not lo <= len(xs) <= hi:
                errs.append(f"story.toolbox.{k} needs {lo} to {hi} entries (has {len(xs)})")
            for x in xs:
                if not (obj(x).get("name") and obj(x).get("plain")):
                    errs.append(f"story.toolbox.{k} entries need name and plain")
                if obj(x).get("beat") is not None and as_int(obj(x).get("beat")) < 1:
                    errs.append(f"story.toolbox.{k} '{obj(x).get('name')}' beat must be 1 or more")
        rb = arr(tb.get("reusedBy"))
        if not 2 <= len(rb) <= 4:
            errs.append(f"story.toolbox.reusedBy needs 2 to 4 of the customer's teams (has {len(rb)})")
    # the four guards, in order
    gd = st.get("guards")
    if not isinstance(gd, list) or [obj(g).get("key") for g in gd] != GUARD_KEYS:
        errs.append("story.guards needs exactly four guards, keys " + ", ".join(GUARD_KEYS) + " in that order")
    for g in arr(gd):
        g = obj(g)
        for f in ("plain", "tech", "status"):
            need(g.get(f), f"story.guards '{g.get('key')}' needs {f}", errs)
        if g.get("status") and g["status"] not in GUARD_STATUS:
            errs.append(f"story.guards '{g.get('key')}'.status must be one of {', '.join(GUARD_STATUS)}")
        if g.get("beat") is not None and as_int(g.get("beat")) < 1:
            errs.append(f"story.guards '{g.get('key')}'.beat must be an Act 3 beat (1 or more)")
    # two kinds of builders
    bd = st.get("builders")
    if not isinstance(bd, dict):
        errs.append("story.builders is required: {maker: {team, built, plain}, pro: {team, built, plain}, line?}")
    else:
        for k in ("maker", "pro"):
            if not all(obj(bd.get(k)).get(f) for f in ("team", "built", "plain")):
                errs.append(f"story.builders.{k} needs team, built and plain")
    # the near miss nobody would have noticed
    nm = st.get("nearMiss")
    if not isinstance(nm, dict) or not all(obj(nm).get(k) for k in ("ask", "cameBack", "caught", "now", "source")):
        errs.append("story.nearMiss is required: {ask, cameBack, caught, now, source, line?}")
    # the decision's agenda labels and its plain words
    dc = obj(st.get("decision"))
    for s in arr(dc.get("steps")):
        s = obj(s)
        if not s.get("short"):
            errs.append(f"story.decision.steps[act {s.get('act')}].short is required: at most 6 words, the agenda label")
        elif len(words(s["short"])) > 6:
            warns.append(f"plain: story.decision.steps[act {s.get('act')}].short has {len(words(s['short']))} words (at most 6)")
    # the acts: the Executive cut, Show me how, Act 7's financial trust
    for a in arr(st.get("acts")):
        a = obj(a)
        n, w = as_int(a.get("n")), f"story.acts[{a.get('n')}]"
        ex = a.get("exec")
        if not isinstance(ex, dict):
            errs.append(f"{w}.exec is required: headline, support, before, proof, moment and card")
        else:
            for k in ("headline", "support", "before"):
                need(ex.get(k), f"{w}.exec.{k} is required", errs)
            pf = obj(ex.get("proof"))
            need(pf.get("value") and pf.get("label"), f"{w}.exec.proof needs value and label", errs)
            if not isinstance(ex.get("moment"), dict):
                errs.append(f"{w}.exec.moment is required: {{pane, beats[]}} (which pane and beats play on the exec screen)")
            else:
                pane, beats = exec_moment(spec, n)
                if pane is None:
                    errs.append(f"{w}.exec.moment.pane '{obj(ex.get('moment')).get('pane')}' is not a pane of experience.acts['{n}']")
                else:
                    have = sorted({as_int(obj(t).get("beat")) for t in arr(pane.get("turns")) if as_int(obj(t).get("beat")) >= 1})
                    bad = [b for b in beats if b not in have]
                    if not beats:
                        errs.append(f"{w}.exec.moment has no beats to play")
                    if bad:
                        errs.append(f"{w}.exec.moment.beats {bad} are not beats of the '{pane.get('key')}' pane (it plays {have})")
                    mw = moment_words(pane, beats)
                    if mw > as_int(B.get("momentWords"), 110):
                        warns.append(f"exec: {w}.exec.moment shows {mw} words (budget {as_int(B.get('momentWords'), 110)}): pick fewer beats or "
                                     "give the long turns a shorter textExec")
            if ex.get("card") not in (None, "") and ex.get("card") not in EXEC_CARDS:
                errs.append(f"{w}.exec.card must be one of {', '.join(EXEC_CARDS)}")
            for k, bk, dflt in (("headline", "headlineWords", 14), ("support", "supportWords", 35), ("before", "beforeWords", 16)):
                nw, lim = len(words(ex.get(k))), as_int(B.get(bk), dflt)
                if nw > lim:
                    warns.append(f"exec: {w}.exec.{k} has {nw} words (budget {lim})")
            nw, lim = len(words(pf.get("label"))), as_int(B.get("proofLabelWords"), 12)
            if nw > lim:
                warns.append(f"exec: {w}.exec.proof.label has {nw} words (budget {lim})")
            dt = [x for k in ("headline", "support", "before") for x in digit_tokens(ex.get(k))]
            if len(dt) > as_int(B.get("frameNumbers"), 2):
                warns.append(f"exec: {w}.exec carries {len(dt)} numbers across headline, support and before ({', '.join(dt[:5])}); "
                             f"at most {as_int(B.get('frameNumbers'), 2)}: let the proof carry the number")
        hw = a.get("how")
        if hw is None:
            warns.append(f"story: {w}.how is missing: Show me how falls back to the kit's generic flow for act {n}")
        elif not isinstance(hw, dict) or not 3 <= len(arr(obj(hw).get("steps"))) <= 6:
            errs.append(f"{w}.how needs steps[3..6] {{label, text}} (title and note optional)")
        else:
            for s in arr(hw.get("steps")):
                if not (obj(s).get("label") and obj(s).get("text")):
                    errs.append(f"{w}.how steps need label and text")
        if n == 7:
            fi = a.get("finance")
            if fi is None:
                warns.append("story: story.acts[7].finance is missing (financial trust: {value, label, plain, tech})")
            elif not all(obj(fi).get(k) for k in ("value", "label", "plain")):
                errs.append("story.acts[7].finance needs value, label and plain (tech for the Technical lens)")
    cpo = obj(st.get("after")).get("costPerOutcome")
    if cpo is None:
        warns.append("story: story.after.costPerOutcome is missing (its own row on Friday: {label, before, after, note?})")
    elif not all(obj(cpo).get(k) for k in ("label", "before", "after")):
        errs.append("story.after.costPerOutcome needs label, before and after")
    # the story cards: builders in Act 1, the Toolbox in Act 2, the guards in Act 3 (Enforced controls comes right after the data)
    for n, typ in ((1, "builders"), (2, "toolbox"), (3, "guards")):
        if typ not in card_types_in(spec, n):
            warns.append(f"story: Act {n} has no '{typ}' card: put one in a `behind` pane of experience.acts['{n}']")


def check_landscape_v14(spec, errs, warns):
    """Section 14: the data path (story.dataPath, customer-safe) and the landscape read (guide.landscape, internal)."""
    st = obj(spec.get("story"))
    dp = st.get("dataPath")
    if not isinstance(dp, dict):
        errs.append("story.dataPath is required (section 14): {headline, line, current, steps[3]{key, label, plain, tech, state}, "
                    "sources[2..6]{name, joins, plain, tech}}")
    else:
        for k in ("headline", "line"):
            need(dp.get(k), f"story.dataPath.{k} is required", errs)
        steps = arr(dp.get("steps"))
        if [obj(x).get("key") for x in steps] != DATAPATH_KEYS:
            errs.append("story.dataPath.steps needs the three steps, keys " + ", ".join(DATAPATH_KEYS) + " in that order")
        for x in steps:
            x = obj(x)
            for f in ("label", "plain", "tech"):
                need(x.get(f), f"story.dataPath.steps '{x.get('key')}' needs {f}", errs)
            if x.get("state") not in DATAPATH_STATES:
                errs.append(f"story.dataPath.steps '{x.get('key')}'.state must be one of {', '.join(DATAPATH_STATES)}")
        if dp.get("current") not in DATAPATH_KEYS:
            errs.append(f"story.dataPath.current must be one of {', '.join(DATAPATH_KEYS)} (the step the customer is on)")
        src = arr(dp.get("sources"))
        if not 2 <= len(src) <= 6:
            errs.append(f"story.dataPath.sources needs 2 to 6 of the customer's sources (has {len(src)})")
        for x in src:
            x = obj(x)
            if not all(x.get(f) for f in ("name", "joins", "plain", "tech")):
                errs.append(f"story.dataPath.sources '{x.get('name', '?')}' needs name, joins, plain and tech")
            if x.get("joins") and x["joins"] not in DATAPATH_JOINS:
                errs.append(f"story.dataPath.sources '{x.get('name')}'.joins must be one of {', '.join(DATAPATH_JOINS)}")
    for x in arr(obj(st.get("landscape")).get("platforms")):
        x = obj(x)
        if x.get("kind") and x["kind"] not in PLATFORM_KINDS:
            warns.append(f"story: story.landscape.platforms '{x.get('name')}'.kind should be one of {', '.join(PLATFORM_KINDS)}")
    gl = obj(spec.get("guide")).get("landscape")
    if not isinstance(gl, dict):
        errs.append("guide.landscape is required (section 14, internal): the landscape read {asOf, primary, platforms, powerBI, oneLake, "
                    "agentPlatforms, path}")
        return
    pr = obj(gl.get("primary"))
    need(pr.get("name"), "guide.landscape.primary.name is required (the primary lakehouse or data platform)", errs)
    if pr.get("confidence") not in LS_CONFIDENCE:
        errs.append(f"guide.landscape.primary.confidence must be one of {', '.join(LS_CONFIDENCE)}")
    if not arr(gl.get("platforms")):
        errs.append("guide.landscape.platforms is required (each data, BI and application platform, with role, present and evidence)")
    for x in arr(gl.get("platforms")):
        x = obj(x)
        if not x.get("name"):
            errs.append("guide.landscape.platforms entries need a name")
        if x.get("role") and x["role"] not in LS_ROLES:
            warns.append(f"guide.landscape.platforms '{x.get('name')}'.role should be one of {', '.join(LS_ROLES)}")
        if x.get("present") not in LS_PRESENT:
            warns.append(f"guide.landscape.platforms '{x.get('name')}'.present should be one of {', '.join(LS_PRESENT)}")
    for x in arr(gl.get("agentPlatforms")):
        x = obj(x)
        if not (x.get("name") and x.get("governedAs")):
            errs.append("guide.landscape.agentPlatforms entries need name and governedAs")
        if x.get("confidence") and x["confidence"] not in LS_CONFIDENCE:
            warns.append(f"guide.landscape.agentPlatforms '{x.get('name')}'.confidence should be one of {', '.join(LS_CONFIDENCE)}")
    for k in ("powerBI", "oneLake"):
        if not isinstance(gl.get(k), dict):
            warns.append(f"guide.landscape.{k} is missing (section 14.4)")
    pb = gl.get("powerBI")
    if isinstance(pb, dict) and pb.get("confidence") not in LS_CONFIDENCE:
        warns.append(f"guide.landscape.powerBI.confidence should be one of {', '.join(LS_CONFIDENCE)} (references/landscape-assessment.md section 7: the models claim needs "
                     "confirmed or likely)")
    path = obj(gl.get("path"))
    if path.get("current") not in DATAPATH_KEYS:
        errs.append(f"guide.landscape.path.current must be one of {', '.join(DATAPATH_KEYS)}")
    if len(arr(path.get("steps"))) != 3:
        errs.append("guide.landscape.path.steps needs the three steps (models, onelake, onecopy) with how and status")
    if not path.get("recommendation"):
        errs.append("guide.landscape.path.recommendation is required (the recommended data path, in one paragraph)")


# ---- section 15.1 and 15.3: governed tools called through the Toolbox, visibly; Power BI semantic models through Fabric IQ
PLATFORM_STOP = {"agent", "agents", "assistant", "assistants", "service", "services", "platform", "platforms", "cloud", "built", "custom",
                 "microsoft", "copilot", "studio", "azure", "data", "apps", "with", "your", "their", "tools", "tool"}
MODELS_CLAIM = re.compile(r"already runs? the business|reports your leaders already trust", re.I)


def toolbox_tool_names(spec):
    return {str(obj(x).get("name")) for x in arr(obj(obj(spec.get("demo")).get("toolbox")).get("tools")) if obj(x).get("name")}


def via_toolbox(call, names):
    """A call goes through the Toolbox when via says so, or (no via) when its tool is one of demo.toolbox.tools."""
    v = call.get("via")
    return v == "toolbox" if v else str(call.get("tool") or "") in names


def act_calls(spec, n):
    return [obj(c) for p in act_panes(spec, n) for t in arr(obj(p).get("turns")) for c in arr(obj(t).get("tools")) if obj(c).get("tool")]


def call_text(call, spec):
    src = " ".join(str(obj(x).get("source") or "") for x in arr(obj(obj(spec.get("demo")).get("toolbox")).get("tools"))
                   if obj(x).get("name") == call.get("tool"))
    return " ".join(str(call.get(k) or "") for k in ("tool", "platform", "server")) + " " + src


def platform_words(ap):
    out = set()
    for k in ("name", "vendor"):
        for w in re.findall(r"[A-Za-z][A-Za-z0-9]+", str(ap.get(k) or "")):
            if len(w) >= 4 and w.lower() not in PLATFORM_STOP:
                out.add(w.lower())
    return out


def is_models_call(c):
    srv, plat, tool = str(c.get("server") or ""), str(c.get("platform") or ""), str(c.get("tool") or "")
    return bool(re.search(r"fabric iq", srv, re.I) or (re.search(r"power bi", plat, re.I) and re.search(r"semantic|fabric", srv + " " + tool, re.I)))


def check_toolbox_v15(spec, errs, warns):
    st = obj(spec.get("story"))
    names = toolbox_tool_names(spec)
    gl = obj(obj(spec.get("guide")).get("landscape"))
    a2 = [c for c in act_calls(spec, 2) if via_toolbox(c, names)]
    if len(a2) < 3:
        warns.append(f"story: Act 2 makes {len(a2)} call(s) through the Toolbox: show at least three (tools[].via 'toolbox', or a tool "
                     "named in demo.toolbox.tools)")
    aps = [obj(x) for x in arr(gl.get("agentPlatforms")) if obj(x).get("confidence") in ("confirmed", "likely") and obj(x).get("kind") != "microsoft"]
    if aps and not any(re.search(r"\b" + re.escape(wd) + r"\b", call_text(c, spec), re.I) for c in a2 for ap in aps for wd in platform_words(ap)):
        warns.append("story: Act 2 calls no platform agent through the Toolbox: call one of " + ", ".join(str(x.get("name")) for x in aps[:4]) +
                     " (confirmed or likely in guide.landscape.agentPlatforms) as a governed tool, with tools[].platform naming it")
    pb = obj(gl.get("powerBI"))
    models_ok = pb.get("use") in ("standard", "wide") and pb.get("confidence") in ("confirmed", "likely")
    if models_ok:
        fiq = [c for c in a2 if is_models_call(c)]
        if not fiq:
            warns.append(f"story: Power BI is {pb.get('use')} ({pb.get('confidence')}) in guide.landscape: Act 2 calls no Power BI semantic model "
                         "through Fabric IQ via the Toolbox (tools[].platform 'Power BI', server 'Fabric IQ semantic model')")
        dp = obj(st.get("dataPath"))
        mst = next((obj(x).get("state") for x in arr(dp.get("steps")) if obj(x).get("key") == "models"), None)
        if dp and mst not in ("done", "now"):
            warns.append("story: Power BI models run the business (guide.landscape.powerBI): story.dataPath step 'models' should be done or now")
        tools = {c.get("tool") for c in fiq}
        if fiq and not any(obj(k).get("tool") in tools for k in arr(obj(st.get("toolbox")).get("know"))):
            warns.append("story: story.toolbox.know[] has no item for the semantic model call: add one with tool '" + sorted(tools)[0] + "'")
    elif MODELS_CLAIM.search(text_of(demo_payload(spec))):
        warns.append("story: the demo says the Power BI models already run the business, but guide.landscape.powerBI is not confirmed or "
                     "likely as standard or wide: confirm it first, or keep the claim out (references/landscape-assessment.md section 7)")
    for n in (3, 7):
        if not any(via_toolbox(c, names) for c in act_calls(spec, n)):
            warns.append(f"story: Act {n} shows no call through the Toolbox: show at least one (a blocked or guarded call counts)")
    called = {c.get("tool") for n in range(1, 8) for c in act_calls(spec, n)}
    for k in ("know", "do"):
        for i, x in enumerate(arr(obj(st.get("toolbox")).get(k))):
            tool = obj(x).get("tool")
            if tool is None:
                continue
            if not isinstance(tool, str) or not tool:
                errs.append(f"story.toolbox.{k}[{i}].tool must be a tool name")
            elif tool not in names and tool not in called:
                warns.append(f"story: story.toolbox.{k}[{i}].tool '{tool}' matches no demo.toolbox.tools name and no call: the card can't light it")


# ---- section 15.4: a customer's demo files and prep guide never name another customer. The names are kept as digests (the first
# 24 hex characters of SHA-256 of the lower-case name), so the skill package itself names no customer.
OTHER_CUSTOMER_DIGESTS = {"374c02ddcacd9ecfc442030d", "5ac20c74a37a4d77a0251f57", "93babfec2f0c9778de88e6d0", "bd37bdc0a9dce93cdace010f",
                          "db4dc186aedf33d7d3115bfe", "eaeca89c62c10dfb12e7721a", "f98407019f8c4af6fbb6c9dd"}


def other_customers(text, own=""):
    """Names of other customers found in text (1 to 3 word windows), except the spec's own customer."""
    own_n = " " + " ".join(re.findall(r"[a-z0-9]+", str(own).lower())) + " "
    toks = re.findall(r"[a-z0-9]+", str(text).lower())
    hits, seen = [], set()
    for size in (1, 2, 3):
        for i in range(len(toks) - size + 1):
            g = " ".join(toks[i:i + size])
            if g in seen:
                continue
            seen.add(g)
            if hashlib.sha256(g.encode()).hexdigest()[:24] in OTHER_CUSTOMER_DIGESTS and (" " + g + " ") not in own_n:
                hits.append(g)
    return hits


def check_cast_v4(spec, warns):
    """At most three named people front stage (user, second, sponsor); builders, admins and security by team or role."""
    meta = obj(spec.get("meta"))
    lim = as_int(obj(KIT.get("exec")).get("castNamed"), 3) or 3
    named = []

    def add(n):
        k = re.sub(r",.*$", "", str(n or "")).strip()
        if k and k.lower() not in [x.lower() for x in named]:
            named.append(k)
    for k in ("persona", "secondPersona"):
        if personal_name(obj(meta.get(k)).get("name")):
            add(obj(meta.get(k)).get("name"))
    others = []
    for c in arr(meta.get("cast")):
        c = obj(c)
        if not personal_name(c.get("name")):
            continue
        add(c.get("name"))
        if c.get("kind") not in ("user", "second", "sponsor"):
            others.append(c)
            warns.append(f"cast: meta.cast '{c.get('name')}' ({c.get('kind')}) has a personal name: name builders, admins and security "
                         "by team or role ('Platform team', 'IT security')")
    if len(named) > lim:
        warns.append(f"cast: {len(named)} named people front stage ({', '.join(named)}): at most {lim}, the user, the second person "
                     "and the sponsor")
    firsts = {re.split(r"[\s,]+", re.sub(r"^(Dr|Mr|Mrs|Ms|Mx|Prof)\.?\s+", "", str(c.get("name"))))[0] for c in others}
    for n, xa in sorted(obj(obj(spec.get("experience")).get("acts")).items(), key=lambda kv: as_int(kv[0])):
        for p in arr(obj(xa).get("panes")):
            p = obj(p)
            if p.get("persona") not in ("builder", "admin", "security"):
                continue
            segs = [x.strip() for x in str(p.get("label") or "").split("\u00b7")]
            hit = [x for x in segs if personal_name(x, BRAND_WORDS) or any(re.search(r"\b" + re.escape(f) + r"\b", x) for f in firsts if f)]
            if hit:
                warns.append(f"cast: experience.acts['{n}'].{p.get('key')} label names a person ('{hit[0]}'): use the team or the role")


def run_minutes(spec, key):
    wt = obj(spec.get("walkthrough"))
    by = {obj(s).get("id"): obj(s) for s in arr(wt.get("scenes"))}
    ids = [x for x in arr(obj(wt.get("runs")).get(key)) if x in by and by[x].get("chapter") != "backup"]
    return sum(as_int(by[x].get("secs")) for x in ids) / 60.0, ids


def check_turns(turns, where, mode, stages, errs, warns, surface=None):
    user_beat = None
    for k, t in enumerate(turns):
        w = f"{where}.turns[{k}]"
        if not isinstance(t, dict):
            errs.append(f"{w} must be an object")
            continue
        if t.get("who") not in WHO:
            errs.append(f"{w}.who must be one of {', '.join(WHO)}")
        if as_int(t.get("beat")) < 1:
            errs.append(f"{w}.beat must be 1 or more")
        if t.get("who") in ("user", "event") and not t.get("text"):
            errs.append(f"{w} ({t.get('who')}) needs text")
        if t.get("who") in ("agent", "system") and not (t.get("text") or t.get("card")):
            errs.append(f"{w} ({t.get('who')}) needs text or a card")
        if t.get("stage") and stages and t["stage"] not in stages:
            warns.append(f"{w}.stage '{t['stage']}' is not one of experience.stages")
        if t.get("who") == "user":
            user_beat = t.get("beat")
        side_reply = t.get("who") == "agent" and user_beat is not None and t.get("beat") == user_beat
        if mode == "workflow" and surface == "workbench" and t.get("who") in ("agent", "event") and not t.get("stage") and not side_reply:
            warns.append(f"{w} has no stage: the run thread can't place it on the stepper")
        if t.get("textTech") is not None and not isinstance(t.get("textTech"), str):
            errs.append(f"{w}.textTech must be text (the Technical-lens variant of text)")
        if t.get("textExec") is not None and not isinstance(t.get("textExec"), str):
            errs.append(f"{w}.textExec must be text (the shorter variant of text for the Executive cut)")
        if surface == "behind" and not t.get("card"):
            warns.append(f"{w} is in a `behind` pane without a card: the panel holds the story cards (toolbox, guards, builders, finance)")
        if t.get("working") is not None and not all(isinstance(x, str) for x in arr(t.get("working"))):
            errs.append(f"{w}.working must be a list of plain lines")
        for j, tl in enumerate(arr(t.get("tools"))):
            tl = obj(tl)
            if not tl.get("tool"):
                errs.append(f"{w}.tools[{j}].tool is required")
            if not tl.get("plain"):
                errs.append(f"{w}.tools[{j}].plain is required: one plain sentence on what it looked up, as whom, and the check")
            if tl.get("status", "ok") not in TOOL_STATUS:
                errs.append(f"{w}.tools[{j}].status must be ok, screened or blocked")
            if not tl.get("as"):
                warns.append(f"{w}.tools[{j}] has no 'as' (who the call ran as)")
            if not tl.get("check"):
                warns.append(f"{w}.tools[{j}] has no 'check'")
            if "args" in tl and not isinstance(tl["args"], dict):
                errs.append(f"{w}.tools[{j}].args must be an object")
            if tl.get("via") is not None and tl.get("via") not in TOOL_VIA:
                errs.append(f"{w}.tools[{j}].via must be toolbox or direct")
            for f in ("platform", "server", "toolbox", "trace"):
                if tl.get(f) is not None and not isinstance(tl.get(f), str):
                    errs.append(f"{w}.tools[{j}].{f} must be text")
            if tl.get("gate") is not None and tl.get("gate") not in TOOL_GATES:
                errs.append(f"{w}.tools[{j}].gate must be one of {', '.join(TOOL_GATES)} (the guard that stopped or screened the call)")
        run = t.get("run")
        if run is not None:
            if not isinstance(run, dict):
                errs.append(f"{w}.run must be an object {{state, secs?, tokens?, cost?, trace?, id?}}")
            else:
                if t.get("who") != "agent":
                    warns.append(f"{w}.run is on a {t.get('who')} turn: the run panel shows on agent turns")
                if run.get("state") is not None and run.get("state") not in RUN_STATES:
                    errs.append(f"{w}.run.state must be one of {', '.join(RUN_STATES)}")
                for f in ("secs", "tokens"):
                    v = run.get(f)
                    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
                        errs.append(f"{w}.run.{f} must be a number (0 or more)")
                if run.get("cost") is not None and (isinstance(run.get("cost"), bool) or not isinstance(run.get("cost"), (str, int, float))):
                    errs.append(f"{w}.run.cost must be text or a number")
                for f in ("trace", "id"):
                    if run.get(f) is not None and not isinstance(run.get(f), str):
                        errs.append(f"{w}.run.{f} must be text")
                if run.get("state") == "waiting" and obj(t.get("card")).get("type") != "approval":
                    warns.append(f"{w}.run.state is waiting but the turn has no approval card (waiting means waiting for a person's approval)")
        if t.get("tools") is not None and not isinstance(t.get("tools"), list):
            errs.append(f"{w}.tools must be a list")
        srcs = arr(t.get("sources"))
        for s in srcs:
            if not obj(s).get("label"):
                errs.append(f"{w}.sources need a label")
        for m in re.findall(r"\[(\d+)\]", str(t.get("text") or "")):
            if int(m) > len(srcs):
                errs.append(f"{w} cites [{m}] but has {len(srcs)} source(s)")
        c = t.get("card")
        if c is not None:
            c = obj(c)
            if c.get("type") not in CARD_TYPES:
                errs.append(f"{w}.card.type must be one of {', '.join(CARD_TYPES)}")
            if c.get("tone") and c["tone"] not in TONES:
                errs.append(f"{w}.card.tone must be good, warn or bad")
            if c.get("type") == "approval":
                if not arr(c.get("actions")):
                    warns.append(f"{w}.card (approval) has no actions: Approve, Edit and Reject are shown")
                if not c.get("result"):
                    warns.append(f"{w}.card (approval) has no result for the Approve click")
            if c.get("type") == "table" and not arr(c.get("rows")):
                warns.append(f"{w}.card (table) has no rows")
            if c.get("type") == "trustprofile":
                keys_ok = trust_keys()
                rows = arr(c.get("rows"))
                if not rows:
                    errs.append(f"{w}.card (trustprofile) needs rows [{{key, plugin?, agent}}]")
                for r in rows:
                    r = obj(r)
                    if r.get("key") not in keys_ok:
                        errs.append(f"{w}.card (trustprofile) row key '{r.get('key')}' is not a trust profile key")
                    if not r.get("agent"):
                        errs.append(f"{w}.card (trustprofile) row '{r.get('key')}' needs agent (this agent's answer)")
                with_plugin = [r for r in rows if obj(r).get("plugin")]
                if with_plugin and len(with_plugin) != len(rows):
                    warns.append(f"{w}.card (trustprofile) gives a plug-in answer on some rows only: give it on every row for the comparison")
                if c.get("columns") is not None and len(arr(c.get("columns"))) not in (2, 3):
                    warns.append(f"{w}.card (trustprofile) columns should be [answer, plug-in, this agent] or [answer, this agent]")
            for r in ([] if c.get("type") == "trustprofile" else arr(c.get("rows"))):
                if not isinstance(r, list):
                    errs.append(f"{w}.card.rows must be lists of cells")
                    break
            for f in arr(c.get("fields")):
                if not isinstance(f, dict) or "k" not in f:
                    errs.append(f"{w}.card.fields must be {{k, v}} pairs")
                    break


def check_experience(spec, errs, warns):
    ex = obj(spec.get("experience"))
    mode = ex.get("mode")
    if mode not in MODES:
        errs.append("experience.mode must be copilot-chat or workflow")
    threads = arr(ex.get("threads"))
    ids = set()
    for t in threads:
        t = obj(t)
        for k in ("id", "title", "day", "time"):
            need(t.get(k), f"experience.threads entry needs {k}", errs)
        if t.get("id") in ids:
            errs.append(f"experience.threads id '{t.get('id')}' is duplicated")
        ids.add(t.get("id"))
        if t.get("act") is not None and as_int(t.get("act")) not in range(1, 8):
            errs.append(f"experience.threads '{t.get('id')}'.act must be 1 to 7 or null")
        if mode == "workflow" and t.get("status") not in RUN_STATUS:
            errs.append(f"experience.threads '{t.get('id')}'.status must be one of {', '.join(RUN_STATUS)}")
    if not threads:
        warns.append("experience.threads is empty: the thread list (or run list) is blank")
    stages = [str(s) for s in arr(ex.get("stages"))]
    if mode == "workflow":
        need(len(stages) >= 3, "experience.stages is required in workflow mode (3 or more run stages)", errs)
        tr = obj(ex.get("trigger"))
        if not (tr.get("source") and tr.get("text")):
            warns.append("experience.trigger is missing: the run thread has no starting event")
    acts = obj(ex.get("acts"))
    for n in range(1, 8):
        xa = acts.get(str(n))
        w = f"experience.acts['{n}']"
        if not isinstance(xa, dict):
            errs.append(f"{w} is required (panes and turns for act {n})")
            continue
        panes = arr(xa.get("panes"))
        if not panes:
            errs.append(f"{w} needs at least one pane")
            continue
        keys = [obj(p).get("key") for p in panes]
        if keys[0] != "main":
            errs.append(f"{w}.panes[0] must be the main pane (key 'main')")
        if len(set(keys)) != len(keys):
            errs.append(f"{w}.panes keys must be unique")
        beats = []
        for i, p in enumerate(panes):
            p = obj(p)
            pw = f"{w}.panes[{i}]"
            if p.get("key") not in PANE_KEYS:
                errs.append(f"{pw}.key must be main, alt1 or alt2")
            if p.get("surface") not in SURFACES:
                errs.append(f"{pw}.surface must be one of {', '.join(SURFACES)}")
            if p.get("persona") not in PANE_PERSONAS:
                errs.append(f"{pw}.persona must be one of {', '.join(PANE_PERSONAS)}")
            if not p.get("label"):
                warns.append(f"{pw}.label is missing")
            if p.get("threadId") and threads and p["threadId"] not in ids and p.get("surface") in ("copilot", "workbench") and p.get("persona") == "user":
                warns.append(f"{pw}.threadId '{p['threadId']}' is not in experience.threads")
            turns = arr(p.get("turns"))
            check_turns(turns, pw, mode, stages, errs, warns, p.get("surface"))
            beats += [as_int(obj(t).get("beat")) for t in turns if as_int(obj(t).get("beat")) >= 1]
        if not beats:
            errs.append(f"{w} needs at least one turn with a beat")
        elif sorted(set(beats)) != list(range(1, max(beats) + 1)):
            warns.append(f"{w} beats skip a number ({sorted(set(beats))}): a click will show nothing new")
    # v4: the story cards take their content from story (and demo in the Technical lens)
    st = obj(spec.get("story"))
    need_key = {"toolbox": ("story.toolbox", st.get("toolbox")), "guards": ("story.guards", st.get("guards")),
                "builders": ("story.builders", st.get("builders")), "finance": ("story.acts[7].finance", story_act(spec, 7).get("finance"))}
    for n in range(1, 8):
        for typ in card_types_in(spec, n) & set(STORY_CARDS):
            label, val = need_key[typ]
            if not val:
                errs.append(f"experience.acts['{n}'] has a '{typ}' card but {label} is missing (the card reads its content from it)")
    return mode


def check_demo(spec, scenes, mode, errs, warns):
    d = obj(spec.get("demo"))
    if not d:
        errs.append("demo is required (the work surface and the deep dives)")
        return
    q = obj(d.get("queue"))
    recs = arr(q.get("records"))
    if mode == "workflow" or any(s.get("preset") == "case2" for s in scenes):
        need(recs, "demo.queue.records is required (8 to 12 records)", errs)
    if recs and not 8 <= len(recs) <= 12:
        warns.append(f"demo.queue.records should have 8 to 12 records (has {len(recs)})")
    if len(arr(d.get("kpis"))) != 4:
        warns.append("demo.kpis should have 4 tiles")
    ids = {str(obj(r).get("id")) for r in recs}
    runs = obj(d.get("runs"))
    for rid, run in runs.items():
        if rid not in ids:
            errs.append(f"demo.runs['{rid}'] does not match a queue record id")
        if not obj(obj(run).get("proposal")).get("tool"):
            errs.append(f"demo.runs['{rid}'].proposal.tool is required")
    if q.get("featured") and runs and q["featured"] not in runs:
        errs.append("demo.queue.featured must be one of the scripted runs")
    if any(s.get("preset") == "case2" for s in scenes) and not runs:
        errs.append("the case2 scene needs demo.runs (the second scripted record)")
    for t in arr(obj(d.get("toolbox")).get("tools")):
        if "status" in obj(t):
            errs.append(f"demo.toolbox tool '{obj(t).get('name')}' has a status field: remove it (status lives in the guide)")
        if obj(t).get("kind") not in (None, "", "know", "do"):
            errs.append(f"demo.toolbox tool '{obj(t).get('name')}'.kind must be know or do")
    tbx = obj(d.get("toolbox"))
    ts = tbx.get("toolSearch")
    if ts is not None and not (isinstance(ts, dict) and as_int(ts.get("loaded")) > 0 and as_int(ts.get("total")) >= as_int(ts.get("loaded"))):
        errs.append("demo.toolbox.toolSearch must be {loaded, total} with loaded <= total")
    if tbx.get("reusedBy") is not None and not isinstance(tbx.get("reusedBy"), list):
        errs.append("demo.toolbox.reusedBy must be a list (agents or teams that reuse the Toolbox)")
    for g in arr(tbx.get("gates")):
        if obj(g).get("key") not in GATE_KEYS or not obj(g).get("text"):
            errs.append(f"demo.toolbox.gates entries need key ({', '.join(GATE_KEYS)}) and text")
    uses = {s.get("preset") for s in scenes}
    if "toolbox" in uses:
        if not tbx:
            errs.append("the toolbox scene needs demo.toolbox")
        else:
            if not arr(tbx.get("tools")):
                errs.append("the toolbox scene needs demo.toolbox.tools")
            for k in ("version", "toolSearch", "reusedBy"):
                if not tbx.get(k):
                    warns.append(f"demo.toolbox.{k} is missing: the toolbox scene leaves it out")
    fo = d.get("finops")
    if "finops" in uses and not isinstance(fo, dict):
        errs.append("the finops scene needs demo.finops {owner, budget, lenses[3], perOutcome, levers[2..4]}")
    if isinstance(fo, dict):
        for k in ("owner", "budget"):
            need(fo.get(k), f"demo.finops.{k} is required", errs)
        if len(arr(fo.get("lenses"))) not in (0, 3):
            errs.append("demo.finops.lenses needs three lenses {name, text} (or none: the kit's three are used)")
        po = obj(fo.get("perOutcome"))
        if not all(po.get(k) for k in ("label", "before", "after")):
            errs.append("demo.finops.perOutcome needs label, before and after")
        lv = arr(fo.get("levers"))
        if not 2 <= len(lv) <= 4:
            warns.append(f"demo.finops.levers should have 2 to 4 levers (has {len(lv)})")
    for k in ("runtime", "nearMiss"):
        if "status" in obj(d.get(k)):
            errs.append(f"demo.{k}.status must be removed (status lives in the guide)")
    for c in arr(obj(d.get("platform")).get("context")):
        if "status" in obj(c):
            errs.append("demo.platform.context entries must not carry a status")
    if "tour" in d and d["tour"] is not None:
        warns.append("demo.tour is no longer read and is ignored")
    for s in scenes:
        if s.get("preset") == "deepdive":
            tab = as_int(s.get("tab"))
            if tab not in DEEPDIVE:
                errs.append(f"walkthrough scene '{s.get('id')}' (deepdive) needs tab 1 to 7")
            elif not d.get(DEEPDIVE[tab][0]):
                errs.append(f"walkthrough scene '{s.get('id')}' (deepdive tab {tab}) needs demo.{DEEPDIVE[tab][0]}")
    rub = obj(d.get("rubric"))
    if not arr(rub.get("criteria")):
        errs.append("demo.rubric.criteria is required (the scores are computed from it)")
    ch = obj(d.get("charter"))
    if not ch:
        warns.append("demo.charter is missing: the close shows the kit's motion only")


def check_journey(spec, errs, warns):
    jy = obj(spec.get("journey"))
    need(jy.get("request"), "journey.request is required", errs)
    st = arr(jy.get("steps"))
    if [as_int(obj(s).get("n")) for s in st] != list(range(1, 13)):
        errs.append("journey.steps needs the 12 steps, n 1 to 12 in order")
    for s in st:
        if not obj(s).get("line"):
            errs.append(f"journey.steps[{obj(s).get('n')}].line is required (tailor it to this request)")
    pl = jy.get("planes")
    if pl is not None:
        if not isinstance(pl, dict):
            errs.append("journey.planes must be an object keyed trust, run, service, platform, data")
        else:
            for k, v in pl.items():
                if k not in PLANE_KEYS:
                    errs.append(f"journey.planes has unknown plane '{k}' (use {', '.join(PLANE_KEYS)})")
                elif not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                    errs.append(f"journey.planes.{k} must be a list of plain strings")
    if not jy.get("closing"):
        warns.append("journey.closing is missing: the kit's closing line is used")


def check_behind(spec, errs, warns):
    bh = obj(spec.get("behind"))
    tp = arr(bh.get("topics"))
    if not tp:
        errs.append("behind.topics is required (8 to 10 topics)")
    elif not 8 <= len(tp) <= 10:
        warns.append(f"behind.topics should have 8 to 10 topics (has {len(tp)})")
    keys = set()
    for t in tp:
        t = obj(t)
        if t.get("key") not in TOPIC_KEYS:
            errs.append(f"behind.topics key '{t.get('key')}' is not one of {', '.join(TOPIC_KEYS)}")
        if t.get("key") in keys:
            errs.append(f"behind.topics key '{t.get('key')}' is duplicated")
        keys.add(t.get("key"))
        for k in ("title", "line"):
            need(t.get(k), f"behind.topics '{t.get('key')}'.{k} is required", errs)
        pts = arr(t.get("points"))
        if not 3 <= len(pts) <= 6:
            warns.append(f"behind.topics '{t.get('key')}' should have 3 to 6 points (has {len(pts)})")
        for p in pts:
            if not (obj(p).get("label") and obj(p).get("text")):
                errs.append(f"behind.topics '{t.get('key')}' points need label and text")
        if not t.get("validate"):
            warns.append(f"behind.topics '{t.get('key')}' has no validate line")
    pt = arr(bh.get("proofTests"))
    if not pt:
        errs.append("behind.proofTests is required (9 tests)")
    elif len(pt) != 9:
        warns.append(f"behind.proofTests should have 9 tests (has {len(pt)})")
    for p in pt:
        p = obj(p)
        for k in ("threat", "inStory", "control", "test"):
            need(p.get(k), f"behind.proofTests '{p.get('threat', '?')}' needs {k}", errs)
        ls = arr(p.get("acts") or p.get("layers"))
        if not ls:
            errs.append(f"behind.proofTests '{p.get('threat', '?')}' needs acts (act numbers; 'layers' is read the same way)")
        elif any(as_int(x) not in range(1, 8) for x in ls):
            errs.append(f"behind.proofTests '{p.get('threat', '?')}' acts must be 1 to 7")
    return keys


def check_walkthrough(spec, topic_keys, errs, warns):
    wt = obj(spec.get("walkthrough"))
    scenes = [s for s in arr(wt.get("scenes")) if isinstance(s, dict)]
    if len(scenes) < 10:
        errs.append(f"walkthrough.scenes needs 10 or more scenes (has {len(scenes)})")
    roles = obj(KIT.get("roles"))
    role_keys = [k for k in arr(roles.get("order")) or ["biz", "tech"]]
    fw = {k: arr(obj(roles.get(k)).get("fw")) for k in role_keys}
    sid = set()
    for sc in scenes:
        i = sc.get("id") or "?"
        if i in sid:
            errs.append(f"walkthrough scene id '{i}' is duplicated")
        sid.add(i)
        for k in ("id", "preset", "chapter", "title", "area", "secs", "caption", "say"):
            if sc.get(k) in (None, "", []):
                errs.append(f"walkthrough scene '{i}' is missing {k}")
        pre = sc.get("preset")
        if pre not in PRESETS:
            errs.append(f"walkthrough scene '{i}' has unknown preset '{pre}' (use {', '.join(PRESETS)})")
        if pre in ("act", "act-exec") and as_int(sc.get("act")) not in range(1, 8):
            errs.append(f"walkthrough scene '{i}' (preset {pre}) needs act 1 to 7")
        if pre == "tech" and sc.get("topic") not in topic_keys:
            errs.append(f"walkthrough scene '{i}' (preset tech) needs a topic from behind.topics (has '{sc.get('topic')}')")
        if sc.get("chapter") not in CHAPTERS:
            errs.append(f"walkthrough scene '{i}' has unknown chapter '{sc.get('chapter')}' (use {', '.join(CHAPTERS)})")
        if sc.get("area") not in AREAS:
            errs.append(f"walkthrough scene '{i}' has unknown area '{sc.get('area')}' (use {', '.join(AREAS)})")
        if sc.get("secs") is not None and as_int(sc.get("secs")) <= 0:
            errs.append(f"walkthrough scene '{i}'.secs must be a positive number")
        nb = len(scene_builds(sc, spec))
        texts = [sc.get("say") or ""] + [str(obj(obj(sc.get("p")).get(r)).get("say") or "") for r in obj(sc.get("p"))]
        for t in texts:
            for m in re.findall(r"\[Click (\d+)\]", str(t)):
                if int(m) > nb:
                    errs.append(f"walkthrough scene '{i}' references [Click {m}] but the scene has {nb} build(s)")
        for r, d in obj(sc.get("p")).items():
            if r not in fw:
                errs.append(f"walkthrough scene '{i}' has unknown role '{r}' (the roles are {' and '.join(role_keys)})")
                continue
            d = obj(d)
            if d.get("f") and fw[r] and d["f"] not in fw[r]:
                warns.append(f"walkthrough scene '{i}': '{d['f']}' is not a step of the {r} framework {fw[r]}")
            if not d.get("say"):
                warns.append(f"walkthrough scene '{i}': role '{r}' has no talk track")
        if not arr(sc.get("kp")) and not any(arr(obj(v).get("kp")) for v in obj(sc.get("p")).values()):
            warns.append(f"walkthrough scene '{i}' has no key points")
    runs = obj(wt.get("runs"))
    kruns = obj(KIT.get("runs"))
    run_keys = list(dict.fromkeys(arr(kruns.get("order")) + [k for k, v in kruns.items() if isinstance(v, dict)])) or RUN_KEYS
    run_role = {k: obj(kruns.get(k)).get("role") or ("tech" if k == "tech" else "biz") for k in run_keys}
    for r, ids in runs.items():
        if r not in set(role_keys + run_keys + ["customer"]):
            errs.append(f"walkthrough.runs has unknown run '{r}' (use {', '.join(run_keys)} and optionally customer)")
            continue
        rr = run_role.get(r, r)
        for x in arr(ids):
            if x not in sid:
                errs.append(f"walkthrough.runs['{r}'] references unknown scene '{x}'")
            elif rr in role_keys:
                sc = next(s for s in scenes if s.get("id") == x)
                if not obj(obj(sc.get("p")).get(rr)).get("say"):
                    warns.append(f"walkthrough scene '{x}' is in the {r} run but has no p.{rr}.say")
    for r in role_keys:
        if not arr(runs.get(r)):
            errs.append(f"walkthrough.runs.{r} is required: the presenter edition always carries both roles")
    if not arr(runs.get("exec")):
        warns.append("exec: walkthrough.runs.exec is missing: the Executive cut (and the Short story of Export for customer) falls "
                     "back to the Business run")
    # the v3 story spine: the Business run (and the Full story of Export for customer) tells it in this order
    by_id = {s.get("id"): s for s in scenes}
    biz = [by_id[x] for x in arr(runs.get("biz")) if x in by_id]
    spine = [s.get("preset") for s in biz]
    for pre in ("meet", "decision", "after", "horizon", "close"):
        if biz and pre not in spine:
            warns.append(f"walkthrough.runs.biz has no '{pre}' scene: the v3 story spine is meet, before-today, decision, "
                         "the seven acts, after, horizon and close")
    acts_in = [as_int(s.get("act")) for s in biz if s.get("preset") == "act"]
    if biz and acts_in != list(range(1, 8)):
        warns.append(f"walkthrough.runs.biz should play the seven acts once each, in order (plays {acts_in})")
    # v4: every run opens on the landscape; the Executive cut plays the seven exec acts in order
    for r in ("exec", "biz", "tech"):
        rs = [by_id[x] for x in arr(runs.get(r)) if x in by_id]
        if rs and "landscape" not in [s.get("preset") for s in rs]:
            warns.append(f"story: walkthrough.runs.{r} has no 'landscape' scene (s00 opens every v4 run)")
    ex = [by_id[x] for x in arr(runs.get("exec")) if x in by_id]
    if ex:
        ex_acts = [as_int(s.get("act")) for s in ex if s.get("preset") == "act-exec"]
        if ex_acts != list(range(1, 8)):
            warns.append(f"exec: walkthrough.runs.exec should play the seven act-exec scenes once each, in order (plays {ex_acts})")
        for pre in ("meet", "decision", "after", "close"):
            if pre not in [s.get("preset") for s in ex]:
                warns.append(f"exec: walkthrough.runs.exec has no '{pre}' scene (s00, s01, s03, e04 to e10, s11, s13)")
    B = obj(KIT.get("exec"))
    for r, bk, dflt in (("exec", "execMinutes", 13), ("biz", "bizMinutes", 18), ("tech", "techMinutes", 31)):
        mins, ids = run_minutes(spec, r)
        if ids and mins > as_int(B.get(bk), dflt) + 1e-9:
            warns.append(f"exec: walkthrough.runs.{r} runs {mins:.1f} minutes (at most {as_int(B.get(bk), dflt)})")
    nar = obj(wt.get("narrative"))
    if not nar.get("areas"):
        warns.append("walkthrough.narrative.areas is missing: the coach can't show the stance per area")
    if not wt.get("label"):
        warns.append("walkthrough.label is missing")
    return scenes


FIT = [  # (label, limit, what happens on screen)
    ("experience.trigger.text", 140, "the run header shows two lines (one in a narrow pane)"),
    ("pane labels", 54, "the pane tabs cut them (54 characters with three or more panes, 84 with two)"),
    ("thread titles", 48, "the threads rail and the runs list cut them"),
    ("story.beforeToday.process details", 150, "the step cards clamp them"),
    ("tool check texts", 60, "the check pill clamps them"),
    ("metric values", 14, "metric tiles are for numbers or two or three words; put the phrase in k, or use a record card"),
    ("queue detail values", 60, "the record strip cuts them"),
    ("story.after.outcomes values", 18, "the big number shrinks and wraps"),
    ("meta.cast roles", 70, "the cast clamps them at three lines"),
    ("meta.agent.worksWith items", 48, "the before-pilot system boxes clamp them at three lines"),
    ("story.acts behind (per act)", 900, "the Behind-the-scenes drawer gets dense and its list scrolls"),
]


def check_fit(spec, warns):
    """Warnings only: text the demo shows clamped, cut or shrunk (the full text stays in a tooltip)."""
    exp, st, demo, meta = obj(spec.get("experience")), obj(spec.get("story")), obj(spec.get("demo")), obj(spec.get("meta"))
    found = {k: [] for k, _, _ in FIT}
    lim = {k: n for k, n, _ in FIT}

    def add(key, text, where=""):
        t = str(text or "").strip()
        if len(t) > lim[key]:
            found[key].append((where + ": " if where else "") + clip(t, 60))

    add("experience.trigger.text", obj(exp.get("trigger")).get("text"))
    for th in arr(exp.get("threads")):
        add("thread titles", obj(th).get("title"))
    for n, a in sorted(obj(exp.get("acts")).items(), key=lambda kv: as_int(kv[0])):
        panes = arr(obj(a).get("panes"))
        for p in panes:
            p = obj(p)
            if len(panes) == 2 and len(str(p.get("label") or "")) <= 84:
                pass
            elif len(panes) > 1:
                add("pane labels", p.get("label"), f"act {n}")
            for t in arr(p.get("turns")):
                t = obj(t)
                for c in arr(t.get("tools")):
                    add("tool check texts", obj(c).get("check"), f"act {n}")
                card = obj(t.get("card"))
                if card.get("type") == "metrics":
                    for f in arr(card.get("fields")):
                        add("metric values", obj(f).get("v"), f"act {n}")
    for pr in arr(obj(st.get("beforeToday")).get("process")):
        add("story.beforeToday.process details", obj(pr).get("detail"), obj(pr).get("step") or "")
    keys = [obj(f).get("key") for f in arr(obj(demo.get("queue")).get("detailFields"))]
    for r in arr(obj(demo.get("queue")).get("records"))[:12]:
        for k in keys:
            add("queue detail values", obj(r).get(k), str(obj(r).get("id") or ""))
    for o in arr(obj(st.get("after")).get("outcomes")):
        add("story.after.outcomes values", obj(o).get("after"), obj(o).get("label") or "")
    for c in arr(meta.get("cast")):
        add("meta.cast roles", obj(c).get("role"), obj(c).get("name") or "")
    for w in arr(obj(meta.get("agent")).get("worksWith")):
        add("meta.agent.worksWith items", w)
    for a in arr(st.get("acts")):
        a = obj(a)
        n = sum(len(str(obj(x).get("label") or "")) + len(str(obj(x).get("text") or "")) for x in arr(a.get("behind")))
        if n > lim["story.acts behind (per act)"]:
            found["story.acts behind (per act)"].append(f"act {a.get('n')}: {n} characters")
    for key, n, what in FIT:
        hits = found[key]
        if hits:
            more = f" (+{len(hits) - 3} more)" if len(hits) > 3 else ""
            warns.append(f"fit: {len(hits)} {key} over {n} characters; {what}: " + "; ".join(hits[:3]) + more)


# ---------------------------------------------------------------------------
# Plain language (v3): jargon from kit.plainLanguage.avoid in the fields a layperson reads (warnings, prefix plain:)
# ---------------------------------------------------------------------------
PLAIN_LIMIT = 80


V4_PLAIN_WORDS = {"toolbox", "guardrail", "guardrails"}  # SCHEMA-V4 section 8: plain words now (kit.json v4 agrees)


def plain_ok_terms():
    """Terms that are plain in v4 whatever the avoid list says: plainLanguage.allowed and nameOnce, Toolbox and guardrail."""
    pl = obj(KIT.get("plainLanguage"))
    ok = set(V4_PLAIN_WORDS)
    for x in arr(pl.get("allowed")) + arr(pl.get("nameOnce")):
        t = obj(x).get("term") if isinstance(x, dict) else x
        if t:
            ok.add(str(t).strip().lower())
    return ok


def plain_terms():
    """[(term, say, compiled pattern)]: whole words and simple plurals; short all-caps acronyms (MCP, API, VNet) case-sensitively."""
    out = []
    ok = plain_ok_terms()
    for a in arr(obj(KIT.get("plainLanguage")).get("avoid")):
        if isinstance(a, str):
            term, say = a, ""
        else:
            a = obj(a)
            term = a.get("term") or a.get("word") or a.get("avoid") or ""
            say = a.get("say") or a.get("plain") or a.get("use") or a.get("instead") or ""
        term = str(term).strip()
        if not term or term.lower() in ok:
            continue
        caps = sum(1 for ch in term if ch.isupper())
        exact = " " not in term and len(term) <= 5 and caps >= 2
        pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?:s|es|'s)?(?![A-Za-z0-9])", 0 if exact else re.I)
        out.append((term, str(say), pat))
    return out


def plain_fields(spec):
    """(where, text) for every plain field: the SCHEMA-V3 list (captions, meet, decision, the acts' title, question, promise,
    before, now, proof and trust plain lines, after, turn text and tool plain lines, cards, the Business talk tracks), plus the
    horizon, the close overrides and the behind plain lines, which the plain lens shows too."""
    st, ex, wt = obj(spec.get("story")), obj(spec.get("experience")), obj(spec.get("walkthrough"))
    out = []

    def add_values(where, o):
        if isinstance(o, dict):
            for v in o.values():
                add_values(where, v)
        elif isinstance(o, list):
            for v in o:
                add_values(where, v)
        elif isinstance(o, str):
            out.append((where, o))

    for k in ("meet", "decision", "after", "horizon", "close", "oneBreath", "hero", "guards", "builders"):
        if st.get(k) is not None:
            add_values(f"story.{k}", [obj(g).get("plain") for g in arr(st[k])] if k == "guards" else st.get(k))
    # v4: the landscape names the customer's own systems and their agents (brands they know); the rest is plain
    ls = obj(st.get("landscape"))
    for k in ("headline", "boundary"):
        if ls.get(k):
            out.append((f"story.landscape.{k}", ls[k]))
    for x in arr(ls.get("platforms")):
        if obj(x).get("reaches"):
            out.append(("story.landscape.platforms reaches", obj(x)["reaches"]))
    tb = obj(st.get("toolbox"))
    for k in ("name", "gloss", "line", "reusedBy", "know", "do"):
        if tb.get(k) is not None:
            add_values(f"story.toolbox.{k}", [{"n": obj(x).get("name"), "p": obj(x).get("plain")} for x in arr(tb[k])] if k in ("know", "do") else tb[k])
    dp = obj(st.get("dataPath"))
    for k in ("headline", "line"):
        if dp.get(k):
            out.append((f"story.dataPath.{k}", dp[k]))
    for x in arr(dp.get("steps")) + arr(dp.get("sources")):
        for k in ("label", "name", "plain"):
            if obj(x).get(k):
                out.append((f"story.dataPath '{obj(x).get('key') or obj(x).get('name')}'.{k}", obj(x)[k]))
    nm = obj(st.get("nearMiss"))
    for k, v in nm.items():
        if k != "source":
            add_values(f"story.nearMiss.{k}", v)
    for a in arr(st.get("acts")):
        a = obj(a)
        w = f"story.acts[{a.get('n')}]"
        for k in ("title", "question", "promise", "before", "now", "proof", "caption"):
            if a.get(k) is not None:
                add_values(f"{w}.{k}", a.get(k))
        xc = obj(a.get("exec"))
        for k in ("headline", "support", "before", "proof"):
            if xc.get(k) is not None:
                add_values(f"{w}.exec.{k}", xc[k])
        # what the agent produced in the act (the deck's workflow slide and guide section D)
        op = obj(a.get("output"))
        for k in ("label", "plain"):
            if isinstance(op.get(k), str) and op[k]:
                out.append((f"{w}.output.{k}", op[k]))
        fi = obj(a.get("finance"))
        for k in ("value", "label", "plain"):
            if fi.get(k):
                out.append((f"{w}.finance.{k}", fi[k]))
        for t in arr(a.get("trust")):
            if obj(t).get("plain"):
                out.append((f"{w}.trust '{obj(t).get('key')}'", obj(t)["plain"]))
        for x in arr(a.get("behind")):
            if obj(x).get("plain"):
                out.append((f"{w}.behind '{obj(x).get('label')}' plain", obj(x)["plain"]))
    for n, xa in sorted(obj(ex.get("acts")).items(), key=lambda kv: as_int(kv[0])):
        for p in arr(obj(xa).get("panes")):
            p = obj(p)
            for i, t in enumerate(arr(p.get("turns"))):
                t = obj(t)
                w = f"experience.acts['{n}'].{p.get('key')}.turns[{i}]"
                if t.get("text"):
                    out.append((w + ".text", t["text"]))
                if t.get("textExec"):
                    out.append((w + ".textExec", t["textExec"]))
                for j, ws in enumerate(arr(t.get("working"))):
                    if isinstance(ws, str) and ws:
                        out.append((f"{w}.working[{j}]", ws))
                for j, tl in enumerate(arr(t.get("tools"))):
                    if obj(tl).get("plain"):
                        out.append((f"{w}.tools[{j}].plain", obj(tl)["plain"]))
                    if obj(tl).get("platform"):
                        out.append((f"{w}.tools[{j}].platform", obj(tl)["platform"]))
                if t.get("card") is not None:
                    add_values(w + ".card", t["card"])
    for sc in arr(wt.get("scenes")):
        sc = obj(sc)
        if sc.get("caption"):
            out.append((f"walkthrough scene '{sc.get('id')}'.caption", sc["caption"]))
        biz = obj(obj(sc.get("p")).get("biz"))
        for k in ("say", "pos", "kp", "dq", "ho"):
            if biz.get(k) is not None:
                add_values(f"walkthrough scene '{sc.get('id')}' p.biz.{k}", biz[k])
    return out


PLAIN_ACRONYM_OK = {"AM", "PM", "IT", "AI", "OK", "US", "UK", "EU", "TV", "ID", "IDs", "PC", "HR"}


def check_request(spec, warns):
    """v4: the request is one plain question of at most 28 words; an acronym or insider term needs decision.plain."""
    dc = obj(obj(spec.get("story")).get("decision"))
    req = str(dc.get("request") or "")
    if not req:
        return
    lim = as_int(obj(KIT.get("exec")).get("requestWords"), 28)
    if len(words(req)) > lim:
        warns.append(f"plain: story.decision.request has {len(words(req))} words (at most {lim}): one plain question")
    if req.count("?") > 1:
        warns.append(f"plain: story.decision.request asks {req.count('?')} questions: ask one")
    acr = [x for x in re.findall(r"\b[A-Z][A-Z0-9]{1,}s?\b", req) if x not in PLAIN_ACRONYM_OK and not x.isdigit()]
    if acr and not dc.get("plain"):
        warns.append(f"plain: story.decision.request uses {', '.join(sorted(set(acr)))}: add decision.plain ('In plain words: ...')")


def check_plain(spec, warns):
    check_request(spec, warns)
    terms = plain_terms()
    if not terms:
        return
    allow = sorted({str(x) for x in arr(obj(KIT.get("plainLanguage")).get("allowLines")) if x}, key=len, reverse=True)
    hits = []
    for where, text in plain_fields(spec):
        text = re.sub(r"\{rubric\.[a-z]+\}", "0.00", str(text))  # the score tokens are filled in at render time
        for line in allow:  # the kit's signature lines are plain as written (the Act 4 line names a system prompt)
            text = text.replace(line, " ")
        for term, say, pat in terms:
            m = pat.search(text)
            if m:
                s = max(0, m.start() - 30)
                ctx = text[s:m.end() + 30].replace("\n", " ")
                hits.append(f"plain: '{term}' in {where}: say '{say}' instead (\u2026{ctx}\u2026)" if say else
                            f"plain: '{term}' in {where}: use the customer's own words (\u2026{ctx}\u2026)")
    warns += hits[:PLAIN_LIMIT]
    if len(hits) > PLAIN_LIMIT:
        warns.append(f"plain: {len(hits) - PLAIN_LIMIT} more plain-language hits not listed")


def narrative_names(spec):
    """The narrative's name when it is more than one word (usage read or walkthrough): it never reaches customer-facing text."""
    names = set()
    for n in (obj(obj(spec.get("usage")).get("narrative")).get("name"), obj(obj(spec.get("walkthrough")).get("narrative")).get("name")):
        if n and len(str(n).split()) > 1:
            names.add(str(n))
    return sorted(names)


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def inject(template, payload):
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\u0021--")
    if PLACEHOLDER not in template:
        raise SystemExit("Template is missing the /*__TA_SPEC__*/ placeholder")
    return template.replace(PLACEHOLDER, blob)


# Written files never name a build version (the owner's rule, 9 Nov 2026): "v4" or "version 4" anywhere is an issue.
VERSION_LABELS = [(r"\bv4\b", re.I), (r"\bversion\s*4\b", re.I)]
VERSION_HINT = "written files never say v4 or version 4; give an in-story version another label, for example v7"


def self_check(html, name):
    issues = []
    for pat in EXTERNAL_PATTERNS:
        if re.search(pat, html, flags=re.I):
            issues.append(f"{name}: external dependency pattern found ({pat})")
    if PLACEHOLDER in html:
        issues.append(f"{name}: unresolved spec placeholder")
    if re.search(r"\{rubric\.[a-z]+\}", html):
        issues.append(f"{name}: unresolved rubric token")
    issues += find_all(PRIVATE_PATTERNS, html, f"{name}: private material")
    issues += find_all(VERSION_LABELS, html, f"{name}: a version label ({VERSION_HINT})")
    return issues


# ---------------------------------------------------------------------------
# Curated walkthrough: Master slides as framing scenes, Fabric / Microsoft IQ / Toolbox scenes, the focus, realistic run
# durations, team tags, the customer edition with Microsoft Learn built in
# ---------------------------------------------------------------------------
import base64
import zlib

CW_PRESETS = ["fabric-report", "fabric-model", "fabric-ontology", "onelake", "fabric-agent", "bplugin", "foundry-toolbox", "rewire", "team", "master"]
CW_STEPS = {
    "fabric-report": ["The KPIs leaders watch", "Slice it live", "Built on the semantic model"],
    "fabric-model": ["Tables and relationships", "The DAX behind the key measure", "Row-level security: View as", "Direct Lake on OneLake"],
    "fabric-ontology": ["The entities the business means", "Bound to OneLake tables", "One business rule"],
    "onelake": ["One catalog", "No second copy", "Same permissions everywhere"],
    "fabric-agent": ["A data agent on the semantic model", "The governed answer", "The same number in Microsoft 365 Copilot"],
    "bplugin": ["The four IQs", "Skills and the approval boundary", "Foundry Toolboxes inside"],
    "foundry-toolbox": ["Can read and Can do", "Runs as the person; approvals", "Versions", "One MCP endpoint"],
    "rewire": ["After: one governed toolbox", "Every new agent starts ready"],
    "team": ["The six teams", "What each one owns"]}
SECTION_AREA = {"opening": "open", "act1": "agents", "act2": "data", "act3": "agents", "act4": "gov", "act5": "work", "act6": "agents", "act7": "gov", "close": "close"}
INTERNAL_SLIDES = set(range(164, 214))
REFERENCE_SLIDES = set(range(146, 152)) | {228, 235, 242, 250}
VENDOR_IDS = {"snowflake": "snowflake", "aws": "aws", "amazon": "aws", "google": "google", "gcp": "google", "salesforce": "salesforce", "servicenow": "servicenow",
              "oracle": "oracle", "sap": "sap", "openai": "openai", "anthropic": "anthropic", "databricks": "databricks", "azure databricks": "databricks"}
VENDOR_TERMS = {"snowflake": ("snowflake", "cortex"), "aws": ("aws", "amazon", "bedrock", "s3"), "google": ("google", "gcp", "vertex", "bigquery"),
                "salesforce": ("salesforce", "agentforce", "mulesoft", "tableau"), "servicenow": ("servicenow",), "oracle": ("oracle",), "sap": ("sap", "joule"),
                "openai": ("openai", "chatgpt"), "anthropic": ("anthropic", "claude"), "databricks": ("databricks",)}
# how each vendor is written on screen (the checks look for these, case-sensitive, as words)
VENDOR_NAMES = {"snowflake": ["Snowflake"], "aws": ["AWS", "Amazon", "Bedrock"], "google": ["Google Cloud", "Vertex AI", "BigQuery"], "salesforce": ["Salesforce", "Agentforce"],
                "servicenow": ["ServiceNow"], "oracle": ["Oracle"], "sap": ["SAP"], "openai": ["OpenAI"], "anthropic": ["Anthropic"], "databricks": ["Databricks"]}
# a platform vendor not in play is hidden even when nobody excluded it by name; model providers in the Foundry catalog are not
IN_PLAY_VENDORS = ("snowflake", "aws", "google", "salesforce", "servicenow", "oracle", "sap", "databricks")
BANNED_TALK = [r"don't let the data platform become the agent platform", r"same question, different answers is how trust dies"]
TEAM_TAGS = ["Business", "Engineering", "Data", "Security", "Quality & Risk", "Executive"]
CUSTOMER_FORBIDDEN = [r"Microsoft Confidential", r"talk track", r"\bcompete\b", r"\bcommercials?\b", r"Go Big", r"AI Flex", r"\bMSX\b", r"Propensity", r"Surround"]
# internal-only capabilities: prep guides only, never on a walkthrough slide, scene, narration or PowerPoint (build_engine strips them
# from the Master packs; these patterns are the safety net)
INTERNAL_ONLY_RE = re.compile(r"\b(?:Perception|PERCEPTION)\b")
# Microsoft seller roles: never on screen or in the narration. A customer's own job title ("Complaint Handling Specialist") is fine,
# so "Specialist" only counts when Microsoft qualifies it.
ROLE_PATTERNS = [(r"\bAEs?\b", 0), (r"\bSEs?\b", 0), (r"Account Executives?", re.I), (r"Solutions? Engineers?", re.I), (r"Solution Area Specialists?", re.I),
                 (r"\bSSPs?\b", 0), (r"Cloud Solution Architects?", re.I), (r"Customer Success Account Managers?", re.I), (r"\bCSAMs?\b", 0),
                 (r"Specialist Team Unit", re.I), (r"\bMicrosoft\s+(?:[A-Z][\w&/-]*\s+){0,3}Specialists?\b", 0),
                 (r"\bSpecialists?\s+(?:at|from)\s+Microsoft\b", 0), (r"\bSPECIALISTS?\b", 0)]
META_PRIVATE = tuple(META_PRIVATE) + ("useCase",)
FICTIONAL_RE = re.compile(r"^(?:Contoso|Fabrikam|Northwind|Tailspin|Woodgrove|Adventure Works|Litware|Proseware|Wide World Importers|Alpine Ski House|Coho|"
                          r"Relecloud|Trey Research|Wingtip|Lamna|Margie)\b", re.I)


def account(spec):
    """(full name, short name, kind): kind is contoso (the deck's own fictional company), fictional (another sample company) or
    real (a named account: the Master slides' Contoso framing becomes the account's name, and no Contoso may remain)."""
    m = obj(spec.get("meta"))
    full = str(m.get("customer") or "").strip()
    short = str(m.get("customerShort") or "").strip() or full
    kind = "contoso" if full.lower().startswith("contoso") else ("fictional" if FICTIONAL_RE.match(full) else "real")
    return full, short, kind


def rename_text(t, short, kind):
    """The Master deck's Contoso framing in plain text, for another account."""
    if kind == "contoso" or not t or "Contoso" not in t:
        return t
    if kind == "real":
        t = re.sub(r"Contoso is fictional\.?\s*(?=All demo data)", "", t)
        t = re.sub(r"\s*\u00b7\s*Contoso is fictional\b\.?", "", t)
        t = re.sub(r"\bContoso is fictional\b\.?", "Sample data, illustrative", t)
        t = re.sub(r"\billustrative Contoso demo\b", "illustrative demo", t)
        t = re.sub(r"\bContoso,\s*a fictional global enterprise\b", short, t)
    t = re.sub(r"\bContoso(?=-)", re.sub(r"[^A-Za-z0-9]", "", short) or "Customer", t)
    return re.sub(r"\bContoso\b", short, t)


def rename_html(html, short, kind):
    """Text nodes and the readable attributes (aria-label, title, alt) of a Master slide, never class names or ids."""
    if kind == "contoso" or "Contoso" not in html:
        return html
    sh = html_escape(short)
    if kind == "real":
        html = re.sub(r"Featuring\s*(<span\b[^>]*>)\s*Contoso\s*(</span>)\s*,\s*a fictional global enterprise\.", r"Prepared for \g<1>" + sh.replace("\\", "\\\\") + r"\g<2>.", html)
    html = re.sub(r">([^<>]*\bContoso\b[^<>]*)<", lambda m: ">" + rename_text(m.group(1), sh, kind) + "<", html)
    return re.sub(r'\b(aria-label|title|alt)="([^"]*\bContoso\b[^"]*)"', lambda m: '%s="%s"' % (m.group(1), rename_text(m.group(2), sh, kind)), html)


def vendor_policy(spec):
    """Vendor ids kept off the Master slides and out of their talk tracks: excluded by name (the brief, the seller's avoid list), and
    any platform vendor not in play when the platforms in play are known."""
    cur = obj(spec.get("curation"))
    out = set()
    for v in arr(cur.get("excludeVendors")):
        s = str(v).strip().lower()
        k = VENDOR_IDS.get(s) or VENDOR_IDS.get(s.split()[0] if s else "") or next((vid for vid, ts in VENDOR_TERMS.items() if s and s in ts), None)
        if k:
            out.add(k)
    plats = " ".join(str(p).lower() for p in arr(cur.get("platforms")))
    if plats.strip():
        for vid in IN_PLAY_VENDORS:
            if not any(re.search(r"\b" + re.escape(t) + r"\b", plats) for t in VENDOR_TERMS.get(vid, (vid,))):
                out.add(vid)
    return out


def leak_terms(spec):
    """What may never be read on a Master slide or a scene of this run: internal-only capabilities, Contoso on another account, and
    the names of vendors kept out. [(label, compiled regex)]"""
    full, short, kind = account(spec)
    out = [("internal-only capability", INTERNAL_ONLY_RE)]
    if kind != "contoso":
        out.append(("Contoso on a %s run" % ("real-account" if kind == "real" else full), re.compile(r"\bContoso\b")))
    if kind == "real":
        out.append(("fictional-company framing on a real account", re.compile(r"\bfictional global enterprise\b|\b(?:is|a) fictional (?:global )?(?:enterprise|company)\b", re.I)))
    for vid in sorted(vendor_policy(spec)):
        names = VENDOR_NAMES.get(vid) or [vid.capitalize()]
        out.append(("%s (not in play)" % names[0], re.compile(r"\b(?:" + "|".join(re.escape(n) for n in names) + r")\b")))
    for p in CUSTOMER_FORBIDDEN:
        out.append(("internal wording", re.compile(p, re.I)))
    return out


def readable(html):
    """What a person can read on a slide: text nodes plus the alt, title and aria-label attributes; entities decoded."""
    import html as _h
    attrs = " ".join(m.group(2) for m in re.finditer(r'\b(aria-label|title|alt)="([^"]*)"', html))
    return _h.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html) + " " + attrs))


def slide_leaks(html, terms):
    t = readable(html)
    hits = []
    for label, rx in terms:
        m = rx.search(t)
        if m:
            hits.append("%s '%s' near \u2026%s\u2026" % (label, m.group(0), t[max(0, m.start() - 40):m.end() + 40].strip()))
    return hits


def vendor_names(ex):
    return sorted({n for v in ex for n in (["Azure Databricks"] if v == "databricks" else []) + VENDOR_NAMES.get(v, [])}, key=len, reverse=True)


def strip_names_text(t, names):
    """A vendor kept out leaves a sentence's lists: the list item that names it goes, the rest stays grammatical."""
    if not names or not isinstance(t, str):
        return t
    nm = r"(?:" + "|".join(re.escape(x) for x in names) + r")"
    item = r"(?:(?!\s(?:and|or)\s)[^,()\n])*?"
    t = re.sub(r"\s*\((?:including|such as|like|e\.g\.,?|for example,?)\s+[^()]*?\b" + nm + r"\b[^()]*\)", "", t)
    t = re.sub(r"\b" + nm + r"\s+(?:and|or)\s+", "", t)
    t = re.sub(r",?\s+(?:and|or)\s+" + nm + r"\b", "", t)
    t = re.sub(r",\s*" + item + r"\b" + nm + r"\b" + item + r"(?=[,)])", "", t)
    t = re.sub(r"(?<=\()\s*" + item + r"\b" + nm + r"\b" + item + r",\s*", "", t)
    t = re.sub(r"\b" + nm + r",\s*", "", t)
    t = re.sub(r",\s*" + nm + r"\b", "", t)
    t = re.sub(r"\s*\u00b7\s*" + nm + r"\b", "", t)
    return t


def scrub_vendors(o, ex, drop_items=False):
    """Kit and Learn text for a run that keeps vendors out: a chip naming one goes, a list item in a sentence goes, and (Learn) an
    article about one goes. Anything still naming one is reported by the checks where it shows."""
    names = vendor_names(ex)
    if not names:
        return o
    rx = re.compile(r"\b(?:" + "|".join(re.escape(x) for x in names) + r")\b")

    def s(x):
        if isinstance(x, dict):
            return {k: s(v) for k, v in x.items()}
        if isinstance(x, list):
            out = []
            for v in x:
                if isinstance(v, str) and len(v) <= 40 and rx.search(v):
                    continue
                if drop_items and isinstance(v, dict) and rx.search(str(v.get("title") or v.get("name") or "")):
                    continue
                out.append(s(v))
            return out
        if isinstance(x, str) and rx.search(x):
            return strip_names_text(x, names)
        return x
    return s(o)


def _unz(s):
    return zlib.decompress(base64.b64decode(s)).decode("utf-8")


def load_packs():
    def j(n):
        p = find_asset(n)
        if not p:
            raise SystemExit(f"assets/{n} is missing")
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    sp, mp, md, st, si = j("slides-pack.json"), j("meta-pack.json"), j("media-pack.json"), j("master-styles-and-pptx.json"), j("slide-index.json")
    return {"slides": json.loads(_unz(sp["data"])), "meta": json.loads(_unz(mp["meta"])), "tp": json.loads(_unz(mp["tpMap"])), "media": md, "styles": st,
            "index": {int(s["index"]): s for s in si.get("slides", [])}}


def excluded_ids(spec):
    return vendor_policy(spec)


def _snip(html, did):
    m = re.search(r'<div\b[^>]*\bdata-id="%s"[^>]*>.*?</div>' % re.escape(did), html, re.S)
    return m.group(0).lower() if m else ""


def tailor(n, spec):
    """One Master slide as this run shows it, computed once: tagged with its number, the account's name for the deck's Contoso
    framing, and the vendors kept out removed. Returns (html, removed shape ids)."""
    c = PK.setdefault("tailored", {})
    if n not in c:
        html = PK["slides"][n]
        html = re.sub(r'(<section\b[^>]*?)\bdata-i="\d+"', r'\1data-i="%d" data-ms="%d"' % (n, n), html, count=1)
        if 'data-ms="' not in html[:400]:
            html = html.replace("<section", '<section data-ms="%d"' % n, 1)
        full, short, kind = account(spec)
        html = rename_html(html, short, kind)
        c[n] = hide_vendors(html, n, PK["tp"], vendor_policy(spec))
    return c[n]


def hide_vendors(html, n, tp, ex):
    """Vendors kept out leave the Master artwork: shapes that belong only to them are removed (never core pillars), the row they sat
    in closes up, and their names leave the lists and labels on the slide."""
    hidden = set()
    if not ex:
        return html, hidden
    icons = {v.get("id"): [str(i) for i in arr(v.get("icons"))] for v in arr(tp.get("vendors")) if isinstance(v, dict)}
    st = obj(obj(tp.get("s")).get(str(n)))
    for u in arr(st.get("u")):
        vs = arr(u.get("v"))
        if not vs or not all(v in ex for v in vs):
            continue
        ids = [str(x) for x in arr(u.get("ids"))]
        if u.get("k") in ("hide", "pill") and ids:
            terms = tuple(t for v in vs for t in VENDOR_TERMS.get(v, (v,)))
            snip = " ".join(_snip(html, d) for d in ids)
            # a logo-only shape carries no name: its picture class says which vendor it is
            if not any(t in snip for t in terms) and not any(re.search(r"\b%s\b" % re.escape(i), snip) for v in vs for i in icons.get(v, [])):
                continue
            for d in ids:
                if any(k in _snip(html, d) for k in ("verb-build", "promise-build", "pillar-logo-build", "eyebrow", "title")):
                    continue
                hidden.add(d)
        elif u.get("k") == "gen" and ids and u.get("g") and u.get("tv"):
            did, gl, tv = ids[0], html_escape(str(u["g"])), str(u["tv"])
            html = re.sub(r'(<div\b[^>]*\bdata-id="%s"[^>]*>.*?</div>\s*</div>)' % re.escape(did), lambda m: re.sub(re.escape(tv), gl, m.group(1), flags=re.I), html, count=1, flags=re.S)
    for m in re.finditer(r'data-id="(\d+)"[^>]*data-n="((?:src|works)-[^"]+)"', html, re.I):
        did, dn = m.group(1), m.group(2).lower()
        if did not in hidden and any(t in dn for v in ex for t in VENDOR_TERMS.get(v, (v,))):
            hidden.add(did)
    names = [nm for v in sorted(ex) for nm in ["Azure " + x for x in VENDOR_NAMES.get(v, []) if v == "databricks"] + VENDOR_NAMES.get(v, [])]
    # a group named for the vendor ("p20-o19 Snowflake": a pill in the platform map's data row), or a logo labelled only with its name
    if names:
        nrx = r"(?:" + "|".join(re.escape(html_escape(x)) for x in sorted(set(names), key=len, reverse=True)) + r")"
        for m in re.finditer(r'<div class="s[^"]*" data-id="(\d+)" data-n="[^"]*?\s' + nrx + r'"', html):
            hidden.add(m.group(1))
        for m in re.finditer(r'<div class="s[^"]*" data-id="(\d+)"[^>]*\brole="img" aria-label="' + nrx + r'(?:\.\w+)?"', html):
            hidden.add(m.group(1))
    geo = {}
    for d in hidden:
        m = re.search(r'<div class="s[^"]*" data-id="%s" data-n="([^"]*)" style="([^"]*)"' % re.escape(d), html)
        if m:
            geo[d] = (m.group(1), m.group(2))
        html = _drop_shape(html, d)
    html = _reflow(html, arr(st.get("rows")), hidden)
    html = _pack_rows(html, geo, hidden)
    if 'data-n="works-with"' in html and not re.search(r'data-n="works-(?:logo|label)-', html):
        # every platform in the "works with your data in" strip is kept out: the strip's label goes too
        m = re.search(r'<div class="s[^"]*" data-id="(\d+)" data-n="works-with"', html)
        if m:
            hidden.add(m.group(1))
            html = _drop_shape(html, m.group(1))
    html, gone = strip_named(html, names)
    return html, hidden | gone


def _px(style, k):
    m = re.search(r"(?:^|;)\s*%s:(-?[\d.]+)px" % k, style)
    return float(m.group(1)) if m else None


def _pack_rows(html, geo, hidden):
    """A row of pills that lost some (same name prefix, top and height) closes up around its original centre."""
    done = set()
    for d, (dn, style) in geo.items():
        top, hgt = _px(style, "top"), _px(style, "height")
        pre = re.match(r"^([A-Za-z0-9]+-[A-Za-z]+)", dn or "")
        if top is None or hgt is None or not pre or (pre.group(1), top, hgt) in done:
            continue
        done.add((pre.group(1), top, hgt))
        row_rx = re.compile(r'(<div class="s[^"]*" data-id="(\d+)" data-n="%s\d+[^"]*" style=")([^"]*)"' % re.escape(pre.group(1)))
        sibs = [(m.group(2), m.group(3)) for m in row_rx.finditer(html) if _px(m.group(3), "top") == top and _px(m.group(3), "height") == hgt]
        lost = [g for k, g in geo.items() if re.match(re.escape(pre.group(1)) + r"\d", g[0] or "") and _px(g[1], "top") == top and _px(g[1], "height") == hgt]
        if not sibs or not lost:
            continue
        allr = sorted([(_px(s, "left"), _px(s, "width")) for _, s in sibs] + [(_px(s, "left"), _px(s, "width")) for _, s in lost])
        if any(x is None or w is None for x, w in allr):
            continue
        gaps = sorted(allr[i + 1][0] - (allr[i][0] + allr[i][1]) for i in range(len(allr) - 1)) or [0]
        gap = max(0.0, gaps[len(gaps) // 2])
        centre = (allr[0][0] + allr[-1][0] + allr[-1][1]) / 2.0
        keep = sorted(((sid, s) for sid, s in sibs), key=lambda x: _px(x[1], "left"))
        width = sum(_px(s, "width") for _, s in keep) + gap * (len(keep) - 1)
        x = centre - width / 2.0
        for sid, s in keep:
            ns = re.sub(r"(^|;)\s*left:-?[\d.]+px", lambda m: m.group(1) + "left:%spx" % ("%.2f" % x).rstrip("0").rstrip("."), s, count=1)
            html = re.sub(r'(<div class="s[^"]*" data-id="%s" data-n="[^"]*" style=")%s"' % (re.escape(sid), re.escape(s)), lambda m: m.group(1) + ns + '"', html, count=1)
            x += _px(s, "width") + gap
    return html


def _span(html, i):
    """End of the balanced <div> element that opens at i."""
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[i:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            return i + m.end()
    return len(html)


def _drop_shape(html, did):
    m = re.search(r'<div\b[^>]*\bdata-id="%s"' % re.escape(str(did)), html)
    return html[:m.start()] + html[_span(html, m.start()):] if m else html


def _enclosing(html, pos, opener):
    best = None
    for m in re.finditer(opener, html[:pos]):
        e = _span(html, m.start())
        if e > pos:
            best = (m.start(), e)
    return best


def _reflow(html, rows, hidden):
    """Close the gaps a removed logo leaves in a left-aligned row (the 'works with your data in' strip)."""
    for r in rows:
        if not isinstance(r, dict) or r.get("d") != "h" or r.get("al", "l") != "l":
            continue
        items = [i for i in arr(r.get("items")) if isinstance(i, dict)]
        if not any(set(map(str, arr(i.get("ids")))) & hidden for i in items):
            continue
        cur, gap = float(r.get("L") or 0), float(r.get("gap") or 0)
        for it in items:
            ids = [str(x) for x in arr(it.get("ids"))]
            if all(d in hidden for d in ids):
                continue
            dx = cur - float(it.get("x") or 0)
            if abs(dx) > 0.05:
                for d in ids:
                    html = re.sub(r'(<div\b[^>]*\bdata-id="%s"[^>]*?style="[^"]*?\bleft:)(-?[\d.]+)px' % re.escape(d),
                                  lambda m: m.group(1) + ("%.2f" % (float(m.group(2)) + dx)).rstrip("0").rstrip(".") + "px", html, count=1)
            cur += float(it.get("w") or 0) + gap
    return html


def strip_named(html, names):
    """Names kept off a slide: dropped from the lists they sit in; a label that is only the name leaves with its paragraph or its
    shape. A name inside a sentence stays (the render check reports it). Returns (html, removed shape ids)."""
    if not names:
        return html, set()
    nm = r"(?:" + "|".join(re.escape(x) for x in sorted(set(names), key=len, reverse=True)) + r")"
    rx = re.compile(r"\b" + nm + r"(?:['\u2019]s)?\b")
    removed = set()
    pos = 0
    for _ in range(200):
        hit = None
        for t in re.finditer(r">([^<>]*)<", html[pos:]):
            if rx.search(t.group(1)):
                hit = t
                break
        if not hit:
            break
        s1, e1 = pos + hit.start(1), pos + hit.end(1)
        txt = hit.group(1)
        new = txt
        if "\u00b7" in new:
            segs = re.split(r"(\s*\u00b7\s*)", new)
            keep = [s for s in segs[::2] if s.strip() and not rx.search(s)]
            sep = next((s for s in segs[1::2]), " \u00b7 ")
            new = sep.join(keep)
        if rx.search(new):
            new = re.sub(r",\s*" + nm + r"\b(?=[^,.]*\band\b)", "", new)
            new = re.sub(r",\s*" + nm + r"\b", "", new)
            new = re.sub(r"\b" + nm + r",\s*", "", new)
            new = re.sub(r"\s+(?:and|or)\s+" + nm + r"\b", "", new)
            new = re.sub(r"\b" + nm + r"\s+(?:and|or)\s+", "", new)
        if new != txt and new.strip() and not rx.search(new) and re.search(r"[A-Za-z0-9]", new):
            html = html[:s1] + new + html[e1:]
            pos = s1
            continue
        para = _enclosing(html, s1, r'<div class="p\b[^"]*"')
        shape = _enclosing(html, s1, r'<div class="s\b[^"]*" data-id="\d+"')
        stext = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html[shape[0]:shape[1]])).strip() if shape else txt
        ptext = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html[para[0]:para[1]])).strip() if para else txt
        if not shape or (len(stext) > 48 and len(ptext) > 48) or re.search(r'data-n="[^"]*(?:title|eyebrow|kicker|headline)', html[shape[0]:shape[0] + 200], re.I):
            # a sentence or a headline that needs the name stays as written: the render check reports it (never a silent rewrite)
            pos = e1
            continue
        rest = re.sub(r"<[^>]+>", "", html[shape[0]:para[0]] + html[para[1]:shape[1]]) if para else ""
        if len(stext) > 48 and para and rest.strip():
            # one short item (a bullet or a status pill line) in a longer shape
            html = html[:para[0]] + html[para[1]:]
            pos = para[0]
        else:
            # a label or a pill about the vendor: the whole shape goes
            removed.add(re.match(r'<div class="s\b[^"]*" data-id="(\d+)"', html[shape[0]:]).group(1))
            html = html[:shape[0]] + html[shape[1]:]
            pos = shape[0]
    return html, removed


def html_escape(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def slide_section(n):
    if n in INTERNAL_SLIDES:
        return None
    s = obj(PK["index"].get(n))
    a, sec = s.get("act"), str(s.get("section") or "")
    if isinstance(a, int) and 1 <= a <= 7:
        return "act%d" % a
    if a == 0 or sec.startswith("Opening"):
        return "opening"
    if "Autopilots" in sec or "FinOps" in sec or n in range(251, 264):
        return "act7"
    if "GitHub" in sec:
        return "act3"
    if "Copilot Studio" in sec or "Technical architecture" in sec:
        return "act1"
    if "Fabric-led" in sec:
        return "act2"
    return "close"


def _strip_phrases(t, ex):
    for v in ex:
        for term in VENDOR_TERMS.get(v, (v,)):
            w = re.escape(term)
            t = re.sub(r",\s*%s\b(?=[^,.]*\band\b)" % w, "", t, flags=re.I)
            t = re.sub(r",\s*%s\b" % w, "", t, flags=re.I)
            t = re.sub(r"\b%s,\s*" % w, "", t, flags=re.I)
            t = re.sub(r"\s+(?:and|or)\s+%s\b" % w, "", t, flags=re.I)
            t = re.sub(r"\b%s\s+(?:and|or)\s+" % w, "", t, flags=re.I)
    t = re.sub(r"\s*\((?:[^()]*\b(?:preview|GA|generally available|frontier|coming soon)\b[^()]*)\)", "", t, flags=re.I)
    t = re.sub(r",\s*(?:still |now |currently )?(?:in (?:public )?preview|generally available|now GA)\s*,", ",", t, flags=re.I)
    t = re.sub(r",\s*(?:still |now |currently )?(?:in (?:public )?preview|generally available)(?=[.;])", "", t, flags=re.I)
    return t


def clean_talk(text, customer, ex):
    """Master notes, spoken by a peer: no status words, absent vendors, internal reframes or commercial terms. A dropped
    sentence hands its [Click n] marker to the next one, so the clicks still line up with the slide."""
    t = str(text or "").replace("\r", "")
    if isinstance(customer, tuple):
        t = rename_text(t, customer[1], customer[2])
    elif customer and not customer.lower().startswith("contoso"):
        t = re.sub(r"\bContoso\b", customer, t)
    t = _strip_phrases(t, ex)
    t = re.sub(r"\bour solution engineers?\b", "our team", t, flags=re.I)
    t = re.sub(r"\bsolution engineers?\b", "the technical team", t, flags=re.I)
    t = re.sub(r"\b(?:account executives?|solution specialists?|specialists?)\b", "the account team", t, flags=re.I)
    bad = [(p, re.I) for p in BANNED_TALK] + [(p, fl) for p, fl in STATUS_PATTERNS] + [(p, re.I) for p in COMPETITORS + COMMERCIAL] + \
          [(p, fl) for p, fl in PRIVATE_PATTERNS] + [(r"\bPrimer\b", 0), (r"\binternal\b", re.I), (INTERNAL_ONLY_RE.pattern, 0)] + \
          [(r"\b" + re.escape(term) + r"\b", re.I) for v in ex for term in VENDOR_TERMS.get(v, (v,))]
    out, carry = [], ""
    for para in t.split("\n"):
        keep = []
        for x in [x for x in re.split(r"(?<=[.!?])\s+", para.strip()) if x]:
            if any(re.search(p, x, flags=fl) for p, fl in bad):
                carry += " ".join(re.findall(r"\[Click \d+\]", x)) + " "
                continue
            if carry.strip():
                x = carry.strip() + " " + re.sub(r"^\s*\[Click \d+\]\s*", "", x) if not re.match(r"^\s*\[Click", x) else x
                carry = ""
            keep.append(x)
        if keep:
            out.append(" ".join(keep))
    if carry.strip():
        out.append(carry.strip().split()[0] + " " + carry.strip().split()[1] + " Next build.")
    return "\n".join(out).strip()


NOTE_HEADS = ("SAY", "TALK TRACK", "FOR BUSINESS ROLES", "FOR TECHNICAL ROLES", "TIP", "IF THEY ASK", "WATCH-OUTS", "SOURCES", "NOVEMBER 2026 UPDATE")


def note_blocks(n):
    """Master notes come in blocks (SAY, FOR BUSINESS ROLES, FOR TECHNICAL ROLES, TIP, IF THEY ASK, WATCH-OUTS, SOURCES)."""
    blocks, cur = {}, "SAY"
    for line in str(n or "").replace("\r", "").split("\n"):
        s = line.strip()
        if s.startswith("\u23f1"):
            continue
        if s in NOTE_HEADS:
            cur = "SAY" if s == "TALK TRACK" else s
            continue
        blocks.setdefault(cur, []).append(line)
    return {k: "\n".join(v).strip() for k, v in blocks.items()}


def master_talk(ms, idx, customer, ex):
    b = note_blocks(ms.get("n") or "")
    say = clean_talk(b.get("SAY") or idx.get("notesSummary") or "", customer, ex)
    d = {"say": say}
    if b.get("TIP"):
        d["tip"] = clean_talk(b["TIP"], customer, ex).split("\n")[0]
    biz, tech = clean_talk(b.get("FOR BUSINESS ROLES", ""), customer, ex), clean_talk(b.get("FOR TECHNICAL ROLES", ""), customer, ex)
    if biz or tech:
        d["p"] = {"biz": {"f": "The new experience", "say": say, "pos": biz.replace("\n", " ")}, "tech": {"f": "The trusted flow", "say": say, "pos": tech.replace("\n", " ")}}
    ia = clean_talk(b.get("IF THEY ASK", ""), customer, ex)
    if ia:
        qs = []
        for line in ia.split("\n"):
            m = re.match(r"^\s*[\"\u201c]?(.+?\?)[\"\u201d]?\s+(.+)$", line)
            if m:
                qs.append({"q": m.group(1), "a": m.group(2)})
        if qs:
            d["ifAsked"] = qs[:3]
    return d


def master_groups(meta_s):
    st, h = arr(meta_s.get("st")), arr(meta_s.get("h"))
    k, n0 = 0, 0
    while k < len(st) and obj(st[k]).get("a"):
        k += 1
    clicks = 0
    while k < len(st):
        clicks += 1
        k += 1
        while k < len(st) and obj(st[k]).get("a"):
            k += 1
    return clicks


def cw_prepare(spec, info, warns):
    """Defaults for curated scenes, Master talk tracks from the Master notes, the library of customer-safe Master slides, team tags
    and realistic run durations."""
    meta, wt = spec.setdefault("meta", {}), spec.setdefault("walkthrough", {})
    customer, ex = account(spec), vendor_policy(spec)
    terms = leak_terms(spec)
    scenes = [s for s in arr(wt.get("scenes")) if isinstance(s, dict)]
    have = {}
    for sc in scenes:
        pre = sc.get("preset")
        sec = sc.get("section") or ("act%d" % as_int(sc.get("act")) if as_int(sc.get("act")) in range(1, 8) else ("close" if sc.get("chapter") in ("after", "close", "horizon") else "opening"))
        sc["section"] = sec
        sc.setdefault("area", SECTION_AREA.get(sec, "open"))
        sc.setdefault("chapter", "week" if sec.startswith("act") else ("close" if sec == "close" else "opening"))
        if pre == "master":
            n = as_int(sc.get("slide"), -1)
            have[n] = sc
            ms = obj(PK["meta"]["s"][n]) if 0 <= n < len(PK["meta"]["s"]) else {}
            idx = obj(PK["index"].get(n))
            sc["title"] = rename_text(sc.get("title") or idx.get("title") or ms.get("t") or "Master slide", customer[1], customer[2])
            mt = master_talk(ms, idx, customer, ex)
            body = sc.get("say") or mt["say"]
            sc["say"] = " ".join(x for x in (sc.get("sayLead"), body, sc.get("sayTail")) if x).strip()
            for k in ("tip", "ifAsked"):
                if mt.get(k) and not sc.get(k):
                    sc[k] = mt[k]
            if mt.get("p") and not sc.get("p"):
                sc["p"] = mt["p"]
                for d in sc["p"].values():
                    d["say"] = sc["say"]
            if not sc.get("kp"):
                sc["kp"] = [clean_talk(x, customer, ex) for x in arr(ms.get("kp") or idx.get("keyPoints"))][:4]
                sc["kp"] = [x for x in sc["kp"] if x]
            if not sc.get("dq"):
                sc["dq"] = [x for x in (clean_talk(y, customer, ex) for y in arr(ms.get("dq") or idx.get("discoveryQuestions"))) if x][:2]
            sc.setdefault("secs", as_int(idx.get("seconds"), 60) or 60)
            sc.setdefault("caption", "")
            nc = master_groups(ms)
            sc["clickAuto"] = [f"Click {k + 1} \u2192 build {k + 1} of {nc}" for k in range(nc)] or ["No clicks: the slide builds itself."]
        else:
            tmpl = obj(obj(KIT.get("storyScenes")).get(pre))
            if tmpl:
                filled = _fill(copy.deepcopy(tmpl), story_tokens(spec))
                for k in ("title", "say", "kp", "dq", "caption", "p", "tip", "ifAsked", "leadIn"):
                    if k in filled and not sc.get(k):
                        sc[k] = filled[k]
            if sc.get("sayLead") or sc.get("sayTail"):
                sc["say"] = " ".join(x for x in (sc.get("sayLead"), sc.get("say"), sc.get("sayTail")) if x).strip()
                for r, d in obj(sc.get("p")).items():
                    if isinstance(d, dict) and d.get("say"):
                        d["say"] = " ".join(x for x in (sc.get("sayLead"), d["say"], sc.get("sayTail")) if x).strip()
            sc.setdefault("caption", sc.get("title", ""))
        sc.pop("sayLead", None)
        sc.pop("sayTail", None)
    # the library: every customer-safe Master slide the run doesn't play, available in Organize Run. A slide that would still show
    # something this run keeps out (another company's name, a vendor not in play) stays out of the library.
    added, held = 0, []
    for n in sorted(PK["index"]):
        if n in have or n in INTERNAL_SLIDES or n in REFERENCE_SLIDES:
            continue
        s = PK["index"][n]
        if s.get("internal") or (s.get("hidden") and slide_section(n) != "act2") or slide_forbidden(PK["slides"][n]):
            continue
        sec = slide_section(n)
        if not sec:
            continue
        if slide_leaks(tailor(n, spec)[0], terms):
            held.append(n)
            continue
        ms = obj(PK["meta"]["s"][n])
        sc = {"id": "m%03d" % n, "preset": "master", "slide": n, "section": sec, "area": SECTION_AREA.get(sec, "open"), "lib": True,
              "chapter": "week" if sec.startswith("act") else ("close" if sec == "close" else "opening"), "title": rename_text(s.get("title") or "Master slide", customer[1], customer[2]),
              "secs": as_int(s.get("seconds"), 60) or 60, "caption": "", "say": master_talk(ms, s, customer, ex)["say"],
              "kp": [x for x in (clean_talk(y, customer, ex) for y in arr(s.get("keyPoints"))) if x][:4], "dq": [x for x in (clean_talk(y, customer, ex) for y in arr(s.get("discoveryQuestions"))) if x][:2]}
        if sec.startswith("act"):
            sc["act"] = int(sec[3:])
        nc = master_groups(ms)
        sc["clickAuto"] = [f"Click {k + 1} \u2192 build {k + 1} of {nc}" for k in range(nc)] or ["No clicks: the slide builds itself."]
        scenes.append(sc)
        added += 1
    wt["scenes"] = scenes
    if added:
        info.append(f"added {added} customer-safe Master slides to the Organize Run library (not in any run)")
    if held:
        info.append("kept %d Master slide(s) out of the library: they name a company or vendor this run keeps out (slides %s)" % (
            len(held), ", ".join(str(n + 1) for n in held[:12]) + (" \u2026" if len(held) > 12 else "")))
    # team function tags on every person
    for c in arr(meta.get("cast")):
        if isinstance(c, dict):
            t = c.get("team") or c.get("orgTag")
            if t not in TEAM_TAGS:
                c["team"] = {"user": "Business", "second": "Data", "builder": "Engineering", "data": "Data", "admin": "Security", "security": "Security", "quality": "Quality & Risk", "sponsor": "Executive"}.get(c.get("kind"), "Business")
                warns.append(f"cast: '{c.get('name')}' had no team tag; set to {c['team']} (use {', '.join(TEAM_TAGS)})")
    # realistic durations: a multi-step agent run takes tens of seconds, never two
    base = as_int(meta.get("runSeconds"), 44) or 44
    meta["runSeconds"] = base
    for n, a in obj(obj(spec.get("experience")).get("acts")).items():
        for p in arr(obj(a).get("panes")):
            for t in arr(obj(p).get("turns")):
                if not isinstance(t, dict) or t.get("who") != "agent":
                    continue
                calls = [c for c in arr(t.get("tools")) if obj(c).get("tool")]
                multi = len(calls) > 1 or len(arr(t.get("working"))) > 1
                r = t.get("run")
                if not isinstance(r, dict) or not calls:
                    continue
                secs = r.get("secs")
                if multi and (secs is None or as_int(secs) < 15):
                    if secs is not None:
                        warns.append(f"duration: act {n} pane {p.get('key')}: a multi-step run said {secs} seconds; shown as about {base} (spec runSeconds)")
                    r["secs"] = base + (len(calls) - 4) * 3 if len(calls) >= 2 else base
                elif not multi and (secs is None or as_int(secs) < 8):
                    r["secs"] = max(8, round(base * 0.42))
    return spec


def ms_payload(spec):
    """The Master slides the scenes use: the run's slides ready to mount, the Organize Run library compressed, every picture once
    (a token map), their build data, and the slide CSS scoped to .msl."""
    terms = leak_terms(spec)
    wt = obj(spec.get("walkthrough"))
    in_run = set()
    for ids in obj(wt.get("runs")).values():
        in_run |= set(arr(ids))
    run_h, lib_h, meta, used, toks, leaks = {}, {}, {}, set(), set(), []
    for sc in arr(wt.get("scenes")):
        if not isinstance(sc, dict) or sc.get("preset") != "master":
            continue
        n = as_int(sc.get("slide"), -1)
        if str(n) in meta or not (0 <= n < len(PK["slides"])) or n in INTERNAL_SLIDES:
            continue
        html, hid = tailor(n, spec)
        for h in slide_leaks(html, terms):
            leaks.append("Master slide %d (scene %s%s): %s" % (n + 1, sc.get("id"), ", in a run" if sc.get("id") in in_run else "", h))
        html = re.sub(r'(<div class="s" data-id="\d+" data-n="[^"]*" style="left:1164\.5px;top:678\.7px;width:57\.6px;height:24px")(><div class="tx[^"]*"[^>]*><div class="p[^"]*"[^>]*>\d{1,3}</div>)', r'\1 data-pg="1"\2', html)
        ms = obj(PK["meta"]["s"][n])
        h = sorted(set(str(x) for x in arr(ms.get("h"))) | hid)
        st = [dict(s, fx=[f for f in arr(obj(s).get("fx")) if str(f[0]) not in hid]) for s in arr(ms.get("st"))]
        meta[str(n)] = {"st": st, "h": h}
        used |= set(re.findall(r"\b(i\d+)\b", html))
        toks |= set(re.findall(r"__M(\d+)__", html))
        (run_h if sc.get("id") in in_run else lib_h)[str(n)] = html
    media = PK["media"]
    tok = re.compile(r"__M(\d+)__")
    img = "\n".join(l for l in PK["styles"]["imgCss"].splitlines() if l.strip() and (not re.match(r"^\.(i\d+)\{", l.strip()) or re.match(r"^\.(i\d+)\{", l.strip()).group(1) in used))
    css = PK["styles"]["slideCss"]
    css = re.sub(r"#stage\{[^}]*\}", "", css).replace("#stage .slide.on", ".msl .slide.on").replace("#stage ", ".msl ")
    css = css + "\n.msl [data-pg]{display:none!important}\n" + tok.sub(lambda m: media.get("m" + m.group(1), ""), img) + "\n" + PK["styles"].get("tpCss", ".tpx{display:none!important}")
    J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    lib = base64.b64encode(zlib.compress(json.dumps(lib_h, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)).decode("ascii") if lib_h else ""
    sc3 = PK["styles"].get("sc3Js", "").replace("</script", "<\\/script")
    block = ('<script id="ta-ms-run" type="application/json">' + J(run_h) + '</script>\n<script id="ta-ms-lib" type="text/plain">' + lib + '</script>\n' +
             '<script id="ta-ms-media" type="application/json">' + J({"m" + k: media.get("m" + k, "") for k in sorted(toks, key=int)}) + '</script>\n' +
             '<script id="ta-ms-meta" type="application/json">' + J(meta) + "</script>\n" + ("<script>" + sc3 + "</script>" if sc3 else ""))
    if tok.search(css):
        raise SystemExit("unresolved Master media token in the slide CSS")
    missing = [k for k in toks if not media.get("m" + k)]
    if missing:
        raise SystemExit("Master media missing from media-pack.json: " + ", ".join(missing[:5]))
    return block, css, len(meta), leaks


def self_check(html, name):
    issues = []
    for pat in EXTERNAL_PATTERNS:
        if re.search(pat, html, flags=re.I):
            issues.append(f"{name}: external dependency pattern found ({pat})")
    if PLACEHOLDER in html or "/*__TA_MS_CSS__*/" in html or "<!--__TA_MS__-->" in html:
        issues.append(f"{name}: unresolved placeholder")
    if re.search(r"\{rubric\.[a-z]+\}", html):
        issues.append(f"{name}: unresolved rubric token")
    issues += find_all(PRIVATE_PATTERNS, html, f"{name}: private material")
    return issues


SLIDE_FORBIDDEN = re.compile(r"Commercial|\bMSX\b|Propensity|Go Big|AI Flex|Surround|Microsoft Confidential|\bcompete\b|seller", re.I)


def slide_forbidden(html):
    """Internal wording or an internal-only capability anywhere on the slide (text or markup)."""
    return bool(SLIDE_FORBIDDEN.search(html) or INTERNAL_ONLY_RE.search(html))


def learn_payload(ex=None):
    L = obj(KIT.get("learn"))
    cat = scrub_vendors(obj(L.get("catalog")), ex or set(), drop_items=True)
    js = str(L.get("js") or "").replace("</script", "<\\/script")
    data = json.dumps(cat, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return ('<script id="ta-learn" type="application/json">' + data + "</script>\n<script>" + js + "</script>"), str(L.get("css") or ""), bool(cat.get("sections"))


def strip_pres(html):
    for a, b in (("<!--PRES-->", "<!--/PRES-->"), ("/*<PRES>*/", "/*</PRES>*/")):
        out, i = [], 0
        while True:
            j = html.find(a, i)
            if j < 0:
                out.append(html[i:])
                break
            k = html.find(b, j + len(a))
            if k < 0:
                out.append(html[i:])
                break
            out.append(html[i:j])
            i = k + len(b)
        html = "".join(out)
    return html


CUSTOMER_SCENE_KEYS = ["id", "preset", "act", "tab", "topic", "chapter", "title", "area", "secs", "caption", "builds", "slide", "section", "focus", "before", "now", "nowLabel", "when", "owns", "steps", "stepNotes"]


def customer_spec(spec, kit_pub):
    wt = obj(spec.get("walkthrough"))
    scenes = []
    for sc in arr(wt.get("scenes")):
        d = {k: sc[k] for k in CUSTOMER_SCENE_KEYS if k in sc}
        if isinstance(d.get("builds"), list):
            d["builds"] = [{k: b[k] for k in ("label", "kind", "beat", "beats", "items", "steps") if k in b} for b in d["builds"]]
        scenes.append(d)
    runs = obj(wt.get("runs"))
    dflt = arr(runs.get("customer")) or arr(runs.get("biz")) or [s["id"] for s in scenes if not s.get("lib")]
    full = arr(runs.get("tech")) or dflt
    kit = {k: v for k, v in kit_pub.items() if k not in ("roles", "runs", "positioning", "presets", "storyScenes")}
    foc = obj(wt.get("focus"))
    keep = set(dflt) | set(full)
    scenes = [s for s in scenes if s.get("id") in keep]
    out = {"edition": "customer", "meta": meta_public(spec.get("meta")), "walkthrough": {"scenes": scenes, "focus": {"sections": obj(foc.get("sections")), "focusAreas": arr(foc.get("focusAreas")), "minutes": obj(foc.get("minutes"))},
                                                                                      "runs": {"default": dflt, "full": full}}, "kit": kit}
    out.update(demo_payload(spec))
    return out


def check_cw(spec, errs, warns):
    meta, wt = obj(spec.get("meta")), obj(spec.get("walkthrough"))
    for k in ("customer", "slug"):
        if not meta.get(k):
            errs.append(f"meta.{k} is required")
    if not obj(meta.get("persona")).get("name"):
        errs.append("meta.persona.name is required")
    scenes = [s for s in arr(wt.get("scenes")) if isinstance(s, dict)]
    if len(scenes) < 5:
        errs.append(f"walkthrough.scenes needs 5 or more scenes (has {len(scenes)})")
    seen = set()
    for sc in scenes:
        i = sc.get("id") or "?"
        if i in seen:
            errs.append(f"walkthrough scene id '{i}' is duplicated")
        seen.add(i)
        pre = sc.get("preset")
        if pre not in PRESETS:
            errs.append(f"walkthrough scene '{i}' has unknown preset '{pre}'")
        if pre == "master":
            n = as_int(sc.get("slide"), -1)
            if n in INTERNAL_SLIDES:
                errs.append(f"walkthrough scene '{i}': Master slide {n} is internal (compete, positioning or seller prep) and never enters a walkthrough")
            elif 0 <= n < len(PK["slides"]) and (slide_forbidden(PK["slides"][n]) or obj(PK["index"].get(n)).get("internal")):
                errs.append(f"walkthrough scene '{i}': Master slide {n} carries internal wording and stays out of customer walkthroughs")
            elif not (0 <= n < len(PK["slides"])):
                errs.append(f"walkthrough scene '{i}': Master slide {n} does not exist (0 to {len(PK['slides']) - 1})")
        if pre in ("act", "act-exec") and as_int(sc.get("act")) not in range(1, 8):
            errs.append(f"walkthrough scene '{i}' (preset {pre}) needs act 1 to 7")
        if not sc.get("title"):
            errs.append(f"walkthrough scene '{i}' is missing a title")
        nb = len(scene_builds(sc, spec))
        for t in [sc.get("say") or ""] + [str(obj(v).get("say") or "") for v in obj(sc.get("p")).values()]:
            for m in re.findall(r"\[Click (\d+)\]", str(t)):
                if int(m) > nb:
                    errs.append(f"walkthrough scene '{i}' references [Click {m}] but the scene has {nb} build(s)")
        for pat in BANNED_TALK:
            if re.search(pat, str(sc.get("say") or ""), re.I):
                errs.append(f"walkthrough scene '{i}': a stiff internal line in the talk track ('{pat}'); say it the way you would to a peer")
    runs = obj(wt.get("runs"))
    ids = {s.get("id") for s in scenes}
    if not arr(runs.get("biz")):
        errs.append("walkthrough.runs.biz is required: the curated run in the storyboard order")
    for r, lst in runs.items():
        for x in arr(lst):
            if x not in ids:
                errs.append(f"walkthrough.runs.{r} references unknown scene '{x}'")
    foc = obj(wt.get("focus"))
    if not obj(foc.get("sections")):
        warns.append("walkthrough.focus is missing: the presenter view can't show the focus or the section budgets (run tacw_curate.py)")
    for c in arr(meta.get("cast")):
        if obj(c).get("team") not in TEAM_TAGS:
            warns.append(f"cast: '{obj(c).get('name')}' needs a team tag ({', '.join(TEAM_TAGS)})")
    for k in ("fabric", "plugin"):
        used = {s.get("preset") for s in scenes if not s.get("lib")}
        need = {"fabric": {"fabric-report", "fabric-model", "fabric-ontology", "onelake", "fabric-agent"}, "plugin": {"bplugin"}}[k]
        if used & need and not obj(spec.get(k)):
            errs.append(f"{k} is required: the run plays {', '.join(sorted(used & need))}")
    check_use_case(spec, errs, warns)
    return scenes


_STOP = set("a an the as of for and or to in on at by with from is are be it its this that these those which whether each every their your our "
            "my me we you they them decide decides deciding today daily needs need ready".split())


def _words(t):
    ws = {w for w in re.findall(r"[a-z][a-z-]{2,}", str(t).lower()) if w not in _STOP}
    return ws | {w[:-1] for w in ws if w.endswith("s") and not w.endswith("ss")}


def check_use_case(spec, errs, warns):
    """The walkthrough tells the use case the seller approved (meta.useCase, written by tacw_curate.py from the brief's
    selectedUseCase): the decision, the question the person asks, the records and the proof stay on it. An industry story the use
    case replaced may not come back, a sample model is never called certified, and the agent keeps a real name."""
    meta = obj(spec.get("meta"))
    uc = obj(meta.get("useCase"))
    ag = obj(meta.get("agent"))
    for k in ("name", "short"):
        v = str(ag.get(k) or "").strip()
        if v and re.fullmatch(r"(?:(?:As|The|A|An|Of|For|And|To|In|On|By|With)\s+)+Agent", v):
            errs.append(f"meta.agent.{k} is '{v}': name the agent after what it does (for example the use case title), not a filler word")
    story = obj(spec.get("story"))
    a2 = obj(obj(obj(spec.get("experience")).get("acts")).get("2"))
    ask = next((str(t.get("text") or "") for p in arr(a2.get("panes")) if obj(p).get("key") == "main" for t in arr(obj(p).get("turns")) if obj(t).get("who") == "user"), "")
    cb = text_of({"content": demo_payload(spec)})
    endorsed = str(obj(obj(spec.get("fabric")).get("model")).get("endorsement") or "").lower() == "certified"
    if not endorsed:
        m = re.search(r"(?im)^certified$|\bcertified\b(?=(?:\s+[\w'&-]+){0,6}?\s+(?:semantic|models?|reports?|measures?|numbers?|kpis?|data|datasets?|definitions?)\b)", cb)
        if m:
            errs.append(f"'certified' on screen (near \u2026{cb[max(0, m.start() - 50):m.end() + 50].strip()}\u2026): the Power BI model is sample data, not "
                        "certified; set fabric.model.endorsement to Certified only when the brief says the customer's model is")
    if not uc:
        warns.append("meta.useCase is missing: the render can't confirm the walkthrough follows the approved use case (rerun tacw_curate.py --spec-from-brief)")
        return
    item = str(uc.get("item") or "").strip()
    heads = {w for w in _words(item)} or _words(uc.get("decision"))
    for where, txt in (("story.question", story.get("question")), ("story.decision.request", obj(story.get("decision")).get("request")), ("the Act 2 ask in Microsoft 365 Copilot", ask)):
        txt = str(txt or "")
        if txt and heads and not (_words(txt) & heads):
            errs.append(f"{where} ('{txt[:90]}') drifted from the approved use case '{uc.get('title')}' (decision: '{str(uc.get('decision'))[:90]}'). "
                        f"Keep the question, the records and the proof on the {item or 'approved decision'}, or update meta.useCase after the seller approves the change")
    for w in arr(uc.get("offTopic")):
        m = re.search(r"\b" + re.escape(str(w)) + r"s?\b", cb, re.I)
        if m:
            errs.append(f"the replaced industry story is back on screen ('{m.group(0)}' near \u2026{cb[max(0, m.start() - 50):m.end() + 40]}\u2026): "
                        f"the use case is '{uc.get('title')}'")
            break
    if str(uc.get("mode") or "") == "draft":
        m = re.search(r"\b(?:is recorded in|Wrote the decision|writes to \S+, only after)\b", cb)
        if m:
            errs.append(f"the approved use case is draft-only (the agent drafts, {uc.get('signOff') or 'a person'} signs off, no writes), but the walkthrough shows a write: '{m.group(0)}'")


# ---------------------------------------------------------------------------
# Voice-over: the narration both editions carry (Ava or Andrew, Microsoft's natural neural voices; the experience is shared with
# the 3D experience, see references/voice-and-speaker-coach.md). Keys are <scene id>|<lens>|<build position>: 0 is the scene as
# it opens, k the scene after click k. The text is the talk track the presenter sees (the lens's own talk track, else the
# scene's), split on its [Click n] markers exactly like the presenter view; clicks past the last build fold into the last build.
# Each part carries its cue for the speaker coach's "Then click": the build that follows it, in the words of the cockpit's "Next
# click" (never a bare "Build n"). Narration is spoken
# to the room, so presenter coaching and anything a customer may not read is dropped.
# ---------------------------------------------------------------------------
VOICE_LENSES = ("biz", "tech")
VOICE_COACH = [r"^\(?\s*(?:tip|note|presenter|pause|beat|wait)\b", r"^(?:point|gesture) (?:at|to)\b", r"^ask the room\b", r"^(?:hover|scroll|zoom in)\b",
               r"^click (?:on|the|to)\b", r"^(?:show|walk|let) (?:them|the room)\b", r"\bif they ask\b", r"\btalk track\b", r"\bin (?:the|your) notes\b"]
VOICE_CHOICES = ("ava", "andrew", "both", "none")
# every recording block (v1 ta-voice-clips and v2 ta-voice-clips-<voice>): base64 audio is not wording
_CLIPS_FALLBACK_RE = re.compile(r'\n?<script type="application/json" id="ta-voice-clips(?:-[a-z0-9]+)?">.*?</script>', re.S)


def _voice_mod():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        import tacw_voice
        return tacw_voice
    except Exception:
        return None


def voice_unsafe(sentence, customer):
    """Why a sentence may not be spoken to a customer (None when it may)."""
    for p in VOICE_COACH:
        if re.search(p, sentence, re.I):
            return "presenter coaching"
    for pats, why in ((DEMO_BANNED + CUSTOMER_FORBIDDEN, "internal or commercial wording"), (BANNED_TALK, "a stiff internal line")):
        if any(re.search(p, sentence, re.I) for p in pats):
            return why
    for pats, why in ((PRIVATE_PATTERNS, "private material"), (STATUS_PATTERNS, "release status"), (ROLE_PATTERNS, "an internal role label")):
        if any(re.search(p, sentence, fl) for p, fl in pats):
            return why
    if other_customers(sentence, customer):
        return "another customer's name"
    return None


def voice_clean(text, customer, dropped=None):
    keep = []
    for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()):
        if not s.strip():
            continue
        why = voice_unsafe(s, customer)
        if why:
            if dropped is not None:
                dropped.append(why)
            continue
        keep.append(s.strip())
    return " ".join(keep)


def voice_split(say, nb):
    """{build position: text}, the way the presenter view highlights [Click n]."""
    t = re.sub(r"\s*\n+\s*", " ", str(say or ""))
    parts = re.split(r"\[Click (\d+)\]", t, flags=re.I)
    out = {0: parts[0]}
    for i in range(1, len(parts), 2):
        k = min(int(parts[i]), max(0, nb))
        out[k] = (out.get(k, "") + " " + parts[i + 1]).strip()
    return {k: v.strip() for k, v in out.items() if v.strip()}


def voice_segments(wt, run_keys, customer, dropped=None):
    """Narration for every scene the given runs play, in run order, for both lenses (Technical only where its talk differs)."""
    scenes = {str(s.get("id")): s for s in arr(wt.get("scenes")) if isinstance(s, dict)}
    runs = obj(wt.get("runs"))
    order = []
    for k in run_keys:
        for sid in arr(runs.get(k)):
            if str(sid) in scenes and str(sid) not in order:
                order.append(str(sid))
    segs = []
    for sid in order:
        sc = scenes[sid]
        blds = arr(sc.get("builds"))
        nb = len(blds)
        texts = {}
        for lens in VOICE_LENSES:
            d = obj(obj(sc.get("p")).get(lens))
            texts[lens] = str(d.get("say") or sc.get("say") or "")
        for lens in VOICE_LENSES:
            if lens != "biz" and texts[lens] == texts["biz"]:
                continue
            for pos, body in sorted(voice_split(texts[lens], nb).items()):
                body = voice_clean(body, customer, dropped)
                if body:
                    seg = {"k": "%s|%s|%d" % (sid, lens, pos), "t": body, "lens": lens}
                    if pos < nb:
                        seg["cue"] = voice_cue(sc, pos, blds)
                    segs.append(seg)
    return segs


_BARE_CUE = re.compile(r"^(?:build|click|step)\s*\d+$", re.I)


def voice_cue(sc, pos, blds):
    """The click that follows part pos, in the words the cockpit's "Next click" uses: the build's label, else that step's click
    text without its marker; a bare "Build n" becomes "next build"."""
    b = blds[pos]
    lb = str((b.get("label") if isinstance(b, dict) else b) or "").strip()
    if lb and not _BARE_CUE.match(lb):
        return lb
    for c in arr(sc.get("click")) or arr(sc.get("clickAuto")):
        m = re.match(r"\s*\[?Click (\d+)\]?\s*(?:\u2192|->|:|-)?\s*(.*)$", str(c), re.I)
        if m and int(m.group(1)) == pos + 1:
            t = re.sub(r"\[Click \d+\]\s*", "", m.group(2), flags=re.I).strip()
            if t and not _BARE_CUE.match(t):
                return t
    return "next build"


def voice_ids(choice):
    """--voice ava|andrew|both|none -> the narrators to declare and record (none declares both, records nothing)."""
    c = str(choice or "none").lower()
    if c in ("none", ""):
        return [], ["ava", "andrew"]
    rec = ["ava", "andrew"] if c == "both" else [c]
    return rec, rec


def voice_block(segs, customer, voice="none"):
    V = _voice_mod()
    if not V or not segs:
        return ""
    declared = voice_ids(voice)[1]
    return V.script_tag(segs, "biz", "Curated walkthrough \u00b7 " + str(customer or ""), voices=declared, default_voice=declared[0])


def clips_re():
    V = _voice_mod()
    return getattr(V, "CLIPS_BLOCK_RE", None) or _CLIPS_FALLBACK_RE


def voice_record(paths, lens, voice="both"):
    """Records the narration with Ava, Andrew or both and embeds one block per narrator in each page. Never fails the render: no
    backend means the narration script stays (the same narrator live in Edge, captions elsewhere). The report states what was
    actually recorded: the coverage per narrator ("22 of 22 parts"), whether it is complete, and the backend policy in force."""
    V = _voice_mod()
    rec = voice_ids(voice)[0]
    later = "python -B scripts/tacw_voice.py <page.html> --voice %s --lens %s" % ("both" if len(rec) > 1 else (rec[0] if rec else "both"), lens)
    pol = V.backend_policy() if V and hasattr(V, "backend_policy") else "auto"
    rep = {"voices": rec, "lens": lens, "files": {}, "backendPolicy": pol, "complete": False}
    if not V:
        rep["note"] = "scripts/tacw_voice.py is missing; the pages keep the narration script (the narrator live in Edge, captions elsewhere)"
        rep["summary"] = "not recorded: " + rep["note"]
        return rep
    avail = V.available_backends(pol) if hasattr(V, "backend_policy") else V.available_backends()
    rep["backends"] = avail
    if not avail and pol != "cache":
        rep["note"] = ("No recording backend allowed here (TA_VOICE_BACKEND=%s). The pages keep the narration script: Edge reads it live with the "
                       "same narrator, other browsers show captions. For real account content record with Azure AI Speech in your tenant "
                       "(AZURE_SPEECH_KEY and AZURE_SPEECH_REGION, TA_VOICE_BACKEND=azure), then: %s" % (pol, later))
        rep["summary"] = "not recorded (no backend allowed under TA_VOICE_BACKEND=%s): the narration plays live in Edge or as captions" % pol
        return rep
    for name, p in paths.items():
        with open(p, encoding="utf-8") as f:
            html = f.read()
        before = len(html.encode("utf-8"))
        new, r = V.voice_html(html, lens=lens, voices=rec, log=lambda m: print(m, file=sys.stderr))
        if r.get("ok"):
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
        after = len(new.encode("utf-8")) if r.get("ok") else before
        per = {vid: {k: v.get(k) for k in ("recorded", "missing", "coverage", "complete", "minutes", "embeddedMB", "timed", "backend")} for vid, v in obj(r.get("voices")).items()}
        rep["files"][name] = {"segments": r.get("segments", 0), "voices": per, "recorded": sum(v.get("recorded") or 0 for v in per.values()),
                              "complete": bool(r.get("complete")), "summary": r.get("summary") or "",
                              "addedMB": round((after - before) / 1048576, 2), "MB": round(after / 1048576, 2), "errors": r.get("errors") or []}
        for vid, v in per.items():
            print("voice: %s %s: %s recorded, %s min, %s MB embedded, %s with sentence timings" % (
                name, V.VOICES[vid]["label"] if vid in V.VOICES else vid, v.get("coverage") or "%s of %s parts" % (v.get("recorded"), r.get("segments", 0)),
                v.get("minutes"), v.get("embeddedMB"), v.get("timed")), file=sys.stderr)
        print("voice: %s file %.2f MB (+%.2f MB)" % (name, after / 1048576, (after - before) / 1048576), file=sys.stderr)
    rep["complete"] = bool(rep["files"]) and all(f["complete"] for f in rep["files"].values())
    rep["summary"] = "; ".join("%s: %s" % (k, f["summary"] or "nothing recorded") for k, f in rep["files"].items())
    if not any(v["recorded"] for v in rep["files"].values()):
        rep["note"] = ("Nothing could be recorded (TA_VOICE_BACKEND=%s; network or service unavailable); the pages keep the narration script. "
                       "Record later with: %s" % (pol, later))
    elif not rep["complete"]:
        rep["note"] = ("Recording is incomplete (%s); the parts without a recording play live in Edge or as captions. Finish it with: %s" % (rep["summary"], later))
    print("voice: " + rep["summary"] + (" \u00b7 complete" if rep["complete"] else " \u00b7 incomplete") + " \u00b7 backend policy " + pol, file=sys.stderr)
    return rep


VOICE_LINE = re.compile(r"^\*\*Voice-over:\*\*.*$", re.M)


def update_storyboard(folder, voice, rep):
    """The storyboard says what the render actually embedded, not what was planned."""
    sj, sm = os.path.join(folder, "storyboard.json"), os.path.join(folder, "storyboard.md")
    if not os.path.isfile(sj):
        return False
    try:
        with open(sj, encoding="utf-8") as f:
            sb = json.load(f)
    except (OSError, ValueError):
        return False
    rec = voice_ids(voice)[0]
    names = oxford_names([v.capitalize() for v in rec]) if rec else ""
    if voice == "none":
        line = "narration text only, not recorded: Edge reads it live with Ava or Andrew, other browsers show captions"
    elif rep.get("complete"):
        line = "%s, recorded and embedded (%s)" % (names, rep.get("summary"))
    else:
        line = "%s requested; %s" % (names, rep.get("summary") or "not recorded")
    line += " \u00b7 recording backend policy: %s" % rep.get("backendPolicy", "auto") + " \u00b7 speaker coach in presenter view"
    sb["voiceResult"] = {"requested": voice, "complete": bool(rep.get("complete")), "summary": rep.get("summary") or "", "backendPolicy": rep.get("backendPolicy", "auto")}
    with open(sj, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sb, f, indent=1, ensure_ascii=False)
    if os.path.isfile(sm):
        with open(sm, encoding="utf-8") as f:
            md = f.read()
        md = VOICE_LINE.sub(lambda m: "**Voice-over:** " + line, md, count=1)
        with open(sm, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
    return True


def oxford_names(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


TRUST_ACT = {"identity": 1, "access": 2, "context": 2, "tools": 2, "proof": 3, "guardrails": 4, "lifecycle": 6, "oversight": 7}
DEEPDIVE_ACT = {1: 2, 2: 2, 3: 2, 4: 3, 5: 4, 6: 7, 7: 6}
CAST_KINDS = ["user", "second", "builder", "admin", "sponsor", "security", "data", "quality"]
PRESETS = PRESETS + CW_PRESETS
VOICE_MARK = "<!--__TA_VOICE__-->"
PK = {}
_legacy_scene_builds = scene_builds


def scene_builds(sc, spec):
    pre = sc.get("preset")
    if pre == "master":
        n = as_int(sc.get("slide"), -1)
        ms = obj(PK["meta"]["s"][n]) if PK and 0 <= n < len(PK["meta"]["s"]) else {}
        return [{"label": "Build %d" % (k + 1), "kind": "master"} for k in range(master_groups(ms))]
    if pre in CW_STEPS:
        labels = [str(x) for x in arr(sc.get("steps"))] or CW_STEPS[pre]
        return [{"label": x} for x in labels]
    return _legacy_scene_builds(sc, spec)


def demo_payload(spec):
    """The customer-facing content both editions carry (Export for customer keeps it too)."""
    return {k: copy.deepcopy(spec.get(k)) for k in ("story", "experience", "demo", "journey", "behind", "fabric", "plugin", "rewire") if k in spec}


def voice_policy():
    V = _voice_mod()
    return V.backend_policy() if V and hasattr(V, "backend_policy") else "auto"


def scan_text(html, blocks):
    for b in blocks:
        if b:
            html = html.replace(b, "")
    return html


def main():
    global KIT, KIT_SOURCE, PK
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--template", help="walkthrough-template.html to use instead of assets/")
    ap.add_argument("--kit", help="kit.json to load instead of assets/kit.json")
    ap.add_argument("--check", action="store_true", help="validate the spec only; write nothing")
    ap.add_argument("--print-kit", action="store_true")
    ap.add_argument("--voice", choices=list(VOICE_CHOICES), default="none",
                    help="record the narration and embed it in both files: ava, andrew, or both (Ava and Andrew, switchable in the presenter "
                         "view; about 0.46 MB per narrated minute per narrator). Needs edge-tts or Azure AI Speech. none keeps the script only")
    ap.add_argument("--voice-lens", choices=["biz", "tech", "all"], default="biz", help="which lens to record (default biz, the Business talk track)")
    a = ap.parse_args()
    if a.kit:
        KIT, KIT_SOURCE = load_kit(a.kit)
    if a.print_kit:
        print(json.dumps(KIT, indent=2, ensure_ascii=False))
        return
    if not a.spec:
        ap.error("spec is required")
    info, warns, errs = [], [], []
    with open(a.spec, encoding="utf-8-sig") as f:
        spec = normalize(json.load(f))
    spec = migrate_act_order(spec, info)
    PK = load_packs()
    cw_prepare(spec, info, warns)
    check_cw(spec, errs, warns)
    meta = obj(spec.get("meta"))
    # wording on everything the room can see
    cb = text_of({"meta": meta_public(meta), "content": demo_payload(spec), "walkthrough": customer_walkthrough(obj(spec.get("walkthrough")))})
    errs += find_all(DEMO_BANNED, cb, "customer-facing text has commercial, archetype or competitor wording")
    errs += find_all(PRIVATE_PATTERNS, text_of(spec), "the spec links private material")
    for g in other_customers(cb, meta.get("customer")):
        errs.append(f"the spec names another customer ('{g}')")
    for h in find_all(STATUS_PATTERNS, cb, "status wording belongs in status pills, never in captions or on-screen text", 4):
        warns.append(h)
    talk = " ".join(str(s.get("say") or "") + " " + " ".join(str(obj(v).get("say") or "") for v in obj(s.get("p")).values()) for s in arr(obj(spec.get("walkthrough")).get("scenes")) if isinstance(s, dict))
    for h in find_all(STATUS_PATTERNS, talk, "status wording in a talk track (keep release status in status pills)", 3):
        warns.append(h)
    if errs or a.check:
        res = {"ok": not errs, "errors": errs, "warnings": warns, "info": info, "kit": KIT_SOURCE}
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(2 if errs else 0)
    rub = obj(obj(spec.get("demo")).get("rubric"))
    b, o = rubric_scores(rub)
    thr = float(rub.get("threshold", 0.70) or 0.70)
    tokens = {}
    if b is not None:
        rub["baselineScore"], rub["optimizedScore"], rub["threshold"] = b, o, thr
        tokens = {"{rubric.baseline}": f"{b:.2f}", "{rubric.optimized}": f"{o:.2f}", "{rubric.threshold}": f"{thr:.2f}"}
        spec = walk_replace(spec, tokens)
    resolve_walkthrough(spec)
    tp = a.template or find_asset("walkthrough-template.html")
    if not tp:
        sys.exit("assets/walkthrough-template.html is missing (or set TACW_ASSETS)")
    with open(tp, encoding="utf-8") as f:
        tpl = f.read()
    t3p = find_asset("ta3d.min.js")
    js = ""
    if t3p:
        with open(t3p, encoding="utf-8") as f:
            js = f.read().replace("</script", "<\\/script")
        js = js.replace('"v4"', '"v\\x34"').replace("vec4 v4 = texelFetch", "vec4 w4 = texelFetch").replace("mat4( v1, v2, v3, v4 )", "mat4( v1, v2, v3, w4 )")
    t3_block = ("<script>" + js + "</script>") if js else ""
    ms_block, ms_css, n_ms, ms_leaks = ms_payload(spec)
    learn_block, learn_css, has_learn = learn_payload(vendor_policy(spec))
    tpl = tpl.replace("<!--TA3D-->", t3_block, 1).replace("<!--__TA_MS__-->", ms_block + "\n" + learn_block, 1)
    tpl = tpl.replace("/*__TA_MS_CSS__*/", ms_css, 1).replace("/*__LEARN_CSS__*/", learn_css, 1)
    slug = meta["slug"]
    wt = obj(spec.get("walkthrough"))
    wt.setdefault("label", "Presenter guide \u00b7 Microsoft Confidential")
    kp = scrub_vendors(walk_replace(kit_public(), tokens), vendor_policy(spec))
    kp["learn"] = None
    kp.pop("learn", None)
    pres_kit = dict(kp, roles=KIT.get("roles"), runs=KIT.get("runs"), positioning=scrub_vendors(walk_replace(presenter_positioning(), tokens), vendor_policy(spec)))
    presenter_spec = dict({"edition": "presenter", "meta": meta_public(meta), "walkthrough": wt, "kit": pres_kit}, **demo_payload(spec))
    # the narration: the presenter file carries every run (Export for customer copies it), the customer file its own two runs
    dropped = []
    cspec = customer_spec(spec, kp)
    v_pres = voice_segments(wt, list(obj(wt.get("runs")).keys()), meta.get("customer"), dropped)
    v_cust = voice_segments({"scenes": arr(wt.get("scenes")), "runs": obj(cspec["walkthrough"]["runs"])}, ["default", "full"], meta.get("customer"))
    if VOICE_MARK not in tpl:
        sys.exit("the template has no " + VOICE_MARK + " placeholder (rebuild the engine)")
    presenter_html = inject(tpl.replace(VOICE_MARK, voice_block(v_pres, meta.get("customer"), a.voice), 1), presenter_spec)
    customer_html = inject(re.sub(r'(<script id="ta-ms-lib" type="text/plain">)[^<]*(</script>)', r'\1\2', strip_pres(tpl), count=1).replace(VOICE_MARK, voice_block(v_cust, meta.get("customer"), a.voice), 1), cspec)
    if dropped:
        info.append("narration: left out %d sentence(s) a customer should not hear (%s)" % (len(dropped), ", ".join(sorted(set(dropped)))))
    os.makedirs(a.out_dir, exist_ok=True)
    paths = {"presenter": os.path.join(a.out_dir, f"{slug}-curated-walkthrough.html"), "customer": os.path.join(a.out_dir, f"{slug}-curated-walkthrough-customer.html")}
    for k, h in (("presenter", presenter_html), ("customer", customer_html)):
        with open(paths[k], "w", encoding="utf-8", newline="\n") as f:
            f.write(h)
    # checks on the written files (the 3D library, the slide artwork and the Learn catalog are not the story)
    skip = [t3_block, ms_block, learn_block, ms_css]
    scan_p, scan_c = scan_text(presenter_html, skip), scan_text(customer_html, skip)
    issues = self_check(scan_p, "presenter") + self_check(scan_c, "customer")
    issues += find_all(ROLE_PATTERNS, scan_p, "presenter: old role label")
    for name, h in (("presenter", scan_p), ("customer", scan_c)):
        for g in other_customers(h, meta.get("customer")):
            issues.append(f"{name}: names another customer ('{g}')")
    # base64 (embedded images, every narrator's recorded audio) is not wording: a run of base64 can spell anything. The narration
    # text itself is still scanned, here and below.
    cust_all = re.sub(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+", "data:", clips_re().sub("", scan_text(customer_html, [t3_block])))
    for pat in CUSTOMER_FORBIDDEN:
        for m in re.finditer(pat, cust_all, re.I):
            issues.append(f"customer: internal wording '{m.group(0)}' near \u2026{cust_all[max(0, m.start() - 40):m.end() + 40]!r}\u2026")
            break
    if "TA_LEARN_DRAWER" not in customer_html or not has_learn:
        issues.append("customer: the Microsoft Learn drawer is missing")
    # the narration is customer-facing text too: the same wording rules as the screen (both files: Export for customer copies it)
    for name, segs in (("presenter", v_pres), ("customer", v_cust)):
        vt = "\n".join(s["t"] + ("\n" + s["cue"] if s.get("cue") else "") for s in segs)
        issues += find_all(DEMO_BANNED + CUSTOMER_FORBIDDEN, vt, f"{name} narration has internal, commercial or competitor wording")
        for g in other_customers(vt, meta.get("customer")):
            issues.append(f"{name} narration names another customer ('{g}')")
        for h in find_all(STATUS_PATTERNS, vt, f"{name} narration has status wording", 3):
            warns.append(h)
    if not v_cust:
        issues.append("customer: no narration (the voice-over has nothing to say)")
    # what this run keeps out (internal-only capabilities, Contoso on another account, vendors not in play): the Master slides as
    # embedded (both editions, the run and the Organize Run library), the scenes and both narrations. The PowerPoint is exported
    # from these pages, so it inherits the result; tacw_check and tacw_pptx scan the files again.
    issues += ["Master slide leak: " + x for x in ms_leaks]
    terms = [(lb, rx) for lb, rx in leak_terms(spec) if lb != "internal wording"]
    vt_all = {"presenter narration": "\n".join(s["t"] + ("\n" + s["cue"] if s.get("cue") else "") for s in v_pres),
              "customer narration": "\n".join(s["t"] + ("\n" + s["cue"] if s.get("cue") else "") for s in v_cust),
              "on-screen text": cb + "\n" + text_of(kp) + "\n" + text_of([{k: s.get(k) for k in ("title", "caption", "steps")} for s in arr(wt.get("scenes")) if isinstance(s, dict)])}
    for where, txt in vt_all.items():
        for lb, rx in terms:
            m = rx.search(txt)
            if m:
                issues.append("%s: %s '%s' near \u2026%s\u2026" % (where, lb, m.group(0), txt[max(0, m.start() - 50):m.end() + 40].replace("\n", " ")))
    scenes = arr(wt.get("scenes"))
    runs = obj(wt.get("runs"))
    res = {"ok": not issues, "presenter": paths["presenter"], "customer": paths["customer"], "presenterBytes": len(presenter_html), "customerBytes": len(customer_html),
           "kit": KIT_SOURCE, "scenes": len(scenes), "libraryMasters": sum(1 for s in scenes if s.get("lib")), "masterSlidesEmbedded": n_ms,
           "runs": {k: len(arr(v)) for k, v in runs.items()}, "focus": obj(wt.get("focus")).get("focusAreas"),
           "runMinutes": round(sum(as_int(next((s.get("secs") for s in scenes if s.get("id") == x), 0)) for x in arr(runs.get("biz"))) / 60.0, 1),
           "rubric": {"baseline": b, "optimized": o, "threshold": thr}, "issues": issues, "warnings": warns, "info": info}
    res["narration"] = {"presenterSegments": len(v_pres), "customerSegments": len(v_cust), "words": sum(len(s["t"].split()) for s in v_cust if s["lens"] == "biz"),
                        "estMinutes": round(sum(len(s["t"].split()) for s in v_cust if s["lens"] == "biz") / 150.0, 1),
                        "narrators": voice_ids(a.voice)[1], "cues": sum(1 for s in v_pres if s.get("cue"))}
    res["narration"]["estMBPerNarrator"] = round(res["narration"]["estMinutes"] * 0.46, 1)
    if a.voice != "none" and not issues:
        res["voice"] = voice_record(paths, a.voice_lens, a.voice)
        for k, p in paths.items():
            res[k + "Bytes"] = os.path.getsize(p)
    elif a.voice == "none":
        res["narration"]["note"] = ("Narration script embedded (Ava or Andrew live in Edge, captions elsewhere). Add --voice both (or ava, andrew) "
                                    "to record and embed it, about 0.46 MB per narrated minute per narrator.")
        res["voice"] = {"summary": "not recorded (--voice none)", "complete": False, "backendPolicy": voice_policy()}
    else:
        res["voice"] = {"summary": "not recorded: fix the issues first", "complete": False, "backendPolicy": voice_policy()}
    if not issues:
        for folder in dict.fromkeys([os.path.abspath(a.out_dir), os.path.dirname(os.path.abspath(a.spec))]):
            if update_storyboard(folder, a.voice, res["voice"]):
                res["storyboard"] = os.path.join(folder, "storyboard.md")
                break
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if res.get("voice", {}).get("note"):
        print("voice: " + res["voice"]["note"], file=sys.stderr)
    if issues:
        sys.exit(3)


if __name__ == "__main__":
    main()

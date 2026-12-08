"""Focused portable contract tests: python assets/test_contract.py."""
import copy
import sys
import unittest
import json
import os
sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
from experience_contract import validate_experience, build_prompt, quality_gate, norm_pattern, normalize_orchestration, pattern_summary, half_up, copied_from_example, print_scorecard, guide_copy_findings, PROMPT_MAX
HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path,encoding="utf-8") as f:
        return json.load(f)

def renamed(o):
    """o with the reference example's names replaced: its named terms and its people's first names."""
    import re
    from experience_contract import GOLDEN_TERMS, EXAMPLE_PEOPLE
    s=re.sub("|".join(map(re.escape,GOLDEN_TERMS)),"Renamed",json.dumps(o,ensure_ascii=False),flags=re.I)
    return json.loads(re.sub(r"\b(%s)\b"%"|".join(EXAMPLE_PEOPLE),"Renamed",s))

def demo(n=3):
    agents=[]
    for i in range(n):
        agents.append({"id":f"a{i}","name":f"Agent {i}","role":"Compare approved evidence","stage":"investigates",
                       "runtime":"prompt","model":"OpenAI","toolboxes":["read"],"tools":["Read"],
                       "dependsOn":[f"a{i-1}"] if i else [],
                       "contract":{k:["Domain-specific evidence criterion"] for k in ("inputs","outputs","instructions","failure","tests")}})
    return {"meta":{"customer":"Fabrikam","useCase":"Administrative review"},
            "scenario":{"agents":agents,"hitl":{},"orchestration":{"pattern":"sequential","coordinator":"a0",
                        "rationale":"Independent scope","alternatives":"Merge thin roles","aggregation":"Typed join","failurePolicy":"Stop",
                        "maxTurns":10,"maxToolCalls":20,"timeoutSeconds":60}},
            "foundryIQ":{"sources":[{"name":"Checklist"}],"queryExamples":[{"id":f"q{i}","question":"Which version applies?",
                         "effort":effort,"caller":"Reviewer","scope":"Synthetic case","expected":"Version cited","denied":"Withheld",
                         "subqueries":["Find the version"],"sourceIndexes":[1]} for i,effort in enumerate(("minimal","low","medium"))]}}


class ContractTests(unittest.TestCase):
    def test_sizes_without_stage_quotas(self):
        for n in (1,3,4,6,9,20):
            with self.subTest(n=n):
                self.assertEqual(validate_experience(demo(n)),[])

    def test_duplicate_and_unknown_ids(self):
        d=demo();d["scenario"]["agents"][1]["id"]="a0"
        self.assertTrue(any("duplicate" in x for x in validate_experience(d)))
        d=demo();d["scenario"]["agents"][1]["dependsOn"]=["missing"]
        self.assertTrue(any("unknown" in x for x in validate_experience(d)))

    def test_cycle_and_cross_gate(self):
        d=demo();d["scenario"]["agents"][0]["dependsOn"]=["a2"]
        self.assertTrue(any("cycle" in x for x in validate_experience(d)))
        d=demo();d["scenario"]["agents"][0]["stage"]="executes"
        self.assertTrue(any("approval boundary" in x for x in validate_experience(d)))

    def test_queries_and_budgets(self):
        d=demo();d["foundryIQ"]["queryExamples"][0]["sourceIndexes"]=[9]
        self.assertTrue(any("sourceIndexes" in x for x in validate_experience(d)))
        d=demo();d["foundryIQ"]["queryExamples"][0]["effort"]="auto"
        self.assertTrue(any("effort" in x for x in validate_experience(d)))
        d=demo();d["scenario"]["orchestration"]["maxTurns"]=0
        self.assertTrue(any("maxTurns" in x for x in validate_experience(d)))
        d=demo();d["foundryIQ"]["queryExamples"][0]["expected"]="An unsupported citation [2]"
        self.assertTrue(any("selected sources" in x for x in validate_experience(d)))

    def test_malformed_contracts_report_errors(self):
        for field, value in (("dependsOn", [{}]), ("contract", None)):
            d=demo(); d["scenario"]["agents"][0][field]=value
            self.assertTrue(validate_experience(d))
        d=demo(); d["foundryIQ"]["queryExamples"][0]=None
        self.assertTrue(validate_experience(d))

    def test_graph_and_human_gate_match_contract(self):
        d=demo()
        d["workflow"]={"nodes":[{"id":"human","kind":"person"}],
                      "edges":[{"from":"a0","to":"a1","kind":"handoff"},
                               {"from":"a1","to":"human","kind":"approval"},
                               {"from":"human","to":"a2","kind":"approval"}]}
        self.assertEqual(validate_experience(d),[])
        d["workflow"]["edges"][2]["from"]="a0"
        self.assertTrue(any("human decision" in x for x in validate_experience(d)))
        self.assertTrue(any("forward graph path" in x for x in validate_experience(d)))

    def test_prompt_modes_preserve_all_roles(self):
        d=demo(6)
        for mode in ("sdd","rapid"):
            prompt=build_prompt(d,mode)
            self.assertTrue(all(a["name"] in prompt for a in d["scenario"]["agents"]))
            self.assertIn("Deployment",prompt) if mode=="rapid" else self.assertIn("azd up",prompt)
            self.assertIn("current revision",prompt)
            self.assertIn("require_approval",prompt)
        with self.assertRaises(ValueError):build_prompt(d,"unknown")

    def test_prompts_fit_the_agentic_loop_canvas(self):
        # the Agentic Loop canvas takes 16,000 characters and its workflow 20,000; long teams get the short form, never a cut
        big=demo(20)
        for a in big["scenario"]["agents"]:
            a["contract"]={k:[f"Domain-specific {k} criterion {j} for the regional review desk, with its evidence and owner" for j in range(6)]
                           for k in ("inputs","outputs","instructions","failure","tests")}
        for d in (load(os.path.join(HERE,"example-demo.json")), big):
            for mode in ("sdd","rapid"):
                p=build_prompt(d,mode)
                self.assertLessEqual(len(p),PROMPT_MAX)
                self.assertTrue(all(a["name"] in p for a in d["scenario"]["agents"]))
                self.assertIn("current revision",p)
                self.assertIn("require_approval",p)

    def test_reference_example_passes_the_completeness_gate(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        errs,_,rows=quality_gate(d)
        self.assertEqual(errs,[])
        self.assertTrue(all(r[1] for r in rows))

    def test_pattern_names_are_normalized(self):
        for given, want in (("Group Chat","group-chat"),("group_chat","group-chat"),("Magentic-One","magentic"),("hybrid","combined"),
                            ("supervisor","manager"),("parallel","concurrent"),("handoff","handoff")):
            with self.subTest(given=given):
                self.assertEqual(norm_pattern(given),want)
        d=demo(); d["scenario"]["orchestration"].update(pattern="Hybrid",segments=[{"pattern":"Group Chat","agents":["a0"]}])
        O=normalize_orchestration(d)["scenario"]["orchestration"]
        self.assertEqual((O["pattern"],O["segments"][0]["pattern"]),("combined","group-chat"))
        self.assertEqual(pattern_summary(O),"Combined patterns: Group chat")

    def test_combined_and_group_chat_segments_are_checked(self):
        def team():
            d=demo(4)
            for a in d["scenario"]["agents"]: a["dependsOn"]=[]
            d["scenario"]["agents"][2]["stage"]=d["scenario"]["agents"][3]["stage"]="alternatives"
            d["scenario"]["agents"][2]["dependsOn"]=d["scenario"]["agents"][3]["dependsOn"]=["a0","a1"]
            d["scenario"]["orchestration"].update(pattern="combined",segments=[{"pattern":"concurrent","agents":["a0","a1"]},{"pattern":"group-chat","agents":["a2","a3"]}])
            return d
        self.assertEqual(validate_experience(team()),[])
        d=team(); d["scenario"]["orchestration"]["segments"].pop()
        errs=validate_experience(d)
        self.assertTrue(any("at least two parts" in e for e in errs) and any("missing a2, a3" in e for e in errs))
        d=team(); d["scenario"]["agents"][3]["dependsOn"]=["a2"]
        self.assertTrue(any("do not wait for each other" in e for e in validate_experience(d)))
        d=team(); d["scenario"]["agents"][3]["stage"]="coordinates"
        self.assertTrue(any("share one replay phase" in e for e in validate_experience(d)))
        d=team(); d["scenario"]["orchestration"]["segments"][1]["agents"]=["a1","a2","a3"]
        self.assertTrue(any("a1 is in parts 1 and 2" in e for e in validate_experience(d)))

    def test_team_needs_foundry_and_copilot_studio_and_a_reason(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        line=lambda d: next(r for r in quality_gate(d)[2] if r[0]=="Agents and replay")
        self.assertTrue(line(d)[1])
        e=copy.deepcopy(d)
        for a in e["scenario"]["agents"]:
            if a["runtime"]=="copilot-studio": a["runtime"]="prompt"
        self.assertFalse(line(e)[1])
        self.assertTrue(any("Copilot Studio" in x for x in quality_gate(e)[0]))
        e=copy.deepcopy(d); e["scenario"]["orchestration"].pop("patternWhy",None)
        self.assertTrue(any("patternWhy" in x for x in quality_gate(e)[0]))

    def test_renamed_example_is_caught_as_a_copy(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        self.assertGreater(copied_from_example(d)["story"],0.85)
        self.assertGreater(copied_from_example(d)["iqx"],0.85)
        d["meta"].pop("scenarioFrom",None); d["meta"]["customer"]="Fabrikam Health"
        self.assertTrue(any("shared with the example" in e or "example" in e for e in quality_gate(d)[0]))
        self.assertTrue(any("Microsoft IQ views" in e for e in quality_gate(d)[0]))

    def test_renamed_example_guide_is_caught_as_a_copy(self):
        g=load(os.path.join(HERE,"example-guide.json")); d=load(os.path.join(HERE,"example-demo.json"))
        self.assertEqual(guide_copy_findings(g,d),([],[]))  # the reference example itself
        d["meta"].pop("scenarioFrom",None); d["meta"]["customer"]="Fabrikam Health"
        errs,_=guide_copy_findings(g,d)
        self.assertTrue(errs and "example guide" in errs[0])

    def test_contoso_named_scaffold_is_still_caught_as_a_copy(self):
        import re, subprocess, sys, tempfile
        from experience_contract import GOLDEN_TERMS
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--customer","Contoso Manufacturing","--out",tmp],check=True,capture_output=True)
            d=load(os.path.join(tmp,"demo.json")); g=load(os.path.join(tmp,"guide.json"))
        self.assertNotIn("scenarioFrom",d["meta"])  # no scaffold inherits the reference example's exemption
        named=renamed
        d,g=named(d),named(g)  # only the named terms replaced: the story, the guide and the palette are still the example's
        errs=quality_gate(d)[0]
        self.assertFalse(any("example content left" in e for e in errs))
        self.assertTrue(any("repeats the reference example word for word" in e for e in errs))
        self.assertTrue(any("brand colors are still the reference example's" in e for e in errs))
        self.assertTrue(guide_copy_findings(g,d)[0])

    def test_direct_copy_of_the_example_is_caught_as_a_copy(self):
        import re
        from experience_contract import GOLDEN_TERMS
        d=load(os.path.join(HERE,"example-demo.json")); g=load(os.path.join(HERE,"example-guide.json"))
        self.assertNotIn("scenarioFrom",d["meta"])  # the shipped example is exempt by its exact name only, so a copy carries no exemption
        self.assertEqual(guide_copy_findings(g,d),([],[]))
        named=renamed
        d,g=named(d),named(g); d["meta"]["customer"]="Contoso Manufacturing"  # copied without the scaffold: renamed, named terms replaced
        errs=quality_gate(d)[0]
        self.assertFalse(any("example content left" in e for e in errs))
        self.assertTrue(any("repeats the reference example word for word" in e for e in errs))
        self.assertTrue(any("brand colors are still the reference example's" in e for e in errs))
        self.assertTrue(guide_copy_findings(g,d)[0])

    def test_example_first_names_left_on_their_own(self):
        from experience_contract import example_names_left
        d=lambda say,persona="Dana Whitfield",more="": {"meta":{"customer":"Fabrikam","persona":{"name":persona}},"m365":{"greeting":say},"more":more}
        self.assertEqual(example_names_left(d("Good afternoon, Marisol.")),[("m365.greeting","Marisol")])
        self.assertEqual(example_names_left(d("Marisol's queue, and the note to Tomasz")),[("m365.greeting","Marisol"),("m365.greeting","Tomasz")])
        self.assertTrue(example_names_left(d("Hi Marisol",more="Marisol Vance approved")))  # the example's own surname is not the demo's Marisol
        for ok in (d("Good afternoon, Marisol.","Marisol Chen"),  # the persona is a Marisol
                   d("Hi Marisol, it is the orchestrator.",more="Marisol Vega leads the field team"),  # a Marisol written into the story
                   d("Marisolina and MARISOL are other words"),
                   d("Marisol Vance approved")):  # a full name is a named term instead
            self.assertEqual(example_names_left(ok),[])

    def test_gate_blocks_the_example_persona_first_name_only(self):
        d=renamed(load(os.path.join(HERE,"example-demo.json"))); d["meta"]["customer"]="Fabrikam"; d["meta"]["persona"]["name"]="Dana Whitfield"
        left=lambda d: [e for e in quality_gate(d)[0] if "example content left" in e]
        self.assertFalse(left(d))
        d["meta"]["subtitle"]="Clinics in Jordan and Devon, and a note to Tomasz"  # a country, a county, a first name: listed in REWRITE.md only
        self.assertFalse(left(d))
        d["m365"]["greeting"]="Good afternoon, Marisol. What do you need?"
        self.assertTrue(left(d) and "m365.greeting: 'Marisol'" in left(d)[0])
        d["meta"]["persona"]["name"]="Marisol Chen"
        self.assertFalse(left(d))

    def test_scaffold_persona_renames_the_example_persona_everywhere(self):
        import re, subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--customer","Fabrikam","--persona","Dana Whitfield|Director","--out",tmp],check=True,capture_output=True)
            d=load(os.path.join(tmp,"demo.json")); g=load(os.path.join(tmp,"guide.json"))
            with open(os.path.join(tmp,"REWRITE.md"),encoding="utf-8") as f: rw=f.read()
        self.assertFalse(re.search(r"\b(Marisol|Vance)\b",json.dumps([d,g],ensure_ascii=False)))
        self.assertEqual((d["meta"]["persona"]["name"],d["m365"]["greeting"]),("Dana Whitfield","Good afternoon, Dana. What do you need?"))
        self.assertIn("Tomasz on its own",rw)  # the example's other people stay for the rewrite: REWRITE.md lists them, the gate does not block

    def test_rounding_matches_the_screen_and_errors_block_ready(self):
        self.assertEqual((half_up(58.5),half_up(0.125,2),half_up(2.5)),(59,0.13,3))
        import io
        rows=[("Brand and logo",True,"ok"),("Content quality",True,"ok")]
        out=io.StringIO(); self.assertFalse(print_scorecard(rows,"cx",out,errors=2))
        self.assertIn("2/2 not built, 2 errors below",out.getvalue())
        out=io.StringIO(); self.assertTrue(print_scorecard(rows,"cx",out))
        self.assertIn("2/2 ready",out.getvalue())

    def test_thin_experience_fails_by_name(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        for k in ("m365",):
            d.pop(k)
        d["iqx"]={}
        d["experiences"]["include"]=["console"]
        errs,_,rows=quality_gate(d)
        failed={r[0] for r in rows if not r[1]}
        self.assertIn("Experiences · console, Copilot, Teams, website, voice",failed)
        self.assertIn("How it works · Fabric IQ",failed)
        self.assertTrue(any("iqx.kgraph" in e for e in errs))

    def test_mcp_source_and_effort_rule(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        d["foundryIQ"]["effort"]="minimal"
        self.assertTrue(any("not minimal" in e for e in quality_gate(d)[0]))
        d["foundryIQ"]["sources"]=[s for s in d["foundryIQ"]["sources"] if s["kind"]!="mcp"]
        self.assertTrue(any("MCP Server knowledge source" in e for e in quality_gate(d)[0]))

    def test_graph_topics_name_real_entities(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        self.assertFalse(any("topicMap" in e or "3 topics" in e for e in quality_gate(d)[0]))
        d["iqx"]["kgraph"]["topicMap"][0]["nodes"]=["no-such-entity"]
        self.assertTrue(any("iqx.kgraph.topicMap" in e for e in quality_gate(d)[0]))
        d["iqx"]["kgraph"].pop("topicMap"); d["iqx"]["kgraph"]["topics"]=["Only one theme"]
        self.assertTrue(any("at least 3 topics" in e for e in quality_gate(d)[0]))

    def test_leftover_example_content_is_named(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        d["meta"].pop("scenarioFrom",None); d["meta"]["customer"]="Fabrikam"
        errs=quality_gate(d)[0]
        self.assertTrue(any("example content left" in e and "Adatum" in e for e in errs))

    def test_repeated_records_fail(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        for r in d["records"]:
            r["cells"]={"id":r["id"],"issue":"Administrative evidence review","customer":"Synthetic requester"}
        self.assertTrue(any("distinct record" in e for e in quality_gate(d)[0]))


    def test_reference_palette_is_rejected_for_a_real_organization(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        d["meta"]["customer"]="Fabrikam"
        self.assertTrue(any("reference example's" in e for e in quality_gate(d)[0]))
        d["meta"]["brand"].update({"primary":"#005EB8","primaryDark":"#003F7B","accent":"#FED141"})
        self.assertFalse(any("reference example's" in e for e in quality_gate(d)[0]))

    def test_fabric_view_is_named_the_same_everywhere(self):
        from experience_contract import relabel
        d=relabel({"t":"Bring data anywhere: one copy","l":"Ready for agents","s":"Select **Ready for agents** next","keep":"the data is ready for agents"})
        self.assertEqual(d["t"],"Data Everywhere Unlocked for Agents: one copy")
        self.assertEqual(d["l"],"Data Everywhere Unlocked for Agents")
        self.assertIn("**Data Everywhere Unlocked for Agents**",d["s"])
        self.assertEqual(d["keep"],"the data is ready for agents")

    def test_fetched_logo_is_sanitized_and_palette_readable(self):
        import brand_kit
        svg,_=brand_kit.clean_svg(b'<svg viewBox="0 0 10 10" onload="x()"><script>alert(1)</script><a href="https://x.test"><path d="M0 0h10v10z" fill="#005EB8"/></a><image href="https://x.test/a.png"/></svg>')
        t=svg.decode()
        for bad in ("script","onload","https://","<image"):
            self.assertNotIn(bad,t)
        self.assertIn("<path",t)
        self.assertGreaterEqual(brand_kit.contrast(brand_kit.readable("#FED141",3.2)),3.2)

    def test_brand_kit_stops_at_once_without_network(self):
        import brand_kit, contextlib, io, socket, tempfile, urllib.error
        calls=[]
        def unreachable(req,timeout=None):
            calls.append(timeout); raise urllib.error.URLError(socket.gaierror(-3,"Temporary failure in name resolution"))
        def forbidden(req,timeout=None):
            calls.append(timeout); raise urllib.error.HTTPError(req.full_url,403,"Forbidden",{},None)
        real,argv=brand_kit.urllib.request.urlopen,sys.argv
        try:
            with tempfile.TemporaryDirectory() as out:
                brand_kit.urllib.request.urlopen=unreachable
                sys.argv=["brand_kit.py","--url","https://www.example.com","--name","Fabrikam","--out",out]
                buf=io.StringIO()
                with contextlib.redirect_stdout(buf),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as stop:
                    brand_kit.main()
                self.assertEqual(stop.exception.code,2)
                self.assertEqual(len(calls),1)  # the home page only: no stylesheet, logo or Wikipedia requests after it
                self.assertLessEqual(calls[0],10)
                r=json.loads(buf.getvalue())
                self.assertTrue(r["offline"]); self.assertIn("--brand",r["notes"][0]); self.assertIn(brand_kit.NEUTRAL,r["notes"][0])
                self.assertFalse(os.path.exists(os.path.join(out,"brand.json")))
                self.assertGreaterEqual(brand_kit.contrast(brand_kit.NEUTRAL.split(",")[0]),3.0)
                # a site that answers with an error is not a missing network: the other sources are still tried
                calls.clear(); brand_kit.urllib.request.urlopen=forbidden
                with contextlib.redirect_stdout(io.StringIO()):
                    brand_kit.main()
                self.assertGreater(len(calls),1)
                self.assertTrue(os.path.exists(os.path.join(out,"brand.json")))
        finally:
            brand_kit.urllib.request.urlopen,sys.argv=real,argv


    def test_customer_edition_drops_performance_claims_and_versions(self):
        from build_demo import fill_iqx
        d=load(os.path.join(HERE,"example-demo.json"))
        d["iqx"]["rubrics"]["items"][0]["judge"]="gpt-5.4-mini"
        cx=fill_iqx(copy.deepcopy(d),"cx")["iqx"]; se=fill_iqx(copy.deepcopy(d),"se")["iqx"]
        txt=json.dumps(cx["webiq"])+json.dumps(cx["kgHow"])
        for claim in ("154 ms","P95","benchmark","93.5%"):
            self.assertNotIn(claim,txt)
        self.assertTrue(cx["webiq"]["perf"] and cx["webiq"]["versus"]["rows"])
        self.assertIn("154 ms",json.dumps(se["webiq"]))
        self.assertEqual(cx["rubrics"]["items"][0]["judge"],"OpenAI")

    def test_webiq_playground_is_written_from_the_demo(self):
        """Test it in the Playground: a card per vertical in order, each query from this demo, the same on every build; a link out only."""
        from build_demo import fill_iqx
        d=load(os.path.join(HERE,"example-demo.json"))
        a=fill_iqx(copy.deepcopy(d),"cx")["iqx"]; b=fill_iqx(fill_iqx(copy.deepcopy(d),"cx"),"cx")["iqx"]
        P,A=a["webiq"]["playground"],a["webiq"]["ask"]; T={t["k"]:t for t in P["tests"]}
        self.assertEqual([t["k"] for t in P["tests"]],["auto","web","videos","browse","news","images","places"])
        self.assertEqual(P,b["webiq"]["playground"]); self.assertEqual([v[0] for v in b["webiq"]["views"]].count("try"),1)
        self.assertTrue(A["question"].startswith(T["auto"]["q"]) and T["auto"]["q"].endswith("?"))
        self.assertEqual(T["browse"]["url"],A["browse"]["url"]); self.assertTrue(T["places"]["q"].endswith(" locations"))
        self.assertTrue(all(t["q"].strip() and len(t["q"].split())<=30 for t in P["tests"]))
        self.assertEqual(P["url"],"https://webiq.microsoft.ai/playground")
        self.assertIn({"id":"rules","verticals":["auto","browse"],"advanced":True},P["agents"])
        self.assertEqual([i["u"] for i in a["learn"]["web"]["items"][:2]],["https://webiq.microsoft.ai/playground","https://www.microsoft.com/en-us/webiq"])
        self.assertFalse([i["u"] for k in a["learn"] for i in a["learn"][k]["items"] if "broadly-available" in i["u"]])

    def test_webiq_playground_takes_authored_queries_and_needs_a_page_for_browse(self):
        from build_demo import fill_iqx
        d=load(os.path.join(HERE,"example-demo.json")); W=d["iqx"]["webiq"]
        W["playground"]={"queries":{"news":"Surprise billing news this week","url":"https://www.cms.gov/nosurprises"}}
        T={t["k"]:t for t in fill_iqx(copy.deepcopy(d),"cx")["iqx"]["webiq"]["playground"]["tests"]}
        self.assertEqual((T["news"]["q"],T["browse"]["url"]),("Surprise billing news this week","https://www.cms.gov/nosurprises"))
        W.pop("playground"); W["ask"]["question"]="How many days does a plan have to decide a request? Cite the rule."
        for r in W["used"]["rows"]:
            if "News" in r["how"]: r["asks"]="Did CMS publish a new notice on prior authorization this week?"
        P=fill_iqx(copy.deepcopy(d),"cx")["iqx"]["webiq"]["playground"]; T={t["k"]:t["q"] for t in P["tests"]}
        self.assertEqual((P["topic"],T["auto"],T["videos"]),("prior authorization","How many days does a plan have to decide a request?","prior authorization explained"))
        W["ask"]["browse"]["url"]=""; W["ask"]["scope"]["include"]=[]
        self.assertNotIn("browse",[t["k"] for t in fill_iqx(copy.deepcopy(d),"cx")["iqx"]["webiq"]["playground"]["tests"]])

    def test_scaffold_treats_a_real_organization_as_researched(self):
        import subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            kit=os.path.join(tmp,"brand"); os.makedirs(kit)
            with open(os.path.join(kit,"brand.json"),"w",encoding="utf-8") as f:
                json.dump({"site":"https://www.fabrikam.com/en-us/home","brandArg":"#005EB8,#003F7B,#FED141"},f)
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--customer","Fabrikam Health","--brand-kit",kit,"--out",tmp],check=True,capture_output=True)
            d=load(os.path.join(tmp,"demo.json")); t=json.dumps(d); g=json.dumps(load(os.path.join(tmp,"guide.json")))
        self.assertEqual(d["meta"]["research"],"public")
        self.assertNotIn("contoso.com",t); self.assertIn("fabrikam.com",t)
        self.assertNotIn("fictional organization",d["iqx"]["estate"]["research"])
        gm=json.loads(g).get("meta") or {}
        self.assertIn(gm.get("research"),("public",None)); self.assertNotIn("researchNote",gm)

    def test_scaffold_starts_from_a_discovery_brief(self):
        import subprocess, sys, tempfile
        steps=[{"step":f"Step {i} of the dispatch work","who":("Dispatcher","Driver lead","Dispatch Manager")[i%3],"systems":["TMS","Email"],
                "minutes":10+i,"elapsed":30+i,**({"handoff":True} if i==1 else {})} for i in range(6)]
        brief={"kind":"microsoft-iq-discovery-brief","schemaVersion":1,"organization":{"name":"Fabrikam Logistics","short":"Fabrikam","fictional":True},
               "persona":{"role":"Dispatch Manager"},
               "useCases":[{"id":"u1","name":"Late delivery recovery","oneLine":"Agents recover each late delivery and a person decides","why":"40 chasers in 30 days","evidenceTotal":40,"perMonth":22.0},
                           {"id":"u2","name":"Carrier invoice checks","oneLine":"Agents check each carrier invoice","why":"12 invoice disputes a month","evidenceTotal":12,"perMonth":6.0}],
               "chosen":{"useCase":"u1","name":"Late delivery recovery","appName":"Dispatch Desk","recordNoun":"late delivery","why":"Most evidence",
                         "alternatives":["u2"],"audience":{"primary":"VP of Operations","goal":"Choose a first pilot"},
                         "process":{"span":"from the late alert to the customer update","basis":"estimate","today":steps},
                         "volume":{"perMonth":120,"basis":"about"},"pains":[{"text":"Chasing drivers","evidence":"30 chasers"}],
                         "kpis":[{"name":f"KPI {i}","baseline":"Today","target":"Better","owner":"Dispatch Manager","cadence":"Weekly"} for i in range(3)],
                         "data":{"fabric":["Delivery semantic model"]},"approvals":[{"decision":"Re-route a delivery","who":"Dispatch Manager"}],
                         "humanDecision":"Re-route, wait or tell the customer",
                         "experiences":[{"id":x,"fit":"featured" if x in ("teams","console") else "optional","why":f"Why {x}"} for x in ("console","copilot","teams","website","voice")],
                         "lead":"teams","openQuestions":["Which depots first?"]}}
        with tempfile.TemporaryDirectory() as tmp:
            bp=os.path.join(tmp,"brief.json")
            with open(bp,"w",encoding="utf-8") as f: json.dump(brief,f)
            out=os.path.join(tmp,"work")
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--brief",bp,"--out",out],check=True,capture_output=True)
            d=load(os.path.join(out,"demo.json"))
            with open(os.path.join(out,"REWRITE.md"),encoding="utf-8") as f: rw=f.read()
            M,I=d["meta"],d["impact"]
            self.assertEqual((M["customer"],M["customerShort"],M["useCase"],M["appName"],M["recordNoun"]),("Fabrikam Logistics","Fabrikam","Late delivery recovery","Dispatch Desk","late delivery"))
            self.assertEqual((M["persona"]["role"],M["research"]),("Dispatch Manager","fictional"))
            self.assertEqual([s["step"] for s in I["beforeAfter"]["today"]],[s["step"] for s in steps])
            self.assertEqual(I["value"]["inputs"]["minutesPerItem"]["value"],sum(s["minutes"] for s in steps))
            self.assertEqual(I["value"]["inputs"]["volumePerMonth"]["value"],120)
            self.assertEqual([k["name"] for k in I["value"]["kpis"]],["KPI 0","KPI 1","KPI 2"])
            self.assertEqual((d["experiences"]["include"][:2],d["experiences"]["lead"]),(["teams","console"],"teams"))
            self.assertIn("From your discovery brief",rw); self.assertIn("Re-route, wait or tell the customer",rw)
            gd=load(os.path.join(out,"guide.json")); both=json.dumps(d,ensure_ascii=False)+json.dumps(gd,ensure_ascii=False)
            for own in ("40 chasers","12 invoice disputes","signals in the person's own work"):
                self.assertNotIn(own,both)  # never the person's own counts in either file
            opts=[(o["name"],o["why"]) for o in (gd.get("background") or {}).get("options") or []]
            cx=load(os.path.join(HERE,"iqx-data.json")).get("edition","cx")=="cx"
            self.assertEqual(opts,[("Late delivery recovery","Agents recover each late delivery and a person decides"),("Carrier invoice checks","Agents check each carrier invoice")] if cx else [])
            self.assertIn("examples for a fictional organization",d["iqx"]["estate"]["research"])  # a fictional organization stays fictional
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--brief",bp,"--persona","Avery Lin","--out",out],check=True,capture_output=True)
            p=load(os.path.join(out,"demo.json"))["meta"]["persona"]
            with open(os.path.join(out,"REWRITE.md"),encoding="utf-8") as f: rw=f.read()
            self.assertEqual((p["name"],p["role"]),("Avery Lin","Dispatch Manager")); self.assertIn("the persona's role (Dispatch Manager)",rw)
            gate=subprocess.run([sys.executable,os.path.join(HERE,"build_demo.py"),os.path.join(out,"demo.json"),"--check"],capture_output=True,text=True,encoding="utf-8")
            self.assertNotEqual(gate.returncode,0)  # still the reference example's story until it is rewritten
            brief["chosen"]["process"]["today"]=steps[:3]
            with open(bp,"w",encoding="utf-8") as f: json.dump(brief,f)
            bad=subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--brief",bp,"--out",out],capture_output=True,text=True,encoding="utf-8")
            self.assertNotEqual(bad.returncode,0); self.assertIn("5-9",bad.stderr+bad.stdout)

    def test_brief_models_content_and_starter_skills_stay_generic(self):
        import subprocess, sys, tempfile
        steps=[{"step":f"Step {i} of the dispatch work","who":("Dispatcher","Dispatch Manager")[i%2],"systems":["TMS"],"minutes":10,"elapsed":30} for i in range(5)]
        skill={"id":"k1","useCase":"u1","name":"late-delivery-update","title":"Update a customer on a late delivery","description":"Drafts the update from the delivery model and the playbook.",
               "when":["update the customer"],"steps":["Find the delivery","Draft the update"],"uses":{"iq":["fabric","work"],"models":["b1"],"content":["r1"],"systems":["s1"]},
               "output":"A draft update","where":"copilot-chat","stage":"copilot"}
        brief={"kind":"microsoft-iq-discovery-brief","schemaVersion":1,"organization":{"name":"Fabrikam Logistics","short":"Fabrikam","fictional":True},"persona":{"role":"Dispatch Manager"},
               "signals":{"systems":[{"id":"s1","name":"TMS","category":"line-of-business","status":"in-use"}],
                          "semanticModels":{"items":[{"id":"b1","name":"DLV-Perf-Prod v7","generic":"a delivery performance semantic model","workspace":"Ops BI Prod",
                                                      "copilot":{"chat":"yes","powerBI":"no","approved":"no","prepared":"no","status":"needs-prep"}}]},
                          "content":{"items":[{"id":"r1","kind":"library","title":"DispatchOps-SOPs","generic":"the dispatch procedures library","opened":{"count":9,"basis":"exact"}}]}},
               "useCases":[{"id":"u1","name":"Late delivery recovery","oneLine":"Agents recover each late delivery","grounding":{"models":["b1"],"content":["r1"]}},
                           {"id":"u2","name":"Carrier invoice checks","oneLine":"Agents check each carrier invoice"}],
               "skills":[skill],
               "chosen":{"useCase":"u1","name":"Late delivery recovery","appName":"Dispatch Desk","recordNoun":"late delivery","why":"Most evidence","alternatives":["u2"],
                         "process":{"span":"from the alert to the update","basis":"estimate","today":steps},"volume":{"perMonth":120,"basis":"about"},
                         "pains":[{"text":"Chasing drivers","evidence":"chasers"}],"kpis":[{"name":f"KPI {i}","baseline":"Today","target":"Better","owner":"Dispatch Manager","cadence":"Weekly"} for i in range(3)],
                         "approvals":[{"decision":"Re-route","who":"Dispatch Manager"}],"humanDecision":"Re-route or wait",
                         "experiences":[{"id":x,"fit":"featured","why":f"Why {x}"} for x in ("console","copilot","teams","website","voice")],"lead":"console"}}
        with tempfile.TemporaryDirectory() as tmp:
            bp=os.path.join(tmp,"brief.json")
            with open(bp,"w",encoding="utf-8") as f: json.dump(brief,f)
            out=os.path.join(tmp,"work")
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--brief",bp,"--out",out],check=True,capture_output=True)
            with open(os.path.join(out,"REWRITE.md"),encoding="utf-8") as f: rw=f.read()
            d,gd=load(os.path.join(out,"demo.json")),load(os.path.join(out,"guide.json"))
            self.assertIn("a delivery performance semantic model (Copilot can use it; needs prep for AI)",rw); self.assertIn("the dispatch procedures library",rw)
            self.assertIn("`late-delivery-update`",rw)
            for private in ("DLV-Perf-Prod v7","Ops BI Prod","DispatchOps-SOPs"):  # the tenant's own names stay in the brief
                self.assertNotIn(private,rw+json.dumps(d,ensure_ascii=False)+json.dumps(gd,ensure_ascii=False))
            cx=load(os.path.join(HERE,"iqx-data.json")).get("edition","cx")=="cx"
            ss=gd.get("starterSkills")
            if cx:
                self.assertEqual([s["name"] for s in ss],["late-delivery-update"])
                self.assertEqual(ss[0]["uses"],{"iq":["fabric","work"],"data":["a delivery performance semantic model (Copilot can use it; needs prep for AI)"],
                                                "knowledge":["the dispatch procedures library"],"systems":["TMS"]})
                self.assertEqual(ss[0]["useCase"],"Late delivery recovery")
            else:
                self.assertIsNone(ss)
            def outputs():
                res=[]
                for n in ("demo.json","guide.json","REWRITE.md"):
                    with open(os.path.join(out,n),encoding="utf-8") as f: res.append(f.read())
                return res
            before=outputs()  # the discovery report's own fields (workbooks, lookups, the team lens, orchestration, outcomes) change nothing here
            brief["signals"].update(workbooks={"items":[{"id":"w1","title":"Late delivery tracker rebuilt from exports","count":4,"basis":"about","iqPath":"fabric"}]},
                                    lookups={"basis":"told","items":[{"id":"q1","question":"Which deliveries are late today?","iq":"fabric"}]},
                                    team={"optIn":True,"size":6,"heldBack":1,"themes":[{"id":"g1","kind":"request","title":"Drivers asking for re-routes","people":4,"where":["team-channel"]}]})
            brief["useCases"][0]["orchestration"]="handoff"; skill["outcomes"]=[{"label":"Rank by delay","goal":"it puts the longest delays first","change":"Order the deliveries by delay"}]
            with open(bp,"w",encoding="utf-8") as f: json.dump(brief,f)
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--brief",bp,"--out",out],check=True,capture_output=True)
            self.assertEqual(outputs(),before)


    def test_account_brief_focuses_the_guide_and_never_reaches_the_demo(self):
        import subprocess, sys, tempfile
        from account_brief import leaks
        U=[{"name":"Supplier risk watch","department":"Supply chain","why":"Asked for in the operations review","evidence":[{"ref":"t1","title":"Operations review with Fabrikam leaders","date":"2026-11-02"}],
            "entryIq":"web","iqs":["web","fabric","work"],"agents":[{"name":"Supplier news monitor","runtime":"hosted","framework":"Microsoft Agent Framework","iqs":["web"]}],
            "personas":[{"role":"VP Supply Chain"}],"leadExperience":"teams"}]
        brief={"kind":"microsoft-iq-account-brief","schemaVersion":1,"classification":"Microsoft Confidential","generated":"2026-11-30",
               "account":{"name":"Fabrikam Devices","tpid":"7654321","vertical":"Discrete Manufacturing","fictional":True},
               "run":{"period":{"lastClosedMonthName":"October 2026"},"sources":[],"workiq":{"window":{"days":90,"to":"2026-11-30"},"skipped":{"sensitive":1}}},
               "usage":{"services":[{"n":"Work IQ","metrics":[{"label":"Microsoft 365 Copilot paid seats","value":48213,"display":"48,213","format":"n","collected":True,"source":"M365 Copilot","period":"latest"}]}]},
               "positioning":{"archetype":{"name":"IQ-ready, agents next","short":"IQ-ready","rule":"Work IQ and Fabric IQ both ready"},"tier":2,"tierText":"two layers high","entryIq":"work",
                              "entryName":"Work IQ","opener":"Your people already work in Copilot.","layers":[],"motions":{"items":[]},"engagement":{"module":"work context","stages":[]},
                              "pipeline":{"stateName":"No IQ pipeline","caseName":"Create","milestones":[{"id":"7-ABCDEF1234","name":"Fabric expansion for Fabrikam Devices"}]}},
               "workiq":{"collected":True,"summary":"Two meetings about supplier risk.","timeline":[{"id":"t1","date":"2026-11-02","kind":"meeting","title":"Operations review with Fabrikam leaders"}],
                         "stakeholders":[{"name":"Avery Quinn","role":"VP Supply Chain","org":"customer"}]},
               "handoff":{"useCases":U,"useCasesBasis":"work-context","useCasesNote":"Curated from your work context.","nextPrompt":"Use the microsoft-iq-field-experience-builder skill.",
                          "emphasis":{"lead":"work","order":["work","fabric","foundry","web"],"why":"The entry IQ."},
                          "prepGuide":{"snapshot":[{"label":"Archetype","value":"IQ-ready, agents next"}],"usageHeadline":["Work IQ: 48,213 Microsoft 365 Copilot seats"],"opportunities":[],
                                       "usage6m":{"months":[],"series":[]},"discovery":[{"q":"Where does supplier risk hurt most?","listen":"Late parts"}],"talkTrack":["Lead with supplier risk."],
                                       "objections":[{"q":"We already have a risk tool.","a":"Agents act on what it finds."}],"engagement":["Technical Workshop, work context module"],"nextSteps":[],"commercial":[]}}}
        with tempfile.TemporaryDirectory() as tmp:
            bp=os.path.join(tmp,"brief.json")
            with open(bp,"w",encoding="utf-8") as f: json.dump(brief,f)
            out=os.path.join(tmp,"work")
            subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--account-brief",bp,"--out",out],check=True,capture_output=True)
            d,gd=load(os.path.join(out,"demo.json")),load(os.path.join(out,"guide.json"))
            with open(os.path.join(out,"REWRITE.md"),encoding="utf-8") as f: rw=f.read()
            self.assertEqual((d["meta"]["customer"],d["meta"]["useCase"],d["meta"]["persona"]["role"],d["experiences"]["lead"]),("Fabrikam Devices","Supplier risk watch","VP Supply Chain","teams"))
            self.assertEqual((gd["meta"]["tpid"],gd["A"]["leadIQ"],gd["W"]["collected"],gd["P"]["archetype"]["name"]),("7654321","Work IQ",True,"IQ-ready, agents next"))
            self.assertEqual((gd["C"]["priority"][0]["q"],gd["I"]["faq"][0]["q"]),("Where does supplier risk hurt most?","We already have a risk tool."))
            self.assertIn("## From your account brief",rw); self.assertNotIn("## From your discovery brief",rw)
            self.assertIsNone(gd.get("starterSkills")); self.assertNotIn("audience",gd["meta"])  # the discovery brief's keys stay untouched
            self.assertTrue(os.path.exists(os.path.join(out,"account-brief.json")))
            self.assertEqual(leaks(brief,json.dumps(d,ensure_ascii=False)),[])  # nothing internal in the scaffolded demo
            gate=lambda: subprocess.run([sys.executable,os.path.join(HERE,"build_demo.py"),os.path.join(out,"demo.json"),"--check"],capture_output=True,text=True,encoding="utf-8")
            self.assertNotIn("account-brief.json",gate().stdout)
            d["meta"]["appSubtitle"]="Prepared with Avery Quinn for TPID 7654321"  # a leak the builder must refuse
            with open(os.path.join(out,"demo.json"),"w",encoding="utf-8") as f: json.dump(d,f)
            g2=gate(); self.assertNotEqual(g2.returncode,0)
            self.assertIn("internal content from account-brief.json (TPID: '7654321')",g2.stdout); self.assertIn("Avery Quinn",g2.stdout)


    def test_a_customer_name_that_contains_the_example_name_is_swapped_once(self):
        # both editions: a name that contains the example's name or short name ("Contoso") is replaced in one pass, never again
        import subprocess, sys, tempfile
        for name, twice in (("Contoso Health Plans", ("Plans Health", "Plans Plans")), ("Contoso Manufacturing", ("Manufacturing Manufacturing",))):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                subprocess.run([sys.executable,os.path.join(HERE,"scaffold.py"),"--customer",name,"--out",tmp],check=True,capture_output=True)
                both=json.dumps(load(os.path.join(tmp,"demo.json")),ensure_ascii=False)+json.dumps(load(os.path.join(tmp,"guide.json")),ensure_ascii=False)
                self.assertIn(name,both)
                for t in twice: self.assertNotIn(t,both)

    def test_wrong_data_shape_is_named(self):
        d=load(os.path.join(HERE,"example-demo.json"))
        self.assertFalse(any("data shape" in e for e in quality_gate(d)[0]))
        d["fabricIQ"]["models"][0]["reports"]=["Daily dashboard"]
        d["iqx"]["kgHow"]["lanes"]=["not an object"]
        errs=[e for e in quality_gate(d)[0] if "data shape" in e]
        self.assertTrue(errs and "fabricIQ.models[0].reports[0]" in errs[0] and "iqx.kgHow.lanes" in errs[0])

    def test_landscape_dashboards_name_their_model_by_id(self):
        from build_demo import check_iqx
        d=load(os.path.join(HERE,"example-demo.json")); LS=d["iqx"]["estate"]["landscape"]
        self.assertFalse([w for w in check_iqx(copy.deepcopy(d))[1] if "landscape" in w])
        m=LS["models"][1]; LS["dashboards"][2]["model"]=m["name"]; LS["dashboards"][1]["model"]="Not a model"; m["mode"][0]="Direct Lake"
        errs,warns=check_iqx(d)
        self.assertTrue(any("dashboards[2].model" in w and m["id"] in w for w in warns))
        self.assertTrue(any("dashboards[1].model" in e for e in errs))
        self.assertTrue(any("models[1].mode[0]" in w for w in warns))

    def test_copilot_studio_is_never_described_as_built_on_foundry_agents(self):
        from build_demo import wording_warnings
        d=load(os.path.join(HERE,"example-demo.json"))
        self.assertFalse([w for w in wording_warnings(d) if "Copilot Studio agent" in w])
        for text in ("Copilot Studio runs it for the makers, on top of the trusted Foundry agents.",
                     "Makers build it in Copilot Studio on top of the Foundry agents.",
                     "A Copilot Studio agent built on connected Foundry agents."):
            x=copy.deepcopy(d); x["meta"]["subtitle"]=text
            self.assertTrue([w for w in wording_warnings(x) if "Copilot Studio agent" in w], text)


if __name__=="__main__":
    unittest.main()

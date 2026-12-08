"""Focused tests for discovery.py: python3 test_discovery.py (run from this folder)."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import discovery as D  # noqa: E402

EXAMPLE = D.load(os.path.join(HERE, "example-brief.json"))


def errors(b, partial=False):
    return D.check_brief(b, partial)[0]


class DiscoveryTests(unittest.TestCase):
    def test_example_is_clean_and_scores_are_stable(self):
        errs, warns = D.check_brief(copy.deepcopy(EXAMPLE))
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        top = min(s["useCases"], key=lambda u: u["rank"])
        self.assertEqual((top["id"], top["score"]), ("u1", 96))
        self.assertEqual(sorted(u["rank"] for u in s["useCases"]), list(range(1, len(s["useCases"]) + 1)))
        self.assertEqual(D.score_brief(copy.deepcopy(s))["useCases"], s["useCases"])

    def test_scoring_buckets_and_formula(self):
        self.assertEqual([D.bucket(x, D.FREQ_CUTS) for x in (0, 4, 12, 30, 60)], [1, 2, 3, 4, 5])
        b = copy.deepcopy(EXAMPLE)
        u = b["useCases"][0]
        u["ratings"]["data"]["value"] = 1
        f = D.score_brief(b)["useCases"][0]
        self.assertEqual(f["factors"]["data"], 1)
        self.assertLess(f["score"], 96)

    def test_links_between_ids_are_checked(self):
        b = copy.deepcopy(EXAMPLE)
        b["useCases"][1]["patterns"].append("p42")
        b["patterns"][0]["systems"].append("s42")
        b["chosen"]["alternatives"].append("u1")
        b["useCases"][2]["evolution"].reverse()
        e = " | ".join(errors(b))
        for want in ("unknown pattern p42", "unknown system s42", "lists the chosen use case", "the five stages in order"):
            self.assertIn(want, e)

    def test_schema_names_unknown_and_missing_fields(self):
        b = copy.deepcopy(EXAMPLE)
        b["useCases"][0]["sahpe"] = b["useCases"][0].pop("shape")
        b["label"] = "Measured results"
        e = " | ".join(errors(b))
        self.assertIn("did you mean shape", e)
        self.assertIn("$.useCases[0].shape: required", e)
        self.assertIn("$.label: must be", e)

    def test_privacy_rules(self):
        b = copy.deepcopy(EXAMPLE)
        cl = b["signals"]["mail"]["clusters"]
        cl[0]["theme"] = "Follow-ups to jane.doe@fabrikam.com about the 8D"
        cl[1]["theme"] = "Scorecard from https://contoso.sharepoint.com/sites/sq/Shared%20Documents/x.xlsx"
        cl[2]["theme"] = "Requests that say \u201cplease send the photos and the lot numbers today\u201d"
        cl[3]["theme"] = "Notes on a performance improvement plan for an engineer"
        b["patterns"][0]["roles"][0] = "Jordan Ellis"
        b["signals"]["documents"]["items"][0]["title"] = "Item AAMkAGI2THVSAAA=AAMkAGI2THVSAAA="
        errs, warns = D.check_brief(b)
        e = " | ".join(errs)
        for want in ("an email address", "a link into your Microsoft 365 tenant", "a quote of 9 words", "performance improvement plan", "item id"):
            self.assertIn(want, e)
        self.assertTrue(any("looks like a person's name" in w for w in warns))
        self.assertFalse(any("looks like a person's name" in w for w in D.check_brief(copy.deepcopy(EXAMPLE))[1]))

    def test_consent_and_process_rules(self):
        b = copy.deepcopy(EXAMPLE)
        b["run"]["mode"] = "work-iq"
        b["run"]["consent"]["confirmed"] = False
        b["chosen"]["process"]["today"][0]["elapsed"] = 5
        e = " | ".join(errors(b))
        self.assertIn("must say yes", e)
        self.assertIn("elapsed (5) is shorter", e)

    def test_partial_brief_and_prompts(self):
        b = copy.deepcopy(EXAMPLE)
        b.pop("chosen")
        self.assertTrue(any("$.chosen" in x for x in errors(b)))
        self.assertEqual(errors(b, partial=True), [])
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        chosen, other = D.build_prompt(s), D.build_prompt(s, "u3")
        self.assertIn("iq-experience-builder", chosen)
        self.assertIn("scaffold.py --brief", chosen)
        self.assertIn("Supplier corrective action follow-through", chosen)
        self.assertIn("iq-use-case-discovery", other)
        self.assertIn("Weekly supplier scorecard", other)

    def test_report_embeds_the_data_safely(self):
        if not os.path.exists(os.path.join(HERE, "report-template.html")):
            self.skipTest("report-template.html is not here yet")
        b = copy.deepcopy(EXAMPLE)
        b["signals"]["mail"]["clusters"][0]["theme"] = "</script><script>alert(1)</script>"
        out, s = D.report_html(b, False)
        self.assertEqual(out.count('id="discovery-data"'), 1)
        self.assertNotIn("</script><script>alert(1)", out)
        start = out.index('id="discovery-data"')
        body = out[out.index(">", start) + 1:out.index("</script>", start)]
        data = json.loads(body)
        self.assertEqual(data["brief"]["signals"]["mail"]["clusters"][0]["theme"], "</script><script>alert(1)</script>")
        self.assertEqual(set(data["prompts"]), {u["id"] for u in b["useCases"]})
        self.assertEqual([x["stage"] for x in data["stages"]], D.STAGES)
        b["organization"]["short"] = "Contoso __DISCOVERY_DATA__"  # a token inside the brief stays text
        out, _ = D.report_html(b, False)
        title = out[out.index("<title>"):out.index("</title>")]
        self.assertIn("Contoso __DISCOVERY_DATA__", title)
        self.assertNotIn('"brief"', title)

    def test_new_writes_a_brief_that_check_completes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "b.json")
            D.main(["new", "--org", "Fabrikam", "--role", "Service Desk Lead", "--out", out, "--date", "2026-11-30"])
            b = D.load(out)
            self.assertEqual((b["run"]["window"]["from"], b["run"]["consent"]["confirmed"]), ("2026-10-31", False))
            e = " | ".join(errors(b, partial=True))
            self.assertIn("$.patterns: 0 items", e)
            self.assertIn("must say yes", e)

    def test_copilot_readiness_from_the_four_checks(self):
        ready = {"chat": "yes", "powerBI": "to-check", "approved": "to-check", "prepared": "yes"}
        self.assertEqual(D.copilot_status(ready), "ready")
        self.assertEqual(D.copilot_status(dict(ready, prepared="no", approved="no")), "needs-prep")
        self.assertEqual(D.copilot_status(dict(ready, prepared="no")), "to-check")  # approval not seen: never guessed
        self.assertEqual(D.copilot_status({"chat": "no", "powerBI": "no", "approved": "yes", "prepared": "yes"}), "not-available")
        self.assertEqual(D.copilot_status({"chat": "to-check", "powerBI": "no", "approved": "no", "prepared": "no"}), "to-check")
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        self.assertEqual([m["copilot"]["status"] for m in D.models_of(s)], ["ready", "needs-prep", "to-check", "not-available"])
        b = copy.deepcopy(EXAMPLE)
        b["signals"]["semanticModels"]["items"][0]["copilot"]["status"] = "not-available"
        self.assertTrue(any("copilot.status" in w for w in D.check_brief(b)[1]))

    def test_grounding_and_starter_skill_rules(self):
        b = copy.deepcopy(EXAMPLE)
        b["useCases"][0]["grounding"]["models"].append("b42")
        b["useCases"][0]["grounding"]["content"].append("r42")
        b["skills"][1]["name"] = b["skills"][0]["name"]
        b["skills"][2]["uses"]["models"] = ["b9"]
        b["skills"][3]["useCase"] = "u9"
        b["skills"][4]["description"] = "x" * 1001
        e = " | ".join(errors(b))
        for want in ("unknown semantic model b42", "unknown content r42", "is also k1's name", "$.skills[2].uses.models: unknown semantic model b9",
                     "$.skills[3].useCase: unknown use case u9", "$.skills[4].description: 1001 characters; keep it to 1000"):
            self.assertIn(want, e)
        b = copy.deepcopy(EXAMPLE)
        b["skills"][0]["steps"][0] = "Open SQ Scorecard v3 in QA Analytics - Prod"  # the tenant's own names, in a skill people share
        b["skills"] += [dict(copy.deepcopy(b["skills"][0]), id=f"k{9 + i}", name=f"extra-skill-{i}") for i in range(2)]
        w = " | ".join(D.check_brief(b)[1])
        self.assertIn("names the semantic model name 'SQ Scorecard v3'", w)
        self.assertIn("names the semantic model workspace 'QA Analytics - Prod'", w)
        self.assertIn("use case u1 has 5 starter skills", w)
        b["skills"] += [dict(copy.deepcopy(b["skills"][0]), id=f"k{11 + i}", name=f"more-skill-{i}") for i in range(4)]
        self.assertIn("use case u1 has 9 starter skills", " | ".join(errors(b)))  # the Demo Guide stops above 8
    def test_older_brief_without_the_new_parts_still_checks_and_reports(self):
        b = copy.deepcopy(EXAMPLE)
        for k in ("semanticModels", "content"):
            b["signals"].pop(k)
        b.pop("skills")
        for u in b["useCases"]:
            u.pop("grounding")
        self.assertEqual(D.check_brief(b), ([], []))
        if os.path.exists(os.path.join(HERE, "report-template.html")):
            out, _ = D.report_html(b, False)
            start = out.index('id="discovery-data"')
            data = json.loads(out[out.index(">", start) + 1:out.index("</script>", start)])
            self.assertEqual((data["skills"], data["skillMd"]), ([], {}))

    def test_starter_skills_are_written_ready_to_upload(self):
        sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "..")))
        try:
            import cowork_limits
        except ImportError:
            cowork_limits = None
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        r = D.resolve_skill(s, s["skills"][2])
        md = D.skill_md(r)
        self.assertTrue(md.startswith("---\nname: supplier-hold-brief\ndescription: \""))
        self.assertIn("- Power BI semantic model: SQ Scorecard v3 (ready for Copilot)", md)
        g = D.skill_md(D.resolve_skill(s, s["skills"][2], generic=True))
        self.assertIn("- Power BI semantic model: a supplier quality semantic model (ready for Copilot)", g)
        self.assertNotIn("SQ Scorecard v3", g)
        with tempfile.TemporaryDirectory() as tmp:
            brief = os.path.join(tmp, "b.json")
            D.save(EXAMPLE, brief)
            D.main(["skills", brief, os.path.join(tmp, "out"), "--use-case", "u1"])
            names = sorted(os.listdir(os.path.join(tmp, "out")))
            self.assertEqual(names, ["8d-response-review", "supplier-8d-chaser", "supplier-hold-brief"])
            for n in names:
                with open(os.path.join(tmp, "out", n, "SKILL.md"), encoding="utf-8") as f:
                    text = f.read()
                self.assertIn(f"\nname: {n}\n", text)
                if cowork_limits:  # the description as Microsoft 365 reads it: the YAML value, within 1,000 characters
                    stats, bad = cowork_limits.measure(os.path.join(tmp, "out", n))
                    self.assertEqual(bad, [])
                    self.assertEqual(stats["descriptionChars"], len(next(k for k in EXAMPLE["skills"] if k["name"] == n)["description"]))
            # the report's Copy all JSON, after an edit: an over-long description is refused, a fixed one is written
            edited = {"kind": D.SKILLS_KIND, "version": 1, "skills": [dict(r, description="y" * 1001)]}
            path = os.path.join(tmp, "edited.json")
            D.save(edited, path)
            with self.assertRaises(SystemExit):
                D.main(["skills", path, os.path.join(tmp, "edited")])
            self.assertFalse(os.path.exists(os.path.join(tmp, "edited", r["name"])))
            edited["skills"][0]["description"] = "Brings the hold evidence together. Use when you ask to \"prepare the hold decision\"."
            D.save(edited, path)
            D.main(["skills", path, os.path.join(tmp, "edited")])
            with open(os.path.join(tmp, "edited", r["name"], "SKILL.md"), encoding="utf-8") as f:
                self.assertIn('description: "Brings the hold evidence together. Use when you ask to \\"prepare the hold decision\\"."', f.read())

    def test_prompt_names_the_grounding_in_plain_words_only(self):
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        p = D.build_prompt(s)
        self.assertIn("Grounded in: an incoming inspection semantic model (Copilot can use it; needs prep for AI)", p)
        self.assertIn("Starter skills: supplier-8d-chaser (Chase an overdue 8D)", p)
        for private in ("SQ Scorecard v3", "Incoming Inspection", "QA Analytics", "Supplier 8D responses"):
            self.assertNotIn(private, p)

    def test_links_follow_the_shared_word_rule_and_stated_links_win(self):
        title = "Weekly supplier scorecard assembled by hand"
        self.assertEqual(D.shared_words("Supplier scorecard workbook", title, title), ["supplier", "scorecard"])
        self.assertIsNone(D.shared_words("Supplier visit notes", title, title))  # one shared word
        self.assertIsNone(D.shared_words("rebuild the export", "Escapes handed over: rebuild export", "Escapes handed over"))  # none in the name
        R = D.reasoning(D.score_brief(copy.deepcopy(EXAMPLE)))
        self.assertEqual(R["links"]["w1"], [{"pattern": "p2", "matched": ["supplier", "scorecard"]}])
        self.assertNotIn("q2", R["links"])  # shares no two words with a pattern: "no pattern yet"
        b = copy.deepcopy(EXAMPLE)
        b["signals"]["workbooks"]["items"][0]["patterns"] = ["p5"]
        R = D.reasoning(D.score_brief(b))
        self.assertEqual(R["links"]["w1"], [{"pattern": "p5"}])
        e = next(x for x in R["edges"] if x["from"] == "S:workbooks" and x["to"] == "P:p5")
        self.assertEqual((e["kind"], e.get("matched")), ("stated", None))
        b["signals"]["workbooks"]["items"][0]["patterns"] = ["p42"]
        self.assertIn("$.signals.workbooks.items[0].patterns: unknown pattern p42", errors(b))

    def test_team_lens_is_opt_in_and_needs_three_people(self):
        b = copy.deepcopy(EXAMPLE)
        T = b["signals"]["team"]
        T["themes"][0]["people"] = 2
        T["themes"][1]["where"] = ["team-channel", "one-to-one"]
        T["themes"][2]["where"] = ["team-channel", "team-channel"]
        T["themes"][3]["people"] = 7
        e = " | ".join(errors(b))
        for want in ("themes[0].people: 2 is below 3", '"one-to-one" is not one of', "themes[2].where: each item once", "7 people in a team of 6"):
            self.assertIn(want, e)
        b = copy.deepcopy(EXAMPLE)
        b["signals"]["team"]["optIn"] = False
        b["run"]["consent"]["sources"] = [x for x in b["run"]["consent"]["sources"] if "team" not in x.lower()]
        e = " | ".join(errors(b))
        self.assertIn("$.signals.team.optIn: must be true", e)
        self.assertIn("the team lens is off by default", e)
        R = D.reasoning(D.score_brief(copy.deepcopy(EXAMPLE)))
        self.assertEqual((R["team"]["size"], R["team"]["heldBack"], len(R["team"]["themes"])), (6, 1, 5))
        self.assertTrue(all(x.get("lens") == "team" for x in R["edges"] if x["from"] == "S:team"))
        b = copy.deepcopy(EXAMPLE)
        del b["signals"]["team"]
        R = D.reasoning(D.score_brief(b))
        self.assertIsNone(R["team"])
        self.assertNotIn("team", [s["id"] for s in R["sources"]])

    def test_growth_path_follows_what_ships(self):
        s = D.score_brief(copy.deepcopy(EXAMPLE))
        R = D.reasoning(s)
        text = json.dumps(R, ensure_ascii=False)
        for gone in ("Accelerator", "Dev Pack", "make-it-real"):
            self.assertNotIn(gone, text)
        for u in s["useCases"]:
            G = R["growth"][u["id"]]
            self.assertEqual([x["step"] for x in G], ["Start now", "Add the next IQ", "Scale with agents", "Make it real"])
            self.assertEqual(G[2]["learn"], ["hosted", u["orchestration"], "approvals"])
            self.assertEqual([p["name"] for p in G[3]["paths"]], ["Rapid prototyping", "Spec-driven development"])
            self.assertEqual(R["growthMeta"][u["id"]]["build"], D.BUILD_STAGE[u["shape"]])
        self.assertEqual(R["growth"]["u1"][0]["iq"], ["work", "fabric"])  # grounded in a model Copilot can answer from
        self.assertEqual(R["focus"], "u1")
        b = copy.deepcopy(EXAMPLE)
        b["run"]["mode"] = "interview"
        R = D.reasoning(D.score_brief(b))
        self.assertEqual(R["iqmap"]["work"]["status"], "next")
        self.assertNotIn("work", R["growth"]["u1"][0]["iq"])
        b["useCases"][0].pop("orchestration")
        self.assertEqual(D.reasoning(D.score_brief(b))["growth"]["u1"][2]["learn"], ["hosted", "approvals"])

    def test_fabric_note_only_without_a_model_copilot_can_answer_from(self):
        self.assertNotIn("suggest", D.reasoning(D.score_brief(copy.deepcopy(EXAMPLE)))["iqmap"]["fabric"])
        b = copy.deepcopy(EXAMPLE)
        for m in b["signals"]["semanticModels"]["items"]:
            m["copilot"].update(chat="no", powerBI="no")
        F = D.reasoning(D.score_brief(b))["iqmap"]["fabric"]
        self.assertEqual(F["status"], "off")
        self.assertTrue(F["suggest"]["text"].startswith("You rebuild 3 workbooks again and again"))
        self.assertNotIn("license", json.dumps(F).lower())  # the license is never inferred: the report quotes Learn's prerequisites
        with open(os.path.join(HERE, "report-template.html"), encoding="utf-8") as f:
            t = f.read()
        for quote in ("Fabric IQ brings Power BI data answers directly into Microsoft 365 Copilot Chat.",
                      "Basic licenses support Fabric IQ through the Microsoft Copilot entry points embedded in Power BI and Fabric.",
                      "The user doesn\\'t need access to Copilot in Fabric.",
                      "Hosted agents are containerized agentic AI applications that run on Agent Service.",
                      "Agents can use approval-required tools that pause the workflow for human review before execution."):
            self.assertIn(quote, t)


if __name__ == "__main__":
    unittest.main()

import copy
import tempfile
import unittest
from pathlib import Path

from inkui.common import InkuiError, read_json, loads, digest
from inkui.validation import validate_bank, validate_item, normalized, number, content_digest
from inkui.exams import build_exam, student_exam, printable
from inkui.grading import grade, student_result
from inkui.generation import approve_item, generate_multiplications
from inkui.adapters.ekole import import_ekole
from inkui.adapters.semantik import feedback_candidate
from inkui.storage import Store

ROOT = Path(__file__).resolve().parents[1]


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.bank = read_json(ROOT / "examples/demo-bank.json")
        self.plan = read_json(ROOT / "examples/demo-blueprint.json")
        self.exam = build_exam(self.bank, self.plan)
        self.attempt = read_json(ROOT / "examples/demo-attempt.json")
        self.reviews = read_json(ROOT / "examples/demo-reviews.json")

    def test_reproducible_assembly(self):
        self.assertEqual(self.exam, build_exam(copy.deepcopy(self.bank), copy.deepcopy(self.plan)))

    def test_different_seed_changes_identity(self):
        self.assertNotEqual(self.exam["exam_id"], build_exam(self.bank, dict(self.plan, seed="other"))["exam_id"])

    def test_coverage_failure(self):
        self.plan["sections"][0]["count"] = 6
        with self.assertRaises(InkuiError): build_exam(self.bank, self.plan)

    def test_drafts_are_not_exams(self):
        for i in self.bank["items"]: i["status"] = "draft"
        with self.assertRaises(InkuiError): build_exam(self.bank, self.plan)

    def test_demo_cannot_be_teaching_exam(self):
        self.plan["scope"] = "teaching"
        with self.assertRaises(InkuiError): build_exam(self.bank, self.plan)

    def test_modified_approval_rejected(self):
        self.bank["items"][0]["scoring"]["correct_ids"] = ["a"]
        with self.assertRaises(InkuiError): validate_bank(self.bank)

    def test_duplicate_question_ids(self):
        self.bank["items"].append(copy.deepcopy(self.bank["items"][0]))
        with self.assertRaises(InkuiError): validate_bank(self.bank)

    def test_invalid_key(self):
        i = self.bank["items"][0]; i["status"] = "draft"; i["scoring"]["correct_ids"] = ["missing"]
        with self.assertRaises(InkuiError): validate_item(i)

    def test_missing_source_hash(self):
        i = self.bank["items"][0]; i["sources"][0]["content_hash"] = "v10"
        with self.assertRaises(InkuiError): validate_item(i)

    def test_rubric_sum_rejected(self):
        i = self.bank["items"][4]; i["status"] = "draft"; i["points"] = 3
        with self.assertRaises(InkuiError): validate_item(i)

    def test_invalid_empty_review_is_not_ignored(self):
        for reviews in ({}, [], ""):
            with self.assertRaises(InkuiError): grade(self.exam, self.attempt, reviews)

    def test_tampered_result_not_projected(self):
        result = grade(self.exam, self.attempt)
        result["items"][0]["status"] = "correct"
        result["score"] = 6
        with self.assertRaises(InkuiError): feedback_candidate(result, "demo-q5")

    def test_student_allowlist(self):
        public = student_exam(self.exam)
        for i in public["items"]:
            self.assertTrue(set(i) <= {"id", "kind", "prompt", "points", "course_ref", "objective_ref", "stimulus", "options", "response_hint"})
        raw = str(public)
        for forbidden in ["correct_ids", "scoring", "feedback", "approval", "upstream_item", "source_refs"]:
            self.assertNotIn(forbidden + "':", raw)

    def test_html_escapes_source(self):
        i = self.bank["items"][0]; i["status"] = "draft"; i["prompt"] = '<script>alert(1)</script>'
        self.bank["items"][0] = approve_item(i, "test", "test", "demo")
        rendered = printable(build_exam(self.bank, self.plan))
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertNotIn('correct_ids', rendered)

    def test_pending_not_zero(self):
        result = grade(self.exam, self.attempt)
        self.assertEqual(result["graded_subtotal"], 4)
        self.assertEqual(result["pending_points"], 2)
        self.assertIsNone(result["score"])
        self.assertIsNone(result["percentage"])

    def test_manual_completes_without_mastery_claim(self):
        result = grade(self.exam, self.attempt, self.reviews)
        self.assertEqual(result["score"], 6)
        self.assertEqual(result["percentage"], 100)
        self.assertEqual(result["mastery_decision"], "not_inferred")

    def test_wrong_single_choice(self):
        self.attempt["answers"]["demo-q1"] = "a"
        self.assertEqual(grade(self.exam, self.attempt)["graded_subtotal"], 3)

    def test_multiple_choice_all_or_nothing(self):
        self.attempt["answers"]["demo-q2"] = ["a", "b", "c"]
        self.assertEqual(grade(self.exam, self.attempt)["graded_subtotal"], 3)

    def test_multiple_choice_order_independent(self):
        self.attempt["answers"]["demo-q2"] = ["a", "b"]
        self.assertEqual(grade(self.exam, self.attempt)["graded_subtotal"], 4)

    def test_invalid_selection_rejected(self):
        for answer in (["a", "a"], ["unknown"], True):
            self.attempt["answers"]["demo-q2"] = answer
            with self.assertRaises(InkuiError): grade(self.exam, self.attempt)

    def test_numeric_nonfinite_and_boolean_rejected(self):
        for answer in ("NaN", "Infinity", True, "4 crayons", "1e100000"):
            self.attempt["answers"]["demo-q3"] = answer
            with self.assertRaises(InkuiError): grade(self.exam, self.attempt)

    def test_numeric_tolerance_boundary(self):
        i = self.bank["items"][2]; i["status"] = "draft"; i["scoring"]["tolerance"] = "0.1"
        self.bank["items"][2] = approve_item(i, "test", "test", "demo")
        exam = build_exam(self.bank, self.plan)
        attempt = dict(self.attempt, exam_id=exam["exam_id"], exam_digest=exam["exam_digest"])
        attempt["answers"]["demo-q3"] = "4,1"
        self.assertEqual(grade(exam, attempt)["graded_subtotal"], 4)
        attempt["answers"]["demo-q3"] = "4.1001"
        self.assertEqual(grade(exam, attempt)["graded_subtotal"], 3)

    def test_accents_are_not_erased(self):
        self.assertNotEqual(normalized("côté", {"case_sensitive": False}), normalized("cote", {"case_sensitive": False}))
        self.assertEqual(normalized("e\u0301", {}), normalized("é", {}))

    def test_empty_responses(self):
        self.attempt["answers"] = {}
        result = grade(self.exam, self.attempt)
        self.assertEqual(result["graded_subtotal"], 0)
        self.assertEqual(result["pending_count"], 1)
        self.assertEqual(sum(r["status"] == "unanswered" for r in result["items"]), 4)

    def test_blank_text_and_numeric_answers_are_unanswered(self):
        # The interface counts whitespace-only input as blank. Grading must agree.
        self.attempt["answers"].update({"demo-q1": "  ", "demo-q2": [],
                                        "demo-q3": " \t ", "demo-q4": "  \n  ",
                                        "demo-q5": "  "})
        result = grade(self.exam, self.attempt)
        self.assertEqual(result["graded_subtotal"], 0)
        self.assertEqual(result["pending_count"], 1)
        self.assertEqual(sum(row["status"] == "unanswered" for row in result["items"]), 4)
        self.assertEqual(next(row for row in result["items"] if row["item_id"] == "demo-q3")["score"], 0)
        self.assertIsNone(result["score"])

    def test_numeric_zero_remains_a_response(self):
        self.attempt["answers"]["demo-q3"] = 0
        result = grade(self.exam, self.attempt)
        row = next(row for row in result["items"] if row["item_id"] == "demo-q3")
        self.assertEqual(row["status"], "incorrect")
        self.assertEqual(row["score"], 0)

    def test_unknown_question_rejected(self):
        self.attempt["answers"]["invented"] = "a"
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt)

    def test_wrong_exam_rejected(self):
        self.attempt["exam_digest"] = "old"
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt)

    def test_tampered_exam_rejected(self):
        self.exam["items"][0]["points"] = 10
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt)

    def test_review_of_different_response_rejected(self):
        self.attempt["answers"]["demo-q5"] = "autre réponse"
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt, self.reviews)

    def test_incomplete_review_rejected(self):
        del self.reviews["items"]["demo-q5"]["criteria_scores"]["verification"]
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt, self.reviews)

    def test_out_of_range_review_rejected(self):
        self.reviews["items"]["demo-q5"]["criteria_scores"]["verification"] = 2
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt, self.reviews)

    def test_review_requires_evidence(self):
        self.reviews["items"]["demo-q5"]["evidence"] = ""
        with self.assertRaises(InkuiError): grade(self.exam, self.attempt, self.reviews)

    def test_release_allowlist(self):
        result = grade(self.exam, self.attempt, self.reviews)
        withheld = student_result(result, False)
        self.assertNotIn("score", withheld)
        self.assertNotIn("items", withheld)
        released = student_result(result, True)
        self.assertNotIn("review", released["items"][0])
        self.assertNotIn("source_refs", str(released))

    def test_import_preserves_original_and_drafts(self):
        path = ROOT / "examples/ekole/BANQUE_ITEMS.json"
        banks, report = import_ekole(path)
        original = read_json(path)
        self.assertEqual(report["item_count"], 10)
        for item, source in zip(banks[0]["items"], original["items"]):
            self.assertEqual(item["upstream_item"], source)
            self.assertEqual(item["status"], "draft")
        with self.assertRaises(InkuiError):
            approve_item(banks[0]["items"][0], "teacher", "review")

    def test_generator_repeatable_and_correct(self):
        template = read_json(ROOT / "examples/multiplication-template.json")
        bank = generate_multiplications(template, "seed", 20)
        self.assertEqual(bank, generate_multiplications(template, "seed", 20))
        for i in bank["items"]:
            a, b = i["generation"]["factors"]
            self.assertEqual(number(i["scoring"]["expected"], "expected"), a * b)
            self.assertEqual(i["status"], "draft")
        with self.assertRaises(InkuiError): generate_multiplications(template, "seed", 65)

    def test_duplicate_json_key_and_nan_rejected(self):
        for raw in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":1e999}'):
            with self.assertRaises(InkuiError): loads(raw)

    def test_semantik_candidate_is_explicitly_unreleased(self):
        candidate = feedback_candidate(grade(self.exam, self.attempt), "demo-q5")
        self.assertEqual(candidate["status"], "profile_not_released")
        self.assertEqual(candidate["communication_request"]["semantic_graph"]["nodes"][1]["concept_ref"], "inkui:outcome/pending_review")

    def test_storage_idempotent_and_no_second_submission(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "db.sqlite3")
            token = store.create(self.exam)["attempt_id"]
            first = store.submit(token, self.attempt)
            self.assertEqual(first, store.submit(token, self.attempt))
            changed = copy.deepcopy(self.attempt); changed["answers"]["demo-q1"] = "a"
            with self.assertRaises(InkuiError): store.submit(token, changed)

    def test_storage_review_hides_then_releases_and_audits(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "db.sqlite3")
            token = store.create(self.exam)["attempt_id"]
            store.submit(token, self.attempt)
            store.review(token, self.reviews)
            self.assertEqual(store.public_result(token)["status"], "awaiting_release")
            store.release(token, "teacher")
            self.assertEqual(store.public_result(token)["score"], 6)
            self.assertEqual([r["event"] for r in store.inspect(token)["audit"]], ["created", "submitted", "reviewed", "released"])

    def test_delayed_release(self):
        with tempfile.TemporaryDirectory() as temp:
            self.plan["feedback_policy"] = "on_release"
            exam = build_exam(self.bank, self.plan)
            attempt = dict(self.attempt, exam_id=exam["exam_id"], exam_digest=exam["exam_digest"])
            store = Store(Path(temp) / "db.sqlite3")
            token = store.create(exam)["attempt_id"]
            self.assertEqual(store.submit(token, attempt)["status"], "awaiting_release")
            self.assertEqual(store.public_result(token)["status"], "awaiting_release")


if __name__ == "__main__":
    unittest.main()

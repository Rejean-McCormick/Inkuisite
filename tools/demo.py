"""Reproduce the complete synthetic exam without a web server."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inkui.common import read_json, write_json
from inkui.exams import build_exam, student_exam, printable
from inkui.grading import grade
from inkui.adapters.semantik import feedback_candidate


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out/demo"
    exam = build_exam(read_json(ROOT / "examples/demo-bank.json"), read_json(ROOT / "examples/demo-blueprint.json"))
    attempt = read_json(ROOT / "examples/demo-attempt.json")
    provisional = grade(exam, attempt)
    complete = grade(exam, attempt, read_json(ROOT / "examples/demo-reviews.json"))
    assert provisional["score"] is None and provisional["pending_count"] == 1
    assert complete["score"] == 6 and complete["max_points"] == 6
    write_json(out / "private/exam.json", exam)
    write_json(out / "private/provisional-result.json", provisional)
    write_json(out / "private/complete-result.json", complete)
    write_json(out / "private/semantik-candidate.json", feedback_candidate(complete, "demo-q5"))
    write_json(out / "student/exam.json", student_exam(exam))
    (out / "student/exam.html").write_text(printable(exam), encoding="utf-8")
    print(f"Démonstration vérifiée : 4 points automatiques, 2 points humains, total 6/6. Sortie : {out}")


if __name__ == "__main__":
    main()

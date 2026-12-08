"""Deterministic grading. A pending human decision is never a numeric zero."""
from decimal import Decimal
from .common import require, digest
from .validation import obj, text, number, normalized
from .exams import verify_exam


def unanswered(value):
    """Treat empty fields consistently with the student interface; preserve 0."""
    return value is None or value == [] or (isinstance(value, str) and not value.strip())


def validate_attempt(exam, attempt):
    obj(attempt, "attempt")
    require(attempt.get("format") == "inkui.attempt/1.0", "Format de tentative inconnu")
    for key in ("exam_id", "exam_digest"):
        require(attempt.get(key) == exam[key], f"Tentative liée à un autre {key}")
    answers = obj(attempt.get("answers"), "answers")
    by_id = {i["id"]: i for i in exam["items"]}
    require(set(answers) <= set(by_id), "Réponse à une question absente de l'examen")
    for item_id, answer in answers.items():
        item = by_id[item_id]
        if unanswered(answer):
            continue
        kind = item["kind"]
        if kind in {"single_choice", "multiple_choice"}:
            chosen = [answer] if kind == "single_choice" else answer
            require(isinstance(chosen, list) and all(isinstance(x, str) for x in chosen), "Choix mal formés")
            require(len(chosen) == len(set(chosen)) and set(chosen) <= {o["id"] for o in item["options"]},
                    "Choix inconnus ou dupliqués")
        elif kind == "numeric":
            number(answer, f"Réponse {item_id}")
        else:
            require(isinstance(answer, str) and len(answer) <= 20000, "Réponse textuelle invalide ou trop longue")
    return answers


def grade(exam, attempt, reviews=None):
    verify_exam(exam)
    answers = validate_attempt(exam, attempt)
    if reviews is None:
        reviews = {"format": "inkui.reviews/1.0", "attempt_digest": digest(attempt), "items": {}}
    obj(reviews, "reviews")
    require(reviews.get("format") == "inkui.reviews/1.0", "Format de revue inconnu")
    require(reviews.get("attempt_digest") == digest(attempt), "Revue liée à une autre tentative")
    decisions = obj(reviews.get("items"), "reviews.items")
    manual_ids = {i["id"] for i in exam["items"] if i["kind"] == "rubric"}
    require(set(decisions) <= manual_ids, "Revue humaine réservée aux questions à grille")
    rows, earned, maximum, pending_points = [], Decimal(0), Decimal(0), Decimal(0)
    for item in exam["items"]:
        item_id, rule = item["id"], item["scoring"]
        answer = answers.get(item_id)
        points = number(item["points"], "points")
        maximum += points
        row = {"item_id": item_id, "objective_ref": item["objective_ref"],
               "max_points": float(points), "source_refs": item["sources"]}
        if item["kind"] == "rubric":
            decision = decisions.get(item_id)
            if decision is None:
                pending_points += points
                row.update(status="pending_review", score=None,
                           feedback="Une personne doit examiner cette production et les critères.",
                           next_step="Compléter la grille avec des observations vérifiables.")
            else:
                obj(decision, "decision")
                for key in ("reviewer", "reason", "evidence", "feedback", "next_step"):
                    text(decision.get(key), f"decision.{key}")
                scores = obj(decision.get("criteria_scores"), "criteria_scores")
                require(set(scores) == {c["id"] for c in rule["criteria"]}, "Tous les critères doivent être évalués")
                subtotal = Decimal(0)
                for criterion in rule["criteria"]:
                    score = number(scores[criterion["id"]], "score de critère")
                    require(0 <= score <= number(criterion["max_points"], "max_points"), "Score hors barème")
                    subtotal += score
                earned += subtotal
                row.update(status="human_reviewed", score=float(subtotal), review=decision,
                           feedback=decision["feedback"], next_step=decision["next_step"])
        else:
            missing = unanswered(answer)
            if missing:
                correct = False
            elif item["kind"] == "single_choice":
                correct = [answer] == rule["correct_ids"]
            elif item["kind"] == "multiple_choice":
                correct = set(answer) == set(rule["correct_ids"])
            elif item["kind"] == "numeric":
                correct = abs(number(answer, "answer") - number(rule["expected"], "expected")) <= number(rule["tolerance"], "tolerance")
            else:
                correct = normalized(answer, rule) in {normalized(x, rule) for x in rule["accepted"]}
            score = points if correct else Decimal(0)
            earned += score
            row.update(status="unanswered" if missing else ("correct" if correct else "incorrect"),
                       score=float(score), feedback=item["feedback"]["correct" if correct else "incorrect"],
                       next_step=item["feedback"]["next_step"])
        rows.append(row)
    pending = sum(r["status"] == "pending_review" for r in rows)
    result = {"format": "inkui.result/1.0", "exam_id": exam["exam_id"], "exam_digest": exam["exam_digest"],
              "attempt_digest": digest(attempt), "status": "provisional" if pending else "complete",
              "score": None if pending else float(earned), "graded_subtotal": float(earned),
              "max_points": float(maximum), "pending_points": float(pending_points),
              "pending_count": pending, "percentage": None if pending else float(earned / maximum * 100),
              "mastery_decision": "not_inferred", "items": rows}
    result["result_digest"] = digest(result)
    return result


def student_result(result, released):
    """Do not expose private evidence, reviewer identity, or feedback before release."""
    if not released:
        return {"exam_id": result["exam_id"], "status": "awaiting_release",
                "message": "Réponses enregistrées. La rétroaction sera publiée par la personne responsable."}
    out = {k: result[k] for k in ("exam_id", "status", "score", "graded_subtotal", "max_points",
                                  "pending_points", "pending_count", "percentage", "mastery_decision")}
    out["items"] = [{k: row[k] for k in ("item_id", "objective_ref", "status", "score", "max_points", "feedback", "next_step")}
                    for row in result["items"]]
    return out

"""Reproducible exam assembly and an explicit student allowlist."""
from copy import deepcopy
import html
from .common import require, digest, canonical
from .validation import validate_bank, obj, text, identifier


def build_exam(bank, blueprint):
    validate_bank(bank)
    obj(blueprint, "blueprint")
    require(blueprint.get("format") == "inkui.blueprint/1.0", "Format de plan inconnu")
    identifier(blueprint.get("id"), "blueprint.id")
    text(blueprint.get("title"), "blueprint.title")
    text(blueprint.get("seed"), "blueprint.seed")
    require(blueprint.get("scope") in {"demo", "teaching"}, "Portée du plan requise")
    require(blueprint.get("feedback_policy") in {"immediate", "on_release"}, "Politique de rétroaction requise")
    sections = blueprint.get("sections")
    require(isinstance(sections, list) and bool(sections), "Sections requises")
    selected, seen = [], set()
    for section in sections:
        obj(section, "section")
        identifier(section.get("objective_ref"), "section.objective_ref")
        objective = section["objective_ref"]
        require(objective not in seen, "Une seule section par objectif")
        seen.add(objective)
        count = section.get("count")
        require(type(count) is int and 0 < count <= 1000, "Nombre d'items invalide")
        candidates = [item for item in bank["items"] if item["objective_ref"] == objective
                      and item["status"] == "approved"
                      and item["approval"]["scope"] == blueprint["scope"]]
        require(len(candidates) >= count, f"Couverture insuffisante pour {objective} : {len(candidates)}/{count} approuvés")
        candidates.sort(key=lambda item: digest([blueprint["seed"], objective, item["id"]]))
        selected.extend(deepcopy(candidates[:count]))
    # Stable hash ranking, not language/runtime-specific pseudo-random shuffle.
    for item in selected:
        if item["kind"] in {"single_choice", "multiple_choice"}:
            item["options"].sort(key=lambda option: digest([blueprint["seed"], item["id"], option["id"]]))
            # Approval applies to authored bank order; keep authored snapshot intact.
            item["display_option_ids"] = [o["id"] for o in item["options"]]
            original = next(i for i in bank["items"] if i["id"] == item["id"])
            item["options"] = deepcopy(original["options"])
    exam = {"format": "inkui.exam-private/1.0", "blueprint": deepcopy(blueprint),
            "bank_digest": digest(bank), "items": selected}
    exam["exam_digest"] = digest(exam)
    exam["exam_id"] = "exam-" + exam["exam_digest"][7:27]
    return exam


def verify_exam(exam):
    obj(exam, "exam")
    require(exam.get("format") == "inkui.exam-private/1.0", "Examen privé requis")
    body = {k: v for k, v in exam.items() if k not in {"exam_id", "exam_digest"}}
    require(exam.get("exam_digest") == digest(body), "Examen modifié : empreinte invalide")
    require(exam.get("exam_id") == "exam-" + exam["exam_digest"][7:27], "Identité d'examen invalide")
    # display_option_ids is presentation metadata, outside the approval body.
    native = []
    for item in exam.get("items", []):
        clean = {k: v for k, v in item.items() if k != "display_option_ids"}
        native.append(clean)
        if "display_option_ids" in item:
            ids = item["display_option_ids"]
            require(len(ids) == len(item["options"]) and set(ids) == {o["id"] for o in item["options"]},
                    "Ordre des choix invalide")
    validate_bank({"format": "inkui.bank/1.0", "id": "snapshot", "title": "Snapshot", "items": native})
    require(all(i["status"] == "approved" and i["approval"]["scope"] == exam["blueprint"]["scope"] for i in native),
            "Examen contenant des items non approuvés")
    return exam


def student_exam(exam):
    verify_exam(exam)
    items = []
    for item in exam["items"]:
        clean = {key: deepcopy(item[key]) for key in
                 ("id", "kind", "prompt", "points", "course_ref", "objective_ref")}
        clean["stimulus"] = item.get("stimulus", "")
        if "options" in item:
            by_id = {o["id"]: o for o in item["options"]}
            clean["options"] = [{"id": oid, "text": by_id[oid]["text"]}
                                for oid in item.get("display_option_ids", by_id)]
        if item["kind"] == "numeric":
            clean["response_hint"] = "Nombre seul, virgule ou point décimal."
        items.append(clean)
    return {"format": "inkui.exam-student/1.0", "exam_id": exam["exam_id"],
            "exam_digest": exam["exam_digest"], "title": exam["blueprint"]["title"],
            "scope": exam["blueprint"]["scope"], "feedback_policy": exam["blueprint"]["feedback_policy"],
            "items": items}


def attempt_template(exam):
    return {"format": "inkui.attempt/1.0", "exam_id": exam["exam_id"],
            "exam_digest": exam["exam_digest"], "answers": {}}


def printable(exam):
    public = student_exam(exam)
    parts = ['<!doctype html><html lang="fr"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Inkuisite · examen</title><style>body{max-width:850px;margin:40px auto;font:18px/1.6 system-ui;color:#173b38;padding:20px}article{break-inside:avoid;border-top:1px solid #bbb;padding:20px 0}pre{white-space:pre-wrap;font:inherit}.response{height:100px;border-bottom:1px solid #bbb}</style>',
             '<h1>' + html.escape(public["title"]) + '</h1>',
             '<p>Inkuisite · ' + html.escape(public["scope"]) + ' · Nom : ____________________</p>']
    for i, item in enumerate(public["items"], 1):
        parts += ['<article><h2>' + str(i) + '. ' + html.escape(item["prompt"]) + '</h2>',
                  '<pre>' + html.escape(item["stimulus"]) + '</pre>']
        for option in item.get("options", []):
            parts.append('<p>□ ' + html.escape(option["text"]) + '</p>')
        if "options" not in item:
            parts.append('<div class="response"></div>')
        parts.append('</article>')
    parts.append('</html>')
    return '\n'.join(parts)

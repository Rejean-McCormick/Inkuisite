"""Generate editor-facing JSON Schema contracts; cross-field rules live in validation.py."""
import json
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
ID = {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}$"}
TEXT = {"type": "string", "minLength": 1}
HASH = {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}
NUM = {"oneOf": [{"type": "number"}, {"type": "string", "pattern": "^[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]+)?$"}]}


def object_schema(properties, required=None, additional=True):
    return {"type": "object", "properties": properties, "required": list(properties) if required is None else required,
            "additionalProperties": additional}


def array(items, minimum=0):
    return {"type": "array", "items": items, "minItems": minimum}


def save(name, body):
    out = {"$schema": "https://json-schema.org/draft/2020-12/schema",
           "$id": f"urn:inkui:schema:{name}:1.0", "title": f"Inkui {name} 1.0", **body}
    (ROOT / "schemas" / (name + ".schema.json")).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    source = object_schema({"kind": {"enum": ["workspace_file", "authored_example", "kristal_projection", "template"]},
                            "ref": TEXT, "content_hash": HASH, "locator": TEXT})
    approval = object_schema({"reviewer": TEXT, "reason": TEXT, "reviewed_at": {"type": "string", "format": "date-time"},
                              "scope": {"enum": ["demo", "teaching"]}, "content_digest": HASH})
    criterion = object_schema({"id": ID, "description": TEXT, "max_points": NUM})
    option = object_schema({"id": ID, "text": TEXT})
    feedback = object_schema({"correct": TEXT, "incorrect": TEXT, "next_step": TEXT})
    item = object_schema({"id": ID, "course_ref": ID, "objective_ref": ID,
                          "kind": {"enum": ["single_choice", "multiple_choice", "numeric", "exact_text", "rubric"]},
                          "status": {"enum": ["draft", "approved"]}, "prompt": TEXT, "stimulus": {"type": "string"},
                          "points": NUM, "sources": array(source, 1), "feedback": feedback,
                          "scoring": {"type": "object"}, "options": array(option, 2), "approval": approval},
                         ["id", "course_ref", "objective_ref", "kind", "status", "prompt", "points", "sources", "feedback", "scoring"])
    item["allOf"] = [{"if": {"properties": {"status": {"const": "approved"}}}, "then": {"required": ["approval"]}}]
    for kinds, scoring in [
        (["single_choice", "multiple_choice"], object_schema({"method": {"const": "all_or_nothing"}, "correct_ids": {**array(ID, 1), "uniqueItems": True}})),
        (["numeric"], object_schema({"expected": NUM, "tolerance": NUM})),
        (["exact_text"], object_schema({"accepted": array(TEXT, 1), "case_sensitive": {"type": "boolean"}, "collapse_whitespace": {"type": "boolean"}})),
        (["rubric"], object_schema({"criteria": array(criterion, 1)}))]:
        then = {"properties": {"scoring": scoring}}
        if "single_choice" in kinds: then["required"] = ["options"]
        item["allOf"].append({"if": {"properties": {"kind": {"enum": kinds}}}, "then": then})
    save("bank", object_schema({"format": {"const": "inkui.bank/1.0"}, "id": ID, "title": TEXT, "items": array(item, 1)}))
    section = object_schema({"objective_ref": ID, "count": {"type": "integer", "minimum": 1, "maximum": 1000}})
    blueprint = object_schema({"format": {"const": "inkui.blueprint/1.0"}, "id": ID, "title": TEXT, "seed": TEXT,
                               "scope": {"enum": ["demo", "teaching"]}, "feedback_policy": {"enum": ["immediate", "on_release"]},
                               "sections": array(section, 1)})
    save("blueprint", blueprint)
    save("exam-private", object_schema({"format": {"const": "inkui.exam-private/1.0"}, "exam_id": ID, "exam_digest": HASH,
                                         "bank_digest": HASH, "blueprint": blueprint, "items": array(item, 1)}))
    public_item = object_schema({k: deepcopy(item["properties"][k]) for k in
                                 ("id", "course_ref", "objective_ref", "kind", "prompt", "stimulus", "points", "options")},
                                ["id", "course_ref", "objective_ref", "kind", "prompt", "stimulus", "points"], False)
    public_item["properties"]["response_hint"] = TEXT
    public = object_schema({"format": {"const": "inkui.exam-student/1.0"}, "exam_id": ID, "exam_digest": HASH,
                            "title": TEXT, "scope": {"enum": ["demo", "teaching"]}, "feedback_policy": {"enum": ["immediate", "on_release"]},
                            "items": array(public_item, 1)}, additional=False)
    save("exam-student", public)
    answer = {"oneOf": [{"type": "string"}, {"type": "number"}, {"type": "null"}, {**array(ID), "uniqueItems": True}]}
    save("attempt", object_schema({"format": {"const": "inkui.attempt/1.0"}, "exam_id": ID, "exam_digest": HASH,
                                    "answers": {"type": "object", "additionalProperties": answer}}))
    decision = object_schema({"reviewer": TEXT, "reason": TEXT, "evidence": TEXT, "feedback": TEXT, "next_step": TEXT,
                              "criteria_scores": {"type": "object", "minProperties": 1, "additionalProperties": NUM}})
    save("reviews", object_schema({"format": {"const": "inkui.reviews/1.0"}, "attempt_digest": HASH,
                                    "items": {"type": "object", "additionalProperties": decision}}))
    row = object_schema({"item_id": ID, "objective_ref": ID, "max_points": {"type": "number", "exclusiveMinimum": 0},
                         "score": {"type": ["number", "null"]}, "status": {"enum": ["correct", "incorrect", "unanswered", "pending_review", "human_reviewed"]},
                         "feedback": TEXT, "next_step": TEXT, "source_refs": array(source, 1)})
    result = object_schema({"format": {"const": "inkui.result/1.0"}, "exam_id": ID, "exam_digest": HASH,
                            "attempt_digest": HASH, "status": {"enum": ["provisional", "complete"]},
                            "score": {"type": ["number", "null"]}, "graded_subtotal": {"type": "number", "minimum": 0},
                            "max_points": {"type": "number", "exclusiveMinimum": 0}, "pending_points": {"type": "number", "minimum": 0},
                            "pending_count": {"type": "integer", "minimum": 0}, "percentage": {"type": ["number", "null"], "minimum": 0, "maximum": 100},
                            "mastery_decision": {"const": "not_inferred"}, "items": array(row, 1), "result_digest": HASH})
    save("result", result)
    print("Sept contrats Inkui générés. Invariants croisés : inkui/validation.py, exams.py, grading.py.")


if __name__ == "__main__":
    main()

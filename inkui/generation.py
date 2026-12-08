"""A bounded, reproducible authored template. No free-text knowledge inference."""
from datetime import datetime, timezone
from copy import deepcopy
from .common import require, digest
from .validation import validate_bank, validate_item, content_digest, identifier, text


def approve_item(item, reviewer, reason, scope="teaching", reviewed_at=None):
    validate_item(item)
    text(reviewer, "reviewer")
    text(reason, "reason")
    require(scope in {"demo", "teaching"}, "Portée invalide")
    if "upstream_item" in item:
        require(all(c["id"] != "review-required" for c in item["scoring"].get("criteria", [])),
                "Remplacer le barème provisoire et examiner les contraintes source avant approbation")
    out = deepcopy(item)
    out["status"] = "approved"
    out.pop("approval", None)
    out["approval"] = {"reviewer": reviewer, "reason": reason, "scope": scope,
                       "reviewed_at": reviewed_at or datetime.now(timezone.utc).isoformat(),
                       "content_digest": content_digest(out)}
    return validate_item(out)


def generate_multiplications(template, seed, count):
    require(template.get("format") == "inkui.multiplication-template/1.0", "Gabarit non reconnu")
    identifier(template.get("id"), "template.id")
    text(seed, "seed")
    low, high = template.get("min_factor"), template.get("max_factor")
    require(type(low) is int and type(high) is int and 0 <= low <= high <= 100, "Bornes entre 0 et 100 requises")
    require(type(count) is int and 1 <= count <= (high - low + 1) ** 2, "Nombre de variantes impossible")
    pairs = [(a, b) for a in range(low, high + 1) for b in range(low, high + 1)]
    pairs.sort(key=lambda pair: digest([seed, template, pair]))
    items = []
    for a, b in pairs[:count]:
        items.append({"id": f"{template['id']}-{a}-{b}", "course_ref": template["course_ref"],
                      "objective_ref": template["objective_ref"], "status": "draft", "kind": "numeric", "points": 1,
                      "prompt": f"Calcule {a} × {b}.", "stimulus": "",
                      "scoring": {"expected": str(a * b), "tolerance": "0"},
                      "feedback": {"correct": f"{a} × {b} = {a * b}.",
                                   "incorrect": f"Le produit de {a} par {b} est {a * b}.",
                                   "next_step": f"Représente {a} groupes de {b}, puis vérifie le total."},
                      "sources": [{"kind": "template", "ref": template["id"], "content_hash": digest(template),
                                   "locator": f"factors/{a}/{b}"}],
                      "generation": {"algorithm": "integer-multiplication/1", "seed": seed, "factors": [a, b]}})
    return validate_bank({"format": "inkui.bank/1.0", "id": template["id"] + "-bank",
                          "title": "Multiplications · variantes à revoir", "items": items})

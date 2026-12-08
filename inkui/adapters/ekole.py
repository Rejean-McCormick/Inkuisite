"""Read qc.learning-item-bank/1.0 banks without inventing machine answer keys."""
from copy import deepcopy
from pathlib import Path
import zipfile
from ..common import require, loads, bytes_digest
from ..validation import validate_bank, text, identifier


def import_bank(raw, source_ref):
    source = loads(raw.decode("utf-8-sig"))
    require(isinstance(source, dict) and source.get("format") == "qc.learning-item-bank/1.0", "Banque Ekole non reconnue")
    course = source.get("kristal_id")
    identifier(course, "kristal_id")
    require(isinstance(source.get("items"), list) and bool(source["items"]), "Items Ekole absents")
    items = []
    for index, original in enumerate(source["items"]):
        require(isinstance(original, dict), "Item Ekole invalide")
        item_id = original.get("item_id")
        identifier(item_id, "item_id")
        objective = original.get("objectif_id")
        identifier(objective, "objectif_id")
        text(original.get("consigne"), "consigne")
        # Generic review criterion is a placeholder, not a claim about the original rubric.
        items.append({"id": item_id, "course_ref": course, "objective_ref": f"{course}/{objective}",
                      "kind": "rubric", "status": "draft", "points": 1,
                      "prompt": original["consigne"], "stimulus": str(original.get("stimulus") or ""),
                      "scoring": {"criteria": [{"id": "review-required", "description": "Barème à définir à partir des critères et conditions originaux conservés dans upstream_item.", "max_points": 1}]},
                      "feedback": {"correct": "Résultat à établir après observation.",
                                   "incorrect": "Résultat à établir après observation.",
                                   "next_step": str(original.get("feedback") or "Consulter la grille source.")},
                      "sources": [{"kind": "workspace_file", "ref": source_ref,
                                   "content_hash": bytes_digest(raw), "locator": f"/items/{index}"}],
                      "upstream_item": deepcopy(original),
                      "import_notes": ["Aucune validation pédagogique ajoutée.", "Barème provisoire non utilisable avant revue.",
                                       "Les variantes, critères et contraintes originaux doivent être examinés avant approbation."]})
    bank = {"format": "inkui.bank/1.0", "id": course + "-import", "title": "Import à qualifier · " + course,
            "upstream_bank": {k: deepcopy(v) for k, v in source.items() if k != "items"}, "items": items}
    return validate_bank(bank)


def import_ekole(path):
    """Returns banks and an audit report; reads archives in place, never extracts them."""
    path = Path(path)
    banks, report = [], []
    if path.is_dir():
        root = path / "kristals" if (path / "kristals").is_dir() else path
        entries = [(p.relative_to(path).as_posix(), p.read_bytes())
                   for p in sorted(root.glob("*/evaluation/BANQUE_ITEMS.json"))]
    elif path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = sorted(n for n in archive.namelist() if n.endswith("/evaluation/BANQUE_ITEMS.json") and "/kristals/" in "/" + n)
            require(len(names) == len(set(names)), "Archive contenant des chemins dupliqués")
            entries = []
            for name in names:
                require(archive.getinfo(name).file_size <= 10_000_000, "Banque trop volumineuse")
                entries.append((name, archive.read(name)))
    else:
        entries = [(path.name, path.read_bytes())]
    require(bool(entries), "Aucune banque Ekole trouvée")
    ids = set()
    for name, raw in entries:
        bank = import_bank(raw, "ekole-workspace:" + name)
        require(bank["id"] not in ids, "Plusieurs banques portent la même identité")
        ids.add(bank["id"])
        banks.append(bank)
        report.append({"bank_id": bank["id"], "source_path": name, "source_hash": bytes_digest(raw),
                       "items": len(bank["items"]), "approved": 0, "status": "review_required"})
    return banks, {"format": "inkui.import-report/1.0", "banks": report,
                   "bank_count": len(banks), "item_count": sum(len(b["items"]) for b in banks),
                   "automatic_approval": False}

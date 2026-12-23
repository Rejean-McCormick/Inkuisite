"""Import approved teacher observations as draft rubric evidence, never scores."""
from __future__ import annotations

import json
from pathlib import Path


def _provenance(row: dict) -> dict:
    # Historical files do not always include the complete reference. Preserve
    # supplied fields without inferring a session or a version from the mission.
    source = {}
    for field in ('session_id', 'source_version'):
        if field in row:
            value = row[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Provenance de séance invalide")
            source[field] = value
    if 'revision' in row:
        if type(row['revision']) is not int or not 0 <= row['revision'] <= 2**53-1:
            raise ValueError("Révision de séance invalide")
        source['revision'] = row['revision']
    if 'batch' in row:
        batch = row['batch']
        if len(source) != 3 or not isinstance(batch, dict):
            raise ValueError("Provenance du lot incomplète")
        fields = ('number', 'count', 'total_items')
        if not all(type(batch.get(k)) is int for k in fields):
            raise ValueError("Numérotation du lot invalide")
        number, count, total = (batch[k] for k in fields)
        if not (1 <= number <= count and 2 <= count <= total <= 80
                and 1 <= len(row['items']) <= total - count + 1):
            raise ValueError("Taille ou numérotation du lot invalide")
        source['batch'] = {k: batch[k] for k in fields}
    return source


def read_observations(path: Path):
    with path.open('rb') as stream:
        raw = stream.read(400_001)
    if len(raw) > 400_000:
        raise ValueError("Fichier volumineux")
    row = json.loads(raw.decode("utf-8-sig"))
    if (not isinstance(row, dict) or row.get("format") != "orgo.education-reviewed-evidence/1"
            or row.get("automatic_grade") is not False or not isinstance(row.get("items"), list)
            or len(row["items"]) > 80 or not isinstance(row.get("mission_id"), str)
            or (row.get("course_id") is not None and not isinstance(row["course_id"], str))):
        raise ValueError("Export Orgo invalide")
    provenance = _provenance(row)
    items = []
    for item in row["items"]:
        if (not isinstance(item, dict) or item.get("review") != "teacher_accepted"
                or not all(isinstance(item.get(k), str) for k in ("observation", "role", "step_id"))
                or not isinstance(item.get("curriculum_ids"), list)
                or not all(isinstance(c, str) for c in item["curriculum_ids"])):
            raise ValueError("Observation non revue ou invalide")
        items.append({"role": item["role"], "step_id": item["step_id"],
                      "curriculum_ids": item["curriculum_ids"], "observation": item["observation"],
                      "status": "rubric_review_required"})
    return {"format": "inkui.education-observations/1", "mission_id": row["mission_id"],
            "course_id": row.get("course_id"), **provenance, "items": items,
            "grade": None, "automatic_grade": False}

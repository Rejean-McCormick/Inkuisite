"""Import approved teacher observations as draft rubric evidence, never scores."""
from __future__ import annotations
import json
from pathlib import Path
def read_observations(path: Path):
    if path.stat().st_size > 400_000: raise ValueError("Fichier volumineux")
    row=json.loads(path.read_text(encoding="utf-8-sig"))
    if row.get("format")!="orgo.education-reviewed-evidence/1" or row.get("automatic_grade") is not False or not isinstance(row.get("items"),list):
        raise ValueError("Export Orgo invalide")
    items=[]
    for i in row["items"]:
        if i.get("review")!="teacher_accepted" or not isinstance(i.get("observation"),str):
            raise ValueError("Observation non revue")
        items.append({"role":i["role"],"step_id":i["step_id"],"curriculum_ids":i["curriculum_ids"],"observation":i["observation"],"status":"rubric_review_required"})
    return {"format":"inkui.education-observations/1","mission_id":row["mission_id"],"course_id":row["course_id"],"items":items,"grade":None,"automatic_grade":False}

"""python -m inkui --help; all paths are explicit, originals are never overwritten implicitly."""
import argparse
import json
from pathlib import Path
import sys
from .common import InkuiError, read_json, write_json, require, digest
from .validation import validate_bank
from .exams import build_exam, student_exam, printable, attempt_template
from .grading import grade
from .generation import approve_item, generate_multiplications
from .adapters.ekole import import_ekole
from .adapters.semantik import feedback_candidate, render_request
from .storage import Store

ROOT = Path(__file__).resolve().parents[1]
DEMO_ROOT = Path(__file__).resolve().parent / "resources"


def parser():
    p = argparse.ArgumentParser(prog="inkui", description="Inkuisite · fabriquer, corriger et expliquer les examens")
    p.add_argument("--version", action="version", version="Inkuisite 0.1.0")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("validate", help="Valider une banque Inkui")
    c.add_argument("bank")
    c = sub.add_parser("import-ekole", help="Importer un ZIP, un dépôt ou une banque Ekole en brouillons")
    c.add_argument("source"); c.add_argument("--out", required=True)
    c = sub.add_parser("generate", help="Produire des variantes arithmétiques bornées en brouillons")
    c.add_argument("template"); c.add_argument("--seed", required=True); c.add_argument("--count", type=int, required=True); c.add_argument("--out", required=True)
    c = sub.add_parser("approve", help="Enregistrer une revue explicite d'un item")
    c.add_argument("bank"); c.add_argument("--item", required=True); c.add_argument("--reviewer", required=True)
    c.add_argument("--reason", required=True); c.add_argument("--scope", choices=["demo", "teaching"], default="teaching"); c.add_argument("--out", required=True)
    c = sub.add_parser("build", help="Assembler un examen reproductible")
    c.add_argument("bank"); c.add_argument("blueprint"); c.add_argument("--out", required=True)
    c = sub.add_parser("grade", help="Corriger une tentative; laisser les productions ouvertes en attente")
    c.add_argument("exam"); c.add_argument("attempt"); c.add_argument("--reviews"); c.add_argument("--out", required=True)
    c = sub.add_parser("semantik-candidate", help="Projeter le statut d'un item dans une requête SA candidate")
    c.add_argument("result"); c.add_argument("--item", required=True); c.add_argument("--out", required=True)
    c = sub.add_parser("semantik-render", help="Appeler le SDK externe et un RuntimeSet qualifié")
    c.add_argument("request"); c.add_argument("--runtime-root", required=True); c.add_argument("--sa-version", default="1.0.0"); c.add_argument("--out", required=True)
    c = sub.add_parser("serve", help="Ouvrir l'atelier local (127.0.0.1 uniquement)")
    c.add_argument("--bank", default=str(DEMO_ROOT / "demo-bank.json"))
    c.add_argument("--blueprint", default=str(DEMO_ROOT / "demo-blueprint.json"))
    c.add_argument("--db", default="data/inkui.sqlite3"); c.add_argument("--port", type=int, default=8871)
    for command in ("attempts", "inspect-attempt", "review-attempt", "release-attempt"):
        c = sub.add_parser(command)
        c.add_argument("--db", default="data/inkui.sqlite3")
        if command != "attempts": c.add_argument("id")
        if command == "review-attempt": c.add_argument("reviews")
        if command in {"inspect-attempt", "review-attempt"}: c.add_argument("--out", required=True)
        if command == "release-attempt": c.add_argument("--reviewer", required=True)
    return p


def new_directory(path):
    path = Path(path)
    require(not path.exists(), f"Le dossier existe déjà : {path}. Choisir un nouveau dossier pour conserver les versions.")
    return path


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        cmd = args.command
        if cmd == "validate":
            bank = validate_bank(read_json(args.bank))
            print(json.dumps({"valid": True, "items": len(bank["items"]), "approved": sum(i["status"] == "approved" for i in bank["items"])}, ensure_ascii=False))
        elif cmd == "import-ekole":
            out = new_directory(args.out)
            banks, report = import_ekole(args.source)
            for bank in banks:
                # External ids never become paths. Stable digests produce safe filenames.
                write_json(out / ("bank-" + digest(bank)[7:27] + ".json"), bank)
            write_json(out / "import-report.json", report)
            print(f"{report['bank_count']} banques, {report['item_count']} items importés en brouillons : {out}")
        elif cmd == "generate":
            write_json(args.out, generate_multiplications(read_json(args.template), args.seed, args.count))
        elif cmd == "approve":
            bank = validate_bank(read_json(args.bank))
            found = [i for i in bank["items"] if i["id"] == args.item]
            require(len(found) == 1, "Item introuvable")
            approved = approve_item(found[0], args.reviewer, args.reason, args.scope)
            bank["items"] = [approved if i["id"] == args.item else i for i in bank["items"]]
            write_json(args.out, bank)
        elif cmd == "build":
            out = new_directory(args.out)
            exam = build_exam(read_json(args.bank), read_json(args.blueprint))
            write_json(out / "private/exam.json", exam)
            write_json(out / "student/exam.json", student_exam(exam))
            write_json(out / "student/attempt.json", attempt_template(exam))
            (out / "student/exam.html").write_text(printable(exam), encoding="utf-8")
            print(f"{len(exam['items'])} questions · {exam['exam_id']} · {out}")
        elif cmd == "grade":
            result = grade(read_json(args.exam), read_json(args.attempt), read_json(args.reviews) if args.reviews else None)
            write_json(args.out, result)
            print(f"Résultat {result['status']} · {result['pending_count']} correction(s) humaine(s) en attente")
        elif cmd == "semantik-candidate":
            write_json(args.out, feedback_candidate(read_json(args.result), args.item))
        elif cmd == "semantik-render":
            write_json(args.out, render_request(read_json(args.request), args.runtime_root, args.sa_version))
        elif cmd == "serve":
            from .server import serve
            serve(read_json(args.bank), read_json(args.blueprint), args.db, args.port)
        elif cmd == "attempts":
            print(json.dumps(Store(args.db).list_attempts(), ensure_ascii=False, indent=2))
        elif cmd == "inspect-attempt":
            write_json(args.out, Store(args.db).inspect(args.id))
        elif cmd == "review-attempt":
            write_json(args.out, Store(args.db).review(args.id, read_json(args.reviews)))
        elif cmd == "release-attempt":
            Store(args.db).release(args.id, args.reviewer)
            print("Rétroaction publiée pour cette tentative locale.")
        return 0
    except (InkuiError, OSError, KeyError, TypeError) as exc:
        print(f"Inkui : {exc}", file=sys.stderr)
        return 2

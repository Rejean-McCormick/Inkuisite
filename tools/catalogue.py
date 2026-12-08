"""Locate imported banks and validate their structure without promoting drafts."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inkui.common import read_json, require
from inkui.validation import validate_bank


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--path", type=Path, default=ROOT / "content/ekole-review")
    args = parser.parse_args()
    count = 0
    files = sorted(args.path.glob("bank-*.json"))
    require(bool(files), "Aucune banque importée")
    for path in files:
        bank = read_json(path)
        if args.verify:
            validate_bank(bank)
            require(all(i["status"] == "draft" for i in bank["items"]), "Le corpus de référence doit rester en brouillons")
        else:
            print(f"{bank['id']}\t{len(bank['items'])}\t{path}")
        count += len(bank["items"])
    report = read_json(args.path / "import-report.json")
    require(len(files) == report["bank_count"] and count == report["item_count"], "Comptages différents du rapport")
    print(f"{len(files)} banques · {count} items · brouillons conservés")


if __name__ == "__main__":
    main()

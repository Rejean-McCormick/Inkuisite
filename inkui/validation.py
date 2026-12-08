"""Authoritative runtime validation; all unsupported modes fail explicitly."""
from decimal import Decimal, InvalidOperation
import re
import unicodedata
from .common import require, digest

KINDS = {"single_choice", "multiple_choice", "numeric", "exact_text", "rubric"}
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}$")
HASH = re.compile(r"^sha256:[0-9a-f]{64}$")


def obj(value, name):
    require(isinstance(value, dict), f"{name} : objet attendu")
    return value


def text(value, name):
    require(isinstance(value, str) and bool(value.strip()), f"{name} : texte non vide attendu")
    return value


def identifier(value, name):
    text(value, name)
    require(bool(ID.fullmatch(value)), f"{name} : identifiant invalide")


def number(value, name):
    require(not isinstance(value, bool) and isinstance(value, (int, float, str)),
            f"{name} : nombre attendu")
    try:
        # Single decimal comma accepted, no thousands separator or units.
        raw = str(value).strip().replace(",", ".")
        require(bool(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", raw)),
                f"{name} : nombre décimal attendu")
        result = Decimal(raw)
    except InvalidOperation as exc:
        from .common import InkuiError
        raise InkuiError(f"{name} : nombre invalide") from exc
    require(result.is_finite() and abs(result) <= Decimal("1e12") and result.as_tuple().exponent >= -12,
            f"{name} : nombre hors limites (12 décimales, ±10^12)")
    return result


def normalized(value, rule):
    value = unicodedata.normalize("NFC", value)
    if rule.get("collapse_whitespace", False):
        value = " ".join(value.split())
    if rule.get("case_sensitive", True) is False:
        value = value.casefold()
    return value


def content_digest(item):
    return digest({k: v for k, v in item.items() if k != "approval"})


def validate_item(item):
    obj(item, "item")
    for key in ("id", "course_ref", "objective_ref"):
        identifier(item.get(key), key)
    require(item.get("kind") in KINDS, "Type de question inconnu")
    require(item.get("status") in {"draft", "approved"}, "Statut inconnu")
    text(item.get("prompt"), "prompt")
    require(isinstance(item.get("stimulus", ""), str), "stimulus : texte attendu")
    require(number(item.get("points"), "points") > 0, "Points strictement positifs requis")
    sources = item.get("sources")
    require(isinstance(sources, list) and bool(sources), "Au moins une source est requise")
    for source in sources:
        obj(source, "source")
        text(source.get("ref"), "source.ref")
        text(source.get("locator"), "source.locator")
        require(bool(HASH.fullmatch(str(source.get("content_hash", "")))), "Empreinte source requise")
        require(source.get("kind") in {"workspace_file", "authored_example", "kristal_projection", "template"},
                "Type de référence source inconnu")
    feedback = obj(item.get("feedback"), "feedback")
    for key in ("correct", "incorrect", "next_step"):
        text(feedback.get(key), f"feedback.{key}")
    rule = obj(item.get("scoring"), "scoring")
    kind = item["kind"]
    if kind in {"single_choice", "multiple_choice"}:
        options = item.get("options")
        require(isinstance(options, list) and len(options) >= 2, "Deux choix minimum")
        ids, labels = [], []
        for option in options:
            obj(option, "option")
            identifier(option.get("id"), "option.id")
            text(option.get("text"), "option.text")
            ids.append(option["id"])
            labels.append(option["text"].strip())
        require(len(set(ids)) == len(ids) and len(set(labels)) == len(labels), "Choix dupliqués")
        correct = rule.get("correct_ids")
        require(isinstance(correct, list) and bool(correct) and all(isinstance(x, str) for x in correct),
                "correct_ids : liste non vide requise")
        require(len(set(correct)) == len(correct) and set(correct) <= set(ids), "Corrigé QCM invalide")
        require(kind != "single_choice" or len(correct) == 1, "Une seule bonne réponse attendue")
        require(rule.get("method") == "all_or_nothing", "QCM : correction exacte uniquement")
    elif kind == "numeric":
        number(rule.get("expected"), "expected")
        require(number(rule.get("tolerance"), "tolerance") >= 0, "Tolérance négative")
    elif kind == "exact_text":
        accepted = rule.get("accepted")
        require(isinstance(accepted, list) and bool(accepted), "Réponses acceptées requises")
        for value in accepted:
            text(value, "accepted")
        for key in ("case_sensitive", "collapse_whitespace"):
            require(type(rule.get(key)) is bool, f"{key} doit être explicite")
        require(len({normalized(x, rule) for x in accepted}) == len(accepted), "Réponses normalisées dupliquées")
    elif kind == "rubric":
        criteria = rule.get("criteria")
        require(isinstance(criteria, list) and bool(criteria), "Critères requis")
        ids = []
        total = Decimal(0)
        for criterion in criteria:
            obj(criterion, "criterion")
            identifier(criterion.get("id"), "criterion.id")
            text(criterion.get("description"), "criterion.description")
            maximum = number(criterion.get("max_points"), "max_points")
            require(maximum > 0, "Maximum de critère positif requis")
            total += maximum
            ids.append(criterion["id"])
        require(len(set(ids)) == len(ids), "Critères dupliqués")
        require(total == number(item["points"], "points"), "Somme des critères différente du total")
    if item["status"] == "approved":
        approval = obj(item.get("approval"), "approval")
        for key in ("reviewer", "reason", "reviewed_at"):
            text(approval.get(key), f"approval.{key}")
        from datetime import datetime
        try:
            stamp = datetime.fromisoformat(approval["reviewed_at"].replace("Z", "+00:00"))
            require(stamp.tzinfo is not None, "Date d'approbation avec fuseau requise")
        except ValueError:
            require(False, "Date d'approbation ISO invalide")
        require(approval.get("scope") in {"demo", "teaching"}, "Portée d'approbation requise")
        require(approval.get("content_digest") == content_digest(item), "Approbation périmée : contenu modifié")
    return item


def validate_bank(bank):
    obj(bank, "bank")
    require(bank.get("format") == "inkui.bank/1.0", "Format de banque inconnu")
    identifier(bank.get("id"), "bank.id")
    text(bank.get("title"), "bank.title")
    require(isinstance(bank.get("items"), list) and bool(bank["items"]), "Banque vide")
    ids = []
    for item in bank["items"]:
        validate_item(item)
        ids.append(item["id"])
    require(len(set(ids)) == len(ids), "Identifiants d'items dupliqués")
    return bank

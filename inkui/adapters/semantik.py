"""SDK bridge using the facade inspected in the supplied SemantiK snapshot.

Inkui never pretends that authored strings are GF realizations.
The caller supplies an explicit, separately qualified CommunicationRequest.
"""
from ..common import require, InkuiError, digest


def render_request(request, runtime_root, sa_version="1.0.0"):
    require(isinstance(request, dict) and request.get("schema_version") == "1.0", "CommunicationRequest v1.0 requis")
    try:
        from semantik_architect.adapters.inbound.python_sdk.sdk import SemantikArchitect
    except ImportError as exc:
        raise InkuiError("SemantiK absent : installer le snapshot qualifié séparément; aucune substitution linguistique.") from exc
    try:
        client = SemantikArchitect.from_runtime_root(runtime_root, sa_version=sa_version)
        return client.render(request)
    except Exception as exc:
        raise InkuiError(f"SemantiK a refusé la réalisation : {exc}") from exc


def feedback_candidate(result, item_id):
    """Structural candidate only: no claim of a released Inkui GF profile."""
    require(result.get("format") == "inkui.result/1.0", "Résultat Inkui requis")
    require(result.get("result_digest") == digest({k: v for k, v in result.items() if k != "result_digest"}),
            "Empreinte du résultat invalide")
    rows = [row for row in result["items"] if row["item_id"] == item_id]
    require(len(rows) == 1, "Item de résultat introuvable")
    row = rows[0]
    request = {
        "schema_version": "1.0", "request_id": "inkui:" + result["result_digest"][7:27] + ":" + item_id,
        "semantic_graph": {"graph_id": "inkui-feedback", "nodes": [
            {"id": "item", "kind": "entity_ref", "external_ref": "inkui:item/" + item_id},
            {"id": "outcome", "kind": "concept_ref", "concept_ref": "inkui:outcome/" + row["status"]}],
            "statements": [{"id": "assessment", "predicate_ref": "inkui:predicate/has-assessment-outcome",
                            "arguments": [{"role_ref": "semantic-role:target", "value_id": "item"},
                                          {"role_ref": "semantic-role:outcome", "value_id": "outcome"}],
                            "polarity": "positive", "source_refs": [result["result_digest"]]}]},
        "obligations": [{"obligation_id": "state-outcome", "semantic_refs": ["assessment"],
                         "force": "ASSERT", "ordering": "FIXED", "source_refs": [result["result_digest"]]}],
        "supporting_context": [],
        "context": {"target_language": "fr", "target_locale": "fr-CA", "channel": "app", "register": "pedagogical"},
        "constraints": {"allowed_block_kinds": ["utterance", "notice"], "opening_policy": "forbidden",
                        "closing_policy": "forbidden", "list_policy": "forbidden", "output_format": "structured"},
        "capability_profile": "inkui-feedback-1"}
    return {"format": "inkui.semantik-candidate/1.0", "status": "profile_not_released",
            "scope": "Outcome only; authored explanation and remediation are not semantically projected in v0.1.",
            "communication_request": request}

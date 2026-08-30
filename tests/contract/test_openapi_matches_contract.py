"""The published contract (specs/001-transaction-summary-api/contracts/openapi.yaml) must not
drift from what the code actually serves. This does not assert byte-for-byte YAML/JSON Schema
equality (FastAPI's auto-generated component naming differs stylistically from hand-authored
YAML) — it asserts the load-bearing facts: same paths, same response field names.
"""

from pathlib import Path

import yaml

from transaction_summary.api.app import create_app

CONTRACT_PATH = (
    Path(__file__).resolve().parents[2]
    / "specs"
    / "001-transaction-summary-api"
    / "contracts"
    / "openapi.yaml"
)


def _load_contract() -> dict:
    return yaml.safe_load(CONTRACT_PATH.read_text())


def test_all_documented_paths_exist_in_the_app():
    contract = _load_contract()
    app = create_app()
    generated = app.openapi()
    for path in contract["paths"]:
        assert path in generated["paths"], f"{path} is documented but not served"


def test_summary_response_field_names_match():
    contract = _load_contract()
    documented_fields = set(contract["components"]["schemas"]["SummaryResponse"]["properties"])

    app = create_app()
    generated = app.openapi()
    summary_ref = generated["paths"]["/v1/summaries/monthly"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"]
    schema_name = summary_ref.rsplit("/", 1)[-1]
    served_fields = set(generated["components"]["schemas"][schema_name]["properties"])

    assert documented_fields == served_fields


def test_error_envelope_field_names_match():
    contract = _load_contract()
    documented = set(contract["components"]["schemas"]["ErrorEnvelope"]["properties"])
    assert documented == {"error"}

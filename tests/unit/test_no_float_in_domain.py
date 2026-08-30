import ast
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "src" / "transaction_summary" / "domain"


def _uses_float_literal_or_builtin(tree: ast.AST) -> list[str]:
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "float":
            hits.append("float builtin referenced")
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            hits.append(f"float literal {node.value!r}")
    return hits


def test_no_float_anywhere_in_domain_package():
    violations = []
    for path in DOMAIN_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for hit in _uses_float_literal_or_builtin(tree):
            violations.append(f"{path.name}: {hit}")
    assert not violations, "float found in domain package:\n" + "\n".join(violations)

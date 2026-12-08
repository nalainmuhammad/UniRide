"""
UniRide — Automated Requirements Traceability Matrix (RTM) Engine (SE Feature)
Scans codebase via AST to discover `@requirement("REQ-ID")` decorators across
both production code and automated tests, generating a verified traceability matrix.
"""

import ast
from pathlib import Path
from typing import Any, Dict, List


def requirement(req_id: str, description: str = ""):
    """Decorator tagging a class, method, view, or test to a proposal requirement."""
    def decorator(obj: Any) -> Any:
        obj.__requirement_id__ = req_id
        obj.__requirement_desc__ = description
        return obj
    return decorator


class TraceabilityScanner:
    """AST-based scanner mapping source code and test functions to proposal requirements."""

    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.matrix: Dict[str, List[Dict[str, Any]]] = {}

    def scan(self) -> Dict[str, List[Dict[str, Any]]]:
        self.matrix = {}
        for py_file in sorted(self.root_dir.rglob("*.py")):
            if any(part in py_file.parts for part in ("migrations", "venv", ".venv", ".git", "__pycache__")):
                continue
            self._scan_file(py_file)
        return self.matrix

    def _scan_file(self, file_path: Path):
        try:
            with open(file_path, "r", encoding="utf-8-sig") as f:
                tree = ast.parse(f.read(), filename=str(file_path))
        except Exception:
            return

        rel = file_path.relative_to(self.root_dir).as_posix()
        is_test_file = file_path.name == "tests.py" or file_path.name.startswith("test_")

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for decorator in node.decorator_list:
                    req_id, desc = self._extract_req(decorator)
                    if req_id:
                        is_test = is_test_file or node.name.startswith("test_")
                        self.matrix.setdefault(req_id, []).append({
                            "symbol": node.name,
                            "line": node.lineno,
                            "file": rel,
                            "description": desc,
                            "kind": "test" if is_test else "code",
                        })

    def _extract_req(self, decorator_node: ast.AST) -> tuple[str | None, str]:
        if isinstance(decorator_node, ast.Call):
            func = decorator_node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            if name == "requirement" and decorator_node.args:
                req_id = getattr(decorator_node.args[0], "value", "")
                desc = getattr(decorator_node.args[1], "value", "") if len(decorator_node.args) > 1 else ""
                return req_id, desc
        return None, ""

    def generate_markdown_report(self) -> str:
        """Render a GitHub-flavored Markdown RTM linking each requirement to code and tests."""
        lines = [
            "# Automated Requirements Traceability Matrix (RTM)",
            "",
            "Generated from `@requirement(...)` AST tags across `backend_django/`.",
            "",
            "| Requirement | Implementation Code | Automated Tests | Verification Status |",
            "|---|---|---|---|",
        ]
        for req_id in sorted(self.matrix.keys()):
            items = self.matrix[req_id]
            code_items = [i for i in items if i["kind"] == "code"]
            test_items = [i for i in items if i["kind"] == "test"]
            desc = next((i["description"] for i in items if i["description"]), "")
            req_cell = f"**{req_id}**<br>{desc}" if desc else f"**{req_id}**"
            code_cell = "<br>".join(f"`{i['file']}:{i['line']}` (`{i['symbol']}`)" for i in code_items) or "—"
            test_cell = "<br>".join(f"`{i['file']}:{i['line']}` (`{i['symbol']}`)" for i in test_items) or "—"
            status = "Linked to code & tests" if (code_items and test_items) else "Code only (tests missing)" if code_items else "Tests only"
            lines.append(f"| {req_cell} | {code_cell} | {test_cell} | {status} |")

        if not self.matrix:
            lines.append("| *No decorated requirements found yet* | - | - | Pending |")

        return "\n".join(lines)

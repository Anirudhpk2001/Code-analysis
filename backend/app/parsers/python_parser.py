"""Deterministic Python parser using the stdlib `ast` module."""

import ast
import logging
from app.parsers.base import (
    CallInfo, ClassInfo, CodeParser, FunctionInfo, ImportInfo,
    InstanceInfo, ParseResult,
)

logger = logging.getLogger(__name__)


class PythonParser(CodeParser):
    """Extracts structured metadata from Python source via AST."""

    def parse(self, source: str, file_path: str = "") -> ParseResult:
        try:
            tree = ast.parse(source, filename=file_path or "<string>")
        except SyntaxError as exc:
            logger.warning("SyntaxError parsing %s: %s", file_path, exc)
            return ParseResult()  # gracefully skip unparseable files

        result = ParseResult()
        # Collect class names defined in the file for instance detection
        defined_classes: set[str] = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                defined_classes.add(node.name)

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self._extract_import(node, result)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._extract_function(node, result, is_method=False)
            elif isinstance(node, ast.ClassDef):
                self._extract_class(node, result)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                self._extract_instance(node, result, defined_classes)
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self._extract_call(node.value, result)

        # Also walk the entire tree for all function calls
        self._walk_calls(tree, result)

        logger.debug(
            "Parsed %s: %d imports, %d functions, %d classes, %d instances, %d calls",
            file_path, len(result.imports), len(result.functions),
            len(result.classes), len(result.instances), len(result.function_calls),
        )
        return result

    # ── Extractors ──────────────────────────────────────────────────────

    @staticmethod
    def _extract_import(node: ast.AST, result: ParseResult) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                result.imports.append(ImportInfo(
                    module_name=alias.name,
                    alias=alias.asname,
                    line_number=node.lineno,
                ))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                result.imports.append(ImportInfo(
                    module_name=f"{module}.{alias.name}" if module else alias.name,
                    alias=alias.asname,
                    line_number=node.lineno,
                ))

    @staticmethod
    def _extract_function(
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        result: ParseResult,
        is_method: bool,
    ) -> None:
        args = [a.arg for a in node.args.args]
        result.functions.append(FunctionInfo(
            name=node.name,
            line_number=node.lineno,
            arguments=args,
            is_method=is_method,
        ))

    def _extract_class(self, node: ast.ClassDef, result: ParseResult) -> None:
        methods: list[str] = []
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                methods.append(item.name)
                self._extract_function(item, result, is_method=True)
        result.classes.append(ClassInfo(
            name=node.name,
            line_number=node.lineno,
            methods=methods,
        ))

    @staticmethod
    def _extract_instance(
        node: ast.AST, result: ParseResult, defined_classes: set[str],
    ) -> None:
        """Detect `var = ClassName(...)` patterns."""
        if isinstance(node, ast.Assign):
            value = node.value
            targets = node.targets
        elif isinstance(node, ast.AnnAssign) and node.value:
            value = node.value
            targets = [node.target] if node.target else []
        else:
            return

        if not isinstance(value, ast.Call):
            return

        # Resolve class name from the call
        class_name = _resolve_call_name(value)
        if not class_name:
            return

        # Only track instances of known classes (heuristic: capitalised names)
        base_name = class_name.split(".")[-1]
        if base_name not in defined_classes and not base_name[0:1].isupper():
            return

        for target in targets:
            var_name = _resolve_target_name(target)
            if var_name:
                result.instances.append(InstanceInfo(
                    class_name=class_name,
                    variable_name=var_name,
                    line_number=node.lineno,
                ))

    @staticmethod
    def _extract_call(node: ast.Call, result: ParseResult) -> None:
        name = _resolve_call_name(node)
        if name:
            result.function_calls.append(CallInfo(
                function_name=name,
                line_number=node.lineno,
            ))

    def _walk_calls(self, tree: ast.AST, result: ParseResult) -> None:
        """Walk the full AST to find ALL Call nodes (including nested)."""
        seen_lines: set[tuple[str, int]] = set()
        # Already-added top-level calls
        for c in result.function_calls:
            seen_lines.add((c.function_name, c.line_number))

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = _resolve_call_name(node)
                if name and (name, node.lineno) not in seen_lines:
                    seen_lines.add((name, node.lineno))
                    result.function_calls.append(CallInfo(
                        function_name=name,
                        line_number=node.lineno,
                    ))


# ── Helpers ─────────────────────────────────────────────────────────────────

def _resolve_call_name(node: ast.Call) -> str | None:
    """Resolve a Call node's function name (e.g. `foo`, `mod.Bar`)."""
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        parts: list[str] = [func.attr]
        current = func.value
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if isinstance(current, ast.Name):
            parts.append(current.id)
        return ".".join(reversed(parts))
    return None


def _resolve_target_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None

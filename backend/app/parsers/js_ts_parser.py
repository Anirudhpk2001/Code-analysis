"""Regex-based JavaScript / TypeScript parser (covers .js, .jsx, .ts, .tsx)."""

import logging
import re
from app.parsers.base import (
    CallInfo, ClassInfo, CodeParser, FunctionInfo, ImportInfo,
    InstanceInfo, ParseResult,
)

logger = logging.getLogger(__name__)

# ── Regex patterns ──────────────────────────────────────────────────────────

# import X from 'Y'  |  import { A, B } from 'Y'  |  import * as X from 'Y'
_IMPORT_RE = re.compile(
    r"""^import\s+"""
    r"""(?:"""
    r"""(?P<default>\w+)"""                          # default import
    r"""|(?:\*\s+as\s+(?P<star>\w+))"""              # star import
    r"""|(?:\{(?P<named>[^}]+)\})"""                 # named imports
    r"""|(?:(?P<def2>\w+)\s*,\s*\{(?P<named2>[^}]+)\})"""  # default + named
    r""")"""
    r"""\s+from\s+['"](?P<module>[^'"]+)['"]""",
    re.MULTILINE,
)

# import 'side-effect'
_IMPORT_SIDE_EFFECT_RE = re.compile(
    r"""^import\s+['"](?P<module>[^'"]+)['"]""",
    re.MULTILINE,
)

# const X = require('Y')
_REQUIRE_RE = re.compile(
    r"""(?:const|let|var)\s+(?:\{(?P<named>[^}]+)\}|(?P<default>\w+))\s*=\s*require\s*\(\s*['"](?P<module>[^'"]+)['"]\s*\)""",
    re.MULTILINE,
)

# function name(...) { }  |  async function name(...) { }
_FUNCTION_RE = re.compile(
    r"""^(?:export\s+)?(?:async\s+)?function\s*\*?\s+(?P<name>\w+)\s*\((?P<args>[^)]*)\)""",
    re.MULTILINE,
)

# const name = (...) =>  |  const name = function(...)
_ARROW_FN_RE = re.compile(
    r"""^(?:export\s+)?(?:const|let|var)\s+(?P<name>\w+)\s*=\s*(?:async\s+)?(?:\((?P<args>[^)]*)\)\s*=>|function\s*\((?P<args2>[^)]*)\))""",
    re.MULTILINE,
)

# class Name { }  |  class Name extends Base { }
_CLASS_RE = re.compile(
    r"""^(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(?P<name>\w+)""",
    re.MULTILINE,
)

# Method inside a class:  name(...) { }  |  async name(...) { }  |  static name(...) { }
_METHOD_RE = re.compile(
    r"""^\s+(?:(?:public|private|protected|static|async|readonly|override|abstract)\s+)*(?P<name>\w+)\s*\((?P<args>[^)]*)\)""",
    re.MULTILINE,
)

# new ClassName(...)   →  instance detection
_NEW_INSTANCE_RE = re.compile(
    r"""(?:const|let|var)\s+(?P<var>\w+)\s*=\s*new\s+(?P<class>\w+)\s*\(""",
    re.MULTILINE,
)

# function calls:  name(...)
_CALL_RE = re.compile(
    r"""(?<![.\w])(?P<name>[\w]+(?:\.[\w]+)*)\s*\(""",
)

# ── Noise filter ────────────────────────────────────────────────────────────
_CALL_BLACKLIST = {
    "if", "else", "for", "while", "switch", "catch", "return",
    "typeof", "instanceof", "void", "delete", "throw", "new",
    "import", "export", "const", "let", "var", "class", "function",
    "true", "false", "null", "undefined", "this", "super",
}


class JsTsParser(CodeParser):
    """Extracts structured metadata from JS/TS/JSX/TSX source via regex."""

    def parse(self, source: str, file_path: str = "") -> ParseResult:
        result = ParseResult()

        # Remove block comments and strings to reduce false positives
        cleaned = self._strip_comments(source)

        self._extract_imports(cleaned, result)
        self._extract_functions(cleaned, result)
        self._extract_classes(source, result)  # use original for class bodies
        self._extract_instances(cleaned, result)
        self._extract_calls(cleaned, result)

        logger.debug(
            "Parsed %s: %d imports, %d functions, %d classes, %d instances, %d calls",
            file_path, len(result.imports), len(result.functions),
            len(result.classes), len(result.instances), len(result.function_calls),
        )
        return result

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _strip_comments(source: str) -> str:
        """Remove block comments (/* ... */) but keep line structure."""
        # Remove block comments
        source = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
        # Remove single-line comments
        source = re.sub(r"//[^\n]*", "", source)
        return source

    @staticmethod
    def _line_number(source: str, pos: int) -> int:
        return source[:pos].count("\n") + 1

    # ── Extractors ───────────────────────────────────────────────────────

    def _extract_imports(self, source: str, result: ParseResult) -> None:
        # ES module imports
        for m in _IMPORT_RE.finditer(source):
            module = m.group("module")
            lineno = self._line_number(source, m.start())

            # default import
            default = m.group("default") or m.group("def2")
            if default:
                result.imports.append(ImportInfo(
                    module_name=module,
                    alias=default,
                    line_number=lineno,
                ))

            # star import
            star = m.group("star")
            if star:
                result.imports.append(ImportInfo(
                    module_name=module,
                    alias=star,
                    line_number=lineno,
                ))

            # named imports
            named = m.group("named") or m.group("named2")
            if named:
                for name in named.split(","):
                    name = name.strip()
                    if not name:
                        continue
                    parts = re.split(r"\s+as\s+", name)
                    result.imports.append(ImportInfo(
                        module_name=f"{module}.{parts[0].strip()}",
                        alias=parts[1].strip() if len(parts) > 1 else None,
                        line_number=lineno,
                    ))

        # Side-effect imports
        for m in _IMPORT_SIDE_EFFECT_RE.finditer(source):
            lineno = self._line_number(source, m.start())
            result.imports.append(ImportInfo(
                module_name=m.group("module"),
                alias=None,
                line_number=lineno,
            ))

        # require() calls
        for m in _REQUIRE_RE.finditer(source):
            module = m.group("module")
            lineno = self._line_number(source, m.start())
            default = m.group("default")
            named = m.group("named")
            if default:
                result.imports.append(ImportInfo(
                    module_name=module,
                    alias=default,
                    line_number=lineno,
                ))
            elif named:
                for name in named.split(","):
                    name = name.strip()
                    if name:
                        result.imports.append(ImportInfo(
                            module_name=f"{module}.{name}",
                            alias=None,
                            line_number=lineno,
                        ))

    def _extract_functions(self, source: str, result: ParseResult) -> None:
        seen: set[str] = set()
        # function declarations
        for m in _FUNCTION_RE.finditer(source):
            name = m.group("name")
            args_str = m.group("args")
            args = self._parse_args(args_str)
            lineno = self._line_number(source, m.start())
            if name not in seen:
                seen.add(name)
                result.functions.append(FunctionInfo(
                    name=name, line_number=lineno,
                    arguments=args, is_method=False,
                ))

        # arrow / const function
        for m in _ARROW_FN_RE.finditer(source):
            name = m.group("name")
            args_str = m.group("args") or m.group("args2") or ""
            args = self._parse_args(args_str)
            lineno = self._line_number(source, m.start())
            if name not in seen:
                seen.add(name)
                result.functions.append(FunctionInfo(
                    name=name, line_number=lineno,
                    arguments=args, is_method=False,
                ))

    def _extract_classes(self, source: str, result: ParseResult) -> None:
        for m in _CLASS_RE.finditer(source):
            class_name = m.group("name")
            lineno = self._line_number(source, m.start())

            # Find the class body to extract methods
            methods = self._find_methods_in_class(source, m.start())

            result.classes.append(ClassInfo(
                name=class_name,
                line_number=lineno,
                methods=methods,
            ))

            # Also add methods as functions (is_method=True)
            for method_name in methods:
                result.functions.append(FunctionInfo(
                    name=method_name,
                    line_number=lineno,  # approximate
                    arguments=[],
                    is_method=True,
                ))

    def _extract_instances(self, source: str, result: ParseResult) -> None:
        for m in _NEW_INSTANCE_RE.finditer(source):
            lineno = self._line_number(source, m.start())
            result.instances.append(InstanceInfo(
                class_name=m.group("class"),
                variable_name=m.group("var"),
                line_number=lineno,
            ))

    def _extract_calls(self, source: str, result: ParseResult) -> None:
        seen: set[tuple[str, int]] = set()
        # Already-added from imports/functions
        for fn in result.functions:
            seen.add((fn.name, fn.line_number))

        for m in _CALL_RE.finditer(source):
            name = m.group("name")
            if name in _CALL_BLACKLIST:
                continue
            lineno = self._line_number(source, m.start())
            key = (name, lineno)
            if key not in seen:
                seen.add(key)
                result.function_calls.append(CallInfo(
                    function_name=name,
                    line_number=lineno,
                ))

    # ── Utilities ────────────────────────────────────────────────────────

    @staticmethod
    def _parse_args(args_str: str) -> list[str]:
        """Parse a comma-separated argument string, stripping types/defaults."""
        if not args_str or not args_str.strip():
            return []
        args = []
        for arg in args_str.split(","):
            arg = arg.strip()
            if not arg:
                continue
            # Remove TypeScript type annotations (name: Type)
            name = re.split(r"\s*[:=]\s*", arg)[0].strip()
            # Remove rest/spread operator
            name = name.lstrip(".")
            if name:
                args.append(name)
        return args

    @staticmethod
    def _find_methods_in_class(source: str, class_start: int) -> list[str]:
        """Find method names in a class body by brace-matching."""
        # Find the opening brace
        brace_pos = source.find("{", class_start)
        if brace_pos == -1:
            return []

        # Extract the class body
        depth = 0
        end = brace_pos
        for i in range(brace_pos, len(source)):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i
                    break

        class_body = source[brace_pos:end + 1]

        methods = []
        for m in _METHOD_RE.finditer(class_body):
            name = m.group("name")
            if name not in _CALL_BLACKLIST and name != "constructor":
                methods.append(name)
        # Also include constructor
        if re.search(r"\bconstructor\s*\(", class_body):
            methods.insert(0, "constructor")

        return methods

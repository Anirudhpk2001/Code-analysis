"""Abstract base class for code parsers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ImportInfo:
    module_name: str
    alias: str | None
    line_number: int


@dataclass
class FunctionInfo:
    name: str
    line_number: int
    arguments: list[str]
    is_method: bool = False


@dataclass
class ClassInfo:
    name: str
    line_number: int
    methods: list[str]


@dataclass
class InstanceInfo:
    class_name: str
    variable_name: str
    line_number: int


@dataclass
class CallInfo:
    function_name: str
    line_number: int


@dataclass
class ParseResult:
    """Structured parse output for a single file."""
    imports: list[ImportInfo] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    instances: list[InstanceInfo] = field(default_factory=list)
    function_calls: list[CallInfo] = field(default_factory=list)


class CodeParser(ABC):
    """Interface that all language parsers must implement."""

    @abstractmethod
    def parse(self, source: str, file_path: str = "") -> ParseResult:
        """Parse source code and return structured metadata."""
        ...

"""Public API for the frozen MathType equation engine."""
from .engine import UnsupportedFormula, build_docx, compile_latex, pack_ole, validate_docx

__version__ = "1.0.0rc1"
__all__ = ["UnsupportedFormula", "build_docx", "compile_latex", "pack_ole", "validate_docx"]

"""Generate and structurally validate native equation objects in Word documents."""
from .document import build_docx, validate_docx
from .formula import UnsupportedFormula, compile_latex
from .native import pack_ole

__version__ = "1.0.0.dev1"
__all__ = ["UnsupportedFormula", "build_docx", "compile_latex", "pack_ole", "validate_docx"]

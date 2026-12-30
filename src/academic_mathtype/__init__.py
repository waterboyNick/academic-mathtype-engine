"""Generate and structurally validate native equation objects in Word documents."""
from .document import build_docx, validate_docx
from .formula import UnsupportedFormula, compile_latex, layout_tex
from .native import pack_ole

__version__ = "1.1.1rc3"
__all__ = ["UnsupportedFormula", "build_docx", "compile_latex", "pack_ole", "validate_docx", "layout_tex"]

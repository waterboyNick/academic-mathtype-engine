"""Install each candidate into a separate temporary venv and exercise it outside the checkout."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


API_SMOKE = r'''
from pathlib import Path
import sys
import academic_mathtype as ame
from importlib.metadata import version
from importlib.util import find_spec

package = Path(ame.__file__).resolve().parent
assert package.is_relative_to(Path(sys.prefix).resolve()), package
assert not (package / 'assets').exists()
body = ame.compile_latex(r'\frac{x_1}{y}')
assert len(body) and ame.pack_ole(body).startswith(bytes.fromhex('d0cf11e0a1b11ae1'))
assert ame.__version__ == version("academic-mathtype-engine") == sys.argv[1]
assert find_spec("academic_mathtype.profiles") is None
assert ame.validate_docx("output.docx", 2)
ame.build_docx([{"id": "i", "label": "Inline", "latex": "x+1", "inline": True}], "样本.docx")
assert ame.validate_docx("样本.docx", 1)
print('Installed', ame.__version__, 'at', package)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--version", choices=("1.0.0", "1.1.0"), default="1.0.0")
    args = parser.parse_args()
    artifacts = sorted(args.dist.resolve().iterdir())
    if len(artifacts) != 2 or not any(p.suffix == ".whl" for p in artifacts) or not any(p.name.endswith(".tar.gz") for p in artifacts):
        parser.error("Provide exactly one wheel and one sdist in --dist")
    for path in artifacts:
        with tempfile.TemporaryDirectory() as temp:
            job = Path(temp)
            env_dir = job / "venv"
            venv.EnvBuilder(with_pip=True).create(env_dir)
            executables = env_dir / ("Scripts" if os.name == "nt" else "bin")
            python = executables / ("python.exe" if os.name == "nt" else "python")
            cli = executables / ("academic-mathtype.exe" if os.name == "nt" else "academic-mathtype")
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env["MPLCONFIGDIR"] = str(job / "mpl")
            env["PYTHONUTF8"] = "1"
            def run(command):
                subprocess.run(command, cwd=job, env=env, check=True)
            print("Installing", path.name, flush=True)
            run([python, "-I", "-m", "pip", "install", path])
            run([python, "-I", "-m", "pip", "check"])
            run([cli, "--version"])
            run([cli, "doctor"])
            examples = [{"id": "1", "label": "Display", "latex": r"\frac{x_i}{2}"},
                        {"id": "2", "label": "Inline", "latex": "x+1", "inline": True}]
            (job / "examples.json").write_text(json.dumps(examples), encoding="utf-8")
            run([cli, "build", "examples.json", "output.docx"])
            run([cli, "validate", "output.docx", "--expected", "2"])
            run([python, "-I", "-c", API_SMOKE, args.version])


if __name__ == "__main__":
    main()

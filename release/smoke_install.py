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
from academic_mathtype.profiles import init_profile, load_profile

package = Path(ame.__file__).resolve().parent
assert package.is_relative_to(Path(sys.prefix).resolve()), package
assert not (package / 'assets').exists()
body = ame.compile_latex(r'\frac{x_1}{y}')
assert len(body) and ame.pack_ole(body).startswith(bytes.fromhex('d0cf11e0a1b11ae1'))
sample = Path('样本.docx')
assert ame.validate_docx(sample, 1)
config = Path('config')
init_profile(sample, 'installed', config_dir=config)
profile = load_profile('installed', config_dir=config)
ame.build_docx([{'id':'row2', 'label':'Local profile', 'latex':'x+2', 'inline':True}],
               'profile.docx', profile=profile)
assert ame.validate_docx('profile.docx', 1)
print('Installed', ame.__version__, 'at', package)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=Path("dist"))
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
            (job / "input.json").write_text(json.dumps([{"id": "row1", "label": "Sample", "latex": "x+1"}]), encoding="utf-8")
            run([cli, "build", "input.json", "样本.docx"])
            run([cli, "validate", "样本.docx", "--expected", "1"])
            settings = ["--profile", "cli-check", "--config-dir", str(job / "cli-config")]
            run([cli, "init", "--sample", "样本.docx", *settings])
            run([cli, "doctor", *settings])
            run([cli, "build", "input.json", "local.docx", *settings])
            run([cli, "validate", "local.docx", "--expected", "1"])
            run([cli, "reset", *settings])
            run([python, "-I", "-c", API_SMOKE])


if __name__ == "__main__":
    main()

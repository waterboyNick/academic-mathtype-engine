"""Package the frozen root engine without copying or editing it in the source tree."""
from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPy(build_py):
    def find_package_modules(self, package, package_dir):
        allowed = {"__init__", "__main__", "engine", "cli"}
        return [m for m in super().find_package_modules(package, package_dir) if m[1] in allowed]


setup(cmdclass={"build_py": BuildPy})

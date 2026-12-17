"""Build hook: ship ``config/gates.toml``, ``schemas/`` and the Tiny Tapeout templates.

The CLIs read the default gate configuration and the JSON schemas from the
plugin root, and ``npu-eda tt init`` the vendored Tiny Tapeout templates
(``skills/tiny-tapeout-tile/templates/``). A source checkout or an installed
plugin has them at the top level; a wheel cannot, so they are copied to ``npu_harness/_data/`` and
``npu_harness.cli_common.find_plugin_root`` falls back to that folder.
"""

import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent
DATA = ("config/gates.toml", "schemas", "skills/tiny-tapeout-tile/templates")


class BuildWithData(build_py):
    """``build_py`` that also copies the gate config and schemas into the package."""

    def run(self) -> None:
        """Build the package, then add ``npu_harness/_data/``."""
        super().run()
        target = Path(self.build_lib) / "npu_harness" / "_data"
        for rel in DATA:
            source, dest = ROOT / rel, target / rel
            if source.is_dir():
                shutil.copytree(source, dest, dirs_exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, dest)


setup(cmdclass={"build_py": BuildWithData})

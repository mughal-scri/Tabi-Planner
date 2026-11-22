"""Lightweight structural checks for the optional worked-example notebook."""

import ast
import json
import re
import unittest
from importlib import import_module, util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebooks" / "Tabi_Planner_Walkthrough.ipynb"
FORBIDDEN_IMPORTS = {"pandas", "ipywidgets", "requests", "urllib"}


class NotebookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notebook = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
        cls.code_sources = [
            "".join(cell.get("source", []))
            for cell in cls.notebook["cells"]
            if cell["cell_type"] == "code"
        ]

    def test_notebook_exists_and_is_valid_notebook_json(self):
        self.assertTrue(NOTEBOOK_PATH.is_file())
        self.assertEqual(self.notebook["nbformat"], 4)
        self.assertTrue(self.notebook["cells"])

    def test_code_cells_parse_and_import_no_forbidden_modules(self):
        for index, source in enumerate(self.code_sources):
            clean = "\n".join(
                line for line in source.splitlines()
                if not re.match(r"^\s*(?:%|!)", line)
            )
            tree = ast.parse(clean, filename=f"notebook-cell-{index}")
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported = {alias.name.split(".", 1)[0] for alias in node.names}
                    self.assertFalse(imported & FORBIDDEN_IMPORTS)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn(node.module.split(".", 1)[0], FORBIDDEN_IMPORTS)
                        if node.module.startswith("travelplanner."):
                            module = import_module(node.module)
                            for alias in node.names:
                                self.assertTrue(hasattr(module, alias.name),
                                                f"{node.module}.{alias.name} does not exist")

    def test_fixed_scenario_matches_walkthrough_instructions(self):
        source = "\n".join(self.code_sources)
        self.assertIn('route = (("tokyo", 2), ("kyoto", 2), ("osaka", 1))', source)
        self.assertIn('selected_interests = ("shrine", "museum", "park", "market")', source)
        self.assertIn('profile = Profile("adult", route, selected_interests)', source)

    def test_core_configuration_precedes_optional_plotting_import(self):
        source = "\n".join(self.code_sources)
        self.assertLess(source.index("cfg = Config()"), source.index("import matplotlib.pyplot as plt"))
        self.assertIn("Matplotlib is missing from this Jupyter kernel", source)
        self.assertIn("requirements-notebook.txt", source)

    @unittest.skipUnless(util.find_spec("nbconvert"),
                         "nbconvert is an optional notebook dependency")
    def test_notebook_executes_when_nbconvert_is_installed(self):
        import nbformat
        from nbclient import NotebookClient

        notebook = nbformat.read(NOTEBOOK_PATH, as_version=4)
        client = NotebookClient(notebook, timeout=180, kernel_name="python3",
                                resources={"metadata": {"path": str(ROOT)}})
        client.execute()


if __name__ == "__main__":
    unittest.main()

"""Check that the RH tree processes upstream theorems."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness import run_rh_sketch_tree as tree


class RhSketchTreeTest(unittest.TestCase):
    def test_qualified_reference_and_unqualified_root_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            (root / "src/Main.lean").write_text(
                "theorem riemannHypothesis : True := rhOfAll\n", encoding="utf-8")
            (root / "src/Upstream.lean").write_text(
                "namespace Foo\n"
                "theorem bar : True := trivial\n"
                "end Foo\n"
                "theorem rhOfAll : True := Foo.bar\n", encoding="utf-8")
            index = {"riemannHypothesis": [{"name": "riemannHypothesis",
                     "source": "src/Main.lean", "line": 1}],
                     "rhOfAll": [{"name": "rhOfAll", "source": "src/Upstream.lean", "line": 4}],
                     "bar": [{"name": "bar", "source": "src/Upstream.lean", "line": 2}]}
            with patch.object(tree, "ROOT", root):
                tree.namespace_at.cache_clear()
                deps, ambiguous = tree.project_dependencies(index["riemannHypothesis"][0], index)
                self.assertEqual([item["name"] for item in deps], ["rhOfAll"])
                deps, ambiguous = tree.project_dependencies(index["rhOfAll"][0], index)
                self.assertEqual([item["name"] for item in deps], ["Foo.bar"])
                self.assertEqual(ambiguous, [])

    def test_local_pass_continues_to_upstream_theorem(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "harness").mkdir()
            top = {"name": "riemannHypothesis", "source": "src/Main.lean", "line": 1}
            upstream = {"name": "rhOfAll", "source": "src/Upstream.lean", "line": 1}

            def dependencies(node, _index):
                return ([upstream], []) if node["name"] == "riemannHypothesis" else ([], [])

            with (patch.object(tree, "ROOT", root),
                  patch.object(tree, "declaration_index", return_value={}),
                  patch.object(tree, "find_root", return_value=top),
                  patch.object(tree, "project_dependencies", side_effect=dependencies),
                  patch.object(tree, "run_local", return_value=("passed", "local/run.json"))):
                tree.main([])
            record = json.loads(next((root / "harness/rh_trees").glob("*/tree.json"))
                                .read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "source_scan_exhausted")
            self.assertEqual(record["frontier"], [])
            self.assertEqual([node["name"] for node in record["nodes"]],
                             ["riemannHypothesis", "rhOfAll"])
            self.assertTrue(all(node["local_status"] == "passed" for node in record["nodes"]))
            self.assertEqual(record["word_limit_per_node"], 500)


if __name__ == "__main__":
    unittest.main()

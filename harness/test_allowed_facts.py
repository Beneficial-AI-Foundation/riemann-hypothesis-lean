"""Check that allowed facts cannot silently become discharged obligations."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.allowed_facts import inventory
from harness import run_rh_sketch_tree as tree


def sketch(body: str) -> str:
    return "\\section*{Allowed facts}\n\\begin{itemize}\n" + body + "\n\\end{itemize}\n\\end{document}"


class AllowedFactsTest(unittest.TestCase):
    def test_theorem_is_pending_and_self_reference_is_rejected(self):
        facts = inventory(sketch(r"\item[theorem: \texttt{\detokenize{Foo.bar_baz}}] A precise claim."), "Foo.target")
        self.assertEqual(facts[0]["audit_status"], "pending")
        self.assertEqual(facts[0]["lean_name"], "Foo.bar_baz")
        with self.assertRaisesRegex(ValueError, "own Allowed fact"):
            inventory(sketch(r"\item[theorem: Foo.target] The goal."), "Foo.target")

    def test_free_prose_remains_unresolved(self):
        facts = inventory(sketch("Assume a difficult theorem.\n"
                                 r"\item[background: basic] Elementary arithmetic."), "Foo.target")
        self.assertEqual([fact["audit_status"] for fact in facts],
                         ["pending", "trusted_background"])

    def test_project_theorem_binds_to_one_declaration_and_queues_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Upstream.lean").write_text("theorem bar : True := trivial\n", encoding="utf-8")
            index = {"bar": [{"name": "Foo.bar", "source": "Upstream.lean", "line": 1}]}
            with patch.object(tree, "ROOT", root):
                facts, dependencies = tree.resolve_allowed_facts(
                    inventory(sketch(r"\item[theorem: Foo.bar] True."), "Foo.target"),
                    index, "Foo.target")
            self.assertEqual(facts[0]["audit_status"], "pending_dependency")
            self.assertEqual(dependencies[0]["name"], "Foo.bar")
            self.assertEqual(len(facts[0]["source_sha256"]), 64)

    def test_unmatched_theorem_stays_unresolved(self):
        facts, dependencies = tree.resolve_allowed_facts(
            inventory(sketch(r"\item[theorem: Foo.missing] A claim."), "Foo.target"),
            {}, "Foo.target")
        self.assertEqual(facts[0]["audit_status"], "unresolved_declaration")
        self.assertEqual(dependencies, [])


if __name__ == "__main__":
    unittest.main()

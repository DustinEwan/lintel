import os
import subprocess
import sys
import unittest

from lintel.adapters.contract_lock import CHECKER_ARTIFACTS

from test_lintel_tooling import ROOT


class ContractCoverageTests(unittest.TestCase):
    def test_governed_python_files_are_contract_artifacts(self):
        governed = os.path.join(ROOT, "lintel")
        missing = []
        for directory, _, files in os.walk(governed):
            if "__pycache__" in directory:
                continue
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(directory, name)
                relative = os.path.relpath(
                    path, os.path.join(ROOT, "lintel")
                ).replace(os.sep, "/")
                if relative not in CHECKER_ARTIFACTS:
                    missing.append(relative)

        self.assertEqual(sorted(missing), [])

    def test_update_lock_check_succeeds_on_current_repo(self):
        result = subprocess.run(
            [
                sys.executable,
                os.path.join(ROOT, "lintel", "cli", "main.py"),
                "update-lock",
                "--check",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK: contract lock is current", result.stdout)


    def test_example_locks_are_current(self):
        examples = (
            "examples/python/order-pricing",
            "examples/go/order-pricing",
            "examples/rust/order-pricing",
            "examples/typescript/order-pricing",
        )
        for example in examples:
            result = subprocess.run(
                [
                    sys.executable,
                    os.path.join(ROOT, "lintel", "cli", "main.py"),
                    "--root",
                    os.path.join(ROOT, example),
                    "update-lock",
                    "--check",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, f"{example}: {result.stderr}")
            self.assertIn("OK: contract lock is current", result.stdout)

if __name__ == "__main__":
    unittest.main()

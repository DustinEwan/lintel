import os
import tempfile
import unittest

from lintel.adapters.runtime import LintelRuntime
from lintel.core.presets import PRESETS


class PresetTests(unittest.TestCase):
    def test_each_preset_directory_has_a_declared_layer(self):
        for name, preset in PRESETS.items():
            layers = set(preset["layers"])
            with self.subTest(preset=name):
                self.assertTrue(set(preset["directories"]) <= layers)

    def test_hexagonal_scaffold_declares_domain_and_application_layers(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime = LintelRuntime(tmp)
            runtime.scaffold("hexagonal", tmp)
            config = os.path.join(tmp, "lintel.toml")
            with open(config, encoding="utf-8") as handle:
                text = handle.read()

        self.assertIn("[layers.domain]", text)
        self.assertIn("[layers.application]", text)


if __name__ == "__main__":
    unittest.main()

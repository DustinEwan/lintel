import pathlib
import tempfile
import unittest
import json

import unittest.mock
from importlib.metadata import PackageNotFoundError
from unittest.mock import patch


from lintel.adapters import contract_lock
from lintel.adapters import release
from lintel.core.version import (
    is_newer,

    parse_pep440,
    parse_version,
    release_channel,
    version_key,
    version_status,
)


class VersionStatusTests(unittest.TestCase):
    def test_parse_version_accepts_release_tags(self):
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version("0.1.0+build.7"), (0, 1, 0))
        self.assertIsNone(parse_version("not-a-version"))

    def test_version_status_is_advisory_only(self):
        status = version_status("0.1.0", "1.0.0")
        self.assertTrue(status["update_available"])
        self.assertTrue(status["advisory"])
        self.assertIsNone(status["error"])

    def test_unknown_versions_do_not_report_updates(self):
        status = version_status("0.1.0", "unknown")
        self.assertFalse(status["update_available"])
        self.assertFalse(is_newer("0.1.0", "not-a-version"))

    def test_equal_or_older_release_does_not_report_update(self):
        self.assertFalse(version_status("1.0.0", "1.0.0")["update_available"])
        self.assertFalse(version_status("1.0.0", "0.9.0")["update_available"])

    def test_prerelease_channel_is_ordered_before_final(self):
        self.assertEqual(release_channel("1.0.0-rc1"), "prerelease")
        self.assertEqual(release_channel("1.0.0"), "stable")
        self.assertNotEqual(version_key("1.0.0-rc1"), version_key("1.0.0"))
        self.assertFalse(version_status("1.0.0", "1.0.0-rc1")["update_available"])
        self.assertTrue(version_status("1.0.0-rc1", "1.0.0")["update_available"])
        self.assertTrue(is_newer("1.0.0-rc1", "1.0.0-rc2"))
        self.assertFalse(version_status("1.0.0-rc1", "1.0.0-rc2", channel="stable")["update_available"])

    def test_pep440_comparison_handles_post_dev_and_local(self):
        self.assertTrue(is_newer("1.0.dev1", "1.0a1"))
        self.assertTrue(is_newer("1.0rc1", "1.0"))
        self.assertTrue(is_newer("1.0", "1.0.post1"))
        self.assertTrue(is_newer("1.0", "1.0+build.7"))
        self.assertFalse(is_newer("1.0.0", "1.0"))
        self.assertIsNone(parse_pep440("not-a-version"))

    def test_installed_version_ignores_unrelated_lintel_distribution(self):
        consulted = []

        def missing(name):
            consulted.append(name)
            raise PackageNotFoundError(name)

        with (
            patch.object(release.build_info, "VERSION", None),
            patch.object(release, "distribution", side_effect=missing),
        ):
            self.assertEqual(release.installed_version("/nonexistent"), "unknown")
            self.assertEqual(release.install_info("/nonexistent")["version"], "unknown")
        self.assertEqual(consulted, ["lintel-architecture"] * 3)

    def test_distribution_names_only_contains_canonical_package(self):
        self.assertEqual(release.DISTRIBUTION_NAMES, ("lintel-architecture",))

    def test_latest_release_exposes_assets(self):
        payload = {
            "tag_name": "v1.2.3",
            "html_url": "https://example.test/release",
            "published_at": "2026-11-30T00:00:00Z",
            "assets": [
                {"name": "SHA256SUMS", "browser_download_url": "https://example.test/SHA256SUMS"}
            ],
        }
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        with patch.object(release, "urlopen", return_value=response):
            latest = release.latest_release()
        self.assertEqual(latest["version"], "1.2.3")
        self.assertEqual(latest["assets"]["SHA256SUMS"], "https://example.test/SHA256SUMS")

    def test_update_binary_rejects_checksum_mismatch(self):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.side_effect = [
            b"updated",
            b"0000000000000000000000000000000000000000000000000000000000000000  lintel-linux-x86_64\n",
        ]
        with tempfile.TemporaryDirectory() as directory:
            executable = pathlib.Path(directory) / "lintel"
            executable.write_bytes(b"original")
            with patch.object(release, "binary_asset_name", return_value="lintel-linux-x86_64"), patch.object(
                release, "urlopen", return_value=response
            ):
                with self.assertRaises(release.ReleaseError):
                    release.update_binary(
                        {
                            "assets": {
                                "lintel-linux-x86_64": "https://example.test/binary",
                                "SHA256SUMS": "https://example.test/SHA256SUMS",
                            }
                        },
                        str(executable),
                    )
            self.assertEqual(executable.read_bytes(), b"original")




    def test_installed_version_falls_back_to_source_pyproject(self):
        with tempfile.TemporaryDirectory() as root:
            path = pathlib.Path(root, "pyproject.toml")
            path.write_text('[project]\nversion = "9.9.9"\n', encoding="utf-8")
            with patch.object(release, "DISTRIBUTION_NAMES", ()):
                self.assertEqual(release.installed_version(root), "9.9.9")

    def test_install_info_requires_source_manifest_for_editable(self):
        with tempfile.TemporaryDirectory() as root:
            fake = pathlib.Path(root, "lintel", "adapters", "release.py")
            fake.parent.mkdir(parents=True)
            fake.write_text("", encoding="utf-8")
            with (
                patch.object(release, "__file__", str(fake)),
                patch.object(release, "installed_version", return_value="1.0.0"),
            ):
                self.assertEqual(release.install_info(root)["channel"], "package")

            pathlib.Path(root, "pyproject.toml").write_text(
                '[project]\nversion = "1.0.0"\n', encoding="utf-8"
            )
            with (
                patch.object(release, "__file__", str(fake)),
                patch.object(release, "installed_version", return_value="1.0.0"),
            ):
                self.assertEqual(release.install_info(root)["channel"], "editable")

    def test_checker_digest_uses_embedded_value(self):
        with patch.object(release.build_info, "CHECKER_ARTIFACT_SHA256", "embedded-digest"):
            self.assertEqual(
                contract_lock.checker_artifact_digest("/nonexistent"),
                "embedded-digest",
            )

if __name__ == "__main__":
    unittest.main()

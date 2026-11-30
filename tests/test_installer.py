import hashlib
import os
import pathlib
import platform
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def asset_name():
    system = platform.system()
    machine = platform.machine()
    operating = {"Linux": "linux", "Darwin": "macos"}.get(system)
    arch = {"x86_64": "x86_64", "amd64": "x86_64", "arm64": "aarch64", "aarch64": "aarch64"}.get(machine)
    if not operating or not arch:
        raise unittest.SkipTest(f"unsupported installer platform: {system}/{machine}")
    return f"lintel-{operating}-{arch}"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.asset = asset_name()
        self.content = b"#!/bin/sh\necho '{\"version\":\"0.1.0\"}'\n"
        self.binary = self.root / self.asset
        self.binary.write_bytes(self.content)
        self.bin_dir = self.root / "bin"

    def run_installer(self, digest, content=None, env_extra=None):
        if content is not None:
            self.content = content
            self.binary.write_bytes(content)
        (self.root / "SHA256SUMS").write_text(
            f"{digest}  {self.asset}\n", encoding="utf-8"
        )
        env = {
            **os.environ,
            "LINTEL_VERSION": "v0.1.0",
            "LINTEL_BASE_URL": self.root.as_uri(),
            "LINTEL_BIN_DIR": str(self.bin_dir),
            **(env_extra or {}),
        }
        return subprocess.run(
            ["sh", str(ROOT / "lintel-install.sh")],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_installs_checksum_verified_binary(self):
        digest = hashlib.sha256(self.content).hexdigest()
        result = self.run_installer(digest)
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.bin_dir / "lintel"
        self.assertEqual(installed.read_bytes(), self.content)
        self.assertTrue(os.access(installed, os.X_OK))

    def test_rejects_checksum_mismatch(self):
        result = self.run_installer("0" * 64)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.bin_dir / "lintel").exists())


    def test_warns_when_bin_dir_is_not_on_path(self):
        result = self.run_installer(
            hashlib.sha256(self.content).hexdigest(),
            env_extra={"PATH": "/usr/bin:/bin"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not on PATH", result.stderr)

    def test_no_path_warning_when_bin_dir_is_on_path(self):
        path = f"{self.bin_dir}:{os.environ.get('PATH', '')}"
        result = self.run_installer(
            hashlib.sha256(self.content).hexdigest(),
            env_extra={"PATH": path},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("not on PATH", result.stderr)

    def test_staged_smoke_failure_leaves_existing_binary_untouched(self):
        installed = self.bin_dir / "lintel"
        good = b"#!/bin/sh\necho ok\n"
        self.bin_dir.mkdir()
        installed.write_bytes(good)
        os.chmod(installed, 0o755)
        bad = b"#!/bin/sh\nexit 1\n"
        result = self.run_installer(hashlib.sha256(bad).hexdigest(), content=bad)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("smoke test", result.stderr)
        self.assertEqual(installed.read_bytes(), good)
        self.assertEqual(list(self.bin_dir.glob(".lintel-installed.*")), [])

    def test_retries_transient_download_failure(self):
        fake_bin = self.root / "fake-bin"
        fake_bin.mkdir()
        counter = self.root / "curl-attempts"
        counter.write_text("0", encoding="utf-8")
        curl = fake_bin / "curl"
        curl.write_text(
            "#!/bin/sh\n"
            f'count_file="{counter}"\n'
            'count=$(cat "$count_file")\n'
            'count=$((count + 1))\n'
            'printf "%s\\n" "$count" > "$count_file"\n'
            'if [ "$count" -lt 2 ]; then exit 22; fi\n'
            'out=""\nurl=""\n'
            'while [ "$#" -gt 0 ]; do\n'
            '  case "$1" in\n'
            '    -o) out=$2; shift 2 ;;\n'
            '    -*) shift ;;\n'
            '    *) url=$1; shift ;;\n'
            '  esac\n'
            'done\n'
            'cp "${url#file://}" "$out"\n',
            encoding="utf-8",
        )
        os.chmod(curl, 0o755)
        result = self.run_installer(
            hashlib.sha256(self.content).hexdigest(),
            env_extra={
                "PATH": f"{fake_bin}:{os.environ.get('PATH', '')}",
                "LINTEL_RETRY_DELAY": "0",
            },
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(int(counter.read_text(encoding="utf-8")), 2)

if __name__ == "__main__":
    unittest.main()

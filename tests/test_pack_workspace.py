"""Run skills/meshive-migrate/scripts/pack_workspace.sh against a stub meshive CLI and unpack what it uploaded.

The script needs GNU tar, split and find. On Linux (CI) the tests run here; elsewhere (macOS) they run in a Linux
container with Docker, and fail when Docker is missing rather than being skipped.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "meshive-migrate" / "scripts" / "pack_workspace.sh"

# A stand-in for the meshive CLI: `workspace` succeeds, `asset-upload` copies the file or folder to $STUB_OUT/<name>.
STUB_MAIN = '''import os, shutil, sys
args = sys.argv[1:]
if args[0] == "workspace":
    print(args[1])
elif args[0] == "asset-upload":
    path, name = args[2], args[args.index("--name") + 1]
    out = os.path.join(os.environ["STUB_OUT"], name)
    if os.path.isdir(path):
        shutil.copytree(path, out)
    else:
        os.makedirs(out)
        shutil.copy(path, out)
    print("asset_" + name)
else:
    sys.exit(2)
'''


def gnu_tools():
    try:
        out = subprocess.run(["split", "--version"], capture_output=True, text=True).stdout
        return "GNU" in out and shutil.which("tar") and shutil.which("python3")
    except OSError:
        return False


def stub_wheel(folder):
    with zipfile.ZipFile(folder / "meshive-0.0.0-py3-none-any.whl", "w") as wheel:
        wheel.writestr("meshive/__init__.py", "")
        wheel.writestr("meshive/__main__.py", STUB_MAIN)
        wheel.writestr("meshive-0.0.0.dist-info/METADATA", "Metadata-Version: 2.1\nName: meshive\nVersion: 0.0.0\n")
        wheel.writestr("meshive-0.0.0.dist-info/WHEEL", "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\n"
                                                         "Tag: py3-none-any\n")
        wheel.writestr("meshive-0.0.0.dist-info/RECORD", "")


class PackWorkspace(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        src = self.src = self.tmp / "src"
        (src / "data" / "nested dir").mkdir(parents=True)
        (src / "data" / "empty").mkdir()
        (src / "data" / "nested dir" / "file with spaces.txt").write_text("hello\n")
        (src / "data" / "big.bin").write_bytes(os.urandom(3 * 1024 * 1024))
        (src / "data" / "link").symlink_to("nested dir/file with spaces.txt")
        (src / "hf" / "models--org--m" / "snapshots" / "abc").mkdir(parents=True)
        (src / "hf" / "models--org--m" / "snapshots" / "abc" / "w.bin").write_bytes(os.urandom(4096))
        (src / "models").mkdir()
        (src / "models" / "public.safetensors").write_bytes(os.urandom(2048))
        (src / "models" / "mine.safetensors").write_bytes(os.urandom(2048))
        (self.tmp / "wheels").mkdir()
        stub_wheel(self.tmp / "wheels")
        (self.tmp / "out").mkdir()

    def run_script(self, *args):
        env = dict(os.environ, MESHIVE_API_KEY="test", STUB_OUT=str(self.tmp / "out"), TMPDIR=str(self.tmp),
                   PIP_NO_INDEX="1", PIP_FIND_LINKS=str(self.tmp / "wheels"))
        return subprocess.run(["bash", str(SCRIPT), str(self.src), "ws", "t", *args],
                              env=env, capture_output=True, text=True)

    def test_skipped_paths_stay_out_and_their_checksums_are_kept(self):
        done = self.run_script("1M", "hf", "./models/public.safetensors/")
        self.assertEqual(done.returncode, 0, done.stderr)
        ids = done.stdout.split()
        self.assertEqual(ids[-1], "asset_t-manifest")
        self.assertTrue(all(i.startswith("asset_t-part-") for i in ids[:-1]) and len(ids) >= 4)

        dst, manifest = self.tmp / "dst", self.tmp / "out" / "t-manifest"
        dst.mkdir()
        parts = sorted((self.tmp / "out").glob("t-part-*/part-*"))
        stream = b"".join(p.read_bytes() for p in parts)
        subprocess.run(["tar", "-C", str(dst), "-xf", "-"], input=stream, check=True)

        check = subprocess.run(["sha256sum", "-c", "--quiet", str(manifest / "mshv-manifest.sha256")], cwd=dst)
        self.assertEqual(check.returncode, 0)
        tree = subprocess.run("find . \\( -type d -printf 'd %p\\n' \\) -o \\( -type l -printf 'l %p -> %l\\n' \\)"
                              " | LC_ALL=C sort", shell=True, cwd=dst, capture_output=True, text=True).stdout
        self.assertEqual(tree, (manifest / "mshv-tree.txt").read_text())
        self.assertFalse((dst / "hf").exists() or (dst / "models" / "public.safetensors").exists())
        self.assertTrue((dst / "models" / "mine.safetensors").is_file())

        skipped = (manifest / "mshv-skipped.sha256").read_text()
        self.assertEqual(sorted(line[66:] for line in skipped.splitlines()),
                         ["./hf/models--org--m/snapshots/abc/w.bin", "./models/public.safetensors"])
        shutil.copytree(self.src / "hf", dst / "hf")          # the receiving pod downloads them again
        shutil.copy(self.src / "models" / "public.safetensors", dst / "models")
        again = subprocess.run(["sha256sum", "-c", "--quiet", str(manifest / "mshv-skipped.sha256")], cwd=dst)
        self.assertEqual(again.returncode, 0)

    def test_without_skip_paths_everything_is_packed(self):
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        manifest = self.tmp / "out" / "t-manifest"
        self.assertEqual(len((manifest / "mshv-manifest.sha256").read_text().splitlines()), 5)  # every regular file
        self.assertFalse((manifest / "mshv-skipped.sha256").exists())

    def test_a_part_larger_than_the_data_needs_only_the_data_free(self):
        done = self.run_script("500G")  # no test disk has 501 GiB free; the source is a few MiB
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_skip_path_outside_the_source_is_refused(self):
        for bad in ("../etc", "/etc", "missing"):
            with self.subTest(skip=bad):
                done = self.run_script("20G", bad)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertEqual(list((self.tmp / "out").iterdir()), [])


LINUX_IMAGE = "python:3.12-slim"

if not gnu_tools():
    del PackWorkspace

    class PackWorkspaceInLinux(unittest.TestCase):
        def test_in_a_linux_container(self):
            if not shutil.which("docker"):
                self.fail("pack_workspace.sh needs GNU tar, split and find: run these tests on Linux, or install "
                          "Docker so they run in a Linux container.")
            done = subprocess.run(
                ["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", LINUX_IMAGE, "sh", "-c",
                 "cp -r /repo /tmp/r && cd /tmp/r && python3 -B -m unittest tests.test_pack_workspace -v"],
                capture_output=True, text=True, timeout=900)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("Ran 4 tests", done.stderr)


if __name__ == "__main__":
    unittest.main()

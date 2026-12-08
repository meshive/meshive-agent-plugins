import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/openai"
MANIFEST = ".codex-plugin/plugin.json"
GENERATED = {MANIFEST, ".mcp.json"}


def tracked_files():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=PLUGIN)
    return [path for path in tracked.decode().split("\0") if path]


def build(directory, *args):
    output = Path(directory) / "meshive-codex.zip"
    subprocess.run(
        [sys.executable, ROOT / "scripts/package_codex.py", *args, output],
        check=True, stdout=subprocess.PIPE, cwd=directory,
    )
    return output


class CodexSubmission(unittest.TestCase):
    def test_submission_zip_matches_the_direct_install_folder(self):
        sources = {name: (PLUGIN / name).read_bytes() for name in GENERATED}
        with tempfile.TemporaryDirectory() as directory:
            output = build(directory)
            with ZipFile(output) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertNotIn("plugin.json", bundle.namelist())
                self.assertNotIn("mcp.json", bundle.namelist())
                self.assertEqual(bundle.read(MANIFEST), sources[MANIFEST])

                archived = json.loads(bundle.read(".mcp.json"))
                server = archived["mcpServers"]["meshive"]
                auth = server.pop("extensions")["com.openai"]["auth"]
                self.assertEqual(auth, {
                    "type": "mixed",
                    "client": {
                        "mode": "provided",
                        "clientId": "AbVJFaIq8S_GSGs4MqXNgUsVM66smT46Kj6Wp8jal3A",
                        "tokenEndpointAuthMethod": "none",
                    },
                    "authorizationServerBase": "https://api.meshive.ai",
                    "authorizationUrl": "https://api.meshive.ai/oauth/authorize",
                    "tokenUrl": "https://api.meshive.ai/oauth/token",
                    "resource": server["url"],
                })
                self.assertEqual(archived, json.loads(sources[".mcp.json"]))
                self.assertEqual(bundle.read("LICENSE"), (ROOT / "LICENSE").read_bytes())

                self.assertIn("skills/meshive/SKILL.md", bundle.namelist())
                self.assertFalse([n for n in bundle.namelist() if "evals/" in n])
                files = tracked_files()
                self.assertCountEqual(bundle.namelist(), [*files, "LICENSE"])
                for name in files:
                    if name in GENERATED:
                        continue
                    with self.subTest(name=name):
                        self.assertEqual(bundle.read(name), (PLUGIN / name).read_bytes())

        for name, content in sources.items():
            self.assertEqual((PLUGIN / name).read_bytes(), content)

    def test_directory_update_can_use_a_new_version_without_changing_git_installs(self):
        source = (PLUGIN / MANIFEST).read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            output = build(directory, "--version", "9.8.7")
            with ZipFile(output) as bundle:
                manifest = json.loads(bundle.read(MANIFEST))
                expected = json.loads(source)
                self.assertEqual(manifest["version"], "9.8.7")
                expected["version"] = "9.8.7"
                self.assertEqual(manifest, expected)
        self.assertEqual((PLUGIN / MANIFEST).read_bytes(), source)

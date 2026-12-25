import hashlib
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_skills  # noqa: E402

PLUGIN_VERSION = "0.2.5"
ALLOWED_HOSTS = {
    "docs.meshive.ai",
    "meshive.ai",
    "console.meshive.ai",
    "github.com",
    "docs.runpod.io",
    "docs.vast.ai",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1"}
FORBIDDEN = ["/Users/", "X-Amz-"]
PRIVATE_TOKEN_DIGESTS = {
    "3b2300fc89b6ea49832063f31a42385480ac20d4c2a2b91475dcf53b39fe8b6c",
    "3da2bf5e10cb606bde3f981040ceea2dd6ae6b74670908db80cb177564a576f1",
    "830559ced575f0d01579983bf45b783dda1b376b2e703ba6f503dd25001a6157",
    "9c2c431ce731298cb3b0a8d47a11d98efe8c606df8d5ecc49f471e1e0e970f8f",
    "bcddb429ca8fd46c2867e000e3483fd862c6b67e2dd23ec362a79cdce3df495a",
    "c6fd44b8f2c1ce67f7e7cfa0420ac9fbc37371e1bc7f0825b45dc5425c7bcc7a",
    "ec6f049478046f72becb006a2339202eae93911281dd610a7c869adec1ba3297",
}
FORBIDDEN_PATTERN = re.compile(r"(meshive|mshv|mshoa)_[A-Za-z0-9]{16,}")
REQUIRED_TOOLS = {
    "meshive": {"guides"},
    "meshive-pod-doctor": {"pods", "logs", "pod_history", "command_status"},
    "meshive-pod-deploy": {
        "gpus",
        "estimate_pod",
        "templates",
        "create_pod",
        "pods",
        "logs",
        "operation_status",
    },
    "meshive-migrate": {
        "gpus",
        "estimate_pod",
        "templates",
        "save_template",
        "create_pod",
        "run_command",
        "command_status",
        "update_pod",
        "restart_pod",
        "assets",
        "pods",
        "deploy_serving",
    },
}
MIGRATE_REFERENCES = ["runpod.md", "vast-ai.md", "code-changes.md", "comfyui.md"]
SKILLS = ROOT / "skills"
SKILL_DIRS = sorted(p for p in SKILLS.iterdir() if p.is_dir()) if SKILLS.is_dir() else []


def private_tokens_in(text):
    """Return the tokens of text (or any dot-suffix of one) whose digest is in PRIVATE_TOKEN_DIGESTS."""
    found = set()
    for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9._-]*", text):
        parts = token.lower().split(".")
        for i in range(len(parts)):
            candidate = ".".join(parts[i:])
            if hashlib.sha256(candidate.encode()).hexdigest() in PRIVATE_TOKEN_DIGESTS:
                found.add(candidate)
    return found


def parse_frontmatter(text):
    """Read top-level `key: value` lines and two-space indented keys under `metadata:`."""
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md must start with ---")
    end = lines.index("---", 1)
    data, section = {}, None
    for line in lines[1:end]:
        if not line.strip():
            continue
        match = re.match(r"^(\s*)([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            raise ValueError(f"unparsable frontmatter line: {line!r}")
        indent, key, value = match.groups()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if indent == "":
            if key == "metadata" and value == "":
                data[key] = section = {}
            else:
                data[key] = value
                section = None
        elif len(indent) == 2 and section is not None:
            section[key] = value
        else:
            raise ValueError(f"unexpected indentation: {line!r}")
    return data, "\n".join(lines[end + 1:])


def skill_text(skill_dir):
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8")


def tool_table_names(body):
    section = body.split("## Tools", 1)[1].split("\n## ", 1)[0]
    names = []
    for line in section.splitlines():
        match = re.match(r"^\|\s*`([^`]+)`\s*\|", line)
        if match:
            names.append(match.group(1))
    return names


class SkillChecks(unittest.TestCase):
    def test_skills_exist(self):
        self.assertTrue(SKILL_DIRS, "skills/ has no skill folders")

    def test_frontmatter(self):
        for skill in SKILL_DIRS:
            with self.subTest(skill=skill.name):
                meta, _ = parse_frontmatter(skill_text(skill))
                self.assertEqual(meta["name"], skill.name)
                self.assertLessEqual(len(meta["name"]), 64)
                self.assertTrue(meta["description"])
                self.assertLessEqual(len(meta["description"]), 1024)
                self.assertEqual(meta["license"], "Apache-2.0")
                self.assertEqual(meta["metadata"]["version"], PLUGIN_VERSION)

    def test_skill_fits_codex(self):
        for skill in SKILL_DIRS:
            with self.subTest(skill=skill.name):
                self.assertLessEqual(len((skill / "SKILL.md").read_bytes()), 8000)

    def test_sections(self):
        for skill in SKILL_DIRS:
            with self.subTest(skill=skill.name):
                _, body = parse_frontmatter(skill_text(skill))
                self.assertIn("\n## Tools\n", body)
                self.assertIn("\n## When a tool is missing\n", body)
                self.assertTrue(tool_table_names(body), "## Tools table has no tool names")

    def test_required_tools_listed(self):
        for name, required in REQUIRED_TOOLS.items():
            with self.subTest(skill=name):
                path = SKILLS / name / "SKILL.md"
                self.assertTrue(path.is_file(), f"{name} has no SKILL.md")
                _, body = parse_frontmatter(path.read_text(encoding="utf-8"))
                missing = required - set(tool_table_names(body))
                self.assertFalse(missing, f"{name} Tools table lacks {sorted(missing)}")

    def test_expected_skills_present(self):
        self.assertEqual(
            {p.name for p in SKILL_DIRS},
            {"meshive", "meshive-pod-deploy", "meshive-pod-doctor", "meshive-migrate"},
        )

    def test_router_links_every_skill(self):
        path = SKILLS / "meshive" / "SKILL.md"
        self.assertTrue(path.is_file(), "meshive has no SKILL.md")
        links = set(re.findall(r"\]\(([^)\s#]+)", path.read_text(encoding="utf-8")))
        for name in ("meshive-pod-deploy", "meshive-pod-doctor", "meshive-migrate"):
            self.assertIn(f"../{name}/SKILL.md", links)

    def test_move_consent_covers_template_folders(self):
        text = skill_text(SKILLS / "meshive-pod-doctor")
        for needle in ("its template's folders", "`folders_deleted`", "`scratchDiskPaths`"):
            self.assertIn(needle, text)
        self.assertIn("loses its scratch disk and template folders", skill_text(SKILLS / "meshive-pod-deploy"))

    def test_migrate_references_exist(self):
        skill = SKILLS / "meshive-migrate"
        self.assertTrue((skill / "SKILL.md").is_file(), "meshive-migrate has no SKILL.md")
        links = set(re.findall(r"\]\(([^)\s#]+)", skill_text(skill)))
        for name in MIGRATE_REFERENCES:
            with self.subTest(reference=name):
                self.assertTrue((skill / "reference" / name).is_file(), f"reference/{name} is missing")
                self.assertIn(f"reference/{name}", links, f"SKILL.md does not link reference/{name}")

    def test_relative_links_resolve(self):
        for skill in SKILL_DIRS:
            with self.subTest(skill=skill.name):
                for md in [skill / "SKILL.md", *sorted(skill.glob("reference/*.md"))]:
                    text = md.read_text(encoding="utf-8")
                    for target in re.findall(r"\]\(([^)\s]+)\)", text):
                        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                            continue
                        path = (md.parent / target.split("#", 1)[0]).resolve()
                        self.assertTrue(path.is_relative_to(SKILLS.resolve()), f"{md.name}: {target} leaves skills/")
                        self.assertTrue(path.is_file(), f"{md.name}: {target} does not exist")

    def test_external_hosts_allowed(self):
        for skill in SKILL_DIRS:
            with self.subTest(skill=skill.name):
                for path in sorted(p for p in skill.rglob("*.md")):
                    for url in re.findall(r"https?://[^\s)>\]\"'`]+", path.read_text(encoding="utf-8")):
                        host = urlparse(url).hostname
                        if host not in LOCAL_HOSTS:
                            self.assertIn(host, ALLOWED_HOSTS, f"{path.name}: {url}")

    def test_reference_format(self):
        for skill in SKILL_DIRS:
            for ref in sorted(skill.glob("reference/*.md")):
                with self.subTest(reference=f"{skill.name}/{ref.name}"):
                    lines = ref.read_text(encoding="utf-8").split("\n")
                    self.assertTrue(lines[0].startswith("# "))
                    self.assertTrue(lines[2].strip(), "line 3 must be a one-line summary")

    def test_public_safety(self):
        for path in sorted(p for p in SKILLS.rglob("*") if p.is_file()):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                for needle in FORBIDDEN:
                    self.assertNotIn(needle, text)
                self.assertEqual(private_tokens_in(text), set())
                self.assertIsNone(FORBIDDEN_PATTERN.search(text))

    def test_private_token_check_catches_samples(self):
        self.assertTrue(private_tokens_in("host " + "step" + "pod" + " here"))
        self.assertTrue(private_tokens_in("see mcp." + "dev" + ".meshive" + ".ai/path"))
        self.assertTrue(private_tokens_in("Agent" + "Document"))
        self.assertEqual(private_tokens_in("docs.meshive.ai and meshive.ai are public"), set())

    def test_plugin_copies_in_sync(self):
        self.assertEqual(sync_skills.sync(check=True), [])

    def test_evals_not_shipped(self):
        self.assertEqual(sorted((ROOT / "plugins").glob("*/skills/**/evals")), [])

    def test_scripts(self):
        shellcheck = shutil.which("shellcheck")
        for skill in SKILL_DIRS:
            for script in sorted(skill.glob("scripts/*.sh")):
                with self.subTest(script=f"{skill.name}/{script.name}"):
                    self.assertTrue(os.access(script, os.X_OK), "missing executable bit")
                    text = script.read_text(encoding="utf-8")
                    lines = text.split("\n")
                    self.assertTrue(lines[1].startswith("# ") and len(lines[1]) > 2, "line 2 must be '# <summary>'")
                    self.assertIn("set -euo pipefail", text)
                    subprocess.run(["bash", "-n", str(script)], check=True)
                    if shellcheck:
                        subprocess.run([shellcheck, str(script)], check=True)


if __name__ == "__main__":
    unittest.main()

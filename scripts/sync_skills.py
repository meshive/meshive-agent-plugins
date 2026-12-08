#!/usr/bin/env python3
"""Copy skills/ (minus evals/) into each plugin's skills/ folder.

Usage: python3 scripts/sync_skills.py [--check]
--check changes nothing and exits 1 when a plugin copy differs from skills/.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
TARGETS = [ROOT / "plugins" / "claude" / "skills", ROOT / "plugins" / "openai" / "skills"]
EXCLUDED = {"evals"}


def read_files(folder, skip_excluded):
    """Relative file path -> bytes for every file under folder."""
    if not folder.is_dir():
        return {}
    return {
        str(p.relative_to(folder)): p.read_bytes()
        for p in sorted(folder.rglob("*"))
        if p.is_file() and not (skip_excluded and EXCLUDED & set(p.relative_to(folder).parts))
    }


def remove_empty_dirs(folder):
    for sub in sorted((p for p in folder.rglob("*") if p.is_dir()), reverse=True):
        if not any(sub.iterdir()):
            sub.rmdir()


def sync(check=False):
    """Make every target match SOURCE; return the relative paths that differed."""
    skills = sorted(p for p in SOURCE.iterdir() if p.is_dir()) if SOURCE.is_dir() else []
    names = {s.name for s in skills}
    differing = []
    for target in TARGETS:
        rel_target = target.relative_to(ROOT)
        if target.is_dir():
            for stale in sorted(p for p in target.iterdir() if p.name not in names):
                differing.append(str(rel_target / stale.name))
                if not check:
                    shutil.rmtree(stale) if stale.is_dir() else stale.unlink()
        for skill in skills:
            want = read_files(skill, skip_excluded=True)
            copy = target / skill.name
            have = read_files(copy, skip_excluded=False)
            for rel in sorted(set(want) | set(have)):
                if want.get(rel) != have.get(rel):
                    differing.append(str(rel_target / skill.name / rel))
            if check:
                continue
            for rel, data in want.items():
                if have.get(rel) != data:
                    dest = copy / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                    shutil.copymode(skill / rel, dest)
            for rel in set(have) - set(want):
                (copy / rel).unlink()
            if copy.is_dir():
                remove_empty_dirs(copy)
    return differing


def main(argv):
    check = "--check" in argv
    differing = sync(check=check)
    for path in differing:
        print(("differs: " if check else "synced: ") + path)
    return 1 if check and differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

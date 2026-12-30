#!/usr/bin/env python3
"""Make the same four mistakes in dbt-core, dbt Fusion and dbt-oss, and see who notices.

    python try.py               set up all three and run everything
    python try.py oss           just one of them (core, fusion or oss)
    python try.py --show        also print what dbt said
    python try.py --today       what an unpinned pip install would give you right now
    python try.py --check       fail if any result differs from expected.json

Needs Python 3.11 or newer and nothing else. Everything goes in .venvs/ and a
temporary folder, so your own dbt install isn't touched.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
FLAVOURS = {
    "core": ("dbt-core", "envs/dbt-core.txt"),
    "fusion": ("dbt Fusion", "envs/dbt-fusion.txt"),
    "oss": ("dbt-oss", "envs/dbt-oss.txt"),
}
STRICT = ["--static-analysis", "strict"]  # only v2 has this flag

# (label, folder in mistakes/, dbt command, extra flags for the two v2 builds)
STEPS = [
    ("No mistakes: build", None, ["build"], []),
    ("YAML typo: parse", "1-yaml-typo", ["parse"], []),
    ("Missing macro: parse", "2-missing-macro", ["parse"], []),
    ("Missing variable: parse", "3-missing-variable", ["parse"], []),
    ("Missing variable: compile", "3-missing-variable", ["compile"], []),
    ("Missing column: compile", "4-missing-column", ["compile"], STRICT),
    ("Missing column: run", "4-missing-column", ["run"], []),
]


def set_up(key):
    """Create a virtual environment for one flavour and return its dbt command."""
    _, requirements = FLAVOURS[key]
    folder = ROOT / ".venvs" / key
    scripts = folder / ("Scripts" if WINDOWS else "bin")
    dbt = scripts / ("dbt.exe" if WINDOWS else "dbt")
    wanted = (ROOT / requirements).read_text()
    stamp = folder / "installed.txt"
    if not (dbt.exists() and stamp.exists() and stamp.read_text() == wanted):
        print(f"Setting up {FLAVOURS[key][0]} (first run only)...", flush=True)
        venv.create(folder, with_pip=True, clear=True)
        python = scripts / ("python.exe" if WINDOWS else "python")
        subprocess.run(
            [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
             "-r", str(ROOT / requirements)],
            check=True,
        )
        stamp.write_text(wanted)
    return str(dbt)


def run_step(dbt, key, mistake, command, v2_flags):
    """Copy the project somewhere temporary, add the mistake, run dbt on it."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work = Path(tmp) / "project"
        shutil.copytree(ROOT / "project", work)
        if mistake:
            shutil.copytree(ROOT / "mistakes" / mistake, work, dirs_exist_ok=True)
        env = {
            **os.environ,
            "DBT_PROFILES_DIR": str(work),
            "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
            "DO_NOT_TRACK": "1",
            "NO_COLOR": "1",
            "PYTHONUTF8": "1",
        }
        full = [dbt, *command, *([] if key == "core" else v2_flags)]
        done = subprocess.run(full, cwd=work, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    output = re.sub(r"\x1b\[[0-9;]*m", "", done.stdout)
    if done.returncode:
        result = "Stopped"
    elif re.search(r"\[warning\]", output, re.I):
        result = "Warned, passed"
    else:
        result = "Passed"
    return result, " ".join(["dbt", *full[1:]]), output


def today():
    """Ask PyPI which version an unpinned install would pick today."""
    for package in ("dbt-core", "dbt", "dbt-oss", "dbt-snowflake", "dbt-bigquery", "dbt-redshift"):
        with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/json", timeout=30) as reply:
            version = json.load(reply)["info"]["version"]
        print(f"pip install {package:<14} -> {version:<9} (v{version.split('.')[0]})")


def main():
    if sys.version_info < (3, 11):
        sys.exit(f"This needs Python 3.11 or newer. You ran it with {sys.version.split()[0]}.")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("flavour", nargs="*", metavar="core|fusion|oss")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--today", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.today:
        return today()
    unknown = set(args.flavour) - set(FLAVOURS)
    if unknown:
        parser.error(f"unknown: {', '.join(sorted(unknown))}. Choose from core, fusion, oss.")
    keys = args.flavour or list(FLAVOURS)

    commands = {key: set_up(key) for key in keys}
    results = {}
    for label, mistake, command, v2_flags in STEPS:
        for key in keys:
            result, shown, output = run_step(commands[key], key, mistake, command, v2_flags)
            results.setdefault(label, {})[key] = result
            if args.show:
                print(f"\n===== {FLAVOURS[key][0]} | {label} | {shown} | {result} =====\n{output.strip()}")

    print("\n" + " " * 28 + "".join(f"{FLAVOURS[k][0]:<18}" for k in keys))
    for label, row in results.items():
        print(f"{label:<28}" + "".join(f"{row[k]:<18}" for k in keys))
    print("\nStopped = dbt refused to carry on. Passed = exit code 0, no complaint.")

    if args.check:
        expected = json.loads((ROOT / "expected.json").read_text())
        wrong = [f"{label} / {k}: expected {expected[label][k]}, got {row[k]}"
                 for label, row in results.items() for k in keys if expected[label][k] != row[k]]
        if wrong:
            sys.exit("\nDifferent from expected.json:\n" + "\n".join(wrong))
        print("Matches expected.json.")


if __name__ == "__main__":
    main()

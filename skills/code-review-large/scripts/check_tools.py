#!/usr/bin/env python3
"""Report which review tools this machine and repository can use, and how to get the rest.

It only inspects. It never installs anything: it prints the commands, explains what
each tool is for, and leaves the decision to the user.

Usage:
  check_tools.py [--repo PATH] [--json] [--no-verify]
    --repo PATH   repository or worktree to inspect (default: current directory)
    --json        machine-readable output
    --no-verify   do not ask Homebrew whether a formula exists (the check is read-only,
                  but it spawns `brew info` once per missing tool)

Standard library only; Python 3.8+.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import subprocess

# kind: "global"  -> a single binary the user can install once (brew, go install, ...)
#       "project" -> comes from the repository's own lockfile; install it in the worktree
#                    with the repository's tool, never globally and never by editing the
#                    repository's manifests.
TOOLS = [
    {
        "name": "gh", "bin": "gh", "stack": "always", "kind": "global", "needed_for": "PR mode",
        "purpose": "GitHub CLI: PR metadata, review threads and the file list.",
        "usage": "gh pr view N --json ...;  gh api --paginate repos/O/R/pulls/N/files",
        "install": {"brew": "brew install gh", "apt": "see https://github.com/cli/cli/blob/trunk/docs/install_linux.md"},
        "formula": "gh",
    },
    {
        "name": "oasdiff", "bin": "oasdiff", "stack": "openapi", "kind": "global", "needed_for": "API contract diff",
        "purpose": "Compares two OpenAPI documents and lists breaking changes.",
        "usage": "oasdiff breaking BASE_openapi.json HEAD_openapi.json;  oasdiff changelog BASE HEAD",
        "install": {"brew": "brew install oasdiff", "go": "go install github.com/oasdiff/oasdiff@latest"},
        "formula": "oasdiff",
    },
    {
        "name": "ruff", "bin": "ruff", "stack": "python", "kind": "project", "needed_for": "lint (Python)",
        "purpose": "Python linter. Use the version the repository pins: a newer global ruff can apply different rules.",
        "usage": "poetry run ruff check src tests --output-format concise   (or .venv/bin/ruff)",
        "install": {"project": "in the worktree: poetry install --with dev   (or: uv sync / pip install -e .[dev])"},
        "global_fallback": {"brew": "brew install ruff", "pipx": "pipx install ruff"},
        "formula": "ruff",
    },
    {
        "name": "import-linter", "bin": "lint-imports", "stack": "importlinter", "kind": "project",
        "needed_for": "architecture / layer contracts",
        "purpose": "Enforces the import contracts a repository declares (layers, forbidden imports). The command is `lint-imports`. It must run inside the project environment, because it imports the package.",
        "usage": "cd <package root> && poetry run lint-imports",
        "install": {"project": "in the worktree: poetry install --with dev   (the contracts and the dependency come from the head's own lockfile)"},
    },
    {
        "name": "gitleaks", "bin": "gitleaks", "stack": "always", "kind": "global", "needed_for": "secrets in the commits",
        "purpose": "Scans commits for committed secrets. Used on the `skim` tier and on config, env and deploy files.",
        "usage": "gitleaks git <worktree> --log-opts=\"BASE..HEAD\" --no-banner   (v8.19+; older: gitleaks detect)",
        "install": {"brew": "brew install gitleaks", "go": "go install github.com/zricethezav/gitleaks/v8@latest"},
        "formula": "gitleaks",
    },
    {
        "name": "hadolint", "bin": "hadolint", "stack": "docker", "kind": "global", "needed_for": "Dockerfile lint",
        "purpose": "Lints Dockerfiles for build and security mistakes.",
        "usage": "hadolint path/to/Dockerfile",
        "install": {"brew": "brew install hadolint", "docker": "docker run --rm -i hadolint/hadolint < Dockerfile"},
        "formula": "hadolint",
    },
    {
        "name": "actionlint", "bin": "actionlint", "stack": "actions", "kind": "global", "needed_for": "workflow lint",
        "purpose": "Lints GitHub Actions workflows.",
        "usage": "actionlint   (run at the repository root)",
        "install": {"brew": "brew install actionlint", "go": "go install github.com/rhysd/actionlint/cmd/actionlint@latest"},
        "formula": "actionlint",
    },
    {
        "name": "golangci-lint", "bin": "golangci-lint", "stack": "go", "kind": "global", "needed_for": "lint (Go)",
        "purpose": "Go linter aggregator. Prefer the version in the repository's CI config.",
        "usage": "golangci-lint run ./...   (inside each Go module)",
        "install": {"brew": "brew install golangci-lint", "other": "release binaries: https://golangci-lint.run/welcome/install/"},
        "formula": "golangci-lint",
    },
    {
        "name": "node dependencies", "bin": None, "stack": "node", "kind": "project", "needed_for": "tsc / vitest / eslint",
        "purpose": "The repository's own node_modules, which provide tsc, vitest and eslint at the pinned versions.",
        "usage": "npx tsc --noEmit;  npx vitest run;  npx eslint .",
        "install": {"project": "in the worktree: npm ci --ignore-scripts   (or pnpm i --frozen-lockfile --ignore-scripts / yarn --immutable --mode=skip-build)"},
        "probe": "node_modules",
    },
    {
        "name": "docker", "bin": "docker", "stack": "docker", "kind": "global", "needed_for": "image build",
        "purpose": "Builds the image to prove a Dockerfile or entrypoint change still builds. A build can pull large layers and needs the daemon running.",
        "usage": "docker build -f Dockerfile --target <stage> .",
        "install": {"brew": "install Docker Desktop or Colima; this skill does not install a daemon"},
    },
]


def detect_stacks(repo: str) -> dict:
    def has(*patterns: str) -> bool:
        return any(glob.glob(os.path.join(repo, p), recursive=True) for p in patterns)

    def grep(path_glob: str, needle: str) -> bool:
        for p in glob.glob(os.path.join(repo, path_glob), recursive=True):
            try:
                if needle in open(p, encoding="utf-8", errors="ignore").read():
                    return True
            except OSError:
                pass
        return False

    return {
        "always": True,
        "python": has("pyproject.toml", "*/pyproject.toml", "requirements*.txt"),
        "go": has("go.mod", "*/go.mod"),
        "node": has("package.json", "*/package.json"),
        "docker": has("Dockerfile*", "*/Dockerfile*", "compose*.y*ml"),
        "actions": has(".github/workflows/*.y*ml"),
        "openapi": any("node_modules" not in p for p in glob.glob(os.path.join(repo, "**/openapi*.json"), recursive=True))
        or has("**/openapi*.y*ml") or has("*/openapi/*.json"),
        "importlinter": has(".importlinter", "*/.importlinter") or grep("**/pyproject.toml", "[tool.importlinter]")
        or grep("**/setup.cfg", "[importlinter]"),
    }


def managers() -> dict:
    names = ["brew", "apt-get", "dnf", "pipx", "pip3", "poetry", "uv", "go", "npm", "docker"]
    return {n: shutil.which(n) is not None for n in names}


def locate(tool: dict, repo: str) -> str | None:
    if tool.get("probe"):
        found = glob.glob(os.path.join(repo, "**", tool["probe"]), recursive=True)
        return found[0] if found else None
    b = tool["bin"]
    for rel in (".venv/bin", "*/.venv/bin", "node_modules/.bin", "*/node_modules/.bin"):
        for d in glob.glob(os.path.join(repo, rel)):
            p = os.path.join(d, b)
            if os.path.exists(p):
                return p
    return shutil.which(b)


def brew_formula_exists(formula: str) -> bool:
    try:
        r = subprocess.run(["brew", "info", "--json=v2", formula], capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and bool(json.loads(r.stdout).get("formulae"))
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return False


def _project_install(tool: dict, mgrs: dict) -> dict:
    out = {"command": tool["install"]["project"], "where": "worktree (project environment)", "needs_confirmation": True}
    fb = tool.get("global_fallback")
    if fb and mgrs["brew"] and "brew" in fb:
        out["global_fallback"] = fb["brew"] + "   (version may differ from the one the project pins)"
    return out


def _brew_note(tool: dict, verify: bool) -> str | None:
    if not (tool.get("formula") and verify):
        return None
    if brew_formula_exists(tool["formula"]):
        return "formula found by `brew info`"
    return "formula NOT found; check the name or use another route"


def pick_install(tool: dict, mgrs: dict, verify: bool) -> dict:
    """Choose the install command that fits this machine. Never runs it."""
    inst = tool["install"]
    if tool["kind"] == "project":
        return _project_install(tool, mgrs)
    for mgr in ("brew", "go", "pipx", "docker"):
        if mgr in inst and mgrs.get(mgr):
            note = _brew_note(tool, verify) if mgr == "brew" else None
            return {"command": inst[mgr], "where": "global (%s)" % mgr, "needs_confirmation": True, "note": note}
    other = inst.get("other") or inst.get("apt") or next(iter(inst.values()))
    return {"command": other, "where": "manual", "needs_confirmation": True,
            "note": "no supported package manager found for the automatic routes"}


def print_report(result: dict, rows: list[dict]) -> None:
    m = result["machine"]
    print("machine: %s %s | package managers: %s" % (m["os"], m["arch"], ", ".join(m["package_managers"]) or "none"))
    print("repo:    %s | detected: %s\n" % (result["repo"], ", ".join(result["stacks"]) or "nothing specific"))
    missing = [r for r in rows if not r["available"]]
    for r in rows:
        mark = "ok     " if r["available"] else "MISSING"
        print("[%s] %-18s %-30s %s" % (mark, r["name"], r["needed_for"], r["path"] or ""))
    if missing:
        print("\nTo get the missing tools (nothing was installed; every command needs your confirmation):")
        for r in missing:
            i = r["install"]
            print("\n- %s  [%s]" % (r["name"], r["kind"]))
            print("    what:    %s" % r["purpose"])
            print("    use:     %s" % r["usage"])
            print("    install: %s    <- %s" % (i["command"], i["where"]))
            if i.get("note"):
                print("    note:    %s" % i["note"])
            if i.get("global_fallback"):
                print("    or:      %s" % i["global_fallback"])
    else:
        print("\nAll applicable tools are available.")



def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-verify", action="store_true")
    a = ap.parse_args()
    repo = os.path.realpath(a.repo)
    if not os.path.isdir(repo):
        raise SystemExit("--repo is not a directory: %r" % a.repo)

    mgrs = managers()
    stacks = detect_stacks(repo)
    verify = (not a.no_verify) and mgrs["brew"]
    rows = []
    for t in TOOLS:
        if not stacks.get(t["stack"]):
            continue
        path = locate(t, repo)
        row = {"name": t["name"], "applies_because": t["stack"], "kind": t["kind"], "needed_for": t["needed_for"],
               "available": path is not None, "path": path, "purpose": t["purpose"], "usage": t["usage"]}
        if not row["available"]:
            row["install"] = pick_install(t, mgrs, verify)
        rows.append(row)

    result = {
        "machine": {"os": platform.system(), "arch": platform.machine(), "package_managers": [k for k, v in mgrs.items() if v]},
        "repo": repo, "stacks": [k for k, v in stacks.items() if v and k != "always"], "tools": rows,
    }
    if a.json:
        print(json.dumps(result, indent=2))
        return

    print_report(result, rows)


if __name__ == "__main__":
    main()

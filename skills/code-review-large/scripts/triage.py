#!/usr/bin/env python3
"""Triage a large change into risk tiers and review shards.

Deterministic first pass for the `code-review-large` skill. It reads only file
metadata (path, status, line counts), never file contents, so it works for a
pull request whose diff the hosting API refuses to return (GitHub: > 300 files).

Usage:
  triage.py --pr 127 [--repo owner/name]        # metadata via `gh api`, no checkout
  triage.py --base origin/master --head HEAD    # local git, merge-base diff
Options:
  --max-lines N   changed lines per shard   (default 2500)
  --max-files N   files per shard           (default 40)
  --out FILE      write the JSON there instead of stdout
  --summary       print a human summary to stderr

Standard library only; Python 3.8+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

LARGE_FILES = 40
LARGE_LINES = 3000
GITHUB_DIFF_FILE_LIMIT = 300

GENERATED = re.compile(
    r"(^|/)(poetry\.lock|package-lock\.json|yarn\.lock|pnpm-lock\.yaml|go\.sum|Cargo\.lock|uv\.lock)$"
    r"|(^|/)(openapi|swagger)[^/]*\.(json|ya?ml)$|(^|/)openapi/.*\.(json|ya?ml|ts)$"
    r"|\.generated\.|_generated\.|\.pb\.go$|\.snap$|(^|/)schema\.d\.ts$|(^|/)(dist|build|vendor|node_modules)/"
)
TEST = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.(go|py)$|\.(test|spec)\.[jt]sx?$")
DOCS = re.compile(r"\.(md|mdx|rst|txt)$|(^|/)docs?/")
SEED = re.compile(r"(^|/)(seed|fixtures?|testdata)/")
DEPLOY = re.compile(
    r"(^|/)(Dockerfile[^/]*|entrypoint[^/]*|compose[^/]*\.ya?ml|Makefile|helm|charts?|k8s|terraform)(/|$)"
    r"|(^|/)\.github/workflows/|catalog-info\.ya?ml$"
)
MIGRATION = re.compile(r"(^|/)(migrations?|alembic|versions)/|\.sql$|alembic\.ini$|(^|/)schema[^/]*\.")
CONFIG = re.compile(r"\.(toml|ini|cfg|ya?ml|json|env[^/]*)$|(^|/)\.env")
# Path words that mean a trust boundary. Deliberately NOT "session": in many codebases a
# session is a domain concept (a chat session), not an authentication one. Add it back
# through a repo's REVIEW.md "Always check" list when it really is auth there.
SENSITIVE = re.compile(
    r"auth|security|guard|identity|token|crypto|secret|credential|permission|policy|"
    r"login|sso|oauth|cors|csrf|rbac",
    re.I,
)
SENSITIVE_WORD = re.compile(r"(^|[/_.-])(origin|acl)([/_.-]|$)", re.I)
CONCURRENCY = re.compile(
    r"apply|commit|lock|transaction|versioning|version|store|repository|bulk|import|restore|"
    r"queue|worker|retry|idempot|precondition|atomic",
    re.I,
)
SRC_EXT = re.compile(r"\.(py|go|ts|tsx|js|jsx|java|kt|rs|rb|cs|sh)$")
AGENT_FILE = re.compile(r"(^|/)(AGENTS|CLAUDE|REVIEW)\.md$|(^|/)\.claude/|(^|/)\.agents/|SKILL\.md$")

# Score = what the kind of file is worth + churn + the bonuses below. Docs, seed and
# generated files have no kind weight: they never reach the deep/standard tiers.
KIND_WEIGHT = {"src": 2.0, "test": 1.0, "config": 1.5, "deploy": 2.0, "migration": 3.0, "other": 1.0}
SENSITIVE_WEIGHT = 3.0
CONCURRENCY_WEIGHT = 1.5
REMOVED_WEIGHT = 1.0  # a removed source or test file: what it protected must be accounted for
AGENT_FILE_WEIGHT = 2.0
DEEP_AT = 6.0
STANDARD_AT = 3.0

# (changed-lines multiplier, files multiplier) over --max-lines / --max-files.
# Lower-risk tiers get bigger shards: they are read faster and need fewer agents.
TIER_LIMITS = {"deep": (1.0, 1.0), "standard": (1.5, 1.5), "skim": (2.0, 2.0)}


REF_OK = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._/@~^+-]*$")
REPO_OK = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def checked_ref(value: str, what: str) -> str:
    """Refuse values git or gh could read as an option (leading '-') or a shell-ish token."""
    if not REF_OK.match(value) or ".." in value.replace("...", ""):
        sys.exit("invalid %s: %r" % (what, value))
    return value


def checked_out_path(value: str) -> str:
    """Only write the report under the current directory or the system temp directory."""
    target = os.path.realpath(value)
    roots = [os.path.realpath(os.getcwd()), os.path.realpath(tempfile.gettempdir())]
    if not any(os.path.commonpath([target, r]) == r for r in roots):
        sys.exit("--out must be inside the current directory or the temp directory: %r" % value)
    return target


def run(cmd: list[str]) -> str:
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), out.stderr.strip()))
    return out.stdout


def files_from_pr(pr: int, repo: str | None) -> tuple[list[dict], dict]:
    if not repo:
        repo = run(["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]).strip()
    raw = run([
        "gh", "api", "--paginate", "repos/%s/pulls/%d/files" % (repo, pr),
        "--jq", r'.[] | [.filename, .status, (.additions|tostring), (.deletions|tostring), (.previous_filename // "")] | @tsv',
    ])
    files = []
    for line in raw.splitlines():
        path, status, add, dele, prev = (line.split("\t") + [""] * 5)[:5]
        files.append({"path": path, "status": status, "additions": int(add), "deletions": int(dele), "previous": prev or None})
    meta = json.loads(run(["gh", "pr", "view", str(pr), "--repo", repo, "--json", "title,state,baseRefName,headRefName,commits"]))
    info = {
        "source": "pr", "repo": repo, "pr": pr, "title": meta["title"], "state": meta["state"],
        "base": meta["baseRefName"], "head": meta["headRefName"],
        "commits": [c["messageHeadline"] for c in meta["commits"]],
    }
    return files, info


def files_from_git(base: str, head: str) -> tuple[list[dict], dict]:
    mb = run(["git", "merge-base", base, head]).strip()
    num = run(["git", "diff", "-M", "--numstat", "-z", mb, head]).split("\0")
    stat = run(["git", "diff", "-M", "--name-status", "-z", mb, head]).split("\0")
    counts: dict[str, tuple[int, int]] = {}
    i = 0
    while i < len(num) and num[i]:
        a, d, rest = num[i].split("\t", 2)
        if rest == "":  # rename: next two NUL fields are old, new
            path = num[i + 2]
            i += 3
        else:
            path = rest
            i += 1
        counts[path] = (0 if a == "-" else int(a), 0 if d == "-" else int(d))
    files, i = [], 0
    names = {"A": "added", "M": "modified", "D": "removed"}
    while i < len(stat) and stat[i]:
        code = stat[i]
        if code[0] in "RC":
            prev, path = stat[i + 1], stat[i + 2]
            i += 3
            status = "renamed"
        else:
            prev, path = None, stat[i + 1]
            i += 2
            status = names.get(code[0], "modified")
        a, d = counts.get(path, (0, 0))
        files.append({"path": path, "status": status, "additions": a, "deletions": d, "previous": prev})
    log = run(["git", "log", "--format=%s", "%s..%s" % (mb, head)]).splitlines()
    info = {"source": "git", "base": base, "head": head, "merge_base": mb, "commits": log}
    return files, info


def kind_of(path: str) -> str:
    for kind, rx in (("generated", GENERATED), ("test", TEST), ("seed", SEED), ("migration", MIGRATION),
                     ("deploy", DEPLOY), ("docs", DOCS), ("config", CONFIG)):
        if rx.search(path):
            return kind
    return "src" if SRC_EXT.search(path) else "other"


def flags_of(path: str, status: str, kind: str) -> list[str]:
    flags = []
    if (SENSITIVE.search(path) or SENSITIVE_WORD.search(path)) and kind not in ("docs", "generated", "seed"):
        flags.append("sensitive")
    if CONCURRENCY.search(path) and kind == "src":
        flags.append("state-or-concurrency")
    if AGENT_FILE.search(path):
        flags.append("agent-instructions")
    if status == "removed" and kind == "src":
        flags.append("removed-code")
    if status == "removed" and kind == "test":
        flags.append("removed-test")
    return flags


def score_of(kind: str, churn: int, flags: list[str]) -> float:
    score = KIND_WEIGHT.get(kind, 0.0) + min(churn, 400) / 100.0
    if "sensitive" in flags:
        # A test of a sensitive module matters less than the module itself.
        score += SENSITIVE_WEIGHT / 2 if kind == "test" else SENSITIVE_WEIGHT
    if "state-or-concurrency" in flags:
        score += CONCURRENCY_WEIGHT
    if "removed-code" in flags or "removed-test" in flags:
        score += REMOVED_WEIGHT
    if "agent-instructions" in flags:
        score += AGENT_FILE_WEIGHT
    return score


def tier_of(kind: str, pure_move: bool, score: float) -> tuple[str, str]:
    if kind == "generated":
        return "skip", "generated or lock file: verify by regeneration/diff tool, not by reading"
    if pure_move:
        return "skip", "pure move/rename: confirm with git diff -M, no content change"
    if kind in ("docs", "seed"):
        return "docs", "checked against code by the claims ledger, not read as code"
    if score >= DEEP_AT:
        return "deep", "score %.1f >= %.0f" % (score, DEEP_AT)
    if score >= STANDARD_AT:
        return "standard", "score %.1f" % score
    return "skim", "score %.1f" % score


def classify(f: dict) -> dict:
    path, status = f["path"], f["status"]
    churn = f["additions"] + f["deletions"]
    kind = kind_of(path)
    flags = flags_of(path, status, kind)
    score = score_of(kind, churn, flags)
    tier, why = tier_of(kind, status == "renamed" and churn <= 2, score)
    return dict(f, kind=kind, flags=flags, churn=churn, score=round(score, 1), tier=tier, why=why)


def area_key(path: str) -> str:
    """Group by the directory that owns the code, ignoring src/tests layout noise."""
    parts = [p for p in path.split("/")[:-1] if p not in ("src", "tests", "test", "__tests__")]
    return "/".join(parts[:4]) or "(root)"


def pair_test_areas(items: list[dict]) -> dict[str, str]:
    """Map a test file's area to the source area it covers, so they share a shard.

    Handles the common `P/src/P/R` source layout against `P/tests/R`: the test area
    `P/R` pairs with the source area `P/P/R` when that exists.
    """
    src_areas = {area_key(i["path"]) for i in items if i["kind"] == "src"}
    mapping = {}
    for i in items:
        if i["kind"] != "test":
            continue
        area = area_key(i["path"])
        head, _, rest = area.partition("/")
        candidate = "%s/%s/%s" % (head, head, rest) if rest else "%s/%s" % (head, head)
        if area not in src_areas and candidate in src_areas:
            mapping[area] = candidate
    return mapping


def make_shards(items: list[dict], max_lines: int, max_files: int) -> list[dict]:
    pairing = pair_test_areas(items)

    def shard_area(it: dict) -> str:
        area = area_key(it["path"])
        return pairing.get(area, area) if it["kind"] == "test" else area

    shards = []
    for tier in ("deep", "standard", "skim"):
        lines_mul, files_mul = TIER_LIMITS[tier]
        lim_lines, lim_files = int(max_lines * lines_mul), int(max_files * files_mul)
        group = sorted(
            (i for i in items if i["tier"] == tier),
            key=lambda x: (shard_area(x), x["kind"] == "test", x["path"]),
        )
        cur: list[dict] = []
        lines = 0
        for it in group:
            if cur and (lines + it["churn"] > lim_lines or len(cur) >= lim_files):
                shards.append(_shard(tier, cur, shard_area))
                cur, lines = [], 0
            cur.append(it)
            lines += it["churn"]
        if cur:
            shards.append(_shard(tier, cur, shard_area))
    for n, s in enumerate(shards, 1):
        s["id"] = "S%02d" % n
    return shards


def _shard(tier: str, items: list[dict], shard_area) -> dict:
    areas = sorted({shard_area(i) for i in items})
    return {
        "tier": tier,
        "area": areas[0] if len(areas) == 1 else "%s (+%d more)" % (areas[0], len(areas) - 1),
        "areas": areas,
        "files": len(items),
        "changed_lines": sum(i["churn"] for i in items),
        "max_score": max(i["score"] for i in items),
        "paths": [i["path"] for i in items],
    }


def print_summary(result: dict, shards: list[dict], deep_n: int, std_n: int) -> None:
    t = result["totals"]
    print("files=%d lines=%d commits=%d large=%s" % (t["files"], t["changed_lines"], t["commits"], result["is_large"]), file=sys.stderr)
    print("status:", t["by_status"], file=sys.stderr)
    print("kind:  ", t["by_kind"], file=sys.stderr)
    print("tier:  ", dict(t["by_tier"]), file=sys.stderr)
    print("shards:", len(shards), "(deep %d, standard %d)" % (deep_n, std_n), file=sys.stderr)
    for s in shards:
        print("  %s %-8s %5d lines %3d files  max=%.1f  %s" % (s["id"], s["tier"], s["changed_lines"], s["files"], s["max_score"], s["area"]), file=sys.stderr)
    for label in ("removed_tests", "agent_instruction_files"):
        if result[label]:
            print("%s: %d" % (label, len(result[label])), file=sys.stderr)



def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pr", type=int)
    ap.add_argument("--repo")
    ap.add_argument("--base")
    ap.add_argument("--head")
    ap.add_argument("--max-lines", type=int, default=2500)
    ap.add_argument("--max-files", type=int, default=40)
    ap.add_argument("--out")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()

    if a.pr:
        if a.repo and not REPO_OK.match(a.repo):
            sys.exit("invalid --repo (expected owner/name): %r" % a.repo)
        raw, info = files_from_pr(a.pr, a.repo)
    elif a.base and a.head:
        raw, info = files_from_git(checked_ref(a.base, "--base"), checked_ref(a.head, "--head"))
    else:
        ap.error("give --pr N, or --base REF and --head REF")

    items = [classify(f) for f in raw]
    shards = make_shards(items, a.max_lines, a.max_files)
    total_lines = sum(i["churn"] for i in items)

    tiers: dict[str, dict] = defaultdict(lambda: {"files": 0, "lines": 0})
    for i in items:
        tiers[i["tier"]]["files"] += 1
        tiers[i["tier"]]["lines"] += i["churn"]
    by_kind = Counter(i["kind"] for i in items)
    by_status = Counter(i["status"] for i in items)

    deep_n = sum(1 for s in shards if s["tier"] == "deep")
    std_n = sum(1 for s in shards if s["tier"] == "standard")
    skim_n = len(shards) - deep_n - std_n
    result = {
        "change": info,
        "is_large": len(items) > LARGE_FILES or total_lines > LARGE_LINES,
        "github_diff_api_usable": len(items) <= GITHUB_DIFF_FILE_LIMIT,
        "totals": {
            "files": len(items), "changed_lines": total_lines,
            "commits": len(info.get("commits", [])),
            "by_status": dict(sorted(by_status.items())),
            "by_kind": dict(sorted(by_kind.items())), "by_tier": dict(tiers),
        },
        "breaking_commits": [c for c in info.get("commits", []) if re.match(r"^[a-z]+(\(.+\))?!:", c)],
        "behaviour_commits": [c for c in info.get("commits", []) if re.match(r"^(feat|fix|perf)(\(.+\))?!?:", c)],
        "removed_code": [i["path"] for i in items if "removed-code" in i["flags"]],
        "removed_tests": [i["path"] for i in items if "removed-test" in i["flags"]],
        "agent_instruction_files": [i["path"] for i in items if "agent-instructions" in i["flags"]],
        "estimated_finder_runs": {
            "deep_shards": deep_n, "standard_shards": std_n, "skim_shards": skim_n,
            "total": deep_n * 3 + std_n + skim_n,
            "note": "deep shards run 3 finders (one per dimension group); verifiers are extra and depend on the candidate count",
        },
        "shards": shards,
        "files": items,
    }
    text = json.dumps(result, indent=2)
    if a.out:
        with open(checked_out_path(a.out), "w") as fh:
            fh.write(text)
    else:
        print(text)
    if a.summary:
        print_summary(result, shards, deep_n, std_n)


if __name__ == "__main__":
    main()

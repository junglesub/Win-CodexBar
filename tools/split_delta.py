#!/usr/bin/env python3
"""Split the personal-vs-main delta into per-theme patches.

Usage: split_delta.py <repo> <base-ref> <personal-ref> <out-dir>

Each modified file is either owned by one theme (path rule) or split hunk by
hunk with keyword rules. A hunk that matches several themes goes to the latest
theme in THEMES order, so earlier patches never need later ones. Unmatched
hunks are listed in unresolved.txt and fall back to DEFAULT_THEME.
"""
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

THEMES = [
    "0101-test-and-toolchain-fixes",
    "0102-claude-cli-without-oauth-fallback",
    "0103-antigravity-local-only",
    "0104-usage-pace-lanes",
    "0105-float-bar",
    "9001-fork-identity-updater",
    "9002-fork-docs",
]
DEFAULT_THEME = "0105-float-bar"

# Files owned whole by one theme (regex on path, first match wins).
PATH_RULES = [
    (r"^rust/src/providers/(jetbrains|grok)/", "0101-test-and-toolchain-fixes"),
    (r"^rust/src/providers/claude/cli_reset\.rs$", "0101-test-and-toolchain-fixes"),
    (r"^rust/src/(pi_session_cost|cost_scanner)/tests", "0101-test-and-toolchain-fixes"),
    (r"^rust/src/codex_accounts/codex_desktop\.rs$", "0101-test-and-toolchain-fixes"),
    (r"^rust/src/core/fetch_context_builder\.rs$", "0102-claude-cli-without-oauth-fallback"),
    (r"^rust/src/providers/claude/", "0102-claude-cli-without-oauth-fallback"),
    (r"^rust/src/providers/antigravity/", "0103-antigravity-local-only"),
    (r"usageSourcePolicy\.ts$", "0103-antigravity-local-only"),
    (r"provider_registry_snapshot\.txt$", "0103-antigravity-local-only"),
    (r"^rust/src/host/command_runner\.rs$", "0103-antigravity-local-only"),
    (r"^rust/src/core/usage_pace\.rs$", "0104-usage-pace-lanes"),
    (r"/src-tauri/src/events\.rs$", "0104-usage-pace-lanes"),
    (r"^rust/src/cli/serve/dashboard/snapshot\.rs$", "0104-usage-pace-lanes"),
    (r"^rust/src/cli/usage", "0104-usage-pace-lanes"),
    (r"^rust/src/notifications/tests\.rs$", "0104-usage-pace-lanes"),
    (r"/lib/(paceAux|formatEta)", "0104-usage-pace-lanes"),
    (r"/lib/(trayProviders|overviewAccountRows)\.ts$", "0104-usage-pace-lanes"),
    (r"/types/generated/PaceSnapshot\.ts$", "0104-usage-pace-lanes"),
    (r"/floatbar/", "0105-float-bar"),
    (r"/styles\.css$", "0105-float-bar"),
    (r"/components/FormControls\.tsx$", "0105-float-bar"),
    (r"^rust/src/updater\.rs$", "9001-fork-identity-updater"),
    (r"/tabs/AboutTab", "9001-fork-identity-updater"),
    (r"/commands/system\.rs$", "9001-fork-identity-updater"),
    (r"/tray_bridge\.rs$", "9001-fork-identity-updater"),
    (r"(^|/)build\.rs$", "9001-fork-identity-updater"),
    (r"^rust/(Cargo\.toml|installer/|wix/)", "9001-fork-identity-updater"),
    (r"^\.github/", "9001-fork-identity-updater"),
    (r"^\.(coderabbit\.yaml|gitignore)$", "9001-fork-identity-updater"),
    (r"^scripts/", "9001-fork-identity-updater"),
    (r"\.md$", "9002-fork-docs"),
]

# Keyword rules for hunks of shared files; every matching theme is collected.
KEYWORD_RULES = [
    (r"elapsed|resets_?[iI]n|[Pp]ace|session_?[lL]abel|weekly_?[lL]abel|tertiary_?[lL]abel|MONTHLY_WINDOW", "0104-usage-pace-lanes"),
    (r"float_?[bB]ar|FloatBar|floatbar", "0105-float-bar"),
    (r"[Aa]ntigravity|\bagy\b|Agy", "0103-antigravity-local-only"),
    (r"[Cc]laude", "0102-claude-cli-without-oauth-fallback"),
    (r"[Uu]pdate[_ ]?[Cc]heck|personal-latest|BUILD_SHA|check_for_updates|[Uu]pdater|auto_?[dD]ownload|install_?on_?quit|update_?channel", "9001-fork-identity-updater"),
    (r"[Ss]park", "0101-test-and-toolchain-fixes"),
    (r"MenuBarMetric", "0105-float-bar"),
    (r"junglesub|AboutCopyright|example\.com", "9001-fork-identity-updater"),
]

# Hunk-level overrides: (path regex, hunk header regex) -> theme.
OVERRIDES = []


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], check=True,
                         capture_output=True).stdout
    # Keep CR bytes: several Windows files mix CRLF and LF lines.
    return out.decode("utf-8", "surrogateescape")


def split_file_diff(text):
    lines = text.split("\n")
    lines = [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    header, hunks, cur = [], [], None
    for line in lines:
        if line.startswith("@@"):
            cur = [line]
            hunks.append(cur)
        elif cur is None:
            header.append(line)
        else:
            cur.append(line)
    return "".join(header), ["".join(h) for h in hunks]


def path_theme(path):
    for pattern, theme in PATH_RULES:
        if re.search(pattern, path):
            return theme
    return None


def hunk_theme(path, hunk):
    for pattern, head, theme in OVERRIDES:
        if re.search(pattern, path) and re.search(head, hunk.splitlines()[0]):
            return theme, True
    changed = "".join(l for l in hunk.split("\n")[1:] if l[:1] in "+-")
    hits = {theme for pattern, theme in KEYWORD_RULES if re.search(pattern, changed)}
    if not hits:
        return DEFAULT_THEME, False
    return max(hits, key=THEMES.index), True


def main():
    repo, base, personal, out = sys.argv[1:5]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    status = git(repo, "diff", "--name-status", "--no-renames", base, personal)
    patches = defaultdict(list)
    deleted, added, unresolved = [], [], []
    for row in status.splitlines():
        kind, path = row.split("\t", 1)
        if kind == "D":
            deleted.append(path)
            continue
        if kind == "A":
            added.append(path)
            continue
        diff = git(repo, "diff", "-U1", "--no-renames", "--binary", base, personal, "--", path)
        header, hunks = split_file_diff(diff)
        owner = path_theme(path)
        groups = defaultdict(list)
        for hunk in hunks:
            if owner:
                groups[owner].append(hunk)
                continue
            theme, matched = hunk_theme(path, hunk)
            if not matched:
                unresolved.append(f"{path} {hunk.splitlines()[0]}")
            groups[theme].append(hunk)
        for theme, selected in groups.items():
            patches[theme].append(header + "".join(selected))
    for theme in THEMES:
        (out / f"{theme}.diff").write_bytes(
            "".join(patches.get(theme, [])).encode("utf-8", "surrogateescape"))
    (out / "deleted.txt").write_text("".join(p + "\n" for p in deleted))
    (out / "added.txt").write_text("".join(p + "\n" for p in added))
    (out / "unresolved.txt").write_text("".join(u + "\n" for u in unresolved))
    for theme in THEMES:
        print(f"{theme}: {len(patches.get(theme, []))} files")
    print(f"deleted {len(deleted)}, added {len(added)}, unresolved hunks {len(unresolved)}")


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate ANSI Tabfile, mark suspected tag residue, and check HTML round-trip."""

import argparse
import re
from pathlib import Path

from check_tabfile import (
    ENTITY,
    Issue,
    base_issues,
    format_issues,
    read_lf,
    snippet,
    split_raw_lines,
)
from check_tabfile import find_issues as html_find_issues

# SGR (Select Graphic Rendition) color/style sequences only; non-SGR or broken ESC is flagged.
SGR = re.compile(r"\x1b\[[0-?]*[ -/]*m")


def find_issues(text: str) -> list[Issue]:
    issues = list(base_issues(text))
    for number, line in enumerate(split_raw_lines(text), 1):
        for char in ("<", ">"):
            pos = line.find(char)
            if pos != -1:
                issues.append(
                    Issue(
                        number,
                        "html-tag",
                        f"{line.count(char)} {char!r} in ANSI Tabfile near {snippet(line, pos)}",
                    )
                )
                break
        entity = ENTITY.search(line)
        if entity:
            issues.append(
                Issue(number, "html-entity", f"HTML entity {entity.group(0)!r}")
            )
        stripped = SGR.sub("", line)
        pos = stripped.find("\x1b")
        if pos != -1:
            issues.append(
                Issue(
                    number,
                    "ansi-escape",
                    f"malformed or non-SGR ANSI escape near {snippet(stripped, pos)}",
                )
            )
    return sorted(issues, key=lambda issue: issue.line)


def roundtrip_issues(html_text: str, ansi_text: str) -> list[Issue]:
    issues = []
    html_lines = split_raw_lines(html_text)
    ansi_lines = split_raw_lines(ansi_text)
    if len(html_lines) != len(ansi_lines):
        issues.append(
            Issue(
                min(len(html_lines), len(ansi_lines)) + 1,
                "roundtrip-line-count",
                f"HTML has {len(html_lines)} lines, ANSI has {len(ansi_lines)} lines",
            )
        )
    for number, (html_line, ansi_line) in enumerate(zip(html_lines, ansi_lines), 1):
        html_fields = html_line.split("\t", 1)
        ansi_fields = ansi_line.split("\t", 1)
        if (
            len(html_fields) == 2
            and len(ansi_fields) == 2
            and html_fields[0] != ansi_fields[0]
        ):
            issues.append(
                Issue(
                    number,
                    "roundtrip-headword",
                    f"headword changed: {html_fields[0]!r} -> {ansi_fields[0]!r}",
                )
            )
        expected = html_line.replace("<br>", r"\n")
        if expected != ansi_line:
            pos = next(
                (i for i, (a, b) in enumerate(zip(expected, ansi_line)) if a != b),
                min(len(expected), len(ansi_line)),
            )
            issues.append(
                Issue(
                    number,
                    "roundtrip-conversion",
                    f"expected {snippet(expected, pos, 45)} but got {snippet(ansi_line, pos, 45)}",
                )
            )
        inverse = ansi_line.replace(r"\n", "<br>")
        if inverse != html_line:
            issues.append(
                Issue(
                    number,
                    "roundtrip-inverse",
                    "ANSI -> HTML inverse does not restore source line (literal \\n collision?)",
                )
            )
    if (
        html_text.replace("<br>", r"\n") != ansi_text
        and len(html_lines) == len(ansi_lines)
        and all(h.replace("<br>", r"\n") == a for h, a in zip(html_lines, ansi_lines))
    ):
        issues.append(
            Issue(
                max(1, len(html_lines)),
                "roundtrip-eof-newline",
                "HTML and ANSI differ in trailing newline at EOF",
            )
        )
    return sorted(issues, key=lambda issue: issue.line)


def check_ansi(text: str) -> None:
    issues = find_issues(text)
    if issues:
        raise ValueError(format_issues(issues))


def check_roundtrip(html_text: str, ansi_text: str) -> None:
    issues = roundtrip_issues(html_text, ansi_text)
    if issues:
        raise ValueError(format_issues(issues))


def collect_issues(html_text: str, ansi_text: str) -> list[Issue]:
    issues = [
        Issue(issue.line, f"html:{issue.category}", issue.detail)
        for issue in html_find_issues(html_text)
    ]
    issues += find_issues(ansi_text)
    issues += roundtrip_issues(html_text, ansi_text)
    return sorted(issues, key=lambda issue: issue.line)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tabfile", type=Path)
    parser.add_argument(
        "html_tabfile",
        type=Path,
        nargs="?",
        help="optional source HTML Tabfile for full forward/inverse round-trip check",
    )
    args = parser.parse_args()
    try:
        ansi_text = read_lf(args.tabfile)
        html_text = read_lf(args.html_tabfile) if args.html_tabfile else None
    except (OSError, UnicodeError) as error:
        raise SystemExit(f"{error}") from error

    issues = (
        collect_issues(html_text, ansi_text)
        if html_text is not None
        else find_issues(ansi_text)
    )
    if issues:
        raise SystemExit(format_issues(issues, args.tabfile))
    print(f"OK: {args.tabfile}")


if __name__ == "__main__":
    main()

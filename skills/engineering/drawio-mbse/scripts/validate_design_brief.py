#!/usr/bin/env python3
"""Validate a self-contained MBSE diagram design brief."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parents[0]
PROFILE_PATH = SKILL_DIR / "assets" / "layout" / "visual-design-profiles.json"


REQUIRED_TOP_LEVEL = {
    "visualProfile",
    "pagePreset",
    "density",
    "primaryReadingDirection",
    "semanticFocus",
    "palette",
    "rails",
    "splitPolicy",
}


def issue(kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "severity": severity, "message": message, **extra}


def load_profiles() -> dict[str, Any]:
    return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def validate(brief: dict[str, Any], profiles: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    missing = sorted(REQUIRED_TOP_LEVEL - set(brief))
    if missing:
        findings.append(issue("missing_required_fields", "critical", "design brief is missing required fields", fields=missing))

    profile_name = brief.get("visualProfile")
    if profile_name not in profiles:
        findings.append(issue("unknown_visual_profile", "critical", "visualProfile is not defined in bundled profiles", visualProfile=profile_name))

    text = json.dumps(brief, ensure_ascii=False)
    forbidden = ["/open-" + "design/", "/home/zhangyangrui/my_programes/open-" + "design", "externalSkill", "externalReference"]
    hits = [item for item in forbidden if item in text]
    if hits:
        findings.append(issue("external_design_dependency", "critical", "design brief must not depend on external page-design skills", hits=hits))

    rails = brief.get("rails", {})
    if not isinstance(rails, dict):
        findings.append(issue("invalid_rails", "critical", "rails must be an object"))
    else:
        if not rails.get("title") or not rails.get("content"):
            findings.append(issue("missing_page_rails", "critical", "title and content rails are mandatory"))
        if rails.get("noteRail") not in {"bottom", "right", "left", "none", None}:
            findings.append(issue("invalid_note_rail", "warn", "noteRail should be bottom/right/left/none", noteRail=rails.get("noteRail")))
        if rails.get("legendRail") not in {"bottom", "right", "left", "none", None}:
            findings.append(issue("invalid_legend_rail", "warn", "legendRail should be bottom/right/left/none", legendRail=rails.get("legendRail")))

    split_policy = brief.get("splitPolicy", {})
    if not isinstance(split_policy, dict):
        findings.append(issue("invalid_split_policy", "critical", "splitPolicy must be an object"))
    else:
        for key in ("maxNodes", "maxEdges", "maxInlineEdgeLabelsPerCorridor"):
            if key not in split_policy:
                findings.append(issue("missing_split_policy", "warn", f"splitPolicy.{key} is missing", field=key))

    for page in brief.get("pages", []):
        if page.get("visualProfile") and page["visualProfile"] not in profiles:
            findings.append(issue("unknown_page_visual_profile", "critical", "page override uses an unknown visual profile", page=page.get("id") or page.get("name"), visualProfile=page["visualProfile"]))

    return {
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# MBSE Design Brief Review",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    if not report["findings"]:
        lines.extend(["No design-brief findings.", ""])
    for finding in report["findings"]:
        lines.append(f"- **{finding['severity'].upper()} {finding['type']}**: {finding['message']}")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design_brief", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    brief = json.loads(args.design_brief.read_text(encoding="utf-8"))
    report = validate(brief, load_profiles())
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(args.md_out, report)
    if report["critical_count"] and not args.warn_only:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

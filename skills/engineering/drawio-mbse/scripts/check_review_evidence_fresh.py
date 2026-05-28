#!/usr/bin/env python3
"""Check that draw.io MBSE review evidence was generated from current inputs.

This catches a common false-pass mode: a report reuses old review JSON/Markdown
after the review scripts, draw.io model, SVG exports, or PNG exports changed.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent


def mtime(path: Path) -> float:
    return path.stat().st_mtime


def latest(paths: list[Path]) -> tuple[float, Path | None]:
    existing = [path for path in paths if path.exists()]
    if not existing:
        return 0.0, None
    newest = max(existing, key=mtime)
    return mtime(newest), newest


def collect_files(path: Path, pattern: str) -> list[Path]:
    if not path.exists():
        return []
    if path.is_file():
        return [path] if path.match(pattern) else []
    return sorted(item for item in path.glob(pattern) if item.is_file())


def issue(kind: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "severity": severity, "message": message, **extra}


def review_file(
    evidence_file: Path,
    required_inputs: list[Path],
    findings: list[dict[str, Any]],
    label: str,
) -> None:
    if not evidence_file.exists():
        findings.append(issue("missing_review_evidence", "critical", f"{label} evidence is missing", file=str(evidence_file)))
        return

    newest_input_time, newest_input = latest(required_inputs)
    if newest_input and mtime(evidence_file) < newest_input_time:
        findings.append(
            issue(
                "stale_review_evidence",
                "critical",
                f"{label} evidence is older than its input or review script",
                file=str(evidence_file),
                newestInput=str(newest_input),
                evidenceMtime=mtime(evidence_file),
                newestInputMtime=newest_input_time,
            )
        )


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Review Evidence Freshness",
        "",
        f"- Critical findings: {report['critical_count']}",
        f"- Warnings: {report['warning_count']}",
        "",
    ]
    if not report["findings"]:
        lines.extend(["No stale review evidence found.", ""])
        return "\n".join(lines)

    for finding in report["findings"]:
        sev = finding["severity"].upper()
        lines.append(f"- **{sev} {finding['type']}**: {finding['message']}")
        if "file" in finding:
            lines.append(f"  - file: `{finding['file']}`")
        if "newestInput" in finding:
            lines.append(f"  - newest input: `{finding['newestInput']}`")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drawio-file", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--script-dir", type=Path, default=SCRIPT_DIR)
    parser.add_argument("--design-brief", type=Path)
    parser.add_argument("--layout-plan", type=Path)
    parser.add_argument("--report", action="append", type=Path, default=[], help="report files that must be newer than review JSON/Markdown")
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--md-out", type=Path)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    evidence_dir = args.evidence_dir
    script_dir = args.script_dir
    svgs = collect_files(evidence_dir / "svgs", "*.svg")
    pngs = collect_files(evidence_dir / "pngs", "*.png")
    contact_sheet = evidence_dir / "contact-sheet.png"
    squint_sheet = evidence_dir / "squint-sheet.png"

    findings: list[dict[str, Any]] = []
    if contact_sheet.exists():
        review_file(
            contact_sheet,
            [*pngs, script_dir / "make_png_contact_sheet.py"],
            findings,
            "contact-sheet.png",
        )
    if squint_sheet.exists():
        review_file(
            squint_sheet,
            [*pngs, script_dir / "make_squint_sheet.py"],
            findings,
            "squint-sheet.png",
        )
    review_file(
        evidence_dir / "geometry-review.json",
        [args.drawio_file, script_dir / "review_drawio_geometry.py"],
        findings,
        "geometry-review.json",
    )
    review_file(
        evidence_dir / "svg-review.json",
        [script_dir / "review_svg_render.py", *svgs],
        findings,
        "svg-review.json",
    )
    review_file(
        evidence_dir / "aesthetic-review.json",
        [args.drawio_file, script_dir / "review_visual_aesthetics.py", *pngs],
        findings,
        "aesthetic-review.json",
    )

    if args.design_brief:
        review_file(
            evidence_dir / "design-brief-review.json",
            [args.design_brief, script_dir / "validate_design_brief.py"],
            findings,
            "design-brief-review.json",
        )
    if args.layout_plan:
        review_file(
            evidence_dir / "layout-review.json",
            [args.layout_plan, script_dir / "validate_layout_plan.py"],
            findings,
            "layout-review.json",
        )

    review_outputs = [
        item
        for item in evidence_dir.glob("*-review.*")
        if item.suffix in {".json", ".md"}
        and item.name
        not in {
            "post-report-freshness-review.json",
            "post-report-freshness-review.md",
        }
    ]
    newest_review_time, newest_review = latest(review_outputs)
    for report_path in args.report:
        if not report_path.exists():
            findings.append(issue("missing_report", "critical", "report file is missing", file=str(report_path)))
        elif newest_review and mtime(report_path) < newest_review_time:
            findings.append(
                issue(
                    "stale_report",
                    "critical",
                    "report is older than review evidence; regenerate the report and PDF after gates pass",
                    file=str(report_path),
                    newestInput=str(newest_review),
                    evidenceMtime=mtime(report_path),
                    newestInputMtime=newest_review_time,
                )
            )

    report = {
        "critical_count": sum(1 for item in findings if item["severity"] == "critical"),
        "warning_count": sum(1 for item in findings if item["severity"] == "warn"),
        "findings": findings,
    }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown(report), encoding="utf-8")

    if report["critical_count"] and not args.warn_only:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

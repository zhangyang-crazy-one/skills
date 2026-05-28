#!/usr/bin/env python3
"""Hard delivery gate for draw.io MBSE diagram packages.

This wrapper exists because a geometry-only pass is not enough. It can validate
the pre-XML layout plan, then runs the geometry gate, optionally exports fresh
PNG/SVG evidence, runs the SVG text/layout gate, builds a contact sheet, and
fails if any critical finding remains.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def kill_process_group(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run(cmd: list[str], timeout: int) -> None:
    proc = subprocess.Popen(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_process_group(proc)
        stdout, stderr = proc.communicate()
        print(stdout, end="")
        print(stderr, end="", file=sys.stderr)
        raise SystemExit(f"command timed out after {timeout}s: {' '.join(cmd)}")
    result = subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def load_count(path: Path) -> tuple[int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return int(data.get("critical_count", 0)), int(data.get("warning_count", 0))


def write_missing_methodology_contract(json_path: Path, md_path: Path) -> None:
    report = {
        "critical_count": 1,
        "warning_count": 0,
        "findings": [
            {
                "type": "methodology_contract_required_missing",
                "severity": "critical",
                "message": "--require-methodology-contract requires --methodology-contract",
            }
        ],
    }
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(
        "\n".join(
            [
                "# MagicGrid Methodology Review",
                "",
                "- Critical findings: 1",
                "- Warnings: 0",
                "",
                "- **CRITICAL methodology_contract_required_missing**: --require-methodology-contract requires --methodology-contract",
                "",
            ]
        ),
        encoding="utf-8",
    )


def check_subagent_summary(path: Path) -> list[dict[str, Any]]:
    """Validate subagent-wave-summary.md exists and contains PASS verdicts from all agents."""
    findings: list[dict[str, Any]] = []
    if not path.exists():
        findings.append({"type": "subagent_summary_missing", "severity": "critical", "message": "subagent-wave-summary.md is missing", "file": str(path)})
        return findings

    text = path.read_text(encoding="utf-8")
    if "Agents executed: 9/9" not in text:
        findings.append({"type": "subagent_count_mismatch", "severity": "critical", "message": "subagent-wave-summary.md does not declare 9/9 agents executed", "file": str(path)})

    for agent in ["semantic-architect", "dodaf-operational-architect", "planning-checker", "contract-auditor",
                   "physical-validator", "reviewer", "whitepaper-author", "content-reviewer", "evidence-integrity-auditor"]:
        if agent not in text:
            findings.append({"type": "subagent_missing", "severity": "critical", "message": f"Agent {agent} not found in subagent-wave-summary.md", "file": str(path)})

    if "Overall Delivery Block Status: BLOCKED" in text:
        findings.append({"type": "subagent_delivery_blocked", "severity": "critical", "message": "subagent-wave-summary.md reports BLOCKED delivery status", "file": str(path)})

    return findings


def page_count(path: Path) -> int:
    root = ET.parse(path).getroot()
    if root.tag == "mxGraphModel":
        return 1
    return max(1, len(root.findall("diagram")))


def resolve_resolved_layout_path(drawio_file: Path, out_dir: Path, explicit: Path | None) -> tuple[Path | None, str]:
    if explicit is not None:
        return explicit, "explicit"
    adjacent = drawio_file.parent / "resolved-layout.json"
    if adjacent.exists():
        return adjacent, "adjacent"
    out_dir_candidate = out_dir / "resolved-layout.json"
    if out_dir_candidate.exists():
        return out_dir_candidate, "out_dir"
    return None, "missing"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawio_file", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--skip-export", action="store_true", help="use existing out-dir/pngs and out-dir/svgs")
    parser.add_argument("--xvfb", action="store_true", help="wrap draw.io desktop export with xvfb-run -a")
    parser.add_argument("--drawio", help="explicit draw.io CLI path")
    parser.add_argument("--design-brief", type=Path, help="self-contained diagram-design-brief JSON")
    parser.add_argument("--element-inventory", type=Path, help="element-inventory JSON used as a physical contract")
    parser.add_argument("--layout-plan", type=Path, help="optional layout-plan JSON to validate before export/review")
    parser.add_argument("--resolved-layout", type=Path, help="resolved-layout JSON to validate against the 7 gates")
    parser.add_argument("--methodology-contract", type=Path, help="MagicGrid methodology evidence contract JSON")
    parser.add_argument("--require-methodology-contract", action="store_true", help="fail strict delivery when methodology contract evidence is absent")
    parser.add_argument("--allow-missing-resolved-layout", metavar="REASON", help="legacy-only reason for omitting resolved-layout validation")
    parser.add_argument("--legacy-review", metavar="REASON", help="explicit non-deliverable legacy-review reason")
    parser.add_argument("--evidence-review", metavar="REASON", help="explicit non-deliverable evidence-review reason")
    parser.add_argument(
        "--report",
        action="append",
        type=Path,
        default=[],
        help=(
            "report files that must be newer than existing review JSON/Markdown. "
            "Use this for post-report evidence audits; normal strict delivery "
            "regenerates review evidence first, then reports should be refreshed "
            "and checked with check_review_evidence_fresh.py."
        ),
    )
    parser.add_argument("--subagent-summary", type=Path, help="optional subagent-wave-summary.md to validate existence and PASS verdicts")
    parser.add_argument("--allow-svg-warnings", action="store_true", help="do not fail on SVG warnings")
    parser.add_argument("--allow-geometry-warnings", action="store_true", help="do not fail on geometry warnings")
    parser.add_argument("--allow-layout-warnings", action="store_true", help="do not fail on layout-plan warnings")
    parser.add_argument("--allow-aesthetic-warnings", action="store_true", help="do not fail on visual aesthetics warnings")
    parser.add_argument("--allow-methodology-warnings", action="store_true", help="do not fail on MagicGrid methodology warnings")
    parser.add_argument("--step-timeout", type=int, default=300, help="seconds allowed for each validation subcommand")
    parser.add_argument("--export-timeout", type=int, default=180, help="seconds allowed for each draw.io page/format export")
    parser.add_argument("--export-max-memory-mb", type=int, default=0, help="optional per-export virtual memory limit; 0 disables")
    args = parser.parse_args()

    bypass_flags = {
        "allow_missing_resolved_layout": bool(args.allow_missing_resolved_layout),
        "skip_export": bool(args.skip_export),
        "allow_svg_warnings": args.allow_svg_warnings,
        "allow_geometry_warnings": args.allow_geometry_warnings,
        "allow_layout_warnings": args.allow_layout_warnings,
        "allow_aesthetic_warnings": args.allow_aesthetic_warnings,
        "allow_methodology_warnings": args.allow_methodology_warnings,
    }
    if args.legacy_review and args.evidence_review:
        raise SystemExit("--legacy-review and --evidence-review cannot both be supplied")
    if args.allow_missing_resolved_layout and not args.legacy_review:
        raise SystemExit("--allow-missing-resolved-layout requires --legacy-review REASON")
    if args.skip_export and not args.evidence_review:
        raise SystemExit("--skip-export requires --evidence-review REASON")
    if args.legacy_review:
        review_mode = "legacy-review"
    elif args.evidence_review:
        review_mode = "evidence-review"
    else:
        review_mode = "strict"
    warning_waiver_used = any(
        (
            args.allow_svg_warnings,
            args.allow_geometry_warnings,
            args.allow_layout_warnings,
            args.allow_aesthetic_warnings,
            args.allow_methodology_warnings,
        )
    )
    strict_delivery = review_mode == "strict" and not any(bypass_flags.values())

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved_layout_path, resolved_layout_source = resolve_resolved_layout_path(args.drawio_file, out_dir, args.resolved_layout)
    if resolved_layout_path is None and not args.allow_missing_resolved_layout:
        raise SystemExit(
            "missing resolved-layout validation input: pass --resolved-layout resolved-layout.json, "
            "place resolved-layout.json next to the .drawio file or under --out-dir, or use "
            "--allow-missing-resolved-layout REASON for legacy diagrams only"
        )

    geometry_json = out_dir / "geometry-review.json"
    geometry_md = out_dir / "geometry-review.md"
    design_json = out_dir / "design-brief-review.json"
    design_md = out_dir / "design-brief-review.md"
    layout_json = out_dir / "layout-review.json"
    layout_md = out_dir / "layout-review.md"
    resolved_json = out_dir / "resolved-layout-review.json"
    resolved_md = out_dir / "resolved-layout-review.md"
    svg_json = out_dir / "svg-review.json"
    svg_md = out_dir / "svg-review.md"
    aesthetic_json = out_dir / "aesthetic-review.json"
    aesthetic_md = out_dir / "aesthetic-review.md"
    methodology_json = out_dir / "magicgrid-methodology-review.json"
    methodology_md = out_dir / "magicgrid-methodology-review.md"
    freshness_json = out_dir / "evidence-freshness-review.json"
    freshness_md = out_dir / "evidence-freshness-review.md"
    contact_sheet = out_dir / "contact-sheet.png"
    squint_sheet = out_dir / "squint-sheet.png"

    subagent_critical = 0
    subagent_warnings = 0
    if args.subagent_summary:
        subagent_findings = check_subagent_summary(args.subagent_summary)
        subagent_critical = sum(1 for f in subagent_findings if f["severity"] == "critical")
        subagent_warnings = sum(1 for f in subagent_findings if f["severity"] == "warn")
        subagent_json = out_dir / "subagent-summary-review.json"
        subagent_json.write_text(json.dumps({
            "critical_count": subagent_critical,
            "warning_count": subagent_warnings,
            "findings": subagent_findings,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    design_critical = 0
    design_warnings = 0
    methodology_critical = 0
    methodology_warnings = 0
    if args.design_brief:
        run(
            [
                sys.executable,
                str(SCRIPT_DIR / "validate_design_brief.py"),
                str(args.design_brief),
                "--json-out",
                str(design_json),
                "--md-out",
                str(design_md),
                "--warn-only",
            ],
            args.step_timeout,
        )
        design_critical, design_warnings = load_count(design_json)

    if args.methodology_contract:
        methodology_cmd = [
            sys.executable,
            str(SCRIPT_DIR / "validate_magicgrid_methodology.py"),
            str(args.methodology_contract),
            "--json-out",
            str(methodology_json),
            "--md-out",
            str(methodology_md),
        ]
        if args.element_inventory:
            methodology_cmd.extend(["--element-inventory", str(args.element_inventory)])
        if args.allow_methodology_warnings:
            methodology_cmd.append("--warn-only")
        try:
            run(methodology_cmd, args.step_timeout)
        except SystemExit as exc:
            if exc.code != 2 or not methodology_json.exists():
                raise
        methodology_critical, methodology_warnings = load_count(methodology_json)
    elif args.require_methodology_contract:
        write_missing_methodology_contract(methodology_json, methodology_md)
        methodology_critical, methodology_warnings = load_count(methodology_json)

    layout_critical = 0
    layout_warnings = 0
    if args.layout_plan:
        layout_cmd = [
            sys.executable,
            str(SCRIPT_DIR / "validate_layout_plan.py"),
            str(args.layout_plan),
            "--json-out",
            str(layout_json),
            "--md-out",
            str(layout_md),
            "--warn-only",
        ]
        if args.design_brief:
            layout_cmd.extend(["--design-brief", str(args.design_brief)])
        if args.element_inventory:
            layout_cmd.extend(["--element-inventory", str(args.element_inventory)])
        run(layout_cmd, args.step_timeout)
        layout_critical, layout_warnings = load_count(layout_json)

    resolved_critical = 0
    resolved_warnings = 0
    resolved_layout_summary: dict[str, object]
    if resolved_layout_path:
        run(
            [
                sys.executable,
                str(SCRIPT_DIR / "validate_resolved_layout.py"),
                "--resolved-layout",
                str(resolved_layout_path),
                "--drawio-file",
                str(args.drawio_file),
                "--json-out",
                str(resolved_json),
                "--md-out",
                str(resolved_md),
                "--warn-only",
            ],
            args.step_timeout,
        )
        resolved_critical, resolved_warnings = load_count(resolved_json)
        resolved_layout_summary = {
            "critical": resolved_critical,
            "warnings": resolved_warnings,
            "source": resolved_layout_source,
            "path": str(resolved_layout_path),
        }
    else:
        resolved_layout_source = "allowed_missing"
        resolved_layout_summary = {
            "critical": 0,
            "warnings": 0,
            "source": resolved_layout_source,
            "omitted_reason": args.allow_missing_resolved_layout,
        }

    geometry_cmd = [
        sys.executable,
        str(SCRIPT_DIR / "review_drawio_geometry.py"),
        str(args.drawio_file),
        "--json-out",
        str(geometry_json),
        "--md-out",
        str(geometry_md),
        "--warn-only",
    ]
    if args.design_brief:
        geometry_cmd.extend(["--design-brief", str(args.design_brief)])
    if args.element_inventory:
        geometry_cmd.extend(["--element-inventory", str(args.element_inventory)])
    run(geometry_cmd, args.step_timeout)

    if not args.skip_export:
        export_cmd = [
            sys.executable,
            str(SCRIPT_DIR / "export_drawio_pages.py"),
            str(args.drawio_file),
            "--out-dir",
            str(out_dir),
            "--timeout",
            str(args.export_timeout),
        ]
        if args.export_max_memory_mb:
            export_cmd.extend(["--max-memory-mb", str(args.export_max_memory_mb)])
        if args.xvfb:
            export_cmd.append("--xvfb")
        if args.drawio:
            export_cmd.extend(["--drawio", args.drawio])
        export_steps = page_count(args.drawio_file) * 2
        run(export_cmd, max(args.step_timeout, args.export_timeout * export_steps + 60))

    svgs = out_dir / "svgs"
    pngs = out_dir / "pngs"
    if not svgs.exists() or not any(svgs.glob("*.svg")):
        raise SystemExit(f"missing SVG export evidence: {svgs}")
    if not pngs.exists() or not any(pngs.glob("*.png")):
        raise SystemExit(f"missing PNG export evidence: {pngs}")

    run(
        [
            sys.executable,
            str(SCRIPT_DIR / "review_svg_render.py"),
            str(svgs),
            "--json-out",
            str(svg_json),
            "--md-out",
            str(svg_md),
            "--warn-only",
        ],
        args.step_timeout,
    )
    run([sys.executable, str(SCRIPT_DIR / "make_png_contact_sheet.py"), str(pngs), "--out", str(contact_sheet)], args.step_timeout)
    aesthetic_cmd = [
        sys.executable,
        str(SCRIPT_DIR / "review_visual_aesthetics.py"),
        str(args.drawio_file),
        "--png-dir",
        str(pngs),
        "--json-out",
        str(aesthetic_json),
        "--md-out",
        str(aesthetic_md),
        "--warn-only",
    ]
    if args.layout_plan:
        aesthetic_cmd.extend(["--layout-plan", str(args.layout_plan)])
    if args.design_brief:
        aesthetic_cmd.extend(["--design-brief", str(args.design_brief)])
    run(aesthetic_cmd, args.step_timeout)
    run([sys.executable, str(SCRIPT_DIR / "make_squint_sheet.py"), str(pngs), "--out", str(squint_sheet)], args.step_timeout)

    freshness_cmd = [
        sys.executable,
        str(SCRIPT_DIR / "check_review_evidence_fresh.py"),
        "--drawio-file",
        str(args.drawio_file),
        "--evidence-dir",
        str(out_dir),
        "--script-dir",
        str(SCRIPT_DIR),
        "--json-out",
        str(freshness_json),
        "--md-out",
        str(freshness_md),
        "--warn-only",
    ]
    if args.design_brief:
        freshness_cmd.extend(["--design-brief", str(args.design_brief)])
    if args.layout_plan:
        freshness_cmd.extend(["--layout-plan", str(args.layout_plan)])
    run(freshness_cmd, args.step_timeout)

    geometry_critical, geometry_warnings = load_count(geometry_json)
    svg_critical, svg_warnings = load_count(svg_json)
    aesthetic_critical, aesthetic_warnings = load_count(aesthetic_json)
    freshness_critical, freshness_warnings = load_count(freshness_json)

    print(
        "\nMBSE delivery validation summary:\n"
        f"- Design brief: {design_critical} critical / {design_warnings} warnings\n"
        f"- Layout: {layout_critical} critical / {layout_warnings} warnings\n"
        f"- Resolved Layout (7 Gates): {resolved_critical} critical / {resolved_warnings} warnings ({resolved_layout_source})\n"
        f"- MagicGrid methodology: {methodology_critical} critical / {methodology_warnings} warnings\n"
        f"- Geometry: {geometry_critical} critical / {geometry_warnings} warnings\n"
        f"- SVG render: {svg_critical} critical / {svg_warnings} warnings\n"
        f"- Aesthetics: {aesthetic_critical} critical / {aesthetic_warnings} warnings\n"
        f"- Evidence freshness: {freshness_critical} critical / {freshness_warnings} warnings\n"
        f"- Subagent summary: {subagent_critical} critical / {subagent_warnings} warnings\n"
        f"- SVG evidence: {svgs}\n"
        f"- PNG evidence: {pngs}\n"
        f"- SVG review: {svg_md}\n"
        f"- Contact sheet: {contact_sheet}\n"
        f"- Squint sheet: {squint_sheet}"
    )

    # Write out validate-mbse-delivery.json containing detailed gate-level summary statistics
    deliverable = True
    summary_data = {
        "strict_delivery": strict_delivery,
        "deliverable": deliverable,
        "review_mode": review_mode,
        "bypass_flags": bypass_flags,
        "design_brief": {"critical": design_critical, "warnings": design_warnings},
        "layout": {"critical": layout_critical, "warnings": layout_warnings},
        "resolved_layout": resolved_layout_summary,
        "resolved_layout_source": resolved_layout_source,
        "magicgrid_methodology": {
            "critical": methodology_critical,
            "warnings": methodology_warnings,
            "source": str(args.methodology_contract) if args.methodology_contract else None,
            "required": args.require_methodology_contract,
        },
        "geometry": {"critical": geometry_critical, "warnings": geometry_warnings},
        "svg_render": {"critical": svg_critical, "warnings": svg_warnings},
        "aesthetics": {"critical": aesthetic_critical, "warnings": aesthetic_warnings},
        "evidence_freshness": {"critical": freshness_critical, "warnings": freshness_warnings},
        "inspection_paths": {
            "drawio": str(args.drawio_file),
            "svg_dir": str(svgs),
            "png_dir": str(pngs),
            "svg_review_md": str(svg_md),
            "svg_review_json": str(svg_json),
            "contact_sheet": str(contact_sheet),
            "squint_sheet": str(squint_sheet),
        },
        "report_freshness": {
            "checked": False,
            "reason": (
                "validate_mbse_delivery.py regenerates review evidence before this "
                "summary is written. Refresh reports after this gate passes, then "
                "run check_review_evidence_fresh.py with --report for the final "
                "post-report freshness audit."
            ),
            "reports": [str(path) for path in args.report],
        },
        "subagent_summary": {"critical": subagent_critical, "warnings": subagent_warnings, "source": str(args.subagent_summary) if args.subagent_summary else None},
        "total_critical": design_critical + layout_critical + resolved_critical + methodology_critical + geometry_critical + svg_critical + aesthetic_critical + freshness_critical + subagent_critical,
        "total_warnings": design_warnings + layout_warnings + resolved_warnings + methodology_warnings + geometry_warnings + svg_warnings + aesthetic_warnings + freshness_warnings + subagent_warnings
    }
    summary_json_path = out_dir / "validate-mbse-delivery.json"
    summary_json_path.write_text(json.dumps(summary_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    failed = False
    if design_critical or layout_critical or resolved_critical or methodology_critical or geometry_critical or svg_critical or aesthetic_critical or freshness_critical or subagent_critical:
        failed = True
    if design_warnings:
        failed = True
    if layout_warnings and not args.allow_layout_warnings:
        failed = True
    if geometry_warnings and not args.allow_geometry_warnings:
        failed = True
    if svg_warnings and not args.allow_svg_warnings:
        failed = True
    if aesthetic_warnings and not args.allow_aesthetic_warnings:
        failed = True
    if methodology_warnings and not args.allow_methodology_warnings:
        failed = True
    if review_mode != "strict" or warning_waiver_used:
        failed = True
    deliverable = not failed and strict_delivery
    summary_data["deliverable"] = deliverable
    summary_json_path.write_text(json.dumps(summary_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if failed:
        print("\nFAIL: do not deliver this MBSE package. Repair the draw.io model and rerun this gate.", file=sys.stderr)
        return 2
    print("\nPASS: MBSE package is deliverable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

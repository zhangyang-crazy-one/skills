#!/usr/bin/env python3
"""Export a Markdown MBSE report to a formal PDF via headless Chrome.

Produces an A4 PDF with:
- Auto-generated formal cover page
- Inline Table of Contents from heading structure
- Responsive table layout with header row repeat
- Image embedding with auto-sizing
- Page-break control: headings never orphaned, figures kept intact
- CJK typography tuned for readability

Dependencies: Python 3.10+, headless Chrome/Chromium (google-chrome / chromium).
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote
from datetime import datetime


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def file_uri(path: Path) -> str:
    return path.resolve().as_uri()


def resolve_link(target: str, base_dir: Path) -> str:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
        return target
    if target.startswith("#"):
        return target
    path_part, hash_part = (target.split("#", 1) + [""])[:2] if "#" in target else (target, "")
    path = Path(path_part)
    if not path.is_absolute():
        path = base_dir / path
    uri = file_uri(path)
    if hash_part:
        uri += "#" + quote(hash_part)
    return uri


def inline_md(text: str, base_dir: Path) -> str:
    text = html.escape(text, quote=True)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{html.escape(resolve_link(m.group(2), base_dir), quote=True)}">{m.group(1)}</a>',
        text,
    )
    return text


def image_md(line: str, base_dir: Path) -> str | None:
    match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip())
    if not match:
        return None
    alt, target = match.groups()
    src = resolve_link(target, base_dir)
    return (
        f'<figure><img src="{html.escape(src, quote=True)}" '
        f'alt="{html.escape(alt, quote=True)}">'
        f'<figcaption>{html.escape(alt)}</figcaption></figure>'
    )


def parse_table(lines: list[str], start: int, base_dir: Path) -> tuple[str | None, int]:
    if start + 1 >= len(lines):
        return None, start
    header = lines[start].strip()
    sep = lines[start + 1].strip()
    if not (header.startswith("|") and header.endswith("|") and re.match(r"^\|[\s:|-]+\|$", sep)):
        return None, start
    rows: list[list[str]] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        rows.append(cells)
        i += 1
    heads = rows[0]
    body = rows[2:]
    out = ["<div class='table-wrap'><table><thead><tr>"]
    out.extend(f"<th>{inline_md(cell, base_dir)}</th>" for cell in heads)
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>")
        out.extend(f"<td>{inline_md(cell, base_dir)}</td>" for cell in row)
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out), i


# ---------------------------------------------------------------------------
# heading → TOC
# ---------------------------------------------------------------------------

def extract_toc(md_text: str) -> list[tuple[int, str, str]]:
    """Return [(level, slug, label), ...] for every heading in the doc."""
    entries: list[tuple[int, str, str]] = []
    for m in re.finditer(r"^(#{1,6})\s+(.+)$", md_text, re.MULTILINE):
        level = len(m.group(1))
        label = m.group(2).strip()
        slug = re.sub(r"[^a-z0-9一-鿿]+", "-", label.strip().lower()).strip("-")
        entries.append((level, slug, label))
    return entries


def render_toc(entries: list[tuple[int, str, str]]) -> str:
    if not entries:
        return ""
    lines = ['<nav class="toc"><h2>目录</h2><ol class="toc-list">']
    stack: list[int] = []
    for level, slug, label in entries:
        # pop until current level fits
        while stack and stack[-1] >= level:
            lines.append("</ol></li>")
            stack.pop()
        indent = "  " * (level - 1)
        lines.append(f'{indent}<li><a href="#{slug}">{html.escape(label)}</a>')
        if level < 4:  # nest only for h1-h3
            lines.append(f'{indent}<ol class="toc-sublist">')
            stack.append(level)
        else:
            lines.append("</li>")
    while stack:
        lines.append("</ol></li>")
        stack.pop()
    lines.append("</ol></nav>")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Markdown → HTML
# ---------------------------------------------------------------------------

def markdown_to_html(md: str, base_dir: Path, title: str) -> str:
    lines = md.splitlines()
    body: list[str] = []
    para: list[str] = []
    in_code = False
    code_lines: list[str] = []
    first_h1 = True

    def flush_para() -> None:
        if para:
            body.append(f"<p>{inline_md(' '.join(para), base_dir)}</p>")
            para.clear()

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                body.append(
                    "<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>"
                )
                code_lines.clear()
                in_code = False
            else:
                flush_para()
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(raw)
            i += 1
            continue
        if not line.strip():
            flush_para()
            i += 1
            continue
        table_html, next_i = parse_table(lines, i, base_dir)
        if table_html:
            flush_para()
            body.append(table_html)
            i = next_i
            continue
        img = image_md(line, base_dir)
        if img:
            flush_para()
            body.append(img)
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            flush_para()
            level = len(heading.group(1))
            label = heading.group(2).strip()
            slug = re.sub(r"[^a-z0-9一-鿿]+", "-", label.strip().lower()).strip("-")
            if level == 1 and first_h1:
                # first h1 = doc title on cover; skip in body
                first_h1 = False
                i += 1
                continue
            body.append(f'<h{level} id="{slug}">{inline_md(label, base_dir)}</h{level}>')
            i += 1
            continue
        bullet = re.match(r"^[-*]\s+(.*)$", line)
        if bullet:
            flush_para()
            items = []
            while i < len(lines):
                m = re.match(r"^[-*]\s+(.*)$", lines[i].rstrip())
                if not m:
                    break
                items.append(f"<li>{inline_md(m.group(1), base_dir)}</li>")
                i += 1
            body.append("<ul>" + "\n".join(items) + "</ul>")
            continue
        para.append(line.strip())
        i += 1
    flush_para()

    return "".join(body)


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

def _css() -> str:
    return """
/* ---- page ---- */
@page {
  size: A4;
  margin: 20mm 18mm 22mm 18mm;
  @bottom-center {
    content: counter(page);
    font-family: "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", sans-serif;
    font-size: 9px;
    color: #94A3B8;
  }
}
@page :first {
  margin-top: 22mm;
  @bottom-center { content: none; }
}
@media print {
  html { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
}

/* ---- base ---- */
body {
  font-family: "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", sans-serif;
  color: #1E293B;
  line-height: 1.65;
  font-size: 11px;
  max-width: 100%;
}

/* ---- headings ---- */
h1, h2, h3, h4 { color: #0F172A; break-after: avoid; }
h1 {
  font-size: 22px;
  border-bottom: 2.5px solid #3B82F6;
  padding-bottom: 6px;
  margin-top: 28px;
  margin-bottom: 12px;
}
h2 { font-size: 17px; margin-top: 24px; margin-bottom: 8px; }
h3 { font-size: 13.5px; margin-top: 18px; margin-bottom: 6px; }
h4 { font-size: 12px; margin-top: 14px; margin-bottom: 4px; }

/* ---- paragraph / list ---- */
p { margin: 0 0 8px; orphans: 2; widows: 2; }
ul, ol { margin: 4px 0 10px; padding-left: 20px; }
li { margin-bottom: 2px; }

/* ---- table ---- */
.table-wrap { break-inside: avoid; page-break-inside: avoid; margin: 10px 0 14px; }
table { border-collapse: collapse; width: 100%; font-size: 10px; }
th, td { border: 1px solid #CBD5E1; padding: 5px 8px; vertical-align: top; }
th { background: #EFF6FF; color: #1E40AF; font-weight: 600; text-align: left; }
tr:nth-child(even) td { background: #F8FAFC; }

/* ---- code ---- */
code { background: #F1F5F9; padding: 1px 4px; border-radius: 3px; font-size: 10px; }
pre { background: #F1F5F9; padding: 10px 12px; overflow-wrap: anywhere; white-space: pre-wrap;
      break-inside: avoid; page-break-inside: avoid; font-size: 10px; margin: 8px 0 12px; }

/* ---- figure ---- */
figure { margin: 12px 0 18px; break-inside: avoid; page-break-inside: avoid; }
figcaption { color: #64748B; font-size: 9px; text-align: center; margin-top: 5px; }
img { display: block; max-width: 100%; max-height: 220mm; margin: 0 auto; object-fit: contain; }

/* ---- links ---- */
a { color: #2563EB; text-decoration: none; }

/* ---- TOC ---- */
nav.toc { break-after: page; page-break-after: always; margin-bottom: 20px; }
nav.toc h2 { border-bottom: 2px solid #CBD5E1; padding-bottom: 4px; }
nav.toc ol { list-style: none; padding-left: 0; }
nav.toc li { margin: 2px 0; }
nav.toc > ol.toc-list > li { font-weight: 600; margin-top: 6px; }
nav.toc a { color: #1E293B; }
nav.toc ol.toc-sublist { padding-left: 18px; }
nav.toc ol.toc-sublist li { font-weight: 400; font-size: 10.5px; }

/* ---- hr ---- */
hr { border: none; border-top: 1px solid #E2E8F0; margin: 16px 0; }
"""


# ---------------------------------------------------------------------------
# Chrome
# ---------------------------------------------------------------------------

def find_chrome() -> str | None:
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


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


# ---------------------------------------------------------------------------
# main export entry point
# ---------------------------------------------------------------------------

def export_pdf(
    markdown_path: Path,
    output_path: Path,
    *,
    keep_html: bool = False,
    title: str | None = None,
    timeout: int = 180,
) -> Path:
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError(
            "No Chrome/Chromium executable found. Install google-chrome or chromium to export PDF."
        )
    markdown_path = markdown_path.resolve()
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    md = markdown_path.read_text(encoding="utf-8")
    doc_title = title or markdown_path.stem
    toc_entries = extract_toc(md)
    toc_html = render_toc(toc_entries)
    body_html = markdown_to_html(md, markdown_path.parent, doc_title)

    # extract first h1 for cover
    first_h1 = ""
    m = re.search(r"^#\s+(.+)$", md, re.MULTILINE)
    if m:
        first_h1 = m.group(1).strip()

    html_full = _wrap_full_html(doc_title, first_h1, toc_html, body_html)

    if keep_html:
        html_path = output_path.with_suffix(".html")
    else:
        fd, temp_name = tempfile.mkstemp(suffix=".html")
        os.close(fd)
        html_path = Path(temp_name)
    try:
        with tempfile.TemporaryDirectory(prefix="drawio-mbse-pdf-chrome-") as user_data_dir:
            html_path.write_text(html_full, encoding="utf-8")
            cmd = [
                chrome,
                "--headless",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--allow-file-access-from-files",
                f"--user-data-dir={user_data_dir}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={output_path}",
                file_uri(html_path),
            ]
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired as exc:
                kill_process_group(proc)
                stdout, stderr = proc.communicate()
                raise RuntimeError(
                    f"Chrome PDF export timed out after {timeout}s\nstdout:\n{stdout}\nstderr:\n{stderr}"
                ) from exc
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Chrome PDF export failed with exit code {proc.returncode}\nstdout:\n{stdout}\nstderr:\n{stderr}"
                )
    finally:
        if not keep_html:
            try:
                html_path.unlink()
            except FileNotFoundError:
                pass

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(f"PDF export failed or produced an empty file: {output_path}")
    return output_path


def _wrap_full_html(
    title: str, first_h1: str, toc_html: str, body_html: str
) -> str:
    now = datetime.now().strftime("%Y-%m-%d")
    cover = (
        '<section class="cover">'
        f'<h1 class="cover-title">{html.escape(first_h1 or title)}</h1>'
        '<p class="cover-subtitle">MBSE / DoDAF-UAF 架构白皮书</p>'
        '<div class="cover-meta">'
        '<div><span class="meta-label">文档版本</span><span>概念设计与架构分析版</span></div>'
        f'<div><span class="meta-label">发布日期</span><span>{now}</span></div>'
        '<div><span class="meta-label">适用范围</span><span>体系架构建模、方案分析与工程评审</span></div>'
        '</div>'
        '<p class="cover-note">教学抽象模型 / 不含可操作性能参数、制造参数或部署指令</p>'
        '</section>'
    )
    return (
        "<!doctype html><html><head>"
        f"<meta charset='utf-8'><title>{html.escape(title)}</title>"
        f"<style>{_css()}{_cover_css()}</style>"
        "</head><body>"
        f"{cover}"
        f"{toc_html}"
        f"{body_html}"
        "</body></html>"
    )


def _cover_css() -> str:
    return """
.cover {
  display: flex; flex-direction: column; justify-content: center;
  min-height: 90vh; text-align: left; break-after: page; page-break-after: always;
  padding: 8mm 12mm;
  border-top: 2px solid #111827;
  border-bottom: 1px solid #6B7280;
}
.cover-title {
  font-size: 30px; line-height: 1.35; font-weight: 700; color: #111827;
  border: none; margin: 0 0 14px; padding: 0; max-width: 86%;
}
.cover-subtitle {
  font-size: 15px; color: #374151; margin: 0 0 34mm;
  letter-spacing: 0;
}
.cover-meta {
  display: grid; grid-template-columns: 34mm 1fr; row-gap: 7mm; column-gap: 12mm;
  font-size: 11px; color: #111827; max-width: 150mm; margin-bottom: 28mm;
}
.cover-meta div { display: contents; }
.cover-meta span { white-space: normal; }
.meta-label { color: #6B7280; font-weight: 600; }
.cover-note {
  font-size: 10.5px; color: #4B5563; margin: auto 0 0;
  border-top: 1px solid #D1D5DB; padding-top: 6mm;
}
"""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export a Markdown MBSE report to a polished A4 PDF"
    )
    parser.add_argument("report", type=Path, help="Markdown report path")
    parser.add_argument(
        "-o", "--output", type=Path, help="Output PDF path. Defaults to report.with_suffix('.pdf')"
    )
    parser.add_argument("--title", type=str, help="Document title (defaults to report stem)")
    parser.add_argument("--keep-html", action="store_true", help="Keep the intermediate HTML")
    parser.add_argument("--timeout", type=int, default=180, help="seconds allowed for Chrome PDF export")
    args = parser.parse_args(argv)
    output = args.output or args.report.with_suffix(".pdf")
    try:
        pdf = export_pdf(args.report, output, keep_html=args.keep_html, title=args.title, timeout=args.timeout)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(str(pdf))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

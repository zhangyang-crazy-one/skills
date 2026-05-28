#!/usr/bin/env python3
"""Export draw.io pages to PNG and SVG through the desktop CLI."""

from __future__ import annotations

import argparse
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def find_drawio(explicit: str | None) -> str:
    candidates = [
        explicit,
        shutil.which("drawio"),
        shutil.which("draw.io"),
        str(Path.home() / ".local" / "drawio" / "drawio"),
        "/usr/bin/drawio",
        "/usr/local/bin/drawio",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit("draw.io CLI not found. Install AppImage at ~/.local/drawio/drawio or pass --drawio.")


def page_count(path: Path) -> int:
    root = ET.parse(path).getroot()
    if root.tag == "mxGraphModel":
        return 1
    return len(root.findall("diagram"))


def command_prefix(drawio: str, use_xvfb: bool) -> list[str]:
    if use_xvfb:
        xvfb = shutil.which("xvfb-run")
        if not xvfb:
            raise SystemExit("--xvfb requested but xvfb-run was not found")
        return [xvfb, "-a", drawio]
    return [drawio]


def run_export(
    drawio: str,
    source: Path,
    out_file: Path,
    fmt: str,
    page: int,
    scale: int,
    border: int,
    xvfb: bool,
    timeout: int,
    max_memory_mb: int,
) -> None:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="drawio-mbse-export-", ignore_cleanup_errors=True) as user_data_dir:
        cmd = [
            *command_prefix(drawio, xvfb),
            "-x",
            "-f",
            fmt,
        ]
        if fmt == "png":
            cmd.extend(["--scale", str(scale)])
        if fmt == "svg":
            cmd.append("--embed-diagram")
        cmd.extend(
            [
            "-p",
            str(page),
            "--border",
            str(border),
            "-o",
            str(out_file),
            str(source),
            ]
        )
        config_dir = Path(user_data_dir) / "config"
        cache_dir = Path(user_data_dir) / "cache"
        tmp_dir = Path(user_data_dir) / "tmp"
        config_dir.mkdir()
        cache_dir.mkdir()
        tmp_dir.mkdir()
        env = {
            **os.environ,
            "ELECTRON_ENABLE_LOGGING": "0",
            "ELECTRON_DISABLE_SECURITY_WARNINGS": "1",
            "XDG_CONFIG_HOME": str(config_dir),
            "XDG_CACHE_HOME": str(cache_dir),
            "TMPDIR": str(tmp_dir),
        }
        preexec_fn = memory_limiter(max_memory_mb)
        proc = subprocess.Popen(
            cmd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
            preexec_fn=preexec_fn,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_process_group(proc)
            stdout, stderr = proc.communicate()
            raise SystemExit(
                f"draw.io export timed out after {timeout}s for page {page} {fmt}\n"
                f"command: {' '.join(cmd)}\nstdout:\n{stdout}\nstderr:\n{stderr}"
            )
        if proc.returncode != 0:
            raise SystemExit(
                f"draw.io export failed for page {page} {fmt}\n"
                f"command: {' '.join(cmd)}\nstdout:\n{stdout}\nstderr:\n{stderr}"
            )
    if not out_file.exists() or out_file.stat().st_size < 512:
        raise SystemExit(f"draw.io export produced missing or too-small file: {out_file}")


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


def memory_limiter(max_memory_mb: int):
    if max_memory_mb <= 0:
        return None
    try:
        import resource
    except ImportError:
        return None

    def limit() -> None:
        limit_bytes = max_memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))

    return limit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawio_file", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--drawio")
    parser.add_argument("--formats", nargs="+", default=["png", "svg"], choices=["png", "svg"])
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--border", type=int, default=10)
    parser.add_argument("--xvfb", action="store_true", help="wrap draw.io with xvfb-run -a for headless Linux")
    parser.add_argument("--timeout", type=int, default=180, help="seconds allowed for each page/format export")
    parser.add_argument("--max-memory-mb", type=int, default=0, help="optional per-export virtual memory limit; 0 disables")
    args = parser.parse_args()

    drawio = find_drawio(args.drawio)
    total = page_count(args.drawio_file)
    for page in range(total):
        for fmt in args.formats:
            subdir = "pngs" if fmt == "png" else "svgs"
            out_file = args.out_dir / subdir / f"page{page}.{fmt}"
            run_export(
                drawio,
                args.drawio_file,
                out_file,
                fmt,
                page,
                args.scale,
                args.border,
                args.xvfb,
                args.timeout,
                args.max_memory_mb,
            )
            print(out_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())

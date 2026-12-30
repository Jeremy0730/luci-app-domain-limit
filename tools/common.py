#!/usr/bin/env python3
"""Shared metadata and file collection for local ipk/apk packagers."""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent / "pkg-scripts"
DIST = REPO / "dist"

PACKAGES = ("domain-limit", "luci-app-domain-limit")

EXECUTABLE = {
    "etc/init.d/domain-limit",
    "etc/hotplug.d/iface/99-domain-limit",
    "usr/sbin/domain-limit",
    "usr/sbin/domain-limit-status",
}

META = {
    "domain-limit": {
        "depends": ("firewall4", "dnsmasq-full"),
        "section": "net",
        "description": "Limit per-device bandwidth for selected domains",
        "conffiles": True,
    },
    "luci-app-domain-limit": {
        "depends": ("luci-base", "domain-limit"),
        "section": "luci",
        "description": "LuCI support for per-device domain rate limit",
        "conffiles": False,
    },
}


def makefile_var(pkg: str, name: str) -> str:
    m = re.search(
        rf"^{name}:=(.*)$",
        (REPO / pkg / "Makefile").read_text(encoding="utf-8"),
        re.M,
    )
    if not m:
        raise SystemExit(f"{name} missing from {pkg}/Makefile")
    return m.group(1).strip()


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def collect_data(pkg: str):
    files = []
    if pkg == "domain-limit":
        mapping = [(REPO / "domain-limit" / "files", "")]
    else:
        root = REPO / "luci-app-domain-limit"
        mapping = [
            (root / "root", ""),
            (root / "htdocs" / "luci-static", "www/luci-static"),
        ]
    for src_root, dest_root in mapping:
        if not src_root.exists():
            continue
        for path in sorted(src_root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(src_root).as_posix()
            arc = f"{dest_root}/{rel}" if dest_root else rel
            mode = 0o755 if arc in EXECUTABLE else 0o644
            files.append((f"./{arc}", lf(path.read_bytes()), mode))
    if not files:
        raise SystemExit(f"no files collected for {pkg}")
    return files

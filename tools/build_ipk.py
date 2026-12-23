#!/usr/bin/env python3
"""Quick local build of opkg .ipk and apk-tools v3 packages without the SDK.

The packages carry no translations; release builds come from the SDK (see .github/workflows).
"""

import io
import re
import tarfile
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


def tar_gz(members):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for name, data, mode in members:
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mode = mode
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = "root"
            info.gname = "root"
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def ar_member(name: str, data: bytes) -> bytes:
    header = (
        f"{name:<16}{0:<12}{0:<6}{0:<6}{0o100644:<8o}{len(data):<10}`\n"
    ).encode("ascii")
    if len(header) != 60:
        raise SystemExit(f"bad ar header length {len(header)} for {name}")
    pad = b"\n" if len(data) % 2 else b""
    return header + data + pad


def build_ipk(pkg: str):
    meta = META[pkg]
    version = f"{makefile_var(pkg, 'PKG_VERSION')}-{makefile_var(pkg, 'PKG_RELEASE')}"
    out = DIST / f"{pkg}_{version}_all.ipk"
    scripts = SCRIPTS / pkg

    data_members = collect_data(pkg)
    installed = sum(len(data) for _, data, _ in data_members)
    control = "\n".join([
        f"Package: {pkg}",
        f"Version: {version}",
        f"Depends: {', '.join(meta['depends'])}",
        f"Section: {meta['section']}",
        "Architecture: all",
        f"Installed-Size: {(installed + 1023) // 1024}",
        "Maintainer: Jianlong Chen",
        "License: Apache-2.0",
        f"Description: {meta['description']}",
        "",
    ]).encode("ascii")
    control_members = [("./control", control, 0o644)]
    script_names = ["postinst", "prerm", "postrm"]
    if meta["conffiles"]:
        script_names.append("conffiles")
    for name in script_names:
        path = scripts / name
        if not path.exists():
            raise SystemExit(f"missing {path}")
        raw = lf(path.read_bytes())
        mode = 0o755 if name != "conffiles" else 0o644
        control_members.append((f"./{name}", raw, mode))

    debian = b"2.0\n"
    payload = b"!<arch>\n"
    payload += ar_member("debian-binary", debian)
    payload += ar_member("control.tar.gz", tar_gz(control_members))
    payload += ar_member("data.tar.gz", tar_gz(data_members))

    DIST.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload)
    print(f"wrote {out} ({len(payload)} bytes)")
    return pkg, version, data_members


def main():
    built = [build_ipk(pkg) for pkg in PACKAGES]
    from build_apk import build_all
    build_all(built)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Quick local build of opkg .ipk and apk-tools v3 packages without the SDK.

The packages carry no translations; release builds come from the SDK (see .github/workflows).
"""

import io
import tarfile

from common import DIST, META, PACKAGES, SCRIPTS, collect_data, lf, makefile_var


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

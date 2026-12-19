#!/usr/bin/env python3
"""file-only version bumper (defaults to minor bump: X.Y.Z -> X.(Y+1).0, no git mutations)."""

import argparse
import pathlib
import re
import sys
import tomllib

SEMVER_RE = re.compile(r"^([0-9]+)\.([0-9]+)\.([0-9]+)$")
CARGO_VER_RE = re.compile(r'(?m)^(\s*version\s*=\s*")([0-9]+\.[0-9]+\.[0-9]+)(")')
LOCK_NAME_RE = re.compile(r'(?m)^name\s*=\s*"([^"]+)"')
LOCK_SOURCE_RE = re.compile(r"(?m)^source\s*=")
LOCK_VER_RE = re.compile(r'(?m)^(version\s*=\s*")([0-9]+\.[0-9]+\.[0-9]+)(")')
PUBSPEC_VER_RE = re.compile(
    r"(?m)^(version:\s*)([0-9]+\.[0-9]+\.[0-9]+)(?:\+([0-9]+))?(\s*)$"
)

MAX_ANDROID_MAJOR = 20
MAX_ANDROID_MINOR = 99
MAX_ANDROID_PATCH = 99
ANDROID_MAJOR_FACTOR = 10_000
ANDROID_MINOR_FACTOR = 100
ANDROID_BUILD_STRIDE = 10_000


def parse_semver(version: str) -> tuple[int, int, int]:
    """parse X.Y.Z into an integer tuple."""
    m = SEMVER_RE.match(version)
    if not m:
        raise ValueError(f"cannot parse version {version!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def compute_next_version(current: str, level: str, explicit: str | None) -> str:
    """compute target X.Y.Z version from current version, level, or explicit."""
    if explicit:
        clean = explicit.lstrip("v")
        parse_semver(clean)
        return clean
    major, minor, patch = parse_semver(current)
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"unknown level {level!r}; expected patch, minor, or major")


def read_cargo_version(path: pathlib.Path) -> str:
    """read the first version = "X.Y.Z" entry from Cargo.toml."""
    m = CARGO_VER_RE.search(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f'no version = "X.Y.Z" found in {path}')
    return m.group(2)


def read_pubspec_version(path: pathlib.Path) -> tuple[str, int | None]:
    """read base X.Y.Z and optional +N build number from pubspec.yaml."""
    m = PUBSPEC_VER_RE.search(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"no version: X.Y.Z[+N] found in {path}")
    return m.group(2), int(m.group(3)) if m.group(3) else None


def local_cargo_package_names(root: pathlib.Path) -> set[str]:
    """collect package names from root Cargo.toml and any workspace member Cargo.toml files."""
    names: set[str] = set()
    data = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))
    pkg = data.get("package")
    if isinstance(pkg, dict) and isinstance(pkg.get("name"), str):
        names.add(pkg["name"])
    ws = data.get("workspace")
    if isinstance(ws, dict):
        for pattern in ws.get("members", []):
            for member_dir in root.glob(str(pattern)):
                member_toml = member_dir / "Cargo.toml"
                if member_toml.is_file():
                    mdata = tomllib.loads(member_toml.read_text(encoding="utf-8"))
                    mpkg = mdata.get("package")
                    if isinstance(mpkg, dict) and isinstance(mpkg.get("name"), str):
                        names.add(mpkg["name"])
    return names


def patch_cargo_lock(
    lock_path: pathlib.Path, local_names: set[str], new_ver: str
) -> None:
    """update version only in local [[package]] blocks (no source =) of Cargo.lock."""
    text = lock_path.read_text(encoding="utf-8")
    parts = re.split(r"(?m)(?=^\[\[package\]\]\s*$)", text)
    out: list[str] = []
    for block in parts:
        if block.startswith("[[package]]") and not LOCK_SOURCE_RE.search(block):
            nm = LOCK_NAME_RE.search(block)
            if nm and (not local_names or nm.group(1) in local_names):
                block = LOCK_VER_RE.sub(rf"\g<1>{new_ver}\g<3>", block, count=1)
        out.append(block)
    lock_path.write_text("".join(out), encoding="utf-8")


def update_cargo(root: pathlib.Path, new_ver: str) -> str:
    """write new_ver into Cargo.toml and patch local workspace entries in Cargo.lock."""
    path = root / "Cargo.toml"
    text = path.read_text(encoding="utf-8")
    old_ver = read_cargo_version(path)
    updated = CARGO_VER_RE.sub(rf"\g<1>{new_ver}\g<3>", text, count=1)
    path.write_text(updated, encoding="utf-8")
    lock_path = root / "Cargo.lock"
    if lock_path.is_file():
        patch_cargo_lock(lock_path, local_cargo_package_names(root), new_ver)
    return old_ver


def compute_android_build(
    version: str, old_build: int | None, explicit: int | None
) -> int:
    """derive deterministic Android/Flutter versionCode with 10,000-wide ABI headroom."""
    if explicit is not None:
        return explicit
    major, minor, patch = parse_semver(version)
    if (
        major > MAX_ANDROID_MAJOR
        or minor > MAX_ANDROID_MINOR
        or patch > MAX_ANDROID_PATCH
    ):
        raise ValueError(
            f"version {version} exceeds Android versionCode formula range (<= 20.99.99)"
        )
    derived = (
        major * ANDROID_MAJOR_FACTOR + minor * ANDROID_MINOR_FACTOR + patch
    ) * ANDROID_BUILD_STRIDE
    if old_build is not None:
        return max(derived, old_build + ANDROID_BUILD_STRIDE)
    return derived


def update_pubspec(
    root: pathlib.Path, new_ver: str, build: int | None
) -> tuple[str, str]:
    """write new_ver and ABI-safe versionCode (or explicit build) into pubspec.yaml."""
    path = root / "pubspec.yaml"
    text = path.read_text(encoding="utf-8")
    old_base, old_build = read_pubspec_version(path)
    new_code = compute_android_build(new_ver, old_build, build)
    new_full = f"{new_ver}+{new_code}"
    old_full = f"{old_base}+{old_build}" if old_build is not None else old_base
    updated = PUBSPEC_VER_RE.sub(rf"\g<1>{new_full}\g<4>", text, count=1)
    path.write_text(updated, encoding="utf-8")
    return old_full, new_full


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="bump project version across Cargo.toml and pubspec.yaml (file-only)."
    )
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd())
    parser.add_argument("--level", choices=("patch", "minor", "major"), default="minor")
    parser.add_argument("--version", default=None, help="explicit target version X.Y.Z")
    parser.add_argument(
        "--build", type=int, default=None, help="explicit pubspec +N build number"
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    cargo_path = root / "Cargo.toml"
    pubspec_path = root / "pubspec.yaml"
    if not cargo_path.is_file() or not pubspec_path.is_file():
        print("error: expected both Cargo.toml and pubspec.yaml", file=sys.stderr)
        return 1

    cargo_old = read_cargo_version(cargo_path)
    pubspec_base, _ = read_pubspec_version(pubspec_path)
    # converge both manifests from the highest current semver when they differ.
    current = max((cargo_old, pubspec_base), key=parse_semver)
    new_ver = compute_next_version(current, args.level, args.version)

    update_cargo(root, new_ver)
    pubspec_old, pubspec_new = update_pubspec(root, new_ver, args.build)

    print(f"bumped Cargo.toml: {cargo_old} -> {new_ver}")
    print(f"bumped pubspec.yaml: {pubspec_old} -> {pubspec_new}")
    print("next steps (after reviewing git diff and running make precommit):")
    print(
        f'  git commit -am "release v{new_ver}" && git tag v{new_ver} && git push && git push origin v{new_ver}'
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

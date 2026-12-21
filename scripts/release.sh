#!/usr/bin/env bash
# forge-portable release build, path-leak check, packaging, and checksums.
# runnable locally (via `make release-*`) or from any ci adapter.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$ROOT/dist"
DOCS=(LICENSE README.md)

default_tag() {
  git -C "$ROOT" describe --tags --exact-match 2>/dev/null || {
    local ver
    ver="$(awk -F'"' '/^version = / {print $2; exit}' "$ROOT/Cargo.toml")"
    echo "v${ver}"
  }
}

host_target() {
  rustc -vV | awk '/^host:/ {print $2}'
}

remap_flags() {
  local home_dir="${HOME:-${USERPROFILE:-/build}}"
  printf -- '--remap-path-prefix=%s=/src --remap-path-prefix=%s=/build' "$ROOT" "$home_dir"
}

check_no_leaked_paths() {
  local bin="$1"
  if grep -a -F -q "$ROOT" "$bin"; then
    echo "error: workspace path leaked into $bin" >&2
    exit 1
  fi
  if grep -a -E -q '(/home/|/Users/)[^/]+/' "$bin"; then
    echo "error: local home path leaked into $bin" >&2
    exit 1
  fi
}

copy_docs() {
  local dest="$1"
  local doc
  for doc in "${DOCS[@]}"; do
    if [ -f "$ROOT/$doc" ]; then
      cp "$ROOT/$doc" "$dest/"
    fi
  done
}

tar_and_clean() {
  local name="$1"
  tar -C "$DIST" -czf "$DIST/${name}.tar.gz" "$name"
  rm -rf "$DIST/$name"
  echo "wrote $DIST/${name}.tar.gz"
}

build_dana() {
  local tag="${1:-$(default_tag)}"
  local target="${2:-$(host_target)}"
  local remap
  remap="$(remap_flags)"
  (
    cd "$ROOT"
    export RUSTFLAGS="${RUSTFLAGS:+$RUSTFLAGS }$remap"
    cargo build --release --locked -p dana --target "$target"
  )
  local bin="$ROOT/target/$target/release/dana"
  check_no_leaked_paths "$bin"
  local name="dana-${tag}-${target}"
  rm -rf "$DIST/$name"
  mkdir -p "$DIST/$name"
  cp "$bin" "$DIST/$name/dana"
  copy_docs "$DIST/$name"
  tar_and_clean "$name"
}

write_desktop_entry() {
  local app="$1"
  local dest="$2"
  local app_id comment
  if [ "$app" = "mudita" ]; then
    app_id="com.khimaros.mudita"
    comment="direct peer-to-peer file transfer over the veilid network"
  else
    app_id="com.khimaros.mudita.bindu"
    comment="single-file peer-to-peer transfer over the veilid network"
  fi
  cp "$ROOT/linux/runner/resources/mudita.png" "$dest/${app}.png"
  cat > "$dest/${app}.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=${app}
Comment=${comment}
Exec=${app}
Icon=${app}
Categories=Network;FileTransfer;
StartupWMClass=${app_id}
EOF
}

build_desktop() {
  local tag="${1:-$(default_tag)}"
  local target="${2:-$(host_target)}"
  (
    cd "$ROOT"
    make build-mudita build-bindu
  )
  check_no_leaked_paths "$ROOT/target/release/dana"
  local app name
  for app in mudita bindu; do
    name="${app}-${tag}-${target}"
    rm -rf "$DIST/$name"
    mkdir -p "$DIST"
    cp -r "$ROOT/build/$app" "$DIST/$name"
    write_desktop_entry "$app" "$DIST/$name"
    copy_docs "$DIST/$name"
    tar_and_clean "$name"
  done
}

build_web() {
  local tag="${1:-$(default_tag)}"
  (
    cd "$ROOT"
    make build-bindu-web
  )
  local name="bindu-web-${tag}"
  rm -rf "$DIST/$name"
  mkdir -p "$DIST"
  cp -r "$ROOT/build/web" "$DIST/$name"
  tar_and_clean "$name"
}

write_checksums() {
  local dir="${1:-$DIST}"
  (
    cd "$dir"
    if command -v sha256sum >/dev/null 2>&1; then
      LC_ALL=C sha256sum *.tar.gz > SHA256SUMS
    else
      LC_ALL=C shasum -a 256 *.tar.gz > SHA256SUMS
    fi
  )
  echo "wrote $dir/SHA256SUMS"
}

usage() {
  cat >&2 <<'EOF'
usage:
  scripts/release.sh dana [tag] [target]
  scripts/release.sh desktop [tag] [target]
  scripts/release.sh web [tag]
  scripts/release.sh checksums [dir]
EOF
  exit 1
}

case "${1:-}" in
  dana) shift; build_dana "$@" ;;
  desktop) shift; build_desktop "$@" ;;
  web) shift; build_web "$@" ;;
  checksums) shift; write_checksums "$@" ;;
  *) usage ;;
esac

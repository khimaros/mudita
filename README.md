# <img src="docs/media/icon.svg" alt="" width="40"> mudita

send, browse, and search files directly between devices over the [Veilid](https://veilid.com) network from browser, desktop, or CLI.

![mudita dark OLED peer-to-peer search](docs/media/hero.png)

status: active | tags: p2p, cli, desktop

sending large files usually means uploading to a cloud host, hitting size limits, or exposing IP addresses in a torrent swarm. mudita streams verified pieces straight from your device over Veilid private routes, keeping file bytes off servers and DHT nodes while letting identical files form one shared swarm across browser, desktop, and terminal.

## features

- **direct private transfers**: file contents move peer-to-peer over Veilid private routes so neither side learns the other's IP address.
- **verified multi-source swarms**: every piece is checked against a BLAKE3 Merkle proof; sharing identical bytes on multiple devices joins one swarm automatically.
- **persistent libraries**: organize local folders into link-only or discoverable libraries with distributed search and folder browsing.
- **three interoperable clients**: `bindu` runs in a browser (WASM) or Linux window for one-file drops, `mudita` is the full Linux desktop client, and `dana` is the CLI and background server.

## quick start

open the live web client with zero install at <https://khimaros.github.io/mudita/>, or install on Linux/macOS with [reap](https://github.com/khimaros/reap):

```sh
# Linux desktop app (mudita, includes bundled dana server)
reap install github.com/khimaros/mudita -a 'mudita-*.tar.gz'

# dana CLI (Linux x86_64; substitute aarch64-unknown-linux-gnu or *-apple-darwin)
reap install github.com/khimaros/mudita -a 'dana-*x86_64-unknown-linux-gnu.tar.gz' --name dana

# Linux mini app (bindu, single-file transfer)
reap install github.com/khimaros/mudita -a 'bindu-v*.tar.gz' --name bindu
```

share and fetch your first file from the terminal:

```sh
dana --version
dana send archive.tar.gz
dana fetch <share-link-or-token>
```

## usage

common `dana` commands for one-off transfers and persistent folder libraries:

```sh
dana send <file>                          # share a file until ctrl-c
dana fetch <link-or-token> [-o <path>]    # download and verify a file
dana serve                                # start the persistent library server
dana status                               # list libraries, links, and active transfers
dana library add tunes --discoverable     # create a searchable library
dana library share tunes ~/music          # add a folder to a library
dana search <words...>                    # search discovered libraries
dana download <number | link>             # fetch a search result or share link
```

see [docs/guide.md](docs/guide.md) for the complete command reference, `~/.config/mudita/serve.json` configuration, and `bindu-web` self-hosting notes.

## architecture

```text
bindu web (Flutter + WASM) ---+
mudita / bindu desktop -------+--> mudita-core (Rust) --> Veilid private routes & DHT
dana CLI / dana serve --------+
```

the protocol, Merkle verification, swarm scheduling, and library engine live once in `core/` (`mudita-core`). `cli/` wraps it as `dana` over a local Unix control socket, `wasm/` compiles the same engine for browsers, and `lib/` renders the Flutter UI over either transport.

honest caveats: early development; up to 8 peers hold swarm slots at a time; files stay downloadable only while at least one peer sharing them stays online; the browser client uses Veilid 0.6.0 over HTTPS + WebTransport (Chromium, Firefox, and Edge; browsers without WebTransport such as Safari are not supported over HTTPS); Android and iOS targets are scaffolded but do not bundle the core yet.

## development

toolchains (`flutter`, `rust`, `python`, `uv`) are pinned in [mise.toml](mise.toml):

```sh
mise install
make                      # build dana CLI and bindu web app
make lint                 # format checks and static analysis
make test                 # Flutter, Rust, release, and brand tests
make test-e2e             # live Veilid transfers (dana + headless Chrome)
make precommit            # full pre-commit gate
make media                # regenerate docs/media/hero.png (1280x800)
make bump                 # bump Cargo.toml, Cargo.lock, and pubspec.yaml
make release              # package archives and SHA256SUMS into dist/
make clean-intermediates  # drop build intermediates, keep final outputs
```

see [REQUIREMENTS.md](REQUIREMENTS.md), [DESIGN.md](DESIGN.md), [ROADMAP.md](ROADMAP.md), [CONTRIBUTING.md](CONTRIBUTING.md), [REFERENCES.md](REFERENCES.md), and [docs/guide.md](docs/guide.md).

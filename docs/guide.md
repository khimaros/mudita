# mudita guide

detailed command reference, library configuration, and web deployment notes for
mudita, bindu, and dana.

## command line (dana)

```sh
dana send <file>                         # share a file until interrupted
dana fetch <link-or-token> [-o <path>]   # download a shared file
dana --version                           # print version
```

`send` prints the share token on stdout and logs the share link to stderr, then
serves the file until ctrl-c. running `send` on the same bytes elsewhere joins
the same swarm. `fetch` downloads from every active peer, verifies each piece,
and refuses to overwrite an existing file.

everything besides the bare share token goes to stderr with a UTC timestamp and
level. veilid's own logs are off by default; set `RUST_LOG=debug` or
`RUST_LOG=net=debug` to enable them.

## libraries and dana serve

a persistent server shares folders organized into named libraries, each with its
own share link:

```sh
dana serve [--config <path>]              # run the server until interrupted
dana status                               # show libraries, counts, and downloads
dana search <words...>                    # search discovered libraries
dana download <number | link>             # download a search hit or link
dana rescan                               # rescan shared folders now
dana uploads                              # show active and recent uploads
dana browse <library-link>                # list files in another library
dana library add <name> [--discoverable]  # create a library (link-only by default)
dana library share <name> <folder>        # share a folder in a library
dana library unshare <name> <folder>      # stop sharing a folder
dana library rename <name> <new>          # rename a library without changing its link
dana library set <name> --discoverable    # include a library in peer searches
dana library set <name> --link-only       # reach a library by its link only
dana library remove <name>                # stop sharing a library and drop its link
```

### configuration

the server reads `~/.config/mudita/serve.json`, creating a default on first run:

```json
{
  "downloads": "~/Downloads/mudita",
  "libraries": [
    {"name": "tunes", "folders": ["~/music"], "discoverable": true},
    {"name": "downloads", "folders": ["~/Downloads/mudita"], "discoverable": false}
  ]
}
```

an entry without `"discoverable"` is link-only. legacy configs using `"listed"`
or single-library `"folders"` are migrated automatically while keeping the
original library link intact. rename libraries with `dana library rename` rather
than editing the JSON file directly so the record mapping stays attached.

## desktop apps (mudita and bindu)

both Linux desktop apps are clients of `dana serve` over a local Unix socket;
they start an attached `dana serve` if none is running and stop it on exit, or
reuse an already-running server:

- **mudita**: four-view desktop window (`search`, `browse`, `download`, `share`)
  plus a slide-over transfers panel and log bar.
- **bindu**: minimal single-file send/download window (same UI as the web app).

```sh
make run-mudita     # run mudita locally
make build-mudita   # build mudita bundle with dana into build/mudita
make run-bindu      # run bindu locally
make build-bindu    # build bindu bundle with dana into build/bindu
```

## self-hosting bindu-web

```sh
make build-bindu-web                      # default WEB_BASE_HREF=/mudita/
make build-bindu-web WEB_BASE_HREF=/sub/  # custom base path
```

deploy the contents of `build/web/` (including `wasm/`) to the served HTTPS
path. the `web/` directory is the unbuilt Flutter template and cannot be served
directly. with veilid 0.6.0, browser nodes connect over WebTransport + WSS on
HTTPS (requiring a browser with WebTransport support such as Chromium, Firefox,
or Edge; COOP/COEP headers are not required for the default Flutter web build).
in-browser downloads use the Origin Private File System (OPFS) on secure
origins (HTTPS or localhost) and fall back to IndexedDB on plain HTTP.

## install

### linux / macos (reap)

```sh
# linux desktop app (mudita, includes bundled dana server)
reap install github.com/khimaros/mudita -a 'mudita-*.tar.gz'

# dana CLI (linux x86_64; substitute aarch64-unknown-linux-gnu, aarch64-apple-darwin, or x86_64-apple-darwin)
reap install github.com/khimaros/mudita -a 'dana-*x86_64-unknown-linux-gnu.tar.gz' --name dana

# linux mini app (bindu, single-file transfer)
reap install github.com/khimaros/mudita -a 'bindu-v*.tar.gz' --name bindu
```

### web (bindu)

the web app (`bindu-web`) is deployed to GitHub Pages on each release tag and also attached below as `bindu-web-<tag>.tar.gz`.

### manual

download the archive for your platform from the assets below, verify checksums, and extract:

```sh
sha256sum -c SHA256SUMS --ignore-missing
tar -xzf dana-<tag>-<target>.tar.gz
```

## quick start

```sh
dana --version
dana send <file>
dana fetch <link-or-token>
dana serve
```

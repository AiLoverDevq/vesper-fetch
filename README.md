# Vesper Fetch

Reliable HTTPS downloader and file-transfer bridge for VSP OPS + Daytona.

## Capabilities

- **URL mode:** fetch publicly reachable HTTPS files through GitHub Actions.
- **Tool mode:** resolve supported development tools from official distribution endpoints.
- **Daytona transfer:** verify SHA-256 and exact byte size before promoting downloaded files.
- **Reverse transfer:** pull files from approved Daytona workspace/cache paths into Termux.
- Files up to 80 MiB are committed under `downloads/`; larger files are published as GitHub Release assets.
- Maximum file size: 1.8 GB.

## Security and reliability

- HTTPS only, port 443 only; user-info and control characters are rejected.
- DNS is resolved at connection time, every returned address must be globally routable, and the TCP connection is pinned to a validated IP while TLS still verifies the original hostname.
- Environment proxies are disabled for the public downloader to prevent proxy-side destination ambiguity.
- Redirects are revalidated and limited to five.
- Content-Length is checked when present; streamed byte count is always capped and compared with the declared length.
- Downloads are written to a unique temporary file and atomically promoted only after completion.
- Daytona transfers retry transient curl failures and verify both SHA-256 and byte count before moving the file into its final location.
- Reverse transfers use an atomic local temporary file, a configurable size ceiling, and optional SHA-256 verification.

## Supported tool IDs

- `gradle`
- `temurin` — Linux x64 JDK (default major 21)
- `node` — Linux x64 LTS
- `android-platform-tools`
- `android-command-line-tools`
- `android-platform`
- `android-build-tools`

## Termux / VSP OPS

Install or update the companion commands from this repository:

```sh
mkdir -p ~/bin ~/.local/bin
cp clients/termux/vesper-fetch ~/bin/vesper-fetch
cp clients/termux/daytona-manager.py ~/.local/bin/daytona-manager.py
chmod +x ~/bin/vesper-fetch ~/.local/bin/daytona-manager.py
```

Then use:

```sh
vesper-ops fetch tools
vesper-ops fetch download https://example.org/file.zip --to assets/file.zip --wait
vesper-ops fetch prepare gradle --version 9.9.3 --wait
vesper-ops fetch get 48085939006
vesper-ops fetch pull /home/daytona/Vesper/app/build/outputs/apk/debug/app-debug.apk --to ~/Downloads/app-debug.apk
# Or verify a known artifact hash:
vesper-ops fetch pull /home/daytona/Vesper/app/build/outputs/apk/debug/app-debug.apk --to ~/Downloads/app-debug.apk --sha256 EXPECTED_SHA256
vesper-ops fetch status
vesper-ops fetch sync
```

Reverse transfer supports files under `/home/daytona/Vesper/`, `/home/daytona/.cache/vesper-fetch/`, and `/tmp/vesper-*`. Maximum size defaults to 1.8 GB.

## Workflow permissions

GitHub Actions uses `workflow_dispatch` and `contents: write`. Only repository collaborators with write permission can dispatch downloads. Do not store secrets, private files, or content you do not have permission to download or redistribute.

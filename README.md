# Vesper Fetch

Universal HTTPS downloader and development-tool resolver for VSP OPS + Daytona.

## Modes

- **URL mode:** fetch a publicly reachable HTTPS file.
- **Tool mode:** resolve supported development tools from their official distribution endpoints.
- Files up to 80 MiB are committed under `downloads/`.
- Larger files are published as GitHub Release assets; their SHA-256 and URL are recorded in `metadata/index.json`.

GitHub Actions is triggered with `workflow_dispatch`. Only repository collaborators with write permission can dispatch a run. The workflow accepts HTTPS URLs only, checks redirects, blocks non-public IP destinations, and caps a download at 1.8 GB.

## Supported tool IDs

- `gradle` — current stable distribution or explicit version
- `temurin` — Eclipse Temurin JDK for Linux x64 (default major 21)
- `node` — current LTS or explicit version for Linux x64
- `android-platform-tools` — official Google Platform Tools
- `android-command-line-tools` — official Google command-line tools for Linux

## Termux / VSP OPS

Install the companion CLI in `~/bin/vesper-fetch`. Then:

```sh
vesper-ops fetch tools
vesper-ops fetch download https://example.org/file.zip --to assets/file.zip
vesper-ops fetch prepare gradle
vesper-ops fetch status
vesper-ops fetch sync
vesper-ops fetch install gradle
```

The Daytona workspace receives a shallow clone at `~/vesper-fetch`. Large Release assets are downloaded directly from GitHub and SHA-256 verified before installation.

## Storage policy

Git's normal file-size ceiling is 100 MB, so this project intentionally keeps committed downloads below 80 MiB. Larger assets use GitHub Releases. This avoids bloating clone history. Do not store secrets, private files, copyrighted material without permission, or files that violate a source's terms.

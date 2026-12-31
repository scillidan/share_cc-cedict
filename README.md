## share_cc-cedict

[![Release](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml/badge.svg)](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml)

Data from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cedict) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See more on [CC-CEDICT Wiki](https://cc-cedict.org/wiki/).

## Usage

1. Download files from [Releases](https://github.com/scillidan/share_cc-cedict/releases).
2. Use them in GoldenDict (StarDict format), sdcv, dictd.
3. See preview screenshot [here](asset/).

### Local build

Build dependencies: `uv`, `just`, Bash, `curl`, `git`, `zip` and `unzip` (`sha256sum` is used to write `SHA256SUMS`). Python build tools come from `requirements.txt`. Static checks also use `shellcheck` and project tools `hk` (2.19.0), `ruff` (0.17.8) and `shfmt` (3.15.0) pinned in `mise.toml` via `mise`; none of these are required to build dictionaries. `just check` runs hk through `mise exec`, which puts the pinned tools first in PATH even if Scoop or another global manager provides other versions. Run `mise install` first (set `HTTPS_PROXY` if your network needs a proxy for GitHub releases), and have `shellcheck` available on PATH.

`just sync` detects the current upstream release, downloads it if needed, verifies the `cedict_ts.u8` header date against the detected version, and records `download/.version` and whether that version is higher than the latest GitHub Release.

```sh
# Detect upstream version, generate HTML Tabfile and build supported formats.
just gen

# Sync and generate only the HTML Tabfile (no ANSI Tabfile, no dictionary packages).
just gen --data

# Build from the last sync cache (download/.version and data/); sync runs only if download/.version is missing.
just gen --dist

# Select formats; --format is repeatable.
just gen --dist --format stardict --format sdcv

# Run static checks and CC-CEDICT content checks.
just check
```

Valid `--format` values are `stardict`, `sdcv`, `dictd`, `yomichan` and `aard2`. Without `--format`, `gen`/`--dist` builds every supported format for the current platform. On Windows, aard2 is skipped by default and an explicit `--format aard2` fails. `--dist` reuses the cached `data/cc-cedict-<version>.txt`; run `just gen --data` first if that file is missing. The source version is internal sync metadata and cannot be selected on the command line; rename outputs after building if you need a different name.

Release files are lowercase `cc-cedict-<version>-stardict.zip`, `-sdcv.zip`, `-dictd.zip`, `-yomichan.zip` and (non-Windows default) `-aard2.slob`, plus `SHA256SUMS` in `dist/`; intermediate Tabfiles are not release assets. StarDict and sdcv `.ifo` descriptions include `CC-CEDICT`, the internal version and `data/description.md` by default.

macOS is untested; `sha256sum` is usually provided by coreutils.

### GoldenDict

Not recommended used with dictionaries `Simplified to traditional Chinese` or `Traditional to simplified Chinese`. If you do, The word entry will be displayed repeatedly once.

### sdcv

```sh
export STARDICT_DATA_DIR="<path_to_dictionaries>"
chmod +x ./bin/sdcv-awk.sh
# Install
ln -sfn $(pwd)/bin/sdcv-awk.sh ~/.local/bin/sdcv-awk
# Usage
sdcv -0 -1 --color --use-dict CC-CEDICT -n <word> | sdcv-awk
# Uninstall
rm ~/.local/bin/sdcv-awk
```

### dictd

```sh
# Arch
unzip cc-cedict-<version>-dictd.zip
sudo cp cc-cedict-<version>-dictd.{index,dict.dz} /usr/share/dictd/
sudo vim /etc/dict/dictd.conf
```

```
# Add database
database cc-cedict {
	data /usr/share/dictd/cc-cedict-<version>-dictd.dict.dz
	index /usr/share/dictd/cc-cedict-<version>-dictd.index
}
```

```sh
sudo systemctl restart dictd.service
```

```sh
chmod +x ./bin/dictd-awk.sh
# Install
ln -sfn $(pwd)/bin/dictd-awk.sh ~/.local/bin/dictd-awk
# Usage
dict --host localhost --port 2528 --database cc-cedict -n <word> | dictd-awk
```

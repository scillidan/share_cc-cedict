## share_cc-cedict

[![Release](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml/badge.svg)](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml)

Data from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cedict) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See more on [CC-CEDICT Wiki](https://cc-cedict.org/wiki/).

## Usage

1. Download files from [Releases](https://github.com/scillidan/share_cc-cedict/releases).
2. Use them in GoldenDict (StarDict format), sdcv, dictd.
3. See preview screenshot [here](asset/).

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

## Local build

Build dependencies: `uv`, `just`, Bash, `curl`, `git`, `zip` and `unzip` (`sha256sum` is used to write `SHA256SUMS`). Python build tools come from `requirements.txt`. And macOS is untested; `sha256sum` is usually provided by coreutils.

```sh
# Trust and install the mise-pinned check tools (hk, ruff, shfmt).
mise trust
mise install

# Run static checks and content checks with the mise-pinned tools.
just check

# Detect upstream version, generate HTML Tabfile and build supported formats.
just gen

# Sync and generate only the HTML Tabfile (no ANSI Tabfile, no dictionary packages).
just gen --data

# Build from the last sync cache (download/.version and data/); sync runs only if download/.version is missing.
just gen --dist

# Select formats; --format is repeatable.
just gen --dist --format stardict --format sdcv

# Re-generate and check the HTML Tabfile from cached raw (catches tags missed by gen_tabfile.py).
V=$(cat download/.version); uv run scripts/gen_tabfile.py "download/cc-cedict-$V.raw.txt" "data/cc-cedict-$V.txt" && uv run scripts/check_tabfile.py "data/cc-cedict-$V.txt"

# Re-generate the ANSI Tabfile and check it plus round-trip against the HTML Tabfile (just gen --data does not check ANSI).
uv run scripts/gen_tabfile_ansi.py "data/cc-cedict-$V.txt" "data/cc-cedict-$V-ansi.txt" && uv run scripts/check_tabfile_ansi.py "data/cc-cedict-$V-ansi.txt" "data/cc-cedict-$V.txt"
```

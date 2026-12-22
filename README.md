## share_cc-cedict

[![Release](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml/badge.svg)](https://github.com/scillidan/share_cc-cedict/actions/workflows/release.yml)

Data from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cedict) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See more on [CC-CEDICT Wiki](https://cc-cedict.org/wiki/).

## Usage

1. Download files from [Releases](https://github.com/scillidan/share_cc-cedict/releases).
2. Use them in GoldenDict (StarDict format), sdcv, dictd.
3. See preview screenshot [here](asset/).

### Local build

Run `just setup`, then build from an upstream source or Tabfile with `just gen`. Output defaults to `dist/`; add `--format "stardict;sdcv"` for a smaller build. Run `just check` for the same lightweight gate used by Actions.

```sh
just gen cedict_ts.u8 --version 20261222 --name CC-CEDICT --prefix CC-CEDICT-20261222 \
  --read-format EDICT2 --read-option colorize_tones=false \
  --read-option link_references=true --read-option summary_alternatives=true \
  --stardict-format StardictMergeSyns
```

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

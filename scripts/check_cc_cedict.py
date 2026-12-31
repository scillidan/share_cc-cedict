# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""CC-CEDICT-specific conversion, Tabfile and .ifo description checks."""

import ast
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import check_tabfile
import check_tabfile_ansi
import gen_tabfile


def assert_raises(fn, *args, category=None):
    try:
        fn(*args)
    except ValueError as error:
        if category is not None and f"[{category}]" not in str(error):
            raise AssertionError(
                f"expected [{category}] in error from {fn.__name__}, got: {error}"
            ) from error
        return
    raise AssertionError(f"expected ValueError from {fn.__name__}{args!r}")


def check_rules() -> None:
    assert gen_tabfile.match_add("</div> <div><ul>") == "</div><br><ul>"
    assert (
        gen_tabfile.match_add('<font a="1">x</font>  <font b="2">y')
        == '<font a="1">x</font> <font b="2">y'
    )
    assert gen_tabfile.match_replace("<br/><br />x\xa0y&nbsp;z") == "<br><br>x y z"
    assert (
        gen_tabfile.match_convert("<ul><li> one  two </li><li>a &amp; b</li></ul>")
        == "<br><br>- one two<br>- a & b"
    )
    assert gen_tabfile.match_remove('<font color="red">red</font>') == "red"
    assert (
        gen_tabfile.match_remove(
            '<div style="border: 1px solid; padding: 5px"> x </div>'
        )
        == "x"
    )
    assert (
        gen_tabfile.match_remove_except_br("<div><span>x</span><br><big>y</big></div>")
        == "x<br>y"
    )
    assert gen_tabfile.match_other("<br><br>a  b / c") == "<br>a b, c"
    assert (
        gen_tabfile.format("词\t<ul><li>苹果</li><li>梨</li></ul>")
        == "词\t<br>- 苹果<br>- 梨"
    )
    assert gen_tabfile.format("  ##name CC-CEDICT  ") == "##name CC-CEDICT"

    ansi_tree = ast.parse((SCRIPTS / "gen_tabfile_ansi.py").read_text(encoding="utf-8"))
    for node in ast.walk(ansi_tree):
        assert not (
            isinstance(node, ast.Import)
            and any(alias.name == "re" for alias in node.names)
        ), "ANSI conversion must not use regex"
        assert not (isinstance(node, ast.ImportFrom) and node.module == "re")


def check_tabfiles_and_ifo() -> None:
    assert_raises(check_tabfile.check, "", category="no-entries")
    assert_raises(check_tabfile.check, "##name CC-CEDICT\n", category="no-entries")
    assert_raises(check_tabfile.check, "word-only\n", category="entry-fields")
    assert_raises(check_tabfile.check, "\tdefinition\n", category="entry-empty")
    assert_raises(check_tabfile.check, "word\t\n", category="entry-empty")
    assert_raises(
        check_tabfile.check,
        "word\tdefinition\textra\n",
        category="entry-fields",
    )
    assert_raises(check_tabfile.check, "word\tbad\x1b[31m\n", category="ansi-escape")
    assert_raises(check_tabfile.check, "word\tdef\r\n", category="crlf")
    for bad_html in (
        "word\t<ul><li>x</li></ul>\n",
        "word\t< font>bad</ font>\n",
        'word\t<font color="red"\n',
        "word\t<!-- comment -->\n",
        "word\t<br/>x<br />y<BR>\n",
        "word\t<br >x\n",
        "#meta <font>x</font>\nword\tok\n",
    ):
        assert_raises(check_tabfile.check, bad_html, category="html-tag")
    assert_raises(check_tabfile.check, "word\ta&nbsp;b\n", category="html-entity")
    assert_raises(
        check_tabfile.check,
        "word\ta\\nb\n",
        category="literal-backslash-n",
    )
    check_tabfile.check("#name=CC-CEDICT\nword\tdefinition<br>second\n")

    check_tabfile_ansi.check_ansi("word\t\x1b[1mdefinition\x1b[0m\\nnext\n")
    for bad_ansi in (
        "word\t<br>bad\n",
        "word\t< font>bad</ font>\n",
        'word\t<font color="red"\n',
        "word\t<!-- comment -->\n",
        "#meta <font>x</font>\nword\tok\n",
        "word\tbad < angle\n",
    ):
        assert_raises(check_tabfile_ansi.check_ansi, bad_ansi, category="html-tag")
    for bad_esc in (
        "word\tlone \x1b esc\n",
        "word\tincomplete \x1b[31\n",
        "word\tnon-sgr \x1b[2J clear\n",
    ):
        assert_raises(check_tabfile_ansi.check_ansi, bad_esc, category="ansi-escape")
    assert_raises(check_tabfile_ansi.check_ansi, "word\tdef\r\n", category="crlf")

    good_html = "#name=CC-CEDICT\n词\t第一行<br>- 苹果\n次\t无换行\n"
    good_ansi = "#name=CC-CEDICT\n词\t第一行\\n- 苹果\n次\t无换行\n"
    check_tabfile_ansi.check_roundtrip(good_html, good_ansi)
    assert_raises(
        check_tabfile_ansi.check_roundtrip,
        good_html,
        good_ansi.replace("\\n", "<br>"),
        category="roundtrip-conversion",
    )
    assert_raises(
        check_tabfile_ansi.check_roundtrip,
        good_html,
        good_ansi + "extra\tline\n",
        category="roundtrip-line-count",
    )
    assert_raises(
        check_tabfile_ansi.check_roundtrip,
        good_html,
        good_ansi.replace("词\t", "改\t"),
        category="roundtrip-headword",
    )
    assert_raises(
        check_tabfile_ansi.check_roundtrip,
        good_html,
        good_ansi.rstrip("\n"),
        category="roundtrip-eof-newline",
    )
    assert_raises(
        check_tabfile_ansi.check_roundtrip,
        "word\tliteral \\n here\n",
        "word\tliteral \\n here\n",
        category="roundtrip-inverse",
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        empty = tmp_path / "empty.txt"
        empty.write_text("##name CC-CEDICT\n", encoding="utf-8", newline="\n")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_tabfile.py"), str(empty)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0, "metadata-only Tabfile must fail CLI check"
        assert f"{empty}:1: [no-entries]" in result.stderr, result.stderr

        bad_html_file = tmp_path / "bad-html.txt"
        bad_html_file.write_bytes(b"w\tok<br>fine\nw2\t< font>x\nw3\tdef\r\n")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_tabfile.py"), str(bad_html_file)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert f"{bad_html_file}:2: [html-tag]" in result.stderr, result.stderr
        assert f"{bad_html_file}:3: [crlf]" in result.stderr, result.stderr

        raw = tmp_path / "raw.txt"
        html = tmp_path / "html.txt"
        ansi = tmp_path / "ansi.txt"
        raw.write_text(
            "#name CC-CEDICT\n"
            "词\t<div><font color='red'>第一行</font><ul><li>苹果</li><li>梨 / 果子</li></ul></div>\n",
            encoding="utf-8",
        )
        subprocess.run(
            [sys.executable, str(SCRIPTS / "gen_tabfile.py"), str(raw), str(html)],
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "gen_tabfile_ansi.py"),
                str(html),
                str(ansi),
            ],
            check=True,
        )
        assert b"\r" not in html.read_bytes(), "HTML Tabfile must be LF on disk"
        assert b"\r" not in ansi.read_bytes(), "ANSI Tabfile must be LF on disk"
        html_text = html.read_text(encoding="utf-8")
        ansi_text = ansi.read_text(encoding="utf-8")
        assert html_text == "#name CC-CEDICT\n词\t第一行<br>- 苹果<br>- 梨, 果子", (
            html_text
        )
        assert ansi_text == html_text.replace("<br>", r"\n"), ansi_text
        check_tabfile.check(html_text)
        check_tabfile_ansi.check_ansi(ansi_text)
        check_tabfile_ansi.check_roundtrip(html_text, ansi_text)

        bad_ansi_file = tmp_path / "bad-ansi.txt"
        bad_ansi_file.write_text(
            ansi_text.replace(r"\n", "<br>", 1), encoding="utf-8", newline="\n"
        )
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "check_tabfile_ansi.py"),
                str(bad_ansi_file),
                str(html),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "html-tag" in result.stderr and "roundtrip-" in result.stderr, (
            result.stderr
        )

        ifo = tmp_path / "sample.ifo"
        ifo.write_bytes(b"bookname=CC-CEDICT\r\ndescription=old\r\nidxfilesize=10\r\n")
        version = "20261222"
        subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "gen_patch.py"),
                str(ifo),
                version,
            ],
            check=True,
        )
        md_text = (SCRIPTS.parent / "data" / "description.md").read_text(
            encoding="utf-8"
        )
        assert version not in md_text
        description = f"CC-CEDICT {version} | {' '.join(md_text.split())}"
        expected = f"bookname=CC-CEDICT\ndescription={description}\nidxfilesize=10\n"
        assert ifo.read_bytes() == expected.encode("utf-8")


def main() -> None:
    check_rules()
    check_tabfiles_and_ifo()
    print("OK: CC-CEDICT conversion and Tabfile checks")


if __name__ == "__main__":
    main()

"""Tests for z9-opencc.py that need only the Python standard library.

A small stand-in for the `opencc` executable maps a few Simplified
characters, so the real OpenCC is not required. Run from the repository root:

    python3 -m unittest discover -s tests
"""

from __future__ import annotations

import codecs
import contextlib
import importlib.util
import io
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("z9_opencc", ROOT / "z9-opencc.py")
z9 = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(z9)

COVER_BYTES = b"\xff\xd8\x00" + "简".encode("utf-8") + b"\xff\xd9"

FAKE_OPENCC = f"""#!{sys.executable}
import sys
if "--version" in sys.argv:
    print("fake opencc 0.0")
    raise SystemExit(0)
table = {{"软件": "軟體", "简": "簡", "体": "體", "书": "書", "这": "這", "国": "國"}}
text = sys.stdin.buffer.read().decode("utf-8")
for source, target in table.items():
    text = text.replace(source, target)
sys.stdout.buffer.write(text.encode("utf-8"))
"""


class Z9OpenCCTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.work = Path(self._directory.name)
        self.opencc = self.work / "opencc"
        self.opencc.write_text(FAKE_OPENCC, encoding="utf-8")
        self.opencc.chmod(self.opencc.stat().st_mode | stat.S_IXUSR)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def run_main(self, *args: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = z9.main(["--opencc", str(self.opencc), *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def make_epub(self, path: Path, chapter: str) -> None:
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("mimetype", z9.MIMETYPE_CONTENT, compress_type=zipfile.ZIP_STORED)
            archive.writestr("OEBPS/content.opf", "<package><metadata><title>简体书</title></metadata></package>")
            archive.writestr("OEBPS/chapter.xhtml", chapter, compress_type=zipfile.ZIP_DEFLATED)
            archive.writestr("OEBPS/cover.jpg", COVER_BYTES)


class MarkupTests(Z9OpenCCTestCase):
    def test_converts_visible_text_only(self) -> None:
        source = (
            '<p title="简体">这是简体书</p>'
            "<script>var a = '简体';</script>"
            "<!-- 简体 --><style>p::after { content: '书'; }</style><b>国</b>"
        )
        result = z9._convert_markup(source.encode("utf-8"), str(self.opencc), "chapter.xhtml").decode("utf-8")
        self.assertEqual(
            result,
            '<p title="简体">這是簡體書</p>'
            "<script>var a = '简体';</script>"
            "<!-- 简体 --><style>p::after { content: '书'; }</style><b>國</b>",
        )

    def test_keeps_utf8_bom(self) -> None:
        data = codecs.BOM_UTF8 + "<p>简</p>".encode("utf-8")
        result = z9._convert_markup(data, str(self.opencc), "a.xhtml")
        self.assertEqual(result, codecs.BOM_UTF8 + "<p>簡</p>".encode("utf-8"))

    def test_decodes_numeric_cjk_entities_but_not_ascii(self) -> None:
        self.assertEqual(z9._numeric_cjk_entities("&#31616;&#x4f53;&#60;"), "简体&#60;")

    def test_rejects_non_utf8_markup(self) -> None:
        with self.assertRaises(z9.ConversionError):
            z9._convert_markup("<p>简</p>".encode("gb18030"), str(self.opencc), "a.xhtml")

    def test_less_than_before_punctuation_is_text(self) -> None:
        parts = z9._markup_segments("1 <2 <b>简</b>")
        self.assertIn(("<", True), parts)


class TxtTests(Z9OpenCCTestCase):
    def test_decode_detects_boms(self) -> None:
        self.assertEqual(z9._decode_txt("简".encode("utf-8"))[2], "UTF-8")
        self.assertEqual(z9._decode_txt(codecs.BOM_UTF16_LE + "简".encode("utf-16-le"))[2], "UTF-16 LE")
        self.assertEqual(z9._decode_txt(codecs.BOM_UTF32_BE + "简".encode("utf-32-be"))[2], "UTF-32 BE")

    def test_decode_rejects_unknown_encoding(self) -> None:
        with self.assertRaises(z9.ConversionError):
            z9._decode_txt("简体中文".encode("gb18030"))

    def test_utf16_txt_keeps_encoding_and_bom(self) -> None:
        source = self.work / "book.txt"
        source.write_bytes(codecs.BOM_UTF16_LE + "简体书".encode("utf-16-le"))
        code, _out, err = self.run_main(str(source))
        self.assertEqual(code, 0, err)
        output = (self.work / "book.zh-TW.txt").read_bytes()
        self.assertEqual(output, codecs.BOM_UTF16_LE + "簡體書".encode("utf-16-le"))
        self.assertEqual(source.read_bytes(), codecs.BOM_UTF16_LE + "简体书".encode("utf-16-le"))


class EpubTests(Z9OpenCCTestCase):
    def test_epub_conversion_keeps_structure(self) -> None:
        source = self.work / "book.epub"
        self.make_epub(source, '<html><body><p class="简">简体书</p></body></html>')
        code, _out, err = self.run_main(str(source))
        self.assertEqual(code, 0, err)
        with zipfile.ZipFile(self.work / "book.zh-TW.epub") as archive:
            infos = archive.infolist()
            self.assertEqual(infos[0].filename, "mimetype")
            self.assertEqual(infos[0].compress_type, zipfile.ZIP_STORED)
            self.assertEqual(
                archive.read("OEBPS/chapter.xhtml").decode("utf-8"),
                '<html><body><p class="简">簡體書</p></body></html>',
            )
            self.assertIn("簡體書", archive.read("OEBPS/content.opf").decode("utf-8"))
            self.assertEqual(archive.read("OEBPS/cover.jpg"), COVER_BYTES)

    def test_rejects_zip_without_mimetype(self) -> None:
        source = self.work / "broken.epub"
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("content.opf", "<package/>")
        code, _out, err = self.run_main(str(source))
        self.assertEqual(code, 2)
        self.assertIn("mimetype", err)
        self.assertFalse((self.work / "broken.zh-TW.epub").exists())
        self.assertEqual([p.name for p in self.work.iterdir() if p.name.endswith(".partial")], [])


class CommandLineTests(Z9OpenCCTestCase):
    def test_does_not_overwrite_existing_copy(self) -> None:
        source = self.work / "book.txt"
        source.write_text("简", encoding="utf-8")
        existing = self.work / "book.zh-TW.txt"
        existing.write_text("keep", encoding="utf-8")
        code, _out, err = self.run_main(str(source))
        self.assertEqual(code, 2)
        self.assertIn("沒有覆寫", err)
        self.assertEqual(existing.read_text(encoding="utf-8"), "keep")

    def test_skips_source_that_is_already_converted(self) -> None:
        source = self.work / "book.zh-TW.txt"
        source.write_text("简", encoding="utf-8")
        code, _out, err = self.run_main(str(source))
        self.assertEqual(code, 2)
        self.assertIn(".zh-TW", err)
        self.assertFalse((self.work / "book.zh-TW.zh-TW.txt").exists())

    def test_batch_converts_every_file_and_reports_failures(self) -> None:
        first = self.work / "a.txt"
        second = self.work / "b.txt"
        first.write_text("简", encoding="utf-8")
        second.write_text("书", encoding="utf-8")
        missing = self.work / "missing.txt"
        code, out, err = self.run_main(str(first), str(missing), str(second))
        self.assertEqual(code, 2)
        self.assertEqual((self.work / "a.zh-TW.txt").read_text(encoding="utf-8"), "簡")
        self.assertEqual((self.work / "b.zh-TW.txt").read_text(encoding="utf-8"), "書")
        self.assertIn("成功 2 本，失敗 1 本", out)
        self.assertIn(str(missing), err)

    def test_batch_success_exit_code(self) -> None:
        paths = []
        for name in ("a.txt", "b.txt"):
            path = self.work / name
            path.write_text("简", encoding="utf-8")
            paths.append(str(path))
        code, out, err = self.run_main(*paths)
        self.assertEqual(code, 0, err)
        self.assertIn("成功 2 本，失敗 0 本", out)

    def test_requires_exactly_one_source_mode(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                z9.main(["--opencc", str(self.opencc)])
            with self.assertRaises(SystemExit):
                z9.main(["--opencc", str(self.opencc), "a.txt", "--device", "/sdcard/a.txt"])

    def test_converted_names(self) -> None:
        self.assertEqual(z9._converted_name("/sdcard/Books/书.epub"), "/sdcard/Books/书.zh-TW.epub")
        self.assertTrue(z9._is_converted_name("book.zh-TW.epub"))
        self.assertTrue(z9._is_converted_name("book.ZH-tw.txt"))
        self.assertFalse(z9._is_converted_name("zh-TW.txt"))
        self.assertFalse(z9._is_converted_name("book.epub"))


if __name__ == "__main__":
    unittest.main()

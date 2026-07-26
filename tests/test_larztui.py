"""larztui test suite - pure stdlib unittest, zero dependencies.

Verifies width-aware alignment (measuring visible width, ignoring ANSI),
box-drawing structure of panels/tables, and that colour auto-disables off-TTY.
"""
import unittest

from larztui import (style, panel, table, rule, columns,
                     visible_width, strip_ansi, colors_enabled)


class TestWidth(unittest.TestCase):
    def test_strip_ansi(self):
        colored = "\x1b[32mgreen\x1b[0m"
        self.assertEqual(strip_ansi(colored), "green")

    def test_visible_width_ignores_ansi(self):
        self.assertEqual(visible_width("\x1b[1;31mABC\x1b[0m"), 3)

    def test_style_off_when_disabled(self):
        # force=False -> no escape codes
        self.assertEqual(style("hi", fg="red", force=False), "hi")

    def test_style_on_when_forced(self):
        s = style("hi", fg="red", bold=True, force=True)
        self.assertTrue(s.startswith("\x1b["))
        self.assertEqual(strip_ansi(s), "hi")

    def test_colors_disabled_for_non_tty(self):
        import io
        self.assertFalse(colors_enabled(io.StringIO()))


class TestRule(unittest.TestCase):
    def test_plain_rule_width(self):
        self.assertEqual(rule(width=10), "─" * 10)

    def test_titled_rule(self):
        r = rule("Hi", width=20)
        self.assertEqual(visible_width(r), 20)
        self.assertIn(" Hi ", r)


class TestPanel(unittest.TestCase):
    def test_structure(self):
        p = panel("hello", title="T")
        lines = p.split("\n")
        self.assertTrue(lines[0].startswith("┌"))
        self.assertTrue(lines[0].endswith("┐"))
        self.assertTrue(lines[-1].startswith("└"))
        self.assertTrue(lines[-1].endswith("┘"))
        self.assertIn("T", lines[0])

    def test_all_lines_same_width(self):
        p = panel("short\na much longer line here", title="X")
        widths = set(visible_width(l) for l in p.split("\n"))
        self.assertEqual(len(widths), 1)      # every row equal width

    def test_content_present(self):
        self.assertIn("hello", panel("hello"))

    def test_styled_content_aligns(self):
        # a colored line must not throw off the box width
        content = style("green", fg="green", force=True) + "\nplain"
        p = panel(content)
        widths = set(visible_width(l) for l in p.split("\n"))
        self.assertEqual(len(widths), 1)


class TestTable(unittest.TestCase):
    def test_structure_and_alignment(self):
        t = table(["Name", "Score"], [["Ada", "99"], ["Bobby", "5"]])
        lines = t.split("\n")
        # top border, header, separator, 2 rows, bottom border = 6 lines
        self.assertEqual(len(lines), 6)
        self.assertTrue(lines[0].startswith("┌") and lines[0].endswith("┐"))
        self.assertIn("┼", lines[2])          # header separator crossings
        widths = set(visible_width(l) for l in lines)
        self.assertEqual(len(widths), 1)      # all rows equal width

    def test_right_align(self):
        t = table(["N"], [["1"], ["1000"]], aligns=["right"])
        rows = [l for l in t.split("\n")]
        # the "1" cell should be right-padded (space before it)
        self.assertIn("│    1 │", t)

    def test_styled_header_aligns(self):
        t = table(["A", "B"], [["x", "y"]], header_style={"bold": True, "force": True})
        widths = set(visible_width(l) for l in t.split("\n"))
        self.assertEqual(len(widths), 1)

    def test_ragged_row(self):
        # a row shorter than headers must still render
        t = table(["A", "B", "C"], [["x"]])
        self.assertEqual(len(set(visible_width(l) for l in t.split("\n"))), 1)


class TestColumns(unittest.TestCase):
    def test_columns_fit_width(self):
        out = columns(["a", "b", "c", "d"], width=10)
        for line in out.split("\n"):
            self.assertLessEqual(visible_width(line), 10)

    def test_empty(self):
        self.assertEqual(columns([]), "")


if __name__ == "__main__":
    unittest.main()

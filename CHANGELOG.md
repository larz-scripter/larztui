# Changelog

## 0.1.0
First release. Pure Python, zero dependencies.
- Bordered panels, aligned box-drawing tables, titled rules, and columns.
- Width-aware: measures visible width (ignoring ANSI colour) so cells align
  even when styled; multiple box styles (single/double/rounded/ascii).
- style() for ANSI colour that auto-disables off-TTY or under NO_COLOR.
- 17 tests, all passing.

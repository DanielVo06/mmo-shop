from app.stock_parser import parse_stock_lines


def test_parse_strips_blank_and_whitespace():
    assert parse_stock_lines("a|b|c \n\n  a|b|c\nx|y|z") == ["a|b|c", "x|y|z"]


def test_parse_keeps_order_and_dedups():
    assert parse_stock_lines("3\n1\n3\n2\n1") == ["3", "1", "2"]


def test_parse_handles_windows_newlines():
    assert parse_stock_lines("a|b\r\nc|d\r\n") == ["a|b", "c|d"]


def test_parse_empty_text():
    assert parse_stock_lines("  \n \n") == []

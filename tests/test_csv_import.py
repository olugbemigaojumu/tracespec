import pytest

from tracespec.importers import ImportFailed, load_requirements


def test_comma_delimited(write_csv):
    path = write_csv("id,title,description\nR1,Lamp,Switch the lamp on\n")

    assert load_requirements(path).requirements[0].description == "Switch the lamp on"


def test_semicolon_delimited_keeps_units(write_csv):
    path = write_csv("id;title;description\r\nR1;Cold start;Operate at -40 °C, min.\r\n")

    requirement = load_requirements(path).requirements[0]

    assert requirement.description == "Operate at -40 °C, min."


def test_byte_order_mark_is_removed(write_csv):
    path = write_csv("id,title,description\nR1,T,D\n".encode("utf-8-sig"))

    assert load_requirements(path).requirements[0].id == "R1"


def test_quoted_multi_line_text(write_csv):
    path = write_csv('id,title,description\nR1,T,"First line\nSecond, line"\n')

    requirement = load_requirements(path).requirements[0]

    assert requirement.description == "First line\nSecond, line"


def test_wrong_encoding_explains_how_to_save(write_csv):
    path = write_csv("id,title,description\nR1,T,-40 °C\n".encode("cp1252"))

    with pytest.raises(ImportFailed, match="CSV UTF-8"):
        load_requirements(path)


def test_unterminated_quote_does_not_swallow_rows(write_csv):
    path = write_csv('id,title,description\nR1,T,"Open quote\nR2,T,D\n')

    with pytest.raises(ImportFailed, match="not valid CSV"):
        load_requirements(path)


def test_empty_file(write_csv):
    with pytest.raises(ImportFailed, match="is empty"):
        load_requirements(write_csv(""))

import pytest

from ppt2video.script_parser import parse_script, validate_counts


def test_basic_split():
    text = "슬라이드 1 대본.\n---\n슬라이드 2 대본.\n여러 줄."
    assert parse_script(text) == ["슬라이드 1 대본.", "슬라이드 2 대본.\n여러 줄."]


def test_empty_block_is_silent_hold():
    text = "첫 슬라이드.\n---\n\n---\n셋째."
    blocks = parse_script(text)
    assert blocks == ["첫 슬라이드.", "", "셋째."]


def test_separator_only_on_full_line():
    # 본문 중 '---'가 들어가도 한 줄 전체가 아니면 구분자로 보지 않음
    text = "a --- b\n---\n다음"
    assert parse_script(text) == ["a --- b", "다음"]


def test_custom_separator():
    text = "one\nNEWSLIDE\ntwo"
    assert parse_script(text, sep="NEWSLIDE") == ["one", "two"]


def test_validate_counts_match():
    validate_counts(2, ["a", "b"])  # 예외 없음


def test_validate_counts_too_few():
    with pytest.raises(ValueError, match="누락"):
        validate_counts(3, ["a", "b"])


def test_validate_counts_too_many():
    with pytest.raises(ValueError, match="많"):
        validate_counts(2, ["a", "b", "c"])

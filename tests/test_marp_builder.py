from pathlib import Path

import pytest

from ppt2video.marp_builder import build_marp


def test_frontmatter_and_slide_count():
    md = build_marp([Path("a.png"), Path("b.png")], ["노트1", "노트2"])
    assert md.startswith("---\nmarp: true\n---")
    # 슬라이드 구분자 '---'가 frontmatter 포함 정확히 등장
    assert md.count("\n---\n") == 2  # frontmatter 닫기 1 + 슬라이드 사이 1


def test_notes_become_html_comment():
    md = build_marp([Path("a.png")], ["안녕하세요"])
    assert "<!--\n안녕하세요\n-->" in md
    assert "bg fit" in md


def test_empty_note_has_no_comment():
    md = build_marp([Path("a.png")], [""])
    assert "<!--" not in md


def test_comment_terminator_is_escaped():
    md = build_marp([Path("a.png")], ["화살표 --> 주의"])
    assert "-->" not in md.split("<!--")[1].split("\n-->")[0]


def test_image_path_is_absolute():
    md = build_marp([Path("a.png")], ["n"])
    assert str(Path("a.png").resolve()) in md


def test_mismatch_raises():
    with pytest.raises(ValueError):
        build_marp([Path("a.png")], ["n1", "n2"])

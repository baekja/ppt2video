"""슬라이드 이미지 + 대본 → deck2video가 먹는 Marp markdown 생성."""

from __future__ import annotations

from pathlib import Path


def build_marp(image_paths: list[Path], notes: list[str]) -> str:
    """이미지 슬라이드와 대본 notes를 Marp markdown 문자열로 만든다.

    - 각 슬라이드는 배경 이미지(`![bg fit]`)로 원본 슬라이드를 꽉 채운다.
    - 대본은 HTML 주석(`<!-- -->`)으로 넣어 deck2video가 speaker note로 인식하게 한다.
    - 빈 대본 블록은 주석을 생략 → deck2video가 무음 hold로 처리한다.
    - 이미지 경로는 절대경로로 박아 렌더 위치에 무관하게 한다.
    """
    if len(image_paths) != len(notes):
        raise ValueError(
            f"이미지 {len(image_paths)}개 ≠ 대본 {len(notes)}개 (내부 오류)"
        )

    slides: list[str] = []
    for img, note in zip(image_paths, notes):
        block = f"![bg fit]({Path(img).resolve()})"
        if note.strip():
            # 대본 안의 '-->'가 주석을 조기 종료하지 않도록 방어
            safe = note.replace("-->", "—>")
            block += f"\n\n<!--\n{safe}\n-->"
        slides.append(block)

    body = "\n\n---\n\n".join(slides)
    return f"---\nmarp: true\n---\n\n{body}\n"

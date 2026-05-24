"""대본(script) 파싱 및 슬라이드 수 검증."""

from __future__ import annotations


def parse_script(text: str, sep: str = "---") -> list[str]:
    """구분자 줄로 대본을 슬라이드별 블록으로 나눈다.

    구분자는 '한 줄 전체가 sep과 일치'할 때만 인식한다(본문 중 '---'와 충돌 방지).
    각 블록은 앞뒤 공백이 제거된다. 빈 블록("")은 무음 hold를 의미한다.
    """
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if line.strip() == sep:
            blocks.append("\n".join(current).strip())
            current = []
        else:
            current.append(line)
    blocks.append("\n".join(current).strip())
    return blocks


def validate_counts(n_slides: int, blocks: list[str]) -> None:
    """슬라이드 수와 대본 블록 수가 일치하는지 검증. 불일치 시 ValueError."""
    n_blocks = len(blocks)
    if n_slides == n_blocks:
        return
    if n_blocks < n_slides:
        missing = list(range(n_blocks + 1, n_slides + 1))
        raise ValueError(
            f"슬라이드 {n_slides}장인데 대본 블록 {n_blocks}개 — "
            f"슬라이드 {missing} 대본 누락 추정. "
            f"구분자('{'---'}')로 블록을 더 추가하세요(빈 블록=무음)."
        )
    raise ValueError(
        f"슬라이드 {n_slides}장인데 대본 블록 {n_blocks}개 — "
        f"대본 블록이 {n_blocks - n_slides}개 많습니다. "
        f"슬라이드보다 구분자가 많지 않은지 확인하세요."
    )

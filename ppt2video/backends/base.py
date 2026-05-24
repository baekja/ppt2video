"""PPT→PDF 백엔드 인터페이스."""

from __future__ import annotations

from pathlib import Path


class PptToPdfBackend:
    name = "base"

    def __init__(self, soffice: str | None = None) -> None:
        # soffice 경로는 LibreOffice 백엔드에서만 사용
        self._soffice = soffice

    def available(self) -> bool:
        """현재 환경에서 이 백엔드를 쓸 수 있는지."""
        raise NotImplementedError

    def unavailable_hint(self) -> str:
        """사용 불가 시 사용자 안내 문구."""
        return ""

    def convert(self, pptx: Path, pdf: Path) -> None:
        """pptx → pdf 변환. 실패 시 RuntimeError."""
        raise NotImplementedError

"""Windows + Microsoft PowerPoint COM 백엔드 (win32com)."""

from __future__ import annotations

import platform
from pathlib import Path

from .base import PptToPdfBackend

# PowerPoint PpSaveAsFileType: ppSaveAsPDF = 32
_PP_SAVE_AS_PDF = 32


class WinComBackend(PptToPdfBackend):
    name = "com"

    def available(self) -> bool:
        if platform.system() != "Windows":
            return False
        try:
            import win32com.client  # noqa: F401
        except ImportError:
            return False
        return True

    def unavailable_hint(self) -> str:
        return (
            "Windows + Microsoft PowerPoint + pywin32 가 필요합니다. "
            "(pip install pywin32) 또는 --ppt-backend libreoffice"
        )

    def convert(self, pptx: Path, pdf: Path) -> None:
        import win32com.client  # type: ignore

        pptx, pdf = Path(pptx).resolve(), Path(pdf).resolve()
        pdf.parent.mkdir(parents=True, exist_ok=True)
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        try:
            pres = powerpoint.Presentations.Open(str(pptx), WithWindow=False)
            try:
                pres.SaveAs(str(pdf), _PP_SAVE_AS_PDF)
            finally:
                pres.Close()
        finally:
            powerpoint.Quit()
        if not pdf.exists():
            raise RuntimeError("PowerPoint(COM)로 PDF export 실패.")

"""크로스플랫폼 LibreOffice headless 백엔드 (PowerPoint 불필요)."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .base import PptToPdfBackend

# 플랫폼별 흔한 soffice 설치 경로 (PATH에 없을 때 탐색)
_COMMON_PATHS = {
    "Darwin": ["/Applications/LibreOffice.app/Contents/MacOS/soffice"],
    "Windows": [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ],
    "Linux": ["/usr/bin/soffice", "/usr/bin/libreoffice", "/snap/bin/libreoffice"],
}


class LibreOfficeBackend(PptToPdfBackend):
    name = "libreoffice"

    def _find_soffice(self) -> str | None:
        if self._soffice:
            return self._soffice if Path(self._soffice).exists() else None
        for cand in ("soffice", "libreoffice"):
            found = shutil.which(cand)
            if found:
                return found
        for cand in _COMMON_PATHS.get(platform.system(), []):
            if Path(cand).exists():
                return cand
        return None

    def available(self) -> bool:
        return self._find_soffice() is not None

    def unavailable_hint(self) -> str:
        return (
            "LibreOffice가 필요합니다. "
            "(macOS: brew install --cask libreoffice / "
            "Ubuntu: apt install libreoffice / Windows: choco install libreoffice) "
            "또는 --soffice 로 경로 지정."
        )

    def convert(self, pptx: Path, pdf: Path) -> None:
        soffice = self._find_soffice()
        if not soffice:
            raise RuntimeError(self.unavailable_hint())
        pptx, pdf = Path(pptx).resolve(), Path(pdf).resolve()
        outdir = pdf.parent
        outdir.mkdir(parents=True, exist_ok=True)
        # soffice는 출력 파일명을 직접 못 정함 → <입력stem>.pdf 로 생성 후 rename
        env = dict(os.environ)
        proc = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(pptx)],
            capture_output=True,
            text=True,
            env=env,
        )
        produced = outdir / (pptx.stem + ".pdf")
        if proc.returncode != 0 or not produced.exists():
            raise RuntimeError(
                "LibreOffice로 PDF 변환 실패.\n"
                f"  stderr: {proc.stderr.strip() or proc.stdout.strip()}\n"
                "  - soffice가 이미 실행 중이면 종료 후 재시도하세요."
            )
        if produced != pdf:
            produced.replace(pdf)

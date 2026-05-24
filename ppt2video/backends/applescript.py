"""macOS + Microsoft PowerPoint AppleScript 백엔드."""

from __future__ import annotations

import platform
import subprocess
from pathlib import Path

from .base import PptToPdfBackend

_POWERPOINT_APP = Path("/Applications/Microsoft PowerPoint.app")

# pptx를 열어 PDF로 export. POSIX 경로를 HFS 경로로 변환해 save 명령에 넘긴다.
_APPLESCRIPT = """
on run argv
    set inPath to item 1 of argv
    set outPath to item 2 of argv
    set inAlias to POSIX file inPath
    set outHFS to (POSIX file outPath) as text
    tell application "Microsoft PowerPoint"
        activate
        open inAlias
        set pres to active presentation
        save pres in outHFS as save as PDF
        close pres saving no
    end tell
end run
"""


class AppleScriptBackend(PptToPdfBackend):
    name = "applescript"

    def available(self) -> bool:
        return platform.system() == "Darwin" and _POWERPOINT_APP.exists()

    def unavailable_hint(self) -> str:
        return "macOS + Microsoft PowerPoint가 필요합니다. (대안: --ppt-backend libreoffice)"

    def convert(self, pptx: Path, pdf: Path) -> None:
        pptx, pdf = Path(pptx).resolve(), Path(pdf).resolve()
        proc = subprocess.run(
            ["osascript", "-e", _APPLESCRIPT, str(pptx), str(pdf)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0 or not pdf.exists():
            raise RuntimeError(
                "PowerPoint(AppleScript)로 PDF export 실패.\n"
                f"  stderr: {proc.stderr.strip()}\n"
                "  - 최초 실행 시 macOS '자동화' 권한을 허용해야 합니다.\n"
                "  - 대안: --ppt-backend libreoffice"
            )

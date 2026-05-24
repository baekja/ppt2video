"""PPTX → PDF (PowerPoint AppleScript) → 슬라이드별 PNG (PyMuPDF)."""

from __future__ import annotations

import subprocess
from pathlib import Path

# PowerPoint AppleScript: pptx를 열어 PDF로 export.
# ppSaveAsPDF = 32. POSIX 경로를 HFS 경로로 변환해 save 명령에 넘긴다.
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


def export_pptx_to_pdf(pptx: Path, pdf: Path) -> None:
    """PowerPoint를 AppleScript로 구동해 pptx → pdf export (macOS 전용)."""
    pptx = Path(pptx).resolve()
    pdf = Path(pdf).resolve()
    if not pptx.exists():
        raise FileNotFoundError(f"PPT 파일을 찾을 수 없음: {pptx}")
    proc = subprocess.run(
        ["osascript", "-e", _APPLESCRIPT, str(pptx), str(pdf)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not pdf.exists():
        raise RuntimeError(
            "PowerPoint로 PDF export 실패.\n"
            f"  stderr: {proc.stderr.strip()}\n"
            "  - Microsoft PowerPoint가 설치/실행 가능해야 합니다.\n"
            "  - 대안: LibreOffice 설치 후 "
            "`soffice --headless --convert-to pdf` 사용을 고려하세요."
        )


def pdf_to_pngs(pdf: Path, out_dir: Path, dpi: int = 150) -> list[Path]:
    """PDF를 페이지별 PNG로 렌더. 슬라이드 순서대로 경로 리스트 반환."""
    import fitz  # PyMuPDF (지연 import)

    pdf = Path(pdf).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)

    paths: list[Path] = []
    doc = fitz.open(pdf)
    try:
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix)
            out = out_dir / f"slide_{i:03d}.png"
            pix.save(out)
            paths.append(out)
    finally:
        doc.close()
    return paths


def export_pptx_to_images(pptx: Path, work_dir: Path, dpi: int = 150) -> list[Path]:
    """pptx → (PDF 경유) → 슬라이드별 PNG 리스트."""
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    pdf = work_dir / "deck.pdf"
    export_pptx_to_pdf(pptx, pdf)
    return pdf_to_pngs(pdf, work_dir, dpi=dpi)

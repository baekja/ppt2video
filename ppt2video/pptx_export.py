"""PPTX → PDF (플랫폼별 백엔드) → 슬라이드별 PNG (PyMuPDF)."""

from __future__ import annotations

from pathlib import Path

from .backends import select_backend


def export_pptx_to_pdf(
    pptx: Path, pdf: Path, backend: str = "auto", soffice: str | None = None
) -> str:
    """pptx → pdf 변환. 선택된 백엔드 이름을 반환."""
    pptx = Path(pptx).resolve()
    pdf = Path(pdf).resolve()
    if not pptx.exists():
        raise FileNotFoundError(f"PPT 파일을 찾을 수 없음: {pptx}")
    be = select_backend(backend, soffice=soffice)
    be.convert(pptx, pdf)
    return be.name


def pdf_to_pngs(pdf: Path, out_dir: Path, dpi: int = 150) -> list[Path]:
    """PDF를 페이지별 PNG로 렌더. 슬라이드 순서대로 경로 리스트 반환. (크로스플랫폼)"""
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


def export_pptx_to_images(
    pptx: Path,
    work_dir: Path,
    dpi: int = 150,
    backend: str = "auto",
    soffice: str | None = None,
) -> tuple[list[Path], str]:
    """pptx → (PDF 경유) → 슬라이드별 PNG 리스트. (PNG 경로들, 사용된 백엔드명) 반환."""
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    pdf = work_dir / "deck.pdf"
    used = export_pptx_to_pdf(pptx, pdf, backend=backend, soffice=soffice)
    return pdf_to_pngs(pdf, work_dir, dpi=dpi), used

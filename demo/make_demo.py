"""데모용 3장짜리 PPTX 생성 (통합 스모크 테스트 입력)."""

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

OUT = Path(__file__).parent / "demo.pptx"

SLIDES = [
    ("ppt2video 데모", "PPT를 나레이션 영상으로"),
    ("작동 방식", "PPT → 이미지 → 대본 매핑 → 음성 합성 → 영상"),
    ("감사합니다", "deck2video 기반 워크플로우"),
]


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    layout = prs.slide_layouts[1]  # Title and Content
    for title, body in SLIDES:
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        tf = slide.placeholders[1].text_frame
        tf.text = body
        tf.paragraphs[0].font.size = Pt(28)
    prs.save(OUT)
    print(f"saved {OUT} ({len(SLIDES)} slides)")


if __name__ == "__main__":
    main()

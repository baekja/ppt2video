# ppt2video 설계 (2026-05-24)

## 목표
PPT(.pptx) + 발표 대본(텍스트) + 강의자 목소리 샘플 → 슬라이드를 넘기며 나레이션하는 MP4.

## 핵심 결정 (brainstorming 결과)
- **deck2video 무수정 재사용** + 앞단 어댑터만 신규 제작. TTS·클로닝·언어·MPS·합성·재생성은 deck2video가 담당.
- **대본 입력**: 별도 텍스트 파일, 한 줄 `---` 구분자로 슬라이드 매핑.
- **PPT→이미지**: PowerPoint AppleScript로 PDF export → PyMuPDF로 PNG.
- **결과물 형태**: Claude Code 스킬(`~/.claude/skills/ppt2video`) + 내부 CLI(`~/ppt2video`).
- **저장 위치**: 코드 `~/ppt2video`(독립 git 레포) / 스킬 SKILL.md / 매뉴얼은 vault. (deck2video와 동일 패턴)

## 아키텍처 / 데이터 흐름
```
deck.pptx + script.txt + voice → [어댑터]
  1. PPT→PDF (osascript: Microsoft PowerPoint, save as PDF)
  2. PDF→PNG (PyMuPDF, --dpi)
  3. 대본 파싱(--- 분할) + 슬라이드 수 1:1 검증
  4. Marp markdown 생성: 슬라이드별 ![bg fit](png) + 대본 <!-- notes -->
  5. m4a→wav(ffmpeg) → deck2video 호출(자체 venv)
     python -m deck2video gen.md --format marp --voice .. --language ko --device mps
→ deck.mp4
```

## 모듈 (`~/ppt2video/ppt2video/`)
- `script_parser.py` — `parse_script(sep)`, `validate_counts()`
- `marp_builder.py` — `build_marp(images, notes)` (notes의 `-->` 이스케이프, 절대경로)
- `pptx_export.py` — `export_pptx_to_pdf`(AppleScript), `pdf_to_pngs`(fitz), `export_pptx_to_images`
- `__main__.py` — CLI(argparse) + `doctor`, deck2video subprocess 호출

## 기본값
`--language ko`, `--device mps`, m4a 자동 wav 변환, 출력 `<pptx>.mp4`.

## 에러 처리
- PowerPoint export 실패 → 명확한 에러 + LibreOffice 대안 안내
- 슬라이드↔대본 수 불일치 → 변환 전 차단(누락 슬라이드 번호 안내)
- deck2video 실패 → exit code 전파, 중간 파일 경로 안내
- `doctor`: PowerPoint/ffmpeg/deck2video + deck2video doctor 위임

## 테스트
- 단위(pytest, 시스템 의존 0): 대본 파싱, Marp 생성, 수 검증 — PowerPoint/deck2video 미사용.
- 통합 스모크(수동): 데모 3장 PPT + 대본 + 음성 → mp4 1회.

## YAGNI (제외)
Slidev click 애니메이션 매핑, PPT 노트 직접 추출(별도 대본 파일 채택), GUI.

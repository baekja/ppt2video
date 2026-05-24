# CLAUDE.md

이 파일은 Claude Code가 `~/ppt2video` 레포에서 작업할 때의 가이드입니다.

## 이 프로젝트가 하는 일

`ppt2video`는 **PowerPoint(`.pptx`) + 발표 대본(텍스트) + 강의자 목소리 샘플**을 받아 슬라이드를 넘기며 나레이션하는 **MP4 영상**을 만든다.

음성 클로닝·TTS·영상 합성은 [`~/deck2video`](../deck2video)(Chatterbox TTS) 엔진을 **무수정으로 재사용**하고, 이 레포는 그 앞단에서 **PPT→이미지 변환 + 대본 매핑**만 담당하는 얇은 어댑터다.

```
deck.pptx + script.txt + voice → [ppt2video] → Marp markdown → [deck2video] → deck.mp4
                                   PPT→PDF→PNG    이미지+대본 notes   TTS 클로닝·합성
```

## 제작 경위 (2026-05-24)

1. "PPT+스크립트+목소리 → 슬라이드 녹화" 에이전트 구상에 대해 firecrawl로 기존 워크플로 조사
   → `ppt-master`(★19.9k, edge-tts/클라우드 클로닝, PPTX 네이티브 export), `slide-to-video`(★9, Coqui XTTS 로컬 클로닝, ffmpeg), 그리고 보유 중인 `deck2video`(Chatterbox) 발견.
2. `ppt-master`·`slide-to-video`를 실제 설치·테스트(`~/slide-video-test`). slide-to-video로 본인 음성 한국어 클로닝까지 검증(의존성 충돌 수리·MPS 적용).
3. 비교 결론: 입력 모델·로컬 클로닝·자동화가 구상에 가장 맞고 의존성이 정돈된 **deck2video를 기반**으로 결정.
4. brainstorming으로 설계 확정(대본=별도파일+`---`, PPT→이미지=PowerPoint AppleScript, 결과물=스킬+CLI) → 본 레포 구현.

## 실행

```bash
# 설치
uv venv --python 3.11 .venv && uv pip install --python .venv -e .

# 환경 점검 (PowerPoint/ffmpeg/deck2video + deck2video doctor 위임)
.venv/bin/python -m ppt2video doctor

# 변환
.venv/bin/python -m ppt2video deck.pptx script.txt \
    --voice voice.m4a --output talk.mp4
```

기본값: `--language ko`, `--device mps`. m4a 음성은 자동 wav 변환. 상세는 `README.md`.

## 아키텍처 (`ppt2video/`)

4단계 파이프라인을 `__main__.py`가 조율한다:

1. **pptx_export.py** — `export_pptx_to_pdf`(백엔드 위임) → `pdf_to_pngs`(PyMuPDF, `--dpi`) → `export_pptx_to_images`(PNG 리스트 + 사용 백엔드명 반환)
2. **backends/** — PPT→PDF 플랫폼 추상화. `select_backend(name, soffice)`가 OS+설치로 자동 결정:
   - `applescript.py`(macOS+PowerPoint), `win_com.py`(Windows+PowerPoint COM), `libreoffice.py`(크로스플랫폼 `soffice --headless`)
   - auto 우선순위: mac→applescript→libreoffice, win→com→libreoffice, linux→libreoffice
3. **script_parser.py** — `parse_script(sep)`(한 줄 `---` 분할, 빈 블록=무음) + `validate_counts`
4. **marp_builder.py** — `build_marp(images, notes)`: 슬라이드별 `![bg fit](절대경로)` + 대본 `<!-- -->` note(안의 `-->` 이스케이프)
5. **__main__.py** — argparse CLI + `doctor`. deck2video를 subprocess로 호출(무수정).

**경로 분리**: deck2video 위치 = `--deck2video-dir` > `DECK2VIDEO_DIR` env > `~/deck2video`(`resolve_deck2video_dir`). venv python은 OS별 자동 탐색(`find_deck2video_python`: posix `bin/python`, Windows `Scripts/python.exe`). device 기본 `auto`. Chatterbox/torch는 deck2video venv에 설치(검증 조합은 `~/deck2video/requirements-lock.txt`).

## 규칙·관례

- **deck2video는 무수정**. 기능 추가가 필요하면 어댑터 쪽에서 해결하거나 deck2video에 별도 PR.
- 모든 경로는 `pathlib.Path`. Marp의 이미지 경로는 절대경로로 박는다.
- 슬라이드↔대본 수 검증은 deck2video 호출 **전에** 한다(가장 흔한 실수 차단).
- 음성 m4a 등은 ffmpeg로 24kHz mono wav 변환 후 전달.
- macOS + PowerPoint 전제(AppleScript). 최초 실행 시 자동화 권한 허용 필요.

## 테스트

```bash
.venv/bin/python -m pytest        # 단위 13개: 파싱·Marp 생성·검증 (시스템 의존 0)
.venv/bin/python demo/make_demo.py  # 데모 3장 PPT 생성
```

통합 스모크(수동): `demo/demo.pptx` + `demo/demo_script.txt` + 음성 샘플 → mp4. 2026-05-24 검증 완료(19.3초 1920×1080, MPS, 본인 목소리 한국어).

## 관련 위치

- 엔진: `~/deck2video` (Chatterbox TTS, 무수정 재사용)
- 스킬: `~/.claude/skills/ppt2video/SKILL.md`
- 매뉴얼 노트: Obsidian vault `600-DevProjects/Claude-Code-Skills/ppt2video.md`
- 설계 문서: `docs/plans/2026-05-24-ppt2video-design.md`
- 비교 시연 산출물(임시): `~/slide-video-test/`

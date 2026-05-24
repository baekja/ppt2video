# ppt2video

**PowerPoint(`.pptx`) + 대본(텍스트) + 목소리 샘플**을 받아 슬라이드를 넘기며 나레이션하는 **MP4 영상**을 만듭니다.

음성 합성·클로닝·영상 합성은 [deck2video](https://github.com/)(Chatterbox TTS) 엔진을 **무수정으로 재사용**하고, ppt2video는 그 앞단에서 **PPT→이미지 변환 + 대본 매핑**만 담당하는 얇은 어댑터입니다.

```
deck.pptx ─┐
script.txt ─┼─▶ [ppt2video 어댑터] ─▶ Marp markdown ─▶ [deck2video] ─▶ deck.mp4
voice.m4a ─┘     PPT→PDF→PNG              (이미지+대본 notes)   TTS 클로닝·합성
```

---

## 요구사항

| 도구 | 용도 | 비고 |
|------|------|------|
| **macOS + Microsoft PowerPoint** | PPT→PDF export | AppleScript 자동화 (최초 1회 자동화 권한 허용 필요) |
| **Python 3.11** | 어댑터 실행 | `python-pptx`, `pymupdf` |
| **ffmpeg** | 음성 변환·영상 합성 | `brew install ffmpeg` |
| **[deck2video](~/deck2video)** | TTS 클로닝·렌더·합성 | `~/deck2video`에 자체 venv로 설치돼 있어야 함 |

> ppt2video는 `~/deck2video/.venv`의 Python으로 deck2video를 호출합니다. deck2video가 먼저 설치돼 있어야 합니다(`marp-cli`, Chatterbox 모델 포함).

---

## 설치

```bash
cd ~/ppt2video
uv venv --python 3.11 .venv
uv pip install --python .venv -e .
```

설치 확인:

```bash
.venv/bin/python -m ppt2video doctor
```

`doctor`는 PowerPoint·ffmpeg·deck2video 가용성을 점검하고, deck2video의 자체 `doctor`(marp/slidev/GPU/모델 캐시)까지 위임 실행합니다. 모든 항목이 ✓면 준비 완료입니다.

---

## 사용법

```bash
.venv/bin/python -m ppt2video <deck.pptx> <script.txt> [옵션]
```

### 빠른 예시

```bash
# 기본 (한국어, MPS, 음성 클로닝)
.venv/bin/python -m ppt2video deck.pptx script.txt \
    --voice ~/Downloads/my_voice.m4a --output talk.mp4

# 중간 파일 보존(디버깅) + 해상도 상향
.venv/bin/python -m ppt2video deck.pptx script.txt \
    --voice my_voice.wav --temp-dir ./build --dpi 200

# 음성 없이 기본 목소리로 빠른 확인
.venv/bin/python -m ppt2video deck.pptx script.txt
```

### 대본 파일 형식 (`script.txt`)

슬라이드를 **구분자 줄**(`---`, 한 줄 전체)로 나눕니다. 블록 1개 = 슬라이드 1장(순서대로).

```
첫 번째 슬라이드 나레이션입니다. 여러 문장 가능합니다.
---
두 번째 슬라이드.
줄바꿈도 한 슬라이드 안에서는 그대로 이어집니다.
---

(위처럼 빈 블록이면 그 슬라이드는 무음으로 잠시 멈춤)
```

- **슬라이드 수 ≠ 대본 블록 수**면 실행 전에 어느 슬라이드 대본이 누락됐는지 알려주고 중단합니다.
- 본문 중간의 `---`(한 줄 전체가 아닌 경우)는 구분자로 보지 않습니다.
- 구분자를 바꾸려면 `--slide-sep NEWSLIDE`처럼 지정합니다.

### 옵션

| 옵션 | 기본값 | 설명 |
|------|--------|------|
| `--voice PATH` | 없음(기본 음성) | 음성 클로닝 샘플. `.m4a` 등은 자동으로 24kHz mono `.wav` 변환. 5~30초 깨끗한 음성 권장 |
| `--output PATH` | `<pptx이름>.mp4` | 출력 MP4 경로 |
| `--language CODE` | `ko` | TTS 언어(BCP-47). `en`, `ja`, `zh` 등 |
| `--device DEV` | `mps` | `auto`/`cpu`/`cuda`/`mps` |
| `--slide-sep STR` | `---` | 대본 슬라이드 구분자 |
| `--dpi N` | `150` | 슬라이드 PNG 렌더 해상도 |
| `--temp-dir DIR` | 임시폴더 | 중간 파일 위치(지정 시 자동 보존) |
| `--keep-temp` | off | 임시폴더 사용 시에도 중간 파일 보존 |

### doctor

```bash
.venv/bin/python -m ppt2video doctor
```

---

## 동작 원리 (4단계)

1. **PPT → 이미지** — PowerPoint를 AppleScript로 구동해 `.pptx`를 PDF로 export한 뒤, PyMuPDF로 슬라이드별 PNG로 렌더(`--dpi`).
2. **대본 파싱·검증** — `script.txt`를 구분자로 나누고 슬라이드 수와 1:1 일치하는지 확인.
3. **Marp markdown 생성** — 슬라이드별 `![bg fit](png)` 배경 + 대본을 `<!-- -->` speaker note로 묶어 deck2video가 먹는 형식(`gen.md`)으로 변환.
4. **deck2video 호출** — `~/deck2video`의 venv로 `python -m deck2video gen.md --format marp ...` 실행 → Chatterbox로 슬라이드별 음성 합성(클로닝) → ffmpeg로 최종 MP4 합성.

음성 클로닝·언어·디바이스(MPS)·무음 hold·음성 모델 관리는 모두 deck2video가 담당합니다. ppt2video는 입력 변환만 책임집니다.

---

## 트러블슈팅

- **PowerPoint PDF export 실패 / 권한 팝업**: 최초 실행 시 macOS가 "PowerPoint 제어" 자동화 권한을 묻습니다. 허용하세요. (시스템 설정 → 개인정보 보호 및 보안 → 자동화)
- **`deck2video venv 없음`**: `~/deck2video`가 설치돼 있고 `~/deck2video/.venv/bin/python`이 존재해야 합니다.
- **슬라이드/대본 수 불일치**: 에러 메시지가 가리키는 슬라이드의 대본 블록을 추가/삭제하세요(빈 블록=무음).
- **한국어 첫 실행이 느림**: Chatterbox 다국어 모델을 처음 한 번 내려받습니다. 이후엔 캐시됩니다.
- **MPS가 느리거나 OOM**: deck2video가 자동으로 CPU fallback합니다. `--device cpu`로 강제할 수도 있습니다.
- **중간 결과만 다시 합성**: `--temp-dir`로 보존한 뒤 deck2video의 `--reassemble`/`--redo-slides`를 직접 활용할 수 있습니다.

---

## 개발

```bash
.venv/bin/python -m pytest        # 단위 테스트(파싱·Marp 생성·검증)
.venv/bin/python demo/make_demo.py  # 데모 3장 PPT 생성
```

테스트는 PowerPoint·deck2video 없이도 돌도록 변환 로직만 검증합니다(시스템 의존 0).

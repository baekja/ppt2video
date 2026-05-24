# ppt2video

**PowerPoint(`.pptx`) + 대본(텍스트) + 목소리 샘플**을 받아 슬라이드를 넘기며 나레이션하는 **MP4 영상**을 만듭니다.

음성 합성·클로닝·영상 합성은 [deck2video](https://github.com/)(Chatterbox TTS) 엔진을 **무수정으로 재사용**하고, ppt2video는 그 앞단에서 **PPT→이미지 변환 + 대본 매핑**만 담당하는 얇은 어댑터입니다.

```
deck.pptx ─┐
script.txt ─┼─▶ [ppt2video 어댑터] ─▶ Marp markdown ─▶ [deck2video] ─▶ deck.mp4
voice.m4a ─┘     PPT→PDF→PNG              (이미지+대본 notes)   TTS 클로닝·합성
```

지원 OS: **macOS · Windows · Linux** (PPT→이미지 백엔드가 플랫폼별로 자동 선택됩니다).

---

## 요구사항

| 도구 | 용도 | 비고 |
|------|------|------|
| **Python 3.11+** | 어댑터 실행 | `python-pptx`, `pymupdf` |
| **ffmpeg** | 음성 변환·영상 합성 | macOS `brew` / Ubuntu `apt` / Windows `choco` |
| **PPT→PDF 백엔드** (하나) | 슬라이드 이미지화 | 아래 표 참조 |
| **[deck2video](~/deck2video)** | TTS 클로닝·렌더·합성 | 자체 venv로 설치돼 있어야 함 |

### PPT→PDF 백엔드 (OS별 자동 선택)

| 백엔드 | OS | 필요 조건 |
|--------|-----|-----------|
| `applescript` | macOS | Microsoft PowerPoint (자동화 권한) |
| `com` | Windows | Microsoft PowerPoint + `pywin32` |
| `libreoffice` | mac/Win/Linux 공통 | LibreOffice (PowerPoint 불필요, 무료) |

`--ppt-backend auto`(기본)는 OS와 설치 상태로 자동 결정합니다: macOS→PowerPoint, Windows→PowerPoint(COM), 없으면 어디서든 LibreOffice로 폴백.

---

## 설치 (OS별)

### 공통
```bash
cd ppt2video
python -m venv .venv         # 또는 uv venv --python 3.11 .venv
.venv/bin/pip install -e .   # Windows: .venv\Scripts\pip install -e .
```

### macOS
```bash
brew install ffmpeg
# PowerPoint가 있으면 그대로, 없으면: brew install --cask libreoffice
```

### Linux (서버/헤드리스)
```bash
sudo apt install ffmpeg libreoffice fonts-noto-cjk   # 한글 폰트 필수
```

### Windows
```powershell
choco install ffmpeg libreoffice   # 또는 PowerPoint 사용 시 COM 백엔드
pip install -e ".[windows]"        # PowerPoint COM용 pywin32
```

> **deck2video**가 먼저 설치돼 있어야 합니다. 위치는 `--deck2video-dir` 또는 `DECK2VIDEO_DIR` 환경변수로 지정하거나, 기본값 `~/deck2video`를 사용합니다.

설치 확인:
```bash
.venv/bin/python -m ppt2video doctor
```
`doctor`는 PPT 백엔드 가용성·ffmpeg·deck2video를 점검하고, deck2video의 자체 `doctor`(marp/GPU/모델 캐시)까지 위임 실행합니다.

---

## 사용법

```bash
.venv/bin/python -m ppt2video <deck.pptx> <script.txt> [옵션]
```

### 빠른 예시
```bash
# 기본 (한국어, device auto, 음성 클로닝)
.venv/bin/python -m ppt2video deck.pptx script.txt \
    --voice ~/Downloads/my_voice.m4a --output talk.mp4

# LibreOffice 백엔드 강제(서버/Windows) + deck2video 위치 지정
.venv/bin/python -m ppt2video deck.pptx script.txt \
    --ppt-backend libreoffice --deck2video-dir /opt/deck2video --voice my.wav

# 음성 없이 기본 목소리로 빠른 확인
.venv/bin/python -m ppt2video deck.pptx script.txt
```

### 대본 파일 형식 (`script.txt`)
슬라이드를 **구분자 줄**(`---`, 한 줄 전체)로 나눕니다. 블록 1개 = 슬라이드 1장(순서대로).
```
첫 번째 슬라이드 나레이션입니다. 여러 문장 가능합니다.
---
두 번째 슬라이드.
---

(위처럼 빈 블록이면 그 슬라이드는 무음으로 잠시 멈춤)
```
- **슬라이드 수 ≠ 대본 블록 수**면 실행 전에 누락 슬라이드를 알려주고 중단합니다.
- 본문 중간의 `---`(한 줄 전체가 아닌 경우)는 구분자로 보지 않습니다.
- 구분자 변경: `--slide-sep NEWSLIDE`.

### 옵션

| 옵션 | 기본값 | 설명 |
|------|--------|------|
| `--voice PATH` | 없음(기본 음성) | 음성 클로닝 샘플. `.m4a` 등은 자동 24kHz mono `.wav` 변환. 5~30초 권장 |
| `--output PATH` | `<pptx이름>.mp4` | 출력 MP4 |
| `--language CODE` | `ko` | TTS 언어(BCP-47). `en`, `ja`, `zh` 등 |
| `--device DEV` | `auto` | `auto`(CUDA→MPS→CPU 자동)/`cpu`/`cuda`/`mps` |
| `--ppt-backend B` | `auto` | `auto`/`applescript`/`com`/`libreoffice` |
| `--soffice PATH` | 자동 탐지 | LibreOffice 실행파일 경로(미탐지 시) |
| `--deck2video-dir D` | `$DECK2VIDEO_DIR` 또는 `~/deck2video` | deck2video 위치 |
| `--slide-sep STR` | `---` | 대본 슬라이드 구분자 |
| `--dpi N` | `150` | 슬라이드 PNG 렌더 해상도 |
| `--temp-dir DIR` | 임시폴더 | 중간 파일 위치(지정 시 자동 보존) |
| `--keep-temp` | off | 중간 파일 보존 |

---

## 동작 원리 (4단계)

1. **PPT → 이미지** — 플랫폼 백엔드(PowerPoint AppleScript/COM 또는 LibreOffice)로 PDF export → PyMuPDF로 슬라이드별 PNG(`--dpi`).
2. **대본 파싱·검증** — 구분자로 나누고 슬라이드 수와 1:1 일치 확인.
3. **Marp markdown 생성** — 슬라이드별 `![bg fit](png)` + 대본을 `<!-- -->` note로 묶어 `gen.md` 생성.
4. **deck2video 호출** — deck2video venv로 `python -m deck2video gen.md --format marp ...` → Chatterbox 음성 합성(클로닝) → ffmpeg로 MP4 합성.

음성 클로닝·언어·device·무음 hold·모델 관리는 deck2video가 담당. ppt2video는 입력 변환만 책임집니다.

---

## 크로스플랫폼 주의

| 영역 | 메모 |
|------|------|
| PPT→이미지 | PowerPoint 없으면 LibreOffice로 자동 폴백. 서버/Linux는 LibreOffice 고정 |
| device | `auto` 권장. MPS는 macOS, CUDA는 NVIDIA, 그 외 CPU |
| 한글 폰트 | **Linux 헤드리스는 `fonts-noto-cjk` 등 수동 설치 필요**(미설치 시 슬라이드 한글 깨짐) |
| 경로 | deck2video 위치는 `DECK2VIDEO_DIR`로 분리. venv python은 OS별 자동 탐색 |
| torch | deck2video 쪽에서 OS/GPU에 맞게 설치. `requirements-lock.txt`로 검증 조합 고정 |

---

## 트러블슈팅

- **PowerPoint PDF export 실패 / 권한 팝업(mac)**: 최초 실행 시 macOS 자동화 권한 허용(시스템 설정 → 개인정보 보호 및 보안 → 자동화). 또는 `--ppt-backend libreoffice`.
- **`사용 가능한 백엔드가 없음`**: PowerPoint(mac/win) 또는 LibreOffice를 설치하거나 `--soffice`로 경로 지정.
- **`deck2video venv 없음`**: `--deck2video-dir`/`DECK2VIDEO_DIR`로 위치 지정.
- **슬라이드/대본 수 불일치**: 에러가 가리키는 슬라이드의 대본 블록 추가/삭제(빈 블록=무음).
- **Linux에서 한글 깨짐**: `fonts-noto-cjk` 설치 후 재시도.
- **한국어 첫 실행이 느림**: Chatterbox 다국어 모델 최초 다운로드. 이후 캐시.

---

## 개발

```bash
.venv/bin/python -m pytest          # 단위 테스트(파싱·Marp·검증·백엔드 선택), 시스템 의존 0
.venv/bin/python demo/make_demo.py  # 데모 3장 PPT 생성
```

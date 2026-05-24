# SaaS / 웹 서비스 로드맵 (단계 3, 선택)

ppt2video + deck2video를 웹 서비스로 제공할 때의 아키텍처와 고려사항. 단계 1(크로스플랫폼)·단계 2(GitHub 공개) 이후의 선택적 확장.

## 아키텍처

```
[웹 UI] 업로드: PPT + 대본 + 음성샘플
   │  (FastAPI)
   ▼
[작업 큐] Celery/RQ + Redis  ──▶  [GPU 워커] deck2video (Chatterbox)
   │                                   │  PPT→PDF: LibreOffice headless (GUI 불가)
   ▼                                   ▼
[객체 스토리지] S3/GCS  ◀────────  mp4 결과 업로드
   │
   ▼
[다운로드 / 상태 폴링]
```

## 핵심 고려사항

### PPT→이미지 (서버)
- 서버엔 GUI PowerPoint가 없으므로 **LibreOffice headless 백엔드 고정**(`--ppt-backend libreoffice`). 단계 1a에서 만든 백엔드를 그대로 사용.
- 컨테이너에 **한글 폰트 사전 설치** 필수(`fonts-noto-cjk` 등). 미설치 시 슬라이드 한글이 깨짐.

### GPU / 비용
- Chatterbox TTS는 GPU 권장(CUDA 워커). CPU fallback 가능하나 느림.
- 잡당 수십 초~수 분 → **비동기 큐 필수**, 동시성 제한, 잡당 과금 모델.
- 콜드스타트: 모델 로드(수 초~수십 초)를 워커 상주로 분산.

### 보안 / 윤리 (음성 클로닝)
- **본인 음성 동의·인증 필수** — 타인 사칭 방지. 업로드 음성 출처 확인 절차.
- 업로드 자료(PPT·음성·영상) 보존 정책 + 일정 시간 후 자동 삭제.
- 콘텐츠 검열(딥페이크 악용 방지), 워터마크 고려.

### 규모 가드
- deck2video `--max-slides`(기본 500), 파일 크기 상한, 잡 타임아웃.

## 컨테이너화 (단계 1.5로 앞당길 수도)
- `Dockerfile`: python:3.11 + ffmpeg + libreoffice + fonts-noto-cjk + node(marp-cli) + torch(CUDA/CPU) + deck2video + ppt2video.
- GPU 이미지(CUDA base)와 CPU 이미지 분리. MPS는 컨테이너 불가(macOS 네이티브만).
- 이미지 하나로 "PowerPoint·Node·torch·폰트" 설치 복잡성을 캡슐화 → 온프레미스 배포에도 유용.

## 단계별 우선순위
1. 컨테이너(LibreOffice 백엔드)로 헤드리스 1잡 재현 → 2. FastAPI 단일 동기 엔드포인트 → 3. 큐+GPU 워커 → 4. 인증·과금·정책.

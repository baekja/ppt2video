"""ppt2video CLI — PPT + 대본 + 목소리 → 나레이션 영상.

흐름: PPT→PDF→PNG (PowerPoint/PyMuPDF) → 대본 파싱·검증 → Marp 생성
      → deck2video(자체 venv)로 render→Chatterbox TTS 클로닝→ffmpeg 합성.
deck2video는 무수정으로 subprocess 호출한다.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import __version__
from .marp_builder import build_marp
from .pptx_export import export_pptx_to_images
from .script_parser import parse_script, validate_counts

DECK2VIDEO_DIR = Path.home() / "deck2video"
DECK2VIDEO_PY = DECK2VIDEO_DIR / ".venv" / "bin" / "python"


def _ensure_voice_wav(voice: str | None, work_dir: Path) -> str | None:
    """음성 샘플이 wav가 아니면(m4a 등) ffmpeg로 24kHz mono wav 변환."""
    if not voice:
        return None
    src = Path(voice).expanduser().resolve()
    if not src.exists():
        sys.exit(f"[ppt2video] 음성 파일을 찾을 수 없음: {src}")
    if src.suffix.lower() == ".wav":
        return str(src)
    out = work_dir / "voice.wav"
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", str(src), "-ar", "24000", "-ac", "1", str(out)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.exit(f"[ppt2video] 음성 wav 변환 실패:\n{proc.stderr.strip()}")
    print(f"[ppt2video] 음성 변환: {src.name} → voice.wav (24kHz mono)")
    return str(out)


def _run_doctor() -> int:
    print("ppt2video doctor — 환경 점검\n")
    ok = True
    # PowerPoint
    pp = Path("/Applications/Microsoft PowerPoint.app")
    print(f"  {'✓' if pp.exists() else '✗'}  PowerPoint        {'설치됨' if pp.exists() else '없음 (PPT→PDF 불가)'}")
    ok &= pp.exists()
    # ffmpeg
    has_ffmpeg = shutil.which("ffmpeg") is not None
    print(f"  {'✓' if has_ffmpeg else '✗'}  ffmpeg            {'있음' if has_ffmpeg else '없음'}")
    ok &= has_ffmpeg
    # deck2video venv
    print(f"  {'✓' if DECK2VIDEO_PY.exists() else '✗'}  deck2video        {DECK2VIDEO_PY if DECK2VIDEO_PY.exists() else '없음'}")
    ok &= DECK2VIDEO_PY.exists()
    # deck2video 자체 doctor 위임
    if DECK2VIDEO_PY.exists():
        print("\n  --- deck2video doctor ---")
        subprocess.run([str(DECK2VIDEO_PY), "-m", "deck2video", "doctor"], cwd=str(DECK2VIDEO_DIR))
    return 0 if ok else 1


def build_argparser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="ppt2video",
        description="PPT + 대본 + 목소리 → deck2video 기반 나레이션 영상",
    )
    ap.add_argument("pptx", help="입력 .pptx 파일")
    ap.add_argument("script", help="대본 텍스트 파일(슬라이드는 구분자로 분리)")
    ap.add_argument("--voice", help="음성 클로닝용 샘플(.wav/.m4a 등)")
    ap.add_argument("--output", help="출력 mp4 경로(기본: PPT 옆 <이름>.mp4)")
    ap.add_argument("--language", default="ko", help="TTS 언어 코드(기본: ko)")
    ap.add_argument("--device", default="mps", choices=["auto", "cpu", "cuda", "mps"],
                    help="연산 장치(기본: mps)")
    ap.add_argument("--slide-sep", default="---", help="대본 슬라이드 구분자(기본: ---)")
    ap.add_argument("--dpi", type=int, default=150, help="슬라이드 PNG 해상도 DPI(기본: 150)")
    ap.add_argument("--keep-temp", action="store_true", help="중간 파일 보존")
    ap.add_argument("--temp-dir", help="중간 파일 디렉토리(미지정 시 임시폴더)")
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "doctor":
        return _run_doctor()

    args = build_argparser().parse_args(argv)

    if not DECK2VIDEO_PY.exists():
        sys.exit(f"[ppt2video] deck2video venv 없음: {DECK2VIDEO_PY}\n  ~/deck2video 설치를 확인하세요.")

    pptx = Path(args.pptx).expanduser().resolve()
    script_path = Path(args.script).expanduser().resolve()
    if not script_path.exists():
        sys.exit(f"[ppt2video] 대본 파일을 찾을 수 없음: {script_path}")

    output = Path(args.output).expanduser().resolve() if args.output else pptx.with_suffix(".mp4")

    # 작업 디렉토리
    if args.temp_dir:
        work = Path(args.temp_dir).expanduser().resolve()
        work.mkdir(parents=True, exist_ok=True)
        cleanup = False
    else:
        work = Path(tempfile.mkdtemp(prefix="ppt2video_"))
        cleanup = not args.keep_temp

    try:
        # 1-2. PPT → PNG
        print(f"[ppt2video] 1/4 PPT → 슬라이드 이미지 (DPI {args.dpi}) ...")
        images = export_pptx_to_images(pptx, work, dpi=args.dpi)
        print(f"           슬라이드 {len(images)}장 추출")

        # 3. 대본 파싱·검증
        print("[ppt2video] 2/4 대본 파싱·검증 ...")
        blocks = parse_script(script_path.read_text(encoding="utf-8"), sep=args.slide_sep)
        validate_counts(len(images), blocks)
        print(f"           대본 블록 {len(blocks)}개 (슬라이드 수 일치)")

        # 4. Marp markdown 생성
        print("[ppt2video] 3/4 Marp markdown 생성 ...")
        gen_md = work / "gen.md"
        gen_md.write_text(build_marp(images, blocks), encoding="utf-8")

        # 5. 음성 준비 + deck2video 호출
        voice = _ensure_voice_wav(args.voice, work)
        print("[ppt2video] 4/4 deck2video 호출 (render → TTS 클로닝 → 합성) ...")
        cmd = [str(DECK2VIDEO_PY), "-m", "deck2video", str(gen_md),
               "--format", "marp", "--output", str(output),
               "--language", args.language, "--device", args.device,
               "--temp-dir", str(work / "d2v"), "--keep-temp"]
        if voice:
            cmd += ["--voice", voice]
        proc = subprocess.run(cmd, cwd=str(DECK2VIDEO_DIR))
        if proc.returncode != 0:
            sys.exit(f"[ppt2video] deck2video 실패 (exit {proc.returncode}). 중간 파일: {work}")

        print(f"\n[ppt2video] ✅ 완료: {output}")
        return 0
    finally:
        if cleanup and work.exists():
            shutil.rmtree(work, ignore_errors=True)
        elif work.exists():
            print(f"[ppt2video] 중간 파일 보존: {work}")


if __name__ == "__main__":
    raise SystemExit(main())

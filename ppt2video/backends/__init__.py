"""PPT → PDF 변환 백엔드 (플랫폼별 추상화).

- applescript : macOS + Microsoft PowerPoint (AppleScript)
- com         : Windows + Microsoft PowerPoint (win32com)
- libreoffice : 크로스플랫폼 (soffice --headless), PowerPoint 불필요
"""

from __future__ import annotations

import platform

from .base import PptToPdfBackend
from .applescript import AppleScriptBackend
from .libreoffice import LibreOfficeBackend
from .win_com import WinComBackend

_REGISTRY = {
    "applescript": AppleScriptBackend,
    "libreoffice": LibreOfficeBackend,
    "com": WinComBackend,
}


def available_backends() -> dict[str, bool]:
    """백엔드 이름 → 현재 환경 사용 가능 여부."""
    return {name: cls().available() for name, cls in _REGISTRY.items()}


def select_backend(name: str = "auto", soffice: str | None = None) -> PptToPdfBackend:
    """백엔드 선택. name='auto'면 OS+설치 상태로 자동 결정.

    auto 우선순위:
      - macOS  : applescript(PowerPoint) → libreoffice
      - Windows: com(PowerPoint) → libreoffice
      - Linux  : libreoffice
    """
    if name != "auto":
        if name not in _REGISTRY:
            raise ValueError(f"알 수 없는 백엔드: {name} (가능: {list(_REGISTRY)})")
        be = _REGISTRY[name](soffice=soffice) if name == "libreoffice" else _REGISTRY[name]()
        if not be.available():
            raise RuntimeError(f"백엔드 '{name}'를 이 환경에서 사용할 수 없습니다. {be.unavailable_hint()}")
        return be

    system = platform.system()
    if system == "Darwin":
        order = ["applescript", "libreoffice"]
    elif system == "Windows":
        order = ["com", "libreoffice"]
    else:
        order = ["libreoffice"]

    for cand in order:
        be = _REGISTRY[cand](soffice=soffice) if cand == "libreoffice" else _REGISTRY[cand]()
        if be.available():
            return be

    raise RuntimeError(
        f"{system}에서 사용 가능한 PPT→PDF 백엔드가 없습니다. "
        "PowerPoint(mac/win) 또는 LibreOffice 설치가 필요합니다."
    )


__all__ = ["PptToPdfBackend", "select_backend", "available_backends"]

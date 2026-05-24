import pytest

from ppt2video import backends
from ppt2video.backends.libreoffice import LibreOfficeBackend


def test_registry_has_three_backends():
    avail = backends.available_backends()
    assert set(avail) == {"applescript", "libreoffice", "com"}


def test_unknown_backend_raises():
    with pytest.raises(ValueError, match="알 수 없는 백엔드"):
        backends.select_backend("nope")


def test_explicit_unavailable_backend_raises(monkeypatch):
    # com 백엔드는 비-Windows에서 사용 불가 → 명시 선택 시 명확한 에러
    monkeypatch.setattr("ppt2video.backends.win_com.platform.system", lambda: "Linux")
    with pytest.raises(RuntimeError):
        backends.select_backend("com")


def test_auto_linux_picks_libreoffice(monkeypatch):
    monkeypatch.setattr(backends.platform, "system", lambda: "Linux")
    monkeypatch.setattr(LibreOfficeBackend, "available", lambda self: True)
    be = backends.select_backend("auto")
    assert be.name == "libreoffice"


def test_auto_macos_prefers_applescript(monkeypatch):
    monkeypatch.setattr(backends.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(backends.AppleScriptBackend, "available", lambda self: True)
    be = backends.select_backend("auto")
    assert be.name == "applescript"


def test_auto_macos_falls_back_to_libreoffice(monkeypatch):
    monkeypatch.setattr(backends.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(backends.AppleScriptBackend, "available", lambda self: False)
    monkeypatch.setattr(LibreOfficeBackend, "available", lambda self: True)
    be = backends.select_backend("auto")
    assert be.name == "libreoffice"


def test_auto_none_available_raises(monkeypatch):
    monkeypatch.setattr(backends.platform, "system", lambda: "Linux")
    monkeypatch.setattr(LibreOfficeBackend, "available", lambda self: False)
    with pytest.raises(RuntimeError, match="백엔드가 없습니다"):
        backends.select_backend("auto")


def test_libreoffice_explicit_soffice_path(tmp_path):
    fake = tmp_path / "soffice"
    fake.write_text("#!/bin/sh\n")
    be = LibreOfficeBackend(soffice=str(fake))
    assert be.available() is True

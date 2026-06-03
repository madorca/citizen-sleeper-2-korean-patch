from __future__ import annotations

from pathlib import Path

from tools.diagnose_install import log_signals


def test_log_signals_detects_successful_font_loader(tmp_path: Path) -> None:
    log = tmp_path / "LogOutput.log"
    log.write_text(
        "\n".join(
            [
                "[Message:   BepInEx] BepInEx 5.4.23.5 - Citizen Sleeper 2",
                "[Message:   BepInEx] Chainloader startup complete",
                "[Info   :   BepInEx] Loading [Citizen Sleeper 2 Korean Font Loader 0.1.0]",
                "[Info   :Citizen Sleeper 2 Korean Font Loader] Created dynamic Korean TMP font from font file.",
                "[Info   :Citizen Sleeper 2 Korean Font Loader] Installed Korean TMP fallback.",
            ]
        ),
        encoding="utf-8",
    )

    signals = log_signals(log)

    assert signals["bepinex_started"] is True
    assert signals["font_loader_loaded"] is True
    assert signals["korean_font_created"] is True
    assert signals["fallback_installed"] is True


def test_log_signals_handles_missing_log(tmp_path: Path) -> None:
    signals = log_signals(tmp_path / "missing.log")

    assert signals["exists"] is False
    assert signals["fallback_installed"] is False

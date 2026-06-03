from __future__ import annotations

import json
import subprocess
import sys


def test_translation_status_reports_sample_progress() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "tools/translation_status.py",
            "--translation",
            "translations/ko/sample_patch.json",
            "--source-count",
            "10179",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    report = json.loads(result.stdout)
    assert report["translated_entries"] == 2
    assert report["known_source_entries"] == 10179
    assert report["progress_percent"] == 0.02
    assert report["duplicate_ids"] == 0

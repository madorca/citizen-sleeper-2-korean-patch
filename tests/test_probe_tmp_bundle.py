from __future__ import annotations

from tools.probe_tmp_bundle import collect_codepoints, face_name


def test_collect_codepoints_supports_tmp_tables() -> None:
    tree = {
        "m_CharacterTable": [{"m_Unicode": ord("가")}, {"m_Unicode": ord("나")}],
        "m_GlyphTable": [{"m_Index": ord("다")}],
        "m_glyphInfoList": [{"id": ord("한")}],
    }

    assert {ord("가"), ord("나"), ord("다"), ord("한")} == collect_codepoints(tree)


def test_face_name_prefers_modern_face_info() -> None:
    tree = {
        "m_FaceInfo": {
            "m_FamilyName": "Nanum Gothic",
            "m_StyleName": "Regular",
        },
        "m_fontInfo": {
            "Name": "Legacy Name",
        },
    }

    assert face_name(tree) == "Nanum Gothic Regular"

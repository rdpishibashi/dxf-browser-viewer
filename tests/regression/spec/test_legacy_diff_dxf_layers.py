"""旧形式の差分DXFは、読み替えると現行形式と同じレイヤー別件数・同じ検索索引になる（2026-12-03 ユーザー決定）。

受入条件:
- Given 旧形式（OLD_DELETED・NEW_ADDED など＋複製の OLD_ALL・NEW_ALL）の差分DXF
  When viewer を作る
  Then 同じ内容を現行5レイヤーの名前で作った DXF と、レイヤー別の件数・検索できる文字の件数が一致する
- 日本語の文字が読み替えの書き出しで化けない（R2007 以降の DXF は UTF-8。ヘッダーの $DWGCODEPAGE が ANSI_1252 でも）
- 実データ（旧コード DXF-diff-manager fa506bc の出力）でも一致することは、2026-12-03 に手作業で確認した
  （EE3273-039-06B → EE4153-039-06B: ADDED 670・DELETED 678・UNCHANGED 221・オフセット 476/384、文字 454 件）
"""
import re

from conftest import DIFF_LAYERS, make_dxf
from model.viewer_service import build_viewer

PAIRS = [  # (旧形式の名前, 現行の名前)
    ("NEW_ADDED", "ADDED"), ("OLD_DELETED", "DELETED"), ("UNCHANGED", "UNCHANGED"),
    ("NEW_UNCHANGED_OFFSET", "UNCHANGED_OFFSET_NEW"), ("OLD_UNCHANGED_OFFSET", "UNCHANGED_OFFSET_OLD"),
]
LABELS = {"NEW_ADDED": "追加ＡＢＣ", "OLD_DELETED": "削除 1kΩ", "UNCHANGED": "変更なし",
          "NEW_UNCHANGED_OFFSET": "ずれ新", "OLD_UNCHANGED_OFFSET": "ずれ旧"}


def _rows(html):
    return re.findall(r'data-layer="([A-Z_]+)" (?:disabled|checked)>.*?<span class="cnt">(\d+)</span>', html)


def test_legacy_matches_current_format_in_counts_and_search_index():
    legacy = make_dxf([old for old, _ in PAIRS] + ["OLD_ALL", "NEW_ALL"],
                      labels={**LABELS, "OLD_ALL": "複製旧", "NEW_ALL": "複製新"})
    current = make_dxf([new for _, new in PAIRS], labels={new: LABELS[old] for old, new in PAIRS})
    a, b = build_viewer(legacy, 720), build_viewer(current, 720)
    assert a.legacy_diff and not b.legacy_diff
    assert _rows(a.html) == _rows(b.html) and a.text_count == b.text_count == 5
    for old, new in PAIRS:  # 日本語・全角・記号の文字が、読み替え後も索引に残る
        assert LABELS[old] in a.html, old
    assert sorted(set(DIFF_LAYERS)) == sorted(name for name, _ in _rows(a.html))

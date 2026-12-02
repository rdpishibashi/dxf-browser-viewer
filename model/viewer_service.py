"""viewer の組み立て（モデル層。streamlit 非依存）。

アップロードされた DXF が「差分DXF」（DXF-diff-manager・DXF-visual-diff の出力）かどうかを判定し、
差分DXFなら左パネルにレイヤー一覧・表示プリセットを、そうでなければ Search・操作・ズーム感度だけを持つ
viewer の HTML を作る。通常の DXF は、レイアウト「ICADSX Layout」（図面枠・図面情報を持つペーパースペース）があれば
それを、無ければモデル空間を描く（DXF-viewer と同じ規則）。描画・Search の本体は共有の `model/dxf_preview.py`（正本は DXF-diff-manager）。
"""

import io
from dataclasses import dataclass
from typing import Optional

from ezdxf import recover

from model.dxf_preview import (
    AUTO_LAYOUT,
    PREVIEW_LAYERS,
    build_viewer_html,
    render_drawing_svg,
    render_layers_svg,
)

# 差分DXFが持つ5レイヤー（現行の出力。旧7レイヤー〈OLD_ALL など〉は対象にしない）
DIFF_LAYER_NAMES = frozenset(name for name, _label, _aci in PREVIEW_LAYERS)

MODE_DIFF = "diff"
MODE_DRAWING = "drawing"


@dataclass
class ViewerPage:
    html: str
    mode: str            # MODE_DIFF（差分DXF）／MODE_DRAWING（通常の DXF）
    text_count: int      # 検索できる文字の件数
    empty: bool          # 描画対象が無い
    has_cjk_font: bool   # 日本語フォントがあるか（無いと日本語の文字が描かれない）
    layout_name: Optional[str] = None  # 描いたペーパースペースの名前（モデル空間を描いたときは None）


def is_diff_dxf(dxf_bytes: bytes) -> bool:
    """モデル空間の図形が1つ以上あり、そのすべてが差分DXFの5レイヤーのどれかにあれば True。

    `0` などの他のレイヤーが混ざる図面・旧7レイヤー・空の図面は False（通常の DXF として元の色で表示する）。
    読めない DXF は例外をそのまま上げる。"""
    doc, _auditor = recover.read(io.BytesIO(dxf_bytes))
    layers = {entity.dxf.layer for entity in doc.modelspace()}
    return bool(layers) and layers <= DIFF_LAYER_NAMES


def build_viewer(dxf_bytes: bytes, height_px: int) -> ViewerPage:
    """DXF のバイト列から viewer の HTML を作る。読めない DXF は例外をそのまま上げる。"""
    if is_diff_dxf(dxf_bytes):
        result = render_layers_svg(dxf_bytes, collect_texts=True)
        html = build_viewer_html(result, height_px=height_px, layer_panel=True, search_panel=True)
        mode = MODE_DIFF
    else:
        # ICADSX の図面は、図面枠・図面情報を持つペーパースペースを描く（規則は共有の dxf_preview.py）
        result = render_drawing_svg(dxf_bytes, collect_texts=True, layout_name=AUTO_LAYOUT)
        html = build_viewer_html(result, height_px=height_px, layer_panel=False, search_panel=True)
        mode = MODE_DRAWING
    return ViewerPage(html=html, mode=mode, text_count=len(result.texts), empty=result.empty,
                      has_cjk_font=result.cjk_font is not None, layout_name=result.layout_name)

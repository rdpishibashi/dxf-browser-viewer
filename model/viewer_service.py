"""viewer の組み立て（モデル層。streamlit 非依存）。

アップロードされた DXF が「差分DXF」（DXF-diff-manager・DXF-visual-diff の出力）かどうかを判定し、
差分DXFなら左パネルにレイヤー一覧・表示プリセットを、そうでなければ Search・操作・ズーム感度だけを持つ
viewer の HTML を作る。旧形式の差分DXF（2026-12-01 より前の出力。`OLD_ALL`・`NEW_ALL` などを持つ）は、
現行5レイヤーの名前に読み替えてから描く（`OLD_ALL`・`NEW_ALL` は他のレイヤーの図形の複製なので捨てる）。通常の DXF は、レイアウト「ICADSX Layout」（図面枠・図面情報を持つペーパースペース）があれば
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

# 差分DXFが持つ5レイヤー（現行の出力）
DIFF_LAYER_NAMES = frozenset(name for name, _label, _aci in PREVIEW_LAYERS)

# 旧形式の差分DXF（DXF-diff-manager が 2026-12-01 より前に出した7レイヤー）のレイヤー名 → 現行5レイヤーの名前
LEGACY_LAYER_MAP = {
    "NEW_ADDED": "ADDED",
    "OLD_DELETED": "DELETED",
    "UNCHANGED": "UNCHANGED",
    "NEW_UNCHANGED_OFFSET": "UNCHANGED_OFFSET_NEW",
    "OLD_UNCHANGED_OFFSET": "UNCHANGED_OFFSET_OLD",
}
# 旧形式の `OLD_ALL`／`NEW_ALL` は他のレイヤーの図形の複製（読み替えず、図形ごと捨てる）
LEGACY_COPY_LAYERS = frozenset({"OLD_ALL", "NEW_ALL"})
LEGACY_LAYER_NAMES = frozenset(LEGACY_LAYER_MAP) | LEGACY_COPY_LAYERS

# レイヤー一覧の表示名のうち、このアプリだけ共有の `dxf_preview.PREVIEW_LAYERS` から変えるもの（2026-12-03 ユーザー指示。
# 共有ファイルは変えず、描画後に差し替える。DXF-diff-manager などの画面は「…（NEW座標）」のまま）
LAYER_LABEL_OVERRIDES = {
    "UNCHANGED_OFFSET_NEW": "オフセット一致（NEW）",
    "UNCHANGED_OFFSET_OLD": "オフセット一致（OLD）",
}

KIND_CURRENT = "current"  # 現行の差分DXF（5レイヤーの全部または一部）
KIND_LEGACY = "legacy"    # 旧形式の差分DXF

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
    legacy_diff: bool = False          # 旧形式の差分DXF（レイヤー名を読み替えて描いた）


def _classify_layers(layers: set) -> Optional[str]:
    """モデル空間の図形が載っているレイヤー名の集合から、差分DXFの種類を返す（差分DXFでなければ None）。

    現行: 空でなく、5レイヤーの部分集合。旧形式: 旧7レイヤーの部分集合で、`OLD_ALL`／`NEW_ALL` 以外のレイヤーに
    図形がある。`0` などの他のレイヤーが混ざる図面・新旧の名前が混ざる図面・複製のレイヤーだけの図面・空の図面は None。"""
    if not layers:
        return None
    if layers <= DIFF_LAYER_NAMES:
        return KIND_CURRENT
    if layers <= LEGACY_LAYER_NAMES and layers - LEGACY_COPY_LAYERS:
        return KIND_LEGACY
    return None


def _inspect(dxf_bytes: bytes):
    """DXF を1回だけ読み、(doc, 差分DXFの種類) を返す。読めない DXF は例外をそのまま上げる。"""
    doc, _auditor = recover.read(io.BytesIO(dxf_bytes))
    layers = {entity.dxf.layer for entity in doc.modelspace()}
    return doc, _classify_layers(layers)


def is_diff_dxf(dxf_bytes: bytes) -> bool:
    """差分DXF（現行の5レイヤー、または旧形式の7レイヤー）なら True。

    `0` などの他のレイヤーが混ざる図面・空の図面は False（通常の DXF として元の色で表示する）。
    読めない DXF は例外をそのまま上げる。"""
    return _inspect(dxf_bytes)[1] is not None


def _legacy_to_current_bytes(doc) -> bytes:
    """旧形式の差分DXFの doc を、現行5レイヤーの名前に読み替えた DXF のバイト列にする。

    `OLD_ALL`／`NEW_ALL` の図形は捨て、他は `LEGACY_LAYER_MAP` の名前に付け替える（色は図形が持つ値のまま。
    旧形式でも現行と同じ ACI なので見た目は変わらない）。現行5レイヤーの定義が無ければ足す。"""
    msp = doc.modelspace()
    for entity in list(msp):
        layer = entity.dxf.layer
        if layer in LEGACY_COPY_LAYERS:
            msp.delete_entity(entity)
        elif layer in LEGACY_LAYER_MAP:
            entity.dxf.layer = LEGACY_LAYER_MAP[layer]
    for name, _label, aci in PREVIEW_LAYERS:
        if name not in doc.layers:
            doc.layers.add(name, color=aci)
    buf = io.StringIO()
    doc.write(buf)
    # R2007 以降（AC1021〜）は ezdxf が UTF-8 で書き読みする（`doc.encoding` はヘッダーの $DWGCODEPAGE の値で、
    # ANSI_1252 のままのことがあり、それで符号化すると日本語が「?」になる）。それより古い版はヘッダーの符号化
    encoding = "utf-8" if doc.dxfversion >= "AC1021" else doc.encoding
    return buf.getvalue().encode(encoding, errors="replace")


def build_viewer(dxf_bytes: bytes, height_px: int) -> ViewerPage:
    """DXF のバイト列から viewer の HTML を作る。読めない DXF は例外をそのまま上げる。"""
    doc, kind = _inspect(dxf_bytes)
    if kind is not None:
        if kind == KIND_LEGACY:
            dxf_bytes = _legacy_to_current_bytes(doc)
        result = render_layers_svg(dxf_bytes, collect_texts=True)
        for layer in result.layers:
            layer.label = LAYER_LABEL_OVERRIDES.get(layer.name, layer.label)
        html = build_viewer_html(result, height_px=height_px, layer_panel=True, search_panel=True)
        mode = MODE_DIFF
    else:
        # ICADSX の図面は、図面枠・図面情報を持つペーパースペースを描く（規則は共有の dxf_preview.py）
        result = render_drawing_svg(dxf_bytes, collect_texts=True, layout_name=AUTO_LAYOUT)
        html = build_viewer_html(result, height_px=height_px, layer_panel=False, search_panel=True)
        mode = MODE_DRAWING
    return ViewerPage(html=html, mode=mode, text_count=len(result.texts), empty=result.empty,
                      has_cjk_font=result.cjk_font is not None, layout_name=result.layout_name,
                      legacy_diff=kind == KIND_LEGACY)

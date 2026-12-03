"""テストからプロジェクト直下（app.py・config.py・model/）を import できるようにし、合成 DXF の作り方を共有する。"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ezdxf

DIFF_LAYERS = ["ADDED", "DELETED", "UNCHANGED", "UNCHANGED_OFFSET_OLD", "UNCHANGED_OFFSET_NEW"]
LEGACY_LAYERS = ["OLD_DELETED", "NEW_ADDED", "UNCHANGED", "OLD_UNCHANGED_OFFSET", "NEW_UNCHANGED_OFFSET",
                 "OLD_ALL", "NEW_ALL"]
# 旧形式でオフセット補正なしで出力したもの（オフセットのレイヤーが無い）
LEGACY_NO_OFFSET_LAYERS = ["OLD_DELETED", "NEW_ADDED", "UNCHANGED", "OLD_ALL", "NEW_ALL"]


def dxf_bytes(doc) -> bytes:
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


def make_dxf(layers=None, labels=None, off=()):
    """指定のレイヤーに「線＋ラベル」を1組ずつ置いた DXF のバイト列を作る。

    layers: レイヤー名のリスト（None なら全図形をレイヤー 0 に置く）
    labels: {レイヤー名（または "0"）: 文字}。省略時は "T{番号}-{レイヤー名}"
    off: DXF 上で OFF にするレイヤー名
    """
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()
    names = list(layers) if layers else ["0"]
    for i, name in enumerate(names):
        if name != "0":
            doc.layers.add(name, color=4)
        text = (labels or {}).get(name, f"T{i}-{name}")
        msp.add_line((i * 60, 0), (i * 60 + 50, 20), dxfattribs={"layer": name})
        msp.add_text(text, height=4, dxfattribs={"insert": (i * 60, 25), "layer": name})
    for name in off:
        doc.layers.get(name).off()
    return dxf_bytes(doc)


def make_empty_dxf() -> bytes:
    return dxf_bytes(ezdxf.new("R2018"))


PAPER_LAYOUT = "ICADSX Layout"


def make_paper_layout_dxf(paper_content=True) -> bytes:
    """モデル空間に線と文字 MODEL-TEXT、ペーパースペース「ICADSX Layout」に枠の線と文字 FRAME-TEXT と、
    モデル空間を映す VIEWPORT を持つ DXF（図面枠・図面情報をペーパースペースに持つ ICADSX の図面の形）。

    paper_content=False なら、ペーパースペースの「ICADSX Layout」は作るが何も置かない（描かれるものが無いレイアウト）。"""
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()
    msp.add_line((0, 0), (100, 50))
    msp.add_text("MODEL-TEXT", height=5, dxfattribs={"insert": (10, 10)})
    paper = doc.layouts.new(PAPER_LAYOUT)
    if paper_content:
        paper.add_line((0, 0), (400, 0))
        paper.add_text("FRAME-TEXT", height=5, dxfattribs={"insert": (20, 200)})
        paper.add_viewport(center=(150, 100), size=(200, 100), view_center_point=(50, 25), view_height=100)
    return dxf_bytes(doc)


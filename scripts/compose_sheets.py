#!/usr/bin/env python3
"""
Museum-editorial visual asset compositor, thumbnail generator, and workbench screenshot tool
for `manju-first-principles`.

Usage:
  python3 scripts/compose_sheets.py --only-arch       # Render assets/architecture-pipeline.png
  python3 scripts/compose_sheets.py --sheets          # Render all 5 flagship PNGs
  python3 scripts/compose_sheets.py --thumbs          # Generate 24x 640px JPEG thumbs
  python3 scripts/compose_sheets.py --card-thumbs     # Compress assets/card_art/* to 640px EXIF-free JPEG thumbs
  python3 scripts/compose_sheets.py --screenshots     # Capture 3x 2x-Retina workbench screenshots
  python3 scripts/compose_sheets.py --all             # Run sheets + thumbs (+ card-thumbs) + screenshots
"""

from __future__ import annotations

import argparse
import html
import io
import os
import re
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
PANELS_DIR = ASSETS_DIR / "panels"
CARD_ART_DIR = ASSETS_DIR / "card_art"
DOCS_DIR = REPO_ROOT / "docs"
ENGINE_DIR = REPO_ROOT / "10-无限组合引擎与速查词卡"

ORIGINAL_24_CARD_IDS = {
    "D2-03", "D2-04", "D2-05", "D2-06", "D2-07", "D2-08", "D2-09", "D2-10", "D2-13",
    "D3-05", "D3-07",
    "D4-01", "D4-13",
    "D5-01", "D5-07", "D5-09", "D5-10", "D5-13", "D5-14", "D5-15", "D5-16", "D5-19",
    "D6-01", "D6-07",
}
CARD_ART_FILE_RE = re.compile(
    r"^(card_)?(d[1-8]_[0-9]{2})\.(png|webp|jpe?g)$",
    re.IGNORECASE,
)

FONT_SANS = (
    "'PingFang SC', 'Hiragino Sans GB', 'SF Pro Display', 'SF Pro Text', "
    "-apple-system, BlinkMacSystemFont, 'Noto Sans CJK SC', 'Helvetica Neue', sans-serif"
)
FONT_MONO = (
    "'SF Mono', 'JetBrains Mono', ui-monospace, 'Menlo', 'Monaco', 'Consolas', monospace"
)

# 24 panel artworks used as card/style thumbnails (hero_art.png is banner-only)
PANEL_THUMB_NAMES = [
    *[f"d5_0{i}" for i in range(1, 10)],
    *[f"d2_0{i}" for i in range(1, 10)],
    "d3_01",
    "d3_02",
    "d4_01",
    "d4_02",
    "d6_01",
    "d6_02",
]

SHEET_01_CARDS = [
    {
        "img": "d5_01.png",
        "id": "D5-01",
        "zh": "动量滞留顿帧",
        "en": "Momentum Arrest & Hitstop",
        "knobs": ["滞留帧窗 4–8f", "接触微震振幅", "解冻弹射比"],
    },
    {
        "img": "d5_02.png",
        "id": "D5-09",
        "zh": "静默墨断打击",
        "en": "Silent Ink-Break Slash",
        "knobs": ["干笔飞白镂空", "撞前静音窗", "单点朱红刺点"],
    },
    {
        "img": "d5_03.png",
        "id": "D5-07",
        "zh": "时间涂抹残影",
        "en": "Smear Frames & Afterimages",
        "knobs": ["轮廓拉伸倍比", "多帧残影衰减", "1–2f 驻留窗"],
    },
    {
        "img": "d5_04.png",
        "id": "D5-10",
        "zh": "视网膜对比度闪断",
        "en": "Retinal Contrast-Break Flash",
        "knobs": ["黑白极性翻转", "1–3f 闪断窗", "轮廓锯齿抽象"],
    },
    {
        "img": "d5_05.png",
        "id": "D5-15",
        "zh": "无接触气压坍缩",
        "en": "Contactless Pressure Collapse",
        "knobs": ["爆前负压内吸", "压缩波前气环", "周遭风洞标尺"],
    },
    {
        "img": "d5_06.png",
        "id": "D5-13",
        "zh": "刚体脆裂抛物",
        "en": "Rigid-Body Cleavage & Shatter",
        "knobs": ["断裂几何拓扑", "大/中/细三分块", "前景掠镜碎块"],
    },
    {
        "img": "d5_07.png",
        "id": "D5-14",
        "zh": "流体剪切炽焰",
        "en": "Sculpted Shear-Flame Vortex",
        "knobs": ["流体粘滞度", "剪切卷边涡旋", "白芯/橙/烟三阶"],
    },
    {
        "img": "d5_08.png",
        "id": "D5-16",
        "zh": "电磁弧光斩痕",
        "en": "Dielectric Arc & Plasma Slash",
        "knobs": ["分形折线尖度", "白芯色边宽比", "电离余晖衰减"],
    },
    {
        "img": "d5_09.png",
        "id": "D5-19",
        "zh": "极限广角透视压迫",
        "en": "Extreme Foreshortening Warp",
        "knobs": ["末梢面积暴涨比", "14mm 等效压迫", "近焦纵深锚点"],
    },
]

SHEET_02_STYLES = [
    {
        "img": "d2_01.png",
        "id": "STYLE 01",
        "zh": "新中式冷峻机关岩彩",
        "en": "Mineral Ink & Dry-Line Cel",
        "knobs": ["枯笔可变线", "岩彩青灰3阶", "宣纸颗粒 · 朱砂点"],
    },
    {
        "img": "d2_02.png",
        "id": "STYLE 02",
        "zh": "潮湿霓虹胶片动画",
        "en": "Wet-Neon 35mm Film Cel",
        "knobs": ["细暗色轮廓", "湿面镜反射", "35mm 晕光颗粒"],
    },
    {
        "img": "d2_03.png",
        "id": "STYLE 03",
        "zh": "高压心理悬疑版画",
        "en": "Binary Woodblock Suspense",
        "knobs": ["木刻刀痕排线", "2阶黑白极值", "单点朱红刺灯"],
    },
    {
        "img": "d2_04.png",
        "id": "STYLE 04",
        "zh": "硬核赛璐珞复古机甲",
        "en": "Crisp Closed-Line Retro Cel",
        "knobs": ["闭合等宽硬线", "锐边2阶暗面", "复古胶片赛璐珞"],
    },
    {
        "img": "d2_05.png",
        "id": "STYLE 05",
        "zh": "废土盐湖粗粝速写",
        "en": "Raw Charcoal Salt-Flat Sketch",
        "knobs": ["开放炭笔线", "低饱和淡彩", "粗纹冷压纸底"],
    },
    {
        "img": "d2_06.png",
        "id": "STYLE 06",
        "zh": "冷暖水墨晕染留白",
        "en": "Sumi-e Negative Space Wash",
        "knobs": ["破墨干湿飞白", "50%+ 暖宣留白", "水墨晕散柔边"],
    },
    {
        "img": "d2_07.png",
        "id": "STYLE 07",
        "zh": "厚涂电影概念绘本",
        "en": "Painterly Volumetric Concept",
        "knobs": ["无线厚涂笔触", "连续影调过渡", "丁达尔体积暮光"],
    },
    {
        "img": "d2_08.png",
        "id": "STYLE 08",
        "zh": "暗黑奇幻铜版蚀刻",
        "en": "Obsidian Etching Dark Fantasy",
        "knobs": ["铜版密织排线", "低调黑曜浮雕", "石刻冷冽肌理"],
    },
    {
        "img": "d2_09.png",
        "id": "STYLE 09",
        "zh": "极简波普几何扁平",
        "en": "Geometric Editorial Flat Pop",
        "knobs": ["零渐变纯色块", "几何剪影重构", "藏青/米白/朱红"],
    },
]

SHEET_03_CARDS = [
    {
        "img": "d3_01.png",
        "id": "D3-05",
        "dim": "D3 光影色彩",
        "accent": "#B45309",
        "bg": "#FEF3C7",
        "zh": "前中后三阶明度剪影剥离",
        "en": "Three-Tier Value & Silhouette Separation",
        "knobs": ["暗前景框 10%", "强剪影中景", "亮雾远景 85%"],
    },
    {
        "img": "d3_02.png",
        "id": "D3-07",
        "dim": "D3 光影色彩",
        "accent": "#B45309",
        "bg": "#FEF3C7",
        "zh": "80:20 冷暖色温霸权对抗",
        "en": "80:20 Kelvin Color-Temp Dominance",
        "knobs": ["5600K 冷雨基调 80%", "2800K 实景暖窗 20%"],
    },
    {
        "img": "d4_01.png",
        "id": "D4-01 / 02",
        "dim": "D4 镜头分镜",
        "accent": "#1D4ED8",
        "bg": "#DBEAFE",
        "zh": "14mm 压迫 vs 135mm 长焦压缩",
        "en": "14mm Wide Pressure vs 135mm Compression",
        "knobs": ["14mm 畸变压迫", "135mm 平面贴背抽离"],
    },
    {
        "img": "d4_02.png",
        "id": "D4-13",
        "dim": "D4 镜头分镜",
        "accent": "#1D4ED8",
        "bg": "#DBEAFE",
        "zh": "漫画格间留白与动态破框",
        "en": "Gutter Closure & Dynamic Frame Break",
        "knobs": ["蓄力格 → 留白脑补", "刃光越界破框而出"],
    },
    {
        "img": "d6_01.png",
        "id": "D6-01",
        "dim": "D6 角色表演",
        "accent": "#BE123C",
        "bg": "#FFE4E6",
        "zh": "L0 潜台词情绪掩饰微表演",
        "en": "L0 Subtext Masking & Micro-Leakage",
        "knobs": ["克制面具表情", "指节绷紧 · 茶面微涟漪"],
    },
    {
        "img": "d6_02.png",
        "id": "D6-07",
        "dim": "D6 角色表演",
        "accent": "#BE123C",
        "bg": "#FFE4E6",
        "zh": "L3/L4 二次元极端符号崩盘",
        "en": "L3/L4 Extreme Manga Breakdown Shift",
        "knobs": ["阴影覆眼黑洞", "针尖瞳孔震颤 · 线稿暴走"],
    },
]


def require_pillow() -> tuple[Any, Any]:
    """Lazily import Pillow Image & ImageOps modules with clear installation instructions."""
    try:
        from PIL import Image, ImageOps  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        print(
            "[ERROR] 缺少 Pillow 依赖，无法生成缩略图。请先运行:\n"
            "  pip install pillow",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return Image, ImageOps


def require_playwright() -> Any:
    """Lazily import Playwright sync_playwright with clear installation instructions."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        print(
            "[ERROR] 缺少 Playwright 依赖，无法渲染高清大图或截取工作台实拍图。请先运行:\n"
            "  pip install playwright && playwright install chromium",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return sync_playwright


def read_png_dimensions(png_path: Path) -> tuple[int, int]:
    """Read (width, height) from a PNG IHDR header using stdlib only."""
    with png_path.open("rb") as fh:
        header = fh.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise RuntimeError(f"Invalid PNG output: {png_path}")
    return struct.unpack(">II", header[16:24])


def launch_browser(p: Any) -> Any:
    """Launch headless Chromium, preferring system Chrome on macOS when Playwright's shell isn't downloaded."""
    launch_attempts = [
        {"headless": True, "channel": "chrome"},
        {
            "headless": True,
            "executable_path": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        },
        {"headless": True},
    ]
    last_err: Exception | None = None
    for kwargs in launch_attempts:
        try:
            if "executable_path" in kwargs and not Path(kwargs["executable_path"]).exists():
                continue
            return p.chromium.launch(**kwargs)
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Unable to launch headless Chromium/Chrome: {last_err}")


def panel_uri(filename: str) -> str:
    path = PANELS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing original panel artwork: {path}")
    return path.resolve().as_uri()


def render_html_to_png(
    browser: Any,
    html_content: str,
    out_path: Path,
    css_width: int,
    css_height: int,
    scale: int = 2,
) -> None:
    """Render standalone HTML+CSS via headless Chromium at 2x Retina to exact pixel PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write(html_content)
        tmp_path = Path(tmp.name)

    try:
        context = browser.new_context(
            viewport={"width": css_width, "height": css_height},
            device_scale_factor=scale,
        )
        page = context.new_page()
        page.goto(tmp_path.resolve().as_uri(), wait_until="networkidle")
        # Ensure all <img> elements finish decoding
        page.evaluate(
            """async () => {
                const imgs = Array.from(document.images);
                await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(r => {
                    img.onload = r; img.onerror = r;
                })));
                if (document.fonts && document.fonts.ready) {
                    await document.fonts.ready;
                }
            }"""
        )
        page.screenshot(
            path=str(out_path),
            clip={"x": 0, "y": 0, "width": css_width, "height": css_height},
            type="png",
        )
        context.close()
    finally:
        tmp_path.unlink(missing_ok=True)

    actual = read_png_dimensions(out_path)
    expected = (css_width * scale, css_height * scale)
    if actual != expected:
        raise RuntimeError(f"{out_path.name}: expected {expected}, got {actual}")
    size_kb = out_path.stat().st_size / 1024
    print(f"[PNG] {out_path.relative_to(REPO_ROOT)} -> {actual[0]}x{actual[1]} ({size_kb:.0f} KB)")


def build_hero_html() -> str:
    hero_src = panel_uri("hero_art.png")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    height: 500px;
    overflow: hidden;
    background: #0B0E14;
    font-family: {FONT_SANS};
    -webkit-font-smoothing: antialiased;
  }}
  .stage {{
    position: relative;
    width: 1200px;
    height: 500px;
    overflow: hidden;
  }}
  .bg-art {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: 64% 34%;
    filter: contrast(1.03) saturate(1.02);
  }}
  /* Editorial deep slate left gradient preserving warrior + gears on the right */
  .scrim-left {{
    position: absolute;
    inset: 0;
    background: linear-gradient(
      96deg,
      rgba(9, 12, 18, 0.96) 0%,
      rgba(9, 12, 18, 0.91) 28%,
      rgba(10, 14, 21, 0.72) 45%,
      rgba(10, 14, 21, 0.24) 58%,
      rgba(10, 14, 21, 0.0) 70%
    );
  }}
  .scrim-vignette {{
    position: absolute;
    inset: 0;
    background: linear-gradient(
      180deg,
      rgba(9, 12, 18, 0.30) 0%,
      rgba(9, 12, 18, 0.0) 24%,
      rgba(9, 12, 18, 0.0) 76%,
      rgba(9, 12, 18, 0.44) 100%
    );
  }}
  .frame-line {{
    position: absolute;
    inset: 18px;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 4px;
    pointer-events: none;
  }}
  .content {{
    position: relative;
    z-index: 2;
    height: 100%;
    width: 575px;
    padding: 58px 0 54px 66px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .top-meta {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .accent-bar {{
    width: 26px;
    height: 2px;
    background: #E09145;
  }}
  .repo-slug {{
    font-family: {FONT_MONO};
    font-size: 15px;
    font-weight: 600;
    letter-spacing: 0.03em;
    color: #F0B675;
  }}
  .headline-block {{
    margin-top: -6px;
  }}
  h1 {{
    font-size: 46px;
    font-weight: 700;
    line-height: 1.18;
    letter-spacing: -0.02em;
    color: #F8FAFC;
    text-shadow: 0 2px 20px rgba(0, 0, 0, 0.35);
  }}
  .lead {{
    margin-top: 16px;
    max-width: 458px;
    font-size: 14.5px;
    font-weight: 400;
    line-height: 1.65;
    color: #CBD5E1;
    letter-spacing: 0.01em;
  }}
  .spec-block {{
    padding-top: 18px;
    border-top: 1px solid rgba(255, 255, 255, 0.16);
    max-width: 510px;
  }}
  .spec-line {{
    font-family: {FONT_MONO};
    font-size: 12px;
    font-weight: 500;
    line-height: 1.75;
    color: #E2E8F0;
    letter-spacing: 0.015em;
  }}
  .spec-dot {{
    color: #E09145;
    margin: 0 5px;
    font-weight: 700;
  }}
  .spec-sub {{
    margin-top: 3px;
    font-family: {FONT_MONO};
    font-size: 11px;
    color: #94A3B8;
    letter-spacing: 0.04em;
  }}
  .corner-tag {{
    position: absolute;
    right: 34px;
    bottom: 28px;
    z-index: 2;
    font-family: {FONT_MONO};
    font-size: 10px;
    letter-spacing: 0.12em;
    color: rgba(248, 250, 252, 0.52);
    background: rgba(9, 12, 18, 0.42);
    border: 1px solid rgba(255, 255, 255, 0.10);
    padding: 4px 10px;
    border-radius: 3px;
  }}
</style>
</head>
<body>
  <div class="stage">
    <img class="bg-art" src="{hero_src}" alt="Hero artwork" />
    <div class="scrim-left"></div>
    <div class="scrim-vignette"></div>
    <div class="frame-line"></div>
    <div class="content">
      <div class="top-meta">
        <span class="accent-bar"></span>
        <span class="repo-slug">manju-first-principles</span>
      </div>
      <div class="headline-block">
        <h1>AI 漫剧第一性原理<br/>全栈创作库</h1>
        <p class="lead">从物理力学、光学色彩与视知觉公理出发，剥离版权工作室依赖，构建模型无关的导演可控语法体系。</p>
      </div>
      <div class="spec-block">
        <div class="spec-line">
          6 Axioms<span class="spec-dot">&middot;</span>8 Dimensions<span class="spec-dot">&middot;</span>38 Sub-axes<span class="spec-dot">&middot;</span>120 Principle Cards<br/>
          Offline Mixer &amp; Agent Skill<span class="spec-dot">&middot;</span>100% Original<span class="spec-dot">&middot;</span>MIT
        </div>
      </div>
    </div>
    <div class="corner-tag">FIRST-PRINCIPLES EDITION</div>
  </div>
</body>
</html>
"""


def build_gallery_sheet_html(
    *,
    css_width: int,
    css_height: int,
    rows: int,
    plate_tag: str,
    title: str,
    subtitle: str,
    cards: list[dict[str, Any]],
    footer_label: str,
    footer_text: str,
    show_dim_pill: bool = False,
) -> str:
    card_html_parts: list[str] = []
    for c in cards:
        src = panel_uri(c["img"])
        knobs_html = "".join(
            f'<span class="knob">{html.escape(k)}</span>' for k in c["knobs"]
        )
        badge_style = ""
        if show_dim_pill and "accent" in c:
            badge_style = (
                f' style="color:{c["accent"]};background:{c["bg"]};border-color:transparent;"'
            )
        dim_html = ""
        if show_dim_pill and "dim" in c:
            dim_html = (
                f'<span class="dim-pill" style="color:{c["accent"]};'
                f'background:{c["bg"]};">{html.escape(c["dim"])}</span>'
            )
        card_html_parts.append(
            f"""
            <article class="card">
              <div class="thumb-wrap">
                <img src="{src}" alt="{html.escape(c['zh'])}" />
                {dim_html}
              </div>
              <div class="meta">
                <div class="row-top">
                  <h2 class="zh">{html.escape(c['zh'])}</h2>
                  <span class="badge"{badge_style}>{html.escape(c['id'])}</span>
                </div>
                <div class="en">{html.escape(c['en'])}</div>
                <div class="knobs">{knobs_html}</div>
              </div>
            </article>
            """
        )

    cards_joined = "\n".join(card_html_parts)
    card_height = 264 if rows == 3 else 270
    row_gap = 16 if rows == 3 else 18
    meta_pad = "8px 11px 8px" if rows == 3 else "10px 12px 9px"
    footer_h = 42 if rows == 3 else 40

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {css_width}px;
    height: {css_height}px;
    overflow: hidden;
    background: #FFFFFF;
    color: #0F172A;
    font-family: {FONT_SANS};
    -webkit-font-smoothing: antialiased;
  }}
  .sheet {{
    width: {css_width}px;
    height: {css_height}px;
    padding: 24px 60px 20px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .header {{
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    padding-bottom: 13px;
    border-bottom: 1px solid #E2E8F0;
    flex-shrink: 0;
  }}
  .header-left {{
    min-width: 0;
  }}
  h1 {{
    font-size: 22.5px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #0F172A;
    line-height: 1.25;
  }}
  .subtitle {{
    margin-top: 5px;
    font-size: 12px;
    font-weight: 400;
    color: #475569;
    letter-spacing: 0.005em;
  }}
  .header-badge {{
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 3px;
    padding: 6px 12px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
  }}
  .repo-pill {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-family: {FONT_MONO};
    font-size: 11.5px;
    font-weight: 600;
    color: #0F172A;
  }}
  .repo-dot {{
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: #D97736;
  }}
  .plate-tag {{
    font-family: {FONT_MONO};
    font-size: 9.5px;
    letter-spacing: 0.08em;
    color: #64748B;
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(3, 346px);
    grid-template-rows: repeat({rows}, {card_height}px);
    column-gap: 21px;
    row-gap: {row_gap}px;
    margin: 14px 0;
  }}
  .card {{
    width: 346px;
    height: {card_height}px;
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 9px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }}
  .thumb-wrap {{
    position: relative;
    width: 344px;
    height: 193px;
    background: #0F172A;
    overflow: hidden;
    flex-shrink: 0;
    border-bottom: 1px solid #EEF2F6;
  }}
  .thumb-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .dim-pill {{
    position: absolute;
    left: 8px;
    top: 8px;
    font-size: 9.5px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    letter-spacing: 0.02em;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
  }}
  .meta {{
    flex: 1;
    padding: {meta_pad};
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 0;
  }}
  .row-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }}
  .zh {{
    font-size: 13.5px;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .badge {{
    flex-shrink: 0;
    font-family: {FONT_MONO};
    font-size: 10px;
    font-weight: 600;
    color: #1E293B;
    background: #F1F5F9;
    border: 1px solid #E2E8F0;
    padding: 1.5px 6px;
    border-radius: 4px;
    letter-spacing: 0.02em;
  }}
  .en {{
    font-size: 10px;
    font-weight: 500;
    color: #64748B;
    letter-spacing: 0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-top: -1px;
  }}
  .knobs {{
    display: flex;
    align-items: center;
    gap: 5px;
    overflow: hidden;
    flex-wrap: nowrap;
  }}
  .knob {{
    font-size: 9.5px;
    font-weight: 500;
    color: #334155;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 3px;
    padding: 1.5px 5.5px;
    white-space: nowrap;
  }}
  .footer {{
    height: {footer_h}px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 16px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 7px;
    font-size: 11.5px;
    color: #334155;
  }}
  .footer-main {{
    display: flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .footer-label {{
    font-weight: 700;
    color: #0F172A;
    flex-shrink: 0;
  }}
  .footer-mark {{
    flex-shrink: 0;
    font-family: {FONT_MONO};
    font-size: 10px;
    color: #64748B;
    letter-spacing: 0.05em;
    margin-left: 14px;
  }}
</style>
</head>
<body>
  <div class="sheet">
    <header class="header">
      <div class="header-left">
        <h1>{html.escape(title)}</h1>
        <p class="subtitle">{html.escape(subtitle)}</p>
      </div>
      <div class="header-badge">
        <div class="repo-pill"><span class="repo-dot"></span>manju-first-principles</div>
        <div class="plate-tag">{html.escape(plate_tag)}</div>
      </div>
    </header>
    <main class="grid">
      {cards_joined}
    </main>
    <footer class="footer">
      <div class="footer-main">
        <span class="footer-label">{html.escape(footer_label)}</span>
        <span>{html.escape(footer_text)}</span>
      </div>
      <div class="footer-mark">ZERO COPYRIGHT &middot; 100% ORIGINAL</div>
    </footer>
  </div>
</body>
</html>
"""


def build_architecture_html() -> str:
    axioms = [
        ("AX1", "经典力学与介质变形", "质量惯性 · 反作用 · 刚/流/气"),
        ("AX2", "光学传播与色彩物理", "张角半影 · 平方反比 · 三阶明度"),
        ("AX3", "视知觉与完形闭合", "0.3s 剪影 · 视觉暂留 · Closure"),
        ("AX4", "时间感知与跨模态通感", "抽帧顿帧 · 撞前静音 · 亚低频"),
        ("AX5", "戏剧冲突与注意力经济", "欲望阻力 · 信息差 · 认知预算"),
        ("AX6", "生成模型时空控制规律", "物理动词 · 空间锚点 · 去噪稳定"),
    ]
    dims = [
        ("D1", "叙事留存与冲突结构", "5轴 · 15卡"),
        ("D2", "造型轮廓与美术媒介", "5轴 · 15卡"),
        ("D3", "光影色彩与空间大气", "4轴 · 12卡"),
        ("D4", "镜头调度与分镜空间", "5轴 · 16卡"),
        ("D5", "运动时间与能量特效", "6轴 · 20卡"),
        ("D6", "角色表演与情绪微编码", "5轴 · 12卡"),
        ("D7", "剪辑节奏与声画通感", "4轴 · 16卡"),
        ("D8", "模型控制与工业管线", "4轴 · 14卡"),
    ]
    ir_slots = [
        ("01", "D1", "戏剧意图与情绪翻面"),
        ("02", "D2", "主体拓扑与媒介锚点"),
        ("03", "D3", "光源明度与空气介质"),
        ("04", "D4", "焦段构图与运镜轨迹"),
        ("05", "D5", "按秒力道与反冲时间轴"),
        ("06", "D6", "可观察生理微泄压"),
        ("07", "D7", "切点静音与频段拟音"),
    ]
    families = [
        ("精确帧窗视频型", "Muse 2 等 · 按秒节拍 / 顿帧形变"),
        ("宏观物理运镜型", "Kling / Seedance / Veo / Sora / Wan"),
        ("首尾帧与多参考", "Start-End / Multi-Ref / V2V 过渡"),
        ("高风格化生图 T2I", "MJ / Flux / Seedream / Imagen"),
        ("开源可控节点管线", "ComfyUI + ControlNet / PuLID / LoRA"),
        ("声画与拟音合成层", "SFX / Sub-bass / 配乐 / 声优混音"),
    ]

    arrow_svg = """
    <div class="arrow-col" aria-hidden="true">
      <svg width="21" height="32" viewBox="0 0 21 32" fill="none">
        <line x1="2" y1="16" x2="15.5" y2="16" stroke="#64748B" stroke-width="1.6" stroke-linecap="round"/>
        <path d="M11.5 11.5L17.5 16L11.5 20.5" stroke="#64748B" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </div>
    """

    ax_html = "".join(
        f"""
        <div class="item-card">
          <div class="item-row">
            <span class="code-dark">{code}</span>
            <span class="item-title">{title}</span>
          </div>
          <div class="item-sub">{sub}</div>
        </div>
        """
        for code, title, sub in axioms
    )
    dim_html = "".join(
        f"""
        <div class="dim-row">
          <span class="dim-code">{code}</span>
          <span class="dim-name">{name}</span>
          <span class="dim-stat">{stat}</span>
        </div>
        """
        for code, name, stat in dims
    )
    ir_html = "".join(
        f"""
        <div class="ir-row">
          <span class="ir-idx">{idx}</span>
          <span class="ir-name">{name}</span>
          <span class="ir-src">{src}</span>
        </div>
        """
        for idx, src, name in ir_slots
    )
    fam_html = "".join(
        f"""
        <div class="item-card fam-card">
          <div class="item-title">{name}</div>
          <div class="item-sub">{sub}</div>
        </div>
        """
        for name, sub in families
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    height: 630px;
    overflow: hidden;
    background-color: #FAF9F6;
    background-image: radial-gradient(rgba(15, 23, 42, 0.085) 1px, transparent 1px);
    background-size: 20px 20px;
    color: #0F172A;
    font-family: {FONT_SANS};
    -webkit-font-smoothing: antialiased;
  }}
  .page {{
    width: 1200px;
    height: 630px;
    padding: 24px 36px 22px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .header {{
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    padding-bottom: 12px;
    border-bottom: 1px solid #CBD5E1;
  }}
  h1 {{
    font-size: 21.5px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #0F172A;
    line-height: 1.25;
  }}
  .subtitle {{
    margin-top: 4px;
    font-size: 11.5px;
    color: #475569;
  }}
  .hdr-badge {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 2px;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 11px;
  }}
  .hdr-repo {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: 600;
    color: #0F172A;
  }}
  .hdr-dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #0F766E;
  }}
  .hdr-ver {{
    font-family: {FONT_MONO};
    font-size: 9.5px;
    letter-spacing: 0.08em;
    color: #64748B;
  }}
  .pipeline {{
    display: flex;
    align-items: stretch;
    height: 432px;
    margin: 14px 0;
  }}
  .stage {{
    background: #FFFFFF;
    border: 1px solid #D6DCE5;
    border-radius: 9px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.045);
  }}
  .stage-1 {{ width: 190px; }}
  .stage-2 {{ width: 240px; }}
  .stage-3 {{ width: 196px; }}
  .stage-4 {{ width: 208px; border-color: #0F766E; box-shadow: 0 2px 8px rgba(15, 118, 110, 0.09); }}
  .stage-5 {{ width: 210px; }}
  .stage-head {{
    padding: 10px 12px 9px;
    min-height: 70px;
    border-bottom: 1px solid #E2E8F0;
    background: #F8FAFC;
    position: relative;
  }}
  .stage-head::before {{
    content: "";
    position: absolute;
    left: 0;
    top: 0;
    right: 0;
    height: 3px;
    background: var(--accent, #0F172A);
  }}
  .stage-step {{
    font-family: {FONT_MONO};
    font-size: 9.5px;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: var(--accent, #475569);
  }}
  .stage-title {{
    margin-top: 2px;
    font-size: 13.5px;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.01em;
  }}
  .stage-metric {{
    margin-top: 2px;
    font-family: {FONT_MONO};
    font-size: 10px;
    color: #64748B;
  }}
  .stage-body {{
    flex: 1;
    padding: 9px 10px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 5px;
  }}
  .stage-foot {{
    padding: 6px 10px;
    background: #F8FAFC;
    border-top: 1px solid #EEF2F6;
    font-size: 9.5px;
    color: #475569;
    text-align: center;
    white-space: nowrap;
  }}
  .item-card {{
    background: #F8FAFC;
    border: 1px solid #E5E7EB;
    border-radius: 5px;
    padding: 5.5px 8px;
  }}
  .item-row {{
    display: flex;
    align-items: center;
    gap: 5px;
  }}
  .code-dark {{
    font-family: {FONT_MONO};
    font-size: 9px;
    font-weight: 700;
    color: #FFFFFF;
    background: #1E293B;
    padding: 1px 4.5px;
    border-radius: 3px;
    flex-shrink: 0;
  }}
  .item-title {{
    font-size: 11px;
    font-weight: 600;
    color: #0F172A;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .item-sub {{
    margin-top: 2px;
    font-size: 9.3px;
    color: #64748B;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .dim-row {{
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5.5px 7px;
    background: #F8FAFC;
    border: 1px solid #E5E7EB;
    border-radius: 5px;
  }}
  .dim-code {{
    font-family: {FONT_MONO};
    font-size: 9.5px;
    font-weight: 700;
    color: #1E3A5F;
    background: #E2E8F0;
    padding: 1px 5px;
    border-radius: 3px;
    flex-shrink: 0;
  }}
  .dim-name {{
    font-size: 10.5px;
    font-weight: 600;
    color: #0F172A;
    flex: 1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .dim-stat {{
    font-family: {FONT_MONO};
    font-size: 9px;
    color: #64748B;
    flex-shrink: 0;
  }}
  .rule-box {{
    flex: 1;
    background: #FFFBF5;
    border: 1px solid #F3DFC1;
    border-radius: 6px;
    padding: 11px 10px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 6px;
  }}
  .rule-box-guard {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
  }}
  .rule-hd {{
    font-size: 11px;
    font-weight: 700;
    color: #9A3412;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 5px;
    border-bottom: 1px dashed rgba(180, 83, 9, 0.22);
  }}
  .rule-box-guard .rule-hd {{
    color: #1E293B;
    border-bottom-color: #E2E8F0;
  }}
  .rule-count {{
    font-family: {FONT_MONO};
    font-size: 9px;
    background: rgba(180, 83, 9, 0.12);
    color: #9A3412;
    padding: 1px 5px;
    border-radius: 3px;
  }}
  .rule-box-guard .rule-count {{
    background: #E2E8F0;
    color: #334155;
  }}
  .rule-list {{
    list-style: none;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-around;
    gap: 4px;
    font-size: 10px;
    color: #334155;
    line-height: 1.4;
  }}
  .rule-list li {{
    display: flex;
    align-items: baseline;
    gap: 5px;
  }}
  .bullet {{
    color: #B45309;
    font-weight: 700;
    flex-shrink: 0;
  }}
  .rule-box-guard .bullet {{
    color: #475569;
  }}
  .ir-row {{
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6.5px 8px;
    background: #F0FDFA;
    border: 1px solid #CCFBF1;
    border-radius: 5px;
  }}
  .ir-idx {{
    font-family: {FONT_MONO};
    font-size: 9.5px;
    font-weight: 700;
    color: #0F766E;
    flex-shrink: 0;
  }}
  .ir-name {{
    font-size: 10.8px;
    font-weight: 600;
    color: #0F172A;
    flex: 1;
    white-space: nowrap;
  }}
  .ir-src {{
    font-family: {FONT_MONO};
    font-size: 9px;
    font-weight: 600;
    color: #0F766E;
    background: #FFFFFF;
    border: 1px solid #99F6E4;
    padding: 1px 4.5px;
    border-radius: 3px;
  }}
  .fam-card {{
    padding: 6px 8px;
  }}
  .arrow-col {{
    width: 21px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .deliverables {{
    height: 54px;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    overflow: hidden;
  }}
  .deliv-item {{
    padding: 8px 16px;
    display: flex;
    align-items: center;
    gap: 10px;
    border-right: 1px solid #E2E8F0;
  }}
  .deliv-item:last-child {{
    border-right: none;
  }}
  .deliv-num {{
    width: 22px;
    height: 22px;
    border-radius: 5px;
    background: #0F172A;
    color: #FFFFFF;
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .deliv-title {{
    font-size: 11.5px;
    font-weight: 700;
    color: #0F172A;
  }}
  .deliv-sub {{
    margin-top: 1px;
    font-family: {FONT_MONO};
    font-size: 9.5px;
    color: #64748B;
  }}
</style>
</head>
<body>
  <div class="page">
    <header class="header">
      <div>
        <h1>AI 漫剧第一性原理全栈编译架构</h1>
        <p class="subtitle">First-Principles Compilation Pipeline &middot; 6 大底层公理 &rarr; 8 维正交坐标系 &rarr; 11 条跨维耦合定律 &rarr; 7 槽位 Director IR &rarr; 6 大模型家族编译器</p>
      </div>
      <div class="hdr-badge">
        <div class="hdr-repo"><span class="hdr-dot"></span>manju-first-principles</div>
        <div class="hdr-ver">ARCHITECTURE &middot; MODEL-AGNOSTIC</div>
      </div>
    </header>

    <main class="pipeline">
      <!-- Stage 1: Axioms -->
      <section class="stage stage-1" style="--accent:#0F172A;">
        <div class="stage-head">
          <div class="stage-step">LAYER 01 &middot; AXIOMS</div>
          <div class="stage-title">6 大底层公理</div>
          <div class="stage-metric">AX1 – AX6 &middot; Invariant Laws</div>
        </div>
        <div class="stage-body">{ax_html}</div>
        <div class="stage-foot">不随模型更新失效的底层机制</div>
      </section>

      {arrow_svg}

      <!-- Stage 2: 8D Orthogonal Coordinates -->
      <section class="stage stage-2" style="--accent:#1E3A5F;">
        <div class="stage-head">
          <div class="stage-step">LAYER 02 &middot; COORDINATES</div>
          <div class="stage-title">8 维正交坐标系</div>
          <div class="stage-metric">8 Dims &middot; 38 Sub-axes &middot; 120 Cards</div>
        </div>
        <div class="stage-body">{dim_html}</div>
        <div class="stage-foot">每张卡含数值旋钮与正反例边界</div>
      </section>

      {arrow_svg}

      <!-- Stage 3: Coupling Rules & Guards -->
      <section class="stage stage-3" style="--accent:#B45309;">
        <div class="stage-head">
          <div class="stage-step">LAYER 03 &middot; COUPLING</div>
          <div class="stage-title">跨维耦合与红线</div>
          <div class="stage-metric">11 Laws &middot; 6 Redlines</div>
        </div>
        <div class="stage-body" style="gap:9px;">
          <div class="rule-box">
            <div class="rule-hd"><span>11 条跨维耦合定律</span><span class="rule-count">RULES</span></div>
            <ul class="rule-list">
              <li><span class="bullet">&bull;</span><span><b>协同增效</b>：跨维叠加放大体感</span></li>
              <li><span class="bullet">&bull;</span><span><b>张力对冲</b>：静动与冷暖势能差</span></li>
              <li><span class="bullet">&bull;</span><span><b>前置依赖</b>：锚定先决条件防崩</span></li>
              <li><span class="bullet">&bull;</span><span><b>冲突熔断</b>：互斥组合自动拦截</span></li>
            </ul>
          </div>
          <div class="rule-box rule-box-guard">
            <div class="rule-hd"><span>6 条原创与工程红线</span><span class="rule-count">GUARD</span></div>
            <ul class="rule-list">
              <li><span class="bullet">&bull;</span><span>零版权工作室与画师人名</span></li>
              <li><span class="bullet">&bull;</span><span>禁空洞抽象情绪形容词</span></li>
              <li><span class="bullet">&bull;</span><span>单镜认知与光污染预算封顶</span></li>
              <li><span class="bullet">&bull;</span><span>Schema 与防抄袭自动化门禁</span></li>
            </ul>
          </div>
        </div>
        <div class="stage-foot">混配台实时校验耦合冲突</div>
      </section>

      {arrow_svg}

      <!-- Stage 4: 7-Slot Director IR -->
      <section class="stage stage-4" style="--accent:#0F766E;">
        <div class="stage-head">
          <div class="stage-step">LAYER 04 &middot; PIVOT IR</div>
          <div class="stage-title">7 槽位 Director IR</div>
          <div class="stage-metric">Model-Agnostic Intermediate</div>
        </div>
        <div class="stage-body">{ir_html}</div>
        <div class="stage-foot">一次导演设计 &middot; 多模型长期复用</div>
      </section>

      {arrow_svg}

      <!-- Stage 5: 6 Model Families -->
      <section class="stage stage-5" style="--accent:#3730A3;">
        <div class="stage-head">
          <div class="stage-step">LAYER 05 &middot; COMPILERS</div>
          <div class="stage-title">6 大模型家族编译</div>
          <div class="stage-metric">Capability-Aware Translation</div>
        </div>
        <div class="stage-body">{fam_html}</div>
        <div class="stage-foot">按模型物理/帧窗长板定向裁剪</div>
      </section>
    </main>

    <footer class="deliverables">
      <div class="deliv-item">
        <span class="deliv-num">1</span>
        <div>
          <div class="deliv-title">结构化知识底座 &amp; 自动化校验</div>
          <div class="deliv-sub">all-cards.json &middot; 120 Cards &middot; validate_cards.py</div>
        </div>
      </div>
      <div class="deliv-item">
        <span class="deliv-num">2</span>
        <div>
          <div class="deliv-title">零依赖离线交互速查与混配台</div>
          <div class="deliv-sub">docs/index.html &middot; 词卡浏览 / 冲突混配 / 3x3 导出</div>
        </div>
      </div>
      <div class="deliv-item">
        <span class="deliv-num">3</span>
        <div>
          <div class="deliv-title">开箱即用 AI Agent Director Skill</div>
          <div class="deliv-sub">skills/manju-director/ &middot; 自动编排 IR 与提示词</div>
        </div>
      </div>
    </footer>
  </div>
</body>
</html>
"""


def generate_architecture(browser: Any) -> None:
    render_html_to_png(
        browser,
        build_architecture_html(),
        ASSETS_DIR / "architecture-pipeline.png",
        css_width=1200,
        css_height=630,
        scale=2,
    )


def generate_sheets(browser: Any) -> None:
    # 1. Hero Banner (2400x1000)
    render_html_to_png(
        browser,
        build_hero_html(),
        ASSETS_DIR / "hero-banner.png",
        css_width=1200,
        css_height=500,
        scale=2,
    )
    # 2. Sheet 01: Impact & Energy Physics 3x3 (2400x2020)
    render_html_to_png(
        browser,
        build_gallery_sheet_html(
            css_width=1200,
            css_height=1010,
            rows=3,
            plate_tag="PLATE 01 · D5 MOTION & FX",
            title="AI 漫剧「打击感 × 能量物理力学」第一性原理词卡",
            subtitle="拒绝死背表层招式名 · 6 枚力学旋钮 × 4 类物理媒介推导 · 100% 原创视觉实证",
            cards=SHEET_01_CARDS,
            footer_label="编译差异：",
            footer_text="精确帧窗型模型侧重「毫秒停顿 + 笔触形变」 ｜ 宏观物理型模型侧重「动量向量 + 环境介质反作用」",
        ),
        ASSETS_DIR / "sheet-01-impact-fx.png",
        css_width=1200,
        css_height=1010,
        scale=2,
    )
    # 3. Sheet 02: Original Styles 3x3 (2400x2020)
    render_html_to_png(
        browser,
        build_gallery_sheet_html(
            css_width=1200,
            css_height=1010,
            rows=3,
            plate_tag="PLATE 02 · D2 STYLE MATRIX",
            title="零版权工作室名 · 6 旋钮原创漫剧画风拼装矩阵",
            subtitle="同一原创场景（暮色石桥提灯行者）× 仅拨动线宽 / 色阶 / 影调 / 媒介 6 枚旋钮 → 9 套独立 IP 美术语言",
            cards=SHEET_02_STYLES,
            footer_label="六旋钮合成原理 (D2-10)：",
            footer_text="轮廓闭合度 × 线宽力学 × 着色量化阶数 × 软硬边缘比 × 物理纸墨基底 × 色彩权重，彻底摆脱受版权保护的工作室名",
        ),
        ASSETS_DIR / "sheet-02-original-styles.png",
        css_width=1200,
        css_height=1010,
        scale=2,
    )
    # 4. Sheet 03: Light, Camera & Acting 2x3 (2400x1460)
    render_html_to_png(
        browser,
        build_gallery_sheet_html(
            css_width=1200,
            css_height=730,
            rows=2,
            plate_tag="PLATE 03 · D3 · D4 · D6",
            title="光影光学 × 镜头漫画留白 × 二次元表演光谱",
            subtitle="D3 光影色彩 · D4 焦段与漫画 Closure · D6 情绪微编码与夸张切档",
            cards=SHEET_03_CARDS,
            footer_label="跨维协同逻辑：",
            footer_text="D3 三阶明度保 0.3s 缩略图可读 ｜ D4 焦段与格间留白控空间张力 ｜ D6 生理微泄压与夸张变速替代抽象情绪词",
            show_dim_pill=True,
        ),
        ASSETS_DIR / "sheet-03-light-camera-acting.png",
        css_width=1200,
        css_height=730,
        scale=2,
    )
    # 5. Architecture Pipeline (2400x1260)
    generate_architecture(browser)


def encode_clean_jpeg_bytes(
    src: Path,
    target_width: int,
    quality: int,
    Image: Any,
    ImageOps: Any,
) -> bytes:
    """Resize to target_width, bake EXIF orientation, and strip 100% of EXIF/XMP/ICC metadata."""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        rgb = im.convert("RGB")
        w, h = rgb.size
        if w > target_width:
            new_h = max(1, round(h * (target_width / w)))
            resized = rgb.resize((target_width, new_h), Image.Resampling.LANCZOS)
        else:
            resized = rgb
        # Rebuild fresh RGB image from raw pixel bytes so zero EXIF/XMP/IPTC/ICC metadata survives
        clean = Image.frombytes("RGB", resized.size, resized.tobytes())
        buf = io.BytesIO()
        clean.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        return buf.getvalue()


def _safe_label(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return path.name


def assert_no_symlink_in_chain(path: Path, anchor: Path | None = None) -> None:
    """Reject any symlink anywhere along the ancestor chain from REPO_ROOT (or anchor) down to path."""
    base = anchor
    if base is None:
        try:
            path.relative_to(REPO_ROOT)
            base = REPO_ROOT
        except ValueError:
            base = None

    if base is not None:
        cur = base
        if cur.is_symlink():
            raise RuntimeError(f"Refusing symlink in path chain: {_safe_label(cur)}")
        for part in path.relative_to(base).parts:
            cur = cur / part
            if cur.is_symlink():
                raise RuntimeError(f"Refusing symlink in path chain: {_safe_label(cur)}")
        return

    # Fallback for external temp directories outside REPO_ROOT (avoid false positives on macOS /var -> /private/var)
    cur = path
    for _ in range(4):
        if cur in (Path("/"), Path("/var"), Path("/tmp"), Path("/private"), Path("/private/var")):
            break
        if cur.is_symlink():
            raise RuntimeError(f"Refusing symlink in path chain: {_safe_label(cur)}")
        if cur.parent == cur:
            break
        cur = cur.parent


def ensure_safe_directory(target_dir: Path) -> None:
    """Reject symlink target directories or any symlink parent in chain before creating/writing."""
    assert_no_symlink_in_chain(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    assert_no_symlink_in_chain(target_dir)


def _stage_temp_file(target: Path, payload: bytes) -> Path:
    assert_no_symlink_in_chain(target)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o644)
        return tmp_path
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_write_mirror_group(writes: list[tuple[Path, bytes]]) -> None:
    """Stage all mirrored files via temp+fsync, reject symlinks in full chain, then os.replace with full rollback."""
    seen_dirs: set[Path] = set()
    for target, _ in writes:
        if target.parent not in seen_dirs:
            ensure_safe_directory(target.parent)
            seen_dirs.add(target.parent)
        assert_no_symlink_in_chain(target)

    backups: dict[Path, bytes | None] = {}
    staged: list[tuple[Path, Path]] = []
    replaced: list[Path] = []

    try:
        for target, payload in writes:
            backups[target] = target.read_bytes() if target.exists() else None
            tmp_path = _stage_temp_file(target, payload)
            staged.append((target, tmp_path))

        for target, tmp_path in staged:
            os.replace(tmp_path, target)
            replaced.append(target)
    except BaseException as exc:
        cleanup_errors: list[str] = []
        for target, tmp_path in staged:
            if target not in replaced:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError as rm_exc:
                    cleanup_errors.append(f"unlink {tmp_path.name}: {rm_exc}")
        rollback_errors: list[str] = []
        for target in reversed(replaced):
            orig = backups.get(target)
            try:
                if orig is None:
                    target.unlink(missing_ok=True)
                else:
                    rb_tmp = _stage_temp_file(target, orig)
                    os.replace(rb_tmp, target)
            except BaseException as rb_exc:
                rollback_errors.append(f"{target.name}: {rb_exc}")
        all_rb_errs = cleanup_errors + rollback_errors
        if all_rb_errs:
            raise RuntimeError(
                f"Mirror write failed ({exc}) with rollback/cleanup errors: {'; '.join(all_rb_errs)}"
            ) from exc
        raise RuntimeError(f"Mirror write failed and rolled back cleanly: {exc}") from exc


def generate_thumbs(target_width: int = 640, quality: int = 86) -> None:
    Image, ImageOps = require_pillow()
    assert_no_symlink_in_chain(PANELS_DIR)
    targets = [DOCS_DIR / "thumbs"]
    if ENGINE_DIR.exists():
        targets.append(ENGINE_DIR / "thumbs")

    writes: list[tuple[Path, bytes]] = []
    count = 0
    total_kb = 0.0
    for stem in PANEL_THUMB_NAMES:
        src = PANELS_DIR / f"{stem}.png"
        assert_no_symlink_in_chain(src)
        if not src.exists():
            raise FileNotFoundError(f"Missing source panel for thumb: {_safe_label(src)}")
        payload = encode_clean_jpeg_bytes(src, target_width, quality, Image, ImageOps)
        total_kb += len(payload) / 1024
        for tdir in targets:
            writes.append((tdir / f"{stem}.jpg", payload))
        count += 1

    atomic_write_mirror_group(writes)
    dest_str = ", ".join(_safe_label(d) for d in targets)
    print(f"[THUMBS] Generated {count} thumbnails ({target_width}px JPEG, EXIF stripped, total {total_kb:.0f} KB) -> {dest_str}")


def generate_card_thumbs(target_width: int = 640, quality: int = 82) -> int:
    """Compress assets/card_art/card_*.{jpg,png} (and unprefixed d*_*.{jpg,png}) atomically into both thumbs/ dirs."""
    Image, ImageOps = require_pillow()
    assert_no_symlink_in_chain(CARD_ART_DIR)
    if not CARD_ART_DIR.is_dir():
        raise FileNotFoundError(f"Missing card artwork directory: {_safe_label(CARD_ART_DIR)}")

    ext_rank = {"png": 0, "webp": 1, "jpg": 2, "jpeg": 3}
    selected: dict[str, tuple[tuple[int, int], Path]] = {}
    skipped_orig = 0

    for path in sorted(CARD_ART_DIR.iterdir()):
        if path.name.startswith("."):
            continue
        assert_no_symlink_in_chain(path)
        if not path.is_file():
            continue
        m = CARD_ART_FILE_RE.match(path.name)
        if not m:
            continue
        has_prefix = bool(m.group(1))
        card_key = m.group(2).lower()  # e.g. d1_01
        ext = m.group(3).lower()
        short_id = card_key.upper().replace("_", "-")  # e.g. D1-01

        if not has_prefix and short_id in ORIGINAL_24_CARD_IDS:
            skipped_orig += 1
            continue

        out_stem = f"card_{card_key}"
        priority = (0 if has_prefix else 1, ext_rank.get(ext, 9))
        prev = selected.get(out_stem)
        if prev is None or priority < prev[0]:
            selected[out_stem] = (priority, path)

    if not selected:
        raise RuntimeError(
            f"No matching card artwork files (card_d*_*.jpg/png or d*_*.jpg/png) found in "
            f"{_safe_label(CARD_ART_DIR)}"
        )

    targets = [DOCS_DIR / "thumbs"]
    if ENGINE_DIR.exists():
        targets.append(ENGINE_DIR / "thumbs")

    writes: list[tuple[Path, bytes]] = []
    count = 0
    total_kb = 0.0
    for out_stem in sorted(selected.keys()):
        _, src = selected[out_stem]
        payload = encode_clean_jpeg_bytes(src, target_width, quality, Image, ImageOps)
        total_kb += len(payload) / 1024
        for tdir in targets:
            writes.append((tdir / f"{out_stem}.jpg", payload))
        count += 1

    atomic_write_mirror_group(writes)

    dest_str = ", ".join(_safe_label(d) for d in targets)
    extra_note = f" (preserved {skipped_orig} existing original-24 slots)" if skipped_orig else ""
    print(
        f"[CARD-THUMBS] Generated {count} card thumbnails "
        f"({target_width}px progressive JPEG q={quality}, EXIF stripped, total {total_kb:.0f} KB){extra_note} -> {dest_str}"
    )
    return count


def capture_workbench_screenshots(browser: Any) -> None:
    """Open docs/index.html in headless Chromium at 2x Retina and shoot Atlas, Mixer, Studio views."""
    index_html = DOCS_DIR / "index.html"
    if not index_html.exists():
        raise FileNotFoundError(f"Workbench docs/index.html not found: {index_html}")

    url = index_html.resolve().as_uri()
    context = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
    page = context.new_page()

    console_errors: list[str] = []
    page.on("pageerror", lambda err: console_errors.append(f"pageerror: {err}"))
    page.on(
        "console",
        lambda msg: console_errors.append(f"console.error: {msg.text}")
        if msg.type == "error"
        else None,
    )

    page.goto(url, wait_until="networkidle")
    page.wait_for_timeout(350)

    def wait_images() -> dict[str, int]:
        stats = page.evaluate(
            """async () => {
                const visible = Array.from(document.images).filter(i => i.offsetParent !== null);
                visible.forEach(img => { img.loading = "eager"; });
                await Promise.all(visible.map(img => {
                    if (img.complete && img.naturalWidth > 0) return Promise.resolve();
                    return new Promise(resolve => {
                        const t = setTimeout(resolve, 3000);
                        img.addEventListener("load", () => { clearTimeout(t); resolve(); }, { once: true });
                        img.addEventListener("error", () => { clearTimeout(t); resolve(); }, { once: true });
                    });
                }));
                const broken = visible.filter(i => i.naturalWidth === 0).length;
                return { total: visible.length, broken };
            }"""
        )
        page.wait_for_timeout(150)
        return stats

    # Verify zero horizontal overflow & zero topbar clipping across desktop + mobile widths
    for vw, vh in [(1280, 800), (390, 844), (1440, 960)]:
        page.set_viewport_size({"width": vw, "height": vh})
        page.wait_for_timeout(120)
        layout_chk = page.evaluate(
            """() => {
                const iw = window.innerWidth;
                const sw = document.documentElement.scrollWidth;
                const h1 = document.querySelector(".brand h1");
                const tabs = Array.from(document.querySelectorAll(".tab-btn"));
                const h1r = h1 ? h1.getBoundingClientRect() : null;
                const clippedTabs = tabs
                    .map(t => ({ text: t.textContent, r: t.getBoundingClientRect() }))
                    .filter(x => x.r.left < -0.5 || x.r.right > iw + 0.5);
                return {
                    iw,
                    sw,
                    h1Left: h1r ? h1r.left : 0,
                    h1Right: h1r ? h1r.right : 0,
                    clippedTabsCount: clippedTabs.length
                };
            }"""
        )
        if layout_chk["sw"] > layout_chk["iw"] + 1:
            raise RuntimeError(f"Horizontal overflow at {vw}px: scrollWidth={layout_chk['sw']} > innerWidth={layout_chk['iw']}")
        if layout_chk["h1Left"] < -0.5 or layout_chk["h1Right"] > layout_chk["iw"] + 0.5:
            raise RuntimeError(f"Topbar brand clipped at {vw}px: left={layout_chk['h1Left']}, right={layout_chk['h1Right']}")
        if layout_chk["clippedTabsCount"] > 0:
            raise RuntimeError(f"Topbar tabs clipped at {vw}px: count={layout_chk['clippedTabsCount']}")

    # 1. Tab 1: Atlas (default landing view showcasing 3-second showcase banner + full 120 illustrated cards)
    page.wait_for_timeout(200)
    atlas_stats = wait_images()
    if atlas_stats["broken"] > 0:
        raise RuntimeError(f"Atlas view has {atlas_stats['broken']} broken visible images!")
    atlas_out = ASSETS_DIR / "workbench-atlas.png"
    page.screenshot(path=str(atlas_out), type="png")
    print(f"[SHOT] {atlas_out.relative_to(REPO_ROOT)} (visible imgs: {atlas_stats['total']}, broken: 0)")

    # Quick smoke check: open detail modal on first illustrated card and verify modal artwork loads
    page.locator(".pcard-thumb").first.click()
    page.wait_for_timeout(250)
    modal_stats = wait_images()
    if modal_stats["broken"] > 0:
        raise RuntimeError(f"Card detail modal has {modal_stats['broken']} broken images!")
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    # 2. Tab 2: Mixer (curated 5-card cross-dim mix showing conflict + synergy + live 7-slot IR in one frame)
    page.locator('.tab-btn[data-tab="mixer"]').click()
    page.wait_for_timeout(250)
    curated_mix = [
        ("D3", "D3-06"),
        ("D4", "D4-06"),
        ("D5", "D5-01"),
        ("D6", "D6-01"),
        ("D7", "D7-07"),
    ]
    for dim_id, prefix in curated_mix:
        page.evaluate(
            """([dimId, pref]) => {
                const sel = document.querySelector(`select[data-mixer-add="${dimId}"]`);
                if (!sel) return;
                const opt = Array.from(sel.options).find(o => o.value.startsWith(pref + "-"));
                if (opt) {
                    sel.value = opt.value;
                    sel.dispatchEvent(new Event("change", { bubbles: true }));
                }
            }""",
            [dim_id, prefix],
        )
    page.wait_for_timeout(300)
    mixer_out = ASSETS_DIR / "workbench-mixer.png"
    page.screenshot(path=str(mixer_out), type="png")
    print(f"[SHOT] {mixer_out.relative_to(REPO_ROOT)}")

    # 3. Tab 3: 3x3 Poster Studio (Preset #0: all 9 full original D5 impact artworks + footer in full frame)
    page.set_viewport_size({"width": 1440, "height": 960})
    page.locator('.tab-btn[data-tab="poster"]').click()
    page.wait_for_timeout(350)
    studio_stats = wait_images()
    if studio_stats["broken"] > 0:
        raise RuntimeError(f"Studio view has {studio_stats['broken']} broken images!")
    studio_out = ASSETS_DIR / "workbench-studio.png"
    page.screenshot(path=str(studio_out), full_page=True, type="png")
    print(f"[SHOT] {studio_out.relative_to(REPO_ROOT)} (visible imgs: {studio_stats['total']}, broken: 0)")

    # Also smoke-check Preset #1 (9 original D2 6-knob style artworks) & Preset #2 (D7 seamless transition 9 cards)
    for preset_idx, preset_name in [(1, "6-knob styles"), (2, "D7 seamless transitions")]:
        page.locator("#posterPresetSelect").select_option(str(preset_idx))
        page.wait_for_timeout(250)
        p_stats = wait_images()
        if p_stats["broken"] > 0:
            raise RuntimeError(f"Studio Preset #{preset_idx} ({preset_name}) has {p_stats['broken']} broken images!")
        print(f"[CHECK] Studio Preset #{preset_idx} ({preset_name}) verified: {p_stats['total']} visible imgs, 0 broken")

    context.close()
    if console_errors:
        raise RuntimeError("Workbench console/page errors:\n" + "\n".join(console_errors))


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose manju-first-principles visual assets.")
    parser.add_argument("--only-arch", action="store_true", help="Render assets/architecture-pipeline.png only")
    parser.add_argument("--sheets", action="store_true", help="Render all 5 flagship PNG assets")
    parser.add_argument("--thumbs", action="store_true", help="Generate 24x 640px JPEG thumbnails from assets/panels/")
    parser.add_argument(
        "--card-thumbs",
        action="store_true",
        help="Compress assets/card_art/* to 640px EXIF-free progressive JPEG into both thumbs/ dirs",
    )
    parser.add_argument("--screenshots", action="store_true", help="Capture 3x 2x-Retina workbench screenshots")
    parser.add_argument("--all", action="store_true", help="Run --sheets, --thumbs (+ --card-thumbs if present), and --screenshots")
    args = parser.parse_args()

    if not any([args.only_arch, args.sheets, args.thumbs, args.card_thumbs, args.screenshots, args.all]):
        parser.print_help()
        return 1

    run_arch = args.only_arch and not (args.sheets or args.all)
    run_sheets = args.sheets or args.all
    run_thumbs = args.thumbs or args.all
    run_card_thumbs = args.card_thumbs or (args.all and CARD_ART_DIR.is_dir())
    run_shots = args.screenshots or args.all

    if run_thumbs:
        generate_thumbs()
    if run_card_thumbs:
        generate_card_thumbs()

    if run_arch or run_sheets or run_shots:
        sync_playwright = require_playwright()
        with sync_playwright() as p:
            browser = launch_browser(p)
            try:
                if run_arch:
                    generate_architecture(browser)
                if run_sheets:
                    generate_sheets(browser)
                if run_shots:
                    capture_workbench_screenshots(browser)
            finally:
                browser.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

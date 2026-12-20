#!/usr/bin/env python3
"""
manju-director CLI: Zero-dependency query, symptom triage, orthogonal mixer,
precision 11-rule + composable_pairs sub-axis semantic coupling engine,
and 7-slot Director IR composer for `manju-first-principles`.

Requires Python 3.10+ standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path
from typing import Any

ALL_CARDS_REL = Path("10-无限组合引擎与速查词卡") / "all-cards.json"
SCHEMA_REL = Path("01-本质公理与生成引擎") / "schema-and-taxonomy.json"

EXACT_FULL_CARD_RE = re.compile(r"^D[1-8]-[0-9]{2}-[a-z0-9_]+$")
EXACT_SHORT_CARD_RE = re.compile(r"^D[1-8]-[0-9]{2}$")
EXACT_DIM_RE = re.compile(r"^D[1-8]$")

FULL_ID_FIND_RE = re.compile(r"(?<![A-Za-z0-9_-])D[1-8]-[0-9]{2}-[a-z0-9_]+(?![A-Za-z0-9_-])")
SHORT_ID_FIND_RE = re.compile(r"(?<![A-Za-z0-9_-])D[1-8]-[0-9]{2}(?![A-Za-z0-9_-])")
SUB_AXIS_FIND_RE = re.compile(r"(?<![A-Za-z0-9_.-])D[1-8]\.[1-6](?![A-Za-z0-9_.-])")
RULE_REF_FIND_RE = re.compile(r"(?<![A-Za-z0-9_-])RULE-(?:SYN|CON)-[0-9]{2}(?![A-Za-z0-9_-])")

DIM_TO_IR_SLOT: dict[str, tuple[str, str]] = {
    "D1": ("1_dramatic_intent", "D1 叙事留存与冲突意图"),
    "D2": ("2_subject_medium_anchor", "D2 主体造型与媒介画风锚点"),
    "D3": ("3_light_color_atmosphere", "D3 光影明度、色温与大气层"),
    "D4": ("4_camera_framing_path", "D4 焦段构图与运镜轨迹"),
    "D5": ("5_physical_timeline", "D5 动作时间学与物理介质因果"),
    "D6": ("6_micro_performance", "D6 潜台词微表情与二次元夸张"),
    "D7": ("7_cut_audio_binding", "D7 剪辑切点与四层心理声学"),
}

# Exact semantic polarity guards & concept clusters mirrored 1:1 from the interactive workbench
OPPOSING_SEMANTIC_PAIRS: list[tuple[re.Pattern[str], re.Pattern[str]]] = [
    (re.compile(r"晃动|甩镜|抖动|环绕|横移|高速运镜|猛甩|剧烈位移"), re.compile(r"绝对锁定|锁定机位|固定机位|三脚架|静止凝视|微晃禁忌|零晃动")),
    (re.compile(r"锁定机位|固定机位|静止"), re.compile(r"甩镜|高速环绕|震频|晃动")),
    (re.compile(r"高饱和|过饱和|满屏发光|全屏高饱和|全屏亮光|光污染|强光过曝|绚丽光效"), re.compile(r"压低饱和|低饱和|克制饱和|去饱和|冷灰|暗场|压暗|防全屏光污染|降低饱和|空气透视衰减")),
    (re.compile(r"压低饱和|低饱和|暗场|压暗"), re.compile(r"高饱和|过饱和|强光|泛光")),
    (re.compile(r"高对比|强反差|刺目|过曝|硬影"), re.compile(r"低对比|柔化|雾化衰减|抬高远景黑位|空气透视")),
    (re.compile(r"高密排线|细排线|繁复花纹|碎线|复杂纹理"), re.compile(r"赛璐珞明度量化|闭合外轮廓|极简负空间")),
    (re.compile(r"高频硬切|全程高能|连续碎切"), re.compile(r"呼吸低谷|静止凝视|锯齿波|留白|静默断崖")),
]

GENERIC_NON_POLAR_BIGRAMS: set[str] = {
    "饱和", "对比", "明度", "光影", "光色", "色彩", "颜色", "镜头", "运镜", "机位",
    "构图", "画面", "画幅", "节奏", "声音", "音效", "动作", "特效", "表情", "表演",
    "线条", "轮廓", "空间", "时间", "背景", "主体", "角色", "场景", "材质", "质感",
    "风格", "画风", "模型", "视频", "漫画", "动画", "情绪", "视觉", "控制", "设计",
    "效果", "模式", "策略", "方法", "原则", "规则", "机制", "参数", "旋钮", "特征",
    "全屏", "局部", "高频", "高速", "强度", "幅度", "变化", "切换", "配合", "冲突",
}

SEMANTIC_CONCEPT_CLUSTERS: list[re.Pattern[str]] = [
    re.compile(r"晃动|甩镜|猛甩|抖动|剧烈震动|手持晃"),
    re.compile(r"环绕|横移|大跨度推进"),
    re.compile(r"高饱和|过饱和|满屏发光|全屏高饱和|光污染|强光过曝"),
    re.compile(r"高密排线|细排线|繁复花纹|碎线|密集排线"),
    re.compile(r"高频硬切|连续碎切|全程高能|碎片硬切"),
    re.compile(r"微表情|瞳孔|眼神|喉结|嘴角|指节"),
    re.compile(r"绝对锁定|锁定机位|三脚架|静止凝视"),
    re.compile(r"预真空|静音|静默|断崖|抽空"),
]

SEVERITY_RANK: dict[str, int] = {"conflict": 0, "warning": 1, "synergy": 2}
CERTAINTY_RANK: dict[str, int] = {
    "exact_id": 0,
    "short_id": 1,
    "sub_axis_feature": 2,
    "rule": 2,
    "sub_axis_hint": 3,
}

TRIAGE_PROFILES: list[dict[str, Any]] = [
    {
        "id": "S01",
        "title": "症状 01：画面精良，但观众前 3 秒就划走",
        "keywords": ["划走", "3秒", "三秒", "留存", "开场", "钩子", "完播", "空镜", "retention", "hook"],
        "axioms": ["AX5", "AX3"],
        "diag": "开场在堆空镜或世界观旁白，缺乏即时视觉异常与信息欠账，单镜信息过载让移动端零成本划走。",
        "steps": [
            "删掉开场空镜，第 0.5 秒直接抛出违背常识的视觉异常物或不可逆后果。",
            "首镜执行「1 主体 + 1 核心物理动作 + <=1 信息轨」认知负荷闸门。",
            "用具体道具物理状态（裂纹、滴血、倒计时燃烧）替代解释性旁白。",
        ],
        "rescue_prefixes": ["D1-01", "D1-02", "D1-03", "D1-13", "D5-19"],
    },
    {
        "id": "S02",
        "title": "症状 02：打戏像滑冰木偶，软绵绵毫无痛感",
        "keywords": ["打戏", "软绵", "滑冰", "痛感", "打击感", "无力", "飘", "hitstop", "impact", "floaty"],
        "axioms": ["AX1", "AX4"],
        "diag": "AI 视频默认输出线性匀速光流，缺少反向蓄力压缩、接触动量滞留顿帧、环境反作用与声音动态重置。",
        "steps": [
            "补齐「脚蹬地→拧胯→反向压缩」蓄力起势，按密蓄-空跨-急刹改写动作间距。",
            "AI 只出干净物理底片，后期截取接触帧做 3–5 帧顿帧微震 + 1–2 帧二值闪断。",
            "撞击前 80ms 抽空环境底噪与配乐，接触帧叠 0–20ms 瞬态裂响 + 20–60Hz 亚低频。",
        ],
        "rescue_prefixes": ["D5-01", "D5-03", "D5-05", "D5-12", "D7-07", "D7-09"],
    },
    {
        "id": "S03",
        "title": "症状 03：角色换个景别就换脸换衣服，连载崩成不同人",
        "keywords": ["换脸", "漂移", "换衣", "一致", "稳脸", "不像", "变脸", "drift", "consistency", "face"],
        "axioms": ["AX6", "AX3"],
        "diag": "缺乏跨视角几何拓扑锚点与源头回溯纪律，或在传了参考图后又在文本里复述五官引发条件冲突。",
        "steps": [
            "开拍前冻结 3–5 个跨视角不变的几何服饰锚点，用中性平光四视图锁死主资产源。",
            "多参考槽位模式（Seedance 2.5 / Vidu Q3）下，文本严禁复述五官发色，只写运动与光影变化。",
            "每一镜永远回溯主资产母图生成，严禁「第 2 镜生第 3 镜」链式递归衰减。",
        ],
        "rescue_prefixes": ["D2-12", "D2-14", "D2-15", "D8-01", "D8-02", "D8-10", "D8-12"],
    },
    {
        "id": "S04",
        "title": "症状 04：高速运镜时线条沸腾闪烁、建筑融化变形",
        "keywords": ["沸腾", "闪烁", "融化", "纹理", "排线", "抖", "boil", "flicker", "shimmer"],
        "axioms": ["AX6", "AX2"],
        "diag": "触犯 RULE-CON-02：密集细排线与繁复花纹叠加大跨度高速横摇，超出 3D VAE 时空 Patch 表征带宽。",
        "steps": [
            "改用高闭合外轮廓 + 2–3 阶清晰赛璐珞平涂，配合强逆光轮廓边帮 3D 注意力锁住边缘（RULE-SYN-03）。",
            "把超过 75 度的大幅环绕与甩镜收束到安全弧度，或拆成 1–2 秒短镜接力。",
            "复杂背景与高难位移改走首尾帧夹逼（Wan 2.2 VACE / Kling 4.0）。",
        ],
        "rescue_prefixes": ["D2-04", "D2-06", "D2-07", "D3-06", "D4-05", "D8-05", "D8-13"],
    },
    {
        "id": "S05",
        "title": "症状 05：角色演技走两极（僵硬面瘫或癫狂尖叫）",
        "keywords": ["面瘫", "尖叫", "僵硬", "表情", "演技", "假", "acting", "expression", "stiff"],
        "axioms": ["AX3", "AX5"],
        "diag": "提示词里写了抽象情绪形容词，模型滑向训练集极端表情均值，或在晃动镜头中淹没微表情。",
        "steps": [
            "删光抽象情绪词，改按「触发→想要→藏住→漏出→收回」写到眼睑、喉结、嘴角与手指位移。",
            "微表情特写必须锁定三脚架机位零晃动（避开 RULE-CON-01），或外包给杯水涟漪、指节发白与发丝滞后。",
            "需要漫画 Q 版崩坏时跨两档强制硬切独立镜，严禁单镜渐变融脸。",
        ],
        "rescue_prefixes": ["D6-01", "D6-03", "D6-04", "D6-06", "D6-10", "D4-07"],
    },
    {
        "id": "S06",
        "title": "症状 06：对话戏嘴型僵硬像恐怖谷，台词一长就漂移",
        "keywords": ["口型", "嘴型", "恐怖谷", "对白", "台词", "配音", "lipsync", "lip", "dialogue"],
        "axioms": ["AX4", "AX6"],
        "diag": "正面长镜头硬让 AI 同步长台词，违背二维动画 3–4 档离散简口型规律且暴露咬字瑕疵。",
        "steps": [
            "单镜台词死压在 10 字以内，把解释性台词砍成潜台词。",
            "将正面全脸说话镜头压至 30% 以下，其余 70% 用 J-Cut 声先画后切给听者微表情反打或过肩遮嘴。",
            "开口前留 0.3–0.6 秒吸气停顿，配合独立情感解耦 TTS 控制气口与时长。",
        ],
        "rescue_prefixes": ["D1-14", "D6-11", "D6-12", "D7-03", "D7-11", "D8-14"],
    },
    {
        "id": "S07",
        "title": "症状 07：打斗特效糊成一团白光，缩成竖屏分不清敌我",
        "keywords": ["白光", "光污染", "过曝", "泛白", "特效糊", "分不清", "剪影", "glow", "overexposed"],
        "axioms": ["AX2", "AX3"],
        "diag": "触犯 RULE-CON-03：满屏高饱和发光粒子把全画面明度拉平，彻底吞噬主体轮廓剪影。",
        "steps": [
            "发光特效总面积严控在画幅 25% 以内，触发瞬间同步压暗环境 2–3 档明度。",
            "改用「极细纯白芯 + 极窄高纯色边」替代大片半透明雾光，用硬边三阶烟火取代柔雾。",
            "落实前中后景三阶明度分离（明度区间互不重叠）与敌我固有明度二极对立。",
        ],
        "rescue_prefixes": ["D3-05", "D3-12", "D5-14", "D5-16", "D2-03"],
    },
    {
        "id": "S08",
        "title": "症状 08：双人近身肉搏必穿模、多手指或武器互换",
        "keywords": ["穿模", "融手", "多手指", "手指", "肉搏", "缠斗", "武器", "limb", "hand", "morph"],
        "axioms": ["AX6", "AX3"],
        "diag": "触犯 RULE-CON-05：单镜塞入多阶段肢体交错交互，超出文本交叉注意力与时空绑定上限。",
        "steps": [
            "立即启用漫画三段省略拆镜：镜一拍稳蓄力前摇 → 硬切省略缠斗中段 → 镜二拍受击弹射后果。",
            "单条视频死守「1 主动作 + <=2 交互主体」，复杂长兵器/格斗改走首尾帧夹逼或 V2V 动作迁移。",
            "半残废片可用剪辑截肢、局部定格叠 1 帧二值闪断直接救活。",
        ],
        "rescue_prefixes": ["D4-11", "D5-12", "D5-20", "D7-06", "D8-05", "D8-07", "D8-13"],
    },
    {
        "id": "S09",
        "title": "症状 09：整集从头燃到尾，看到 20 秒却眼神麻木滑走",
        "keywords": ["麻木", "疲劳", "节奏", "喘气", "高能", "呼吸", "无聊", "fatigue", "pacing"],
        "axioms": ["AX4", "AX5"],
        "diag": "触犯 RULE-CON-04：连续 15 秒以上碎片硬切配满音量重鼓点，迅速引发感官适应把高潮碾平为白噪音。",
        "steps": [
            "重排单集为锯齿呼吸波形：每 12–15 秒高能冲刺后，强插 3–4 秒静默低谷或静止凝视重置阈值。",
            "高潮前 1 秒把配乐做断崖静音，用极静骤爆拉满速度与冲击反差。",
            "按单集情绪色彩剧本在翻面点切换主色温与明度均值，打破 20 秒色彩适应疲劳。",
        ],
        "rescue_prefixes": ["D1-10", "D3-09", "D4-12", "D5-04", "D7-04", "D7-12"],
    },
    {
        "id": "S10",
        "title": "症状 10：画风像廉价 AI 网红漫，怕撞车也怕版权雷区",
        "keywords": ["网红漫", "画风", "版权", "撞车", "油腻", "塑料", "同质", "style", "copyright"],
        "axioms": ["AX2", "AX3"],
        "diag": "依赖默认审美或借用热门工作室/画师标签，导致模型坍缩进训练集拥挤均值坑。",
        "steps": [
            "删除所有工作室名、导演名与版权 IP 名，用六旋钮美术配方自定外轮廓闭合度、色阶数、阴影硬度与纸墨基底。",
            "将 90% 画幅饱和度压在 15–45% 克制区间，只留唯一高纯度世界观情绪刺色形成账号指纹。",
            "在情绪高潮单镜做媒介越界突变，并用跨媒介杂交公式造出专属世界观奇观。",
        ],
        "rescue_prefixes": ["D2-09", "D2-10", "D2-11", "D3-08", "D5-17", "D8-02"],
    },
    {
        "id": "S11",
        "title": "症状 11：单镜都好看，拼起来转场生硬像 PPT 幻灯片、人物空间瞬移",
        "keywords": ["转场", "PPT", "幻灯片", "生硬", "衔接", "瞬移", "跳切", "割裂", "transition", "splice", "bridge"],
        "axioms": ["AX1", "AX3", "AX4"],
        "diag": "孤立抽卡后硬拼镜头，缺少镜间动量速度曲线、视线锚点暴跳超 20% 屏宽、武器或空间拓扑在切点处断层，且音画齐刷刷同帧切断。",
        "steps": [
            "前期改用尾帧接力与首尾帧桥接（D7-13 / D8-05）拍出真实物理空间过渡，跨场景大跳变用前景爆烟、衣摆或光脉冲做 3–5 帧实体擦屏（D7-16 / D7-15）。",
            "动作与甩镜切点给镜尾做 3.5–4.5x 出镜加速与定向模糊，下镜以 3.0–4.0x 接速回落并提前 20ms 垫风切扫频（D7-14），视线锚点跨镜偏移压进 12% 半径内。",
            "彻底打破音画齐切：用 400–800ms J-Cut 新场景环境音提前铺路，用 350–600ms L-Cut 余震渐溶到下镜底噪，让听觉先一步牵引观众无痛过桥（D7-03 / D7-16）。",
        ],
        "rescue_prefixes": ["D7-13", "D7-14", "D7-15", "D7-16", "D7-05", "D8-05"],
    },
]


def cli_error(msg: str) -> int:
    print(f"[ERROR] {msg}", file=sys.stderr)
    return 2


def resolve_library_root(explicit_root: str | None) -> Path:
    candidates: list[Path] = []
    if explicit_root:
        candidates.append(Path(explicit_root).expanduser().resolve())
    env_root = os.environ.get("MANJU_LIB_ROOT")
    if env_root:
        candidates.append(Path(env_root).expanduser().resolve())

    script_path = Path(__file__).resolve()
    for parent in script_path.parents:
        candidates.append(parent)
    candidates.append(Path.cwd().resolve())
    candidates.append(Path.home() / "code" / "manju-first-principles")
    candidates.append(Path.home() / "manju-first-principles")

    seen: set[Path] = set()
    for cand in candidates:
        if cand in seen:
            continue
        seen.add(cand)
        if (cand / ALL_CARDS_REL).is_file() and (cand / SCHEMA_REL).is_file():
            return cand

    raise FileNotFoundError(
        "无法定位全库数据文件（需要 10-无限组合引擎与速查词卡/all-cards.json 与 "
        "01-本质公理与生成引擎/schema-and-taxonomy.json）。\n"
        "请先克隆仓库 https://github.com/Li-Evan/manju-first-principles，"
        "然后设置环境变量 MANJU_LIB_ROOT 或传入 --library-root。"
    )


def load_library(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    bundle = json.loads((root / ALL_CARDS_REL).read_text(encoding="utf-8"))
    schema = json.loads((root / SCHEMA_REL).read_text(encoding="utf-8"))
    return bundle, schema


def short_id(card_id: str) -> str:
    return card_id[:5]


def matches_short(card: dict[str, Any], short_list: list[str]) -> bool:
    cid = card["id"]
    return any(cid == p or cid.startswith(p + "-") for p in short_list)


def cards_by_shorts(cards: list[dict[str, Any]], short_list: list[str]) -> list[dict[str, Any]]:
    return [c for c in cards if matches_short(c, short_list)]


def has_any_short(cards: list[dict[str, Any]], short_list: list[str]) -> bool:
    return any(matches_short(c, short_list) for c in cards)


def pair_keys_between(cards_a: list[dict[str, Any]], cards_b: list[dict[str, Any]]) -> set[str]:
    keys: set[str] = set()
    for a in cards_a:
        for b in cards_b:
            if a["id"] != b["id"]:
                keys.add("|".join(sorted([a["id"], b["id"]])))
    return keys


def resolve_card_ref_strict(ref: str, cards: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str | None]:
    """Require exact full card ID (D5-01-momentum_arrest_recoil) or exact short ID (D5-01)."""
    cleaned = ref.strip()
    if not cleaned:
        return None, "卡片编号不能为空"

    # Normalize dimension prefix uppercase for short/full check while keeping slug lowercase
    if re.match(r"^[dD][1-8]-[0-9]{2}$", cleaned):
        norm_short = cleaned.upper()
        matches = [c for c in cards if short_id(c["id"]) == norm_short]
        if len(matches) == 1:
            return matches[0], None
        if len(matches) > 1:
            return None, f"短编号 {cleaned!r} 存在多个模糊匹配，请传入完整卡片 ID"
        return None, f"未找到卡片短编号: {cleaned!r}"

    if re.match(r"^[dD][1-8]-[0-9]{2}-[A-Za-z0-9_]+$", cleaned):
        norm_full = cleaned[0].upper() + cleaned[1:].lower()
        for c in cards:
            if c["id"] == norm_full:
                return c, None
        return None, f"未找到完整卡片 ID: {cleaned!r}"

    return None, f"卡片编号格式不精确或非法: {cleaned!r}（仅接受精确短编号如 D5-01 或完整 ID 如 D5-01-momentum_arrest_recoil）"


def extract_cjk_bigrams(text: str) -> set[str]:
    cleaned = re.sub(r"[^\u4e00-\u9fa5]", "", str(text or ""))
    return {cleaned[i : i + 2] for i in range(len(cleaned) - 1)}


def shares_semantic_cluster(text_a: str, text_b: str) -> bool:
    return any(rx.search(text_a) and rx.search(text_b) for rx in SEMANTIC_CONCEPT_CLUSTERS)


def evaluate_cross_dim_rules(
    chosen: list[dict[str, Any]],
    bundle: dict[str, Any],
) -> list[dict[str, Any]]:
    """Evaluate all 11 cross-dimension rules with exact triggering card-pair tracking."""
    rule_by_id = {r["id"]: r for r in bundle.get("cross_dimension_rules", [])}
    alerts: list[dict[str, Any]] = []
    if not chosen:
        return alerts

    def push(
        rule_id: str,
        severity: str,
        note: str | None = None,
        trigger_pair_keys: set[str] | None = None,
    ) -> None:
        r = rule_by_id.get(rule_id)
        if not r:
            return
        alerts.append(
            {
                "id": r["id"],
                "severity": severity,
                "name_zh": r["name_zh"],
                "rule": r["rule"],
                "mechanism": note or r["mechanism"],
                "trigger_pair_keys": trigger_pair_keys or set(),
            }
        )

    # 6 Synergies
    if (
        has_any_short(chosen, ["D3-04", "D3-05", "D3-06", "D3-12"])
        and has_any_short(chosen, ["D5-01", "D5-02", "D5-03", "D5-04", "D5-10", "D5-11", "D5-12", "D5-18"])
        and has_any_short(chosen, ["D7-07", "D7-08", "D7-09"])
    ):
        push("RULE-SYN-01", "synergy")

    if (
        has_any_short(chosen, ["D1-05", "D1-06", "D1-07", "D1-09"])
        and has_any_short(chosen, ["D4-02", "D4-07", "D4-09"])
        and has_any_short(chosen, ["D6-01", "D6-02", "D6-03", "D6-04", "D6-05", "D6-11"])
    ):
        push("RULE-SYN-02", "synergy")

    if (
        has_any_short(chosen, ["D2-03", "D2-04", "D2-07", "D2-12"])
        and has_any_short(chosen, ["D3-05", "D3-06"])
        and has_any_short(chosen, ["D8-01", "D8-02", "D8-04", "D8-05", "D8-06", "D8-13"])
    ):
        push("RULE-SYN-03", "synergy")

    if (
        has_any_short(chosen, ["D5-03", "D5-04", "D5-05", "D5-20"])
        and has_any_short(chosen, ["D4-11", "D4-13"])
        and has_any_short(chosen, ["D1-02", "D1-08", "D1-09", "D1-11"])
    ):
        push("RULE-SYN-04", "synergy")

    if (
        has_any_short(chosen, ["D2-06", "D2-11"])
        and has_any_short(chosen, ["D3-04", "D3-08"])
        and has_any_short(chosen, ["D5-10", "D5-11"])
    ):
        push("RULE-SYN-05", "synergy")

    if (
        has_any_short(chosen, ["D7-03", "D7-11"])
        and has_any_short(chosen, ["D6-01", "D6-02", "D6-11", "D6-12"])
        and has_any_short(chosen, ["D1-07", "D1-08", "D1-14"])
    ):
        push("RULE-SYN-06", "synergy")

    # 5 Conflict / Warning Rules
    shake_cards = cards_by_shorts(chosen, ["D4-06", "D5-18"])
    orbit_cards = cards_by_shorts(chosen, ["D4-05"])
    micro_cards = cards_by_shorts(chosen, ["D6-01", "D6-02", "D6-03", "D6-04", "D6-05", "D6-07", "D6-11"])
    if shake_cards and micro_cards:
        push("RULE-CON-01", "conflict", None, pair_keys_between(shake_cards, micro_cards))
    elif orbit_cards and micro_cards:
        push(
            "RULE-CON-01",
            "warning",
            "所选弧线跟拍/环绕与细腻微表情同镜，请确认运动幅度压在 15–30 度缓移或拆出独立定机位特写。",
            pair_keys_between(orbit_cards, micro_cards),
        )

    dense_tex = cards_by_shorts(chosen, ["D2-06", "D2-08", "D2-09"])
    fast_cam = cards_by_shorts(chosen, ["D4-05", "D4-06"])
    if dense_tex and fast_cam:
        pkeys = pair_keys_between(dense_tex, fast_cam)
        if has_any_short(chosen, ["D8-05", "D8-13"]):
            push(
                "RULE-CON-02",
                "warning",
                "已搭配防沸腾/首尾帧稳控卡，但细密排线/肌理撞高速运镜仍需压低背景排线密度并缩短单镜时长。",
                pkeys,
            )
        else:
            push("RULE-CON-02", "conflict", None, pkeys)

    glow_d3 = cards_by_shorts(chosen, ["D3-07", "D3-11"])
    bright_d5 = cards_by_shorts(chosen, ["D5-14", "D5-16", "D5-17"])
    has_light_budget = has_any_short(chosen, ["D3-05", "D3-06", "D3-12"])
    if glow_d3 and bright_d5 and not has_light_budget:
        sev = "conflict" if (has_any_short(chosen, ["D3-11"]) and has_any_short(chosen, ["D5-16"])) else "warning"
        push(
            "RULE-CON-03",
            sev,
            "光色渲染与高能特效叠加且尚未引入 D3-12（发光面积 <=25%）或 D3-06 暗景剪影剥离，请核对主体明度防过曝。",
            pair_keys_between(glow_d3, bright_d5),
        )

    high_d1 = cards_by_shorts(chosen, ["D1-05", "D1-08", "D1-11", "D1-12"])
    high_d7 = cards_by_shorts(chosen, ["D7-02", "D7-07", "D7-08", "D7-09"])
    has_breathing = has_any_short(chosen, ["D1-10", "D4-12", "D5-04", "D7-04", "D7-12"])
    if high_d1 and high_d7 and not has_breathing:
        push(
            "RULE-CON-04",
            "warning",
            "高密反转节拍叠加高频打击剪辑且未配置呼吸低谷卡（如 D1-10 / D7-04），整集连播超 15 秒易引发感官麻木。",
            pair_keys_between(high_d1, high_d7),
        )

    complex_d5 = cards_by_shorts(chosen, ["D5-13", "D5-15", "D5-17", "D5-20"])
    direct_d8 = cards_by_shorts(chosen, ["D8-06", "D8-08", "D8-09", "D8-10"])
    has_split_guard = has_any_short(chosen, ["D4-11", "D8-05", "D8-07", "D1-03"])
    if complex_d5 and direct_d8 and not has_split_guard:
        push(
            "RULE-CON-05",
            "warning",
            "待人工核对：复杂多阶段物理/连锁特效走单镜直出链路，请确保单镜 <=2 个动作阶段、<=2 个交互主体，否则拆镜或改用 D8-05 首尾帧夹逼。",
            pair_keys_between(complex_d5, direct_d8),
        )

    return alerts


def match_composable_pairs(chosen: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mirror HTML workbench matchComposablePairs 1:1 (exact_id, short_id, sub_axis_feature, sub_axis_hint)."""
    canonical = sorted(chosen, key=lambda c: c["id"])
    best_by_pair: dict[str, dict[str, Any]] = {}

    for c in canonical:
        for p in c.get("composable_pairs", []):
            target = str(p.get("target_dimension_or_card", ""))
            full_refs = FULL_ID_FIND_RE.findall(target)
            short_refs = SHORT_ID_FIND_RE.findall(target)
            sub_refs = SUB_AXIS_FIND_RE.findall(target)
            linked_rules = RULE_REF_FIND_RE.findall(target)

            hits: list[tuple[dict[str, Any], str]] = []

            if full_refs or short_refs:
                for o in canonical:
                    if o["id"] == c["id"]:
                        continue
                    if o["id"] in full_refs:
                        hits.append((o, "exact_id"))
                    elif any(o["id"].startswith(sr + "-") for sr in short_refs):
                        hits.append((o, "short_id"))
            elif sub_refs:
                desc_part = RULE_REF_FIND_RE.sub("", SUB_AXIS_FIND_RE.sub("", target)).strip()
                desc_bigrams = extract_cjk_bigrams(desc_part)
                for o in canonical:
                    if o["id"] == c["id"]:
                        continue
                    if o["sub_axis"] not in sub_refs:
                        continue

                    cand_text = " ".join(
                        [
                            o.get("name_zh", ""),
                            " ".join(o.get("aliases_deconstructed", [])),
                            o.get("one_line_hook", ""),
                        ]
                    )
                    is_opposite = any(
                        t_re.search(desc_part) and c_re.search(cand_text)
                        for t_re, c_re in OPPOSING_SEMANTIC_PAIRS
                    )
                    if is_opposite:
                        continue

                    cand_bigrams = extract_cjk_bigrams(cand_text)
                    specific_overlap = sum(
                        1
                        for bg in desc_bigrams
                        if bg not in GENERIC_NON_POLAR_BIGRAMS and bg in cand_bigrams
                    )

                    if specific_overlap >= 1 or shares_semantic_cluster(desc_part, cand_text):
                        hits.append((o, "sub_axis_feature"))
                    elif p["relation"] != "conflict_avoid":
                        hits.append((o, "sub_axis_hint"))

            for target_card, match_mode in hits:
                pair_ids = sorted([c["id"], target_card["id"]])
                pair_key = "|".join(pair_ids)
                if p["relation"] == "conflict_avoid":
                    severity = "conflict"
                    tag = "卡片直连 · 已确认冲突"
                elif match_mode == "sub_axis_hint":
                    severity = "warning"
                    tag = f"子轴参考 · {p['relation']}"
                else:
                    severity = "synergy"
                    tag = f"卡片直连 · {p['relation']}"

                certainty_rank = CERTAINTY_RANK.get(match_mode, 3)
                candidate = {
                    "pair_key": pair_key,
                    "source": c["id"],
                    "target": target_card["id"],
                    "card_ids": pair_ids,
                    "from_zh": c["name_zh"],
                    "to_zh": target_card["name_zh"],
                    "relation": p["relation"],
                    "match_mode": match_mode,
                    "certainty_rank": certainty_rank,
                    "severity": severity,
                    "tag": tag,
                    "linked_rules": linked_rules,
                    "combined_effect": p["combined_effect"],
                }

                prev = best_by_pair.get(pair_key)
                if (
                    prev is None
                    or SEVERITY_RANK[candidate["severity"]] < SEVERITY_RANK[prev["severity"]]
                    or (
                        SEVERITY_RANK[candidate["severity"]] == SEVERITY_RANK[prev["severity"]]
                        and candidate["certainty_rank"] < prev["certainty_rank"]
                    )
                    or (
                        SEVERITY_RANK[candidate["severity"]] == SEVERITY_RANK[prev["severity"]]
                        and candidate["certainty_rank"] == prev["certainty_rank"]
                        and c["id"] < prev["card_ids"][0]
                    )
                ):
                    best_by_pair[pair_key] = candidate

    return sorted(
        best_by_pair.values(),
        key=lambda x: (SEVERITY_RANK[x["severity"]], x["certainty_rank"], x["pair_key"]),
    )


def compute_coupling_report(
    chosen: list[dict[str, Any]],
    bundle: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Mirror HTML workbench computeCouplingReport 1:1 (rules + composable pairs + cross-layer merge)."""
    canonical = sorted(chosen, key=lambda c: c["id"])
    raw_rules = evaluate_cross_dim_rules(canonical, bundle)
    pairs = match_composable_pairs(canonical)

    conflict_pair_by_key = {dp["pair_key"]: dp for dp in pairs if dp["relation"] == "conflict_avoid"}
    merged_rules: list[dict[str, Any]] = []

    for r in raw_rules:
        t_keys: set[str] = r.get("trigger_pair_keys", set())
        if r["severity"] != "synergy" and t_keys:
            matched_dps = [conflict_pair_by_key[pk] for pk in t_keys if pk in conflict_pair_by_key]
            if len(matched_dps) == len(t_keys) and matched_dps:
                for dp in matched_dps:
                    if SEVERITY_RANK[r["severity"]] < SEVERITY_RANK[dp["severity"]]:
                        dp["severity"] = r["severity"]
                    if r["id"] not in dp["tag"]:
                        dp["tag"] = f"{dp['tag']} / {r['id']}"
                continue
        merged_rules.append(
            {
                "id": r["id"],
                "severity": r["severity"],
                "name_zh": r["name_zh"],
                "rule": r["rule"],
                "mechanism": r["mechanism"],
            }
        )

    unified: list[dict[str, Any]] = []
    for r in merged_rules:
        sev_label = "已确认冲突" if r["severity"] == "conflict" else ("需核对风险" if r["severity"] == "warning" else "协同增益")
        unified.append(
            {
                "kind": "rule",
                "id": r["id"],
                "severity": r["severity"],
                "certainty_rank": CERTAINTY_RANK["rule"],
                "sort_key": r["id"],
                "title": f"[{r['id']} · {sev_label}] {r['name_zh']}",
                "body": r["rule"],
                "detail": r["mechanism"],
            }
        )
    for dp in pairs:
        unified.append(
            {
                "kind": "pair",
                "id": dp["pair_key"],
                "severity": dp["severity"],
                "certainty_rank": dp["certainty_rank"],
                "sort_key": dp["pair_key"],
                "match_mode": dp["match_mode"],
                "relation": dp["relation"],
                "title": f"[{dp['tag']}] {dp['from_zh']} × {dp['to_zh']}",
                "body": dp["combined_effect"],
                "detail": f"{short_id(dp['source'])} -> {short_id(dp['target'])} ({dp['match_mode']})",
            }
        )

    unified.sort(key=lambda x: (SEVERITY_RANK[x["severity"]], x["certainty_rank"], x["sort_key"]))
    return merged_rules, pairs, unified


def compose_mix_payload(
    chosen: list[dict[str, Any]],
    bundle: dict[str, Any],
    target_family: str | None = None,
) -> dict[str, Any]:
    rule_hits, pair_hits, unified_alerts = compute_coupling_report(chosen, bundle)
    ir_slots: dict[str, list[dict[str, str]]] = {slot: [] for slot, _ in DIM_TO_IR_SLOT.values()}
    d8_notes: list[dict[str, str]] = []
    avoid_words: list[str] = []
    model_notes: dict[str, list[dict[str, str]]] = {}

    families_meta = {m["id"]: m for m in bundle.get("enums", {}).get("model_families", [])}

    for card in chosen:
        dim = card["dimension"]
        pts = card.get("prompt_translation_strategy", {})
        ir_bp = pts.get("ir_blueprint", "")
        if dim in DIM_TO_IR_SLOT:
            slot_key = DIM_TO_IR_SLOT[dim][0]
            ir_slots[slot_key].append(
                {
                    "card_id": card["id"],
                    "name_zh": card["name_zh"],
                    "ir_blueprint": ir_bp,
                }
            )
        else:
            d8_notes.append(
                {
                    "card_id": card["id"],
                    "name_zh": card["name_zh"],
                    "ir_blueprint": ir_bp,
                }
            )
        for aw in pts.get("avoid_words", []):
            if aw not in avoid_words:
                avoid_words.append(aw)

        adaptations = pts.get("model_adaptations", {})
        for fam, text in adaptations.items():
            if target_family and target_family != "all" and fam != target_family:
                continue
            model_notes.setdefault(fam, []).append(
                {"card_id": card["id"], "name_zh": card["name_zh"], "guidance": text}
            )

    conflicts_cnt = sum(1 for a in unified_alerts if a["severity"] == "conflict")
    warnings_cnt = sum(1 for a in unified_alerts if a["severity"] == "warning")
    synergies_cnt = sum(1 for a in unified_alerts if a["severity"] == "synergy")

    return {
        "selected_cards": [
            {
                "id": c["id"],
                "dimension": c["dimension"],
                "sub_axis": c["sub_axis"],
                "name_zh": c["name_zh"],
                "name_en": c["name_en"],
                "axioms": c["axioms"],
                "one_line_hook": c["one_line_hook"],
                "knobs": [
                    {
                        "knob_id": k["knob_id"],
                        "name_zh": k["name_zh"],
                        "range_or_options": k["range_or_options"],
                        "default_baseline": k["default_baseline"],
                    }
                    for k in c["control_knobs"]
                ],
            }
            for c in chosen
        ],
        "coupling_summary": {
            "conflicts": conflicts_cnt,
            "warnings": warnings_cnt,
            "synergies": synergies_cnt,
            "has_conflict": conflicts_cnt > 0,
        },
        "coupling_alerts": unified_alerts,
        "cross_dimension_rules_triggered": rule_hits,
        "direct_card_pair_links": pair_hits,
        "director_ir_7_slots": ir_slots,
        "pipeline_d8_directives": d8_notes,
        "avoid_words": avoid_words,
        "target_model_guidance": {
            fam: {
                "label_zh": families_meta.get(fam, {}).get("label_zh", fam),
                "compiler_focus": families_meta.get(fam, {}).get("compiler_focus", ""),
                "card_rules": notes,
            }
            for fam, notes in model_notes.items()
        },
    }


def search_cards(query: str, cards: list[dict[str, Any]], limit: int = 10) -> list[tuple[int, dict[str, Any]]]:
    q = query.strip().lower()
    tokens = [t for t in re.split(r"[\s,+/]+", q) if t]
    scored: list[tuple[int, dict[str, Any]]] = []

    for c in cards:
        score = 0
        cid_low = c["id"].lower()
        name_zh = c["name_zh"].lower()
        name_en = c["name_en"].lower()
        aliases = [a.lower() for a in c.get("aliases_deconstructed", [])]
        hook = c.get("one_line_hook", "").lower()
        mech = json.dumps(c.get("essence_mechanism", {}), ensure_ascii=False).lower()
        knobs = json.dumps(c.get("control_knobs", []), ensure_ascii=False).lower()
        when_use = " ".join(c.get("when_to_use", [])).lower()
        ex_titles = " ".join(e.get("title", "") for e in c.get("original_examples", [])).lower()

        if q == cid_low or q == short_id(cid_low):
            score += 120
        elif q in cid_low:
            score += 60
        if q in name_zh or q in name_en:
            score += 55
        if any(q == a for a in aliases):
            score += 90
        elif any(q in a for a in aliases):
            score += 50
        if q in hook:
            score += 30
        if q in knobs:
            score += 22
        if q in mech:
            score += 15
        if q in when_use or q in ex_titles:
            score += 12

        if len(tokens) > 1:
            token_hits = 0
            combined = " ".join([cid_low, name_zh, name_en, " ".join(aliases), hook, knobs, mech, when_use, ex_titles])
            for tok in tokens:
                if tok in combined:
                    token_hits += 1
            if token_hits == len(tokens):
                score += 25 + token_hits * 5
            elif token_hits > 0:
                score += token_hits * 6

        if score > 0:
            scored.append((score, c))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return scored[:limit]


def diagnose_symptom(symptom: str, cards: list[dict[str, Any]]) -> dict[str, Any]:
    q = symptom.strip().lower()
    tokens = [t for t in re.split(r"[\s,+/]+", q) if t]

    matched_profiles: list[tuple[int, dict[str, Any]]] = []
    for prof in TRIAGE_PROFILES:
        score = 0
        blob = (
            prof["title"] + " " + prof["diag"] + " " + " ".join(prof["steps"]) + " " + " ".join(prof["keywords"])
        ).lower()
        if q in blob:
            score += 40
        for kw in prof["keywords"]:
            if kw.lower() in q or q in kw.lower():
                score += 30
        for tok in tokens:
            if tok in blob:
                score += 12
        if score > 0:
            matched_profiles.append((score, prof))
    matched_profiles.sort(key=lambda x: -x[0])

    matched_cards: list[tuple[int, dict[str, Any]]] = []
    for c in cards:
        score = 0
        fm = c.get("essence_mechanism", {}).get("failure_mode_if_misunderstood", "").lower()
        wnu = " ".join(c.get("when_not_to_use", [])).lower()
        hook = c.get("one_line_hook", "").lower()
        name = (c["name_zh"] + " " + c["name_en"] + " " + " ".join(c.get("aliases_deconstructed", []))).lower()
        is_fault_card = c.get("sub_axis") == "D8.4"
        if q in name:
            score += 35
        if q in fm or q in wnu:
            score += 28
        if q in hook:
            score += 20
        for tok in tokens:
            if tok in fm or tok in wnu or tok in name or tok in hook:
                score += 10
        if score > 0 and is_fault_card:
            score += 20
        if score > 0:
            matched_cards.append((score, c))
    matched_cards.sort(key=lambda x: (-x[0], x[1]["id"]))

    card_by_short = {short_id(c["id"]): c for c in cards}
    top_profiles = []
    for _, prof in matched_profiles[:3]:
        top_profiles.append(
            {
                "id": prof["id"],
                "title": prof["title"],
                "axioms": prof["axioms"],
                "diagnosis": prof["diag"],
                "surgical_steps": prof["steps"],
                "rescue_cards": [
                    {
                        "id": card_by_short[p]["id"],
                        "name_zh": card_by_short[p]["name_zh"],
                        "one_line_hook": card_by_short[p]["one_line_hook"],
                    }
                    for p in prof["rescue_prefixes"]
                    if p in card_by_short
                ],
            }
        )

    return {
        "query": symptom,
        "matched_triage_profiles": top_profiles,
        "related_cards": [
            {
                "id": c["id"],
                "sub_axis": c["sub_axis"],
                "name_zh": c["name_zh"],
                "one_line_hook": c["one_line_hook"],
                "failure_mode": c["essence_mechanism"]["failure_mode_if_misunderstood"],
            }
            for _, c in matched_cards[:6]
        ],
    }


def pick_random_mix(
    cards: list[dict[str, Any]],
    bundle: dict[str, Any],
    genre: str | None,
    count: int,
    seed: int | None,
    dims_filter: list[str] | None = None,
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    by_dim: dict[str, list[dict[str, Any]]] = {}
    for c in cards:
        by_dim.setdefault(c["dimension"], []).append(c)

    candidate_dims = list(dims_filter) if dims_filter else sorted(by_dim.keys())
    k = count

    def card_matches_genre(c: dict[str, Any], g: str) -> bool:
        return any(ex.get("genre") == g for ex in c.get("original_examples", []))

    best_pick: list[dict[str, Any]] = []
    best_score = -10**9

    for _ in range(32):
        chosen_dims = rng.sample(candidate_dims, k) if len(candidate_dims) > k else list(candidate_dims)
        chosen_dims.sort()
        pick: list[dict[str, Any]] = []
        for dim in chosen_dims:
            pool = by_dim[dim]
            if genre:
                preferred = [c for c in pool if card_matches_genre(c, genre)]
                if preferred:
                    pool = preferred
            pick.append(rng.choice(pool))

        _, _, unified = compute_coupling_report(pick, bundle)
        conflicts = sum(1 for a in unified if a["severity"] == "conflict")
        warnings = sum(1 for a in unified if a["severity"] == "warning")
        synergies = sum(1 for a in unified if a["severity"] == "synergy")
        score = synergies * 5 - conflicts * 20 - warnings * 2
        if score > best_score:
            best_score = score
            best_pick = pick
        if conflicts == 0 and synergies >= 1:
            break

    return best_pick


def print_card_detail(card: dict[str, Any], target_family: str | None = None) -> None:
    print(f"=== {card['id']} | {card['name_zh']} ({card['name_en']}) ===")
    print(f"维度/子轴: {card['dimension']} / {card['sub_axis']} | 锚定公理: {', '.join(card['axioms'])} | 难度: {card['difficulty']}")
    if card.get("aliases_deconstructed"):
        print(f"拆解俗称: {' / '.join(card['aliases_deconstructed'])}")
    print(f"一句话钩子: {card['one_line_hook']}\n")

    mech = card["essence_mechanism"]
    print("[底层机理]")
    print(f"  - 物理/认知规律: {mech['physical_or_cognitive_law']}")
    print(f"  - 生效原因: {mech['why_it_works']}")
    print(f"  - 照搬误用后果: {mech['failure_mode_if_misunderstood']}\n")

    print(f"[可调旋钮 ({len(card['control_knobs'])})]")
    for k in card["control_knobs"]:
        print(f"  * {k['name_zh']} (`{k['knob_id']}`) [{k['range_or_options']}] 默认: {k['default_baseline']}")
        print(f"    低端: {k['low_end_effect']}")
        print(f"    高端: {k['high_end_effect']}")

    print("\n[画面/声音可验特征]")
    for sig in card["visual_or_auditory_signature"]:
        print(f"  - {sig}")

    arn = card["aspect_ratio_notes"]
    print("\n[画幅差异]")
    print(f"  - 9:16 竖屏: {arn['vertical_9_16']}")
    print(f"  - 16:9 横屏: {arn['horizontal_16_9']}")

    print("\n[何时使用 / 何时禁用]")
    for w in card["when_to_use"]:
        print(f"  + {w}")
    for w in card["when_not_to_use"]:
        print(f"  - {w}")

    pts = card["prompt_translation_strategy"]
    print("\n[Director IR 蓝图与跨模型编译]")
    print(f"  IR Blueprint: {pts['ir_blueprint']}")
    print(f"  Avoid Words : {', '.join(pts['avoid_words'])}")
    for fam, txt in pts["model_adaptations"].items():
        if target_family and target_family != "all" and fam != target_family:
            continue
        print(f"  [{fam}] {txt}")

    print(f"\n[原创双语案例 ({len(card['original_examples'])})]")
    for idx, ex in enumerate(card["original_examples"], 1):
        cps = ex["compiled_prompt_sample"]
        print(f"  #{idx} {ex['title']} ({ex['genre']}) -> 目标家族: {cps['target_family']}")
        print(f"     旋钮: {json.dumps(ex['knob_settings'], ensure_ascii=False)}")
        print(f"     IR  : {ex['director_ir']}")
        print(f"     ZH  : {cps['prompt_zh']}")
        print(f"     EN  : {cps['prompt_en']}")


def print_mix_report(payload: dict[str, Any]) -> None:
    cards = payload["selected_cards"]
    summary = payload["coupling_summary"]
    alerts = payload["coupling_alerts"]
    print("=== 正交原理混配与 Director IR 生成报告 ===")
    print(f"已选卡片 ({len(cards)} 张): " + " + ".join(f"{c['id']} ({c['name_zh']})" for c in cards))

    print(
        f"\n[1. 跨维耦合与卡片关联体检 (冲突 {summary['conflicts']} · 风险 {summary['warnings']} · 协同 {summary['synergies']})]"
    )
    if not alerts:
        print("  - 未触发预设冲突或特定联动，可按正交旋钮自由执行。")
    else:
        badge = {"conflict": "CONFLICT 冲突拦截", "warning": "WARN 需核对风险", "synergy": "SYNERGY 协同增益"}
        for a in alerts:
            print(f"  * [{badge.get(a['severity'], a['severity'])}] {a['title']}")
            print(f"    说明: {a['body']}")
            if a.get("detail"):
                print(f"    细节: {a['detail']}")

    print("\n[2. 7 槽位 Director IR 骨架]")
    for slot_key, slot_label in DIM_TO_IR_SLOT.values():
        items = payload["director_ir_7_slots"].get(slot_key, [])
        if items:
            print(f"  {slot_key} ({slot_label}):")
            for it in items:
                print(f"    - [{short_id(it['card_id'])} {it['name_zh']}] {it['ir_blueprint']}")
        else:
            print(f"  {slot_key} ({slot_label}): (未选此维卡片，保持全集基线默认)")

    if payload["pipeline_d8_directives"]:
        print("\n[3. D8 管线与一致性指令]")
        for it in payload["pipeline_d8_directives"]:
            print(f"  - [{short_id(it['card_id'])} {it['name_zh']}] {it['ir_blueprint']}")

    print("\n[4. 核心可调旋钮速览]")
    for c in cards:
        knob_str = " | ".join(f"{k['name_zh']}={k['default_baseline']} ({k['range_or_options']})" for k in c["knobs"][:3])
        print(f"  - {short_id(c['id'])} {c['name_zh']}: {knob_str}")

    if payload["avoid_words"]:
        print("\n[5. 本组合禁用玄学/雷区词]")
        print("  " + "、".join(payload["avoid_words"][:20]))

    if payload["target_model_guidance"]:
        print("\n[6. 跨模型家族编译要点]")
        for fam, info in payload["target_model_guidance"].items():
            print(f"  * {fam} ({info['label_zh']})")
            if info["compiler_focus"]:
                print(f"    总原则: {info['compiler_focus']}")
            for nr in info["card_rules"]:
                print(f"    - [{short_id(nr['card_id'])}] {nr['guidance']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI 漫剧第一性原理全栈创作库 CLI 查询、症状分诊与正交混配器"
    )
    parser.add_argument("--library-root", help="显式指定 manju-first-principles 仓库根目录")
    parser.add_argument("--search", help="按关键词、机制或市面俗称检索原理解构卡")
    parser.add_argument("--dim", help="按维度过滤卡片（D1–D8）")
    parser.add_argument("--sub", help="按子轴过滤卡片（如 D5.2）")
    parser.add_argument("--card", help="查看单张卡片完整详情（仅接受精确短号 D5-01 或完整 ID）")
    parser.add_argument("--symptom", help="按翻车症状关键词做根因分诊与外科修复推荐")
    parser.add_argument("--mix", help="逗号分隔精确卡片编号（如 D1-01,D5-01,D7-07），输出耦合检测与 7 槽 Director IR")
    parser.add_argument("--random", action="store_true", help="随机跨维正交抽卡并生成混配方案")
    parser.add_argument("--genre", help="配合 --random 使用，优先抽取匹配题材的卡片（如 ancient_wuxia）")
    parser.add_argument("--dims", help="配合 --random 使用，限定不重复抽卡维度（如 D1,D2,D3,D5）")
    parser.add_argument("--count", type=int, default=4, help="配合 --random 使用，抽取维度数量（默认 4，须 >= 1）")
    parser.add_argument("--seed", type=int, help="配合 --random 使用，固定随机种子便于复现")
    parser.add_argument("--target", help="指定模型家族编译过滤（合法模型家族 ID 或 all）")
    parser.add_argument("--limit", type=int, default=10, help="--search 最多返回条数（默认 10，须 >= 1）")
    parser.add_argument("--list-dims", action="store_true", help="列出 8 大维度与 38 条子轴")
    parser.add_argument("--list-rules", action="store_true", help="列出 11 条跨维耦合定律")
    parser.add_argument("--list-genres", action="store_true", help="列出内置题材标签与 6 类模型家族")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出结果")
    args = parser.parse_args()

    # Global strict parameter validation before loading or dispatching
    if args.limit <= 0:
        return cli_error(f"--limit 必须为正整数，实为 {args.limit}")
    if args.count <= 0:
        return cli_error(f"--count 必须为正整数，实为 {args.count}")

    try:
        lib_root = resolve_library_root(args.library_root)
        bundle, _ = load_library(lib_root)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    cards: list[dict[str, Any]] = bundle["cards"]
    dims: list[dict[str, Any]] = bundle["dimensions"]
    valid_dims = {d["id"] for d in dims}
    valid_sub_axes = {sa["id"] for d in dims for sa in d["sub_axes"]}
    valid_targets = {m["id"] for m in bundle["enums"]["model_families"]} | {"all"}
    valid_genres = set(bundle["enums"]["genre_tags"])

    if args.target is not None:
        if args.target not in valid_targets:
            return cli_error(
                f"非法的 --target 模型家族 {args.target!r}，可选值: {', '.join(sorted(valid_targets))}"
            )

    if args.genre is not None and args.genre not in valid_genres:
        return cli_error(
            f"未知题材标签 --genre {args.genre!r}，可选值: {', '.join(sorted(valid_genres))}"
        )

    dims_filter: list[str] | None = None
    if args.dims is not None:
        raw_dims = [x.strip().upper() for x in args.dims.split(",")]
        if not raw_dims or any(not x for x in raw_dims):
            return cli_error(f"--dims 包含空项: {args.dims!r}")
        invalid_dims = [x for x in raw_dims if not EXACT_DIM_RE.match(x) or x not in valid_dims]
        if invalid_dims:
            return cli_error(f"--dims 包含非法维度 {invalid_dims}（合法范围: D1–D8）")
        seen_d: set[str] = set()
        dup_dims: list[str] = []
        for x in raw_dims:
            if x in seen_d and x not in dup_dims:
                dup_dims.append(x)
            seen_d.add(x)
        if dup_dims:
            return cli_error(f"--dims 不允许重复维度: {dup_dims}")
        dims_filter = raw_dims

    if args.list_dims:
        if args.json:
            print(json.dumps(dims, ensure_ascii=False, indent=2))
            return 0
        print(f"=== 8 大正交维度 · 38 条子轴 · {len(cards)} 张原理卡 ===")
        for d in dims:
            print(f"\n{d['id']} {d['name_zh']} ({d['name_en']}) [{d['card_count']} 卡] -> {d['directory']}/")
            for sa in d["sub_axes"]:
                print(f"  - {sa['id']} {sa['name_zh']} ({sa['card_count']} 卡): {sa['scope']}")
        return 0

    if args.list_rules:
        rules = bundle.get("cross_dimension_rules", [])
        if args.json:
            print(json.dumps(rules, ensure_ascii=False, indent=2))
            return 0
        print(f"=== 跨维耦合定律 ({len(rules)} 条) ===")
        for r in rules:
            tag = "SYNERGY" if r["type"] == "synergy" else "CONFLICT"
            print(f"\n[{tag}] {r['id']} {r['name_zh']} ({', '.join(r['dimensions'])})")
            print(f"  规则: {r['rule']}")
            print(f"  机理: {r['mechanism']}")
        return 0

    if args.list_genres:
        payload = {
            "genre_tags": bundle["enums"]["genre_tags"],
            "model_families": [
                {"id": m["id"], "label_zh": m["label_zh"], "compiler_focus": m["compiler_focus"]}
                for m in bundle["enums"]["model_families"]
            ],
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        print("题材标签 (--genre):", ", ".join(payload["genre_tags"]))
        print("\n6 大模型家族 (--target):")
        for m in payload["model_families"]:
            print(f"  - {m['id']}: {m['label_zh']}")
        return 0

    if args.card is not None:
        card, err = resolve_card_ref_strict(args.card, cards)
        if err or card is None:
            return cli_error(err or f"未找到卡片: {args.card}")
        if args.json:
            print(json.dumps(card, ensure_ascii=False, indent=2))
        else:
            print_card_detail(card, target_family=args.target)
        return 0

    if args.dim is not None:
        dim_id = args.dim.strip().upper()
        if not EXACT_DIM_RE.match(dim_id) or dim_id not in valid_dims:
            return cli_error(f"非法维度 --dim {args.dim!r}（合法范围: D1–D8）")
        matched = [c for c in cards if c["dimension"] == dim_id]
        if args.json:
            print(json.dumps(matched, ensure_ascii=False, indent=2))
            return 0
        dim_meta = next((d for d in dims if d["id"] == dim_id), None)
        title = f"{dim_id} {dim_meta['name_zh']}" if dim_meta else dim_id
        print(f"=== {title} ({len(matched)} 张原理解构卡) ===")
        for c in matched:
            print(f"  {c['id']} [{c['sub_axis']}] {c['name_zh']} | {c['one_line_hook']}")
        return 0

    if args.sub is not None:
        sub_id = args.sub.strip().upper()
        if sub_id not in valid_sub_axes:
            return cli_error(f"非法子轴 --sub {args.sub!r}（示例: D5.2，可运行 --list-dims 查看全部 38 条子轴）")
        matched = [c for c in cards if c["sub_axis"] == sub_id]
        if args.json:
            print(json.dumps(matched, ensure_ascii=False, indent=2))
            return 0
        print(f"=== 子轴 {sub_id} ({len(matched)} 张原理解构卡) ===")
        for c in matched:
            knobs = ", ".join(k["name_zh"] for k in c["control_knobs"])
            print(f"\n* {c['id']} | {c['name_zh']} ({c['name_en']})")
            print(f"  钩子: {c['one_line_hook']}")
            print(f"  旋钮: {knobs}")
        return 0

    if args.search is not None:
        if not args.search.strip():
            return cli_error("--search 关键词不能为空")
        hits = search_cards(args.search, cards, limit=args.limit)
        if args.json:
            print(json.dumps([{"score": s, "card": c} for s, c in hits], ensure_ascii=False, indent=2))
            return 0
        print(f"=== 检索 '{args.search}' 命中 {len(hits)} 张原理解构卡 ===")
        if not hits:
            print("  未找到直接匹配，建议缩短关键词或运行 --list-dims 浏览维度。")
            return 0
        for score, c in hits:
            aliases = f"（拆解俗称: {'/'.join(c['aliases_deconstructed'][:3])}）" if c.get("aliases_deconstructed") else ""
            print(f"  [{score:>3}] {c['id']} [{c['sub_axis']}] {c['name_zh']}{aliases}")
            print(f"        {c['one_line_hook']}")
        return 0

    if args.symptom is not None:
        if not args.symptom.strip():
            return cli_error("--symptom 症状关键词不能为空")
        result = diagnose_symptom(args.symptom, cards)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        print(f"=== AI 漫剧故障分诊：'{args.symptom}' ===")
        if result["matched_triage_profiles"]:
            for prof in result["matched_triage_profiles"]:
                print(f"\n* {prof['title']}  [公理: {', '.join(prof['axioms'])}]")
                print(f"  根因诊断: {prof['diagnosis']}")
                print("  外科修复步骤:")
                for idx, st in enumerate(prof["surgical_steps"], 1):
                    print(f"    {idx}. {st}")
                if prof["rescue_cards"]:
                    print("  急救原理卡:")
                    for rc in prof["rescue_cards"]:
                        print(f"    - {rc['id']} ({rc['name_zh']}): {rc['one_line_hook']}")
        if result["related_cards"]:
            print("\n[相关卡片防翻车参考]")
            for rc in result["related_cards"]:
                print(f"  - {rc['id']} [{rc['sub_axis']}] {rc['name_zh']}: {rc['failure_mode']}")
        if not result["matched_triage_profiles"] and not result["related_cards"]:
            print("  未命中预设症状，可尝试：换脸 / 沸腾 / 融手 / 打戏软绵 / 光污染 / 面瘫 / 口型 / 划走 / 麻木 / 画风。")
        return 0

    if args.mix is not None:
        refs = [x.strip() for x in args.mix.split(",")]
        if not refs or any(not r for r in refs):
            return cli_error(f"--mix 包含空卡片项: {args.mix!r}")
        chosen: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for r in refs:
            c, err = resolve_card_ref_strict(r, cards)
            if err or c is None:
                return cli_error(err or f"非法卡片编号: {r!r}")
            if c["id"] in seen_ids:
                return cli_error(f"--mix 不允许重复传入同一卡片: {c['id']}")
            seen_ids.add(c["id"])
            chosen.append(c)
        payload = compose_mix_payload(chosen, bundle, target_family=args.target)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print_mix_report(payload)
        return 0

    if args.random:
        max_dims = len(dims_filter) if dims_filter is not None else len(valid_dims)
        if args.count > max_dims:
            return cli_error(f"--count ({args.count}) 超出可选维度上限 ({max_dims})")
        chosen = pick_random_mix(
            cards,
            bundle,
            genre=args.genre,
            count=args.count,
            seed=args.seed,
            dims_filter=dims_filter,
        )
        payload = compose_mix_payload(chosen, bundle, target_family=args.target)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            if args.genre:
                print(f"[随机正交灵感混配 · 题材偏向: {args.genre}]")
            print_mix_report(payload)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

---
name: manju-director
description: First-principles AI anime and manju (AI 漫剧) directing, shot-design, coupling-check, and cross-model prompt compilation skill. Use when users ask to design AI anime/manju scripts, 3-second retention hooks, copyright-free original visual styles, lighting/color scripts, manga-to-motion storyboards, impact/hitstop/VFX physics, character micro-acting, psychoacoustic editing/sound design, troubleshoot AI video failures (face drift, texture boiling, limb fusion, floaty action, flat lighting), mix orthogonal principle cards into a 7-slot Director IR, or compile prompts for Muse Video 2, Kling 4.5, Seedance 2.5, Veo 3.1, Wan 2.2 VACE/ComfyUI, Midjourney/Niji, Flux, IndexTTS, ElevenLabs, or DAW workflows.
---

# Manju Director (`manju-director`)

面向 AI 漫剧（二次元、国漫、日漫、赛博、古风、悬疑、机甲与无台词微叙事）的第一性原理导演与跨模型编译技能。

核心工作纪律：**拒绝死背九宫格招式表与版权工作室拐杖。先从 6 条底层公理（`AX1`–`AX6`）与 8 个正交维度（`D1`–`D8` · 38 条子轴 · 120 张原理解构卡）检索并组合旋钮，自动核验 11 条跨维耦合定律，产出纯物理动词的 7 槽位 Director IR，再按目标模型家族做无损裁剪编译。**

---

## 0. 数据源定位与脚本调用

本 Skill 配套零外部依赖 Python 查询与混配脚本：[query_library.py](./scripts/query_library.py)（Python 3.10+ 标准库即可运行）。

- **仓库内直接运行**：脚本自动向上定位仓库根目录下的 `10-无限组合引擎与速查词卡/all-cards.json` 与 `01-本质公理与生成引擎/schema-and-taxonomy.json`。
- **通过 `npx skills add` 独立安装到本机后**：若当前工作目录不在仓库内，可先克隆知识库并配置环境变量 `MANJU_LIB_ROOT=/path/to/manju-first-principles`，或在命令中显式传入 `--library-root /path/to/manju-first-principles`。
- **禁止整文件倾倒上下文**：永远使用 `query_library.py` 按需检索卡片，不要一次性把 `all-cards.json` 全文读入模型上下文。

---

## 1. 标准五步导演工作流

接到任何 AI 漫剧策划、画风设定、分镜写稿、特效设计或翻车排障需求时，严格按以下五步推进：

### 第 1 步：把用户需求映射到正交维度或排障症状

- **创作/镜头设计需求**：识别涉及哪些维度（`D1` 叙事留存、`D2` 造型美术、`D3` 光影大气、`D4` 镜头分镜、`D5` 运动特效、`D6` 角色表演、`D7` 剪辑声音、`D8` 管线与模型编译），先跑查询定位核心原理卡：
  ```bash
  # 按市面俗称或概念关键词反查第一性原理卡
  python3 scripts/query_library.py --search "顿帧"
  python3 scripts/query_library.py --search "赛璐珞"

  # 按维度或子轴浏览可用原理卡
  python3 scripts/query_library.py --dim D5
  python3 scripts/query_library.py --sub D5.2

  # 查看单张原理卡的完整旋钮、正反边界与模型适配差异
  python3 scripts/query_library.py --card D5-01
  ```
- **翻车排障需求**（换脸、沸腾、融手、动作软绵、光污染、面瘫/尖叫、口型恐怖谷、观众 3 秒划走、转场生硬像 PPT、越轴等）：直接运行症状分诊：
  ```bash
  python3 scripts/query_library.py --symptom "换脸"
  python3 scripts/query_library.py --symptom "打戏软绵"
  ```
- **需要打破套路找全新视觉奇观或跨题材灵感**：用随机正交混配器按题材抽卡并自动检测耦合关系：
  ```bash
  python3 scripts/query_library.py --random --genre ancient_wuxia --count 5
  ```

### 第 2 步：运行跨维混配与 11 条耦合定律核验

选定 2–6 张跨维度核心卡片后，必须运行 `--mix` 触发确定性耦合体检，核查是否命中 6 条协同增益（`RULE-SYN-01` 至 `RULE-SYN-06`）或 5 条避雷冲突（`RULE-CON-01` 至 `RULE-CON-05`）：

```bash
python3 scripts/query_library.py --mix D1-01,D2-10,D3-06,D5-01,D7-07 --target frame_precision_video
```

若触发任何冲突规则（`CONFLICT` 或 `WARN`），在输出 Director IR 前必须给出拆镜或调参化解方案：
- 命中 `RULE-CON-01`（剧烈晃动/甩镜吞噬微表情）：拆出绝对锁定三脚架独立特写，或把情绪外包给发丝滞后与道具微动。
- 命中 `RULE-CON-02`（细密排线/繁复肌理撞高速横移引发沸腾）：改高闭合外轮廓 + 2–3 阶平涂并压小运镜弧度，或走 `D8-05` 首尾帧夹逼。
- 命中 `RULE-CON-03`（发光特效吞没主体剪影）：把发光面积压进画幅 25% 内，同步压暗环境 2–3 档并补窄轮廓逆光（`D3-06` / `D3-12`）。
- 命中 `RULE-CON-04`（连续高能超 15 秒引发麻木）：每 12–15 秒强插 3–4 秒静默低谷或静止凝视（`D1-10` / `D4-12` / `D7-04`）。
- 命中 `RULE-CON-05`（单镜塞入超 2 个动作阶段或超 2 个交互主体）：立刻按漫画 Closure 三段省略法拆镜（`D4-11`）或切首尾帧控制（`D8-05`）。

### 第 3 步：输出模型无关 7 槽位 Director IR

在编译具体提示词前，先用纯物理动词、可观察几何状态、数值旋钮和精确时间窗写清 7 个槽位（单镜 120–220 字，不混入任何单一模型语法）：

1. **`1_dramatic_intent`（D1）**：本镜完成的情绪翻面或信息增量（一句话定死目标）。
2. **`2_subject_medium_anchor`（D2）**：主体几何轮廓、不可漂移的服饰/道具锚点、外轮廓线宽与着色媒介六旋钮（严禁工作室名或画师名）。
3. **`3_light_color_atmosphere`（D3）**：主光源方向与软硬、前中后景三阶明度分离、色温对抗（80:20）与空气粒子标尺。
4. **`4_camera_framing_path`（D4）**：画幅（`9:16` 竖屏 / `16:9` 横屏）、等效焦段感、10% 网格视线锚点与摄影机轨迹速度曲线。
5. **`5_physical_timeline`（D5）**：按秒拆解受力因果（蓄力 → 触发 → 顿帧/形变 → 反冲 → 环境介质反作用），明确哪些留给后期合成（黑白二值冲击帧、速度线、定格微震）。
6. **`6_micro_performance`（D6）**：按「触发 → 想要 → 藏住 → 漏出 → 收回」写到眼眉口喉肩手与衣发滞后（严禁抽象情绪形容词）。
7. **`7_cut_audio_binding`（D7）**：入出切点触发帧、J/L-Cut 提前量、撞击前 60–120ms 预真空静音、0–20ms 高频瞬态、20–60Hz 亚低频与 `-16 LUFS` 四层音景避让。

### 第 4 步：按 6 大模型家族裁剪编译

切勿把同一份 7 槽 IR 原封不动粘贴给所有模型，按目标引擎控制物理做精确编译：

| 目标模型家族 (`--target`) | 典型引擎 | 编译裁剪铁律 |
|---|---|---|
| `frame_precision_video` | Meta Muse Video 2 | 保留按秒分段节奏（0.0–1.5s 等）、线条笔触细节、10% 构图坐标与显眼防漂移小物件；单段控在 8–10 秒 |
| `cinematic_physics_video` | Kling 4.5 / Sora 2 / Runway | 删去静态碎词，突出摄影机轨迹、质量与动量方向、速度骤变反差与环境连锁反作用（扬尘/水花/碎瓦）；480p 锁动态后直升 1080p 不改词 |
| `keyframe_control_video` | Seedance 2.5 / Vidu Q3 / Veo 3.1 / 首尾帧 | **单一赋值原则**：外貌、服饰与画风全部交给 `@资产图` 或首尾帧，文本严禁复述五官发色，只写过渡速度曲线、光位变化与次级滞后 |
| `stylized_image_t2i` | Niji 7 / MJ v7 / Flux 2 / Seedream 4.5 / Nano Banana 3 | 抽取蓄力末态或接触前 0.2 秒静态瞬间，完整展开 6 旋钮画风表、三阶明度与几何剪影，彻底删除时间动词与剪辑音频信息 |
| `node_graph_pipeline` | ComfyUI + Wan 2.2 VACE + ControlNet / LoRA | 把骨骼/深度/线稿/调色板分配给显式条件节点，文本仅控表面材质与局部动态，写明 LoRA 权重与 FLF2V 首尾夹逼 |
| `audio_synthesis` | IndexTTS 2.5 / ElevenLabs v3 / Fish Audio / Flow Music / Udio / DAW | 剥离全部画面修辞，输出精确到 `0.01s` 的四轨事件表（对白 `-16 LUFS` / 拟音瞬态低频 / 贯穿环境底噪 / 配乐 `-27 LUFS` 闪避） |

### 第 5 步：交付前强制红线自检

输出最终方案前逐条核验：
- 零版权工作室名、商业画师名、现役导演名或知名 IP 作品名混入生成提示词（`ORIG-03`）。
- 零空洞抽象情绪词（「非常愤怒」「史诗级震撼」「电影感拉满」）替代可观察物理描写（`ORIG-06`）。
- 单镜动作不超过 2 个独立阶段、交互主体不超过 2 个，超过则已主动拆镜（`RULE-CON-05`）。
- 明确标注「前期 AI 净底片出什么」与「后期剪映/AE/DAW 补什么」（如黑白冲击帧、速度线、预真空静音与 `-16 LUFS` 统一）。

---

## 2. 常用 CLI 速查

```bash
# 查看 8 大维度与 38 条子轴
python3 scripts/query_library.py --list-dims

# 查看 11 条跨维耦合定律
python3 scripts/query_library.py --list-rules

# 按题材随机生成正交混配方案（支持 --json 输出给上游编排脚本）
python3 scripts/query_library.py --random --genre cyberpunk_scifi --count 4 --target keyframe_control_video

# 多卡混配体检 + 输出 7 槽 Director IR 与多模型编译建议
python3 scripts/query_library.py --mix D1-07,D4-07,D6-01,D7-03 --target all
```

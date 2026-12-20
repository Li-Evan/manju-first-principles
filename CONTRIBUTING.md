# 贡献指南（Contributing）

欢迎向 **AI 漫剧第一性原理全栈创作库（manju-first-principles）** 贡献新的原理解构卡、模型编译适配档案、故障修复案例或交互工作台改进。

本仓库不是零散提示词的拼凑集合，而是一座有 Schema 与确定性门禁的工程知识库。提交 Pull Request 前，请先核对以下六条原创红线与校验流程。

---

## 一、六条不可妥协的原创红线（ORIG-01 至 ORIG-06）

所有新增原理卡与模块指南均须同时满足 `01-本质公理与生成引擎/schema-and-taxonomy.json` 中编码的六项约束：

1. **ORIG-01 公理溯源**：每张原理卡必须锚定至少 1 条底层公理（`AX1`–`AX6`），写清物理、光学、视知觉、时间感知、戏剧冲突或生成模型时空控制的底层机制，不收只写名词和空泛形容词的词条。
2. **ORIG-02 连续旋钮替代死标签**：每张卡必须提供 2–6 个可调旋钮（`control_knobs`），标明数值类型、区间/选项、默认基线，以及调低与调高分别呈现的画面或声音结果。
3. **ORIG-03 零版权风格借壳**：`ir_blueprint`、`model_adaptations`、`director_ir` 与中英文 `compiled_prompt_sample` 严禁出现受版权保护的动画工作室名、现役导演名、商业漫画家名或知名 IP 作品名（仅可在 `aliases_deconstructed` 字段记录被拆解的市面俗称以便检索）。
4. **ORIG-04 百分百原创案例**：严禁搬运任何第三方词卡的九宫格分类树、原词条命名或示例剧情。每张卡必须附带至少 2 个跨题材 100% 原创微型场景（含 `knob_settings`、`director_ir`、编译后的中英提示词与 `why_original` 说明）。
5. **ORIG-05 强制反模式与画幅边界**：必须同时写明 `when_to_use`、`when_not_to_use`，以及在 `9:16` 竖屏与 `16:9` 横屏下的不同调度取舍。
6. **ORIG-06 语言纯净度**：正文与卡片字段使用具体物理动词和可观察画面描述，禁用中文双破折号与空洞营销包装词；全库禁止混入本机绝对路径、个人邮箱或私有工作流标记。

---

## 二、如何新增或更新一张原理解构卡

### 第 1 步：确定归属维度与子轴

查阅 [01-本质公理与生成引擎/schema-and-taxonomy.json](./01-本质公理与生成引擎/schema-and-taxonomy.json) 中的 `dimensions` 与 `sub_axes`（覆盖 `D1`–`D8` 共 38 条子轴），找到目标模块目录下的 `cards.json`（位于 `02-叙事留存与剧本引擎/` 至 `09-AI工业化管线与模型适配/`）。

### 第 2 步：按 Schema 编写卡片

- 卡片 `id` 遵循 `^D[1-8]-[0-9]{2}-[a-z0-9_]+$`，全局唯一，维度前缀与所在模块一致。
- `original_examples[].knob_settings` 的每个键名必须已在当前卡片的 `control_knobs[].knob_id` 中定义。
- `composable_pairs[].target_dimension_or_card` 引用的卡片编号、子轴编号、维度编号或规则编号（`RULE-SYN-01` 等）必须真实存在。
- 卡片完整写法可直接参照 [01-本质公理与生成引擎/schema-and-taxonomy.json](./01-本质公理与生成引擎/schema-and-taxonomy.json) 中的 `principle_card_json_schema` 与现有卡片（例如 `D5-01-momentum_arrest_recoil`）。

### 第 3 步：运行确定性校验与构建

修改完任意 `cards.json` 或 Markdown 指南后，在仓库根目录运行：

```bash
# 1. 全库严格校验 + 原子重建 all-cards.json 并同步内联至离线交互台与 docs/index.html
python3 10-无限组合引擎与速查词卡/validate_cards.py --build

# 2. 零外部依赖标准库校验器回归测试
python3 10-无限组合引擎与速查词卡/validate_cards.py --force-stdlib

# 3. 冒烟验证 Agent Skill CLI 查询与混配脚本
python3 skills/manju-director/scripts/query_library.py --search "顿帧"
python3 skills/manju-director/scripts/query_library.py --mix D1-01,D5-01,D7-07
```

`validate_cards.py` 会自动执行 JSON Schema Draft 2020-12 校验、38 子轴覆盖检查、跨卡引用完整性检查、版权拐杖词扫描、禁用标点/包装词扫描、开源纯净度门禁、Mermaid 安全检查、本地相对链接核验，以及 116/116 全量缩略图镜像 SHA-256 与两份 HTML 逐字节一致性检查（新增原理卡配图请放入 `assets/card_art/` 并运行 `python3 scripts/compose_sheets.py --card-thumbs` 同步）。

---

## 三、如何贡献模型编译档案与故障树

当新的图像、视频或音频模型发布时，优先向以下位置补充一手实测结论（须给出可复现的物理机制与失败边界，不收空泛吹捧）：

- 模型控制物理对比：`00-行业对标与生态调研/02-创作者方法论与模型生态调研.md`
- 跨模型编译规则：`09-AI工业化管线与模型适配/02-跨模型第一性原理编译协议.md`
- 翻车症状与单变量修复：`09-AI工业化管线与模型适配/03-AI漫剧常见翻车故障树与外科手术式修复.md`

---

## 四、Pull Request 检查清单

提交 PR 前请确认：

- [ ] `python3 10-无限组合引擎与速查词卡/validate_cards.py --build` 返回 0 错误
- [ ] `python3 10-无限组合引擎与速查词卡/validate_cards.py --force-stdlib` 返回 0 错误
- [ ] 已同步提交重建后的 `10-无限组合引擎与速查词卡/all-cards.json`、`10-无限组合引擎与速查词卡/漫剧创作库交互速查与混配台.html` 与 `docs/index.html`
- [ ] 未提交任何 `.DS_Store`、`__pycache__` 或临时文件
- [ ] PR 说明中简述新增原理卡的底层公理归属与应用场景

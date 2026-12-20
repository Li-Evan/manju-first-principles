#!/usr/bin/env python3
"""
AI 漫剧第一性原理全栈创作库：全库确定性校验与构建工具（validate_cards.py）

功能：
1. 校验 02–09 全部模块的 cards.json 是否严格符合 01-本质公理与生成引擎/schema-and-taxonomy.json
   （优先使用 jsonschema Draft202012Validator，未安装时自动回退至严格区分 bool 与 int/number 的内置递归校验器）。
2. Schema 失败按模块/卡片熔断防崩溃；检查全局卡片 ID 唯一性、ID 维度前缀一致性、38 条子轴全覆盖、
   knob_settings 键名匹配、全库 composable_pairs 跨文件引用有效性，以及对解析后 JSON 字符串值做递归禁用词与版权拐杖扫描。
3. 全库开源纯净度门禁（覆盖全部 .md、.json 含 all-cards.json、.py、.yml/.yaml 与 .html）：
   - 禁中文双破折号、禁营销包装词；
   - 通用开源安全与隐私正则拦截：本机绝对用户路径（macOS/Linux/Windows，含 Unicode 用户名）、
     个人邮箱（放行 users.noreply.github.com 与 example.com）、私有未读复选标记、以及常见 API/Token 密钥前缀；
   - 反引号与波浪线围栏 Mermaid 块禁 HTML 标签；
   - ASCII 边界校验完整与短卡片 ID / 子轴 ID / 耦合规则 ID 真实存在；
   - 校验本地相对 Markdown 链接与图片路径存在；
   - 校验离线版 HTML 与 docs/index.html 逐字节一致，且两处 thumbs/ 缩略图集合与内容完全一致。
4. 传入 --build 时：始终以 10-无限组合引擎与速查词卡/漫剧创作库交互速查与混配台.html 为唯一 HTML 模板真源，
   原子注入最新数据并同步产出 all-cards.json、离线版 HTML 与 docs/index.html；任一产物替换失败自动回滚已替换文件并返回非零退出码。

用法：
  python3 10-无限组合引擎与速查词卡/validate_cards.py                  # 全库严格校验（含纯净度、产物与缩略图一致性）
  python3 10-无限组合引擎与速查词卡/validate_cards.py --build          # 严格校验 + 单真源原子构建并同步两份 HTML
  python3 10-无限组合引擎与速查词卡/validate_cards.py --force-stdlib   # 强制使用内置零依赖校验器回归测试
  python3 10-无限组合引擎与速查词卡/validate_cards.py --allow-partial  # 允许部分模块暂时缺席（至少须有 1 个模块）
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote

SCRIPT_DIR = Path(__file__).resolve().parent
LIBRARY_ROOT = SCRIPT_DIR.parent
SCHEMA_PATH = LIBRARY_ROOT / "01-本质公理与生成引擎" / "schema-and-taxonomy.json"
ALL_CARDS_PATH = SCRIPT_DIR / "all-cards.json"
WORKBENCH_HTML_PATH = SCRIPT_DIR / "漫剧创作库交互速查与混配台.html"
DOCS_INDEX_HTML_PATH = LIBRARY_ROOT / "docs" / "index.html"
WORKBENCH_THUMBS_DIR = SCRIPT_DIR / "thumbs"
DOCS_THUMBS_DIR = LIBRARY_ROOT / "docs" / "thumbs"
EXPECTED_MIN_THUMBS = 24
STRICT_THUMB_PATH_RE = re.compile(r"^thumbs/[a-z0-9_]+\.jpg$")

DATA_START_MARKER = "/*__LIBRARY_DATA_START__*/"
DATA_END_MARKER = "/*__LIBRARY_DATA_END__*/"

FULL_CARD_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])D[1-8]-[0-9]{2}-[a-z0-9_]+(?![A-Za-z0-9_-])")
SHORT_CARD_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])D[1-8]-[0-9]{2}(?![A-Za-z0-9_-])")
SUB_AXIS_REF_RE = re.compile(r"(?<![A-Za-z0-9_.-])D[1-8]\.[0-9]+(?![A-Za-z0-9_.-])")
DIM_REF_RE = re.compile(r"(?<![A-Za-z0-9_-])D[1-8](?![A-Za-z0-9_.-])")
RULE_ID_REF_RE = re.compile(r"(?<![A-Za-z0-9_-])RULE-(?:SYN|CON)-[0-9]{2}(?![A-Za-z0-9_-])")

MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_TAG_RE = re.compile(r"<\s*/?\s*[a-zA-Z][a-zA-Z0-9-]*(?:\s[^<>]*)?/?>")
FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})([^\n]*)$")

# Generic open-source security & privacy gate (zero hardcoded private domains/names;
# constructed with escapes/segments so this validator itself passes purity scans cleanly)
OSS_GENERIC_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_read_checkbox", re.compile(r"-\s*\[\s*\]\s*\u5df2\u8bfb")),
    ("local_macos_user_path", re.compile(r"\x2fUsers\x2f[^/\n\r\"'`<>|]+\x2f")),
    ("local_linux_home_path", re.compile(r"\x2fhome\x2f[^/\n\r\"'`<>|]+\x2f")),
    ("local_windows_user_path", re.compile(r"[A-Za-z]:\x5c{1,2}Users\x5c{1,2}[^\\\n\r\"'`<>|]+\x5c{1,2}")),
    (
        "secret_token_prefix",
        re.compile(
            "(?:"
            + "(?:" + "gh" + "o|" + "gh" + "p|" + "gh" + "u|" + "gh" + "s|" + "gh" + "r" + r")_[A-Za-z0-9]{10,}|"
            + "s" + r"k-[A-Za-z0-9_-]{10,}"
            + ")"
        ),
    ),
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
EMAIL_ALLOWED_DOMAINS = {"users.noreply.github.com", "example.com"}
NON_EMAIL_FILE_TLDS = {
    "svg",
    "png",
    "jpg",
    "jpeg",
    "webp",
    "gif",
    "ico",
    "pdf",
    "html",
    "htm",
    "css",
    "js",
    "mjs",
    "ts",
    "json",
    "md",
    "py",
    "yml",
    "yaml",
    "txt",
}

IGNORED_DIR_NAMES = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}


def is_ignored_path(path: Path) -> bool:
    return any(part in IGNORED_DIR_NAMES for part in path.relative_to(LIBRARY_ROOT).parts)


def strict_json_eq(a: Any, b: Any) -> bool:
    """JSON equality that distinguishes bool from int/float (Python 1 == True trap)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(strict_json_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(strict_json_eq(a[k], b[k]) for k in a)
    return a == b


def resolve_ref(root_doc: dict[str, Any], ref: str) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Unsupported $ref: {ref}")
    node: Any = root_doc
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def fallback_validate(
    instance: Any,
    schema: dict[str, Any],
    root_doc: dict[str, Any],
    path: str = "$",
) -> list[str]:
    """Zero-dependency Draft 2020-12 subset validator with strict bool vs int/number checks."""
    errors: list[str] = []
    if "$ref" in schema:
        schema = resolve_ref(root_doc, schema["$ref"])

    if "const" in schema and not strict_json_eq(instance, schema["const"]):
        errors.append(f"{path}: expected const {schema['const']!r}, got {instance!r}")
        return errors

    if "enum" in schema and not any(strict_json_eq(instance, e) for e in schema["enum"]):
        errors.append(f"{path}: value {instance!r} not in enum {schema['enum']!r}")

    expected_type = schema.get("type")
    if expected_type:
        type_ok = (
            (expected_type == "object" and isinstance(instance, dict))
            or (expected_type == "array" and isinstance(instance, list))
            or (expected_type == "string" and isinstance(instance, str))
            or (expected_type == "boolean" and isinstance(instance, bool))
            or (
                expected_type == "integer"
                and isinstance(instance, int)
                and not isinstance(instance, bool)
            )
            or (
                expected_type == "number"
                and isinstance(instance, (int, float))
                and not isinstance(instance, bool)
            )
            or (expected_type == "null" and instance is None)
        )
        if not type_ok:
            errors.append(f"{path}: expected type {expected_type}, got {type(instance).__name__}")
            return errors

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: string length {len(instance)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: string length {len(instance)} > maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: string {instance!r} does not match pattern {schema['pattern']!r}")

    elif isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: array length {len(instance)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: array length {len(instance)} > maxItems {schema['maxItems']}")
        if schema.get("uniqueItems"):
            seen: list[Any] = []
            for item in instance:
                if any(strict_json_eq(item, s) for s in seen):
                    errors.append(f"{path}: duplicate item {item!r} violates uniqueItems")
                    break
                seen.append(item)
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(instance):
                errors.extend(fallback_validate(item, item_schema, root_doc, f"{path}[{idx}]"))

    elif isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required key {req!r}")
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            errors.append(f"{path}: property count {len(instance)} < minProperties {schema['minProperties']}")
        props = schema.get("properties", {})
        add_props = schema.get("additionalProperties", True)
        for key, val in instance.items():
            if key in props:
                errors.extend(fallback_validate(val, props[key], root_doc, f"{path}.{key}"))
            elif add_props is False:
                errors.append(f"{path}: unexpected additional property {key!r}")
            elif isinstance(add_props, dict):
                errors.extend(fallback_validate(val, add_props, root_doc, f"{path}.{key}"))

    return errors


def validate_against_ref(
    instance: Any,
    schema_doc: dict[str, Any],
    ref_fragment: str,
    force_stdlib: bool = False,
) -> tuple[list[str], str]:
    if not force_stdlib:
        try:
            from jsonschema import Draft202012Validator
            from referencing import Registry, Resource
        except ImportError:
            Draft202012Validator = None  # type: ignore[assignment]
            Registry = None  # type: ignore[assignment]
            Resource = None  # type: ignore[assignment]

        if Draft202012Validator is not None and Registry is not None and Resource is not None:
            try:
                registry = Registry().with_resource("urn:root", Resource.from_contents(schema_doc))
                validator = Draft202012Validator(
                    {
                        "$schema": "https://json-schema.org/draft/2020-12/schema",
                        "$ref": f"urn:root#{ref_fragment}",
                    },
                    registry=registry,
                )
                errs = [
                    redact_sensitive_output(f"{'.'.join(str(p) for p in e.path) or '$'}: {e.message}")
                    for e in validator.iter_errors(instance)
                ]
                return errs, "jsonschema.Draft202012Validator"
            except Exception as exc:
                return (
                    [redact_sensitive_output(f"Schema 校验异常 ({type(exc).__name__}): {exc}")],
                    "jsonschema.Draft202012Validator",
                )

    try:
        target_schema = resolve_ref(schema_doc, f"#{ref_fragment}")
        errs = [
            redact_sensitive_output(e)
            for e in fallback_validate(instance, target_schema, schema_doc)
        ]
        return errs, "stdlib-fallback"
    except Exception as exc:
        return (
            [redact_sensitive_output(f"Schema 校验异常 ({type(exc).__name__}): {exc}")],
            "stdlib-fallback",
        )


def walk_json_strings(obj: Any, path: str = "$") -> list[tuple[str, str]]:
    """Recursively collect all decoded string values and their JSON paths."""
    out: list[tuple[str, str]] = []
    if isinstance(obj, str):
        out.append((path, obj))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            out.extend(walk_json_strings(item, f"{path}[{idx}]"))
    elif isinstance(obj, dict):
        for key, val in obj.items():
            out.extend(walk_json_strings(val, f"{path}.{key}"))
    return out


def iter_prompt_strings(card: dict[str, Any]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    pts = card.get("prompt_translation_strategy")
    if isinstance(pts, dict):
        if isinstance(pts.get("ir_blueprint"), str):
            out.append(("prompt_translation_strategy.ir_blueprint", pts["ir_blueprint"]))
        ma = pts.get("model_adaptations")
        if isinstance(ma, dict):
            for fam, val in ma.items():
                if isinstance(val, str):
                    out.append((f"prompt_translation_strategy.model_adaptations.{fam}", val))
    examples = card.get("original_examples")
    if isinstance(examples, list):
        for idx, ex in enumerate(examples):
            if not isinstance(ex, dict):
                continue
            if isinstance(ex.get("director_ir"), str):
                out.append((f"original_examples[{idx}].director_ir", ex["director_ir"]))
            cps = ex.get("compiled_prompt_sample")
            if isinstance(cps, dict):
                for lang_key in ("prompt_zh", "prompt_en"):
                    if isinstance(cps.get(lang_key), str):
                        out.append((f"original_examples[{idx}].compiled_prompt_sample.{lang_key}", cps[lang_key]))
    return out


def is_whitelisted_email_domain(domain: str) -> bool:
    low = domain.lower().strip(".")
    if low in EMAIL_ALLOWED_DOMAINS:
        return True
    return any(low.endswith("." + allowed) for allowed in EMAIL_ALLOWED_DOMAINS)


# Extended full-path patterns for global output redaction (covers spaces in paths & Python repr() doubled backslashes)
REDACT_FULL_PATH_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\x2fUsers\x2f[^\n\r\"'`<>|,;)}\]]+"),
    re.compile(r"\x2fhome\x2f[^\n\r\"'`<>|,;)}\]]+"),
    re.compile(r"[A-Za-z]:\x5c{1,2}Users\x5c{1,2}[^\n\r\"'`<>|,;)}\]]+"),
]


def redact_sensitive_output(text: str) -> str:
    """Scrub any non-whitelisted email, secret prefix, user path, or read marker before emitting logs."""
    out = str(text)
    for rx in REDACT_FULL_PATH_PATTERNS:
        out = rx.sub("[REDACTED]", out)
    for _, rx in OSS_GENERIC_PATTERNS:
        out = rx.sub("[REDACTED]", out)

    def _replace_email(match: re.Match[str]) -> str:
        domain = match.group(1).lower()
        tld = domain.rsplit(".", 1)[-1]
        if tld in NON_EMAIL_FILE_TLDS or is_whitelisted_email_domain(domain):
            return match.group(0)
        return "[REDACTED]"

    return EMAIL_RE.sub(_replace_email, out)


def check_oss_purity(
    text: str,
    rel_label: str,
    errors: list[str],
    location: str | None = None,
) -> None:
    """Enforce generic open-source hygiene without ever echoing matched secrets or PII."""
    def fmt_loc(pos: int) -> str:
        if location is not None:
            return f"{rel_label} @ {location}"
        line_no = text.count("\n", 0, pos) + 1
        return f"{rel_label}:L{line_no}"

    for rule_name, rx in OSS_GENERIC_PATTERNS:
        m = rx.search(text)
        if m:
            errors.append(
                f"[{fmt_loc(m.start())}] 开源纯净度拦截 ({rule_name}): [REDACTED]"
            )

    for m in EMAIL_RE.finditer(text):
        domain = m.group(1).lower()
        tld = domain.rsplit(".", 1)[-1]
        if tld in NON_EMAIL_FILE_TLDS:
            continue
        if is_whitelisted_email_domain(domain):
            continue
        errors.append(
            f"[{fmt_loc(m.start())}] 开源纯净度拦截 (personal_email): [REDACTED]"
        )
        break


def check_json_decoded_purity(
    obj: Any,
    rel_label: str,
    errors: list[str],
    path: str = "$",
) -> None:
    """Run purity checks on every decoded JSON key and string value, redacting sensitive keys in error paths."""
    if isinstance(obj, str):
        check_oss_purity(obj, rel_label, errors, location=path)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            check_json_decoded_purity(item, rel_label, errors, f"{path}[{idx}]")
    elif isinstance(obj, dict):
        for key, val in obj.items():
            key_str = str(key)
            key_errs: list[str] = []
            check_oss_purity(key_str, rel_label, key_errs, location=f"{path}.[REDACTED_KEY]")
            if key_errs:
                errors.extend(key_errs)
                child_path = f"{path}.[REDACTED_KEY]"
            else:
                child_path = f"{path}.{key_str}"
            check_json_decoded_purity(val, rel_label, errors, child_path)


def parse_markdown_fences(md_text: str) -> tuple[list[str], str]:
    """Extract mermaid blocks (both ``` and ~~~ fences) and return text outside all code fences."""
    mermaid_blocks: list[str] = []
    non_code_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    is_mermaid = False
    current_mermaid: list[str] = []

    for line in md_text.splitlines():
        if not in_fence:
            m = FENCE_OPEN_RE.match(line)
            if m:
                marker, info = m.group(1), m.group(2).strip().lower()
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                is_mermaid = info.split()[0] == "mermaid" if info else False
                current_mermaid = []
                continue
            non_code_lines.append(line)
        else:
            stripped = line.strip()
            if stripped and set(stripped) == {fence_char} and len(stripped) >= fence_len:
                if is_mermaid:
                    mermaid_blocks.append("\n".join(current_mermaid))
                in_fence = False
                is_mermaid = False
                current_mermaid = []
            elif is_mermaid:
                current_mermaid.append(line)

    if in_fence and is_mermaid:
        mermaid_blocks.append("\n".join(current_mermaid))

    return mermaid_blocks, "\n".join(non_code_lines)


def read_text_safe(path: Path, label: str, errors: list[str]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"[{label}] 读取文件失败: {exc}")
        return None


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _skip_js_ws_and_comments(text: str, pos: int) -> int:
    n = len(text)
    while pos < n:
        ch = text[pos]
        if ch in " \t\r\n":
            pos += 1
        elif ch == "/" and pos + 1 < n and text[pos + 1] == "/":
            nl = text.find("\n", pos + 2)
            pos = n if nl == -1 else nl + 1
        elif ch == "/" and pos + 1 < n and text[pos + 1] == "*":
            end = text.find("*/", pos + 2)
            if end == -1:
                raise ValueError("Unterminated block comment in CARD_VISUALS")
            pos = end + 2
        else:
            break
    return pos


def _parse_js_string(text: str, pos: int) -> tuple[str, int]:
    """Parse a JSON-compatible double-quoted JS string literal strictly."""
    if pos >= len(text) or text[pos] != '"':
        raise ValueError(f"Expected string literal at offset {pos}")
    decoder = json.JSONDecoder()
    val, end = decoder.raw_decode(text, pos)
    if not isinstance(val, str):
        raise ValueError(f"Expected string at offset {pos}")
    return val, end


def _parse_js_object(text: str, pos: int) -> tuple[dict[str, Any], int]:
    """Strictly parse a JS object literal with quoted or bare identifier keys and string/object values."""
    n = len(text)
    if pos >= n or text[pos] != "{":
        raise ValueError(f"Expected '{{' at offset {pos}")
    pos = _skip_js_ws_and_comments(text, pos + 1)
    out: dict[str, Any] = {}
    if pos < n and text[pos] == "}":
        return out, pos + 1

    while True:
        pos = _skip_js_ws_and_comments(text, pos)
        if pos >= n:
            raise ValueError("Unexpected EOF inside CARD_VISUALS object")
        if text[pos] == '"':
            key, pos = _parse_js_string(text, pos)
        else:
            m_id = re.match(r"[A-Za-z_$][A-Za-z0-9_$]*", text[pos:])
            if not m_id:
                raise ValueError(f"Invalid object key at offset {pos}")
            key = m_id.group(0)
            pos += len(key)

        if key in out:
            raise ValueError(f"Duplicate key {key!r} in CARD_VISUALS")

        pos = _skip_js_ws_and_comments(text, pos)
        if pos >= n or text[pos] != ":":
            raise ValueError(f"Expected ':' after key {key!r} at offset {pos}")
        pos = _skip_js_ws_and_comments(text, pos + 1)
        if pos >= n:
            raise ValueError(f"Unexpected EOF reading value for {key!r}")

        if text[pos] == "{":
            val, pos = _parse_js_object(text, pos)
        elif text[pos] == '"':
            val, pos = _parse_js_string(text, pos)
        else:
            raise ValueError(f"Unsupported value type for {key!r} at offset {pos}")

        out[key] = val
        pos = _skip_js_ws_and_comments(text, pos)
        if pos >= n:
            raise ValueError("Unexpected EOF waiting for ',' or '}'")
        if text[pos] == ",":
            pos = _skip_js_ws_and_comments(text, pos + 1)
            if pos < n and text[pos] == "}":
                return out, pos + 1
            continue
        if text[pos] == "}":
            return out, pos + 1
        raise ValueError(f"Expected ',' or '}}' at offset {pos}")


class _WorkbenchHtmlParser(HTMLParser):
    """Stdlib HTMLParser extracting real static <img src=...> values and <script> code blocks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.static_img_srcs: list[str] = []
        self.script_blocks: list[str] = []
        self._in_script = False
        self._script_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "script":
            self._in_script = True
            self._script_buf = []
            return
        if t == "img" and not self._in_script:
            for k, v in attrs:
                if k.lower() == "src":
                    self.static_img_srcs.append("" if v is None else v)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "img" and not self._in_script:
            for k, v in attrs:
                if k.lower() == "src":
                    self.static_img_srcs.append("" if v is None else v)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self.script_blocks.append("".join(self._script_buf))
            self._in_script = False
            self._script_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._script_buf.append(data)


_JS_REGEX_PREV_KEYWORDS = {
    "return",
    "case",
    "throw",
    "in",
    "of",
    "typeof",
    "void",
    "delete",
    "else",
    "do",
    "yield",
    "await",
    "new",
}
_JS_REGEX_PREV_PUNCT = set("(=,:![!&|?{};\n~+-*%^<>")


def _skip_js_quoted_string(text: str, pos: int, quote: str) -> int:
    n = len(text)
    pos += 1
    while pos < n:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == quote:
            return pos + 1
        pos += 1
    raise ValueError(f"Unterminated JS string literal ({quote})")


def _skip_js_regex_literal(text: str, pos: int) -> int:
    n = len(text)
    pos += 1  # past opening '/'
    in_class = False
    while pos < n:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "[":
            in_class = True
        elif ch == "]" and in_class:
            in_class = False
        elif ch == "/" and not in_class:
            pos += 1
            while pos < n and text[pos].isalpha():
                pos += 1
            return pos
        elif ch == "\n":
            raise ValueError("Unterminated JS regex literal")
        pos += 1
    raise ValueError("Unterminated JS regex literal")


def _skip_js_template_literal(text: str, pos: int) -> int:
    n = len(text)
    pos += 1  # past opening '`'
    while pos < n:
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "`":
            return pos + 1
        if ch == "$" and pos + 1 < n and text[pos + 1] == "{":
            pos = _skip_js_balanced_expr(text, pos + 2)
            continue
        pos += 1
    raise ValueError("Unterminated JS template literal")


def _skip_js_balanced_expr(text: str, pos: int) -> int:
    """Skip inside a template literal's ${ ... } until its matching '}'."""
    n = len(text)
    depth = 1
    prev_tok = "{"
    while pos < n and depth > 0:
        ch = text[pos]
        if ch in " \t\r\n":
            pos += 1
            continue
        if ch == "/" and pos + 1 < n and text[pos + 1] == "/":
            nl = text.find("\n", pos + 2)
            pos = n if nl == -1 else nl + 1
            continue
        if ch == "/" and pos + 1 < n and text[pos + 1] == "*":
            end = text.find("*/", pos + 2)
            if end == -1:
                raise ValueError("Unterminated block comment in template expression")
            pos = end + 2
            continue
        if ch in ("'", '"'):
            pos = _skip_js_quoted_string(text, pos, ch)
            prev_tok = "STRING"
            continue
        if ch == "`":
            pos = _skip_js_template_literal(text, pos)
            prev_tok = "STRING"
            continue
        if ch == "/" and (prev_tok in _JS_REGEX_PREV_PUNCT or prev_tok in _JS_REGEX_PREV_KEYWORDS):
            pos = _skip_js_regex_literal(text, pos)
            prev_tok = "REGEX"
            continue
        if ch == "{":
            depth += 1
            prev_tok = "{"
            pos += 1
            continue
        if ch == "}":
            depth -= 1
            prev_tok = "}"
            pos += 1
            continue
        if ch.isalpha() or ch in "_$":
            end = pos + 1
            while end < n and (text[end].isalnum() or text[end] in "_$"):
                end += 1
            prev_tok = text[pos:end]
            pos = end
            continue
        prev_tok = ch
        pos += 1
    if depth != 0:
        raise ValueError("Unterminated template expression '${...}'")
    return pos


def _find_card_visuals_braces(js_text: str) -> list[int]:
    """Lexically scan JS (skipping comments, strings, templates, regexes) for real `const CARD_VISUALS = {`."""
    n = len(js_text)
    pos = 0
    prev_tok = ";"
    brace_offsets: list[int] = []

    while pos < n:
        ch = js_text[pos]
        if ch in " \t\r\n":
            pos += 1
            continue
        if ch == "/" and pos + 1 < n and js_text[pos + 1] == "/":
            nl = js_text.find("\n", pos + 2)
            pos = n if nl == -1 else nl + 1
            continue
        if ch == "/" and pos + 1 < n and js_text[pos + 1] == "*":
            end = js_text.find("*/", pos + 2)
            if end == -1:
                raise ValueError("Unterminated JS block comment")
            pos = end + 2
            continue
        if ch in ("'", '"'):
            pos = _skip_js_quoted_string(js_text, pos, ch)
            prev_tok = "STRING"
            continue
        if ch == "`":
            pos = _skip_js_template_literal(js_text, pos)
            prev_tok = "STRING"
            continue
        if ch == "/" and (prev_tok in _JS_REGEX_PREV_PUNCT or prev_tok in _JS_REGEX_PREV_KEYWORDS):
            pos = _skip_js_regex_literal(js_text, pos)
            prev_tok = "REGEX"
            continue

        if ch.isalpha() or ch in "_$":
            end = pos + 1
            while end < n and (js_text[end].isalnum() or js_text[end] in "_$"):
                end += 1
            ident = js_text[pos:end]
            if ident == "const":
                p1 = _skip_js_ws_and_comments(js_text, end)
                if js_text.startswith("CARD_VISUALS", p1):
                    p2 = p1 + len("CARD_VISUALS")
                    if p2 >= n or not (js_text[p2].isalnum() or js_text[p2] in "_$"):
                        p3 = _skip_js_ws_and_comments(js_text, p2)
                        if p3 < n and js_text[p3] == "=":
                            p4 = _skip_js_ws_and_comments(js_text, p3 + 1)
                            if p4 < n and js_text[p4] == "{":
                                brace_offsets.append(p4)
            prev_tok = ident
            pos = end
            continue

        prev_tok = ch
        pos += 1

    return brace_offsets


def extract_workbench_visual_refs(
    html_path: Path,
) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    """Strictly parse CARD_VISUALS dict (lexically) and all real static <img src=...> via stdlib HTMLParser."""
    parse_errors: list[str] = []
    if not html_path.is_file():
        return None, [], [f"[缩略图引用] 缺少工作台 HTML 源码: {html_path.relative_to(LIBRARY_ROOT)}"]
    try:
        raw = html_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, [], [f"[缩略图引用] 读取工作台 HTML 失败: {exc}"]

    if DATA_START_MARKER in raw and DATA_END_MARKER in raw:
        s_idx = raw.find(DATA_START_MARKER)
        e_idx = raw.find(DATA_END_MARKER)
        if 0 <= s_idx < e_idx:
            raw = raw[:s_idx] + raw[e_idx + len(DATA_END_MARKER) :]

    parser = _WorkbenchHtmlParser()
    parser.feed(raw)
    parser.close()

    found_decls: list[tuple[str, int]] = []
    for sb in parser.script_blocks:
        try:
            for brace_idx in _find_card_visuals_braces(sb):
                found_decls.append((sb, brace_idx))
        except ValueError as exc:
            parse_errors.append(f"[缩略图引用] 扫描工作台脚本词法失败: {exc}")

    card_visuals: dict[str, Any] | None = None
    if len(found_decls) != 1:
        parse_errors.append(
            f"[缩略图引用] 工作台 HTML 中 const CARD_VISUALS 定义必须恰好出现 1 次，实为 {len(found_decls)} 次"
        )
    else:
        script_src, open_brace = found_decls[0]
        try:
            card_visuals, end_pos = _parse_js_object(script_src, open_brace)
            tail_pos = _skip_js_ws_and_comments(script_src, end_pos)
            if tail_pos >= len(script_src) or script_src[tail_pos] != ";":
                parse_errors.append("[缩略图引用] CARD_VISUALS 定义末尾缺少分号 ';'")
        except ValueError as exc:
            parse_errors.append(f"[缩略图引用] 解析 CARD_VISUALS 失败: {exc}")

    return card_visuals, parser.static_img_srcs, parse_errors


def check_artifact_consistency(
    will_build: bool,
    allow_missing_assets: bool,
    allow_partial: bool,
    valid_short_ids: set[str],
    errors: list[str],
    warnings: list[str],
) -> dict[str, int]:
    """Verify byte-for-byte HTML parity, strict CARD_VISUALS + showcase refs, and full mirrored thumbs."""
    stats = {"mirrored": 0, "referenced": 0}
    if not will_build:
        if not WORKBENCH_HTML_PATH.exists():
            errors.append(f"[产物一致性] 缺少离线交互工作台 HTML: {WORKBENCH_HTML_PATH.relative_to(LIBRARY_ROOT)}")
        elif not DOCS_INDEX_HTML_PATH.exists():
            errors.append(
                f"[产物一致性] 缺少 GitHub Pages 入口 HTML: {DOCS_INDEX_HTML_PATH.relative_to(LIBRARY_ROOT)}（请运行 --build 生成）"
            )
        else:
            wb_bytes = WORKBENCH_HTML_PATH.read_bytes()
            docs_bytes = DOCS_INDEX_HTML_PATH.read_bytes()
            if wb_bytes != docs_bytes:
                errors.append(
                    "[产物一致性] 10-无限组合引擎与速查词卡/漫剧创作库交互速查与混配台.html 与 docs/index.html "
                    "未逐字节一致，请运行 python3 10-无限组合引擎与速查词卡/validate_cards.py --build 同步构建"
                )

    card_visuals, static_img_srcs, parse_errors = extract_workbench_visual_refs(WORKBENCH_HTML_PATH)
    errors.extend(parse_errors)

    valid_referenced_files: set[str] = set()

    if card_visuals is not None:
        cv_keys = set(card_visuals.keys())
        # (a) Exact short card ID set parity
        if not allow_missing_assets:
            missing_cards = sorted(valid_short_ids - cv_keys)
            if missing_cards:
                errors.append(
                    f"[缩略图覆盖率] CARD_VISUALS 缺少以下卡片映射（共 {len(missing_cards)} 张）: {missing_cards[:10]}"
                )
            if not allow_partial:
                extra_cards = sorted(cv_keys - valid_short_ids)
                if extra_cards:
                    errors.append(
                        f"[缩略图覆盖率] CARD_VISUALS 存在库中不存在的多余卡片映射（共 {len(extra_cards)} 张）: {extra_cards[:10]}"
                    )

        # (b) Strict full-string path regex & (c) 1:1 uniqueness across all CARD_VISUALS entries
        src_to_cards: dict[str, list[str]] = {}
        for short_id in sorted(card_visuals.keys()):
            entry = card_visuals[short_id]
            if not isinstance(entry, dict) or not isinstance(entry.get("src"), str):
                errors.append(f"[缩略图引用] CARD_VISUALS[{short_id!r}] 缺少合法的字符串字段 src")
                continue
            src_val = entry["src"]
            if not STRICT_THUMB_PATH_RE.fullmatch(src_val):
                errors.append(
                    f"[缩略图路径非法] CARD_VISUALS[{short_id!r}].src={src_val!r} "
                    f"必须严格整串匹配 ^thumbs/[a-z0-9_]+\\.jpg$"
                )
                continue
            src_to_cards.setdefault(src_val, []).append(short_id)
            valid_referenced_files.add(src_val.split("/", 1)[1])

        for dup_src, dup_cards in sorted(src_to_cards.items()):
            if len(dup_cards) > 1:
                errors.append(
                    f"[缩略图唯一性] CARD_VISUALS 中多张卡片复用了同一缩略图 {dup_src!r}: {dup_cards}"
                )

    # Strict full-string path regex for all static HTML showcase <img> src attributes
    for idx, src_val in enumerate(static_img_srcs, 1):
        if not STRICT_THUMB_PATH_RE.fullmatch(src_val):
            errors.append(
                f"[导览图路径非法] 工作台静态 <img> #{idx} src={src_val!r} "
                f"必须严格整串匹配 ^thumbs/[a-z0-9_]+\\.jpg$"
            )
        else:
            valid_referenced_files.add(src_val.split("/", 1)[1])

    stats["referenced"] = len(valid_referenced_files)

    # (d) Thumbnail mirror check (docs/thumbs vs 10-.../thumbs): presence, non-empty, no symlinks, SHA-256 parity
    if WORKBENCH_THUMBS_DIR.is_symlink() or DOCS_THUMBS_DIR.is_symlink():
        errors.append("[缩略图一致性] 拒绝符号链接缩略图目录（10/thumbs 或 docs/thumbs）")
        return stats

    wb_exists = WORKBENCH_THUMBS_DIR.is_dir()
    docs_exists = DOCS_THUMBS_DIR.is_dir()
    if not wb_exists or not docs_exists:
        msg = (
            "[缩略图一致性] 缺少缩略图镜像目录（需同时存在 "
            "10-无限组合引擎与速查词卡/thumbs/ 与 docs/thumbs/）"
        )
        if allow_missing_assets:
            warnings.append(msg)
        else:
            errors.append(msg)
        return stats

    wb_entries = sorted(p for p in WORKBENCH_THUMBS_DIR.iterdir() if not p.name.startswith("."))
    docs_entries = sorted(p for p in DOCS_THUMBS_DIR.iterdir() if not p.name.startswith("."))
    for p in wb_entries + docs_entries:
        if p.is_symlink():
            errors.append(f"[缩略图一致性] 拒绝符号链接缩略图文件: {p.relative_to(LIBRARY_ROOT)}")

    wb_files = sorted(p.name for p in wb_entries if p.is_file() and not p.is_symlink())
    docs_files = sorted(p.name for p in docs_entries if p.is_file() and not p.is_symlink())

    if wb_files != docs_files:
        only_wb = sorted(set(wb_files) - set(docs_files))
        only_docs = sorted(set(docs_files) - set(wb_files))
        errors.append(
            f"[缩略图一致性] 两处 thumbs/ 文件集合不一致：仅在 10/thumbs={only_wb}，仅在 docs/thumbs={only_docs}"
        )
        return stats

    jpg_files = [name for name in wb_files if name.lower().endswith(".jpg")]
    stats["mirrored"] = len(jpg_files)
    if len(jpg_files) < EXPECTED_MIN_THUMBS:
        msg = f"[缩略图一致性] thumbs/ 中 .jpg 缩略图数量不足 {EXPECTED_MIN_THUMBS} 张，实为 {len(jpg_files)} 张"
        if allow_missing_assets:
            warnings.append(msg)
        else:
            errors.append(msg)

    if valid_referenced_files:
        present_set = set(wb_files)
        missing_refs = sorted(valid_referenced_files - present_set)
        if missing_refs:
            preview = ", ".join(missing_refs[:8])
            suffix = f" 等共 {len(missing_refs)} 张" if len(missing_refs) > 8 else f"（共 {len(missing_refs)} 张）"
            msg = f"[缩略图覆盖率] 工作台 HTML 引用的缩略图尚未落位: {preview}{suffix}"
            if allow_missing_assets:
                warnings.append(msg)
            else:
                errors.append(msg)

    empty_files: list[str] = []
    mismatched: list[str] = []
    for name in wb_files:
        p_wb = WORKBENCH_THUMBS_DIR / name
        p_docs = DOCS_THUMBS_DIR / name
        if p_wb.stat().st_size == 0 or p_docs.stat().st_size == 0:
            empty_files.append(name)
            continue
        if file_sha256(p_wb) != file_sha256(p_docs):
            mismatched.append(name)
    if empty_files:
        errors.append(f"[缩略图一致性] 检测到 0 字节空缩略图文件: {empty_files}")
    if mismatched:
        errors.append(f"[缩略图一致性] 以下缩略图在 10/thumbs/ 与 docs/thumbs/ 中内容不一致: {mismatched}")

    return stats


def validate_all(
    allow_partial: bool = False,
    will_build: bool = False,
    force_stdlib: bool = False,
    allow_missing_assets: bool = False,
) -> tuple[bool, dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not SCHEMA_PATH.exists():
        return False, {}, [redact_sensitive_output(f"缺少核心 Schema 文件: {SCHEMA_PATH}")], warnings

    schema_raw = read_text_safe(SCHEMA_PATH, "01-本质公理与生成引擎/schema-and-taxonomy.json", errors)
    if schema_raw is None:
        return False, {}, [redact_sensitive_output(e) for e in errors], [redact_sensitive_output(w) for w in warnings]
    check_oss_purity(schema_raw, "01-本质公理与生成引擎/schema-and-taxonomy.json", errors)
    try:
        schema_doc = json.loads(schema_raw)
    except json.JSONDecodeError as exc:
        return False, {}, [redact_sensitive_output(f"[schema-and-taxonomy.json] JSON 语法错误: {exc}")], [redact_sensitive_output(w) for w in warnings]
    check_json_decoded_purity(schema_doc, "01-本质公理与生成引擎/schema-and-taxonomy.json", errors)
    if not isinstance(schema_doc, dict) or not isinstance(schema_doc.get("dimensions"), list):
        return False, {}, ["[schema-and-taxonomy.json] 结构非法：缺少 dimensions 列表"], warnings

    vr = schema_doc.get("validation_rules", {})
    banned_punct: list[str] = vr.get("banned_punctuation", [])
    banned_buzz: list[str] = vr.get("banned_buzzwords", [])
    banned_cr: list[str] = vr.get("banned_copyright_style_crutches_in_prompts", [])

    dimensions = schema_doc["dimensions"]
    dim_sub_axes = {d["id"]: {sa["id"] for sa in d["sub_axes"]} for d in dimensions}
    all_sub_axes = {sa["id"] for d in dimensions for sa in d["sub_axes"]}
    all_dim_ids = {d["id"] for d in dimensions}
    all_rule_ids = {r["id"] for r in schema_doc.get("cross_dimension_rules", []) if isinstance(r, dict) and "id" in r}

    all_cards: list[dict[str, Any]] = []
    seen_ids: dict[str, str] = {}
    covered_sub_axes: set[str] = set()
    loaded_dims: set[str] = set()
    missing_module_dirs: set[Path] = set()
    missing_card_files: set[Path] = set()
    validator_engine = "unknown"

    # 1. Validate each module's cards.json with schema circuit-breaker
    for dim in dimensions:
        dim_id = dim["id"]
        mod_dir = LIBRARY_ROOT / dim["directory"]
        cards_file = mod_dir / "cards.json"
        rel_path = f"{dim['directory']}/cards.json"

        if not cards_file.exists():
            msg = f"[{rel_path}] 缺少模块词卡文件"
            if not mod_dir.exists():
                missing_module_dirs.add(mod_dir.resolve())
            else:
                missing_card_files.add(cards_file.resolve())
            if allow_partial:
                warnings.append(msg)
                continue
            errors.append(msg)
            continue

        raw_text = read_text_safe(cards_file, rel_path, errors)
        if raw_text is None:
            continue
        check_oss_purity(raw_text, rel_path, errors)
        try:
            deck = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            errors.append(f"[{rel_path}] JSON 语法错误: {exc}")
            continue
        check_json_decoded_purity(deck, rel_path, errors)

        # Circuit-breaker: deck top-level must be a dict containing a list of cards
        if not isinstance(deck, dict):
            errors.append(f"[{rel_path}] 顶层 JSON 必须是 object，实为 {type(deck).__name__}")
            continue

        loaded_dims.add(dim_id)
        deck_schema_errs, validator_engine = validate_against_ref(
            deck, schema_doc, "/module_card_deck_json_schema", force_stdlib=force_stdlib
        )
        for se in deck_schema_errs:
            errors.append(f"[{rel_path}] Schema 错误 -> {se}")

        if deck.get("module_id") != dim["directory"]:
            errors.append(f"[{rel_path}] module_id 应为 {dim['directory']!r}，实为 {deck.get('module_id')!r}")
        if deck.get("dimension") != dim_id:
            errors.append(f"[{rel_path}] dimension 应为 {dim_id!r}，实为 {deck.get('dimension')!r}")

        cards = deck.get("cards")
        if not isinstance(cards, list):
            errors.append(f"[{rel_path}] cards 字段缺失或不是数组，中止该模块卡片细项校验")
            continue

        target_min = dim.get("target_card_count", {}).get("min", 1)
        target_max = dim.get("target_card_count", {}).get("max", 99)
        if not (target_min <= len(cards) <= target_max):
            warnings.append(
                f"[{rel_path}] 卡片数 {len(cards)} 超出总纲建议区间 [{target_min}, {target_max}]"
            )

        # Scan both raw text and recursively decoded JSON string values (anti-\uXXXX bypass)
        for tok in banned_punct + banned_buzz:
            if tok in raw_text:
                errors.append(f"[{rel_path}] 原始文本命中禁用标点/包装词: {tok!r}")
        for json_path, str_val in walk_json_strings(deck):
            for tok in banned_punct + banned_buzz:
                if tok in str_val:
                    errors.append(f"[{rel_path}] 解析值 {json_path} 命中禁用标点/包装词: {tok!r}")

        for idx, card in enumerate(cards):
            if not isinstance(card, dict):
                errors.append(f"[{rel_path}] cards[{idx}] 不是 JSON 对象，跳过后续检查")
                continue

            card_errs, _ = validate_against_ref(
                card, schema_doc, "/principle_card_json_schema", force_stdlib=force_stdlib
            )
            if card_errs:
                # Circuit-breaker: skip unsafe field dereferences for schema-invalid card
                continue

            cid = card["id"]
            id_dim_prefix = cid.split("-", 1)[0]
            if id_dim_prefix != dim_id or id_dim_prefix != card["dimension"]:
                errors.append(
                    f"[{rel_path}] 卡片 {cid} 的 ID 维度前缀 ({id_dim_prefix}) 与 dimension ({card['dimension']}) / 模块 ({dim_id}) 不一致"
                )

            if cid in seen_ids:
                errors.append(f"[{rel_path}] 卡片 ID 重复: {cid}（已在 {seen_ids[cid]} 定义）")
            else:
                seen_ids[cid] = rel_path

            c_dim = card["dimension"]
            c_sub = card["sub_axis"]
            if c_dim != dim_id:
                errors.append(f"[{rel_path}] 卡片 {cid} dimension={c_dim} 与模块 {dim_id} 不一致")
            if c_sub not in dim_sub_axes.get(dim_id, set()):
                errors.append(f"[{rel_path}] 卡片 {cid} sub_axis={c_sub} 不在 {dim_id} 合法子轴内")
            else:
                covered_sub_axes.add(c_sub)

            knob_ids = {k["knob_id"] for k in card["control_knobs"]}
            for ex_idx, ex in enumerate(card["original_examples"]):
                for k_name in ex["knob_settings"].keys():
                    if k_name not in knob_ids:
                        errors.append(
                            f"[{rel_path}] 卡片 {cid} original_examples[{ex_idx}].knob_settings 键名 {k_name!r} 未定义于 control_knobs ({sorted(knob_ids)})"
                        )

            # Check copyright style crutches only in decoded prompt-bearing fields (preserve aliases_deconstructed)
            for field_path, text_val in iter_prompt_strings(card):
                low_val = text_val.lower()
                for cr in banned_cr:
                    if cr.lower() in low_val:
                        errors.append(
                            f"[{rel_path}] 卡片 {cid} {field_path} 命中版权画风拐杖词: {cr!r}"
                        )

            enriched = dict(card)
            enriched["_module_dir"] = dim["directory"]
            all_cards.append(enriched)

    if len(loaded_dims) == 0:
        errors.append("[全库加载] 0 个模块词卡文件被成功加载（即使启用 --allow-partial 也禁止空通过）")

    # Check 38 sub-axis coverage
    expected_sub_axes = (
        {sa for d in loaded_dims for sa in dim_sub_axes[d]} if allow_partial else all_sub_axes
    )
    missing_sub_axes = sorted(expected_sub_axes - covered_sub_axes)
    if missing_sub_axes:
        errors.append(f"[全库覆盖率] 以下子轴缺少卡片覆盖: {missing_sub_axes}")

    # 2. Cross-file reference indices across all loaded cards
    valid_full_ids = set(seen_ids.keys())
    valid_short_ids = {cid[:5] for cid in valid_full_ids}

    for card in all_cards:
        cid = card["id"]
        rel_path = seen_ids.get(cid, card["_module_dir"])
        for cp_idx, cp in enumerate(card["composable_pairs"]):
            target = cp["target_dimension_or_card"]
            full_refs = FULL_CARD_ID_RE.findall(target)
            short_refs = SHORT_CARD_ID_RE.findall(target)
            sub_refs = SUB_AXIS_REF_RE.findall(target)
            dim_refs = DIM_REF_RE.findall(target)
            rule_refs = RULE_ID_REF_RE.findall(target)

            if not (full_refs or short_refs or sub_refs or dim_refs or rule_refs):
                errors.append(
                    f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 未包含合法的卡片/子轴/维度/规则编号: {target!r}"
                )

            for ref in full_refs:
                if allow_partial and ref.split("-", 1)[0] not in loaded_dims:
                    continue
                if ref not in valid_full_ids:
                    errors.append(f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 引用不存在的卡片 ID: {ref}")
            for ref in short_refs:
                if allow_partial and ref.split("-", 1)[0] not in loaded_dims:
                    continue
                if ref not in valid_short_ids:
                    errors.append(f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 引用不存在的卡片短编号: {ref}")
            for ref in sub_refs:
                if ref not in all_sub_axes:
                    errors.append(f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 引用不存在的子轴: {ref}")
            for ref in dim_refs:
                if ref not in all_dim_ids:
                    errors.append(f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 引用不存在的维度: {ref}")
            for ref in rule_refs:
                if ref not in all_rule_ids:
                    errors.append(f"[{rel_path}] 卡片 {cid} composable_pairs[{cp_idx}] 引用不存在的规则 ID: {ref}")

    # 3. Scan all Markdown files in repository (00–10 + root README/CONTRIBUTING + skills/)
    md_files = sorted(p for p in LIBRARY_ROOT.rglob("*.md") if not is_ignored_path(p))
    assets_dir = (LIBRARY_ROOT / "assets").resolve()
    for md_path in md_files:
        rel_md = str(md_path.relative_to(LIBRARY_ROOT))
        md_text = read_text_safe(md_path, rel_md, errors)
        if md_text is None:
            continue

        check_oss_purity(md_text, rel_md, errors)

        for tok in banned_punct:
            if tok in md_text:
                errors.append(f"[{rel_md}] 命中禁用标点: {tok!r}")
        for tok in banned_buzz:
            if tok in md_text:
                errors.append(f"[{rel_md}] 命中禁用包装词: {tok!r}")

        mermaid_blocks, non_code_text = parse_markdown_fences(md_text)
        for m_idx, block in enumerate(mermaid_blocks, 1):
            m_tag = HTML_TAG_RE.search(block)
            if m_tag:
                errors.append(f"[{rel_md}] 第 {m_idx} 个 Mermaid 代码块内含原始 HTML 标签: {m_tag.group(0)!r}")

        # Validate full card IDs, short card IDs, sub-axis IDs, and rule IDs in Markdown (ASCII boundaries for adjacent CJK)
        for ref_id in sorted(set(FULL_CARD_ID_RE.findall(md_text))):
            if allow_partial and ref_id.split("-", 1)[0] not in loaded_dims:
                continue
            if ref_id not in valid_full_ids:
                errors.append(f"[{rel_md}] 引用了不存在的完整卡片 ID: {ref_id}")

        for short_id in sorted(set(SHORT_CARD_ID_RE.findall(md_text))):
            if allow_partial and short_id.split("-", 1)[0] not in loaded_dims:
                continue
            if short_id not in valid_short_ids:
                errors.append(f"[{rel_md}] 引用了不存在的卡片短编号: {short_id}")

        for sub_id in sorted(set(SUB_AXIS_REF_RE.findall(md_text))):
            if sub_id not in all_sub_axes:
                errors.append(f"[{rel_md}] 引用了不存在的子轴编号: {sub_id}")

        for rule_id in sorted(set(RULE_ID_REF_RE.findall(md_text))):
            if rule_id not in all_rule_ids:
                errors.append(f"[{rel_md}] 引用了不存在的耦合规则 ID: {rule_id}")

        # Validate local relative Markdown links (outside fenced code blocks)
        for m_link in MD_LINK_RE.finditer(non_code_text):
            href = m_link.group(1).strip()
            if href.startswith(("http://", "https://", "mailto:", "#", "file://")):
                continue
            clean_part = unquote(href.split("#", 1)[0].split("?", 1)[0])
            if not clean_part:
                continue
            target_path = (md_path.parent / clean_part).resolve()
            if not target_path.exists():
                if (will_build or allow_partial) and target_path == ALL_CARDS_PATH.resolve():
                    continue
                if allow_missing_assets and (target_path == assets_dir or assets_dir in target_path.parents):
                    warnings.append(f"[{rel_md}] 视觉资源待合成（已放行 --allow-missing-assets）: {href}")
                    continue
                if allow_partial and (
                    target_path in missing_card_files
                    or any(
                        target_path == mdir or mdir in target_path.parents
                        for mdir in missing_module_dirs
                    )
                ):
                    continue
                errors.append(f"[{rel_md}] 本地相对链接目标不存在: {href}")

    # 4. Open-source purity check across ALL remaining repository text/code/data files
    #    (including all-cards.json, scripts, workflows, HTML workbenches, and validate_cards.py itself)
    already_scanned = {SCHEMA_PATH.resolve()} | {
        (LIBRARY_ROOT / d["directory"] / "cards.json").resolve() for d in dimensions
    } | {p.resolve() for p in md_files}

    for extra_path in sorted(LIBRARY_ROOT.rglob("*")):
        if not extra_path.is_file() or is_ignored_path(extra_path):
            continue
        if extra_path.resolve() in already_scanned:
            continue
        if extra_path.suffix not in {".py", ".yml", ".yaml", ".html", ".json"}:
            continue
        if will_build and extra_path.resolve() == ALL_CARDS_PATH.resolve():
            # Will be regenerated atomically right after validation passes
            continue
        rel_extra = str(extra_path.relative_to(LIBRARY_ROOT))
        raw_extra = read_text_safe(extra_path, rel_extra, errors)
        if raw_extra is None:
            continue
        if extra_path.suffix == ".html" and will_build and DATA_START_MARKER in raw_extra and DATA_END_MARKER in raw_extra:
            s_idx = raw_extra.find(DATA_START_MARKER)
            e_idx = raw_extra.find(DATA_END_MARKER)
            if 0 <= s_idx < e_idx:
                raw_extra = raw_extra[:s_idx] + raw_extra[e_idx + len(DATA_END_MARKER) :]
        check_oss_purity(raw_extra, rel_extra, errors)
        if extra_path.suffix == ".json":
            try:
                parsed_extra = json.loads(raw_extra)
            except json.JSONDecodeError as exc:
                errors.append(f"[{rel_extra}] JSON 语法错误: {exc}")
            else:
                check_json_decoded_purity(parsed_extra, rel_extra, errors)

    # 5. Artifact consistency checks (byte-identical HTML mirrors + strict CARD_VISUALS & full thumb mirror)
    thumb_stats = check_artifact_consistency(
        will_build=will_build,
        allow_missing_assets=allow_missing_assets,
        allow_partial=allow_partial,
        valid_short_ids=valid_short_ids,
        errors=errors,
        warnings=warnings,
    )

    all_cards.sort(key=lambda c: (c.get("dimension", ""), c.get("sub_axis", ""), c.get("id", "")))

    dim_counts: dict[str, int] = {}
    sub_counts: dict[str, int] = {}
    for c in all_cards:
        dim_counts[c["dimension"]] = dim_counts.get(c["dimension"], 0) + 1
        sub_counts[c["sub_axis"]] = sub_counts.get(c["sub_axis"], 0) + 1

    dims_with_counts = []
    for d in dimensions:
        d_copy = dict(d)
        d_copy["card_count"] = dim_counts.get(d["id"], 0)
        d_copy["sub_axes"] = [
            {**sa, "card_count": sub_counts.get(sa["id"], 0)} for sa in d["sub_axes"]
        ]
        dims_with_counts.append(d_copy)

    bundle = {
        "meta": {
            **schema_doc["meta"],
            "built_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "validator_engine": validator_engine,
            "total_cards": len(all_cards),
            "total_dimensions": len(dimensions),
            "loaded_dimensions": sorted(loaded_dims),
            "total_sub_axes": len(all_sub_axes),
            "covered_sub_axes": len(covered_sub_axes),
            "total_md_files": len(md_files),
            "mirrored_thumbs": thumb_stats["mirrored"],
            "referenced_thumbs": thumb_stats["referenced"],
        },
        "axioms": schema_doc["axioms"],
        "dimensions": dims_with_counts,
        "enums": schema_doc["enums"],
        "model_agnostic_ir_spec": schema_doc["model_agnostic_ir_spec"],
        "cross_dimension_rules": schema_doc["cross_dimension_rules"],
        "anti_plagiarism_rules": schema_doc["anti_plagiarism_rules"],
        "cards": all_cards,
    }

    safe_errors = [redact_sensitive_output(e) for e in errors]
    safe_warnings = [redact_sensitive_output(w) for w in warnings]
    return len(safe_errors) == 0, bundle, safe_errors, safe_warnings


def serialize_safe_inline_json(bundle: dict[str, Any]) -> str:
    """Serialize JSON safely for inline <script> embedding (escape <, U+2028, U+2029)."""
    compact = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
    return (
        compact.replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def inject_html_data(html_text: str, bundle: dict[str, Any]) -> str:
    """Require standalone-line unique start/end markers and replace the region safely."""
    start_re = re.compile(rf"^[ \t]*{re.escape(DATA_START_MARKER)}[ \t]*$", re.MULTILINE)
    end_re = re.compile(rf"^[ \t]*{re.escape(DATA_END_MARKER)}[ \t]*$", re.MULTILINE)

    start_matches = list(start_re.finditer(html_text))
    end_matches = list(end_re.finditer(html_text))

    if len(start_matches) != 1:
        raise RuntimeError(
            f"HTML 中独立行起始标记 {DATA_START_MARKER} 必须恰好出现 1 次，实为 {len(start_matches)} 次"
        )
    if len(end_matches) != 1:
        raise RuntimeError(
            f"HTML 中独立行结束标记 {DATA_END_MARKER} 必须恰好出现 1 次，实为 {len(end_matches)} 次"
        )

    s_match, e_match = start_matches[0], end_matches[0]
    if s_match.end() >= e_match.start():
        raise RuntimeError("HTML 起始注入标记必须在结束标记之前")

    safe_json = serialize_safe_inline_json(bundle)
    payload_block = f"{DATA_START_MARKER}\nconst LIBRARY_DATA = {safe_json};\n{DATA_END_MARKER}"
    return html_text[: s_match.start()] + payload_block + html_text[e_match.end() :]


def stage_temp_bytes(target: Path, payload: bytes) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o644)
        return tmp_path
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_group_with_rollback(outputs: list[tuple[Path, str]]) -> None:
    """Stage all artifacts first, snapshot originals, then swap with automatic rollback on any failure."""
    backups: dict[Path, bytes | None] = {}
    staged: list[tuple[Path, Path]] = []
    replaced: list[Path] = []

    try:
        for target, content in outputs:
            backups[target] = target.read_bytes() if target.exists() else None
            tmp_path = stage_temp_bytes(target, content.encode("utf-8"))
            staged.append((target, tmp_path))

        for target, tmp_path in staged:
            os.replace(tmp_path, target)
            replaced.append(target)
    except BaseException as exc:
        # Clean up any un-swapped temporary files
        for target, tmp_path in staged:
            if target not in replaced:
                tmp_path.unlink(missing_ok=True)
        # Roll back already-swapped files in reverse order
        rollback_errors: list[str] = []
        for target in reversed(replaced):
            orig = backups.get(target)
            try:
                if orig is None:
                    target.unlink(missing_ok=True)
                else:
                    rb_tmp = stage_temp_bytes(target, orig)
                    os.replace(rb_tmp, target)
            except BaseException as rb_exc:
                rollback_errors.append(f"{target}: {rb_exc}")
        if rollback_errors:
            raise RuntimeError(
                f"构建写入失败 ({exc}) 且回滚部分异常: {'; '.join(rollback_errors)}"
            ) from exc
        raise RuntimeError(f"构建写入失败，已自动回滚全部已替换产物: {exc}") from exc


def build_outputs(bundle: dict[str, Any]) -> None:
    if not WORKBENCH_HTML_PATH.exists():
        raise RuntimeError(f"交互工作台 HTML 真源不存在，中止构建: {WORKBENCH_HTML_PATH}")

    try:
        workbench_template = WORKBENCH_HTML_PATH.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise RuntimeError(f"读取交互工作台 HTML 真源失败: {exc}") from exc

    # Single source of truth: compile both offline HTML and docs/index.html from WORKBENCH_HTML_PATH
    all_cards_content = json.dumps(bundle, ensure_ascii=False, indent=2) + "\n"
    parsed_bundle = json.loads(all_cards_content)  # Round-trip sanity verify
    purity_errs: list[str] = []
    rel_all_cards = str(ALL_CARDS_PATH.relative_to(LIBRARY_ROOT))
    check_oss_purity(all_cards_content, rel_all_cards, purity_errs)
    check_json_decoded_purity(parsed_bundle, rel_all_cards, purity_errs)
    if purity_errs:
        raise RuntimeError("新构建的 all-cards.json 未通过开源纯净度门禁: " + "; ".join(purity_errs))

    new_html = inject_html_data(workbench_template, bundle)

    atomic_write_group_with_rollback(
        [
            (ALL_CARDS_PATH, all_cards_content),
            (WORKBENCH_HTML_PATH, new_html),
            (DOCS_INDEX_HTML_PATH, new_html),
        ]
    )

    print(f"[BUILD] 已原子写入聚合词卡库: {ALL_CARDS_PATH.relative_to(LIBRARY_ROOT)} ({bundle['meta']['total_cards']} 张卡)")
    print(f"[BUILD] 已安全内联并原子写入交互工作台: {WORKBENCH_HTML_PATH.relative_to(LIBRARY_ROOT)} ({len(new_html):,} 字符)")
    print(f"[BUILD] 已由单真源同步写入 GitHub Pages 入口: {DOCS_INDEX_HTML_PATH.relative_to(LIBRARY_ROOT)} ({len(new_html):,} 字符，逐字节一致)")


def main() -> int:
    parser = argparse.ArgumentParser(description="校验并构建 AI 漫剧第一性原理全栈创作库（独立开源版）")
    parser.add_argument(
        "--build",
        action="store_true",
        help="校验通过后以离线工作台 HTML 为单真源，原子聚合 all-cards.json 并同步产出两份字节一致的交互 HTML",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="允许部分模块 cards.json 尚未落盘（至少须有 1 个模块）",
    )
    parser.add_argument(
        "--force-stdlib",
        action="store_true",
        help="强制使用内置标准库递归校验器（用于无 jsonschema 环境的回归测试）",
    )
    parser.add_argument(
        "--allow-missing-assets",
        action="store_true",
        help="允许 assets/ 下尚未生成的配图链接降级为警告（仅限过渡期使用，CI 严禁开启）",
    )
    args = parser.parse_args()

    ok, bundle, errors, warnings = validate_all(
        allow_partial=args.allow_partial,
        will_build=args.build,
        force_stdlib=args.force_stdlib,
        allow_missing_assets=args.allow_missing_assets,
    )

    meta = bundle.get("meta", {})
    print("=== AI 漫剧第一性原理全栈创作库 · 开源校验报告 ===")
    print(f"校验引擎: {meta.get('validator_engine', 'n/a')}")
    print(
        f"模块加载: {len(meta.get('loaded_dimensions', []))}/{meta.get('total_dimensions', 8)} | "
        f"词卡总数: {meta.get('total_cards', 0)} | "
        f"子轴覆盖: {meta.get('covered_sub_axes', 0)}/{meta.get('total_sub_axes', 38)} | "
        f"缩略图镜像: {meta.get('mirrored_thumbs', 0)}/{meta.get('referenced_thumbs', 0)} | "
        f"Markdown 扫描: {meta.get('total_md_files', 0)} 篇"
    )

    if warnings:
        print(f"\n[WARNINGS] ({len(warnings)}):")
        for w in warnings:
            print(f"  - {redact_sensitive_output(w)}")

    if errors:
        print(f"\n[ERRORS] ({len(errors)}):")
        for e in errors:
            print(f"  ! {redact_sensitive_output(e)}")
        return 1

    print("\n[PASS] 全库校验、开源纯净度门禁与产物一致性检查全部通过，0 错误！")
    if args.build:
        try:
            build_outputs(bundle)
        except Exception as exc:
            print(f"\n[BUILD ERROR] {redact_sensitive_output(str(exc))}", file=sys.stderr)
            return 1
    return 0


def _run_main_safe() -> int:
    try:
        return main()
    except Exception as exc:
        print(
            redact_sensitive_output(f"[FATAL] {type(exc).__name__}: {exc}"),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(_run_main_safe())

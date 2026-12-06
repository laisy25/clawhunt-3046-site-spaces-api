"""导出 OpenAPI：docs/openapi.json（机器可读）与 docs/openapi.md（评审可读）。

两端点契约以 FastAPI 生成结果为准，本脚本只负责落盘和排版；
测试会校验仓库里的 openapi.json 与运行中的应用一致，防止文档漂移。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import create_app  # noqa: E402

METHODS = ("get", "post", "put", "patch", "delete")


def _type_of(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        return "`" + schema["$ref"].rsplit("/", 1)[-1] + "`"
    if "anyOf" in schema:
        return " \\| ".join(_type_of(part) for part in schema["anyOf"])
    if "allOf" in schema:
        return " \\| ".join(_type_of(part) for part in schema["allOf"])
    kind = schema.get("type", "object")
    if kind == "array":
        return f"array<{_type_of(schema.get('items', {}))}>"
    return kind


def _required(schema: dict[str, Any]) -> set[str]:
    return set(schema.get("required", []))


def render_markdown(spec: dict[str, Any]) -> str:
    lines: list[str] = []
    info = spec.get("info", {})
    lines.append(f"# {info.get('title', 'OpenAPI')} v{info.get('version', '')}")
    lines.append("")
    lines.append(info.get("description", "").strip())
    lines.append("")
    lines.append("> 本文件由 `python scripts/export_openapi.py` 从应用生成，勿手改。")
    lines.append("")
    lines.append("## 端点总览")
    lines.append("")
    lines.append("| 方法 | 路径 | 说明 |")
    lines.append("| --- | --- | --- |")
    for path, ops in sorted(spec.get("paths", {}).items()):
        for method in METHODS:
            if method in ops:
                lines.append(f"| `{method.upper()}` | `{path}` | {ops[method].get('summary', '')} |")
    lines.append("")

    for path, ops in sorted(spec.get("paths", {}).items()):
        for method in METHODS:
            if method not in ops:
                continue
            op = ops[method]
            lines.append(f"## `{method.upper()} {path}`")
            lines.append("")
            if op.get("summary"):
                lines.append(f"**{op['summary']}**")
                lines.append("")
            if op.get("description"):
                lines.append(op["description"].strip())
                lines.append("")
            params = op.get("parameters", [])
            if params:
                lines.append("| 参数 | 位置 | 必填 | 类型 | 说明 |")
                lines.append("| --- | --- | --- | --- | --- |")
                for param in params:
                    schema = param.get("schema", {})
                    lines.append(
                        "| `{}` | {} | {} | {} | {} |".format(
                            param.get("name"),
                            param.get("in"),
                            "是" if param.get("required") else "否",
                            _type_of(schema),
                            (param.get("description") or "").replace("|", "\\|"),
                        )
                    )
                lines.append("")
            responses = op.get("responses", {})
            if responses:
                lines.append("| 状态码 | 内容 |")
                lines.append("| --- | --- |")
                for code, meta in sorted(responses.items()):
                    content = meta.get("content", {})
                    schema = (
                        content.get("application/json", {}).get("schema", {})
                        if content
                        else {}
                    )
                    desc = meta.get("description", "")
                    lines.append(f"| {code} | {desc or _type_of(schema)} |")
                lines.append("")

    schemas = spec.get("components", {}).get("schemas", {})
    if schemas:
        lines.append("## 数据结构")
        lines.append("")
        for name, schema in sorted(schemas.items()):
            lines.append(f"### {name}")
            lines.append("")
            if schema.get("description"):
                lines.append(schema["description"].strip())
                lines.append("")
            required = _required(schema)
            lines.append("| 字段 | 类型 | 必填 | 说明 |")
            lines.append("| --- | --- | --- | --- |")
            for field, meta in schema.get("properties", {}).items():
                lines.append(
                    "| `{}` | {} | {} | {} |".format(
                        field,
                        _type_of(meta),
                        "是" if field in required else "否",
                        (meta.get("description") or "").replace("|", "\\|"),
                    )
                )
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def export(output_dir: Path) -> dict[str, Any]:
    app = create_app()
    spec = app.openapi()
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "openapi.json"
    md_path = output_dir / "openapi.md"
    json_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(spec), encoding="utf-8", newline="\n")
    return {"json": str(json_path), "markdown": str(md_path), "paths": sorted(spec["paths"])}


def main() -> None:
    parser = argparse.ArgumentParser(description="导出 OpenAPI 到 docs/")
    parser.add_argument("--output-dir", default=str(ROOT / "docs"))
    args = parser.parse_args()
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL 未设置（导出只需能建 app，但配置要求显式注入）")
    result = export(Path(args.output_dir))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

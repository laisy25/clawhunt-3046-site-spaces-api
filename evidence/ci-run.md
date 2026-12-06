# CI 运行记录（GitHub Actions 真实运行）

- 仓库：<https://github.com/laisy25/clawhunt-3046-site-spaces-api>（public，默认分支 `main`）
- 工作流：[.github/workflows/tests.yml](../.github/workflows/tests.yml)
- 运行 #1：<https://github.com/laisy25/clawhunt-3046-site-spaces-api/actions/runs/47603074346>
- 提交：`05bedc2a045e537dfafc0dc75cc31d3b62512c05`
- 结论：**success**（2026-12-06T03:24:20Z 触发）
- 运行环境：`ubuntu-latest` + `postgres:16` service container（`pg_isready` 健康检查通过）
- 步骤：安装依赖 → `alembic upgrade head` → `python -m pytest` → 重新导出 OpenAPI 并 `git diff --exit-code`
  （无漂移）→ 上传证据

Actions 日志原文（pytest 末行）：

```
======================== 55 passed, 1 warning in 2.52s ========================
```

本机同一套用例在真实 PostgreSQL 16.9（端口 55436，Windows）上的结果：

```
======================== 55 passed, 1 warning in 7.89s ========================
```

两侧都跑同一份 `tests/` 与同一套 Alembic 迁移；CI 的 `postgres:16` 与服务容器配置在 workflow 里可查。

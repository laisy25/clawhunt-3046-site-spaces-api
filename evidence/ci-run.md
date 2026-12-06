# CI 运行记录（GitHub Actions 真实运行）

- 仓库：<https://github.com/laisy25/clawhunt-3046-site-spaces-api>（public，默认分支 `main`）
- 工作流：[.github/workflows/tests.yml](../.github/workflows/tests.yml)
- 运行环境：`ubuntu-latest` + `postgres:16` service container（`pg_isready` 健康检查通过）
- 步骤：安装依赖 → `alembic upgrade head` → `python -m pytest` → 重新导出 OpenAPI 与设施字典并
  `git diff --exit-code docs`（无漂移）→ 上传证据

## 最近一次（代码与测试的最终版本）

- 运行 #47603871450：<https://github.com/laisy25/clawhunt-3046-site-spaces-api/actions/runs/47603871450>
- 提交：`5bb42a7415d5f8f8f72a66f5ecd47339e0ec5430`
- 结论：**success**
- Actions 日志原文（pytest 末行）：

```
======================== 58 passed, 1 warning in 3.25s ========================
```

## 之前的运行（同一工作流，均可点开核对）

- #47603074346（提交 `05bedc2`）：success —— <https://github.com/laisy25/clawhunt-3046-site-spaces-api/actions/runs/47603074346>
- #47603217622（提交 `7263476`）：success —— <https://github.com/laisy25/clawhunt-3046-site-spaces-api/actions/runs/47603217622>

本机同一套用例在真实 PostgreSQL 16.9（Windows，端口 55436）上的结果：

```
======================== 58 passed, 1 warning in 8.16s ========================
```

两侧跑同一份 `tests/`、同一套 Alembic 迁移与同一份导出脚本；CI 的 `postgres:16` 服务容器配置在 workflow
文件里可查，`evidence/verify.txt` 记录了本机 pytest 末行与文档漂移检查的退出码。

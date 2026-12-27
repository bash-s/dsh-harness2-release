# Harness2-main.zip 兼容性验证笔记

日期：2026-12-26 ｜ 环境：Windows，Python 3.12.14

## 项目身份

`E:\agent\Harness2-main.zip` 是 MassLab-SII/Harness2（"Harness Tax for GUI Agents"），
OSWorld 桌面 GUI Agent 的评测框架。它不是 DSH 插件：zip 内没有 `package.json`、
`cordis.patch.yml` 或任何 DSH 引用；入口是 Python CLI `python -m harness2`。

## Windows 离线命令实测

- `python -m harness2 prompt --format json_block --tools primitive --resolution 1280x720`
  在未修改的原包上退出码 0，输出 10,116 字节。
- 原包上 `python -m harness2 validate` 和 `matrix` 在 Windows 上失败：
  `ValueError: source manifest has missing or extra source files`。
  原因是 `harness2/cli.py` 的 `verify_sources()` 用 `str(Path)` 得到反斜杠路径，
  而 SOURCE_MANIFEST 里是 POSIX 正斜杠路径。内容并没有缺失。

## 临时副本上的最小修复（未改原 zip）

1. `harness2/cli.py`：`actual={p.relative_to(ROOT).as_posix() ...}`（原为 `str(...)`）。
2. `tools/freeze_sources.py`：清单 `path` 也用 `.as_posix()`。
3. 运行 `python tools/freeze_sources.py` 重新生成 SOURCE_MANIFEST（修改源码后必须重算哈希）。

修复后实测：
- `python -m harness2 validate` → `{"valid": true, "tasks": 55, "all_conditions": 126, ...}`
- `python -m harness2 matrix` → `{"conditions": 126, "tasks": 55, "episodes_per_model": 6930}`

## 尚未验证 / 仍有的 Windows 问题

- 本机没有 OSWorld checkout（无 `desktop_env`）、没有 `BENCHMARK_API_KEY`，
  因此没有执行任何 episode，也没测真实裁判和远端 OSWorld manager。
- `tools/run_matrix.py` 顶部 `import fcntl`，Windows 上直接不可用（批量并发入口）。
- 装了请求/校验测试依赖并设置 `PYTHONUTF8=1` 后跑完整 unittest：191 项，
  2 failures + 11 errors；其中 8 个 error 是缺 `fcntl`，其余是反斜杠路径假设。
  未设 PYTHONUTF8 时更多（默认 GBK 解码 UTF-8 文件会报错）。
- 结论：仅 `prompt`/`decode` 等纯离线命令可直接用；要完整跑 Windows 原生评测仍需移植。

## 与 DSH 的边界

不接入 DSH 时互不影响，不会与 clarify/push 冲突。若把 DSH 当作被评测的 GUI Agent，
push 的提示词/追加拿步与 clarify 的协议/门禁/记忆会污染 harness 对照实验；
应使用独立 DSH_HOME/profile 并排除这两个插件（或让它们成为所有组固定的一部分）。

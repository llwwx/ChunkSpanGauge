<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ChunkSpanGauge · 论据区间 [35,65) 超出了两个切块各自的边界" width="100%">

**核对检索切块能否完整容纳指定论据，找出全文覆盖无缺口却仍被切断的答案。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ChunkSpanGauge/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

全文每个词元都已索引，单次检索却可能只返回论据的开头或结尾。请标出**必须一起返回的区间**。

## 一分钟上手 · 一次检索能否返回完整答案

两个分块 [0,60) 和 [40,100) 覆盖了所有词元，但论断 [35,65) 仍跨越分块边界。将其列入 `required_spans`，就能发现总覆盖率无法揭示的问题。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python chunkspangauge.py examples/answer_span.json --json
```

[完整输入](examples/answer_span.json) · [完整报告](examples/answer_span.report.json) · 退出码 `1` · `details.required_spans`

```json
[
  {
    "id": "source",
    "status": "contained",
    "chunk": "a"
  },
  {
    "id": "claim",
    "status": "split",
    "chunk": null
  }
]
```

每段使用唯一字符串 ID，`start` 和 `end` 沿用文档坐标，左闭右开。即使 `require_full:false`，每段也必须有一个完整容纳它的分块。`split` 表示并集覆盖但单块不完整，`gap` 表示存在缺口。扫描时优先选终点最远的块，同终点依次按起点和 ID 选取。工具只看坐标，不执行分词。

<img src="assets/demo.zh-CN.svg" alt="answer_span.json 的终端结果及退出码 1" width="100%">

## 为什么用 ChunkSpanGauge

- 末段提前结束。
- 重叠区放大索引长度。
- 相接的区间被重复计数。

<img src="assets/concept.zh-CN.svg" alt="论据区间 [35,65) 超出了两个切块各自的边界" width="100%">

切块 `a` 缺少最后 5 个单位，切块 `b` 缺少最前 5 个。较短的 `source` 区间已完整落入 `a`，无需调整。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python chunkspangauge.py examples/clean.json
python -m pip install .
chunkspangauge examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
chunkspangauge examples/flagged.json
```

## 工作原理

按顺序扫描端点，定位空白、重叠区间和覆盖深度峰值。分块长度之和减去覆盖并集长度，再除以并集长度，得到冗余率。零覆盖时冗余率为 0，若启用全覆盖检查仍会失败。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from chunkspangauge import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_redundancy_ratio"] = 0.1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "document_units": 100,
  "covered_units": 100,
  "gap_units": 0,
  "extra_units": 20,
  "redundancy_ratio": 0.2,
  "peak_depth": 2
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
chunkspangauge examples/clean.json --json > report.json
```

## 输入与输出

整数 `length` 取 1 至 10¹²。`chunks` 中每项需有唯一非空字符串 `id`，并用整数偏移量表示半开区间 `[start, end)`，满足 `0 ≤ start < end ≤ length`。布尔值 `require_full` 默认为 `true`，非负上限 `max_redundancy_ratio` 默认为 1。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `length` | `100` | `100` |
| `chunks` | 数组 (2) | 数组 (2) |
| `max_redundancy_ratio` | `0.25` | `0.25` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `document_units` | `100` | `100` |
| `covered_units` | `100` | `50` |
| `gap_units` | `0` | `50` |
| `extra_units` | `20` | `20` |
| `redundancy_ratio` | `0.2` | `0.4` |
| `peak_depth` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
chunkspangauge [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

所有偏移量、区间和文档长度必须使用同一单位。字节偏移量不能直接和词元偏移量比较。覆盖情况无法说明文本是否相关。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)

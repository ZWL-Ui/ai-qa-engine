# aitestlab · AI 驱动测试演示项目

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Zero deps](https://img.shields.io/badge/核心管线-零第三方依赖-orange)](#轻量零依赖)
[![Offline demo](https://img.shields.io/badge/演示-离线可跑-lightgrey)](#快速开始)

一个轻量、可复现、**离线也能跑**的 AI 驱动测试演示，以 **Agentic Testing（智能体化测试）** 为骨架：三个专职 Agent 组成最小测试智能体编队，覆盖**用例生成 → 执行辅助（失败聚类与根因分析）→ 结果分析与报告**，并对照行业热门走向（视觉测试、自愈、变更回归、LLM 评测等）给出可落地的扩展路线——**不只是「AI 写用例」**。

> 业务规则源自真实灵活用工平台「计时任务候补」功能的测试关注点（8/9/2/3/5/7 状态机、2 小时候补门槛、15 分钟确认窗口、5 类消息），**已脱敏简化，代码全新编写**。详见 [结合真实项目移植指南](docs/11-结合真实项目移植指南.md)。

## 它能演示什么

| 环节 | Agent | AI 做什么 | 产物 |
|---|---|---|---|
| 用例生成 | casegen | 读需求文档 → 生成 16 条结构化用例（含状态机全分支与时间门槛边界） | generated_cases.json |
| 执行辅助 | triage | 失败按聚类给候选根因、排除依据、回归建议（无失败零调用） | triage.md |
| 结果分析 | reporter | 结论摘要 + 放行建议（放行/有条件放行/阻塞） | report.md |

**核心亮点**：

- **数据与叙事分离**：通过率、聚类数、根因命中率等数字全部由管线真实计算，LLM 只负责解读，杜绝「模型编数字」；
- **可判定验收**：buggy 场景注入已知缺陷，AI 根因是否命中可机器判定（根因命中率 100%）；
- **人机协同**：AI 生成后经人工评审节点（演示驳回 TC-016），评审记录留痕；
- **双通道 LLM**：内置离线 Mock Provider（零密钥、确定性），一行环境变量切换到任意 OpenAI 兼容服务（DeepSeek / Qwen / Ollama…）。

## 快速开始

```bash
git clone https://github.com/ZWL-Ui/ai-test-lab.git && cd ai-test-lab
make demo        # 健康场景 + 缺陷场景 + 26 项验收，全程离线、零依赖
```

或分步执行：

```bash
PYTHONPATH=src python3 -m aitestlab demo --scenario healthy --out demo_out
PYTHONPATH=src python3 -m aitestlab demo --scenario buggy   --out demo_out
python3 scripts/verify_demo.py              # 26/26 项验收通过 → 退出码 0
```

预期输出（缺陷场景）：

```text
AI 生成用例    : 16 条
人工评审后执行  : 15 条（驳回 1 条）
执行结果       : 14 通过 / 1 失败，通过率 93.33%
失败聚类       : 确认截止时间
AI 根因命中率   : 100.00%
```

产物在 `demo_out/healthy` 与 `demo_out/buggy` 下（7 个文件/场景），仓库内另附预生成样例 [examples/sample_out/](examples/sample_out/buggy/report.md)。

## 架构一图流（Mermaid，GitHub 原生渲染）

```mermaid
flowchart TD
    REQ[("需求文档<br/>waitlist_req.md")] --> CG["① casegen<br/>用例生成 Agent"]
    CG --> CASES["generated_cases.json<br/>16 条结构化用例"]
    CASES --> REVIEW{"人工评审<br/>manual_decisions.json"}
    REVIEW -->|"驳回 1 条（TC-016）"| FINAL["final_cases.json<br/>15 条执行集"]
    FINAL --> RUNNER["② runner<br/>确定性执行器<br/>7 种断言原语"]
    RUNNER <--> SUT[("SUT<br/>候补领域服务<br/>状态机 + 消息流水")]
    RUNNER --> RESULTS["results.json<br/>junit.xml"]
    RESULTS --> HASFAIL{"存在失败？"}
    HASFAIL -->|"否（healthy）"| REPORTER["④ reporter<br/>报告 Agent"]
    HASFAIL -->|"是（buggy）"| TRIAGE["③ triage<br/>失败聚类 + 根因 Agent"]
    TRIAGE --> REPORTER
    LLM[("LLM Provider 双通道<br/>Mock / OpenAI Compat")] -.->|"Prompt"| CG
    LLM -.->|"仅失败时调用"| TRIAGE
    LLM -.->|"叙事层"| REPORTER
    REPORTER --> OUT["report.md · triage.md"]
    OUT --> VERIFY["verification<br/>26 项验收检查"]
    VERIFY -->|"退出码 0/1"| CI["CI 门禁"]
```

> 完整 8 张流程图（状态机 / 端到端时序 / 根因闭环 / LLM 双通道 / 核心类图 / CI 门禁 / 行业演进）见 [docs/13-流程图集.md](docs/13-流程图集.md)。

## 接入真实 LLM（可选）

```bash
export AITEST_PROVIDER=openai-compat
export AITEST_BASE_URL=https://api.deepseek.com/v1
export AITEST_API_KEY=sk-xxx
export AITEST_MODEL=deepseek-chat
```

更多配置见 [.env.example](.env.example)；供应商实现只有标准库 urllib，不引入 SDK。

## 效果评估指标（摘要）

| 指标 | 演示值（机器可验证） |
|---|---|
| AI 用例生成 | 16 条 / 8 个业务聚类 / 3 处时间门槛 |
| 人工评审驳回率 | 1/16 = 6.25% |
| 通过率 | healthy 100% · buggy 93.33% |
| AI 根因命中率 | buggy 1/1 = 100%（注入缺陷已知） |
| 无失败零调用 | healthy 场景 triage 不调用 LLM |

完整指标定义与真实项目测算方法见 [docs/08-效果评估指标.md](docs/08-效果评估指标.md)。

## 行业趋势对照（不只是写用例）

| 热门趋势 | 一句话 | 本项目状态 |
|---|---|---|
| 智能体化测试（Agentic Testing） | 多 Agent 分工的测试智能体 | ✅ 三 Agent 编队即最小实现 |
| 多模态视觉测试 | LLM 看截图做视觉回归 / 文案断言 | 🔧 runner 扩展截图断言 |
| 自愈测试 | 失败定位器自动修复重跑 | 🔧 triage 分类 + fixer Agent |
| 测试右移 / 线上根因定位 | 生产日志与 trace 驱动定位 | 🔧 SLS/ELK 日志注入 triage |
| LLM 评测（LLM-as-Judge） | 测 AI 本身：幻觉率 / prompt 回归 | 🎯 用本项目测本项目 |
| 变更驱动回归选择 | diff 挑最小回归集 | 🔧 selector Agent |
| AI 缺陷自动修复 | 根因 → 补丁 → 回归闭环 | 🔧 注入缺陷天然适合评测 |

完整 10 个方向与扩展路径见 [docs/12-AI测试行业趋势与热点方向.md](docs/12-AI测试行业趋势与热点方向.md)。

## 文档索引

| 文档 | 内容 |
|---|---|
| [01-项目定位与目标](docs/01-项目定位与目标.md) | 定位、痛点、目标、设计原则 |
| [02-适用场景](docs/02-适用场景.md) | 适用/不适用场景、真实业务映射 |
| [03-整体架构](docs/03-整体架构.md) | 架构图、六步数据流、三个关键设计 |
| [04-核心模块职责](docs/04-核心模块职责.md) | 模块职责表、依赖方向 |
| [05-AI在三个环节的具体作用](docs/05-AI在三个环节的具体作用.md) | 三 Agent 的输入输出与价值 |
| [06-目录结构与示例测试资产](docs/06-目录结构与示例测试资产.md) | 目录树、资产清单、用例 Schema |
| [07-演示场景](docs/07-演示场景.md) | 四个演示场景的操作与预期 |
| [08-效果评估指标](docs/08-效果评估指标.md) | 指标定义与测算方法 |
| [09-局限性与扩展方向](docs/09-局限性与扩展方向.md) | 7 条局限、10 个扩展方向 |
| [10-验收标准](docs/10-验收标准.md) | 26 项机器可判定验收清单 |
| [11-结合真实项目移植指南](docs/11-结合真实项目移植指南.md) | 五步移植法、多模块扩展映射 |
| [12-AI测试行业趋势与热点方向](docs/12-AI测试行业趋势与热点方向.md) | 10 大热门趋势与本项目的对应与扩展路线 |
| [13-流程图集](docs/13-流程图集.md) | 8 张 Mermaid 图：全景 / 状态机 / 时序 / 根因闭环 / 类图 / CI 门禁 |

## 工程约定

- 核心管线**零第三方依赖**（纯 Python 标准库）；`requirements.txt` 仅含 pytest（可选用）。
- `make test` 运行仓库自带 16 条测试（14 条手写基线单测 + 2 条端到端验收）。
- `demo_out/` 不提交（gitignore），预生成的演示样例在 `examples/sample_out/`。

## License

[MIT](LICENSE) © 2026 aitestlab contributors

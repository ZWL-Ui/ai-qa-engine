# aiqaengine · AI 驱动测试引擎

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Zero deps](https://img.shields.io/badge/核心管线-零第三方依赖-orange)](#工程约定)
[![Offline-ready](https://img.shields.io/badge/离线可复现-lightgrey)](#快速开始)

一个轻量、可复现、**离线也能跑**的 AI 驱动测试引擎，以 **Agentic Testing（智能体化测试）** 为骨架：三个专职 Agent 组成最小测试智能体编队，覆盖**用例生成 → 执行辅助（失败聚类与根因分析）→ 结果分析与报告**，并对照行业热门走向（视觉测试、自愈、变更回归、LLM 评测等）给出可落地的扩展路线——**不只是「AI 写用例」**。

> 业务规则源自真实灵活用工平台「计时任务候补」功能的测试关注点（8/9/2/3/5/7 状态机、2 小时候补门槛、15 分钟确认窗口、5 类消息），**已脱敏简化，代码全新编写**。详见 [结合真实项目移植指南](docs/11-结合真实项目移植指南.md)。

## 核心能力与价值

| 环节 | Agent | AI 做什么 | 产物 |
|---|---|---|---|
| 用例生成 | casegen | 读需求文档 → 生成 16 条结构化用例（含状态机全分支与时间门槛边界） | generated_cases.json |
| 执行辅助 | triage | 失败按聚类给候选根因、排除依据、回归建议（无失败零调用） | triage.md |
| 结果分析 | reporter | 结论摘要 + 放行建议（放行/有条件放行/阻塞） | report.md |

**核心亮点**：

- **数据与叙事分离**：通过率、聚类数、根因命中率等数字全部由管线真实计算，LLM 只负责解读，杜绝「模型编数字」；
- **可判定验收**：buggy 场景注入已知缺陷，AI 根因是否命中可机器判定（根因命中率 100%）；
- **人机协同**：AI 生成后经人工评审节点（驳回 TC-016），评审记录留痕；
- **双通道 LLM**：内置离线 Mock Provider（零密钥、确定性），一行环境变量切换到任意 OpenAI 兼容服务（DeepSeek / Qwen / Ollama…）。

## 快速开始

```bash
git clone https://github.com/ZWL-Ui/ai-qa-engine.git && cd ai-qa-engine
make run        # 健康场景 + 缺陷场景 + 26 项验收，全程离线、零依赖
```

或分步执行：

```bash
PYTHONPATH=src python3 -m aiqaengine run --scenario healthy --out outputs
PYTHONPATH=src python3 -m aiqaengine run --scenario buggy   --out outputs
python3 scripts/verify.py              # 26/26 项验收通过 → 退出码 0
```

预期输出（缺陷场景）：

```text
AI 生成用例    : 16 条
人工评审后执行  : 15 条（驳回 1 条）
执行结果       : 14 通过 / 1 失败，通过率 93.33%
失败聚类       : 确认截止时间
AI 根因命中率   : 100.00%
```

产物在 `outputs/healthy` 与 `outputs/buggy` 下（7 个文件/场景），仓库内另附预生成样例 [examples/sample_out/](examples/sample_out/buggy/report.md)。

## 核心架构与流程图（Mermaid，GitHub 原生渲染）

### 图 1 · 管线全景：三 Agent 编队 + 确定性内核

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

实线 = 数据流；虚线 = LLM 调用。triage 仅在有失败时被调用（healthy 场景零 LLM 分析调用）。

### 图 2 · 候补状态机：SUT 的完整业务规则

```mermaid
stateDiagram-v2
    [*] --> APPLY: 提交报名
    APPLY: 报名中（1）
    APPLY --> CONFIRMED: 班次未满｜直接接单·生成订单
    APPLY --> WAITLIST: 已满 且 距开工>2h｜发 181
    APPLY --> [*]: 已满 且 距开工≤2h｜拒绝报名
    WAITLIST: 候补中（8）
    WAITLIST --> WAIT_CONFIRM: 算法 WAIT_CONFIRM｜发 183·记录成功时间
    WAITLIST --> CONFIRMED: 算法 HIRE·名额充足｜发 182·免确认
    WAITLIST --> REJECTED: 算法 REJECT
    WAITLIST --> USER_CANCEL: 用户退出候补｜发 184
    WAITLIST --> USER_CANCEL: 定时清理·距开工≤2h｜发 11404
    WAITLIST --> CONFLICT: 时间冲突自动取消｜发 184
    WAIT_CONFIRM: 候补成功待确认（9）
    WAIT_CONFIRM --> CONFIRMED: ≤15min 确认·名额充足·无冲突｜发 182·生成订单
    WAIT_CONFIRM --> WAITLIST: 确认时名额被抢｜9→8 回退
    WAIT_CONFIRM --> USER_CANCEL: 超过 15min｜发 184
    WAIT_CONFIRM --> USER_CANCEL: 用户取消候补｜发 184
    WAIT_CONFIRM --> CONFLICT: 与已录取班次冲突｜发 184
    CONFIRMED: 已确认（2）·有订单
    REJECTED: 已拒绝（3）
    USER_CANCEL: 用户取消（5）
    CONFLICT: 时间冲突取消（7）
    CONFIRMED --> [*]
    REJECTED --> [*]
    USER_CANCEL --> [*]
    CONFLICT --> [*]
```

7 状态 × 15 条流转，每条标注消息 type；**只有状态 2 才生成订单**——状态与订单强一致是资金链路类需求的验收红线。

### 图 3 · 端到端时序：一次 buggy 运行的完整交互

```mermaid
sequenceDiagram
    autonumber
    participant P as Pipeline
    participant CG as casegen
    participant R as Runner
    participant SUT as WaitlistService
    participant T as triage
    participant RP as reporter
    participant L as LLM Provider

    P->>CG: 需求文档 waitlist_req.md
    CG->>L: Prompt + MOCK_KEY（mock 读夹具）
    L-->>CG: 16 条结构化用例
    CG-->>P: cases JSON（Schema 校验通过）
    P->>P: 人工评审：驳回 TC-016
    P->>R: 执行 15 条用例
    R->>SUT: register / algorithm_callback / confirm ...
    SUT-->>R: 状态 + 消息流水
    R-->>P: results.json（14 通过 / 1 失败）
    alt 存在失败（buggy）
        P->>T: 失败明细（feature 聚类）
        T->>L: 聚类 payload
        L-->>T: 候选根因 + 回归建议
        T-->>P: triage.md（根因命中 _check_deadline）
    else 无失败（healthy）
        P->>P: 跳过 triage（零 LLM 调用）
    end
    P->>RP: 真实统计 + 聚类结论
    RP->>L: 报告叙事请求
    L-->>RP: 结论摘要 + 放行建议
    RP-->>P: report.md
    P->>P: verification：26 项验收 → 退出码 0
```

### 图 4 · 故障演练闭环：根因命中率的度量原理

```mermaid
flowchart LR
    A["注入已知缺陷<br/>confirm 跳过 15min 截止校验"] --> B["执行 15 条用例"]
    B --> C["TC-009 失败<br/>超时确认竟生成订单"]
    C --> D["feature 聚类<br/>『确认截止时间』×1"]
    D --> E["AI 根因分析<br/>候选① _check_deadline 校验缺失"]
    E --> F{"与注入缺陷比对"}
    F -->|"命中"| G["根因命中率 = 1/1 = 100%"]
    G --> H["报告建议：阻塞<br/>修复后聚类回归"]
    H --> I["修复 → 重跑 → 全绿<br/>形成可评测闭环"]
```

注入**已知**缺陷，使「AI 根因是否命中」可机器判定——这是根因命中率指标的基础，也天然适配 AI 自动修复能力的质量评测。

### 图 5 · LLM 双通道：离线可复现 / 真实模型可插拔

```mermaid
flowchart TB
    A["Prompt<br/>system + user + payload"] --> B{"AITEST_PROVIDER?"}
    B -->|"mock（默认）"| C["MockProvider<br/>读 fixtures/mock/<br/>离线·零密钥·确定性"]
    B -->|"openai-compat"| D["OpenAICompatProvider<br/>标准库 urllib"]
    D --> E["POST /chat/completions<br/>DeepSeek / Qwen / Ollama"]
    C --> F["回复文本"]
    E --> F
    F --> G{"用途分流"}
    G -->|"casegen"| H["JSON 用例<br/>Schema 校验"]
    G -->|"triage"| I["根因叙事<br/>事实数据管线自算"]
    G -->|"reporter"| J["结论摘要<br/>统计数字不进 LLM"]
```

> 更多图（核心类图 / CI 门禁 / 行业演进）与完整图例说明见 [docs/13-流程图集.md](docs/13-流程图集.md)。

## 接入真实 LLM（可选）

```bash
export AITEST_PROVIDER=openai-compat
export AITEST_BASE_URL=https://api.deepseek.com/v1
export AITEST_API_KEY=sk-xxx
export AITEST_MODEL=deepseek-chat
```

更多配置见 [.env.example](.env.example)；供应商实现只有标准库 urllib，不引入 SDK。

## 效果评估指标（摘要）

| 指标 | 实测值（机器可验证） |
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
| [07-应用场景](docs/07-应用场景与操作指南.md) | 四个应用场景的操作与预期 |
| [08-效果评估指标](docs/08-效果评估指标.md) | 指标定义与测算方法 |
| [09-局限性与扩展方向](docs/09-局限性与扩展方向.md) | 7 条局限、10 个扩展方向 |
| [10-验收标准](docs/10-验收标准.md) | 26 项机器可判定验收清单 |
| [11-结合真实项目移植指南](docs/11-结合真实项目移植指南.md) | 五步移植法、多模块扩展映射 |
| [12-AI测试行业趋势与热点方向](docs/12-AI测试行业趋势与热点方向.md) | 10 大热门趋势与本项目的对应与扩展路线 |
| [13-流程图集](docs/13-流程图集.md) | 8 张 Mermaid 图：全景 / 状态机 / 时序 / 根因闭环 / 类图 / CI 门禁 |

## 工程约定

- 核心管线**零第三方依赖**（纯 Python 标准库）；`requirements.txt` 仅含 pytest（可选用）。
- `make test` 运行仓库自带 16 条测试（14 条手写基线单测 + 2 条端到端验收）。
- `outputs/` 不提交（gitignore），预生成的运行样例在 `examples/sample_out/`。

## License

[MIT](LICENSE) © 2026 aiqaengine contributors

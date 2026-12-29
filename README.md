# aiqaengine · AI 质量保障引擎

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Zero deps](https://img.shields.io/badge/核心管线-零第三方依赖-orange)](#工程约定)
[![Offline-ready](https://img.shields.io/badge/离线可复现-lightgrey)](#快速开始)

面向 **Agentic Testing（智能体化测试）时代**的 AI 质量保障引擎：三个专职 Agent 组成最小测试智能体编队，核心价值在**失败根因定位、执行辅助与质量报告**——用例生成只是其中基础的一环。项目对照 **10 大行业趋势**给出可落地的工程路线：视觉测试、自愈、测试右移、LLM 评测、变更回归、缺陷自动修复、MCP 化……

> 业务蓝本取自真实灵活用工平台「计时任务候补」功能（已脱敏简化，代码全新编写）。详见 [结合真实项目移植指南](docs/11-结合真实项目移植指南.md)。

## 为什么值得关注：行业趋势与本项目定位

AI 测试正在从「辅助写用例」走向「自主测试智能体」。行业演进曲线与本项目所处位置：

```mermaid
flowchart LR
    A["AI 写用例<br/>单点问答"] --> B["单点分析<br/>失败根因·报告生成"]
    B --> C["Agent 编队<br/>三 Agent + 确定性内核<br/>（本项目所在阶段）"]
    C --> D["人机协同<br/>评审·放行·回滚"]
    D --> E["自主测试智能体<br/>规划-执行-验证-汇报闭环"]
    E --> F["MCP 化·平台编排<br/>测试能力开放为工具"]
```

**10 大趋势与本项目的对应**（✅ 已实现 / 🔧 可低成本扩展 / 🎯 建议路线，逐条落法见 [docs/12-AI测试行业趋势与热点方向.md](docs/12-AI测试行业趋势与热点方向.md)）：

| 趋势 | 一句话 | 本项目状态 |
|---|---|---|
| 智能体化测试 Agentic Testing | 多 Agent 分工的测试智能体 | ✅ 三 Agent 编队 |
| 多模态视觉测试 | LLM 看截图做视觉回归 / 文案断言 | 🔧 runner 截图断言扩展 |
| 自愈测试 Self-healing | 失败定位器自动修复重跑 | 🔧 triage 分类 + fixer Agent |
| 测试右移 / 线上根因定位 | 生产日志与 trace 驱动定位 | 🔧 SLS/ELK 日志注入 triage |
| LLM 评测（LLM-as-Judge） | 测 AI 本身：幻觉率 / prompt 回归 | 🎯 用本项目测本项目 |
| 变更驱动回归选择 | diff 挑最小回归集 | 🔧 selector Agent |
| AI 缺陷自动修复 | 根因 → 补丁 → 回归闭环 | 🔧 注入缺陷天然适配评测 |
| 合成测试数据 | 边界值 / 组合爆炸智能造数 | 🔧 数据工厂 AI 化 |
| 可观测性驱动测试 | 告警 / 日志反哺用例 | 🔧 错误路径自动转用例 |
| 测试工具 MCP 化 | 测试能力开放为工具 | 🎯 封装 MCP server |

## 核心能力（用例生成只是基础一环）

| 环节 | Agent | 价值 | 产物 |
|---|---|---|---|
| **执行辅助 · 失败根因** | triage | 失败聚类 + 候选根因 + 回归建议；无失败零调用 | triage.md |
| **结果分析与报告** | reporter | 结论摘要 + 放行建议（放行/有条件放行/阻塞） | report.md |
| 用例生成（基础） | casegen | 需求文档 → 结构化用例（82 条基线，10 聚类边界组合） | generated_cases.json |

**工程范式（可复制的部分）**：

- **数据与叙事分离**：通过率、聚类数、命中率等数字全部由管线真实计算，LLM 只负责解读，杜绝「模型编数字」；
- **故障演练即验收**：注入已知缺陷使「AI 根因命中率」可机器判定——缺陷场景 4/4 命中，根因命中率 100%；
- **人机协同内置**：AI 生成 → 人工评审 → 放行建议，评审记录留痕；
- **双通道 LLM**：离线 Mock 可复现 + 一行环境变量接 DeepSeek / Qwen / Ollama。

## 快速开始

```bash
git clone https://github.com/ZWL-Ui/ai-qa-engine.git && cd ai-qa-engine
make run        # 健康 + 缺陷两场景 + 26 项验收，全程离线、零第三方依赖
```

预期：健康场景 80/80 通过；缺陷场景 76/80（95.00%），失败 4 条全部命中「确认截止时间」聚类，AI 根因命中率 100%。产物在 `outputs/`，预生成样例见 [examples/sample_out/](examples/sample_out/buggy/report.md)。

## 核心流程图（Mermaid，GitHub 原生渲染）

### 图 1 · 端到端时序：一次缺陷场景的完整交互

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
    L-->>CG: 82 条结构化用例
    CG-->>P: cases JSON（Schema 校验通过）
    P->>P: 人工评审：驳回 TC-049 / TC-050
    P->>R: 执行 80 条用例
    R->>SUT: register / algorithm_callback / confirm ...
    SUT-->>R: 状态 + 消息流水
    R-->>P: results.json（76 通过 / 4 失败）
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

### 图 2 · 故障演练闭环：根因命中率的度量原理

```mermaid
flowchart LR
    A["注入已知缺陷<br/>confirm 跳过 15min 截止校验"] --> B["执行 80 条用例"]
    B --> C["确认截止聚类 4 条失败<br/>超时确认仍生成订单"]
    C --> D["feature 聚类<br/>『确认截止时间』×4"]
    D --> E["AI 根因分析<br/>候选① _check_deadline 校验缺失"]
    E --> F{"与注入缺陷比对"}
    F -->|"命中"| G["根因命中率 = 4/4 = 100%"]
    G --> H["报告建议：阻塞<br/>修复后聚类回归"]
    H --> I["修复 → 重跑 → 全绿<br/>形成可评测闭环"]
```

注入**已知**缺陷，使「AI 根因是否命中」可机器判定——这是根因命中率指标的基础，也天然适配 AI 自动修复能力的质量评测。

### 图 3 · LLM 双通道：离线可复现 / 真实模型可插拔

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

> 完整 8 张图（状态机 / 管线全景 / 核心类图 / CI 门禁 / 行业演进等）与图例说明见 [docs/13-流程图集.md](docs/13-流程图集.md)。

## 接入真实 LLM（可选）

```bash
export AITEST_PROVIDER=openai-compat
export AITEST_BASE_URL=https://api.deepseek.com/v1
export AITEST_API_KEY=sk-xxx
export AITEST_MODEL=deepseek-chat
```

更多配置见 [.env.example](.env.example)；供应商实现只有标准库 urllib，不引入 SDK。

## 效果评估（摘要）

| 指标 | 实测值（机器可验证） |
|---|---|
| AI 根因命中率 | 缺陷场景 4/4 = 100%（注入缺陷已知，可判定） |
| 无失败零调用 | 健康场景 triage 零 LLM 调用（成本口径） |
| 失败聚类收敛 | 4 条失败 → 1 个聚类 → 1 份根因分析 |
| 通过率 | healthy 100% · buggy 95.00% |
| 报告与门禁 | 统计 + AI 叙事一键产出，JUnit XML 可直接进 CI |
| 用例基线（基础能力） | 82 条 / 10 聚类 / 三处时间门槛全边界（生成器可复现） |

完整指标定义与真实项目测算方法见 [docs/08-效果评估指标.md](docs/08-效果评估指标.md)。

## 文档索引

| 文档 | 内容 |
|---|---|
| [12-AI测试行业趋势与热点方向](docs/12-AI测试行业趋势与热点方向.md) | **10 大热门趋势与本项目的对应与扩展路线（首页核心）** |
| [03-整体架构](docs/03-整体架构.md) | 架构图、六步数据流、三个关键设计 |
| [05-AI在三个环节的具体作用](docs/05-AI在三个环节的具体作用.md) | 三 Agent 的输入输出与价值 |
| [13-流程图集](docs/13-流程图集.md) | 8 张 Mermaid 图：状态机 / 全景 / 类图 / CI 门禁等 |
| [08-效果评估指标](docs/08-效果评估指标.md) | 指标定义与测算方法 |
| [09-局限性与扩展方向](docs/09-局限性与扩展方向.md) | 7 条局限、10 个扩展方向 |
| [11-结合真实项目移植指南](docs/11-结合真实项目移植指南.md) | 五步移植法、多模块扩展映射 |
| [10-验收标准](docs/10-验收标准.md) | 26 项机器可判定验收清单 |
| [01-项目定位与目标](docs/01-项目定位与目标.md) · [02-适用场景](docs/02-适用场景.md) · [04-核心模块职责](docs/04-核心模块职责.md) · [06-目录结构与示例测试资产](docs/06-目录结构与示例测试资产.md) · [07-应用场景与操作指南](docs/07-应用场景与操作指南.md) | 定位 / 场景 / 模块 / 目录 / 操作 |

## 工程约定

- 核心管线**零第三方依赖**（纯 Python 标准库）；`requirements.txt` 仅含 pytest（可选用）。
- `make test` 运行仓库自带 16 条测试（14 条手写基线单测 + 2 条端到端验收）。
- `outputs/` 不提交（gitignore），预生成样例在 `examples/sample_out/`。

## License

[MIT](LICENSE) © 2026 aiqaengine contributors

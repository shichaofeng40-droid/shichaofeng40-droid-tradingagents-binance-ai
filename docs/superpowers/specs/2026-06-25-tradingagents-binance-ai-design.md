# TradingAgents Binance AI 部署设计

日期：2026-06-25

## 目标

为 `shichaofeng40-droid` 新建一个 GitHub 级项目仓库，仓库名为 `tradingagents-binance-ai`，以 `tauricresearch/TradingAgents` 的 `main` 分支 `v0.3.0` 为基础。

项目需要支持三个目标：

1. 本地与 Docker 一键部署。
2. Binance USDT-M 合约的模拟交易、测试网交易，以及显式开启后的受控实盘交易。
3. 可先测试、后接入真实订单路径的 AI 决策、风控、训练与优化模块。

系统默认采取保守模式：除非显式开启实盘交易，并且所有运行时风控检查都通过，否则不允许任何真实订单。

## 上游基座

上游 `tauricresearch/TradingAgents` 仓库已经提供：

- Python 包与 CLI 入口。
- Dockerfile 与 docker-compose 支持。
- 通过环境变量配置的多 LLM Provider 能力。
- 对 `BTC-USD` 这类 Yahoo 风格加密货币符号的支持。
- Research Manager、Trader、Portfolio Manager 的结构化输出。
- 针对结构化智能体输出、信号解析、加密资产处理和数据访问的测试。

新仓库应保留这个上游框架，而不是重写它。Binance 执行能力与生产级安全控制应作为独立层新增，这样后续仍然容易合并上游更新。

## 架构

仓库包含以下主要层：

### 1. 上游研究层

保留 TradingAgents 作为研究和辩论引擎。它负责输出组合决策和交易提案。首版实现应以包装上游输出为主，不对内部 LangGraph 流程做重度改造。

职责：

- 对指定标的运行多智能体分析。
- 保存人类可读的研究报告。
- 输出可解析的评级和交易动作。
- 为执行管线提供 AI 证据层。

### 2. 信号适配层

新增一个确定性的适配器，将 TradingAgents 输出转换为内部 `TradeSignal`。

初始信号字段：

- `symbol`：使用 Binance 格式，例如 `BTCUSDT`。
- `side`：只能是 `BUY`、`SELL` 或 `HOLD`。
- `confidence`：标准化为 `0.0` 到 `1.0`。
- `source_rating`：保留上游评级。
- `reason`：保留简短的决策理由。
- `mode`：只能是 `paper`、`testnet` 或 `live`。
- `timestamp`：信号生成时间。

如果上游输出缺失、互相矛盾、无法解析或置信度不足，适配器必须输出 `HOLD`。

### 3. 量化策略层

在接入任何强化学习逻辑之前，先新增简单、可测试、确定性的策略模块。

初始策略：

- 使用 EMA 或移动均线斜率的趋势过滤器。
- 使用 RSI 或 z-score 的均值回归过滤器。
- 使用 ATR 或已实现波动率的波动率过滤器。
- 将 AI 信号与量化过滤器合并的信号融合器。

首版信号融合规则必须可解释且确定。强化学习优化延后到训练模块中实现，并且首版不得直接控制实盘订单。

### 4. Binance 交易所层

在清晰接口之后新增 Binance USDT-M 合约集成。

必备能力：

- 获取交易所信息。
- 获取 K 线数据。
- 获取账户与仓位状态。
- 下市价单。
- 在支持的情况下撤单。
- 支持 Binance 测试网和实盘端点。
- 支持用于模拟交易的 dry-run 交易所实现。

交易所层绝不能从代码里硬编码读取 API key。密钥必须来自 `.env` 或运行时环境变量。

### 5. 风控引擎

新增硬性下单前风控引擎。订单必须先通过风控检查，才能进入交易所适配器。

初始规则：

- 默认 `LIVE_TRADING=false`。
- 默认 `TRADING_MODE=paper`。
- 单笔订单最大名义金额。
- 最大杠杆。
- 最大持仓数量。
- 按交易对设置白名单。
- 单日亏损限制。
- 最大回撤限制。
- 亏损后或连续拒绝信号后的冷却时间。
- 通过环境变量或本地状态文件控制的 kill switch。

任何配置缺失、市场数据过期、账户查询失败或风控规则报错，都必须阻止交易，并返回 `HOLD` / 不下单。

### 6. 运行编排层

新增一个非交互式运行器，与原有交互式 CLI 分离。

职责：

- 加载环境变量与运行配置。
- 获取市场数据。
- 在启用时运行 TradingAgents 研究流程。
- 运行量化过滤器。
- 融合信号。
- 执行风控检查。
- 执行模拟、测试网或实盘订单。
- 写入结构化 JSONL 审计日志。
- 写入简洁的运行报告。

编排器首版先支持单次运行模式。定时任务或常驻 daemon 模式可以在单次流程稳定后再加。

### 7. 训练与优化层

新增一个与实盘执行隔离的训练包。

初始范围：

- 回测历史信号。
- 扫描策略参数。
- 输出收益率、回撤、胜率、换手率、盈亏比、敞口等指标。
- 将实验结果保存为本地 artifacts。

延后范围：

- 强化学习智能体。
- Walk-forward 优化。
- 模拟盘晋级实盘的门槛体系。

首版中，任何训练输出都不能自动修改实盘交易参数。将训练结果提升为运行配置必须是显式操作。

## 仓库结构

目标结构：

```text
tradingagents-binance-ai/
  tradingagents/                  # 上游包
  cli/                            # 上游 CLI
  ta_live/
    config/
    exchange/
    risk/
    signals/
    strategies/
    training/
    runtime/
  scripts/
    run_paper.py
    run_testnet.py
    run_live.py
    smoke_binance.py
  tests/
    test_signal_adapter.py
    test_risk_engine.py
    test_exchange_paper.py
    test_runtime_guardrails.py
  docs/
    deployment.md
    binance_setup.md
    risk_controls.md
    github_publish.md
  .env.example
  Dockerfile
  docker-compose.yml
  README.md
```

## 配置

需要新增的环境变量：

- `TRADING_MODE=paper|testnet|live`。
- `LIVE_TRADING=false`。
- `BINANCE_API_KEY`。
- `BINANCE_API_SECRET`。
- `BINANCE_TESTNET=true`。
- `BINANCE_SYMBOL_ALLOWLIST=BTCUSDT,ETHUSDT`。
- `MAX_ORDER_NOTIONAL_USDT`。
- `MAX_TOTAL_EXPOSURE_USDT`。
- `MAX_LEVERAGE`。
- `MAX_DAILY_LOSS_USDT`。
- `MAX_DRAWDOWN_PCT`。
- `KILL_SWITCH=true|false`。

原有 TradingAgents 的 LLM 环境变量继续支持。

## 安全闸门

首版实现必须强制执行以下闸门：

1. 模拟交易不需要 Binance key，并且绝不调用真实下单端点。
2. 测试网交易需要 Binance key 与测试网端点配置。
3. 实盘交易必须同时满足 `TRADING_MODE=live`、`LIVE_TRADING=true`、`BINANCE_TESTNET=false`、交易对白名单、风控限制和成功预检。
4. 如果 AI 输出与风控或量化过滤器冲突，则不下单。
5. 如果下单前发生任何运行时异常，结果必须是不交易。
6. 如果下单后发生任何运行时异常，系统必须记录订单响应，并停止后续下单。

## Docker 部署

Docker Compose 应支持：

- `tradingagents`：上游交互式 CLI。
- `ta-paper`：非交互式模拟交易运行。
- `ta-testnet`：Binance 测试网运行。
- 在可行时继承上游的可选 `ollama` profile。

默认 `docker compose up` 路径不得运行实盘交易。

## GitHub 发布

目标仓库：

`shichaofeng40-droid/tradingagents-binance-ai`

当前工具状态：

- GitHub 连接器可以写入已有仓库。
- GitHub 连接器没有暴露新建仓库动作。
- 本机没有安装 `gh` CLI。

发布计划：

1. 生成并验证完整本地仓库。
2. 如果远端仓库已经存在，将它添加为 `origin` 并推送。
3. 如果远端仓库不存在，通过 GitHub 网页或安装 GitHub CLI 后创建，再推送本地仓库。

## 测试

在声明项目可部署之前，至少完成以下验证：

- 信号解析、模拟交易所、风控拒单、运行时防护的单元测试。
- 原始 TradingAgents 包的 import smoke test。
- Docker build 检查。
- 无 API key 条件下的 paper 模式运行。
- 如果提供 Binance key，则运行 Binance 测试网预检。

实盘模式只有在测试网执行和风控日志完成审查后，才视为已验证。

## 首版不做的事

- 无人工显式启用的全自动实盘交易。
- 由强化学习智能体直接控制实盘仓位大小。
- 高频交易或亚秒级执行。
- 组合保证金自动化。
- 超出 `.env` 与环境变量之外的密钥托管。
- 金融建议或保证收益承诺。

## 验收标准

部署完成需要满足：

1. 本地存在完整仓库，并且 Git 历史干净。
2. 仓库基于上游 TradingAgents，并保留上游许可证信息。
3. Paper 模式无需 Binance 凭证即可运行。
4. Testnet 模式具备文档化设置流程和可运行预检。
5. Live 模式默认被阻止，必须显式配置才能开启。
6. 风控检查有测试覆盖。
7. Docker Compose 可以构建项目。
8. README 和中文部署文档清楚说明如何安全运行 paper、testnet 和 live 模式。
9. 远端仓库创建后，本地仓库可以推送到 `shichaofeng40-droid/tradingagents-binance-ai`。

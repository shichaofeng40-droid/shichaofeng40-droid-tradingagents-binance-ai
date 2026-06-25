# TradingAgents Binance AI Deployment Design

Date: 2026-06-25

## Goal

Build a new GitHub-level project repository named `tradingagents-binance-ai` for `shichaofeng40-droid`, based on `tauricresearch/TradingAgents` `main` at `v0.3.0`.

The project must support three outcomes:

1. One-command local and Docker deployment.
2. Binance USDT-M paper trading, Testnet trading, and explicitly gated live trading.
3. AI decision, risk control, and future training or optimization modules that can be tested before any real order path is enabled.

The default system behavior is conservative: no real order is allowed unless live trading is explicitly enabled and all runtime risk gates pass.

## Upstream Baseline

The upstream `tauricresearch/TradingAgents` repository already provides:

- Python package and CLI entrypoint.
- Dockerfile and docker-compose support.
- Multi-provider LLM configuration through environment variables.
- Crypto asset support for Yahoo-style symbols such as `BTC-USD`.
- Structured Research Manager, Trader, and Portfolio Manager outputs.
- Tests for structured agent outputs, signal parsing, crypto asset handling, and data access.

The new repository should preserve this upstream framework instead of rewriting it. Binance execution and production safety should be added as a separate layer so upstream updates remain mergeable.

## Architecture

The repository will contain these major layers:

### 1. Upstream Research Layer

Keep TradingAgents as the research and debate engine. It produces portfolio decisions and transaction proposals. The first implementation should wrap its outputs rather than changing the internal LangGraph flow heavily.

Responsibilities:

- Run multi-agent analysis for a requested instrument.
- Save human-readable reports.
- Produce parseable ratings and trader actions.
- Provide the AI evidence layer for the execution pipeline.

### 2. Signal Adapter Layer

Add a deterministic adapter that converts TradingAgents outputs into an internal `TradeSignal`.

Initial signal fields:

- `symbol`, using Binance format such as `BTCUSDT`.
- `side`, one of `BUY`, `SELL`, or `HOLD`.
- `confidence`, normalized to `0.0` through `1.0`.
- `source_rating`, preserving the upstream rating.
- `reason`, preserving a short decision rationale.
- `mode`, one of `paper`, `testnet`, or `live`.
- `timestamp`.

If the upstream output is missing, contradictory, unparseable, or low confidence, the adapter must emit `HOLD`.

### 3. Quant Strategy Layer

Add simple, testable deterministic strategies before any reinforcement-learning logic.

Initial strategies:

- Trend-following filter using EMA or moving average slope.
- Mean-reversion filter using RSI or z-score.
- Volatility filter using ATR or realized volatility.
- Signal fusion that combines AI signal and quant filters.

The fusion rule should be explainable and deterministic in the first version. Reinforcement-learning optimization is deferred to a training module and must not directly control live orders in the initial release.

### 4. Binance Exchange Layer

Add a Binance USDT-M futures integration behind a clean interface.

Required capabilities:

- Fetch exchange info.
- Fetch klines.
- Fetch account and position state.
- Place market orders.
- Cancel orders where supported.
- Support Binance Testnet and Live endpoints.
- Support a dry-run exchange implementation for paper trading.

The exchange layer must never read API keys directly from code. Keys must come from `.env` or runtime environment variables.

### 5. Risk Engine

Add a hard pre-trade risk engine. Orders must pass risk checks before reaching the exchange adapter.

Initial rules:

- `LIVE_TRADING=false` by default.
- `TRADING_MODE=paper` by default.
- Maximum notional per order.
- Maximum leverage.
- Maximum number of open positions.
- Per-symbol allowlist.
- Daily loss limit.
- Maximum drawdown limit.
- Cooldown after losses or consecutive rejected signals.
- Kill switch through environment variable or local state file.

Any missing configuration, stale market data, failed account lookup, or risk-rule error must block trading and return `HOLD` / no order.

### 6. Runtime Orchestrator

Add a non-interactive runner separate from the original interactive CLI.

Responsibilities:

- Load environment and runtime config.
- Fetch market data.
- Run TradingAgents research when enabled.
- Run quant filters.
- Fuse signals.
- Run risk checks.
- Execute paper, Testnet, or live orders.
- Write structured JSONL audit logs.
- Write a concise run report.

The orchestrator should support single-run mode first. Scheduled or daemon mode can be added after the one-shot flow is stable.

### 7. Training and Optimization Layer

Add a training package that is isolated from live execution.

Initial scope:

- Backtest historical signals.
- Sweep strategy parameters.
- Produce metrics such as return, drawdown, win rate, turnover, profit factor, and exposure.
- Save experiment results to local artifacts.

Deferred scope:

- Reinforcement learning agent.
- Walk-forward optimization.
- Paper-trading promotion gates.

No training output may change live trading parameters automatically in the first release. Promotion to runtime config must be explicit.

## Repository Shape

Target structure:

```text
tradingagents-binance-ai/
  tradingagents/                  # upstream package
  cli/                            # upstream CLI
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

## Configuration

Required new environment variables:

- `TRADING_MODE=paper|testnet|live`.
- `LIVE_TRADING=false`.
- `BINANCE_API_KEY`.
- `BINANCE_API_SECRET`.
- `BINANCE_TESTNET=true`.
- `BINANCE_SYMBOL_ALLOWLIST=BTCUSDT,ETHUSDT`.
- `MAX_ORDER_NOTIONAL_USDT`.
- `MAX_TOTAL_EXPOSURE_USDT`.
- `MAX_LEVERAGE`.
- `MAX_DAILY_LOSS_USDT`.
- `MAX_DRAWDOWN_PCT`.
- `KILL_SWITCH=true|false`.

Existing TradingAgents LLM variables remain supported.

## Safety Gates

The first implementation must enforce these gates:

1. Paper trading requires no Binance key and never calls a real order endpoint.
2. Testnet trading requires Binance keys and testnet endpoint configuration.
3. Live trading requires `TRADING_MODE=live`, `LIVE_TRADING=true`, `BINANCE_TESTNET=false`, a symbol allowlist, risk limits, and a successful preflight.
4. If AI output conflicts with risk or quant filters, no trade is placed.
5. If any runtime exception occurs before order placement, the result is no trade.
6. If any runtime exception occurs after order placement, the system must log the order response and stop further orders.

## Docker Deployment

Docker Compose should support:

- `tradingagents`: upstream interactive CLI.
- `ta-paper`: non-interactive paper run.
- `ta-testnet`: Binance Testnet run.
- Optional `ollama` profile inherited from upstream where possible.

The default `docker compose up` path must not run live trading.

## GitHub Publishing

The target repository is:

`shichaofeng40-droid/tradingagents-binance-ai`

Current tool state:

- The GitHub connector can write to existing repositories.
- The connector does not expose a create-repository action.
- Local `gh` CLI is not installed.

Publishing plan:

1. Generate and validate the full local repository.
2. If a remote repository already exists, add it as `origin` and push.
3. If it does not exist, create it through GitHub web UI or after installing GitHub CLI, then push the local repository.

## Testing

Minimum verification before claiming the project is deployable:

- Unit tests for signal parsing, paper exchange, risk rejection, and runtime guardrails.
- Import smoke test for the original TradingAgents package.
- Docker build check.
- Paper-mode run with no API keys.
- Binance Testnet preflight when keys are available.

Live mode is not considered verified until Testnet execution and risk logs are reviewed.

## Non-Goals For The First Release

- Fully autonomous live trading without manual enablement.
- Reinforcement-learning agent controlling live position size.
- High-frequency trading or sub-second execution.
- Portfolio margin automation.
- Secret storage beyond `.env` and environment variables.
- Financial advice or guaranteed return claims.

## Acceptance Criteria

The deployment is complete when:

1. The repository exists locally with a clean Git history.
2. It is based on upstream TradingAgents and preserves upstream license information.
3. Paper mode runs without Binance credentials.
4. Testnet mode has a documented setup and runnable preflight.
5. Live mode is blocked by default and requires explicit configuration.
6. Risk checks are covered by tests.
7. Docker Compose can build the project.
8. README and Chinese deployment docs explain how to run paper, Testnet, and live modes safely.
9. The repository can be pushed to `shichaofeng40-droid/tradingagents-binance-ai` after the remote is created.

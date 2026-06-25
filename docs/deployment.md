# 部署说明

## 1. 本地模拟盘

```bash
cp .env.example .env
TRADING_MODE=paper LIVE_TRADING=false python -m ta_live.runtime.cli --symbol BTCUSDT --side HOLD
```

预期结果：生成 `run_reports/latest_run.json`，并且 `order` 为 `null`。

## 2. Docker 模拟盘

```bash
docker compose run --rm ta-paper
```

默认不会运行实盘。

## 3. Binance 测试网

配置 `.env`：

```dotenv
TRADING_MODE=testnet
LIVE_TRADING=false
BINANCE_TESTNET=true
BINANCE_API_KEY=
BINANCE_API_SECRET=
```

运行：

```bash
docker compose --profile testnet run --rm ta-testnet
```

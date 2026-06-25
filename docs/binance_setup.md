# Binance 设置

## 模拟盘

模拟盘不需要 Binance key。

## 测试网

使用 Binance Futures Testnet key，保持：

```dotenv
TRADING_MODE=testnet
LIVE_TRADING=false
BINANCE_TESTNET=true
```

## 实盘

实盘必须显式设置：

```dotenv
TRADING_MODE=live
LIVE_TRADING=true
BINANCE_TESTNET=false
```

在没有完成测试网验证和风控日志审查之前，不要开启实盘。

# WorkBuddy 与 Open Claw 使用指南

适用目录：解压后的 `ETF-crewAI-dist`

## 1. 首次初始化

```bash
tar -xzf ETF-crewAI-latest-fixed.tar.gz
cd ETF-crewAI-dist

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
```

编辑 `.env`，至少填写一个模型供应商的 API key。只使用 ETF 策略、持仓、风控、日报 dry-run 时，可以先不填 LLM key；生成 AI 研报时必须填写。

## 2. 本地直接运行

启动后端：

```bash
cd ETF-crewAI-dist
./start_backend.sh
```

验证：

```bash
curl http://localhost:8000/api/health
```

启动 Next.js 前端：

```bash
cd ETF-crewAI-dist
NEXT_PUBLIC_API_URL=http://localhost:8000 ./start_frontend.sh
```

访问：

```text
http://localhost:3000
```

启动 Streamlit 备用看板：

```bash
cd ETF-crewAI-dist
./start_streamlit.sh
```

如果 8501 端口被占用：

```bash
PORT=8502 ./start_streamlit.sh
```

运行 A 股日报 dry-run：

```bash
cd ETF-crewAI-dist
./run_daily_analysis.sh --dry-run
```

指定日期补跑：

```bash
./run_daily_analysis.sh --dry-run --date 2026-05-05
```

## 3. Next.js 页面使用顺序

建议按这个顺序使用：

1. 打开首页，确认后端在线。
2. 进入“信号推导”，输入 PMI、美债/中债收益率、南向资金、相对强弱和否决权状态。
3. 查看每只 ETF 的推导信号，重点检查是否触发禁买、减仓、锁仓或协同进攻。
4. 进入“交易执行”，只记录与信号一致且未触发风控的操作。
5. 进入“持仓管理”，检查 ETF 权重和偏离。
6. 进入“风控熔断”，确认 IOPV、科技股崩盘、强刺激政策、单日/单周涨跌幅和组合回撤。
7. 进入“业绩归因”，做交易和推荐复盘。
8. 进入“阈值速查”，核对所有策略规则。

## 4. WorkBuddy 配置建议

WorkBuddy 任务的工作目录必须设置为 `ETF-crewAI-dist`。

每日 A 股分析任务：

```bash
./run_daily_analysis.sh --dry-run
```

确认输出稳定后，如需要让脚本执行 Git 提交/推送，可去掉 `--dry-run`，但前提是该目录已经初始化 Git 远程仓库并具备推送权限。

ETF 信号推导任务示例：

```bash
curl -s -X POST http://localhost:8000/api/signals \
  -H 'Content-Type: application/json' \
  -d '{
    "us_10y_yield": 4.5,
    "cn_10y_yield": 1.9,
    "pmi_last": 50.2,
    "pmi_prev": 50.0,
    "southbound": "净流入",
    "relative_strength": "强势",
    "iopv_warning": false,
    "tech_crash": false,
    "strong_stimulus": false
  }'
```

如果 WorkBuddy 需要生成 AI 研报，先确保后端运行，再调用 `/api/analyze`；该路径依赖 `.env` 中的 LLM key。

## 5. Open Claw 使用建议

在 Open Claw 中打开项目根目录 `ETF-crewAI-dist`，建议开启三个终端：

终端 1：

```bash
./start_backend.sh
```

终端 2：

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000 ./start_frontend.sh
```

终端 3：

```bash
./run_daily_analysis.sh --dry-run
```

常用检查命令：

```bash
python -m compileall -q agents backend compat config crews data etf_dashboard monitoring pipelines tasks tools utils main.py stock-analysis-docs/daily_analysis.py
python -m pytest -q tests etf_dashboard/tests
curl http://localhost:8000/api/health
```

Open Claw 调试提示：
- 修改策略规则优先改 `etf_dashboard/config/*.yaml`。
- 修改 API 优先看 `backend/api/routes/`。
- 修改 Next.js 页面优先看 `frontend/src/app/`。
- 修改旧 Streamlit 看板优先看 `etf_dashboard/pages/`。
- 不要把 `.env`、`.venv`、`node_modules`、`.next`、SQLite 数据库打进分发包。

## 6. 关键注意事项

- 本系统提供投研辅助，不构成投资建议。
- 交易页记录的是本地交易流水，不会连接券商柜台，不会真实下单。
- IOPV 溢价 > 0.5% 是全标的硬禁买条件。
- 宏观指标输入错误会直接影响信号，应在盘前由人工复核。
- AKShare 数据可能受网络和源站影响，自动化任务应保留失败重试与人工检查。
- AI 研报必须人工审查事实、数据来源和结论强度。


# AI Company Simulation Game

一个基于 Flask 的 AI 公司经营模拟小游戏。

你扮演 CEO，在 10 轮内把公司估值提升到 ¥10,000,000。每一轮你输入自然语言决策，LLM 通过 Function Calling 自动选择并执行动作（招聘、开发、融资或待命）。

## 功能亮点

- 自然语言决策：输入你的经营策略，不需要手动点功能按钮
- Function Calling：模型根据当前状态自动选择动作函数
- 多角色反馈：CTO / CFO / HR 每轮给出报告，并支持对话
- 持续收入机制：产品进度和团队规模会带来每轮收入与估值增长
- 回合制经营：每轮结算收入、工资、估值，10 轮内冲刺目标

## 项目结构

- `game_server.py`：后端主程序，包含游戏状态、规则、API、LLM 调用
- `templates/game.html`：网页结构
- `static/game.js`：前端交互逻辑
- `static/game.css`：样式文件
- `ai_company_simulator.py`：命令行版本（可选）

## 环境要求

- Python 3.9+
- Flask
- 可用的 SiliconFlow API Key

## 安装依赖

```bash
pip install -r requirements.txt
```

## 启动方式

1. 配置环境变量（推荐）：

```bash
export SILICONFLOW_API_KEY="your_api_key"
export SILICONFLOW_MODEL="Qwen/Qwen2.5-72B-Instruct"
```

2. 启动服务：

```bash
python game_server.py
```

3. 浏览器访问：

- http://127.0.0.1:8001/game

## 游戏规则（简版）

- 初始资金：¥100,000
- 初始工程师：2
- 目标估值：¥10,000,000
- 最大回合：10

每轮流程：

1. 进入新回合，查看 CTO/CFO/HR 报告
2. 输入自然语言决策
3. LLM 选择函数并执行
4. 结算持续收入与工资
5. 检查胜负

失败条件：

- 资金 <= 0
- 回合达到 10 仍未达成目标估值

## Function Calling 说明

LLM 可调用的函数工具：

- `hire_engineer`：招聘工程师
- `develop_feature`：推进产品开发
- `raise_funding`：融资并提高估值
- `idle`：本轮不操作

后端接口：

- `POST /api/game/decide`：接收自然语言决策，调用 LLM 并执行动作

## 持续收入机制

为了让游戏在 10 轮内更可达成，加入了持续收入逻辑：

- 当产品进度达到一定阈值后，每轮产生持续收入
- 持续收入会增加现金流
- 持续收入按倍率转化为估值增长
- 产品完成后的商业化能力更强，估值增长倍率更高

## 常见问题

### 1) 页面无法访问

请确认访问的是 8001 端口：

- http://127.0.0.1:8001/game

### 2) 决策提交后报错

通常是 API Key 或模型调用问题：

- 确认 `SILICONFLOW_API_KEY` 已配置
- 查看服务端日志中的 API 返回信息

### 3) 端口冲突

如果 8001 被占用，可在 `game_server.py` 修改端口后重启。

## License

仅用于学习与课程项目演示。

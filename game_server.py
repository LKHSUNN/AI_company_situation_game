import json
import os
import http.client
import uuid
from flask import Flask, jsonify, render_template, request, session

"""
AI Company Simulator - Web Server
基于 Flask 的网页版本，提供游戏 API 和实时状态管理
"""

# ==================== 游戏核心引擎（同 ai_company_simulator.py) ====================


class CompanyState:
    """公司状态管理类"""

    def __init__(self):
        self.money = 100000
        self.engineers = 2
        self.progress = 0
        self.valuation = 1000000
        self.round = 0
        self.recurring_revenue = 0
        self.total_revenue = 0
        self.history = []

    def to_dict(self):
        """转换为字典用于 JSON 序列化"""
        return {
            "money": self.money,
            "engineers": self.engineers,
            "progress": self.progress,
            "valuation": self.valuation,
            "round": self.round,
            "recurring_revenue": self.recurring_revenue,
            "total_revenue": self.total_revenue,
            "history": self.history,
        }

    def from_dict(self, data):
        """从字典恢复状态"""
        self.money = data.get("money", 100000)
        self.engineers = data.get("engineers", 2)
        self.progress = data.get("progress", 0)
        self.valuation = data.get("valuation", 1000000)
        self.round = data.get("round", 0)
        self.recurring_revenue = data.get("recurring_revenue", 0)
        self.total_revenue = data.get("total_revenue", 0)
        self.history = data.get("history", [])

    def copy(self):
        new_state = CompanyState()
        new_state.from_dict(self.to_dict())
        return new_state

    def check_win(self):
        return self.valuation >= 10000000

    def check_lose(self):
        return self.money <= 0 or self.round >= 10

    def deduct_salary(self):
        salary_cost = self.engineers * 5000
        self.money -= salary_cost
        return salary_cost

    def update_progress(self):
        if self.progress >= 100 and self.progress < 100 + 10:
            self.valuation += 500000
            self.progress = 100

    def calculate_recurring_revenue(self):
        """计算每轮持续收入：进度越高、团队越强，收入越高。"""
        if self.progress < 30:
            return 0

        progress_factor = int(self.progress * 1200)
        team_factor = self.engineers * 5000
        product_bonus = 80000 if self.progress >= 100 else 0
        return progress_factor + team_factor + product_bonus

    def apply_recurring_revenue(self):
        """入账持续收入，并让收入按倍数反映到估值增长。"""
        revenue = self.calculate_recurring_revenue()
        self.recurring_revenue = revenue
        self.total_revenue += revenue
        self.money += revenue

        # 产品未完成时估值放大较低；完成后商业化能力更强。
        valuation_multiplier = 3 if self.progress < 100 else 6
        valuation_gain = revenue * valuation_multiplier
        self.valuation += valuation_gain
        return revenue, valuation_gain


# ==================== 函数调用系统 ====================


def hire_engineer(state):
    if state.money < 20000:
        return False, "💔 资金不足，无法招聘"

    state.money -= 20000
    state.engineers += 1
    msg = f"✅ 成功招聘 1 名工程师！现在有 {state.engineers} 人"
    state.history.append(f"Round {state.round}: 招聘工程师 (-¥20000)")
    return True, msg


def develop_feature(state):
    if state.money < 10000:
        return False, "💔 资金不足，无法开发"

    if state.engineers == 0:
        return False, "💔 没有工程师，无法开发"

    state.money -= 10000
    growth = 10 * state.engineers
    state.progress += growth

    if state.progress > 100:
        state.progress = 100

    msg = f"✅ 开发完成！产品进度增加 {growth}%，现在进度 {state.progress}%"
    state.history.append(f"Round {state.round}: 开发功能 (-¥10000, +{growth}%进度)")

    if state.progress == 100 and state.valuation < 10000000:
        state.valuation += 500000
        msg += f"\n🎉 产品已完成！估值增加 ¥500000，现在估值 ¥{state.valuation:,}"

    return True, msg


def raise_funding(state):
    state.money += 50000
    state.valuation += 100000
    msg = f"✅ 融资成功！获得 ¥50000，估值增加到 ¥{state.valuation:,}"
    state.history.append(f"Round {state.round}: 融资 (+¥50000, +¥100000估值)")
    return True, msg


FUNCTION_MAP = {
    "hire_engineer": hire_engineer,
    "develop_feature": develop_feature,
    "raise_funding": raise_funding,
}

# ==================== LLM Function Calling ====================

# 定义可供 LLM 调用的函数工具
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "hire_engineer",
            "description": "招聘一名工程师。消耗 ¥20000，增加 1 名工程师。可以加快后续的产品开发速度。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "develop_feature",
            "description": "开发产品功能。消耗 ¥10000 和部分工程师的时间，增加产品进度。进度增量 = 10 * 工程师数。当进度达到 100% 时获得 ¥500000 的估值增长。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "raise_funding",
            "description": "进行融资。获得 ¥50000 现金和 ¥100000 的估值增长。这是快速增加公司估值的有效方式。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "idle",
            "description": "本轮不采取任何行动，只支付工资和观察市场。有时候休息和观察也很重要。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def call_llm_with_function_calling(user_input, state, history=None):
    """
    调用 LLM 进行决策，通过 function calling 让 LLM 选择要执行的动作
    返回 (action_name, explanation)
    """
    if not API_KEY:
        return None, "API_KEY未配置"

    state_summary = (
        f"公司资金：¥{state.money:,}；"
        f"工程师数：{state.engineers} 人；"
        f"产品进度：{state.progress}%；"
        f"持续收入：¥{state.recurring_revenue:,}/轮；"
        f"累计收入：¥{state.total_revenue:,}；"
        f"公司估值：¥{state.valuation:,}；"
        f"当前轮数：{state.round}/10；"
        f"目标估值：¥10,000,000"
    )

    system_prompt = (
        "你是一个AI公司管理顾问。根据用户的指令和公司当前状态，"
        "决定采取以下四种行动中的哪一种：\n"
        "1. 招聘工程师 - 需要有充足资金，长期投资\n"
        "2. 开发功能 - 需要有工程师，直接增加产品完成度\n"
        "3. 进行融资 - 快速增加估值但不改变产品\n"
        "4. 待命 - 不采取行动\n"
        "请根据用户的指令和目标（在10轮内达到¥10M估值）做出最优决策。"
    )

    messages = [
        {
            "role": "system",
            "content": f"{system_prompt}\n\n当前公司状态：{state_summary}"
        },
        {
            "role": "user",
            "content": user_input
        }
    ]

    try:
        conn = http.client.HTTPSConnection("api.siliconflow.cn")
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": 0.7,
        }
        conn.request("POST", "/v1/chat/completions", json.dumps(payload), headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8")
        result = json.loads(raw)

        choices = result.get("choices") or []
        if not choices:
            return None, "LLM未返回有效响应"
        
        message = choices[0].get("message", {})
        tool_calls = message.get("tool_calls")
        
        if tool_calls and len(tool_calls) > 0:
            tool_call = tool_calls[0]
            action_name = tool_call.get("function", {}).get("name")
            explanation = message.get("content", "")
            return action_name, explanation
        else:
            return None, "LLM未选择任何行动"
    
    except Exception as e:
        return None, f"API调用失败: {str(e)}"


# ==================== 角色对话系统 ====================


def cto_report(state):
    if state.engineers == 0:
        return "🤖 CTO：我们没有工程师了！无法继续开发，急需补充人手！"
    elif state.progress < 20:
        return f"🤖 CTO：目前有 {state.engineers} 人，进度才 {state.progress}%，我们需要加班或扩招才能追上计划。"
    elif state.progress < 50:
        return f"🤖 CTO：进度达到 {state.progress}%，{state.engineers} 人的团队表现不错。继续保持稳定开发步伐。"
    elif state.progress < 100:
        return f"🤖 CTO：冲刺阶段！进度 {state.progress}%，再投入一点资源就能完成产品了！"
    else:
        return f"🤖 CTO：产品已完成（进度 100%），我们可以开始推向市场或进行下一轮开发！"


def cfo_report(state):
    runways = state.money // (state.engineers * 5000 + 10000) if state.engineers > 0 else 0
    if state.recurring_revenue > 0:
        return (
            f"💰 CFO：本轮持续收入 ¥{state.recurring_revenue:,}，"
            f"累计收入 ¥{state.total_revenue:,}。"
            f"现金流明显改善，当前资金 ¥{state.money:,}。"
        )
    if state.money < 50000:
        return f"💰 CFO：警告！资金只剩 ¥{state.money:,}，还能支撑 {runways} 轮。建议立即融资！"
    elif state.money < 100000:
        return f"💰 CFO：资金 ¥{state.money:,}，还能运行 {runways} 轮。建议谨慎消费。"
    else:
        return f"💰 CFO：资金充足 ¥{state.money:,}，可支撑 {runways} 轮运营。财务状况良好。"


def hr_report(state):
    if state.engineers < 3:
        return f"👥 HR：现在只有 {state.engineers} 名工程师，根据团队计划，我们应该扩招到 5-8 人。"
    elif state.engineers < 5:
        return f"👥 HR：现有 {state.engineers} 人，已接近初步规模。如需加速开发，可继续招聘。"
    else:
        return f"👥 HR：团队已达 {state.engineers} 人规模，招聘效率降低。建议先优化现有团队。"


# ==================== Flask 应用 ====================

API_KEY = "xxxxxxx"
MODEL_NAME = os.getenv("SILICONFLOW_MODEL", "Qwen/Qwen2.5-72B-Instruct")

# 获取当前脚本所在目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
    static_url_path="/static"
)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "game-secret-key")

# 游戏存储：session_id -> CompanyState
GAME_STORE = {}


def get_session_id():
    sid = session.get("game_sid")
    if not sid:
        sid = str(uuid.uuid4())
        session["game_sid"] = sid
    return sid


def get_game_state():
    sid = get_session_id()
    if sid not in GAME_STORE:
        GAME_STORE[sid] = CompanyState()
    return GAME_STORE[sid]


@app.route("/")
def index():
    """根路由重定向到游戏"""
    from flask import redirect
    return redirect("/game")


@app.route("/game")
def game_index():
    """游戏主页"""
    return render_template("game.html")


@app.route("/api/game/state", methods=["GET"])
def get_state():
    """获取当前游戏状态"""
    state = get_game_state()
    return jsonify(state.to_dict())


@app.route("/api/game/roll", methods=["POST"])
def roll_round():
    """执行一回合（获取角色报告）"""
    state = get_game_state()
    state.round += 1

    return jsonify(
        {
            "round": state.round,
            "state": state.to_dict(),
            "cto_report": cto_report(state),
            "cfo_report": cfo_report(state),
            "hr_report": hr_report(state),
        }
    )


@app.route("/api/game/decide", methods=["POST"])
def decide_action():
    """LLM 根据用户自然语言指令决定采取什么行动"""
    state = get_game_state()
    body = request.get_json(silent=True) or {}
    user_decision = body.get("decision", "").strip()

    if not user_decision:
        return jsonify({"error": "决策不能为空"}), 400

    # 调用 LLM 进行决策
    action_name, explanation = call_llm_with_function_calling(user_decision, state)

    if not action_name or action_name not in FUNCTION_MAP:
        return jsonify({
            "error": "LLM决策失败",
            "explanation": explanation
        }), 400

    # 执行选定的函数
    func = FUNCTION_MAP[action_name]
    if action_name == "idle":
        success, msg = True, "✓ 公司决定本轮观察市场，不采取行动"
    else:
        success, msg = func(state)

    return jsonify({
        "success": success,
        "action": action_name,
        "explanation": explanation,
        "message": msg,
        "state": state.to_dict(),
    })


@app.route("/api/game/action", methods=["POST"])
def perform_action():
    """执行玩家行动（保留以兼容旧版本）"""
    state = get_game_state()
    body = request.get_json(silent=True) or {}
    action = body.get("action", "")

    if action == "hire":
        success, msg = hire_engineer(state)
    elif action == "develop":
        success, msg = develop_feature(state)
    elif action == "funding":
        success, msg = raise_funding(state)
    elif action == "idle":
        success, msg = True, "✓ CEO 决定本轮什么都不做"
    else:
        return jsonify({"error": "Unknown action"}), 400

    return jsonify(
        {
            "success": success,
            "message": msg,
            "state": state.to_dict(),
        }
    )


@app.route("/api/game/end-round", methods=["POST"])
def end_round():
    """回合结束，扣除工资并检查胜负"""
    state = get_game_state()

    recurring_cash, recurring_valuation = state.apply_recurring_revenue()
    salary = state.deduct_salary()
    net_cash = recurring_cash - salary
    state.update_progress()

    status = "continue"
    if state.check_win():
        status = "win"
    elif state.check_lose():
        if state.money <= 0:
            status = "lose_money"
        else:
            status = "lose_round"

    return jsonify(
        {
            "status": status,
            "salary": salary,
            "recurring_cash": recurring_cash,
            "recurring_valuation": recurring_valuation,
            "net_cash": net_cash,
            "state": state.to_dict(),
            "message": (
                f"持续收入 +¥{recurring_cash:,}，工资支出 -¥{salary:,}，"
                f"净现金变化 {'+' if net_cash >= 0 else ''}¥{net_cash:,}；"
                f"收入带动估值 +¥{recurring_valuation:,}。"
            ),
        }
    )


@app.route("/api/game/reset", methods=["POST"])
def reset_game():
    """重置游戏"""
    sid = get_session_id()
    GAME_STORE[sid] = CompanyState()
    return jsonify({"ok": True})


@app.route("/api/game/talk-to-role", methods=["POST"])
def talk_to_role():
    """和某个角色对话"""
    state = get_game_state()
    body = request.get_json(silent=True) or {}
    role = body.get("role", "").lower()
    question = body.get("question", "").strip()

    if not role or not question:
        return jsonify({"error": "role 和 question 不能为空"}), 400

    if role == "cto":
        response = get_cto_advice(state, question)
    elif role == "cfo":
        response = get_cfo_advice(state, question)
    elif role == "hr":
        response = get_hr_advice(state, question)
    else:
        return jsonify({"error": "未知角色"}), 400

    return jsonify({"role": role, "question": question, "response": response})


def call_role_model(role_name, role_goal, state, question):
    """调用大模型生成角色回复"""
    if not API_KEY:
        return None

    state_summary = (
        f"资金：{state.money}；"
        f"工程师：{state.engineers}；"
        f"产品进度：{state.progress}%；"
        f"持续收入：{state.recurring_revenue}；"
        f"累计收入：{state.total_revenue}；"
        f"公司估值：{state.valuation}；"
        f"当前轮数：{state.round}。"
    )

    messages = [
        {
            "role": "system",
            "content": (
                f"你是{role_name}。"
                f"你的职责是{role_goal}。"
                "请结合公司状态回答，中文输出，语气自然，80到140字。"
                "不要提到你是AI，不要输出编号，不要分点。"
            ),
        },
        {
            "role": "user",
            "content": f"公司状态：{state_summary}\n用户问题：{question}",
        },
    ]

    try:
        conn = http.client.HTTPSConnection("api.siliconflow.cn")
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "temperature": 0.7,
        }
        conn.request("POST", "/v1/chat/completions", json.dumps(payload), headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8")
        result = json.loads(raw)

        choices = result.get("choices") or []
        if not choices:
            return None
        return choices[0]["message"].get("content")
    except Exception:
        return None


def get_cto_advice(state, question):
    """CTO 给出建议"""
    ai_reply = call_role_model(
        "CTO（技术负责人）",
        "关注研发进度、工程师数量、技术路线，并给出技术决策建议",
        state,
        question,
    )
    if ai_reply:
        return ai_reply

    if "进度" in question or "开发" in question:
        if state.progress >= 100:
            return "🤖 CTO：产品已完成，现在应该考虑推向市场或进行下一代开发。"
        elif state.progress >= 70:
            return f"🤖 CTO：我们进度 {state.progress}% 了，再加把劲就能完成！建议继续投入开发。"
        else:
            return f"🤖 CTO：进度还有点慢（{state.progress}%），如果招更多工程师，开发速度会快，工程师越多，每次开发增长越多。"
    elif "招聘" in question or "工程师" in question:
        if state.engineers < 3:
            return f"🤖 CTO：现在只有 {state.engineers} 人，太少了。建议招到 5-8 人规模。"
        elif state.engineers < 8:
            return f"🤖 CTO：{state.engineers} 人团队规模不错，可根据需要继续扩招。"
        else:
            return f"🤖 CTO：已有 {state.engineers} 人，再招就有效率递减的风险了。不如先专注开发。"
    elif "融资" in question or "钱" in question:
        return f"🤖 CTO：融资增加的是估值而不是直接的技术能力，但确实能让我们有更多资金投入开发。现在资金 ¥{state.money:,}，融资会很有用吗？"
    else:
        return f"🤖 CTO：（思考中...）根据当前状态，我们的产品进度 {state.progress}%，有 {state.engineers} 人在加班。继续开发总没错！"


def get_cfo_advice(state, question):
    """CFO 给出建议"""
    ai_reply = call_role_model(
        "CFO（财务负责人）",
        "关注资金、成本、融资和预算，并给出财务决策建议",
        state,
        question,
    )
    if ai_reply:
        return ai_reply

    runway = state.money // (state.engineers * 5000 + 10000) if state.engineers > 0 else 0
    if "融资" in question:
        if state.money < 50000:
            return f"💰 CFO：资金紧张（¥{state.money:,}），融资很必要！"
        elif state.money < 150000:
            return f"💰 CFO：资金还可以（¥{state.money:,}），但融资也不错，增加估值。"
        else:
            return f"💰 CFO：资金充足（¥{state.money:,}），暂时不急融资，专注开发吧。"
    elif "花钱" in question or "成本" in question:
        if state.engineers > 8:
            return f"💰 CFO：工程师 {state.engineers} 人，每轮工资 ¥{state.engineers * 5000:,}，成本很高了，要考虑效率。"
        else:
            return f"💰 CFO：成本可控，每轮 ¥{state.engineers * 5000:,} 的工资，还能支撑 {runway} 轮。"
    elif "预算" in question or "还能" in question:
        return f"💰 CFO：按目前消费，还能支撑约 {runway} 轮。如果开发或招聘，要加快融资步伐。"
    else:
        return f"💰 CFO：我现在看到的是资金 ¥{state.money:,}，估值 ¥{state.valuation:,}。目标是 ¥10,000,000，距离还很远。融资是加速路径。"


def get_hr_advice(state, question):
    """HR 给出建议"""
    ai_reply = call_role_model(
        "HR（人力负责人）",
        "关注招聘、团队规模、人力配置，并给出招聘建议",
        state,
        question,
    )
    if ai_reply:
        return ai_reply

    if "招聘" in question:
        if state.engineers < 3:
            return f"👥 HR：现在只有 {state.engineers} 人，强烈建议招聘！招到 5-8 人是初创标配。"
        elif state.engineers < 8:
            return f"👥 HR：{state.engineers} 人还不错，还可以招 2-3 人，但也要看财务状况。"
        else:
            return f"👥 HR：{state.engineers} 人已经是中等规模，再招人之前要优化协作流程。"
    elif "团队" in question or "人" in question:
        return f"👥 HR：现有 {state.engineers} 人。更多工程师 = 更快开发，但也要看融资和预算。"
    elif "融资" in question:
        return f"👥 HR：融资能增加招聘预算。现在有 {state.engineers} 人，融资后可能招到更多人。"
    else:
        return f"👥 HR：我觉得招聘很关键。更多人 → 更快开发 → 更快完成产品 → 更高估值。"


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8001)

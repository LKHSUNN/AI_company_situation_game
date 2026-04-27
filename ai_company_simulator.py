"""
Mini AI Company Simulator
玩家作为 CEO 经营 AI 公司，通过管理资金、招聘、开发等决策推动公司发展
"""

import os
import sys


class CompanyState:
    """公司状态管理类"""

    def __init__(self):
        self.money = 100000  # 资金
        self.engineers = 2  # 工程师数量
        self.progress = 0  # 产品进度 (0-100)
        self.valuation = 1000000  # 公司估值
        self.round = 0  # 当前轮数
        self.history = []  # 决策历史

    def display_state(self):
        """显示公司状态"""
        print("\n" + "=" * 60)
        print(f"【第 {self.round} 轮】AI Company Simulator")
        print("=" * 60)
        print(f"💰 资金：¥{self.money:,}")
        print(f"👨‍💻 工程师：{self.engineers} 人")
        print(f"📊 产品进度：{self.progress}%")
        print(f"📈 公司估值：¥{self.valuation:,}")
        print("=" * 60)

    def copy(self):
        """深拷贝当前状态"""
        new_state = CompanyState()
        new_state.money = self.money
        new_state.engineers = self.engineers
        new_state.progress = self.progress
        new_state.valuation = self.valuation
        new_state.round = self.round
        new_state.history = self.history.copy()
        return new_state

    def check_win(self):
        """检查是否赢得游戏"""
        return self.valuation >= 10000000

    def check_lose(self):
        """检查是否失败"""
        return self.money <= 0 or self.round >= 10

    def deduct_salary(self):
        """扣除工资成本"""
        salary_cost = self.engineers * 5000
        self.money -= salary_cost
        return salary_cost

    def update_progress(self):
        """更新产品进度达成时的估值增长"""
        if self.progress >= 100 and self.progress < 100 + 10:
            self.valuation += 500000
            self.progress = 100


# ==================== 函数调用系统 ====================


def hire_engineer(state):
    """招聘工程师"""
    if state.money < 20000:
        return False, "💔 资金不足，无法招聘"

    state.money -= 20000
    state.engineers += 1
    msg = f"✅ 成功招聘 1 名工程师！现在有 {state.engineers} 人"
    state.history.append(f"Round {state.round}: 招聘工程师 (-¥20000)")
    return True, msg


def develop_feature(state):
    """开发新功能"""
    if state.money < 10000:
        return False, "💔 资金不足，无法开发"

    if state.engineers == 0:
        return False, "💔 没有工程师，无法开发"

    state.money -= 10000
    growth = 10 * state.engineers
    state.progress += growth

    # 进度不超过 100
    if state.progress > 100:
        state.progress = 100

    msg = f"✅ 开发完成！产品进度增加 {growth}%，现在进度 {state.progress}%"
    state.history.append(f"Round {state.round}: 开发功能 (-¥10000, +{growth}%进度)")

    # 如果达到 100%，立即计算估值增长
    if state.progress == 100 and state.valuation < 10000000:
        state.valuation += 500000
        msg += f"\n🎉 产品已完成！估值增加 ¥500000，现在估值 ¥{state.valuation:,}"

    return True, msg


def raise_funding(state):
    """融资"""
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


# ==================== 角色对话系统 ====================


def cto_report(state):
    """CTO 研发进度报告"""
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
    """CFO 财务报告"""
    runways = state.money // (state.engineers * 5000 + 10000) if state.engineers > 0 else 0
    if state.money < 50000:
        return f"💰 CFO：警告！资金只剩 ¥{state.money:,}，还能支撑 {runways} 轮。建议立即融资！"
    elif state.money < 100000:
        return f"💰 CFO：资金 ¥{state.money:,}，还能运行 {runways} 轮。建议谨慎消费。"
    else:
        return f"💰 CFO：资金充足 ¥{state.money:,}，可支撑 {runways} 轮运营。财务状况良好。"


def hr_report(state):
    """HR 人力报告"""
    if state.engineers < 3:
        return f"👥 HR：现在只有 {state.engineers} 名工程师，根据团队计划，我们应该扩招到 5-8 人。"
    elif state.engineers < 5:
        return f"👥 HR：现有 {state.engineers} 人，已接近初步规模。如需加速开发，可继续招聘。"
    else:
        return f"👥 HR：团队已达 {state.engineers} 人规模，招聘效率降低。建议先优化现有团队。"


# ==================== 游戏主类 ====================


class Game:
    """游戏主类"""

    def __init__(self):
        self.state = CompanyState()
        self.actions = {
            1: ("招聘工程师", hire_engineer),
            2: ("开发功能", develop_feature),
            3: ("融资", raise_funding),
            4: ("什么都不做", None),
        }

    def print_actions(self):
        """打印可用行动"""
        print("\n【请选择下一步行动】")
        for key, (name, _) in self.actions.items():
            print(f"  {key} - {name}")

    def process_action(self, choice):
        """处理玩家选择"""
        if choice not in self.actions:
            return "❌ 无效选择，请重新输入"

        action_name, action_func = self.actions[choice]

        if choice == 4:
            return f"✓ CEO 决定本轮什么都不做"

        success, msg = action_func(self.state)
        return msg

    def end_round(self):
        """回合结束处理"""
        # 扣除工资
        salary = self.state.deduct_salary()

        # 检查进度达成
        self.state.update_progress()

        self.state.round += 1

        print(f"\n【回合结束】扣除工资 ¥{salary:,}")

        # 检查游戏状态
        if self.state.check_win():
            return "win"
        elif self.state.check_lose():
            if self.state.money <= 0:
                return "lose_money"
            else:
                return "lose_round"
        return "continue"

    def show_ending(self, status):
        """显示游戏结束画面"""
        print("\n" + "=" * 60)
        if status == "win":
            print("🎉 🎉 🎉 恭喜！CEO 完成使命！")
            print(f"公司估值成功突破 ¥10,000,000（实际：¥{self.state.valuation:,}）")
            print(f"用时 {self.state.round} 轮，资金剩余 ¥{self.state.money:,}")
        elif status == "lose_money":
            print("💥 游戏失败：资金耗尽！")
            print(f"在第 {self.state.round} 轮时公司破产")
            print(f"最终估值仅为 ¥{self.state.valuation:,}，目标：¥10,000,000")
        elif status == "lose_round":
            print("⏰ 游戏失败：10 轮已过，未完成目标！")
            print(f"最终估值：¥{self.state.valuation:,}（目标：¥10,000,000）")
            print(f"最终资金：¥{self.state.money:,}")
        print("=" * 60 + "\n")

    def run(self):
        """主游戏循环"""
        print("\n🚀 欢迎来到 Mini AI Company Simulator！")
        print("你是 CEO，需要在 10 轮内将公司估值提升到 ¥10,000,000")
        print("初始资金：¥100,000，初始工程师：2 人\n")

        while True:
            # 1. 显示状态
            self.state.display_state()

            # 2. 角色发言
            print("\n【角色发言】")
            print(cto_report(self.state))
            print(cfo_report(self.state))
            print(hr_report(self.state))

            # 3. 玩家选择
            self.print_actions()
            while True:
                try:
                    choice = int(input("\n请输入选择 (1-4): ").strip())
                    if 1 <= choice <= 4:
                        break
                    print("❌ 请输入 1-4 之间的数字")
                except ValueError:
                    print("❌ 请输入有效的数字")

            # 4. 处理选择
            result_msg = self.process_action(choice)
            print(result_msg)

            # 5. 回合结束
            status = self.end_round()

            if status != "continue":
                self.show_ending(status)
                break


# ==================== 主程序 ====================


def main():
    """主程序入口"""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()

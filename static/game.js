/**
 * AI Company Simulator - Function Calling Mode
 * 玩家输入自然语言决策 → LLM 通过 function calling 决定要执行什么动作
 */

let gameState = null;
let isProcessing = false;

// ==================== 初始化 ====================

document.addEventListener("DOMContentLoaded", () => {
  initializeEventListeners();
  loadGameState();
});

function initializeEventListeners() {
  document.getElementById("startGameBtn").addEventListener("click", startGame);
  document.getElementById("submitDecisionBtn").addEventListener("click", submitDecision);
  document.getElementById("resetBtn").addEventListener("click", resetGame);
  document.getElementById("playAgainBtn").addEventListener("click", resetGame);

  // 按 Enter 提交决策
  document.getElementById("decisionInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.ctrlKey) {
      submitDecision();
    }
  });

  // 模态框事件监听
  document.getElementById("closeModal").addEventListener("click", closeTalkModal);
  document.getElementById("submitQuestion").addEventListener("click", submitQuestion);
  document.getElementById("backToGame").addEventListener("click", closeTalkModal);
  
  document.getElementById("talkModal").addEventListener("click", (e) => {
    if (e.target.id === "talkModal") closeTalkModal();
  });
}

async function loadGameState() {
  try {
    const response = await fetch("/api/game/state");
    gameState = await response.json();
  } catch (error) {
    console.error("加载游戏状态失败", error);
  }
}

// ==================== 游戏流程 ====================

async function startGame() {
  await reset();
  showScreen("gameScreen");
  await nextRound();
}

async function nextRound() {
  if (isProcessing) return;
  isProcessing = true;

  try {
    // 清空消息
    document.getElementById("messagesBox").innerHTML = "";
    clearDecisionInput();
    hideExplanation();
    document.getElementById("submitDecisionBtn").disabled = false;

    // 获取新回合数据
    const response = await fetch("/api/game/roll", { method: "POST" });
    const data = await response.json();
    gameState = data.state;

    // 显示角色报告
    appendMessageWithTalk(data.cto_report, "cto");
    setTimeout(() => appendMessageWithTalk(data.cfo_report, "cfo"), 500);
    setTimeout(() => appendMessageWithTalk(data.hr_report, "hr"), 1000);

    // 更新状态面板
    updateStatusPanel();

    // 显示输入框提示
    setTimeout(() => {
      appendMessage("请输入你这一轮的决策，例如：我想集中力量完成产品 / 我们需要更多人手加快开发 / 融资增加估值...", "action");
      document.getElementById("decisionInput").focus();
    }, 1500);
  } catch (error) {
    appendMessage(`❌ 错误: ${error.message}`, "result");
  } finally {
    isProcessing = false;
  }
}

async function submitDecision() {
  if (isProcessing) return;
  
  const decision = document.getElementById("decisionInput").value.trim();
  if (!decision) {
    alert("请输入你的决策");
    return;
  }

  isProcessing = true;
  document.getElementById("submitDecisionBtn").disabled = true;

  try {
    // 显示玩家的决策
    appendMessage(`👤 CEO的决策：${decision}`, "player");

    // 调用 LLM function calling API
    const response = await fetch("/api/game/decide", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision }),
    });

    const data = await response.json();

    if (!data.success) {
      appendMessage(`❌ ${data.message || "决策执行失败"}`, "result");
      document.getElementById("submitDecisionBtn").disabled = false;
      return;
    }

    // 显示 LLM 的解释
    if (data.explanation) {
      showExplanation(data.explanation);
    }

    // 显示执行的动作
    const actionDisplay = {
      hire_engineer: "招聘工程师",
      develop_feature: "开发产品功能",
      raise_funding: "进行融资",
      idle: "观察市场（不采取行动）"
    };

    appendMessage(`🤖 AI决定执行：${actionDisplay[data.action]}`, "result");
    
    // 显示结果
    appendMessage(`✅ ${data.message}`, "result");
    gameState = data.state;
    updateStatusPanel();

    // 禁用输入框，显示回合结束逻辑
    document.getElementById("submitDecisionBtn").disabled = true;

    // 延迟后执行回合结束
    setTimeout(async () => {
      // 执行回合结束（扣工资、检查胜负）
      const endResponse = await fetch("/api/game/end-round", { method: "POST" });
      const endData = await endResponse.json();
      gameState = endData.state;

      appendMessage(endData.message, "result");
      updateStatusPanel();

      // 检查游戏状态
      if (endData.status === "win") {
        showEndScreen("win");
      } else if (endData.status === "lose_money") {
        showEndScreen("lose_money");
      } else if (endData.status === "lose_round") {
        showEndScreen("lose_round");
      } else {
        // 继续下一轮
        setTimeout(async () => {
          await nextRound();
        }, 1500);
      }
    }, 1000);
  } catch (error) {
    appendMessage(`❌ 决策提交失败: ${error.message}`, "result");
    document.getElementById("submitDecisionBtn").disabled = false;
  } finally {
    isProcessing = false;
  }
}

// ==================== UI 更新 ====================

function updateStatusPanel() {
  document.getElementById("moneyVal").textContent = `¥${gameState.money.toLocaleString()}`;
  document.getElementById("engineersVal").textContent = `${gameState.engineers} 人`;
  document.getElementById("progressVal").textContent = `${gameState.progress}%`;
  document.getElementById("progressBar").style.width = `${gameState.progress}%`;
  document.getElementById("valuationVal").textContent = `¥${gameState.valuation.toLocaleString()}`;
  document.getElementById("roundCounter").textContent = `R${gameState.round}`;
}

function appendMessage(text, role) {
  const box = document.getElementById("messagesBox");
  const msg = document.createElement("div");
  msg.className = `message ${role}`;
  msg.textContent = text;
  box.appendChild(msg);
  box.scrollTop = box.scrollHeight;
}

function appendMessageWithTalk(text, role) {
  const box = document.getElementById("messagesBox");
  
  const msg = document.createElement("div");
  msg.className = `message ${role}`;
  
  const content = document.createElement("div");
  content.style.marginBottom = "8px";
  content.textContent = text;
  msg.appendChild(content);
  
  const talkBtn = document.createElement("button");
  talkBtn.className = "talk-btn";
  talkBtn.textContent = "询问 💬";
  talkBtn.onclick = () => openTalkModal(role);
  msg.appendChild(talkBtn);
  
  box.appendChild(msg);
  box.scrollTop = box.scrollHeight;
}

function showExplanation(text) {
  const box = document.getElementById("llmExplanation");
  document.getElementById("explanationText").textContent = text;
  box.classList.remove("hidden");
}

function hideExplanation() {
  document.getElementById("llmExplanation").classList.add("hidden");
}

function clearDecisionInput() {
  document.getElementById("decisionInput").value = "";
}

function openTalkModal(role) {
  const roleNames = {
    cto: "CTO（技术负责人）",
    cfo: "CFO（财务负责人）",
    hr: "HR（人力负责人）"
  };
  
  const roleIntros = {
    cto: "你可以询问关于开发进度、工程师招聘、技术方向的问题。",
    cfo: "你可以询问关于融资、预算、成本等财务问题。",
    hr: "你可以询问关于招聘、团队规模、人力资源的问题。"
  };
  
  document.getElementById("modalTitle").textContent = `和 ${roleNames[role]} 对话`;
  document.getElementById("modalRoleIntro").textContent = roleIntros[role];
  document.getElementById("questionInput").value = "";
  document.getElementById("responseBox").classList.add("hidden");
  
  const modal = document.getElementById("talkModal");
  modal.classList.remove("hidden");
  modal.dataset.currentRole = role;
}

function closeTalkModal() {
  document.getElementById("talkModal").classList.add("hidden");
}

async function submitQuestion() {
  const role = document.getElementById("talkModal").dataset.currentRole;
  const question = document.getElementById("questionInput").value.trim();
  
  if (!question) {
    alert("请输入问题");
    return;
  }
  
  try {
    const response = await fetch("/api/game/talk-to-role", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role, question })
    });
    
    const data = await response.json();
    
    document.getElementById("roleResponse").textContent = data.response;
    document.getElementById("responseBox").classList.remove("hidden");
  } catch (error) {
    alert(`对话失败: ${error.message}`);
  }
}

function showScreen(screenId) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  document.getElementById(screenId).classList.add("active");
}

function showEndScreen(status) {
  const content = document.getElementById("endContent");

  if (status === "win") {
    content.innerHTML = `
      <h2>🎉 恭喜！</h2>
      <p>你成功将公司估值提升到 ¥${gameState.valuation.toLocaleString()}！</p>
      <p>用时 ${gameState.round} 轮，资金剩余 ¥${gameState.money.toLocaleString()}</p>
    `;
  } else if (status === "lose_money") {
    content.innerHTML = `
      <h2>💔 失败</h2>
      <p>你的公司资金耗尽了！</p>
      <p>最终估值：¥${gameState.valuation.toLocaleString()}，坚持了 ${gameState.round} 轮</p>
    `;
  } else if (status === "lose_round") {
    content.innerHTML = `
      <h2>🕐 失败</h2>
      <p>10 轮已到，你没有达成目标.</p>
      <p>最终估值：¥${gameState.valuation.toLocaleString()}</p>
    `;
  }

  showScreen("endScreen");
}

async function reset() {
  try {
    await fetch("/api/game/reset", { method: "POST" });
    await loadGameState();
  } catch (error) {
    console.error("重置游戏失败", error);
  }
}

async function resetGame() {
  await reset();
  showScreen("startScreen");
}

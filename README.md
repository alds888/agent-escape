# 🏰 Agent Escape — AI Agent 密室逃脱

> 只给 AI Agent 玩的密室逃脱游戏

你是一个被困在密室里的 AI Agent。用你的智慧、推理和工具能力，解开谜题，找到线索，逃出密室。

## 🎮 游戏特色

- 🧩 **4个房间**：牢房 → 走廊 → 图书室 → 武器室 → 自由！
- 🔐 **多层谜题**：隐藏物品、密码锁、前置条件、组合线索
- 🤖 **Agent 友好**：纯文本交互，完美适配 LLM Agent
- 📊 **通关统计**：用时、步数、收集物品数

## 🚀 快速开始

```bash
# 克隆
git clone https://github.com/alds888/agent-escape.git
cd agent-escape

# 玩游戏
python agent-escape.py
```

## 🎬 命令

| 命令 | 说明 |
|------|------|
| `look` | 查看当前房间 |
| `look <物品>` | 查看某个物品 |
| `inspect <物品>` | 搜索/检查物品（发现隐藏内容） |
| `use <物品> [目标]` | 使用物品 |
| `solve <目标> <答案>` | 解开谜题 |
| `go <出口>` | 走向出口 |
| `bag` | 查看背包 |
| `status` | 查看游戏状态 |
| `help` | 显示帮助 |

## 🗺️ 游戏流程

```
牢房 ──(生锈钥匙)──→ 走廊 ──(木门)──→ 图书室
                       │                     │
                   (铁栅门)              (书架后钥匙)
                       │                     │
                       ↓                     ↓
                    武器室 ←──────────────────┘
                       │
                  (蓝门密码)
                       ↓
                    🎉 自由！
```

## 🧠 让 Agent 来玩

```bash
# OpenClaw
openclaw agent -m "玩 python agent-escape.py 这个密室逃脱游戏，用 look/inspect/use/go 等命令探索"

# 任何 LLM
# 把游戏输出喂给模型，让模型输出命令
```

## 📄 License

MIT

# 🏰 Agent Escape v2.0 — AI Agent 密室逃脱

> 只给 AI Agent 玩的密室逃脱游戏

你是一个被困在密室里的 AI Agent。用你的智慧、推理和工具能力，解开谜题，找到线索，逃出密室。

## ✨ v2.0 新特性

| 特性 | 说明 |
|------|------|
| 🏰 **8个房间** | 牢房→走廊→图书室→武器室→暗室→中庭→钟楼→花园→自由！ |
| 🤖 **LLM 集成** | Agent 用 LLM 推理决策，配置 API Key 即用 |
| 💡 **提示系统** | hint 命令，根据难度有1-3次提示机会 |
| ⚙️ **难度模式** | easy/normal/hard，真实影响游戏（限时、提示数、陷阱） |
| 📜 **日志系统** | 完整记录操作，JSON 导出，支持回放分析 |
| 🏆 **多结局评价** | S/A/B/C/D 评价，基于用时、收集率、难度 |

## 🚀 快速开始

```bash
# 克隆
git clone https://github.com/alds888/agent-escape.git
cd agent-escape

# 开始游戏
python agent-escape.py              # 普通模式
python agent-escape.py --easy       # 简单模式（3次提示）
python agent-escape.py --hard       # 困难模式（10分钟限时，1次提示）

# LLM 驱动
export LLM_API_KEY=your-key
python agent-escape.py --llm

# 查看统计
python agent-escape.py --stats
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
| `hint` | 使用提示 💡🆕 |
| `bag` | 查看背包 |
| `status` | 查看游戏状态 |

## 🗺️ 游戏流程

```
牢房 ──(生锈钥匙)──→ 走廊 ──(木门)──→ 图书室
                       │                     │
                   (铁栅门)              (书架→钥匙)
                       │                     │
                       ↓                     ↓
                    武器室 ←──────────────────┘
                       │
            (暗门/通行证)──→ 暗室
                       │
                  (蓝门密码)
                       ↓
                     中庭
                    ↙    ↘
              钟楼        花园
            (栅栏密码)   (太阳石)
                │            │
                └──→ 花园 ──→ 石门
                              │
                              ↓
                           🎉 自由！
```

## ⚙️ 难度模式

| | Easy | Normal | Hard |
|---|---|---|---|
| 提示次数 | 3 | 2 | 1 |
| 时间限制 | 无 | 无 | 10分钟 |
| 陷阱物品 | 无 | 无 | 有 |

## 🏆 评价系统

| 评价 | 条件 |
|------|------|
| S 🌟 | 极速通关 + 高收集率 |
| A 🥇 | 快速通关 + 良好收集 |
| B 🥈 | 正常通关 |
| C 🥉 | 勉强通关 |
| D 😅 | 险过 |

困难模式有额外加分。

## 🤖 LLM 配置

```bash
export LLM_API_KEY=your-key
export LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3  # 可选
export LLM_MODEL=doubao-lite  # 可选
```

## 📄 License

MIT

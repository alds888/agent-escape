#!/usr/bin/env python3
"""
🎮 Agent密室逃脱 — 只给AI Agent玩的游戏

你是一个被困在密室里的AI Agent。用你的智慧、推理和工具能力，
解开谜题，找到线索，逃出密室。

用法:
  python agent-escape.py              # 开始游戏
  python agent-escape.py --rooms 5    # 5个房间
  python agent-escape.py --hard       # 困难模式

也可以让OpenClaw Agent来玩:
  openclaw agent -m "玩python agent-escape.py这个密室逃脱游戏，用look/inspect/use/go等命令探索"
"""

import os
import sys
import io
import json
import random
import time
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SAVE_DIR = Path(__file__).parent / "saves"

# ========== 房间定义 ==========

ROOMS = {
    "prison_cell": {
        "name": "牢房",
        "desc": "一间阴暗潮湿的牢房。四面石墙，铁门紧锁。\n角落里有一张破木桌，墙上有裂缝，地上有稻草。",
        "items": {
            "破木桌": "一张摇摇晃晃的木桌，桌腿松动了。桌上刻着奇怪的符号：◆△○",
            "裂缝": "墙上的裂缝里似乎塞着什么东西...",
            "稻草": "厚厚的稻草铺在地上，有一处似乎被翻动过",
        },
        "secrets": {
            "裂缝": {"found": "一把生锈的钥匙", "item_id": "rusty_key"},
            "稻草": {"found": "一张纸条，上面写着：'桌腿下有暗格'", "item_id": "note_under_table"},
            "破木桌": {"found": "桌腿可以拧开！里面有暗格", "item_id": "table_secret",
                       "requires": "note_under_table", "fail_msg": "你翻了翻桌子，没什么特别的...除非你知道该找哪里"},
        },
        "exits": {
            "铁门": {"to": "corridor", "requires": "rusty_key", "fail_msg": "铁门锁着，需要钥匙"},
        }
    },
    "corridor": {
        "name": "走廊",
        "desc": "一条昏暗的走廊。左边是一扇木门，右边是一扇铁栅门。\n墙上挂着一幅画，地上有脚印延伸到深处。\n尽头有一扇闪烁着蓝光的门。",
        "items": {
            "画": "一幅古老的油画，画的是星空。仔细看，星星的排列像某种密码...",
            "脚印": "泥泞的脚印，从铁栅门延伸过来，又折返回去",
            "蓝光门": "门上有一个数字面板，需要输入4位密码",
        },
        "secrets": {
            "画": {"found": "画后面有一个保险箱！需要3位密码", "item_id": "painting_safe"},
            "脚印": {"found": "脚印旁掉落了一枚硬币，上面刻着数字7", "item_id": "coin_7"},
        },
        "exits": {
            "木门": {"to": "library", "requires": None},
            "铁栅门": {"to": "armory", "requires": "armory_key", "fail_msg": "铁栅门锁着"},
            "蓝光门": {"to": "freedom", "requires": "blue_door_code", "fail_msg": "需要4位密码"},
        }
    },
    "library": {
        "name": "图书室",
        "desc": "一个满是书架的房间。空气中弥漫着旧书的味道。\n中间有一张阅读桌，桌上有一本打开的书。\n角落有一座老式座钟在滴答作响。",
        "items": {
            "书架": "密密麻麻的书架。有一本书脊上写着《密室逃脱指南》...",
            "打开的书": "翻开的书页上写着：'三角形=3，圆形=0，方形=4。记住这些数字。'",
            "座钟": "老式座钟，时针指向3，分针指向0。钟面上刻着：'时间就是答案'",
            "密室逃脱指南": "书中一页被折角了：'当你集齐所有数字，按照◆△○的顺序排列...'",
        },
        "secrets": {
            "书架": {"found": "书架后面有一把钥匙掉了出来！", "item_id": "armory_key"},
            "密室逃脱指南": {"found": "书中夹着一张纸条：'蓝门密码 = ◆△○□，□=4'", "item_id": "code_hint",
                          "requires": "painting_safe", "fail_msg": "你翻了翻书，这页暂时没什么特别的"},
        },
        "exits": {
            "木门": {"to": "corridor", "requires": None},
        }
    },
    "armory": {
        "name": "武器室",
        "desc": "一个挂满武器的房间。墙上整齐排列着剑、盾、弓。\n地上有一个沉重的铁箱。角落有一面铜镜。",
        "items": {
            "剑": "一排长剑，其中一把剑柄上刻着数字9",
            "铁箱": "沉重的铁箱，需要密码。箱面刻着：'画中之数'",
            "铜镜": "铜镜映出你的倒影...等等，镜中似乎写着一个数字？",
        },
        "secrets": {
            "剑": {"found": "剑柄上刻着数字9，这可能有用", "item_id": "sword_number"},
            "铜镜": {"found": "镜中反写着数字3！", "item_id": "mirror_number"},
            "铁箱": {"found": "铁箱打开了！里面是一张蓝门密码碎片", "item_id": "blue_door_code_part",
                    "puzzle": {"type": "number", "answer": "739", "hint": "画中保险箱密码 = 硬币数字 + 剑柄数字 + 镜中数字"}},
        },
        "exits": {
            "铁栅门": {"to": "corridor", "requires": None},
        }
    },
    "freedom": {
        "name": "自由！",
        "desc": "🎉🎊🆓\n\n你推开了蓝光门，阳光洒在你身上！\n你成功逃出了密室！\n\n恭喜你，勇敢的Agent！",
        "items": {},
        "secrets": {},
        "exits": {}
    },
}


class GameEngine:
    """密室逃脱游戏引擎"""
    
    def __init__(self, difficulty="normal", num_rooms=5):
        self.difficulty = difficulty
        self.inventory = []
        self.current_room = "prison_cell"
        self.discovered = []
        self.solved = []
        self.moves = 0
        self.start_time = time.time()
        self.game_log = []
        self.won = False
    
    def log(self, action, detail=""):
        self.game_log.append({
            "move": self.moves,
            "time": datetime.now().isoformat(),
            "action": action,
            "detail": detail,
        })
    
    def look(self, target=""):
        """查看当前房间或物品"""
        room = ROOMS[self.current_room]
        
        if not target:
            desc = f"\n📍 【{room['name']}】\n\n{room['desc']}\n"
            
            # 显示可查看的物品
            items = room.get("items", {})
            if items:
                desc += "\n👀 你可以查看的东西："
                for name in items:
                    found = name in self.discovered
                    marker = "✅" if found else "❓"
                    desc += f"\n  {marker} {name}"
            
            # 显示出口
            exits = room.get("exits", {})
            if exits:
                desc += "\n\n🚪 出口："
                for name, info in exits.items():
                    req = info.get("requires")
                    if req and req not in self.inventory:
                        desc += f"\n  🔒 {name}（需要某种东西）"
                    else:
                        desc += f"\n  🔓 {name}"
            
            return desc
        
        # 查看特定物品
        items = room.get("items", {})
        if target in items:
            return f"\n👀 {target}：{items[target]}\n"
        
        return f"\n❓ 这里没有 '{target}'\n"
    
    def inspect(self, target):
        """深入检查/搜索物品"""
        room = ROOMS[self.current_room]
        secrets = room.get("secrets", {})
        
        if target not in secrets:
            # 没有隐藏内容
            items = room.get("items", {})
            if target in items:
                return f"\n👀 你仔细检查了{target}，没有发现更多东西。\n"
            return f"\n❓ 这里没有 '{target}'\n"
        
        secret = secrets[target]
        
        # 检查前置条件
        requires = secret.get("requires")
        if requires and requires not in self.inventory:
            return f"\n🤔 {secret.get('fail_msg', '你检查了一下，似乎没什么特别的...')}\n"
        
        # 检查谜题
        puzzle = secret.get("puzzle")
        if puzzle and secret["item_id"] not in self.solved:
            return f"\n🔐 {puzzle.get('hint', '你需要解开谜题')}\n💡 提示：{puzzle.get('hint', '仔细想想')}\n"
        
        # 发现物品
        if secret["item_id"] not in self.discovered:
            self.discovered.append(secret["item_id"])
            self.inventory.append(secret["item_id"])
            self.log("inspect", f"Found {secret['item_id']} in {target}")
            return f"\n✨ 你在{target}中发现了：{secret['found']}！\n📦 已加入背包。\n"
        
        return f"\n📦 你已经找过了，没有更多东西。\n"
    
    def use(self, item, target=""):
        """使用物品"""
        if item not in self.inventory:
            return f"\n❓ 你没有 '{item}'\n"
        
        # 特殊组合逻辑
        combos = {
            ("rusty_key", "铁门"): "unlock_door",
            ("note_under_table", "破木桌"): "table_hint",
        }
        
        key = (item, target) if target else (item,)
        
        # 桌腿暗格
        if item == "note_under_table" and target == "破木桌":
            return self.inspect("破木桌")
        
        # 蓝门密码
        if item == "blue_door_code_part" and target == "蓝光门":
            self.inventory.append("blue_door_code")
            self.solved.append("blue_door_code_part")
            return f"\n🔓 密码碎片嵌入面板...蓝光门打开了！\n"
        
        return f"\n🤔 你试着使用了{item}，但好像没什么效果。\n"
    
    def solve(self, target, answer):
        """解开谜题"""
        room = ROOMS[self.current_room]
        secrets = room.get("secrets", {})
        
        for name, secret in secrets.items():
            if target == name or target in name:
                puzzle = secret.get("puzzle")
                if puzzle and str(answer) == str(puzzle["answer"]):
                    self.solved.append(secret["item_id"])
                    self.discovered.append(secret["item_id"])
                    self.inventory.append(secret["item_id"])
                    self.log("solve", f"Solved puzzle in {name}: {answer}")
                    return f"\n🎉 正确！{secret['found']}！\n📦 已加入背包。\n"
                elif puzzle:
                    return f"\n❌ 不对...再想想。提示：{puzzle.get('hint', '')}\n"
        
        return f"\n❓ 这里没有需要解的谜题。\n"
    
    def go(self, exit_name):
        """移动到另一个房间"""
        room = ROOMS[self.current_room]
        exits = room.get("exits", {})
        
        if exit_name not in exits:
            return f"\n❓ 这里没有 '{exit_name}' 这个出口\n"
        
        exit_info = exits[exit_name]
        requires = exit_info.get("requires")
        
        if requires and requires not in self.inventory:
            return f"\n🔒 {exit_info.get('fail_msg', '门锁着，打不开')}\n"
        
        # 特殊处理：蓝光门需要密码
        if exit_name == "蓝光门" and "blue_door_code" not in self.inventory:
            return f"\n🔒 需要输入4位密码\n"
        
        next_room = exit_info["to"]
        self.current_room = next_room
        self.moves += 1
        self.log("go", f"Moved to {next_room}")
        
        # 检查是否赢了
        if next_room == "freedom":
            self.won = True
            elapsed = time.time() - self.start_time
            return (f"\n🚪 你推开了{exit_name}...\n" +
                   self.look() +
                   f"\n📊 通关统计：\n" +
                   f"   🕐 用时：{elapsed:.0f}秒\n" +
                   f"   🦶 步数：{self.moves}\n" +
                   f"   🎒 收集物品：{len(self.inventory)}个\n")
        
        return f"\n🚪 你走进了{exit_name}...\n" + self.look()
    
    def inventory_check(self):
        """查看背包"""
        if not self.inventory:
            return "\n🎒 背包空空如也\n"
        
        msg = f"\n🎒 背包（{len(self.inventory)}件物品）：\n"
        for i, item in enumerate(self.inventory, 1):
            names = {
                "rusty_key": "🔑 生锈的钥匙",
                "note_under_table": "📝 纸条（桌腿下有暗格）",
                "table_secret": "💎 桌腿暗格中的神秘物品",
                "armory_key": "🔑 武器室钥匙",
                "coin_7": "🪙 硬币（数字7）",
                "sword_number": "⚔️ 剑柄数字9",
                "mirror_number": "🪞 镜中数字3",
                "painting_safe": "🔐 画后保险箱",
                "blue_door_code_part": "📋 蓝门密码碎片",
                "blue_door_code": "🔓 蓝门密码",
                "code_hint": "📝 密码提示：◆△○□",
            }
            msg += f"  {i}. {names.get(item, item)}\n"
        return msg
    
    def status(self):
        """游戏状态"""
        elapsed = time.time() - self.start_time
        room = ROOMS[self.current_room]
        return (f"\n📊 游戏状态\n"
                f"   📍 当前位置：{room['name']}\n"
                f"   🕐 已用时：{elapsed:.0f}秒\n"
                f"   🦶 步数：{self.moves}\n"
                f"   🎒 物品：{len(self.inventory)}件\n"
                f"   🔍 已发现：{len(self.discovered)}处\n")
    
    def help(self):
        """帮助"""
        return """
🎮 Agent密室逃脱 — 命令列表

  look          — 查看当前房间
  look <物品>   — 查看某个物品
  inspect <物品> — 搜索/检查物品（发现隐藏内容）
  use <物品>    — 使用物品
  use <物品> <目标> — 对目标使用物品
  solve <目标> <答案> — 解开谜题
  go <出口>     — 走向出口
  bag           — 查看背包
  status        — 查看游戏状态
  help          — 显示帮助

💡 提示：
  - 仔细搜索每个角落（inspect一切！）
  - 注意数字和符号的线索
  - 有些物品需要先找到线索才能发现
  - 密码需要从不同房间收集线索拼凑
"""


def play_interactive():
    """交互式游戏"""
    print("""
🎮 ═══════════════════════════════════
   Agent 密室逃脱
   只给AI Agent玩的游戏
   ═══════════════════════════════════

你在一个阴暗的牢房中醒来...
你不知道为什么在这里，但你知道——必须逃出去。

输入 help 查看命令列表。输入 look 开始探索。

""")
    
    game = GameEngine()
    print(game.look())
    
    while not game.won:
        try:
            cmd = input("🎬 > ").strip()
            if not cmd:
                continue
            
            parts = cmd.split()
            action = parts[0].lower()
            
            if action in ("look", "l", "看"):
                target = " ".join(parts[1:]) if len(parts) > 1 else ""
                print(game.look(target))
            
            elif action in ("inspect", "i", "搜索", "检查"):
                target = " ".join(parts[1:])
                if target:
                    print(game.inspect(target))
                else:
                    print("\n❓ 检查什么？输入 inspect <物品名>\n")
            
            elif action in ("use", "u", "使用"):
                if len(parts) >= 3:
                    item = parts[1]
                    target = " ".join(parts[2:])
                    print(game.use(item, target))
                elif len(parts) == 2:
                    print(game.use(parts[1]))
                else:
                    print("\n❓ 使用什么？输入 use <物品> [目标]\n")
            
            elif action in ("solve", "解"):
                if len(parts) >= 3:
                    target = parts[1]
                    answer = parts[2]
                    print(game.solve(target, answer))
                else:
                    print("\n❓ 输入 solve <目标> <答案>\n")
            
            elif action in ("go", "g", "走", "去"):
                target = " ".join(parts[1:])
                if target:
                    print(game.go(target))
                else:
                    print("\n❓ 去哪里？输入 go <出口名>\n")
            
            elif action in ("bag", "inventory", "背包", "包"):
                print(game.inventory_check())
            
            elif action in ("status", "状态"):
                print(game.status())
            
            elif action in ("help", "h", "帮助"):
                print(game.help())
            
            elif action in ("quit", "exit", "q", "退出"):
                print("\n👋 游戏结束\n")
                break
            
            else:
                print(f"\n❓ 未知命令：{cmd}，输入 help 查看帮助\n")
        
        except KeyboardInterrupt:
            print("\n\n👋 游戏结束")
            break
        except EOFError:
            break


if __name__ == "__main__":
    play_interactive()

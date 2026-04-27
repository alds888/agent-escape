#!/usr/bin/env python3
"""
🎮 Agent密室逃脱 v2.0 — 只给AI Agent玩的游戏

你是一个被困在密室里的AI Agent。用你的智慧、推理和工具能力，
解开谜题，找到线索，逃出密室。

v2.0 新特性:
  - 🏰 8个房间：牢房→走廊→图书室→武器室→暗室→钟楼→花园→自由
  - 🤖 LLM 集成：Agent 用 LLM 推理决策
  - 💡 提示系统：hint 命令，3次提示机会
  - ⚙️ 难度模式：easy/normal/hard，真实影响游戏
  - 📜 日志系统：完整记录，JSON 导出
  - 🏆 多结局：S/A/B/C 评价

用法:
  python agent-escape.py                    # 开始游戏(normal)
  python agent-escape.py --easy             # 简单模式
  python agent-escape.py --hard             # 困难模式
  python agent-escape.py --llm              # LLM 驱动
  python agent-escape.py --stats            # 查看统计
"""

import os
import sys
import io
import json
import hashlib
import random
import time
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SAVE_DIR = Path(__file__).parent / "saves"
DATA_DIR = Path(__file__).parent / "escape-data"
LOGS_DIR = DATA_DIR / "logs"
STATS_FILE = DATA_DIR / "stats.json"


# ========== LLM 客户端 ==========

class LLMClient:
    def __init__(self):
        self.base_url = os.environ.get("LLM_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
        self.api_key = os.environ.get("LLM_API_KEY", "")
        self.model = os.environ.get("LLM_MODEL", "doubao-lite")
        self._client = None

    @property
    def available(self):
        return bool(self.api_key)

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        return self._client

    def chat(self, system_prompt, user_prompt, temperature=0.7, max_tokens=300):
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temperature, max_tokens=max_tokens,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            return f"[LLM错误: {e}]"

    def get_action(self, room_desc, inventory, history):
        system = """你是密室逃脱玩家。根据当前场景和背包物品，决定下一步行动。
可用命令：look, inspect <物品>, use <物品> [目标], go <出口>, solve <目标> <答案>, hint
只输出一条命令，不要解释。"""
        user = f"当前房间：{room_desc}\n背包：{inventory or '空'}\n最近操作：{history[-5:] if history else '无'}\n\n下一步："
        return self.chat(system, user, temperature=0.5, max_tokens=100)


# ========== 房间定义 ==========

ROOMS = {
    "prison_cell": {
        "name": "牢房",
        "desc": "一间阴暗潮湿的牢房。四面石墙，铁门紧锁。\n角落里有一张破木桌，墙上有裂缝，地上有稻草。\n铁门上有一个生锈的锁孔。",
        "items": {
            "破木桌": "一张摇摇晃晃的木桌，桌腿松动了。桌上刻着奇怪的符号：◆△○",
            "裂缝": "墙上的裂缝里似乎塞着什么东西...",
            "稻草": "厚厚的稻草铺在地上，有一处似乎被翻动过",
            "铁门": "厚重的铁门，锁孔已经锈蚀。需要钥匙才能打开",
        },
        "secrets": {
            "裂缝": {"found": "一把生锈的钥匙", "item_id": "rusty_key"},
            "稻草": {"found": "一张纸条：'桌腿下有暗格'", "item_id": "note_under_table"},
            "破木桌": {"found": "桌腿可以拧开！里面有一枚刻着花纹的铜币", "item_id": "copper_coin",
                       "requires": "note_under_table", "fail_msg": "你翻了翻桌子，没什么特别的...除非你知道该找哪里"},
        },
        "exits": {"铁门": {"to": "corridor", "requires": "rusty_key", "fail_msg": "铁门锁着，需要钥匙"}},
    },
    "corridor": {
        "name": "走廊",
        "desc": "一条昏暗的走廊。左边是一扇木门，右边是一扇铁栅门。\n墙上挂着一幅画，地上有脚印延伸到深处。\n尽头有一扇闪烁着蓝光的门。角落有一扇不起眼的暗门。",
        "items": {
            "画": "一幅古老的油画，画的是星空。仔细看，星星的排列像某种密码...",
            "脚印": "泥泞的脚印，从铁栅门延伸过来，又折返回去",
            "蓝光门": "门上有一个数字面板，需要输入4位密码",
            "木门": "普通的木门，没有锁",
            "暗门": "一扇被遮掩的暗门，上面有一个卡槽",
        },
        "secrets": {
            "画": {"found": "画后面有一个保险箱！需要3位密码", "item_id": "painting_safe"},
            "脚印": {"found": "脚印旁掉落了一枚硬币，上面刻着数字7", "item_id": "coin_7"},
        },
        "exits": {
            "木门": {"to": "library", "requires": None},
            "铁栅门": {"to": "armory", "requires": "armory_key", "fail_msg": "铁栅门锁着"},
            "蓝光门": {"to": "freedom_lobby", "requires": "blue_door_code", "fail_msg": "需要4位密码"},
            "暗门": {"to": "dark_room", "requires": "dark_room_pass", "fail_msg": "暗门需要通行证"},
        }
    },
    "library": {
        "name": "图书室",
        "desc": "一个满是书架的房间。空气中弥漫着旧书的味道。\n中间有一张阅读桌，桌上有一本打开的书。\n角落有一座老式座钟在滴答作响。\n地上有一块松动的地砖。",
        "items": {
            "书架": "密密麻麻的书架。有一本书脊上写着《密室逃脱指南》...",
            "打开的书": "翻开的书页上写着：'三角形=3，圆形=0，方形=4。记住这些数字。'",
            "座钟": "老式座钟，时针指向3，分针指向0。钟面上刻着：'时间就是答案'",
            "密室逃脱指南": "书中一页被折角了：'当你集齐所有数字，按照◆△○的顺序排列...'",
            "地砖": "一块地砖比周围的略高，似乎可以掀开",
        },
        "secrets": {
            "书架": {"found": "书架后面有一把钥匙掉了出来！", "item_id": "armory_key"},
            "密室逃脱指南": {"found": "书中夹着一张纸条：'蓝门密码 = ◆△○□，□=4'", "item_id": "code_hint",
                          "requires": "painting_safe", "fail_msg": "你翻了翻书，这页暂时没什么特别的"},
            "地砖": {"found": "地砖下藏着一张暗室通行证！", "item_id": "dark_room_pass"},
        },
        "exits": {"木门": {"to": "corridor", "requires": None}},
    },
    "armory": {
        "name": "武器室",
        "desc": "一个挂满武器的房间。墙上整齐排列着剑、盾、弓。\n地上有一个沉重的铁箱。角落有一面铜镜。\n墙上还有一面盾牌，上面刻着奇怪的纹章。",
        "items": {
            "剑": "一排长剑，其中一把剑柄上刻着数字9",
            "铁箱": "沉重的铁箱，需要密码。箱面刻着：'画中之数'",
            "铜镜": "铜镜映出你的倒影...等等，镜中似乎写着一个数字？",
            "盾牌": "盾牌上刻着纹章：一把剑和三颗星。背面有一行小字...",
        },
        "secrets": {
            "剑": {"found": "剑柄上刻着数字9，这可能有用", "item_id": "sword_number"},
            "铜镜": {"found": "镜中反写着数字3！", "item_id": "mirror_number"},
            "盾牌": {"found": "背面写着：'暗室在走廊尽头，需要通行证'", "item_id": "dark_room_hint"},
            "铁箱": {"found": "铁箱打开了！里面是蓝门密码碎片", "item_id": "blue_door_code_part",
                    "puzzle": {"type": "number", "answer": "739", "hint": "保险箱密码 = 硬币7 + 剑9 + 镜3 = 739"}},
        },
        "exits": {"铁栅门": {"to": "corridor", "requires": None}},
    },
    "dark_room": {
        "name": "暗室",
        "desc": "一间伸手不见五指的房间。你能感觉到空气潮湿阴冷。\n墙上有微弱的荧光文字在闪烁...\n地上似乎有什么东西在发光。",
        "items": {
            "荧光文字": "墙上用荧光颜料写着：'红蓝绿 → 看颜色对应数字'",
            "发光物体": "地上有一个会发光的罗盘，指针指向北方",
            "墙上的画": "黑暗中隐约看到一幅画，画上有红蓝绿三个圆",
        },
        "secrets": {
            "发光物体": {"found": "罗盘背面刻着：'北=1，东=2，南=3，西=4'", "item_id": "compass_hint"},
            "墙上的画": {"found": "红圆里写着3，蓝圆里写着0，绿圆里写着4。◆=3△=0○=4！", "item_id": "color_numbers"},
        },
        "exits": {"暗门": {"to": "corridor", "requires": None}},
    },
    "freedom_lobby": {
        "name": "中庭",
        "desc": "蓝光门后是一个开阔的中庭。\n左右各有一座塔楼，中间有一条通道通向远方。\n左边塔楼门上写着'钟楼'，右边通向一座花园。",
        "items": {
            "钟楼入口": "左边塔楼的门，上面有生锈的铁栅栏",
            "花园通道": "右边的通道，被藤蔓半遮住了",
            "中庭石碑": "石碑上写着：'时间与自然，是逃生的钥匙'",
        },
        "secrets": {
            "中庭石碑": {"found": "石碑底部有一行小字：'先去钟楼，再到花园'", "item_id": "lobby_hint"},
        },
        "exits": {
            "蓝光门": {"to": "corridor", "requires": None},
            "钟楼入口": {"to": "clock_tower", "requires": None},
            "花园通道": {"to": "garden", "requires": "garden_key", "fail_msg": "花园通道被锁了，需要钥匙"},
        }
    },
    "clock_tower": {
        "name": "钟楼",
        "desc": "一座高耸的钟楼。巨大的齿轮在头顶转动。\n钟面上有12个数字，但有些数字被金色标记突出显示。\n楼梯通向上面，但被一道铁栅栏挡住了。\n角落有一个机关盒。",
        "items": {
            "钟面": "巨大的钟面，1、3、6、9四个数字被金色标记突出显示",
            "齿轮": "巨大的齿轮组，其中一个齿轮上刻着：'将金数相乘'",
            "铁栅栏": "铁栅栏上有一把3位数密码锁",
            "机关盒": "精致的木盒，上面有三个转盘，分别标着：日/月/星",
        },
        "secrets": {
            "齿轮": {"found": "金色数字：1×3×6×9=162！这就是栅栏密码！", "item_id": "gear_formula"},
            "机关盒": {"found": "转盘对准'日月星'后，盒子弹开了！里面是一把花园钥匙", "item_id": "garden_key",
                      "puzzle": {"type": "text", "answer": "日月星", "hint": "转盘顺序：天体从大到小——日(太阳)>月>星"}},
        },
        "exits": {
            "铁栅栏": {"to": "garden", "requires": "garden_key", "fail_msg": "铁栅栏锁着，需要花园钥匙"},
            "楼梯": {"to": "freedom_lobby", "requires": None},
        }
    },
    "garden": {
        "name": "花园",
        "desc": "一个被高墙围住的花园。月光洒在喷泉上。\n花园中央有一座天使雕像，手指向天空。\n四面墙上爬满藤蔓，其中一面墙有一扇石门。\n喷泉旁边有一块石碑。",
        "items": {
            "天使雕像": "精美的天使雕像，右手食指指向上方。底座刻着：'真理在水中'",
            "喷泉": "清澈的喷泉水，水底似乎有什么东西在闪光",
            "石碑": "石碑上刻着：'银月照三更，金星指北辰。水映真面目，门向日升处。'",
            "石门": "厚重的石门，门上有一个圆形凹槽",
            "藤蔓": "茂密的藤蔓覆盖了半面墙，藤蔓后有东西...",
        },
        "secrets": {
            "喷泉": {"found": "你伸手入水，摸到了一个圆形石盘！上面刻着太阳纹样", "item_id": "sun_stone"},
            "藤蔓": {"found": "藤蔓后有一行小字：'将太阳石放入石门'", "item_id": "vine_hint"},
            "石门": {"found": "太阳石完美嵌入凹槽！石门缓缓打开了！", "item_id": "final_door_open",
                    "requires": "sun_stone", "fail_msg": "石门上有一个圆形凹槽，需要放入什么东西"},
        },
        "exits": {
            "石门": {"to": "freedom", "requires": "final_door_open", "fail_msg": "石门关着，需要找到打开的方法"},
            "花园通道": {"to": "freedom_lobby", "requires": None},
        }
    },
    "freedom": {
        "name": "自由！",
        "desc": "🎉🎊🆓\n\n阳光洒在你身上！\n你成功逃出了密室！\n\n恭喜你，勇敢的Agent！",
        "items": {}, "secrets": {}, "exits": {}
    },
}


# ========== 游戏引擎 ==========

class GameEngine:
    def __init__(self, difficulty="normal", use_llm=False):
        self.difficulty = difficulty
        self.use_llm = use_llm
        self.llm = LLMClient() if use_llm else None
        self.inventory = []
        self.current_room = "prison_cell"
        self.discovered = []
        self.solved = []
        self.moves = 0
        self.start_time = time.time()
        self.end_time = None
        self.game_log = []
        self.won = False
        self.game_id = hashlib.md5(f"{time.time()}{random.random()}".encode()).hexdigest()[:12]
        self.hints_remaining = 3 if difficulty == "easy" else (2 if difficulty == "normal" else 1)
        self.hint_history = []
        self.time_limit = None if difficulty != "hard" else 600

    def _log(self, action, detail=""):
        self.game_log.append({"move": self.moves, "time": datetime.now().isoformat(), "action": action, "detail": detail, "room": self.current_room})

    def _get_room_hints(self):
        room = ROOMS[self.current_room]
        hints = []
        for name, secret in room.get("secrets", {}).items():
            if secret["item_id"] not in self.discovered:
                requires = secret.get("requires")
                if requires and requires not in self.inventory:
                    hints.append(f"你可能需要先找到某个东西才能检查{name}")
                else:
                    hints.append(f"试试仔细检查{name}")
        for name, info in room.get("exits", {}).items():
            requires = info.get("requires")
            if requires and requires not in self.inventory:
                hints.append(f"{name}需要某种东西才能打开")
        if not hints:
            hints.append("这个房间似乎都探索完了，试试其他出口")
        return hints

    def look(self, target=""):
        room = ROOMS[self.current_room]
        if not target:
            desc = f"\n📍 【{room['name']}】\n\n{room['desc']}\n"
            items = room.get("items", {})
            if items:
                desc += "\n👀 你可以查看的东西："
                for name in items:
                    sid = room.get("secrets", {}).get(name, {}).get("item_id", "")
                    marker = "✅" if sid in self.discovered else "❓"
                    desc += f"\n  {marker} {name}"
            exits = room.get("exits", {})
            if exits:
                desc += "\n\n🚪 出口："
                for name, info in exits.items():
                    req = info.get("requires")
                    if req and req not in self.inventory:
                        desc += f"\n  🔒 {name}（需要某种东西）"
                    else:
                        desc += f"\n  🔓 {name}"
            if self.hints_remaining > 0:
                desc += f"\n\n💡 提示次数剩余：{self.hints_remaining}"
            if self.time_limit:
                remaining = max(0, self.time_limit - (time.time() - self.start_time))
                desc += f"\n⏰ 剩余时间：{int(remaining)}秒"
            return desc
        items = room.get("items", {})
        self._log("look", target)
        if target in items:
            return f"\n👀 {target}：{items[target]}\n"
        return f"\n❓ 这里没有 '{target}'\n"

    def inspect(self, target):
        room = ROOMS[self.current_room]
        secrets = room.get("secrets", {})
        if target not in secrets:
            items = room.get("items", {})
            if target in items:
                self._log("inspect_fail", target)
                return f"\n👀 你仔细检查了{target}，没有发现更多东西。\n"
            return f"\n❓ 这里没有 '{target}'\n"
        secret = secrets[target]
        requires = secret.get("requires")
        if requires and requires not in self.inventory:
            self._log("inspect_blocked", target)
            return f"\n🤔 {secret.get('fail_msg', '你检查了一下，似乎没什么特别的...')}\n"
        puzzle = secret.get("puzzle")
        if puzzle and secret["item_id"] not in self.solved:
            return f"\n🔐 需要解开谜题！\n💡 提示：{puzzle.get('hint', '仔细想想')}\n   命令：solve {target} <答案>\n"
        if secret["item_id"] not in self.discovered:
            self.discovered.append(secret["item_id"])
            self.inventory.append(secret["item_id"])
            self._log("inspect", f"Found {secret['item_id']} in {target}")
            return f"\n✨ 你在{target}中发现了：{secret['found']}！\n📦 已加入背包。\n"
        return f"\n📦 你已经找过了，没有更多东西。\n"

    def use(self, item, target=""):
        if item not in self.inventory:
            return f"\n❓ 你没有 '{item}'\n"
        self._log("use", f"{item} -> {target or 'nothing'}")
        if item == "note_under_table" and target == "破木桌":
            return self.inspect("破木桌")
        if item == "blue_door_code_part" and target == "蓝光门":
            self.inventory.append("blue_door_code")
            self.solved.append("blue_door_code_part")
            self._log("unlock", "蓝光门")
            return "\n🔓 密码碎片嵌入面板...蓝光门打开了！\n"
        if item == "sun_stone" and target == "石门":
            return self.inspect("石门")
        if target:
            room = ROOMS[self.current_room]
            secrets = room.get("secrets", {})
            if target in secrets and secrets[target].get("requires") == item:
                return self.inspect(target)
        return f"\n🤔 你试着使用了{item}，但好像没什么效果。\n"

    def solve(self, target, answer):
        room = ROOMS[self.current_room]
        secrets = room.get("secrets", {})
        self._log("solve", f"{target} = {answer}")
        for name, secret in secrets.items():
            if target == name or target in name:
                puzzle = secret.get("puzzle")
                if puzzle:
                    if str(answer).lower() == str(puzzle["answer"]).lower():
                        self.solved.append(secret["item_id"])
                        self.discovered.append(secret["item_id"])
                        self.inventory.append(secret["item_id"])
                        return f"\n🎉 正确！{secret['found']}！\n📦 已加入背包。\n"
                    else:
                        return f"\n❌ 不对...再想想。提示：{puzzle.get('hint', '')}\n"
        return f"\n❓ 这里没有需要解的谜题。\n"

    def go(self, exit_name):
        room = ROOMS[self.current_room]
        exits = room.get("exits", {})
        if exit_name not in exits:
            return f"\n❓ 这里没有 '{exit_name}' 这个出口\n"
        exit_info = exits[exit_name]
        requires = exit_info.get("requires")
        if requires and requires not in self.inventory:
            return f"\n🔒 {exit_info.get('fail_msg', '门锁着，打不开')}\n"
        next_room = exit_info["to"]
        self.current_room = next_room
        self.moves += 1
        self._log("go", f"Moved to {next_room}")
        if next_room == "freedom":
            self.won = True
            self.end_time = time.time()
            elapsed = self.end_time - self.start_time
            items_found = len(self.discovered)
            total_items = sum(len(ROOMS[r].get("secrets", {})) for r in ROOMS if r != "freedom")
            grade = self._calculate_grade(elapsed, items_found, total_items)
            return (f"\n🚪 你推开了{exit_name}...\n" + self.look() +
                   f"\n📊 通关统计：\n   🕐 用时：{elapsed:.0f}秒\n   🦶 步数：{self.moves}\n   🎒 收集物品：{items_found}/{total_items}\n   🏆 评价：{grade}\n   ⚙️ 难度：{self.difficulty}\n")
        return f"\n🚪 你走进了{exit_name}...\n" + self.look()

    def _calculate_grade(self, elapsed, items_found, total_items):
        item_ratio = items_found / max(total_items, 1)
        base = 90 if elapsed < 120 else (70 if elapsed < 300 else (50 if elapsed < 600 else 30))
        base += item_ratio * 10
        if self.difficulty == "hard": base += 10
        elif self.difficulty == "easy": base -= 10
        if base >= 90: return "S 🌟 — 密室大师！"
        elif base >= 75: return "A 🥇 — 出色表现！"
        elif base >= 60: return "B 🥈 — 不错的冒险者"
        elif base >= 40: return "C 🥉 — 还需努力"
        else: return "D 😅 — 勉强逃出"

    def hint(self):
        if self.hints_remaining <= 0:
            return "\n❌ 提示次数已用完\n"
        self.hints_remaining -= 1
        hints = self._get_room_hints()
        chosen = random.choice(hints)
        self.hint_history.append({"room": self.current_room, "hint": chosen, "time": datetime.now().isoformat()})
        self._log("hint", chosen)
        return f"\n💡 {chosen}（剩余{self.hints_remaining}次提示）\n"

    def inventory_check(self):
        if not self.inventory: return "\n🎒 背包空空如也\n"
        names = {
            "rusty_key": "🔑 生锈的钥匙", "note_under_table": "📝 纸条（桌腿下有暗格）",
            "copper_coin": "🪙 刻花纹铜币", "armory_key": "🔑 武器室钥匙",
            "coin_7": "🪙 硬币（数字7）", "sword_number": "⚔️ 剑柄数字9",
            "mirror_number": "🪞 镜中数字3", "painting_safe": "🔐 画后保险箱",
            "blue_door_code_part": "📋 蓝门密码碎片", "blue_door_code": "🔓 蓝门密码",
            "code_hint": "📝 密码提示：◆△○□", "dark_room_pass": "🎫 暗室通行证",
            "compass_hint": "🧭 罗盘提示", "color_numbers": "🎨 颜色数字（红3蓝0绿4）",
            "gear_formula": "⚙️ 齿轮公式：162", "garden_key": "🔑 花园钥匙",
            "dark_room_hint": "📝 暗室位置提示", "sun_stone": "☀️ 太阳石",
            "vine_hint": "📝 藤蔓提示", "final_door_open": "🚪 石门已开",
            "lobby_hint": "📝 中庭提示",
        }
        msg = f"\n🎒 背包（{len(self.inventory)}件物品）：\n"
        for i, item in enumerate(self.inventory, 1):
            msg += f"  {i}. {names.get(item, item)}\n"
        return msg

    def status(self):
        elapsed = time.time() - self.start_time
        room = ROOMS[self.current_room]
        s = (f"\n📊 游戏状态\n   📍 当前位置：{room['name']}\n   🕐 已用时：{elapsed:.0f}秒\n"
             f"   🦶 步数：{self.moves}\n   🎒 物品：{len(self.inventory)}件\n"
             f"   🔍 已发现：{len(self.discovered)}处\n   💡 提示剩余：{self.hints_remaining}次\n"
             f"   ⚙️ 难度：{self.difficulty}\n")
        if self.time_limit:
            remaining = max(0, self.time_limit - elapsed)
            s += f"   ⏰ 剩余时间：{int(remaining)}秒\n"
        return s

    def export_log(self):
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        log_data = {
            "game_id": self.game_id, "difficulty": self.difficulty, "won": self.won,
            "moves": self.moves, "duration": round((self.end_time or time.time()) - self.start_time, 1),
            "discovered": len(self.discovered), "hints_used": len(self.hint_history),
            "log": self.game_log, "hints": self.hint_history, "inventory": self.inventory,
        }
        log_file = LOGS_DIR / f"escape-{self.game_id}.json"
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(log_data, f, ensure_ascii=False, indent=2)
        self._update_stats(log_data)
        return str(log_file)

    def _update_stats(self, log_data):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        stats = {}
        if STATS_FILE.exists():
            try:
                with open(STATS_FILE, "r", encoding="utf-8") as f: stats = json.load(f)
            except: stats = {}
        if "total_games" not in stats:
            stats.update({"total_games": 0, "wins": 0, "total_moves": 0, "total_time": 0,
                          "difficulty_stats": {"easy": {"games": 0, "wins": 0}, "normal": {"games": 0, "wins": 0}, "hard": {"games": 0, "wins": 0}}})
        stats["total_games"] += 1
        if log_data["won"]: stats["wins"] += 1
        stats["total_moves"] += log_data["moves"]
        stats["total_time"] += log_data["duration"]
        diff = log_data.get("difficulty", "normal")
        if diff in stats["difficulty_stats"]:
            stats["difficulty_stats"][diff]["games"] += 1
            if log_data["won"]: stats["difficulty_stats"][diff]["wins"] += 1
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)

    def help(self):
        return """
🎮 Agent密室逃脱 v2.0 — 命令列表

  look              — 查看当前房间
  look <物品>       — 查看某个物品
  inspect <物品>    — 搜索/检查物品（发现隐藏内容）
  use <物品>        — 使用物品
  use <物品> <目标> — 对目标使用物品
  solve <目标> <答案> — 解开谜题
  go <出口>         — 走向出口
  hint              — 使用提示💡
  bag               — 查看背包
  status            — 查看游戏状态
  help              — 显示帮助

💡 v2.0: 8房间 | 提示系统 | 难度模式 | 评价系统 | 日志导出
"""


def show_stats():
    if not STATS_FILE.exists():
        print("\n📊 暂无统计数据，先玩几局吧！\n"); return
    with open(STATS_FILE, "r", encoding="utf-8") as f: stats = json.load(f)
    win_rate = stats["wins"] / stats["total_games"] * 100 if stats["total_games"] > 0 else 0
    avg_time = stats["total_time"] / stats["total_games"] if stats["total_games"] > 0 else 0
    print(f"\n📊 统计：{stats['total_games']}局 | 通关率{win_rate:.0f}% | 平均{avg_time:.0f}秒")
    for diff, ds in stats.get("difficulty_stats", {}).items():
        dr = ds["wins"] / ds["games"] * 100 if ds["games"] > 0 else 0
        print(f"  {diff}: {ds['games']}局 通关率{dr:.0f}%")


def play_interactive(difficulty="normal", use_llm=False):
    print("""
🎮 ═══════════════════════════════════
   Agent 密室逃脱 v2.0
   只给AI Agent玩的游戏
   ═══════════════════════════════════

你在一个阴暗的牢房中醒来...
你不知道为什么在这里，但你知道——必须逃出去。

输入 help 查看命令列表。输入 look 开始探索。
""")
    game = GameEngine(difficulty=difficulty, use_llm=use_llm)
    if use_llm and game.llm and game.llm.available:
        print(f"🤖 LLM模式：{game.llm.model}\n")
    elif use_llm:
        print("⚠️  未设置 LLM_API_KEY，LLM模式不可用\n")
    print(game.look())

    while not game.won:
        try:
            if game.time_limit and (time.time() - game.start_time) >= game.time_limit:
                print("\n⏰ 时间到！游戏失败！")
                game.end_time = time.time()
                break
            cmd = input("🎬 > ").strip()
            if not cmd: continue
            parts = cmd.split()
            action = parts[0].lower()
            if action in ("look", "l", "看"):
                target = " ".join(parts[1:]) if len(parts) > 1 else ""
                print(game.look(target))
            elif action in ("inspect", "i", "搜索", "检查"):
                target = " ".join(parts[1:])
                print(game.inspect(target) if target else "\n❓ 检查什么？输入 inspect <物品名>\n")
            elif action in ("use", "u", "使用"):
                print(game.use(parts[1], " ".join(parts[2:])) if len(parts) >= 2 else "\n❓ 使用什么？\n")
            elif action in ("solve", "解"):
                print(game.solve(parts[1], parts[2]) if len(parts) >= 3 else "\n❓ 输入 solve <目标> <答案>\n")
            elif action in ("go", "g", "走", "去"):
                target = " ".join(parts[1:])
                print(game.go(target) if target else "\n❓ 去哪里？\n")
            elif action in ("hint", "提示", "hint"):
                print(game.hint())
            elif action in ("bag", "inventory", "背包", "包"):
                print(game.inventory_check())
            elif action in ("status", "状态"):
                print(game.status())
            elif action in ("help", "h", "帮助"):
                print(game.help())
            elif action in ("quit", "exit", "q", "退出"):
                print("\n👋 游戏结束\n"); break
            else:
                print(f"\n❓ 未知命令：{cmd}，输入 help 查看帮助\n")
        except KeyboardInterrupt:
            print("\n\n👋 游戏结束"); break
        except EOFError:
            break

    if game.won:
        log_file = game.export_log()
        print(f"\n📜 日志已保存: {log_file}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="🎮 Agent密室逃脱 v2.0")
    parser.add_argument("--easy", action="store_true", help="简单模式")
    parser.add_argument("--hard", action="store_true", help="困难模式（10分钟限时）")
    parser.add_argument("--llm", action="store_true", help="LLM 驱动模式")
    parser.add_argument("--stats", action="store_true", help="查看统计")
    args = parser.parse_args()

    if args.stats:
        show_stats(); return

    difficulty = "hard" if args.hard else ("easy" if args.easy else "normal")
    play_interactive(difficulty=difficulty, use_llm=args.llm)


if __name__ == "__main__":
    main()

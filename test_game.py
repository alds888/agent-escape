#!/usr/bin/env python3
import sys, io, json, time, random
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Inline game data
ROOMS = {
    "prison_cell": {
        "name": "牢房",
        "desc": "阴暗潮湿的牢房。角落有破木桌，墙上有裂缝，地上有稻草。",
        "items": {"破木桌":"桌上刻着符号：◆△○","裂缝":"裂缝里似乎有东西...","稻草":"一处稻草被翻动过"},
        "secrets": {"裂缝":{"found":"一把生锈的钥匙","item_id":"rusty_key"},"稻草":{"found":"纸条：桌腿下有暗格","item_id":"note_under_table"},"破木桌":{"found":"桌腿暗格！里面有武器室钥匙","item_id":"armory_key","requires":"note_under_table","fail_msg":"没什么特别的...除非知道该找哪里"}},
        "exits": {"铁门":{"to":"corridor","requires":"rusty_key","fail_msg":"铁门锁着"}}
    },
    "corridor": {
        "name": "走廊",
        "desc": "昏暗走廊。左边木门，右边铁栅门，尽头蓝光门。",
        "items": {"画":"油画星空，星星排列像密码","脚印":"泥脚印旁有东西","蓝光门":"数字面板，需要4位密码"},
        "secrets": {"画":{"found":"画后保险箱！需3位密码","item_id":"painting_safe"},"脚印":{"found":"硬币，刻着数字7","item_id":"coin_7"}},
        "exits": {"木门":{"to":"library","requires":None},"铁栅门":{"to":"armory","requires":"armory_key","fail_msg":"锁着"},"蓝光门":{"to":"freedom","requires":"blue_door_code","fail_msg":"需要密码"}}
    },
    "library": {
        "name": "图书室",
        "desc": "满屋书架。中间有阅读桌，角落有座钟。",
        "items": {"打开的书":"写着：三角形=3，圆形=0，方形=4","座钟":"时针3分针0，刻着：时间就是答案","书架":"有一本《密室逃脱指南》"},
        "secrets": {"书架":{"found":"书架后钥匙！","item_id":"armory_key_b"},"密室逃脱指南":{"found":"蓝门密码=◆△○□，□=4","item_id":"code_hint"}},
        "exits": {"木门":{"to":"corridor","requires":None}}
    },
    "armory": {
        "name": "武器室",
        "desc": "挂满武器的房间。地上铁箱，角落铜镜。",
        "items": {"剑":"剑柄刻着数字9","铁箱":"需3位密码，刻着：画中之数","铜镜":"镜中似乎写着数字"},
        "secrets": {"铜镜":{"found":"镜中反写数字3！","item_id":"mirror_number"},"铁箱":{"found":"蓝门密码碎片！","item_id":"blue_door_code_part","puzzle":{"type":"number","answer":"739","hint":"保险箱密码=硬币7+剑9+镜3=739"}},
                    "剑":{"found":"剑柄数字9","item_id":"sword_number"}},
        "exits": {"铁栅门":{"to":"corridor","requires":None}}
    },
    "freedom": {"name":"自由！","desc":"🎉 你逃出来了！","items":{},"secrets":{},"exits":{}}
}

class GameEngine:
    def __init__(self):
        self.inventory=[];self.current_room="prison_cell";self.discovered=[];self.solved=[];self.moves=0;self.start_time=time.time();self.won=False
    def look(self,target=""):
        room=ROOMS[self.current_room]
        if not target:
            desc=f"\n📍【{room['name']}】\n{room['desc']}\n"
            items=room.get("items",{})
            if items:
                desc+="\n👀 可查看："+",".join(items.keys())
            exits=room.get("exits",{})
            if exits:
                desc+="\n🚪 出口："+",".join(exits.keys())
            return desc
        items=room.get("items",{})
        return f"\n👀{target}：{items.get(target,'没有这个东西')}" if target in items else f"\n❓没有'{target}'"
    def inspect(self,target):
        room=ROOMS[self.current_room];secrets=room.get("secrets",{})
        if target not in secrets:
            return f"\n👀仔细检查了{target}，没有更多发现" if target in room.get("items",{}) else f"\n❓没有'{target}'"
        s=secrets[target]
        if s.get("requires") and s["requires"] not in self.inventory:
            return f"\n🤔{s.get('fail_msg','没什么特别的...')}"
        if s.get("puzzle") and s["item_id"] not in self.solved:
            return f"\n🔐{s['puzzle'].get('hint','需要解谜')}"
        if s["item_id"] not in self.discovered:
            self.discovered.append(s["item_id"]);self.inventory.append(s["item_id"])
            return f"\n✨发现：{s['found']}！已加入背包"
        return f"\n📦已经找过了"
    def solve(self,target,answer):
        room=ROOMS[self.current_room];secrets=room.get("secrets",{})
        for name,s in secrets.items():
            p=s.get("puzzle")
            if p and (target==name or target in name):
                if str(answer)==str(p["answer"]):
                    self.solved.append(s["item_id"]);self.discovered.append(s["item_id"]);self.inventory.append(s["item_id"])
                    return f"\n🎉正确！{s['found']}！"
                return f"\n❌不对...提示：{p.get('hint','')}"
        return f"\n❓没有需要解的谜题"
    def go(self,exit_name):
        room=ROOMS[self.current_room];exits=room.get("exits",{})
        if exit_name not in exits: return f"\n❓没有'{exit_name}'出口"
        e=exits[exit_name]
        if e.get("requires") and e["requires"] not in self.inventory: return f"\n🔒{e.get('fail_msg','锁着')}"
        if exit_name=="蓝光门" and "blue_door_code" not in self.inventory: return f"\n🔒需要密码"
        self.current_room=e["to"];self.moves+=1
        if e["to"]=="freedom":
            self.won=True;t=time.time()-self.start_time
            return f"\n🚪你推开了{exit_name}...\n🎉🎊 你逃出来了！用时{t:.0f}秒，{self.moves}步，收集{len(self.inventory)}件物品"
        return f"\n🚪走进{exit_name}..."+self.look()
    def use(self,item,target=""):
        if item not in self.inventory: return f"\n❓没有'{item}'"
        if item=="note_under_table" and target=="破木桌": return self.inspect("破木桌")
        if item=="blue_door_code_part" and target=="蓝光门":
            self.inventory.append("blue_door_code");return "\n🔓密码碎片嵌入面板！蓝光门打开了！"
        return f"\n🤔用了{item}，没什么效果"
    def bag(self):
        if not self.inventory: return "\n🎒背包空空"
        return f"\n🎒背包({len(self.inventory)}件)："+",".join(self.inventory)

# Test
g=GameEngine()
print(g.look())
print("===")
print(g.inspect("裂缝"))
print(g.inspect("稻草"))
print(g.inspect("破木桌"))
print("===")
print(g.go("铁门"))
print("===")
print(g.go("木门"))
print(g.inspect("书架"))
print(g.bag())

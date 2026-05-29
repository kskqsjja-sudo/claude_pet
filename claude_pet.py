#!/usr/bin/env python3
"""Claude 桌面宠物精灵 —— 一个浮在桌面上、会眨眼/晃动/换表情/说话的小家伙。

操作:
  - 拖动:  按住左键拖动它到任何位置
  - 双击:  逗它开心一下
  - 右键:  菜单 (换表情 / 说句话 / 退出)
  - Esc:   退出
它还会按时间自动冒泡问候 (早上好 / 中午好 / 晚上好 ...)。
零依赖, 只用 Python 自带的 tkinter。
"""

import datetime
import math
import random
import tkinter as tk

SCALE = 0.375            # 整体缩放 (想更小就把它调小, 例如 0.6)
W, H = 240, 270          # 绘制坐标系尺寸 (顶部留给说话气泡)
VW, VH = int(W * SCALE), int(H * SCALE)   # 实际窗口/画布尺寸
CX = W // 2              # 水平中心
BODY_Y = 182             # 身体中心 y (基准)
SHADOW_Y = 246           # 影子 y
FPS = 33                 # 每帧毫秒 (~30fps)
CN_FONT = "PingFang SC"  # macOS 中文字体

# Claude 配色
CLAY = "#D97757"         # 主体陶土橙
CLAY_DK = "#BF6044"      # 阴影/描边
CLAY_LT = "#E89B80"      # 高光
CREAM = "#F6F0E8"        # 眼白 / 肚皮
DARK = "#3D2817"         # 瞳孔 / 嘴
BLUSH = "#E8927C"        # 腮红
SPARK = "#F2C94C"        # 星星


def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    """画一个圆角矩形 (用平滑多边形实现)。"""
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


def star(canvas, cx, cy, r_out, r_in, points=4, rot=0.0, **kw):
    """画一个 N 角星 (Claude 的火花元素)。"""
    pts = []
    for i in range(points * 2):
        ang = rot + math.pi * i / points
        rr = r_out if i % 2 == 0 else r_in
        pts += [cx + rr * math.cos(ang), cy + rr * math.sin(ang)]
    return canvas.create_polygon(pts, smooth=False, **kw)


class ScaledCanvas:
    """画布包装层: 绘制代码用逻辑坐标 (设计尺寸), 这里统一按 s 缩放到物理像素。

    tkinter 的 canvas.scale() 只缩放坐标, 不缩放线宽和字体, 小尺寸下会发糊发糙。
    这里把坐标、线宽 (width)、字号 (font) 一起缩放, 并让 bbox 反向换算回逻辑坐标,
    使说话气泡的测量与排版在缩放后依然吻合。
    """

    def __init__(self, canvas, s):
        self._c = canvas
        self._s = s

    def __getattr__(self, name):       # pack / bind / delete / find_all / tag_raise ...
        return getattr(self._c, name)

    def _coords(self, args):
        s = self._s
        # create_polygon/line 允许把坐标作为单个序列传入 (round_rect/star 就是这么用的)
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            return [[v * s if isinstance(v, (int, float)) else v for v in args[0]]]
        return [a * s if isinstance(a, (int, float)) else a for a in args]

    def _opts(self, kw):
        s = self._s
        w = kw.get("width")
        if isinstance(w, (int, float)):
            kw["width"] = max(1.0, w * s)
        f = kw.get("font")
        if isinstance(f, tuple) and len(f) >= 2 and isinstance(f[1], (int, float)):
            kw["font"] = (f[0], max(6, int(round(f[1] * s)))) + tuple(f[2:])
        return kw

    def create_polygon(self, *a, **k):
        return self._c.create_polygon(*self._coords(a), **self._opts(k))

    def create_oval(self, *a, **k):
        return self._c.create_oval(*self._coords(a), **self._opts(k))

    def create_arc(self, *a, **k):
        return self._c.create_arc(*self._coords(a), **self._opts(k))

    def create_line(self, *a, **k):
        return self._c.create_line(*self._coords(a), **self._opts(k))

    def create_text(self, *a, **k):
        return self._c.create_text(*self._coords(a), **self._opts(k))

    def bbox(self, *a, **k):
        b = self._c.bbox(*a, **k)
        if b is None:
            return None
        return tuple(v / self._s for v in b)   # 物理像素 → 逻辑坐标


class ClaudePet:
    EXPRESSIONS = ["idle", "happy", "sleepy", "surprised", "look_left", "look_right"]

    def __init__(self, root):
        self.root = root
        self.t = 0
        self.expr = "idle"
        self.expr_timer = 90          # 多少帧后换表情
        self.blink = 0                # 眨眼进度 (>0 表示正在眨)
        self.next_blink = random.randint(60, 150)
        self.facing = 0               # 眼珠左右偏移
        self._drag = None

        # 说话气泡
        self.bubble = None            # 当前气泡文字 (None 表示没在说)
        self.bubble_timer = 0         # 气泡还显示多少帧
        self.next_bubble = random.randint(120, 240)   # 距下次自动说话的帧数

        real_canvas = tk.Canvas(root, width=VW, height=VH, bg="systemTransparent",
                                highlightthickness=0, bd=0)
        self.canvas = ScaledCanvas(real_canvas, SCALE)
        self.canvas.pack()

        # 交互
        self.canvas.bind("<Button-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<Double-Button-1>", self._petted)
        self.canvas.bind("<Button-2>", self._menu)
        self.canvas.bind("<Button-3>", self._menu)
        root.bind("<Escape>", lambda e: root.destroy())

        self.menu = tk.Menu(root, tearoff=0)
        self.menu.add_command(label="开心 ^_^", command=lambda: self.set_expr("happy", 70))
        self.menu.add_command(label="想睡 -_-", command=lambda: self.set_expr("sleepy", 120))
        self.menu.add_command(label="吓一跳 O_O", command=lambda: self.set_expr("surprised", 50))
        self.menu.add_separator()
        self.menu.add_command(label="说句话 💬", command=lambda: self.say(self.greeting()))
        self.menu.add_separator()
        self.menu.add_command(label="退出", command=root.destroy)

        self.loop()

    # ---------- 交互 ----------
    def _press(self, e):
        self._drag = (e.x_root, e.y_root,
                      self.root.winfo_x(), self.root.winfo_y())

    def _drag_move(self, e):
        if not self._drag:
            return
        sx, sy, ox, oy = self._drag
        self.root.geometry(f"+{ox + e.x_root - sx}+{oy + e.y_root - sy}")

    def _menu(self, e):
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def set_expr(self, expr, frames):
        self.expr = expr
        self.expr_timer = frames
        if expr == "look_left":
            self.facing = -3
        elif expr == "look_right":
            self.facing = 3
        else:
            self.facing = 0

    # ---------- 说话 ----------
    CHATTER = [
        "在写代码吗？",
        "需要我帮忙嘛~",
        "今天也要加油哦！",
        "摸摸我嘛 ✨",
        "歇一会儿吧主人~",
        "记得喝水哦 💧",
        "我一直陪着你~",
        "叮~ 灵感来啦！",
    ]

    def greeting(self):
        """按当前时间给出问候语。"""
        h = datetime.datetime.now().hour
        if 5 <= h < 11:
            return "主人早上好呀~ ☀️"
        if 11 <= h < 13:
            return "主人中午好，记得吃饭！🍚"
        if 13 <= h < 17:
            return "主人下午好~ 喝杯咖啡嘛 ☕"
        if 17 <= h < 19:
            return "主人傍晚好呀 🌇"
        if 19 <= h < 23:
            return "主人晚上好~ 🌙"
        return "夜深啦主人，早点睡哦 💤"

    def say(self, text, frames=110):
        """冒出一个说话气泡。"""
        self.bubble = text
        self.bubble_timer = frames

    def pick_message(self):
        """自动说话时: 一半概率按时间问候, 一半概率随机台词。"""
        if random.random() < 0.5:
            return self.greeting()
        return random.choice(self.CHATTER)

    def _petted(self, _event):
        self.set_expr("happy", 70)
        self.say(random.choice(["嘿嘿~", "好开心！", "最喜欢主人了 ❤️"]), 80)

    # ---------- 动画主循环 ----------
    def loop(self):
        self.t += 1

        # 表情计时
        self.expr_timer -= 1
        if self.expr_timer <= 0:
            if self.expr == "idle":
                self.set_expr(random.choice(self.EXPRESSIONS[1:]),
                              random.randint(50, 110))
            else:
                self.set_expr("idle", random.randint(80, 160))

        # 眨眼 (睡觉时不眨)
        if self.expr != "sleepy":
            self.next_blink -= 1
            if self.next_blink <= 0 and self.blink == 0:
                self.blink = 8
                self.next_blink = random.randint(70, 170)
            if self.blink > 0:
                self.blink -= 1

        # 说话气泡计时
        if self.bubble_timer > 0:
            self.bubble_timer -= 1
            if self.bubble_timer == 0:
                self.bubble = None
        else:
            self.next_bubble -= 1
            if self.next_bubble <= 0:
                self.say(self.pick_message())
                self.next_bubble = random.randint(360, 640)   # ~12~21 秒后再说

        self.draw()
        self.root.after(FPS, self.loop)

    # ---------- 绘制 ----------
    def draw(self):
        c = self.canvas
        c.delete("all")
        t = self.t

        # 上下漂浮
        bob = math.sin(t * 0.08) * 4
        squash = 0.0
        if self.expr == "happy":
            bob = abs(math.sin(t * 0.28)) * -10      # 蹦跳
            squash = math.sin(t * 0.28) * 4

        cy = BODY_Y + bob                             # 身体中心 y
        bw, bh = 78, 70                               # 身体半宽/半高
        bw += squash
        bh -= squash

        # 影子 (随漂浮变化)
        sh = 16 - bob * 0.6
        c.create_oval(CX - sh * 2.4, SHADOW_Y, CX + sh * 2.4, SHADOW_Y + sh * 0.7,
                      fill="#000000", outline="", stipple="gray25")

        # 头顶火花
        spark_y = cy - bh - 22
        sp_r = 9 + math.sin(t * 0.15) * 2
        star(c, CX, spark_y, sp_r, sp_r * 0.38, points=4,
             rot=t * 0.04, fill=SPARK, outline="")
        star(c, CX, spark_y, sp_r * 0.45, sp_r * 0.18, points=4,
             rot=-t * 0.04, fill="#FFF4CC", outline="")

        # 身体
        round_rect(c, CX - bw, cy - bh, CX + bw, cy + bh, r=min(bw, bh),
                   fill=CLAY, outline=CLAY_DK, width=3)
        # 肚皮高光
        round_rect(c, CX - bw * 0.55, cy - bh * 0.2,
                   CX + bw * 0.55, cy + bh * 0.78, r=28,
                   fill=CREAM, outline="")

        # 小脚
        c.create_oval(CX - 34, cy + bh - 8, CX - 10, cy + bh + 12,
                      fill=CLAY_DK, outline="")
        c.create_oval(CX + 10, cy + bh - 8, CX + 34, cy + bh + 12,
                      fill=CLAY_DK, outline="")

        self._draw_face(c, CX, cy)
        self._draw_bubble(c)

    def _draw_bubble(self, c):
        if not self.bubble:
            return
        # 先画文字以测量尺寸, 再在它后面垫气泡底
        txt = c.create_text(CX, 34, text=self.bubble, fill=DARK,
                            font=(CN_FONT, 13), width=200, justify="center")
        x1, y1, x2, y2 = c.bbox(txt)
        pad = 9
        round_rect(c, x1 - pad, y1 - pad, x2 + pad, y2 + pad, r=12,
                   fill=CREAM, outline=CLAY_DK, width=2)
        # 指向头顶的小尾巴
        ty = y2 + pad
        c.create_polygon(CX - 9, ty - 1, CX + 9, ty - 1, CX, ty + 12,
                         fill=CREAM, outline="")
        c.create_line(CX - 9, ty - 1, CX, ty + 12, fill=CLAY_DK, width=2)
        c.create_line(CX + 9, ty - 1, CX, ty + 12, fill=CLAY_DK, width=2)
        c.tag_raise(txt)

    def _draw_face(self, c, cx, cy):
        ex = 26                       # 两眼间距
        ey = cy - 8                   # 眼睛高度
        f = self.facing               # 眼珠左右偏移
        expr = self.expr
        blinking = self.blink > 0

        # 腮红
        c.create_oval(cx - ex - 18, ey + 8, cx - ex - 2, ey + 20,
                      fill=BLUSH, outline="")
        c.create_oval(cx + ex + 2, ey + 8, cx + ex + 18, ey + 20,
                      fill=BLUSH, outline="")

        for sign in (-1, 1):
            ax = cx + sign * ex       # 眼睛中心 x

            if expr == "happy":
                # ^ ^ 形弯眼
                c.create_arc(ax - 11, ey - 6, ax + 11, ey + 14,
                             start=20, extent=140, style="arc",
                             outline=DARK, width=4)
            elif expr == "sleepy" or blinking:
                # 一条横线 (闭眼)
                c.create_line(ax - 10, ey + 3, ax + 10, ey + 3,
                              fill=DARK, width=4, capstyle="round")
            else:
                # 睁眼
                r = 13 if expr == "surprised" else 11
                c.create_oval(ax - r, ey - r, ax + r, ey + r,
                              fill=CREAM, outline=DARK, width=2)
                pr = 6 if expr == "surprised" else 7
                c.create_oval(ax - pr + f, ey - pr - 1, ax + pr + f, ey + pr - 1,
                              fill=DARK, outline="")
                # 眼神高光
                c.create_oval(ax - 1 + f, ey - 6, ax + 4 + f, ey - 1,
                              fill="white", outline="")

        # 嘴巴
        my = cy + 18
        if expr == "happy":
            c.create_arc(cx - 16, my - 14, cx + 16, my + 8,
                         start=200, extent=140, style="arc",
                         outline=DARK, width=4)
        elif expr == "surprised":
            c.create_oval(cx - 7, my - 4, cx + 7, my + 12,
                          fill=DARK, outline="")
        elif expr == "sleepy":
            c.create_oval(cx - 5, my, cx + 5, my + 9,
                          fill=DARK, outline="")
        else:
            c.create_arc(cx - 11, my - 10, cx + 11, my + 6,
                         start=210, extent=120, style="arc",
                         outline=DARK, width=3)

        # 睡觉时冒 Z
        if expr == "sleepy":
            for i, dz in enumerate((0, 1, 2)):
                drift = (self.t * 0.05 + dz) % 3
                zx = cx + 30 + dz * 10 + drift * 4
                zy = cy - 30 - dz * 12 - drift * 6
                c.create_text(zx, zy, text="z", fill=DARK,
                              font=("Helvetica", 10 + dz * 3, "bold"))


def main():
    root = tk.Tk()
    root.title("Claude")
    root.overrideredirect(True)               # 无边框
    root.wm_attributes("-topmost", True)       # 置顶
    try:
        root.wm_attributes("-transparent", True)   # macOS 透明
        root.config(bg="systemTransparent")
    except tk.TclError:
        root.config(bg="white")

    # 放到屏幕右下角
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{VW}x{VH}+{sw - VW - 60}+{sh - VH - 120}")

    ClaudePet(root)
    root.mainloop()


if __name__ == "__main__":
    main()

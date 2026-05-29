# claude_pet

一只待在 macOS 桌面上的小精灵 —— 陶土橙的小机器人,会漂浮、眨眼、换表情、还会时不时冒出气泡说话。无边框、置顶、半透明窗口,默认蹲在屏幕右下角。纯 Python 标准库 `tkinter`,**零依赖**。

## 功能

- **漂浮 & 蹦跳**:平时上下轻轻浮动,开心时会蹦
- **会眨眼**:随机间隔自动眨眼
- **多种表情**:idle / happy / sleepy(还会冒 Z)/ surprised / 左右看
- **说话气泡**:按时间问候(早上好 / 中午好 / 晚上好…),也会随机蹦出小台词
- **头顶火花**:旋转的 Claude 火花元素

## 运行

需要带 tkinter 的 Python 3(macOS 自带的即可):

```bash
python3 claude_pet.py
```

## 交互

| 操作 | 效果 |
| --- | --- |
| 按住左键拖动 | 把它移到桌面任意位置 |
| 双击 | 逗它开心一下 |
| 右键 | 菜单:换表情 / 说句话 / 退出 |
| `Esc` | 退出 |

## 自定义

精灵大小由 `claude_pet.py` 顶部的 `SCALE` 常量控制(想更小就调小):

```python
SCALE = 0.375   # 数值越大,精灵越大
```

绘制代码用一套逻辑坐标,`ScaledCanvas` 包装层会把坐标、线宽、字号统一按 `SCALE` 缩放,所以改这一个值就能整体放大缩小而不发糊。

配色也在文件顶部(`CLAY`、`CLAY_DK`、`CREAM`、`DARK` 等),想换主题改这几个就行。

## 开机自启(可选)

在 macOS 上用 launchd 让它登录后自动出现:把一个调用 `python3 .../claude_pet.py` 的 `.plist` 放进 `~/Library/LaunchAgents/`,再 `launchctl load -w` 即可。

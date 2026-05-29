# claude_pet

一个待在 macOS 桌面上的小精灵。Claude 橙配色,无边框、置顶、半透明窗口,默认蹲在屏幕右下角。纯 Python 标准库 `tkinter`,无任何外部依赖。

## 预览

- 橙色圆角身体 + 头顶天线
- 会定时眨眼
- 双击切换 happy / sad 表情

## 运行

需要 Python 3(macOS 自带版本即可,需带 tkinter):

```bash
python3 claude_pet.py
```

## 交互

| 操作 | 效果 |
| --- | --- |
| 拖动 | 移动精灵位置 |
| 双击 | 切换心情(happy ↔ sad) |

## 自定义

精灵大小由 `claude_pet.py` 顶部的 `SCALE` 常量控制,改大改小都行:

```python
SCALE = 1.6  # 数值越大,精灵越大
```

配色也在文件顶部:

```python
CLAUDE_ORANGE = "#D97757"
CLAUDE_DARK   = "#1F1F1F"
CREAM         = "#F5F0E8"
```

## 开机自启(可选)

在 macOS 上可以用 launchd 让它登录后自动运行:把一个调用 `python3 .../claude_pet.py` 的 `.plist` 放到 `~/Library/LaunchAgents/`,再 `launchctl load` 即可。

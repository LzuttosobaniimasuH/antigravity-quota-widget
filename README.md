# Antigravity 实时额度悬浮监控小部件 (Windows 版)

专为 Windows 平台打造的 **Google Antigravity 实时额度置顶监控插件/桌面小工具**。

悬浮显示 Antigravity 的 Gemini 与 Claude / GPT 额度分组和重置时间。

## 下载和启动

1. 在仓库页面点击 **Code → Download ZIP**，把文件完整解压到一个可写的文件夹。
2. 在 Windows 上安装带有 Tkinter 的 Python 3，并将 `python` 和 `pythonw` 加入 PATH。发布版已在 Python 3.13 环境中验证。
3. 在解压后的文件夹打开终端，安装依赖。

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. 打开 Antigravity 并登录，然后双击 `启动小工具.bat`。英文文件名入口为 `start_widget.bat`。

首次启动会使用默认窗口位置。修改窗口设置后，小部件会在当前目录生成 `config.json`。

### 创建快捷方式和开机启动

- 在解压目录运行 `python create_shortcut.py`，可创建桌面快捷方式。
- 双击 `开启开机自启.bat`，可将小部件加入 Windows 启动文件夹。取消时，在文件资源管理器地址栏输入 `shell:startup`，删除其中的 `AntigravityQuotaMonitor.lnk`。
- 快捷方式指向解压目录。移动文件夹后，请重新创建快捷方式。

### 排查问题

- 双击后没有窗口时，在解压目录运行 `python antigravity_quota.pyw` 查看错误。
- 连接失败时，确认 Antigravity 正在运行且已登录，再点击小部件的刷新按钮。
- 小部件从本机 Antigravity 语言服务读取额度。Antigravity 更新内部接口后，可能需要更新小部件。

---

## 📊 监控结构

小部件按模型额度池显示剩余百分比和预计重置时间。

### 1. ⚡ Gemini 模型池 (Gemini Models)
* **5小时滑动限额 (5-Hour Limit Remaining)**：例如 `89%`，显示重置倒计时（如 `4小时15分后重置`）。
* **每周限额 (Weekly Limit Remaining)**：例如 `98%`，显示重置倒计时（如 `6天23小时后完全刷新`）。

### 2. 🧠 Claude & GPT 模型池 (Claude and GPT models)
* **5小时滑动限额 (5-Hour Limit Remaining)**：例如 `100%`。
* **每周限额 (Weekly Limit Remaining)**：例如 `100%`。

---

## ✨ 核心特性

1. **📌 窗口始终置顶 (Always on Top)**
   * 悬浮在所有窗口之上，编码与对话中随时关注配额。
   * 点击右上角 `📌` 按钮即可开启/取消置顶。

2. **🔲 双形态视图**
   * **极简胶囊模式 (Mini Capsule)**：超轻量悬浮胶囊（仅 ~30px 高度）：
     `⚡ Gemini 89% (⏳4h15m)  ·  🧠 Claude & GPT 100%`
   * **精简卡片面板 (Expanded Card)**：展示账号、两大官方分组彩色健康度进度条与详细刷新倒计时。
   * 双击标题栏或点击 `—` / `⤢` 即可秒切。

3. **🌓 自由拖拽与透明度调节**
   * 鼠标按住窗口任意位置即可在屏幕上自由拖拽，自动记忆屏幕坐标。
   * 鼠标右键可调节透明度（100%、96% 微透、85% 半透、70% 通透），不挡代码。

4. **🔄 自动侦测与智能重连**
   * 自动嗅探本地 `language_server.exe` 进程与内部 API。
   * 支持 Antigravity 随时重启与自动重连。

---

## 🎮 操作快捷指南

| 操作 | 效果 |
| :--- | :--- |
| **鼠标左键按住拖动** | 自由移动悬浮窗到屏幕任意位置 |
| **双击顶部标题栏** | 快速在「极简胶囊模式」与「精简卡片模式」间切换 |
| **点击 `📌` 图标** | 切换是否始终置顶 |
| **点击 `—` 或 `⤢` 图标** | 折叠为极简胶囊 / 展开为精简卡片 |
| **点击 `🔄` 图标** | 立即向本地服务请求刷新最新配额 |
| **鼠标右键点击窗口** | 弹出功能菜单（切换模式、调整透明度、切换刷新频率、退出） |
| **点击 `✕` 图标** | 退出监控小工具 |

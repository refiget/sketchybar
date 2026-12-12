# SketchyBar

[English](README.md) · 简体中文

![状态栏实拍，微信左侧有五个深绿色工位](previews/current-bar.png)

## Codex 员工工位

从 zsh 启动交互式 Codex CLI，空位的 VACANT 挂牌向上翻起，机械爪从 20 名员工中放下一位。退出 CLI 时，机械爪把员工夹走，挂牌落下来轻摆两次。旁边的员工留在原位。

| 入场 | 退场 |
| --- | --- |
| ![左起第二格的挂牌收起，机械爪放下员工](previews/codex-monitor/arrival.gif) | ![员工挥手告别，机械爪夹走员工，挂牌落下](previews/codex-monitor/departure.gif) |

看左起第二格。员工思考时，桌沿亮起蓝条，调用工具时变成琥珀色，需要你回应时变成红色。任务完成后，员工短暂庆祝，再回到待机状态。

![员工从思考、工作、等待到完成的连续动作](previews/codex-monitor/states.gif)

每屏默认最多 5 个工位，每格 37 pt。修改 [codex-monitor.json](codex-monitor.json) 中的 `max_slots` 可以调整上限。点击 OpenAI 标志可以查看所有实例及其工作目录，包括折叠在 `+N` 里的实例。下图使用示例路径。

<img src="previews/codex-monitor/menu.png" width="410" alt="原生菜单中的空闲、工作和等待状态">

[工位状态与 Hook 配置](docs/codex-monitor.md) · [交互式工位预览](presets/codex-monitor/arcade.html)

## 勿扰模式

开启 macOS 勿扰时，淡紫色从聚焦应用图标旁的笔迹起点向右扫过，依次经过笔尖和笔帽。机械臂夹走微信，把月牙放入原来的槽位。退出勿扰时，荧光笔沿同一方向恢复黄绿色，机械臂夹走月牙并放回微信。

### 进入勿扰

![荧光笔从左向右变成淡紫色，机械臂夹走微信并放入月牙](previews/focus/enter.gif)

### 退出勿扰

![荧光笔恢复黄绿色，机械臂夹走月牙并放回微信](previews/focus/exit.gif)

## 使用这套配置

1. 将本目录放在 `~/.config/sketchybar/`，保留 `sketchybarrc` 和插件的可执行权限。所需软件、字体和权限见“本机依赖与维护”。
2. Space 页签读取 yabai 的窗口数据。若要复现焦点事件、空 Space 重排和快捷键，还需配套的 `~/.config/yabai/` 配置及 Keyboard Maestro 的 **Yabai Keys** 宏组。淡紫色窗口边框由 `~/.config/borders/` 单独配置。
3. 先启动 yabai。首次启动菜单栏时，运行 `brew services start sketchybar`。菜单栏已在运行时，用 `sketchybar --reload` 加载配置。运行 `./preview --open` 可以截下当前菜单栏并打开图片。

## 配置入口

| 想改什么 | 文件 | 实际职责 |
|---|---|---|
| 菜单栏全局设置、刷新周期 | [sketchybarrc](sketchybarrc) | 定义栏高、事件和后台更新项，最后调用显示器布局脚本 |
| 笔身、笔帽、输入法、右侧间距 | [plugins/notch](plugins/notch) | 按显示器创建组件，读取内建屏刘海两侧可用区域，选择图标大小 |
| Space、应用图标、聚焦标题 | [plugins/windows](plugins/windows) | 同一个应用在每个 Space 只显示一次。高亮当前页签，显示聚焦窗口的图标，标题过长时截断 |
| 纸面、斜角页签、固定笔迹 | [plugins/highlighter.py](plugins/highlighter.py) | 按尺寸生成并缓存像素背景。应用图标另画在前景 |
| Space 切换、空位重排 | [../yabai/spaces.py](../yabai/spaces.py) | Keyboard Maestro 的切换宏和 yabai 后台事件共用此入口 |
| 窗口规则、预留高度、事件注册 | [../yabai/yabairc](../yabai/yabairc) | BSP 平铺、浮动例外、显示器与窗口事件 |
| 窗口边框 | [../borders/bordersrc](../borders/bordersrc) | 当前窗口为 3 pt 淡紫色圆角边框，非活动窗口边框透明 |

[previews](previews) 存放实机 PNG 和使用静态数据的 HTML 样式稿。[icons](icons) 存放当前菜单栏使用的素材及其可编辑源稿。[presets](presets) 存放当前 Codex 动画素材和历史设计，包括旧图标、放映机和机车方案。Things、音乐和文件传输只出现在设计示例里。

运行 `./preview --workers --open` 可审核固定四人场景。左起第二格依次演示七种状态。每个工位用 74 × 60 像素渲染，在审核页按 37 × 30 CSS 像素显示。用 `./preview --workers /tmp/workers.gif` 可导出同一场景。

切换显示器后，运行 `./tools/check-layout` 检查各屏幕上微信、Wi-Fi、电池的实际边界。迁移素材后，运行 `./tools/check-assets` 检查 README 和预览页中的本地链接，并读取按编号加载的员工原画和动画帧。

## 导出当前样式

运行 `~/.config/sketchybar/preview --open` 截取当前显示的整栏并打开 PNG。默认保存到配置目录的 `previews/`，文件名带时间。画面会包含当时可见的窗口标题和状态图标。

要把图片存到桌面，运行 `~/.config/sketchybar/preview ~/Desktop/sketchybar.png`。用 `--display 2` 选择第二块屏幕，编号见 `sketchybar --query displays` 的 `arrangement-id`。截图需要屏幕录制权限。



## 右侧组件与更新时机

| 组件 | 数据来源和刷新 | 可见行为 |
|---|---|---|
| [Codex 工位](plugins/codex-monitor) | 接收 Hook 事件，每秒查询一次进程。 | [播放器](plugins/codex-gear)每秒检查 15 次，画面变化时才重绘。 |
| [微信](plugins/wechat) | 每秒通过 `lsappinfo` 查询微信应用角标。 | 灰色表示微信未运行，绿色表示角标为空，红点表示有角标。 |
| [Wi‑Fi](plugins/wifi) | 用 CoreWLAN 读取 Wi‑Fi 开关和信号强度，每 30 秒刷新，切换网络或唤醒时也会刷新。 | 按开关和信号强度切换像素图标。 |
| [电池](plugins/battery) | 用 `pmset -g batt` 读取电量和充电状态，每 60 秒更新，供电变化或唤醒时也会更新。 | 显示电量百分比，充电时显示闪电。 |
| [时钟](plugins/clock) | 每 30 秒读取本地时间，日期格式使用 C locale | 英文星期和月份，24 小时制。每个数字占固定宽度，换分钟时整栏不会挪动。系统时间进入下一分钟时，菜单栏可能要到下次刷新才跟着变 |

状态组件使用本地像素图标。运行截图预览时需要屏幕录制权限。

## 本机依赖与维护

本机是 Apple Silicon Mac，Homebrew 装在 `/opt/homebrew`。已核对的软件和字体包括 SketchyBar 2.24.1、yabai 7.1.25、JankyBorders、Keyboard Maestro 和 Chakra Petch Medium / Bold。脚本用到 zsh、系统 Python 3、jq 和 Apple 命令行开发工具。首次使用原生图标工具时，脚本会用 clang 编译；源码更新后会重新编译。部分脚本直接引用 Homebrew 的绝对路径。

yabai 需要辅助功能权限。配置在启动及 Dock 重启时执行 `sudo -n /opt/homebrew/bin/yabai --load-sa`，依赖本机对这条命令的免密授权和可用的 scripting addition。新机器上的系统权限、字体和 Keyboard Maestro 宏均需独立配置。

SketchyBar 和 Borders 由 Homebrew 管理，yabai 有自己的 launchd 服务。下面前五条命令用来查状态，最后一条会重载菜单栏。

```sh
brew services list
launchctl print "gui/$(id -u)/com.asmvik.yabai"
yabai -m query --spaces index,display,windows,has-focus
sketchybar --query displays
sketchybar --query bar
sketchybar --reload
```

修改 `sketchybarrc` 后需要重载菜单栏。修改 `yabairc` 后可用 `yabai --restart-service` 重新运行配置。只改 `spaces.py`，下次触发宏就会用到新代码。改完边框样式，运行 `~/.config/borders/bordersrc` 即可生效。

运行缓存集中在 `~/Library/Caches/sketchybar/`，包括应用像素图标、笔迹与页签、生成的状态图标、原生助手和 `space-tabs.json`。Space 切换和后台整理另外共用 `~/Library/Caches/yabai-spaces.lock`。某个图标显示异常时，先查对应的菜单栏项目和错误日志。保留缓存，可以对照该项目加载的图片和屏幕上实际显示的图标。

```sh
# 名称中的 1 是 SketchyBar 的显示器排列编号，可从 --query displays 查到。
sketchybar --query status.1.wechat
sketchybar --query status.1.battery
tail -n 40 /opt/homebrew/var/log/sketchybar/sketchybar.err.log
tail -n 40 "/tmp/yabai_${USER}.err.log"
```

## 附录：员工图鉴

[![20 名员工的正面工位，左上角为员工编号](previews/codex-monitor/workers.png)](presets/codex-monitor/employees.html)




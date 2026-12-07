# SketchyBar

[English](README.md) · 简体中文

![内建屏实拍，右侧网格纸上显示 Codex 员工传送带与微信](previews/current-bar.png)

## Codex 员工传送带

从 zsh 启动一个交互式 Codex CLI，右侧网格纸上的 OpenAI 机器就送出一名员工。每个实例从 20 名员工和 20 种深色卡片中随机分配形象，在本次会话中保持一致。工作时，工位牌变成琥珀黄，员工保持静止，脚下的黄黑斜纹沿传送带向左移动。空闲时卡片恢复原色，等待你回应时显示红色问号。工作中的实例退出时，机械手一下降，斜纹就消失。机械手夹走卡片后，其余员工沿传送带补位。

| 新增实例 | 退出实例 |
| --- | --- |
| ![新员工从机器进入传送带](previews/codex-monitor/arrival.gif) | ![机械手夹走员工，剩余卡片补位](previews/codex-monitor/departure.gif) |

点击 OpenAI 标志，可以按启动顺序查看所有员工及其工作目录，包括传送带上放不下的实例。点击外部即可收起。下图使用示例路径。

![点击标志展开员工和目录列表，再点击外部收起](previews/codex-monitor/menu.gif)

### 工位状态

| 工作中（Working） | 空闲（Idle） |
| --- | --- |
| ![黄牌员工，脚下是黄黑斜纹](previews/codex-monitor/working.png) | ![同一名员工恢复深色工位牌和普通传送带](previews/codex-monitor/idle.png) |

### 员工图鉴

[![传送带的 20 名员工，图下编号对应原画文件名](previews/codex-monitor/workers.png)](icons/codex-monitor/workstations)

[查看工位状态、Rex 接入与 tmux Hook 配置位置](docs/codex-monitor.md)

[员工原画与传送带素材](icons/codex-monitor)、[展示 GIF](previews/codex-monitor) 和[早期设计稿](presets/codex-monitor) 可分别浏览。

20 位员工的动作 GIF 按编号归档为[眨眼](presets/codex-monitor/workstations-actions/blink)和[低头](presets/codex-monitor/workstations-actions/nod)两组，可在[动作审核页](previews/codex-monitor/employee-actions-review.html)并排播放。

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

[previews](previews) 存放实机 PNG 和使用静态数据的 HTML 样式稿。[icons](icons) 存放当前菜单栏使用的素材及其可编辑源稿。[presets](presets) 存放待用素材和历史设计，包括旧图标、放映机和机车方案。Things、音乐和文件传输只出现在设计示例里。

运行 `./preview --workers --open` 可审核固定四人场景。最左侧员工从空闲进入工作，随后被夹走。每个工位用 74 × 60 像素渲染，在审核页按 37 × 30 CSS 像素显示。用 `./preview --workers /tmp/workers.gif` 可导出同一场景。

切换显示器后，运行 `./tools/check-layout` 检查各屏幕上微信、Wi-Fi、电池的实际边界。迁移素材后，运行 `./tools/check-assets` 检查 README 和预览页中的本地链接，并读取按编号加载的员工原画和动画帧。

## 导出当前样式

运行 `~/.config/sketchybar/preview --open` 截取当前显示的整栏并打开 PNG。默认保存到配置目录的 `previews/`，文件名带时间。画面会包含当时可见的窗口标题和状态图标。

要把图片存到桌面，运行 `~/.config/sketchybar/preview ~/Desktop/sketchybar.png`。用 `--display 2` 选择第二块屏幕，编号见 `sketchybar --query displays` 的 `arrangement-id`。截图需要屏幕录制权限。



## 右侧组件与更新时机

| 组件 | 数据来源和刷新 | 可见行为 |
|---|---|---|
| [微信](plugins/wechat) | 每秒查询微信菜单栏项目的窗口编号和尺寸。编号和尺寸都与记录相符时，可以沿用缓存。红点出现或消失时，图标大小可能不变，因此通常每 5 秒重新取图确认。连续取图失败时，间隔最长会延至 30 秒 | 绿色表示没有消息提示，系统图标出现未读数字或红点时，微信图标右上角就亮红点。灰色只表示系统菜单栏里找不到微信图标，登录状态仍需到微信里确认 |
| [Wi‑Fi](plugins/wifi) | 从控制中心的 WiFi 菜单栏项目取图，每 30 秒刷新一次，切换网络或唤醒时也会刷新 | 将系统图标转成像素图，热点图标也沿用系统样式 |
| [电池](plugins/battery) | 用 `pmset -g batt` 读取电量，每 60 秒更新一次，供电变化或唤醒时也会更新。第一次遇到某种状态组合时才采集对应的系统图标 | 缓存按供电来源、充电阶段、电量、电源模式和外观区分。内建刘海屏用 22 px，普通屏用 16 px。即使新图采集失败，百分比仍可先更新 |
| [时钟](plugins/clock) | 每 30 秒读取本地时间，日期格式使用 C locale | 英文星期和月份，24 小时制。每个数字占固定宽度，换分钟时整栏不会挪动。系统时间进入下一分钟时，菜单栏可能要到下次刷新才跟着变 |

系统图标采集使用 ScreenCaptureKit，需要屏幕录制权限。菜单栏自动隐藏、电脑刚从睡眠中唤醒或权限异常时，取图可能超时，也可能只取到透明画面。这时会继续显示上一次取到的图标。第一次取图就失败时，对应位置可能暂时空白。微信插件只看菜单栏图标，不读取消息正文。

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

运行缓存集中在 `~/Library/Caches/sketchybar/`，包括应用像素图标、笔迹与页签、最近一次成功采集的系统图标、原生助手和 `space-tabs.json`。Space 切换和后台整理另外共用 `~/Library/Caches/yabai-spaces.lock`。某个图标显示异常时，先查对应的菜单栏项目和错误日志。保留缓存，可以对照该项目加载的图片和屏幕上实际显示的图标。

```sh
# 名称中的 1 是 SketchyBar 的显示器排列编号，可从 --query displays 查到。
sketchybar --query status.1.wechat
sketchybar --query status.1.battery
tail -n 40 /opt/homebrew/var/log/sketchybar/sketchybar.err.log
tail -n 40 "/tmp/yabai_${USER}.err.log"
```

截至 2026‑12‑05，已在本机内建屏核对服务、宏绑定、整栏重载、页签和状态图标。切换 Space 的实测耗时随系统负载变化。外接屏热插拔和微信登录、退出的完整流程还需要实机验证。

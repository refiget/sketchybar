# Codex 员工工位

监控按 PID 和启动时间识别从 zsh 启动的交互式 Codex CLI。切换 macOS Space 或在同一个 CLI 中切换会话时，员工身份保持不变。[实例身份的设计决定](adr/0001-codex-cli-instance.md)

![当前状态栏上的固定工位和 OpenAI 入口](../previews/current-bar.png)

## 动画与状态

| 入场 | 退场 |
| --- | --- |
| ![挂牌翻起，机械爪放下员工](../previews/codex-monitor/arrival.gif) | ![机械爪夹走员工，空位挂牌落下](../previews/codex-monitor/departure.gif) |

![左起第二格依次演示思考、工作、等待和完成](../previews/codex-monitor/states.gif)

| 状态 | 触发条件 | 显示 |
| --- | --- | --- |
| 入场 | 新实例进入可见工位 | 挂牌收起，机械爪放下员工 |
| 待机 | 会话启动、中断、空回复或完成动作结束 | 眨眼、微笑或整理仪容 |
| 思考 | 提交问题、工具调用结束 | 蓝色桌沿，托腮思考 |
| 工作 | 开始调用工具，或 Rex 上报忙碌 | 琥珀色桌沿，敲键或查看屏幕 |
| 等待 | 请求审批、提问工具、末条回复识别为追问，或 Rex 上报阻塞 | 红色桌沿，员工摊手 |
| 完成 | 忙碌或等待后正常结束 | 短暂庆祝，回到待机 |
| 退场 | 实例退出 | 员工挥别，机械爪夹走员工，挂牌落下 |

未绑定且没有 Rex 状态的实例显示灰色桌沿。每名员工有七种状态，每种状态有三套动作。进入状态时，[播放器的动作逻辑](../plugins/codex_arcade.py)按实例身份和进入次数选择版本。重复收到同一状态时继续播放。

打开本地的[工位演示](../presets/codex-monitor/arcade.html)可以点击任意工位切换进退场。[员工图鉴](../presets/codex-monitor/employees.html)可以逐一查看 20 名员工的动作。

### Rex、Codex Hook 与 tmux

直接运行 `codex` 或 `codex resume` 即可。员工身份跟随 CLI 进程。监控无需专用 zsh alias。

- **Rex 窗格**：Codex 通过 OSC 7501 向 Rex 上报状态。[监控脚本](../plugins/codex-monitor) 的 `worker_state()` 调用 `rex block call … program_status`，用返回的 PID 和进程名匹配员工。`blocked` 和已绑定的待答问题优先显示等待。`working` 通常显示工作，已绑定的 Hook 上报思考时显示思考。共享 daemon 下无法绑定会话时，Rex 仍能独立提供忙闲、阻塞和完成状态。

- **Codex Hook**：事件订阅在用户配置 `~/.codex/hooks.json`，处理入口是 `plugins/codex-monitor hook`。这些事件按 `session_id` 记录，适用于不同终端。如果能从 Hook 的进程祖先确认 CLI（例如显式使用官方 `--no-daemon`），监控会绑定实例。共享 daemon 下 Hook 可能只记录会话事件；此时 Rex 仍可独立提供工位状态。
- **tmux**：目前 `register()` 通过 `tmux list-panes` 按 TTY 查找窗格和工作目录。要接入 tmux 自身的窗格事件，在本机的 `~/.tmux.conf` 注册 tmux hook，在 `plugins/codex-monitor` 接收事件、匹配窗格与 CLI，并通知 SketchyBar 刷新。窗格创建和关闭只能说明窗格的寿命；工作和等待状态还需要可归属的 Codex 工作状态。若只调整 Codex 上报哪些事件，改 `~/.codex/hooks.json`。

### 本机代理与日志核对

本机的交互式 zsh 从 `~/.config/zsh/conf.d/21_aliases_workflow.conf` 加载 `codex` 别名，调用官方 CLI 时设置 `HTTP_PROXY` 和 `HTTPS_PROXY`。两个变量的本机值均为 `http://127.0.0.1:7890`。需要调整代理地址时，在这条别名中修改即可。SketchyBar 的工位识别独立于网络代理。

排查模型请求超时时，先在启动 Codex 的终端运行 `type codex`。直接执行 `/opt/homebrew/bin/codex` 会跳过别名，只继承当前环境。要让这类直调测试使用与别名相同的代理，可运行：

```sh
HTTP_PROXY=http://127.0.0.1:7890 HTTPS_PROXY=http://127.0.0.1:7890 /opt/homebrew/bin/codex --no-daemon
```

核对 Rex 状态时，在另一个窗格运行 `rex block call -s BLOCK -b BLOCK program_status`，将两处 `BLOCK` 替换为目标窗格 ID。对照返回的 `owner.pid` 和 `state`。核对 Hook 时，在监控日志中按同一 PID 查找 `UserPromptSubmit`、`Stop` 或 `Interrupt`。Rex 轮询得到的状态不会逐条写入 Hook 日志。

## 排列与截断

从 OpenAI 标志向左分配空位。实例退出时，其他员工保持原位。在 [codex-monitor.json](../codex-monitor.json) 里修改 `max_slots` 可以调整每屏工位上限，默认值为 5。实际格数取可用空间和配置上限中的较小值。

每屏单独计算容量。内建屏与外接屏都从右刘海笔帽右缘量到 OpenAI 入口左缘。无实体刘海时，按菜单栏高度等比绘制中央黑色笔身、左笔尖和右笔帽。每个完整工位占 37 pt，余宽不计。首次无测量值时预留 5 个工位，之后按显示器 UUID 缓存容量。空间缩小时立即收紧，扩容需连续两次测得同一工位数，坐标暂缺时沿用缓存。超出容量时，最左边一个工位留给余页签，其余工位显示较新的实例。例如容量为 5 时，6 个实例显示为「+2」和 4 名员工。容量为零时只保留入口。弹窗列出全部实例。

## 实例列表

点击 OpenAI 入口打开 macOS 原生菜单，失去焦点时收起。列表按启动时间从早到晚列出所有运行实例，包括折叠在余数标签里的实例。每行显示透明底员工原画和工作目录，使用与信息组件相同的 Chakra Petch Bold 字体，末级目录提亮。弹层居中对齐入口下沿，靠近屏幕边缘时内移，家目录简写为 `~`。打开列表时读取员工状态：工作中用黄字，等回复加红色下划线，未绑定用灰字，空闲留白。列表仅供查看。

<img src="../previews/codex-monitor/menu.png" width="410" alt="使用示例目录的员工菜单">

### 员工头像对齐

弹窗每行预留 54 × 38 pt 的透明框。先裁掉员工素材的透明边缘，再等比缩放到 108 × 76 px 以内。以脸部中心对齐框的竖直中线，整张素材垂直居中。桌面和杯子可以偏向一侧。

下表记录缩放后素材左上角相对框左上角的位置，单位为 2× 素材像素。全部 20 张素材缩放后都高 76 px，因此纵坐标均为 0。

| 员工编号 | 01 | 02 | 03 | 04 | 05 | 06 | 08 | 09 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 横坐标 | 14 | 21 | 8 | 18 | 14 | 8 | 19 | 23 | 21 |

| 员工编号 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 横坐标 | 31 | 24 | 26 | 29 | 33 | 26 | 26 | 27 | 16 | 26 | 30 |

运行时按员工编号读取 `plugins/codex_conveyor.py` 的 `PORTRAIT_LEFT`。新实例优先从在场员工尚未使用的编号中随机抽取，并写入 SQLite，工位、退出动画与弹窗共用它。20 张脸都已使用后允许重复。注册、hook 状态变化与退出的调试日志位于 `~/Library/Logs/sketchybar/codex-monitor.log`。新增员工素材时，在同一尺寸的框内校准脸部位置，再把编号和横坐标加入表中。

## 素材与播放

[制作记录](../presets/codex-monitor/employee-animation.md)介绍母稿、人物对齐和显示器遮挡。[播放器](../plugins/codex-gear)以 15 Hz 采样，只在动作帧或布局变化时重新合成画面。工位使用 70 × 49 的员工小图，挂牌和机械爪直接读取 [arcade](../presets/codex-monitor/arcade) 中的 `@2x` 素材。

运行 `./preview --workers --open` 查看固定场景，或用 `./preview --workers /tmp/workers.gif` 导出动画。

## 旧版传送带设计记录

以下待办和样稿保留了改用固定工位前的设计思路。

### 后续设计

- 在实际网格纸上预览间距，可从 4 pt 开始试排。最终间距和可见数量由实际布局决定。
- 核实本机 Codex CLI 的 hook 如何覆盖状态转换，尤其是审批解除、中断、出错，以及如何区分普通文字追问和已完成的回复。单凭一轮结束无法区分后两者。

### 设计待办

- [x] 接入 [Clock in / Clock out 原尺寸预览](../previews/codex-monitor/shift-motion.html)。开工时黄底升起并启动底边跑纹，收工时跑纹立即消失、底色恢复。两段过渡均保持人物和桌面的像素与位置一致。
- [ ] **Returning employee** — 恢复同一个 Codex 会话时沿用原员工头像，即使工位顺序发生变化。
- [ ] **Project crews** — 同一项目目录的员工空闲时共用工牌底色，各自保留原头像。
- [ ] **Waiting badge** — 从 Working 转为 Waiting 时停止底边跑纹，保留人物和桌面。用原尺寸对照确认等待色能与空闲工牌区分，当前候选为暗红色。

[查看这三个员工设计的原尺寸对照](../previews/codex-monitor/on-the-belt.html)

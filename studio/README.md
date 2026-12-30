# Studio · SketchyBar

[应用字形提示词](PROMPT.md) · [状态图标](assets/status/) · [应用母稿](assets/apps/)

![左侧 Space 实拍](previews/actual.png)

![右侧状态实拍](previews/status.png)

![空桌面和未收录应用示例](previews/demo.png)

第三张里，3 号的「口」表示空桌面，4 号的窗口表示已有应用但尚无专属图标。

## 运行

入口为仓库根目录的 `sketchybarrc`。使用 Apple Silicon 的 Homebrew 路径，依赖 SketchyBar、yabai、librsvg 提供的 rsvg-convert、Xcode Command Line Tools 和 Chakra Petch Bold。首次启动自动编译 status.m，按需渲染 SVG。缓存位于 `~/Library/Caches/sketchybar/studio/`，不依赖设计项目或网页服务。

从配置仓库根目录执行以下命令。

- `python3 studio/studio.py check` 检查屏幕、布局、状态和母稿。SketchyBar 与 yabai 需要已运行。
- `python3 studio/studio.py events` 刷新图标和布局。
- `sketchybar --reload` 在修改启动参数后重新加载。
- `./preview /tmp/studio.png` 从 Mac 图形会话截取实际状态栏。

## 素材约定

- 应用以 yabai 的 app 名命名，两个 PDF Reader 共用一份。绘制规范见 [PROMPT.md](PROMPT.md)。空桌面和未收录应用分别用 `empty.svg` 和 `window.svg`。
- SVG 的 viewBox 宽度为两倍像素宽度。PNG 按内容摘要命名，替换母稿后自动换用新图，不用修改索引。手动修改缓存不会更新母稿。
- 状态栏高亮和时钟为 4 pt 圆角。Wi-Fi 的 0 表示断开，1 至 5 为信号等级。消息显示系统勿扰、未运行、空闲或未读状态。电池以 battery.svg 中的 charge 矩形显示 0–100%，低电量阈值为 20%。
- 仅提交母稿、代码和裁剪后的局部预览。带标题的实拍、历史方案和配置备份仅存本地。

# SketchyBar

[English](README.md) · 简体中文

![Studio 状态栏预览，左侧为七个桌面与应用字形，右侧为消息、网络、电量、日期、输入法和时钟](studio/bar.svg)

## Studio

每个桌面里的同一应用只显示一次。点击编号或图标即可切换桌面，琥珀色标出当前桌面。空心方框表示空桌面，小窗口表示尚未收录的应用。

右侧依次显示微信、Wi-Fi、电量、日期、输入法和时间。微信未读时显示琥珀色气泡，勿扰时优先显示弯月。

### 应用字形

<img src="studio/assets/apps/Firefox.svg" width="24" height="24" alt="Firefox"> <img src="studio/assets/apps/Emacs.svg" width="24" height="24" alt="Emacs"> <img src="studio/assets/apps/Rex.svg" width="24" height="24" alt="Rex"> <img src="studio/assets/apps/kitty.svg" width="24" height="24" alt="kitty"> <img src="studio/assets/apps/Obsidian.svg" width="24" height="24" alt="Obsidian"> <img src="studio/assets/apps/WeChat.svg" width="24" height="24" alt="WeChat"> <img src="studio/assets/empty.svg" width="24" height="24" alt="empty"> <img src="studio/assets/window.svg" width="24" height="24" alt="window">

[应用母稿](studio/assets/apps/) · [状态符号](studio/assets/status/) · [补图提示词](studio/PROMPT.md) · [维护说明](studio/README.md)

### 启动 Studio

将仓库放在 `~/.config/sketchybar/`。配置使用 Apple Silicon 的 Homebrew 路径，依赖 SketchyBar、yabai、librsvg、Xcode Command Line Tools 和 Chakra Petch Bold。先启动 yabai，再运行 `brew services start sketchybar`。如果状态栏已运行，使用 `sketchybar --reload`。

在仓库根目录运行 `python3 studio/studio.py check` 检查布局和素材。运行 `./preview --open` 可截取并打开实拍图，截图需要屏幕录制权限。

# SketchyBar

English · [简体中文](README.zh-CN.md)

![Studio SketchyBar with seven Spaces, app glyphs, Wi-Fi, battery and clock](studio/bar.svg)

## Studio

Each app appears once per Space. Click a number or glyph to switch Spaces. Amber marks the active Space. A square denotes an empty Space and a small window denotes an unmapped app.

The right side shows WeChat, Wi-Fi, battery level, date, input source and time. An amber bubble marks unread messages. A crescent takes its place during Do Not Disturb.

### App glyphs

<img src="studio/assets/apps/Firefox.svg" width="24" height="24" alt="Firefox"> <img src="studio/assets/apps/Emacs.svg" width="24" height="24" alt="Emacs"> <img src="studio/assets/apps/Rex.svg" width="24" height="24" alt="Rex"> <img src="studio/assets/apps/kitty.svg" width="24" height="24" alt="kitty"> <img src="studio/assets/apps/Obsidian.svg" width="24" height="24" alt="Obsidian"> <img src="studio/assets/apps/WeChat.svg" width="24" height="24" alt="WeChat"> <img src="studio/assets/empty.svg" width="24" height="24" alt="empty"> <img src="studio/assets/window.svg" width="24" height="24" alt="window">

[SVG originals](studio/assets/apps/) · [Status symbols](studio/assets/status/) · [Drawing guide](studio/PROMPT.md) · [Studio notes](studio/README.md)

### Run Studio

Place this repository at `~/.config/sketchybar/`. The configuration expects Apple Silicon Homebrew paths, SketchyBar, yabai, librsvg, Xcode Command Line Tools and Chakra Petch Bold. With yabai running, start SketchyBar with `brew services start sketchybar` or reload it with `sketchybar --reload`.

Run `python3 studio/studio.py check` from the repository root to verify the layout and artwork. Use `./preview --open` to capture the bar. Screen Recording permission is required for capture.

# SketchyBar

English · [简体中文](README.zh-CN.md)

![Live bar with Space tabs and the Codex conveyor beside WeChat](previews/current-bar.png)

## Codex worker conveyor

Start an interactive Codex CLI from zsh and the OpenAI machine sends a worker onto the graph-paper strip. Each instance keeps a randomly assigned portrait and card color from a set of 20 workers and 20 dark colors. While Codex works, the card turns amber and yellow-and-black stripes move left along the belt beneath it. The portrait stays still. Idle cards use their assigned colors, and a red question mark appears when Codex needs your input. When a working instance exits, the stripes disappear as the claw descends. The claw lifts the card and the remaining workers slide into place.

| Instance starts | Instance exits |
| --- | --- |
| ![A new worker rolls out of the machine](previews/codex-monitor/arrival.gif) | ![The claw lifts a worker and the remaining cards close the gap](previews/codex-monitor/departure.gif) |

Click the OpenAI logo to see every worker and working directory in launch order, including instances beyond the visible belt. Click outside to dismiss the list. The preview uses example paths.

![Clicking the logo opens the worker list, then clicking outside closes it](previews/codex-monitor/menu.gif)

### Worker states

| Working | Idle |
| --- | --- |
| ![Amber card with a striped belt](previews/codex-monitor/working.png) | ![The same worker on its assigned dark card](previews/codex-monitor/idle.png) |

[Worker states, Rex integration, and tmux hook configuration (Chinese)](docs/codex-monitor.md)

## Do Not Disturb

When macOS enters Do Not Disturb, lavender sweeps from the focused app along the highlighter stroke to the nib and cap. The conveyor claw lifts WeChat and lowers a crescent moon into the same slot. When Do Not Disturb ends, the original color sweeps back in the same direction and the claw puts WeChat back.

### Entering Do Not Disturb

![The highlighter turns lavender from left to right as the claw swaps WeChat for the moon](previews/focus/enter.gif)

### Leaving Do Not Disturb

![The highlighter returns to yellow-green as the claw swaps the moon for WeChat](previews/focus/exit.gif)

## Setup

1. Place this directory at `~/.config/sketchybar/`. Keep `sketchybarrc` and the plugins executable. See [Dependencies and maintenance](#dependencies-and-maintenance) for software, fonts, and permissions.
2. The Space tabs read window data from yabai. To reproduce focus handling, empty Space reordering, and keyboard shortcuts, you also need the companion `~/.config/yabai/` configuration and the **Yabai Keys** macro group for Keyboard Maestro. The lavender window borders have their own configuration in `~/.config/borders/`.
3. Start yabai first. Run `brew services start sketchybar` to start the bar for the first time, or `sketchybar --reload` to load the configuration into a running bar. Run `./preview --open` to capture the bar and open the image.

## Where to make changes

| What to change | File | What it controls |
|---|---|---|
| Bar settings and refresh intervals | [sketchybarrc](sketchybarrc) | Sets the bar height, registers events and background items, then calls the display layout script. |
| Pen body, cap, input source, and right-side spacing | [plugins/notch](plugins/notch) | Creates items per display and chooses icon sizes based on the available space on either side of the built-in display’s notch. |
| Spaces, app icons, and the focused window title | [plugins/windows](plugins/windows) | Shows each app once per Space, highlights the active tab, and displays the focused window’s icon and truncated title. |
| Paper, angled tabs, and the fixed highlighter stroke | [plugins/highlighter.py](plugins/highlighter.py) | Generates and caches pixel backgrounds by size. App icons are drawn in the foreground. |
| Space switching and empty Space reordering | `~/.config/yabai/spaces.py` | Handles both Keyboard Maestro switching macros and yabai background events. |
| Window rules, reserved space, and event registration | `~/.config/yabai/yabairc` | Configures BSP tiling, floating exceptions, and display and window events. |
| Window borders | `~/.config/borders/bordersrc` | Gives the active window a rounded, 3 pt lavender border. Inactive borders are transparent. |

[Previews](previews) contains screenshots from the live bar and HTML mockups with static data. [Icons](icons) holds the artwork used by the current bar and its editable sources. [Presets](presets) holds unused alternatives and earlier designs, including the projector, locomotive, and previous icon sets. Things, music, and file transfers appear only in the design mockups.

For a repeatable four-worker review, run `./preview --workers --open`. The leftmost worker goes from idle to working and then leaves. The page displays each 74 × 60 pixel slot at 37 × 30 CSS pixels. To export the same scene, run `./preview --workers /tmp/workers.gif`.

After switching displays, run `./tools/check-layout` to check the live WeChat, Wi-Fi and battery bounds on each screen. After moving artwork, run `./tools/check-assets` to check local README and preview links and decode the numbered worker and animation assets.

## Capture the live bar

Run `~/.config/sketchybar/preview --open` to capture the full bar and open the PNG. The script saves timestamped images in `previews/` by default. Each capture includes the window title and status icons visible at that moment.

To save to the desktop, run `~/.config/sketchybar/preview ~/Desktop/sketchybar.png`. Use `--display 2` for the second display. Display numbers correspond to the `arrangement-id` values in `sketchybar --query displays`. Capturing the bar requires Screen Recording permission.

## Right-side items

| Item | Data source and refresh | What you see |
|---|---|---|
| [WeChat](plugins/wechat) | Queries WeChat’s application badge with `lsappinfo` every second. | Gray means WeChat is closed. Green means the badge is empty. A red dot indicates a badge. |
| [Wi-Fi](plugins/wifi) | Reads Wi‑Fi power and signal strength through CoreWLAN every 30 seconds, on network changes, and on wake. | The pixel icon reflects power and signal strength. |
| [Battery](plugins/battery) | Reads the charge level and charging state with `pmset -g batt` every 60 seconds, on power changes, and on wake. | Shows the percentage and a lightning bolt while charging. |
| [Clock](plugins/clock) | Reads local time every 30 seconds and formats the date using the C locale. | English weekday and month names with a 24-hour clock. Fixed-width digits keep the bar steady when the minute changes. A new minute may appear at the next refresh. |

The status items render local pixel icons. Screen Recording permission is needed when using the screenshot preview.

## Dependencies and maintenance

This setup runs on an Apple Silicon Mac with Homebrew at `/opt/homebrew`. The local setup was checked with SketchyBar 2.24.1, yabai 7.1.25, JankyBorders, Keyboard Maestro, and Chakra Petch Medium and Bold. The scripts use zsh, the system Python 3, jq, and Apple’s Command Line Tools. They compile the native icon helpers with clang on first use and rebuild them when the source changes. Some scripts use absolute Homebrew paths.

yabai needs Accessibility permission. On startup and whenever the Dock restarts, the configuration runs `sudo -n /opt/homebrew/bin/yabai --load-sa`. This requires a working scripting addition and passwordless sudo for that command. On a new Mac, configure system permissions, fonts, and Keyboard Maestro macros separately.

Homebrew manages SketchyBar and Borders. yabai runs as a separate launchd service. The first five commands below inspect the current state. The last reloads the bar.

```sh
brew services list
launchctl print "gui/$(id -u)/com.asmvik.yabai"
yabai -m query --spaces index,display,windows,has-focus
sketchybar --query displays
sketchybar --query bar
sketchybar --reload
```

Reload the bar after editing `sketchybarrc`. After editing `yabairc`, run `yabai --restart-service` to run the configuration again. Changes to `spaces.py` take effect the next time a macro calls it. To apply border changes, run `~/.config/borders/bordersrc`.

Runtime files live in `~/Library/Caches/sketchybar/`, including pixel app icons, strokes and tabs, rendered status icons, native helpers, and `space-tabs.json`. Space switching and background reordering share a separate lock at `~/Library/Caches/yabai-spaces.lock`. If an icon looks wrong, inspect the corresponding bar item and its error log. Keeping the cache lets you compare the loaded image with the icon on screen.

```sh
# The 1 in each item name is the display arrangement ID from --query displays.
sketchybar --query status.1.wechat
sketchybar --query status.1.battery
tail -n 40 /opt/homebrew/var/log/sketchybar/sketchybar.err.log
tail -n 40 "/tmp/yabai_${USER}.err.log"
```

## Appendix: Worker portraits

[![All 20 conveyor workers, labeled with their artwork IDs](previews/codex-monitor/workers.png)](icons/codex-monitor/workstations)

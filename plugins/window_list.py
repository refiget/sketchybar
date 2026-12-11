#!/usr/bin/python3
import ctypes
import json
import time
import hashlib
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from highlighter import HEIGHT, do_not_disturb, pen_art, space_tab, stroke
from window_title import truncate_title


STROKE_GAP = 12
CACHE = Path.home() / "Library/Caches/sketchybar"


def query(*args):
    data = subprocess.check_output(args, timeout=3)
    if not data.strip() and args[0] == "sketchybar":
        time.sleep(0.03)
        data = subprocess.check_output(args, timeout=3)
    return json.loads(data)


def store_cache(path, contents):
    pending = path.with_suffix(path.suffix + ".tmp")
    pending.write_text(contents)
    pending.replace(path)


def yabai_windows():
    return query("yabai", "-m", "query", "--windows", "app,pid,space,title,has-focus,is-visible")


def pixel_icon(app, pid):
    directory = Path.home() / "Library/Caches/sketchybar/pixel-icons"
    path = directory / (quote(app, safe="") + ".png")
    if not path.exists():
        directory.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).with_name("pixel-icon.m")
        converter = CACHE / "pixel-icon"
        if not converter.exists() or source.stat().st_mtime_ns > converter.stat().st_mtime_ns:
            build = converter.with_suffix(".build")
            subprocess.run(["/usr/bin/clang", "-O2", "-fobjc-arc", "-framework", "AppKit", "-framework",
                            "CoreGraphics", source, "-o", build], check=True)
            build.replace(converter)
        subprocess.run([converter, str(pid), path], check=True, timeout=3)
    return path


def focus_item(name, windows, last_frame=None):
    screen = name.rsplit(".", 2)[1]
    nib = f"notch.{screen}.nib"
    cache = CACHE / (name + ".layout")
    if last_frame is None and not cache.exists():
        items = query("sketchybar", "--query", "bar")["items"]
        prefix = name.removesuffix("focus")
        last_frame = next((item for item in reversed(items)
                           if item.startswith(prefix) and item.endswith(".frame")), None)
        if name not in items or nib not in items or last_frame is None:
            return
    if last_frame is not None:
        display = "display-" + screen
        group = query("sketchybar", "--query", last_frame)["bracket"]
        last_item = query("sketchybar", "--query", group[-1])
        last = last_item["bounding_rects"].get(display)
        edge = query("sketchybar", "--query", nib)["bounding_rects"].get(display)
        if not last or not edge:
            cache.unlink(missing_ok=True)
            return
        # An app icon may overhang its slot. The next item starts after the layout width.
        slot = last_item["geometry"]["width"]
        end = last["origin"][0] + (slot if slot >= 0 else last["size"][0])
        width = round(edge["origin"][0] - end - last_item["geometry"]["padding_right"]) - STROKE_GAP
        height = round(edge["size"][1])
        previous = ""
    else:
        width, height, previous = json.loads(cache.read_text())
    scale = height / HEIGHT
    win = next((w for w in windows if w["has-focus"] and w["is-visible"]), None)
    # Window titles may contain private text. Persist only a digest.
    content = [win["pid"], win["app"], win["title"]] if win else None
    focused = do_not_disturb()
    signature = hashlib.sha256(json.dumps([content, focused]).encode()).hexdigest()
    if previous == signature:
        return
    args = ["sketchybar", "--set", name]
    if width <= 0:
        args.extend(["drawing=off", "--set", nib, f"background.image={pen_art('nib', focused)}"])
    else:
        args.extend(["drawing=on", f"width={width}", f"background.image={stroke(width, height, focused)}"])
        args.extend(["--set", nib, f"background.image={pen_art('writing', focused)}", "--set", name])
    if width > 0 and win and width >= round(34 * scale):
        title = " ".join(win["title"].splitlines()).strip() or win["app"]
        font_size = 14 * scale
        icon_slot = round(26 * scale)
        text_gap = round(6 * scale)
        slot = width - icon_slot - text_gap - round(8 * scale)
        label = truncate_title(title, slot, font_size)
        args.extend(["icon.drawing=on",
                     f"icon.width={icon_slot}", f"icon.background.image.padding_left={round(10 * scale)}",
                     f"icon.background.image.scale={scale}",
                     f"icon.background.image={pixel_icon(win['app'], win['pid'])}",
                     f"label.font=Chakra Petch:Bold:{font_size}", f"label.padding_left={text_gap}", "label.y_offset=1",
                     f"label={label}", f"label.drawing={'on' if label else 'off'}"])
    elif width > 0:
        args.extend(["icon.drawing=off", "label.drawing=off"])
    subprocess.run(args, check=True)
    store_cache(cache, json.dumps([width, height, signature]))


def tab_style(prefix, number_slot, icon_slot, apps, paper, active):
    style = ["--set", prefix + "number", f"label.highlight={'on' if active else 'off'}"]
    if paper:
        style.extend(["--set", prefix + "tab", f"background.image={space_tab(number_slot, active, True, not apps)}"])
        for i, app in enumerate(apps):
            tile = space_tab(icon_slot, active, False, i + 1 == len(apps))
            style.extend(["--set", prefix + "app." + app, f"background.image={tile}"])
    else:
        border, fill = ("0xff8acbff", "0xf2272c32") if active else ("0x008acbff", "0xeb202329")
        style.extend(["--set", prefix + "frame", f"background.border_color={border}", f"background.color={fill}"])
    return style


def refresh(rebuild=False):
    spaces = sorted(query("yabai", "-m", "query", "--spaces", "index,has-focus"), key=lambda s: s["index"])
    if not spaces:
        return
    windows = yabai_windows()
    apps = defaultdict(dict)
    for window in windows:
        apps[window["space"]][window["app"]] = window["pid"]

    topology = [[s["index"], sorted(apps[s["index"]])] for s in spaces]
    items = query("sketchybar", "--query", "bar")["items"]
    existing = [name for name in items if name.startswith("desktop.")]
    existing_names = set(existing)
    displays = query("sketchybar", "--query", "displays")
    graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    screens = [(d["UUID"], d["DirectDisplayID"], d["arrangement-id"], d["frame"],
                f"notch.{d['arrangement-id']}.nib" in items) for d in displays]
    fingerprint = hashlib.sha256(json.dumps([topology, screens]).encode()).hexdigest()
    layout_cache = CACHE / "space-tabs.json"
    active = next((str(s["index"]) for s in spaces if s["has-focus"]), "")
    if not rebuild and layout_cache.is_file():
        saved = json.loads(layout_cache.read_bytes())
        if saved.get("items") == existing and saved["fingerprint"] == fingerprint:
            previous = saved["active"]
            if previous != active:
                update = saved["tabs"].get(previous, [[], []])[0] + saved["tabs"].get(active, [[], []])[1]
                if update:
                    subprocess.run(["sketchybar", *update], check=True, timeout=3)
                saved["active"] = active
                store_cache(layout_cache, json.dumps(saved))
            for name in saved["titles"]:
                focus_item(name, windows)
            return
    tabs = {str(s["index"]): [[], []] for s in spaces}
    wanted = []
    changes = []
    focus_items = []
    for display in displays:
        large = bool(graphics.CGDisplayIsBuiltin(display["DirectDisplayID"]))
        icon_scale = 1.25 if large else 1
        icon_slot = round(16 * icon_scale) + 6
        left, right = (6, 5) if large else (5, 4)
        screen = display["arrangement-id"]
        desktop = f"desktop.{display['DirectDisplayID']}.{screen}"
        paper = f"notch.{screen}.nib" in items
        for position, space in enumerate(spaces):
            index = space["index"]
            prefix = f"{desktop}.{index}."
            group = []
            if position:
                # SketchyBar includes its first member's padding inside a bracket.
                gap = prefix + "gap"
                group.append(gap)
                if gap not in existing_names:
                    changes.extend(["--add", "item", gap, "left", "--set", gap,
                                    f"display={screen}", f"width={6 if large else 4}",
                                    "icon.drawing=off", "label.drawing=off", "updates=off"])
            focused = space["has-focus"]
            number_width = (16 if large else 14) * len(str(index))
            if paper:
                # An ordinary item shares the paper's layer. SketchyBar draws brackets underneath it.
                tab = prefix + "tab"
                group.append(tab)
                if tab not in existing_names:
                    changes.extend(["--add", "item", tab, "left", "--set", tab, f"display={screen}",
                                    "width=0", "icon.drawing=off", "label.drawing=off", "updates=off",
                                    "background.drawing=on", "background.color=0x00000000"])
            number = prefix + "number"
            members = [number]
            if number not in existing_names:
                changes.extend(["--add", "item", number, "left"])
            changes.extend(["--set", number,
                            f"display={screen}", "icon.drawing=off", f"label={index}",
                            f"label.font=Chakra Petch:Bold:{20 if large else 17}",
                            f"label.width={number_width}", "label.align=center",
                            f"label.color={'0xff35392d' if paper else '0xffc9d0d7'}", f"label.highlight_color={'0xff252720' if paper else '0xfff6f8fa'}",
                            f"padding_left={left}", f"padding_right={right}"])
            for app, pid in sorted(apps[index].items()):
                item = prefix + "app." + app
                members.append(item)
                if item not in existing_names:
                    changes.extend(["--add", "item", item, "left"])
                changes.extend(["--set", item,
                                f"display={screen}", "icon.drawing=off", "label.drawing=off", f"width={icon_slot}",
                                "background.drawing=on", "background.color=0x00000000"])
                image = pixel_icon(app, pid)
                if paper:
                    changes.extend(["icon.drawing=on", f"icon.width={icon_slot}", "icon.background.drawing=on",
                                    "icon.background.color=0x00000000", f"icon.background.image={image}",
                                    f"icon.background.image.scale={icon_scale}", "icon.background.image.padding_left=3",
                                    "background.image.scale=1"])
                else:
                    changes.extend(["icon.background.drawing=off", f"background.image={image}", f"background.image.scale={icon_scale}"])
            frame = prefix + "frame"
            group.extend([*members, frame])
            if [name for name in existing if name.startswith(prefix)] != group:
                if frame in existing_names:
                    changes.extend(["--remove", frame])
                changes.extend(["--add", "bracket", frame, *members, "--set", frame,
                                f"display={screen}", f"background.drawing={'off' if paper else 'on'}", "background.height=26",
                                f"background.corner_radius={3 if paper else 6}", "background.color=0xeb202329",
                                "background.border_width=2", "background.border_color=0x008acbff"])
            wanted.extend(group)
            for selected in (False, True):
                style = tab_style(prefix, left + number_width + right, icon_slot, sorted(apps[index]), paper, selected)
                tabs[str(index)][selected].extend(style)
                if selected == focused:
                    changes.extend(style)

        if f"notch.{screen}.nib" in items:
            name = f"{desktop}.focus"
            if name not in existing_names:
                changes.extend(["--add", "item", name, "left", "--set", name,
                                f"display={screen}", "drawing=off", f"padding_left={STROKE_GAP}", "align=left",
                                "icon.background.drawing=on", "icon.background.color=0x00000000", "icon.align=left",
                                "label.align=left", "label.color=0xff292f20", "scroll_texts=off",
                                "background.drawing=on", "background.color=0x00000000", "background.image.scale=0.5",
                                f"script={Path(__file__).with_name('windows').resolve()}", "updates=on", "--subscribe", name,
                                "focused_window", "front_app_switched"])
            wanted.append(name)
            focus_items.append((name, frame))

    wanted_names = set(wanted)
    for item in reversed(existing):
        if item not in wanted_names:
            changes.extend(["--remove", item])
    if existing != wanted and wanted:
        changes.extend(["--reorder", *wanted])
    layout_cache.unlink(missing_ok=True)
    subprocess.run(["sketchybar", *changes], check=True, timeout=3)
    # The stroke width depends on the updated Space frames' onscreen bounds.
    for name, last_frame in focus_items:
        focus_item(name, windows, last_frame)
    store_cache(layout_cache, json.dumps({"fingerprint": fingerprint, "items": wanted, "tabs": tabs, "active": active, "titles": [name for name, _ in focus_items]}))


if __name__ == "__main__":
    mode = sys.argv[1]
    layout = CACHE / "space-tabs.json"
    titles = json.loads(layout.read_bytes()).get("titles") if mode == "focus" and layout.is_file() else None
    if titles is not None:
        windows = yabai_windows()
        for name in titles:
            focus_item(name, windows)
    else:
        refresh(rebuild=mode == "layout")

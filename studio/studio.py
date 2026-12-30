#!/usr/bin/python3
"""Studio: a native SketchyBar layout, with no browser or persistent helper."""
import fcntl
import xml.etree.ElementTree as ET
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
from datetime import datetime

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
CONFIG = HERE.parent
CACHE = Path.home() / "Library/Caches/sketchybar/studio"
STATE = CACHE / "layout.json"
BAR = "/opt/homebrew/bin/sketchybar"
YABAI = "/opt/homebrew/bin/yabai"
HELPER = CACHE / "status-rssi"
os.environ["PATH"] = "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
sys.path.insert(0, str(CONFIG / "plugins"))
from highlighter import write_png
from window_list import pixel_icon
from window_title import truncate_title

LEFT_INSET = 12
SPACE_PAD = 6
DIGIT_WIDTH = 10
ICON_GAP = 4
ICON_STEP = 16 + ICON_GAP
TITLE_GAP = 10
RIGHT_INSET = 8
INK = "0xff292d25"
MESSAGES = ("idle", "unread", "dnd", "offline")
# From the right edge inwards: field, maximum width and gap to its right in points.
COLUMNS = (("clock",50,0), ("input",38,6), ("date",65,3), ("battery",72,5),
           ("wifi",21,7), ("wechat",22,6))
DAYS = ("Mo","Tu","We","Th","Fr","Sa","Su")
WIFI_BOUNDS = (-80,-70,-63,-55)
WIFI_MARGIN = 3  # dB on either side of each boundary
WIFI_HOLD = 2.0  # seconds, independent of duplicate change events


def call(*args, timeout=4):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode or result.stderr.strip():
        # Never include the command line: it can contain a private window title.
        message = result.stderr.decode(errors="replace").strip().splitlines()
        if result.returncode:
            raise RuntimeError(f"{Path(args[0]).name} failed ({result.returncode}): " +
                               (message[0][:140] if message else "no details"))
    return result.stdout


def query(*args):
    for attempt in range(3):
        try:
            return json.loads(call(*args))
        except (json.JSONDecodeError, RuntimeError):
            if attempt == 2:
                raise
            time.sleep(0.05)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False).encode()).hexdigest()


def helper():
    source = HERE / "status.m"
    if not HELPER.exists() or HELPER.stat().st_mtime_ns < source.stat().st_mtime_ns:
        tmp = CACHE / ("status.build-" + str(os.getpid()))
        call("/usr/bin/clang","-O2","-fobjc-arc","-Wall","-Wextra","-Werror",
             "-framework","Foundation","-framework","Carbon","-framework","CoreWLAN",
             "-framework","IOKit",str(source),"-o",str(tmp),timeout=45)
        tmp.replace(HELPER)
    return query(str(HELPER))


def wifi_level(rssi, memory, now):
    """Debounce the signal once for all screens. Zero denotes a missing reading."""
    raw = 1 + sum(rssi >= b for b in WIFI_BOUNDS) if -127 < rssi < 0 else 0
    level = memory.setdefault("level", raw)
    target = raw
    if level and raw:
        target = level
        while target <= len(WIFI_BOUNDS) and rssi >= WIFI_BOUNDS[target-1] + WIFI_MARGIN:
            target += 1
        while target > 1 and rssi <= WIFI_BOUNDS[target-2] - WIFI_MARGIN:
            target -= 1
    # Keep the old level during short fades, including a brief loss of signal.
    if target == level:
        memory.pop("pending", None)
    else:
        pending = memory.get("pending")
        if (not pending or now < pending[1] or bool(pending[0]) != bool(target)
                or (pending[0] > level) != (target > level)):
            memory["pending"] = [target, now]
        else:
            # If the signal moves across several grades, confirm the nearest
            # boundary it has continuously crossed, even if the next one flickers.
            pending[0] = min(pending[0],target) if target > level else max(pending[0],target)
            if now - pending[1] >= WIFI_HOLD:
                memory["level"] = pending[0]
                del memory["pending"]
    return memory["level"]


def read_status(state, now):
    status = helper().copy()
    status["wifi"] = wifi_level(status.pop("rssi"), state.setdefault("signal", {}), now)
    return status


def displays():
    # Same NSScreen measurements used by the original notch plugin.
    script = """
ObjC.import('AppKit')
ObjC.import('CoreGraphics')
const ss = $.NSScreen.screens, result = {};
for (let i=0;i<ss.count;i++) {
    const s=ss.objectAtIndex(i), id=s.deviceDescription.objectForKey('NSScreenNumber').intValue;
    const l=s.auxiliaryTopLeftArea, r=s.auxiliaryTopRightArea;
    if ($.CGDisplayIsBuiltin(id) && l.size.width && r.size.width) {
        result[id]=[Math.round(s.safeAreaInsets.top),Math.round(r.origin.x-l.origin.x-l.size.width)];
    } else result[id]=[30,0];
}
JSON.stringify(result)
"""
    inventory = query("/usr/bin/osascript", "-l", "JavaScript", "-e", script)
    screens = query(BAR, "--query", "displays")
    if not screens or {str(s["DirectDisplayID"]) for s in screens} != set(inventory):
        raise RuntimeError("Display transition pending")
    return [[s["arrangement-id"], round(s["frame"]["w"]), *inventory[str(s["DirectDisplayID"])],
             s["DirectDisplayID"]] for s in screens]


def columns(width, notch):
    budget = (width - notch)//2 - RIGHT_INSET - 6
    fields = list(COLUMNS)
    # Tighten the gutters first, without changing the widths of the labels.
    if sum(w+gap for _,w,gap in fields) > budget:
        fields = [(key,w,min(gap,2)) for key,w,gap in fields]
    # Protect the clock, input source and message on smaller displays.
    for omit in ("date","wifi","battery","wechat","input"):
        if sum(w+gap for _,w,gap in fields) <= budget:
            break
        fields = [item for item in fields if item[0] != omit]
    return fields


def space_data(screens):
    spaces = query(YABAI,"-m","query","--spaces","index,display,has-focus,is-visible")
    wins = query(YABAI,"-m","query","--windows","app,pid,space,display,title,has-focus,is-visible")
    # The two tools can number the same monitors differently. Join on CGDirectDisplayID.
    devices = query(YABAI,"-m","query","--displays","id,index") if len(screens)>1 else []
    return desktops(screens, spaces, wins, devices)


def desktops(screens, spaces, wins, devices):
    by_id = {d["id"]:d["index"] for d in devices}
    apps = {s["index"]:{} for s in spaces}
    for win in wins:
        if win["space"] in apps:
            apps[win["space"]][win["app"]] = win["pid"]
    groups = [(i,sorted(apps[i].items())) for i in sorted(apps)]
    focused = next((s["index"] for s in spaces if s["has-focus"]),None)
    result = {}
    for n,_,_,_,device in screens:
        display = by_id.get(device,n)
        visible = [s["index"] for s in spaces if s["is-visible"] and s["display"]==display]
        active = visible[0] if visible else focused
        windows = [w for w in wins if w["is-visible"] and w["space"]==active
                   and (len(screens)==1 or w["display"]==display)]
        win = next((w for w in windows if w["has-focus"]),windows[0] if windows else None)
        title = ""
        if win:
            app = win["app"]
            text = " ".join((win["title"] or "").split())
            title = app if not text else (text if app in text else app + " · " + text)
            # SketchyBar emits the title unescaped in its JSON item query.
            title = title.replace(chr(34), "”").replace(chr(92), "＼")
        result[n] = (groups,active,title)
    return result


def fit_tabs(groups, active, budget):
    def width(number, icons):
        return 2*SPACE_PAD + len(str(number))*DIGIT_WIDTH + ICON_STEP*len(icons)
    # Only truly empty desktops get the placeholder, never overflowed ones.
    tabs = [[i,list(icons) or [(None,None)]] for i,icons in groups]
    def total():
        return LEFT_INSET + sum(width(i,icons) for i,icons in tabs)
    while tabs and total() > budget:
        candidates = [tab for tab in tabs if tab[1]]
        if candidates:
            max(candidates,key=lambda t:(len(t[1]),t[0]!=active))[1].pop()
        elif len(tabs)>1:
            tabs.pop(0 if tabs[-1][0]==active else -1)
        else:
            break
    x=LEFT_INSET
    for i,icons in tabs:
        size=width(i,icons)
        yield (i,icons,x,size)
        x+=size


def paper(w,h,notch,tabs,active,fields):
    # Static pixel background only. Titles and app art are always native items.
    rails = [(x,width,i==active) for i,_,x,width in tabs]
    stamp = digest([w,h,notch,rails,fields,Path(__file__).stat().st_mtime_ns])[:18]
    path = CACHE / f"paper-{stamp}.png"
    if path.exists():
        return path
    ink,stock,ochre,line,black = [bytes.fromhex(c+"ff") for c in
            ("292d25","ede8d6","efbf54","bebaab","000000")]
    def fill(row,x,width,colour):
        row[x*4:(x+width)*4] = colour*width
    pixels=bytearray()
    for y in range(h):
        row=bytearray((stock if 2<=y<h-2 else ink)*w)
        if (h-20)//2 <= y < (h-20)//2+20:
            for k,(x,length,selected) in enumerate(rails):
                if selected:
                    fill(row,x,length,ochre)
                    # Antialias the 4 pt corners on the native paper grid.
                    dy = abs(y + .5 - h/2) - 6
                    if dy > 0:
                        for col in range(4):
                            a = min(1,max(0,4.5-((3.5-col)**2+dy**2)**.5))
                            shade = bytes(round(s+(o-s)*a) for s,o in zip(stock,ochre))
                            fill(row,x+col,1,shade)
                            fill(row,x+length-1-col,1,shade)
                elif k and not rails[k-1][2]:
                    fill(row,x,1,line)
        if notch:
            fill(row,(w-notch)//2,notch,black)
        pixels.extend(b"\0"+row)
    write_png(path,w,h,pixels)
    return path


def glyph(source, percent=None):
    """Render a Retina PNG once per distinct SVG. A changed path invalidates SketchyBar's image."""
    data = source.read_bytes()
    if percent is not None:
        svg = ET.fromstring(data)
        fill = svg.find(".//*[@id='charge']")
        fill.set("width", str(28 * percent / 100))
        data = ET.tostring(svg)
        if percent <= 20:
            data = data.replace(b"#292d24", b"#892b19")
    target = CACHE / "glyphs" / (hashlib.sha256(data).hexdigest()[:20] + ".png")
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        width = ET.fromstring(data).attrib["viewBox"].split()[2]
        png = subprocess.check_output(["rsvg-convert", "-w", width], input=data, timeout=5)
        pending = target.with_suffix(f".{os.getpid()}.tmp")
        pending.write_bytes(png)
        pending.replace(target)
    return target


def app_art(app, pid):
    if app is None:
        return glyph(ASSETS / "empty.svg")
    name = "PDF Reader" if app == "pdf-reader" else app
    source = ASSETS / "apps" / (name + ".svg")
    if Path(name).name == name and source.is_file():
        return glyph(source)
    if pid:
        try:
            pixel_icon(app, pid)  # Keep a reference for drawing this app later.
        except (OSError, subprocess.SubprocessError):
            pass
    return glyph(ASSETS / "window.svg")


def values(status, now):
    """Return label, foreground, background, label width override and optional icon."""
    icons = ASSETS / "status"
    source = status["input"] or "—"
    if source in ("Cn", "En"):
        input_field = ("", INK, None, 0, glyph(icons / f"input-{source.lower()}.svg"))
    else:
        label = f"[{source}]" if len(source) <= 2 else source
        input_field = (label, INK, None, 31 if source == "—" else 38, None)

    battery = status["battery"] or "—"
    battery_field = (battery, INK, None, 37, None)
    if battery.endswith("%"):
        percent = int(battery[:-1])
        charging = battery.startswith("+")
        low = not charging and percent <= 20
        if percent == 100:
            width = 48 if charging else 40
        else:
            width = 42 if charging else (33 if percent >= 10 else 37)
        battery_field = (battery, "0xff892b19" if low else INK, None, width,
                         glyph(icons / "battery.svg", percent))

    level = status["wifi"]
    if level not in range(6):
        level = 0
    message = status["wechat"]
    if message not in MESSAGES:
        message = "offline"
    return {
        "clock": (now.strftime("%H:%M"), "0xfffaf3dc", "0xff32332c", None, None),
        "date": (DAYS[now.weekday()] + now.strftime("%m.%d"), INK, None, None, None),
        "input": input_field,
        "battery": battery_field,
        "wifi": ("", INK, None, 0, glyph(icons / f"wifi-{level}.svg")),
        "wechat": ("", INK, None, 0, glyph(icons / f"{message}.svg")),
    }


def right_items(screen, status):
    n, width, _, notch, _ = screen
    for name, size, gap in columns(width, notch):
        text, fg, bg, label_width, icon = status[name]
        props = ["width=dynamic", f"padding_right={gap}",
                 f"label.width={size if label_width is None else label_width}",
                 "label.drawing=" + ("on" if text else "off"),
                 "align=left", "label.align=center", "label.padding_left=0",
                 f"label={text}", f"label.color={fg}",
                 "background.drawing=" + ("on" if bg else "off"),
                 "background.height=20", "background.color=" + (bg or "0x00000000")]
        if name == "clock":
            props.append("background.corner_radius=4")
        if icon:
            icon_width = {"battery": 24, "input": 20}.get(name, size)
            props.extend(["icon.drawing=on", f"icon.width={icon_width}",
                          "icon.background.drawing=on", "icon.background.color=0x00000000",
                          f"icon.background.image={icon}", "icon.background.image.scale=0.5"])
        else:
            props.append("icon.drawing=off")
        if name == "wechat":
            props.extend(["updates=on", "click_script=/usr/bin/open -b com.tencent.xinWeChat"])
        yield f"studio.{n}.{name}", ["right", f"display={n}", *props]



def left_items(screen,desktop):
    n,width,height,notch,_=screen
    fields=columns(width,notch)
    groups,active,title=desktop
    limit=(width-notch)//2
    tabs=list(fit_tabs(groups,active,limit-18))
    path=paper(width,height,notch,tabs,active,fields)
    prefix=f"studio.{n}."
    yield prefix+"paper",["left",f"display={n}",f"width={LEFT_INSET}","label.drawing=off",
                            "background.drawing=on",f"background.image={path}"]
    x=LEFT_INSET
    for i,icons,left,size in tabs:
        common=["left",f"display={n}","updates=on",f"click_script={YABAI} -m space --focus {int(i)}"]
        label_width=SPACE_PAD+DIGIT_WIDTH*len(str(i))
        yield prefix+f"space.{i}",[*common,f"padding_left={left-x}",f"width={label_width if icons else size}",
                   f"label={i}","label.drawing=on",f"label.padding_left={SPACE_PAD}",
                   f"label.width={label_width}","label.align=left","label.font=Chakra Petch:Bold:16",
                   "label.color="+("0xff33291b" if i==active else INK)]
        for j,(app,pid) in enumerate(icons):
            # Include the trailing Space padding in the final icon's click target.
            item_width=ICON_STEP+(SPACE_PAD if j+1==len(icons) else 0)
            path=app_art(app,pid)
            props=["icon.drawing=on",f"icon.width={ICON_STEP}","icon.background.drawing=on",
                   "icon.background.color=0x00000000",f"icon.background.image={path}",
                   "icon.background.image.scale=0.5",f"icon.background.image.padding_left={ICON_GAP}"]
            yield prefix+f"space.{i}.app.{j}",[*common,f"width={item_width}","label.drawing=off",*props]
        x=left+size
    available=min(241+max(0,limit-665),limit-x-TITLE_GAP-4)
    if available>20 and title:
        visible=truncate_title(title,available,14)
        if visible:
            yield prefix+"focus",["left",f"display={n}",f"padding_left={TITLE_GAP}",f"width={available}",
                    "label.drawing=on",f"label={visible}","label.align=left","label.font=Chakra Petch:Bold:14"]


def setup():
    command = "/usr/bin/python3 " + shlex.quote(str(HERE/"studio.py"))
    return [
        "--bar", "display=all", "height=30", "notch_display_height=32", "y_offset=0", "topmost=window",
        "show_in_fullscreen=on", f"color={INK}", "margin=0", "corner_radius=0", "shadow=off",
        "padding_left=0", f"padding_right={RIGHT_INSET}",
        "--default", "icon.drawing=off", "label.drawing=off", "label.font=Chakra Petch:Bold:15",
        f"label.color={INK}", "padding_left=0", "padding_right=0", "label.padding_left=0",
        "label.padding_right=0", "background.drawing=off", "background.color=0x00000000",
        "updates=off", "scroll_texts=off",
        "--add", "event", "focused_window", "--add", "event", "display_layout",
        "--add", "event", "space_order_changed", "--add", "event", "codex_changed",
        "--add", "item", "studio.events", "left", "--set", "studio.events",
        "drawing=off", "updates=on", "script="+command+" events",
        "--subscribe", "studio.events", "focused_window", "display_layout", "space_order_changed",
        "display_change", "space_change", "space_windows_change", "front_app_switched", "system_woke",
        "--add", "item", "studio.tick", "right", "--set", "studio.tick", "drawing=off",
        "updates=on", "update_freq=1", "script="+command+" tick",
        "--subscribe", "studio.tick", "power_source_change", "wifi_change"
    ]


def render(mode):
    initial = mode == "init"
    if initial:
        # Install the refresh scripts even if yabai or a display is still starting up.
        call(BAR, *setup())
    try:
        state = {} if initial else json.loads(STATE.read_bytes())
    except (OSError, ValueError):
        state = {}
    before = json.dumps(state)
    now = time.monotonic()
    sender = os.environ.get("SENDER")
    screens = [s for s in state.get("screens", []) if len(s)==5]
    periodic = now - state.get("last", -100) >= 15
    inventory = (not screens or sender in ("display_layout","display_change","system_woke") or periodic)
    if inventory:
        try:
            screens = displays()
        except (RuntimeError,ValueError,subprocess.TimeoutExpired):
            if not screens:
                return
    relayout = screens != state.get("screens")
    refresh = relayout or periodic or mode == "events"
    existing = state.get("items", {})
    if inventory:
        # Never recreate Studio items if a late callback runs after a rollback.
        try:
            bar = query(BAR,"--query","bar")
        except (RuntimeError,ValueError,subprocess.TimeoutExpired):
            # A display transition can briefly return an empty response. Retry next tick.
            return
        if "studio.tick" not in bar["items"]:
            return
        existing = {key:existing.get(key) for key in bar["items"]
                    if key.startswith("studio.") and key not in ("studio.events","studio.tick")}
    changes = []
    if relayout:
        height = max((s[2] for s in screens if s[2] != 30), default=32)
        changes.extend(["--bar", f"notch_display_height={height}"])
    expected = {}
    if refresh:
        try:
            desktop = space_data(screens)
        except (RuntimeError,ValueError,subprocess.TimeoutExpired):
            # Keep the previous tabs during a short yabai outage.
            refresh = relayout
            desktop = {s[0]:([],None,"") for s in screens}
        if refresh:
            for screen in screens:
                expected.update(left_items(screen, desktop[screen[0]]))
    if refresh or mode == "tick" or periodic:
        if mode == "tick" or relayout or periodic or sender == "system_woke" or not isinstance(state.get("status", {}).get("wifi"), int):
            try:
                state["status"] = read_status(state, now)
            except (RuntimeError,ValueError,subprocess.TimeoutExpired):
                state.setdefault("status", {"input":"","battery":"","wifi":0,"wechat":"offline"})
        data = values(state["status"],datetime.now())
        for screen in screens:
            expected.update(right_items(screen, data))

    # Hash the properties so the on-disk state never records window titles.
    wanted = {} if refresh else existing.copy()
    for name, props in expected.items():
        wanted[name] = digest(props)
        if name not in existing:
            changes.extend(["--add","item",name,props[0]])
        if wanted[name] != existing.get(name):
            changes.extend(["--set",name,*props[1:]])
    if refresh and list(existing) != list(wanted):
        for name in existing.keys() - wanted.keys():
            changes.extend(["--remove",name])
        if wanted:
            changes.extend(["--reorder", *wanted])
    if changes:
        call(BAR,*changes)
    state.update(screens=screens,items=wanted)
    if periodic or relayout:
        state["last"] = now
    content = json.dumps(state)
    if content != before:
        pending = STATE.with_suffix(".tmp")
        pending.write_text(content)
        pending.replace(STATE)


def check():
    screens = displays()
    desktop = space_data(screens)
    status = read_status({}, time.monotonic())
    data = values(status,datetime.now())
    for screen in screens:
        view = desktop[screen[0]]
        left = dict(left_items(screen,view))
        right = dict(right_items(screen,data))
        print("Display",screen,"left",len(left),"right",len(right),"spaces",len(view[0]))
        for name, props in {**left, **right}.items():
            if ".app." in name:
                assert "icon.drawing=on" in props, name
            for prop in props:
                if "background.image=" in prop:
                    assert Path(prop.split("=",1)[1]).is_file(), name
        print("Status", status)
    for name, maximum, _ in COLUMNS:
        text, _, _, label_width, _ = data[name]
        if text:
            assert truncate_title(text, label_width or maximum, 15) == text, (name,text)
    for svg in ASSETS.rglob("*.svg"):
        assert glyph(svg).is_file()
    assert app_art(None, None) != app_art("Unknown/Test", None)
    for width,notch in ((1504,0),(1728,185),(1280,0),(1024,0),(800,0),(1024,185),(800,185)):
        fields=columns(width,notch)
        assert sum(w+gap for _,w,gap in fields)+RIGHT_INSET <= (width-notch)//2
        groups=[(i,list(range(4))) for i in range(1,15)]
        tabs=list(fit_tabs(groups,14,(width-notch)//2-18))
        assert tabs[-1][0]==14 and tabs[-1][2]+tabs[-1][3]+18 <= (width-notch)//2
    print("Studio check OK")


if __name__ == "__main__":
    mode = sys.argv[1]
    CACHE.mkdir(parents=True,exist_ok=True)
    with (CACHE/"reconcile.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | (fcntl.LOCK_NB if mode=="tick" else 0))
        except BlockingIOError:
            sys.exit(0)
        if mode == "check":
            check()
        elif mode in ("init","events","tick"):
            render(mode)

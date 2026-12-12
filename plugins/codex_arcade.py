import json
import math
from functools import lru_cache
from pathlib import Path
from zlib import crc32

from PIL import Image, ImageDraw

from codex_conveyor import SLOT, HEIGHT, overflow_font, smoothstep

ROOT = Path(__file__).resolve().parents[1] / "presets/codex-monitor"
ART = ROOT / "arcade"
ENTRY = 68
TRAVEL = 1770
FAREWELL = 960
SWING = 910


@lru_cache(maxsize=1)
def animations():
    # All portraits share the same poses and timing.
    data = json.loads((ROOT / "employee-16/desk-front/manifest.json").read_text())
    return [data["states"], data["variants"]["accent"], data["variants"]["story"]]


def choose(actor, name):
    seed = crc32(f"{actor['id']}:{name}".encode())
    counts = actor["counts"]
    turn = counts.get(name, 0)
    counts[name] = turn + 1
    return (seed + turn * (1 + seed % 2)) % 3


def duration(seq):
    return sum(ms for _, ms in seq)


def pose(seq, elapsed):
    for key, ms in seq:
        if elapsed < ms:
            return key
        elapsed -= ms
    return "a1"


def motion(actor, now):
    elapsed = now - actor["start"]
    action = animations()[actor["variant"]][actor["action"]]
    for seq in (actor["lead"], action["enter"]):
        length = duration(seq)
        if elapsed < length:
            return pose(seq, elapsed)
        elapsed -= length
    loop = action["loop"]
    return pose(loop, elapsed % duration(loop))


def gesture(actor, name):
    return animations()[choose(actor, name)][name]["enter"]


def release(actor, now):
    key = motion(actor, now)
    if key == "a1":
        return []
    old = animations()[actor["variant"]][actor["action"]]
    if not old["exit"]:
        return [["a1", 90]]
    # Finish raising the hand before returning through the release pose.
    for i, (frame, _) in enumerate(old["enter"]):
        if frame == key:
            return old["enter"][i+1:] + old["exit"]
    if key in old["releaseFrames"]:
        return old["exit"]
    return [[old["releaseFrames"][0], 75]] + old["exit"]


def change(actor, state, now):
    previous = actor.get("state")
    if previous == state:
        return
    arrive = actor["arrive"]
    lead = release(actor, now) if previous else []
    if not previous and arrive is not None:
        lead = gesture(actor, "arrival")
    if state == "done" and previous in ("working", "thinking", "ask"):
        lead = lead + gesture(actor, "done")
    action = {"ask": "waiting", "unbound": "idle", "done": "idle"}.get(state, state)
    start = max(now, arrive + TRAVEL) if arrive is not None else now
    actor.update(state=state, action=action, start=start, lead=lead, variant=choose(actor, action))


def arrange(previous, capacity, live, now):
    # Slot zero is beside the menu icon. Empty seats stay in place across process exits.
    hidden = len(live) - capacity + 1 if 0 < capacity < len(live) else 0
    size = capacity - bool(hidden)
    visible = live[-size:] if size else []
    seats = [None] * size
    live_ids = {row[0] for row in live}
    wanted = {identity for identity, _, _ in visible}
    old = previous["seats"] if previous else []
    by_id = {}
    for index, actor in enumerate(old):
        if not actor:
            continue
        if actor["outgoing"] and now >= actor["arrive"]:
            actor["outgoing"] = None
        if actor["id"] in wanted:
            by_id[actor["id"]] = actor
            if index < size:
                seats[index] = actor
        elif index < size and actor["id"] not in live_ids:
            if "leave" not in actor:
                actor.update(leave=now, farewell=gesture(actor, "departure"))
            if now < actor["leave"] + FAREWELL + TRAVEL + SWING:
                seats[index] = actor
    free = [i for i, seat in enumerate(seats) if not seat]
    free.extend(i for i, seat in enumerate(seats) if seat and "leave" in seat)
    for identity, state, worker in visible:
        actor = by_id.get(identity)
        if not actor or actor not in seats:
            index = free.pop(0)
            outgoing = seats[index]
            if not actor:
                arrive = now if previous else None
                if outgoing:
                    arrive = max(now, outgoing["leave"] + FAREWELL + TRAVEL)
                actor = dict(id=identity, worker=worker, counts={}, arrive=arrive, outgoing=outgoing)
            seats[index] = actor
        change(actor, state, now)
    return dict(seats=seats, hidden=hidden)


@lru_cache(maxsize=256)
def sprite(path):
    with Image.open(path) as img:
        return img.convert("RGBA")


def vacancy(canvas, x, progress, after):
    board = sprite(ART / "board@2x.png")
    tilt = smoothstep(progress / .245)
    height = round(board.height * math.cos(tilt * math.pi / 2))
    if not height:
        return
    if tilt:
        board = board.resize((64, height), Image.Resampling.LANCZOS)
    if 0 < after < SWING:
        t = after / SWING
        angle = 6 * math.sin(4 * math.pi * t) * (1-t)**2
        padded = Image.new("RGBA", (74, 50))
        padded.alpha_composite(board, (5, 0))
        board = padded.rotate(angle, Image.Resampling.BICUBIC, center=(37, 3))
        x -= 5
    canvas.alpha_composite(board, (x+5, 2-round(8*tilt)))


def seat_frame(actor, now):
    if not actor:
        return None
    if actor["outgoing"] and now < actor["arrive"]:
        actor = actor["outgoing"]
    elapsed = now - actor["arrive"] if actor["arrive"] is not None else TRAVEL
    if "leave" in actor:
        elapsed = min(elapsed, TRAVEL + FAREWELL - (now - actor["leave"]))
    if elapsed < TRAVEL:
        return None if elapsed <= -SWING else (actor["worker"], "a1", elapsed, None)
    if "leave" in actor:
        seq = actor["farewell"]
        key = pose(seq, (now-actor["leave"]) * duration(seq) / FAREWELL)
        return actor["worker"], key, TRAVEL, None
    return actor["worker"], motion(actor, now), TRAVEL, actor["state"]


COLORS = {"working":"#f6a925", "thinking":"#569aae", "ask":"#d54334", "unbound":"#938878"}


def draw_seat(canvas, x, frame):
    if frame is None:
        vacancy(canvas, x, 0, 0)
        return
    worker, key, elapsed, state = frame
    f = max(0, elapsed / TRAVEL)
    if f < .245:
        vacancy(canvas, x, f, -elapsed)
        return
    y = 0
    if f < 1:
        bounce = math.sin(math.pi * min(1, max(0, (f-.66)/.09)))
        y = round(-60*(1-smoothstep((f-.265)/.395)) + 1.7*bounce)
    figure = sprite(ROOT / f"employee-{worker:02}/desk-front/bar/{key}.png")
    canvas.alpha_composite(figure, (x+2, y+4))
    if f < 1:
        claw = sprite(ART / ("open@2x.png" if f >= .75 else "closed@2x.png"))
        tip = round(y+10-16*smoothstep((f-.79)/.21))
        canvas.alpha_composite(claw, (x+(SLOT-claw.width)//2, tip-claw.height))
    elif state in COLORS:
        ImageDraw.Draw(canvas).rounded_rectangle((x+7,54,x+66,58), 2, fill=COLORS[state])


def picture(seats, hidden):
    count = len(seats) + bool(hidden)
    width = count * SLOT
    canvas = Image.new("RGBA", (max(2, width), HEIGHT))
    if not count:
        return canvas
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0,54,width-1,59), fill="#eab365", outline="#211b14")
    for i, frame in enumerate(seats):
        draw_seat(canvas, width-(i+1)*SLOT, frame)
    if hidden:
        draw.rounded_rectangle((4,14,69,43), 6, fill="#fff1d5", outline="#291c11", width=2)
        draw.text((37,28), f"+{hidden}", font=overflow_font(), anchor="mm", fill="#291c11")
    return canvas

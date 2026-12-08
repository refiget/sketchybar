import fcntl
import json
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1] / "icons/codex-monitor"
# Left inset in the 108 × 76 popup portrait, aligned by face rather than desk width.
PORTRAIT_LEFT = {1: 14, 2: 21, 3: 8, 4: 18, 5: 14, 6: 8, 8: 19, 9: 23, 10: 21,
                 11: 31, 12: 24, 13: 26, 14: 29, 15: 33, 16: 26, 17: 26, 18: 27, 19: 16, 20: 26, 21: 30}
WORKERS = tuple(PORTRAIT_LEFT)
CARD_COLORS = (
    "#733b43", "#714a31", "#68552e", "#535f32", "#365c41",
    "#255d54", "#275b68", "#354f71", "#45466e", "#604467",
    "#783f60", "#58342f", "#493e29", "#37442b", "#213e36",
    "#233c4b", "#30334e", "#453451", "#51434b", "#47565a",
)
SLOT, BASE, HEIGHT = 74, 104, 60  # 2x pixels
SHIFT_DURATION = 0.42


@lru_cache(maxsize=40)
def sprite(path, width, height):
    with Image.open(ART / path) as source:
        image = source.convert("RGBA")
    image = image.crop(image.getbbox())
    if path == "bubble-drafts/question.png":
        red, _, blue, _ = image.split()
        ink = ImageChops.subtract(red, blue).point(lambda v: max(0, min(255, (v-45)*2)))
        image.paste("#ae1825", mask=ink)
    image.thumbnail((width, height), Image.Resampling.LANCZOS)
    return image


@lru_cache(maxsize=1)
def belt_frames():
    frames = []
    with Image.open(ART / "conveyor/moving/belt-left.apng") as animation:
        for index in range(animation.n_frames):
            animation.seek(index)
            frames.append(animation.convert("RGBA").resize((152, 7), Image.Resampling.LANCZOS))
    return frames


@lru_cache(maxsize=1)
def feeder():
    with Image.open(ART / "conveyor/machine-feeder@2x.png") as source:
        return source.convert("RGBA")


@lru_cache(maxsize=96)
def worker_card(worker, state, color, *, working_background=None):
    card = Image.new("RGBA", (SLOT-2, 51))
    draw = ImageDraw.Draw(card)
    draw.polygon([(0,8),(7,0),(65,0),(71,7),(71,50),(0,50)], fill="#211e20")
    yellow = state == "working" if working_background is None else working_background
    draw.polygon([(0,8),(7,0),(64,0),(70,7),(70,48),(0,48)], fill="#edb744" if yellow else CARD_COLORS[color])
    artwork = "bubble-drafts/question.png" if state == "ask" else f"workstations/{worker:02}.png"
    figure = sprite(artwork, card.width-2, card.height-2)
    card.alpha_composite(figure, ((card.width-figure.width)//2, (card.height-figure.height)//2))
    if state == "unbound":
        draw.rounded_rectangle((2, 2, 22, 12), radius=3, fill="#332f2d")
        for x in (5, 11, 17):
            draw.rectangle((x, 6, x+2, 8), fill="#f6ebd2")
    return card


def picture(width, workers, positions, lifts, claw, phase, hidden=0, duplicate_faces=(), shifts=(), progress=1):
    canvas = Image.new("RGBA", (width, HEIGHT))
    machine = feeder()
    left = width - machine.width
    canvas.alpha_composite(machine, (left, 0))
    belt = belt_frames()[phase]
    # The last roller sits inside the feeder mouth.
    end = left + 101
    start = 0 if workers else max(0, left + 3)
    tread = belt.crop((12, 0, 132, belt.height))
    for x in range(end - 8, start + 7, -tread.width):
        span = min(tread.width, x - start - 7)
        canvas.alpha_composite(tread.crop((tread.width-span, 0, tread.width, belt.height)), (x-span, 52))
    canvas.alpha_composite(belt.crop((0, 0, 7, belt.height)), (start, 52))
    canvas.alpha_composite(belt.crop((144, 0, 152, belt.height)), (end-8, 52))
    stripe_period = len(belt_frames())
    for pid, state, employee, color in workers:
        worker = worker_card(employee, state, color)
        if pid in shifts and progress < 1:
            old = worker_card(employee, state, color, working_background=state != "working").copy()
            edge = worker.height - round(worker.height * progress)
            old.paste(worker.crop((0, edge, worker.width, worker.height)), (0, edge))
            worker = old
        x = round(positions[pid])
        if state == "working" and pid not in lifts:
            strip = Image.new("RGBA", (SLOT, belt.height), "#32291f")
            draw = ImageDraw.Draw(strip)
            for offset in range(-stripe_period-phase, SLOT, stripe_period):
                draw.polygon([(offset, 5), (offset+7, 5), (offset+11, 1), (offset+4, 1)],
                             fill="#f7c450")
            canvas.alpha_composite(strip, (x-SLOT//2, 52))
        y = 52 - worker.height - lifts.get(pid, 0)
        canvas.alpha_composite(worker, (x-worker.width//2, y))
        if employee in duplicate_faces and state != "unbound":
            ImageDraw.Draw(canvas).rectangle((x-32, y+5, x-18, y+11),
                                             fill=CARD_COLORS[color], outline="#f6ebd2")
    if hidden:
        draw = ImageDraw.Draw(canvas)
        draw.polygon([(3,20),(10,14),(62,14),(62,42),(3,42)], fill="#ead9ab", outline="#847555")
        draw.text((33,28), f"+{hidden}", anchor="mm", fill="#453824", font=overflow_font())
    # Keep the worker behind the feeder housing until it clears the mouth.
    canvas.alpha_composite(machine.crop((152, 0, 256, HEIGHT)), (width-BASE, 0))
    if claw:
        draw = ImageDraw.Draw(canvas)
        for x, y, spread in claw:
            draw_claw(draw, x, y, spread)
    return canvas


def draw_claw(draw, x, y, spread, *, scale=1):
    joint, tip, inset = (round(value * scale) for value in (4, 10, 2))
    if y + tip < 0:
        return
    for color, weight in [("#32291f", 5), ("#f9e7c4", 2)]:
        if y >= 0:
            draw.line((x, 0, x, y), fill=color, width=round(weight * scale))
        for sign in (-1, 1):
            draw.line([(x, y), (x+sign*spread, y+joint), (x+sign*(spread-inset), y+tip)],
                      fill=color, width=round(weight * scale))


def smoothstep(value):
    t = max(0, min(1, value))
    return t*t*(3-2*t)


@lru_cache(maxsize=1)
def overflow_font():
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 19)


def play(db, screen, available, live, fresh, bar, scene, entry, cache, births=None):
    width = max(BASE+2, 2*int(available))
    cap = (width-BASE)//SLOT
    visible = max(0, cap - (len(live) > cap))
    target = live[-visible:] if visible else []
    hidden = len(live) - len(target) if cap else 0
    faces = Counter(row[2] for row in live)
    duplicates = sorted({row[2] for row in target if faces[row[2]] > 1})
    db.execute("create table if not exists conveyors(screen text primary key, frame text)")
    row = db.execute("select frame from conveyors where screen=?", (screen,)).fetchone()
    before = json.loads(row[0])[1] if row and not fresh else target
    db.execute("create table if not exists conveyor_members(screen text primary key, pids text)")
    members = db.execute("select pids from conveyor_members where screen=?", (screen,)).fetchone()
    current = json.dumps(births if births is not None else [row[0] for row in live])
    previous = json.loads(members[0]) if members else []
    previous_ids = {int(pid) for pid in previous}
    if births is not None and isinstance(previous, dict):
        reused = {pid for pid, birth in births.items()
                  if str(pid) in previous and previous[str(pid)] != birth}
        before = [(-pid if pid in reused else pid, *fields) for pid, *fields in before]
        previous_ids -= reused
    colors = {row[0]: row[3] for row in live}
    before = [(p, s, extra[0] if extra else WORKERS[p % len(WORKERS)],
               extra[1] if len(extra) > 1 else colors.get(p, 7)) for p, s, *extra in before]
    ids = set(colors)
    departed = [p for p,*_ in before if p not in ids]
    arrived = {p for p,*_ in target} - {p for p,*_ in before}
    animate = not fresh and (departed or arrived)
    signature = json.dumps([width, target, hidden, duplicates])
    cache.mkdir(parents=True, exist_ok=True)
    active = cache/f"{screen}.belt"
    if active.exists() and row and row[0]==signature and not fresh and not animate:
        if not members or members[0] != current:
            db.execute("insert or replace into conveyor_members values(?,?)", (screen, current))
        return
    bank = 1 - int(active.read_text()) if active.exists() else 0
    def slots(group):
        return {p:width-BASE-(len(group)-i-0.5)*SLOT for i,(p,*_) in enumerate(group)}
    def show(group, positions, lifts, claw, frame, phase=None):
        if phase is None:
            phase = int(time.monotonic()*10) % len(belt_frames())
        progress = min(1, (time.monotonic() - shift_start) / SHIFT_DURATION) if shifts else 1
        image = picture(width, group, positions, lifts, claw, phase, hidden, duplicates, shifts, progress)
        path = cache/f"{screen}-{frame}.png"
        image.crop((0,0,width-BASE,HEIGHT)).save(path)
        bar("--set",scene,f"width={(width-BASE)//2}",f"background.image={path}")

    previous_state = {p: state for p, state, *_ in before}
    shifts = {p for p, state, *_ in target if p in previous_state
              and (previous_state[p] == "working") != (state == "working")}
    rest = slots(target)
    for phase in range(len(belt_frames())):
        image = picture(width, target, rest, {}, None, phase, hidden, duplicates)
        image.crop((0,0,width-BASE,HEIGHT)).save(cache/f"{screen}-belt-{bank}-{phase}.png")
    # Drain the last resting-frame write before handing the scene to the transition.
    with (cache/"playback.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        active.unlink(missing_ok=True)
    shift_start = time.monotonic()
    if animate:
        live_by_pid = {worker[0]: worker for worker in live}
        before = [live_by_pid.get(worker[0], worker) for worker in before]
        positions = slots(before)
        if departed:
            # All cards share the same frame size, so simultaneous exits share a timeline.
            grip = HEIGHT - 8 - 51 + 4
            closed = 13
            started = time.monotonic()
            while True:
                elapsed = time.monotonic() - started
                def ease(start, duration):
                    return smoothstep((elapsed-start)/duration)
                approach = ease(0, .30)
                pinch = ease(.30, .16)
                raise_arm = ease(.49, .43)
                lift = round(HEIGHT * raise_arm)
                tip = round(-2 + (grip+2)*approach) - lift
                spread = closed + round(7*(1-pinch))
                phase = int(time.monotonic()*10) % len(belt_frames())
                lifts = dict.fromkeys(departed, lift)
                claws = [(round(positions[pid]), tip-10, spread) for pid in departed]
                tick = int(elapsed*30)
                show(before, positions, lifts, claws, f"exit-{tick % 2}", phase)
                if raise_arm == 1:
                    break
                time.sleep(max(0, started+(tick+1)/30-time.monotonic()))
            before = [row for row in before if row[0] not in departed]
        end = slots(target)
        group = before + [row for row in target if row[0] in arrived]
        from_left = [pid for pid, *_ in target if pid in arrived and pid in previous_ids]
        from_right = [pid for pid, *_ in target if pid in arrived and pid not in previous_ids]
        for i, pid in enumerate(from_left):
            positions[pid] = -(len(from_left)-i-.5)*SLOT
        for i, pid in enumerate(from_right):
            positions[pid] = width-BASE+(i+.5)*SLOT
        leaving = [pid for pid, *_ in before if pid not in end]
        for i, pid in enumerate(leaving):
            end[pid] = -(len(leaving)-i-.5)*SLOT
        duration = .78 if from_right and len(target) == len(live) <= 5 else .33
        started = time.monotonic()
        while True:
            elapsed = time.monotonic() - started
            t = min(1, elapsed / duration)
            travel = t*t*(3-2*t)
            pos = {}
            for p,*_ in group:
                pos[p] = positions[p] + (end[p]-positions[p])*travel
            tick = int(elapsed*30)
            show(group,pos,{},None,6+tick)
            if t == 1:
                break
            deadline = started + (tick+1)/30
            time.sleep(max(0, deadline-time.monotonic()))
    while shifts and (elapsed := time.monotonic() - shift_start) < SHIFT_DURATION:
        tick = int(elapsed*30)
        show(target, rest, {}, None, f"shift-{tick % 2}")
        time.sleep(max(0, shift_start+(tick+1)/30-time.monotonic()))
    phase = int(time.monotonic()*10) % len(belt_frames())
    bar("--set",scene,f"width={(width-BASE)//2}",f"background.image={cache}/{screen}-belt-{bank}-{phase}.png")
    pending = active.with_suffix(".pending")
    pending.write_text(str(bank))
    pending.replace(active)
    db.execute("insert or replace into conveyors values(?,?)",(screen,signature))
    db.execute("insert or replace into conveyor_members values(?,?)", (screen, current))

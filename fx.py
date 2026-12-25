"""Animations and growth for the game window."""
import random
from math import cos, pi, sin
from tkinter import messagebox

# (sky, ground): meadow, beach, cave, snow, volcano, night. Changes every 5 stages.
BIOMES = (("#bfe3f0", "#8ec96b"), ("#9fd8ff", "#ecd9a0"), ("#6b6478", "#8a7a66"),
          ("#dbeeff", "#f4f8fb"), ("#f0a080", "#7a4a44"), ("#27305a", "#3f6650"))


class Effects:
    def backdrop(self):
        c, (sky, ground) = self.canvas, BIOMES[(self.t.stage - 1) // 5 % len(BIOMES)]
        c.config(bg=sky)
        c.create_oval(560, 20, 610, 70, fill="#fff3b0", width=0)
        c.create_rectangle(0, 210, 640, 320, fill=ground, width=0)
        for box in ((380, 180, 580, 225), (50, 285, 270, 325)):
            c.create_oval(*box, fill=ground, outline="white", width=3)

    def tween(self, ms, step):
        frames = max(1, ms // 16)
        for i in range(1, frames + 1):
            step(i / frames)
            self.canvas.update()
            self.canvas.after(16)

    def motion(self, tag, ms, path):
        last = [0, 0]

        def step(p):
            x, y = path(p)
            self.canvas.move(tag, x - last[0], y - last[1])
            last[:] = x, y
        self.tween(ms, step)

    def burst(self, x, y, color, label=""):
        c = self.canvas
        bits = [(c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=color, outline="white", tags="fx"),
                 random.uniform(0, 2 * pi), random.uniform(3, 9)) for _ in range(24)]
        c.create_text(x, y - 50, text=label, fill="#c00", font=("Arial", 22, "bold"), tags=("fx", "label"))

        def step(_):
            for item, angle, speed in bits:
                c.move(item, speed * cos(angle), speed * sin(angle))
            c.move("label", 0, -1.5)
        self.tween(420, step)
        c.delete("fx")

    def attack(self, user, target, move, before, color):
        mine = user is self.game.active
        a, b = ("me", "foe") if mine else ("foe", "me")
        start, end = ((160, 220), (480, 120)) if mine else ((480, 120), (160, 220))
        self.shown = before
        self.draw()
        if move.category == "special":
            x, y = start
            for r in (18, 13, 8):
                self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="white", tags="orb")
            self.motion("orb", 300, lambda p: ((end[0] - x) * p, (end[1] - y) * p))
            self.canvas.delete("orb")
        else:
            d = 90 if move.category == "physical" else 20
            d = d if mine else -d
            self.motion(a, 260, lambda p: (d * sin(pi * p), -d / 2 * sin(pi * p)))
        lost = int(before[id(target)] - target.hp)
        if lost > 0:
            self.motion(b, 250, lambda p: (14 * sin(8 * pi * p) * (1 - p), 0))
            strong = self.dex.effectiveness(move.type, target) > 1
            self.burst(*end, color, f"-{lost}" + ("  SUPER!" if strong else ""))
        else:
            self.burst(*(start if move.category == "status" else end), color)
        after = {id(m): m.hp for m in (user, target)}
        self.tween(350, lambda p: (setattr(self, "shown", {
            k: round(before[k] + (after[k] - before[k]) * p) for k in after}), self.draw()))
        self.shown = {}

    def throw_ball(self, caught):
        c = self.canvas
        c.create_oval(140, 200, 176, 236, fill="white", width=3, tags="ball")
        c.create_arc(140, 200, 176, 236, start=0, extent=180, fill="#e33", width=3, tags="ball")
        self.motion("ball", 500, lambda p: (320 * p, -80 * p - 130 * sin(pi * p)))
        c.delete("foe")
        for _ in range(3 if caught else random.randint(0, 2)):
            c.after(250)
            self.motion("ball", 350, lambda p: (16 * sin(2 * pi * p), 0))
        self.burst(478, 138, "gold" if caught else "white", "GOTCHA!" if caught else "")
        c.delete("ball")

    def evolve(self, mon):
        options = [s for s, level in self.evolutions.get(str(mon.pokedex_id), [])
                   if mon.level >= level and s in self.dex.pokemon]
        if not options:
            return ""
        old, new, name = mon.species, self.dex.pokemon[random.choice(options)], mon.name
        old_max = mon.max_hp
        for i in range(12):
            mon.species = new if i % 2 else old
            self.draw()
            self.canvas.update()
            self.canvas.after(max(60, 360 - 30 * i))
        mon.species = new
        mon.hp = max(1, mon.hp + mon.max_hp - old_max)
        self.caught.add(mon.pokedex_id)
        self.burst(160, 220, "gold", "EVOLVED!")
        return f" {name} evolved into {mon.name}!"

    def learn(self, mon):
        known = {m.name for m in mon.moves}
        for entry in mon.species["moves"]:
            name = entry["name"]
            if entry.get("level") != mon.level or name in known or name not in self.dex.moves:
                continue
            new = self.dex.create_move(name)
            if len(mon.moves) < 4:
                mon.moves.append(new)
                continue
            i = min(range(4), key=lambda n: mon.moves[n].power)
            if messagebox.askyesno("New move!", f"{mon.name} can learn {name} ({new.type}, "
                                   f"{new.power} power). Forget {mon.moves[i].name}?"):
                mon.moves[i] = new

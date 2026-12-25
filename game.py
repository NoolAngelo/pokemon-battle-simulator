"""Pokémon adventure window. Run: python3 game.py"""
import json
import os
import sys
from pathlib import Path

try:
    import tkinter as tk
except ModuleNotFoundError as error:
    if error.name not in {"tkinter", "_tkinter"}:
        raise
    raise SystemExit(
        "Tkinter is unavailable. Install a Python build with Tk support to run game.py."
    ) from None

from fx import Effects
from main import HEAL_ALL_COST, POTION_COST, POTION_HEAL, Game, Pokemon, load_data

ROOT = Path(__file__).parent
SAVE = ROOT / "save.json"
SPRITES = ROOT / "sprites"
BALL_COST = 10
TYPE_COLORS = dict(zip(
    "normal fighting flying poison ground rock bug ghost steel fire water grass "
    "electric psychic ice dragon dark fairy".split(),
    "#d6d6c2 #f0a39c #cfd8ff #d9a8dc #ecd9a0 #d9cc8c #d3df80 #b8a8d8 #d5d5e3 "
    "#ffb985 #a8c8ff #b2e59b #ffe680 #ffadc4 #c4ecec #bca3ff #bfaea0 #ffcbdc".split(),
))


class App(Effects):
    def __init__(self, root, dex):
        self.dex = dex
        self.game = Game(dex)
        self.rng, self.t = self.game.rng, self.game.trainer
        self.caught, self.images, self.enemy = set(), {}, None
        self.shown, self.streak, self.best, self.badges, self.boss = {}, 0, 0, 0, False
        table = SPRITES / "evolutions.json"
        self.evolutions = json.loads(table.read_text()) if table.exists() else {}
        self.canvas = tk.Canvas(root, width=640, height=320, bg="#bfe3f0", highlightthickness=0)
        self.canvas.pack()
        self.log = tk.Label(root, height=7, wraplength=620, justify="left")
        self.log.pack(fill="x", padx=10)
        self.buttons = tk.Frame(root)
        self.buttons.pack(pady=8)
        if SAVE.exists():
            self.load()
            self.menu("Welcome back!")
        else:
            starters = ((6, "Charizard"), (95, "Onix"), (121, "Starmie"))
            self.show([(name, lambda i=i: self.start(i)) for i, name in starters],
                      "Choose your starter!")

    def show(self, options, message=None):
        if message is not None:
            self.log.config(text=message)
        for widget in self.buttons.winfo_children():
            widget.destroy()
        for i, (text, command, *color) in enumerate(options):
            button = tk.Button(self.buttons, text=text, width=22, command=command)
            if color:
                button.config(bg=color[0], fg="black")
            button.grid(row=i // 3, column=i % 3, padx=3, pady=3)
        self.draw()

    def sprite(self, mon, back):
        folder = ("back/" if back else "") + ("shiny/" if mon.shiny else "")
        path = SPRITES / f"{folder}{mon.pokedex_id}.png"
        if not path.exists():
            path = SPRITES / f"{mon.pokedex_id}.png"
        if not path.exists():
            return None
        if path not in self.images:
            self.images[path] = tk.PhotoImage(file=str(path)).zoom(2)
        return self.images[path]

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.backdrop()
        for mon, x, y, back, bx, by in ((self.enemy, 480, 120, False, 20, 20),
                                        (self.game.active, 160, 220, True, 380, 240)):
            if not mon:
                continue
            image = self.sprite(mon, back)
            if image:
                c.create_image(x, y, image=image, tags="me" if back else "foe")
            else:
                c.create_oval(x - 50, y - 50, x + 50, y + 50, fill=TYPE_COLORS[mon.types[0]],
                              tags="me" if back else "foe")
            hp = self.shown.get(id(mon), mon.hp)
            c.create_rectangle(bx, by, bx + 240, by + 62, fill="white")
            c.create_text(bx + 8, by + 6, anchor="nw", fill="black",
                          text=f"{'★ ' if mon.shiny else ''}{mon.name}  Lv.{mon.level}  "
                               f"{mon.status or ''}\nHP {hp}/{mon.max_hp}")
            ratio = hp / mon.max_hp
            color = "#2a2" if ratio > 0.5 else "#da2" if ratio > 0.2 else "#d33"
            c.create_rectangle(bx + 8, by + 46, bx + 8 + 224 * ratio, by + 54, fill=color, width=0)

    def add(self, mon):
        self.t.team.append(mon)
        self.caught.add(mon.pokedex_id)

    def start(self, species_id):
        self.add(self.dex.create_pokemon(species_id, 25, self.rng))
        self.menu("Your adventure begins!")

    def menu(self, message):
        self.enemy = None
        self.save()
        t = self.t
        gym = [("★ Challenge Gym", lambda: self.encounter(True))] if self.badges < t.stage // 10 else []
        self.show(
            [("Explore", self.encounter), ("Team", self.team),
             (f"Heal team ({HEAL_ALL_COST})", self.heal_all), *gym],
            f"{message}\nStage {t.stage} | Trainer Lv.{t.level} | Coins {t.coins} | "
            f"Pokédex {len(self.caught)}/{len(self.dex.pokemon)}\n"
            f"Badges {self.badges} | Win streak {self.streak} (best {self.best})")

    def encounter(self, boss=False):
        self.boss = boss
        # Stronger species unlock with stage; all can appear from about stage 34.
        cap = 320 + self.t.stage * 12
        pool = [i for i, s in self.dex.pokemon.items() if sum(s["stats"].values()) <= cap]
        level = max(2, self.t.stage * 3 // 2 + 3 + self.rng.randint(-2, 2))
        if boss:
            pool = sorted(pool, key=lambda i: sum(self.dex.pokemon[i]["stats"].values()))[-20:]
            level += 4
        self.enemy = self.dex.create_pokemon(self.rng.choice(pool), level, self.rng)
        self.enemy.shiny = self.rng.random() < 0.05 + min(self.streak, 20) / 200
        mon = self.game.active
        mon.stages = dict.fromkeys(mon.stages, 0)
        self.show([], "The Gym Leader steps up!" if boss else "The grass rustles...")
        self.canvas.move("foe", 320, 0)
        self.motion("foe", 450, lambda p: (-320 * p, 0))
        if self.enemy.shiny:
            self.burst(480, 120, "gold", "SHINY!")
        self.battle_menu(f"{'Leader sends out' if boss else 'A wild'} {self.enemy.name}!")

    def battle_menu(self, message):
        moves = [m for m in self.game.active.moves if m.current_pp > 0]
        moves = moves or [self.dex.create_move("struggle")]
        options = [(f"{m.name.replace('-', ' ').title()} {m.current_pp}/{m.max_pp}",
                    lambda m=m: self.turn(m), TYPE_COLORS.get(m.type, "white")) for m in moves]
        options += [(f"Poké Ball ({BALL_COST})", self.throw),
                    (f"Potion ({POTION_COST})", self.potion), ("Switch", self.team),
                    ("Run", self.run)]
        self.show(options, message)

    def turn(self, move=None, message=""):
        mon, enemy = self.game.active, self.enemy
        actions = [(enemy, mon, self.game.choose_enemy_action(enemy, mon)[3])]
        if move:
            actions.append((mon, enemy, move))
        actions.sort(reverse=True, key=lambda a: (
            a[2].data["priority"],
            a[0].stat("speed") * (0.5 if a[0].status == "paralysis" else 1),
            self.rng.random()))
        lines = [message]
        self.show([])
        for user, target, used in actions:
            if user.fainted() or target.fainted():
                break
            before = {id(m): m.hp for m in (user, target)}
            lines.append(self.game.battle.execute_move(user, target, used))
            self.attack(user, target, used, before, TYPE_COLORS.get(used.type, "white"))
            if "flinched!" in lines[-1]:
                break
        lines += [self.game.battle.end_turn(p) for p in (mon, enemy) if not p.fainted()]
        text = " ".join(line for line in lines if line).replace("\n", " ")
        if mon.fainted():
            mon.hp, mon.status = max(1, mon.max_hp // 4), None
            self.streak = 0
            self.menu(f"{text}\n{mon.name} fainted and needs rest.")
        elif enemy.fainted():
            self.win(text)
        else:
            self.battle_menu(text)

    def win(self, text):
        t, mon = self.t, self.game.active
        exp, coins = self.rng.randint(40, 80), self.rng.randint(15, 34)
        self.streak += 1
        self.best = max(self.best, self.streak)
        coins = coins * (10 + min(self.streak, 10)) // 10
        if self.boss:
            self.badges += 1
            coins += 150
            text += f" You earned badge #{self.badges}!"
        t.experience += exp
        t.coins += coins
        t.stage += 1
        if mon.level < 100:
            old_max_hp = mon.max_hp
            mon.level += 1
            mon.hp += mon.max_hp - old_max_hp
            self.enemy = None
            self.learn(mon)
            text += self.evolve(mon)
        while t.experience >= t.level * 100:
            t.experience -= t.level * 100
            t.level += 1
            for p in t.team:
                p.full_heal()
        self.menu(f"{text}\nVictory! +{exp} EXP, +{coins} coins. {mon.name} is Lv.{mon.level}.")

    def spend(self, cost):
        if self.t.coins < cost:
            self.log.config(text="Not enough coins.")
            return False
        self.t.coins -= cost
        return True

    def throw(self):
        if self.boss:
            self.log.config(text="You can't catch a Leader's Pokémon!")
            return
        if not self.spend(BALL_COST):
            return
        e = self.enemy
        chance = (1 - 0.7 * e.hp / e.max_hp) * (1 if sum(e.base_stats.values()) < 500 else 0.35)
        caught = self.rng.random() < chance + (0.15 if e.status else 0)
        self.show([])
        self.throw_ball(caught)
        if caught:
            self.add(e)
            self.t.stage += 1
            self.menu(f"Gotcha! {e.name} was caught!")
        else:
            self.turn(message="It broke free!")

    def run(self):
        self.streak = 0
        self.menu("You got away.")

    def potion(self):
        mon = self.game.active
        if mon.hp == mon.max_hp:
            self.log.config(text="HP is already full.")
        elif self.spend(POTION_COST):
            self.game.active.heal(POTION_HEAL)
            self.turn(message="You used a Potion.")

    def heal_all(self):
        if self.spend(HEAL_ALL_COST):
            for p in self.t.team:
                p.full_heal()
            self.menu("Your team is fully healed.")

    def team(self):
        self.show([])
        box = tk.Listbox(self.buttons, width=60, height=6)
        for p in self.t.team:
            box.insert("end", f"{p.name}  Lv.{p.level}  {p.type_text}  HP {p.hp}/{p.max_hp}")
        box.selection_set(self.t.active)
        box.grid(row=0)
        tk.Button(self.buttons, text="Choose",
                  command=lambda: self.pick(box.curselection())).grid(row=1)

    def pick(self, selected):
        if not selected:
            return
        if self.enemy and self.t.team[selected[0]].fainted():
            self.battle_menu("That Pokémon has fainted.")
            return
        changed = selected[0] != self.t.active
        self.t.active = selected[0]
        mon = self.game.active
        if not self.enemy:
            self.menu(f"{mon.name} leads your team.")
        elif changed:
            mon.stages = dict.fromkeys(mon.stages, 0)
            self.turn(message=f"Go, {mon.name}!")
        else:
            self.battle_menu("Back to the fight.")

    def save(self):
        t = self.t
        data = {key: getattr(t, key) for key in ("level", "experience", "coins", "stage", "active")}
        data.update(streak=self.streak, best=self.best, badges=self.badges)
        data["caught"] = sorted(self.caught)
        data["team"] = [{
            "id": p.pokedex_id, "level": p.level, "shiny": p.shiny, "ability": p.ability,
            "hp": p.hp, "status": p.status,
            "moves": [[m.name, m.current_pp] for m in p.moves],
        } for p in t.team]
        temp = SAVE.with_suffix(".tmp")
        temp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temp, SAVE)

    def load(self):
        data = json.loads(SAVE.read_text(encoding="utf-8"))
        for key in ("level", "experience", "coins", "stage", "active"):
            setattr(self.t, key, data[key])
        self.caught = set(data["caught"])
        for key in ("streak", "best", "badges"):
            setattr(self, key, data.get(key, 0))
        for saved in data["team"]:
            moves = []
            for name, pp in saved["moves"]:
                moves.append(self.dex.create_move(name))
                moves[-1].current_pp = pp
            mon = Pokemon(self.dex.pokemon[saved["id"]], saved["level"], moves,
                          saved["ability"], saved["shiny"])
            mon.hp, mon.status = saved["hp"], saved["status"]
            self.t.team.append(mon)


def main():
    try:
        dex = load_data()
    except FileNotFoundError as error:
        sys.exit(str(error))
    root = tk.Tk()
    root.title("Pokémon Adventure")
    root.resizable(False, False)
    App(root, dex)
    root.mainloop()


if __name__ == "__main__":
    main()

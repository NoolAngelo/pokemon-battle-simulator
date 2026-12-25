"""Offline Pokémon battle simulator backed by a local PokeAPI data snapshot."""

from dataclasses import dataclass, field
import json
from pathlib import Path
import random

DATA_DIR = Path(__file__).parent / "data"
POTION_COST = 10
POTION_HEAL = 50
HEAL_ALL_COST = 100
PACK_COSTS = (50, 150, 300)
MOVE_TUTOR_COST = 200
TYPE_ICONS = {
    "fire": "🔥", "water": "💧", "electric": "⚡", "grass": "🌿",
    "ice": "🧊", "fighting": "👊", "poison": "☠️", "ground": "🌍",
    "flying": "🕊️", "psychic": "🧠", "bug": "🐛", "rock": "🪨",
    "ghost": "👻", "dragon": "🐉", "dark": "🌙", "steel": "⚙️",
    "fairy": "🧚",
}


def load_data():
    try:
        with (DATA_DIR / "pokemon.json").open(encoding="utf-8") as file:
            pokemon_data = json.load(file)["pokemon"]
        with (DATA_DIR / "moves.json").open(encoding="utf-8") as file:
            move_data = json.load(file)["moves"]
        with (DATA_DIR / "type_chart.json").open(encoding="utf-8") as file:
            type_chart = json.load(file)["types"]
    except FileNotFoundError as error:
        raise FileNotFoundError(
            "PokeAPI data is missing. Run `python download_pokeapi.py` first."
        ) from error
    return Pokedex(pokemon_data, move_data, type_chart)


@dataclass
class Move:
    data: dict
    current_pp: int = field(init=False)

    def __post_init__(self):
        self.current_pp = self.max_pp

    @property
    def name(self):
        return self.data["name"]

    @property
    def type(self):
        return self.data["type"]

    @property
    def category(self):
        return self.data["category"]

    @property
    def power(self):
        return self.data["power"] or 0

    @property
    def accuracy(self):
        return self.data["accuracy"] or 100

    @property
    def max_pp(self):
        return self.data["pp"] or 10


@dataclass
class Pokemon:
    species: dict
    level: int
    moves: list[Move]
    ability: str
    shiny: bool = False
    hp: int = 0
    status: str | None = None
    stages: dict = field(default_factory=lambda: {
        "attack": 0, "defense": 0, "special-attack": 0,
        "special-defense": 0, "speed": 0, "accuracy": 0, "evasion": 0,
    })

    def __post_init__(self):
        self.level = max(1, min(100, self.level))
        self.hp = self.max_hp

    @property
    def name(self):
        return self.species["name"].replace("-", " ").title()

    @property
    def pokedex_id(self):
        return self.species["id"]

    @property
    def types(self):
        return self.species["types"]

    @property
    def type_text(self):
        return "/".join(self.types)

    @property
    def base_stats(self):
        return self.species["stats"]

    def stat(self, name):
        base = self.base_stats[name]
        if name == "hp":
            return ((2 * base + 31) * self.level // 100) + self.level + 10
        value = ((2 * base + 31) * self.level // 100) + 5
        stage = self.stages.get(name, 0)
        ratio = (2 + stage) / 2 if stage >= 0 else 2 / (2 - stage)
        return max(1, int(value * ratio))

    @property
    def max_hp(self):
        return self.stat("hp")

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + max(0, amount))

    def damage(self, amount):
        self.hp = max(0, self.hp - max(0, amount))

    def fainted(self):
        return self.hp <= 0

    def full_heal(self):
        self.hp = self.max_hp
        self.status = None
        self.stages = {name: 0 for name in self.stages}
        for move in self.moves:
            move.current_pp = move.max_pp


class Pokedex:
    def __init__(self, pokemon, moves, type_chart):
        self.pokemon = {entry["id"]: entry for entry in pokemon}
        self.moves = {entry["name"]: entry for entry in moves}
        self.type_chart = type_chart
        if not self.pokemon or not self.moves or not self.type_chart:
            raise ValueError("PokeAPI data files must contain Pokémon, moves, and types.")

    def create_pokemon(self, pokedex_id, level=1, rng=None):
        rng = rng or random
        species = self.pokemon[pokedex_id]
        learned = [
            entry for entry in species["moves"]
            if "level-up" in entry["methods"]
            and entry["level"] is not None
            and entry["level"] <= level
            and entry["name"] in self.moves
        ]
        if not learned:
            learned = [
                entry for entry in species["moves"]
                if entry["name"] in self.moves
            ]
        selected = rng.sample(learned, min(4, len(learned)))
        abilities = [ability["name"] for ability in species["abilities"] if not ability["hidden"]]
        if not abilities:
            abilities = [ability["name"] for ability in species["abilities"]]
        return Pokemon(
            species=species,
            level=level,
            moves=[Move(self.moves[entry["name"]]) for entry in selected],
            ability=rng.choice(abilities) if abilities else "unknown",
        )

    def create_move(self, name):
        return Move(self.moves[name])

    def effectiveness(self, attack_type, defender):
        chart = self.type_chart.get(attack_type, {})
        result = 1.0
        for defender_type in defender.types:
            result *= chart.get(defender_type, 1.0)
        return result


class BattleSystem:
    def __init__(self, pokedex, rng=None):
        self.dex = pokedex
        self.rng = rng or random.Random()

    def calculate_damage(self, attacker, defender, move):
        if move.category == "status" or move.power <= 0:
            return 0
        effectiveness = self.dex.effectiveness(move.type, defender)
        if effectiveness == 0:
            return 0
        attack_name = "attack" if move.category == "physical" else "special-attack"
        defense_name = "defense" if move.category == "physical" else "special-defense"
        attack = attacker.stat(attack_name)
        defense = max(1, defender.stat(defense_name))
        damage = (((2 * attacker.level // 5 + 2) * move.power * attack // defense) // 50) + 2
        damage = int(damage * effectiveness)
        if move.type in attacker.types:
            damage = int(damage * 1.5)
        critical_rate = move.data["critical_hit_rate"]
        critical_chance = {0: 6.25, 1: 12.5, 2: 25.0, 3: 33.3}.get(critical_rate, 6.25)
        if self.rng.random() < critical_chance / 100:
            damage = int(damage * 1.5)
        if attacker.status == "burn" and move.category == "physical":
            damage //= 2
        return max(1, int(damage * self.rng.uniform(0.85, 1.0)))

    def execute_move(self, attacker, defender, move):
        if move.name != "struggle":
            if move.current_pp <= 0:
                return f"{attacker.name}'s {move.name} has no PP left!"
            move.current_pp -= 1
        if not self._can_act(attacker):
            return f"{attacker.name} is {attacker.status} and cannot move!"
        accuracy = move.accuracy
        accuracy_stage = attacker.stages["accuracy"]
        evasion_stage = defender.stages["evasion"]
        accuracy *= (3 + accuracy_stage) / 3 if accuracy_stage >= 0 else 3 / (3 - accuracy_stage)
        accuracy /= (3 + evasion_stage) / 3 if evasion_stage >= 0 else 3 / (3 - evasion_stage)
        if self.rng.randint(1, 100) > min(100, accuracy):
            return f"{attacker.name}'s {move.name} missed!"

        message = f"{attacker.name} used {move.name.replace('-', ' ').title()}!"
        damage = self.calculate_damage(attacker, defender, move)
        if damage and move.data.get("max_hits"):
            hits = self.rng.randint(move.data.get("min_hits") or 1, move.data["max_hits"])
            damage *= hits
            message += f"\nHit {hits} times!"
        if damage:
            defender.damage(damage)
            message += f"\nIt dealt {damage} damage!"
            multiplier = self.dex.effectiveness(move.type, defender)
            if multiplier == 0:
                message += "\nIt has no effect..."
            elif multiplier < 1:
                message += "\nIt's not very effective..."
            elif multiplier > 1:
                message += "\nIt's super effective!"
        message += self._apply_effects(attacker, defender, move, damage)
        if defender.fainted():
            message += f"\n{defender.name} fainted!"
        return message

    def _can_act(self, pokemon):
        if pokemon.status == "paralysis":
            return self.rng.random() >= 0.25
        cure = {"sleep": 0.33, "freeze": 0.2, "confusion": 0.33}.get(pokemon.status)
        if cure is None:
            return True
        if self.rng.random() < cure:
            pokemon.status = None
            return True
        if pokemon.status != "confusion":
            return False
        if self.rng.random() < 0.5:
            pokemon.damage(max(1, pokemon.stat("attack") // 4))
            return False
        return True

    def _apply_effects(self, attacker, defender, move, damage):
        data = move.data
        target = attacker if data["target"] in {
            "user", "users-field", "user-and-allies", "user-or-ally"
        } else defender
        messages = []
        ailment = data["ailment"]
        chance = data["ailment_chance"]
        if ailment in {
            "burn", "freeze", "paralysis", "poison", "toxic",
            "badly-poisoned", "sleep", "confusion",
        }:
            status = "badly poisoned" if ailment in {"toxic", "badly-poisoned"} else ailment
            immune = (
                (status == "burn" and "fire" in target.types)
                or (status == "freeze" and "ice" in target.types)
                or (status == "paralysis" and "electric" in target.types)
                or (status in {"poison", "badly poisoned"} and {"poison", "steel"}.intersection(target.types))
            )
            if target.status is None and not immune and self.rng.randint(1, 100) <= chance:
                target.status = status
                messages.append(f"{target.name} was {status}!")
        healing = data["healing"]
        drain = data["drain"]
        if healing > 0:
            amount = target.max_hp * healing // 100
            target.heal(amount)
            messages.append(f"{target.name} restored {amount} HP!")
        elif healing < 0:
            amount = attacker.max_hp * abs(healing) // 100
            attacker.damage(amount)
            messages.append(f"{attacker.name} took {amount} recoil damage!")
        if drain and damage:
            amount = damage * abs(drain) // 100
            if drain > 0:
                attacker.heal(amount)
                messages.append(f"{attacker.name} restored {amount} HP!")
            else:
                attacker.damage(amount)
                messages.append(f"{attacker.name} took {amount} recoil damage!")
        if data["flinch_chance"] and self.rng.randint(1, 100) <= data["flinch_chance"]:
            messages.append(f"{defender.name} flinched!")
        if data["stat_changes"] and self.rng.randint(1, 100) <= data["stat_chance"]:
            for change in data["stat_changes"]:
                stat = change["stat"]
                if stat in target.stages:
                    target.stages[stat] = max(-6, min(6, target.stages[stat] + change["change"]))
                    direction = "rose" if change["change"] > 0 else "fell"
                    messages.append(f"{target.name}'s {stat.replace('-', ' ')} {direction}!")
        return "".join(f"\n{message}" for message in messages)

    def end_turn(self, pokemon):
        fractions = {"burn": 16, "poison": 8, "badly poisoned": 6}
        if pokemon.status not in fractions:
            return ""
        damage = max(1, pokemon.max_hp // fractions[pokemon.status])
        pokemon.damage(damage)
        return f"{pokemon.name} is hurt by its {pokemon.status} ({damage} damage)."


@dataclass
class Trainer:
    level: int = 1
    experience: int = 0
    coins: int = 100
    stage: int = 1
    team: list[Pokemon] = field(default_factory=list)
    active: int = 0


class Game:
    def __init__(self, dex):
        self.dex = dex
        self.rng = random.Random()
        self.battle = BattleSystem(dex, self.rng)
        self.trainer = Trainer()

    def start(self):
        print("POKÉMON BATTLE SIMULATOR")
        print("Choose a starter: 1) Ash / Charizard  2) Brock / Onix  3) Misty / Starmie")
        starter_id = {1: 6, 2: 95, 3: 121}[self.ask_int("Choice: ", {1, 2, 3})]
        starter = self.dex.create_pokemon(starter_id, 25, self.rng)
        self.trainer.team.append(starter)
        print(f"{starter.name} is ready! Type: {starter.type_text}")
        self.main_menu()

    @property
    def active(self):
        return self.trainer.team[self.trainer.active] if self.trainer.team else None

    def main_menu(self):
        while True:
            print(f"\nTrainer Lv.{self.trainer.level} | EXP {self.trainer.experience} | "
                  f"Coins {self.trainer.coins} | Stage {self.trainer.stage}")
            print("1) Battle  2) Collection  3) Shop  4) Status  5) Exit")
            choice = self.ask_int("Choose: ", set(range(1, 6)))
            if choice == 1:
                self.arena()
            elif choice == 2:
                self.collection()
            elif choice == 3:
                self.shop()
            elif choice == 4:
                self.status()
            else:
                print("Thanks for playing!")
                return

    def arena(self):
        if not self.active:
            print("Add a Pokémon to your collection first.")
            return
        enemy = self.create_enemy()
        print(f"\nStage {self.trainer.stage}: wild {enemy.name} appeared!")
        won = self.run_battle(self.active, enemy)
        if won:
            exp, coins = self.rng.randint(20, 49), self.rng.randint(15, 34)
            self.trainer.experience += exp
            self.trainer.coins += coins
            self.trainer.stage += 1
            print(f"Victory! +{exp} EXP, +{coins} coins.")
            while self.trainer.experience >= self.trainer.level * 100:
                self.trainer.experience -= self.trainer.level * 100
                self.trainer.level += 1
                for pokemon in self.trainer.team:
                    pokemon.full_heal()
                print(f"Level up! Trainer is now level {self.trainer.level}; team healed.")
            if self.rng.randrange(100) < 12:
                rare = self.create_rare()
                self.trainer.team.append(rare)
                print(f"A rare {rare.name} joined your team!")
        else:
            print("Defeat! Your active Pokémon needs rest.")
            self.active.hp = max(1, self.active.max_hp // 4)
            self.active.status = None
            self.active.stages = {name: 0 for name in self.active.stages}

    def create_enemy(self):
        common = [19, 16, 74, 129]
        uncommon = [25, 7, 4, 1]
        rare = [130, 143, 6, 9, 3]
        pool = common if self.trainer.stage <= 5 else common + uncommon
        if self.trainer.stage > 15:
            pool += rare
        level = max(1, self.trainer.level + self.rng.randint(-2, 2) + self.trainer.stage // 5)
        enemy = self.dex.create_pokemon(self.rng.choice(pool), level, self.rng)
        enemy.shiny = self.rng.randrange(100) < 5
        return enemy

    def create_rare(self):
        choices = [150, 151, 245, 384, 130, 143, 6, 9, 3, 26]
        level = self.trainer.level + self.rng.randrange(5)
        pokemon = self.dex.create_pokemon(self.rng.choice(choices), level, self.rng)
        pokemon.shiny = self.rng.randrange(100) < 25
        return pokemon

    def run_battle(self, player, enemy):
        turn = 0
        while not player.fainted() and not enemy.fainted():
            turn += 1
            print(f"\nTurn {turn}: {player.name} {player.hp}/{player.max_hp} HP | "
                  f"{enemy.name} {enemy.hp}/{enemy.max_hp} HP")
            if all(move.current_pp <= 0 for move in player.moves):
                struggle = self.dex.create_move("struggle")
                player_action = (player, enemy, struggle.data["priority"], struggle)
                print(f"{player.name} has run out of PP and must use Struggle.")
            else:
                player_action = self.choose_player_action(player, enemy)
            enemy_action = self.choose_enemy_action(enemy, player)
            actions = [player_action, enemy_action]
            actions.sort(key=lambda action: (
                -action[2], -action[0].stat("speed") * (0.25 if action[0].status == "paralysis" else 1),
                self.rng.random(),
            ))
            for user, target, priority, move in actions:
                if player.fainted() or enemy.fainted():
                    break
                if move is None:
                    if self.trainer.coins >= POTION_COST:
                        self.trainer.coins -= POTION_COST
                        user.heal(POTION_HEAL)
                        print(f"Potion restored {POTION_HEAL} HP to {user.name}.")
                    continue
                print(self.battle.execute_move(user, target, move))
            for pokemon in (player, enemy):
                if not pokemon.fainted():
                    message = self.battle.end_turn(pokemon)
                    if message:
                        print(message)
        return not player.fainted()

    def choose_player_action(self, player, enemy):
        while True:
            print("Moves:")
            for index, move in enumerate(player.moves, 1):
                icon = TYPE_ICONS.get(move.type, "⭐")
                print(f"{index}) {icon} {move.name.replace('-', ' ').title()} "
                      f"[{move.type}/{move.category}, {move.power} power, "
                      f"{move.current_pp}/{move.max_pp} PP]")
            print(f"{len(player.moves) + 1}) Potion ({POTION_COST} coins)  "
                  f"{len(player.moves) + 2}) Move details")
            choice = self.ask_int("Action: ", set(range(1, len(player.moves) + 3)))
            if choice <= len(player.moves):
                move = player.moves[choice - 1]
                if move.current_pp <= 0:
                    print(f"{move.name} has no PP.")
                    continue
                return player, enemy, move.data["priority"], move
            if choice == len(player.moves) + 1:
                if self.trainer.coins < POTION_COST:
                    print("Not enough coins.")
                    continue
                return player, enemy, 6, None
            self.show_moves(player)

    def choose_enemy_action(self, enemy, player):
        available = [move for move in enemy.moves if move.current_pp > 0]
        if not available:
            move = self.dex.create_move("struggle")
        elif self.rng.randrange(100) < 70:
            move = max(available, key=lambda item: item.power * self.dex.effectiveness(item.type, player))
        else:
            move = self.rng.choice(available)
        return enemy, player, move.data["priority"], move

    def show_moves(self, pokemon):
        for move in pokemon.moves:
            print(f"{move.name}: {move.type} {move.category}; {move.power} power, "
                  f"{move.accuracy}% accuracy, {move.current_pp}/{move.max_pp} PP. {move.data['effect']}")

    def collection(self):
        if not self.trainer.team:
            print("Your collection is empty.")
            return
        for index, pokemon in enumerate(self.trainer.team, 1):
            active = " [active]" if index - 1 == self.trainer.active else ""
            shiny = " shiny" if pokemon.shiny else ""
            print(f"{index}) {pokemon.name}{shiny}{active} Lv.{pokemon.level} "
                  f"{pokemon.type_text} HP {pokemon.hp}/{pokemon.max_hp}")
        print(f"{len(self.trainer.team) + 1}) Heal all ({HEAL_ALL_COST} coins)  "
              f"{len(self.trainer.team) + 2}) Details  0) Back")
        choices = set(range(0, len(self.trainer.team) + 3))
        choice = self.ask_int("Choose: ", choices)
        if 1 <= choice <= len(self.trainer.team):
            self.trainer.active = choice - 1
        elif choice == len(self.trainer.team) + 1:
            if self.trainer.coins < HEAL_ALL_COST:
                print("Not enough coins.")
                return
            self.trainer.coins -= HEAL_ALL_COST
            for pokemon in self.trainer.team:
                pokemon.full_heal()
            print("Your team is fully healed.")
        elif choice == len(self.trainer.team) + 2:
            detail = self.ask_int("Pokémon number (0 to cancel): ",
                                  set(range(len(self.trainer.team) + 1)))
            if detail:
                self.show_details(self.trainer.team[detail - 1])

    def show_details(self, pokemon):
        stats = pokemon.base_stats
        print(f"\n{pokemon.name} #{pokemon.pokedex_id} | {pokemon.type_text} | "
              f"Lv.{pokemon.level} | Ability: {pokemon.ability}")
        print(f"Height: {pokemon.species['height'] / 10:.1f} m | "
              f"Weight: {pokemon.species['weight'] / 10:.1f} kg | "
              f"Base EXP: {pokemon.species['base_experience']}")
        abilities = [
            f"{ability['name']}{' (hidden)' if ability['hidden'] else ''}"
            for ability in pokemon.species["abilities"]
        ]
        print("Abilities:", ", ".join(abilities))
        print(f"HP {pokemon.hp}/{pokemon.max_hp} | ATK {pokemon.stat('attack')} | "
              f"DEF {pokemon.stat('defense')} | SpA {pokemon.stat('special-attack')} | "
              f"SpD {pokemon.stat('special-defense')} | SPE {pokemon.stat('speed')}")
        print("Base stats:", ", ".join(f"{key}: {value}" for key, value in stats.items()))
        print("Moves:", ", ".join(move.name.replace("-", " ").title() for move in pokemon.moves))
        print("Artwork:", pokemon.species["sprites"]["official_artwork"] or "not available")

    def shop(self):
        print(f"\nShop | Coins: {self.trainer.coins}")
        print(f"1) Basic pack ({PACK_COSTS[0]})  2) Premium ({PACK_COSTS[1]})  "
              f"3) Ultra ({PACK_COSTS[2]})  4) Move tutor ({MOVE_TUTOR_COST})  5) Back")
        choice = self.ask_int("Choose: ", {1, 2, 3, 4, 5})
        if choice == 5:
            return
        cost = MOVE_TUTOR_COST if choice == 4 else PACK_COSTS[choice - 1]
        if self.trainer.coins < cost:
            print("Not enough coins.")
            return
        if choice == 4:
            if self.trainer.team:
                self.move_tutor()
            else:
                print("Your collection is empty.")
            return
        self.trainer.coins -= cost
        rare_chance = {1: 0, 2: 40, 3: 80}[choice]
        if self.rng.randrange(100) < rare_chance:
            pokemon = self.create_rare()
        else:
            pools = {
                1: [19, 16, 74, 129, 104],
                2: [25, 7, 4, 1, 105, 26],
                3: [6, 9, 3, 26, 130],
            }
            level_range = {
                1: (1, max(1, self.trainer.level)),
                2: (self.trainer.level, self.trainer.level + 2),
                3: (self.trainer.level + 1, self.trainer.level + 4),
            }
            level = self.rng.randint(*level_range[choice])
            pokemon = self.dex.create_pokemon(self.rng.choice(pools[choice]), level, self.rng)
        shiny_chance = {1: 5, 2: 15, 3: 30}[choice]
        pokemon.shiny |= self.rng.randrange(100) < shiny_chance
        self.trainer.team.append(pokemon)
        print(f"You got {pokemon.name}{' (shiny!)' if pokemon.shiny else ''}!")

    def move_tutor(self):
        index = self.ask_int(
            f"Choose Pokémon (1-{len(self.trainer.team)}, 0 to cancel): ",
            set(range(len(self.trainer.team) + 1)),
        )
        if not index:
            return
        pokemon = self.trainer.team[index - 1]
        known = {move.name for move in pokemon.moves}
        candidates = [
            data for data in self.dex.moves.values()
            if data["name"] not in known and data["name"] != "struggle"
            and (data["type"] in pokemon.types or data["type"] == "normal")
        ]
        if not candidates:
            print("No new compatible moves found.")
            return
        candidates = self.rng.sample(candidates, min(8, len(candidates)))
        for number, move in enumerate(candidates, 1):
            print(f"{number}) {move['name'].replace('-', ' ').title()} "
                  f"({move['type']}, {move['power'] or 0} power)")
        choice = self.ask_int("Move (0 to cancel): ", set(range(len(candidates) + 1)))
        if not choice:
            return
        move = self.dex.create_move(candidates[choice - 1]["name"])
        if len(pokemon.moves) == 4:
            for number, old_move in enumerate(pokemon.moves, 1):
                print(f"{number}) {old_move.name}")
            replace = self.ask_int("Replace move (0 to cancel): ", set(range(5)))
            if not replace:
                return
            pokemon.moves[replace - 1] = move
        else:
            pokemon.moves.append(move)
        self.trainer.coins -= MOVE_TUTOR_COST
        print(f"{pokemon.name} learned {move.name}!")

    def status(self):
        print(f"Trainer level {self.trainer.level} | EXP {self.trainer.experience}/"
              f"{self.trainer.level * 100} | Coins {self.trainer.coins} | "
              f"Stage {self.trainer.stage} | Pokémon {len(self.trainer.team)}")
        if self.active:
            self.show_details(self.active)

    def ask_int(self, prompt, choices):
        while True:
            try:
                choice = int(input(prompt))
            except ValueError:
                print("Enter a number.")
                continue
            if choice in choices:
                return choice
            print("Invalid choice.")


def main():
    try:
        Game(load_data()).start()
    except FileNotFoundError as error:
        print(error)


if __name__ == "__main__":
    main()

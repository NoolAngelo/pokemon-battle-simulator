import random
import unittest

from main import BattleSystem, load_data


class PokeApiDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dex = load_data()

    def test_snapshot_contains_all_default_species_and_moves(self):
        self.assertEqual(len(self.dex.pokemon), 1025)
        self.assertEqual(len(self.dex.type_chart), 18)
        for species in self.dex.pokemon.values():
            for learned_move in species["moves"]:
                self.assertIn(learned_move["name"], self.dex.moves)

    def test_skuntank_uses_pokeapi_types_and_base_stats(self):
        skuntank = self.dex.pokemon[435]
        self.assertEqual(skuntank["types"], ["poison", "dark"])
        self.assertEqual(
            skuntank["stats"],
            {
                "hp": 103,
                "attack": 93,
                "defense": 67,
                "special-attack": 71,
                "special-defense": 61,
                "speed": 84,
            },
        )
        self.assertTrue(skuntank["abilities"])
        self.assertTrue(skuntank["sprites"]["official_artwork"])
        self.assertIn("height", skuntank)
        self.assertIn("weight", skuntank)
        self.assertIn("base_experience", skuntank)


class BattleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dex = load_data()

    def test_type_effectiveness_and_damage(self):
        rng = random.Random(42)
        battle = BattleSystem(self.dex, rng)
        charizard = self.dex.create_pokemon(6, 25, rng)
        venusaur = self.dex.create_pokemon(3, 25, rng)
        flamethrower = self.dex.create_move("flamethrower")

        self.assertEqual(self.dex.effectiveness("fire", venusaur), 2.0)
        self.assertGreater(battle.calculate_damage(charizard, venusaur, flamethrower), 0)

    def test_toxic_and_struggle_use_downloaded_move_effects(self):
        battle = BattleSystem(self.dex, random.Random(42))
        attacker = self.dex.create_pokemon(435, 50, random.Random(2))
        defender = self.dex.create_pokemon(4, 50, random.Random(3))

        battle.execute_move(attacker, defender, self.dex.create_move("toxic"))
        self.assertEqual(defender.status, "badly poisoned")

        struggle = self.dex.create_move("struggle")
        before = attacker.hp
        battle.execute_move(attacker, defender, struggle)
        self.assertLess(attacker.hp, before)

    def test_api_stat_moves_apply_to_the_correct_pokemon(self):
        battle = BattleSystem(self.dex, random.Random(42))
        attacker = self.dex.create_pokemon(6, 25, random.Random(2))
        defender = self.dex.create_pokemon(3, 25, random.Random(3))

        battle.execute_move(attacker, defender, self.dex.create_move("swords-dance"))
        battle.execute_move(attacker, defender, self.dex.create_move("growl"))

        self.assertEqual(attacker.stages["attack"], 2)
        self.assertEqual(defender.stages["attack"], -1)


if __name__ == "__main__":
    unittest.main()

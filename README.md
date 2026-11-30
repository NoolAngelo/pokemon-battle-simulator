# Pokémon Battle Simulator

A turn-based Pokémon battle and collection game written in Python. It uses a local snapshot of PokeAPI data, so battles run offline and need no third-party packages.

## Run in VS Code

1. Install Python 3.10+ and the Microsoft Python extension.
2. Open this folder in VS Code and select a Python interpreter.
3. Run `main.py` in the integrated terminal, or press **F5** to launch the configured debugger.

From a terminal:

```bash
python3 main.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## PokeAPI data

The checked-in `data/` snapshot contains all 1,025 default Pokémon, their stats, types, abilities, sprites and learnsets; details for 799 moves; and the 18-type damage chart. Data was downloaded from [PokeAPI](https://pokeapi.co/).

Refresh it when needed:

```bash
python3 download_pokeapi.py
```

Refreshing requires an internet connection. Running the game does not.

## Gameplay

- Choose Charizard, Onix, or Starmie as a starter.
- Battle opponents, earn experience and coins, and progress through stages.
- Collect Pokémon, heal your team, buy packs, and teach moves with the tutor.
- Use type matchups, status effects, move PP, abilities, and shiny variants.

Abilities and artwork are shown as PokeAPI data; ability effects and artwork rendering are not part of this console simulator.

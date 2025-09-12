# Pokemon Battle Simulator

A console-based, turn-based battle simulator written in Kotlin. It implements Pokemon-inspired battle mechanics (types, status, stat stages, STAB, critical hits), a collection/progression loop, and a shop with pack openings and a move tutor.

## Features

- Battle mechanics
	- 18-type effectiveness chart with resistances, immunities, and STAB
	- Damage calculation with level, attack/defense, critical hits, and randomness
	- Status conditions: Burn, Freeze, Paralyze, Poison, Badly Poisoned, Sleep, Confusion
	- Stat stage changes: Attack, Defense, Sp. Atk, Sp. Def, Speed, Accuracy, Evasion
	- End-of-turn effects for burn and poison
	- Turn order: action priority (move.priority or item) → effective speed → tiebreaker
- Pokemon data
	- Many species across Generations 1–9 (curated subset), including several legendaries
	- Base stats and types per species; level-based stat calculation
	- Shiny variants
- Moves and PP
	- 80+ moves covering Physical, Special, and Status categories
	- Effects such as burn, freeze, paralysis, confusion, flinch, heals, drains, and stat changes
- Progression and collection
	- Coins from battles, player level, and stage progression
	- Shop with three pack tiers (Basic, Premium, Ultra)
	- Move Tutor (teach additional moves; costs coins)
- Starters
	- Choose between fire-, rock-, or water-oriented starters

## Requirements

- JDK 17+
- Either:
	- Gradle (local install), or
	- Kotlin CLI tools

Quick install on macOS (Homebrew):

```bash
brew install openjdk@17
brew install gradle
brew install kotlin
```

## Build and Run

Option A — Gradle (recommended):

```bash
# From the project root
gradle run     # or: ./gradlew run if wrapper scripts are present
```

Run tests:

```bash
gradle test    # or: ./gradlew test if wrapper scripts are present
```

Option B — Kotlin CLI:

```bash
# From the project root
kotlinc *.kt -include-runtime -d battle.jar
java -jar battle.jar
```

## How to Play

1. Launch the game and pick a starter.
2. Use the main menu to:
   - Battle: fight opponents and earn coins/EXP
   - Collection: view, heal, and set your active Pokemon
   - Shop: open packs or use the Move Tutor
   - Status: check player and active Pokemon details
3. In battle, select a move, view move details, or use a potion.

## Project Structure

- `Main.kt` — Entry point, menus, game loop, shop, and collection UI
- `BattleSystem.kt` — Type chart, accuracy/evasion, status, damage, and end-of-turn effects
- `PokemonDatabase.kt` — Species data and `Pokemon`/stats/stat stages/status definitions
- `MoveDatabase.kt` — Move definitions, categories, and effects
- `MoveTutorDatabase.kt` — Additional tutor moves and constraints
- `Constants.kt` — Central game-balance values (costs, odds)
- `build.gradle.kts`, `settings.gradle.kts` — Build configuration
- `test/` — Minimal unit tests (type chart, damage calc, battle flow)
- `SETUP.md` — Environment setup notes

## Notes

- Data is intentionally simplified in places for a compact console experience.
- The shop packs are optional; rarer pulls are more likely in higher tiers.
- Turn order resolution follows: action priority → effective speed → tiebreaker.

## Disclaimer

This is a fan-made project for educational purposes and is not affiliated with or endorsed by Nintendo, Game Freak, or The Pokemon Company. “Pokemon” and related names are trademarks of their respective owners.

"""Download battle sprites from the PokeAPI sprites repository.

The artwork is © The Pokémon Company: keep it for personal use.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
from pathlib import Path
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/"
OUT = Path(__file__).parent / "sprites"


def fetch(name):
    path = OUT / name
    if path.exists():
        return True
    try:
        with urlopen(BASE + name, timeout=30) as response:
            data = response.read()
    except OSError:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".part")
    temp.write_bytes(data)
    temp.replace(path)
    return True


def rows(name):
    url = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv/" + name
    with urlopen(url, timeout=30) as response:
        return list(csv.DictReader(io.StringIO(response.read().decode())))


def save_evolutions():
    levels = {r["evolved_species_id"]: int(r["minimum_level"])
              for r in rows("pokemon_evolution.csv") if r["minimum_level"]}
    table = {}
    for r in rows("pokemon_species.csv"):
        if r["evolves_from_species_id"]:
            # Stone, trade and friendship evolutions have no level: use 36.
            table.setdefault(r["evolves_from_species_id"], []).append(
                [int(r["id"]), levels.get(r["id"], 36)])
    OUT.mkdir(exist_ok=True)
    (OUT / "evolutions.json").write_text(json.dumps(table))


def main():
    save_evolutions()
    folders = ("", "shiny/", "back/", "back/shiny/")
    names = [f"{folder}{i}.png" for folder in folders for i in range(1, 1026)]
    with ThreadPoolExecutor(8) as pool:
        saved = sum(pool.map(fetch, names))
    print(f"{saved}/{len(names)} sprites in {OUT}. Rerun to retry any missing ones.")


if __name__ == "__main__":
    main()

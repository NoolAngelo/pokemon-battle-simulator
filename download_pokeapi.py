"""Download the default Pokédex and its gameplay data from PokeAPI."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://pokeapi.co/api/v2"
DATA_DIR = Path(__file__).parent / "data"
WORKERS = 8
MIRROR = "https://raw.githubusercontent.com/PokeAPI/api-data/master/data/api/v2"
MOVE_FIELDS = {
    "id", "name", "type", "damage_class", "power", "accuracy", "pp",
    "priority", "target", "stat_changes",
}
TYPE_NAMES = (
    "normal", "fighting", "flying", "poison", "ground", "rock", "bug",
    "ghost", "steel", "fire", "water", "grass", "electric", "psychic",
    "ice", "dragon", "dark", "fairy",
)


def fetch_json(url):
    for attempt in range(5):
        try:
            request = Request(url, headers={"User-Agent": "pokemon-battle-simulator/1.0"})
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise
            if attempt == 4:
                raise
            time.sleep(2**attempt)
        except (URLError, TimeoutError, json.JSONDecodeError):
            if attempt == 4:
                raise
            time.sleep(2**attempt)


def fetch_many(urls, label):
    results = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(fetch_json, url): url for url in urls}
        for index, future in enumerate(as_completed(futures), start=1):
            url = futures[future]
            try:
                results[url] = future.result()
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
                raise RuntimeError(f"Failed to download {url}") from error
            if index % 100 == 0 or index == len(futures):
                print(f"{label}: {index}/{len(futures)}")
    return results


def pokemon_record(raw):
    moves = []
    for entry in raw["moves"]:
        methods = [
            detail for detail in entry["version_group_details"]
            if detail["move_learn_method"]["name"] != "level-up"
        ]
        level_details = [
            detail for detail in entry["version_group_details"]
            if detail["move_learn_method"]["name"] == "level-up"
        ]
        if level_details:
            methods.extend(level_details)
        if methods:
            moves.append({
                "name": entry["move"]["name"],
                "methods": sorted({
                    detail["move_learn_method"]["name"] for detail in methods
                }),
                "level": min(
                    (detail["level_learned_at"] for detail in level_details),
                    default=None,
                ),
            })

    return {
        "id": raw["id"],
        "name": raw["name"],
        "base_experience": raw["base_experience"],
        "height": raw["height"],
        "weight": raw["weight"],
        "types": [
            item["type"]["name"]
            for item in sorted(raw["types"], key=lambda item: item["slot"])
        ],
        "stats": {item["stat"]["name"]: item["base_stat"] for item in raw["stats"]},
        "abilities": [
            {
                "name": item["ability"]["name"],
                "hidden": item["is_hidden"],
            }
            for item in sorted(raw["abilities"], key=lambda item: item["slot"])
        ],
        "sprites": {
            "front_default": raw["sprites"]["front_default"],
            "official_artwork": raw["sprites"]["other"]["official-artwork"]["front_default"],
        },
        "moves": sorted(moves, key=lambda move: move["name"]),
    }


def move_record(raw):
    english = next(
        (entry for entry in raw.get("effect_entries") or [] if entry["language"]["name"] == "en"),
        {},
    )
    meta = raw.get("meta") or {}
    ailment = (meta.get("ailment") or {}).get("name", "none")
    if raw["name"] == "toxic":
        ailment = "badly-poisoned"
    ailment_chance = meta.get("ailment_chance", 0)
    if raw["damage_class"]["name"] == "status" and ailment != "none" and not ailment_chance:
        ailment_chance = 100
    stat_chance = meta.get("stat_chance", 0)
    if raw["damage_class"]["name"] == "status" and raw["stat_changes"] and not stat_chance:
        stat_chance = 100
    return {
        "id": raw["id"],
        "name": raw["name"],
        "type": raw["type"]["name"],
        "category": raw["damage_class"]["name"],
        "power": raw["power"],
        "accuracy": raw["accuracy"],
        "pp": raw["pp"],
        "priority": raw["priority"],
        "effect_chance": raw.get("effect_chance"),
        "effect": english.get("short_effect", ""),
        "target": raw["target"]["name"],
        "ailment": ailment,
        "ailment_chance": ailment_chance,
        "healing": meta.get("healing", 0),
        "drain": meta.get("drain", 0),
        "flinch_chance": meta.get("flinch_chance", 0),
        "critical_hit_rate": meta.get("crit_rate", 0),
        "min_hits": meta.get("min_hits"),
        "max_hits": meta.get("max_hits"),
        "stat_chance": stat_chance,
        "stat_changes": [
            {"stat": item["stat"]["name"], "change": item["change"]}
            for item in raw["stat_changes"]
        ],
    }


def type_chart_record(raw):
    chart = {name: 1.0 for name in TYPE_NAMES}
    for relation, multiplier in (
        ("no_damage_to", 0.0),
        ("half_damage_to", 0.5),
        ("double_damage_to", 2.0),
    ):
        for target in raw["damage_relations"][relation]:
            chart[target["name"]] = multiplier
    return raw["name"], chart


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        json.dump(payload, temporary, ensure_ascii=False, separators=(",", ":"))
        temporary.write("\n")
        temp_path = Path(temporary.name)
    os.replace(temp_path, path)


def main():
    species = fetch_json(f"{API}/pokemon-species?limit=10000")["results"]
    species_ids = [int(item["url"].rstrip("/").rsplit("/", 1)[-1]) for item in species]
    pokemon_urls = [f"{API}/pokemon/{species_id}" for species_id in species_ids]
    raw_pokemon = fetch_many(pokemon_urls, "Pokémon")
    pokemon = sorted(
        (pokemon_record(raw) for raw in raw_pokemon.values() if raw["is_default"]),
        key=lambda item: item["id"],
    )
    if len(pokemon) != len(species):
        raise ValueError(f"Expected {len(species)} default Pokémon, got {len(pokemon)}.")
    move_urls = sorted({
        move["move"].get("url") or f"{API}/move/{move['move']['name']}"
        for raw in raw_pokemon.values()
        if raw["is_default"]
        for move in raw["moves"]
    } | {f"{API}/move/165"})
    raw_moves = fetch_many(move_urls, "Moves")
    for url, raw in raw_moves.items():
        if not MOVE_FIELDS <= set(raw):
            print(f"Incomplete reply from {url} (got {sorted(raw)[:8]}); using the GitHub mirror.")
            move_id = url.rstrip("/").rsplit("/", 1)[-1]
            raw_moves[url] = fetch_json(f"{MIRROR}/move/{move_id}/index.json")
    moves = sorted((move_record(raw) for raw in raw_moves.values()), key=lambda item: item["id"])
    raw_types = fetch_many([f"{API}/type/{name}" for name in TYPE_NAMES], "Types")
    type_chart = dict(type_chart_record(raw) for raw in raw_types.values())
    downloaded_at = datetime.now(timezone.utc).isoformat()

    write_json(DATA_DIR / "pokemon.json", {
        "source": API,
        "downloaded_at": downloaded_at,
        "pokemon": pokemon,
    })
    write_json(DATA_DIR / "moves.json", {
        "source": API,
        "downloaded_at": downloaded_at,
        "moves": moves,
    })
    write_json(DATA_DIR / "type_chart.json", {
        "source": API,
        "downloaded_at": downloaded_at,
        "types": type_chart,
    })
    print(f"Saved {len(pokemon)} Pokémon, {len(moves)} moves, and {len(type_chart)} types to {DATA_DIR}")


if __name__ == "__main__":
    main()

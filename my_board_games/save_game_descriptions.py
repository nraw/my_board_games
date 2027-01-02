import json
from pathlib import Path


def save_game_descriptions(games, path="data/game_descriptions.json"):
    """Save descriptions by game id, for the site to load only when needed."""
    descriptions = {
        str(game_id): description
        for game_id, description in zip(games["id"], games["description"])
    }
    Path(path).write_text(json.dumps(descriptions))

import pandas as pd
from loguru import logger
from retry import retry

from my_board_games.bgg_api import BGGClient
from my_board_games.days_since_history import (get_days_since_history,
                                                save_days_since_history)
from my_board_games.get_metrics import get_metrics
#  from my_board_games.get_bbb_games import get_bbb_games
from my_board_games.get_ratings import add_ratings, get_personal_ratings
from my_board_games.get_sizes import add_sizes, get_sizes
from my_board_games.get_suggested_players import get_suggested_players
from my_board_games.logged_plays import add_logged_plays, get_logged_plays
from my_board_games.make_charts import make_charts
from my_board_games.get_marketplace import add_marketplace_prices, get_marketplace_listings
from my_board_games.save_game_descriptions import save_game_descriptions
from my_board_games.settings import conf


def main():
    bgg = BGGClient()
    logger.info("Getting games")
    my_games = get_my_games(bgg)
    #  bbb_games = get_bbb_games()
    logger.info(f"Got {len(my_games)} games.")
    game_ids = my_games.id.to_list()
    logger.info("Getting games metadata")
    games = get_games(game_ids, bgg)
    logger.info("Got games metadata")
    logger.info("Add numplays")
    games = add_numplays(games, my_games)
    logger.info("Added numplays")
    logger.info("Getting logged plays")
    logged_plays = get_logged_plays()
    games = add_logged_plays(games, logged_plays)
    logger.info("Added logged plays to metadata")
    logger.info("Getting ratings")
    ratings = get_personal_ratings()
    games = add_ratings(games, ratings)
    logger.info("Added ratings to metadata")
    logger.info("Getting marketplace listings")
    marketplace_listings = get_marketplace_listings()
    games = add_marketplace_prices(games, marketplace_listings)
    logger.info("Added marketplace prices to metadata")
    #  logger.info("Getting sizes")
    #  sizes = get_sizes(game_ids)
    #  games = add_sizes(games, sizes)
    #  logger.info("Added sizes to metadata")
    save_game_descriptions(games)
    logger.info("Saved game descriptions")
    logger.info("Getting suggested players table")
    suggested_players = get_suggested_players(games)
    logger.info("Got suggested players table")
    logger.info("Create metrics")
    metrics = get_metrics()
    logger.info("Obtained metrics")
    logger.info("Back-computing days since last played history")
    owned_names = suggested_players.loc[suggested_players.is_best_player, "name"]
    save_days_since_history(get_days_since_history(logged_plays, owned_names))
    logger.info("Saved days since last played history")

    #  logger.info("Charting")
    #  make_charts(suggested_players)
    #  logger.info("Charted")


def get_my_games(bgg) -> pd.DataFrame:
    exclude_list = conf["exclude_list"]
    user_name = conf["user_name"]
    games_batch = get_collection(
        bgg, user_name=user_name, own=True, exclude_subtype="boardgameexpansion"
    )
    games_info = {game.id: game._data for game in games_batch if "id" in dir(game)}
    my_games = pd.DataFrame(games_info).T
    #  my_games = my_games[my_games.own == "1"]
    my_games = my_games[~my_games.id.isin(exclude_list)]

    # Exclude games stored at location SI (hardcoded, see settings)
    before_count = len(my_games)
    my_games = my_games[~my_games.id.isin(conf["location_si"])]
    excluded_count = before_count - len(my_games)
    if excluded_count > 0:
        logger.info(f"Excluded {excluded_count} games stored at location SI")

    # Exclude games with inventory location set (games not available to play)
    # invlocation field comes from BGG's privateinfo when authenticated
    if "invlocation" in my_games.columns:
        before_count = len(my_games)
        my_games = my_games[my_games.invlocation.isna() | (my_games.invlocation == "")]
        excluded_count = before_count - len(my_games)
        if excluded_count > 0:
            logger.info(
                f"Excluded {excluded_count} games with inventory location set "
                "(not available to play)"
            )

    return my_games


def add_numplays(games, my_games):
    games = games.merge(
        my_games[["id", "numplays"]], on="id", how="left", validate="one_to_one"
    )
    return games


@retry(tries=10, delay=3, backoff=2)
def get_collection(bgg: BGGClient, **kwargs):
    collection = bgg.collection(**kwargs)
    return collection


def get_games(game_ids, bgg):
    games_batches = get_games_in_batches(game_ids, bgg)
    games_info = {game.id: game.data() for game in games_batches if "id" in dir(game)}
    games = pd.DataFrame(games_info).T
    games["url"] = "https://boardgamegeek.com/boardgame/" + games["id"].astype("str")
    games["average_rating"] = games["stats"].apply(lambda x: x["average"])
    games["short_name"] = games["name"].apply(shorten_name)
    games = filter_quasi_expansions(games)
    return games


def get_games_in_batches(game_ids, bgg, batch_size=20):
    games_batches = []
    for i in range(0, len(game_ids), batch_size):
        batch = game_ids[i : i + batch_size]
        games_batch = get_games_batch(batch, bgg)
        games_batches.extend(games_batch)
    return games_batches


@retry(tries=10, delay=3, backoff=2)
def get_games_batch(batch, bgg):
    games_batch = bgg.game_list(batch)
    return games_batch


def shorten_name(name):
    short_name = name
    if ":" in short_name:
        short_name = short_name.split(":")[0]
    if len(short_name) > 20:
        short_name = "".join([word[0] for word in short_name.split()])
    return short_name


def filter_quasi_expansions(games):
    games = games[~games.name.isin(conf["mapping"].keys())]
    return games


if __name__ == "__main__":
    main()

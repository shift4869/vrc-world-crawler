from logging import INFO, getLogger
from pathlib import Path

from vrc_world_crawler.crawler.change_log_util import print_predict_change_log
from vrc_world_crawler.crawler.twilog_db_fetcher import TwilogDBFetcher
from vrc_world_crawler.crawler.valueobject.fetched_info import FetchedInfo
from vrc_world_crawler.crawler.web_fetcher import WebFetcher
from vrc_world_crawler.db.favorite_world_db import FavoriteWorldDB
from vrc_world_crawler.db.model import FavoriteWorld
from vrc_world_crawler.util import manage_cache_file

logger = getLogger(__name__)
logger.setLevel(INFO)


class Crawler:
    config_path: Path = Path("./config/config.json")
    web_fetcher: WebFetcher
    twilog_db_fetcher: TwilogDBFetcher
    db: FavoriteWorldDB

    def __init__(self) -> None:
        logger.info("Crawler init -> start")
        self.db = FavoriteWorldDB()
        self.web_fetcher = WebFetcher(self.config_path, is_debug=False)
        self.twilog_db_fetcher = TwilogDBFetcher(self.config_path, scope_days=7, is_debug=False)
        logger.info("Crawler init -> done")

    def run(self) -> None:
        logger.info("Crawler run -> start")

        logger.info("Web Crawl -> start")
        web_fetched_info_list: list[FetchedInfo] = self.web_fetcher.fetch()
        logger.info("Web Crawl -> done")

        logger.info("Twilog DB Crawl -> start")
        twilog_db_info_list: list[FetchedInfo] = self.twilog_db_fetcher.fetch()
        logger.info("Twilog DB Crawl -> done")

        # 重複排除
        web_fetched_world_id = [info.world_id for info in web_fetched_info_list]
        twilog_db_info_list = [info for info in twilog_db_info_list if info.world_id not in web_fetched_world_id]
        fetched_info_list: list[FetchedInfo] = web_fetched_info_list + twilog_db_info_list
        if not fetched_info_list:
            logger.info("fetched_info_list is empty.")
            logger.info("Crawler run -> done")
            return

        # 変更点チェック（ログ出力）
        logger.info("DB predict change log -> start")
        record_list = [FavoriteWorld.create(fetched_info.to_dict()) for fetched_info in fetched_info_list]
        print_predict_change_log(record_list, self.db)
        logger.info("DB predict change log -> done")

        logger.info("DB insert/update -> start")
        self.db.clear_favorited()
        self.db.upsert(record_list)
        logger.info("DB insert/update -> done")

        logger.info("Manage cache file -> start")
        manage_cache_file(WebFetcher.cache_path)
        logger.info("Manage cache file -> done")
        logger.info("Crawler run -> done")


if __name__ == "__main__":
    import logging.config
    from logging import getLogger

    logging.config.fileConfig("./log/logging.ini", disable_existing_loggers=False)
    logger = getLogger(__name__)
    crawler = Crawler()
    crawler.run()

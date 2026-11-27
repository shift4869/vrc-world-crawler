import pprint
import re
import time
from logging import INFO, getLogger
from pathlib import Path

import orjson

from vrc_world_crawler.crawler.fetcher_base import FetcherBase
from vrc_world_crawler.crawler.valueobject.fetched_info import FetchedInfo
from vrc_world_crawler.crawler.valueobject.world_url import WorldUrl
from vrc_world_crawler.db.external_link_db import ExternalLinkDB
from vrc_world_crawler.db.favorite_world_db import FavoriteWorldDB
from vrc_world_crawler.db.model import ExternalLink

logger = getLogger(__name__)
logger.setLevel(INFO)


class TwilogDBFetcher(FetcherBase):
    scope_days: int
    twilog_db_path: Path
    twilog_db: ExternalLinkDB
    favorite_world_db: FavoriteWorldDB

    def __init__(self, config_path: Path, scope_days: int = 7, is_debug: bool = False) -> None:
        super().__init__(config_path, is_debug)
        self.scope_days: int = int(scope_days)
        self.twilog_db_path: Path = Path(self.config_dict["general"]["twilog_db_path"])
        self.twilog_db: ExternalLinkDB = ExternalLinkDB(str(self.twilog_db_path))
        self.favorite_world_db: FavoriteWorldDB = FavoriteWorldDB()

    def _get_target(self) -> list[WorldUrl]:
        # TwilogDBから対象URLを取得する
        # スコープはデフォルトで過去1週間とする
        target_external_url_list: list[ExternalLink] = self.twilog_db.select_scope(self.scope_days)
        if not target_external_url_list:
            return []

        # ワールドIDを抽出
        # "https://vrchat.com/home/world/wrld_527876fe-faa5-475b-9923-3042309131c6/info"
        # "https://vrchat.com/home/launch?worldId=wrld_99285d78-4d57-4b14-baa6-ff107203c816"
        WORLD_ID = r"wrld_([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
        pattern = re.compile(WORLD_ID)
        world_id_list = [
            f"wrld_{pattern.search(external_url.external_link_url).group(1)}"
            for external_url in target_external_url_list
            if pattern.search(external_url.external_link_url)
        ]

        # 重複除外
        world_id_list_unique = list(dict.fromkeys(world_id_list))

        # ターゲットワールドURLリストを作成
        # 既に格納済のIDは対象としない
        target_world_url_list = [
            f"https://vrchat.com/home/world/{world_id}"
            for world_id in world_id_list_unique
            if not self.favorite_world_db.select_from_world_id(world_id)
        ]

        return [WorldUrl.create(target_world_url) for target_world_url in target_world_url_list]

    def _fetch(self, target: list[WorldUrl]) -> list[dict]:
        if not target:
            return []

        fetched_dict_list: list[dict] = []
        response = None
        self.client = self._get_client()
        base_url = "https://vrchat.com/api/1/worlds/{}?includeInstances=partial"
        n = len(target)
        for i, world_url in enumerate(target):
            url = base_url.format(world_url.to_id())

            try:
                response = self.client.get(url)
                response.raise_for_status()
            except Exception:
                continue

            if not response.text:
                break
            response_dict = orjson.loads(response.text)
            if not response_dict:
                break
            fetched_dict_list.append(response_dict | {"world_url": world_url})
            logger.info(f"{i}/{n} fetching ...")
            time.sleep(0.1)

        self.client.close()

        if not fetched_dict_list:
            logger.info("Fetching -> failed")
            raise ValueError("Fetching failed, null response.")

        return fetched_dict_list

    def _create_fetched_info(self, fetched_dict_list: list[dict]) -> list[FetchedInfo]:
        if not fetched_dict_list:
            return []

        fetched_info_list: list[FetchedInfo] = []
        db = FavoriteWorldDB()
        for fetched_dict in fetched_dict_list:
            try:
                world_url = WorldUrl.create(fetched_dict["world_url"])
                world_id = world_url.to_id().to_str()
                record = db.select_from_world_id(world_id)

                favorite_id = fetched_dict.get("favoriteId", "")
                if not favorite_id:
                    favorite_id = record.favorite_id if record else "TwilogDBから登録"

                favorite_group = fetched_dict.get("favoriteGroup", "")
                if not favorite_group:
                    favorite_group = record.favorite_group if record else "TwilogDBから登録"

                fetched_info_dict = fetched_dict | {
                    "id": world_id,
                    "worldUrl": world_url.to_str(),
                    "favoriteId": favorite_id,
                    "favoriteGroup": favorite_group,
                }
                fetched_info = FetchedInfo.create(fetched_info_dict)
                fetched_info_list.append(fetched_info)
            except Exception:
                pass

        return fetched_info_list


if __name__ == "__main__":
    import logging.config

    logging.config.fileConfig("./log/logging.ini", disable_existing_loggers=False)
    config_path: Path = Path("./config/config.json")
    cache_path = Path("./cache/")

    fetcher = TwilogDBFetcher(config_path, scope_days=7, is_debug=False)
    response = fetcher.fetch()
    pprint.pprint(response)

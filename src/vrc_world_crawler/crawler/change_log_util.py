import re
from logging import INFO, getLogger
from pathlib import Path

from vrc_world_crawler.crawler.valueobject.fetched_info import FetchedInfo
from vrc_world_crawler.db.favorite_world_db import FavoriteWorldDB
from vrc_world_crawler.db.model import FavoriteWorld

logger = getLogger(__name__)
logger.setLevel(INFO)


def print_predict_change_log(records: list[FavoriteWorld], db: FavoriteWorldDB) -> None:
    if not records or not db:
        return
    if not isinstance(db, FavoriteWorldDB):
        return
    if not isinstance(records, list):
        return
    if not all([isinstance(record, FavoriteWorld) for record in records]):
        return

    FAVORITE_ID = r"fvrt_([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
    pattern = re.compile(FAVORITE_ID)
    for record in records:
        db_record = db.select_from_world_id(record.world_id)
        if not db_record:
            # insert
            # ここに来た時点で world_id はDB内に存在しない
            if pattern.search(record.favorite_id):
                # favorite_id が取得されているならば
                # favorite_id をDB内で探す
                db_record = db.select_from_favorite_id(record.favorite_id)
                if db_record:
                    # ヒットした場合はinsert扱いとせず
                    # 値更新もせず、何も出力しない
                    continue
                else:
                    # favorite_id も登録されていない = 完全新規登録
                    logger.info(f"\tAdd World: {record.world_name}")
                    logger.info(f"\t\tWorld ID: {record.world_id}")
            else:
                # favorite_id が取得されていない = 手動登録系
                if record.favorite_id == "手動登録":
                    logger.info(f"\tAdd World (Manual): {record.world_name}")
                elif record.favorite_id == "TwilogDBから登録":
                    logger.info(f"\tAdd World (TwilogDB): {record.world_name}")
                logger.info(f"\t\tWorld ID: {record.world_id}")
        else:
            # update
            # 検知対象キー
            # 変更を検知: world_name, author_name, is_favorited, release_status
            # 手動登録系からの変更のみを検知: favorite_id
            # 空白からの変更のみを検知: published_at, lab_published_at
            check = [
                record.world_name != db_record.world_name,
                record.author_name != db_record.author_name,
                record.favorite_id != db_record.favorite_id
                and not (pattern.search(record.favorite_id) and pattern.search(db_record.favorite_id)),
                record.is_favorited != db_record.is_favorited,
                record.release_status != db_record.release_status,
                record.published_at != db_record.published_at and not db_record.published_at,
                record.lab_published_at != db_record.lab_published_at and not db_record.lab_published_at,
            ]
            if not any(check):
                # 検知対象がすべてFalse
                # 検知対象が変動無しで一致しているレコードについては何も出力しない
                continue
            else:
                # 検知対象が一つでも変動有り
                logger.info(f"\tUpdate World: {record.world_name}")

                if check[0]:
                    logger.info(f"\t\tChange World Name: {db_record.world_name} -> {record.world_name}")
                if check[1]:
                    logger.info(f"\t\tChange Author Name: {db_record.author_name} -> {record.author_name}")
                if check[2]:
                    logger.info(f"\t\tChange Favorite ID: {db_record.favorite_id} -> {record.favorite_id}")
                if check[3]:
                    logger.info(f"\t\tChange Favorited: {db_record.is_favorited} -> {record.is_favorited}")
                if check[4]:
                    logger.info(f"\t\tChange Release Status: {db_record.release_status} -> {record.release_status}")
                if check[5]:
                    logger.info(f"\t\tPublished At: {record.published_at}")
                if check[6]:
                    logger.info(f"\t\tLab Published At At: {record.lab_published_at}")
    return


if __name__ == "__main__":
    import logging.config

    logging.config.fileConfig("./log/logging.ini", disable_existing_loggers=False)
    logger = getLogger(__name__)
    logger.setLevel(INFO)

    db = FavoriteWorldDB()
    fetched_info = {
        "world_id": "wrld_feeefeee-feee-feee-feee-feeefeeeabc",
        "world_name": "dummy_world_name",
        "world_url": "https://vrchat.com/home/world/wrld_feeefeee-feee-feee-feee-feeefeeeabc",
        "description": "dummy_description",
        "author_id": "usr_feeefeee-feee-feee-feee-feeefeeefeee",
        "author_name": "dummy_author_name",
        "favorite_id": "fvrt_feeefeee-feee-feee-feee-feeefeeefeee",
        "favorite_group": "worlds1",
        "is_favorited": True,
        "release_status": "public",
        "featured": 0,
        "image_url": "https://api.vrchat.cloud/api/1/file/file_feeefeee-feee-feee-feee-feeefeeefeee/2/file",
        "thumbnail_image_url": "https://api.vrchat.cloud/api/1/image/file_feeefeee-feee-feee-feee-feeefeeefeee/2/256",
        "version": 1,
        "star": 2,
        "visit": 3,
        "tags": "tag1|tag2",
        "published_at": "2026-01-01T00:00:00.000000",
        "lab_published_at": "2026-01-02T00:00:00.000000",
        "created_at": "2026-01-03T00:00:00.000000",
        "updated_at": "2026-01-04T00:00:00.000000",
        "registered_at": "2026-01-05T00:00:00.000000",
    }
    record_list = [FavoriteWorld.create(fetched_info)]
    print_predict_change_log(record_list, db)

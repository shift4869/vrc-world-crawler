from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import and_
from sqlalchemy.orm import sessionmaker

from vrc_world_crawler.db.base import Base2
from vrc_world_crawler.db.model import ExternalLink


class ExternalLinkDB(Base2):
    def __init__(self, db_path: str = "timeline.db") -> None:
        # 読み取り専用のため既に db_path にdbファイルがない場合はエラー
        if not Path(db_path).is_file():
            raise ValueError("ExternalLinkDB: db_path is not found.")
        super().__init__(db_path)

    def select(self) -> list[ExternalLink]:
        Session = sessionmaker(bind=self.engine, autoflush=False)
        session = Session()
        result = session.query(ExternalLink).all()
        session.close()
        return result

    def select_scope(self, scope_days: int = 7) -> list[ExternalLink]:
        Session = sessionmaker(bind=self.engine, autoflush=False)
        session = Session()
        try:
            scope_date = datetime.now() - timedelta(days=scope_days)
            result = (
                session
                .query(ExternalLink)
                .filter(
                    and_(ExternalLink.registered_at >= scope_date, ExternalLink.external_link_type.contains("vrchat"))
                )
                .all()
            )
            return result
        finally:
            session.close()

    def upsert(self, record) -> list[int]:
        # upsertは行わないが仮想クラスのため実装
        return []

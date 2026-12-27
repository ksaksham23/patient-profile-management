"""Create any missing tables: python -m app.init_db"""

from . import models  # noqa: F401  (registers the tables)
from .database import Base, engine


def create_tables() -> None:
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    create_tables()
    print("Tables ready")

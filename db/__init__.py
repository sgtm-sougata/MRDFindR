import os
from typing import Optional

from dotenv import load_dotenv
from chainlit.data.sql_alchemy import SQLAlchemyDataLayer

load_dotenv()


def get_data_layer(conninfo: Optional[str] = None) -> SQLAlchemyDataLayer:
    """Return a configured SQLAlchemyDataLayer for Chainlit.

    Reads DATABASE_URL from environment if not provided.
    Defaults to a local SQLite database file in the project directory.
    """
    db_url = conninfo or os.getenv("DATABASE_URL", "sqlite+aiosqlite:///database/medfindr_chat.db")
    return SQLAlchemyDataLayer(conninfo=db_url)

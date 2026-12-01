from collections.abc import Callable
from contextlib import ExitStack

import httpx
from neo4j import Driver, GraphDatabase
from redis import Redis
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import Settings


class Connections:
    def __init__(self, settings: Settings) -> None:
        self.resources = ExitStack()
        self.engine: Engine | None = None
        self.qdrant: httpx.Client | None = None
        self.neo4j_driver: Driver | None = None
        self.probes: dict[str, Callable[[], None]] = {}
        try:
            self.configure(settings)
        except BaseException:
            self.close()
            raise

    def configure(self, settings: Settings) -> None:
        if settings.database_url:
            url = make_url(settings.database_url.get_secret_value())
            engine = create_engine(
                url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=2,
                pool_timeout=3,
                connect_args={"connect_timeout": 3, "options": "-c statement_timeout=3000"},
            )
            self.resources.callback(engine.dispose)
            self.engine = engine

            def database() -> None:
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1")).scalar_one()

            self.probes["database"] = database

        if qdrant_url := settings.qdrant_url:
            headers = (
                {"api-key": settings.qdrant_api_key.get_secret_value()}
                if settings.qdrant_api_key
                else {}
            )
            client = self.resources.enter_context(
                httpx.Client(base_url=qdrant_url, timeout=10, headers=headers)
            )
            self.qdrant = client

            def vector_db() -> None:
                client.get("/collections", timeout=3).raise_for_status()

            self.probes["vector-db"] = vector_db

        if settings.neo4j_uri and settings.neo4j_password:
            driver = self.resources.enter_context(
                GraphDatabase.driver(
                    settings.neo4j_uri,
                    auth=(settings.neo4j_username, settings.neo4j_password.get_secret_value()),
                    connection_timeout=3,
                    connection_acquisition_timeout=3,
                    max_transaction_retry_time=0,
                )
            )
            self.neo4j_driver = driver

            def graph_db() -> None:
                driver.verify_connectivity()

            self.probes["graph-db"] = graph_db

        if settings.redis_url:
            cache = Redis.from_url(
                settings.redis_url.get_secret_value(), socket_timeout=3, socket_connect_timeout=3
            )
            self.resources.callback(cache.close)

            def cache_db() -> None:
                if cache.ping() is not True:
                    raise RuntimeError("Redis ping failed")

            self.probes["cache"] = cache_db

    def close(self) -> None:
        self.resources.close()

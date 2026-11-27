"""Lakebase (Autoscaling Postgres) integration: config, engine with OAuth credential rotation, session dependency.

The app connects to the `npm-funnel` Lakebase project. Credentials are short-lived OAuth tokens minted with
`ws.postgres.generate_database_credential` for the app's service principal (or the developer, locally).
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import asynccontextmanager
from typing import Annotated, Any, AsyncGenerator, TypeAlias

from databricks.sdk import WorkspaceClient
from fastapi import FastAPI, Request
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import Engine, create_engine, event
from sqlmodel import Session, SQLModel, text

from ._base import LifespanDependency
from ._config import logger


class DatabaseConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", extra="ignore")

    branch: str = Field(default="projects/npm-funnel/branches/production", validation_alias="LAKEBASE_BRANCH")
    database_name: str = Field(default="databricks_postgres", validation_alias="PGDATABASE")
    host: str | None = Field(default=None, validation_alias="PGHOST")
    user: str | None = Field(default=None, validation_alias="PGUSER")
    port: int = Field(default=5432, validation_alias="PGPORT")


def _resolve_endpoint(ws: WorkspaceClient, cfg: DatabaseConfig) -> tuple[str, str]:
    """Return (endpoint resource name, host) of the branch's read-write endpoint."""
    for ep in ws.postgres.list_endpoints(parent=cfg.branch):
        st = ep.status
        if st and "READ_WRITE" in str(st.endpoint_type) and ep.name:
            host = cfg.host or (st.hosts.host if st.hosts else None)
            if host:
                return ep.name, host
    raise RuntimeError(f"No read-write endpoint on {cfg.branch}")


def create_db_engine(cfg: DatabaseConfig, ws: WorkspaceClient) -> Engine:
    endpoint_name, host = _resolve_endpoint(ws, cfg)
    user = cfg.user or ws.config.client_id or ws.current_user.me().user_name
    logger.info(f"Lakebase endpoint {endpoint_name} host={host} db={cfg.database_name} user={user}")
    url = f"postgresql+psycopg://{user}:@{host}:{cfg.port}/{cfg.database_name}"
    kwargs: dict[str, Any] = {"pool_size": 4, "max_overflow": 4, "pool_recycle": 45 * 60, "pool_pre_ping": True,
                              "connect_args": {"sslmode": "require", "application_name": "npm-command-center"}}
    engine = create_engine(url, **kwargs)

    def before_connect(dialect, conn_rec, cargs, cparams):
        cparams["password"] = ws.postgres.generate_database_credential(endpoint=endpoint_name).token

    event.listens_for(engine, "do_connect")(before_connect)
    return engine


def initialize_models(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS app"))
    SQLModel.metadata.create_all(engine)
    try:  # Lakebase change data feed (-> Delta in Unity Catalog) needs full row images
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE app.seller_actions REPLICA IDENTITY FULL"))
    except Exception as e:  # table owned by another role (e.g. created by the deployer)
        logger.info(f"replica identity not changed: {str(e).splitlines()[0]}")
    logger.info("Lakebase app schema ready")


class _LakebaseDependency(LifespanDependency):
    @asynccontextmanager
    async def lifespan(self, app: FastAPI) -> AsyncGenerator[None, None]:
        cfg = DatabaseConfig()
        engine = create_db_engine(cfg, app.state.workspace_client)
        with Session(engine) as s:
            s.connection().execute(text("SELECT 1"))
        initialize_models(engine)
        app.state.engine = engine
        yield
        engine.dispose()

    @staticmethod
    def __call__(request: Request) -> Generator[Session, None, None]:
        with Session(bind=request.app.state.engine) as session:
            yield session


LakebaseDependency: TypeAlias = Annotated[Session, _LakebaseDependency.depends()]

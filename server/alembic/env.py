import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.database import Base
from app.models import reference, trip, session, delivery, sync, audit, flags  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

EXCLUDE_TABLES = {
    "spatial_ref_sys", "geography_columns", "geometry_columns", "raster_columns",
    "raster_overviews", "topology", "layer",
    "zip_lookup", "county_lookup", "geocode_settings_default", "place",
    "zip_state_loc", "cousub", "zcta5", "place_lookup", "bg",
    "street_type_lookup", "direction_lookup", "secondary_unit_lookup",
    "zip_state", "pagc_rules", "zip_lookup_base", "state", "pagc_lex",
    "addr", "edges", "loader_platform", "loader_variables", "featnames",
    "tabblock20", "zip_lookup_all", "tract", "addrfeat", "county",
    "geocode_settings", "countysub_lookup", "pagc_gaz", "loader_lookuptables",
    "faces", "state_lookup", "tabblock",
}


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "table" and name in EXCLUDE_TABLES:
        return False
    return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, include_object=include_object)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata, include_object=include_object)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

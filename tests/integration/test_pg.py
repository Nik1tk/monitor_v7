import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from testcontainers.postgres import PostgresContainer

from app.db import Base


@pytest.fixture(scope="session")
def pg_url():
    with PostgresContainer("postgres:16-alpine") as pg:
        url = pg.get_connection_url()
        # testcontainers по умолчанию отдаёт postgresql+psycopg2://, но драйвер в проекте — psycopg 3
        url = url.replace("+psycopg2://", "+psycopg://", 1)
        yield url


@pytest.fixture()
def engine(pg_url):
    e = create_engine(pg_url, future=True)
    Base.metadata.drop_all(e)
    Base.metadata.create_all(e)
    yield e
    e.dispose()


def test_target_url_unique(engine):
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO targets (name, url, interval, enabled, created_at) "
                "VALUES ('node-1', 'http://a:9100', 15, true, now())"
            )
        )
        with pytest.raises(IntegrityError):
            c.execute(
                text(
                    "INSERT INTO targets (name, url, interval, enabled, created_at) "
                    "VALUES ('node-2', 'http://a:9100', 30, true, now())"
                )
            )


def test_sample_index(engine):
    with engine.begin() as c:
        c.execute(text("SET LOCAL enable_seqscan = off"))
        plan = c.execute(
            text(
                "EXPLAIN SELECT value FROM samples "
                "WHERE series_id = 1 AND ts > now() - interval '1 hour'"
            )
        ).fetchall()
    assert any("ix_samples_series_ts" in row[0] for row in plan)


def test_delete_cascades(engine):
    with engine.begin() as c:
        tid = c.execute(
            text(
                "INSERT INTO targets (name, url, interval, enabled, created_at) "
                "VALUES ('node-1', 'http://a:9100', 15, true, now()) RETURNING id"
            )
        ).scalar_one()
        c.execute(
            text("INSERT INTO series (target_id, metric, labels) " "VALUES (:tid, 'cpu_load', '')"),
            {"tid": tid},
        )
        c.execute(text("DELETE FROM targets WHERE id = :tid"), {"tid": tid})
        left = c.execute(
            text("SELECT count(*) FROM series WHERE target_id = :tid"),
            {"tid": tid},
        ).scalar_one()
    assert left == 0


def test_alembic_head_matches_models(engine):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    with engine.connect() as c:
        diff = compare_metadata(MigrationContext.configure(c), Base.metadata)
    assert diff == []

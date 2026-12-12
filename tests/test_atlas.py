import os
from datetime import datetime

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row
from psycopg_pool import PoolTimeout

import atlas.app as server
from atlas.domain import AtlasQuery, DISTANCE_METERS
from atlas.repository import ATLAS_QUERY


@pytest.fixture(scope="module")
def client():
    with TestClient(server.app) as test_client:
        yield test_client


def test_health_uses_initialized_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_default_view_uses_real_geojson_and_postgis_pairs(client):
    response = client.get("/api/atlas")
    assert response.status_code == 200
    body = response.json()
    assert body["works"]["type"] == "FeatureCollection"
    features = {feature["id"]: feature for feature in body["works"]["features"]}
    assert set(features) == {"kemeralti", "tophane", "eminonu", "sirkeci", "dolmabahce", "istiklal"}
    assert features["kemeralti"]["geometry"]["type"] == "LineString"
    assert features["kemeralti"]["geometry"]["coordinates"][0] == [28.97576, 41.02282]
    assert features["kemeralti"]["properties"]["title"]["tr"] == "Kemeraltı asfalt yenilemesi"
    assert [(pair["first_id"], pair["second_id"]) for pair in body["overlaps"]] == [
        ("kemeralti", "tophane"), ("eminonu", "sirkeci"),
    ]
    assert all(0 <= pair["distance_meters"] <= DISTANCE_METERS for pair in body["overlaps"])


def test_filters_exclude_hidden_partners_and_clamp_schedule(client):
    params = {"start": "2026-12-17", "end": "2026-12-17", "district": "beyoglu"}
    body = client.get("/api/atlas", params=params).json()
    assert [item["id"] for item in body["works"]["features"]] == ["kemeralti", "tophane"]
    pair, = body["overlaps"]
    assert datetime.fromisoformat(pair["starts_at"]) == datetime.fromisoformat("2026-12-17T00:00:00+03:00")
    assert datetime.fromisoformat(pair["ends_at"]) == datetime.fromisoformat("2026-12-18T00:00:00+03:00")

    closures = client.get("/api/atlas", params={**params, "kind": "closure"}).json()
    assert [item["id"] for item in closures["works"]["features"]] == ["kemeralti"]
    assert closures["overlaps"] == []


def test_date_filter_returns_future_and_empty_windows(client):
    future = client.get("/api/atlas", params={"start": "2026-12-22", "end": "2026-12-23"}).json()
    assert [item["id"] for item in future["works"]["features"]] == ["galata"]

    response = client.get("/api/atlas", params={"start": "2026-12-28", "end": "2026-12-28"})
    assert response.status_code == 200
    assert response.json()["works"]["features"] == []
    assert response.json()["overlaps"] == []


@pytest.mark.parametrize("params", [
    {"start": "tomorrow"},
    {"start": "2026-12-17", "end": "2026-12-15"},
    {"district": "unknown"},
    {"kind": "invalid"},
    {"unknown": "parameter"},
])
def test_query_validation(client, params):
    assert client.get("/api/atlas", params=params).status_code == 422


def test_database_timeout_uses_a_safe_service_error(client, monkeypatch):
    async def timeout(*_args):
        raise PoolTimeout("internal connection details")

    monkeypatch.setattr(server, "read_atlas", timeout)
    response = client.get("/api/atlas")
    assert response.status_code == 503
    assert response.json() == {"detail": "The atlas is temporarily unavailable."}


def test_app_database_role_cannot_write():
    with psycopg.connect() as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute("DELETE FROM street_work WHERE false")


def test_proximity_and_exclusive_end_boundaries():
    query = AtlasQuery(start="2027-01-20", end="2027-01-20")
    start, end = query.window
    fixtures = [
        ("fixture-anchor", "08:00", "10:00", "LINESTRING(28.98 41.01,28.981 41.01)"),
        ("fixture-near", "09:00", "11:00", "LINESTRING(28.98 41.01018,28.981 41.01018)"),
        ("fixture-far", "09:00", "10:00", "LINESTRING(28.98 41.01090,28.981 41.01090)"),
        ("fixture-touch", "10:00", "12:00", "LINESTRING(28.98 41.01,28.981 41.01)"),
    ]
    insert = """
        INSERT INTO street_work
        (id, title_en, title_tr, street, district, kind, notice_en, notice_tr, starts_at, ends_at, route)
        VALUES (%s, 'Fixture', 'Fixture', 'Street', 'fatih', 'closure', 'Test', 'Test',
                %s::timestamptz, %s::timestamptz, ST_GeomFromText(%s, 4326))
    """
    with psycopg.connect(
        user="atlas", password=os.environ["ATLAS_TEST_ADMIN_PASSWORD"], row_factory=dict_row,
    ) as connection, connection.transaction(force_rollback=True), connection.cursor() as cursor:
        for work_id, starts_at, ends_at, geometry in fixtures:
            cursor.execute(insert, (
                work_id, f"2027-01-20 {starts_at}+03:00", f"2027-01-20 {ends_at}+03:00", geometry,
            ))
        cursor.execute(ATLAS_QUERY, {
            "start": start, "end": end, "district": None, "kind": None, "meters": DISTANCE_METERS,
        })
        result = cursor.fetchone()

    assert result is not None
    assert len(result["works"]["features"]) == 4
    pairs = {(pair["first_id"], pair["second_id"]): pair for pair in result["overlaps"]}
    assert set(pairs) == {("fixture-anchor", "fixture-near"), ("fixture-near", "fixture-touch")}
    assert 19.5 <= pairs["fixture-anchor", "fixture-near"]["distance_meters"] <= 20.5

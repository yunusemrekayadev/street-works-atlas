"""Read work segments and check their proximity inside one database snapshot."""

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from .domain import AtlasQuery, AtlasResult, DISTANCE_METERS

ATLAS_QUERY = """
WITH bounds AS (
    SELECT tstzrange(%(start)s, %(end)s, '[)') AS period
),
visible AS (
    SELECT work.*
    FROM street_work work, bounds
    WHERE work.during && bounds.period
      AND (%(district)s::text IS NULL OR work.district = %(district)s::text)
      AND (%(kind)s::text IS NULL OR work.kind = %(kind)s::text)
),
pairs AS (
    SELECT first.id AS first_id, second.id AS second_id,
           first.during * second.during * bounds.period AS shared_period,
           ST_Distance(first.route::geography, second.route::geography) AS distance
    FROM visible first
    CROSS JOIN bounds
    JOIN street_work second ON first.id < second.id
      AND first.during && second.during
      AND ST_DWithin(first.route::geography, second.route::geography, %(meters)s)
    JOIN visible shown ON shown.id = second.id
)
SELECT
    jsonb_build_object(
        'type', 'FeatureCollection',
        'features', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'type', 'Feature', 'id', id, 'geometry', ST_AsGeoJSON(route)::jsonb,
                'properties', jsonb_build_object(
                    'title', jsonb_build_object('en', title_en, 'tr', title_tr),
                    'street', street, 'district', district, 'kind', kind,
                    'notice', jsonb_build_object('en', notice_en, 'tr', notice_tr),
                    'starts_at', starts_at, 'ends_at', ends_at
                )
            ) ORDER BY CASE kind WHEN 'closure' THEN 0 WHEN 'lane' THEN 1 ELSE 2 END, starts_at, id)
            FROM visible
        ), '[]'::jsonb)
    ) AS works,
    COALESCE((
        SELECT jsonb_agg(jsonb_build_object(
            'first_id', first_id, 'second_id', second_id,
            'starts_at', lower(shared_period), 'ends_at', upper(shared_period),
            'distance_meters', round(distance::numeric, 1)
        ) ORDER BY lower(shared_period), first_id, second_id)
        FROM pairs
        WHERE NOT isempty(shared_period)
    ), '[]'::jsonb) AS overlaps
"""


async def read_atlas(pool: AsyncConnectionPool, query: AtlasQuery) -> AtlasResult:
    start, end = query.window
    params = {
        "start": start,
        "end": end,
        "district": query.district,
        "kind": query.kind,
        "meters": DISTANCE_METERS,
    }
    async with pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(ATLAS_QUERY, params)
            result = await cursor.fetchone()
    return AtlasResult.model_validate(result)

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS street_work (
    id text PRIMARY KEY,
    title_en text NOT NULL,
    title_tr text NOT NULL,
    street text NOT NULL,
    district text NOT NULL CHECK (district IN ('beyoglu', 'fatih', 'besiktas')),
    kind text NOT NULL CHECK (kind IN ('closure', 'lane', 'utility')),
    notice_en text NOT NULL,
    notice_tr text NOT NULL,
    starts_at timestamptz NOT NULL,
    ends_at timestamptz NOT NULL,
    during tstzrange GENERATED ALWAYS AS (tstzrange(starts_at, ends_at, '[)')) STORED,
    route geometry(LineString, 4326) NOT NULL CHECK (NOT ST_IsEmpty(route) AND ST_IsValid(route)),
    CHECK (starts_at < ends_at)
);

CREATE INDEX IF NOT EXISTS street_work_during_idx ON street_work USING gist (during);
CREATE INDEX IF NOT EXISTS street_work_geography_idx ON street_work USING gist ((route::geography));

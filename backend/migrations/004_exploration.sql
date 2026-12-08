CREATE TABLE IF NOT EXISTS saved_searches (
    id UUID PRIMARY KEY, name VARCHAR(120) NOT NULL, filters JSONB NOT NULL,
    allowed_sources JSONB NOT NULL, created_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS search_candidates (
    id UUID PRIMARY KEY, search_id UUID NOT NULL REFERENCES saved_searches(id) ON DELETE CASCADE,
    entity_id UUID REFERENCES entities(id), snapshot JSONB NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('candidate','confirmed','rejected','attached')),
    reviewed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_search_candidates_search ON search_candidates(search_id);

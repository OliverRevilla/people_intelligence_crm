CREATE TABLE IF NOT EXISTS entities (
    id UUID PRIMARY KEY,
    entity_type VARCHAR(40) NOT NULL,
    canonical_name VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS assertions (
    id UUID PRIMARY KEY,
    subject_id UUID NOT NULL REFERENCES entities(id) ON DELETE RESTRICT,
    object_id UUID NOT NULL REFERENCES entities(id) ON DELETE RESTRICT,
    relation_type VARCHAR(80) NOT NULL,
    origin VARCHAR(40) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'proposed',
    valid_from DATE,
    valid_to DATE,
    confidence DOUBLE PRECISION CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    supersedes_id UUID REFERENCES assertions(id),
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from),
    CHECK (subject_id <> object_id)
);

CREATE TABLE IF NOT EXISTS audit_events (
    id UUID PRIMARY KEY,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(80) NOT NULL,
    resource_id UUID NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS outbox_events (
    id UUID PRIMARY KEY,
    event_type VARCHAR(120) NOT NULL,
    aggregate_id UUID NOT NULL,
    payload JSONB NOT NULL,
    processed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS sources (
    id UUID PRIMARY KEY,
    kind VARCHAR(40) NOT NULL,
    title VARCHAR(500) NOT NULL,
    original_url TEXT,
    permission_basis VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS source_versions (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
    content_sha256 CHAR(64),
    object_key TEXT,
    content TEXT,
    media_type VARCHAR(120) NOT NULL,
    byte_size BIGINT,
    availability VARCHAR(40) NOT NULL DEFAULT 'ready',
    captured_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE source_versions ADD COLUMN IF NOT EXISTS content TEXT;

CREATE TABLE IF NOT EXISTS evidence (
    id UUID PRIMARY KEY,
    source_version_id UUID NOT NULL REFERENCES source_versions(id) ON DELETE RESTRICT,
    quote TEXT NOT NULL,
    locator JSONB NOT NULL,
    quote_sha256 CHAR(64) NOT NULL,
    verification_status VARCHAR(40) NOT NULL DEFAULT 'unverified',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS assertion_evidence (
    assertion_id UUID NOT NULL REFERENCES assertions(id) ON DELETE CASCADE,
    evidence_id UUID NOT NULL REFERENCES evidence(id) ON DELETE RESTRICT,
    PRIMARY KEY (assertion_id, evidence_id)
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id UUID PRIMARY KEY,
    source_version_id UUID NOT NULL REFERENCES source_versions(id) ON DELETE RESTRICT,
    pipeline_version VARCHAR(80) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'queued',
    stage VARCHAR(80) NOT NULL DEFAULT 'registered',
    counts JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_entities_name ON entities (lower(canonical_name));
CREATE INDEX IF NOT EXISTS ix_assertions_subject ON assertions (subject_id, relation_type, status);
CREATE INDEX IF NOT EXISTS ix_assertions_object ON assertions (object_id, relation_type, status);
CREATE INDEX IF NOT EXISTS ix_outbox_pending ON outbox_events (processed_at) WHERE processed_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_source_versions_hash ON source_versions (content_sha256);
CREATE INDEX IF NOT EXISTS ix_evidence_source ON evidence (source_version_id);
CREATE INDEX IF NOT EXISTS ix_assertion_evidence_evidence ON assertion_evidence (evidence_id);
CREATE INDEX IF NOT EXISTS ix_ingestion_status ON ingestion_runs (status);

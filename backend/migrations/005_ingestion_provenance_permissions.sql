ALTER TABLE sources ADD COLUMN IF NOT EXISTS license VARCHAR(200);
ALTER TABLE sources ADD COLUMN IF NOT EXISTS retention_policy_id VARCHAR(120);

ALTER TABLE source_versions ADD COLUMN IF NOT EXISTS extractor_version VARCHAR(80);
ALTER TABLE source_versions ADD COLUMN IF NOT EXISTS accessed_at TIMESTAMPTZ;
ALTER TABLE source_versions ADD COLUMN IF NOT EXISTS independence_group_id VARCHAR(120);

ALTER TABLE assertions ADD COLUMN IF NOT EXISTS publication_status VARCHAR(40) NOT NULL DEFAULT 'pending_review';
ALTER TABLE assertions ADD COLUMN IF NOT EXISTS observed_at TIMESTAMPTZ;
ALTER TABLE assertions ADD COLUMN IF NOT EXISTS date_precision VARCHAR(20);
ALTER TABLE assertions ADD COLUMN IF NOT EXISTS confidence_method VARCHAR(120);
ALTER TABLE assertions ADD COLUMN IF NOT EXISTS revision INTEGER NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS source_permissions (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL UNIQUE REFERENCES sources(id) ON DELETE CASCADE,
    allowed_actions JSONB NOT NULL DEFAULT '["capture", "ingest", "review", "publish"]'::jsonb,
    granted_by VARCHAR(200) NOT NULL DEFAULT 'owner',
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO source_permissions (id, source_id, allowed_actions, granted_by)
SELECT md5(s.id::text)::uuid, s.id, '["capture", "ingest", "review", "publish"]'::jsonb, 'owner'
FROM sources s
WHERE NOT EXISTS (SELECT 1 FROM source_permissions p WHERE p.source_id = s.id);

CREATE TABLE IF NOT EXISTS assertion_provenance (
    id UUID PRIMARY KEY,
    assertion_id UUID NOT NULL REFERENCES assertions(id) ON DELETE CASCADE,
    source_version_id UUID NOT NULL REFERENCES source_versions(id) ON DELETE RESTRICT,
    evidence_id UUID REFERENCES evidence(id) ON DELETE RESTRICT,
    extraction_run_id UUID REFERENCES ingestion_runs(id) ON DELETE SET NULL,
    stance VARCHAR(20) NOT NULL DEFAULT 'supports',
    observed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (assertion_id, evidence_id, stance)
);

CREATE TABLE IF NOT EXISTS review_decisions (
    id UUID PRIMARY KEY,
    target_id UUID NOT NULL,
    target_type VARCHAR(40) NOT NULL,
    action VARCHAR(40) NOT NULL,
    reason TEXT NOT NULL,
    actor_id VARCHAR(200) NOT NULL DEFAULT 'owner',
    expected_version INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ingestion_proposals (
    id UUID PRIMARY KEY,
    ingestion_run_id UUID NOT NULL REFERENCES ingestion_runs(id) ON DELETE CASCADE,
    proposal_type VARCHAR(40) NOT NULL,
    target_id UUID,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS attempt INTEGER NOT NULL DEFAULT 1;
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS error_code VARCHAR(80);
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS checkpoint JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(200);

CREATE INDEX IF NOT EXISTS ix_assertion_provenance_assertion ON assertion_provenance(assertion_id);
CREATE INDEX IF NOT EXISTS ix_ingestion_proposals_run ON ingestion_proposals(ingestion_run_id, status);
CREATE INDEX IF NOT EXISTS ix_review_decisions_target ON review_decisions(target_id, created_at DESC);

CREATE TABLE IF NOT EXISTS entity_profiles (
    entity_id UUID PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    headline VARCHAR(500),
    bio TEXT,
    location VARCHAR(300),
    organization VARCHAR(500),
    role VARCHAR(300),
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    extended_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence DOUBLE PRECISION CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    status VARCHAR(40) NOT NULL DEFAULT 'proposed',
    structured_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE entity_profiles ADD COLUMN IF NOT EXISTS extended_data JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE TABLE IF NOT EXISTS entity_comments (
    id UUID PRIMARY KEY,
    comment_id UUID NOT NULL,
    entity_id UUID NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    version INTEGER NOT NULL CHECK (version > 0),
    previous_version_id UUID REFERENCES entity_comments(id),
    author_type VARCHAR(20) NOT NULL CHECK (author_type IN ('owner', 'agent')),
    author_id VARCHAR(200),
    body TEXT NOT NULL,
    visibility VARCHAR(20) NOT NULL DEFAULT 'private' CHECK (visibility IN ('private', 'team', 'public')),
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (comment_id, version)
);

CREATE INDEX IF NOT EXISTS ix_entity_comments_entity ON entity_comments (entity_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_entity_comments_logical ON entity_comments (comment_id, version DESC);

ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;

-- MindTrace database schema (version 2)

CREATE TABLE therapists (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE patients (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    therapist_id BIGINT NOT NULL REFERENCES therapists(id) ON DELETE CASCADE,
    alias        TEXT NOT NULL,
    consent_on   DATE
);

CREATE TABLE uploads (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    patient_id  BIGINT NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL CHECK (platform IN ('chatgpt', 'claude', 'gemini')),
    file_key    TEXT NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE jobs (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    upload_id  BIGINT NOT NULL REFERENCES uploads(id) ON DELETE CASCADE,
    status     TEXT NOT NULL DEFAULT 'queued'
               CHECK (status IN ('queued', 'running', 'done', 'failed')),
    progress   INT NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 100),
    error      TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE conversations (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    upload_id   BIGINT NOT NULL REFERENCES uploads(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL,
    title       TEXT,
    external_id TEXT,
    started_at  TIMESTAMPTZ,
    UNIQUE (upload_id, external_id)
);

CREATE TABLE messages (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    text            TEXT NOT NULL,
    sent_at         TIMESTAMPTZ,
    external_id     TEXT,
    UNIQUE (conversation_id, external_id)
);

CREATE TABLE sentiment_scores (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    message_id BIGINT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    model      TEXT NOT NULL,
    label      TEXT NOT NULL,
    score      REAL NOT NULL,
    UNIQUE (message_id, model)
);

CREATE TABLE prompt_versions (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       TEXT NOT NULL,
    version    INT NOT NULL,
    template   TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (name, version)
);

CREATE TABLE insights (
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    patient_id        BIGINT NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    prompt_version_id BIGINT REFERENCES prompt_versions(id),
    job_id            BIGINT REFERENCES jobs(id) ON DELETE SET NULL,
    model             TEXT,
    category          TEXT NOT NULL,
    period_type       TEXT NOT NULL CHECK (period_type IN ('week', 'month')),
    period_start      DATE NOT NULL,
    summary           TEXT NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE evidence (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    insight_id BIGINT NOT NULL REFERENCES insights(id) ON DELETE CASCADE,
    message_id BIGINT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    char_start INT NOT NULL,
    char_end   INT NOT NULL,
    quote      TEXT NOT NULL
);

-- Indexes (make common lookups fast)
CREATE INDEX idx_messages_conversation ON messages (conversation_id, sent_at);
CREATE INDEX idx_jobs_status           ON jobs (status);
CREATE INDEX idx_insights_patient      ON insights (patient_id, period_start);
CREATE INDEX idx_insights_job          ON insights (job_id);
CREATE INDEX idx_evidence_insight      ON evidence (insight_id);
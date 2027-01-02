-- MindTrace database schema (version 3)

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
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    upload_id         BIGINT NOT NULL REFERENCES uploads(id) ON DELETE CASCADE,
    status            TEXT NOT NULL DEFAULT 'queued'
               CHECK (status IN ('queued', 'running', 'done', 'failed')),
    stage             TEXT NOT NULL DEFAULT 'parse'
               CHECK (stage IN ('parse', 'score', 'llm', 'done')),
    progress          INT NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 100),
    total_messages    INT NOT NULL DEFAULT 0 CHECK (total_messages >= 0),
    processed_messages INT NOT NULL DEFAULT 0 CHECK (processed_messages >= 0),
    error             TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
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

CREATE TABLE analysis_bundles (
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id   BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    period_start      DATE NOT NULL,
    input_hash        TEXT NOT NULL,
    messages          JSONB NOT NULL,
    prompt_version_id BIGINT NOT NULL REFERENCES prompt_versions(id),
    model             TEXT NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (conversation_id, period_start)
);

CREATE TABLE insights (
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    patient_id        BIGINT NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    conversation_id   BIGINT REFERENCES conversations(id) ON DELETE CASCADE,
    prompt_version_id BIGINT REFERENCES prompt_versions(id),
    job_id            BIGINT REFERENCES jobs(id) ON DELETE SET NULL,
    model             TEXT,
    category          TEXT NOT NULL CHECK (
        category IN (
            'mood', 'stressors', 'coping', 'relationships', 'sleep',
            'functioning', 'support', 'other'
        )
    ),
    period_type       TEXT NOT NULL CHECK (period_type IN ('week', 'month')),
    period_start      DATE NOT NULL,
    summary           TEXT NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE evidence (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    insight_id BIGINT NOT NULL REFERENCES insights(id) ON DELETE CASCADE,
    message_id BIGINT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    char_start INT NOT NULL CHECK (char_start >= 0),
    char_end   INT NOT NULL CHECK (char_end > char_start),
    quote      TEXT NOT NULL
);

-- Indexes (make common lookups fast)
CREATE INDEX idx_messages_conversation ON messages (conversation_id, sent_at);
CREATE INDEX idx_jobs_status           ON jobs (status);
CREATE INDEX idx_jobs_stage_status     ON jobs (stage, status);
CREATE INDEX idx_insights_patient      ON insights (patient_id, period_start);
CREATE INDEX idx_insights_conversation ON insights (conversation_id, period_type, period_start);
CREATE INDEX idx_insights_job          ON insights (job_id);
CREATE INDEX idx_evidence_insight      ON evidence (insight_id);

-- SQL aggregates for the Insights API. Sentiment is kept by model to avoid
-- mixing scores from different classifiers.
CREATE VIEW weekly_sentiment_aggregates AS
SELECT p.id AS patient_id,
       c.id AS conversation_id,
       date_trunc('week', m.sent_at AT TIME ZONE 'UTC')::date AS period_start,
       s.model,
       s.label AS sentiment_label,
       count(*) AS message_count,
       avg(s.score)::real AS average_score
FROM sentiment_scores s
JOIN messages m ON m.id = s.message_id
JOIN conversations c ON c.id = m.conversation_id
JOIN uploads u ON u.id = c.upload_id
JOIN patients p ON p.id = u.patient_id
WHERE m.sent_at IS NOT NULL
GROUP BY p.id, c.id, date_trunc('week', m.sent_at AT TIME ZONE 'UTC')::date,
         s.model, s.label;

CREATE VIEW monthly_sentiment_aggregates AS
SELECT p.id AS patient_id,
       c.id AS conversation_id,
       date_trunc('month', m.sent_at AT TIME ZONE 'UTC')::date AS period_start,
       s.model,
       s.label AS sentiment_label,
       count(*) AS message_count,
       avg(s.score)::real AS average_score
FROM sentiment_scores s
JOIN messages m ON m.id = s.message_id
JOIN conversations c ON c.id = m.conversation_id
JOIN uploads u ON u.id = c.upload_id
JOIN patients p ON p.id = u.patient_id
WHERE m.sent_at IS NOT NULL
GROUP BY p.id, c.id, date_trunc('month', m.sent_at AT TIME ZONE 'UTC')::date,
         s.model, s.label;

CREATE VIEW weekly_theme_counts AS
SELECT patient_id, conversation_id, period_start, category, count(*) AS theme_count
FROM insights
WHERE period_type = 'week'
GROUP BY patient_id, conversation_id, period_start, category;

CREATE VIEW monthly_theme_counts AS
SELECT patient_id,
       conversation_id,
       date_trunc('month', period_start)::date AS period_start,
       category,
       count(*) AS theme_count
FROM insights
WHERE period_type = 'week'
GROUP BY patient_id, conversation_id,
         date_trunc('month', period_start)::date, category;

CREATE VIEW weekly_events AS
SELECT i.id AS insight_id,
       i.patient_id,
       i.conversation_id,
       i.period_start,
       i.category,
       i.summary,
       COALESCE(
           jsonb_agg(
               jsonb_build_object(
                   'message_id', e.message_id,
                   'quote', e.quote,
                   'char_start', e.char_start,
                   'char_end', e.char_end
               ) ORDER BY e.id
           ) FILTER (WHERE e.id IS NOT NULL),
           '[]'::jsonb
       ) AS evidence
FROM insights i
LEFT JOIN evidence e ON e.insight_id = i.id
WHERE i.period_type = 'week'
GROUP BY i.id;

CREATE VIEW monthly_events AS
SELECT i.id AS insight_id,
       i.patient_id,
       i.conversation_id,
       date_trunc('month', i.period_start)::date AS period_start,
       i.category,
       i.summary,
       COALESCE(
           jsonb_agg(
               jsonb_build_object(
                   'message_id', e.message_id,
                   'quote', e.quote,
                   'char_start', e.char_start,
                   'char_end', e.char_end
               ) ORDER BY e.id
           ) FILTER (WHERE e.id IS NOT NULL),
           '[]'::jsonb
       ) AS evidence
FROM insights i
LEFT JOIN evidence e ON e.insight_id = i.id
WHERE i.period_type = 'week'
GROUP BY i.id;
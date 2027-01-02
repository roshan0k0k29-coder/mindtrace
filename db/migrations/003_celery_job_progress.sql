ALTER TABLE jobs
    ADD COLUMN IF NOT EXISTS stage TEXT NOT NULL DEFAULT 'parse',
    ADD COLUMN IF NOT EXISTS total_messages INT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS processed_messages INT NOT NULL DEFAULT 0;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'jobs_stage_check'
          AND conrelid = 'jobs'::regclass
    ) THEN
        ALTER TABLE jobs
            ADD CONSTRAINT jobs_stage_check
            CHECK (stage IN ('parse', 'score', 'llm', 'done'));
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'jobs_total_messages_check'
          AND conrelid = 'jobs'::regclass
    ) THEN
        ALTER TABLE jobs
            ADD CONSTRAINT jobs_total_messages_check
            CHECK (total_messages >= 0);
    END IF;
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'jobs_processed_messages_check'
          AND conrelid = 'jobs'::regclass
    ) THEN
        ALTER TABLE jobs
            ADD CONSTRAINT jobs_processed_messages_check
            CHECK (processed_messages >= 0);
    END IF;
END;
$$;

CREATE INDEX IF NOT EXISTS idx_jobs_stage_status ON jobs (stage, status);

-- Optional monthly partitioning for comments_comment.
-- Enable when the table crosses ~10M rows. Requires a downtime window
-- (or use pg_partman for online conversion). Django ORM still writes/reads
-- against the parent table.

BEGIN;

-- 1. Rename the existing table
ALTER TABLE comments_comment RENAME TO comments_comment_legacy;

-- 2. Create the partitioned parent
CREATE TABLE comments_comment (
    id          BIGSERIAL,
    author_id   BIGINT NOT NULL,
    parent_id   BIGINT NULL,
    text        TEXT NOT NULL,
    text_safe   TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);

-- 3. Create monthly partitions for the last year + next month
CREATE TABLE comments_comment_2026_01 PARTITION OF comments_comment
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE comments_comment_2026_02 PARTITION OF comments_comment
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
-- ... add more via cron / pg_partman

-- 4. Copy legacy rows into partitions
INSERT INTO comments_comment SELECT * FROM comments_comment_legacy;

-- 5. Rebuild indexes on each partition
CREATE INDEX ON comments_comment (created_at DESC);
CREATE INDEX ON comments_comment (parent_id);

-- 6. Drop legacy table
DROP TABLE comments_comment_legacy;

COMMIT;

-- Automate future partition creation:
--   pg_partman: SELECT partman.create_parent('public.comments_comment', 'created_at', 'range', 'monthly');

CREATE TABLE IF NOT EXISTS votes (
    voter_id UUID PRIMARY KEY,
    choice TEXT NOT NULL CHECK (choice IN ('mountains', 'coast')),
    stream_ms NUMERIC(20, 0) NOT NULL,
    stream_seq NUMERIC(20, 0) NOT NULL
);

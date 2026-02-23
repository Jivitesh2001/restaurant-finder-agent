-- Initialize databases for the agent pipeline
-- Note: docker entrypoint init scripts run against the default POSTGRES_DB

-- Sessions tracking table in the agent database
CREATE TABLE IF NOT EXISTS sessions (
    session_id  VARCHAR(255) PRIMARY KEY,
    user_id     VARCHAR(255),
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata    JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at);

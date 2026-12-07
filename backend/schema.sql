-- Member 2 tables (reference export, PostgreSQL). Source of truth: Alembic migrations.
-- Depends on Member 1 tables: users(id), campuses(id).

CREATE TABLE categories (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(80)  NOT NULL UNIQUE,
    description VARCHAR(255),
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE issues (
    id           SERIAL PRIMARY KEY,
    title        VARCHAR(150) NOT NULL,
    description  TEXT         NOT NULL,
    category_id  INTEGER      NOT NULL REFERENCES categories(id),
    campus_id    INTEGER      NOT NULL REFERENCES campuses(id),
    creator_id   INTEGER      NOT NULL REFERENCES users(id),
    status       VARCHAR(20)  NOT NULL DEFAULT 'open',
    priority     VARCHAR(20)  NOT NULL DEFAULT 'low',
    is_anonymous BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    resolved_at  TIMESTAMPTZ,
    closed_at    TIMESTAMPTZ,
    CONSTRAINT ck_issues_status   CHECK (status   IN ('open','in_progress','resolved','closed')),
    CONSTRAINT ck_issues_priority CHECK (priority IN ('low','medium','high','critical'))
);
CREATE INDEX ix_issues_category_id ON issues(category_id);
CREATE INDEX ix_issues_campus_id   ON issues(campus_id);
CREATE INDEX ix_issues_creator_id  ON issues(creator_id);
CREATE INDEX ix_issues_status      ON issues(status);
CREATE INDEX ix_issues_priority    ON issues(priority);

CREATE TABLE status_history (
    id            SERIAL PRIMARY KEY,
    issue_id      INTEGER     NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    old_status    VARCHAR(20),               -- NULL = issue creation
    new_status    VARCHAR(20) NOT NULL,
    changed_by_id INTEGER REFERENCES users(id),  -- NULL = system job
    note          TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_status_history_issue_id ON status_history(issue_id);

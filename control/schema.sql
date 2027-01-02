CREATE TABLE IF NOT EXISTS incidents (
    id serial PRIMARY KEY,
    state text NOT NULL CHECK (state IN ('open', 'investigating', 'awaiting_approval',
                                         'fixing', 'verifying', 'resolved', 'escalated')),
    alert_name text NOT NULL,
    started_at timestamptz NOT NULL DEFAULT now(),
    resolved_at timestamptz
);

CREATE TABLE IF NOT EXISTS incident_events (
    id serial PRIMARY KEY,
    incident_id integer NOT NULL REFERENCES incidents (id),
    type text NOT NULL,
    detail text NOT NULL,
    time timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS changes (
    id serial PRIMARY KEY,
    service text NOT NULL,
    old_value text NOT NULL,
    new_value text NOT NULL,
    time timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reports (
    id serial PRIMARY KEY,
    incident_id integer NOT NULL REFERENCES incidents (id),
    version integer NOT NULL DEFAULT 1,
    verdict text NOT NULL,
    service text,
    cause text NOT NULL,
    claims jsonb NOT NULL,
    action text NOT NULL,
    target text NOT NULL,
    model text NOT NULL,
    tokens integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS snapshots (
    incident_id integer PRIMARY KEY REFERENCES incidents (id),
    data jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence (
    id serial PRIMARY KEY,
    incident_id integer NOT NULL REFERENCES incidents (id),
    ref text NOT NULL,
    source text NOT NULL,
    query jsonb NOT NULL,
    result jsonb NOT NULL,
    time timestamptz NOT NULL DEFAULT now(),
    UNIQUE (incident_id, ref)
);

ALTER TABLE reports ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'agent';
ALTER TABLE reports ADD COLUMN IF NOT EXISTS seconds integer;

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

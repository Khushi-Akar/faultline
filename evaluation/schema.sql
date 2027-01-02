CREATE TABLE IF NOT EXISTS ground_truth (
    run_id serial PRIMARY KEY,
    failure text NOT NULL,
    service text NOT NULL,
    category text NOT NULL,
    injected_at timestamptz NOT NULL DEFAULT now(),
    cleared_at timestamptz
);

CREATE TABLE IF NOT EXISTS readings (
    node_id     TEXT        NOT NULL,
    measured_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    co2_ppm     INTEGER,
    temp_c      REAL,
    rh_pct      REAL,
    PRIMARY KEY (node_id, measured_at)
);

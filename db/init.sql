CREATE TABLE analyze_requests (
    id                    SERIAL PRIMARY KEY,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    control_conversions   INTEGER NOT NULL,
    control_visitors      INTEGER NOT NULL,
    treatment_conversions INTEGER NOT NULL,
    treatment_visitors    INTEGER NOT NULL,
    lift                  DOUBLE PRECISION,
    p_value               DOUBLE PRECISION NOT NULL
);
import os

import psycopg

DATABASE_URL = os.environ.get("DATABASE_URL")


def save_analyze_request(req, result):
    """Save one /analyze request and its result as a row in Postgres."""
    if DATABASE_URL is None:
        return  # no database configured (e.g. tests, or running without Docker)

    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(
            """
            INSERT INTO analyze_requests
                (control_conversions, control_visitors,
                 treatment_conversions, treatment_visitors, lift, p_value)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (req.control_conversions, req.control_visitors,
             req.treatment_conversions, req.treatment_visitors,
             result["lift"], result["p_value"]),
        )
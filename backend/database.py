import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "vehicle_analytics"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "")
    )


def initialize_database():
    sql = """
    CREATE TABLE IF NOT EXISTS detections (
        id SERIAL PRIMARY KEY,
        vehicle_id INTEGER NOT NULL,
        vehicle_type VARCHAR(50) NOT NULL,
        vehicle_color VARCHAR(30) NOT NULL,
        camera_name VARCHAR(100) NOT NULL,
        confidence FLOAT NOT NULL,
        direction VARCHAR(20),
        detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_detections_time
    ON detections(detected_at);

    CREATE INDEX IF NOT EXISTS idx_detections_camera
    ON detections(camera_name);
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)

    print("PostgreSQL database initialized.")


def insert_detection(
    vehicle_id,
    vehicle_type,
    vehicle_color,
    camera_name,
    confidence,
    direction
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO detections (
                    vehicle_id,
                    vehicle_type,
                    vehicle_color,
                    camera_name,
                    confidence,
                    direction
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    vehicle_id,
                    vehicle_type,
                    vehicle_color,
                    camera_name,
                    confidence,
                    direction
                )
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_dashboard_metrics():
    sql = """
    SELECT
        COUNT(*) AS total_vehicles,
        COUNT(*) FILTER (
            WHERE detected_at::date = CURRENT_DATE
        ) AS today_vehicles,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'White'
        ) AS white,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'Black'
        ) AS black,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'Silver'
        ) AS silver,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'Red'
        ) AS red,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'Blue'
        ) AS blue,
        COUNT(*) FILTER (
            WHERE vehicle_color = 'Other'
        ) AS other
    FROM detections
    """

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql)
            return cursor.fetchone()


def get_recent_detections(limit=20):
    sql = """
    SELECT
        id,
        vehicle_id,
        vehicle_type,
        vehicle_color,
        camera_name,
        confidence,
        direction,
        detected_at
    FROM detections
    ORDER BY detected_at DESC
    LIMIT %s
    """

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql, (limit,))
            rows = cursor.fetchall()

    for row in rows:
        row["detected_at"] = row["detected_at"].isoformat()

    return rows
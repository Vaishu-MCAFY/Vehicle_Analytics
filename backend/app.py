import time

import cv2
import numpy as np

from flask import (
    Flask,
    jsonify,
    Response,
    stream_with_context
)

from flask_cors import CORS

import database
import detection


# ==================================================
# 1. FLASK CONFIGURATION
# ==================================================

app = Flask(__name__)

CORS(app)


# ==================================================
# 2. HOME API
# ==================================================

@app.route("/")
def home():

    return jsonify({
        "application": "VisionTrack",
        "message": "Vehicle Analytics Backend is running"
    })


# ==================================================
# 3. CAMERA STATUS
# ==================================================

def camera_is_active(status):

    last_frame = status.get("last_frame_time")

    return (
        status.get("camera_status") == "connected"
        and last_frame is not None
        and time.time() - last_frame < 10
    )


# ==================================================
# 4. HEALTH API
# ==================================================

@app.route("/api/health")
def health():

    connection = None

    try:

        connection = database.get_connection()

        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

        status = detection.get_status()

        return jsonify({
            "status": "running",
            "backend": "connected",
            "database": "connected",
            "ai_detection": status.get("ai_detection"),
            "camera_status": status.get("camera_status"),
            "error": status.get("error")
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "backend": "running",
            "database": "disconnected",
            "error": str(error)
        }), 503

    finally:

        if connection is not None:
            connection.close()


# ==================================================
# 5. METRICS API
# ==================================================

@app.route("/api/metrics")
def metrics():

    try:

        data = database.get_dashboard_metrics()

        status = detection.get_status()

        result = {
            "total_vehicles": int(
                data["total_vehicles"] or 0
            ),

            "today_vehicles": int(
                data["today_vehicles"] or 0
            ),

            "active_cameras": (
                1 if camera_is_active(status) else 0
            ),

            "ai_detection": status.get("ai_detection"),

            "camera_status": status.get("camera_status"),

            "color_breakdown": {
                "White": int(data["white"] or 0),
                "Black": int(data["black"] or 0),
                "Silver": int(data["silver"] or 0),
                "Red": int(data["red"] or 0),
                "Blue": int(data["blue"] or 0),
                "Other": int(data["other"] or 0)
            }
        }

        return jsonify(result)

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# ==================================================
# 6. DASHBOARD API
# ==================================================

@app.route("/api/dashboard")
def dashboard():

    try:

        data = database.get_dashboard_metrics()

        records = database.get_recent_detections(20)

        status = detection.get_status()

        result = {
            "backend": "connected",

            "totalVehicles": int(
                data["total_vehicles"] or 0
            ),

            "todayVehicles": int(
                data["today_vehicles"] or 0
            ),

            "activeCameras": (
                1 if camera_is_active(status) else 0
            ),

            "aiDetection": status.get("ai_detection"),

            "cameraStatus": status.get("camera_status"),

            "vehicleColourBreakdown": {
                "White": int(data["white"] or 0),
                "Black": int(data["black"] or 0),
                "Silver": int(data["silver"] or 0),
                "Red": int(data["red"] or 0),
                "Blue": int(data["blue"] or 0),
                "Other": int(data["other"] or 0)
            },

            "recentDetections": records
        }

        return jsonify(result)

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# ==================================================
# 7. DETECTIONS API
# ==================================================

@app.route("/api/detections")
def detections_api():

    try:

        records = database.get_recent_detections(20)

        return jsonify(records)

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# ==================================================
# 8. CAMERAS API
# ==================================================

@app.route("/api/cameras")
def cameras():

    status = detection.get_status()

    active = camera_is_active(status)

    return jsonify([
        {
            "camera_id": 1,
            "camera_name": "Camera 1",
            "rtsp_url": "rtsp://127.0.0.1:8554/vehicle",
            "status": "active" if active else "disconnected"
        }
    ])


# ==================================================
# 9. WAITING FRAME
# ==================================================

def create_waiting_frame():

    frame = np.zeros(
        (360, 640, 3),
        dtype=np.uint8
    )

    cv2.putText(
        frame,
        "VISIONTRACK",
        (220, 145),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        "Waiting for RTSP camera...",
        (165, 200),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2,
        cv2.LINE_AA
    )

    return frame


# ==================================================
# 10. MJPEG VIDEO GENERATOR
# ==================================================

def generate_video():

    while True:

        frame = detection.get_latest_frame()

        if frame is None:

            frame = create_waiting_frame()

            delay = 0.5

        else:

            if frame.size == 0:
                time.sleep(0.1)
                continue

            delay = 0.04

        success, buffer = cv2.imencode(
            ".jpg",
            frame,
            [
                int(cv2.IMWRITE_JPEG_QUALITY),
                70
            ]
        )

        if not success:

            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n"
            b"Cache-Control: no-cache\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )

        time.sleep(delay)


# ==================================================
# 11. LIVE VIDEO API
# ==================================================

@app.route("/video/live")
@app.route("/video/annotated.mjpg")
def live_video():

    return Response(
        stream_with_context(generate_video()),

        mimetype=(
            "multipart/x-mixed-replace; boundary=frame"
        ),

        headers={
            "Cache-Control": (
                "no-cache, no-store, must-revalidate"
            ),

            "Pragma": "no-cache",

            "Connection": "keep-alive",

            "X-Accel-Buffering": "no"
        }
    )


# ==================================================
# 12. START FLASK APPLICATION
# ==================================================

if __name__ == "__main__":

    print("Initializing VisionTrack backend...")

    try:

        database.initialize_database()

        print("Database connection successful.")

    except Exception as error:

        print(
            "PostgreSQL connection failed:",
            error
        )

        raise SystemExit(
            "Fix PostgreSQL credentials/database in backend/.env"
        )

    # Start YOLO detection in a background thread.
    detection.start_detection()

    print("----------------------------------------")
    print("VisionTrack backend started")
    print("----------------------------------------")

    print("Home: http://127.0.0.1:5000/")
    print("Health: http://127.0.0.1:5000/api/health")
    print("Dashboard: http://127.0.0.1:5000/api/dashboard")
    print("Metrics: http://127.0.0.1:5000/api/metrics")
    print("Video: http://127.0.0.1:5000/video/live")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )

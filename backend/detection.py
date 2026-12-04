
import os

# Configure FFmpeg before importing OpenCV.
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
    "rtsp_transport;tcp|stimeout;5000000"
)

import time
import threading
from pathlib import Path

import cv2
from dotenv import load_dotenv
from ultralytics import YOLO

import database


# ==================================================
# 1. CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

RTSP_URL = os.getenv(
    "RTSP_URL",
    "rtsp://127.0.0.1:8554/vehicle"
)

CAMERA_NAME = os.getenv("CAMERA_NAME", "Camera 1")
MODEL_NAME = os.getenv("YOLO_MODEL", "yolov8n.pt")

CONFIDENCE = float(os.getenv("CONFIDENCE", "0.35"))
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "640"))
LINE_POSITION = float(os.getenv("LINE_POSITION", "0.60"))

VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}


# ==================================================
# 2. SHARED DETECTOR STATE
# ==================================================

frame_lock = threading.Lock()
status_lock = threading.Lock()

latest_frame = None
detector_thread = None

stop_event = threading.Event()

status = {
    "ai_detection": "stopped",
    "camera_status": "disconnected",
    "last_frame_time": None,
    "error": None
}


def update_status(**kwargs):
    with status_lock:
        status.update(kwargs)


def get_status():
    with status_lock:
        return status.copy()


def get_latest_frame():
    with frame_lock:
        if latest_frame is None:
            return None

        return latest_frame.copy()


def clear_latest_frame():
    global latest_frame

    with frame_lock:
        latest_frame = None


# ==================================================
# 3. RTSP CONNECTION
# ==================================================

def connect_rtsp():

    print("Connecting to RTSP camera...")

    cap = None

    try:
        # OpenCV versions supporting timeout parameters.
        params = [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000
        ]

        cap = cv2.VideoCapture(
            RTSP_URL,
            cv2.CAP_FFMPEG,
            params
        )

    except (cv2.error, TypeError):
        # Compatibility fallback for older OpenCV versions.
        cap = cv2.VideoCapture(
            RTSP_URL,
            cv2.CAP_FFMPEG
        )

    if cap is None or not cap.isOpened():

        if cap is not None:
            cap.release()

        print("RTSP connection failed.")
        return None

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    print("RTSP camera connected.")

    return cap


# ==================================================
# 4. VEHICLE COLOUR ESTIMATION
# ==================================================

def estimate_color(vehicle_crop):
    """
    Estimate colour using HSV image values.

    This is a heuristic, not a trained colour model.
    """

    if vehicle_crop is None or vehicle_crop.size == 0:
        return "Other"

    try:
        hsv = cv2.cvtColor(
            vehicle_crop,
            cv2.COLOR_BGR2HSV
        )

        # Use the central region to reduce background influence.
        height, width = hsv.shape[:2]

        y1 = int(height * 0.20)
        y2 = int(height * 0.80)
        x1 = int(width * 0.20)
        x2 = int(width * 0.80)

        center = hsv[y1:y2, x1:x2]

        if center.size == 0:
            center = hsv

        h = center[:, :, 0]
        s = center[:, :, 1]
        v = center[:, :, 2]

        avg_h = float(h.mean())
        avg_s = float(s.mean())
        avg_v = float(v.mean())

        if avg_v < 50:
            return "Black"

        if avg_s < 35 and avg_v > 190:
            return "White"

        if avg_s < 45:
            return "Silver"

        if avg_h < 10 or avg_h > 170:
            return "Red"

        if 90 <= avg_h <= 130:
            return "Blue"

        return "Other"

    except cv2.error:
        return "Other"


# ==================================================
# 5. DATABASE VEHICLE ID
# ==================================================

def get_next_vehicle_id():

    connection = None

    try:
        connection = database.get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT COALESCE(MAX(vehicle_id), 0)
                FROM detections
                """
            )

            result = cursor.fetchone()

            return int(result[0]) + 1

    finally:
        if connection is not None:
            connection.close()


# ==================================================
# 6. DRAW TEXT
# ==================================================

def draw_text(frame, text, position, color=(0, 255, 0)):
    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        color,
        2,
        cv2.LINE_AA
    )


# ==================================================
# 7. MAIN DETECTION LOOP
# ==================================================

def detection_loop():

    global latest_frame

    cap = None

    try:

        print("Loading YOLOv8 model...")

        model = YOLO(MODEL_NAME)

        print("YOLOv8 model loaded successfully.")

        next_vehicle_id = get_next_vehicle_id()

        counted_track_ids = set()
        previous_centers = {}

        update_status(
            ai_detection="running",
            camera_status="disconnected",
            last_frame_time=None,
            error=None
        )

        print("Starting RTSP vehicle detection...")
        print("RTSP URL:", RTSP_URL)

        # ==========================================
        # CONTINUOUS RTSP PROCESSING
        # ==========================================

        while not stop_event.is_set():

            # --------------------------------------
            # CONNECT CAMERA
            # --------------------------------------

            if cap is None or not cap.isOpened():

                if cap is not None:
                    cap.release()

                cap = connect_rtsp()

                if cap is None:

                    clear_latest_frame()

                    update_status(
                        camera_status="disconnected",
                        error="Unable to connect to RTSP stream"
                    )

                    time.sleep(3)
                    continue

                # Reset tracking state on reconnection.
                previous_centers.clear()
                counted_track_ids.clear()

                update_status(
                    camera_status="connected",
                    error=None
                )

            # --------------------------------------
            # READ FRAME
            # --------------------------------------

            success, frame = cap.read()

            if (
                not success
                or frame is None
                or frame.size == 0
            ):

                print(
                    "RTSP frame unavailable. Reconnecting..."
                )

                update_status(
                    camera_status="disconnected",
                    error="RTSP frame decoding failed"
                )

                cap.release()
                cap = None

                clear_latest_frame()

                time.sleep(2)
                continue

            # --------------------------------------
            # RESIZE FRAME
            # --------------------------------------

            original_height, original_width = frame.shape[:2]

            if original_width > FRAME_WIDTH:

                new_height = int(
                    original_height
                    * FRAME_WIDTH
                    / original_width
                )

                frame = cv2.resize(
                    frame,
                    (FRAME_WIDTH, new_height),
                    interpolation=cv2.INTER_AREA
                )

            height, width = frame.shape[:2]

            line_y = int(height * LINE_POSITION)

            # --------------------------------------
            # YOLOV8 BYTETRACK
            # --------------------------------------

            try:

                results = model.track(
                    frame,
                    persist=True,
                    classes=list(VEHICLE_CLASSES.keys()),
                    conf=CONFIDENCE,
                    device="cpu",
                    tracker="bytetrack.yaml",
                    verbose=False
                )

            except Exception as error:

                update_status(error=str(error))

                print("YOLO tracking error:", error)

                time.sleep(0.5)
                continue

            frame_vehicle_count = 0

            # --------------------------------------
            # PROCESS VEHICLE DETECTIONS
            # --------------------------------------

            for result in results:

                if result.boxes is None:
                    continue

                for box in result.boxes:

                    class_id = int(box.cls[0].item())

                    if class_id not in VEHICLE_CLASSES:
                        continue

                    vehicle_name = VEHICLE_CLASSES[class_id]

                    confidence = float(box.conf[0].item())

                    # Tracking ID can occasionally be missing.
                    track_id = None

                    if box.id is not None:
                        track_id = int(box.id[0].item())

                    x1, y1, x2, y2 = map(
                        int,
                        box.xyxy[0].tolist()
                    )

                    # Keep coordinates within frame.
                    x1 = max(0, min(x1, width - 1))
                    x2 = max(0, min(x2, width))

                    y1 = max(0, min(y1, height - 1))
                    y2 = max(0, min(y2, height))

                    if x2 <= x1 or y2 <= y1:
                        continue

                    frame_vehicle_count += 1

                    # ------------------------------
                    # ESTIMATE COLOUR
                    # ------------------------------

                    vehicle_crop = frame[y1:y2, x1:x2]

                    vehicle_color = estimate_color(
                        vehicle_crop
                    )

                    # ------------------------------
                    # VEHICLE CENTRE
                    # ------------------------------

                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2

                    crossed_line = False
                    direction = None

                    if track_id is not None:

                        previous_y = previous_centers.get(
                            track_id
                        )

                        if previous_y is not None:

                            crossed_line = (
                                (
                                    previous_y < line_y
                                    and center_y >= line_y
                                )
                                or
                                (
                                    previous_y > line_y
                                    and center_y <= line_y
                                )
                            )

                            if crossed_line:

                                direction = (
                                    "down"
                                    if center_y > previous_y
                                    else "up"
                                )

                        previous_centers[track_id] = center_y

                    # ------------------------------
                    # SAVE VEHICLE ONCE
                    # ------------------------------

                    if (
                        crossed_line
                        and track_id is not None
                        and track_id not in counted_track_ids
                    ):

                        vehicle_id = next_vehicle_id

                        try:

                            database.insert_detection(
                                vehicle_id=vehicle_id,
                                vehicle_type=vehicle_name,
                                vehicle_color=vehicle_color,
                                camera_name=CAMERA_NAME,
                                confidence=confidence,
                                direction=direction
                            )

                            counted_track_ids.add(track_id)
                            next_vehicle_id += 1

                            print(
                                f"Saved vehicle {vehicle_id}: "
                                f"{vehicle_name}, "
                                f"{vehicle_color}, "
                                f"{direction}"
                            )

                        except Exception as error:

                            update_status(error=str(error))

                            print(
                                "PostgreSQL insert failed:",
                                error
                            )

                    # ------------------------------
                    # DRAW BOUNDING BOX
                    # ------------------------------

                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        (0, 255, 0),
                        2
                    )

                    if track_id is not None:
                        label = (
                            f"ID:{track_id} "
                            f"{vehicle_name} "
                            f"{vehicle_color} "
                            f"{confidence:.2f}"
                        )
                    else:
                        label = (
                            f"{vehicle_name} "
                            f"{vehicle_color} "
                            f"{confidence:.2f}"
                        )

                    draw_text(
                        frame,
                        label,
                        (x1, max(y1 - 10, 20))
                    )

                    cv2.circle(
                        frame,
                        (center_x, center_y),
                        4,
                        (0, 0, 255),
                        -1
                    )

            # --------------------------------------
            # DRAW COUNTING LINE
            # --------------------------------------

            cv2.line(
                frame,
                (0, line_y),
                (width, line_y),
                (0, 255, 255),
                2
            )

            draw_text(
                frame,
                f"Vehicles in frame: {frame_vehicle_count}",
                (20, 35),
                (0, 0, 255)
            )

            draw_text(
                frame,
                f"Total counted: {next_vehicle_id - 1}",
                (20, 70),
                (255, 255, 0)
            )

            draw_text(
                frame,
                "VISIONTRACK - LIVE",
                (20, 105),
                (0, 255, 0)
            )

            # --------------------------------------
            # SEND FRAME TO FLASK
            # --------------------------------------

            with frame_lock:
                latest_frame = frame.copy()

            update_status(
                ai_detection="running",
                camera_status="connected",
                last_frame_time=time.time(),
                error=None
            )

    except Exception as error:

        print("Detection thread error:", error)

        update_status(
            ai_detection="error",
            camera_status="disconnected",
            error=str(error)
        )

    finally:

        if cap is not None:
            cap.release()

        clear_latest_frame()

        if not stop_event.is_set():
            update_status(
                ai_detection="error",
                camera_status="disconnected"
            )
        else:
            update_status(
                ai_detection="stopped",
                camera_status="disconnected"
            )

        print("Vehicle detection stopped.")


# ==================================================
# 8. START DETECTION THREAD
# ==================================================

def start_detection():

    global detector_thread

    if (
        detector_thread is not None
        and detector_thread.is_alive()
    ):
        print("Detection is already running.")
        return

    stop_event.clear()

    detector_thread = threading.Thread(
        target=detection_loop,
        daemon=True,
        name="VisionTrack-Detection"
    )

    detector_thread.start()

    print("Detection thread started.")


# ==================================================
# 9. STOP DETECTION THREAD
# ==================================================

def stop_detection():

    stop_event.set()

    if detector_thread is not None:
        detector_thread.join(timeout=7)

    print("Detection stop requested.")

# Vehicle_Analytics
Real time vehicle analytics pipeline

# VisionTrack – Real-Time Vehicle Analytics Pipeline
A real-time vehicle detection, tracking, counting and analytics application built using Python, OpenCV, YOLOv8, ByteTrack, Flask, PostgreSQL and React.

## 1. Project Overview

VisionTrack is a computer vision-based vehicle analytics system that processes live video streams and extracts useful traffic information.

The application detects vehicles, tracks their movement, estimates their colours, counts vehicles crossing a virtual line and stores the results in PostgreSQL.

### Main Features

- Real-time video streaming using MediaMTX and RTSP.
- Video encoding and publishing using FFmpeg.
- Vehicle detection using YOLOv8.
- Object tracking using ByteTrack.
- Vehicle classification:
  - Car
  - Motorcycle
  - Bus
  - Truck
- Bounding box extraction and visualization.
- Unique tracking IDs.
- Vehicle colour estimation using OpenCV and HSV.
- Virtual line-crossing vehicle counting.
- Direction estimation (up/down).
- PostgreSQL database integration.
- Flask REST APIs.
- Annotated live video using MJPEG.
- React dashboard with automatically refreshed metrics.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Computer vision | OpenCV |
| Object detection | YOLOv8 |
| Object tracking | ByteTrack |
| Video streaming | MediaMTX |
| Video publishing | FFmpeg |
| Backend | Flask |
| Database | PostgreSQL |
| Frontend | React |
| Frontend development server | Vite |

## 3. System Architecture

                 INPUT VIDEO
                 traffic.mp4
                      |
                      v
                    FFmpeg
             Video encoding / RTSP
                      |
                      v
                   MediaMTX
               RTSP Server :8554
                      |
                      v
              Python + OpenCV
                RTSP Capture
                      |
                      v
                 YOLOv8
              Vehicle Detection
                      |
                      v
                 ByteTrack
                Object IDs
                      |
                      v
             Vehicle Analytics
          +----------------------+
          | Bounding Boxes       |
          | Colour Estimation    |
          | Line Crossing        |
          | Direction Estimation|
          +----------------------+
                      |
                      v
                 PostgreSQL
               Vehicle Records
                      |
                      v
                  Flask API
              REST + MJPEG Video
                      |
                      v
                React Dashboard
          Metrics / Live Video / Records

### Data Flow

1. FFmpeg reads the input traffic video.
2. FFmpeg encodes and publishes it to MediaMTX using RTSP.
3. MediaMTX provides the RTSP stream.
4. OpenCV captures frames from the RTSP URL.
5. YOLOv8 detects vehicles in each frame.
6. ByteTrack assigns tracking IDs to detected objects.
7. OpenCV estimates vehicle colours.
8. The backend checks whether tracked vehicles cross the virtual counting line.
9. Counted vehicle information is inserted into PostgreSQL.
10. Flask provides dashboard data and annotated video.
11. React retrieves the API data and displays the results.

## 4. Project Directory Structure

Vehicle_Analytics/
│
├── backend/
│   ├── app.py
│   ├── detection.py
│   ├── database.py
│   ├── requirements.txt
│   ├── .env
│   └── .venv/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── LiveVideo.jsx
│   │   └── App.css
│   ├── public/
│   ├── package.json
│   └── .env
│
├── mt/
│   ├── mediamtx.exe
│   └── mediamtx.yml
│
├── videos/
│   └── traffic.mp4
│
├── runs/


The YOLO model weights may be downloaded automatically by Ultralytics when the model is first loaded. Do not commit large model weights or input videos unless required.

## 5. System Requirements

### Hardware

- Windows 10, 64-bit.
- Minimum 8 GB RAM recommended for this CPU-based development setup.
- Intel or AMD processor.
- Available disk space for Python packages and model weights.
- Webcam is not required by the application itself.

### Software

Install the following:

1. Python 3.10 or 3.11.
2. Visual Studio Code.
3. Node.js LTS and npm.
4. PostgreSQL.
5. FFmpeg.
6. MediaMTX.

Useful downloads:

- Python: https://www.python.org/downloads/
- VS Code: https://code.visualstudio.com/
- Node.js: https://nodejs.org/
- PostgreSQL: https://www.postgresql.org/download/
- FFmpeg: https://ffmpeg.org/download.html
- MediaMTX: https://github.com/bluenviron/mediamtx/releases

Verify installations in PowerShell:

powershell

python --version
pip --version
node --version
npm --version
ffmpeg -version

If a command is not recognized, check that the software's installation directory is included in Windows PATH.

## 6. Clone the Repository

Open PowerShell:



## 7. Backend Installation

Open a VS Code terminal:

```powershell
cd D:\Vehicle_Analytics\backend
```

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### requirements.txt

```text
Flask
Flask-Cors
python-dotenv
psycopg2-binary
opencv-python
ultralytics
numpy
```

Check important imports:

```powershell
python -c "import cv2, torch, ultralytics, flask, psycopg2; print('Backend dependencies installed')"
```

## 8. PostgreSQL Configuration

Start the PostgreSQL Windows service.

Check its status:

```powershell
Get-Service *postgres*
```

Create the database using pgAdmin or the PostgreSQL SQL shell:

```sql
CREATE DATABASE vehicle_analytics;
```

Connect to `vehicle_analytics` and create the detections table:

```sql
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

CREATE INDEX IF NOT EXISTS idx_detections_detected_at
ON detections(detected_at);

CREATE INDEX IF NOT EXISTS idx_detections_camera_name
ON detections(camera_name);
```

If `database.py` already creates this table automatically, the separate SQL is provided as a reference and verification script.

### Verify database records

```sql
SELECT *
FROM detections
ORDER BY detected_at DESC
LIMIT 20;
```

### PostgreSQL connection configuration

Create `backend/.env`:

``env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=vehicle_analytics
DB_USER=postgres
DB_PASSWORD=YOUR_ACTUAL_POSTGRES_PASSWORD

RTSP_URL=rtsp://127.0.0.1:8554/vehicle
CAMERA_NAME=Camera 1

YOLO_MODEL=yolov8n.pt
CONFIDENCE=0.35
FRAME_WIDTH=640
LINE_POSITION=0.60

Replace `YOUR_ACTUAL_POSTGRES_PASSWORD` with your PostgreSQL password.

Do not upload this file to GitHub.

## 9. MediaMTX Configuration

MediaMTX acts as the RTSP streaming server.

Place the executable and configuration file inside:

```text
Vehicle_Analytics/
└── mt/
    ├── mediamtx.exe
    └── mediamtx.yml
```

Example `mediamtx.yml`:

```yaml
logLevel: info

rtsp: yes
rtspAddress: :8554

hls: yes
hlsAddress: :8888

paths:
  vehicle:
    source: publisher
```

Start MediaMTX:

```powershell
cd D:\Vehicle_Analytics\mt

.\mediamtx.exe mediamtx.yml
```

The RTSP stream URL is:

```text
rtsp://127.0.0.1:8554/vehicle
```

The optional HLS playback URL is:

```text
http://127.0.0.1:8888/vehicle/index.m3u8
```

The React dashboard in this project uses the annotated Flask MJPEG stream rather than relying on HLS playback.

## 10. FFmpeg Video Publishing

FFmpeg reads the traffic video and publishes it to MediaMTX.

Ensure that the input file exists:

```text
D:\Vehicle_Analytics\videos\traffic.mp4
```

Check FFmpeg:

```powershell
ffmpeg -version
```

Run the following command:

```powershell
ffmpeg -re -stream_loop -1 -i "D:\Vehicle_Analytics\videos\traffic.mp4" -an -vf "scale=640:-2" -c:v libx264 -preset ultrafast -tune zerolatency -profile:v baseline -level 3.0 -pix_fmt yuv420p -r 20 -g 20 -bf 0 -b:v 1200k -maxrate 1200k -bufsize 2400k -f rtsp -rtsp_transport tcp rtsp://127.0.0.1:8554/vehicle
```

### FFmpeg command explanation

| Option | Purpose |
|---|---|
| `-re` | Reads the file at approximately its original playback rate |
| `-stream_loop -1` | Repeats the video continuously |
| `-i` | Specifies the input video |
| `-an` | Disables audio |
| `scale=640:-2` | Resizes the video to 640 pixels wide while preserving aspect ratio and even height |
| `libx264` | H.264 video encoder |
| `ultrafast` | Reduces encoding overhead |
| `zerolatency` | Reduces encoding latency |
| `baseline` | Uses H.264 baseline profile |
| `yuv420p` | Sets compatible pixel format |
| `-r 20` | Sets output frame rate to 20 FPS |
| `-g 20` | Sets GOP size to 20 |
| `-bf 0` | Disables B-frames |
| `-b:v 1200k` | Sets target video bitrate |
| `-rtsp_transport tcp` | Uses TCP for RTSP transport |

Keep this terminal running while testing.

## 11. Vehicle Detection and Tracking Pipeline

The core processing is implemented in:

```text
backend/detection.py
```

### Vehicle class mapping

The COCO model class IDs used by the application are:

```python
VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}
```

### YOLOv8 model

The application loads:

```python
model = YOLO("yolov8n.pt")
```

The `n` model is the nano version and is suitable for lightweight CPU-based experimentation.

### RTSP frame capture

```python
cap = cv2.VideoCapture(
    RTSP_URL,
    cv2.CAP_FFMPEG
)
```

OpenCV reads frames from the MediaMTX RTSP stream.

### Detection and tracking

```python
results = model.track(
    frame,
    persist=True,
    classes=list(VEHICLE_CLASSES.keys()),
    conf=CONFIDENCE,
    device="cpu",
    tracker="bytetrack.yaml",
    verbose=False
)
```

The detection results contain bounding boxes, class IDs, confidence scores and, when tracking is available, object IDs.

### Bounding box extraction

```python
x1, y1, x2, y2 = map(
    int,
    box.xyxy[0].tolist()
)
```

The coordinates represent the top-left and bottom-right corners of a detected vehicle.

OpenCV draws the bounding box and label on the frame.

### Vehicle colour estimation

The application crops the vehicle region and converts it to HSV:

```python
hsv = cv2.cvtColor(
    vehicle_crop,
    cv2.COLOR_BGR2HSV
)
```

The current implementation uses HSV thresholds and averages to estimate a basic colour category. It is a heuristic and not a separately trained colour-classification model.

### Line-crossing detection

The application calculates the centre of each tracked vehicle:

```python
center_x = (x1 + x2) // 2
center_y = (y1 + y2) // 2
```

It compares the previous and current centre positions with the virtual counting line.

A crossing is detected when the centre moves from one side of the line to the other.

The application records the estimated direction:

- `up`
- `down`

### Database insertion

After a tracked vehicle crosses the counting line, the application calls:

```python
database.insert_detection(
    vehicle_id=vehicle_id,
    vehicle_type=vehicle_name,
    vehicle_color=vehicle_color,
    camera_name=CAMERA_NAME,
    confidence=confidence,
    direction=direction
)
```

The database stores the vehicle's analytics information and timestamp.

**Counting limitation:** Tracking IDs can be reset after an RTSP reconnection. The current implementation resets its in-memory tracking state on reconnect, so the same physical vehicle could potentially be counted again after a reconnection.

## 12. Flask Backend Execution

The Flask application is:

```text
backend/app.py
```

It initializes PostgreSQL, starts the detection thread and provides API endpoints.

Start Flask:

```powershell
cd D:\Vehicle_Analytics\backend

.\.venv\Scripts\Activate.ps1

python app.py
```

The backend runs at:

```text
http://127.0.0.1:5000
```

### Available API endpoints

| Endpoint | Purpose |
|---|---|
| `/` | Backend information |
| `/api/health` | Backend, database and detection health |
| `/api/metrics` | Vehicle metrics |
| `/api/dashboard` | Dashboard data and recent detections |
| `/api/detections` | Recent database records |
| `/api/cameras` | Camera status |
| `/video/live` | Annotated live MJPEG stream |
| `/video/annotated.mjpg` | Alternative annotated video endpoint |

Test in your browser:

```text
http://127.0.0.1:5000/
http://127.0.0.1:5000/api/health
http://127.0.0.1:5000/api/metrics
http://127.0.0.1:5000/api/dashboard
http://127.0.0.1:5000/api/detections
http://127.0.0.1:5000/video/live
```

## 13. React Frontend Installation

Open a new VS Code terminal:

```powershell
cd D:\Vehicle_Analytics\frontend
```

Install frontend packages:

```powershell
npm install
```

Create `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:5000
```

Start the React development server:

```powershell
npm run dev
```

Open the URL printed by Vite, normally:

```text
http://localhost:5173
```

### React dashboard functionality

The frontend displays:

- Total vehicles counted.
- Today's vehicle count.
- Active camera status.
- AI detection status.
- Annotated live video.
- Vehicle colour breakdown.
- Recent vehicle detection records.
- Searchable detection table.

The dashboard retrieves updated information from Flask at regular intervals.

## 14. Complete Application Execution Order

Run the services in four separate VS Code terminals.

### Terminal 1 – MediaMTX

```powershell
cd D:\Vehicle_Analytics\mt
.\mediamtx.exe mediamtx.yml
```

### Terminal 2 – FFmpeg

```powershell
ffmpeg -re -stream_loop -1 -i "D:\Vehicle_Analytics\videos\traffic.mp4" -an -vf "scale=640:-2" -c:v libx264 -preset ultrafast -tune zerolatency -profile:v baseline -level 3.0 -pix_fmt yuv420p -r 20 -g 20 -bf 0 -b:v 1200k -maxrate 1200k -bufsize 2400k -f rtsp -rtsp_transport tcp rtsp://127.0.0.1:8554/vehicle
```

### Terminal 3 – Flask and YOLOv8

```powershell
cd D:\Vehicle_Analytics\backend
.\.venv\Scripts\Activate.ps1
python app.py
```

### Terminal 4 – React

```powershell
cd D:\Vehicle_Analytics\frontend
npm run dev
```

### Browser

Open:

```text
http://localhost:5173
```

Keep all four terminals running during the demonstration.

## 15. Testing and Verification

### Verify RTSP publishing

Check the MediaMTX terminal for a publisher connected to the `vehicle` path.

### Verify AI detection

The Python terminal should show messages such as:

```text
YOLOv8 model loaded successfully.
Starting RTSP vehicle detection...
Connecting to RTSP camera...
RTSP camera connected.
```

When a tracked vehicle crosses the line, the terminal should show a message similar to:

```text
Saved vehicle 1: Car, White, down
```

The exact vehicle, colour, direction and ID depend on the input video.

### Verify PostgreSQL

Execute:

```sql
SELECT
    vehicle_id,
    vehicle_type,
    vehicle_color,
    camera_name,
    confidence,
    direction,
    detected_at
FROM detections
ORDER BY detected_at DESC
LIMIT 20;
```

### Verify React

Check that:

- The live video is visible.
- Bounding boxes and tracking labels are visible.
- Metrics are populated from the API.
- New database records appear in the recent detections table after refresh.

## 16. Troubleshooting

### Python command not recognized

Reinstall Python and enable the Add Python to PATH option, or use the full Python executable path.

### PostgreSQL password authentication failed

Check the following values in `backend/.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=vehicle_analytics
DB_USER=postgres
DB_PASSWORD=YOUR_ACTUAL_PASSWORD
```

Verify the PostgreSQL service:

```powershell
Get-Service *postgres*
```

### RTSP connection failed

1. Start MediaMTX first.
2. Start FFmpeg after MediaMTX.
3. Confirm the RTSP URL is correct.
4. Confirm port 8554 is not blocked.
5. Confirm the input video exists.

Test the port:

```powershell
Test-NetConnection localhost -Port 8554
```

### FFmpeg command not recognized

Install FFmpeg and add its `bin` folder to Windows PATH.

Verify:

```powershell
where.exe ffmpeg
ffmpeg -version
```

### YOLO model download issue

Check your internet connection the first time the model is loaded. Ultralytics may need to download the `yolov8n.pt` weights.

### Live video not displaying

Check:

1. MediaMTX is running.
2. FFmpeg is publishing.
3. OpenCV reports that the RTSP camera is connected.
4. Flask is running.
5. The browser can open:

```text
http://127.0.0.1:5000/video/live
```

### H.264 decoding errors

Check the original video file and re-encode it with the provided FFmpeg command. Reconnection logic can recover from temporary stream failures, but it cannot repair damaged source video.

### React cannot connect to Flask

Check the frontend `.env`:

```env
VITE_API_URL=http://127.0.0.1:5000
```

Restart Vite after changing environment variables. Also verify that Flask CORS is enabled.


## 17. Future Enhancements

- Support multiple RTSP cameras.
- Improve vehicle colour classification.
- Add a persistent tracking strategy across reconnects.
- Add date-based traffic analytics.
- Add vehicle type and direction charts.
- Add configurable counting lines.
- Add authentication and role-based access.
- Add Docker-based deployment.
- Explore NVIDIA DeepStream integration for compatible NVIDIA hardware.

## 18. Project Conclusion
Real-Time Vehicle Analytics Pipeline demonstrates the integration of real-time video streaming, computer vision, object detection, multi-object tracking, database management and web-based analytics.

The system processes an RTSP traffic stream, identifies vehicles, tracks their movement, counts line crossings, stores vehicle records in PostgreSQL and presents the results through a React dashboard.

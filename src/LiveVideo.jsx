
import React from "react";

const API =
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:5000";

export default function LiveVideo() {

    return (
        <section className="panel">
            <div className="video-heading">
                <div>
                    <h2>Live Camera</h2>
                    <p>YOLOv8 vehicle detection and tracking</p>
                </div>

                <span className="live-badge">
                    LIVE
                </span>
            </div>

            <div className="video-container">
                <img
                    src={`${API}/video/live`}
                    alt="VisionTrack live annotated camera"
                    className="live-video"
                />
            </div>

            <p className="video-description">
                Vehicle bounding boxes, tracking IDs,
                colours and counting line are displayed
                by the AI detector.
            </p>
        </section>
    );
}

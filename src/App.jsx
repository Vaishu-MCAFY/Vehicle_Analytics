
import React, { useEffect, useState } from "react";

import LiveVideo from "./LiveVideo";
import "./App.css";

const API =
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:5000";

export default function App() {

    const [dashboard, setDashboard] = useState({
        totalVehicles: 0,
        todayVehicles: 0,
        activeCameras: 0,
        aiDetection: "starting",
        cameraStatus: "disconnected",
        vehicleColourBreakdown: {},
        recentDetections: []
    });

    const [connection, setConnection] = useState(
        "Connecting..."
    );

    const [search, setSearch] = useState("");

    async function loadDashboard() {

        try {

            const response = await fetch(
                `${API}/api/dashboard`,
                { cache: "no-store" }
            );

            if (!response.ok) {
                throw new Error(
                    `Dashboard API error: ${response.status}`
                );
            }

            const data = await response.json();

            setDashboard({
                totalVehicles: data.totalVehicles ?? 0,
                todayVehicles: data.todayVehicles ?? 0,
                activeCameras: data.activeCameras ?? 0,
                aiDetection: data.aiDetection ?? "unknown",
                cameraStatus: data.cameraStatus ?? "disconnected",
                vehicleColourBreakdown:
                    data.vehicleColourBreakdown ?? {},
                recentDetections:
                    data.recentDetections ?? []
            });

            setConnection("Backend connected");

        } catch (error) {

            console.error(
                "Dashboard loading failed:",
                error
            );

            setConnection("Backend disconnected");
        }
    }

    useEffect(() => {

        loadDashboard();

        const timer = setInterval(
            loadDashboard,
            5000
        );

        return () => clearInterval(timer);

    }, []);

    const filteredDetections =
        dashboard.recentDetections.filter((item) => {

            const searchable = [
                item.vehicle_id,
                item.vehicle_type,
                item.vehicle_color,
                item.camera_name,
                item.direction
            ].join(" ").toLowerCase();

            return searchable.includes(
                search.toLowerCase()
            );
        });

    const colours = Object.entries(
        dashboard.vehicleColourBreakdown
    );

    return (
        <main className="dashboard">

            <header className="topbar">

                <div>
                    <h1>VisionTrack</h1>

                    <p>
                        Real-Time Vehicle Analytics
                    </p>
                </div>

                <span className={
                    connection === "Backend connected"
                        ? "connection online"
                        : "connection offline"
                }>
                    {connection}
                </span>

            </header>

            <section className="metrics">

                <article className="metric">
                    <span>Total Vehicles</span>
                    <strong>
                        {dashboard.totalVehicles}
                    </strong>
                </article>

                <article className="metric">
                    <span>Today's Vehicles</span>
                    <strong>
                        {dashboard.todayVehicles}
                    </strong>
                </article>

                <article className="metric">
                    <span>Active Cameras</span>
                    <strong>
                        {dashboard.activeCameras}
                    </strong>
                </article>

            </section>

            <section className="system-status">

                <div>
                    <span>AI Detection</span>
                    <strong>
                        {dashboard.aiDetection}
                    </strong>
                </div>

                <div>
                    <span>Camera Status</span>
                    <strong>
                        {dashboard.cameraStatus}
                    </strong>
                </div>

            </section>

            <LiveVideo />

            <section className="panel">

                <h2>Vehicle Colour Breakdown</h2>

                {colours.length === 0 ? (

                    <p className="empty">
                        No detections received yet.
                    </p>

                ) : (

                    <div className="color-list">

                        {colours.map(([color, count]) => (

                            <div
                                className="color-row"
                                key={color}
                            >
                                <span>{color}</span>

                                <strong>{count}</strong>
                            </div>

                        ))}

                    </div>

                )}

            </section>

            <section className="panel">

                <div className="table-heading">

                    <div>
                        <h2>Recent Detections</h2>

                        <p>
                            Latest PostgreSQL records
                        </p>
                    </div>

                    <input
                        type="text"
                        value={search}
                        onChange={(event) =>
                            setSearch(event.target.value)
                        }
                        placeholder="Search vehicles..."
                    />

                </div>

                <div className="table-wrap">

                    <table>

                        <thead>
                            <tr>
                                <th>Vehicle ID</th>
                                <th>Type</th>
                                <th>Colour</th>
                                <th>Camera</th>
                                <th>Confidence</th>
                                <th>Direction</th>
                                <th>Time</th>
                            </tr>
                        </thead>

                        <tbody>

                            {filteredDetections.map((item) => (

                                <tr key={item.id}>

                                    <td>
                                        {item.vehicle_id ?? item.id}
                                    </td>

                                    <td>
                                        {item.vehicle_type}
                                    </td>

                                    <td>
                                        {item.vehicle_color}
                                    </td>

                                    <td>
                                        {item.camera_name}
                                    </td>

                                    <td>
                                        {item.confidence == null
                                            ? "—"
                                            : `${(
                                                Number(item.confidence) * 100
                                            ).toFixed(1)}%`}
                                    </td>

                                    <td>
                                        {item.direction || "—"}
                                    </td>

                                    <td>
                                        {item.detected_at
                                            ? new Date(
                                                item.detected_at
                                            ).toLocaleString()
                                            : "—"}
                                    </td>

                                </tr>

                            ))}

                            {filteredDetections.length === 0 && (

                                <tr>
                                    <td colSpan="7">
                                        No detections found.
                                    </td>
                                </tr>

                            )}

                        </tbody>

                    </table>

                </div>

            </section>

        </main>
    );
}

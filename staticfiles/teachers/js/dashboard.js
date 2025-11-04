// ============================================================
// dashboard.js — Live Chart.js Integration for Teacher Dashboard
// ============================================================

document.addEventListener("DOMContentLoaded", function () {
    const API_URL = "/teachers/ajax/get-dashboard-data/";
    const REFRESH_INTERVAL = 10000; // 10 seconds
    let charts = {}; // store active Chart.js instances

    // Load Chart.js dynamically
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/chart.js";
    script.onload = initializeDashboard;
    document.head.appendChild(script);

    // ------------------------------------------------------------
    // 1️⃣ INITIALIZATION
    // ------------------------------------------------------------
    function initializeDashboard() {
        fetchAndRenderCharts();
        setInterval(fetchAndRenderCharts, REFRESH_INTERVAL);
    }

    // ------------------------------------------------------------
    // 2️⃣ FETCH + RENDER LOGIC
    // ------------------------------------------------------------
    function fetchAndRenderCharts() {
        fetch(API_URL)
            .then((response) => response.json())
            .then((data) => {
                // Clear old charts before re-rendering
                for (let key in charts) {
                    charts[key].destroy();
                }

                if (data.role === "homeroom") {
                    renderHomeroomCharts(data);
                } else if (data.role === "regular") {
                    renderRegularCharts(data);
                }
            })
            .catch((error) => console.error("Error fetching dashboard data:", error));
    }

    // ------------------------------------------------------------
    // 3️⃣ HOMEROOM TEACHER CHARTS
    // ------------------------------------------------------------
    function renderHomeroomCharts(data) {
        const container = document.getElementById("chartContainer");
        container.innerHTML = `
            <div class="row mt-4">
                <div class="col-md-4">
                    <canvas id="marksChart"></canvas>
                </div>
                <div class="col-md-4">
                    <canvas id="attendanceChart"></canvas>
                </div>
                <div class="col-md-4">
                    <canvas id="feeChart"></canvas>
                </div>
            </div>
        `;

        const marksCtx = document.getElementById("marksChart").getContext("2d");
        const attendanceCtx = document.getElementById("attendanceChart").getContext("2d");
        const feeCtx = document.getElementById("feeChart").getContext("2d");

        // Academic chart — subject averages
        const labels = data.academic.map((s) => s.assignment__subject__name);
        const averages = data.academic.map((s) => s.avg_score);

        charts.marksChart = new Chart(marksCtx, {
            type: "bar",
            data: {
                labels,
                datasets: [{
                    label: "Average Score",
                    data: averages,
                    backgroundColor: "#007bff"
                }]
            },
            options: {
                responsive: true,
                plugins: { title: { display: true, text: `Academic Overview — ${data.classroom}` } },
                scales: { y: { beginAtZero: true, max: 100 } }
            }
        });

        // Attendance chart
        const att = data.attendance;
        charts.attendanceChart = new Chart(attendanceCtx, {
            type: "doughnut",
            data: {
                labels: ["Present", "Absent", "Late"],
                datasets: [{
                    data: [att.present, att.absent, att.late],
                    backgroundColor: ["#28a745", "#dc3545", "#ffc107"]
                }]
            },
            options: { plugins: { title: { display: true, text: "Attendance Summary" } } }
        });

        // Fee chart
        const completion = data.fees.avg_completion;
        charts.feeChart = new Chart(feeCtx, {
            type: "pie",
            data: {
                labels: ["Completed", "Remaining"],
                datasets: [{
                    data: [completion, 100 - completion],
                    backgroundColor: ["#17a2b8", "#e9ecef"]
                }]
            },
            options: { plugins: { title: { display: true, text: "Average Fee Completion (%)" } } }
        });
    }

    // ------------------------------------------------------------
    // 4️⃣ REGULAR TEACHER CHARTS
    // ------------------------------------------------------------
    function renderRegularCharts(data) {
        const container = document.getElementById("chartContainer");
        container.innerHTML = "";

        data.academic.forEach((row, index) => {
            const div = document.createElement("div");
            div.classList.add("col-md-6", "mb-4");
            div.innerHTML = `
                <div class="card p-3 shadow-sm">
                    <h6 class="text-center text-primary">${row.classroom} — ${row.subject}</h6>
                    <canvas id="chart_${index}"></canvas>
                </div>
            `;
            container.appendChild(div);
            const ctx = div.querySelector("canvas").getContext("2d");

            charts[`chart_${index}`] = new Chart(ctx, {
                type: "bar",
                data: {
                    labels: ["Average", "Max", "Min"],
                    datasets: [{
                        label: "Scores",
                        data: [row.avg_score, row.max_score, row.min_score],
                        backgroundColor: ["#007bff", "#28a745", "#dc3545"]
                    }]
                },
                options: {
                    responsive: true,
                    scales: { y: { beginAtZero: true, max: 100 } }
                }
            });
        });
    }
});

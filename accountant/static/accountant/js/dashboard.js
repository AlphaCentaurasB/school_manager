// ============================================================
// dashboard.js — Accountant Live Dashboard (Charts + Table)
// ============================================================
document.addEventListener("DOMContentLoaded", function () {
  const API_URL = "/accountant/ajax/dashboard-data/";
  const REFRESH_INTERVAL = 10000;
  let monthlyChart, debtorChart, balanceChart, table;

  async function fetchData() {
    const res = await fetch(API_URL);
    const data = await res.json();
    updateSummary(data.summary);
    renderCharts(data);
    updateTable(data.students);
    document.getElementById("lastUpdated").textContent =
      "Last updated: " + new Date().toLocaleTimeString();
  }

  function updateSummary(s) {
    document.getElementById("totalCollected").textContent = "KSh " + s.total_collected.toLocaleString();
    document.getElementById("outstandingBalance").textContent = "KSh " + s.outstanding_balance.toLocaleString();
    document.getElementById("studentsCount").textContent = s.students_count;
    document.getElementById("paymentsCount").textContent = s.payments_count;
  }

  function renderCharts(data) {
    const ctx1 = document.getElementById("monthlyChart").getContext("2d");
    const ctx2 = document.getElementById("debtorChart").getContext("2d");
    const ctx3 = document.getElementById("balanceChart").getContext("2d");

    const months = data.monthly_payments.map(m => m.month);
    const amounts = data.monthly_payments.map(m => m.amount);

    if (monthlyChart) monthlyChart.destroy();
    monthlyChart = new Chart(ctx1, {
      type: "bar",
      data: { labels: months, datasets: [{ label: "Monthly Fees Collected", data: amounts, backgroundColor: "#007bff" }] },
      options: { responsive: true, scales: { y: { beginAtZero: true } } }
    });

    const debtors = data.top_debtors.map(d => d.name);
    const balances = data.top_debtors.map(d => d.balance);

    if (debtorChart) debtorChart.destroy();
    debtorChart = new Chart(ctx2, {
      type: "bar",
      data: { labels: debtors, datasets: [{ label: "Top Debtors", data: balances, backgroundColor: "#dc3545" }] },
      options: { indexAxis: "y", responsive: true }
    });

    const paid = data.summary.total_collected;
    const outstanding = data.summary.outstanding_balance;

    if (balanceChart) balanceChart.destroy();
    balanceChart = new Chart(ctx3, {
      type: "doughnut",
      data: { labels: ["Paid", "Outstanding"], datasets: [{ data: [paid, outstanding], backgroundColor: ["#28a745", "#ffc107"] }] },
      options: { responsive: true, plugins: { title: { display: true, text: "Overall Fee Distribution" } } }
    });
  }

  function updateTable(students) {
    if (table) table.destroy();
    table = $("#studentTable").DataTable({
      data: students,
      columns: [
        { data: "name" },
        { data: "paid", render: d => "KSh " + d.toLocaleString() },
        { data: "balance", render: d => "KSh " + d.toLocaleString() },
        { data: "payments" },
      ],
      destroy: true,
      paging: true,
      searching: true,
      order: [[1, "desc"]],
    });
  }

  fetchData();
  setInterval(fetchData, REFRESH_INTERVAL);
});

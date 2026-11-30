let charts = [];

function clearAllCharts() {
    charts.forEach(c => c.destroy());
    charts = [];
}

function renderCategoryChart(id, labels, values) {
    charts.push(new Chart(document.getElementById(id), {
        type: "doughnut",
        data: { 
            labels, 
            datasets: [{ 
                data: values,
                backgroundColor: [
                    "#FF6384",
                    "#36A2EB",
                    "#FFCE56",
                    "#4BC0C0",
                    "#9966FF",
                    "#FF9F40"
                ]
            }] 
        },
        options: {
            plugins: { legend: { position: 'bottom' } }
        }
    }));
}

function renderBudgetChart(id, spent, remaining) {
    charts.push(new Chart(document.getElementById(id), {
        type: "pie",
        data: {
            labels: ["Spent", "Remaining"],
            datasets: [{
                data: [spent, remaining],
                backgroundColor: ["#FF6384", "#36A2EB"]
            }]
        },
        options: {
            plugins: { legend: { position: 'bottom' } }
        }
    }));
}

function renderLineChart(id, labels, values) {
    charts.push(new Chart(document.getElementById(id), {
        type: "line",
        data: {
            labels,
            datasets: [{
                label: "Daily Spending",
                data: values,
                fill: true,
                backgroundColor: "rgba(54,162,235,0.2)",
                borderColor: "rgba(54,162,235,1)",
                tension: 0.2
            }]
        },
        options: {
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    }));
}

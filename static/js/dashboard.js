/**
 * PLACIFY - Student Dashboard Analytics with Chart.js
 */

document.addEventListener('DOMContentLoaded', () => {
  // 1. Placement Readiness Radar Chart
  const readinessChartEl = document.getElementById('readinessRadarChart');
  if (readinessChartEl && window.readinessData) {
    new Chart(readinessChartEl, {
      type: 'radar',
      data: {
        labels: ['Technical Skills', 'Aptitude Prep', 'HR Readiness', 'Resume Completion', 'Internship Engagement'],
        datasets: [{
          label: 'Your Current Score (%)',
          data: [
            window.readinessData.techPct || 0,
            window.readinessData.aptPct || 0,
            window.readinessData.hrPct || 0,
            window.readinessData.resumePct || 0,
            window.readinessData.internPct || 0
          ],
          backgroundColor: 'rgba(37, 99, 235, 0.2)',
          borderColor: '#2563eb',
          pointBackgroundColor: '#2563eb',
          pointBorderColor: '#fff',
          pointHoverBackgroundColor: '#fff',
          pointHoverBorderColor: '#2563eb',
          borderWidth: 2
        }, {
          label: 'Placement Benchmark (%)',
          data: [80, 75, 70, 90, 60],
          backgroundColor: 'rgba(148, 163, 184, 0.1)',
          borderColor: '#94a3b8',
          borderDash: [5, 5],
          pointRadius: 0,
          borderWidth: 1.5
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            angleLines: { color: '#e2e8f0' },
            grid: { color: '#e2e8f0' },
            pointLabels: {
              font: { size: 11, family: 'Plus Jakarta Sans', weight: '600' },
              color: '#475569'
            },
            suggestedMin: 0,
            suggestedMax: 100,
            ticks: { stepSize: 20, display: false }
          }
        },
        plugins: {
          legend: {
            position: 'bottom',
            labels: { font: { family: 'Plus Jakarta Sans', size: 11 }, boxWidth: 12 }
          }
        }
      }
    });
  }

  // 2. Application Breakdown Doughnut Chart
  const appStatusChartEl = document.getElementById('appStatusDoughnut');
  if (appStatusChartEl && window.appStatusData) {
    new Chart(appStatusChartEl, {
      type: 'doughnut',
      data: {
        labels: ['Pending', 'Shortlisted', 'Accepted', 'Rejected'],
        datasets: [{
          data: [
            window.appStatusData.pending || 0,
            window.appStatusData.shortlisted || 0,
            window.appStatusData.accepted || 0,
            window.appStatusData.rejected || 0
          ],
          backgroundColor: ['#f59e0b', '#8b5cf6', '#10b981', '#ef4444'],
          borderWidth: 0,
          hoverOffset: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'bottom',
            labels: { font: { family: 'Plus Jakarta Sans', size: 11 }, boxWidth: 10 }
          }
        },
        cutout: '72%'
      }
    });
  }
});

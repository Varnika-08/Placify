/**
 * PLACIFY - Admin Portal Analytics & Actions
 */

document.addEventListener('DOMContentLoaded', () => {
  // Admin Dashboard Chart
  const adminChartEl = document.getElementById('adminAppStatsChart');
  if (adminChartEl && window.adminStatsData) {
    new Chart(adminChartEl, {
      type: 'bar',
      data: {
        labels: ['Pending', 'Shortlisted', 'Accepted', 'Rejected'],
        datasets: [{
          label: 'Application Count',
          data: [
            window.adminStatsData.pending || 0,
            window.adminStatsData.shortlisted || 0,
            window.adminStatsData.accepted || 0,
            window.adminStatsData.rejected || 0
          ],
          backgroundColor: [
            'rgba(245, 158, 11, 0.85)',
            'rgba(139, 92, 246, 0.85)',
            'rgba(16, 185, 129, 0.85)',
            'rgba(239, 68, 68, 0.85)'
          ],
          borderRadius: 8,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: '#f1f5f9' },
            ticks: { stepSize: 1, color: '#64748b' }
          },
          x: {
            grid: { display: false },
            ticks: { color: '#475569', font: { weight: '600' } }
          }
        }
      }
    });
  }

  // Quick Action Buttons confirmation
  const reviewForms = document.querySelectorAll('.app-review-form');
  reviewForms.forEach(form => {
    form.addEventListener('submit', (e) => {
      const statusAction = form.querySelector('input[name="status"]').value;
      const confirmMsg = `Are you sure you want to mark this application as '${statusAction}'? The student will be notified.`;
      if (!confirm(confirmMsg)) {
        e.preventDefault();
      }
    });
  });
});

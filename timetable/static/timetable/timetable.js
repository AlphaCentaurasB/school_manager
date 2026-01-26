
/* ==============================================
   static/timetable/timetable.js (FULL)
   ============================================== */

// Optional JS for hover effects and enhancements

// Highlight row on hover
function enableTimetableHover() {
  const rows = document.querySelectorAll('.timetable-table tr');
  rows.forEach(r => {
    r.addEventListener('mouseenter', () => {
      r.style.backgroundColor = '#fafafa';
    });
    r.addEventListener('mouseleave', () => {
      r.style.backgroundColor = '';
    });
  });
}

document.addEventListener('DOMContentLoaded', enableTimetableHover);

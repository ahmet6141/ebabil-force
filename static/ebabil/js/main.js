/* EBABIL FORCE — Main JS */

document.addEventListener('DOMContentLoaded', function() {
    // Animate metric values with count-up effect
    document.querySelectorAll('.metric-value[data-target]').forEach(function(el) {
        const target = parseInt(el.dataset.target);
        const duration = 1500;
        const start = performance.now();

        function update(now) {
            const elapsed = now - start;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = Math.floor(eased * target);

            if (target > 999) {
                el.textContent = current.toLocaleString('tr-TR');
            } else {
                el.textContent = current;
            }

            if (progress < 1) {
                requestAnimationFrame(update);
            }
        }

        requestAnimationFrame(update);
    });

    // Table search/filter
    document.querySelectorAll('.search-input').forEach(function(input) {
        input.addEventListener('input', function() {
            const query = this.value.toLowerCase();
            const tableId = this.dataset.table;
            const table = document.getElementById(tableId);
            if (!table) return;

            table.querySelectorAll('tbody tr').forEach(function(row) {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(query) ? '' : 'none';
            });
        });
    });

    // Glossary tooltip smart positioning
    document.querySelectorAll('.glossary-term').forEach(function(el) {
        el.addEventListener('mouseenter', function() {
            var rect = el.getBoundingClientRect();
            if (rect.top < 180) {
                el.classList.add('tooltip-below');
            } else {
                el.classList.remove('tooltip-below');
            }
            if (rect.left < 180) {
                el.classList.add('tooltip-left');
                el.classList.remove('tooltip-right');
            } else if (window.innerWidth - rect.right < 180) {
                el.classList.add('tooltip-right');
                el.classList.remove('tooltip-left');
            } else {
                el.classList.remove('tooltip-left', 'tooltip-right');
            }
        });
    });

    // Filter buttons
    document.querySelectorAll('.filter-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
            const group = this.dataset.group;
            const tableId = this.dataset.table;
            const table = document.getElementById(tableId);
            if (!table) return;

            // Toggle active state
            this.parentElement.querySelectorAll('.filter-btn').forEach(function(b) {
                b.classList.remove('active');
            });
            this.classList.add('active');

            table.querySelectorAll('tbody tr').forEach(function(row) {
                if (group === 'all') {
                    row.style.display = '';
                } else {
                    row.style.display = row.dataset.group === group ? '' : 'none';
                }
            });
        });
    });
});

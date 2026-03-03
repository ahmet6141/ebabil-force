/* EBABIL FORCE — Progress Page JS */

document.addEventListener('DOMContentLoaded', function () {
    // Animate progress bars
    document.querySelectorAll('.progress-module-fill').forEach(function (bar) {
        var target = bar.dataset.width;
        setTimeout(function () {
            bar.style.width = target + '%';
        }, 100);
    });

    // Animate overall progress circle
    var circle = document.querySelector('.circle-fg');
    if (circle) {
        var pct = parseFloat(circle.dataset.pct) || 0;
        var circumference = 2 * Math.PI * 60; // r=60
        var offset = circumference - (pct / 100) * circumference;
        circle.style.strokeDasharray = circumference;
        circle.style.strokeDashoffset = circumference;
        setTimeout(function () {
            circle.style.strokeDashoffset = offset;
        }, 200);
    }

    // Expandable gap lists
    document.querySelectorAll('.gap-toggle').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var target = document.getElementById(this.dataset.target);
            if (target) {
                target.classList.toggle('visible');
                this.textContent = target.classList.contains('visible') ? 'Gizle' : 'Eksikler';
            }
        });
    });
});

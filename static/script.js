// Theme Management
const initTheme = () => {
    const savedTheme = localStorage.getItem('theme') || 'light';
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
    }
    
    // Add theme toggle button event listener if it exists
    const toggleBtn = document.getElementById('theme-toggle');
    if (toggleBtn) {
        toggleBtn.innerHTML = savedTheme === 'dark' ? '☀️ Mode' : '🌙 Mode';
        toggleBtn.addEventListener('click', () => {
            const isDark = document.body.classList.toggle('dark-theme');
            const newTheme = isDark ? 'dark' : 'light';
            localStorage.setItem('theme', newTheme);
            toggleBtn.innerHTML = isDark ? '☀️ Mode' : '🌙 Mode';
        });
    }
};

// Countdown Timer
const initCountdown = () => {
    const countdownEl = document.getElementById('countdown');
    if (!countdownEl) return;

    const targetDateStr = countdownEl.getAttribute('data-date'); // expected format: 'YYYY-MM-DD'
    if (!targetDateStr) return;

    const targetDate = new Date(targetDateStr + 'T07:00:00'); // start poll at 7 AM

    const updateTimer = () => {
        const now = new Date();
        const diff = targetDate - now;

        if (diff <= 0) {
            countdownEl.innerHTML = "<span class='timer-active'>🗳️ Voting is Live Now!</span>";
            clearInterval(timerInterval);
            return;
        }

        const days = Math.floor(diff / (1000 * 60 * 60 * 24));
        const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
        const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        const seconds = Math.floor((diff % (1000 * 60)) / 1000);

        countdownEl.innerHTML = `
            <div class="countdown-item"><span class="number">${days}</span><span class="label">Days</span></div>
            <div class="countdown-item"><span class="number">${hours}</span><span class="label">Hours</span></div>
            <div class="countdown-item"><span class="number">${minutes}</span><span class="label">Mins</span></div>
            <div class="countdown-item"><span class="number">${seconds}</span><span class="label">Secs</span></div>
        `;
    };

    updateTimer();
    const timerInterval = setInterval(updateTimer, 1000);
};

// Password Visibility Toggle
const initPasswordToggle = () => {
    const toggleButtons = document.querySelectorAll('.password-toggle');
    toggleButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.previousElementSibling;
            if (input.type === 'password') {
                input.type = 'text';
                btn.textContent = '🙈';
            } else {
                input.type = 'password';
                btn.textContent = '👁️';
            }
        });
    });
};

// Confirm Vote
const initVoteConfirmation = () => {
    const voteForm = document.querySelector('.vote-form');
    if (voteForm) {
        voteForm.addEventListener('submit', (e) => {
            const selected = document.querySelector('input[name="candidate_id"]:checked');
            if (!selected) {
                e.preventDefault();
                alert('Please select a candidate first.');
                return;
            }
            
            const candidateName = selected.closest('.candidate-card').querySelector('strong').textContent;
            const confirmCast = confirm(`Are you sure you want to cast your vote for "${candidateName}"? This action cannot be undone.`);
            if (!confirmCast) {
                e.preventDefault();
            }
        });
    }
};

// Auto close messages
const initAlerts = () => {
    const alerts = document.querySelectorAll('.alert-auto-close');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 600);
        }, 4000);
    });
};

// Boot setup
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initCountdown();
    initPasswordToggle();
    initVoteConfirmation();
    initAlerts();
});
const YOUTUBE_VIDEOS = {
    'pushups': 'IODxDxX7oi4',
    'squats': 'aclHkVaku9U',
    'plank': 'ASdvN_XEl_c',
    'lunges': 'QOVaHwm-Q6U',
    'jumping-jacks': 'c4DAnQ6DtF8',
    'burpees': 'dZgVxmf6jkA',
    'mountain-climbers': 'nmwgirgXLYM',
    'high-knees': 'D0jMfKBJJvE',
    'pull-ups': 'eGo4IYlbE5g',
    'deadlifts': 'op9kVnSso6Q',
    'bench-press': 'rT7DgCr-3pg',
    'barbell-squats': 'SW_C1A-rejs',
    'overhead-press': '_RlRDWO2jfg',
    'barbell-rows': 'FWJR5Ve8bnQ',
    'dumbbell-rows': 'roCP6wCXPqo',
    'bicep-curls': 'ykJmrZ5v0Oo',
    'jump-squats': 'A-cFYGvaXc4',
    'box-jumps': '52r_Ul5k03g',
    'dips': '2z8JmcrW-As',
    'running': 'brFHyOtTwH4',
    'walking': 'njeZ29umqVE',
    'bicycle-crunches': '9FGilxCbdz8'
};

function showError(id, message) {
    const el = document.getElementById(id);
    if (el) {
        el.textContent = message;
        el.style.display = 'block';
    }
}

function hideError(id) {
    const el = document.getElementById(id);
    if (el) {
        el.style.display = 'none';
    }
}

function showSuccess(id, message) {
    const el = document.getElementById(id);
    if (el) {
        el.textContent = message;
        el.style.display = 'block';
    }
}

async function handleRegister(e) {
    e.preventDefault();
    hideError('register-error');

    const name = document.getElementById('reg-name').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;
    const confirm = document.getElementById('reg-confirm').value;

    if (password !== confirm) {
        showError('register-error', 'Passwords do not match');
        return;
    }

    try {
        const res = await fetch('/api/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password })
        });
        const data = await res.json();
        if (res.ok) {
            window.location.href = data.redirect;
        } else {
            showError('register-error', data.error);
        }
    } catch (err) {
        showError('register-error', 'Network error. Please try again.');
    }
}

async function handleLogin(e) {
    e.preventDefault();
    hideError('login-error');

    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;

    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await res.json();
        if (res.ok) {
            window.location.href = data.redirect;
        } else {
            showError('login-error', data.error);
        }
    } catch (err) {
        showError('login-error', 'Network error. Please try again.');
    }
}

async function handleProfileSetup(e) {
    e.preventDefault();
    hideError('profile-error');

    const age = document.getElementById('profile-age').value;
    const gender = document.getElementById('profile-gender').value;
    const height = document.getElementById('profile-height').value;
    const weight = document.getElementById('profile-weight').value;
    const goal = document.getElementById('profile-goal').value;

    try {
        const res = await fetch('/api/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ age, gender, height, weight, goal })
        });
        const data = await res.json();
        if (res.ok) {
            window.location.href = data.redirect;
        } else {
            showError('profile-error', data.error);
        }
    } catch (err) {
        showError('profile-error', 'Network error. Please try again.');
    }
}

async function logout() {
    try {
        const res = await fetch('/api/logout', { method: 'POST' });
        const data = await res.json();
        window.location.href = data.redirect || '/login';
    } catch (err) {
        window.location.href = '/login';
    }
}

async function loadDashboard() {
    try {
        const res = await fetch('/api/user');
        if (!res.ok) {
            window.location.href = '/login';
            return;
        }
        const user = await res.json();

        document.getElementById('welcome-name').textContent = user.name;
        document.getElementById('nav-username').textContent = user.name;
        document.getElementById('profile-name-val').textContent = user.name;
        document.getElementById('profile-email-val').textContent = user.email;
        document.getElementById('profile-age-val').textContent = user.age + ' years';
        document.getElementById('profile-gender-val').textContent = user.gender;
        document.getElementById('profile-height-val').textContent = user.height + ' cm';
        document.getElementById('profile-weight-val').textContent = user.weight + ' kg';
        document.getElementById('profile-goal-val').textContent = user.goal;

        const goalBadge = document.getElementById('profile-goal-val');
        if (user.goal === 'Weight Loss') goalBadge.className = 'value badge badge-blue';
        else if (user.goal === 'Muscle Gain') goalBadge.className = 'value badge badge-purple';
        else goalBadge.className = 'value badge badge-green';
    } catch (err) {
        console.error('Failed to load user data');
    }
}

async function addWorkout() {
    const exercise = document.getElementById('workout-exercise').value;
    const reps = document.getElementById('workout-reps').value;

    if (!exercise || !reps) {
        showError('workout-error', 'Please select an exercise and enter reps');
        return;
    }

    try {
        const res = await fetch('/api/add-workout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ exercise, reps: parseInt(reps) })
        });
        const data = await res.json();
        if (res.ok) {
            showSuccess('workout-success', data.message);
            document.getElementById('workout-reps').value = '';
            hideError('workout-error');
            setTimeout(() => { document.getElementById('workout-success').style.display = 'none'; }, 3000);
        } else {
            showError('workout-error', data.error);
        }
    } catch (err) {
        showError('workout-error', 'Network error. Please try again.');
    }
}

async function viewWorkouts() {
    const container = document.getElementById('results-container');
    container.innerHTML = '<div class="loading">Loading workouts...</div>';
    container.classList.remove('hidden');

    try {
        const res = await fetch('/api/workouts');
        const workouts = await res.json();

        if (workouts.length === 0) {
            container.innerHTML = `
                <div class="card">
                    <h3>Workout History</h3>
                    <div class="empty-state">
                        <p>No workouts recorded yet. Start by adding a workout above!</p>
                    </div>
                </div>`;
            return;
        }

        let html = `
            <div class="card">
                <h3>Workout History (${workouts.length} total)</h3>
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Exercise</th>
                            <th>Reps</th>
                            <th>Date</th>
                        </tr>
                    </thead>
                    <tbody>`;

        workouts.forEach((w, i) => {
            html += `
                        <tr>
                            <td>${i + 1}</td>
                            <td>${w.exercise}</td>
                            <td>${w.reps}</td>
                            <td>${w.date}</td>
                        </tr>`;
        });

        html += `
                    </tbody>
                </table>
            </div>`;
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<div class="card"><p>Failed to load workouts.</p></div>';
    }
}

async function getRecommendation() {
    const container = document.getElementById('results-container');
    container.innerHTML = '<div class="loading">Generating AI workout recommendation...</div>';
    container.classList.remove('hidden');

    try {
        const res = await fetch('/api/recommend');
        const data = await res.json();

        let html = `
            <div class="card">
                <div class="plan-header">
                    <h3>AI Workout Recommendation</h3>
                    <div>
                        <span class="badge badge-blue">${data.goal}</span>
                        <span class="badge badge-green">${data.level}</span>
                        <span class="badge badge-purple">${data.total_workouts} workouts logged</span>
                    </div>
                </div>`;

        data.plan.forEach(exercise => {
            const videoId = YOUTUBE_VIDEOS[exercise.video] || '';
            html += `
                <div class="workout-plan-card">
                    <div>
                        <div class="exercise-name">${exercise.exercise}</div>
                        <div class="exercise-details">
                            <span>Duration: ${exercise.duration}</span>
                            <span>Sets: ${exercise.sets}</span>
                            <span>Reps: ${exercise.reps}</span>
                        </div>
                    </div>
                    ${videoId ? `<button class="video-btn" onclick="showVideo('${videoId}', '${exercise.exercise}')">Watch Demo</button>` : ''}
                </div>`;
        });

        html += '</div>';
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<div class="card"><p>Failed to get recommendation.</p></div>';
    }
}

async function getDietPlan() {
    const container = document.getElementById('results-container');
    container.innerHTML = '<div class="loading">Generating AI diet plan...</div>';
    container.classList.remove('hidden');

    try {
        const res = await fetch('/api/diet');
        const data = await res.json();
        const plan = data.plan;

        let html = `
            <div class="card">
                <h3>AI Diet Plan</h3>
                <p style="color: #94a3b8; margin-bottom: 16px;">${plan.description}</p>
                <span class="badge badge-blue" style="margin-bottom: 16px; display: inline-block;">${data.goal}</span>

                <div class="calories-display">
                    <div class="cal-value">${plan.daily_calories}</div>
                    <div class="cal-label">Recommended Daily Calories (BMR: ${data.bmr} kcal)</div>
                </div>

                <div class="macros-grid">
                    <div class="macro-item">
                        <div class="macro-value">${plan.protein_g}g</div>
                        <div class="macro-label">Protein</div>
                    </div>
                    <div class="macro-item">
                        <div class="macro-value">${plan.carbs_g}g</div>
                        <div class="macro-label">Carbs</div>
                    </div>
                    <div class="macro-item">
                        <div class="macro-value">${plan.fat_g}g</div>
                        <div class="macro-label">Fat</div>
                    </div>
                </div>`;

        plan.meals.forEach(meal => {
            html += `
                <div class="diet-card">
                    <h4>${meal.meal}</h4>
                    <ul>`;
            meal.options.forEach(opt => {
                html += `<li>${opt}</li>`;
            });
            html += `
                    </ul>
                </div>`;
        });

        html += '</div>';
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<div class="card"><p>Failed to get diet plan.</p></div>';
    }
}

function showVideo(videoId, exerciseName) {
    const container = document.getElementById('video-container');
    document.getElementById('video-title').textContent = exerciseName + ' - Demo Video';
    document.getElementById('video-iframe').src = `https://www.youtube.com/embed/${videoId}?autoplay=1`;
    container.classList.remove('hidden');
    container.scrollIntoView({ behavior: 'smooth' });
}

function closeVideo() {
    const container = document.getElementById('video-container');
    document.getElementById('video-iframe').src = '';
    container.classList.add('hidden');
}

function changeVideo() {
    const select = document.getElementById('video-exercise-select');
    const videoId = select.value;
    const exerciseName = select.options[select.selectedIndex].text;
    if (videoId) {
        showVideo(videoId, exerciseName);
    }
}

let timerInterval = null;
let timerSeconds = 30;
let timerRunning = false;

function updateTimerDisplay() {
    const mins = Math.floor(timerSeconds / 60);
    const secs = timerSeconds % 60;
    document.getElementById('timer-time').textContent =
        `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

function startTimer() {
    if (timerRunning) return;
    if (timerSeconds <= 0) return;

    timerRunning = true;
    document.getElementById('btn-start-timer').disabled = true;

    timerInterval = setInterval(() => {
        timerSeconds--;
        updateTimerDisplay();

        if (timerSeconds <= 0) {
            stopTimer();
            alert('Time is up! Great job!');
        }
    }, 1000);
}

function stopTimer() {
    timerRunning = false;
    document.getElementById('btn-start-timer').disabled = false;
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

function resetTimer() {
    stopTimer();
    timerSeconds = 30;
    updateTimerDisplay();
}

function setTimer(seconds) {
    stopTimer();
    timerSeconds = seconds;
    updateTimerDisplay();
}

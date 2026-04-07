import os
import sqlite3
import hashlib
import secrets
from datetime import datetime, date
from functools import wraps
from flask import Flask, request, jsonify, render_template, session, redirect, url_for

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', secrets.token_hex(32))

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fitness.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            height REAL,
            weight REAL,
            goal TEXT,
            profile_complete INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            exercise TEXT NOT NULL,
            reps INTEGER NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    ''')
    conn.commit()
    conn.close()


def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_password(stored_password, provided_password):
    salt, hashed = stored_password.split(':')
    return hashlib.sha256((salt + provided_password).encode()).hexdigest() == hashed


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.headers.get('Accept') == 'application/json' or request.path.startswith('/api/'):
                return jsonify({'error': 'Login required'}), 401
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard_page'))
    return redirect(url_for('login_page'))


@app.route('/register')
def register_page():
    return render_template('register.html')


@app.route('/login')
def login_page():
    return render_template('login.html')


@app.route('/profile-setup')
@login_required
def profile_setup_page():
    return render_template('profile_setup.html')


@app.route('/dashboard')
@login_required
def dashboard_page():
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    if user and not user['profile_complete']:
        return redirect(url_for('profile_setup_page'))
    return render_template('dashboard.html')


@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or not password:
        return jsonify({'error': 'Name, email and password are required'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    hashed_pw = hash_password(password)

    conn = get_db()
    try:
        conn.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
                     (name, email, hashed_pw))
        conn.commit()
        user = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
        session['user_id'] = user['id']
        session['user_name'] = name
        conn.close()
        return jsonify({'message': 'Registration successful', 'redirect': '/profile-setup'}), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Email already registered'}), 409


@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()

    if not user or not verify_password(user['password'], password):
        return jsonify({'error': 'Invalid email or password'}), 401

    session['user_id'] = user['id']
    session['user_name'] = user['name']

    if user['profile_complete']:
        return jsonify({'message': 'Login successful', 'redirect': '/dashboard'})
    else:
        return jsonify({'message': 'Login successful', 'redirect': '/profile-setup'})


@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'message': 'Logged out', 'redirect': '/login'})


@app.route('/api/profile', methods=['POST'])
@login_required
def api_profile_setup():
    data = request.get_json()
    age = data.get('age')
    gender = data.get('gender', '').strip()
    height = data.get('height')
    weight = data.get('weight')
    goal = data.get('goal', '').strip()

    if not all([age, gender, height, weight, goal]):
        return jsonify({'error': 'All fields are required'}), 400

    try:
        age = int(age)
        height = float(height)
        weight = float(weight)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid numeric values'}), 400

    if goal not in ['Weight Loss', 'Muscle Gain', 'Maintenance']:
        return jsonify({'error': 'Invalid fitness goal'}), 400

    conn = get_db()
    conn.execute('''UPDATE users SET age=?, gender=?, height=?, weight=?, goal=?, profile_complete=1
                    WHERE id=?''', (age, gender, height, weight, goal, session['user_id']))
    conn.commit()
    conn.close()

    return jsonify({'message': 'Profile updated', 'redirect': '/dashboard'})


@app.route('/api/user', methods=['GET'])
@login_required
def api_get_user():
    conn = get_db()
    user = conn.execute('SELECT id, name, email, age, gender, height, weight, goal FROM users WHERE id = ?',
                        (session['user_id'],)).fetchone()
    conn.close()
    if user:
        return jsonify(dict(user))
    return jsonify({'error': 'User not found'}), 404


@app.route('/api/add-workout', methods=['POST'])
@login_required
def api_add_workout():
    data = request.get_json()
    exercise = data.get('exercise', '').strip()
    reps = data.get('reps')

    if not exercise or not reps:
        return jsonify({'error': 'Exercise and reps are required'}), 400

    try:
        reps = int(reps)
    except (ValueError, TypeError):
        return jsonify({'error': 'Reps must be a number'}), 400

    today = date.today().isoformat()
    conn = get_db()
    conn.execute('INSERT INTO workouts (user_id, exercise, reps, date) VALUES (?, ?, ?, ?)',
                 (session['user_id'], exercise, reps, today))
    conn.commit()
    conn.close()
    return jsonify({'message': f'Workout "{exercise}" added successfully'}), 201


@app.route('/api/workouts', methods=['GET'])
@login_required
def api_get_workouts():
    conn = get_db()
    workouts = conn.execute(
        'SELECT id, exercise, reps, date FROM workouts WHERE user_id = ? ORDER BY date DESC, id DESC',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return jsonify([dict(w) for w in workouts])


@app.route('/api/recommend', methods=['GET'])
@login_required
def api_recommend():
    conn = get_db()
    user = conn.execute('SELECT goal FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    workout_count = conn.execute('SELECT COUNT(*) as cnt FROM workouts WHERE user_id = ?',
                                 (session['user_id'],)).fetchone()['cnt']
    conn.close()

    goal = user['goal'] if user else 'Maintenance'
    is_beginner = workout_count < 10

    recommendations = generate_workout_plan(goal, is_beginner)
    return jsonify({
        'goal': goal,
        'level': 'Beginner' if is_beginner else 'Active',
        'total_workouts': workout_count,
        'plan': recommendations
    })


@app.route('/api/diet', methods=['GET'])
@login_required
def api_diet():
    conn = get_db()
    user = conn.execute('SELECT goal, weight, height, age, gender FROM users WHERE id = ?',
                        (session['user_id'],)).fetchone()
    conn.close()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    goal = user['goal']
    weight = user['weight']
    height = user['height']
    age = user['age']
    gender = user['gender']

    if gender == 'Male':
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161

    diet_plan = generate_diet_plan(goal, bmr, weight)
    return jsonify({
        'goal': goal,
        'bmr': round(bmr),
        'plan': diet_plan
    })


def generate_workout_plan(goal, is_beginner):
    plans = {
        'Weight Loss': {
            'beginner': [
                {'exercise': 'Walking', 'duration': '30 min', 'sets': 1, 'reps': '-', 'video': 'walking'},
                {'exercise': 'Jumping Jacks', 'duration': '10 min', 'sets': 3, 'reps': '15', 'video': 'jumping-jacks'},
                {'exercise': 'Bodyweight Squats', 'duration': '10 min', 'sets': 3, 'reps': '12', 'video': 'squats'},
                {'exercise': 'Pushups (Knee)', 'duration': '10 min', 'sets': 3, 'reps': '8', 'video': 'pushups'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 3, 'reps': '20 sec', 'video': 'plank'},
                {'exercise': 'High Knees', 'duration': '10 min', 'sets': 3, 'reps': '20', 'video': 'high-knees'},
            ],
            'active': [
                {'exercise': 'Running', 'duration': '30 min', 'sets': 1, 'reps': '-', 'video': 'running'},
                {'exercise': 'Burpees', 'duration': '15 min', 'sets': 4, 'reps': '15', 'video': 'burpees'},
                {'exercise': 'Mountain Climbers', 'duration': '10 min', 'sets': 4, 'reps': '20', 'video': 'mountain-climbers'},
                {'exercise': 'Jump Squats', 'duration': '10 min', 'sets': 4, 'reps': '15', 'video': 'jump-squats'},
                {'exercise': 'Pushups', 'duration': '10 min', 'sets': 4, 'reps': '20', 'video': 'pushups'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 4, 'reps': '45 sec', 'video': 'plank'},
                {'exercise': 'Box Jumps', 'duration': '10 min', 'sets': 3, 'reps': '12', 'video': 'box-jumps'},
            ]
        },
        'Muscle Gain': {
            'beginner': [
                {'exercise': 'Pushups', 'duration': '10 min', 'sets': 3, 'reps': '10', 'video': 'pushups'},
                {'exercise': 'Bodyweight Squats', 'duration': '10 min', 'sets': 3, 'reps': '15', 'video': 'squats'},
                {'exercise': 'Dumbbell Rows', 'duration': '10 min', 'sets': 3, 'reps': '10', 'video': 'dumbbell-rows'},
                {'exercise': 'Lunges', 'duration': '10 min', 'sets': 3, 'reps': '10 each', 'video': 'lunges'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 3, 'reps': '30 sec', 'video': 'plank'},
                {'exercise': 'Bicep Curls', 'duration': '10 min', 'sets': 3, 'reps': '12', 'video': 'bicep-curls'},
            ],
            'active': [
                {'exercise': 'Bench Press', 'duration': '15 min', 'sets': 4, 'reps': '8', 'video': 'bench-press'},
                {'exercise': 'Deadlifts', 'duration': '15 min', 'sets': 4, 'reps': '6', 'video': 'deadlifts'},
                {'exercise': 'Barbell Squats', 'duration': '15 min', 'sets': 4, 'reps': '8', 'video': 'barbell-squats'},
                {'exercise': 'Pull-ups', 'duration': '10 min', 'sets': 4, 'reps': '8', 'video': 'pull-ups'},
                {'exercise': 'Overhead Press', 'duration': '10 min', 'sets': 4, 'reps': '8', 'video': 'overhead-press'},
                {'exercise': 'Barbell Rows', 'duration': '10 min', 'sets': 4, 'reps': '10', 'video': 'barbell-rows'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 4, 'reps': '60 sec', 'video': 'plank'},
            ]
        },
        'Maintenance': {
            'beginner': [
                {'exercise': 'Pushups', 'duration': '10 min', 'sets': 3, 'reps': '12', 'video': 'pushups'},
                {'exercise': 'Bodyweight Squats', 'duration': '10 min', 'sets': 3, 'reps': '15', 'video': 'squats'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 3, 'reps': '30 sec', 'video': 'plank'},
                {'exercise': 'Lunges', 'duration': '10 min', 'sets': 3, 'reps': '10 each', 'video': 'lunges'},
                {'exercise': 'Jumping Jacks', 'duration': '10 min', 'sets': 3, 'reps': '20', 'video': 'jumping-jacks'},
                {'exercise': 'Bicycle Crunches', 'duration': '10 min', 'sets': 3, 'reps': '15', 'video': 'bicycle-crunches'},
            ],
            'active': [
                {'exercise': 'Running', 'duration': '20 min', 'sets': 1, 'reps': '-', 'video': 'running'},
                {'exercise': 'Pushups', 'duration': '10 min', 'sets': 4, 'reps': '15', 'video': 'pushups'},
                {'exercise': 'Squats', 'duration': '10 min', 'sets': 4, 'reps': '15', 'video': 'squats'},
                {'exercise': 'Pull-ups', 'duration': '10 min', 'sets': 3, 'reps': '8', 'video': 'pull-ups'},
                {'exercise': 'Plank', 'duration': '5 min', 'sets': 3, 'reps': '45 sec', 'video': 'plank'},
                {'exercise': 'Lunges', 'duration': '10 min', 'sets': 4, 'reps': '12 each', 'video': 'lunges'},
                {'exercise': 'Dips', 'duration': '10 min', 'sets': 3, 'reps': '10', 'video': 'dips'},
            ]
        }
    }
    level = 'beginner' if is_beginner else 'active'
    return plans.get(goal, plans['Maintenance']).get(level, plans['Maintenance']['beginner'])


def generate_diet_plan(goal, bmr, weight):
    plans = {
        'Weight Loss': {
            'daily_calories': round(bmr * 1.2 - 500),
            'description': 'Low calorie diet focused on lean proteins and vegetables',
            'protein_g': round(weight * 1.6),
            'carbs_g': round(weight * 2),
            'fat_g': round(weight * 0.7),
            'meals': [
                {
                    'meal': 'Breakfast',
                    'options': [
                        'Oatmeal with berries and almonds (300 cal)',
                        'Greek yogurt with chia seeds and fruit (250 cal)',
                        'Egg white omelet with spinach and tomato (200 cal)'
                    ]
                },
                {
                    'meal': 'Lunch',
                    'options': [
                        'Grilled chicken salad with olive oil dressing (400 cal)',
                        'Turkey wrap with vegetables (350 cal)',
                        'Lentil soup with whole grain bread (380 cal)'
                    ]
                },
                {
                    'meal': 'Snack',
                    'options': [
                        'Apple with almond butter (200 cal)',
                        'Carrot sticks with hummus (150 cal)',
                        'Handful of mixed nuts (180 cal)'
                    ]
                },
                {
                    'meal': 'Dinner',
                    'options': [
                        'Grilled salmon with steamed broccoli (450 cal)',
                        'Baked chicken breast with roasted vegetables (400 cal)',
                        'Stir-fried tofu with mixed vegetables (350 cal)'
                    ]
                }
            ]
        },
        'Muscle Gain': {
            'daily_calories': round(bmr * 1.5 + 300),
            'description': 'High protein diet for muscle building and recovery',
            'protein_g': round(weight * 2.2),
            'carbs_g': round(weight * 4),
            'fat_g': round(weight * 1),
            'meals': [
                {
                    'meal': 'Breakfast',
                    'options': [
                        'Scrambled eggs with whole wheat toast and avocado (500 cal)',
                        'Protein pancakes with banana and honey (550 cal)',
                        'Oatmeal with protein powder, nuts and berries (480 cal)'
                    ]
                },
                {
                    'meal': 'Lunch',
                    'options': [
                        'Grilled chicken with brown rice and beans (650 cal)',
                        'Lean beef stir-fry with noodles (600 cal)',
                        'Tuna pasta with olive oil and vegetables (580 cal)'
                    ]
                },
                {
                    'meal': 'Pre-Workout Snack',
                    'options': [
                        'Banana with peanut butter (300 cal)',
                        'Protein shake with oats (350 cal)',
                        'Rice cakes with turkey slices (250 cal)'
                    ]
                },
                {
                    'meal': 'Post-Workout',
                    'options': [
                        'Protein shake with milk and banana (400 cal)',
                        'Chicken breast with sweet potato (450 cal)',
                        'Greek yogurt with granola and honey (380 cal)'
                    ]
                },
                {
                    'meal': 'Dinner',
                    'options': [
                        'Salmon with quinoa and asparagus (600 cal)',
                        'Lean steak with baked potato and salad (650 cal)',
                        'Chicken thighs with pasta and vegetables (580 cal)'
                    ]
                }
            ]
        },
        'Maintenance': {
            'daily_calories': round(bmr * 1.4),
            'description': 'Balanced diet to maintain current weight and fitness',
            'protein_g': round(weight * 1.8),
            'carbs_g': round(weight * 3),
            'fat_g': round(weight * 0.9),
            'meals': [
                {
                    'meal': 'Breakfast',
                    'options': [
                        'Whole grain cereal with milk and fruit (400 cal)',
                        'Avocado toast with poached eggs (420 cal)',
                        'Smoothie bowl with mixed berries and granola (380 cal)'
                    ]
                },
                {
                    'meal': 'Lunch',
                    'options': [
                        'Grilled chicken Caesar salad (500 cal)',
                        'Veggie wrap with hummus (450 cal)',
                        'Quinoa bowl with roasted vegetables (480 cal)'
                    ]
                },
                {
                    'meal': 'Snack',
                    'options': [
                        'Trail mix (200 cal)',
                        'Greek yogurt with honey (180 cal)',
                        'Whole grain crackers with cheese (220 cal)'
                    ]
                },
                {
                    'meal': 'Dinner',
                    'options': [
                        'Baked fish with rice and steamed vegetables (550 cal)',
                        'Pasta with lean meat sauce (520 cal)',
                        'Grilled chicken with sweet potato and salad (500 cal)'
                    ]
                }
            ]
        }
    }
    return plans.get(goal, plans['Maintenance'])


init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

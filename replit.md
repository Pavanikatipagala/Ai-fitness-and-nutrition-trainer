# Workspace

## Overview

AI-Based Fitness, Nutrition and Smart Workout Trainer System built with Python Flask, HTML/CSS/JavaScript, and SQLite.

## Stack

- **Backend**: Python 3.12 + Flask
- **Frontend**: HTML, CSS, JavaScript (vanilla)
- **Database**: SQLite
- **Authentication**: Session-based with hashed passwords

## FitTrainer AI App (`fitness-app/`)

The main application lives in `fitness-app/` and includes:

- `app.py` — Flask application with all API routes and AI logic
- `templates/` — HTML templates (register, login, profile_setup, dashboard)
- `static/` — CSS styles and JavaScript
- `tests/` — Unit tests for API endpoints
- `fitness.db` — SQLite database (auto-created on first run)

### Database Tables

- **users** — id, name, email, password (hashed), age, gender, height, weight, goal, profile_complete
- **workouts** — id, user_id (FK), exercise, reps, date

### API Routes

- `POST /api/register` — User registration
- `POST /api/login` — User login
- `POST /api/logout` — User logout
- `POST /api/profile` — Profile setup (age, gender, height, weight, goal)
- `GET /api/user` — Get current user data
- `POST /api/add-workout` — Log a workout
- `GET /api/workouts` — Get workout history
- `GET /api/recommend` — AI workout recommendation
- `GET /api/diet` — AI diet plan

### Features

- User registration and login with hashed passwords
- Profile setup with fitness goals
- Workout logging and history
- AI workout recommendations based on goal and activity level
- AI diet plans with calorie/macro calculations (BMR-based)
- YouTube exercise demo videos
- Countdown workout timer

## Key Commands

- `cd fitness-app && python app.py` — Run the application
- `cd fitness-app && python -m unittest tests.test_api -v` — Run unit tests

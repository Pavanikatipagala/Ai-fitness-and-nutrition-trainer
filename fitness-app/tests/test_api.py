import sys
import os
import unittest
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, get_db, init_db

class TestFitnessAPI(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        with app.app_context():
            init_db()
            conn = get_db()
            conn.execute("DELETE FROM workouts")
            conn.execute("DELETE FROM users")
            conn.commit()
            conn.close()

    def test_register_success(self):
        res = self.client.post('/api/register',
            data=json.dumps({'name': 'Test User', 'email': 'test@example.com', 'password': 'password123'}),
            content_type='application/json')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(data['message'], 'Registration successful')

    def test_register_duplicate_email(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Test User', 'email': 'dup@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/register',
            data=json.dumps({'name': 'Test User 2', 'email': 'dup@example.com', 'password': 'password456'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 409)

    def test_register_missing_fields(self):
        res = self.client.post('/api/register',
            data=json.dumps({'name': '', 'email': '', 'password': ''}),
            content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_register_short_password(self):
        res = self.client.post('/api/register',
            data=json.dumps({'name': 'User', 'email': 'short@example.com', 'password': '123'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_login_success(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Login Test', 'email': 'login@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/login',
            data=json.dumps({'email': 'login@example.com', 'password': 'password123'}),
            content_type='application/json')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['message'], 'Login successful')

    def test_login_invalid_password(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'User', 'email': 'bad@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/login',
            data=json.dumps({'email': 'bad@example.com', 'password': 'wrongpassword'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 401)

    def test_login_nonexistent_user(self):
        res = self.client.post('/api/login',
            data=json.dumps({'email': 'nobody@example.com', 'password': 'password123'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 401)

    def test_profile_setup(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Profile Test', 'email': 'profile@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/profile',
            data=json.dumps({'age': 25, 'gender': 'Male', 'height': 175, 'weight': 70, 'goal': 'Muscle Gain'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 200)

    def test_add_workout(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Workout Test', 'email': 'workout@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/add-workout',
            data=json.dumps({'exercise': 'Pushups', 'reps': 20}),
            content_type='application/json')
        self.assertEqual(res.status_code, 201)

    def test_get_workouts(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'W Test', 'email': 'w@example.com', 'password': 'password123'}),
            content_type='application/json')
        self.client.post('/api/add-workout',
            data=json.dumps({'exercise': 'Squats', 'reps': 15}),
            content_type='application/json')
        res = self.client.get('/api/workouts')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['exercise'], 'Squats')

    def test_recommend(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Rec Test', 'email': 'rec@example.com', 'password': 'password123'}),
            content_type='application/json')
        self.client.post('/api/profile',
            data=json.dumps({'age': 30, 'gender': 'Female', 'height': 165, 'weight': 60, 'goal': 'Weight Loss'}),
            content_type='application/json')
        res = self.client.get('/api/recommend')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertIn('plan', data)
        self.assertEqual(data['goal'], 'Weight Loss')
        self.assertEqual(data['level'], 'Beginner')

    def test_diet(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Diet Test', 'email': 'diet@example.com', 'password': 'password123'}),
            content_type='application/json')
        self.client.post('/api/profile',
            data=json.dumps({'age': 28, 'gender': 'Male', 'height': 180, 'weight': 80, 'goal': 'Muscle Gain'}),
            content_type='application/json')
        res = self.client.get('/api/diet')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertIn('plan', data)
        self.assertEqual(data['goal'], 'Muscle Gain')

    def test_unauthenticated_access(self):
        client = app.test_client()
        res = client.get('/api/workouts')
        self.assertEqual(res.status_code, 401)

    def test_logout(self):
        self.client.post('/api/register',
            data=json.dumps({'name': 'Logout', 'email': 'logout@example.com', 'password': 'password123'}),
            content_type='application/json')
        res = self.client.post('/api/logout')
        self.assertEqual(res.status_code, 200)
        res = self.client.get('/api/workouts')
        self.assertEqual(res.status_code, 401)


if __name__ == '__main__':
    unittest.main()

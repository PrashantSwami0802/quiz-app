import os
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True)
    age = db.Column(db.Integer)
    password_hash = db.Column(db.String(255))
    play_count = db.Column(db.Integer, default=0)
    average_score = db.Column(db.Float, default=0.0)
    intelligence_rating = db.Column(db.Float, default=0.0)

class QuizScore(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    level = db.Column(db.String(20))
    score = db.Column(db.Integer)
    total_questions = db.Column(db.Integer, default=15)
    percentage = db.Column(db.Float)

def init_db():
    with app.app_context():
        db.create_all()

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name', '').strip()
    age = data.get('age')
    password = data.get('password', '').strip()
    
    if not name or not age or not password:
        return {'error': 'Missing fields'}, 400
    
    if User.query.filter_by(name=name).first():
        return {'error': 'User exists'}, 409
    
    user = User(name=name, age=int(age))
    user.password_hash = generate_password_hash(password)
    db.session.add(user)
    db.session.commit()
    
    return {'user': {'id': user.id, 'name': user.name, 'age': user.age, 'play_count': 0, 'average_score': 0, 'intelligence_rating': 0}}, 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    name = data.get('name', '').strip()
    password = data.get('password', '').strip()
    
    user = User.query.filter_by(name=name).first()
    if not user or not check_password_hash(user.password_hash, password):
        return {'error': 'Invalid credentials'}, 401
    
    return {'user': {'id': user.id, 'name': user.name, 'age': user.age, 'play_count': user.play_count, 'average_score': user.average_score, 'intelligence_rating': user.intelligence_rating}}, 200

@app.route('/api/quiz/submit', methods=['POST'])
def submit_quiz():
    data = request.get_json()
    user_id = data.get('user_id')
    level = data.get('level')
    score = int(data.get('score'))
    total = int(data.get('total_questions', 15))
    percentage = (score / total) * 100
    
    user = User.query.get(user_id)
    if not user:
        return {'error': 'User not found'}, 404
    
    score_record = QuizScore(user_id=user_id, level=level, score=score, total_questions=total, percentage=percentage)
    db.session.add(score_record)
    
    user.play_count += 1
    scores = [s.score for s in QuizScore.query.filter_by(user_id=user_id).all()] + [score]
    user.average_score = sum(scores) / len(scores)
    
    avg = user.average_score
    if avg >= 80:
        rating = 9 + (avg - 80) / 2
    elif avg >= 60:
        rating = 7 + (avg - 60) / 3
    elif avg >= 40:
        rating = 5 + (avg - 40) / 4
    else:
        rating = (avg / 40) * 5
    user.intelligence_rating = min(10, max(0, rating))
    
    db.session.commit()
    
    return {'user': {'id': user.id, 'name': user.name, 'age': user.age, 'play_count': user.play_count, 'average_score': user.average_score, 'intelligence_rating': user.intelligence_rating}}, 201

@app.route('/api/questions', methods=['POST'])
def get_questions():
    data = request.get_json()
    age = int(data.get('age', 20))
    difficulty = data.get('difficulty', 'easy')
    
    from questions import get_questions_by_age
    questions = get_questions_by_age(age, difficulty)
    return {'questions': questions}

@app.route('/api/health', methods=['GET'])
def health():
    return {'status': 'ok'}

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8000, debug=True)
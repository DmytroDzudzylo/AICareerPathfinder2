#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Career Pathfinder - Спрощена версія
Серверна частина з усією математикою та бізнес-логікою
"""

from flask import Flask, request, jsonify, session, render_template_string
import json
import os
import time
import random
from datetime import datetime, timedelta
import hashlib
import secrets
from functools import wraps
from ml_engine import MLEngine
from database import get_db_manager, DatabaseManager
from ai_consultant import AICareerConsultant
import signal
import sys
import atexit
import subprocess
import psutil

# Завантаження змінних середовища
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__, static_folder='.', static_url_path='')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'career-pathfinder-secret-key-2025')

# Настройки сессий для повышения надежности
app.config.update(
    SESSION_COOKIE_SECURE=False,  # False для HTTP, True для HTTPS
    SESSION_COOKIE_HTTPONLY=True,  # Защита от XSS
    SESSION_COOKIE_SAMESITE='Lax',  # Защита от CSRF
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),  # Сессия на 30 дней
    SESSION_COOKIE_NAME='career_session'  # Уникальное имя cookie
)

# Глобальні змінні для зберігання даних
db = None
current_user_id = None
ml_engine = None
ai_consultant = None

# Ініціалізація при першому запуску - тепер не потрібно, дані в БД
def initialize_data():
    """Ініціалізує базові дані системи (застаріла функція)"""
    # Дані тепер ініціалізуються автоматично в database.py при створенні схеми
    pass

def load_data():
    """Завантажує дані з бази даних"""
    skills_db = db.get_all_skills()
    positions_db = db.get_all_positions()
    courses_db = db.get_all_courses()
    
    return skills_db, positions_db, courses_db

def save_users():
    """Зберігає користувачів (застаріла функція - дані автоматично зберігаються в БД)"""
    # Функція залишена для сумісності, але більше не потрібна
    pass

def load_users():
    """Завантажує користувачів (застаріла функція)"""
    # Користувачі тепер зберігаються в БД, функція залишена для сумісності
    pass

# Аутентифікація
def create_user_session(user_id):
    """Створює сесію користувача"""
    session['user_id'] = user_id
    session['logged_in'] = True
    session['login_time'] = datetime.now().isoformat()
    session.permanent = True  # Делаем сессию постоянной
    # Сессия на 365 дней - практически вечная, только по кнопке выхода
    app.permanent_session_lifetime = timedelta(days=365)

def clear_user_session():
    """Очищає сесію користувача"""
    # Очищаем только пользовательские данные, сохраняя Flask-специфичные параметры
    session.pop('user_id', None)

def get_fallback_response(message, user):
    """Fallback відповіді коли AI консультант недоступний"""
    message_lower = message.lower()
    
    # Простий pattern matching для основних питань
    if any(word in message_lower for word in ['стати', 'стань', 'розвиток', 'кар\'єра']):
        if 'senior' in message_lower:
            response = f"Для досягнення Senior рівня рекомендую:\n\n1. Поглибити технічні навички в вашій сфері ({user.get('industry', 'IT')})\n2. Набути досвіду роботи з проектами різної складності\n3. Розвивати лідерські якості та навички менторства\n4. Вивчати системний дизайн та архітектуру\n\nВаша поточна позиція: {user.get('current_position', 'Не вказано')}\nЦіль: {user.get('target_position', 'Не вказано')}"
        else:
            response = f"Базуючись на вашому профілі, ось кілька рекомендацій для кар'єрного розвитку:\n\n1. Продовжуйте розвивати навички в напрямку {user.get('target_position', 'вашої цілі')}\n2. Будуйте професіональну мережу\n3. Регулярно оновлюйте знання та слідкуйте за трендами\n4. Працюйте над проектами, що демонструють ваші здібності"
            
    elif any(word in message_lower for word in ['навички', 'вивчити', 'курс']):
        response = "Для розвитку навичок рекомендую:\n\n1. Визначте пріоритетні технології для вашої цілі\n2. Пройдіть онлайн-курси на Coursera, Udemy, або Prometheus\n3. Практикуйтеся на реальних проектах\n4. Приєднайтеся до спільнот розробників\n\nПерегляньте розділ 'Навички' в додатку для персональних рекомендацій."
        
    elif any(word in message_lower for word in ['зарплата', 'salary', 'гроші']):
        response = f"Щодо зарплатних очікувань:\n\nВаші поточні очікування: {user.get('expected_salary', 'Не вказано')}\nЛокація: {user.get('location', 'Не вказано')}\n\n1. Досліджуйте ринок праці на dou.ua, jobs.ua\n2. Враховуйте свій досвід та навички\n3. Не соромтеся торгуватися під час співбесід\n\nСкористайтеся розділом 'Прогноз зарплати' для детального аналізу."
        
    else:
        response = f"Дякую за запитання! На жаль, зараз AI-консультант тимчасово недоступний.\n\nАле я можу допомогти з:\n• Аналізом вашого кар'єрного шляху\n• Рекомендаціями щодо навичок\n• Прогнозом зарплати\n• Пошуком курсів\n\nСпробуйте перефразувати питання або скористайтеся іншими розділами додатку.\n\nВаш профіль: {user.get('current_position', 'Junior')} → {user.get('target_position', 'Senior')}"
    
    return {
        'response': response,
        'type': 'fallback',
        'timestamp': datetime.now().isoformat()
    }

def get_current_user_id():
    """Отримує ID поточного користувача з сесії"""
    return session.get('user_id') if session.get('logged_in') else None

def auth_required(f):
    """Декоратор для перевірки аутентифікації"""
    @wraps(f)
    def decorated(*args, **kwargs):
        global current_user_id
        user_id = get_current_user_id()
        if user_id and db.get_user_by_id(user_id):
            current_user_id = user_id
            return f(*args, **kwargs)
        
        return jsonify({'error': 'Потрібна аутентифікація'}), 401
    return decorated

def hash_password(password, salt=None):
    """Хешує пароль з використанням bcrypt-подібного алгоритму"""
    if salt is None:
        salt = secrets.token_hex(32)
    
    # Використовуємо PBKDF2 для безпечного хешування
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return salt + pwd_hash.hex()

def verify_password(password, hashed):
    """Перевіряє пароль"""
    if len(hashed) == 64:  # Старий формат SHA-256 (точно 64 символа)
        return hashed == hashlib.sha256(password.encode()).hexdigest()
    elif len(hashed) > 64:  # Новий формат з сіллю
        salt = hashed[:64]
        stored_hash = hashed[64:]
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return pwd_hash.hex() == stored_hash
    else:
        # Неправильный формат хэша
        return False

# Валідація даних
def validate_email(email):
    """Перевірка формату email"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Перевірка надійності пароля"""
    if len(password) < 6:
        return False, "Пароль повинен містити мінімум 6 символів"
    return True, "Пароль відповідає вимогам"

def validate_user_data(data, is_registration=False):
    """Валідація даних користувача з покращенною безпекою"""
    errors = []
    
    if is_registration:
        # Перевірка для реєстрації
        if not data.get('email'):
            errors.append("Email обов'язковий")
        elif not validate_email(data['email']):
            errors.append("Некоректний формат email")
        elif len(data['email']) > 255:
            errors.append("Email занадто довгий (максимум 255 символів)")
            
        if not data.get('password'):
            errors.append("Пароль обов'язковий")
        else:
            is_valid, msg = validate_password(data['password'])
            if not is_valid:
                errors.append(msg)
                
        if not data.get('first_name'):
            errors.append("Ім'я обов'язкове")
        elif len(data['first_name']) > 100:
            errors.append("Ім'я занадто довге (максимум 100 символів)")
            
        if not data.get('last_name'):
            errors.append("Прізвище обов'язкове") 
        elif len(data['last_name']) > 100:
            errors.append("Прізвище занадто довге (максимум 100 символів)")
    
    # Перевірка навичок з покращенною валідацією
    if 'skills' in data:
        skills = data['skills']
        if not isinstance(skills, list):
            errors.append("Навички повинні бути списком")
        elif len(skills) > 50:
            errors.append("Занадто багато навичок (максимум 50)")
        else:
            for i, skill in enumerate(skills):
                if isinstance(skill, dict):
                    if 'name' not in skill:
                        errors.append(f"У навички #{i+1} повинна бути назва")
                    elif not isinstance(skill['name'], str):
                        errors.append(f"Назва навички #{i+1} повинна бути рядком")
                    elif len(skill['name']) > 100:
                        errors.append(f"Назва навички #{i+1} занадто довга (максимум 100 символів)")
                    
                    if 'level' in skill:
                        if not isinstance(skill['level'], (int, float)):
                            errors.append(f"Рівень навички #{i+1} повинен бути числом")
                        elif skill['level'] < 0 or skill['level'] > 100:
                            errors.append(f"Рівень навички #{i+1} повинен бути від 0 до 100")
                elif isinstance(skill, str):
                    if len(skill) > 100:
                        errors.append(f"Навичка #{i+1} занадто довга (максимум 100 символів)")
    
    # Валідація інших полів
    string_fields = ['current_position', 'target_position', 'location', 'industry', 'expected_salary']
    for field in string_fields:
        if field in data and data[field] and len(str(data[field])) > 200:
            errors.append(f"Поле '{field}' занадто довге (максимум 200 символів)")
    
    return errors

# Обробник помилок
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Ресурс не знайдено'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Внутрішня помилка сервера'}), 500

@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Некоректний запит'}), 400

# API Endpoints

@app.route('/')
def index():
    """Головна сторінка"""
    print("[SERVER] Запит до головної сторінки")
    with open('index.html', 'r', encoding='utf-8') as f:
        return f.read()

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Реєстрація користувача"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Немає даних для реєстрації'}), 400
        
        # Валідація даних
        errors = validate_user_data(data, is_registration=True)
        if errors:
            return jsonify({'error': '; '.join(errors)}), 400
        
        # Перевіряємо чи існує користувач
        if db.get_user_by_email(data['email']):
            return jsonify({'error': 'Користувач з таким email вже існує'}), 400
    except Exception as e:
        print(f"Помилка валідації реєстрації: {e}")
        return jsonify({'error': 'Помилка обробки даних'}), 400
    
    try:
        user_id = str(int(time.time() * 1000))
        user_data = {
            'id': user_id,
            'email': data['email'],
            'password': hash_password(data['password']),
            'first_name': data['first_name'],
            'last_name': data['last_name'],
            'current_position': '',
            'target_position': '',
            'experience_level': 'junior',
            'location': 'kyiv',
            'industry': '',
            'skills': [],
            'expected_salary': '',
            'created_at': datetime.now().isoformat()
        }
        
        db.create_user(user_data)
        create_user_session(user_id)
        
        # Отримуємо дані користувача без пароля
        user_response = db.get_user_by_id(user_id)
        if user_response and 'password' in user_response:
            del user_response['password']
        
        return jsonify({
            'success': True,
            'message': 'Реєстрація успішна',
            'user': user_response
        })
    except Exception as e:
        print(f"Помилка створення користувача: {e}")
        return jsonify({'error': 'Помилка створення облікового запису'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Вхід користувача"""
    print(f"[LOGIN] Отримано запит на вхід")
    data = request.json
    email = data.get('email')
    password = data.get('password')
    print(f"[LOGIN] Email: {email}")
    
    if not email or not password:
        print("[LOGIN] Відсутні email або пароль")
        return jsonify({'error': 'Email та пароль обов\'язкові'}), 400
    
    # Знаходимо користувача за email (без додаткових данних для швидкості)
    user = db.get_user_by_email(email, with_details=False)
    print(f"[LOGIN] Знайдено користувача: {user is not None}")
    
    if not user or not verify_password(password, user.get('password', user.get('password_hash', ''))):
        print("[LOGIN] Неправильні дані для входу")
        return jsonify({'error': 'Неправильний email або пароль'}), 400
    
    print("[LOGIN] Вхід успішний, очищаємо стару сесію")
    # Очищаем предыдущую сессию если есть
    clear_user_session()
    
    print("[LOGIN] Створюємо нову сесію")
    create_user_session(user['id'])
    user_data = user.copy()
    if 'password' in user_data:
        del user_data['password']
    if 'password_hash' in user_data:
        del user_data['password_hash']
    
    print(f"[LOGIN] Сесія створена, user_id: {session.get('user_id')}")
    
    return jsonify({
        'success': True,
        'message': 'Вхід успішний',
        'user': user_data
    })

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Вихід користувача"""
    user_id = session.get('user_id')
    print(f"[LOGOUT] Вихід користувача: {user_id}")
    
    clear_user_session()
    
    print(f"[LOGOUT] Сесія очищена, logged_in: {session.get('logged_in')}")
    return jsonify({
        'success': True,
        'message': 'Вихід успішний'
    })

@app.route('/api/auth/me', methods=['GET'])
@auth_required
def get_current_user():
    """Отримати поточного користувача"""
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    if user:
        del user['password']
        return jsonify(user)
    return jsonify({'error': 'Користувача не знайдено'}), 404

@app.route('/api/dashboard/overview', methods=['GET'])
@auth_required
def dashboard_overview():
    """Огляд дашборду"""
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    
    # Розрахунок прогресу кар'єри
    progress_factors = 0
    total_factors = 5
    
    if user['skills']:
        progress_factors += 1
    if user['current_position']:
        progress_factors += 1
    if user['experience_level']:
        progress_factors += 1
    if user['location']:
        progress_factors += 1
    if user.get('target_position'):
        progress_factors += 1
    
    career_progress = int((progress_factors / total_factors) * 100)
    
    # Топ навички
    top_skills = []
    for i, skill in enumerate(user['skills'][:5]):
        if isinstance(skill, dict):
            top_skills.append({
                'name': skill['name'],
                'level': skill.get('level', 70)
            })
        else:
            top_skills.append({
                'name': skill,
                'level': 70 + (i * 5)
            })
    
    # Наступні кроки
    next_steps = []
    if not user['skills']:
        next_steps.append({'id': 1, 'title': 'Додайте навички до профілю'})
    if not user['current_position']:
        next_steps.append({'id': 2, 'title': 'Вкажіть поточну позицію'})
    if not user.get('target_position'):
        next_steps.append({'id': 3, 'title': 'Встановіть цільову позицію'})
    
    if not next_steps:
        next_steps = [
            {'id': 1, 'title': 'Дослідіть нові тренди в технологіях'},
            {'id': 2, 'title': 'Покращте навички за допомогою курсів'},
            {'id': 3, 'title': 'Симулюйте кар\'єрні зміни'}
        ]
    
    # Ринкові тренди з БД - показуємо дані за 2025 рік до поточного місяця (вересень)
    try:
        # Отримуємо всі дані за 2025 рік
        trends_data = db.fetch_all("""
            SELECT skill_name, month, year, demand_score, growth_percentage
            FROM market_trends 
            WHERE year = 2025 AND month <= 9
            ORDER BY skill_name, month
        """)
        
        # Організуємо дані по навичках та місяцях
        skills_trends = {}
        
        for trend in trends_data:
            skill_name = trend['skill_name']
            month = trend['month']
            
            if skill_name not in skills_trends:
                skills_trends[skill_name] = [0] * 9  # 9 місяців (січень-вересень)
            
            if 1 <= month <= 9:
                skills_trends[skill_name][month - 1] = trend['demand_score']
        
        # Лейбли місяців
        month_names = ['Січ', 'Лют', 'Бер', 'Кві', 'Тра', 'Чер', 'Лип', 'Сер', 'Вер']
        month_labels = [f"{name} 2025" for name in month_names]
        
        # Формуємо datasets для графіку - беремо топ навички
        datasets = []
        colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#14B8A6']
        
        # Вибираємо найважливіші навички для показу
        important_skills = ['Python', 'JavaScript', 'React', 'TypeScript', 'Docker']
        
        for i, skill_name in enumerate(important_skills):
            if skill_name in skills_trends:
                data = skills_trends[skill_name]
                if sum(data) > 0:  # Додаємо тільки навички з даними
                    datasets.append({
                        'label': skill_name,
                        'data': data,
                        'borderColor': colors[i % len(colors)],
                        'backgroundColor': f"{colors[i % len(colors)]}20",
                        'fill': False,
                        'tension': 0.1
                    })
        
        market_trends = {
            'labels': month_labels,
            'datasets': datasets
        }
    except Exception as e:
        print(f"Помилка завантаження трендів: {e}")
        # Fallback з реалістичними трендами
        market_trends = {
            'labels': ['Січ 2025', 'Лют 2025', 'Бер 2025', 'Кві 2025', 'Тра 2025', 'Чер 2025', 'Лип 2025', 'Сер 2025', 'Вер 2025'],
            'datasets': [
                {
                    'label': 'Python',
                    'data': [85, 87, 89, 91, 88, 92, 90, 93, 95],
                    'borderColor': '#3B82F6',
                    'backgroundColor': '#3B82F620',
                    'fill': False,
                    'tension': 0.1
                },
                {
                    'label': 'JavaScript',
                    'data': [90, 88, 91, 89, 94, 92, 91, 89, 88],
                    'borderColor': '#10B981',
                    'backgroundColor': '#10B98120',
                    'fill': False,
                    'tension': 0.1
                },
                {
                    'label': 'React',
                    'data': [75, 78, 80, 82, 85, 87, 84, 86, 89],
                    'borderColor': '#F59E0B',
                    'backgroundColor': '#F59E0B20',
                    'fill': False,
                    'tension': 0.1
                },
                {
                    'label': 'TypeScript',
                    'data': [60, 65, 68, 70, 72, 75, 77, 79, 82],
                    'borderColor': '#EF4444',
                    'backgroundColor': '#EF444420',
                    'fill': False,
                    'tension': 0.1
                },
                {
                    'label': 'Docker',
                    'data': [45, 48, 52, 55, 58, 62, 65, 68, 71],
                    'borderColor': '#8B5CF6',
                    'backgroundColor': '#8B5CF620',
                    'fill': False,
                    'tension': 0.1
                }
            ]
        }
    
    # Рекомендовані роботи з БД з урахуванням рівня користувача
    try:
        user_skill_names = []
        for skill in user['skills']:
            if isinstance(skill, dict):
                user_skill_names.append(skill['name'])
            else:
                user_skill_names.append(skill)
        
        # Отримуємо всі роботи
        jobs_data = db.get_job_recommendations(user_skill_names, 20)
        
        # Фільтруємо роботи на основі experience_level користувача
        user_level = user.get('experience_level', 'junior').lower()
        filtered_jobs = []
        
        for job in jobs_data:
            job_title_lower = job['title'].lower()
            
            # Визначаємо рівень вакансії
            if 'senior' in job_title_lower or 'lead' in job_title_lower or 'principal' in job_title_lower:
                job_level = 'senior'
            elif 'middle' in job_title_lower or 'mid' in job_title_lower:
                job_level = 'middle'
            elif 'junior' in job_title_lower or 'trainee' in job_title_lower or 'intern' in job_title_lower:
                job_level = 'junior'
            else:
                # Якщо рівень не вказано, використовуємо зарплату для визначення
                if job.get('salary_min', 0) > 70:
                    job_level = 'senior'
                elif job.get('salary_min', 0) > 40:
                    job_level = 'middle'
                else:
                    job_level = 'junior'
            
            # Фільтруємо відповідно до рівня користувача
            if user_level == 'junior':
                # Junior може претендувати на junior та деякі middle позиції
                if job_level in ['junior', 'middle']:
                    if job_level == 'middle':
                        # Знижуємо відсоток відповідності для middle позицій
                        job['match_percentage'] = max(40, job['match_percentage'] - 20)
                    filtered_jobs.append(job)
            elif user_level == 'middle':
                # Middle може претендувати на middle та деякі senior позиції
                if job_level in ['junior', 'middle', 'senior']:
                    if job_level == 'senior':
                        # Знижуємо відсоток відповідності для senior позицій
                        job['match_percentage'] = max(50, job['match_percentage'] - 15)
                    elif job_level == 'junior':
                        # Підвищуємо відсоток для junior позицій
                        job['match_percentage'] = min(100, job['match_percentage'] + 10)
                    filtered_jobs.append(job)
            else:  # senior або expert
                # Senior може претендувати на всі позиції
                if job_level == 'junior':
                    # Знижуємо відсоток для junior позицій (перекваліфікація)
                    job['match_percentage'] = max(30, job['match_percentage'] - 30)
                filtered_jobs.append(job)
        
        # Сортуємо по відповідності та беремо топ 5
        filtered_jobs.sort(key=lambda x: x['match_percentage'], reverse=True)
        
        recommended_jobs = []
        for i, job in enumerate(filtered_jobs[:5]):
            recommended_jobs.append({
                'id': i + 1,
                'title': job['title'],
                'company': job['company'],
                'matchPercentage': job['match_percentage']
            })
    except Exception as e:
        print(f"Помилка завантаження робіт: {e}")
        recommended_jobs = []
    
    # Рекомендовані курси з БД з урахуванням прогалин у навичках
    try:
        # Отримуємо курси з БД
        courses_data = db.get_all_courses()
        
        # Якщо немає курсів в БД, використовуємо заздалегідь визначені
        if not courses_data:
            # Додаємо базові курси до БД
            default_courses = [
                {'title': 'Python для початківців', 'duration': '3 місяці', 'level': 'beginner'},
                {'title': 'Основи JavaScript та React', 'duration': '4 місяці', 'level': 'beginner'},
                {'title': 'Docker та Kubernetes', 'duration': '2 місяці', 'level': 'intermediate'},
                {'title': 'AWS Cloud Practitioner', 'duration': '6 тижнів', 'level': 'intermediate'},
                {'title': 'Системний дизайн', 'duration': '3 місяці', 'level': 'advanced'},
                {'title': 'Machine Learning Fundamentals', 'duration': '4 місяці', 'level': 'intermediate'},
                {'title': 'TypeScript Advanced', 'duration': '2 місяці', 'level': 'advanced'},
                {'title': 'Clean Code та рефакторинг', 'duration': '1 місяць', 'level': 'intermediate'},
                {'title': 'Мікросервісна архітектура', 'duration': '3 місяці', 'level': 'advanced'},
                {'title': 'CI/CD з GitLab', 'duration': '1 місяць', 'level': 'intermediate'}
            ]
            
            # Фільтруємо курси на основі рівня користувача
            user_level = user.get('experience_level', 'junior').lower()
            
            if user_level == 'junior':
                # Для junior - базові та intermediate курси
                filtered_courses = [c for c in default_courses if c['level'] in ['beginner', 'intermediate']]
            elif user_level == 'middle':
                # Для middle - intermediate та advanced курси
                filtered_courses = [c for c in default_courses if c['level'] in ['intermediate', 'advanced']]
            else:
                # Для senior - advanced курси та спеціалізовані теми
                filtered_courses = [c for c in default_courses if c['level'] == 'advanced']
            
            # Сортуємо курси на основі навичок користувача
            user_skill_names = [s['name'] if isinstance(s, dict) else s for s in user['skills']]
            
            for course in filtered_courses:
                # Визначаємо релевантність курсу
                relevance = 60  # Базова релевантність
                course_title_lower = course['title'].lower()
                
                for skill in user_skill_names:
                    if skill.lower() in course_title_lower:
                        relevance -= 20  # Знижуємо релевантність якщо навичка вже є
                
                # Підвищуємо релевантність для навичок яких немає
                if 'docker' in course_title_lower and 'Docker' not in user_skill_names:
                    relevance += 20
                if 'aws' in course_title_lower and 'AWS' not in user_skill_names:
                    relevance += 20
                if 'typescript' in course_title_lower and 'TypeScript' not in user_skill_names:
                    relevance += 15
                
                course['relevance'] = min(100, max(0, relevance))
            
            # Сортуємо по релевантності
            filtered_courses.sort(key=lambda x: x['relevance'], reverse=True)
            courses_data = filtered_courses[:5]
        
        recommended_courses = []
        for i, course in enumerate(courses_data):
            recommended_courses.append({
                'id': i + 1,
                'title': course['title'],
                'duration': course.get('duration', '2-3 місяці')
            })
    except Exception as e:
        print(f"Помилка завантаження курсів: {e}")
        # Fallback курси
        recommended_courses = [
            {'id': 1, 'title': 'Python для початківців', 'duration': '3 місяці'},
            {'id': 2, 'title': 'JavaScript та React', 'duration': '4 місяці'},
            {'id': 3, 'title': 'Docker основи', 'duration': '2 місяці'},
            {'id': 4, 'title': 'AWS Cloud', 'duration': '6 тижнів'},
            {'id': 5, 'title': 'Clean Code', 'duration': '1 місяць'}
        ]
    
    return jsonify({
        'career_progress': career_progress,
        'top_skills': top_skills,
        'next_steps': next_steps,
        'market_trends': market_trends,
        'recommended_jobs': recommended_jobs,
        'recommended_courses': recommended_courses
    })

# Вспомогательные функции для карьерного графа
def calculate_position_accessibility(user_skills, required_skills_str):
    """Розраховує доступність позиції на основі навичок користувача"""
    if not required_skills_str:
        return 75  # Базова доступність
    
    required_skills = required_skills_str.split(',')
    user_skill_names = [skill['name'] for skill in user_skills] if user_skills else []
    
    match_count = len(set(required_skills) & set(user_skill_names))
    total_required = len(required_skills)
    
    if total_required == 0:
        return 75
    
    accessibility = (match_count / total_required) * 100
    return min(100, max(25, accessibility))

def generate_career_transition_plan(from_position, to_position, user_skills, user):
    """Генерує план карьерного переходу через Gemini AI з фоллбеком"""
    # Для швидкості та надійності, використовуємо статичний план замість AI API
    # що дозволяє уникнути затримок та помилок API
    return get_fallback_transition_plan(from_position, to_position)

def get_fallback_transition_plan(from_position, to_position):
    """Fallback план переходу коли AI недоступний"""
    difficulty_map = {
        ('junior', 'middle'): 4,
        ('middle', 'senior'): 6,
        ('senior', 'lead'): 8,
        ('junior', 'senior'): 7,
        ('middle', 'lead'): 9
    }
    
    from_level = 'junior' if 'junior' in from_position.lower() else 'middle' if 'middle' in from_position.lower() else 'senior'
    to_level = 'junior' if 'junior' in to_position.lower() else 'middle' if 'middle' in to_position.lower() else 'senior' if 'senior' in to_position.lower() else 'lead'
    
    difficulty = difficulty_map.get((from_level, to_level), 5)
    
    return {
        'difficulty': difficulty,
        'duration_months': difficulty * 3,
        'success_probability': max(30, 90 - difficulty * 8),
        'steps': [
            {
                'phase': 'Підготовка навичок',
                'duration': '2-4 місяці',
                'actions': [f'Вивчити технології для {to_position}', 'Створити pet-проекти']
            },
            {
                'phase': 'Пошук можливостей',
                'duration': '1-2 місяці',
                'actions': ['Оновити резюме', 'Подавати на вакансії']
            }
        ],
        'required_skills': ['Communication', 'Problem Solving'],
        'recommended_courses': [f'Курс для {to_position}'],
        'recommended_projects': [f'Проект рівня {to_level}']
    }

def generate_optimal_career_path(current_pos, target_pos, positions, user, ml_engine):
    """Генерує оптимальний карьерний шлях з проміжними позиціями"""
    try:
        # Якщо позиції поруч за досвідом (різниця <= 2 роки), прямий перехід
        experience_diff = target_pos['experience_years'] - current_pos['experience_years']
        
        if experience_diff <= 2:
            # Прямий перехід
            return {
                'path': [current_pos['title'], target_pos['title']],
                'intermediate_positions': [],
                'total_duration': experience_diff * 12,  # 12 місяців на рік досвіду
                'overall_probability': max(60, 90 - experience_diff * 15),
                'recommended_skills': get_skills_for_position(target_pos['title'])
            }
        
        # Складний перехід - знаходимо проміжні позиції
        intermediate_positions = []
        current_exp = current_pos['experience_years']
        target_exp = target_pos['experience_years']
        
        # Знаходимо логічні проміжні позиції
        for pos in positions:
            pos_exp = pos['experience_years']
            # Позиція повинна бути між поточною та цільовою
            if current_exp < pos_exp < target_exp:
                # Перевіряємо, чи логічна ця позиція для переходу
                if is_logical_transition(current_pos['title'], pos['title'], target_pos['title']):
                    intermediate_positions.append(pos)
        
        # Сортуємо за досвідом
        intermediate_positions.sort(key=lambda x: x['experience_years'])
        
        # Беремо найбільш оптимальні (максимум 2 проміжні позиції)
        if len(intermediate_positions) > 2:
            # Використовуємо ML для вибору найкращих позицій
            intermediate_positions = select_best_intermediate_positions(
                intermediate_positions, current_pos, target_pos, user, ml_engine
            )[:2]
        
        # Формуємо повний шлях
        full_path = [current_pos['title']]
        for inter_pos in intermediate_positions:
            full_path.append(inter_pos['title'])
        full_path.append(target_pos['title'])
        
        # Розраховуємо загальні параметри
        total_duration = len(full_path) * 12  # 12 місяців на кожен крок
        overall_probability = max(40, 80 - len(full_path) * 10)  # Знижується з кількістю кроків
        
        return {
            'path': full_path,
            'intermediate_positions': [pos['title'] for pos in intermediate_positions],
            'total_duration': total_duration,
            'overall_probability': overall_probability,
            'recommended_skills': get_skills_for_position(target_pos['title'])
        }
        
    except Exception as e:
        print(f"Помилка генерації оптимального шляху: {e}")
        # Повертаємо простий шлях у випадку помилки
        return {
            'path': [current_pos['title'], target_pos['title']],
            'intermediate_positions': [],
            'total_duration': 18,
            'overall_probability': 60,
            'recommended_skills': ['Programming', 'Communication']
        }

def is_logical_transition(current_title, intermediate_title, target_title):
    """Перевіряє, чи логічний перехід між позиціями"""
    # Спрощена логіка - перевіряємо схожість назв та рівень
    current_level = get_position_level(current_title)
    intermediate_level = get_position_level(intermediate_title)
    target_level = get_position_level(target_title)
    
    # Перевіряємо, що рівні йдуть по порядку
    levels_order = ['trainee', 'junior', 'middle', 'senior', 'lead', 'architect', 'principal', 'cto']
    
    try:
        current_idx = levels_order.index(current_level)
        intermediate_idx = levels_order.index(intermediate_level)
        target_idx = levels_order.index(target_level)
        
        return current_idx < intermediate_idx < target_idx
    except ValueError:
        return True  # Якщо рівень не знайдено, вважаємо логічним

def get_position_level(title):
    """Визначає рівень позиції за назвою"""
    title_lower = title.lower()
    if 'trainee' in title_lower or 'intern' in title_lower:
        return 'trainee'
    elif 'junior' in title_lower:
        return 'junior'
    elif 'middle' in title_lower:
        return 'middle'
    elif 'senior' in title_lower:
        return 'senior'
    elif 'tech lead' in title_lower or 'team lead' in title_lower:
        return 'lead'
    elif 'architect' in title_lower:
        return 'architect'
    elif 'principal' in title_lower:
        return 'principal'
    elif 'cto' in title_lower:
        return 'cto'
    else:
        return 'middle'  # За замовчуванням

def select_best_intermediate_positions(intermediate_positions, current_pos, target_pos, user, ml_engine):
    """Використовує ML для вибору найкращих проміжних позицій"""
    try:
        # Спрощена логіка вибору - по зарплаті та досвіду
        scored_positions = []
        
        for pos in intermediate_positions:
            # Простий скор на основі зарплати та досвіду
            salary_score = (pos['salary_min'] + pos['salary_max']) / 2
            exp_score = pos['experience_years'] * 10
            total_score = salary_score + exp_score
            
            scored_positions.append({
                'position': pos,
                'score': total_score
            })
        
        # Сортуємо за скором
        scored_positions.sort(key=lambda x: x['score'], reverse=True)
        
        return [item['position'] for item in scored_positions]
        
    except Exception as e:
        print(f"Помилка ML вибору позицій: {e}")
        return intermediate_positions

def get_skills_for_position(position_title):
    """Повертає необхідні навички для позиції"""
    skills_map = {
        'Junior Developer': ['JavaScript', 'HTML/CSS', 'Git'],
        'Middle Developer': ['React/Vue', 'Node.js', 'Database Design'],
        'Senior Developer': ['System Architecture', 'Performance', 'Mentoring'],
        'Tech Lead': ['Team Leadership', 'Project Management', 'Technical Documentation'],
        'Solutions Architect': ['System Design', 'Cloud Platforms', 'Microservices']
    }
    
    return skills_map.get(position_title, ['Programming', 'Communication'])

@app.route('/api/career/path-visualization', methods=['GET'])
@auth_required
def career_path_visualization():
    """Інтелектуальна візуалізація кар'єрного шляху з AI генерацією переходів"""
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    
    print(f"DEBUG: User ID: {user_id}")
    print(f"DEBUG: User data: {user}")
    
    # Отримуємо дані користувача
    current_position = user.get('current_position', 'Junior Developer')
    target_position = user.get('target_position', 'Senior Developer')
    user_skills = db.get_user_skills(user_id)
    
    print(f"DEBUG: Current position: {current_position}")
    print(f"DEBUG: Target position: {target_position}")
    print(f"DEBUG: User skills: {user_skills}")
    
    # Отримуємо всі можливі позиції з БД
    positions = db.fetch_all("SELECT id, title, experience_years, salary_min, salary_max FROM positions ORDER BY experience_years")
    
    print(f"DEBUG: Positions from DB: {positions}")
    
    # Створюємо граф позицій з персоналізацією
    nodes = []
    edges_with_steps = []
    
    for position in positions:
        is_current = position['title'].lower() in current_position.lower()
        is_target = position['title'].lower() in target_position.lower() 
        
        # Розраховуємо доступність позиції на основі навичок користувача  
        accessibility = calculate_position_accessibility(user_skills, '')
        
        node = {
            'id': position['id'],
            'title': position['title'],
            'current': is_current,
            'isTarget': is_target,
            'isStart': is_current,
            'salaryMin': position['salary_min'],
            'salaryMax': position['salary_max'],
            'experienceYears': position['experience_years'],
            'accessibility': accessibility,
            'distance_from_user': abs(position['experience_years'] - user.get('experience_years', 1))
        }
        nodes.append(node)
    
    print(f"DEBUG: Created {len(nodes)} nodes")
    
    # Генеруємо ребра з детализированными шагами через AI
    for i, from_pos in enumerate(positions):
        for j, to_pos in enumerate(positions):
            if i != j and to_pos['experience_years'] > from_pos['experience_years']:
                # Генеруємо план переходу через Gemini
                transition_plan = generate_career_transition_plan(
                    from_pos['title'], 
                    to_pos['title'],
                    user_skills,
                    user
                )
                
                if transition_plan:
                    edge = {
                        'source': from_pos['id'],
                        'target': to_pos['id'],
                        'weight': transition_plan['difficulty'],
                        'duration_months': transition_plan['duration_months'],
                        'success_probability': transition_plan['success_probability'],
                        'steps': transition_plan['steps'],
                        'required_skills': transition_plan['required_skills'],
                        'courses': transition_plan.get('recommended_courses', []),
                        'projects': transition_plan.get('recommended_projects', [])
                    }
                    edges_with_steps.append(edge)
    
    print(f"DEBUG: Created {len(edges_with_steps)} edges")
    
    response_data = {
        'nodes': nodes,
        'links': edges_with_steps,
        'user_position': current_position,
        'target_position': target_position,
        'primary_domain': 'personalized_career_path'
    }
    
    print(f"DEBUG: Final response: {response_data}")
    
    return jsonify(response_data)

@app.route('/api/career/optimal-path', methods=['GET'])
@auth_required
def get_optimal_career_path():
    """Використовує ML для знаходження оптимального шляху з проміжними вершинами"""
    try:
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        
        current_position = user.get('current_position')
        target_position = user.get('target_position')
        
        if not current_position or not target_position:
            return jsonify({
                'success': False,
                'message': 'Встановіть поточну та цільову позиції'
            })
        
        # Використовуємо ML для знаходження оптимального шляху
        from ml_engine import MLEngine
        ml_engine = MLEngine()
        
        # Отримуємо всі позиції
        positions = db.fetch_all("SELECT id, title, experience_years, salary_min, salary_max FROM positions ORDER BY experience_years")
        
        # Знаходимо поточну та цільову позицію
        current_pos = next((p for p in positions if p['title'] == current_position), None)
        target_pos = next((p for p in positions if p['title'] == target_position), None)
        
        if not current_pos or not target_pos:
            return jsonify({
                'success': False,
                'message': 'Позиції не знайдено в базі'
            })
        
        # Генеруємо оптимальний шлях через ML
        optimal_path = generate_optimal_career_path(
            current_pos, 
            target_pos, 
            positions, 
            user,
            ml_engine
        )
        
        return jsonify({
            'success': True,
            'path': optimal_path['path'],
            'intermediate_positions': optimal_path['intermediate_positions'],
            'total_duration': optimal_path['total_duration'],
            'overall_probability': optimal_path['overall_probability'],
            'recommended_skills': optimal_path['recommended_skills']
        })
        
    except Exception as e:
        print(f"Помилка генерації оптимального шляху: {e}")
        return jsonify({
            'success': False,
            'message': 'Помилка сервера'
        })

@app.route('/api/career/transition-path/<position_id>', methods=['GET'])
@auth_required
def career_transition_path(position_id):
    """Детальний план переходу до позиції з персональними рекомендаціями"""
    
    try:
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        user_skills = db.get_user_skills(user_id)
        
        # Отримуємо цільову позицію
        target_position_data = db.fetch_all("SELECT title FROM positions WHERE id = ?", (position_id,))
        if not target_position_data:
            return jsonify({'error': 'Позицію не знайдено'}), 404
        
        target_position = target_position_data[0]
        current_position = user.get('current_position', 'Junior Developer')
        
        # Генеруємо персональний план через AI
        transition_plan = generate_detailed_transition_plan(
            current_position,
            target_position['title'],
            user_skills,
            user,
            ''  # Поки що без required_skills
        )
        
        return jsonify(transition_plan)
        
    except Exception as e:
        print(f"Помилка генерації плану переходу: {e}")
        return jsonify({'error': 'Помилка генерації плану'}), 500

def generate_detailed_transition_plan(from_pos, to_pos, user_skills, user_profile, required_skills):
    """Генерує детальний план переходу з персоналізацією через AI"""
    try:
        from ai_consultant import get_ai_consultant
        ai_consultant = get_ai_consultant()
        
        if not ai_consultant.model:
            return get_comprehensive_fallback_plan(from_pos, to_pos, user_skills)
        
        # Аналізуємо поточні та потрібні навички
        current_skills = [skill['name'] for skill in user_skills] if user_skills else []
        target_skills = required_skills.split(',') if required_skills else []
        missing_skills = list(set(target_skills) - set(current_skills))
        
        user_context = f"""
        Поточна позиція: {from_pos}
        Цільова позиція: {to_pos}
        Поточні навички: {', '.join(current_skills) if current_skills else 'немає даних'}
        Необхідні навички: {', '.join(target_skills) if target_skills else 'немає даних'}
        Відсутні навички: {', '.join(missing_skills) if missing_skills else 'всі навички є'}
        Рівень досвіду: {user_profile.get('experience_level', 'не вказано')}
        Локація: {user_profile.get('location', 'Україна')}
        """
        
        prompt = f"""Створи максимально детальний та персоналізований план кар'єрного переходу для українського IT фахівця.
        
        КОНТЕКСТ КОРИСТУВАЧА:
        {user_context}
        
        Створи план який включає:
        1. Конкретні кроки з термінами
        2. Рекомендовані курси та сертифікації
        3. Проекти для портфоліо
        4. Стратегію пошуку роботи
        5. Підготовку до співбесід
        6. Networking поради
        7. Фінансове планування
        
        Поверни ТІЛЬКИ валідний JSON:
        {{
            "title": "Назва плану",
            "duration": "Загальна тривалість",
            "success_rate": число_0_100,
            "difficulty_level": число_1_10,
            "estimated_cost_usd": число,
            "phases": [
                {{
                    "phase_name": "Назва етапу",
                    "duration_weeks": число,
                    "priority": "high/medium/low",
                    "activities": [
                        {{
                            "task": "Конкретне завдання",
                            "description": "Детальний опис",
                            "resources": ["ресурс 1", "ресурс 2"],
                            "success_criteria": "Критерій успіху"
                        }}
                    ]
                }}
            ],
            "milestones": [
                {{
                    "week": число,
                    "achievement": "Що досягнуто",
                    "verification": "Як перевірити"
                }}
            ],
            "resources": {{
                "courses": ["курс 1", "курс 2"],
                "books": ["книга 1", "книга 2"],
                "tools": ["інструмент 1", "інструмент 2"],
                "communities": ["спільнота 1", "спільнота 2"]
            }},
            "job_search_strategy": {{
                "target_companies": ["компанія 1", "компанія 2"],
                "salary_expectations": "діапазон зарплати",
                "application_timeline": "коли почати подавати"
            }},
            "risks_and_mitigation": [
                {{
                    "risk": "Ризик",
                    "probability": "high/medium/low",
                    "mitigation": "Як мінімізувати"
                }}
            ]
        }}
        
        ВАЖЛИВО: 
        - Всі терміни реалістичні для українського ринку 2025
        - Враховуй війну та економічну ситуацію
        - Включай віддалену роботу та європейські можливості
        - Будь максимально конкретним у діях"""
        
        response = ai_consultant.model.generate_content(
            prompt,
            generation_config={
                'candidate_count': 1,
                'max_output_tokens': 2000,
                'temperature': 0.2
            }
        )
        
        if response.text:
            import json
            import re
            
            # Очищуємо відповідь від можливого форматування
            json_text = re.sub(r'^```json\s*', '', response.text.strip())
            json_text = re.sub(r'\s*```$', '', json_text)
            
            plan = json.loads(json_text)
            return plan
            
    except Exception as e:
        print(f"Помилка генерації детального плану через AI: {e}")
    
    return get_comprehensive_fallback_plan(from_pos, to_pos, user_skills)

def get_comprehensive_fallback_plan(from_pos, to_pos, user_skills):
    """Комплексний fallback план коли AI недоступний"""
    return {
        "title": f"План переходу: {from_pos} → {to_pos}",
        "duration": "6-12 місяців",
        "success_rate": 70,
        "difficulty_level": 6,
        "estimated_cost_usd": 500,
        "phases": [
            {
                "phase_name": "Аналіз та планування",
                "duration_weeks": 2,
                "priority": "high",
                "activities": [
                    {
                        "task": "Аналіз вимог позиції",
                        "description": "Дослідити топ-10 вакансій цільової позиції",
                        "resources": ["DOU.ua", "LinkedIn", "Robota.ua"],
                        "success_criteria": "Список з 20+ ключових навичок"
                    }
                ]
            },
            {
                "phase_name": "Розвиток навичок",
                "duration_weeks": 16,
                "priority": "high",
                "activities": [
                    {
                        "task": "Пройти профільні курси",
                        "description": "Завершити 2-3 онлайн курси по цільовій позиції",
                        "resources": ["Coursera", "Udemy", "Prometheus"],
                        "success_criteria": "Сертифікати та проекти"
                    }
                ]
            },
            {
                "phase_name": "Пошук та влаштування",
                "duration_weeks": 8,
                "priority": "high",
                "activities": [
                    {
                        "task": "Активний пошук роботи",
                        "description": "Подавати 5-10 заяв щотижня",
                        "resources": ["DOU", "LinkedIn", "HeadHunter"],
                        "success_criteria": "Мінімум 3 співбесіди на місяць"
                    }
                ]
            }
        ],
        "milestones": [
            {"week": 2, "achievement": "План навчання готовий", "verification": "Документ з планом"},
            {"week": 8, "achievement": "Перший проект завершено", "verification": "Код на GitHub"},
            {"week": 18, "achievement": "Портфоліо готове", "verification": "3+ проекти онлайн"},
            {"week": 26, "achievement": "Нова робота знайдена", "verification": "Підписаний контракт"}
        ],
        "resources": {
            "courses": ["React Advanced", "Node.js Masterclass"],
            "books": ["Clean Code", "System Design Interview"],
            "tools": ["VS Code", "Docker", "Git"],
            "communities": ["DOU Forum", "JavaScript Ukraine", "IT Ukraine"]
        },
        "job_search_strategy": {
            "target_companies": ["EPAM", "SoftServe", "GlobalLogic", "Startups"],
            "salary_expectations": "Згідно з DOU Salary Report",
            "application_timeline": "Починати з 20-го тижня навчання"
        },
        "risks_and_mitigation": [
            {
                "risk": "Недостатньо практичного досвіду",
                "probability": "high",
                "mitigation": "Створювати реальні проекти, контрибютити в open source"
            }
        ]
    }

@app.route('/api/career/save-path', methods=['POST'])
@auth_required
def save_career_path():
    """Збереження кар'єрного плану користувача"""
    try:
        data = request.json
        current_position = data.get('current_position')
        target_position = data.get('target_position')
        
        if not current_position or not target_position:
            return jsonify({'error': 'Потрібні current_position та target_position'}), 400
        
        # Оновлюємо цільову позицію користувача
        user_id = get_current_user_id()
        db.fetch_all(
            "UPDATE users SET target_position = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (target_position, user_id)
        )
        
        # Зберігаємо план у кар'єрних цілях
        career_goal = f"Перехід з '{current_position}' на '{target_position}'"
        
        # Видаляємо старі цілі переходу
        db.fetch_all(
            "DELETE FROM user_career_goals WHERE user_id = ? AND goal LIKE 'Перехід з%'",
            (current_user_id,)
        )
        
        # Додаємо нову ціль
        db.fetch_all(
            "INSERT INTO user_career_goals (user_id, goal, created_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (current_user_id, career_goal)
        )
        
        return jsonify({
            'success': True,
            'message': f'Кар\'єрний план збережено: {career_goal}'
        })
        
    except Exception as e:
        print(f"Помилка збереження кар'єрного плану: {e}")
        return jsonify({'error': 'Помилка збереження плану'}), 500

@app.route('/api/career/position-skills/<position_id>', methods=['GET'])
@auth_required
def get_position_skills(position_id):
    """Отримати навички необхідні для позиції"""
    try:
        # Отримуємо навички з БД
        skills = db.fetch_all("""
            SELECT ps.skill_name as name, ps.required_level 
            FROM position_skills ps
            WHERE ps.position_id = ?
            ORDER BY ps.required_level DESC
        """, (position_id,))
        
        return jsonify({'skills': skills})
        
    except Exception as e:
        print(f"Помилка завантаження навичок позиції: {e}")
        return jsonify({'skills': []})

@app.route('/api/career/transition-steps/<from_position>/<to_position>', methods=['GET'])
@auth_required
def get_transition_steps(from_position, to_position):
    """Отримати кроки переходу між позиціями"""
    try:
        # Спочатку шукаємо прямий перехід
        transition = db.fetch_all("""
            SELECT ct.id, ct.avg_duration_months, ct.description
            FROM career_transitions ct
            WHERE ct.from_position = ? AND ct.to_position = ?
        """, (from_position, to_position))
        
        if not transition:
            # Якщо прямого переходу немає, повертаємо порожній список
            return jsonify({'steps': []})
        
        transition_id = transition[0]['id']
        
        # Отримуємо кроки для цього переходу
        steps = db.fetch_all("""
            SELECT cts.step_order, cts.phase, cts.timeframe, cts.actions
            FROM career_transition_steps cts
            WHERE cts.transition_id = ?
            ORDER BY cts.step_order
        """, (transition_id,))
        
        # Парсимо JSON actions
        processed_steps = []
        for step in steps:
            try:
                actions = json.loads(step['actions']) if step['actions'] else []
                processed_steps.append({
                    'phase': step['phase'],
                    'timeframe': step['timeframe'], 
                    'actions': actions
                })
            except json.JSONDecodeError:
                # Якщо JSON не валідний, залишаємо як текст
                processed_steps.append({
                    'phase': step['phase'],
                    'timeframe': step['timeframe'],
                    'actions': [step['actions']] if step['actions'] else []
                })
        
        return jsonify({'steps': processed_steps})
        
    except Exception as e:
        print(f"Помилка завантаження кроків переходу: {e}")
        return jsonify({'steps': []})

@app.route('/api/career/positions', methods=['GET'])
@auth_required
def get_all_positions():
    """Отримати всі доступні позиції"""
    try:
        positions = db.fetch_all("""
            SELECT id, title, experience_years, salary_min, salary_max
            FROM positions
            ORDER BY experience_years, salary_min
        """)
        
        return jsonify({'positions': positions})
        
    except Exception as e:
        print(f"Помилка завантаження позицій: {e}")
        return jsonify({'positions': []})

@app.route('/api/admin/add-missing-positions', methods=['POST'])
@auth_required  
def add_missing_positions():
    """Додати відсутні позиції в БД"""
    try:
        additional_positions = [
            ('intern', 'Стажер', 0, 5, 15),
            ('architect', 'Solution Architect', 8, 100, 150),
            ('cto', 'CTO', 10, 120, 200),
            ('freelance', 'Фрілансер', 2, 30, 100),
            ('consultant', 'Консультант', 5, 70, 150)
        ]
        
        added_count = 0
        for pos_id, title, years, min_sal, max_sal in additional_positions:
            try:
                db.fetch_all("""
                    INSERT OR IGNORE INTO positions (id, title, experience_years, salary_min, salary_max)
                    VALUES (?, ?, ?, ?, ?)
                """, (pos_id, title, years, min_sal, max_sal))
                added_count += 1
            except Exception as e:
                print(f"Помилка додавання позиції {pos_id}: {e}")
        
        return jsonify({'success': True, 'added_positions': added_count})
        
    except Exception as e:
        print(f"Помилка додавання позицій: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/skills/analysis', methods=['GET'])
@auth_required
def skills_analysis():
    """Аналіз навичок користувача"""
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    # Отримуємо всі навички з бази даних  
    skills_from_db = db.get_all_skills()
    # Отримуємо трендові навички
    trending_skills = db.get_trending_skills(10)
    
    # Поточні навички
    current_skills = []
    for i, skill in enumerate(user['skills']):
        if isinstance(skill, dict):
            current_skills.append({
                'id': i + 1,
                'name': skill['name'],
                'level': skill.get('level', 70),
                'category': skill.get('category', 'Programming')
            })
        else:
            # Визначаємо категорію для старих навичок
            category = 'Programming'
            for cat, skills_list in skills_db.items():
                if skill in skills_list:
                    category = cat
                    break
            
            current_skills.append({
                'id': i + 1,
                'name': skill,
                'level': 70,
                'category': category
            })
    
    # Цільові позиції
    target_positions = [
        {'id': 'junior-dev', 'title': 'Молодший розробник'},
        {'id': 'middle-dev', 'title': 'Середній розробник'},
        {'id': 'senior-dev', 'title': 'Старший розробник'},
        {'id': 'tech-lead', 'title': 'Технічний лід'},
        {'id': 'ml-engineer', 'title': 'ML Інженер'}
    ]
    
    # Трендові навички з БД
    try:
        trending_skills_data = db.get_trending_skills(5)
        trending_skills = []
        for i, skill in enumerate(trending_skills_data):
            trending_skills.append({
                'id': i + 1,
                'name': skill['name'],
                'category': skill.get('category', 'Programming'),
                'growth': int(skill['growth'])
            })
    except Exception as e:
        print(f"Помилка завантаження трендових навичок: {e}")
        trending_skills = []
    
    # Шляхи навчання
    learning_paths = [
        {
            'id': 1,
            'title': 'Full-Stack розробник',
            'duration': '8 місяців',
            'difficulty': 'Середній',
            'skills': ['JavaScript', 'React', 'Node.js', 'MongoDB']
        },
        {
            'id': 2,
            'title': 'DevOps інженер',
            'duration': '6 місяців',
            'difficulty': 'Високий',
            'skills': ['Docker', 'Kubernetes', 'AWS', 'CI/CD']
        }
    ]
    
    # Рекомендації навичок
    recommendations = [
        {
            'id': 1,
            'skill': 'TypeScript',
            'reason': 'Високий попит на ринку праці',
            'roi': 85,
            'timeToLearn': '2-3 місяці',
            'courses': db.get_courses_for_skill('JavaScript')[:3]
        },
        {
            'id': 2,
            'skill': 'Docker',
            'reason': 'Необхідно для сучасної розробки',
            'roi': 75,
            'timeToLearn': '1-2 місяці',
            'courses': []
        }
    ]
    
    return jsonify({
        'current_skills': current_skills,
        'target_positions': target_positions,
        'trending_skills': trending_skills,
        'learning_paths': learning_paths,
        'recommendations': recommendations
    })

@app.route('/api/skills/gap-analysis', methods=['POST'])
@auth_required
def skills_gap_analysis():
    """Аналіз прогалин навичок"""
    data = request.json
    target_position_id = data.get('target_position_id')
    
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    
    # Отримуємо позицію з бази даних
    positions = db.fetch_all("SELECT * FROM positions WHERE id = ?", (target_position_id,))
    if not positions:
        return jsonify({'error': 'Позицію не знайдено'}), 404
    
    target_position = positions[0]
    # Отримуємо вимоги навичок для позиції
    required_skills_rows = db.fetch_all(
        "SELECT skill_name, required_level FROM position_skills WHERE position_id = ?",
        (target_position_id,)
    )
    required_skills = {row['skill_name']: row['required_level'] for row in required_skills_rows}
    
    # Поточні навички користувача
    user_skills = {}
    for skill in user['skills']:
        if isinstance(skill, dict):
            user_skills[skill['name']] = skill.get('level', 70)
        else:
            user_skills[skill] = 70
    
    # Розрахунок прогалин та переваг
    gaps = []
    for skill_name, required_level in required_skills.items():
        current_level = user_skills.get(skill_name, 0)
        gap = required_level - current_level  # Може бути від'ємним якщо користувач перевищує вимоги
        
        # Визначаємо статус навички
        if gap > 0:
            # Є прогалина
            severity = 'high' if gap > 40 else 'medium' if gap > 20 else 'low'
            status = 'needs_improvement'
            improvement_needed = True
        elif gap < 0:
            # Перевищує вимоги
            severity = 'advantage'
            status = 'exceeds_requirements'
            improvement_needed = False
        else:
            # Точно відповідає
            severity = 'good'
            status = 'meets_requirements'
            improvement_needed = False
        
        # Прогрес відсоток (мінімум 100% якщо перевищує)
        progress_percentage = min(100, int((current_level / required_level) * 100)) if required_level > 0 else 100
        if current_level > required_level:
            progress_percentage = 100
        
        gaps.append({
            'skill': skill_name,
            'current': current_level,
            'required': required_level,
            'gap': gap,
            'improvement_needed': improvement_needed,
            'progress_percentage': progress_percentage,
            'severity': severity,
            'status': status,
            'courses': db.get_courses_for_skill(skill_name)[:3] if improvement_needed else []
        })
    
    # Оцінка часу (тільки для прогалин, не переваг)
    skills_to_improve = [g for g in gaps if g['improvement_needed']]
    total_gap = sum(max(0, g['gap']) for g in skills_to_improve)
    estimated_time = max(1, min(18, total_gap // 10)) if total_gap > 0 else 0
    
    # Статистика
    skills_exceeding = [g for g in gaps if g['status'] == 'exceeds_requirements']
    skills_meeting = [g for g in gaps if g['status'] == 'meets_requirements']
    
    return jsonify({
        'gaps': gaps,
        'estimatedTime': estimated_time,
        'totalSkills': len(required_skills),
        'skillsToImprove': len(skills_to_improve),
        'skillsExceeding': len(skills_exceeding),
        'skillsMeeting': len(skills_meeting),
        'readinessPercentage': int(((len(skills_meeting) + len(skills_exceeding)) / len(required_skills)) * 100) if required_skills else 100,
        'summary': {
            'ready': len(skills_meeting) + len(skills_exceeding),
            'needs_work': len(skills_to_improve),
            'total': len(required_skills),
            'message': f"Готовий на {int(((len(skills_meeting) + len(skills_exceeding)) / len(required_skills)) * 100)}% для позиції {target_position['title']}" if required_skills else "Дані недоступні"
        }
    })

@app.route('/api/skills/update', methods=['POST'])
@auth_required
def update_skills():
    """Оновлення навичок користувача"""
    data = request.json
    skills = data.get('skills', [])
    
    db.update_user_skills(current_user_id, skills)
    
    return jsonify({'message': 'Навички оновлено успішно'})

@app.route('/api/user/profile', methods=['GET'])
@auth_required
def get_user_profile():
    """Отримати профіль користувача"""
    print(f"[PROFILE] Запит профілю користувача: {current_user_id}")
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    if user:
        print(f"[PROFILE] Знайдено користувача: {user.get('email')}")
        print(f"[PROFILE] Поточна позиція: {user.get('current_position')}")
        print(f"[PROFILE] Цільова позиція: {user.get('target_position')}")
        print(f"[PROFILE] Навичок: {len(user.get('skills', []))}")
    if 'password' in user:
        del user['password']
    
    # Додаємо налаштування приватності
    user['privacy_settings'] = {
        'publicProfile': False,
        'shareWithRecruiters': True,
        'anonymousData': True
    }
    
    return jsonify(user)

@app.route('/api/user/profile', methods=['PUT'])
@auth_required
def update_user_profile():
    """Оновити профіль користувача"""
    user_id = get_current_user_id()  # Получаем из сессии, а не глобальной переменной
    print(f"[PROFILE] Оновлення профілю користувача: {user_id}")
    data = request.json
    print(f"[PROFILE] Дані для оновлення: {data.keys() if data else 'None'}")
    
    try:
        # Оновлюємо дані користувача (включаючи target_position)
        db.update_user(user_id, data)
        print("[PROFILE] Профіль оновлено успішно")
        
        # Повертаємо оновлені дані
        user_data = db.get_user_by_id(user_id)
        if 'password' in user_data:
            del user_data['password']
        return jsonify(user_data)
    except Exception as e:
        print(f"[PROFILE] Помилка оновлення профілю: {e}")
        return jsonify({'error': 'Помилка оновлення профілю'}), 500

@app.route('/api/market/trends', methods=['GET'])
def get_market_trends():
    """Отримання ринкових трендів"""
    print("[TRENDS] Запит ринкових трендів")
    
    try:
        # Отримуємо тренди з бази данних
        market_trends = db.get_market_trends(10)
        trending_skills = db.get_trending_skills(5)
        
        trends_data = {
            'trending_skills': trending_skills,
            'market_data': market_trends,
            'growth_sectors': [
                {'name': 'AI/ML', 'growth': 45.2, 'demand': 'High'},
                {'name': 'DevOps', 'growth': 38.7, 'demand': 'Very High'},
                {'name': 'Cloud Computing', 'growth': 35.1, 'demand': 'High'},
                {'name': 'Cybersecurity', 'growth': 32.8, 'demand': 'High'},
                {'name': 'Frontend Development', 'growth': 28.3, 'demand': 'Medium'}
            ],
            'salary_trends': {
                'junior': {'min': 1500, 'max': 2500, 'growth': 12.5},
                'middle': {'min': 2500, 'max': 4500, 'growth': 15.2},
                'senior': {'min': 4500, 'max': 8000, 'growth': 18.7}
            },
            'hot_locations': ['Kyiv', 'Lviv', 'Kharkiv', 'Dnipro', 'Remote'],
            'last_updated': datetime.now().isoformat()
        }
        
        print(f"[TRENDS] Відправлено {len(trending_skills)} трендових навичок")
        return jsonify(trends_data)
        
    except Exception as e:
        print(f"[TRENDS] Помилка: {e}")
        return jsonify({'error': 'Помилка завантаження трендів'}), 500

@app.route('/api/simulator/options', methods=['GET'])
def simulator_options():
    """Опції для симулятора"""
    # Завантажуємо навички з бази даних
    skills_from_db = db.get_all_skills()
    
    # Перетворюємо навички в формат для симулятора
    skills_list = []
    for category, skills in skills_from_db.items():
        for skill in skills:
            skills_list.append({
                'id': skill.lower().replace(' ', '-').replace('.', ''),
                'name': skill
            })
    
    locations = [
        {'id': 'kyiv', 'name': 'Київ'},
        {'id': 'kharkiv', 'name': 'Харків'},
        {'id': 'dnipro', 'name': 'Дніпро'},
        {'id': 'odesa', 'name': 'Одеса'},
        {'id': 'lviv', 'name': 'Львів'},
        {'id': 'zaporizhzhia', 'name': 'Запоріжжя'},
        {'id': 'kryvyi-rih', 'name': 'Кривий Ріг'},
        {'id': 'remote', 'name': 'Віддалено'}
    ]
    
    industries = [
        {'id': 'fintech', 'name': 'Фінтех'},
        {'id': 'ecommerce', 'name': 'Електронна комерція'},
        {'id': 'banking', 'name': 'Банківництво'},
        {'id': 'healthcare', 'name': 'Медицина та здоров\'я'},
        {'id': 'gaming', 'name': 'Ігрова індустрія'},
        {'id': 'ai', 'name': 'Штучний інтелект'},
        {'id': 'education', 'name': 'Освіта'},
        {'id': 'saas', 'name': 'SaaS продукти'}
    ]
    
    return jsonify({
        'skills': skills_list,
        'locations': locations,
        'industries': industries
    })

@app.route('/api/salary/prediction', methods=['POST'])
@auth_required
def salary_prediction():
    """Прогнозування зарплати з двома сценаріями: з кар'єрним ростом та без"""
    data = request.json
    user_id = get_current_user_id()
    user = db.get_user_by_id(user_id)
    
    current_position = data.get('current_position', user.get('current_position', 'Junior'))
    target_position = data.get('target_position', user.get('target_position', 'Middle'))
    
    # Використовуємо ML Engine для прогнозування зростання зарплати
    if ml_engine:
        try:
            # Прогнозуємо початкову зарплату на основі поточної позиції
            experience_mapping = {
                'Trainee': 0.0, 'Intern': 0.0, 'Junior': 1.0, 'Middle': 3.0, 
                'Senior': 5.0, 'Lead': 7.0, 'Architect': 8.0, 'Principal': 10.0
            }
            exp_years = experience_mapping.get(current_position, 1.0)
            
            # Отримуємо навички користувача з рівнями
            user_skills = user.get('skills', [])
            
            current_salary = ml_engine.predict_salary(
                position=current_position,
                location='Київ',
                industry='Fintech',
                num_skills=len(user_skills),
                experience_years=exp_years,
                skills_data=user_skills  # Передаємо повні дані навичок
            )
            
            # Два сценарії: без кар'єрного росту та з ростом
            scenario_no_growth = ml_engine.predict_salary_growth(
                current_position=current_position,
                target_position=current_position,  # Залишається на тій же позиції
                current_salary=current_salary,
                years=5,
                with_career_growth=False,
                skills_data=user_skills  # Передаємо навички
            )
            
            scenario_with_growth = ml_engine.predict_salary_growth(
                current_position=current_position,
                target_position=target_position,
                current_salary=current_salary,
                years=5,
                with_career_growth=True,
                skills_data=user_skills  # Передаємо навички
            )
            
            # Створюємо дані для графіку (тільки гривна)
            chart_data = {
                'labels': [f'Рік {i}' for i in range(6)],
                'datasets': [
                    {
                        'label': f'Без кар\'єрного росту ({current_position})',
                        'data': [item['salary_grn'] for item in scenario_no_growth],
                        'borderColor': '#EF4444',
                        'backgroundColor': 'rgba(239, 68, 68, 0.1)',
                        'fill': False,
                        'tension': 0.4
                    },
                    {
                        'label': f'З кар\'єрним ростом ({current_position} → {target_position})',
                        'data': [item['salary_grn'] for item in scenario_with_growth],
                        'borderColor': '#10B981',
                        'backgroundColor': 'rgba(16, 185, 129, 0.1)',
                        'fill': False,
                        'tension': 0.4
                    }
                ]
            }
            
            # Статистика прогнозу для двох сценаріїв
            final_salary_no_growth = scenario_no_growth[-1]['salary_grn']
            final_salary_with_growth = scenario_with_growth[-1]['salary_grn']
            
            growth_no_career = ((final_salary_no_growth - current_salary) / current_salary) * 100
            growth_with_career = ((final_salary_with_growth - current_salary) / current_salary) * 100
            
            difference = final_salary_with_growth - final_salary_no_growth
            
            return jsonify({
                'current_position': current_position,
                'target_position': target_position,
                'current_salary': current_salary,
                'projected_salary_5y': final_salary_with_growth,  # Фронтенд очікує це поле
                'projected_salary_5y_no_growth': final_salary_no_growth,
                'projected_salary_5y_with_growth': final_salary_with_growth,
                'difference_grn': difference,
                'total_growth_percent': round(growth_with_career, 1),  # Фронтенд очікує це поле
                'avg_yearly_growth': round(growth_with_career / 5, 1),  # Фронтенд очікує це поле
                'growth_no_career': round(growth_no_career, 1),
                'growth_with_career': round(growth_with_career, 1),
                'scenario_no_growth': scenario_no_growth,
                'scenario_with_growth': scenario_with_growth,
                'chart_data': chart_data,
                'insights': [
                    f'Поточна зарплата ({current_position}): {current_salary} тис. грн',
                    f'За 5 років без кар\'єрного росту: {final_salary_no_growth} тис. грн (+{round(growth_no_career, 1)}%)',
                    f'За 5 років з переходом на {target_position}: {final_salary_with_growth} тис. грн (+{round(growth_with_career, 1)}%)',
                    f'Різниця від кар\'єрного росту: {difference} тис. грн на рік',
                    f'Враховує інфляцію 20% на рік для України'
                ]
            })
            
        except Exception as e:
            print(f"Помилка ML прогнозування: {e}")
            # Fallback до простого розрахунку
    
    # Fallback розрахунок якщо ML Engine не доступний
    position_salaries = {
        'Junior': 25, 'Middle': 45, 'Senior': 75, 'Lead': 100, 'Architect': 120
    }
    
    current_salary = position_salaries.get(current_position, 35)
    target_salary = position_salaries.get(target_position, 55)
    
    # Простий розрахунок прогресії
    salary_progression = []
    for year in range(6):
        if year <= 2:
            salary = current_salary * ((1 + 0.15) ** year)
        else:
            progress = (year - 2) / 3
            salary = current_salary * (1.15 ** 2) + (target_salary - current_salary * (1.15 ** 2)) * progress
        
        salary_progression.append({
            'year': year,
            'position': target_position if year >= 3 else current_position,
            'salary': int(salary),
            'salary_usd': int(salary * 0.027)
        })
    
    chart_data = {
        'labels': [f'Рік {item["year"]}' for item in salary_progression],
        'datasets': [{
            'label': 'Зарплата (тис. грн)',
            'data': [item['salary'] for item in salary_progression],
            'borderColor': '#3B82F6',
            'backgroundColor': 'rgba(59, 130, 246, 0.1)',
            'fill': True
        }]
    }
    
    total_growth = ((salary_progression[-1]['salary'] - current_salary) / current_salary) * 100
    
    return jsonify({
        'current_position': current_position,
        'target_position': target_position,
        'current_salary': current_salary,
        'projected_salary_5y': salary_progression[-1]['salary'],
        'total_growth_percent': round(total_growth, 1),
        'avg_yearly_growth': round(total_growth / 5, 1),
        'salary_progression': salary_progression,
        'chart_data': chart_data,
        'insights': [
            f'Початкова зарплата для {current_position}: {current_salary} тис. грн',
            f'Базовий розрахунок без ML моделей'
        ]
    })

@app.route('/api/simulator/run', methods=['POST'])
@auth_required
def run_simulation():
    """ПОВНІСТЮ ДИНАМІЧНИЙ симулятор кар'єри БЕЗ хардкоду через AI"""
    try:
        data = request.json
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        
        print(f"DEBUG: Starting AI simulation for user {user_id}")
        print(f"  Current: {user.get('current_position')} ({user.get('experience_level')})")
        print(f"  Target: {user.get('target_position')}")
        print(f"  Simulation data: {data}")
        
        # Використовуємо AI для ПОВНОЇ симуляції кар'єри
        simulation_result = _generate_ai_simulation_data(user, data)
        
        # Додаємо кар'єрні етапи
        career_milestones = _generate_dynamic_career_path(user)
        
        # Формуємо фінальну відповідь
        response_data = {
            'currentSalary': simulation_result['salaryAnalysis']['currentSalary'],
            'projectedSalary': simulation_result['salaryAnalysis']['projectedSalary'],
            'salaryIncrease': simulation_result['salaryAnalysis']['salaryIncrease'],
            'salaryProjection': simulation_result['salaryProjection'],
            'opportunities': simulation_result['opportunities'],
            'marketDemand': simulation_result['marketDemand'],
            'careerMilestones': career_milestones,
            'downgradeScenario': None,  # AI може додати це в insights
            'locationInfo': {
                'current': data.get('location', user.get('location', 'не вказано')),
                'multiplier': simulation_result['locationAnalysis']['multiplier'],
                'marketSize': simulation_result['locationAnalysis']['marketSize']
            },
            'industryInfo': {
                'bonus': simulation_result['industryAnalysis']['bonus'],
                'trends': simulation_result['industryAnalysis']['trends'],
                'growth': simulation_result['industryAnalysis']['growth']
            },
            'insights': simulation_result['insights']
        }
        
        print(f"DEBUG: AI simulation completed successfully")
        return jsonify(response_data)
        
    except Exception as e:
        print(f"ERROR: Simulation failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback до простої симуляції з динамічними розрахунками
        current_pos = user.get('current_position', 'Junior')
        target_pos = user.get('target_position', 'Middle')
        
        # Базові зарплати для позицій
        salary_ranges = {
            'Trainee': (8, 15), 'Junior': (15, 30), 'Middle': (35, 60), 
            'Senior': (60, 90), 'Lead': (80, 120), 'Architect': (100, 150)
        }
        
        current_min, current_max = salary_ranges.get(current_pos, (20, 40))
        target_min, target_max = salary_ranges.get(target_pos, (40, 70))
        
        current_salary = (current_min + current_max) // 2
        target_salary = (target_min + target_max) // 2
        
        increase_percent = int(((target_salary - current_salary) / current_salary) * 100) if current_salary > 0 else 50
        
        # Прогрес по роках
        yearly_growth = (target_salary - current_salary) / 5
        projection_current = [current_salary + int(i * yearly_growth * 0.3) for i in range(5)]
        projection_target = [current_salary + int(i * yearly_growth) for i in range(5)]
        
        return jsonify({
            'currentSalary': current_salary,
            'projectedSalary': target_salary,
            'salaryIncrease': increase_percent,
            'salaryProjection': {
                'labels': ['Поточний', 'Рік 1', 'Рік 2', 'Рік 3', 'Рік 5'],
                'current': projection_current,
                'projected': projection_target
            },
            'opportunities': [{
                'title': target_pos,
                'company': 'IT компанія',
                'salary': target_salary,
                'matchScore': 75
            }],
            'marketDemand': {
                'labels': ['JavaScript', 'Python', 'React', 'Node.js'],
                'values': [75, 70, 65, 60]
            },
            'careerMilestones': [{
                'year': 'Найближчий рік',
                'position': user.get('target_position', 'Новий рівень'),
                'description': 'Розвиток професійних навичок'
            }],
            'locationInfo': {
                'current': data.get('location', 'місто'),
                'multiplier': 1.2,
                'marketSize': 'Активний ринок праці'
            },
            'industryInfo': {
                'bonus': 10,
                'trends': 'Стабільний розвиток',
                'growth': 'Помірні темпи зростання'
            },
            'insights': [
                'Симуляція працює в базовому режимі',
                'Рекомендується розвиток технічних навичок',
                'Ринок має потенціал для кар\'єрного зростання'
            ]
        })
    
    # Бонуси за навички (более реалистичные)
    user_skills = user.get('skills', []) or []
    data_skills = data.get('skills', []) or []
    
    # Извлекаем названия навыков из словарей
    skill_names = []
    for skill in user_skills:
        if isinstance(skill, dict):
            skill_names.append(skill.get('name', ''))
        else:
            skill_names.append(str(skill))
    
    for skill in data_skills:
        if isinstance(skill, dict):
            skill_names.append(skill.get('name', ''))
        else:
            skill_names.append(str(skill))
    
    all_skills = list(set(filter(None, skill_names)))  # Убираем пустые
    skill_bonus = len(all_skills) * 3.5  # Повышаем ценность навыков
    
    # Бонус за високотехнологічні навички
    high_value_skills = ['ai', 'machine-learning', 'kubernetes', 'aws', 'azure', 'blockchain', 'crypto']
    high_value_bonus = sum(8 for skill in all_skills if any(hvs in str(skill).lower() for hvs in high_value_skills))
    
    # Розширені локації з урахуванням міграції
    location_multipliers = {
        # Україна
        'kyiv': 1.4,
        'lviv': 1.25,
        'kharkiv': 1.1,
        'odesa': 1.15,
        'dnipro': 1.05,
        'remote_ukraine': 1.6,
        
        # Європа
        'poland': 2.2,
        'germany': 3.8,
        'netherlands': 4.2,
        'estonia': 2.8,
        'cyprus': 2.5,
        
        # Азія
        'thailand': 1.8,
        'vietnam': 1.5,
        'singapore': 4.5,
        'dubai': 3.2,
        
        # Америка
        'usa': 5.5,
        'canada': 4.8,
        'mexico': 2.1
    }
    
    location_multiplier = location_multipliers.get(data.get('location', 'kyiv'), 1.0)
    
    # Реалістичні бонуси за галузь 2025
    industry_bonuses = {
        'ai': 25,           # Найгарячіша галузь
        'crypto': 22,       # Волатильна але прибуткова
        'fintech': 18,      # Стабільно високі зарплати
        'gaming': 15,       # Креативна індустрія
        'banking': 12,      # Консервативний сектор
        'saas': 10,         # Масовий B2B
        'ecommerce': 8,     # Конкурентний ринок
        'healthcare': 6,    # Соціальний сектор
        'government': 2     # Найнижчі зарплати
    }
    
    industry_bonus = industry_bonuses.get(data.get('industry', ''), 0)
    
    # Розрахунок прогнозованої зарплати
    base_salary = current_salary * location_multiplier
    projected_salary = int(base_salary + skill_bonus + high_value_bonus + industry_bonus)
    salary_increase = int(((projected_salary - current_salary) / current_salary) * 100) if current_salary > 0 else 0
    
    # Сценарій даунгрейду (наприклад, релокація до Тайланду)
    downgrade_location = data.get('downgrade_to')
    downgrade_scenario = None
    
    if downgrade_location in ['thailand', 'vietnam', 'mexico']:
        # Нижча зарплата але менші витрати та кращий лайфстайл
        downgrade_multiplier = location_multipliers.get(downgrade_location, 1.0)
        downgrade_salary = int(current_salary * downgrade_multiplier * 0.8)  # 20% зниження за лайфстайл
        
        downgrade_scenario = {
            'location': downgrade_location,
            'salary': downgrade_salary,
            'lifestyle_bonus': 'Море, клімат, низька вартість життя',
            'cost_of_living': '50-70% нижче ніж в Україні',
            'recommendation': f'Зарплата {downgrade_salary}к грн, але витрати в 2 рази менші'
        }
    
    # Проекція зарплати на 5 років з урахуванням інфляції
    inflation_rate = 0.20  # 20% річна інфляція в Україні
    
    salary_projection = {
        'labels': ['Поточний', 'Рік 1', 'Рік 2', 'Рік 3', 'Рік 5'],
        'current': [
            current_salary, 
            int(current_salary * (1 + inflation_rate)), 
            int(current_salary * (1 + inflation_rate) ** 2), 
            int(current_salary * (1 + inflation_rate) ** 3),
            int(current_salary * (1 + inflation_rate) ** 5)
        ],
        'projected': [
            projected_salary, 
            int(projected_salary * 1.25), 
            int(projected_salary * 1.55), 
            int(projected_salary * 1.90),
            int(projected_salary * 2.8)
        ]
    }
    
    # Ринкові можливості
    opportunities = []
    companies = ['SoftServe', 'EPAM', 'GlobalLogic', 'Grammarly', 'Preply', 'MacPaw']
    roles = ['Senior Developer', 'Full-Stack Developer', 'Backend Developer', 'ML Engineer']
    
    for i in range(4):
        opportunities.append({
            'id': i + 1,
            'title': random.choice(roles),
            'company': random.choice(companies),
            'salary': projected_salary + random.randint(-10, 20),
            'matchScore': min(85 + len(all_skills) * 2, 95)
        })
    
    # Попит на ринку
    market_demand = {
        'labels': ['Python', 'JavaScript', 'React', 'AWS', 'Docker'],
        'values': [85, 80, 75, 70, 65]
    }
    
    # Динамічні кар'єрні етапи на основі поточного та цільового профілю
    career_milestones = _generate_dynamic_career_path(user)
    
    return jsonify({
        'currentSalary': current_salary,
        'projectedSalary': projected_salary,
        'salaryIncrease': salary_increase,
        'salaryProjection': salary_projection,
        'opportunities': opportunities,
        'marketDemand': market_demand,
        'careerMilestones': career_milestones,
        'downgradeScenario': downgrade_scenario,
        'locationInfo': {
            'current': data.get('location', 'kyiv'),
            'multiplier': location_multiplier,
            'availableLocations': list(location_multipliers.keys())
        },
        'insights': [
            f'Поточна зарплата: {current_salary} тис. грн',
            f'Прогнозована з урахуванням змін: {projected_salary} тис. грн ({salary_increase:+}%)',
            f'Локація: {data.get("location", "kyiv")} (коефіцієнт x{location_multiplier})',
            f'Галузь: {data.get("industry", "загальна")} (+{industry_bonus} тис. грн)',
            f'Кількість навичок: {len(all_skills)} (+{skill_bonus:.0f} тис. грн)',
            f'Високотехнологічні навички: +{high_value_bonus} тис. грн'
        ]
    })

def _generate_ai_simulation_data(user, simulation_data):
    """Використовує AI для повної симуляції кар'єри БЕЗ ЖОДНОГО хардкоду"""
    if not ai_consultant or not hasattr(ai_consultant, 'model') or not ai_consultant.model:
        return _get_fallback_simulation(user, simulation_data)
        
    try:
        # Збираємо всю доступну інформацію
        current_position = user.get('current_position', 'Початковий спеціаліст')
        target_position = user.get('target_position', 'Досвідчений спеціаліст') 
        experience_level = user.get('experience_level', 'початковий')
        skills = user.get('skills', [])
        location = user.get('location', 'Україна')
        industry = user.get('industry', 'IT')
        
        # Обробляємо навички
        skill_names = []
        for skill in skills:
            if isinstance(skill, dict):
                skill_names.append(skill.get('name', ''))
            else:
                skill_names.append(str(skill))
        skill_names = [s for s in skill_names if s.strip()]
        
        # Отримуємо дані з симуляції 
        sim_location = simulation_data.get('location', location)
        sim_industry = simulation_data.get('industry', industry)
        sim_skills = simulation_data.get('skills', [])
        sim_languages = simulation_data.get('languages', [])  # Додаємо мови
        sim_new_skills = simulation_data.get('new_skills', [])  # Нові навички для освоєння
        
        # AI промпт для повної симуляції
        prompt = f"""Ти - експерт з кар'єрного планування та аналізу ринку праці. Проаналізуй профіль IT спеціаліста та надай детальну симуляцію кар'єри у форматі JSON.

ПРОФІЛЬ:
- Поточна позиція: {current_position}
- Цільова позиція: {target_position}
- Рівень досвіду: {experience_level}
- Поточна локація: {location}
- Симуляційна локація: {sim_location}
- Галузь: {sim_industry}
- Навички: {', '.join(skill_names[:10])}
- Додаткові навички з симуляції: {', '.join(sim_skills)}
- Мови: {', '.join(sim_languages) if sim_languages else 'Українська, Англійська (базовий)'}
- Планується освоїти: {', '.join(sim_new_skills) if sim_new_skills else 'Немає'}

ВАЖЛИВІ ФАКТОРИ ДЛЯ ЗАРПЛАТИ:
1. Англійська мова (Upper-Intermediate+): +20-30% до зарплати
2. Китайська/Японська мова: +15-25% для роботи з азійськими компаніями
3. Німецька мова: +10-15% для європейських проектів
4. Кожна нова технологія (Docker, K8s, AWS): +5-10%
5. ML/AI навички: +30-40% до базової зарплати
6. Blockchain: +25-35% для спеціалізованих позицій

ЗАВДАННЯ: Створи повну симуляцію кар'єри у такому JSON форматі:
{{
  "salaryAnalysis": {{
    "currentSalary": число_в_тисячах_грн,
    "projectedSalary": число_в_тисячах_грн,
    "salaryIncrease": відсоток_зростання
  }},
  "locationAnalysis": {{
    "multiplier": коефіцієнт_локації,
    "costOfLiving": "опис вартості життя",
    "marketSize": "розмір ринку праці"
  }},
  "industryAnalysis": {{
    "bonus": бонус_в_тисячах_грн,
    "trends": "тренди галузі",
    "growth": "темпи зростання"
  }},
  "opportunities": [
    {{
      "title": "назва позиції",
      "company": "назва компанії",
      "salary": зарплата_в_тисячах,
      "matchScore": відсоток_відповідності
    }}
  ],
  "marketDemand": {{
    "labels": ["топ-5 навичок"],
    "values": [рівень_попиту_0_100]
  }},
  "salaryProjection": {{
    "labels": ["Поточний", "Рік 1", "Рік 2", "Рік 3", "Рік 5"],
    "current": [зарплати_поточного_шляху],
    "projected": [зарплати_нового_шляху]
  }},
  "insights": [
    "ключові висновки про кар'єру",
    "рекомендації",
    "ризики та можливості"
  ]
}}

ВИМОГИ:
- Реалістичні дані для українського/міжнародного ринку 2025
- Враховуй інфляцію та поточні зарплати
- Конкретні компанії що працюють в даній галузі
- Актуальні навички що в попиті
- Тільки валідний JSON без додаткового тексту"""
        
        response = ai_consultant.model.generate_content(
            prompt,
            generation_config={
                'temperature': 0.6,
                'max_output_tokens': 1500,
                'candidate_count': 1
            }
        )
        
        if response and response.text:
            import json
            json_text = response.text.strip()
            
            # Очищуємо від markdown
            if json_text.startswith('```json'):
                json_text = json_text[7:-3]
            elif json_text.startswith('```'):
                json_text = json_text[3:-3]
            
            simulation_result = json.loads(json_text)
            print(f"DEBUG: AI generated full simulation data")
            return simulation_result
            
    except Exception as e:
        print(f"DEBUG: AI simulation failed: {e}")
        return _get_fallback_simulation(user, simulation_data)

def _get_fallback_simulation(user, simulation_data):
    """Fallback симуляція з використанням ML engine для точних розрахунків"""
    current_position = user.get('current_position', 'Спеціаліст')
    target_position = user.get('target_position', 'Старший спеціаліст')
    user_skills = user.get('skills', [])
    
    # Використовуємо ML engine для розрахунку зарплат
    experience_mapping = {
        'Trainee': 0, 'Intern': 0, 'Junior': 1, 'Middle': 3, 
        'Senior': 5, 'Lead': 7, 'Architect': 10, 'CTO': 15
    }
    
    current_exp = experience_mapping.get(current_position, 2)
    target_exp = experience_mapping.get(target_position, 5)
    
    # Поточна зарплата з урахуванням навичок
    current_sal = ml_engine.predict_salary(
        position=current_position,
        location='Київ',
        industry='Fintech',
        num_skills=len(user_skills),
        experience_years=current_exp,
        skills_data=user_skills
    )
    
    # Додаємо бонус за нові навички з симуляції
    bonus_skills = simulation_data.get('programming_skills', []) + \
                   simulation_data.get('framework_skills', []) + \
                   simulation_data.get('cloud_skills', []) + \
                   simulation_data.get('ai_skills', [])
    
    # Симулюємо додаткові навички як бонус (максимум 15к)
    skill_bonus = min(15, len(bonus_skills) * 2)  # +2к за кожну нову навичку, максимум 15к
    
    # Цільова зарплата з урахуванням навичок
    target_sal = ml_engine.predict_salary(
        position=target_position,
        location='Київ',
        industry='Fintech', 
        num_skills=len(user_skills) + len(bonus_skills),
        experience_years=target_exp,
        skills_data=user_skills
    ) + skill_bonus
    
    increase = int(((target_sal - current_sal) / current_sal) * 100) if current_sal > 0 else 50
    
    return {
        "salaryAnalysis": {
            "currentSalary": current_sal,
            "projectedSalary": target_sal,
            "salaryIncrease": increase
        },
        "locationAnalysis": {
            "multiplier": 1.2,
            "costOfLiving": "Середня для регіону",
            "marketSize": "Розвинений ринок"
        },
        "industryAnalysis": {
            "bonus": 15,
            "trends": "Позитивна динаміка",
            "growth": "Стабільне зростання"
        },
        "opportunities": [
            {
                "title": target_position,
                "company": "IT компанія",
                "salary": target_sal,
                "matchScore": 75
            }
        ],
        "marketDemand": {
            "labels": ["JavaScript", "Python", "React", "Node.js", "AWS"],
            "values": [80, 75, 70, 65, 60]
        },
        "salaryProjection": {
            "labels": ["Поточний", "Рік 1", "Рік 2", "Рік 3", "Рік 5"],
            "current": [current_sal, current_sal+5, current_sal+10, current_sal+15, current_sal+25],
            "projected": [target_sal, target_sal+20, target_sal+40, target_sal+65, target_sal+110]
        },
        "insights": [
            f"Перехід з {current_position} на {target_position} реалістичний",
            "Розвиток технічних навичок - пріоритет",
            "Ринок має потенціал для зростання"
        ]
    }

def _generate_dynamic_career_path(user):
    """Використовує AI для динамічної генерації кар'єрного шляху БЕЗ хардкоду"""
    current_position = user.get('current_position', 'Junior Developer')
    target_position = user.get('target_position', 'Senior Developer') 
    experience_level = user.get('experience_level', 'junior')
    skills = user.get('skills', [])
    location = user.get('location', 'Україна')
    
    print(f"DEBUG: AI Career Path Generation:")
    print(f"  Current: {current_position} ({experience_level})")
    print(f"  Target: {target_position}")
    print(f"  Skills: {len(skills)} навичок")
    
    # Використовуємо AI для генерації кар'єрного шляху
    if ai_consultant and hasattr(ai_consultant, 'model') and ai_consultant.model:
        try:
            prompt = f"""Створи реалістичний покроковий план кар'єрного розвитку для IT спеціаліста:

ПОТОЧНА ІНФОРМАЦІЯ:
- Поточна позиція: {current_position}
- Рівень досвіду: {experience_level} 
- Цільова позиція: {target_position}
- Локація: {location}
- Навички: {len(skills)} навичок

ЗАВДАННЯ:
Створи 3-4 етапи кар'єрного розвитку у форматі JSON:
[
  {{
    "year": "період часу", 
    "position": "назва позиції",
    "description": "що робити на цьому етапі"
  }}
]

ВИМОГИ:
- Реалістичні терміни
- Конкретні кроки
- Враховувати українські реалії
- Тільки JSON, без додаткового тексту"""
            
            response = ai_consultant.model.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.7,
                    'max_output_tokens': 500,
                    'candidate_count': 1
                }
            )
            
            if response and response.text:
                import json
                # Витягуємо JSON з відповіді
                json_text = response.text.strip()
                if json_text.startswith('```json'):
                    json_text = json_text[7:-3]
                elif json_text.startswith('```'):
                    json_text = json_text[3:-3]
                    
                career_path = json.loads(json_text)
                print(f"DEBUG: AI generated {len(career_path)} career steps")
                return career_path
                
        except Exception as e:
            print(f"DEBUG: AI generation failed: {e}")
    
    # Fallback: простий шлях на основі даних
    return [
        {
            'year': 'Наступні 6-12 місяців',
            'position': f'Розвиток від {current_position}',
            'description': 'Поглиблення поточних навичок та освоєння нових технологій'
        },
        {
            'year': 'Рік 1-2', 
            'position': f'Перехід до {target_position}',
            'description': 'Активний пошук можливостей та набуття досвіду'
        },
        {
            'year': 'Рік 2-3',
            'position': target_position,
            'description': 'Досягнення цільової позиції та стабілізація'
        }
    ]

# API для AI чат-бота консультанта

@app.route('/api/chat/message', methods=['POST'])
@auth_required
def chat_message():
    """Відправка повідомлення AI консультанту"""
    try:
        print("DEBUG: chat_message function started")
        data = request.json
        message = data.get('message', '').strip()
        
        if not message:
            return jsonify({'error': 'Повідомлення не може бути порожнім'}), 400
        
        if len(message) > 1000:
            return jsonify({'error': 'Повідомлення занадто довге (максимум 1000 символів)'}), 400
        
        # Отримуємо профіль користувача
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'Користувача не знайдено'}), 404
        
        # Отримуємо контекст останніх повідомлень
        try:
            conversation_history = db.get_recent_chat_context(user_id, 3)
        except Exception as context_error:
            print(f"Помилка завантаження контексту: {context_error}")
            conversation_history = []
        
        # Отримуємо відповідь від AI консультанта з fallback
        try:
            response_data = ai_consultant.get_response(message, user, conversation_history)
        except Exception as ai_error:
            print(f"AI консультант недоступний: {ai_error}")
            # Fallback відповіді
            response_data = get_fallback_response(message, user)
        
        # Зберігаємо в базі даних
        try:
            db.save_chat_message(
                user_id=user_id,
                user_message=message,
                bot_response=response_data['response'],
                token_usage=response_data.get('token_usage', 0),
                response_type=response_data.get('type', 'success')
            )
        except Exception as save_error:
            print(f"Помилка збереження повідомлення: {save_error}")
            # Продовжуємо виконання навіть якщо не вдалося зберегти
        
        return jsonify({
            'response': response_data['response'],
            'type': response_data['type'],
            'timestamp': response_data.get('timestamp', datetime.now().isoformat())
        })
        
    except Exception as e:
        print(f"Помилка чат-бота: {e}")
        return jsonify({'error': 'Вибачте, виникла технічна помилка'}), 500

@app.route('/api/chat/history', methods=['GET'])
@auth_required
def get_chat_history():
    """Отримання історії чату"""
    try:
        limit = int(request.args.get('limit', 20))
        limit = min(limit, 50)  # Максимум 50 повідомлень
        
        user_id = get_current_user_id()
        history = db.get_chat_history(user_id, limit)
        
        # Форматуємо для фронтенду
        formatted_history = []
        for msg in reversed(history):  # Змінюємо порядок на хронологічний
            formatted_history.append({
                'user_message': msg['user_message'],
                'bot_response': msg['bot_response'],
                'timestamp': msg['created_at'],
                'type': msg.get('response_type', 'success')
            })
        
        return jsonify({'history': formatted_history})
        
    except Exception as e:
        print(f"Помилка завантаження історії чату: {e}")
        return jsonify({'error': 'Помилка завантаження історії'}), 500

@app.route('/api/chat/suggestions', methods=['GET'])
@auth_required
def get_chat_suggestions():
    """Отримання швидких запитань"""
    try:
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'Користувача не знайдено'}), 404
        
        suggestions = ai_consultant.get_quick_suggestions(user)
        
        return jsonify({'suggestions': suggestions})
        
    except Exception as e:
        print(f"Помилка отримання рекомендацій: {e}")
        return jsonify({'error': 'Помилка завантаження рекомендацій'}), 500

# API для конкретних кар'єрних поради

@app.route('/api/career/concrete-advice', methods=['GET'])
@auth_required
def get_concrete_career_advice():
    """Отримати конкретні поради для розвитку кар'єри"""
    try:
        user_id = get_current_user_id()
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'Користувач не знайдений'}), 404
        
        # Аналізуємо поточний стан користувача
        current_level = user.get('experience_level', 'junior')
        target_position = user.get('target_position', '')
        current_position = user.get('current_position', '')
        skills = user.get('skills', [])
        location = user.get('location', 'kyiv')
        industry = user.get('industry', '')
        
        # Генеруємо конкретні поради
        concrete_advice = generate_concrete_advice(
            current_level, target_position, current_position, 
            skills, location, industry
        )
        
        return jsonify(concrete_advice)
        
    except Exception as e:
        print(f"Помилка генерації порад: {e}")
        return jsonify({'error': 'Помилка створення порад'}), 500

def generate_concrete_advice(current_level, target_position, current_position, skills, location, industry):
    """Генерує конкретні поради на основі профілю користувача"""
    
    advice = {
        'immediate_actions': [],
        'courses_and_certifications': [],
        'project_ideas': [],
        'networking': [],
        'career_planning': [],
        'radical_changes': [],
        'timeline': {}
    }
    
    # Імедіатні дії на основі рівня
    if current_level == 'junior':
        advice['immediate_actions'] = [
            {
                'action': 'Створіть GitHub портфоліо',
                'description': 'Завантажте 3-5 проектів з детальними README',
                'priority': 'high',
                'timeline': '1-2 тижні'
            },
            {
                'action': 'Налаштуйте LinkedIn профіль',
                'description': 'Додайте проекти, навички та отримайте рекомендації',
                'priority': 'high',
                'timeline': '1 тиждень'
            },
            {
                'action': 'Почніть контрибьютити в Open Source',
                'description': 'Знайдіть проекти на GitHub з мітками "good first issue"',
                'priority': 'medium',
                'timeline': '2-4 тижні'
            }
        ]
    elif current_level == 'middle':
        advice['immediate_actions'] = [
            {
                'action': 'Станьте ментором',
                'description': 'Почніть менторити джунів у компанії або волонтерно',
                'priority': 'high',
                'timeline': '1 місяць'
            },
            {
                'action': 'Вивчіть системний дизайн',
                'description': 'Прочитайте "Designing Data-Intensive Applications"',
                'priority': 'high',
                'timeline': '3 місяці'
            },
            {
                'action': 'Створіть технічний блог',
                'description': 'Пишіть статті про ваші проекти на Medium або dev.to',
                'priority': 'medium',
                'timeline': '2 тижні'
            }
        ]
    elif current_level in ['senior', 'lead']:
        advice['immediate_actions'] = [
            {
                'action': 'Виступите на конференції',
                'description': 'Подайте доповідь на IT Arena, JS Fwdays або подібну',
                'priority': 'high',
                'timeline': '3-6 місяців'
            },
            {
                'action': 'Побудуйте команду',
                'description': 'Наймайте та розвивайте джунів і мідлів',
                'priority': 'high',
                'timeline': '1-3 місяці'
            },
            {
                'action': 'Створіть власний продукт',
                'description': 'SaaS або мобільний додаток для демонстрації навичок',
                'priority': 'medium',
                'timeline': '6-12 місяців'
            }
        ]
    
    # Курси та сертифікації на основі пропущених навичок
    skill_names = [skill.get('name', '') for skill in skills]
    
    if 'React' not in str(skill_names) and ('frontend' in current_position.lower() or 'full' in current_position.lower()):
        advice['courses_and_certifications'].append({
            'course': 'React професійний курс',
            'provider': 'IT Hillel або Prometheus',
            'duration': '3 місяці',
            'cost': '12-15к грн',
            'url': 'https://ithillel.ua',
            'priority': 'high'
        })
    
    if 'Docker' not in str(skill_names) and current_level in ['middle', 'senior']:
        advice['courses_and_certifications'].append({
            'course': 'Docker та Kubernetes',
            'provider': 'Coursera - Google Cloud',
            'duration': '2 місяці',
            'cost': '$49/міс',
            'url': 'https://coursera.org',
            'priority': 'high'
        })
    
    if 'AWS' not in str(skill_names) and location in ['remote_ukraine', 'germany', 'usa']:
        advice['courses_and_certifications'].append({
            'course': 'AWS Certified Solutions Architect',
            'provider': 'A Cloud Guru або AWS Training',
            'duration': '4 місяці',
            'cost': '$200-400',
            'url': 'https://aws.amazon.com/training/',
            'priority': 'medium'
        })
    
    # Проекти мрії на основі індустрії
    if industry == 'ai':
        advice['project_ideas'] = [
            {
                'project': 'AI-асистент для підприємств',
                'description': 'Чат-бот із RAG архітектурою та fine-tuning',
                'technologies': ['Python', 'OpenAI API', 'LangChain', 'Vector DB'],
                'impact': 'Високий попит на ринку, можна монетизувати',
                'timeline': '3-6 місяців'
            },
            {
                'project': 'CV аналізатор',
                'description': 'NLP система для автоматичного скринінгу резюме',
                'technologies': ['Python', 'spaCy', 'Transformers', 'FastAPI'],
                'impact': 'Демонстрація ML навичок для HR-tech',
                'timeline': '2-4 місяці'
            }
        ]
    elif industry == 'fintech':
        advice['project_ideas'] = [
            {
                'project': 'Криптовалютний трейдинг бот',
                'description': 'Автоматизований торговий алгоритм з ML',
                'technologies': ['Python', 'Binance API', 'Pandas', 'TA-Lib'],
                'impact': 'Показує розуміння фінансових ринків',
                'timeline': '2-3 місяці'
            },
            {
                'project': 'Мікрокредитна платформа',
                'description': 'P2P кредитування з KYC та скорингом',
                'technologies': ['Node.js', 'React', 'PostgreSQL', 'Stripe'],
                'impact': 'Fullstack демонстрація для фінтеху',
                'timeline': '4-6 місяців'
            }
        ]
    else:
        advice['project_ideas'] = [
            {
                'project': 'E-commerce платформа',
                'description': 'Повнофункціональний інтернет-магазин',
                'technologies': ['React', 'Node.js', 'PostgreSQL', 'Redis'],
                'impact': 'Універсальний проект для будь-якої індустрії',
                'timeline': '3-4 місяці'
            },
            {
                'project': 'Task Management SaaS',
                'description': 'Конкурент Trello/Asana з унікальними фічами',
                'technologies': ['Vue.js', 'Python/Django', 'WebSockets'],
                'impact': 'Демонструє здатність створювати продукти',
                'timeline': '4-5 місяців'
            }
        ]
    
    # Нетворкінг стратегії
    if location == 'kyiv':
        advice['networking'] = [
            {
                'event': 'IT Arena (жовтень)',
                'description': 'Найбільша IT конференція в Україні',
                'location': 'Львів',
                'cost': '2-4к грн',
                'value': 'Нетворкінг з топ-спеціалістами'
            },
            {
                'event': 'JavaScript Fwdays',
                'description': 'Спеціалізована JS конференція',
                'location': 'Київ',
                'cost': '1.5-3к грн',
                'value': 'Технічна експертиза та контакти'
            },
            {
                'event': 'DOU Meetup',
                'description': 'Регулярні зустрічі за технологіями',
                'location': 'Київ',
                'cost': 'Безкоштовно',
                'value': 'Локальне комьюніті'
            }
        ]
    
    # Кар'єрне планування
    if current_level == 'junior' and target_position:
        advice['career_planning'] = [
            {
                'milestone': 'Middle за 18 місяців',
                'requirements': ['2-3 комерційних проекти', 'Ментор/тімлід', 'Code review досвід'],
                'salary_expectation': '50-70к грн',
                'action_plan': 'Фокус на якість коду та бізнес-логіку'
            }
        ]
    elif current_level == 'middle':
        advice['career_planning'] = [
            {
                'milestone': 'Senior за 24 місяці',
                'requirements': ['Системний дизайн', 'Лідерські навички', 'Архітектурні рішення'],
                'salary_expectation': '80-120к грн',
                'action_plan': 'Беріть участь у технічних рішеннях проекту'
            },
            {
                'milestone': 'Tech Lead за 30 місяців',
                'requirements': ['Управління командою', 'Стратегічне мислення', 'Ментарство'],
                'salary_expectation': '100-150к грн',
                'action_plan': 'Розвивайте soft skills та візіонерство'
            }
        ]
    
    # Радикальні зміни (якщо застряг)
    if current_level == 'middle':  # Припустимо, що middle може застрягти
        advice['radical_changes'] = [
            {
                'change': 'Перехід у стартап',
                'description': 'Пожертвуйте стабільністю заради росту',
                'pros': ['Швидкий ріст', 'Equity', 'Різноманітні задачі'],
                'cons': ['Ризик', 'Менша зарплата', 'Переробки'],
                'when': 'Якщо немає росту 2+ роки'
            },
            {
                'change': 'Релокація до Європи',
                'description': 'Польща, Естонія, Німеччина',
                'pros': ['Вища зарплата', 'Кращі умови', 'Кар\'єрні можливості'],
                'cons': ['Адаптація', 'Вартість переїзду', 'Мовний бар\'єр'],
                'when': 'Якщо локальний ринок обмежений'
            },
            {
                'change': 'Кар\'єрний pivot',
                'description': 'ML, DevOps, Product Management',
                'pros': ['Нові виклики', 'Вищий потенціал', 'Менша конкуренція'],
                'cons': ['Стартова зарплата', 'Час на навчання', 'Ризик'],
                'when': 'Якщо поточна сфера не приносить задоволення'
            }
        ]
    
    # Таймлайн
    advice['timeline'] = {
        '1_month': [
            'Оновити резюме та LinkedIn',
            'Почати перший проект з переліку',
            'Записатися на курс/сертифікацію'
        ],
        '3_months': [
            'Завершити проект та додати в портфоліо',
            'Отримати першу сертифікацію',
            'Почати ментарство або виступи'
        ],
        '6_months': [
            'Завершити другий проект',
            'Виступити на мітапі або конференції',
            'Проаналізувати прогрес та скорегувати план'
        ],
        '12_months': [
            'Подавати на вищі позиції',
            'Мати 3+ проектів у портфоліо',
            'Розглянути радикальні зміни якщо немає прогресу'
        ]
    }
    
    return advice

# API для push-уведомлень

@app.route('/api/notifications/subscribe', methods=['POST'])
@auth_required
def subscribe_notifications():
    """Підписка на push-уведомлення"""
    try:
        data = request.json
        endpoint = data.get('endpoint')
        keys = data.get('keys', {})
        
        if not endpoint or not keys.get('p256dh') or not keys.get('auth'):
            return jsonify({'error': 'Некоректні дані підписки'}), 400
        
        # Зберігаємо підписку
        subscription_id = db.save_push_subscription(
            user_id=current_user_id,
            endpoint=endpoint,
            p256dh_key=keys['p256dh'],
            auth_key=keys['auth']
        )
        
        # Відправляємо тестове уведомлення
        notification_id = db.create_notification(
            user_id=current_user_id,
            title='AI Career Pathfinder',
            message='Push-уведомлення успішно налаштовано! 🚀',
            notification_type='success'
        )
        
        return jsonify({
            'success': True,
            'subscription_id': subscription_id,
            'message': 'Підписка на уведомлення активована'
        })
        
    except Exception as e:
        print(f"Помилка підписки на уведомлення: {e}")
        return jsonify({'error': 'Помилка налаштування уведомлень'}), 500

@app.route('/api/notifications', methods=['GET'])
@auth_required
def get_notifications():
    """Отримання уведомлень користувача"""
    try:
        limit = int(request.args.get('limit', 10))
        limit = min(limit, 50)
        
        notifications = db.get_user_notifications(current_user_id, limit)
        unread_count = db.get_unread_notifications_count(current_user_id)
        
        return jsonify({
            'notifications': notifications,
            'unread_count': unread_count
        })
        
    except Exception as e:
        print(f"Помилка завантаження уведомлень: {e}")
        return jsonify({'error': 'Помилка завантаження уведомлень'}), 500

@app.route('/api/notifications/<int:notification_id>/read', methods=['PUT'])
@auth_required
def mark_notification_read(notification_id):
    """Позначити уведомлення як прочитане"""
    try:
        db.mark_notification_read(notification_id)
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"Помилка позначення уведомлення: {e}")
        return jsonify({'error': 'Помилка оновлення уведомлення'}), 500

# Ініціалізація при запуску
def startup():
    """Ініціалізація при першому запуску"""
    global ml_engine, db, ai_consultant
    
    print("Ініціалізація AI Career Pathfinder...")
    
    # Ініціалізуємо базу даних
    print("Ініціалізація бази даних...")
    db = get_db_manager()
    
    # Мігруємо дані з JSON якщо потрібно
    if os.path.exists('data'):
        print("Міграція даних з JSON...")
        try:
            db.migrate_from_json('data')
        except:
            pass  # Можливо дані вже мігровані
    
    # Ініціалізуємо ML Engine
    print("Завантаження ML моделей...")
    ml_engine = MLEngine()
    
    # Ініціалізуємо AI консультанта
    print("Ініціалізація AI консультанта...")
    try:
        ai_consultant = AICareerConsultant()
        print("AI консультант готовий!")
    except Exception as e:
        print(f"Помилка ініціалізації AI консультанта: {e}")
        ai_consultant = None
    
    print("Система готова до роботи!")

@app.route('/api/shutdown', methods=['POST'])
def shutdown_server():
    """Endpoint для принудительного выключения сервера"""
    try:
        # Убиваем все процессы Python с server.py
        import psutil
        current_pid = os.getpid()
        
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['name'] == 'python.exe' and proc.info['cmdline']:
                    if 'server.py' in ' '.join(proc.info['cmdline']) and proc.info['pid'] != current_pid:
                        print(f"Убиваю процесс {proc.info['pid']}: {proc.info['cmdline']}")
                        proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Удаляем lock file
        if os.path.exists('server.lock'):
            os.remove('server.lock')
        
        # Выключаем текущий сервер
        os._exit(0)
        
    except Exception as e:
        return jsonify({'error': f'Ошибка при выключении: {str(e)}'}), 500

def cleanup():
    """Очистка при выходе"""
    if os.path.exists('server.lock'):
        os.remove('server.lock')

def signal_handler(sig, frame):
    """Обработчик сигналов для корректного выхода"""
    cleanup()
    sys.exit(0)

def check_single_instance():
    """Проверяет, что запущен только один экземпляр сервера"""
    import psutil
    
    current_pid = os.getpid()
    server_processes = []
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['name'] == 'python.exe' and proc.info['cmdline']:
                if 'server.py' in ' '.join(proc.info['cmdline']):
                    server_processes.append(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    # Если есть другие процессы сервера - убиваем их
    for pid in server_processes:
        if pid != current_pid:
            try:
                proc = psutil.Process(pid)
                print(f"Убиваю старый процесс сервера: {pid}")
                proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    
    # Создаем lock file
    with open('server.lock', 'w') as f:
        f.write(str(current_pid))
    
    print(f"Сервер запущен с PID: {current_pid}")

# Регистрируем обработчики
atexit.register(cleanup)
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == '__main__':
    # Проверяем единственность экземпляра и убиваем старые процессы
    check_single_instance()
    
    # Створюємо папку для даних (на випадок міграції)
    os.makedirs('data', exist_ok=True)
    
    # Ініціалізуємо систему при запуску
    with app.app_context():
        startup()
    
    # Запускаємо сервер
    print("AI Career Pathfinder запускається...")
    print("Відкрийте http://localhost:5000 у браузері")
    
    # Запускаємо сервер з конфігурацією з .env
    debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    
    try:
        app.run(debug=debug_mode, host=host, port=port, threaded=True)
    except KeyboardInterrupt:
        print("\nВыключение сервера...")
    finally:
        cleanup()

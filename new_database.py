#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Створення нової бази даних з правильними зарплатами
"""

import sqlite3
import json
import os

# Видаляємо стару базу
if os.path.exists('career_pathfinder.db'):
    os.remove('career_pathfinder.db')

# Створюємо нову
conn = sqlite3.connect('career_pathfinder.db')
conn.execute('PRAGMA foreign_keys = ON')

# Таблиця користувачів
conn.execute("""
    CREATE TABLE users (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        first_name TEXT,
        last_name TEXT,
        current_position TEXT,
        target_position TEXT,
        experience_level TEXT DEFAULT 'junior',
        location TEXT DEFAULT 'kyiv',
        industry TEXT DEFAULT 'it',
        expected_salary TEXT,
        skills TEXT DEFAULT '[]',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

# Таблиця позицій з РЕАЛІСТИЧНИМИ зарплатами для України
conn.execute("""
    CREATE TABLE positions (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        experience_years INTEGER NOT NULL,
        salary_min INTEGER NOT NULL,
        salary_max INTEGER NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

# Реалістичні зарплати для України 2025
positions = [
    ('trainee', 'Trainee', 0, 8, 15),
    ('intern', 'Intern', 0, 8, 15),
    ('junior-developer', 'Junior Developer', 1, 15, 25),
    ('junior-frontend', 'Junior Frontend Developer', 1, 15, 25),
    ('junior-backend', 'Junior Backend Developer', 1, 15, 25),
    ('middle-developer', 'Middle Developer', 3, 30, 50),
    ('middle-frontend', 'Middle Frontend Developer', 3, 30, 45),
    ('middle-backend', 'Middle Backend Developer', 3, 30, 50),
    ('senior-developer', 'Senior Developer', 5, 50, 80),
    ('senior-frontend', 'Senior Frontend Developer', 5, 45, 70),
    ('senior-backend', 'Senior Backend Developer', 5, 50, 80),
    ('tech-lead', 'Tech Lead', 7, 70, 100),
    ('team-lead', 'Team Lead', 6, 65, 95),
    ('architect', 'Solutions Architect', 8, 80, 120),
    ('principal', 'Principal Engineer', 10, 90, 130),
    ('fullstack-developer', 'Full Stack Developer', 3, 35, 60),
    ('devops-engineer', 'DevOps Engineer', 4, 40, 70),
    ('qa-engineer', 'QA Engineer', 2, 20, 40),
    ('qa-lead', 'QA Lead', 5, 45, 70),
    ('ml-engineer', 'ML Engineer', 4, 50, 90),
    ('data-scientist', 'Data Scientist', 4, 45, 80),
    ('product-manager', 'Product Manager', 5, 55, 90),
    ('cto', 'CTO', 10, 100, 200),
    ('freelancer', 'Freelancer', 2, 25, 60)
]

for pos_id, title, exp, sal_min, sal_max in positions:
    conn.execute(
        "INSERT INTO positions (id, title, experience_years, salary_min, salary_max) VALUES (?, ?, ?, ?, ?)",
        (pos_id, title, exp, sal_min, sal_max)
    )

# Інші таблиці
conn.execute("""
    CREATE TABLE job_recommendations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        company TEXT NOT NULL,
        salary_min INTEGER NOT NULL,
        salary_max INTEGER NOT NULL,
        location TEXT NOT NULL,
        required_skills TEXT,
        match_percentage INTEGER DEFAULT 70,
        is_active INTEGER DEFAULT 1
    )
""")

# Додаємо реалістичні вакансії
jobs = [
    ('Junior Python Developer', 'SoftServe', 18, 25, 'Львів', '["Python", "Django"]', 85),
    ('Trainee Frontend', 'EPAM', 10, 15, 'Київ', '["HTML", "CSS", "JavaScript"]', 90),
    ('Junior React Developer', 'Grammarly', 20, 30, 'Київ', '["React", "JavaScript"]', 80),
    ('Middle Full-Stack', 'GlobalLogic', 35, 50, 'Київ', '["JavaScript", "Node.js", "React"]', 75),
    ('QA Trainee', 'Luxoft', 8, 12, 'Київ', '["Testing", "Manual QA"]', 95),
    ('Junior DevOps', 'Reface', 25, 35, 'Київ', '["Docker", "Linux"]', 70),
    ('Middle Backend Developer', 'MacPaw', 40, 60, 'Київ', '["Python", "PostgreSQL", "REST API"]', 85),
    ('Senior Frontend', 'Ajax Systems', 55, 80, 'Київ', '["React", "TypeScript", "Redux"]', 75)
]

for title, company, sal_min, sal_max, location, skills, match in jobs:
    conn.execute(
        "INSERT INTO job_recommendations (title, company, salary_min, salary_max, location, required_skills, match_percentage) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (title, company, sal_min, sal_max, location, skills, match)
    )

conn.execute("""
    CREATE TABLE courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        duration TEXT NOT NULL,
        level TEXT DEFAULT 'beginner',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

# Створюємо тестового користувача
user_id = 'test-user-123'
conn.execute("""
    INSERT INTO users (id, email, password, first_name, last_name, current_position, target_position, experience_level, skills)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", (
    user_id, 
    'test@example.com', 
    'test123',
    'Test',
    'User',
    'Junior Developer',
    'Senior Developer',
    'junior',
    json.dumps([
        {'name': 'Python', 'level': 70},
        {'name': 'JavaScript', 'level': 60},
        {'name': 'React', 'level': 50},
        {'name': 'Docker', 'level': 40}
    ])
))

conn.commit()
conn.close()

print("OK: Nova baza danykh stvorena z realistychnymy zarplatamy!")
print("   Trainee/Intern: 8-15k grn")  
print("   Junior: 15-25k grn")
print("   Middle: 30-50k grn") 
print("   Senior: 50-80k grn")
print("   Tech Lead: 70-100k grn")
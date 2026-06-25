#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sqlite3
import json
import hashlib
import secrets

# Створюємо чисту базу
conn = sqlite3.connect('career_pathfinder.db')

# Основні таблиці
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

conn.execute("""
    CREATE TABLE courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        duration TEXT NOT NULL,
        level TEXT DEFAULT 'beginner'
    )
""")

# Реалістичні позиції з правильними зарплатами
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
    ('principal', 'Principal Engineer', 10, 90, 130)
]

for pos in positions:
    conn.execute("INSERT INTO positions VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)", pos)

# Реалістичні вакансії
jobs = [
    ('Trainee Frontend', 'EPAM', 10, 15, 'Київ', '["HTML", "CSS", "JavaScript"]', 90),
    ('Junior Python Developer', 'SoftServe', 18, 25, 'Львів', '["Python", "Django"]', 85),
    ('Junior React Developer', 'Grammarly', 20, 30, 'Київ', '["React", "JavaScript"]', 80),
    ('QA Trainee', 'Luxoft', 8, 12, 'Київ', '["Testing", "Manual QA"]', 95),
    ('Middle Full-Stack', 'GlobalLogic', 35, 50, 'Київ', '["JavaScript", "Node.js", "React"]', 75),
    ('Senior Frontend', 'Ajax Systems', 55, 80, 'Київ', '["React", "TypeScript", "Redux"]', 75)
]

for job in jobs:
    conn.execute("INSERT INTO job_recommendations (title, company, salary_min, salary_max, location, required_skills, match_percentage) VALUES (?, ?, ?, ?, ?, ?, ?)", job)

# 10 тестових користувачів
test_users = [
    ('user1@test.com', 'Test', 'User1', 'Trainee', 'Junior Developer', 'trainee'),
    ('user2@test.com', 'Test', 'User2', 'Junior Developer', 'Middle Developer', 'junior'), 
    ('user3@test.com', 'Test', 'User3', 'Middle Developer', 'Senior Developer', 'middle'),
    ('user4@test.com', 'Test', 'User4', 'Senior Developer', 'Tech Lead', 'senior'),
    ('user5@test.com', 'Test', 'User5', 'Junior Frontend Developer', 'Senior Frontend Developer', 'junior'),
    ('user6@test.com', 'Test', 'User6', 'Junior Backend Developer', 'Senior Backend Developer', 'junior'),
    ('user7@test.com', 'Test', 'User7', 'Middle Frontend Developer', 'Tech Lead', 'middle'),
    ('user8@test.com', 'Test', 'User8', 'Senior Backend Developer', 'Solutions Architect', 'senior'),
    ('user9@test.com', 'Test', 'User9', 'Tech Lead', 'Solutions Architect', 'senior'),
    ('user10@test.com', 'Test', 'User10', 'Solutions Architect', 'Principal Engineer', 'expert')
]

for i, (email, fname, lname, curr_pos, target_pos, level) in enumerate(test_users):
    user_id = f'user-{i+1}'
    password = hashlib.sha256('test123'.encode()).hexdigest()
    
    skills = [
        {'name': 'Python', 'level': 50 + i*5},
        {'name': 'JavaScript', 'level': 40 + i*5},
        {'name': 'React', 'level': 30 + i*5}
    ]
    
    conn.execute("""
        INSERT INTO users (id, email, password, first_name, last_name, current_position, target_position, experience_level, skills)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, email, password, fname, lname, curr_pos, target_pos, level, json.dumps(skills)))

conn.commit()
conn.close()

print("Database created successfully!")
print("10 test users created:")
for email, _, _, curr, target, level in test_users:
    print(f"  {email}: {curr} -> {target} ({level})")
print("\nLogin: user1@test.com, Password: test123")
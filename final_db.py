#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sqlite3
import json
import hashlib
import os

# Видаляємо стару базу
if os.path.exists('career_pathfinder.db'):
    os.remove('career_pathfinder.db')

# Створюємо нову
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

# Позиції з підвищеними зарплатами для Senior+
positions = [
    ('trainee', 'Trainee', 0, 8, 15),
    ('intern', 'Intern', 0, 8, 15),
    ('junior-developer', 'Junior Developer', 1, 15, 28),
    ('junior-frontend', 'Junior Frontend Developer', 1, 15, 25),
    ('junior-backend', 'Junior Backend Developer', 1, 15, 28),
    ('middle-developer', 'Middle Developer', 3, 30, 55),
    ('middle-frontend', 'Middle Frontend Developer', 3, 28, 50),
    ('middle-backend', 'Middle Backend Developer', 3, 32, 58),
    ('senior-developer', 'Senior Developer', 5, 55, 120),  # Підвищено макс
    ('senior-frontend', 'Senior Frontend Developer', 5, 50, 100),  # Підвищено макс
    ('senior-backend', 'Senior Backend Developer', 5, 60, 130),  # Підвищено макс  
    ('tech-lead', 'Tech Lead', 7, 80, 150),  # Підвищено
    ('team-lead', 'Team Lead', 6, 75, 130),  # Підвищено
    ('architect', 'Solutions Architect', 8, 100, 200),  # Підвищено
    ('principal', 'Principal Engineer', 10, 120, 250),  # Підвищено
    ('cto', 'CTO', 12, 150, 350),  # Додано
    ('freelancer', 'Freelancer', 3, 40, 150)  # Додано
]

for pos in positions:
    conn.execute("INSERT INTO positions VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)", pos)

# Вакансії з різними рівнями зарплат
jobs = [
    ('Trainee Frontend', 'EPAM', 10, 15, 'Київ', '["HTML", "CSS", "JavaScript"]', 90),
    ('Junior Python Developer', 'SoftServe', 18, 25, 'Львів', '["Python", "Django"]', 85),
    ('Junior React Developer', 'Grammarly', 20, 30, 'Київ', '["React", "JavaScript"]', 80),
    ('Middle Full-Stack', 'GlobalLogic', 35, 50, 'Київ', '["JavaScript", "Node.js", "React"]', 75),
    ('Senior Backend Developer', 'Preply', 65, 110, 'Київ', '["Python", "PostgreSQL", "Microservices"]', 85),
    ('Senior Frontend Engineer', 'MacPaw', 70, 120, 'Київ', '["React", "TypeScript", "GraphQL"]', 80),
    ('Tech Lead', 'Ajax Systems', 90, 140, 'Київ', '["Leadership", "Architecture", "React"]', 70),
    ('Solutions Architect', 'Reface', 110, 180, 'Київ', '["System Design", "AWS", "Microservices"]', 65)
]

for job in jobs:
    conn.execute("INSERT INTO job_recommendations (title, company, salary_min, salary_max, location, required_skills, match_percentage) VALUES (?, ?, ?, ?, ?, ?, ?)", job)

# 10 тестових користувачів з різними профілями
test_users = [
    ('user1@test.com', 'Alex', 'Trainee', 'Trainee', 'Junior Developer', 'trainee', 
     [{'name': 'HTML', 'level': 60}, {'name': 'CSS', 'level': 50}, {'name': 'JavaScript', 'level': 40}]),
    
    ('user2@test.com', 'Maria', 'Junior', 'Junior Developer', 'Middle Developer', 'junior',
     [{'name': 'Python', 'level': 70}, {'name': 'Django', 'level': 60}, {'name': 'PostgreSQL', 'level': 50}]),
     
    ('user3@test.com', 'Dmitro', 'Middle', 'Middle Developer', 'Senior Developer', 'middle',
     [{'name': 'JavaScript', 'level': 80}, {'name': 'React', 'level': 75}, {'name': 'Node.js', 'level': 70}]),
     
    ('user4@test.com', 'Anna', 'Senior', 'Senior Developer', 'Tech Lead', 'senior',
     [{'name': 'Python', 'level': 90}, {'name': 'System Design', 'level': 75}, {'name': 'Leadership', 'level': 60}]),
     
    ('user5@test.com', 'Ivan', 'Frontend', 'Junior Frontend Developer', 'Senior Frontend Developer', 'junior',
     [{'name': 'React', 'level': 65}, {'name': 'TypeScript', 'level': 55}, {'name': 'CSS', 'level': 80}]),
     
    ('user6@test.com', 'Olga', 'Backend', 'Junior Backend Developer', 'Senior Backend Developer', 'junior',
     [{'name': 'Java', 'level': 70}, {'name': 'Spring', 'level': 60}, {'name': 'MySQL', 'level': 65}]),
     
    ('user7@test.com', 'Sergiy', 'FullStack', 'Middle Developer', 'Tech Lead', 'middle',
     [{'name': 'JavaScript', 'level': 85}, {'name': 'React', 'level': 80}, {'name': 'Node.js', 'level': 75}]),
     
    ('user8@test.com', 'Karina', 'Architect', 'Senior Backend Developer', 'Solutions Architect', 'senior',
     [{'name': 'System Design', 'level': 85}, {'name': 'AWS', 'level': 80}, {'name': 'Microservices', 'level': 85}]),
     
    ('user9@test.com', 'Andriy', 'Lead', 'Tech Lead', 'Solutions Architect', 'expert',
     [{'name': 'Leadership', 'level': 90}, {'name': 'Architecture', 'level': 85}, {'name': 'Strategy', 'level': 80}]),
     
    ('user10@test.com', 'Oksana', 'CTO', 'Solutions Architect', 'CTO', 'expert',
     [{'name': 'Strategy', 'level': 95}, {'name': 'Leadership', 'level': 95}, {'name': 'Business', 'level': 90}])
]

for i, (email, fname, lname, curr_pos, target_pos, level, skills) in enumerate(test_users):
    user_id = f'user-{i+1}'
    password = hashlib.sha256('test123'.encode()).hexdigest()
    
    conn.execute("""
        INSERT INTO users (id, email, password, first_name, last_name, current_position, target_position, experience_level, skills)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, email, password, fname, lname, curr_pos, target_pos, level, json.dumps(skills)))

conn.commit()
conn.close()

print("Final database created!")
print("10 test users with realistic salaries:")
print("  Senior Developer: 55-120k UAH")
print("  Tech Lead: 80-150k UAH") 
print("  Solutions Architect: 100-200k UAH")
print("  Principal Engineer: 120-250k UAH")
print("")
print("Test users:")
for email, fname, _, curr, target, level, _ in test_users:
    print(f"  {email}: {curr} -> {target} ({level})")
print("\nLogin with any user: password is 'test123'")
#!/usr/bin/env python3
import sqlite3
import json

conn = sqlite3.connect('career_pathfinder.db')
cursor = conn.cursor()

# Check user1 data
cursor.execute('SELECT email, skills, current_position, target_position FROM users WHERE email=?', ('user1@test.com',))
result = cursor.fetchone()

if result:
    email, skills, current_pos, target_pos = result
    print(f"Email: {email}")
    print(f"Current position: {current_pos}")
    print(f"Target position: {target_pos}")
    print(f"Skills data (raw): {skills}")
    
    if skills:
        try:
            parsed_skills = json.loads(skills)
            print(f"Parsed skills: {parsed_skills}")
            print(f"Number of skills: {len(parsed_skills)}")
        except json.JSONDecodeError as e:
            print(f"Error parsing skills JSON: {e}")
    else:
        print("No skills data found")
else:
    print("User not found")

conn.close()
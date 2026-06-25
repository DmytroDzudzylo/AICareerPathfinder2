#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для заповнення бази даних різноманітними користувачами
"""

from database import get_db_manager
import hashlib
import time
from datetime import datetime
import random

def hash_password(password):
    """Хешування пароля"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_diverse_users():
    """Створює 10 різноманітних користувачів з різними кар'єрними шляхами"""
    
    db = get_db_manager()
    
    # Різні набори навичок для різних типів користувачів
    skill_sets = {
        'frontend_junior': [
            {'name': 'HTML', 'level': 85},
            {'name': 'CSS', 'level': 80},
            {'name': 'JavaScript', 'level': 65},
            {'name': 'React', 'level': 45},
        ],
        'backend_junior': [
            {'name': 'Python', 'level': 70},
            {'name': 'SQL', 'level': 60},
            {'name': 'Flask', 'level': 50},
            {'name': 'PostgreSQL', 'level': 55},
        ],
        'fullstack_middle': [
            {'name': 'JavaScript', 'level': 80},
            {'name': 'TypeScript', 'level': 75},
            {'name': 'React', 'level': 85},
            {'name': 'Node.js', 'level': 75},
            {'name': 'MongoDB', 'level': 70},
            {'name': 'Docker', 'level': 65},
        ],
        'devops_middle': [
            {'name': 'Docker', 'level': 85},
            {'name': 'Kubernetes', 'level': 75},
            {'name': 'AWS', 'level': 80},
            {'name': 'CI/CD', 'level': 85},
            {'name': 'Python', 'level': 70},
            {'name': 'Terraform', 'level': 70},
        ],
        'senior_backend': [
            {'name': 'Python', 'level': 95},
            {'name': 'Django', 'level': 90},
            {'name': 'PostgreSQL', 'level': 85},
            {'name': 'Redis', 'level': 80},
            {'name': 'Docker', 'level': 75},
            {'name': 'AWS', 'level': 70},
            {'name': 'System Design', 'level': 85},
        ],
        'senior_frontend': [
            {'name': 'JavaScript', 'level': 95},
            {'name': 'TypeScript', 'level': 90},
            {'name': 'React', 'level': 95},
            {'name': 'Vue.js', 'level': 85},
            {'name': 'Next.js', 'level': 85},
            {'name': 'Webpack', 'level': 80},
            {'name': 'Performance Optimization', 'level': 85},
        ],
        'ml_specialist': [
            {'name': 'Python', 'level': 90},
            {'name': 'Machine Learning', 'level': 85},
            {'name': 'TensorFlow', 'level': 80},
            {'name': 'PyTorch', 'level': 75},
            {'name': 'Data Science', 'level': 85},
            {'name': 'Pandas', 'level': 90},
            {'name': 'NumPy', 'level': 90},
        ],
        'mobile_developer': [
            {'name': 'React Native', 'level': 85},
            {'name': 'Flutter', 'level': 75},
            {'name': 'JavaScript', 'level': 80},
            {'name': 'TypeScript', 'level': 75},
            {'name': 'iOS Development', 'level': 70},
            {'name': 'Android Development', 'level': 70},
        ],
        'team_lead': [
            {'name': 'Лідерство', 'level': 90},
            {'name': 'Управління проектами', 'level': 85},
            {'name': 'Python', 'level': 85},
            {'name': 'JavaScript', 'level': 80},
            {'name': 'System Design', 'level': 90},
            {'name': 'Docker', 'level': 75},
            {'name': 'Комунікація', 'level': 95},
        ],
        'architect': [
            {'name': 'System Design', 'level': 95},
            {'name': 'Architecture', 'level': 95},
            {'name': 'AWS', 'level': 85},
            {'name': 'Kubernetes', 'level': 80},
            {'name': 'Python', 'level': 85},
            {'name': 'Java', 'level': 80},
            {'name': 'Лідерство', 'level': 85},
        ]
    }
    
    # Дані користувачів
    users_data = [
        {
            'email': 'ivan.petrenko@gmail.com',
            'password': 'junior2024',
            'first_name': 'Іван',
            'last_name': 'Петренко',
            'current_position': 'Junior Frontend Developer',
            'experience_level': 'junior',
            'location': 'kyiv',
            'industry': 'ecommerce',
            'expected_salary': '25000',
            'skills': skill_sets['frontend_junior'],
            'career_goals': [
                'Стати Middle Frontend Developer за 1.5 роки',
                'Вивчити React на професійному рівні',
                'Отримати зарплату 50000 грн'
            ],
            'description': 'Junior прагне до Middle'
        },
        {
            'email': 'maria.kovalenko@gmail.com',
            'password': 'backend2024',
            'first_name': 'Марія',
            'last_name': 'Коваленко',
            'current_position': 'Junior Backend Developer',
            'experience_level': 'junior',
            'location': 'lviv',
            'industry': 'fintech',
            'expected_salary': '30000',
            'skills': skill_sets['backend_junior'],
            'career_goals': [
                'Перейти на позицію Middle Backend за 2 роки',
                'Освоїти мікросервісну архітектуру',
                'Працювати у міжнародній компанії'
            ],
            'description': 'Junior Backend хоче рости'
        },
        {
            'email': 'oleksandr.shevchenko@gmail.com',
            'password': 'fullstack2024',
            'first_name': 'Олександр',
            'last_name': 'Шевченко',
            'current_position': 'Middle Fullstack Developer',
            'experience_level': 'middle',
            'location': 'kharkiv',
            'industry': 'saas',
            'expected_salary': '55000',
            'skills': skill_sets['fullstack_middle'],
            'career_goals': [
                'Стати Senior Fullstack Developer',
                'Вивчити архітектурні патерни',
                'Отримати досвід технічного лідерства'
            ],
            'description': 'Middle Fullstack до Senior'
        },
        {
            'email': 'natalia.bondarenko@gmail.com',
            'password': 'devops2024',
            'first_name': 'Наталія',
            'last_name': 'Бондаренко',
            'current_position': 'Middle DevOps Engineer',
            'experience_level': 'middle',
            'location': 'dnipro',
            'industry': 'banking',
            'expected_salary': '65000',
            'skills': skill_sets['devops_middle'],
            'career_goals': [
                'Стати Senior DevOps Engineer',
                'Отримати сертифікації AWS',
                'Впровадити автоматизацію на 100%'
            ],
            'description': 'DevOps Middle росте далі'
        },
        {
            'email': 'andrii.melnyk@gmail.com',
            'password': 'senior2024',
            'first_name': 'Андрій',
            'last_name': 'Мельник',
            'current_position': 'Senior Backend Developer',
            'experience_level': 'senior',
            'location': 'kyiv',
            'industry': 'fintech',
            'expected_salary': '95000',
            'skills': skill_sets['senior_backend'],
            'career_goals': [
                'Перейти на позицію Tech Lead',
                'Побудувати власну команду',
                'Впровадити нові технології в проект'
            ],
            'description': 'Senior Backend до Tech Lead'
        },
        {
            'email': 'oksana.kravchuk@gmail.com',
            'password': 'frontend2024',
            'first_name': 'Оксана',
            'last_name': 'Кравчук',
            'current_position': 'Senior Frontend Developer',
            'experience_level': 'senior',
            'location': 'odesa',
            'industry': 'gaming',
            'expected_salary': '85000',
            'skills': skill_sets['senior_frontend'],
            'career_goals': [
                'Перехід у Mobile Development',
                'Вивчити React Native та Flutter',
                'Зберегти рівень зарплати при зміні напрямку'
            ],
            'description': 'Senior Frontend змінює напрямок'
        },
        {
            'email': 'dmytro.lysenko@gmail.com',
            'password': 'downgrade2024',
            'first_name': 'Дмитро',
            'last_name': 'Лисенко',
            'current_position': 'Tech Lead',
            'experience_level': 'lead',
            'location': 'remote',
            'industry': 'ai',
            'expected_salary': '75000',
            'skills': skill_sets['team_lead'],
            'career_goals': [
                'Повернутися до Senior Developer',
                'Більше кодити, менше менеджменту',
                'Work-life balance покращити'
            ],
            'description': 'Tech Lead хоче даунгрейд'
        },
        {
            'email': 'yulia.tkachenko@gmail.com',
            'password': 'mlspec2024',
            'first_name': 'Юлія',
            'last_name': 'Ткаченко',
            'current_position': 'ML Engineer',
            'experience_level': 'senior',
            'location': 'kyiv',
            'industry': 'healthcare',
            'expected_salary': '90000',
            'skills': skill_sets['ml_specialist'],
            'career_goals': [
                'Стати ML Team Lead',
                'Розробити власний ML продукт',
                'Публікації в наукових журналах'
            ],
            'description': 'ML Engineer до Team Lead'
        },
        {
            'email': 'viktor.polishchuk@gmail.com',
            'password': 'mobile2024',
            'first_name': 'Віктор',
            'last_name': 'Поліщук',
            'current_position': 'Mobile Developer',
            'experience_level': 'middle',
            'location': 'lviv',
            'industry': 'ecommerce',
            'expected_salary': '60000',
            'skills': skill_sets['mobile_developer'],
            'career_goals': [
                'Перейти у Backend Development',
                'Вивчити Node.js та Python',
                'Стати Fullstack Developer'
            ],
            'description': 'Mobile хоче у Backend'
        },
        {
            'email': 'tetiana.moroz@gmail.com',
            'password': 'architect2024',
            'first_name': 'Тетяна',
            'last_name': 'Мороз',
            'current_position': 'Solution Architect',
            'experience_level': 'architect',
            'location': 'kyiv',
            'industry': 'banking',
            'expected_salary': '150000',
            'skills': skill_sets['architect'],
            'career_goals': [
                'Стати CTO у стартапі',
                'Побудувати продукт з нуля',
                'Менторити молодих архітекторів'
            ],
            'description': 'Architect прагне до CTO'
        }
    ]
    
    print("Початок заповнення бази даних...")
    
    created_users = []
    for i, user_info in enumerate(users_data, 1):
        try:
            # Генеруємо унікальний ID
            user_id = f"user_{int(time.time() * 1000)}_{i}"
            
            # Підготовка даних користувача
            user_data = {
                'id': user_id,
                'email': user_info['email'],
                'password': hash_password(user_info['password']),
                'first_name': user_info['first_name'],
                'last_name': user_info['last_name'],
                'current_position': user_info['current_position'],
                'experience_level': user_info['experience_level'],
                'location': user_info['location'],
                'industry': user_info['industry'],
                'expected_salary': user_info['expected_salary'],
                'skills': user_info['skills'],
                'career_goals': user_info['career_goals'],
                'created_at': datetime.now().isoformat()
            }
            
            # Створення користувача
            db.create_user(user_data)
            created_users.append({
                'email': user_info['email'],
                'password': user_info['password'],
                'description': user_info['description']
            })
            
            print(f"[OK] Користувач {i}/10: {user_info['first_name']} {user_info['last_name']} - {user_info['description']}")
            
            # Невелика затримка між створеннями
            time.sleep(0.1)
            
        except Exception as e:
            print(f"[ERROR] Помилка створення користувача {user_info['email']}: {e}")
    
    print(f"\nСтворено {len(created_users)} користувачів")
    print("\nДані для входу:")
    print("-" * 60)
    for user in created_users:
        print(f"Email: {user['email']}")
        print(f"Пароль: {user['password']}")
        print(f"Опис: {user['description']}")
        print("-" * 60)
    
    db.close()
    return created_users

if __name__ == "__main__":
    print("=" * 60)
    print("AI Career Pathfinder - Заповнення бази даних")
    print("=" * 60)
    
    # Створюємо користувачів
    users = create_diverse_users()
    
    print("\nБаза даних успішно заповнена!")
    print(f"Всього користувачів: {len(users)}")
    print("\nТепер можна запускати сервер та тестувати систему!")
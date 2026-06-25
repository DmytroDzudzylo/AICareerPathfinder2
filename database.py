#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database layer для AI Career Pathfinder - версія з виправленою багатопотоковістю
"""

import sqlite3
import os
import json
import threading
from datetime import datetime
from typing import List, Dict, Optional, Any
import hashlib


class DatabaseManager:
    """Менеджер бази даних SQLite з підтримкою багатопотоковості"""
    
    _lock = threading.Lock()
    
    def __init__(self, db_path: str = "career_pathfinder.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """Створює нове з'єднання для кожного виклику"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    
    def execute_query(self, query: str, params: tuple = (), commit: bool = False):
        """Виконує запит з автоматичним управлінням з'єднаннями"""
        with self._lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                if commit:
                    conn.commit()
                return cursor
            finally:
                if commit:
                    conn.close()
    
    def fetch_one(self, query: str, params: tuple = ()):
        """Отримує один запис"""
        with self._lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            result = cursor.fetchone()
            conn.close()
            return dict(result) if result else None
    
    def fetch_all(self, query: str, params: tuple = ()):
        """Отримує всі записи"""
        with self._lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                # Якщо це INSERT, UPDATE або DELETE - потрібен commit
                if query.strip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')):
                    conn.commit()
                    return []  # DML операції не повертають результат
                else:
                    results = cursor.fetchall()
                    return [dict(row) for row in results]
            except Exception as e:
                conn.rollback()
                print(f"Database error in fetch_all: {e}")
                raise
            finally:
                conn.close()
    
    def init_database(self):
        """Ініціалізація бази даних зі схемою"""
        conn = self.get_connection()
        
        # Перевіряємо чи таблиця users вже існує
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        table_exists = cursor.fetchone()
        
        if table_exists:
            # Виконуємо міграції для існуючої БД
            self.run_migrations(conn)
            conn.close()
            return
        
        # Читаємо схему з файлу
        if os.path.exists('database_schema.sql'):
            with open('database_schema.sql', 'r', encoding='utf-8') as f:
                schema = f.read()
                conn.executescript(schema)
        else:
            self.create_basic_schema(conn)
        
        conn.commit()
        conn.close()
    
    def run_migrations(self, conn):
        """Виконує необхідні міграції для існуючих таблиць"""
        # Перевіряємо чи існує поле target_position
        cursor = conn.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'target_position' not in columns:
            print("Додаємо поле target_position до таблиці users...")
            conn.execute("ALTER TABLE users ADD COLUMN target_position TEXT DEFAULT ''")
            conn.commit()
            print("Міграція target_position завершена успішно")
        
        # Перевіряємо чи існують нові таблиці
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='market_trends'")
        if not cursor.fetchone():
            print("Створюємо нові таблиці...")
            self._create_new_tables(conn)
    
    def _create_new_tables(self, conn):
        """Створює нові таблиці для міграції"""
        
        # Перевіряємо які таблиці існують
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        existing_tables = {row[0] for row in cursor}
        
        # Таблиця ринкових трендів
        if 'market_trends' not in existing_tables:
            conn.execute("""
                CREATE TABLE market_trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_name TEXT NOT NULL,
                    month INTEGER NOT NULL,
                    year INTEGER NOT NULL,
                    demand_score INTEGER NOT NULL,
                    growth_percentage REAL DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        # Таблиця рекомендованих робіт
        if 'job_recommendations' not in existing_tables:
            conn.execute("""
                CREATE TABLE job_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                salary_min INTEGER,
                salary_max INTEGER,
                location TEXT,
                required_skills TEXT,
                match_percentage INTEGER DEFAULT 70,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблиця карєрних переходів
        conn.execute("""
            CREATE TABLE career_transitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_position TEXT NOT NULL,
                to_position TEXT NOT NULL,
                avg_duration_months INTEGER NOT NULL,
                success_rate REAL NOT NULL,
                required_skills TEXT,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблиця етапів карєрних переходів
        conn.execute("""
            CREATE TABLE career_transition_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transition_id INTEGER NOT NULL,
                step_order INTEGER NOT NULL,
                phase TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                actions TEXT NOT NULL,
                FOREIGN KEY (transition_id) REFERENCES career_transitions(id) ON DELETE CASCADE
            )
        """)
        
        # Таблиця компаній
        if 'companies' not in existing_tables:
            conn.execute("""
                CREATE TABLE companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                industry TEXT,
                size TEXT,
                location TEXT,
                website TEXT,
                is_hiring INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Індекси
        conn.execute("CREATE INDEX idx_market_trends_skill ON market_trends(skill_name)")
        conn.execute("CREATE INDEX idx_market_trends_date ON market_trends(year, month)")
        conn.execute("CREATE INDEX idx_job_recommendations_active ON job_recommendations(is_active)")
        conn.execute("CREATE INDEX idx_career_transitions_positions ON career_transitions(from_position, to_position)")
        conn.execute("CREATE INDEX idx_transition_steps_transition ON career_transition_steps(transition_id)")
        
        # Створюємо таблиці для чату та повідомлень
        self._create_chat_and_notifications_tables(conn)
        
        # Початкові дані
        self._insert_initial_data(conn)
        conn.commit()
        print("Нові таблиці створено успішно")
    
    def _insert_initial_data(self, conn):
        """Додає початкові дані до нових таблиць"""
        # Ринкові тренди
        trends_data = [
            ('Python', 1, 2024, 85, 15.2),
            ('Python', 2, 2024, 87, 16.1),
            ('Python', 3, 2024, 89, 17.5),
            ('JavaScript', 1, 2024, 80, 12.3),
            ('JavaScript', 2, 2024, 82, 13.1),
            ('JavaScript', 3, 2024, 85, 14.2),
            ('React', 1, 2024, 75, 18.5),
            ('React', 2, 2024, 78, 19.2),
            ('React', 3, 2024, 82, 20.1),
            ('Docker', 1, 2024, 70, 25.3),
            ('Docker', 2, 2024, 73, 26.1),
            ('Docker', 3, 2024, 76, 27.5),
            ('AWS', 1, 2024, 65, 22.8),
            ('AWS', 2, 2024, 68, 23.5),
            ('AWS', 3, 2024, 71, 24.2)
        ]
        
        conn.executemany(
            "INSERT INTO market_trends (skill_name, month, year, demand_score, growth_percentage) VALUES (?, ?, ?, ?, ?)",
            trends_data
        )
        
        # Компанії
        companies_data = [
            ('SoftServe', 'IT Services', 'Large', 'Львів', None, 1),
            ('EPAM', 'Software Development', 'Large', 'Київ', None, 1),
            ('GlobalLogic', 'Software Development', 'Large', 'Київ', None, 1),
            ('Grammarly', 'EdTech', 'Medium', 'Київ', None, 1),
            ('Preply', 'EdTech', 'Medium', 'Київ', None, 1),
            ('MacPaw', 'Software Products', 'Medium', 'Київ', None, 1),
            ('Ajax Systems', 'Security Systems', 'Medium', 'Київ', None, 1),
            ('Reface', 'AI/ML', 'Startup', 'Київ', None, 1)
        ]
        
        conn.executemany(
            "INSERT INTO companies (name, industry, size, location, website, is_hiring) VALUES (?, ?, ?, ?, ?, ?)",
            companies_data
        )
        
        # Рекомендовані роботи
        jobs_data = [
            ('Python Developer', 'SoftServe', 40, 70, 'Львів', '["Python", "Django", "PostgreSQL"]', 85, 1),
            ('Full-Stack Developer', 'EPAM', 45, 80, 'Київ', '["JavaScript", "React", "Node.js"]', 78, 1),
            ('Senior Frontend Developer', 'Grammarly', 60, 100, 'Київ', '["React", "TypeScript", "Redux"]', 82, 1),
            ('DevOps Engineer', 'GlobalLogic', 50, 90, 'Київ', '["Docker", "Kubernetes", "AWS"]', 75, 1),
            ('ML Engineer', 'Reface', 55, 95, 'Київ', '["Python", "TensorFlow", "PyTorch"]', 88, 1)
        ]
        
        conn.executemany(
            "INSERT INTO job_recommendations (title, company, salary_min, salary_max, location, required_skills, match_percentage, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            jobs_data
        )
    
    def _create_chat_and_notifications_tables(self, conn):
        """Створює таблиці для чату та уведомлень"""
        
        # Таблиця для чат-бота консультанта
        conn.execute("""
            CREATE TABLE chat_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                user_message TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                message_type TEXT DEFAULT 'chat',
                token_usage INTEGER DEFAULT 0,
                response_type TEXT DEFAULT 'success',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Таблиця для push-повідомлень
        conn.execute("""
            CREATE TABLE push_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                p256dh_key TEXT NOT NULL,
                auth_key TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Таблиця для відправлених повідомлень
        conn.execute("""
            CREATE TABLE notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                notification_type TEXT DEFAULT 'info',
                is_sent INTEGER DEFAULT 0,
                is_read INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                sent_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Індекси для нових таблиць
        conn.execute("CREATE INDEX idx_chat_conversations_user_id ON chat_conversations(user_id)")
        conn.execute("CREATE INDEX idx_chat_conversations_created_at ON chat_conversations(created_at)")
        conn.execute("CREATE INDEX idx_push_subscriptions_user_id ON push_subscriptions(user_id)")
        conn.execute("CREATE INDEX idx_notifications_user_id ON notifications(user_id)")
        conn.execute("CREATE INDEX idx_notifications_sent ON notifications(is_sent)")
        conn.execute("CREATE INDEX idx_notifications_read ON notifications(is_read)")
    
    def create_basic_schema(self, conn):
        """Створення базової схеми БД"""
        
        # Користувачі
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                current_position TEXT DEFAULT '',
                target_position TEXT DEFAULT '',
                experience_level TEXT DEFAULT 'junior',
                location TEXT DEFAULT 'kyiv',
                industry TEXT DEFAULT '',
                expected_salary TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Навички користувачів
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                level INTEGER DEFAULT 70,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Карєрні цілі
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_career_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                goal TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Навички
        conn.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                UNIQUE(name, category)
            )
        """)
        
        # Позиції
        conn.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                experience_years INTEGER NOT NULL,
                salary_min INTEGER NOT NULL,
                salary_max INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Вимоги навичок для позицій
        conn.execute("""
            CREATE TABLE IF NOT EXISTS position_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                position_id TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                required_level INTEGER NOT NULL,
                FOREIGN KEY (position_id) REFERENCES positions(id) ON DELETE CASCADE
            )
        """)
        
        # Курси
        conn.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_name TEXT NOT NULL,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                duration TEXT NOT NULL,
                url TEXT,
                price TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
    
    # CRUD операції для користувачів
    
    def create_user(self, user_data: Dict[str, Any]) -> str:
        """Створення нового користувача"""
        user_id = user_data['id']
        
        with self._lock:
            conn = self.get_connection()
            try:
                conn.execute("""
                    INSERT INTO users (id, email, password_hash, first_name, last_name,
                                     current_position, experience_level, location, industry,
                                     expected_salary, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id, user_data['email'], user_data.get('password_hash', user_data.get('password', '')),
                    user_data['first_name'], user_data['last_name'],
                    user_data.get('current_position', ''),
                    user_data.get('experience_level', 'junior'),
                    user_data.get('location', 'kyiv'),
                    user_data.get('industry', ''),
                    user_data.get('expected_salary', ''),
                    user_data.get('created_at', datetime.now().isoformat())
                ))
                conn.commit()
                
                # Додаємо навички
                if 'skills' in user_data and user_data['skills']:
                    for skill in user_data['skills']:
                        if isinstance(skill, dict):
                            skill_name = skill['name']
                            level = skill.get('level', 70)
                        else:
                            skill_name = str(skill)
                            level = 70
                        
                        conn.execute("""
                            INSERT INTO user_skills (user_id, skill_name, level)
                            VALUES (?, ?, ?)
                        """, (user_id, skill_name, level))
                
                # Додаємо карєрні цілі
                if 'career_goals' in user_data and user_data['career_goals']:
                    for goal in user_data['career_goals']:
                        conn.execute("""
                            INSERT INTO user_career_goals (user_id, goal)
                            VALUES (?, ?)
                        """, (user_id, goal))
                
                conn.commit()
            finally:
                conn.close()
        
        return user_id
    
    def get_user_by_email(self, email: str, with_details: bool = False) -> Optional[Dict[str, Any]]:
        """Отримання користувача за email
        
        Args:
            email: Email користувача
            with_details: Чи включати навички та цілі (повільно, для входу не потрібно)
        """
        user = self.fetch_one("SELECT * FROM users WHERE email = ?", (email,))
        
        if not user:
            return None
        
        # Перейменовуємо password_hash на password для сумісності
        if 'password_hash' in user:
            user['password'] = user['password_hash']
        
        # Додаємо навички та цілі тільки якщо потрібно
        if with_details:
            user['skills'] = self.get_user_skills(user['id'])
            user['career_goals'] = self.get_user_career_goals(user['id'])
        
        return user
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Отримання користувача за ID"""
        user = self.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
        
        if not user:
            return None
        
        # Перейменовуємо password_hash на password для сумісності
        if 'password_hash' in user:
            user['password'] = user['password_hash']
        
        # Додаємо навички та цілі
        user['skills'] = self.get_user_skills(user_id)
        user['career_goals'] = self.get_user_career_goals(user_id)
        
        return user

    def update_user(self, user_id: str, user_data: Dict[str, Any]) -> bool:
        """Оновлює дані користувача (виправлено deadlock та додано транзакції)"""
        with self._lock:  #  Захоплюємо основний lock
            conn = self.get_connection()
            try:
                cursor = conn.cursor()

                # 1.  ВИПРАВЛЕННЯ DEADLOCK: Отримуємо користувача без виклику self.get_user_by_id()
                cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                current_user_row = cursor.fetchone()

                if not current_user_row:
                    return False

                current_user = dict(current_user_row)

                # 2. Обробка навичок з українськими принтами
                if 'skills' in user_data:
                    skills_data = user_data['skills']
                    if isinstance(skills_data, str):
                        try:
                            skills_data = json.loads(skills_data)
                        except json.JSONDecodeError:
                            skills_data = []

                    unique_skills = []
                    seen_skills = set()

                    for skill in skills_data:
                        skill_name = skill.get('name', '') if isinstance(skill, dict) else str(skill)
                        if skill_name and skill_name.lower() not in seen_skills:
                            seen_skills.add(skill_name.lower())
                            unique_skills.append(skill)
                            print(f"[DATABASE] Додано навичку: {skill_name}")
                        else:
                            print(f"[DATABASE] Пропущено дублікат навички: {skill_name}")

                    skills_json = json.dumps(unique_skills)
                    print(f"[DATABASE] Зберігаємо {len(unique_skills)} унікальних навичок у JSON")
                else:
                    skills_json = current_user.get('skills', "[]")

                # 3. Оновлення основних полів
                cursor.execute("""
                    UPDATE users 
                    SET first_name = ?, last_name = ?, current_position = ?, target_position = ?,
                        experience_level = ?, location = ?, industry = ?, expected_salary = ?, skills = ?
                    WHERE id = ?
                """, (
                    user_data.get('first_name', current_user.get('first_name', '')),
                    user_data.get('last_name', current_user.get('last_name', '')),
                    user_data.get('current_position', current_user.get('current_position', '')),
                    user_data.get('target_position', current_user.get('target_position', '')),
                    user_data.get('experience_level', current_user.get('experience_level', 'junior')),
                    user_data.get('location', current_user.get('location', '')),
                    user_data.get('industry', current_user.get('industry', '')),
                    user_data.get('expected_salary', current_user.get('expected_salary', '')),
                    skills_json,
                    user_id
                ))

                #  Додано транзакційність: фіксуємо зміни
                conn.commit()
                return True

            except Exception as e:
                #  Додано Rollback: відкат змін при помилці
                conn.rollback()
                print(f"[DATABASE] Помилка оновлення користувача: {e}")
                return False
            finally:
                conn.close()
    
    def _update_user_skills_in_transaction(self, conn, user_id: str, skills: List[Any]):
        """Оновлення навичок користувача в рамках існуючої транзакції"""
        # Видаляємо старі навички
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (user_id,))
        
        # Додаємо нові навички
        for skill in skills:
            if isinstance(skill, dict):
                skill_name = skill['name']
                level = skill.get('level', 70)
            else:
                skill_name = str(skill)
                level = 70
            
            conn.execute("""
                INSERT INTO user_skills (user_id, skill_name, level)
                VALUES (?, ?, ?)
            """, (user_id, skill_name, level))
    
    def _update_user_goals_in_transaction(self, conn, user_id: str, goals: List[str]):
        """Оновлення кар'єрних цілей користувача в рамках існуючої транзакції"""
        # Видаляємо старі цілі
        conn.execute("DELETE FROM user_career_goals WHERE user_id = ?", (user_id,))
        
        # Додаємо нові цілі
        for goal in goals:
            conn.execute("""
                INSERT INTO user_career_goals (user_id, goal)
                VALUES (?, ?)
            """, (user_id, goal))
    
    def get_user_skills(self, user_id: str) -> List[Dict[str, Any]]:
        """Отримання навичок користувача з JSON поля"""
        user = self.fetch_one("SELECT skills FROM users WHERE id = ?", (user_id,))
        if user and user['skills']:
            try:
                import json
                skills = json.loads(user['skills'])
                return skills if isinstance(skills, list) else []
            except:
                return []
        return []
    
    def update_user_skills(self, user_id: str, skills: List[Any]):
        """Оновлення навичок користувача"""
        # Видаляємо старі навички
        self.fetch_all("DELETE FROM user_skills WHERE user_id = ?", (user_id,))
        
        # Додаємо нові навички
        for skill in skills:
            if isinstance(skill, dict):
                skill_name = skill['name']
                level = skill.get('level', 70)
            else:
                skill_name = str(skill)
                level = 70
            
            self.fetch_all("""
                INSERT INTO user_skills (user_id, skill_name, level)
                VALUES (?, ?, ?)
            """, (user_id, skill_name, level))
    
    def get_user_career_goals(self, user_id: str) -> List[str]:
        """Отримання кар'єрних цілей користувача з основної таблиці"""
        user = self.fetch_one("SELECT target_position FROM users WHERE id = ?", (user_id,))
        if user and user['target_position']:
            return [user['target_position']]
        return []
    
    def update_user_career_goals(self, user_id: str, goals: List[str]):
        """Оновлення карєрних цілей користувача"""
        conn = self.get_connection()
        try:
            # Видаляємо старі цілі
            conn.execute("DELETE FROM user_career_goals WHERE user_id = ?", (user_id,))
            
            # Додаємо нові цілі
            for goal in goals:
                conn.execute("""
                    INSERT INTO user_career_goals (user_id, goal)
                    VALUES (?, ?)
                """, (user_id, goal))
            
            conn.commit()
        finally:
            conn.close()
    
    # Операції з навичками
    
    def get_all_skills(self) -> Dict[str, List[str]]:
        """Отримання всіх навичок за категоріями з статичного списку"""
        return {
            'Frontend': ['HTML', 'CSS', 'JavaScript', 'React', 'Vue.js', 'Angular', 'TypeScript'],
            'Backend': ['Python', 'Django', 'Flask', 'Node.js', 'Express', 'Java', 'Spring'],
            'Database': ['PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'SQLite'],
            'DevOps': ['Docker', 'AWS', 'Azure', 'Kubernetes', 'CI/CD'],
            'Mobile': ['React Native', 'Flutter', 'iOS', 'Android'],
            'Other': ['Git', 'Linux', 'System Design', 'Testing', 'Leadership']
        }
    
    def add_skill(self, name: str, category: str):
        """Додавання нової навички"""
        try:
            self.execute_query("""
                INSERT OR IGNORE INTO skills (name, category)
                VALUES (?, ?)
            """, (name, category), commit=True)
        except sqlite3.IntegrityError:
            pass  # Навичка вже існує
    
    # Операції з позиціями
    
    def get_all_positions(self) -> Dict[str, Dict[str, Any]]:
        """Отримання всіх позицій"""
        rows = self.fetch_all("""
            SELECT id, title, experience_years, salary_min, salary_max
            FROM positions ORDER BY experience_years
        """)
        
        positions = {}
        for row in rows:
            position_id = row['id']
            positions[position_id] = {
                'title': row['title'],
                'experience_years': row['experience_years'],
                'salary_min': row['salary_min'],
                'salary_max': row['salary_max'],
                'required_skills': self.get_position_skills(position_id)
            }
        
        return positions
    
    def get_position_skills(self, position_id: str) -> Dict[str, int]:
        """Отримання вимог навичок для позиції"""
        rows = self.fetch_all("""
            SELECT skill_name, required_level FROM position_skills
            WHERE position_id = ?
        """, (position_id,))
        
        return {row['skill_name']: row['required_level'] for row in rows}
    
    def add_position(self, position_id: str, title: str, experience_years: int,
                    salary_min: int, salary_max: int, required_skills: Dict[str, int]):
        """Додавання нової позиції"""
        with self._lock:
            conn = self.get_connection()
            try:
                conn.execute("""
                    INSERT OR REPLACE INTO positions (id, title, experience_years, salary_min, salary_max)
                    VALUES (?, ?, ?, ?, ?)
                """, (position_id, title, experience_years, salary_min, salary_max))
                
                # Видаляємо старі вимоги навичок
                conn.execute("DELETE FROM position_skills WHERE position_id = ?", (position_id,))
                
                # Додаємо нові вимоги
                for skill_name, required_level in required_skills.items():
                    conn.execute("""
                        INSERT INTO position_skills (position_id, skill_name, required_level)
                        VALUES (?, ?, ?)
                    """, (position_id, skill_name, required_level))
                
                conn.commit()
            finally:
                conn.close()
    
    # Операції з курсами
    
    def get_all_courses(self) -> Dict[str, List[Dict[str, Any]]]:
        """Отримання всіх курсів за навичками зі статичного списку"""
        return {
            'React': [
                {'title': 'React Advanced', 'platform': 'Udemy', 'duration': '3 місяці', 'url': '#', 'price': 'Free'},
                {'title': 'React Hooks Complete', 'platform': 'Coursera', 'duration': '2 місяці', 'url': '#', 'price': '$49'}
            ],
            'Python': [
                {'title': 'Python для початківців', 'platform': 'Udemy', 'duration': '2 місяці', 'url': '#', 'price': 'Free'},
                {'title': 'Advanced Python', 'platform': 'Coursera', 'duration': '4 місяці', 'url': '#', 'price': '$99'}
            ],
            'JavaScript': [
                {'title': 'Modern JavaScript', 'platform': 'FreeCodeCamp', 'duration': '3 місяці', 'url': '#', 'price': 'Free'},
                {'title': 'JavaScript ES6+', 'platform': 'Udemy', 'duration': '2 місяці', 'url': '#', 'price': '$39'}
            ],
            'Node.js': [
                {'title': 'Node.js Backend', 'platform': 'Udemy', 'duration': '3 місяці', 'url': '#', 'price': '$59'}
            ],
            'Docker': [
                {'title': 'Docker для розробників', 'platform': 'Udemy', 'duration': '1 місяць', 'url': '#', 'price': '$29'}
            ],
            'AWS': [
                {'title': 'AWS Cloud Practitioner', 'platform': 'AWS Training', 'duration': '2 місяці', 'url': '#', 'price': 'Free'}
            ]
        }
    
    def get_courses_for_skill(self, skill_name: str) -> List[Dict[str, Any]]:
        """Отримання курсів для конкретної навички зі статичних даних"""
        all_courses = self.get_all_courses()
        return all_courses.get(skill_name, [])
    
    def add_course(self, skill_name: str, title: str, platform: str,
                  duration: str, url: str = None, price: str = None):
        """Додавання нового курсу"""
        self.execute_query("""
            INSERT INTO courses (skill_name, title, platform, duration, url, price)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (skill_name, title, platform, duration, url, price), commit=True)
    
    # Міграція даних з JSON
    
    def migrate_from_json(self, data_folder: str = "data"):
        """Міграція даних з JSON файлів"""
        print("Початок міграції даних з JSON...")
        
        # Міграція користувачів
        users_file = os.path.join(data_folder, 'users.json')
        if os.path.exists(users_file):
            with open(users_file, 'r', encoding='utf-8') as f:
                users_data = json.load(f)
                
            for user_id, user_info in users_data.items():
                try:
                    # Перевіряємо чи користувач вже існує
                    existing = self.get_user_by_id(user_id)
                    if not existing:
                        user_info['id'] = user_id
                        self.create_user(user_info)
                        print(f"[OK] Користувач {user_info['email']} мігровано")
                except Exception as e:
                    print(f"[ERROR] Помилка міграції користувача {user_id}: {e}")
        
        print("Міграція завершена!")
    
    # Утиліти
    
    def get_all_users(self) -> Dict[str, Dict[str, Any]]:
        """Отримання всіх користувачів (для сумісності з JSON структурою)"""
        rows = self.fetch_all("SELECT * FROM users")
        
        users = {}
        for row in rows:
            user_data = dict(row)
            user_id = user_data['id']
            
            # Додаємо навички та цілі
            user_data['skills'] = self.get_user_skills(user_id)
            user_data['career_goals'] = self.get_user_career_goals(user_id)
            
            # Перейменовуємо password_hash назад в password для сумісності
            if 'password_hash' in user_data:
                user_data['password'] = user_data['password_hash']
                del user_data['password_hash']
            
            users[user_id] = user_data
        
        return users
    
    def hash_password(self, password: str) -> str:
        """Хешування пароля"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def close(self):
        """Для сумісності"""
        pass


    # Методи для роботи з новими таблицями
    
    def get_market_trends(self, limit: int = 10) -> List[Dict]:
        """Отримання ринкових трендів"""
        return self.fetch_all("""
            SELECT skill_name, month, year, demand_score, growth_percentage
            FROM market_trends 
            ORDER BY year DESC, month DESC, growth_percentage DESC
            LIMIT ?
        """, (limit,))
    
    def get_job_recommendations(self, user_skills: List[str] = None, limit: int = 10) -> List[Dict]:
        """Отримання рекомендованих робіт"""
        jobs = self.fetch_all("""
            SELECT title, company, salary_min, salary_max, location, required_skills, match_percentage
            FROM job_recommendations 
            WHERE is_active = 1
            ORDER BY match_percentage DESC
            LIMIT ?
        """, (limit,))
        
        # Якщо є навички користувача, розраховуємо відповідність
        if user_skills:
            for job in jobs:
                try:
                    required_skills = json.loads(job['required_skills']) if job['required_skills'] else []
                    matching_skills = len([skill for skill in required_skills if skill in user_skills])
                    total_skills = len(required_skills)
                    if total_skills > 0:
                        job['match_percentage'] = min(95, int((matching_skills / total_skills) * 100) + 10)
                except:
                    pass
        
        return jobs
    
    def get_career_transitions(self, from_position: str = None, to_position: str = None) -> List[Dict]:
        """Отримання карєрних переходів з оптимизованими запитами"""
        query = "SELECT * FROM career_transitions WHERE 1=1"
        params = []
        
        if from_position:
            query += " AND from_position = ?"
            params.append(from_position)
        
        if to_position:
            query += " AND to_position = ?"
            params.append(to_position)
            
        query += " ORDER BY success_rate DESC"
        
        transitions = self.fetch_all(query, tuple(params))
        
        if not transitions:
            return []
        
        # Отримуємо всі кроки одним запитом для уникання N+1
        transition_ids = [t['id'] for t in transitions]
        placeholders = ','.join(['?'] * len(transition_ids))
        
        all_steps = self.fetch_all(f"""
            SELECT transition_id, phase, timeframe, actions, step_order
            FROM career_transition_steps
            WHERE transition_id IN ({placeholders})
            ORDER BY transition_id, step_order
        """, tuple(transition_ids))
        
        # Групуємо кроки transition_id
        steps_by_transition = {}
        for step in all_steps:
            tid = step['transition_id']
            if tid not in steps_by_transition:
                steps_by_transition[tid] = []
            
            try:
                actions = json.loads(step['actions']) if step['actions'] else []
            except:
                actions = []
            
            steps_by_transition[tid].append({
                'phase': step['phase'],
                'timeframe': step['timeframe'],
                'actions': actions
            })
        
        # Присвоюємо кроки переходам
        for transition in transitions:
            transition['steps'] = steps_by_transition.get(transition['id'], [])
        
        return transitions
    
    def get_companies(self, is_hiring: bool = True) -> List[Dict]:
        """Отримання списку компаній"""
        query = "SELECT name, industry, size, location FROM companies"
        params = []
        
        if is_hiring:
            query += " WHERE is_hiring = ?"
            params.append(1)
            
        query += " ORDER BY name"
        
        return self.fetch_all(query, tuple(params))
    
    def get_trending_skills(self, limit: int = 5) -> List[Dict]:
        """Отримання трендових навичок"""
        return self.fetch_all("""
            SELECT skill_name as name, 
                   AVG(growth_percentage) as growth,
                   'Programming' as category
            FROM market_trends 
            WHERE year = 2024 AND month >= (SELECT MAX(month) - 2 FROM market_trends WHERE year = 2024)
            GROUP BY skill_name
            ORDER BY growth DESC
            LIMIT ?
        """, (limit,))
    
    # Методи для роботи з чат-ботом
    
    def save_chat_message(self, user_id: str, user_message: str, bot_response: str, 
                         token_usage: int = 0, response_type: str = 'success') -> int:
        """Зберігає повідомлення чату"""
        cursor = self.execute_query("""
            INSERT INTO chat_conversations (user_id, user_message, bot_response, token_usage, response_type)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, user_message, bot_response, token_usage, response_type), commit=True)
        
        return cursor.lastrowid
    
    def get_chat_history(self, user_id: str, limit: int = 20) -> List[Dict]:
        """Отримує історію чату користувача"""
        return self.fetch_all("""
            SELECT user_message, bot_response, created_at, response_type
            FROM chat_conversations 
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))
    
    def get_recent_chat_context(self, user_id: str, limit: int = 5) -> List[Dict]:
        """Отримує останні повідомлення для контексту"""
        return self.fetch_all("""
            SELECT user_message, bot_response
            FROM chat_conversations 
            WHERE user_id = ? AND response_type = 'success'
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))
    
    # Методи для push-повідомлень
    
    def save_push_subscription(self, user_id: str, endpoint: str, p256dh_key: str, auth_key: str) -> int:
        """Зберігає підписку на push-повідомлення"""
        # Спочатку деактивуємо старі підписки
        self.execute_query("""
            UPDATE push_subscriptions SET is_active = 0 
            WHERE user_id = ?
        """, (user_id,), commit=True)
        
        # Додаємо нову підписку
        cursor = self.execute_query("""
            INSERT INTO push_subscriptions (user_id, endpoint, p256dh_key, auth_key)
            VALUES (?, ?, ?, ?)
        """, (user_id, endpoint, p256dh_key, auth_key), commit=True)
        
        return cursor.lastrowid
    
    def get_user_push_subscription(self, user_id: str) -> Optional[Dict]:
        """Отримує активну підписку користувача"""
        return self.fetch_one("""
            SELECT endpoint, p256dh_key, auth_key
            FROM push_subscriptions
            WHERE user_id = ? AND is_active = 1
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))
    
    def get_all_active_subscriptions(self) -> List[Dict]:
        """Отримує всі активні підписки"""
        return self.fetch_all("""
            SELECT user_id, endpoint, p256dh_key, auth_key
            FROM push_subscriptions
            WHERE is_active = 1
        """)
    
    def create_notification(self, user_id: str, title: str, message: str, 
                           notification_type: str = 'info') -> int:
        """Створює нове повідомлення"""
        cursor = self.execute_query("""
            INSERT INTO notifications (user_id, title, message, notification_type)
            VALUES (?, ?, ?, ?)
        """, (user_id, title, message, notification_type), commit=True)
        
        return cursor.lastrowid
    
    def mark_notification_sent(self, notification_id: int):
        """Позначає повідомлення як відправлене"""
        self.execute_query("""
            UPDATE notifications 
            SET is_sent = 1, sent_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (notification_id,), commit=True)
    
    def mark_notification_read(self, notification_id: int):
        """Позначає повідомлення як прочитане"""
        self.execute_query("""
            UPDATE notifications 
            SET is_read = 1
            WHERE id = ?
        """, (notification_id,), commit=True)
    
    def get_user_notifications(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Отримує повідомлення користувача"""
        return self.fetch_all("""
            SELECT id, title, message, notification_type, is_read, created_at
            FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))
    
    def get_unread_notifications_count(self, user_id: str) -> int:
        """Отримує кількість непрочитаних повідомлень"""
        result = self.fetch_one("""
            SELECT COUNT(*) as count
            FROM notifications
            WHERE user_id = ? AND is_read = 0
        """, (user_id,))
        
        return result['count'] if result else 0


# Глобальний екземпляр менеджера БД
db_manager = None

def get_db_manager() -> DatabaseManager:
    """Отримання глобального екземпляра менеджера БД"""
    global db_manager
    if not db_manager:
        db_manager = DatabaseManager()
    return db_manager
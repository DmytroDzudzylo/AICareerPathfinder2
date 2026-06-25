#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ML Engine для AI Career Pathfinder
Машинне навчання, завантаження датасетів та тренування моделей
"""

import os
import pandas as pd
import numpy as np
import joblib
import requests
import zipfile
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, accuracy_score
import warnings
warnings.filterwarnings('ignore')

class MLEngine:
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.vectorizers = {}
        self.data_processed = False
        
        # Створюємо папки для моделей та даних
        os.makedirs('models', exist_ok=True)
        os.makedirs('data/datasets', exist_ok=True)
        
        print("Ініціалізація ML Engine...")
        self.initialize_models()
    
    def download_datasets(self):

        print("Завантаження датасетів...")
        
        # Створюємо синтетичні датасети для демонстрації
        # У реальному проекті тут би були справжні дані з Kaggle
        
        # Датасет зарплат IT спеціалістів
        self.create_salary_dataset()
        
        # Датасет навичок та позицій
        self.create_skills_dataset()
        
        # Датасет кар'єрних переходів
        self.create_career_transitions_dataset()
        
        print("Датасети завантажено та підготовлено")
    
    def create_salary_dataset(self):
        np.random.seed(42)
        
        # Генеруємо синтетичні дані зарплат з урахуванням інфляції 2025
        positions = ['Junior', 'Middle', 'Senior', 'Lead', 'Architect'] * 400
        locations = ['Київ', 'Харків', 'Дніпро', 'Одеса', 'Львів', 'Remote'] * 334
        industries = ['Fintech', 'Banking', 'Gaming', 'E-commerce', 'Healthcare', 'AI/ML', 'Crypto'] * 286
        
        # Реалістичні зарплати 2025 року (тис. грн) з урахуванням інфляції
        salary_base = {
            'Junior': (45, 75),      # $1200-2000
            'Middle': (85, 130),     # $2300-3500  
            'Senior': (140, 220),    # $3800-6000
            'Lead': (200, 320),      # $5500-8500
            'Architect': (280, 450)  # $7500-12000
        }
        
        # Коефіцієнти для міст (враховуючи реальну ситуацію)
        location_coeff = {
            'Київ': 1.4,        # Найвищі зарплати
            'Львів': 1.25,      # Високий IT кластер
            'Харків': 1.1,      # Відновлення після війни
            'Одеса': 1.15,      # Морський кластер
            'Дніпро': 1.05,     # Стабільний регіон
            'Remote': 1.6       # Міжнародні проекти
        }
        
        # Коефіцієнти для галузей (актуальні тренди 2025)
        industry_coeff = {
            'AI/ML': 1.4,        # Найгарячіша сфера
            'Crypto': 1.35,      # Висока оплата
            'Fintech': 1.3,      # Стабільно високі зарплати
            'Banking': 1.2,      # Консервативний сектор
            'Gaming': 1.15,      # Креативна індустрія
            'E-commerce': 1.1,   # Масовий ринок
            'Healthcare': 1.05   # Соціальний сектор
        }
        
        data = []
        for i in range(2000):
            pos = positions[i]
            loc = locations[i]
            ind = industries[i]
            
            # Базова зарплата
            min_sal, max_sal = salary_base[pos]
            base_salary = np.random.uniform(min_sal, max_sal)
            
            # Застосовуємо коефіцієнти
            final_salary = base_salary * location_coeff[loc] * industry_coeff[ind]
            
            # Додаємо шум
            final_salary += np.random.normal(0, final_salary * 0.1)
            
            # Навички (кількість)
            num_skills = np.random.randint(3, 12)
            
            # Роки досвіду
            experience_map = {'Junior': (0, 2), 'Middle': (2, 5), 'Senior': (5, 8), 'Lead': (7, 12), 'Architect': (10, 20)}
            min_exp, max_exp = experience_map[pos]
            experience = np.random.uniform(min_exp, max_exp)
            
            data.append({
                'position': pos,
                'location': loc,
                'industry': ind,
                'salary': int(final_salary),
                'num_skills': num_skills,
                'experience_years': round(experience, 1),
                'has_degree': np.random.choice([0, 1], p=[0.2, 0.8]),
                'remote_work': np.random.choice([0, 1], p=[0.6, 0.4])
            })
        
        df = pd.DataFrame(data)
        df.to_csv('data/datasets/salaries.csv', index=False)
        print(f"Створено датасет зарплат: {len(df)} записів")
        return df
    
    def create_skills_dataset(self):
        skills_categories = {
            'Programming': ['Python', 'JavaScript', 'Java', 'TypeScript', 'C#', 'Go', 'Rust'],
            'Frontend': ['React', 'Vue.js', 'Angular', 'HTML', 'CSS', 'Next.js'],
            'Backend': ['Node.js', 'Django', 'FastAPI', 'Spring Boot', 'Express'],
            'Database': ['PostgreSQL', 'MongoDB', 'Redis', 'MySQL', 'Elasticsearch'],
            'DevOps': ['Docker', 'Kubernetes', 'AWS', 'Azure', 'CI/CD', 'Terraform'],
            'AI/ML': ['Machine Learning', 'TensorFlow', 'PyTorch', 'Data Science']
        }
        
        # Попит на навички (генеруємо тренди)
        demand_data = []
        for category, skills in skills_categories.items():
            for skill in skills:
                # Генеруємо тренд попиту за місяці
                base_demand = np.random.randint(60, 95)
                monthly_trend = np.random.uniform(-0.5, 2.0)  # Щомісячний ріст
                
                for month in range(12):
                    demand = max(10, base_demand + month * monthly_trend + np.random.normal(0, 5))
                    demand_data.append({
                        'skill': skill,
                        'category': category,
                        'month': month + 1,
                        'demand_score': int(demand),
                        'job_postings': int(demand * np.random.uniform(8, 15)),
                        'avg_salary_bonus': np.random.uniform(0, 25)  # Бонус до зарплати у %
                    })
        
        df = pd.DataFrame(demand_data)
        df.to_csv('data/datasets/skills_demand.csv', index=False)
        print(f"Створено датасет навичок: {len(df)} записів")
        return df
    
    def create_career_transitions_dataset(self):
        transitions = []
        
        # Можливі переходи
        career_paths = [
            ('Junior', 'Middle', 1.5, 0.8),
            ('Middle', 'Senior', 2.0, 0.7),
            ('Senior', 'Lead', 2.5, 0.6),
            ('Senior', 'Architect', 3.0, 0.4),
            ('Lead', 'Architect', 2.0, 0.5),
            ('Middle', 'Lead', 3.5, 0.3)  # Прямий перехід
        ]
        
        for i in range(1000):
            from_pos, to_pos, avg_time, success_rate = career_paths[i % len(career_paths)]
            
            # Фактори успішності переходу
            num_skills = np.random.randint(5, 15)
            leadership_exp = np.random.choice([0, 1], p=[0.7, 0.3])
            has_certifications = np.random.choice([0, 1], p=[0.6, 0.4])
            company_size = np.random.choice(['Startup', 'Medium', 'Large'], p=[0.3, 0.4, 0.3])
            
            # Розрахунок успішності
            success_probability = success_rate
            success_probability += num_skills * 0.02
            success_probability += leadership_exp * 0.15
            success_probability += has_certifications * 0.1
            if company_size == 'Large':
                success_probability += 0.05
            
            # Обмежуємо ймовірність в діапазоні [0, 1]
            success_probability = max(0.0, min(1.0, success_probability))
            
            # Час переходу
            transition_time = avg_time + np.random.normal(0, 0.5)
            transition_time = max(0.5, transition_time)
            
            # Успішність
            successful = np.random.choice([0, 1], p=[1-success_probability, success_probability])
            
            transitions.append({
                'from_position': from_pos,
                'to_position': to_pos,
                'num_skills': num_skills,
                'leadership_experience': leadership_exp,
                'has_certifications': has_certifications,
                'company_size': company_size,
                'transition_time_years': round(transition_time, 1),
                'successful': successful,
                'salary_increase_percent': np.random.uniform(15, 45) if successful else np.random.uniform(-5, 10)
            })
        
        df = pd.DataFrame(transitions)
        df.to_csv('data/datasets/career_transitions.csv', index=False)
        print(f"Створено датасет кар'єрних переходів: {len(df)} записів")
        return df
    
    def load_and_preprocess_data(self):
        print("Обробка даних...")
        
        # Завантажуємо датасети
        self.salary_data = pd.read_csv('data/datasets/salaries.csv')
        self.skills_data = pd.read_csv('data/datasets/skills_demand.csv')
        self.transitions_data = pd.read_csv('data/datasets/career_transitions.csv')
        
        # Обробляємо дані для моделей
        self.prepare_salary_features()
        self.prepare_transition_features()
        
        self.data_processed = True
        print("Дані оброблено успішно")
    
    def prepare_salary_features(self):
        # Кодування категоріальних змінних
        self.position_encoder = LabelEncoder()
        self.location_encoder = LabelEncoder()
        self.industry_encoder = LabelEncoder()
        
        self.salary_data['position_encoded'] = self.position_encoder.fit_transform(self.salary_data['position'])
        self.salary_data['location_encoded'] = self.location_encoder.fit_transform(self.salary_data['location'])
        self.salary_data['industry_encoded'] = self.industry_encoder.fit_transform(self.salary_data['industry'])
        
        # Зберігаємо енкодери
        self.encoders['position'] = self.position_encoder
        self.encoders['location'] = self.location_encoder
        self.encoders['industry'] = self.industry_encoder
    
    def prepare_transition_features(self):
        # Кодування позицій
        positions = list(self.transitions_data['from_position'].unique()) + list(self.transitions_data['to_position'].unique())
        positions = list(set(positions))
        
        self.transition_position_encoder = LabelEncoder()
        self.transition_position_encoder.fit(positions)
        
        self.transitions_data['from_position_encoded'] = self.transition_position_encoder.transform(self.transitions_data['from_position'])
        self.transitions_data['to_position_encoded'] = self.transition_position_encoder.transform(self.transitions_data['to_position'])
        
        # Кодування розміру компанії
        self.company_size_encoder = LabelEncoder()
        self.transitions_data['company_size_encoded'] = self.company_size_encoder.fit_transform(self.transitions_data['company_size'])
        
        self.encoders['transition_position'] = self.transition_position_encoder
        self.encoders['company_size'] = self.company_size_encoder
    
    def train_salary_model(self):
        print("Тренування моделі прогнозування зарплат...")
        
        # Ознаки
        features = ['position_encoded', 'location_encoded', 'industry_encoded', 
                   'num_skills', 'experience_years', 'has_degree', 'remote_work']
        
        X = self.salary_data[features]
        y = self.salary_data['salary']
        
        # Розділення на тренувальну та тестову вибірки
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Нормалізація
        self.salary_scaler = StandardScaler()
        X_train_scaled = self.salary_scaler.fit_transform(X_train)
        X_test_scaled = self.salary_scaler.transform(X_test)
        
        # Тренування моделі
        self.salary_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.salary_model.fit(X_train_scaled, y_train)
        
        # Оцінка якості
        y_pred = self.salary_model.predict(X_test_scaled)
        mse = mean_squared_error(y_test, y_pred)
        
        # Зберігаємо модель
        self.models['salary'] = self.salary_model
        self.scalers['salary'] = self.salary_scaler
        
        joblib.dump(self.salary_model, 'models/salary_model.pkl')
        joblib.dump(self.salary_scaler, 'models/salary_scaler.pkl')
        
        print(f"Модель зарплат натренована. RMSE: {np.sqrt(mse):.2f}")
    
    def train_transition_model(self):
        print("Тренування моделі кар'єрних переходів...")
        
        # Ознаки
        features = ['from_position_encoded', 'to_position_encoded', 'num_skills',
                   'leadership_experience', 'has_certifications', 'company_size_encoded']
        
        X = self.transitions_data[features]
        y = self.transitions_data['successful']
        
        # Розділення даних
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Нормалізація
        self.transition_scaler = StandardScaler()
        X_train_scaled = self.transition_scaler.fit_transform(X_train)
        X_test_scaled = self.transition_scaler.transform(X_test)
        
        # Тренування моделі
        self.transition_model = GradientBoostingClassifier(n_estimators=100, random_state=42)
        self.transition_model.fit(X_train_scaled, y_train)
        
        # Оцінка якості
        y_pred = self.transition_model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Зберігаємо модель
        self.models['transition'] = self.transition_model
        self.scalers['transition'] = self.transition_scaler
        
        joblib.dump(self.transition_model, 'models/transition_model.pkl')
        joblib.dump(self.transition_scaler, 'models/transition_scaler.pkl')
        
        print(f"Модель переходів натренована. Точність: {accuracy:.3f}")
    
    def train_skills_similarity_model(self):
        print("Тренування моделі аналізу навичок...")
        
        # Створюємо матрицю TF-IDF для навичок
        skills_texts = []
        skills_categories = self.skills_data.groupby('skill')['category'].first()
        
        for skill, category in skills_categories.items():
            # Створюємо опис навички для TF-IDF
            text = f"{skill} {category}".lower()
            skills_texts.append(text)
        
        # TF-IDF векторизація
        self.skills_vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        skills_matrix = self.skills_vectorizer.fit_transform(skills_texts)
        
        # Зберігаємо
        self.vectorizers['skills'] = self.skills_vectorizer
        joblib.dump(self.skills_vectorizer, 'models/skills_vectorizer.pkl')
        
        print("Модель аналізу навичок готова")
    
    def load_models(self):
        try:
            self.salary_model = joblib.load('models/salary_model.pkl')
            self.salary_scaler = joblib.load('models/salary_scaler.pkl')
            self.transition_model = joblib.load('models/transition_model.pkl')
            self.transition_scaler = joblib.load('models/transition_scaler.pkl')
            self.skills_vectorizer = joblib.load('models/skills_vectorizer.pkl')
            
            self.models['salary'] = self.salary_model
            self.scalers['salary'] = self.salary_scaler
            self.models['transition'] = self.transition_model
            self.scalers['transition'] = self.transition_scaler
            self.vectorizers['skills'] = self.skills_vectorizer
            
            print("Моделі завантажено з файлів")
            return True
        except Exception:  # Ми замінили FileNotFoundError на Exception
            print("Моделі пошкоджені або відсутні. Буде проведено тренування нових.")
            return False
    
    def initialize_models(self):
        # Спробуємо завантажити збережені моделі
        if self.load_models():
            # Завантажуємо дані для енкодерів
            if os.path.exists('data/datasets/salaries.csv'):
                self.load_and_preprocess_data()
            return
        
        # Якщо моделей немає, створюємо та тренуємо
        print("Створення та тренування нових моделей...")
        
        # Завантажуємо датасети
        self.download_datasets()
        
        # Обробляємо дані
        self.load_and_preprocess_data()
        
        # Тренуємо моделі
        self.train_salary_model()
        self.train_transition_model()
        self.train_skills_similarity_model()
        
        print("Всі моделі готові до роботи!")
    
    def predict_salary(self, position, location, industry, num_skills, experience_years, has_degree=1, remote_work=0, skills_data=None):
        try:
            # Кодуємо категоріальні змінні
            position_encoded = self.encoders['position'].transform([position])[0]
            location_encoded = self.encoders['location'].transform([location])[0]
            industry_encoded = self.encoders['industry'].transform([industry])[0]
            
            # Створюємо вектор ознак
            features = np.array([[position_encoded, location_encoded, industry_encoded,
                                num_skills, experience_years, has_degree, remote_work]])
            
            # Нормалізуємо
            features_scaled = self.scalers['salary'].transform(features)
            
            # Прогнозуємо
            predicted_salary = self.models['salary'].predict(features_scaled)[0]
            
            # Коригуємо зарплати для реалістичності в Україні 2025
            position_multipliers = {
                'Trainee': 0.4, 'Intern': 0.4, 'Junior': 1.0, 'Middle': 2.2, 
                'Senior': 3.5, 'Lead': 4.5, 'Architect': 5.5, 'Principal': 6.0
            }
            multiplier = position_multipliers.get(position, 1.0)
            
            # Базова зарплата 20к для junior
            base = 20
            adjusted_salary = base * multiplier
            
            # НОВИЙ РОЗРАХУНОК БОНУСУ ЗА НАВИЧКИ з урахуванням рівнів
            skill_bonus = self._calculate_skills_bonus(skills_data, num_skills)
            experience_bonus = experience_years * 2  # +2к за рік досвіду
            
            final_salary = adjusted_salary + skill_bonus + experience_bonus
            
            # Мінімум на основі позиції, але без жорстких максимумів для навичок
            min_salaries = {'Trainee': 8, 'Intern': 8, 'Junior': 15, 'Middle': 35, 'Senior': 60, 'Lead': 80, 'Architect': 100}
            
            # Максимум застосовуємо тільки якщо бонус за навички малий
            # Це дозволяє експертам з сильними навичками отримувати більше
            if skill_bonus < 10:  # Якщо навички слабкі, застосовуємо ліміти
                max_salaries = {'Trainee': 15, 'Intern': 15, 'Junior': 30, 'Middle': 60, 'Senior': 90, 'Lead': 120, 'Architect': 150}
                max_sal = max_salaries.get(position, 100)
                final_salary = min(max_sal, final_salary)
            
            min_sal = min_salaries.get(position, 15)
            
            return max(min_sal, int(final_salary))
            
        except Exception as e:
            print(f"Помилка прогнозування зарплати: {e}")
            import traceback
            traceback.print_exc()
            # Fallback: реалістичні базові зарплати для України 2025 + обмежений бонус за навички
            base_salaries = {
                'Trainee': 8, 'Intern': 8, 'Junior': 18, 'Middle': 40, 
                'Senior': 65, 'Lead': 85, 'Architect': 110, 'Team Lead': 90
            }
            base_salary = base_salaries.get(position, 35)
            
            # Обмежуємо бонус за навички для реалістичності
            if skills_data:
                skill_bonus = self._calculate_skills_bonus(skills_data, num_skills) 
                # Для Trainee/Intern максимальний бонус 15к
                max_bonus = 15 if position in ['Trainee', 'Intern'] else 50
                skill_bonus = min(max_bonus, skill_bonus)
            else:
                skill_bonus = 0
                
            return base_salary + int(skill_bonus)
    
    def _calculate_skills_bonus(self, skills_data, num_skills):
        if not skills_data:
            # Fallback: старий метод тільки по кількості
            return (num_skills - 5) * 1.5
        
        total_bonus = 0
        skill_values = {
            # Високооплачувані навички 2025
            'Machine Learning': 8, 'AI': 8, 'Deep Learning': 8, 'Data Science': 7,
            'Python': 6, 'JavaScript': 5, 'TypeScript': 6, 'React': 5, 'Vue.js': 5,
            'Node.js': 5, 'Docker': 6, 'Kubernetes': 7, 'AWS': 7, 'Azure': 7,
            'PostgreSQL': 5, 'MongoDB': 4, 'Redis': 4, 'System Design': 8,
            'Microservices': 7, 'GraphQL': 6, 'Next.js': 5, 'Go': 6, 'Rust': 7,
            'Blockchain': 8, 'Web3': 8, 'Smart Contracts': 9, 'Solidity': 9,
            'DevOps': 6, 'CI/CD': 5, 'Terraform': 6, 'Team Leadership': 7,
            'Project Management': 6, 'Mentoring': 5
        }
        
        for skill in skills_data:
            if isinstance(skill, dict):
                skill_name = skill.get('name', '')
                raw_level = skill.get('level', 1)
                
                # Конвертуємо рівень: якщо > 5, то це проценти (0-100), інакше це 1-5
                if raw_level > 5:
                    # Конвертуємо з процентів (0-100) в рівні (1-5)
                    skill_level = max(1, min(5, int(raw_level / 20) + 1))
                else:
                    skill_level = max(1, min(5, raw_level))
            else:
                skill_name = skill
                skill_level = 3  # Середній рівень за замовчуванням
            
            # Базова вартість навички
            base_value = skill_values.get(skill_name, 3)  # 3к базово
            
            # Множник за рівень: 1->0.5, 2->0.7, 3->1.0, 4->1.3, 5->1.6
            level_multiplier = 0.3 + (skill_level * 0.26)
            
            skill_bonus = base_value * level_multiplier
            total_bonus += skill_bonus
        
        # Обмежуємо максимальний бонус
        return min(total_bonus, 50)  # Максимум +50к за навички
    
    def _simulate_skill_growth(self, skills_data, years):
        if not skills_data:
            return None
        
        improved_skills = []
        for skill in skills_data:
            if isinstance(skill, dict):
                skill_name = skill.get('name', '')
                raw_level = skill.get('level', 1)
                
                # Конвертуємо рівень: якщо > 5, то це проценти (0-100), інакше це 1-5
                if raw_level > 5:
                    # Конвертуємо з процентів (0-100) в рівні (1-5)
                    skill_level = max(1, min(5, int(raw_level / 20) + 1))
                else:
                    skill_level = max(1, min(5, raw_level))
                
                # Симулюємо ріст рівня навички (максимум +1 рівень за 2 роки)
                growth = min(years // 2, 2)  # Максимум +2 рівні за 4+ роки
                new_level = min(5, skill_level + growth)  # Максимум 5 рівень
                
                improved_skills.append({
                    'name': skill_name,
                    'level': new_level
                })
            else:
                # Якщо навичка як строка, додаємо з середнім рівнем
                improved_skills.append({
                    'name': skill,
                    'level': min(5, 3 + years // 2)
                })
        
        return improved_skills
    
    def predict_transition_success(self, from_position, to_position, num_skills, leadership_exp=0, certifications=0, company_size='Medium'):
        try:
            # Кодуємо позиції
            from_encoded = self.encoders['transition_position'].transform([from_position])[0]
            to_encoded = self.encoders['transition_position'].transform([to_position])[0]
            company_encoded = self.encoders['company_size'].transform([company_size])[0]
            
            # Створюємо вектор ознак
            features = np.array([[from_encoded, to_encoded, num_skills, 
                                leadership_exp, certifications, company_encoded]])
            
            # Нормалізуємо
            features_scaled = self.scalers['transition'].transform(features)
            
            # Прогнозуємо ймовірність
            probability = self.models['transition'].predict_proba(features_scaled)[0][1]
            
            return min(0.95, max(0.1, probability))  # Обмежуємо діапазон
            
        except Exception as e:
            print(f"Помилка прогнозування переходу: {e}")
            # Fallback: базова ймовірність
            return 0.6
    
    def get_skills_recommendations(self, current_skills, target_position):
        # Базові рекомендації по позиціях
        position_skills = {
            'Middle': ['JavaScript', 'Python', 'SQL', 'Git', 'REST API'],
            'Senior': ['System Design', 'Docker', 'Testing', 'Code Review', 'Leadership'],
            'Lead': ['Project Management', 'Mentoring', 'Architecture', 'Communication'],
            'Architect': ['System Architecture', 'Technical Strategy', 'Team Leadership']
        }
        
        recommended_skills = position_skills.get(target_position, [])
        
        # Фільтруємо навички, які користувач вже має
        current_skill_names = []
        for skill in current_skills:
            if isinstance(skill, dict):
                current_skill_names.append(skill['name'])
            else:
                current_skill_names.append(skill)
        
        missing_skills = [skill for skill in recommended_skills if skill not in current_skill_names]
        
        return missing_skills[:5]  # Повертаємо топ-5
    
    def analyze_market_trends(self, skills):
        if not hasattr(self, 'skills_data'):
            return {}
        
        trends = {}
        for skill in skills:
            skill_name = skill if isinstance(skill, str) else skill['name']
            
            # Шукаємо дані по навичці
            skill_data = self.skills_data[self.skills_data['skill'] == skill_name]
            
            if not skill_data.empty:
                # Розраховуємо тренд
                recent_demand = skill_data['demand_score'].tail(3).mean()
                older_demand = skill_data['demand_score'].head(3).mean()
                
                trend_percentage = ((recent_demand - older_demand) / older_demand) * 100 if older_demand > 0 else 0
                
                trends[skill_name] = {
                    'current_demand': int(recent_demand),
                    'trend_percentage': round(trend_percentage, 1),
                    'job_postings': int(skill_data['job_postings'].tail(1).iloc[0]),
                    'salary_bonus': round(skill_data['avg_salary_bonus'].mean(), 1)
                }
            else:
                # Дефолтні значення для невідомих навичок
                trends[skill_name] = {
                    'current_demand': 75,
                    'trend_percentage': 5.0,
                    'job_postings': 150,
                    'salary_bonus': 10.0
                }
        
        return trends
    
    def predict_salary_growth(self, current_position, target_position, current_salary=None, years=5, with_career_growth=True, skills_data=None):
        if not current_salary:
            current_salary = self.predict_salary(current_position, 'Київ', 'Fintech', 8, 2, skills_data=skills_data)
        
        # Реалістичні параметри для України 2025
        salary_progression = []
        annual_inflation = 0.08  # 8% річна інфляція (реалістично)
        
        # Різні сценарії росту
        if with_career_growth:
            skill_development_bonus = 0.12  # 12% за розвиток навичок
            career_transition_year = min(3, years)  # Перехід через 3 роки або раніше
        else:
            skill_development_bonus = 0.03  # 3% мінімальний ріст
            career_transition_year = None
        
        current_base_salary = current_salary
        
        for year in range(years + 1):
            if year == 0:
                # Поточний рік
                salary = current_base_salary
                position = current_position
            else:
                # Попередня зарплата (з попереднього року)
                prev_salary = salary_progression[year - 1]['salary_grn']
                
                if with_career_growth and year == career_transition_year:
                    # Кар'єрний перехід з підвищенням 20-35%
                    # Симулюємо покращення навичок до моменту переходу
                    improved_skills = self._simulate_skill_growth(skills_data, year)
                    target_base_salary = self.predict_salary(target_position, 'Київ', 'Fintech', 12, year + 3, skills_data=improved_skills)
                    # Розрахуємо перехід як 25% підвищення від поточної
                    career_boost = 1.25
                    salary = int(prev_salary * career_boost)
                    position = target_position
                else:
                    # Щорічне зростання = інфляція + розвиток навичок
                    if year <= career_transition_year if career_transition_year else years:
                        # До переходу або без переходу
                        annual_growth = annual_inflation + skill_development_bonus
                        position = current_position
                    else:
                        # Після переходу - менший ріст (стабілізація)
                        annual_growth = annual_inflation + 0.05
                        position = target_position
                    
                    salary = int(prev_salary * (1 + annual_growth))
                
                # Обмежуємо мінімальне та максимальне зростання
                if year > 0:
                    min_salary = int(current_base_salary * (1.05 ** year))  # Мінімум 5% на рік
                    max_salary = int(current_base_salary * (1.25 ** year))  # Максимум 25% на рік
                    salary = max(min_salary, min(salary, max_salary))
            
            salary_progression.append({
                'year': year,
                'position': position,
                'salary_grn': int(salary)
            })
        
        return salary_progression

    def generate_career_roadmap(self, current_position, target_position, current_skills):
        roadmap = {
            'duration_months': 12,
            'success_probability': 0.7,
            'steps': [],
            'required_skills': [],
            'estimated_timeline': {}
        }
        
        # Прогнозуємо успішність переходу
        num_skills = len(current_skills) if current_skills else 3
        success_prob = self.predict_transition_success(current_position, target_position, num_skills)
        roadmap['success_probability'] = round(success_prob, 2)
        
        # Рекомендовані навички
        missing_skills = self.get_skills_recommendations(current_skills, target_position)
        roadmap['required_skills'] = missing_skills
        
        # Генеруємо кроки
        if target_position in ['Middle', 'Senior']:
            roadmap['steps'] = [
                {
                    'phase': 'Підготовка (1-3 місяці)',
                    'actions': [
                        'Оцініть поточні навички',
                        'Створіть план навчання',
                        'Почніть вивчати ключові технології'
                    ]
                },
                {
                    'phase': 'Розвиток (4-8 місяців)',
                    'actions': [
                        'Працюйте над проектами',
                        'Отримайте ментора',
                        'Беріть участь у code review'
                    ]
                },
                {
                    'phase': 'Застосування (9-12 місяців)',
                    'actions': [
                        'Шукайте нові можливості',
                        'Готуйтеся до співбесід',
                        'Збирайте портфоліо'
                    ]
                }
            ]
        
        return roadmap

# Тестування ML Engine (якщо запускається окремо)
if __name__ == "__main__":
    print("Тестування ML Engine...")
    
    # Створюємо екземпляр
    ml_engine = MLEngine()
    
    # Тестуємо прогнозування зарплати
    salary = ml_engine.predict_salary('Middle', 'Київ', 'Fintech', 8, 3.5)
    print(f"Прогнозована зарплата: {salary} тис грн")
    
    # Тестуємо прогнозування переходу
    success = ml_engine.predict_transition_success('Middle', 'Senior', 10, 1, 1)
    print(f"Ймовірність успішного переходу: {success:.2%}")
    
    print("Тестування завершено успішно!")
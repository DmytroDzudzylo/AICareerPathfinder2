#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
import time
import json
import random
from datetime import datetime


class AICareerPathfinderTester:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.current_user = None
        self.test_results = []

    def log(self, message, status="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] [{status}] {message}"
        print(log_entry)
        self.test_results.append(log_entry)

    def test_api_call(self, method, endpoint, data=None, description=""):
        """Універсальний метод для тестування API"""
        url = f"{self.base_url}{endpoint}"
        self.log(f"Testing {method} {endpoint} - {description}")

        try:
            if method == "GET":
                response = self.session.get(url)
            elif method == "POST":
                response = self.session.post(url, json=data)
            elif method == "PUT":
                response = self.session.put(url, json=data)
            elif method == "DELETE":
                response = self.session.delete(url)

            self.log(f"Response: {response.status_code} - {response.reason}")

            if response.status_code >= 400:
                self.log(f"ERROR Response: {response.text}", "ERROR")
                return False, None

            try:
                return True, response.json()
            except:
                return True, response.text

        except Exception as e:
            self.log(f"Request failed: {e}", "ERROR")
            return False, None

    def test_user_registration_and_login(self, user_data):
        """Тестує реєстрацію та вхід користувача"""
        self.log("=== ТЕСТУВАННЯ РЕЄСТРАЦІЇ ТА ВХОДУ ===")

        # 1. Реєстрація
        success, response = self.test_api_call(
            "POST", "/api/auth/register",
            user_data,
            "Реєстрація користувача"
        )

        if not success:
            return False

        # 2. Вхід
        login_data = {
            "email": user_data["email"],
            "password": user_data["password"]
        }

        success, response = self.test_api_call(
            "POST", "/api/auth/login",
            login_data,
            "Вхід користувача"
        )

        if success and response:
            self.current_user = response
            self.log(f"Успішний вхід як: {response.get('first_name', 'Unknown')}")
            return True
        return False

    def test_profile_operations(self, profile_updates):
        """Тестує операції з профілем"""
        self.log("=== ТЕСТУВАННЯ ОПЕРАЦІЙ З ПРОФІЛЕМ ===")

        # 1. Отримання профілю
        success, profile = self.test_api_call(
            "GET", "/api/user/profile",
            description="Отримання поточного профілю"
        )

        if not success:
            return False

        self.log(f"Поточний профіль: {profile.get('first_name')} {profile.get('last_name')}")

        # 2. Оновлення профілю
        success, updated_profile = self.test_api_call(
            "PUT", "/api/user/profile",
            profile_updates,
            "Оновлення профілю користувача"
        )

        if success:
            self.log(f"Профіль оновлено: {updated_profile.get('target_position', 'N/A')}")
            return True
        return False

    def test_dashboard_data(self):
        """Тестує завантаження даних дашборду"""
        self.log("=== ТЕСТУВАННЯ ДАШБОРДУ ===")

        success, dashboard = self.test_api_call(
            "GET", "/api/dashboard/overview",
            description="Отримання даних дашборду"
        )

        if success and dashboard:
            self.log(f"Прогрес кар'єри: {dashboard.get('career_progress', 0)}%")
            self.log(f"Кількість навичок: {len(dashboard.get('skills_summary', []))}")
            return True
        return False

    def test_skills_analysis(self):
        """Тестує аналіз навичок"""
        self.log("=== ТЕСТУВАННЯ АНАЛІЗУ НАВИЧОК ===")

        success, skills = self.test_api_call(
            "GET", "/api/skills/analysis",
            description="Отримання аналізу навичок"
        )

        if success and skills:
            recommended = skills.get('recommended_skills', [])
            self.log(f"Рекомендовані навички: {len(recommended)}")
            if recommended:
                self.log(f"Топ-рекомендація: {recommended[0].get('name', 'N/A')}")
            return True
        return False

    def test_career_path(self):
        """Тестує візуалізацію кар'єрного шляху"""
        self.log("=== ТЕСТУВАННЯ КАР'ЄРНОГО ШЛЯХУ ===")

        success, career_data = self.test_api_call(
            "GET", "/api/career/path-visualization",
            description="Отримання даних кар'єрного шляху"
        )

        if success and career_data:
            self.log(f"Знайдено кар'єрний шлях із {len(career_data.get('nodes', []))} вузлами")
            return True
        return False

    def test_salary_prediction(self):
        """Тестує прогноз зарплати"""
        self.log("=== ТЕСТУВАННЯ ПРОГНОЗУ ЗАРПЛАТИ ===")

        test_data = {
            "position": "Senior Developer",
            "experience": 5,
            "location": "Kyiv",
            "skills": ["Python", "JavaScript", "React"]
        }

        success, salary = self.test_api_call(
            "POST", "/api/salary/prediction",
            test_data,
            "Отримання прогнозу зарплати"
        )

        if success and salary:
            prediction = salary.get('prediction', {})
            self.log(f"Прогноз зарплати: ${prediction.get('min', 0)} - ${prediction.get('max', 0)}")
            return True
        return False

    def test_ai_consultant(self):
        """Тестує AI консультанта"""
        self.log("=== ТЕСТУВАННЯ AI КОНСУЛЬТАНТА ===")

        test_message = {
            "message": "Як мені стати Senior Developer?",
            "context": "career_advice"
        }

        success, response = self.test_api_call(
            "POST", "/api/chat/message",
            test_message,
            "Відправка повідомлення AI консультанту"
        )

        if success and response:
            self.log(f"AI відповідь отримана: {len(response.get('response', ''))} символів")
            return True
        return False

    def test_simulator_options(self):
        """Тестує опції симулятора"""
        self.log("=== ТЕСТУВАННЯ СИМУЛЯТОРА ===")

        success, options = self.test_api_call(
            "GET", "/api/simulator/options",
            description="Отримання опцій симулятора"
        )

        if success and options:
            positions = options.get('positions', {})
            self.log(f"Доступно позицій у симуляторі: {len(positions)}")
            return True
        return False

    def test_market_trends(self):
        """Тестує ринкові тренди"""
        self.log("=== ТЕСТУВАННЯ РИНКОВИХ ТРЕНДІВ ===")

        success, trends = self.test_api_call(
            "GET", "/api/market/trends",
            description="Отримання ринкових трендів"
        )

        if success and trends:
            trending_skills = trends.get('trending_skills', [])
            self.log(f"Трендових навичок: {len(trending_skills)}")
            return True
        return False

    def test_logout(self):
        """Тестує вихід користувача"""
        self.log("=== ТЕСТУВАННЯ ВИХОДУ ===")

        success, response = self.test_api_call(
            "POST", "/api/auth/logout",
            description="Вихід користувача"
        )

        if success:
            self.current_user = None
            self.log("Успішний вихід із системи")
            return True
        return False

    def run_full_test_suite(self, user1_data, user2_data):
        """Запускає повний набір тестів"""
        self.log("=" * 80)
        self.log("ПОЧАТОК КОМПЛЕКСНОГО ТЕСТУВАННЯ AI CAREER PATHFINDER")
        self.log("=" * 80)

        # Тест 1: Перший користувач
        self.log("\n🧪 ТЕСТУВАННЯ КОРИСТУВАЧА #1")
        if not self.test_user_registration_and_login(user1_data):
            self.log("КРИТИЧНА ПОМИЛКА: Не вдалося зареєструватися/увійти", "ERROR")
            return False

        # Оновлення профілю першого користувача
        profile_updates_1 = {
            "current_position": "Middle Frontend Developer",
            "target_position": "Senior Full Stack Developer",
            "experience_level": "middle",
            "location": "Kyiv",
            "industry": "IT",
            "expected_salary": "3000-5000 USD",
            "skills": [
                {"name": "React", "level": 85},
                {"name": "JavaScript", "level": 90},
                {"name": "Node.js", "level": 75},
                {"name": "Python", "level": 60}
            ],
            "career_goals": [
                "Стати Team Lead через 2 роки",
                "Вивчити архітектуру мікросервісів",
                "Отримати сертифікацію AWS"
            ]
        }

        if not self.test_profile_operations(profile_updates_1):
            self.log("ПОМИЛКА: Проблеми з профілем користувача #1", "ERROR")
            return False

        # Тестування всіх вкладок для першого користувача
        tests = [
            self.test_dashboard_data,
            self.test_skills_analysis,
            self.test_career_path,
            self.test_salary_prediction,
            self.test_ai_consultant,
            self.test_simulator_options,
            self.test_market_trends
        ]

        for test_func in tests:
            if not test_func():
                self.log(f"ПОМИЛКА в тесті: {test_func.__name__}", "ERROR")

        # Вихід першого користувача
        if not self.test_logout():
            self.log("ПОМИЛКА при виході користувача #1", "ERROR")

        # Тест 2: Другий користувач
        self.log("\n🧪 ТЕСТУВАННЯ КОРИСТУВАЧА #2")
        if not self.test_user_registration_and_login(user2_data):
            self.log("КРИТИЧНА ПОМИЛКА: Не вдалося зареєструватися/увійти користувачу #2", "ERROR")
            return False

        # Оновлення профілю другого користувача
        profile_updates_2 = {
            "current_position": "Junior Backend Developer",
            "target_position": "DevOps Engineer",
            "experience_level": "junior",
            "location": "Lviv",
            "industry": "FinTech",
            "expected_salary": "2000-3500 USD",
            "skills": [
                {"name": "Python", "level": 80},
                {"name": "Docker", "level": 70},
                {"name": "Kubernetes", "level": 50},
                {"name": "AWS", "level": 60},
                {"name": "Linux", "level": 75}
            ],
            "career_goals": [
                "Освоїти CI/CD через 6 місяців",
                "Вивчити Terraform",
                "Стати Senior DevOps Engineer"
            ]
        }

        if not self.test_profile_operations(profile_updates_2):
            self.log("ПОМИЛКА: Проблеми з профілем користувача #2", "ERROR")
            return False

        # Тестування всіх вкладок для другого користувача
        for test_func in tests:
            if not test_func():
                self.log(f"ПОМИЛКА в тесті для користувача #2: {test_func.__name__}", "ERROR")

        # Вихід другого користувача
        if not self.test_logout():
            self.log("ПОМИЛКА при виході користувача #2", "ERROR")

        self.log("=" * 80)
        self.log("КОМПЛЕКСНЕ ТЕСТУВАННЯ ЗАВЕРШЕНО")
        self.log("=" * 80)

        return True

    def generate_report(self):
        """Генерує звіт про тестування"""
        return "\n".join(self.test_results)


def main():
    # Дані для тестування користувачів
    user1_data = {
        "email": "test.user1@example.com",
        "password": "SecurePass123!",
        "first_name": "Олексій",
        "last_name": "Коваленко"
    }

    user2_data = {
        "email": "test.user2@example.com",
        "password": "AnotherPass456!",
        "first_name": "Марія",
        "last_name": "Шевченко"
    }

    # Запуск тестування
    tester = AICareerPathfinderTester()

    # Даємо серверу час запуститися
    time.sleep(2)

    # Перевірка доступності сервера
    try:
        response = requests.get("http://localhost:5000")
        if response.status_code != 200:
            print("ПОМИЛКА: Сервер недоступний!")
            return
    except:
        print("КРИТИЧНА ПОМИЛКА: Не вдається підключитися до сервера!")
        return

    print("Сервер доступний, починаємо тестування...")

    success = tester.run_full_test_suite(user1_data, user2_data)

    # Генерація звіту
    report = tester.generate_report()

    # Збереження звіту
    with open("comprehensive_test_report.txt", "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\n{'=' * 80}")
    print("РЕЗУЛЬТАТ ТЕСТУВАННЯ:")
    print("✅ УСПІШНО" if success else "❌ ПРОВАЛЕНО")
    print(f"Звіт збережено у: comprehensive_test_report.txt")
    print(f"{'=' * 80}")


if __name__ == "__main__":
    main()
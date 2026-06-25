import os
from dotenv import load_dotenv
import json
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Безпечний імпорт Gemini API
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError as e:
    print(f"Попередження: Google Generative AI не доступний: {e}")
    GEMINI_AVAILABLE = False
    genai = None


class AICareerConsultant:
    
    def __init__(self):
        load_dotenv()

        if not GEMINI_AVAILABLE:
            print("Попередження: AI консультант працює в режимі заглушки")
            self.model = None
            return
            
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            print("Попередження: GEMINI_API_KEY не встановлений, використовується режим заглушки")
            self.model = None
            return
        
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            print("AI консультант успішно ініціалізований з Gemini API")
        except Exception as e:
            print(f"Помилка ініціалізації Gemini API: {e}")
            self.model = None
        
        # Ініціалізуємо конфігурацію незалежно від доступності API
        self._init_configuration()
    
    def _init_configuration(self):
        # Регламентовані категорії запитів
        self.allowed_topics = {
            'career_transition': 'карєрні переходи',
            'skills_development': 'розвиток навичок',
            'salary_negotiation': 'переговори про зарплату',
            'interview_prep': 'підготовка до співбесід',
            'tech_trends': 'технологічні тренди',
            'work_life_balance': 'робочий баланс',
            'remote_work': 'віддалена робота',
            'team_leadership': 'лідерство та управління',
            'learning_path': 'шляхи навчання',
            'freelance_consulting': 'фріланс та консалтинг'
        }
        
        self.forbidden_topics = [
            'політика', 'релігія', 'особисте життя', 'медичні поради', 
            'юридичні консультації', 'інвестиції', 'криптовалюта',
            'азартні ігри', 'нелегальна діяльність'
        ]
    
    def _create_system_prompt(self, user_profile: Dict) -> str:

        
        return f"""Ви - AI консультант з IT карьери "CareerBot". Ваші правила:

СТРОГО ДОЗВОЛЕНІ ТЕМИ:
- Карєрні переходи в IT (Junior→Middle→Senior→Lead)
- Технічні навички та їх розвиток
- Зарплатні переговори та оцінка ринку
- Підготовка до технічних співбесід
- IT тренди та технології 2024-2025
- Work-life balance для розробників
- Віддалена робота та гібридні моделі
- Технічне лідерство та менеджмент
- Шляхи навчання програмування
- Фріланс та IT консалтинг

ЗАБОРОНЕНІ ТЕМИ: політика, релігія, медицина, юридичні поради, інвестиції

ПРОФІЛЬ КОРИСТУВАЧА:
- Позиція: {user_profile.get('current_position', 'не вказана')}
- Рівень: {user_profile.get('experience_level', 'не вказаний')}
- Навички: {', '.join([skill['name'] if isinstance(skill, dict) else skill for skill in user_profile.get('skills', [])])[:100]}
- Цільова позиція: {user_profile.get('target_position', 'не вказана')}
- Локація: {user_profile.get('location', 'не вказана')}

ФОРМАТ ВІДПОВІДЕЙ:
1. Коротко та по суті (максимум 200 слів)
2. Конкретні рекомендації, не загальні фрази
3. Враховувати профіль користувача
4. Додавати 2-3 практичні кроки
5. Закінчувати запитанням для продовження діалогу

СТИЛЬ:
- Дружній але професійний
- Використовувати українську мову
- Емодзі тільки в кінці повідомлення (1-2 максимум)
- Конкретні цифри та факти, якщо це можливо

Якщо запитання не по темі - ввічливо перенаправити на IT карєру."""

    def _is_topic_allowed(self, message: str) -> Tuple[bool, str]:
        # ТИМЧАСОВО: Дозволяємо все, щоб протестувати роботу
        print(f"DEBUG: Перевірка теми для повідомлення: {message}")
        return True, ""
    
    def _get_topic_keywords(self, topic: str) -> List[str]:
        keywords_map = {
            'career_transition': ['перехід', 'карєра', 'позиція', 'junior', 'middle', 'senior', 'lead', 'зростання'],
            'skills_development': ['навички', 'вивчити', 'навчання', 'курси', 'розвиток', 'технології'],
            'salary_negotiation': ['зарплата', 'оплата', 'переговори', 'підвищення', 'грошi', 'винагорода'],
            'interview_prep': ['співбесіда', 'інтервю', 'підготовка', 'запитання', 'тести', 'завдання'],
            'tech_trends': ['тренди', 'нові технології', 'майбутнє', 'популярне', 'актуальне'],
            'work_life_balance': ['баланс', 'відпочинок', 'переробки', 'стрес', 'вигорання'],
            'remote_work': ['віддалено', 'дистанційно', 'дому', 'офіс', 'гібрид'],
            'team_leadership': ['лідерство', 'команда', 'управління', 'менеджмент', 'керування'],
            'learning_path': ['вивчати', 'план навчання', 'шлях розвитку', 'що почати'],
            'freelance_consulting': ['фріланс', 'консалтинг', 'проекти', 'клієнти', 'замовлення']
        }
        return keywords_map.get(topic, [])
    
    def get_response(self, message: str, user_profile: Dict, conversation_history: List[Dict] = None) -> Dict:
        try:
            # Перевірка теми
            is_allowed, redirect_message = self._is_topic_allowed(message)
            if not is_allowed:
                return {
                    'response': redirect_message,
                    'type': 'redirect',
                    'timestamp': datetime.now().isoformat(),
                    'token_usage': 0
                }
            
            # Якщо API недоступний, використовуємо заглушку
            if not self.model:
                return self._get_fallback_response(message, user_profile)
            
            # Створюємо промпт
            system_prompt = self._create_system_prompt(user_profile)
            
            # Формуємо контекст розмови
            context = ""
            if conversation_history:
                context = "\\n\\nПопередня розмова:\\n"
                for msg in conversation_history[-3:]:  # Останні 3 повідомлення
                    context += f"Користувач: {msg.get('user_message', '')}\\n"
                    context += f"Консультант: {msg.get('bot_response', '')}\\n"
            
            # Створюємо повний промпт
            full_prompt = f"{system_prompt}\\n\\nПоточне запитання користувача: {message}{context}\\n\\nВідповідь:"
            
            # Отримуємо відповідь від Gemini
            print("DEBUG: Відправляю запит до Google Gemini...")
            response = self.model.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    candidate_count=1,
                    max_output_tokens=300,
                    temperature=0.7,
                )
            )
            print(f"DEBUG: Відповідь отримана! Текст: {response.text[:50]}...")
            # Перевіряємо відповідь на безпеку
            if response.prompt_feedback.block_reason:
                return {
                    'response': 'Вибачте, не можу відповісти на це запитання. Давайте поговоримо про ваш IT розвиток! 🚀',
                    'type': 'safety_block',
                    'timestamp': datetime.now().isoformat(),
                    'token_usage': 0
                }
            
            ai_response = response.text.strip()
            
            # Додаткова валідація відповіді
            cleaned_response = self._validate_response(ai_response, user_profile)
            
            return {
                'response': cleaned_response,
                'type': 'success',
                'timestamp': datetime.now().isoformat(),
                'token_usage': len(response.text.split()) if response.text else 0
            }
            
        except Exception as e:
            print(f"Помилка AI консультанта: {e}")
            import traceback
            traceback.print_exc()
            return {
                'response': 'Вибачте, виникла технічна помилка. Спробуйте ще раз або перефразуйте запитання. 🔧',
                'type': 'error',
                'timestamp': datetime.now().isoformat(),
                'token_usage': 0
            }
    
    def _validate_response(self, response: str, user_profile: Dict) -> str:
        # Обрізаємо занадто довгі відповіді
        if len(response) > 800:
            sentences = response.split('.')
            response = '. '.join(sentences[:4]) + '.'
        
        # Додаємо персоналізацію якщо потрібно
        current_position = user_profile.get('current_position', '')
        if current_position and current_position.lower() not in response.lower():
            if len(response) < 600:
                response += f" Враховуючи вашу позицію {current_position}, рекомендую зосередитись на цих аспектах."
        
        # Перевіряємо наявність емодзі в кінці
        if not re.search(r'[🚀💼🎯📈💡🔧⭐🌟]', response[-10:]):
            response += ' 🚀'
        
        return response
    
    def _get_fallback_response(self, message: str, user_profile: Dict) -> Dict:

        fallback_responses = [
            "Вибачте, AI консультант тимчасово недоступний. Рекомендую зосередитись на розвитку ключових навичок для вашої позиції. 🚀",
            "Наразі сервіс AI консультанта в технічному обслуговуванні. Можу порекомендувати переглянути актуальні IT тренди та курси. 💼",
            "AI консультант тимчасово офлайн. Спробуйте проаналізувати свої поточні навички та визначити точки росту. 🎯"
        ]
        
        import random
        response = random.choice(fallback_responses)
        
        return {
            'response': response,
            'type': 'fallback',
            'timestamp': datetime.now().isoformat(),
            'token_usage': 0
        }
    
    def get_quick_suggestions(self, user_profile: Dict) -> List[str]:
        suggestions = []
        
        current_pos = user_profile.get('current_position', '').lower()
        target_pos = user_profile.get('target_position', '').lower()
        skills = user_profile.get('skills', [])
        
        # Базові запитання
        if current_pos:
            if target_pos and target_pos != current_pos:
                suggestions.append(f"Як перейти з {current_pos} на {target_pos}?")
            suggestions.append(f"Які навички потрібні для {current_pos}?")
        else:
            suggestions.append("Як обрати свій перший напрямок в IT?")
        
        # На основі навичок
        if skills:
            skill_names = [skill['name'] if isinstance(skill, dict) else skill for skill in skills[:2]]
            suggestions.append(f"Як розвивати {', '.join(skill_names)}?")
        
        # Загальні популярні запитання
        general_suggestions = [
            "Як підготуватись до технічної співбесіди?",
            "Які IT тренди актуальні зараз?",
            "Як збільшити зарплату в IT?",
            "Віддалена робота: плюси і мінуси?",
            "Як побудувати кар'єру в IT?"
        ]
        
        # Додаємо загальні якщо мало персональних
        while len(suggestions) < 4 and general_suggestions:
            suggestions.append(general_suggestions.pop(0))
        
        return suggestions[:4]


# Допоміжні функції для інтеграції
def get_ai_consultant():
    return AICareerConsultant()

def format_conversation_for_storage(user_message: str, bot_response: str, user_id: str) -> Dict:
    return {
        'user_id': user_id,
        'user_message': user_message,
        'bot_response': bot_response,
        'timestamp': datetime.now().isoformat(),
        'message_type': 'chat'
    }
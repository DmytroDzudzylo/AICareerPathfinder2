import os
import google.generativeai as genai
from dotenv import load_dotenv

# Завантажуємо ключ
load_dotenv()
api_key = os.getenv('GEMINI_API_KEY')

if not api_key:
    print("ПОМИЛКА: Ключ не знайдено в .env файлі!")
else:
    print(f"Ключ знайдено: {api_key[:5]}...*****")

    try:
        genai.configure(api_key=api_key)

        print("\n--- Список доступних моделей ---")
        found = False
        for m in genai.list_models():
            # Нам цікаві тільки ті, що вміють генерувати текст (generateContent)
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
                found = True

        if not found:
            print("Моделей не знайдено. Можливо, проблема з доступом API.")

    except Exception as e:
        print(f"\nКритична помилка при підключенні: {e}")
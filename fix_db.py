import sqlite3
from datetime import datetime


def fix_database_final():
    db_name = 'career_pathfinder.db'
    print(f"Підключення до {db_name}...")
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # 1. Зносимо таблицю знову
    print("Видалення таблиці chat_conversations...")
    cursor.execute('DROP TABLE IF EXISTS chat_conversations')

    # 2. Створюємо залізну версію таблиці
    print("Створення повної структури...")
    cursor.execute('''
    CREATE TABLE chat_conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        user_message TEXT,
        bot_response TEXT,

        -- Часові мітки (додаємо обидві, щоб точно спрацювало)
        timestamp TEXT,
        created_at TEXT, 

        -- Типи та метадані
        message_type TEXT DEFAULT 'chat',
        response_type TEXT,
        token_usage INTEGER DEFAULT 0
    )
    ''')

    conn.commit()
    conn.close()
    print("Успіх! Всі необхідні колонки додано.")


if __name__ == "__main__":
    fix_database_final()
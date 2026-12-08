import sqlite3
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')

# Удалить старую таблицу
conn = sqlite3.connect('db.sqlite3')
conn.execute('DROP TABLE IF EXISTS main_дипломы_слушателей')
conn.commit()

# Создать новую с правильной структурой
sql = """
CREATE TABLE main_дипломы_слушателей (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    Слушатель_id INTEGER NOT NULL UNIQUE REFERENCES main_слушатели(id),
    Тип_образования VARCHAR(20) NOT NULL DEFAULT 'среднее_проф',
    Номер_диплома VARCHAR(50) NOT NULL DEFAULT '',
    Образовательная_организация VARCHAR(255) NOT NULL DEFAULT '',
    Год_окончания INTEGER
);
"""

conn.execute(sql)
conn.commit()
conn.close()
print("Table recreated with correct structure!")

import sqlite3

conn = sqlite3.connect('db.sqlite3')
conn.execute('PRAGMA foreign_keys=OFF')

sql = """
CREATE TABLE IF NOT EXISTS main_дипломы_слушателей (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    Тип_образования VARCHAR(20) NOT NULL,
    Номер_диплома VARCHAR(50) NOT NULL,
    Образовательная_организация VARCHAR(255) NOT NULL,
    Год_окончания INTEGER,
    Слушатель_id INTEGER NOT NULL UNIQUE REFERENCES main_слушатели(id)
);
"""

conn.execute(sql)
conn.commit()
conn.close()
print("Table created successfully!")

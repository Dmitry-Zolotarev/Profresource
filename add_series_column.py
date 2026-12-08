import sqlite3

conn = sqlite3.connect('db.sqlite3')

# Добавить колонку Серия_диплома
conn.execute("ALTER TABLE main_дипломы_слушателей ADD COLUMN Серия_диплома VARCHAR(50) NOT NULL DEFAULT ''")

conn.commit()
conn.close()
print("Column 'Серия_диплома' added successfully!")

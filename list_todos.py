import sqlite3

conn = sqlite3.connect('todos.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()
cursor.execute('SELECT * FROM todos ORDER BY todo_id')
rows = cursor.fetchall()

if rows:
    print("Todos:")
    for row in rows:
        status = "✓" if row['completed'] else "○"
        print(f"  {status} ID: {row['todo_id']}, Content: {row['content']}, Completed: {bool(row['completed'])}")
else:
    print("No todos found in the database.")

conn.close()


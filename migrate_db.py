import sqlite3

def add_column_if_not_exists(table, column, column_type):
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [col[1] for col in cursor.fetchall()]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")
        conn.commit()
        print(f"Добавлена колонка {column} в таблицу {table}")
    else:
        print(f"Колонка {column} уже существует в таблице {table}")
    conn.close()

add_column_if_not_exists('products', 'cost_price', 'FLOAT')
add_column_if_not_exists('products', 'image', 'VARCHAR(300)')
add_column_if_not_exists('customers', 'bonus_points', 'INTEGER DEFAULT 0')
add_column_if_not_exists('customers', 'total_spent', 'FLOAT DEFAULT 0.0')
add_column_if_not_exists('customers', 'image', 'VARCHAR(300)')
add_column_if_not_exists('users', 'email', 'VARCHAR(100)')
add_column_if_not_exists('sale_items', 'discount', 'FLOAT DEFAULT 0.0')
add_column_if_not_exists('customers', 'user_id', 'INTEGER REFERENCES users(id)')

conn = sqlite3.connect('store.db')
cursor = conn.cursor()
cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_customers_user_id ON customers(user_id)")
conn.commit()
conn.close()
print("Готово!")
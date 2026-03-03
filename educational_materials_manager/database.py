import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime

class Database:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        try:
            self.connection = psycopg2.connect(
                host="localhost",
                database="oqy_materials",
                user="postgres",
                password="systim",
                port="5432"
            )
            print("✅ PostgreSQL-ге қосылу сәтті")
        except Exception as e:
            print(f"❌ Қосылу қатесі: {e}")

    def init_db(self):
        try:
            with self.connection.cursor() as cursor:
                # Создаем таблицы если они не существуют
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS app_user (
                        id SERIAL PRIMARY KEY,
                        username VARCHAR(50) UNIQUE NOT NULL,
                        email VARCHAR(100) UNIQUE NOT NULL,
                        password_hash VARCHAR(255) NOT NULL,
                        full_name VARCHAR(200) NOT NULL,
                        role VARCHAR(20) DEFAULT 'user',
                        is_active BOOLEAN DEFAULT TRUE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_login TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS department (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(200) NOT NULL UNIQUE,
                        code VARCHAR(20) UNIQUE,
                        description TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS subject (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(200) NOT NULL UNIQUE,
                        code VARCHAR(20) UNIQUE,
                        department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
                        credits INTEGER,
                        academic_hours INTEGER,
                        description TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS teacher (
                        id SERIAL PRIMARY KEY,
                        fullname VARCHAR(200) NOT NULL,
                        email VARCHAR(100),
                        phone VARCHAR(20),
                        department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
                        academic_degree VARCHAR(100),
                        position VARCHAR(100),
                        is_active BOOLEAN DEFAULT TRUE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS material_type (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL UNIQUE,
                        description TEXT,
                        icon_class VARCHAR(50)
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS material (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(500) NOT NULL,
                        description TEXT,
                        subject_id INTEGER REFERENCES subject(id) ON DELETE SET NULL,
                        teacher_id INTEGER REFERENCES teacher(id) ON DELETE SET NULL,
                        type_id INTEGER REFERENCES material_type(id) ON DELETE SET NULL,
                        department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
                        publish_date DATE,
                        academic_year VARCHAR(20),
                        semester INTEGER,
                        language VARCHAR(50) DEFAULT 'qazaqsha',
                        file_format VARCHAR(50),
                        file_size BIGINT,
                        file_path VARCHAR(500),
                        view_count INTEGER DEFAULT 0,
                        download_count INTEGER DEFAULT 0,
                        average_rating DECIMAL(3,2) DEFAULT 0,
                        status VARCHAR(20) DEFAULT 'active',
                        is_public BOOLEAN DEFAULT TRUE,
                        created_by INTEGER REFERENCES app_user(id),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Добавляем базовые данные
                cursor.execute("""
                    INSERT INTO department (name, code, description) VALUES 
                    ('Matematika kafedrasy', 'MATH', 'Jogary matematika jáne algebra kafedrasy'),
                    ('Fizika kafedrasy', 'PHYS', 'Jalpy fizika jáne zertkhanalyq jumys kafedrasy'),
                    ('Informatika kafedrasy', 'INF', 'Kompiuterlik qyzmet jáne programmalau kafedrasy')
                    ON CONFLICT (name) DO NOTHING
                """)

                cursor.execute("""
                    INSERT INTO material_type (name, description) VALUES 
                    ('Dars', 'Sabaq materialdary'),
                    ('Prezentaciia', 'Slaid prezentaciialar'),
                    ('Ádistemelik qural', 'Ádistemelik usynýlar'),
                    ('Zertkhanalyq jumys', 'Zertkhanadaǵy jumystar'),
                    ('Test', 'Baqý testileri')
                    ON CONFLICT (name) DO NOTHING
                """)

                cursor.execute("""
                    INSERT INTO app_user (username, email, password_hash, full_name, role) VALUES 
                    ('admin', 'admin@edu.kz', 'hashed_password_123', 'Sistem administratorı', 'admin')
                    ON CONFLICT (username) DO NOTHING
                """)

                self.connection.commit()
                print("✅ Дерекқор базасы сәтті инициализацияланды")

        except Exception as e:
            print(f"❌ Дерекқорды инициализациялау қатесі: {e}")
            self.connection.rollback()

    def execute_query(self, query, params=None, fetch=False):
        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, params)
                if fetch:
                    result = cursor.fetchall()
                    return result
                self.connection.commit()
                return True
        except Exception as e:
            print(f"❌ Сұрауты орындау қатесі: {e}")
            self.connection.rollback()
            return False

    def close(self):
        if self.connection:
            self.connection.close()
import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'okulyk-adistemelik-materialdar-baskaru'

    # PostgreSQL баптаулары
    DB_HOST = os.environ.get('DB_HOST') or 'localhost'
    DB_NAME = os.environ.get('DB_NAME') or 'oqy_materials'
    DB_USER = os.environ.get('DB_USER') or 'postgres'
    DB_PASSWORD = os.environ.get('DB_PASSWORD') or 'systim'
    DB_PORT = os.environ.get('DB_PORT') or '5432'
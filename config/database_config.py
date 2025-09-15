
import os
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

Base = declarative_base()

class DatabaseConfig:

    DB_TYPE = os.getenv('DB_TYPE', 'sqlserver')

    DB_SERVER = os.getenv('DB_SERVER', 'localhost')
    DB_NAME = os.getenv('DB_NAME', 'Techwiz')
    DB_USERNAME = os.getenv('DB_USERNAME', 'sa')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'Password.1')
    DB_DRIVER = os.getenv('DB_DRIVER', 'ODBC Driver 17 for SQL Server')
    DB_PORT = os.getenv('DB_PORT', '1433')

    POOL_SIZE = int(os.getenv('DB_POOL_SIZE', '10'))
    MAX_OVERFLOW = int(os.getenv('DB_MAX_OVERFLOW', '20'))
    POOL_TIMEOUT = int(os.getenv('DB_POOL_TIMEOUT', '30'))
    POOL_RECYCLE = int(os.getenv('DB_POOL_RECYCLE', '3600'))

    @classmethod
    def get_connection_string(cls, trusted_connection=False):

        if cls.DB_TYPE.lower() == 'sqlite':

            db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), cls.DB_NAME)
            connection_string = f"sqlite:///{db_path}"
        else:

            if trusted_connection:

                connection_string = (
                    f"mssql+pyodbc://@{cls.DB_SERVER}:{cls.DB_PORT}/{cls.DB_NAME}"
                    f"?driver={quote_plus(cls.DB_DRIVER)}&trusted_connection=yes"
                )
            else:

                connection_string = (
                    f"mssql+pyodbc://{cls.DB_USERNAME}:{quote_plus(cls.DB_PASSWORD)}"
                    f"@{cls.DB_SERVER}:{cls.DB_PORT}/{cls.DB_NAME}"
                    f"?driver={quote_plus(cls.DB_DRIVER)}"
                )

        return connection_string

    @classmethod
    def create_engine_instance(cls, trusted_connection=False, echo=False):

        connection_string = cls.get_connection_string(trusted_connection)

        if cls.DB_TYPE.lower() == 'sqlite':

            engine = create_engine(
                connection_string,
                echo=echo,
                connect_args={
                    "check_same_thread": False
                }
            )
        else:

            engine = create_engine(
                connection_string,
                pool_size=cls.POOL_SIZE,
                max_overflow=cls.MAX_OVERFLOW,
                pool_timeout=cls.POOL_TIMEOUT,
                pool_recycle=cls.POOL_RECYCLE,
                echo=echo,
                connect_args={
                    "check_same_thread": False,
                    "timeout": 30,
                    "autocommit": False
                }
            )

        return engine

engine = None
SessionLocal = None

def initialize_database(trusted_connection=False, echo=False):

    global engine, SessionLocal

    try:
        engine = DatabaseConfig.create_engine_instance(trusted_connection, echo)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        print("✅ Database connection initialized successfully!")
        return True

    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        return False

def get_database_session():

    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call initialize_database() first.")

    return SessionLocal()

def close_database_connection():

    global engine

    if engine:
        engine.dispose()
        print("🔒 Database connection closed.")

class FlaskConfig:

    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'

    SQLALCHEMY_DATABASE_URI = DatabaseConfig.get_connection_string()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': DatabaseConfig.POOL_SIZE,
        'max_overflow': DatabaseConfig.MAX_OVERFLOW,
        'pool_timeout': DatabaseConfig.POOL_TIMEOUT,
        'pool_recycle': DatabaseConfig.POOL_RECYCLE,
    }

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

    PROCESSING_TIMEOUT = 30
    MAX_BATCH_SIZE = 50

    CACHE_TYPE = 'redis'
    CACHE_REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_DEFAULT_TIMEOUT = 3600

class DevelopmentConfig(FlaskConfig):

    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(FlaskConfig):

    DEBUG = False
    SQLALCHEMY_ECHO = False

    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class TestingConfig(FlaskConfig):

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config(config_name=None):

    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'default')

    return config_by_name.get(config_name, DevelopmentConfig)
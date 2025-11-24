from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Создаем файл базы данных games.db
DATABASE_URL = "sqlite:///./games.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Таблица пользователей
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String) # Пока просто заглушка, позже добавим хеширование
    
    # Статистика
    games_played = Column(Integer, default=0)
    games_won = Column(Integer, default=0)
    total_guesses = Column(Integer, default=0) # Сумма всех попыток во всех играх (для среднего)

# Таблица игр (история)
class GameHistory(Base):
    __tablename__ = "game_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    word = Column(String)
    guesses_count = Column(Integer) # За сколько попыток угадал
    won = Column(Integer, default=0) # 1 - выиграл, 0 - сдался

# Создаем таблицы
Base.metadata.create_all(bind=engine)

# Функция для получения сессии БД (зависимость для FastAPI)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

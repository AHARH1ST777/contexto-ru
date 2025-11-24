import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
# Импортируем наш готовый объект логики
from logic import game_logic 
from sqlalchemy.orm import Session
from fastapi import Depends
from database import get_db, User, GameHistory # Импортируем наши модели
from typing import Optional

app = FastAPI()

# Разрешаем запросы с любых источников (для React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Память активных игр: { "game_id": "secret_word" }
games = {}

class GuessRequest(BaseModel):
    game_id: str
    word: str

@app.post("/start")
def start_game():
    game_id = str(uuid.uuid4())
    secret_word = game_logic.get_random_word()
    
    games[game_id] = secret_word
    
    # Подсказка в консоль разработчика (чтобы мы знали ответ)
    print(f"🎲 Новая игра {game_id}. Слово: {secret_word}")
    
    return {"game_id": game_id}

# Добавляем поле user_id (опционально) в запрос угадывания
class GuessRequest(BaseModel):
    game_id: str
    word: str
    user_id: Optional[int] = None

@app.post("/guess")
def guess_word(data: GuessRequest, db: Session = Depends(get_db)):
    secret_word = games.get(data.game_id)
    if not secret_word:
        raise HTTPException(status_code=404, detail="Игра не найдена")
    
    # --- ИЗМЕНЕНИЕ ЗДЕСЬ: распаковываем 3 значения ---
    result = game_logic.get_word_rank(secret_word, data.word)
    
    # Если вернулось 2 значения, значит это ошибка (None, "текст ошибки")
    if result[0] is None:
        return {"valid": False, "error": result[1]}
    
    rank, info, corrected_word = result
    # --------------------------------------------------

    # Если ПОБЕДА
    if rank == 1 and data.user_id:
        user = db.query(User).filter(User.id == data.user_id).first()
        if user:
            user.games_played += 1
            user.games_won += 1
            db.commit()
            
    return {
        "valid": True,
        "word": corrected_word, # Возвращаем "Ёлку" вместо "Елки"
        "rank": rank,
        "similarity": round(info * 100, 2)
    }



# --- Модели для API ---
class UserCreate(BaseModel):
    username: str
    password: str

class UserStats(BaseModel):
    username: str
    games_played: int
    avg_guesses: float

# --- Эндпоинты ---

@app.post("/register")
def register(user: UserCreate, db: Session = Depends(get_db)):
    # Проверяем, есть ли такой юзер
    existing_user = db.query(User).filter(User.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь уже существует")
    
    # Создаем нового (в реальном проекте пароли надо хешировать!)
    new_user = User(username=user.username, password_hash=user.password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "Регистрация успешна", "user_id": new_user.id}

@app.post("/login")
def login(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if not db_user or db_user.password_hash != user.password:
        raise HTTPException(status_code=400, detail="Неверный логин или пароль")
    
    return {"message": "Вход выполнен", "user_id": db_user.id, "username": db_user.username}

@app.get("/stats/{user_id}")
def get_stats(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    avg = 0
    if user.games_won > 0:
        avg = round(user.total_guesses / user.games_won, 1)
        
    return {
        "username": user.username,
        "games_played": user.games_played,
        "games_won": user.games_won,
        "avg_guesses": avg
    }


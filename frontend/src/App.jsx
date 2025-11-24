import { useState, useEffect } from 'react'
import axios from 'axios'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

function App() {
  // Состояние пользователя (null = не вошел)
  // Храним объект: { id: 1, username: "Alex" }
  const [user, setUser] = useState(null)
  
  // Состояние игры
  const [gameId, setGameId] = useState(null)
  const [inputWord, setInputWord] = useState('')
  const [guesses, setGuesses] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [win, setWin] = useState(false)

  // Состояние форм входа
  const [authMode, setAuthMode] = useState('login') // 'login' или 'register'
  const [authUsername, setAuthUsername] = useState('')
  const [authPassword, setAuthPassword] = useState('')

  // При загрузке проверяем, есть ли сохраненный юзер в браузере
  useEffect(() => {
    const savedUser = localStorage.getItem('contexto_user')
    if (savedUser) {
      setUser(JSON.parse(savedUser))
    }
    // Сразу начинаем игру (даже если не вошел)
    startNewGame()
  }, [])

  const startNewGame = async () => {
    try {
      const response = await axios.post(`${API_URL}/start`)
      setGameId(response.data.game_id)
      setGuesses([])
      setWin(false)
      setError('')
    } catch (err) {
      console.error(err)
      setError("Ошибка сервера")
    }
  }

  // --- Авторизация ---
  const handleAuth = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const endpoint = authMode === 'login' ? '/login' : '/register'
      const response = await axios.post(`${API_URL}${endpoint}`, {
        username: authUsername,
        password: authPassword
      })

      if (authMode === 'register') {
        alert("Регистрация успешна! Теперь войдите.")
        setAuthMode('login')
      } else {
        const userData = { 
          id: response.data.user_id, 
          username: response.data.username 
        }
        setUser(userData)
        localStorage.setItem('contexto_user', JSON.stringify(userData))
        setAuthUsername('')
        setAuthPassword('')
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Ошибка авторизации")
    }
  }

  const logout = () => {
    setUser(null)
    localStorage.removeItem('contexto_user')
  }

  // --- Игровой процесс ---
  const handleGuess = async (e) => {
    e.preventDefault()
    if (!inputWord.trim() || !gameId || win) return

    setLoading(true)
    setError('')

    try {
      const response = await axios.post(`${API_URL}/guess`, {
        game_id: gameId,
        word: inputWord,
        user_id: user ? user.id : null // Передаем ID, если юзер залогинен
      })

      const data = response.data

      if (!data.valid) {
        setError(`Слова "${inputWord}" нет в словаре`)
      } else {
        const newGuess = {
          word: data.word,
          rank: data.rank,
          similarity: data.similarity
        }
        
        setGuesses(prev => {
            const updated = [newGuess, ...prev]
            return updated.sort((a, b) => a.rank - b.rank)
        })
        
        if (data.rank === 1) {
            setWin(true)
        }
        
        setInputWord('')
      }
    } catch (err) {
      setError("Ошибка связи")
    } finally {
      setLoading(false)
    }
  }

  const getColor = (rank) => {
    if (rank === 1) return '#4caf50' // Зеленый
    if (rank <= 300) return '#ffeb3b' // Желтый
    if (rank <= 1000) return '#ff9800' // Оранжевый
    return '#e0e0e0' // Серый
  }

  // --- Рендер ---
  return (
    <div className="container">
      <header className="header">
        <h1>Contexto Ru</h1>
        <div className="user-controls">
            {user ? (
                <>
                    <span>Привет, <b>{user.username}</b></span>
                    <button onClick={logout} className="small-btn">Выйти</button>
                </>
            ) : (
                <div className="auth-form">
                    <input 
                        placeholder="Логин" 
                        value={authUsername} 
                        onChange={e => setAuthUsername(e.target.value)}
                    />
                    <input 
                        type="password" 
                        placeholder="Пароль" 
                        value={authPassword} 
                        onChange={e => setAuthPassword(e.target.value)}
                    />
                    <button onClick={handleAuth}>
                        {authMode === 'login' ? 'Войти' : 'Регистрация'}
                    </button>
                    <span 
                        className="link" 
                        onClick={() => setAuthMode(authMode === 'login' ? 'register' : 'login')}
                    >
                        {authMode === 'login' ? 'Создать аккаунт' : 'У меня есть аккаунт'}
                    </span>
                </div>
            )}
        </div>
      </header>

      {win && (
          <div className="win-message">
              <h2>🎉 Вы угадали слово!</h2>
              <button onClick={startNewGame}>Следующая игра</button>
          </div>
      )}

      <form onSubmit={handleGuess} className="input-form">
        <input 
          type="text" 
          value={inputWord}
          onChange={(e) => setInputWord(e.target.value)}
          placeholder={win ? "Победа!" : "Введите слово..."}
          disabled={loading || win}
          autoFocus
        />
        <button type="submit" disabled={loading || win}>
          Check
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      <div className="guesses-list">
        {guesses.map((guess, index) => (
          <div 
            key={`${guess.word}-${index}`} 
            className="guess-item"
            style={{ backgroundColor: getColor(guess.rank) }}
          >
            <span className="word">{guess.word}</span>
            <span className="stats">
                {guess.similarity}% <span className="rank">#{guess.rank}</span>
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default App

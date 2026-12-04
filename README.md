# Веб‑приложение чат с возможностью общения собеседников в режиме онлайн

## Требования и зависимости
Для запуска приложения требуются:
* **Git** - для клонирования репозитория с GitHub
* **Python 3.10+** - Python и pip
* **PostgreSQL 14+** - сервер СУБД (порт по умолчанию 5432)
* **Python-пакеты**:
  * Flask - веб-фреймворк
  * Werkzeug - безопасность и хеширование паролей
  * psycopg - подключения к PostgreSQL
  * pytest - запуск тестов

## Переменные окружения (.env)
Создайте файл **.env** в каталоге проекта **chat_app**:

```env
FLASK_ENV=development
SECRET_KEY=replace-with-a-strong-random-secret-key
HOST=127.0.0.1
PORT=5000

# Параметры подключения к СУБД PostgreSQL
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=chat_db
DB_USER=postgres
DB_PASSWORD=1234
```

> укажите актуальный пароль базы данных PostgreSQL в **DB_PASSWORD**.

## Запуск приложения

Приложение запускается локально по адресу **http://127.0.0.1:5000** 

### 1. Клонируйте репозиторий и перейдите в папку проекта

```bash
git clone "https://github.com/dsyaliddell/coursework"
cd chat_app
```

### 2. Создайте виртуальное окружение и установите зависимости

* **Windows**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

* **Linux**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

### 3. Подготовьте базу данных PostgreSQL и обновите пароль администратора

Убедитесь, что служба PostgreSQL запущена на 127.0.0.1:5432

```bash
psql -U postgres -h 127.0.0.1 -c "CREATE DATABASE chat_db;"
psql -U postgres -h 127.0.0.1 -d chat_db -f seed.sql
```

При необходимости задайте/обновите пароль для тестового администратора ("admin@example.com", пароль "111111"):

* **Windows**
  ```powershell
  @'
  import psycopg
  from werkzeug.security import generate_password_hash

  DSN = "postgresql://postgres:1234@127.0.0.1:5432/chat_db"
  NEW_HASH = generate_password_hash("111111", method="scrypt")

  with psycopg.connect(DSN) as conn:
      with conn.cursor() as cur:
          cur.execute(
              "UPDATE users SET password_hash = %s WHERE email = %s RETURNING id, email;",
              (NEW_HASH, "admin@example.com"),
          )
          print("Обновлено:", cur.fetchone())
  '@ | python -
  ```

* **Linux**
  ```bash
  python -c "import psycopg; from werkzeug.security import generate_password_hash; dsn='postgresql://postgres:1234@127.0.0.1:5432/chat_db'; h=generate_password_hash('111111', method='scrypt'); conn=psycopg.connect(dsn); cur=conn.cursor(); cur.execute('UPDATE users SET password_hash=%s WHERE email=%s RETURNING id, email;', (h, 'admin@example.com')); print(cur.fetchone()); conn.commit(); conn.close()"
  ```

### 4. Запустите приложение и войдите в систему

```bash
python app.py
```

Откройте в браузере **http://127.0.0.1:5000**. 
Тестовая учётная запись администратора: **Email:** admin@example.com **Пароль:** 111111

### 5. Запуск тестов

```bash
pytest -v
```

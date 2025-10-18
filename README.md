# Auto Manager Bot

Telegram-бот для управления договорами аренды автомобилей с выкупом.

## Возможности

- 👥 **Управление клиентами** - добавление, просмотр, редактирование данных клиентов
- 🚗 **Учет автомобилей** - ведение базы автомобилей с техническими характеристиками
- 📋 **Ведение договоров** - создание и управление договорами аренды с выкупом
- 💰 **Учет платежей** - ручное внесение платежей, автоматический расчет задолженности
- 📊 **Аналитика и отчеты** - дашборд, отчеты по платежам, контроль просрочек
- 📄 **Работа с документами** - загрузка сканов документов, генерация PDF отчетов

## Технологии

- **Python 3.13+**
- **aiogram 3.x** - современный асинхронный Telegram Bot API
- **SQLAlchemy 2.x Core** - типизированные запросы к базе данных
- **Alembic** - миграции базы данных
- **SQLite** - база данных (с возможностью миграции на PostgreSQL)
- **weasyprint** - генерация PDF документов
- **UV** - управление зависимостями
- **pre-commit + mypy + ruff** - линтинг и проверки кода

## Архитектура

Проект построен на принципах чистой архитектуры:

```
auto_manager/
├── bot/                    # Презентационный слой (handlers)
│   ├── handlers/           # Обработчики команд и callback'ов
│   ├── keyboards.py       # Клавиатуры и кнопки
│   └── states.py          # FSM состояния
├── domain/                 # Доменный слой
│   ├── models.py          # Доменные модели (dataclasses)
│   └── services.py        # Бизнес-логика
├── infrastructure/        # Инфраструктурный слой
│   ├── database.py        # Работа с БД
│   └── documents.py       # Генерация документов
├── templates/             # HTML шаблоны для PDF
├── alembic/              # Миграции БД
├── config.py             # Конфигурация
└── main.py               # Точка входа
```

## Установка и запуск

### 1. Клонирование и настройка

```bash
git clone <repository-url>
cd auto_manager
```

### 2. Установка зависимостей

```bash
# Установка UV (если не установлен)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Установка зависимостей
uv sync
```

### 3. Настройка окружения

```bash
# Копирование файла конфигурации
cp .env.example .env

# Редактирование .env файла
# Добавьте токен бота и ID администратора
nano .env  # или любой другой редактор
```

### 4. Настройка pre-commit

```bash
uv run pre-commit install
```

### 5. Инициализация базы данных

```bash
# Создание первой миграции
uv run alembic revision --autogenerate -m "Initial migration"

# Применение миграций
uv run alembic upgrade head
```

### 6. Запуск бота

```bash
uv run python main.py
```

## Конфигурация

Создайте файл `.env` со следующими параметрами:

```env
# Обязательные параметры
BOT_TOKEN=your_bot_token_here

# Admin user IDs (comma-separated)
# Get your user ID from @userinfobot
ADMIN_USER_IDS=123456789,987654321

# Опциональные параметры
DATABASE_URL=sqlite:///./auto_manager.db
TELEGRAM_API_ID=
TELEGRAM_API_HASH=
```

## Разработка

### Структура команд

- `/start` - Главное меню
- `/help` - Справка
- `/cancel` - Отмена текущего действия

### Добавление новых функций

1. Создайте handler в `bot/handlers/`
2. Добавьте бизнес-логику в `domain/services.py`
3. Обновите клавиатуры в `bot/keyboards.py`
4. Добавьте состояния в `bot/states.py` при необходимости

### Миграции базы данных

```bash
# Создание новой миграции
uv run alembic revision --autogenerate -m "Description of changes"

# Применение миграций
uv run alembic upgrade head

# Откат миграций
uv run alembic downgrade -1
```

### Проверки кода

```bash
# Запуск линтеров
uv run ruff check .
uv run mypy .

# Автоисправление
uv run ruff check . --fix
```

## Планы развития

- [ ] Telegram Web App интерфейс
- [ ] Планировщик задач для уведомлений
- [ ] Многопользовательский режим
- [ ] Интеграция с SMS и Email
- [ ] Миграция на PostgreSQL
- [ ] API для внешних интеграций

## Лицензия

MIT License

# Telegram Bot → Google Sheets

Бот слушает сообщения с хэштегом (по умолчанию `#feedback`) и записывает их в Google Sheets.

## Настройка

### 1. Telegram Bot

1. Создай бота через [@BotFather](https://t.me/BotFather) и получи токен.

### 2. Google Sheets

1. Зайди в [Google Cloud Console](https://console.cloud.google.com/).
2. Создай проект (или используй существующий).
3. Включи **Google Sheets API** и **Google Drive API**.
4. Создай **Service Account** → скачай JSON-ключ → сохрани как `credentials.json` в папку проекта.
5. Создай Google Sheet и скопируй его ID из URL:
   ```
   https://docs.google.com/spreadsheets/d/ЭТОТ_ID_ТЕБЕ_НУЖЕН/edit
   ```
6. Дай доступ сервисному аккаунту (email из `credentials.json`) к таблице (роль — **Редактор**).

### 3. Конфигурация

```bash
cp .env.example .env
```

Заполни `.env`:
- `TELEGRAM_BOT_TOKEN` — токен бота
- `GOOGLE_SHEET_ID` — ID таблицы
- `GOOGLE_CREDENTIALS_FILE` — путь к JSON-ключу (по умолчанию `credentials.json`)
- `HASHTAG` — тег для отслеживания (по умолчанию `#feedback`)

### 4. Запуск

```bash
pip install -r requirements.txt
python bot.py
```

## Как работает

Пользователь пишет в чат:
```
#feedback Отличное приложение, но не хватает темной темы
```

Бот записывает в таблицу:

| Дата | Имя | Username | Тег | Сообщение |
|------|-----|----------|-----|-----------|
| 2026-03-20 12:00:00 | Иван Иванов | @ivan | #feedback | Отличное приложение, но не хватает темной темы |

# Deribit price collector

Сервис каждую минуту получает index price для `btc_usd` и `eth_usd` из публичного
API Deribit, сохраняет точку цены в PostgreSQL и предоставляет HTTP API для чтения.

## Быстрый запуск

1. Скопируйте `.env.example` в `.env`.
2. Запустите сервисы: `docker compose up --build`.
3. Откройте интерактивную документацию: `http://localhost:8000/docs`.

После первого выполнения задачи Celery данные будут доступны через API.

## API

Все методы принимают обязательный query-параметр `ticker`. Допустимы только
`btc_usd` и `eth_usd`; регистр не важен.

| Метод | Назначение | Пример |
| --- | --- | --- |
| `GET /prices` | Все сохраненные точки цены | `/prices?ticker=btc_usd` |
| `GET /prices/latest` | Последняя цена | `/prices/latest?ticker=eth_usd` |
| `GET /prices/by-date` | Цены за день в UTC | `/prices/by-date?ticker=btc_usd&requested_date=2026-12-02` |

Ответ содержит `ticker`, `price` и Unix `timestamp`. Если данных для последней
цены ещё нет, API возвращает `404`; некорректный тикер возвращает `422`.

## Тесты

Создайте окружение и установите зависимости, затем выполните:

```bash
pytest
```

Тесты не требуют сети, Redis или PostgreSQL: зависимости клиента и репозитория
заменяются простыми тестовыми двойниками.

## Design decisions

- **FastAPI + асинхронный SQLAlchemy.** HTTP-запросы и PostgreSQL работают без
  блокировки event loop; модели и репозитории изолируют хранение данных от API.
- **Celery Beat + Worker.** Beat планирует задачу раз в 60 секунд, worker выполняет
  её отдельно от API. Redis используется только как брокер сообщений.
- **aiohttp для Deribit.** Клиент имеет короткий явный timeout и использует
  публичный endpoint `public/get_index_price` с параметром `index_name`.
- **UTC для фильтра по дате.** Unix timestamp однозначен, а границы календарного
  дня рассчитываются в UTC, что исключает зависимость от часового пояса контейнера.
- **Decimal для цены.** Значение не приводится к `float`, чтобы не терять точность
  денежных данных на пути от API до PostgreSQL.

## Структура

- `app/deribit.py` — HTTP-клиент биржи.
- `app/celery_app.py` — конфигурация и периодическая задача.
- `app/repositories.py` — доступ к PostgreSQL.
- `app/services.py` — бизнес-логика сбора и чтения.
- `app/main.py` — фабрика FastAPI-приложения и маршруты.


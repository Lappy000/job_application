# PROMPTS

This file logs every prompt/request sent to AI during the project, with full content and timestamp.

## Entry 001

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:09:07+03:00
- Date/time (UTC): 2026-03-01T13:09:07Z
- Author: User
- Channel: Task description

### Prompt (verbatim)

```
Тестовое задание: Веб-сервис “Заявки в ремонтную службу” Важно: с самого начала проекта создайте файл PROMPTS.md и фиксируйте туда каждый ваш запрос к AI с полным содержанием, датой и временем. Это один из ключевых файлов проверки. Что нужно сделать

Соберите небольшое веб-приложение для приёма и обработки заявок в ремонтную службу.

Сдача: ссылка на Git-репозиторий (GitHub/GitLab), скриншоты трёх страниц, ссылка на деплой (по желанию).

Важно: проект должен запускаться локально. Покупать VPS/сервер не нужно. Функционал (обязательный минимум)

Роли (упрощённо): диспетчер и мастер.

Авторизацию можно сделать простой: выбор пользователя на странице или логин по имени/паролю (сиды в БД).

Заявка (Request) должна иметь поля:

`clientName` (обязательно)
`phone` (обязательно)
`address` (обязательно)
`problemText` (обязательно)
`status` (одно из): `new | assigned | in_progress | done | canceled`
`assignedTo` (мастер, может быть пустым)
`createdAt`, `updatedAt`
Страницы/экраны (обязательные)

Создание заявки
Форма создания заявки (клиент/телефон/адрес/описание). После создания заявка имеет статус new.

Панель диспетчера

список заявок фильтр по статусу назначить мастера (статус assigned) отменить заявку (статус canceled)

Панель мастера

список заявок, назначенных на текущего мастера действие “Взять в работу” (перевод assigned → in_progress) действие “Завершить” (перевод in_progress → done)

Обязательное условие (проверка “гонки”)

Действие “Взять в работу” должно быть безопасным при параллельных запросах: если два запроса пришли одновременно, заявка не должна “сломаться”.

Корректное поведение: один запрос успешен, второй получает отказ (например, 409 Conflict) или понятный ответ, что заявка уже взята.

Опишите в README, как это проверить (два терминала с curl или небольшой скрипт). Требования к запуску

Вариант A (предпочтительно): Docker Compose

`docker compose up`
приложение доступно по `http://localhost:...`
Вариант B (без Docker): чёткая инструкция в README (composer install / migrate / seed / serve).

База данных: можно SQLite или MySQL/Postgres. Что должно быть в репозитории

Исходники приложения
Миграции БД
Сиды (минимум: 1 диспетчер, 2 мастера, несколько заявок для проверки)
README.md: как запустить проект, тестовые пользователи, как проверить “гонку”
DECISIONS.md (5–7 пунктов): ключевые решения
Минимум 2 автотеста
PROMPTS.md (обязательно)
Использование AI

Можно использовать любую AI, но результат должен быть понятен вам самим. Плюсами будут (не обязательно)

история действий по заявке (audit log / events)
нормальные сообщения об ошибках в UI
аккуратная структура проекта (слои, сервисы)
небольшой скрипт `race_test.sh` для проверки параллельного take
размещение на сервере (деплой)
Начни с архитектуры, и отслеживай промпт дату с этого момента
```

## Entry 002

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:10:00+03:00
- Date/time (UTC): 2026-03-01T13:10:00Z
- Author: Assistant (Kilo Code) and me
- Channel: Planning / architecture

### Prompt (verbatim)

```
Start with architecture: propose a simple stack that runs locally (prefer Docker Compose), define data model (users + requests + statuses), pages (create request, dispatcher panel, master panel), and define how to implement race-safe “Take in work” with DB-level atomicity (409 on conflict).
```

## Entry 003

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:10:20+03:00
- Date/time (UTC): 2026-03-01T13:10:20Z
- Author: Assistant (Kilo Code)
- Channel: Documentation

### Prompt (verbatim)

```
Create README.md containing the architecture/design section: stack choice (FastAPI + Jinja2 + SQLite + Alembic + pytest), routes, domain entities, and the exact SQL strategy for race-safe take (UPDATE ... WHERE status='assigned' AND assigned_to_id=...).
```

## Entry 004

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:10:34+03:00
- Date/time (UTC): 2026-03-01T13:10:34Z
- Author: Assistant (Kilo Code)
- Channel: Documentation

### Prompt (verbatim)

```
Create DECISIONS.md with 5–7 key implementation decisions: framework, UI approach, DB, race-safety approach, auth approach, layering, optional audit log.
```

## Entry 005

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:10:50+03:00
- Date/time (UTC): 2026-03-01T13:10:50Z
- Author: Assistant (Kilo Code)
- Channel: Project management

### Prompt (verbatim)

```
Create an initial TODO checklist covering: scaffold, DB+migrations, auth+seeds, 3 screens, race-safe take, tests, Docker Compose, README race check instructions, optional scripts/audit.
```

## Entry 006

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:12:10+03:00
- Date/time (UTC): 2026-03-01T13:12:10Z
- Author: Assistant (Kilo Code)
- Channel: Implementation

### Prompt (verbatim)

```
Initialize a FastAPI project scaffold with:
- docker-compose.yml + Dockerfile
- requirements.txt
- app/ (config, db, models, main)
- templates/ for login + 3 required screens (placeholder content)
- static CSS
- basic session auth flow (/auth/login) with user selection
```

## Entry 007

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:19:00+03:00
- Date/time (UTC): 2026-03-01T13:19:00Z
- Author: Assistant (Kilo Code)
- Channel: Debug / environment

### Prompt (verbatim)

```
Try to run the project using `docker compose up --build` to validate the docker-compose setup.
```

## Entry 008

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:20:00+03:00
- Date/time (UTC): 2026-03-01T13:20:00Z
- Author: Assistant (Kilo Code)
- Channel: Implementation

### Prompt (verbatim)

```
Add Alembic migrations (alembic.ini, env.py, initial migration) and an idempotent seed function (dispatcher + 2 masters + sample requests). Integrate migrations+seeds into app startup for local run.
```

## Entry 009

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:23:00+03:00
- Date/time (UTC): 2026-03-01T13:23:00Z
- Author: Assistant (Kilo Code)
- Channel: Implementation

### Prompt (verbatim)

```
Implement the required UI functionality:
- Create request form + POST /requests
- Dispatcher panel: list + status filter + assign master + cancel
- Master panel: list assigned to me + take in work + finish
Also implement race-safe take (assigned → in_progress) returning 409 conflict on collision.
```

## Entry 010

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:34:00+03:00
- Date/time (UTC): 2026-03-01T13:34:00Z
- Author: Assistant (Kilo Code)
- Channel: Testing

### Prompt (verbatim)

```
Add at least 2 automated tests:
1) creating a request via POST /requests
2) race-safety for “take in work” (two concurrent attempts; exactly one success, one conflict)
Ensure tests run reliably with an isolated test SQLite DB.
```

## Entry 011

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:39:40+03:00
- Date/time (UTC): 2026-03-01T13:39:40Z
- Author: Assistant (Kilo Code)
- Channel: Documentation / tooling

### Prompt (verbatim)

```
Update README with local run instructions (Docker Compose and no-Docker Windows), list seeded test users, and add clear race-check steps (two terminals with curl and/or a helper script). Add a small race_test.sh that logs in and fires two parallel take requests.
```

## Entry 012

- Date/time (Europe/Moscow, UTC+03:00): 2026-03-01T16:43:12+03:00
- Date/time (UTC): 2026-03-01T13:43:12Z
- Author: Assistant (Kilo Code)
- Channel: Bugfix / polish

### Prompt (verbatim)

```
Polish UI rendering: show enum values as strings in templates, add login-by-username endpoint for curl/script usage, add a favicon handler to avoid noisy 404, and make sure tests still pass.
```

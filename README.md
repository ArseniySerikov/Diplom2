# Angelyshe — система семантичного пошуку

Вебсистема для **завантаження великих текстових наборів** (PDF, DOCX, TXT/MD), **чанкування**, побудови **векторних ембеддінгів** і **пошуку релевантних уривків** у **Qdrant** (косинусна схожість). Метадані про файли — у **PostgreSQL**. Інтерфейс: **React** (Vite), бекенд: **FastAPI**.

> **Важливо (диплом):** готовий *текст* дипломної роботи (вступ, літогляд, оригінальні висновки) має писати **здобувач**. Тут — **код, архітектура, запуск** і файл [`docs/THESIS_OUTLINE_UA.md`](docs/THESIS_OUTLINE_UA.md) зі **структурою** розділів.

---

## 1. Архітектура (логічна)

```
[Користувач / браузер]
        │
        ▼
[React, Nginx :8080]  ── /api/* proxy ──▶  [FastAPI :8000]
        │                                        │
        │                            ┌───────────┴───────────┐
        │                            ▼                       ▼
        │                    [PostgreSQL]              [Qdrant]
        │                 таблиця documents         колекція векторів
        │                 (файл, статус)          + payload (текст, id)
        │                            ▲
        │                            │ шлях до файлу
        │                     [data/uploads/…]
        └──── статичні файли (dist) без API
```

- **Пошук** не звертається до PostgreSQL за текстом; відбір **кандидатів** — тільки в **Qdrant** за **вектором запиту** (той самий embedder, що при індексації). PostgreSQL — **облік** документів, статус індексації, **видалення** = видалення файлу + точок в Qdrant (filter по `document_id`).

---

## 2. Структура репозиторію

| Шлях | Опис |
|------|------|
| `docker-compose.yml` | `postgres`, `qdrant`, `api` (бекенд), `web` (Nginx + React) |
| `.env.example` | приклад змінних; скопіювати в `.env` |
| `backend/app/main.py` | FastAPI, CORS, `lifespan`: створення колекції Qdrant |
| `backend/app/api/v1/documents.py` | `GET/POST/DELETE` `/documents`, завантаження multipart |
| `backend/app/api/v1/search.py` | `POST /search` (query → embed → Qdrant top-k) |
| `backend/app/api/v1/health.py` | `GET /healthz` |
| `backend/app/services/parser.py` | витягування тексту з PDF/DOCX/TXT |
| `backend/app/services/chunker.py` | нарізка на чанки (розмір, overlap) |
| `backend/app/services/embedder.py` | `openai` embeddings |
| `backend/app/services/qdrant_service.py` | колекція, `upsert`, `search`, `delete` by `document_id` |
| `backend/app/services/ingest.py` | фон: парс → чанки → embed → Qdrant |
| `backend/app/models/document.py` | SQLAlchemy-модель `Document` |
| `backend/alembic/versions/…` | міграції PostgreSQL |
| `frontend/src/pages/SearchPage.tsx` | форма пошуку, результати |
| `frontend/src/pages/DocumentsPage.tsx` | список, upload, оновлення по таймеру |
| `frontend/src/api.ts` | `axios` з `VITE_API_BASE` (у Docker: `/api`) |
| `docs/THESIS_OUTLINE_UA.md` | скелет диплома (UA) — розділи, що взяти з проєкту |

---

## 3. Реляційна база (PostgreSQL)

**Таблиця `documents`** (міграція `20250427_01_create_documents`):

| Колонка | Тип | Призначення |
|---------|------|-------------|
| `id` | UUID, PK | ідентифікатор документа |
| `filename` | varchar | оригінальна назва |
| `storage_path` | varchar | шлях на диску (усередині контейнера `/data/uploads/…`) |
| `status` | varchar | `pending` → `processing` → `completed` / `failed` |
| `char_count` | int | скільки символів після витягування тексту |
| `chunk_count` | int | скільки точек у Qdrant після успіху |
| `error_message` | text, nullable | текст помилки (напр. формат) |
| `created_at` | timestamptz | час створення запису |

**Зв’язок з Qdrant:** у `payload` кожної точки лежить **рядок** `document_id` = `str(documents.id)`; так само **фільтр** у пошуку/видаленні. Окрема таблиця `chunk` у PG **не** використовується (MVP) — **джерело правди по векторам** = Qdrant.

---

## 4. Векторна база (Qdrant)

- **URL:** змінна `QDRANT_URL` (у Docker: `http://qdrant:6333`).
- **Колекція:** `QDRANT_COLLECTION` (за замовчуванням `semantic_search_chunks`).
- **Параметри векторів:** *OpenAI* `text-embedding-3-small` → 1536.
- **Відстань:** `Cosine` (нормовані вектори з `embedder`).
- **Payload (ключові поля):**  
  - `document_id` (keyword; індексується),  
  - `chunk_index` (глобальний індекс у документі),  
  - `text` (уривок),  
  - `filename`.

> Якщо **змінили** `EMBEDDING_MODE` або **модель** — розміри векторів **не** збігаються. Треба **відколекції** (або `DELETE` колекції) у Qdrant і **переіндексувати** всі файли, або **не** змінювати модель після першого деплою.

- **UI Qdrant** (для дипломних скріншотів): [http://localhost:6333/dashboard](http://localhost:6333/dashboard) при відкритому порті `6333` у `docker-compose`.

---

## 5. API (коротко)

База шляху: `/api/v1/…` (так у Swagger, так через Nginx: `http://<хост>:8080/api/v1/…`).

| Метод | Шлях | Опис |
|--------|------|------|
| GET | `/` | міні-JSON: посилання на `/docs` |
| GET | `/api/v1/healthz` | Qdrant + готовність колекції |
| GET | `/api/v1/documents` | список документів |
| GET | `/api/v1/documents/{id}` | один документ |
| POST | `/api/v1/documents` | `multipart/form-data` — поле `file` (`.pdf`, `.docx`, `.txt`, `.md`) |
| DELETE | `/api/v1/documents/{id}` | БД + файл + точки Qdrant |
| POST | `/api/v1/search` | JSON: `{ "query", "limit", "document_id": null }` — семантичний top-k |

Повна **OpenAPI**: `http://localhost:8000/docs` (прямо до бекенду) або `http://localhost:8080` не показує Swagger; для **скринів** зазвичай `http://127.0.0.1:8000/docs`.

---

## 6. Налаштування `.env` (копія з `.env.example`)

**Обов’язково** для Docker відредагуй `DATABASE_URL` (хост `postgres`):

```env
DATABASE_URL=postgresql+asyncpg://semantic:change_me@postgres:5432/semantic
QDRANT_URL=http://qdrant:6333
EMBEDDING_MODE=openai
OPENAI_API_KEY=sk-...
```

OpenAI режим обов'язковий у цьому проєкті. Якщо змінюєш модель embedding — перевір сумісність розмірності векторів з існуючою колекцією.

`CORS_ORIGINS` — перелік **через кому** дозволених фронт-оригінів (у Docker за замовчуванням localhost + `8080`).

---

## 7. Запуск (рекомендовано: Docker)

У корені репозиторію:

```bash
cp .env.example .env
# за потреби відредагуй POSTGRES_*, PASSWORD, DATABASE_URL, CORS, OPENAI
docker compose up --build
```

Піднімуться:

- **Інтерфейс (Nginx + React):** [http://127.0.0.1:8080](http://127.0.0.1:8080)  
- **API (напряму):** [http://127.0.0.1:8000](http://127.0.0.1:8000) / [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
- **Postgres:** порт `55432` (у хості; пароль з `.env`)  
- **Qdrant API/dashboard:** [http://127.0.0.1:6333](http://127.0.0.1:6333)

**Перший** запуск `api` може тривати кілька хвилин (встановлення Python-залежностей + ініціалізація Qdrant/таблиць). Див. логи: `docker compose logs -f api`.

Перевірка: відкрий [http://127.0.0.1:8000/api/v1/healthz](http://127.0.0.1:8000/api/v1/healthz) — `ok: true`.

### Локальна розробка (без full stack)

**Бекенд** (треба піднятий **PostgreSQL** і **Qdrant** окремо або `docker compose up -d postgres qdrant`):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
export $(grep -v '^#' ../.env | xargs)   # або вручну
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Фронт:**

```bash
cd frontend
npm install
VITE_API_BASE= npm run dev
# Vite проксить /api на http://127.0.0.1:8000 — відкрий /api v1 в коді: baseURL = '/api'
# Тобто у .env dev можна не чіпати, якщо Vite default proxy з vite.config
```

(У `frontend/vite.config.ts` проксі вже: `/api` → `http://127.0.0.1:8000` — **важливо** у `api.ts` база `/api` і виклик `/v1/...` разом = `/api/v1/...`).

---

## 8. Відмінності від «RAG-чат-платформ» (навмисно)

- Акцент: **саме семантичний пошук** (список уривків) и **керований корпус**, **не** обов’язковий **діалог** з **LLM**.  
- Інша **ER-модель** (лише `documents` у PG + вектори в Qdrant).  
- **Стек** можна описати в дипломі: FastAPI, React, PostgreSQL, Qdrant, Docker, OpenAI Embeddings.

---

## 9. Що покласти в додаток до диплома

- Скриншот **React-інтерфейсу** (пошук + документи)  
- Скриншот **Swagger** (`/docs`)  
- (Опційно) Qdrant Dashboard з колекцією  
- Діаграми: deployment з цього README, use-case, ER (`documents`) — `docs/THESIS_OUTLINE_UA.md` підказує розділи

---

## 10. Ліцензія

Навчальний / дипломний зразок. Залежності (PyTorch, Qdrant, тощо) — **їх** ліцензії.

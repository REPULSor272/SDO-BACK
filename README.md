# СДО: запуск локально и на сервере

Инструкция для тех, кто принимает проект. Репозитории: [SDO-BACK](https://github.com/REPULSor272/SDO-BACK) и [SDO-FRONT](https://github.com/REPULSor272/SDO-FRONT). Составлена по коду на 23.12.2026

## 1. Как устроен проект

СДО проверяет лабораторные работы по программированию. Преподаватель создаёт задание с тестами, студент загружает код, система запускает его и ставит оценку: 100 или 0.

```
Браузер
   |
   v
nginx :80 ---- /          -> собранный React (статические файлы)
   |
   +---------- /backend/  -> app (FastAPI, :8000)
                              |-> db (PostgreSQL)
                              |-> csharp-app (проверка C#)
                              |-> python-runner
                                     |-> одноразовый контейнер python-sandbox
```

| Часть | Где лежит | Что делает |
| --- | --- | --- |
| Фронтенд | `SDO-FRONT/sdo-react-main/sdo` | React (Create React App), интерфейс студента и преподавателя |
| app | `SDO-BACK/Python-Monolith` | Главный API: вход по JWT, предметы, группы, лабы, оценки |
| db | `SDO-BACK/init-scripts` | PostgreSQL 15, схема и тестовые данные в `init.sql` |
| csharp-app | `SDO-BACK/CDiazCodeLab` | .NET 9, компилирует и запускает C#-решения через Roslyn |
| python-runner | `SDO-BACK/python-runner` | Запускает для каждой проверки отдельный контейнер |
| python-sandbox | `SDO-BACK/python-sandbox` | Образ, внутри которого выполняется код студента: без сети, с лимитами |

Папки `SDO-FRONT/sdo-react-main/back` и `Testing` — старый код, для запуска они не нужны. `Python-Monolith/README.md` местами устарел, ориентируйтесь на эту инструкцию.

Где искать в коде:

- Бэкенд (`Python-Monolith/app`): `routers` — адреса API, `db` — работа с базой, `testing_pyfiles/test.py` — проверка решений, `config/settings.py` — настройки.
- Фронтенд (`sdo/src`): `api` — запросы к серверу, `pages` — страницы, `app/routing` — маршруты.

## 2. Что поправить перед первым запуском

Эти правки нужны и локально, и на сервере.

### 2.1. Файл SDO-BACK/.env

```
SDO_APP__HOST=0.0.0.0
SDO_APP__PORT=8000
SDO_APP__CORS_ORIGINS=http://localhost:4000

SDO_DATABASE__HOST=db
SDO_DATABASE__PORT=5432
SDO_DATABASE__USER=root
SDO_DATABASE__PASSWORD=ПАРОЛЬ_БД
SDO_DATABASE__NAME=postgres

SDO_JWT__SECRET_KEY=ДЛИННАЯ_СЛУЧАЙНАЯ_СТРОКА
SDO_JWT__ALGORITHM=HS256
SDO_JWT__EXPIRES_IN=2592000

CS_APP__HOST=csharp-app
CS_APP__PORT=8080

DOCKER_GID=0
DOCKER_API_VERSION=1.44
```

- Без `CS_APP__*` бэкенд ищет C#-сервис на `localhost:5242` внутри своего контейнера и не находит. Образ .NET 9 по умолчанию слушает порт 8080.
- Секрет для JWT можно получить командой `openssl rand -hex 32`. Старые пароль и секрет лежат в репозитории, использовать их нельзя.
- `DOCKER_GID=0` подходит для Docker Desktop. Значение для Linux-сервера описано в разделе 4.3.

### 2.2. Версия Docker-клиента

Docker Engine 29 не принимает API старше 1.44, а в проекте по умолчанию 1.41. В `python-runner/Dockerfile` замените первую строку:

```dockerfile
FROM docker:29-cli AS dockercli
```

Вместе с `DOCKER_API_VERSION=1.44` это убирает ошибку `client version is too old`.

### 2.3. docker-compose.yml

В исходном файле порты открыты всему интернету, у базы нет именованного тома, а пароль базы прописан прямо в тексте.

В сервисе `app` замените порт:

```yaml
    ports:
      - "127.0.0.1:8000:8000"
```

В сервисе `db` замените пароль, порт и тома:

```yaml
    environment:
      POSTGRES_USER: root
      POSTGRES_PASSWORD: ПАРОЛЬ_БД
      POSTGRES_DB: postgres
    ports:
      - "127.0.0.1:5050:5432"
    volumes:
      - ./init-scripts/init.sql:/docker-entrypoint-initdb.d/init.sql
      - sdo-db-data:/var/lib/postgresql/data
```

В сервисе `csharp-app` **удалите весь блок `ports`** и поставьте тот же пароль в строке `ConnectionStrings__DefaultConnection`. Этот сервис без авторизации выполняет присланный C#-код, наружу его выставлять нельзя.

В конец файла добавьте:

```yaml
volumes:
  sdo-db-data:
```

## 3. Локальный запуск

Нужны Git, Docker Desktop (или Docker Engine с Compose v2) и Node.js 22.

### 3.1. Бэкенд

```bash
git clone https://github.com/REPULSor272/SDO-BACK.git
cd SDO-BACK
# внесите правки из раздела 2
docker compose up -d --build
docker compose ps
```

Первая сборка долгая. Контейнер `python_sandbox_image` сразу завершается — так и задумано, он нужен только для сборки образа.

Проверка:

- <http://localhost:8000/health> должен вернуть `{"status":"ok"}`.
- <http://localhost:8000/docs> открывает Swagger со всеми методами API.
- `docker compose logs -f app python-runner` показывает логи.

### 3.2. Фронтенд

В соседней папке:

```bash
git clone https://github.com/REPULSor272/SDO-FRONT.git
cd SDO-FRONT/sdo-react-main/sdo
npm install --legacy-peer-deps
npm start
```

Сайт откроется на <http://localhost:4000>. Адрес API для разработки уже задан в `.env.development`. `npm ci` здесь падает, потому что `package-lock.json` расходится с `package.json`.

### 3.3. Тестовые пользователи

Из `init.sql` создаются `teacher`, `student` и `student1`…`student10`. Пароль у каждого совпадает с логином.

## 4. Запуск на сервере

Пример для Ubuntu 24.04, команды от root. Возьмите сервер хотя бы с 4 ГБ памяти: каждый контейнер проверки Python может занять до 1 ГБ, а одновременно их до четырёх.

Везде ниже `ВАШ_IP` — это IP **вашего** сервера.

### 4.1. Замените чужой IP

В репозиториях прописаны адреса старых серверов. Поменять нужно здесь:

| Файл | Переменная | Что поставить |
| --- | --- | --- |
| `SDO-FRONT/sdo-react-main/sdo/.env.production` | `REACT_APP_API_URL` | `http://ВАШ_IP/backend` |
| `SDO-BACK/.env` | `SDO_APP__CORS_ORIGINS` | `http://ВАШ_IP` |
| `SDO-BACK/Python-Monolith/.env.example` | `SDO_APP__CORS_ORIGINS` | `http://ВАШ_IP` (только образец, на запуск не влияет) |

Найти все прописанные IP (из папки с обоими репозиториями):

```bash
grep -rnE 'https?://([0-9]{1,3}\.){3}[0-9]{1,3}' SDO-BACK SDO-FRONT/sdo-react-main/sdo \
  --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=build
```

Адреса `127.0.0.1` менять не нужно.

### 4.2. Установите всё нужное

```bash
apt update && apt install -y git curl nginx
curl -fsSL https://get.docker.com | sh
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt install -y nodejs

mkdir -p /opt/sdo && cd /opt/sdo
git clone https://github.com/REPULSor272/SDO-BACK.git
git clone https://github.com/REPULSor272/SDO-FRONT.git
```

### 4.3. Запустите бэкенд

Сделайте правки из разделов 2 и 4.1. Затем узнайте группу Docker-сокета:

```bash
stat -c '%g' /var/run/docker.sock
```

Полученное число впишите в `.env` как `DOCKER_GID=...` и запускайте:

```bash
cd /opt/sdo/SDO-BACK
docker compose up -d --build
curl http://127.0.0.1:8000/health
```

### 4.4. Соберите фронтенд

```bash
cd /opt/sdo/SDO-FRONT/sdo-react-main/sdo
npm install --legacy-peer-deps
npm run build
mkdir -p /var/www/sdo
cp -r build/. /var/www/sdo/
```

Адрес API **вшивается в сайт во время сборки**. Поменяли `.env.production` — соберите и скопируйте заново.

## 5. Nginx

### 5.1. Зачем он нужен

Nginx — веб-сервер, который стоит на входе и принимает все запросы на порт 80. У нас у него две задачи:

- отдавать файлы собранного React;
- быть обратным прокси: запросы на `/backend/...` передавать в FastAPI на `127.0.0.1:8000`.

Так наружу открыт один порт, бэкенд спрятан, а сайт и API живут на одном адресе. `npm start` на сервере не используется: это сервер для разработки.

Готового конфига в репозиториях нет, ниже вариант для этой инструкции.

### 5.2. Конфиг /etc/nginx/sites-available/sdo

```nginx
server {
    listen 80 default_server;
    server_name _;

    root /var/www/sdo;
    index index.html;
    client_max_body_size 5m;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /backend/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 180s;
    }
}
```

- `try_files` нужен, чтобы обновление страницы `/login` или `/Laboratory` не давало 404: маршруты разбирает сам React.
- Слэш в конце `proxy_pass` обязателен: он отрезает `/backend` перед передачей запроса.
- `client_max_body_size` ограничивает размер загружаемого файла.
- `proxy_read_timeout` даёт долгим проверкам кода время завершиться.

### 5.3. Включите конфиг

```bash
ln -s /etc/nginx/sites-available/sdo /etc/nginx/sites-enabled/sdo
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
```

Откройте `http://ВАШ_IP`. Проверка API: `http://ВАШ_IP/backend/health`.

Swagger через `/backend/docs` работать как надо не будет. Открывайте его через SSH-туннель со своего компьютера: `ssh -L 8000:127.0.0.1:8000 root@ВАШ_IP`, затем <http://localhost:8000/docs>.

Если появится домен, впишите его в `server_name`, поставьте HTTPS через certbot, замените адреса в `.env.production` и CORS на `https://ваш-домен` и пересоберите фронт. Без HTTPS пароли идут по сети открытым текстом.

## 6. Обязательно перед тем, как пускать людей

- **Тестовые аккаунты.** Пароль равен логину, в том числе у преподавателя. Удалите их или смените пароли.
- **Скрытый вход преподавателя.** В `db/user_methods.py` (функция `add_user`) регистрация в группе `vasiliy` выдаёт роль преподавателя. Уберите это условие и не создавайте такую группу.
- **C#-проверка не изолирована.** В отличие от Python, код C# выполняется прямо в процессе сервиса. Пока нет песочницы, открывайте C#-лабы только тем, кому доверяете.
- **Docker-сокет.** `python-runner` имеет к нему доступ, а это практически root на сервере. Порт runner наружу не публикуйте.
- **Секреты в git.** Файл `.env` закоммичен. Выполните `git rm --cached .env`, добавьте его в `.gitignore` и помните, что старые значения остаются в истории.
- **Файрвол.** Оставьте порты 22, 80 и 443. Docker обходит ufw, поэтому привязка к `127.0.0.1` из раздела 2.3 важна.

Как правильно сделать пользователя преподавателем: зарегистрируйте его на сайте, затем откройте базу.

```bash
docker compose exec db psql -U root -d postgres
```

```sql
UPDATE "User" SET "roleType" = 'teacher' WHERE username = 'ЛОГИН';

INSERT INTO "TeacherHasGroups" (teacher_id, group_id)
SELECT u.id, g.id FROM "User" u, "Group" g
WHERE u.username = 'ЛОГИН' AND g.name = '211-365';
```

После смены роли нужно выйти и войти заново.

## 7. Обслуживание

### 7.1. Обновление

```bash
cd /opt/sdo/SDO-BACK && git pull && docker compose up -d --build
cd /opt/sdo/SDO-FRONT && git pull
cd sdo-react-main/sdo && npm install --legacy-peer-deps && npm run build
cp -r build/. /var/www/sdo/
```

Свои правки в отслеживаемых файлах могут конфликтовать при `git pull`. Лучше сразу завести свой форк и коммитить настройки туда, но без паролей.

### 7.2. База данных

`init.sql` выполняется только при создании пустой базы. Если переносите старую базу, примените миграции:

```bash
cat init-scripts/migrate_*.sql | docker compose exec -T db psql -U root -d postgres
```

Не запускайте `init.sql` на рабочей базе: он начинается с удаления таблиц.

Резервная копия:

```bash
docker compose exec -T db pg_dump -U root postgres > backup_$(date +%F).sql
```

Команда `docker compose down -v` удаляет базу вместе с данными.

### 7.3. Библиотеки для Python-лаб

Добавьте строку в `python-sandbox/libs.txt` и выполните `docker compose build python-sandbox`. Перезапуск не нужен.

## 8. Если что-то не работает

| Симптом | Что проверить |
| --- | --- |
| Сайт открылся, но войти нельзя | В DevTools (вкладка Network) посмотрите, куда идёт запрос. Если на чужой IP — поправьте `.env.production` и пересоберите |
| Ошибка CORS | `SDO_APP__CORS_ORIGINS` должен точно совпадать с адресом сайта, без слэша в конце. После правки: `docker compose up -d` |
| 502 Bad Gateway | `docker compose ps` и `docker compose logs app` |
| «Сервис проверки кода временно недоступен» | `docker compose logs python-runner`, значения `DOCKER_GID` и `DOCKER_API_VERSION`, собран ли образ `sdo-python-sandbox` |
| Падает проверка C# | `CS_APP__HOST`, `CS_APP__PORT` и `docker compose logs csharp-app` |
| Сменили пароль БД, и бэкенд не подключается | Пароль задаётся только при создании базы. Смените его в самой базе командой `ALTER USER root PASSWORD '...'` |

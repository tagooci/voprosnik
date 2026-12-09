Нужны Python 3.14 и запущенный Docker Desktop.
Команды выполняются из папки с manage.py.

Перед первым запуском:
cp .env.example .env.local
cp .env.example .env.docker
В обоих файлах замените SECRET_KEY и DB_PASSWORD своими значениями.
DB_NAME, DB_USER и DB_PASSWORD должны совпадать в обоих файлах.
В .env.local оставьте DB_HOST=127.0.0.1, в .env.docker укажите DB_HOST=db.
Файлы .env.local и .env.docker не добавляются в Git.
Сгенерируйте два разных значения командой `openssl rand -hex 32`.
Запишите их как CENTRIFUGO_TOKEN_SECRET и CENTRIFUGO_API_KEY. Каждое значение должно совпадать в обоих .env-файлах.

Локальный запуск Django с PostgreSQL и воркером в Docker:
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose --env-file .env.docker up -d --build --wait db worker beat centrifugo
python manage.py migrate
python manage.py runserver

Запуск всего проекта через Docker:
docker compose --env-file .env.docker up --build -d
docker compose --env-file .env.docker exec web python manage.py migrate

Создать администратора локально:
python manage.py createsuperuser
Через Docker:
docker compose --env-file .env.docker exec web python manage.py createsuperuser
Админка: http://localhost:8000/admin/

Заполнить БД локально:
python manage.py fill_db 10
Для большого объёма: python manage.py fill_db 10000
ratio задаёт число пользователей и тегов; вопросов добавляется ratio * 10,
ответов ratio * 100, лайков ratio * 200. Минимальный ratio — 2.
Каждый запуск добавляет данные, существующие записи не удаляются.
Через Docker:
docker compose --env-file .env.docker exec web python manage.py fill_db 10

Проверки:
python manage.py test --noinput
Панель SQL доступна локально при DEBUG=True; при DEBUG=False отключена.

Сайт: http://localhost:8000/
Тестовые письма в MailDev: http://localhost:1080/
Логи пересчёта правой колонки: docker compose --env-file .env.docker logs -f beat worker
Логи: docker compose --env-file .env.docker logs -f web
Остановка контейнеров: docker compose --env-file .env.docker down
Для полного Docker-запуска порты 8000, 8001, 8080, 5432, 6379, 1080 и 1025 должны быть свободны.
Код подключён из текущей папки; после изменения зависимостей пересоберите образ.
Тома media и postgres_data сохраняют файлы и БД после down.
Вход настоящий: зарегистрируйтесь на /signup/ или используйте своего суперпользователя.
Пользователи из fill_db имеют непригодные пароли и предназначены только для тестовых данных.
После регистрации пользователь автоматически входит на сайт.
В /profile/ можно изменить почту, ник и аватар (JPG/PNG/WebP до 2 МБ).
Вопросы добавляются на /ask/, ответы - на странице вопроса.
Голос можно изменить на противоположный, повтор той же оценки запрещён.
Только автор вопроса может выбрать правильный ответ.
Через nginx сайт доступен на http://localhost:8080/; он раздаёт /media/ и /static/.
После изменения моделей выполните migrate локально или через exec web.
Для загрузки аватара в Docker используется отдельный том media; локально — папка media/.

## Как устроено ДЗ5

### Очередь и письмо

1. [`questions/views.py`](questions/views.py), функция `question_detail()`, принимает POST формы ответа. Форма из [`questions/forms.py`](questions/forms.py) сохраняет ответ и проставляет автора и вопрос.
2. После сохранения `transaction.on_commit()` вызывает `.delay()` для письма и публикации события. Каждая задача получает свои аргументы и кладётся в Redis, база `0`.
3. [`application/celery.py`](application/celery.py) загружает настройки Django и через `autodiscover_tasks()` находит функции в [`questions/tasks.py`](questions/tasks.py). Команда запуска воркера и параллельность указаны в [`docker-compose.yml`](docker-compose.yml).
4. `send_answer_email()` находит ответ и берёт `answer.question.author.email`. Тему, текст и получателя меняют в этой функции. Адрес SMTP и имя отправителя задаются в [`application/settings.py`](application/settings.py) и .env. Воркер передаёт письмо в MailDev по SMTP на порт 1025, а браузер показывает его на [localhost:1080](http://localhost:1080/).

### Правая колонка

- При рендеринге страницы [`questions/context_processors.py`](questions/context_processors.py) читает из Redis (база `1`) два ключа. Если ключа нет, вызывается нужная функция из [`questions/sidebar.py`](questions/sidebar.py), и результат сохраняется в кэш. [`base.html`](core/templates/core/layout/base.html) выводит списки.
- Beat читает расписание из Redis (база `2`) и раз в пять минут ставит обе задачи в очередь. Воркер вызывает `refresh_popular_tags()` и `refresh_best_members()` в `questions/tasks.py`. Они пересчитывают те же списки и обновляют кэш на 10 минут. Интервал и срок хранения заданы в `application/settings.py`.
- `calculate_popular_tags()` считает вопросы по тегам за три месяца. `calculate_best_members()` берёт лучший рейтинг каждого автора среди его вопросов и ответов за семь дней. Миграция 0003 оставляет неизвестные даты старых записей пустыми. Такие записи не входят в расчёт.

### Поиск

1. Поле в [`base.html`](core/templates/core/layout/base.html) связано с [`search.js`](questions/static/questions/js/search.js). Скрипт ждёт 300 мс после ввода и отменяет устаревший запрос. Сервер получает `GET /api/questions/search/?q=...`.
2. [`questions/urls.py`](questions/urls.py) направляет запрос в `search_questions()` из [`questions/views.py`](questions/views.py). В этой функции можно поменять минимальную длину и максимальное число результатов.
3. `Question.objects.suggestions()` в [`questions/managers.py`](questions/managers.py) выполняет запрос и сортирует совпадения. [`questions/search.py`](questions/search.py) определяет полнотекстовое выражение по заголовку и тексту, русскую конфигурацию и поиск по началу последнего слова. По этому же выражению строится индекс GIN из модели `Question` и миграции 0004.
4. Django возвращает JSON с заголовками и ссылками. `search.js` создаёт из них выпадающий список. Задержку меняют в `setTimeout(search, 300)`.

### WebSocket и новые ответы

1. [`question.html`](questions/templates/questions/question.html) передаёт в [`realtime.js`](questions/static/questions/js/realtime.js) номер страницы, адрес WebSocket и имя канала, например `questions:33`. JS получает подписанный JWT у Django через `GET /api/realtime/token/` и соединяется с Centrifugo на порту 8001. Скопированный JS-клиент и его лицензия лежат в `questions/static/questions/js/vendor/`.
2. [`centrifugo/config.json`](centrifugo/config.json) задаёт разрешённые адреса сайта и пространство каналов `questions`. Токен удостоверяет соединение, имя канала выбирает вопрос. Через это пространство посетители могут подписываться на события публичных вопросов.
3. Когда другой пользователь сохраняет ответ, задача `publish_new_answer()` вызывает [`questions/realtime.py`](questions/realtime.py). Она делает HTTP-запрос к служебному API Centrifugo с API-ключом и передаёт ID ответа. Centrifugo отправляет это событие всем подписчикам по открытым WebSocket-соединениям.
4. На первой странице `realtime.js` запрашивает `/question/<id>/answers/`. Функция `answer_fragment()` в `views.py` возвращает HTML списка и пагинации. JS заменяет эти два блока. Заглушка пропадает при первом ответе. На второй и следующих страницах JS показывает уведомление со ссылкой на первую.
5. `AnswerManager.for_question()` сортирует ответы от новых к старым. Ссылку из письма строит `Answer.get_absolute_url()`. Она содержит ID ответа, а `answer_link()` в `views.py` по этому ID вычисляет актуальную страницу и перенаправляет к карточке ответа.

Для проверки откройте один вопрос в двух вкладках. В одной отправьте ответ, в другой следите за списком. Для проверки уведомления откройте вторую страницу ответов. Команда `docker compose --env-file .env.docker logs -f worker centrifugo` показывает получение задач и работу сервера WebSocket.

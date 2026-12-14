# Маршруты проекта / 项目路由说明

Документ описывает маршруты, представления, шаблоны, параметры и правила доступа Django-приложения «Система диспетчеризации задач». Список страниц с краткими описаниями находится в [PAGES.md](PAGES.md), визуальные материалы — в [PROTOTYPES.md](PROTOTYPES.md).

本文档说明 Django 应用「任务调度系统」的路由、视图、模板、参数和访问规则。页面概览见 [PAGES.md](PAGES.md)，视觉原型与截图见 [PROTOTYPES.md](PROTOTYPES.md)。

## 1. Общие правила / 通用约定

- Корневая конфигурация `config/urls.py` подключает `admin/` и все маршруты приложения `tasks` через `include("tasks.urls")`; базовый префикс HTML- и API-маршрутов — `/`.
- `tasks/urls.py` — единая точка регистрации HTML-страниц, POST-действий и JSON API. Имена маршрутов (`name=...`) используются в шаблонах тегом `{% url %}` и в представлениях функцией `reverse()`.
- HTML-страницы личного кабинета (`/tasks/...`) защищены `@login_required`: гость перенаправляется на `/login/?next=...`. Объекты задач, подзадач, истории, статистики и напоминаний выбираются только для `request.user`; обращение к чужой или несуществующей задаче возвращает `404`.
- HTML-формы изменения данных работают методом `POST`, содержат `{% csrf_token %}` и после успешного выполнения возвращают редирект (PRG-паттерн). GET-запросы не изменяют данные.
- JSON API использует `ApiLoginRequiredMixin`: без активной сессии возвращается `401` и JSON `{"error": "Требуется авторизация"}`. Тело изменяющих запросов — JSON-объект. При сессионной аутентификации POST/PATCH/DELETE также требуют CSRF-токен (получить через `GET /api/csrf/` и передать в заголовке `X-CSRFToken` или cookie-механизмом).
- Ошибки валидации и некорректные query-параметры в API возвращают `400` с JSON `{"error": "..."}`; отсутствующий или чужой объект — `404`; неподдерживаемый метод — `405`.
- Базовый адрес локального сервера: `http://127.0.0.1:8000`.

上述约定适用于页面和 API：未登录访问 API 返回 401；页面要求登录；任务相关数据只对当前用户可见；GET 不修改数据；表单 POST 带 CSRF；API 的参数或数据错误返回 400，对象不存在或不属于当前用户返回 404。

## 2. HTML-страницы / HTML 页面

| URL | Имя / 名称 | Методы | Представление / 视图 | Шаблон | Доступ / 权限 | Назначение и данные / 用途与数据 |
|---|---|---|---|---|---|---|
| `/` | `home` | GET | `views.home` | — | Публичный / 公开 | Редирект на `/tasks/`; для гостя дальнейший переход ведёт на страницу входа. <br>重定向到 `/tasks/`；未登录时随后跳转到登录页。 |
| `/login/` | `login` | GET, POST | `LoginView` с `LoginForm`, `redirect_authenticated_user=True` | `tasks/login.html` | Публичный / 公开 | Аутентификация по логину и паролю; поддержка `next`; ошибки формы выводятся в шаблоне. <br>用户名密码登录；支持 `next`；模板中显示表单错误。 |
| `/register/` | `register` | GET, POST | `views.register_view` | `tasks/register.html` | Публичный; авторизованный пользователь перенаправляется в `/tasks/` / 公开；已登录用户重定向到 `/tasks/` | GET показывает форму, POST создаёт пользователя через `User.objects.create_user`, выполняет `login()` и перенаправляет в `/tasks/`. <br>GET 显示表单；POST 创建用户、自动登录并跳转任务列表。 |
| `/logout/` | `logout` | POST | `LogoutView(next_page="login")` | — | POST, активная сессия / POST，已登录 | Завершает сессию и перенаправляет на `/login/`. <br>退出登录并跳转 `/login/`。 |
| `/tasks/` | `task_list` | GET | `views.task_list_page` | `tasks/task_list.html` | Только авторизованные / 仅登录用户 | Список задач пользователя с KPI-карточками, поиском, фильтрами, сортировкой и пагинацией. Контекст: `page`, `tasks`, `paginator`, `filters`, `current_ordering`, `ordering_options`, `categories`, `summary`, `query_without_page`, `error`. Некорректные параметры показываются как сообщение об ошибке и не роняют страницу. <br>当前用户任务列表，包含指标卡、搜索、筛选、排序、分页。查询参数错误时在页面显示错误提示。 |
| `/tasks/create/` | `task_create` | GET, POST | `views.task_create_view` | `tasks/task_form.html` | Только авторизованные / 仅登录用户 | GET — пустая форма; POST — валидация `TaskForm`, вызов `services.create_task()`, редирект на карточку. Контекст: `form`, `mode="create"`, `page_title`, `eyebrow`, `submit_label`, `cancel_url`. <br>GET 显示空表单；POST 校验并创建任务，成功后跳转详情页。 |
| `/tasks/<pk>/` | `task_detail` | GET | `views.task_detail_page` | `tasks/task_detail.html` | Владелец задачи / 任务所有者 | Карточка задачи: описание, подзадачи, прогресс, история, допустимые переходы статуса. Выборка ограничена `user=request.user`; чужая задача — `404`. <br>任务详情：描述、子任务、进度、历史记录、状态流转；他人任务返回 404。 |
| `/tasks/<pk>/edit/` | `task_edit` | GET, POST | `views.task_edit_view` | `tasks/task_form.html` | Владелец задачи / 任务所有者 | Форма редактирования с предзаполненными полями; POST вызывает `services.update_task()` и переходит на карточку. <br>预填任务数据的编辑表单；保存成功后返回任务详情。 |
| `/tasks/statistics/` | `statistics` | GET | `views.statistics_page` | `tasks/statistics.html` | Только авторизованные / 仅登录用户 | Статистика за период и группировку по текущему пользователю. Параметры `date_from`, `date_to`, `group_by` (`day`, `week`, `month`; по умолчанию `month`). При ошибке параметров значения сбрасываются, показывается сообщение. <br>当前用户按时间段统计；支持按天/周/月分组；参数错误时显示提示并恢复默认值。 |
| `/admin/` | `admin` | GET, POST | Django admin site | шаблоны admin | `is_staff` и права модели; суперпользователь имеет все права / `is_staff` 及模型权限；超级用户拥有全部权限 | Управление пользователями (`CustomUserAdmin`), категориями, задачами, подзадачами и историей изменений. <br>管理用户、分类、任务、子任务和修改历史。 |

## 3. HTML POST-действия / HTML POST 操作

Все маршруты требуют входа и проверяют, что объект принадлежит `request.user`. Формы отправляются со страницы карточки задачи. После выполнения возвращается `302/303`-редирект.

以下路由均要求登录并检查对象归属。表单从任务详情页提交，完成后通过重定向返回页面。

| URL | Имя / 名称 | Представление / 视图 | Тело запроса / 请求体 | Успешный результат / 成功结果 |
|---|---|---|---|---|
| `/tasks/<pk>/status/` | `task_status_change` | `views.task_status_change_view` | `status` — новое значение статуса | `redirect("task_detail", pk=...)` |
| `/tasks/<pk>/delete/` | `task_delete` | `views.task_delete_view` | — | `redirect("task_list")` |
| `/tasks/<pk>/subtasks/add/` | `subtask_add` | `views.subtask_add_view` | `title`, необязательный `due_date` | `redirect("task_detail", pk=...)` |
| `/subtasks/<pk>/toggle/` | `subtask_toggle` | `views.subtask_toggle_view` | — | `redirect("task_detail", pk=...)` |
| `/subtasks/<pk>/delete/` | `subtask_delete` | `views.subtask_delete_view` | — | `redirect("task_detail", pk=...)` |

## 4. Query-параметры страниц / 页面查询参数

### 4.1 `/tasks/`: фильтры, сортировка, пагинация

| Параметр | Допустимые значения / 说明 | По умолчанию / 默认 |
|---|---|---|
| `search` | Строка до 100 символов; поиск без учёта регистра по названию и описанию. <br>最长 100 字符，按标题和描述进行不区分大小写搜索。 | не задан |
| `status` | `new`, `in_progress`, `done`, `cancelled` | не задан |
| `priority` | `low`, `medium`, `high` | не задан |
| `category` | Целое число ≥ 1 — id категории. <br>整数，≥ 1，分类 id。 | не задан |
| `deadline_from`, `deadline_to` | Даты `YYYY-MM-DD`; границы включительно; `from` не позже `to`. <br>日期格式 `YYYY-MM-DD`；包含边界；开始日期不得晚于结束日期。 | не задан |
| `created_from`, `created_to` | Даты `YYYY-MM-DD`; границы по дате создания; `from` не позже `to`. <br>按创建日期筛选；起止规则同上。 | не задан |
| `overdue` | `true/1/yes` — только просроченные; `false/0/no` — исключить просроченные. <br>`true/1/yes` 仅显示逾期任务；`false/0/no` 排除逾期任务。 | не задан |
| `ordering` | Одно поле из `created_at`, `deadline`, `title`, `status`; префикс `-` — обратный порядок. <br>可选字段以及 `-` 倒序前缀。 | `-created_at` |
| `page` | Целое число ≥ 1. <br>整数，≥ 1。 | `1` |
| `page_size` | Целое число от 1 до 100. <br>整数，1–100。 | `20` |

Для гостя и при ошибке параметров HTML-страница не раскрывает данные: используется пустой/безопасный результат, а при ошибке выводится сообщение `error`. В API те же параметры дают `400` с текстом ошибки. Страница API возвращает `count`, `page`, `page_size`, `pages`, `next`, `previous`, `results`; список задач HTML использует `Paginator`.

### 4.2 `/tasks/statistics/`

| Параметр | Значения | По умолчанию / 默认 |
|---|---|---|
| `date_from`, `date_to` | `YYYY-MM-DD`; фильтр по дате создания задачи; `date_from` не позже `date_to`. <br>按任务创建日期筛选；开始不得晚于结束。 | не заданы |
| `group_by` | `day`, `week`, `month` | `month` |

## 5. JSON API

Все защищённые маршруты требуют активной сессии. Для авторизации и регистрации через API также требуется CSRF-токен, получаемый через `GET /api/csrf/`.

| URL | Методы | Представление / 视图 | Назначение / 用途 |
|---|---|---|---|
| `/api/csrf/` | GET | `views.api_csrf` | Возвращает `{"csrf_token": "..."}` и устанавливает cookie. <br>返回 CSRF 令牌并设置 cookie。 |
| `/api/register/` | POST | `views.api_register` | JSON: `username` (1–150), `password` (≥ 6), `password2` (необязательно), `nickname` (≤ 100). Создаёт пользователя, выполняет вход, возвращает `201` и `user`. <br>创建用户并登录，返回 201。 |
| `/api/login/` | POST | `views.api_login` | JSON: `username`, `password`; возвращает `user` или `401`. <br>登录，返回用户或 401。 |
| `/api/logout/` | POST | `views.api_logout` | Завершает сессию, возвращает `{"detail": "Выход выполнен"}`. <br>退出登录。 |
| `/api/tasks/` | GET, POST | `TaskListCreateView` | GET — список задач пользователя с фильтрами, `ordering`, `page`, `page_size`; POST — создать задачу. <br>GET 获取任务列表；POST 创建任务。 |
| `/api/tasks/<pk>/` | GET, PATCH, DELETE | `TaskDetailView` | GET — задача; PATCH — частичное обновление полей и/или статуса; DELETE — удаление (`204`). Чужая задача — `404`. <br>获取、修改、删除任务；他人的任务返回 404。 |
| `/api/tasks/<pk>/subtasks/` | GET, POST | `TaskSubtasksView` | GET — подзадачи задачи, параметры `status`, `ordering`; POST — добавить подзадачу (`title`, `due_date`). <br>获取或添加子任务。 |
| `/api/subtasks/<pk>/` | PATCH, DELETE | `SubtaskDetailView` | PATCH — изменить `status` подзадачи; DELETE — удалить подзадачу (`204`). <br>修改子任务状态或删除子任务。 |
| `/api/categories/` | GET, POST | `CategoryListCreateView` | GET — справочник с `search` и `ordering` (`name`, `-name`); POST — создать категорию (`name`, `description`). <br>获取或创建分类。 |
| `/api/history/` | GET | `TaskHistoryView` | История изменений пользователя; параметры `task`, `change_type`, `date_from`, `date_to`, `ordering`, `page`, `page_size`. <br>当前用户的修改历史；支持按任务、操作类型、日期、排序和分页筛选。 |
| `/api/statistics/` | GET | `StatisticsView` | Статистика пользователя; `date_from`, `date_to`, `group_by` (`day`, `week`, `month`). <br>用户统计；支持日期区间和分组。 |
| `/api/reminders/` | GET | `RemindersView` | Задачи с ближайшими дедлайнами; `days` — целое от 1 до 30, по умолчанию 7. <br>即将到期任务；`days` 为 1–30 的整数，默认 7。 |

### Формат задачи в JSON / JSON 任务字段

`serialize_task()` возвращает: `id`, `title`, `description`, `category_id`, `category_name`, `priority`, `priority_display`, `status`, `status_display`, `created_at`, `deadline`, `completed_at`, `is_overdue`, `progress`. Подзадача: `id`, `task_id`, `title`, `status`, `status_display`, `due_date`. История: `id`, `task_id`, `task_title`, `change_type`, `change_type_display`, `field_name`, `old_value`, `new_value`, `changed_at`.

创建/редактирование задачи в API принимает `title`, `description`, `category` (id категории или `null`), `priority` (`low`/`medium`/`high`), `deadline` (ISO-8601 или `null`); изменение статуса — поле `status`. Допустимые переходы статусов определены в `services.ALLOWED_TRANSITIONS`; завершить задачу со статусом `done` можно только при отсутствии незавершённых подзадач.

## 6. Карта кода / 代码位置

| Файл / 文件 | Содержимое / 内容 |
|---|---|
| `config/urls.py` | Подключение `admin/` и `tasks.urls`. |
| `tasks/urls.py` | Все HTML-, POST- и API-маршруты, имена URL. |
| `tasks/views.py` | Страничные и API-представления, валидация параметров, сериализация. |
| `tasks/forms.py` | `LoginForm`, `RegisterForm`, `TaskForm`, `SubtaskForm`. |
| `tasks/services.py` | Бизнес-логика задач, статусов, подзадач, статистики и напоминаний. |
| `tasks/models.py` | Модели `User`, `Category`, `Task`, `Subtask`, `TaskHistory`. |
| `tasks/templates/tasks/` | HTML-шаблоны страниц. |

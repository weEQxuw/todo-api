# Todo API — автоматизированный процесс релиза: DevOps проект

# Тема: автоматизация выпуска новой версии приложения (Git -> тесты -> контроль качества -> образ -> продакшен).

## Архитектура
# Поток развертывания: Git (соглашение о коммитах / conventional commits) -> Jenkins (релизный пайплайн) -> Docker image -> Ansible deploy -> контейнер на 127.0.0.1:APP_PORT

- src/                  # FastAPI приложение (CRUD для задач todo, эндпоинт /health)
- tests/                # Тесты на pytest (10 тестов)
- scripts/              # Скрипты релиза: SemVer (next_version.sh), генерация CHANGELOG (make_changelog.sh), дымовые тесты (smoke_test.sh)
- ansible/              # Идемпотентное развертывание контейнера (модуль docker_container, именованный том todo-data)
- Jenkinsfile           # Основной релизный пайплайн
- Jenkinsfile.rollback  # Пайплайн для отката (rollback) на предыдущую версию

## Этапы релизного пайплайна
# Последовательность действий в Jenkins:
# Checkout -> Validate -> Lint & Security -> Test & Coverage Gate >=80% -> Build Image -> Smoke Test -> Approval -> Deploy -> Verify -> Release

# Правило автоматического вычисления версии на основе тегов git и типов коммитов (Conventional Commits):
# feat! или BREAKING CHANGE -> major (мажорная версия, например, 1.0.0 -> 2.0.0)
# feat -> minor (минорная версия, например, 1.0.0 -> 1.1.0)
# other (остальные, например, fix, docs, chore) -> patch (патч, например, 1.0.0 -> 1.0.1)
# Если тегов в репозитории еще нет -> старт с версии 1.0.0

## Локальное воспроизведение
# Команды для локального запуска, сборки и проверки приложения:

# 1. Установка зависимостей Python
pip install -r requirements.txt

# 2. Запуск набора тестов с подробным выводом
python3 -m pytest tests/ -v

# 3. Сборка Docker-образа с явным указанием тега версии
docker build -t todo-api:1.0.0 .

# 4. Развертывание через Ansible с передачей переменных тега образа и целевого порта
ansible-playbook ansible/deploy.yml --extra-vars "image_tag=1.0.0 APP_PORT=18000"

# 5. Проверка доступности приложения (health check)
curl http://127.0.0.1:18000/health

# 6. Запуск bash-скрипта дымового тестирования на указанном порту
bash scripts/smoke_test.sh 18000

## Откат
# Задача (Job) в Jenkins, использующая файл Jenkinsfile.rollback.
# Принимает строковый параметр ROLLBACK_VERSION (например, 1.0.0) для быстрого отката к предыдущей стабильной версии приложения.

## Демонстрационные сценарии

### Сценарий А: Первый релиз
todo-api-release → Build with Parameters → DEPLOY=true → Proceed на Approval
Результат: v1.0.0 в production, тег v1.0.0 в Git

### Сценарий Б: Minor-релиз
Добавить фичу (feat: add stats) → запустить релиз
Результат: версия выросла до 1.1.0, endpoint /stats работает

### Сценарий В: Блокировка Quality Gate
Добавить непокрытый код → запустить релиз
Результат: FAILURE на Test & Coverage Gate (coverage 75% < 80%)

### Сценарий Г: Rollback
todo-api-rollback → ROLLBACK_VERSION=1.1.0
Результат: версия откатилась к 1.1.0

### Сценарий Д: Сломанный тест
Ветка broken-tests → запустить релиз
Результат: FAILURE на Test & Coverage Gate

### Сценарий Е: Неверная ветка
GIT_BRANCH=does-not-exist → запустить релиз
Результат: FAILURE на Checkout

### Сценарий Ж: Защита параметров
RUN_TESTS=false, DEPLOY=true → запустить релиз
Результат: FAILURE на Validate

### Сценарий З: Идемпотентность
Повторный запуск без новых коммитов
Результат: SUCCESS, ansible changed=0 (контейнер не пересоздан)

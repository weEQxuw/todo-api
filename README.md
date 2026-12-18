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

## Архитектура решения

```mermaid
flowchart TD
    Dev["👨‍💻 Разработчик<br/>conventional commits"] -->|push| Git["📦 Git репозиторий<br/>todo-api"]
    Git -->|webhook/trigger| Jenkins

    subgraph Jenkins["🟦 Jenkins CI/CD"]
        direction TB
        CO["Checkout SCM"] --> VAL["Validate<br/>файлы, параметры"]
        VAL --> LINT["Lint & Security<br/>flake8 + bandit"]
        LINT --> TEST["Test & Coverage Gate<br/>pytest + coverage ≥80%"]
        TEST --> BUILD["Build Image<br/>docker build todo-api:VERSION"]
        BUILD --> SMOKE["Smoke Test<br/>бизнес-логика в изолированном контейнере"]
        SMOKE --> APPROVAL{"Approval Gate<br/>ручное подтверждение"}
        APPROVAL -->|✅| DEPLOY["Deploy<br/>Ansible playbook"]
        APPROVAL -->|❌| STOP["стоп"]
        DEPLOY --> VERIFY["Verify<br/>curl /health + smoke"]
        VERIFY --> RELEASE["Release<br/>git tag + CHANGELOG"]
    end

    Jenkins -->|docker build| Docker["🐳 Docker Engine<br/>todo-api:VERSION"]
    Jenkins -->|ansible-playbook| Ansible["⚙️ Ansible<br/>deploy.yml"]
    Ansible -->|docker_container| Container["📦 Контейнер<br/>todo-api<br/>127.0.0.1:18000→8000"]
    Docker -->|image| Ansible
    Container --> Volume[("💾 Volume<br/>todo-data<br/>SQLite БД")]

    Jenkins -.->|rollback| Rollback["🔄 Rollback Job<br/>Jenkinsfile.rollback"]
    Rollback -->|развернуть<br/>предыдущий образ| Ansible

    style Dev fill:#f9d976
    style Git fill:#f05032,color:#fff
    style Jenkins fill:#335577,color:#fff
    style Docker fill:#2496ed,color:#fff
    style Ansible fill:#1a1918,color:#fff
    style Container fill:#0db7ed,color:#fff
    style Volume fill:#aaa
    style Rollback fill:#ff6b6b,color:#fff

**Плюсы:** рендерится прямо на GitHub, редактируется как текст, не нужен draw.io.

---

## Вариант 2. draw.io (редактируемый XML-файл)

Сохраните как `architecture.drawio` и откройте в https://app.diagrams.net (или в VS Code с плагином Draw.io Integration):

```xml
<mxfile host="app.diagrams.net" modified="2026-12-19" agent="todo-api">
  <diagram name="Architecture" id="arch">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10">
      <root>
        <mxCell id="0"/>
        <mxCell id="…e="📦 Git&#xa;todo-api" style="shape=cylinder;fillColor=#f05032;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="220" y="200" width="100" height="80" as="geometry"/>
        </mxCell>

        <!-- Jenkins -->
        <mxCell id="jenkins" value="🟦 Jenkins&#xa;Release Pipeline" style="rounded=1;fillColor=#335577;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="400" y="100" width="160" height="280" as="geometry"/>
        </mxCell>

        <!-- Стадии внутри Jenkins -->
        <mxCell id="s1" value="Checkout" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="10" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s2" value="Validate" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="45" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s3" value="Lint &amp; Security" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="80" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s4" value="Test &amp; Coverage Gate" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="115" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s5" value="Build Image" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="150" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s6" value="Smoke Test" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="185" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s7" value="Approval Gate" style="rounded=1;fillColor=#ffd966;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="220" width="120" height="30" as="geometry"/>
        </mxCell>
        <mxCell id="s8" value="Deploy" style="rounded=1;fillColor=#fff;strokeColor=#333;" vertex="1" parent="jenkins">
          <mxGeometry x="20" y="255" width="120" height="20" as="geometry"/>
        </mxCell>

        <!-- Docker Engine -->
        <mxCell id="docker" value="🐳 Docker Engine&#xa;todo-api:VERSION" style="rounded=1;fillColor=#2496ed;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="620" y="100" width="140" height="100" as="geometry"/>
        </mxCell>

        <!-- Ansible -->
        <mxCell id="ansible" value="⚙️ Ansible&#xa;deploy.yml" style="rounded=1;fillColor=#1a1918;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="620" y="220" width="140" height="80" as="geometry"/>
        </mxCell>

        <!-- Контейнер -->
        <mxCell id="container" value="📦 Контейнер&#xa;todo-api&#xa;127.0.0.1:18000" style="shape=cube;fillColor=#0db7ed;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="820" y="180" width="140" height="120" as="geometry"/>
        </mxCell>

        <!-- Volume -->
        <mxCell id="volume" value="💾 Volume&#xa;todo-data" style="shape=cylinder;fillColor=#aaa;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="840" y="320" width="100" height="60" as="geometry"/>
        </mxCell>


        <!-- Rollback Job -->
        <mxCell id="rollback" value="🔄 Rollback Job&#xa;Jenkinsfile.rollback" style="rounded=1;fillColor=#ff6b6b;fontColor=#fff;strokeColor=#000;" vertex="1" parent="1">
          <mxGeometry x="400" y="420" width="160" height="60" as="geometry"/>
        </mxCell>

        <!-- Стрелки -->
        <mxCell id="e1" style="endArrow=classic;strokeColor=#333;" edge="1" source="dev" target="git" parent="1"/>
        <mxCell id="e2" style="endArrow=classic;strokeColor=#333;" edge="1" source="git" target="jenkins" parent="1"/>
        <mxCell id="e3" style="endArrow=classic;strokeColor=#2496ed;strokeWidth=2;" edge="1" source="jenkins" target="docker" parent="1"/>
        <mxCell id="e4" style="endArrow=classic;strokeColor=#1a1918;strokeWidth=2;" edge="1" source="jenkins" target="ansible" parent="1"/>
        <mxCell id="e5" style="endArrow=classic;strokeColor=#0db7ed;strokeWidth=2;" edge="1" source="docker" target="ansible" parent="1"/>
        <mxCell id="e6" style="endArrow=classic;strokeColor=#0db7ed;strokeWidth=2;" edge="1" source="ansible" target="container" parent="1"/>
        <mxCell id="e7" style="endArrow=classic;strokeColor=#aaa;strokeWidth=2;" edge="1" source="container" target="volume" parent="1"/>
        <mxCell id="e8" style="endArrow=classic;strokeColor=#ff6b6b;strokeWidth=2;dashed=1;" edge="1" source="rollback" target="ansible" parent="1"/>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>

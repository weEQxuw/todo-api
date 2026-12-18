# Todo API — автоматизация выпуска новой версии приложения

Тема: автоматизация выпуска новой версии приложения (Git → тесты → контроль качества → образ → продакшен).

## Архитектура решения

```mermaid
flowchart TD
    Dev["Разработчик: conventional commits"] -->|push| Git["Git-репозиторий todo-api"]
    Git -->|trigger| Jenkins

    subgraph Jenkins["Jenkins CI/CD (release pipeline)"]
        direction TB
        CO["1. Checkout + SemVer"] --> VAL["2. Validate"]
        VAL --> LINT["3. Lint & Security: flake8 + bandit"]
        LINT --> TEST["4. Test & Coverage Gate: pytest + coverage >=80%"]
        TEST --> BUILD["5. Build Image: docker build todo-api:VERSION"]
        BUILD --> SMOKE["6. Smoke Test: изолированный контейнер"]
        SMOKE --> APPROVAL{"7. Approval Gate: ручное подтверждение"}
        APPROVAL -->|ok| DEPLOY["8. Deploy: ansible-playbook"]
        APPROVAL -->|reject| STOP["стоп"]
        DEPLOY --> VERIFY["9. Verify: curl /health + smoke"]
        VERIFY --> RELEASE["10. Release: git tag + CHANGELOG"]
    end

    Jenkins -->|docker build| Docker["Docker Engine: todo-api:VERSION"]
    Jenkins -->|ansible-playbook| Ansible["Ansible deploy.yml"]
    Docker -->|image| Ansible
    Ansible -->|docker_container| Container["Контейнер todo-api 127.0.0.1:18000"]
    Container --> Volume[("Volume todo-data: SQLite")]

    Jenkins -.->|rollback| Rollback["Rollback Job Jenkinsfile.rollback"]
    Rollback -.->|развернуть предыдущий образ| Ansible

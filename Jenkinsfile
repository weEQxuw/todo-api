pipeline {
    agent any

    environment {
        PATH = "${env.PATH}:${env.HOME}/.local/bin"
    }

    parameters {
        string(name: 'REPO_URL', defaultValue: 'https://github.com/weEQxuw/todo-api')
        string(name: 'GIT_BRANCH', defaultValue: 'master')
        booleanParam(name: 'RUN_TESTS', defaultValue: true)
        booleanParam(name: 'DEPLOY', defaultValue: false)
        string(name: 'APP_PORT', defaultValue: '18000')
    }

    stages {
        stage('Checkout') {
            steps {
                checkout([$class: 'GitSCM',
                    branches: [[name: "*/${params.GIT_BRANCH}"]],
                    userRemoteConfigs: [[url: "${params.REPO_URL}"]]])
                script {
                    env.COMMIT_SHA = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.LAST_TAG = sh(script: 'git describe --tags --abbrev=0 2>/dev/null || true', returnStdout: true).trim()
                    env.RELEASE_VERSION = sh(script: 'bash scripts/next_version.sh', returnStdout: true).trim()
                    echo "Branch: ${params.GIT_BRANCH}, SHA: ${env.COMMIT_SHA}"
                    echo "Last tag: ${env.LAST_TAG}, next version: ${env.RELEASE_VERSION}"
                }
            }
        }

        stage('Validate') {
            steps {
                script {
                    sh '''
                        for f in README.md requirements.txt Dockerfile Jenkinsfile Jenkinsfile.rollback; do
                            [ -f "$f" ] || { echo "Missing: $f"; exit 1; }
                        done
                        for d in src tests scripts ansible; do
                            [ -d "$d" ] || { echo "Missing: $d"; exit 1; }
                        done
                    '''
                    if (!params.REPO_URL || !params.GIT_BRANCH) {
                        error 'REPO_URL and GIT_BRANCH cannot be empty'
                    }
                    def port = params.APP_PORT as int
                    if (port < 1024 || port > 65535) {
                        error "APP_PORT must be in 1024-65535, got ${port}"
                    }
                    if (params.DEPLOY && !params.RUN_TESTS) {
                        error 'DEPLOY=true is not allowed without RUN_TESTS=true'
                    }
                }
            }
        }

        stage('Lint & Security') {
            steps {
                sh '''
                    pip install --break-system-packages -q flake8 bandit
                    flake8 src tests --max-line-length=120
                    bandit -r src -f txt -o bandit-report.txt || true
                    if grep -q "Severity: High" bandit-report.txt; then
                        echo "BLOCKED: high severity security issue"
                        cat bandit-report.txt
                        exit 1
                    fi
                '''
            }
        }

        stage('Test & Coverage Gate') {
            when { expression { return params.RUN_TESTS } }
            steps {
                sh '''
                    pip install --break-system-packages -q -r requirements.txt
                    python3 -m coverage run -m pytest tests/ -v
                    python3 -m coverage xml -o coverage.xml
                    python3 -m coverage report --fail-under=80
                '''
            }
        }

        stage('Build Image') {
            steps {
                sh '''
                    docker build -t todo-api:${RELEASE_VERSION} .
                    docker tag todo-api:${RELEASE_VERSION} todo-api:latest
                '''
            }
        }

        stage('Smoke Test') {
            steps {
                script {
                    def smokePort = (params.APP_PORT as int) + 1
                    sh """
                        docker rm -f todo-api-smoke >/dev/null 2>&1 || true
                        docker run -d --name todo-api-smoke \
                            -p 127.0.0.1:${smokePort}:8000 \
                            -e APP_VERSION=${RELEASE_VERSION} \
                            todo-api:${RELEASE_VERSION}
                        sleep 3
                        bash scripts/smoke_test.sh ${smokePort}
                        docker rm -f todo-api-smoke
                    """
                }
            }
        }


        stage('Approval') {
            when { expression { return params.DEPLOY } }
            steps {
                input message: "Deploy todo-api v${env.RELEASE_VERSION} to production?", ok: 'Deploy'
            }
        }

        stage('Deploy') {
            when { expression { return params.DEPLOY } }
            steps {
                sh '''
                    pip install --break-system-packages -q ansible docker
                    ansible-playbook ansible/deploy.yml \
                        --extra-vars "image_tag=${RELEASE_VERSION} APP_PORT=${APP_PORT}"
                '''
            }
        }

        stage('Verify') {
            when { expression { return params.DEPLOY } }
            steps {
                sh '''
                    curl --fail http://127.0.0.1:${APP_PORT}/health
                    bash scripts/smoke_test.sh ${APP_PORT}
                '''
            }
        }

        stage('Release') {
            when { expression { return params.DEPLOY } }
            steps {
                sh '''
                    bash scripts/make_changelog.sh "${LAST_TAG}" "${RELEASE_VERSION}" > CHANGELOG.md
                    cat CHANGELOG.md
                    git config user.email "jenkins@todo-api.local"
                    git config user.name "Jenkins CI"
                    git tag -a "v${RELEASE_VERSION}" -m "Release v${RELEASE_VERSION}" || echo "Tag already exists"
                '''
                withCredentials([usernamePassword(credentialsId: 'github-creds', usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                    sh '''
                        git push -q "https://${GIT_USER}:${GIT_TOKEN}@github.com/weEQxuw/todo-api.git" "v${RELEASE_VERSION}" || echo "WARN: tag push failed"
                    '''
                }
            }
        }
    }


    post {
        success {
            echo 'BUILD SUCCESS'
            sh '''
                echo "Build: ${BUILD_NUMBER}" > build-info.txt
                echo "Version: ${RELEASE_VERSION}" >> build-info.txt
                echo "SHA: ${COMMIT_SHA}" >> build-info.txt
                echo "Branch: ${GIT_BRANCH}" >> build-info.txt
                echo "Image: todo-api:${RELEASE_VERSION}" >> build-info.txt
                echo "Port: ${APP_PORT}" >> build-info.txt
            '''
        }
        failure {
            echo 'BUILD FAILED'
        }
        always {
            archiveArtifacts artifacts: 'build-info.txt, coverage.xml, CHANGELOG.md, bandit-report.txt', allowEmptyArchive: true, fingerprint: true
        }
    }
}

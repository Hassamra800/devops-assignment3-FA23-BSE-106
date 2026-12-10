// CI/CD pipeline for the Student Notes app (Flask + MySQL).
// Plugins: Git, Pipeline, Docker Pipeline, GitHub (webhook trigger), Warnings NG, JUnit, Email Extension.
pipeline {
    agent any

    triggers { githubPush() }

    environment {
        NET      = 'notes-net'
        DB_NAME  = 'notes-db'
        APP_NAME = 'notes-app'
        APP_PORT = '5000'
        APP_IMG  = "notes-app:${BUILD_NUMBER}"
        TEST_IMG = "notes-selenium:${BUILD_NUMBER}"
    }

    options { timestamps() }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }

        stage('Lint') {
            steps {
                // flake8 --output-file appends, so start each build with a fresh report
                sh 'mkdir -p reports && rm -f reports/flake8.txt'
                script {
                    docker.image('python:3.12-slim').inside {
                        sh '''
                            pip install --quiet --no-cache-dir --target /tmp/lint flake8
                            PYTHONPATH=/tmp/lint python -m flake8 --format=pylint --tee \
                                --output-file reports/flake8.txt . || true
                            echo "flake8 issues: $(wc -l < reports/flake8.txt)"
                        '''
                    }
                }
            }
            post {
                always {
                    recordIssues tools: [flake8(pattern: 'reports/flake8.txt')],
                                 qualityGates: [[threshold: 1, type: 'TOTAL', unstable: false]]
                    archiveArtifacts artifacts: 'reports/flake8.txt', allowEmptyArchive: true
                }
            }
        }

        stage('Build') {
            steps {
                script {
                    docker.image('python:3.12-slim').inside {
                        sh '''
                            python -m venv /tmp/venv
                            /tmp/venv/bin/pip install --quiet --no-cache-dir -r requirements.txt
                            /tmp/venv/bin/python -m compileall -q app.py
                            /tmp/venv/bin/python -c "import app; print('app imports OK, routes:', sorted(r.rule for r in app.app.url_map.iter_rules()))"
                        '''
                    }
                    docker.build(env.APP_IMG, '.')
                }
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([string(credentialsId: 'mysql-password', variable: 'DB_PASS')]) {
                    sh '''
                        docker network inspect $NET >/dev/null 2>&1 || docker network create $NET
                        docker rm -f $APP_NAME >/dev/null 2>&1 || true

                        # Database server in its own container (data kept in a named volume)
                        if ! docker ps --format '{{.Names}}' | grep -qx $DB_NAME; then
                            docker rm -f $DB_NAME >/dev/null 2>&1 || true
                            docker run -d --name $DB_NAME --network $NET \
                                -e MYSQL_ROOT_PASSWORD="$DB_PASS" -e MYSQL_DATABASE=notesdb \
                                -e MYSQL_USER=notes -e MYSQL_PASSWORD="$DB_PASS" \
                                -v notes-db-data:/var/lib/mysql mysql:8.4
                        fi
                        for i in $(seq 1 40); do
                            docker exec $DB_NAME mysqladmin ping -h 127.0.0.1 --silent && break; sleep 3
                        done

                        # Application container, talks to MySQL by container name over the network
                        docker run -d --name $APP_NAME --network $NET -p $APP_PORT:5000 \
                            -e DB_HOST=$DB_NAME -e DB_USER=notes -e DB_PASSWORD="$DB_PASS" -e DB_NAME=notesdb \
                            $APP_IMG

                        # APP_HOST: host running Docker (localhost on EC2; set globally in Jenkins otherwise)
                        URL=http://${APP_HOST:-localhost}:$APP_PORT/health
                        for i in $(seq 1 30); do
                            curl -fs $URL && break; sleep 2
                        done
                        echo
                        echo "Verifying the app on its port: $URL"
                        curl -fs $URL
                        docker ps --filter name=notes-
                    '''
                }
            }
        }

        stage('Selenium Tests') {
            steps {
                script {
                    docker.build(env.TEST_IMG, 'tests')
                }
                // The test container joins the app's network and reaches it by container name.
                // Its CMD runs pytest and writes the JUnit XML report to /reports/report.xml.
                sh '''
                    rm -rf reports/selenium && mkdir -p reports/selenium
                    docker run --rm --network $NET -u $(id -u):$(id -g) -e HOME=/tmp \
                        -e APP_URL=http://$APP_NAME:5000 \
                        -v $WORKSPACE/reports/selenium:/reports $TEST_IMG
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/selenium/report.xml'
                    archiveArtifacts artifacts: 'reports/selenium/report.xml', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            emailext(
                to: "${env.NOTIFY_EMAIL}",
                subject: "Jenkins ${env.JOB_NAME} #${env.BUILD_NUMBER}: ${currentBuild.currentResult}",
                body: """<h3>CI/CD pipeline finished</h3>
<p><b>Job:</b> ${env.JOB_NAME}<br>
<b>Build number:</b> ${env.BUILD_NUMBER}<br>
<b>Status:</b> ${currentBuild.currentResult}<br>
<b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
<p>The Selenium test report (report.xml, JUnit XML) is attached.</p>""",
                mimeType: 'text/html',
                attachmentsPattern: 'reports/selenium/report.xml'
            )
        }
    }
}

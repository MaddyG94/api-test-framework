pipeline {
    // Runs directly on the Jenkins machine (no Docker). Needs python3 (3.10+) installed.
    agent any

    parameters {
        choice(name: 'ENV', choices: ['dev', 'qa', 'stage'], description: 'Target environment')
        string(name: 'MARKER', defaultValue: 'smoke', description: 'Pytest marker expression, e.g. "smoke", "regression and not slow"')
        string(name: 'DATASET', defaultValue: 'default', description: 'Folder under data/')
        string(name: 'WORKERS', defaultValue: 'auto', description: 'Parallel workers (auto = one per CPU)')
    }

    environment {
        TEST_ENV = "${params.ENV}"
        MARKER   = "${params.MARKER}"
        DATASET  = "${params.DATASET}"
        WORKERS  = "${params.WORKERS}"
        PATH     = "/opt/homebrew/bin:/usr/local/bin:${env.PATH}"   // makes Homebrew tools visible on macOS
        // API_KEY = credentials('reqres-api-key')                  // optional, see step 5
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    triggers {
        cron('H 2 * * *')            // nightly run
        // pollSCM('H/5 * * * *')    // uncomment to build when new commits appear
    }

    stages {
        stage('Set up Python') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    python -m pip install --upgrade pip
                    python -m pip install -r requirements.txt
                '''
            }
        }
        stage('Run API tests') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python -m pytest -m "$MARKER" -n "$WORKERS" --reruns 1 --reruns-delay 2
                '''
            }
        }
    }

    post {
        always {
            sh 'for f in reports/logs/*.log; do echo "===== $f ====="; tail -n 300 "$f"; done || true'
            junit allowEmptyResults: true, testResults: 'reports/junit.xml'
            allure([
                includeProperties: false,
                jdk: '',
                properties: [],
                reportBuildPolicy: 'ALWAYS',
                results: [[path: 'reports/allure-results']]
            ])
            publishHTML(target: [
                reportDir: 'reports',
                reportFiles: 'report.html',
                reportName: 'API Test Report',
                keepAll: true,
                allowMissing: true,
                alwaysLinkToLastBuild: true
            ])
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
    }
}
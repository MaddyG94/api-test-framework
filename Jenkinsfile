pipeline {
    // Builds the Dockerfile and runs every stage inside it.
    // On a cloud agent (EC2 / ECS / Kubernetes / Azure VM) this runs the same way as locally.
    agent {
        dockerfile {
            filename 'Dockerfile'
            args '-e HOME=/tmp'
        }
    }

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
        // Store secrets in Jenkins Credentials, then uncomment:
        // API_KEY = credentials('reqres-api-key')   // optional ReqRes x-api-key (avoids the per-IP daily limit)
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    triggers {
        cron('H 2 * * *')          // nightly run
        // pollSCM('H/5 * * * *')  // or use a Git webhook instead
    }

    stages {
        stage('Run API tests') {
            steps {
                sh 'pytest -m "$MARKER" -n "$WORKERS" --reruns 1 --reruns-delay 2'
            }
        }
    }

    post {
        always {
            // pytest-xdist workers don't stream live logs, so print them here (last 300 lines per file)
            sh 'for f in reports/logs/*.log; do echo "===== $f ====="; tail -n 300 "$f"; done || true'
            junit allowEmptyResults: true, testResults: 'reports/junit.xml'
            // Allure report (needs the "Allure Jenkins Plugin" + an Allure Commandline tool in Global Tool Configuration)
            allure([
                includeProperties: false,
                jdk: '',
                properties: [],
                reportBuildPolicy: 'ALWAYS',
                results: [[path: 'reports/allure-results']]
            ])
            // Needs the "HTML Publisher" plugin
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
        // failure { slackSend(color: 'danger', message: "API tests failed: ${env.BUILD_URL}") }
    }
}

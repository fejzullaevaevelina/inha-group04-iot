pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }
        stage('Syntax Check') {
            steps {
                sh 'python3 -m py_compile app/*.py tests/*.py'
            }
        }
        stage('Pytest') {
            steps {
                sh 'python3 -m pytest -v'
            }
        }
        stage('Docker Build') {
            steps {
                sh 'docker build -t group04-iot:latest .'
            }
        }
        stage('Deploy & Health Check') {
            steps {
                sh '''
                  docker rm -f group04-iot || true
                  docker run -d --name group04-iot -p 5000:5000 group04-iot:latest
                  sleep 3
                  curl -f http://127.0.0.1:5000/health
                '''
            }
        }
    }
}

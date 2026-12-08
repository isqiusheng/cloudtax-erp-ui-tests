def runUiContainer(String tag, String markerExpr, boolean allowEmpty = false) {
    withEnv([
        "STAGE_TAG=${tag}",
        "MARKER_EXPR=${markerExpr}",
        "ALLOW_EMPTY=${allowEmpty ? '1' : '0'}"
    ]) {
        sh '''
          TEST_CONTAINER="erp-ui-${STAGE_TAG}-${BUILD_NUMBER}"
          TARGET_TRACE="${TRACE_MODE:-retain-on-failure}"
          docker rm -f "${TEST_CONTAINER}" 2>/dev/null || true

          TEST_EXIT=0
          docker run --name "${TEST_CONTAINER}" \
            --network "${UI_NET}" \
            --shm-size=1g \
            -e BASE_URL="http://erp-app:5000" \
            -e API_USER_PHONE \
            -e API_USER_PWD \
            "${UI_IMAGE}" \
            python3 -m pytest --env=test --trace-mode="${TARGET_TRACE}" -m "${MARKER_EXPR}" --alluredir=/app/report/allure-raw || TEST_EXIT=$?

          docker cp "${TEST_CONTAINER}:/app/report/allure-raw/." ./report/allure-raw/ || true
          docker cp "${TEST_CONTAINER}:/app/report/traces/." ./report/traces/ 2>/dev/null || true
          docker rm -f "${TEST_CONTAINER}" || true

          if [ "${ALLOW_EMPTY}" = "1" ] && [ "${TEST_EXIT}" -eq 5 ]; then
            echo "无额外需要补跑的 UI 用例（退出码 5），视为通过"
            TEST_EXIT=0
          fi
          exit ${TEST_EXIT}
        '''
    }
}

pipeline {
    agent any

    options {
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    parameters {
        choice(name: 'MARKER', choices: ['smoke or regression', 'smoke', 'regression'], description: '执行范围：冒烟+全量(13条) / 仅冒烟(4条) / 仅回归(9条)')
        choice(name: 'TRACE_MODE', choices: ['retain-on-failure', 'on', 'off'], description: 'Playwright Trace 录像策略（失败保留 / 全录 / 关闭）')
        booleanParam(name: 'NOTIFY_ON_FAIL_ONLY', defaultValue: false, description: '仅失败时推送钉钉（默认成败都推）')
    }

    environment {
        API_USER_PHONE   = credentials('user-center-phone')
        API_USER_PWD     = credentials('user-center-password')
        DINGTALK_WEBHOOK = credentials('dingtalk-webhook')
        PYTHONIOENCODING = 'utf-8'
        UI_IMAGE         = "erp-ui-test:${BUILD_NUMBER}"
        APP_CONTAINER    = "erp-ui-target-${BUILD_NUMBER}"
        UI_NET           = "erp-ui-net-${BUILD_NUMBER}"
    }

    triggers {
        cron('H 3 * * *')
    }

    stages {
        stage('构建 UI 测试镜像') {
            steps {
                sh '''
                  if ! docker image inspect cloudtax-erp:latest >/dev/null 2>&1; then
                    echo "未找到 cloudtax-erp:latest 镜像，请先运行一次 cloudtax-erp-deploy！"
                    exit 1
                  fi
                  rm -rf report && mkdir -p report/allure-raw report/traces
                  docker build -t "${UI_IMAGE}" -t erp-ui-test:latest .
                '''
            }
        }

        stage('启动独立临时 ERP 环境') {
            steps {
                sh '''
                  docker rm -f "${APP_CONTAINER}" 2>/dev/null || true
                  docker network rm "${UI_NET}" 2>/dev/null || true
                  docker network create "${UI_NET}"

                  docker run -d \
                    --name "${APP_CONTAINER}" \
                    --network "${UI_NET}" \
                    --network-alias erp-app \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    cloudtax-erp:latest

                  READY=0
                  for i in $(seq 1 15); do
                    if docker exec "${APP_CONTAINER}" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)" >/dev/null 2>&1; then
                      READY=1
                      break
                    fi
                    sleep 1
                  done
                  if [ "${READY}" -ne 1 ]; then
                    echo "临时 ERP 容器启动超时！"
                    docker logs "${APP_CONTAINER}" || true
                    exit 1
                  fi
                  echo "独立临时 ERP 容器就绪（不影响 5001 长驻环境）！"
                '''
            }
        }

        stage('UI 冒烟测试') {
            when {
                expression { (params.MARKER ?: 'smoke or regression') != 'regression' }
            }
            steps {
                script {
                    runUiContainer('smoke', 'smoke', false)
                }
            }
        }

        stage('UI 全量回归') {
            when {
                expression { (params.MARKER ?: 'smoke or regression') != 'smoke' }
            }
            steps {
                script {
                    def target = params.MARKER ?: 'smoke or regression'
                    def expr = (target == 'smoke or regression') ? 'regression and not smoke' : target
                    runUiContainer('reg', expr, true)
                }
            }
        }
    }

    post {
        always {
            allure([
                includeProperties: false,
                reportBuildPolicy: 'ALWAYS',
                results: [[path: 'report/allure-raw']]
            ])
            archiveArtifacts artifacts: 'report/**', allowEmptyArchive: true

            script {
                def result = currentBuild.currentResult ?: 'UNKNOWN'
                def shouldNotify = !(params.NOTIFY_ON_FAIL_ONLY == true && result == 'SUCCESS')
                if (shouldNotify) {
                    withEnv([
                        "BUILD_RESULT=${result}",
                        "BUILD_DURATION=${currentBuild.durationString.replace(' and counting', '')}"
                    ]) {
                        sh '''
                          if [ -d report/allure-raw ] && docker image inspect "${UI_IMAGE}" >/dev/null 2>&1; then
                            tar -cf - -C report/allure-raw . | docker run --rm -i \
                              -e DINGTALK_WEBHOOK \
                              -e JOB_NAME \
                              -e BUILD_NUMBER \
                              -e BUILD_URL \
                              -e BUILD_RESULT \
                              -e BUILD_DURATION \
                              -e TARGET_MARKER="${MARKER:-smoke or regression}" \
                              "${UI_IMAGE}" \
                              python3 scripts/notify_dingtalk.py || true
                          fi
                        '''
                    }
                }
            }

            sh '''
              docker rm -f "${APP_CONTAINER}" 2>/dev/null || true
              docker network rm "${UI_NET}" 2>/dev/null || true
              docker rmi -f "${UI_IMAGE}" 2>/dev/null || true
            '''
            echo "本次 UI 测试构建：${currentBuild.currentResult}，耗时 ${currentBuild.durationString}"
        }
        success {
            echo '全部 UI 自动化用例通过！'
        }
        failure {
            echo "存在失败 UI 用例，请查看 Allure 截图与归档 trace.zip：${env.BUILD_URL}allure"
        }
    }
}

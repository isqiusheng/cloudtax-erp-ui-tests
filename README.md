# CloudTax ERP UI 自动化测试框架（Playwright）

基于 **Python + Playwright + Pytest + POM + Allure + Docker + Jenkins** 构建的独立 Web UI 自动化测试项目，针对 [`cloudtax-erp`](https://github.com/isqiusheng/cloudtax-erp) 财税 ERP 工作台核心交互链路进行端到端回归验证。

## 核心特性

- **POM 6 层分层**：`config/`、`common/`、`pages/`、`data/`、`tests/`、`scripts/` 完全解耦，全量使用稳定的 `data-testid` 定位。
- **独立临时被测环境**：每次 CI 构建自动拉起专属 `cloudtax-erp:latest` 容器与隔离网络，跑完销毁，不污染 `5001` 长驻环境，支持重复执行「提交申报」等终态用例。
- **API 预登录复用 + 独立 Context**：业务用例通过 `API 登录 + add_init_script` 注入 `localStorage` 跳过重复登录；每条用例独占 `BrowserContext` 互不串态。
- **失败自动取证**：失败瞬间自动挂载 **全页中文 PNG 截图**、页面 URL、浏览器 `console.error / pageerror` 日志，并归档 **Playwright `trace.zip`**（支持 `playwright show-trace trace.zip` 逐帧回放）。
- **Docker 无头优化**：官方多架构 `arm64/amd64` 镜像 + `fonts-wqy-zenhei` 中文字体 + `--shm-size=1g` 防 Chromium 崩溃。

## 目录结构

```text
cloudtax-erp-ui-tests/
├── config/env.yaml            多环境与视口配置
├── common/data_loader.py      YAML 加载器
├── pages/                     POM 页面对象（Base/Layout/Dashboard/Voucher/Invoice/Tax）
├── data/ui_cases.yaml         异常登录数据驱动用例
├── tests/
│   ├── conftest.py            Browser 复用、API 预登录、失败自动截图与 Trace Hook
│   ├── test_login_nav.py      登录/保活/退出、异常登录 DDT、密码显隐、账套切换（6 条）
│   ├── test_voucher_ui.py     未登录拦截、借贷不平、动态增行审批流、批量审核筛选（4 条）
│   └── test_invoice_tax_ui.py 价税预览生凭证、进项认证扣税+红冲、增值税申报（3 条）
├── scripts/notify_dingtalk.py Allure 解析 + 钉钉 Markdown 战报（成败双推）
├── Dockerfile                 mcr.microsoft.com/playwright/python:v1.50.0-noble + 中文字体
└── Jenkinsfile                临时 ERP 环境 + --shm-size=1g + Allure + 钉钉 + 清理
```

## 本地有头调试

```bash
pip install -r requirements.txt
playwright install chromium
pytest --env=local --headed --slowmo 300 -m smoke
```

## 回放失败 Trace 录像

```bash
playwright show-trace report/traces/<用例名>.zip
```

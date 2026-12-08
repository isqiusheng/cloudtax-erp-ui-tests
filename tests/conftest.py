import json
import os
from pathlib import Path
import re
import uuid
import allure
from playwright.sync_api import sync_playwright
import pytest
import requests
from common.data_loader import load_yaml

TRACE_DIR = Path(__file__).resolve().parent.parent / "report" / "traces"


def pytest_addoption(parser):
    parser.addoption("--env", action="store", default=os.getenv("TEST_ENV", "test"), help="环境：local / test / shared")
    parser.addoption("--headed", action="store_true", default=False, help="开启有头浏览器用于本地调试")
    parser.addoption("--slowmo", action="store", type=int, default=0, help="操作放慢毫秒数（本地调试用）")
    parser.addoption(
        "--trace-mode",
        action="store",
        default=os.getenv("TRACE_MODE", "retain-on-failure"),
        choices=["off", "on", "retain-on-failure"],
        help="Playwright Trace 录制策略",
    )


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


@pytest.fixture(scope="session")
def env_config(request):
    env_name = request.config.getoption("--env")
    all_envs = load_yaml("config/env.yaml")
    if env_name not in all_envs:
        raise ValueError(f"未知环境 '{env_name}'，可选：{list(all_envs.keys())}")
    cfg = dict(all_envs[env_name])
    cfg["env"] = env_name
    override = os.getenv("BASE_URL", "").strip()
    if override:
        cfg["base_url"] = override
    return cfg


@pytest.fixture(scope="session")
def base_url(env_config):
    return env_config["base_url"].rstrip("/")


@pytest.fixture(scope="session")
def user_creds():
    return {
        "phone": os.getenv("API_USER_PHONE", "13800138000"),
        "password": os.getenv("API_USER_PWD", "test123456"),
    }


@pytest.fixture(scope="session")
def api_token(base_url, user_creds):
    resp = requests.post(f"{base_url}/api/login", json=user_creds, timeout=8)
    assert resp.status_code == 200, f"API 预登录失败：{resp.status_code} {resp.text}"
    return resp.json()["token"]


@pytest.fixture(scope="session")
def browser(request):
    headed = request.config.getoption("--headed")
    slowmo = request.config.getoption("--slowmo")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not headed, slow_mo=slowmo)
        yield b
        b.close()


def _yield_managed_page(browser, request, env_config, init_script: str = ""):
    trace_mode = request.config.getoption("--trace-mode")
    context = browser.new_context(
        viewport={
            "width": env_config["viewport_width"],
            "height": env_config["viewport_height"],
        },
        locale="zh-CN",
    )
    context.set_default_timeout(env_config["timeout_ms"])
    if init_script:
        context.add_init_script(init_script)

    tracing_enabled = trace_mode in ("on", "retain-on-failure")
    if tracing_enabled:
        context.tracing.start(screenshots=True, snapshots=True, sources=False)

    page = context.new_page()
    console_errors = []
    page_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    yield page

    rep_call = getattr(request.node, "rep_call", None)
    failed = bool(rep_call and rep_call.failed)

    if failed:
        try:
            allure.attach(
                page.screenshot(full_page=True),
                name="失败现场全页截图",
                attachment_type=allure.attachment_type.PNG,
            )
            allure.attach(page.url, name="失败时页面 URL", attachment_type=allure.attachment_type.TEXT)
            err_lines = [f"[console.error] {e}" for e in console_errors] + [f"[pageerror] {e}" for e in page_errors]
            if err_lines:
                allure.attach("\n".join(err_lines), name="浏览器控制台错误", attachment_type=allure.attachment_type.TEXT)
        except Exception:
            pass

    if tracing_enabled:
        if trace_mode == "on" or (trace_mode == "retain-on-failure" and failed):
            TRACE_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^a-zA-Z0-9_.-]+", "_", request.node.name)
            trace_path = TRACE_DIR / f"{safe_name}.zip"
            context.tracing.stop(path=str(trace_path))
        else:
            context.tracing.stop()

    context.close()


@pytest.fixture
def anon_page(browser, request, env_config):
    yield from _yield_managed_page(browser, request, env_config)


@pytest.fixture
def auth_page(browser, request, env_config, api_token, user_creds):
    script = (
        f"window.localStorage.setItem('erp_token', {json.dumps(api_token)});"
        f"window.localStorage.setItem('erp_phone', {json.dumps(user_creds['phone'])});"
    )
    yield from _yield_managed_page(browser, request, env_config, init_script=script)


@pytest.fixture
def uid():
    return uuid.uuid4().hex[:6]

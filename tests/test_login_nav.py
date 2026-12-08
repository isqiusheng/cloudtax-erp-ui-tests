import allure
from playwright.sync_api import expect
import pytest
from common.data_loader import load_yaml
from pages.layout_page import LayoutPage

INVALID_LOGIN_CASES = load_yaml("data/ui_cases.yaml")["invalid_login_cases"]


@allure.feature("登录与工作台导航")
@allure.title("访客首页 → 正常登录 → 刷新保活 → 退出登录")
@pytest.mark.smoke
def test_login_reload_and_logout(anon_page, base_url, user_creds):
    layout = LayoutPage(anon_page, base_url)
    with allure.step("1. 访客态打开首页"):
        layout.open("/")
        expect(layout.tid("user-status")).to_have_text("访客（只读）")

    with allure.step("2. 弹窗登录成功"):
        layout.login_success(user_creds["phone"], user_creds["password"])
        layout.expect_toast("登录成功")

    with allure.step("3. 刷新页面保持登录态"):
        anon_page.reload(wait_until="networkidle")
        expect(layout.tid("user-status")).to_contain_text(user_creds["phone"])
        layout.attach_screenshot("登录后财务总览")

    with allure.step("4. 退出登录恢复访客态"):
        layout.logout()
        layout.expect_toast("已退出登录")


@allure.feature("登录与工作台导航")
@pytest.mark.regression
@pytest.mark.parametrize("case", INVALID_LOGIN_CASES, ids=[c["id"] for c in INVALID_LOGIN_CASES])
def test_login_invalid_ddt(anon_page, base_url, case):
    allure.dynamic.title(case["title"])
    layout = LayoutPage(anon_page, base_url)
    layout.open("/")
    layout.open_login_modal()
    layout.submit_login(case["phone"], case["password"])
    err = layout.tid("login-error")
    expect(err).to_be_visible()
    expect(err).to_contain_text(case["expected_msg"])


@allure.feature("登录与工作台导航")
@allure.title("登录弹窗密码显示/隐藏切换")
@pytest.mark.regression
def test_password_visibility_toggle(anon_page, base_url):
    layout = LayoutPage(anon_page, base_url)
    layout.open("/")
    layout.open_login_modal()
    pwd = layout.tid("input-password")
    toggle = layout.tid("btn-toggle-pwd")
    expect(pwd).to_have_attribute("type", "password")
    toggle.click()
    expect(pwd).to_have_attribute("type", "text")
    expect(toggle).to_have_text("隐藏")
    toggle.click()
    expect(pwd).to_have_attribute("type", "password")


@allure.feature("登录与工作台导航")
@allure.title("切换核算账套：一般纳税人 ↔ 小规模纳税人 KPI 实时联动")
@pytest.mark.smoke
def test_switch_company_updates_kpi(anon_page, base_url):
    layout = LayoutPage(anon_page, base_url)
    layout.open("/")
    expect(layout.tid("tax-type-tag")).to_have_text("一般纳税人")

    layout.switch_company("c2")
    expect(layout.tid("tax-type-tag")).to_have_text("小规模纳税人")
    expect(layout.tid("kpi-revenue")).to_have_text("50,000.00")
    expect(layout.tid("kpi-output-tax")).to_have_text("500.00")

    layout.switch_company("c1")
    expect(layout.tid("tax-type-tag")).to_have_text("一般纳税人")

import allure
from playwright.sync_api import expect
import pytest
from pages.layout_page import LayoutPage
from pages.voucher_page import VoucherPage


@allure.feature("记账凭证 UI")
@allure.title("未登录点击新增凭证自动拦截并弹出登录框")
@pytest.mark.regression
def test_unauthenticated_add_voucher_prompts_login(anon_page, base_url):
    layout = LayoutPage(anon_page, base_url)
    vp = VoucherPage(anon_page, base_url)
    layout.open("/")
    layout.nav_to("vouchers")
    vp.click_add()
    layout.expect_toast("请先登录")
    expect(layout.tid("login-modal")).to_be_visible()


@allure.feature("记账凭证 UI")
@allure.title("借贷不平衡实时提示差额且禁止保存")
@pytest.mark.regression
def test_unbalanced_voucher_shows_diff_and_blocks_save(auth_page, base_url, uid):
    layout = LayoutPage(auth_page, base_url)
    vp = VoucherPage(auth_page, base_url)
    layout.open("/")
    layout.nav_to("vouchers")
    vp.open_add_modal()
    vp.fill_voucher(
        summary=f"UI借贷不平-{uid}",
        entries=[
            {"subject": "6602 管理费用", "debit": "1000.00"},
            {"subject": "1002 银行存款", "credit": "999.99"},
        ],
    )
    expect(vp.tid("voucher-balance-status")).to_contain_text("借贷不平")
    expect(vp.tid("voucher-balance-status")).to_contain_text("0.01")
    vp.save()
    expect(vp.tid("voucher-error")).to_be_visible()
    expect(vp.tid("voucher-error")).to_contain_text("借贷不平衡")


@allure.feature("记账凭证 UI")
@allure.title("动态增行新增凭证 → 审核 → 反审核 → 再次审核 → 过账")
@pytest.mark.smoke
def test_voucher_add_row_and_approval_flow(auth_page, base_url, uid):
    summary = f"UI三行分录-{uid}"
    layout = LayoutPage(auth_page, base_url)
    vp = VoucherPage(auth_page, base_url)
    layout.open("/")
    layout.nav_to("vouchers")
    layout.switch_period("2026-11")

    with allure.step("1. 动态新增第 3 行分录并保存平衡凭证"):
        vp.create_balanced(
            summary=summary,
            entries=[
                {"summary": "技术服务费", "subject": "6602 管理费用", "debit": "1000.00"},
                {"summary": "进项税6%", "subject": "222101 应交税费-应交增值税(进项税额)", "debit": "60.00"},
                {"summary": "银行付款", "subject": "1002 银行存款", "credit": "1060.00"},
            ],
        )

    row = vp.row_by_text(summary)
    with allure.step("2. 审核 → 反审核 → 审核 → 过账"):
        vp.audit_row(row)
        vp.unaudit_row(row)
        vp.audit_row(row)
        vp.post_row(row)
        vp.attach_screenshot("凭证过账完成")


@allure.feature("记账凭证 UI")
@allure.title("复选框批量审核草稿凭证 + 关键词与状态筛选重置")
@pytest.mark.regression
def test_voucher_batch_audit_and_filter(auth_page, base_url, uid):
    s1 = f"UI批量A-{uid}"
    s2 = f"UI批量B-{uid}"
    layout = LayoutPage(auth_page, base_url)
    vp = VoucherPage(auth_page, base_url)
    layout.open("/")
    layout.nav_to("vouchers")
    layout.switch_period("2026-11")

    for s in (s1, s2):
        vp.create_balanced(
            summary=s,
            entries=[
                {"subject": "6602 管理费用", "debit": "200.00"},
                {"subject": "1002 银行存款", "credit": "200.00"},
            ],
        )

    vp.check_row(vp.row_by_text(s1))
    vp.check_row(vp.row_by_text(s2))
    vp.batch_audit()
    expect(vp.status_of(vp.row_by_text(s1))).to_have_text("已审核")
    expect(vp.status_of(vp.row_by_text(s2))).to_have_text("已审核")

    vp.filter_by(keyword=s1, status="已审核")
    expect(vp.row_by_text(s1)).to_be_visible()
    expect(vp.row_by_text(s2)).to_have_count(0)

    vp.filter_by(keyword=s1, status="草稿")
    expect(vp.tid("voucher-empty")).to_be_visible()

    vp.reset_filter()
    expect(vp.row_by_text(s1)).to_be_visible()
    expect(vp.row_by_text(s2)).to_be_visible()

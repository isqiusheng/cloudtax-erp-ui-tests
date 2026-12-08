from decimal import Decimal
import allure
from playwright.sync_api import expect
import pytest
from pages.dashboard_page import DashboardPage
from pages.invoice_page import InvoicePage
from pages.layout_page import LayoutPage
from pages.tax_page import TaxPage
from pages.voucher_page import VoucherPage


@allure.feature("发票与税务 UI")
@allure.title("录入数电票实时价税预览 + 一键生成凭证并跨页校验")
@pytest.mark.regression
def test_invoice_preview_and_generate_voucher(auth_page, base_url, uid):
    party = f"UI销项客户-{uid}"
    layout = LayoutPage(auth_page, base_url)
    ip = InvoicePage(auth_page, base_url)
    vp = VoucherPage(auth_page, base_url)
    layout.open("/")
    layout.switch_period("2026-11")
    layout.nav_to("invoices")

    with allure.step("1. 录入 10000(13%) 并校验实时价税预览"):
        ip.open_add_modal()
        ip.fill_invoice("output", party, "10000", "0.13")
        expect(ip.tid("preview-inv-tax")).to_have_text("1,300.00")
        expect(ip.tid("preview-inv-total")).to_have_text("11,300.00")
        ip.save()

    with allure.step("2. 一键生成记账凭证"):
        row = ip.row_by_party(party)
        expect(row).to_be_visible()
        voucher_no = ip.generate_voucher_for(row)

    with allure.step("3. 跳转记账凭证页确认关联凭证已落地"):
        layout.nav_to("vouchers")
        vrow = vp.row_by_text(party)
        expect(vrow).to_be_visible()
        expect(vrow).to_contain_text(voucher_no)
        expect(vrow).to_contain_text("11,300.00")


@allure.feature("发票与税务 UI")
@allure.title("进项专票认证扣减当期增值税 + 红冲二次确认恢复税额")
@pytest.mark.smoke
def test_input_certify_and_red_flush_linkage(auth_page, base_url, uid):
    party = f"UI进项供应商-{uid}"
    layout = LayoutPage(auth_page, base_url)
    dp = DashboardPage(auth_page, base_url)
    ip = InvoicePage(auth_page, base_url)
    tp = TaxPage(auth_page, base_url)

    layout.open("/")
    expect(dp.tid("kpi-vat-payable")).not_to_have_text("0.00")
    before_vat = dp.vat_payable()

    with allure.step("1. 录入待认证进项专票 10000(13%, 税1300) 并勾选认证"):
        layout.nav_to("invoices")
        ip.open_add_modal()
        ip.fill_invoice("input", party, "10000", "0.13")
        ip.save()
        row = ip.row_by_party(party)
        expect(ip.status_of(row)).to_have_text("待认证")
        ip.certify_row(row)

    with allure.step("2. 验证总览与申报表应纳增值税均减少 1300.00"):
        layout.nav_to("dashboard")
        expected_after = before_vat - Decimal("1300.00")
        expect(dp.tid("kpi-vat-payable")).to_have_text(f"{expected_after:,.2f}")
        layout.nav_to("tax")
        expect(tp.tid("tax-row-vat")).to_have_text(f"{expected_after:,.2f}")
        tp.attach_screenshot("进项认证后税表扣减")

    with allure.step("3. 红冲该进项发票并确认税额恢复"):
        layout.nav_to("invoices")
        ip.red_flush_row(ip.row_by_party(party))
        layout.nav_to("dashboard")
        expect(dp.tid("kpi-vat-payable")).to_have_text(f"{before_vat:,.2f}")


@allure.feature("发票与税务 UI")
@allure.title("增值税申报提交 → 展示电子回执号且按钮置灰防重")
@pytest.mark.regression
def test_tax_declare_flow(auth_page, base_url):
    layout = LayoutPage(auth_page, base_url)
    tp = TaxPage(auth_page, base_url)
    layout.open("/")
    layout.switch_company("c2")
    layout.switch_period("2026-11")
    layout.nav_to("tax")

    expect(tp.tid("tax-declare-status")).to_have_text("未申报")
    tp.submit_declaration()
    expect(tp.tid("tax-receipt-bar")).to_contain_text("VAT-202611-C2-001")
    tp.attach_screenshot("增值税申报回执")

from decimal import Decimal
from playwright.sync_api import expect
from pages.base_page import BasePage, parse_money


class TaxPage(BasePage):
    def vat_payable(self) -> Decimal:
        return parse_money(self.tid("tax-row-vat").inner_text())

    def submit_declaration(self):
        self.tid("btn-declare-tax").click()
        self.confirm_dialog("确认提交")
        expect(self.tid("tax-declare-status")).to_have_text("已申报")
        expect(self.tid("btn-declare-tax")).to_be_disabled()
        expect(self.tid("tax-receipt-bar")).to_be_visible()

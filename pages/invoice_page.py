from playwright.sync_api import Locator, expect
from pages.base_page import BasePage


class InvoicePage(BasePage):
    def open_add_modal(self):
        self.tid("btn-add-invoice").click()
        expect(self.tid("invoice-modal")).to_be_visible()

    def fill_invoice(self, direction: str, counterparty: str, amount: str, rate: str, inv_type: str = "数电专票"):
        self.tid("select-inv-direction").select_option(direction)
        self.tid("select-inv-type").select_option(inv_type)
        self.tid("input-inv-party").fill(counterparty)
        self.tid("input-inv-amount").fill(str(amount))
        self.tid("select-inv-rate").select_option(str(rate))

    def save(self):
        self.tid("btn-save-invoice").click()
        expect(self.tid("invoice-modal")).to_be_hidden()

    def row_by_party(self, counterparty: str) -> Locator:
        return self.page.locator("tr[data-testid^='invoice-row-']", has_text=counterparty)

    def status_of(self, row: Locator) -> Locator:
        return row.locator("td[data-testid^='invoice-status-']")

    def voucher_cell_of(self, row: Locator) -> Locator:
        return row.locator("td[data-testid^='invoice-voucher-']")

    def certify_row(self, row: Locator):
        row.locator("button[data-testid^='btn-certify-']").click()
        expect(self.status_of(row)).to_have_text("已认证")

    def generate_voucher_for(self, row: Locator) -> str:
        row.locator("button[data-testid^='btn-gen-voucher-']").click()
        expect(self.voucher_cell_of(row)).to_contain_text("记-")
        return self.voucher_cell_of(row).inner_text().strip()

    def red_flush_row(self, row: Locator):
        row.locator("button[data-testid^='btn-red-']").click()
        self.confirm_dialog("确定要红冲发票")
        expect(self.status_of(row)).to_have_text("已红冲")

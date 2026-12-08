from playwright.sync_api import Locator, expect
from pages.base_page import BasePage


class VoucherPage(BasePage):
    def click_add(self):
        self.tid("btn-add-voucher").click()

    def open_add_modal(self):
        self.click_add()
        expect(self.tid("voucher-modal")).to_be_visible()

    def fill_voucher(self, summary: str, entries: list, vtype: str = "记"):
        self.tid("select-voucher-type").select_option(vtype)
        self.tid("input-voucher-summary").fill(summary)
        for idx in range(2, len(entries)):
            self.tid("btn-add-entry-row").click()
            expect(self.tid(f"entry-subject-{idx}")).to_be_visible()
        for idx, row in enumerate(entries):
            if row.get("summary"):
                self.tid(f"entry-summary-{idx}").fill(str(row["summary"]))
            self.tid(f"entry-subject-{idx}").select_option(row["subject"])
            if row.get("debit"):
                self.tid(f"entry-debit-{idx}").fill(str(row["debit"]))
            if row.get("credit"):
                self.tid(f"entry-credit-{idx}").fill(str(row["credit"]))

    def save(self):
        self.tid("btn-save-voucher").click()

    def create_balanced(self, summary: str, entries: list, vtype: str = "记"):
        self.open_add_modal()
        self.fill_voucher(summary, entries, vtype=vtype)
        expect(self.tid("voucher-balance-status")).to_have_text("借贷平衡")
        self.save()
        expect(self.tid("voucher-modal")).to_be_hidden()
        expect(self.row_by_text(summary)).to_be_visible()

    def row_by_text(self, keyword: str) -> Locator:
        return self.page.locator("tr[data-testid^='voucher-row-']", has_text=keyword)

    def status_of(self, row: Locator) -> Locator:
        return row.locator("td[data-testid^='voucher-status-']")

    def audit_row(self, row: Locator):
        row.locator("button[data-testid^='btn-audit-']").click()
        expect(self.status_of(row)).to_have_text("已审核")

    def unaudit_row(self, row: Locator):
        row.locator("button[data-testid^='btn-unaudit-']").click()
        expect(self.status_of(row)).to_have_text("草稿")

    def post_row(self, row: Locator):
        row.locator("button[data-testid^='btn-post-']").click()
        expect(self.status_of(row)).to_have_text("已过账")

    def check_row(self, row: Locator):
        row.locator("input.voucher-chk").check()

    def batch_audit(self):
        self.tid("btn-batch-audit").click()
        self.expect_toast("批量审核完成")

    def filter_by(self, keyword: str = "", status: str = "all"):
        self.tid("input-voucher-search").fill(keyword)
        self.tid("select-voucher-status").select_option(status)

    def reset_filter(self):
        self.tid("btn-voucher-reset").click()

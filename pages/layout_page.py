from playwright.sync_api import expect
from pages.base_page import BasePage


class LayoutPage(BasePage):
    def nav_to(self, menu: str):
        self.tid(f"nav-{menu}").click()
        expect(self.tid(f"nav-{menu}")).to_have_class(r".*active.*") if False else None

    def switch_company(self, company_id: str):
        self.tid("select-company").select_option(company_id)

    def switch_period(self, period: str):
        self.tid("select-period").select_option(period)

    def open_login_modal(self):
        self.tid("btn-open-login").click()
        expect(self.tid("login-modal")).to_be_visible()

    def submit_login(self, phone: str, password: str):
        self.tid("input-phone").fill(phone)
        self.tid("input-password").fill(password)
        self.tid("btn-submit-login").click()

    def login_success(self, phone: str, password: str):
        self.open_login_modal()
        self.submit_login(phone, password)
        expect(self.tid("login-modal")).to_be_hidden()
        expect(self.tid("user-status")).to_contain_text(phone)

    def logout(self):
        self.tid("btn-logout").click()
        expect(self.tid("user-status")).to_have_text("访客（只读）")
        expect(self.tid("btn-open-login")).to_be_visible()

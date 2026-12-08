from decimal import Decimal
import logging
import re
import allure
from playwright.sync_api import Locator, Page, expect

logger = logging.getLogger(__name__)


def parse_money(text: str) -> Decimal:
    cleaned = re.sub(r"[^0-9.-]", "", text or "")
    return Decimal(cleaned or "0").quantize(Decimal("0.01"))


class BasePage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url.rstrip("/")

    def tid(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)

    def open(self, path: str = "/"):
        url = f"{self.base_url}{path}"
        logger.info("打开页面：%s", url)
        self.page.goto(url, wait_until="networkidle")

    def expect_toast(self, text: str):
        toast = self.tid("toast")
        expect(toast).to_be_visible()
        expect(toast).to_contain_text(text)

    def confirm_dialog(self, expect_keyword: str = ""):
        modal = self.tid("confirm-modal")
        expect(modal).to_be_visible()
        if expect_keyword:
            expect(self.tid("confirm-text")).to_contain_text(expect_keyword)
        self.tid("btn-confirm-ok").click()
        expect(modal).to_be_hidden()

    def attach_screenshot(self, name: str):
        png = self.page.screenshot(full_page=True)
        allure.attach(png, name=name, attachment_type=allure.attachment_type.PNG)

from decimal import Decimal
from pages.base_page import BasePage, parse_money


class DashboardPage(BasePage):
    def revenue(self) -> Decimal:
        return parse_money(self.tid("kpi-revenue").inner_text())

    def output_tax(self) -> Decimal:
        return parse_money(self.tid("kpi-output-tax").inner_text())

    def input_tax(self) -> Decimal:
        return parse_money(self.tid("kpi-input-tax").inner_text())

    def vat_payable(self) -> Decimal:
        return parse_money(self.tid("kpi-vat-payable").inner_text())

"""Read the same per-SKU prices as the international storefront. No currency conversion here."""
from datetime import UTC, date, datetime
from decimal import Decimal
import re

from .catalog import BASE, FeedError, _positive

PATH = "/catalogo-ia/exportacao.json"
TERMS = "Produtos para exportação. Embalagem, frete, impostos, montagem e prazo a confirmar."
INVALID = "Valores internacionais indisponíveis ou desatualizados. Reabra a prévia antes de cotar."


class ExportPrices:
    def __init__(self, doc, currency, timestamp):
        self.code = str(currency).upper()
        if not re.fullmatch("[A-Z]{3}", self.code):
            raise ValueError("Confirme o código de três letras da moeda de exportação.")
        now = datetime.now(UTC)
        try:
            book = doc["moedas"][self.code]
            self.day = book["data"]
            self.digits = book["casas"]
            self.prices = book["precos"]
            self.refs = doc["referencia_brasil_centavos"]
            self.timestamp = doc["gerado_em"]
            age = (now - datetime.fromisoformat(self.timestamp)).total_seconds()
            valid = (doc["versao"] == 1 and self.timestamp == timestamp and -300 <= age <= 3600
                     and 0 <= (now.date() - date.fromisoformat(self.day)).days <= 7
                     and type(self.digits) is int and 0 <= self.digits <= 3
                     and isinstance(self.prices, dict) and isinstance(self.refs, dict))
        except (ValueError, KeyError, TypeError, OverflowError):
            valid = False
        if not valid:
            raise FeedError(INVALID)
        self.unit = 10 ** self.digits

    def amount(self, item):
        key = item["sku"]
        ref, price = self.refs.get(key), self.prices.get(key)
        if (type(price) is not int or not 0 < price <= 9007199254740991 or type(ref) is not int
                or not _positive(item.get("preco_brl"))
                or Decimal(str(item["preco_brl"])) * 100 != ref):
            raise FeedError(INVALID)
        return price

    def budget(self, value):
        if not _positive(value) or value > 10**12:
            raise ValueError("Informe o teto na moeda de exportação.")
        units = Decimal(str(value)) * self.unit
        if units != int(units):
            raise ValueError(f"Use até {self.digits} casas para {self.code}.")
        return int(units)

    def money(self, minor):
        return minor if self.digits == 0 else minor / self.unit

    def info(self):
        return dict(mercado="exportacao", moeda=self.code, casas=self.digits,
                    tabela=BASE + PATH, data_referencia=self.day, condicao=TERMS)

    def link(self, url):
        before, sep, after = url.partition("#")
        return before + ("&" if "?" in before else "?") + "moeda=" + self.code + sep + after

    def annotate(self, row):
        value = self.amount(row)
        row.pop("preco_brl")
        row.pop("condicao_localizada", None)
        for key in ("url", "url_localizada"):
            if str(row.get(key, "")).startswith(BASE + "/internacional/"):
                row[key] = self.link(row[key])
        row.update(preco=self.money(value), moeda=self.code, condicao=TERMS)
        return value

    def quote(self, result):
        if result["gerado_em"] != self.timestamp:
            raise FeedError(INVALID)
        total = sum(self.annotate(i) for i in result["itens"])
        result.pop("subtotal_brl")
        result.update(**self.info(), subtotal=self.money(total))
        for key in ("url_projeto", "url_previa"):
            result[key] = self.link(result[key])
        return result

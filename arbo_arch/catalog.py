"""Read-only client. Measurements in cm, prices in BRL. No hidden fallback inventory."""
import json
import math
import re
from .languages import localize, parse, seats_match
from .redondas import ONLY_CONFIRMED, publish, theoretical_diameter
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError

BASE = "https://www.arboreal.com.br"
FEEDS = {"products": "/catalogo-ia/catalogo.json", "models": "/modelos/catalogo.json"}
MAX_BYTES = 32 * 1024 * 1024


class FeedError(ValueError):
    """The data could not be used as a live offer."""


def _read(feed):
    aux = {"custom": "/catalogo-ia/sob-medida.json", "export": "/catalogo-ia/exportacao.json"}
    if feed.startswith("custom:"):
        from .languages import LEX
        code = feed.split(":", 1)[1]
        if code not in LEX or code == "pt-BR":
            raise ValueError("Idioma inválido para encomendas.")
        aux[feed] = "/catalogo-ia/colecoes/made-to-order-" + code.lower() + ".json"
    req = Request(BASE + (aux[feed] if feed in aux else FEEDS[feed]), headers={
        "Accept": "application/json",
        "User-Agent": "ArboArchConnect/0.4 (+https://github.com/lmchenrique/arbo-arch-connect)"
    })
    try:
        with urlopen(req, timeout=12) as response:
            if urlsplit(response.geturl()).netloc != urlsplit(BASE).netloc:
                raise FeedError("Destino inesperado do catálogo.")
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise FeedError("Catálogo maior do que o limite permitido.")
            return json.loads(raw)
    except (URLError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise FeedError("Catálogo indisponível. Consulte a ficha antes de cotar.") from exc


def _positive(n):
    return type(n) in (int, float) and math.isfinite(n) and n > 0


def max_width(item):
    """Use the widest documented point of an irregular piece, never the nominal width alone."""
    size, profile = item.get("medidas_cm") or {}, item.get("perfil_largura_cm") or {}
    if not isinstance(size, dict) or not isinstance(profile, dict):
        return None
    widths = (size.get("largura"), profile.get("maior"))
    return max((n for n in widths if _positive(n) and n < 1e6), default=None)


def scene_link(sku):
    if not isinstance(sku, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", sku):
        raise ValueError("Código inválido.")
    return BASE + "/3D?" + urlencode({"peca": sku})


def fit(item, room_length_cm, room_width_cm, clearance_cm):
    """Test a rectangular, centred footprint in both orientations, with an explicit gap."""
    if not all(_positive(n) for n in (room_length_cm, room_width_cm, clearance_cm)):
        raise ValueError("Forneça medidas e folgas positivas em cm.")
    if item.get("revisao_dimensional") or item.get("pendencia_medidas"):
        return {"cabe": None, "aviso": "Medidas em revisão. Consulte a fábrica antes de avaliar o encaixe."}
    size = item.get("medidas_cm") or {}
    length, width = size.get("comprimento"), max_width(item)
    warning = ("Estimativa pelo retângulo externo. Confirmar cadeiras, portas, pilares, "
               "rota de acesso e circulação com o profissional responsável.")
    if not all(_positive(n) for n in (length, width)):
        return {"cabe": None, "aviso": "Medidas incompletas. " + warning}
    candidates = []
    for angle, a, b in [(0, length, width), (90, width, length)]:
        gap_x, gap_y = (room_length_cm - a) / 2, (room_width_cm - b) / 2
        candidates.append({"rotacao_graus": angle, "folga_por_lado_cm": [gap_x, gap_y],
                           "cabe": min(gap_x, gap_y) >= clearance_cm})
    return {"cabe": any(t["cabe"] for t in candidates), "opcoes": candidates, "aviso": warning}


class Catalog:
    """One snapshot. Use a new instance before quoting. No checkout, shipping or payment."""
    def __init__(self, data, feed="products"):
        if feed not in FEEDS or not isinstance(data, dict) or data.get("versao") != 1:
            raise FeedError("Versão do catálogo não suportada.")
        if feed == "products" and data.get("moeda") != "BRL":
            raise FeedError("Moeda inesperada.")
        if not isinstance(data.get("itens"), list):
            raise FeedError("Lista de itens inválida.")
        self._care = data.get("cuidados") if feed == "products" else None
        self.feed = feed
        self.timestamp = data.get("gerado_em")
        self.items = {}
        key = "sku" if feed == "products" else "id"
        for row in data["itens"]:
            if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key].strip():
                raise FeedError("Item sem identificador.")
            index = row[key].casefold()
            if index in self.items:
                raise FeedError("Identificador duplicado.")
            self.items[index] = row

    @classmethod
    def load(cls, feed="products"):
        if feed not in FEEDS:
            raise ValueError("Catálogo desconhecido.")
        return cls(_read(feed), feed)

    def get(self, key):
        return self.items.get(key.casefold())

    def care(self, sku, idioma=None):
        """Exact finish only. Historical or unknown items need confirmation."""
        from .care import advice
        return advice(self._care, self.get(sku), idioma)

    def search(self, text="", max_brl=None, max_length_cm=None, max_width_cm=None,
               stock_only=False, limit=10, offset=0, idioma=None,
               lugares_min=None, com_bracos=False, *, accept=None):
        """accept is an optional final test per matching item, applied before total and pagination."""
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 40 or offset < 0:
            raise ValueError("Limite de 1 a 40. Deslocamento não negativo.")
        if any(x is not None and not _positive(x) for x in (max_brl, max_length_cm, max_width_cm)):
            raise ValueError("Limites de preço e dimensões devem ser positivos.")
        if self.feed == "models" and (max_brl is not None or stock_only):
            raise ValueError("Modelos não representam ofertas de estoque.")
        query = parse(text, idioma)
        if query.lugares is not None and self.feed == 'products':
            if lugares_min is None:
                lugares_min = query.lugares
            elif lugares_min != query.lugares:
                raise ValueError("Confira o número de lugares no texto e no filtro.")
            if com_bracos is True and query.bracos is False:
                raise ValueError("Confira o tipo de cadeira no texto e no filtro.")
            if query.bracos is True and com_bracos is False:
                com_bracos = True
        if type(com_bracos) is not bool or (com_bracos and lugares_min is None):
            raise ValueError("Informe lugares_min para filtrar por poltronas de jantar.")
        if lugares_min is not None and (self.feed != 'products' or type(lugares_min) is not int
                                        or not 1 <= lugares_min <= 100):
            raise ValueError("lugares_min requer catálogo de peças e um inteiro entre 1 e 100.")
        found = []
        for item in self.items.values():
            if self.feed == "products":
                state = item.get("disponibilidade")
                if state not in ("em_estoque", "sob_consulta") or (stock_only and state != "em_estoque"):
                    continue
            if lugares_min is not None and not seats_match(item, lugares_min, com_bracos):
                continue
            if (max_length_cm is not None or max_width_cm is not None) and (
                    item.get("revisao_dimensional") or item.get("pendencia_medidas")):
                continue
            measured = item.get("medidas_cm") or {}
            criteria = ((max_brl, item.get("preco_brl")), (max_length_cm, measured.get("comprimento")),
                        (max_width_cm, max_width(item)))
            if any(cap is not None and (not _positive(n) or n > cap) for cap, n in criteria):
                continue
            if query.matches(item) and (accept is None or accept(item)):
                found.append(item)
        result = {"fonte": BASE + FEEDS[self.feed], "gerado_em": self.timestamp,
                  "total": len(found),
                  "itens": [localize(publish(item), query.lang) for item in found[offset:offset + limit]]}
        if query.avisos and self.feed == "products":
            result["avisos_ficha"] = list(query.avisos)
        if query.redonda and self.feed == "products":
            result["aviso_redondas"] = ONLY_CONFIRMED
            # Based on the total, not on an empty page. Seats are only estimated for dining tables.
            if not found and lugares_min is not None and (
                    query.categories == {"MJ"} or (not query.categories and
                    (not query.terms or "mesa" in query.terms))):
                result["diametro_teorico"] = theoretical_diameter(
                    lugares_min, com_bracos, max_length_cm, max_width_cm)
        return result

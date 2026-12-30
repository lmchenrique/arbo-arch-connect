"""Links for an in-person visit. No contact details are collected or sent."""
import re
from datetime import UTC, datetime, timedelta
from typing import Literal

from .catalog import BASE, FEEDS
from .languages import locale

Destination = Literal["loja", "fabrica"]
PAGE = BASE + "/loja-conceito"
LOCATIONS = {
    "loja": ("Loja Conceito ArboREAL", "Av. Imperatriz Leopoldina, 1042, Vila Leopoldina, São Paulo, SP, Brasil",
             "Consulte a equipe sobre o horário e quais peças estarão na loja antes de se deslocar."),
    "fabrica": ("Fábrica ArboREAL", "Indaiatuba, SP, Brasil",
                "Somente mediante agendamento. Confirme o horário e o endereço de acesso com a equipe."),
}


def visit(load, destino, skus=None, idioma=None):
    if destino not in LOCATIONS:
        raise ValueError("Escolha loja ou fabrica.")
    if skus is None:
        skus = []
    if not isinstance(skus, list) or len(skus) > 10 or any(
        not isinstance(k, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", k) for k in skus
    ) or len({k.casefold() for k in skus}) != len(skus):
        raise ValueError("Use até dez códigos públicos distintos, sem informações pessoais.")
    title, place, note = LOCATIONS[destino]
    lang = locale(idioma) or "pt-BR"
    section = BASE + "/internacional/" + lang.lower() + "/"
    page = PAGE if lang == "pt-BR" else section + "visit/"
    url = page + "#" + destino
    data = {"local": title, "localizacao": place, "orientacao": note,
            "url_visita": url, "fonte": page, "idioma": lang, "itens": [], "agendada": False,
            "condicao": "A disponibilidade no catálogo não confirma exposição no local. "
                        "O visitante decide se envia a mensagem. Nenhuma reserva ou envio foi feito."}
    if not skus:
        return data
    catalog = load()
    stamp = datetime.fromisoformat(catalog.timestamp or "")
    now = datetime.now(UTC)
    if not stamp.tzinfo or not now - timedelta(hours=1) <= stamp <= now + timedelta(minutes=2):
        raise ValueError("Catálogo desatualizado. Consulte a equipe antes de planejar a visita.")
    for k in skus:
        item = catalog.get(k)
        if (not item or item["sku"] != k or item.get("disponibilidade") != "em_estoque"
                or item.get("url") != BASE + "/loja/" + k):
            raise ValueError("Confira os códigos e o estoque. Para uma visita geral, omita a lista de peças.")
        local = item["url"]
        if lang != "pt-BR":
            local = section + "p/" + k + "/"
            links = item.get("fichas_por_idioma")
            if not isinstance(links, dict) or links.get(lang) != local:
                raise ValueError("Não foi possível confirmar a ficha neste idioma.")
        data["itens"].append({"sku": k, "url": item["url"], "url_localizada": local})
    data.update(url_visita=url + "?pecas=" + ",".join(skus),
                gerado_em=catalog.timestamp, catalogo=BASE + FEEDS["products"])
    return data

"""Catalogue vocabulary shared with the translated ArboREAL storefront."""

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import redondas

LEX = json.loads(Path(__file__).with_name("busca.json").read_text(encoding="utf-8"))
TYPES = {
    lang: {v: k for k, v in reversed(tuple(info["tipo"].items()))}
    for lang, info in LEX.items()
}
FINISH = LEX["pt-BR"]["acabamentos"]
BASE = "https://www.arboreal.com.br"


def normal(value):
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    # Only strip Latin accents. In kana, dakuten changes the word.
    text = "".join(
        "".join(
            c for c in unicodedata.normalize("NFD", ch) if not unicodedata.combining(c)
        )
        if "LATIN" in unicodedata.name(ch, "")
        else ch
        for ch in text
    )
    return " ".join(re.findall(r"[^\W_]+", text))


def locale(value):
    if not value:
        return None
    normalized = value.lower().replace("_", "-")
    for key in LEX:
        if key.lower() == normalized:
            return key
    base = normalized.split("-")[0]
    if re.fullmatch("[a-z]{2}(?:-[a-z]{2})?", normalized):
        if base == "pt":
            return "pt-BR"
        if base in LEX:
            return base
    raise ValueError("Idiomas disponíveis: " + ", ".join(LEX))


def pattern(phrase, lang):
    term = re.escape(normal(phrase))
    if lang != "ja":
        term = r"(?<!\w)" + term + r"(?!\w)"
    return re.compile(term)


def phrases():
    rows = []
    for lang, info in LEX.items():
        for group, terms in [
            ("tipo", info["tipo"]),
            ("acabamento", {v: k for k, v in info["acabamentos"].items()}),
        ]:
            for text, code in terms.items():
                rows.append((lang, group, code, pattern(text, lang)))
    return sorted(rows, key=lambda x: -len(x[3].pattern))


PHRASES = phrases()
IGNORE = {
    lang: [pattern(s, lang) for s in sorted(terms["ignorar"], key=len, reverse=True)]
    for lang, terms in LEX.items()
}
CODES = {normal(k): v for k, v in LEX["pt-BR"]["tipo"].items()}
COATINGS = {normal(v): k for k, v in FINISH.items()}
ALIASES = {
    "dining": "jantar",
    "coffee": "centro",
    "mesas": "mesa",
    "tables": "mesa",
    "table": "mesa",
    "tisch": "mesa",
    "tafel": "mesa",
    "laterais": "lateral",
    "rustica": "rustic",
    "rustico": "rustic",
    "organica": "organic",
    "organico": "organic",
    "organic": "organic",
    "teak": "teca",
    "teck": "teca",
    "тик": "teca",
    "チーク": "teca",
    "teakholz": "teca",
    "teakhout": "teca",
    "тикового": "teca",
}


def category(item):
    return item.get("tipo") or CODES.get(normal(item.get("categoria")))


def is_round(item):
    """Stock needs a confirmed outline. A 3D model needs a disc ID or an explicitly round name."""
    if item.get("sku"):
        return redondas.round_table(item) is not None
    if re.fullmatch(r"disco-[0-9]{2,3}", str(item.get("id") or "").lower()):
        return True
    return any(redondas.take_round(normal(item.get(k)))[0] for k in ("nome", "nome_en"))


@dataclass(frozen=True)
class Query:
    lang: str | None
    categories: frozenset
    finishes: frozenset
    terms: tuple
    empty_input: bool
    model_code: str | None = None
    redonda: bool = False
    lugares: int | None = None
    bracos: bool | None = None

    @property
    def usable(self):
        return bool(self.terms or self.categories or self.finishes or self.redonda)

    def matches(self, item):
        if self.model_code:
            return self.model_code in (
                str(item.get("id")).lower(),
                str(item.get("modelo_id")).lower(),
            )
        if not self.usable:
            return self.empty_input
        if self.redonda and not is_round(item):
            return False
        if self.lugares is not None:
            disc = redondas.round_table(item)
            if not disc or disc["com_bracos" if self.bracos else "sem_bracos"] < self.lugares:
                return False
        if self.categories and self.categories != {category(item)}:
            return False
        if self.finishes and self.finishes != {
            COATINGS.get(normal(item.get("acabamento")))
        }:
            return False
        if len(self.terms) == 1 and re.fullmatch(r"[a-z]{1,3}[0-9]{4,}", self.terms[0]):
            return self.terms[0] == normal(item.get("sku"))
        if not self.terms:
            return True
        words = normal(
            " ".join(
                str(item.get(k) or "")
                for k in (
                    "sku",
                    "categoria",
                    "nome",
                    "especie",
                    "acabamento",
                    "id",
                    "modelo_id",
                    "caracteristica",
                    "material",
                )
            )
        )
        if item.get("id"):
            words += " " + normal(item.get("nome_en"))
        if (
            "mesa" in self.terms
            and item.get("categoria")
            and category(item) not in ("MJ", "MC", "ML", None)
        ):
            return False
        return all(t in words for t in self.terms)


def parse(text, idioma=None):
    if not isinstance(text, str) or len(text) > 150:
        raise ValueError(
            "Use até 150 caracteres de categoria, material, acabamento ou código."
        )
    wanted = locale(idioma)
    if re.fullmatch(r"[a-zA-Z]{2,8}-[0-9]{2,4}(?:-[a-zA-Z0-9]+)*", text.strip()):
        code = text.strip().lower()
        return Query(wanted, frozenset(), frozenset(), (code,), False, code)
    groups = {"tipo": set(), "acabamento": set()}
    # The outline may split a category, as in "mesa redonda de comedor". Take it out first.
    wants_round, remaining = redondas.take_round(normal(text))
    seats = arms = None
    if wants_round:
        remaining, seats, arms = redondas.seating_request(remaining)
    # Prefer the requested territory for ambiguous labels. Once recognised, a
    # whole phrase is consumed before single words or filler phrases.
    languages = []
    for lang, group, code, regex in sorted(
        PHRASES, key=lambda entry: entry[0] != wanted
    ):
        if not regex.search(remaining):
            continue
        groups[group].add(code)
        remaining = regex.sub(" ", remaining)
        languages.append(lang)
    for lang in dict.fromkeys([wanted, *languages, "pt-BR", "en"]):
        if lang:
            for ignored in IGNORE[lang]:
                remaining = ignored.sub(" ", remaining)
    words = tuple(ALIASES.get(t, t) for t in remaining.split())
    if wants_round:
        words = tuple(redondas.ALIASES.get(t, t) for t in words if t not in redondas.NOISE)
        if groups["tipo"] or "mesa" in words:
            words = tuple(t for t in words if t not in redondas.TOPS)
        if "jantar" in words and groups["tipo"] <= {"MJ"}:
            groups["tipo"].add("MJ")
            words = tuple(t for t in words if t not in ("mesa", "jantar"))
    return Query(
        wanted or (languages[0] if languages else None),
        frozenset(groups["tipo"]),
        frozenset(groups["acabamento"]),
        words,
        not text.strip(),
        redonda=wants_round, lugares=seats, bracos=arms,
    )


def localize(item, lang):
    """Do not synthesise URLs for SKUs without a published localized page."""
    if not lang or not item:
        return item
    stock = bool(item.get("sku"))
    ref = item.get("modelo_id" if stock else "id")
    original = item.get("modelo_url" if stock else "url")
    pages = item.get("modelos_por_idioma" if stock else "paginas_por_idioma")
    if (isinstance(ref, str) and re.fullmatch(r"[a-z0-9-]{1,100}", ref)
            and original == BASE + "/modelos/" + ref + "/"
            and (not stock or item.get("tipo_vinculo") == "referencia")):
        for code in dict.fromkeys([lang, lang.split("-")[0], "pt-BR"]):
            if code not in LEX:
                continue
            prefix = "" if code == "pt-BR" else code.lower() + "/"
            page = BASE + "/modelos/" + prefix + ref + "/"
            if code == "pt-BR" or (isinstance(pages, dict) and pages.get(code) == page):
                item = dict(item, idioma_modelo=code, modelo_url_localizada=page)
                break
    if not stock:
        return item
    sku = item["sku"]
    urls = item.get("fichas_por_idioma") or {}
    link = None
    for k in dict.fromkeys([lang, lang.split("-")[0], "pt-BR"]):
        url = urls.get(k)
        if k == "pt-BR":
            url = url or item.get("url")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", sku):
            continue
        expected = BASE + (
            "/loja/" + sku
            if k == "pt-BR"
            else "/internacional/" + k.lower() + "/p/" + sku + "/"
        )
        if url and url == expected:
            link = url
            break
    finish = COATINGS.get(normal(item.get("acabamento")))
    return dict(
        item,
        idioma_consulta=lang,
        idioma_ficha=k if link else None,
        url_localizada=link,
        tipo_localizado=TYPES[lang].get(category(item)),
        acabamento_localizado=LEX[lang]["acabamentos"].get(finish),
        condicao_localizada=LEX[lang]["aviso"]
        if item.get("disponibilidade") == "em_estoque"
        else None,
    )

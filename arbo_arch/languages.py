"""Catalogue vocabulary shared with the translated ArboREAL storefront."""

import json
import re
import unicodedata
from dataclasses import dataclass, replace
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


# Sales vocabulary for edge, top and sapwood. Keep these patterns equal to lerFicha in orcamento.js.
# All of them run on text already normalised: lower case, no Latin accents, no punctuation.
CONFLICT = ("O pedido traz características que se contradizem ou alternativas diferentes. "
            "Escolha uma para cada busca.")
RECORD_CONFLICT = ("No cadastro, Inteiriço não aparece junto com Fenda ou Orgânico. "
                   "Escolha um desses termos e confirme os detalhes nas fotos e na ficha.")
JOINT_UNKNOWN = "A ficha não registra emendas. Retire esse termo da busca e confirme com a equipe."
CHECK_WHOLE = ("Inteiriço é a classificação da ficha e não comprova a ausência de fendas ou emendas. "
               "Confirme nas fotos e na ficha.")
CHECK_SAPWOOD = "A busca exige indicação explícita de brancal. Confirme a presença nas fotos e com a equipe."

_EDGE = r"(?:bordas?|beiradas?|beiras?|bordes?)"
_CRACK = r"(?:fendas?|rachaduras?|cracks?|fissures?|grietas?)"
_JOINT = r"(?:emendas?|seams?|joints?|empalmes?)"
_SAP = r"(?:brancal|brancais|sapwood|albura)"
_TOP_WORD = rf"(?:{_CRACK}|{_JOINT}|{_SAP})"
_WITH = r"(?:com|c|with|con)"
_WITHOUT = r"(?:sem|s|without|sin)"
_AND_OR = r"(?:e|ou|or|and|o|y)"
_STOP = (r"(?:quero|quiero|want|mas|prefiro|pero|but|sino|sim|bordas?|beiradas?|beiras?|bordes?|live|natural|"
         r"organic|cascas?|fendas?|emendas?|brancal|inteiric[oa]s?)")
_NOT = (r"(?:(?:nao|nem|no|don t) (?:quero|gosto|aceito|preciso|pode|deve|quiero|want)"
        rf"(?P<m>(?: (?!{_STOP}\b)\w+){{0,3}}?)"
        r"|(?:nao|nem|sem|no(?! tampo)|not|without|sin|ni|exceto)"
        r"(?: (?:ter|tenha|tem|ser|seja|com|c|with|con|a|o|um|uma|un|una|nenhum|nenhuma|qualquer|any))*)")
_KIND = (r"(?:naturais|natural(?:es)?|organic[oa]s?(?! escur)|viv[oa]s?|cascas?|corteza|ret[oa]s?|rect[oa]s?|"
         r"clean|arredondad[oa]s?|redondead[oa]s?|mist[oa]s?|mixt[oa]s?)")
_KIND_EN = r"(?:live|natural|organic|waney|straight|clean|rounded|mixed|bark)"
_SIDE = r"(?:cima|baixo|arriba|abajo|up|down)"
_DIRECTION = (r"(?:(?: (?:virad[oa]s?|voltad[oa]s?|side|facing))?(?: (?:p|para|pra|hacia|em|por))?(?: [oa])? "
              rf"(?P<d>{_SIDE})(?P<d2> {_AND_OR}(?: (?:p|para|pra|hacia))? {_SIDE})?)?")

_EITHER = re.compile(
    rf"\b(?:{_WITH} {_AND_OR} {_WITHOUT}|{_WITHOUT} {_AND_OR} {_WITH}) "
    rf"(?:{_TOP_WORD}|cascas?|bark|corteza|{_EDGE} (?:natural(?:es)?|organic[oa]s?|viv[oa]s?)|live edge)\b")
_TOP_NOT = re.compile(
    rf"\b(?P<nao>{_NOT}|s) (?P<k>{_TOP_WORD}(?:(?: {_TOP_WORD})*"
    rf"(?: (?:e|ou|nem|y|o|ni|or|and|nor)(?: {_WITHOUT})? {_TOP_WORD})+)?)\b")
_TOP_YES = re.compile(rf"\b(?:{_WITH} )?(?P<k>{_TOP_WORD})\b")
_EDGES = (
    re.compile(
        rf"\b(?:(?P<nao>{_NOT}) )?{_EDGE}"
        r"(?: (?:toda|bem|mais|levemente|ligeiramente|totalmente|em|com|c|con|de))* "
        rf"(?P<w>(?:{_KIND}|organic[oa]s?|redond[oa]s?)"
        rf"(?:(?: (?:e|ou|com|c|mais|y|o|u|con|nem|ni))* {_KIND})*){_DIRECTION}\b"),
    # "round live edge" is a round table. Only "round edge" describes the edge itself.
    re.compile(
        rf"\b(?:(?P<nao>{_NOT}) )?(?P<w>(?:{_KIND_EN} (?:(?:and|or) )?)*(?:{_KIND_EN}|round)) "
        rf"(?:edges|edged?){_DIRECTION}\b"),
    re.compile(
        rf"\b(?:(?P<nao>{_NOT}|s) )?(?:{_WITH} )?(?P<w>cascas?|bark|corteza){_DIRECTION}\b"),
)
_WHOLE = re.compile(
    rf"\b(?:(?P<nao>{_NOT}) )?(?:inteiric[oa]s?|enteriz[oa]s?|single slab|one piece|una sola pieza)\b")
_ORGANIC = re.compile(
    rf"\b(?:(?P<nao>{_NOT}) )?(?:(?:tampos?|top) )?organic(?:[oa]s?)?(?P<e> escur[oa]s?)?\b")
_CURVE = re.compile(
    rf"\b(?:(?P<nao>{_NOT}) )?"
    r"(?P<p>(?:bordas?|beiradas?|bordes?|cantos?|quinas?|pes?|pernas?|bases?) )?"
    r"(?:curv[oa]s?|curvad[oa]s?|curved|cascatas?|cascadas?|waterfall)\b")
_CURVE_RECORD = re.compile(r"\b(?:curv[oa]s?|curvad[oa]s?|cascatas?)\b")
_NATURAL_KINDS = frozenset(("natural", "casca", "mista", "cima", "baixo"))
# Connecting words that remain after the attributes are taken out of a sentence.
_LINKS = frozenset(("e", "ou", "y", "o", "u", "or", "and", "mas", "com", "c", "con", "with", "a", "um", "uma",
                    "una", "que", "tem", "tenha", "quero", "quiero"))
_ROOTS = (("natur", "natural"), ("organ", "natural"), ("viv", "natural"), ("live", "natural"),
          ("waney", "natural"), ("casca", "casca"), ("corteza", "casca"), ("bark", "casca"),
          ("ret", "reta"), ("rect", "reta"), ("straight", "reta"), ("clean", "clean"),
          ("arredond", "arredondada"), ("redond", "arredondada"), ("round", "arredondada"),
          ("mist", "mista"), ("mixt", "mista"), ("mixed", "mista"))


def edge_label(item):
    """Exact edge label from the piece record, or an empty string. Never from the linked model."""
    for key in ("nome", "caracteristica"):
        for part in str(item.get(key) or "").split("·"):
            label = re.search(r"(?i)(?:^|\bcom\s+)(borda\s+.+)$", part.strip())
            if label:
                return label[1]
    return ""


def edge_kinds(label):
    """Edge kinds stated by a label. One natural side is enough for a natural edge."""
    words = set(normal(label).split()) - {"borda"}
    kinds = words & {"clean", "casca", "cima", "baixo"}
    if words & {"casca", "organico", "organica", "natural", "viva"}:
        kinds.add("natural")
        if "reta" in words:
            kinds.add("mista")
    elif words == {"reta"}:
        kinds.add("reta")
    if "arredondada" in words:
        kinds.add("arredondada")
    return kinds


@dataclass(frozen=True)
class Traits:
    """Attributes asked for. None means the request did not mention it."""
    edges: frozenset = frozenset()
    avoided: frozenset = frozenset()
    fenda: bool | None = None
    emenda: bool | None = None
    brancal: bool | None = None
    inteirico: bool | None = None
    organico: bool | None = None
    escuro: bool | None = None
    curva: bool | None = None

    @property
    def whole(self):
        return self.inteirico is True or self.fenda is False or self.emenda is False

    @property
    def avisos(self):
        return ((CHECK_WHOLE,) if self.whole else ()) + ((CHECK_SAPWOOD,) if self.brancal else ())

    def matches(self, item):
        if self.edges or self.avoided:
            kinds = edge_kinds(edge_label(item))
            # An unrecorded or unclassified edge proves neither a request nor its opposite.
            if not kinds or not self.edges <= kinds or self.avoided & kinds:
                return False
        feature = normal(item.get("caracteristica"))
        words = feature.split()
        if self.whole and feature != "inteirico":
            return False
        if self.inteirico is False and feature in ("", "inteirico"):
            return False
        if self.fenda and "fenda" not in words:
            return False
        if self.organico is not None and (not words or ("organico" in words) is not self.organico):
            return False
        if self.escuro and "escuro" not in words:
            return False
        own = normal(" ".join(str(item.get(k) or "") for k in ("nome", "especie", "caracteristica")))
        if self.brancal is not None:
            without = re.search(r"\b(?:s|sem) brancal\b", own) is not None
            if self.brancal and not re.search(r"\b(?:com|c) brancal\b", own):
                return False
            if without is self.brancal:
                return False
        return self.curva is None or (_CURVE_RECORD.search(own) is not None) is self.curva


def take_traits(text):
    """Return (Traits or None, text without those words). Contradictory requests are refused."""
    edges, avoided, marks = set(), set(), {}

    def kept(match):
        return " " + (match.groupdict().get("m") or "") + " "

    def mark(name, value):
        if marks.setdefault(name, value) is not value:
            raise ValueError(CONFLICT)

    def tops(match):
        negative = bool(match.groupdict().get("nao"))
        for word in re.findall(rf"\b{_TOP_WORD}\b", match["k"]):
            name = ("fenda" if re.fullmatch(_CRACK, word) else
                    "emenda" if re.fullmatch(_JOINT, word) else "brancal")
            mark(name, not negative)
        return kept(match)

    def edge(match):
        words = match["w"].split()
        kinds = {kind for word in words for root, kind in _ROOTS if word.startswith(root)}
        either = bool({"ou", "or", "o", "u"} & set(words))
        mixed = "reta" in kinds and bool(kinds & {"natural", "casca"})
        side = None
        if match["d"] and not match["d2"]:
            side = "cima" if match["d"] in ("cima", "arriba", "up") else "baixo"
        if match["nao"]:
            avoided.update({side} if side else {"mista"} if mixed and not either else kinds)
            return kept(match)
        if either and kinds == {"natural", "casca"}:
            kinds = {"natural"}
        elif either and len(kinds) > 1:
            raise ValueError(CONFLICT)
        elif mixed:
            kinds = (kinds - {"reta"}) | {"mista"}
        edges.update(kinds)
        if side:
            edges.add(side)
        return kept(match)

    def simple(name):
        def take(match):
            mark(name, not match["nao"])
            return kept(match)
        return take

    def organic(match):
        mark("organico", not match["nao"])
        if match["e"] and not match["nao"]:
            mark("escuro", True)
        return kept(match)

    def curve(match):
        # Curved legs, corners or edges do not describe a curved table.
        if match["p"]:
            return match.group()
        mark("curva", not match["nao"])
        return kept(match)

    rest = _EITHER.sub(" ", text)
    steps = [(_TOP_NOT, tops), (_TOP_YES, tops), *((regex, edge) for regex in _EDGES),
             (_WHOLE, simple("inteirico")), (_ORGANIC, organic), (_CURVE, curve)]
    for regex, action in steps:
        rest = " ".join(regex.sub(action, rest).split())
    if rest == text:
        return None, text
    families = [bool(edges & _NATURAL_KINDS), *(k in edges for k in ("reta", "clean", "arredondada"))]
    if (sum(families) > 1 or edges & avoided or {"cima", "baixo"} <= edges
            or ("natural" in avoided and edges & _NATURAL_KINDS)
            or ("casca" in avoided and edges & {"cima", "baixo"})):
        raise ValueError(CONFLICT)
    traits = Traits(frozenset(edges), frozenset(avoided), **marks)
    if traits.inteirico is False and (traits.fenda is False or traits.emenda is False):
        raise ValueError(CONFLICT)
    if traits.emenda:
        raise ValueError(CONFLICT if traits.whole else JOINT_UNKNOWN)
    if traits.whole and (traits.fenda or traits.organico):
        raise ValueError(RECORD_CONFLICT)
    return traits, rest


def seats_match(item, minimum, arms):
    """The same limits apply to a text request, a structured filter and a room shortlist."""
    if (item.get("categoria") != "Mesa de Jantar" or item.get("disponibilidade") != "em_estoque"
            or item.get("inclui_base") is False or item.get("revisao_dimensional")
            or item.get("pendencia_medidas")):
        return False
    estimates = redondas.round_table(item) if "mesa_redonda" in item else item.get("lugares_estimados")
    if not isinstance(estimates, dict) or estimates.get("estimativa") is not True:
        return False
    count = estimates.get("com_bracos" if arms else "sem_bracos")
    return type(count) is int and count >= minimum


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
    traits: Traits | None = None
    # Same text read without attributes. 3D models have no record of edge or top, so their search is unchanged.
    models: "Query | None" = None

    @property
    def usable(self):
        return bool(self.terms or self.categories or self.finishes or self.redonda
                    or self.traits is not None or self.lugares is not None)

    @property
    def avisos(self):
        """Caveats a caller should show next to the results."""
        return self.traits.avisos if self.traits else ()

    def matches(self, item):
        if self.models is not None and not item.get("sku"):
            return self.models.matches(item)
        if self.model_code:
            return self.model_code in (
                str(item.get("id")).lower(),
                str(item.get("modelo_id")).lower(),
            )
        if not self.usable:
            return self.empty_input
        if self.traits is not None and not self.traits.matches(item):
            return False
        if self.redonda and not is_round(item):
            return False
        if self.lugares is not None and not seats_match(item, self.lugares, self.bracos):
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
    clean = re.sub(r"\bebanizad[ao]s?\b", "ebanizado", normal(text))
    if not clean:
        return Query(wanted, frozenset(), frozenset(), (), not text.strip())
    traits, rest = take_traits(clean)
    query = _query(rest, wanted, traits is not None)
    if traits is None:
        return query
    return replace(query, traits=traits, models=_query(clean, wanted))


def _query(text, wanted, attributes=False):
    """Read normalised text. attributes tells that edge or top words were already taken out."""
    groups = {"tipo": set(), "acabamento": set()}
    # The outline may split a category, as in "mesa redonda de comedor". Take it out first.
    wants_round, remaining = redondas.take_round(text)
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
    if groups["acabamento"]:
        words = tuple(t for t in words if t not in ("acabamento", "finish", "acabado"))
    if attributes:
        words = tuple(t for t in words if t not in _LINKS)
        if groups["tipo"] or "mesa" in words:
            words = tuple(t for t in words if t not in redondas.TOPS)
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

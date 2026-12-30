"""Round dining tables. The outline comes from the feed, never from sizes, files or photos."""
import math
import re

DINING = "Mesa de Jantar"
ONLY_CONFIRMED = ("A busca por formato redondo mostra somente mesas de jantar com contorno redondo confirmado. "
                  "Outras peças podem não ter o formato registrado. Consulte a equipe.")
CONFIRM = ("contorno", "pés e base", "largura das cadeiras", "circulação")

# All patterns run on text already normalised: lower case, no Latin accents, no punctuation.
_ROMANCE = r"(?:redond[oa]s?|circular(?:es)?|ronde?s?|circulaires?)"
_GERMANIC = r"(?:round|circular|rund(?:e[nrsm]?|t)?|ronde?)"
_RUSSIAN = r"кругл(?:ый|ая|ое|ые|ого|ой|ую|ым|ыми|ых|ом|ому)"
_OTHER = (r"(?:kreisrund(?:e[nrsm]?)?|kreisformig(?:e[nrsm]?)?|cirkelvormige?|cirkelrund[te]?|cirkulær[te]?)")
_ANY = rf"(?:{_ROMANCE}|{_GERMANIC}|{_RUSSIAN}|{_OTHER})"
# Edges, corners, legs and bases may be round on a table of any outline.
_PART_BEFORE = (r"(?:bordas?|beiradas?|beiras?|cantos?|quinas?|bordes?|esquinas?|bords?|coins?|angles?|chants?|aretes?|"
                r"pes?|pernas?|bases?|patas?|pies|pieds?|pietement)")
_PART_AFTER = (r"(?:edged?|edges|corner(?:s|ed)?|legs?|foot|feet|base|kanten?|ecken?|beinen?|fuss(?:en?)?|"
               r"(?:tisch|unter)?gestell|rand(?:en)?|hoek(?:en)?|poot|poten|onderstel|kanter|hjørner?|ben|fod)")
_PART_RUSSIAN = r"(?:кра[йяюеёи]\w*|кромк\w+|уг(?:ол|л)\w*|ножк\w+|основани\w+|опор\w+)"
_NOT = r"(?:nao|no|not|non|pas|nicht|niet|ikke|не|semi|half|halb|demi|meio|meia|media|quase|year)"
_PROTECTED = re.compile(
    rf"(?<!\w)(?:{_PART_BEFORE} (?:(?:toda|bem|mais|levemente|ligeiramente|ligeramente) )?{_ROMANCE}"
    rf"|{_GERMANIC} {_PART_AFTER}|{_RUSSIAN} {_PART_RUSSIAN}|{_NOT} {_ANY})(?!\w)"
    r"|(?:角|縁|端|エッジ|コーナー|脚)[がのは]?\s*丸い|丸い\s*(?:角|縁|端|エッジ|コーナー|脚)"
    r"|円形の?\s*(?:角|縁|脚|ベース|台座)")
_ROUND = re.compile(
    r"(?<!\w)(?P<table>rundtische?|rundtafel|rundborde?|rund[te]? borde?)(?!\w)|(?P<ja_table>円卓)"
    r"|(?<!\w)(?P<dining>rundesstische?)(?!\w)"
    rf"|(?<!\w){_ANY}(?!\w)"
    r"|(?<![楕半長準])円形の?|(?<!角)丸[型形]の?|(?<!角)丸い|(?<!角)丸(?=テーブル|ダイニング|食卓)"
    r"|ラウンド[型形]?の?(?=\s*(?:テーブル|ダイニング))")

# Used only once a round outline was requested, so other searches keep their meaning.
ALIASES = {
    "tische": "mesa", "tafels": "mesa", "стол": "mesa", "столы": "mesa", "テーブル": "mesa",
    "comedor": "jantar", "manger": "jantar", "dinner": "jantar", "esszimmer": "jantar",
    "eetkamer": "jantar", "столовой": "jantar",
}
NOISE = frozenset((
    "para", "for", "pour", "fur", "voor", "til", "для", "salle", "sala", "room",
    "formato", "forma", "shape", "shaped", "format", "forme", "form", "vorm", "формы",
))
TOPS = frozenset(("tampo", "top", "tablero", "tapa", "plateau", "platte", "blad", "plade"))


def take_round(text):
    """Return (asks for a round outline, text without those words). Round parts stay in the text."""
    protected = [m.span() for m in _PROTECTED.finditer(text)]
    hit = False

    def replace(match):
        nonlocal hit
        if any(a < match.end() and match.start() < b for a, b in protected):
            return match.group()
        hit = True
        if match.group("dining"):
            return " esstisch "
        return " mesa " if match.group("table") or match.group("ja_table") else " "

    rest = _ROUND.sub(replace, text)
    return hit, " ".join(rest.split()) if hit else text


# Accept one unambiguous count. Leave ranges, conflicting or unrelated dimensions alone.
_COUNTS = {"dois":2, "duas":2, "tres":3, "quatro":4, "cinco":5, "seis":6,
           "sete":7, "oito":8, "nove":9, "dez":10, "onze":11, "doze":12}
_REQUEST = re.compile(
    r"(?<!\w)(?:(?:para|for|pour|fur|voor|til|для) )?(?P<n>[1-9][0-9]?|100|"
    + "|".join(_COUNTS) +
    r") ?(?:lugares|pessoas|cadeiras|personas|seats?|people|personnes|personen|personer|человек|人用|人掛け)"
    r"(?: (?P<arms>com bracos|sem bracos|with armrests|without armrests))?(?!\w)")


def seating_request(text):
    matches = list(_REQUEST.finditer(text))
    if len(matches) != 1:
        return text, None, None
    m = matches[0]
    n = m["n"]
    seats = int(n) if n.isdecimal() else _COUNTS[n]
    arms = None if not m["arms"] else m["arms"] in ("com bracos", "with armrests")
    return " ".join((text[:m.start()] + " " + text[m.end():]).split()), seats, arms


def _size(n):
    return type(n) in (int, float) and math.isfinite(n) and 0 < n < 1e6


def round_table(item):
    """Validated copy of mesa_redonda, or None. An invalid record is never a confirmed outline."""
    data = item.get("mesa_redonda") if isinstance(item, dict) else None
    if (not isinstance(data, dict) or data.get("estimativa") is not True
            or item.get("categoria") != DINING or item.get("disponibilidade") != "em_estoque"
            or item.get("inclui_base") is False or item.get("revisao_dimensional")
            or item.get("pendencia_medidas")):
        return None
    diameter, size = data.get("diametro_cm"), item.get("medidas_cm")
    profile = item.get("perfil_largura_cm") or {}
    if not _size(diameter) or not isinstance(size, dict) or not isinstance(profile, dict):
        return None
    if any(not _size(n) or n != diameter for n in (size.get("comprimento"), size.get("largura"))):
        return None
    # A disc is narrower away from its centre, so only the widest point can contradict it.
    if profile.get("maior") is not None and (
            not _size(profile["maior"]) or profile["maior"] != diameter):
        return None
    plain, arms = data.get("sem_bracos"), data.get("com_bracos")
    if any(type(n) is not int or not 1 <= n <= 100 for n in (plain, arms)) or arms > plain:
        return None
    if (plain, arms) != (int(math.pi * diameter // 70), int(math.pi * diameter // 80)):
        return None
    source, support, checks = data.get("fonte"), data.get("apoio_cadastrado"), data.get("confirmar")
    if not isinstance(source, str) or not source.strip():
        return None
    checks = [c for c in checks if isinstance(c, str) and c.strip()] if isinstance(checks, list) else []
    return {"diametro_cm": diameter, "sem_bracos": plain, "com_bracos": arms, "estimativa": True, "fonte": source,
            **({"revisado_em": data["revisado_em"]} if isinstance(data.get("revisado_em"), str) else {}),
            **({"apoio_cadastrado": support} if isinstance(support, str) and support.strip() else {}),
            "confirmar": checks or list(CONFIRM)}


def publish(item):
    """Drop an unproven round record. A proven one replaces any rectangular seat estimate."""
    if not isinstance(item, dict) or "mesa_redonda" not in item:
        return item
    data = round_table(item)
    hidden = ("mesa_redonda", "lugares_estimados") if data else ("mesa_redonda",)
    clean = {k: v for k, v in item.items() if k not in hidden}
    return dict(clean, mesa_redonda=data) if data else clean


def theoretical_diameter(seats, armrests=False, max_length_cm=None, max_width_cm=None):
    """Size reference only, using the comfortable spacing of mesa_conta.lugares(formato='red')."""
    spacing = 80 if armrests else 70
    diameter = 5 * math.ceil(seats * spacing / math.pi / 5)
    while math.pi * diameter // spacing < seats:
        diameter += 5
    caps = [n for n in (max_length_cm, max_width_cm) if n is not None]
    exceeds = bool(caps) and diameter > min(caps)
    note = ("O diâmetro teórico ultrapassa o limite informado. Não ofereça essa medida para este espaço. " if exceeds
            else "Referência de tamanho para conversar com a equipe. ")
    return {"lugares": seats, "com_bracos": armrests, "diametro_cm": diameter, "excede_limites": exceeds,
            **({"limite_cm": min(caps)} if caps else {}),
            "aviso": note + "Cálculo teórico, sem preço. Não é oferta nem confirma que a peça exista ou possa ser "
                            "feita nessa medida. Confirme pés, base, cadeiras e circulação."}

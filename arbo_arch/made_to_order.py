"""Public reference designs. A model is never a quotation or an in-stock product."""
import re

from .catalog import BASE
from .languages import locale, normal, parse


def language(term, requested):
    """The requested language takes precedence. Detect scripts before shared Latin names."""
    if requested:
        return locale(requested)
    if re.search(r"[ぁ-ヿ一-鿿]", term):
        return "ja"
    if re.search(r"[А-Яа-яЁё]", term):
        return "ru"
    try:
        return parse(term).lang or "pt-BR"
    except ValueError:
        # A design name is not subject to filters for in-stock furniture.
        return "pt-BR"


def localized_index(data, lang, originals):
    page = BASE + "/internacional/" + lang.lower() + "/made-to-order/"
    rows = data["itens"]
    if (data.get("idioma") != lang or data.get("tipo") != "sob_encomenda"
            or data.get("preco_sob_consulta") is not True or data.get("url") != page
            or data.get("quantidade") != len(rows) or len(rows) != len(originals)):
        raise ValueError("Confira o catálogo sob encomenda no idioma solicitado.")
    result = {}
    for row in rows:
        code = row["id"]
        br = originals.get(code)
        if (not br or code in result or row["nome_pt"] != br["nome"]
                or not row["nome"].strip() or row["origem"] != br["url"]
                or row.get("disponibilidade") != "sob_consulta" or row["url"] != page + "#" + code):
            raise ValueError("Os catálogos não coincidem. Confira a referência com a equipe.")
        result[code] = row
    return result


def media(row, lang):
    """Use the workshop images and the corresponding localized model pages only."""
    images = row.get("imagens", [])
    linked = row.get("correspondencia", {}).get("model_ids", [])
    if not images:
        return {}
    if (images[0]["label"] not in ("Simulação", "Capa")
            or any(not re.fullmatch(re.escape(BASE) + r"/inst/sob-medida/[a-zA-Z0-9_-]+[.]webp", x["url"])
                   for x in images)
            or any(not re.fullmatch(r"[a-z0-9-]+", model) for model in linked)):
        raise ValueError("Confira as referências visuais com a equipe.")
    root = BASE + "/modelos/" + ("" if lang == "pt-BR" else lang.lower() + "/")
    return dict(capa=images[0]["url"], capa_simulacao=images[0]["label"] == "Simulação",
                foto_referencia=next((x["url"] for x in images if x["label"] == "Foto de referência"), None),
                modelos_3d_aproximados=[root + key + "/" for key in linked])


_FAMILIES = {
    "jantar": ("mesas de jantar", "mesa de jantar"),
    "ilha": ("bancadas de ilha", "bancada de ilha"),
    "centro": ("mesas de centro", "mesa de centro"),
    "lateral": ("mesas laterais", "mesa lateral"),
    "aparador": ("aparadores", "aparador"),
    "banco": ("bancos", "banco"),
    "sofa": ("bases de sofa e poltronas",),
    "lareira": ("lareiras", "lareira"),
}

# Avoid prefix matching for Russian: стол (table) also starts столешница (top).
_RU = {"столы": "стол", "стулья": "стул", "обеденные": "обеденный", "камины": "камин",
       "скамьи": "скамья", "кресла": "кресло", "столики": "столик", "столешницы": "столешница"}


def match(term, row, local):
    if not term.strip():
        return True
    text = normal(term)
    if not text:
        return False
    if local and text == normal(local["familia"]):
        return True
    names = [row["id"], row.get("nome"), row.get("descricao")]
    if local:
        names.append(local["nome"])
    family = row.get("categoria") or (local or {}).get("categoria")
    for label in _FAMILIES.get(family, ()):
        if text == label:
            return True
        if len(label.split()) > 1 and family != "sofa" and label in text:
            names.append(label)
    words = set(normal(" ".join(str(x or "") for x in names)).split())
    keys = {_RU.get(w, w) for w in words}
    return all(_RU.get(w, w) in keys or
               (re.search(r"[ぁ-ヿ一-鿿]", w) and any(w in k for k in words))
               for w in text.split())


def lookup(data, term, start, lang, translated):
    if type(start) is not int or start < 0 or not isinstance(term, str) or len(term) > 100:
        raise ValueError("Use o nome do modelo ou seu código.")
    originals = {}
    for row in data["itens"]:
        code = row["id"]
        if (not re.fullmatch("[A-Z0-9]{1,12}", code) or code in originals
                or row["url"] != BASE + "/sob-medida#" + code
                or row.get("disponibilidade", "sob_consulta") != "sob_consulta"):
            raise ValueError("Referência inválida. Consulte a equipe.")
        originals[code] = row
    local = localized_index(translated, lang, originals) if lang != "pt-BR" else {}
    found = [key for key, row in originals.items() if match(term, row, local.get(key))]
    items = []
    for code in found[start:start+10]:
        row = originals[code]
        item = {k: row[k] for k in ("id", "nome", "descricao", "url", "medida_referencia", "opcoes") if k in row}
        item.update(media(row, lang), disponibilidade="sob_consulta")
        if local:
            x = local[code]
            if (item.get("capa") != x["imagem"] or item.get("capa_simulacao") is not x["simulacao"]
                    or item.get("foto_referencia") != x["foto_referencia"]
                    or item.get("modelos_3d_aproximados") != x["modelos_3d_aproximados"]):
                raise ValueError("Confira a imagem e o bloco com a equipe.")
            item.update(nome_localizado=x["nome"], url_localizada=x["url"], familia=x["familia"],
                        medida_referencia_localizada=x["medida_referencia"] or None)
        items.append(item)
    out = {"referencias": items, "total": len(found), "idioma": lang, "tipo": "sob_encomenda",
           "proximo_inicio": start+10 if len(found)>start+10 else None,
           "preco_brl": None, "url": BASE + "/sob-medida", "arbo_arch": BASE + "/3D",
           "fonte": BASE + "/catalogo-ia/sob-medida.json",
           "levantar": ["uso e lugares", "medidas em cm e espaço livre", "espécie", "borda",
                        "espessura", "acabamento", "tampo ou móvel completo", "base e fixação", "acesso e montagem"],
           "condicao": "Pergunte só o que faltar. A fábrica confirma medidas, viabilidade, preço e prazo. "
                       "O 3D é aproximado. Não use preço de estoque para encomendas."}
    if not local and not found:
        out["familias_disponiveis"] = [names[0] for names in _FAMILIES.values()]
    if local:
        out.update(url_localizada=translated["url"], orientacao=translated["orientacao"],
                   fonte_localizada=BASE+"/catalogo-ia/colecoes/made-to-order-"+lang.lower()+".json")
        if not found:
            out["familias_disponiveis"] = list(dict.fromkeys(x["familia"] for x in local.values()))
    return out

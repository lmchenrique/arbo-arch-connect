"""Localized care guide from the same snapshot as the item. No additional request."""

from .languages import BASE, locale

SECTIONS = {"Óleo natural": "oil", "Verniz acetinado": "varnish"}


def _text(value):
    return (isinstance(value, str) and 0 < len(value) <= 600 and bool(value.strip())
            and value.isprintable() and not any(t in value for t in ("<", ">", "://")))


def advice(guides, item, idioma):
    lang = locale(idioma) or "pt-BR"
    guide = guides.get(lang) if isinstance(guides, dict) else None
    path = "cuidados/" if lang == "pt-BR" else lang.lower() + "/wood-care/"
    url = BASE + "/internacional/" + path
    if not isinstance(guide, dict) or guide.get("url") != url or not _text(guide.get("ajuda")):
        return None
    confirm = {"status": "confirmar", "idioma": lang, "url": url + "#check", "ajuda": guide["ajuda"]}
    if not item or item.get("disponibilidade") != "em_estoque":
        return confirm
    finish = item.get("acabamento")
    finishes = guide.get("acabamentos")
    if not isinstance(finish, str) or finish not in SECTIONS or not isinstance(finishes, dict):
        return confirm
    data = finishes.get(finish)
    section = SECTIONS[finish]
    if (not isinstance(data, dict) or data.get("secao") != section or not _text(data.get("orientacao"))
            or not all(_text(guide.get(k)) for k in ("limpeza", "evitar"))):
        return confirm
    return {"status": "orientacao", "idioma": lang, "acabamento": finish,
            "url": url + "#" + section, "orientacao": data["orientacao"],
            "limpeza": guide["limpeza"], "evitar": guide["evitar"]}

"""Two-piece room layouts. Work in centimetres and integer centavos, without resizing GLBs."""
from decimal import Decimal
import re
from typing import Literal

from .catalog import BASE, FEEDS, FeedError, _positive
from .languages import category, locale, localize, normal
from .project import brief

Room = Literal["jantar", "estar", "hall"]
Style = Literal["combinado", "organico", "retas", "economia"]
PAIRS = {"jantar": ("MJ", "AP"), "estar": ("MC", "PO"), "hall": ("AP", "BA")}
AXES = ("comprimento", "largura", "altura")
CAVEAT = ("Estudo retangular de duas peças. Reserve portas, janelas, obstáculos, cadeiras em uso, "
          "passagem, montagem e entrega à parte. Preços Pix no Brasil, sem frete ou serviços. "
          "As imagens e o GLB de referência não representam fielmente o SKU.")


def cents(n):
    if not _positive(n) or n > 10_000_000:
        raise ValueError("Informe um valor em BRL de até dez milhões.")
    v = Decimal(str(n)) * 100
    if v != int(v):
        raise ValueError("Use no máximo duas casas decimais.")
    return int(v)


def dimensions(item):
    d = item.get("medidas_cm") or {}
    return tuple(d.get(k) for k in AXES)


def eligible(item, models):
    sku, code = item.get("sku"), item.get("modelo_id")
    if (item.get("disponibilidade") != "em_estoque" or not re.match(r"https://(?:img|www)\.arboreal\.com\.br/", item.get("foto_peca") or "")
            or item.get("inclui_base") is False or item.get("pendencia_medidas")
            or item.get("revisao_dimensional") or item.get("pendencia_altura") or item.get("tipo_vinculo") != "referencia"
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sku or "")
            or not re.fullmatch(r"[a-z0-9-]{1,80}", code or "")
            or item.get("url") != BASE + "/loja/" + sku):
        return None
    model = models.get(code)
    if (not model or category(item) != model.get("tipo")
            or model.get("medidas_cm") != item.get("medidas_referencia_cm")
            or model.get("url") != BASE + "/modelos/" + code + "/"):
        return None
    glb = (item.get("arquivos") or {}).get("glb")
    if (not glb or glb != (model.get("arquivos") or {}).get("glb")
            or not re.fullmatch(r"https://www\.arboreal\.com\.br/modelos/arquivos/(?:[a-z]+/)?models/" + code + r"\.glb", glb)):
        return None
    d, ref = dimensions(item), dimensions(model)
    if not all(_positive(v) for v in d + ref):
        return None
    try:
        price = cents(item.get("preco_brl"))
    except ValueError:
        return None
    return dict(row=item, model=model, x=max(d[0],ref[0]), y=max(d[1],ref[1]), price=price,
                area=d[0]*d[1], feature=normal(" ".join(str(item.get(k) or "") for k in ("nome","caracteristica"))))


def arrange(a, b, width, depth, gap, chairs):
    """Two parallel strips. The second item has a wall gap, the first centres in the remainder."""
    # A tall sculptural chair has its back on +X, all other seats use their registered box.
    turn = 90 if b["row"]["modelo_id"] == "encosto-127" else 0
    bx, by = (b["y"], b["x"]) if turn else (b["x"], b["y"])
    ax, ay = a["x"] + 2*chairs, a["y"] + 2*chairs
    layouts = []
    for angle, w, h in [(0,width,depth),(90,depth,width)]:
        outside = (w-max(ax,bx))/2
        between = (h-gap-by-ay)/2
        if min(outside,between) < gap:
            continue
        poses = []
        for x,y,rot in [(w/2,between+ay/2,0),(w/2,h-gap-by/2,turn)]:
            poses.append({"centro_cm":[x,y] if angle == 0 else [width-y,x],
                          "rotacao_graus":angle+rot})
        layouts.append((min(outside,between), angle, between, outside, poses))
    return max(layouts, key=lambda v:v[0], default=None)


def affinity(a, b, style):
    if style == "economia":
        return 0
    if style == "combinado":
        return sum(bool(a["row"].get(k)) and a["row"][k] == b["row"].get(k)
                   for k in ["especie","acabamento"])
    if style == "organico":
        return sum("organic" in i["feature"] or i["model"].get("padrao") == "radicular" for i in (a,b))
    return sum("borda reta" in i["feature"] or "borda clean" in i["feature"] for i in (a,b))


def compose(products, models, ambiente, largura_cm, profundidade_cm, folga_cm, orcamento_brl,
            reserva_cadeiras_cm=0, estilo="combinado", idioma="pt-BR", limite=3, *, prices=None, export_budget=None):
    if ambiente not in PAIRS or estilo not in ("combinado","organico","retas","economia"):
        raise ValueError("Use jantar, estar ou hall e um dos critérios de composição.")
    if not products.timestamp or products.timestamp != models.timestamp:
        raise FeedError("Estoques e modelos de versões diferentes. Refaça a consulta.")
    for v,lo,hi in [(largura_cm,100,3000),(profundidade_cm,100,3000),(folga_cm,1,500),
                    (reserva_cadeiras_cm,0,150),(limite,1,5)]:
        if type(v) is not int or not lo <= v <= hi:
            raise ValueError(f"Use um inteiro entre {lo} e {hi}.")
    if ambiente != "jantar" and reserva_cadeiras_cm:
        raise ValueError("Reserve espaço extra para as cadeiras apenas no jantar.")
    lang = locale(idioma) or "pt-BR"
    if prices is not None:
        if orcamento_brl is not None or prices.timestamp != products.timestamp:
            raise ValueError("Confira a tabela e use somente o orçamento de exportação.")
        budget = prices.budget(export_budget)
        # The Brazilian layout is Pix-only. The international planner has an English edition.
        if lang == "pt-BR":
            lang = "en"
    else:
        if export_budget is not None:
            raise ValueError("Informe a moeda de exportação.")
        budget = cents(orcamento_brl)
        if budget < 100:
            raise ValueError("O orçamento mínimo é R$ 1.")
    suffix = "" if lang == "pt-BR" else lang.lower() + "/"
    planner = BASE + "/modelos/composicao/" + suffix
    first,second = PAIRS[ambiente]
    choices = {first:[],second:[]}
    for row in products.items.values():
        kind = category(row)
        if kind in choices:
            option = eligible(row,models)
            if option:
                if prices is not None:
                    option["price"] = prices.amount(row)
                choices[kind].append(option)
    count_fit = 0
    results = []
    for a in choices[first]:
        for b in choices[second]:
            if a["row"]["sku"] == b["row"]["sku"]:
                continue
            placement = arrange(a,b,largura_cm,profundidade_cm,folga_cm,reserva_cadeiras_cm)
            if not placement:
                continue
            count_fit += 1
            cost = a["price"]+b["price"]
            if cost > budget:
                continue
            score = affinity(a,b,estilo)
            rank = (-score,cost if estilo=="economia" else -a["area"],cost,
                    a["row"]["sku"],b["row"]["sku"])
            results.append((rank,placement,cost,a,b))
    results.sort(key=lambda r:r[0])
    output = []
    for rank,placement,cost,a,b in results[:limite]:
        _,angle,between,outside,poses = placement
        pair=[]
        fragment = [ambiente,largura_cm,profundidade_cm,folga_cm,reserva_cadeiras_cm,estilo]
        for item,pose in zip((a,b),poses):
            p,model = item["row"],item["model"]
            fragment.extend([p["sku"],p["modelo_id"]])
            pair.append(dict(**brief(localize(p,lang)), **pose,
                             contorno_cm=[item["x"],item["y"]],
                             glb=model["arquivos"]["glb"],estudio=(model.get("arquivos") or {}).get("studio"),
                             ambientada=(model.get("arquivos") or {}).get("ambient"),
                             estilos_referencia=model.get("estilos"),ambientes_referencia=model.get("ambientes")))
        output.append(dict(pecas=pair,subtotal_brl=cost/100,saldo_brl=(budget-cost)/100,
                           afinidade=-rank[0],rotacao_conjunto=angle,intervalo_cm=between,
                           menor_folga_lateral_cm=outside,
                           previa=planner+"#v1="+",".join(map(str,fragment))))
        raw = ",".join(map(str,fragment))
        codes = fragment[6] + "," + fragment[8]
        if prices is None:
            request = BASE + "/catalogo-ia/orcamento/#pecas=" + codes
        else:
            request = prices.link(BASE + "/internacional/" + suffix) + "#quote=" + codes + "&via=mcp"
        output[-1]["orcamento_projeto"] = request + "&scene=" + raw
        if prices is not None:
            for row in pair:
                prices.annotate(row)
            selection = output[-1]
            selection.pop("subtotal_brl")
            selection.pop("saldo_brl")
            selection.update(subtotal=prices.money(cost), saldo=prices.money(budget-cost),
                             previa=prices.link(selection["previa"]))
    result = dict(gerado_em=products.timestamp, idioma=lang, planejador=planner, fontes=[BASE+p for p in FEEDS.values()],
                ambiente=ambiente,largura_cm=largura_cm,profundidade_cm=profundidade_cm,
                area_m2=largura_cm*profundidade_cm/10000,folga_cm=folga_cm,
                reserva_cadeiras_cm=reserva_cadeiras_cm,estilo=estilo,moeda="BRL",
                pares_com_espaco=count_fit, total=len(results), opcoes=output,
                criterio="Menor subtotal." if estilo=="economia" else
                "Preferência de 0 a 2, maior área da primeira peça e menor subtotal. Preferência não é filtro obrigatório.",
                aviso=CAVEAT)
    if prices is not None:
        result.update(prices.info())
        result["fontes"].append(result["tabela"])
        result["planejador"] = prices.link(planner)
        result["aviso"] = CAVEAT.replace("Preços Pix no Brasil, sem frete ou serviços.", result["condicao"])
    else:
        result["mercado"] = "brasil"
    return result

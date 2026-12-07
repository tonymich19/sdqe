"""Gera a proposta visual estática do Quality Report (M4.1 v2) a partir de um documento indicators
1.0 ou 1.1.

Não é o painel: é um esboço navegável para aprovação, montado com o CSS aprovado no M2
(design-system/adminlte-design-system/assets/sdqe/css/sdqe.min.css). Todo valor exibido é
copiado do documento e leva o JSON Pointer em data-campo; nada é calculado aqui.

Uso: python3 -I gerar_proposta.py <documento.json> <saida.html> <titulo> [item-com-painel-aberto]
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any

A = "../../../../../design-system/adminlte-design-system/assets/sdqe/"
DOC: dict[str, Any] = {}

CLASS = {
    "adequado": ("success", "bi-check-circle-fill", "Adequado"),
    "atencao": ("warning", "bi-exclamation-triangle-fill", "Atenção"),
    "critico": ("danger", "bi-x-octagon-fill", "Crítico"),
    None: ("secondary", "bi-dash-circle", "Sem classificação"),
}
DISP = {
    "disponivel": ("bi-check2-circle", "Disponível"),
    "ausente": ("bi-cloud-slash", "Sem dados"),
    "incompleto": ("bi-hourglass-split", "Incompleto"),
    "invalido": ("bi-shield-x", "Inválido"),
    "nao_aplicavel": ("bi-dash-circle", "Não se aplica"),
}
ORIG = {
    "simulado": ("bi-cone-striped", "Simulado"),
    "real": ("bi-database-check", "Real"),
    "nao_declarada": ("bi-question-diamond", "Origem não declarada"),
    None: ("bi-question-diamond", "Origem não informada"),
}
CONF = [
    ("conforme", "Conformidade comprovada", "success", "bi-check-circle-fill"),
    ("indicio_conformidade", "Indício de conformidade", "info", "bi-flask"),
    ("conforme_parcial", "Conformidade parcial", "info", "bi-circle-half"),
    ("nao_conforme_confirmado", "Não conformidade confirmada", "danger", "bi-x-octagon-fill"),
    ("falha_em_investigacao", "Falha em investigação", "warning", "bi-search"),
    ("nao_verificado", "Não verificado", "secondary", "bi-question-circle"),
]
MUT = [
    ("killed", "Killed"),
    ("survived", "Survived"),
    ("invalid", "Invalid"),
    ("equivalent", "Equivalent"),
    ("indeterminate", "Indeterminado"),
    ("not_measured", "Não medido"),
    ("unclassified", "sem_classificacao"),
]
SEV = {"Critical": ("danger", "bi-x-octagon-fill"), "Warning": ("warning", "bi-exclamation-triangle-fill"), "Info": ("info", "bi-info-circle")}
SEM_MOTIVO = "motivo não disponibilizado no documento"
SEM_DETALHE = "Detalhe não disponibilizado no documento (contrato 1.0)."
INDISP = "não disponibilizado pela fonte"
VAZIA = "lista vazia na fonte"
SEM_MSG = "mensagem não disponibilizada no documento"


def e(x: Any) -> str:
    return html.escape("" if x is None else str(x), quote=True)


def campo(ptr: str, valor: Any, tag: str = "span", cls: str = "") -> str:
    shown = "N/A" if valor is None else ("true" if valor is True else "false" if valor is False else valor)
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c} data-campo="{e(ptr)}">{e(shown)}</{tag}>'


def v11() -> bool:
    return DOC.get("schema_version") == "1.1"


def det(it: dict[str, Any], b: str, chave: str, cls: str = "", mono: bool = False) -> str:
    """Campo do detail nos três casos do RF-000: indisponível, null e lista vazia nunca se confundem."""
    d = it.get("detail")
    if d is None:
        return f'<span class="text-body-secondary small">{e(SEM_DETALHE)}</span>'
    if chave in (d.get("unavailable_fields") or []):
        return f'<span class="text-body-secondary small fst-italic">{INDISP}</span>'
    if chave not in d:
        return '<span class="text-body-secondary" title="não se aplica ao tipo">—</span>'
    v = d[chave]
    m = " sdqe-mono" if mono else ""
    if isinstance(v, list):
        if not v:
            return f'<span class="text-body-secondary small fst-italic">{VAZIA}</span>'
        return "".join(
            f'<div class="small{m} text-break">{campo(f"{b}/detail/{chave}/{j}", x if not isinstance(x, dict) else json.dumps(x, ensure_ascii=False))}</div>'
            for j, x in enumerate(v)
        )
    if isinstance(v, dict):
        return f'<span class="small sdqe-mono text-break">{e(json.dumps(v, ensure_ascii=False))}</span>'
    return campo(f"{b}/detail/{chave}", v, "span", ((cls + m).strip() + (" sdqe-valor-na" if v is None else "")).strip())


def codigos(it: dict[str, Any], b: str, chave: str = "reasons") -> str:
    """Códigos de motivo com a mensagem do glossário do documento, quando ela existe."""
    glos = ((DOC.get("glossary") or {}).get("reasons")) or {}
    out = []
    for j, x in enumerate(it.get(chave) or []):
        msg = (
            f'<span class="d-block text-body-secondary">{campo(f"/glossary/reasons/{x}", glos[x])}</span>'
            if x in glos
            else f'<span class="d-block text-body-secondary fst-italic">{SEM_MSG}</span>'
        )
        out.append(f'<div class="small mb-1"><span class="badge bg-body-tertiary text-body border sdqe-mono">{campo(f"{b}/{chave}/{j}", x)}</span>{msg}</div>')
    return "".join(out) or '<span class="text-body-secondary">—</span>'


def selo(classification: str | None, ptr: str) -> str:
    cor, ic, txt = CLASS[classification]
    return (
        f'<span class="sdqe-selo text-{cor}-emphasis" data-estado-de="{e(ptr)}" data-estado="{e(classification)}">'
        f'<i class="bi {ic}" aria-hidden="true"></i>{txt}</span>'
    )


def marcadores(ind: dict[str, Any], base: str) -> str:
    ic, txt = DISP[ind["availability"]]
    out = [f'<span class="sdqe-marcador" data-estado-de="{base}/availability" data-estado="{e(ind["availability"])}"><i class="bi {ic}" aria-hidden="true"></i>{txt}</span>']
    if ind.get("freshness"):
        d = ind["freshness"] == "desatualizado"
        out.append(
            f'<span class="sdqe-marcador{" text-info-emphasis" if d else ""}" data-estado-de="{base}/freshness" data-estado="{e(ind["freshness"])}">'
            f'<i class="bi {"bi-clock-history" if d else "bi-clock"}" aria-hidden="true"></i>{"Desatualizado" if d else "Atual"}</span>'
        )
    ic, txt = ORIG[ind.get("data_origin")]
    out.append(f'<span class="sdqe-marcador" data-estado-de="{base}/data_origin" data-estado="{e(ind.get("data_origin"))}"><i class="bi {ic}" aria-hidden="true"></i>{txt}</span>')
    return '<div class="sdqe-marcadores mb-2">' + "".join(out) + "</div>"


def botao_ev(alvo: str, rotulo: str = "Evidência") -> str:
    return (
        f'<button type="button" class="btn btn-outline-secondary btn-sm py-0 text-nowrap" aria-haspopup="dialog" data-evidencia-de="{e(alvo)}">'
        f'<i class="bi bi-file-earmark-code" aria-hidden="true"></i> {rotulo}</button>'
    )


def botao_det(alvo: str) -> str:
    return (
        f'<button type="button" class="btn btn-outline-secondary btn-sm py-0 text-nowrap" aria-haspopup="dialog" data-detalhe-de="{e(alvo)}">'
        f'<i class="bi bi-layout-sidebar-inset-reverse" aria-hidden="true"></i> Detalhe</button>'
    )


def resumo(ind: dict[str, Any], base: str, sufixo: str) -> str:
    m = ind["metric"]
    cor = CLASS[ind["classification"]][0]
    valor = campo(f"{base}/metric/display", m["display"], "div", "sdqe-valor mt-2" + (" sdqe-valor-na" if m["value"] is None else ""))
    if m.get("inferred") or m.get("bounds"):
        valor = valor.replace('class="sdqe-valor', 'class="sdqe-inferido sdqe-valor', 1)
    linha = ""
    if m["value"] is not None:
        linha = (
            f'<div class="text-body-secondary small mb-2">{campo(base + "/metric/label", m["label"])}: '
            f'{campo(base + "/metric/numerator", m["numerator"])} de {campo(base + "/metric/denominator", m["denominator"])} {sufixo}</div>'
        )
    if m.get("bounds"):
        linha += f'<div class="small mb-2"><i class="bi bi-lightbulb" aria-hidden="true"></i> intervalo {campo(base + "/metric/bounds/low", m["bounds"]["low"])}–{campo(base + "/metric/bounds/high", m["bounds"]["high"])}</div>'
    motivo = ""
    if m["value"] is None:
        r = ind.get("availability_reason")
        motivo = (
            f'<p class="small mb-2"><span class="sdqe-mono">{campo(base + "/availability_reason/code", r["code"])}</span>: {campo(base + "/availability_reason/message", r["message"])}</p>'
            if r
            else f'<p class="small mb-2 sdqe-sem-motivo">{SEM_MOTIVO}</p>'
        )
    sec = ""
    for i, s in enumerate(ind.get("secondary_metrics") or []):
        b = f"{base}/secondary_metrics/{i}"
        sec += f'<div class="small">{campo(b + "/label", s["label"])}: <strong>{campo(b + "/display", s["display"])}</strong>{"" if s["value"] is not None else " (" + SEM_MOTIVO + ")"}</div>'
    mism = ""
    if ind.get("mismatched_inputs"):
        mism = '<div class="small mb-2">Entradas divergentes: ' + " ".join(
            f'<span class="badge bg-body-tertiary text-body border sdqe-mono">{campo(f"{base}/mismatched_inputs/{i}", x)}</span>' for i, x in enumerate(ind["mismatched_inputs"])
        ) + "</div>"
    ev = botao_ev(f"{base}/metric/evidence") if m.get("evidence") else ""
    src = ind.get("source")
    fonte = ""
    if src:
        fonte = f'<div class="small text-body-secondary mt-2">execução <span class="sdqe-mono">{campo(base + "/source/run_id", src["run_id"])}</span> · comando <span class="sdqe-mono">{campo(base + "/source/command", src["command"])}</span></div>'
    return (
        f'<div class="card card-outline card-{cor} h-100" data-estado-de="{base}/classification" data-estado="{e(ind["classification"])}">'
        f'<div class="card-header"><h3 class="card-title">Resumo</h3></div><div class="card-body">'
        f'{selo(ind["classification"], base + "/classification")}{valor}{linha}{motivo}{sec}{marcadores(ind, base)}{mism}{ev}{fonte}</div></div>'
    )


def contagens(ind: dict[str, Any], base: str, chaves: list[tuple[str, str]]) -> str:
    c = ind.get("counts") or {}
    if not c:
        return '<p class="small text-body-secondary">O documento não traz contagens para este indicador (<span class="sdqe-mono">counts = {}</span>).</p>'
    cel = "".join(
        f'<div class="col"><div class="border rounded p-2 h-100 bg-body"><div class="small text-body-secondary">{e(r)}</div>'
        f'<div class="fs-4 fw-semibold">{campo(f"{base}/counts/{k}", c.get(k))}</div><div class="small sdqe-mono text-body-secondary text-break">counts.{k}</div></div></div>'
        for k, r in chaves
        if k in c
    )
    faltam = [r for k, r in chaves if k not in c]
    if faltam and not v11():
        cel += "".join(
            f'<div class="col"><div class="border rounded p-2 h-100 bg-body"><div class="small text-body-secondary">{e(r)}</div>'
            f'<div class="small text-body-secondary">não disponibilizado no documento (contrato 1.0)</div></div></div>'
            for r in faltam
        )
    return f'<div class="row row-cols-2 row-cols-md-3 row-cols-xxl-4 g-2 mb-3">{cel}</div>'


def motivos(ind: dict[str, Any], base: str) -> str:
    rs = ind.get("reasons") or []
    lim = ind.get("limitations") or []
    if not rs and not lim:
        return '<p class="small text-body-secondary mb-0">O documento não traz motivos nem limitações para este indicador.</p>'
    li = ""
    for i, r in enumerate(rs):
        b = f"{base}/reasons/{i}"
        itens = " ".join(f'<span class="badge bg-body-tertiary text-body border sdqe-mono">{campo(f"{b}/items/{j}", x)}</span>' for j, x in enumerate(r.get("items") or []))
        ev = " " + botao_ev(b + "/evidence") if r.get("evidence") else ""
        li += f'<li class="mb-1"><span class="sdqe-mono fw-semibold">{campo(b + "/code", r["code"])}</span>: {campo(b + "/message", r["message"])} {itens}{ev}</li>'
    for i, x in enumerate(lim):
        li += f'<li class="mb-1"><i class="bi bi-exclamation-diamond" aria-hidden="true"></i> limitação <span class="sdqe-mono">{campo(f"{base}/limitations/{i}", x)}</span></li>'
    return f'<ul class="list-unstyled small mb-0">{li}</ul>'


def barra_filtros(sec: str, opcoes: list[str], rotulo_estado: str, ativo: list[str], busca: str = "", extra: str = "") -> str:
    ops = "".join(f'<option{" selected" if o in ativo else ""}>{e(o)}</option>' for o in ["Todos", *opcoes])
    return (
        f'<form class="row g-2 align-items-end mb-2" role="search" aria-label="Filtros de {e(sec)}">'
        f'<div class="col-md-4"><label class="form-label small mb-1" for="busca-{sec}">Pesquisar</label>'
        f'<div class="input-group input-group-sm"><span class="input-group-text"><i class="bi bi-search" aria-hidden="true"></i></span>'
        f'<input class="form-control" id="busca-{sec}" type="search" value="{e(busca)}" placeholder="ID, código, mensagem ou texto"></div></div>'
        f'<div class="col-md-2"><label class="form-label small mb-1" for="estado-{sec}">{e(rotulo_estado)}</label>'
        f'<select class="form-select form-select-sm" id="estado-{sec}">{ops}</select></div>{extra}'
        f'<div class="col-md-2"><label class="form-label small mb-1" for="ordem-{sec}">Ordenar</label>'
        f'<select class="form-select form-select-sm" id="ordem-{sec}"><option>Ordem do documento</option><option>ID ↑</option><option>ID ↓</option><option>Estado ↑</option><option>Estado ↓</option></select></div>'
        f'<div class="col-md-2"><a class="btn btn-outline-secondary btn-sm w-100" href="#/qualidade">Limpar filtros</a></div></form>'
    )


def vazio(texto: str, extra: str = "") -> str:
    return f'<div class="text-center text-body-secondary border rounded py-4 small"><i class="bi bi-inbox fs-3 d-block mb-1" aria-hidden="true"></i>{e(texto)}{extra}</div>'


def aviso(texto: str) -> str:
    return f'<div class="alert alert-secondary small py-2 d-flex gap-2" role="note"><i class="bi bi-info-circle" aria-hidden="true"></i><div>{e(texto)}</div></div>'


def grafico(gid: str, desc: str, base: str, ind: dict[str, Any], chaves: list[tuple[str, str]]) -> str:
    c = ind.get("counts") or {}
    ks = [(k, r) for k, r in chaves if k in c]
    if not ks:
        return ""
    dados = json.dumps({"rotulos": [r for _, r in ks], "valores": [c[k] for k, _ in ks]}, ensure_ascii=False)
    tab = "".join(f'<tr><th scope="row">{e(r)}</th><td>{campo(f"{base}/counts/{k}", c[k])}</td></tr>' for k, r in ks)
    return (
        f'<div class="card mb-3"><div class="card-header"><h3 class="card-title">{e(desc)}</h3></div><div class="card-body">'
        f'<div class="position-relative sdqe-grafico sdqe-grafico-rosca"><canvas id="{gid}" role="img" aria-label="{e(desc)}" data-proposta-grafico="{e(dados)}"></canvas></div>'
        f'<table class="visually-hidden"><caption>{e(desc)}</caption>{tab}</table></div></div>'
    )


def cabecalho_secao(sid: str, ind: dict[str, Any], base: str) -> str:
    outras = [("sq", "Specification Quality"), ("sc", "Specification Compliance"), ("cm", "Code Mutation")]
    links = " · ".join(f'<a href="#{k}">{t}</a>' for k, t in outras if k != sid)
    return (
        f'<div class="d-flex flex-wrap align-items-baseline gap-2 mb-3 border-bottom pb-2">'
        f'<h2 class="fs-4 mb-0 me-auto" id="titulo-{sid}">{campo(base + "/label", ind["label"])}</h2>'
        f'<span class="small">{links} · <a href="#/overview"><i class="bi bi-arrow-left" aria-hidden="true"></i> Voltar ao Overview</a></span></div>'
    )


def sec_quality() -> str:
    base = "/indicators/specification_quality"
    ind = DOC["indicators"]["specification_quality"]
    ev = {x["id"]: x for x in DOC["evidence"]}
    itens = list(enumerate(ind.get("items") or []))
    alertas = [(i, it) for i, it in itens if it["kind"] == "alerta"]
    bloqueados = [(i, it) for i, it in itens if it["kind"] == "criterio" and it["state"] == "bloqueado"]
    linhas = ""
    for i, it in alertas:
        if FILTRO_SEV and it["state"] != "Critical":
            continue
        b = f"{base}/items/{i}"
        cor, ic = SEV.get(it["state"], ("secondary", "bi-dash-circle"))
        d = it.get("detail") or {}
        rec = ""
        r = d.get("reclassification")
        if isinstance(r, dict):
            rec = (
                f'<span class="sdqe-marcador d-block mt-1"><i class="bi bi-person-check" aria-hidden="true"></i>Reclassificado por pessoa: '
                f'{campo(b + "/detail/reclassification/to", r.get("to"))} · {campo(b + "/detail/reclassification/by", r.get("by"))} · '
                f'{campo(b + "/detail/reclassification/on", r.get("on"), "span", "sdqe-mono")} · {campo(b + "/detail/reclassification/origin", r.get("origin"), "span", "sdqe-mono")}</span>'
            )
        if it.get("detail") is None:
            first = it["evidence"][0] if it.get("evidence") else None
            k = next((j for j, x in enumerate(DOC["evidence"]) if x["id"] == first), None)
            linha = campo(f"/evidence/{k}/line", ev[first].get("line")) if k is not None else "N/A"
            meio = f'<td colspan="5"><span class="text-body-secondary small">{e(SEM_DETALHE)}</span></td><td>{linha}</td><td>—</td>'
        else:
            meio = (
                f"<td>{det(it, b, 'code', mono=True)}</td><td>{det(it, b, 'source', mono=True)}</td><td>{det(it, b, 'requirement_id', mono=True)}</td>"
                f"<td>{det(it, b, 'criterion_id', mono=True)}</td><td>{det(it, b, 'obligation_id', mono=True) if d.get('type') == 'problema' else '<span class=\"text-body-secondary\">—</span>'}</td>"
                f"<td>{det(it, b, 'line')}</td><td class=\"small text-break\">{det(it, b, 'message')}</td>"
            )
        linhas += (
            f'<tr><td class="sdqe-mono">{campo(b + "/id", it["id"])}</td>'
            f'<td><span class="sdqe-selo text-{cor}-emphasis"><i class="bi {ic}" aria-hidden="true"></i>{campo(b + "/state", it["state"])}</span>{rec}</td>'
            f"{meio}<td>{botao_det(b)}</td></tr>"
        )
    sev_ativos = ["Critical"] if FILTRO_SEV else []
    cab = (
        '<thead><tr><th scope="col" aria-sort="none">ID</th><th scope="col">Severidade</th><th scope="col">Código</th><th scope="col">Canal</th>'
        '<th scope="col">Requisito</th><th scope="col">Critério</th><th scope="col">Obrigação</th><th scope="col">Linha</th><th scope="col">Mensagem</th><th scope="col">Detalhe</th></tr></thead>'
        if v11()
        else '<thead><tr><th scope="col" aria-sort="none">ID</th><th scope="col">Severidade</th><th scope="col" colspan="5">Código, canal, requisito, critério e mensagem</th><th scope="col">Linha</th><th scope="col">Mensagem</th><th scope="col">Detalhe</th></tr></thead>'
    )
    tabela = (
        ("" if v11() else aviso("O documento não traz a mensagem, o código nem o critério de cada alerta. O detalhe está no artefato de análise indicado na evidência."))
        + barra_filtros("sq", ["Critical", "Warning", "Info"], "Severidade", sev_ativos, extra=filtros_extra(alertas, "code", "Código", "codigo") + filtros_extra(alertas, "source", "Canal", "canal"))
        + '<div class="table-responsive"><table class="table table-sm table-hover align-middle mb-0"><caption class="visually-hidden">Alertas da spec</caption>'
        + cab
        + f"<tbody>{linhas}</tbody></table></div>"
        if alertas
        else vazio("O documento não traz alertas da spec.", f' <span class="d-block mt-1">counts.alerts = {campo(base + "/counts/alerts", (ind.get("counts") or {}).get("alerts"))}</span>' if "alerts" in (ind.get("counts") or {}) else "")
    )
    crit = next((r for r in ind.get("reasons") or [] if r["code"] == "critical"), None)
    crit_html = (
        " ".join(f'<span class="badge text-bg-danger sdqe-mono">{e(x)}</span>' for x in crit["items"])
        if crit
        else '<span class="text-body-secondary">nenhum motivo <span class="sdqe-mono">critical</span> no documento</span>'
    )
    bloq = (ind.get("counts") or {}).get("blocked")
    if v11():
        lista = (
            '<table class="table table-sm mb-0 mt-2"><caption class="visually-hidden">Critérios bloqueados</caption><thead><tr><th scope="col">Critério</th><th scope="col">Evidência</th></tr></thead><tbody>'
            + "".join(f'<tr><td class="sdqe-mono">{campo(f"{base}/items/{i}/id", it["id"])}</td><td>{botao_ev(f"{base}/items/{i}/evidence")}</td></tr>' for i, it in bloqueados)
            + "</tbody></table>"
            if bloqueados
            else '<p class="text-body-secondary mb-0 mt-2">O documento não traz critérios bloqueados.</p>'
        )
    else:
        lista = 'O documento não lista quais critérios estão bloqueados. A lista está no artefato de análise (ponteiro <span class="sdqe-mono">/blocked_criteria</span>).'
    return (
        f'<section id="sq" class="mb-5" aria-labelledby="titulo-sq">{cabecalho_secao("sq", ind, base)}'
        f'<div class="row g-3 mb-3"><div class="col-lg-4">{resumo(ind, base, "critérios prontos")}</div>'
        f'<div class="col-lg-8">{contagens(ind, base, [("criteria", "Critérios"), ("blocked", "Critérios bloqueados"), ("alerts", "Alertas"), ("critical", "Critical"), ("warning", "Warning"), ("info", "Info"), ("critical_problems", "Problemas Critical do motor")])}'
        f'<div class="row g-2"><div class="col-md-6"><div class="card h-100"><div class="card-header"><h3 class="card-title fs-6">Alertas Critical: critérios citados</h3></div><div class="card-body small">{crit_html}</div></div></div>'
        f'<div class="col-md-6"><div class="card h-100"><div class="card-header"><h3 class="card-title fs-6">Critérios bloqueados</h3></div><div class="card-body small">'
        f'<div class="fs-4 fw-semibold">{campo(base + "/counts/blocked", bloq) if bloq is not None else "N/A"}</div>{lista}</div></div></div>'
        f'<div class="col-12"><div class="card"><div class="card-header"><h3 class="card-title fs-6">Ambiguidades e inconsistências</h3></div><div class="card-body small">'
        f'<span class="sdqe-valor-na fw-semibold">N/A</span> · categoria do alerta não disponibilizada no documento{" · filtre a tabela por código" if v11() else ""}</div></div></div></div></div></div>'
        f'<div class="card mb-3"><div class="card-header"><h3 class="card-title">Motivos e limitações</h3></div><div class="card-body">{motivos(ind, base)}</div></div>'
        f'<div class="card"><div class="card-header"><h3 class="card-title">Alertas da spec</h3></div><div class="card-body">{tabela}</div></div></section>'
    )


def filtros_extra(itens: list[tuple[int, dict[str, Any]]], chave: str, rotulo: str, hid: str) -> str:
    """Opções = valores distintos do detail, na ordem do documento; sem contagem por opção."""
    if not v11():
        return ""
    vistos: list[str] = []
    for _, it in itens:
        v = (it.get("detail") or {}).get(chave)
        if isinstance(v, str) and v not in vistos:
            vistos.append(v)
    ops = "".join(f"<option>{e(o)}</option>" for o in ["Todos", *vistos])
    return f'<div class="col-md-2"><label class="form-label small mb-1" for="{hid}">{e(rotulo)}</label><select class="form-select form-select-sm" id="{hid}">{ops}</select></div>'


def sec_compliance() -> str:
    base = "/indicators/specification_compliance"
    ind = DOC["indicators"]["specification_compliance"]
    rot = {k: (r, c, i) for k, r, c, i in CONF}
    linhas = ""
    for i, it in enumerate(ind.get("items") or []):
        r, cor, ic = rot.get(it["state"], (it["state"], "secondary", "bi-dash-circle"))
        b = f"{base}/items/{i}"
        inf = set(it.get("inferred_fields") or [])

        def cel(k: str, it: dict[str, Any] = it, b: str = b, inf: set[str] = inf) -> str:
            v = it.get(k)
            cls = "sdqe-inferido" if k in inf else ("sdqe-valor-na" if v is None else "")
            return f"<td>{campo(f'{b}/{k}', v, 'span', cls)}</td>"

        d = it.get("detail")
        if d is None:
            extra = f'<td colspan="3"><span class="text-body-secondary small">{e(SEM_DETALHE)}</span></td>'
        else:
            testes = d.get("tests")
            if "tests" in (d.get("unavailable_fields") or []):
                t_html = f'<span class="text-body-secondary small fst-italic">{INDISP}</span>'
            elif not testes:
                t_html = f'<span class="text-body-secondary small fst-italic">{VAZIA}</span>'
            else:
                t_html = "".join(
                    f'<div class="small text-break"><span class="sdqe-mono">{campo(f"{b}/detail/tests/{j}/name", t.get("name"))}</span> · {campo(f"{b}/detail/tests/{j}/outcome", t.get("outcome"))}</div>'
                    for j, t in enumerate(testes)
                )
            texto = d.get("text")
            t_txt = (
                f'<span class="small text-break">{campo(b + "/detail/text", texto)}</span>'
                if isinstance(texto, str)
                else det(it, b, "text")
            )
            exc = '<div class="small text-warning-emphasis">Liberado por exceção humana: não é comprovação de conformidade.</div>' if d.get("exception") is True else ""
            extra = f"<td>{det(it, b, 'requirement_id', mono=True)}</td><td>{t_txt}{exc}</td><td>{t_html}</td>"
        linhas += (
            f'<tr><td class="sdqe-mono">{campo(b + "/id", it["id"])}</td>{extra}'
            f'<td><span class="sdqe-selo text-{cor}-emphasis" data-estado-de="{b}/state" data-estado="{e(it["state"])}"><i class="bi {ic}" aria-hidden="true"></i>{e(r)}</span></td>'
            f'{cel("evidence_level")}{cel("origin")}{cel("probable_origin")}{cel("confirmed_origin")}<td>{codigos(it, b)}</td><td>{botao_det(b)}</td></tr>'
        )
    tabela = (
        barra_filtros("sc", [r for _, r, _, _ in CONF], "Estado", [])
        + '<div class="table-responsive"><table class="table table-sm table-hover align-middle mb-0"><caption class="visually-hidden">Critérios e estado de conformidade</caption>'
        + '<thead><tr><th scope="col" aria-sort="ascending">Critério</th><th scope="col">Requisito</th><th scope="col">Texto</th><th scope="col">Testes</th><th scope="col">Estado</th><th scope="col">Nível de evidência</th><th scope="col">Origem</th><th scope="col">Origem provável</th><th scope="col">Origem confirmada</th><th scope="col">Motivos</th><th scope="col">Detalhe</th></tr></thead>'
        + f"<tbody>{linhas}</tbody></table></div>"
        if ind.get("items")
        else vazio("O documento não traz itens para este indicador.")
    )
    hist = ""
    for i, h in enumerate(ind.get("critical_history") or []):
        b = f"{base}/critical_history/{i}"
        hist += (
            f'<li class="mb-1"><span class="sdqe-mono">{campo(b + "/run_id", h["run_id"])}</span> · {campo(b + "/finished_at", h["finished_at"], "span", "sdqe-mono")} · '
            + " ".join(f'<span class="badge bg-body-tertiary text-body border sdqe-mono">{campo(f"{b}/items/{j}", x)}</span>' for j, x in enumerate(h["items"]))
            + (" · <strong>resolvido</strong>" if h["resolved"] else ' · <span class="text-danger-emphasis">não resolvido</span>')
            + "</li>"
        )
    hist_html = f'<ul class="list-unstyled small mb-0">{hist}</ul>' if hist else '<p class="small text-body-secondary mb-0">O documento não traz histórico de Critical para este indicador.</p>'
    return (
        f'<section id="sc" class="mb-5" aria-labelledby="titulo-sc">{cabecalho_secao("sc", ind, base)}'
        f'<div class="row g-3 mb-3"><div class="col-lg-4">{resumo(ind, base, "critérios")}</div><div class="col-lg-8">'
        f'{contagens(ind, base, [(k, r) for k, r, _, _ in CONF] + [("total", "Total")])}'
        f'{grafico("grafico-sc", "Critérios por estado de conformidade", base, ind, [(k, r) for k, r, _, _ in CONF])}</div></div>'
        f'<div class="row g-3 mb-3"><div class="col-lg-6"><div class="card h-100"><div class="card-header"><h3 class="card-title">Motivos e limitações</h3></div><div class="card-body">{motivos(ind, base)}</div></div></div>'
        f'<div class="col-lg-6"><div class="card h-100"><div class="card-header"><h3 class="card-title">Histórico de Critical</h3></div><div class="card-body">{hist_html}</div></div></div></div>'
        f'<div class="card"><div class="card-header"><h3 class="card-title">Critérios</h3></div><div class="card-body">{tabela}</div></div></section>'
    )


def por_operador(ind: dict[str, Any], base: str) -> str:
    bd = (ind.get("breakdown") or {}).get("by_operator")
    corpo = ""
    if not v11():
        corpo = f'<p class="small text-body-secondary mb-0">{e(SEM_DETALHE)}</p>'
    elif not bd:
        corpo = '<p class="small text-body-secondary mb-0">O documento não traz estados por operador.</p>'
    else:
        cab = "".join(f'<th scope="col" class="text-end">{e(r)}</th>' for _, r in MUT) + '<th scope="col" class="text-end">Total</th>'
        lin = ""
        for op, c in bd.items():
            b = f"{base}/breakdown/by_operator/{op}"
            lin += f'<tr><th scope="row" class="sdqe-mono fw-normal">{e(op)}</th>' + "".join(
                f'<td class="text-end">{campo(f"{b}/{k}", c.get(k))}</td>' for k, _ in [*MUT, ("total", "")]
            ) + "</tr>"
        corpo = f'<div class="table-responsive"><table class="table table-sm mb-0"><caption class="visually-hidden">Estados por operador</caption><thead><tr><th scope="col">Operador</th>{cab}</tr></thead><tbody>{lin}</tbody></table></div>'
    return f'<div class="card mb-3"><div class="card-header"><h3 class="card-title">Estados por operador</h3></div><div class="card-body">{corpo}</div></div>'


def sec_mutation() -> str:
    base = "/indicators/code_mutation_score"
    ind = DOC["indicators"]["code_mutation_score"]
    itens = list(enumerate(ind.get("items") or []))
    linhas = ""
    for i, it in itens:
        if FILTRO_SURV and it["state"] != "Survived":
            continue
        b = f"{base}/items/{i}"
        sobre = it["state"] == "Survived"
        nota = '<div class="small text-warning-emphasis">Possível lacuna nos testes — requer investigação</div>' if sobre else ""
        d = it.get("detail")
        if d is None:
            meio = f'<td colspan="5"><span class="text-body-secondary small">{e(SEM_DETALHE)}</span></td>'
        else:
            local = f'{det(it, b, "file", mono=True)}<span class="small">:{det(it, b, "line")}:{det(it, b, "column")}</span>'
            meio = (
                f"<td>{det(it, b, 'operator', mono=True)}</td><td class=\"small text-break\">{local}</td>"
                f"<td><code>{det(it, b, 'original')}</code></td><td><code>{det(it, b, 'replacement')}</code></td>"
                f"<td>{det(it, b, 'killing_tests', mono=True)}</td>"
            )
        linhas += (
            f'<tr><td class="sdqe-mono small text-break">{campo(b + "/id", it["id"])}</td>{meio}'
            f'<td><span class="sdqe-selo{" text-warning-emphasis" if sobre else ""}" data-estado-de="{b}/state" data-estado="{e(it["state"])}">'
            f'<i class="bi {"bi-search" if sobre else "bi-check2"}" aria-hidden="true"></i>{campo(b + "/state", it["state"])}</span>{nota}</td>'
            f"<td>{botao_det(b)}</td></tr>"
        )
    tabela = (
        ("" if v11() else aviso("O documento não traz o operador de cada mutante; o identificador é mostrado como gravado pelo núcleo."))
        + barra_filtros("cm", [r for _, r in MUT], "Estado", ["Survived"] if FILTRO_SURV else [], extra=filtros_extra(itens, "operator", "Operador", "operador"))
        + '<div class="table-responsive"><table class="table table-sm table-hover align-middle mb-0"><caption class="visually-hidden">Mutantes de código</caption>'
        + '<thead><tr><th scope="col" aria-sort="none">Mutante</th><th scope="col">Operador</th><th scope="col">Local</th><th scope="col">Original</th><th scope="col">Mutado</th><th scope="col">Testes que detectaram</th><th scope="col">Estado</th><th scope="col">Detalhe</th></tr></thead>'
        + f"<tbody>{linhas}</tbody></table></div>"
        if ind.get("items")
        else vazio("O documento não traz itens para este indicador.")
    )
    return (
        f'<section id="cm" class="mb-5" aria-labelledby="titulo-cm">{cabecalho_secao("cm", ind, base)}'
        f'<div class="row g-3 mb-3"><div class="col-lg-4">{resumo(ind, base, "mutantes pontuáveis mortos")}</div><div class="col-lg-8">'
        f'{contagens(ind, base, MUT + [("total", "Total")])}{grafico("grafico-cm", "Mutantes por estado", base, ind, MUT)}</div></div>'
        f'{por_operador(ind, base)}'
        f'<div class="card mb-3"><div class="card-header"><h3 class="card-title">Motivos e limitações</h3></div><div class="card-body">{motivos(ind, base)}</div></div>'
        f'<div class="card"><div class="card-header"><h3 class="card-title">Mutantes</h3></div><div class="card-body">{tabela}</div></div></section>'
    )


def bloco_evidencia(eid: str) -> str:
    evs = {x["id"]: (k, x) for k, x in enumerate(DOC["evidence"])}
    arts = {x["id"]: (k, x) for k, x in enumerate(DOC["artifacts"])}
    if eid not in evs:
        return f'<div class="alert alert-warning small">Referência quebrada: <span class="sdqe-mono">{e(eid)}</span></div>'
    k, ev = evs[eid]
    b = f"/evidence/{k}"
    art = arts.get(ev["artifact"])
    if art:
        ka, a = art
        ab = f"/artifacts/{ka}"
        arte = (
            f'<dt>kind</dt><dd>{campo(ab + "/kind", a["kind"], "span", "sdqe-mono")}</dd><dt>run_id</dt><dd>{campo(ab + "/run_id", a["run_id"], "span", "sdqe-mono")}</dd>'
            f'<dt>path</dt><dd>{campo(ab + "/path", a["path"], "span", "sdqe-mono text-break")}</dd><dt>sha256</dt><dd>{campo(ab + "/sha256", a["sha256"], "span", "sdqe-mono text-break small")}</dd>'
        )
    else:
        arte = '<dt>artefato</dt><dd class="text-warning-emphasis">Artefato não encontrado no documento</dd>'
    exc = ev.get("excerpt")
    exc_html = (
        f'<pre class="sdqe-mono small mb-0 text-wrap text-break">{campo(b + "/excerpt", exc)}</pre>'
        if exc is not None
        else '<span class="text-body-secondary">trecho não disponibilizado no documento</span>'
    )
    return (
        f'<div class="card mb-2"><div class="card-body small"><dl class="row mb-0 sdqe-evidencia">'
        f'<dt>evidência</dt><dd>{campo(b + "/id", ev["id"], "span", "sdqe-mono")}</dd><dt>artifact</dt><dd>{campo(b + "/artifact", ev["artifact"], "span", "sdqe-mono")}</dd>{arte}'
        f'<dt>pointer</dt><dd>{campo(b + "/pointer", ev["pointer"], "span", "sdqe-mono")}</dd><dt>line</dt><dd>{campo(b + "/line", ev.get("line"))}</dd>'
        f"<dt>excerpt</dt><dd>{exc_html}</dd></dl></div></div>"
    )


def valor_entrada(ptr: str, v: Any) -> str:
    if isinstance(v, list):
        if not v:
            return f'<span class="text-body-secondary fst-italic">{VAZIA}</span>'
        return " ".join(f'<span class="badge bg-body-tertiary text-body border sdqe-mono">{campo(f"{ptr}/{n}", x)}</span>' for n, x in enumerate(v))
    if isinstance(v, dict):
        return f'<span class="sdqe-mono text-break">{e(json.dumps(v, ensure_ascii=False))}</span>'
    return campo(ptr, v, "span", "sdqe-mono text-break" + (" sdqe-valor-na" if v is None else ""))


def entradas(it: dict[str, Any], b: str, nome: str, titulo: str) -> str:
    d = it.get("detail") or {}
    if nome in (d.get("unavailable_fields") or []):
        return f'<h4 class="fs-6 mt-3">{e(titulo)}</h4><p class="small text-body-secondary fst-italic">{INDISP}</p>'
    if nome not in d:
        return ""
    lst = d[nome]
    if not lst:
        return f'<h4 class="fs-6 mt-3">{e(titulo)}</h4><p class="small text-body-secondary fst-italic">{VAZIA}</p>'
    usadas, hist = "", ""
    for j, x in enumerate(lst):
        eb = f"{b}/detail/{nome}/{j}"
        campos = "".join(
            f"<dt>{e(k)}</dt><dd>{valor_entrada(f'{eb}/{k}', v)}</dd>" for k, v in x.items() if k not in ("evidence", "used_for_state")
        )
        evid = "".join(bloco_evidencia(eid) for eid in x.get("evidence") or [])
        card = f'<div class="card mb-2"><div class="card-body small"><dl class="row mb-1 sdqe-evidencia">{campos}</dl>{evid}</div></div>'
        if x.get("used_for_state") is True:
            usadas += card
        else:
            hist += card
    out = f'<h4 class="fs-6 mt-3">{e(titulo)}</h4>'
    if usadas:
        out += f'<p class="small mb-1"><i class="bi bi-check2-square" aria-hidden="true"></i> usada no estado</p>{usadas}'
    if hist:
        out += f'<p class="small mb-1 text-body-secondary"><i class="bi bi-clock-history" aria-hidden="true"></i> Histórico (não usado no estado)</p>{hist}'
    return out


def painel(item_ptr: str | None) -> str:
    if not item_ptr:
        return ""
    node: Any = DOC
    for p in item_ptr.strip("/").split("/"):
        node = node[int(p)] if isinstance(node, list) else node[p]
    d = node.get("detail")
    corpo = ""
    if d is None:
        corpo += f'<div class="alert alert-secondary small py-2" role="note">{e(SEM_DETALHE)}</div>'
        corpo += '<h3 class="fs-6">Evidências do item</h3>' + "".join(bloco_evidencia(x) for x in node.get("evidence") or [])
    else:
        for s_ in d.get("sources") or []:
            campos = ""
            for f in s_.get("fields") or []:
                v = d.get(f)
                if isinstance(v, list) and not v:
                    val = f'<span class="text-body-secondary fst-italic">{VAZIA}</span>'
                elif isinstance(v, (list, dict)):
                    val = f'<pre class="sdqe-mono small mb-0 text-wrap text-break">{e(json.dumps(v, ensure_ascii=False, indent=1))}</pre>'
                else:
                    val = campo(f"{item_ptr}/detail/{f}", v, "span", "text-break" + (" sdqe-valor-na" if v is None else ""))
                campos += f'<dt class="sdqe-mono">{e(f)}</dt><dd>{val}</dd>'
            corpo += (
                f'<h3 class="fs-6 mt-2">Fonte: <span class="sdqe-mono">{e(s_.get("role"))}</span></h3>'
                f'<dl class="row small mb-2 sdqe-evidencia">{campos}</dl>'
                + "".join(bloco_evidencia(x) for x in s_.get("evidence") or [])
            )
        ind_ = d.get("unavailable_fields") or []
        if ind_:
            corpo += (
                '<h3 class="fs-6 mt-3">Não disponibilizado pela fonte</h3><p class="small">'
                + " ".join(f'<span class="badge bg-body-tertiary text-body border sdqe-mono">{e(x)}</span>' for x in ind_)
                + "</p>"
            )
        corpo += entradas(node, item_ptr, "failure_reviews", "Revisões de falha")
        corpo += entradas(node, item_ptr, "traceability", "Rastreabilidade")
    titulo = node.get("id", item_ptr)
    return (
        f'<div class="offcanvas offcanvas-end show w-50" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="painel-titulo">'
        f'<div class="offcanvas-header border-bottom"><h2 class="offcanvas-title fs-5" id="painel-titulo">Detalhe de <span class="sdqe-mono">{e(titulo)}</span></h2>'
        f'<button type="button" class="btn-close" aria-label="Fechar"></button></div>'
        f'<div class="offcanvas-body"><p class="small text-body-secondary">Valores copiados do documento, agrupados pela fonte de cada campo. Hash registrado pelo núcleo; o painel não verificou o arquivo.</p>{corpo}</div></div>'
        f'<div class="offcanvas-backdrop fade show"></div>'
    )



FILTRO_SEV = False
FILTRO_SURV = False


def main() -> None:
    global DOC, FILTRO_SEV, FILTRO_SURV
    src, out, titulo = sys.argv[1], sys.argv[2], sys.argv[3]
    item = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None
    secoes = sys.argv[5].split(",") if len(sys.argv) > 5 and sys.argv[5] else ["sq", "sc", "cm"]
    filtros = sys.argv[6] if len(sys.argv) > 6 else ""
    FILTRO_SEV = "severidade=Critical" in filtros
    FILTRO_SURV = "estado=Survived" in filtros
    DOC = json.loads(Path(src).read_text(encoding="utf-8"))
    shell = Path("design-system/adminlte-design-system/assets/sdqe/index.html").read_text(encoding="utf-8")
    ini, fim = shell.index('<main class="app-main">'), shell.index("</main>") + len("</main>")
    head = shell[:ini].replace('href="./', f'href="{A}').replace('src="./', f'src="{A}')
    head = head.replace('<title>SDQE · Overview (proposta M2, dados simulados)</title>', f"<title>SDQE · Quality Report (proposta M4.1 v2) · {e(titulo)}</title>")
    head = head.replace('<a href="#/overview" class="nav-link active" aria-current="page">', '<a href="#/overview" class="nav-link">')
    head = head.replace('<a href="#/qualidade" class="nav-link">', '<a href="#/qualidade" class="nav-link active" aria-current="page">')
    o = DOC["project"]["data_origin"]
    if o != "simulado":
        ini_s = head.index('<span class="sdqe-selo text-warning-emphasis">')
        fim_s = head.index("</span>", head.index('data-campo="/project/data_origin"')) + len("</span>")
        fim_s = head.index("</span>", fim_s) + len("</span>")
        ic, txt = ORIG[o]
        head = head[:ini_s] + f'<span class="sdqe-selo"><i class="bi {ic}" aria-hidden="true"></i>{campo("/project/data_origin", o)}</span>' + head[fim_s:]
    tail = shell[fim:].replace('src="./', f'src="{A}')
    tail = tail.replace("Proposta visual do M2 · dados simulados", "Proposta visual do M4.1 v2 · esboço estático para aprovação")
    tail = tail.replace(f'<script src="{A}dados/dados.js"></script>\n', "").replace(f'<script src="{A}js/overview.js"></script>', '<script src="./graficos-proposta.js"></script>')
    origem = DOC["project"]["data_origin"]
    faixa = (
        '<div class="sdqe-faixa-simulado d-flex gap-3 align-items-start p-3 mb-3" role="note"><i class="bi bi-cone-striped fs-3" aria-hidden="true"></i>'
        f'<div><strong>Dados simulados.</strong> <span class="sdqe-mono">project.data_origin</span> = {campo("/project/data_origin", origem, "span", "sdqe-mono")}.</div></div>'
        if origem == "simulado"
        else f'<div class="alert alert-light border small" role="note"><i class="bi bi-question-diamond" aria-hidden="true"></i> Origem dos dados: {campo("/project/data_origin", origem, "span", "sdqe-mono")}</div>'
    )
    hashq = "#/qualidade" + (f"?{filtros}" if filtros else "")
    ign = ""
    corpo = {"sq": sec_quality, "sc": sec_compliance, "cm": sec_mutation}
    main_html = (
        '<main class="app-main"><div class="app-content-header"><div class="container-fluid"><div class="row"><div class="col-sm-7">'
        '<h1 class="mb-0 fs-3">Quality Report</h1><p class="text-body-secondary mb-0 small">'
        f'Dados até {campo("/as_of", DOC["as_of"], "span", "sdqe-mono")} · gerado por {campo("/generator/name", DOC["generator"]["name"])} {campo("/generator/version", DOC["generator"]["version"])}'
        f' · contrato {campo("/indicators_version", DOC["indicators_version"], "span", "sdqe-mono")} {campo("/schema_version", DOC["schema_version"], "span", "sdqe-mono")}</p></div>'
        '<div class="col-sm-5"><nav aria-label="breadcrumb"><ol class="breadcrumb float-sm-end"><li class="breadcrumb-item"><a href="#/overview">SDQE</a></li>'
        '<li class="breadcrumb-item active" aria-current="page">Quality Report</li></ol></nav></div></div></div></div>'
        f'<div class="app-content"><div class="container-fluid">{faixa}'
        f'<div class="small text-body-secondary mb-3">Endereço desta visão: <span class="sdqe-mono">{e(hashq)}</span>{ign}</div>'
        '<nav class="nav nav-pills mb-4 gap-1" aria-label="Seções do relatório">'
        + "".join(
            f'<a class="nav-link{" active" if k in secoes else " disabled"}" href="#{k}">{t}</a>'
            for k, t in [("sq", "Specification Quality"), ("sc", "Specification Compliance"), ("cm", "Code Mutation")]
        )
        + "</nav>"
        + "".join(corpo[k]() for k in secoes)
        + "</div></div></main>"
    )
    Path(out).write_text(head + main_html + painel(item) + tail, encoding="utf-8")


if __name__ == "__main__":
    main()

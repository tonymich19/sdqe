"""Leitura determinística do texto de um critério (REQ-06, REQ-08, REQ-14, REQ-15).

Tudo aqui é conferência literal: localizar trechos, separar a condição comum do resultado,
achar as partes materiais (verbos de obrigação) e os marcadores lógicos que não podem se perder.
Nada aqui interpreta o significado do critério.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sdqe.contracts.models import ConditionKind

_I = re.IGNORECASE

_CONDITION_START = re.compile(
    r"^\s*(ao|aos|à|às|quando|se|dado|dada|dados|dadas|com|caso|após|apos|antes|depois|"
    r"durante|given|when|if|after|before|upon|on|with|once)\b",
    _I,
)
_THEN = re.compile(r"\b(então|entao|then)\b", _I)
_MODAL = re.compile(
    r"\b((n[ãa]o|nunca|jamais)\s+)?(deve|devem|deverá|deverão|precisa|precisam|pode|podem|"
    r"poderá|poderão|must|should|shall|cannot|can't|will|may)\b",
    _I,
)
_PASSIVE = re.compile(
    r"\b(é|são|será|serão|fica|ficam|ficará|ficarão|está|estão|is|are|becomes)\s+"
    r"(\w+(ad[oa]s?|id[oa]s?|ed)|exibid\w*|aceit[oa]s?|grátis|gratuit[oa]s?)\b",
    _I,
)
_LOGICAL = re.compile(
    r"(?<!\w)(n[ãa]o|nunca|nenhum|nenhuma|jamais|todos|todas|cada|qualquer|pelo menos|"
    r"no m[íi]nimo|no m[áa]ximo|at[ée]|antes|depois|ap[óo]s|exceto|salvo|a menos que|somente|"
    r"apenas|mais de|menos de|maior|menor|not|never|none|all|every|each|any|at least|at most|"
    r"before|after|within|unless|except|only|more than|less than)(?!\w)|[<>]=?|≤|≥",
    _I,
)
_NOT_APPLICABLE = re.compile(
    r"\[\s*(n[ãa]o\s+aplic[áa]vel|cancelado)\s*(?::\s*([^\]]*?))?\s*\]", _I
)
_ASYNC = re.compile(
    r"\b(processo agendado|tarefa agendada|job agendado|rotina agendada|de forma assíncrona|"
    r"assincronamente|em segundo plano|em background|asynchronous(ly)?|background job|"
    r"processamento (noturno|di[áa]rio|agendado|em lote)|rotina (noturna|di[áa]ria)|em lote|"
    r"batch|cron|scheduled (job|task|process))\b",
    _I,
)
_WINDOW = re.compile(
    r"\b(em até|dentro de|no máximo em|within|in up to|em no máximo)\s+\d+([.,]\d+)?\s*"
    r"(milissegundos?|ms|segundos?|s|minutos?|min|horas?|h|dias?|seconds?|minutes?|hours?|"
    r"days?)\b",
    _I,
)
# Necessidades operacionais (REQ-23): o que a execução precisa controlar. Só a necessidade sai
# do texto; se o ambiente tem a capacidade, a spec não diz.
_CLOCK = re.compile(
    r"\b(\d+([.,]\d+)?\s*(milissegundos?|segundos?|minutos?|horas?|dias?|semanas?|meses|"
    r"m[êe]s|anos?|seconds?|minutes?|hours?|days?|weeks?|months?|years?)|expir\w*|vencid\w*|"
    r"expires?|expired)\b",
    _I,
)
_EXTERNAL = re.compile(
    r"\b(fora do ar|indispon[íi]ve(l|is)|offline|sem conex[ãa]o|tempo esgotado|timeout|"
    r"n[ãa]o responde\w*|falha (d[oa]|n[oa]) (servi[çc]o|servidor|gateway|integra[çc][ãa]o|"
    r"provedor|api)\w*|is down|unavailable)\b",
    _I,
)
_NUMBER = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?![\w])")
_QUOTED = re.compile(r"\"([^\"]+)\"|'([^']+)'|“([^”]+)”|‘([^’]+)’")
_CODE = re.compile(r"\b[A-Z][A-Z0-9_]{2,}\b")

Span = tuple[int, int]

# RC-02: verbo coordenado a um verbo de obrigação já escrito ("deve exibir X e gravar Y").
_COORDINATED = re.compile(r"(?:\s+e\s+|\s+and\s+|,\s*)((?:n[ãa]o\s+)?\w{3,}(?:ar|er|ir))$", _I)
_NOT_VERBS = {"lugar", "mulher", "colher", "prazer", "poder", "dever", "familiar", "similar"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def locate(text: str, excerpt: str) -> Span | None:
    """Posição do trecho no texto, com espaços e maiúsculas tolerados; nada além disso."""
    words = norm(excerpt).rstrip(".;:,").split(" ")
    if not words or words == [""]:
        return None
    m = re.search(r"\s+".join(re.escape(w) for w in words), text, _I)
    return (m.start(), m.end()) if m else None


@dataclass(frozen=True)
class CriterionText:
    text: str
    condition: Span | None
    anchors: tuple[int, ...]
    markers: tuple[tuple[int, str], ...]

    @property
    def condition_text(self) -> str | None:
        if self.condition is None:
            return None
        return self.text[self.condition[0] : self.condition[1]]

    def result_start(self) -> int:
        if self.condition is None:
            return _first_word(self.text, 0)
        return _first_word(self.text, self.condition[1])


def _first_word(text: str, start: int) -> int:
    m = re.compile(r"\w").search(text, start)
    return m.start() if m else len(text)


def strip_not_applicable(text: str) -> str:
    return norm(_NOT_APPLICABLE.sub(" ", text))


def read_criterion(text: str) -> CriterionText:
    """Separa a condição comum, os pontos materiais do resultado e os marcadores lógicos."""
    condition: Span | None = None
    if _CONDITION_START.match(text):
        then = _THEN.search(text)
        if then:
            end = then.start()
        else:
            modal = _MODAL.search(text) or _PASSIVE.search(text)
            cut = text.rfind(",", 0, modal.start()) if modal else text.find(",")
            end = cut if cut > 0 else -1
        if end > 0:
            cond = text[:end].rstrip(" ,;")
            start = len(cond) - len(cond.lstrip())
            condition = (start, len(cond))
    result_from = condition[1] if condition else 0
    anchors: set[int] = set()
    for rx in (_MODAL, _PASSIVE):
        anchors |= {m.start() for m in rx.finditer(text, result_from)}
    if not anchors:
        # Sem verbo de obrigação reconhecível ("então o frete é grátis"): o próprio início do
        # resultado é a parte material que alguma obrigação precisa cobrir.
        then = _THEN.search(text)
        anchors.add(_first_word(text, then.end() if then else result_from))
    markers = tuple((m.start(), m.group(0)) for m in _LOGICAL.finditer(text, result_from))
    return CriterionText(
        text=text,
        condition=condition,
        anchors=tuple(sorted(a for a in anchors if a < len(text))),
        markers=markers,
    )


def not_applicable_mark(text: str) -> tuple[bool, str | None]:
    m = _NOT_APPLICABLE.search(text)
    if m is None:
        return False, None
    reason = (m.group(2) or "").strip()
    return True, reason or None


def is_asynchronous(text: str) -> bool:
    return _ASYNC.search(text) is not None


def has_window(text: str) -> bool:
    return _WINDOW.search(text) is not None


def literals(text: str) -> list[str]:
    """Valores que um resultado esperado só pode ter se estiverem escritos numa fonte."""
    out = [m.group(0) for m in _NUMBER.finditer(text)]
    out += [next(g for g in m.groups() if g) for m in _QUOTED.finditer(text)]
    out += [m.group(0) for m in _CODE.finditer(text)]
    return out


def literal_in(literal: str, corpus: str) -> bool:
    if _NUMBER.fullmatch(literal):
        return re.search(rf"(?<![\d]){re.escape(literal)}(?![\d])", corpus) is not None
    if _CODE.fullmatch(literal):
        return re.search(rf"\b{re.escape(literal)}\b", corpus) is not None
    return norm(literal).casefold() in norm(corpus).casefold()


def coordinated_verb(text: str, start: int, end: int) -> bool:
    """O trecho começa num infinitivo ou particípio coordenado a um verbo de obrigação.

    Aceita "gravar o registro" em "deve exibir a mensagem e gravar o registro": o verbo de
    obrigação ("deve") vale para os dois. Não serve para cobrir partes sem dono (REQ-06.5).
    """
    first = re.match(r"\s*((?:n[ãa]o\s+)?\w+)", text[start:end], _I)
    if first is None:
        return False
    word = first.group(1).split()[-1].casefold()
    infinitive = re.search(r"\w{2,}(ar|er|ir)$", word, _I) is not None
    participle = re.search(r"\w{2,}(ad|id)[oa]s?$", word, _I) is not None
    if word in _NOT_VERBS or not (infinitive or participle):
        return False
    before = text[:start]
    sentence = re.split(r"[.;:]", before)[-1]
    if _MODAL.search(sentence) is None:
        return False
    if infinitive:
        return _COORDINATED.search(before + first.group(1)) is not None
    # "deve ser recusada e não gravada": o particípio herda o "deve ser" da mesma frase
    joined = re.search(r"(?:\s+e\s+|\s+and\s+|,\s*)$", before) is not None
    return joined and re.search(r"\b(ser|ficar|estar|be)\b", sentence, _I) is not None


def operational_needs(text: str) -> list[tuple[str, str]]:
    """(tipo, trecho literal) das necessidades operacionais escritas no texto (REQ-23)."""
    out: list[tuple[str, str]] = []
    for kind, rx in (
        ("controle_de_relogio", _CLOCK),
        ("controle_de_processo_externo", _EXTERNAL),
        ("simulacao_de_eventos", _ASYNC),
    ):
        for m in rx.finditer(text):
            if (kind, m.group(0)) not in out:
                out.append((kind, m.group(0)))
    return out


# Propriedade atômica (G2-039): efeitos que só valem juntos.
_ATOMIC = re.compile(
    r"\b(na mesma (opera[çc][ãa]o|transa[çc][ãa]o)|em uma (única|só) (opera[çc][ãa]o|"
    r"transa[çc][ãa]o)|ou n[ãa]o (fazer|faz|realizar|realiza|executar|executa|aplicar|"
    r"aplica) nenhum[a]? d[oa]s? (dois|duas|efeitos)|ou nenhum[a]? d[oa]s? (dois|duas)|"
    r"tudo ou nada|atomicamente|de forma at[ôo]mica|at[ôo]mic[oa]s?)\b",
    _I,
)


def atomic_span(text: str) -> Span | None:
    """Do início do primeiro ao fim do último marcador de atomicidade, se houver."""
    found = list(_ATOMIC.finditer(text))
    if not found:
        return None
    return found[0].start(), found[-1].end()


# MUD-06 (DV-14): condição suficiente, necessária ou necessária e suficiente, pelo texto.
_IFF = re.compile(
    r"\b(se\s+e\s+somente\s+se|if\s+and\s+only\s+if|caso\s+contr[áa]rio|otherwise|"
    r"sen[ãa]o|nos\s+demais\s+casos|fora\s+(d[eo]ss[ea]|d[eo]st[ea]|d[oa])\s+"
    r"(intervalo|faixa|limite|per[íi]odo|hor[áa]rio|prazo)\w*)\b",
    _I,
)
# complemento explícito numa segunda oração: "; nomes mais curtos devem ser recusados"
_COMPLEMENT = re.compile(
    r"[;.]\s*[^;.]*\b(deve|devem|dever[áa]|dever[ãa]o|ser[áa]|ser[ãa]o|[ée]|s[ãa]o|must|"
    r"should|will|are|is)\s+(ser\s+|be\s+)?(recusad|rejeitad|negad|bloquead|refused|"
    r"rejected|denied|blocked)\w*",
    _I,
)
_NECESSARY = re.compile(
    r"\b(somente|apenas|s[óo]|exclusivamente|unicamente|only)\b(\s+\w+){0,4}?\s+"
    r"(se|quando|caso|para|ap[óo]s|depois|if|when|for|after)\b",
    _I,
)
_SUFFICIENT = re.compile(
    r"(^|,\s*)se\b|\b(quando|caso|sempre\s+que|ao|aos|ap[óo]s|depois\s+d[eoa]s?|"
    r"acima\s+de|abaixo\s+de|a\s+partir\s+de|mais\s+de|menos\s+de|when|whenever|if|"
    r"after|upon|above|below)\b|\bentre\b[^.;]{1,40}?\b(e|and)\b",
    _I,
)


def condition_kind(text: str) -> ConditionKind | None:
    """``suficiente``, ``necessaria``, ``necessaria_e_suficiente`` ou None (sem condição).

    Os dois lados escritos (se e somente se, caso contrário, fora do intervalo, complemento
    recusado) fazem a condição necessária e suficiente; "somente/apenas/só ... se/quando/para"
    a faz necessária; os demais marcadores de condição (quando, se, ao, após, entre ... e,
    acima de) só a fazem suficiente: o que acontece fora dela a spec não diz.
    """
    clean = strip_not_applicable(text)
    if _IFF.search(clean) or _COMPLEMENT.search(clean):
        return "necessaria_e_suficiente"
    if _NECESSARY.search(clean):
        return "necessaria"
    if _SUFFICIENT.search(clean) or read_criterion(clean).condition is not None:
        return "suficiente"
    return None

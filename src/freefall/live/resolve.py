"""Resolve a spoken target ("the search field", "the second result") to a point.

Order, cheapest first:
1. the accessibility tree from the client (zero model cost, a few ms);
2. a grounding model on the newest frame (configurable: Gemini computer use,
   any vision model through a provider spec, or a local MLX/LM Studio server
   through `openai-compatible:` / `lmstudio:`).

The live model never sends raw coordinates it is unsure of: it names the
target and this module finds it.
"""

from __future__ import annotations

import asyncio
import re
import time
import unicodedata
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from ..commands import POINTER, Command, element_name, element_role, parse_line
from ..elements import ElementStore, ElementTable
from ..providers.base import Message
from ..types import Frame

# Roles are compared in one normalized form: macOS sends `AXTextField`, the
# Windows UI Automation client sends `field` (clients/windows/src/uia.rs), and
# element_role() turns both into lower case without the AX prefix.
TEXT_ROLES = {"textfield", "textarea", "searchfield", "combobox", "field"}
BUTTON_ROLES = {
    "button",
    "menubutton",
    "popupbutton",
    "link",
    "checkbox",
    "radiobutton",
    "radio",
    "tab",
    "menuitem",
}
# A label that adds words to what the user named ("Salvar como" for "Salvar",
# "Enviar cópia" for "Enviar") is a different command on these roles.
COMMAND_ROLES = BUTTON_ROLES | {"menubaritem"}
STATIC_ROLES = {"statictext", "text"}
_FIELD = TEXT_ROLES
_BUTTON = BUTTON_ROLES
_TAB = {"tab", "radiobutton"}
_MENU = {"menuitem", "menubutton", "popupbutton", "menubaritem"}
ROLE_WORDS: dict[str, set[str]] = {
    "field": _FIELD,
    "box": _FIELD,
    "input": _FIELD,
    "textbox": _FIELD,
    "searchbox": _FIELD,
    "bar": _FIELD,
    "button": _BUTTON,
    "link": {"link"},
    "checkbox": {"checkbox"},
    "tab": _TAB,
    "menu": _MENU,
    # Portuguese (accents are stripped before lookup).
    "campo": _FIELD,
    "caixa": _FIELD,
    "barra": _FIELD,
    "botao": _BUTTON,
    "botoe": _BUTTON,  # "botões" after the plural rule
    "aba": _TAB,
    "guia": _TAB,
}
ORDINALS = {
    "first": 1,
    "1st": 1,
    "second": 2,
    "2nd": 2,
    "third": 3,
    "3rd": 3,
    "fourth": 4,
    "4th": 4,
    "fifth": 5,
    "5th": 5,
    "sixth": 6,
    "6th": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "last": -1,
    "primeiro": 1,
    "primeira": 1,
    "segundo": 2,
    "segunda": 2,
    "terceiro": 3,
    "terceira": 3,
    "quarto": 4,
    "quarta": 4,
    "quinto": 5,
    "quinta": 5,
    "sexto": 6,
    "sexta": 6,
    "setimo": 7,
    "setima": 7,
    "oitavo": 8,
    "oitava": 8,
    "nono": 9,
    "nona": 9,
    "decimo": 10,
    "decima": 10,
    "ultimo": -1,
    "ultima": -1,
}
STOP = {
    "the",
    "a",
    "an",
    "on",
    "in",
    "of",
    "to",
    "at",
    "for",
    "please",
    "that",
    "this",
    "it",
    "one",
    "item",
    "element",
    "named",
    "called",
    "labeled",
    "with",
    "list",
    "page",
    "screen",
    "window",
    "click",
    "open",
    "press",
    "tap",
    # Portuguese, accents stripped, after the plural rule ("os" -> "os" is
    # too short to lose its s; "esses" -> "esse").
    "o",
    "os",
    "as",
    "um",
    "uma",
    "de",
    "do",
    "da",
    "dos",
    "das",
    "no",
    "na",
    "nos",
    "nas",
    "em",
    "para",
    "pra",
    "por",
    "favor",
    "que",
    "esse",
    "essa",
    "este",
    "esta",
    "isso",
    "isto",
    "com",
    "elemento",
    "tela",
    "janela",
    "pagina",
    "lista",
    "clique",
    "clica",
    "clicar",
    "abra",
    "abrir",
    "aperte",
    "aperta",
    "apertar",
    "pressione",
    "pressiona",
    "toque",
    "toca",
    "tocar",
    "chamado",
    "chamada",
}
# Words that join two steps in one target; a label that contains one
# ("Salvar e fechar") still matches through exact_ax.
JOINERS = {"and", "then", "e", "depoi", "entao"}
INTERACTIVE = (
    TEXT_ROLES
    | BUTTON_ROLES
    | STATIC_ROLES
    | {"cell", "row", "menubaritem", "disclosuretriangle", "image", "slider", "document"}
)
_HINT = re.compile(r"\s*\((?:ctrl|alt|shift|win|cmd|f\d+)\b[^)]*\)\s*$|\s*(?:\.\.\.|…)\s*$", re.IGNORECASE)


def fold(text: str) -> str:
    """Case- and accent-insensitive form: "Configurações" -> "configuracoes"."""
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(c) != "Mn")


def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", fold(text)):
        out.append(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def role_of(c: dict) -> str:
    return element_role(c)


def name_words(c: dict) -> list[str]:
    """Words of the element's own name, without a shortcut hint such as
    "Negrito (Ctrl+B)" or a trailing ellipsis ("Salvar como...")."""
    return words(_HINT.sub("", element_name(c)))


@dataclass
class Found:
    x: int
    y: int
    label: str
    via: str  # "ax" | "grounder:<name>"
    ms: float
    score: float = 1.0
    role: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"x": self.x, "y": self.y, "label": self.label, "via": self.via, "ms": round(self.ms, 1)}


@dataclass
class AxMatch:
    """What the accessibility tier concluded for one target.

    `element` is set when one element is the answer. Otherwise `refusal` says
    why the tree itself rules out a guess: "tie" (two or more enabled
    elements carry that exact name), "disabled" (the only exact match is
    disabled) or "substitution" (only a longer command label matches, e.g.
    "Salvar como" for "Salvar"). `options` names the elements involved, so
    the caller can ask the user instead of clicking one of them.
    """

    element: dict | None = None
    score: float = 0.0
    exact: bool = False
    refusal: str | None = None
    options: list[str] | None = None

    def reason(self, target: str) -> str:
        names = ", ".join(self.options or [])
        if self.refusal == "tie":
            return f"{target!r} matches more than one element ({names}); ask the user which one"
        if self.refusal == "disabled":
            return f"{target!r} is disabled ({names}); say so instead of clicking"
        if self.refusal == "substitution":
            return f"no element is named exactly {target!r}; only {names}; ask the user before using it"
        return f"could not find {target!r} on screen"


def candidate_text(c: dict) -> str:
    return " ".join(str(c.get(k) or "") for k in ("title", "label", "placeholder", "id", "value"))


def describe(c: dict) -> str:
    name = next((c[k] for k in ("title", "label", "placeholder", "id") if c.get(k)), "")
    return f"{role_of(c)} '{name}'".strip()


def score_candidate(target_words: list[str], roles: set[str] | None, c: dict) -> float:
    cw = set(words(candidate_text(c)))
    if not target_words:
        s = 0.6 if roles else 0.0
    else:
        hit = sum(
            1 for w in target_words if w in cw or any(x.startswith(w) or w.startswith(x) for x in cw if len(x) > 2)
        )
        s = hit / len(target_words)
    role = role_of(c)
    if roles:
        s = s + 0.3 if role in roles else s * 0.5
    if role in STATIC_ROLES:
        s *= 0.8
    elif role not in INTERACTIVE:
        s *= 0.6
    if c.get("w", 1) <= 0 or c.get("h", 1) <= 0:
        s = 0.0
    return min(s, 1.0)


def _filler(t: str) -> bool:
    return t in STOP or t in ROLE_WORDS


def _visible(c: dict) -> bool:
    return c.get("w", 1) > 0 and c.get("h", 1) > 0


def _top_layer(cs: list[dict]) -> list[dict]:
    """Of equal matches, the one in an open menu, popover or dialog is on top
    (the one behind may be covered): keep it when it is the only one."""
    layered = [c for c in cs if c.get("layer")]
    return layered if len(layered) == 1 else cs


def _column_header(cs: list[dict]) -> dict | None:
    """Of equal names, the header of a list column: one button whose
    automation id is shared by two or more cells right below it, inside its
    horizontal span (Explorer's "Tamanho" header above each file's
    "Tamanho" cell). The cells repeat the column name for screen readers;
    they are not what "click Tamanho" means. None for any other tie."""
    heads = [c for c in cs if role_of(c) in BUTTON_ROLES]
    if len(heads) != 1:
        return None
    head = heads[0]
    key = head.get("id")
    cells = [c for c in cs if c is not head]
    if not key or len(cells) < 2:
        return None
    left, right = head.get("x", 0), head.get("x", 0) + head.get("w", 0)
    for c in cells:
        mid = c.get("x", 0) + c.get("w", 0) / 2
        if (
            role_of(c) not in TEXT_ROLES | {"cell"}
            or c.get("id") != key
            or c.get("y", 0) <= head.get("y", 0)
            or not left <= mid <= right
        ):
            return None
    return head


def exact_ax(target: str, candidates: list[dict]) -> AxMatch | None:
    """Elements whose whole name is what the user said, ignoring only filler
    words around it ("aperte o botão Voltar" -> "Voltar"), case and accents.
    None when nothing is named that way."""
    toks = words(target)
    best_len, hits = 0, []
    for c in candidates:
        if not _visible(c):
            continue
        nw = name_words(c)
        n = len(nw)
        if not n or n > len(toks):
            continue
        for i in range(len(toks) - n + 1):
            if toks[i : i + n] == nw and all(map(_filler, toks[:i] + toks[i + n :])):
                if n > best_len:
                    best_len, hits = n, []
                if n == best_len:
                    hits.append((c, toks[:i] + toks[i + n :]))
                break
    if not hits:
        return None
    rest = {t for _, extra in hits for t in extra}
    roles = set().union(*(ROLE_WORDS[t] for t in rest if t in ROLE_WORDS)) if rest & ROLE_WORDS.keys() else None
    cs = [c for c, _ in hits]
    if roles and any(role_of(c) in roles for c in cs):
        cs = [c for c in cs if role_of(c) in roles]
    if any(role_of(c) not in STATIC_ROLES for c in cs):  # a label next to its control
        cs = [c for c in cs if role_of(c) not in STATIC_ROLES]
    enabled = _top_layer([c for c in cs if c.get("enabled") is not False])
    if len(enabled) == 1:
        return AxMatch(enabled[0], 1.0, exact=True)
    if (head := _column_header(enabled)) is not None:
        return AxMatch(head, 1.0, exact=True)
    if enabled:
        return AxMatch(score=1.0, exact=True, refusal="tie", options=[describe(c) for c in enabled[:5]])
    return AxMatch(score=1.0, exact=True, refusal="disabled", options=[describe(c) for c in cs[:5]])


def resolve_ax(target: str, candidates: list[dict], threshold: float = 0.5) -> AxMatch | None:
    """Best AX answer for a description: an exact name first, then a fuzzy
    match with ordinals ("second result"). Refuses (AxMatch.refusal) rather
    than guess between equal names, a disabled control or a longer command."""
    exact = exact_ax(target, candidates)
    if exact is not None:
        return exact
    toks = words(target)
    if any(t in JOINERS for t in toks):
        return None  # "Export PDF and cancel" names two steps, not one element
    ordinal = next((ORDINALS[t] for t in toks if t in ORDINALS), None)
    roles: set[str] | None = None
    for t in toks:
        if t in ROLE_WORDS:
            roles = (roles or set()) | ROLE_WORDS[t]
    content = [t for t in toks if t not in STOP and t not in ORDINALS and t not in ROLE_WORDS]
    scored = [(score_candidate(content, roles, c), c) for c in candidates]
    scored = [(s, c) for s, c in scored if s > 0]
    if not scored:
        return None
    best = max(s for s, _ in scored)
    if best < threshold:
        return None
    if ordinal is None:
        top = [c for s, c in scored if s == best]
        layered = _top_layer(top)
        c = layered[0] if len(layered) == 1 else max(top, key=lambda c: -c.get("y", 0))
        if c.get("enabled") is False:
            return AxMatch(score=best, refusal="disabled", options=[describe(c)])
        extra = [w for w in name_words(c) if w not in content]
        if content and extra and role_of(c) in COMMAND_ROLES and set(content) <= set(name_words(c)):
            # Every word the user said is in the label, plus more: a
            # different command, not a fuzzier spelling of this one.
            return AxMatch(score=best, refusal="substitution", options=[describe(x) for x in top[:5]])
        return AxMatch(c, best)
    # Ordinals: among good matches, keep the most common role (rows of
    # results rather than the heading that also says "results"), then count
    # in reading order.
    group = [(s, c) for s, c in scored if s >= best - 0.15]
    counts: dict[str, int] = {}
    for _, c in group:
        counts[role_of(c)] = counts.get(role_of(c), 0) + 1
    role = max(counts, key=lambda r: (counts[r], r in INTERACTIVE and r not in STATIC_ROLES))
    group = sorted((c for _, c in group if role_of(c) == role), key=lambda c: (round(c.get("y", 0) / 8), c.get("x", 0)))
    if not group:
        return None
    i = len(group) - 1 if ordinal == -1 else ordinal - 1
    if i >= len(group):
        return None
    if group[i].get("enabled") is False:
        return AxMatch(score=best, refusal="disabled", options=[describe(group[i])])
    return AxMatch(group[i], best)


def match_ax(target: str, candidates: list[dict], threshold: float = 0.5) -> tuple[dict, float] | None:
    """Best AX candidate for a description, or None (also when resolve_ax
    refuses to guess)."""
    m = resolve_ax(target, candidates, threshold)
    if m is None or m.element is None:
        return None
    return m.element, m.score


class ProviderGrounder:
    """Ask a vision model for one `click X Y` line on the newest frame.

    Works with `gemini-computer-use:<model>` (native computer-use actions on
    a 0-999 grid, mapped back to frame pixels by the adapter), any provider
    that takes images, and local servers (MLX via `mlx_vlm.server` or LM
    Studio) through `openai-compatible:` / `lmstudio:` specs.
    """

    def __init__(self, spec: str, config):
        from ..providers import get_provider

        self.spec = spec
        self.provider = get_provider(spec, config)
        self.name = spec
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    async def locate(self, target: str, frame: Frame) -> tuple[int, int] | None:
        from ..commands import GRID, NORM1000, coordinate_space, grid_to_frame

        grid = coordinate_space(self.provider) == NORM1000  # e.g. Gemini models point on a 0-1000 grid
        units = (
            f"on a 0-{GRID} grid (0 0 top-left, {GRID} {GRID} bottom-right)"
            if grid
            else f"in screenshot pixels (the screenshot is {frame.width}x{frame.height})"
        )
        prompt = (
            f"Click the center of: {target}.\n"
            f'Reply with exactly one line `click X Y` {units}, or `say "not found"` if it is not visible.'
        )
        msgs = [
            Message("system", "You are a GUI grounding model. Output one command line only."),
            Message("user", prompt),
        ]
        text = ""
        self.calls += 1
        async for chunk in self.provider.stream(msgs, images=[frame], max_tokens=200):
            text += chunk
        t = getattr(self.provider, "timing", None)
        self.input_tokens += getattr(t, "input_tokens", 0) or 0
        self.output_tokens += getattr(t, "output_tokens", 0) or 0
        for line in text.splitlines():
            if grid:
                p = parse_line(line, width=GRID + 1, height=GRID + 1)
                p = grid_to_frame(p, frame.width, frame.height) if isinstance(p, Command) else p
            else:
                p = parse_line(line, width=frame.width, height=frame.height)
            if isinstance(p, Command) and p.verb in POINTER and "x" in p.args:
                return int(p.args["x"]), int(p.args["y"])
        return None


AxQuery = Callable[[], Awaitable[list[dict] | None]]
AX_POLL_S = 0.25


class Resolver:
    """Tiers: AX fuzzy match (free, ms) -> a choice question over the numbered
    AX table (Decisions API, text only) -> pixel grounder on the frame."""

    def __init__(
        self,
        ax_query: AxQuery | None,
        grounder: ProviderGrounder | None,
        frame: Callable[[], Frame | None],
        chooser=None,
        max_choices: int = 40,
        *,
        elements: ElementStore | None = None,
    ):
        self.ax_query = ax_query
        self.elements = elements
        self.grounder = grounder
        self.frame = frame
        self.chooser = chooser  # a Decider; None disables the choice tier
        self.max_choices = max_choices
        self.stats = {"ax": 0, "ax_choice": 0, "grounder": 0, "refused": 0, "miss": 0}
        self.last_reason: str | None = None

    def _found(self, c: dict, via: str, t0: float, score: float) -> Found:
        return Found(
            int(c["x"] + c["w"] / 2),
            int(c["y"] + c["h"] / 2),
            describe(c),
            via,
            (time.perf_counter() - t0) * 1000,
            score,
            c.get("role", ""),
        )

    async def _choose(self, target: str, cands: list[dict]) -> dict | None:
        from ..decide.base import Question

        usable = [c for c in cands if c.get("w", 0) > 0 and c.get("h", 0) > 0][: self.max_choices]
        if not usable:
            return None
        # Reading order, numbered, so "second" and "below X" are answerable.
        usable.sort(key=lambda c: (round(c.get("y", 0) / 8), c.get("x", 0)))
        options = [
            f"{i + 1}. {describe(c)}" + (f" = {c['value'][:40]!r}" if c.get("value") else "")
            for i, c in enumerate(usable)
        ]
        options.append("none of these")
        q = Question(
            name="target",
            kind="choice",
            instructions=f"Elements of the app on screen, in reading order (top to bottom). Which one does the user mean by: {target!r}?",
            options=options,
        )
        try:
            async with asyncio.timeout(6):
                answers = await self.chooser.decide([q])
        except Exception:
            return None
        a = answers[0] if answers else None
        if a is None or not a.choice or a.choice == "none of these":
            return None
        p = (a.probabilities or {}).get(a.choice, a.confidence if a.confidence is not None else 1.0)
        if p is not None and p < 0.4:
            return None
        return usable[options.index(a.choice)] if a.choice in options else None

    async def _wait_for_retry(self, target: str, previous: ElementTable | None, delay: float) -> None:
        """A matching push wakes a fresh AX query; never act on the pushed coordinates."""
        if self.elements is None:
            await asyncio.sleep(delay)
            return
        try:
            async with asyncio.timeout(delay):
                while True:
                    previous = await self.elements.next_table(previous)
                    if match_ax(target, list(previous.elements.values())):
                        return
        except TimeoutError:
            pass  # The table can be truncated or the client may not push one.

    async def find(self, target: str, *, wait_s: float = 1.5) -> Found | None:
        """AX first (retrying briefly: the element may be about to appear),
        then the grounder. When the tree itself shows that a guess would be
        unsafe (equal names, a disabled control, only a longer command label)
        the answer is None and `last_reason` says why: neither the chooser nor
        the grounder may pick one of those elements for the user."""
        t0 = time.perf_counter()
        deadline = t0 + wait_s
        self.last_reason = None
        cands: list[dict] | None = None
        refused: AxMatch | None = None
        while self.ax_query is not None:
            # A table can arrive while the client is answering ax.query.
            previous = self.elements.latest if self.elements is not None else None
            cands = await self.ax_query()
            if cands is None:  # client cannot answer AX queries
                break
            m = resolve_ax(target, cands)
            if m is not None and m.element is not None:
                self.stats["ax"] += 1
                return self._found(m.element, "ax", t0, m.score)
            refused = m if m is not None and m.refusal else None
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                break
            await self._wait_for_retry(target, previous, min(AX_POLL_S, remaining))
        if refused is not None:
            self.stats["refused"] += 1
            self.last_reason = refused.reason(target)
            return None
        if cands and self.chooser is not None:
            c = await self._choose(target, cands)
            if c is not None:
                self.stats["ax_choice"] += 1
                return self._found(c, "ax+choice", t0, 0.8)
        frame = self.frame()
        if self.grounder is not None and frame is not None:
            try:
                async with asyncio.timeout(15):
                    pt = await self.grounder.locate(target, frame)
            except Exception:
                pt = None
            if pt:
                self.stats["grounder"] += 1
                return Found(
                    pt[0], pt[1], target, f"grounder:{self.grounder.name}", (time.perf_counter() - t0) * 1000, 0.7
                )
        self.stats["miss"] += 1
        return None

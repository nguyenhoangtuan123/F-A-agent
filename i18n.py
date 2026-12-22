"""Display-language layer: calculations, stored data and session values stay in English.

`localize(st)` returns a stand-in for the Streamlit module that translates labels, messages and
table headers just before they are shown. Outside a Streamlit session (scripts, unit tests)
everything stays in English.
"""
from __future__ import annotations

from contextvars import ContextVar
from functools import lru_cache
import inspect
import os
from pathlib import Path
import re

import pandas as pd

from vietnamese import is_vietnamese

LANGUAGES = {"vi": "Tiếng Việt", "en": "English"}
CATALOG = Path(__file__).parent / "locales" / "vi.txt"
CATEGORIES = {"Revenue": "Doanh thu", "COGS": "Giá vốn", "Payroll": "Lương", "Opex": "Chi phí hoạt động", "Depreciation": "Khấu hao"}
# Columns whose cells are application vocabulary; department/account names are never translated.
VALUE_COLUMNS = {"category", "basis", "current_basis", "comparison_basis", "variance_direction", "direction", "flag_reason",
                 "state", "status", "action", "field", "note", "assumption", "assumptions", "rule", "metric", "measure", "impact", "method", "driver_type", "root_cause", "likely_root_cause",
                 "investigation_focus", "recommended_action", "variance_type", "driver_note", "synthetic_driver", "source_scope",
                 "user_filters", "basis_baseline", "period_a_label", "period_b_label"}
TEXT_SHEETS = {"Report Context", "Methodology", "Management Brief", "Assumptions", "Profile", "Investigation", "Comparison Summary"}
_PLACEHOLDER = re.compile(r"\{([np]?)\}")
_KINDS = {"": r"(.+?)", "n": r"([-+]?[\d,.]+)", "p": r"(\d{4}-\d{2})"}
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z“‘*\d])")
_forced: ContextVar[str | None] = ContextVar("display_language", default=None)
missing: set[str] = set()  # Filled only while FPA_I18N_DEBUG is set; used by the coverage test.


def language() -> str:
    if _forced.get():
        return _forced.get()
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx(suppress_warning=True) is None:
            return "en"
        import streamlit
        choice = streamlit.session_state.get("language") or os.getenv("FPA_LANGUAGE", "vi")
    except Exception:
        return "en"
    return choice if choice in LANGUAGES else "vi"


@lru_cache(maxsize=1)
def _catalog():
    exact, templates, columns, section = {}, [], {}, "text"
    for number, line in enumerate(CATALOG.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("//"):
            continue
        if line.startswith("@@"):
            section = line[2:].strip()
            continue
        source, separator, target = line.partition(" => ")
        if not separator:
            raise ValueError(f"locales/vi.txt line {number} has no ' => '.")
        if section == "columns":
            columns[source] = target
        elif _PLACEHOLDER.search(source):
            pieces, position = [], 0
            for match in _PLACEHOLDER.finditer(source):
                pieces += [re.escape(source[position:match.start()]), _KINDS[match[1]]]
                position = match.end()
            pattern = "".join(pieces) + re.escape(source[position:])
            templates.append((len(_PLACEHOLDER.sub("", source)), re.compile(pattern, re.DOTALL), target))
        else:
            exact[source] = target
    templates.sort(key=lambda item: -item[0])
    return exact, templates, columns


def column(name) -> str:
    """Translate a data column such as budget_operating_profit or "Cost Center"."""
    if language() != "vi":
        return str(name)
    exact, _, columns = _catalog()
    key = re.sub(r"[\s/]+", "_", str(name).strip()).lower()
    if key in columns:
        return columns[key]
    for suffix, label in (("_before", " (trước)"), ("_after", " (sau)"), ("_change", " (thay đổi)")):
        if key.endswith(suffix) and key.removesuffix(suffix) in columns | _derived(columns):
            return (columns | _derived(columns))[key.removesuffix(suffix)] + label
    derived = _derived(columns).get(key) or exact.get(str(name))
    if derived is None and os.getenv("FPA_I18N_DEBUG"):
        missing.add("column: " + str(name))
    return derived or str(name)


@lru_cache(maxsize=1)
def _derived_cached():
    _, _, columns = _catalog()
    prefixes = {"budget": "ngân sách", "outlook": "ước tính", "forecast": "dự báo"}
    bases = {"revenue": "Doanh thu", "cogs": "Giá vốn", "payroll": "Lương", "opex": "Chi phí hoạt động",
             "depreciation": "Khấu hao", "operating_profit": "Lợi nhuận hoạt động", "ebitda": "EBITDA"}
    return {f"{p}_{b}": f"{label} {suffix}" for p, suffix in prefixes.items() for b, label in bases.items()}


def _derived(_columns):
    return _derived_cached()


def _value(text: str) -> str:
    """Translate a captured value: a known term, a filter list, or a name left as it is."""
    exact = _catalog()[0]
    if text in exact:
        return exact[text]
    if " = " in text:
        return ", ".join(_filter(part) for part in re.split(r", (?=[a-z_ ]+ = )", text))
    if (found := _phrase(text)) is not None:
        return found
    if len(parts := _SENTENCE.split(text)) > 1:
        return " ".join(_segment(part) for part in parts)
    if re.search(r"\(P\d\d\)", text) or ", " in text:
        return ", ".join(re.sub(r"^([A-Z][a-z]+)(?= \(P\d\d\)$)", lambda m: exact.get(m[1], m[1]), part) for part in text.split(", "))
    month = re.fullmatch(r"([A-Z][a-z]+) (\d{4})", text)
    return f"{exact[month[1]].lower()}/{month[2]}" if month and month[1] in exact else text


def _filter(part: str) -> str:
    key, _, value = part.partition(" = ")
    return f"{column(key).lower()} = {_value(value)}"


def _fill(target: str, values) -> str:
    values = [_value(value) for value in values]
    if re.search(r"\{\d\}", target):
        return re.sub(r"\{(\d)\}", lambda m: values[int(m[1]) - 1], target)
    remaining = iter(values)
    return re.sub(r"\{\}", lambda _: next(remaining), target)


def _phrase(text: str) -> str | None:
    exact, templates, _ = _catalog()
    if text in exact:
        return exact[text]
    for _, pattern, target in templates:
        match = pattern.fullmatch(text)
        # A placeholder must not swallow the next sentence; that sentence has its own translation.
        if match and not any(_SENTENCE.search(value) for value in match.groups()):
            return _fill(target, match.groups())
    return None


def _segment(text: str) -> str:
    if not re.search(r"[A-Za-z]{2}", text):
        return text
    if (found := _phrase(text)) is not None:
        return found
    understood = re.fullmatch(r"(_?Đã hiểu câu hỏi là: “)(.+)(”_?)", text)
    if understood:
        return understood[1] + describe_question(understood[2]) + understood[3]
    for mark in ("**", "_", "`"):
        if len(text) > 2 * len(mark) and text.startswith(mark) and text.endswith(mark) and mark not in text[len(mark):-len(mark)]:
            return mark + _segment(text[len(mark):-len(mark)]) + mark
    for splitter, joiner in ((_SENTENCE, " "), (re.compile(r" · "), " · ")):
        parts = splitter.split(text)
        if len(parts) > 1:
            return joiner.join(_segment(part) for part in parts)
    if os.getenv("FPA_I18N_DEBUG") and not is_vietnamese(text):
        missing.add(text)
    return text


def tr(text):
    """Translate UI text or a Markdown answer; unknown text is returned unchanged."""
    if not isinstance(text, str) or language() != "vi" or not text.strip():
        return text
    if "\n" not in text:
        return _line(text)
    lines, header = [], None
    for line in text.split("\n"):
        if line.startswith("|") and line.rstrip().endswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if header is None:
                header = cells
                cells = [column(cell) for cell in cells]
            else:
                cells = [_value(cell) if i < len(header) and header[i].lower() in VALUE_COLUMNS else cell for i, cell in enumerate(cells)]
            lines.append("| " + " | ".join(cells) + " |")
            continue
        header = None
        lines.append(_line(line))
    return "\n".join(lines)


def _line(line: str) -> str:
    lead = re.match(r"\s*(?:(?:[-*•]|\d+\.|#{1,6}|>)\s+)?", line)[0]
    body = line[len(lead):]
    trail = body[len(body.rstrip()):]
    return lead + _segment(body.rstrip()) + trail


def html(text: str) -> str:
    """Translate the text between tags, keeping the markup."""
    if language() != "vi" or "<style" in text:
        return text
    def cell(match):
        tag, body = match[1], match[2]
        lead, trail = body[:len(body) - len(body.lstrip())], body[len(body.rstrip()):]
        words = body.strip()
        if not words:
            return match[0]
        if tag.startswith("<th"):
            return tag + lead + column(words) + trail
        if tag.startswith("<td"):
            return tag + lead + {"Not available": "Chưa có", "Actual": "Thực tế", "Forecast": "Dự báo", "budget": "ngân sách",
                                 "forecast": "dự báo", "Favorable": "Có lợi", "Unfavorable": "Bất lợi"}.get(words, _measure(words)) + trail
        return tag + lead + _segment(words) + trail
    return re.sub(r"(<[^<>]+>)([^<>]+)", cell, text)


def _measure(text):
    # Impact tables name each measure in the first column.
    return _phrase(text) if text.startswith("Company ") and _phrase(text) else text


def describe_question(english: str) -> str:
    """Restate a normalized Copilot question in Vietnamese so its scope can be checked."""
    text = " " + english.rstrip("?") + " "
    months = "January February March April May June July August September October November December".split()
    for number, month in enumerate(months, 1):
        text = re.sub(rf"\b{month}\b(?: (\d{{4}}))?", lambda m, n=number: f"tháng {n}" + (f"/{m[1]}" if m[1] else ""), text)
    for source, target in _QUESTION_WORDS:
        text = re.sub(source, target, text)
    return " ".join(text.split())


_QUESTION_WORDS = [
    (r" export that to Excel ", " xuất kết quả vừa rồi ra Excel "), (r" export to Excel ", " xuất ra Excel "),
    (r" how to use this app | help ", " hướng dẫn sử dụng "), (r" hello ", " xin chào "),
    (r" what columns must I upload ", " file tải lên cần những cột nào "),
    (r" what if I increase (budget|forecast) for ", r" thử tăng \1 của "), (r" what if I decrease (budget|forecast) for ", r" thử giảm \1 của "),
    (r" what about ", " còn "), (r" convert (.+) to (.+) ", r" đổi \1 sang \2 "),
    (r" to Excel ", " ra Excel "), (r"(\d{4}-\d{2}) to (\d{4}-\d{2})", r"từ \1 đến \2"),
    (r" which department spent the most ", " phòng ban nào chi nhiều nhất "), (r" which account spent the most ", " tài khoản nào chi nhiều nhất "),
    (r" which month spent the most ", " tháng nào chi nhiều nhất "), (r" which department spent the least ", " phòng ban nào chi ít nhất "),
    (r" which account spent the least ", " tài khoản nào chi ít nhất "), (r" which month spent the least ", " tháng nào chi ít nhất "),
    (r" which department is ", " phòng ban nào "), (r" which account is ", " tài khoản nào "), (r" which month is ", " tháng nào "),
    (r" over budget ", " vượt ngân sách "), (r" under budget ", " dưới ngân sách "),
    (r" what are the key risks and actions ", " rủi ro chính và việc cần làm "), (r" investigate the biggest ", " tìm nguyên nhân khoản lớn nhất: "),
    (r" the biggest (unfavorable |favorable )?variance investigation ", r" phân tích \1chênh lệch lớn nhất "),
    (r" top (\d+) unfavorable variances ", r" \1 khoản vượt ngân sách lớn nhất "), (r" top (\d+) favorable variances ", r" \1 khoản tiết kiệm lớn nhất "),
    (r" top (\d+) variances ", r" \1 chênh lệch lớn nhất "), (r" top variances ", " chênh lệch bất lợi lớn nhất "),
    (r" unfavorable variance ", " vượt ngân sách "), (r" favorable variance ", " tiết kiệm "), (r" unfavorable ", " bất lợi "), (r" favorable ", " có lợi "),
    (r" compare budget vs actual by ", " so sánh ngân sách và thực tế theo "), (r" compare (tháng \d+) and (tháng \d+) actual spend ", r" so sánh thực chi \1 và \2 "),
    (r" total actual spend ", " tổng thực chi "), (r" total budget ", " tổng ngân sách "), (r" total variance ", " tổng chênh lệch "),
    (r" monthly trend ", " xu hướng theo tháng "), (r" outliers ", " khoản bất thường "), (r" summarise finances ", " tóm tắt tình hình tài chính "),
    (r" forecast accuracy ", " độ chính xác dự báo "), (r" capital plan ", " kế hoạch đầu tư "), (r" profit summary ", " lợi nhuận "),
    (r" costs summary ", " chi phí "), (r" workforce ", " nhân sự "), (r" assumptions ", " giả định "), (r" revenue ", " doanh thu "),
    (r" cash ", " dòng tiền "), (r" summary ", " tóm tắt "), (r" forecast ", " dự báo "), (r" budget ", " ngân sách "), (r" rows ", " chi tiết các dòng "),
    (r" by (department|account|month) ", r" theo \1 "), (r" by (\d[\d.]*%) ", r" \1 "), (r" variance ", " chênh lệch "),
    (r" department ", " phòng ban "), (r" account ", " tài khoản "), (r" month ", " tháng "),
    (r" (?:in|for) last (?:month|tháng) ", " trong tháng trước "), (r" (?:in|for) this (?:month|tháng) ", " trong tháng này "),
    (r" (?:in|for) next (?:month|tháng) ", " trong tháng sau "), (r" in last quarter ", " trong quý trước "), (r" in this quarter ", " trong quý này "),
    (r" (?:in|for) (\d{4}) ", r" trong năm \1 "), (r" (?:in|for) (tháng|Q\d|từ)", r" trong \1"), (r" for ", " của "), (r" and ", " và "),
    (r" (?:show|export) ", " "),
]


def headers(frame: pd.DataFrame, config=None, value_columns=VALUE_COLUMNS):
    """Return a display copy and column settings with translated headers and vocabulary cells."""
    config, shown = dict(config or {}), frame.copy()
    for name in frame.columns:
        if name in config and config[name] is None:
            continue
        setting = config.get(name)
        if isinstance(setting, dict):
            setting = dict(setting)
            setting["label"] = column(name) if setting.get("label") is None or _known_column(name) else tr(setting["label"])
            options = (setting.get("type_config") or {}).get("options")
            if options:
                setting["type_config"] = {**setting["type_config"], "options": [
                    {"value": o, "label": tr(o)} if isinstance(o, str) else o for o in options]}
            config[name] = setting
        else:
            config[name] = column(name)
        if str(name).lower() in value_columns:
            shown[name] = shown[name].map(lambda v, c=name: _cell(c, v))
    return shown, config


def _known_column(name):
    return str(name).lower() in _catalog()[2] or str(name).lower() in _derived_cached()


def _cell(name, value):
    if not isinstance(value, str) or not value:
        return value
    return CATEGORIES.get(value, value) if str(name).lower() == "category" else tr(value)


def localize_workbook(book) -> None:
    """Translate sheet names, headers and vocabulary cells of a finished workbook."""
    if language() != "vi":
        return
    for sheet in book.worksheets:
        names = [cell.value for cell in sheet[1]]
        full = sheet.title in TEXT_SHEETS
        for cell in sheet[1]:
            if isinstance(cell.value, str):
                cell.value = column(cell.value)
        for row in sheet.iter_rows(min_row=2):
            for name, cell in zip(names, row):
                if isinstance(cell.value, str) and cell.data_type != "f" and (full or str(name).lower() in VALUE_COLUMNS):
                    cell.value = _cell(name, cell.value)
        sheet.title = (_phrase(sheet.title) or sheet.title)[:31]


def figure(fig):
    """Translate legend, title, hover text and total labels of a Plotly figure copy."""
    import plotly.graph_objects as go
    fig = go.Figure(fig)
    for trace in fig.data:
        if trace.name:
            hover = getattr(trace, "hovertemplate", None)
            if hover:
                trace.hovertemplate = hover.replace(trace.name + ":", tr(trace.name) + ":")
            trace.name = tr(trace.name)
        if trace.type == "waterfall":
            trace.x = [tr(x) if x in {"Budget", "Actual", "Other movements"} else x for x in trace.x]
    if fig.layout.title.text:
        fig.layout.title.text = tr(fig.layout.title.text)
    return fig


_TEXT_ARGUMENTS = ("label", "body", "help", "placeholder", "text", "caption", "delta", "page_title")
_OPTION_WIDGETS = {"selectbox", "radio", "multiselect", "segmented_control", "pills"}


class _Localized:
    """Wrap Streamlit or one of its containers; anything not shown to the user passes through."""

    def __init__(self, target):
        object.__setattr__(self, "_target", target)

    def __enter__(self):
        self._target.__enter__()
        return self

    def __exit__(self, *details):
        return self._target.__exit__(*details)

    def __getattr__(self, name):
        value = getattr(self._target, name)
        if name in {"session_state", "cache_data", "cache_resource", "column_config", "rerun", "stop", "query_params"} or language() != "vi":
            return value
        if hasattr(value, "_enqueue"):
            return _Localized(value)
        return self._wrap(name, value) if callable(value) else value

    @staticmethod
    def _wrap(name, function):
        def call(*args, **kwargs):
            try:
                bound = inspect.signature(function).bind(*args, **kwargs)
            except (TypeError, ValueError):
                return _contain(function(*args, **kwargs))
            values = bound.arguments
            if name == "chat_message":
                return _contain(function(*args, **kwargs))
            if name == "markdown" and values.get("unsafe_allow_html"):
                values["body"] = html(values["body"])
            else:
                for key in _TEXT_ARGUMENTS:
                    if isinstance(values.get(key), str):
                        values[key] = tr(values[key])
            if name in {"metric", "text_input"} and isinstance(values.get("value"), str):
                values["value"] = _phrase(values["value"]) or values["value"]
            if name == "tabs":
                values["tabs"] = [tr(label) for label in values["tabs"]]
            if name in _OPTION_WIDGETS:
                original, is_category = values.get("format_func", str), "category" in str(args[0] if args else kwargs.get("label", "")).lower()
                values["format_func"] = lambda option: _option(option, original, is_category)
            if name in {"dataframe", "data_editor"} and isinstance(values.get("data"), pd.DataFrame):
                values["data"], values["column_config"] = headers(values["data"], values.get("column_config"),
                    VALUE_COLUMNS if name == "dataframe" else {"flag_reason"})
            if name == "plotly_chart":
                key = next(iter(values))
                values[key] = figure(values[key])
            return _contain(function(*bound.args, **bound.kwargs))
        return call


def _option(option, original, is_category):
    text = original(option)
    if is_category and text in CATEGORIES:
        return CATEGORIES[text]
    exact = _catalog()[0]
    if text in exact:
        return exact[text]
    # Saved versions read "Name · Draft"; only the state is application vocabulary.
    parts = [exact.get(part, part) if i else part for i, part in enumerate(str(text).split(" · "))]
    return re.sub(r"^([A-Z][a-z]+)(?= \(P\d\d\)$)", lambda m: exact.get(m[1], m[1]), " · ".join(parts))


def _contain(result):
    if hasattr(result, "_enqueue"):
        return _Localized(result)
    if isinstance(result, (list, tuple)) and result and all(hasattr(item, "_enqueue") for item in result):
        return [_Localized(item) for item in result]
    return result


def localize(module):
    return _Localized(module)


def language_selector(st) -> None:
    default = os.getenv("FPA_LANGUAGE", "vi")
    st.session_state.setdefault("language", default if default in LANGUAGES else "vi")
    st.sidebar.selectbox("Ngôn ngữ / Language", list(LANGUAGES), key="language", format_func=LANGUAGES.get)

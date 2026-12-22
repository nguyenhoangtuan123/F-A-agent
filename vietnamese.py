"""Deterministic Vietnamese → English question reading for the local Copilots.

Each question is reduced to known business phrases, exact ledger/plan names and dates, then
rebuilt as a supported English question. Any word that is not understood stops the request,
so an unknown department can never silently become a whole-company total.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")
NUMBER_WORDS = {"gieng": 1, "mot": 1, "hai": 2, "ba": 3, "tu": 4, "bon": 4, "nam": 5, "sau": 6,
                "bay": 7, "tam": 8, "chin": 9, "muoi mot": 11, "muoi hai": 12, "chap": 12, "muoi": 10}
# Vietnamese names for common departments/accounts; used only when that exact name is in the data.
ALIASES = {
    "department": {
        "tai chinh": ["Finance"], "nhan su": ["HR", "Human Resources"], "tiep thi": ["Marketing"],
        "chuoi cung ung": ["Supply Chain"], "cong nghe thong tin": ["IT Ops", "IT"], "cntt": ["IT Ops", "IT"],
        "ban hang": ["Sales"], "kinh doanh": ["Sales"],
    },
    "account": {
        "tien luong": ["Payroll"], "luong": ["Payroll"], "dao tao": ["Training"], "tuyen dung": ["Recruitment"],
        "di lai": ["Travel"], "cong tac phi": ["Travel"], "van phong pham": ["Office Supplies"],
        "tu van ben ngoai": ["External Consulting"], "ban quyen phan mem": ["Software Licenses"],
        "khau hao": ["Depreciation"],
    },
}
# Letters that Vietnamese uses and neighbouring Latin languages do not, so "café" stays English.
_DISTINCT = re.compile("[đơưăạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịĩọỏốồổỗộớờởỡợụủũứừửữựỳỵỷỹ]")
_MARKERS = re.compile(
    r"\b(?:ngan sach|chi phi|chi tieu|chenh lech|phong ban|phong nao|bo phan|bao nhieu|thang (?:\d|truoc|nay|sau|nao)|"
    r"quy (?:\d|truoc|nay)|tong chi|so sanh|xu huong|doanh thu|loi nhuan|dong tien|du bao|tom tat|thuc te|"
    r"tai khoan|xin chao|cam on|huong dan|tai sao|nguyen nhan|rui ro|bat thuong|xuat (?:ra )?(?:file |sang )?excel|con thang)\b")
_NUM = r"(?:1[0-2]|0?[1-9]|muoi mot|muoi hai|gieng|mot|hai|ba|tu|bon|nam|sau|bay|tam|chin|muoi|chap)"
# Longest first where one phrase contains another. Order matters.
_PHRASES = [
    ("columns", r"(?:can|gom|phai co|bao gom)?\s*(?:nhung |cac )?cot (?:nao|gi)"),
    ("help", r"huong dan(?: su dung)?|cach (?:su )?dung|(?:ban )?(?:co the )?(?:lam|giup) (?:duoc )?(?:nhung )?gi|tro giup"),
    ("greeting", r"xin chao|chao ban|chao|cam on(?: ban)?"),
    ("export", r"xuat|tai xuong|tai ve|(?:ra |sang |thanh )?(?:file |tep )?excel"),
    ("file", r"(?:file|tep|csv|xlsx|du lieu tai len)"),
    ("write", r"phe duyet|duyet|xoa|luu|ap dung|gui|dat lai"),
    ("over", r"(?:vuot|lo|cao hon|lon hon|tren|qua)(?: qua)?(?: muc)? (?:ngan sach|ke hoach|du toan)|chi vuot(?: muc)?|vuot chi|vuot muc|boi chi|vuot"),
    ("under", r"(?:duoi|thap hon|it hon)(?: muc)? (?:ngan sach|ke hoach|du toan)|tiet kiem(?: duoc)?|chi duoi muc"),
    ("which_department", r"(?:phong ban|phong|bo phan|don vi|trung tam chi phi) (?:nao|gi)"),
    ("which_account", r"(?:tai khoan|khoan muc|khoan chi|khoan|muc chi|loai chi phi) (?:nao|gi)"),
    ("which_month", r"(?:thang|ky) nao"),
    ("by_department", r"(?:theo|tung|cac|giua cac|moi) (?:tung )?(?:phong ban|phong|bo phan|don vi)"),
    ("by_account", r"(?:theo|tung|cac|moi) (?:tung )?(?:tai khoan|khoan muc|khoan chi|loai chi phi)"),
    ("trend", r"xu huong|dien bien|(?:theo|tung|hang|moi|qua cac|cac) thang"),
    ("compare", r"so sanh|doi chieu|so voi"),
    ("variance", r"(?:do |muc )?chenh lech|sai lech|bien dong"),
    ("largest", r"lon nhat|cao nhat|nhieu nhat|nang nhat"),
    ("smallest", r"nho nhat|thap nhat|it nhat"),
    ("why", r"tai sao|vi sao|(?:nguyen nhan|ly do)(?: gi)?|do dau"),
    ("risk", r"rui ro|(?:can )?hanh dong|khuyen nghi|de xuat|bien phap"),
    ("anomaly", r"bat thuong|ngoai le"),
    ("assumptions", r"gia dinh"),
    ("accuracy", r"do chinh xac(?: du bao)?"),
    ("cash", r"dong tien|tien mat|thanh khoan"),
    ("workforce", r"nhan su|nhan luc|bien che|so luong nhan vien"),
    ("capex", r"dau tu tai san|von dau tu|chi phi von|tai san(?: co dinh)?|dau tu"),
    ("profit", r"loi nhuan|lai lo|lo lai"),
    ("revenue", r"doanh thu"),
    ("summary", r"tom tat|tong quan|tong ket|tinh hinh|bao cao|hoat dong the nao"),
    ("forecast", r"du bao"),
    ("budget", r"ngan sach|du toan"),
    ("plan", r"ke hoach"),
    ("actual", r"thuc te|thuc chi|da chi|chi tieu|chi phi|tieu|chi"),
    ("follow", r"the con|con|thi sao"),
    ("total", r"tong cong|tong so|tong|bao nhieu"),
    ("rows", r"liet ke|danh sach|chi tiet|cac dong|du lieu"),
    ("reference", r"cai (?:do|nay)|ket qua (?:do|nay|tren)|(?:bang )?(?:do|nay)\b"),
]
_FILLER = set("""la phan tich co lam can thi ma va voi cua cho toi minh ban em anh chi hay hien xem biet muon duoc bi dang da se
nhu the nao gi ra sang vao trong o tai ve cac nhung mot moi nhe nhi a vay oi giup vui long lam on hay hien thi
cong ty toan bo ca phong ban bo phan tai khoan khoan muc tai chinh so tien muc nhat hien tai hien gio
nay do chung ta trinh bay dua noi ve rang xin them len xuong khi neu di nua rat ky""".split())


@dataclass(frozen=True)
class Reading:
    """`question` is the English equivalent; `problem` explains why there is none."""
    question: str | None = None
    problem: str | None = None


def fold(text: str) -> str:
    """Lowercase and drop accents while keeping one output character per input character."""
    out = []
    for char in unicodedata.normalize("NFC", text):
        base = unicodedata.normalize("NFD", char)[0].lower()
        out.append("d" if char in "đĐ" else base if len(base) == 1 else char)
    return "".join(out)


def _name_pattern(name: str) -> str:
    return r"(?<!\w)" + re.escape(name) + r"(?!\w)"


def is_vietnamese(question: str, names=()) -> bool:
    """Ledger names may be Vietnamese in an English question, so ignore them first."""
    text = unicodedata.normalize("NFC", question).lower()
    for name in sorted({unicodedata.normalize("NFC", str(n)).lower() for n in names}, key=len, reverse=True):
        text = re.sub(_name_pattern(name), " ", text)
    return bool(_DISTINCT.search(text) or _MARKERS.search(fold(text)))


class _Reader:
    def __init__(self, question):
        self.original = unicodedata.normalize("NFC", question)
        self.exact = self.original.lower() if len(self.original.lower()) == len(self.original) else self.original
        self.text = fold(self.original)

    def _erase(self, start, end):
        self.text = self.text[:start] + "|" * (end - start) + self.text[end:]
        self.exact = self.exact[:start] + "|" * (end - start) + self.exact[end:]

    def take(self, pattern, exact=False):
        match = re.search(pattern, self.exact if exact else self.text)
        if match:
            self._erase(*match.span())
        return match

    def names(self, values):
        """Match exact names, longest first across every list: "Marketing Campaigns" is one account."""
        found = []
        ordered = sorted({str(v) for v in values if str(v).strip()}, key=len, reverse=True)
        # Accented spelling first; an unaccented spelling counts only if it identifies one name.
        for value in ordered:
            if self.take(_name_pattern(unicodedata.normalize("NFC", value).lower()), exact=True):
                found.append(value)
        folded = [fold(v) for v in ordered]
        for value in ordered:
            key = fold(value)
            if value not in found and folded.count(key) == 1 and key.isascii():
                # Skip a name whose folded letters are a different accented word in the question.
                match = re.search(_name_pattern(key), self.text)
                if match and self.original[match.start():match.end()].isascii():
                    self._erase(*match.span())
                    found.append(value)
        return found

    def scope(self, departments, accounts):
        found = self.names([*departments, *accounts])
        places = [name for name in found if name in departments]
        lines = [name for name in found if name not in departments]
        return (places + self.aliases(departments, places, ALIASES["department"]),
                lines + self.aliases(accounts, lines, ALIASES["account"]))

    def aliases(self, values, known, aliases):
        found = []
        for phrase, targets in aliases.items():
            target = next((t for t in targets if t in values), None)
            lead = r"(?:phong ban|phong|bo phan|ban)\s+" if aliases is ALIASES["department"] else ""
            if target and self.take(r"\b" + lead + phrase + r"\b") and target not in [*known, *found]:
                found.append(target)
        return found

    def leftovers(self):
        words = []
        for match in re.finditer(r"[^\W_]+", self.text):
            if match.group() not in _FILLER:
                words.append(self.original[match.start():match.end()])
        return words


def _number(value):
    return int(value) if value.isdigit() else NUMBER_WORDS[value]


def _dates(reader):
    """Return (months, quarters, years, relative phrase), expanding a start–end month range."""
    months, quarters, years, relative = [], [], [], None
    # "tháng sau" is next month; only the accented "tháng sáu" is June.
    if reader.take(r"\btháng sau\b", exact=True) or reader.take(r"\bthang sau\b", exact=True):
        relative = "next month"
    rng = reader.take(rf"\b(?:tu )?thang ({_NUM})(?:[/ ]*(?:nam )?(\d{{4}}))? (?:den|toi) (?:het )?(?:thang )?({_NUM})(?:[/ ]*(?:nam )?(\d{{4}}))?\b")
    if rng:
        first, last = _number(rng[1]), _number(rng[3])
        years += [int(y) for y in (rng[2], rng[4]) if y]
        if first <= last and len(set(years)) < 2:
            months = list(range(first, last + 1))
        else:
            return None
    while match := reader.take(rf"\bthang ({_NUM})(?:[/ ]*(?:nam )?(\d{{4}}))?\b"):
        months.append(_number(match[1]))
        years += [int(match[2])] if match[2] else []
    while match := reader.take(r"\b(?:quy |q)(\d|mot|hai|ba|tu|bon)(?:[/ ]*(?:nam )?(\d{4}))?\b"):
        quarters.append(_number(match[1]))
        years += [int(match[2])] if match[2] else []
    while match := reader.take(r"\b(1[0-2]|0?[1-9])/((?:19|20|21)\d{2})\b"):
        months.append(int(match[1]))
        years.append(int(match[2]))
    while match := reader.take(r"\b(?:nam )?((?:19|20|21)\d{2})\b"):
        years.append(int(match[1]))
    for word, english in (("truoc|vua roi|vua qua", "last"), ("nay", "this"), ("sau|toi", "next")):
        for unit, noun in (("thang", "month"), ("quy", "quarter"), ("nam", "year")):
            if reader.take(rf"\b{unit} (?:{word})\b"):
                if relative:
                    return None
                relative = f"{english} {noun}"
    reader.take(r"\bca nam\b")
    if relative and (months or quarters or years) or months and quarters:
        return None
    return list(dict.fromkeys(months)), list(dict.fromkeys(quarters)), list(dict.fromkeys(years)), relative


def _slots(reader):
    found = set()
    # A closing "không?" asks a question; anywhere else it negates and must not be ignored.
    reader.take(r"\bkhong(?=\W*$)")
    for slot, pattern in _PHRASES:
        while reader.take(r"\b(?:" + pattern + r")(?!\w)"):
            found.add(slot)
    return found


def _refuse(detail):
    return Reading(problem=detail)


def _unknown(reader, examples):
    words = reader.leftovers()
    if words:
        return _refuse(f"Tôi chưa hiểu phần “{' '.join(words)}” nên không trả lời, để tránh đưa ra số liệu sai phạm vi. "
                       f"Hãy dùng đúng tên phòng ban hoặc tài khoản có trong dữ liệu. Ví dụ: {examples}.")
    return None


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def read_ledger_question(question, departments, accounts) -> Reading:
    """Translate a question for the actuals Copilot."""
    fx = re.search(r"\b(?:doi|quy doi|chuyen)\s+([\d.,]+)\s*([a-z]{3})\s+(?:sang|ra|thanh)\s+([a-z]{3})\b", fold(question))
    if fx:
        return Reading(f"convert {fx[1]} {fx[2].upper()} to {fx[3].upper()}")
    reader = _Reader(question)
    places, lines = reader.scope(departments, accounts)
    dates = _dates(reader)
    if dates is None:
        return _refuse("Tôi chưa hiểu khoảng thời gian này. Hãy nêu rõ các tháng, hoặc một quý, trong cùng một năm.")
    months, quarters, years, relative = dates
    if len(quarters) > 1:
        return _refuse("Mỗi câu hỏi chỉ nên có một quý.")
    if any(q > 4 or q < 1 for q in quarters):
        return _refuse("Một năm chỉ có quý 1 đến quý 4.")
    if relative and (relative.endswith("year") or relative.startswith("next")):
        return _refuse("Báo cáo này chỉ có một năm tài chính. Hãy nêu rõ tháng hoặc quý.")
    top = reader.take(r"\btop (\d{1,2})\b") or reader.take(r"\b(\d{1,2})(?= (?:khoan|muc|phong|tai khoan|chenh lech|dong))")
    slots = _slots(reader)
    if "plan" in slots:
        slots = slots - {"plan"} | {"budget"}
    if problem := _unknown(reader, "“tổng chi phí phòng Finance tháng 3”, “phòng nào vượt ngân sách?”, “xu hướng theo tháng”"):
        return problem

    scope = ""
    if places or lines:
        scope += " for " + " and ".join([*places, *lines])
    period = _join([MONTHS[m - 1] for m in months]) if months and len(months) < 12 else ""
    if quarters:
        period = f"Q{quarters[0]}"
    period = period or relative or ""
    if period:
        scope += " in " + period
    if years:
        scope += "".join(f" in {y}" for y in years)

    if "columns" in slots:
        return Reading("what columns must I upload?")
    if "write" in slots:
        return _refuse("Copilot chỉ đọc số liệu, không lưu, duyệt, gửi hay xóa dữ liệu.")
    if "help" in slots:
        return Reading("how to use this app")
    meaning = slots - {"greeting", "follow", "reference", "file"}
    if not meaning:
        if scope:
            return Reading("what about" + scope.removeprefix(" for").removeprefix(" in") + "?")
        if "greeting" in slots:
            return Reading("hello")
        return _refuse("Tôi chưa rõ bạn muốn xem số liệu nào.")
    if meaning == {"export"} and not scope:
        return Reading("export that to Excel" if "reference" in slots else "export to Excel")
    suffix = scope + (" to Excel" if "export" in slots else "")
    lead = "export " if "export" in slots else "show "
    direction = "unfavorable " if "over" in slots else "favorable " if "under" in slots else ""
    if "over" in slots and "under" in slots:
        return _refuse("Hãy hỏi riêng phần vượt ngân sách và phần dưới ngân sách.")
    group = next((g for g in ("department", "account", "month") if f"which_{g}" in slots), None)
    by = next((g for g in ("department", "account") if f"by_{g}" in slots), None)

    if "why" in slots:
        return Reading((f"export the biggest {direction}variance investigation" if "export" in slots
                        else f"investigate the biggest {direction}variance") + suffix)
    if "risk" in slots:
        return Reading(f"what are the key risks and actions{suffix}")
    if "anomaly" in slots:
        return Reading(f"{lead}outliers{suffix}")
    if "compare" in slots and len(months) == 2:
        return Reading(f"compare {MONTHS[months[0]-1]} and {MONTHS[months[1]-1]} actual spend"
                       + (" for " + " and ".join([*places, *lines]) if places or lines else "")
                       + "".join(f" in {y}" for y in years) + (" to Excel" if "export" in slots else ""))
    if "compare" in slots and months and len(months) > 2:
        return _refuse("Hãy so sánh đúng hai tháng, ví dụ “so sánh tháng 1 và tháng 3”.")
    if group and not direction and not ("variance" in slots) and slots & {"largest", "smallest"}:
        order = "least" if "smallest" in slots else "most"
        return Reading(f"which {group} spent the {order}{suffix}")
    if group and direction:  # net totals per group, largest first
        return Reading(f"which {group} is {'over' if 'over' in slots else 'under'} budget{suffix}")
    if top or "largest" in slots:
        by_text = f" by {group or by}" if (group or by) else ""
        if direction or "variance" in slots:
            return Reading(f"{lead}top {top[1] if top else (1 if group else 5)} {direction}variances{by_text}{suffix}")
        return _refuse("Hãy nói rõ muốn xếp hạng theo gì, ví dụ “phòng nào chi nhiều nhất” hoặc “5 khoản vượt ngân sách lớn nhất”.")
    if "smallest" in slots:
        return _refuse("Hãy nói rõ muốn xếp hạng theo gì, ví dụ “phòng nào chi ít nhất”.")
    if "trend" in slots or group == "month":
        return Reading(f"{lead}monthly trend{suffix}")
    if "compare" in slots or by or group or {"budget", "actual"} <= slots:
        by = by or group or ("account" if places else "department")
        return Reading(f"{'export ' if 'export' in slots else ''}compare budget vs actual by {by}{suffix}")
    if direction or "variance" in slots:
        return Reading(f"{'export ' if 'export' in slots else ''}total variance{suffix}")
    if "summary" in slots:
        return Reading(f"{'export ' if 'export' in slots else ''}summarise finances{suffix}")
    if "budget" in slots:
        return Reading(f"{lead}total budget{suffix}")
    if "actual" in slots:
        return Reading(f"{lead}total actual spend{suffix}")
    if slots & {"rows", "export"}:
        return Reading(f"{lead}rows{suffix}")
    return _refuse("Báo cáo chi phí không có số liệu này. Doanh thu, lợi nhuận, dòng tiền và dự báo nằm ở các trang Planning."
                   if slots & {"revenue", "profit", "cash", "forecast", "capex", "workforce", "assumptions", "accuracy"}
                   else "Tôi chưa rõ bạn muốn xem ngân sách, thực chi hay chênh lệch.")


def read_planning_question(question, departments, accounts, categories=()) -> Reading:
    """Translate a question for the planning Copilot; changes remain previews."""
    reader = _Reader(question)
    places, lines = reader.scope(departments, accounts)
    kinds = reader.names([c for c in categories if c != "Revenue"])
    dates = _dates(reader)
    if dates is None:
        return _refuse("Hãy nêu một khoảng tháng trong cùng một năm.")
    months, quarters, years, relative = dates
    if len(years) > 1 or len(quarters) > 1 or (months and quarters):
        return _refuse("Mỗi câu hỏi chỉ nên có một tháng, một quý, một năm hoặc một khoảng tháng.")
    change = reader.take(r"\b(tang|giam|cat giam|cat)\b")
    rate = reader.take(r"\b(\d+(?:[.,]\d+)?)\s*(?:%|phan tram)")
    slots = _slots(reader)
    if problem := _unknown(reader, "“ngân sách năm 2026”, “dòng tiền”, “nếu tăng ngân sách Marketing 8% trong tháng 10/2026 thì sao”"):
        return problem
    if "write" in slots:
        return _refuse("Copilot không tự lưu, duyệt hay xóa kế hoạch. Hãy dùng nút trên trang tương ứng.")

    period = relative or ""
    if months:
        if not years:
            return _refuse("Hãy nêu cả năm, ví dụ “tháng 10/2026”.")
        if months != list(range(months[0], months[-1] + 1)):
            return _refuse("Hãy chọn một tháng hoặc một khoảng tháng liền nhau.")
        period = (f"{MONTHS[months[0]-1]} {years[0]}" if len(months) == 1
                  else f"{years[0]}-{months[0]:02d} to {years[0]}-{months[-1]:02d}")
    elif quarters:
        if not years:
            return _refuse("Hãy nêu cả năm, ví dụ “quý 4/2026”.")
        period = f"Q{quarters[0]} {years[0]}"
    elif years:
        period = str(years[0])
    names = [*places, *lines, *kinds]

    if change or rate:
        if not (change and rate):
            return _refuse("Để thử thay đổi, hãy nêu tăng hay giảm bao nhiêu phần trăm, ví dụ “nếu tăng ngân sách Marketing 8% trong tháng 10/2026 thì sao”.")
        if not names or kinds and (places or lines) or len(places) > 1 or len(lines) > 1:
            return _refuse("Hãy nêu đúng một phòng ban hoặc một tài khoản để thử thay đổi.")
        if {"budget", "forecast"} <= slots:
            return _refuse("Hãy thử riêng ngân sách hoặc dự báo.")
        target = f"{places[0]} / {lines[0]}" if places and lines else names[0]
        field = "budget" if "budget" in slots else "forecast"
        verb = "increase" if change[1] == "tang" else "decrease"
        return Reading(f"what if I {verb} {field} for {target} by {rate[1].replace(',', '.')}%" + (f" for {period}" if period else ""))

    scope = (" for " + " ".join(names) if names else "") + (f" {'in' if names else 'for'} {period}" if period else "")
    if "help" in slots or slots == {"greeting"}:
        return Reading("help")
    if not slots - {"follow", "reference", "greeting"}:
        if scope:
            return Reading("what about " + " ".join([*names, *([period] if period else [])]) + "?")
        return _refuse("Tôi chưa rõ bạn muốn xem báo cáo nào.")
    if not slots - {"export", "reference", "file", "follow"} and not scope:
        return Reading("export that to Excel")
    report = next((english for slot, english in [
        ("assumptions", "assumptions"), ("accuracy", "forecast accuracy"), ("cash", "cash"), ("workforce", "workforce"),
        ("capex", "capital plan"), ("variance", "top variances"), ("over", "top variances"), ("compare", "top variances"),
        ("why", None), ("under", None), ("forecast", "forecast"), ("budget", "budget"), ("revenue", "revenue"),
        ("profit", "profit summary"), ("summary", "summary"), ("plan", "summary"), ("actual", "costs summary"), ("total", "summary"),
        ("export", "summary")] if slot in slots), None)
    if report is None:
        return _refuse("Copilot kế hoạch chưa có báo cáo này.")
    return Reading(f"{'export' if 'export' in slots else 'show'} {report}{scope}" + (" to Excel" if "export" in slots else ""))


def note(english: str) -> str:
    return f"_Đã hiểu câu hỏi là: “{english}”_\n\n"

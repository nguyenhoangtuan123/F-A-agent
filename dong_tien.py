"""Phần tính của Trợ lý dòng tiền: dự báo 13 tuần, thử phương án và phân bổ tiền.

Mọi số tiền tính bằng triệu đồng. Không dùng AI: cùng số liệu luôn ra cùng kết quả.
File Excel dùng chung mẫu "Dự báo" / "Lịch thu chi" của nhóm; các cột I-K là phần thêm, không bắt buộc.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from io import BytesIO
from itertools import combinations

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SO_TUAN = 13
NHOM_CHI = ["Lương", "Thuế, bảo hiểm", "Trả nợ vay", "Nhập hàng", "Vận hành", "Khác"]
KICH_BAN = {"tot": "Khách trả đúng hạn", "thuong": "Khách trả như thường lệ", "xau": "Khách trả chậm thêm 15 ngày"}
TRE_THEM = {"tot": None, "thuong": 0, "xau": 15}
COT = ["Ngày dự kiến", "Loại", "Đối tác / nội dung", "Chứng từ / đợt", "Giá trị đợt", "Đã thanh toán", "Còn dự kiến",
       "Nguồn đối chiếu", "Nhóm chi", "Hoãn được?", "Khách thường trễ (ngày)"]
_TU_KHOA = {"Lương": ("lương", "thưởng"), "Thuế, bảo hiểm": ("thuế", "bảo hiểm", "bhxh"), "Trả nợ vay": ("vay", "lãi", "trả nợ"),
            "Vận hành": ("thuê", "điện", "nước", "vận hành", "xăng", "internet"),
            "Nhập hàng": ("nhà cung cấp", "ncc", "nhập", "vật tư", "mua hàng", "xi măng", "thép", "cát", "gạch")}


@dataclass(frozen=True)
class Khoan:
    ngay: date
    loai: str
    ten: str
    ma: str
    gia_tri: Decimal
    da_tra: Decimal = Decimal(0)
    nguon: str = ""
    nhom: str = ""
    hoan: bool = False
    tre: int = 0
    dong: int = 0

    @property
    def con_lai(self) -> Decimal:
        return self.gia_tri - self.da_tra


@dataclass(frozen=True)
class DuLieu:
    bat_dau: date
    tong_tien: Decimal
    han_che: Decimal
    du_phong: Decimal
    khoan: tuple[Khoan, ...] = ()

    @property
    def kha_dung(self) -> Decimal:
        return self.tong_tien - self.han_che


@dataclass
class Tuan:
    so: int
    tu: date
    dau: Decimal
    thu: Decimal = Decimal(0)
    chi: Decimal = Decimal(0)
    cuoi: Decimal = Decimal(0)
    thap_nhat: Decimal = Decimal(0)
    ngay_thap: date | None = None
    khoan: list = field(default_factory=list)  # (ngày tính, Khoan, số tiền)


@dataclass(frozen=True)
class PhuongAn:
    ma: str
    kieu: str  # thu_som, hoan, chia
    dong: int
    ten: str
    so_tien: Decimal
    ngay_moi: date
    rui_ro: str


def tien(so) -> str:
    """1250.5 -> '1.250,5 triệu'."""
    so = Decimal(so).quantize(Decimal("0.1"))
    chu = f"{abs(so):,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".").removesuffix(",0")
    return ("-" if so < 0 else "") + chu + " triệu"


def ngay_vn(ngay) -> str:
    return f"{ngay:%d/%m/%Y}"


def doan_nhom(ten: str) -> str:
    chu = ten.lower()
    return next((nhom for nhom, tu in _TU_KHOA.items() if any(t in chu for t in tu)), "Khác")


def _trong(gia_tri) -> bool:
    return gia_tri is None or gia_tri != gia_tri or str(gia_tri).strip() in ("", "NaT", "None")


def _so(gia_tri):
    if isinstance(gia_tri, bool):
        raise ValueError
    try:
        so = Decimal(str(gia_tri).strip())
    except InvalidOperation:
        raise ValueError from None
    if not so.is_finite() or so < 0:
        raise ValueError
    return so


def _ngay(gia_tri):
    if isinstance(gia_tri, datetime):
        return gia_tri.date()
    if isinstance(gia_tri, date):
        return gia_tri
    return datetime.strptime(str(gia_tri).strip(), "%d/%m/%Y").date()


def kiem_tra(dau_ky: dict, dong: list[dict]) -> tuple[DuLieu | None, list[str], list[str]]:
    """Trả về (dữ liệu, lỗi phải sửa, điều nên xem lại). Có lỗi thì không có dữ liệu."""
    loi, nhac, khoan, da_gap = [], [], [], {}
    so_dau = {}
    for khoa, ten in (("tong_tien", "Tổng tiền đang có"), ("han_che", "Tiền không được dùng"), ("du_phong", "Mức dự phòng")):
        try:
            so_dau[khoa] = _so(0 if khoa == "han_che" and _trong(dau_ky.get(khoa)) else dau_ky.get(khoa))
        except ValueError:
            loi.append(f"{ten}: hãy nhập một số từ 0 trở lên.")
    try:
        bat_dau = _ngay(dau_ky.get("bat_dau"))
    except (ValueError, TypeError):
        loi.append("Ngày bắt đầu: hãy chọn một ngày.")
    if "tong_tien" in so_dau and so_dau.get("han_che", 0) > so_dau["tong_tien"]:
        loi.append("Tiền không được dùng đang lớn hơn tổng tiền đang có.")
    for so_dong, d in enumerate(dong, 1):
        if all(_trong(d.get(c)) for c in COT if c not in ("Loại", "Hoãn được?", "Còn dự kiến", "Đã thanh toán", "Khách thường trễ (ngày)")):
            continue
        o = f"Dòng {so_dong}"
        ten = "" if _trong(d.get(COT[2])) else str(d[COT[2]]).strip()
        if ten:
            o += f" ({ten})"
        truoc = len(loi)
        try:
            ngay = _ngay(d.get(COT[0]))
        except (ValueError, TypeError):
            loi.append(f"{o}: chưa có ngày, hoặc ngày chưa đúng dạng ngày/tháng/năm.")
        if d.get("Loại") not in ("Thu", "Chi"):
            loi.append(f"{o}: hãy chọn Thu hoặc Chi.")
        if not ten:
            loi.append(f"{o}: hãy ghi tên khách, nhà cung cấp hoặc nội dung.")
        try:
            gia_tri = _so(d.get(COT[4]))
        except ValueError:
            loi.append(f"{o}: số tiền phải là một số từ 0 trở lên.")
            gia_tri = None
        try:
            da_tra = _so(0 if _trong(d.get(COT[5])) else d[COT[5]])
            if gia_tri is not None and da_tra > gia_tri:
                loi.append(f"{o}: phần đã trả lớn hơn số tiền của khoản này.")
        except ValueError:
            loi.append(f"{o}: phần đã trả phải là một số từ 0 trở lên.")
        try:
            tre_so = _so(0 if _trong(d.get(COT[10])) else d[COT[10]])
            if tre_so != int(tre_so) or tre_so > 365:
                raise ValueError
        except ValueError:
            loi.append(f"{o}: số ngày khách thường trễ phải là số nguyên từ 0 đến 365.")
        if len(loi) > truoc:
            continue
        chu = lambda cot: "" if _trong(d.get(cot)) else str(d[cot]).strip()
        loai = d["Loại"]
        nhom = chu(COT[8])
        khoa = (loai, ten.lower(), chu(COT[3]).lower(), ngay, gia_tri)
        if khoa in da_gap:
            nhac.append(f"{o}: giống hệt dòng {da_gap[khoa]}. Nếu nhập trùng, hãy xóa một dòng.")
        da_gap.setdefault(khoa, so_dong)
        if gia_tri >= 100_000:
            nhac.append(f"{o}: {tien(gia_tri)} đồng là rất lớn. Số tiền ở đây tính bằng triệu đồng.")
        khoan.append(Khoan(ngay, loai, ten, chu(COT[3]), gia_tri, da_tra, chu(COT[7]),
                           (nhom if nhom in NHOM_CHI else doan_nhom(ten)) if loai == "Chi" else "",
                           loai == "Chi" and chu(COT[9]).lower() in ("có", "co", "x", "true"), int(tre_so), so_dong))
    if not khoan and not loi:
        loi.append("Chưa có khoản thu hoặc chi nào.")
    if loi:
        return None, loi, nhac
    return DuLieu(bat_dau, so_dau["tong_tien"], so_dau["han_che"], so_dau["du_phong"], tuple(khoan)), [], nhac


# ---------- Dự báo

def no_qua_han(dl: DuLieu) -> list[Khoan]:
    return [k for k in dl.khoan if k.loai == "Thu" and k.ngay < dl.bat_dau and k.con_lai > 0]


def _lich(dl, kich_ban, phuong_an):
    """Các khoản kèm ngày tiền thực sự vào/ra. Khách đã quá hạn không được tính cho tới khi có ngày thu mới."""
    theo_dong = {p.dong: p for p in phuong_an}
    for k in dl.khoan:
        if k.con_lai <= 0:
            continue
        p = theo_dong.get(k.dong)
        if p and p.kieu == "chia":
            nua = (k.con_lai / 2).quantize(Decimal("0.01"))
            yield max(k.ngay, dl.bat_dau), k, k.con_lai - nua
            yield p.ngay_moi, k, nua
        elif p:
            yield p.ngay_moi, k, k.con_lai
        elif k.loai == "Chi":
            yield max(k.ngay, dl.bat_dau), k, k.con_lai
        elif k.ngay >= dl.bat_dau:
            them = TRE_THEM[kich_ban]
            yield k.ngay + timedelta(days=0 if them is None else k.tre + them), k, k.con_lai


def du_bao(dl: DuLieu, kich_ban="thuong", phuong_an=()) -> list[Tuan]:
    lich = sorted(_lich(dl, kich_ban, phuong_an), key=lambda x: (x[0], x[1].loai == "Thu"))
    so_du, ket_qua = dl.kha_dung, []
    for i in range(SO_TUAN):
        tu = dl.bat_dau + timedelta(weeks=i)
        t = Tuan(i + 1, tu, so_du, thap_nhat=so_du, ngay_thap=tu)
        # Trong cùng ngày, trừ tiền chi trước để không bỏ sót lúc thiếu.
        for ngay, k, so in lich:
            if not tu <= ngay < tu + timedelta(days=7):
                continue
            t.khoan.append((ngay, k, so))
            if k.loai == "Thu":
                t.thu += so
                so_du += so
            else:
                t.chi += so
                so_du -= so
            if so_du < t.thap_nhat:
                t.thap_nhat, t.ngay_thap = so_du, ngay
        t.cuoi = so_du
        ket_qua.append(t)
    return ket_qua


def tuan_day(tuan: list[Tuan]) -> Tuan:
    return min(tuan, key=lambda t: t.thap_nhat)


def thieu(dl: DuLieu, tuan: list[Tuan]) -> Decimal:
    return max(Decimal(0), dl.du_phong - tuan_day(tuan).thap_nhat)


def trang_thai(so_du, du_phong) -> str:
    return "Thiếu tiền" if so_du < 0 else "Dưới dự phòng" if so_du < du_phong else "Đủ tiền"


# ---------- Thử phương án

def cac_phuong_an(dl: DuLieu, kich_ban="thuong") -> list[PhuongAn]:
    day = tuan_day(du_bao(dl, kich_ban))
    if day.thap_nhat >= dl.du_phong:
        return []
    ngay_can, ngay_sau = max(dl.bat_dau, day.ngay_thap - timedelta(days=1)), day.ngay_thap + timedelta(days=14)
    lich = {k.dong: ngay for ngay, k, _ in _lich(dl, kich_ban, ())}
    ra = []
    for k in sorted(dl.khoan, key=lambda k: -k.con_lai):
        if k.con_lai <= 0:
            continue
        if k.loai == "Thu" and k.ngay < dl.bat_dau:
            ra.append(PhuongAn(f"thu-{k.dong}", "thu_som", k.dong, f"Nhắc {k.ten} trả khoản quá hạn", k.con_lai, ngay_can,
                               "Phụ thuộc vào khách. Khách đã trễ hạn nên cần gọi sớm."))
        elif k.loai == "Thu" and day.ngay_thap <= lich[k.dong] <= day.ngay_thap + timedelta(days=28):
            ra.append(PhuongAn(f"thu-{k.dong}", "thu_som", k.dong, f"Đề nghị {k.ten} trả sớm", k.con_lai, ngay_can,
                               "Phụ thuộc vào khách. Có thể phải giảm giá hoặc ưu đãi."))
        elif k.loai == "Chi" and k.hoan and lich[k.dong] <= day.ngay_thap:
            ra += [PhuongAn(f"hoan-{k.dong}", "hoan", k.dong, f"Xin hoãn: {k.ten}", k.con_lai, ngay_sau,
                            "Cần bên nhận tiền đồng ý. Xem lại hợp đồng về phí trả chậm."),
                   PhuongAn(f"chia-{k.dong}", "chia", k.dong, f"Chia 2 đợt: {k.ten}", k.con_lai, ngay_sau,
                            "Cần bên nhận tiền đồng ý. Dễ xin hơn hoãn toàn bộ.")]
    return ra


def goi_y(dl: DuLieu, kich_ban="thuong", toi_da=10):
    """Thử tối đa 10 cách; ưu tiên đủ tiền, ít phụ thuộc khách, ít thay đổi. Trả về (cách chọn, số cách đã thử)."""
    ung_vien = cac_phuong_an(dl, kich_ban)
    if not ung_vien:
        return (), 0
    con, ngay_goc = {}, {k.dong: k.ngay for k in dl.khoan}
    thu = lambda bo: con.setdefault(tuple(p.ma for p in bo), (thieu(dl, du_bao(dl, kich_ban, bo)), bo))
    for p in ung_vien[:6]:
        thu((p,))
    xep = [bo[0] for _, bo in sorted(con.values(), key=lambda x: x[0])]
    nhom = [bo for n in (2, 3) for bo in combinations(xep, n) if len({p.dong for p in bo}) == n]
    for bo in nhom:
        if len(con) >= toi_da or any(so == 0 for so, _ in con.values()):
            break
        thu(bo)
    tot = min(con.values(), key=lambda x: (x[0], sum(p.kieu == "thu_som" for p in x[1]), len(x[1]), sum(p.kieu == "hoan" for p in x[1]),
                                         sum(abs((p.ngay_moi - ngay_goc[p.dong]).days) for p in x[1])))
    return tot[1], len(con)


# ---------- Phân bổ tiền cho hoạt động

def phan_bo(dl: DuLieu, so_tuan=4, thu_tu=NHOM_CHI, kich_ban="thuong", phuong_an=()):
    """Chia tiền sẽ có trong kỳ cho từng nhóm chi theo thứ tự ưu tiên, sau cùng là mức dự phòng."""
    ca_quy = du_bao(dl, kich_ban, phuong_an)
    tuan = ca_quy[:so_tuan]
    tong = dl.kha_dung + sum(t.thu for t in tuan)
    con, dong = max(Decimal(0), tong), []
    for nhom in thu_tu:
        can = sum((so for t in tuan for _, k, so in t.khoan if k.loai == "Chi" and k.nhom == nhom), Decimal(0))
        co = min(can, con)
        con -= co
        dong.append({"nhom": nhom, "can": can, "co": co, "thieu": can - co})
    giu = min(dl.du_phong, con)
    dong.append({"nhom": "Giữ dự phòng", "can": dl.du_phong, "co": giu, "thieu": dl.du_phong - giu})
    # Tiền dư kỳ này có thể đã cần cho tuần sau, nên chỉ phần không làm hụt cả 13 tuần mới là dùng thêm được.
    dung_them = max(Decimal(0), min(con - giu, tuan_day(ca_quy).thap_nhat - dl.du_phong))
    return {"dung_them": dung_them, "tong": tong, "dong": dong, "con_lai": con - giu, "day": tuan_day(tuan)}


# ---------- Thư và tin nhắn

def thu_nhac(dl: DuLieu, k: Khoan, cong_ty: str) -> tuple[str, str]:
    """(mức nhắc, nội dung). Chỉ soạn để người dùng tự gửi."""
    tre = (dl.bat_dau - k.ngay).days
    ma = f" theo chứng từ {k.ma}" if k.ma else ""
    so = f"{tien(k.con_lai)} đồng"
    if tre <= 0:
        muc, y = "Đề nghị trả sớm", (f"Khoản {so}{ma} đến hạn ngày {ngay_vn(k.ngay)}. Nếu thuận tiện, bên em mong anh/chị thu xếp "
                                    "thanh toán sớm hơn. Anh/chị cho em biết ngày có thể chuyển nhé.")
    elif tre <= 30:
        muc, y = "Nhắc nhẹ", (f"Khoản {so}{ma} đã đến hạn ngày {ngay_vn(k.ngay)}. Có thể anh/chị bận nên chưa kịp xử lý, "
                             "nhờ anh/chị kiểm tra và cho em biết ngày dự kiến chuyển.")
    else:
        muc = "Đề nghị lịch trả" if tre <= 60 else "Nên gọi điện trước"
        y = (f"Khoản {so}{ma} đã quá hạn {tre} ngày (hạn {ngay_vn(k.ngay)}). Nhờ anh/chị xác nhận ngày thanh toán, "
             "hoặc đề xuất lịch trả theo từng đợt để hai bên cùng theo dõi.")
    return muc, f"Kính gửi {k.ten},\n\n{y}\n\nNếu anh/chị đã thanh toán, xin bỏ qua thư này. Cảm ơn anh/chị.\n\n{cong_ty or '[Tên công ty]'}"


def tin_tom_tat(dl: DuLieu, kich_ban="thuong", phuong_an=()) -> str:
    tuan = du_bao(dl, kich_ban, phuong_an)
    day, hut = tuan_day(tuan), thieu(dl, tuan)
    dong = [f"DÒNG TIỀN 13 TUẦN, từ {ngay_vn(dl.bat_dau)}", f"Tiền dùng được hôm nay: {tien(dl.kha_dung)}",
            f"Thấp nhất: {tien(day.thap_nhat)} vào ngày {ngay_vn(day.ngay_thap)} (tuần {day.so})",
            f"Thiếu so với mức dự phòng {tien(dl.du_phong)}: {tien(hut)}" if hut else f"Luôn trên mức dự phòng {tien(dl.du_phong)}"]
    if phuong_an:
        dong += ["Với giả định:"] + [f"- {p.ten} ({tien(p.so_tien)}), ngày mới {ngay_vn(p.ngay_moi)}" for p in phuong_an]
    if no := no_qua_han(dl):
        dong.append(f"Khách đang quá hạn: {tien(sum(k.con_lai for k in no))} ({len(no)} khoản)")
    return "\n".join(dong + [f"Tính theo: {KICH_BAN[kich_ban].lower()}."])


# ---------- Excel

def doc_excel(nguon) -> tuple[dict, list[dict]]:
    """Đọc file mẫu. Ô sai vẫn được giữ để người dùng sửa ngay trên màn hình."""
    try:
        sach = load_workbook(nguon, read_only=True)
    except Exception as exc:
        raise ValueError("Không mở được file. Hãy lưu lại dạng Excel (.xlsx), không đặt mật khẩu.") from exc
    try:
        thieu_trang = [t for t in ("Dự báo", "Lịch thu chi") if t not in sach.sheetnames]
        if thieu_trang:
            raise ValueError(f"File thiếu trang “{'” và “'.join(thieu_trang)}”. Hãy dùng file mẫu tải từ trang này.")
        o = sach["Dự báo"]
        dau_ky = {"bat_dau": o["B4"].value, "tong_tien": o["B5"].value, "han_che": o["B6"].value, "du_phong": o["B8"].value}
        dong = []
        for hang in sach["Lịch thu chi"].iter_rows(min_row=6, max_col=11, max_row=5005, values_only=True):
            hang = list(hang) + [None] * (11 - len(hang))
            if all(_trong(v) for i, v in enumerate(hang) if i != 6):
                continue
            dong.append(dict(zip(COT, hang)))
        return dau_ky, dong
    finally:
        sach.close()


def ghi_excel(dau_ky: dict, dong: list[dict]) -> bytes:
    sach = Workbook()
    a, b = sach.active, sach.create_sheet("Lịch thu chi")
    a.title = "Dự báo"
    xanh, dam = PatternFill("solid", fgColor="E3F2EC"), Font(bold=True)
    a["A1"], a["A2"] = "Dự báo dòng tiền 13 tuần   |   Triệu đồng", "Điền các ô màu xanh, rồi điền trang Lịch thu chi."
    for hang, (ten, khoa) in {4: ("Ngày bắt đầu tuần 1", "bat_dau"), 5: ("Tổng tiền đầu kỳ (gồm ký quỹ)", "tong_tien"),
                              6: ("Tiền bị hạn chế sử dụng", "han_che"), 8: ("Mức dự phòng mong muốn", "du_phong")}.items():
        a[f"A{hang}"], a[f"B{hang}"] = ten, _o_excel(dau_ky.get(khoa))
        a[f"B{hang}"].fill = xanh
    a["B4"].number_format = "dd/mm/yyyy"
    a["A7"], a["B7"] = "Tiền khả dụng đầu kỳ", "=B5-B6"
    for cot, ten in enumerate(("Tuần", "Từ ngày", "Tiền đầu tuần", "Dự kiến thu", "Dự kiến chi", "Tiền cuối tuần"), 1):
        a.cell(11, cot, ten).font = dam
    tong = lambda loai, h: (f"=SUMIFS('Lịch thu chi'!$G$6:$G$5005,'Lịch thu chi'!$B$6:$B$5005,\"{loai}\",'Lịch thu chi'!$A$6:$A$5005,"
                            f"\">=\"&B{h},'Lịch thu chi'!$A$6:$A$5005,\"<\"&B{h}+7)")
    for i in range(SO_TUAN):
        h = 12 + i
        for cot, v in enumerate((i + 1, "=B4" if not i else f"=B{h-1}+7", "=B7" if not i else f"=F{h-1}", tong("Thu", h), tong("Chi", h),
                                 f"=C{h}+D{h}-E{h}"), 1):
            a.cell(h, cot, v)
        a.cell(h, 2).number_format = "dd/mm/yyyy"
    a["A26"] = "Bảng này tính theo ngày dự kiến đã nhập, chưa tính khách trả trễ và khoản đã quá hạn. Trang web có tính."
    b["A1"] = "Lịch thu chi   |   Triệu đồng"
    b["A2"] = "Mỗi dòng là một lần thu hoặc chi. Ghi số dương, chọn Thu hoặc Chi. Cột I đến K không bắt buộc."
    for cot, ten in enumerate(COT, 1):
        b.cell(5, cot, ten).font = dam
        b.cell(5, cot).fill = xanh
        b.column_dimensions[b.cell(5, cot).column_letter].width = 28 if cot == 3 else 17
    a.column_dimensions["A"].width = 32
    for cot in "BCDEF":
        a.column_dimensions[cot].width = 16
    for h in range(6, max(206, 6 + len(dong))):
        d = dong[h - 6] if h - 6 < len(dong) else {}
        for cot, ten in enumerate(COT, 1):
            o = b.cell(h, cot, None if cot == 7 else _o_excel(d.get(ten)))
            if o.data_type == "f":  # Chữ bắt đầu bằng "=" do người dùng nhập không được thành công thức.
                o.data_type = "s"
        b.cell(h, 1).number_format = "dd/mm/yyyy"
        b.cell(h, 7, f'=IF(E{h}="","",E{h}-F{h})')
    for cot, chon in (("B", "Thu,Chi"), ("J", "Có,Không")):
        kt = DataValidation(type="list", formula1=f'"{chon}"', allow_blank=True)
        b.add_data_validation(kt)
        kt.add(f"{cot}6:{cot}5005")
    c = sach.create_sheet("Danh mục")
    for h, nhom in enumerate(NHOM_CHI, 1):
        c.cell(h, 1, nhom)
    kt = DataValidation(type="list", formula1=f"='Danh mục'!$A$1:$A${len(NHOM_CHI)}", allow_blank=True)
    b.add_data_validation(kt)
    kt.add("I6:I5005")
    b.freeze_panes = "A6"
    ra = BytesIO()
    sach.save(ra)
    return ra.getvalue()


def _o_excel(v):
    if _trong(v):
        return None
    if isinstance(v, Decimal):
        return float(v)
    if hasattr(v, "to_pydatetime"):
        return v.to_pydatetime()
    return v.item() if hasattr(v, "item") else v


def vi_du(hom_nay: date | None = None) -> tuple[dict, list[dict]]:
    """Công ty vật liệu xây dựng giả lập, bắt đầu từ thứ Hai tuần này."""
    hom_nay = hom_nay or date.today()
    t0 = hom_nay - timedelta(days=hom_nay.weekday())
    N = lambda tuan, thu=0: t0 + timedelta(days=(tuan - 1) * 7 + thu)
    dong = [
        (N(-4, 2), "Thu", "Đại lý Tân Thành", "HD-098", 180, 0, "", "", 14), (N(-1, 0), "Thu", "Nhà thầu Hưng Thịnh", "HD-107", 150, 30, "", "", 20),
        (N(1, 2), "Thu", "Cửa hàng Minh Phát", "HD-110", 300, 0, "", "", 0), (N(1, 4), "Chi", "Điện, nước, xăng xe", "VH-12", 40, 0, "Vận hành", "Không", 0),
        (N(2, 1), "Chi", "Nhà cung cấp xi măng Hà Tiên", "XM-31", 350, 0, "Nhập hàng", "Không", 0), (N(2, 3), "Thu", "Công ty Hòa Bình", "HD-112", 280, 0, "", "", 7),
        (N(3, 4), "Chi", "Lương nhân viên", "L-01", 260, 0, "Lương", "Không", 0), (N(3, 2), "Thu", "Đại lý Phú Quý", "HD-115", 150, 0, "", "", 0),
        (N(4, 0), "Chi", "Tiền thuê kho", "TK-01", 45, 0, "Vận hành", "Không", 0), (N(4, 1), "Thu", "Cửa hàng Minh Phát", "HD-118", 320, 0, "", "", 10),
        (N(5, 2), "Chi", "Nhà cung cấp thép Miền Nam, đợt 1", "TH-20", 480, 0, "Nhập hàng", "Có", 0), (N(5, 4), "Chi", "Điện, nước, xăng xe", "VH-01", 40, 0, "Vận hành", "Không", 0),
        (N(6, 2), "Chi", "Thuế GTGT", "T-04", 120, 0, "Thuế, bảo hiểm", "Không", 0), (N(6, 3), "Thu", "Công ty Hòa Bình", "HD-121", 200, 0, "", "", 14),
        (N(7, 1), "Chi", "Nhà cung cấp thép Miền Nam, đợt 2", "TH-21", 200, 0, "Nhập hàng", "Có", 0), (N(7, 2), "Chi", "Trả nợ vay ngân hàng", "V-07", 60, 0, "Trả nợ vay", "Không", 0),
        (N(7, 4), "Chi", "Lương và thưởng nhân viên", "L-02", 300, 0, "Lương", "Không", 0), (N(8, 1), "Thu", "Đại lý Phú Quý", "HD-124", 420, 0, "", "", 7),
        (N(9, 2), "Thu", "Nhà thầu Hưng Thịnh", "HD-126", 380, 0, "", "", 14), (N(9, 0), "Chi", "Tiền thuê kho", "TK-02", 45, 0, "Vận hành", "Không", 0),
        (N(10, 2), "Chi", "Nhà cung cấp xi măng Hà Tiên", "XM-35", 250, 0, "Nhập hàng", "Có", 0), (N(11, 4), "Chi", "Lương nhân viên", "L-03", 260, 0, "Lương", "Không", 0),
        (N(11, 1), "Thu", "Công ty Hòa Bình", "HD-130", 350, 0, "", "", 7), (N(12, 3), "Thu", "Cửa hàng Minh Phát", "HD-133", 300, 0, "", "", 0),
        (N(13, 0), "Chi", "Tiền thuê kho", "TK-03", 45, 0, "Vận hành", "Không", 0)]
    ten = [c for c in COT if c not in ("Còn dự kiến", "Nguồn đối chiếu")]
    return ({"bat_dau": t0, "tong_tien": 1050, "han_che": 100, "du_phong": 500},
            [dict(zip(ten, d)) | {"Nguồn đối chiếu": "Số liệu ví dụ"} for d in dong])

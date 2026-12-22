"""Trang web Trợ lý dòng tiền cho chủ doanh nghiệp và kế toán, không cần biết code.

Chạy bằng cách nhấp đúp tro-ly-dong-tien.bat.
"""
from __future__ import annotations

from datetime import date, timedelta
import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dong_tien as dt

BUOC = ["1. Số liệu", "2. Dự báo", "3. Xoay tiền", "4. Chia tiền", "5. Việc cần làm"]
MAU = {"Đủ tiền": "#0ca30c", "Dưới dự phòng": "#fab219", "Thiếu tiền": "#d03b3b"}
DAU = {"Đủ tiền": "✓", "Dưới dự phòng": "!", "Thiếu tiền": "✕"}
FILE_LUU = Path(os.getenv("DONG_TIEN_FILE") or Path(__file__).parent / "data" / "dong_tien.xlsx")
EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title="Trợ lý dòng tiền", page_icon="💧", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""<style>
[data-testid="stMainBlockContainer"]{max-width:960px;padding-top:2.5rem}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{min-height:3rem}
.ket-luan{border-left:6px solid var(--mau);background:#fff;padding:1.1rem 1.3rem;border-radius:.5rem;margin:.5rem 0 1rem;box-shadow:0 1px 3px #0002}
.stSkillsNudge{display:none}  /* Lời mời cài đặt dành cho lập trình viên */
.ket-luan b{font-size:1.45rem;line-height:1.35;display:block;margin-bottom:.3rem}
</style>""", unsafe_allow_html=True)


def den(buoc):
    st.session_state.buoc = BUOC[buoc - 1]


def dat_so_lieu(dau_ky, dong, vi_du=False):
    """Đưa số liệu mới vào bảng; đổi phiên bản để ô nhập nhận giá trị mới."""
    s = st.session_state
    s.dau_ky, s.dong, s.vi_du = dau_ky, dong, vi_du
    s.phien_ban = s.get("phien_ban", 0) + 1
    xoa_phuong_an()


def xoa_phuong_an():
    for khoa in [k for k in st.session_state if str(k).startswith(("pa_", "thu_"))]:
        del st.session_state[khoa]


def mo_vi_du():
    dat_so_lieu(*dt.vi_du(), vi_du=True)
    den(2)


def mo_bang_trong():
    hom_nay = date.today()
    dat_so_lieu({"bat_dau": hom_nay - timedelta(days=hom_nay.weekday()), "tong_tien": None, "han_che": 0, "du_phong": None}, [])


def mo_lan_truoc():
    try:
        dat_so_lieu(*dt.doc_excel(str(FILE_LUU)))
    except (ValueError, KeyError):
        st.session_state.thong_bao = "Không mở được số liệu lần trước. Hãy tải file Excel bạn đã lưu."


def ve_dau():
    for khoa in ("dau_ky", "dong", "vi_du"):
        st.session_state.pop(khoa, None)
    xoa_phuong_an()


def ket_luan(tieu_de, giai_thich, trang_thai):
    st.markdown(f'<div class="ket-luan" style="--mau:{MAU[trang_thai]}"><b>{DAU[trang_thai]} {tieu_de}</b>{giai_thich}</div>',
                unsafe_allow_html=True)


def phuong_an_dang_chon(dl, kich_ban):
    ra = []
    for p in dt.cac_phuong_an(dl, kich_ban):
        chon = st.session_state.get(f"pa_{p.dong}")
        if (p.kieu == "thu_som" and chon is True) or chon == p.kieu:
            ra.append(p)
    return tuple(ra)


# ---------- 1. Số liệu

def trang_so_lieu():
    if "dau_ky" not in st.session_state:
        st.subheader("Bắt đầu từ đâu?")
        st.write("Chọn một cách. Bạn có thể đổi lại bất cứ lúc nào.")
        with st.container(border=True):
            st.markdown("**Xem thử trước**  \nMở số liệu của một công ty vật liệu xây dựng giả lập để xem trang này làm được gì.")
            st.button("Xem ví dụ", type="primary", on_click=mo_vi_du, key="mo_vi_du")
        with st.container(border=True):
            st.markdown("**Tôi có file Excel theo mẫu**  \nChưa có thì tải mẫu về, điền các ô màu xanh rồi tải lên lại.")
            thu_hai = date.today() - timedelta(days=date.today().weekday())
            st.download_button("Tải file mẫu", dt.ghi_excel({"bat_dau": thu_hai, "han_che": 0}, []), "Mau dong tien.xlsx", EXCEL)
            tep = st.file_uploader("Tải file đã điền", type=["xlsx"], key="tep")
            if tep:
                if tep.size > 5_000_000:
                    st.error("File lớn hơn 5 MB. Hãy bỏ bớt trang không cần thiết.")
                else:
                    try:
                        dat_so_lieu(*dt.doc_excel(tep))
                    except ValueError as loi:
                        st.error(str(loi))
                    else:
                        st.rerun()
        with st.container(border=True):
            st.markdown("**Nhập ngay trên trang này**  \nPhù hợp khi chỉ có vài chục khoản.")
            st.button("Mở bảng trống", on_click=mo_bang_trong, key="mo_trong")
        if FILE_LUU.exists():
            with st.container(border=True):
                st.markdown("**Làm tiếp**  \nMở lại số liệu đã lưu trên máy này.")
                st.button("Mở số liệu lần trước", on_click=mo_lan_truoc, key="mo_cu")
        return

    s, v = st.session_state, st.session_state.phien_ban
    if s.get("vi_du"):
        st.info("Đây là số liệu ví dụ, không phải của công ty bạn.")
    st.subheader("Số liệu của bạn")
    st.caption("Mọi số tiền tính bằng **triệu đồng**. Ví dụ: 250 triệu thì ghi 250, 1 tỷ 2 thì ghi 1200.")
    with st.form(f"form_{v}", border=False):
        cot = st.columns(2)
        so = lambda o, nhan, khoa, giup: o.number_input(nhan, min_value=0.0, value=_so_hoac_trong(s.dau_ky.get(khoa)), step=10.0,
                                                       format="%.10g", help=giup, key=f"{khoa}_{v}")
        try:
            ngay = dt._ngay(s.dau_ky.get("bat_dau"))
        except (ValueError, TypeError):
            ngay = None
        dau_ky = {"bat_dau": cot[0].date_input("Tính từ ngày", ngay, format="DD/MM/YYYY", key=f"ngay_{v}",
                                              help="Ngày mà số tiền bên dưới là đúng. Thường là thứ Hai tuần này."),
                  "tong_tien": so(cot[1], "Tổng tiền đang có", "tong_tien", "Cộng tiền mặt và số dư mọi tài khoản ngân hàng."),
                  "han_che": so(cot[0], "Trong đó, tiền không được dùng", "han_che", "Ví dụ tiền ký quỹ. Không có thì để 0."),
                  "du_phong": so(cot[1], "Mức dự phòng", "du_phong", "Số tiền ít nhất bạn muốn luôn còn trong tài khoản.")}
        st.markdown("**Các khoản sẽ thu và sẽ chi**")
        st.caption("Mỗi dòng là một lần thu hoặc chi. Bấm dòng trống cuối bảng để thêm. Muốn xóa, chọn ô đầu dòng rồi bấm phím Delete.")
        bang = st.data_editor(_bang(s.dong), num_rows="dynamic", hide_index=True, width="stretch", height=420, key=f"bang_{v}",
            column_order=[c for c in dt.COT if c != "Còn dự kiến"], column_config={
                dt.COT[0]: st.column_config.DateColumn("Ngày", format="DD/MM/YYYY", help="Ngày dự kiến tiền vào hoặc ra."),
                dt.COT[1]: st.column_config.SelectboxColumn("Thu/Chi", options=["Thu", "Chi"], width="small"),
                dt.COT[2]: st.column_config.TextColumn("Khách, nhà cung cấp hoặc nội dung", width="medium"),
                dt.COT[3]: st.column_config.TextColumn("Số hóa đơn"),
                dt.COT[4]: st.column_config.NumberColumn("Số tiền", min_value=0, help="Triệu đồng"),
                dt.COT[5]: st.column_config.NumberColumn("Đã trả trước", min_value=0, help="Phần đã thanh toán. Để trống nếu chưa."),
                dt.COT[7]: st.column_config.TextColumn("Ghi chú"),
                dt.COT[8]: st.column_config.SelectboxColumn("Nhóm chi", options=dt.NHOM_CHI, help="Để trống thì trang tự đoán theo nội dung."),
                dt.COT[9]: st.column_config.SelectboxColumn("Hoãn được?", options=["Có", "Không"], help="Chỉ dành cho khoản chi."),
                dt.COT[10]: st.column_config.NumberColumn("Khách hay trễ (ngày)", min_value=0, max_value=365, step=1,
                                                       help="Khách này thường trả trễ bao nhiêu ngày? Không rõ thì để trống.")})
        gui = st.form_submit_button("Lưu và xem dự báo", type="primary", width="stretch")
    if gui:
        s.dau_ky, s.dong = dau_ky, bang.to_dict("records")
        xoa_phuong_an()
        dl, loi, _ = dt.kiem_tra(s.dau_ky, s.dong)
        if dl:
            if not s.get("vi_du"):
                _luu_tren_may()
            s.phien_ban += 1
            s.chuyen = BUOC[1]
            st.rerun()
        s.loi = True
    if s.pop("loi", False) or not gui:
        _, loi, nhac = dt.kiem_tra(s.dau_ky, s.dong)
        if loi and (gui or s.dong):
            st.error("Cần sửa trước khi xem dự báo:\n\n" + "\n".join(f"- {_an_toan(x)}" for x in loi[:12])
                     + (f"\n- … và {len(loi) - 12} chỗ khác" if len(loi) > 12 else ""))
        if nhac:
            st.warning("Nên xem lại:\n\n" + "\n".join(f"- {_an_toan(x)}" for x in nhac[:8]))
    st.button("Bắt đầu lại với số liệu khác", on_click=ve_dau, key="ve_dau")


def _so_hoac_trong(v):
    try:
        return float(dt._so(v))
    except ValueError:
        return None


def _an_toan(chu):
    """Tên do người dùng nhập không được đổi thành định dạng hoặc liên kết."""
    return "".join("\\" + c if c in "\\`*_[]<>$#~|:" else c for c in str(chu))


def _bang(dong):
    """Bảng đúng kiểu dữ liệu; ô sai trong file thành ô trống để sửa."""
    ra = []
    for d in dong:
        d = {c: d.get(c) for c in dt.COT}
        try:
            d[dt.COT[0]] = dt._ngay(d[dt.COT[0]])
        except (ValueError, TypeError):
            d[dt.COT[0]] = None
        for c in (dt.COT[4], dt.COT[5], dt.COT[10]):
            d[c] = _so_hoac_trong(d[c])
        for c in (dt.COT[1], dt.COT[2], dt.COT[3], dt.COT[7], dt.COT[8], dt.COT[9]):
            d[c] = None if dt._trong(d[c]) else str(d[c])
        ra.append(d)
    bang = pd.DataFrame(ra, columns=dt.COT)
    bang[dt.COT[0]] = pd.to_datetime(bang[dt.COT[0]])
    for c in (dt.COT[4], dt.COT[5], dt.COT[10]):
        bang[c] = bang[c].astype(float)
    for c in (dt.COT[1], dt.COT[2], dt.COT[3], dt.COT[7], dt.COT[8], dt.COT[9]):
        bang[c] = bang[c].astype(object)
    return bang


def _luu_tren_may():
    try:
        FILE_LUU.parent.mkdir(parents=True, exist_ok=True)
        tam = FILE_LUU.with_suffix(".tmp")
        tam.write_bytes(dt.ghi_excel(st.session_state.dau_ky, st.session_state.dong))
        if FILE_LUU.exists():
            FILE_LUU.replace(FILE_LUU.with_name(FILE_LUU.stem + "_ban_truoc.xlsx"))
        tam.replace(FILE_LUU)
    except OSError:
        st.session_state.thong_bao = "Chưa lưu được trên máy. Hãy tải file Excel ở bước 5 để giữ số liệu."


# ---------- 2. Dự báo

def bieu_do(dl, tuan, so_sanh=None):
    nhan = [dt.trang_thai(t.thap_nhat, dl.du_phong) for t in tuan]
    day = dt.tuan_day(tuan)
    hinh = go.Figure()
    for tt in MAU:
        chon = [t for t, n in zip(tuan, nhan) if n == tt]
        if chon:
            hinh.add_bar(x=[f"T{t.so}" for t in chon], y=[float(t.thap_nhat) for t in chon], name=f"{DAU[tt]} {tt}", marker_color=MAU[tt], width=.62,
                text=[dt.tien(t.thap_nhat).removesuffix(" triệu") if t is day else "" for t in chon], textposition="outside", cliponaxis=False,
                customdata=[[f"{t.tu:%d/%m}", dt.tien(t.thap_nhat), f"{t.ngay_thap:%d/%m}", dt.tien(t.cuoi)] for t in chon],
                hovertemplate="Tuần từ %{customdata[0]}<br>Thấp nhất: %{customdata[1]} (ngày %{customdata[2]})<br>Cuối tuần: %{customdata[3]}<extra></extra>")
    if so_sanh:
        hinh.add_scatter(x=[f"T{t.so}" for t in so_sanh], y=[float(t.thap_nhat) for t in so_sanh], name="Nếu không làm gì", mode="markers",
                         marker=dict(symbol="line-ew", size=20, line=dict(width=3, color="#52514e")), hovertemplate="Không làm gì: %{y:,.0f} triệu<extra></extra>")
    hinh.add_scatter(x=[f"T{t.so}" for t in tuan], y=[float(dl.du_phong)] * len(tuan), mode="lines", name=f"Mức dự phòng ({dt.tien(dl.du_phong)})",
                     line=dict(color="#0b0b0b", width=2, dash="dash"), hoverinfo="skip")
    hinh.update_layout(height=360, margin=dict(l=10, r=10, t=45, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", separators=",.",
                       font=dict(size=14, color="#0b0b0b"), legend=dict(orientation="h", y=1.18, x=0), dragmode=False,
                       xaxis=dict(categoryorder="array", categoryarray=[f"T{i}" for i in range(1, 14)], fixedrange=True),
                       yaxis=dict(title="Triệu đồng", gridcolor="#e6e5e1", zerolinecolor="#8a8984", fixedrange=True, tickformat=",.0f"))
    st.plotly_chart(hinh, width="stretch", config={"displayModeBar": False})


def bang_tuan(dl, tuan):
    so = lambda x: dt.tien(x).removesuffix(" triệu")
    st.dataframe(pd.DataFrame([{"Tuần": f"T{t.so}", "Từ ngày": dt.ngay_vn(t.tu), "Đầu tuần": so(t.dau), "Thu": so(t.thu), "Chi": so(t.chi), "Cuối tuần": so(t.cuoi),
        "Thấp nhất": so(t.thap_nhat), "Tình trạng": f"{DAU[dt.trang_thai(t.thap_nhat, dl.du_phong)]} {dt.trang_thai(t.thap_nhat, dl.du_phong)}"} for t in tuan]),
        hide_index=True, width="stretch", height=493)


def trang_du_bao(dl):
    kich_ban = st.session_state.kich_ban
    tuan = dt.du_bao(dl, kich_ban)
    day, hut = dt.tuan_day(tuan), dt.thieu(dl, tuan)
    tt = dt.trang_thai(day.thap_nhat, dl.du_phong)
    if not hut:
        ket_luan("13 tuần tới đủ tiền", f"Lúc thấp nhất là ngày {dt.ngay_vn(day.ngay_thap)}, bạn vẫn còn {dt.tien(day.thap_nhat)}.", tt)
    elif day.thap_nhat < 0:
        ket_luan(f"Tuần {day.so} thiếu {dt.tien(-day.thap_nhat)} để trả các khoản đến hạn",
                 f"Ngày căng nhất: {dt.ngay_vn(day.ngay_thap)}. Muốn giữ đủ mức dự phòng thì cần thêm {dt.tien(hut)}.", tt)
    else:
        ket_luan(f"Tuần {day.so} hụt {dt.tien(hut)} so với mức dự phòng",
                 f"Ngày {dt.ngay_vn(day.ngay_thap)} chỉ còn {dt.tien(day.thap_nhat)}, trong khi bạn muốn giữ ít nhất {dt.tien(dl.du_phong)}.", tt)
    if hut:
        st.button("Xem cách xoay tiền", type="primary", on_click=den, args=(3,), key="toi_3")
    st.markdown("#### Số tiền thấp nhất mỗi tuần")
    bieu_do(dl, tuan)

    st.markdown("#### Nếu khách trả nhanh hoặc chậm hơn thì sao?")
    for o, (ma, ten) in zip(st.columns(3), dt.KICH_BAN.items()):
        kq = dt.du_bao(dl, ma)
        d = dt.tuan_day(kq)
        ttk = dt.trang_thai(d.thap_nhat, dl.du_phong)
        with o.container(border=True):
            st.markdown(f"**{ten}**")
            st.markdown(f"### {dt.tien(d.thap_nhat)}")
            st.caption(f"{DAU[ttk]} {ttk} · thấp nhất ở tuần {d.so}")

    if hut:
        st.markdown(f"#### Vì sao tuần {day.so} căng?")
        chi = sorted((x for t in tuan[max(0, day.so - 3):day.so] for x in t.khoan if x[1].loai == "Chi" and x[0] <= day.ngay_thap), key=lambda x: -x[2])[:4]
        if chi:
            st.write("Các khoản chi lớn ngay trước thời điểm đó:")
            st.markdown("\n".join(f"- {_an_toan(k.ten)}: **{dt.tien(so)}**, ngày {n:%d/%m}" for n, k, so in chi))
    if no := dt.no_qua_han(dl):
        st.warning(f"Khách đang nợ quá hạn {dt.tien(sum(k.con_lai for k in no))}. Khoản này **chưa được tính** vào dự báo vì chưa biết ngày trả:\n\n"
                   + "\n".join(f"- {_an_toan(k.ten)}: {dt.tien(k.con_lai)}, trễ {(dl.bat_dau - k.ngay).days} ngày" for k in no))
    with st.expander("Xem bảng số từng tuần"):
        bang_tuan(dl, tuan)
        chon = st.selectbox("Xem các khoản của tuần", tuan, index=day.so - 1, format_func=lambda t: f"Tuần {t.so}, từ {dt.ngay_vn(t.tu)}", key="xem_tuan")
        if chon.khoan:
            st.dataframe(pd.DataFrame([{"Ngày": f"{n:%d/%m/%Y}", "Thu/Chi": k.loai, "Nội dung": k.ten, "Số hóa đơn": k.ma, "Số tiền": dt.tien(so),
                                        "Dòng nhập": k.dong} for n, k, so in chon.khoan]), hide_index=True, width="stretch")
        else:
            st.write("Tuần này không có khoản nào.")


# ---------- 3. Xoay tiền

def ap_dung_goi_y(dl, kich_ban):
    chon, da_thu = dt.goi_y(dl, kich_ban)
    xoa_phuong_an()
    for p in chon:
        st.session_state[f"pa_{p.dong}"] = True if p.kieu == "thu_som" else p.kieu
    st.session_state.da_thu = da_thu


def trang_xoay(dl):
    kich_ban = st.session_state.kich_ban
    cac = dt.cac_phuong_an(dl, kich_ban)
    goc = dt.du_bao(dl, kich_ban)
    if not cac:
        if dt.thieu(dl, goc):
            ket_luan("Chưa có cách nào để thử", "Không có khoản thu nào kéo sớm được, và chưa khoản chi nào được đánh dấu “Hoãn được?”. "
                     "Hãy xem lại ở bước 1, hoặc cân nhắc nguồn tiền khác như vay hoặc góp thêm vốn.", "Dưới dự phòng")
        else:
            ket_luan("Chưa cần xoay tiền", "Dự báo 13 tuần đều trên mức dự phòng.", "Đủ tiền")
        return
    ket_qua = st.container()
    st.markdown("#### Chọn cách muốn thử")
    st.caption("Đây chỉ là tính thử. Chưa có gì được gửi cho ai, số liệu gốc không đổi.")
    st.button("Gợi ý giúp tôi", on_click=ap_dung_goi_y, args=(dl, kich_ban), key="goi_y", type="primary")
    if st.session_state.get("da_thu"):
        st.caption(f"Đã thử {st.session_state.da_thu} cách; ưu tiên đủ tiền, ít phụ thuộc khách và ít thay đổi nhất.")
    hut_goc = dt.thieu(dl, goc)
    do = lambda p: hut_goc - dt.thieu(dl, dt.du_bao(dl, kich_ban, (p,)))
    thu, chi = [p for p in cac if p.kieu == "thu_som"], [p for p in cac if p.kieu == "hoan"]
    if thu:
        st.markdown("**Để tiền về sớm hơn**")
    for p in sorted(thu, key=do, reverse=True)[:6]:
        with st.container(border=True):
            st.checkbox(f"{_an_toan(p.ten)}: {dt.tien(p.so_tien)}", key=f"pa_{p.dong}")
            st.caption(f"Tiền về ngày {dt.ngay_vn(p.ngay_moi)}. Riêng cách này đỡ được {dt.tien(do(p))}. {p.rui_ro}")
    if chi:
        st.markdown("**Để tiền ra chậm hơn**")
    for p in chi:
        chia = next(q for q in cac if q.dong == p.dong and q.kieu == "chia")
        with st.container(border=True):
            st.session_state.setdefault(f"pa_{p.dong}", "")
            st.radio(f"{_an_toan(p.ten.removeprefix('Xin hoãn: '))}: {dt.tien(p.so_tien)}", ["", "chia", "hoan"], horizontal=True, key=f"pa_{p.dong}",
                     format_func={"": "Trả đúng hạn", "chia": "Chia 2 đợt", "hoan": "Hoãn cả khoản"}.get)
            st.caption(f"Ngày mới: {dt.ngay_vn(p.ngay_moi)}. Chia 2 đợt đỡ {dt.tien(do(chia))}, hoãn cả khoản đỡ {dt.tien(do(p))}. {p.rui_ro}")
    chon = phuong_an_dang_chon(dl, kich_ban)
    with ket_qua:
        moi = dt.du_bao(dl, kich_ban, chon)
        hut, day = dt.thieu(dl, moi), dt.tuan_day(moi)
        tt = dt.trang_thai(day.thap_nhat, dl.du_phong)
        if not chon:
            ket_luan(f"Đang hụt {dt.tien(hut)} ở tuần {day.so}", "Chọn cách bên dưới, kết quả sẽ tính lại ngay.", tt)
        elif hut:
            ket_luan(f"Vẫn còn hụt {dt.tien(hut)}", f"Trước khi thử: hụt {dt.tien(hut_goc)}. Lúc thấp nhất giờ là tuần {day.so}. Hãy chọn thêm cách khác.", tt)
        else:
            ket_luan("Đủ tiền cả 13 tuần", f"Trước khi thử: hụt {dt.tien(hut_goc)}. Giờ lúc thấp nhất vẫn còn {dt.tien(day.thap_nhat)}, "
                     "nếu các bên đồng ý như giả định.", tt)
        bieu_do(dl, moi, goc if chon else None)
    if chon:
        st.button("Xem việc cần làm", on_click=den, args=(5,), key="toi_5", type="primary")


# ---------- 4. Chia tiền

def trang_chia(dl):
    kich_ban = st.session_state.kich_ban
    chon = phuong_an_dang_chon(dl, kich_ban)
    st.subheader("Tiền này nên để dành cho việc gì?")
    if "ky_chia" not in st.session_state:
        st.session_state.ky_chia = 4
    ky = st.radio("Tính cho", [1, 2, 4, 13], horizontal=True, key="ky_chia", format_func={1: "Tuần này", 2: "2 tuần", 4: "4 tuần", 13: "Cả quý (13 tuần)"}.get)
    uu_tien = st.multiselect("Trả việc nào trước?", dt.NHOM_CHI, default=dt.NHOM_CHI, key="uu_tien",
                             help="Nhóm đứng trước được giữ tiền trước. Muốn đổi, bỏ hết rồi chọn lại theo thứ tự bạn muốn.")
    thu_tu = uu_tien + [n for n in dt.NHOM_CHI if n not in uu_tien]
    kq = dt.phan_bo(dl, ky, thu_tu, kich_ban, chon)
    thieu = [d for d in kq["dong"] if d["thieu"] > 0]
    if thieu:
        ket_luan(f"Chưa đủ cho: {', '.join(d['nhom'].lower() for d in thieu)}", f"Tổng tiền có thể dùng trong kỳ là {dt.tien(max(0, kq['tong']))}, đã gồm tiền khách dự kiến trả.",
                 "Thiếu tiền" if any(d["nhom"] != "Giữ dự phòng" for d in thieu) else "Dưới dự phòng")
    elif kq["dung_them"] > 0:
        so = dt.tien(kq["dung_them"])
        if chon:
            ket_luan(f"Có thể dư {so}, nhưng chưa chắc chắn", "Chỉ đúng khi các bên đồng ý với những cách bạn chọn ở bước 3. Hãy chờ xác nhận rồi mới chi thêm.", "Dưới dự phòng")
        else:
            ket_luan(f"Có thể dùng thêm {so}", "Sau khi lo đủ các khoản đến hạn và mức dự phòng trong cả 13 tuần, nếu khách trả như dự kiến.", "Đủ tiền")
    else:
        ket_luan("Đủ cho kỳ này, nhưng chưa nên chi thêm", f"Cuối kỳ còn dư {dt.tien(kq['con_lai'])}, nhưng số này cần giữ cho các tuần sau.", "Dưới dự phòng")
    st.dataframe(pd.DataFrame([{"Thứ tự": i, "Việc": d["nhom"], "Cần": dt.tien(d["can"]), "Để dành được": dt.tien(d["co"]),
                                "Còn thiếu": dt.tien(d["thieu"]) if d["thieu"] else "✓ Đủ"} for i, d in enumerate(kq["dong"], 1) if d["can"] or d["nhom"] == "Giữ dự phòng"]),
                 hide_index=True, width="stretch")
    if kq["day"].thap_nhat < 0:
        st.warning(f"Dù tổng tiền trong kỳ thế nào, ngày {dt.ngay_vn(kq['day'].ngay_thap)} vẫn thiếu {dt.tien(-kq['day'].thap_nhat)} vì tiền khách về sau ngày phải chi.")
    if chon:
        st.caption("Đã tính theo các cách bạn chọn ở bước 3.")


# ---------- 5. Việc cần làm

def trang_viec(dl):
    kich_ban = st.session_state.kich_ban
    chon = phuong_an_dang_chon(dl, kich_ban)
    st.subheader("Việc cần làm")
    st.caption("Trang này chỉ soạn sẵn. Bạn tự gửi thư, tự gọi và tự chuyển tiền.")
    theo_dong = {k.dong: k for k in dl.khoan}
    nhac = {k.dong: k for k in dt.no_qua_han(dl)} | {p.dong: theo_dong[p.dong] for p in chon if p.kieu == "thu_som"}
    hoan = [p for p in chon if p.kieu != "thu_som"]
    if not nhac and not hoan:
        st.success("Hiện không có việc nào cần làm ngay.")
    for p in hoan:
        st.markdown(f"- **{_an_toan(p.ten)}** ({dt.tien(p.so_tien)}): hỏi bên nhận tiền xem có đồng ý ngày {dt.ngay_vn(p.ngay_moi)} không.")
    if nhac:
        cong_ty = st.text_input("Tên công ty bạn, để ký cuối thư", key="cong_ty")
    for dong, k in sorted(nhac.items(), key=lambda x: -x[1].con_lai):
        muc, thu = dt.thu_nhac(dl, k, cong_ty)
        with st.expander(f"{muc}: {_an_toan(k.ten)}, {dt.tien(k.con_lai)}"):
            sua = st.text_area("Sửa thư nếu cần", thu, height=230, key=f"thu_{dong}_{cong_ty}")
            st.caption("Bấm biểu tượng ở góc phải khung dưới để chép, rồi dán vào Zalo hoặc email.")
            st.code(sua, language=None, wrap_lines=True)
    st.markdown("#### Gửi tóm tắt cho người khác")
    st.code(dt.tin_tom_tat(dl, kich_ban, chon), language=None, wrap_lines=True)
    st.markdown("#### Giữ số liệu cho lần sau")
    st.download_button("Tải file Excel", dt.ghi_excel(st.session_state.dau_ky, st.session_state.dong), f"Dong tien {dl.bat_dau:%Y-%m-%d}.xlsx", EXCEL, type="primary")
    st.caption("Tuần sau, mở lại file này ở bước 1, sửa số tiền đang có và ngày bắt đầu. Các cách tính thử ở bước 3 không nằm trong file.")


def main():
    s = st.session_state
    s.setdefault("kich_ban", "thuong")
    s.buoc = s.pop("chuyen", None) or s.get("buoc") or BUOC[0]
    st.title("Trợ lý dòng tiền")
    st.caption("Biết trước tuần nào thiếu tiền và làm gì để kịp xoay.")
    st.segmented_control("Các bước", BUOC, key="buoc", label_visibility="collapsed", width="stretch")
    if loi := s.pop("thong_bao", None):
        st.warning(loi)
    buoc = BUOC.index(s.buoc) if s.buoc in BUOC else 0
    if buoc == 0:
        trang_so_lieu()
        return
    dl = dt.kiem_tra(s.dau_ky, s.dong)[0] if "dau_ky" in s else None
    if dl is None:
        st.info("Trang cần số liệu đúng và đủ trước khi tính.")
        st.button("Về bước 1", type="primary", on_click=den, args=(1,), key="ve_1")
        return
    # Ô chọn ở bước khác biến mất khỏi màn hình; giữ lại giá trị để các bước dùng chung.
    for khoa in list(s):
        if str(khoa).startswith("pa_") or khoa in ("cong_ty", "ky_chia", "uu_tien"):
            s[khoa] = s[khoa]
    if s.get("vi_du"):
        st.info("Đang xem số liệu ví dụ, không phải của công ty bạn. Vào bước 1 để dùng số liệu của mình.")
    [trang_du_bao, trang_xoay, trang_chia, trang_viec][buoc - 1](dl)


main()

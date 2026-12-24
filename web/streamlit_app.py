"""Trợ lý dòng tiền trên Streamlit: hiển thị trang web/index.html và chạy agent đọc hóa đơn cho trang đó.

Trang gửi từng yêu cầu sang đây; hóa đơn chỉ nằm trong bộ nhớ của phiên, không ghi ra đĩa.
"""
import base64
import binascii
import hmac
import logging
import os
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import doc_hoa_don as doc
import nap_tep as nap

GOC = Path(__file__).parent
MOI_PHIEN, MOI_NGAY = 20, 100  # số tài liệu tối đa, để không ai dùng hết tiền API

st.set_page_config(page_title="Trợ lý dòng tiền", page_icon=str(GOC / "bieu-tuong.png"), layout="wide")

# Khung trang phủ kín màn hình để thanh mục trên cùng đứng yên khi cuộn.
st.html("""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], .stSkillsNudge { display: none; }
[data-testid="stAppViewContainer"], .stApp { background: #e9f5ee; }
iframe { position: fixed !important; inset: 0; width: 100vw !important; height: 100vh !important; height: 100dvh !important; border: 0; z-index: 10; opacity: 1 !important; }
[data-testid="stElementContainer"], .stElementContainer { opacity: 1 !important; }
</style>""")


@st.cache_resource
def khung_trang(ban: float):  # đổi theo giờ sửa file, để bản mới hiện ngay
    """Chép riêng trang và hóa đơn mẫu ra thư mục tạm, để máy chủ không phục vụ mã nguồn hay file bí mật."""
    noi = Path(tempfile.mkdtemp(prefix="tro-ly-"))
    html = (GOC / "index.html").read_text(encoding="utf-8")
    # TU_HOST: trang được phép tự tải file Excel và gọi agent, vì không nằm trong khung của claude.ai.
    (noi / "index.html").write_text(html.replace("<head>", "<head><script>window.TU_HOST=true</script>", 1), encoding="utf-8")
    shutil.copytree(GOC / "mau", noi / "mau")
    return components.declare_component("tro_ly_dong_tien", path=str(noi))


@st.cache_resource
def dem_ngay() -> dict:
    return {}


def bi_mat(ten: str) -> str:
    """Lấy từ Streamlit Secrets; khi chạy trên máy cá nhân có thể đặt bằng biến môi trường."""
    try:
        gia_tri = st.secrets.get(ten, "")
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        gia_tri = ""
    return str(gia_tri or os.environ.get(ten, "")).strip()


@st.cache_resource
def tao_ai(loai: str, khoa: str):
    return getattr(doc, loai)(khoa)


def chon_ai() -> tuple[str, str]:
    """Có khóa nào thì dùng dịch vụ đó; ưu tiên Gemini."""
    for loai, ten in (("Gemini", "GEMINI_API_KEY"), ("Claude", "ANTHROPIC_API_KEY")):
        if bi_mat(ten):
            return loai, bi_mat(ten)
    return "", ""


def vi_sao_chua_doc() -> str:
    if not chon_ai()[0]:
        return "Người quản trị chưa nhập khóa API nên phần dùng AI đang tắt."
    ma = bi_mat("MA_TRUY_CAP")
    if ma and not hmac.compare_digest(ma.encode(), str(st.query_params.get("ma", "")).encode()):
        return "Phần dùng AI cần đường link có mã truy cập."
    return ""


def dem_luot(nay) -> None:
    """Chỉ đếm tài liệu phải dùng AI; quá mức thì báo lỗi."""
    ss, dem = st.session_state, dem_ngay()
    if ss.get("da_doc", 0) >= MOI_PHIEN:
        raise doc.LoiDoc(f"Mỗi lần mở trang chỉ đọc được {MOI_PHIEN} tài liệu.")
    if dem.get(nay, 0) >= MOI_NGAY:
        raise doc.LoiDoc("Hôm nay đã hết lượt dùng AI. Vui lòng thử lại vào ngày mai.")
    dem[nay] = dem.get(nay, 0) + 1
    ss.da_doc = ss.get("da_doc", 0) + 1


def xu_ly_nap(tin: dict, nay) -> None:
    """Nạp danh sách thu chi từ file bất kỳ. File tự nhận ra cột thì không dùng tới AI."""
    ss = st.session_state
    if tin["viec"] == "nap":
        ss.phien_id = str(tin.get("phien"))
        for k in ("phien", "nap"):
            ss.pop(k, None)
        try:
            tep = tin["tep"]
            du_lieu = base64.b64decode(tep["data"], validate=True)
        except (KeyError, TypeError, binascii.Error) as e:
            raise doc.LoiDoc("File bị hỏng khi gửi. Hãy thử lại.") from e
        p = nap.bat_dau(str(tep.get("ten", ""))[:120], du_lieu, nay, tin["nho"] if isinstance(tin.get("nho"), dict) else None)
        if not p["xong"]:
            try:
                if chan := vi_sao_chua_doc():
                    raise doc.LoiDoc(chan)
                dem_luot(nay)
            except doc.LoiDoc as e:
                nap.khong_ai(p, str(e))
        ss.nap = p
    elif str(tin.get("phien")) == ss.get("phien_id") and "nap" in ss:
        if tin["viec"] == "nap_cot":
            nap.doi_cot(ss.nap, tin.get("trang"))
        else:
            nap.buoc_tiep(ss.nap, tao_ai(*chon_ai()))
    else:
        raise doc.LoiDoc("Phiên làm việc đã hết. Hãy nạp lại file.")


def xu_ly(tin: dict) -> None:
    ss = st.session_state
    viec = tin.get("viec")
    nay = (datetime.now(timezone.utc) + timedelta(hours=7)).date()
    if viec in ("nap", "nap_cot", "nap_tiep"):
        xu_ly_nap(tin, nay)
        return
    ss.pop("nap", None)
    if viec == "huy":
        ss.pop("phien", None)
        return
    if viec == "doc":
        ss.phien_id = str(tin.get("phien"))
        ss.pop("phien", None)
        chan = vi_sao_chua_doc()
        if chan:
            raise doc.LoiDoc(chan)
        try:
            tep, du_lieu = tin["tep"], base64.b64decode(tin["tep"]["data"], validate=True)
            so_cai = [r for r in tin.get("so_cai", [])[:3000] if isinstance(r, dict)]
            khac = [k for k in tin.get("khac", [])[:200] if isinstance(k, dict) and {"so_hoa_don", "doi_tac"} <= k.keys()]
        except (KeyError, TypeError, binascii.Error) as e:
            raise doc.LoiDoc("File bị hỏng khi gửi. Hãy thử lại.") from e
        doc.kiem_tep(tep.get("mime"), du_lieu)
        dem_luot(nay)
        ss.phien = doc.bat_dau(str(tep.get("ten", ""))[:120], tep["mime"], du_lieu, so_cai, str(tin.get("cong_ty", "")), nay, khac, tep.get("mau") is True, dau_ky if isinstance(dau_ky := tin.get("dau_ky"), dict) else None)
    elif viec == "tiep" and str(tin.get("phien")) == ss.get("phien_id") and "phien" in ss:
        doc.buoc_tiep(ss.phien, tao_ai(*chon_ai()))


def phien_cho_trang() -> dict | None:
    ss = st.session_state
    if ss.get("loi_doc"):
        return {"id": ss.get("phien_id"), "xong": True, "loi": ss.loi_doc, "buoc": [], "hoa_don": []}
    if n := ss.get("nap"):
        return {"id": ss.phien_id, "xong": n["xong"], "loi": "", "buoc": n["buoc"], "cho": n["cho"], "nap": nap.ket_qua(n) if n["xong"] else None}
    p = ss.get("phien")
    if not p:
        return None
    return {"id": ss.phien_id, "xong": p["xong"], "loi": "", "buoc": p["buoc"], "tong_ket": p["tong_ket"], "cho": p["cho"],
            "hoa_don": doc.ket_qua(p) if p["xong"] else []}


tin = st.session_state.get("trang")
if isinstance(tin, dict) and tin.get("so") != st.session_state.get("so_cuoi"):
    st.session_state.so_cuoi = tin.get("so")
    st.session_state.loi_doc = ""
    try:
        xu_ly(tin)
    except doc.LoiDoc as e:
        st.session_state.loi_doc = str(e)
        st.session_state.pop("phien", None)
        if tin.get("viec") != "nap_cot":  # chọn cột sai thì vẫn giữ file để chọn lại
            st.session_state.pop("nap", None)
        logging.getLogger(__name__).warning("Đọc tài liệu: %s (%s)", e, type(e.__cause__).__name__)

khung_trang((GOC / "index.html").stat().st_mtime)(
    chua_doc=vi_sao_chua_doc(), ai=getattr(getattr(doc, chon_ai()[0], None), "TEN", ""), phien=phien_cho_trang(), so=st.session_state.get("so_cuoi"), key="trang", default=None,
)

"""DWR (Direct Web Remoting) API client for QLVB system.
Used for live-sync operations that require authenticated API calls."""

import re
import json
import time
import urllib.parse
from typing import Optional

from config import URL_DWR_DATA, URL_DWR_NEO, TRANG_THAI_MAP
from core.auth import AuthSession


def _parse_dwr_response(text: str) -> Optional[str]:
    """Extract data string from DWR response."""
    match = re.search(r'var s\d+="(.*?)";\s*DWREngine', text, re.DOTALL)
    if not match:
        match = re.search(r'var s\d+="(.*?)";', text, re.DOTALL)
    if not match:
        return None
    return match.group(1).replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')


def _parse_dwr_json(text: str) -> list:
    """Extract JSON array from DWR response."""
    raw = _parse_dwr_response(text)
    if not raw:
        return []
    try:
        return json.loads(raw)
    except Exception:
        # Fallback: decode unicode escapes
        try:
            decoded = re.sub(
                r'\\u([0-9a-fA-F]{4})',
                lambda m: chr(int(m.group(1), 16)),
                raw,
            )
            return json.loads(decoded)
        except Exception:
            return []


def _build_search_params(start_date: str, end_date: str) -> str:
    """Build JSON search params for VB đến API."""
    params = {
        "don_vi": "", "trich_yeu": "", "trich_yeu_org": "", "ma_duthao": "",
        "nguoixuly": "", "ansoden": "0", "nguoisoan": "", "nguoiky": "",
        "donvixuly": "", "so_kyhieu": "", "so_kyhieu_org": "",
        "dcm_type": "", "dcm_linhvuc": "", "dcm_priority": "", "dcm_confidential": "",
        "start_date_banhanh": "", "end_date_banhanh": "",
        "start_date_soanthao": "", "end_date_soanthao": "",
        "coquan_banhanh": "", "start_date_han_xuly": "", "end_date_han_xuly": "",
        "txt_toanvan": "", "search_doc_id": "",
        "dcm_sovanban_avs": "", "dcm_sovb_avs": "", "kho_htvb": "",
        "dcm_sovb_avs_range_dau": "", "dcm_sovb_avs_range_cuoi": "",
        "loai_vanban": "", "loaitracuu": "", "chk_search_toanvan": "0",
        "condition": "", "conditionType": "", "qlvb_baocao_vbden_kynhan": "0",
        "hinhthucvb": "", "chk_search_chinhxac": "0",
        "txt_start_date_ngayden": "", "txt_end_date_ngayden": "",
        "dcm_sovanban_text": "", "fieldSort": "", "sort": "",
        "search_khongdau": "0", "doc_type": "", "is_read": "",
        "ioffice_number": "", "vanban_dientu_giay": "", "noi_nhan": "",
        "vb_toan_trinh": "0", "phanloai_vanban_luongxanh": "",
        "txt_tukhoa_any": "", "txt_nguoi_xlc": "", "vb_kyso": "",
        "doc_nam": "-1", "config_tim_kiem_chinh_xac_skh": "0",
        "TRACUU_VALIDATE_CONTROL": "0", "hinhthuc_chuyen": "",
        "xulychinh_cuoi": "", "sel_year_search": "", "is_current_year": "",
        "thu_tuc_hanh_chinh": "", "txt_ngay_hop": "",
        "txt_start_date_theoky": start_date,
        "txt_end_date_theoky": end_date,
        "isVBDungChung": "", "vt_tthc": "", "thuctuc_hsmc_id": None,
        "CONFIG_VBDEN_HIENTHI_COT_TTVANBAN": "0",
        "isConfigFuncHanchexem": "0", "para_tooltip": "0", "phanloaivb": "",
    }
    return json.dumps(params, separators=(",", ":"))


def _parse_html_row(tr_block: str) -> Optional[dict]:
    """Parse a single <tr> from getDSVanBan HTML response."""
    import html as _html

    is_den_di_match = re.search(r'isDenDi="(\d+)"', tr_block)
    is_den_di = is_den_di_match.group(1) if is_den_di_match else ""

    doc_id = ""
    fly_match = re.search(r'FlyID="(\d+)"', tr_block)
    if fly_match:
        doc_id = fly_match.group(1)
    else:
        show_match = re.search(r'showDocDetail\((\d+)', tr_block)
        if show_match:
            doc_id = show_match.group(1)

    tds = re.findall(r'<td[^>]*>(.*?)</td>', tr_block, re.DOTALL)
    if len(tds) < 12:
        return None

    def clean_cell(html_content):
        t = re.sub(r'<[^>]+>', '', html_content).strip()
        t = _html.unescape(t)
        t = re.sub(r'\s+', ' ', t).strip()
        return t

    trang_thai_code = clean_cell(tds[8]) if len(tds) > 8 else "0"
    do_khan = clean_cell(tds[10]) if len(tds) > 10 else "Thường"

    return {
        "doc_id": doc_id,
        "is_den_di": is_den_di,
        "so_den_di": clean_cell(tds[3]),
        "so_ky_hieu": clean_cell(tds[4]),
        "trich_yeu": clean_cell(tds[2]),
        "don_vi_ban_hanh": clean_cell(tds[11]) if len(tds) > 11 else "",
        "ngay_van_ban": clean_cell(tds[7]),
        "ngay_den": clean_cell(tds[9]) if len(tds) > 9 else "",
        "do_khan": do_khan or "Thường",
        "han_xu_ly": "",
        "xu_ly_chinh": clean_cell(tds[12]) if len(tds) > 12 else "",
        "tien_do": TRANG_THAI_MAP.get(trang_thai_code, "Chưa xử lý"),
        "qua_han": "",
    }


class DWRClient:
    """Client for QLVB DWR API calls."""

    def __init__(self, auth: AuthSession):
        self.auth = auth

    def _post_dwr(self, url: str, payload: str, timeout: int = 120) -> str:
        """Send DWR request and return response text."""
        resp = self.auth.session.post(
            url, headers=self.auth.headers, data=payload, verify=False, timeout=timeout
        )
        return resp.text

    def get_total_count(self, start_date: str, end_date: str) -> int:
        """Get total VB đến count for date range."""
        params = _build_search_params(start_date, end_date)
        encoded = urllib.parse.quote(params, safe="")
        call = (
            f"string:qlvb.van_ban_den.getTraCuuVanBanPaging("
            f'%22-1%22%2C%2250%22%2C\'{encoded}\')'
        )
        payload = (
            f"callCount=1\n"
            f"c0-scriptName=NEORemoting\n"
            f"c0-methodName=getRSet\n"
            f"c0-id={int(time.time() * 1000)}\n"
            f"c0-param0={call}\n"
            f"c0-param1=boolean:false\n"
            f"xml=true\n"
        )
        text = self._post_dwr(URL_DWR_NEO, payload)
        match = re.search(r'"nor"\s*:\s*"(\d+)"', text)
        if not match:
            match = re.search(r'nor[^0-9]*(\d{2,})', text)
        return int(match.group(1)) if match else 0

    def fetch_vb_den_page(self, start_date: str, end_date: str, page: int, page_size: int = 50) -> list[dict]:
        """Fetch a single page of VB đến records."""
        params = _build_search_params(start_date, end_date)
        encoded = urllib.parse.quote(params, safe="")
        call = (
            f"string:qlvb.van_ban_den.getDSVanBan("
            f'%22{page}%22%2C%22{page_size}%22%2C\'{encoded}\')'
        )
        payload = (
            f"callCount=1\n"
            f"c0-scriptName=DataRemoting\n"
            f"c0-methodName=getDoc\n"
            f"c0-id={int(time.time() * 1000)}\n"
            f"c0-param0={call}\n"
            f"c0-param1=boolean:false\n"
            f"xml=true\n"
        )

        text = self._post_dwr(URL_DWR_DATA, payload)
        if "var s0=null;" in text:
            return []

        raw_html = _parse_dwr_response(text)
        if not raw_html:
            return []

        tbody_match = re.search(r'<tbody[^>]*>(.*?)</tbody>', raw_html, re.DOTALL)
        if not tbody_match:
            return []

        full_trs = re.findall(r'(<tr\s[^>]*>)(.*?)</tr>', tbody_match.group(1), re.DOTALL)
        records = []
        for tr_open, tr_content in full_trs:
            rec = _parse_html_row(tr_open + tr_content)
            if rec and rec.get("doc_id"):
                records.append(rec)
        return records

    def fetch_all_vb_den(self, start_date: str, end_date: str, cached_doc_ids: set = None) -> tuple[list, list]:
        """Fetch all VB đến + VB đi. Returns (vb_den, vb_di)."""
        total = self.get_total_count(start_date, end_date)
        page_size = 50
        total_pages = max((total + page_size - 1) // page_size, 1) if total else 999

        all_den = []
        all_di = []
        page = 1

        while page <= total_pages:
            records = self.fetch_vb_den_page(start_date, end_date, page, page_size)
            if not records:
                break

            cached_count = 0
            for rec in records:
                if cached_doc_ids and rec["doc_id"] in cached_doc_ids:
                    cached_count += 1
                    continue
                if rec.get("is_den_di") == "2":
                    all_di.append(rec)
                else:
                    all_den.append(rec)

            # Stop if entire page is cached
            if cached_doc_ids and cached_count == len(records):
                break
            if len(records) < page_size:
                break

            page += 1
            time.sleep(0.3)

        return all_den, all_di

    def get_related_docs(self, doc_id: str) -> tuple[list, list]:
        """Get file-related and doc-related for a document."""
        file_related = self._call_get_rset(
            f'string:qlvb.van_ban_den.getFileDocRelated("{doc_id}","1")'
        )
        doc_related = self._call_get_rset(
            f'string:qlvb.van_ban_den.getDocRelated("{doc_id}","1")'
        )
        return file_related, doc_related

    def get_attachments(self, doc_id: str) -> list:
        """Get file attachment list for a document."""
        return self._call_get_rset(
            f'string:qlvb.van_ban_den.getFileAttachLst("{doc_id}","1")'
        )

    def _call_get_rset(self, call: str) -> list:
        """Generic getRSet call returning JSON array."""
        payload = (
            f"callCount=1\n"
            f"c0-scriptName=NEORemoting\n"
            f"c0-methodName=getRSet\n"
            f"c0-id={int(time.time() * 1000)}\n"
            f"c0-param0={call}\n"
            f"c0-param1=boolean:false\n"
            f"xml=true\n"
        )
        text = self._post_dwr(URL_DWR_NEO, payload, timeout=15)
        return _parse_dwr_json(text)

"""SQLite DAO layer - read-only access to qlvb_cache.db for MCP tools."""

import sqlite3
import os
import re
import json
from datetime import datetime, date
from typing import Optional
from contextlib import contextmanager

from config import CACHE_DB_PATH, TRANG_THAI_MAP
from core.models import VanBanDen, VanBanDi, MappingResult, ThongKeResult, CacheStatus


@contextmanager
def get_db():
    """Context manager for read-only DB access."""
    db = sqlite3.connect(CACHE_DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    try:
        yield db
    finally:
        db.close()


def _parse_date(date_str: str) -> Optional[date]:
    """Parse date string (dd/mm/yyyy or yyyy-mm-dd)."""
    if not date_str:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


def _row_to_vb_den(row: sqlite3.Row) -> VanBanDen:
    return VanBanDen(
        doc_id=str(row["doc_id"]),
        so_den_di=str(row["so_den_di"]),
        so_ky_hieu=row["so_ky_hieu"] or "",
        trich_yeu=row["trich_yeu"] or "",
        don_vi_ban_hanh=row["don_vi_ban_hanh"] or "",
        ngay_van_ban=row["ngay_van_ban"] or "",
        ngay_den=row["ngay_den"] or "",
        do_khan=row["do_khan"] or "Thường",
        han_xu_ly=row["han_xu_ly"] or "",
        xu_ly_chinh=row["xu_ly_chinh"] or "",
        tien_do=row["tien_do"] or "",
        qua_han=row["qua_han"] or "",
    )


def _row_to_vb_di(row: sqlite3.Row) -> VanBanDi:
    return VanBanDi(
        doc_id=str(row["doc_id"]),
        so_den_di=str(row["so_den_di"] or ""),
        so_ky_hieu=row["so_ky_hieu"] or "",
        trich_yeu=row["trich_yeu"] or "",
        don_vi_ban_hanh=row["don_vi_ban_hanh"] or "",
        ngay_van_ban=row["ngay_van_ban"] or "",
        ngay_den=row["ngay_den"] or "",
        xu_ly_chinh=row["xu_ly_chinh"] or "",
        tien_do=row["tien_do"] or "",
        ngay_gui_vb_di=row["ngay_gui_vb_di"] or "",
    )


# ─── Search ───────────────────────────────────────────────

def search_vb_den(
    query: str = "",
    date_from: str = "",
    date_to: str = "",
    don_vi: str = "",
    do_khan: str = "",
    tien_do: str = "",
    limit: int = 50,
    offset: int = 0,
) -> list[VanBanDen]:
    """Search VB đến with filters. Searches across so_ky_hieu, trich_yeu, don_vi_ban_hanh."""
    conditions = []
    params = []

    if query:
        conditions.append(
            "(so_ky_hieu LIKE ? OR trich_yeu LIKE ? OR don_vi_ban_hanh LIKE ?)"
        )
        q = f"%{query}%"
        params.extend([q, q, q])

    if date_from:
        conditions.append("ngay_den >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("ngay_den <= ?")
        params.append(date_to)
    if don_vi:
        conditions.append("don_vi_ban_hanh LIKE ?")
        params.append(f"%{don_vi}%")
    if do_khan:
        conditions.append("do_khan = ?")
        params.append(do_khan)
    if tien_do:
        conditions.append("tien_do = ?")
        params.append(tien_do)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"SELECT * FROM van_ban_den {where} ORDER BY so_den_di DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_db() as db:
        rows = db.execute(sql, params).fetchall()
        return [_row_to_vb_den(r) for r in rows]


def search_vb_di(
    query: str = "",
    date_from: str = "",
    date_to: str = "",
    limit: int = 50,
    offset: int = 0,
) -> list[VanBanDi]:
    """Search VB đi with filters."""
    conditions = []
    params = []

    if query:
        conditions.append("(so_ky_hieu LIKE ? OR trich_yeu LIKE ?)")
        q = f"%{query}%"
        params.extend([q, q])

    if date_from:
        conditions.append("ngay_van_ban >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("ngay_van_ban <= ?")
        params.append(date_to)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"SELECT * FROM van_ban_di {where} ORDER BY so_den_di DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_db() as db:
        rows = db.execute(sql, params).fetchall()
        return [_row_to_vb_di(r) for r in rows]


def get_vb_den_by_id(doc_id: str) -> Optional[VanBanDen]:
    """Get VB đến by doc_id."""
    with get_db() as db:
        row = db.execute("SELECT * FROM van_ban_den WHERE doc_id = ?", (doc_id,)).fetchone()
        return _row_to_vb_den(row) if row else None


def get_vb_den_by_skh(so_ky_hieu: str) -> Optional[VanBanDen]:
    """Get VB đến by so_ky_hieu (exact or partial match)."""
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM van_ban_den WHERE so_ky_hieu = ?", (so_ky_hieu,)
        ).fetchone()
        if row:
            return _row_to_vb_den(row)
        # Partial match
        row = db.execute(
            "SELECT * FROM van_ban_den WHERE so_ky_hieu LIKE ? LIMIT 1",
            (f"%{so_ky_hieu}%",),
        ).fetchone()
        return _row_to_vb_den(row) if row else None


def get_vb_di_by_skh(so_ky_hieu: str) -> Optional[VanBanDi]:
    """Get VB đi by so_ky_hieu."""
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM van_ban_di WHERE so_ky_hieu = ?", (so_ky_hieu,)
        ).fetchone()
        if row:
            return _row_to_vb_di(row)
        row = db.execute(
            "SELECT * FROM van_ban_di WHERE so_ky_hieu LIKE ? LIMIT 1",
            (f"%{so_ky_hieu}%",),
        ).fetchone()
        return _row_to_vb_di(row) if row else None


# ─── Mapping ──────────────────────────────────────────────

def get_mapping_for_vb_den(so_ky_hieu: str) -> list[MappingResult]:
    """Get all mappings for a VB đến SKH."""
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM mapping_result WHERE den_so_ky_hieu = ?",
            (so_ky_hieu,),
        ).fetchall()
        return [
            MappingResult(
                den_so_ky_hieu=r["den_so_ky_hieu"],
                di_so_ky_hieu=r["di_so_ky_hieu"],
                match_level=r["match_level"],
                ghi_chu=r["ghi_chu"] or "",
                trich_yeu_vbdi=r["trich_yeu_vbdi"] or "",
                ngay_gui_vbdi=r["ngay_gui_vbdi"] or "",
                tinh_hinh=r["tinh_hinh"] or "",
            )
            for r in rows
        ]


def get_mapping_for_vb_di(so_ky_hieu: str) -> list[MappingResult]:
    """Get all mappings for a VB đi SKH."""
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM mapping_result WHERE di_so_ky_hieu = ?",
            (so_ky_hieu,),
        ).fetchall()
        return [
            MappingResult(
                den_so_ky_hieu=r["den_so_ky_hieu"],
                di_so_ky_hieu=r["di_so_ky_hieu"],
                match_level=r["match_level"],
                ghi_chu=r["ghi_chu"] or "",
                trich_yeu_vbdi=r["trich_yeu_vbdi"] or "",
                ngay_gui_vbdi=r["ngay_gui_vbdi"] or "",
                tinh_hinh=r["tinh_hinh"] or "",
            )
            for r in rows
        ]


# ─── Statistics ───────────────────────────────────────────

def thong_ke(date_from: str = "", date_to: str = "") -> ThongKeResult:
    """Statistics on VB đến/đi within date range."""
    with get_db() as db:
        den_conds = []
        den_params = []
        if date_from:
            den_conds.append("ngay_den >= ?")
            den_params.append(date_from)
        if date_to:
            den_conds.append("ngay_den <= ?")
            den_params.append(date_to)

        den_where = f"WHERE {' AND '.join(den_conds)}" if den_conds else ""

        # VB đến counts
        total_den = db.execute(
            f"SELECT COUNT(*) FROM van_ban_den {den_where}", den_params
        ).fetchone()[0]

        da_xl = db.execute(
            f"SELECT COUNT(*) FROM van_ban_den {den_where} {'AND' if den_conds else 'WHERE'} tien_do = 'Đã xử lý'",
            den_params,
        ).fetchone()[0]

        chua_xl = db.execute(
            f"SELECT COUNT(*) FROM van_ban_den {den_where} {'AND' if den_conds else 'WHERE'} tien_do = 'Chưa xử lý'",
            den_params,
        ).fetchone()[0]

        dang_xl = db.execute(
            f"SELECT COUNT(*) FROM van_ban_den {den_where} {'AND' if den_conds else 'WHERE'} tien_do = 'Đang xử lý'",
            den_params,
        ).fetchone()[0]

        qua_han = db.execute(
            f"SELECT COUNT(*) FROM van_ban_den {den_where} {'AND' if den_conds else 'WHERE'} qua_han = 'Quá hạn'",
            den_params,
        ).fetchone()[0]

        # VB đi count
        di_conds = []
        di_params = []
        if date_from:
            di_conds.append("ngay_van_ban >= ?")
            di_params.append(date_from)
        if date_to:
            di_conds.append("ngay_van_ban <= ?")
            di_params.append(date_to)
        di_where = f"WHERE {' AND '.join(di_conds)}" if di_conds else ""
        total_di = db.execute(
            f"SELECT COUNT(*) FROM van_ban_di {di_where}", di_params
        ).fetchone()[0]

        # Mapping counts
        co_mapping = db.execute("SELECT COUNT(DISTINCT den_so_ky_hieu) FROM mapping_result").fetchone()[0]

        return ThongKeResult(
            tong_vb_den=total_den,
            tong_vb_di=total_di,
            da_xu_ly=da_xl,
            chua_xu_ly=chua_xl,
            dang_xu_ly=dang_xl,
            qua_han=qua_han,
            co_mapping=co_mapping,
            chua_mapping=total_den - co_mapping,
            date_from=date_from,
            date_to=date_to,
        )


# ─── Overdue / Deadline ──────────────────────────────────

def get_overdue_vb(as_of: Optional[str] = None) -> list[VanBanDen]:
    """Get VB đến that are overdue."""
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM van_ban_den WHERE han_xu_ly != '' AND tien_do != 'Đã xử lý' ORDER BY han_xu_ly ASC"
        ).fetchall()

    ref_date = _parse_date(as_of) if as_of else date.today()
    if not ref_date:
        ref_date = date.today()

    results = []
    for r in rows:
        d = _parse_date(r["han_xu_ly"])
        if d and d < ref_date:
            results.append(_row_to_vb_den(r))
    return results


def get_upcoming_deadlines(days_ahead: int = 7) -> list[VanBanDen]:
    """Get VB đến with deadlines within N days."""
    from datetime import timedelta

    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM van_ban_den WHERE han_xu_ly != '' AND tien_do != 'Đã xử lý' ORDER BY han_xu_ly ASC"
        ).fetchall()

    today = date.today()
    cutoff = today + timedelta(days=days_ahead)
    results = []
    for r in rows:
        d = _parse_date(r["han_xu_ly"])
        if d and today <= d <= cutoff:
            results.append(_row_to_vb_den(r))
    return results


def get_unprocessed_vb(date_from: str = "", date_to: str = "") -> list[VanBanDen]:
    """Get VB đến chưa có VB đi tương ứng (no mapping)."""
    with get_db() as db:
        conditions = ["tien_do != 'Đã xử lý'"]
        params = []
        if date_from:
            conditions.append("ngay_den >= ?")
            params.append(date_from)
        if date_to:
            conditions.append("ngay_den <= ?")
            params.append(date_to)

        where = f"WHERE {' AND '.join(conditions)}"
        sql = f"""
            SELECT v.* FROM van_ban_den v
            LEFT JOIN mapping_result m ON v.so_ky_hieu = m.den_so_ky_hieu
            {where} AND m.den_so_ky_hieu IS NULL
            ORDER BY v.so_den_di DESC
        """
        rows = db.execute(sql, params).fetchall()
        return [_row_to_vb_den(r) for r in rows]


# ─── By handler ───────────────────────────────────────────

def get_vb_by_handler(xu_ly_chinh: str, date_from: str = "", date_to: str = "") -> list[VanBanDen]:
    """Get VB đến assigned to a specific handler."""
    conditions = ["xu_ly_chinh LIKE ?"]
    params = [f"%{xu_ly_chinh}%"]
    if date_from:
        conditions.append("ngay_den >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("ngay_den <= ?")
        params.append(date_to)

    where = f"WHERE {' AND '.join(conditions)}"
    with get_db() as db:
        rows = db.execute(
            f"SELECT * FROM van_ban_den {where} ORDER BY so_den_di DESC", params
        ).fetchall()
        return [_row_to_vb_den(r) for r in rows]


# ─── Cache Status ─────────────────────────────────────────

def get_cache_status() -> CacheStatus:
    """Get cache database status."""
    with get_db() as db:
        total_den = db.execute("SELECT COUNT(*) FROM van_ban_den").fetchone()[0]
        total_di = db.execute("SELECT COUNT(*) FROM van_ban_di").fetchone()[0]
        total_map = db.execute("SELECT COUNT(*) FROM mapping_result").fetchone()[0]
        total_ext = db.execute("SELECT COUNT(*) FROM extracted_texts").fetchone()[0]

        years = [
            r[0]
            for r in db.execute(
                "SELECT DISTINCT year FROM van_ban_den ORDER BY year"
            ).fetchall()
        ]

        last_sync = ""
        row = db.execute(
            "SELECT MAX(fetched_at) FROM van_ban_den"
        ).fetchone()
        if row and row[0]:
            last_sync = row[0]

    db_size = 0.0
    if os.path.exists(CACHE_DB_PATH):
        db_size = os.path.getsize(CACHE_DB_PATH) / (1024 * 1024)

    return CacheStatus(
        total_vb_den=total_den,
        total_vb_di=total_di,
        total_mappings=total_map,
        total_extracted_texts=total_ext,
        years_cached=years,
        last_sync=last_sync,
        db_size_mb=round(db_size, 2),
    )

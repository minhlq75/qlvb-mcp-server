"""MCP Tools: Admin & sync operations."""

import sqlite3
from datetime import datetime, date

from core import cache
from core.auth import ensure_authenticated
from core.dwr_client import DWRClient
from config import CACHE_DB_PATH


def cache_status() -> str:
    """Xem trạng thái cache database (số records, dung lượng, lần sync cuối).

    Returns:
        Thông tin chi tiết về cache
    """
    status = cache.get_cache_status()
    return (
        f"💾 CACHE STATUS\n"
        f"{'='*40}\n"
        f"📥 VB đến: {status.total_vb_den:,} records\n"
        f"📤 VB đi:  {status.total_vb_di:,} records\n"
        f"📎 Mappings: {status.total_mappings:,}\n"
        f"📄 Extracted texts: {status.total_extracted_texts:,}\n"
        f"📅 Năm đã cache: {', '.join(str(y) for y in status.years_cached)}\n"
        f"🕐 Lần sync cuối: {status.last_sync or 'Chưa sync'}\n"
        f"💿 Dung lượng DB: {status.db_size_mb} MB"
    )


def sync_data(year: int = 0) -> str:
    """Đồng bộ dữ liệu mới từ hệ thống QLVB vào cache.
    Yêu cầu đăng nhập API (sẽ tự động login nếu chưa).

    Args:
        year: Năm cần sync (mặc định: năm hiện tại). Dùng 0 cho năm hiện tại.

    Returns:
        Kết quả sync
    """
    if year == 0:
        year = date.today().year

    start_date = f"01/01/{year}"
    end_date = f"31/12/{year}" if year < date.today().year else date.today().strftime("%d/%m/%Y")

    # Login
    try:
        auth = ensure_authenticated()
    except RuntimeError as e:
        return f"❌ Không thể đăng nhập: {e}"

    client = DWRClient(auth)

    # Get existing doc_ids from cache
    with cache.get_db() as db:
        rows = db.execute(
            "SELECT doc_id FROM van_ban_den WHERE year = ?", (year,)
        ).fetchall()
        cached_ids = {r[0] for r in rows}

    # Fetch new data
    new_den, new_di = client.fetch_all_vb_den(start_date, end_date, cached_doc_ids=cached_ids)

    # Save to cache
    if new_den or new_di:
        db = sqlite3.connect(CACHE_DB_PATH)
        db.execute("PRAGMA journal_mode=WAL")
        now = datetime.now().isoformat()

        for r in new_den:
            doc_id = str(r.get("doc_id", "")).strip()
            if not doc_id:
                continue
            db.execute(
                """INSERT OR REPLACE INTO van_ban_den
                (doc_id, so_den_di, so_ky_hieu, trich_yeu, don_vi_ban_hanh,
                 ngay_van_ban, ngay_den, do_khan, han_xu_ly, xu_ly_chinh,
                 tien_do, qua_han, year, fetched_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (doc_id, r.get("so_den_di", ""), r.get("so_ky_hieu", ""),
                 r.get("trich_yeu", ""), r.get("don_vi_ban_hanh", ""),
                 r.get("ngay_van_ban", ""), r.get("ngay_den", ""),
                 r.get("do_khan", ""), r.get("han_xu_ly", ""),
                 r.get("xu_ly_chinh", ""), r.get("tien_do", ""),
                 r.get("qua_han", ""), year, now),
            )

        for r in new_di:
            doc_id = str(r.get("doc_id", "")).strip()
            if not doc_id:
                continue
            db.execute(
                """INSERT OR REPLACE INTO van_ban_di
                (doc_id, so_den_di, so_ky_hieu, trich_yeu, don_vi_ban_hanh,
                 ngay_van_ban, ngay_den, xu_ly_chinh, tien_do,
                 ngay_gui_vb_di, year, fetched_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (doc_id, r.get("so_den_di", ""), r.get("so_ky_hieu", ""),
                 r.get("trich_yeu", ""), r.get("don_vi_ban_hanh", ""),
                 r.get("ngay_van_ban", ""), r.get("ngay_den", ""),
                 r.get("xu_ly_chinh", ""), r.get("tien_do", ""),
                 r.get("ngay_gui_vb_di", ""), year, now),
            )

        db.commit()
        db.close()

    return (
        f"✅ SYNC HOÀN TẤT (năm {year})\n"
        f"📥 VB đến mới: {len(new_den)}\n"
        f"📤 VB đi mới:  {len(new_di)}\n"
        f"💾 Đã có trong cache: {len(cached_ids)}"
    )

"""MCP Tools: Statistics & reporting."""

from datetime import date
from core import cache


def thong_ke_van_ban(date_from: str = "", date_to: str = "") -> str:
    """Thống kê tổng quan văn bản đến/đi trong khoảng thời gian.

    Args:
        date_from: Ngày bắt đầu (dd/mm/yyyy). Mặc định: đầu năm hiện tại
        date_to: Ngày kết thúc (dd/mm/yyyy). Mặc định: hôm nay

    Returns:
        Bảng thống kê tổng hợp
    """
    if not date_from:
        date_from = f"01/01/{date.today().year}"
    if not date_to:
        date_to = date.today().strftime("%d/%m/%Y")

    stats = cache.thong_ke(date_from=date_from, date_to=date_to)

    tl_xu_ly = (stats.da_xu_ly / stats.tong_vb_den * 100) if stats.tong_vb_den else 0
    tl_mapping = (stats.co_mapping / stats.tong_vb_den * 100) if stats.tong_vb_den else 0

    return (
        f"📊 THỐNG KÊ VĂN BẢN ({stats.date_from} → {stats.date_to})\n"
        f"{'='*50}\n"
        f"📥 Văn bản đến: {stats.tong_vb_den}\n"
        f"   ✅ Đã xử lý:   {stats.da_xu_ly} ({tl_xu_ly:.1f}%)\n"
        f"   🔄 Đang xử lý:  {stats.dang_xu_ly}\n"
        f"   ⏳ Chưa xử lý:  {stats.chua_xu_ly}\n"
        f"   ⚠️ Quá hạn:     {stats.qua_han}\n"
        f"\n"
        f"📤 Văn bản đi: {stats.tong_vb_di}\n"
        f"\n"
        f"📎 Mapping VB đến ↔ VB đi:\n"
        f"   Đã mapping:  {stats.co_mapping} ({tl_mapping:.1f}%)\n"
        f"   Chưa mapping: {stats.chua_mapping}"
    )


def danh_sach_qua_han(as_of_date: str = "") -> str:
    """Liệt kê các văn bản đến đã quá hạn xử lý.

    Args:
        as_of_date: Ngày tham chiếu (dd/mm/yyyy). Mặc định: hôm nay

    Returns:
        Danh sách VB quá hạn kèm số ngày quá hạn
    """
    results = cache.get_overdue_vb(as_of=as_of_date)

    if not results:
        return "✅ Không có văn bản nào quá hạn!"

    ref = cache._parse_date(as_of_date) if as_of_date else date.today()
    if not ref:
        ref = date.today()

    lines = [f"⚠️ CÓ {len(results)} VĂN BẢN QUÁ HẠN (tính đến {ref.strftime('%d/%m/%Y')}):\n"]
    for vb in results:
        d = cache._parse_date(vb.han_xu_ly)
        days_over = (ref - d).days if d else 0
        lines.append(
            f"• [{vb.so_den_di}] {vb.so_ky_hieu} - {vb.trich_yeu[:80]}\n"
            f"  Hạn: {vb.han_xu_ly} | Quá {days_over} ngày | XL: {vb.xu_ly_chinh}\n"
            f"  Từ: {vb.don_vi_ban_hanh}"
        )
    return "\n".join(lines)


def danh_sach_chua_xu_ly(date_from: str = "", date_to: str = "") -> str:
    """Liệt kê văn bản đến chưa có văn bản đi tương ứng (chưa mapping).

    Args:
        date_from: Ngày bắt đầu (dd/mm/yyyy)
        date_to: Ngày kết thúc (dd/mm/yyyy)

    Returns:
        Danh sách VB đến chưa được xử lý
    """
    results = cache.get_unprocessed_vb(date_from=date_from, date_to=date_to)

    if not results:
        return "✅ Tất cả văn bản đến đã được xử lý."

    lines = [f"📋 CÓ {len(results)} VĂN BẢN ĐẾN CHƯA CÓ VĂN BẢN ĐI:\n"]
    for vb in results[:100]:  # Limit display
        han = f" | Hạn: {vb.han_xu_ly}" if vb.han_xu_ly else ""
        lines.append(
            f"• [{vb.so_den_di}] {vb.so_ky_hieu} - {vb.trich_yeu[:80]}\n"
            f"  Từ: {vb.don_vi_ban_hanh} | Ngày đến: {vb.ngay_den}{han}"
        )
    if len(results) > 100:
        lines.append(f"\n... và {len(results) - 100} văn bản khác.")
    return "\n".join(lines)

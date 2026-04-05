"""MCP Tools: Deadline monitoring & tracking."""

from datetime import date
from core import cache


def check_deadline(days_ahead: int = 7) -> str:
    """Kiểm tra văn bản sắp đến hạn xử lý.

    Args:
        days_ahead: Số ngày tới để kiểm tra (mặc định 7 ngày)

    Returns:
        Danh sách VB sắp đến hạn, sắp xếp theo ngày hạn
    """
    results = cache.get_upcoming_deadlines(days_ahead=days_ahead)

    if not results:
        return f"✅ Không có văn bản nào đến hạn trong {days_ahead} ngày tới."

    today = date.today()
    lines = [f"⏰ CÓ {len(results)} VĂN BẢN ĐẾN HẠN TRONG {days_ahead} NGÀY TỚI:\n"]
    for vb in results:
        d = cache._parse_date(vb.han_xu_ly)
        days_left = (d - today).days if d else 0
        urgency = "🔴" if days_left <= 1 else ("🟡" if days_left <= 3 else "🟢")
        lines.append(
            f"{urgency} [{vb.so_den_di}] {vb.so_ky_hieu} - {vb.trich_yeu[:80]}\n"
            f"   Hạn: {vb.han_xu_ly} (còn {days_left} ngày) | XL: {vb.xu_ly_chinh}\n"
            f"   Từ: {vb.don_vi_ban_hanh}"
        )
    return "\n".join(lines)


def tien_do_xu_ly(xu_ly_chinh: str, date_from: str = "", date_to: str = "") -> str:
    """Xem tiến độ xử lý văn bản của một người/phòng ban.

    Args:
        xu_ly_chinh: Tên người xử lý chính hoặc phòng ban
        date_from: Ngày bắt đầu (dd/mm/yyyy)
        date_to: Ngày kết thúc (dd/mm/yyyy)

    Returns:
        Danh sách VB và tiến độ xử lý của người được chỉ định
    """
    results = cache.get_vb_by_handler(
        xu_ly_chinh=xu_ly_chinh, date_from=date_from, date_to=date_to
    )

    if not results:
        return f"Không tìm thấy văn bản nào do '{xu_ly_chinh}' xử lý."

    # Aggregate stats
    total = len(results)
    da_xl = sum(1 for v in results if v.tien_do == "Đã xử lý")
    chua_xl = sum(1 for v in results if v.tien_do == "Chưa xử lý")
    dang_xl = sum(1 for v in results if v.tien_do == "Đang xử lý")
    qua_han = sum(1 for v in results if v.qua_han == "Quá hạn")

    lines = [
        f"👤 TIẾN ĐỘ XỬ LÝ: {xu_ly_chinh}",
        f"{'='*50}",
        f"Tổng VB: {total} | ✅ Đã XL: {da_xl} | 🔄 Đang XL: {dang_xl} | ⏳ Chưa XL: {chua_xl} | ⚠️ Quá hạn: {qua_han}",
        "",
    ]

    # Show unprocessed/overdue first
    pending = [v for v in results if v.tien_do != "Đã xử lý"]
    if pending:
        lines.append("📋 VĂN BẢN CẦN XỬ LÝ:")
        for vb in pending[:30]:
            han = f" | Hạn: {vb.han_xu_ly}" if vb.han_xu_ly else ""
            qh = " ⚠️ QUÁ HẠN" if vb.qua_han == "Quá hạn" else ""
            lines.append(
                f"  • [{vb.so_den_di}] {vb.so_ky_hieu} - {vb.trich_yeu[:60]}\n"
                f"    {vb.tien_do}{han}{qh}"
            )
        if len(pending) > 30:
            lines.append(f"  ... và {len(pending) - 30} VB khác.")

    return "\n".join(lines)

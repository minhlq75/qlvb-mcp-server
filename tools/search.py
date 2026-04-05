"""MCP Tools: Search & lookup van ban."""

from core import cache


def search_van_ban_den(
    query: str = "",
    date_from: str = "",
    date_to: str = "",
    don_vi: str = "",
    do_khan: str = "",
    tien_do: str = "",
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Tìm kiếm văn bản đến trong hệ thống QLVB.

    Args:
        query: Từ khóa tìm kiếm (tìm trong số ký hiệu, trích yếu, đơn vị ban hành)
        date_from: Ngày bắt đầu (dd/mm/yyyy) - lọc theo ngày đến
        date_to: Ngày kết thúc (dd/mm/yyyy)
        don_vi: Lọc theo đơn vị ban hành
        do_khan: Lọc theo độ khẩn (Thường/Khẩn/Thượng khẩn/Hỏa tốc)
        tien_do: Lọc theo tiến độ (Đã xử lý/Chưa xử lý/Đang xử lý)
        limit: Số kết quả tối đa (mặc định 50)
        offset: Vị trí bắt đầu (phân trang)

    Returns:
        Danh sách văn bản đến dạng text
    """
    results = cache.search_vb_den(
        query=query, date_from=date_from, date_to=date_to,
        don_vi=don_vi, do_khan=do_khan, tien_do=tien_do,
        limit=limit, offset=offset,
    )
    if not results:
        return "Không tìm thấy văn bản đến nào phù hợp."

    lines = [f"Tìm thấy {len(results)} văn bản đến:\n"]
    for vb in results:
        status = f" | {vb.tien_do}" if vb.tien_do else ""
        han = f" | Hạn: {vb.han_xu_ly}" if vb.han_xu_ly else ""
        qh = f" ⚠️ {vb.qua_han}" if vb.qua_han == "Quá hạn" else ""
        lines.append(
            f"• [{vb.so_den_di}] {vb.so_ky_hieu} - {vb.trich_yeu[:100]}\n"
            f"  Từ: {vb.don_vi_ban_hanh} | Ngày đến: {vb.ngay_den}{status}{han}{qh}"
        )
    return "\n".join(lines)


def search_van_ban_di(
    query: str = "",
    date_from: str = "",
    date_to: str = "",
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Tìm kiếm văn bản đi trong hệ thống QLVB.

    Args:
        query: Từ khóa tìm kiếm (tìm trong số ký hiệu, trích yếu)
        date_from: Ngày bắt đầu (dd/mm/yyyy) - lọc theo ngày văn bản
        date_to: Ngày kết thúc (dd/mm/yyyy)
        limit: Số kết quả tối đa (mặc định 50)
        offset: Vị trí bắt đầu (phân trang)

    Returns:
        Danh sách văn bản đi dạng text
    """
    results = cache.search_vb_di(
        query=query, date_from=date_from, date_to=date_to,
        limit=limit, offset=offset,
    )
    if not results:
        return "Không tìm thấy văn bản đi nào phù hợp."

    lines = [f"Tìm thấy {len(results)} văn bản đi:\n"]
    for vb in results:
        ngay = f" | Ngày gửi: {vb.ngay_gui_vb_di}" if vb.ngay_gui_vb_di else ""
        lines.append(
            f"• {vb.so_ky_hieu} - {vb.trich_yeu[:100]}\n"
            f"  Ngày VB: {vb.ngay_van_ban} | XL: {vb.xu_ly_chinh}{ngay}"
        )
    return "\n".join(lines)


def get_van_ban_detail(doc_id: str = "", so_ky_hieu: str = "") -> str:
    """Xem chi tiết một văn bản (đến hoặc đi), kèm thông tin mapping.

    Args:
        doc_id: ID văn bản (ưu tiên nếu có)
        so_ky_hieu: Số ký hiệu văn bản

    Returns:
        Thông tin chi tiết văn bản
    """
    if not doc_id and not so_ky_hieu:
        return "Cần cung cấp doc_id hoặc so_ky_hieu."

    # Try VB đến first
    vb_den = None
    if doc_id:
        vb_den = cache.get_vb_den_by_id(doc_id)
    if not vb_den and so_ky_hieu:
        vb_den = cache.get_vb_den_by_skh(so_ky_hieu)

    if vb_den:
        lines = [
            f"📥 VĂN BẢN ĐẾN",
            f"Số đến: {vb_den.so_den_di}",
            f"Số ký hiệu: {vb_den.so_ky_hieu}",
            f"Trích yếu: {vb_den.trich_yeu}",
            f"Đơn vị ban hành: {vb_den.don_vi_ban_hanh}",
            f"Ngày văn bản: {vb_den.ngay_van_ban}",
            f"Ngày đến: {vb_den.ngay_den}",
            f"Độ khẩn: {vb_den.do_khan}",
            f"Hạn xử lý: {vb_den.han_xu_ly or 'Không có'}",
            f"Xử lý chính: {vb_den.xu_ly_chinh}",
            f"Tiến độ: {vb_den.tien_do}",
            f"Tình trạng: {vb_den.qua_han or 'Còn hạn'}",
        ]
        # Get mapping
        mappings = cache.get_mapping_for_vb_den(vb_den.so_ky_hieu)
        if mappings:
            lines.append(f"\n📎 VĂN BẢN ĐI LIÊN QUAN ({len(mappings)}):")
            for m in mappings:
                lines.append(f"  • {m.di_so_ky_hieu} - {m.trich_yeu_vbdi[:80]}")
                lines.append(f"    Ngày gửi: {m.ngay_gui_vbdi} | Level: {m.match_level} | {m.ghi_chu}")
        else:
            lines.append("\n📎 Chưa có văn bản đi liên quan.")
        return "\n".join(lines)

    # Try VB đi
    vb_di = cache.get_vb_di_by_skh(so_ky_hieu) if so_ky_hieu else None
    if vb_di:
        lines = [
            f"📤 VĂN BẢN ĐI",
            f"Số ký hiệu: {vb_di.so_ky_hieu}",
            f"Trích yếu: {vb_di.trich_yeu}",
            f"Ngày văn bản: {vb_di.ngay_van_ban}",
            f"Ngày gửi: {vb_di.ngay_gui_vb_di or 'Chưa có'}",
            f"Xử lý chính: {vb_di.xu_ly_chinh}",
        ]
        mappings = cache.get_mapping_for_vb_di(vb_di.so_ky_hieu)
        if mappings:
            lines.append(f"\n📎 VĂN BẢN ĐẾN LIÊN QUAN ({len(mappings)}):")
            for m in mappings:
                lines.append(f"  • {m.den_so_ky_hieu} | {m.ghi_chu}")
        return "\n".join(lines)

    return f"Không tìm thấy văn bản với {'doc_id=' + doc_id if doc_id else 'SKH=' + so_ky_hieu}"


def get_mapping(so_ky_hieu: str) -> str:
    """Xem mapping giữa VB đến và VB đi cho một số ký hiệu.

    Args:
        so_ky_hieu: Số ký hiệu văn bản (đến hoặc đi)

    Returns:
        Thông tin mapping
    """
    # Try as VB đến
    mappings = cache.get_mapping_for_vb_den(so_ky_hieu)
    if mappings:
        lines = [f"Mapping cho VB đến {so_ky_hieu}:\n"]
        for m in mappings:
            lines.append(
                f"→ VB đi: {m.di_so_ky_hieu}\n"
                f"  Trích yếu: {m.trich_yeu_vbdi[:100]}\n"
                f"  Ngày gửi: {m.ngay_gui_vbdi} | Match level: {m.match_level}\n"
                f"  Ghi chú: {m.ghi_chu} | Tình hình: {m.tinh_hinh}"
            )
        return "\n".join(lines)

    # Try as VB đi
    mappings = cache.get_mapping_for_vb_di(so_ky_hieu)
    if mappings:
        lines = [f"Mapping cho VB đi {so_ky_hieu}:\n"]
        for m in mappings:
            lines.append(f"← VB đến: {m.den_so_ky_hieu} | {m.ghi_chu}")
        return "\n".join(lines)

    return f"Không tìm thấy mapping nào cho SKH: {so_ky_hieu}"

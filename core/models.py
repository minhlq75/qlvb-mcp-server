"""Pydantic models for QLVB data types."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class VanBanDen(BaseModel):
    """Văn bản đến (incoming document)."""
    doc_id: str = ""
    so_den_di: str = ""
    so_ky_hieu: str = ""
    trich_yeu: str = ""
    don_vi_ban_hanh: str = ""
    ngay_van_ban: str = ""
    ngay_den: str = ""
    do_khan: str = "Thường"
    han_xu_ly: str = ""
    xu_ly_chinh: str = ""
    tien_do: str = ""
    qua_han: str = ""


class VanBanDi(BaseModel):
    """Văn bản đi (outgoing document)."""
    doc_id: str = ""
    so_den_di: str = ""
    so_ky_hieu: str = ""
    trich_yeu: str = ""
    don_vi_ban_hanh: str = ""
    ngay_van_ban: str = ""
    ngay_den: str = ""
    xu_ly_chinh: str = ""
    tien_do: str = ""
    ngay_gui_vb_di: str = ""


class MappingResult(BaseModel):
    """Mapping VB đến ↔ VB đi."""
    den_so_ky_hieu: str
    di_so_ky_hieu: str
    match_level: int = 0
    ghi_chu: str = ""
    trich_yeu_vbdi: str = ""
    ngay_gui_vbdi: str = ""
    tinh_hinh: str = ""


class ThongKeResult(BaseModel):
    """Kết quả thống kê."""
    tong_vb_den: int = 0
    tong_vb_di: int = 0
    da_xu_ly: int = 0
    chua_xu_ly: int = 0
    dang_xu_ly: int = 0
    qua_han: int = 0
    co_mapping: int = 0
    chua_mapping: int = 0
    date_from: str = ""
    date_to: str = ""


class CacheStatus(BaseModel):
    """Trạng thái cache."""
    total_vb_den: int = 0
    total_vb_di: int = 0
    total_mappings: int = 0
    total_extracted_texts: int = 0
    years_cached: list[int] = Field(default_factory=list)
    last_sync: str = ""
    db_size_mb: float = 0.0

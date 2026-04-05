#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
QLVB MCP Server - Cầu nối dữ liệu hệ thống Quản lý Văn bản Hà Nội.

Hỗ trợ transport:
  - stdio (mặc định): cho GoClaw, Claude Code, và các MCP client local
  - streamable-http: cho remote access (--http flag)

Usage:
  python server.py              # stdio mode
  python server.py --http       # HTTP mode on port 8080
  python server.py --http 9090  # HTTP mode on custom port
"""

import sys
import os

# Add server root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastmcp import FastMCP

# ─── Initialize server ────────────────────────────────────

server = FastMCP(
    "QLVB Document Server",
    instructions=(
        "MCP Server kết nối với hệ thống Quản lý Văn bản (QLVB) của "
        "Quỹ Đầu tư Phát triển Thành phố Hà Nội. "
        "Server cung cấp các công cụ tra cứu, thống kê, theo dõi deadline, "
        "và đồng bộ dữ liệu văn bản đến/đi. "
        "Hầu hết các tool đọc từ SQLite cache (nhanh, không cần login). "
        "Tool sync_data yêu cầu login API để cập nhật dữ liệu mới."
    ),
)


# ─── Register Tools ───────────────────────────────────────

# === Search & Lookup ===

from tools.search import (
    search_van_ban_den,
    search_van_ban_di,
    get_van_ban_detail,
    get_mapping,
)

server.tool()(search_van_ban_den)
server.tool()(search_van_ban_di)
server.tool()(get_van_ban_detail)
server.tool()(get_mapping)

# === Statistics & Reporting ===

from tools.stats import (
    thong_ke_van_ban,
    danh_sach_qua_han,
    danh_sach_chua_xu_ly,
)

server.tool()(thong_ke_van_ban)
server.tool()(danh_sach_qua_han)
server.tool()(danh_sach_chua_xu_ly)

# === Monitoring & Tracking ===

from tools.monitor import (
    check_deadline,
    tien_do_xu_ly,
)

server.tool()(check_deadline)
server.tool()(tien_do_xu_ly)

# === Admin ===

from tools.admin import (
    cache_status,
    sync_data,
)

server.tool()(cache_status)
server.tool()(sync_data)


# ─── Resources ────────────────────────────────────────────

@server.resource("qlvb://stats/summary")
def stats_summary() -> str:
    """Tổng quan nhanh: số VB đến/đi, tỷ lệ quá hạn."""
    from tools.stats import thong_ke_van_ban
    return thong_ke_van_ban()


@server.resource("qlvb://cache/status")
def resource_cache_status() -> str:
    """Trạng thái cache database."""
    from tools.admin import cache_status
    return cache_status()


# ─── Run ──────────────────────────────────────────────────

if __name__ == "__main__":
    if "--http" in sys.argv:
        idx = sys.argv.index("--http")
        port = int(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) and sys.argv[idx + 1].isdigit() else 8080
        print(f"[QLVB MCP] Starting HTTP server on port {port}...")
        server.run(transport="streamable-http", host="0.0.0.0", port=port)
    else:
        server.run(transport="stdio")

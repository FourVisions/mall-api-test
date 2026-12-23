"""从本机 litemall 的 Swagger 文档生成 docs/接口清单.md。

用法（在 mall_api_test 目录下，需先启动 litemall）：
    python scripts/gen_api_list.py
数据来源：http://localhost:8080/v2/api-docs?group=admin / group=wx
"""
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "http://localhost:8080"

# 已被本项目用例覆盖的接口（路径 -> 用例所在文件）
COVERED = {
    "/admin/auth/login": "test_admin_auth.py",
    "/admin/auth/info": "test_admin_auth.py",
    "/admin/auth/logout": "test_admin_auth.py",
    "/admin/auth/kaptcha": "test_admin_auth.py",
    "/admin/goods/list": "test_admin_goods.py",
    "/admin/goods/detail": "test_admin_goods.py",
    "/admin/goods/catAndBrand": "test_admin_goods.py",
    "/admin/category/list": "test_admin_goods.py",
    "/admin/coupon/list": "test_admin_goods.py",
    "/admin/user/list": "test_admin_goods.py",
    "/admin/user/detail": "test_admin_goods.py",
    "/wx/auth/login": "test_wx_auth.py / test_wx_order_db.py",
    "/wx/auth/info": "test_wx_auth.py",
    "/wx/auth/logout": "test_wx_auth.py",
    "/wx/auth/profile": "test_wx_auth.py",
    "/wx/goods/count": "test_wx_goods.py",
    "/wx/goods/list": "test_wx_goods.py",
    "/wx/goods/detail": "test_wx_goods.py",
    "/wx/goods/related": "test_wx_goods.py",
    "/wx/goods/category": "test_wx_goods.py",
    "/wx/catalog/index": "test_wx_catalog.py",
    "/wx/catalog/current": "test_wx_catalog.py",
    "/wx/catalog/all": "test_wx_catalog.py",
    "/wx/catalog/getfirstcategory": "test_wx_catalog.py",
    "/wx/catalog/getsecondcategory": "test_wx_catalog.py",
    "/wx/address/list": "test_wx_cart_coupon_address.py",
    "/wx/address/detail": "test_wx_cart_coupon_address.py",
    "/wx/address/save": "test_wx_cart_coupon_address.py",
    "/wx/address/delete": "test_wx_cart_coupon_address.py",
    "/wx/cart/index": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/cart/add": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/cart/update": "test_wx_cart_coupon_address.py",
    "/wx/cart/checked": "test_wx_cart_coupon_address.py",
    "/wx/cart/delete": "test_wx_cart_coupon_address.py",
    "/wx/cart/goodscount": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/cart/checkout": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/coupon/list": "test_wx_cart_coupon_address.py",
    "/wx/coupon/mylist": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/coupon/receive": "test_wx_cart_coupon_address.py / test_wx_order_db.py",
    "/wx/order/list": "test_wx_order_db.py",
    "/wx/order/detail": "test_wx_order_db.py",
    "/wx/order/submit": "test_wx_order_db.py",
    "/wx/order/cancel": "test_wx_order_db.py",
}

METHODS = ("get", "post", "put", "delete", "patch")


def fetch(group: str) -> dict:
    resp = requests.get(f"{BASE_URL}/v2/api-docs", params={"group": group}, timeout=30)
    resp.raise_for_status()
    return resp.json()


def main():
    lines = [
        "# litemall 接口清单",
        "",
        "> 由 `scripts/gen_api_list.py` 从本机 Swagger（`/v2/api-docs`）自动生成，",
        "> 重新生成：先启动 litemall，再在项目根目录执行 `python scripts/gen_api_list.py`。",
        "",
    ]
    summary_rows = []
    sections = []
    total = covered_total = 0

    for group in ("admin", "wx"):
        doc = fetch(group)
        paths = doc.get("paths", {})
        by_tag = {}
        group_total = group_covered = 0
        for path, methods in paths.items():
            for method, op in methods.items():
                if method not in METHODS:
                    continue
                tag = (op.get("tags") or ["未分组"])[0]
                summary = op.get("summary") or op.get("description") or ""
                is_cov = path in COVERED
                group_total += 1
                group_covered += 1 if is_cov else 0
                by_tag.setdefault(tag, []).append(
                    (method.upper(), path, summary.strip().split("\n")[0], is_cov))
        total += group_total
        covered_total += group_covered
        summary_rows.append((group, len(paths), group_total, group_covered))
        sections.append(f"## {group} 端（{group_total} 个接口，已覆盖 {group_covered} 个）\n")
        for tag in sorted(by_tag):
            rows = sorted(by_tag[tag], key=lambda x: (x[1], x[0]))
            sections.append(f"### {tag}\n")
            sections.append("| 方法 | 路径 | 说明 | 已覆盖 | 用例文件 |")
            sections.append("|---|---|---|---|---|")
            for method, path, summary, is_cov in rows:
                mark = "✅" if is_cov else ""
                cases = COVERED.get(path, "") if is_cov else ""
                sections.append(f"| {method} | `{path}` | {summary} | {mark} | {cases} |")
            sections.append("")

    lines.append("## 覆盖概况")
    lines.append("")
    lines.append("| 分组 | 路径数 | 接口数 | 已覆盖 | 覆盖率 |")
    lines.append("|---|---|---|---|---|")
    for group, n_paths, n_ep, n_cov in summary_rows:
        rate = f"{n_cov / n_ep * 100:.1f}%" if n_ep else "-"
        lines.append(f"| {group} | {n_paths} | {n_ep} | {n_cov} | {rate} |")
    rate_all = f"{covered_total / total * 100:.1f}%" if total else "-"
    lines.append(f"| **合计** | - | **{total}** | **{covered_total}** | **{rate_all}** |")
    lines.append("")
    lines.append("> 说明：接口总数来自 litemall 自带的 Swagger 文档；✅ 表示有对应用例覆盖（含主流程和异常入参）。"
                 "后台商品新增/编辑/删除、订单发货/退款、团购、秒杀、上传等接口尚未覆盖，属于后续可扩展范围。")
    lines.append("")

    out = ROOT / "docs" / "接口清单.md"
    out.write_text("\n".join(lines + sections), encoding="utf-8")
    print(f"写入 {out}")
    for group, n_paths, n_ep, n_cov in summary_rows:
        print(f"  {group}: 接口 {n_ep}，已覆盖 {n_cov}")
    print(f"  合计: 接口 {total}，已覆盖 {covered_total} ({rate_all})")


if __name__ == "__main__":
    sys.exit(main())

"""
笔尖家教订单爬虫
==================
独立于主项目运行，将 https://www.willhumanedu.com/choose_city.html 中热门城市的家教订单
爬取后写入 jiajiao 项目的辅导需求数据库。

生产环境不需要本功能，仅在本地/开发环境使用。
"""
import os
import sys
import re
import json
import time
import random
import argparse
from typing import List, Dict, Any, Optional

import requests
from django.db import models


# Windows 终端默认 GBK，强制 UTF-8 输出避免中文乱码
if sys.platform == "win32":
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass


# ---------- 配置 ----------
API_URL = "https://wlrl.jjunionedu.com/app/index.php"
LIST_SIGN = "196dc9fc9966ac8e9a654bd7dcd38c75"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def make_form(extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """生成表单基础字段。"""
    form = {
        "i": "2",
        "v": "1.0",
        "from": "website",
        "c": "entry",
        "a": "website",
        "m": "zh_tcwq",
        "timestamp": str(int(time.time() * 1000)),
        "nostr": str(random.randint(100, 999)),
        "appid": "wxed76476f500d1f7c",
    }
    if extra:
        form.update(extra)
    return form


def fetch_popular_cities() -> List[Dict[str, str]]:
    """从 choose_city.html 的热门城市板块提取城市名称与首页 URL。"""
    url = "https://www.willhumanedu.com/choose_city.html"
    print(f"[城市] 正在获取热门城市列表: {url}")
    resp = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    # 页面响应头未声明 charset，requests 会默认使用 ISO-8859-1，需显式按 UTF-8 解码
    resp.encoding = resp.apparent_encoding or "utf-8"
    html = resp.text

    cities = []
    seen_names = set()
    for match in re.finditer(r'<a[^>]*href="(https?://[a-z0-9]+\.jjunionedu\.com/?)"[^>]*>([^<]+)</a>', html):
        base_url = match.group(1).rstrip("/") + "/"
        city = match.group(2).strip()
        if not city:
            continue
        if not city.endswith("市"):
            city += "市"
        if city in seen_names:
            continue
        seen_names.add(city)
        cities.append({"name": city, "base_url": base_url})

    if not cities:
        print("  [警告] 未解析到热门城市")
        return []

    print(f"  [城市] 共 {len(cities)} 个热门城市: {', '.join(c['name'] for c in cities)}")
    return cities


def fetch_order_list(city: str, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
    """调用 GetTzList 接口获取订单列表。"""
    form = make_form({
        "sign": LIST_SIGN,
        "do": "GetTzList",
        "cityname": city,
        "page": str(page),
        "pagesize": str(page_size),
        "hot": "1",
    })
    resp = requests.post(API_URL, data=form, timeout=30, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        print(f"  [警告] {city} 第 {page} 页返回格式异常: {type(data)}")
        return []
    return [item.get("tz", {}) for item in data if item.get("tz")]


def parse_salary(details: str, salary_str: str) -> tuple:
    """从详情文本和薪资字段解析预算范围。"""
    budget_min = None
    budget_max = None

    # 优先使用 salary 字段作为默认值
    if salary_str:
        try:
            s = float(salary_str)
            budget_min = budget_max = int(s)
        except ValueError:
            pass

    # 再从详情中匹配范围，如 "200-250一小时" "110~120元每小时"
    # 注意：详情里常包含授课时长（如 "1~2小时"），需排除无 "元" 且数值过小的时间范围
    candidates = []
    for match in re.finditer(
        r'(?<![\d.])(\d+)\s*[\-~～]\s*(\d+)\s*(元?\s*(?:每?小时|一小时|小时)|元/小时)',
        details,
    ):
        unit = match.group(3)
        min_val = int(match.group(1))
        max_val = int(match.group(2))
        # 只保留明显是薪水的范围：单位含 "元" 或时薪不低于 50 元
        if "元" in unit or min_val >= 50:
            candidates.append((min_val, max_val))

    if candidates:
        # 优先选择范围最宽（差值最大）的候选，避免 "200~250" 被 salary_str 的单个值覆盖
        budget_min, budget_max = max(candidates, key=lambda x: (x[1] - x[0], x[1]))

    return budget_min, budget_max


def parse_order(item: Dict[str, Any], city_name: str = "") -> Optional[Dict[str, Any]]:
    """将 API 返回的 tz 对象解析为统一格式。"""
    order_id = item.get("id")
    if not order_id:
        return None

    details = item.get("details") or ""
    salary_str = item.get("salary") or ""
    budget_min, budget_max = parse_salary(details, salary_str)

    # 年级、科目
    grade_level = item.get("type_name") or ""
    subject = item.get("type2_name") or ""

    # 城市：优先使用接口返回的 cityname，缺失时回退到传入的城市名
    city = (item.get("cityname") or "").strip() or city_name
    if city and not city.endswith("市"):
        city += "市"

    # 标题
    title = f"{city}{item.get('user_name') or '家长'}找{grade_level}{subject}家教"

    return {
        "id": order_id,
        "title": title[:100],
        "contact": item.get("user_name") or "家长",
        "subject": subject,
        "grade_level": grade_level,
        "description": details,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "city": city,
        "address": item.get("address") or "",
        "source_data": item,
    }


def fetch_top_orders(city: str, limit: int = 20, sleep: float = 0.5) -> List[Dict[str, Any]]:
    """获取某城市前 N 个订单。"""
    orders = []
    page = 1
    page_size = 20
    while len(orders) < limit:
        print(f"[订单列表] {city} 第 {page} 页...")
        items = fetch_order_list(city, page, page_size)
        if not items:
            break
        for item in items:
            parsed = parse_order(item, city_name=city)
            if parsed:
                orders.append(parsed)
            if len(orders) >= limit:
                break
        if len(items) < page_size:
            break
        page += 1
        time.sleep(sleep)

    print(f"  [订单列表] {city} 共 {len(orders)} 个订单")
    return orders[:limit]


def ensure_student_user(User, data: Dict[str, Any]) -> Any:
    """为订单创建或复用一个学生用户，返回 User 对象。"""
    order_id = data.get("id")
    contact = data.get("contact") or "家长"
    city = data.get("city", "")

    # 用户名去掉前缀字母/编号，只保留中文
    username = re.sub(r"[^\u4e00-\u9fa5]", "", contact).strip() or f"家长{order_id}"
    username = re.sub(r"(?:[\s_\-\.]?\d+)+$", "", username).strip() or f"家长{order_id}"

    # 生成唯一手机号
    base_phone = f"188{str(order_id).zfill(8)}"
    phone = base_phone
    if User.objects.filter(phone=phone).exists():
        for _ in range(20):
            candidate = f"188{str(order_id).zfill(4)}{random.randint(0, 9999):04d}"
            if not User.objects.filter(phone=candidate).exists():
                phone = candidate
                break

    # 如果用户名已存在，追加订单 ID
    original_username = username
    suffix = 1
    while User.objects.filter(username=username).exists():
        username = f"{original_username}{order_id}_{suffix}"
        suffix += 1

    user = User.objects.create(
        username=username,
        phone=phone,
        role="student",
        status="active",
        is_active=True,
    )
    return user


def save_order(TutorDemand, User, data: Dict[str, Any]) -> Optional[Any]:
    """将单个订单写入 TutorDemand，返回对象或 None。"""
    # 去重：相同描述的订单视为同一条需求；描述为空时按标题去重
    duplicate_q = models.Q(description=data.get("description")) if data.get("description") else models.Q(title=data.get("title"))
    if TutorDemand.objects.filter(duplicate_q).exists():
        print(f"    [跳过] 订单已存在: {data.get('title')[:30]}")
        return None

    user = ensure_student_user(User, data)

    demand = TutorDemand.objects.create(
        user=user,
        subject=data.get("subject") or "其他",
        grade_level=data.get("grade_level") or "其他",
        title=data.get("title")[:100],
        description=data.get("description") or data.get("title"),
        budget_min=data.get("budget_min"),
        budget_max=data.get("budget_max"),
        work_type="不限",
        gender="不限",
        preferred_time=[],
        images=[],
        is_urgent=False,
        status="寻找中",
        audit_status="approved",
    )
    print(f"    [写入] 订单 ID={data.get('id')} {data.get('title')[:30]}")
    return demand


def setup_django(settings_module: str):
    """初始化 Django ORM。"""
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    import django
    django.setup()


def main():
    parser = argparse.ArgumentParser(description="笔尖家教订单爬虫")
    parser.add_argument("--settings", default="config.settings.development", help="Django settings 模块")
    parser.add_argument("--dry-run", action="store_true", help="只爬取不写入数据库，可配合 --output 保存 JSON")
    parser.add_argument("--output", help="将结果保存为 JSON 文件")
    parser.add_argument("--sleep", type=float, default=0.5, help="请求间隔秒数")
    parser.add_argument("--city", help="只爬指定城市，如 北京市")
    args = parser.parse_args()

    setup_django(args.settings)
    from apps.users.models import User
    from apps.demand.models import TutorDemand

    print("=" * 50)
    print("笔尖家教订单爬虫")
    print("=" * 50)

    cities = fetch_popular_cities()
    if args.city:
        cities = [c for c in cities if c["name"] == args.city]
        if not cities:
            print(f"[错误] 未找到城市: {args.city}")
            return

    all_orders = []
    for city_info in cities:
        city_name = city_info["name"]
        print(f"\n[开始] 城市: {city_name}")
        orders = fetch_top_orders(city_name, limit=20, sleep=args.sleep)
        all_orders.extend(orders)
        if not args.dry_run:
            for order in orders:
                save_order(TutorDemand, User, order)

    print(f"\n共爬取 {len(all_orders)} 条订单数据（{len(cities)} 个城市）")

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(all_orders, f, ensure_ascii=False, indent=2)
        print(f"[保存] 已写入 {args.output}")

    if args.dry_run:
        print("[dry-run] 不写入数据库，退出")


if __name__ == "__main__":
    main()

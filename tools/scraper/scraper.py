"""
笔尖家教教员库爬虫
====================
独立于主项目运行，将 https://www.willhumanedu.com/teacher_library.html 的教员信息
爬取后写入 jiajiao 项目的老师数据库。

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
DETAIL_SIGN = "asadasd"
DEFAULT_CITY = "北京市"
SOURCE_BASE_URL = "https://www.willhumanedu.com/teacher_library.html"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def make_form(extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """构造公共表单参数"""
    return {
        "i": "2",
        "v": "1.0",
        "from": "website",
        "c": "entry",
        "a": "website",
        "m": "zh_tcwq",
        "timestamp": str(int(time.time() * 1000)),
        "nostr": str(random.randint(100, 999)),
        **(extra or {}),
    }


def fetch_list_page(page: int = 1, page_size: int = 9, city: str = DEFAULT_CITY) -> Dict[str, Any]:
    """获取教员列表"""
    form = make_form({
        "sign": LIST_SIGN,
        "do": "GetJyList",
        "type": "2",
        "cityname": city,
        "page": str(page),
        "pagesize": str(page_size),
    })
    resp = requests.post(API_URL, data=form, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_teacher_detail(teacher_id: str, city: str = DEFAULT_CITY) -> Optional[Dict[str, Any]]:
    """获取教员详情"""
    form = make_form({
        "sign": DETAIL_SIGN,
        "do": "GetJyInfo",
        "cityname": city,
        "id": teacher_id,
        "appid": "wxed76476f500d1f7c",
    })
    resp = requests.post(API_URL, data=form, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    store_list = data.get("store") or []
    return store_list[0] if store_list else None


def parse_announcement(announcement: str) -> tuple:
    """解析 '学校|年级专业' 格式"""
    if not announcement:
        return "", ""
    parts = announcement.split("|", 1)
    school = parts[0].strip()
    major = parts[1].strip() if len(parts) > 1 else ""
    return school, major


def parse_address(address: str, cityname: str = "") -> tuple:
    """从地址中尝试提取省市"""
    if not address:
        if cityname:
            return ("北京市" if "北京" in cityname else ""), cityname
        return "", ""
    province = ""
    city = ""
    # 优先匹配直辖市
    for direct in ["北京", "上海", "天津", "重庆"]:
        if direct in address or (cityname and direct in cityname):
            province = direct + "市"
            city = direct + "市"
            break
    if not city:
        m = re.search(r"^(.*?省|.*?自治区)?(.*?市)?", address)
        if m:
            province = m.group(1) or ""
            city = m.group(2) or ""
    if not city and cityname:
        city = cityname
    return province, city


def parse_free_time(free_time_str: str) -> List[Dict[str, Any]]:
    """
    将 free_time 字符串解析为 available_times 结构。
    21 位：周一到周日，每天上午/下午/晚上。
    """
    if not free_time_str:
        return []
    bits = free_time_str.split(",")
    if len(bits) != 21:
        return []
    days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    periods = ["上午", "下午", "晚上"]
    available = []
    for day_idx, day_name in enumerate(days):
        for period_idx, period_name in enumerate(periods):
            pos = day_idx * 3 + period_idx
            if pos < len(bits) and bits[pos].strip() == "1":
                available.append({
                    "day": day_name,
                    "period": period_name,
                })
    return available


def fetch_teacher_ids_from_html(city_base_url: str, limit: int = 20) -> List[str]:
    """访问城市首页的教员库页面，从 HTML 中提取前 N 个教员详情 ID。"""
    base = city_base_url.rstrip("/") + "/"
    list_url = f"{base}teachers"
    print(f"[列表] 正在访问城市教员库: {list_url}")
    resp = requests.get(list_url, timeout=30, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    html = resp.text

    ids = []
    # 匹配形如 /teacher/32711 或 http://xxx.jjunionedu.com/teacher/32711
    for match in re.finditer(r'href="[^"]*?/teacher/(\d+)(?:\.html)?"', html):
        tid = match.group(1)
        if tid not in ids:
            ids.append(tid)
        if len(ids) >= limit:
            break

    if not ids:
        print("  [警告] 未从教员库页面解析到教员链接")
    else:
        print(f"  [列表] 解析到 {len(ids)} 个教员 ID")
    return ids[:limit]


def fetch_top_teachers(city_name: str, city_base_url: str, limit: int = 20, sleep: float = 0.5) -> List[Dict[str, Any]]:
    """获取某城市前 N 名教员详情。
    流程：城市首页 -> 教员库 -> 解析前 20 个教员详情页 -> API 获取详情。
    """
    teachers = []
    ids = fetch_teacher_ids_from_html(city_base_url, limit)
    if not ids:
        return teachers

    for teacher_id in ids:
        detail = fetch_teacher_detail(teacher_id, city_name)
        if not detail:
            print(f"  [跳过] ID={teacher_id} 详情获取失败")
            continue
        teachers.append(detail)
        print(f"  [获取] {detail.get('store_name')} (ID={teacher_id})")
        time.sleep(sleep)
    return teachers


def fetch_all_teachers(city: str = DEFAULT_CITY, max_pages: int = 0, sleep: float = 0.5) -> List[Dict[str, Any]]:
    """
    爬取所有教员（先列表，再详情）。
    max_pages=0 表示不限制页数。
    """
    teachers = []
    page = 1
    page_size = 18
    while True:
        print(f"[列表] 正在获取第 {page} 页...")
        data = fetch_list_page(page, page_size, city)
        page_list = data.get("list") or []
        total_pages = data.get("total_pages") or 1

        if not page_list:
            break

        for item in page_list:
            teacher_id = item.get("id")
            if not teacher_id:
                continue
            detail = fetch_teacher_detail(teacher_id, city)
            if not detail:
                print(f"  [跳过] ID={teacher_id} 详情获取失败")
                continue
            teachers.append(detail)
            print(f"  [获取] {detail.get('store_name')} (ID={teacher_id})")
            time.sleep(sleep)

        if max_pages and page >= max_pages:
            print(f"[停止] 已达到最大页数限制 {max_pages}")
            break
        if page >= total_pages:
            print("[完成] 已到达最后一页")
            break
        page += 1

    return teachers


def fetch_popular_cities() -> List[Dict[str, str]]:
    """从 choose_city.html 的热门城市板块提取城市名称与首页 URL。
    返回形如 [{"name": "北京市", "base_url": "http://beijing.jjunionedu.com/"}, ...]
    """
    url = "https://www.willhumanedu.com/choose_city.html"
    print(f"[城市] 正在获取热门城市列表: {url}")
    resp = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    # 页面响应头未声明 charset，requests 会默认使用 ISO-8859-1，需显式按 UTF-8 解码
    resp.encoding = resp.apparent_encoding or "utf-8"
    html = resp.text

    cities = []
    seen_names = set()
    # 匹配形如 <a href="http://beijing.jjunionedu.com/">北京</a>
    for match in re.finditer(r'<a[^>]*href="(https?://[a-z0-9]+\.jjunionedu\.com/?)"[^>]*>([^<]+)</a>', html):
        base_url = match.group(1).rstrip("/") + "/"
        city = match.group(2).strip()
        if not city:
            continue
        # 补全“市”后缀，如“北京”->“北京市”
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


# ---------- Django ORM 写入 ----------
def setup_django(settings_module: str = "config.settings.development"):
    """初始化 Django 环境"""
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    import django
    django.setup()


def import_models():
    from apps.users.models import User, TeacherProfile
    return User, TeacherProfile


def ensure_user(User, TeacherProfile, data: Dict[str, Any]) -> Any:
    """将单个教员写入数据库，返回 User 对象"""
    source_id = data.get("id")
    raw_name = (data.get("store_name") or "").strip()
    # 没有姓名或姓名只是占位符时跳过
    if not raw_name or raw_name == f"教员{source_id}" or re.match(r"^\d+$", raw_name):
        print(f"  [跳过] ID={source_id} 未获取到有效姓名")
        return None

    # 去掉姓名末尾的各种编号，如 "邹睿桐_32710" / "邹睿桐32710" / "邹睿桐 32710" -> "邹睿桐"
    store_name = re.sub(r"(?:[\s_\-\.]?\d+)+$", "", raw_name).strip() or raw_name

    # 优先使用不带编号的姓名作为用户名；若已存在则追加 source_id 保证唯一
    username = store_name
    if User.objects.filter(username=username).exists():
        username = f"{store_name}_{source_id}"
        if User.objects.filter(username=username).exists():
            print(f"  [跳过] 用户名已存在: {username}")
            return None

    phone = f"199{str(source_id).zfill(8)}"
    if User.objects.filter(phone=phone).exists():
        # 手机号冲突时随机生成后 4 位，重试最多 20 次
        new_phone = phone
        for _ in range(20):
            candidate = f"199{str(source_id).zfill(4)}{random.randint(0, 9999):04d}"
            if not User.objects.filter(phone=candidate).exists():
                new_phone = candidate
                break
        if new_phone == phone:
            print(f"  [跳过] 手机号无法生成唯一值: {phone}")
            return None
        phone = new_phone
        print(f"  [提示] 手机号冲突，已替换为: {phone}")

    school, major = parse_announcement(data.get("announcement", ""))
    province, city = parse_address(data.get("address", ""), data.get("cityname", ""))

    # 科目 / 年级：优先使用详情数组，去重
    subjects = data.get("type_sub_name") or []
    grade_levels = data.get("type2_sub_name") or []
    if isinstance(subjects, str):
        subjects = [s.strip() for s in subjects.split(",") if s.strip()]
    if isinstance(grade_levels, str):
        grade_levels = [g.strip() for g in grade_levels.split(",") if g.strip()]
    # 去重并保持顺序
    subjects = list(dict.fromkeys(subjects))
    grade_levels = list(dict.fromkeys(grade_levels))
    # 补充主科目/主年级
    main_subject = data.get("type_name", "")
    main_grade = data.get("type2_name", "")
    if main_subject and main_subject not in subjects:
        subjects.insert(0, main_subject)
    if main_grade and main_grade not in grade_levels:
        grade_levels.insert(0, main_grade)

    # 空闲时间
    available_times = parse_free_time(data.get("free_time", ""))

    # 照片分类
    # 头像：logo -> User.avatar
    # 生活照/展示图：ad -> exp_images
    # 资质/营业执照：yyzz_img -> certification_images
    # 身份证照片：sfz_img -> id_card_front / id_card_back
    ad_images = []
    if data.get("ad"):
        ad_images = [url.strip() for url in data["ad"].split(",") if url.strip()]

    certification_images = []
    if data.get("yyzz_img"):
        certification_images = [url.strip() for url in data["yyzz_img"].split(",") if url.strip()]

    id_card_images = []
    if data.get("sfz_img"):
        id_card_images = [url.strip() for url in data["sfz_img"].split(",") if url.strip()]
    id_card_front = id_card_images[0] if len(id_card_images) > 0 else ""
    id_card_back = id_card_images[1] if len(id_card_images) > 1 else ""

    salary = data.get("salary") or "0"
    try:
        price_max = float(salary)
    except (ValueError, TypeError):
        price_max = 0

    # 个人介绍写入“教师简介”（introduction），不重复填充教学经验/教学案例
    introduction = (data.get("details") or "").strip()

    # 随机评分 4.0 ~ 4.9，保留 1 位小数
    avg_rating = round(random.uniform(4.0, 4.9), 1)

    user = User.objects.create(
        username=username,
        phone=phone,
        role="teacher",
        status="active",
        avatar=data.get("logo") or "",
    )

    TeacherProfile.objects.create(
        user=user,
        audit_status="approved",
        graduate_school=school,
        major=major,
        province=province,
        city=city,
        subjects=subjects,
        grade_levels=grade_levels,
        introduction=introduction,
        teaching_cases="",
        teach_type=data.get("teach_type") or "",
        teaching_experience="",
        price_min=0,
        price_max=price_max,
        certification_images=certification_images,
        edu_images=[],
        exp_images=ad_images,
        id_card_front=id_card_front,
        id_card_back=id_card_back,
        available_times=available_times,
        avg_rating=avg_rating,
    )

    print(f"  [入库] {store_name} -> {user.id}")
    return user


def main():
    parser = argparse.ArgumentParser(description="笔尖家教教员库爬虫")
    parser.add_argument("--city", default=DEFAULT_CITY, help="城市名称，默认北京市")
    parser.add_argument("--max-pages", type=int, default=0, help="最大爬取页数，0为不限")
    parser.add_argument("--sleep", type=float, default=0.5, help="请求间隔秒数")
    parser.add_argument("--settings", default="config.settings.development", help="Django settings模块")
    parser.add_argument("--dry-run", action="store_true", help="只爬取不写入数据库")
    parser.add_argument("--output", default="", help="将爬取结果保存为 JSON 文件（dry-run 时尤其有用）")
    parser.add_argument("--popular-cities", action="store_true", help="爬取 choose_city.html 中热门城市的老师（每个城市前20名）")
    args = parser.parse_args()

    print("=" * 50)
    print("笔尖家教教员库爬虫")
    if args.popular_cities:
        print("模式: 热门城市（每个城市前20名）")
    else:
        print(f"目标城市: {args.city}")
    print(f"Django settings: {args.settings}")
    print(f"写入数据库: {'否（dry-run）' if args.dry_run else '是'}")
    if args.output:
        print(f"结果保存到: {args.output}")
    print("=" * 50)

    if args.popular_cities:
        cities = fetch_popular_cities()
        teachers = []
        for city_info in cities:
            city_name = city_info["name"]
            city_base_url = city_info["base_url"]
            print(f"\n[开始] 城市: {city_name} ({city_base_url})")
            city_teachers = fetch_top_teachers(city_name, city_base_url, limit=20, sleep=args.sleep)
            teachers.extend(city_teachers)
        print(f"\n共爬取 {len(teachers)} 条教员数据（{len(cities)} 个城市）")
    else:
        teachers = fetch_all_teachers(args.city, args.max_pages, args.sleep)
        print(f"\n共爬取 {len(teachers)} 条教员数据")

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(teachers, f, ensure_ascii=False, indent=2)
        print(f"[保存] 已写入 {args.output}")

    if args.dry_run:
        print("[dry-run] 不写入数据库，退出")
        return

    setup_django(args.settings)
    User, TeacherProfile = import_models()

    created = 0
    skipped = 0
    for t in teachers:
        user = ensure_user(User, TeacherProfile, t)
        if user:
            created += 1
        else:
            skipped += 1

    print("\n" + "=" * 50)
    print(f"写入完成：新增 {created} 位老师，跳过 {skipped} 条")
    print("=" * 50)


if __name__ == "__main__":
    main()

"""
订单爬虫单元测试

运行方式：
    cd e:/workspace/python-prj/jiajiao/tools/scraper
    python -m unittest test_order_scraper
"""
import sys
import unittest
from unittest import mock

# 避免导入时触发 django.setup()，只需确保 backend 目录在路径中即可
sys.path.insert(0, "../../backend")

from order_scraper import parse_salary, parse_order, fetch_popular_cities, fetch_order_list


class TestParseSalary(unittest.TestCase):
    def test_salary_field_only(self):
        self.assertEqual(parse_salary("", "150.00"), (150, 150))

    def test_range_with_yuan(self):
        details = "每周2次课，每次2小时，110~120元每小时。"
        self.assertEqual(parse_salary(details, "120.00"), (110, 120))

    def test_range_without_yuan(self):
        details = "暑假集中补习每天2小时，开学后每周末一次2小时，200-250一小时"
        self.assertEqual(parse_salary(details, "250.00"), (200, 250))

    def test_ignore_duration_range(self):
        """授课时长如 1~2小时 不应被识别为薪资范围。"""
        details = "线下每周1次课2小时➕线上多次每次1~2小时，150~200元每小时。"
        self.assertEqual(parse_salary(details, "200.00"), (150, 200))

    def test_ignore_decimal_duration(self):
        """1.5～2小时 不应把 5~2 误判为薪资。"""
        details = "每次1.5～2小时，110~120元每小时。"
        self.assertEqual(parse_salary(details, "120.00"), (110, 120))

    def test_no_salary_info(self):
        self.assertEqual(parse_salary("暂无薪资说明", ""), (None, None))


class TestParseOrder(unittest.TestCase):
    def test_normal_parse(self):
        item = {
            "id": "12345",
            "user_name": "张同学",
            "cityname": "北京市",
            "type_name": "高中",
            "type2_name": "数学",
            "details": "找高中数学家教，200-250一小时",
            "salary": "250.00",
            "address": "海淀区",
        }
        result = parse_order(item)
        self.assertEqual(result["title"], "北京市张同学找高中数学家教")
        self.assertEqual(result["city"], "北京市")
        self.assertEqual(result["budget_min"], 200)
        self.assertEqual(result["budget_max"], 250)

    def test_fallback_city(self):
        """当接口未返回 cityname 时应回退到传入的城市名。"""
        item = {
            "id": "12345",
            "user_name": "李家长",
            "cityname": "",
            "type_name": "小学",
            "type2_name": "语文",
            "details": "",
            "salary": "",
            "address": "",
        }
        result = parse_order(item, city_name="上海市")
        self.assertEqual(result["city"], "上海市")
        self.assertEqual(result["title"], "上海市李家长找小学语文家教")

    def test_missing_id(self):
        self.assertIsNone(parse_order({}))


class TestFetchPopularCities(unittest.TestCase):
    @mock.patch("order_scraper.requests.get")
    def test_parse_utf8_city_names(self, mock_get):
        """验证页面按 UTF-8 解码，城市名不会出现乱码。"""
        mock_resp = mock.Mock()
        mock_resp.headers = {"Content-Type": "text/html"}
        mock_resp.apparent_encoding = "utf-8"
        mock_resp.text = (
            '<a href="http://beijing.jjunionedu.com/">北京</a>'
            '<a href="http://shanghai.jjunionedu.com/">上海</a>'
            '<a href="http://beijing.jjunionedu.com/">北京</a>'  # 去重
        )
        mock_resp.raise_for_status = mock.Mock()
        mock_get.return_value = mock_resp

        cities = fetch_popular_cities()
        names = [c["name"] for c in cities]
        self.assertEqual(names, ["北京市", "上海市"])


class TestFetchOrderList(unittest.TestCase):
    @mock.patch("order_scraper.requests.post")
    def test_extract_tz_list(self, mock_post):
        mock_resp = mock.Mock()
        mock_resp.json.return_value = [
            {"tz": {"id": "1", "cityname": "北京市"}},
            {"tz": {"id": "2", "cityname": "北京市"}},
            {"other": "无 tz 字段"},
        ]
        mock_resp.raise_for_status = mock.Mock()
        mock_post.return_value = mock_resp

        items = fetch_order_list("北京市", page=1, page_size=20)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["id"], "1")


if __name__ == "__main__":
    unittest.main()

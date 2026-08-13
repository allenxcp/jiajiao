# 笔尖家教教员库爬虫

**注意：本工具独立于主项目，仅用于本地开发/测试时导入示例老师数据，生产环境不需要。**

## 功能

从 `https://www.willhumanedu.com/teacher_library.html` 爬取教员信息，解析后写入 `jiajiao` 项目的老师数据库（`User` + `TeacherProfile`）。

## 目录结构

```
tools/scraper/
├── scraper.py          # 主脚本
├── requirements.txt    # 依赖
├── README.md           # 说明
├── test_api.py         # API 测试（可删除）
├── test_detail.py      # 详情测试（可删除）
└── inspect_html.py     # HTML 结构检查（可删除）
```

## 安装依赖

在 `tools/scraper` 目录下执行：

```bash
pip install -r requirements.txt
```

或直接使用项目后端环境（已包含 Django、DRF、requests）：

```bash
cd e:/workspace/python-prj/jiajiao/backend
pip install -r requirements.txt
```

## 使用方法

### 1. 只爬取，不写入（dry-run）

```bash
cd e:/workspace/python-prj/jiajiao/tools/scraper
python scraper.py --dry-run
```

### 2. 写入本地开发数据库

```bash
cd e:/workspace/python-prj/jiajiao/tools/scraper
python scraper.py
```

默认使用 `backend/config/settings/development.py`，数据库为 `backend/db.sqlite3`。

### 3. 指定页数（避免一次性爬取过多）

```bash
python scraper.py --max-pages 5
```

### 4. 指定城市或生产环境配置

```bash
python scraper.py --city 北京市 --settings config.settings.production
```

### 5. 爬取热门城市前 20 名老师

从 `https://www.willhumanedu.com/choose_city.html` 的热门城市列表中，获取每个城市前 20 名老师并写入数据库：

```bash
python scraper.py --popular-cities
```

只爬取不写入：

```bash
python scraper.py --popular-cities --dry-run --output popular_cities.json
```

## 订单爬虫

 additionally 提供 `order_scraper.py`，用于爬取热门城市的家教订单并写入 `TutorDemand`。

```bash
cd e:/workspace/python-prj/jiajiao/tools/scraper

# 爬取所有热门城市，每个城市前 20 个订单（实际数量不足 20 时取全部）
python order_scraper.py

# dry-run 保存到 JSON
python order_scraper.py --dry-run --output orders.json

# 只爬北京
python order_scraper.py --city 北京市

# 运行单元测试
python -m unittest test_order_scraper
```

## 字段映射

### 老师（`scraper.py`）

| 源站点字段            | 本地模型字段                    |
|-----------------------|---------------------------------|
| `store_name`          | `User.username`（去 `_编号` 后缀） |
| `id`                  | 生成唯一手机号                  |
| `logo`                | `User.avatar`                   |
| `announcement`        | `TeacherProfile.graduate_school` / `major` |
| `address`             | `TeacherProfile.city` / `address` |
| `type_sub_name`       | `TeacherProfile.subjects`       |
| `type2_sub_name`      | `TeacherProfile.grade_levels`   |
| `details`             | `TeacherProfile.introduction` / `teaching_cases` |
| `salary`              | `TeacherProfile.price_max`      |

所有导入的老师默认：

- `role = 'teacher'`
- `status = 'active'`
- `audit_status = 'approved'`

### 订单（`order_scraper.py`）

| 源站点字段            | 本地模型字段                                 | 说明                                              |
|-----------------------|----------------------------------------------|---------------------------------------------------|
| `type2_name`          | `TutorDemand.subject`                        | 科目，如数学、英语                                |
| `type_name`           | `TutorDemand.grade_level`                    | 年级，如小学、初中、高中、大学                    |
| `cityname`            | 生成 `TutorDemand.title`                     | 标题格式：`{城市}{联系人}找{年级}{科目}家教`     |
| `details`             | `TutorDemand.description`                    | 需求详情                                          |
| `salary` + `details`  | `TutorDemand.budget_min` / `budget_max`      | 优先从详情中匹配 `X~Y元每小时` 范围              |
| `user_name`           | `User.username`（`role='student'`）          | 生成学生占位用户                                  |
| `id`                  | 生成唯一手机号                                | 避免与已有用户冲突                                |

## 去重策略

脚本按生成的 `username` / `phone` 或订单标题去重，若已存在则跳过。

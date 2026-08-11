"""AI 知识库初始数据"""

KNOWLEDGE_BASE_INIT = [
    {
        'keywords': ['注册', '账号', ' sign up', '创建账号'],
        'question': '如何注册账号？',
        'answer': '您可以通过手机号验证码快速注册账号。点击登录页面的"注册"按钮，输入手机号并获取验证码即可完成注册。',
        'quick_replies': [
            {'label': '我的课程', 'action': '/appointments', 'icon': '📚'},
            {'label': '转人工客服', 'action': 'transfer', 'icon': '👤'},
        ],
        'category': 'account',
        'sort_order': 1,
    },
    {
        'keywords': ['成为教师', '教师入驻', '申请教师', '老师申请'],
        'question': '如何成为教师？',
        'answer': '成为教师非常简单：1) 注册账号并登录；2) 点击"个人中心"→"教师入驻"；3) 填写教师资料（姓名、科目、教学经验等）；4) 上传身份证和相关证件；5) 提交申请等待审核。审核通常在1-3个工作日内完成。',
        'quick_replies': [
            {'label': '申请入驻', 'action': '/teachers/apply', 'icon': '📝'},
            {'label': '转人工客服', 'action': 'transfer', 'icon': '👤'},
        ],
        'category': 'teacher',
        'sort_order': 2,
    },
    {
        'keywords': ['发布需求', '找老师', '需求广场', '辅导需求'],
        'question': '如何发布需求？',
        'answer': '发布需求步骤：1) 点击首页"发布需求"按钮；2) 选择科目和年级；3) 填写辅导需求描述和预算；4) 设置上课时间和地点；5) 提交后等待教师响应。您可以在"我的需求"中查看教师响应情况。',
        'quick_replies': [
            {'label': '发布需求', 'action': '/demands/create', 'icon': '📢'},
            {'label': '找老师', 'action': '/teachers', 'icon': '🔍'},
        ],
        'category': 'demand',
        'sort_order': 3,
    },
    {
        'keywords': ['审核', '审核多久', '审核时间', '审核时长'],
        'question': '审核需要多长时间？',
        'answer': '教师资料审核通常在1-3个工作日内完成。需求审核一般在提交后1小时内完成。审核结果会通过系统消息通知您，您也可以在"我的资料"或"我的需求"中查看审核状态。',
        'quick_replies': [
            {'label': '我的资料', 'action': '/profile', 'icon': '👤'},
            {'label': '转人工客服', 'action': 'transfer', 'icon': '💬'},
        ],
        'category': 'review',
        'sort_order': 4,
    },
    {
        'keywords': ['费用', '价格', '收费标准', '多少钱', '课时费'],
        'question': '课程费用是多少？',
        'answer': '课程费用由教师自主定价，根据科目、年级、教师经验等因素有所不同。一般价格范围在50-500元/小时。您可以在教师详情页查看具体价格，也可以在发布需求时设定预算范围，让匹配的教师主动联系您。',
        'quick_replies': [
            {'label': '找老师', 'action': '/teachers', 'icon': '🔍'},
            {'label': '发布需求', 'action': '/demands/create', 'icon': '📢'},
        ],
        'category': 'pricing',
        'sort_order': 5,
    },
]

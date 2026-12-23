# mall-api-test：真实开源商城的接口自动化 + 数据库断言测试框架

[![CI](https://github.com/FourVisions/mall-api-test/actions/workflows/ci.yml/badge.svg)](https://github.com/FourVisions/mall-api-test/actions/workflows/ci.yml)

基于 `pytest + requests + pymysql`，对本地部署的开源商城系统 **litemall** 做接口自动化测试，
并通过查数据库验证“下单 → 订单落库 / 库存扣减 / 优惠券核销 / 金额一致 / 取消订单恢复”的数据一致性。

- 被测系统：[linlinjava/litemall](https://github.com/linlinjava/litemall)（Spring Boot 2.1.5 + MyBatis + MySQL，自带 Swagger）
- 持续集成：**GitHub Actions**，每次 push 自动在云端起 MySQL + 打包启动 litemall + 跑全部用例
- 接口用例：**170 条**，覆盖 **43 / 243** 个接口（认证、商品、目录、地址、购物车、优惠券、订单）
- 数据库断言：下单、取消订单、运费规则、优惠券门槛共 26 条用例同时断言接口返回和 MySQL 表数据
- 真实发现：**10 条**探索性发现/待确认问题，见 [docs/缺陷记录.md](docs/缺陷记录.md)
- 测试报告：pytest-html（`report.html`）+ Allure（`allure-results/` → `allure-report/`）
- 运行环境：Windows 11 + JDK 8（被测系统）+ JDK 17（Allure）+ MySQL 8.0 + Python 3.12（无 Docker、无 Redis）

## 目录结构

```
mall_api_test/
├── config/                 # 配置层：从 .env 读取被测地址、账号、数据库连接
│   └── config.py
├── api/                    # 接口层：只发请求、返回响应，不做断言
│   ├── base_api.py         #   BaseApi：URL 拼接、超时、带 token 请求头、日志
│   ├── admin_auth_api.py   #   后台登录/信息/退出/验证码
│   ├── wx_auth_api.py      #   小程序端登录/信息/资料/退出
│   ├── wx_goods_api.py     #   小程序端商品
│   ├── wx_catalog_api.py   #   小程序端首页目录
│   ├── wx_address_api.py   #   收货地址
│   ├── wx_cart_api.py      #   购物车
│   ├── wx_coupon_api.py    #   优惠券
│   ├── wx_order_api.py     #   订单
│   └── admin_*_api.py      #   后台商品/分类/优惠券/用户查询
├── testcases/              # 用例层：调接口 + 断言（接口层 + 数据库）
│   ├── test_admin_auth.py               (28)  后台认证：正常/异常/边界/会话
│   ├── test_wx_auth.py                  (24)  小程序认证：正常/异常/边界/会话
│   ├── test_wx_goods.py                 (28)  商品列表/搜索/筛选/分页/详情/推荐/分类
│   ├── test_wx_catalog.py               (10)  首页目录
│   ├── test_admin_goods.py              (21)  后台商品/分类/优惠券/用户
│   ├── test_wx_cart_coupon_address.py   (33)  地址/优惠券/购物车（含数据库落库断言）
│   └── test_wx_order_db.py              (26)  下单/取消订单（接口 + 数据库断言 + 清理）
├── utils/                  # 工具层
│   ├── db.py               #   pymysql 封装（query_one / query_all / execute，%s 参数化）
│   └── cleanup.py          #   测试数据清理：先取消未支付订单恢复库存/券，再删测试数据
├── data/                   # 测试数据目录（当前测试数据以常量/种子数据为主）
├── scripts/
│   ├── gen_api_list.py     #   从 Swagger 生成 docs/接口清单.md
│   └── smoke_api.py        #   冒烟脚本：手动检查登录接口连通
├── docs/
│   ├── 第一天-环境与选型.md  # 环境实测、选型理由、部署踩坑记录
│   ├── 接口清单.md           # 从 Swagger 提取的 243 个接口及覆盖情况
│   ├── 缺陷记录.md           # 10 条真实测试发现
│   ├── 面试讲解.md           # 每个里程碑的 60 秒讲法
│   └── 进度.md               # 每日进度
├── conftest.py             # fixture：登录 token、各接口对象、数据库连接
├── pytest.ini              # 默认生成 report.html
├── requirements.txt
├── .env.example            # 配置模板（真实 .env 不入库）
└── .gitignore
```

## 分层架构

```
            ┌────────────────────────────────────────────────┐
            │                   testcases/                   │
            │   用例层：调接口 → 断言响应 → 查数据库断言      │
            └───────────────┬────────────────┬───────────────┘
                            │ 调用           │ 调用
            ┌───────────────▼──────┐  ┌──────▼──────────────┐
            │        api/          │  │      utils/         │
            │ 接口层：只发请求      │  │ db.py: pymysql 查询  │
            │ BaseApi 统一处理     │  │ cleanup.py: 清理数据 │
            │ URL/超时/token 头    │  └──────┬──────────────┘
            └───────────────┬──────┘         │
                            │ 读配置         │ 读配置
            ┌───────────────▼────────────────▼───────────────┐
            │                  config/                       │
            │   config.py 从项目根目录 .env 读取所有配置      │
            └────────────────────────────────────────────────┘
                            │ HTTP                    │ SQL(3306)
                     ┌──────▼──────┐          ┌──────▼──────┐
                     │  litemall   │◄────────►│   MySQL 8   │
                     │  :8080      │  MyBatis │  litemall   │
                     │  admin + wx │          │  34 张表    │
                     └─────────────┘          └─────────────┘
```

分层的好处：接口路径或请求头变了只改 `api/` 层，用例不用动；数据库连接和清理只在 `utils/` 一处；
密码、账号、地址都在 `.env`（已加入 `.gitignore`），代码和仓库里不出现明文密码。

## 如何运行

### 1. 部署被测系统 litemall（只需一次）

1. **数据库**：MySQL 8 启动后，依次导入 `litemall-db/sql/` 下的 `litemall_schema.sql`、`litemall_table.sql`、`litemall_data.sql`（34 张表、239 条商品）；
2. **JDK 8**：litemall（Spring Boot 2.1.5）需要 JDK 8；
3. **编译**：在 litemall 源码根目录执行 `mvn clean package -DskipTests`；
4. **启动**：

   ```powershell
   & "<JDK8路径>\bin\java.exe" "-Dfile.encoding=UTF-8" -jar litemall-all\target\litemall-all-0.1.0-exec.jar
   ```

5. 打开 `http://localhost:8080/doc.html` 确认 Swagger 可访问（admin 和 wx 两组）。

### 2. 运行本测试项目

```powershell
cd mall_api_test
# 1) 复制配置模板并填入本地值（数据库账号用 schema.sql 创建的 litemall 账号）
copy .env.example .env
# 2) 安装依赖
pip install -r requirements.txt
# 3) 跑全部用例（自动生成 report.html）
python -m pytest
# 4) 生成并打开 Allure 报告
python -m pytest --alluredir=allure-results --clean-alluredir
allure generate allure-results -o allure-report --clean
allure open allure-report
```

也可以只跑某个模块，例如 `python -m pytest testcases/test_wx_order_db.py`。

### 3. `.env` 配置项

| 变量 | 说明 |
|---|---|
| `BASE_URL` | 被测系统地址，默认 `http://localhost:8080` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | 后台管理员测试账号（litemall 种子账号 `admin123 / admin123`） |
| `WX_USERNAME` / `WX_PASSWORD` | 小程序端测试账号（种子账号 `user123 / user123`） |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | MySQL 连接信息（用 litemall 业务账号，不用 root） |

## 用例设计

| 维度 | 做法 | 例子 |
|---|---|---|
| 正常场景 | 正确入参的完整业务流 | 登录成功返回 token、下单成功 |
| 异常入参 | 缺字段、空字符串、null、非法 JSON、非数字、超长输入、SQL 注入字符串、错误 HTTP 方法 | 登录 `{}` → 401；商品 id=abc → 402 |
| 边界值 | 0/负数、库存上限、优惠券门槛、分页越界 | 加购 101 件（库存 100）→ 711；4.9 元商品不满 88 元收 8 元运费 |
| 权限/会话 | 不带 token、伪造 token、跨端 token、登出后复用 | wx token 调后台接口 → 501；后台登出后 token 失效 |
| 数据库断言 | 调接口前后查表对比 | 下单后订单 +1、库存 -1、券 status 0→1、金额 889 |
| 测试数据清理 | 每条用例前后清理测试账号数据 | 跑完 `litemall_order` 等表为 0、库存回到 100 |

### 核心数据库断言：下单 + 用券

前置：user123 有收货地址、已领“满 99 减 10”券、购物车有 1 件 899 元的商品。
调用 `POST /wx/order/submit` 后断言：

| 表 | 断言 | 期望 |
|---|---|---|
| `litemall_order` | 新增 1 条，状态、收货信息、备注 | `order_status=101`（未付款），`consignee=autotest收货人` |
| `litemall_order_goods` | 新增 1 条明细 | 商品 1006002、货品 7、数量 1、单价 899.00 |
| `litemall_goods_product` | 货品库存 | 100 → 99 |
| `litemall_coupon_user` | 优惠券核销 | `status` 0 → 1，写入 `used_time` 和 `order_id` |
| `litemall_order` 金额 | 金额一致 | `899 + 0 - 10 == 889 == order_price == actual_price`，且明细汇总等于商品金额 |
| `litemall_cart` | 购物车清空 | 对应行 `deleted=1`，接口购物车为空 |

取消订单后同样断言：`order_status` 101→102、库存恢复 100、优惠券 `status` 退回 0。

### 测试数据清理

`utils/cleanup.py` 在每个订单/购物车类用例前后执行：

1. 先通过 **取消订单接口** 取消未支付订单 —— 让业务代码自己把库存加回去、优惠券退回来；
2. 再物理删除测试账号产生的 `order_goods / order / coupon_user / cart / address` 行。

清理后实测：订单、订单商品、优惠券、购物车、地址均为 0，货品库存回到 100，用例可反复运行。

## 测试结果

```
170 passed in ~3s
```

- pytest-html 报告：`report.html`（每次运行自动生成，已被 `.gitignore` 忽略）
- Allure 报告：`allure-results/` → `allure-report/`（同上不入库）

## 持续集成（GitHub Actions）

配置文件 `.github/workflows/ci.yml`：每次 push 到 `main` 自动在 `ubuntu-latest` 上执行：

1. 启动 MySQL 8 服务容器，克隆 litemall 源码，安装 JDK 8；
2. 缓存 `~/.m2` 后用 Maven 打包 litemall；
3. 导入 3 个 SQL 文件（建库、34 张表、种子数据）；
4. 后台启动 litemall 并轮询 8080 直到就绪；
5. 安装 Python 依赖、生成 CI 环境的 `.env`（只含公开测试账号）；
6. 运行 `python -m pytest --alluredir=allure-results`；
7. 无论成功失败都上传 `report.html`、`allure-results/`、`litemall.log` 作为 Artifact。

> CI 第一次运行在英文环境失败了 4 条：用例断言了中文校验提示“不能为null”，而 CI 英文 JVM 返回的是
> “must not be null”。把断言改为“`errno=402` + 包含 `null` 关键词”后全部通过，并加上 CI 徽章。
> 这个过程本身也说明：断言不要依赖本地语言/时区等环境相关文案。

## 真实测试发现

完整复现步骤和源码分析见 [docs/缺陷记录.md](docs/缺陷记录.md)，摘要：

| # | 现象 | 严重度判断 |
|---|---|---|
| 1 | 用 GET 访问仅支持 POST 的登录接口，返回 HTTP 200 + `errno=502 系统内部错误` 而非 405 | 待确认 |
| 2 | 后台登录态可由 `JSESSIONID` Cookie 维持，不带 `X-Litemall-Admin-Token` 头也能访问受保护接口 | 探索性发现 |
| 3 | 登录传 `{"username":null,"password":null}` 返回 605 而非 401（null 被当成字符串"null"） | 探索性发现 |
| 4 | 小程序端退出登录后 JWT 仍然有效（无状态未做失效） | 待确认 |
| 5 | 空字符串账号密码：后台返回 401，小程序端返回 700，两端不一致 | 探索性发现 |
| 6 | 后台 `GET /admin/user/detail` 返回用户 bcrypt 密码哈希 | 待确认 |
| 7 | 查询不存在的商品/分类返回 `errno=502 系统内部错误`（源码未判空导致空指针） | 待确认 |
| 8 | 分页边界：`limit=-1` 返回空列表不报错；`limit=1000` 一次性返回全部 238 条 | 探索性记录 |
| 9 | 取消订单后优惠券 `used_time`、`order_id` 未清空 | 待确认 |
| 10 | `POST /wx/cart/add` 缺 `number` 参数返回 502（源码判空前先空指针），`number=0` 却是 401 | 待确认 |

> 只记录本地真实测出的现象，不编造；标“待确认”的表示还需与产品/开发确认预期行为。

## 接口覆盖情况

详见 [docs/接口清单.md](docs/接口清单.md)（从 Swagger 自动生成）：

| 分组 | 接口总数 | 已覆盖 |
|---|---|---|
| admin | 158 | 11 |
| wx | 85 | 32 |
| 合计 | 243 | 43（17.7%） |

重点覆盖认证模块和用户侧交易链路（商品浏览、购物车、领券、下单、取消），后台管理类 CRUD
（轮播图、品牌、专题、角色权限、上传、团购等）未覆盖。

## 已知不足与改进方向

- **接口覆盖率有限**：17.7%，未覆盖后台商品/订单/优惠券的增删改接口、订单发货/退款、团购等；
- **只覆盖单账号单用户**：缺少用户隔离、越权访问（A 用户操作 B 用户订单）类用例；
- **CI 中未生成 Allure HTML 报告**：CI 只上传 `report.html` 与 `allure-results/` 原始结果，Allure HTML 需在本地 `allure generate` 生成；
- **用例依赖种子数据**：断言里用到种子商品 id（1006002）、优惠券（id=2）等，重新导库后需保持一致；
- **没有测性能和并发**：库存超卖、并发下单等需要压测工具（JMeter/Locust）验证；
- **前端未部署**：只测接口层，未做 UI 自动化。

## 声明

- 被测系统 litemall 源码不在本仓库内，从其 GitHub 仓库单独克隆到本地运行；
- 所有测试只针对 `localhost` 本地部署的系统，不对公网系统做任何测试。

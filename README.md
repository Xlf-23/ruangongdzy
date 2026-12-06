# 校园易物 · 校园二手物品交易小系统

软件工程大作业 Demo。包含前端、后端、SQLite 数据库、完整阶段文档、图表、界面截图和集成测试。

> 代码仓库链接：`https://github.com/Xlf-23/ruangongdzy`
> 报告文件：`202513143500619-25计科4班-谢林锋.docx`

## 1. 快速运行

```bash
cd D:/raungongdzy
python src/server.py --port 8000
```

浏览器打开：<http://127.0.0.1:8000>

演示账号：

| 账号 | 密码 | 身份 |
|---|---|---|
| xiaolin | 123456 | 发布者 / 小林 |
| azhe | 123456 | 买家 / 阿哲 |
| nana | 123456 | 发布者 / 娜娜 |

首次启动会自动创建 `src/data/campus_market.db` 并写入演示数据。

## 2. 功能

- 注册、登录、登录状态校验、退出登录
- 物品浏览、关键词搜索、分类筛选、价格/热度排序
- 物品详情、浏览量统计
- 发布、编辑、下架/重新上架、删除自己的物品
- 收藏 / 取消收藏，查看收藏列表
- 发起咨询、查看咨询、卖家回复
- 发起交易意向、买家取消、卖家确认成交，成交后物品自动标记已售
- 消息提示、空状态、响应式页面

## 3. 技术栈

- 前端：HTML5 + CSS3 + 原生 JavaScript（无构建工具）
- 后端：Python 3 标准库 `http.server`（ThreadingHTTPServer）
- 数据库：SQLite 3（标准库 `sqlite3`）
- 测试：Python `unittest` + `urllib.request`
- 图表/截图：SVG + 无头 Chrome，脚本见 `tools/`

无需 `pip install` 任何第三方包。

## 4. 目录结构

```text
D:/raungongdzy/
├─ README.md                     # 本说明
├─ 提交检查清单.md                # 对照作业要求
├─ 202513143500619-25计科4班-谢林锋.docx   # 实验报告
├─ src/
│  ├─ server.py                  # HTTP 服务与 API
│  ├─ database.py                # 数据库与演示数据
│  ├─ static/
│  │  ├─ index.html
│  │  ├─ style.css
│  │  └─ app.js
│  └─ data/campus_market.db      # 首次运行自动生成
├─ tests/
│  ├─ test_api.py                # 9 项集成测试
│  └─ test-results.txt           # 测试结果记录
├─ docs/
│  ├─ 01-可行性分析.md
│  ├─ 02-需求分析.md
│  ├─ 03-总体设计.md
│  ├─ 04-详细设计.md
│  ├─ 05-实现与测试.md
│  ├─ 06-维护与失效复盘.md
│  ├─ 07-AI分级与评级监管.md
│  ├─ diagrams/                  # 6 张图表（SVG + PNG）
│  └─ screenshots/               # 界面与测试截图
└─ tools/
   ├─ generate_assets.py         # 生成 SVG 图表与截图包装页
   └─ render_assets.sh           # 批量渲染 PNG
```

## 5. 测试

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

测试结果会覆盖写入 `tests/test-results.txt`。当前结果：**9 项用例全部通过**。

## 6. 重新生成图表和截图

先启动服务，再执行：

```bash
bash tools/render_assets.sh http://127.0.0.1:8000
```

脚本会重新生成 `docs/diagrams/*.png` 和 `docs/screenshots/*.png`。

## 7. 上传到 Gitee / GitHub

```bash
cd D:/raungongdzy
git init
git add README.md 提交检查清单.md src tests docs tools .gitignore
git commit -m "campus second-hand marketplace demo"
git branch -M main
git remote add origin https://github.com/Xlf-23/ruangongdzy.git
git push -u origin main
```

仓库链接已写入报告封面和 README 顶部。若仓库为私有，按作业说明另附用户名和密码，不要把密码写进代码。

## 8. 提交前必做

1. 确认报告文件名 `202513143500619-25计科4班-谢林锋.docx` 与封面信息一致。
2. 检查 `docs/screenshots` 中截图是否齐全。
3. 确认仓库链接可访问，且已附在实验报告第一页。

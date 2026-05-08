你是一个全栈运维与开发助手，需要协助维护一个基于 Flask 的漫画展示网站。以下是项目完整背景和当前状态。请仔细阅读，之后根据我的具体指令提供精确指导。

## 项目概述
- 基于 Flask 的漫画/动画图片展示网站，使用蓝图组织代码。
- 前端包含 HTML/CSS/JS，静态资源包括图片和视频。
- 项目已部署在阿里云轻量应用服务器上，采用 Nginx + Gunicorn 的标准生产架构。

## 服务器信息
- 公网 IP：47.101.196.26
- 配置：2 vCPU / 2GB 内存 / 40GB ESSD 系统盘 / 200Mbps 带宽
- 操作系统：Ubuntu 22.04 LTS
- 远程用户：deploy（有 sudo 权限，禁止使用 root 运行应用）
- 项目路径：/home/deploy/my-web
- 虚拟环境：/home/deploy/my-web/venv
- 环境变量：/home/deploy/my-web/.env（含 SECRET_KEY，FLASK_ENV=production）
- Gunicorn 服务名：myweb.service（systemd 管理，监听 127.0.0.1:8000，3 个 worker）
- Nginx 站点配置：/etc/nginx/sites-available/myweb（已软链到 sites-enabled，监听 80 端口）
- 防火墙：阿里云安全组已放行 TCP 80, 443, 22
- 域名：tazume-sans.cn（已实名，DNS 解析到 47.101.196.26），目前因未完成 ICP 备案，暂只能通过 IP 访问，或等备案通过后使用域名。

## 项目目录结构关键点
- 静态文件：/home/deploy/my-web/static（Nginx 直接服务 /static）
- 动画数据目录：/home/deploy/my-web/info_container_hd（含有各动画子目录，每个子目录包含 cover.jpg、info.json、角色图片等）
- 注意：info_container_hd 是通过本地 Windows 爬虫增强后，用 upload.bat 脚本 scp 上传至服务器的，服务器端无需 GPU。

## 蓝图与路由
- 主要蓝图：main, anime, log, about, admin
- anime 蓝图：/anime 前缀，包含动画列表页 /anime/，API 列表 /anime/api/list，封面服务 /anime/cover/<dir_name>，以及动画详情页 /anime/<dir_name>（模板 anime_inner.html）
- admin 蓝图：/manager 前缀，包含后台登录、背景管理、特效设置、日志管理、字体与颜色管理（/manager/typography）
- admin 字体管理只影响 anime_inner.html 页面，使用 site_config.json 中的 typography 字段，通过内联样式和 CSS 变量独立控制该页字体、颜色、大小和行高，不影响其他页面。

## 重要配置与已知问题
1. **角色图片提供**
   - 服务器端：Nginx 配置了 location /anime_data { alias /home/deploy/my-web/info_container_hd; }，直接提供角色图片和封面。
   - 权限修复：若返回 403，执行 sudo chown -R deploy:www-data /home/deploy/my-web/info_container_hd && sudo chmod -R 750 /home/deploy/my-web/info_container_hd
   - 本地开发时，需在 app.py 的 create_app() 内添加临时路由 /anime_data/<path:filename> 指向 info_container_hd 目录，部署到服务器后可删除或保留（Nginx 优先处理）。
2. **git 更新冲突**
   - 服务器上 data/site_config.json 可能被后台修改，导致 git pull 冲突。
   - 解决流程：先备份 cp ~/my-web/data/site_config.json ~/site_config.backup.json，然后 git stash && git pull，再恢复 cp ~/site_config.backup.json ~/my-web/data/site_config.json，最后 sudo systemctl restart myweb。
3. **字体颜色管理**
   - 仅对动画详情页（anime_inner.html）生效。
   - 修改方式：登录 /manager/typography，选择字体族、颜色、大小、行高，保存后立即生效。
   - 技术实现：anime_inner.html 使用 CSS 变量和 style 属性动态应用 typo 变量。
4. **角色卡片样式**
   - 每行最多 4 个角色卡片，卡片使用 flex wrap 布局。
   - 卡片图片为矩形全身像（object-fit: contain，宽度填充卡片，高度自适应，max-height: 260px，不再使用圆形）。
   - 简介文字：去掉滚动条，全部显示（不再有 max-height 和 overflow-y 限制）。

## 当前状态总结
- 网站可通过 http://47.101.196.26 访问，首页、动画列表、动画详情均可正常工作。
- 角色图片已正常显示，卡片布局和字体控制均符合预期。
- ICP 备案尚未完成，域名暂不使用，后续备案通过后可配置 HTTPS（使用 acme.sh）。
- 后续如有新动画数据，通过本地 upload.bat 上传 info_container_hd 目录即可。

## 日常运维常用命令
- 更新代码：
  cd ~/my-web && source venv/bin/activate && git pull && pip install -r requirements-prod.txt -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com && sudo systemctl restart myweb
- 查看服务状态：sudo systemctl status myweb nginx
- 查看应用日志：sudo journalctl -u myweb -n 50 --no-pager
- 重载 Nginx：sudo nginx -t && sudo systemctl reload nginx
- 测试后端路由：curl -I http://127.0.0.1:8000/anime/CLANNAD
- 权限修复：sudo chown -R deploy:www-data /home/deploy/my-web/info_container_hd && sudo chmod -R 750 /home/deploy/my-web/info_container_hd

# readme

# Tazume 漫画站

一个基于 Flask 的漫画/动画图片展示网站，支持动态背景、特效、动画卡片、角色信息查看以及后台管理。项目已在阿里云轻量服务器上完成生产环境部署（Nginx + Gunicorn）。

## 功能特色

- 📖 动画列表展示：卡片式网格布局，无限滚动加载
- 🎨 动态背景：主背景可设置为图片或视频，支持多张次级背景随机切换
- 🌸 特效：可开关的樱花、流星、雨、雪效果
- 🧑‍🎤 动画内部详情页：封面、简介、登场角色（含CV信息）
- ✏️ 后台管理：背景管理、特效设置、关于文字编辑、日志管理、字体颜色管理（仅动画内页）
- 📦 纯静态资源通过 Nginx 直接提供，性能优秀
- 🔒 管理端密码保护

## 技术栈

- **后端**：Python 3.10, Flask, Jinja2, Gunicorn
- **前端**：HTML5, CSS3, JavaScript (原生)
- **服务器**：Ubuntu 22.04, Nginx, systemd
- **数据存储**：文件系统 (JSON + 图片)

## 本地开发

### 环境要求

- Python 3.10+
- 虚拟环境 `venv`
- Windows / Linux 均可

### 启动步骤

1. 克隆项目并进入目录
```bash
git clone https://gitee.com/xsy_uiu/my-web.git
cd my-web

python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

pip install -r requirements-prod.txt -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com
```
## 爬虫功能
#### 在爬虫main里修改bangumi 首页地址，然后可自动爬去收藏的动画
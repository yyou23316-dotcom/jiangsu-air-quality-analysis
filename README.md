# 基于大数据的江苏省空气质量分析与预测系统

## 项目简介

本项目是一个基于 Django 的空气质量分析与预测系统，围绕江苏省多个城市的空气质量数据进行查询、统计分析、可视化展示和 AQI 预测。

系统整合历史空气质量数据，支持按城市、年份、月份和日期维度查看 AQI 及污染物变化情况，并结合机器学习模型完成空气质量预测，适合作为数据分析、Web 开发和机器学习综合实践项目展示。

## 技术栈

- 后端：Python、Django
- 数据库：MySQL
- 数据分析：Pandas、NumPy
- 机器学习：Scikit-learn / Joblib 模型持久化
- 前端：HTML、CSS、JavaScript、ECharts
- 其他：Bootstrap、jQuery、Ajax

## 功能模块

- 用户注册、登录和退出
- 江苏省空气质量数据看板
- 城市 AQI 排名统计
- 城市污染物趋势分析
- 日期动态筛选
- AQI 等级识别与健康建议
- 空气质量预测
- 模型训练与模型文件加载

## 系统截图

![系统截图](docs/dashboard.png)

> 如果截图未显示，请确认 `docs/dashboard.png` 已提交到仓库。

## 项目结构

```text
jiangsu-air-quality-analysis
├─ aqi_analysis        # Django 项目配置
├─ home                # 业务应用：登录、看板、预测接口
├─ build_model         # 模型训练脚本与模型文件
├─ static              # 前端静态资源
├─ templates           # 页面模板
├─ config.py           # 数据库配置，支持环境变量
├─ manage.py
├─ predict.py
├─ requirements.txt
├─ README.md
└─ .gitignore
```

## 数据说明

项目使用江苏省城市空气质量历史数据，核心字段包括城市、日期、AQI、空气质量等级以及 PM2.5、PM10、SO2、NO2、CO、O3 等污染物指标。

## 预测功能说明

系统基于历史同期空气质量数据和机器学习模型进行 AQI 预测，返回预测 AQI、空气质量等级、健康建议以及参考年份数据。

模型文件位于：

```text
build_model/aqi_forecast_model.pkl
```

模型训练脚本位于：

```text
build_model/build.py
```

由于 GitHub 对单文件大小有限制，训练后的 `.pkl` 模型文件未直接提交到仓库。运行预测功能前，可以通过 `build_model/build.py` 在本地重新训练生成模型文件，或将模型文件放到 GitHub Releases / 网盘后在此处补充下载链接。

## 运行方式

### 1. 创建虚拟环境

```bat
python -m venv .venv
.venv\Scripts\activate
```

### 2. 安装依赖

```bat
pip install -r requirements.txt
```

### 3. 配置数据库

本项目默认使用 MySQL。可以在系统环境变量中配置数据库连接信息：

```bat
set AQI_DB_NAME=aqi_analysis
set AQI_DB_USER=root
set AQI_DB_PASSWORD=your_password
set AQI_DB_HOST=localhost
set AQI_DB_PORT=3306
```

也可以直接修改 `config.py` 中的默认值。

### 4. 初始化数据库

```bat
python manage.py makemigrations
python manage.py migrate
```

如需导入历史空气质量数据，请根据项目中的数据文件或导入脚本完成数据入库。

### 5. 启动项目

```bat
python manage.py runserver 127.0.0.1:8000
```

访问：

```text
http://127.0.0.1:8000/home/login/
```

## 项目亮点

- 使用 Django 完成空气质量分析系统的后端开发
- 使用 MySQL 存储空气质量历史数据和用户信息
- 使用 ECharts 实现 AQI 排名、污染物趋势等可视化图表
- 使用 Pandas 处理空气质量数据
- 使用机器学习模型实现 AQI 预测功能
- 完成登录认证、数据接口、模板页面和模型加载的完整联调

## 后续优化方向

- 增加数据导入管理后台
- 增加更多预测模型对比，如 XGBoost、LSTM
- 增加地图可视化展示江苏省各城市空气质量
- 增加接口文档和单元测试
- 增加 Docker 一键部署

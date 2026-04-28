from django.urls import path
from home import views

app_name = 'home'

urlpatterns = [
    # --- 基础页面路由 ---
    path('', views.user_login, name='home'),  # 根路径指向登录
    path('login/', views.user_login, name='login'),
    path('register/', views.register, name='register'),
    path('index/', views.index, name='index'),
    path('logout/', views.user_logout, name='logout'),

    # --- 数据查询接口 (用于首页图表和数据) ---
    path('get_air_quality/', views.get_air_quality, name='get_air_quality'),

    # 获取各城市平均AQI数据 (用于右侧柱状图)
    path('get_city_aqi_list/', views.get_city_aqi_list, name='get_city_aqi_list'),

    # 获取特定城市的污染物数据 (用于折线图)
    path('get_city_pollutants/', views.get_city_pollutants, name='get_city_pollutants'),

    # --- 新增：动态日期处理 (解决你月份/日期不全的问题) ---
    # 前端选择年/月后，通过此接口获取该月具体的天数列表
    path('get_days/', views.get_days, name='get_days'),

    # --- 预测相关路由 ---
    # 预测页面
    path('predict/', views.predict_page, name='predict_page'),
    # 预测API接口
    path('api/predict/', views.predict_api, name='predict_api'),
]
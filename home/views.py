from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from home.models import UserInfo, AirQuality
import json
from home.utils import util
from django.db.models import Avg
import datetime
import os

# ------------------------------------------------------
# 新增导入：用于 AI 预测
# ------------------------------------------------------
import joblib
import calendar
import pandas as pd

# ------------------------------------------------------
# 全局变量：AI 模型与编码器
# ------------------------------------------------------
# 修复路径：从 home/views.py 回退到项目根目录，再进入 build_model
BUILD_MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', 'build_model')
MODEL_PATH = os.path.join(BUILD_MODEL_DIR, 'aqi_forecast_model.pkl')

model_bundle = None


def load_ai_model():
    """延迟加载 AQI 预测模型"""
    global model_bundle
    try:
        if model_bundle is None:
            if not os.path.exists(MODEL_PATH):
                return f"预测模型文件未找到: {MODEL_PATH}"

            model_bundle = joblib.load(MODEL_PATH)
            required_keys = {'model', 'city_encoder', 'feature_columns', 'lag_days'}
            if not required_keys.issubset(model_bundle):
                return "预测模型文件结构不完整，请重新训练模型。"
        return None
    except Exception as e:
        return str(e)


def get_aqi_level_and_suggestion(aqi):
    """根据AQI计算等级和建议"""
    try:
        aqi = float(aqi)
    except:
        aqi = 0

    if aqi <= 50:
        level = "优"
        suggestion = "空气质量令人满意，基本无空气污染。各类人群可正常活动。"
        color = "success"
    elif aqi <= 100:
        level = "良"
        suggestion = "空气质量可接受，但某些污染物可能对极少数异常敏感人群健康有较弱影响。"
        color = "info"
    elif aqi <= 150:
        level = "轻度污染"
        suggestion = "易感人群症状有轻度加剧，健康人群出现刺激症状。建议减少户外时间。"
        color = "warning"
    elif aqi <= 200:
        level = "中度污染"
        suggestion = "进一步加剧易感人群症状，可能对健康人群的心脏、呼吸系统有影响。建议佩戴口罩。"
        color = "danger"
    elif aqi <= 300:
        level = "重度污染"
        suggestion = "心脏病和肺病患者症状显著加剧，运动耐受力降低，健康人群普遍出现症状。建议留在室内。"
        color = "critical"
    else:
        level = "严重污染"
        suggestion = "健康人群运动耐受力降低，有明显强烈症状，提前出现某些疾病。建议不要外出。"
        color = "critical"
    return level, suggestion, color


def get_prediction_target_year():
    return datetime.date.today().year


def get_recent_reference_years(city, max_years=3):
    years = list(
        AirQuality.objects
        .filter(city=city)
        .values_list('year', flat=True)
        .distinct()
        .order_by('-year')
    )
    return years[:max_years]


def get_reference_record_for_year(city, year, month, day):
    exact_record = (
        AirQuality.objects
        .filter(city=city, year=year, month=month, date__day=day)
        .order_by('date')
        .first()
    )
    if exact_record:
        return exact_record, 0

    candidates = list(
        AirQuality.objects
        .filter(city=city, year=year, month=month)
        .order_by('date')
    )
    if not candidates:
        return None, None

    best = min(candidates, key=lambda item: abs(item.date.day - day))
    return best, abs(best.date.day - day)


def forecast_city_parallel(city, month, day):
    reference_years = get_recent_reference_years(city)
    if len(reference_years) < 2:
        raise ValueError(f"{city} 的历史年份不足，暂时无法进行同期预测。")

    references = []
    weighted_sum = 0.0
    total_weight = 0.0

    ordered_years = sorted(reference_years)
    for index, year in enumerate(ordered_years, start=1):
        record, day_gap = get_reference_record_for_year(city, year, month, day)
        if record is None:
            continue

        recency_weight = index
        proximity_weight = 1 / (1 + day_gap)
        weight = recency_weight * proximity_weight
        weighted_sum += float(record.AQI) * weight
        total_weight += weight

        references.append({
            'year': year,
            'date': record.date.strftime('%Y-%m-%d'),
            'aqi': round(float(record.AQI), 2),
            'level': record.airQuality,
            'day_gap': int(day_gap),
            'weight': round(weight, 3),
        })

    if not references or total_weight == 0:
        raise ValueError(f"{city} 在所选日期附近缺少足够历史数据，无法预测。")

    predicted_aqi = round(weighted_sum / total_weight, 2)
    level, suggestion, color = get_aqi_level_and_suggestion(predicted_aqi)
    target_year = get_prediction_target_year()
    target_date = datetime.date(target_year, month, day)

    exact_match_count = sum(1 for item in references if item['day_gap'] == 0)
    return {
        'city': city,
        'target_date': target_date.strftime('%Y-%m-%d'),
        'predicted_aqi': predicted_aqi,
        'predicted_level': level,
        'suggestion': suggestion,
        'color': color,
        'reference_years': [item['year'] for item in references],
        'references': references,
        'exact_match_count': exact_match_count,
        'method_note': f"基于数据集中最近 {len(references)} 年同期记录进行加权估计，越近年份权重越高。",
    }


# ------------------------------------------------------
# 用户认证视图
# ------------------------------------------------------
def user_login(request):
    if request.user.is_authenticated:
        return redirect('home:index')

    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password')
        is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

        login_username = username
        if '@' in username:
            matched_user = UserInfo.objects.filter(email=username).first()
            if matched_user:
                login_username = matched_user.username

        user = authenticate(request, username=login_username, password=password)
        if user is not None:
            login(request, user)
            if is_ajax:
                return JsonResponse({'status': '200', 'msg': '登录成功'})
            return redirect('home:index')

        error_msg = '用户名/邮箱或密码错误'
        if is_ajax:
            return JsonResponse({'status': '500', 'msg': error_msg})

        messages.error(request, error_msg)
        return render(request, 'login.html')

    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('home:login')


# ------------------------------------------------------
# 首页与数据接口
# ------------------------------------------------------
def index(request):
    if not request.user.is_authenticated:
        return redirect('home:login')

    try:
        yearList = util.getYearList()
        monthList = util.getMonthList()
        dayList = util.getDayList()
        cityList = util.getCityList()

        try:
            latest_record = AirQuality.objects.latest('date')
            default_date = latest_record.date
            default_city = cityList[0] if cityList else "南京"
        except:
            default_date = datetime.date.today()
            default_city = "南京"
    except:
        yearList = monthList = dayList = cityList = []
        default_date = datetime.date.today()
        default_city = "南京"

    content = {
        'yearList': yearList,
        'monthList': monthList,
        'dayList': dayList,
        'cityList': cityList,
        'default_date': default_date,
        'default_city': default_city,
    }
    return render(request, 'index.html', content)


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if UserInfo.objects.filter(username=username).exists():
            return JsonResponse({"status": "500", "msg": "用户已存在"})
        if UserInfo.objects.filter(email=email).exists():
            return JsonResponse({"status": "500", "msg": "邮箱已存在"})

        UserInfo.objects.create(
            username=username,
            email=email,
            password=make_password(password)
        )
        return JsonResponse({"status": "200", "msg": "注册成功"})

    return render(request, 'register.html')


def get_days(request):
    """
    根据前端传来的年份和月份，返回该月的天数列表
    """
    year = request.GET.get('year')
    month = request.GET.get('month')

    if not year or not month:
        return JsonResponse({'status': '400', 'msg': '缺少参数'})

    try:
        year = int(year)
        month = int(month)

        # 使用 calendar 获取该月天数
        _, days_in_month = calendar.monthrange(year, month)

        # 生成 ['1日', '2日', ..., '31日'] 格式的列表
        days = [f"{day}日" for day in range(1, days_in_month + 1)]

        return JsonResponse({
            'status': '200',
            'data': {'days': days}
        })

    except Exception as e:
        return JsonResponse({'status': '500', 'msg': str(e)})


def get_air_quality(request):
    city = request.GET.get('city')
    year = request.GET.get('year')
    month = request.GET.get('month')
    day = request.GET.get('day')

    if not all([city, year, month, day]):
        return JsonResponse({'status': '500', 'msg': '参数缺失'})

    try:
        date_str = f"{year}-{month}-{day}"
        obj = AirQuality.objects.filter(city=city, date=date_str).first()

        if obj:
            data = {
                'status': '200',
                'data': {
                    'airQuality': obj.airQuality,
                    'AQI': obj.AQI,
                    'PM2_5': obj.PM2_5,
                    'PM10': obj.PM10,
                    'So2': obj.So2,
                    'No2': obj.No2,
                    'Co': obj.Co,
                    'O3': obj.O3,
                }
            }
        else:
            data = {'status': '500', 'msg': '未找到该日期的数据'}
    except Exception as e:
        data = {'status': '500', 'msg': f'查询出错: {str(e)}'}

    return JsonResponse(data)


# ------------------------------------------------------
# 📊 数据可视化接口 (用于右侧柱状图和下方折线图)
# ------------------------------------------------------

def get_city_aqi_list(request):
    """
    获取各城市平均AQI (用于右侧柱状图)
    """
    try:
        city_avg_data = AirQuality.objects.values('city').annotate(
            avg_aqi=Avg('AQI')
        ).order_by('avg_aqi')[:10]

        names = [item['city'] for item in city_avg_data]
        values = [round(float(item['avg_aqi']), 2) for item in city_avg_data]

        data = {
            'status': '200',
            'data': {
                'names': names,
                'values': values
            }
        }
    except Exception as e:
        # 防止数据库无数据时报错
        data = {
            'status': '200',
            'data': {
                'names': ["南京", "苏州", "无锡", "常州", "徐州"],
                'values': [85.5, 70.2, 60.1, 55.0, 90.0]
            }
        }

    return JsonResponse(data)


def get_city_pollutants(request):
    """
    获取特定城市的污染物数据 (用于下方折线图)
    前端通过 ?city=南京 传参
    """
    city = request.GET.get('city')
    if not city:
        return JsonResponse({'status': '500', 'msg': '城市参数缺失'})

    default_data = [0.0] * 6  # 默认6个时间点数据

    try:
        # 查询该城市最近6条数据
        records = AirQuality.objects.filter(city=city).order_by('-date')[:6]

        if not records:
            raise ValueError("No records found")

        # 反转，使时间顺序从早到晚
        records_list = list(records)[::-1]

        # 安全转换函数
        def safe_float(val):
            try:
                return float(val) if val not in [None, ''] else 0.0
            except:
                return 0.0

        # ✅ 提取数据 (注意字段名与你的 models.py 保持一致)
        pm25_data = [safe_float(record.PM2_5) for record in records_list]
        pm10_data = [safe_float(record.PM10) for record in records_list]
        so2_data = [safe_float(record.So2) for record in records_list]
        no2_data = [safe_float(record.No2) for record in records_list]
        co_data = [safe_float(record.Co) for record in records_list]
        o3_data = [safe_float(record.O3) for record in records_list]

        # 补全数据 (防止数据不足6条导致前端报错)
        while len(pm25_data) < 6:
            last_val = pm25_data[-1] if pm25_data else 0.0
            pm25_data.append(last_val)
            pm10_data.append(pm10_data[-1] if pm10_data else last_val)
            so2_data.append(so2_data[-1] if so2_data else last_val)
            no2_data.append(no2_data[-1] if no2_data else last_val)
            co_data.append(co_data[-1] if co_data else last_val)
            o3_data.append(o3_data[-1] if o3_data else last_val)

        data = {
            'status': '200',
            'data': {
                'PM2_5': pm25_data,
                'PM10': pm10_data,
                'So2': so2_data,
                'No2': no2_data,
                'Co': co_data,
                'O3': o3_data
            }
        }

    except Exception as e:
        print(f"[ERROR] get_city_pollutants: {e}")
        # 出错时返回默认数据
        data = {
            'status': '200',
            'data': {
                'PM2_5': default_data,
                'PM10': default_data,
                'So2': default_data,
                'No2': default_data,
                'Co': default_data,
                'O3': default_data
            }
        }

    return JsonResponse(data)


# ------------------------------------------------------
# ✅ AI 预测视图
# ------------------------------------------------------

def predict_page(request):
    """渲染预测页面"""
    city_list = util.getCityList()
    latest_date = AirQuality.objects.order_by('-date').values_list('date', flat=True).first()
    target_year = get_prediction_target_year()
    today = datetime.date.today()
    content = {
        'city_list': city_list,
        'default_city': city_list[0] if city_list else '',
        'latest_date': latest_date,
        'target_year': target_year,
        'default_month': today.month,
        'default_day': today.day,
    }
    return render(request, 'predict.html', content)


def predict_api(request):
    """
    处理前端的预测请求
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            city = (data.get('city') or '').strip()
            month = int(data.get('month'))
            day = int(data.get('day'))

            if not city:
                return JsonResponse({'status': 'error', 'msg': '请选择需要预测的城市。'})
            if month < 1 or month > 12:
                return JsonResponse({'status': 'error', 'msg': '月份无效。'})

            target_year = get_prediction_target_year()
            max_days = calendar.monthrange(target_year, month)[1]
            if day < 1 or day > max_days:
                return JsonResponse({'status': 'error', 'msg': f'{target_year} 年 {month} 月没有这一天。'})

            forecast_payload = forecast_city_parallel(city, month, day)

            return JsonResponse({
                'status': 'success',
                'data': {
                    'city': forecast_payload['city'],
                    'target_date': forecast_payload['target_date'],
                    'predicted_aqi': forecast_payload['predicted_aqi'],
                    'predicted_level': forecast_payload['predicted_level'],
                    'suggestion': forecast_payload['suggestion'],
                    'color': forecast_payload['color'],
                    'references': forecast_payload['references'],
                    'reference_years': forecast_payload['reference_years'],
                    'exact_match_count': forecast_payload['exact_match_count'],
                    'method_note': forecast_payload['method_note'],
                }
            })

        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': f'预测失败: {str(e)}'})

    return JsonResponse({'status': 'error', 'msg': '请求方法错误'})

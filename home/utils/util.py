import os
import django
from datetime import datetime

from home.utils import query_mysql

# 设置 Django 环境变量
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aqi_analysis.settings')
django.setup()

from django.db.models.functions import ExtractYear, ExtractMonth, ExtractDay
from home.models import AirQuality


def getYearList():
    """获取数据库中存在的所有年份（降序排列）"""
    return list(
        AirQuality.objects
        .annotate(extracted_year=ExtractYear('date'))
        .values_list('extracted_year', flat=True)
        .distinct()
        .order_by('-extracted_year')
    )


# --- 重要修改：getMonthList() ---
def getMonthList():
    """固定返回1到12月，而不是只返回数据库中存在的月份"""
    # 直接返回一个包含所有月份的固定列表
    return ["1月", "2月", "3月", "4月", "5月", "6月",
            "7月", "8月", "9月", "10月", "11月", "12月"]


# --- 重要修改：getDayList() ---
def getDayList(year=None, month=None):
    """
    动态根据传入的年份和月份，计算该月有多少天，并生成对应的日期列表。
    如果没有传入参数，则默认生成1到31日（兼容旧逻辑）
    """
    # 如果提供了年份和月份，则动态计算该月有多少天
    if year is not None and month is not None:
        try:
            year = int(year)
            month = int(month.replace('月', ''))  # 如果传进来的是"2月"，去掉“月”字

            # 使用 calendar 获取该月总天数
            import calendar
            _, days_in_month = calendar.monthrange(year, month)

            # 生成 ['1日', '2日', ..., '28日' (或29,30,31)] 列表
            return [f"{day}日" for day in range(1, days_in_month + 1)]
        except (ValueError, TypeError):
            # 如果参数错误，回退到默认值
            pass

    # 默认情况：返回1-31日（如果后端不传参数，或者参数错误）
    return [f"{day}日" for day in range(1, 32)]


def getCityList():
    """从 AirQuality 模型中提取所有不重复的城市名称"""
    return list(
        AirQuality.objects
        .values_list('city', flat=True)
        .distinct()
        .order_by('city')
    )


# ... (其他函数保持不变) ...

if __name__ == '__main__':
    print("年份列表:", getYearList())
    print("月份列表:", getMonthList())
    print("日期列表 (默认):", getDayList())  # 可以传入 year, month 参数来测试
    print("城市列表:", getCityList())
from django.db import models
from django.contrib.auth.models import AbstractUser


class AirQuality(models.Model):
    city = models.CharField('城市', max_length=50)
    date = models.DateField('日期')

    # 关键修改：添加 db_column 参数
    # 显式告诉 Django：数据库里的字段名必须叫 'airQuality'，不要自动转成小写
    airQuality = models.CharField('空气质量', max_length=50, db_column='airQuality')

    # 关键修改：添加 db_column 参数
    # 显式告诉 Django：数据库里的字段名必须叫 'AQI'，不要自动转成小写
    AQI = models.IntegerField('AQI', db_column='AQI')

    # 关键修改：添加 db_column 参数
    rank = models.CharField('排名', max_length=50, db_column='rank')

    PM2_5 = models.IntegerField('PM2.5', db_column='PM2_5')  # 保持原样
    PM10 = models.IntegerField('PM10', db_column='PM10')     # 保持原样
    So2 = models.IntegerField('So2', db_column='So2')        # 保持原样
    No2 = models.IntegerField('No2', db_column='No2')       # 保持原样
    Co = models.FloatField('Co', db_column='Co')            # 保持原样
    O3 = models.IntegerField('O3', db_column='O3')           # 保持原样
    year = models.IntegerField('年份', db_column='year')   # 保持原样
    month = models.IntegerField('月份', db_column='month') # 保持原样

    class Meta:
        db_table = 'aqi_data'
        verbose_name = '空气质量数据'
        verbose_name_plural = '空气质量数  据'
        ordering = ['-date']

    def __str__(self):
        return f"{self.city} - {self.date} - {self.airQuality} (AQI: {self.AQI})"


class UserInfo(AbstractUser):
    avatar = models.CharField('头像URL', max_length=255, blank=True, default='', help_text='用户头像URL地址')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'user_info'
        verbose_name = '用户'
        verbose_name_plural = '用户'
        ordering = ['-created_at']

    def __str__(self):
        return self.username
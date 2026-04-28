import pandas as pd
from sqlalchemy import create_engine
from config import Config


print("--- 调试信息：即将创建数据库引擎 ---")
print(f"DB_USER: {Config.DB_USER}")
print(f"DB_PASSWORD: {Config.DB_PASSWORD}")
print(f"DB_HOST: {Config.DB_HOST}")
print(f"DB_PORT: {Config.DB_PORT}")
print(f"DB_NAME: {Config.DB_NAME}")


engine = create_engine(
    f"mysql+pymysql://{Config.DB_USER}:{Config.DB_PASSWORD}@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}",
    connect_args={'charset': 'utf8mb4'}  # ✅ 正确的位置
)


df = pd.read_sql_table('aqi_data', engine)


def part1():
    """
    城市平均AQI
    :return:
    """
    result = df.groupby('city')['AQI'].mean().reset_index(name='avg_AQI')
    print(result)
    result = result.sort_values('avg_AQI', ascending=False)
    result.to_sql('part1', engine, if_exists='replace', index=False)



def part2():
    """
    各污染物平均指标
    :return:
    """
    result = df.groupby('city').agg({
        'PM2_5': 'mean',
        'PM10': 'mean',
        'So2': 'mean',
        'No2': 'mean',
        'Co': 'mean',
        'O3': 'mean',
    }).reset_index()
    print(result)

    result.columns = ['city', 'avg_PM2_5', 'avg_PM10', 'avg_So2', 'avg_No2', 'avg_Co', 'avg_O3']

    result.to_sql('part2', engine, if_exists='replace', index=False)


def part3():
    """
    年度空气质量分析
    :return:
    """
    result = df.groupby(['city', 'year', 'month'])['AQI'].agg(['max', 'min']).reset_index()
    print(result)

    result.columns = ['city', 'year', 'month', 'max_AQI', 'min_AQI']

    result.to_sql('part3', engine, if_exists='replace', index=False)



def part4():
    result = df.groupby(['city', 'year', 'month']).agg({
        'PM2_5': 'mean',
        'PM10': 'mean'
    }).reset_index()
    print(result)
    result.columns = ['city', 'year', 'month', 'avg_PM2_5', 'avg_PM10']
    result.to_sql('part4', engine, if_exists='replace', index=False)


def part5():
    """
    优质空气质量天数
    :return:
    """
    df['greatAir'] = df['AQI'] < 50
    result = df.groupby(['city', 'year', 'month'])['greatAir'].sum().reset_index(name='greatAirCount')
    print(result)
    result.to_sql('part5', engine, if_exists='replace', index=False)


def part6():
    """
    SO2和NO2最大值
    :return:
    """

    result = df.groupby('city').agg({
        'So2': 'max',
        'No2': 'max'
    }).reset_index()
    print(result)
    result.columns = ['city', 'max_SO2', 'max_NO2']
    result.to_sql('part6', engine, if_exists='replace', index=False)


def part7():
    """
    CO浓度分类统计
    :return:
    """
    bins = [0, 0.25, 0.5, 0.75, 1.0, float('inf')]
    labels = ['0-0.25', '0.25-0.5', '0.5-0.75', '0.75-1', '1以上']
    df['Co_category'] = pd.cut(df['Co'], bins=bins, labels=labels)

    result = df.groupby('Co_category', observed=True).size().reset_index(name='Co_count')

    print(result)

    result.to_sql('part7', engine, if_exists='replace', index=False)


def part8():
    """
    O3浓度分类统计
    :return:
    """
    bins = [0, 25, 50, 75, 100, float('inf')]
    labels = ['0-25', '25-50', '50-75', '75-100', '100以上']
    df['O3_category'] = pd.cut(df['O3'], bins=bins, labels=labels)

    result = df.groupby('O3_category', observed=True).size().reset_index(name='O3_count')

    print(result)

    result.to_sql('part8', engine, if_exists='replace', index=False)


def part9():
    """
    按城市、年份、月份分组，计算AQI的月均值
    :return:
    """
    result = df.groupby(['city', 'year', 'month'])['AQI'].mean().reset_index(name='month_AQI')
    print(result)
    result.to_sql('part9', engine, if_exists='replace', index=False)


def part10():
    """
    每日AQI和排名
    :return:
    """
    df['day'] = df['date'].dt.day
    print(df['day'])
    data = df[['city', 'year', 'month', 'day', 'AQI', 'rank']]
    data.to_sql('part10', engine, if_exists='replace', index=False)



if __name__ == '__main__':
    #part1()
    #part2()
    #part3()
    #part4()
    #part5()
    #part6()
    #part7()
    #part8()
    #part9()
    part10()
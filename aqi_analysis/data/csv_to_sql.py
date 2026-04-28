import pandas as pd
import pymysql
from config import Config


class AirData:
    def __init__(self):
        # 连接数据库
        self.conn = pymysql.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            port=Config.DB_PORT,
            charset='utf8mb4'  # 推荐设置字符集，防止中文乱码
        )

        # 读取 CSV 文件
        # 注意：因为我们已经用 change.py 修改了 data.csv 的列名，所以这里直接读取即可
        self.df = pd.read_csv('data.csv', encoding='utf-8')

        # 数据预处理（去重、类型转换等）
        self.preprocess_data()

    def preprocess_data(self):
        """预处理数据：去重、转换日期、提取年月"""
        print("📊 开始预处理数据...")

        # 1. 去重
        initial_count = len(self.df)
        self.df.drop_duplicates(inplace=True)
        print(f"去除了 {initial_count - len(self.df)} 条重复数据")

        # 2. 转换日期格式
        # errors='coerce' 会将无法解析的日期转为 NaT (类似 NaN)
        self.df['date'] = pd.to_datetime(self.df['date'], errors='coerce')

        # 3. 提取年份和月份
        # 注意：这里需要处理日期为 NaT 的情况，否则 dt.year 会报错
        self.df['year'] = self.df['date'].dt.year.astype('Int64')  # 使用 Int64 支持 NaN
        self.df['month'] = self.df['date'].dt.month.astype('Int64')

        # 4. 处理数值列
        # 定义需要转为数值的列（注意：这里使用模型中的字段名）
        numeric_cols = ['AQI', 'rank', 'PM2_5', 'PM10', 'So2', 'No2', 'Co', 'O3']

        for col in numeric_cols:
            if col in self.df.columns:
                # 将非数值转换为 NaN
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce')

        print("✅ 预处理完成")

    def save_to_mysql(self, table_name):
        """将处理后的数据保存到 MySQL 数据库"""
        print(f"🚀 开始导入数据到表 '{table_name}' ...")
        success_count = 0

        with self.conn.cursor() as cursor:
            for index, row in self.df.iterrows():
                try:
                    # --- 数据清洗：处理 NaN 和类型转换 ---

                    # 字符串字段处理
                    city = str(row['city']) if pd.notna(row['city']) else '未知城市'
                    airQuality = str(row['airQuality']) if pd.notna(row['airQuality']) else '未知'

                    # 数值字段处理 (对应 models.py 中的定义)
                    # 注意：这里直接使用 'PM2_5'，不再使用 'PM'
                    PM2_5_val = int(row['PM2_5']) if pd.notna(row['PM2_5']) else 0
                    PM10_val = int(row['PM10']) if pd.notna(row['PM10']) else 0
                    So2_val = int(row['So2']) if pd.notna(row['So2']) else 0
                    No2_val = int(row['No2']) if pd.notna(row['No2']) else 0
                    O3_val = int(row['O3']) if pd.notna(row['O3']) else 0

                    # 特殊处理：Co 是浮点数
                    Co_val = float(row['Co']) if pd.notna(row['Co']) else 0.0

                    # AQI 和 rank 处理
                    AQI_val = int(row['AQI']) if pd.notna(row['AQI']) else 0
                    rank_val = str(row['rank']) if pd.notna(row['rank']) else '0'

                    # 日期处理
                    if pd.notna(row['date']):
                        date_str = row['date'].strftime('%Y-%m-%d')
                    else:
                        date_str = None  # 或者设置一个默认日期

                    # 年月处理
                    year_val = int(row['year']) if pd.notna(row['year']) else 0
                    month_val = int(row['month']) if pd.notna(row['month']) else 0

                    # --- SQL 插入语句 ---
                    # 注意：字段顺序必须与 VALUES 的顺序对应
                    insert_sql = f"""
                    INSERT INTO {table_name} 
                    (city, date, airQuality, AQI, `rank`, PM2_5, PM10, So2, No2, Co, O3, year, month)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """

                    cursor.execute(insert_sql, (
                        city,
                        date_str,  # date
                        airQuality,  # airQuality
                        AQI_val,  # AQI
                        rank_val,  # rank
                        PM2_5_val,  # PM2_5 (关键修改点)
                        PM10_val,  # PM10
                        So2_val,  # So2
                        No2_val,  # No2
                        Co_val,  # Co
                        O3_val,  # O3
                        year_val,  # year
                        month_val  # month
                    ))
                    success_count += 1

                except Exception as e:
                    print(f"❌ 插入第 {index + 1} 行数据时出错: {e}")
                    # 可以选择 continue 跳过错误，或者 raise 中断程序
                    continue

                    # 提交事务
            self.conn.commit()
            print(f"✅ 成功提交！共处理 {success_count} 条记录。")

    def close_connection(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            print("🔌 数据库连接已关闭")


if __name__ == '__main__':
    air_data = AirData()
    try:
        air_data.save_to_mysql('aqi_data')
    finally:
        air_data.close_connection()
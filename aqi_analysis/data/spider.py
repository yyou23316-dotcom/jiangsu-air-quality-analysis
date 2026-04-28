import csv
import time
import random
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional


class AqiSpider:
    def __init__(self, cityname: str, realname: str):
        self.cityname = cityname
        self.realname = realname
        self.failed_urls: List[str] = []  # 记录失败的URL，便于后续重爬

        # 请求头增强 + Referer动态设置
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

        # 打开CSV文件（每个城市一个文件，程序运行中只打开一次）
        self.f = open(f'data_{self.realname}.csv', 'a', encoding='utf-8-sig', newline='')
        self.writer = csv.DictWriter(self.f, fieldnames=[
            'city', 'date', 'airQuality', 'AQI', 'rank', 'PM2.5', 'PM10', 'So2', 'No2', 'Co', 'O3',
        ])
        if self.f.tell() == 0:  # 文件为空时写入表头
            self.writer.writeheader()

    def send_request(self, year: int, month: int) -> Optional[str]:
        url = f"http://www.tianqihoubao.com/aqi/{self.cityname}-{year}{month:02d}.html"
        self.headers['Referer'] = f"http://www.tianqihoubao.com/aqi/{self.cityname}-{year}.html"

        max_retries = 3  # 最大重试次数
        for attempt in range(max_retries):
            try:
                print(f"正在请求: {url}")
                response = requests.get(url, headers=self.headers, timeout=45)  # 增加超时时间

                if response.status_code == 200:
                    print(f"成功获取 {year}年{month}月 数据")
                    return response.text
                elif response.status_code == 403:
                    print(f"⚠️ 访问被拒绝 (403 Forbidden)。URL: {url}")
                    time.sleep(random.uniform(30, 60))  # 延长等待，避免被封
                    continue
                else:
                    print(f"❌ 请求失败，状态码: {response.status_code}")
                    break

            except requests.exceptions.Timeout:
                print(f"⏱️ 请求超时，正在重试 ({attempt + 1}/{max_retries}): {url}")
                time.sleep(random.uniform(15, 30))
            except requests.exceptions.RequestException as e:
                print(f"🚨 请求异常: {e}")
                break

        # 记录失败URL，便于后续单独重爬
        self.failed_urls.append(url)
        return None

    def parse_response(self, html_text: str):
        soup = BeautifulSoup(html_text, 'html.parser')
        tr_list = soup.find_all('tr')

        if len(tr_list) < 2:
            print("⚠️ 未找到数据行，页面可能为空或结构已变。")
            return

        for row in tr_list[1:]:
            td = row.find_all('td')
            if len(td) < 10:
                continue

            data_dict = {
                'city': self.realname,
                'date': td.get_text().strip(),
                'airQuality': td.get_text().strip(),
                'AQI': td.get_text().strip(),
                'rank': td.get_text().strip(),
                'PM2.5': td.get_text().strip(),
                'PM10': td.get_text().strip(),
                'So2': td.get_text().strip(),
                'No2': td.get_text().strip(),
                'Co': td.get_text().strip(),
                'O3': td.get_text().strip(),
            }
            self.save_data(data_dict)

    def save_data(self, data_dict: Dict):
        self.writer.writerow(data_dict)

    def close(self):
        if self.f:
            self.f.close()
            print(f"✅ {self.realname} 数据文件已关闭。")

    def run(self):
        try:
            for year in range(2022, 2025):
                for month in range(1, 13):
                    print(f"--- 正在爬取 {self.realname} {year}年{month}月 的数据 ---")
                    html = self.send_request(year, month)
                    if html:
                        self.parse_response(html)
                    # 动态延迟：城市内月份间随机延迟10-20秒
                    time.sleep(random.uniform(10, 20))
        finally:
            self.close()
            if self.failed_urls:
                print(f"❗ {self.realname} 有 {len(self.failed_urls)} 个请求失败，已记录到 failed_urls 列表。")
                with open(f'failed_{self.realname}.txt', 'w', encoding='utf-8') as f:
                    f.write('\n'.join(self.failed_urls))


# 主程序入口
if __name__ == '__main__':
    cityList = [
        'nanjing', 'wuxi', 'xuzhou', 'changzhou', 'suzhou',
        'nantong', 'lianyungang', 'huaian', 'yancheng', 'yangzhou',
        'zhenjiang', 'taizhou', 'suqian'
    ]
    nameList = [
        '南京', '无锡', '徐州', '常州', '苏州',
        '南通', '连云港', '淮安', '盐城', '扬州',
        '镇江', '泰州', '宿迁'
    ]
    city_dict = dict(zip(cityList, nameList))

    for city_code, city_name in city_dict.items():
        print(f"\n🚀 开始爬取城市: {city_name} ({city_code})")
        spider = AqiSpider(city_code, city_name)
        spider.run()
        print(f"✅ {city_name} 的数据爬取完成。\n")

        # 城市间增加更长随机延迟，降低被封风险
        time.sleep(random.uniform(45, 90))
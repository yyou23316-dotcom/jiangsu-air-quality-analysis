import os


class Config:
    DB_NAME = os.getenv('AQI_DB_NAME', 'aqi_analysis')
    DB_USER = os.getenv('AQI_DB_USER', 'root')
    DB_PASSWORD = os.getenv('AQI_DB_PASSWORD', 'your_password')
    DB_HOST = os.getenv('AQI_DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('AQI_DB_PORT', '3306'))

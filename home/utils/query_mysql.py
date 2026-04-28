import pymysql

from config import Config


def conn():
    connection = pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        port=Config.DB_PORT,
        password=Config.DB_PASSWORD,
        db=Config.DB_NAME,
    )
    cursor = connection.cursor()
    return connection, cursor


def close(connection, cursor):
    if cursor is not None:
        cursor.close()
    if connection is not None:
        connection.close()


def query(sql):
    connection, cursor = conn()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        close(connection, cursor)


def insert(sql):
    connection, cursor = conn()
    try:
        cursor.execute(sql)
        connection.commit()
    finally:
        close(connection, cursor)

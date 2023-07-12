# import psycopg2
from sqlalchemy import create_engine

engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost/db_chatbot")
engine.connect()
# print(engine)


# host = '127.0.0.1'
# user = 'postrges'
# password = 'qwerty'
# db_name = 'bot_users'


# try:
#     connection = psycopg2.connect(host=host, user=user, password=password, database=db_name)

#     with connection.cursor() as cursor:
#         cursor.execute("SELECT version();")

# except Exception as _ex:
#     print('[INFO] Error while working with PostgresSQL', _ex)
# finally:
#     if connection:
#         # cursor.close()
#         connection.close()
#         print('[INFO] PostgresSQL connrction closed')

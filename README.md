# Запуск бота

Чтобы запустить бота, надо сначала собрать контейнер и создать в нем базу данных.

```
cd src\bot\db
docker compose up
python db_create.py
```

Далее надо запустить бота.

```
cd src\bot
python bot.py
```

Подключиться к боту можно в телеграмме [https://t.me/test_1_house_bot](https://t.me/test_1_house_bot)

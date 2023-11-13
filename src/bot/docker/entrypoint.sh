#!/bin/bash

echo "INIT DB"
./creat_db.sh

echo "START BOT"
python /app/bot.py
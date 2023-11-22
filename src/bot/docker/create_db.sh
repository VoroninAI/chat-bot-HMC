#!/bin/bash

cd /app/db
alembic downgrade base && alembic upgrade head
cd /app
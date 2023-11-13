#!/bin/bash

cd db

alembic downgrade base && alembic upgrade head

cd ..
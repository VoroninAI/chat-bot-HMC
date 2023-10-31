#!/bin/bash

cd db
# alembic upgrade head
alembic downgrade base && alembic upgrade head

cd ..
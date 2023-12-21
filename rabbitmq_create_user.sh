#!/bin/bash

USER_NAME=developer
USER_PWD=55919de757a4

rabbitmqctl add_user $USER_NAME $USER_PWD
rabbitmqctl set_user_tags $USER_NAME monitoring
rabbitmqctl set_permissions -p / $USER_NAME ".*" ".*" ".*"

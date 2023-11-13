#!/bin/bash

nvidia-smi
cd /app
conda init bash
conda activate nn_env
python pipeline.py $PARAMS
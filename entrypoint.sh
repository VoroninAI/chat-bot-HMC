#!/bin/bash

nvidia-smi
cd /nnmodule/src/neuro_module
conda init bash
conda activate nn_env
python pipeline.py
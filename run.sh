#!/bin/bash

VENV_PATH="./.venv"

if [ -d "$VENV_PATH" ]; then
    source "$VENV_PATH/bin/activate"
fi

python vtuber.py \
    --image "vtuber.png" \
    --scale 0.6 \
    --position "bottom-right" \
    --noise-gate 0.008 \
    --threshold 0.015 \
    --bounce 20 \
    --sink 30 \
    --speed 0.15

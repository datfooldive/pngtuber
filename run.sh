#!/bin/bash

VENV_PATH="./.venv"

if [ -d "$VENV_PATH" ]; then
    source "$VENV_PATH/bin/activate"
fi

python vtuber.py \
    --image "vtuber.png" \
    --scale 0.6 \
    --position "bottom-right" \
    --noise-gate 0.05 \
    --threshold 0.02 \
    --bounce 20 \
    --sink 30

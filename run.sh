#!/bin/bash

export QT_QPA_PLATFORM=xcb

uv run vtuber.py \
    --idle-image "avatar_idle.png" \
    --talking-image "avatar_talking.png" \
    --scale 0.6 \
    --position "bottom-right" \
    --noise-gate 0.008 \
    --threshold 0.015 \
    --bounce 20 \
    --sink 30
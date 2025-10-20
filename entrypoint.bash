#!/bin/bash

source /opt/ros/noetic/setup.bash
source /home/dtc/ws/devel/setup.bash

if [ "$RUN" = true ]; then
    echo "[WHISPERER] Launching microphone transcriber"
    roslaunch whisperer whisperer.launch --wait timeout:=10
else
    echo "[WHISPERER] RUN set to false, not launching microphone transcriber"
fi

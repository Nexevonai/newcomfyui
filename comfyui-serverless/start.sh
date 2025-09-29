#!/bin/bash

set -e

echo "Starting ComfyUI Serverless Worker..."

# Network volume paths
COMFYUI_PATH="/runpod-volume/ComfyUI"

# Check if ComfyUI exists on network volume
if [ ! -d "$COMFYUI_PATH" ]; then
    echo "ERROR: ComfyUI not found at $COMFYUI_PATH"
    echo "Please ensure your network volume is properly mounted"
    exit 1
fi

echo "Found ComfyUI at $COMFYUI_PATH"

# Create symlink for easier access
ln -sf $COMFYUI_PATH /comfyui

# Symlink custom nodes if they exist
if [ -d "$COMFYUI_PATH/custom_nodes" ]; then
    echo "Custom nodes directory found"
fi

# Change to ComfyUI directory
cd $COMFYUI_PATH

echo "Starting ComfyUI API server on port 3000..."

# Start ComfyUI in background
python3 main.py --listen 0.0.0.0 --port 3000 > /tmp/comfyui.log 2>&1 &
COMFYUI_PID=$!

echo "ComfyUI started with PID: $COMFYUI_PID"

# Wait for ComfyUI to be ready
echo "Waiting for ComfyUI to be ready..."
for i in {1..60}; do
    if curl -s http://127.0.0.1:3000/ > /dev/null 2>&1; then
        echo "ComfyUI is ready!"
        break
    fi
    if [ $i -eq 60 ]; then
        echo "ERROR: ComfyUI failed to start within 60 seconds"
        echo "Last 50 lines of ComfyUI log:"
        tail -50 /tmp/comfyui.log
        exit 1
    fi
    echo "Still waiting... ($i/60)"
    sleep 1
done

# Start the RunPod handler
echo "Starting RunPod handler..."
cd /app
python3 -u src/rp_handler.py
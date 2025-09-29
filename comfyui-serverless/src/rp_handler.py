#!/usr/bin/env python3
"""
RunPod Serverless Handler for ComfyUI
Receives workflow requests via RunPod API and forwards to ComfyUI
"""

import os
import json
import time
import base64
import requests
import runpod
from io import BytesIO

# Configuration
COMFYUI_API_URL = "http://127.0.0.1:3000"
COMFYUI_OUTPUT_PATH = "/runpod-volume/ComfyUI/output"
COMFYUI_INPUT_PATH = "/runpod-volume/ComfyUI/input"
TIMEOUT = 600  # 10 minutes timeout


def check_comfyui_ready():
    """Check if ComfyUI API is ready"""
    try:
        response = requests.get(f"{COMFYUI_API_URL}/system_stats", timeout=5)
        return response.status_code == 200
    except:
        return False


def save_input_images(images_data):
    """Save input images to ComfyUI input directory"""
    saved_files = []

    if not images_data:
        return saved_files

    os.makedirs(COMFYUI_INPUT_PATH, exist_ok=True)

    for img_data in images_data:
        filename = img_data.get("name", f"input_{int(time.time())}.png")
        image_b64 = img_data.get("image", "")

        # Decode base64 image
        try:
            image_bytes = base64.b64decode(image_b64)
            filepath = os.path.join(COMFYUI_INPUT_PATH, filename)

            with open(filepath, "wb") as f:
                f.write(image_bytes)

            saved_files.append(filename)
            print(f"Saved input image: {filename}")
        except Exception as e:
            print(f"Error saving image {filename}: {e}")

    return saved_files


def queue_workflow(workflow_data):
    """Queue a workflow to ComfyUI"""
    try:
        response = requests.post(
            f"{COMFYUI_API_URL}/prompt",
            json={"prompt": workflow_data},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to queue workflow: {e}")


def check_workflow_status(prompt_id):
    """Check if workflow execution is complete"""
    try:
        response = requests.get(
            f"{COMFYUI_API_URL}/history/{prompt_id}",
            timeout=10
        )
        response.raise_for_status()
        history = response.json()

        if prompt_id in history:
            return history[prompt_id]
        return None
    except Exception as e:
        print(f"Error checking status: {e}")
        return None


def get_output_images(history_data):
    """Extract output image filenames from history data"""
    output_images = []

    if not history_data or "outputs" not in history_data:
        return output_images

    for node_id, node_output in history_data["outputs"].items():
        if "images" in node_output:
            for image_info in node_output["images"]:
                if image_info.get("type") == "output":
                    filename = image_info.get("filename")
                    subfolder = image_info.get("subfolder", "")
                    if filename:
                        output_images.append({
                            "filename": filename,
                            "subfolder": subfolder
                        })

    return output_images


def read_output_image(filename, subfolder=""):
    """Read and encode output image as base64"""
    try:
        if subfolder:
            filepath = os.path.join(COMFYUI_OUTPUT_PATH, subfolder, filename)
        else:
            filepath = os.path.join(COMFYUI_OUTPUT_PATH, filename)

        with open(filepath, "rb") as f:
            image_data = f.read()
            return base64.b64encode(image_data).decode("utf-8")
    except Exception as e:
        print(f"Error reading output image {filename}: {e}")
        return None


def handler(event):
    """
    Main RunPod handler function

    Expected input format:
    {
        "input": {
            "workflow": {...},  # ComfyUI workflow JSON
            "images": [         # Optional input images
                {
                    "name": "input.png",
                    "image": "base64_encoded_string"
                }
            ]
        }
    }
    """
    try:
        print("Handler invoked")

        # Check if ComfyUI is ready
        if not check_comfyui_ready():
            return {
                "error": "ComfyUI is not ready. Please try again in a few moments."
            }

        # Extract input data
        input_data = event.get("input", {})
        workflow = input_data.get("workflow")
        images = input_data.get("images", [])

        if not workflow:
            return {"error": "No workflow provided in input"}

        print(f"Processing workflow with {len(images)} input images")

        # Save input images
        if images:
            saved_files = save_input_images(images)
            print(f"Saved {len(saved_files)} input images")

        # Queue workflow
        print("Queueing workflow to ComfyUI...")
        queue_response = queue_workflow(workflow)
        prompt_id = queue_response.get("prompt_id")

        if not prompt_id:
            return {"error": "Failed to get prompt_id from ComfyUI"}

        print(f"Workflow queued with prompt_id: {prompt_id}")

        # Poll for completion
        start_time = time.time()
        while True:
            if time.time() - start_time > TIMEOUT:
                return {"error": f"Workflow execution timeout after {TIMEOUT}s"}

            history = check_workflow_status(prompt_id)

            if history and "outputs" in history:
                # Workflow complete
                print("Workflow execution completed")

                # Get output images
                output_images_info = get_output_images(history)
                print(f"Found {len(output_images_info)} output images")

                # Read and encode images
                output_images = []
                for img_info in output_images_info:
                    image_b64 = read_output_image(
                        img_info["filename"],
                        img_info.get("subfolder", "")
                    )
                    if image_b64:
                        output_images.append({
                            "filename": img_info["filename"],
                            "image": image_b64
                        })

                return {
                    "status": "success",
                    "images": output_images
                }

            # Wait before polling again
            time.sleep(1)

    except Exception as e:
        print(f"Handler error: {str(e)}")
        return {"error": str(e)}


# Start the RunPod serverless handler
if __name__ == "__main__":
    print("Starting RunPod handler for ComfyUI...")
    runpod.serverless.start({"handler": handler})
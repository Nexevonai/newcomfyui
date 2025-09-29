#!/usr/bin/env python3
"""
Test client for ComfyUI Serverless endpoint
"""

import os
import sys
import json
import base64
import requests
import time
from pathlib import Path

# Configuration - UPDATE THESE
ENDPOINT_ID = os.environ.get("RUNPOD_ENDPOINT_ID", "your-endpoint-id-here")
API_KEY = os.environ.get("RUNPOD_API_KEY", "your-api-key-here")

# API URLs
API_URL_SYNC = f"https://api.runpod.ai/v2/{ENDPOINT_ID}/runsync"
API_URL_ASYNC = f"https://api.runpod.ai/v2/{ENDPOINT_ID}/run"
API_URL_STATUS = f"https://api.runpod.ai/v2/{ENDPOINT_ID}/status"


def load_workflow(workflow_path="workflow_api.json"):
    """Load workflow JSON from file"""
    with open(workflow_path, "r") as f:
        return json.load(f)


def encode_image(image_path):
    """Encode image to base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def decode_and_save_image(image_b64, output_path):
    """Decode base64 image and save to file"""
    image_data = base64.b64decode(image_b64)
    with open(output_path, "wb") as f:
        f.write(image_data)


def run_sync_request(workflow, images):
    """Run synchronous request (waits for completion)"""
    print("Sending synchronous request...")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "input": {
            "workflow": workflow,
            "images": images
        }
    }

    try:
        response = requests.post(
            API_URL_SYNC,
            headers=headers,
            json=payload,
            timeout=600  # 10 minute timeout
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        print("Request timed out after 10 minutes")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def run_async_request(workflow, images):
    """Run asynchronous request (returns job ID)"""
    print("Sending asynchronous request...")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "input": {
            "workflow": workflow,
            "images": images
        }
    }

    try:
        response = requests.post(
            API_URL_ASYNC,
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        return result.get("id")
    except Exception as e:
        print(f"Error: {e}")
        return None


def check_status(job_id):
    """Check status of async job"""
    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    try:
        response = requests.get(
            f"{API_URL_STATUS}/{job_id}",
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error checking status: {e}")
        return None


def wait_for_completion(job_id, max_wait=600):
    """Poll for job completion"""
    print(f"Waiting for job {job_id} to complete...")
    start_time = time.time()

    while time.time() - start_time < max_wait:
        result = check_status(job_id)

        if not result:
            print("Failed to check status")
            return None

        status = result.get("status")
        print(f"Status: {status}")

        if status == "COMPLETED":
            return result
        elif status == "FAILED":
            print(f"Job failed: {result.get('error')}")
            return None

        time.sleep(2)

    print("Timeout waiting for job completion")
    return None


def main():
    """Main test function"""
    if len(sys.argv) < 2:
        print("Usage: python test_client.py <input_image_path> [--async]")
        print("\nExample:")
        print("  python test_client.py input.png")
        print("  python test_client.py input.png --async")
        print("\nEnvironment variables:")
        print("  RUNPOD_ENDPOINT_ID - Your RunPod endpoint ID")
        print("  RUNPOD_API_KEY - Your RunPod API key")
        sys.exit(1)

    input_image_path = sys.argv[1]
    use_async = "--async" in sys.argv

    # Validate inputs
    if not Path(input_image_path).exists():
        print(f"Error: Input image not found: {input_image_path}")
        sys.exit(1)

    if ENDPOINT_ID == "your-endpoint-id-here" or API_KEY == "your-api-key-here":
        print("Error: Please set RUNPOD_ENDPOINT_ID and RUNPOD_API_KEY environment variables")
        print("\nExample:")
        print("  export RUNPOD_ENDPOINT_ID=your-endpoint-id")
        print("  export RUNPOD_API_KEY=your-api-key")
        sys.exit(1)

    # Load workflow
    print("Loading workflow...")
    workflow = load_workflow()

    # Encode input image
    print(f"Encoding input image: {input_image_path}")
    image_filename = Path(input_image_path).name
    image_b64 = encode_image(input_image_path)

    # Update workflow with input image filename
    workflow["101"]["inputs"]["image"] = image_filename

    # Prepare images array
    images = [
        {
            "name": image_filename,
            "image": image_b64
        }
    ]

    # Run request
    if use_async:
        job_id = run_async_request(workflow, images)
        if not job_id:
            print("Failed to submit job")
            sys.exit(1)

        result = wait_for_completion(job_id)
    else:
        result = run_sync_request(workflow, images)

    # Process results
    if not result:
        print("No result received")
        sys.exit(1)

    print(f"\nFull response: {json.dumps(result, indent=2)}")

    # Extract output
    if use_async:
        output = result.get("output", {})
    else:
        output = result.get("output", result)

    if output.get("error"):
        print(f"\nError: {output['error']}")
        sys.exit(1)

    # Save output images
    images_data = output.get("images", [])
    if not images_data:
        print("No output images found")
        sys.exit(1)

    print(f"\nReceived {len(images_data)} output image(s)")

    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    for i, img_data in enumerate(images_data):
        filename = img_data.get("filename", f"output_{i}.png")
        image_b64 = img_data.get("image", "")

        output_path = output_dir / filename
        decode_and_save_image(image_b64, output_path)
        print(f"Saved: {output_path}")

    print("\nDone!")


if __name__ == "__main__":
    main()
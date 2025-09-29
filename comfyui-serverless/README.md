# ComfyUI Serverless Worker for RunPod

Deploy your existing ComfyUI workflow as a serverless API on RunPod.

## Overview

This project wraps your existing ComfyUI installation (stored on a RunPod network volume) as a serverless endpoint. It uses your existing models, custom nodes, and configurations without needing to rebuild or reinstall ComfyUI.

## Prerequisites

1. **RunPod Account** with credits
2. **Network Volume** with ComfyUI already installed at `/workspace/ComfyUI/`
   - Models in `/workspace/ComfyUI/models/`
   - Custom nodes in `/workspace/ComfyUI/custom_nodes/`
3. **GitHub Account** for deployment
4. **RunPod API Key** (from Settings > API Keys)

## Project Structure

```
comfyui-serverless/
├── Dockerfile              # Container definition
├── start.sh                # Startup script
├── src/
│   └── rp_handler.py       # RunPod handler
├── requirements.txt        # Python dependencies
├── workflow_api.json       # Example workflow
└── README.md              # This file
```

## Deployment Steps

### 1. Push to GitHub

```bash
cd /path/to/comfyui-serverless
git init
git add .
git commit -m "Initial commit: ComfyUI serverless worker"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### 2. Deploy on RunPod

1. Go to [RunPod Serverless](https://www.runpod.io/console/serverless)
2. Click **"New Endpoint"**
3. Select **"GitHub"** as the deployment method
4. Connect your GitHub account and select your repository
5. Configure the endpoint:
   - **GPU Type**: Select based on your needs (RTX 4090, A100, etc.)
   - **Idle Timeout**: 5 seconds (adjust as needed)
   - **Execution Timeout**: 600 seconds (10 minutes)
   - **Max Workers**: 1-3 (adjust based on budget)
6. **Advanced Settings**:
   - **Select Network Volume**: Choose your existing ComfyUI volume
   - **Environment Variables** (optional):
     - `TIMEOUT=600` - Max execution time per request
7. Click **"Deploy"**

RunPod will automatically:
- Build your Docker image from GitHub
- Deploy the serverless endpoint
- Mount your network volume at `/runpod-volume/ComfyUI/`

### 3. Get Your Endpoint Details

After deployment:
- **Endpoint ID**: Found on the endpoint overview page
- **API Key**: Get from Settings > API Keys

## Usage

### Test Your Endpoint

Create a Python test script:

```python
import requests
import base64
import json

# Configuration
ENDPOINT_ID = "your-endpoint-id"
API_KEY = "your-api-key"
API_URL = f"https://api.runpod.ai/v2/{ENDPOINT_ID}/runsync"

# Load and encode your input image
with open("input.png", "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode("utf-8")

# Load your workflow
with open("workflow_api.json", "r") as f:
    workflow = json.load(f)

# Replace input image filename
workflow["101"]["inputs"]["image"] = "input.png"

# Make API request
response = requests.post(
    API_URL,
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "input": {
            "workflow": workflow,
            "images": [
                {
                    "name": "input.png",
                    "image": image_b64
                }
            ]
        }
    },
    timeout=600
)

# Process response
result = response.json()
if result.get("status") == "COMPLETED":
    output = result.get("output", {})
    images = output.get("images", [])

    # Save output images
    for i, img_data in enumerate(images):
        filename = img_data.get("filename", f"output_{i}.png")
        image_b64 = img_data.get("image", "")

        with open(filename, "wb") as f:
            f.write(base64.b64decode(image_b64))

        print(f"Saved: {filename}")
else:
    print(f"Error: {result}")
```

### API Request Format

```json
{
  "input": {
    "workflow": {
      // Your ComfyUI workflow JSON (API format)
    },
    "images": [
      {
        "name": "input.png",
        "image": "base64_encoded_image_string"
      }
    ]
  }
}
```

### API Response Format

```json
{
  "status": "success",
  "images": [
    {
      "filename": "output_00001_.png",
      "image": "base64_encoded_image_string"
    }
  ]
}
```

## Workflow Configuration

Your workflow uses these models (ensure they exist on your network volume):

- **Checkpoint**: `epicrealism_naturalSinRC1VAE.safetensors`
- **ControlNet**: `control_v11f1e_sd15_tile.pth`
- **LoRAs**:
  - `more_details.safetensors`
  - `SDXLrender_v2.0.safetensors`
- **Upscale Model**: `4x_NMKD-Siax_200k.pth`

### Custom Nodes Required

- TiledDiffusion
- FreeU_V2
- PerturbedAttention
- Automatic CFG
- FilmGrain
- AlignYourStepsScheduler
- rgthree (Image Comparer)

## Troubleshooting

### ComfyUI Not Starting
- Check logs in RunPod console
- Verify network volume is properly attached
- Ensure ComfyUI exists at `/workspace/ComfyUI/` on your volume

### Models Not Found
- Verify model paths in your workflow
- Check that models exist in `/workspace/ComfyUI/models/` on your volume
- Review ComfyUI startup logs

### Custom Nodes Failing
- Ensure all custom nodes are installed on your network volume
- Check Python dependencies for custom nodes
- Review custom node logs in ComfyUI output

### Timeout Errors
- Increase execution timeout in endpoint settings
- Check GPU type (upgrade if needed)
- Optimize workflow parameters (reduce steps, resolution)

### Handler Not Responding
- Check if ComfyUI API server started properly
- Review handler logs for errors
- Verify port 3000 is accessible

## Local Testing

You can test the handler locally (requires ComfyUI running):

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variable
export COMFYUI_API_URL=http://localhost:8188

# Run handler in test mode
python src/rp_handler.py
```

## Environment Variables

- `TIMEOUT` - Maximum execution time per workflow (default: 600s)
- `COMFYUI_API_URL` - ComfyUI API URL (default: http://127.0.0.1:3000)

## Cost Optimization

1. **Use appropriate GPU**: Don't over-provision
2. **Set idle timeout low**: Workers scale down quickly
3. **Optimize workflows**: Reduce steps, use efficient samplers
4. **Batch requests**: Queue multiple images when possible

## Support

For issues:
1. Check RunPod logs in the serverless console
2. Review ComfyUI logs at `/tmp/comfyui.log`
3. Open an issue on GitHub

## License

MIT
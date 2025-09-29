# Quick Start Guide

## 1. Push to GitHub

```bash
cd /Users/dannywalia/serverless/comfyui-serverless

# Initialize git repo
git init
git add .
git commit -m "Initial commit: ComfyUI serverless worker"

# Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

## 2. Deploy on RunPod

1. Go to https://www.runpod.io/console/serverless
2. Click **"+ New Endpoint"**
3. Click **"GitHub"** tab
4. Connect GitHub and select your repository
5. Configure:
   - **Container Disk**: 10 GB
   - **GPU Type**: RTX 4090 or A100 (based on your needs)
   - **Workers**: Min: 0, Max: 3
   - **Idle Timeout**: 5 seconds
   - **Execution Timeout**: 600 seconds
6. Under **Advanced**:
   - **Select Network Volume**: Choose your existing ComfyUI volume
7. Click **"Deploy"**

## 3. Test Your Endpoint

Wait for build to complete (5-10 minutes), then:

```bash
# Set your credentials
export RUNPOD_ENDPOINT_ID="your-endpoint-id"
export RUNPOD_API_KEY="your-api-key"

# Test with an image
python test_client.py /path/to/input.png

# For async mode
python test_client.py /path/to/input.png --async
```

## Expected Output

```
Loading workflow...
Encoding input image: input.png
Sending synchronous request...
Received 1 output image(s)
Saved: outputs/output_00001_.png
Done!
```

## Troubleshooting

### Build Fails
- Check build logs in RunPod console
- Verify Dockerfile syntax

### ComfyUI Not Starting
- Ensure network volume is attached
- Check that ComfyUI exists at `/workspace/ComfyUI/` on your volume
- Review logs in RunPod console

### Models Not Found
- Verify models are in `/workspace/ComfyUI/models/` on your volume
- Check model filenames in workflow match exactly

### Timeout
- Increase execution timeout in endpoint settings
- Use faster GPU type
- Reduce workflow complexity

## Next Steps

1. **Customize workflow**: Edit `workflow_api.json` for your specific needs
2. **Add parameters**: Modify `rp_handler.py` to accept more dynamic inputs
3. **Optimize costs**: Adjust worker count and GPU type
4. **Monitor usage**: Check RunPod dashboard for costs and performance

## Support

- RunPod docs: https://docs.runpod.io/
- RunPod Discord: https://discord.gg/runpod
- GitHub issues: [Your repo URL]
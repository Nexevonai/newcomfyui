# Deployment Notes - Your Specific Setup

## Your Network Volume Configuration

Based on your screenshots, your network volume has:
- **Path**: `/workspace/ComfyUI/`
- **Structure**:
  - `models/` - All models (checkpoints, loras, controlnet, upscale_models)
  - `custom_nodes/` - Custom nodes installed
  - Standard ComfyUI directories (input, output, etc.)

## Important Path Notes

**On Pods (current setup)**:
- Network volume mounts at: `/workspace/`
- ComfyUI at: `/workspace/ComfyUI/`
- You run: `./run_gpu.sh`

**On Serverless (new setup)**:
- Network volume mounts at: `/runpod-volume/`
- ComfyUI will be at: `/runpod-volume/ComfyUI/`
- Our `start.sh` handles this automatically

## Required Models on Your Volume

Your workflow needs these files (ensure they exist):

### Checkpoints
- `models/checkpoints/epicrealism_naturalSinRC1VAE.safetensors`

### ControlNet
- `models/controlnet/control_v11f1e_sd15_tile.pth`

### LoRAs
- `models/loras/more_details.safetensors`
- `models/loras/SDXLrender_v2.0.safetensors`

### Upscale Models
- `models/upscale_models/4x_NMKD-Siax_200k.pth`

## Required Custom Nodes

Your workflow uses these custom nodes (must be in `custom_nodes/`):
1. **ComfyUI-TiledDiffusion** - For TiledDiffusion node
2. **ComfyUI-FreeU** - For FreeU_V2 node
3. **ComfyUI-Perturbed-Attention** - For PerturbedAttention node
4. **ComfyUI-AutomaticCFG** - For Automatic CFG node
5. **ComfyUI-FilmGrain** - For FilmGrain node
6. **ComfyUI-Advanced-Schedulers** - For AlignYourStepsScheduler
7. **rgthree-comfy** - For Image Comparer

## Pre-Deployment Checklist

Before deploying to serverless, verify on your current pod:

```bash
# SSH into your pod, then:

# 1. Check models exist
ls -lh /workspace/ComfyUI/models/checkpoints/epicrealism_naturalSinRC1VAE.safetensors
ls -lh /workspace/ComfyUI/models/controlnet/control_v11f1e_sd15_tile.pth
ls -lh /workspace/ComfyUI/models/loras/more_details.safetensors
ls -lh /workspace/ComfyUI/models/loras/SDXLrender_v2.0.safetensors
ls -lh /workspace/ComfyUI/models/upscale_models/4x_NMKD-Siax_200k.pth

# 2. Check custom nodes
ls -lh /workspace/ComfyUI/custom_nodes/ | grep -i "tiled\|freeu\|perturbed\|cfg\|grain\|scheduler\|rgthree"

# 3. Test workflow manually
cd /workspace/ComfyUI
./run_gpu.sh
# Then test your workflow in the UI to ensure it works
```

## Deployment Settings Recommendations

Based on your workflow (upscaling + tiled diffusion):

### GPU Selection
- **Minimum**: RTX 4090 (24GB VRAM)
- **Recommended**: A100 40GB or 80GB for faster processing
- **Budget**: RTX 3090 (may be slower with large upscales)

### Timeout Settings
- **Idle Timeout**: 5 seconds (saves costs)
- **Execution Timeout**: 600-900 seconds (workflow is compute-heavy)
- **Request Timeout**: Match execution timeout

### Worker Count
- **Min Workers**: 0 (scale to zero when idle)
- **Max Workers**: 1-3 depending on expected load
- **Start with**: Min: 0, Max: 1 for testing

### Container Configuration
- **Container Disk**: 10 GB (enough for handler code)
- **Volume Mount**: Attach your network volume (required!)

## Expected Performance

Your workflow includes:
- 4x upscaling
- Tiled diffusion (1024x1024 tiles)
- 30 steps with denoise 0.28
- Multiple LoRAs and processing nodes

**Expected runtime per image**:
- RTX 3090: 90-180 seconds
- RTX 4090: 60-120 seconds
- A100: 40-80 seconds

## Cost Estimates (approximate)

RunPod serverless pricing (varies by GPU availability):
- **RTX 3090**: ~$0.0004-0.0006/sec
- **RTX 4090**: ~$0.0007-0.0010/sec
- **A100 40GB**: ~$0.0012-0.0018/sec

Per image cost (assuming 60s runtime on RTX 4090):
- ~$0.05-0.06 per image

## Testing Strategy

1. **First**: Deploy with RTX 4090
2. **Test**: Single image with test_client.py
3. **Monitor**: Check logs for any errors
4. **Verify**: Output matches local pod results
5. **Optimize**: Adjust GPU type based on performance/cost

## Common Issues & Solutions

### Issue: "Model not found"
**Solution**: Check exact filename and path in workflow_api.json

### Issue: "Custom node failed to load"
**Solution**: Install missing dependencies on network volume

### Issue: "CUDA out of memory"
**Solution**: Use larger GPU (A100 40GB or 80GB)

### Issue: "Execution timeout"
**Solution**: Increase timeout in endpoint settings

### Issue: "Wrong output path"
**Solution**: Verify handler reads from `/runpod-volume/ComfyUI/output/`

## Monitoring

After deployment, monitor:
1. **Build logs** - Ensure Docker builds successfully
2. **Execution logs** - Check ComfyUI starts properly
3. **Response times** - Optimize if too slow
4. **Error rates** - Fix any recurring issues
5. **Costs** - Adjust GPU type and worker count

## Next Steps After Deployment

1. Test with sample image
2. Compare output with local pod results
3. Optimize timeout and worker settings
4. Set up monitoring alerts
5. Document any workflow modifications needed

## Support Resources

- Your network volume ID: [Find in RunPod dashboard]
- RunPod Discord: https://discord.gg/runpod
- ComfyUI Discord: https://discord.gg/comfyui
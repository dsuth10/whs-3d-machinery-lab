# Local TRELLIS.2 forklift calibration

All three runs used the original [768 × 768 RGBA forklift image](../input/forklift.png). The project file and the copy registered with the local ComfyUI server had matching SHA-256 hashes. ComfyUI 0.47.3 ran on an RTX 3080 with 10,240 MiB VRAM. No model downloads, external uploads or cloud jobs were used.

| Run | Start AEST on 12 December 2026 | Execution | Sampled peak GPU use | Exported triangles | GLB size |
| --- | --- | ---: | ---: | ---: | ---: |
| [Shape 512](forklift-shape-512-20261212052209/run.json) | 15:22:10.425 | 19.037 s | 9,159 MiB | 1,383,784 | 24,832,412 bytes |
| [Textured 512, cached shape](forklift-texture-512-20261212052326/run.json) | 15:23:27.521 | 21.566 s | 9,234 MiB | 67,405 | 2,966,280 bytes |
| [Textured 512, reseeded](forklift-texture-512-reseed-20261212052408/run.json) | 15:24:09.526 | 32.563 s | 9,467 MiB | 66,944 | 3,008,652 bytes |

Execution spans the server's start and success events, including GLB export. GPU figures are device-wide samples taken about every two seconds. Peaks between samples are unknown. All three inference runs succeeded on their first submission. The earlier read-only pause occurred before submission. The elevated Herdr server declined shell access, so milestone updates were posted in the active conversation.

## Workflow and cache

The saved API graphs adapt the installed native template `3d_pixal3d_trellis2_image_to_model.json` to TRELLIS.2 INT8 with a 512-pixel crop, 32-voxel structure grid, batch size one and no high-resolution shape cascade. The textured runs target 70,000 triangles and bake 1,024 × 1,024 base colour and packed metallic–roughness textures. The graph uses BiRefNet, DINOv3-L, and the native TRELLIS.2 shape and texture VAEs. Each run folder preserves the submitted prompt, server history, system stats, GPU samples, original export and GLB validation.

- **Shape run.** Structure seed 56 and shape seed 42. No nodes were cached.
- **First textured run.** Structure and shape seeds stayed at 56 and 42. Texture seed 43. History marks nodes 1–19 cached, including both samplers and mesh decode. Its elapsed time measures adding texture and exporting with a cached shape.
- **Reseeded textured run.** Structure, shape and texture seeds are 156, 142 and 143. History marks nodes 1–12, 16–17 and 21 cached. These cover image preparation and conditioning, model loaders, the empty latent and model configuration. Samplers 13, 18 and 23 and their downstream decode and mesh stages ran again. This measures a warm application with fresh sampling.

## Rerun locally

Run the following in Windows PowerShell from the workspace root. Use one ComfyUI operator and run serially. This submits only to the local API. The existing input name is derived from the original file's SHA-256 and matches the recorded runs. Leave that input name in place to give the same server process a chance to reuse upstream cache.

```powershell
$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8189'
$root = '.\tests\trellis'
$workflow = "$root\forklift-texture-512-reseed-20261212052408\workflow-api.json"
$freshSampling = $true
$inputFile = Get-Item -LiteralPath '.\tests\input\forklift.png'
$sha = (Get-FileHash -LiteralPath $inputFile.FullName).Hash.ToLowerInvariant()
if ($sha -ne '339ee844b3f42e522aaefdf12250b4b221c16cf0465e5bb8896e959749c4c3b4') {
    throw 'Forklift input differs from the recorded original.'
}
foreach ($port in @(8188, 8189)) {
    $queue = Invoke-RestMethod "http://127.0.0.1:$port/queue"
    if ($queue.queue_running.Count -or $queue.queue_pending.Count) {
        throw "ComfyUI port $port is busy."
    }
}
$inputName = "whs-forklift-$($sha.Substring(0,16)).png"
$upload = curl.exe --silent --show-error --fail -F "image=@$($inputFile.FullName);filename=$inputName;type=image/png" -F 'type=input' -F 'overwrite=false' "$base/upload/image"
if ($LASTEXITCODE -ne 0) { throw 'Local input registration failed.' }

$payload = Get-Content -LiteralPath $workflow -Raw | ConvertFrom-Json
$tag = 'forklift-local-' + [guid]::NewGuid().ToString('N')
$run = New-Item -ItemType Directory -Path (Join-Path $root $tag)
$payload.client_id = $tag
$payload.prompt.'1'.inputs.image = ($upload | ConvertFrom-Json).name
$payload.prompt.'20'.inputs.filename_prefix = "whs-trellis/$tag"
$payload.extra_data.extra_pnginfo.whs_run = $tag
# Pick unused seeds for another fresh run. Set $freshSampling to $false to keep the recorded seeds.
if ($freshSampling) {
    $payload.prompt.'13'.inputs.seed = 256
    $payload.prompt.'18'.inputs.seed = 242
    if ($payload.prompt.'23') { $payload.prompt.'23'.inputs.seed = 243 }
}

$body = $payload | ConvertTo-Json -Depth 50 -Compress
$body | Set-Content -LiteralPath (Join-Path $run.FullName 'workflow-api.json') -Encoding UTF8
$queue = Invoke-RestMethod "$base/queue"
if ($queue.queue_running.Count -or $queue.queue_pending.Count) { throw 'ComfyUI is busy.' }
$id = (Invoke-RestMethod "$base/prompt" -Method Post -ContentType 'application/json' -Body $body).prompt_id
$id | Set-Content -LiteralPath (Join-Path $run.FullName 'prompt-id.txt')
'aest,gpu_used_mib,gpu_total_mib,gpu_util_percent' |
    Set-Content -LiteralPath (Join-Path $run.FullName 'gpu.csv')
do {
    $now = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(10)).ToString('o')
    $gpu = nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits
    if ($LASTEXITCODE -eq 0 -and $gpu) {
        "$now,$gpu" | Add-Content -LiteralPath (Join-Path $run.FullName 'gpu.csv')
    }
    $history = (Invoke-RestMethod "$base/history/$id").$id
    if (!$history) { Start-Sleep -Seconds 2 }
} until ($history)
$history | ConvertTo-Json -Depth 50 |
    Set-Content -LiteralPath (Join-Path $run.FullName 'history.json') -Encoding UTF8
if ($history.status.status_str -ne 'success') { throw "Prompt $id failed. See history.json." }

$file = $history.outputs.'20'.'3d'[0]
$filename = [uri]::EscapeDataString($file.filename)
$subfolder = [uri]::EscapeDataString($file.subfolder)
$glb = Join-Path $run.FullName $file.filename
Invoke-WebRequest -UseBasicParsing "$base/view?filename=$filename&subfolder=$subfolder&type=output" -OutFile $glb
python .\tests\trellis\verify_glb.py $glb
if ($LASTEXITCODE -ne 0) { throw 'GLB verification failed.' }
$start = $history.status.messages | Where-Object { $_[0] -eq 'execution_start' }
$finish = $history.status.messages | Where-Object { $_[0] -eq 'execution_success' }
$samples = Import-Csv (Join-Path $run.FullName 'gpu.csv')
@{
    stage = $tag
    status = 'success'
    prompt_id = $id
    input_sha256 = $sha
    execution_ms = $finish[1].timestamp - $start[1].timestamp
    sampled_peak_gpu_mib = ($samples | Measure-Object gpu_used_mib -Maximum).Maximum
    glb_sha256 = (Get-FileHash $glb).Hash.ToLowerInvariant()
} | ConvertTo-Json | Set-Content (Join-Path $run.FullName 'run.json') -Encoding UTF8
```

To reproduce the cache comparison, point `$workflow` to the saved shape workflow first and set `$freshSampling` to `$false`. Then use the saved first textured workflow on the same instance with the same option. The script creates a fresh output prefix for each run. Check `execution_cached` in `history.json` to see what this instance actually reused. Subtract its `execution_start` timestamp from `execution_success` to get processing milliseconds. Cache eviction or a server restart can change which stages run. Seed replay preserves settings, with no guarantee of a byte-identical GLB.

## Geometry checks

The workspace-root command `python .\tests\trellis\verify_glb.py <path-to-GLB>` checks the GLB container, mesh buffers, finite positions, vertex bounds, triangle indices, UVs and embedded PNGs. It writes a `glb-validation.json` beside the GLB. The three originals passed. Both textured files have a single UV-mapped primitive with two embedded 1,024 × 1,024 PNGs. All three exports contain one mesh node with no authored part names.

The shape and first textured exports have their longest dimension on Z. The reseeded export has its longest dimension on X. Align the axes and fit the length to 3,830 mm before comparing proportions with the 1,330 mm wide and 2,290 mm high calibration model. See the [visual and scale review](../review/notes.md) for all three exports.

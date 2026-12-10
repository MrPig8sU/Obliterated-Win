# Downloads the GGUF tools from llama.cpp (MIT license) into tools\llama.cpp:
#   convert_hf_to_gguf.py + gguf-py (Python, from the source of the same release) and llama-quantize.exe (CPU build).
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$tag  = 'b13141'   # pinned so the script and the exe always match
$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $root 'tools\llama.cpp'
$tmp  = Join-Path $root 'data\tmp\llamacpp'
if (Test-Path (Join-Path $dest 'bin\llama-quantize.exe')) { Write-Host "GGUF tools already installed ($dest)"; exit 0 }
New-Item -ItemType Directory -Force $tmp, $dest | Out-Null

Write-Host "Downloading llama.cpp $tag (source + Windows tools)..."
$src = Join-Path $tmp 'src.zip'; $bin = Join-Path $tmp 'bin.zip'
Invoke-WebRequest "https://github.com/ggml-org/llama.cpp/archive/refs/tags/$tag.zip" -OutFile $src -UseBasicParsing
Invoke-WebRequest "https://github.com/ggml-org/llama.cpp/releases/download/$tag/llama-$tag-bin-win-cpu-x64.zip" -OutFile $bin -UseBasicParsing

Expand-Archive $src (Join-Path $tmp 'src') -Force
$s = Join-Path $tmp "src\llama.cpp-$tag"
foreach ($item in 'convert_hf_to_gguf.py', 'conversion', 'gguf-py', 'LICENSE') {
    $p = Join-Path $s $item
    if (Test-Path $p) { Copy-Item $p $dest -Recurse -Force }
}
Expand-Archive $bin (Join-Path $tmp 'bin') -Force
New-Item -ItemType Directory -Force (Join-Path $dest 'bin') | Out-Null
Get-ChildItem (Join-Path $tmp 'bin') -Recurse -File | Where-Object { ($_.Name -like '*.dll' -and ($_.Name -notlike '*-impl.dll' -or $_.Name -like 'llama-quantize*')) -or $_.Name -eq 'llama-quantize.exe' } |
    Copy-Item -Destination (Join-Path $dest 'bin') -Force
Remove-Item $tmp -Recurse -Force
if (-not (Test-Path (Join-Path $dest 'bin\llama-quantize.exe'))) { throw 'llama-quantize.exe missing from the download' }
Write-Host "GGUF tools installed in $dest"

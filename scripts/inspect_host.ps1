# PowerShell 7. No saves, installs, service starts or live Blender commands.
[CmdletBinding()]
param(
    [string]$Blender,
    [string]$Python,
    [string]$Project,
    [switch]$Probe
)
$ErrorActionPreference = 'Stop'
$base = 'D:\Blender'
$locations = @(
    "$base\blender.exe", "$base\Blender45\blender-4.5.3-windows-x64\blender.exe",
    "$base\Blender40\blender-4.0.2-windows-x64\blender.exe",
    "$base\Blender36\blender-3.6.5-windows-x64\blender.exe"
)
if ($env:ProgramFiles) {
    $standard = Join-Path $env:ProgramFiles 'Blender Foundation'
    $locations += @(Get-ChildItem -LiteralPath $standard -Directory -Filter 'Blender *' -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending | ForEach-Object {Join-Path $_.FullName 'blender.exe'})
}
if ($env:BLENDER_EXE) { $locations = @($env:BLENDER_EXE) + $locations }
if ($Blender) { $locations = @($Blender) + $locations }
$found = @(foreach ($candidate in ($locations | Select-Object -Unique)) {
    if (Test-Path -LiteralPath $candidate -PathType Leaf) {
        $f = Get-Item -LiteralPath $candidate
        [ordered]@{path=$f.FullName; file_version=$f.VersionInfo.FileVersion}
    }
})
if (!$Blender -and $found.Count) { $Blender = $found[0].path }
if (!$Python) { $Python = $env:BLENDER_QA_PYTHON }
if (!$Python -and (Test-Path -LiteralPath 'D:\Python\.venv\Scripts\python.exe' -PathType Leaf)) {
    $Python = 'D:\Python\.venv\Scripts\python.exe'
}
$cfg = Join-Path $env:APPDATA 'Blender Foundation\Blender'
$profiles = @(foreach ($profileDir in (Get-ChildItem -LiteralPath $cfg -Directory -ErrorAction SilentlyContinue)) {
    if ($profileDir.Name -notmatch '^\d+\.\d+$') { continue }
    $ext = Join-Path $profileDir.FullName 'extensions\user_default'
    $installed = @(foreach ($folder in (Get-ChildItem -LiteralPath $ext -Directory -ErrorAction SilentlyContinue)) {
        $t = Join-Path $folder.FullName 'blender_manifest.toml'
        if (Test-Path -LiteralPath $t -PathType Leaf) {
            $data = Get-Content -LiteralPath $t -Raw -Encoding utf8
            $ver = [regex]::Match($data,'(?m)^version\s*=\s*"([^"]+)"').Groups[1].Value
            "$($folder.Name) $ver"
        }
    })
    $legacy = @(Get-ChildItem -LiteralPath (Join-Path $profileDir.FullName 'scripts\addons') -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notmatch '^(\.|__)' } | ForEach-Object Name)
    [ordered]@{profile=$profileDir.Name; extensions_on_disk=$installed; legacy_on_disk=$legacy}
})
$unity = @('D:\UnityIntl\2021.3.34f1\Editor\Unity.exe','C:\Program Files\Unity 2021.3.34f1\Editor\Unity.exe') |
    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf }
$tools = @(Get-Command python.exe,py.exe,ffmpeg.exe,nvidia-smi.exe -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object Name,Source,@{n='windowsAppsAliasRisk';e={$_.Source -match '\\WindowsApps\\(python|py)\.exe$'}})
$stats = [ordered]@{
    observed=(Get-Date).ToString('o')
    blender_candidates=$found
    blender_processes=@(Get-Process -Name blender -ErrorAction SilentlyContinue | Select-Object Id,Path)
    user_profiles_on_disk=$profiles
    active_session_addons='not inspected'
    python_candidate=$Python
    python_exists=([bool]$Python -and (Test-Path -LiteralPath $Python -PathType Leaf))
    tools=$tools
    unity_candidates=@($unity | Where-Object {$_})
    drives=@(Get-PSDrive -PSProvider FileSystem | Where-Object Name -match '^[A-Z]$' |
        Select-Object Name,@{n='freeGiB';e={if($null -ne $_.Free){[math]::Round($_.Free/1GB,2)}}})
}
if ($Project) {
    $item = Get-Item -LiteralPath $Project
    $stats.project = [ordered]@{path=$item.FullName; modified=$item.LastWriteTime.ToString('o')}
    if (!$item.PSIsContainer) { $stats.project.bytes=$item.Length }
    else {
        $version=Join-Path $item.FullName 'ProjectSettings\ProjectVersion.txt'
        if(Test-Path -LiteralPath $version -PathType Leaf){$stats.project.unity_version=Get-Content -LiteralPath $version -First 1}
        $stats.project.blends_here=@(Get-ChildItem -LiteralPath $item.FullName -File -Filter '*.blend' |
            Sort-Object LastWriteTime -Descending | Select-Object -First 10 Name,Length,LastWriteTime)
    }
}
if ($Probe) {
    # Run only the operator's chosen trusted binaries, not PATH aliases.
    if (!$Blender -or !(Test-Path -LiteralPath $Blender -PathType Leaf)) { throw 'Provide an existing -Blender executable.' }
    $snap = Join-Path $PSScriptRoot 'blend_snapshot.py'
    $lines = & $Blender --background --factory-startup --disable-autoexec --python-exit-code 12 --python $snap -- --host
    $marker = @($lines | Where-Object {$_ -like 'BLENDER_HOST=*'})
    if($LASTEXITCODE -ne 0 -or $marker.Count -ne 1) { throw "Blender probe failed: $($lines | Select-Object -Last 6)" }
    $stats.blender_factory=($marker[0].Substring(13) | ConvertFrom-Json)
    if ($stats.python_exists -and $Python -notmatch '\\WindowsApps\\') {
        $code = 'import importlib.util as u,json,platform;print(json.dumps(dict(version=platform.python_version(),available={k:bool(u.find_spec(k)) for k in ("numpy","scipy","PIL","cv2","trimesh","yaml")})))'
        $result = & $Python -I -B -c $code
        if($LASTEXITCODE -ne 0){throw 'External Python probe failed.'}
        $stats.external_python = $result | ConvertFrom-Json
    }
    $gpu = Join-Path $env:SystemRoot 'System32\nvidia-smi.exe'
    if (Test-Path -LiteralPath $gpu -PathType Leaf) {
        $row = & $gpu '--query-gpu=name,memory.total,memory.free' '--format=csv'
        if ($LASTEXITCODE -eq 0) { $stats.gpu = @($row) }
    }
}
$stats | ConvertTo-Json -Depth 8

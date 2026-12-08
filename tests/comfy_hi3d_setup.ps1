# Guided component consent and recovery without machine changes.
$ErrorActionPreference='Stop'
$scripts=Join-Path $PSScriptRoot '..\installer\windows'
$root=Join-Path ([IO.Path]::GetTempPath()) ('trellis-comfy-'+[Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($root)
try {
 Copy-Item -LiteralPath (Join-Path $scripts 'Install-Components.ps1') -Destination $root
 $stub=@"
function Get-SetupPreflight {
 return @{Gpu=@{Supported=`$true; Status=''; Uuid='GPU-00000000-0000-0000-0000-000000000001'; Profile='fixture'}
 Blender=@{Ready=`$false}; WSL=@{Ready=`$false}}
}
function Get-SetupComfyHi3D([object]`$Gpu) { return @{Supported=`$script:ready; Status='Fixture CUDA unavailable'} }
function Get-SetupComfyTermsHash { return ('A'*64) }
"@
 [IO.File]::WriteAllText((Join-Path $root 'Setup-Preflight.ps1'),$stub)
 . (Join-Path $root 'Install-Components.ps1')
 $script:ready=$true
 $script:installed=$false
 $script:calls=@()
 function Install-GuidedVcRuntime([string]$InstallRoot) {}
 function Invoke-GuidedSetupCommand([string]$Executable,[string[]]$Arguments) {
  if ($Arguments -match 'install_comfy_hi3d\.py$') {
   if ('--accept-model-licenses' -notin $Arguments -or '--gpu-uuid' -notin $Arguments) { throw 'Missing consent or GPU selection' }
   $verify='--verify-only' -in $Arguments
   $script:calls+=@($verify)
   if ($verify -and -not $script:installed) {throw 'fixture runtime not installed'}
   if (-not $verify) {$script:installed=$true}
  }
  if ($Arguments -match '--animations-only') { throw 'Animation downloads were not requested' }
 }
 $receipt=Join-Path $root 'config\component-install.json'
 if ((Invoke-GuidedSetup -InstallRoot $root -RequestedComponents 'comfy-hi3d') -ne 3 -or $script:calls.Count) {throw 'Missing consent did not defer'}
 if ((Invoke-GuidedSetup -InstallRoot $root -RequestedComponents 'comfy-hi3d' -AcceptComfyHi3dModelLicenses) -ne 0) {throw 'Fresh fixture install failed'}
 if (($script:calls -join ',') -ne 'True,False') {throw 'Expected verify first, then installer'}
 if ((Invoke-GuidedSetup -InstallRoot $root -Retry) -ne 0 -or ($script:calls -join ',') -ne 'True,False,True') {throw 'Repair did not reuse the receipt'}
 $script:ready=$false
 if ((Invoke-GuidedSetup -InstallRoot $root -Retry) -ne 3 -or $script:calls.Count -ne 3) {throw 'Unsupported hardware must defer'}
 if ((Invoke-GuidedSetup -InstallRoot $root -Retry -SkipComfyHi3d) -ne 0) {throw 'Explicit opt-out must not block Workshop'}
 $state=Read-GuidedSetupJson $receipt
 if ('comfy-hi3d' -in $state.requested -or -not $state.comfy_hi3d_declined -or -not $script:installed) {throw 'Opt-out should not uninstall existing files'}
 'PASS: fresh selection, explicit consent, repair, hardware deferral and non-destructive opt-out.'
} finally {
 $checked=(Resolve-Path -LiteralPath $root).Path
 if ((Split-Path -Parent $checked) -eq ([IO.Path]::GetTempPath()).TrimEnd('\') -and (Split-Path -Leaf $checked) -match '^trellis-comfy-[a-f0-9]{32}$') {
  Remove-Item -LiteralPath $checked -Recurse -Force
 }
}

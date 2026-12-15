# Copy to env.ps1 (git-ignored), set the three paths, then dot-source it:  . .\env.ps1
$KB = $PSScriptRoot
$env:GTA5_DIR = "C:\path\to\Grand Theft Auto V"          # the legacy (gen8) install: CodeWalker reads this one
$BLENDER = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$env:Path = "$KB\tools\dotnet;$env:Path"                  # a local .NET 8 SDK (dotnet-install.ps1 -Channel 8.0 -InstallDir tools\dotnet)
$env:PYTHONPATH = $null
function partsdump { dotnet "$KB\tools\scripts\partsdump\bin\Release\net8.0\partsdump.dll" @args }
# one-time build:
#   git clone https://github.com/dexyfex/CodeWalker tools\CodeWalker
#   dotnet build tools\scripts\partsdump -c Release -p:CodeWalkerDir=$KB\tools\CodeWalker

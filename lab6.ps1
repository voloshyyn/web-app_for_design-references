param(
    [ValidateSet('lint','glossary','docs','verify-docs','audit-rtm','test','report','package','all')]
    [string]$Action = 'all',
    [int]$Port = 8000
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$candidates = @(
    (Join-Path $PSScriptRoot '.venv/Scripts/python.exe'),
    (Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),
    'python', 'py'
)
$labPython = $null
foreach ($candidate in $candidates) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        try {
            & $candidate -c 'import sys; assert sys.version_info >= (3,13)' 2>$null
            if ($LASTEXITCODE -eq 0) { $labPython = $candidate; break }
        } catch { }
    }
}
if (-not $labPython) { throw 'Install Python 3.13+ for the Lab 6 toolchain and run again.' }

$env:PYTHONPATH = "$(Join-Path $PSScriptRoot '.lab5-deps');$(Join-Path $PSScriptRoot '.lab6-deps')"
$env:PYTHONUTF8 = '1'
$ruffExe = Join-Path $PSScriptRoot '.lab6-deps/bin/ruff.exe'

function Ensure-Lab6Deps {
    & $labPython -c 'import sphinx' 2>$null
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $ruffExe)) {
        & $labPython -m pip install --target .lab6-deps -r requirements-lab6.txt
        if ($LASTEXITCODE -ne 0) { throw 'Lab 6 dependency installation failed.' }
    }
}

function Invoke-Lint {
    Ensure-Lab6Deps
    New-Item -ItemType Directory -Force -Path 'logs' | Out-Null
    & $ruffExe check src --output-format concise | Tee-Object -FilePath 'logs/lab6-lint-after.txt'
    $lintCode = $LASTEXITCODE
    & $ruffExe check src --output-format json | Set-Content -Path 'logs/lab6-lint-after.json' -Encoding UTF8
    if ($lintCode -ne 0) { throw "Ruff lint failed with exit code $lintCode" }
    & $ruffExe format --check src
    if ($LASTEXITCODE -ne 0) { throw 'Ruff formatting check failed.' }
}

function Invoke-Glossary {
    & $labPython -X utf8 scripts/check_glossary.py
    if ($LASTEXITCODE -ne 0) { throw 'Glossary check failed.' }
}

function Invoke-Docs {
    Ensure-Lab6Deps
    & $labPython -X utf8 scripts/generate_api_docs.py
    if ($LASTEXITCODE -ne 0) { throw 'OpenAPI doc generation failed.' }
    & $labPython -X utf8 -m sphinx -W -b html docs/sphinx output/autodoc/html
    if ($LASTEXITCODE -ne 0) { throw 'Sphinx HTML build failed.' }
    & $labPython -X utf8 -m sphinx -W -b singlehtml docs/sphinx output/autodoc/singlehtml
    if ($LASTEXITCODE -ne 0) { throw 'Sphinx singlehtml build failed.' }
    Copy-Item -Force 'output/autodoc/singlehtml/index.html' 'output/autodoc/lab6-autodoc-sphinx.html'
}

function Invoke-VerifyDocs {
    & $labPython -X utf8 scripts/verify_lab6_docs.py
    if ($LASTEXITCODE -ne 0) { throw 'Documentation verification failed.' }
}

function Invoke-AuditRtm {
    & $labPython -X utf8 scripts/audit_traceability.py
    if ($LASTEXITCODE -ne 0) { throw 'Traceability audit failed.' }
}

function Ensure-TestDeps {
    & $labPython -c 'from importlib.util import find_spec; import pytest,jsonschema,yaml,openapi_spec_validator,reportlab; assert find_spec("coverage.__main__")' 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $labPython -m pip install --target .lab5-deps -r requirements-dev.txt
        if ($LASTEXITCODE -ne 0) { throw 'Test dependency installation failed.' }
    }
}

function Invoke-Tests {
    Ensure-TestDeps
    & $labPython -X utf8 scripts/check_lab5.py
    if ($LASTEXITCODE -ne 0) { throw 'Test & coverage verification failed.' }
}

function Invoke-Report {
    & $labPython -X utf8 scripts/report_lab6.py
    if ($LASTEXITCODE -ne 0) { throw 'Lab 6 report generation failed.' }
}

function Invoke-Package {
    New-Item -ItemType Directory -Force -Path 'output' | Out-Null
    Compress-Archive -Path 'src/*.py' -DestinationPath 'output/lab6-src-formatted.zip' -Force
    Compress-Archive -Path 'output/autodoc/html/*' -DestinationPath 'output/autodoc/lab6-autodoc-sphinx.zip' -Force
}

switch ($Action) {
    'lint'        { Invoke-Lint }
    'glossary'    { Invoke-Glossary }
    'docs'        { Invoke-Docs }
    'verify-docs' { Invoke-VerifyDocs }
    'audit-rtm'   { Invoke-AuditRtm }
    'test'        { Invoke-Tests }
    'report'      { Invoke-Report }
    'package'     { Invoke-Package }
    'all' {
        Invoke-Lint
        Invoke-Glossary
        Invoke-Docs
        Ensure-TestDeps
        & $labPython -X utf8 scripts/verify_fault_detection.py
        if ($LASTEXITCODE -ne 0) { throw 'Fault-detection checks failed.' }
        Invoke-Tests
        Invoke-VerifyDocs
        Invoke-AuditRtm
        Invoke-Report
        Invoke-Package
    }
}
exit 0


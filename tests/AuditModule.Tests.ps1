$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Join-Path $here ".."
$modulePath = Join-Path $repoRoot "tools/modules/AuditModule.psm1"
$coreModulePath = Join-Path $repoRoot "tools/modules/Vo3lkrCore.psm1"

Describe "AuditModule" {
    BeforeAll {
        Import-Module $coreModulePath -Force
        Import-Module $modulePath -Force
    }

    It "Should export Invoke-Audit" {
        Get-Command Invoke-Audit -ErrorAction SilentlyContinue | Should Not BeNullOrEmpty
    }

    Context "Invoke-Audit" {
        It "Should pass when environment is correct" {
            $testOut = Join-Path $here "output_audit_test_pester"
            if (Test-Path $testOut) { Remove-Item $testOut -Recurse -Force }

            # Run Audit
            Invoke-Audit -RepoRoot $repoRoot -Out $testOut

            # Check output file
            $summaryPath = Join-Path $testOut "AUDIT_SUMMARY.json"
            Test-Path $summaryPath | Should Be $true

            $jsonContent = Get-Content $summaryPath | Out-String | ConvertFrom-Json
            $jsonContent.status | Should Be "pass"

            # Check specific checks
            $pythonCheck = $jsonContent.checks | Where-Object { $_.name -eq "check_python" }
            $pythonCheck.status | Should Be "ok"
            $pythonCheck.details | Should Match "Python"
        }
    }
}

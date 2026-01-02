function Get-Vo3lkrFolderSpec {
  [CmdletBinding()]
  param()

  return [pscustomobject]@{
    Registers = @(
      @{ Name = "legal_cases" },
      @{ Name = "deadlines" },
      @{ Name = "tasks" }
    )
  }
}

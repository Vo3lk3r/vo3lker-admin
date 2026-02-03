function Get-Vo3lkrFolderSpec {
  [CmdletBinding()]
  param()

  return [pscustomobject]@{
    RootFolders = @(
      "00_CONTEXT",
      "00_INBOX",
      "01_AGENTS",
      "01_SYSTEM",
      "02_CONFIG",
      "02_PROJECTS",
      "03_WORKFLOWS",
      "04_REVIEW_QUEUE",
      "05_OUTPUT",
      "05_SCRIPTS",
      "06_AUTOMATION",
      "07_LOGS"
    )
    SystemSubfolders = @(
      "01_SYSTEM/base",
      "01_SYSTEM/registers",
      "01_SYSTEM/schemas"
    )
    BaseDocs = @(
      "BASE_SYSTEM.md",
      "CONNECTOR_CONFIG.json",
      "KPI.md",
      "ROADMAP.md",
      "WORKFLOWS.md"
    )
    Registers = @(
      @{ Name = "legal_cases" },
      @{ Name = "deadlines" },
      @{ Name = "tasks" },
      @{ Name = "affiliates" },
      @{ Name = "content_queue" },
      @{ Name = "finances" },
      @{ Name = "invoices" },
      @{ Name = "products" }
    )
    BootstrapHint = "vo3lkr.ps1 bootstrap"
  }
}

[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

function Get-Vo3lkrFolderSpec {
  [CmdletBinding()]
  param()

  return [pscustomobject]@{
    RootFolders      = @(
      '00_INBOX',
      '01_SYSTEM',
      '01_ADMIN_BEHOERDEN',
      '02_PROJECTS',
      '03_DOCUMENTS',
      '04_CONTENT',
      '05_PRODUCTS',
      '06_AUTOMATION',
      '07_FINANZEN',
      '08_ASSETS',
      '09_EXPORT'
    )

    SystemSubfolders = @(
      '01_SYSTEM\base',
      '01_SYSTEM\workflows',
      '01_SYSTEM\kpi',
      '01_SYSTEM\legal',
      '01_SYSTEM\monetization',
      '01_SYSTEM\registers',
      '01_SYSTEM\schemas'
    )

    Registers        = @(
      [pscustomobject]@{ Name = 'legal_cases'; Header = 'id,created_at,updated_at,priority,deadline,authority,aktenzeichen,doc_type,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'content_queue'; Header = 'id,created_at,updated_at,priority,due,platform,format,length,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'products'; Header = 'id,created_at,updated_at,version,price,market,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'affiliates'; Header = 'id,created_at,updated_at,network,offer,url,tracking_id,disclosure,status,title,source,artifact_path' }
    )

    SchemaFiles      = @(
      '01_SYSTEM\schemas\legal_cases.schema.json',
      '01_SYSTEM\schemas\content_queue.schema.json',
      '01_SYSTEM\schemas\products.schema.json',
      '01_SYSTEM\schemas\affiliates.schema.json'
    )

    BaseDocs         = @(
      'BASE_SYSTEM.md',
      'ROADMAP.md',
      'WORKFLOWS.md',
      'KPI.md',
      'tasks_backlog.md'
    )

    BootstrapHint    = 'pwsh ./vo3lkr.ps1 bootstrap -Overwrite'
  }
}

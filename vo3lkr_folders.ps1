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
      '01_SYSTEM\templates',
      '01_SYSTEM\templates\legal',
      '01_SYSTEM\registers',
      '01_SYSTEM\schemas'
    )

    Registers        = @(
      [pscustomobject]@{ Name = 'legal_cases'; Header = 'id,created_at,updated_at,priority,deadline,authority,aktenzeichen,doc_type,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'content_queue'; Header = 'id,created_at,updated_at,priority,due,platform,format,length,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'products'; Header = 'id,created_at,updated_at,version,price,market,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'affiliates'; Header = 'id,created_at,updated_at,network,offer,url,tracking_id,disclosure,status,title,source,artifact_path' },
      [pscustomobject]@{ Name = 'finances'; Header = 'finance_id,created_at,effective_date,type,category,amount_eur,counterparty,memo,source_ref,artifact_path,status' },
      [pscustomobject]@{ Name = 'tasks'; Header = 'task_id,created_at,due_date,priority,area,title,status,source_ref,notes' },
      [pscustomobject]@{ Name = 'invoices'; Header = 'invoice_id,created_at,invoice_date,due_date,seller_name,seller_address,buyer_name,buyer_address,line_items_json,subtotal_eur,vat_rate,vat_amount_eur,total_eur,currency,status,artifact_path' },
      [pscustomobject]@{ Name = 'deadlines'; Header = 'deadline_id,created_at,due_date,area,priority,title,source_ref,status,notes' }
    )

    SchemaFiles      = @(
      '01_SYSTEM\schemas\legal_cases.schema.json',
      '01_SYSTEM\schemas\content_queue.schema.json',
      '01_SYSTEM\schemas\products.schema.json',
      '01_SYSTEM\schemas\affiliates.schema.json',
      '01_SYSTEM\schemas\finances.schema.json',
      '01_SYSTEM\schemas\tasks.schema.json',
      '01_SYSTEM\schemas\invoices.schema.json',
      '01_SYSTEM\schemas\deadlines.schema.json'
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

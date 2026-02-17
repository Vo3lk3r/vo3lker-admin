<#
.SYNOPSIS
Create one-click morning digest from overnight autopilot outputs.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$out = Join-Path $RepoRoot "output\autopilot\morning_digest.md"
$overnight = Join-Path $RepoRoot "output\autopilot\overnight_report.json"
$quality = Join-Path $RepoRoot "output\autopilot\quality_regression.json"
$monetization = Join-Path $RepoRoot "output\autopilot\monetization_audit.json"
$conversion = Join-Path $RepoRoot "output\autopilot\conversion_report.json"
$conversionGate = Join-Path $RepoRoot "output\autopilot\conversion_gate.json"
$conversionLive = Join-Path $RepoRoot "output\autopilot\conversion_report_live.json"
$funnelDropoff = Join-Path $RepoRoot "output\autopilot\funnel_dropoff_report.json"
$banditAllocator = Join-Path $RepoRoot "output\autopilot\bandit_allocator.json"
$publishReadiness = Join-Path $RepoRoot "output\autopilot\publish_readiness.json"
$publishReadinessSoft = Join-Path $RepoRoot "output\autopilot\publish_readiness_soft.json"
$winnerPick = Join-Path $RepoRoot "output\autopilot\revenue_winner_pick.json"
$profitDashboard = Join-Path $RepoRoot "output\autopilot\profit_dashboard.json"
$toolingAudit = Join-Path $RepoRoot "output\autopilot\tooling_audit.json"
$liveSignalGate = Join-Path $RepoRoot "output\autopilot\live_signal_gate.json"
$blindspotAudit = Join-Path $RepoRoot "output\autopilot\blindspot_audit.json"
$gateEscalation = Join-Path $RepoRoot "output\autopilot\gate_escalation_report.json"
$gateWeeklyDelta = Join-Path $RepoRoot "output\autopilot\gate_weekly_delta.json"
$cohortReport = Join-Path $RepoRoot "output\autopilot\cohort_report.json"
$trendRadar = Join-Path $RepoRoot "output\autopilot\trend_radar.json"
$narrativeSeries = Join-Path $RepoRoot "output\autopilot\narrative_series.json"
$finalCutGate = Join-Path $RepoRoot "output\autopilot\final_cut_gate.json"
$controlTower16x = Join-Path $RepoRoot "output\autopilot\control_tower_16x.json"
$quarantineRecovery = Join-Path $RepoRoot "output\autopilot\quarantine_recovery.json"
$quarantineTriage = Join-Path $RepoRoot "output\autopilot\quarantine_triage.json"
$weeklyDecision = Join-Path $RepoRoot "output\autopilot\weekly_decision_report.json"
$runtimeBudget = Join-Path $RepoRoot "output\autopilot\runtime_budget_guard.json"
$runtimeCostGuard = Join-Path $RepoRoot "output\autopilot\runtime_cost_guard.json"
$dataContractGuard = Join-Path $RepoRoot "output\autopilot\data_contract_guard.json"
$driftReport = Join-Path $RepoRoot "output\autopilot\drift_report.json"
$dependencyCveScan = Join-Path $RepoRoot "output\autopilot\dependency_cve_scan.json"
$rollbackGuard = Join-Path $RepoRoot "output\autopilot\rollback_guard.json"
$backupRestoreDrill = Join-Path $RepoRoot "output\autopilot\backup_restore_drill.json"
$liveCapturePlan = Join-Path $RepoRoot "output\autopilot\live_capture_plan.json"
$processHygiene = Join-Path $RepoRoot "output\autopilot\process_hygiene.json"
$secretIncident = Join-Path $RepoRoot "output\audit\secret_incident_scan.json"
$latest = Join-Path $RepoRoot "output\autopilot\master\latest.json"
$registry = Join-Path $RepoRoot "output\autopilot\master_runs.jsonl"

$ov = $(if (Test-Path $overnight) { Get-Content $overnight -Raw | ConvertFrom-Json } else { $null })
$q = $(if (Test-Path $quality) { Get-Content $quality -Raw | ConvertFrom-Json } else { $null })
$m = $(if (Test-Path $monetization) { Get-Content $monetization -Raw | ConvertFrom-Json } else { $null })
$c = $(if (Test-Path $conversion) { Get-Content $conversion -Raw | ConvertFrom-Json } else { $null })
$cg = $(if (Test-Path $conversionGate) { Get-Content $conversionGate -Raw | ConvertFrom-Json } else { $null })
$cl = $(if (Test-Path $conversionLive) { Get-Content $conversionLive -Raw | ConvertFrom-Json } else { $null })
$fd = $(if (Test-Path $funnelDropoff) { Get-Content $funnelDropoff -Raw | ConvertFrom-Json } else { $null })
$ba2 = $(if (Test-Path $banditAllocator) { Get-Content $banditAllocator -Raw | ConvertFrom-Json } else { $null })
$pSource = "publish_readiness.json"
$p = $null
if (Test-Path $publishReadinessSoft) {
  $p = Get-Content $publishReadinessSoft -Raw | ConvertFrom-Json
  $pSource = "publish_readiness_soft.json"
}
elseif (Test-Path $publishReadiness) {
  $p = Get-Content $publishReadiness -Raw | ConvertFrom-Json
}
$w = $(if (Test-Path $winnerPick) { Get-Content $winnerPick -Raw | ConvertFrom-Json } else { $null })
$pd = $(if (Test-Path $profitDashboard) { Get-Content $profitDashboard -Raw | ConvertFrom-Json } else { $null })
$ta = $(if (Test-Path $toolingAudit) { Get-Content $toolingAudit -Raw | ConvertFrom-Json } else { $null })
$lg = $(if (Test-Path $liveSignalGate) { Get-Content $liveSignalGate -Raw | ConvertFrom-Json } else { $null })
$ba = $(if (Test-Path $blindspotAudit) { Get-Content $blindspotAudit -Raw | ConvertFrom-Json } else { $null })
$ge = $(if (Test-Path $gateEscalation) { Get-Content $gateEscalation -Raw | ConvertFrom-Json } else { $null })
$gwd = $(if (Test-Path $gateWeeklyDelta) { Get-Content $gateWeeklyDelta -Raw | ConvertFrom-Json } else { $null })
$cohort = $(if (Test-Path $cohortReport) { Get-Content $cohortReport -Raw | ConvertFrom-Json } else { $null })
$tr = $(if (Test-Path $trendRadar) { Get-Content $trendRadar -Raw | ConvertFrom-Json } else { $null })
$ns = $(if (Test-Path $narrativeSeries) { Get-Content $narrativeSeries -Raw | ConvertFrom-Json } else { $null })
$fc = $(if (Test-Path $finalCutGate) { Get-Content $finalCutGate -Raw | ConvertFrom-Json } else { $null })
$ct16 = $(if (Test-Path $controlTower16x) { Get-Content $controlTower16x -Raw | ConvertFrom-Json } else { $null })
$qr = $(if (Test-Path $quarantineRecovery) { Get-Content $quarantineRecovery -Raw | ConvertFrom-Json } else { $null })
$qt = $(if (Test-Path $quarantineTriage) { Get-Content $quarantineTriage -Raw | ConvertFrom-Json } else { $null })
$wd = $(if (Test-Path $weeklyDecision) { Get-Content $weeklyDecision -Raw | ConvertFrom-Json } else { $null })
$rb = $(if (Test-Path $runtimeBudget) { Get-Content $runtimeBudget -Raw | ConvertFrom-Json } else { $null })
$rcg = $(if (Test-Path $runtimeCostGuard) { Get-Content $runtimeCostGuard -Raw | ConvertFrom-Json } else { $null })
$dcg = $(if (Test-Path $dataContractGuard) { Get-Content $dataContractGuard -Raw | ConvertFrom-Json } else { $null })
$dr = $(if (Test-Path $driftReport) { Get-Content $driftReport -Raw | ConvertFrom-Json } else { $null })
$dep = $(if (Test-Path $dependencyCveScan) { Get-Content $dependencyCveScan -Raw | ConvertFrom-Json } else { $null })
$rbg = $(if (Test-Path $rollbackGuard) { Get-Content $rollbackGuard -Raw | ConvertFrom-Json } else { $null })
$brd = $(if (Test-Path $backupRestoreDrill) { Get-Content $backupRestoreDrill -Raw | ConvertFrom-Json } else { $null })
$lcp = $(if (Test-Path $liveCapturePlan) { Get-Content $liveCapturePlan -Raw | ConvertFrom-Json } else { $null })
$ph = $(if (Test-Path $processHygiene) { Get-Content $processHygiene -Raw | ConvertFrom-Json } else { $null })
$si = $(if (Test-Path $secretIncident) { Get-Content $secretIncident -Raw | ConvertFrom-Json } else { $null })
$l = $(if (Test-Path $latest) { Get-Content $latest -Raw | ConvertFrom-Json } else { $null })

if (-not $ov) { $ov = [pscustomobject]@{ latest_run_id = "n/a"; latest_status = "unknown"; ok_steps = 0; failed_steps = 0 } }
if (-not $q) { $q = [pscustomobject]@{ runs = 0; pass_rate = 0; avg_quality_score = 0; degraded = $false; top_fail_reasons = @(); last_run_ids = @() } }
if (-not $m) { $m = [pscustomobject]@{ monetization_readiness = 0; blockers = @("missing_report"); actions = @("run_monetization_audit") } }
if (-not $c) { $c = [pscustomobject]@{ conversion_readiness = 0; clicks = 0; leads = 0; sales = 0; revenue_total = 0; tier_filter = "all"; live_events_total = 0; imported_events_total = 0; synthetic_events_total = 0; actions = @("run_conversion_report") } }
if (-not $cg) { $cg = [pscustomobject]@{ ok = $false; decision = "unknown"; failed_checks = @("missing_conversion_gate"); thresholds = [pscustomobject]@{ min_ready = 85; min_events = 8; min_sales = 2 } } }
if (-not $cl) { $cl = [pscustomobject]@{ conversion_readiness = 0; clicks = 0; leads = 0; sales = 0; events_total = 0 } }
if (-not $fd) { $fd = [pscustomobject]@{ funnel = [pscustomobject]@{ clicks = 0; leads = 0; sales = 0; click_to_lead_rate = 0; lead_to_sale_rate = 0; sale_per_click_rate = 0 }; dropoff = [pscustomobject]@{ click_to_lead = 0; lead_to_sale = 0; dominant_stage = "none" }; reasons = @(); actions = @("generate_funnel_dropoff_report") } }
if (-not $ba2) { $ba2 = [pscustomobject]@{ budget_slots = 0; arms = @(); actions = @("generate_bandit_allocator") } }
if (-not $p) { $p = [pscustomobject]@{ publish_ready_rate = 0; publish_ready_runs = 0; runs_checked = 0; live_ready_rate = 0; live_ready_runs = 0; top_ready_runs = @() } }
if (-not $w) { $w = [pscustomobject]@{ decision = "unknown"; tier_filter = "n/a"; picked = 0; winners = @() } }
if (-not $pd) { $pd = [pscustomobject]@{ conversion_readiness = 0; monetization_readiness = 0; publish_ready_rate = 0; revenue_total = 0 } }
if (-not $ta) { $ta = [pscustomobject]@{ executables = [pscustomobject]@{ ffmpeg = $false }; python_modules = [pscustomobject]@{ yt_dlp = $false; pyloudnorm = $false } } }
if (-not $lg) { $lg = [pscustomobject]@{ ok = $false; live_events = 0; sales = 0; min_live_events = 0; min_live_sales = 0 } }
if (-not $ba) { $ba = [pscustomobject]@{ decision = "unknown"; risk_score = 0; findings_total = 0; high_count = 0; medium_count = 0; low_count = 0; top_actions = @() } }
if (-not $ge) { $ge = [pscustomobject]@{ decision = "unknown"; reason = "missing_report"; current_thresholds = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 }; next_week_thresholds = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 }; current_metrics = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 } } }
if (-not $gwd) { $gwd = [pscustomobject]@{ decision = "unknown"; current_week = "n/a"; delta_vs_previous_week = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 }; current_thresholds = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 }; previous_week_thresholds = [pscustomobject]@{ publish_ready_rate = 0; live_ready_rate = 0 } } }
if (-not $cohort) { $cohort = [pscustomobject]@{ runs = 0; best_style = "unknown"; style_cohorts = @() } }
if (-not $tr) { $tr = [pscustomobject]@{ runs_analyzed = 0; benchmark_titles_analyzed = 0; recommended_next_style = "unknown"; top_shared_benchmark_tokens = @(); actions = @("generate_trend_radar") } }
if (-not $ns) { $ns = [pscustomobject]@{ runs_analyzed = 0; narrative_readiness = 0; decision = "unknown"; actions = @("generate_narrative_series") } }
if (-not $fc) { $fc = [pscustomobject]@{ runs_checked = 0; final_cut_readiness = 0; approval_rate = 0; decision = "unknown"; actions = @("generate_final_cut_gate") } }
if (-not $ct16) { $ct16 = [pscustomobject]@{ runs_analyzed = 0; overall_score = 0; decision = "unknown"; red_sections = @(); yellow_sections = @(); actions = @("generate_control_tower_16x") } }
if (-not $qr) { $qr = [pscustomobject]@{ attempted = 0; recovered = 0; remaining_quarantine_runs = 0; status = "unknown"; attempts = @() } }
if (-not $qt) { $qt = [pscustomobject]@{ quarantine_runs = 0; top_failure_checks = @() } }
if (-not $wd) { $wd = [pscustomobject]@{ decision = "unknown"; actions = @("generate_weekly_decision_report") } }
if (-not $rb) { $rb = [pscustomobject]@{ status = "unknown"; total_duration_sec = 0; failed_steps = 0; violations = @() } }
if (-not $rcg) { $rcg = [pscustomobject]@{ status = "unknown"; estimated_cost = 0; violations = @() } }
if (-not $dcg) { $dcg = [pscustomobject]@{ status = "unknown"; files_checked = 0; files_failed = 0 } }
if (-not $dr) { $dr = [pscustomobject]@{ decision = "unknown"; alerts = @(); delta = [pscustomobject]@{ fail_rate = 0; avg_failed_steps = 0 } } }
if (-not $dep) { $dep = [pscustomobject]@{ status = "unknown"; findings = @(); pip_audit = [pscustomobject]@{ available = $false; vulns_total = 0 } } }
if (-not $rbg) { $rbg = [pscustomobject]@{ rollback_required = $false; reasons = @(); recommended_mode = "daily" } }
if (-not $brd) { $brd = [pscustomobject]@{ status = "unknown"; backup_archives_found = 0; findings = @() } }
if (-not $lcp) { $lcp = [pscustomobject]@{ status = "unknown"; need_events = 0; need_sales = 0; candidate_runs = @(); commands = @() } }
if (-not $ph) { $ph = [pscustomobject]@{ status = "unknown"; stale_lock = $false; orphan_processes = 0; cleaned_processes = 0; actions = @("run_autopilot_watchdog") } }
if (-not $si) { $si = [pscustomobject]@{ status = "unknown"; files_with_findings = 0; severity_counts = [pscustomobject]@{ critical = 0; high = 0; medium = 0; low = 0 } } }
if (-not $l) { $l = [pscustomobject]@{ run_id = "n/a"; mode = "unknown"; status = "unknown"; recommendation = "inspect_latest_summary" } }

$transcriptionDetails = @($p.details)
$transcriptionTotal = $transcriptionDetails.Count
$transcriptionOk = @($transcriptionDetails | Where-Object { $_.checks -and $_.checks.transcript_provider_ok -eq $true }).Count
$transcriptionWhisper = @($transcriptionDetails | Where-Object { [string]$_.transcript_provider_used -eq "whisper" }).Count
$transcriptionVosk = @($transcriptionDetails | Where-Object { [string]$_.transcript_provider_used -eq "vosk" }).Count
$transcriptionFallbackScript = @($transcriptionDetails | Where-Object { [string]$_.transcript_provider_state -eq "fallback_script_timing" }).Count
$transcriptionMismatch = @($transcriptionDetails | Where-Object { [string]$_.transcript_provider_state -eq "provider_mismatch" }).Count
$transcriptionSoftFailed = @($transcriptionDetails | Where-Object { $_.checks -and $_.checks.transcript_soft_failed -eq $true }).Count
$transcriptionHealth = [pscustomobject]@{
  runs = $transcriptionTotal
  ok_runs = $transcriptionOk
  ok_rate = $(if ($transcriptionTotal -gt 0) { [math]::Round($transcriptionOk / $transcriptionTotal, 3) } else { 0.0 })
  whisper_runs = $transcriptionWhisper
  vosk_runs = $transcriptionVosk
  fallback_script_runs = $transcriptionFallbackScript
  provider_mismatch_runs = $transcriptionMismatch
  soft_failed_runs = $transcriptionSoftFailed
}
$history = @()
if (Test-Path $registry) {
  $history = Get-Content $registry | Where-Object { $_.Trim() } | ForEach-Object {
    try { $_ | ConvertFrom-Json } catch { $null }
  } | Where-Object { $_ -ne $null }
}

$failStreak = 0
foreach ($run in ($history | Sort-Object started_at -Descending)) {
  if ($run.status -eq "ok") { break }
  $failStreak++
}

$lastGood = $history | Sort-Object started_at -Descending | Where-Object { $_.status -eq "ok" } | Select-Object -First 1
$topStepFails = @{}
foreach ($run in $history) {
  $runInOptimization = $false
  if ($run.PSObject.Properties['optimization_mode'] -and $run.optimization_mode -and $run.optimization_mode.PSObject.Properties['enabled']) {
    $runInOptimization = [bool]$run.optimization_mode.enabled
  }
  foreach ($step in @($run.steps)) {
    if ($step.status -ne "ok") {
      $name = [string]$step.name
      if ([string]::IsNullOrWhiteSpace($name)) { continue }
      if ($name -like "*_skipped") { continue }
      if ($runInOptimization -and $name -eq "live_signal_gate") { continue }
      if (-not $topStepFails.ContainsKey($name)) { $topStepFails[$name] = 0 }
      $topStepFails[$name]++
    }
  }
}
$topFailList = $topStepFails.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 5 | ForEach-Object {
  "$($_.Key):$($_.Value)"
}
$nextActions = @()
if ($l.status -ne "ok") { $nextActions += "run_recovery_mode" }
if ($q.degraded -eq $true) { $nextActions += "reduce_batch_limit_and_retest" }
if ($failStreak -ge 2) { $nextActions += "investigate_fail_streak_before_night_run" }
if ($m.monetization_readiness -lt 85) { $nextActions += "raise_monetization_readiness_to_85_plus" }
if ($m.blockers -contains "utm_links_coverage_below_80pct") { $nextActions += "increase_utm_link_coverage_in_recent_runs" }
if ($c.conversion_readiness -lt 80) { $nextActions += "increase_real_conversion_events_tracking" }
if ($cg.ok -ne $true) { $nextActions += "fix_conversion_gate_failures_before_scaling" }
if ($fd.dropoff.dominant_stage -eq "click_to_lead") { $nextActions += "fix_click_to_lead_dropoff_with_cta_and_landing_alignment" }
if ($fd.dropoff.dominant_stage -eq "lead_to_sale") { $nextActions += "fix_lead_to_sale_dropoff_with_offer_clarity_and_urgency" }
if ($c.live_events_total -lt 5) { $nextActions += "collect_more_live_events_before_scaling" }
if ($p.publish_ready_rate -lt 0.7) { $nextActions += "raise_publish_readiness_to_70pct_plus" }
if ($transcriptionHealth.ok_rate -lt 0.8) { $nextActions += "raise_transcription_health_to_80pct_plus" }
if ($transcriptionHealth.provider_mismatch_runs -gt 0) { $nextActions += "fix_transcript_provider_mismatch_in_recent_runs" }
if ($ta.python_modules.pyloudnorm -ne $true) { $nextActions += "install_pyloudnorm_for_audio_precision" }
if ($lg.ok -ne $true -and $lg.decision -ne "skipped_block_scale") { $nextActions += "live_signal_gate_blocked_collect_verified_live_events" }
if ($ba.decision -eq "block_scale") { $nextActions += "blindspot_audit_blocks_scaling_fix_high_severity_findings" }
if ([int]$qr.remaining_quarantine_runs -gt 0 -and [string]$qr.status -ne "ok") { $nextActions += "run_quarantine_recovery_with_higher_limit" }
if ($ph.status -ne "ok" -or $ph.stale_lock -eq $true -or [int]$ph.orphan_processes -gt 0) { $nextActions += "run_autopilot_watchdog_and_cleanup_orphans" }
if ($si.status -ne "pass") { $nextActions += "resolve_secret_incident_findings_before_scale" }
if ($dcg.status -ne "pass") { $nextActions += "fix_data_contract_guard_failures" }
if ($dr.decision -eq "alert") { $nextActions += "investigate_drift_alert_and_reduce_limit" }
if ($dep.status -ne "pass") { $nextActions += "resolve_dependency_or_cve_findings" }
if ($rbg.rollback_required -eq $true) { $nextActions += "apply_rollback_plan_and_run_recovery" }
if ($ge.decision -eq "escalate_next_week") { $nextActions += "prepare_next_week_gate_hardening" }
if ($gwd.decision -eq "raise_next_week_thresholds") { $nextActions += "apply_weekly_gate_threshold_increase" }
if ($ba2.arms -and $ba2.arms.Count -gt 0) { $nextActions += "execute_bandit_top_arms_in_next_batch" }
if ($ba2.blocked_arm_ids -and $ba2.blocked_arm_ids.Count -gt 0) { $nextActions += "review_and_unblock_bandit_arms_with_override_drift" }
if ($tr.recommended_next_style -and $tr.recommended_next_style -ne "unknown") { $nextActions += "seed_topics_for_trend_style:$($tr.recommended_next_style)" }
if ($ns.decision -eq "optimize") { $nextActions += "raise_narrative_readiness_to_80_plus" }
if ($fc.decision -eq "block") { $nextActions += "complete_human_final_cut_approvals" }
if ($ct16.decision -eq "optimize_first") { $nextActions += "control_tower_16x_blocks_scaling_fix_red_sections" }
if ($nextActions.Count -eq 0) { $nextActions = @("continue_daily", "review_thumbnail_experiment", "schedule_batch_window") }
while ($nextActions.Count -lt 3) { $nextActions += "monitor_and_continue" }

$fastestCashflowPath = "push_winner_style_and_track_live_events_daily"
if ($ba2.arms -and $ba2.arms.Count -gt 0) {
  $topArm = $ba2.arms[0]
  $fastestCashflowPath = "scale_arm:$($topArm.arm_id) style:$($topArm.style) hook:'$($topArm.hook_prefix)' slots:$($topArm.allocated_slots)"
}
elseif ($cohort.best_style -and $cohort.best_style -ne "unknown") {
  $fastestCashflowPath = "scale_style:$($cohort.best_style) with CTA alignment and live event capture"
}
elseif ($w.decision -eq "scale_top_winners" -and $w.winners -and $w.winners.Count -gt 0) {
  $top = $w.winners[0]
  $fastestCashflowPath = "scale_run:$($top.run_id) style:$($top.style) via description+pin CTA"
}
$stabilityPath = "keep_batch_with_watchdog_and_publish_gates"
if ($ph.status -ne "ok" -or $qt.quarantine_runs -gt 0 -or $cg.ok -ne $true) {
  $stabilityPath = "run_qa_only_then_batch_limit_1_until_all_gates_green"
}
if ($ba2.blocked_arm_ids -and $ba2.blocked_arm_ids.Count -gt 0) {
  $stabilityPath = "unblock_arms_before_scale"
  $l.recommendation = "guard_intervention_required"
}

$md = @"
# Morning Digest
- generated: $(Get-Date -Format o)
- latest_run: $($l.run_id)
- latest_mode: $($l.mode)
- latest_status: $($l.status)
- recommendation: $($l.recommendation)

## Overnight
- run_id: $($ov.latest_run_id)
- status: $($ov.latest_status)
- ok_steps: $($ov.ok_steps)
- failed_steps: $($ov.failed_steps)

## Quality
- runs: $($q.runs)
- pass_rate: $($q.pass_rate)
- avg_quality_score: $($q.avg_quality_score)
- degraded: $($q.degraded)
- top_fail_reasons: $($q.top_fail_reasons -join ', ')
- last_run_ids: $($q.last_run_ids -join ', ')

## Monetization
- readiness: $($m.monetization_readiness)/100
- blockers: $($m.blockers -join ', ')
- top_actions: $($m.actions -join '; ')

## Conversion
- readiness: $($c.conversion_readiness)/100
- clicks/leads/sales: $($c.clicks)/$($c.leads)/$($c.sales)
- revenue_total: $($c.revenue_total)
- tier_filter: $($c.tier_filter)
- live/imported/synthetic events: $($c.live_events_total)/$($c.imported_events_total)/$($c.synthetic_events_total)
- top_actions: $($c.actions -join '; ')

## Conversion Gate
- ok: $($cg.ok)
- decision: $($cg.decision)
- failed_checks: $($cg.failed_checks -join ', ')
- thresholds ready/events/sales: $($cg.thresholds.min_ready)/$($cg.thresholds.min_events)/$($cg.thresholds.min_sales)

## Conversion Live
- readiness: $($cl.conversion_readiness)/100
- clicks/leads/sales: $($cl.clicks)/$($cl.leads)/$($cl.sales)
- events_total: $($cl.events_total)

## Funnel Dropoff
- dominant_stage: $($fd.dropoff.dominant_stage)
- dropoff click_to_lead: $($fd.dropoff.click_to_lead)
- dropoff lead_to_sale: $($fd.dropoff.lead_to_sale)
- likely_reasons: $($fd.reasons -join ', ')
- top_actions: $($fd.actions -join '; ')

## Bandit Allocator
- budget_slots: $($ba2.budget_slots)
- top_arm: $($ba2.arms[0].arm_id)
- top_arm_slots: $($ba2.arms[0].allocated_slots)
- top_arm_style: $($ba2.arms[0].style)
- top_arm_hook: $($ba2.arms[0].hook_prefix)
- blocked_arms: $($ba2.blocked_arm_ids -join ', ')
- actions: $($ba2.actions -join '; ')

## Bandit Guard
- blocked_arm_count: $($ba2.blocked_arm_ids.Count)
- guard_min_history: $($ba2.override_guard.min_history_for_block)
- guard_block_fail_rate: $($ba2.override_guard.block_fail_rate)
- blocked_arm_ids: $($ba2.blocked_arm_ids -join ', ')

## Publish Readiness
- source: $pSource
- ready_rate: $($p.publish_ready_rate)
- ready_runs: $($p.publish_ready_runs)/$($p.runs_checked)
- live_ready_rate: $($p.live_ready_rate)
- live_ready_runs: $($p.live_ready_runs)/$($p.runs_checked)
- top_ready_runs: $($p.top_ready_runs -join ', ')

## Transcription Health
- runs: $($transcriptionHealth.runs)
- ok_rate: $($transcriptionHealth.ok_rate)
- whisper/vosk: $($transcriptionHealth.whisper_runs)/$($transcriptionHealth.vosk_runs)
- fallback_script_runs: $($transcriptionHealth.fallback_script_runs)
- provider_mismatch_runs: $($transcriptionHealth.provider_mismatch_runs)
- soft_failed_runs: $($transcriptionHealth.soft_failed_runs)

## Revenue Winner Pick
- decision: $($w.decision)
- tier_filter: $($w.tier_filter)
- picked: $($w.picked)
- top_winner_run_ids: $($w.winners.run_id -join ', ')

## Live Signal Gate
- ok: $($lg.ok)
- decision: $($lg.decision)
- reason: $($lg.reason)
- live_events: $($lg.live_events)
- sales: $($lg.sales)
- threshold(events/sales): $($lg.min_live_events)/$($lg.min_live_sales)

## Blindspot Audit
- decision: $($ba.decision)
- risk_score: $($ba.risk_score)
- findings_total: $($ba.findings_total)
- high/medium/low: $($ba.high_count)/$($ba.medium_count)/$($ba.low_count)
- top_actions: $($ba.top_actions -join '; ')

## Gate Escalation
- decision: $($ge.decision)
- reason: $($ge.reason)
- current publish/live: $($ge.current_thresholds.publish_ready_rate)/$($ge.current_thresholds.live_ready_rate)
- next week publish/live: $($ge.next_week_thresholds.publish_ready_rate)/$($ge.next_week_thresholds.live_ready_rate)
- metrics publish/live: $($ge.current_metrics.publish_ready_rate)/$($ge.current_metrics.live_ready_rate)

## Gate Weekly Delta
- decision: $($gwd.decision)
- current_week: $($gwd.current_week)
- delta publish/live: $($gwd.delta_vs_previous_week.publish_ready_rate)/$($gwd.delta_vs_previous_week.live_ready_rate)
- current publish/live: $($gwd.current_thresholds.publish_ready_rate)/$($gwd.current_thresholds.live_ready_rate)
- previous publish/live: $($gwd.previous_week_thresholds.publish_ready_rate)/$($gwd.previous_week_thresholds.live_ready_rate)

## Cohort Report
- runs: $($cohort.runs)
- best_style: $($cohort.best_style)

## Trend Radar
- runs_analyzed: $($tr.runs_analyzed)
- benchmark_titles_analyzed: $($tr.benchmark_titles_analyzed)
- recommended_next_style: $($tr.recommended_next_style)
- top_shared_tokens: $((@($tr.top_shared_benchmark_tokens | Select-Object -First 5 | ForEach-Object { $_.token })) -join ', ')
- actions: $($tr.actions -join '; ')

## Narrative Series
- runs_analyzed: $($ns.runs_analyzed)
- narrative_readiness: $($ns.narrative_readiness)
- decision: $($ns.decision)
- actions: $($ns.actions -join '; ')

## Final Cut Gate
- runs_checked: $($fc.runs_checked)
- final_cut_readiness: $($fc.final_cut_readiness)
- approval_rate: $($fc.approval_rate)
- decision: $($fc.decision)
- actions: $($fc.actions -join '; ')

## Control Tower 16x
- runs_analyzed: $($ct16.runs_analyzed)
- overall_score: $($ct16.overall_score)
- decision: $($ct16.decision)
- red_sections: $($ct16.red_sections -join ', ')
- yellow_sections: $($ct16.yellow_sections -join ', ')
- actions: $($ct16.actions -join '; ')

## Quarantine Triage
- quarantine_runs: $($qt.quarantine_runs)
- top_fail_checks: $($qt.top_failure_checks.check -join ', ')

## Quarantine Recovery
- attempted: $($qr.attempted)
- recovered: $($qr.recovered)
- remaining: $($qr.remaining_quarantine_runs)
- status: $($qr.status)

## Weekly Decision
- decision: $($wd.decision)
- actions: $($wd.actions -join '; ')

## Runtime Budget Guard
- status: $($rb.status)
- total_duration_sec: $($rb.total_duration_sec)
- failed_steps: $($rb.failed_steps)
- violations: $($rb.violations -join ', ')

## Runtime Cost Guard
- status: $($rcg.status)
- estimated_cost: $($rcg.estimated_cost)
- violations: $($rcg.violations -join ', ')

## Data Contract Guard
- status: $($dcg.status)
- files_checked: $($dcg.files_checked)
- files_failed: $($dcg.files_failed)

## Drift Report
- decision: $($dr.decision)
- alerts: $($dr.alerts -join ', ')
- delta_fail_rate: $($dr.delta.fail_rate)
- delta_avg_failed_steps: $($dr.delta.avg_failed_steps)

## Dependency CVE Scan
- status: $($dep.status)
- findings: $($dep.findings -join ', ')
- pip_audit_available: $($dep.pip_audit.available)
- pip_audit_vulns_total: $($dep.pip_audit.vulns_total)

## Rollback Guard
- rollback_required: $($rbg.rollback_required)
- recommended_mode: $($rbg.recommended_mode)
- reasons: $($rbg.reasons -join ', ')

## Backup Restore Drill
- status: $($brd.status)
- backup_archives_found: $($brd.backup_archives_found)
- findings: $($brd.findings -join ', ')

## Process Hygiene
- status: $($ph.status)
- stale_lock: $($ph.stale_lock)
- orphan_processes: $($ph.orphan_processes)
- cleaned_processes: $($ph.cleaned_processes)
- actions: $($ph.actions -join '; ')

## Secret Incident Scan
- status: $($si.status)
- files_with_findings: $($si.files_with_findings)
- severity critical/high/medium/low: $($si.severity_counts.critical)/$($si.severity_counts.high)/$($si.severity_counts.medium)/$($si.severity_counts.low)

## Live Capture Plan
- status: $($lcp.status)
- need_events/sales: $($lcp.need_events)/$($lcp.need_sales)
- candidate_runs: $($lcp.candidate_runs -join ', ')
- first_command: $($lcp.commands | Select-Object -First 1)

## Profit Dashboard
- conversion_readiness: $($pd.conversion_readiness)/100
- monetization_readiness: $($pd.monetization_readiness)/100
- publish_ready_rate: $($pd.publish_ready_rate)
- revenue_total: $($pd.revenue_total)

## Cashflow Path
- fastest_cashflow_path: $fastestCashflowPath
- stability_path: $stabilityPath

## Tooling
- ffmpeg_in_path: $($ta.executables.ffmpeg)
- yt_dlp_module: $($ta.python_modules.yt_dlp)
- pyloudnorm_module: $($ta.python_modules.pyloudnorm)

## Stability
- fail_streak: $failStreak
- last_good_run: $($lastGood.run_id)
- top_step_failures: $($topFailList -join ', ')

## Next 3 Actions
- 1) $($nextActions[0])
- 2) $($nextActions[1])
- 3) $($nextActions[2])
"@

Set-Content -LiteralPath $out -Value $md -Encoding utf8
Write-Host "morning_digest=$out"

#!/usr/bin/env pwsh
# Vo3lk3r Secret-Gate (no leaks)
$ErrorActionPreference = "Stop"

# Block if secrets folder or env files are staged
$staged = (git diff --cached --name-only) -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" }

$blockedDirs = @("01_SYSTEM/SECRETS/")

foreach($f in $staged){
  $normalized = $f.Replace("\","/")
  foreach($bd in $blockedDirs){
    if($normalized.StartsWith($bd)){
      Write-Host "BLOCKED: Staged file in secrets path -> $f" -ForegroundColor Red
      exit 1
    }
  }

  # Block .env files in any nested path by basename.
  $leaf = Split-Path -Leaf $normalized
  if($leaf -match '^\.env(\..+)?$'){
    Write-Host "BLOCKED: Env file staged -> $f" -ForegroundColor Red
    exit 1
  }
}

# Optional: basic secret pattern scan only in added staged lines (no printing values).
$diff = git diff --cached --patch --no-color --unified=0
$patterns = @(
  # All patterns built from fragments so this hook file itself is not flagged.
  # sk- requires 20+ alphanumeric chars after to avoid matching risk-/task-/disk-
  ("s" + "k-[A-Za-z0-9]{20,}"),
  ("g" + "hp_"),
  ("github" + "_pat_"),
  ("-----BEGIN " + "PRIVATE KEY-----"),
  ("x" + "oxb-"),
  ("AK" + "IA")
)

foreach($line in ($diff -split "`r?`n")){
  if(-not $line.StartsWith("+") -or $line.StartsWith("+++")){ continue }
  $added = $line.Substring(1)
  foreach($p in $patterns){
    if($added -match [regex]::Escape($p)){
      Write-Host "BLOCKED: Secret pattern detected in added staged line -> $p (value not shown)" -ForegroundColor Red
      exit 1
    }
  }
}

exit 0

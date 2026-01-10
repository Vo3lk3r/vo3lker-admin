# Metrics Dashboard

Static dashboard for nightly evaluation trends. Built from the nightly trend issue (label "nightly-trend").

## Local run

1. Generate JSON dataset:

   python tools/update_metrics_dashboard.py

2. Open the dashboard:

- Open docs/metrics-dashboard/index.html in your browser

## Data source

- Primary: Trend issue with label "nightly-trend" (optionally specify TREND_ISSUE_NUMBER env).
- Fields (per row):
  - date (YYYY-MM-DD)
  - semantic_mode (fallback | azure | unknown)
  - dataset_type (artifactless | artifactbased | mixed | unknown)
  - overall_pass_rate (ratio 0..1, supports percentage input like "33.3%")
  - fail_count (int)
  - data_integrity_skipped (int, optional)
  - data_integrity_counted (int, optional)
  - dataset_count (int, optional)
  - alert (bool; true if "ALERT" or "🔴" appears in the row)

## KPI definitions

- overall_pass_rate = pass_like_counted / total_counted
  - counted excludes skipped / n/a entries.

## Pages deployment

This dashboard is deployed via GitHub Pages workflow (eval-dashboard.yml).
- No repo writes or commits; the workflow only uploads and deploys artifacts.
- No secrets required; uses the standard GITHUB_TOKEN for API calls.
- Parser is defensive: on parse issues or API errors it emits an empty dataset and exits 0.

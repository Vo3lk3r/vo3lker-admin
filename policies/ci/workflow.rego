package vo3lkr.workflow

# Require checkout step in every job.
deny[msg] {
  some job_name
  job := input.jobs[job_name]
  not has_checkout(job.steps)
  msg := sprintf("job '%s' is missing actions/checkout step", [job_name])
}

# Require timeout-minutes for every job.
deny[msg] {
  some job_name
  job := input.jobs[job_name]
  not job["timeout-minutes"]
  msg := sprintf("job '%s' is missing timeout-minutes", [job_name])
}

has_checkout(steps) {
  some i
  step := steps[i]
  startswith(step.uses, "actions/checkout@")
}

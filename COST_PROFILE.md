# Cost Profile & Optimization

## Cost Drivers
1. **Azure OpenAI (Claude Sonnet 4)**
   - **Context**: Semantic Quality Evaluation.
   - **Volume**: ~50 queries per `verify` run.
   - **Cost/Run**: ~$0.50 - $1.00 (estimated without caching).
   - **Risk**: High token usage on large log outputs.

2. **Compute (Local)**
   - **Context**: Automation scripts, standard evaluators.
   - **Cost**: Negligible (local execution).

## Optimization Strategy

### 1. Caching (Implemented)
- **Semantic Cache**: Reduces repetitive AI calls.
- **Expected Savings**: >80% on re-runs.
- **Status**: ✅ Active

### 2. Token Budgeting (Implemented)
- **Truncation**: Inputs capped at 2000 chars (~500-800 tokens).
- **Logging**: Token usage logged per query.
- **Governance**: Warning if input tokens > 3000.
- **Status**: ✅ Active

### 3. Execution Policy
- **Core Mode**: Run cheap evaluators (Integrity, Step Accuracy) first.
- **Full Mode**: Run Semantic Evaluator only when needed (`--full`).

## Budget Thresholds
| Metric | Threshold | Action |
|--------|-----------|--------|
| Input Tokens / Query | 3000 | Warn (Partial Pass) |
| Total Tokens / Run | 100k | Alert |
| Cost / Run | $2.00 | Alert |

## Monitoring
- **Logs**: Check `Token Usage` entries in console output.
- **Report**: `evaluation_summary.json` contains token metrics.

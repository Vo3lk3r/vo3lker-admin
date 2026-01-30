# Caching Strategy

## Overview
To optimize costs and latency, we implement a multi-layer caching strategy for the vo3lkr automation framework.

## Layers

### 1. Hash Cache (File-Level)
- **Target**: Input files and intermediate artifacts.
- **Mechanism**: `src/hash_cache.py`
- **Key**: SHA256 of file content.
- **Storage**: `.cache/hash_cache.json`
- **Impact**: Skips reprocessing of unchanged files (Automation Agent).

### 2. Semantic Cache (AI-Level)
- **Target**: AI Evaluation Results (SemanticQualityEvaluator).
- **Mechanism**: `src/semantic_cache.py`
- **Key**: `SHA256(CommandType + ExitCode + Status + TruncatedOutput)`
- **Storage**: `.cache/semantic_cache.json`
- **Policy**:
  - **TTL**: Infinite (invalidated by code changes or manual clearing).
  - **Eviction**: LRU (Max 1000 entries).
  - **Truncation**: Output samples > 2000 chars are truncated before hashing to improve hit rates for large logs.
- **Impact**: Reduces AI API calls by ~80% for regression testing (re-running verify on same code).

## Implementation Details

### Semantic Cache Key Generation
```python
key = sha256(f"{command}|{exit_code}|{status}|{output[:2000]}")
```

### Usage in Evaluation
```python
# Check Cache
if self.cache:
    key = self.cache.generate_key(...)
    if result := self.cache.get(key):
        return result

# ... Call AI ...

# Update Cache
if self.cache:
    self.cache.put(key, result)
```

## Maintenance
- **Clear Cache**: `Remove-Item .cache/*.json`
- **Version Control**: Cache files are git-ignored.

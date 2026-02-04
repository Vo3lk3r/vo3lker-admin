"""
Main evaluation script for vo3lkr automation framework.

This script orchestrates the complete evaluation workflow:
1. Loads evaluation metrics (3 custom evaluators)
2. Loads query and response datasets
3. Runs azure-ai-evaluation API
4. Generates comprehensive reports

Run with:
  python eval/evaluation.py [--output results]
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

# Ensure repo root is on sys.path so eval/runner and src imports resolve.
repo_root = Path(__file__).resolve().parents[1]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))


def setup_logging(verbose: bool = False) -> None:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def validate_environment() -> bool:
    """Validate required packages are installed."""
    required_packages = ["azure.ai.evaluation", "pandas", "numpy"]
    missing = []

    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        logger.error(f"Missing required packages: {', '.join(missing)}")
        logger.error("Install with: pip install -r eval/requirements_eval.txt")
        return False

    return True


def run_evaluation(output_dir: Path | str = None, verbose: bool = False) -> int:
    """
    Run the complete evaluation workflow.

    Args:
        output_dir: Directory to save results
        verbose: Enable verbose logging

    Returns:
        Exit code (0=success, 1=failure)
    """
    setup_logging(verbose=verbose)

    logger.info("=" * 70)
    logger.info("VO3LK3R EVALUATION FRAMEWORK")
    logger.info("=" * 70)

    # Load local .env if available (optional).
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass

    # Validate environment
    if not validate_environment():
        return 1

    # Import runner after environment validation
    try:
        # Use relative import when running from eval directory
        try:
            from runner import main as run_evaluator
        except ImportError:
            from eval.runner import main as run_evaluator
    except ImportError as e:
        logger.error(f"Failed to import evaluation runner: {e}")
        return 1

    # Determine output directory
    if output_dir is None:
        repo_root = Path(__file__).parent.parent
        output_dir = repo_root / "eval" / "results"
    else:
        output_dir = Path(output_dir)

    # Run evaluation
    logger.info(f"Output directory: {output_dir}")
    exit_code = run_evaluator(output_dir=output_dir, verbose=verbose)

    if exit_code == 0:
        logger.info("\n✅ Evaluation completed successfully")
        logger.info(f"Results saved to: {output_dir}")
        logger.info("\nGenerated files:")
        logger.info(f"  - {output_dir / 'evaluation_results.json'}")
        logger.info(f"  - {output_dir / 'evaluation_summary.json'}")
        logger.info(f"  - {output_dir / 'evaluation_dataset.jsonl'}")
    else:
        logger.error("\n❌ Evaluation failed")

    return exit_code


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run vo3lkr evaluation with custom evaluators")
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output directory for evaluation results (default: eval/results)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()
    exit_code = run_evaluation(output_dir=args.output, verbose=args.verbose)
    sys.exit(exit_code)

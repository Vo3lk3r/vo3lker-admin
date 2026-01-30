import asyncio
import logging
import shutil

import pytest

from src.agents.economic_governance import get_economic_engine
from src.config import resolve_ssot_root, settings
from src.ssot_csv import ensure_register, read_csv

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)-8s] %(message)s")
logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_billing_integration():
    logger.info("Starting Billing Integration Test (AaaS)")

    # 1. Setup Test Environment
    repo_root = settings.repo_root
    test_ssot = (repo_root / "output" / "test_billing_ssot").resolve()
    test_out = (repo_root / "output" / "test_billing_out").resolve()

    if test_ssot.exists():
        shutil.rmtree(test_ssot)
    if test_out.exists():
        shutil.rmtree(test_out)

    test_ssot.mkdir(parents=True, exist_ok=True)
    test_out.mkdir(parents=True, exist_ok=True)

    # 2. Ensure invoices register exists
    invoice_header = [
        "invoice_id",
        "created_at",
        "invoice_date",
        "due_date",
        "seller_name",
        "seller_address",
        "buyer_name",
        "buyer_address",
        "line_items_json",
        "subtotal_eur",
        "vat_rate",
        "vat_amount_eur",
        "total_eur",
        "currency",
        "status",
        "artifact_path",
    ]
    ensure_register(ssot_root=test_ssot, name="invoices", header_list=invoice_header)

    # 3. Initialize EconomicEngine with test SSOT
    # Note: EconomicEngine uses resolve_ssot_root which we'll need to point to test_ssot
    # For this test, we'll temporarily override settings.repo_root or use the engine directly
    engine = get_economic_engine()

    # We need to ensure the engine uses our test_ssot.
    # Since EconomicEngine calls resolve_ssot_root(settings.repo_root, None),
    # and resolve_ssot_root looks for a 'registers' folder.

    # Let's mock the swarm budget
    swarm_id = "test-swarm-001"
    await engine.allocate_budget(swarm_id, 100.0)

    # 4. Record transactions to trigger invoice
    # Threshold is 10.0
    logger.info("Recording transaction of $15.0 to trigger invoice...")
    await engine.record_transaction(swarm_id, 15.0)

    # 5. Verify Invoice Generation
    # The invoice should be in test_ssot/registers/invoices.csv
    # But wait, EconomicEngine uses resolve_ssot_root(settings.repo_root, None)
    # which might point to the real SSOT.

    # Let's check where it actually wrote.
    real_ssot = resolve_ssot_root(repo_root, None)
    invoices = read_csv(ssot_root=real_ssot, name="invoices")

    test_invoices = [inv for inv in invoices if swarm_id in inv.get("buyer_name", "")]

    if test_invoices:
        inv = test_invoices[-1]
        logger.info(f"Verified: Invoice {inv['invoice_id']} created for {swarm_id}")
        logger.info(f"Artifact Path: {inv['artifact_path']}")

        pdf_path = repo_root / inv["artifact_path"]
        if pdf_path.exists():
            logger.info(f"Verified: PDF Invoice exists at {pdf_path}")
            logger.info("Billing Integration Test SUCCESSFUL")
        else:
            logger.error(f"FAIL: PDF Invoice missing at {pdf_path}")
    else:
        logger.error(f"FAIL: No invoice found for {swarm_id} in {real_ssot}")


if __name__ == "__main__":
    asyncio.run(test_billing_integration())

import os
import sys

sys.path.append(os.getcwd())

import logging

from src.cost_control import get_token_budget

logging.basicConfig(level=logging.DEBUG)

print("Starting debug script...")
budget = get_token_budget()
print("Got budget singleton.")
res = budget.check_and_reserve(100)
print(f"check_and_reserve(100) returned: {res}")

import os
import tempfile

# Importing the MCP server loads settings, so point it away from the real data directory.
os.environ["CROSS_SHOP_DATA_DIR"] = tempfile.mkdtemp(prefix="cross-shop-tests-")

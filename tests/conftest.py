"""Set the environment before any bot module is imported.

The bot reads its configuration at import time. Loading ``.env`` is disabled so
that a developer's real tokens never reach the test process.
"""

import os

os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ.setdefault("GAME", "mkworld")
# 4 is valid for both games (MK8DX starts at 4)
os.environ["CURRENT_SEASON_MKWORLD"] = "4"
os.environ["CURRENT_SEASON_MK8DX"] = "4"
os.environ["WEBSITE_URL"] = "https://lounge.example.test"
os.environ["MKCentral_Site_URL"] = "https://mkcentral.example.test"
os.environ["Mods_Role_ID"] = "1,2"

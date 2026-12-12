import os

# Tests talk to mock APIs: never read or write the recorded-answer cache.
os.environ["A11Y_LLM_CACHE"] = "off"

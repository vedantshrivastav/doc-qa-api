from dotenv import load_dotenv

# Runs once, before any other file in the app package is imported,
# so every module can read its settings with os.getenv().
load_dotenv()

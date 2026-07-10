import os
from pathlib import Path

TEST_DB = Path('/tmp/packia_pytest.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DATABASE_URL'] = f'sqlite:///{TEST_DB}'
os.environ['APP_MODE'] = 'test'
os.environ['LLM_PROVIDER'] = 'mock'

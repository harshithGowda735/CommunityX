import asyncio
from pathlib import Path

from dotenv import load_dotenv
from brain import main


if __name__ == "__main__":
    _env_parents = Path(__file__).resolve().parents
    if len(_env_parents) > 2 and (_env_parents[2] / ".env").exists():
        load_dotenv(_env_parents[2] / ".env")
    else:
        load_dotenv()
    asyncio.run(main())


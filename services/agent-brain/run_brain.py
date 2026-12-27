import asyncio
from pathlib import Path

from dotenv import load_dotenv
from brain import main


if __name__ == "__main__":
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    asyncio.run(main())


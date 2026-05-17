from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv(ROOT_DIR / ".env")

from clients.astra_client import AstraClient
from clients.supabase_client import SupabaseClient
from settings import get_settings
from utils.errors import MCPServerError


def print_ok(label: str, detail: str) -> None:
    print(f"[OK] {label}: {detail}")


def print_error(label: str, detail: str) -> None:
    print(f"[ERROR] {label}: {detail}")


async def main() -> int:
    settings = get_settings()
    supabase_client = SupabaseClient()
    astra_client = AstraClient()

    exit_code = 0

    try:
        await supabase_client.health()
        print_ok("supabase.rest", "REST endpoint reachable")
    except Exception as exc:
        exit_code = 1
        print_error("supabase.rest", str(exc))

    if settings.SUPABASE_DEFECTS_TABLE:
        try:
            rows = await supabase_client.select(
                table=settings.SUPABASE_DEFECTS_TABLE,
                limit=3,
            )
            print_ok(
                "supabase.table_sample",
                f"Read {len(rows)} rows from {settings.SUPABASE_DEFECTS_TABLE}",
            )
        except MCPServerError as exc:
            exit_code = 1
            print_error("supabase.table_sample", f"{exc.code} - {exc.message}")
        except Exception as exc:
            exit_code = 1
            print_error("supabase.table_sample", str(exc))

    try:
        collections = await astra_client.list_collections()
        print_ok("astra.collections", f"Collection listing OK ({len(collections)} collections)")
    except Exception as exc:
        exit_code = 1
        print_error("astra.collections", str(exc))

    test_collection = getattr(settings, "ASTRA_DB_TEST_COLLECTION", "")
    if test_collection:
        document_id = "mcp-server-connectivity-test"
        try:
            await astra_client.insert_one(
                collection=test_collection,
                document={
                    "_id": document_id,
                    "source_id": "connectivity-test",
                    "content": "connectivity test document",
                    "metadata": {"origin": "scripts/test_connections.py"},
                },
            )
            print_ok("astra.crud.insert", "insert OK")
            await astra_client.update_one(
                collection=test_collection,
                filter={"_id": document_id},
                update={"$set": {"content": "updated connectivity test document"}},
            )
            print_ok("astra.crud.update", "update OK")
            found = await astra_client.find_one(
                collection=test_collection,
                filter={"_id": document_id},
            )
            print_ok("astra.crud.find_one", "find_one OK" if found else "find_one returned no document")
            await astra_client.delete_one(
                collection=test_collection,
                filter={"_id": document_id},
            )
            print_ok("astra.crud.delete", "delete OK")
        except Exception as exc:
            exit_code = 1
            print_error("astra.crud", str(exc))

    return exit_code


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

# Made with Bob

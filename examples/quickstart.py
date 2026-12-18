"""Save a project decision, then find it with a question in other words.

    pip install memorysync
    export MEMORYSYNC_API_KEY=ms_...
    python examples/quickstart.py

Create the key in the MemorySync dashboard with a project selected.
"""

import os

from memorysync import MemorySyncClient

with MemorySyncClient(
    api_key=os.environ["MEMORYSYNC_API_KEY"],
    base_url=os.environ.get("MEMORYSYNC_API_URL", "https://api.memorysync.io"),
    end_user_id=os.environ.get("MEMORYSYNC_USER_ID", "default-user"),
) as client:
    saved = client.add(
        "Forms in this project use Next.js Server Actions, never custom API routes.",
        source="cursor-starter",
    )
    # A save is skipped when MemorySync already knows the fact, so running this
    # twice does not store it twice.
    print("Saved:", getattr(saved, "text", None) or f"skipped ({saved.reason})")

    question = "How do we handle form submissions?"
    print("Asked:", question)
    for memory in client.query(question, k=3).memories:
        print("  -", memory.text)

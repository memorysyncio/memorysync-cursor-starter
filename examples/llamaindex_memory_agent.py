"""Use each customer's memories as a LlamaIndex retriever.

    pip install llamaindex-memorysync
    export MEMORYSYNC_API_KEY=ms_...
    python examples/llamaindex_memory_agent.py

The retriever is a regular LlamaIndex BaseRetriever, so it also works in a
RetrieverQueryEngine or as a RetrieverTool for an agent.

Guide: https://docs.memorysync.io/guides/llamaindex
"""

import time

from llamaindex_memorysync import MemorySyncRetriever, save_turn

save_turn(user_id="customer-7", user="We run Kubernetes on AWS and every release starts as a 5% canary.")
save_turn(user_id="customer-8", user="We deploy to Google Cloud Run straight from the main branch.")

# Facts are extracted in the background.
time.sleep(10)

# The same question, asked for two customers. Each one gets only their own facts.
for customer in ("customer-7", "customer-8"):
    print(customer)
    for node in MemorySyncRetriever(user_id=customer, similarity_top_k=3).retrieve("How do we deploy?"):
        print("  -", node.text)

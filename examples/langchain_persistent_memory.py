"""Give a LangChain agent memory that outlives the conversation.

    pip install langchain-memorysync
    export MEMORYSYNC_API_KEY=ms_...
    python examples/langchain_persistent_memory.py

This calls the tools directly, so it runs without a model. To let an agent decide
when to use them, pass the same list to it:

    from langchain.agents import create_agent

    agent = create_agent(model, tools=tools)

Guide: https://docs.memorysync.io/guides/langchain
"""

from langchain_memorysync import create_memorysync_tools

# One end user per customer. Memories are stored and searched for this one only.
tools = create_memorysync_tools(end_user_id="customer-7")
by_name = {tool.name: tool for tool in tools}

print(by_name["add_memory"].invoke({"text": "The team uses FastAPI with async SQLAlchemy and PostgreSQL."}))
print(by_name["search_memory"].invoke({"query": "Which database library should the new service use?"}))

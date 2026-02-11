from deepagents import create_deep_agent
from dotenv import load_dotenv
from src.tavily_client.tavily_search import tavily_client
from src.sandbox_tools.sandbox_executor import AgentSandboxBackend

from langchain_openai import AzureChatOpenAI
import prompts.system_prompt as prompts
from agentic_sandbox import SandboxClient
import os
from langchain_core.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

# Add checkpointer and memory imports - use simpler memory for now
from langgraph.checkpoint.memory import MemorySaver
# from langgraph.checkpoint.sqlite import SqliteSaver  # Comment out for now
# import sqlite3

load_dotenv(verbose=True)

model = AzureChatOpenAI(
    azure_endpoint="https://ap-azureopenai.openai.azure.com/",
    azure_deployment="gpt-4.1-mini",
    api_key=os.getenv("AZURE_OPENAI_API_KEY_NEW"),
    api_version="2024-12-01-preview",
    temperature=0.3,
    max_tokens=32768,
    top_p=0.4,
)


def chat_loop(agent, thread_id="deepagents-session-1"):
    """Interactive chat loop with persistent memory and error handling"""
    print("=== DeepAgents Chat Interface with Memory ===")
    print(f"🧠 Using persistent memory with thread ID: {thread_id}")
    print("Type 'quit' or 'exit' to end the conversation")
    print("Type 'memory' to see conversation history")
    print("Type 'clear' to clear conversation memory\n")

    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()

            if user_input.lower() in ['quit', 'exit']:
                print("Goodbye!")
                break

            if user_input.lower() == 'memory':
                print("📝 Conversation memory is preserved across sessions")
                continue

            if user_input.lower() == 'clear':
                # Create new thread ID to effectively clear memory
                import time
                new_thread_id = f"deepagents-session-{int(time.time())}"
                print(f"🧠 Memory cleared. New thread ID: {new_thread_id}")
                thread_id = new_thread_id
                continue

            if not user_input:
                continue

            print("\nAgent: ", end="", flush=True)

            # Use config with thread_id for persistent memory
            config = {
                "configurable": {"thread_id": thread_id},
                "callbacks": [StreamingStdOutCallbackHandler()]
            }

            # Stream the response with memory
            final_result = None
            for chunk in agent.stream(
                    {"messages": [{"role": "user", "content": user_input}]},
                    config=config
            ):
                final_result = chunk

            print("\n" + "=" * 50 + "\n")

        except KeyboardInterrupt:
            print("\n\nChat interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\nError occurred: {e}")
            print("Let's try again...\n")
            continue

def main():
    # Initialize checkpointer for persistent memory - use simple memory for now
    checkpointer = MemorySaver()

    with SandboxClient(
            template_name="python-sandbox-template",
            #api_url="http://a57df50f7c29d42ca9bffe65253d10fd-1916436441.us-east-1.elb.amazonaws.com",
            namespace="default",
            #gateway_ready_timeout=180,
            port_forward_ready_timeout=180
    ) as sb:
        backend = AgentSandboxBackend(sb)

        # Create agent with checkpointer and memory
        agent = create_deep_agent(
            tools=[
                tavily_client.search,
            ],
            system_prompt=prompts.SYSTEM_PROMPT,
            model=model,
            backend=backend,
            #checkpointer=checkpointer,  # Add persistent memory
        )

        # Use a consistent thread_id for conversation continuity
        thread_id = "deepagents-session-5"
        config = {
            "configurable": {"thread_id": thread_id},
            "callbacks": [StreamingStdOutCallbackHandler()]
        }

        print(f"🧠 Using in-memory storage with thread ID: {thread_id}")
        print(f"💾 Memory will persist during this session only")

        # Option to use interactive chat or run a specific prompt
        use_chat = os.getenv("USE_CHAT", "false").lower() == "true"

        if use_chat:
            chat_loop(agent, thread_id)
        else:
            result = agent.invoke(
                {"messages": [{"role": "user", "content": prompts.USER_PROMPT}]}

            )
            print("Final Agent Response:\n", result["messages"][-1].content)



if __name__ == "__main__":
    main()
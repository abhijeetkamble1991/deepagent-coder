from deepagents import create_deep_agent
from dotenv import load_dotenv
from src.tavily_client.tavily_search import tavily_client
from src.sandbox_tools.sandbox_executor import AgentSandboxBackend, create_sandbox_tool

from langchain_openai import AzureChatOpenAI
import prompts.system_prompt as prompts
from agentic_sandbox import SandboxClient
import os
from langchain_core.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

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


def chat_loop(agent):
    """Interactive chat loop with error handling"""
    print("=== DeepAgents Chat Interface ===")
    print("Type 'quit' or 'exit' to end the conversation\n")

    conversation_history = []

    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()

            if user_input.lower() in ['quit', 'exit']:
                print("Goodbye!")
                break

            if not user_input:
                continue

            # Add user message to history
            conversation_history.append({"role": "user", "content": user_input})

            print("\nAgent: ", end="", flush=True)

            # Stream the response
            final_result = None
            for chunk in agent.stream(
                    {"messages": conversation_history},
                    config={"callbacks": [StreamingStdOutCallbackHandler()]}
            ):
                final_result = chunk
            # Add assistant response to history
            if final_result and "messages" in final_result:
                assistant_message = final_result["messages"][-1].content
                conversation_history.append({"role": "assistant", "content": assistant_message})

            print("\n" + "=" * 50 + "\n")

        except KeyboardInterrupt:
            print("\n\nChat interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\nError occurred: {e}")
            print("Let's try again...\n")
            continue

def main():
    with SandboxClient(
            template_name="python-sandbox-template",
            #api_url="http://a57df50f7c29d42ca9bffe65253d10fd-1916436441.us-east-1.elb.amazonaws.com",
            namespace="default",
            #gateway_ready_timeout=180
            port_forward_ready_timeout=120
    ) as sb:
        backend = AgentSandboxBackend(sb)
        sandbox_tool = create_sandbox_tool(backend)
        # Create agent with both search and sandbox tools
        agent = create_deep_agent(
            tools=[
                tavily_client.search,
                sandbox_tool
                #create sandbox tool
            ],
            system_prompt=prompts.SYSTEM_PROMPT,
            model=model,
            backend=backend,
        )
        chat_loop(agent)
        # final_result = None
        # # Use .stream() to see the agent's thoughts and actions in real-time.
        # for chunk in agent.stream(
        #     {"messages": [{"role": "user", "content": prompts.USER_PROMPT}]},
        #     config={"callbacks": [StreamingStdOutCallbackHandler()]}
        # ):
        #     # The last chunk contains the final state.
        #     final_result = chunk
        #
        # if final_result and "messages" in final_result:
        #     print("\n--- Final Agent Output ---")
        #     print(final_result["messages"][-1].content)



if __name__ == "__main__":
    main()
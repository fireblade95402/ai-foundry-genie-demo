# Before running the sample:
#    pip install --pre azure-ai-projects>=2.0.0b1
#    pip install azure-identity

import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, MCPTool


load_dotenv()

user_endpoint = os.getenv("user_endpoint")
if not user_endpoint:
    raise ValueError("Environment variable 'user_endpoint' is not set. Please set it before running the script.")
print(f"user_endpoint: {user_endpoint}")

model_deployment_name = os.getenv("model_deployment")
if not model_deployment_name:
    raise ValueError("Environment variable 'model_deployment' is not set. Please set it before running the script.")
print(f"model_deployment_name: {model_deployment_name}")

agent_name = "test-agent-two-tools"

instructions = "You are an AI agent that helps answer questions on weather. Always use the attached MCP tool to look up relevant documentation before answering. If the conversation_id is empty, don't pass the field. "


project_client = AIProjectClient(
    endpoint=user_endpoint,
    credential=DefaultAzureCredential(),
)

# Creates an agent, bumps the agent version if parameters have changed
agent = project_client.agents.create_version(  
    agent_name=agent_name,
    definition=PromptAgentDefinition(
            model=model_deployment_name,
            instructions=instructions,
            tools=[
                MCPTool(
                    server_label="AzureDatabricksGenie-1",
                    server_url="https://adb-1956163287278406.6.azuredatabricks.net/api/2.0/mcp/genie/01f0d032a8b9111a951b0259dca2f17e",
                    project_connection_id="AzureDatabricksGenie",
                    require_approval="never" 
                ),
                MCPTool(
                    server_label="AzureDatabricksGenie02",
                    server_url="https://adb-1956163287278406.6.azuredatabricks.net/api/2.0/mcp/genie/01f0d032a8b9111a951b0259dca2f17e",
                    project_connection_id="AzureDatabricksGenie",
                    require_approval="never" 
                )
            ]
        )
)

openai_client = project_client.get_openai_client()

# # Reference the agent to get a response
# response = openai_client.responses.create(
#     input=[{"role": "user", "content": "Tell me a one line story"}],
#     extra_body={"agent": {"name": agent.name, "type": "agent_reference"}},
# )

# print(f"Response output: {response.output_text}")



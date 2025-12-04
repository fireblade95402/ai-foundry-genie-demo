# Copyright (c) Microsoft. All rights reserved.
"""Foundry-based genie agent for Agent Framework Debug UI.

This agent uses Azure AI Foundry with Azure CLI authentication.
Make sure to run 'az login' before starting devui.
"""

import os
from dotenv import load_dotenv
from typing import Annotated

from agent_framework import ChatAgent
from agent_framework.azure import AzureAIClient
#from agent_framework.tools import MCPTool
from azure.identity.aio import AzureCliCredential
from pydantic import Field
from azure.ai.projects.models import PromptAgentDefinition, MCPTool

load_dotenv()


# Agent instance following Agent Framework conventions
#Print the user_endpoint and model_deployment_name for verification
print("User Endpoint:", os.environ.get("user_endpoint"))
print("Model Deployment Name:", os.environ.get("model_deployment"))

#create a tool object using a tool in  ai foundry. The example below uses an MCP Genie tool from the foundry sdk. Need it to work here.
# tool =  MCPTool(
#         server_label="AzureDatabricksGenie-1",
#         server_url="https://adb-1956163287278406.6.azuredatabricks.net/api/2.0/mcp/genie/01f0d032a8b9111a951b0259dca2f17e",
#         project_connection_id="AzureDatabricksGenie",
#         require_approval="never" 
#     )
tool =  MCPTool(
        server_label="AzureDatabricksGenie-1",
        server_url="https://adb-1956163287278406.6.azuredatabricks.net/api/2.0/mcp/genie/01f0d032a8b9111a951b0259dca2f17e",
        project_connection_id="AzureDatabricksGenie",
        require_approval="never" 
    )





agent = ChatAgent(
    name="FoundryGenie",
    chat_client=AzureAIClient(
        project_endpoint=os.environ.get("user_endpoint"),
        model_deployment_name=os.environ.get("model_deployment"),
        async_credential=AzureCliCredential(),
    ),
    instructions="""
You are an AI agent that helps answer questions on weather. 
Always use the attached MCP tool to look up relevant documentation before answering. 
If the conversation_id is empty, don't pass the field.
    """,
    tools=[tool],
)


def main():
    """Launch the Foundry Genie agent in DevUI."""
    import logging

    from agent_framework.devui import serve

    # Setup logging
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger(__name__)

    logger.info("Starting Foundry Genie Agent")
    logger.info("Available at: http://localhost:8090")
    logger.info("Entity ID: agent_FoundryGenieAgent")
    logger.info("Note: Make sure 'az login' has been run for authentication")

    # Launch server with the agent
    serve(entities=[agent], port=8090, auto_open=True)


if __name__ == "__main__":
    main()
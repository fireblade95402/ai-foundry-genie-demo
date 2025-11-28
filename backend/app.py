"""
Consumer Intelligence Portal Backend - AI-Powered Analytics Platform

This Flask application provides an AI agent interface for consumer goods manufacturers
to analyze market data, customer insights, and product performance.

Features:
- Microsoft Entra ID authentication via MSAL
- AI Foundry agent with Databricks Genie integration
- Session management
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import time
import json
import uuid as uuid_lib
from dotenv import load_dotenv
from databricks.sdk import WorkspaceClient
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from databricks_ai_bridge.genie import Genie, GenieResponse
from azure.ai.agents.models import FunctionTool, ToolSet
from typing import Any, Callable, Set

# Load environment variables from the backend directory
# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, '.env')
load_dotenv(ENV_PATH)

print(f"🔍 Loading .env from: {ENV_PATH}")
print(f"🔍 AI_FOUNDRY_ENDPOINT: {os.getenv('AI_FOUNDRY_ENDPOINT')}")
print(f"🔍 FOUNDRY_DATABRICKS_CONNECTION_NAME: {os.getenv('FOUNDRY_DATABRICKS_CONNECTION_NAME')}")

# Set Databricks SDK metadata
os.environ["DATABRICKS_SDK_UPSTREAM"] = "AzureAIFoundry"
os.environ["DATABRICKS_SDK_UPSTREAM_VERSION"] = "1.0.0"

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)  # Enable CORS for frontend requests

# Configuration
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.secret_key = SECRET_KEY

# Azure AI Foundry Configuration
FOUNDRY_PROJECT_ENDPOINT = os.getenv('AI_FOUNDRY_ENDPOINT')
FOUNDRY_DATABRICKS_CONNECTION_NAME = os.getenv('FOUNDRY_DATABRICKS_CONNECTION_NAME')
MODEL_DEPLOYMENT_NAME = os.getenv('MODEL_DEPLOYMENT_NAME', 'gpt-4o')

print(f"🔍 FOUNDRY_PROJECT_ENDPOINT variable: {FOUNDRY_PROJECT_ENDPOINT}")
print(f"🔍 FOUNDRY_DATABRICKS_CONNECTION_NAME variable: {FOUNDRY_DATABRICKS_CONNECTION_NAME}")
print(f"🔍 MODEL_DEPLOYMENT_NAME variable: {MODEL_DEPLOYMENT_NAME}")

# Databricks Entra ID audience scope
DATABRICKS_ENTRA_ID_AUDIENCE_SCOPE = "2ff814a6-3304-4ab8-85cb-cd0e6f879c1d/.default"

# Store for active sessions (in production, use a database)
active_sessions = {}

# Global AI Foundry client and Genie instances
project_client = None
toolset = None
credential = None
# Dictionary to store multiple Genie connections: {connection_name: {connection, space_id}}
genie_connections = {}


def genie_to_object(genie_response: GenieResponse) -> dict:
    """Convert Genie response to dictionary"""
    query = genie_response.query
    result = genie_response.result
    description = genie_response.description
    return {"query": query, "result": result, "description": description}


# Thread-local storage for current session context
from threading import local
thread_local = local()

def create_ask_genie_function(connection_name: str, connection_info: dict):
    """
    Factory function to create a Genie query function for a specific connection.
    """
    def ask_genie_func(questions) -> str:
        """
        Ask Genie a question using a specific Databricks connection.
        This function is dynamically created for each Genie connection.
        """
        global credential
        
        session_id = getattr(thread_local, 'current_session_id', None)
        user_token = None
        
        if session_id and session_id in active_sessions:
            user_token = active_sessions[session_id].get('user_token')
        
        print(f"🔮 ask_genie called for '{connection_name}' with question: {questions}")
        
        try:
            # Use user token if available, otherwise fall back to service account
            if user_token:
                print(f"👤 Using user's MSAL token for Databricks authentication")
                databricks_token = user_token
            else:
                print(f"🔧 Using service account token for Databricks authentication")
                databricks_token = credential.get_token(DATABRICKS_ENTRA_ID_AUDIENCE_SCOPE).token
            
            os.environ["DATABRICKS_HOST"] = connection_info['connection'].target
            os.environ["DATABRICKS_TOKEN"] = databricks_token
            
            # Initialize Genie with the appropriate token
            genie = Genie(connection_info['space_id'])
            print(f"✅ Genie initialized for '{connection_name}', sending question...")
            
            genie_response = genie.ask_question(questions)
            result = json.dumps(genie_to_object(genie_response))
            print(f"✅ Genie response received from '{connection_name}': {result[:200]}...")
            return result
        except Exception as e:
            error_msg = f"Error calling Genie '{connection_name}': {str(e)}"
            print(f"❌ {error_msg}")
            return json.dumps({"error": error_msg, "query": questions, "connection": connection_name})
    
    # Set function name and docstring dynamically
    ask_genie_func.__name__ = f"ask_genie_{connection_name}"
    ask_genie_func.__doc__ = f"""Query Databricks Genie workspace.
    Connection: {connection_info.get('full_name', connection_name)}
    Use this function to get data from the {connection_name} workspace.
    :param questions: The question to ask Genie
    :return: JSON response with query results
    """
    
    return ask_genie_func


def initialize_ai_foundry():
    """Initialize AI Foundry project client and load all Databricks Genie connections"""
    global project_client, toolset, credential, genie_connections
    
    if not FOUNDRY_PROJECT_ENDPOINT:
        print("⚠️ AI_FOUNDRY_ENDPOINT not configured. AI agent will not be available.")
        return False
    
    try:
        print("🔧 Initializing AI Foundry client...")
        credential = DefaultAzureCredential(exclude_interactive_browser_credential=False, exclude_shared_token_cache_credential=False)
        
        project_client = AIProjectClient(
            FOUNDRY_PROJECT_ENDPOINT,
            credential
        )
        print(f"✅ AI Project client created for: {FOUNDRY_PROJECT_ENDPOINT}")
        
        # Get all connections and filter for Genie connections
        print("🔍 Searching for Genie connections...")
        all_connections = project_client.connections.list()
        
        genie_count = 0
        for conn in all_connections:
            if conn.metadata.get('azure_databricks_connection_type') == 'genie':
                space_id = conn.metadata.get('genie_space_id')
                # Create short alias: genie_workspace1, genie_workspace2, etc.
                alias = f"workspace_{genie_count + 1}"
                genie_connections[alias] = {
                    'connection': conn,
                    'space_id': space_id,
                    'full_name': conn.name
                }
                print(f"✅ Found Genie connection '{conn.name}' → alias: '{alias}' (space: {space_id})")
                genie_count += 1
        
        if genie_count == 0:
            print("⚠️ No Genie connections found in AI Foundry project")
            return False
        
        print(f"✅ Loaded {genie_count} Genie connection(s)")
        
        # Set up toolset with a function for each Genie connection
        toolset = ToolSet()
        genie_functions = set()
        
        for alias, conn_info in genie_connections.items():
            genie_func = create_ask_genie_function(alias, conn_info)
            genie_functions.add(genie_func)
            print(f"✅ Created function: {genie_func.__name__}")
        
        functions = FunctionTool(functions=genie_functions)
        toolset.add(functions)
        print(f"✅ Toolset configured with {len(genie_functions)} Genie function(s)")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize AI Foundry: {e}")
        import traceback
        traceback.print_exc()
        return False


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages from the frontend"""
    try:
        data = request.json
        user_message = data.get('message')
        session_id = data.get('session_id', 'default')
        user_token = data.get('user_token')
        
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        print(f"📨 Received message: {user_message}")
        print(f"🆔 Session: {session_id}")
        
        # Check if AI Foundry is initialized
        if not project_client or len(genie_connections) == 0:
            return jsonify({
                'error': 'AI agent not configured. Please set AI_FOUNDRY_ENDPOINT in backend/.env and ensure Genie connections exist in AI Foundry'
            }), 500
        
        # Create or get thread for this session
        if session_id not in active_sessions:
            thread = project_client.agents.threads.create()
            active_sessions[session_id] = {
                'thread_id': thread.id,
                'created_at': time.time(),
                'user_token': user_token
            }
            print(f"📝 Created new thread: {thread.id}")
        else:
            # Update user token in case it was refreshed
            active_sessions[session_id]['user_token'] = user_token
        
        thread_id = active_sessions[session_id]['thread_id']
        
        # Enable auto function calls
        project_client.agents.enable_auto_function_calls(toolset)
        
        # Build dynamic instructions based on available Genie connections
        genie_list = "\n".join([f"- ask_genie_{alias}(): {conn_info.get('full_name', alias)} (space: {conn_info['space_id']})" 
                                 for alias, conn_info in genie_connections.items()])
        
        instructions = f"""You are an AI assistant with access to Databricks data warehouses through multiple Genie connections.

Available Genie functions:
{genie_list}

IMPORTANT: For ANY question about data, catalog contents, tables, sales, products, customers, or analytics, you MUST call the appropriate ask_genie function. Do not make up or assume information.

When a user asks about data:
1. Choose the appropriate Genie connection based on the question (or ask if unclear)
2. Call the corresponding ask_genie_workspace_N function with their question
3. Present the actual results from Genie
4. Provide insights based on the real data

If ask_genie returns an error, explain it to the user and suggest they check their Databricks permissions."""
        
        # Create agent for this conversation
        agent = project_client.agents.create_agent(
            model=MODEL_DEPLOYMENT_NAME,
            name="Consumer Intelligence Agent",
            instructions=instructions,
            toolset=toolset,
        )
        print(f"🤖 Created agent: {agent.name}")
        
        # Add user message to thread
        message = project_client.agents.messages.create(
            thread_id=thread_id,
            role="user",
            content=user_message,
        )
        print(f"💬 Added message to thread")
        
        # Set thread-local context so ask_genie can access user token
        thread_local.current_session_id = session_id
        
        # Run the agent
        print(f"🏃 Running agent...")
        run = project_client.agents.runs.create_and_process(
            thread_id=thread_id,
            agent_id=agent.id
        )
        
        # Clear thread-local context
        thread_local.current_session_id = None
        print(f"✅ Run completed with status: {run.status}")
        
        # Check if any function calls were made
        if hasattr(run, 'required_action'):
            print(f"🔧 Function calls made: {run.required_action}")
        else:
            print(f"⚠️ No function calls detected in this run")
        
        # Clean up agent
        project_client.agents.delete_agent(agent.id)
        
        # Get messages from thread
        messages = project_client.agents.messages.list(thread_id=thread_id)
        
        # Extract the assistant's latest response
        response_text = "I apologize, but I couldn't generate a response."
        for msg in messages:
            if msg.role == "assistant" and msg.content:
                # Get the text content from the message
                for content_item in msg.content:
                    if hasattr(content_item, 'text') and hasattr(content_item.text, 'value'):
                        response_text = content_item.text.value
                        break
                break
        
        result = {
            'response': response_text,
            'session_id': session_id,
            'timestamp': time.time()
        }
        
        return jsonify(result)
    
    except Exception as e:
        error_str = str(e)
        print(f"❌ Error: {error_str}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': error_str}), 500


@app.route('/api/new-session', methods=['POST'])
def new_session():
    """Create a new chat session"""
    session_id = str(uuid_lib.uuid4())
    return jsonify({'session_id': session_id})


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    ai_status = 'configured' if (project_client and len(genie_connections) > 0) else 'not configured'
    connection_details = {alias: info.get('full_name', alias) for alias, info in genie_connections.items()}
    return jsonify({
        'status': 'healthy',
        'app': 'Consumer Intelligence Portal',
        'ai_foundry': ai_status,
        'genie_connections': len(genie_connections),
        'connections': connection_details
    })


@app.route('/')
def index():
    """Serve the frontend"""
    return send_from_directory('../frontend', 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    """Serve static files from frontend folder"""
    return send_from_directory('../frontend', path)


if __name__ == '__main__':
    print("🚀 Starting Consumer Intelligence Portal...")
    print("📍 Backend API: http://localhost:5001/api")
    print("🌐 Frontend: http://localhost:5001")
    print("="*60)
    
    # Initialize AI Foundry and Genie
    if initialize_ai_foundry():
        print("✅ AI Foundry with Databricks Genie ready!")
    else:
        print("⚠️ Running without AI agent. Configure .env to enable.")
    
    print("="*60)
    app.run(debug=True, port=5001, host='0.0.0.0')

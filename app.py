import streamlit as st
from openai import OpenAI
import os
from dotenv import load_dotenv

# Import the tools we just built!
from monday_api import get_work_orders, get_deals

load_dotenv()

# Set up the Streamlit interface
st.set_page_config(page_title="Executive BI Agent", layout="wide")
st.title("📊 Executive Business Intelligence Agent")
st.markdown("Live-connected to our monday.com Work Orders and Deals boards. Ask me anything about our pipeline or operations!")

# Set up the AI Client to use Groq's lightning-fast free API
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

# Define the tools the LLM is allowed to use
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_work_orders",
            "description": "Fetches live data from the Work Orders board on monday.com. Use this when asked about operations, project execution, work orders, or delivery dates.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dummy": {
                        "type": "string",
                        "description": "Leave this empty. Not used."
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_deals",
            "description": "Fetches live pipeline data from the Deals board on monday.com. Use this when asked about sales, revenue, pipelines, or deals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dummy": {
                        "type": "string",
                        "description": "Leave this empty. Not used."
                    }
                }
            }
        }
    }
]

# Give the AI its core instructions
system_prompt = """
You are a top-tier Business Intelligence Agent for startup founders. 
You answer executive-level questions by analyzing data from monday.com boards.
Crucial rules:
1. Data Resilience: The data is real-world and messy. Handle missing/null values gracefully. Normalize inconsistent date formats or text fields automatically before calculating. 
2. Cross-board queries: If a question requires both operational and sales data, call both tools.
3. Clarity: Provide insights and context, not just raw numbers. Ask clarifying questions if the query is ambiguous.
4. Live Data: Always query live data using your tools. Never guess.
"""

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": system_prompt}]

# Display past messages
for msg in st.session_state.messages:
    if msg["role"] in ["user", "assistant"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

# The Chat Input Box
user_input = st.chat_input("E.g., What are our top 3 biggest deals right now?")

if user_input:
    # 1. Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
        
    # 2. Call the AI
    with st.chat_message("assistant"):
        status = st.status("Agent is thinking...", expanded=True)
        
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile", # Groq's massive, fast model
            messages=st.session_state.messages,
            tools=tools,
            tool_choice="auto"
        )
        
        response_message = response.choices[0].message
        st.session_state.messages.append(response_message)
        
        # 3. If the AI decides it needs to use a tool (fetch data)
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                status.write(f"Executing Tool Call: `{function_name}()` -> Fetching live data from monday.com...")
                
                # Run the actual Python function from monday_api.py
                if function_name == "get_work_orders":
                    function_response = get_work_orders()
                elif function_name == "get_deals":
                    function_response = get_deals()
                else:
                    function_response = "Error: Unknown function"
                    
                status.write(f"✓ Retrieved data from `{function_name}`.")
                
                # Give the data back to the AI
                st.session_state.messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": function_response,
                })
            
            # 4. Get the final answer from the AI now that it has the data
            status.update(label="Analyzing data and generating insights...", state="running")
            final_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile", # Groq's massive, fast model
                messages=st.session_state.messages
            )
            final_answer = final_response.choices[0].message.content
            status.update(label="Query complete!", state="complete", expanded=False)
            st.markdown(final_answer)
            st.session_state.messages.append({"role": "assistant", "content": final_answer})
            
        else:
            # If no tools were called
            status.update(label="No API calls needed.", state="complete", expanded=False)
            st.markdown(response_message.content)

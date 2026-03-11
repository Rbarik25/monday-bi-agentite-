import os
import requests
import json
from dotenv import load_dotenv

# Load the secret keys from your .env file
load_dotenv()

MONDAY_API_KEY = os.getenv("MONDAY_API_KEY")
MONDAY_URL = "https://api.monday.com/v2"

def fetch_board_data(board_id: str) -> str:
    """Fetches live data from a specified monday.com board via GraphQL."""
    headers = {
        "Authorization": MONDAY_API_KEY,
        "API-Version": "2024-01",
        "Content-Type": "application/json"
    }
    
    # GraphQL query to get items and their column values
    query = """
    query ($boardId: [ID!]) {
      boards(ids: $boardId) {
        name
        items_page(limit: 100) {
          items {
            name
            column_values {
              column { title }
              text
            }
          }
        }
      }
    }
    """
    
    variables = {"boardId": [board_id]}
    
    response = requests.post(
        MONDAY_URL, 
        headers=headers, 
        json={"query": query, "variables": variables}
    )
    
    if response.status_code != 200:
        return f"Error fetching data: {response.text}"
        
    data = response.json()
    
    # Simplify the messy JSON structure so the AI can easily read it
    try:
        board_name = data['data']['boards'][0]['name']
        items = data['data']['boards'][0]['items_page']['items']
        
        cleaned_data = []
        for item in items:
            row = {"Item Name": item['name']}
            for col in item['column_values']:
                # We only keep the column title and its text value
                row[col['column']['title']] = col['text']
            cleaned_data.append(row)
            
        return json.dumps({"board_name": board_name, "data": cleaned_data})
    except Exception as e:
        return f"Error parsing board data: {str(e)}"

# These two functions are the "Tools" your AI will use
def get_work_orders():
    """Tool to fetch the latest Work Orders data."""
    board_id = os.getenv("WORK_ORDERS_BOARD_ID")
    return fetch_board_data(board_id)

def get_deals():
    """Tool to fetch the latest Deals (pipeline) data."""
    board_id = os.getenv("DEALS_BOARD_ID")
    return fetch_board_data(board_id)
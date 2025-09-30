import os
import sys
import requests
import google.generativeai as genai
import subprocess
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    print("🛑 ERROR: GOOGLE_API_KEY not set.")
    sys.exit(1)
genai.configure(api_key=GOOGLE_API_KEY)

# --- FLASK APP SETUP ---
app = Flask(__name__)

# --- SYSTEM PROMPTS ---
QUERY_CORRECTION_PROMPT = """
You are a film and TV show database expert. Your only job is to refine a user's messy query into a clean, database-ready search term. Your output must be ONLY the cleaned search term and nothing else.
Example: User Input: "hey find that movie the social network 2012" -> Your Output: The Social Network 2010
"""

TORRENT_SELECTION_PROMPT = """
You are a hyper-efficient torrent search assistant. Analyze a list of torrents and select the single most optimal one.
Priorities (most important first): 1. Quality (1080p), 2. Source ('rarbg' or 'YTS'), 3. Codec (x265), 4. Size (~2 GB), 5. Health (more seeders).
Your response MUST BE a single, concise sentence for confirmation, including title and year.
After your sentence, output the key number on a new line in the format: `CHOICE: [number]`
Example: I found 'The Social Network (2010)' in 1080p from YTS with excellent seed health, does this sound right?
CHOICE: 4
"""

# --- HELPER FUNCTIONS ---
def get_corrected_search_query(user_input):
    try:
        model = genai.GenerativeModel(model_name="gemini-2.5-flash")
        response = model.generate_content([QUERY_CORRECTION_PROMPT, f"User Input: \"{user_input}\""])
        return response.text.strip()
    except Exception as e:
        print(f"Error during query correction: {e}")
        return user_input

def get_torrents_from_knaben(query):
    api_url = "https://api.knaben.org/v1"
    search_data = {"query": query, "size": 50, "order_by": "seeders", "order_direction": "desc"}
    try:
        response = requests.post(api_url, json=search_data)
        response.raise_for_status()
        return response.json().get('hits', [])
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to Knaben API: {e}")
        return []

def format_results_for_llm(torrents):
    formatted_list = []
    for i, torrent in enumerate(torrents):
        title = torrent.get('title', 'No Title')
        size_gb = round(torrent.get('bytes', 0) / (1024**3), 2)
        seeders = torrent.get('seeders', 'N/A')
        tracker = torrent.get('trackerId', 'unknown')
        formatted_list.append(f"{i+1}. Title: {title} | Size: {size_gb} GB | Seeders: {seeders} | Source: {tracker}")
    return "\n".join(formatted_list)

def get_llm_recommendation(torrent_list_str):
    if not torrent_list_str:
        return None, "There were no torrents to analyze."
    try:
        model = genai.GenerativeModel(model_name="gemini-2.5-flash")
        prompt = f"Here are the torrents I found. Please analyze them and pick the best one for me:\n\n{torrent_list_str}"
        response = model.generate_content([TORRENT_SELECTION_PROMPT, prompt])
        llm_text = response.text.strip()
        llm_choice = None
        for line in llm_text.splitlines():
            if line.upper().startswith("CHOICE:"):
                try:
                    llm_choice = int(line.split(":")[1].strip())
                    llm_text = llm_text.replace(line, "").strip()
                except (ValueError, IndexError): continue
        return llm_choice, llm_text
    except Exception as e:
        print(f"Error with Gemini API: {e}")
        return None, f"An error occurred with the Gemini API: {e}"

# --- FLASK ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    user_input = request.json.get('query')
    if not user_input:
        return jsonify({'error': 'No search query provided.'}), 400

    corrected_query = get_corrected_search_query(user_input)
    knaben_results = get_torrents_from_knaben(corrected_query)

    if not knaben_results:
        return jsonify({'error': f"I couldn't find any results for '{corrected_query}'."}), 404

    formatted_for_llm = format_results_for_llm(knaben_results)
    choice_index, chat_message = get_llm_recommendation(formatted_for_llm)

    if not choice_index or not chat_message:
        return jsonify({'error': "The assistant couldn't find an ideal match."}), 404

    try:
        selected_torrent = knaben_results[choice_index - 1]
        magnet_link = selected_torrent.get('magnetUrl')
        return jsonify({'message': chat_message, 'magnet': magnet_link})
    except IndexError:
        return jsonify({'error': "Assistant gave a bad recommendation index."}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
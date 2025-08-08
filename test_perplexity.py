# chat_with_perplexity.py

import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

# --- 1. Load Configuration ---
print("Loading configuration...")

# Load environment variables from .env file
load_dotenv()

# Get API key from environment
api_key = os.getenv("PPLX_API_KEY")

if not api_key:
    print("❌ ERROR: PPLX_API_KEY not found in .env file or environment variables.")
    print("Please create a .env file and add your Perplexity API key to it.")
    sys.exit(1)

# Configure the API client
client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")

print("Configuration loaded successfully.")
print("-" * 50)


# --- 2. Find a Working Online Model ---
def find_working_model():
    """Tests a list of models and returns the first one that works."""
    # Prioritize online models that can access the web
    online_models = [
        "sonar-pro",
        "sonar-deep-research",
        "pplx-70b-online" # A legacy but powerful online model
    ]
    
    print("Searching for the best available online model...")
    for model in online_models:
        try:
            # Send a simple, low-cost test message
            client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Hello!"}],
                max_tokens=5
            )
            print(f"✅ Found working model: {model}\n")
            return model
        except Exception:
            print(f"-> Model '{model}' is not available, trying next...")
            continue
    return None

# --- 3. Main Chat Loop ---
def start_chat():
    """Initializes and runs the interactive chat session."""
    
    # Find a model to use for the session
    active_model = find_working_model()
    if not active_model:
        print("❌ CRITICAL: No working online models could be found. Exiting.")
        sys.exit(1)

    # Initialize conversation history
    # The system message helps set the AI's behavior
    messages = [
        {
            "role": "system",
            "content": "You are a helpful and knowledgeable AI assistant.",
        }
    ]

    print("🚀 Start chatting with Perplexity AI!")
    print('Type your question and press Enter. Type "quit" or "exit" to end the session.')
    print("-" * 50)

    while True:
        # Get user input
        user_question = input("You: ")

        # Check for exit command
        if user_question.lower() in ["quit", "exit"]:
            print("\n👋 Goodbye!")
            break

        # Add user's message to the conversation history
        messages.append({"role": "user", "content": user_question})

        try:
            print("AI: ", end="", flush=True)
            
            # --- Make the API Call with Streaming ---
            response_stream = client.chat.completions.create(
                model=active_model,
                messages=messages,
                stream=True,
            )

            # Stream the response and build the full reply
            ai_reply = ""
            for chunk in response_stream:
                if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    print(content, end="", flush=True)
                    ai_reply += content
            
            # Add the full AI reply to the history for context in the next turn
            messages.append({"role": "assistant", "content": ai_reply})
            print("\n") # Add a newline for clean formatting

        except Exception as e:
            print(f"\nAn error occurred: {e}")
            # Remove the last user message to avoid resending a failed request
            messages.pop()
            continue

# --- Run the application ---
if __name__ == "__main__":
    start_chat()
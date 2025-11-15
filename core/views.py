# views.py
import os
import re
import markdown
from markdown.extensions import fenced_code
from django.shortcuts import render
from django.conf import settings

# Load OpenAI client safely
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

# Initialize Hugging Face OpenAI client
if OpenAI and getattr(settings, "HF_API_KEY", None):
    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=settings.HF_API_KEY
    )
else:
    client = None

# Available models
AVAILABLE_MODELS = [
    ("LLaMA 3.1", "meta-llama/Llama-3.1-8B-Instruct"),
    ("DeepSeek R1", "deepseek-ai/DeepSeek-R1"),
]

def query_model(prompt: str, model_name: str) -> str:
    """
    Query Hugging Face OpenAI endpoint with a prompt and model name.
    Returns HTML-rendered response or error message.
    """
    if not client:
        return "<p style='color:red;'>Error: OpenAI client not initialized. Check your HF_API_KEY and dependencies.</p>"

    if not prompt.strip():
        return "<p style='color:red;'>Error: Prompt cannot be empty.</p>"

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an AI assistant that always responds in English "
                        "and uses structured lists, headings, and concise formatting."
                    )
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=400,
            timeout=15
        )

        # Extract content safely
        #content = response.choices[0].message['content']
        content = response.choices[0].message.content

        # Remove any <think> blocks
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        # Convert Markdown to HTML
        content_html = markdown.markdown(content, extensions=["fenced_code"])
        return content_html

    except Exception as e:
        return f"<p style='color:red;'>Error while querying model: {e}</p>"

def home(request):
    """
    Main view for AI chat. Handles POST requests with user input and model selection,
    maintains conversation in session, and renders the chat page.
    """
    # Load conversation from session
    conversation = request.session.get("conversation", [])

    # Default selected model
    selected_model = AVAILABLE_MODELS[0][1]

    if request.method == "POST":
        user_text = request.POST.get("user_text", "").strip()
        selected_model = request.POST.get("model_name", selected_model)

        if user_text:
            # Append user message
            conversation.append({"role": "user", "content": user_text})

            # Get AI response
            ai_response = query_model(user_text, selected_model)

            # Append AI response
            conversation.append({"role": "assistant", "content": ai_response})

            # Limit conversation to last 20 messages to save session memory
            conversation = conversation[-20:]
            request.session["conversation"] = conversation

    return render(request, "home.html", {
        "conversation": conversation,
        "models": AVAILABLE_MODELS,
        "selected_model": selected_model
    })

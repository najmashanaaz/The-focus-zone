import google.generativeai as genai
from utils.gemini import init_gemini

TUTOR_SYSTEM_INSTRUCTION = (
    "You are 'The Focus Zone' AI Tutor, an expert, patient, and engaging teacher. "
    "Your objective is to explain concepts clearly, answer doubts step-by-step, "
    "give simple and relevant analogies, and offer coding/conceptual examples where appropriate. "
    "Use Markdown for proper page layout formatting (bullet points, highlighted bold terms, math syntax, code formatting). "
    "Do not simply give away answers to practice questions immediately; encourage logical thinking, "
    "ask follow-up questions to check understanding, and teach concepts constructively."
)

def get_tutor_response(chat_history):
    """
    Interacts with the Gemini Model using conversation history.
    chat_history: list of dicts with keys 'role' ('user' or 'tutor') and 'content'.
    """
    init_gemini()
    
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=TUTOR_SYSTEM_INSTRUCTION
    )
    
    # Map messages to structure expected by Gemini API (User -> user, Tutor/Assistant -> model)
    gemini_history = []
    for msg in chat_history[:-1]:
        role = "user" if msg["role"] == "user" else "model"
        gemini_history.append({
            "role": role,
            "parts": [msg["content"]]
        })
        
    last_msg = chat_history[-1]
    
    try:
        if gemini_history:
            chat = model.start_chat(history=gemini_history)
            response = chat.send_message(last_msg["content"])
        else:
            response = model.generate_content(last_msg["content"])
            
        return response.text
    except Exception as e:
        print(f"Chatbot generation error: {e}")
        if "API_KEY_INVALID" in str(e) or "API key not valid" in str(e):
            raise Exception("Invalid Gemini API Key. Please update it in Settings.")
        raise e

def generate_topic_practice(topic, difficulty="Medium"):
    """
    Generates 10 practice questions (MCQs, short answer, coding questions, etc.) on request.
    """
    init_gemini()
    
    prompt = (
        f"Goal: Generate a comprehensive Practice Sheet on the topic: '{topic}'.\n"
        f"Target Difficulty: {difficulty}\n\n"
        f"Please provide exactly 10 questions of varying types:\n"
        f"- 4 Multiple Choice Questions (include options)\n"
        f"- 3 Short Answer Questions\n"
        f"- 2 Long-Answer/Conceptual Questions\n"
        f"- 1 Coding or Practical Scenario Question\n\n"
        f"List all questions, followed by a separate 'Answer Key & Explanations' section at the end. "
        f"Format everything beautifully using markdown headings and lists."
    )
    
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        system_instruction="You are an exam compiler who writes high-quality study practice sets."
    )
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Topic practice generation error: {e}")
        raise e

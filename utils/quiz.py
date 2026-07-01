import json
from utils.gemini import generate_text

# System instructions
QUIZ_SYSTEM_INSTRUCTION = (
    "You are an expert examiner and educational evaluator. "
    "Your goal is to parse study notes and output assessments or evaluations formatted in structured JSON "
    "or detailed instructional analysis. Ensure perfect JSON structure when requested."
)

def generate_flashcards(raw_text):
    """
    Generate study flashcards. Returns a JSON string of:
    [{"front": "Question...", "back": "Answer..."}]
    """
    prompt = (
        f"Goal: Generate a list of 10 study flashcards based on the provided text.\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Output requirement: You MUST return a JSON array containing objects with keys 'front' and 'back' only. "
        f"Ensure front holds the question/term and back holds the answer/concept definition. "
        f"Do NOT include markdown markers (like ```json) in the JSON body, just raw valid JSON."
    )
    
    try:
        response_text = generate_text(prompt, system_instruction=QUIZ_SYSTEM_INSTRUCTION, json_mode=True)
        # Verify it can be parsed as JSON
        json.loads(response_text)
        return response_text
    except Exception as e:
        print(f"Failed to generate flashcards JSON: {e}")
        # Default fallback flashcards
        fallback = [
            {"front": "Key Term: Topic Summary", "back": "No flashcards could be parsed. Check your text size or retry."},
            {"front": "What does Focus Zone mean?", "back": "The Focus Zone is your premium AI study companion app!"}
        ]
        return json.dumps(fallback)

def generate_mcq(raw_text, num_questions=10, difficulty="Medium"):
    """
    Generate multiple choice questions. Returns a JSON string of:
    [{"question": "...", "choices": ["A", "B", "C", "D"], "correct_answer": "...", "explanation": "...", "difficulty": "..."}]
    """
    prompt = (
        f"Goal: Generate {num_questions} multiple choice questions (MCQ) based on the text.\n"
        f"Target Difficulty: {difficulty}\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Output requirement: You MUST return a JSON array containing objects. Each object must have these exact keys:\n"
        f"- 'question': statement of the question\n"
        f"- 'choices': array containing exactly 4 strings representing alternative choices\n"
        f"- 'correct_answer': string containing the correct option which MUST match one of the items in 'choices' exactly\n"
        f"- 'explanation': a brief explanation of why the correct option is right\n"
        f"- 'difficulty': '{difficulty}'\n"
        f"Do not write any introductory or wrapping text. Return only the JSON array."
    )
    
    try:
        response_text = generate_text(prompt, system_instruction=QUIZ_SYSTEM_INSTRUCTION, json_mode=True)
        json.loads(response_text)
        return response_text
    except Exception as e:
        print(f"Failed to generate quiz MCQs JSON: {e}")
        # Fallback question
        fallback = [{
            "question": "The Focus Zone did not generate the requested quiz questions successfully. What should we do?",
            "choices": ["Retry generation", "Verify settings", "Reduce original notes length", "All of the above"],
            "correct_answer": "All of the above",
            "explanation": "Ensure notes text size isn't overly huge and check network connectivity.",
            "difficulty": difficulty
        }]
        return json.dumps(fallback)

def analyze_performance(score, total, accuracy, time_taken, quiz_content_json, notes_title):
    """
    Returns AI Performance Analysis after user submits a quiz.
    Returns general Markdown.
    """
    prompt = (
        f"Analyze the student's study performance. The student was quizzed on: '{notes_title}'.\n"
        f"Score: {score} out of {total} questions.\n"
        f"Accuracy: {accuracy}%.\n"
        f"Time Taken: {time_taken} seconds.\n\n"
        f"Quiz Content (for reference on topics): \n{quiz_content_json}\n\n"
        f"Generate a customized, professional study review in markdown. Include these sections:\n"
        f"1. **Strong Topics**: List specific subtopics they got right.\n"
        f"2. **Weak Topics**: List areas where they made mistakes or could strengthen.\n"
        f"3. **Suggestions**: Concrete study advice.\n"
        f"4. **Revision Plan**: A brief 3-step action layout.\n"
        f"5. **Motivational message**: A warm, encouraging sign-off.\n\n"
        f"Remember, be supportive and constructive!"
    )
    
    system_inst = "You are an encouraging and insightful academic coach analyzing quiz results to design targeted study advice."
    return generate_text(prompt, system_instruction=system_inst)

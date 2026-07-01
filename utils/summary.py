from utils.gemini import generate_text

# System instruction for summarizer
SUMMARY_SYSTEM_INSTRUCTION = (
    "You are an expert academic summary assistant. "
    "Your goal is to digest the provided text materials and produce high-quality, elegant study notes. "
    "Maintain high educational accuracy, use proper formatting (titles, subtitles, lists, bold text, etc.), "
    "and extract all crucial concepts. Do not add casual conversational remarks - output the content directly."
)

def generate_custom_summary(raw_text, summary_length="medium"):
    """
    Generates study summaries of different lengths (short, medium, detailed).
    """
    length_guidelines = {
        "short": "Summarize the text concisely into a quick high-level overview (under 300 words). Use bullet points.",
        "medium": "Provide a balanced, clean medium-length summary (approx. 500-600 words) capturing core concepts, details, and context.",
        "detailed": "Create a fully comprehensive, detailed study guide of the entire text, capturing all nuances, examples, subtopics, and structural outlines."
    }
    
    prompt = (
        f"Goal: Summarize the following notes.\n"
        f"Length / Detail level: {summary_length} ({length_guidelines.get(summary_length, 'medium')})\n\n"
        f"Text to Summarize:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Prompt instructions: Remember to highlight important concepts, use markdown lists/headings where appropriate, "
        f"and organize sections cleanly."
    )
    
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def generate_key_points(raw_text):
    prompt = (
        f"Goal: Extract key learning points and core takeaways from these notes.\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Format: Bulleted list with bold key terms."
    )
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def generate_definitions(raw_text):
    prompt = (
        f"Goal: Extract key terms and their important definitions from these notes.\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Format: A glossary format. Double asterisks for the term, followed by a simple, clear definition."
    )
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def generate_formulas(raw_text):
    prompt = (
        f"Goal: Extract any mathematical formulas, equations, or scientific laws present in these notes.\n"
        f"If there are no formulas or equations in the text, summarize the procedural/logical rules, or explicitly say: 'No formulas or equations are present in this text.'\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Format: Bullet points, explain what each variable in the formulas stands for."
    )
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def generate_dates_and_events(raw_text):
    prompt = (
        f"Goal: Extract all important dates, timelines, and key historical/chronological events from these notes.\n"
        f"If there are no timelines, dates, or histories, summarize chronological steps or state: 'No specific dates or chronological events listed in this text.'\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Format: Styled timeline list (e.g. **[Date]** - Event detail)."
    )
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def generate_revision_notes(raw_text):
    prompt = (
        f"Goal: Generate a concise, high-yield exam revision sheet from these notes. "
        f"Focus on quick-recall concepts, high-probability test questions/answers, and cheat sheet style summaries.\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Format: Key points, memory mnemonics, checklist."
    )
    return generate_text(prompt, system_instruction=SUMMARY_SYSTEM_INSTRUCTION)

def explain_like_10(raw_text):
    """
    Explain Like I'm 10: Gemini rewrites the topic using simple words, analogies, real-life examples,
    emojis, and step-by-step breakdowns.
    """
    prompt = (
        f"Goal: Explain the core concepts of this text as if teaching a 10-year-old child.\n\n"
        f"Text:\n\"\"\"\n{raw_text}\n\"\"\"\n\n"
        f"Instructions: Use simple words, relatable analogies, real-life examples, visual emojis, "
        f"and step-by-step logical explanations. Keep it engaging, friendly, and very easy to follow."
    )
    system_inst = "You are a warm, creative elementary school teacher who loves using analogies and emojis to teach difficult concepts."
    return generate_text(prompt, system_instruction=system_inst)

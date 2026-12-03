import os
import google.generativeai as genai

# Safe character limit so very long textbooks or notes don't exceed prompt limits
MAX_TEXT_CHARS = 30000


def get_gemini_model():
    """Configures the Gemini API key and returns a ready-to-use Gemini model."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY environment variable.")

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.5-flash")


def prepare_text(raw_text):
    """Truncates text if it is longer than MAX_TEXT_CHARS."""
    if len(raw_text) > MAX_TEXT_CHARS:
        return raw_text[:MAX_TEXT_CHARS] + "\n\n[Note: File text was truncated due to length.]"
    return raw_text


def summarize_text(text):
    """Generates a clear summary in short paragraphs."""
    model = get_gemini_model()
    safe_text = prepare_text(text)
    prompt = (
        "You are a helpful school study assistant. "
        "Write a clear, easy-to-understand summary of the following study material "
        "in 2 to 4 short paragraphs:\n\n"
        f"{safe_text}"
    )
    response = model.generate_content(prompt)
    return response.text


def make_study_notes(text):
    """Generates organized bullet-point study notes with clear headings."""
    model = get_gemini_model()
    safe_text = prepare_text(text)
    prompt = (
        "You are a helpful school study assistant. "
        "Create organized, easy-to-revise study notes from the text below. "
        "Use clear headings and concise bullet points for key concepts and definitions:\n\n"
        f"{safe_text}"
    )
    response = model.generate_content(prompt)
    return response.text


def generate_questions(text, difficulty):
    """Generates 10 practice questions (mix of MCQs and short answers) with answers at the end."""
    model = get_gemini_model()
    safe_text = prepare_text(text)
    prompt = (
        f"You are a helpful school teacher. Based on the text below, create 10 practice questions "
        f"at a '{difficulty}' difficulty level.\n"
        "Rules:\n"
        "- Include 5 Multiple Choice Questions (MCQs with options A, B, C, D) and 5 Short Answer Questions.\n"
        "- Do NOT put the answers right after each question.\n"
        "- Put a separate 'Answer Key' section at the very end with answers for all 10 questions.\n\n"
        f"Study Material:\n{safe_text}"
    )
    response = model.generate_content(prompt)
    return response.text

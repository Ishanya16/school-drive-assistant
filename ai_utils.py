import os
import streamlit as st
import google.generativeai as genai


def _get_api_key():
    if "GEMINI_API_KEY" in st.secrets:
        return st.secrets["GEMINI_API_KEY"]
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY environment variable.")
    return api_key


def _configure_model():
    genai.configure(api_key=_get_api_key())
    return genai.GenerativeModel("gemini-3.5-flash-lite")


def summarize_text(text: str, file_name: str = "document") -> str:
    model = _configure_model()
    prompt = (
        f"You are a helpful school study assistant. Summarize the following study material "
        f"from '{file_name}' into a clear, easy-to-read overview with a short introduction "
        f"and key bullet points.\n\nContent:\n{text[:30000]}"
    )
    return model.generate_content(prompt).text


def generate_study_notes(text: str, file_name: str = "document") -> str:
    model = _configure_model()
    prompt = (
        f"You are a helpful school study assistant. Turn the following content from '{file_name}' "
        f"into well-structured study notes with clear headings, definitions of important terms, "
        f"and key takeaways for exam revision.\n\nContent:\n{text[:30000]}"
    )
    return model.generate_content(prompt).text


def generate_questions(text: str, file_name: str = "document", difficulty: str = "Medium") -> str:
    model = _configure_model()
    prompt = (
        f"You are a helpful school study assistant. Based on the content from '{file_name}', "
        f"create 5 {difficulty}-level practice questions (a mix of multiple-choice and short-answer) "
        f"to test a student's understanding. Include an Answer Key at the very bottom.\n\n"
        f"Content:\n{text[:30000]}"
    )
    return model.generate_content(prompt).text


# Aliases in case app.py uses slightly different function names
summarize = summarize_text
summarize_content = summarize_text
make_notes = generate_study_notes
make_study_notes = generate_study_notes
create_study_notes = generate_study_notes
generate_quiz = generate_questions
create_questions = generate_questions

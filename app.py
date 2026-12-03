import streamlit as st
from drive_utils import (
    search_files_recursive,
    download_file_bytes,
    extract_text_from_file,
)
from ai_utils import (
    summarize_text,
    make_study_notes,
    generate_questions,
)

# Configure page title and layout
st.set_page_config(page_title="School Drive Assistant", page_icon="📚", layout="wide")

# --- SESSION STATE INITIALIZATION ---
# Session state keeps variables alive when Streamlit reruns on every button click
if "search_results" not in st.session_state:
    st.session_state.search_results = []
if "selected_file" not in st.session_state:
    st.session_state.selected_file = None
if "extracted_text" not in st.session_state:
    st.session_state.extracted_text = None
if "ai_output" not in st.session_state:
    st.session_state.ai_output = ""
if "ai_task_name" not in st.session_state:
    st.session_state.ai_task_name = ""

# --- SIDEBAR INSTRUCTIONS ---
with st.sidebar:
    st.header("How to Use")
    st.markdown(
        """
        1. **Search:** Enter part of a file name (or leave blank to list recent files) and click **Search**.
        2. **Select:** Pick a file from the dropdown list.
        3. **Open or Download:** View the file in Google Drive or save a copy.
        4. **AI Study Tools:** Generate a summary, study notes, or practice questions, then download your AI notes as a `.txt` file.
        
        **Supported Files for AI:**
        - Google Docs & Google Slides
        - PDF (`.pdf`)
        - Word Documents (`.docx`)
        - Text Files (`.txt`)
        """
    )

# --- MAIN AREA ---
st.title("📚 School Drive Assistant")
st.write("Search your class Drive folder and turn study materials into summaries, notes, and quizzes.")

# 1. SEARCH SECTION
col_input, col_btn = st.columns([4, 1])
with col_input:
    search_query = st.text_input(
        "Search files by name",
        placeholder="e.g., Physics Chapter 1, History Notes...",
        label_visibility="collapsed",
    )
with col_btn:
    search_clicked = st.button("🔍 Search", use_container_width=True)

if search_clicked:
    # Reset previous file/AI outputs on a new search
    st.session_state.selected_file = None
    st.session_state.extracted_text = None
    st.session_state.ai_output = ""

    with st.spinner("Searching Google Drive folders..."):
        try:
            st.session_state.search_results = search_files_recursive(search_query)
            if not st.session_state.search_results:
                st.info("No matching files found in your Drive folder.")
        except Exception as e:
            st.error("Couldn't connect to Drive. Check your secrets and folder permissions.")
            st.caption(f"Details: {e}")

# Display search results as a clean list/table if available
if st.session_state.search_results:
    st.subheader(f"Search Results ({len(st.session_state.search_results)} found)")

    # Build a simple list of dictionaries for Streamlit's table display
    table_data = [
        {
            "File Name": f["name"],
            "Type": f["friendly_type"],
            "Last Modified": f["clean_date"],
        }
        for f in st.session_state.search_results
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)

    # 2. SELECT & OPEN SECTION
    st.divider()
    st.subheader("Select a File")

    # Map display labels to file dictionaries
    file_options = {
        f"{f['name']} ({f['friendly_type']} - {f['clean_date']})": f
        for f in st.session_state.search_results
    }
    chosen_label = st.selectbox("Choose a file from the results:", list(file_options.keys()))
    chosen_file = file_options[chosen_label]

    # If the user switched to a different file, extract its text fresh
    if (
        st.session_state.selected_file is None
        or st.session_state.selected_file["id"] != chosen_file["id"]
    ):
        st.session_state.selected_file = chosen_file
        st.session_state.ai_output = ""
        st.session_state.extracted_text = None

        with st.spinner("Reading file content..."):
            try:
                st.session_state.extracted_text = extract_text_from_file(
                    chosen_file["id"], chosen_file["mimeType"]
                )
            except Exception as e:
                st.error("Couldn't read this file from Drive.")
                st.caption(f"Details: {e}")

    # Action buttons: Open in Drive & Download original file
    link_col, download_col = st.columns(2)
    with link_col:
        if chosen_file.get("webViewLink"):
            st.link_button("🌐 Open in Google Drive", chosen_file["webViewLink"], use_container_width=True)

    with download_col:
        try:
            file_bytes, export_ext = download_file_bytes(chosen_file["id"], chosen_file["mimeType"])
            download_name = chosen_file["name"] + export_ext
            st.download_button(
                label="⬇️ Download File",
                data=file_bytes,
                file_name=download_name,
                use_container_width=True,
            )
        except Exception:
            st.warning("Download unavailable for this file.")

    # 3 & 4. READ CONTENT & AI TOOLS SECTION
    st.divider()
    st.subheader("AI Study Tools")

    if st.session_state.extracted_text is None:
        st.warning(
            f"Unsupported file type (**{chosen_file['friendly_type']}**). "
            "AI tools only support Google Docs, Google Slides, PDF, .docx, and .txt files."
        )
    elif not st.session_state.extracted_text.strip():
        st.warning("This file appears to be empty or contains only scanned images without selectable text.")
    else:
        # Difficulty selector for the quiz generator
        difficulty = st.radio(
            "Question Difficulty:",
            ["Easy", "Medium", "Hard"],
            horizontal=True,
            index=1,
        )

        # 3 AI Action Buttons side by side
        btn1, btn2, btn3 = st.columns(3)
        with btn1:
            sum_btn = st.button("📝 Summarize", use_container_width=True)
        with btn2:
            notes_btn = st.button("📒 Make Notes", use_container_width=True)
        with btn3:
            quiz_btn = st.button("❓ Generate Questions", use_container_width=True)

        # Run selected AI task with loading spinner and error handling
        if sum_btn:
            with st.spinner("Gemini is summarizing your file..."):
                try:
                    st.session_state.ai_output = summarize_text(st.session_state.extracted_text)
                    st.session_state.ai_task_name = "Summary"
                except Exception as e:
                    st.error("AI error: Couldn't generate summary. Check your GEMINI_API_KEY.")
                    st.caption(f"Details: {e}")

        if notes_btn:
            with st.spinner("Gemini is creating study notes..."):
                try:
                    st.session_state.ai_output = make_study_notes(st.session_state.extracted_text)
                    st.session_state.ai_task_name = "Study_Notes"
                except Exception as e:
                    st.error("AI error: Couldn't create notes. Check your GEMINI_API_KEY.")
                    st.caption(f"Details: {e}")

        if quiz_btn:
            with st.spinner(f"Gemini is generating {difficulty} questions..."):
                try:
                    st.session_state.ai_output = generate_questions(
                        st.session_state.extracted_text, difficulty
                    )
                    st.session_state.ai_task_name = f"{difficulty}_Questions"
                except Exception as e:
                    st.error("AI error: Couldn't generate questions. Check your GEMINI_API_KEY.")
                    st.caption(f"Details: {e}")

        # 7. DISPLAY AI OUTPUT & DOWNLOAD AS .TXT
        if st.session_state.ai_output:
            st.markdown("### AI Result")
            st.markdown(st.session_state.ai_output)

            clean_base_name = chosen_file["name"].rsplit(".", 1)[0]
            output_filename = f"{clean_base_name}_{st.session_state.ai_task_name}.txt"

            st.download_button(
                label="💾 Download AI Output (.txt)",
                data=st.session_state.ai_output,
                file_name=output_filename,
                mime="text/plain",
            )
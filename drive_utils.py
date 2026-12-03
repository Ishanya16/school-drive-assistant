import os
import json
import io
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pypdf import PdfReader
from docx import Document

# Permission scope: read-only access to Google Drive is enough for searching and downloading
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

# Friendly display names for common Google Drive file types
MIME_TYPE_LABELS = {
    "application/vnd.google-apps.document": "Google Doc",
    "application/vnd.google-apps.presentation": "Google Slides",
    "application/pdf": "PDF",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "Word (.docx)",
    "text/plain": "Text (.txt)",
}


def get_drive_service():
    """Connects to Google Drive using the Service Account JSON stored in environment variables."""
    creds_json_str = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not creds_json_str:
        raise ValueError("Missing GOOGLE_SERVICE_ACCOUNT_JSON environment variable.")

    # Convert the JSON string into a Python dictionary and build credentials
    creds_info = json.loads(creds_json_str)
    creds = service_account.Credentials.from_service_account_info(creds_info, scopes=SCOPES)
    return build("drive", "v3", credentials=creds)


def get_all_subfolder_ids(service, root_folder_id):
    """Finds all subfolder IDs inside the main folder recursively (folder inside folder)."""
    folder_ids = [root_folder_id]
    queue = [root_folder_id]

    while queue:
        current_folder = queue.pop(0)
        query = (
            f"'{current_folder}' in parents "
            "and mimeType = 'application/vnd.google-apps.folder' "
            "and trashed = false"
        )
        results = service.files().list(q=query, fields="files(id)").execute()
        for folder in results.get("files", []):
            folder_ids.append(folder["id"])
            queue.append(folder["id"])

    return folder_ids


def search_files_recursive(search_term):
    """Searches for files matching search_term (case-insensitive) across the main folder and subfolders."""
    root_folder_id = os.environ.get("DRIVE_FOLDER_ID")
    if not root_folder_id:
        raise ValueError("Missing DRIVE_FOLDER_ID environment variable.")

    service = get_drive_service()
    all_folders = get_all_subfolder_ids(service, root_folder_id)

    # Escape single quotes in user search input to avoid breaking the Drive query syntax
    safe_term = search_term.replace("'", "\\'").strip()

    # Build a query checking all discovered folders, excluding folders themselves
    parents_query = " or ".join([f"'{fid}' in parents" for fid in all_folders])
    query = (
        f"({parents_query}) "
        "and mimeType != 'application/vnd.google-apps.folder' "
        "and trashed = false"
    )
    if safe_term:
        # Google Drive's 'contains' operator is case-insensitive for file names
        query += f" and name contains '{safe_term}'"

    response = (
        service.files()
        .list(
            q=query,
            pageSize=50,
            fields="files(id, name, mimeType, modifiedTime, webViewLink)",
            orderBy="modifiedTime desc",
        )
        .execute()
    )

    files = response.get("files", [])
    # Attach a clean human-readable type label and formatted date to each file
    for f in files:
        f["friendly_type"] = MIME_TYPE_LABELS.get(f["mimeType"], "Other File")
        f["clean_date"] = f.get("modifiedTime", "")[:10]  # Keep YYYY-MM-DD

    return files


def download_file_bytes(file_id, mime_type):
    """
    Downloads raw file bytes for the Streamlit download button.
    Google Docs/Slides cannot be downloaded directly, so they are exported as PDF.
    """
    service = get_drive_service()
    buffer = io.BytesIO()

    if mime_type in (
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.presentation",
    ):
        request = service.files().export_media(fileId=file_id, mimeType="application/pdf")
        export_ext = ".pdf"
    else:
        request = service.files().get_media(fileId=file_id)
        export_ext = ""

    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()

    buffer.seek(0)
    return buffer.read(), export_ext


def extract_text_from_file(file_id, mime_type):
    """Extracts plain text from supported file types so Gemini can read it."""
    service = get_drive_service()
    buffer = io.BytesIO()

    # 1. Google Docs and Google Slides -> Export directly as plain text
    if mime_type in (
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.presentation",
    ):
        request = service.files().export_media(fileId=file_id, mimeType="text/plain")
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue().decode("utf-8", errors="ignore")

    # Download binary content for PDF, DOCX, and TXT files
    request = service.files().get_media(fileId=file_id)
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    buffer.seek(0)

    # 2. PDF files -> Read each page using pypdf
    if mime_type == "application/pdf":
        reader = PdfReader(buffer)
        pages_text = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages_text).strip()

    # 3. Word (.docx) files -> Read each paragraph using python-docx
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        doc = Document(buffer)
        paragraphs = [para.text for para in doc.paragraphs]
        return "\n".join(paragraphs).strip()

    # 4. Plain text (.txt) files
    if mime_type == "text/plain":
        return buffer.read().decode("utf-8", errors="ignore").strip()

    # 5. Unsupported file format
    return None
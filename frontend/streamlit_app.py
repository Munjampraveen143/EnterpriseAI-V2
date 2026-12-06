
import streamlit as st
import requests
import html

# =====================================================
# CONFIGURATION
# =====================================================

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="EnterpriseAI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# SESSION STATE
# =====================================================

DEFAULTS = {
    "token": None,
    "email": None,
    "page": "Login",
    "messages": [],
    "pending_question": None,
    "document_search": "",
    "preview_document_id": None
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# STYLING
# =====================================================

st.markdown("""
<style>

#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
header {visibility:hidden;}

.stApp {
    background:#0d1117;
    color:#e6edf3;
}

.block-container {
    max-width:1150px;
    padding-top:2rem;
    padding-bottom:6rem;
}

[data-testid="stSidebar"] {
    background:#151922;
    border-right:1px solid #293141;
}

.brand {
    font-size:27px;
    font-weight:800;
    color:white;
    letter-spacing:-1px;
}

.brand span {
    color:#8b9cff;
}

.muted {
    color:#929bad;
    font-size:13px;
}

.page-heading {
    font-size:30px;
    font-weight:750;
    color:white;
}

.page-description {
    color:#9ca6b8;
    margin-bottom:25px;
}

.welcome-title {
    text-align:center;
    font-size:35px;
    font-weight:750;
    color:white;
    margin-top:65px;
}

.welcome-subtitle {
    text-align:center;
    color:#9ca6b8;
    margin-bottom:35px;
}

.user-message {
    background:#293348;
    color:white;
    padding:15px 20px;
    border-radius:18px 18px 4px 18px;
    margin:14px 0 14px auto;
    max-width:80%;
    width:fit-content;
    overflow-wrap:anywhere;
    line-height:1.7;
}

.assistant-message {
    background:#171d29;
    border:1px solid #30394a;
    color:#e6edf3;
    padding:18px 22px;
    border-radius:4px 18px 18px 18px;
    margin:12px 0 15px;
    line-height:1.8;
    overflow-wrap:anywhere;
}

.assistant-label {
    color:#9aaaff;
    font-size:12px;
    font-weight:750;
    margin-bottom:8px;
}

div[data-testid="stFileUploader"] {
    background:#171d29;
    border:1px dashed #56627a;
    border-radius:13px;
    padding:12px;
}

.stButton button {
    border-radius:10px;
    min-height:40px;
}

hr {
    border-color:#30394a;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# API FUNCTIONS
# =====================================================

def auth_headers():

    return {
        "Authorization": f"Bearer {st.session_state.token}"
    }


def logout():

    st.session_state.token = None
    st.session_state.email = None
    st.session_state.messages = []
    st.session_state.page = "Login"
    st.session_state.preview_document_id = None

    st.rerun()


def go_to(page):

    st.session_state.page = page
    st.rerun()


def check_response(response):

    if response.status_code == 401:
        logout()

    if not response.ok:

        try:
            error = response.json().get(
                "detail",
                response.text
            )

        except Exception:
            error = response.text

        raise RuntimeError(str(error))


def upload_document(file):

    response = requests.post(
        f"{API_URL}/documents/upload",
        headers=auth_headers(),
        files={
            "file": (
                file.name,
                file.getvalue(),
                file.type or "application/octet-stream"
            )
        },
        timeout=180
    )

    check_response(response)

    return response.json()


def ask_agent(question):

    response = requests.post(
        f"{API_URL}/ask",
        json={"question": question},
        headers=auth_headers(),
        timeout=300
    )

    check_response(response)

    return response.json()


# =====================================================
# DOCUMENT LIBRARY API
# =====================================================

def fetch_documents():

    response = requests.get(
        f"{API_URL}/documents",
        headers=auth_headers(),
        timeout=60
    )

    check_response(response)

    return response.json().get("documents", [])


def fetch_document_preview(document_id):

    response = requests.get(
        f"{API_URL}/documents/{document_id}",
        headers=auth_headers(),
        timeout=60
    )

    check_response(response)

    return response.json()


def remove_uploaded_document(document_id):

    response = requests.delete(
        f"{API_URL}/documents/{document_id}",
        headers=auth_headers(),
        timeout=60
    )

    check_response(response)

    return response.json()


# =====================================================
# LOGIN AND REGISTRATION
# =====================================================

def login_page():

    st.markdown(
        '<div class="brand">✦ Enterprise<span>AI</span></div>',
        unsafe_allow_html=True
    )

    st.caption("Your intelligent enterprise workspace")

    st.divider()

    left, center, right = st.columns([1, 1.3, 1])

    with center:

        st.markdown("## Welcome back")
        st.caption("Login to access your AI workspace.")

        login_tab, register_tab = st.tabs([
            "Login",
            "Create account"
        ])

        with login_tab:

            with st.form("login_form"):

                email = st.text_input(
                    "Email address",
                    placeholder="you@company.com"
                )

                password = st.text_input(
                    "Password",
                    type="password"
                )

                login = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if login:

                    try:

                        response = requests.post(
                            f"{API_URL}/auth/login",
                            data={
                                "username": email,
                                "password": password
                            },
                            timeout=30
                        )

                        response.raise_for_status()

                        data = response.json()

                        st.session_state.token = data[
                            "access_token"
                        ]

                        st.session_state.email = email

                        st.session_state.messages = []

                        st.session_state.page = "Assistant"

                        st.rerun()

                    except requests.exceptions.RequestException as error:

                        st.error(f"Login failed: {error}")

        with register_tab:

            with st.form("register_form"):

                new_email = st.text_input(
                    "Work email",
                    placeholder="you@company.com"
                )

                new_password = st.text_input(
                    "Password (minimum 12 characters)",
                    type="password"
                )

                register = st.form_submit_button(
                    "Create account",
                    use_container_width=True
                )

                if register:

                    try:

                        response = requests.post(
                            f"{API_URL}/auth/register",
                            json={
                                "email": new_email,
                                "password": new_password
                            },
                            timeout=30
                        )

                        response.raise_for_status()

                        st.success(
                            "Account created successfully. Please login."
                        )

                    except requests.exceptions.RequestException as error:

                        st.error(f"Registration failed: {error}")


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

def sidebar():

    with st.sidebar:

        st.markdown(
            '<div class="brand">✦ Enterprise<span>AI</span></div>',
            unsafe_allow_html=True
        )

        st.caption("Enterprise Intelligence Platform")

        st.divider()

        st.markdown("### Navigation")

        if st.button(
            "🏠 Home / AI Assistant",
            use_container_width=True
        ):
            go_to("Assistant")

        if st.button(
            "📚 Knowledge Hub",
            use_container_width=True
        ):
            go_to("Knowledge Hub")

        if st.button(
            "📄 Upload Documents",
            use_container_width=True
        ):
            go_to("Knowledge Hub")

        if st.button(
            "📁 Document Library",
            use_container_width=True
        ):
            go_to("Document Library")

        st.divider()

        st.markdown("### Your Account")

        st.caption(st.session_state.email or "")

        if st.button(
            "↩ Logout",
            use_container_width=True
        ):
            logout()

        st.divider()

        st.caption("EnterpriseAI V2")
        st.caption("LangGraph · Qdrant · Ollama")


# =====================================================
# KNOWLEDGE HUB
# =====================================================

def knowledge_hub():

    if st.button("← Back to AI Assistant"):
        go_to("Assistant")

    st.markdown(
        '<div class="page-heading">Knowledge Hub</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-description">'
        'Upload and manage your enterprise knowledge sources.'
        '</div>',
        unsafe_allow_html=True
    )

    document_tab, dataset_tab, database_tab = st.tabs([
        "📄 Documents",
        "📊 Datasets",
        "🗄️ Database"
    ])

    # DOCUMENTS

    with document_tab:

        st.subheader("Upload documents")

        st.write(
            "Upload company documents for AI-powered "
            "search and question answering."
        )

        st.info("Supported: PDF, DOCX, TXT, MD")

        documents = st.file_uploader(
            "Choose documents",
            type=["pdf", "docx", "txt", "md"],
            accept_multiple_files=True,
            key="documents"
        )

        if documents:

            st.write("Selected documents:")

            for file in documents:
                st.write(f"📄 {file.name}")

            if st.button(
                "Upload documents",
                type="primary",
                use_container_width=True
            ):

                progress = st.progress(0)

                completed = 0

                for index, file in enumerate(documents):

                    try:

                        upload_document(file)

                        completed += 1

                        st.success(
                            f"Uploaded: {file.name}"
                        )

                    except Exception as error:

                        st.error(
                            f"{file.name}: {error}"
                        )

                    progress.progress(
                        (index + 1) / len(documents)
                    )

                if completed:

                    st.success(
                        f"{completed} document(s) uploaded."
                    )

    # DATASETS

    with dataset_tab:

        st.subheader("Upload business datasets")

        st.write(
            "Upload structured business data for analytics."
        )

        dataset = st.file_uploader(
            "Choose CSV or Excel file",
            type=["csv", "xlsx", "xls"],
            key="dataset"
        )

        if dataset:

            st.write(f"Selected: {dataset.name}")

            if dataset.name.lower().endswith(".csv"):

                import pandas as pd
                from io import BytesIO

                try:

                    df = pd.read_csv(
                        BytesIO(dataset.getvalue())
                    )

                    st.markdown("#### Preview")

                    st.dataframe(
                        df.head(20),
                        use_container_width=True
                    )

                    st.caption(
                        f"{len(df)} rows | {len(df.columns)} columns"
                    )

                    if st.button(
                        "Upload CSV",
                        type="primary"
                    ):

                        try:

                            upload_document(dataset)

                            st.success(
                                "CSV uploaded to document knowledge base."
                            )

                        except Exception as error:

                            st.error(str(error))

                except Exception as error:

                    st.error(
                        f"Could not read CSV: {error}"
                    )

            else:

                st.warning(
                    "Excel ingestion needs a backend endpoint. "
                    "It is not enabled yet."
                )

    # DATABASE

    with database_tab:

        st.subheader("Connect enterprise database")

        st.warning(
            "Database connectors are not yet implemented "
            "in the backend."
        )

        db_type = st.selectbox(
            "Database type",
            ["SQLite", "PostgreSQL", "MySQL"]
        )

        st.caption(f"Selected: {db_type}")

        st.text_input(
            "Database host",
            disabled=True
        )

        st.text_input(
            "Database name",
            disabled=True
        )

        st.text_input(
            "Username",
            disabled=True
        )

        st.text_input(
            "Password",
            type="password",
            disabled=True
        )

        st.button(
            "Connect database",
            disabled=True,
            use_container_width=True
        )


# =====================================================
# DOCUMENT LIBRARY
# =====================================================

def document_library():

    if st.button("← Back to AI Assistant"):
        go_to("Assistant")

    st.markdown(
        '<div class="page-heading">Document Library</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-description">'
        'Browse, search, preview and manage uploaded company documents.'
        '</div>',
        unsafe_allow_html=True
    )

    # SEARCH AND REFRESH

    col1, col2 = st.columns([5, 1])

    with col1:

        search = st.text_input(
            "Search documents",
            placeholder="Search by filename...",
            key="document_search"
        )

    with col2:

        st.write("")

        if st.button(
            "↻ Refresh",
            use_container_width=True
        ):

            st.session_state.preview_document_id = None
            st.rerun()

    st.divider()

    # LOAD DOCUMENTS

    try:

        documents = fetch_documents()

    except Exception as error:

        st.error(
            f"Could not load documents: {error}"
        )

        return

    # FILTER DOCUMENTS

    if search:

        documents = [
            doc for doc in documents
            if search.lower() in
            doc.get("filename", "").lower()
        ]

    # DOCUMENT COUNT

    total_documents = len(documents)

    st.metric(
        "Documents available",
        total_documents
    )

    if not documents:

        st.info(
            "No documents found. Upload documents through the Knowledge Hub."
        )

        if st.button(
            "📤 Open Knowledge Hub",
            type="primary"
        ):

            go_to("Knowledge Hub")

        return

    # DOCUMENT CARDS

    for doc in documents:

        document_id = doc.get("document_id")

        if not document_id:
            continue

        filename = doc.get("filename", "Unknown")
        uploader = doc.get("uploaded_by", "Unknown")
        uploaded_at = doc.get("uploaded_at", "Unknown")
        file_type = doc.get("document_type", "").upper()
        chunk_count = doc.get("chunk_count", 0)

        with st.container(border=True):

            col1, col2 = st.columns([5, 2])

            with col1:

                st.markdown(
                    f"### 📄 {html.escape(filename)}"
                )

                st.caption(
                    f"File type: {file_type or 'Unknown'}"
                )

                st.caption(
                    f"Indexed chunks: {chunk_count}"
                )

                st.caption(
                    f"Uploaded by user ID: {uploader}"
                )

                st.caption(
                    f"Uploaded at: {uploaded_at}"
                )

            with col2:

                if st.button(
                    "👁 Preview",
                    key=f"preview_{document_id}",
                    use_container_width=True
                ):

                    st.session_state.preview_document_id = (
                        document_id
                    )

                    st.rerun()

                confirmed = st.checkbox(
                    "Confirm deletion",
                    key=f"confirm_{document_id}"
                )

                if st.button(
                    "🗑 Delete",
                    key=f"delete_{document_id}",
                    disabled=not confirmed,
                    use_container_width=True
                ):

                    try:

                        result = remove_uploaded_document(
                            document_id
                        )

                        st.session_state.preview_document_id = None

                        st.success(
                            "Document deleted successfully. "
                            f"{result.get('chunks_deleted', 0)} chunks removed."
                        )

                        st.rerun()

                    except Exception as error:

                        st.error(
                            f"Delete failed: {error}"
                        )

        # PREVIEW SELECTED DOCUMENT

        if st.session_state.preview_document_id == document_id:

            with st.container(border=True):

                st.markdown("### 📖 Document Preview")

                try:

                    preview = fetch_document_preview(
                        document_id
                    )

                    st.markdown(
                        f"**Filename:** {html.escape(preview.get('filename', filename))}"
                    )

                    st.markdown(
                        f"**Document type:** {preview.get('document_type', '').upper()}"
                    )

                    st.markdown(
                        f"**Number of chunks:** {preview.get('chunk_count', 0)}"
                    )

                    content = preview.get("content", "")

                    if content:

                        st.text_area(
                            "Extracted document content",
                            value=content,
                            height=400,
                            key=f"content_{document_id}"
                        )

                    else:

                        st.warning(
                            "No extracted text is available for this document."
                        )

                    if st.button(
                        "Close preview",
                        key=f"close_preview_{document_id}"
                    ):

                        st.session_state.preview_document_id = None
                        st.rerun()

                except Exception as error:

                    st.error(
                        f"Preview failed: {error}"
                    )


# =====================================================
# CHAT HISTORY
# =====================================================

def show_messages():

    for message in st.session_state.messages:

        if message["role"] == "user":

            safe = html.escape(
                message["content"]
            ).replace("\n", "<br>")

            st.markdown(
                f'<div class="user-message">{safe}</div>',
                unsafe_allow_html=True
            )

        else:

            st.markdown(
                '<div class="assistant-label">✦ ENTERPRISE AI</div>',
                unsafe_allow_html=True
            )

            st.markdown(message["content"])

            if message.get("sql"):

                with st.expander("View generated SQL"):

                    st.code(
                        message["sql"],
                        language="sql"
                    )

            if message.get("sales"):

                with st.expander("View business data"):

                    st.json(message["sales"])

            if message.get("sources"):

                with st.expander("View document sources"):

                    for source in message["sources"]:

                        st.markdown(
                            f"**{source.get('filename', 'Document')}**"
                        )

                        st.caption(
                            source.get("text", "")
                        )


# =====================================================
# AI ASSISTANT
# =====================================================

def assistant_page():

    st.markdown(
        '<div class="brand">Enterprise<span>AI</span></div>',
        unsafe_allow_html=True
    )

    st.caption("Your intelligent enterprise assistant")

    col1, col2, col3 = st.columns(3)

    with col1:

        if st.button(
            "📚 Open Knowledge Hub",
            use_container_width=True
        ):

            go_to("Knowledge Hub")

    with col2:

        if st.button(
            "📄 Upload Documents",
            use_container_width=True
        ):

            go_to("Knowledge Hub")

    with col3:

        if st.button(
            "📁 Document Library",
            use_container_width=True
        ):

            go_to("Document Library")

    st.divider()

    if not st.session_state.messages:

        st.markdown(
            '<div class="welcome-title">'
            'How can I help you today?'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="welcome-subtitle">'
            'Ask questions about your documents, datasets and business.'
            '</div>',
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "📊 Analyze business performance",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Analyze business sales performance."
                )

                st.rerun()

            if st.button(
                "📄 Summarize uploaded documents",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Summarize my uploaded documents."
                )

                st.rerun()

        with col2:

            if st.button(
                "↗ Revenue by region",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "What is the total revenue by region?"
                )

                st.rerun()

            if st.button(
                "✧ Generate business insights",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Generate useful business insights."
                )

                st.rerun()

    else:

        show_messages()

    # CHAT INPUT

    prompt = st.chat_input(
        "Message EnterpriseAI..."
    )

    pending = st.session_state.pop(
        "pending_question",
        None
    )

    if prompt or pending:

        question = (
            prompt.strip()
            if prompt
            else pending
        )

        if question:

            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.spinner(
                "EnterpriseAI is thinking..."
            ):

                try:

                    result = ask_agent(question)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": result.get(
                            "answer",
                            "No answer returned."
                        ),
                        "sql": result.get("generated_sql"),
                        "sales": result.get("sales_context"),
                        "sources": result.get("sources", [])
                    })

                except Exception as error:

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"Request failed: {error}"
                    })

            st.rerun()


# =====================================================
# APPLICATION ROUTER
# =====================================================

if not st.session_state.token:

    st.session_state.page = "Login"

    login_page()

else:

    sidebar()

    if st.session_state.page == "Knowledge Hub":

        knowledge_hub()

    elif st.session_state.page == "Document Library":

        document_library()

    else:

        assistant_page()

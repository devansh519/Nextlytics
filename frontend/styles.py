CSS = """
<style>

:root {
    --nx-bg: #252523;
    --nx-surface: #2d2d2b;
    --nx-surface-soft: #292927;
    --nx-border: #484844;
    --nx-text: #f5f5f0;
    --nx-text-muted: #aaa9a2;
    --nx-accent: #d97757;
    --nx-accent-soft: #47332c;
}


/* ---------------------------------------------------------
   GLOBAL
--------------------------------------------------------- */

.stApp {
    background: var(--nx-bg);
    color: var(--nx-text);
}

.block-container {
    max-width: 850px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}


/* Remove Streamlit decoration */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

header {
    background: transparent !important;
}


/* ---------------------------------------------------------
   HEADER
--------------------------------------------------------- */

.nx-header {
    margin-bottom: 2.2rem;
}

.nx-header h1 {
    margin: 0;
    font-size: 2rem;
    font-weight: 650;
    letter-spacing: -0.03em;
    color: var(--nx-text);
}

.nx-header p {
    margin-top: 0.5rem;
    margin-bottom: 0;
    font-size: 0.95rem;
    color: var(--nx-text-muted);
}


/* ---------------------------------------------------------
   SECTION LABELS
--------------------------------------------------------- */

.nx-section-label,
.nx-chat-input-label {
    margin-bottom: 0.7rem;

    font-size: 0.72rem;
    font-weight: 650;

    letter-spacing: 0.08em;

    color: var(--nx-text-muted);
}


/* ---------------------------------------------------------
   DATASET UPLOAD
--------------------------------------------------------- */

div[data-testid="stFileUploader"] {
    margin-bottom: 0.7rem;
}

div[data-testid="stFileUploaderDropzone"] {
    background: transparent !important;

    border: 1px dashed var(--nx-border) !important;

    border-radius: 14px !important;
}

div[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--nx-accent) !important;
}

.nx-upload-hint {
    padding: 0.85rem 1rem;

    border: 1px solid var(--nx-border);
    border-radius: 12px;

    color: var(--nx-text-muted);

    font-size: 0.88rem;
}


/* ---------------------------------------------------------
   DATASET STATUS
--------------------------------------------------------- */

.nx-dataset-status {
    display: flex;

    align-items: center;

    gap: 0.7rem;

    padding: 0.85rem 1rem;

    margin-top: 0.5rem;

    border: 1px solid var(--nx-border);

    border-radius: 12px;

    background: var(--nx-surface-soft);
}

.nx-dataset-dot {
    width: 8px;
    height: 8px;

    flex-shrink: 0;

    border-radius: 50%;

    background: #73bd8c;
}

.nx-dataset-info {
    display: flex;

    align-items: center;

    gap: 0.65rem;

    min-width: 0;
}

.nx-dataset-name {
    font-size: 0.9rem;

    font-weight: 600;

    color: var(--nx-text);

    overflow: hidden;

    text-overflow: ellipsis;

    white-space: nowrap;
}

.nx-dataset-meta {
    font-size: 0.82rem;

    color: var(--nx-text-muted);
}


/* ---------------------------------------------------------
   DIVIDER
--------------------------------------------------------- */

hr {
    border-color: var(--nx-border) !important;

    margin-top: 1.8rem !important;
    margin-bottom: 1.8rem !important;
}


/* ---------------------------------------------------------
   EMPTY CHAT
--------------------------------------------------------- */

.nx-empty-chat {
    text-align: center;

    padding: 3.5rem 1.5rem;

    color: var(--nx-text-muted);
}

.nx-empty-icon {
    margin-bottom: 0.9rem;

    font-size: 2rem;

    color: var(--nx-accent);
}

.nx-empty-chat h3 {
    margin: 0 0 0.55rem;

    font-size: 1.1rem;

    font-weight: 600;

    color: var(--nx-text);
}

.nx-empty-chat p {
    max-width: 430px;

    margin: 0 auto;

    font-size: 0.9rem;

    line-height: 1.6;

    color: var(--nx-text-muted);
}


/* ---------------------------------------------------------
   CHAT
--------------------------------------------------------- */

.nx-chat-user-label,
.nx-chat-assistant-label {
    margin-top: 1.8rem;

    margin-bottom: 0.55rem;

    font-size: 0.74rem;

    font-weight: 650;

    letter-spacing: 0.04em;
}

.nx-chat-user-label {
    color: var(--nx-accent);
}

.nx-chat-assistant-label {
    color: var(--nx-text-muted);
}


/* User message */

.nx-chat-user {
    display: inline-block;

    max-width: 85%;

    padding: 0.85rem 1rem;

    border-radius: 14px;

    background: var(--nx-accent-soft);

    border: 1px solid #775042;

    color: var(--nx-text);

    line-height: 1.55;

    font-size: 0.94rem;
}


/* Assistant response */

.nx-chat-assistant {
    color: var(--nx-text);

    font-size: 0.95rem;

    line-height: 1.7;
}

.nx-chat-assistant p {
    margin-top: 0.35rem;
    margin-bottom: 0.8rem;
}

.nx-chat-assistant h1,
.nx-chat-assistant h2,
.nx-chat-assistant h3 {
    color: var(--nx-text);

    margin-top: 1.2rem;
}

.nx-chat-assistant ul,
.nx-chat-assistant ol {
    padding-left: 1.4rem;
}


/* ---------------------------------------------------------
   CHAT INPUT
--------------------------------------------------------- */

.nx-chat-input-label {
    margin-top: 0;
}

div[data-testid="stTextArea"] textarea {
    background: var(--nx-surface) !important;

    color: var(--nx-text) !important;

    border: 1px solid var(--nx-border) !important;

    border-radius: 14px !important;

    font-size: 0.95rem;

    line-height: 1.5;
}

div[data-testid="stTextArea"] textarea:focus {
    border-color: var(--nx-accent) !important;

    box-shadow: 0 0 0 1px var(--nx-accent) !important;
}

div[data-testid="stTextArea"] textarea::placeholder {
    color: var(--nx-text-muted) !important;
}


/* ---------------------------------------------------------
   ANALYZE BUTTON
--------------------------------------------------------- */

.stButton > button {
    min-height: 42px;

    margin-top: 0.25rem;

    border: none !important;

    border-radius: 10px !important;

    background: var(--nx-accent) !important;

    color: white !important;

    font-weight: 600;

    transition: opacity 0.15s ease;
}

.stButton > button:hover {
    background: var(--nx-accent) !important;

    opacity: 0.88;
}

.stButton > button:active {
    transform: translateY(1px);
}


/* ---------------------------------------------------------
   AGENT EXECUTION
--------------------------------------------------------- */

div[data-testid="stExpander"] {
    margin-top: 0.9rem;

    border: 1px solid var(--nx-border) !important;

    border-radius: 12px !important;

    background: transparent !important;
}

.nx-op-row {
    display: flex;

    align-items: center;

    gap: 0.55rem;

    padding: 0.6rem 0;

    border-bottom: 1px solid var(--nx-border);

    font-size: 0.86rem;
}

.nx-op-row:last-child {
    border-bottom: none;
}

.nx-op-icon-success {
    color: #73bd8c;
}

.nx-op-icon-error {
    color: #e57373;
}

.nx-op-icon-running {
    color: #d9a441;
}

.nx-op-name {
    font-weight: 600;

    color: var(--nx-text);
}

.nx-op-detail {
    color: var(--nx-text-muted);
}


/* ---------------------------------------------------------
   CHARTS
--------------------------------------------------------- */

.nx-chat-assistant img {
    max-width: 100%;

    border-radius: 12px;

    margin-top: 0.8rem;
}

div[data-testid="stPlotlyChart"] {
    margin-top: 0.8rem;
}


/* ---------------------------------------------------------
   ALERTS
--------------------------------------------------------- */

div[data-testid="stAlert"] {
    border-radius: 12px;
}


/* ---------------------------------------------------------
   SPINNER
--------------------------------------------------------- */

div[data-testid="stSpinner"] {
    color: var(--nx-accent);
}


/* ---------------------------------------------------------
   MOBILE
--------------------------------------------------------- */

@media (max-width: 700px) {

    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .nx-header h1 {
        font-size: 1.7rem;
    }

    .nx-chat-user {
        max-width: 95%;
    }

    .nx-dataset-info {
        flex-direction: column;

        align-items: flex-start;

        gap: 0.15rem;
    }

}

</style>
"""


def inject(st):
    """Inject the Nexlytics CSS into a Streamlit app."""
    st.markdown(
        CSS,
        unsafe_allow_html=True,
    )
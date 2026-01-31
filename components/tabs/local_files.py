import os

import streamlit as st

import utils.rag_pipeline as rag
from utils.file_readers import get_reader_config, get_upload_extensions


def _default_user_dirs():
    home_dir = os.path.expanduser("~")
    return {
        "Downloads": os.path.join(home_dir, "Downloads"),
        "Documents": os.path.join(home_dir, "Documents"),
        "Desktop": os.path.join(home_dir, "Desktop"),
    }


def local_files():
    supported_files = get_upload_extensions()
    _, _, warnings = get_reader_config()

    for warning in warnings:
        st.warning(warning, icon="⚠️")

    # Force users to confirm Settings before uploading files
    if st.session_state["selected_model"] is not None:
        uploaded_files = st.file_uploader(
            "Select Files",
            accept_multiple_files=True,
            type=supported_files or None,
        )
    else:
        st.warning("Please configure Ollama settings before proceeding!", icon="⚠️")
        file_upload_container = st.container(border=True)
        with file_upload_container:
            uploaded_files = st.file_uploader(
                "Select Files",
                accept_multiple_files=True,
                type=supported_files or None,
                disabled=True,
            )

    st.write("")
    st.text_input(
        "Persisted Index ID",
        key="persisted_index_id",
        placeholder="local-rag-index",
        help="The unique identifier for the persisted index.",
    )
    st.caption(
        "Persisted indices are stored on disk and can be reloaded for future use."
    )

    st.write("")
    st.subheader("Index local folders")
    default_dirs = _default_user_dirs()
    include_downloads = st.checkbox(
        "Include ~/Downloads", key="include_downloads"
    )
    include_documents = st.checkbox(
        "Include ~/Documents", key="include_documents"
    )
    include_desktop = st.checkbox("Include ~/Desktop", key="include_desktop")

    st.text_input(
        "Add another folder",
        key="custom_local_directory",
        placeholder="~/Projects/notes",
    )
    add_dir = st.button("Add Folder", key="add_local_directory")
    clear_dirs = st.button("Clear Added Folders", key="clear_local_directories")

    if clear_dirs:
        st.session_state["custom_local_directories"] = []

    if add_dir:
        raw_path = (st.session_state.get("custom_local_directory") or "").strip()
        if raw_path:
            expanded = os.path.abspath(os.path.expanduser(raw_path))
            if os.path.isdir(expanded):
                st.session_state["custom_local_directories"].append(expanded)
                st.session_state["custom_local_directories"] = sorted(
                    set(st.session_state["custom_local_directories"])
                )
            else:
                st.warning(f"Folder not found: {expanded}", icon="⚠️")

    selected_dirs = []
    if include_downloads:
        selected_dirs.append(default_dirs["Downloads"])
    if include_documents:
        selected_dirs.append(default_dirs["Documents"])
    if include_desktop:
        selected_dirs.append(default_dirs["Desktop"])

    selected_dirs.extend(st.session_state["custom_local_directories"])
    selected_dirs = sorted({os.path.abspath(path) for path in selected_dirs})
    st.session_state["local_directories"] = selected_dirs

    if selected_dirs:
        st.caption("Folders to index:")
        for path in selected_dirs:
            st.caption(f"- {path}")

    st.checkbox(
        "Include hidden files",
        key="include_hidden_files",
        help="Hidden files and folders start with a dot (.) on macOS/Linux.",
    )
    st.caption(
        "Advanced: add custom file readers in config/file_readers.json or set "
        "LOCAL_RAG_READER_CONFIG."
    )

    should_process = False
    if (
        len(uploaded_files) > 0
        and not selected_dirs
        and not st.session_state["persisted_index_id"]
    ):
        should_process = True
    else:
        should_process = st.button("Process", key="process_local_files")

    if should_process and (
        len(uploaded_files) > 0
        or selected_dirs
        or st.session_state["persisted_index_id"]
    ):
        st.session_state["file_list"] = uploaded_files or []
        with st.spinner("Processing..."):
            # Initiate the RAG pipeline, providing documents to be saved on disk if necessary
            error = rag.rag_pipeline(uploaded_files or None)

            # Display errors (if any) or proceed
            if error is not None:
                st.exception(error)
            else:
                st.write("Your files are ready. Let's chat! 😎") # TODO: This should be a button.

from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_classic.chains.summarize import load_summarize_chain
from langchain_classic.prompts import PromptTemplate
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document
from langchain_groq import ChatGroq
import requests
import streamlit as st
from style import apply_custom_theme, render_footer
import validators
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()
apply_custom_theme()

st.set_page_config(
    page_title="LangChain: Summarize Text From YT or Website",
    page_icon=":material/article:",
)
st.title("LangChain: Summarize Text From YT or Website")
st.subheader("Summarize URL (Bangla / বাংলা)")

with st.sidebar:
    groq_api_key = st.text_input("Groq API Key", value="", type="password")

generic_url = st.text_input(
    "URL",
    label_visibility="collapsed",
    placeholder="Enter YouTube or Website URL",
)

prompt_template = """
Provide a clear and concise summary of the following content in Bangla (বাংলা) within 300 words.
Keep technical terms, tool names, or class names accurate where helpful, but write the entire summary in Bangla.

Content:
{text}
"""

combine_prompt_template = """
Combine the following Bangla summaries into one cohesive, clear summary in Bangla (বাংলা) within 300 words:

{text}
"""

prompt = PromptTemplate(template=prompt_template, input_variables=["text"])
combine_prompt = PromptTemplate(template=combine_prompt_template, input_variables=["text"])


def extract_youtube_video_id(url: str) -> str | None:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()

    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/")[0]
        return video_id or None

    if host.endswith("youtube.com"):
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        for prefix in ("/shorts/", "/embed/", "/live/"):
            if parsed.path.startswith(prefix):
                video_id = parsed.path[len(prefix) :].split("/")[0]
                return video_id or None

    return None


def _segments_to_text(fetched) -> str:
    parts: list[str] = []
    for item in fetched:
        if isinstance(item, dict):
            text = item.get("text", "")
        else:
            text = getattr(item, "text", "")
        if text:
            parts.append(str(text).strip())
    return " ".join(p for p in parts if p).strip()


def load_youtube_docs(url: str) -> list[Document]:
    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError("Could not extract a valid YouTube video ID from the URL.")

    api = YouTubeTranscriptApi()

    # Supports youtube-transcript-api v1.x (instance .list()/.fetch()) and v0.x (.list_transcripts())
    if hasattr(api, "list"):
        transcript_list = api.list(video_id)
        try:
            transcript = transcript_list.find_transcript(["bn", "en"])
        except Exception:
            first_transcript = next(iter(transcript_list))
            transcript = (
                first_transcript.translate("en")
                if getattr(first_transcript, "is_translatable", False)
                else first_transcript
            )
        full_text = _segments_to_text(transcript.fetch())
    else:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        try:
            transcript = transcript_list.find_transcript(["bn", "en"])
        except Exception:
            first_transcript = next(iter(transcript_list))
            transcript = (
                first_transcript.translate("en")
                if getattr(first_transcript, "is_translatable", False)
                else first_transcript
            )
        full_text = _segments_to_text(transcript.fetch())

    if not full_text:
        raise ValueError("No transcript text was returned for this YouTube video.")

    return [
        Document(
            page_content=full_text,
            metadata={"source": url, "video_id": video_id},
        )
    ]


def load_website_docs(url: str) -> list[Document]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }
    loader = WebBaseLoader(web_paths=[url], header_template=headers)
    docs = loader.load()
    extracted = "\n\n".join(
        d.page_content.strip() for d in docs if d.page_content and d.page_content.strip()
    )

    if len(extracted) < 100:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        main_node = soup.find("main") or soup.find("article") or soup.body
        cleaned = main_node.get_text(separator="\n", strip=True) if main_node else ""
        if cleaned:
            return [Document(page_content=cleaned, metadata={"source": url})]

    return docs


if st.button("Summarize the Content from YT or Website"):
    if not groq_api_key.strip() or not generic_url.strip():
        st.error("Please provide the information to get started")
    elif not validators.url(generic_url):
        st.error("Please enter a valid Url. It can may be a YT video utl or website url")
    else:
        try:
            with st.spinner("Waiting..."):
                clean_api_key = groq_api_key.strip().encode("ascii", "ignore").decode("ascii")
                llm = ChatGroq(
                    model="openai/gpt-oss-120b",
                    groq_api_key=clean_api_key,
                    temperature=0,
                )

                video_id = extract_youtube_video_id(generic_url)
                if video_id is not None:
                    docs = load_youtube_docs(generic_url)
                else:
                    docs = load_website_docs(generic_url)

                combined_text = "\n\n".join(
                    d.page_content.strip()
                    for d in docs
                    if d.page_content and d.page_content.strip()
                )

                if len(combined_text) < 50:
                    st.warning(
                        "Very little text could be extracted from this URL. "
                        "It may require sign-in, rely on heavy client-side JavaScript, "
                        "or have captions disabled."
                    )
                else:
                    splitter = RecursiveCharacterTextSplitter(
                        chunk_size=3500,
                        chunk_overlap=200,
                    )
                    split_docs = splitter.split_documents(docs)

                    if len(split_docs) == 1:
                        chain = load_summarize_chain(
                            llm,
                            chain_type="stuff",
                            prompt=prompt,
                        )
                    else:
                        chain = load_summarize_chain(
                            llm,
                            chain_type="map_reduce",
                            map_prompt=prompt,
                            combine_prompt=combine_prompt,
                        )

                    result = chain.invoke({"input_documents": split_docs})
                    output_summary = result["output_text"]
                    st.success(output_summary)
        except Exception as e:
            st.exception(f"Exception:{e}")

render_footer()
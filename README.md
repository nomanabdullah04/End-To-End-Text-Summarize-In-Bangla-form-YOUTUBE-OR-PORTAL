# YouTube and Website Summarizer

A Streamlit app that extracts content from a YouTube video or a website and asks a Groq language model to summarize it in Bangla. Long content is split into chunks and summarized with a map-reduce chain.

## What it does

- Accepts YouTube watch, short, embed, live, and `youtu.be` links.
- Reads available YouTube captions/transcripts. It prefers Bangla or English captions and may use a translatable transcript when those are unavailable.
- Loads website text with LangChain's `WebBaseLoader`, with a requests/BeautifulSoup fallback when little text is extracted.
- Splits text into 3,500-character chunks with 200 characters of overlap.
- Summarizes the extracted content in Bangla, aiming for a concise result of up to 300 words.
- Uses the Groq model `openai/gpt-oss-120b`.

Transcript or webpage extraction may fail for videos without accessible captions, pages requiring sign-in, or sites that render their content in the browser with JavaScript.

## Requirements

- Python 3.10 or newer
- A Groq API key
- Internet access for Groq and the selected YouTube or website URL

## Setup

Create and activate a virtual environment in the project directory.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install streamlit
python -m pip install -r requirement.txt
```

`streamlit` is installed separately because `main.py` imports it but it is not listed in `requirement.txt`.

## Groq API key

Create an API key in the [GroqCloud Console](https://console.groq.com/keys), then paste it into the **Groq API Key** field in the app's sidebar. Although the app calls `load_dotenv()`, it reads the key from the sidebar input; a `GROQ_API_KEY` value in `.env` is not used automatically. Keep your key private and do not commit it.

## Run

From the project directory, start Streamlit:

```bash
streamlit run main.py
```

Enter your Groq API key, paste a YouTube or website URL into the URL field, and select **Summarize the Content from YT or Website**. The result appears in the app when content can be extracted and summarized.

## Project files

```text
main.py             Streamlit UI, URL and transcript extraction, and summarization chain
style.py            Custom theme and footer rendering
footer.py           Standalone footer component
requirement.txt     Python dependencies
.streamlit/         Streamlit configuration
```

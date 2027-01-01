# ReguShield AI (Market Research Bot)

Automated daily Indian regulatory news tracking for RBI, SEBI, MeitY, MCA, CBIC, and technology feeds. Includes AI-summarized Gmail briefings and a Streamlit dashboard.

## Setup Instructions

1.  **Clone the repository:**
    `git clone https://github.com/gauravtiwari18-debug/regushield-ai.git`
    `cd regushield-ai`

2.  **Environment Setup:**
    Create a virtual environment and install dependencies:
    ```bash
    python -m venv .venv
    # Activate: .venv\Scripts\activate (Windows) or source .venv/bin/activate (Linux/macOS)
    pip install -r requirements.txt
    ```

3.  **Configuration:**
    Copy `.env.example` to `.env` and fill in your credentials:
    ```bash
    cp .env.example .env
    ```
    - Set your Gmail credentials (use an App Password).
    - Configure your FreeLLMAPI gateway settings (local LLM).

4.  **Running the Bot:**
    - Run the sync and emailer:
      ```bash
      python main.py
      ```
    - Launch the Streamlit dashboard:
      ```bash
      streamlit run app.py
      ```

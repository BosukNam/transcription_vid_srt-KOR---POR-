# Video and Subtitle Translation/Transcription

This is a Flask-based web application that provides two main functionalities:
1.  **Video to Subtitle**: Upload a video file (MP4, MOV, etc.) containing Korean speech. The application will automatically transcribe the audio, translate it to Portuguese, and generate a downloadable `.srt` subtitle file.
2.  **Subtitle Translation**: Upload an existing `.srt` subtitle file. The application will detect if the content is Korean or Portuguese and translate it to the other language, generating a new, downloadable `.srt` file.

## Features

-   **Web-based Interface**: Simple UI for uploading files.
-   **Automatic Transcription**: Uses OpenAI's Whisper model to convert speech to text.
-   **Bilingual Translation**: Translates between Korean and Portuguese.
-   **SRT Generation**: Creates industry-standard `.srt` subtitle files from transcriptions or translations.
-   **File Handling**: Manages uploads and generated transcription files in dedicated folders.

## Technologies Used

-   **Backend**: Python, Flask
-   **Transcription**: `openai-whisper`
-   **Video Processing**: `moviepy`
-   **Translation**: `googletrans`
-   **Frontend**: HTML (via Flask Templates)

---

## Project Setup and Execution

This project is configured to run with Python 3.12 in a dedicated virtual environment.

### 1. Prerequisites

-   Python 3.12
-   `ffmpeg`: The `moviepy` library requires `ffmpeg` for audio extraction. Make sure it is installed on your system.
    -   **On macOS (using Homebrew)**: `brew install ffmpeg`
    -   **On Debian/Ubuntu**: `sudo apt update && sudo apt install ffmpeg`

### 2. Environment Setup

Follow these steps to set up the local development environment.

**Step 1: Clone the Repository (if applicable)**
```bash
git clone <your-repository-url>
cd <your-project-directory>
```

**Step 2: Create the Python Virtual Environment**
A virtual environment ensures that project dependencies are isolated from your global Python installation.
```bash
python3.12 -m venv .venv
```

**Step 3: Activate the Virtual Environment**
You must activate the environment in your terminal session before installing dependencies or running the app.
```bash
source .venv/bin/activate
```
Your terminal prompt should now be prefixed with `(.venv)`.

**Step 4: Install Dependencies**
The required Python packages are listed in `requirements.txt`.
```bash
pip install -r requirements.txt
```
*Note: The installation was tested with `moviepy==1.0.3`. If you encounter issues, you may need to ensure this specific version is installed.*

### 3. Running the Application

Once the setup is complete, you can start the Flask web server.

```bash
python app.py
```

The application will start in debug mode and be accessible at:
**http://127.0.0.1:5002**

### 4. Using the Application

1.  **For Video Transcription**:
    -   Open your web browser and navigate to `http://127.0.0.1:5002`.
    -   Under the "Upload Video for Transcription" section, click "Choose File" and select your video.
    -   Click "Upload Video".
    -   The process may take some time depending on the video length.
    -   Once complete, the page will display the transcription results and a link to download the generated `.srt` file.

2.  **For SRT File Translation**:
    -   Open your web browser and navigate to `http://127.0.0.1:5002`.
    -   Under the "Upload SRT for Translation" section, click "Choose File" and select your `.srt` file.
    -   Click "Upload SRT".
    -   The page will refresh with a link to download the newly translated `.srt` file.

---

## Project Structure

```
.
├── .venv/                  # Python virtual environment
├── .vscode/                # VS Code settings (e.g., Python interpreter path)
│   └── settings.json
├── app.py                  # Main Flask application logic
├── requirements.txt        # Project dependencies
├── templates/
│   └── index.html          # Frontend HTML template
├── uploads/                # Temporary storage for uploaded files
└── transcriptions/         # Storage for generated .srt files
```

# 🎬 Video and Subtitle Translation/Transcription

A modern Flask-based web application that provides real-time video transcription and subtitle translation with live progress tracking.

## 🚀 Main Features

1.  **🎥 Video to Subtitle**: Upload video files (MP4, MOV, AVI, MKV) containing Korean or Portuguese speech. The application automatically transcribes audio using AI and translates to the target language, generating downloadable `.srt` subtitle files.

2.  **📝 Subtitle Translation**: Upload existing `.srt` subtitle files. The application detects Korean or Portuguese content and translates to the other language with real-time progress display.

## ✨ Key Features

-   **🔴 Real-time Progress Tracking**: Watch translations happen live with detailed progress bars and status updates
-   **📊 Live Translation Display**: See original and translated text appear segment by segment as processing occurs
-   **⏹️ Cancellable Processing**: Stop translation/transcription at any time with instant cleanup
-   **🤖 AI-Powered Transcription**: Uses OpenAI's Whisper model for accurate speech-to-text conversion
-   **🌍 Bilingual Translation**: Seamless Korean ↔ Portuguese translation using Google Translate API
-   **📁 Smart File Management**: Automatic cleanup of temporary files and organized output storage
-   **📱 Responsive Interface**: Works on desktop and mobile devices with intuitive drag-and-drop uploads

## 🛠️ Technologies Used

-   **Backend**: Python 3.12, Flask, Flask-SocketIO
-   **AI/ML**: OpenAI Whisper (speech-to-text), Google Translate API
-   **Video Processing**: MoviePy, FFmpeg
-   **Real-time Communication**: WebSockets, HTTP Long Polling
-   **Frontend**: HTML5, CSS3, JavaScript (ES6+)
-   **Async Processing**: EventLet, Threading

## 🆕 Latest Version Highlights

### ✨ Revolutionary Real-time Experience:

1. **📊 Live Progress Tracking**
   - Real-time progress bars with percentage indicators
   - Step-by-step status updates (extracting audio → transcribing → translating)
   - Intelligent progress estimation based on file size and content length

2. **🔴 Interactive Translation Display**
   - Watch each subtitle segment translate in real-time
   - Original and translated text appear side-by-side instantly
   - Live segment counter (e.g., "Translating 15/120 segments...")
   - Auto-scroll to follow the latest translations

3. **⏹️ User Control & Cancellation**
   - **NEW**: Stop processing anytime with cancel buttons
   - Instant cleanup of temporary files when cancelled
   - Confirmation dialogs to prevent accidental cancellations
   - Graceful shutdown with proper resource management

4. **🚀 Performance & Reliability**
   - Simple text-based logging system (no complex JSON)
   - Non-blocking API endpoints that never timeout
   - Efficient memory management for large files
   - Background processing with thread-safe operations

5. **🎯 Enhanced User Experience**
   - Upload progress tracking with file size display
   - Automatic download links when processing completes
   - Visual feedback for all user actions
   - Mobile-responsive design with touch-friendly controls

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

**Step 1: Clone the Repository**
```bash
git clone <your-repository-url>
cd transcription_git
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

### 3. Running the Application

Once the setup is complete, you can start the Flask web server.

```bash
python app.py
```

The application will start and be accessible at:
**http://127.0.0.1:5002**

### 4. Using the Application

#### 🎥 For Video Transcription & Translation:
1. Open your web browser and navigate to `http://127.0.0.1:5002`
2. Under **"Video Translator"** section, click "Choose File" and select your video file
3. Click **"Upload and Translate Video"**
4. Watch real-time progress as the system:
   - Extracts audio from video
   - Transcribes speech using Whisper AI
   - Translates each segment to target language
   - Generates SRT subtitle file
5. Use the **⏹️ Cancel** button anytime to stop processing
6. Download the generated `.srt` file when complete

#### 📝 For SRT File Translation:
1. Navigate to **"SRT Translator"** section
2. Click "Choose File" and select your `.srt` file
3. Click **"Upload and Translate SRT"**
4. Watch live translation progress with real-time segment display
5. Use **⏹️ Cancel** to stop translation if needed
6. Download the translated `.srt` file when complete

---

## Project Structure

```
transcription_git/
├── .gitignore              # Git ignore rules
├── .venv/                  # Python virtual environment
├── app.py                  # Main Flask application with real-time features
├── requirements.txt        # Project dependencies
├── simple_log.py          # Simple logging utility for testing
├── LICENSE                # Project license
├── README.md              # This file
├── templates/             # Flask HTML templates
│   └── index.html         # Main web interface with real-time UI
├── uploads/               # Temporary storage for uploaded files and logs
│   ├── *_log.txt         # Real-time processing logs
│   └── *.srt             # Temporary uploaded SRT files
└── transcriptions/        # Generated output files
    └── *.srt             # Downloadable translated SRT files
```

## 🔧 Troubleshooting

### Common Issues and Solutions:

#### 1. NumPy Compatibility Error
**Error**: `ImportError: Numba needs NumPy 2.2 or less. Got NumPy 2.3.`

**Solution**:
```bash
pip install "numpy<2.3" --force-reinstall
```

#### 2. Real-time Updates Not Working
**Symptoms**: Progress bar doesn't update, translations don't appear live

**Solutions**:
- Check browser console for JavaScript errors (F12 → Console)
- Refresh the page and try re-uploading
- Ensure stable internet connection for API calls
- Try with a smaller file first to test functionality

#### 3. FFmpeg Not Found
**Error**: `FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'`

**Solution**:
- **macOS**: `brew install ffmpeg`
- **Ubuntu/Debian**: `sudo apt install ffmpeg`
- **Windows**: Download from https://ffmpeg.org/

#### 4. Large File Processing
**Issue**: Very large files may timeout or consume too much memory

**Recommendations**:
- For videos > 100MB, consider compressing first
- Ensure adequate RAM (4GB+ recommended for large files)
- Close other applications during processing
- Use the cancel feature if processing takes too long

#### 5. Translation API Limits
**Issue**: Google Translate API may have rate limits

**Solutions**:
- Wait a few moments between large translation jobs
- For very large SRT files, consider splitting them into smaller chunks
- The application automatically handles most API errors gracefully

---

## 📈 Performance Notes

- **Video Processing**: ~2-5 minutes per minute of video content (depends on speech density)
- **SRT Translation**: ~10-30 seconds for typical subtitle files (50-200 segments)
- **Real-time Updates**: Updates every 1-2 seconds during processing
- **Browser Compatibility**: Modern browsers with ES6+ support required
- **Memory Usage**: ~200-500MB RAM for typical video files

---

## 🚀 Recent Updates

### v2.0 - Real-time Translation Experience
- **Added**: Live progress tracking for all operations
- **Added**: Real-time translation display with segment-by-segment updates
- **Added**: Cancel/stop functionality with proper cleanup
- **Improved**: Simplified logging system for better performance
- **Improved**: Non-blocking API architecture
- **Fixed**: Memory leaks and timeout issues

### v1.x - Basic Functionality
- Initial video transcription and SRT translation features
- WebSocket integration for real-time updates
- File upload and management system

---

## 🤝 Contributing

Feel free to submit issues, fork the repository, and create pull requests for improvements!

### Development Guidelines:
- Follow Python PEP 8 style guidelines
- Test thoroughly with various file types and sizes
- Ensure real-time features work across different browsers
- Document any new features or API endpoints

---

## 📄 License

This project is open source. Please check the LICENSE file for details.

---

## 🎯 Future Roadmap

- [ ] Support for additional languages (Spanish, Japanese, etc.)
- [ ] Batch processing for multiple files
- [ ] Advanced subtitle timing adjustment tools
- [ ] Integration with cloud storage services
- [ ] Mobile app version
- [ ] Audio-only processing support
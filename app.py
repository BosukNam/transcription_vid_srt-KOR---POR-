import os
import re
import whisper
from flask import Flask, request, render_template, send_from_directory, url_for
from moviepy.editor import VideoFileClip
from googletrans import Translator, LANGUAGES
import datetime

# --- Configuration ---
UPLOAD_FOLDER = 'uploads'
TRANSCRIPTION_FOLDER = 'transcriptions'
ALLOWED_EXTENSIONS = {'mp4', 'mov', 'avi', 'mkv', 'srt'}

# --- App Initialization ---
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['TRANSCRIPTION_FOLDER'] = TRANSCRIPTION_FOLDER

# --- Helper Functions ---
def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

def format_time(seconds):
    """Converts seconds to SRT time format (HH:MM:SS,ms)"""
    delta = datetime.timedelta(seconds=seconds)
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = delta.microseconds // 1000
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"

def translate_text_video(text, src_lang):
    translator = Translator()
    target_lang = ''
    
    # Detect language and set target language
    if 'ko' in src_lang.lower():
        target_lang = 'pt' # Portuguese
    elif 'pt' in src_lang.lower() or 'br' in src_lang.lower(): # Added 'br' for Brazilian Portuguese
        target_lang = 'ko' # Korean
    else:
        return text, "Translation not supported"

    try:
        translated = translator.translate(text, src=src_lang, dest=target_lang)
        return translated.text, LANGUAGES.get(target_lang.lower(), "Unknown")
    except Exception as e:
        print(f"Translation Error: {e}")
        return text, "Translation Failed"

def translate_text_srt(text):
    translator = Translator()
    try:
        detected_lang = translator.detect(text).lang
        target_lang = ''
        if 'ko' in detected_lang:
            target_lang = 'pt'
        elif 'pt' in detected_lang:
            target_lang = 'ko'
        else:
            return text # Return original text if not Korean or Portuguese

        translated = translator.translate(text, dest=target_lang)
        return translated.text
    except Exception as e:
        print(f"Translation Error: {e}")
        return text # Return original text on error

def create_srt(transcription_result, filename):
    srt_path = os.path.join(app.config['TRANSCRIPTION_FOLDER'], filename)
    with open(srt_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(transcription_result):
            f.write(f"{i + 1}\n")
            f.write(f"{segment['start']} --> {segment['end']}\n")
            f.write(f"(korean) Original: {segment['text']}\n")
            f.write(f"Translated: {segment['translation']}\n\n")
    return filename

def parse_srt_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    segments = []
    # Regex to capture index, start time, end time, and text
    # This regex handles multi-line subtitles
    pattern = re.compile(r'(\d+)\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\n((?:.+\n?)+)', re.MULTILINE)
    
    for match in pattern.finditer(content):
        index = match.group(1)
        start = match.group(2)
        end = match.group(3)
        text = match.group(4).strip()
        segments.append({'index': index, 'start': start, 'end': end, 'text': text})
        
    return segments

def create_translated_srt(segments, original_filename):
    new_filename = "translated_" + original_filename
    srt_path = os.path.join(app.config['TRANSCRIPTION_FOLDER'], new_filename)
    with open(srt_path, 'w', encoding='utf-8') as f:
        for segment in segments:
            f.write(f"{segment['index']}\n")
            f.write(f"{segment['start']} --> {segment['end']}\n")
            f.write(f"{segment['text']}\n\n")
    return new_filename

# --- Routes ---
@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'video' not in request.files:
        return "No file part", 400
    file = request.files['video']
    if file.filename == '':
        return "No selected file", 400

    if file and allowed_file(file.filename, {'mp4', 'mov', 'avi', 'mkv'}):
        # 1. Save Video
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(video_path)

        # 2. Extract Audio
        video_clip = VideoFileClip(video_path)
        audio_path = video_path + ".mp3"
        video_clip.audio.write_audiofile(audio_path)
        video_clip.close()

        # 3. Transcribe and Translate
        model = whisper.load_model("base")
        result = model.transcribe(audio_path, language='ko') # Force Korean

        processed_results = []
        lang_detected = result['language']
        for segment in result['segments']:
            original_text = segment['text']
            
            translation, target_lang_name = translate_text_video(original_text, lang_detected)
            
            processed_results.append({
                'start': format_time(segment['start']),
                'end': format_time(segment['end']),
                'lang': LANGUAGES.get(lang_detected, "Unknown"),
                'text': original_text,
                'translation': translation
            })

        # 4. Create SRT file
        srt_filename = os.path.splitext(file.filename)[0] + ".srt"
        create_srt(processed_results, srt_filename)

        # 5. Clean up files
        os.remove(video_path)
        os.remove(audio_path)

        return render_template('index.html', results=processed_results, srt_filename=srt_filename)

    return "Invalid file type", 400

@app.route('/upload_srt', methods=['POST'])
def upload_srt():
    if 'srt' not in request.files:
        return "No file part", 400
    file = request.files['srt']
    if file.filename == '':
        return "No selected file", 400

    if file and allowed_file(file.filename, {'srt'}):
        srt_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(srt_path)

        # 1. Parse SRT
        segments = parse_srt_file(srt_path)

        # 2. Translate each segment
        for segment in segments:
            segment['text'] = translate_text_srt(segment['text'])

        # 3. Create new translated SRT file
        translated_srt_filename = create_translated_srt(segments, file.filename)
        
        # 4. Clean up uploaded file
        os.remove(srt_path)

        return render_template('index.html', translated_srt_filename=translated_srt_filename)

    return "Invalid file type", 400


@app.route('/transcriptions/<filename>')
def download_srt(filename):
    return send_from_directory(app.config['TRANSCRIPTION_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    # Ensure folders exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(TRANSCRIPTION_FOLDER, exist_ok=True)
    
    # To run this app:
    # 1. Make sure you are in the conda environment: conda activate translator-env
    # 2. Run the app: python app.py
    app.run(debug=True, port=5002)

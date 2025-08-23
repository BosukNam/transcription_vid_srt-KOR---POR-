import os
import re
import whisper
from flask import Flask, request, render_template, send_from_directory, url_for
from flask_socketio import SocketIO, emit, join_room
from moviepy.video.io.VideoFileClip import VideoFileClip
from googletrans import Translator, LANGUAGES
import datetime
import threading
import time

# --- Configuration ---
UPLOAD_FOLDER = 'uploads'
TRANSCRIPTION_FOLDER = 'transcriptions'
ALLOWED_EXTENSIONS = {'mp4', 'mov', 'avi', 'mkv', 'srt'}

# --- App Initialization ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['TRANSCRIPTION_FOLDER'] = TRANSCRIPTION_FOLDER
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Global dictionary to track active processing threads
active_processes = {}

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
    blocks = content.strip().split('\n\n')
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            index = lines[0]
            timestamp = lines[1]
            # Join all remaining lines as text (handling multi-line subtitles)
            text_lines = lines[2:]
            # Extract only the text we want to translate (skip "(Coreano) Original:" etc.)
            clean_text = ""
            for line in text_lines:
                if not line.startswith('(') and not line.startswith('Traduzido:'):
                    clean_text += line + " "
                elif 'Original:' in line:
                    clean_text += line.split('Original:')[-1].strip() + " "
            
            if clean_text.strip():
                segments.append({
                    'index': index,
                    'start': timestamp.split(' --> ')[0],
                    'end': timestamp.split(' --> ')[1],
                    'text': clean_text.strip()
                })
        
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

def estimate_processing_time(file_size_mb, video_duration_seconds=None):
    """Estimate processing time based on file size and duration"""
    base_time = file_size_mb * 2  # 2 seconds per MB as base
    if video_duration_seconds:
        base_time += video_duration_seconds * 0.5  # Add 0.5 seconds per second of video
    return max(base_time, 30)  # Minimum 30 seconds

def process_video_simple_log(video_path, filename, session_id):
    """Process video with simple text logging"""
    write_simple_log(session_id, f"영상 처리 시작: {filename}")
    
    # Register this process as active
    active_processes[session_id] = {
        'type': 'video',
        'cancelled': False,
        'filename': filename
    }
    
    try:
        # Step 1: Extract Audio
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "처리가 중단되었습니다.")
            return
            
        write_simple_log(session_id, "음성 추출 중...")
        video_clip = VideoFileClip(video_path)
        duration = video_clip.duration
        write_simple_log(session_id, f"영상 길이: {duration:.1f}초")
        
        audio_path = video_path + ".mp3"
        video_clip.audio.write_audiofile(audio_path, verbose=False, logger=None)
        video_clip.close()
        write_simple_log(session_id, "음성 추출 완료")
        
        # Step 2: Load Whisper Model
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "처리가 중단되었습니다.")
            # Clean up files
            if os.path.exists(video_path):
                os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)
            return
            
        write_simple_log(session_id, "음성 인식 모델 로드 중...")
        model = whisper.load_model("base")
        write_simple_log(session_id, "모델 로드 완료")
        
        # Step 3: Transcribe
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "처리가 중단되었습니다.")
            # Clean up files
            if os.path.exists(video_path):
                os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)
            return
            
        write_simple_log(session_id, "음성 인식 시작...")
        result = model.transcribe(audio_path, language='ko')
        total_segments = len(result['segments'])
        lang_detected = result['language']
        write_simple_log(session_id, f"음성 인식 완료 - 총 {total_segments}개 세그먼트 발견 (언어: {lang_detected})")
        
        # Step 4: Translate segments
        write_simple_log(session_id, "번역 시작...")
        processed_results = []
        
        for i, segment in enumerate(result['segments']):
            # Check for cancellation before each segment
            if active_processes.get(session_id, {}).get('cancelled'):
                write_simple_log(session_id, "번역이 중단되었습니다.")
                # Clean up files
                if os.path.exists(video_path):
                    os.remove(video_path)
                if os.path.exists(audio_path):
                    os.remove(audio_path)
                return
                
            current_num = i + 1
            original_text = segment['text']
            
            write_simple_log(session_id, f"[{current_num}/{total_segments}] 원문: {original_text}")
            
            try:
                translation, target_lang_name = translate_text_video(original_text, lang_detected)
                write_simple_log(session_id, f"[{current_num}/{total_segments}] 번역: {translation}")
            except Exception as e:
                translation = f"[번역 오류: {str(e)}]"
                write_simple_log(session_id, f"[{current_num}/{total_segments}] 오류: {str(e)}")
            
            segment_data = {
                'start': format_time(segment['start']),
                'end': format_time(segment['end']),
                'lang': LANGUAGES.get(lang_detected, "Unknown"),
                'text': original_text,
                'translation': translation
            }
            processed_results.append(segment_data)
            
        # Step 5: Create SRT file
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "처리가 중단되었습니다.")
            # Clean up files
            if os.path.exists(video_path):
                os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)
            return
            
        write_simple_log(session_id, "자막 파일 생성 중...")
        srt_filename = os.path.splitext(filename)[0] + ".srt"
        create_srt(processed_results, srt_filename)
        write_simple_log(session_id, f"처리 완료! 파일: {srt_filename}")
        
        # Clean up files
        os.remove(video_path)
        os.remove(audio_path)
        write_simple_log(session_id, "임시 파일 정리 완료")
        
    except Exception as e:
        write_simple_log(session_id, f"오류 발생: {str(e)}")
        import traceback
        print(f"[VIDEO ERROR] Traceback: {traceback.format_exc()}", flush=True)
    finally:
        # Remove from active processes
        if session_id in active_processes:
            del active_processes[session_id]

def write_simple_log(session_id, message):
    """Simple text file logging"""
    from datetime import datetime
    log_file = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_log.txt")
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {message}\n")
        f.flush()
    
    print(f"[LOG] {message}", flush=True)

def process_srt_simple_log(srt_path, filename, session_id):
    """Process SRT translation with simple text logging"""
    write_simple_log(session_id, f"번역 시작: {filename}")
    
    # Register this process as active
    active_processes[session_id] = {
        'type': 'srt',
        'cancelled': False,
        'filename': filename
    }
    
    try:
        # Parse SRT file
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "번역이 중단되었습니다.")
            return
            
        write_simple_log(session_id, "SRT 파일 분석 중...")
        segments = parse_srt_file(srt_path)
        total_segments = len(segments)
        write_simple_log(session_id, f"총 {total_segments}개 세그먼트 발견")
        
        # Translate each segment
        translated_segments = []
        for i, segment in enumerate(segments):
            # Check for cancellation before each segment
            if active_processes.get(session_id, {}).get('cancelled'):
                write_simple_log(session_id, "번역이 중단되었습니다.")
                # Clean up uploaded file
                if os.path.exists(srt_path):
                    os.remove(srt_path)
                return
                
            current_num = i + 1
            original_text = segment['text']
            write_simple_log(session_id, f"[{current_num}/{total_segments}] 원문: {original_text}")
            
            try:
                translated_text = translate_text_srt(original_text)
                write_simple_log(session_id, f"[{current_num}/{total_segments}] 번역: {translated_text}")
            except Exception as e:
                translated_text = f"[번역 오류: {str(e)}]"
                write_simple_log(session_id, f"[{current_num}/{total_segments}] 오류: {str(e)}")
            
            translated_segments.append({
                'index': segment['index'],
                'start': segment['start'],
                'end': segment['end'],
                'text': translated_text
            })
        
        # Create final translated SRT file
        if active_processes.get(session_id, {}).get('cancelled'):
            write_simple_log(session_id, "번역이 중단되었습니다.")
            # Clean up uploaded file
            if os.path.exists(srt_path):
                os.remove(srt_path)
            return
            
        write_simple_log(session_id, "최종 SRT 파일 생성 중...")
        translated_filename = create_translated_srt(translated_segments, filename)
        write_simple_log(session_id, f"번역 완료! 파일: {translated_filename}")
        
        # Clean up uploaded file
        os.remove(srt_path)
        
    except Exception as e:
        write_simple_log(session_id, f"오류 발생: {str(e)}")
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}", flush=True)
    finally:
        # Remove from active processes
        if session_id in active_processes:
            del active_processes[session_id]
    

# --- WebSocket Events ---
@socketio.on('connect')
def handle_connect():
    print('[WEBSOCKET] Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('[WEBSOCKET] Client disconnected')

@socketio.on('join_session')
def handle_join_session(data):
    session_id = data['session_id']
    join_room(session_id)
    print(f"[WEBSOCKET] Client joined room: {session_id}")
    emit('joined_session', {'session_id': session_id})
    print(f"[WEBSOCKET] Sent joined_session confirmation for: {session_id}")
    
    # Send a test message immediately after joining
    emit('progress_update', {
        'step': 'connected',
        'message': '연결됨!',
        'progress': 1,
        'session_id': session_id
    })
    
    # Test sending a few more messages to see if they come through
    import threading
    def send_test_messages():
        time.sleep(2)
        print(f"[DEBUG] Sending test message 1")
        with app.app_context():
            socketio.emit('progress_update', {
                'step': 'test1',
                'message': '테스트 1!',
                'progress': 10,
                'session_id': session_id
            }, room=session_id)
        
        time.sleep(2)
        print(f"[DEBUG] Sending test message 2")
        with app.app_context():
            socketio.emit('progress_update', {
                'step': 'test2', 
                'message': '테스트 2!',
                'progress': 20,
                'session_id': session_id
            })  # broadcast
        
    test_thread = threading.Thread(target=send_test_messages)
    test_thread.start()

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
        # Save video and get session ID
        import uuid
        session_id = str(uuid.uuid4())
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_{file.filename}")
        file.save(video_path)
        
        # Get file size for time estimation
        file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
        estimated_time = estimate_processing_time(file_size_mb)
        
        # Start simple background processing
        thread = threading.Thread(
            target=process_video_simple_log,
            args=(video_path, file.filename, session_id)
        )
        thread.start()
        
        return render_template('index.html', 
                             session_id=session_id, 
                             estimated_time=int(estimated_time),
                             processing_video_simple=True)

    return "Invalid file type", 400

@app.route('/upload_srt', methods=['POST'])
def upload_srt():
    print("=" * 50, flush=True)
    print("SRT UPLOAD ROUTE HIT!", flush=True)
    print("=" * 50, flush=True)
    if 'srt' not in request.files:
        print("ERROR: No srt file in request", flush=True)
        return "No file part", 400
    file = request.files['srt']
    print(f"File received: {file.filename}", flush=True)
    if file.filename == '':
        print("ERROR: No filename", flush=True)
        return "No selected file", 400

    if file and allowed_file(file.filename, {'srt'}):
        print("File is valid SRT", flush=True)
        # Save SRT and get session ID for real-time updates
        import uuid
        session_id = str(uuid.uuid4())
        print(f"Generated session ID: {session_id}", flush=True)
        srt_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_{file.filename}")
        file.save(srt_path)
        print(f"File saved to: {srt_path}", flush=True)
        
        # Get file size for time estimation
        file_size_mb = os.path.getsize(srt_path) / (1024 * 1024)
        estimated_time = max(file_size_mb * 5, 10)  # 5 seconds per MB, minimum 10 seconds
        print(f"Estimated time: {estimated_time}s", flush=True)
        
        # Start simple background task for logging
        print("Starting simple background task...", flush=True)
        thread = threading.Thread(
            target=process_srt_simple_log,
            args=(srt_path, file.filename, session_id)
        )
        thread.start()
        print("Background task started", flush=True)
        
        # Return page with session ID for log polling
        return render_template('index.html', 
                             session_id=session_id,
                             filename=file.filename,
                             processing_srt_simple=True)

    print("ERROR: Invalid file type", flush=True)
    return "Invalid file type", 400

@app.route('/logs/<session_id>')
def get_logs(session_id):
    """Get translation logs for a session"""
    from flask import jsonify
    log_file = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_log.txt")
    
    try:
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            lines = content.strip().split('\n') if content.strip() else []
            completed = '번역 완료!' in content
            error = '오류 발생:' in content
            
            return jsonify({
                'logs': lines,
                'completed': completed,
                'error': error
            })
        else:
            return jsonify({
                'logs': ['번역 준비 중...'],
                'completed': False,
                'error': False
            })
    except Exception as e:
        print(f"[LOG ERROR] {str(e)}", flush=True)
        return jsonify({
            'logs': [f'로그 읽기 오류: {str(e)}'],
            'completed': False,
            'error': True
        })

@app.route('/cancel/<session_id>', methods=['POST'])
def cancel_processing(session_id):
    """Cancel active processing for a session"""
    from flask import jsonify
    
    if session_id in active_processes:
        active_processes[session_id]['cancelled'] = True
        write_simple_log(session_id, "사용자가 처리를 중단했습니다.")
        return jsonify({
            'success': True,
            'message': '처리 중단 요청이 전송되었습니다.'
        })
    else:
        return jsonify({
            'success': False,
            'message': '진행 중인 처리를 찾을 수 없습니다.'
        })

@app.route('/status/<session_id>/process')
def get_process_status(session_id):
    """Get current processing status"""
    from flask import jsonify
    
    if session_id in active_processes:
        return jsonify({
            'active': True,
            'type': active_processes[session_id]['type'],
            'filename': active_processes[session_id]['filename'],
            'cancelled': active_processes[session_id]['cancelled']
        })
    else:
        return jsonify({
            'active': False,
            'type': None,
            'filename': None,
            'cancelled': False
        })

@app.route('/transcriptions/<filename>')
def download_srt(filename):
    return send_from_directory(app.config['TRANSCRIPTION_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    print("=" * 80)
    print("FLASK APPLICATION STARTING!!!")
    print("VERSION: CLAUDE DEBUG 1.0")
    print("=" * 80)
    
    # Ensure folders exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(TRANSCRIPTION_FOLDER, exist_ok=True)
    
    print("Starting server on http://localhost:5002")
    print("Ready to accept requests...")
    
    # To run this app:
    # 1. Make sure you are in the conda environment: conda activate translator-env
    # 2. Run the app: python app.py
    socketio.run(app, debug=True, port=5002, use_reloader=False)  # Enable debug for better logging

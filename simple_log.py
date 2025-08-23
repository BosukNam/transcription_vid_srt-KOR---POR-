import os
import time
from datetime import datetime

def write_simple_log(session_id, message):
    """Simple text file logging"""
    log_file = f"uploads/{session_id}_log.txt"
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {message}\n")
        f.flush()
    
    print(f"[LOG] {message}", flush=True)

def read_simple_log(session_id):
    """Read log file content"""
    log_file = f"uploads/{session_id}_log.txt"
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8') as f:
            return f.read()
    return ""

# Test
if __name__ == "__main__":
    session_id = "test-456"
    
    write_simple_log(session_id, "번역 시작")
    write_simple_log(session_id, "첫 번째 문장: 안녕하세요 → Olá")
    write_simple_log(session_id, "두 번째 문장: 감사합니다 → Obrigado")
    write_simple_log(session_id, "번역 완료!")
    
    content = read_simple_log(session_id)
    print("=" * 40)
    print("LOG CONTENT:")
    print(content)
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room, rooms
import logging
import socket
import os
from ai_detector_v2 import detect_ai_text, initialize_detector
from grammar_corrector import correct_text

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Store active rooms and participants
# Structure: {room_id: {'interviewer': sid, 'candidates': [sid1, sid2], 'interviewer_name': str}}
active_rooms = {}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/room/<room_id>')
def room(room_id):
    print("==================")
    print(room_id)
    return render_template('index.html', room_id=room_id)

# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    logger.info(f'Client connected: {request.sid}')
    emit('connected', {'sid': request.sid})

@socketio.on('disconnect')
def handle_disconnect():
    logger.info(f'Client disconnected: {request.sid}')
    # Remove user from all rooms
    user_rooms = [room for room in rooms() if room != request.sid]
    for room in user_rooms:
        leave_room(room)
        if room in active_rooms:
            # Check if disconnected user was interviewer or candidate
            if active_rooms[room].get('interviewer') == request.sid:
                # Interviewer left - notify all candidates and close room
                emit('interviewer-left', {'message': 'Interviewer has left the interview'}, room=room)
                # Clean up room
                del active_rooms[room]
            elif request.sid in active_rooms[room].get('candidates', []):
                # Candidate left
                active_rooms[room]['candidates'].remove(request.sid)
                emit('user-left', {'sid': request.sid}, room=room, skip_sid=request.sid)
                # Clean up empty room
                if len(active_rooms[room]['candidates']) == 0 and not active_rooms[room].get('interviewer'):
                    del active_rooms[room]

@socketio.on('join-room')
def handle_join_room(data):
    room_id = data['room']
    username = data.get('username', 'Anonymous')
    role = data.get('role', 'candidate')  # 'interviewer' or 'candidate'
    
    join_room(room_id)
    
    # Initialize room if it doesn't exist and user is creating it
    if room_id not in active_rooms:
        if role == 'interviewer':
            active_rooms[room_id] = {
                'interviewer': request.sid,
                'interviewer_name': username,
                'candidates': []
            }
            logger.info(f'Interviewer {request.sid} ({username}) created room {room_id}')
            
            # Send confirmation to interviewer
            emit('role-assigned', {
                'role': 'interviewer',
                'room': room_id,
                'username': username
            })
            
            # Send room info
            emit('room-info', {
                'room': room_id,
                'role': 'interviewer',
                'participants': 1,
                'interviewer_name': username
            })
        else:
            # Candidate trying to join non-existent room
            emit('error', {'message': 'Room does not exist. Please check the room ID.'})
            leave_room(room_id)
            return
    else:
        # Room exists
        if role == 'interviewer':
            # Another interviewer trying to join
            emit('error', {'message': 'This room already has an interviewer.'})
            leave_room(room_id)
            return
        else:
            # Candidate joining existing room
            existing_users = []
            if active_rooms[room_id].get('interviewer'):
                existing_users.append({
                    'sid': active_rooms[room_id]['interviewer'],
                    'role': 'interviewer',
                    'username': active_rooms[room_id]['interviewer_name']
                })
            for candidate_sid in active_rooms[room_id]['candidates']:
                existing_users.append({
                    'sid': candidate_sid,
                    'role': 'candidate'
                })
            
            # Add candidate to room
            active_rooms[room_id]['candidates'].append(request.sid)
            
            logger.info(f'Candidate {request.sid} ({username}) joined room {room_id}')
            
            # Send existing users to new candidate
            emit('existing-users', {
                'users': existing_users,
                'username': username
            })
            
            # Send role assignment
            emit('role-assigned', {
                'role': 'candidate',
                'room': room_id,
                'username': username
            })
            
            # Notify existing users about new candidate
            emit('user-joined', {
                'sid': request.sid,
                'username': username,
                'role': 'candidate'
            }, room=room_id, skip_sid=request.sid)
            
            # Send room info to everyone
            total_participants = 1 + len(active_rooms[room_id]['candidates'])
            emit('room-info', {
                'room': room_id,
                'role': 'candidate',
                'participants': total_participants,
                'interviewer_name': active_rooms[room_id]['interviewer_name']
            }, room=room_id)

@socketio.on('leave-room')
def handle_leave_room(data):
    room_id = data['room']
    leave_room(room_id)
    
    if room_id in active_rooms:
        # Check if leaving user is interviewer or candidate
        if active_rooms[room_id].get('interviewer') == request.sid:
            # Interviewer leaving - notify all and close room
            emit('interviewer-left', {'message': 'Interviewer has ended the interview'}, room=room_id)
            del active_rooms[room_id]
        elif request.sid in active_rooms[room_id].get('candidates', []):
            # Candidate leaving
            active_rooms[room_id]['candidates'].remove(request.sid)
            emit('user-left', {'sid': request.sid}, room=room_id)
            
            # Clean up empty room
            if len(active_rooms[room_id]['candidates']) == 0 and not active_rooms[room_id].get('interviewer'):
                del active_rooms[room_id]
    
    logger.info(f'User {request.sid} left room {room_id}')

# WebRTC signaling events
@socketio.on('offer')
def handle_offer(data):
    logger.info(f'Offer from {request.sid} to {data["target"]}')
    emit('offer', {
        'offer': data['offer'],
        'sender': request.sid
    }, room=data['target'])

@socketio.on('answer')
def handle_answer(data):
    logger.info(f'Answer from {request.sid} to {data["target"]}')
    emit('answer', {
        'answer': data['answer'],
        'sender': request.sid
    }, room=data['target'])

@socketio.on('ice-candidate')
def handle_ice_candidate(data):
    logger.info(f'ICE candidate from {request.sid} to {data["target"]}')
    emit('ice-candidate', {
        'candidate': data['candidate'],
        'sender': request.sid
    }, room=data['target'])

@socketio.on('toggle-audio')
def handle_toggle_audio(data):
    room_id = data['room']
    emit('user-audio-toggle', {
        'sid': request.sid,
        'enabled': data['enabled']
    }, room=room_id, skip_sid=request.sid)

@socketio.on('toggle-video')
def handle_toggle_video(data):
    room_id = data['room']
    emit('user-video-toggle', {
        'sid': request.sid,
        'enabled': data['enabled']
    }, room=room_id, skip_sid=request.sid)
    
def get_local_ip():
    """Get the actual local IP address of this machine"""
    try:
        # Create a socket to determine the local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # Connect to Google DNS to get local IP
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "localhost"

@socketio.on('candidate-speech')
def handle_candidate_speech(data):
    """Handle transcribed speech from candidate"""
    room_id = data['room']
    transcript = data['transcript']
    confidence = data.get('confidence', 0)
    
    logger.info(f'📝 Original transcript from candidate: {transcript}')
    
    # ========================================
    # STEP 1: Correct grammar and context errors
    # ========================================
    correction_result = correct_text(transcript, method="auto")
    corrected_transcript = correction_result['corrected']
    
    if correction_result['changes_made']:
        logger.info(f'✅ Grammar corrected ({correction_result["method_used"]})')
        logger.info(f'✨ Corrected transcript: {corrected_transcript}')
    else:
        logger.info(f'ℹ️ No corrections needed')
    
    # ========================================
    # STEP 2: Perform AI detection on CORRECTED text
    # ========================================
    ai_detection_result = detect_ai_text(corrected_transcript)
    
    # Send to interviewer with AI detection results
    if room_id in active_rooms:
        interviewer_sid = active_rooms[room_id].get('interviewer')
        if interviewer_sid:
            emit('candidate-transcript', {
                'transcript': transcript,  # Original transcript for display
                'corrected_transcript': corrected_transcript,  # Corrected version
                'correction_info': {
                    'method': correction_result['method_used'],
                    'changes_made': correction_result['changes_made']
                },
                'confidence': confidence,
                'timestamp': data.get('timestamp'),
                'candidate_sid': request.sid,
                'ai_detection': ai_detection_result
            }, room=interviewer_sid)
            
if __name__ == '__main__':
    # Initialize AI detector on startup
    print("🤖 Initializing AI text detection model...")
    if initialize_detector():
        print("✅ AI detection model loaded and ready")
    else:
        print("⚠️  AI detection model failed to load (will continue without it)")

    port = int(os.environ.get('PORT', 5000))

    # Detect cloud environment (Railway, Render, HuggingFace Spaces, etc.)
    is_cloud = any(os.environ.get(v) for v in [
        'RAILWAY_ENVIRONMENT', 'RENDER', 'DYNO', 'SPACE_ID', 'FLY_APP_NAME', 'CLOUD_DEPLOYMENT'
    ])

    if is_cloud:
        # Cloud platforms handle HTTPS — no SSL cert needed
        print(f"☁️  Cloud deployment detected. Starting on port {port}...")
        socketio.run(app, host='0.0.0.0', port=port, debug=False, allow_unsafe_werkzeug=True)
    else:
        local_ip = get_local_ip()
        # Check if SSL certificates exist for local HTTPS
        if os.path.exists('cert.pem') and os.path.exists('key.pem'):
            print("🔒 Starting HTTPS server with SSL...")
            print(f"📱 Access from your phone: https://{local_ip}:5000")
            print("⚠️  You'll see a security warning - click 'Advanced' and 'Proceed'")
            socketio.run(app, host='0.0.0.0', port=5000, debug=True,
                        certfile='cert.pem', keyfile='key.pem', allow_unsafe_werkzeug=True)
        else:
            print("⚠️  Running HTTP server (WebRTC features limited on mobile)")
            print(f"💻 Access from your computer: http://{local_ip}:5000")
            socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)

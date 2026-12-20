// Configuration
const configuration = {
    iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' }
    ]
};

// Global variables
let socket;
let localStream;
let peerConnections = {};
let currentRoom = null;
let currentUsername = null;
let currentRole = 'interviewer'; // 'interviewer' or 'candidate'
let recognition = null; // Speech recognition instance
let isRecognitionActive = false;

// DOM elements
const joinScreen = document.getElementById('join-screen');
const meetingScreen = document.getElementById('meeting-screen');
const usernameInput = document.getElementById('username');
const roomIdInput = document.getElementById('room-id');
const joinBtn = document.getElementById('join-btn');
const leaveBtn = document.getElementById('leave-btn');
const localVideo = document.getElementById('local-video');
const remoteVideosContainer = document.getElementById('remote-videos');
const toggleAudioBtn = document.getElementById('toggle-audio');
const toggleVideoBtn = document.getElementById('toggle-video');
const shareScreenBtn = document.getElementById('share-screen');
const roomNameSpan = document.getElementById('room-name');
const userRoleSpan = document.getElementById('user-role');
const roomLabelSpan = document.getElementById('room-label');
const roleBtns = document.querySelectorAll('.role-btn');
const transcriptPanel = document.getElementById('transcript-panel');
const transcriptContent = document.getElementById('transcript-content');

// Initialize Socket.IO
function initSocket() {
    socket = io();

    socket.on('connect', () => {
        console.log('Connected to signaling server');
    });

    socket.on('role-assigned', (data) => {
        console.log('Role assigned:', data.role);
        currentRole = data.role;
        updateRoleDisplay();
    });

    socket.on('error', (data) => {
        alert(data.message);
        leaveRoom();
    });

    socket.on('interviewer-left', (data) => {
        alert(data.message);
        leaveRoom();
    });

    socket.on('existing-users', async (data) => {
        console.log('Existing users:', data.users);
        for (const user of data.users) {
            await createPeerConnection(user.sid, true, user);
        }
    });

    socket.on('user-joined', async (data) => {
        console.log('User joined:', data.sid);
        await createPeerConnection(data.sid, false, data);
    });

    socket.on('user-left', (data) => {
        console.log('User left:', data.sid);
        removePeerConnection(data.sid);
    });

    socket.on('offer', async (data) => {
        console.log('Received offer from:', data.sender);
        await handleOffer(data.offer, data.sender);
    });

    socket.on('answer', async (data) => {
        console.log('Received answer from:', data.sender);
        await handleAnswer(data.answer, data.sender);
    });

    socket.on('ice-candidate', async (data) => {
        console.log('Received ICE candidate from:', data.sender);
        await handleIceCandidate(data.candidate, data.sender);
    });

    socket.on('room-info', (data) => {
        updateRoomInfo(data);
    });

    socket.on('candidate-transcript', (data) => {
        // Interviewer receives candidate's transcription
        displayTranscript(data);
    });
}

// Update role display
function updateRoleDisplay() {
    const roleText = currentRole === 'interviewer' ? 'Interviewer' : 'Candidate';
    userRoleSpan.textContent = roleText;

    if (currentRole === 'interviewer') {
        leaveBtn.querySelector('.btn-text').textContent = 'End Interview';
    } else {
        leaveBtn.querySelector('.btn-text').textContent = 'Leave Interview';
    }
}

// Get local media stream
async function getLocalStream() {
    try {
        localStream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 1280 },
                height: { ideal: 720 }
            },
            audio: {
                echoCancellation: true,
                noiseSuppression: true
            }
        });

        localVideo.srcObject = localStream;
        return true;
    } catch (error) {
        console.error('Error accessing media devices:', error);
        alert('Unable to access camera/microphone. Please check permissions.');
        return false;
    }
}

// Create peer connection
async function createPeerConnection(userId, isInitiator, userData = {}) {
    try {
        const peerConnection = new RTCPeerConnection(configuration);
        peerConnections[userId] = peerConnection;

        // Add local stream tracks
        localStream.getTracks().forEach(track => {
            peerConnection.addTrack(track, localStream);
        });

        // Handle ICE candidates
        peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                socket.emit('ice-candidate', {
                    target: userId,
                    candidate: event.candidate
                });
            }
        };

        // Handle remote stream
        peerConnection.ontrack = (event) => {
            console.log('Received remote track from:', userId);
            addRemoteVideo(userId, event.streams[0], userData);
        };

        // Handle connection state changes
        peerConnection.onconnectionstatechange = () => {
            console.log(`Connection state with ${userId}:`, peerConnection.connectionState);
        };

        // If initiator, create and send offer
        if (isInitiator) {
            const offer = await peerConnection.createOffer();
            await peerConnection.setLocalDescription(offer);

            socket.emit('offer', {
                target: userId,
                offer: offer
            });
        }

    } catch (error) {
        console.error('Error creating peer connection:', error);
    }
}

// Handle received offer
async function handleOffer(offer, senderId) {
    try {
        const peerConnection = peerConnections[senderId];
        await peerConnection.setRemoteDescription(new RTCSessionDescription(offer));

        const answer = await peerConnection.createAnswer();
        await peerConnection.setLocalDescription(answer);

        socket.emit('answer', {
            target: senderId,
            answer: answer
        });
    } catch (error) {
        console.error('Error handling offer:', error);
    }
}

// Handle received answer
async function handleAnswer(answer, senderId) {
    try {
        const peerConnection = peerConnections[senderId];
        await peerConnection.setRemoteDescription(new RTCSessionDescription(answer));
    } catch (error) {
        console.error('Error handling answer:', error);
    }
}

// Handle ICE candidate
async function handleIceCandidate(candidate, senderId) {
    try {
        const peerConnection = peerConnections[senderId];
        await peerConnection.addIceCandidate(new RTCIceCandidate(candidate));
    } catch (error) {
        console.error('Error handling ICE candidate:', error);
    }
}

// Add remote video
function addRemoteVideo(userId, stream, userData = {}) {
    // Remove existing video if any
    removeRemoteVideo(userId);

    const videoWrapper = document.createElement('div');
    videoWrapper.className = 'video-wrapper';
    videoWrapper.id = `video-wrapper-${userId}`;

    const video = document.createElement('video');
    video.srcObject = stream;
    video.autoplay = true;
    video.playsinline = true;
    video.id = `video-${userId}`;

    const label = document.createElement('div');
    label.className = 'video-label';

    // Set label based on role
    if (userData.role === 'interviewer') {
        label.innerHTML = `👔 ${userData.username || 'Interviewer'}`;
    } else if (userData.role === 'candidate') {
        label.innerHTML = `🎓 ${userData.username || 'Candidate'}`;
    } else {
        label.textContent = `User ${userId.substring(0, 8)}`;
    }

    videoWrapper.appendChild(video);
    videoWrapper.appendChild(label);
    remoteVideosContainer.appendChild(videoWrapper);
}

// Remove remote video
function removeRemoteVideo(userId) {
    const videoWrapper = document.getElementById(`video-wrapper-${userId}`);
    if (videoWrapper) {
        videoWrapper.remove();
    }
}

// Remove peer connection
function removePeerConnection(userId) {
    if (peerConnections[userId]) {
        peerConnections[userId].close();
        delete peerConnections[userId];
    }
    removeRemoteVideo(userId);
}

// Update room info
function updateRoomInfo(data) {
    roomNameSpan.textContent = data.room;
    userRoleSpan.textContent = currentRole === 'interviewer' ? 'Interviewer' : 'Candidate';
}

// Join room
async function joinRoom() {
    const username = usernameInput.value.trim();
    const roomId = roomIdInput.value.trim();

    if (!username) {
        alert('Please enter your name');
        return;
    }

    if (currentRole === 'candidate' && !roomId) {
        alert('Please enter the room ID provided by the interviewer');
        return;
    }

    // Get local stream first
    const streamObtained = await getLocalStream();
    if (!streamObtained) return;

    currentUsername = username;

    // Generate room ID for interviewer if not provided
    if (currentRole === 'interviewer' && !roomId) {
        currentRoom = generateRoomId();
        roomIdInput.value = currentRoom;
    } else {
        currentRoom = roomId;
    }

    // Switch screens
    joinScreen.classList.remove('active');
    meetingScreen.classList.add('active');

    // Join room via socket
    socket.emit('join-room', {
        room: currentRoom,
        username: username,
        role: currentRole
    });

    // Start speech recognition for candidates
    if (currentRole === 'candidate') {
        setTimeout(() => {
            startSpeechRecognition();
        }, 1000);
    }

    // Show transcript panel for interviewers
    if (currentRole === 'interviewer') {
        transcriptPanel.classList.remove('hidden');
    }
}

// Leave room
function leaveRoom() {
    // Stop speech recognition FIRST (before clearing currentRoom)
    stopSpeechRecognition();

    // Emit leave event
    if (currentRoom) {
        socket.emit('leave-room', { room: currentRoom });
    }

    // Close all peer connections
    Object.keys(peerConnections).forEach(userId => {
        removePeerConnection(userId);
    });

    // Stop local stream
    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
        localStream = null;
    }

    // Clear remote videos
    remoteVideosContainer.innerHTML = '';

    // Hide and reset transcript panel
    transcriptPanel.classList.add('hidden');
    transcriptContent.innerHTML = '<p class="transcript-empty">Candidate transcriptions will appear here...</p>';

    // Reset statistics
    totalResponses = 0;
    aiDetected = 0;
    document.getElementById('total-responses').textContent = '0';
    document.getElementById('ai-detected').textContent = '0';

    // Reset state
    currentRoom = null;
    currentUsername = null;

    // Switch screens
    meetingScreen.classList.remove('active');
    joinScreen.classList.add('active');
}

// Toggle audio
function toggleAudio() {
    if (localStream) {
        const audioTrack = localStream.getAudioTracks()[0];
        if (audioTrack) {
            audioTrack.enabled = !audioTrack.enabled;
            toggleAudioBtn.classList.toggle('active');

            const label = toggleAudioBtn.querySelector('.label');
            label.textContent = audioTrack.enabled ? 'Mute' : 'Unmute';

            socket.emit('toggle-audio', {
                room: currentRoom,
                enabled: audioTrack.enabled
            });
        }
    }
}

// Toggle video
function toggleVideo() {
    if (localStream) {
        const videoTrack = localStream.getVideoTracks()[0];
        if (videoTrack) {
            videoTrack.enabled = !videoTrack.enabled;
            toggleVideoBtn.classList.toggle('active');

            const label = toggleVideoBtn.querySelector('.label');
            label.textContent = videoTrack.enabled ? 'Stop Video' : 'Start Video';

            socket.emit('toggle-video', {
                room: currentRoom,
                enabled: videoTrack.enabled
            });
        }
    }
}

// Share screen (basic implementation)
async function shareScreen() {
    try {
        const screenStream = await navigator.mediaDevices.getDisplayMedia({
            video: true
        });

        const screenTrack = screenStream.getVideoTracks()[0];

        // Replace video track in all peer connections
        Object.values(peerConnections).forEach(pc => {
            const sender = pc.getSenders().find(s => s.track.kind === 'video');
            if (sender) {
                sender.replaceTrack(screenTrack);
            }
        });

        // Replace local video
        const localVideoTrack = localStream.getVideoTracks()[0];
        localVideo.srcObject = screenStream;

        // When screen sharing stops, revert to camera
        screenTrack.onended = () => {
            Object.values(peerConnections).forEach(pc => {
                const sender = pc.getSenders().find(s => s.track.kind === 'video');
                if (sender) {
                    sender.replaceTrack(localVideoTrack);
                }
            });
            localVideo.srcObject = localStream;
        };

    } catch (error) {
        console.error('Error sharing screen:', error);
    }
}

// Generate random room ID
function generateRoomId() {
    return Math.random().toString(36).substring(2, 10);
}

// Event listeners
joinBtn.addEventListener('click', joinRoom);
leaveBtn.addEventListener('click', leaveRoom);
toggleAudioBtn.addEventListener('click', toggleAudio);
toggleVideoBtn.addEventListener('click', toggleVideo);
shareScreenBtn.addEventListener('click', shareScreen);

// Role selection
roleBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        // Remove active class from all buttons
        roleBtns.forEach(b => b.classList.remove('active'));
        // Add active class to clicked button
        btn.classList.add('active');

        // Update current role
        currentRole = btn.dataset.role;

        // Update UI based on role
        if (currentRole === 'interviewer') {
            roomLabelSpan.textContent = 'Room ID (will be generated)';
            roomIdInput.placeholder = 'Auto-generated';
            roomIdInput.value = '';
            roomIdInput.disabled = true;
            joinBtn.textContent = 'Create Interview Room';
        } else {
            roomLabelSpan.textContent = 'Room ID (provided by interviewer)';
            roomIdInput.placeholder = 'Enter room ID';
            roomIdInput.disabled = false;
            joinBtn.textContent = 'Join Interview';
        }
    });
});

// Initialize interviewer mode as default
roomIdInput.disabled = true;

// Allow Enter key to join
usernameInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') joinRoom();
});
roomIdInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') joinRoom();
});

// Speech Recognition Functions
function initSpeechRecognition() {
    // Check browser support
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        console.error('Speech recognition not supported in this browser');
        return false;
    }

    recognition = new SpeechRecognition();

    // ========================================
    // ACCURACY ENHANCEMENTS (matching HTML example)
    // ========================================
    recognition.continuous = true;
    recognition.interimResults = false; // Changed to false for cleaner final results
    recognition.maxAlternatives = 3;
    recognition.lang = 'en-US';

    // Add language variants for better recognition
    // You can change this based on candidate's accent
    // recognition.lang = 'en-GB'; // British English
    // recognition.lang = 'en-IN'; // Indian English
    // recognition.lang = 'en-AU'; // Australian English

    recognition.onstart = () => {
        console.log('✅ Speech recognition started');
        isRecognitionActive = true;
    };

    recognition.onresult = (event) => {
        // Process only from the last result index to avoid duplicates
        let transcript = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
            // Simply append the best transcript (index 0)
            transcript += event.results[i][0].transcript;
        }

        // Send transcript if meaningful (matching HTML simple approach)
        if (currentRole === 'candidate' && transcript.trim().length > 0) {
            const confidence = event.results[0][0].confidence || 1.0;
            console.log(`Transcript: "${transcript}" | Confidence: ${(confidence * 100).toFixed(1)}%`);
            sendTranscriptToServer(transcript, confidence);
        }
    };

    recognition.onerror = (event) => {
        console.error('❌ Speech recognition error:', event.error);

        if (event.error === 'no-speech') {
            console.log('ℹ️ No speech detected - will auto-restart');
        } else if (event.error === 'network') {
            console.error('⚠️ Network error - speech recognition requires internet');
        } else if (event.error === 'aborted') {
            console.log('ℹ️ Recognition aborted - will auto-restart if still in meeting');
        } else if (event.error === 'audio-capture') {
            console.error('⚠️ Audio capture error - check microphone permissions');
        }
        // Note: onend will be called after onerror, which handles restart
    };

    recognition.onend = () => {
        console.log('🔄 Speech recognition ended');
        isRecognitionActive = false;

        // Auto-restart if still in meeting as candidate
        if (currentRoom && currentRole === 'candidate') {
            console.log('⏰ Scheduling auto-restart in 500ms...');
            setTimeout(() => {
                // Double-check we're still in the meeting before restart
                if (currentRoom && currentRole === 'candidate' && !isRecognitionActive) {
                    try {
                        recognition.start();
                        console.log('✅ Speech recognition auto-restarted');
                    } catch (e) {
                        if (e.name === 'InvalidStateError') {
                            console.log('⚠️ Recognition already running, skipping restart');
                        } else {
                            console.error('❌ Restart failed:', e.message);
                            // Retry after longer delay
                            setTimeout(() => {
                                try {
                                    recognition.start();
                                    console.log('✅ Speech recognition restarted (retry)');
                                } catch (retryError) {
                                    console.error('❌ Retry also failed:', retryError.message);
                                }
                            }, 1000);
                        }
                    }
                } else {
                    console.log('ℹ️ Auto-restart skipped (no longer in meeting or already active)');
                }
            }, 500);
        }
    };

    return true;
}

function startSpeechRecognition() {
    // Check if using Deepgram (if config is loaded and has API key)
    if (typeof STT_CONFIG !== 'undefined' && STT_CONFIG.engine === 'deepgram' && STT_CONFIG.deepgramApiKey) {
        console.log('🚀 Starting Deepgram STT (High Accuracy)');

        if (typeof DeepgramSTT !== 'undefined') {
            DeepgramSTT.init(
                STT_CONFIG.deepgramApiKey,
                // On transcript callback
                (result) => {
                    if (result.isFinal && result.text.trim().length > 0) {
                        console.log(`Deepgram: "${result.text}" | Confidence: ${(result.confidence * 100).toFixed(1)}%`);
                        sendTranscriptToServer(result.text, result.confidence);
                    }
                },
                // On error callback
                (error) => {
                    console.error('Deepgram error, falling back to Web Speech API');
                    startWebSpeechRecognition();
                }
            );
        } else {
            console.warn('Deepgram library not loaded, using Web Speech API');
            startWebSpeechRecognition();
        }
    } else {
        // Use default Web Speech API
        startWebSpeechRecognition();
    }
}

function startWebSpeechRecognition() {
    if (!recognition) {
        const initialized = initSpeechRecognition();
        if (!initialized) {
            alert('Speech recognition is not supported in your browser. Please use Chrome, Edge, or Safari.');
            return;
        }
    }

    // Request microphone with enhanced audio settings (matching HTML example)
    navigator.mediaDevices.getUserMedia({
        audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true
        }
    }).then(() => {
        try {
            recognition.start();
            console.log('🎤 Web Speech API activated for candidate with enhanced audio');
        } catch (e) {
            console.log('Recognition already started or error:', e);
        }
    }).catch((error) => {
        console.error('Microphone access denied:', error);
        alert('Please allow microphone access for speech recognition');
    });
}

function stopSpeechRecognition() {
    // Stop Deepgram if active
    if (typeof DeepgramSTT !== 'undefined' && DeepgramSTT.isActive()) {
        DeepgramSTT.stop();
    }

    // Stop Web Speech API if active
    if (recognition && isRecognitionActive) {
        // Clear the room to prevent auto-restart in onend handler
        const wasInRoom = currentRoom;
        if (wasInRoom) {
            console.log('Stopping speech recognition permanently (leaving meeting)');
        }
        recognition.stop();
        isRecognitionActive = false;
        console.log('Speech recognition stopped');
    }
}

function sendTranscriptToServer(transcript, confidence) {
    if (!socket || !currentRoom) return;

    const data = {
        room: currentRoom,
        transcript: transcript.trim(),
        confidence: confidence || 0,
        timestamp: new Date().toISOString()
    };

    socket.emit('candidate-speech', data);
    console.log('Sent transcript to server:', transcript);
}

function displayTranscript(data) {
    // Remove empty message if it exists
    const emptyMsg = transcriptContent.querySelector('.transcript-empty');
    if (emptyMsg) {
        emptyMsg.remove();
    }

    // Show transcript panel
    if (transcriptPanel.classList.contains('hidden')) {
        transcriptPanel.classList.remove('hidden');
    }

    // Update statistics
    const totalResponsesElem = document.getElementById('total-responses');
    const aiDetectedElem = document.getElementById('ai-detected');

    const currentTotal = parseInt(totalResponsesElem.textContent) || 0;
    const currentAI = parseInt(aiDetectedElem.textContent) || 0;

    totalResponsesElem.textContent = currentTotal + 1;

    // Create transcript item
    const item = document.createElement('div');
    item.className = 'transcript-item';

    const time = new Date(data.timestamp);
    const timeStr = time.toLocaleTimeString();

    const confidencePercent = Math.round((data.confidence || 0) * 100);

    // Check if grammar corrections were made
    const correctionInfo = data.correction_info || {};
    const correctedTranscript = data.corrected_transcript || data.transcript;

    // Use corrected transcript if available, otherwise use original
    const displayTranscript = correctedTranscript;

    // Show correction indicator only if changes were made
    let correctionHTML = '';
    if (correctionInfo.changes_made) {
        correctionHTML = `
            <div class="grammar-correction" style="background: #f0f9ff; padding: 6px 10px; border-radius: 4px; margin-top: 6px; font-size: 12px; color: #0369a1;">
                ✨ Grammar corrected (${correctionInfo.method})
            </div>
        `;
    }

    // Check AI detection results
    const aiDetection = data.ai_detection;
    let aiWarningHTML = '';

    if (aiDetection && aiDetection.is_ai) {
        item.classList.add('ai-detected');

        // Update AI detected counter
        aiDetectedElem.textContent = currentAI + 1;

        // Play alert sound (optional)
        playAlertSound();

        aiWarningHTML = `<div class="ai-warning">⚠️ AI-Generated Content Detected</div>`;
    }

    item.innerHTML = `
        <div class="timestamp">🕐 ${timeStr}</div>
        <div class="text">"${displayTranscript}"</div>
        <div class="confidence">📊 Speech Accuracy: ${confidencePercent}%</div>
        ${correctionHTML}
        ${aiWarningHTML}
    `;

    // Add to top of transcript content
    transcriptContent.insertBefore(item, transcriptContent.firstChild);

    // Keep only last 20 transcripts
    const items = transcriptContent.querySelectorAll('.transcript-item');
    if (items.length > 20) {
        items[items.length - 1].remove();
    }
}

// Play alert sound for AI detection
function playAlertSound() {
    // Create a simple beep sound using Web Audio API
    try {
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        oscillator.frequency.value = 800;
        oscillator.type = 'sine';

        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);

        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.5);
    } catch (e) {
        console.log('Audio not available');
    }
}

// Initialize
initSocket();

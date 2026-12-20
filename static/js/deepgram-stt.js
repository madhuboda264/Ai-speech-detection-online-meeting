/**
 * Deepgram Speech-to-Text Integration
 * Free Tier: 45 hours/month - Much better accuracy than Web Speech API
 * 
 * Setup Instructions:
 * 1. Sign up at https://console.deepgram.com/signup
 * 2. Get your API key from https://console.deepgram.com/project/default/keys
 * 3. Add your API key to the .env file or pass it to initDeepgramSTT()
 */

let deepgramSocket = null;
let mediaRecorder = null;
let isDeepgramActive = false;

/**
 * Initialize Deepgram Speech-to-Text
 * @param {string} apiKey - Your Deepgram API key
 * @param {function} onTranscript - Callback function for transcripts
 * @param {function} onError - Callback function for errors
 */
function initDeepgramSTT(apiKey, onTranscript, onError) {
    const DEEPGRAM_URL = `wss://api.deepgram.com/v1/listen?punctuate=true&interim_results=true&language=en`;

    // Create WebSocket connection to Deepgram
    deepgramSocket = new WebSocket(DEEPGRAM_URL, ['token', apiKey]);

    deepgramSocket.onopen = () => {
        console.log('✅ Connected to Deepgram');
        isDeepgramActive = true;
        startMicrophoneStream();
    };

    deepgramSocket.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.channel) {
            const transcript = data.channel.alternatives[0].transcript;
            const confidence = data.channel.alternatives[0].confidence;
            const isFinal = data.is_final;

            if (transcript && transcript.trim().length > 0) {
                onTranscript({
                    text: transcript,
                    confidence: confidence,
                    isFinal: isFinal
                });
            }
        }
    };

    deepgramSocket.onerror = (error) => {
        console.error('❌ Deepgram error:', error);
        onError(error);
    };

    deepgramSocket.onclose = () => {
        console.log('🔌 Deepgram connection closed');
        isDeepgramActive = false;
    };
}

/**
 * Start capturing microphone audio and send to Deepgram
 */
async function startMicrophoneStream() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true,
                sampleRate: 16000 // Optimal for speech recognition
            }
        });

        mediaRecorder = new MediaRecorder(stream, {
            mimeType: 'audio/webm;codecs=opus'
        });

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0 && deepgramSocket && deepgramSocket.readyState === WebSocket.OPEN) {
                deepgramSocket.send(event.data);
            }
        };

        mediaRecorder.start(250); // Send audio chunks every 250ms
        console.log('🎤 Microphone streaming to Deepgram');
    } catch (error) {
        console.error('❌ Error accessing microphone:', error);
    }
}

/**
 * Stop Deepgram transcription
 */
function stopDeepgramSTT() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
        mediaRecorder.stream.getTracks().forEach(track => track.stop());
    }

    if (deepgramSocket) {
        deepgramSocket.close();
        deepgramSocket = null;
    }

    isDeepgramActive = false;
    console.log('⏹️ Deepgram STT stopped');
}

/**
 * Check if Deepgram is active
 */
function isDeepgramSTTActive() {
    return isDeepgramActive;
}

// Export functions for use in main app
window.DeepgramSTT = {
    init: initDeepgramSTT,
    stop: stopDeepgramSTT,
    isActive: isDeepgramSTTActive
};

/**
 * Speech-to-Text Configuration
 * Choose your preferred STT engine here
 */

const STT_CONFIG = {
    // Choose engine: 'webspeech' or 'deepgram'
    engine: 'webspeech',
    // Deepgram API Key (get from https://console.deepgram.com)
    // FREE TIER: 45 hours/month
    deepgramApiKey: '6cb0ddb1b610272e0fbebc128338e3d3c577470f', // Add your key here: 'YOUR_API_KEY_HERE'

    // Language settings
    language: 'en-US', // Options: en-US, en-GB, en-IN, en-AU

    // Recognition settings
    continuous: true,
    interimResults: true,
    maxAlternatives: 3,

    // Confidence threshold (0-1)
    minConfidence: 0.5, // Ignore results below this confidence
};

// Export config
window.STT_CONFIG = STT_CONFIG;

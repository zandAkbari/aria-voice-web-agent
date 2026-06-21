/**
 * Aria Frontend — Web Speech API (STT) + WebSocket client + Audio playback
 *
 * Handles:
 * - Speech recognition via Web Speech API (Chrome/Edge)
 * - WebSocket communication with the Aria backend
 * - TTS audio playback from server-generated audio
 * - Fallback to browser SpeechSynthesis when server TTS is unavailable
 * - Keyboard accessibility (Space to talk)
 */

(function () {
    'use strict';

    // --- DOM Elements ---
    const micBtn = document.getElementById('mic-btn');
    const micHint = document.getElementById('mic-hint');
    const transcript = document.getElementById('transcript');
    const statusDot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');
    const ttsPlayer = document.getElementById('tts-player');

    // --- State ---
    let ws = null;
    let recognition = null;
    let isListening = false;
    let isPlaying = false;
    let reconnectAttempts = 0;
    const MAX_RECONNECT = 5;

    // --- WebSocket ---
    function connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;

        ws = new WebSocket(wsUrl);

        ws.onopen = function () {
            reconnectAttempts = 0;
            setStatus('connected', 'Connected — ready to listen');
        };

        ws.onmessage = function (event) {
            const data = JSON.parse(event.data);
            handleServerMessage(data);
        };

        ws.onclose = function () {
            setStatus('disconnected', 'Disconnected');
            if (reconnectAttempts < MAX_RECONNECT) {
                reconnectAttempts++;
                const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 10000);
                setTimeout(connectWebSocket, delay);
            }
        };

        ws.onerror = function () {
            setStatus('disconnected', 'Connection error');
        };
    }

    function handleServerMessage(data) {
        switch (data.type) {
            case 'agent_response':
                addMessage('aria', data.text);
                setStatus('connected', 'Connected — ready to listen');
                playAudio(data.text, data.audio);
                break;

            case 'status':
                setStatus('processing', data.text);
                break;

            case 'error':
                addMessage('error', data.text);
                setStatus('connected', 'Ready');
                if (data.audio) {
                    playAudio(data.text, data.audio);
                } else {
                    speakFallback(data.text);
                }
                break;
        }
    }

    function sendMessage(text) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            addMessage('user', text);
            ws.send(JSON.stringify({ type: 'user_message', text: text }));
            setStatus('processing', 'Processing your request...');
        } else {
            addMessage('error', 'Not connected to the server. Trying to reconnect...');
            connectWebSocket();
        }
    }

    // --- Speech Recognition (STT) ---
    function initSpeechRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

        if (!SpeechRecognition) {
            micHint.textContent = 'Speech recognition is not supported in this browser. Please use Chrome or Edge.';
            micBtn.disabled = true;
            return;
        }

        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.lang = 'en-US';
        recognition.maxAlternatives = 1;

        recognition.onstart = function () {
            isListening = true;
            micBtn.classList.add('listening');
            micBtn.querySelector('.mic-label').textContent = 'Listening...';
            micBtn.setAttribute('aria-label', 'Listening... Click or press Space to stop');
            micHint.textContent = 'Speak now — I\'m listening';
        };

        recognition.onresult = function (event) {
            const last = event.results[event.results.length - 1];
            if (last.isFinal) {
                const text = last[0].transcript.trim();
                if (text) {
                    sendMessage(text);
                }
            }
        };

        recognition.onerror = function (event) {
            if (event.error === 'no-speech') {
                micHint.textContent = 'No speech detected. Try again.';
            } else if (event.error === 'not-allowed') {
                micHint.textContent = 'Microphone access denied. Please allow microphone in browser settings.';
            } else {
                micHint.textContent = `Speech error: ${event.error}. Try again.`;
            }
            stopListening();
        };

        recognition.onend = function () {
            stopListening();
        };
    }

    function startListening() {
        if (isPlaying) {
            ttsPlayer.pause();
            ttsPlayer.currentTime = 0;
            window.speechSynthesis.cancel();
            isPlaying = false;
        }

        if (recognition && !isListening) {
            try {
                recognition.start();
            } catch (e) {
                // Already started
            }
        }
    }

    function stopListening() {
        isListening = false;
        micBtn.classList.remove('listening');
        micBtn.querySelector('.mic-label').textContent = 'Tap to Speak';
        micBtn.setAttribute('aria-label', 'Press and hold to speak, or click to toggle microphone');
        micHint.textContent = 'Press Space or click the microphone to start speaking';

        if (recognition) {
            try {
                recognition.stop();
            } catch (e) {
                // Already stopped
            }
        }
    }

    function toggleListening() {
        if (isListening) {
            stopListening();
        } else {
            startListening();
        }
    }

    // --- Audio Playback (TTS) ---
    function playAudio(text, audioBase64) {
        if (audioBase64) {
            const audioBlob = base64ToBlob(audioBase64, 'audio/mp3');
            const audioUrl = URL.createObjectURL(audioBlob);
            ttsPlayer.src = audioUrl;
            isPlaying = true;
            ttsPlayer.play().catch(function () {
                speakFallback(text);
            });
            ttsPlayer.onended = function () {
                isPlaying = false;
                URL.revokeObjectURL(audioUrl);
            };
        } else {
            speakFallback(text);
        }
    }

    function speakFallback(text) {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 0.95;
            utterance.pitch = 1.0;
            utterance.lang = 'en-US';
            isPlaying = true;
            utterance.onend = function () {
                isPlaying = false;
            };
            window.speechSynthesis.speak(utterance);
        }
    }

    function base64ToBlob(base64, contentType) {
        const byteCharacters = atob(base64);
        const byteNumbers = new Array(byteCharacters.length);
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        return new Blob([new Uint8Array(byteNumbers)], { type: contentType });
    }

    // --- UI Helpers ---
    function addMessage(type, text) {
        const msgEl = document.createElement('div');
        msgEl.className = `message ${type}`;

        const labelEl = document.createElement('div');
        labelEl.className = 'message-label';
        labelEl.textContent = type === 'user' ? 'You' : type === 'error' ? 'Error' : 'Aria';

        const textEl = document.createElement('div');
        textEl.className = 'message-text';
        textEl.textContent = text;

        msgEl.appendChild(labelEl);
        msgEl.appendChild(textEl);
        transcript.appendChild(msgEl);

        // Auto-scroll to bottom
        transcript.scrollTop = transcript.scrollHeight;
    }

    function setStatus(state, text) {
        statusDot.className = `status-dot ${state}`;
        statusText.textContent = text;
    }

    // --- Event Listeners ---
    micBtn.addEventListener('click', function (e) {
        e.preventDefault();
        toggleListening();
    });

    // Keyboard: Space to toggle listening
    document.addEventListener('keydown', function (e) {
        if (e.code === 'Space' && e.target === document.body) {
            e.preventDefault();
            toggleListening();
        }
    });

    // --- Initialize ---
    initSpeechRecognition();
    connectWebSocket();
})();

(function () {
    'use strict';

    var micBtn = document.getElementById('mic-btn');
    var micHint = document.getElementById('mic-hint');
    var transcript = document.getElementById('transcript');
    var statusDot = document.getElementById('status-dot');
    var statusText = document.getElementById('status-text');
    var ttsPlayer = document.getElementById('tts-player');

    var ws = null;
    var mediaRecorder = null;
    var audioChunks = [];
    var isListening = false;
    var isPlaying = false;
    var reconnectAttempts = 0;
    var MAX_RECONNECT = 5;

    // --- WebSocket ---
    function connectWebSocket() {
        var protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        var wsUrl = protocol + '//' + window.location.host + '/ws';
        ws = new WebSocket(wsUrl);

        ws.onopen = function () {
            reconnectAttempts = 0;
            setStatus('connected', 'Connected — tap mic to speak');
        };

        ws.onmessage = function (event) {
            var data = JSON.parse(event.data);
            handleServerMessage(data);
        };

        ws.onclose = function () {
            setStatus('disconnected', 'Disconnected');
            if (reconnectAttempts < MAX_RECONNECT) {
                reconnectAttempts++;
                setTimeout(connectWebSocket, Math.min(1000 * Math.pow(2, reconnectAttempts), 10000));
            }
        };

        ws.onerror = function () {
            setStatus('disconnected', 'Connection error');
        };
    }

    function handleServerMessage(data) {
        if (data.type === 'agent_response') {
            addMessage('aria', data.text);
            setStatus('connected', 'Connected — tap mic to speak');
            playAudio(data.text, data.audio);
        } else if (data.type === 'transcription') {
            addMessage('user', data.text);
            setStatus('processing', 'Processing your request...');
        } else if (data.type === 'status') {
            setStatus('processing', data.text);
        } else if (data.type === 'error') {
            addMessage('error', data.text);
            setStatus('connected', 'Ready');
            if (data.audio) {
                playAudio(data.text, data.audio);
            } else {
                speakFallback(data.text);
            }
        }
    }

    function sendAudio(audioBlob) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            var reader = new FileReader();
            reader.onloadend = function () {
                var base64 = reader.result.split(',')[1];
                ws.send(JSON.stringify({ type: 'audio_data', audio: base64 }));
                setStatus('processing', 'Transcribing your speech...');
            };
            reader.readAsDataURL(audioBlob);
        } else {
            addMessage('error', 'Not connected. Trying to reconnect...');
            connectWebSocket();
        }
    }

    // --- Microphone Recording ---
    function startListening() {
        if (isPlaying) {
            ttsPlayer.pause();
            ttsPlayer.currentTime = 0;
            window.speechSynthesis.cancel();
            isPlaying = false;
        }

        if (isListening) return;

        navigator.mediaDevices.getUserMedia({ audio: true })
            .then(function (stream) {
                audioChunks = [];
                mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });

                mediaRecorder.ondataavailable = function (e) {
                    if (e.data.size > 0) audioChunks.push(e.data);
                };

                mediaRecorder.onstop = function () {
                    stream.getTracks().forEach(function (t) { t.stop(); });
                    if (audioChunks.length > 0) {
                        var audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
                        sendAudio(audioBlob);
                    }
                };

                mediaRecorder.start();
                isListening = true;
                micBtn.classList.add('listening');
                micBtn.querySelector('.mic-label').textContent = 'Listening...';
                micHint.textContent = 'Speak now... tap again to send';

                // Auto-stop after 10 seconds
                setTimeout(function () {
                    if (isListening) stopListening();
                }, 10000);
            })
            .catch(function (err) {
                micHint.textContent = 'Microphone blocked — click lock icon in address bar to allow';
            });
    }

    function stopListening() {
        if (!isListening) return;
        isListening = false;
        micBtn.classList.remove('listening');
        micBtn.querySelector('.mic-label').textContent = 'Tap to Speak';
        micHint.textContent = 'Tap microphone or press Space';

        if (mediaRecorder && mediaRecorder.state === 'recording') {
            mediaRecorder.stop();
        }
    }

    // --- Audio Playback ---
    function playAudio(text, audioBase64) {
        if (audioBase64) {
            var byteChars = atob(audioBase64);
            var byteNums = new Array(byteChars.length);
            for (var i = 0; i < byteChars.length; i++) byteNums[i] = byteChars.charCodeAt(i);
            var blob = new Blob([new Uint8Array(byteNums)], { type: 'audio/mp3' });
            var url = URL.createObjectURL(blob);
            ttsPlayer.src = url;
            isPlaying = true;
            ttsPlayer.play().catch(function () { speakFallback(text); });
            ttsPlayer.onended = function () { isPlaying = false; URL.revokeObjectURL(url); };
        } else {
            speakFallback(text);
        }
    }

    function speakFallback(text) {
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance(text);
        u.rate = 0.95;
        u.lang = 'en-US';
        isPlaying = true;
        u.onend = function () { isPlaying = false; };
        u.onerror = function () { isPlaying = false; };
        window.speechSynthesis.speak(u);
        setTimeout(function () { isPlaying = false; }, Math.max(8000, text.length * 80));
    }

    // --- UI ---
    function addMessage(type, text) {
        var msgEl = document.createElement('div');
        msgEl.className = 'message ' + type;
        var labelEl = document.createElement('div');
        labelEl.className = 'message-label';
        labelEl.textContent = type === 'user' ? 'You' : type === 'error' ? 'Error' : 'Aria';
        var textEl = document.createElement('div');
        textEl.className = 'message-text';
        textEl.textContent = text;
        msgEl.appendChild(labelEl);
        msgEl.appendChild(textEl);
        transcript.appendChild(msgEl);
        transcript.scrollTop = transcript.scrollHeight;
    }

    function setStatus(state, text) {
        statusDot.className = 'status-dot ' + state;
        statusText.textContent = text;
    }

    // --- Events ---
    micBtn.addEventListener('click', function (e) {
        e.preventDefault();
        if (isListening) { stopListening(); } else { startListening(); }
    });

    document.addEventListener('keydown', function (e) {
        if (e.code === 'Space' && e.target === document.body) {
            e.preventDefault();
            if (isListening) { stopListening(); } else { startListening(); }
        }
    });

    // --- Init ---
    connectWebSocket();
})();

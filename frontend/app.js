const chatHistory = document.getElementById('chat-history');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const suggestionChips = document.querySelectorAll('.suggestion-chip');

// API endpoint based on Phase 5 backend implementation
const API_URL = '/ask';

// Add event listeners for suggestion chips
suggestionChips.forEach(chip => {
    chip.addEventListener('click', () => {
        userInput.value = chip.textContent;
        sendMessage();
    });
});

// Handle Enter key press
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        sendMessage();
    }
});

// Handle send button click
sendBtn.addEventListener('click', sendMessage);

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    // Clear input
    userInput.value = '';

    // Append user message to chat
    appendMessage(text, 'user');

    // Show loading indicator
    const loadingId = showLoading();

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ query: text })
        });

        const data = await response.json();
        
        // Remove loading indicator
        document.getElementById(loadingId).remove();

        // Append bot message to chat
        appendBotMessage(data);

    } catch (error) {
        console.error("Error communicating with backend:", error);
        document.getElementById(loadingId).remove();
        appendMessage("Sorry, I could not connect to the server. Please ensure the backend is running.", 'bot');
    }
}

function appendMessage(text, sender) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message', `${sender}-message`);
    
    const contentDiv = document.createElement('div');
    contentDiv.classList.add('message-content');
    contentDiv.textContent = text;
    
    msgDiv.appendChild(contentDiv);
    chatHistory.appendChild(msgDiv);
    
    scrollToBottom();
}

function appendBotMessage(data) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message', 'bot-message');
    
    const contentDiv = document.createElement('div');
    contentDiv.classList.add('message-content');
    
    // Set the main answer text
    contentDiv.textContent = data.answer;
    
    // Check if it's a factual query and has citations
    if (data.intent === 'FACTUAL' && data.source_url) {
        const citationDiv = document.createElement('div');
        citationDiv.classList.add('citation');
        
        // Build footer string: Last updated + clickable link
        let footerHtml = `Last updated from sources: ${data.last_updated || 'Unknown date'}<br>`;
        footerHtml += `Source: <a href="${data.source_url}" target="_blank">${data.source_url}</a>`;
        
        citationDiv.innerHTML = footerHtml;
        contentDiv.appendChild(citationDiv);
    }
    
    msgDiv.appendChild(contentDiv);
    chatHistory.appendChild(msgDiv);
    
    scrollToBottom();
}

function showLoading() {
    const id = 'loading-' + Date.now();
    const msgDiv = document.createElement('div');
    msgDiv.id = id;
    msgDiv.classList.add('message', 'bot-message');
    
    const contentDiv = document.createElement('div');
    contentDiv.classList.add('message-content');
    contentDiv.innerHTML = `
        <div class="typing-indicator">
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
        </div>
    `;
    
    msgDiv.appendChild(contentDiv);
    chatHistory.appendChild(msgDiv);
    scrollToBottom();
    
    return id;
}

function scrollToBottom() {
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

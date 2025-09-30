document.addEventListener('DOMContentLoaded', () => {
    // --- ELEMENT SELECTORS ---
    const searchForm = document.getElementById('search-form');
    const searchInput = document.getElementById('search-input');
    const searchButton = searchForm.querySelector('button');
    const statusArea = document.getElementById('status-area');
    const statusText = document.getElementById('status-text');
    const resultArea = document.getElementById('result-area');
    const assistantMessage = document.getElementById('assistant-message');
    const finalMessageArea = document.getElementById('final-message-area');
    const finalMessage = document.getElementById('final-message');
    
    // NEW elements for the magnet link
    const magnetLinkInput = document.getElementById('magnet-link-input');
    const copyBtn = document.getElementById('copy-btn');
    const cancelBtn = document.getElementById('cancel-btn');

    const resetUI = () => {
        statusArea.classList.add('hidden');
        resultArea.classList.add('hidden');
        finalMessageArea.classList.add('hidden');
        searchInput.disabled = false;
        searchButton.disabled = false;
        magnetLinkInput.value = '';
    };

    const showFinalMessage = (message, type) => {
        finalMessageArea.className = 'final-message-area';
        finalMessageArea.classList.add(type);
        finalMessage.textContent = message;
        statusArea.classList.add('hidden');
        resultArea.classList.add('hidden');
        finalMessageArea.classList.remove('hidden');
    };

    // --- EVENT LISTENERS ---
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        resetUI();
        const query = searchInput.value.trim();
        if (!query) return;

        statusText.textContent = '🧠 Thinking & Searching...';
        statusArea.classList.remove('hidden');
        searchInput.disabled = true;
        searchButton.disabled = true;

        try {
            const response = await fetch('/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: query })
            });
            const data = await response.json();
            statusArea.classList.add('hidden');
            if (!response.ok) {
                throw new Error(data.error || 'An unknown error occurred.');
            }

            // Populate the result area with the AI message and magnet link
            assistantMessage.textContent = data.message;
            magnetLinkInput.value = data.magnet;
            resultArea.classList.remove('hidden');

        } catch (error) {
            showFinalMessage(error.message, 'error');
            searchInput.disabled = false;
            searchButton.disabled = false;
        }
    });

    // NEW: Event listener for the copy button
    copyBtn.addEventListener('click', () => {
        if (!magnetLinkInput.value) return;

        // Use the modern Clipboard API to copy text
        navigator.clipboard.writeText(magnetLinkInput.value).then(() => {
            // Provide user feedback on successful copy
            const originalText = copyBtn.innerHTML;
            copyBtn.innerHTML = 'Copied! ✅';
            copyBtn.disabled = true;
            setTimeout(() => {
                copyBtn.innerHTML = originalText;
                copyBtn.disabled = false;
            }, 2000); // Revert after 2 seconds
        }).catch(err => {
            console.error('Failed to copy text: ', err);
            showFinalMessage('Failed to copy link. Please copy it manually.', 'error');
        });
    });

    // The cancel button now resets the UI for a new search
    cancelBtn.addEventListener('click', () => {
        resetUI();
        searchInput.focus();
    });
});
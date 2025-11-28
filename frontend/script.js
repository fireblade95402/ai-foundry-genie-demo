const API_URL = 'http://localhost:5001/api';
let sessionId = null;
let msalInstance = null;
let accessToken = null;

// DOM elements
const landingPage = document.getElementById('landing-page');
const mainApp = document.getElementById('main-app');
const landingSigninBtn = document.getElementById('landing-signin-btn');
const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat-btn');
const loading = document.getElementById('loading');

// Enable chat after sign in
function enableChat() {
    userInput.disabled = false;
    sendBtn.disabled = false;
    newChatBtn.disabled = false;
}

// Initialize on page load
(async function init() {
    await initializeSession();
    await initializeMSAL();
})();

// Initialize chat session
async function initializeSession() {
    try {
        const response = await fetch(`${API_URL}/new-session`, {
            method: 'POST',
        });
        const data = await response.json();
        sessionId = data.session_id;
        console.log('Session initialized:', sessionId);
    } catch (error) {
        console.error('Error initializing session:', error);
        addMessage('Failed to initialize session. Please refresh the page.', 'assistant');
    }
}

// Initialize MSAL
async function initializeMSAL() {
    try {
        // Azure AD configuration from backend
        const msalConfig = {
            auth: {
                clientId: 'your-client-id-here',
                authority: 'your-authority-here',
                redirectUri: 'http://localhost:5001'
            },
            cache: {
                cacheLocation: 'localStorage',
                storeAuthStateInCookie: false
            }
        };
        
        msalInstance = new msal.PublicClientApplication(msalConfig);
        await msalInstance.initialize();
        
        // Check if user is already signed in
        const accounts = msalInstance.getAllAccounts();
        if (accounts.length > 0) {
            msalInstance.setActiveAccount(accounts[0]);
            await showMainApp(accounts[0]);
        } else {
            landingSigninBtn.onclick = handleLandingSignIn;
        }
    } catch (error) {
        console.error('Error initializing MSAL:', error);
        alert('Failed to initialize authentication: ' + error.message);
    }
}

// Handle landing page sign in (demo mode)
async function handleDemoSignIn() {
    try {
        landingSigninBtn.disabled = true;
        landingSigninBtn.textContent = 'Signing in...';
        
        // Simulate sign in for demo
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        const demoAccount = {
            name: 'Demo User',
            username: 'demo@contoso.com'
        };
        
        await showMainApp(demoAccount);
    } catch (error) {
        console.error('Demo sign in failed:', error);
        landingSigninBtn.disabled = false;
        landingSigninBtn.textContent = 'Sign In with Microsoft';
    }
}

// Handle landing page sign in (MSAL)
async function handleLandingSignIn() {
    try {
        landingSigninBtn.disabled = true;
        landingSigninBtn.textContent = 'Signing in...';
        
        // First, sign in with basic Microsoft scopes
        const loginRequest = {
            scopes: ['User.Read']
        };
        
        const response = await msalInstance.loginPopup(loginRequest);
        console.log('Login successful:', response);
        msalInstance.setActiveAccount(response.account);
        
        await showMainApp(response.account);
    } catch (error) {
        console.error('Login failed:', error);
        landingSigninBtn.disabled = false;
        landingSigninBtn.textContent = 'Sign In with Microsoft';
        alert('Failed to sign in: ' + error.message);
    }
}

// Show main application after successful sign-in
async function showMainApp(account) {
    // Hide landing page, show main app
    landingPage.style.display = 'none';
    mainApp.style.display = 'block';
    
    // Show user name in header
    const headerUser = document.getElementById('header-user');
    const userName = document.getElementById('user-name');
    if (account.name || account.username) {
        userName.textContent = account.name || account.username;
        headerUser.style.display = 'flex';
    }
    
    // Enable chat
    enableChat();
}

// Chat functionality
function addMessage(text, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = text;
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage() {
    const message = userInput.value.trim();
    
    if (!message) return;
    
    addMessage(message, 'user');
    userInput.value = '';
    userInput.style.height = 'auto';
    
    sendBtn.disabled = true;
    userInput.disabled = true;
    loading.style.display = 'block';
    
    try {
        // Get Databricks token for the current user
        let databricksToken = null;
        const account = msalInstance.getActiveAccount();
        
        if (account) {
            try {
                const tokenRequest = {
                    scopes: ['your-scope-here/.default'],
                    account: account
                };
                const tokenResponse = await msalInstance.acquireTokenSilent(tokenRequest);
                databricksToken = tokenResponse.accessToken;
                console.log('✅ Acquired Databricks token for user');
            } catch (error) {
                console.warn('Failed to acquire Databricks token, will use service account:', error);
            }
        }
        
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                session_id: sessionId,
                user_token: databricksToken
            }),
        });
        
        const data = await response.json();
        
        if (response.ok) {
            addMessage(data.response, 'assistant');
        } else {
            const errorMsg = data.error || 'Unknown error occurred';
            addMessage(errorMsg, 'assistant');
        }
    } catch (error) {
        console.error('Error sending message:', error);
        const errorMsg = 'Unable to connect to the server. Please ensure:\\n' +
                        '• The backend server is running (python backend/app.py)\\n' +
                        '• You are connected to the network\\n' +
                        '• The server URL is correct';
        addMessage(errorMsg, 'assistant');
    } finally {
        loading.style.display = 'none';
        sendBtn.disabled = false;
        userInput.disabled = false;
        userInput.focus();
    }
}

async function startNewChat() {
    chatMessages.innerHTML = `
        <div class="message assistant">
            <div class="message-content">
                Hi! I'm your Consumer Intelligence AI assistant. What insights are you looking for today?
            </div>
        </div>
    `;
    
    await initializeSession();
}

// Set sample query
function setSampleQuery(query) {
    userInput.value = query;
    userInput.focus();
    userInput.style.height = 'auto';
    userInput.style.height = (userInput.scrollHeight) + 'px';
}

// Handle sign out
async function handleSignOut() {
    try {
        console.log('🚪 Signing out...');
        
        if (msalInstance) {
            const account = msalInstance.getActiveAccount();
            if (account) {
                await msalInstance.clearCache();
                await msalInstance.logoutRedirect({
                    account: account,
                    postLogoutRedirectUri: window.location.origin
                });
            }
        }
        
        // Clear storage and reload
        localStorage.clear();
        sessionStorage.clear();
        location.reload();
    } catch (error) {
        console.error('Sign out error:', error);
        localStorage.clear();
        sessionStorage.clear();
        location.reload();
    }
}

// Event listeners
sendBtn.addEventListener('click', sendMessage);

userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});

newChatBtn.addEventListener('click', startNewChat);

// Sign out button
const signoutBtn = document.getElementById('signout-btn');
if (signoutBtn) {
    signoutBtn.addEventListener('click', handleSignOut);
}

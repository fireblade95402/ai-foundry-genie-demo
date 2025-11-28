# Consumer Intelligence Portal

A modern web application for consumer goods manufacturers featuring AI-powered analytics and insights.

## 🎨 Design Features

- **Beautiful Landing Page**: Animated gradient background with modern sign-in interface
- **Microsoft Entra Authentication**: Secure sign-in using Microsoft Entra ID (MSAL)
- **AI Agent Interface**: Natural language query interface centered on user input
- **Real-time Analytics**: Dashboard with key performance metrics and insights
- **Modern UI Design**: 
  - Primary: Teal/Turquoise colors (#14b8a6)
  - Accent: Coral/Rose highlights (#fb7185)
  - Professional glassmorphism effects

## 📦 Project Structure

```
databricks-frontend-demo/
├── backend/
│   ├── app.py              # Flask server with API endpoints
│   ├── requirements.txt    # Python dependencies
│   ├── .env               # Configuration (create from .env.example)
│   └── .env.example       # Example configuration
├── frontend/
│   ├── index.html         # Main HTML with landing & portal
│   ├── style.css          # Consumer intelligence theme styles
│   └── script.js          # MSAL auth & chat functionality
├── start_demo.bat         # Launch script for Windows
└── README.md             # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+ installed
- (Optional) Microsoft Entra ID app registration for authentication

### Running the Demo

1. **Easy Way** - Just double-click:
   ```
   start_demo.bat
   ```

2. **Manual Way**:
   ```bash
   # Install Python dependencies
   cd backend
   pip install -r requirements.txt
   
   # Start the server
   python app.py
   ```

3. Open your browser to: **http://localhost:5000**

## 🔐 Authentication Setup (Optional)

The demo works out of the box in demo mode. To enable real Microsoft authentication:

1. Create an Azure AD App Registration
2. Copy `backend/.env.example` to `backend/.env`
3. Update with your credentials:
   ```
   AZURE_CLIENT_ID=your_client_id_here
   AZURE_TENANT_ID=your_tenant_id_here
   ```
4. Update the client ID in `frontend/script.js` (line 57-58)

## 🎯 Features

### Landing Page
- Animated gradient background with floating elements
- Pulsing logo with glow effects
- Clean Microsoft sign-in button

### Portal Dashboard
- **Quick Stats**: 4 KPI cards showing market metrics
- **Recent Insights**: Latest analysis and reports
- **AI Agent Chat**: Centered text input for natural language queries
- **Sample Queries**: Quick-start example questions

### Color Theme
- **Primary (Teal)**: Trust, intelligence, data-driven
- **Accent (Coral)**: Highlights, CTAs, warnings
- **Glassmorphism**: Modern frosted glass effects throughout

## 🔧 Customization

### Adding AI Integration

The backend is ready for AI integration. Update `backend/app.py` in the `/api/chat` endpoint:

```python
# TODO: Implement actual AI agent logic here
# Examples:
# - Azure OpenAI
# - Azure AI Foundry
# - Databricks Genie
# - Custom ML models
```

### Styling

All styles are in `frontend/style.css`. Key color variables:
- Teal gradient: `#14b8a6` → `#0d9488`
- Coral accent: `#fb7185`
- Background: `#0f766e` → `#134e4a`

## 📝 API Endpoints

- `GET /` - Serve frontend
- `POST /api/new-session` - Create new chat session
- `POST /api/chat` - Send message to AI agent
- `GET /api/health` - Health check

## 🎨 Design Credits

Based on modern consumer intelligence platforms with inspiration from:
- Glassmorphism design trends
- AI-first interfaces
- Data visualization best practices

## 📄 License

This is a demo application for showcasing design and architecture.

## 🤝 Next Steps

1. ✅ Design and UI complete
2. ⏳ Integrate AI agent (Azure OpenAI, Genie, etc.)
3. ⏳ Connect to real data sources
4. ⏳ Add data visualization components
5. ⏳ Deploy to Azure App Service

---

**Built with ❤️ for consumer goods manufacturers**

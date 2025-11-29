# Frontend Integration Guide

## API Endpoint Information

**Base URL**: `http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com`

**WebSocket URL**: `ws://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/ws`

---

## Quick Start

### 1. Environment Configuration

Create a `.env` file in your frontend project:

```env
# API Configuration
REACT_APP_API_BASE_URL=http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com
REACT_APP_WS_URL=ws://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/ws

# Alternative for Next.js
NEXT_PUBLIC_API_BASE_URL=http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com
NEXT_PUBLIC_WS_URL=ws://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/ws

# Alternative for Vue.js
VUE_APP_API_BASE_URL=http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com
VUE_APP_WS_URL=ws://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/ws
```

---

## API Endpoints

### Health Check

```javascript
// GET /health
fetch('http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/health')
  .then(response => response.json())
  .then(data => console.log(data));

// Response:
// {
//   "api": "healthy",
//   "services": true,
//   "celery": "error: ..." // Expected until Redis is configured
// }
```

### Core API Routes

All API routes are prefixed with `/api`:

- **POST** `/api/upload` - Upload PDF documents
- **POST** `/api/chat` - Send chat messages
- **POST** `/api/generate-curriculum` - Generate course curriculum
- **POST** `/api/generate-quiz` - Generate quiz questions
- **GET** `/api/courses` - List all courses
- **GET** `/api/courses/{course_id}` - Get specific course
- **POST** `/api/text-to-speech` - Convert text to speech
- **POST** `/api/speech-to-text` - Convert speech to text

---

## Integration Examples

### React/Next.js Integration

#### 1. Create API Service (`services/api.js`)

```javascript
const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 
                     process.env.NEXT_PUBLIC_API_BASE_URL;

class ProfAIService {
  constructor() {
    this.baseURL = API_BASE_URL;
  }

  async healthCheck() {
    const response = await fetch(`${this.baseURL}/health`);
    return response.json();
  }

  async uploadPDF(file) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${this.baseURL}/api/upload`, {
      method: 'POST',
      body: formData,
    });

    return response.json();
  }

  async sendChatMessage(message, sessionId = null) {
    const response = await fetch(`${this.baseURL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message,
        session_id: sessionId,
      }),
    });

    return response.json();
  }

  async generateCurriculum(topic, difficulty = 'intermediate') {
    const response = await fetch(`${this.baseURL}/api/generate-curriculum`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        topic,
        difficulty,
      }),
    });

    return response.json();
  }

  async generateQuiz(topic, numQuestions = 5) {
    const response = await fetch(`${this.baseURL}/api/generate-quiz`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        topic,
        num_questions: numQuestions,
      }),
    });

    return response.json();
  }

  async getCourses() {
    const response = await fetch(`${this.baseURL}/api/courses`);
    return response.json();
  }

  async getCourse(courseId) {
    const response = await fetch(`${this.baseURL}/api/courses/${courseId}`);
    return response.json();
  }

  async textToSpeech(text, language = 'en') {
    const response = await fetch(`${this.baseURL}/api/text-to-speech`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        text,
        language,
      }),
    });

    // Returns audio blob
    return response.blob();
  }

  async speechToText(audioBlob) {
    const formData = new FormData();
    formData.append('audio', audioBlob);

    const response = await fetch(`${this.baseURL}/api/speech-to-text`, {
      method: 'POST',
      body: formData,
    });

    return response.json();
  }
}

export default new ProfAIService();
```

#### 2. React Component Example

```jsx
import React, { useState, useEffect } from 'react';
import ProfAIService from './services/api';

function ChatComponent() {
  const [message, setMessage] = useState('');
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Check API health on mount
    ProfAIService.healthCheck()
      .then(data => console.log('API Status:', data))
      .catch(err => console.error('API Error:', err));
  }, []);

  const handleSendMessage = async () => {
    if (!message.trim()) return;

    setLoading(true);
    try {
      const response = await ProfAIService.sendChatMessage(message, sessionId);
      
      setMessages([
        ...messages,
        { role: 'user', content: message },
        { role: 'assistant', content: response.response },
      ]);
      
      if (response.session_id) {
        setSessionId(response.session_id);
      }
      
      setMessage('');
    } catch (error) {
      console.error('Error sending message:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-container">
      <div className="messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            {msg.content}
          </div>
        ))}
      </div>
      
      <div className="input-area">
        <input
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
          placeholder="Ask a question..."
          disabled={loading}
        />
        <button onClick={handleSendMessage} disabled={loading}>
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
}

export default ChatComponent;
```

---

### WebSocket Integration

#### React WebSocket Hook

```javascript
import { useEffect, useRef, useState } from 'react';

const WS_URL = process.env.REACT_APP_WS_URL || 
               process.env.NEXT_PUBLIC_WS_URL;

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [messages, setMessages] = useState([]);
  const wsRef = useRef(null);

  useEffect(() => {
    // Connect to WebSocket
    wsRef.current = new WebSocket(WS_URL);

    wsRef.current.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    wsRef.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages((prev) => [...prev, data]);
    };

    wsRef.current.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    wsRef.current.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };

    // Cleanup on unmount
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const sendMessage = (message) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  };

  return { isConnected, messages, sendMessage };
}
```

#### WebSocket Component Example

```jsx
import React, { useState } from 'react';
import { useWebSocket } from './hooks/useWebSocket';

function LiveChatComponent() {
  const { isConnected, messages, sendMessage } = useWebSocket();
  const [input, setInput] = useState('');

  const handleSend = () => {
    if (input.trim()) {
      sendMessage({
        type: 'chat',
        content: input,
        timestamp: new Date().toISOString(),
      });
      setInput('');
    }
  };

  return (
    <div>
      <div className="connection-status">
        Status: {isConnected ? '🟢 Connected' : '🔴 Disconnected'}
      </div>
      
      <div className="messages">
        {messages.map((msg, idx) => (
          <div key={idx}>{msg.content}</div>
        ))}
      </div>
      
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyPress={(e) => e.key === 'Enter' && handleSend()}
        disabled={!isConnected}
      />
      <button onClick={handleSend} disabled={!isConnected}>
        Send
      </button>
    </div>
  );
}

export default LiveChatComponent;
```

---

### Vue.js Integration

#### API Service (`services/api.js`)

```javascript
import axios from 'axios';

const API_BASE_URL = process.env.VUE_APP_API_BASE_URL;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export default {
  healthCheck() {
    return apiClient.get('/health');
  },
  
  uploadPDF(file) {
    const formData = new FormData();
    formData.append('file', file);
    return apiClient.post('/api/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  
  sendChatMessage(message, sessionId = null) {
    return apiClient.post('/api/chat', {
      message,
      session_id: sessionId,
    });
  },
  
  generateCurriculum(topic, difficulty = 'intermediate') {
    return apiClient.post('/api/generate-curriculum', {
      topic,
      difficulty,
    });
  },
  
  getCourses() {
    return apiClient.get('/api/courses');
  },
};
```

#### Vue Component Example

```vue
<template>
  <div class="chat-component">
    <div class="messages">
      <div v-for="(msg, idx) in messages" :key="idx" :class="msg.role">
        {{ msg.content }}
      </div>
    </div>
    
    <div class="input-area">
      <input
        v-model="message"
        @keyup.enter="sendMessage"
        placeholder="Ask a question..."
        :disabled="loading"
      />
      <button @click="sendMessage" :disabled="loading">
        {{ loading ? 'Sending...' : 'Send' }}
      </button>
    </div>
  </div>
</template>

<script>
import api from '@/services/api';

export default {
  name: 'ChatComponent',
  data() {
    return {
      message: '',
      messages: [],
      sessionId: null,
      loading: false,
    };
  },
  mounted() {
    this.checkHealth();
  },
  methods: {
    async checkHealth() {
      try {
        const response = await api.healthCheck();
        console.log('API Status:', response.data);
      } catch (error) {
        console.error('API Error:', error);
      }
    },
    async sendMessage() {
      if (!this.message.trim()) return;
      
      this.loading = true;
      try {
        const response = await api.sendChatMessage(this.message, this.sessionId);
        
        this.messages.push(
          { role: 'user', content: this.message },
          { role: 'assistant', content: response.data.response }
        );
        
        if (response.data.session_id) {
          this.sessionId = response.data.session_id;
        }
        
        this.message = '';
      } catch (error) {
        console.error('Error:', error);
      } finally {
        this.loading = false;
      }
    },
  },
};
</script>
```

---

### Vanilla JavaScript Integration

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>ProfAI Frontend</title>
</head>
<body>
  <div id="app">
    <h1>ProfAI Chat</h1>
    <div id="messages"></div>
    <input type="text" id="messageInput" placeholder="Ask a question..." />
    <button onclick="sendMessage()">Send</button>
  </div>

  <script>
    const API_BASE_URL = 'http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com';
    let sessionId = null;

    // Check API health
    fetch(`${API_BASE_URL}/health`)
      .then(res => res.json())
      .then(data => console.log('API Status:', data))
      .catch(err => console.error('API Error:', err));

    async function sendMessage() {
      const input = document.getElementById('messageInput');
      const message = input.value.trim();
      
      if (!message) return;

      try {
        const response = await fetch(`${API_BASE_URL}/api/chat`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: message,
            session_id: sessionId,
          }),
        });

        const data = await response.json();
        
        // Display messages
        const messagesDiv = document.getElementById('messages');
        messagesDiv.innerHTML += `
          <div class="user-message">${message}</div>
          <div class="bot-message">${data.response}</div>
        `;
        
        if (data.session_id) {
          sessionId = data.session_id;
        }
        
        input.value = '';
      } catch (error) {
        console.error('Error:', error);
      }
    }

    // Allow Enter key to send
    document.getElementById('messageInput').addEventListener('keypress', (e) => {
      if (e.key === 'Enter') sendMessage();
    });
  </script>
</body>
</html>
```

---

## CORS Configuration

The API is configured with CORS enabled for all origins (`*`). For production, you should:

1. Update the ConfigMap to restrict CORS origins:

```yaml
# k8s/2-configmap.yaml
data:
  CORS_ALLOWED_ORIGINS: "https://yourdomain.com,https://www.yourdomain.com"
```

2. Apply the changes:

```bash
kubectl apply -f k8s/2-configmap.yaml
kubectl rollout restart deployment/profai-api -n profai
```

---

## Error Handling

### Common Errors and Solutions

#### 1. Network Error / CORS Error

```javascript
try {
  const response = await fetch(`${API_BASE_URL}/health`);
  const data = await response.json();
} catch (error) {
  if (error.message.includes('CORS')) {
    console.error('CORS error - check API configuration');
  } else if (error.message.includes('Failed to fetch')) {
    console.error('Network error - API might be down');
  }
}
```

#### 2. API Error Responses

```javascript
const response = await fetch(`${API_BASE_URL}/api/chat`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ message: 'Hello' }),
});

if (!response.ok) {
  const error = await response.json();
  console.error('API Error:', error);
  // Handle specific error codes
  switch (response.status) {
    case 400:
      console.error('Bad Request:', error.detail);
      break;
    case 500:
      console.error('Server Error:', error.detail);
      break;
    default:
      console.error('Unknown Error:', error);
  }
}
```

---

## Testing the Connection

### Quick Test Script

```javascript
// test-api.js
const API_BASE_URL = 'http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com';

async function testAPI() {
  console.log('Testing API connection...');
  
  try {
    // Test 1: Health check
    const healthResponse = await fetch(`${API_BASE_URL}/health`);
    const healthData = await healthResponse.json();
    console.log('✅ Health Check:', healthData);
    
    // Test 2: Chat endpoint
    const chatResponse = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: 'Hello, ProfAI!' }),
    });
    const chatData = await chatResponse.json();
    console.log('✅ Chat Response:', chatData);
    
    console.log('All tests passed! ✅');
  } catch (error) {
    console.error('❌ Test failed:', error);
  }
}

testAPI();
```

Run in browser console or Node.js to verify connectivity.

---

## Production Considerations

### 1. Use HTTPS (Recommended)

For production, set up SSL/TLS:

- Add ACM certificate to ALB
- Update ingress annotations:

```yaml
alb.ingress.kubernetes.io/certificate-arn: arn:aws:acm:us-east-1:ACCOUNT_ID:certificate/CERT_ID
alb.ingress.kubernetes.io/listen-ports: '[{"HTTP": 80}, {"HTTPS": 443}]'
alb.ingress.kubernetes.io/ssl-redirect: '443'
```

### 2. Environment-Specific URLs

```javascript
const API_BASE_URL = 
  process.env.NODE_ENV === 'production'
    ? 'https://api.yourdomain.com'
    : 'http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com';
```

### 3. API Key Authentication (if implemented)

```javascript
const response = await fetch(`${API_BASE_URL}/api/chat`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${YOUR_API_KEY}`,
  },
  body: JSON.stringify({ message: 'Hello' }),
});
```

---

## Support

For issues or questions:
- Check API health: `http://k8s-profai-profaiin-6222fea6b1-1232968015.us-east-1.elb.amazonaws.com/health`
- View API logs: `kubectl logs -n profai -l component=api --tail=100`
- Check pod status: `kubectl get pods -n profai`

---

## Next Steps

1. ✅ Test the health endpoint
2. ✅ Integrate chat functionality
3. ⬜ Add file upload for PDFs
4. ⬜ Implement WebSocket for real-time features
5. ⬜ Add error handling and loading states
6. ⬜ Set up authentication (if required)
7. ⬜ Configure HTTPS for production

#!/usr/bin/env python3
"""
Simple proxy server to handle CORS for local AI chat
"""
import json
import requests
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import os

class ChatHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()
    
    def do_GET(self):
        if self.path == '/':
            # Serve the HTML file
            try:
                with open('ai-chat.html', 'r') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(content.encode())
            except FileNotFoundError:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'ai-chat.html not found')
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        if self.path == '/chat':
            try:
                # Get request body
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                raw_data = post_data.decode('utf-8')
                print(f"Received data: {raw_data}")  # Debug print
                data = json.loads(raw_data)
                
                # Prepare request to local AI
                # Support both single message and conversation history
                messages = data.get('messages')
                if not messages:
                    # Fallback to single message format
                    messages = [{"role": "user", "content": data.get('message', '')}]

                ai_payload = {
                    "model": "gemma-3-270m-it-mlx",
                    "messages": messages,
                    "max_tokens": data.get('max_tokens', 500),
                    "temperature": data.get('temperature', 0.7)
                }
                
                # Call local AI API
                response = requests.post(
                    'http://localhost:1234/v1/chat/completions',
                    headers={'Content-Type': 'application/json'},
                    json=ai_payload,
                    timeout=30
                )
                
                if response.status_code == 200:
                    ai_response = response.json()
                    ai_message = ai_response['choices'][0]['message']['content']
                    
                    # Send success response
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self._set_cors_headers()
                    self.end_headers()
                    
                    result = {'response': ai_message, 'success': True}
                    self.wfile.write(json.dumps(result).encode())
                else:
                    raise Exception(f"AI API returned {response.status_code}: {response.text}")
                    
            except Exception as e:
                # Send error response
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self._set_cors_headers()
                self.end_headers()
                
                result = {'error': str(e), 'success': False}
                self.wfile.write(json.dumps(result).encode())
        else:
            self.send_response(404)
            self.end_headers()

def run_server(port=8080):
    server_address = ('', port)
    httpd = HTTPServer(server_address, ChatHandler)
    print(f"🚀 Chat server running on http://localhost:{port}")
    print(f"🤖 Proxying to AI server at http://localhost:1234")
    print(f"📱 Open http://localhost:{port} in your browser to start chatting!")
    print("Press Ctrl+C to stop the server")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        httpd.shutdown()

if __name__ == '__main__':
    run_server()
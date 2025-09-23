<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dreamsmith - Layout Mockup</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            height: 100vh;
            display: flex;
            flex-direction: column;
            background: #f5f5f5;
        }

        /* Top Bar */
        .top-bar {
            height: 60px;
            background: white;
            border-bottom: 1px solid #e0e0e0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        .logo {
            font-size: 24px;
            font-weight: bold;
            color: #4F46E5;
        }

        .top-controls {
            display: flex;
            align-items: center;
            gap: 15px;
        }

        .save-status {
            color: #666;
            font-size: 14px;
        }

        .export-btn {
            background: #4F46E5;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
        }

        .mode-toggle {
            display: flex;
            align-items: center;
            gap: 8px;
            background: #F3F4F6;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 14px;
            color: #333;
        }

        .mode-toggle button {
            border: none;
            background: transparent;
            padding: 6px 10px;
            border-radius: 4px;
            cursor: pointer;
        }

        .mode-toggle button.active {
            background: #4F46E5;
            color: #fff;
        }

        .user-avatar {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: #E5E7EB;
        }

        /* Main Content Area */
        .main-content {
            flex: 1;
            display: flex;
            overflow: hidden;
        }

        /* Left Utility Bar */
        .utility-bar {
            width: 80px;
            background: white;
            border-right: 1px solid #e0e0e0;
            display: flex;
            flex-direction: column;
            padding: 20px 0;
            gap: 15px;
            align-items: center;
        }

        .utility-icon {
            width: 48px;
            height: 48px;
            background: #F3F4F6;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: all 0.2s;
        }

        .utility-icon:hover {
            background: #E5E7EB;
        }

        .utility-icon.active {
            background: #4F46E5;
            color: white;
        }

        /* Center Area */
        .center-area {
            flex: 1;
            display: flex;
            flex-direction: column;
            background: white;
        }

        /* Tabs */
        .tabs {
            height: 50px;
            background: #F9FAFB;
            border-bottom: 1px solid #e0e0e0;
            display: flex;
            align-items: center;
            padding: 0 20px;
            gap: 20px;
        }

        .tab {
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s;
        }

        .tab.active {
            background: white;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        /* Book Content Area */
        .book-area {
            flex: 1;
            display: flex;
            flex-direction: column;
            position: relative;
        }

        .book-container {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 40px;
            background: linear-gradient(135deg, #4338ca 0%, #7c3aed 100%);
        }

        .book {
            width: 600px;
            height: 400px;
            background: #2a2a2a;
            border-radius: 8px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.5);
            display: flex;
            position: relative;
        }

        .book-page {
            flex: 1;
            padding: 40px;
            border-right: 1px solid #404040;
            display: flex;
            flex-direction: column;
            gap: 15px;
        }

        .book-page:last-child {
            border-right: none;
        }

        .page-content-block {
            background: #3a3a3a;
            padding: 15px;
            border-radius: 4px;
            color: #e5e5e5;
            font-style: italic;
        }

        .page-image-placeholder {
            height: 120px;
            background: #404040;
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #a0a0a0;
        }

        .page-nav {
            position: absolute;
            top: 50%;
            transform: translateY(-50%);
            background: rgba(42,42,42,0.9);
            border: 1px solid #404040;
            color: #e5e5e5;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .page-nav.prev {
            left: -20px;
        }

        .page-nav.next {
            right: -20px;
        }

        /* Context Panel */
        .context-panel {
            height: 150px;
            background: #2a2a2a;
            border-top: 1px solid #404040;
            padding: 20px;
        }

        .context-panel h3 {
            margin-bottom: 15px;
            color: #e5e5e5;
        }

        .context-tools {
            display: flex;
            gap: 10px;
        }

        .context-tool {
            padding: 8px 16px;
            background: #3a3a3a;
            border: 1px solid #404040;
            border-radius: 6px;
            cursor: pointer;
            color: #e5e5e5;
        }

        .context-tool:hover {
            background: #4a4a4a;
        }

        /* Right Chat Panel */
        .chat-panel {
            width: 350px;
            background: #2a2a2a;
            border-left: 1px solid #404040;
            display: flex;
            flex-direction: column;
        }

        .chat-header {
            height: 60px;
            padding: 0 20px;
            border-bottom: 1px solid #404040;
            display: flex;
            align-items: center;
            background: #1e1e1e;
            color: #e5e5e5;
        }

        .chat-messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 15px;
        }

        .message {
            max-width: 80%;
            padding: 12px 16px;
            border-radius: 12px;
        }

        .message.ai {
            background: #3a3a3a;
            color: #e5e5e5;
            align-self: flex-start;
        }

        .message.user {
            background: #6366F1;
            color: white;
            align-self: flex-end;
        }

        .chat-input-area {
            padding: 20px;
            border-top: 1px solid #404040;
        }

        .chat-input {
            width: 100%;
            padding: 12px 16px;
            border: 1px solid #404040;
            border-radius: 8px;
            resize: none;
            font-family: inherit;
            background: #3a3a3a;
            color: #e5e5e5;
        }

        .chat-input::placeholder {
            color: #a0a0a0;
        }
    </style>
</head>
<body>
    <!-- Top Bar -->
    <div class="top-bar">
        <div class="logo">Dreamsmith</div>
        <div class="top-controls">
            <div class="mode-toggle" role="group" aria-label="Mode toggle">
                <span>Mode</span>
                <button class="active">Basic</button>
                <button>Advanced</button>
            </div>
            <div class="save-status">Saved 2 min ago</div>
            <button class="export-btn">Export</button>
            <div class="user-avatar"></div>
        </div>
    </div>

    <!-- Main Content -->
    <div class="main-content">
        <!-- Left Utility Bar -->
        <div class="utility-bar">
            <div class="utility-icon active">📖</div>
            <div class="utility-icon">🎨</div>
            <div class="utility-icon">📄</div>
            <div class="utility-icon">⚙️</div>
        </div>

        <!-- Center Area -->
        <div class="center-area">
            <!-- Tabs -->
            <div class="tabs">
                <div class="tab active">Book View</div>
                <div class="tab">Structure View</div>
            </div>

            <!-- Book Area -->
            <div class="book-area">
                <div class="book-container">
                    <div class="book">
                        <button class="page-nav prev">‹</button>
                        <div class="book-page">
                            <div class="page-content-block">Once upon a time in a magical forest...</div>
                            <div class="page-image-placeholder">Image Placeholder</div>
                            <div class="page-content-block">The brave little rabbit discovered...</div>
                        </div>
                        <div class="book-page">
                            <div class="page-image-placeholder">Image Placeholder</div>
                            <div class="page-content-block">A mysterious door appeared before them...</div>
                            <div class="page-content-block">What would happen next?</div>
                        </div>
                        <button class="page-nav next">›</button>
                    </div>
                </div>
            </div>

            <!-- Context Panel -->
            <div class="context-panel">
                <h3>Selected Element Tools</h3>
                <div class="context-tools">
                    <div class="context-tool">Edit Text</div>
                    <div class="context-tool">Replace Image</div>
                    <div class="context-tool">Change Style</div>
                    <div class="context-tool">Delete</div>
                </div>
            </div>
        </div>

        <!-- Right Chat Panel -->
        <div class="chat-panel">
            <div class="chat-header">
                <strong>AI Narrator</strong>
            </div>
            <div class="chat-messages">
                <div class="message ai">Hi! I'm here to help you create your story. What kind of tale would you like to tell?</div>
                <div class="message user">I want to write a story about a magical forest adventure</div>
                <div class="message ai">Perfect! I've started your story with a brave little rabbit in a magical forest. Would you like me to generate an image for the forest scene?</div>
            </div>
            <div class="chat-input-area">
                <textarea class="chat-input" placeholder="Ask me anything about your story..."></textarea>
            </div>
        </div>
    </div>
</body>
</html>
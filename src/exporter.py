"""Export conversations to various formats"""
from datetime import datetime
from typing import List, Dict
import os

class ConversationExporter:
    
    @staticmethod
    def to_markdown(messages: List[Dict], title: str = "Chat History") -> str:
        """Export to Markdown format"""
        md = f"# {title}\n\n"
        md += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        md += "---\n\n"
        
        for msg in messages:
            role = "🧑 **User**" if msg['role'] == 'user' else "🤖 **Assistant**"
            timestamp = msg.get('timestamp', '')
            content = msg['content']
            
            md += f"### {role}\n"
            if timestamp:
                md += f"*{timestamp}*\n\n"
            md += f"{content}\n\n"
            md += "---\n\n"
        
        return md
    
    @staticmethod
    def to_text(messages: List[Dict]) -> str:
        """Export to plain text"""
        text = f"Chat History - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        text += "=" * 60 + "\n\n"
        
        for msg in messages:
            role = "USER" if msg['role'] == 'user' else "ASSISTANT"
            timestamp = msg.get('timestamp', '')
            content = msg['content']
            
            text += f"[{role}]"
            if timestamp:
                text += f" {timestamp}"
            text += f"\n{content}\n\n"
            text += "-" * 60 + "\n\n"
        
        return text
    
    @staticmethod
    def to_html(messages: List[Dict], title: str = "Chat History") -> str:
        """Export to HTML format"""
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
        }}
        .message {{
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .user {{
            border-left: 4px solid #4CAF50;
        }}
        .assistant {{
            border-left: 4px solid #2196F3;
        }}
        .role {{
            font-weight: bold;
            margin-bottom: 5px;
        }}
        .timestamp {{
            color: #666;
            font-size: 0.9em;
            margin-bottom: 10px;
        }}
        .content {{
            line-height: 1.6;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{title}</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
"""
        
        for msg in messages:
            role_class = msg['role']
            role_name = "User" if msg['role'] == 'user' else "Assistant"
            timestamp = msg.get('timestamp', '')
            content = msg['content'].replace('\n', '<br>')
            
            html += f"""
    <div class="message {role_class}">
        <div class="role">{'🧑 ' if role_class == 'user' else '🤖 '}{role_name}</div>
        {f'<div class="timestamp">{timestamp}</div>' if timestamp else ''}
        <div class="content">{content}</div>
    </div>
"""
        
        html += """
</body>
</html>
"""
        return html
    
    @staticmethod
    def to_json(messages: List[Dict]) -> str:
        """Export to JSON format"""
        import json
        export_data = {
            "exported_at": datetime.now().isoformat(),
            "message_count": len(messages),
            "messages": messages
        }
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    @staticmethod
    def save_to_file(content: str, filename: str, format_type: str):
        """Save exported content to file"""
        exports_dir = "exports"
        os.makedirs(exports_dir, exist_ok=True)
        
        filepath = os.path.join(exports_dir, f"{filename}.{format_type}")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath

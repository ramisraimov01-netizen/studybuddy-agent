# StudyBuddy Agent

StudyBuddy Agent is an AI-powered Telegram study assistant built for the Rapid Agent hackathon.

Unlike a normal chatbot, StudyBuddy Agent creates structured study plans, stores progress, tracks completed tasks, and recommends the next action for students.

## Features

- AI-generated study plans
- Progress tracking
- Task completion system
- MongoDB persistence
- Telegram bot interface
- Gemini AI integration

## Technologies

- Python
- Aiogram
- Telegram Bot API
- Google Gemini API
- MongoDB
- pymongo
- python-dotenv

## Commands

```text
/start
/plan Prepare for Calculus II final
/progress
/next
/done 1
/reset
```

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
TG_KEY=your_telegram_bot_token
GEMINI_API_KEY=your_gemini_api_key
MONGODB_URI=your_mongodb_connection_string
```

Run the bot:

```bash
python main.py
```

## Why this is an agent

StudyBuddy Agent does more than answer questions. It uses tools and memory through MongoDB to create a plan, save tasks, update progress, and recommend the next step based on the user's stored state.

## Future Improvements

- Google Cloud Agent Builder integration
- PDF upload and study material analysis
- Voice assistant mode
- Calendar-based study reminders
- Web dashboard for progress tracking

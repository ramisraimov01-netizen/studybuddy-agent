import os
import json
import asyncio
from datetime import datetime, timezone

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from dotenv import load_dotenv
from pymongo import MongoClient
import google.generativeai as genai


load_dotenv()

TG_KEY = os.getenv("TG_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MONGODB_URI = os.getenv("MONGODB_URI")

if not TG_KEY:
    raise ValueError("Missing TG_KEY in .env")
if not GEMINI_API_KEY:
    raise ValueError("Missing GEMINI_API_KEY in .env")
if not MONGODB_URI:
    raise ValueError("Missing MONGODB_URI in .env")

bot = Bot(token=TG_KEY)
dp = Dispatcher()

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

mongo_client = MongoClient(MONGODB_URI)
db = mongo_client["studybuddy_agent"]
plans_collection = db["study_plans"]


SYSTEM_PROMPT = """
You are StudyBuddy Agent, an AI study planning agent for students.
You do not only chat. You create structured study plans, track progress,
and recommend the next useful action.

Return study plans as valid JSON only using this format:
{
  "goal": "student goal",
  "summary": "short plan summary",
  "tasks": [
    {"id": 1, "title": "task title", "description": "short description", "status": "todo"}
  ]
}
"""


def get_user_plan(user_id: int):
    return plans_collection.find_one({"user_id": user_id})


def save_user_plan(user_id: int, plan: dict):
    plan["user_id"] = user_id
    plan["updated_at"] = datetime.now(timezone.utc).isoformat()
    plans_collection.update_one({"user_id": user_id}, {"$set": plan}, upsert=True)


def format_tasks(tasks):
    if not tasks:
        return "No tasks found."

    lines = []
    for task in tasks:
        status_icon = "✅" if task.get("status") == "done" else "⬜"
        lines.append(f"{status_icon} {task.get('id')}. {task.get('title')}\n   {task.get('description')}")
    return "\n\n".join(lines)


@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Hello! I am StudyBuddy Agent 🤖\n\n"
        "I can create a study plan, save your progress, and recommend your next task.\n\n"
        "Commands:\n"
        "/plan <your goal> - create a study plan\n"
        "/progress - show your progress\n"
        "/next - show your next task\n"
        "/done <task id> - mark a task as done\n"
        "/reset - delete your current plan"
    )


@dp.message(Command("plan"))
async def create_plan(message: types.Message):
    user_id = message.from_user.id
    goal = message.text.replace("/plan", "", 1).strip()

    if not goal:
        await message.answer("Please write your goal after /plan.\nExample: /plan Prepare for Calculus II final")
        return

    await bot.send_chat_action(message.chat.id, "typing")

    prompt = f"{SYSTEM_PROMPT}\n\nCreate a 5-task study plan for this student goal: {goal}"

    try:
        response = model.generate_content(prompt)
        raw_text = response.text.strip()

        if raw_text.startswith("```"):
            raw_text = raw_text.replace("```json", "").replace("```", "").strip()

        plan = json.loads(raw_text)

        for index, task in enumerate(plan.get("tasks", []), start=1):
            task["id"] = index
            task["status"] = "todo"

        save_user_plan(user_id, plan)

        await message.answer(
            f"📚 Study plan created!\n\n"
            f"Goal: {plan.get('goal', goal)}\n\n"
            f"{format_tasks(plan.get('tasks', []))}"
        )

    except Exception as e:
        await message.answer(f"Could not create plan. Error: {e}")


@dp.message(Command("progress"))
async def progress(message: types.Message):
    user_id = message.from_user.id
    plan = get_user_plan(user_id)

    if not plan:
        await message.answer("You do not have a study plan yet. Use /plan <your goal>.")
        return

    tasks = plan.get("tasks", [])
    done = sum(1 for task in tasks if task.get("status") == "done")
    total = len(tasks)

    await message.answer(
        f"📊 Progress for: {plan.get('goal')}\n\n"
        f"Completed: {done}/{total}\n\n"
        f"{format_tasks(tasks)}"
    )


@dp.message(Command("next"))
async def next_task(message: types.Message):
    user_id = message.from_user.id
    plan = get_user_plan(user_id)

    if not plan:
        await message.answer("You do not have a study plan yet. Use /plan <your goal>.")
        return

    for task in plan.get("tasks", []):
        if task.get("status") != "done":
            await message.answer(
                f"🎯 Your next task:\n\n"
                f"{task.get('id')}. {task.get('title')}\n"
                f"{task.get('description')}"
            )
            return

    await message.answer("Great job! All tasks are complete. ✅")


@dp.message(Command("done"))
async def mark_done(message: types.Message):
    user_id = message.from_user.id
    plan = get_user_plan(user_id)

    if not plan:
        await message.answer("You do not have a study plan yet. Use /plan <your goal>.")
        return

    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Use: /done <task id>\nExample: /done 2")
        return

    task_id = int(parts[1])
    updated = False

    for task in plan.get("tasks", []):
        if task.get("id") == task_id:
            task["status"] = "done"
            updated = True
            break

    if not updated:
        await message.answer("Task not found.")
        return

    save_user_plan(user_id, plan)
    await message.answer(f"Task {task_id} marked as done. ✅")


@dp.message(Command("reset"))
async def reset(message: types.Message):
    user_id = message.from_user.id
    plans_collection.delete_one({"user_id": user_id})
    await message.answer("Your study plan has been reset.")


@dp.message()
async def chat(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text

    plan = get_user_plan(user_id)
    context = ""

    if plan:
        context = f"Current student goal: {plan.get('goal')}\nCurrent tasks: {plan.get('tasks')}\n"

    prompt = (
        "You are StudyBuddy Agent. Give short, practical study advice.\n"
        "If the user needs a structured plan, tell them to use /plan <goal>.\n\n"
        f"{context}\nUser message: {user_text}"
    )

    try:
        response = model.generate_content(prompt)
        await message.answer(response.text[:1500])
    except Exception as e:
        await message.answer(f"Gemini error: {e}")


async def main():
    print("StudyBuddy Agent started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

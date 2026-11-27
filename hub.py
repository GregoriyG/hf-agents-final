"""Работа с сервером курса: скачать вопросы и файлы, показать ответы, отправить.

Модель здесь не вызывается — платных запросов нет.

  python hub.py fetch                      скачать 20 вопросов и файлы к ним
  python hub.py show                       вопросы и сохранённые ответы
  python hub.py submit --code-url URL      отправить (сначала без --yes: только показ)
"""
import argparse
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FILES = DATA / "files"
QUESTIONS = DATA / "questions.json"
ANSWERS = DATA / "answers.json"
API = "https://agents-course-unit4-scoring.hf.space"
USERNAME = "GrigoriyGalkin"


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def cmd_fetch(_):
    r = requests.get(f"{API}/questions", timeout=30)
    r.raise_for_status()
    questions = r.json()
    if not questions:
        sys.exit("Сервер вернул пустой список вопросов")
    FILES.mkdir(parents=True, exist_ok=True)
    QUESTIONS.write_text(json.dumps(questions, ensure_ascii=False, indent=2))
    with_files = 0
    for q in questions:
        name = q.get("file_name")
        if not name:
            continue
        with_files += 1
        path = FILES / Path(name).name
        if path.exists() and path.stat().st_size > 0:
            continue
        r = requests.get(f"{API}/files/{q['task_id']}", timeout=60)
        if r.status_code == 404:
            q["file_missing"] = True
            print(f"  НЕТ НА СЕРВЕРЕ: {name} (404)")
            continue
        r.raise_for_status()
        if not r.content:
            sys.exit(f"Файл {name} пришёл пустым")
        path.write_bytes(r.content)
        print(f"  скачан {name}: {len(r.content)} байт")
    QUESTIONS.write_text(json.dumps(questions, ensure_ascii=False, indent=2))
    missing = sum(1 for q in questions if q.get("file_missing"))
    print(f"Вопросов: {len(questions)}, с файлами: {with_files}, файл не отдан сервером: {missing}")


def cmd_show(_):
    answers = load(ANSWERS, {})
    for i, q in enumerate(load(QUESTIONS, []), 1):
        a = answers.get(q["task_id"], {})
        mark = a.get("answer") or ("ОШИБКА: " + a["error"] if "error" in a else "—")
        file = f" [{q['file_name']}]" if q.get("file_name") else ""
        print(f"{i:2}. {q['question'][:110]!r}{file}\n    → {mark}")


def cmd_submit(args):
    answers = load(ANSWERS, {})
    payload = [{"task_id": t, "submitted_answer": a["answer"]}
               for t, a in answers.items() if a.get("answer")]
    total = len(load(QUESTIONS, []))
    print(f"К отправке ответов: {len(payload)} из {total}")
    if not payload:
        sys.exit("Нечего отправлять")
    if not args.yes:
        print("Это был показ. Для отправки добавь --yes")
        return
    r = requests.post(f"{API}/submit", timeout=120, json={
        "username": USERNAME, "agent_code": args.code_url, "answers": payload})
    print(r.status_code, r.text)
    r.raise_for_status()
    (DATA / "submit_result.json").write_text(r.text)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").set_defaults(fn=cmd_fetch)
    sub.add_parser("show").set_defaults(fn=cmd_show)
    s = sub.add_parser("submit")
    s.add_argument("--code-url", required=True, help="ссылка на публичный код агента")
    s.add_argument("--yes", action="store_true", help="действительно отправить")
    s.set_defaults(fn=cmd_submit)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

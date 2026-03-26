"""Question import helpers for TXT, DOCX, PDF, and image OCR."""

from io import BytesIO
import re

from docx import Document
from fastapi import UploadFile
from pypdf import PdfReader

from app.core.exceptions import BadRequestException
from app.schemas.test import ImportedTestPreview, QuestionCreate
from app.services.ocr import extract_text_from_image

QUESTION_PATTERN = re.compile(r"^(?:question\s*:?\s*|\d+[\).\s-]+)(.+)$", re.IGNORECASE)
OPTION_PATTERN = re.compile(r"^([A-H])[\).:\-]\s*(.+)$", re.IGNORECASE)
ANSWER_PATTERN = re.compile(r"^answer\s*:?\s*([A-H]|\d+)$", re.IGNORECASE)
TOPIC_PATTERN = re.compile(r"^topic\s*:?\s*(.+)$", re.IGNORECASE)
TITLE_PATTERN = re.compile(r"^title\s*:?\s*(.+)$", re.IGNORECASE)
ANSWER_KEY_HEADER_PATTERN = re.compile(
    r"^(?:answers?(?:\s+key)?|javob(?:lar)?(?:\s+kaliti)?|kalit)\b",
    re.IGNORECASE,
)
ANSWER_KEY_ENTRY_PATTERN = re.compile(
    r"(?<!\d)(\d{1,3})\s*[\).:\-]?\s*([A-H]|\d+)\b",
    re.IGNORECASE,
)


def _extract_text_from_file(filename: str, content: bytes) -> str:
    lower_name = filename.lower()
    if lower_name.endswith(".txt"):
        return content.decode("utf-8", errors="ignore")

    if lower_name.endswith(".docx"):
        document = Document(BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if lower_name.endswith(".pdf"):
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if lower_name.endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".tif")):
        return extract_text_from_image(content)

    raise BadRequestException("Unsupported file type. Upload TXT, DOCX, PDF, or image.")


def _normalize_answer(raw_value: str, option_count: int) -> int:
    if raw_value.isdigit():
        answer_index = int(raw_value)
        if answer_index >= option_count and answer_index - 1 < option_count:
            answer_index -= 1
        return answer_index
    return ord(raw_value.upper()) - ord("A")


def _push_question(container: list[QuestionCreate], current: dict | None) -> None:
    if not current:
        return
    if not current.get("question") or len(current.get("options", [])) < 2:
        return
    answer = current.get("answer", 0)
    if answer >= len(current["options"]):
        answer = 0
    container.append(
        QuestionCreate(
            question=current["question"].strip(),
            options=[option.strip() for option in current["options"] if option.strip()],
            answer=answer,
            topic=(current.get("topic") or "General").strip(),
            explanation=current.get("explanation"),
        )
    )


def _extract_answer_key_entries(raw_line: str) -> list[tuple[int, str]]:
    entries: list[tuple[int, str]] = []
    for match in ANSWER_KEY_ENTRY_PATTERN.finditer(raw_line):
        entries.append((int(match.group(1)), match.group(2).upper()))
    return entries


def _split_question_and_answer_key_lines(lines: list[str]) -> tuple[list[str], dict[int, str]]:
    question_lines: list[str] = []
    answer_key: dict[int, str] = {}
    in_answer_key = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        header_match = ANSWER_KEY_HEADER_PATTERN.match(line)
        if header_match:
            in_answer_key = True
            remainder = line[header_match.end() :].lstrip(": -")
            if remainder:
                for question_number, answer_value in _extract_answer_key_entries(remainder):
                    answer_key[question_number] = answer_value
            continue

        if in_answer_key:
            entries = _extract_answer_key_entries(line)
            if entries:
                for question_number, answer_value in entries:
                    answer_key[question_number] = answer_value
            continue

        question_lines.append(line)

    return question_lines, answer_key


def parse_questions_from_text(text: str, *, fallback_title: str) -> ImportedTestPreview:
    """Parse multiple choice questions from imported text."""
    raw_lines = [line.strip() for line in text.splitlines()]
    lines, answer_key_map = _split_question_and_answer_key_lines(raw_lines)
    title = fallback_title
    questions: list[QuestionCreate] = []
    current: dict | None = None
    last_field: str | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        title_match = TITLE_PATTERN.match(line)
        if title_match and title == fallback_title:
            title = title_match.group(1).strip()
            continue

        topic_match = TOPIC_PATTERN.match(line)
        if topic_match and current is not None:
            current["topic"] = topic_match.group(1).strip()
            last_field = "topic"
            continue

        answer_match = ANSWER_PATTERN.match(line)
        if answer_match and current is not None:
            current["answer"] = _normalize_answer(answer_match.group(1), len(current.get("options", [])))
            last_field = "answer"
            continue

        option_match = OPTION_PATTERN.match(line)
        if option_match and current is not None:
            current.setdefault("options", []).append(option_match.group(2).strip())
            last_field = "option"
            continue

        question_match = QUESTION_PATTERN.match(line)
        if question_match:
            _push_question(questions, current)
            current = {
                "question": question_match.group(1).strip(),
                "options": [],
                "answer": 0,
                "topic": "General",
            }
            last_field = "question"
            continue

        if current is None:
            current = {"question": line, "options": [], "answer": 0, "topic": "General"}
            last_field = "question"
            continue

        if last_field == "option" and current.get("options"):
            current["options"][-1] = f"{current['options'][-1]} {line}".strip()
        else:
            current["question"] = f"{current['question']} {line}".strip()
            last_field = "question"

    _push_question(questions, current)

    if answer_key_map:
        remapped_questions: list[QuestionCreate] = []
        for index, question in enumerate(questions, start=1):
            mapped_answer = answer_key_map.get(index)
            if mapped_answer is None:
                remapped_questions.append(question)
                continue

            candidate = _normalize_answer(mapped_answer, len(question.options))
            if 0 <= candidate < len(question.options):
                remapped_questions.append(question.model_copy(update={"answer": candidate}))
            else:
                remapped_questions.append(question)
        questions = remapped_questions

    if not questions:
        raise BadRequestException(
            "No valid questions were detected. Use lines like 'Question:', 'A)', 'B)', and 'Answer:'."
        )

    return ImportedTestPreview(
        title=title,
        questions_json=questions,
        detected_question_count=len(questions),
    )


async def import_questions_from_file(upload: UploadFile) -> ImportedTestPreview:
    """Extract text and parse questions from an uploaded file."""
    content = await upload.read()
    if not content:
        raise BadRequestException("Uploaded file is empty.")

    extracted_text = _extract_text_from_file(upload.filename or "imported.txt", content)
    fallback_title = (upload.filename or "Imported Test").rsplit(".", 1)[0]
    return parse_questions_from_text(extracted_text, fallback_title=fallback_title)

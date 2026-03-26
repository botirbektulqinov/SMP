import type { KeyboardEvent } from "react";

const INDENT = "    ";

function getLineStart(value: string, index: number) {
  return value.lastIndexOf("\n", Math.max(index - 1, 0)) + 1;
}

function getLineEnd(value: string, index: number) {
  const nextBreak = value.indexOf("\n", index);
  return nextBreak === -1 ? value.length : nextBreak;
}

function setTextareaValue(
  textarea: HTMLTextAreaElement,
  nextValue: string,
  selectionStart: number,
  selectionEnd: number,
  onChange: (nextValue: string) => void,
) {
  onChange(nextValue);
  requestAnimationFrame(() => {
    textarea.setSelectionRange(selectionStart, selectionEnd);
  });
}

function removeSingleIndent(line: string) {
  if (line.startsWith(INDENT)) {
    return { line: line.slice(INDENT.length), removed: INDENT.length };
  }
  if (line.startsWith("\t")) {
    return { line: line.slice(1), removed: 1 };
  }
  const leadingSpaces = line.match(/^ +/)?.[0].length ?? 0;
  const removed = Math.min(leadingSpaces, INDENT.length);
  return { line: line.slice(removed), removed };
}

export function handlePythonEditorKeyDown(
  event: KeyboardEvent<HTMLTextAreaElement>,
  onChange: (nextValue: string) => void,
) {
  const textarea = event.currentTarget;
  const { selectionStart, selectionEnd, value } = textarea;

  if (event.key === "Tab") {
    event.preventDefault();

    const start = getLineStart(value, selectionStart);
    const end = getLineEnd(value, selectionEnd);
    const selectedBlock = value.slice(start, end);
    const lines = selectedBlock.split("\n");

    if (event.shiftKey) {
      let removedBeforeCursor = 0;
      let totalRemoved = 0;
      const nextLines = lines.map((line, index) => {
        const next = removeSingleIndent(line);
        if (index === 0) {
          removedBeforeCursor = next.removed;
        }
        totalRemoved += next.removed;
        return next.line;
      });
      const nextValue = value.slice(0, start) + nextLines.join("\n") + value.slice(end);
      const nextStart =
        selectionStart === selectionEnd
          ? Math.max(start, selectionStart - removedBeforeCursor)
          : Math.max(start, selectionStart - removedBeforeCursor);
      const nextEnd = Math.max(nextStart, selectionEnd - totalRemoved);
      setTextareaValue(textarea, nextValue, nextStart, nextEnd, onChange);
      return;
    }

    if (selectionStart !== selectionEnd) {
      const nextLines = lines.map((line) => `${INDENT}${line}`);
      const nextValue = value.slice(0, start) + nextLines.join("\n") + value.slice(end);
      const nextStart = selectionStart + INDENT.length;
      const nextEnd = selectionEnd + INDENT.length * lines.length;
      setTextareaValue(textarea, nextValue, nextStart, nextEnd, onChange);
      return;
    }

    const nextValue = `${value.slice(0, selectionStart)}${INDENT}${value.slice(selectionEnd)}`;
    const nextCaret = selectionStart + INDENT.length;
    setTextareaValue(textarea, nextValue, nextCaret, nextCaret, onChange);
    return;
  }

  if (event.key === "Enter") {
    event.preventDefault();

    const lineStart = getLineStart(value, selectionStart);
    const currentLine = value.slice(lineStart, selectionStart);
    const currentIndent = currentLine.match(/^[\t ]*/)?.[0] ?? "";
    const shouldIncreaseIndent = currentLine.trimEnd().endsWith(":");
    const nextIndent = shouldIncreaseIndent ? `${currentIndent}${INDENT}` : currentIndent;
    const insertion = `\n${nextIndent}`;
    const nextValue = `${value.slice(0, selectionStart)}${insertion}${value.slice(selectionEnd)}`;
    const nextCaret = selectionStart + insertion.length;
    setTextareaValue(textarea, nextValue, nextCaret, nextCaret, onChange);
  }
}

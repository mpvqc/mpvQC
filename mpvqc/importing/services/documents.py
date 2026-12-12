# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import re
from dataclasses import dataclass
from itertools import starmap
from pathlib import Path

from mpvqc.comments.services import FALLBACK_COMMENT_TYPE, normalize_comment_type, reverse_translate_comment_type
from mpvqc.shared import Comment


@dataclass(frozen=True)
class ParsedDocument:
    video: Path | None
    subtitles: tuple[Path, ...]
    comments: tuple[Comment, ...]


@dataclass(frozen=True)
class DocumentMalformed:
    detail: str


@dataclass(frozen=True)
class DocumentVersionUnsupported:
    version: int


@dataclass(frozen=True)
class DocumentUnreadable:
    error: OSError


type DocumentRejection = DocumentMalformed | DocumentVersionUnsupported | DocumentUnreadable


_REGEX_CLASSIC_PATH = re.compile(r"^path\s*?:(?P<path>.*)$")
_REGEX_CLASSIC_SUBTITLE = re.compile(r"^subtitle\s*?:(?P<subtitle>.*)$")
_REGEX_CLASSIC_COMMENT = re.compile(r"^\[(?P<time>\d{2}:\d{2}:\d{2})]\s*?\[(?P<type>.*?)]\s*?(?P<comment>.*?)$")
_REGEX_V1_TIME = re.compile(r"^\d{2}:[0-5]\d:[0-5]\d\.\d{3}$")


def parse_document(content: str) -> ParsedDocument | DocumentRejection:
    if content.startswith("[FILE]"):
        return parse_classic(content)

    try:
        data = json.loads(content)
    except (ValueError, RecursionError) as error:
        return DocumentMalformed(f"Neither a classic document nor JSON: {error}")

    if not isinstance(data, dict):
        return DocumentMalformed(f"Expected a JSON object, got: {type(data).__name__}")

    try:
        return _parse_versioned_document(data)
    except ValueError as error:
        return DocumentMalformed(str(error))


def _parse_versioned_document(data: dict) -> ParsedDocument | DocumentVersionUnsupported:
    match _parse_version(data):
        case 1:
            return parse_v1(data)
        case version:
            return DocumentVersionUnsupported(version)


def _parse_version(data: dict) -> int:
    match data:
        case {"version": int(version)} if type(version) is int:
            return version
        case {"version": float(version)} if version.is_integer():
            return int(version)
        case {"version": other}:
            msg = f"Expected 'version' to be an integer, got: {type(other).__name__}"
            raise ValueError(msg)
        case _:
            msg = "Missing 'version'"
            raise ValueError(msg)


def parse_classic(content: str) -> ParsedDocument:
    video: Path | None = None
    subtitles = []
    comments = []

    for line in content.splitlines(keepends=False):
        if video is None:
            video = _parse_classic_path(line)
            if video is not None:
                continue

        if subtitle := _parse_classic_subtitle(line):
            subtitles.append(subtitle)
            continue

        if comment := _parse_classic_comment(line):
            comments.append(comment)

    return ParsedDocument(video=video, subtitles=tuple(subtitles), comments=tuple(comments))


def _parse_classic_path(line: str) -> Path | None:
    match = _REGEX_CLASSIC_PATH.match(line)
    if match is None:
        return None
    return Path(match.group("path").strip())


def _parse_classic_subtitle(line: str) -> Path | None:
    match = _REGEX_CLASSIC_SUBTITLE.match(line)
    if match is None:
        return None
    return Path(match.group("subtitle").strip())


def _parse_classic_comment(line: str) -> Comment | None:
    match = _REGEX_CLASSIC_COMMENT.match(line.strip())
    if match is None:
        return None

    time = match.group("time").strip()
    comment = match.group("comment").strip()

    return Comment(
        time=_parse_string_to_milliseconds(time),
        comment_type=_read_comment_type(match.group("type")),
        comment=comment,
    )


def parse_v1(data: dict) -> ParsedDocument:
    return ParsedDocument(
        video=_parse_v1_video(data),
        subtitles=_parse_v1_subtitles(data),
        comments=_parse_v1_comments(data),
    )


def _parse_v1_video(data: dict) -> Path | None:
    match data.get("video"):
        case None:
            return None
        case str(video):
            if not _is_valid_unicode(video):
                msg = _invalid_unicode_message("'video'", video)
                raise ValueError(msg)
            return Path(video)
        case other:
            msg = f"Expected 'video' to be a string, got: {type(other).__name__}"
            raise ValueError(msg)


def _parse_v1_subtitles(data: dict) -> tuple[Path, ...]:
    match data.get("subtitles"):
        case None:
            return ()
        case list(subtitles) if all(isinstance(subtitle, str) for subtitle in subtitles):
            for subtitle in subtitles:
                if not _is_valid_unicode(subtitle):
                    msg = _invalid_unicode_message("'subtitles'", subtitle)
                    raise ValueError(msg)
            return tuple(Path(subtitle) for subtitle in subtitles)
        case _:
            msg = "Expected 'subtitles' to be a list of strings"
            raise ValueError(msg)


def _parse_v1_comments(data: dict) -> tuple[Comment, ...]:
    match data.get("comments"):
        case list(comments):
            return tuple(starmap(_parse_v1_comment, enumerate(comments)))
        case other:
            msg = f"Expected 'comments' to be a list, got: {type(other).__name__}"
            raise ValueError(msg)


def _parse_v1_comment(index: int, entry: object) -> Comment:
    match entry:
        case dict({"time": str(time), "type": str(comment_type), "text": str(text)}):
            return _build_v1_comment(index, time, comment_type, text)
        case _:
            msg = f"Expected comment {index} to have 'time', 'type' and 'text'"
            raise ValueError(msg)


def _build_v1_comment(index: int, time: str, comment_type: str, text: str) -> Comment:
    if not _REGEX_V1_TIME.fullmatch(time):
        msg = f"Expected 'time' of comment {index} to be HH:MM:SS.mmm, got: {time!a}"
        raise ValueError(msg)
    if not comment_type:
        msg = f"Expected 'type' of comment {index} at {time} to be non-empty"
        raise ValueError(msg)
    if not _is_valid_unicode(comment_type):
        msg = _invalid_unicode_message(f"'type' of comment {index} at {time}", comment_type)
        raise ValueError(msg)
    if "\n" in text or "\r" in text:
        msg = f"Expected 'text' of comment {index} at {time} to be a single line"
        raise ValueError(msg)
    if not _is_valid_unicode(text):
        msg = _invalid_unicode_message(f"'text' of comment {index} at {time}", text)
        raise ValueError(msg)

    return Comment(
        time=_parse_subsecond_string_to_milliseconds(time),
        comment_type=_read_comment_type(comment_type),
        comment=text,
    )


def _read_comment_type(written: str) -> str:
    comment_type = normalize_comment_type(written) or FALLBACK_COMMENT_TYPE
    return reverse_translate_comment_type(comment_type)


def _is_valid_unicode(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _invalid_unicode_message(label: str, text: str) -> str:
    return f"Expected {label} to be valid Unicode text, got: {text!a}"


def _parse_string_to_milliseconds(time_string: str) -> int:
    hours, minutes, seconds = map(int, time_string.split(":"))
    return (hours * 3600 + minutes * 60 + seconds) * 1000


def _parse_subsecond_string_to_milliseconds(time_string: str) -> int:
    time, milliseconds = time_string.split(".")
    return _parse_string_to_milliseconds(time) + int(milliseconds)

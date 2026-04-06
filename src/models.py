from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, field_validator


class Article(BaseModel):
    title: str
    link: str
    description: Optional[str] = None
    date: Optional[str] = None
    citation: Optional[int] = None
    authors: Optional[List[str]] = None
    doi: Optional[str] = None
    source: Optional[str] = None

    @field_validator("title", "link", "description", "date", "doi", "source", mode="before")
    @classmethod
    def normalize_str(cls, v: object) -> object:
        if isinstance(v, str):
            return v.lower().strip()
        return v

    @field_validator("authors", mode="before")
    @classmethod
    def normalize_authors(cls, v: object) -> object:
        if isinstance(v, list):
            return [item.lower().strip() if isinstance(item, str) else item for item in v]
        return v

import os
import sys
import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

class Config:
    def __init__(self, path: str):
        self.path = Path(path)
        self.data = {}
        self.loaded = False

    def load(self):
        if not self.path.exists():
            self.data = {}
            self.loaded = True
            return
        try:
            with self.path.open('r', encoding='utf-8') as f:
                self.data = json.load(f)
        except Exception as e:
            logger.error('load failed: %s', e)
            self.data = {}
        self.loaded = True

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open('w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        return value

    def delete(self, key):
        if key in self.data:
            del self.data[key]
            return True
        return False

    def merge(self, other: dict):
        for k, v in other.items():
            if isinstance(v, dict) and isinstance(self.data.get(k), dict):
                self.data[k].update(v)
            else:
                self.data[k] = v
        return self.data

    def validate(self):
        errors = []
        if not isinstance(self.data, dict):
            errors.append('data must be dict')
        return errors

    def __repr__(self):
        return f'Config(path={self.path!r}, loaded={self.loaded})'

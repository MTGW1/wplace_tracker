import os
import json
from typing import Any
from pathlib import Path

class FileManager:
    """文件管理工具"""
    
    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        
    def ensure_dir(self, path: str) -> Path:
        """确保目录存在"""
        full_path = self.base_dir / path
        full_path.mkdir(parents=True, exist_ok=True)
        return full_path
        
    def save_json(self, data: Any, path: str) -> None:
        """保存JSON文件"""
        full_path = self.base_dir / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(full_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
    def load_json(self, path: str, default: Any = None) -> Any:
        """加载JSON文件"""
        full_path = self.base_dir / path
        if not full_path.exists():
            return default
            
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
            
    def file_exists(self, path: str) -> bool:
        """检查文件是否存在"""
        return (self.base_dir / path).exists()
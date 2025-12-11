from dataclasses import dataclass


@dataclass
class ConversionResult:
    """変換結果"""
    source: str
    dest: str
    success: bool
    error: str = None

# @Manifest: [Auto-Update req: true] -> SRT字幕文件解析器
# @IO: IN={SRT文件路径} OUT={SubtitleEntry列表, parse_srt()}
# @Role: [Parser] 解析标准SRT格式字幕文件，提取序号、时间码和文本

import re
from dataclasses import dataclass
from typing import List


@dataclass
class SubtitleEntry:
    """字幕条目数据结构"""
    index: int
    start_time: float  # 秒
    end_time: float    # 秒
    text: str


def parse_time(time_str: str) -> float:
    """
    将SRT时间格式转换为秒数

    Args:
        time_str: SRT时间格式 "HH:MM:SS,mmm"

    Returns:
        float: 秒数

    Example:
        >>> parse_time("00:00:01,500")
        1.5
    """
    # 格式: HH:MM:SS,mmm
    pattern = r'(\d+):(\d+):(\d+),(\d+)'
    match = re.match(pattern, time_str)

    if not match:
        raise ValueError(f"Invalid time format: {time_str}")

    hours, minutes, seconds, milliseconds = map(int, match.groups())
    total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0

    return total_seconds


def parse_srt(file_path: str) -> List[SubtitleEntry]:
    """
    解析SRT字幕文件

    Args:
        file_path: SRT文件路径

    Returns:
        List[SubtitleEntry]: 字幕条目列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: SRT格式错误

    Example:
        >>> entries = parse_srt("subtitle.srt")
        >>> print(entries[0].text)
        'One'
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 按空行分割字幕块
    blocks = content.strip().split('\n\n')
    entries = []

    for block in blocks:
        lines = block.strip().split('\n')

        if len(lines) < 3:
            continue  # 跳过不完整的块

        try:
            # 第一行：序号
            index = int(lines[0].strip())

            # 第二行：时间码 "00:00:00,000 --> 00:00:01,000"
            time_line = lines[1].strip()
            time_parts = time_line.split(' --> ')

            if len(time_parts) != 2:
                raise ValueError(f"Invalid time line: {time_line}")

            start_time = parse_time(time_parts[0].strip())
            end_time = parse_time(time_parts[1].strip())

            # 第三行及以后：文本内容
            text = '\n'.join(lines[2:]).strip()

            entries.append(SubtitleEntry(
                index=index,
                start_time=start_time,
                end_time=end_time,
                text=text
            ))

        except (ValueError, IndexError) as e:
            print(f"Warning: Failed to parse block: {block[:50]}... Error: {e}")
            continue

    return entries


if __name__ == "__main__":
    # 测试代码
    import sys

    if len(sys.argv) > 1:
        srt_path = sys.argv[1]
        entries = parse_srt(srt_path)

        print(f"Parsed {len(entries)} subtitle entries:")
        for entry in entries[:5]:  # 显示前5条
            print(f"[{entry.index}] {entry.start_time:.2f}s - {entry.end_time:.2f}s: {entry.text}")
    else:
        print("Usage: python srt_parser.py <srt_file_path>")

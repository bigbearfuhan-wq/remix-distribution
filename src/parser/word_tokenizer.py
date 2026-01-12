# @Manifest: [Auto-Update req: true] -> 单词级时间戳生成器
# @IO: IN={SubtitleEntry列表} OUT={WordToken列表, tokenize_words()}
# @Role: [Tokenizer] 将句子级字幕拆分为单词级，通过线性插值计算每个单词的时间戳

import re
from dataclasses import dataclass
from typing import List
from .srt_parser import SubtitleEntry


@dataclass
class WordToken:
    """单词时间戳数据结构"""
    word: str
    start_time: float  # 秒
    end_time: float    # 秒
    origin_index: int  # 原始字幕序号


def tokenize_words(
    entries: List[SubtitleEntry],
    word_duration_ratio: float = 0.8
) -> List[WordToken]:
    """
    将字幕条目拆分为单词级时间戳

    Args:
        entries: 字幕条目列表
        word_duration_ratio: 单词占用时长的比例（剩余作为间隔）

    Returns:
        List[WordToken]: 单词时间戳列表

    Algorithm:
        1. 将文本按空格拆分为单词
        2. 计算每个单词的平均时长 = (总时长 * ratio) / 单词数
        3. 线性插值分配时间戳

    Example:
        >>> entries = [SubtitleEntry(1, 0.0, 0.9, "One")]
        >>> tokens = tokenize_words(entries)
        >>> print(tokens[0].word, tokens[0].start_time, tokens[0].end_time)
        'One' 0.0 0.72
    """
    word_tokens = []

    for entry in entries:
        # 使用正则表达式拆分单词（保留连字符）
        words = re.findall(r'\b[\w\-\']+\b', entry.text)

        if not words:
            continue

        # 计算时间分配
        total_duration = entry.end_time - entry.start_time
        effective_duration = total_duration * word_duration_ratio

        # 每个单词的时长
        word_duration = effective_duration / len(words)

        # 间隔时长
        gap_duration = (total_duration - effective_duration) / len(words)

        # 分配时间戳
        current_time = entry.start_time

        for word in words:
            word_start = current_time
            word_end = current_time + word_duration

            word_tokens.append(WordToken(
                word=word,
                start_time=word_start,
                end_time=word_end,
                origin_index=entry.index
            ))

            # 下一个单词的开始时间（包含间隔）
            current_time = word_end + gap_duration

    return word_tokens


def get_active_words(
    word_tokens: List[WordToken],
    current_time: float
) -> List[WordToken]:
    """
    获取当前时间点活跃的单词

    Args:
        word_tokens: 单词时间戳列表
        current_time: 当前时间（秒）

    Returns:
        List[WordToken]: 活跃的单词列表

    Example:
        >>> tokens = tokenize_words(entries)
        >>> active = get_active_words(tokens, 0.5)
        >>> print([w.word for w in active])
        ['One']
    """
    active_words = []

    for token in word_tokens:
        if token.start_time <= current_time < token.end_time:
            active_words.append(token)

    return active_words


if __name__ == "__main__":
    # 测试代码
    import sys
    from .srt_parser import parse_srt

    if len(sys.argv) > 1:
        srt_path = sys.argv[1]
        entries = parse_srt(srt_path)
        word_tokens = tokenize_words(entries)

        print(f"Tokenized {len(word_tokens)} words:")
        for token in word_tokens[:10]:  # 显示前10个
            print(f"'{token.word}': {token.start_time:.3f}s - {token.end_time:.3f}s")

        # 测试活跃单词查询
        test_time = 1.5
        active = get_active_words(word_tokens, test_time)
        print(f"\nActive words at {test_time}s:")
        for w in active:
            print(f"  {w.word}")
    else:
        print("Usage: python word_tokenizer.py <srt_file_path>")

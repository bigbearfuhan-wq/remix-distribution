# Parser Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
SRT字幕解析与单词级时间戳拆分：将标准SRT格式解析为结构化数据，并通过线性插值生成单词级时间戳。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `srt_parser.py` | [Parser] SRT文件解析器 | parse_srt(), SubtitleEntry |
| `word_tokenizer.py` | [Tokenizer] 单词级时间戳生成器 | tokenize_words(), WordToken |

## Dependencies
- IN: {SRT文件路径}
- OUT: {SubtitleEntry列表, WordToken列表}

## Key Features
- 支持标准SRT格式（序号、时间码、文本）
- 线性插值计算单词时间戳
- 保留原始字幕结构用于调试
